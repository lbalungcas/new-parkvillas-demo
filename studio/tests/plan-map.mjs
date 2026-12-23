// node plan-map.mjs [address] [deck,spa,...] : the floor's plan in the corner of a 360. On every floor (or those named): does its beam point where the view looks, at
// rest and while one drags; does it follow from place to place; do its dots open their places; large and small again; and does it
// leave the other buttons free. PHONE=yes: a phone held upright, by touch (PHONE=844x390: sideways). SIZE=1280x580: another window of a computer
import puppeteer from 'puppeteer-core'; import fs from 'node:fs';
const args = process.argv.slice(2), url = (args.find((a) => a.startsWith('http')) ?? 'http://localhost:4173/').replace(/\?.*/, ''), only = args.find((a) => !a.startsWith('http'))?.split(','), phone = !!process.env.PHONE, [W, H] = phone ? (/x/.test(process.env.PHONE) ? process.env.PHONE : '390x844').split('x').map(Number) : (process.env.SIZE ?? '1440x900').split('x').map(Number), upright = H > W, wait = (ms) => new Promise((r) => setTimeout(r, ms));
const D = JSON.parse(fs.readFileSync(new URL('../../src/data/places.json', import.meta.url), 'utf8')), wrap = (a) => ((a % 360) + 540) % 360 - 180;
const b = await puppeteer.launch({ executablePath: process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--hide-scrollbars'] });
const p = await b.newPage(), log = []; let bad = 0; p.on('pageerror', (e) => log.push('PAGE ' + e.message.slice(0, 200))); p.on('console', (m) => { if (m.type() === 'error') log.push(m.text().slice(0, 200)); });
await p.setViewport({ width: W, height: H, deviceScaleFactor: phone ? 2 : 1, isMobile: phone, hasTouch: phone });
const say = (n, ok, more = '') => { if (!ok) bad++; console.log((ok ? 'good  ' : 'FAILED') + ' ' + n + (more ? ': ' + more : '')); };
const look = () => p.evaluate(() => {
  const q = (s) => document.querySelector(s), box = (e) => { if (!e) return null; const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map(Math.round); }, g = q('.beam g'), h = q('.here'), m = q('.map');
  return { name: q('.room h2')?.firstChild.textContent, no: q('.room footer small')?.textContent.split('· ').at(-1), beam: +(/rotate\(([-\d.]+)/.exec(g?.getAttribute('transform') ?? '')?.[1] ?? NaN), yaw: window.__pano?.cur.v.yaw, url: window.__pano?.cur.url, here: h && [parseFloat(h.style.left), parseFloat(h.style.top)], map: box(m), large: !!m?.classList.contains('large'), spots: document.querySelectorAll('.map .spot:not(.part)').length, close: box(q('.room-tools')), views: box(q('.views')), view: box(q('.room-view')), room: !!q('.room') };
});
const mid = (s, i = 0) => p.evaluate((s, i) => { const e = [...document.querySelectorAll(s)].at(i); if (!e) return null; const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, s, i);
const press = async (s, i = 0) => { const m = await mid(s, i); if (!m) throw new Error('not there: ' + s); await (phone ? p.touchscreen.tap(...m) : p.mouse.click(...m)); };
const hand = phone ? { down: (x, y) => p.touchscreen.touchStart(x, y), to: (x, y) => p.touchscreen.touchMove(x, y), up: () => p.touchscreen.touchEnd() } : { down: async (x, y) => { await p.mouse.move(x, y); await p.mouse.down(); }, to: (x, y) => p.mouse.move(x, y), up: () => p.mouse.up() };
const apart = (a, c) => !a || !c || a[2] <= c[0] || c[2] <= a[0] || a[3] <= c[1] || c[3] <= a[1];
// where the plan's direction for the view on screen lies on the map (a phone held upright shows most of the floors a quarter turned)
const FIRST = { villa: 'living', deck: 'cabana', ground: 'lounge', lounge: 'lounge', rooms: 'meeting', spa: 'treatment' }, north = new Map(Object.keys(FIRST).flatMap((f) => D[f]).flatMap((q) => q.views.flatMap((w) => [w.pano, w.bare].filter(Boolean).map((u) => [u, w])))), key = (u) => [...north.keys()].find((k) => u.replace(/\?.*/, '').endsWith('/' + k));
const off = (s, turned) => { const w = north.get(key(s.url)); return Math.abs(wrap(w.up + s.yaw - (turned ? 90 : 0) - s.beam)); };
const shown = async () => { await p.waitForSelector('.room-view .view.in', { timeout: 20000 }); await wait(1700); }, moved = async (was) => {   // until another picture is up and the view stands still
  let u = ''; for (let i = 0, n = 0; i < 250 && n < 8; i++) { const [url, m, yaw] = await p.evaluate(() => { const e = window.__pano; return [e?.cur.url, !!e?.moving, e?.cur.v.yaw.toFixed(1)]; }), now = url + yaw; n = url !== was && !m && now === u ? n + 1 : 0; u = now; await wait(60); } await wait(700);
};

for (const f of only ?? Object.keys(FIRST)) {
  const all = D[f], first = all.find((q) => q.id === FIRST[f]);
  await p.goto('about:blank'); await p.goto(`${url}?debug&device=${phone ? 'small' : 'large'}#${f}${f === 'villa' ? '-38' : ''}/${first.id}`, { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.app') && !document.querySelector('.boot'), { timeout: 40000 }); await shown();
  const isTurned = await p.evaluate(() => document.querySelector('.map').classList.contains('turned')); let s = await look();
  say(`${f}: ${s.name}, the whole floor with ${s.spots + 1} places`, s.spots === all.length - 1 && !s.large, `map ${s.map[2] - s.map[0]}x${s.map[3] - s.map[1]}${isTurned ? ', turned' : ''}`);
  say('   the beam points where one looks', off(s, isTurned) < 1.5, `${off(s, isTurned).toFixed(1)} degrees off`);
  if (process.env.OUT) await p.screenshot({ path: `${process.env.OUT}/map-${f}-${W}x${H}.jpg`, type: 'jpeg', quality: 90 });
  say('   the other buttons are free', apart(s.map, s.close) && apart(s.map, s.views) && s.map[0] >= s.view[0] && s.map[1] >= s.view[1]);
  // dragging: the beam goes along
  const cx = (s.view[0] + s.view[2]) / 2 + W * 0.2, cy = (s.view[1] + s.view[3]) / 2 + H * 0.12, y0 = s.yaw; await hand.down(cx, cy); let most = 0; for (let i = 1; i <= 24; i++) { await hand.to(cx - i * W * 0.018, cy); await wait(24); if (i % 6 === 0) most = Math.max(most, off(await look(), isTurned)); } await hand.up(); await wait(1500); s = await look();
  say('   and turns along', Math.abs(wrap(s.yaw - y0)) > 8 && off(s, isTurned) < 1.5 && most < 6, `the view by ${wrap(s.yaw - y0).toFixed(0)} degrees, the beam ${off(s, isTurned).toFixed(1)} off in the end, ${most.toFixed(1)} on the way`);
  if (first.views.length > 1) { const h = s.here; await press('.views button', 1); await moved(s.url); s = await look(); say('   the second view: the marker moves there', Math.hypot(s.here[0] - h[0], s.here[1] - h[1]) > 0.5 && off(s, isTurned) < 1.5, `${off(s, isTurned).toFixed(1)} degrees off`); }
  // the small one: with a mouse its dots open their places; for a finger they are too close to each other, there it only grows
  let n = s.name; if (!phone) { await press('.map .spot:not(.part)', 1); await moved(s.url); s = await look(); say('   a dot of the small plan opens its place', s.name !== n && off(s, isTurned) < 1.5, `${n} > ${s.name}`); n = s.name; }
  // its round sign first, at the edge that lies outside the plan; then the plan itself, where no dot is
  const point = (x, y) => (phone ? p.touchscreen.tap(x, y) : p.mouse.click(x, y)), small = s.map, sign = await p.evaluate(() => { const r = document.querySelector('.map-size').getBoundingClientRect(); return [r.right - 5, r.bottom - 8]; });
  await point(...sign); await wait(700); const grown = (await look()).large, back = await mid('.map-size'); await point(...back); await wait(700); say('   its round sign makes it large and small', grown && !(await look()).large);
  await point(...await p.evaluate(() => { const r = document.querySelector('.map-plan').getBoundingClientRect(); for (const v of [0.5, 0.35, 0.65, 0.2, 0.8]) for (const u of [0.5, 0.35, 0.65, 0.2, 0.8]) if (document.elementFromPoint(r.x + r.width * u, r.y + r.height * v)?.closest('.map-plan')) return [r.x + r.width * u, r.y + r.height * v]; })); await wait(700); s = await look(); const k = (s.map[2] - s.map[0]) / (small[2] - small[0]);
  say('   a click makes it large', s.large && k > 1.5 && s.map[0] >= 0 && s.map[1] >= 0 && s.map[2] <= W && s.map[3] <= s.view[3] && apart(s.map, s.close), `${s.map[2] - s.map[0]}x${s.map[3] - s.map[1]}`);
  // which dots cover another one so far that it cannot be hit
  const hidden = await p.evaluate(() => [...document.querySelectorAll('.map .spot')].filter((e) => { const r = e.getBoundingClientRect(), h = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return h?.closest('.spot') !== e; }).map((e) => e.getAttribute('aria-label')));
  say('   every dot of it can be hit', !hidden.length, hidden.join('; '));
  await press('.map .spot:not(.part)', -1); await moved(s.url); s = await look(); say('   a number of the large plan opens its place', s.name !== n && off(s, isTurned) < 1.5 && s.large === !phone, `${n} > ${s.name}, ${off(s, isTurned).toFixed(1)} degrees off, ${s.large ? 'still large' : 'small again'}`);
  if (!phone) { await p.keyboard.press('Escape'); await wait(600); s = await look(); say('   Escape makes it small first', s.room && !s.large); await p.keyboard.press('Escape'); await wait(700); say('   and then closes the 360', !(await look()).room); }
}
await b.close(); console.log([...new Set(log)].join('\n') || 'no errors'); process.exit(bad || log.length ? 1 : 0);
