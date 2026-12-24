import "@fontsource/courier-prime/400.css";
import "@fontsource/courier-prime/700.css";
import "@fontsource-variable/sofia-sans-semi-condensed/index.css";
import "./style.css";
import { ask, Refused, type Read, type Status, type View } from "./api.ts";
import { CloseUp } from "./closeup.ts";
import { Paper } from "./paper.ts";
import { calm, Room, SPOT } from "./room.ts";
import { quiet, setQuiet, sound, speak } from "./sound.ts";
import { deed, marking, result } from "./words.ts";
import { add, asRead, ending, pick, type Round, type Tally } from "./rounds.ts";
import shot from "./camera.json";

const PEOPLE = [["Vera", "Says little. Means less."], ["Duke", "Loud, fearless, loves a big bet."], ["Mina", "So friendly you forget your chips."], ["Otto", "Forty years at this table."]] as const;
const stage = document.querySelector<HTMLElement>("#stage")!;
const make = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = "", text = "") => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };
const sleep = (ms: number) => new Promise((ok) => setTimeout(ok, ms));

const canvas = make("canvas", "room"), view = make("div", "view"), hud = make("div", "hud"), room = new Room(canvas), paper = new Paper(), closeup = new CloseUp(paper);
canvas.setAttribute("aria-hidden", "true");
const talk = make("div", "talk"), line = make("p", "line"), did = make("p", "did"), asked = make("p", "asked"), reads = make("div", "reads");
talk.setAttribute("aria-live", "polite");
talk.append(asked, line, did, reads);
const moves = make("div", "moves"), score = make("table", "score"), news = make("div", "news"), tags = new Map<string, HTMLElement>(), mute = make("button", "plain mute");
hud.append(score, talk, news, moves, mute);
view.append(canvas);
stage.append(view, hud, closeup.box);
mute.onclick = () => { setQuiet(!quiet); mute.textContent = quiet ? "Sound on" : "Sound off"; };
mute.textContent = quiet ? "Sound on" : "Sound off";

/** On an upright screen the table fills the upper part, the words stand below it, and the far left of the table is out of sight. */
let tall = false;
const potSpot = () => (tall ? ([520, 720] as const) : SPOT.pot);

/** A number next to a pile of chips. */
function tag(key: string, text: string, [x, y]: readonly number[]) {
  let t = tags.get(key);
  if (!t) { t = make("span", "tag"); tags.set(key, t); view.append(t); }
  t.textContent = text;
  t.style.left = `${(x / shot.width) * 100}%`;
  t.style.top = `${(y / shot.height) * 100}%`;
}

let busy = false, current: View, before: View | undefined;

function button(text: string, key: string, go: () => void, cls = "") {
  const b = make("button", cls), k = make("kbd", "", key);
  b.append(make("span", "", text), k);
  b.dataset.key = key.toLowerCase();
  b.onclick = go;
  return b;
}

/** Any step that asks the server. One at a time, and a problem is shown where the player is looking. */
async function step(what: string, body: object = {}) {
  if (busy) return;
  busy = true;
  moves.replaceChildren();
  reads.replaceChildren();
  try { await show(await ask(what, body)); } catch (e) {
    if (e instanceof Refused) await show(await ask("view"));
    else trouble((e as Error).message, () => step("view"));
  } finally { busy = false; }
  if (current?.phase === "ai") void aiTurn();
}

function trouble(text: string, again: () => void) {
  news.replaceChildren(make("p", "", text));
  const b = make("button", "", "Try again");
  b.onclick = () => { news.replaceChildren(); again(); };
  news.append(b);
}

async function aiTurn() {
  if (busy) return;
  busy = true;
  did.textContent = `${current.name} looks at the cards`;
  asked.textContent = line.textContent = "";
  try {
    const [v] = await Promise.all([ask("turn"), sleep(900)]);
    await show(v, true);
  } catch (e) { trouble((e as Error).message, () => step("view")); } finally { busy = false; }
  if (current.phase === "ai") void aiTurn();
}

async function show(v: View, spoken = false) {
  before = current;
  current = v;
  const fresh = !before || before.hand !== v.hand || before.name !== v.name, over = v.phase === "over" || v.phase === "end";
  if (fresh) {
    room.board([]); room.yours(null); room.theirs(false);
    asked.textContent = line.textContent = did.textContent = "";
    news.replaceChildren();
    [0, 0.13, 0.26, 0.4].forEach((t) => sound.card(t));
  }
  if (!over || v.showdown) room.board(v.board);
  room.yours(v.yours);
  room.theirs(true, over ? v.theirs : undefined);
  chips(v);
  if (before && !fresh && v.board.length > before.board.length) for (let i = before.board.length; i < v.board.length; i++) sound.card(i * 0.13);
  points(v.score);

  if (spoken && v.said) {
    const s = v.said;
    asked.textContent = `“${s.asked}”`;
    did.textContent = deed(v.name, s);
    if (s.move === "raise" || s.move === "call") sound.chips(4);
    await say(v.name, s.said);
  }
  if (v.phase === "read") guess(v);
  else if (v.phase === "you") bet(v);
  else if (over) await finish(v);
}

