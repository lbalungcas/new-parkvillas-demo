// What lives in the tower picture: its clouds drift and pass behind the tower, cars go along the avenue, lamps twinkle
// far off. A canvas over the picture draws that and nothing else: wherever something is built, and whenever nothing
// drifts, the picture itself is seen, so a film can take over from it. Its small files come from studio/tools/49-sky.py.
import { MEDIA } from '../config';
import lampsJson from '../data/lamps.json';
import { SMALL_DEVICE } from '../pano/device';
import { grab } from '../pano/net';
import { unpack } from '../pano/unpack';

const W = 2731, H = 1536, SKY = 650, CUT = [1216, 160, 300, 490];   // pixels of the tower picture, as in 49-sky.py
const SWAY = 78, TURN = 130;        // the clouds drift this many pixels to one side and back, in this many seconds
// the avenue at the right: towards us, and away
const ROAD: [number, number][][] = [
  [[2594, 916], [2578, 940], [2566, 962], [2556, 984], [2551, 1010], [2549, 1040], [2546, 1072], [2544, 1104], [2539, 1142], [2536, 1166], [2538, 1192], [2542, 1218], [2547, 1246], [2551, 1270], [2550, 1292], [2544, 1316], [2535, 1336], [2518, 1351], [2494, 1364]],
  [[2551, 1352], [2555, 1326], [2557, 1298], [2557, 1270], [2553, 1244], [2547, 1214], [2543, 1188], [2541, 1162], [2546, 1132], [2551, 1104], [2553, 1072], [2556, 1040], [2559, 1010], [2566, 984], [2577, 962], [2587, 940], [2599, 916]]
];
const HIDDEN = [1041, 1062];        // the footbridge over it
const WHITE = [1, 0.88, 0.66], RED = [1, 0.12, 0.07], WARM = [1, 0.84, 0.58];

const sky = {
  vert: `#version 300 es
in vec2 p; out vec2 u;
void main() { u = p * vec2(${W}., ${SKY}.); gl_Position = vec4(p.x * 2. - 1., 1. - 2. * p.y * ${(SKY / H).toFixed(6)}, 0., 1.); }`,
  frag: `#version 300 es
precision highp float; in vec2 u; out vec4 o;
uniform sampler2D day, eve, loose, cut; uniform float mixed, seen, drift, time;
float hash(vec2 p) { p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + 1.), f.x), f.y) - .5; }
void main() {
  vec2 size = vec2(${W}., ${SKY}.), c = (u - vec2(${CUT[0]}., ${CUT[1]}.)) / vec2(${CUT[2]}., ${CUT[3]}.);
  float free = texture(loose, u / size).r, tower = c.x > 0. && c.x < 1. && c.y > 0. ? texture(cut, c).r : 0.;
  // the higher a cloud stands, the faster it goes; and its shape changes slowly
  vec2 d = drift * (1. - .8 * u.y / size.y) * vec2(1., -.05) + 9. * vec2(noise(u * .006 + time * .035), noise(u * .006 + 40. - time * .03));
  vec2 s = (u - d * free) / size;
  float a = seen * (1. - tower) * smoothstep(0., .05, free);
  o = vec4(mix(texture(day, s).rgb, texture(eve, s).rgb, mixed) * a, a);
}`
};
// lights: added to the picture, a soft round spot each
const light = {
  vert: `#version 300 es
in vec4 a; in vec3 c; uniform float scale; out vec3 k;
void main() { float s = a.z * scale; gl_PointSize = max(s, 3.); k = c * a.w * min(1., s * s / 9.); gl_Position = vec4(a.x / ${W}. * 2. - 1., 1. - a.y / ${H}. * 2., 0., 1.); }`,
  frag: `#version 300 es
precision mediump float; in vec3 k; out vec4 o;
void main() { float r = length(gl_PointCoord - .5) * 2.; o = vec4(k * max(0., exp(-r * r * 4.5) - .011), 0.); }`
};

const lamps = lampsJson as [number, number, number][];

// set: on, or back to the picture as it is; hold: stay as it is for now (a window lies over it)
export interface Living { set(on: boolean, evening: number, hold: boolean): void; size(width: number): void; stop(): void }

