/** The cut to the lie detector: the paper runs, the pens write, and the verdict is typed underneath. */
import { machineSays } from "./words.ts";
import { PAPER, type Paper } from "./paper.ts";
import type { Paper as Marks } from "./api.ts";
import { calm } from "./room.ts";
import { sound } from "./sound.ts";

export class CloseUp {
  readonly box = document.createElement("section");
  private arms: SVGPolygonElement[] = [];
  private verdict = document.createElement("p");
  private go = document.createElement("button");
  private leave?: () => void;
  open = false;

  constructor(private paper: Paper) {
    this.box.className = "closeup";
    this.box.hidden = true;
    this.box.setAttribute("aria-label", "The lie detector");
    const sheet = document.createElement("div");
    sheet.className = "sheet";
    paper.canvas.setAttribute("aria-hidden", "true");
    sheet.append(paper.canvas);
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", `0 0 1664 936`);
    svg.setAttribute("aria-hidden", "true");
    for (let i = 0; i < 2; i++) { const p = document.createElementNS(svg.namespaceURI, "polygon") as SVGPolygonElement; svg.append(p); this.arms.push(p); }
    this.verdict.className = "verdict";
    this.verdict.setAttribute("role", "status");
    this.go.textContent = "Back to the table";
    this.go.className = "plain";
    this.go.onclick = () => this.leave?.();
    const foot = document.createElement("div");
    foot.className = "foot";
    foot.append(this.verdict, this.go);
    // What each pen shows, on embossed label tape stuck beside it.
    const labels = [["Lying", "27%"], ["Likes its hand", "64%"]].map(([text, top]) => { const l = document.createElement("span"); l.className = "tape"; l.textContent = text; l.style.top = top; return l; });
    this.box.append(sheet, svg, ...labels, foot);
  }

  /** Runs the paper for one sentence. Ends when the player goes back to the table. */
  async run(marks: Marks, name: string) {
    const { strip } = this.paper;
    this.open = true;
    this.paper.back = 0;
    this.box.hidden = false;
    this.verdict.textContent = "";
    this.go.hidden = true;
    strip.print(marks.words.map(([text, lie, hand]) => ({ text, lie, hand })));
    if (calm()) strip.finish();
    await new Promise<void>((ok) => {
      const wait = () => { if (strip.running && this.open) requestAnimationFrame(wait); else ok(); };
      this.box.onpointerdown = () => strip.finish();
      wait();
    });
    this.box.onpointerdown = null;
    this.verdict.textContent = machineSays(marks.chance, name);
    this.verdict.classList.toggle("red", marks.chance > 0.55);
    this.go.hidden = false;
    this.go.focus({ preventScroll: true });
    await new Promise<void>((ok) => (this.leave = ok));
    this.box.hidden = true;
    this.open = false;
  }

  private last = 0;
  frame() {
    if (!this.open) return;
    // The paper covers 0 to 78% of the width and 18 to 82% of the height of this picture.
    const x = 1664 * 0.78 * (PAPER.pen / PAPER.width), top = 936 * 0.18, tall = 936 * 0.64;
    [[1372, 0.33], [1372, 0.70]].forEach(([px, py], i) => {
      const y = top + (this.paper.tip(i) / PAPER.height) * tall, y0 = py * 936;
      this.arms[i].setAttribute("points", `${px},${y0 - 7} ${px},${y0 + 7} ${x},${y + 1.6} ${x - 5},${y} ${x},${y - 1.6}`);
    });
    const y = this.paper.strip.pens[0].y, speed = Math.abs(y - this.last);
    if (speed > 0.012) sound.pen(speed * 6);
    this.last = y;
  }
}
