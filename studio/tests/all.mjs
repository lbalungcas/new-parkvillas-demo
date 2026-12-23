// node studio/tests/all.mjs [address] : visits the site the ways people do and says what went wrong.
// Start it first (npm run preview, http://localhost:4173/). Needs Chrome, and once: npm install --no-save puppeteer-core
import { spawn } from 'node:child_process'; import { createRequire } from 'node:module'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const url = process.argv[2] ?? 'http://localhost:4173/', here = path.dirname(fileURLToPath(import.meta.url)), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'pv-')).replaceAll('\\', '/');
let safari = false; try { safari = fs.existsSync(process.env.WEBKIT ?? createRequire(import.meta.url)(process.env.PLAYWRIGHT ?? 'playwright-core').webkit.executablePath()); } catch { /* not there: see visit-safari.mjs */ }
let bad = 0;
const run = (name, args, env = {}) => new Promise((res) => {
  const p = spawn(process.execPath, [path.join(here, name + '.mjs'), ...args], { env: { ...process.env, OUT: tmp, ...env } }), t0 = Date.now(); let o = '';
  p.stdout.on('data', (d) => (o += d)); p.stderr.on('data', (d) => (o += d));
  p.on('close', (c) => { const ok = c === 0 && /no errors|console clean/.test(o) && !/PAGE |FAILED|^STEP/m.test(o); if (!ok) bad++; console.log((ok ? 'good' : 'BAD ').padEnd(5), `${name} ${args.filter((a) => a !== url && !a.startsWith(tmp)).join(' ')} ${env.SIZE ?? (env.CALM ? 'less motion' : env.PHONE ? 'phone' + (/x/.test(env.PHONE) ? ' ' + env.PHONE : '') : '')}`.padEnd(34), Math.round((Date.now() - t0) / 1000) + ' s', ok ? '' : '\n' + o.split('\n').slice(-12).join('\n')); res(); });
});
// (three at a time, so that they do not slow each other down)
for (const group of [
  [['visit-computer', [url]], ['visit-phone', [url]], ['keyboard', [url]]],
  [['tablet', [url]], ...(safari ? [['visit-safari', [url]], ['visit-safari', ['phone', url]]] : [])],
  [['opening', [url]]],
  [['way-back', [url, 'back']], ['way-back', [url, 'clicks']], ['way-back', [url, 'back'], { PHONE: 'yes' }], ['way-back', [url, 'clicks'], { PHONE: 'yes' }]],
  [['every-move', [url, 'evening']], ['every-move', [url, 'day']], ['every-move', [url, 'evening'], { PHONE: 'yes' }]],
  [['way-back', [url, 'back'], { CALM: 'yes' }], ['way-back', [url, 'clicks'], { CALM: 'yes' }], ['every-move', [url, 'day'], { PHONE: 'yes' }]],
  ...[{}, { SIZE: '1280x580' }, { SIZE: '820x1180' }, { PHONE: 'yes' }, { PHONE: '844x390' }, { PHONE: '667x375' }].map((e) => ['villa,ground', 'deck,rooms', 'lounge,spa'].map((f) => ['plan-map', [url, f], e])),
  ...['computer', 'phone', 'sideways'].map((k) => [['cut-off', [url, k]]]),
  [['back', [url]], ['back', [url], { PHONE: 'yes' }], ['room-names', [url]]],
  [['any-order', [url, '1']], ['any-order', [url, '2']], ['any-order', [url, '3'], { PHONE: 'yes' }]],
  [['many-rooms', ['computer', url]], ['many-rooms', ['phone', url]], ...(safari ? [['visit-safari', ['phone', url], { SIZE: '844x390' }]] : [])],
  [['every-360', [tmp + '/villa', 'villa', '0', '21', url]], ['every-360', [tmp + '/deck', 'deck', '0', '16', url]], ['every-360', [tmp + '/ground', 'ground', '0', '9', url]]],
  [['every-360', [tmp + '/lounge', 'lounge', '0', '6', url]], ['every-360', [tmp + '/rooms', 'rooms', '0', '3', url]], ['every-360', [tmp + '/spa', 'spa', '0', '8', url]]],
]) await Promise.all(group.map((a) => run(...a)));
fs.rmSync(tmp, { recursive: true, force: true }); if (!safari) console.log("(Safari's engine is not installed here, so it was not tested: see visit-safari.mjs)");
console.log(bad ? `${bad} went wrong` : 'everything works'); process.exit(bad ? 1 : 0);
