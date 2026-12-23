// node opening.mjs [address] : what somebody in a hurry may do while the opening still glides back from the tower
import puppeteer from 'puppeteer-core';
const url = process.argv[2] ?? 'http://localhost:4173/', wait = (ms) => new Promise((r) => setTimeout(r, ms)), bad = [];
const b = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
async function visit(name, [w, h, phone], act, check) {
  const p = await b.newPage(), log = []; p.asked = []; p.on('request', (r) => p.asked.push([Date.now(), r.url()])); await p.setViewport({ width: w, height: h, isMobile: !!phone, hasTouch: !!phone, deviceScaleFactor: phone ? 2 : 1 });
  p.on('pageerror', (e) => log.push('PAGE ' + e.message.slice(0, 300))); p.on('console', (e) => { if (e.type() === 'error') log.push(e.text().slice(0, 200)); });
  // how far the tower is on its way, at every picture since the cover began to go
  await p.evaluateOnNewDocument(() => { window.__way = []; const f = () => { const e = document.querySelector('.tower-layer'); if (e && document.querySelector('.boot.off')) window.__way.push([performance.now(), new DOMMatrix(e.style.transform).a]); requestAnimationFrame(f); }; requestAnimationFrame(f); });
  await p.goto(url + (phone ? '?device=small' : '?device=large'), { waitUntil: 'domcontentloaded' }); await p.waitForSelector('.boot.off', { timeout: 30000 }); await act(p);
  const s = await p.evaluate(() => {
    const way = window.__way, end = way.at(-1)[1], app = document.querySelector('.app').className, dot = document.querySelector('.leader circle'), lit = document.querySelector('.lit .corners')?.getBoundingClientRect();
    return { rest: (way.find((q) => q[1] === end)[0] - way[0][0]) / 1000, plan: app.includes('at-plan') && !app.includes('moving'), hash: location.hash, buttons: !!document.querySelector('.phone-tower'), card: document.querySelector('.floor-card small')?.textContent ?? '',
      off: dot && lit ? [+dot.getAttribute('cx') - lit.right, +dot.getAttribute('cy') - (lit.top + lit.bottom) / 2] : null, tower: document.querySelector('.tower-layer').style.transform };
  });
  const wrong = await check(s, p); if (wrong) bad.push(name); if (log.length) bad.push(name + ': ' + log.join('; '));
  console.log((wrong ? 'FAILED' : 'good').padEnd(7), name.padEnd(30), `at rest after ${s.rest.toFixed(1)} s`, s.card, s.off ? `(its line ${s.off.map((q) => q.toFixed(0)).join(' and ')} pixels off the storey)` : '', s.hash); await p.close();
}
const PC = [1920, 950], PHONE = [390, 844, true], beside = (s) => s.card && s.off && s.off[0] > 0 && s.off[0] < 12 && Math.abs(s.off[1]) < 8;
await visit('left alone', PC, () => wait(3900), (s) => s.rest < 2.9 || s.rest > 3.8 || s.card);
await visit('pointed at a storey', PC, async (p) => { await wait(800); await p.mouse.move(900, 300); await p.mouse.move(945, 400, { steps: 3 }); await wait(1500); }, (s) => s.rest > 2.2 || !beside(s));
// (what the page fetches ahead by itself at that moment must not take the place of the storey one has just pointed at)
await visit('pointed at the deck as it rests', PC, async (p) => {
  await p.waitForSelector('.zones:not(.wait)'); await wait(300); const [x, y] = await p.evaluate(() => { const r = document.querySelector('.zones [data-to=deck]').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; });
  await p.mouse.move(x - 4, y); await p.mouse.move(x, y); p.since = Date.now(); await wait(700);
}, (s, p) => !p.asked.some(([t, u]) => t < p.since + 700 && u.includes('/enter-deck')));
await visit('only passed over the tower', PC, async (p) => { await wait(800); for (const x of [600, 940, 1300]) await p.mouse.move(x, 400); await wait(3200); }, (s) => s.rest < 2.9 || s.card);
await visit('clicked a storey', PC, async (p) => { await wait(700); await p.mouse.click(930, 400); await wait(3400); }, (s) => !s.plan || !/^#villa-/.test(s.hash));
await visit('an arrow key', PC, async (p) => { await wait(800); await p.keyboard.press('ArrowUp'); await wait(1400); }, (s) => s.rest > 2.2 || !beside(s));
await visit('the window made smaller', PC, async (p) => { await wait(800); await p.setViewport({ width: 1366, height: 768 }); await wait(3600); }, async (s, p) => { await p.setViewport({ width: 1360, height: 768 }); await wait(300); await p.setViewport({ width: 1366, height: 768 }); await wait(300); return s.tower !== await p.evaluate(() => document.querySelector('.tower-layer').style.transform); });
await visit('phone: touched', PHONE, async (p) => { await wait(800); await p.touchscreen.tap(195, 300); await wait(1200); }, (s) => s.rest > 2.2 || !s.buttons);
await visit('phone: the deck in the bar', PHONE, async (p) => { await wait(600); const [x, y] = await p.evaluate(() => { const r = document.querySelector('.nav [data-to=deck]').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }); await p.touchscreen.tap(x, y); await wait(3600); }, (s) => !s.plan || s.hash !== '#deck');
await b.close(); console.log(bad.length ? 'FAILED: ' + bad.join(', ') : 'no errors'); process.exit(bad.length ? 1 : 0);
