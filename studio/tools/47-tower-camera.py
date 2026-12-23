"""Where the official tower picture ("View from Ayala Triangle") was taken from, and where each storey lies on it. Everything is read off the picture itself:
the white edges of its 49 slabs are found, traced from side to side and matched to the slab's outline in the floor plan, all at once.
   python -I 47-tower-camera.py [camera|bands] [check.jpg]     (half a minute for the camera)
camera -> work/tower/camera-official.json, which every film starts from (filmpath.py): one made anew moves them all, so only when the picture changes
bands  -> src/data/tower.json: the outlines the app lights up. The frame is the picture's rows from top to bottom, columns 103 to 3573, as 2731 x 1536"""
import os, sys, json, math, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from pvpaths import ROOT, MAP, PICTURES; CAM = ROOT + 'studio/work/tower/camera-official.json'; SRC = PICTURES + 'Source Screenshots/Tower.jpg'
plan = json.load(open(MAP + 'src/data/plan.json')); P = lambda x, y: ((x - 1178) / 58., (678 - y) / 58.)
X0, K, W, H, LINE = 103., 1536 / 1952, 2731, 1536, .15          # LINE: the middle of the slab's white edge lies so far under the floor on it (in the films' metres, 4 to a storey)
def outline(step=None, n=None):
    S = np.array([P(*q) for q in plan['slab']]); per = np.r_[0, np.cumsum(np.hypot(*(np.roll(S, -1, 0) - S).T))]; s = np.linspace(0, per[-1], n, endpoint=False); return np.stack([np.interp(s, per, np.r_[S[:, i], S[0, i]]) for i in (0, 1)], -1)
# --- the camera
def find(im):
    """rows where a slab's edge crosses the middle of the front face, a storey about 26 rows apart: the brightness along a slanting strip, its regular peaks"""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32); k, up = 3835 / 1578, 4; ys = np.arange(k * 96, k * 650, 1 / up); p = np.zeros(len(ys), np.float32)
    for i, y in enumerate(ys): u = (y / k - 105) / 527; X = np.arange(k * (716 + 3 * u), k * (728 + 3 * u), .5, np.float32)[None]; p[i] = cv2.remap(g, X, np.full_like(X, y, np.float32), cv2.INTER_CUBIC).mean()
    sp = 10.6 * k; q = p - cv2.GaussianBlur(p[None], (0, 0), sp * up * .6)[0]; q = cv2.GaussianBlur(q[None], (0, 0), up * .6)[0]; r = int(sp * up * .38); k = [i for i in range(2, len(q) - 2) if q[i] == q[max(0, i - r):i + r + 1].max() and q[i] > .12 * np.percentile(q, 98)]; return ys[k]
def trace(im, rows):
    """each edge followed to both sides along its white ridge"""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32); r = cv2.GaussianBlur(g, (0, 0), 1.2); up, dn = np.maximum(np.roll(r, 8, 0), np.roll(r, 11, 0)), np.maximum(np.roll(r, -8, 0), np.roll(r, -11, 0)); k = r - (up + dn) * .5; L = []
    for y0 in rows:
        pts = {}
        for d in (1, -1):
            x, y, v, miss = 1762, y0, 0, 0
            while 1640 < x < 2030:
                w = np.arange(int(round(y + v - 3)), int(round(y + v + 4))); q = k[w, x]; j = q.argmax()
                if q[j] > 9:
                    yy = w[j] + float(np.clip((q[j - 1] - q[j + 1]) / (2 * (q[j - 1] - 2 * q[j] + q[j + 1]) + 1e-6), -.5, .5)) if 0 < j < len(w) - 1 else float(w[j]); nv = yy - y; v = .93 * v + .07 * np.clip(nv, -2, 2); y = y + .5 * (yy - y) if abs(nv) > 1.6 else yy; pts[x] = round(yy, 2); miss = 0
                else:
                    miss += 1; y += v
                    if miss > 7: break
                x += d
        L.append(pts)
    return L
