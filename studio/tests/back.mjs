// node back.mjs [address] : what a visitor finds on coming back. The browser drops all that lies on the graphics card (phones do
// that while a page is out of sight); another tab is opened in the middle of a drag, of a film and of a 360. PHONE=yes: as a phone
import puppeteer from 'puppeteer-core';
const url = (process.argv[2] ?? 'http://localhost:4173/').replace(/\?.*/, ''), phone = process.env.PHONE === 'yes', wait = (ms) => new Promise((r) => setTimeout(r, ms));
const b = await puppeteer.launch({ executablePath: process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const p = await b.newPage(), q = await b.newPage(), log = []; await p.bringToFront(); let bad = 0;
p.on('pageerror', (e) => log.push('PAGE ' + e.message.slice(0, 200))); p.on('console', (m) => { if (m.type() === 'error') log.push(m.text().slice(0, 200)); });
await p.setViewport(phone ? { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true } : { width: 1280, height: 720 });
const say = (n, ok, more = '') => { if (!ok) bad++; console.log((ok ? 'good  ' : 'FAILED') + ' ' + n + (more ? ': ' + more : '')); }, shot = () => p.screenshot({ encoding: 'base64' });
// how far two pictures of the page are apart, of 255, and how bright the second one is
const compare = (a, c) => q.evaluate(async (a, c) => {
  const px = async (s) => { const i = await createImageBitmap(await (await fetch('data:image/png;base64,' + s)).blob()), k = new OffscreenCanvas(i.width, i.height), x = k.getContext('2d'); x.drawImage(i, 0, 0); return x.getImageData(0, 0, i.width, i.height).data; };
  const A = await px(a), C = await px(c); let d = 0, l = 0; for (let i = 0; i < A.length; i += 4) { d += Math.abs(A[i] - C[i]) + Math.abs(A[i + 1] - C[i + 1]) + Math.abs(A[i + 2] - C[i + 2]); l += C[i] + C[i + 1] + C[i + 2]; } return [d / A.length * 4 / 3, l / A.length * 4 / 3];
}, a, c);
const mid = (s, i = 0) => p.evaluate((s, i) => { const r = [...document.querySelectorAll(s)].at(i).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, s, i), state = () => p.evaluate(() => ({ app: document.querySelector('.app').className, dots: document.querySelectorAll('.dots .dot').length, room: !!document.querySelector('.room-box .view.in'), hidden: document.hidden }));
const away = async (ms) => { await q.bringToFront(); await wait(ms); const h = (await state()).hidden; await p.bringToFront(); return h; }, off = () => p.mouse.move(phone ? 195 : 640, phone ? 60 : 700);

await p.goto(url + (phone ? '?device=small' : '?device=large') + '#villa-38', { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => !document.querySelector('.boot') && document.querySelector('.app.at-plan:not(.moving) .dot')); await wait(3000); const night = await shot();
const c = await b.target().createCDPSession(); await c.send('Browser.crashGpuProcess'); await wait(2500); let [d, l] = await compare(night, await shot()); say('the graphics card has forgotten everything', d < 1.5, `${d.toFixed(2)} of 255 apart`);
await p.mouse.click(...await mid('.daynight .end', 0)); await off(); await wait(2600); const day = await shot(); [d, l] = await compare(night, day); say('then the slider, to midday', l > 95 && d > 40, `brightness ${l.toFixed(0)}`);
const h = await away(900); await wait(1300); [d] = await compare(day, await shot()); say('another tab and back', d < 1.5, `${d.toFixed(2)} apart` + (h ? '' : ' (this browser does not tell the page that it is out of sight)'));
const [x, y] = await mid('.daynight .thumb'), [t] = await mid('.daynight .track'); await p.mouse.move(x, y); await p.mouse.down(); for (let i = 1; i <= 12; i++) { await p.mouse.move(x + (t - x) * i / 12, y); await wait(16); } await away(600); await p.mouse.move(t + 10, y); await p.mouse.up(); await off(); await wait(1500); [d, l] = await compare(day, await shot()); say('in the middle of a drag', d > 3 && l > 60, `brightness ${l.toFixed(0)}`);
await p.evaluate(() => { location.hash = '#deck'; }); await wait(350); await away(900); await wait(3800); let s = await state(); say('in the middle of a film', /at-plan/.test(s.app) && !/moving/.test(s.app) && s.dots === 16, s.app);
await p.evaluate(() => document.querySelector('.dots .dot').click()); await wait(2500); await c.send('Browser.crashGpuProcess'); await away(900); await wait(3000); s = await state(); [d, l] = await compare(day, await shot()); say('in a 360, which was lost as well', s.room && l > 35, `brightness ${l.toFixed(0)}`);
await b.close(); console.log([...new Set(log)].join('\n') || 'no errors'); process.exit(bad || log.length ? 1 : 0);
