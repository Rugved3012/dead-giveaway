/** The room: a photograph with a real table surface laid into it, on which cards and chips lie, cast shadows and move. */
import * as THREE from "three";
import shot from "./camera.json";
import { backFace, cardShape, CARD, face } from "./cards.ts";
import { ChipBox } from "./chips.ts";
import { PAPER, type Paper } from "./paper.ts";

const RAD = Math.PI / 180, url = (p: string) => `${import.meta.env.BASE_URL}${p}`;
export const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Where things are, in pixels of the picture. The table surface does the rest. */
export const SPOT = {
  board: [521, 598, 677, 755, 833].map((x) => [x + (x - 677) * 0.7, 560] as const),
  theirs: [[772, 464], [838, 464]], theirChips: [1060, 472], yourChips: [556, 742], theirBet: [600, 470], yourBet: [760, 662], pot: [228, 590], deck: [1120, 470],
} as const;
/** Which part of the strip the small paper shows: the pens write at three quarters of it. */
const SEEN = [PAPER.pen / PAPER.width - 0.45, 0.6];
/** The paper in the picture: far left, far right, near right, near left. */
const SHEET = [[872, 650], [1204, 656], [1183, 846], [812, 836]], PIVOT = [[1227, 678], [1220, 720], [1216, 758], [1211, 803]];

type Move = { from: number; long: number; wait: number; step: (k: number) => void; done?: () => void };
const ease = (k: number) => 1 - (1 - k) ** 3;

export class Room {
  readonly renderer: THREE.WebGLRenderer;
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.PerspectiveCamera(shot.fov, shot.width / shot.height, 50, 6000);
  private wall: THREE.ShaderMaterial;
  private moves: Move[] = [];
  private clock = 0;
  private chips = new ChipBox();
  private piles = new Map<string, { amount: number; group: THREE.Group }>();
  private cards = new Map<string, THREE.Group>();
  private shape = cardShape();
  private looks = new Map<string, THREE.Material>();
  private art = new Map<string, HTMLImageElement>();
  private ink?: THREE.CanvasTexture;
  private arms: THREE.Mesh[] = [];
  private people = new Map<string, THREE.Texture[]>();
  talking = false;
  private nextBlink = 2;