/** Types the sentence at the speed of the voice while the mouth moves. */
async function say(name: string, text: string) {
  line.textContent = "";
  room.talking = true;
  const voice = speak(name, text), long = text.length * 46, start = performance.now();
  await new Promise<void>((ok) => {
    const type = () => {
      const n = calm() ? text.length : Math.ceil(((performance.now() - start) / long) * text.length);
      line.textContent = `“${text.slice(0, n)}${n >= text.length ? "”" : ""}`;
      if (n < text.length) requestAnimationFrame(type); else ok();
    };
    type();
  });
  await voice;
  room.talking = false;
}

function chips(v: View) {
  const over = v.phase === "over" || v.phase === "end", lying = v.pot - v.bets[0] - v.bets[1];
  if (over) for (const k of ["pot", "yourBet", "theirBet"]) room.pile(k, 0, [0, 0]);
  else {
    room.pile("pot", lying, potSpot(), before && v.street !== before.street ? SPOT.yourBet : undefined);
    room.pile("yourBet", v.bets[0], SPOT.yourBet, SPOT.yourChips);
    room.pile("theirBet", v.bets[1], SPOT.theirBet, SPOT.theirChips);
  }
  room.pile("yourChips", v.stacks[0], SPOT.yourChips, over && v.won?.[0] ? potSpot() : undefined);
  room.pile("theirChips", v.stacks[1], SPOT.theirChips, over && v.won?.[1] ? potSpot() : undefined);
  tag("yours", `You ${v.stacks[0]}`, [SPOT.yourChips[0] - 2, SPOT.yourChips[1] + 62]);
  tag("theirs", `${v.name} ${v.stacks[1]}`, [SPOT.theirChips[0] + 112, SPOT.theirChips[1] + 6]);
  tag("pot", !over && lying ? `Pot ${lying}` : "", [potSpot()[0], potSpot()[1] + 34]);
  tag("yourBet", !over && v.bets[0] ? String(v.bets[0]) : "", [SPOT.yourBet[0] - 20, SPOT.yourBet[1] + 50]);
  tag("theirBet", !over && v.bets[1] ? String(v.bets[1]) : "", [SPOT.theirBet[0] - 84, SPOT.theirBet[1] - 8]);
}

function points({ counted, you, machine, listener }: Tally) {
  score.hidden = !counted;
  score.replaceChildren(make("caption", "", "Right reads"));
  for (const [who, n] of [["You", you], ["The machine", machine], ["An AI that only listens", listener]] as const) {
    const r = make("tr");
    r.append(make("th", "", who), make("td", "", `${n} of ${counted}`));
    score.append(r);
  }
}

function guess(v: View) {
  const done = async (bluffing: boolean) => {
    if (busy) return;
    busy = true;
    reads.replaceChildren();
    try {
      const next = await ask("guess", { bluffing });
      if (next.paper) await closeup.run(next.paper, v.name);
      await show(next);
    } catch (e) { trouble((e as Error).message, () => step("view")); } finally { busy = false; }
    if (current.phase === "ai") void aiTurn();
  };
  reads.replaceChildren(button("Bluffing", "B", () => done(true), "red"), button("Has it", "H", () => done(false)));
}

function bet(v: View) {
  const may = v.may!, act = (move: string, to = 0) => { if (move === "call" || move === "raise") sound.chips(3); void step("act", { move, to }); };
  const row = make("div", "row");
  row.append(button("Fold", "F", () => act("fold")), may.check ? button("Check", "C", () => act("check")) : button(may.call >= v.stacks[0] ? `All in, ${may.call}` : `Call ${may.call}`, "C", () => act("call")));
  if (may.raise) {
    const start = Math.min(may.max, Math.max(may.min, Math.round((Math.max(...v.bets) + (v.pot + may.call) * 0.6) / 5) * 5)), size = make("input");
    Object.assign(size, { type: "range", min: String(may.min), max: String(may.max), step: "1", value: String(start) });
    size.setAttribute("aria-label", "How much to raise to");
    const raise = button("", "R", () => act("raise", Number(size.value))), words = () => {
      const n = Number(size.value);
      raise.firstElementChild!.textContent = n === may.max ? `All in, ${n}` : Math.max(...v.bets) ? `Raise to ${n}` : `Bet ${n}`;
    };
    size.oninput = () => { if (Number(size.value) !== may.max) size.value = String(Math.max(may.min, Math.round(Number(size.value) / 5) * 5)); words(); };
    words();
    row.append(raise);
    moves.replaceChildren(size, row);
  } else moves.replaceChildren(row);
}

