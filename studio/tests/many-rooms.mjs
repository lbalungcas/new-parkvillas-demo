// node many-rooms.mjs [computer|phone] [address] : opens and closes 24 rooms one after another by hand (dot, X), counts the 3D contexts still held, reports what the console says
import puppeteer from 'puppeteer-core';
const phone = process.argv[2] === 'phone', url = process.argv[3] ?? 'http://localhost:4173/';
const b = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const p = await b.newPage(); await p.setViewport(phone ? { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true } : { width: 1600, height: 900 });
const log = {}; p.on('console', (e) => { if (e.type() === 'error' || e.type() === 'warn') { const t = e.type() + ': ' + e.text().slice(0, 160); log[t] = (log[t] ?? 0) + 1; } }); p.on('pageerror', (e) => { log['PAGE ' + e.message] = 1; });
await p.evaluateOnNewDocument(() => { window.__gl = []; const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, o) { const c = g.call(this, k, o); if (c && /webgl/.test(k) && !window.__gl.some((r) => r.deref() === c)) window.__gl.push(new WeakRef(c)); return c; }; });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
await p.goto(url + '#villa-38', { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.app.at-plan:not(.moving) .dot') && !document.querySelector('.boot'), { timeout: 40000 }); await wait(500);
let shown = 0; const n = await p.evaluate(() => document.querySelectorAll('.dot').length);
for (let i = 0; i < 24; i++) {
  await p.evaluate((i) => document.querySelectorAll('.dot')[i].click(), i % n); await p.waitForSelector('.room-box .view.in', { timeout: 15000 }).then(() => shown++, () => {}); await wait(250);
  await p.keyboard.press('Escape'); await p.waitForFunction(() => !document.querySelector('.room-box'), { timeout: 5000 }).catch(() => {}); await wait(150);
}
console.log(phone ? 'phone' : 'computer', '| opened and shown', shown, 'of 24 | contexts made', await p.evaluate(() => window.__gl.length), '| still working', await p.evaluate(() => window.__gl.filter((r) => r.deref() && !r.deref().isContextLost()).length), '|', Object.keys(log).length ? Object.entries(log).map(([k, v]) => v + 'x ' + k).join(' ; ') : 'console clean');
await b.close();