export async function living(canvas: HTMLCanvasElement, evening: 'l' | 'xl'): Promise<Living | null> {
  const gl = canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, powerPreference: 'low-power', failIfMajorPerformanceCaveat: true });
  if (!gl) return null;
  const par = gl.getExtension('KHR_parallel_shader_compile');
  const program = (s: { vert: string; frag: string }) => {
    const p = gl.createProgram()!;
    for (const [type, src] of [[gl.VERTEX_SHADER, s.vert], [gl.FRAGMENT_SHADER, s.frag]] as const) { const q = gl.createShader(type)!; gl.shaderSource(q, src); gl.compileShader(q); gl.attachShader(p, q); gl.deleteShader(q); }
    gl.linkProgram(p); return p;
  };
  const S = program(sky), L = program(light);
  // (the graphics card makes them in its own time: asked sooner, it would hold up the page)
  if (par) while (![S, L].every((p) => gl.getProgramParameter(p, par.COMPLETION_STATUS_KHR))) { if (!canvas.isConnected || gl.isContextLost()) return null; await new Promise((r) => requestAnimationFrame(r)); }
  if (![S, L].every((p) => gl.getProgramParameter(p, gl.LINK_STATUS))) return null;
  const u = Object.fromEntries(['day', 'eve', 'loose', 'cut', 'mixed', 'seen', 'drift', 'time'].map((n) => [n, gl.getUniformLocation(S, n)])), scale = gl.getUniformLocation(L, 'scale');
  const texture = (src: TexImageSource) => {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    return t;
  };
  const picture = async (n: string) => unpack(await grab(`${MEDIA}tower/${n}.webp`, 'image'));
  // only the sky of the large picture is taken to the graphics card
  const FULL = { l: [3470, 1952], xl: [5440, 3060] }, above = async (n: string, z: 'l' | 'xl') => unpack(await grab(`${MEDIA}tower/${n}-${z}.webp`, 'image'), { cut: [0, 0, FULL[z][0], Math.round(FULL[z][1] * SKY / H)], ready: true });
  let gone = false, lost = false;
  // the sky of the picture with the part the tower hides filled in (if it does not come, the picture simply stays still)
  const skies: { day?: WebGLTexture; eve?: WebGLTexture } = {}, asked = new Set<string>();
  const load = async (k: 'day' | 'eve') => {
    if (asked.has(k)) return; asked.add(k);
    try {
      const n = k === 'day' ? 'day' : 'dusk', [big, back] = await Promise.all([above(n, k === 'day' ? 'l' : evening), picture(`sky-back-${n}`)]); if (gone) return;
      const c = document.createElement('canvas'), z = (SMALL_DEVICE ? 1366 : Math.max(2048, Math.min(W, canvas.width))) / W, x = c.getContext('2d')!;
      c.width = Math.round(W * z); c.height = Math.round(SKY * z); x.imageSmoothingQuality = 'high';
      x.drawImage(big, 0, 0, c.width, c.height); x.drawImage(back, CUT[0] * z, CUT[1] * z, CUT[2] * z, CUT[3] * z);
      big.close(); back.close(); skies[k] = texture(c)!; wake();
    } catch { /* still */ }
  };
  const [free, cut] = await Promise.all([picture('sky-free'), picture('sky-cut')]); if (canvas.isConnected === false) return null;
  const tFree = texture(free), tCut = texture(cut); free.close(); cut.close();
  const quad = gl.createVertexArray(), dots = gl.createVertexArray(), qb = gl.createBuffer(), db = gl.createBuffer();
  gl.bindVertexArray(quad); gl.bindBuffer(gl.ARRAY_BUFFER, qb); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  const ap = gl.getAttribLocation(S, 'p'); gl.enableVertexAttribArray(ap); gl.vertexAttribPointer(ap, 2, gl.FLOAT, false, 0, 0);
  gl.bindVertexArray(dots); gl.bindBuffer(gl.ARRAY_BUFFER, db);
  for (const [n, size, at] of [['a', 4, 0], ['c', 3, 16]] as const) { const i = gl.getAttribLocation(L, n); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, size, gl.FLOAT, false, 28, at); }
  gl.bindVertexArray(null);

  // ---------------- the lights ----------------
  const roads = ROAD.map((p) => { const l = [0]; for (let i = 1; i < p.length; i++) l.push(l[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); return { p, l, all: l[l.length - 1] }; });
  const near = (y: number) => 0.42 + 1.1 * (y - 915) / 460;            // how large things are there
  const some = (i: number) => { const v = Math.sin(i * 127.1 + 11.7) * 43758.5453; return v - Math.floor(v); };
  const cars = Array.from({ length: 15 }, (_, i) => ({ road: i % 5 < 3 ? 0 : 1, at: (i * 0.618 + some(i) * 0.08) % 1, pace: 0.8 + 0.4 * some(i + 50) }));
  const list = new Float32Array((lamps.length + cars.length * 3) * 7);
  const lights = (t: number, dt: number, k: number) => {
    let n = 0; const put = (x: number, y: number, size: number, b: number, c: readonly number[]) => { const o = n++ * 7; list[o] = x; list[o + 1] = y; list[o + 2] = size; list[o + 3] = b * k; list[o + 4] = c[0]; list[o + 5] = c[1]; list[o + 6] = c[2]; };
    lamps.forEach(([x, y, b], i) => { const w = Math.sin(t * (1.1 + 2.3 * some(i)) + i * 2.4) * Math.sin(t * (0.7 + 1.7 * some(i + 9)) + i); put(x, y, 7, 0.42 * b * Math.max(0, w), WARM); });
    for (const c of cars) {
      const r = roads[c.road], s = c.at * r.all; let i = 1; while (i < r.l.length - 1 && r.l[i] < s) i++;
      const f = (s - r.l[i - 1]) / (r.l[i] - r.l[i - 1]), x = r.p[i - 1][0] + (r.p[i][0] - r.p[i - 1][0]) * f, y = r.p[i - 1][1] + (r.p[i][1] - r.p[i - 1][1]) * f, z = near(y);
      c.at = (c.at + 19 * z * c.pace * dt / r.all) % 1;
      const b = Math.min(1, c.at * 14, (1 - c.at) * 14) * (y > HIDDEN[0] && y < HIDDEN[1] ? 0 : 1), col = c.road ? RED : WHITE, g = 2.1 * z;
      put(x - g, y, 6.4 * z, (c.road ? 0.8 : 1) * b, col); put(x + g, y + 0.4 * z, 6.4 * z, (c.road ? 0.8 : 1) * b, col); put(x, y + (c.road ? 1 : 6) * z, 22 * z, (c.road ? 0.07 : 0.13) * b, col);
    }
    return n;
  };

  // ---------------- a picture thirty times a second, while there is something to see ----------------
  let on = false, hold = false, eve = 1, mixed = 1, seen = 0, ran = 0, last = 0, raf = 0;
  const draw = (now: number) => {
    raf = 0; if (gone || lost) return;
    if (last && now - last < 28) { raf = requestAnimationFrame(draw); return; }
    const dt = hold ? 0 : Math.min(0.1, (now - last) / 1000); last = now;
    const ready = (eve < 0.02 || !!skies.eve) && (eve > 0.98 || !!skies.day), up = on && ready;
    if (on && eve > 0.02) load('eve'); if (on && eve < 0.98) load('day');
    seen = up ? Math.min(1, seen + dt / 2.6) : Math.max(0, seen - dt / 0.62); mixed += Math.max(-dt / 0.7, Math.min(dt / 0.7, eve - mixed)); ran = seen > 0 ? ran + dt : 0;
    gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    if (seen > 0) {
      const e = seen * seen * (3 - 2 * seen);
      gl.disable(gl.BLEND); gl.useProgram(S); gl.bindVertexArray(quad);
      [skies.day ?? skies.eve, skies.eve ?? skies.day, tFree, tCut].forEach((t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t!); });
      ['day', 'eve', 'loose', 'cut'].forEach((n, i) => gl.uniform1i(u[n], i));
      gl.uniform1f(u.mixed, mixed); gl.uniform1f(u.seen, Math.min(1, seen * 4)); gl.uniform1f(u.drift, e * SWAY * Math.sin(ran * 2 * Math.PI / TURN)); gl.uniform1f(u.time, ran);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      if (mixed > 0.05) {
        const n = lights(ran, dt, e * mixed * mixed); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.useProgram(L); gl.uniform1f(scale, canvas.width / W);
        gl.bindVertexArray(dots); gl.bindBuffer(gl.ARRAY_BUFFER, db); gl.bufferData(gl.ARRAY_BUFFER, list, gl.DYNAMIC_DRAW); gl.drawArrays(gl.POINTS, 0, n);
      }
      gl.bindVertexArray(null);
    }
    if (!hold && (up || seen > 0)) raf = requestAnimationFrame(draw); else last = 0;
  };
  const wake = () => { if (!raf && !gone && !lost) raf = requestAnimationFrame(draw); };
  const out = (e: Event) => { e.preventDefault(); lost = true; canvas.style.display = 'none'; };
  canvas.addEventListener('webglcontextlost', out);
  return {
    set(o, e, h) { if (seen === 0) mixed = e; on = o; eve = e; hold = h && o; if (o || seen > 0) wake(); },
    size(w) { const q = Math.round(Math.max(900, Math.min(SMALL_DEVICE ? 1366 : W, w))); if (Math.abs(q - canvas.width) > 8) { canvas.width = q; canvas.height = Math.round(q * H / W); wake(); } },
    stop() { gone = true; cancelAnimationFrame(raf); canvas.removeEventListener('webglcontextlost', out); for (const t of [skies.day, skies.eve, tFree, tCut]) if (t) gl.deleteTexture(t); gl.deleteProgram(S); gl.deleteProgram(L); gl.deleteBuffer(qb); gl.deleteBuffer(db); gl.deleteVertexArray(quad); gl.deleteVertexArray(dots); }
  };
}
