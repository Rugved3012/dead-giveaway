/** "Ten bluffs": recorded moments of the real AI, for everyone without the AI on their own computer. */
import type { Read } from "./api.ts";

/** One recorded moment. Nothing in it was used to train the lie detector. */
export interface Round {
  name: string; hole: [string, string]; board: string[]; pot: number; call: number; move: string; to: number; all_in?: boolean;
  asked: string; said: string; claim: string; chance: number; truth: "lie" | "truth"; listener: boolean;
  words: [string, number, number][]; lie: number;
}

/** Ten rounds with four to six lies, so that always pressing the same button does not win. */
export function pick(all: Round[], count = 10, random = Math.random): Round[] {
  const mix = <T>(list: T[]) => { const a = [...list]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const lies = Math.floor(count / 2) - 1 + Math.floor(random() * 3), kind = (t: Round["truth"], n: number) => {
    // Nobody says the same line twice in one game.
    const out: Round[] = [];
    for (const r of mix(all.filter((r) => r.truth === t))) if (out.length < n && !out.some((o) => o.said === r.said)) out.push(r);
    return out;
  };
  const a = kind("lie", lies), b = kind("truth", count).filter((r) => !a.some((o) => o.said === r.said)).slice(0, count - a.length);
  return mix([...a, ...b]);
}

export interface Tally { counted: number; you: number; machine: number; listener: number }
export function add(t: Tally, r: Round, bluffing: boolean): Tally {
  const lie = r.truth === "lie", ok = (x: boolean) => (x === lie ? 1 : 0);
  return { counted: t.counted + 1, you: t.you + ok(bluffing), machine: t.machine + ok(r.lie > 0.5), listener: t.listener + ok(r.listener) };
}

export const asRead = (r: Round, you: boolean): Read => ({ said: r.said, asked: r.asked, move: r.move, claim: r.claim, chance: r.chance, truth: r.truth, you, machine: r.lie > 0.5, listener: r.listener });

export function ending(t: Tally) {
  const best = Math.max(t.machine, t.listener);
  if (t.you > best) return `You read ${t.you} of ${t.counted}. You beat the machine.`;
  if (t.you === best) return `You read ${t.you} of ${t.counted}. Nobody did better.`;
  return `You read ${t.you} of ${t.counted}. ${t.machine >= t.listener ? "The machine" : "The AI that only listens"} got ${best}.`;
}
