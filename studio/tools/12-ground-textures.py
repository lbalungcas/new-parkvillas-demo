"""From the official ground floor render (7393 px, straight down, sunlit):
   base.jpg     the floor with the sun and its long shadows taken out, 50.4 px per metre
   solids.json  outlines of what is cut white in the render (columns, core and lobby walls), in render pixels
   python -I 12-ground-textures.py <plan.jpg> <work/ground folder> [check picture]"""
import sys, os, json, numpy as np, cv2
from PIL import Image; Image.MAX_IMAGE_PIXELS = None
SRC, W = sys.argv[1:3]; os.makedirs(W, exist_ok=True); F = np.asarray(Image.open(SRC).convert('RGB')); H, Wd = F.shape[:2]
im = cv2.resize(F, (Wd // 2, H // 2), interpolation=cv2.INTER_AREA).astype(np.float32); h, w = im.shape[:2]
# --- what is cut white in the render: core and lobby walls, fins of the facade (traced at full size, region by region); the columns are listed
G = F.astype(np.float32); mnF, mxF = G.min(2), G.max(2); out = []
def trace(x0, y0, x1, y1, lo, sat, kind, amin, skip=(), k=3, eps=1.6, only=None):
    a, b = mnF[y0:y1, x0:x1], mxF[y0:y1, x0:x1]; m = ((a > lo) & (b - a < sat)).astype(np.uint8)
    if only: q = np.zeros_like(m); [cv2.fillPoly(q, [np.int32(np.array(p)) - [x0, y0]], 1) for p in only]; m &= q
    for u0, v0, u1, v1 in skip: m[max(v0 - y0, 0):max(v1 - y0, 0), max(u0 - x0, 0):max(u1 - x0, 0)] = 0
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)), cv2.MORPH_OPEN, np.ones((k + 2, k + 2), np.uint8)); cs, hi = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    for i, c in enumerate(cs):
        if hi[0][i][3] >= 0 or cv2.contourArea(c) < amin: continue
        q = lambda p: (cv2.approxPolyDP(p, eps, True).reshape(-1, 2) + [x0, y0]).tolist(); hs = []; j = hi[0][i][2]
        while j >= 0:
            if cv2.contourArea(cs[j]) > 120: hs.append(q(cs[j]))
            j = hi[0][j][0]
        out.append(dict(k=kind, o=q(c), h=hs, a=float(cv2.contourArea(c) / 100.8 ** 2)))
def rr(cx, cy, bw, bh, r=26, n=6):
    p = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1): t = np.radians(a0 + 90 * i / n); p.append([cx + sx * (bw / 2 - r) + r * float(np.cos(t)), cy + sy * (bh / 2 - r) + r * float(np.sin(t))])
    return p
