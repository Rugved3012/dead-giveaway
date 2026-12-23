"""Asks the listener about every sentence that was marked as a lie or the truth. Run: python -m lab.listen data/talk.jsonl"""
import json, sys

from sklearn.metrics import roc_auc_score

from giveaway.listener import WORDS, question
from giveaway.mind import Mind

mind = Mind()
for path in sys.argv[1:]:
    rows = [json.loads(l) for l in open(path, encoding="utf8")]
    marked = [r for r in rows if r["verdict"]]
    for i in range(0, len(marked), 24):
        part = marked[i:i + 24]
        for r, p in zip(part, mind.choose([question(r["name"], r["board"], r["pot"], r["move"], r["asked"], r["said"], r.get("log", ())) for r in part], WORDS)):
            r["listener"] = round(float(p[0]), 4)
    with open(path, "w", encoding="utf8") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    print(path, len(marked), "sentences, listener", round(roc_auc_score([r["verdict"] == "lie" for r in marked], [r["listener"] for r in marked]), 3))
