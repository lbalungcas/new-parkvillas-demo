// The short films between the views (studio/tools/43-films.sh): rendered from the same 3D floors as the plan
// pictures, so a film ends on exactly the picture that takes over from it.
//   enter-<floor>  the tower's floors above lift away and the camera rises over the open floor; the villa's (told for
//                  storey 38) also from a few other storeys, enter-villa20.., where the tower is seen from another angle
//   leave-<floor>  the same, the other way
//   <a>-<b>        one floor lowered onto (or lifted off) the other
// each by day and at dusk, wide and tall (but no enter-<floor> by day: at the tower it is always evening). films.json says
// which there are, and where on the tower picture the enter films start and the leave films end (x, y: the point of it at the
// film's middle, k: film pixels to one of the picture's; grow, n: the zoom from there, see zoomOf).
import list from '../data/films.json';
import { media } from '../config';
import { SMALL_DEVICE } from '../pano/device';
import { grab, net } from '../pano/net';
import type { FloorId } from '../data/floors';
import { isDark } from '../store';

export interface FilmStart { x: number; y: number; k: number; grow: number; n: number }
export interface FilmInfo { secs: number; start?: FilmStart }
// how much larger than on its first frame the tower is, t (0 to 1) of the way through an enter film; and how fast that starts
export const zoomOf = (s: FilmStart, t: number) => Math.exp(s.grow * (1 - Math.pow(1 - Math.min(1, Math.max(0, t)), s.n)));
export const zoomSpeed = (i: FilmInfo) => (i.start ? (i.start.grow * i.start.n * rate) / i.secs : 0);   // of its logarithm, a second
const LIST = list as Record<string, FilmInfo>;
// How many pictures a second the screen really shows: many a "60 Hz" screen has 58 or 59. A film (60 a second) runs that
// little bit slower or faster, so that each of its pictures is shown once (on a fast screen twice), rather than one of
// them skipped every now and then. A 75 Hz screen shows it a quarter faster, one of 144 a fifth: also every picture alike
let rate = 1;
export const filmRate = () => rate;
export async function timeScreen() {
  const t: number[] = []; for (let a = await new Promise<number>((r) => requestAnimationFrame(r)); t.length < 100;) { const b = await new Promise<number>((r) => requestAnimationFrame(r)); t.push(b - a); a = b; }
  const mid = [...t].sort((a, b) => a - b)[50], even = t.filter((d) => Math.abs(d - mid) < mid * 0.25), hz = 1000 * even.length / even.reduce((a, b) => a + b, 0);
  const r = hz / (60 * Math.max(1, Math.round(hz / 60))); rate = r > 0.8 && r < 1.26 && Math.abs(r - 1) > 0.002 ? r : 1;
}
export type Move = `enter-${string}` | `leave-${string}` | `${FloorId}-${FloorId}`;
const key = (m: Move, hour: number, turned: boolean) => `${m}-${isDark(hour) ? 'dusk' : 'day'}-${turned ? 'tall' : 'wide'}`;
export const filmInfo = (m: Move, hour: number, turned: boolean): FilmInfo | null => LIST[key(m, hour, turned)] ?? null;

// the film that starts (or, leaving, ends) nearest to a storey: its name in the list, and the storey it starts from
export function filmStart(floor: FloorId, level: number, hour: number, turned: boolean): { name: string; level: number } {
  if (floor !== 'villa') return { name: floor, level };
  const all = Object.keys(LIST).map((k) => /^leave-villa(\d*)-(dusk|day)-(wide|tall)$/.exec(k)).filter((m) => m && m[2] === (isDark(hour) ? 'dusk' : 'day') && m[3] === (turned ? 'tall' : 'wide')).map((m) => m![1]);
  const best = all.sort((a, b) => Math.abs((+a || 38) - level) - Math.abs((+b || 38) - level))[0] ?? '';
  return { name: 'villa' + best, level: +best || 38 };
}

