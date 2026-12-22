"""The opening picture: the official "View from Ayala Triangle" without the lettering printed over it,
cut to the app's 16:9 frame. Nothing of the building is touched: the lettering lies on the sky and on the houses in front.
   python -I 48-tower-picture.py [check.jpg]      -> work/tower/day.png (3470 x 1952, the original's own pixels), dusk.png, public/media/tower"""
import os, sys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from pvpaths import PICTURES; OUT = HERE + '/../work/tower/'; SRC = PICTURES + 'Source Screenshots/Tower.jpg'; X0, W, H = 103, 3470, 1952          # the frame: the tower in its middle
im = cv2.imread(SRC); src = im.copy(); assert im.shape[:2] == (1952, 3835)
def letters(x0, y0, x1, y1, white, soft, tall, grow, shade=0):
    """the white lettering in a part of the picture: strokes so white, of that height, and what is joined to them down to their soft edges; shade: so far their shadow falls to the lower right"""
    d = src[y0:y1, x0:x1].min(-1).astype(np.int32); m = (d > white).astype(np.uint8); n, l, s, _ = cv2.connectedComponentsWithStats(m, connectivity=8); m[:] = 0
    for i in range(1, n):
        if tall[0] <= s[i][3] <= tall[1] and s[i][4] > 40: m[l == i] = 1
    for _ in range(6): m |= ((cv2.dilate(m, np.ones((3, 3), np.uint8)) > 0) & (d > soft)).astype(np.uint8)
    if shade: m = cv2.dilate(m, np.eye(shade + 1, dtype=np.uint8), anchor=(shade, shade))
    o = np.zeros(im.shape[:2], np.uint8); o[y0:y1, x0:x1] = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grow * 2 + 1,) * 2)); return o
def sky(m):
    """smooth over: the light runs through from the edges, with the grain of the sky beside it"""
    ys, xs = np.nonzero(m); y0, y1, x0, x1 = max(0, ys.min() - 30), ys.max() + 30, max(0, xs.min() - 30), min(im.shape[1], xs.max() + 30); a, k = im[y0:y1, x0:x1], m[y0:y1, x0:x1]; low = cv2.inpaint(a, k, 5, cv2.INPAINT_TELEA).astype(np.float32)
    q = (k == 0).astype(np.float32)[..., None]; s = cv2.GaussianBlur(low, (0, 0), 3.5); f = a.astype(np.float32) - cv2.GaussianBlur(a.astype(np.float32), (0, 0), 3.5); grain = np.roll(np.roll(f * q, 37, 0), 53, 1); e = cv2.GaussianBlur((k > 0).astype(np.float32), (0, 0), 1.2)[..., None]; im[y0:y1, x0:x1] = np.clip(a * (1 - e) + (s + np.clip(grain, -4, 4)) * e, 0, 255)
