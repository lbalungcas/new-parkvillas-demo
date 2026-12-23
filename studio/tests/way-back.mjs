// node way-back.mjs [address] [back|clicks] : the ways back to the tower, and clicks made while something still moves. The tower has to come back
// in its evening light (after a floor seen by day too) with every storey answering at once; of several quick clicks the last one
// counts; an address of the page that is no more (#arrival) leads to the tower. Both parts, or only one of them.
// PHONE=yes: by touch, on a phone held upright. CALM=yes: for somebody whose computer is set to show less motion
import puppeteer from 'puppeteer-core';
const part = process.argv.slice(2).find((a) => /^(back|clicks)$/.test(a)), url = (process.argv.slice(2).find((a) => a.startsWith('http')) ?? 'http://localhost:4173/').replace(/\?.*/, ''), phone = process.env.PHONE === 'yes', wait = (ms) => new Promise((r) => setTimeout(r, ms));
const b = await puppeteer.launch({ executablePath: process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--hide-scrollbars'] });
const p = await b.newPage(), q = await b.newPage(), log = []; await p.bringToFront(); let bad = 0;
p.on('pageerror', (e) => log.push('PAGE ' + e.message.slice(0, 200))); p.on('console', (m) => { if (m.type() === 'error') log.push(m.text().slice(0, 200)); });
await p.setViewport(phone ? { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true } : { width: 1440, height: 900 });
if (process.env.CALM) await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
const say = (n, ok, more = '') => { if (!ok) bad++; console.log((ok ? 'good  ' : 'FAILED') + ' ' + n + (more ? ': ' + more : '')); };
const state = () => p.evaluate(() => { const c = document.querySelector('.app').classList; return { at: c.contains('at-tower') ? 'tower' : 'plan', moving: c.contains('moving'), hash: location.hash, room: !!document.querySelector('.room'), card: document.querySelector('.floor-card')?.innerText.split('\n')[0] ?? '', dots: document.querySelectorAll('.dots .dot').length }; });
const until = async (f, ms = 12000) => { const t = Date.now(); while (Date.now() - t < ms) { const s = await state(); if (f(s)) return s; await wait(16); } return state(); };
// at rest: nothing has moved for a while (a click that waited begins right after the move before it)
const still = async () => { let n = 0; for (let i = 0; i < 400 && n < 6; i++) { n = (await state()).moving ? 0 : n + 1; await wait(50); } await wait(300); return state(); };
const mid = (s, i = 0) => p.evaluate((s, i) => { const e = [...document.querySelectorAll(s)].at(i); if (!e) return null; const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, s, i);
const tap = async (x, y) => (phone ? p.touchscreen.tap(x, y) : p.mouse.click(x, y)), press = async (s, i = 0) => { const m = await mid(s, i); if (!m) throw new Error('not there: ' + s); await tap(...m); };
const nav = (n) => press(`.nav [data-to=${n}]`), X = 680, storey = (y) => tap(X, y), day = async () => { await press('.daynight .end', 0); await wait(1700); };
const open = (y = 430) => (phone ? press('.phone-open .cream') : storey(y)), shot = () => p.screenshot({ encoding: 'base64' });
const fresh = async (h = '') => { await p.goto('about:blank'); await p.goto(url + (phone ? '?device=small' : '?device=large') + h, { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.app') && !document.querySelector('.boot'), { timeout: 40000 }); await still(); };
// how far two pictures of the page are apart, of 255, and how bright either is
const compare = (a, c) => q.evaluate(async (a, c) => {
  const px = async (s) => { const i = await createImageBitmap(await (await fetch('data:image/png;base64,' + s)).blob()), k = new OffscreenCanvas(i.width, i.height), x = k.getContext('2d'); x.drawImage(i, 0, 0); return x.getImageData(0, 0, i.width, i.height).data; };
  const A = await px(a), C = await px(c); let d = 0, l = 0, m = 0; for (let i = 0; i < A.length; i += 4) { d += Math.abs(A[i] - C[i]) + Math.abs(A[i + 1] - C[i + 1]) + Math.abs(A[i + 2] - C[i + 2]); l += C[i] + C[i + 1] + C[i + 2]; m += A[i] + A[i + 1] + A[i + 2]; } return [d, l, m].map((t) => t / A.length * 4 / 3);
}, a, c);

let s, d, l, m;
if (part !== 'clicks') {
await fresh(); if (!phone) await p.mouse.move(1300, 700); await wait(1500); const evening = await shot(); s = await state(); say('it opens on the tower', s.at === 'tower' && !s.hash);
await open(); s = await still(); say('a storey opens', s.at === 'plan' && /^#villa-\d+$/.test(s.hash) && s.dots === 21, s.hash);
// a visit by day, a 360 among it, and back
await day(); await press('.dots .dot', 1); await wait(2500); say('a 360', (await state()).room); await press('.room-tools .round', -1); await wait(700);
await nav('tower'); await until((t) => t.at === 'tower'); await wait(1500); await still(); if (!phone) await p.mouse.move(1300, 700); await wait(1500);
[d, l, m] = await compare(evening, await shot()); s = await state(); say('after a visit by day the tower is back in the evening', s.at === 'tower' && s.hash === '' && d < 6 && Math.abs(l - m) < 3, `${d.toFixed(1)} of 255 apart, brightness ${m.toFixed(0)} and ${l.toFixed(0)}`);
if (!phone) { const cards = []; for (let y = 200; y < 850; y += y < 680 ? 120 : 6) { await p.mouse.move(X, y, { steps: 3 }); await p.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 60))))); const k = (await state()).card; if (k && k !== cards.at(-1)) cards.push(k); } const low = cards.slice(-5).join(', '); say('every storey answers the pointer', low === 'Level 4 · 6th floor, Level 3 · 5th floor, Level 2 · 4th floor, Level 1 · 3rd floor, Ground floor' && cards.length >= 9, cards.join(', ')); await p.mouse.move(X, 430); await wait(300); }
await open(); s = await still(); say('and opens', s.at === 'plan' && /^#villa/.test(s.hash), s.hash);
// a storey picked at once, while the tower still draws back: evening, and by day
for (const by of ['evening', 'day']) for (const ms of [0, 250, 700]) { if (by === 'day') await day(); await nav('tower'); await until((t) => t.at === 'tower' && !t.moving); await wait(ms); await open(500); s = await still(); say(`picked ${ms} ms after the tower came into sight (${by})`, s.at === 'plan' && /^#villa/.test(s.hash) && s.dots === 21, s.hash); if (s.at === 'tower') { await open(); await still(); } }
}
if (part !== 'back') {
// clicks during a move
await fresh(); await wait(600); await open(); await wait(450); await nav('tower'); await wait(200); s = await still(); await wait(1200); say('"Tower" while the villa still opens', s.at === 'tower' && s.hash === '', s.at + s.hash);
await open(); await still(); await nav('deck'); await wait(350); await nav('ground'); s = await still(); say('"Ground" a moment after "Main Amenity Deck"', s.hash === '#ground' && s.dots === 9, s.hash);
for (const n of ['deck', 'villa', 'ground', 'tower', 'deck']) { await nav(n); await wait(70); } s = await still(); say('five quick clicks: the last one counts', s.hash === '#deck' && s.dots === 16, s.hash);
await nav('ground'); await wait(300); await nav('deck'); await wait(80); await nav('ground'); s = await still(); say('there, back, and there again', s.hash === '#ground', s.hash);
// the browser's own Back, in the middle of a move too
await nav('villa'); await still(); await p.goBack(); s = await still(); say("the browser's Back", s.hash === '#ground' && s.dots === 9, s.hash);
await nav('deck'); await wait(300); await p.goBack(); s = await still(); say('Back in the middle of a move', !s.moving && (s.hash === '#deck' ? s.dots === 16 : s.hash === '#ground' ? s.dots === 9 : s.at === 'tower'), s.at + s.hash);
// the slider on its way when another floor is asked for, by itself or under the hand: it comes to rest on one of its 24 hours
const hour = () => p.evaluate(() => { const k = parseFloat(document.querySelector('.thumb').style.left) / 100 * 23; return { off: Math.abs(k - Math.round(k)), time: document.querySelector('.time').textContent }; });
await nav('spa'); await still(); for (const [n, end, ms] of [['deck', 0, 450], ['lounge', 0, 250], ['rooms', 1, 600]]) { await press('.daynight .end', end); await wait(ms); await nav(n); s = await still(); const h = await hour(); say(`"${n}" while the slider still goes to the ${end ? 'moon' : 'sun'}`, s.hash === '#' + n && h.off < 1e-4, `it rests at ${h.time}`); }
{ const [x, y] = await mid('.thumb'), to = x - 61; if (phone) { await p.touchscreen.touchStart(x, y); await p.touchscreen.touchMove(x - 30, y); await p.touchscreen.touchMove(to, y); } else { await p.mouse.move(x, y); await p.mouse.down(); await p.mouse.move(to, y, { steps: 6 }); }
  await wait(120); const on = await hour(); await p.goBack(); s = await still(); if (phone) await p.touchscreen.touchEnd(); else await p.mouse.up(); await wait(400); const h = await hour(); say('Back while the slider is held', s.hash === '#lounge' && h.off < 1e-4, `held at ${on.time}, it rests at ${h.time}`); }
// the addresses of the page that is no more, and others that lead nowhere
for (const h of ['#arrival', '#arrival/lobby', '#roof', '#villa-99']) { await fresh(h); s = await still(); const ok = h === '#villa-99' ? s.hash === '#villa-50' : s.at === 'tower' && s.hash === ''; say('address ' + h, ok, s.at + ' ' + s.hash); }
await nav('villa'); await still(); await p.evaluate(() => { location.hash = '#arrival'; }); await wait(200); await still(); await wait(1300); s = await state(); say('#arrival typed while a floor is open', s.at === 'tower' && s.hash === '', s.at + s.hash);
await open(); await still(); say('no Arrival anywhere', !(await p.evaluate(() => /arrival/i.test(document.querySelector('.chrome').innerText + document.querySelector('.stage').innerText))) && (await p.evaluate(() => document.querySelectorAll('.nav button').length)) === 7, 'seven buttons in the bar');
}
await b.close(); console.log([...new Set(log)].join('\n') || 'no errors'); process.exit(bad || log.length ? 1 : 0);
