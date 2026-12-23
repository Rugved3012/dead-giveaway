/** Talks to the Python server on this computer, which holds the cards and runs the AI. */
export interface May { check: boolean; call: number; raise: boolean; min: number; max: number }
export interface Said { asked: string; said: string; move?: string; to?: number; all_in?: boolean }
/** The chance is null when the sentence claimed nothing, so there was nothing to compare. */
export interface Paper { words: [string, number, number][]; chance: number | null }
export interface Read { said: string; asked: string; move: string; claim: string; chance: number; truth: "lie" | "truth" | null; you: boolean | null; machine: boolean; listener: boolean; paper?: Paper }
export interface View {
  phase: "you" | "ai" | "read" | "over" | "end"; hand: number; name: string; machine: boolean; button: number; blinds: [number, number]; street: string;
  board: string[]; bets: [number, number]; stacks: [number, number]; pot: number; yours: string[]; folded: [boolean, boolean]; you_have: string | null;
  score: { counted: number; you: number; machine: number; listener: number }; may?: May; said?: Said; paper?: Paper;
  theirs?: string[]; they_have?: string | null; won?: [number, number]; showdown?: boolean; reads?: Read[];
  log: { street: string; seat: number; move: string; to: number; all_in: boolean }[];
}
export interface Status { ready: boolean; problem: string | null; people: string[]; playing: boolean }

export class Refused extends Error {}

export async function ask<T = View>(what: string, body: object = {}): Promise<T> {
  let r: Response;
  try { r = await fetch(`/api/${what}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }); }
  catch { throw new Error("The game lost its connection to the AI. Start Dead Giveaway again, your chips are not kept."); }
  const text = await r.text();
  let data: { error?: string };
  try { data = JSON.parse(text); } catch { throw new Error("The AI is not running. Start it with start.bat, then reload this page."); }
  if (r.status === 409) throw new Refused(data.error);
  if (!r.ok) throw new Error(data.error ?? `The AI answered with an error (${r.status}).`);
  return data as T;
}
