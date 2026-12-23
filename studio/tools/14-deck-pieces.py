"""The deck's floor plan cut into pieces that lie beside each other, each on its own level: walks, steps down to the lawn, kerbs, ramp, sun deck;
and the outlines of the gym's machines, found where the plan differs from its emptied floor.
   python -I 14-deck-pieces.py <work/deck/plan>        after 14-deck-surfaces.py; writes pieces.json and raw.png"""
import sys, os, json, numpy as np, cv2
from shapely.geometry import Polygon, box, MultiPolygon
from shapely.ops import unary_union as U
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import deckplan as P
D = sys.argv[1]; pg = lambda p: Polygon(p).buffer(0); G = {}
def rings(g, least=12, eps=.15):
    """a shape as [outline, holes], without slivers"""
    g = g.buffer(-.4, join_style=2).buffer(.4, join_style=2).simplify(eps); o = []
    for q in (g.geoms if hasattr(g, 'geoms') else [g]):
        if isinstance(q, Polygon) and q.area > least: f = lambda r: [[round(x, 2), round(y, 2)] for x, y in list(r.coords)[:-1]]; o.append([f(q.exterior), [f(h) for h in q.interiors if Polygon(h).area > 4]])
    return o
F = {}
for k, p in P.FLOORS: F.setdefault(k, []).append(pg(p))
A = {k: U(v) for k, v in F.items()}; main, low, bld, pool = pg(P.MAIN), pg(P.LOWER), pg(P.BUILDING), pg(P.POOL); ramp, lawn = A['ramp'], A['lawn']; s1, s2 = F['stepgrass']; path = U([A['path'], A['path2'], A['path3']])
hedge = U([box(*q) for q, _ in P.HEDGES]); vine = U([pg(p) for p in P.VINES]); beds = {q[0]: pg(q[1]) for q in P.BEDS}; soil = U(list(beds.values()) + [hedge, vine]); close = lambda g, d: g.buffer(d, join_style=1).buffer(-d, join_style=1)
other = U([v for k, v in A.items() if k != 'pale']); pale = main.difference(U([other, bld, pool, soil, low]))
a = close(U([lawn, s1]), 6).difference(U([lawn, s1, s2])); b = close(U([s1, s2]), 6).difference(U([s1, s2, a, lawn])); c = close(U([s2, path]), 8).difference(U([s2, path, b, a, s1]))
slope = pale.intersection(box(440, 400, 735, 1690)).difference(U([a, b, c])); deck = main.difference(U([bld, pool, ramp, low, A['cabana'], A['pavilion'], lawn, s1, s2, a, b, slope, soil.difference(vine)]))
G.update(deck=deck, inside=bld, lawn=lawn, tread1=s1, tread2=s2, edge1=a, edge2=b, slope=slope, ramp=ramp, pool=pool, cabana=A['cabana'], pavilion=A['pavilion'], sundeck=A['sundeck'], lower=low.difference(U([A['sundeck'], ramp, main.difference(low)])))
flush = U([v for v in F['pale']])          # the marble lines of the terrace are no kerbs
K = {}
for n, q in beds.items():
    w = 4 if n in ('rail grass', 'bar east', 'changing east', 'gravel box', 'south-east', 'pavilion left', 'pavilion right', 'hedge foot') else 12.5; r = q.buffer(w, join_style=2, mitre_limit=2).difference(U([soil, bld, pool, ramp, flush.buffer(.3)])); r = r.intersection(U([pale, slope, low]).buffer(.4)) if n not in ('rail grass', 'south-east') else r.intersection(U([main, low])); K[n] = rings(r, 20)
S = {n: rings(q.difference(bld), 20) for n, q in beds.items()}
# --- the machines: what stands out from the emptied floor
im = cv2.resize((lambda x: (x[..., :3] * (x[..., 3:4] / 255.) + 60 * (1 - x[..., 3:4] / 255.)).astype(np.uint8))(cv2.imread(D + '/floor-plan-01.png', cv2.IMREAD_UNCHANGED)), (4096, 2048), interpolation=cv2.INTER_AREA); cv2.imwrite(D + '/raw.png', im); fl = cv2.imread(D + '/floor.png'); M = []
def shape(p, thr=20, least=60):
    x0, y0 = [int(min(q[i] for q in p)) - 4 for i in (0, 1)]; x1, y1 = [int(max(q[i] for q in p)) + 5 for i in (0, 1)]; a, b = im[y0:y1, x0:x1].astype(int), fl[y0:y1, x0:x1].astype(int); m = (np.abs(a - b).max(2) > thr).astype(np.uint8); g = np.zeros_like(m); cv2.fillPoly(g, [np.int32([(q[0] - x0, q[1] - y0) for q in p])], 1); m &= cv2.dilate(g, np.ones((5, 5), np.uint8)); m = cv2.resize(m * 255, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC); m = (cv2.GaussianBlur(m, (0, 0), 3) > 120).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8))
    o = []
    for q in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        if cv2.contourArea(q) > least * 16: o.append([[round(x0 + (v[0][0] + .5) / 4, 2), round(y0 + (v[0][1] + .5) / 4, 2)] for v in cv2.approxPolyDP(q, 2.2, True)])
    return o
for k, p in P.MACHINES: M.append([k, shape(p, 12)])
J = {k: rings(v) for k, v in G.items()}; json.dump(dict(floors=J, kerbs=K, soil=S, machines=M), open(D + '/pieces.json', 'w')); print({k: len(v) for k, v in J.items()}, 'kerbs', sum(map(len, K.values())), 'machines', [(k, len(v)) for k, v in M])
