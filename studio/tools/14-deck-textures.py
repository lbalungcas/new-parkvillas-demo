"""The deck's floors in their real stone. Each 360 camera's own floor is laid out flat (a true view straight down), the light and the joints
are taken out, and slabs in the size of the 360s are laid again from random pieces of it, so nothing repeats.
   python -I 14-deck-textures.py <pano folder> <texture folder of the 3D app> <work/deck> [check]"""
import sys, os, numpy as np, cv2
P, TX, W = sys.argv[1:4]; os.makedirs(W, exist_ok=True); rng = np.random.default_rng(3); H = 1.35
def under(n, r=3.2, ppm=100):
    e = cv2.imread(f'{P}/dk{n}-d-8k.jpg'); h, w = e.shape[:2]; m = int(2 * r * ppm); y, x = np.mgrid[0:m, 0:m]; X, Z = (x - m / 2) / ppm, (m / 2 - y) / ppm; d = np.hypot(X, Z); u = ((np.degrees(np.arctan2(X, Z)) / 360 + .5) % 1 * w).astype(np.float32); v = ((90 + np.degrees(np.arctan2(H, d))) / 180 * h).astype(np.float32)
    return cv2.remap(e, u, np.minimum(v, h - 1), cv2.INTER_AREA, borderMode=cv2.BORDER_WRAP)
def even(p, s=45, joints=True):
    """light out and straight joint lines out; only the grain of the stone is left (one channel)"""
    if joints:
        g = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY); bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, np.ones((9, 9), np.uint8)); m = np.zeros_like(g)
        for k in (np.ones((1, 31), np.uint8), np.ones((31, 1), np.uint8)): m |= cv2.morphologyEx((cv2.GaussianBlur(bh, (0, 0), .8) > 13).astype(np.uint8), cv2.MORPH_OPEN, k)
        p = cv2.inpaint(p, cv2.dilate(m, np.ones((5, 5), np.uint8)), 4, cv2.INPAINT_TELEA)
    L = np.log(p.astype(np.float32).mean(2) + 4); d = L - cv2.GaussianBlur(L, (0, 0), s); return np.repeat(np.clip(d, -.7, .6)[..., None], 3, 2)
def slabs(src, tone, wm, lm, size=12.0, ppm=100, joint=(.55, 1), jit=.07, gain=1.0, along='x', tint=.012):
    n = int(size * ppm); out = np.zeros((n, n, 3), np.float32); a, b = max(int(wm * ppm), 4), max(int(lm * ppm), 4); sh, sw = src.shape[:2]; tone = np.log(np.array(tone[::-1], np.float32) + 4); y = 0; J = np.ones((n, n), np.float32)
    while y < n:
        x = -int(rng.integers(0, b)); 
        while x < n:
            hh, ww = min(a, n - y), b; q = src
            sy, sx = int(rng.integers(0, max(sh - a, 1))), int(rng.integers(0, max(sw - b, 1))); q = src[sy:sy + a, sx:sx + b]
            if q.shape[0] < a or q.shape[1] < b: q = cv2.resize(q, (b, a), interpolation=cv2.INTER_CUBIC)
            if rng.random() < .5: q = q[::-1]
            if rng.random() < .5: q = q[:, ::-1]
            x0, x1 = max(x, 0), min(x + b, n); out[y:y + hh, x0:x1] = (tone + rng.normal() * jit + rng.normal(size=3) * tint * .5 + q * gain)[:hh, x0 - x:x1 - x]; J[y:y + hh, x0:min(x0 + joint[1], n)] = joint[0] if x >= 0 else 1; x += b
        J[y:y + joint[1]] = joint[0]; y += a
    o = (np.exp(out) - 4) * J[..., None]; o = np.clip(o, 0, 255).astype(np.uint8); return o if along == 'x' else o.transpose(1, 0, 2)
a = under(11); green = even(a[250:470, 215:500]); g2 = even(under(10)[330:560, 268:365]); d13 = under(13); nz = lambda q: q / q.std() * .15; silver = nz(even(d13[120:430, 254:356], 40, False)); d24 = under(24); sil2 = nz(even(d24[40:590, 290:380], 40, False))
verde = cv2.imread(TX + '/marble_verde.jpg'); vd = even(cv2.resize(verde, (400, 400), interpolation=cv2.INTER_AREA), 60, False); d18 = under(18); lawn = d18[235:405, 40:590]
cv2.imwrite(W + '/green.jpg', slabs(green, (140, 150, 131), .30, .90, joint=(.6, 1), gain=.85, jit=.04), [1, 95])
cv2.imwrite(W + '/silver.jpg', slabs(np.vstack([silver, cv2.resize(sil2, (silver.shape[1], sil2.shape[0]))]), (120, 115, 113), .45, 1.3, joint=(.8, 1), gain=1.0, jit=.035), [1, 95])
cv2.imwrite(W + '/pale.jpg', slabs(np.vstack([silver, cv2.resize(sil2, (silver.shape[1], sil2.shape[0]))]), (190, 184, 178), .30, 1.3, joint=(.85, 1), gain=.6, jit=.02), [1, 95])
cv2.imwrite(W + '/pool.jpg', slabs(vd, (34, 58, 52), .30, .90, joint=(2.4, 1), jit=.12, gain=1.0), [1, 95])
L = np.log(lawn.astype(np.float32) + 4); L -= cv2.GaussianBlur(L, (0, 0), 30); lw = np.vstack([np.hstack([L, L[:, ::-1]]), np.hstack([L, L[:, ::-1]])[::-1]]); cv2.imwrite(W + '/lawn.jpg', np.clip(np.exp(lw * 1.0 + np.log(np.array([38, 92, 78], np.float32))) - 4, 0, 255).astype(np.uint8), [1, 95])
n = 1200; bd = np.zeros((n, n, 3), np.float32)          # composite boards of the lower deck, 14 cm
for i in range(0, n, 14):
    c = np.array([74, 90, 110], np.float32) * (1 + rng.normal() * .06); g = cv2.GaussianBlur(rng.normal(size=(14, n)).astype(np.float32), (0, 0), 9, sigmaY=.7) * 60; bd[i:i + 14] = (c + g[..., None])[:min(14, n - i)]; bd[i:i + 1] *= .35
cv2.imwrite(W + '/boards.jpg', np.clip(bd, 0, 255).astype(np.uint8), [1, 95])
terr = even(under(10)[330:600, 200:262] if False else under(11)[250:470, 215:500], 40); cv2.imwrite(W + '/terra.jpg', slabs(terr, (150, 98, 72), .15, .60, joint=(.6, 1), gain=.6), [1, 95])
if len(sys.argv) > 4: cv2.imwrite(sys.argv[4], np.vstack([np.hstack([cv2.imread(f'{W}/{k}.jpg')[:560, :560] for k in q]) for q in (('green', 'silver', 'pale'), ('pool', 'boards', 'terra'))]), [1, 88])
