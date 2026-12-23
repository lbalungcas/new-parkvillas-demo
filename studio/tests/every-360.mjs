// node every-360.mjs <out folder> <villa|deck|spa|rooms|lounge|ground> <from> <to> [address] : every view of the places from..to, one picture each
import puppeteer from 'puppeteer-core'; import fs from 'fs';
const [,, out, floor, from, to, url = 'http://localhost:4173/'] = process.argv;
const D = JSON.parse(fs.readFileSync(new URL('../../src/data/places.json', import.meta.url), 'utf8'))[floor].slice(+from, +to);
fs.mkdirSync(out, { recursive: true });
const b = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--hide-scrollbars'] });
const p = await b.newPage(); await p.setViewport({ width: 1100, height: 760 });
const log = []; p.on('console', (e) => { if (e.type() === 'error' || e.type() === 'warn') log.push(e.text().slice(0, 200)); }); p.on('pageerror', (e) => log.push('PAGE ' + e.message.slice(0, 300))); p.on('response', (r) => { if (r.status() >= 400) log.push(r.status() + ' ' + r.url()); });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
let n = 0;
for (const q of D) {
  if (!n) await p.goto(`${url}?debug#${floor}${floor === 'villa' ? '-38' : ''}/${q.id}`, { waitUntil: 'domcontentloaded' }).then(() => p.waitForFunction(() => document.querySelector('.app') && !document.querySelector('.boot'), { timeout: 40000 }));
  else { await p.keyboard.press('Escape'); await wait(330); await p.evaluate((h) => { location.hash = h; }, `#${floor}${floor === 'villa' ? '-38' : ''}/${q.id}`); }
  for (let i = 0; i < q.views.length; i++) {
    if (i) await p.click(`.views button:nth-child(${i + 1})`);
    await p.waitForSelector('.room-view .view.in', { timeout: 15000 }).catch(() => log.push('not shown ' + q.id));
    await wait(i ? 1700 : 1250);
    const box = await p.$('.room-box'), t = await p.evaluate(() => [document.querySelector('.room footer small').textContent, document.querySelector('.room footer h2').textContent, 'beam ' + document.querySelector('.beam g').getAttribute('transform') + ', marker ' + ['left', 'top'].map((k) => parseFloat(document.querySelector('.here').style[k]).toFixed(1)).join(' ')].join(' | '));
    await box.screenshot({ path: `${out}/${floor}-${q.no}-${i}.jpg`, type: 'jpeg', quality: 80 }); n++;
    console.log(floor, q.no, q.id, 'view', i + 1, t);
  }
}
console.log(floor, n, 'views;', log.length ? [...new Set(log)].join('\n') : 'no errors'); await b.close();
