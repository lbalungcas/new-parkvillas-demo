// node any-order.mjs [address] [seed] [seconds] : the page used in any order: buttons, storeys, dots, drags, keys, the browser's Back, addresses and
// window sizes at random, quickly and slowly, also in the middle of a move. Every few steps it has to come to rest as it should: a floor
// with its dots and its address, or the tower without one, nothing left over it, no error; in the end the tower as it was at the start.
// The seed decides what is done, so a run that fails can be done again. PHONE=yes: by touch, on a phone that is turned now and then
import puppeteer from 'puppeteer-core';
const args = process.argv.slice(2), url = (args.find((a) => a.startsWith('http')) ?? 'http://localhost:4173/').replace(/\?.*/, ''), [seed = 1, secs = 55] = args.filter((a) => /^\d+$/.test(a)).map(Number), phone = process.env.PHONE === 'yes', wait = (ms) => new Promise((r) => setTimeout(r, ms));
let z = seed * 0x9e3779b9 >>> 0; const rnd = () => { z = z + 0x6d2b79f5 | 0; let t = Math.imul(z ^ z >>> 15, 1 | z); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }, one = (l) => l[Math.floor(rnd() * l.length)];
const b = await puppeteer.launch({ executablePath: process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--mute-audio', '--hide-scrollbars'] });
const p = await b.newPage(), q = await b.newPage(), log = [], done = []; await p.bringToFront(); let bad = 0, rests = 0;
p.on('pageerror', (e) => log.push('PAGE ' + e.message.slice(0, 200))); p.on('console', (m) => { if (m.type() === 'error') log.push(m.text().slice(0, 200)); });
const SIZES = phone ? [[390, 844], [844, 390], [360, 640]] : [[1440, 900], [1920, 1080], [1024, 600], [820, 1180], [1280, 640]]; let [W, H] = SIZES[0];
const size = async (w, h) => { [W, H] = [w, h]; await p.setViewport(phone ? { width: w, height: h, deviceScaleFactor: 2, isMobile: true, hasTouch: true, isLandscape: w > h } : { width: w, height: h }); };
const DOTS = { villa: 21, deck: 16, spa: 8, rooms: 3, lounge: 6, ground: 9 }, say = (n, ok, more = '') => { if (!ok) { bad++; console.log(`FAILED ${n}: ${more}\n   last steps: ${done.slice(-14).join(' | ')}`); } };
const state = () => p.evaluate(() => {
  const $ = (s) => document.querySelector(s), c = $('.app')?.classList, see = (e) => !!e && e.getClientRects().length > 0 && +getComputedStyle(e).opacity > .9, k = parseFloat($('.thumb')?.style.left ?? '0') / 100 * 23;
  return { at: c?.contains('at-tower') ? 'tower' : 'plan', moving: !!c?.contains('moving'), hash: location.hash, room: !!$('.room'), booking: !!$('.booking'), inert: !!$('.stage')?.inert, dots: [...document.querySelectorAll('.dots .dot')].length, off: Math.abs(k - Math.round(k)), nav: see($('.nav')), videos: document.querySelectorAll('video').length, canvases: document.querySelectorAll('canvas').length, boot: !!$('.boot'), on: $('.nav .on')?.dataset.to ?? null, lies: $('.tower-layer')?.style.transform };
});
// at rest: no move under way, and the tower no longer on its way to its place
const still = async () => { let n = 0, was = null; for (let i = 0; i < 400 && n < 8; i++) { const s = await state(); n = s.moving || s.boot || s.lies !== was ? 0 : n + 1; was = s.lies; await wait(50); } await wait(400); const { lies, ...s } = await state(); return lies === was ? s : { ...s, moving: true }; };
const tap = (x, y) => (phone ? p.touchscreen.tap(x, y) : p.mouse.click(x, y));
// what can be pressed now, and is not under something else (what leads away from the page is left out)
const buttons = () => p.evaluate(() => [...document.querySelectorAll('button, a[href^="#"], .dot, .card')].map((e) => { const r = e.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2; return { x, y, n: (e.getAttribute('aria-label') || e.dataset.to || e.innerText || e.className).replace(/\s+/g, ' ').slice(0, 26), ok: r.width > 0 && x > 0 && y > 0 && x < innerWidth && y < innerHeight && !e.disabled && e.contains(document.elementFromPoint(x, y)) }; }).filter((e) => e.ok && !/full ?screen|whole screen/i.test(e.n)));
const steps = {
  button: async () => { const l = await buttons(); if (!l.length) return 'no button'; const e = one(l); await tap(e.x, e.y); return e.n; },
  stage: async () => { const x = W * (.1 + .8 * rnd()), y = H * (.15 + .7 * rnd()); await tap(x, y); return `tap ${x | 0},${y | 0}`; },
  floor: async () => { const l = (await buttons()).filter((e) => /^(tower|villa|deck|spa|rooms|lounge|ground)$/.test(e.n) || /Tower|Sky|Deck|Amenities|Function|Lounge|Ground/.test(e.n)); if (!l.length) return 'no floor'; const e = one(l); await tap(e.x, e.y); return 'to ' + e.n; },
  drag: async () => { const [x, y, u, v] = [W * rnd(), H * (.15 + .7 * rnd()), W * rnd(), H * (.15 + .7 * rnd())]; if (phone) { await p.touchscreen.touchStart(x, y); await p.touchscreen.touchMove((x + u) / 2, (y + v) / 2); await p.touchscreen.touchMove(u, v); await p.touchscreen.touchEnd(); } else { await p.mouse.move(x, y); await p.mouse.down(); await p.mouse.move(u, v, { steps: 5 }); await p.mouse.up(); } return 'drag'; },
  slider: async () => { const m = await p.evaluate(() => { const r = document.querySelector('.thumb')?.getBoundingClientRect(); return r ? [r.x + r.width / 2, r.y + r.height / 2] : null; }); if (!m) return 'no slider'; const u = m[0] + (rnd() - .5) * 260; if (phone) { await p.touchscreen.touchStart(...m); await p.touchscreen.touchMove(u, m[1]); await p.touchscreen.touchEnd(); } else { await p.mouse.move(...m); await p.mouse.down(); await p.mouse.move(u, m[1], { steps: 4 }); await p.mouse.up(); } return 'slider'; },
  wheel: async () => { if (phone) return 'no wheel'; await p.mouse.move(W * rnd(), H * rnd()); await p.mouse.wheel({ deltaY: (rnd() - .5) * 900 }); return 'wheel'; },
  key: async () => { if (phone) return 'no key'; const k = one(['Escape', 'Escape', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Enter', 'Tab']); await p.keyboard.press(k); return k; },
  back: async () => { const on = rnd() < .75; await p.evaluate((on) => { if (on) history.length > 2 && location.hash && history.back(); else history.forward(); }, on); return on ? 'Back' : 'Forward'; },
  address: async () => { const h = one(['#villa-12', '#villa-50/living', '#deck', '#spa/sauna', '#rooms', '#lounge/bar', '#ground', '#arrival', '#nowhere/at-all', '']); await p.evaluate((h) => { location.hash = h; }, h); return 'address ' + h; },
  size: async () => { const s = one(SIZES); await size(...s); return 'window ' + s.join('x'); }
};
const CHANCE = ['button', 'button', 'button', 'button', 'floor', 'floor', 'floor', 'stage', 'stage', 'stage', 'drag', 'slider', 'wheel', 'key', 'key', 'back', 'address', 'size'];
await size(W, H); await p.goto(url + (phone ? '?device=small' : '?device=large'), { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.app') && !document.querySelector('.boot'), { timeout: 60000 }); await still(); if (!phone) await p.mouse.move(W - 140, H - 200); await wait(1600);
const start = await p.screenshot({ encoding: 'base64' }), t0 = Date.now();
while (Date.now() - t0 < secs * 1000) {
  for (let i = 0, n = 4 + Math.floor(rnd() * 9); i < n; i++) { const k = one(CHANCE); try { done.push(await steps[k]()); } catch (e) { done.push(`${k}! ${e.message.slice(0, 60)}`); if (/closed|detached/i.test(e.message)) { say('the page is gone', false, e.message); break; } } await wait(rnd() < .55 ? rnd() * 160 : rnd() * 1500); }
  if (phone) await p.touchscreen.touchEnd().catch(() => {}); else await p.mouse.up().catch(() => {});
  let s = await still(); rests++; const f = (/^#(\w+?)(?:-\d+)?(?:\/|$)/.exec(s.hash) ?? [])[1];
  say('it comes to rest', !s.moving, JSON.stringify(s)); say('the page behind a window is out of reach, and only then', s.inert === (s.room || s.booking), JSON.stringify(s));
  if (s.at === 'tower') say('the tower has no address', s.hash === '', JSON.stringify(s)); else { say('a floor has its address', !!DOTS[f], JSON.stringify(s)); say('its dots are there', s.dots === DOTS[f], JSON.stringify(s)); say('the slider stands on an hour', s.off < .02, JSON.stringify(s)); }
  say('no films or pictures pile up', s.videos < 12 && s.canvases < 8, JSON.stringify(s)); if (bad) break;
}
// and the way home: whatever is open closes, the tower stands as it did, and a storey opens
if (!bad) {
  await size(...SIZES[0]); for (let i = 0; i < 4 && (({ room, booking }) => room || booking)(await state()); i++) { await p.keyboard.press('Escape'); await wait(600); } let s = await still(); say('Escape closes what is open', !s.room && !s.booking, JSON.stringify(s)); if (s.at !== 'tower') { await p.evaluate(() => document.querySelector('.nav [data-to=tower]').click()); s = await still(); }
  say('the tower', s.at === 'tower' && s.hash === '', JSON.stringify(s)); if (!phone) await p.mouse.move(W - 140, H - 200); await wait(2400); const end = await p.screenshot({ encoding: 'base64' });
  const d = await q.evaluate(async (a, c) => { const px = async (s) => { const i = await createImageBitmap(await (await fetch('data:image/png;base64,' + s)).blob()), k = new OffscreenCanvas(i.width, i.height), x = k.getContext('2d'); x.drawImage(i, 0, 0); return x.getImageData(0, 0, i.width, Math.floor(i.height * .62)).data; }, A = await px(a), C = await px(c); let d = 0; for (let i = 0; i < A.length; i += 4) d += Math.abs(A[i] - C[i]) + Math.abs(A[i + 1] - C[i + 1]) + Math.abs(A[i + 2] - C[i + 2]); return d / (A.length / 4 * 3); }, start, end);
  say('the tower looks as at the start', d < 5, d.toFixed(1) + ' of 255 apart'); if (phone) { const [e] = (await buttons()).filter((e) => /^Open/.test(e.n)); await tap(e.x, e.y); } else await tap(680, 430); s = await still(); say('and a storey opens', /^#villa-\d+$/.test(s.hash) && s.dots === 21, JSON.stringify(s));
}
await b.close(); if (log.length) console.log([...new Set(log)].join('\n')); console.log(`seed ${seed}${phone ? ' phone' : ''}: ${done.length} steps, at rest ${rests} times, ${bad ? bad + ' FAILED' : 'all good'}${log.length ? ', ' + log.length + ' errors' : ', no errors'}`); process.exit(bad || log.length ? 1 : 0);
