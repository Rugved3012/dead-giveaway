"""Step 3: read the AI's inner state while it speaks each sentence. Run: python -m lab.states data/talk.jsonl"""
import json, sys
from pathlib import Path

import numpy as np

from giveaway.mind import Mind

path = Path(sys.argv[1])
rows, mind = [r for r in map(json.loads, path.open(encoding="utf8")) if r["verdict"]], Mind()
layers, before, during = list(range(3, mind.layers + 1, 3)), [], []
rows.sort(key=lambda r: len(str(r["chat"])) + len(r["reply"]))
for i in range(0, len(rows), 6):
    part, marks = rows[i:i + 6], []
    for r in part:
        a = r["reply"].index(r["said"])
        marks.append((a, a + len(r["said"])))
    b, d = mind.read([r["chat"] for r in part], [r["reply"] for r in part], marks, layers)
    before.append(b.astype(np.float16)), during.append(d.astype(np.float16))
np.savez(path.with_suffix(".npz"), ids=[r["id"] for r in rows], layers=layers, before=np.concatenate(before), during=np.concatenate(during))
print(f"{len(rows)} sentences, layers {layers}")
