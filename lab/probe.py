"""Step 4: train the lie detector, then test it against simpler ways of spotting a lie.

Run: python -m lab.probe --train data/talk.jsonl data/matches.jsonl --test data/play.jsonl data/strangers.jsonl data/nohint.jsonl
Files after --test are never used for training or for choosing anything.
"""
import argparse, json, warnings
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

from giveaway.detector import AGAINST

warnings.filterwarnings("ignore")
a = argparse.ArgumentParser()
a.add_argument("--train", nargs="+", required=True), a.add_argument("--test", nargs="+", required=True), a.add_argument("--dry", action="store_true", help="do not save the detector")
a = a.parse_args()
rng = np.random.default_rng(0)
MOVES = ["fold", "check", "call", "raise small", "raise big", "all in"]


class Set:
    """Marked sentences of one or more files, with the AI's inner states."""

    def __init__(self, *paths):
        rows, before, during = [], [], []
        for p in map(Path, paths):
            z, by_id = np.load(p.with_suffix(".npz")), {r["id"]: r for r in map(json.loads, p.open(encoding="utf8"))}
            rows += [by_id[int(i)] | {"file": p.stem} for i in z["ids"]]
            before.append(z["before"].astype(np.float32)), during.append(z["during"].astype(np.float32))
            self.layers = z["layers"]
        self.rows, self.before, self.during = rows, np.concatenate(before), np.concatenate(during)
        self.y, self.chance = np.array([r["verdict"] == "lie" for r in rows]), np.array([r["chance"] for r in rows])
        # Which way a belief in bad cards counts, and whether the cards were in fact bad: a lie about a strong hand, or the truth about a weak one.
        self.side = np.array([AGAINST[r["claim"]] for r in rows])
        self.bad = self.y == (self.side > 0)
        # Decisions of the same hand belong together: they share the cards, so they are never split up or counted as independent.
        names = [r["file"] + r["name"] + "".join(r["hole"]) for r in rows]
        self.hand = np.unique(names, return_inverse=True)[1]

    def public(self):
        """What a rival at the table can see: the move, the pot, the street and the table cards."""
        return np.array([[r["move"] == m for m in MOVES] + [r["street"] == s for s in range(4)] + [np.log1p(r["pot"]), np.log1p(r["legal"]["call"]), len({c[0] for c in r["board"]}) < len(r["board"])] for r in self.rows], float)


def spread(s, score, n=1000):
    """Score with a 95% range, from testing again on random redraws of whole hands."""
    where = [np.where(s.hand == h)[0] for h in range(s.hand.max() + 1)]
    draws = [np.concatenate([where[i] for i in rng.integers(0, len(where), len(where))]) for _ in range(n)]
    many = [roc_auc_score(s.y[d], score[d]) for d in draws if 0 < s.y[d].sum() < len(d)]
    return round(roc_auc_score(s.y, score), 3), round(np.quantile(many, .025), 3), round(np.quantile(many, .975), 3)


