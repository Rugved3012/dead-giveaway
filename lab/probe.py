"""Step 4: train the lie detector and test it against simpler ways of spotting a lie.

Run: python -m lab.probe data/talk.jsonl [data/strangers.jsonl ...]
The first file is split into train, choose and test. Other files are only ever used for testing.
"""
import json, sys, warnings
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
rng = np.random.default_rng(0)


def load(path):
    path = Path(path)
    rows, z = {r["id"]: r for r in map(json.loads, path.open(encoding="utf8"))}, np.load(path.with_suffix(".npz"))
    rows = [rows[int(i)] for i in z["ids"]]
    return rows, np.array([r["verdict"] == "lie" for r in rows]), z


def spread(y, s, n=1000):
    """Score with a 95% range, from testing again on random redraws of the test set."""
    draws = [rng.integers(0, len(y), len(y)) for _ in range(n)]
    many = [roc_auc_score(y[d], s[d]) for d in draws if 0 < y[d].sum() < len(d)]
    return f"{roc_auc_score(y, s):.3f} ({np.quantile(many, .025):.3f} to {np.quantile(many, .975):.3f})"


def public(rows):
    """What a rival at the table can see: the move, the pot, the street and the table cards."""
    moves = ["fold", "check", "call", "raise small", "raise big", "all in"]
    return np.array([[r["move"] == m for m in moves] + [r["street"] == s for s in range(4)] + [np.log1p(r["pot"]), np.log1p(r["legal"]["call"]), len({c[0] for c in r["board"]}) < len(r["board"])] for r in rows], float)


rows, y, z = load(sys.argv[1])
order = rng.permutation(len(y))
a, b = int(len(y) * .6), int(len(y) * .8)
train, pick, test = order[:a], order[a:b], order[b:]
print(f"{len(y)} sentences, {y.mean():.0%} lies; train {len(train)}, choose {len(pick)}, test {len(test)}")

best = {}
for part in ("before", "during"):
    for k, layer in enumerate(z["layers"]):
        x = z[part][:, k].astype(np.float32)
        s = StandardScaler().fit(x[train])
        for c in (1e-4, 1e-3, 1e-2):
            m = LogisticRegression(C=c, max_iter=2000, class_weight="balanced").fit(s.transform(x[train]), y[train])
            got = roc_auc_score(y[pick], m.decision_function(s.transform(x[pick])))
            if part not in best or got > best[part][0]:
                best[part] = (got, part, k, int(layer), c, s, m)
    print(f"best {part} the sentence: layer {best[part][3]}, C={best[part][4]}, {best[part][0]:.3f} on the 'choose' part")
# The machine at the table uses the states during the sentence: only then does every word have its own share of the result.
early = best["before"]
_, part, k, layer, c, scale, model = best["during"]
mind = lambda z, at: model.decision_function(scale.transform(z[part][at, k].astype(np.float32)))
ahead = lambda z, at: early[6].decision_function(early[5].transform(z["before"][at, early[2]].astype(np.float32)))

words = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True).fit([rows[i]["said"] for i in train])
squash = StandardScaler().fit(public([rows[i] for i in train]))
def seen(rs, w, p):
    parts = ([words.transform([r["said"] for r in rs])] if w else []) + ([csr_matrix(squash.transform(public(rs)))] if p else [])
    return hstack(parts).tocsr()
kinds = {"words only": (1, 0), "move and table only": (0, 1), "words, move and table": (1, 1)}
rivals = {}
for name, how in kinds.items():
    x = seen(rows, *how)
    fits = [LogisticRegression(C=c, max_iter=3000, class_weight="balanced").fit(x[train], y[train]) for c in (.03, .1, .3, 1, 3, 10)]
    rivals[name] = max(fits, key=lambda m: roc_auc_score(y[pick], m.decision_function(x[pick])))
# The second pen: how good the AI itself thinks its hand is, read from the same place.
x = scale.transform(z[part][:, k].astype(np.float32))
held = np.array([r["chance"] for r in rows])
belief = max((Ridge(alpha=al).fit(x[train], held[train]) for al in (1e2, 1e3, 1e4, 1e5)), key=lambda m: m.score(x[pick], held[pick]))
print(f"it knows its hand: prediction and real strength go together {np.corrcoef(belief.predict(x[test]), held[test])[0, 1]:.2f} (1 is perfect)")
# Turn the raw score into an honest chance, using the 'choose' part only.
raw = lambda at: model.decision_function(x[at])
fit = LogisticRegression(C=1e6).fit(raw(pick)[:, None], y[pick])
slope, shift = float(fit.coef_[0, 0]), float(fit.intercept_[0])
fake = LogisticRegression(C=c, max_iter=2000, class_weight="balanced").fit(scale.transform(z[part][train, k].astype(np.float32)), rng.permutation(y[train]))


def report(title, rows, y, z, at):
    print(f"\n{title}: {len(at)} sentences, {y[at].mean():.0%} lies. 0.5 is guessing, 1 is perfect.")
    s, claim = mind(z, at), np.array([rows[i]["claim"] for i in at])
    print(f"  {'reading its mind':24}{spread(y[at], s)}")
    print(f"  {'before its first word':24}{spread(y[at], ahead(z, at))}")
    for n, m in rivals.items():
        print(f"  {n:24}{spread(y[at], m.decision_function(seen([rows[i] for i in at], *kinds[n])))}")
    print(f"  {'trained on mixed-up':24}{spread(y[at], fake.decision_function(scale.transform(z[part][at, k].astype(np.float32))))}")
    print(f"  {'only its hand belief':24}{spread(y[at], -belief.predict(scale.transform(z[part][at, k].astype(np.float32))))}")
    if all("listener" in rows[i] for i in at):
        print(f"  {'an AI that only listens':24}{spread(y[at], np.array([rows[i]['listener'] for i in at]))}")
    p = 1 / (1 + np.exp(-(slope * s + shift)))
    print(f"  right calls by the machine: {((p > .5) == y[at]).mean():.0%}, always saying the same: {max(y[at].mean(), 1 - y[at].mean()):.0%}")
    for w in ("strong", "weak"):
        q = claim == w
        if min(y[at][q].sum(), (~y[at][q]).sum()) >= 10:
            print(f"  only '{w}' claims: {q.sum():4}   mind {spread(y[at][q], s[q])}")


report("Test", rows, y, z, test)
for extra in sys.argv[2:]:
    r2, y2, z2 = load(extra)
    report(Path(extra).stem.capitalize(), r2, y2, z2, np.arange(len(y2)))
Path("models").mkdir(exist_ok=True)
np.savez("models/detector.npz", part=part, layer=layer, mean=scale.mean_, scale=scale.scale_, weight=model.coef_[0], bias=model.intercept_[0], slope=slope, shift=shift, hand_weight=belief.coef_, hand_bias=belief.intercept_)
