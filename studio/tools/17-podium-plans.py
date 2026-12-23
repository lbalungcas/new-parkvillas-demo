"""What the scenes of the three podium floors are built from, read off their shot lists: the walls and what is closed (metres), the closed roofs with the car
park's lines left faintly visible, the floor and rug pictures after the 360s.
   python -I 17-podium-plans.py <folder '12-23-26' with the shot lists> <work/podium folder>"""
import sys, os, json, math, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from podiumplan import *
from shapely.geometry import Polygon, box as rect, MultiPolygon, Point
from shapely.ops import unary_union
SRC, W = sys.argv[1:3]; os.makedirs(W, exist_ok=True); rng = np.random.default_rng(4)
def rings(g, amin=.004):
    """a shape as [outer line, holes] lists, metres"""
    g = [g] if g.geom_type == 'Polygon' else [q for q in getattr(g, 'geoms', []) if q.geom_type == 'Polygon']; f = lambda r: [[round(x, 4), round(y, 4)] for x, y in list(r.coords)[:-1]]
    return [[f(q.exterior), [f(h) for h in q.interiors if Polygon(h).area > amin]] for q in g if q.area > amin]
def px(l, r): (a, b), (c, d) = M(l, r[0], r[3]), M(l, r[2], r[1]); return rect(a, b, c, d)
def solid(l, lo, hi, amin):
    """what the drawing fills with its wall grey, outlines smooth to a pixel"""
    im = cv2.imdecode(np.fromfile(f'{SRC}/{FILES[l]}', np.uint8), 1).astype(int); g = im.mean(2); m = ((g >= lo) & (g <= hi) & (im.max(2) - im.min(2) < 10)).astype(np.uint8); m = cv2.medianBlur(m, 5); k = np.ones((5, 5), np.uint8); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, k), cv2.MORPH_OPEN, k)
    big = (cv2.GaussianBlur(cv2.resize(m * 255, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC), (0, 0), 2.2) > 127).astype(np.uint8); cs, h = cv2.findContours(big, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); o = []
    line = lambda q: [M(l, (x + .5) / 4 - .5, (y + .5) / 4 - .5) for x, y in cv2.approxPolyDP(q, 2.6, True)[:, 0].astype(float)]
    for i, c in enumerate(cs):
        if h[0][i][3] >= 0 or cv2.contourArea(c) / 16 < amin: continue
        hs = []; j = h[0][i][2]
        while j >= 0:
            if cv2.contourArea(cs[j]) / 16 > amin / 3: hs.append(line(cs[j]))
            j = h[0][j][0]
        o.append(Polygon(line(c), hs).buffer(0))
    return o
core = unary_union([rect(*r) for r in CORE + THIN]); pod = Polygon(PODIUM); inner = rect(-8.575, -4.51, 8.66, 5.58); out = {}
walls = {1: unary_union([px(1, r) for r in W1]), 2: unary_union([px(2, r) for r in W2] + [Polygon(MS(2, BEND2)).buffer(0)])}
# Level 3: the grey masses between the bent rooms as drawn, the square columns inside them closed
mir = lambda r: (r[0], 1577.2 - r[3], r[2], 1577.2 - r[1]); cols = [(559, 861, 627, 915), (559, 1228, 627, 1293)]; cols += [mir(r) for r in cols]; walls[3] = unary_union(solid(3, 196, 214, 160) + [px(3, r) for r in cols] + [px(3, (532, 1487, 981, 1528)), px(3, (532, 1345, 550, 1528)), px(3, (532, 205, 550, 240)), px(3, (932, 716, 945, 748))])
# (its two change rooms have walls too thin and slanted to be read: drawn by hand here; the closets behind the lounge closed)
Z = lambda pts, up: Polygon([M(3, 350 + x / 6, 1577.2 - 850 - y / 6 if up else 850 + y / 6) for x, y in pts]); C3 = lambda pts, up: Polygon([M(3, 200 + x / 2, 1577.2 - 760 - y / 2 if up else 760 + y / 2) for x, y in pts])
AROUND = [(0, 765), (60, 735), (150, 680), (225, 628), (300, 570), (420, 470), (540, 370), (640, 285), (715, 225), (735, 232), (900, 380), (1080, 550), (1265, 732), (1265, 750), (1097, 885), (1060, 843), (905, 980), (928, 1013), (870, 1055), (800, 1095), (720, 1128), (640, 1143), (560, 1138), (450, 1110), (300, 1055), (150, 1010), (0, 970)]
VOID = [(105, 800), (725, 275), (1115, 738), (1030, 805), (870, 943), (640, 1132), (492, 950), (632, 832), (600, 798), (308, 1043)]; GAP = [(1026, 801), (1064, 847), (909, 985), (866, 939)]
for up in (0, 1): walls[3] = walls[3].difference(Z(AROUND, up).buffer(.10).intersection(rect(M(3, 350, 0)[0], -30, 0, 30))).union(Z([(-40, 780)] + AROUND + [(-40, 958)], up).difference(Z(VOID, up)).difference(Z(GAP, up))).union(C3([(622, 40), (745, 40), (745, 160), (680, 250), (600, 188), (622, 130)], up))
room = {1: Polygon(MS(1, IN[1])), 2: Polygon(MS(2, IN[2])), 3: Polygon(MS(3, [(150, 205), (582, 205), (582, 292), (780, 292), (780, 533), (880, 533), (880, 573), (945, 573), (945, 1000), (981, 1000), (981, 1535), (532, 1535), (532, 1345), (150, 1345)]))}
front = {1: 1, 2: 2, 3: 3}
for l in (1, 2, 3):
    mass = (pod.union(rect(-19.15, 5.6, -18.3, 13.2)) if l == 1 else pod).difference(room[l]).difference(inner); mass = mass.difference(rect(-40, -13.4, -18.0, 14.3)) if l == 2 else mass
    w = walls[l].difference(inner).simplify(.006); w = w.intersection(rect(-40, -17.04, -7.4 if l == 3 else 12, 18.05)); out[NAME[l]] = dict(walls=rings(w), mass=rings(mass.buffer(0), .3)); print(NAME[l], len(out[NAME[l]]['walls']), 'walls', sum(len(p) for p, _ in out[NAME[l]]['walls']), 'points;', [round(Polygon(p).area) for p, _ in out[NAME[l]]['mass']], 'm2 closed')
