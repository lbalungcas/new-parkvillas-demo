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
def curve(pts, n=8):
    """a smooth line through the points"""
    p = np.array([2 * np.array(pts[0]) - pts[1], *pts, 2 * np.array(pts[-1]) - pts[-2]], float); o = [tuple(pts[0])]
    for i in range(1, len(p) - 2):
        for t in np.arange(1, n + 1) / n: o.append(tuple(.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2 + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3)))
    return o
def neat(c):
    """a traced outline (its points close together) drawn anew: corners sharp, straight walls straight, round ones round"""
    c = np.asarray(c, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(np.r_[c, c[:1]], axis=0).T))]; n = max(24, int(d[-1])); u = np.arange(n) * d[-1] / n; c = np.stack([np.interp(u, d, np.r_[c[:, k], c[:1, k]]) for k in (0, 1)], 1)
    if cv2.contourArea(np.float32(c)) / d[-1] < 14: x = np.arange(-18, 19); f = np.exp(-x ** 2 / 50.); f /= f.sum(); return cv2.approxPolyDP(np.float32(np.stack([np.convolve(np.r_[c[-18:, k], c[:, k], c[:18, k]], f, 'valid') for k in (0, 1)], 1))[:, None], .45, True)[:, 0]          # a low wall: round ends
    k = min(16, n // 6); a, b = c - np.roll(c, k, 0), np.roll(c, -k, 0) - c; turn = np.abs(np.degrees(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1)))); at = [i for i in range(n) if turn[i] > 38 and turn[i] >= max(turn[(i + j) % n] for j in range(-k, k + 1))]
    at = [i for q, i in enumerate(at) if q == 0 or i - at[q - 1] > 3]
    if len(at) < 2: at = [0, n // 2] if not at else [at[0], (at[0] + n // 2) % n]; at.sort()
    runs = []
    for q, i in enumerate(at):
        j = at[(q + 1) % len(at)]; p = c[np.arange(i, j + (n if j <= i else 0) + 1) % n]; e = p[-1] - p[0]; l = math.hypot(*e); m = len(p)
        off = np.abs((p[:, 0] - p[0, 0]) * e[1] - (p[:, 1] - p[0, 1]) * e[0]) / max(l, 1e-6); w = p[min(m // 5, 14):max(m - min(m // 5, 14), min(m // 5, 14) + 2)]
        if off.max() < 4.2 and l > 9: g = w.mean(0); v = np.linalg.svd(w - g)[2][0]; v = v if v @ e > 0 else -v; runs.append((g, v, p))          # straight: its line
        else:
            s = min(22, m // 5); q_ = np.r_[2 * p[0] - p[s * 3:0:-1], p, 2 * p[-1] - p[-2:-s * 3 - 2:-1]] if m > s * 3 + 2 and s > 1 else None
            if q_ is not None: x = np.arange(-s * 3, s * 3 + 1); f = np.exp(-x ** 2 / (2 * s * s)); f /= f.sum(); p = np.stack([np.convolve(q_[:, k_], f, 'valid') for k_ in (0, 1)], 1)
            runs.append((None, None, p))
    o = []
    for q, (g, v, p) in enumerate(runs):
        h, w, r_ = runs[q - 1]; start = p[0]          # where two straight walls meet: their lines' crossing; a straight one and a round one: the straight one's line at that place
        if g is not None and h is not None and abs(v[0] * w[1] - v[1] * w[0]) > .3: t = ((g - h)[0] * v[1] - (g - h)[1] * v[0]) / (w[0] * v[1] - w[1] * v[0]); x = h + w * t; start = x if math.hypot(*(x - start)) < 14 else start
        elif g is not None: start = g + v * ((start - g) @ v)
        elif h is not None: start = h + w * ((start - h) @ w)
        o.append(start); o += [] if g is not None else [tuple(z) for z in cv2.approxPolyDP(np.float32(p[1:-1])[:, None], .45, False)[1:-1, 0]] if len(p) > 6 else []
    return o
def solid(l, lo, hi, amin):
    """what the drawing fills with its wall grey"""
    im = cv2.imdecode(np.fromfile(f'{SRC}/{FILES[l]}', np.uint8), 1).astype(int); g = im.mean(2); m = ((g >= lo) & (g <= hi) & (im.max(2) - im.min(2) < 10)).astype(np.uint8); m = cv2.medianBlur(m, 5); k = np.ones((5, 5), np.uint8); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, k), cv2.MORPH_OPEN, k)
    big = (cv2.GaussianBlur(cv2.resize(m * 255, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC), (0, 0), 2.2) > 127).astype(np.uint8); cs, h = cv2.findContours(big, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); o = []
    line = lambda q: [M(l, (x + .5) / 4 - .5, (y + .5) / 4 - .5) for x, y in neat(q[:, 0])]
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
# Level 3: the grey masses between the bent rooms as drawn, the square columns and the duct inside them closed; by hand, on the drawing's own lines, what the grey does
# not tell: the block between reception and lounge with its two closets, the showers' round screens, the low walls along the glass of sauna and steam room
HAND = lambda *p: Polygon(MS(3, p)).buffer(0)
BLOCK = HAND((510.6, 750.2), (510.6, 825.4), (494.6, 856.7), (595.3, 936), *curve([(597.6, 935.4), (601.4, 928.6), (610.7, 914.3), (616.4, 902), (622, 887.9), (625.7, 879.3), (630.7, 865), (634.3, 855), (635.7, 850.7)]),
    *curve([(635, 847.9), (623.6, 842.9), (610.7, 836.4), (602.1, 829.3), (595.7, 822.1), (590.7, 814.3), (587.6, 805), (586.4, 796.4), (586.1, 787), (585.4, 781.4), (583.6, 774.3), (581, 762.9), (580.4, 754.3), (582.1, 747.1), (585.7, 741.4), (590.7, 737.4), (595.7, 736.4)]),
    *curve([(597.9, 735), (603.6, 727.9), (610.7, 722.9), (620.7, 719.3), (632, 716.4)]), *curve([(634.7, 715.7), (633.6, 712), (631.4, 705), (628.6, 698.6), (625, 690), (620.7, 680), (616.4, 670.7), (611.4, 660), (605, 650), (598.6, 640)]), (597, 639), (594.3, 639), (494.4, 719.3))
SCREENS = [HAND(*curve([(477.5, 278), (478.1, 272.1), (479.3, 267.1), (482.9, 260.7), (487.9, 255), (493.6, 250), (500, 246.1), (505, 244.8)]), (531, 244.8), (531, 253.6), *curve([(526.4, 251.4), (520, 249.3), (512.9, 247.9), (506.4, 248.6), (500, 251.4), (493.6, 256.7), (488.6, 262.1), (485, 267.9), (483, 272.9), (482.4, 278)]), (481.6, 280.4), (480, 281.2), (478.3, 280.4)),
    HAND(*curve([(477.1, 1297), (477.6, 1302.9), (480, 1311.4), (484.3, 1318.6), (489.3, 1323.6), (496.4, 1328.6), (505, 1331.1)]), (536, 1331.1), (536, 1319), *curve([(529.3, 1322.4), (522.1, 1326), (514.3, 1327.6), (506.4, 1326.9), (500, 1324.3), (493.6, 1320), (487.9, 1314.3), (484.3, 1308.6), (482.9, 1301.4), (482.6, 1297)]), (481.6, 1295), (479.9, 1294.2), (478.2, 1295))]
LOW = [HAND(*curve([(307.9, 255.7), (320.7, 252.4), (339.3, 248.6), (360, 244.7)]), (415.7, 244.4), (418.4, 246.4), (417.1, 250), *curve([(383.6, 250.4), (360.7, 251.9), (342.1, 255.3), (322.1, 259), (308.6, 261.9)]), (305, 261), (304, 258.6)),
    HAND(*curve([(307.1, 1313.6), (320.7, 1316.4), (340, 1320.3), (359.3, 1323.3), (376.4, 1324.4), (392.1, 1325.1), (415.7, 1325.3)]), (418.4, 1328.6), (416.4, 1332.9), *curve([(396.4, 1332.6), (373.6, 1332.3), (360.7, 1331.7), (342.1, 1328.6), (322.1, 1324.3), (309.3, 1321.4)]), (304.3, 1319.6), (303.6, 1317))]
INSIDE = [HAND((557, 292), (618, 290), (618, 346), (584, 350), *curve([(580, 349.3), (572, 347.4), (565, 345.3), (559.5, 342.2), (554, 337), (549.5, 330.5), (547.4, 322)]), (552, 310)),
    HAND((552, 1268), *curve([(546.8, 1258), (548.3, 1249.5), (551.2, 1243), (555.5, 1237), (561, 1232.4), (567, 1229.6), (573, 1228), (580, 1226.6)]), (618, 1230), (618, 1290), (558, 1290)), px(3, (561, 240, 573, 308)),
    HAND((659.4, 647.6), (668, 647.6), (668, 662), (663.6, 660.6), (661, 655)), HAND((659.4, 924.5), (667, 924.5), (667, 910), (664, 910), (661.8, 916))]
# the straight rooms, exact: solid blocks, the rooms and doorways taken out of them, the thin walls put back in (closets behind flush panels stay
# closed, as the 360s show them: of the treatment rooms' side walls only the stone niche with the basin opens)
SOLID = [(549.5, 204.6, 582.2, 240), (560, 230, 582.2, 345), (575, 291.6, 780.9, 340), (650, 330, 780.9, 400), (664, 396, 780.9, 539.5), (775, 532.6, 881.2, 539.5), (872, 532.6, 881.2, 576), (664, 530, 712, 658), (700, 530, 732.4, 592), (659.6, 563, 667, 603), (876.7, 570, 881.2, 626), (890.5, 659.5, 938.4, 690), (666, 914, 755, 921.6), (758, 917.6, 766.3, 995),
    (659.6, 991.3, 700, 1006), (664, 991.8, 981, 1300), (819, 917, 862.5, 920.2), (838.7, 917, 862.5, 1001), (818, 985.8, 862.5, 1001), (549, 1290, 981, 1520), (618, 1240, 700, 1300), (532, 1505, 981, 1528), (532, 1345, 550, 1528), (532, 205, 550, 240), (932, 716, 945, 748)]
ROOMS = [(549, 150, 582.2, 204.6), (582.2, 150, 800, 291.6), (780.9, 150, 940, 532.6), (881.2, 500, 938.4, 659.5), (981.2, 990, 1010, 1530), (666.5, 420.5, 708.5, 530.8), (708, 420.5, 713, 530.8), (712.9, 407, 770, 530.8), (667, 530, 708, 539), (666.5, 538.5, 708, 654.2), (707, 544.3, 730.5, 587.5), (655, 603, 667, 647.6), (881.2, 650, 890.5, 685.5),          # upper: accessible change room, lockers, shaft
    (666.5, 921.6, 758, 991.8), (655, 924.5, 667, 988.3), (757, 936.3, 767, 977), (667, 991, 708, 1000), (666.5, 999.6, 722.5, 1057.6), (722, 1007.5, 744.6, 1050), (667, 1057, 707.6, 1066), (666.5, 1065.6, 758, 1182), (666.5, 1181, 708.2, 1245.8),          # lower: vestibule, lockers, change room
    (766.3, 917.6, 818, 992.6), (817, 920.2, 838.7, 985.8), (770.5, 991, 812, 1002), (766.3, 1001.2, 816.3, 1188.3), (815, 1001.2, 825, 1038.7), (824.5, 1001.2, 975.6, 1131.3), (835.8, 1139, 974.7, 1190), (845.8, 1187.2, 974.7, 1241), (905.2, 1240, 945.5, 1253), (946.8, 1242, 981.1, 1304.4),          # passage, staff, toilets
    (769.5, 1187, 815, 1198), (744.5, 1196.8, 838.7, 1290.7), (721, 1197.5, 745.5, 1243.6), (631.2, 1251.8, 745.5, 1290.7), (838, 1252.2, 846, 1290.3), (845.5, 1252.2, 946.8, 1304.4), (650.4, 1290, 694.7, 1299), (889.6, 1303, 933.7, 1312),          # lobby and the ways into the treatment rooms
    (565.3, 1352.8, 591, 1435.2), (755, 1354.2, 766, 1436.7), (765.3, 1298, 838.7, 1512.6), (875.4, 1481, 946.4, 1506.7), (862.6, 845, 870.9, 991.8), (862.6, 845, 945, 856.2), (870, 880.3, 938.3, 991.8)]
ROUND = [((590.2, 1298, 756.3, 1489.4), 14.5), ((845.5, 1311.5, 977, 1481.8), 17)]          # the treatment rooms, their corners rounded
LEAN = [(708.5, 420, 713, 447.6), (835, 1179.2, 903.2, 1187.2), (816, 1187, 845.8, 1196.8), (814.2, 1339.3, 839, 1345.6), (814.2, 1441.6, 839, 1448.8), (871, 856.2, 938.3, 880.3)]
def round_(r, k): q = px(3, r); k /= 42.06; return q.buffer(-k, join_style=2).buffer(k, quad_segs=10)
grey = solid(3, 196, 214, 160); long_ = next(w for w in grey if w.contains(Point(M(3, 511, 497)))); c = M(3, 0, 1574.5)[1] + M(3, 0, 0)[1]; low_ = Polygon([(x, c - y) for x, y in long_.exterior.coords])          # the low wall beside the pool: a label crosses the lower one
w = unary_union([w for w in grey if not w.intersects(BLOCK.buffer(-.3)) and not any(w.intersects(q) and w.area < 1.2 for q in LOW) and not (w.intersects(low_) and w.area < 2)] + [low_] + [BLOCK] + SCREENS + LOW + INSIDE + [px(3, r) for r in SOLID])
w = unary_union([w.difference(unary_union([px(3, r) for r in ROOMS] + [round_(*r) for r in ROUND] + [HAND((554.5, 337.8), (559.7, 342.7), (565, 345.9), (572, 348), (560, 352), (550, 345))]))] + [px(3, r) for r in LEAN]); J = dict(join_style=2, mitre_limit=3); walls[3] = w.buffer(.018, **J).buffer(-.05, **J).buffer(.032, **J)
# (its two change rooms have walls too thin and slanted to be read: drawn by hand here)
Z = lambda pts, up: Polygon([M(3, 350 + x / 6, 1575.3 - 850 - y / 6 if up else 850 + y / 6) for x, y in pts])
AROUND = [*curve([(0, 765), (60, 735), (150, 680), (225, 628), (300, 570), (420, 470)], 5), (715, 225), *curve([(735, 232), (900, 380), (1080, 550), (1265, 732)], 5), (1265, 750), (1097, 885), (1060, 843), (905, 980), *curve([(928, 1013), (870, 1055), (800, 1095), (720, 1128), (640, 1143), (560, 1138), (450, 1110), (300, 1055), (150, 1010), (0, 970)], 5)]
VOID = [(105, 800), (725, 275), (1115, 738), (1030, 805), (870, 943), (640, 1132), (492, 950), (632, 832), (600, 798), (308, 1043)]; GAP = [(1026, 801), (1064, 847), (909, 985), (866, 939)]
for up in (0, 1): walls[3] = walls[3].difference(Z(AROUND, up).buffer(.10).intersection(rect(M(3, 350, 0)[0], -30, 0, 30))).union(Z([(-40, 780)] + AROUND + [(-40, 958)], up).difference(Z(VOID, up)).difference(Z(GAP, up)))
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
