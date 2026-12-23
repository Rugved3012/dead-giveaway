/** Clay chips: which ones make up an amount, and how they look. */
import * as THREE from "three";

export const CHIP = { r: 19.5, h: 3.4 }; // mm
export const KINDS = [
  { worth: 100, body: "#26272b", mark: "#d9cfb4" },
  { worth: 25, body: "#7d2320", mark: "#e2d6b8" },
  { worth: 5, body: "#d8cba9", mark: "#26406b" },
  { worth: 1, body: "#5b6b4c", mark: "#d8cba9" },
] as const;

/** Chips for an amount, big ones first, but never so few that a stack looks poor. */
export function change(amount: number) {
  const out: number[] = [];
  let left = Math.max(0, Math.round(amount));
  KINDS.forEach(({ worth }, k) => {
    // Keep some of the value for smaller chips, as a real player would.
    const keep = k === 0 ? Math.min(left * 0.35, 300) : k === 1 ? Math.min(left * 0.25, 60) : 0;
    const n = Math.floor((left - keep) / worth);
    for (let i = 0; i < n; i++) out.push(k);
    left -= n * worth;
  });
  return out;
}

/** The chips of one amount as stacks of the same kind, at most `tall` high. */
export function stacks(amount: number, tall = 14) {
  const kinds = change(amount), out: { kind: number; count: number }[] = [];
  for (const k of [0, 1, 2, 3]) for (let n = kinds.filter((x) => x === k).length; n > 0; n -= tall) out.push({ kind: k, count: Math.min(n, tall) });
  return out;
}

function top(kind: number) {
  const { body, mark } = KINDS[kind], c = document.createElement("canvas"), n = 256, g = c.getContext("2d")!;
  c.width = c.height = n;
  g.fillStyle = body; g.fillRect(0, 0, n, n);
  g.translate(n / 2, n / 2);
  g.fillStyle = mark;
  for (let i = 0; i < 6; i++) { g.rotate(Math.PI / 3); g.fillRect(-17, -n / 2, 34, 30); }
  g.strokeStyle = mark; g.lineWidth = 3; g.globalAlpha = 0.8;
  g.beginPath(); g.arc(0, 0, 80, 0, 7); g.stroke();
  g.setLineDash([9, 8]); g.beginPath(); g.arc(0, 0, 88, 0, 7); g.stroke(); g.setLineDash([]);
  g.globalAlpha = 1; g.textAlign = "center"; g.textBaseline = "middle"; g.font = '700 74px "Courier Prime", monospace';
  g.fillText(String(KINDS[kind].worth), 0, 8);
  grime(g, n);
  return c;
}
function side(kind: number) {
  const { body, mark } = KINDS[kind], c = document.createElement("canvas"), g = c.getContext("2d")!;
  c.width = 768; c.height = 32;
  g.fillStyle = body; g.fillRect(0, 0, 768, 32);
  g.fillStyle = mark;
  for (let i = 0; i < 6; i++) g.fillRect(i * 128 + 40, 0, 46, 32);
  const v = g.createLinearGradient(0, 0, 0, 32);
  v.addColorStop(0, "rgba(255,240,210,.18)"); v.addColorStop(0.25, "rgba(0,0,0,0)"); v.addColorStop(0.75, "rgba(0,0,0,.12)"); v.addColorStop(1, "rgba(0,0,0,.6)");
  g.fillStyle = v; g.fillRect(0, 0, 768, 32);
  return c;
}
function grime(g: CanvasRenderingContext2D, n: number) {
  for (let i = 0; i < 900; i++) { g.fillStyle = i % 2 ? "rgba(0,0,0,.07)" : "rgba(255,240,210,.05)"; const a = Math.random() * 7, r = Math.random() * n / 2; g.fillRect(Math.cos(a) * r, Math.sin(a) * r, 3, 2); }
}

export class ChipBox {
  readonly shape = new THREE.CylinderGeometry(CHIP.r, CHIP.r, CHIP.h * 0.96, 40);
  readonly looks = KINDS.map((_, k) => {
    const paint = (c: HTMLCanvasElement) => { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return new THREE.MeshStandardMaterial({ map: t, roughness: 0.72 }); };
    const s = paint(side(k)), t = paint(top(k));
    return [s, t, t];
  });
  /** One group of stacks for an amount. The same amount always looks the same. */
  build(amount: number, tall = 14) {
    const group = new THREE.Group(), all = stacks(amount, tall);
    let seed = amount * 7 + 3;
    const r = () => ((seed = (seed * 16807) % 2147483647) / 2147483647 - 0.5);
    // Rows of three, front row first, like chips pushed together by hand.
    all.forEach(({ kind, count }, s) => {
      const row = Math.floor(s / 3), x = (s % 3) * 41.5 + (row % 2) * 20 + r() * 3, z = -row * 37 + r() * 3;
      for (let i = 0; i < count; i++) {
        const m = new THREE.Mesh(this.shape, this.looks[kind]);
        m.position.set(x + r() * 1.7, CHIP.h * (i + 0.5), z + r() * 1.7);
        m.rotation.y = r() * 7;
        m.castShadow = m.receiveShadow = true;
        group.add(m);
      }
    });
    group.userData.width = Math.min(all.length, 3) * 41.5;
    return group;
  }
}
