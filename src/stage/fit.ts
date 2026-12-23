// Where the pictures lie on the screen.
import { useEffect, useState } from 'react';
import { Floor, PLAN_H, PLAN_W, TOWER } from '../data/floors';

export interface Viewport { w: number; h: number; phone: boolean; upright: boolean }
// a phone (or a window as small as one) has a layout of its own, not the computer's made smaller
const phoneSize = (w: number, h: number) => w <= 760 || h <= 500;
const read = (): Viewport => { const w = window.innerWidth, h = window.innerHeight; return { w, h, phone: phoneSize(w, h), upright: h > w }; };
export function useViewport(): Viewport {
  const [v, set] = useState(read);
  useEffect(() => {
    const f = () => set(read());
    window.addEventListener('resize', f);
    window.addEventListener('orientationchange', f);
    return () => { window.removeEventListener('resize', f); window.removeEventListener('orientationchange', f); };
  }, []);
  return v;
}
export const viewport = read;

// A picture on the screen: `s` screen pixels to one of its own, its corner at x, y. turned: the plan stands a
// quarter turned, its right side up, so it fills an upright screen (w, h are then those of the turned picture)
const SIDE = 250;
export interface Box { s: number; x: number; y: number; w: number; h: number; turned: boolean }

// what a notch or a rounded corner takes away at the sides (see base.css)
const safe = (side: 'l' | 'r' | 'b') => parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--safe-' + side)) || 0;
function insets(v: Viewport) {
  if (v.phone && v.upright) return { t: 108, b: 142, l: 10, r: 10 };
  // held sideways: the floor on the left, what belongs to it in a column on the right
  if (v.phone) return { t: 54, b: 12, l: Math.max(14, safe('l')), r: SIDE + 12 + Math.max(14, safe('r')) };
  return { t: v.upright ? 148 : 76, b: 104, l: 20, r: 20 };
}
export function planBox(f: Floor, v: Viewport): Box {
  const [x0, y0, x1, y1] = f.safe, p = insets(v), aw = v.w - p.l - p.r, ah = v.h - p.t - p.b;
  const straight = Math.min(aw / (x1 - x0), ah / (y1 - y0)), turnedFit = Math.min(aw / (y1 - y0), ah / (x1 - x0));
  const turned = turnedFit > straight * 1.05;
  const w = turned ? PLAN_H : PLAN_W, h = turned ? PLAN_W : PLAN_H, fit = turned ? turnedFit : straight;
  const [a0, b0, a1, b1] = turned ? [y0, PLAN_W - x1, y1, PLAN_W - x0] : [x0, y0, x1, y1];
  // as large as shows the whole floor, but not much larger than it takes to cover the screen
  // (where it falls just short of covering it, it does: a hedge or a garden wall may go behind the bars)
  const cover = Math.max(v.w / w, v.h / h), s = !v.phone && fit > cover * 0.96 && fit < cover ? cover : Math.min(fit, cover * 1.12);
  let x = p.l + aw / 2 - s * (a0 + a1) / 2, y = p.t + ah / 2 - s * (b0 + b1) / 2;
  // no bare edge where the picture is larger than the screen
  if (w * s >= v.w) x = Math.min(0, Math.max(v.w - w * s, x));
  if (h * s >= v.h) y = Math.min(0, Math.max(v.h - h * s, y));
  return { s, x, y, w, h, turned };
}
// the same picture covering the whole screen, its middle in the middle (where the films start from)
export function coverBox(turned: boolean, v: Viewport): Box {
  const w = turned ? PLAN_H : PLAN_W, h = turned ? PLAN_W : PLAN_H, s = Math.max(v.w / w, v.h / h) * 1.09;   // its soft edges out of sight
  return { s, x: (v.w - w * s) / 2, y: (v.h - h * s) / 2, w, h, turned };
}
// the button that opens the floor list lies over the plan's upper right corner on a computer: a dot steps out from under it
export function clear(p: [number, number], v: Viewport): [number, number] {
  const x0 = v.w - 30 - 262 - 21, y1 = 92 + 44 + 23;
  if (!v.phone && p[1] > v.h - 126 && Math.abs(p[0] - v.w / 2) < 264) return [p[0], v.h - 126];   // the time over the slider
  if (v.phone || p[0] < x0 || p[0] > v.w - 8 || p[1] < 70 || p[1] > y1) return p;
  return y1 - p[1] <= p[0] - x0 + 14 ? [p[0], y1] : [x0, p[1]];
}
// Points closer together than `least` pixels step apart, each pair by the same bit, so that none lies on another
export function apart(p: [number, number][], least: number): [number, number][] {
  const q = p.map((a) => [...a] as [number, number]);
  for (let n = 0; n < 24; n++) {
    let free = true;
    for (let i = 0; i < q.length; i++) for (let k = i + 1; k < q.length; k++) {
      const dx = q[k][0] - q[i][0], dy = q[k][1] - q[i][1], d = Math.hypot(dx, dy); if (d >= least - 0.5) continue;
      const u = (least - d) / 2, x = d ? (dx / d) * u : u, y = d ? (dy / d) * u : 0; q[i][0] -= x; q[i][1] -= y; q[k][0] += x; q[k][1] += y; free = false;
    }
    if (free) break;
  }
  return q;
}
// Names on the plan (.room-name), each where its room is: a little above or below it where it would lie on a dot or on another name,
// and left out where there is no place for it at all
export function labels(names: string[], at: [number, number][], dots: [number, number][]): { name: string; at: [number, number] }[] {
  const put: { name: string; at: [number, number]; w: number }[] = [];
  names.forEach((name, i) => {
    const w = name.length * 6.3 + 18, [x, y0] = at[i], free = (y: number) => dots.every(([a, b]) => Math.abs(a - x) > w / 2 + 17 || Math.abs(b - y) > 29) && put.every((o) => Math.abs(o.at[0] - x) > (o.w + w) / 2 || Math.abs(o.at[1] - y) > 24);
    const by = [0, -12, 12, -24, 24].find((d) => free(y0 + d)); if (by !== undefined) put.push({ name, w, at: [x, y0 + by] });
  });
  return put;
}
// a point of the plan picture on the screen
export function onScreen(b: Box, p: [number, number]): [number, number] {
  const [u, w] = b.turned ? [p[1], PLAN_W - p[0]] : p;
  return [b.x + u * b.s, b.y + w * b.s];
}
// with the floor list open (300 pixels at the right, on a computer) the floor steps aside for it, as far as there is room to
export function asideOf(f: Floor, v: Viewport): number {
  const b = planBox(f, v); return v.phone || b.turned ? 0 : Math.max(0, Math.min(b.x + f.safe[2] * b.s - (v.w - 30 - 300 - 22), b.x + f.safe[0] * b.s - 18));
}
// does the picture leave some of the screen uncovered?
export const floats = (b: Box, v: Viewport) => b.x > 0.5 || b.y > 0.5 || b.x + b.w * b.s < v.w - 0.5 || b.y + b.h * b.s < v.h - 0.5;