def solve(L, size):
    """az, D, eye height, yaw, pitch, roll, f, cx, cy, storey, height of the top edge: least squares over all points of the edges 3 to 48, points far off counting less"""
    O = outline(n=1600); w0, h0 = size; D0 = []
    for i in range(2, 48): xs = [a for a in range(1716, 1962, 7) if a in L[i]]; D0.append((i, np.array(xs, float), np.array([L[i][a] for a in xs])))
    def near(p, z, xs):
        az, D, hc, yaw, pit, rol, f, cx, cy = p; C = np.array([-D * math.cos(az), -D * math.sin(az), hc]); c, s, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pit), math.sin(pit); r = np.array([s, -c, 0.]); u = np.array([-sp * c, -sp * s, cp]); w = np.array([cp * c, cp * s, sp]); cr, sr = math.cos(rol), math.sin(rol); r, u = r * cr + u * sr, u * cr - r * sr
        X = np.c_[O, np.full(len(O), z)] - C; d = X @ w; x, y = cx + f * (X @ r) / d, cy - f * (X @ u) / d; x2, y2, d2 = np.roll(x, -1), np.roll(y, -1), np.roll(d, -1); o = np.full(len(xs), np.nan)
        for i, q in enumerate(xs):
            k = np.flatnonzero((x <= q) & (x2 > q) | (x2 <= q) & (x > q))
            if len(k): t = (q - x[k]) / (x2[k] - x[k]); j = (d[k] + t * (d2[k] - d[k])).argmin(); o[i] = y[k][j] + t[j] * (y2[k][j] - y[k][j])
        return o
    def res(v): return np.concatenate([np.nan_to_num(near(v[:9], v[10] - v[9] * i, xs) - ys, nan=6.) for i, xs, ys in D0])
    cost = lambda r: np.minimum(r * r, 9 + 6 * (np.abs(r) - 3) * (np.abs(r) > 3)).sum(); sc = [.02, 10, 5, .01, .01, .005, 80, 40, 40, .05, 2]
    def fit(v0, free, it):
        v = np.array(v0, float); lam = 1e-2; r = res(v); c = cost(r)
        for k in range(it):
            J = np.stack([(res(v + np.eye(len(v))[j] * sc[j] * 1e-3) - r) / 1e-3 for j in free], -1); w = np.minimum(1, 3 / np.maximum(np.abs(r), 1e-6))[:, None]; A = J.T @ (J * w); b = -(J * w).T @ r
            for _ in range(8):
                q = v.copy(); q[free] += np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), b) * np.array([sc[j] for j in free]); rq = res(q); cq = cost(rq)
                if cq < c: break
                lam *= 4
            else: break
            done = c - cq < 1e-4 * c; v, r, c, lam = q, rq, cq, lam / 6
            if done and k > 6: break
        return v, r
    best = None
    for az in (.45, .63, .8):
        for D in (200, 300, 450):
            f = D * 6.55; v, r = fit([az, D, 0, az + math.atan((w0 / 2 - 1838) / f), math.atan((776 - h0 / 2) / f), 0, f, w0 / 2, h0 / 2, 4.2, 4.2 * 19], [0, 1, 2, 3, 4, 6, 9, 10], 30); c = (r * r).clip(0, 25).sum()
            if best is None or c < best[0]: best = c, v
    v, r = fit(best[1], list(range(11)), 60); print('solved: median %.2f px, 95 %% %.2f' % (np.median(np.abs(r)), np.percentile(np.abs(r), 95))); return v
def camera():
    im = cv2.imread(SRC); rows = find(im); print(len(rows), 'edges'); assert len(rows) == 49; az, D, hc, yaw, pit, rol, f, cx, cy, h, z0 = (float(q) for q in solve(trace(im, rows), im.shape[1::-1])); assert abs(rol) < 1e-3
    # told in the films' metres (storeys of 4) and in the app's frame; the 48th edge from the top lies 36 of its own metres above the street
    ZS = 4 / h; street = z0 - 47 * h - 36; c, s, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pit), math.sin(pit); u = np.array([-sp * c, -sp * s, cp / ZS]); w = np.array([cp * c, cp * s, sp / ZS]); n = np.linalg.norm(w); w1 = w / n; b = float(u @ w1); a = float(np.linalg.norm(u - b * w1))
    json.dump(dict(w=2 * (cx - X0) * K, h_px=2 * (cy - f * b / n) * K, D=D, az=az, h=(hc - street) * ZS, yaw=yaw, pitch=math.atan2(w1[2], math.hypot(w1[0], w1[1])), f=f / n * K, a=a, note='Solved by 47-tower-camera.py from the 49 slab edges of the official "View from Ayala Triangle" (Tower.jpg, 3835 x 1952) and the floor plan. h: eye above the street; a: how much taller its pixels are told than wide.'), open(CAM, 'w'), indent=1)
