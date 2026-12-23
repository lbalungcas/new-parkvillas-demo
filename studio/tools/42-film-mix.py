"""Put an 'enter' film together from the frames of 41-film-frames.py:
the tower picture itself lies on the building at the start (so the film begins on exactly that picture) and gives way to the rendered floors as
the storeys lift; behind them the picture's own surroundings, which fall out of focus and give way to the streets below; at the end the
plan picture's own mix (11-grade.py), so the still that follows does not jump. Motion blur from the maps.
   python -I 42-film-mix.py <villa|villa12..|deck|ground|lounge|rooms|spa> <dusk|day> <wide|tall> <frames folder> <out folder> [--sheet out.jpg i,i,i] [--workers n]
writes <out>/enter-... (in the evening: the tower is never entered by day) and leave-... (the same backwards), each also small for phones."""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import sys, json, math, time, subprocess, importlib.util
import numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import filmpath as FP
_s = importlib.util.spec_from_file_location('grade', HERE + '/11-grade.py'); G = importlib.util.module_from_spec(_s); _s.loader.exec_module(G)
ROOT = HERE + '/../../'; HOUR = dict(dusk=18.75, day=15.75); FPS = 60; smooth = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
#            the picture on the building until..   the streets below from..to..   focus lost behind (pixels)
LOOK = dict(villa=dict(pic=.40, rest=.40, city=(.36, .62), soft=9), deck=dict(pic=.34, rest=.22, city=(.12, .40), soft=7), ground=dict(pic=.30, rest=.15, city=(.08, .32), soft=6), **{f: dict(pic=.34, rest=.22, city=(.12, .40), soft=7) for f in FP.HEIGHT})
# what stands in front of the podium in the picture (2731 x 1536): the apartment blocks next door and the trees along the street
FRONT = [[(1436.2, 1536), (1436.2, 1262), (1437.5, 1258), (1441, 1250.5), (1443, 1247), (1449, 1243), (1449.5, 1239.5), (1459, 1233.2), (1465.5, 1236), (1480, 1225.5), (1482, 1218.5), (1482.2, 1209.5), (1486, 1205.5), (1494.5, 1206.2), (1499.3, 1213), (1509, 1214.2), (1509, 1191.5), (1513.6, 1180.8), (1518, 1177.8), (1524.5, 1179), (1525.5, 1182.5), (1541.5, 1167.5), (1544.3, 1163), (1545.5, 1151), (1549.3, 1148), (1556, 1150), (1565, 1148), (1800, 1148), (1800, 1536)],
    [(1100, 1330), (1200, 1349), (1210, 1350.5), (1219, 1360), (1221, 1370), (1226, 1375), (1231, 1374.5), (1240, 1378), (1248, 1375.5), (1252, 1381), (1256, 1386.5), (1267, 1388), (1278, 1385.5), (1283, 1390), (1293, 1398), (1303, 1405), (1310, 1408), (1317, 1403.5), (1324, 1409), (1332, 1415), (1342, 1419.5), (1350, 1417), (1360, 1423), (1364, 1425), (1368, 1414), (1377, 1411), (1385, 1412), (1397, 1413), (1408, 1411), (1410, 1403), (1417, 1400), (1422, 1395), (1428, 1391.5), (1433, 1387), (1440, 1388), (1440, 1536), (1100, 1536)]]
