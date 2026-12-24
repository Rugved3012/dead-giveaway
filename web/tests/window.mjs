/** Plays the built game in a real browser, with the keyboard only. First: npm run build, and the server on port 8811.
 *  node tests/window.mjs [match | ten | sizes]. GIVEAWAY=https://… plays a copy on the web instead (ten and sizes), SCREEN=390x664 plays on a phone. */
import { open, wait } from "./edge.mjs";

const part = process.argv[2] ?? "match", hands = Number(process.argv[3] ?? 6), KEYS = `[...document.querySelectorAll("button[data-key]")].filter(b=>b.offsetParent).map(b=>b.dataset.key)`;
const [WIDE, HIGH] = (process.env.SCREEN ?? "1600x900").split("x").map(Number), e = await open(process.env.GIVEAWAY ?? "http://127.0.0.1:8811", { width: WIDE, height: HIGH }), t0 = Date.now();
let bad = 0;
const ok = (what, pass, more = "") => { if (!pass) bad++; console.log(`${pass ? "ok  " : "FAIL"} ${what} ${more}`); };
const enter = async () => { const k = { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13 }; await e.cdp("Input.dispatchKeyEvent", { type: "keyDown", ...k, text: "\r" }); await e.cdp("Input.dispatchKeyEvent", { type: "keyUp", ...k }); };
const text = (s) => e.js(`return document.querySelector(${JSON.stringify(s)})?.innerText ?? ""`);
/** Everything a player must be able to read stays on the screen and does not lie on top of something else. */
const layout = () => e.js(`
  const box=[...document.querySelectorAll(".score,.talk,.news,.moves,.tag,.mute,.welcome button,.welcome h1")].filter(x=>x.offsetParent&&(x.innerText.trim()||x.querySelector("input"))&&!x.hidden).map(x=>[x.className||x.tagName,x.getBoundingClientRect()]);
  const out=box.filter(([,r])=>r.left<-1||r.top<-1||r.right>innerWidth+1||r.bottom>innerHeight+1).map(([n,r])=>n+" leaves the screen "+[r.left,r.top,r.right,r.bottom].map(Math.round));
  const main=box.filter(([n])=>/^(score|talk|news|moves)/.test(n));
  for(let i=0;i<main.length;i++)for(let j=i+1;j<main.length;j++){const a=main[i][1],b=main[j][1];if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>2&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>2)out.push(main[i][0]+" covers "+main[j][0]);}
  const words=[...document.querySelectorAll(".welcome > *, .closeup:not([hidden]) .foot, .talk > *, .news > *")].filter(x=>x.offsetParent&&x.innerText.trim()).map(x=>[x.className||x.tagName,x.getBoundingClientRect()]);
  for(let i=0;i<words.length;i++){const a=words[i][1];if(a.top<-1||a.left<-1||a.right>innerWidth+1||a.bottom>innerHeight+1)out.push(words[i][0]+" is cut off");for(let j=i+1;j<words.length;j++){const b=words[j][1];if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>8&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>8)out.push(words[i][0]+" lies on "+words[j][0]);}}
  return out`);