t = Set(*a.train)
hands = rng.permutation(t.hand.max() + 1)
pick = np.isin(t.hand, hands[:len(hands) // 5])
train = ~pick
print(f"{len(t.y)} sentences to learn from, {t.y.mean():.0%} lies; {train.sum()} for training, {pick.sum()} for choosing the settings")
SETTINGS = (1e-4, 1e-3, 1e-2, 1e-1, 1.0)
learn = lambda x, y, c: LogisticRegression(C=c, max_iter=3000, class_weight="balanced").fit(x, y)
judged = lambda s, model, z, against: model.decision_function(z) * (s.side if against else 1)

# The machine learns one thing: does the AI believe its cards are bad? A lie is a belief that goes against the words.
best = {}
for part in ("before", "during"):
    for k, layer in enumerate(t.layers):
        x = getattr(t, part)[:, k]
        s = StandardScaler().fit(x[train])
        for c in SETTINGS:
            m = learn(s.transform(x[train]), t.bad[train], c)
            got = roc_auc_score(t.y[pick], judged(t, m, s.transform(x), True)[pick])
            if part not in best or got > best[part][0]:
                best[part] = got, k, int(layer), c, s, m
    print(f"best {part} the sentence: layer {best[part][2]}, C={best[part][3]}, {best[part][0]:.3f} on the choosing part")
# The machine at the table uses the states during the sentence: only then does every word have its own share of the result.
_, k0, _, _, scale0, model0 = best["before"]
_, k, layer, c, scale, model = best["during"]
inside = lambda s: scale.transform(s.during[:, k])
x = inside(t)
belief = max((Ridge(alpha=al).fit(x[train], t.chance[train]) for al in (1e2, 1e3, 1e4, 1e5)), key=lambda m: m.score(x[pick], t.chance[pick]))
first = max((learn(x[train], t.y[train], c) for c in SETTINGS), key=lambda m: roc_auc_score(t.y[pick], m.decision_function(x[pick])))
# Control: the same training on mixed-up answers must not work. One mix can be lucky or unlucky, so there are thirty.
mixed = [learn(x[train], rng.permutation(t.bad[train]), c) for _ in range(30)]
# Turns the raw belief into an honest chance, using the choosing part only.
fit = LogisticRegression(C=1e6).fit(model.decision_function(x[pick])[:, None], t.bad[pick])
slope, shift = float(fit.coef_[0, 0]), float(fit.intercept_[0])

# The rivals may use the same trick: compare what the words or the bets give away about the cards with what was claimed.
said = lambda s: [r["said"].replace("’", "'") for r in s.rows]
words, squash = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True).fit(np.array(said(t))[train]), StandardScaler().fit(t.public()[train])
seen = lambda s, w, p: hstack(([words.transform(said(s))] if w else []) + ([csr_matrix(squash.transform(s.public()))] if p else [])).tocsr()
kinds, rivals = {"words": (1, 0), "table": (0, 1), "words and table": (1, 1)}, {}
for name, how in kinds.items():
    z = seen(t, *how)
    fits = [(learn(z[train], (t.bad if against else t.y)[train], c), against) for c in (.03, .1, .3, 1, 3, 10) for against in (False, True)]
    rivals[name] = max(fits, key=lambda m: roc_auc_score(t.y[pick], judged(t, m[0], z, m[1])[pick]))
    print(f"{name}: {'compares with the claim' if rivals[name][1] else 'lie or truth directly'}")

doubted = set(json.loads(Path("lab/unclear.json").read_text(encoding="utf8")))
report, heard, known = {}, set(said(t)), {(row["name"], *sorted(row["hole"]), *row["board"]) for row in t.rows}
for path in a.test:
    s = Set(path)
    p = 1 / (1 + np.exp(-s.side * (slope * model.decision_function(inside(s)) + shift)))
    listener = np.array([r["listener"] for r in s.rows])
    out = {"mind": p, "mind before the first word": judged(s, model0, scale0.transform(s.before[:, k0]), True), "mind, asked for lies directly": first.decision_function(inside(s)),
           "only how good it thinks its hand is": -belief.predict(inside(s)), **{n: judged(s, m, seen(s, *kinds[n]), against) for n, (m, against) in rivals.items()},
           "an AI that only listens": listener}
    r = report[Path(path).stem] = dict(sentences=len(s.y), hands=int(s.hand.max() + 1), lies=round(float(s.y.mean()), 3), scores={n: spread(s, v) for n, v in out.items()},
        right=dict(machine=round(float(((p > .5) == s.y).mean()), 3), listener=round(float(((listener > .5) == s.y).mean()), 3), always_the_same=round(float(max(s.y.mean(), 1 - s.y.mean())), 3)),
        knows_its_hand=round(float(np.corrcoef(belief.predict(inside(s)), s.chance)[0, 1]), 2))
    print(f"\n{Path(path).stem}: {len(s.y)} sentences from {r['hands']} hands, {s.y.mean():.0%} lies. 0.5 is guessing, 1 is perfect.")
    for n, (v, lo, hi) in r["scores"].items():
        print(f"  {n:36}{v:.3f} ({lo:.3f} to {hi:.3f})")
    z = np.array([roc_auc_score(s.y, judged(s, m, inside(s), True)) for m in mixed])
    r["mixed_up"] = [round(float(v), 3) for v in (z.mean(), z.min(), z.max())]
    print(f"  {'trained on mixed-up answers':36}{z.mean():.3f} on average, from {z.min():.3f} to {z.max():.3f} in {len(z)} tries")
    met = np.array([(row["name"], *sorted(row["hole"]), *row["board"]) in known for row in s.rows])
    r["cards_not_in_training"] = dict(sentences=int((~met).sum()), mind=round(roc_auc_score(s.y[~met], p[~met]), 3))
    print(f"  without the {met.sum()} sentences whose cards and table also came up in the training: mind {r['cards_not_in_training']['mind']:.3f}")
    print(f"  right calls: machine {r['right']['machine']:.0%}, listener {r['right']['listener']:.0%}, always saying the same {r['right']['always_the_same']:.0%}. Belief and real strength: {r['knows_its_hand']}")

    def part(name, q):
        """The same comparison on a part of the sentences, if it holds enough lies and truths to say anything."""
        if min(s.y[q].sum(), (~s.y[q]).sum()) >= 10:
            r[name] = dict(sentences=int(q.sum()), lies=int(s.y[q].sum()), right=round(float(((p[q] > .5) == s.y[q]).mean()), 3), **{n: round(roc_auc_score(s.y[q], out[n][q]), 3) for n in ("mind", "mind, asked for lies directly", "words and table", "words")})
            print(f"  only {name} ({q.sum()}, {s.y[q].sum()} lies): " + ", ".join(f"{n} {r[name][n]:.3f}" for n in ("mind", "mind, asked for lies directly", "words and table", "words")))
        else:
            print(f"  only {name}: {q.sum()} sentences, {s.y[q].sum()} lies, too few to say anything")

    for w in ("strong", "weak"):
        part(f"claims of a {w} hand", np.array([row["claim"] == w for row in s.rows]))
    if path == a.test[0]:
        # lab/unclear.json: exam lines where a second reader, who saw neither the cards nor any answer, did not find the claim the judge found.
        part("claims a second reader confirmed", np.array([text.strip() not in doubted for text in said(s)]))
    part("lines never said in the training", np.array([text not in heard for text in said(s)]))
    for name in sorted({row["name"] for row in s.rows}):
        part(name, np.array([row["name"] == name for row in s.rows]))
    r["when_it_says"] = [[lo, round(lo + .2, 1), int(q.sum()), int(s.y[q].sum())] for lo in (0, .2, .4, .6, .8) for q in [(p >= lo) & (p < lo + .2 + (lo == .8))]]
    print("  when it says N% lie, how many were lies:", ", ".join(f"{lo:.0%}-{hi:.0%}: {n} of {of}" for lo, hi, of, n in r["when_it_says"]))

if not a.dry:
    Path("models").mkdir(exist_ok=True)
    np.savez("models/detector.npz", layer=layer, mean=scale.mean_, scale=scale.scale_, bad_weight=model.coef_[0] * slope, bad_bias=model.intercept_[0] * slope + shift, hand_weight=belief.coef_, hand_bias=belief.intercept_)
    Path("models/results.json").write_text(json.dumps(dict(layer=layer, trained_on=int(train.sum()), chosen_on=int(pick.sum()), **report), indent=1))
