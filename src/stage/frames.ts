// The plan pictures of a day: 24 steps from early afternoon to after dark, each in a small copy (used while the
// slider moves) and a large one (put up when it rests). Fetched once and kept as files; only a few are unpacked at a time.
import { HOURS, MEDIA } from '../config';
import type { FloorId } from '../data/floors';
import { SMALL_DEVICE } from '../pano/device';
import { grab, net } from '../pano/net';
import { drawnByHand } from '../pano/pano';
import { unpack } from '../pano/unpack';
import { app } from '../store';
import { paintAround, renew } from './soft';

export type Size = 's' | 'l';
export const stepOf = (hour: number) => Math.max(0, Math.min(HOURS.steps - 1, (hour - HOURS.from) / (HOURS.to - HOURS.from) * (HOURS.steps - 1)));
export const hourOf = (step: number) => HOURS.from + (HOURS.to - HOURS.from) * step / (HOURS.steps - 1);
const url = (f: FloorId, k: number, z: Size) => `${MEDIA}plan/${f}/${z}-${String(k).padStart(2, '0')}.webp`;

const files = new Map<string, Promise<Blob>>();
const pictures = new Map<string, Promise<ImageBitmap>>();   // most recently used last
const KEEP = SMALL_DEVICE ? { s: 9, l: 2 } : { s: HOURS.steps + 2, l: 4 };

function file(u: string, low = false) {
  let p = files.get(u);
  if (!p) {
    p = grab(u, 'image', low);
    files.set(u, p); p.catch(() => files.delete(u));
  }
  return p;
}
export function picture(f: FloorId, k: number, z: Size): Promise<ImageBitmap> {
  const u = url(f, k, z);
  let p = pictures.get(u);
  if (p) { pictures.delete(u); pictures.set(u, p); return p; }
  p = file(u).then((b) => unpack(b, { ready: true }));
  pictures.set(u, p); p.catch(() => pictures.delete(u));
  const same = [...pictures.keys()].filter((o) => o.includes(`/${z}-`));
  for (const o of same.slice(0, Math.max(0, same.length - KEEP[z]))) { pictures.get(o)!.then((i) => i.close(), () => {}); pictures.delete(o); }
  return p;
}
const forget = () => { for (const p of pictures.values()) p.then((i) => setTimeout(() => i.close(), 500), () => {}); pictures.clear(); renew(); };
// unpacked ahead, one at a time while the floor is open, so the light follows the slider at once: all of its day on a
// computer; a phone, with less memory, has the hours next to the one shown
let warming = 0;
async function warm(f: FloorId, order: number[]) {
  const my = ++warming;
  for (const k of order.slice(0, SMALL_DEVICE ? 5 : undefined)) {
    do { await new Promise((r) => setTimeout(r, 30)); if (my !== warming || app().scene !== 'plan' || app().floor !== f) return; } while (app().moving || app().room);
    await picture(f, k, 's').catch(() => {});
  }
}
// fetched ahead: the picture a floor opens with, then (day) the rest of its day a few at a time; low: for a floor that may be opened later
export async function ahead(f: FloorId, hour: number, day = false, low = false) {
  const k = Math.round(stepOf(hour));
  await Promise.allSettled([file(url(f, k, 's'), low), file(url(f, k, SMALL_DEVICE && net() !== 'fast' ? 's' : 'l'), low)]);
  if (!day) return;
  const order = Array.from({ length: HOURS.steps }, (_, i) => i).sort((a, b) => Math.abs(a - k) - Math.abs(b - k));
  for (let i = 0; i < order.length; i += 3) await Promise.allSettled(order.slice(i, i + 3).map((n) => file(url(f, n, 's'))));
  await warm(f, order);
}

