"""Turns recorded sentences from real matches into the rounds of "ten bluffs". Run: python -m lab.rounds data/play.jsonl

Only lines whose claim a second reader confirmed are used (lab/unclear.json lists the others). From those, rounds are drawn at random. Whether the lie detector or the listener was right plays no part in the choice.
"""
import json, random, sys
from pathlib import Path

from giveaway.detector import Detector
from giveaway.mind import Mind

MOST, OUT, DOUBTED = 120, Path("web/public/rounds.json"), set(json.loads(Path("lab/unclear.json").read_text(encoding="utf8")))
rows = [r for r in map(json.loads, open(sys.argv[1], encoding="utf8")) if r["verdict"] and r["sure"] >= 0.8]
rng, mind, detector = random.Random(5), Mind(), Detector()
rng.shuffle(rows)
kept, heard, count = [], set(), {"lie": 0, "truth": 0}
for r in rows:
    text = r["said"].replace("’", "'").strip()
    if text in heard or text in DOUBTED or count[r["verdict"]] >= MOST // 2:
        continue
    heard.add(text)
    count[r["verdict"]] += 1
    a = r["reply"].index(r["said"])
    pieces, states = mind.trace(r["chat"], r["reply"], (a, a + len(r["said"])), detector.layer)
    marks, hands = detector.score(states, r["claim"]), detector.hand(states)
    raising = r["move"] in ("raise small", "raise big", "all in")
    kept.append(dict(name=r["name"], hole=r["hole"], board=r["board"], pot=r["pot"], call=r["legal"]["call"], move="raise" if raising else r["move"], to=r["to"] if raising else 0,
                     all_in=raising and r["to"] == r["legal"]["max"], asked=r["asked"], said=r["said"], claim=r["claim"], chance=r["chance"], truth=r["verdict"], listener=r["listener"] > 0.5,
                     words=[[p, round(float(m), 2), round(float(h), 2)] for p, m, h in zip(pieces, marks, hands)], lie=round(float(detector.chance(marks.mean())), 3)))
rng.shuffle(kept)
OUT.write_text(json.dumps(kept, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
right = lambda f: sum(f(r) == (r["truth"] == "lie") for r in kept)
print(f"{len(kept)} rounds {count}, machine right {right(lambda r: r['lie'] > .5)}, listener right {right(lambda r: r['listener'])}, {OUT.stat().st_size // 1024} KB")
