/** Draws the chart paper of the lie detector on a canvas, which is also the picture on the paper in the 3D room. */
import { Strip } from "./trace.ts";

export const PAPER = { width: 1536, height: 708, pen: 1536 - 250 };
const INK = "#1d3a6b", RED = "#b3261e", SHEET = "#e9e4cf";
const LANE = [{ y: 214, tall: 150 }, { y: 585, tall: 74 }];
const BASE = 440;

export class Paper {
  /** Paper with everything on it, for the close-up. */
  readonly canvas = document.createElement("canvas");
  /** Only the ink, for the small paper in the room picture, which already has its own sheet. */
  readonly ink = document.createElement("canvas");
  readonly strip: Strip;
  /** How far the player has pulled the paper back to read older parts. */
  back = 0;
  /** Counts the drawings, so the room knows when the ink has changed. */
  drawn = 0;
  private g: CanvasRenderingContext2D;
  private page: CanvasRenderingContext2D;
  private grain: HTMLCanvasElement;

  constructor() {
    for (const c of [this.canvas, this.ink]) { c.width = PAPER.width; c.height = PAPER.height; }
    this.g = this.ink.getContext("2d")!;
    this.page = this.canvas.getContext("2d")!;
    this.g.font = this.font;
    this.strip = new Strip((t) => { this.g.font = this.font; return this.g.measureText(t).width; });
    this.grain = sheet();
    this.draw();
  }

  private font = '700 42px "Courier Prime", monospace';

  /** Where a pen touches the paper, from the top of the picture. */
  tip(pen: number) { return LANE[pen].y - this.strip.pens[pen].y * LANE[pen].tall; }

  draw() {
    this.drawn++;
    const { g, strip } = this, left = strip.length - this.back - PAPER.pen, seen = (x: number) => x > left - 900 && x < left + PAPER.width + 200;
    const shift = -(((left % this.grain.width) + this.grain.width) % this.grain.width);
    g.clearRect(0, 0, PAPER.width, PAPER.height);

    g.textBaseline = "alphabetic";
    g.font = this.font;
    for (const w of strip.words) if (seen(w.x) && w.x < strip.length) {
      // A word appears when the paper reaches the pens, letter by letter.
      g.save();
      g.beginPath();
      g.rect(0, 0, strip.length - left, PAPER.height);
      g.clip();
      g.fillStyle = w.lie > 0 ? RED : INK;
      g.globalAlpha = 0.9;
      g.fillText(w.text, w.x - left, BASE);
      g.restore();
    }
    g.lineJoin = g.lineCap = "round";
    strip.lines.forEach((line, i) => {
      const { y, tall } = LANE[i], from = lower(line, left - 10), to = lower(line, left + PAPER.width + 10);
      if (to - from < 2) return;
      g.lineWidth = i ? 3.2 : 4.2;
      let red: boolean | undefined;
      for (let k = from; k < to; k += 2) {
        const p = line[k], now = i === 0 && p.y > 0.02;
        if (now !== red) {
          if (red !== undefined) { g.lineTo(p.x - left, y - p.y * tall); g.stroke(); }
          g.beginPath();
          g.moveTo(p.x - left, y - p.y * tall);
          g.strokeStyle = now ? RED : INK;
          red = now;
        } else g.lineTo(p.x - left, y - p.y * tall);
      }
      g.stroke();
    });
    for (const s of strip.stamps) if (seen(s.x)) stamp(g, s.x - left, s.kind);
    this.page.clearRect(0, 0, PAPER.width, PAPER.height);
    for (let x = shift; x < PAPER.width; x += this.grain.width) this.page.drawImage(this.grain, x, 0);
    this.page.drawImage(this.ink, 0, 0);
  }
}

/** First point at or after x. The points are in order, so this can halve its way there. */
function lower(line: { x: number }[], x: number) {
  let a = 0, b = line.length;
  while (a < b) { const m = (a + b) >> 1; if (line[m].x < x) a = m + 1; else b = m; }
  return a;
}

/** One repeating piece of chart paper: printed grid, slightly uneven, with feed holes along both edges. */
function sheet() {
  const c = document.createElement("canvas"), g = c.getContext("2d")!, h = PAPER.height;
  c.width = 480;
  c.height = h;
  g.fillStyle = SHEET;
  g.fillRect(0, 0, 480, h);
  for (let n = 0; n < 9000; n++) {
    g.fillStyle = n % 2 ? "rgba(120,100,60,.05)" : "rgba(255,255,255,.09)";
    g.fillRect(Math.random() * 480, Math.random() * h, 1 + Math.random() * 3, 1);
  }
  for (const [every, colour, thick] of [[15, "rgba(142,104,72,.17)", 1], [60, "rgba(142,92,62,.36)", 1.5]] as const) {
    g.fillStyle = colour;
    for (let x = 0; x < 480; x += every) g.fillRect(x, 24, thick, h - 48);
    for (let y = 24; y <= h - 24; y += every) g.fillRect(0, y, 480, thick);
  }
  for (const { y } of LANE) { g.fillStyle = "rgba(142,92,62,.75)"; g.fillRect(0, y - 1, 480, 2); }
  g.globalCompositeOperation = "destination-out";
  for (let x = 20; x < 480; x += 40) for (const y of [12, h - 12]) { g.beginPath(); g.arc(x, y, 5, 0, 7); g.fill(); }
  return c;
}

function stamp(g: CanvasRenderingContext2D, x: number, kind: "lie" | "true" | "neither") {
  const word = { lie: "LIE", true: "TRUE", neither: "IN BETWEEN" }[kind], ink = kind === "lie" ? RED : INK;
  g.save();
  g.translate(x, LANE[0].y - 60);
  g.rotate(-0.14);
  g.globalAlpha = 0.82;
  g.font = `700 ${kind === "neither" ? 38 : 62}px "Courier Prime", monospace`;
  const w = g.measureText(word).width + 36;
  g.strokeStyle = g.fillStyle = ink;
  g.lineWidth = 6;
  g.strokeRect(-w / 2, -42, w, 84);
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.fillText(word, 0, 5);
  g.restore();
}
