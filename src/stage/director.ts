// The moves from one view to the next, each a short sequence: the tower picture zooms to a floor, the film lifts the
// storeys above it away, the plan picture takes over where the film ends; and back again.
import { HOURS } from '../config';
import { app, isDark, useApp, type App } from '../store';
import { bandOf, FIRST_VILLA, floorById, floorOfLevel, FLOORS, levelOfFloor, TOWER, type FloorId } from '../data/floors';
import { roomy } from '../pano/net';
import { ahead } from './frames';
import { filmAhead, filmElement, filmFile, filmInfo, filmRate, filmStart, letGo, timeScreen, zoomOf, zoomSpeed, type Move } from './films';
import { coverBox, floats, planBox, towerBetween, towerCss, towerStart, towerRest, viewport, type Box, type Cam, type Viewport } from './fit';
import type { PlanPainter } from './frames';
import { settleHour } from './hour';
import { paintBehind } from './soft';

// the parts of the stage, put here by the components that hold them
export const parts: { tower: HTMLElement | null; plan: HTMLElement | null; film: HTMLElement | null; painter: PlanPainter | null } = { tower: null, plan: null, film: null, painter: null };

export const calm = matchMedia('(prefers-reduced-motion: reduce)').matches || /[?&]calm/.test(location.search);
const wait = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
const inOut = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const out = (t: number) => 1 - Math.pow(1 - t, 3);
const sway = (t: number) => (1 - Math.cos(Math.PI * t)) / 2;
// from rest to the speed m, and from the speed m to rest (m = 1: as fast as the whole move is on average)
const runUp = (m: number) => (t: number) => t * t * (3 - m + (m - 2) * t);
const runOut = (m: number) => (t: number) => m * t * (1 - t) * (1 - t) + t * t * (3 - 2 * t);
const pace = (name: string, turned: boolean, a: Cam, b: Cam, ms: number) => { const i = filmInfo(`leave-${name}`, app().hour, turned); return i?.start ? Math.min(2.6, (zoomSpeed(i) * ms) / 1000 / Math.max(0.2, Math.abs(Math.log(b.s / a.s)))) : 0.8; };
function tween(ms: number, f: (t: number) => void) {
  return new Promise<void>((res) => {
    if (ms <= 0) { f(1); res(); return; }
    const t0 = performance.now(), step = () => { const t = Math.min(1, (performance.now() - t0) / ms); f(t); if (t < 1) requestAnimationFrame(step); else res(); };
    requestAnimationFrame(step);
  });
}

// The zoom up to a floor (p from 0 to 1, at the speed m in the end). Its film has mostly come before the zoom is half over:
// then it is one move. If not, it goes on ever more slowly rather than come to a stop, and takes up speed again once the film
// is there (or is given up).
function approach(ms: number, m: number, film: Promise<unknown>, f: (p: number) => void) {
  return new Promise<void>((res) => {
    const run = runUp(m), t0 = performance.now(), t1 = 0.45, p1 = run(t1), v1 = (run(t1 + 0.01) - p1) / 0.01, slow = (0.74 - p1) / v1;   // (times and speeds in lengths of the whole zoom)
    let here = false, last: { t: number; p: number; v: number; d: number } | null = null; film.then(() => { here = true; }, () => { here = true; });
    let held = false;
    const step = () => {
      const t = (performance.now() - t0) / ms;
      if (!held && t > t1 && !here) held = true;
      if (!held) { f(run(Math.min(1, t))); if (t >= 1) { res(); return; } }
      else {
        const k = Math.exp(-(t - t1) / slow), p = p1 + v1 * slow * (1 - k);
        if (here && !last) last = { t, p, v: v1 * k, d: Math.max(0.25, Math.min(1.1, 2.2 * (1 - p) / m)) };
        if (!last) f(p);
        else { const { d } = last, u = Math.min(1, (t - last.t) / d), a = u * u * (3 - 2 * u); f(last.p * (1 - a) + a + last.v * d * u * (1 - u) * (1 - u) - m * d * u * u * (1 - u)); if (u >= 1) { res(); return; } }
      }
      requestAnimationFrame(step);
    };
    step();
  });
}

