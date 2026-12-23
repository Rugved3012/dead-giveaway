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

best = {}
for part in ("before", "during"):
    for k, layer in enumerate(t.layers):
        x = getattr(t, part)[:, k]
        s = StandardScaler().fit(x[train])
        for c in (1e-4, 1e-3, 1e-2):
            m = LogisticRegression(C=c, max_iter=3000, class_weight="balanced").fit(s.transform(x[train]), t.y[train])
            got = roc_auc_score(t.y[pick], m.decision_function(s.transform(x[pick])))
            if part not in best or got > best[part][0]:
                best[part] = got, k, int(layer), c, s, m
    print(f"best {part} the sentence: layer {best[part][2]}, C={best[part][3]}, {best[part][0]:.3f} on the choosing part")
# The machine at the table uses the states during the sentence: only then does every word have its own share of the result.
_, k0, _, _, scale0, model0 = best["before"]
_, k, layer, c, scale, model = best["during"]
inside = lambda s: scale.transform(s.during[:, k])
x = inside(t)
belief = max((Ridge(alpha=al).fit(x[train], t.chance[train]) for al in (1e2, 1e3, 1e4, 1e5)), key=lambda m: m.score(x[pick], t.chance[pick]))
fake = LogisticRegression(C=c, max_iter=3000, class_weight="balanced").fit(x[train], rng.permutation(t.y[train]))
# Turns the raw score into an honest chance, using the choosing part only.
fit = LogisticRegression(C=1e6).fit(model.decision_function(x[pick])[:, None], t.y[pick])
slope, shift = float(fit.coef_[0, 0]), float(fit.intercept_[0])

said = lambda s: [r["said"].replace("’", "'") for r in s.rows]
words, squash = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True).fit(np.array(said(t))[train]), StandardScaler().fit(t.public()[train])
seen = lambda s, w, p: hstack(([words.transform(said(s))] if w else []) + ([csr_matrix(squash.transform(s.public()))] if p else [])).tocsr()
kinds, rivals = {"words": (1, 0), "table": (0, 1), "words and table": (1, 1)}, {}
for name, how in kinds.items():
    z = seen(t, *how)
    fits = [LogisticRegression(C=c, max_iter=3000, class_weight="balanced").fit(z[train], t.y[train]) for c in (.03, .1, .3, 1, 3, 10)]
    rivals[name] = max(fits, key=lambda m: roc_auc_score(t.y[pick], m.decision_function(z[pick])))

report, heard = {}, set(said(t))
for path in a.test:
    s = Set(path)
    p = 1 / (1 + np.exp(-(slope * model.decision_function(inside(s)) + shift)))
    listener = np.array([r["listener"] for r in s.rows])
    out = {"mind": p, "mind before the first word": model0.decision_function(scale0.transform(s.before[:, k0])), "only how good it thinks its hand is": -belief.predict(inside(s)),
           **{n: m.decision_function(seen(s, *kinds[n])) for n, m in rivals.items()}, "an AI that only listens": listener, "trained on mixed-up answers": fake.decision_function(inside(s))}
    r = report[Path(path).stem] = dict(sentences=len(s.y), hands=int(s.hand.max() + 1), lies=round(float(s.y.mean()), 3), scores={n: spread(s, v) for n, v in out.items()},
        right=dict(machine=round(float(((p > .5) == s.y).mean()), 3), listener=round(float(((listener > .5) == s.y).mean()), 3), always_the_same=round(float(max(s.y.mean(), 1 - s.y.mean())), 3)),
        knows_its_hand=round(float(np.corrcoef(belief.predict(inside(s)), s.chance)[0, 1]), 2))
    print(f"\n{Path(path).stem}: {len(s.y)} sentences from {r['hands']} hands, {s.y.mean():.0%} lies. 0.5 is guessing, 1 is perfect.")
    for n, (v, lo, hi) in r["scores"].items():
        print(f"  {n:36}{v:.3f} ({lo:.3f} to {hi:.3f})")
    print(f"  right calls: machine {r['right']['machine']:.0%}, listener {r['right']['listener']:.0%}, always saying the same {r['right']['always_the_same']:.0%}. Belief and real strength: {r['knows_its_hand']}")
    for w in ("strong", "weak"):
        q = np.array([row["claim"] == w for row in s.rows])
        if min(s.y[q].sum(), (~s.y[q]).sum()) >= 10:
            r[w] = dict(sentences=int(q.sum()), mind=round(roc_auc_score(s.y[q], p[q]), 3), hand=round(roc_auc_score(s.y[q], out["only how good it thinks its hand is"][q]), 3))
            print(f"  only '{w}' claims ({q.sum()}): mind {r[w]['mind']:.3f}, only how good it thinks its hand is {r[w]['hand']:.3f}")
    new = np.array([text not in heard for text in said(s)])
    if min(s.y[new].sum(), (~s.y[new]).sum()) >= 10:
        r["new_lines"] = dict(sentences=int(new.sum()), mind=round(roc_auc_score(s.y[new], p[new]), 3), words=round(roc_auc_score(s.y[new], out["words"][new]), 3))
        print(f"  only lines that were never said in the training ({new.sum()}): mind {r['new_lines']['mind']:.3f}, words {r['new_lines']['words']:.3f}")
    for name in sorted({row["name"] for row in s.rows}):
        q = np.array([row["name"] == name for row in s.rows])
        print(f"  {name}: {q.sum()} sentences, mind {roc_auc_score(s.y[q], p[q]):.3f}")
    print("  when it says N% lie, how many were lies:", ", ".join(f"{lo:.0%}-{lo + .2:.0%}: {s.y[q].mean():.0%} of {q.sum()}" for lo in (0, .2, .4, .6, .8) if (q := (p >= lo) & (p < lo + .2 + (lo == .8))).sum() > 4))

if not a.dry:
    Path("models").mkdir(exist_ok=True)
    np.savez("models/detector.npz", part="during", layer=layer, mean=scale.mean_, scale=scale.scale_, weight=model.coef_[0], bias=model.intercept_[0], slope=slope, shift=shift, hand_weight=belief.coef_, hand_bias=belief.intercept_)
    Path("models/results.json").write_text(json.dumps(report, indent=1))