  constructor(readonly canvas: HTMLCanvasElement) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "low-power" });
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.autoUpdate = false;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.autoClear = false;
    this.camera.position.fromArray(shot.at);
    this.camera.rotation.set(...(shot.turn.map((d) => d * RAD) as [number, number, number]));
    this.camera.updateMatrixWorld();

    const lamp = new THREE.SpotLight("#ffe3bd", 2.7, 0, 0.98, 0.9, 0);
    lamp.position.set(-30, 780, 330);
    lamp.target.position.set(0, 0, 470);
    lamp.castShadow = true;
    lamp.shadow.mapSize.set(2048, 2048);
    lamp.shadow.radius = 5;
    lamp.shadow.bias = -0.0004;
    lamp.shadow.normalBias = 0.6;
    lamp.shadow.camera.near = 300;
    lamp.shadow.camera.far = 1600;
    const near = new THREE.DirectionalLight("#ffc48a", 0.35);
    near.position.set(-300, 500, -700);
    this.scene.add(lamp, lamp.target, near, new THREE.HemisphereLight("#a98a6c", "#1c2f26", 0.95));

    const felt = new THREE.Mesh(new THREE.PlaneGeometry(3000, 3000), new THREE.ShadowMaterial({ opacity: 0.78, color: "#010403" }));
    felt.rotation.x = -Math.PI / 2;
    felt.receiveShadow = true;
    this.scene.add(felt);

    this.wall = new THREE.ShaderMaterial({
      depthTest: false, depthWrite: false,
      uniforms: { base: { value: null }, was: { value: null }, blink: { value: null }, talk: { value: null }, fade: { value: 1 }, shut: { value: 0 }, open: { value: 0 }, time: { value: 0 }, live: { value: calm() ? 0 : 1 } },
      vertexShader: "varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 1., 1.); }",
      fragmentShader: `
        varying vec2 u; uniform sampler2D base, was, blink, talk; uniform float fade, shut, open, time, live;
        float grain(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
        void main(){
          // Breathing: the chest rises by about a pixel, the table and the room stay still.
          vec2 q = u; float body = smoothstep(.17, .10, abs(u.x - .489)) * smoothstep(.56, .66, u.y) * smoothstep(1., .9, u.y);
          q.y -= live * body * .0011 * sin(time * 1.5);
          vec3 c = texture2D(base, q).rgb;
          float head = smoothstep(.085, .05, length((q - vec2(.486, .85)) * vec2(1.1, .62)));
          c = mix(c, texture2D(blink, q).rgb, shut * head);
          c = mix(c, texture2D(talk, q).rgb, open * head);
          c = mix(texture2D(was, u).rgb, c, fade);
          c *= 1. + live * .010 * sin(time * 2.3) * sin(time * 1.1);
          c += (grain(floor(gl_FragCoord.xy / 1.5) + floor(time * 18. * live)) - .5) * .022;
          gl_FragColor = vec4(c, 1.);
        }`,
    });
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.wall);
    quad.frustumCulled = false;
    quad.renderOrder = -10;
    this.scene.add(quad);
  }

  async load(people: string[]) {
    const loader = new THREE.TextureLoader(), get = async (p: string) => {
      const t = await loader.loadAsync(url(p)); // kept exactly as painted: no colour change on the way in or out
      t.generateMipmaps = false; t.minFilter = THREE.LinearFilter;
      return t;
    };
    const empty = await get("plates/empty.webp");
    for (const k of ["base", "was", "blink", "talk"]) this.wall.uniforms[k].value = empty;
    this.people.set("", [empty, empty, empty]);
    await Promise.all(people.map(async (n) => {
      const low = n.toLowerCase();
      const still = await get(`plates/${low}.webp`), or = (p: string) => get(p).catch(() => still);
      this.people.set(n, [still, await or(`plates/${low}-blink.webp`), await or(`plates/${low}-talk.webp`)]);
    }));
    await Promise.all([..."JQK"].flatMap((r) => [..."shdc"].map(async (s) => {
      const i = new Image(); i.src = url(`cards/${r}${s}.webp`);
      try { await i.decode(); this.art.set(r + s, i); } catch { /* not painted yet */ }
    })));
    const back = new Image(); back.src = url("cards/back.webp");
    try { await back.decode(); this.art.set("back", back); } catch { /* not painted yet */ }
  }

  seat(name: string) {
    const p = this.people.get(name) ?? this.people.get("")!, u = this.wall.uniforms;
    u.was.value = u.base.value;
    [u.base.value, u.blink.value, u.talk.value] = p;
    this.run(calm() ? 1 : 900, (k) => (u.fade.value = k));
  }

  /** The point on the table under a pixel of the picture. */
  at(px: number, py: number, high = 0) {
    const ray = new THREE.Vector3((px / shot.width) * 2 - 1, 1 - (py / shot.height) * 2, 0.5).unproject(this.camera).sub(this.camera.position).normalize();
    return this.camera.position.clone().addScaledVector(ray, (high - this.camera.position.y) / ray.y);
  }
  /** The pixel of the picture at a point in the room. */
  pixel(v: THREE.Vector3) { const p = v.clone().project(this.camera); return [((p.x + 1) / 2) * shot.width, ((1 - p.y) / 2) * shot.height]; }

  private run(long: number, step: (k: number) => void, wait = 0, done?: () => void) {
    const m = { from: this.clock, long: Math.max(long, 1), wait, step, done };
    this.moves.push(m);
    if (wait === 0) step(0);
  }

  private look(card: string) {
    let m = this.looks.get(card);
    if (!m) {
      const t = new THREE.CanvasTexture(card === "back" ? backFace(this.art.get("back")) : face(card, this.art.get(card)));
      t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16;
      m = new THREE.MeshStandardMaterial({ map: t, roughness: 0.62 });
      this.looks.set(card, m);
    }
    return m;
  }
  private card(code: string) {
    const g = new THREE.Group(), up = new THREE.Mesh(this.shape, this.look(code)), down = new THREE.Mesh(this.shape, this.look("back"));
    down.rotation.z = Math.PI;
    up.position.y = 0.25; down.position.y = -0.25;
    for (const m of [up, down]) { m.castShadow = true; m.receiveShadow = true; }
    // From very low angles the lamp sees only one side, so both sides have to block it.
    (up.material as THREE.MeshStandardMaterial).shadowSide = (down.material as THREE.MeshStandardMaterial).shadowSide = THREE.DoubleSide;
    g.add(up, down);
    return g;
  }

  /** Puts a card at a place. A new card slides in from the deck, and turns over if its face changes. */
  private place(key: string, code: string | null, to: THREE.Vector3, turn: THREE.Euler, faceUp: boolean, wait = 0) {
    const old = this.cards.get(key);
    if (!code) { if (old) { this.scene.remove(old); this.cards.delete(key); } return; }
    if (old?.userData.code === code && old.userData.up === faceUp) return;
    const goal = new THREE.Quaternion().setFromEuler(turn).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), faceUp ? 0 : Math.PI));
    const c = this.card(code), start = old ? old.position.clone() : this.at(SPOT.deck[0], SPOT.deck[1], 6);
    const lying = old ? old.quaternion.clone() : new THREE.Quaternion().setFromEuler(new THREE.Euler(0, -0.9, Math.PI));
    if (old) this.scene.remove(old);
    c.userData = { code, up: faceUp };
    c.position.copy(start);
    c.quaternion.copy(lying);
    c.visible = !!old || wait === 0;
    this.scene.add(c);
    this.cards.set(key, c);
    const high = old ? 46 : 26;
    this.run(calm() ? 1 : old ? 520 : 430, (k) => {
      c.visible = true;
      const e = ease(k);
      c.position.lerpVectors(start, to, e);
      c.position.y += Math.sin(Math.PI * e) * high;
      c.quaternion.slerpQuaternions(lying, goal, old ? e : Math.min(1, e * 1.25));
    }, calm() ? 0 : wait);
  }

  board(cards: string[]) {
    for (let i = 0; i < 5; i++) {
      const [x, y] = SPOT.board[i], turn = new THREE.Euler(0, -0.028 + Math.sin(i * 12.9) * 0.012, 0);
      this.place(`b${i}`, cards[i] ?? null, this.at(x, y, 0.6), turn, true, i < 3 ? i * 130 : 0);
    }
  }
  yours(cards: string[] | null) {
    [[205, 806, 0.2], [318, 812, -0.13]].forEach(([x, y, t], i) => {
      const to = this.at(x, y, 58 + i * 3);
      this.place(`y${i}`, cards?.[i] ?? null, to, new THREE.Euler(0.42, t, 0.02, "YXZ"), true, 260 + i * 150);
      // They are held up towards you, where the lamp grazes them; their own shadow would only make stripes.
      this.cards.get(`y${i}`)?.children.forEach((m) => (m.receiveShadow = false));
    });
  }
  theirs(there: boolean, shown?: string[]) {
    SPOT.theirs.forEach(([x, y], i) => {
      const turn = new THREE.Euler(0, i ? -0.2 : 0.1, 0);
      this.place(`t${i}`, there ? (shown?.[i] ?? "back") : null, this.at(x, y, 0.6 + i * 0.7), turn, !!shown, i * 150);
    });
  }

  /** Chips of one kind of pile. If `from` is given they slide in from there. */
  pile(key: string, amount: number, [x, y]: readonly [number, number] | readonly number[], from?: readonly number[]) {
    const old = this.piles.get(key);
    if (old?.amount === amount) return;
    if (old) this.scene.remove(old.group);
    this.piles.delete(key);
    if (amount <= 0) return;
    const group = this.chips.build(amount, key.includes("Chips") ? 13 : 8), to = this.at(x, y);
    to.x -= group.userData.width / 2;
    this.scene.add(group);
    this.piles.set(key, { amount, group });
    if (!from || calm()) { group.position.copy(to); return; }
    const start = this.at(from[0], from[1]);
    this.run(420, (k) => group.position.lerpVectors(start, to, ease(k)));
  }

  /** The small paper in the room shows the same ink as the close-up. */
  paper(paper: Paper) {
    this.ink = new THREE.CanvasTexture(paper.ink);
    this.ink.colorSpace = THREE.NoColorSpace;
    const [a, b, c, d] = SHEET.map(([x, y]) => new THREE.Vector2((x / shot.width) * 2 - 1, 1 - (y / shot.height) * 2)), n = 24, pos: number[] = [], uv: number[] = [], ix: number[] = [];
    const w = perspective([a, b, c, d]);
    for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) { const [x, y] = w(i / n, j / n); pos.push(x, y, 0); uv.push(SEEN[0] + (i / n) * SEEN[1], 1 - j / n); }
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const p = j * (n + 1) + i; ix.push(p, p + n + 1, p + 1, p + 1, p + n + 1, p + n + 2); }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(ix);
    const flat = "varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, .999, 1.); }";
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide, uniforms: { ink: { value: this.ink } }, vertexShader: flat, fragmentShader: "varying vec2 u; uniform sampler2D ink; void main(){ vec4 c = texture2D(ink, u); gl_FragColor = vec4(c.rgb * .85, c.a * .92); }" }));
    m.frustumCulled = false; m.renderOrder = -9;
    this.scene.add(m);
    for (const _ of PIVOT) {
      const arm = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, transparent: true, side: THREE.DoubleSide, vertexShader: flat, fragmentShader: "varying vec2 u; void main(){ float l = 1. - abs(u.y - .42) * 1.7; gl_FragColor = vec4(vec3(.62, .57, .5) * l * (.55 + .45 * u.x), smoothstep(0., .16, u.y) * smoothstep(1., .84, u.y)); }" }));
      arm.frustumCulled = false; arm.renderOrder = -8;
      this.arms.push(arm); this.scene.add(arm);
    }
    this.sheet = w;
  }
  private sheet?: (u: number, v: number) => number[];
  private pens(paper: Paper) {
    PIVOT.forEach(([px, py], i) => {
      // The machine has four arms. Two of them write, the other two are parked.
      const lane = i === 1 ? paper.tip(0) / PAPER.height : i === 3 ? paper.tip(1) / PAPER.height : [0.07, 0, 0.7][i];
      const [x2, y2] = this.sheet!(0.75, lane), x1 = (px / shot.width) * 2 - 1, y1 = 1 - (py / shot.height) * 2;
      const dx = x2 - x1, dy = y2 - y1, l = Math.hypot(dx * 16, dy * 9), nx = (-dy * 9) / l / 16, ny = (dx * 16) / l / 9, a = 0.05, b = 0.018;
      const g = this.arms[i].geometry;
      g.setAttribute("position", new THREE.Float32BufferAttribute([x1 + nx * a, y1 + ny * a, 0, x1 - nx * a, y1 - ny * a, 0, x2 + nx * b, y2 + ny * b, 0, x2 - nx * b, y2 - ny * b, 0], 3));
      if (!g.index) { g.setAttribute("uv", new THREE.Float32BufferAttribute([1, 1, 1, 0, 0, 1, 0, 0], 2)); g.setIndex([0, 1, 2, 2, 1, 3]); }
    });
  }

  size(w: number, h: number) { this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); this.renderer.setSize(w, h, false); }

  /** Nothing but breath and lamp light moves, so a few pictures a second are enough. */
  get quiet() { return !this.moves.length && !this.talking && this.settle <= 0 && this.clock / 1000 < this.nextBlink; }

  private things = 0;
  private settle = 0;
  private inked = -1;
  frame(dt: number, paper?: Paper) {
    this.clock += dt * 1000;
    const u = this.wall.uniforms, t = this.clock / 1000;
    u.time.value = t;
    this.moves = this.moves.filter((m) => {
      const k = (this.clock - m.from - m.wait) / m.long;
      if (k < 0) return true;
      m.step(Math.min(1, k));
      if (k >= 1) m.done?.();
      return k < 1;
    });
    if (!calm()) {
      if (t > this.nextBlink + 0.16) this.nextBlink = t + 2.2 + Math.random() * 4.5;
      u.shut.value = t > this.nextBlink ? Math.sin(Math.min(1, (t - this.nextBlink) / 0.16) * Math.PI) : 0;
      const wide = this.talking ? Math.max(0, Math.sin(t * 17) * 0.55 + Math.sin(t * 10.3 + 1) * 0.5) : 0;
      u.open.value += (Math.min(1, wide) - u.open.value) * Math.min(1, dt * 26);
    }
    if (paper && this.sheet && paper.drawn !== this.inked) { this.inked = paper.drawn; this.ink!.needsUpdate = true; this.pens(paper); }
    // Shadows only change while a card or a chip moves, or right after one was put down or taken away.
    const things = this.scene.children.length;
    this.renderer.shadowMap.needsUpdate = this.moves.length > 0 || things !== this.things || this.settle > 0;
    this.settle = this.moves.length || things !== this.things ? 3 : this.settle - 1;
    this.things = things;
    this.renderer.clear();
    this.renderer.render(this.scene, this.camera);
  }
}

/** Maps the unit square onto four corners the way a camera would see it. */
function perspective(q: THREE.Vector2[]) {
  const [p0, p1, p2, p3] = q, sx = p0.x - p1.x + p2.x - p3.x, sy = p0.y - p1.y + p2.y - p3.y;
  const dx1 = p1.x - p2.x, dx2 = p3.x - p2.x, dy1 = p1.y - p2.y, dy2 = p3.y - p2.y, z = dx1 * dy2 - dx2 * dy1;
  const g = (sx * dy2 - dx2 * sy) / z, h = (dx1 * sy - sx * dy1) / z;
  const a = p1.x - p0.x + g * p1.x, b = p3.x - p0.x + h * p3.x, d = p1.y - p0.y + g * p1.y, e = p3.y - p0.y + h * p3.y;
  return (u: number, v: number) => { const w = g * u + h * v + 1; return [(a * u + b * v + p0.x) / w, (d * u + e * v + p0.y) / w]; };
}
export { CARD };
