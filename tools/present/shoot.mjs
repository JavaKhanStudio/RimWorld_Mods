// Photographs HTML with headless Chrome, over the DevTools protocol (no package).
//   node shoot.mjs blocks SHEET.html OUTDIR    each .shot[data-file] -> OUTDIR/<data-file>.png, 2x, transparent
//   node shoot.mjs page FILE.html OUT.png [WIDTH]   the whole page, 1x
import { spawn } from "node:child_process";
import { writeFileSync, mkdtempSync, rmSync } from "node:fs";
import { resolve, join } from "node:path";
import { tmpdir } from "node:os";
import { pathToFileURL } from "node:url";

const [mode, file, out, width = "1280"] = process.argv.slice(2);
if (!["blocks", "page"].includes(mode) || !out) { console.error("usage: shoot.mjs blocks|page FILE OUT [WIDTH]"); process.exit(2); }
const profile = mkdtempSync(join(tmpdir(), "present-"));
const chrome = spawn(process.env.CHROME ?? "google-chrome", ["--headless=new", "--no-sandbox", "--disable-gpu",
  "--hide-scrollbars", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "about:blank"],
  { stdio: ["ignore", "ignore", "pipe"] });
const browser = await new Promise((ok, no) => {
  let err = "";
  chrome.stderr.on("data", d => { err += d; const m = err.match(/ws:\/\/\S+/); if (m) ok(m[0]); });
  chrome.on("error", no); chrome.on("exit", c => no(new Error(`chrome exited ${c}: ${err}`)));
});
const tabs = await (await fetch(`http://127.0.0.1:${new URL(browser).port}/json/list`)).json();
const ws = new WebSocket(tabs.find(t => t.type === "page").webSocketDebuggerUrl);
await new Promise(ok => { ws.onopen = ok; });
let id = 0; const waiting = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { waiting.get(m.id)(m); waiting.delete(m.id); } };
const send = (method, params = {}) => new Promise((ok, no) => {
  waiting.set(++id, m => m.error ? no(new Error(`${method}: ${m.error.message}`)) : ok(m.result));
  ws.send(JSON.stringify({ id, method, params }));
});
const run = async expression => {
  const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
  return r.result.value;
};
let code = 0;
try {
  const blocks = mode === "blocks", scale = blocks ? 2 : 1;
  await send("Emulation.setDeviceMetricsOverride", { width: +width, height: 900, deviceScaleFactor: scale, mobile: false });
  if (blocks) await send("Emulation.setDefaultBackgroundColorOverride", { color: { r: 0, g: 0, b: 0, a: 0 } });
  const url = pathToFileURL(resolve(file)).href;
  await send("Page.navigate", { url });
  // Loaded means: this page, its fonts and every picture; a picture that fails is an error.
  for (let t = 0; !(await run(`location.href === ${JSON.stringify(url)} && document.readyState === "complete"`).catch(() => false)); t++) {
    if (t > 200) throw new Error("page did not load");
    await new Promise(r => setTimeout(r, 50));
  }
  await run("document.fonts.ready.then(() => 0)");
  const broken = await run("[...document.images].filter(i => !i.naturalWidth).map(i => i.src)");
  if (broken.length) throw new Error(`pictures missing: ${broken.join(", ")}`);
  const shot = async (clip, path) => {
    const r = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip: { ...clip, scale: 1 } });
    writeFileSync(path, Buffer.from(r.data, "base64"));
  };
  if (blocks) {
    for (const b of await run(`[...document.querySelectorAll(".shot")].map(e => { const r = e.getBoundingClientRect();
        return { file: e.dataset.file, x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height }; })`)) {
      const { file: name, ...clip } = b;
      await shot(clip, join(out, `${name}.png`));
    }
  } else {
    const height = await run("document.documentElement.scrollHeight");
    await shot({ x: 0, y: 0, width: +width, height }, out);
    console.log(`${out} ${width}x${height}`);
  }
} catch (e) { console.error(String(e.message ?? e)); code = 1; }
// Browser.close ends Chrome's children too; killed, they still write into the profile being removed.
const gone = new Promise(ok => { chrome.removeAllListeners("exit"); chrome.on("exit", ok); });
send("Browser.close").catch(() => chrome.kill());
await gone;
for (let t = 0; t < 40; t++) {
  try { rmSync(profile, { recursive: true, force: true }); break; } catch { await new Promise(r => setTimeout(r, 100)); }
}
process.exit(code);
