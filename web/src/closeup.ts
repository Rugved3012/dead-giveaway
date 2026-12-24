/** The cut to the lie detector: the paper runs, the pens write, and the verdict is typed underneath. */
import { machineSays } from "./words.ts";
import { PAPER, type Paper } from "./paper.ts";
import type { Paper as Marks } from "./api.ts";
import { calm } from "./room.ts";
import { sound } from "./sound.ts";

/** In pixels of the close-up picture: the two pivots the pens turn on, and the paper. */
const PIVOT = [[1390, 290], [1390, 625]], SHEET = { width: 1294, top: 156, height: 626 };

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
    const desk = document.createElement("div");
    desk.className = "desk";
    const sheet = document.createElement("div");
    sheet.className = "sheet";
    paper.canvas.setAttribute("aria-hidden", "true");
    sheet.append(paper.canvas);
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", `0 0 1664 936`);
    svg.setAttribute("aria-hidden", "true");
    svg.innerHTML = `<defs><linearGradient id="steel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f1e6d0"/><stop offset=".45" stop-color="#a1978a"/><stop offset="1" stop-color="#4b443c"/></linearGradient></defs>`;
    for (const [x, y] of PIVOT) {
      const p = document.createElementNS(svg.namespaceURI, "polygon") as SVGPolygonElement, cap = document.createElementNS(svg.namespaceURI, "circle");
      for (const [k, v] of Object.entries({ cx: x, cy: y, r: 13, fill: "url(#steel)", stroke: "#3b332a", "stroke-width": 1.5 })) cap.setAttribute(k, String(v));
      svg.append(p, cap);
      this.arms.push(p);
    }
    this.verdict.className = "verdict";
    this.verdict.setAttribute("role", "status");
    this.go.textContent = "Back to the table";
    this.go.className = "plain";
    this.go.onclick = () => this.leave?.();
    const foot = document.createElement("div");
    foot.className = "foot";
    foot.append(this.verdict, this.go);
    // What each pen shows, on embossed label tape stuck beside it.
    const labels = [["Lying", "37%"], ["Likes its hand", "73%"]].map(([text, top]) => { const l = document.createElement("span"); l.className = "tape"; l.textContent = text; l.style.top = top; return l; });
    // The makers' names, stuck on their machine.
    const makers = document.createElement("span");
    makers.className = "tape makers"; makers.textContent = "Nikita & Rugved";
    desk.append(sheet, svg, ...labels, makers);
    this.box.append(desk, foot);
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
    this.verdict.classList.toggle("red", (marks.chance ?? 0) > 0.55);
    this.go.hidden = false;
    this.go.focus({ preventScroll: true });
    await new Promise<void>((ok) => (this.leave = ok));
    this.box.hidden = true;
    this.open = false;
  }

  private last = 0;
  frame() {
    if (!this.open) return;
    const x = SHEET.width * (PAPER.pen / PAPER.width);
    PIVOT.forEach(([px, py], i) => {
      const y = SHEET.top + (this.paper.tip(i) / PAPER.height) * SHEET.height;
      this.arms[i].setAttribute("points", `${px + 24},${py - 6} ${px + 24},${py + 6} ${x},${y + 1.8} ${x - 6},${y} ${x},${y - 1.8}`);
    });
    const y = this.paper.strip.pens[0].y, speed = Math.abs(y - this.last);
    if (speed > 0.012) sound.pen(speed * 6);
    this.last = y;
  }
}
