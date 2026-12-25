// node cut-off.mjs [address] [computer|phone|sideways] : is anything cut off, squeezed, pushed out of its panel or lying on something else? Every word and every sign in a button: on the tower
// with each floor's card, on every floor with the list of floors open (at its top and its end), in the 360 of every place with its large plan, and in "Book a viewing", in windows and phones of many sizes. OUT=<folder>: pictures of what went wrong (ALL=yes: of every look)
import puppeteer from 'puppeteer-core'; import fs from 'node:fs';
const args = process.argv.slice(2), url = (args.find((a) => a.startsWith('http')) ?? 'http://localhost:4173/').replace(/\?.*/, ''), only = args.find((a) => !a.startsWith('http')), wait = (ms) => new Promise((r) => setTimeout(r, ms));
const SIZES = { computer: ['1920x1080', '1280x580', '1024x768', '820x1180'], phone: ['390x844', '360x640', '320x568'], sideways: ['844x390', '667x375', '568x320'] };
const D = JSON.parse(fs.readFileSync(new URL('../../src/data/places.json', import.meta.url), 'utf8')), FLOORS = ['villa', 'deck', 'spa', 'rooms', 'lounge', 'ground'];
const longest = (f) => [...D[f]].sort((a, c) => c.name.length - a.name.length)[0];
// (scrollbars as people see them: they take room as well; a browser for every size, because a hidden tab does not draw)
const start = () => puppeteer.launch({ executablePath: process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', ignoreDefaultArgs: ['--hide-scrollbars'], args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const log = []; let bad = 0;
const find = () => {
  const out = [], seen = (e) => { for (let q = e; q; q = q.parentElement) { const s = getComputedStyle(q); if (s.visibility === 'hidden' || s.display === 'none' || +s.opacity < 0.05) return false; } return true; };
  // (the part of it that is in sight; none: rolled away in a list, or a note that is left out when there is no room for it)
  const inSight = (e, r) => {
    let { left: l, right: m, top: a, bottom: z } = r; const cuts = [];
    for (let q = e; q && q !== document.body; q = q.parentElement) {
      const s = getComputedStyle(q); if (s.overflowX === 'visible' && s.overflowY === 'visible') continue;
      const c = q.getBoundingClientRect(), left = c.left + q.clientLeft, right = left + (q.clientWidth || c.width), top = c.top + q.clientTop, bottom = top + (q.clientHeight || c.height), rolls = /auto|scroll/.test(s.overflowY);
      const x = Math.max(left - l, m - right), y = rolls ? 0 : Math.max(top - a, z - bottom); a = Math.max(a, top); z = Math.min(z, bottom); if (z - a < 1) return null;
      if (x > 0.6) { cuts.push(`${x.toFixed(0)} px cut off at the side`); l = Math.max(l, left); m = Math.min(m, right); } if (y > 3) cuts.push(`${y.toFixed(0)} px cut off`);
    }
    return { l, m, a, z, cuts };
  };
  const check = (e, r, what) => {
    if (r.width < 1 || r.height < 1 || !seen(e)) return; const v = inSight(e, r); if (!v) return;
    if (r.left < -0.6 || r.right > innerWidth + 0.6) out.push(`${what}: ${Math.round(Math.max(-r.left, r.right - innerWidth))} px outside the window`); if (v.cuts.length) out.push(`${what}: ${v.cuts.join(', ')}`);
  };
  const walk = document.createTreeWalker(document.querySelector('.app') ?? document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = walk.nextNode());) { const t = n.textContent.trim(); if (!t) continue; const g = document.createRange(); g.selectNodeContents(n); for (const r of g.getClientRects()) check(n.parentElement, r, `"${t.slice(0, 40)}"`); }
  for (const e of document.querySelectorAll('button svg')) {
    if (!seen(e)) continue; const r = e.getBoundingClientRect(), full = +(e.getAttribute('width') ?? 0), what = `the sign of "${(e.closest('button').getAttribute('aria-label') ?? e.closest('button').textContent).slice(0, 40)}"`;
    if (r.width < full * 0.9) out.push(`${what}: squeezed from ${full} to ${r.width.toFixed(0)} px`); else check(e, r, what);
  }
  // the large plan: whole, and its numbers beside one another
  const plan = document.querySelector('.map.large'), dots = plan ? [...plan.querySelectorAll('.spot:not(.part)')].map((e) => [e.textContent, e.getBoundingClientRect()]) : []; if (plan) check(plan, plan.getBoundingClientRect(), 'the large plan');
  for (let i = 0; i < dots.length; i++) for (let j = i + 1; j < dots.length; j++) { const [n, a] = dots[i], [m, c] = dots[j], d = Math.hypot(a.x - c.x, a.y - c.y); if (d < a.width * 0.8) out.push(`${n} and ${m} on the large plan lie on each other (${d.toFixed(0)} px apart)`); }
  const sign = plan?.querySelector('.map-size').getBoundingClientRect(); for (const [n, a] of dots) if (Math.hypot(a.x + a.width / 2 - sign.x - sign.width / 2, a.y + a.height / 2 - sign.y - sign.height / 2) < (a.width + sign.width) / 2 - 1) out.push(`the sign on the large plan covers ${n}`);
  // two words on top of each other, in panels and bars (dots and names on the plan have a test of their own: room-names.mjs)
  const L = [...document.querySelectorAll('.top, .nav, .picker, .daynight, .room footer, .phone-tower, .lift, .zones, .floor-card, .booking [role="dialog"]')].filter(seen).flatMap((box) => { const w = document.createTreeWalker(box, NodeFilter.SHOW_TEXT), r = []; for (let n; (n = w.nextNode());) { if (!n.textContent.trim() || !seen(n.parentElement)) continue; const g = document.createRange(); g.selectNodeContents(n); const v = inSight(n.parentElement, g.getBoundingClientRect()); if (v) r.push([n.textContent.trim(), v, box]); } return r; });
  for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) { const [s, a, q] = L[i], [t, c, z] = L[j]; if (q !== z) continue; const w = Math.min(a.m, c.m) - Math.max(a.l, c.l), h = Math.min(a.z, c.z) - Math.max(a.a, c.a); if (w > 1 && h > 3) out.push(`"${s.slice(0, 30)}" and "${t.slice(0, 30)}" lie on each other`); }
  return [...new Set(out)];
};
for (const kind of only ? [only] : Object.keys(SIZES)) await Promise.all(SIZES[kind].map(async (size) => {
  const [W, H] = size.split('x').map(Number), phone = kind !== 'computer', b = await start(), p = await b.newPage(), wrong = []; let looks = 0;
  p.on('pageerror', (e) => log.push('PAGE ' + e.message.slice(0, 200))); p.on('console', (m) => { if (m.type() === 'error') log.push(m.text().slice(0, 200)); });
  await p.setViewport({ width: W, height: H, deviceScaleFactor: phone ? 2 : 1, isMobile: phone, hasTouch: phone });
  const open = async (hash) => { await p.goto('about:blank'); await p.goto(`${url}?debug&device=${phone ? 'small' : 'large'}${hash}`, { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.app') && !document.querySelector('.boot'), { timeout: 60000 }); };
  const look = async (where) => { looks++; const r = await p.evaluate(find); wrong.push(...r.map((q) => `${where}: ${q}`)); if (process.env.OUT && (r.length || process.env.ALL)) await p.screenshot({ path: `${process.env.OUT}/cut-${size}-${where.replace(/[^a-z]+/gi, '-')}.png` }); };
  const press = (s) => p.evaluate((s) => document.querySelector(s)?.click(), s);
  const booking = async (from, where) => { await press(from); await p.waitForSelector('.booking'); await wait(450); await look(where + ', book a viewing'); await press('.booking .round'); await p.waitForFunction(() => !document.querySelector('.booking')); };
  await open(''); await wait(2600); await look('tower'); await booking('.top .cream', 'tower');
  for (const f of FLOORS) { if (phone) await press(`.lift [data-to="${f}"]`); else if (f === 'villa') await p.keyboard.press('ArrowUp'); else await p.hover(`.zones [data-to="${f}"]`); await p.waitForSelector(phone ? '.phone-tower' : '.floor-card'); await wait(450); await look(`tower, ${f}`); }
  for (const f of FLOORS) {
    await open(`#${f}${f === 'villa' ? '-38' : ''}`); await p.waitForSelector('.picker-head', { timeout: 30000 }); await wait(700); await look(f);
    await press('.picker-head'); await p.waitForSelector('.picker-body'); await wait(600); await look(f + ', the list'); await p.evaluate(() => { const q = document.querySelector('.picker-body'); q.scrollTop = q.scrollHeight; }); await wait(150); await look(f + ', the end of the list');
    await press('.rooms > button'); await p.waitForSelector('.room-view .view.in', { timeout: 40000 }); await wait(700); await look(f + ', a 360');
    if (!phone) { await press('.room-tools [aria-label="Fill the screen"]'); await wait(500); await look(f + ', a 360 that fills the screen'); }
    await press('.map-size'); await p.waitForSelector('.map.large'); await wait(500); let was = null;
    for (const q of D[f]) {   // (a finger that taps "next" again and again must not have to follow the button)
      await look(`${f}, the large plan at ${q.name}`); const at = await p.evaluate(() => { const r = document.querySelector('.steps button:last-child').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }), jump = was ? Math.hypot(at[0] - was[0], at[1] - was[1]) : 0; was = at;
      if (jump > 22) wrong.push(`${f}, ${q.name}: the arrow for the next place jumps by ${jump.toFixed(0)} px`); if (q === longest(f)) await booking('.room footer .cream', `${f}, ${q.name}`); await press('.steps button:last-child'); await wait(400);
    }
  }
  if (wrong.length) bad++; console.log((wrong.length ? 'FAILED ' : 'good   ') + `${kind} ${size}: ${looks} looks, ${wrong.length} things cut off`); for (const w of wrong) console.log('         ' + w); await b.close();
}));
console.log(log.length ? 'errors: ' + [...new Set(log)].join('\n') : 'no errors'); process.exit(bad || log.length ? 1 : 0);
