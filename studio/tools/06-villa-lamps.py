"""Where the villa's ceiling lights stand: a row along the walls (they draw the soft arches of light on them) and a loose
grid over the rest of each room, never over a wall. Writes lamps.json in metres, x to the right and y up, origin at the
middle of the plan.   python -I 06-villa-lamps.py <work/villa folder> [check picture]"""
import sys, os, json, math, numpy as np
from shapely.geometry import Polygon, Point, LineString, MultiPolygon
from shapely.ops import unary_union
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pvpaths import MAP
W = sys.argv[1]; A = MAP + 'src/data/'
plan = json.load(open(A + 'plan.json')); rooms = json.load(open(A + 'rooms.json'))['rooms']; PPM = 58
walls = []
for w in plan['walls']: walls.append(Polygon(w['o'], w['h']).buffer(0))
glass = []
for t in plan['thin']:
    c, l, th, a = t['c'], t['l'], max(t['t'], 3), math.radians(t['a']); u = np.array([math.cos(a), math.sin(a)]) * l / 2
    ln = LineString([(c[0] - u[0], c[1] - u[1]), (c[0] + u[0], c[1] + u[1])]).buffer(th / 2, cap_style=2)
    (glass if t.get('kind') == 'glass' else walls).append(ln)
solid = unary_union(walls)
interior = Polygon(plan['interior']).buffer(0)
OUT = {'outdoor'}
lamps = []; taken = []
def add(p, kind, power, ang, room):
    if any((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < (0.62 * PPM) ** 2 for q in taken): return
    if solid.distance(Point(p)) < 0.10 * PPM: return
    taken.append(p); lamps.append(dict(x=round((p[0] - 1178) / PPM, 3), y=round((678 - p[1]) / PPM, 3), k=kind, p=power, a=ang, r=room))
def along(poly, step, kind, power, ang, room):
    for g in (poly.geoms if isinstance(poly, MultiPolygon) else [poly]):
        if g.is_empty: continue
        L = g.exterior.length; n = max(2, round(L / step))
        for i in range(n):
            q = g.exterior.interpolate((i + .5) / n * L); add((q.x, q.y), kind, power, ang, room)
for r in rooms:
    if r['zone'] in OUT: continue
    P = Polygon(r['poly']).buffer(0).intersection(interior).difference(solid.buffer(1))
    if P.is_empty: continue
    parts = [g for g in (P.geoms if hasattr(P, 'geoms') else [P]) if g.area > 0.4 * PPM ** 2]
    for g in parts:
        ring = g.buffer(-0.42 * PPM)
        # the wall row only where the edge follows a wall (not across an opening or along the glass)
        for q in (ring.geoms if hasattr(ring, 'geoms') else [ring]):
            if q.is_empty: continue
            L = q.exterior.length; n = max(1, round(L / (1.35 * PPM)))
            for i in range(n):
                s = q.exterior.interpolate((i + .5) / n * L)
                if solid.distance(s) < 0.62 * PPM: add((s.x, s.y), 'wall', 1.0, 62, r['id'])
        x0, y0, x1, y1 = g.bounds; st = 1.75 * PPM
        nx, ny = max(1, round((x1 - x0) / st)), max(1, round((y1 - y0) / st))
        for i in range(nx):
            for j in range(ny):
                q = Point(x0 + (i + .5) / nx * (x1 - x0), y0 + (j + .5) / ny * (y1 - y0))
                if g.buffer(-0.35 * PPM).contains(q): add((q.x, q.y), 'spot', 1.25, 54, r['id'])
# lift lobby, corridors and rooms the room list does not name: one row through what is left of the inside
named = unary_union([Polygon(r['poly']).buffer(2) for r in rooms])
rest = interior.difference(solid.buffer(2)).difference(named)
for g in (rest.geoms if hasattr(rest, 'geoms') else [rest]):
    if g.area < 1.2 * PPM ** 2: continue
    x0, y0, x1, y1 = g.bounds; st = 1.5 * PPM
    for i in range(max(1, round((x1 - x0) / st))):
        for j in range(max(1, round((y1 - y0) / st))):
            q = Point(x0 + (i + .5) / max(1, round((x1 - x0) / st)) * (x1 - x0), y0 + (j + .5) / max(1, round((y1 - y0) / st)) * (y1 - y0))
            if g.buffer(-0.3 * PPM).contains(q): add((q.x, q.y), 'spot', 0.9, 58, 'other')
# whatever is still dark: any inside spot more than a metre and a half from a lamp
full = interior.difference(solid.buffer(1)); x0, y0, x1, y1 = full.bounds
for yy in np.arange(y0, y1, 12):
    for xx in np.arange(x0, x1, 12):
        q = Point(xx, yy)
        if solid.distance(q) > .28 * PPM and full.contains(q):
            seen = [t for t in taken if (t[0] - xx) ** 2 + (t[1] - yy) ** 2 < (1.7 * PPM) ** 2 and not solid.intersects(LineString([(xx, yy), t]))]
            if not seen: add((xx + 6, yy + 6) if solid.distance(Point(xx + 6, yy + 6)) > .28 * PPM else (xx, yy), 'spot', .8, 58, 'more')
json.dump(lamps, open(W + '/lamps.json', 'w')); import collections
print(len(lamps), collections.Counter(l['k'] for l in lamps), collections.Counter(l['r'] for l in lamps))
if len(sys.argv) > 2:
    from PIL import Image, ImageDraw
    im = Image.open(W + '/plan-dressed.png').convert('RGB').resize((2356, 1356)); q = ImageDraw.Draw(im)
    for l in lamps:
        x, y = l['x'] * PPM + 1178, 678 - l['y'] * PPM; c = (255, 60, 0) if l['k'] == 'wall' else (0, 120, 255); q.ellipse([x - 7, y - 7, x + 7, y + 7], fill=c)
    im.resize((1767, 1017)).save(sys.argv[2], quality=90)