async function finish(v: View) {
  await sleep(calm() ? 0 : v.showdown ? 900 : 300);
  if (v.won?.[0] || v.won?.[1]) sound.chips(6);
  line.textContent = asked.textContent = did.textContent = "";
  const list = make("ul"), last = v.reads?.filter((r) => r.you !== null) ?? [];
  for (const r of [...last].reverse()) list.append(marked(r, v.name));
  if (last.length && v.machine) { paper.strip.stamp(last.at(-1)!.truth === "lie" ? "lie" : last.at(-1)!.truth ? "true" : "neither"); paper.draw(); sound.stamp(); }
  news.replaceChildren(make("h2", "", result(v)), list);
  if (v.phase === "end") {
    news.prepend(make("p", "", v.stacks[0] ? `${v.name} is out of chips. The night is yours.` : "You are out of chips."));
    news.append(button("Play someone else", "Space", welcome));
  } else news.append(button("Next hand", "Space", () => step("deal")));
  points(v.score);
}

/** What was said, whether it was true, and whether you saw it. */
function marked(r: Read, name: string) {
  const item = make("li");
  const what = make("span", r.truth ? "" : "faint");
  what.append(make("i", r.truth === "lie" ? "red" : "", marking(r, name)));
  if (r.truth) what.append(make("b", "", r.you === (r.truth === "lie") ? " You read it right." : " It fooled you."));
  item.append(make("q", "", r.said), what);
  return item;
}

function clear() {
  room.board([]); room.yours(null); room.theirs(false);
  for (const k of ["pot", "yourBet", "theirBet", "yourChips", "theirChips"]) room.pile(k, 0, [0, 0]);
  tags.forEach((t) => (t.textContent = ""));
  for (const e of [asked, line, did, news, moves, reads]) e.replaceChildren();
}

/** Ten recorded moments: hear it, make your read, see the paper, see the cards. */
async function tenBluffs() {
  let rounds: Round[], tally: Tally = { counted: 0, you: 0, machine: 0, listener: 0 };
  try { rounds = pick(await (await fetch(`${import.meta.env.BASE_URL}rounds.json`)).json()); } catch { return trouble("The recorded rounds could not be loaded.", tenBluffs); }
  score.hidden = true;
  let sitting = "";
  for (const [i, r] of rounds.entries()) {
    clear();
    if (r.name !== sitting) { room.seat(r.name); sitting = r.name; await sleep(calm() ? 0 : 700); }
    room.theirs(true); room.board(r.board);
    r.board.forEach((_, n) => sound.card(n * 0.13));
    room.pile("pot", r.pot, potSpot());
    tag("pot", `Pot ${r.pot}`, [potSpot()[0], potSpot()[1] + 34]);
    tag("yours", `${i + 1} of ${rounds.length}`, tall ? [520, 850] : [208, 800]);
    asked.textContent = `“${r.asked}”`;
    await sleep(calm() ? 0 : 900);
    did.textContent = deed(r.name, r, r.call);
    if (r.move === "raise" || r.move === "call") { sound.chips(4); room.pile("theirBet", r.to || r.call, SPOT.theirBet, SPOT.theirChips); tag("theirBet", String(r.to || r.call), [SPOT.theirBet[0] - 84, SPOT.theirBet[1] - 8]); }
    await say(r.name, r.said);
    const bluffing = await new Promise<boolean>((ok) => reads.replaceChildren(button("Bluffing", "B", () => ok(true), "red"), button("Has it", "H", () => ok(false))));
    reads.replaceChildren();
    await closeup.run({ words: r.words, chance: r.lie }, r.name);
    tally = add(tally, r, bluffing);
    line.textContent = asked.textContent = did.textContent = "";
    room.theirs(true, r.hole);
    sound.card();
    paper.strip.stamp(r.truth === "lie" ? "lie" : "true"); paper.draw(); sound.stamp();
    points(tally);
    const list = make("ul"), last = i === rounds.length - 1;
    list.append(marked(asRead(r, bluffing), r.name));
    await new Promise<void>((ok) => {
      news.replaceChildren(list, button(last ? "See how you did" : "Next", "Space", ok));
    });
  }
  clear();
  news.replaceChildren(make("h2", "", ending(tally)), make("p", "", "Every line was made up by the AI on its own. Nobody told it when to lie, and the machine had never seen these ten hands."), button("Ten more", "Space", tenBluffs), button("Leave the table", "L", welcome), credit());
}