def patched(m, r=8, reach=70):
    """over buildings and trees: filled patch by patch with the best matching pieces from close by, edges first (Criminisi et al.)"""
    ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min() - reach - r, min(im.shape[0], ys.max() + reach + r), max(0, xs.min() - reach - r), xs.max() + reach + r; a = im[y0:y1, x0:x1].astype(np.float32); k = (m[y0:y1, x0:x1] == 0).astype(np.float32); known = k.copy(); C = k.copy(); h, w = k.shape; n = 0
    while (k < .5).any():
        edge = (k < .5) & (cv2.dilate(k, np.ones((3, 3))) > .5); gx, gy = (cv2.Sobel(cv2.GaussianBlur(a.mean(-1) * k, (0, 0), 1) / np.maximum(cv2.GaussianBlur(k, (0, 0), 1), .05), cv2.CV_32F, *q) for q in ((1, 0), (0, 1))); nx, ny = (cv2.Sobel(cv2.GaussianBlur(k, (0, 0), 2), cv2.CV_32F, *q) for q in ((1, 0), (0, 1)))
        s = np.hypot(nx, ny) + 1e-6; D = np.abs(-gy * nx / s + gx * ny / s) / 255 + .002; c = cv2.blur(C, (2 * r + 1,) * 2); P = np.where(edge, c * D, -1); y, x = np.unravel_index(P.argmax(), P.shape); ya, yb, xa, xb = max(0, y - r), min(h, y + r + 1), max(0, x - r), min(w, x + r + 1)
        t, tk = a[ya:yb, xa:xb], k[ya:yb, xa:xb]; sy0, sy1, sx0, sx1 = max(0, y - reach), min(h, y + reach), max(0, x - reach), min(w, x + reach); S = a[sy0:sy1, sx0:sx1]; e = cv2.matchTemplate(S, t, cv2.TM_SQDIFF, mask=np.dstack([tk] * 3)); bad = cv2.erode(known[sy0:sy1, sx0:sx1], np.ones(tk.shape), anchor=(0, 0), borderValue=0)[:e.shape[0], :e.shape[1]] < .5
        yy, xx = np.mgrid[0:e.shape[0], 0:e.shape[1]]; e = e + 3.0 * tk.sum() * .02 * np.hypot(yy + sy0 - ya, xx + sx0 - xa); e[bad] = 1e18; i, j = np.unravel_index(e.argmin(), e.shape); q = S[i:i + yb - ya, j:j + xb - xa]; new = tk < .5; a[ya:yb, xa:xb][new] = q[new]; C[ya:yb, xa:xb][new] = c[y, x]; k[ya:yb, xa:xb] = 1; n += 1
    # the pieces give the texture; the light runs through from the edges, as it does under a smooth fill
    b = im[y0:y1, x0:x1]; low = lambda q: cv2.GaussianBlur(q, (0, 0), 5); s = cv2.inpaint(b, m[y0:y1, x0:x1], 6, cv2.INPAINT_TELEA).astype(np.float32); e = cv2.GaussianBlur((known < .5).astype(np.float32), (0, 0), .8)[..., None]; f = np.clip(low(s) + a - low(a), 0, 255).astype(np.uint8); im[y0:y1, x0:x1] = np.clip(b * (1 - e) + (f * .35 + cv2.GaussianBlur(cv2.medianBlur(f, 5), (0, 0), .8) * .65) * e, 0, 255); return n
sky(letters(10, 15, 480, 130, 170, 120, (20, 90), 4)); sky(letters(3140, 5, 3800, 135, 234, 224, (10, 110), 5)); print('patches', patched(letters(20, 1845, 1000, 1945, 205, 150, (36, 75), 5, 5), 7, 60))
# the menu's dark square: black laid thinly over the picture; only a strip of it is inside the frame. As much lighter as it was made darker
sq = np.zeros(im.shape[:2], np.float32); sq[858:1030, 3550:3722] = 1; b = lambda y, x: float(np.median(src[y[0]:y[1], x[0]:x[1]].astype(np.float32).sum(-1))); k = (b((864, 1024), (3543, 3547)) / b((864, 1024), (3553, 3557)) + b((852, 856), (3554, 3574)) / b((860, 864), (3554, 3574))) / 2; print('square made lighter', round(k, 2), 'times')
im = np.clip(im * (1 + (k - 1) * cv2.GaussianBlur(sq, (0, 0), .6)[..., None]), 0, 255).astype(np.uint8)
os.makedirs(OUT, exist_ok=True); day = im[:, X0:X0 + W]; cv2.imwrite(OUT + 'day.png', day); print('day.png', day.shape)
# --- the evening. There is no official picture of it: these are two versions of day.png with only its light changed (studio/source),
# checked against it: all 49 storey lines within a pixel, no edge further off than that. Laid on it exactly; the first, with the second's lit windows added on the tower
def edges(a): g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32); g -= cv2.GaussianBlur(g, (0, 0), 6); return g / (np.sqrt(cv2.GaussianBlur(g * g, (0, 0), 12)) + 3)
E0, win = edges(day), cv2.createHanningWindow((128, 128), cv2.CV_32F); ev = []
for i in (1, 2):
    q = cv2.imread(f'{HERE}/../source/tower-evening-{i}.webp'); h, w = q.shape[:2]; E1 = edges(cv2.resize(q, (W, H), interpolation=cv2.INTER_AREA)); R = []
    for y in range(120, H - 120, 80):
        for x in range(120, W - 120, 80):
            c = np.s_[y - 64:y + 64, x - 64:x + 64]
            if np.abs(E0[c]).mean() > .35: (dx, dy), r = cv2.phaseCorrelate(E0[c].copy(), E1[c].copy(), win); r > .15 and R.append((x, y, dx, dy))
    R = np.array(R); A = np.c_[R[:, :2], np.ones(len(R))]; k = np.ones(len(R), bool)
    for _ in range(4): M = np.linalg.lstsq(A[k], R[k, 2:], rcond=None)[0]; e = np.hypot(*(R[:, 2:] - A @ M).T); k = e < max(.4, 2.5 * np.median(e))
    M = np.r_[M.T + np.float64([[1, 0, 0], [0, 1, 0]]), [[0, 0, 1]]]; S = np.float64([[w / W, 0, .5 * w / W - .5], [0, h / H, .5 * h / H - .5], [0, 0, 1]]); M = (S @ M @ np.linalg.inv(S))[:2]          # (whole numbers are the pixels' middles)
    ev.append(cv2.warpAffine(q, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)); print(f'evening {i}: {len(R)} patches, off by {np.median(np.hypot(R[:, 2], R[:, 3])):.2f}, after laying it on {np.median(e):.2f} pixels (90 %: {np.percentile(e, 90):.2f})')
