/** Opens the game in a hidden Edge window and gives the tests a real mouse and keyboard. No extra packages needed. */
import { spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const EDGE = process.env.EDGE ?? "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", PORT = 9377;
export const OUT = resolve(import.meta.dirname, "out");
export const wait = (ms) => new Promise((r) => setTimeout(r, ms));

export async function open(url, { width = 1600, height = 900, flags = [] } = {}) {
  mkdirSync(OUT, { recursive: true });
  const home = mkdtempSync(join(tmpdir(), "giveaway-")), edge = spawn(EDGE, [`--user-data-dir=${home}`, "--headless=new", `--remote-debugging-port=${PORT}`, "--mute-audio", "--no-first-run", "--disable-sync", `--window-size=${width},${height}`, ...flags, "about:blank"], { stdio: "ignore" });
  let tab;
  for (let i = 0; i < 80 && !tab; i++) { await wait(250); try { tab = (await (await fetch(`http://127.0.0.1:${PORT}/json`)).json()).find((t) => t.type === "page"); } catch { /* still starting */ } }
  const ws = new WebSocket(tab.webSocketDebuggerUrl), open = new Map(), problems = [], seen = new Map();
  await new Promise((r) => (ws.onopen = r));
  let n = 0;
  ws.onmessage = ({ data }) => {
    const m = JSON.parse(data);
    if (m.id) { open.get(m.id)?.(m); open.delete(m.id); }
    else if (m.method === "Runtime.exceptionThrown") problems.push(m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text);
    else if (m.method === "Runtime.consoleAPICalled" && ["error", "warning"].includes(m.params.type)) problems.push(m.params.args.map((a) => a.value ?? a.description).join(" "));
    else for (const f of seen.get(m.method) ?? []) f(m.params);
  };
  const cdp = (method, params = {}) => new Promise((ok, no) => { const id = ++n; open.set(id, (m) => (m.error ? no(new Error(`${method}: ${m.error.message}`)) : ok(m.result))); ws.send(JSON.stringify({ id, method, params })); });
  const js = async (code) => { const r = await cdp("Runtime.evaluate", { expression: `(async()=>{${code}})()`, awaitPromise: true, returnByValue: true, userGesture: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description); return r.result.value; };
  await cdp("Runtime.enable"); await cdp("Page.enable");
  const size = (w, h) => cdp("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await size(width, height);
  await cdp("Page.navigate", { url });
  const press = async (key) => { const o = { key, code: key === " " ? "Space" : `Key${key.toUpperCase()}`, windowsVirtualKeyCode: key.toUpperCase().charCodeAt(0) }; await cdp("Input.dispatchKeyEvent", { type: "keyDown", ...o }); await cdp("Input.dispatchKeyEvent", { type: "keyUp", ...o }); };
  const click = async (selector) => { const [x, y] = await js(`const r=document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]`); for (const type of ["mouseMoved", "mousePressed", "mouseReleased"]) await cdp("Input.dispatchMouseEvent", { type, x, y, button: type === "mouseMoved" ? "none" : "left", clickCount: 1 }); };
  const shot = async (name, format = "png") => writeFileSync(join(OUT, `${name}.${format}`), Buffer.from((await cdp("Page.captureScreenshot", { format, ...(format === "png" ? {} : { quality: 92 }) })).data, "base64"));
  const until = async (code, seconds = 60) => { for (const end = Date.now() + seconds * 1000; Date.now() < end; await wait(120)) { const v = await js(`return ${code}`); if (v) return v; } throw new Error(`waited ${seconds} s for: ${code}`); };
  const close = async () => { await Promise.race([cdp("Browser.close").catch(() => 0), wait(1500)]); edge.kill(); await wait(500); try { rmSync(home, { recursive: true, force: true, maxRetries: 5 }); } catch { /* still closing */ } };
  return { cdp, js, press, click, shot, until, size, problems, close, on: (what, f) => seen.set(what, [...(seen.get(what) ?? []), f]) };
}
