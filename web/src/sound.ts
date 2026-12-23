/** Small sounds made on the spot: chips, cards and pens. And voices that are already on this computer. */
let ctx: AudioContext | undefined;
export let quiet = localStorage.getItem("quiet") === "1";
export const setQuiet = (q: boolean) => { quiet = q; localStorage.setItem("quiet", q ? "1" : "0"); if (q) speechSynthesis?.cancel(); };

function burst(long: number, pitch: number, sharp: number, loud: number, wait = 0) {
  if (quiet) return;
  ctx ??= new AudioContext();
  const t = ctx.currentTime + wait, n = Math.ceil(ctx.sampleRate * long), b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0);
  for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.exp((-6 * i) / n);
  const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  s.buffer = b; f.type = "bandpass"; f.frequency.value = pitch; f.Q.value = sharp; g.gain.value = loud;
  s.connect(f).connect(g).connect(ctx.destination);
  s.start(t);
}
export const sound = {
  chips: (n = 3) => { for (let i = 0; i < n; i++) burst(0.045, 3600 + Math.random() * 1700, 9, 0.9, i * 0.055 + Math.random() * 0.02); },
  card: (wait = 0) => burst(0.09, 2100, 0.7, 0.16, wait),
  pen: (speed: number) => burst(0.05, 5200, 2, Math.min(0.05, speed * 0.05)),
  stamp: () => { burst(0.16, 130, 1.2, 1.6); burst(0.05, 1500, 1, 0.25); },
};

const VOICE: Record<string, { male: boolean; rate: number; pitch: number }> = {
  Vera: { male: false, rate: 0.92, pitch: 0.8 }, Mina: { male: false, rate: 1.08, pitch: 1.15 }, Duke: { male: true, rate: 1, pitch: 0.75 }, Otto: { male: true, rate: 0.88, pitch: 0.95 },
};
/** Says a sentence. Only voices stored on this computer are used, so nothing is sent away. */
export function speak(name: string, text: string): Promise<void> {
  const synth = window.speechSynthesis, how = VOICE[name];
  const own = synth?.getVoices().filter((v) => v.localService && v.lang.startsWith("en")) ?? [];
  const reading = Math.max(1300, text.length * 52);
  if (quiet || !how || !own.length) return new Promise((ok) => setTimeout(ok, reading));
  const men = own.filter((v) => /david|mark|james|george|guy|ravi|richard/i.test(v.name)), women = own.filter((v) => /zira|hazel|susan|catherine|linda|heera|jenny|aria/i.test(v.name));
  const set = how.male ? men : women, u = new SpeechSynthesisUtterance(text);
  u.voice = set[["Vera", "Duke"].includes(name) ? 0 : set.length - 1] ?? own[0];
  u.rate = how.rate; u.pitch = how.pitch;
  return new Promise((ok) => {
    const late = setTimeout(ok, reading * 3);
    u.onend = u.onerror = () => { clearTimeout(late); ok(); };
    synth.speak(u);
  });
}
