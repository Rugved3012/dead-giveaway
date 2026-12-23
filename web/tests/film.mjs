/** Films one recorded moment for the README: the line, the read, the paper, the cards. Needs the server on 8811 and ffmpeg.
 *  node tests/film.mjs "part of the sentence" */
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { open, OUT, wait } from "./edge.mjs";

const all = JSON.parse(readFileSync(join(import.meta.dirname, "../public/rounds.json"), "utf8")), round = all.find((r) => r.said.includes(process.argv[2] ?? "")), dir = join(OUT, "film");
rmSync(dir, { recursive: true, force: true }); mkdirSync(dir, { recursive: true });
const e = await open("http://127.0.0.1:8811", { width: 1280, height: 720 }), frames = [];
// Only this moment is played: the page gets a list with nothing else in it.
await e.cdp("Page.addScriptToEvaluateOnNewDocument", { source: `const real=fetch;window.fetch=(u,...a)=>String(u).includes("rounds.json")?Promise.resolve(new Response(${JSON.stringify(JSON.stringify([round]))})):real(u,...a);Math.random=()=>0.4;` });
await e.cdp("Page.reload");
await e.until(`document.querySelector(".welcome")&&!document.querySelector(".photo")?.disabled`, 120);
await wait(1500);
e.on("Page.screencastFrame", ({ data, metadata, sessionId }) => { const f = join(dir, `${String(frames.length).padStart(5, "0")}.jpg`); writeFileSync(f, Buffer.from(data, "base64")); frames.push([f, metadata.timestamp]); void e.cdp("Page.screencastFrameAck", { sessionId }); });
await e.cdp("Page.startScreencast", { format: "jpeg", quality: 90, everyNthFrame: 2 });
await wait(900); await e.click(".ticket");
await e.until(`document.querySelector('[data-key="b"]')&&true`, 40); await wait(1100); await e.click('[data-key="b"]');
await e.until(`document.querySelector(".closeup:not([hidden]) .plain:not([hidden])")&&true`, 40); await wait(1700); await e.click(".closeup .plain");
await e.until(`document.querySelector('.news [data-key="space"]')&&true`, 20); await wait(3200);
await e.cdp("Page.stopScreencast"); await e.close();
const list = join(dir, "list.txt"), end = frames.at(-1)[1] + 0.05;
writeFileSync(list, frames.map(([f, t], i) => `file '${f.replaceAll("\\", "/")}'\nduration ${((frames[i + 1]?.[1] ?? end) - t).toFixed(4)}`).join("\n"));
const from = ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", list], to = (n) => join(import.meta.dirname, "../../docs", n);
mkdirSync(join(import.meta.dirname, "../../docs"), { recursive: true });
execFileSync("ffmpeg", [...from, "-vf", "fps=15,scale=960:-1:flags=lanczos", "-c:v", "libwebp_anim", "-quality", "62", "-compression_level", "5", "-loop", "0", to("bluff.webp")]);
execFileSync("ffmpeg", [...from, "-vf", "fps=30", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", to("bluff.mp4")]);
console.log(`${frames.length} pictures, ${(end - frames[0][1]).toFixed(1)} s`);