AROUND = ((1246, 1486, 168, 1130), (1216, 1558, 1130, 1440))          # the tower and the podium with a margin
LUM = np.float32([.2126, .7152, .0722])
def tower_out(p, base=None, top=0):          # p: 2731 pixels wide
    """the picture without the tower (where base is known, from the row top down, only what base covers is replaced): the light of each row runs through from side to side, with the texture of both sides mirrored on it"""
    q = p.astype(np.float32); h, w = q.shape[:2]; o = q.copy(); m = np.zeros((h, w), np.float32)
    for x0, x1, y0, y1 in AROUND: m[y0:y1, x0:x1] = 1
    low = cv2.GaussianBlur(q * (1 - m)[..., None], (0, 0), 14) / np.maximum(cv2.GaussianBlur(1 - m, (0, 0), 14), .02)[..., None]; fine_ = q - low          # (the light beside the tower without the tower in it)
    for x0, x1, y0, y1 in AROUND:
        x = np.arange(x0, x1); u = smooth((x - x0) / (x1 - x0))[None, :, None].astype(np.float32); l, r = np.clip(2 * x0 - 1 - x, 0, w - 1), np.clip(2 * x1 + 1 - x, 0, w - 1)
        v = smooth((x - x0) / (x1 - x0) / .36 - .89)[None, :, None].astype(np.float32)          # (the texture changes sides quickly in the middle: a far tower must not shine through on the other side)
        fine = fine_[y0:y1]; c = low[y0:y1, x0 - 1:x0] * (1 - u) + low[y0:y1, x1:x1 + 1] * u; o[y0:y1, x0:x1] = np.maximum(c + fine[:, l] * (1 - v) + fine[:, r] * v, .55 * c)
    x0, x1, y0, _ = AROUND[0]; n = 80; o[y0:y0 + n, x0:x1] += cv2.GaussianBlur(q[y0 - 6:y0, x0:x1].mean(0, keepdims=True) - o[y0:y0 + 6, x0:x1].mean(0, keepdims=True), (31, 1), 5) * (1 - smooth(np.arange(n) / n))[:, None, None].astype(np.float32)          # and it goes on from the sky above the crown
    k = cv2.GaussianBlur(cv2.dilate(m, np.ones((9, 9))), (0, 0), 5)[..., None]; o = cv2.GaussianBlur(o, (0, 0), 2.2) * k + o * (1 - k)
    if base is not None:
        b = cv2.GaussianBlur(cv2.dilate(base.astype(np.float32), np.ones((9, 9))), (0, 0), 1.5); rows = np.flatnonzero((b > .5).any(1))
        if len(rows):          # beside the building the picture's own sky stays: the light filled in meets it on either side
            d = cv2.GaussianBlur((q - o) * (1 - b)[..., None], (0, 0), 9) / np.maximum(cv2.GaussianBlur(1 - b, (0, 0), 9), .02)[..., None]; f = b[rows] > .5; l, r = f.argmax(1), w - 1 - f[:, ::-1].argmax(1)
            dl, dr = (cv2.GaussianBlur(d[rows, np.clip(e, 0, w - 1)][:, None], (1, 61), 12) for e in (l - 3, r + 3)); u = np.clip((np.arange(w)[None] - l[:, None]) / np.maximum(r - l, 1)[:, None], 0, 1).astype(np.float32)[..., None]; o[rows] = np.maximum(o[rows] + (dl * (1 - u) + dr * u) * b[rows][..., None], 0)
        u = smooth((np.arange(h) - top - 6) / 30)[:, None, None]; b = b[..., None]; o = o * (1 - u) + (q * (1 - b) + o * b) * u
    return o
