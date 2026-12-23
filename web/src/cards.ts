/** The deck: draws every card face once and keeps it as a picture for the table. */
import * as THREE from "three";

export const CARD = { w: 63, h: 88 }; // mm
const PX = 8, W = CARD.w * PX, H = CARD.h * PX, PAPER = "#f3eddd";
export const COLOUR: Record<string, string> = { s: "#1c1b1d", c: "#1c1b1d", h: "#a3231c", d: "#a3231c" };
const NAME: Record<string, string> = { T: "10" };

/** One suit symbol, drawn in a box from -0.5 to 0.5. */
export function pip(g: CanvasRenderingContext2D, suit: string, x: number, y: number, size: number, upsideDown = false) {
  g.save();
  g.translate(x, y);
  g.scale(size, upsideDown ? -size : size);
  g.beginPath();
  if (suit === "d") {
    g.moveTo(0, -0.52); g.quadraticCurveTo(0.17, -0.2, 0.4, 0); g.quadraticCurveTo(0.17, 0.2, 0, 0.52); g.quadraticCurveTo(-0.17, 0.2, -0.4, 0); g.quadraticCurveTo(-0.17, -0.2, 0, -0.52);
  } else if (suit === "h") {
    g.moveTo(0, 0.5); g.bezierCurveTo(-0.16, 0.24, -0.48, 0.02, -0.48, -0.21); g.bezierCurveTo(-0.48, -0.52, -0.1, -0.56, 0, -0.25); g.bezierCurveTo(0.1, -0.56, 0.48, -0.52, 0.48, -0.21); g.bezierCurveTo(0.48, 0.02, 0.16, 0.24, 0, 0.5);
  } else {
    if (suit === "s") {
      g.moveTo(0, -0.52); g.bezierCurveTo(0.14, -0.26, 0.47, -0.06, 0.47, 0.17); g.bezierCurveTo(0.47, 0.42, 0.14, 0.42, 0.03, 0.2); g.lineTo(-0.03, 0.2); g.bezierCurveTo(-0.14, 0.42, -0.47, 0.42, -0.47, 0.17); g.bezierCurveTo(-0.47, -0.06, -0.14, -0.26, 0, -0.52);
    } else for (const [a, b] of [[0, -0.26], [-0.25, 0.1], [0.25, 0.1]]) { g.moveTo(a + 0.225, b); g.arc(a, b, 0.225, 0, 7); }
    g.moveTo(-0.05, 0); g.quadraticCurveTo(0, 0.36, -0.2, 0.5); g.lineTo(0.2, 0.5); g.quadraticCurveTo(0, 0.36, 0.05, 0); g.closePath();
  }
  g.fill("nonzero");
  g.restore();
}

const A = 0.315, B = 0.5, C = 0.685; // columns
const SPOTS: Record<string, [number, number][]> = {
  A: [[B, 0.5]], "2": [[B, 0.2], [B, 0.8]], "3": [[B, 0.2], [B, 0.5], [B, 0.8]], "4": [[A, 0.2], [C, 0.2], [A, 0.8], [C, 0.8]],
  "5": [[A, 0.2], [C, 0.2], [B, 0.5], [A, 0.8], [C, 0.8]], "6": [[A, 0.2], [C, 0.2], [A, 0.5], [C, 0.5], [A, 0.8], [C, 0.8]],
  "7": [[A, 0.2], [C, 0.2], [B, 0.35], [A, 0.5], [C, 0.5], [A, 0.8], [C, 0.8]],
  "8": [[A, 0.2], [C, 0.2], [B, 0.35], [A, 0.5], [C, 0.5], [B, 0.65], [A, 0.8], [C, 0.8]],
  "9": [[A, 0.2], [C, 0.2], [A, 0.4], [C, 0.4], [B, 0.5], [A, 0.6], [C, 0.6], [A, 0.8], [C, 0.8]],
  T: [[A, 0.2], [C, 0.2], [B, 0.3], [A, 0.4], [C, 0.4], [A, 0.6], [C, 0.6], [B, 0.7], [A, 0.8], [C, 0.8]],
};
export const spots = (rank: string) => SPOTS[rank] ?? [];

function blank() {
  const c = document.createElement("canvas");
  c.width = W; c.height = H;
  const g = c.getContext("2d")!;
  g.fillStyle = PAPER;
  g.fillRect(0, 0, W, H);
  return { c, g };
}

