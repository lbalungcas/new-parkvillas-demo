// node keyboard.mjs [address] : opening, walking and closing a 360 with the keys only, and where the focus goes
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const p = await b.newPage(); await p.setViewport({ width: 1440, height: 900 }); const log = []; p.on('console', (e) => { if (e.type() === 'error' || e.type() === 'warn') log.push(e.text().slice(0, 200)); }); p.on('pageerror', (e) => log.push('PAGE ' + e.message));
const wait = (ms) => new Promise((r) => setTimeout(r, ms)), at = async (n) => console.log(n.padEnd(38), await p.evaluate(() => { const a = document.activeElement; return `${a.className || a.tagName} "${(a.getAttribute('aria-label') || a.textContent || '').slice(0, 50)}" visible=${a.matches(':focus-visible')} card=${!!document.querySelector('.dot-card')} room=${!!document.querySelector('.room')} booking=${!!document.querySelector('.booking')} title=${document.title}`; }));
await p.goto((process.argv[2] ?? 'http://localhost:4173/') + '?device=large#villa-38', { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.app.at-plan:not(.moving) .dot') && !document.querySelector('.boot'), { timeout: 40000 }); await wait(700);
for (let i = 0; i < 30; i++) { await p.keyboard.press('Tab'); if (await p.evaluate(() => document.activeElement.classList.contains('dot'))) break; } await at('tabbed to a dot');
await p.keyboard.press('Enter'); await wait(1500); await at('Enter: the 360'); 
await p.keyboard.press('Tab'); await at('Tab inside'); await p.evaluate(() => document.querySelector('.room footer .cream').focus()); await p.keyboard.press('Enter'); await wait(400); await at('booking from the 360');
for (let i = 0; i < 4; i++) { await p.keyboard.press('Tab'); await at('  Tab ' + (i + 1)); }
await p.keyboard.press('Escape'); await wait(300); await at('Escape: booking closed'); await p.keyboard.press('Escape'); await wait(700); await at('Escape: 360 closed');
await p.mouse.click(1440 / 2, 870); await p.mouse.click(400, 200); await wait(200); const d = await p.$('.dot:nth-of-type(3)'); await d.click(); await wait(1500); await p.mouse.click(1380, 130); await wait(700); await at("mouse: opened and closed");
await p.evaluate(() => { location.hash = '#arrival'; }); await wait(4000); await at('arrival');
console.log(log.length ? [...new Set(log)].join('\n') : 'no errors'); await b.close();
