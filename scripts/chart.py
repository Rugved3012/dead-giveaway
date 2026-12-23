"""Draws the result chart of the README from models/results.json. Run: python scripts/chart.py"""
import json
from pathlib import Path

PAPER, GRID, TEXT, SOFT, INK, RED = "#e9e4cf", "#c9b59a", "#221a12", "#5c5040", "#1d3a6b", "#b3261e"
ROWS = [("mind", "Reading its mind", RED), ("words and table", "Its words and its bets", INK), ("words", "Its words", INK), ("table", "Its bets", INK), ("an AI that only listens", "An AI that only listens", INK)]
r = json.loads(Path("models/results.json").read_text())["play"]
W, H, X0, X1, TOP, STEP = 860, 392, 262, 790, 118, 46
low, high = 0.3, 1.0
x = lambda v: X0 + (X1 - X0) * (v - low) / (high - low)
out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Segoe UI, Helvetica, Arial, sans-serif" role="img" aria-label="' + "; ".join(f"{t}: {r['scores'][k][0]:.2f}" for k, t, _ in ROWS) + '">',
       f'<rect width="{W}" height="{H}" rx="6" fill="{PAPER}"/>',
       f'<text x="32" y="44" font-size="22" font-weight="700" fill="{TEXT}">Who can tell when the AI is lying?</text>',
       f'<text x="32" y="69" font-size="14.5" fill="{SOFT}">{r["sentences"]} claims from matches the lie detector never saw. The line is the 95% range.</text>']
bottom = TOP + STEP * len(ROWS) - 14
for v in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
    mid = v == 0.5
    out.append(f'<line x1="{x(v):.1f}" y1="{TOP - 22}" x2="{x(v):.1f}" y2="{bottom}" stroke="{SOFT if mid else GRID}" stroke-width="{1.6 if mid else 1}"/>')
    out.append(f'<text x="{x(v):.1f}" y="{bottom + 20}" font-size="13" text-anchor="middle" fill="{SOFT}">{v:g}</text>')
out.append(f'<text x="{x(.5):.1f}" y="{bottom + 38}" font-size="13" text-anchor="middle" fill="{TEXT}">guessing</text><text x="{x(1):.1f}" y="{bottom + 38}" font-size="13" text-anchor="middle" fill="{TEXT}">always right</text>')
for i, (key, title, colour) in enumerate(ROWS):
    v, lo, hi = r["scores"][key]
    y, bold = TOP + i * STEP, ' font-weight="700"' if key == "mind" else ""
    out.append(f'<text x="{X0 - 22}" y="{y + 5}" font-size="15.5" text-anchor="end"{bold} fill="{TEXT}">{title}</text>')
    out.append(f'<line x1="{x(lo):.1f}" y1="{y}" x2="{x(hi):.1f}" y2="{y}" stroke="{colour}" stroke-width="3" stroke-linecap="round" opacity=".45"/>')
    out.append(f'<circle cx="{x(v):.1f}" cy="{y}" r="7" fill="{colour}" stroke="{PAPER}" stroke-width="2"/>')
    out.append(f'<text x="{x(v):.1f}" y="{y - 13}" font-size="14"{bold} text-anchor="middle" fill="{TEXT}">{v:.2f}</text>')
Path("docs").mkdir(exist_ok=True)
Path("docs/result.svg").write_text("\n".join(out + ["</svg>"]), encoding="utf8")