// ---------------- the tower picture's camera ----------------
let cam: Cam = towerStart(viewport());
const aim = (c: Cam) => { cam = c; if (parts.tower) parts.tower.style.transform = towerCss(c, viewport()); };
export const towerCam = () => cam;
// the window changed shape: the tower goes straight to where it belongs in it
export function refit() { const s = app(); if (!s.moving && !s.intro && !s.back && s.scene === 'tower') aim(towerRest(viewport())); }
const show = (el: HTMLElement | null, on: boolean, ms = 0) => { if (!el) return; el.style.transition = ms ? `opacity ${ms}ms linear` : 'none'; el.style.opacity = on ? '1' : '0'; };

// the tower where the opening starts from, while the page's cover still hides it
export function raise() { const v = viewport(); aim(calm ? towerRest(v) : towerStart(v)); show(parts.tower, true); }
// the opening: slowly back from the tower, until all of it stands over the city (not for a visitor whose address leads straight to a floor)
export async function intro() {
  timeScreen(); const v = viewport(), b = towerRest(v), a = towerStart(v);
  if (app().moving || app().scene !== 'tower') return;
  aim(calm ? b : a); show(parts.tower, true);
  if (!calm) await glide(a, b, 3200, sway, true);
  useApp.setState({ intro: false }); refit();
}
// the tower on its way to its place, until it is there or a floor is picked on it
function glide(a: Cam, b: Cam, ms: number, ease: (t: number) => number, hasty: boolean, along?: (c: Cam) => void) {
  let t0 = performance.now();
  if (hasty) hurry = () => { hurry = () => {}; if (performance.now() - t0 < ms - 500) { a = cam; ms = 480; t0 = performance.now(); } };
  return new Promise<void>((done) => {
    const step = () => {
      const t = Math.min(1, (performance.now() - t0) / ms), c = towerBetween(a, b, ease(t));
      if (app().moving || app().scene !== 'tower') { hurry = () => {}; done(); return; }
      aim(c); along?.(c); if (t < 1) requestAnimationFrame(step); else { hurry = () => {}; done(); }
    };
    requestAnimationFrame(step);
  });
}
// whoever points at the tower while it still glides need not wait for the rest of it
export let hurry = () => {};

// where the tower picture has to be for the film to take over from it: exactly on the film's first frame where the
// film says so (or t of the way through it, as far as it is still the picture), else simply close to the floor
function closeUp(floor: FloorId, picked: number, box: Box, v: Viewport, t = 0): Cam {
  const { name, level } = filmStart(floor, picked, app().hour, box.turned), info = filmInfo(`leave-${name}`, app().hour, box.turned), b = bandOf(info?.start ? level : picked), mid = (b.top + b.bot) / 2;
  if (info?.start) {
    const s = info.start.k * box.s * zoomOf(info.start, t), fx = box.x + box.w * box.s / 2, fy = box.y + box.h * box.s / 2;
    const y = floor === 'villa' ? mid + info.start.y : info.start.y;   // the villa's is told from its own band
    return { s, x: info.start.x - (fx - v.w / 2) / s, y: y - (fy - v.h / 2) / s };
  }
  return { s: Math.max(v.w, v.h * 1.2) / 470, x: TOWER.mid, y: mid };
}

