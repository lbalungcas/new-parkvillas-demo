"""What the living sky of the opening needs (src/tower/sky.ts): the clouds of the tower picture drift, everything built stays the picture itself.
   python -I 49-sky.py [check.jpg]
writes public/media/tower/  sky-free.webp   how freely the sky moves at each place: not at all at a roof or the horizon
                            sky-cut.webp    the tower's outline: there the sky lies behind it
                            sky-back-{day,dusk}.webp   the strip of sky the tower hides, filled in from both sides of it (tower_out in 42-film-mix.py)
and src/data/lamps.json: where lamps burn far off in the evening picture (they twinkle)"""
import os, sys, json, importlib.util
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + '/../../public/media/tower/'; W, H, SKY = 2731, 1536, 650          # the sky: the picture's upper 650 rows
_s = importlib.util.spec_from_file_location('mix', HERE + '/42-film-mix.py'); M = importlib.util.module_from_spec(_s); _s.loader.exec_module(M)
# the roofs and the horizon (in pixels of a 1366 wide picture); Park Villas is left out of it
SKYLINE = [(0, 284), (34, 284), (36, 298), (85, 304), (150, 304), (151, 200), (184, 200), (184, 166), (208, 166), (208, 200), (212, 200), (212, 112), (228, 66), (334, 66), (338, 42), (346, 42), (348, 54), (372, 54), (380, 80), (380, 126), (424, 126), (428, 272),
    (472, 272), (474, 308), (497, 308), (500, 316), (736, 316), (736, 290), (748, 290), (748, 304), (834, 304), (834, 286), (886, 286), (888, 300), (904, 300), (928, 298), (1030, 298), (1054, 304), (1056, 298), (1078, 298), (1080, 312), (1134, 312), (1136, 320), (1334, 318), (1334, 264), (1366, 264)]
SX0, SX1, SY0 = 1216, 1516, 160          # the strip round the tower
pic = {k: cv2.resize(cv2.imread(f'{HERE}/../work/tower/{k}.png'), (W, H), interpolation=cv2.INTER_AREA) for k in ('day', 'dusk')}
back = {k: np.clip(M.tower_out(p), 0, 255) for k, p in pic.items()}
for k, b in back.items(): f = f'{OUT}sky-back-{k}.webp'; cv2.imwrite(f, b[SY0:SKY, SX0:SX1].astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88]); print(os.path.basename(f), os.path.getsize(f) // 1024, 'KB')
# how freely: nought at what is built (and at the picture's edges), wholly from 180 pixels away
g = np.zeros((SKY // 2 + 1, W // 2 + 1), np.uint8); cv2.fillPoly(g, [np.int32(SKYLINE + [(1366, 0), (0, 0)])], 255); g = cv2.copyMakeBorder(g[:SKY // 2], 0, 1, 1, 1, cv2.BORDER_CONSTANT); d = cv2.distanceTransform(g, cv2.DIST_L2, 5)[:-1, 1:-1] - 3
f = np.clip(d / 90, 0, 1); f = f * f * (3 - 2 * f) * .55 + f * .45; f = cv2.GaussianBlur(f.astype(np.float32), (0, 0), 6) * np.clip(d / 12, 0, 1); f = cv2.resize(f, (W // 8, SKY // 8), interpolation=cv2.INTER_AREA); cv2.imwrite(OUT + 'sky-free.webp', np.uint8(f * 255 + .5), [cv2.IMWRITE_WEBP_QUALITY, 101])
# the outline: along the tower's own slab edges (tower.json, from 47-tower-camera.py)
E = json.load(open(HERE + '/../../src/data/tower.json'))['edges']; e = E[0]; X = np.linspace(e['x0'], e['x1'], len(e['y']))
P = [(x, y - 3.4) for x, y in zip(X, e['y'])] + [(q['x1'], q['y'][-1]) for q in E[1:25]] + [(q['x0'], q['y'][0]) for q in E[24:0:-1]]; a = np.zeros((SKY - SY0, SX1 - SX0), np.uint8)
cv2.fillPoly(a, [np.int32(np.round((np.float32(P) - (SX0 - .5, SY0 - .5)) * 16))], 255, cv2.LINE_AA, 4); a = a / 255.; a = np.clip(cv2.GaussianBlur(cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))), (0, 0), .7), 0, 1); cv2.imwrite(OUT + 'sky-cut.webp', np.uint8(a * 255 + .5), [cv2.IMWRITE_WEBP_QUALITY, 101])
# the lamps far off: small, bright and warm in the evening picture, and not so by day; none on or beside the towers in front
p, q = (pic[k].astype(np.float32) for k in ('dusk', 'day')); B, _, R = cv2.split(p); b = cv2.GaussianBlur(np.minimum(R, 255) - .55 * B - np.maximum(q[..., 2] - q[..., 0], 0), (0, 0), .8); b -= cv2.GaussianBlur(b, (0, 0), 6); top = (b == cv2.dilate(b, np.ones((15, 15)))) & (b > 26)
y, x = np.nonzero(top); k = (y > 610) & (y < 1010) & ((x < 300) | (x > 1000)) & ((x < 1235) | (x > 1500)) & (x < 2640); x, y = x[k], y[k]; o = np.argsort(-b[y, x])[:110]; o = o[np.lexsort((x[o], y[o]))]
json.dump([[int(x[i]), int(y[i]), round(float(min(1, b[y[i], x[i]] / 110)), 2)] for i in o], open(HERE + '/../../src/data/lamps.json', 'w'), separators=(',', ':')); print(len(o), 'of', len(x), 'lamps')
for q in ('free', 'cut'): print(f'sky-{q}.webp', os.path.getsize(f'{OUT}sky-{q}.webp') // 1024, 'KB')
if len(sys.argv) > 1:
    c = pic['day'][SY0:SKY, SX0:SX1]; u = lambda x: cv2.cvtColor(np.uint8(x * 255), cv2.COLOR_GRAY2BGR); v = pic['day'][:SKY] * .35; v[..., 2] += cv2.resize(f, (W, SKY), interpolation=cv2.INTER_CUBIC) * 165
    q = np.hstack([c, u(a), np.uint8(c * (1 - a[..., None])), np.uint8(c * a[..., None]), np.uint8(back['day'][SY0:SKY, SX0:SX1]), np.uint8(back['dusk'][SY0:SKY, SX0:SX1])]); v = cv2.resize(np.clip(v, 0, 255).astype(np.uint8), (q.shape[1], round(SKY * q.shape[1] / W)), interpolation=cv2.INTER_AREA); cv2.imwrite(sys.argv[1], np.vstack([q, v]), [1, 92])
