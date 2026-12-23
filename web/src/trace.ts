/** What is on the paper, without drawing it: words at places, and pen lines through them. Lengths are in paper pixels. */

export interface Piece { text: string; lie: number; hand?: number }
export interface Point { x: number; y: number }
/** Here lie is the verdict up to and including this word, which decides the colour of the ink. */
export interface Printed { x: number; text: string; lie: number }
export interface Stamp { x: number; kind: "lie" | "true" | "neither" }

const SPEED = 300; // how fast the paper runs, per second
const STEP = 1 / 240; // the pens are moved in small equal steps, so a slow computer draws the same line

/** A pen on an arm: it is pulled to where the signal is, overshoots a little, and settles. */
export class Pen {
  y = 0;
  private speed = 0;
  move(target: number, dt: number) {
    this.speed += ((target - this.y) * 900 - this.speed * 38) * dt;
    this.y += this.speed * dt;
  }
}

/** -1 to 1 for the pens. Far-out scores bend towards the edge instead of leaving the paper. */
export const swing = (score: number) => Math.tanh(score / 9);

export class Strip {
  /** How much paper has run through since the start. The pens write at this place. */
  length = 0;
  words: Printed[] = [];
  stamps: Stamp[] = [];
  lines: Point[][] = [[], []];
  pens = [new Pen(), new Pen()];
  private queue: { from: number; to: number; piece: Piece }[] = [];
  private end = 0;
  private rest = 0;
  private spare = 0;

  constructor(private width: (text: string) => number) {}

  get running() { return this.length < this.rest; }
  /** The piece under the pens right now. */
  get now() { return this.queue.find((q) => this.length >= q.from && this.length < q.to)?.piece; }

  print(pieces: Piece[]) {
    let x = Math.max(this.end, this.length) + 70, sum = 0;
    for (const [i, piece] of pieces.entries()) {
      const w = this.width(piece.text);
      sum += piece.lie;
      this.words.push({ x, text: piece.text, lie: sum / (i + 1) });
      this.queue.push({ from: x, to: x + w, piece });
      x += w;
    }
    this.end = x;
    this.rest = x + 90;
  }

  stamp(kind: Stamp["kind"]) { this.stamps.push({ x: this.end - 40, kind }); }

  tick(dt: number) {
    if (!this.running) return;
    this.spare += Math.min(dt, 0.25);
    while (this.spare >= STEP && this.running) {
      this.spare -= STEP;
      this.length += SPEED * STEP;
      const piece = this.now;
      this.pens[0].move(piece ? swing(piece.lie) : 0, STEP);
      this.pens[1].move(piece?.hand === undefined ? 0 : piece.hand * 2 - 1, STEP);
      this.pens.forEach((pen, i) => this.lines[i].push({ x: this.length, y: pen.y }));
    }
    this.queue = this.queue.filter((q) => q.to >= this.length);
  }

  /** Prints everything at once, for people who asked for less movement. */
  finish() { while (this.running) this.tick(0.25); }
}
