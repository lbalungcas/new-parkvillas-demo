// A small WebGL2 viewer for the tour's 360 renders: one full-screen pass that looks up the equirectangular picture
// for every pixel, so the renders show at their own sharpness with no sphere mesh in between.
//
// Walking: the eye travels the real line from one camera to the next. Both pictures are thrown onto a stand-in for
// the room (the floor, a ceiling and a far wall round the two cameras), so the floor slides under you and near
// things pass faster than far ones; at either end of the walk the picture is exactly its own render, whatever the
// stand-in. Where the two cameras are not joined (a jump from the room list), the view fades instead.
//
// Pictures: each 360 comes in a small copy (1024 wide, shown at once), 4096 and 8192; the villa's also as tiles of
// the 12288 masters, of which only the ones looked at are loaded, once the view is still and the screen (or the
// zoom) can show more than the 8192 picture holds.
//
// Memory: a picture is fetched once and kept as its JPEG (a few MB; the last BLOBS of them), but only the pictures
// on screen are on the graphics card (the room shown and the one walked to, and one picked ahead): an 8192 picture
// takes 128 MB there (it has no mipmaps), so the rest are let go after every move.
//
// Angles: yaw in degrees across the picture from its left edge (0-360), pitch up from the horizon.
// Lengths: camera heights (the lens is 1 above the floor).
import { fileOf } from '../config';
import { grab, net } from './net';
import { SMALL_DEVICE } from './device';
import { perf } from './perf';
import { unpack } from './unpack';

const VERT = `#version 300 es
in vec2 p; out vec2 vUv;
void main() { vUv = p; gl_Position = vec4(p, 0.0, 1.0); }`;

const FRAG = `#version 300 es
precision highp float;
in vec2 vUv; out vec4 o;
uniform sampler2D tA, tB, t0, t1, t2, t3;
uniform vec4 cA, cB;          // yaw, pitch (radians), tan of half the horizontal field of view, lens shift
uniform vec3 oA, oB;          // where the eye is, from each picture's own camera (walking)
uniform vec3 mA, mB;          // how far the eye moves in a frame (the blur of the walk)
uniform vec2 wA, wB;          // the stand-in room: the walk's direction in each picture's frame (radians), and how far along it that picture's camera stands
uniform vec4 box;             // its walls: ahead of the first camera, behind it, to the left and to the right of the walk
uniform float ceilh;          // its ceiling above the lens
uniform vec4 r0, r1, r2, r3;  // the detail tiles: u0, v0, 1 / width, 1 / height of each (width 0: none)
uniform float aspect, mixv, fade, wipe, walking, pan, expo, grain, time, gut;
uniform int taps;
uniform vec2 ss;               // 1 where tA / tB is an 8192 picture (one level, no mipmaps): filtered here
vec3 ray(vec4 c) {
  float y = c.x, p = c.y;
  vec3 f = vec3(sin(y) * cos(p), sin(p), cos(y) * cos(p));
  vec3 r = vec3(cos(y), 0.0, -sin(y));
  vec3 u = vec3(-sin(p) * sin(y), cos(p), -sin(p) * cos(y));
  vec2 s = vec2(vUv.x * c.z, vUv.y * c.z / aspect + c.w);
  vec3 q = vec3(s, 1.0);
  if (pan > 0.0) {
    // wide views: between a straight lens and a stereographic one, so the edges do not stretch
    float l = max(length(s), 1e-5), a = 2.0 * tan(atan(c.z) * 0.5) / c.z;
    float th = mix(atan(l), 2.0 * atan(l * a * 0.5), pan);
    q = vec3(s / l * sin(th), cos(th));
  }
  return normalize(f * q.z + r * q.x + u * q.y);
}
// the point of the room a ray from the eye meets: the floor, the ceiling or one of four walls set square to the
// walk (z along it from the first camera, x to its right), whichever comes first
vec3 meet(vec3 e, vec3 d, vec2 w) {
  float cs = cos(w.x), sn = sin(w.x), t = 1.0e4;
  vec2 q = vec2(e.x * cs - e.z * sn, e.x * sn + e.z * cs + w.y), v = vec2(d.x * cs - d.z * sn, d.x * sn + d.z * cs);
  if (d.y < -1.0e-4) t = min(t, (-1.0 - e.y) / d.y);
  if (d.y > 1.0e-4) t = min(t, (ceilh - e.y) / d.y);
  if (v.x > 1.0e-5) t = min(t, (box.w - q.x) / v.x); else if (v.x < -1.0e-5) t = min(t, (-box.z - q.x) / v.x);
  if (v.y > 1.0e-5) t = min(t, (box.x - q.y) / v.y); else if (v.y < -1.0e-5) t = min(t, (-box.y - q.y) / v.y);
  return e + d * max(t, 0.05);
}
vec3 look(sampler2D t, vec3 d, out vec2 uv, out vec4 g, float s) {
  float u = atan(d.x, d.z) / 6.2831853, v = 0.5 - asin(clamp(d.y, -1.0, 1.0)) / 3.1415927;
  // derivatives that do not jump at the picture's seam
  float u1 = fract(u), u2 = fract(u + 0.5) - 0.5;
  float dx = abs(dFdx(u1)) < abs(dFdx(u2)) ? dFdx(u1) : dFdx(u2);
  float dy = abs(dFdy(u1)) < abs(dFdy(u2)) ? dFdy(u1) : dFdy(u2);
  uv = vec2(u1, v); g = vec4(dx, dFdx(v), dy, dFdy(v));
  if (s > 0.0) {
    // an 8192 picture has no smaller copies: where a screen pixel covers more than one of its pixels, four samples
    // spread over the pixel (a rotated grid) average them, so it stays sharp without shimmering
    vec2 ts = vec2(textureSize(t, 0));
    if (max(length(g.xy * ts), length(g.zw * ts)) > 1.05) {
      vec2 a = g.xy, b = g.zw;
      return 0.25 * (textureLod(t, uv + 0.125 * a + 0.375 * b, 0.0).rgb + textureLod(t, uv + 0.375 * a - 0.125 * b, 0.0).rgb
                   + textureLod(t, uv - 0.125 * a - 0.375 * b, 0.0).rgb + textureLod(t, uv - 0.375 * a + 0.125 * b, 0.0).rgb);
    }
  }
  return textureGrad(t, uv, g.xy, g.zw).rgb;
}
vec3 tile(sampler2D t, vec4 r, vec2 uv, vec4 g, vec3 c) {
  vec2 l = (uv - r.xy) * r.zw;
  if (r.z <= 0.0 || l.x < 0.0 || l.x >= 1.0 || l.y < 0.0 || l.y >= 1.0) return c;
  // each tile carries a margin of its neighbours' pixels, so its edges filter cleanly
  float k = 1.0 - 2.0 * gut;
  return textureGrad(t, l * k + gut, g.xy * r.zw * k, g.zw * r.zw * k).rgb;
}
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
void main() {
  vec3 dA = ray(cA), c; vec2 uv; vec4 g;
  if (walking > 0.0) {
    vec3 dB = ray(cB); c = vec3(0.0);
    for (int i = 0; i < taps; i++) {
      float k = taps > 1 ? float(i) / float(taps - 1) - 0.5 : 0.0;
      vec3 eA = oA + mA * k, eB = oB + mB * k;
      vec3 a = look(tA, normalize(meet(eA, dA, wA)), uv, g, ss.x);
      c += mixv > 0.0 ? mix(a, look(tB, normalize(meet(eB, dB, wB)), uv, g, ss.y), mixv) : a;
    }
    c /= float(taps);
  } else {
    c = look(tA, dA, uv, g, ss.x);
    c = tile(t0, r0, uv, g, c); c = tile(t1, r1, uv, g, c); c = tile(t2, r2, uv, g, c); c = tile(t3, r3, uv, g, c);
    if (mixv > 0.0) {
      vec2 uvB; vec4 gB;
      vec3 b = look(tB, ray(cB), uvB, gB, ss.y);
      // comparing two renders of one view: the other one to the right of a line
      c = wipe > -1.5 ? (vUv.x > wipe ? b : c) : mix(c, b, mixv);
    }
  }
  // a lens: a touch of fall-off in the corners, the exposure of an eye settling, a trace of grain
  float vig = 1.0 - 0.16 * smoothstep(0.55, 1.45, length(vUv * vec2(1.0, 0.8)));
  c *= vig * fade * expo;
  c += (hash(gl_FragCoord.xy + fract(time) * 61.7) - 0.5) * grain * (1.0 - 0.6 * dot(c, vec3(0.3, 0.6, 0.1)));
  o = vec4(c, 1.0);
}`;

