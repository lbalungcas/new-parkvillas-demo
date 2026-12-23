// Park Villas, the interactive 3D floor plans (see README.md).
// The plans, films and tower pictures are in public/media and go out with the site. PV_MEDIA in the environment says
// they are served from another address instead (it ends in a slash); they are then left out of dist.
// The 360s of the ground floor, the deck and the villas are the showcase's own pictures, served from where they already are (GitHub
// Pages, repo lbalungcas/parkvillas); PV_PANOS points elsewhere. Those of the levels 1 to 3 and the juice bar are in public/media/pano.
import { createHash, type Hash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const PANOS = process.env.PV_PANOS ?? 'https://lbalungcas.github.io/parkvillas/showcase/pano/';
const MEDIA = process.env.PV_MEDIA ?? './media/';
// What is in each folder of public/media, as a short number: it is added to the addresses of its files (?v=...). So a browser may keep
// them for good (netlify.toml) and still fetches a floor, a film or the tower anew at once when it was changed
const DIR = new URL('./public/media/', import.meta.url);
const inside = (d: string): string[] => readdirSync(new URL(d, DIR), { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? inside(`${d}${e.name}/`) : [d + e.name]));
function versions() {
  const all: Record<string, Hash> = {}; if (!existsSync(DIR)) return {};
  for (const n of inside('').sort()) (all[n.slice(0, n.lastIndexOf('/') + 1)] ??= createHash('sha1')).update(n).update(readFileSync(new URL(n, DIR)));
  return Object.fromEntries(Object.entries(all).map(([k, h]) => [k, h.digest('hex').slice(0, 8)]));
}
const V: Record<string, string> = versions(), address = (n: string) => { const v = V[n.slice(0, n.lastIndexOf('/') + 1)]; return MEDIA + n + (v ? '?v=' + v : ''); };
// The site's own address, needed for the picture that appears when its link is sent to somebody (Netlify gives it by itself)
const SITE = (process.env.PV_SITE ?? process.env.URL ?? '').replace(/\/$/, '');
const share = () => (/^https:/.test(SITE) ? `<meta property="og:url" content="${SITE}/" /><meta property="og:image" content="${new URL(address('share.jpg'), SITE + '/')}" /><meta name="twitter:card" content="summary_large_image" />` : '');

// base './' so the built site works from any folder
export default defineConfig({
  base: './',
  plugins: [react(), { name: 'media', transformIndexHtml: (html) => html.replace(/\.\/media\/([\w./-]+)/g, (_, n: string) => address(n)).replace('<!-- share -->', share()) }],
  publicDir: process.env.PV_MEDIA ? false : 'public',
  define: { __PANO_BASE__: JSON.stringify(PANOS), __MEDIA_BASE__: JSON.stringify(MEDIA), __MEDIA_V__: JSON.stringify(V) },
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('preload-helper') || /node_modules[\\/](react|react-dom|scheduler|zustand)[\\/]/.test(id)) return 'react';
        }
      }
    }
  }
});
