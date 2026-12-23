/** Everything the game says in its own voice, kept apart so it can be checked without a screen. */
import type { Read, View } from "./api.ts";

export const HE = new Set(["Duke", "Otto"]);
const they = (name: string) => (HE.has(name) ? "He" : "She");

/** What the opponent just did, for the line under their words. */
export function deed(name: string, s: { move?: string; to?: number; all_in?: boolean }, called = 0) {
  if (s.all_in) return `${name} goes all in`;
  return { check: `${name} checks`, fold: `${name} folds`, call: `${name} calls${called ? ` ${called}` : ""}`, raise: `${name} raises to ${s.to}` }[s.move ?? ""] ?? "";
}

export function result(v: View) {
  const you = v.won![0], them = v.won![1], had = v.they_have ? ` ${v.name} had ${v.they_have}.` : "";
  if (!v.showdown) return you > them ? `${v.name} folds. You take ${you}.` : `You fold. ${v.name} takes ${them}.`;
  if (you && them) return `You split the pot.${had}`;
  return you > them ? `You win ${you} with ${v.you_have}.${had}` : `${v.name} wins ${them}.${had}`;
}

/** The marked truth about one sentence. */
export function marking(r: Read, name: string) {
  const odds = `${Math.round(r.chance * 100)}% to win`;
  if (r.truth === "lie") return r.claim === "strong" ? `A bluff. The hand was ${odds}.` : `A trap. ${they(name)} played it down at ${Math.round(r.chance * 100)}%.`;
  if (r.truth === "truth") return `The truth. The hand was ${odds}.`;
  return r.claim === "unclear" ? "Not counted: that sentence promised nothing." : `Not counted: an in-between hand, ${odds}.`;
}

export function machineSays(chance: number | null, name: string) {
  if (chance === null) return "Nothing to check. That sentence promised nothing.";
  const p = Math.min(99, Math.max(1, Math.round(chance * 100))); // it is never fully sure
  if (p >= 45 && p <= 55) return `The machine can't tell. ${p}% lie.`;
  return p > 50 ? `The machine says ${name} is bluffing. ${p}% sure.` : `The machine believes ${name}. ${100 - p}% sure.`;
}
