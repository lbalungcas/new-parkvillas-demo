"""The films between two floors: the upper floor comes in from above the picture's top edge and settles over the lower one, whose plan picture falls
away below it (and, backwards, is lifted off it again).   python -I 44-change-mix.py <lower> <upper> <dusk|day> <wide|tall> <plate frames> <out folder> [--sheet out.jpg i,i,i [scale]] [--workers n]
Begins on the lower floor's plan picture and ends on the upper one's, exactly."""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import sys, time, importlib.util
import numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import filmpath as FP
def load(n, f): s = importlib.util.spec_from_file_location(n, HERE + '/' + f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
M = load('mix', '42-film-mix.py'); PP = load('plans', '21-plan-pictures.py'); G, smooth, ROOT = M.G, M.smooth, M.ROOT
STREET = dict(villa=112, deck=22, ground=0, **FP.HEIGHT); CITY = PP.CITY       # metres above the street, as in the pictures of the city below
class Change:
    def __init__(s, lo, hi, when, asp, src, scale=1.0):
        s.f = FP.Plate(hi, asp == 'tall'); s.a = FP.FLOORS[lo]; s.b = FP.FLOORS[hi]; s.src, s.k = src, scale; s.L = G.light(M.HOUR[when]); s.N = round(s.f.secs * M.FPS) + 1; s.W, s.H = round(s.f.W * scale), round(s.f.H * scale); s.tall = asp == 'tall'; s.z = STREET[lo], STREET[hi]
        step = 23 if when == 'dusk' else round((M.HOUR[when] - 12 - 1 / 3) / (6 + 5 / 12) * 23); turn = lambda q: np.ascontiguousarray(np.rot90(q)) if s.tall else q
        s.lo = turn(cv2.cvtColor(cv2.imread(f'{ROOT}public/media/plan/{lo}/l-{step:02d}.webp'), cv2.COLOR_BGR2RGB)).astype(np.float32) / 255; s.lo = cv2.resize(s.lo, (s.W, s.H), interpolation=cv2.INTER_AREA)
        b, ba, _ = PP.layers(f'{ROOT}studio/work/city/{CITY[hi]}', M.HOUR[when], True); b = G.below(b + (1 - ba) * G.backdrop(s.L, *b.shape[:2]), s.L); s.city = cv2.resize(turn(b.astype(np.float32)), (s.W, s.H), interpolation=cv2.INTER_CUBIC)
        yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32); u, v = (xx + .5) / s.W * 2 - 1, (yy + .5) / s.H * 2 - 1; r = np.hypot(v if s.tall else u, (u if s.tall else v) * .8); s.vig = np.clip(r - .45, 0, 1) ** 1.6; m = smooth((1 - np.maximum(abs(u), abs(v))) / .16); s.edge = m.astype(np.float32)
    def off(s, d): return (-d[1], -d[0]) if s.tall else (d[0], -d[1])          # metres of the plan to right and down on the screen
    def lay(s, im, k, d): return cv2.warpAffine(im, np.float32([[k, 0, s.W / 2 * (1 - k) + d[0]], [0, k, s.H / 2 * (1 - k) + d[1]]]), (s.W, s.H), flags=cv2.INTER_AREA if k < .7 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT if im.ndim == 3 else cv2.BORDER_CONSTANT)
    def frame(s, i):
        t = i / (s.N - 1); L = s.L; q = float(FP.smooth(t / .92)); vg = (1 - .32 * s.vig)[..., None]; h0, h1 = s.z; up = (h1 - h0) * q; ppm = s.a['ppm'] + (s.b['ppm'] - s.a['ppm']) * q; c = [a + (b - a) * q for a, b in zip(s.a['c'], s.b['c'])]
        # --- the floor below falls away, the streets with it
        fall = max(6, h1 - h0) * q; ka = ppm * 62 / (62 + fall) / s.a['ppm']; kc = (ppm / (62 + h0 + up)) / (s.b['ppm'] / (62 + h1)); sh = lambda p, per: [v * per * s.k for v in s.off([a - b for a, b in zip(p, c)])]
        city = s.lay(s.city, kc, sh(s.b['c'], ppm * 62 / (62 + h0 + up))); B = G.film(G.glare(city) * vg, L); w = 1 - float(smooth((t - .72) / .24))          # (by then it lies hidden under the floor that arrived)
        if w > 0:
            A = s.lay(s.lo, ka, sh(s.a['c'], ppm * 62 / (62 + fall))); sig = 11 * float(smooth(t / .55)) * s.k; A = A if sig < .4 else cv2.GaussianBlur(A, (0, 0), sig); e = s.lay(s.edge, ka, sh(s.a['c'], ppm * 62 / (62 + fall)))[..., None]; e = 1 - (1 - e) * float(smooth(t / .12)); B = B * (1 - e * w) + A * (1 - .56 * float(smooth(t / .62))) * e * w
        # --- the floor that arrives
        F = G.read(f'{s.src}/plate-{i:03d}.exr'); F = F if F.shape[:2] == (s.H, s.W) else cv2.resize(F, (s.W, s.H), interpolation=cv2.INTER_AREA); a = np.clip(F[..., 3:4], 0, 1); F = np.maximum(F[..., :3], 0); m = cv2.cvtColor(cv2.imread(f'{s.src}/map-{i:03d}.exr', -1), cv2.COLOR_BGRA2RGBA); m = m if m.shape[:2] == (s.H, s.W) else cv2.resize(m, (s.W, s.H), interpolation=cv2.INTER_NEAREST); P, hit = m[..., :3] - 500, m[..., 3] > .5
        o = G.film(G.glare(F) * vg / np.maximum(a, 1e-3), L) * a; al = a[..., 0]
        if 0 < i < s.N - 1:
            h = .25 / (s.N - 1)
            def at(u):
                k = s.f.at(u); d = [P[..., j] - k['C'][j] for j in range(3)]; v = lambda n: sum(x * y for x, y in zip(d, n)); z = np.maximum(v(k['F']), 1); return s.f.W / 2 + k['f'] * v(k['R']) / z, s.f.H / 2 - k['f'] * v(k['U']) / z
            o, al = M.smear(o, al, hit, at(t - h), at(t + h), s.k)
        dark = .42 * (1 - float(smooth((t - .55) / .35)))
        if dark > 0: q = cv2.GaussianBlur(cv2.resize(al, (s.W // 6, s.H // 6), interpolation=cv2.INTER_AREA), (0, 0), 9 * s.k); B = B * (1 - dark * cv2.resize(q, (s.W, s.H)))[..., None]
        o = o + B * (1 - al[..., None]); r = float(smooth((t - .7) / .25)); o = o + (o - cv2.GaussianBlur(o, (0, 0), 1.0 * s.k)) * .35 * float(smooth((t - .1) / .4)) * (1 - r)
        if r > 0: y = G.film(G.glare((F + s.city * (1 - a)) * vg), L); y = y + (y - cv2.GaussianBlur(y, (0, 0), 1.0 * s.k)) * .35; o = o * (1 - r) + y * r
        return np.clip(o * 255 + np.random.default_rng(i).random(o.shape[:2])[..., None] - .5, 0, 255).astype(np.uint8)
_c = None
def start(*a): global _c; cv2.setNumThreads(2); _c = Change(*a)
def job(i): return i, _c.frame(i).tobytes()
if __name__ == '__main__':
    A = sys.argv[1:]; lo, hi, when, asp, src, out = A[:6]; t0 = time.time(); n = int(A[A.index('--workers') + 1]) if '--workers' in A else 4; f = FP.Plate(hi, asp == 'tall'); N = round(f.secs * M.FPS) + 1
    if '--sheet' in A:
        k = A.index('--sheet'); ids = [int(q) for q in A[k + 2].split(',')]; sc = float(A[k + 3]) if len(A) > k + 3 and A[k + 3][0].isdigit() else .5
        with ProcessPoolExecutor(n, initializer=start, initargs=(lo, hi, when, asp, src, sc)) as p: R = dict(p.map(job, ids))
        W, H = round(f.W * sc), round(f.H * sc); I = [cv2.cvtColor(np.frombuffer(R[i], np.uint8).reshape(H, W, 3), cv2.COLOR_RGB2BGR) for i in ids]; [cv2.putText(q, str(i), (12, 30), 0, .8, (255, 255, 255), 2) for i, q in zip(ids, I)]; c = 6 if asp == 'tall' else 2
        while len(I) % c: I.append(np.zeros_like(I[0]))
        cv2.imwrite(A[k + 1], np.vstack([np.hstack(I[i:i + c]) for i in range(0, len(I), c)]), [1, 91]); print('sheet', round(time.time() - t0, 1), 's'); sys.exit()
    with ProcessPoolExecutor(n, initializer=start, initargs=(lo, hi, when, asp, src)) as p: R = [b for _, b in sorted(p.map(job, range(N)))]
    os.makedirs(out, exist_ok=True); small = '720:1280' if asp == 'tall' else '1280:720'
    for move, q in ((f'{lo}-{hi}', R), (f'{hi}-{lo}', R[::-1])): o = f'{out}/{move}-{when}-{asp}'; M.encode(q, f.W, f.H, o + '.mp4', f'{f.W}:{f.H}', 20); M.encode(q, f.W, f.H, o + '-s.mp4', small, 23)
    print('CHANGE', lo, hi, when, asp, N, 'frames', round(time.time() - t0), 's')
