// node tablet.mjs [address] : tapping the names and the tower on a tablet
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), wait = (ms) => new Promise((r) => setTimeout(r, ms)), NAMES = ['villa', 'deck', 'spa', 'rooms', 'lounge', 'ground'];
for (const [w, h] of [[1180, 820], [820, 1180]]) {
  const p = await b.newPage(); await p.setViewport({ width: w, height: h, deviceScaleFactor: 2, isMobile: true, hasTouch: true }); const log = []; p.on('pageerror', (e) => log.push(e.message)); p.on('console', (e) => { if (e.type() === 'error') log.push(e.text()); });
  await p.goto((process.argv[2] ?? 'http://localhost:4173/') + '?device=large', { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.app') && !document.querySelector('.boot'), { timeout: 40000 }); await wait(300);
  const at = (s, k = 0) => p.evaluate((s, k) => { const e = document.querySelectorAll(s)[k]; if (!e) return null; const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, s, k), say = async (n) => console.log(`${w}x${h}`, n.padEnd(22), await p.evaluate(() => [location.hash, document.querySelector('.app').className, 'lit ' + !!document.querySelector('.lit'), 'names ' + document.querySelectorAll('.zones button').length].join(' | ')));
  // (a move is over when the page says so)
  const there = async (s) => { await wait(150); await p.waitForFunction((s) => document.querySelector(`.app.at-${s}:not(.moving)`) && !document.querySelector('.zones.wait'), { timeout: 12000 }, s).catch(() => log.push('not at the ' + s)); await wait(350); };
  await say('opened'); const n = await p.evaluate(() => document.querySelectorAll('.zones button').length);
  for (let i = 0; i < n; i++) { const q = await at('.zones button', i); await p.touchscreen.tap(...q); await there('plan'); await say('name ' + (i + 1)); if (!(await p.evaluate((f) => location.hash.startsWith('#' + f), NAMES[i]))) log.push('FAILED: the name of the ' + NAMES[i]); await p.evaluate(() => { location.hash = ''; }); await there('tower'); }
  const t = await p.evaluate(() => { const r = document.querySelector('.tower-layer').getBoundingClientRect(); return [r.x + r.width * 1366 / 2731, r.y + r.height * 620 / 1536]; }); await p.touchscreen.tap(...t); await there('plan'); await say('tower tapped'); console.log(log.join('\n') || 'no errors'); await p.close();
}
await b.close();