// ---------------- the tower picture ----------------
// seen through a camera of its own: the point of the picture at the middle of the screen, and how many screen
// pixels one of the picture's takes
export interface Cam { x: number; y: number; s: number }
const TX = (TOWER.x0 + TOWER.x1) / 2;
// (where the picture is smaller than the screen it stands in its middle, on a phone in its upper left corner)
function inside(c: Cam, v: Viewport): Cam {
  const hw = v.w / 2 / c.s, hh = v.h / 2 / c.s;
  return { s: c.s, x: hw * 2 >= TOWER.w ? (v.phone ? hw : TOWER.w / 2) : Math.min(TOWER.w - hw, Math.max(hw, c.x)), y: hh * 2 >= TOWER.h ? (v.phone ? hh : TOWER.h / 2) : Math.min(TOWER.h - hh, Math.max(hh, c.y)) };
}
const TALL = TOWER.foot - TOWER.crown, cover = (v: Viewport) => Math.max(v.w / TOWER.w, v.h / TOWER.h);
// choosing a floor: the tower as tall as the screen allows, its crown just under the bar at the top. A flat window has
// no room for that: there the crown goes up beside the words in the bar, so that the tower's foot stays in sight
const restScale = (v: Viewport) => Math.max(cover(v), (v.h - 84 - 46) / (TALL * 1.056));
const crown = (v: Viewport) => Math.max(18, Math.min(84, v.h - 14 - TALL * restScale(v)));
// On a phone all of the tower stays in sight, down to the lowest storeys: upright it stands over the card at the foot of the screen, the
// floors in a column at its right; sideways beside both. (The sizes are those in phone.css. The picture may then end short of the
// screen's lower or right edge: it runs out into the dark there, see towerEnd)
const PHONE = { foot: 216, side: 366, right: 1533 };        // right: how far the pool deck reaches on the picture
export function towerRest(v: Viewport): Cam {
  if (v.phone && v.upright) {
    const s = Math.max(v.w / TOWER.w, Math.min(cover(v), (v.h - PHONE.foot - Math.max(10, safe('b'))) / (TOWER.foot + 14)));
    return inside({ x: TX + v.w * 0.17 / s, y: 0, s }, v);
  }
  if (v.phone) {
    const s = Math.max(v.h / TOWER.h, (v.h - 64) / TALL), at = Math.min(TX * s, v.w - Math.max(14, safe('r')) - PHONE.side - (PHONE.right - TX) * s);
    return { s, x: TX + (v.w / 2 - at) / s, y: Math.min(TOWER.h, TOWER.foot + 14 / s) - v.h / 2 / s };
  }
  const s = restScale(v);
  return inside({ x: TX + v.w * 0.03 / s, y: TOWER.crown + (v.h / 2 - crown(v)) / s, s }, v);
}
// where on a phone's screen the tower picture ends (its lower edge upright, its right edge sideways), or null where it does not
export function towerEnd(v: Viewport): number | null {
  if (!v.phone) return null; const [x, y] = towerPoint(towerRest(v), v, [TOWER.w, TOWER.h]), e = v.upright ? y : x;
  return e < (v.upright ? v.h : v.w) - 1 ? Math.round(e) : null;
}
// where the opening starts from: nearer, at the lit storeys under the crown, the glow of the sunset beside them. It ends with
// all of the picture that the screen can hold, so there is no way to come from farther off
export function towerStart(v: Viewport): Cam { const b = towerRest(v), s = b.s * 1.34; return inside({ x: v.phone ? TX + ((b.x - TX) * b.s) / s : TX + v.w * 0.09 / s, y: 0, s }, v); }
// how far to the right of the middle those words start then (0: they stay in the middle)
export const besideCrown = (v: Viewport) => (v.phone || crown(v) > 76 ? 0 : Math.round(towerPoint(towerRest(v), v, [TOWER.x1, TOWER.crown])[0] - v.w / 2) + 28);
export function towerPoint(c: Cam, v: Viewport, p: [number, number]): [number, number] { return [v.w / 2 + (p[0] - c.x) * c.s, v.h / 2 + (p[1] - c.y) * c.s]; }
// a 4K or Retina screen gets the evening in all its pixels
export const EVENING = window.innerWidth * window.devicePixelRatio > 2600 ? 'xl' : 'l';
// The picture is laid out so that it takes as many of the screen's own pixels as it has itself (so many CSS pixels to one of
// its): on a phone, with three to a CSS pixel, the browser would otherwise keep more than five times as many in memory
export const LAYER = Math.min(1, { l: 3470, xl: 5440 }[EVENING] / TOWER.w / (window.devicePixelRatio || 1));
export const towerCss = (c: Cam, v: Viewport) => `translate3d(${v.w / 2 - c.x * c.s}px, ${v.h / 2 - c.y * c.s}px, 0) scale(${c.s / LAYER})`;
// between two of them as a straight zoom: the point both share stays where it is
export function towerBetween(a: Cam, b: Cam, t: number): Cam {
  const s = a.s * Math.pow(b.s / a.s, t), d = 1 / a.s - 1 / b.s, k = Math.abs(d) < 1e-6 ? t : (1 / a.s - 1 / s) / d;
  return { s, x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k };
}