// ---------------- the films ----------------
const place = (el: HTMLElement, b: Box) => { el.style.width = b.w + 'px'; el.style.height = b.h + 'px'; el.style.transform = `translate3d(${b.x}px, ${b.y}px, 0) scale(${b.s})`; };
const between = (a: Box, b: Box, t: number): Box => ({ ...b, s: a.s + (b.s - a.s) * t, x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t });
// Plays a film over the stage; false if the browser will not (nothing has been shown then).
// under: what lies below it while it fades in, told how far through it is; underway: called once it is all that is seen
async function roll(film: HTMLVideoElement, from: Box, to: Box, fadeIn: number, underway: () => void, under?: (t: number, b: Box) => void): Promise<boolean> {
  const host = parts.film!, v = viewport(); film.classList.toggle('loose', floats(from, v) || floats(to, v)); host.replaceChildren(film); place(film, from);
  host.style.transition = 'none'; host.style.opacity = '0'; film.playbackRate = filmRate();
  let ended = false, covered = false, finish = () => {};
  const done = new Promise<void>((r) => { finish = () => { ended = true; r(); }; film.addEventListener('ended', finish, { once: true }); setTimeout(finish, film.duration * 1000 / filmRate() + 1500); });
  if (!await film.play().then(() => true, () => false)) { host.replaceChildren(); letGo(film); return false; }
  host.style.transition = `opacity ${fadeIn}ms linear`; host.style.opacity = '1';
  setTimeout(() => { covered = true; underway(); }, fadeIn + 20);
  // the film covers the screen as it starts and settles where the plan picture lies (or the other way)
  let at = -1, since = performance.now();
  const follow = () => {
    if (ended || !film.isConnected) return;
    // should it ever stand still (a line that stalls), the move goes on without the rest of it
    if (film.currentTime !== at) { at = film.currentTime; since = performance.now(); } else if (performance.now() - since > 800) { finish(); return; }
    const t = Math.min(1, film.currentTime / film.duration), b = between(from, to, inOut(t)); place(film, b);
    if (under && !covered) under(t, b);
    if (film.currentTime >= film.duration - 0.012) finish(); else requestAnimationFrame(follow);   // its last picture is up
  };
  follow();
  await done; place(film, to); return true;
}
const strike = (ms: number) => { const host = parts.film; if (!host) return; host.style.transition = `opacity ${ms}ms linear`; host.style.opacity = '0'; const v = host.querySelector('video'); setTimeout(() => { if (v) { v.remove(); letGo(v); } }, ms + 40); };