// arch 0-1: how far the view is an architectural one, as the renders are framed: the camera kept level and the
// picture shifted to the pitch instead (verticals stay vertical); 0 is a plain tilted camera (looking around)
export interface View { yaw: number; pitch: number; fov: number; arch?: number }

// a link's marker: where the next camera stood. d: how far (camera heights); with it the marker is a ring lying on
// the floor at that distance, without it a tag at the pitch given (a doorway). drop: how far that floor lies below the
// lens (camera heights; 1, on this same floor, when not given)
export interface Spot { el: HTMLElement; yaw: number; pitch: number; d?: number; drop?: number; w?: number; edge?: number }
// a way on that is out of sight (edge: its key), shown at the side of the screen to turn towards: side -1 left,
// 1 right; yaw and pitch where to turn to see it
export interface Edge { key: number; side: -1 | 1; turn: number; yaw: number; pitch: number }
// a walk between two joined cameras: where the next one stands in this picture (yaw, camera heights away), how
// much its picture is turned from this one (its yaw = this yaw + turn), the ceiling above the lens
// box: the stand-in room's walls, measured from this camera along the walk: ahead, behind, to the left, to the
// right (fitted to the two pictures by tools/47-walk-rooms.py; a plain room round the two cameras without it)
export interface Move { yaw: number; d: number; turn: number; ceil?: number; box?: [number, number, number, number] }
type Size = '1k' | '4k' | '8k';
const RANK: Record<Size, number> = { '1k': 0, '4k': 1, '8k': 2 };
interface Tex { tex: WebGLTexture; size: Size }
interface Slot { url: string; tex: Tex | null; v: View }
interface Tile { key: string; tex: WebGLTexture | null; rect: [number, number, number, number]; used: number }

const D2R = Math.PI / 180;
const BLOBS = 14;
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const easeOut = (t: number) => 1 - Math.pow(1 - t, 3);
const wrap = (a: number) => ((a % 360) + 360) % 360;
const shortest = (from: number, to: number) => { let d = wrap(to - from); if (d > 180) d -= 360; return d; };
const nextFrame = () => new Promise<void>((r) => requestAnimationFrame(() => r()));
// A big picture goes onto the graphics card in strips, one with each picture of the view. How large a strip (in pixels)
// follows from how long the last one held up the page: a slow computer takes more of them, smaller ones
const STRIP = { least: 1 << 17, most: 1 << 21 };
let strip = 1 << 20;
// Chrome and its relatives take a strip straight out of the picture; for the others it is cut out first
const STRAIGHT = typeof navigator !== 'undefined' && 'userAgentData' in navigator;
const wait = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
const BITMAP: ImageBitmapOptions = { imageOrientation: 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
const REDUCED = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
export const reducedMotion = () => REDUCED || /[?&]calm/.test(location.search);
// How often the 360 view is drawn: 60 frames a second whenever it moves, under the hand (a drag, a pinch, the glide
// after it, the wheel, the keys), walking or turning, or panning slowly by itself; 30 otherwise.
// A device that cannot keep 60 while moving (frames over LAG_MS for a second) stays at 30 for the visit. When nothing
// moves nothing is drawn at all.
// ?fps=30 or ?fps=60 (10-60) in the address fixes the rate instead, to compare, and shows a badge to switch.
// What moves by the frame (the glide after letting go, the tour's slow pan) moves by the time instead, so it keeps
// the same speed at any rate.
const FPS_ASKED = /[?&]fps=(\d+)/.exec(location.search);
export const fps = { cap: FPS_ASKED ? Math.max(10, Math.min(60, +FPS_ASKED[1])) : 0, asked: !!FPS_ASKED };
const LAG_MS = 24;     // (a screen of 90 pictures a second that misses every other one, 22 ms, is still better off than at 30)

// max: how far the wheel, a pinch or the - key zooms out (rooms rest at about 105 across a wide screen)
export const FOV = { min: 28, max: 120, rest: 78 };
// the detail tiles (tools/44-pano-tiles.py): COLS x ROWS of the 12288 x 6144 masters, each with a margin of GUTTER
export const TILES = { cols: 4, rows: 2, size: 3072, gutter: 16 };
// the 8192 picture holds 22.8 pixels a degree: tiles are fetched when the screen shows more than this
const DETAIL_FROM = 21;
// screen pixels a degree from which the 8192 picture is put up (2026-12-04: was 13, above the 4096 picture's 11.4;
// now on any ordinary computer screen at the rooms' resting width, the shader filtering it down; under this, as on a
// small window zoomed right out, the 4096 one with its mipmaps looks as good)
const SHARPEN_FROM = 8;
// over a connection that is not fast, how long a room is stayed in before its 8192 picture is fetched
const STAY_MS = 2500;
// an ordinary ceiling above the lens, in camera heights, where a walk does not give its own
const CEIL = 0.9;

// the camera actually used: [yaw, pitch, shift] for a view
function lens(v: View) {
  const k = v.arch ?? 0, p = v.pitch * D2R;
  return [v.yaw * D2R, p * (1 - k), Math.tan(p * k)] as const;
}
// wide views bend (a stereographic lens) rather than stretch; the framed, architectural views stay straight. From
// BEND_FROM degrees across, past the rooms' resting width (about 105), so looking round a room at rest keeps its
// lines straight; zoomed out further it bends (2026-12-04: was from 82, when rooms rested at 84)
const BEND_FROM = 110;
const bend = (v: View) => (1 - (v.arch ?? 0)) * Math.max(0, Math.min(1, (v.fov - BEND_FROM) / 14)) * 0.85;

// The drawing program, one for each canvas and kept with it. The graphics card makes it in its own time (a quarter of a
// second, the first time a browser sees it): asked about it before it is done, it would hold up the whole page
interface Program { prog: WebGLProgram; par: { COMPLETION_STATUS_KHR: number } | null; u: Record<string, WebGLUniformLocation | null> | null; fine: [name: number, most: number] | null }
const programs = new WeakMap<WebGL2RenderingContext, Program>();
function program(gl: WebGL2RenderingContext): Program {
  let p = programs.get(gl); if (p && gl.isProgram(p.prog)) return p;
  const sh = (type: number, src: string) => { const s = gl.createShader(type)!; gl.shaderSource(s, src); gl.compileShader(s); return s; };
  const an = gl.getExtension('EXT_texture_filter_anisotropic');
  p = { prog: gl.createProgram()!, par: gl.getExtension('KHR_parallel_shader_compile'), u: null, fine: an && [an.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(an.MAX_TEXTURE_MAX_ANISOTROPY_EXT))] };
  gl.attachShader(p.prog, sh(gl.VERTEX_SHADER, VERT)); gl.attachShader(p.prog, sh(gl.FRAGMENT_SHADER, FRAG));
  gl.bindAttribLocation(p.prog, 0, 'p'); gl.linkProgram(p.prog);
  const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  programs.set(gl, p); return p;
}
// whether it is done (throws if the card cannot make it)
function made(gl: WebGL2RenderingContext, p: Program): boolean {
  if (p.u) return true;
  if (p.par && !gl.getProgramParameter(p.prog, p.par.COMPLETION_STATUS_KHR)) return false;
  if (!gl.getProgramParameter(p.prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p.prog) || 'program');
  p.u = {};
  for (const n of ['tA', 'tB', 't0', 't1', 't2', 't3', 'cA', 'cB', 'oA', 'oB', 'mA', 'mB', 'wA', 'wB', 'box', 'ceilh', 'r0', 'r1', 'r2', 'r3',
    'aspect', 'mixv', 'fade', 'wipe', 'walking', 'pan', 'expo', 'grain', 'time', 'gut', 'taps', 'ss']) p.u[n] = gl.getUniformLocation(p.prog, n);
  return true;
}
// The page's one canvas for 360s, made while the page opens; a window borrows it (glass) and gives it back (away). Making
// it, with all that belongs to it, when a window is opened would hold up the window
let kept: HTMLCanvasElement | null = null;
const OPTIONS: WebGLContextAttributes = { antialias: false, alpha: false, preserveDrawingBuffer: false };
export function glass(): HTMLCanvasElement {
  let gl = kept?.getContext('webgl2', OPTIONS);
  if (!kept || !gl || gl.isContextLost()) {
    kept = document.createElement('canvas'); kept.width = kept.height = 1;
    gl = kept.getContext('webgl2', { ...OPTIONS, failIfMajorPerformanceCaveat: true }); if (!gl) { gl = kept.getContext('webgl2', OPTIONS); byHand = !!gl; }
    if (gl) program(gl);
  }
  return kept;
}
// Whether the processor has to do all the drawing: no graphics card, or the browser may not use it (switched off, a remote
// desktop). Then the site draws less: no drifting clouds (living.ts asks by itself), the floor plan with fewer pixels
let byHand = false;
export const drawnByHand = () => { glass(); return byHand; };
export function away(c: HTMLCanvasElement) { c.remove(); c.width = c.height = 1; }

