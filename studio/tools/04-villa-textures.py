"""From the two official plan renders (furnished, bare), laid on the model's coordinates by 03-plan-register.py:
   objects.png       what is furniture or a rug: where the furnished render does not show the bare floor under another light
   floor-bare.jpg    the bare floor with the light of the render taken out (its sun patches and shadows), 116 px per metre
   python -I 04-villa-textures.py <work folder>"""
import sys, os, json, numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pvpaths import MAP
W = sys.argv[1]; S = 2
D = np.asarray(Image.open(os.path.join(W, 'plan-dressed.png'))).astype(np.float32); B = np.asarray(Image.open(os.path.join(W, 'plan-bare.png'))).astype(np.float32)
al = (B[..., 3] > 250) & (D[..., 3] > 250); D, B = D[..., :3], B[..., :3]
lin = lambda a: ((a / 255 + 0.055) / 1.055) ** 2.4 * (a > 10) + a / 255 / 12.92 * (a <= 10)
enc = lambda a: np.clip(np.where(a > 0.0031308, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055, a * 12.92), 0, 1) * 255
# --- objects: the ratio of the two renders is smooth where both show the same floor, and broken up where they do not
R = np.log((D + 6) / (B + 6)); g = R.mean(2)
def lstd(x, k): m = cv2.blur(x, (k, k)); return np.sqrt(np.maximum(cv2.blur(x * x, (k, k)) - m * m, 0))
hf = lstd(g - cv2.GaussianBlur(g, (0, 0), 6), 9)
chroma = np.abs(R - g[..., None]).max(2); chroma = cv2.blur(chroma, (5, 5))
ob = ((hf > 0.075) | (chroma > 0.11)) & al
ob = cv2.morphologyEx(ob.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (9, 9)))
ob = cv2.morphologyEx(ob, cv2.MORPH_OPEN, cv2.getStructuringElement(2, (7, 7)))
n, lab, st, _ = cv2.connectedComponentsWithStats(ob); keep = st[:, 4] > 260; keep[0] = False; ob = keep[lab].astype(np.uint8)
Image.fromarray(ob * 255).save(os.path.join(W, 'objects.png'))
# --- the plan's floor zones and walls
A = MAP + 'src/data/'
zones = json.load(open(A + 'floors.json'))['zones']; plan = json.load(open(A + 'plan.json'))
H, Wd = ob.shape; P = lambda q: np.round(np.array(q, np.float64) * S + (S - 1) / 2).astype(np.int32)
def fill(polys):
    m = np.zeros((H, Wd), np.uint8)
    for p in polys:
        t = np.zeros_like(m); cv2.fillPoly(t, [P(p['o'])], 1)
        for h in p['h']: cv2.fillPoly(t, [P(h)], 0)
        m |= t
    return m
wall = fill(plan['walls'])
for t in plan['thin']:
    b = cv2.boxPoints(((t['c'][0] * S, t['c'][1] * S), (t['l'] * S, max(t['t'], 3) * S), t['a'])); cv2.fillPoly(wall, [np.int32(b)], 1)
wall = cv2.dilate(wall, np.ones((9, 9), np.uint8))
Lb, Ld = lin(B), lin(D)
out = Lb.copy(); zid = np.zeros((H, Wd), np.uint8)
white = (B.min(2) > 215).astype(np.uint8); white = cv2.dilate(white, np.ones((5, 5), np.uint8))      # the drawn outlines of doors and glass
for i, z in enumerate(zones):
    m = fill(z['polys']); zid[m > 0] = i + 1
    ok = ((m > 0) & (wall == 0) & (white == 0) & al).astype(np.float32)
    if z['mat'] in ('floor-marble', 'floor-herring', 'floor-dark'): sig = 60
    else: sig = 22
    # where the furnished render sees the same floor in better light, take it
    src = np.log(np.maximum(Lb, 2e-3))
    def soft(x, w, s): k = cv2.GaussianBlur(w, (0, 0), s) + 1e-4; return cv2.GaussianBlur(x * w[..., None], (0, 0), s) / k[..., None]
    ill = soft(src, ok, sig); tgt = np.array([np.percentile(src[..., c][ok > 0], 62) for c in range(3)])
    new = np.exp(src - ill + tgt)
    # planks keep a little of their own tone (the wide blur follows light, not wood)
    out[m > 0] = new[m > 0]
    print(z['id'], z['mat'], 'target sRGB', np.round(enc(np.exp(tgt))).astype(int).tolist(), 'light range', np.round(np.exp(np.percentile(ill[..., 1][ok > 0], [3, 50, 97])) / np.exp(tgt[1]), 2).tolist())
bad = ((white > 0) & (wall == 0) & (zid > 0)).astype(np.uint8)
o8 = enc(out).astype(np.uint8); o8 = cv2.inpaint(o8, bad, 4, cv2.INPAINT_TELEA)
Image.fromarray(o8).save(os.path.join(W, 'floor-bare.jpg'), quality=95, subsampling=0); Image.fromarray(zid).save(os.path.join(W, 'zones.png'))
T = sys.argv[2] if len(sys.argv) > 2 else None
if T:
    s = np.hstack([D[600:2000, 3150:4500], np.repeat(ob[600:2000, 3150:4500, None] * 255, 3, 2), o8[600:2000, 3150:4500]]).astype(np.uint8); Image.fromarray(s).resize((s.shape[1] // 2, s.shape[0] // 2), Image.LANCZOS).save(T, quality=92)
