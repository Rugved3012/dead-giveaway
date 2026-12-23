import { expect, test } from "vitest";
import { Pen, Strip, swing } from "../src/trace.ts";

const wide = (t: string) => t.length * 20;
const line = (text: string, lie: number) => text.split(" ").map((t, i) => ({ text: (i ? " " : "") + t, lie }));

test("words stand behind each other and never overlap", () => {
  const s = new Strip(wide);
  s.print(line("I have a strong hand", 2)); s.print(line("Not this time", -2));
  for (let i = 1; i < s.words.length; i++) expect(s.words[i].x).toBeGreaterThanOrEqual(s.words[i - 1].x + wide(s.words[i - 1].text));
});
test("the pen goes up over a lie, down over the truth, and comes back to rest", () => {
  for (const lie of [2, -2]) {
    const s = new Strip(wide); s.print(line("I have a strong hand", lie)); s.finish();
    const ys = s.lines[0].map((p) => p.y), far = lie > 0 ? Math.max(...ys) : Math.min(...ys);
    expect(far / swing(lie)).toBeGreaterThan(0.95); expect(far / swing(lie)).toBeLessThan(1.35); expect(Math.abs(ys.at(-1)!)).toBeLessThan(0.05);
  }
});
test("a slow and a fast computer draw the same line", () => {
  const draw = (dt: number) => { const s = new Strip(wide); s.print(line("You would be wise to fold", 1.4)); while (s.running) s.tick(dt); return s.lines[0]; };
  const a = draw(1 / 144), b = draw(1 / 12); expect(a.length).toBe(b.length); a.forEach((p, i) => expect(p.y).toBeCloseTo(b[i].y, 9));
});
test("pens never leave the paper, whatever the score", () => {
  const s = new Strip(wide); s.print([{ text: "wild wild", lie: 60 }, { text: "wild wild", lie: -60 }, { text: "wild wild", lie: 60 }]); s.finish();
  for (const p of s.lines[0]) expect(Math.abs(p.y)).toBeLessThan(1.4);
  const pen = new Pen(); for (let i = 0; i < 5000; i++) pen.move(1, 1 / 240); expect(pen.y).toBeCloseTo(1, 3);
});
test("the ink shows the verdict so far, and the last word shows the final one", () => {
  const s = new Strip(wide); s.print([{ text: "I", lie: 6 }, { text: " fold", lie: -2 }, { text: " never", lie: -10 }]);
  expect(s.words.map((w) => w.lie)).toEqual([6, 2, -2]);
});
