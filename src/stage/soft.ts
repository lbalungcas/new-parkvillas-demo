// Soft, dark pictures of the page to lie behind something: the floor plan carried on beyond its edges, and the page behind
// a 360 window. Painted small, once, and shown large: a live blur (a CSS filter) would be worked out anew for every single
// picture the screen shows above it, which a weak graphics card feels.
import { PLAN_H, PLAN_W, TOWER } from '../data/floors';
import type { Box, Cam, Viewport } from './fit';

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
// (on tall, square or very wide screens, and where the plan has stepped aside for the list): the picture itself carried on,
// mirrored at its edges and out of focus; darker away from it, before the building could be made out twice
export const AROUND = { w: 960, h: 540 };       // three by three pictures of the plan
const TW = AROUND.w / 3, TH = AROUND.h / 3, INK = '14, 11, 12';
let shade: HTMLCanvasElement | null = null;
function darker() {
  if (shade) return shade;
  const c = shade = document.createElement('canvas'), x = c.getContext('2d')!; c.width = AROUND.w; c.height = AROUND.h;
  x.fillStyle = `rgba(${INK}, 0.08)`; x.fillRect(0, 0, c.width, c.height);
  for (const [x0, y0, x1, y1, rx, ry, rw, rh] of [[TW, 0, 0, 0, 0, 0, TW, c.height], [2 * TW, 0, c.width, 0, 2 * TW, 0, TW, c.height], [0, TH, 0, 0, 0, 0, c.width, TH], [0, 2 * TH, 0, c.height, 0, 2 * TH, c.width, TH]]) {
    const g = x.createLinearGradient(x0, y0, x1, y1); g.addColorStop(0, `rgba(${INK}, 0)`); g.addColorStop(0.06, `rgba(${INK}, 0.46)`); g.addColorStop(0.24, `rgba(${INK}, 0.8)`); g.addColorStop(1, `rgba(${INK}, 0.8)`);
    x.fillStyle = g; x.fillRect(rx, ry, rw, rh);
  }
  return c;
}
export const renew = () => { shade = null; };      // (what was drawn may be gone: see PlanPainter)
const tile = document.createElement('canvas'); tile.width = TW / 2; tile.height = TH / 2;
// from: the pictures it is mixed of, each laid over the ones before it
export function paintAround(c: HTMLCanvasElement, from: [CanvasImageSource, number][]) {
  const x = c.getContext('2d', { alpha: false })!, t = tile.getContext('2d', { alpha: false })!;
  t.imageSmoothingQuality = 'high'; for (const [p, a] of from) { t.globalAlpha = a; t.drawImage(p, 0, 0, tile.width, tile.height); }
  x.imageSmoothingQuality = 'medium';
  for (let j = 0; j < 3; j++) for (let i = 0; i < 3; i++) {
    const a = i === 1 ? 1 : -1, b = j === 1 ? 1 : -1;
    x.setTransform(a, 0, 0, b, a > 0 ? i * TW : (i + 1) * TW, b > 0 ? j * TH : (j + 1) * TH); x.drawImage(tile, 0, 0, TW, TH);
  }
  x.setTransform(1, 0, 0, 1, 0, 0); soften(c, [0.7]); x.drawImage(darker(), 0, 0);
}

// ---------------- the page behind a 360 window ----------------
const K = 8, EDGE = 4;                          // so many screen pixels to one of the picture's; it reaches a little beyond the screen
export function paintBehind(c: HTMLCanvasElement, v: Viewport, from: { plan: HTMLCanvasElement; around: HTMLCanvasElement | null; box: Box; shift: number } | { day: HTMLImageElement | null; dusk: HTMLImageElement | null; evening: number; cam: Cam }) {
  c.width = Math.ceil(v.w / K) + 2 * EDGE; c.height = Math.ceil(v.h / K) + 2 * EDGE;
  const x = c.getContext('2d', { alpha: false })!; x.fillStyle = '#14110f'; x.fillRect(0, 0, c.width, c.height); x.imageSmoothingQuality = 'high'; x.setTransform(1 / K, 0, 0, 1 / K, EDGE, EDGE);
  if ('plan' in from) {
    const { box: b } = from, w = PLAN_W * b.s, h = PLAN_H * b.s; x.translate(b.x - from.shift, b.y + (b.turned ? w : 0)); if (b.turned) x.rotate(-Math.PI / 2);
    if (from.around) x.drawImage(from.around, -w, -h, 3 * w, 3 * h);
    x.drawImage(from.plan, 0, 0, w, h);
  } else {
    const { cam } = from; x.translate(v.w / 2 - cam.x * cam.s, v.h / 2 - cam.y * cam.s); x.scale(cam.s, cam.s);
    for (const [im, a] of [[from.day, 1], [from.dusk, from.day?.naturalWidth ? from.evening : 1]] as const) if (im?.naturalWidth && a > 0) { x.globalAlpha = a; x.drawImage(im, 0, 0, TOWER.w, TOWER.h); }
    x.globalAlpha = 1;
  }
  x.setTransform(1, 0, 0, 1, 0, 0); soften(c, [0.5, 1, 1.5]); x.fillStyle = 'rgba(12, 9, 9, 0.56)'; x.fillRect(0, 0, c.width, c.height);
}
export const BEHIND = { left: -EDGE * K, top: -EDGE * K, k: K };

// ---------------- a room's small picture, while its 360 is on the way ----------------
export function paintFirst(c: HTMLCanvasElement, i: HTMLImageElement | ImageBitmap) {
  const x = c.getContext('2d', { alpha: false })!, [a, b] = 'naturalWidth' in i ? [i.naturalWidth, i.naturalHeight] : [i.width, i.height], s = Math.max(c.width / a, c.height / b), w = a * s, h = b * s;
  x.imageSmoothingQuality = 'high'; x.drawImage(i, (c.width - w) / 2, (c.height - h) / 2, w, h); soften(c, [0.5, 1, 1.5]);
}