# --- the storeys on it
def seen(p):
    """places (plan metres, height above the street) in the frame's pixels, and how far off they are"""
    c = json.load(open(CAM)); th, ps = -c['pitch'], c['yaw']; s, C, S, co = math.sin(th), math.cos(ps), math.sin(ps), math.cos(th); R, U, F = np.array([S, -C, 0]), np.array([s * C, s * S, co]), np.array([co * C, co * S, -s])
    d = np.asarray(p, float) - [-c['D'] * math.cos(c['az']), -c['D'] * math.sin(c['az']), c['h']]; z = d @ F; return np.stack([c['w'] / 2 + c['f'] * (d @ R) / z, c['h_px'] / 2 - c['a'] * c['f'] * (d @ U) / z], -1), z
def edge(z, n=33, grow=0.):
    """the side of a storey's outline that faces the eye, from its left end to its right"""
    O = outline(n=2400); q, d = seen(np.c_[O, np.full(len(O), z)]); x = np.linspace(q[:, 0].min() + .02, q[:, 0].max() - .02, n); a, b = q, np.roll(q, -1, 0); y = []
    for X in x: k = np.flatnonzero((a[:, 0] <= X) & (b[:, 0] > X) | (b[:, 0] <= X) & (a[:, 0] > X)); t = (X - a[k, 0]) / (b[k, 0] - a[k, 0]); y.append((a[k, 1] + t * (b[k, 1] - a[k, 1]))[d[k].argmin()])
    return x, np.array(y)
# the podium, as in filmtower.py (plan metres): the bronze grid's front line, the terrace's edge above it, the walls
def rounded(p, n=2):
    for _ in range(n): p = [p[0]] + [q for a, b in zip(p, p[1:]) for q in ((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75))] + [p[-1]]
    return p
def lists(*names):
    """the outlines written down there"""
    src = open(HERE + '/filmtower.py', encoding='utf-8').read(); S = 35.2; g = dict(D=lambda x, y: ((x - 1066) / S, (648 - y) / S)); out = []
    for n in names: ln = next(q for q in src.split('\n') if q.startswith(n + ' = ')); out.append(eval(ln.split(' = ', 1)[1].split('          #')[0], g))
    return out
