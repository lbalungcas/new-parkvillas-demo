// Soft, dark pictures of the page to lie behind something: the floor plan carried on beyond its edges, and the page behind
// a 360 window. Painted small, once, and shown large: a live blur (a CSS filter) would be worked out anew for every single
// picture the screen shows above it, which a weak graphics card feels.
import { PLAN_H, PLAN_W } from '../data/floors';
import type { Box, Viewport } from './fit';

const spare = document.createElement('canvas');
// each pass lays the picture over itself, moved a little (so many of its pixels) to the four corners
export function soften(c: HTMLCanvasElement, passes: number[]) {
  const x = c.getContext('2d')!, s = spare.getContext('2d')!, { width: w, height: h } = c;
  if (spare.width < w || spare.height < h) { spare.width = Math.max(spare.width, w); spare.height = Math.max(spare.height, h); }
  x.save(); x.setTransform(1, 0, 0, 1, 0, 0); x.imageSmoothingEnabled = true;
  for (const d of passes) {
    s.globalCompositeOperation = 'copy'; s.drawImage(c, 0, 0);
    // (a hair larger than it was, so that no edge comes in from outside)
    [[-d, -d], [d, -d], [-d, d], [d, d]].forEach(([a, b], i) => { x.globalAlpha = 1 / (i + 1); x.drawImage(spare, 0, 0, w, h, a - d, b - d, w + 2 * d, h + 2 * d); });
  }
  x.restore();
}

// ---------------- what the plan picture does not cover ----------------
// (on tall, square or very wide screens, and where the plan has stepped aside for the list): only the picture's outermost
// strip, streets and gardens, drawn outwards and out of focus; a little away from it nothing but their colours is left, and it
// grows darker. Were more of it mirrored there, the building or its pool could be made out a second time
export const AROUND = { w: 960, h: 540 };       // three by three pictures of the plan
const TW = AROUND.w / 3, TH = AROUND.h / 3, INK = '14, 11, 12', STRIP = 0.045;
let shade: HTMLCanvasElement | null = null;
function darker() {
  if (shade) return shade;
  const c = shade = document.createElement('canvas'), x = c.getContext('2d')!; c.width = AROUND.w; c.height = AROUND.h;
  x.fillStyle = `rgba(${INK}, 0.08)`; x.fillRect(0, 0, c.width, c.height); outwards(x, INK, [[0, 0], [0.1, 0.36], [0.4, 0.7], [1, 0.8]]);
  return c;
}
// a colour that grows stronger from the plan's four sides outwards
function outwards(x: CanvasRenderingContext2D, ink: string, stops: [number, number][]) {
  const { w, h } = AROUND;
  for (const [x0, y0, x1, y1, rx, ry, rw, rh] of [[TW, 0, 0, 0, 0, 0, TW, h], [2 * TW, 0, w, 0, 2 * TW, 0, TW, h], [0, TH, 0, 0, 0, 0, w, TH], [0, 2 * TH, 0, h, 0, 2 * TH, w, TH]]) {
    const g = x.createLinearGradient(x0, y0, x1, y1); for (const [at, a] of stops) g.addColorStop(at, `rgba(${ink}, ${a})`); x.fillStyle = g; x.fillRect(rx, ry, rw, rh);
  }
}
export const renew = () => { shade = null; far.done = false; };      // (what was drawn may be gone: see PlanPainter)
const tile = document.createElement('canvas'); tile.width = TW / 2; tile.height = TH / 2;
// their colours only: the whole of it on a few pixels, half of it their average, let in from the plan's sides outwards
const few = document.createElement('canvas'), one = document.createElement('canvas'), colours = document.createElement('canvas'), mask = document.createElement('canvas'), far = { done: false };
few.width = 18; few.height = 12; one.width = one.height = 1; colours.width = mask.width = AROUND.w; colours.height = mask.height = AROUND.h;
function blend(x: CanvasRenderingContext2D, c: HTMLCanvasElement) {
  const f = few.getContext('2d', { alpha: false })!, o = one.getContext('2d', { alpha: false })!, y = colours.getContext('2d')!;
  if (!far.done) { far.done = true; const m = mask.getContext('2d')!; m.clearRect(0, 0, mask.width, mask.height); outwards(m, '0, 0, 0', [[0, 0], [0.04, 0.12], [0.2, 0.86], [0.32, 1], [1, 1]]); }
  f.imageSmoothingQuality = o.imageSmoothingQuality = 'high'; f.drawImage(c, 0, 0, few.width, few.height); o.drawImage(few, 0, 0, 1, 1);
  y.globalCompositeOperation = 'copy'; y.drawImage(mask, 0, 0); y.globalCompositeOperation = 'source-in'; y.imageSmoothingQuality = 'high'; y.drawImage(few, 0, 0, colours.width, colours.height);
  y.globalCompositeOperation = 'source-atop'; y.globalAlpha = 0.5; y.drawImage(one, 0, 0, colours.width, colours.height); y.globalAlpha = 1; x.drawImage(colours, 0, 0);
}
// from: the pictures it is mixed of, each laid over the ones before it
export function paintAround(c: HTMLCanvasElement, from: [CanvasImageSource, number][]) {
  const x = c.getContext('2d', { alpha: false })!, t = tile.getContext('2d', { alpha: false })!, w = tile.width, h = tile.height, sx = w * STRIP, sy = h * STRIP;
  t.imageSmoothingQuality = 'high'; for (const [p, a] of from) { t.globalAlpha = a; t.drawImage(p, 0, 0, w, h); }
  x.imageSmoothingQuality = 'medium';
  // (a side on the far side of the picture lies the other way round, so that it joins on without a seam)
  for (const [i, u, uw] of [[0, 0, sx], [1, 0, w], [2, w - sx, sx]]) for (const [j, v, vh] of [[0, 0, sy], [1, 0, h], [2, h - sy, sy]]) {
    const a = i === 1 ? 1 : -1, b = j === 1 ? 1 : -1;
    x.setTransform(a, 0, 0, b, a > 0 ? i * TW : (i + 1) * TW, b > 0 ? j * TH : (j + 1) * TH); x.drawImage(tile, u, v, uw, vh, 0, 0, TW, TH);
  }
  x.setTransform(1, 0, 0, 1, 0, 0); soften(c, [6, 3, 1.4, 0.7]); blend(x, c); x.drawImage(darker(), 0, 0);
}