/** Who built this, with a way to find them. */
function credit() {
  const line = make("p", "credit", "Built by ");
  [["Nikita Kaner", "https://github.com/nikitaa679"], ["Rugved Korhale", "https://github.com/Rugved3012"]].forEach(([who, where], i) => {
    const a = make("a", "", who);
    Object.assign(a, { href: where, target: "_blank", rel: "noopener" });
    line.append(i ? " and " : "", a);
  });
  return line;
}

/** Before the match: an empty chair and four photographs on the table. */
function welcome() {
  room.seat("");
  clear();
  score.hidden = true;
  const box = make("div", "welcome"), title = make("h1", "", "Dead Giveaway"), about = make("p", "", "Beat an AI at poker. It will lie to your face. The machine on the table can read its mind."), photos = make("div", "photos");
  const ten = make("button", "ticket", "Or spot ten bluffs"), foot = make("div", "choices");
  ten.onclick = () => { box.remove(); void tenBluffs(); };
  const wait = make("p", "wait"), off = make("label", "switch"), tick = make("input");
  tick.type = "checkbox"; tick.checked = true;
  off.append(tick, make("span", "", "Lie detector on"));
  PEOPLE.forEach(([name, says], i) => {
    const b = make("button", "photo"), pic = make("img");
    pic.src = `${import.meta.env.BASE_URL}photos/${name.toLowerCase()}.webp`; pic.alt = "";
    b.append(pic, make("strong", "", name), make("small", "", says));
    b.style.setProperty("--turn", `${[-2.2, 1.1, -0.7, 2.4][i]}deg`);
    b.onclick = () => { box.remove(); room.seat(name); void step("new", { opponent: name, machine: tick.checked }); };
    b.disabled = true;
    photos.append(b);
  });
  foot.append(off, ten);
  box.append(title, credit(), about, wait, photos, foot);
  hud.append(box);
  const look = async () => {
    if (!box.isConnected) return;
    try {
      const s = await ask<Status>("status");
      if (s.problem) { wait.textContent = `The AI could not start. ${s.problem}`; return; }
      wait.textContent = s.ready ? "Who sits down?" : "The AI is waking up. This takes about half a minute.";
      photos.querySelectorAll("button").forEach((b) => (b.disabled = !s.ready));
      if (s.ready) return;
    } catch {
      // Online there is no AI behind the page, only the recorded rounds.
      const code = make("a", "", "the AI on your own computer");
      Object.assign(code, { href: "https://github.com/Rugved3012/dead-giveaway", target: "_blank", rel: "noopener" });
      wait.replaceChildren("A full match needs ", code, ". Here you can spot ten of its bluffs.");
      off.hidden = true;
      ten.textContent = "Spot ten bluffs";
      photos.querySelectorAll("button").forEach((b) => { b.disabled = false; b.onclick = ten.onclick; });
      return;
    }
    setTimeout(look, 1200);
  };
  void look();
}

addEventListener("keydown", (e) => {
  if (e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
  const key = e.key === " " ? "space" : e.key.toLowerCase(), b = [...stage.querySelectorAll<HTMLButtonElement>("button[data-key]")].find((x) => x.dataset.key === key && !closeup.open);
  if (b) { e.preventDefault(); b.click(); }
});

function fit() {
  tall = innerHeight > innerWidth * 1.05;
  stage.classList.toggle("tall", tall);
  const w = tall ? Math.max(innerWidth, (innerHeight * 0.48 * shot.width) / shot.height) : Math.min(innerWidth, (innerHeight * shot.width) / shot.height);
  stage.style.setProperty("--w", `${w}px`);
  // How far the picture slides left: far enough to have the rival in the middle, or the pens of the machine.
  for (const [name, middle] of [["--rival", 0.475], ["--pens", 0.8]] as const) stage.style.setProperty(name, `${tall ? Math.min(0, Math.max(innerWidth - w, innerWidth / 2 - w * middle)) : 0}px`);
  room.size(w, (w * shot.height) / shot.width);
}
addEventListener("resize", fit);

await Promise.all(['400 20px "Courier Prime"', '700 42px "Courier Prime"', '600 18px "Sofia Sans Semi Condensed Variable"'].map((f) => document.fonts.load(f)));
await room.load(PEOPLE.map(([n]) => n));
room.paper(paper);
paper.draw();
fit();
welcome();
let last = performance.now();
const loop = (now: number) => {
  requestAnimationFrame(loop);
  // The film grain changes 18 times a second. While nothing else moves, drawing more often would only slow the AI down.
  if (room.quiet && !paper.strip.running && !closeup.open && now - last < 1000 / 18 - 4) return;
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  if (paper.strip.running) { paper.strip.tick(dt); paper.draw(); }
  closeup.frame();
  if (!closeup.open) room.frame(dt, paper);
};
requestAnimationFrame(loop);
if (import.meta.env.DEV) Object.assign(window, { game: { room, paper, closeup, get view() { return current; } } });
