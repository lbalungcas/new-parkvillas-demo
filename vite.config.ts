// Park Villas, the interactive 3D floor plans (see README.md).
// The plans, films and tower pictures are in public/media and go out with the site. PV_MEDIA in the environment says
// they are served from another address instead (it ends in a slash); they are then left out of dist.
// The 360s are the showcase's own pictures, served from where they already are (GitHub Pages, repo
// lbalungcas/parkvillas); PV_PANOS points elsewhere.
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const PANOS = process.env.PV_PANOS ?? 'https://lbalungcas.github.io/parkvillas/showcase/pano/';
const MEDIA = process.env.PV_MEDIA ?? './media/';
// The site's own address, needed for the picture that appears when its link is sent to somebody (Netlify gives it by itself)
const SITE = (process.env.PV_SITE ?? process.env.URL ?? '').replace(/\/$/, '');
const share = () => (/^https:/.test(SITE) ? `<meta property="og:url" content="${SITE}/" /><meta property="og:image" content="${new URL(MEDIA + 'share.jpg', SITE + '/')}" /><meta name="twitter:card" content="summary_large_image" />` : '');

// base './' so the built site works from any folder
export default defineConfig({
  base: './',
  plugins: [react(), { name: 'media', transformIndexHtml: (html) => html.replaceAll('./media/', MEDIA).replace('<!-- share -->', share()) }],
  publicDir: process.env.PV_MEDIA ? false : 'public',
  define: { __PANO_BASE__: JSON.stringify(PANOS), __MEDIA_BASE__: JSON.stringify(MEDIA) },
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
