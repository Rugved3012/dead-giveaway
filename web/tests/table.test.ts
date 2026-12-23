import { expect, test } from "vitest";
import { spots } from "../src/cards.ts";
import { change, KINDS, stacks } from "../src/chips.ts";

test("every number card shows as many symbols as its number, the same upside down", () => {
  for (const [rank, n] of Object.entries({ A: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9, T: 10 })) {
    expect(spots(rank).length).toBe(n);
    expect(new Set(spots(rank).map(String)).size).toBe(n);
    if (rank !== "7") for (const [x, y] of spots(rank)) expect(spots(rank).some(([a, b]) => Math.abs(a - (1 - x)) < 1e-9 && Math.abs(b - (1 - y)) < 1e-9)).toBe(true);
  }
});
test("chips always add up to the amount", () => {
  for (let a = 0; a <= 2000; a++) {
    expect(change(a).reduce((s, k) => s + KINDS[k].worth, 0)).toBe(a);
    expect(stacks(a).reduce((s, p) => s + p.count * KINDS[p.kind].worth, 0)).toBe(a);
  }
});