/** Handled paper: faint fibres, and edges a little darker than the middle. */
function age(g: CanvasRenderingContext2D, seed: number) {
  let s = seed + 1;
  const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 1400; i++) { g.fillStyle = i % 2 ? "rgba(110,84,44,.05)" : "rgba(255,255,255,.10)"; g.fillRect(r() * W, r() * H, 1 + r() * 7, 1); }
  const v = g.createRadialGradient(W / 2, H / 2, W * 0.35, W / 2, H / 2, W * 0.95);
  v.addColorStop(0, "rgba(96,70,34,0)"); v.addColorStop(1, "rgba(96,70,34,.22)");
  g.fillStyle = v;
  g.fillRect(0, 0, W, H);
}

export function face(card: string, court?: CanvasImageSource) {
  const [rank, suit] = card, { c, g } = blank(), n = "23456789TJQKA".indexOf(rank) * 4 + "shdc".indexOf(suit);
  g.fillStyle = COLOUR[suit];
  const corner = () => {
    g.textAlign = "center"; g.textBaseline = "alphabetic"; g.font = '700 92px "Courier Prime", monospace';
    g.save(); g.translate(46, 84); if (rank === "T") g.scale(0.72, 1); g.fillText(NAME[rank] ?? rank, 0, 0); g.restore();
    pip(g, suit, 46, 124, 50);
  };
  const turned = (draw: () => void) => { draw(); g.save(); g.translate(W, H); g.rotate(Math.PI); draw(); g.restore(); };
  if (court) {
    const w = W * 0.7, h = (w * 3) / 4 * ((court as HTMLImageElement).naturalHeight ? ((court as HTMLImageElement).naturalHeight / (court as HTMLImageElement).naturalWidth) / 0.75 : 1);
    const tall = Math.min(h, H * 0.43);
    turned(() => { g.globalCompositeOperation = "multiply"; g.drawImage(court, (W - w) / 2, H / 2 - tall, w, tall); g.globalCompositeOperation = "source-over"; });
    g.strokeStyle = "#2a3658"; g.lineWidth = 3; g.strokeRect((W - w) / 2, H / 2 - tall, w, tall * 2);
  } else if ("JQK".includes(rank)) {
    g.textAlign = "center"; g.textBaseline = "middle"; g.font = '700 300px "Courier Prime", monospace';
    g.fillText(rank, W / 2, H / 2 + 20);
  }
  turned(corner);
  if (rank === "A") pip(g, suit, W / 2, H / 2, suit === "s" ? 230 : 180);
  else for (const [x, y] of spots(rank)) pip(g, suit, x * W, 0.5 * H + (y - 0.5) * H, 100, y > 0.5);
  age(g, n * 977 + 13);
  return c;
}

/** Until the painted back arrives: a simple crossed pattern that is the same upside down. */
export function backFace(art?: CanvasImageSource) {
  const { c, g } = blank();
  if (art) g.drawImage(art, 0, 0, W, H);
  else {
    g.fillStyle = "#7a2320"; g.fillRect(28, 28, W - 56, H - 56);
    g.save(); g.beginPath(); g.rect(28, 28, W - 56, H - 56); g.clip(); g.strokeStyle = "rgba(243,237,221,.55)"; g.lineWidth = 2;
    for (let i = -H; i < W + H; i += 17) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i + H, H); g.moveTo(i + H, 0); g.lineTo(i, H); g.stroke(); }
    g.restore();
  }
  age(g, 7);
  return c;
}

/** Rounded card with a little thickness, lying in the x-z plane with its face up. */
export function cardShape() {
  const r = 3.6, w = CARD.w / 2, h = CARD.h / 2, s = new THREE.Shape();
  s.moveTo(-w + r, -h); s.lineTo(w - r, -h); s.absarc(w - r, -h + r, r, -Math.PI / 2, 0); s.lineTo(w, h - r); s.absarc(w - r, h - r, r, 0, Math.PI / 2);
  s.lineTo(-w + r, h); s.absarc(-w + r, h - r, r, Math.PI / 2, Math.PI); s.lineTo(-w, -h + r); s.absarc(-w + r, -h + r, r, Math.PI, Math.PI * 1.5);
  const front = new THREE.ShapeGeometry(s, 6), p = front.attributes.position, uv = front.attributes.uv;
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / CARD.w + 0.5, p.getY(i) / CARD.h + 0.5);
  front.rotateX(-Math.PI / 2);
  return front;
}
