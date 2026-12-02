// Records the dashboard while the narration plays, one segment at a time.
// Usage: node record.mjs <plan.json> <outDir> [baseUrl] [emailsDir]
// plan.json: [{id, action, say, dur}] (dur = narration length in seconds).
// Writes <outDir>/screen.webm and <outDir>/timeline.json ([{id, start, end}]).
import { chromium } from "playwright";
import fs from "node:fs";
import path from "node:path";

const [planPath, outDir, baseUrl = "http://localhost:5173", emailsDir = "demo_samples/live"] = process.argv.slice(2);
const plan = JSON.parse(fs.readFileSync(planPath, "utf8"));
const W = 1280, H = 720;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const overlay = () => {
  const ensure = () => {
    if (document.getElementById("__cap")) return;
    const s = document.createElement("style");
    s.textContent = `#__cap{position:fixed;left:50%;bottom:28px;transform:translateX(-50%);max-width:1100px;padding:10px 18px;
      background:rgba(0,0,0,.78);color:#fff;font:500 22px/1.45 "Noto Sans Devanagari","Noto Sans",sans-serif;border-radius:8px;
      z-index:99999;text-align:center;pointer-events:none}#__cap:empty{display:none}`;
    document.head.appendChild(s);
    const d = document.createElement("div");
    d.id = "__cap";
    document.body.appendChild(d);
  };
  window.__setCap = (t) => { ensure(); document.getElementById("__cap").textContent = t; };
};

const card = (title, sub) => `<!doctype html><meta charset="utf-8"><body style="margin:0;height:100vh;display:flex;flex-direction:column;
  align-items:center;justify-content:center;background:#fff;color:#111;font-family:'IBM Plex Sans','Noto Sans Devanagari',sans-serif">
  <div style="font-size:64px;font-weight:600;letter-spacing:-1px">${title}</div>
  <div style="font-size:28px;color:#555;margin-top:18px">${sub}</div></body>`;

// Split narration into caption chunks of about 90 characters at sentence/comma breaks.
const chunks = (text) => {
  const parts = text.split(/(?<=[।?,:])\s+/);
  const out = [];
  for (const p of parts) {
    if (out.length && (out[out.length - 1] + " " + p).length <= 90) out[out.length - 1] += " " + p;
    else out.push(p);
  }
  return out;
};

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: W, height: H }, recordVideo: { dir: outDir, size: { width: W, height: H } } });
await ctx.addInitScript(overlay);
const page = await ctx.newPage();
const t0 = Date.now();
const now = () => (Date.now() - t0) / 1000;

const smoothScroll = async (to, ms) => {
  await page.evaluate(([to, ms]) => new Promise((done) => {
    const from = window.scrollY, start = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - start) / ms);
      window.scrollTo(0, from + (to - from) * (0.5 - Math.cos(Math.PI * k) / 2));
      k < 1 ? requestAnimationFrame(step) : done();
    };
    requestAnimationFrame(step);
  }), [to, ms]);
};
const maxScroll = () => page.evaluate(() => document.documentElement.scrollHeight - window.innerHeight);

const goHome = async () => {
  if (!page.url().startsWith(baseUrl)) await page.goto(baseUrl);
  else await page.getByRole("link", { name: "Scan", exact: true }).click();
  await page.waitForSelector(".sample");
  await page.evaluate(() => window.scrollTo(0, 0));
};
const waitResult = async () => {
  await page.waitForURL(/\/scans\//, { timeout: 60000 });
  await page.waitForSelector(".verdict", { timeout: 60000 });
};

const timeline = [];
for (const seg of plan) {
  const start = now();
  const [kind, arg = ""] = seg.action.split(/:(.*)/s);
  // Action first, then the narration plays over the result.
  if (kind === "card") {
    const [title, sub] = arg.split("|");
    await page.setContent(card(title, sub ?? ""));
  } else if (kind === "home") {
    await goHome();
  } else if (kind === "sample") {
    await goHome();
    await sleep(600);
    await page.locator(".sample", { hasText: arg }).first().click();
    await waitResult();
  } else if (kind === "upload") {
    await goHome();
    await sleep(600);
    await page.locator('input[type=file][accept*=".eml"]').setInputFiles(path.join(emailsDir, arg));
    await waitResult();
  } else if (kind === "nav") {
    await page.getByRole("link", { name: arg, exact: true }).click();
    await sleep(800);
  }
  const actionTook = now() - start;
  const segStart = now();
  const caps = chunks(seg.say);
  const total = caps.reduce((n, c) => n + c.length, 0);
  // Show captions in proportion to their length; scroll results/research while speaking.
  const scrollable = kind === "sample" || kind === "upload" || kind === "nav";
  let scrolled = false, back = kind === "nav";
  for (const c of caps) {
    await page.evaluate((t) => window.__setCap?.(t), c);
    const ms = (seg.dur * 1000 * c.length) / total;
    const t = Date.now();
    if (scrollable && !scrolled && now() - segStart > seg.dur * 0.35) {
      scrolled = true;
      const m = await maxScroll();
      if (m > 40) await smoothScroll(kind === "nav" ? m : Math.min(m, 420), kind === "nav" ? Math.max(1500, seg.dur * 450) : 1200);
    }
    if (scrolled && !back && now() - segStart > seg.dur * 0.7) {
      back = true;
      await smoothScroll(0, 1000);
    }
    await sleep(Math.max(0, ms - (Date.now() - t)));
  }
  await page.evaluate(() => window.__setCap?.(""));
  await sleep(500);
  timeline.push({ id: seg.id, start: segStart, end: now(), actionTook });
  console.log(`${seg.id}: audio at ${segStart.toFixed(1)}s (action ${actionTook.toFixed(1)}s)`);
}
await sleep(800);
const video = page.video();
await ctx.close();
await browser.close();
fs.renameSync(await video.path(), path.join(outDir, "screen.webm"));
fs.writeFileSync(path.join(outDir, "timeline.json"), JSON.stringify(timeline, null, 2));