a, b = (q.astype(np.float32) for q in ev); t = np.zeros((h, w), np.float32); cv2.fillPoly(t, [np.int32(np.float32([(1610, 236), (1868, 290), (1872, 1470), (1800, 1560), (1700, 1560), (1618, 1500)]) * [w / W, h / H])], 1); warm = lambda q: cv2.GaussianBlur(q[..., 2] - q[..., 0], (0, 0), 1.6)
m = np.clip((warm(b) - np.maximum(warm(a), 0) - 28) / 50, 0, 1); m = cv2.GaussianBlur(cv2.dilate(m, np.ones((5, 5))), (0, 0), 1.6) * cv2.GaussianBlur(t, (0, 0), 3); q = np.clip((a + (b - a) * m[..., None]) / 255, 0, 1) ** 2.2
# a little later in the evening: what daylight is left goes down, on the ground more than in the sky; the lamps keep theirs, and glow. A lamp: warm, and not much darker than by day
s = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); d = cv2.resize(day, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32); d = cv2.GaussianBlur(np.clip(d / 255, 0, 1) ** 2.2, (0, 0), 2); B, G, R = (q[..., i] for i in range(3)); m = s((np.minimum(R, G * 1.4) - 1.4 * B - .03) / .08) * s((R - .62 * d[..., 2]) / .10); m = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3))), (0, 0), 1.6)[..., None]
y = np.arange(h) / h; k = np.where(y < .415, .80 + .15 * s((y - .1) / .3), .95 - .36 * s((y - .415) / .09)).astype(np.float32)[:, None, None]; k = k + (1 - k) * .45 * cv2.GaussianBlur(t, (0, 0), 4)[..., None]          # (the tower itself keeps more: it is what one looks at)
g = q @ np.float32([.114, .587, .299]); o = (g[..., None] + (q - g[..., None]) * 1.08) * k * np.float32([1.05, 1, .95]); o = np.maximum(o * (1 - m) + q * 1.18 * m, 0); L = np.maximum(q * m - .10, 0); o += .42 * sum(cv2.GaussianBlur(L, (0, 0), r) * c for r, c in ((6, .5), (24, .32), (80, .18))); o = np.where(o > .8, .8 + .2 * (1 - np.exp(-(o - .8) / .2)), o)
cv2.imwrite(OUT + 'dusk.png', np.clip(o ** (1 / 2.2) * 255 + .5, 0, 255).astype(np.uint8)); print('dusk.png', o.shape)
for n, p in (('day', day), ('dusk', cv2.imread(OUT + 'dusk.png'))):          # for the site: a small copy that is there at once, then the large one
    for size, wh, q in (('s', (1366, 768), 80), ('l', (W, H), 84)): f = f'{HERE}/../../public/media/tower/{n}-{size}.webp'; cv2.imwrite(f, p if p.shape[1::-1] == wh else cv2.resize(p, wh, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, q]); print(os.path.basename(f), os.path.getsize(f) // 1024, 'KB')
f = f'{HERE}/../../public/media/tower/dusk-xl.webp'; cv2.imwrite(f, p, [cv2.IMWRITE_WEBP_QUALITY, 78]); print('dusk-xl.webp', os.path.getsize(f) // 1024, 'KB')          # in full, for big screens; the day has no more pixels than its large copy
if len(sys.argv) > 1:
    pairs = [np.vstack([q[y0:y1, x0:x1] for q in (src, im)]) for x0, y0, x1, y1 in ((103, 0, 743, 180), (3040, 0, 3573, 180), (103, 1772, 1063, 1952))]; w = max(q.shape[1] for q in pairs); cv2.imwrite(sys.argv[1], np.vstack([cv2.copyMakeBorder(q, 0, 6, 0, w - q.shape[1], cv2.BORDER_CONSTANT) for q in pairs]), [1, 92])
