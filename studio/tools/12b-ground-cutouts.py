"""Outlines of the cars, the furniture and the rocks in the official ground floor render (render pixels), and that render with its light
evened out at full size (objects-full.jpg) to lay over the modelled shapes.   python -I 12b-ground-cutouts.py <plan.jpg> <work/ground> [check]"""
import sys, json, numpy as np, cv2
from PIL import Image; Image.MAX_IMAGE_PIXELS = None
SRC, W = sys.argv[1:3]; F = np.asarray(Image.open(SRC).convert('RGB'))[:, :4500].copy(); B = F[..., ::-1].copy()
R = lambda cx, cy, l, w, a: cv2.boxPoints(((cx, cy), (l, w), a))
cars = dict(car1=(R(1838, 244, 540, 208, 0), R(1838, 244, 470, 150, 0)), car2=(R(628, 1544, 212, 524, 0), R(628, 1544, 150, 450, 0)), car3=(R(848, 2570, 570, 214, 7.5), R(848, 2570, 490, 150, 7.5)))
rocks = dict(rock1=(1310, 830, 120, 110), rock2=(1312, 1016, 110, 100), rock3=(1310, 1192, 110, 110), rock4=(2440, 2335, 110, 110), rock5=(1525, 2905, 190, 170), rock6=(375, 2785, 140, 130), rock7=(565, 2885, 150, 140), totem=(2503, 3240, 200, 190))
out = {}
def cut(name, outer, inner, it=6):
    x0, y0 = np.floor(outer.min(0) - 12).astype(int); x1, y1 = np.ceil(outer.max(0) + 12).astype(int); x0, y0 = max(x0, 0), max(y0, 0); im = B[y0:y1, x0:x1]; m = np.full(im.shape[:2], cv2.GC_BGD, np.uint8)
    cv2.fillPoly(m, [np.int32(outer - [x0, y0])], cv2.GC_PR_FGD); cv2.fillPoly(m, [np.int32(inner - [x0, y0])], cv2.GC_FGD); cv2.grabCut(im, m, None, np.zeros((1, 65)), np.zeros((1, 65)), it, cv2.GC_INIT_WITH_MASK)
    g = np.isin(m, (1, 3)).astype(np.uint8); g = cv2.morphologyEx(cv2.morphologyEx(g, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)), cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8)); c = max(cv2.findContours(g, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
    out[name] = (cv2.approxPolyDP(c, 1.2, True).reshape(-1, 2) + [x0, y0]).tolist()
for n, (o, i) in cars.items(): cut(n, o, i)
for n, (x, y, w, h) in rocks.items(): cut(n, R(x, y, w * 1.35, h * 1.35, 0), R(x, y, w * .42, h * .42, 0))
json.dump(out, open(W + '/cutouts.json', 'w'))
f = F.astype(np.float32); L = np.log(f + 6); s = cv2.resize(L, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
for _ in range(3): s = cv2.bilateralFilter(s, 0, .3, 9)
g = cv2.resize(s, (f.shape[1], f.shape[0]), interpolation=cv2.INTER_CUBIC).mean(2, keepdims=True); o = np.exp(L - np.clip((g - np.log(150.)) * .35, -.5, .4)) - 6; o = np.clip(o, 0, 255).astype(np.uint8); Image.fromarray(o).save(W + '/objects-full.jpg', quality=94, subsampling=0)
if len(sys.argv) > 3:
    t = []
    for n, p in out.items():
        q = np.array(p); x0, y0 = q.min(0) - 25; x1, y1 = q.max(0) + 25; x0, y0 = max(x0, 0), max(y0, 0); c = o[y0:y1, x0:x1].copy(); cv2.polylines(c, [q - [x0, y0]], True, (255, 0, 60), 2); k = min(430 / c.shape[1], 330 / c.shape[0]); c = cv2.resize(c, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); z = np.zeros((340, 440, 3), np.uint8); z[:c.shape[0], :c.shape[1]] = c; cv2.putText(z, n, (6, 334), 0, .6, (255, 255, 0), 1); t.append(z)
    while len(t) % 4: t.append(np.zeros_like(t[0]))
    Image.fromarray(np.vstack([np.hstack(t[i:i + 4]) for i in range(0, len(t), 4)])).save(sys.argv[3], quality=90)
