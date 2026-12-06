// node render.mjs <page.html> <out.png|out.pdf> [width] [height] [scale]
// PNG: one screenshot of the page at width x height CSS px, deviceScaleFactor = scale (default 1).
// PDF: US Letter portrait, the page scaled by `scale` (default 0.7) to fit, backgrounds printed.
// 6th arg 'margin0' (opt-in, template P): borderless Letter PDF at the page's own CSS size (@page), one PDF page per
// .page element; the page HTML carries its own margins. Without it, behaviour is unchanged (template A).
// Waits for web fonts + images; reports any element whose text overflows its box (cut-off check) on stderr, exit 3.
import { spawn } from 'child_process'; import fs from 'fs'; import os from 'os'; import path from 'path';
const root = os.homedir() + '/.cache/ms-playwright';
const bin = fs.readdirSync(root).filter((d) => d.startsWith('chromium_headless_shell')).sort().reverse()
  .flatMap((d) => fs.readdirSync(`${root}/${d}`).map((x) => `${root}/${d}/${x}/chrome-headless-shell`)).find(fs.existsSync);
const [html, out, W = '1080', H = '1350', S, MODE] = process.argv.slice(2);
const margin0 = MODE === 'margin0';
const isPdf = out.endsWith('.pdf');
const scale = S ? +S : (isPdf ? 0.7 : 1);
const port = 9833 + Math.floor(Math.random() * 500);
const ch = spawn(bin, ['--headless', `--remote-debugging-port=${port}`, '--no-sandbox', '--hide-scrollbars',
  '--allow-file-access-from-files', `--window-size=${W},${H}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws;
for (let i = 0; i < 40; i++) { try { const t = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); const p = t.find((x) => x.type === 'page'); if (p) { ws = new WebSocket(p.webSocketDebuggerUrl); break; } } catch {} await sleep(250); }
await new Promise((r) => ws.addEventListener('open', r));
let id = 0; const pending = {};
ws.addEventListener('message', (e) => { const m = JSON.parse(e.data); if (pending[m.id]) { pending[m.id](m.result); delete pending[m.id]; } });
const cmd = (method, params = {}) => new Promise((r) => { const i = ++id; pending[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
await cmd('Emulation.setDeviceMetricsOverride', { width: +W, height: Math.ceil(+H), deviceScaleFactor: isPdf ? 1 : scale, mobile: false });
await cmd('Page.enable');
await cmd('Page.navigate', { url: 'file://' + path.resolve(html) });
const r = await cmd('Runtime.evaluate', { awaitPromise: true, returnByValue: true, expression: `(async () => {
  for (let i = 0; i < 60 && document.readyState !== 'complete'; i++) await new Promise((r) => setTimeout(r, 250));
  await document.fonts.ready;
  const fonts = [...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family + ' ' + f.weight);
  const over = [];
  for (const el of document.querySelectorAll('body *')) {
    if (el.closest('svg')) continue;
    const cs = getComputedStyle(el);
    if (el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0 && cs.overflowX !== 'visible')
      over.push('x: ' + (el.className || el.tagName) + ' :: ' + el.textContent.trim().slice(0, 60));
    if (el.scrollHeight > el.clientHeight + 1 && el.clientHeight > 0 && cs.overflowY !== 'visible')
      over.push('y: ' + (el.className || el.tagName) + ' :: ' + el.textContent.trim().slice(0, 60));
  }
  let tall = 0;
  for (const page of document.querySelectorAll('.page')) tall = Math.max(tall, page.scrollHeight - page.clientHeight);
  // flex column pages: a footer pushed below the bottom edge does not raise scrollHeight, so check children too
  for (const page of document.querySelectorAll('.page')) {
    const pb = page.getBoundingClientRect().bottom;
    for (const c of page.children) tall = Math.max(tall, Math.ceil(c.getBoundingClientRect().bottom - pb));
  }
  return { over, tall, fonts: fonts.length };
})()` });
await sleep(300);
let buf;
if (isPdf) {
  const pdf = await cmd('Page.printToPDF', margin0
    ? { printBackground: true, paperWidth: 8.5, paperHeight: 11, marginTop: 0, marginBottom: 0, marginLeft: 0,
        marginRight: 0, scale: 1, preferCSSPageSize: true }
    : { printBackground: true, paperWidth: 8.5, paperHeight: 11, marginTop: 0.3,
        marginBottom: 0.3, marginLeft: 0.3, marginRight: 0.3, scale, preferCSSPageSize: false });
  buf = Buffer.from(pdf.data, 'base64');
} else {
  const shot = await cmd('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: +W, height: +H, scale: 1 } });
  buf = Buffer.from(shot.data, 'base64');
}
fs.writeFileSync(out, buf);
const v = (r.result && r.result.value) || { over: [], tall: 0 };
if (!v.fonts) console.error('WARNING: web font did not load (fallback font used)');
if (v.tall > 0) console.error(`OVERFLOW: page content is ${v.tall}px taller than the page`);
for (const o of v.over) console.error('CUT-OFF ' + o);
ch.kill(); process.exit(v.over.length || v.tall > 0 ? 3 : 0);