def bands(check=None):
    CURVE, BACK, GRID = lists('CURVE', 'BACK', 'GRID'); D = lambda x, y: ((x - 1066) / 35.2, (648 - y) / 35.2); DECK, TERRACE, Q = 26.9, 6.67, 4; r1 = lambda v: [round(float(q), 1) for q in v]
    Z = lambda n: 38.63 + 4 * (n - 6) - LINE; lines = [Z(53 - i) for i in range(48)] + [DECK + TERRACE]; E = [edge(z) for z in lines]; mid = 1373.0; at = lambda i: float(np.interp(mid, *E[i]))
    F = [dict(n=51, top=round(at(0), 1), bot=round(at(2), 1))] + [dict(n=n, top=round(at(52 - n), 1), bot=round(at(53 - n), 1)) for n in range(50, 5, -1)]
    # the deck and the ground: what of them is to be seen, as an outline (drawn four times as large and traced)
    def area(polys, less=()):
        m = np.zeros((H * Q, W * Q), np.uint8); f = lambda p: np.int32(np.round((p + .0) * Q)); [cv2.fillPoly(m, [f(p)], 1) for p in polys]; [cv2.fillPoly(m, [f(p)], 0) for p in less]; c = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea); return [r1(q[0] / Q) for q in cv2.approxPolyDP(c, 1.6, True)]
    flat_ = lambda p, z: seen(np.c_[np.asarray(p), np.full(len(p), z)])[0]; O = outline(n=900); quads = lambda p, a, b: [np.vstack([flat_([p[i], p[i + 1]], a), flat_([p[i + 1], p[i]], b)]) for i in range(len(p) - 1)]; o2 = np.vstack([O, O[:1]])
    deck = [D(*CURVE[0])] + rounded([D(*q) for q in CURVE[1:-1]]) + [D(*CURVE[-1])] + list(BACK); under = [flat_(O, DECK)] + quads(o2, DECK, DECK + TERRACE - .3); over = [flat_(O, DECK + TERRACE - .3)] + quads(o2, DECK + TERRACE - .3, DECK + 40)
    grid = rounded(GRID); q = flat_(grid, 3); i = int(q[:, 0].argmin()); grid = grid[:i + 1] if grid[0][1] < grid[-1][1] else grid[i:]          # (the ground floor: its front, down to where the trees begin)
    d, g = area([flat_(deck, DECK)] + under, over), area(quads(grid, 1.3, 5.5))
    # left, right: where a name beside it points to and where the line to its card begins
    def told(n, p, left, right): x, y = zip(*p); one = lambda q: r1(seen([q])[0][0]); return dict(n=n, top=min(y), bot=max(y), left=one(left), right=one(right), shape=p)
    # between them the podium's storeys, from one ring of its bronze grid to the next (RINGS in filmtower.py): Interior Amenities, Function Rooms, Lounge & Dining, and the mezzanine (0: it does not open)
    P_ = [(n, area(quads(grid, a, b), [flat_(deck, DECK)] + under), (a + b) / 2) for n, a, b in ((4, 20.74, 25.66), (3, 15.93, 20.74), (2, 10.58, 15.93), (0, 5.5, 10.58))]
    F += [told(5, d, (*D(425, 12), DECK), (18, -17.1, DECK)), *(told(n, p, (*grid[-1], z), (*grid[0], z)) for n, p, z in P_), told(1, g, (*grid[-1], 3.4), (*grid[0], 3.4))]
    o = dict(w=W, h=H, x0=round(float(min(e[0][0] for e in E[:48])), 1), x1=round(float(max(e[0][-1] for e in E[:48])), 1), crown=round(float(min(E[0][1])), 1), foot=round(float(seen([(-29, -9, 1.3)])[0][0][1]), 1), mid=mid, floors=F, edges=[dict(x0=round(float(x[0]), 1), x1=round(float(x[-1]), 1), y=r1(y)) for x, y in E])
    json.dump(o, open(ROOT + 'src/data/tower.json', 'w'), separators=(',', ':')); print('tower.json', round(os.path.getsize(ROOT + 'src/data/tower.json') / 1024, 1), 'KB', {k: v for k, v in o.items() if k not in ('floors', 'edges')}); print([{k: v for k, v in f.items() if k != 'shape'} for f in F if f['n'] in (51, 50, 38) or f['n'] < 7])
    if check:
        im = cv2.resize(cv2.imread(ROOT + 'studio/work/tower/dusk.png'), (W, H), interpolation=cv2.INTER_AREA); z = 3; im = cv2.resize(im[180:1440, 1150:1640], None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC); f = lambda x, y: np.int32(np.round(np.c_[(np.asarray(x) - 1150) * z, (np.asarray(y) - 180) * z]))
        for i, (x, y) in enumerate(E): cv2.polylines(im, [f(x, y)], False, (80, 80, 255) if i % 5 else (80, 255, 80), 1, cv2.LINE_AA)
        for p, c in ((d, (255, 220, 60)), (g, (60, 255, 255)), *((p, c) for (_, p, _), c in zip(P_, ((120, 255, 120), (255, 140, 255), (100, 160, 255), (160, 160, 160))))): x, y = zip(*p); cv2.polylines(im, [f(x, y)], True, c, 2, cv2.LINE_AA)
        for q in F[-6:]: [cv2.circle(im, tuple(int(v) for v in f([q[k][0]], [q[k][1]])[0]), 9, (255, 80, 255), 3) for k in ('left', 'right')]
        cv2.imwrite(check, im, [1, 92])
if __name__ == '__main__':
    A = sys.argv[1:]
    if 'bands' not in A: camera()
    if 'camera' not in A: bands(next((a for a in A if a.endswith('.jpg')), None))