try {
  await e.until(`document.querySelector(".welcome")&&!document.querySelector(".photo")?.disabled`, 120);
  await wait(800); await e.shot(`${part}-0-welcome`);
  ok("opening fits", !(await layout()).length, (await layout()).join("; "));
  if (part === "match") {
    await e.js(`document.querySelectorAll(".photo")[${process.argv[4] ?? 0}].focus()`);
    await enter();
    let ended = 0, reads = 0, shots = 0, turn = 0, longest = 0, before = "", last = "sitting down", pressed = Date.now(); const waits = [];
    while (ended < hands) {
      const keys = await e.until(`(k=>k.length&&k)(${KEYS})||(document.querySelector(".closeup:not([hidden]) .plain:not([hidden])")&&["paper"])`, 90);
      const took = Date.now() - pressed; waits.push(took); if (took > longest) { longest = took; before = `${last} to ${keys.join("/")}`; }
      last = keys.join("/");
      const wrong = keys[0] === "paper" ? [] : await layout();
      if (wrong.length) { ok("layout", false, wrong.join("; ")); await e.shot(`match-wrong-${++shots}`); }
      if (keys[0] === "paper") { if (reads < 4) await e.shot(`match-${++shots}-paper`); await enter(); }
      else if (keys.includes("b")) { if (reads < 4) await e.shot(`match-${++shots}-read`); reads++; await e.press(Math.random() < 0.6 ? "b" : "h"); }
      else if (keys.includes("space")) {
        ended++; await wait(900); if (ended < 5) await e.shot(`match-${++shots}-end`);
        console.log("    ", (await text(".news")).replace(/\s+/g, " ").slice(0, 210));
        if (/out of chips/.test(await text(".news"))) { ok("the match can end", true); break; }
        await e.press(" ");
      } else if (keys.includes("f")) { if (turn++ < 3) await e.shot(`match-${++shots}-move`); await e.press(keys.includes("r") && Math.random() < 0.12 ? "r" : "c"); }
      pressed = Date.now(); await wait(350);
    }
    ok(`${ended} hands and ${reads} reads with the keyboard`, reads > 0, `waits: half under ${(waits.sort((a, b) => a - b)[waits.length >> 1] / 1000).toFixed(1)} s, longest ${(longest / 1000).toFixed(1)} s (${before})`);
    console.log("     the AI thought for", (await e.js(`return performance.getEntriesByType("resource").filter(r=>r.name.endsWith("/api/turn")).map(r=>(r.duration/1000).toFixed(1)).join(" ")`)), "seconds");
    ok("the score counts", /of \d/.test(await text(".score")), (await text(".score")).replace(/\s+/g, " "));
  }
  if (part === "ten") {
    await e.click(".ticket");
    for (let i = 1; i <= 10; i++) {
      await e.until(`(${KEYS}).includes("b")`, 40); const w = await layout(); if (w.length) ok(`round ${i}`, false, w.join("; "));
      if (i < 3) await e.shot(`ten-${i}-read`);
      await e.press(Math.random() < 0.5 ? "b" : "h");
      await e.until(`document.querySelector(".closeup:not([hidden]) .plain:not([hidden])")&&true`, 40); { const w = await layout(); if (w.length) ok(`paper ${i}`, false, w.join("; ")); } if (i < 4) await e.shot(`ten-${i}-paper`); await enter();
      await e.until(`(${KEYS}).includes("space")`, 40); await wait(500); { const w = await layout(); if (w.length) ok(`cards ${i}`, false, w.join("; ")); } if (i < 4) await e.shot(`ten-${i}-cards`);
      console.log("    ", (await text(".news")).replace(/\s+/g, " ").slice(0, 170));
      await e.press(" "); await wait(300);
    }
    await e.until(`/You read/.test(document.querySelector(".news").innerText)`, 10); await wait(600); await e.shot("ten-end");
    ok("ten rounds to the end", true, (await text(".news")).replace(/\s+/g, " ")); ok("the end fits", !(await layout()).length, (await layout()).join("; "));
    await e.press("l"); await e.until(`document.querySelector(".welcome")`, 5); ok("back to the start", true);
  }
  if (part === "sizes") for (const [w, h] of [[1920, 1080], [1366, 768], [1280, 640], [1024, 768], [844, 390], [390, 844], [390, 664], [360, 640], [768, 1024]]) { await e.size(w, h); await wait(900); const x = await layout(); ok(`${w} x ${h}`, !x.length, x.join("; ")); await e.shot(`size-${w}x${h}`); }
} catch (x) { ok("no surprise", false, x.message); await e.shot(`${part}-stuck`); }
ok("no errors in the page", !e.problems.length, [...new Set(e.problems)].slice(0, 4).join(" | ").slice(0, 500));
console.log(`${bad ? bad + " problems" : "all good"}, ${Math.round((Date.now() - t0) / 1000)} s`);
await e.close();
process.exit(bad ? 1 : 0);
