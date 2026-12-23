// node every-move.mjs [address] [evening|day] : from every floor to every other one (30 ways), and from the tower into every floor and back, villas
// high and low among them. Each move has to play its film to the end without standing still, and lead where it should.
// PHONE=yes: by touch, on a phone held upright
import puppeteer from 'puppeteer-core';
const A = process.argv.slice(2), url = (A.find((a) => a.startsWith('http')) ?? 'http://localhost:4173/').replace(/\?.*/, ''), day = A.includes('day'), phone = process.env.PHONE === 'yes', wait = (ms) => new Promise((r) => setTimeout(r, ms));
const b = await puppeteer.launch({ executablePath: process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--hide-scrollbars'] });
const p = await b.newPage(), log = []; let bad = 0;
p.on('pageerror', (e) => log.push('PAGE ' + e.message.slice(0, 200))); p.on('console', (m) => { if (m.type() === 'error') log.push(m.text().slice(0, 200)); });
await p.setViewport(phone ? { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true } : { width: 1440, height: 900 });
// what each film did: when its first picture moved, how long it ever stood still, how much of it was shown
await p.evaluateOnNewDocument(() => {
  window.__films = []; const play = HTMLVideoElement.prototype.play, seen = new WeakSet();
  HTMLVideoElement.prototype.play = function () {
    if (this.isConnected && !this.closest('.rehearsal') && !seen.has(this)) {
      seen.add(this); const v = this, f = { first: 0, still: 0, part: 0 }; window.__films.push(f); let at = v.currentTime, t0 = performance.now();
      const step = () => { const t = performance.now(); if (!v.isConnected || !(v.duration > 0)) return; if (v.currentTime !== at) { f.first ||= t; at = v.currentTime; t0 = t; f.part = at / v.duration; } else if (f.first && f.part < 0.97) f.still = Math.max(f.still, t - t0); requestAnimationFrame(step); }; requestAnimationFrame(step);
    }
    return play.call(this);
  };
});
const state = () => p.evaluate(() => { const c = document.querySelector('.app').classList; return { tower: c.contains('at-tower'), moving: c.contains('moving'), hash: location.hash }; });
const still = async () => { let n = 0; for (let i = 0; i < 500 && n < 4; i++) { n = (await state()).moving ? 0 : n + 1; await wait(40); } return state(); };
const tap = (x, y) => (phone ? p.touchscreen.tap(x, y) : p.mouse.click(x, y));
const press = async (s, i = 0) => { const m = await p.evaluate((s, i) => { const e = [...document.querySelectorAll(s)].at(i); if (!e) return null; const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, s, i); if (!m) throw new Error('not there: ' + s); await tap(...m); };
let slow = 0, long = 0, moves = 0;
async function move(name, go, right) {
  moves++;
  await p.evaluate(() => { window.__films.length = 0; window.__t0 = performance.now(); }); await go(); await wait(60); const s = await still(), [f, t0] = await p.evaluate(() => [window.__films.at(-1), window.__t0]);
  const ok = right(s) && !!f && f.part > 0.9 && f.still < 400; if (!ok) bad++; if (f) { slow = Math.max(slow, f.first - t0); long = Math.max(long, f.still); }
  if (!ok) console.log('FAILED', name.padEnd(18), f ? `film after ${Math.round(f.first - t0)} ms, stood still for ${Math.round(f.still)} ms, ${Math.round(f.part * 100)} % of it shown` : 'no film', s.tower ? 'the tower' : s.hash);
}
const sun = async () => { if (day) { await press('.daynight .end', 0); await wait(1800); } }, to = (f) => move('to ' + f, () => press(`.nav [data-to=${f}]`), (s) => (f === 'tower' ? s.tower && !s.hash : !s.tower && s.hash.startsWith('#' + f)));
await p.goto(url + (phone ? '?device=small' : '?device=large'), { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.app') && !document.querySelector('.boot'), { timeout: 40000 }); await wait(3800);

// one round that takes each way between two floors once
const F = ['villa', 'deck', 'spa', 'rooms', 'lounge', 'ground'], left = Object.fromEntries(F.map((f) => [f, F.filter((g) => g !== f)])), path = [F[0]], round = [];
while (path.length) { const a = path.at(-1); if (left[a].length) path.push(left[a].shift()); else round.push(path.pop()); }
round.reverse();
// into the villa on its storey: a click on the tower; on a phone it lights the storey, and the button opens it
const storey = async (y) => { const [x, z] = await p.evaluate((y) => { const r = document.querySelector('.tower-layer').getBoundingClientRect(); return [r.x + (r.width * 1366) / 2731, r.y + (r.height * y) / 1536]; }, y); await tap(x, z); if (phone) { await wait(350); await press('.phone-open .cream'); } };
const floor = async (f) => { if (phone) { await press(`.lift [data-to=${f}]`); await wait(300); await press('.phone-open .cream'); } else await press(`.zones [data-to=${f}]`); };
await move('tower to villa', () => storey(560), (s) => /^#villa-3\d$/.test(s.hash)); await sun();
for (const f of round.slice(1)) await to(f);
await to('tower');
for (const y of [330, 740, 930, 1090]) { await wait(1300); await move('tower to villa', () => storey(y), (s) => /^#villa-\d+$/.test(s.hash)); await sun(); await to('tower'); }
for (const f of F.slice(1)) { await wait(1300); await move('tower to ' + f, () => floor(f), (s) => s.hash === '#' + f); await sun(); await to('tower'); }
await b.close();
console.log(`${phone ? 'phone' : 'computer'}, ${day ? 'by day' : 'in the evening'}: ${moves} moves, ${bad} wrong; a film moved ${Math.round(slow)} ms after the click at the latest and never stood still for longer than ${Math.round(long)} ms`);
console.log([...new Set(log)].join('\n') || 'no errors'); process.exit(bad || log.length ? 1 : 0);
