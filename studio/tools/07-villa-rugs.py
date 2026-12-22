"""The official furnished plan with its sun, shadows and lamp light taken out.
   detail.png  the fine detail alone (seams, folds, weave, pile), 128 = no change: laid over the furniture
   rugs.jpg    the rugs in their own even colour, 116 px per metre
   python -I 07-villa-rugs.py <work/villa folder> [check picture]"""
import sys, numpy as np, cv2
from PIL import Image
W = sys.argv[1]; S = 2
D = np.asarray(Image.open(W + '/plan-dressed.png'))[..., :3].astype(np.float32); H, Wd = D.shape[:2]; L = np.log(D + 4)
def shade(l, sc=.32, ss=14):
    s = cv2.resize(l, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    for _ in range(3): s = cv2.bilateralFilter(s, 0, sc, ss / 2)
    return cv2.resize(s, (l.shape[1], l.shape[0]), interpolation=cv2.INTER_CUBIC)
g = L.mean(2); det = np.clip(128 + (g - shade(g)) * 160, 0, 255).astype(np.uint8); Image.fromarray(det).save(W + '/detail.png')
E = lambda cx, cy, a, b, ang=0: cv2.ellipse2Poly((int(cx * S), int(cy * S)), (int(a * S), int(b * S)), int(ang), 0, 360, 4)
R = lambda x0, y0, x1, y1: np.array([[x0 * S, y0 * S], [x1 * S, y0 * S], [x1 * S, y1 * S], [x0 * S, y1 * S]], np.int32)
out = D.copy()
for n, poly, col, k in [('living', R(1843, 448, 2077, 952), (190, 178, 160), 1.15), ('salon', E(1927, 1177, 166, 130, 8), (158, 149, 137), 1.2), ('primary', R(200, 912, 378, 1196), (196, 203, 214), 1.1),
                        ('bed2', R(268, 48, 400, 417), (44, 62, 82), 1.0), ('teal', E(333, 95, 63, 61), (96, 124, 126), 1.0), ('bed4', R(852, 1063, 1030, 1204), (158, 157, 155), 1.1), ('flex', R(1051, 952, 1305, 1130), (138, 147, 155), 1.2)]:
    x, y, w, h = cv2.boundingRect(poly); m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [poly - [x, y]], 1); l = L[y:y + h, x:x + w]
    q = np.stack([np.clip((l[..., c] - shade(l[..., c])) * k, -.55, .45) for c in range(3)], 2); a = np.exp(np.log(np.array(col, np.float32) + 4) + q) - 4
    if n == 'salon':   # the soft light and dark clouds of this rug
        r = np.random.default_rng(5); c = sum(cv2.resize(r.normal(size=(int(h / s) + 2, int(w / s) + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * v for s, v in ((90, .16), (38, .08), (16, .04))); a = a * np.exp(c)[..., None]
    out[y:y + h, x:x + w] = np.where(m[..., None] > 0, np.clip(a, 0, 255), out[y:y + h, x:x + w])
o = np.clip(out, 0, 255).astype(np.uint8); Image.fromarray(o).save(W + '/rugs.jpg', quality=94, subsampling=0)
if len(sys.argv) > 2:
    c = lambda x0, y0, x1, y1: cv2.resize(o[y0 * S:y1 * S, x0 * S:x1 * S], None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA)
    a, b, d = c(1760, 430, 2110, 1320), c(190, 40, 420, 930), c(1040, 930, 1310, 1140); d = np.vstack([d, c(840, 1050, 1110, 1230), np.zeros((a.shape[0], d.shape[1], 3), np.uint8)])[:a.shape[0]]; Image.fromarray(np.hstack([a, b, d])).save(sys.argv[2], quality=88)
