"""Run with python art/plates/check.py. Offsets point right and down, in pixels."""

from math import hypot
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parent
PEOPLE = ("vera", "duke", "mina", "otto")
# Boxes are in the original table.png coordinate system. Avoid hands and shadows.
ROOM = {
    "case": (787, 622, 1650, 918),
    "lid": (1260, 420, 1650, 630),
    "lamp": (564, 0, 1020, 30),
    "left": (40, 400, 410, 560),
    "middle": (745, 398, 870, 445),
    "right": (1190, 386, 1420, 433),
}
HEAD = (705, 35, 921, 242)
LIMIT = 3


def read(name):
    with Image.open(ROOT / (name + ".png")) as image:
        if image.format != "PNG" or image.size != (1664, 936):
            raise ValueError(f"{name}: expected a 1664 x 936 PNG")
        return np.asarray(image.convert("RGB"))


def shift(reference, target, box, radius=12):
    """Match a fixed patch by normalized cross-correlation over integer offsets."""
    x, y, right, bottom = box
    if np.array_equal(reference[y:bottom, x:right], target[y:bottom, x:right]):
        return 0, 0
    # Keep the same number of samples for every offset, even near the lamp.
    height, width = reference.shape[:2]
    x, y = max(x, radius), max(y, radius)
    right, bottom = min(right, width - radius), min(bottom, height - radius)
    patch = reference[y:bottom, x:right].astype(np.float32)
    patch -= patch.mean()
    best = -np.inf
    offset = None
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            test = target[y+dy:bottom+dy, x+dx:right+dx].astype(np.float32)
            test -= test.mean()
            norm = np.sqrt((test * test).sum())
            # The reference norm is constant over the entire search.
            if norm:
                score = (patch * test).sum() / norm
                if score > best:
                    best, offset = score, (dx, dy)
    if offset is None:
        raise ValueError(f"No detail in {box} to measure")
    return offset


def main():
    empty = read("empty")
    room = empty.mean(axis=2, dtype=np.float32)
    failed = False
    print("Offsets (dx,dy) in pixels vs empty, head vs neutral. Limit 3 px.")
    print(f"{'plate':13}", *(f"{key:>9}" for key in (*ROOM, "head")))
    for name in PEOPLE:
        neutral = read(name)
        face = neutral.mean(axis=2, dtype=np.float32)
        for suffix in ("", "-blink", "-talk"):
            stem = name + suffix
            rgb = read(stem) if suffix else neutral
            gray = rgb.mean(axis=2, dtype=np.float32)
            offsets = [shift(room, gray, box) for box in ROOM.values()]
            if suffix:
                offsets.append(shift(face, gray, HEAD))
            bad = any(hypot(*pair) > LIMIT for pair in offsets)
            cells = [f"({dx},{dy})".rjust(9) for dx, dy in offsets]
            if not suffix:
                cells.append("        -")
            print(f"{stem:13}", *cells, "FAIL" if bad else "")
            failed |= bad
            if suffix:
                changed = np.any(rgb != neutral, axis=2)
                x, y, right, bottom = HEAD
                inside = changed[y:bottom, x:right].sum()
                if not inside or inside != changed.sum():
                    print(f"  Check expression: {inside} pixels in head,"
                          f" {changed.sum() - inside} outside")
                    failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