out['core'] = rings(core); json.dump(out, open(W + '/plans.json', 'w'))
# --- the closed roof: pale stone, the car park's bays and columns as faint as a pencil line (they end where the drawing ends)
S = 48; X0, Y1, WD, HT = -19, 18.6, 43, 36.4; w, h = int(WD * S), int(HT * S); q = lambda x, y: (int((x - X0) * S * 8), int((Y1 - y) * S * 8))
def noise(w, h, cells, amp): return cv2.resize(rng.normal(size=(max(2, int(h / cells)) + 2, max(2, int(w / cells)) + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * amp
stone = 1 + noise(w, h, 240, .012) + noise(w, h, 60, .008) + noise(w, h, 7, .006) + noise(w, h, 2, .010)
for name in ('lounge', 'rooms', 'spa'):
    a = np.zeros((h, w), np.float32)
    def ln(x0, y0, x1, y1, k=1, t=3): cv2.line(a, q(x0, y0), q(x1, y1), k, t, cv2.LINE_AA, 3)
    for x in np.arange(X0 + 1.2, X0 + WD, 3.6): ln(x, -20, x, 20, .55, 2)          # the joints of the slabs
    for y in np.arange(-16.2, 19, 3.6): ln(-20, y, 30, y, .55, 2)
    if name != 'rooms':
        V = lambda x, y: M(1, x * 1.5, y * 1.5)
        for y0, y1 in ((145, 296), (890, 1040)):
            for x in (420, 492, 562, 641, 715, 801, 826, 907, 984, 1067, 1147): ln(*V(x, y0), *V(x, y1), .8, 3)
        for x in (420, 490, 562): ln(*V(x, 464), *V(x, 600), .8, 3)
        for x in (642, 801, 907, 1067):
            for y0, y1 in ((256, 295), (902, 940), (138, 155), (1051, 1068)): (u0, v0), (u1, v1) = V(x - 11, y0), V(x + 11, y1); cv2.polylines(a, [np.int32([q(u0, v0), q(u1, v0), q(u1, v1), q(u0, v1)])], True, 1.5, 4, cv2.LINE_AA, 3)
        for x0, x1 in ((433, 484), (503, 555), (572, 622), (662, 706), (735, 784), (838, 880), (928, 975), (995, 1045), (1090, 1137)):
            for y in (172, 1012): ln(*V(x0, y), *V(x1, y), 1.2, 6)
        for x0, x1, s in ((670, 775, 1), (1087, 1160, 1)):
            for y, d in ((357, -1), (385, 1), (813, -1), (841, 1)): b = x0 if d < 0 else x1; ln(*V(x0, y), *V(x1, y), 1, 4); ln(*V(b, y), *V(b - d * 20, y - 7), 1, 4); ln(*V(b, y), *V(b - d * 20, y + 7), 1, 4)
        a *= np.clip((11.2 - (X0 + np.arange(w) / S)) / 4, .0, 1)[None] * .75 + .25 * (a < .6)
    im = np.array([206, 199, 187], np.float32) * (stone * (1 - .16 * np.clip(cv2.GaussianBlur(a, (0, 0), .8), 0, 1.6)))[..., None]; cv2.imwrite(f'{W}/lid-{name}.jpg', np.clip(im[..., ::-1], 0, 255).astype(np.uint8), [1, 94])
json.dump(dict(x0=X0, y1=Y1, w=WD, h=HT), open(W + '/lid.json', 'w'))
# --- rugs after the 360s, 90 px a metre: the lounge's cream one with its fanned brown strokes, the dining table's worn grey and gold one, the lobby's plain one
def strokes(w, h, ang, n, l, t, soft_=.8):
    a = np.zeros((h, w), np.float32)
    for _ in range(n): x, y = rng.uniform(0, w), rng.uniform(0, h); g = math.radians(ang(x / w, y / h) + rng.normal() * 5); d = l * rng.uniform(.4, 1.6) / 2; cv2.line(a, (int((x - d * math.cos(g)) * 8), int((y + d * math.sin(g)) * 8)), (int((x + d * math.cos(g)) * 8), int((y - d * math.sin(g)) * 8)), float(rng.uniform(.35, 1)), int(rng.integers(1, t + 1)), cv2.LINE_AA, 3)
    return cv2.GaussianBlur(a, (0, 0), soft_)
def save(n, a): cv2.imwrite(f'{W}/{n}', np.clip(a[..., ::-1], 0, 255).astype(np.uint8), [1, 95])
w, h = 520, 760; c = np.array([221, 212, 200], np.float32); b = np.array([141, 118, 88], np.float32); s = strokes(w, h, lambda x, y: 62 + 70 * (x - .5) - 55 * (y - .5), 5200, 26, 3); dens = np.clip(.42 + noise(w, h, 150, .42) + noise(w, h, 50, .2), .04, 1); gold = np.clip(noise(w, h, 170, 1) - .35, 0, 1) * np.clip(noise(w, h, 5, .8) + .5, 0, 1)
save('rug-lounge.jpg', (c * (1 - (s * dens)[..., None] * .8) + b * (s * dens)[..., None] * .8) * (1 - gold[..., None] * .5) + np.array([176, 150, 106]) * gold[..., None] * .5 + noise(w, h, 2, 5)[..., None])
w, h = 470, 460; v = np.clip(.5 + noise(w, h, 90, .30) + noise(w, h, 26, .22) + cv2.GaussianBlur(noise(w, h, 3, .5), (0, 0), 1), 0, 1)[..., None]; g = np.clip(noise(w, h, 120, .8) + noise(w, h, 12, .4) - .1, 0, 1)[..., None]; rip = strokes(w, h, lambda x, y: 90, 3600, 18, 2)[..., None]
save('rug-dining.jpg', np.array([170, 161, 150]) * v + np.array([112, 105, 100]) * (1 - v) + np.array([46, 30, 2]) * g * .5 - rip * 22)
w, h = 420, 400; save('rug-lobby.jpg', np.array([196, 184, 166]) + noise(w, h, 2, 9)[..., None] + noise(w, h, 40, 3)[..., None])
w, h = 330, 400; k = noise(w, h, 2, 1); save('rug-spa.jpg', np.array([66, 59, 54]) + k[..., None] * 17 + np.clip(noise(w, h, 3, 1) - 1.1, 0, 1)[..., None] * 60)
# --- the spa's slate: rows of large slabs with slanted joints, no two alike
S = 60; w, h = 20 * S, 34 * S; a = np.zeros((h, w), np.float32); tone = np.zeros((h, w), np.float32); y = 0.
while y < h:
    r = rng.choice((.62, .70)) * S; x = -rng.uniform(0, 1.6) * S; cv2.line(a, (0, int(y * 8)), (w * 8, int(y * 8)), 1., 1, cv2.LINE_AA, 3); lean = 0
    while x < w: n = x + rng.uniform(1.0, 1.7) * S; l2 = rng.choice((0, 0, 0, .4, -.4, .6)) * r; cv2.fillPoly(tone, [np.int32([(x + lean, y), (n + l2, y), (n - l2, y + r), (x - lean, y + r)])], float(rng.normal())); cv2.line(a, (int((n + l2) * 8), int(y * 8)), (int((n - l2) * 8), int((y + r) * 8)), 1., 1, cv2.LINE_AA, 3); x, lean = n, l2
    y += r
rough = noise(w, h, 16, .5) + noise(w, h, 6, .4) + noise(w, h, 2.2, .35); f = 1 + tone * .07 + rough * .13 + noise(w, h, 90, .08); im = np.array([66, 63, 60], np.float32) * f[..., None] * (1 - .42 * np.clip(a, 0, 1))[..., None]; save('slate.jpg', im)
cv2.imwrite(W + '/slate-h.png', np.clip(128 + rough * 45 - a * 90, 0, 255).astype(np.uint8)); print('pictures', sorted(f for f in os.listdir(W) if f.endswith(('.jpg', '.png'))))