trace(2150, 1195, 3985, 2300, 200, 20, 'core', 500, [(2970, 1680, 3890, 1865)], 5, 1.6, [rr(2557, 1745, 780, 1068, 50), rr(3567, 1745, 783, 1068, 45), [(2930, 1380), (3190, 1380), (3190, 1665), (2930, 1665)]])
trace(0, 290, 420, 3215, 160, 30, 'fin', 1500, [], 3)
trace(3440, 2290, 4430, 3445, 205, 24, 'wall', 260, [(3440, 3030, 3590, 3420), (3440, 2860, 3575, 3020), (3540, 2470, 3770, 2620)], 3)
for c in [(1315, 531, 150, 158), (1315, 1508, 150, 158), (1315, 1950, 150, 158), (2240, 501, 150, 168), (2872, 501, 120, 172), (3275, 501, 120, 172), (3875, 501, 150, 168), (2250, 2968, 148, 166), (1314, 2975, 148, 152), (523, 3110, 236, 292, 44), (2865, 2966, 98, 168), (3257, 2966, 98, 168)]: out.append(dict(k='column', o=rr(*c), h=[], a=1.0))
json.dump(out, open(W + '/solids.json', 'w')); import collections; print('solids', collections.Counter(o['k'] for o in out), 'points', sum(len(o['o']) for o in out))
# --- light taken out: the hard-edged shading goes, the stones keep their own tone
L = np.log(im + 6)
def shade(l, sc=.30, ss=18):
    s = cv2.resize(l, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    for _ in range(3): s = cv2.bilateralFilter(s, 0, sc, ss / 2)
    return cv2.resize(s, (l.shape[1], l.shape[0]), interpolation=cv2.INTER_CUBIC)
sh = np.stack([shade(L[..., c]) for c in range(3)], 2); det = L - sh
# each stone has one colour: by region, drawn by hand on the render (render pixels)
def poly(p): q = np.zeros((h, w), np.uint8); cv2.fillPoly(q, [np.int32(np.array(p) / 2)], 1); return q > 0
rect = lambda x0, y0, x1, y1: poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
tgt = np.zeros((h, w, 3), np.float32); tgt[:] = np.log(np.array([160, 156, 150]) + 6.)
def paint(mask, col, k=1): tgt[mask] = np.log(np.array(col) + 6.)
edge = poly([(520, 0), (3995, 0), (3995, 1040), (2230, 1040), (2090, 1090), (2045, 1220), (2045, 2440), (1990, 2640), (1850, 2790), (1640, 2815), (520, 2815), (380, 2690), (315, 2500), (315, 760), (360, 420), (480, 170)]); walk = rect(2045, 1035, 3995, 2290) | poly([(2045, 1220), (2170, 1100), (3995, 1035), (3995, 2290), (2700, 2290), (2700, 3060), (1640, 3060), (1640, 2815), (1850, 2790), (1990, 2640), (2045, 2440)])
paint(walk, (201, 193, 178)); paint(edge, (163, 159, 153)); paint(poly([(520, 0), (315, 760), (315, 2500), (380, 2690), (520, 2815), (1000, 2815), (760, 2500), (640, 1900), (640, 800), (800, 300), (1000, 0)]) & edge, (140, 139, 138))
paint(rect(400, 3040, 2700, 3440), (176, 168, 158)); paint(rect(2715, 2285, 3930, 2420), (199, 188, 164)); paint(rect(2715, 2420, 3490, 3440), (201, 190, 167)); paint(rect(2930, 1655, 3910, 1870), (150, 147, 140)); paint(rect(2930, 1870, 3190, 2290), (170, 164, 150)); paint(rect(3590, 2280, 4420, 3440), (168, 154, 130))
a = np.exp(tgt + det) - 6
# what is not floor keeps its picture, only evened out a little: cars, basins, planting, lounge
keep = np.zeros((h, w), np.float32)
for p in [rect(1560, 110, 2130, 370), rect(500, 1250, 760, 1830), poly([(560, 2400), (1160, 2480), (1160, 2750), (560, 2720)]), rect(1180, 425, 1450, 2050), rect(2140, 405, 3985, 600), rect(2205, 2280, 2690, 2410), rect(2310, 3055, 2680, 3425), rect(1980, 2925, 2170, 3050), rect(1420, 3010, 1640, 3250), poly([(420, 2820), (1630, 2820), (1630, 3020), (420, 3020)]), rect(2745, 2830, 3600, 3420), rect(2755, 2285, 2925, 2450), rect(3250, 2380, 3400, 2700), rect(3490, 2400, 3800, 2690), rect(2712, 2500, 2940, 2690), rect(2975, 1690, 3890, 1850), poly([(0, 0), (520, 0), (330, 500), (315, 2600), (520, 2830), (430, 3230), (0, 3230)])]: keep[p] = 1
keep = cv2.GaussianBlur(keep, (0, 0), 2)[..., None]
gs = sh.mean(2, keepdims=True); mid = np.log(150.); soft_ = np.exp(L - np.clip((gs - mid) * .45, -.6, .5)) - 6
b = a * (1 - keep) + soft_ * keep; b[:, 3996 // 2:3996 // 2 + 2] = b[:, 3990 // 2:3990 // 2 + 1]
rng = np.random.default_rng(7); S1, S2 = [det[a // 2:b // 2, 372 // 2:612 // 2] for a, b in ((640, 1190), (1900, 2440))]; smp = np.vstack([S1, S2]); smp = smp - cv2.GaussianBlur(smp, (0, 0), 30); sw, sl = smp.shape[1], smp.shape[0]; lay = np.zeros((h, w, 3), np.float32); X = 0
while X < w:
    q = np.tile(smp[::-1] if rng.random() < .5 else smp, (3, 1, 1)); o = int(rng.integers(0, sl)); q = q[o:o + h] if o + h <= len(q) else np.vstack([q, q])[o:o + h]; q = q[:, ::-1] if rng.random() < .5 else q; n = min(sw, w - X); lay[:, X:X + n] = q[:, :n]; X += sw
pave = np.exp(np.log(np.array([158, 154, 148]) + 6.) + lay * 1.25) - 6; dr = cv2.GaussianBlur((edge & ~(keep[..., 0] > .5) | edge & (keep[..., 0] < .5)).astype(np.float32), (0, 0), 1.2)[..., None]; b = b * (1 - dr) + pave * dr
for k in [rect(1550, 90, 2420, 390), rect(490, 1240, 1180, 1840), poly([(550, 2380), (1330, 2470), (1330, 2780), (550, 2740)])]: b = np.where((k & edge)[..., None], pave, b)          # no cars in the floor: they are modelled
thin = np.zeros((h, w), np.uint8)
for r in [(2105, 2395, 2450, 2455), (2110, 2470, 2400, 2610), (2040, 2690, 2330, 2750), (1860, 2790, 2240, 2850), (3000, 2285, 3800, 2425), (2720, 2495, 3260, 2512), (2720, 2682, 3260, 2700)]: thin[r[1] // 2:r[3] // 2, r[0] // 2:r[2] // 2] = 1
b = np.where((edge | (keep[..., 0] > .5))[..., None], b, b); c8 = np.clip(b, 0, 255).astype(np.uint8); half = cv2.inpaint(cv2.resize(c8, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), cv2.resize(thin, None, fx=.5, fy=.5, interpolation=cv2.INTER_NEAREST), 5, cv2.INPAINT_TELEA); up = cv2.resize(half, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32); t = cv2.GaussianBlur(thin.astype(np.float32), (0, 0), 2)[..., None]; b = b * (1 - t) + (up + (np.random.default_rng(1).normal(size=(h, w, 1)) * 5)) * t
cad = np.zeros((h, w), bool); cad[:, 4000 // 2:] = True; cad &= ~(poly([(3790, 2420), (4010, 2420), (4420, 2820), (4420, 3440), (3790, 3440)]))
b[cad] = np.clip(im[cad] * .9, 0, 255); b = np.clip(b, 0, 255).astype(np.uint8); Image.fromarray(b).save(W + '/base.jpg', quality=95, subsampling=0)
Image.fromarray(np.clip(128 + det.mean(2) * 160, 0, 255).astype(np.uint8)).save(W + '/detail.png'); Image.fromarray(np.clip(soft_, 0, 255).astype(np.uint8)).save(W + '/objects.jpg', quality=95, subsampling=0)
# a clean strip of the paving that repeats, and the drawing of the rest of the floor, very faint
c = pave[640 // 2 + 10:640 // 2 + 10 + 189, 1500 // 2:1500 // 2 + 1230]; Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(W + '/pave.jpg', quality=95, subsampling=0)
ln = np.clip((im.mean(2) - 70) / 150, 0, 1) * (np.arange(w)[None] > 3960 // 2); lid = np.array([132, 126, 117.])[None, None] - ln[..., None] * np.array([30, 30, 30.]); Image.fromarray(np.clip(lid, 0, 255).astype(np.uint8)).save(W + '/lid.jpg', quality=95, subsampling=0)
if len(sys.argv) > 3:
    v = b.copy()
    for o in out: cv2.polylines(v, [np.int32(np.array(o['o']) / 2)], True, (255, 0, 60), 2); [cv2.polylines(v, [np.int32(np.array(q) / 2)], True, (0, 120, 255), 2) for q in o['h']]
    v = v[:, :4500 // 2]; Image.fromarray(v).resize((v.shape[1] * 4 // 5, v.shape[0] * 4 // 5), Image.LANCZOS).save(sys.argv[3], quality=90)
