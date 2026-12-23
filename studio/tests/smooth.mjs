// node smooth.mjs [address] : goes through a visit in a real Chrome window and tells, step by step, how many of the
// screen's pictures (60 a second on most) came in time, and the longest wait for one. About a minute and a half; leave the window alone.
//   SHOW=no       without a window (less like the real thing)      SIZE=1920x1080   the window's size
//   PHONE=yes     a phone held upright, by touch, without a window (844x390 instead of yes: held sideways)
//   PROFILE=dir   the browser's folder: kept, so that a second run is a second visit
//   CPU=4         a processor that many times slower               NET=20/5/40      a line of 20 Mbit/s, 5 up, 40 ms away
//   SCALE=2       twice as many pixels each way                    GPU=no           no graphics card at all
//   ONLY=360      (part of a step's name) print only these steps
//   KEEP=file     keep the browser's own full record of the visit (some 300 MB), to look into
import puppeteer from 'puppeteer-core'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const url = process.argv[2] ?? 'http://localhost:4173/', E = process.env, phone = !!E.PHONE && E.PHONE !== 'no', [W, H] = (phone ? (/x/.test(E.PHONE) ? E.PHONE : '390x844') : E.SIZE ?? '1920x1080').split('x').map(Number), show = E.SHOW !== 'no' && !phone, wait = (ms) => new Promise((r) => setTimeout(r, ms));
const own = !E.PROFILE, dir = E.PROFILE ?? fs.mkdtempSync(path.join(os.tmpdir(), 'pv-smooth-')), trace = path.join(os.tmpdir(), `pv-trace-${process.pid}.json`);
const b = await puppeteer.launch({ executablePath: E.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: show ? false : 'new', userDataDir: dir, defaultViewport: null, ignoreDefaultArgs: ['--enable-automation'],
  args: ['--autoplay-policy=no-user-gesture-required', '--no-first-run', '--no-default-browser-check', '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding', '--disable-features=CalculateNativeWinOcclusion', `--window-size=${W},${H}`, '--window-position=0,0', ...(show ? [`--app=${url}about:blank`.replace(/.*/, '--app=data:text/html,<title>Park Villas: measuring</title>')] : ['--hide-scrollbars']), ...(E.GPU === 'no' ? ['--disable-gpu'] : show ? [] : ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'])] });
const p = (await b.pages())[0], c = await p.createCDPSession(), log = [];
if (show && H >= 1080) { const { windowId } = await c.send('Browser.getWindowForTarget'); await c.send('Browser.setWindowBounds', { windowId, bounds: { windowState: 'fullscreen' } }); }
if (!show || E.SCALE) await p.setViewport({ width: W, height: H, deviceScaleFactor: +(E.SCALE ?? (phone ? 3 : 1)), isMobile: phone, hasTouch: phone });
p.on('pageerror', (e) => log.push('PAGE ' + e.message.slice(0, 300))); p.on('console', (e) => { if (e.type() === 'error') log.push(e.text().slice(0, 200)); });
await p.evaluateOnNewDocument(() => {
  const films = window.__films = []; const play = HTMLVideoElement.prototype.play;
  // every picture of a film as it is put up
  HTMLVideoElement.prototype.play = function () { if (!this.__seen) { this.__seen = true; const f = { at: 0, media: [], up: 0, q: null }; films.push(f); const v = this, each = (now, m) => { if (!v.paused) { f.at ||= now; f.media.push(m.mediaTime); f.up = m.presentedFrames; const q = v.getVideoPlaybackQuality(); f.q = [q.droppedVideoFrames, q.totalVideoFrames]; } v.requestVideoFrameCallback(each); }; v.requestVideoFrameCallback(each); } return play.call(this); };
  window.__raf = []; let a = 0; const t = (n) => { if (a) window.__raf.push([a, n - a]); a = n; requestAnimationFrame(t); }; requestAnimationFrame(t);
  // the moment the cover goes
  new MutationObserver((_, o) => { if (document.querySelector('.boot.off')) { performance.mark('STEP opening'); o.disconnect(); } }).observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });
});
if (E.CPU) await c.send('Emulation.setCPUThrottlingRate', { rate: +E.CPU });
if (E.NET) { const [d, u, l] = E.NET.split('/').map(Number); await c.send('Network.enable'); await c.send('Network.emulateNetworkConditions', { offline: false, latency: l, downloadThroughput: d * 125000, uploadThroughput: u * 125000 }); }
await p.tracing.start({ path: trace, categories: ['benchmark', 'blink.user_timing', ...(E.KEEP ? ['toplevel', 'cc', 'gpu', 'viz', 'blink', 'devtools.timeline', 'disabled-by-default-devtools.timeline', 'v8.execute', 'media', 'loading'] : [])] });
const mark = (n) => p.evaluate((n) => { performance.mark('STEP ' + n); }, n), at = (s, i = 0) => p.evaluate((s, i) => { const e = [...document.querySelectorAll(s)].at(i); if (!e) return null; const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width, r.height]; }, s, i);
// a mouse, or a finger
const hand = phone ? { tap: (x, y) => p.touchscreen.tap(x, y), down: (x, y) => p.touchscreen.touchStart(x, y), to: (x, y) => p.touchscreen.touchMove(x, y), up: () => p.touchscreen.touchEnd() }
  : { tap: (x, y) => p.mouse.click(x, y), down: async (x, y) => { await p.mouse.move(x, y); await p.mouse.down(); }, to: (x, y) => p.mouse.move(x, y), up: () => p.mouse.up() };
const click = async (s, i) => { const q = await at(s, i); if (!q) throw new Error('not there: ' + s); await hand.tap(q[0], q[1]); }, still = async (more = 300) => { await wait(200); for (let i = 0; i < 200; i++) { if (await p.evaluate(() => !document.querySelector('.app').classList.contains('moving'))) break; await wait(50); } await wait(more); };
// the pointer goes along a line, evenly, as a hand would
const glide = async (pts, ms) => { const n = Math.round(ms / 12), t0 = Date.now(); for (let i = 1; i <= n; i++) { const q = i / n * (pts.length - 1), k = Math.min(pts.length - 2, Math.floor(q)), f = q - k; await hand.to(pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f); const late = t0 + i * 12 - Date.now(); if (late > 0) await wait(late); } };
await p.goto(url + `?device=${phone ? 'small' : 'large'}`, { waitUntil: 'domcontentloaded' }); const vw = await p.evaluate(() => [innerWidth, innerHeight, devicePixelRatio]);
await mark('cover'); await p.waitForFunction(() => performance.getEntriesByName('STEP opening').length > 0, { timeout: 30000 }); await wait(4300);
await mark('tower at rest'); await wait(2500);
const nav = (f) => click(`.nav [data-to=${f}]`), X = vw[0], Y = vw[1], tx = X * 0.508;
await mark('along the storeys'); if (phone) for (let i = 0; i < 6; i++) { await click('.stepper button', 1); await wait(450); } else await glide([[tx, Y * 0.2], [tx, Y * 0.62], [tx, Y * 0.3]], 3000);
await mark('into the villa'); if (phone) await click('.phone-open .cream'); else await hand.tap(tx, Y * 0.3); await still();
await mark('villa at rest'); await wait(2200);
const th = await at('.thumb'), tr = await at('.track');
await mark('time of day'); await hand.down(th[0], th[1]); await glide([[th[0], th[1]], [tr[0] - tr[2] * 0.45, th[1]], [tr[0] + tr[2] * 0.2, th[1]], [tr[0] - tr[2] * 0.3, th[1]], [th[0], th[1]]], 4200); await hand.up(); await wait(500);
await mark('list of floors'); await click('.picker-head'); await wait(700); await click('.picker-head'); await wait(500);
await mark('villa to deck'); await nav('deck'); await still();
await mark('deck to spa'); await wait(900); await nav('spa'); await still();
await mark('spa to rooms'); await wait(900); await nav('rooms'); await still();
await mark('rooms to lounge'); await wait(900); await nav('lounge'); await still();
await mark('lounge to ground'); await wait(900); await nav('ground'); await still();
await mark('into a 360'); await click('.dot', 0); await p.waitForSelector('.room-view .in', { timeout: 20000 }); await wait(1400);
await mark('360 panning'); await wait(2200);
const v = await at('.room-view'), D = Math.min(420, v[2] * 0.36); await mark('360 dragged'); await hand.down(v[0], v[1]); await glide([[v[0], v[1]], [v[0] + D, v[1] + 40], [v[0] - D, v[1] - 40], [v[0] + D / 2, v[1]]], 3000); await hand.up(); await wait(700);
await mark('next 360'); await click('.steps button', 1); await wait(2600);
await mark('its plan made large'); await click('.map-plan'); await wait(1100);
await mark('elsewhere from it'); await click('.map .spot:not(.part)', -1); await wait(2600);
await mark('360 closed'); await click('.room-tools button', -1); await wait(700);
await mark('ground to villa'); await nav('villa'); await still();
await mark('back to the tower'); await nav('tower'); await still(1500);
await mark('in again'); if (phone) await click('.phone-open .cream'); else await hand.tap(tx, Y * 0.45); await still(700);
await mark('to midday'); await click('.daynight .end', 0); await wait(3400);
await mark('back, dusk falls'); await nav('tower'); await still(1900);
await mark('END'); await p.tracing.stop();
const raf = await p.evaluate(() => window.__raf), films = await p.evaluate(() => window.__films), marks = await p.evaluate(() => performance.getEntriesByType('mark').filter((m) => m.name.startsWith('STEP ')).map((m) => [m.name.slice(5), m.startTime])), hidden = await p.evaluate(() => document.hidden);
await b.close(); if (own) await wait(400), fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
const T = JSON.parse(fs.readFileSync(trace, 'utf8')).traceEvents; if (E.KEEP) fs.copyFileSync(trace, E.KEEP); fs.unlinkSync(trace);
const ends = T.filter((e) => e.name.startsWith('STEP ') && e.ph !== 'e').map((e) => [e.name.slice(5), e.ts, e.pid]), pid = ends[0][2];
// one report for every picture the browser meant to show: shown, or dropped
const F = [], open = new Map(); for (const e of T) if (e.name === 'PipelineReporter' && e.pid === pid) { const k = (e.id2?.local ?? e.id) + ':' + e.tid; if (e.ph === 'b' || e.ph === 'S') open.set(k, e); else if (e.ph === 'e' || e.ph === 'F') { const s = open.get(k); if (s) { const r = { ...(s.args?.frame_reporter ?? s.args?.chrome_frame_reporter), ...(e.args?.frame_reporter ?? {}) }; F.push({ a: s.ts, z: e.ts, state: r.state, smooth: r.affects_smoothness }); open.delete(k); } } }
F.sort((q, r) => q.z - r.z);
// (a picture that is made in two parts has two reports; it is one picture)
for (let i = F.length - 1; i > 0; i--) if (/PRESENTED/.test(F[i].state) && /PRESENTED/.test(F[i - 1].state) && F[i].z - F[i - 1].z < 1500) F.splice(i, 1);
console.log(`${phone ? 'phone' : show ? 'window' : 'no window'} ${vw[0]}x${vw[1]}${vw[2] !== 1 ? ' @' + vw[2] : ''}${E.CPU ? `, processor ${E.CPU}x slower` : ''}${E.NET ? `, line ${E.NET}` : ''}${E.GPU ? ', no graphics card' : ''}${hidden ? ' (HIDDEN!)' : ''}`);
console.log('step                 secs | shown a second, dropped | longest wait, from which second | page busy: waits over 25 ms, at which second');
let all = 0, lost = 0;
for (let i = 0; i < ends.length - 1; i++) {
  const [n, a] = ends[i], z = ends[i + 1][1]; if (E.ONLY && !n.includes(E.ONLY)) continue;
  const f = F.filter((q) => q.z >= a && q.z < z), up = f.filter((q) => /PRESENTED/.test(q.state)), no = f.filter((q) => /DROPPED/.test(q.state) && q.smooth !== false); let gap = 0, from = a; for (let k = 1; k < up.length; k++) if (up[k].z - up[k - 1].z > gap) { gap = up[k].z - up[k - 1].z; from = up[k - 1].z; } all += up.length; lost += no.length;
  const m0 = marks.find((m) => m[0] === n)[1], m1 = marks[marks.findIndex((m) => m[0] === n) + 1][1], w = raf.filter((q) => q[0] >= m0 && q[0] < m1 && q[1] > 25);
  const what = w.sort((q, r) => r[1] - q[1]).slice(0, 6).map((q) => `${Math.round(q[1])} at ${((q[0] - m0) / 1000).toFixed(1)}`).join(', ');
  console.log(`${n.padEnd(19)} ${((z - a) / 1e6).toFixed(1).padStart(5)} | ${String(Math.round(up.length / ((z - a) / 1e6))).padStart(3)}  ${String(no.length).padStart(4)} | ${String(Math.round(gap / 1000)).padStart(5)} ms at ${((from - a) / 1e6).toFixed(1).padStart(4)} | ${what}`);
}
console.log(`together: ${all} shown, ${lost} dropped (${(100 * lost / (all + lost)).toFixed(1)} %)`);
for (const f of films) if (f.media.length > 4) { const s = f.media, d = s.slice(1).map((q, i) => q - s[i]), step = [...d].sort((q, r) => q - r)[d.length >> 1] ?? 0; console.log(`film at ${(f.at / 1000).toFixed(1)} s (${Math.round(1 / step)} pictures a second): ${f.up} put up, ${f.q[0]} of ${f.q[1]} left out; the longest step the page saw: ${Math.round(Math.max(...d) / step)}`); }
console.log(log.length ? [...new Set(log)].join('\n') : 'no errors');
