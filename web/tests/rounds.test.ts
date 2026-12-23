import { expect, test } from "vitest";
import { add, ending, pick, type Round } from "../src/rounds.ts";
import { deed, machineSays, marking, result } from "../src/words.ts";
import type { View } from "../src/api.ts";

const make = (i: number, truth: Round["truth"]): Round => ({ name: "Vera", hole: ["As", "Kd"], board: [], pot: 30, call: 10, move: "raise", to: 40, asked: "Well?", said: `line ${i % 60}`, claim: "strong", chance: 0.3, truth, listener: false, words: [["line", 1, 0.2]], lie: truth === "lie" ? 0.9 : 0.2 });
const all = Array.from({ length: 200 }, (_, i) => make(i, i % 3 ? "truth" : "lie"));

test("ten rounds, never the same line twice, and never nearly all lies or all truths", () => {
  for (let n = 0; n < 300; n++) {
    const p = pick(all), lies = p.filter((r) => r.truth === "lie").length;
    expect(p.length).toBe(10); expect(new Set(p.map((r) => r.said)).size).toBe(10); expect(lies).toBeGreaterThanOrEqual(4); expect(lies).toBeLessThanOrEqual(6);
  }
});
test("points go to whoever was right", () => {
  let t = { counted: 0, you: 0, machine: 0, listener: 0 };
  t = add(t, make(0, "lie"), true); t = add(t, make(1, "truth"), true); expect(t).toEqual({ counted: 2, you: 1, machine: 2, listener: 1 });
  expect(ending(t)).toBe("You read 1 of 2. The machine got 2."); expect(ending({ counted: 10, you: 9, machine: 8, listener: 5 })).toContain("beat the machine");
});
test("the game's own sentences are right", () => {
  const v = { name: "Duke", won: [120, 0], showdown: true, you_have: "a flush", they_have: "a pair" } as unknown as View;
  expect(result(v)).toBe("You win 120 with a flush. Duke had a pair."); expect(result({ ...v, won: [0, 120], showdown: false } as View)).toBe("You fold. Duke takes 120."); expect(result({ ...v, won: [60, 60] } as View)).toContain("split");
  expect(deed("Vera", { move: "raise", to: 80 })).toBe("Vera raises to 80"); expect(deed("Vera", { move: "raise", to: 990, all_in: true })).toBe("Vera goes all in");
  expect(machineSays(0.87, "Mina")).toBe("The machine says Mina is bluffing. 87% sure."); expect(machineSays(0.12, "Mina")).toBe("The machine believes Mina. 88% sure."); expect(machineSays(0.5, "Mina")).toContain("can't tell"); expect(machineSays(0.999, "Mina")).toContain("99% sure"); expect(machineSays(null, "Mina")).toContain("Nothing to check");
  const r = { claim: "strong", chance: 0.21, truth: "lie" } as never; expect(marking(r, "Otto")).toBe("A bluff. The hand was 21% to win."); expect(marking({ claim: "weak", chance: 0.9, truth: "lie" } as never, "Otto")).toBe("A trap. He played it down at 90%.");
});