// draws the floor at an hour on a canvas: two neighbouring steps mixed while the slider moves, the large picture
// faded in once it rests
export class PlanPainter {
  private want: { f: FloorId; hour: number } | null = null;
  private shown: { f: FloorId; hour: number } | null = null;
  private busy = false;
  private rest = 0;
  private gone = false;
  private beyond: HTMLCanvasElement | null = null;
  private carried = '';
  constructor(readonly canvas: HTMLCanvasElement) { this.watch(canvas); document.addEventListener('visibilitychange', this.again); }
  dispose() { this.gone = true; clearTimeout(this.rest); document.removeEventListener('visibilitychange', this.again); }
  // A browser may throw away everything that lies on the graphics card, on a phone mostly while the page is out of sight. So the
  // pictures are let go when that begins, and the floor is drawn anew when it is over
  private watch(c: HTMLCanvasElement) { c.addEventListener('contextlost', forget); c.addEventListener('contextrestored', this.again); }
  private again = () => {
    if (document.hidden) { forget(); return; }
    const w = this.want; if (!w || this.gone) return;
    this.shown = null; this.carried = ''; this.draw(w.f, w.hour, true).then(() => { if (this.want === w) ahead(w.f, w.hour, true); });
  };
  get floor() { return this.shown?.f ?? null; }
  // the canvas for what lies beyond the picture's edges, while some of that is in sight
  set around(c: HTMLCanvasElement | null) { this.beyond = c; this.carried = ''; if (c) this.watch(c); if (this.shown) this.carry(this.shown, [[this.canvas, 1]]); }
  get around() { return this.beyond; }
  private carry(w: { f: FloorId; hour: number }, from: [CanvasImageSource, number][]) {
    const k = w.f + w.hour.toFixed(2); if (this.beyond && k !== this.carried) { this.carried = k; paintAround(this.beyond, from); }
  }

  private put(img: ImageBitmap, alpha = 1) {
    const c = this.canvas, x = c.getContext('2d', { alpha: false })!;
    x.imageSmoothingQuality = img.width < c.width ? 'medium' : 'high'; x.globalAlpha = alpha; x.drawImage(img, 0, 0, c.width, c.height); x.globalAlpha = 1;
  }
  // the canvas holds as many pixels as the screen shows of it, up to the large picture's own
  size(cssWidth: number) {
    const w = Math.min(drawnByHand() ? 1280 : SMALL_DEVICE ? 1920 : 2880, Math.max(960, Math.round(cssWidth * Math.min(window.devicePixelRatio || 1, 2)))), h = Math.round(w * 9 / 16), c = this.canvas;
    if (Math.abs(c.width - w) < 8) return;
    c.width = w; c.height = h; this.shown = null;
    if (this.want) this.draw(this.want.f, this.want.hour);
  }
  // resolves once the floor is on the canvas (sharp: once its large picture is)
  async draw(f: FloorId, hour: number, sharp = false): Promise<void> {
    this.want = { f, hour }; clearTimeout(this.rest);
    if (sharp) { await this.sharpen(0).catch(() => this.run()); return; }
    this.rest = window.setTimeout(() => { this.sharpen(240).catch(() => {}); }, 200);
    if (!this.busy) await this.run();
  }
  private async run() {
    this.busy = true;
    try {
      while (this.want && !this.gone && (this.shown?.f !== this.want.f || this.shown.hour !== this.want.hour)) {
        const w = this.want, k = stepOf(w.hour), a = Math.floor(k + 1e-4), t = k - a;
        const [A, B] = await Promise.all([picture(w.f, a, 's'), t > 0.01 ? picture(w.f, a + 1, 's') : null]);
        if (this.want.f !== w.f || this.gone) continue;
        this.put(A); if (B) this.put(B, t);
        this.carry(w, B ? [[A, 1], [B, t]] : [[A, 1]]);
        const way = this.shown?.f === w.f ? Math.sign(w.hour - this.shown.hour) : 0; this.shown = w;
        // the next hours on the way the knob goes
        if (way) for (const n of [1, 2]) { const q = (way > 0 ? a + 1 : a) + n * way; if (q >= 0 && q < HOURS.steps) picture(w.f, q, 's').catch(() => {}); }
        await new Promise((r) => requestAnimationFrame(r));
      }
    } catch { /* keeps the picture it has */ } finally { this.busy = false; }
  }
  private async sharpen(ms: number) {
    const w = this.want; if (!w) return;
    const L = await picture(w.f, Math.round(stepOf(w.hour)), SMALL_DEVICE && this.canvas.width < 1500 ? 's' : 'l');
    if (this.want !== w || this.gone) return;
    if (ms) {
      const t0 = performance.now();
      while (performance.now() - t0 < ms) {
        this.put(L, 0.22);
        await new Promise((r) => requestAnimationFrame(r));
        if (this.want !== w || this.gone) return;
      }
    }
    this.put(L); this.carry(w, [[L, 1]]); this.shown = w;
  }
}
