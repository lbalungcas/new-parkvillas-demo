// node visit-phone.mjs [address] : the same kind of visit on a phone, by touch, upright and then sideways
import puppeteer from 'puppeteer-core';
const url = process.argv[2] || 'http://localhost:4173/';
const b = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
for (const [w, h] of [[390, 844], [844, 390]]) {
  const p = await b.newPage(); await p.setViewport({ width: w, height: h, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  const log = []; p.on('console', (e) => { if (e.type() === 'error' || e.type() === 'warn') log.push(e.type() + ': ' + e.text().slice(0, 300)); }); p.on('pageerror', (e) => log.push('PAGE ' + e.message.slice(0, 400)));
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const st = () => p.evaluate(() => { const o = (s) => { const e = document.querySelector(s); return e ? +getComputedStyle(e).opacity : null; }; return [document.querySelector('.app').className.replace('app phone', '').trim(), location.hash || '-', 'plan ' + o('.plan-layer'), 'tower ' + o('.tower-layer'), 'dots ' + document.querySelectorAll('.dot').length, 'room ' + !!document.querySelector('.room'), document.title].join(' | '); });
  const still = async () => { const t = Date.now(); while (Date.now() - t < 9000) { if (await p.evaluate(() => !document.querySelector('.app').classList.contains('moving'))) return; await wait(50); } };
  const say = async (n) => console.log(n.padEnd(26), await st());
  const tap = async (sel, k = 0) => { const q = await p.evaluate((s, k) => { const e = document.querySelectorAll(s)[k]; if (!e) return null; e.scrollIntoView({ block: 'nearest' }); const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, sel, k); if (!q) { console.log('   nothing at', sel); return; } await p.touchscreen.tap(...q); };
  console.log(`--- ${w} x ${h}`); await p.goto(url, { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.app') && !document.querySelector('.boot'), { timeout: 40000 }); await wait(300); await say('opened');
  await tap('.lift [data-to=deck]'); await wait(400); await say('deck picked'); await tap('.phone-tower .cream'); await wait(150); await still(); await wait(500); await say('open it');
  await tap('.dot', 2); await wait(1600); await say('dot 03'); await tap('.room-tools button:last-child'); await wait(700); await say('closed');
  await tap('.nav [data-to=villa]'); await wait(150); await still(); await wait(500); await say('villa in the bar');
  await tap('.picker-head'); await wait(500); await say('list open'); await tap('.rooms button:not(.storey button)', 4); await wait(1600); await say('place in the list'); await p.goBack(); await wait(700); await say('back');
  await tap('.nav [data-to=deck]'); await wait(150); await still(); await wait(500); await say('deck in the bar'); await tap('.dot', 2); await wait(1600); await tap('.map-plan'); await wait(600); await tap('.map .spot:not(.part)', 5); await wait(1800); await say('a place on the plan'); await tap('.room-tools button:last-child'); await wait(700);
  for (const f of ['spa', 'rooms', 'lounge', 'ground', 'tower']) { await tap(`.nav [data-to=${f}]`); await wait(150); await still(); await wait(500); await say(f + ' in the bar'); if ((await p.evaluate(() => location.hash)) !== (f === 'tower' ? '' : '#' + f)) console.log('FAILED: ' + f); }
  for (const f of ['spa', 'lounge']) { await tap(`.lift [data-to=${f}]`); await wait(400); await tap('.phone-tower .cream'); await wait(150); await still(); await wait(400); await say(f + ' from the tower'); if ((await p.evaluate(() => location.hash)) !== '#' + f) console.log('FAILED: ' + f); await tap('.nav [data-to=tower]'); await wait(150); await still(); await wait(500); }
  console.log(log.length ? [...new Set(log)].join('\n') : 'no errors'); await p.close();
}
await b.close();