// (kept as they came; each element that shows one has an address of its own for it, good until the element is let go. So a film that is
// forgotten here, as the one not used for longest, can still be shown by an element that was got ready for it long before)
const files = new Map<string, Promise<Blob>>();
// over a slow line, or on a phone with little memory, the small copy (720 lines instead of 1080)
const WEAK = SMALL_DEVICE && ((navigator as { deviceMemory?: number }).deviceMemory ?? 8) < 4;
const address = (k: string) => media(`film/${k}${WEAK || net() !== 'fast' ? '-s' : ''}.mp4`);
function file(k: string, low = false) {
  let p = files.get(k);
  if (p) { files.delete(k); files.set(k, p); }   // most recently used last
  else {
    p = grab(address(k), 'video', low);
    files.set(k, p); p.catch(() => files.delete(k));
    while (files.size > (SMALL_DEVICE ? 12 : 20)) files.delete(files.keys().next().value!);
  }
  return p;
}
// elements loaded up to their first picture before they are asked for (two at most: phones have few video decoders)
const ready = new Map<string, Promise<HTMLVideoElement>>();
const forget = (src: string) => { if (src.startsWith('blob:')) URL.revokeObjectURL(src); };
export function letGo(v: HTMLVideoElement) { const src = v.src; v.pause(); v.removeAttribute('src'); v.load(); forget(src); }
const first = (v: HTMLVideoElement, src: string) => new Promise<void>((res, rej) => {
  // some browsers (iPhones) load nothing until asked to play: a silent play, stopped at once, starts the loading.
  // The film is handed over only after that stop: it must not come once the film is really playing.
  // Where films may not play by themselves (an iPhone saving power) there is no point in waiting for one
  let asked = Promise.resolve();
  const ask = setTimeout(() => { if (v.readyState < 2 && v.src) asked = v.play().then(() => { v.pause(); v.currentTime = 0; }, (e) => { if (e?.name === 'NotAllowedError') rej(e); }); }, 80);
  v.onloadeddata = () => { clearTimeout(ask); asked.then(res); }; v.onerror = () => { clearTimeout(ask); rej(v.error); }; v.src = src;
});
const blank = () => { const v = document.createElement('video'); v.muted = v.defaultMuted = true; v.playsInline = true; v.preload = 'auto'; v.className = 'film'; v.setAttribute('aria-hidden', 'true'); return v; };
let direct = false;   // a browser that will not play a film out of its memory is given the film's address from then on
async function make(k: string): Promise<HTMLVideoElement> {
  const v = blank();
  try {
    if (!direct) {
      const src = URL.createObjectURL(await file(k));
      try { await first(v, src); return v; } catch (e) { if (!v.error) throw e; direct = true; forget(src); }
    }
    await first(v, address(k)); return v;
  } catch (e) { letGo(v); throw e; }
}
// only its file, for a move that may come later
export async function filmFile(m: Move, hour: number, turned: boolean) { const k = key(m, hour, turned); if (LIST[k] && !direct) await file(k, true).catch(() => {}); }
// A browser that has never shown a film takes a moment to get the graphics card ready for one, which must not fall into the
// flight itself: while the page opens, under its cover, a grey one of 5 kB is shown in every way a film is (Rehearsal.tsx):
// half way in and in full, with soft edges and without, just filling its frame, reaching over it, and with its edges in sight.
// Its 1286 x 726 are on purpose: like the real ones it is no multiple of 16 high or wide, which takes a program of its own, and
// with fewer than 720 lines a browser would take its colours for those of old television
export async function tryOut(d: HTMLElement) {
  const v = blank(); v.style.width = d.style.width; v.style.height = d.style.height; d.append(v);
  try {
    await first(v, new URL('./stand-in.mp4', import.meta.url).href);
    const over = 'translate3d(-5.2px, -3.2px, 0) scale(1.04)', within = 'translate3d(5.2px, 3.2px, 0) scale(0.88)';
    for (const [opacity, ...at] of [['0.5', '', over], ['1', '', over, within]]) for (const loose of [false, true]) for (const to of at) {
      if (!d.isConnected) return; d.style.opacity = opacity; v.classList.toggle('loose', loose); v.style.transform = to;
      // (long enough to be drawn even if the state before it is still being prepared)
      for (let i = 0, t = performance.now(); i < 3 || performance.now() - t < 48; i++) await new Promise((r) => requestAnimationFrame(r));
    }
  } catch { /* the first real one takes that moment */ } finally { letGo(v); v.remove(); }
}
export function filmAhead(m: Move, hour: number, turned: boolean) {
  const k = key(m, hour, turned); if (!LIST[k] || ready.has(k)) return;
  const p = make(k); ready.set(k, p); p.catch(() => { if (ready.get(k) === p) ready.delete(k); });
  while (ready.size > 2) { const [o, q] = ready.entries().next().value!; ready.delete(o); q.then(letGo, () => {}); }
}

const wait = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
// The film's element, on its first frame, or null when it is not there in time (the move is then a plain zoom and fade)
export async function filmElement(m: Move, hour: number, turned: boolean, patience = 2500): Promise<HTMLVideoElement | null> {
  const k = key(m, hour, turned); if (!LIST[k]) return null;
  const p = ready.get(k) ?? make(k); ready.delete(k);
  const v = await Promise.race([p.catch(() => null), wait(patience).then(() => null)]);
  if (!v) p.then(letGo, () => {});
  return v;
}
