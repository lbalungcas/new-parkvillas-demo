// node visit-computer.mjs [address] : a visit with the mouse at 1440 x 900: the tower, a villa, a 360, the addresses, quick clicks, every floor from its name beside the tower, the deck and the plan in its 360s
import puppeteer from 'puppeteer-core';
const url = process.argv[2] || 'http://localhost:4173/';
const b = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--hide-scrollbars'] });
const p = await b.newPage(); await p.setViewport({ width: 1440, height: 900 });
const log = []; p.on('console', (e) => { if (e.type() === 'error' || e.type() === 'warn') log.push(e.type() + ': ' + e.text().slice(0, 300)); }); p.on('pageerror', (e) => log.push('PAGE ' + e.message.slice(0, 400)));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const st = () => p.evaluate(() => { const a = document.querySelector('.app'), o = (s) => { const e = document.querySelector(s); return e ? +getComputedStyle(e).opacity : null; }; return [a.className.replace('app sideways', '').trim(), 'hash=' + location.hash, 'plan=' + o('.plan-layer'), 'tower=' + o('.tower-layer'), 'film=' + o('.film-layer') + '/' + document.querySelectorAll('.film').length, 'dots=' + document.querySelectorAll('.dot').length, 'room=' + !!document.querySelector('.room'), 'title=' + document.title].join(' | '); });
const until = async (f, ms = 9000) => { const t = Date.now(); while (Date.now() - t < ms) { if (await p.evaluate(f)) return true; await wait(50); } return false; };
const still = () => until(() => !document.querySelector('.app').classList.contains('moving'));
const say = async (n) => console.log(n.padEnd(34), await st());
await p.goto(url, { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.app') && !document.querySelector('.boot'), { timeout: 40000 }); await wait(300); await say('opened');
await p.click('.zones button'); await wait(100); await still(); await wait(300); await say('villa clicked');
await p.click('.dot:nth-of-type(2)'); await wait(1500); await say('dot 02 clicked');
await p.goBack(); await wait(700); await say('back (closes the room)');
await p.goBack(); await wait(150); await still(); await wait(200); await say('back (to the tower)');
await p.goForward(); await wait(150); await still(); await wait(200); await say('forward (villa again)');
await p.evaluate(() => { location.hash = '#ground/arrival'; }); await wait(300); await still(); await wait(1500); await say('address #ground/arrival');
await p.keyboard.press('Escape'); await wait(500); await say('Escape closes it');
for (const n of ['villa', 'ground', 'deck', 'villa', 'tower']) { await p.click(`.nav [data-to=${n}]`); await wait(60); } await wait(200); await still(); await wait(400); await say('five quick clicks in the bar'); if (await p.evaluate(() => location.hash)) console.log('FAILED: the last click was "Tower"');
await still(); await wait(1500); await say('at the tower');
const DOTS = { deck: 16, spa: 8, rooms: 3, lounge: 6, ground: 9 };
for (const f in DOTS) { await p.click(`.zones [data-to=${f}]`); await wait(150); await still(); await wait(300); await say(f + ' by its name'); if (!(await p.evaluate((f, n) => location.hash === '#' + f && document.querySelectorAll('.dot').length === n, f, DOTS[f]))) console.log('FAILED: ' + f); await p.click('.nav [data-to=tower]'); await wait(150); await still(); await wait(1500); }
{ const [x, y] = await p.evaluate(() => { const r = document.querySelector('.zones span.low').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }); await p.mouse.click(x, y); await wait(500); if (!(await p.evaluate(() => !location.hash && !document.querySelector('.app').classList.contains('moving')))) console.log('FAILED: the mezzanine opened'); await say('the mezzanine stays closed'); await p.mouse.move(1300, 300); await wait(400); }
await p.evaluate(() => { document.activeElement?.blur?.(); }); for (let i = 0; i < 6; i++) { await p.keyboard.press('ArrowDown'); await wait(40); } await say('6x arrow down'); console.log('   card:', await p.evaluate(() => document.querySelector('.floor-card')?.innerText.replace(/\n/g, ' / ')));
await p.keyboard.press('Enter'); await wait(200); await p.setViewport({ width: 1180, height: 820 }); await still(); await wait(500); await say('Enter, resized on the way');
await p.setViewport({ width: 700, height: 1000 }); await wait(700); await say('made narrow'); await p.setViewport({ width: 1440, height: 900 }); await wait(500); await say('wide again');
await p.click('.nav [data-to=deck]'); await wait(100); await still(); await wait(500); await say('deck'); await p.click('.dot:nth-of-type(3)'); await wait(1500); await p.click('.map-plan'); await wait(600); await p.click('.map .spot:not(.part)'); await wait(1800); await say('another place, from the large plan'); await p.click('.room-tools button:last-child'); await wait(500); await say('closed with X');
console.log(log.length ? [...new Set(log)].join('\n') : 'no errors'); await b.close();
