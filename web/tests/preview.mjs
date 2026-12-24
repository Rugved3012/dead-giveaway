/** Makes public/preview.jpg, the picture shown when someone shares the link, from the running game (GIVEAWAY=address). */
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { open, wait } from "./edge.mjs";

const e = await open(process.env.GIVEAWAY ?? "http://127.0.0.1:8811", { width: 1200, height: 675 });
// Keep trying until Duke is caught bluffing in the first round.
for (let i = 0; ; i++) {
  await e.until(`document.querySelector(".welcome .ticket")&&!document.querySelector(".photo").disabled`, 60);
  await e.click(".ticket");
  await e.until(`document.querySelector(".reads button")&&true`, 40);
  if (/^Duke/.test(await e.js(`return document.querySelector(".did").innerText`))) {
    await e.press("b");
    await e.until(`document.querySelector(".closeup:not([hidden]) .plain:not([hidden])")&&true`, 40);
    await e.js(`document.querySelector(".closeup .plain").click()`);
    await e.until(`document.querySelector(".news button")&&true`, 40);
    const said = await e.js(`return document.querySelector(".news q").innerText`);
    if (said.length < 75 && /A bluff/.test(await e.js(`return document.querySelector(".news").innerText`))) break;
  }
  if (i > 60) throw new Error("no short bluff by Duke came up");
  await e.js("location.reload()"); await wait(600);
}
await e.js(`
  const said=document.querySelector(".news q").innerText;
  document.querySelectorAll(".news,.score,.mute,.tag,.talk").forEach(x=>x.style.display="none");
  const box=document.createElement("div"); box.style.cssText="position:absolute;left:4.2%;top:9%;width:34%;text-shadow:0 2px 16px #000";
  box.innerHTML='<h1 style="font:700 74px/.95 var(--type);letter-spacing:-.045em">Dead<br>Giveaway</h1><p style="font-size:24px;margin-top:.7em">by Nikita &amp; Rugved</p>';
  const line=document.createElement("p"); line.textContent=said; line.style.cssText="position:absolute;left:64%;top:9.5%;width:31%;font:700 25px/1.28 var(--type);text-shadow:0 1px 8px #000";
  document.querySelector(".hud").append(box,line);`);
await wait(900);
const { data } = await e.cdp("Page.captureScreenshot", { format: "jpeg", quality: 90, clip: { x: 0, y: 12, width: 1200, height: 630, scale: 1 } });
writeFileSync(join(import.meta.dirname, "../public/preview.jpg"), Buffer.from(data, "base64"));
await e.close();
console.log("ok");