// ---------------- the page behind a 360 window ----------------
const K = 8, EDGE = 4;                          // so many screen pixels to one of the picture's; it reaches a little beyond the screen
export function paintBehind(c: HTMLCanvasElement, v: Viewport, from: { plan: HTMLCanvasElement; around: HTMLCanvasElement | null; box: Box; shift: number }) {
  c.width = Math.ceil(v.w / K) + 2 * EDGE; c.height = Math.ceil(v.h / K) + 2 * EDGE;
  const x = c.getContext('2d', { alpha: false })!, { box: b } = from, w = PLAN_W * b.s, h = PLAN_H * b.s; x.fillStyle = '#14110f'; x.fillRect(0, 0, c.width, c.height); x.imageSmoothingQuality = 'high';
  x.setTransform(1 / K, 0, 0, 1 / K, EDGE, EDGE); x.translate(b.x - from.shift, b.y + (b.turned ? w : 0)); if (b.turned) x.rotate(-Math.PI / 2);
  if (from.around) x.drawImage(from.around, -w, -h, 3 * w, 3 * h);
  x.drawImage(from.plan, 0, 0, w, h);
  x.setTransform(1, 0, 0, 1, 0, 0); soften(c, [0.5, 1, 1.5]); x.fillStyle = 'rgba(12, 9, 9, 0.56)'; x.fillRect(0, 0, c.width, c.height);
}
export const BEHIND = { left: -EDGE * K, top: -EDGE * K, k: K };

// ---------------- a room's small picture, while its 360 is on the way ----------------
export function paintFirst(c: HTMLCanvasElement, i: HTMLImageElement | ImageBitmap) {
  const x = c.getContext('2d', { alpha: false })!, [a, b] = 'naturalWidth' in i ? [i.naturalWidth, i.naturalHeight] : [i.width, i.height], s = Math.max(c.width / a, c.height / b), w = a * s, h = b * s;
  x.imageSmoothingQuality = 'high'; x.drawImage(i, (c.width - w) / 2, (c.height - h) / 2, w, h); soften(c, [0.5, 1, 1.5]);
}