def smear(o, al, hit, a, b, k):
    """motion blur: every point drawn out along its way from a to b (film pixels; k = size of the picture to the film's)"""
    vx, vy = (np.where(hit, q - p, 0).astype(np.float32) for p, q in zip(a, b)); H, W = al.shape
    if not hit.any(): return o, al
    if not hit.all():       # carried a little beyond the edges
        _, lab = cv2.distanceTransformWithLabels((~hit).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); n = np.zeros(lab.max() + 1, np.int64); ii = np.flatnonzero(hit); n[lab.ravel()[ii]] = ii; ii = n[lab]; vx, vy = vx.ravel()[ii], vy.ravel()[ii]
    top = float(np.hypot(vx, vy).max())
    if top <= .8: return o, al
    m = min(17, max(3, int(top * k / 1.5) | 1)); src = np.dstack([o, al]).astype(np.float32); acc = np.zeros_like(src); gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    for j in range(m): u = (j / (m - 1) - .5) * k; acc += cv2.remap(src, gx + vx * u, gy + vy * u, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    acc /= m; return acc[..., :3], acc[..., 3]
class Mix:
    def __init__(s, fl, when, asp, src, scale=1.0):
        s.f = FP.Film(fl, asp == 'tall'); s.from_ = src, src.replace(fl + '-', FP.split(fl)[0] + '-'); fl = FP.split(fl)[0]; s.fl, s.when, s.look = fl, when, LOOK[fl]; s.L = G.light(HOUR[when]); s.N = round(s.f.F['secs'] * FPS) + 1; s.pic = cv2.cvtColor(cv2.imread(f'{ROOT}studio/work/tower/{when}.png'), cv2.COLOR_BGR2RGB); s.W, s.H = round(s.f.W * scale), round(s.f.H * scale); s.k = scale
        s.yy, s.xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32); s.xx, s.yy = (s.xx + .5) / scale, (s.yy + .5) / scale; s.c0 = s.f.at(0); s.m0, hit, _ = s.map(0); st = s.f.start; h, w = 1536, 2731; small = cv2.resize(s.pic, (w, h), interpolation=cv2.INTER_AREA); k = st['k'] * scale
        there = cv2.warpAffine(hit.astype(np.uint8), np.float32([[k, 0, s.W / 2 - k * st['x']], [0, k, s.H / 2 - k * st['y']]]), (w, h), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP); s.occ = np.zeros((h, w), np.float32); fl != 'villa' and [cv2.fillPoly(s.occ, [np.int32(np.float32(q) * 16)], 1, cv2.LINE_AA, 4) for q in FRONT]; s.occ = cv2.GaussianBlur(s.occ, (0, 0), .8); s.back = tower_out(small, there * (s.occ < .5) if fl != 'villa' else None, st['y'] - s.f.H / 2 / st['k']); s.pic = s.pic.astype(np.float32)
        r = np.hypot(*((2 * s.xx / s.f.W - 1, (2 * s.yy / s.f.H - 1) * .8) if asp != 'tall' else (2 * s.yy / s.f.H - 1, (2 * s.xx / s.f.W - 1) * .8))); s.vig = np.clip(r - .45, 0, 1) ** 1.6
        s.tones = s.tone()
    def outside(s, P, hit, up): return [hit & up, hit & ~up & (P[..., 2] < -1.2)]          # what lifts, what is under the open floor
    def tone(s):
        """how the rendered outside has to be graded to look like the picture: what stands at the same place in both, sorted by brightness; the mean colours of each step side by side"""
        F = s.read('floor-000'); a = np.clip(F[..., 3:4], 0, 1); f = G.film(G.glare(np.maximum(F[..., :3], 0)) / np.maximum(a, 1e-3), s.L); P, hit, up = s.map(0); u, v = s.project(s.c0, P); p = s.on_picture(s.pic, u, v) / 255; o = []; sig = 1.5 * s.k
        free = cv2.erode((hit & (a[..., 0] > .98) & (s.on_picture(s.occ, u, v) < .02)).astype(np.uint8), np.ones((5, 5))) > 0; f, p = (cv2.GaussianBlur(q.astype(np.float32), (0, 0), sig) for q in (f, p))
        for j, m in enumerate(s.outside(P, hit, up)):
            m = m & free; n = int(m.sum())
            if n < 4000: o.append(None); continue
            steps = []
            for q in (f[m], p[m]): i = np.argsort(q @ LUM); steps.append(np.array([q[k].mean(0) for k in np.array_split(i, 20)]))
            g = np.clip((steps[1] + .012) / (steps[0] + .012), .3, 3)
            if j and s.fl != 'villa': g[16:] = g[16]          # (the podium's brightest are not the same things in both)
            for _ in range(2): g = (np.vstack([g[:1], g[:-1]]) + 2 * g + np.vstack([g[1:], g[-1:]])) / 4
            o.append((np.maximum.accumulate(steps[0] @ LUM) + np.arange(20) * 1e-6, g))
        return o
    def toned(s, f, P, hit, up, k):
        for m, c in zip(s.outside(P, hit, up), s.tones):
            if c is not None and m.any(): q = f[m]; y = q @ LUM; f[m] = q * (1 + (np.stack([np.interp(y, c[0], c[1][:, j]) for j in range(3)], -1) - 1) * k)
        return f
    def file(s, n): return next(p for p in (f'{q}/{n}.exr' for q in s.from_) if os.path.exists(p))        # a film from another storey: the rest is the villa's own
    def read(s, n):
        a = G.read(s.file(n))
        if a.shape[0] < s.H: return np.expm1(cv2.resize(np.log1p(np.maximum(a, 0)), (s.W, s.H), interpolation=cv2.INTER_CUBIC))
        return a if a.shape[:2] == (s.H, s.W) else cv2.resize(a, (s.W, s.H), interpolation=cv2.INTER_AREA)
    def map(s, i):
        """the place in the building of every pixel, whether anything is there, whether it lifts"""
        a = cv2.cvtColor(cv2.imread(s.file(f'map-{i:03d}'), -1), cv2.COLOR_BGRA2RGBA)
        if a.shape[:2] != (s.H, s.W): a = cv2.resize(a, (s.W, s.H), interpolation=cv2.INTER_NEAREST)
        up = a[..., 0] > 1000; p = a[..., :3] - 500; p[..., 0] -= 1000 * up; return p, a[..., 3] > .5, up
    def project(s, c, P):
        """film pixels of places in metres"""
        d = [P[..., k] - c['C'][k] for k in range(3)]; o = lambda v: sum(a * b for a, b in zip(d, v)); z = np.maximum(o(c['F']), .1); f = c['f']; return s.f.W / 2 + f * o(c['R']) / z - c['sx'] * s.f.W, s.f.H / 2 - c['a'] * (f * o(c['U']) / z - c['sy'] * s.f.W)
    def on_picture(s, src, u, v):
        st = s.f.start; q = src.shape[1] / 2731; return cv2.remap(src, ((st['x'] + (u - s.f.W / 2) / st['k']) * q - .5).astype(np.float32), ((st['y'] + (v - s.f.H / 2) / st['k']) * q - .5).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    def behind(s, c, t):
        """the picture's surroundings laid on the ground and, far off, on a wall round the horizon"""
        X, Y = (s.xx - s.f.W / 2 + c['sx'] * s.f.W) / c['f'], ((s.f.H / 2 - s.yy) / c['a'] + c['sy'] * s.f.W) / c['f']; d = np.stack([c['R'][k] * X + c['U'][k] * Y + c['F'][k] for k in range(3)], -1); zg = -s.f.z; far = 3000 / np.maximum(np.hypot(d[..., 0], d[..., 1]), 1e-3)
        r = np.minimum(np.where(d[..., 2] < -1e-5, (zg - c['C'][2]) / np.minimum(d[..., 2], -1e-5), 1e9), far); u, v = s.project(s.c0, np.array(c['C'], np.float32) + d * r[..., None]); k = 1 - float(smooth(t / .075)); o = s.on_picture(s.back, u, v); return (o * (1 - k) + s.on_picture(s.pic, u, v) * k if k > 0 else o), (s.on_picture(s.occ, u, v) if s.fl != 'villa' else None)
    def soft(s, x, sig):
        sig *= s.k
        if sig < .3: return x
        if sig < 3: return cv2.GaussianBlur(x, (0, 0), sig)
        q = max(1, int(sig / 1.6)); y = cv2.resize(x, (max(8, s.W // q), max(8, s.H // q)), interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(y, (0, 0), sig / q), (s.W, s.H), interpolation=cv2.INTER_CUBIC)
    def frame(s, i):
        t = i / (s.N - 1); c = s.f.at(t); L = s.L; e = float(c['e']); look = s.look; F = s.read(f'floor-{i:03d}'); a = np.clip(F[..., 3:4], 0, 1); F = np.maximum(F[..., :3], 0); P, hit, up = s.map(i); P[..., 2] += 0; vg = (1 - .32 * smooth((t - .3) / .6) * s.vig)[..., None]
        if s.fl == 'ground':        # the plot's own ground ends softly in the streets around it
            q = np.minimum(np.minimum(P[..., 0] + 33.5, 45.5 - P[..., 0]), np.minimum(P[..., 1] + 23.5, 24.5 - P[..., 1])); q = cv2.GaussianBlur(np.where(hit & (P[..., 2] < .6), smooth(q / 5), 1).astype(np.float32), (0, 0), 2 * s.k)[..., None]; q = 1 - (1 - q) * (1 - e ** 6); F, a = F * q, a * q
        # --- the building
        x = G.glare(F) * vg; f = G.film(x / np.maximum(a, 1e-3), L); k = .9 * (1 - float(smooth((t - .22) / .43)))
        if k > 0: f = s.toned(f, P, hit, up, k)
        w = np.where(up | (P[..., 2] < -1.2), 1 - smooth((t - .02) / look['pic']), 1 - smooth((t - .02) / look['rest'])).astype(np.float32)
        if w.max() > 0:
            u, v = s.project(s.c0, P); q = cv2.remap(s.m0, (u * s.k - .5).astype(np.float32), (v * s.k - .5).astype(np.float32), cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=(1e6, 0, 0)); seen = hit & (np.abs(q - P).max(-1) < (1.1 if i else 1e9)); m = seen.astype(np.float32); p = s.on_picture(s.pic, u, v) / 255
            if i:          # a narrow strip that something hid in the picture is filled from beside it
                n = cv2.GaussianBlur(m, (0, 0), 4.5 * s.k); p = np.where(seen[..., None], p, cv2.GaussianBlur(p * m[..., None], (0, 0), 4.5 * s.k) / np.maximum(n, .01)[..., None]); m = np.where(seen, 1, hit * smooth((n - .3) / .2)).astype(np.float32); m = np.minimum(cv2.GaussianBlur(m, (0, 0), 1.1 * s.k) * hit, m)
            if s.fl != 'villa' and i: m = m * (1 - np.clip(s.on_picture(s.occ, u, v), 0, 1))
            if s.fl == 'ground' and 0 < t * 48 < 9:          # what the trees hid (the podium's foot) has no picture: at first the light around it, not the dark of the render beside all that glow
                n = cv2.GaussianBlur(m, (0, 0), 13 * s.k); q = cv2.GaussianBlur(p * m[..., None], (0, 0), 13 * s.k) / np.maximum(n, .01)[..., None]; g = cv2.GaussianBlur((hit * (1 - m)).astype(np.float32), (0, 0), 1.2 * s.k) * smooth((n - .03) / .2) * (1 - float(smooth((t * 48 - 3) / 6))); f = f + np.maximum(q * vg ** .45 * .85 - f, 0) * g[..., None]
            m = (m * w)[..., None]; f = f * (1 - m) + p * vg ** .45 * m; a = np.maximum(a * (1 - (w * ~hit)[..., None]), m)          # (at first not even a leaf's edge from the render)
        # --- what lies behind it
        g0, g1 = look['city']; k = float(smooth((t - g0) / (g1 - g0))); B = 0; sig = look['soft'] * float(smooth(t / .4)) * (1 - float(smooth((t - .5) / .4))) + 3.2 * float(smooth((t - .3) / .6))
        oc = None
        if k < 1:
            q, oc = s.behind(c, t); pb = s.soft(q, sig) / 255 * vg ** .45 * (1 - .62 * k); B = pb * (1 - k)
            if oc is not None: oc = np.clip(s.soft(oc, sig), 0, 1)[..., None] * (1 - k)
        b = None
        if k > 0:
            q = s.read(f'city-{i:03d}'); b = s.soft(np.maximum(q[..., :3], 0) + (1 - np.clip(q[..., 3:4], 0, 1)) * G.backdrop(L, s.H, s.W), sig); b = G.below(b, dict(L), .01); B = B + G.film(G.glare(b) * vg, L) * k
        o = f * a; al = a[..., 0]
        # --- motion blur: half a frame's travel, from where each point of the building was and will be
        if 0 < i < s.N - 1:
            h = .25 / (s.N - 1); z = lambda q: np.stack([P[..., 0], P[..., 1], P[..., 2] + up * s.f.lift(q)], -1); o, al = smear(o, al, hit, s.project(s.f.at(t - h), z(t - h)), s.project(s.f.at(t + h), z(t + h)), s.k)
        o = o + B * (1 - al[..., None])
        if oc is not None: o = o * (1 - oc) + pb * oc
        r = float(smooth((t - .72) / .24)); o = o + (o - cv2.GaussianBlur(o, (0, 0), 1.0 * s.k)) * .35 * float(smooth((t - .1) / .5)) * (1 - r)
        if r > 0:                   # exactly the still picture's mix at the end
            if s.fl == 'ground': b = G.backdrop(L, s.H, s.W)
            y = (F + b * (1 - np.clip(a, 0, 1))) * (1 - .32 * s.vig)[..., None]; y = G.film(G.glare(y), L); y = y + (y - cv2.GaussianBlur(y, (0, 0), 1.0 * s.k)) * .35; o = o * (1 - r) + y * r
        return np.clip(o * 255 + np.random.default_rng(i).random(o.shape[:2])[..., None] - .5, 0, 255).astype(np.uint8)
_m = None
def start(*a): global _m; cv2.setNumThreads(2); _m = Mix(*a)
def job(i): return i, _m.frame(i).tobytes()
def encode(frames, W, H, out, size, crf):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', f'scale={size}:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-refs', '4', '-level', '4.2', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-color_range', 'tv', '-g', '250', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f)
    p.stdin.close(); assert p.wait() == 0
if __name__ == '__main__':
    A = sys.argv[1:]; fl, when, asp, src, out = A[:5]; t0 = time.time(); n = int(A[A.index('--workers') + 1]) if '--workers' in A else 4
    if '--sheet' in A:
        k = A.index('--sheet'); ids = [int(q) for q in A[k + 2].split(',')]; sc = float(A[k + 3]) if len(A) > k + 3 and A[k + 3][0].isdigit() else .5
        with ProcessPoolExecutor(n, initializer=start, initargs=(fl, when, asp, src, sc)) as p: R = dict(p.map(job, ids))
        f = FP.Film(fl, asp == 'tall'); W, H = round(f.W * sc), round(f.H * sc); I = [cv2.cvtColor(np.frombuffer(R[i], np.uint8).reshape(H, W, 3), cv2.COLOR_RGB2BGR) for i in ids]; [cv2.putText(q, str(i), (12, 30), 0, .8, (255, 255, 255), 2) for i, q in zip(ids, I)]; c = 6 if asp == 'tall' else 2
        while len(I) % c: I.append(np.zeros_like(I[0]))
        cv2.imwrite(A[k + 1], np.vstack([np.hstack(I[i:i + c]) for i in range(0, len(I), c)]), [1, 91]); print('sheet', round(time.time() - t0, 1), 's'); sys.exit()
    f = FP.Film(fl, asp == 'tall'); N = round(f.F['secs'] * FPS) + 1
    with ProcessPoolExecutor(n, initializer=start, initargs=(fl, when, asp, src)) as p: R = [b for _, b in sorted(p.map(job, range(N)))]
    os.makedirs(out, exist_ok=True); small = '720:1280' if asp == 'tall' else '1280:720'
    ways = [('leave', R[::-1])] if when == 'day' else [('enter', R), ('leave', R[::-1])]
    for move, q in ways: o = f'{out}/{move}-{fl}-{when}-{asp}'; encode(q, f.W, f.H, o + '.mp4', f'{f.W}:{f.H}', 18); encode(q, f.W, f.H, o + '-s.mp4', small, 21)
    print('FILM', fl, when, asp, N, 'frames', round(time.time() - t0), 's', [round(os.path.getsize(f'{out}/{m}-{fl}-{when}-{asp}{s}.mp4') / 1e6, 2) for m, _ in ways for s in ('', '-s')], 'MB')