// the JPEGs, most recently used last: kept from one window to the next
const blobs = new Map<string, Promise<Blob>>();
function jpeg(url: string, low = false): Promise<Blob> {
  let p = blobs.get(url);
  if (p) { blobs.delete(url); blobs.set(url, p); return p; }
  p = grab(url, 'image', low);
  blobs.set(url, p);
  p.catch(() => blobs.delete(url));
  while (blobs.size > BLOBS) blobs.delete(blobs.keys().next().value!);
  return p;
}
// a view somebody is about to open, it seems: fetched before its window is asked for (over a slow line its small copy only)
export function ahead(base: string) { for (const s of net() === 'fast' ? ['1k', '4k'] : ['1k']) jpeg(fileOf(base, s)).catch(() => {}); }

export class PanoEngine {
  gl: WebGL2RenderingContext;
  prog: WebGLProgram;
  u: Record<string, WebGLUniformLocation | null> = {};
  onFail?: () => void;      // the graphics card cannot draw it
  texs = new Map<string, Promise<Tex>>();     // the pictures on the graphics card, by address
  live = new Map<string, Tex>();
  warm: string | null = null;                 // a picture put on the card ahead of a likely walk
  big: boolean;
  cur: Slot;
  nxt: Slot | null = null;
  mixv = 0;
  fade = 1;
  wipe = -2;           // comparing two renders: the line's place across the screen (-1 to 1); -2 when not
  spots: Spot[] = [];
  raf = 0;
  vel = { yaw: 0, pitch: 0 };
  drag: { x: number; y: number; t: number } | null = null;
  pinch: { d: number; fov: number } | null = null;
  busy = false;
  fading = false;
  sharpening = false;
  disposed = false;
  free = false;        // looking around (once dragged); until then the room rests as a framed picture
  onFree?: (free: boolean) => void;
  // the ways on out of sight, told when they change
  onEdges?: (edges: Edge[]) => void;
  private edgesKey = '';
  // the walk under way: where the eye is between the two cameras
  private go: { p: number; dp: number; move: Move; yawB: number } | null = null;
  // the eye settling to the light: each picture's brightness round the horizon, and the exposure now
  private lum = new Map<string, Float32Array>();
  private expo = 1;
  fx = true;           // the settling exposure, the grain and the bent wide lens (off with ?fx=off)
  // the 12288 tiles of the view shown
  detail: ((base: string) => string | null) | null = null;
  private tiles: Tile[] = [];
  private tileBase: string | null = null;
  private tileMax: number;
  private tileBusy = false;
  private still = 0;   // when the view last moved
  idle = 0;            // when the visitor last touched it
  // the slow pan round the room: off on manual navigation; the guided tour switches it on (useTour)
  drift = false;
  private last = { yaw: 0, pitch: 0, fov: 0 };
  private t0 = performance.now();
  // what the last frame drew: when nothing has changed, nothing is drawn
  private drawn = '';
  private drawnTex: [unknown, unknown] = [null, null];
  private drawnSpots: Spot[] | null = null;

  constructor(public canvas: HTMLCanvasElement) {
    const gl = canvas.getContext('webgl2', OPTIONS);
    if (!gl) throw new Error('WebGL2 is not available');
    this.gl = gl;
    const p = program(gl); this.prog = p.prog;
    // the 8192-wide pictures on computers that take them; phones and small screens keep the 4096 ones
    this.big = !SMALL_DEVICE && gl.getParameter(gl.MAX_TEXTURE_SIZE) >= 8192;
    // each tile is about 50 MB on the card: four where there is memory for them, two otherwise
    // (the 12288 tiles are off: the 8192 picture is the sharpest shown)
    this.tileMax = 0;
    this.fx = !/[?&]fx=off/.test(location.search);
    this.cur = { url: '', tex: null, v: { yaw: 180, pitch: 0, fov: FOV.rest } };
    this.idle = this.still = performance.now();
    let last = 0, lastCap = 0;
    const loop = (t: number) => {
      this.raf = requestAnimationFrame(loop);
      try { if (!made(gl, p)) return; } catch { cancelAnimationFrame(this.raf); this.onFail?.(); return; }
      this.u = p.u!;
      // frames that come sooner than the cap's interval are skipped (a little early still counts: a screen of 90 a
      // second gets every one of its pictures, one of 120 or 144 every other)
      const cap = this.cap();
      if (cap && last && t - last < 1000 / cap - (cap === 60 ? 6 : 4)) return;
      const dt = last ? Math.min(100, t - last) : 1000 / 60;
      last = t;
      if (cap === 60 && lastCap === 60) this.pace(dt);
      lastCap = cap;
      perf.cap = cap; perf.weak = this.weak;
      this.frame(dt);
    };
    this.raf = requestAnimationFrame(loop);
  }

  // the rate for this frame (see fps): 60 while the view moves, else 30
  weak = false;
  private lags: number[] = [];
  private cap() {
    if (fps.asked) return fps.cap;
    if (this.weak) return 30;
    const lively = this.drift || !!this.drag || !!this.pinch || this.busy || Math.abs(this.vel.yaw) + Math.abs(this.vel.pitch) > 0.001
      || performance.now() - this.idle < 400;
    return lively ? 60 : 30;
  }
  // seconds of frames at 60: when most of them came late two seconds running, this device stays at 30 (a steady 30
  // looks smoother than a 60 that keeps missing). A gap over 70 ms is not the device drawing slowly but the browser
  // holding the page back (a window behind others, a tab in the background), and is not counted.
  private badSeconds = 0;
  private pace(dt: number) {
    if (document.hidden || dt > 70) { this.lags = []; return; }
    this.lags.push(dt);
    if (this.lags.length < 60) return;
    const late = this.lags.filter((d) => d > LAG_MS).length;
    this.lags = [];
    this.badSeconds = late > 30 ? this.badSeconds + 1 : 0;
    if (this.badSeconds >= 2) this.weak = true;
  }

