// node still-pictures.mjs <out folder> [address] : thirteen still states, the same every time, to compare two builds with
// compare-pictures.py (no clouds, no films: ?calm)
import puppeteer from 'puppeteer-core'; import fs from 'node:fs'; const [,, out, url = 'http://localhost:4173/'] = process.argv; fs.mkdirSync(out, { recursive: true });
const launch = () => puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--hide-scrollbars'] }), wait = (ms) => new Promise((r) => setTimeout(r, ms));
const page = async (w, h, m, hash, block) => { const b = await launch(), p = (await b.pages())[0] ?? await b.newPage(); await p.setViewport({ width: w, height: h, deviceScaleFactor: m ? 2 : 1, isMobile: m, hasTouch: m }); if (block) { await p.setRequestInterception(true); p.on('request', (r) => (/showcase\/pano/.test(r.url()) ? undefined : r.continue())); } await p.goto(url + (m ? '?calm' : '?calm&device=large') + hash, { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.app:not(.moving)') && !document.querySelector('.boot'), { timeout: 40000 }); await wait(2400); return p; };
const go = async (n, w, h, m, hash, f, block) => { const p = await page(w, h, m, hash, block); if (f) await f(p); await wait(1300); await p.screenshot({ path: `${out}/${n}.png` }); await p.browser().close(); };
const mid = (p, s, i = 0) => p.evaluate((s, i) => { const r = document.querySelectorAll(s)[i].getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, s, i), click = (s, i) => async (p) => { const [x, y] = await mid(p, s, i); await p.mouse.click(x, y); };
const slide = (k) => async (p) => { await p.focus('.thumb'); for (let i = 0; i < k; i++) { await p.keyboard.press('PageDown'); await wait(330); } };
await Promise.all([
  go('tower-hover', 1920, 1080, false, '', (p) => p.mouse.move(975, 420, { steps: 4 })), go('tower-deck', 1920, 1080, false, '', (p) => p.mouse.move(975, 905, { steps: 4 })),
  go('villa', 1920, 1080, false, '#villa-38'), go('villa-day', 1920, 1080, false, '#villa-38', slide(6)),
]);
await Promise.all([ go('villa-list', 1920, 1080, false, '#villa-38', click('.picker-head')), go('deck-square', 1280, 1024, false, '#deck'), go('ground-wide', 2560, 1080, false, '#ground', slide(6)), go('villa-phone', 390, 844, true, '#villa-38') ]);
await Promise.all([ go('deck-phone-day', 390, 844, true, '#deck', slide(6)), go('ground-sideways', 844, 390, true, '#ground'), go('room-plan', 1920, 1080, false, '#deck/cabana', click('.map-plan'), true), go('room', 1920, 1080, false, '#villa-38/living', null, true) ]);
await go('room-phone', 390, 844, true, '#villa-38/living', null, true); console.log(fs.readdirSync(out).length, 'pictures');
