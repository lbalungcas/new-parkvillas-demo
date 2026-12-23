// node record-computer.mjs <out folder> [address] : a visit from start to end, recorded with the pointer shown (W=1600 H=900); frames and their times
import puppeteer from 'puppeteer-core'; import fs from 'node:fs';
const [,, out, url = 'http://localhost:4173/?device=large'] = process.argv, W = +(process.env.W ?? 1600), H = +(process.env.H ?? 900);
const b = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--hide-scrollbars'] });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const warm = await b.newPage(); await warm.setViewport({ width: W, height: H }); await warm.goto(url + '#villa-38/living', { waitUntil: 'domcontentloaded' }); await wait(9000); await warm.evaluate(() => { location.hash = '#deck/ledge'; }); await wait(9000); await warm.close();
const p = await b.newPage(); await p.setViewport({ width: W, height: H }); const log = []; p.on('console', (e) => { if (e.type() === 'error') log.push(e.text().slice(0, 200)); }); p.on('pageerror', (e) => log.push('PAGE ' + e.message));
await p.evaluateOnNewDocument(() => addEventListener('DOMContentLoaded', () => {
  const c = document.createElement('div'); c.innerHTML = '<svg width="26" height="30" viewBox="0 0 26 30"><path d="M3 2v21l5.600-5 3.700 8.400 3.700-1.600-3.700-8.200h7.700z" fill="#fff" stroke="#111" stroke-width="1.600" stroke-linejoin="round"/></svg>';
  Object.assign(c.style, { position: 'fixed', left: 0, top: 0, zIndex: 9999, pointerEvents: 'none', transform: 'translate(-60px,-60px)', filter: 'drop-shadow(0 2px 5px rgba(0,0,0,.5))' }); document.documentElement.append(c);
  addEventListener('pointermove', (e) => { c.style.transform = `translate(${e.clientX - 3}px, ${e.clientY - 2}px)`; }, true);
}));
let X = 1180, Y = 620; const ease = (t) => t * t * (3 - 2 * t);
const go = async (x, y, ms = 700) => { const a = X, c = Y, t0 = Date.now(); for (;;) { const t = Math.min(1, (Date.now() - t0) / ms), e = ease(t); await p.mouse.move(a + (x - a) * e, c + (y - c) * e); if (t === 1) break; await wait(8); } X = x; Y = y; };
const mid = (sel, k = 0) => p.evaluate((s, k) => { const r = document.querySelectorAll(s)[k].getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, sel, k);
const to = async (sel, k, ms) => go(...await mid(sel, k), ms), press = async () => { await p.mouse.down(); await wait(60); await p.mouse.up(); };
const drag = async (x, y, ms) => { await p.mouse.down(); await go(x, y, ms); await p.mouse.up(); };
const still = async () => { await wait(120); while (await p.evaluate(() => document.querySelector('.app').classList.contains('moving'))) await wait(30); };
const D = JSON.parse(fs.readFileSync(new URL('../../src/data/places.json', import.meta.url), 'utf8')), at = (f, id) => D[f].findIndex((q) => q.id === id);   // a place's dot
fs.mkdirSync(out, { recursive: true }); for (const f of fs.readdirSync(out)) fs.unlinkSync(out + '/' + f);
const cdp = await p.createCDPSession(), T = []; let n = 0;
cdp.on('Page.screencastFrame', (f) => { T.push(f.metadata.timestamp); fs.writeFileSync(`${out}/${String(n++).padStart(5, '0')}.jpg`, Buffer.from(f.data, 'base64')); cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}); });
await p.goto('about:blank'); await p.goto(url, { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.boot.off, .stage') && !document.querySelector('.boot:not(.off)')); await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 94, everyNthFrame: 1 });
const say = (s) => console.log((Date.now() - t0) / 1000, s), t0 = Date.now();
await wait(5600); say("hover"); await go(770, 640, 900); await go(768, 440, 1500); await go(768, 292, 1100); await wait(500);
say('villa'); await press(); await still(); await wait(500); await to('.dot', 1, 800); await wait(900); say('living'); await press(); await wait(2600);
await go(1050, 420, 400); await drag(560, 400, 2600); await wait(300); await go(1000, 420, 500); await drag(620, 440, 2200); await wait(500); say('close'); await to('.room-tools button:last-child', 0, 600); await press(); await wait(700);
say('slider'); const [sx, sy] = await mid('.thumb'); await go(sx, sy, 700); await p.mouse.down(); await go(640, sy, 3000); await wait(700); await go(sx, sy, 2600); await p.mouse.up(); await wait(500);
say('list'); await to('.picker-head', 0, 700); await press(); await wait(700); await to('.floor-row[data-to=deck]', 0, 600); await press(); await still(); await wait(900);
say('ledge'); await to('.dot', 8, 800); await wait(900); await press(); await wait(2400); await go(1000, 400, 400); await drag(520, 410, 3000); await wait(400); await to('.room-tools button:last-child', 0, 600); await press(); await wait(600);
say('plan in the 360'); await to('.dot', 2, 800); await wait(500); await press(); await wait(2400); await to('.map-plan', 0, 700); await press(); await wait(1000); await to('.map .spot:not(.part)', 9, 800); await wait(500); await press(); await wait(2600); await to('.map-plan', 0, 500); await press(); await wait(600); await to('.room-tools button:last-child', 0, 600); await press(); await wait(600);
say('the spa'); await to('.nav [data-to=spa]', 0, 800); await wait(350); await press(); await still(); await wait(900); await to('.dot', at('spa', 'pool'), 800); await wait(900); await press(); await wait(2400); await go(1000, 400, 400); await drag(560, 420, 3000); await wait(400); await to('.room-tools button:last-child', 0, 600); await press(); await wait(600);
say('the lounge'); await to('.nav [data-to=lounge]', 0, 800); await wait(350); await press(); await still(); await wait(900); await to('.dot', at('lounge', 'lounge'), 800); await wait(900); await press(); await wait(2400); await go(1000, 400, 400); await drag(600, 410, 2800); await wait(400); await to('.room-tools button:last-child', 0, 600); await press(); await wait(600);
say('by day to the tower'); await to('.daynight .end', 0, 600); await press(); await wait(1900); await to('.nav button', 0, 700); await press(); await still(); await wait(500); for (const f of ['deck', 'spa', 'rooms', 'lounge', 'ground']) { await to(`.low[data-to=${f}]`, 0, 420); await wait(650); } await go(768, 440, 900); await wait(1600);
say('end'); await cdp.send('Page.stopScreencast'); fs.writeFileSync(out + '/times.json', JSON.stringify(T)); console.log(n, 'frames in', (T.at(-1) - T[0]).toFixed(1), 's;', log.length ? log.join('\n') : 'no errors'); await b.close();