  // (the canvas and its program are kept, see glass; the pictures are let go)
  dispose() {
    cancelAnimationFrame(this.raf); this.disposed = true;
    for (const t of this.live.values()) this.gl.deleteTexture(t.tex);
    this.dropTiles();
    this.live.clear(); this.texs.clear();
  }
  textureCount() { return this.live.size + this.tiles.filter((t) => t.tex).length; }

  // ---------------- pictures ----------------
  // onto the card in strips, one a frame, so a big picture does not stop the drawing while it goes up (see strip)
  // mips: false for the 8192 pictures, which the shader filters itself where they are shown smaller (look): building
  // the mipmaps of an 8192 x 4096 picture stalled the view for a moment, and they took a third more memory
  private async upload(img: ImageBitmap, mips = true): Promise<WebGLTexture> {
    const gl = this.gl, w = img.width, h = img.height, tex = gl.createTexture()!;
    try {
      gl.activeTexture(gl.TEXTURE7);
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texStorage2D(gl.TEXTURE_2D, mips ? Math.floor(Math.log2(Math.max(w, h))) + 1 : 1, gl.RGBA8, w, h);
      for (let y = 0; y < h;) {
        const n = Math.min(h - y, Math.max(16, Math.floor(strip / w))), whole = n === h; let t = performance.now(), ms = 0;
        const cut = whole || STRAIGHT ? null : createImageBitmap(img, 0, y, w, n, BITMAP); ms += performance.now() - t;
        const part = cut ? await cut : img;
        if (this.disposed) { if (cut) part.close(); throw new Error('disposed'); }
        t = performance.now();
        gl.activeTexture(gl.TEXTURE7);
        gl.bindTexture(gl.TEXTURE_2D, tex);
        if (cut || whole) gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, y, gl.RGBA, gl.UNSIGNED_BYTE, part);
        else { gl.pixelStorei(gl.UNPACK_SKIP_ROWS, y); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, y, w, n, gl.RGBA, gl.UNSIGNED_BYTE, img); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0); }
        if (cut) part.close();
        ms += performance.now() - t; y += n;
        if (!whole) strip = ms < 2 ? Math.min(STRIP.most, strip * 2) : ms > 4.5 ? Math.max(STRIP.least, strip / 2) : strip;
        if (y < h) await nextFrame();
      }
      gl.activeTexture(gl.TEXTURE7);
      gl.bindTexture(gl.TEXTURE_2D, tex);
      if (mips) gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      const fine = program(gl).fine; if (fine) gl.texParameterf(gl.TEXTURE_2D, ...fine);
      return tex;
    } catch (err) {
      gl.deleteTexture(tex);
      throw err;
    } finally { img.close(); }
  }

  // a stop's picture on the card, at one of its sizes
  load(base: string, size: Size = '4k'): Promise<Tex> {
    const url = fileOf(base, size);
    let p = this.texs.get(url);
    if (!p) {
      p = jpeg(url).then(async (b) => {
        const img = await unpack(b, { how: BITMAP });
        if (size !== '8k' && !this.lum.has(base)) this.measure(base, img);
        return { tex: await this.upload(img, size !== '8k'), size };
      });
      this.texs.set(url, p);
      p.then((t) => { if (this.texs.get(url) === p) this.live.set(url, t); else this.gl.deleteTexture(t.tex); }, () => this.texs.delete(url));
    }
    return p;
  }
  // the best copy that can be had now: one already on the card; else the 4096 one, or the small copy if that
  // comes well before it (the view then sharpens by itself)
  private first(base: string): Promise<Tex> {
    for (const s of ['8k', '4k'] as Size[]) { const t = this.live.get(fileOf(base, s)); if (t) return Promise.resolve(t); }
    const p4 = this.load(base, '4k');
    const p1 = this.load(base, '1k').then((t) => wait(350).then(() => t));
    p1.catch(() => {}); p4.catch(() => {});
    return Promise.race([p4, p1.catch(() => p4)]);
  }
  isReady(base: string) { return this.live.has(fileOf(base, '4k')) || this.live.has(fileOf(base, '8k')) || this.live.has(fileOf(base, '1k')); }
  // fetched ahead (kept as a JPEG only): the 4096 copy, or over a slow connection the small one (the 4096 one would
  // hold up the view on screen; the next view then comes up small and sharpens)
  preload(base: string, low = false) { jpeg(fileOf(base, net() === 'fast' ? '4k' : '1k'), low).catch(() => {}); }
  // put on the card ahead: the one most likely next (the doorway under the pointer)
  prepare(base: string) {
    const size: Size = net() === 'fast' ? '4k' : '1k';
    this.warm = fileOf(base, size);
    this.load(base, size).then(() => {}, () => {});
  }

  // how bright the picture is in each direction, for the exposure (a 48 x 24 copy of it)
  private measure(base: string, img: ImageBitmap) {
    try {
      const c = document.createElement('canvas'); c.width = 48; c.height = 24;
      const x = c.getContext('2d', { willReadFrequently: true })!;
      x.drawImage(img, 0, 0, 48, 24);
      const d = x.getImageData(0, 0, 48, 24).data, l = new Float32Array(48 * 24);
      for (let i = 0; i < l.length; i++) l[i] = (0.2126 * d[i * 4] + 0.7152 * d[i * 4 + 1] + 0.0722 * d[i * 4 + 2]) / 255;
      this.lum.set(base, l);
      while (this.lum.size > 24) this.lum.delete(this.lum.keys().next().value!);
    } catch { /* no exposure for this picture */ }
  }
  // the exposure a camera would choose for the view: a little up in a dark corner, a little down facing the windows
  private meter(dt: number) {
    const l = this.fx ? this.lum.get(this.cur.url) : undefined;
    let want = 1;
    if (l && !this.go) {
      const v = this.cur.v, half = Math.min(60, v.fov / 2);
      let sum = 0, n = 0;
      for (let a = -1; a <= 1; a += 0.5) for (let b = -1; b <= 1; b += 1) {
        const x = Math.floor(wrap(v.yaw + a * half) / 360 * 48) % 48, y = Math.max(0, Math.min(23, Math.floor((90 - (v.pitch + b * half * 0.45)) / 180 * 24)));
        sum += l[y * 48 + x]; n++;
      }
      // the whole picture's own average is what its render was exposed for: only the difference from it is eased
      let all = 0; for (let i = 6 * 48; i < 18 * 48; i++) all += l[i]; all /= 12 * 48;
      want = Math.max(0.9, Math.min(1.16, Math.pow((all + 0.05) / (sum / n + 0.05), 0.35)));
    }
    this.expo += (want - this.expo) * Math.min(1, dt / 900);
  }

  // a sharper copy of the picture coming up may have arrived since it was asked for: it takes its place, as long as
  // that cannot be seen yet
  private better(base: string) {
    const t = this.nxt?.tex?.size === '1k' && this.mixv < 0.25 ? this.live.get(fileOf(base, '4k')) : undefined; if (t) this.nxt!.tex = t;
  }

  // let go of every picture that is not on screen or prepared (or a sharper copy of the one on screen, about to be put up)
  private collect() {
    const keep = new Set<Tex | null>([this.cur.tex, this.nxt?.tex ?? null]), now = this.cur.tex;
    for (const [url, t] of this.live) {
      if (keep.has(t) || url === this.warm || (now && url === fileOf(this.cur.url, t.size) && RANK[t.size] > RANK[now.size])) continue;
      this.gl.deleteTexture(t.tex);
      this.live.delete(url); this.texs.delete(url);
    }
    if (this.tileBase !== this.cur.url) this.dropTiles();
  }

  async show(base: string, v: View) {
    const tex = await this.first(base);
    this.cur = { url: base, tex, v: { ...v } };
    this.nxt = null; this.mixv = 0; this.wipe = -2;
    this.setFree(false);
    this.collect();
    this.sharpen();
  }

  // the same view, another picture (dressed or bare) faded in; false when it could not be done now
  async swap(base: string): Promise<boolean> {
    await this.settled();
    if (this.busy) return false;
    this.busy = true;
    try {
      const tex = await this.first(base);
      this.dropTiles();
      this.nxt = { url: base, tex, v: this.cur.v };
      await this.tween(reducedMotion() ? 200 : 550, (t) => { this.mixv = t; });
      this.cur = { url: base, tex, v: this.cur.v };
      return true;
    } catch { return false; } finally {
      this.nxt = null; this.mixv = 0; this.busy = false;
      this.collect();
      this.sharpen();
    }
  }

  // two renders of one view side by side, a line between them (set .wipe, -1 to 1, to move it). compare(null) ends
  // it, keeping the picture on the side given
  async compare(base: string | null, keep: 'left' | 'right' = 'left'): Promise<boolean> {
    if (base === null) {
      if (this.wipe > -1.5 && this.nxt && keep === 'right') this.cur = { url: this.nxt.url, tex: this.nxt.tex, v: this.cur.v };
      this.wipe = -2; this.nxt = null; this.mixv = 0;
      this.collect(); this.sharpen();
      return true;
    }
    await this.settled();
    if (this.busy) return false;
    try {
      const url = this.cur.url;
      // both at the same sharpness: the 8192 copies where this screen takes them
      const tex = await this.load(base, this.big ? '8k' : '4k').catch(() => this.first(base));
      if (this.busy || this.cur.url !== url) return false;
      this.dropTiles();
      this.nxt = { url: base, tex, v: this.cur.v }; this.mixv = 1; this.wipe = 0;
      return true;
    } catch { return false; }
  }
  get comparing() { return this.wipe > -1.5; }

  // a sharper copy of the view shown, once the view is still: put up in bands, then faded in over the one there
  private async sharpen() {
    if (this.sharpening || !this.cur.tex) return;
    // the 8192 copy (4 MB; the 4096 one 1.2 MB) on computers that take it, after the 4096 one is up, unless the
    // connection is crawling (2026-12-04: was over a fast connection only)
    const top: Size = this.big && net() !== 'crawl' ? '8k' : '4k';
    if (RANK[this.cur.tex.size] >= RANK[top]) return;
    const url = this.cur.url, since = performance.now();
    let failed = false; this.sharpening = true;
    try {
      while (!this.disposed && this.cur.url === url && this.cur.tex && RANK[this.cur.tex.size] < RANK[top] && !(top === '8k' && net() === 'crawl')) {
        const size: Size = this.cur.tex.size === '1k' ? '4k' : '8k';
        // the 8192 one only where the screen shows enough of it (SHARPEN_FROM)
        if (size === '8k' && this.density() < SHARPEN_FROM) { while (!this.disposed && this.cur.url === url && this.density() < SHARPEN_FROM) await wait(400); if (this.disposed || this.cur.url !== url) return; }
        // over a slower connection, only once the room has been stayed in (4 MB for a room passed through would hold
        // up the next one)
        if (size === '8k' && net() !== 'fast') { while (!this.disposed && this.cur.url === url && performance.now() - since < STAY_MS) await wait(300); if (this.disposed || this.cur.url !== url) return; }
        while (!this.disposed && (this.busy || this.comparing || (size === '8k' && this.drag)) && this.cur.url === url) await wait(150);
        if (this.disposed || this.cur.url !== url) return;
        const tex = await this.load(url, size);
        while (!this.disposed && (this.busy || this.comparing || (size === '8k' && this.drag)) && this.cur.url === url) await wait(120);
        if (this.disposed || this.cur.url !== url) return;
        this.busy = this.fading = true;
        this.nxt = { url, tex, v: this.cur.v };
        try { await this.tween(320, (t) => { this.mixv = t; }); this.cur.tex = tex; } finally { this.nxt = null; this.mixv = 0; this.busy = this.fading = false; }
        this.collect();
      }
    } catch { failed = true; } finally {
      this.sharpening = false;
      if (!this.disposed) this.collect();
      // the view may have moved on while this one was sharpening
      if (!this.disposed && this.cur.url !== url) this.sharpen();
      // it keeps the picture it has, and tries again in a while
      else if (failed) setTimeout(() => { if (!this.disposed && this.cur.url === url) this.sharpen(); }, 6000);
    }
  }

  // ---------------- the 12288 tiles ----------------
  private dropTiles() {
    for (const t of this.tiles) if (t.tex) this.gl.deleteTexture(t.tex);
    this.tiles = []; this.tileBase = null;
  }
  // pixels of screen to a degree of picture at the middle of the view
  private density() { return (this.canvas.width / 2) / Math.tan(this.cur.v.fov * D2R / 2) * D2R; }
  private async refine() {
    if (this.tileBusy || !this.tileMax || !this.detail || this.busy || this.drag || this.comparing || this.go) return;
    const base = this.cur.url, root = this.cur.tex?.size === '8k' ? this.detail(base) : null;
    if (!root || this.density() < DETAIL_FROM || performance.now() - this.still < 350) return;
    if (this.tileBase !== base) { this.dropTiles(); this.tileBase = base; }
    // the tiles nearest the middle of the view, nearest first
    const v = this.cur.v, cu = wrap(v.yaw) / 360, cv = (90 - v.pitch) / 180;
    const want: { key: string; rect: Tile['rect']; d: number }[] = [];
    for (let r = 0; r < TILES.rows; r++) for (let c = 0; c < TILES.cols; c++) {
      const u0 = c / TILES.cols, v0 = r / TILES.rows, w = 1 / TILES.cols, h = 1 / TILES.rows;
      let du = Math.abs(cu - (u0 + w / 2)); du = Math.max(0, Math.min(du, 1 - du) - w / 2);
      const dv = Math.max(0, Math.abs(cv - (v0 + h / 2)) - h / 2);
      want.push({ key: `${root}-${c}${r}.jpg`, rect: [u0, v0, TILES.cols, TILES.rows], d: Math.hypot(du * 2, dv) });
    }
    want.sort((a, b) => a.d - b.d);
    const reach = (v.fov / 360) * 1.1;
    const need = want.filter((w) => w.d < reach).slice(0, this.tileMax);
    const now = performance.now();
    for (const t of this.tiles) if (need.some((n) => n.key === t.key)) t.used = now;
    const miss = need.find((n) => !this.tiles.some((t) => t.key === n.key));
    if (!miss) return;
    this.tileBusy = true;
    try {
      const img = await unpack(await jpeg(miss.key), { how: BITMAP });
      const tex = await this.upload(img);
      if (this.disposed || this.tileBase !== base) { this.gl.deleteTexture(tex); return; }
      if (this.tiles.length >= this.tileMax) {
        const old = this.tiles.reduce((a, b) => (a.used < b.used ? a : b));
        if (old.tex) this.gl.deleteTexture(old.tex);
        this.tiles = this.tiles.filter((t) => t !== old);
      }
      this.tiles.push({ key: miss.key, tex, rect: miss.rect, used: performance.now() });
    } catch { this.tileMax = 0; /* no tiles for this tour */ } finally { this.tileBusy = false; }
  }

  // turn the camera to face a doorway (the first part of a walk, and where a filmed walk starts from)
  turn(to: { yaw: number; pitch: number; fov?: number; arch?: number }, minMs = 0) {
    const a = this.cur.v, y0 = a.yaw, p0 = a.pitch, f0 = a.fov, f1 = to.fov ?? Math.min(f0, 70);
    const dy = shortest(y0, to.yaw), dp = to.pitch - p0;
    const k0 = a.arch ?? 0, k1 = to.arch ?? k0;
    const far = Math.abs(dy) + Math.abs(dp) + Math.abs(f1 - f0) * 0.5 + Math.abs(k1 - k0) * 8;
    if (far < 0.4) return Promise.resolve();
    const ms = reducedMotion() ? 0 : Math.max(minMs, Math.min(1100, 260 + Math.abs(dy) * 4.5 + Math.abs(dp) * 6 + Math.abs(f1 - f0) * 12));
    this.vel = { yaw: 0, pitch: 0 };
    return this.tween(ms, (t) => { const e = ease(t); a.yaw = wrap(y0 + dy * e); a.pitch = p0 + dp * e; a.fov = f0 + (f1 - f0) * e; a.arch = k0 + (k1 - k0) * e; });
  }

  // a sharpened picture fading in is let finish (a third of a second) rather than refusing what comes next
  async settled() { while (this.fading && !this.disposed) await nextFrame(); }
  // only the picture fading sharper, nothing that the view must wait for
  get moving() { return this.busy && !this.fading; }

  // walk to another stop. With `move` (the two cameras are joined) the eye travels there: turn to face the way,
  // go, and settle on the arrival view. Without it the view turns to the doorway and fades into the next room.
  // waiting() is called when the next picture is not on the card yet (the marker shows it is coming; the turn
  // starts anyway and the walk follows as soon as it is). False if a move was already under way; throws if the
  // picture cannot be loaded.
  async walk(base: string, door: { yaw: number; pitch: number }, arrive: View, opts: { move?: Move; midway?: () => void; waiting?: () => void } = {}) {
    await this.settled();
    if (this.busy) return false;
    this.busy = true;
    if (this.comparing) { this.wipe = -2; this.nxt = null; this.mixv = 0; }
    try {
      const next = this.first(base);
      let ready = false;
      next.then(() => { ready = true; }, () => {});
      if (!this.isReady(base)) opts.waiting?.();
      const a = this.cur.v, move = opts.move, calm = reducedMotion();
      this.dropTiles();
      if (calm) {
        // no motion: one picture fades into the other
        const tex = await next;
        this.nxt = { url: base, tex, v: { ...arrive } };
        opts.midway?.();
        await this.tween(450, (t) => { this.mixv = t; });
      } else if (move) {
        // face the way, looking ahead (a level camera: the floor then streams straight towards you)
        await this.turn({ yaw: move.yaw, pitch: door.pitch, fov: Math.min(a.fov, 82), arch: 0 });
        const tex = await next;
        if (!ready) await nextFrame();
        // the arrival view, in this picture's frame, and the walk's time from its length
        const yawB = arrive.yaw, y0 = a.yaw, dy = shortest(y0, yawB - move.turn), p0 = a.pitch, f0 = a.fov, k1 = arrive.arch ?? 0;
        this.nxt = { url: base, tex, v: { ...arrive } };
        this.go = { p: 0, dp: 0, move, yawB };
        opts.midway?.();
        const ms = Math.max(900, Math.min(1900, 520 + move.d * 300 + Math.abs(dy) * 3));
        let last = 0;
        await this.tween(ms, (t) => {
          this.better(base); const p = ease(t), g = this.go!;
          g.dp = p - last; last = p; g.p = p;
          // the turn to the arrival view, the level camera easing into the framed one, come in the second half
          const late = smoothstep(0.45, 1, t);
          a.yaw = wrap(y0 + dy * late); a.pitch = p0 + (arrive.pitch - p0) * late; a.arch = k1 * late;
          // the lens opens a little in mid-stride
          a.fov = (f0 + (arrive.fov - f0) * smoothstep(0.2, 1, t)) * (1 + 0.05 * Math.sin(Math.PI * t));
          this.mixv = smoothstep(0.3, 0.74, p);
        });
      } else {
        await this.turn(door);
        const tex = await next;
        if (!ready) await nextFrame();
        this.nxt = { url: base, tex, v: { yaw: arrive.yaw, pitch: arrive.pitch, fov: Math.min(FOV.max, arrive.fov * 1.32), arch: arrive.arch } };
        opts.midway?.();
        const fa = a.fov, b = this.nxt.v;
        await this.tween(1150, (t) => {
          // a soft start into the doorway, the next room settling as it comes up
          this.better(base);
          a.fov = fa * (1 - 0.55 * easeOut(Math.min(1, t * 1.15)) * Math.min(1, t * 4));
          this.mixv = smoothstep(0.18, 0.78, t);
          b.fov = Math.min(FOV.max, arrive.fov * (1.32 - 0.32 * easeOut(t)));
        });
      }
      this.cur = { url: base, tex: this.nxt!.tex, v: { ...arrive } };
      this.setFree(false);
      return true;
    } finally {
      this.go = null; this.nxt = null; this.mixv = 0; this.busy = false;
      this.collect();
      this.sharpen();
    }
  }

  tween(ms: number, f: (t: number) => void) {
    return new Promise<void>((res) => {
      const t0 = performance.now();
      const step = () => {
        if (this.disposed) { res(); return; }
        const t = ms <= 0 ? 1 : Math.min(1, (performance.now() - t0) / ms); f(t); if (t < 1) requestAnimationFrame(step); else res();
      };
      step();
    });
  }

  // turn to look at something in this room (a way on out of sight), keeping the width of the view
  async face(yaw: number, pitch: number) {
    await this.settled();
    if (this.busy || this.disposed) return;
    this.idle = performance.now(); this.vel = { yaw: 0, pitch: 0 };
    const v = this.cur.v;
    this.busy = true;
    return this.turn({ yaw, pitch, fov: v.fov, arch: v.arch }).finally(() => { this.busy = false; this.idle = performance.now(); });
  }

  // ---------------- looking around ----------------
  setFree(f: boolean) { if (this.free !== f) { this.free = f; this.onFree?.(f); } }
  pointerDown(x: number, y: number) {
    this.idle = performance.now();
    if (this.moving) return;
    this.drag = { x, y, t: performance.now() }; this.vel = { yaw: 0, pitch: 0 };
  }
  // from the framed picture to looking around: the lens shift eases out
  letGo() {
    if (this.free) return;
    this.setFree(true);
    const v = this.cur.v, k0 = v.arch ?? 0;
    if (k0 > 0) this.tween(300, (t) => { v.arch = k0 * (1 - t); });
  }
  pointerMove(x: number, y: number) {
    if (!this.drag || this.pinch) return;
    this.idle = performance.now();
    // a click is not a drag: the framed view is kept until the pointer has really moved
    if (!this.free && Math.hypot(x - this.drag.x, y - this.drag.y) < 4) return;
    this.letGo();
    const v = this.cur.v, k = v.fov / this.canvas.clientWidth;
    const dyaw = -(x - this.drag.x) * k, dpitch = (y - this.drag.y) * k;
    v.yaw = wrap(v.yaw + dyaw); v.pitch = Math.max(-80, Math.min(80, v.pitch + dpitch));
    const dt = Math.max(8, performance.now() - this.drag.t);
    this.vel = { yaw: (dyaw / dt) * 16, pitch: (dpitch / dt) * 16 };
    this.drag = { x, y, t: performance.now() };
  }
  pointerUp() { this.drag = null; }
  zoom(delta: number) {
    this.idle = performance.now();
    if (this.moving) return;
    this.letGo(); const v = this.cur.v; v.fov = Math.max(FOV.min, Math.min(FOV.max, v.fov * Math.exp(delta * 0.001)));
  }
  // two fingers: the distance between them when they came down, and now
  pinchStart(d: number) { this.pinch = { d, fov: this.cur.v.fov }; this.drag = null; this.vel = { yaw: 0, pitch: 0 }; this.letGo(); }
  pinchMove(d: number) {
    if (!this.pinch || this.moving) return;
    this.idle = performance.now();
    this.cur.v.fov = Math.max(FOV.min, Math.min(FOV.max, this.pinch.fov * this.pinch.d / Math.max(1, d)));
  }
  pinchEnd() { this.pinch = null; }
  // ease to another field of view (a double click), or turn by a step (the arrow keys)
  zoomTo(fov: number) {
    if (this.moving) return;
    this.idle = performance.now(); this.letGo();
    const v = this.cur.v, f0 = v.fov;
    this.tween(380, (t) => { v.fov = f0 + (fov - f0) * easeOut(t); });
  }
  nudge(dyaw: number, dpitch: number) {
    if (this.moving) return;
    this.idle = performance.now(); this.letGo();
    this.vel = { yaw: this.vel.yaw * 0.5 + dyaw, pitch: this.vel.pitch * 0.5 + dpitch };
  }

  // the direction (yaw, pitch) seen at a point of the canvas, in CSS pixels
  pick(x: number, y: number): { yaw: number; pitch: number } {
    const v = this.cur.v, W = this.canvas.clientWidth, H = this.canvas.clientHeight, aspect = W / H;
    const [yw, p, sh] = lens(v), tz = Math.tan(v.fov * D2R / 2), pan = this.fx ? bend(v) : 0;
    const sx = (x / W * 2 - 1) * tz, sy = (1 - y / H * 2) * tz / aspect + sh;
    let q = [sx, sy, 1];
    if (pan > 0) {
      const l = Math.max(Math.hypot(sx, sy), 1e-5), a = 2 * Math.tan(Math.atan(tz) / 2) / tz;
      const th = Math.atan(l) * (1 - pan) + 2 * Math.atan(l * a / 2) * pan;
      q = [sx / l * Math.sin(th), sy / l * Math.sin(th), Math.cos(th)];
    }
    const f = [Math.sin(yw) * Math.cos(p), Math.sin(p), Math.cos(yw) * Math.cos(p)];
    const r = [Math.cos(yw), 0, -Math.sin(yw)];
    const u = [-Math.sin(p) * Math.sin(yw), Math.cos(p), -Math.sin(p) * Math.cos(yw)];
    const d = [0, 1, 2].map((i) => f[i] * q[2] + r[i] * q[0] + u[i] * q[1]);
    const n = Math.hypot(d[0], d[1], d[2]);
    return { yaw: wrap(Math.atan2(d[0], d[2]) / D2R), pitch: Math.asin(d[1] / n) / D2R };
  }

  // ---------------- drawing ----------------
  frame(dt = 1000 / 60) {
    const gl = this.gl, c = this.canvas, now = performance.now();
    const k = dt / (1000 / 60); // this frame in sixtieths of a second
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    const w = Math.round(c.clientWidth * dpr), h = Math.round(c.clientHeight * dpr);
    if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    const v = this.cur.v;
    // a glide after letting go
    if (!this.drag && !this.moving && Math.abs(this.vel.yaw) + Math.abs(this.vel.pitch) > 0.001) {
      v.yaw = wrap(v.yaw + this.vel.yaw * k); v.pitch = Math.max(-80, Math.min(80, v.pitch + this.vel.pitch * k));
      const damp = Math.pow(0.92, k);
      this.vel.yaw *= damp; this.vel.pitch *= damp;
    }
    if (v.yaw !== this.last.yaw || v.pitch !== this.last.pitch || v.fov !== this.last.fov) { this.still = now; this.last = { yaw: v.yaw, pitch: v.pitch, fov: v.fov }; }
    // during the guided tour the view pans slowly round the room while it holds there (it does not count as moving)
    if (this.drift && !this.drag && !this.pinch && !this.busy && !this.comparing && !reducedMotion()) {
      v.yaw = wrap(v.yaw + 0.05 * k * Math.min(1, (now - this.still) / 1500)); this.last.yaw = v.yaw;
    }
    if (!this.cur.tex) { gl.clearColor(0.05, 0.06, 0.07, 1); gl.clear(gl.COLOR_BUFFER_BIT); return; }
    this.meter(dt);
    // nothing changed since the last frame: leave it on the screen as it is
    const key = [w, h, v.yaw, v.pitch, v.fov, v.arch ?? 0, this.mixv, this.wipe, this.fade, this.expo.toFixed(4), this.go ? this.go.p : -1, this.moving ? 1 : 0].join(',');
    if (key === this.drawn && this.drawnTex[0] === this.cur.tex && this.drawnTex[1] === (this.nxt?.tex ?? null) && this.drawnSpots === this.spots) return;
    this.drawn = key; this.drawnTex = [this.cur.tex, this.nxt?.tex ?? null]; this.drawnSpots = this.spots;
    perf.draws++; perf.size = this.cur.tex.size;
    gl.viewport(0, 0, w, h);
    gl.useProgram(this.prog);
    const aspect = w / h;
    const cam = (vv: View) => { const [y, p, sh] = lens(vv); return [y, p, Math.tan(Math.min(vv.fov, 170) * D2R / 2), sh] as const; };
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.cur.tex.tex); gl.uniform1i(this.u.tA, 0);
    const g = this.go;
    if (g && this.nxt?.tex) {
      // the eye between the two cameras: the same view expressed in each picture's own frame
      const m = g.move, T = [Math.sin(m.yaw * D2R) * m.d, Math.cos(m.yaw * D2R) * m.d], k = m.turn * D2R;
      const rb = (x: number, z: number): [number, number] => [x * Math.cos(k) + z * Math.sin(k), -x * Math.sin(k) + z * Math.cos(k)];
      const ca = cam(v), eB = rb(T[0] * (g.p - 1), T[1] * (g.p - 1)), sB = rb(T[0] * g.dp, T[1] * g.dp);
      const bx = m.box ?? [m.d + 3.2, 3.2, 3, 3], ceil = m.ceil ?? CEIL, shutter = 0.9;
      gl.uniform4f(this.u.cA, ...ca);
      gl.uniform4f(this.u.cB, ca[0] + k, ca[1], ca[2], ca[3]);
      gl.uniform3f(this.u.oA, T[0] * g.p, 0, T[1] * g.p); gl.uniform3f(this.u.oB, eB[0], 0, eB[1]);
      gl.uniform3f(this.u.mA, T[0] * g.dp * shutter, 0, T[1] * g.dp * shutter); gl.uniform3f(this.u.mB, sB[0] * shutter, 0, sB[1] * shutter);
      gl.uniform2f(this.u.wA, m.yaw * D2R, 0); gl.uniform2f(this.u.wB, m.yaw * D2R + k, m.d);
      gl.uniform4f(this.u.box, bx[0], bx[1], bx[2], bx[3]); gl.uniform1f(this.u.ceilh, ceil);
      gl.uniform1f(this.u.walking, 1); gl.uniform1i(this.u.taps, this.big ? 3 : 2);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.nxt.tex.tex); gl.uniform1i(this.u.tB, 1);
    } else {
      gl.uniform4f(this.u.cA, ...cam(v));
      gl.uniform1f(this.u.walking, 0); gl.uniform1i(this.u.taps, 1);
      if (this.nxt?.tex) {
        gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.nxt.tex.tex); gl.uniform1i(this.u.tB, 1);
        gl.uniform4f(this.u.cB, ...cam(this.nxt.v));
      } else { gl.uniform1i(this.u.tB, 0); gl.uniform4f(this.u.cB, 0, 0, 1, 0); }
    }
    // the detail tiles of this view (none while anything else is going on)
    const tiles = !g && !this.nxt && this.tileBase === this.cur.url ? this.tiles : [];
    for (let i = 0; i < 4; i++) {
      const t = tiles[i];
      gl.activeTexture(gl.TEXTURE2 + i); gl.bindTexture(gl.TEXTURE_2D, t?.tex ?? this.cur.tex.tex); gl.uniform1i(this.u['t' + i], 2 + i);
      if (t?.tex) gl.uniform4f(this.u['r' + i], ...t.rect); else gl.uniform4f(this.u['r' + i], 0, 0, 0, 0);
    }
    gl.uniform1f(this.u.gut, TILES.gutter / (TILES.size + 2 * TILES.gutter));
    gl.uniform2f(this.u.ss, this.cur.tex.size === '8k' ? 1 : 0, this.nxt?.tex?.size === '8k' ? 1 : 0);
    gl.uniform1f(this.u.aspect, aspect);
    gl.uniform1f(this.u.mixv, this.nxt ? this.mixv : 0);
    gl.uniform1f(this.u.wipe, this.nxt ? this.wipe : -2);
    gl.uniform1f(this.u.fade, this.fade);
    gl.uniform1f(this.u.pan, this.fx && !g ? bend(v) : 0);
    gl.uniform1f(this.u.expo, this.fx ? this.expo : 1);
    gl.uniform1f(this.u.grain, this.fx ? 0.022 : 0);
    gl.uniform1f(this.u.time, 0);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    this.placeSpots(v, aspect);
  }

  // the link markers: projected with the same camera as the picture, hidden behind the viewer and while walking.
  // A marker with a distance is a ring on the floor, drawn as the circle it is seen as from here (wider than tall,
  // smaller with distance); its name stands above it. Names that would overlap on screen are stacked.
  placeSpots(v: View, aspect: number) {
    const W = this.canvas.clientWidth, H = this.canvas.clientHeight;
    const [y, p, sh] = lens(v), tz = Math.tan(v.fov * D2R / 2), pan = this.fx && !this.go ? bend(v) : 0;
    const f = [Math.sin(y) * Math.cos(p), Math.sin(p), Math.cos(y) * Math.cos(p)];
    const r = [Math.cos(y), 0, -Math.sin(y)];
    const u = [-Math.sin(p) * Math.sin(y), Math.cos(p), -Math.sin(p) * Math.cos(y)];
    const moving = this.moving;
    const a = 2 * Math.tan(Math.atan(tz) / 2) / tz;
    const placed = this.spots.map((s) => {
      const sy = s.yaw * D2R, drop = s.drop ?? 1, sp = (s.d ? -Math.atan2(drop, s.d) : s.pitch * D2R);
      const d = [Math.sin(sy) * Math.cos(sp), Math.sin(sp), Math.cos(sy) * Math.cos(sp)];
      const z = d[0] * f[0] + d[1] * f[1] + d[2] * f[2];
      let qx = d[0] * r[0] + d[1] * r[1] + d[2] * r[2], qy = d[0] * u[0] + d[1] * u[1] + d[2] * u[2];
      if (pan > 0 && z > -0.5) {
        // the bent lens, the other way: the angle off the axis back to a distance on the screen
        const th = Math.atan2(Math.hypot(qx, qy), z);
        let l = Math.tan(Math.min(th, 1.45));
        for (let i = 0; i < 6; i++) {
          const gth = Math.atan(l) * (1 - pan) + 2 * Math.atan(l * a / 2) * pan - th;
          const dg = (1 - pan) / (1 + l * l) + pan * a / (1 + l * l * a * a / 4);
          l -= gth / dg;
        }
        const n = Math.max(Math.hypot(qx, qy), 1e-6); qx = qx / n * l; qy = qy / n * l;
      } else { qx /= z; qy /= z; }
      const x = qx / tz, yy = (qy - sh) / (tz / aspect);
      const on = z > 0.15 && Math.abs(x) < 1.08 && yy > -1.15 && yy < 1.05 && (!moving || s.el.classList.contains('loading'));
      // the ring: 0.42 of a camera height across the floor, seen from sqrt(d2 + drop2) away and at its slope
      const far = s.d ? Math.hypot(s.d, drop) : 0;
      const rw = s.d ? Math.max(9, Math.min(120, (0.42 / far) / tz * (W / 2))) : 0;
      return { s, on, px: ((x + 1) / 2) * W, py: ((1 - yy) / 2) * H, w: s.w ?? 120, rw, sq: s.d ? Math.max(0.2, Math.min(0.95, drop / far)) : 1, ty: 0 };
    });
    // the ways on out of sight, at the side of the shorter turn towards them (not those only above or below the view,
    // and none while walking)
    const edges: Edge[] = [];
    if (!moving && this.cur.tex) for (const q of placed) {
      const s = q.s; if (s.edge === undefined || q.on) continue;
      const turn = shortest(v.yaw, s.yaw);
      if (Math.abs(turn) < v.fov * 0.42) continue;
      const mp = s.d ? -Math.atan2(s.drop ?? 1, s.d) / D2R : s.pitch;
      edges.push({ key: s.edge, side: turn < 0 ? -1 : 1, turn: Math.abs(turn), yaw: s.yaw, pitch: Math.max(mp - 12, Math.min(mp + 22, v.pitch)) });
    }
    const ek = edges.map((x) => x.key + (x.side > 0 ? 'r' : 'l')).join();
    if (ek !== this.edgesKey) { this.edgesKey = ek; this.onEdges?.(edges); }
    // names side by side that would overlap: the one further right steps up
    const shown = placed.filter((q) => q.on).sort((a2, b2) => a2.px - b2.px);
    for (let i = 0; i < shown.length; i++) {
      const A = shown[i];
      for (let j = 0; j < i; j++) {
        const B = shown[j];
        if (Math.abs(A.px - B.px) < (A.w + B.w) / 2 + 8 && Math.abs((A.py + A.ty) - (B.py + B.ty)) < 34) { A.ty = (B.py + B.ty) - 34 - A.py; j = -1; }
      }
    }
    for (const q of placed) {
      const el = q.s.el; if (!el) continue;
      const t = `translate(${q.px.toFixed(1)}px, ${q.py.toFixed(1)}px)`;
      if (el.style.transform !== t) el.style.transform = t;
      const op = q.on ? '1' : '0';
      if (el.style.opacity !== op) { el.style.opacity = op; el.style.pointerEvents = q.on ? 'auto' : 'none'; }
      const rw = q.rw.toFixed(1) + 'px', sq = q.sq.toFixed(3), ty = q.ty.toFixed(1) + 'px';
      if (el.style.getPropertyValue('--rw') !== rw) el.style.setProperty('--rw', rw);
      if (el.style.getPropertyValue('--sq') !== sq) el.style.setProperty('--sq', sq);
      if (el.style.getPropertyValue('--ty') !== ty) el.style.setProperty('--ty', ty);
    }
  }
}

function smoothstep(a: number, b: number, x: number) { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); }