// While the film of a move is still on its way, the open floor comes a little nearer, so that a click is answered at once.
// Gives back the film, and where the floor lies by then
async function lean<T>(film: Promise<T>, b: Box, v: Viewport): Promise<[T, Box]> {
  const t0 = performance.now(), el = parts.plan; let here = false, q = 1; film.then(() => { here = true; }, () => { here = true; });
  await new Promise<void>((res) => { const step = () => { if (here) { res(); return; } const t = performance.now() - t0 - 80; if (t > 0 && el) { q = 1 + 0.024 * (1 - Math.exp(-t / 650)); el.style.transform = `scale(${q})`; } requestAnimationFrame(step); }; step(); });
  return [await film, { ...b, s: b.s * q, x: v.w / 2 + (b.x - v.w / 2) * q, y: v.h / 2 + (b.y - v.h / 2) * q }];
}
// and back, under the film
function upright(ms = 0) {
  const el = parts.plan, q = el ? +(/scale\(([\d.]+)/.exec(el.style.transform)?.[1] ?? 1) : 1; if (!el || q === 1) return;
  if (!ms) el.style.transform = ''; else tween(ms, (t) => { el.style.transform = t < 1 ? `scale(${1 + (q - 1) * (1 - inOut(t))})` : ''; });
}

// The films are lit for a quarter to four by day and a quarter to seven in the evening. With the slider at another hour
// their light goes over into the plan picture's more slowly (how much so, 0 to 1)
const unlike = (hour: number) => Math.min(1, Math.abs(hour - (isDark(hour) ? 18.75 : 15.75)) / 1.5);

// how far the open floor stands aside at this moment (it may be on its way), held there while a film takes over from it
function holdShift(): number {
  const el = parts.plan?.querySelector('.plan-shift'), x = el ? Math.max(0, -new DOMMatrix(getComputedStyle(el).transform).m41) : 0;
  useApp.setState({ shift: x }); return x;
}

// the files of the floor most often opened first; unpacked only once the opening is over (prepare)
export function fetchFirst() { const s = app(), t = planBox(floorById('villa'), viewport()).turned; ahead('villa', s.hour); if (!calm) filmFile(`enter-${filmStart('villa', s.level, s.hour, t).name}`, s.hour, t); }
// Fetched before it is asked for: the pictures and the film of a floor the pointer rests on, or presses (now). Not of every storey or
// button it runs over on its way: they would take the line from the one that is clicked in the end
let resting = 0;
export function prepare(floor: FloorId, level?: number, now = false) {
  clearTimeout(resting); resting = window.setTimeout(() => {
    const s = app(), t = planBox(floorById(floor), viewport()).turned; if (s.moving) return;
    ahead(floor, s.hour); if (!calm) filmAhead(s.scene === 'plan' ? (`${s.floor}-${floor}` as Move) : `enter-${filmStart(floor, level ?? s.level, s.hour, t).name}`, s.hour, t);
  }, now ? 0 : 120);
}
// a storey chosen on a phone: lit, and on the card
export function choose(n: number) { useApp.setState(n >= FIRST_VILLA ? { hover: n, level: n } : { hover: n }); prepare(floorOfLevel(n)!, n); }
// and once a floor is open: the rest of its day, and the film that leads back to the tower
export function settleIn(floor: FloorId) {
  const s = app(), t = planBox(floorById(floor), viewport()).turned;
  if (!calm) filmAhead(`leave-${filmStart(floor, s.level, s.hour, t).name}`, s.hour, t);
  ahead(floor, s.hour, true).then(() => further(floor));
}
// Over a good line, then also what leads to other floors from here, one after the other: from the tower all of them, from an open
// floor the nearest ones (the others are fetched when the pointer comes to their button). On a phone, whose data may cost, fewer
export async function further(from: FloorId | 'tower') {
  const i = FLOORS.findIndex((f) => f.id === from), up = [...FLOORS].reverse(), few = viewport().phone;
  const next = i < 0 ? up.slice(0, few ? 2 : undefined) : up.filter((f) => f.id !== from).sort((a, b) => Math.abs(FLOORS.indexOf(a) - i) - Math.abs(FLOORS.indexOf(b) - i)).slice(0, few ? 1 : 3);
  for (const f of next) {
    const s = app(); if (!roomy() || s.moving || (from === 'tower' ? s.scene !== 'tower' : s.scene !== 'plan' || s.floor !== from)) continue;
    const t = planBox(f, viewport()).turned; await ahead(f.id, s.hour, false, true);
    if (!calm) await filmFile(from === 'tower' ? `enter-${filmStart(f.id, s.level, s.hour, t).name}` : (`${from}-${f.id}` as Move), s.hour, t);
  }
}
// the page as it is now, soft and dark, for behind a 360 window
export function stillBehind(c: HTMLCanvasElement, v: Viewport) {
  const s = app(), p = parts.painter; if (p) paintBehind(c, v, { plan: p.canvas, around: p.around, box: planBox(floorById(s.floor), v), shift: s.shift });
}

// ---------------- the moves ----------------
// Each tells in the end whether it was done. Whatever is asked for while one runs is done right after it; of several such
// wishes the last one counts, and the others tell that they were not done
let wish: { go: () => Promise<boolean>; tell: (done: boolean) => void } | null = null;
function later(to: FloorId | 'tower', go: () => Promise<boolean>) {
  if (!app().moving) return null; wish?.tell(false); useApp.setState({ next: to });
  return new Promise<boolean>((tell) => { wish = { go, tell }; });
}
// (`next` stays until the wish has begun: so nothing takes the place passed through for the one that was asked for)
function arrived(p: Partial<App>) {
  const w = wish; wish = null; useApp.setState({ ...p, moving: null, going: null }); if (!w) return;
  w.go().then(w.tell); if (!app().moving) useApp.setState({ next: null });
}

export async function enter(floor: FloorId, level?: number): Promise<boolean> {
  const queue = later(floor, () => enter(floor, level)); if (queue) return queue; const s = app();
  if (s.scene === 'plan') return change(floor, level);
  const villa = floor === 'villa' ? level ?? s.level : s.level, n = levelOfFloor(floor, villa);
  useApp.setState({ moving: 'enter', going: floor, next: null, floor, shift: 0, level: villa, hover: s.hover === null ? null : n, menu: false, dot: null, intro: false, back: false });
  const v = viewport(), box = planBox(floorById(floor), v), start = coverBox(box.turned, v);
  const name = filmStart(floor, n, s.hour, box.turned).name, film = calm ? null : filmElement(`enter-${name}`, s.hour, box.turned);
  const drawn = parts.painter?.draw(floor, s.hour, true) ?? Promise.resolve();
  const a = cam, b = closeUp(floor, n, start, v);
  if (calm) { await drawn; show(parts.plan, true, 350); await wait(380); }
  else {
    const zoom = approach(820, pace(name, box.turned, a, b, 820), film ?? Promise.resolve(), (p) => aim(towerBetween(a, b, p)));
    const f = await film; if (f) await zoom;
    // (under the film the plan is there already: where the film does not fill the screen as it settles, its surroundings show)
    if (f && await roll(f, start, box, 80, () => show(parts.plan, true), (t, q) => aim(closeUp(floor, n, q, v, t)))) {
      await Promise.race([drawn, wait(3000)]);
      strike(180 + 320 * unlike(s.hour));
    } else { await Promise.all([zoom, Promise.race([drawn, wait(6000)])]); show(parts.plan, true, 420); await wait(440); }
  }
  arrived({ scene: 'plan', hover: null }); return true;
}

// Back to the tower, where it is evening whatever the slider said: after a film by day dusk falls while the tower draws back
// (TowerScene.tsx). From the moment it is in sight again a floor can be picked on it
export async function leave(): Promise<boolean> {
  const queue = later('tower', leave); if (queue) return queue; settleHour(); const s = app(); if (s.scene === 'tower') return true;
  const v = viewport(), b = towerRest(v), x0 = holdShift();
  useApp.setState({ moving: 'leave', going: 'tower', next: null, menu: false, dot: null, hover: null });
  const box = planBox(floorById(s.floor), v), end = coverBox(box.turned, v), n = levelOfFloor(s.floor, s.level), a = closeUp(s.floor, n, end, v), start = filmStart(s.floor, n, s.hour, box.turned);
  const [f, from] = await lean(calm ? Promise.resolve(null) : filmElement(`leave-${start.name}`, s.hour, box.turned, 1800), { ...box, x: box.x - x0 }, v);
  if (f) aim(a);
  const tower = { scene: 'tower', hour: HOURS.to, shift: 0, back: !calm } as const;
  if (f && await roll(f, from, end, 120 + 140 * unlike(s.hour), () => upright(400))) {
    // the film's last picture is the tower picture: it goes along with it while it fades
    const go = runOut(pace(start.name, box.turned, a, b, 1150)), i = filmInfo(`leave-${start.name}`, s.hour, box.turned)?.start, band = bandOf(start.level);
    const along = (c: Cam) => { if (!i || !f.isConnected) return; const k = (end.s * c.s) / a.s, y = s.floor === 'villa' ? (band.top + band.bot) / 2 + i.y : i.y; place(f, { ...end, s: k, x: v.w / 2 + (i.x - c.x) * c.s - (end.w * k) / 2, y: v.h / 2 + (y - c.y) * c.s - (end.h * k) / 2 }); };
    show(parts.plan, false); strike(160); arrived(tower); await glide(a, b, 1150, go, false, along);
  } else {
    aim(calm ? b : towerBetween(b, a, 0.55)); show(parts.plan, false, 420); setTimeout(upright, 440); arrived(tower);
    if (!calm) await glide(cam, b, 1000, out, false); else await wait(420);
  }
  if (app().scene === 'tower' && !app().moving) { useApp.setState({ back: false }); refit(); }
  return true;
}

async function change(floor: FloorId, level?: number): Promise<boolean> {
  settleHour(); const s = app(); if (floor === s.floor) { if (level && floor === 'villa') useApp.setState({ level }); return true; }
  const x0 = holdShift(), v = viewport();
  useApp.setState({ moving: 'change', going: floor, next: null, menu: false, dot: null });
  const was = planBox(floorById(s.floor), v), to = planBox(floorById(floor), v);
  const [f, from] = await lean(calm || was.turned !== to.turned ? Promise.resolve(null) : filmElement(`${s.floor}-${floor}` as Move, s.hour, to.turned, 1800), { ...was, x: was.x - x0 }, v);
  if (f && await roll(f, from, to, 90 + 130 * unlike(s.hour), () => upright(400))) {
    useApp.setState({ floor, level: level ?? s.level, shift: 0 });
    await Promise.race([parts.painter?.draw(floor, s.hour, true), wait(3000)]);
    strike(180 + 320 * unlike(s.hour));
  } else {
    // without the film: the plan dips and the other floor comes up
    show(parts.plan, false, 260); await wait(270);
    upright(); useApp.setState({ floor, level: level ?? s.level, shift: 0 });
    await Promise.race([parts.painter?.draw(floor, s.hour, true), wait(6000)]);
    show(parts.plan, true, 320); await wait(320);
  }
  arrived({}); return true;
}
