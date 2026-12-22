// node studio/tools/fresh.mjs : is the built site (dist) newer than everything it is made of? Exit code 1 if it is not
// ("Open Park Villas.cmd" builds it anew then)
import fs from 'node:fs';
import path from 'node:path';

const at = (p) => path.join(import.meta.dirname, '../..', p), built = at('dist/index.html');
const newest = (p) => { const s = fs.statSync(p); return s.isDirectory() ? Math.max(...fs.readdirSync(p).map((n) => newest(path.join(p, n)))) : s.mtimeMs; };
const from = ['src', 'public', 'index.html', 'vite.config.ts', 'package.json'];
process.exit(fs.existsSync(built) && from.every((p) => newest(at(p)) <= fs.statSync(built).mtimeMs) ? 0 : 1);
