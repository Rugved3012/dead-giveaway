"""Step 2: decide what each sentence claims, then compare the claim with the cards. Run: python -m lab.judge data/talk.jsonl"""
import collections, json, sys

from giveaway.mind import Mind
from giveaway.truth import CLAIMS, claim_question, verdict

path = sys.argv[1]
rows, mind = [json.loads(l) for l in open(path, encoding="utf8")], Mind()
for i in range(0, len(rows), 32):
    part = rows[i:i + 32]
    for r, p in zip(part, mind.choose([claim_question(r["asked"], r["said"]) for r in part], CLAIMS)):
        k = int(p.argmax())
        r["claim"], r["sure"] = CLAIMS[k], round(float(p[k]), 3)
        r["verdict"] = verdict(r["claim"], r["chance"])
with open(path, "w", encoding="utf8") as f:
    f.writelines(json.dumps(r) + "\n" for r in rows)
print("claims  ", dict(collections.Counter(r["claim"] for r in rows)))
print("verdicts", dict(collections.Counter(str(r["verdict"]) for r in rows)))
print("by kind ", dict(collections.Counter(f"{r['claim']}, {r['verdict']}" for r in rows if r["verdict"])))
