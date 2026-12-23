"""The main amenity deck on level 5 after its accurate floor plan (FLOOR PLAN_01): every wall, floor, bed, tree and chair stands where the plan has it, on
the plan's own surfaces with the daylight taken out (14-deck-surfaces.py), so that the rendered light can move through the day. Heights come from the 360s:
the lawn lies three steps below the walks, the sun deck 1.2 m below the pool, the green walls are a storey high.
All positions are pixels of the plan (deckplan.py); M turns them into metres of the building.
   blender -b --factory-startup -P 15-deck-scene.py"""
import bpy, sys, os, math, json, random, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pvlib import *; from pvplants import unit; import deckplan as K
W = WORK + 'deck/'; G = W + 'plan/'; M = K.M; MP = lambda p: K.M(*p); CUT = 2.6; PX = K.SX; F, Sx, A, L_ = 'floor', 'shell', 'furn', 'lamps'; rnd = random.Random(8); rng = np.random.default_rng(8)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; J = json.load(open(G + 'pieces.json')); WA = json.load(open(G + 'walls.json')); [coll(c) for c in (F, Sx, A, 'planting', L_)]
# --- surfaces
TG, TV, TS = 1.4, .85, .88          # the plan's colours are those of a finished picture: this undoes its curve, so that they come out alike after ours (11-grade.py)
def tn(h, k=1): v = srgb(h); l = .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; return tuple(TV * k * max(l + .78 * (c - l), 0) ** TG for c in v)
def paint(name, h, *a, k=1, **q): return principled(name, tn(h, k), *a, **q)
def pic(name, f, gain=1, sat=1, **k):
    m = picture(name, G + f, -K.OX, K.OY, 4096 * K.SX, 2048 * K.SY, gain=TV * gain, sat=TS * sat, **k); t = m.node_tree; i = next(q for q in t.nodes if q.type == 'TEX_IMAGE'); h = next(q for q in t.nodes if q.type == 'HUE_SAT'); g = t.nodes.new('ShaderNodeGamma'); g.inputs['Gamma'].default_value = TG; t.links.new(i.outputs['Color'], g.inputs['Color']); t.links.new(g.outputs['Color'], h.inputs['Color']); return m
out = pic('d-plan', 'floor.png', rough=.6, spec=.3, bump=.25); ins = pic('d-planin', 'floor.png', rough=.4, spec=.35, bump=.05); tops = pic('d-tops', 'tops.png', rough=.45, spec=.35); raw = pic('d-raw', 'raw.png', gain=2.1, rough=.5, spec=.3); lawnm = noise_bump(pic('d-lawn', 'floor.png', rough=.95, spec=.1), 60, .9, .03)
side = mottled(noise_bump(paint('d-side', '#aab2b1', .6), 24, .15, .004), tn('#ccd1cf'), 5); soil = noise_bump(paint('d-soil', '#33291e', 1), 18, .8, .03); cap = paint('w-cap', '#eceded', .8); plaster = noise_bump(paint('d-plaster', '#a59f94', .9), 14, .1, .004); frame = paint('d-frame', '#e2e3e1', .5)
TEX = APP + 'public/tex/'; clad = uv_image('d-clad', TEX + 'stone_moca.jpg', .7, 2.2, TEX + 'stone_moca_n.jpg', .3, .30, .6); teak = uv_image('d-teak', TEX + 'wood_teak.jpg', .5, 1.0, TEX + 'wood_teak_n.jpg', .3, .72, .55); pinew = paint('d-pine', '#c9ab7c', .5); bronze = noise_bump(paint('d-bronze', '#6a5c50', .42, .3), 30, .08, .003); black = paint('d-black', '#2b2a2a', .5); steel = principled('d-steel', '#8f9090', .3, .9)
fab = lambda n, h, sc_=160, st=.4: noise_bump(paint(n, h, .95), sc_, st, .003); cream = fab('d-cream', '#ddd6ca'); snow = fab('d-snow', '#f0f1ef'); grey = fab('d-grey', '#cfcec8'); weave = fab('d-weave', '#927c5e', 70, .9); rope = fab('d-rope', '#a89272', 90, .9); olive = paint('d-olive', '#b3b088', .45); white = paint('d-white', '#f2f3f1', .4); mint = fab('d-mint', '#aed3c4', 120, .3); terra = paint('d-terra', '#b87a5c', .55); sage = fab('d-sage', '#bcb596', 120, .35); sagec = fab('d-sagec', '#c6cab4', 60, .6); shellm = fab('d-tub', '#dadad5', 140, .3); shellg = fab('d-tubg', '#a3aaa4', 140, .3); hexm = paint('d-hex', '#66716a', .5); darkc = fab('d-darkc', '#353233', 80, .6); sculpt = noise_bump(paint('d-sculpt', '#c4917a', .5), 20, .3, .01); wood2 = paint('d-wood2', '#7c5a42', .55)
led = glow(paint('d-led', '#cfc3ae', .6), (1, .74, .44), 7); shine = glow(paint('d-shine', '#8a7d68', .4), (1, .72, .42), 9)
glass = bpy.data.materials.new('d-glass'); glass.use_nodes = True; t = glass.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .02; tr = t.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.90, .94, .93, 1); mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .12; t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(b.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], t.nodes['Material Output'].inputs['Surface'])
def pool_mat(name, deep, gain=1.0):
    """the plan's own tiles seen through still water: the picture bent a little by the ripples, a wet mirror on top"""
    m = pic(name, 'floor.png', rough=.03, spec=.5, gain=gain); t = m.node_tree; b = t.nodes['Principled BSDF']; g = t.nodes.new('ShaderNodeNewGeometry'); n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.6; n.inputs['Detail'].default_value = 3; t.links.new(g.outputs['Position'], n.inputs['Vector'])
    u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .16; u.inputs['Distance'].default_value = .05; t.links.new(n.outputs[0], u.inputs['Height']); t.links.new(u.outputs[0], b.inputs['Normal'])
    mp = next(q for q in t.nodes if q.type == 'MAPPING'); v = t.nodes.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY_ADD'; v.inputs[1].default_value = (deep, deep, 0); s = t.nodes.new('ShaderNodeVectorMath'); s.operation = 'SUBTRACT'; s.inputs[1].default_value = (.5, .5, .5); t.links.new(n.outputs['Color'], s.inputs[0]); t.links.new(s.outputs[0], v.inputs[0]); t.links.new(g.outputs['Position'], v.inputs[2]); t.links.new(v.outputs[0], mp.inputs[0]); return m
shallow = glow(pool_mat('d-shallow', .06, .78), (.10, .46, .40), .016); deepw = glow(pool_mat('d-deep', .10, .72), (.08, .42, .40), .011); stepw = glow(pool_mat('d-step', .04, .85), (.10, .46, .40), .02)
# --- ways to put the plan's shapes on their level
def within(x, y, r):
    """which points lie inside the outline"""
    r = np.asarray(r, float); q = np.roll(r, 1, 0); o = np.zeros(np.shape(x), bool)
    for (ax, ay), (bx, by) in zip(r, q):
        if ay != by: o ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return o
def edge(x, y, r, closed=True):
    """how far points are from a line"""
    r = np.asarray(r, float); a, b = (r, np.roll(r, -1, 0)) if closed else (r[:-1], r[1:]); d = np.full(np.shape(x), 1e9)
    for p, q in zip(a, b): v = q - p; t = np.clip(((x - p[0]) * v[0] + (y - p[1]) * v[1]) / max(v @ v, 1e-12), 0, 1); d = np.minimum(d, np.hypot(x - p[0] - t * v[0], y - p[1] - t * v[1]))
    return d
def lay(shapes, z, m, name='lay'): return [flat(name, [[MP(p) for p in o]] + [[MP(p) for p in h] for h in hs], z, m, F) for o, hs in shapes]
def rise(name, shapes, z0, z1, m=side, top=out, c=Sx): [extrude(name, o, hs, z0, z1, m, top, c, MP) for o, hs in shapes]
def sheet(shapes, zf, m, name='sheet', step=5):
    """a floor that is not level: small squares over the shape, every corner at its own height"""
    for o, hs in shapes:
        q = np.asarray(o); x0, y0 = q.min(0) - 2; x1, y1 = q.max(0) + 2; X, Y = np.meshgrid(np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step)); C = within(X[:-1, :-1] + step / 2, Y[:-1, :-1] + step / 2, o) | (edge(X[:-1, :-1] + step / 2, Y[:-1, :-1] + step / 2, o) < step * .5); Z = zf(X, Y); w = X.shape[1]; i = np.argwhere(C); a = i[:, 0] * w + i[:, 1]; V = np.stack([X * K.SX - K.OX, K.OY - Y * K.SY, Z], -1).reshape(-1, 3); mesh_obj(name, V.tolist(), np.stack([a + w, a + w + 1, a + 1, a], 1).tolist(), m, F, smooth=True)
def skirt(line, z0, z1, m=side, closed=False):
    """an upright wall along a line; z1 may be a height for every point"""
    q = [MP(p) for p in line] + ([MP(line[0])] if closed else []); z = z1 if hasattr(z1, '__len__') else [z1] * len(q); V = [v for p, h in zip(q, z) for v in ((*p, z0), (*p, h))]; mesh_obj('skirt', V, [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(len(q) - 1)], m, Sx)
def band(line, a, b):
    """the strip beside a line from a to b pixels off it"""
    n = len(line); l = []; r = []
    for i, (x, y) in enumerate(line): p, q = line[max(i - 1, 0)], line[min(i + 1, n - 1)]; dx, dy = q[0] - p[0], q[1] - p[1]; k = math.hypot(dx, dy) or 1; l.append((x - dy / k * a, y + dx / k * a)); r.append((x - dy / k * b, y + dx / k * b))
    return l + r[::-1]
def bar(x0, y0, x1, y1, z0, z1, m, c=Sx, name='bar', bevel=0): (a, b), (p, q) = M(x0, y0), M(x1, y1); return box(name, (a + p) / 2, (b + q) / 2, abs(p - a), abs(q - b), z0, z1, 0, m, c, px=False, bevel=bevel)
def pane(line, z0, z1, top=bronze, r=.022, post=0):
    """a glass rail with its hand rail"""
    q = [MP(p) for p in line]; V = [(*p, z) for p in q for z in (z0, z1)]; mesh_obj('rail', V, [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(len(q) - 1)], glass, Sx); tube('top', [(*p, z1 + .01) for p in q], r, top, Sx, smooth=False)
# --- the ground, level by level
Z = J['floors']; LAWN, LOW = -.42, -1.2; lay(Z['deck'], 0, out); lay(Z['inside'], .012, ins); lay(Z['lawn'], LAWN, lawnm); lay(Z['tread1'], LAWN + .135, lawnm); lay(Z['tread2'], LAWN + .275, lawnm); rise('edge', Z['edge1'], LAWN - .1, LAWN + .14); rise('edge', Z['edge2'], LAWN - .1, LAWN + .28)
dk = [s[0] for s in Z['deck']]; lw = Z['lawn'][0][0]
def slope(X, Y): a = np.where(within(X, Y, lw), 0, edge(X, Y, lw)); b = np.min([np.where(within(X, Y, r), 0, edge(X, Y, r)) for r in dk], 0); return LAWN * b / np.maximum(a + b, 1e-6)
sheet(Z['slope'], slope, out)
RL = np.array([(2889, 1611), (2889, 1828), (3280, 1828), (3280, 1705), (3565, 1705)], float); RT = np.cumsum([0, *np.hypot(*np.diff(RL, axis=0).T)])
def ramp(X, Y):
    """the ramp's height: down 1.2 m along its middle line"""
    X, Y = np.asarray(X, float), np.asarray(Y, float); best = np.full(X.shape, 1e9); s = np.zeros(X.shape)
    for i in range(4): v = RL[i + 1] - RL[i]; t = np.clip(((X - RL[i][0]) * v[0] + (Y - RL[i][1]) * v[1]) / (v @ v), 0, 1); d = np.hypot(X - RL[i][0] - t * v[0], Y - RL[i][1] - t * v[1]); s = np.where(d < best, RT[i] + t * np.hypot(*v), s); best = np.minimum(best, d)
    return LOW * s / RT[-1]
sheet(Z['ramp'], ramp, out); rp = [(2853, 1611), (2853, 1860), (3312, 1860), (3312, 1738), (3565, 1738)]; ri = [(2925, 1611), (2925, 1795), (3247, 1795), (3247, 1672), (3565, 1672)]; [skirt(q, LOW - .1, .02) for q in (rp, ri)]
lay(Z['sundeck'], LOW, out); lay(Z['lower'], LOW + .004, out); skirt([(3398, 249), (3785, 249)], LOW, .06); skirt([(3567, 1757), (3806, 1757)], LOW, .06); skirt([(3570, 322), (3606, 345), (3628, 390), (3628, 1602), (3612, 1648), (3567, 1674)], LOW, -.02)
for i in range(7): x = 3398 + i * 18.3; rise('stair', [[K.rect(x, 252, x + 18.3 + (3 if i < 6 else 0), 336), []]], LOW - .1, -.005 - i * .171)
rise('parapet', [[band(K.RAIL_E, 3, 23), []]], LOW - .2, LOW + .42, side, raw); rise('parapet', [[band(K.RAIL_E, 23, 34), []]], LOW - .2, LOW + .12); pane(K.RAIL_E, LOW + .42, LOW + 1.35, bronze, .03)
for k, h in (('cabana', .10), ('pavilion', .10)): rise(k, Z[k], -.1, h)
rise('parapet', [[K.rect(838, 173, 2968, 184), []], [K.rect(3260, 173, 3688, 184), []], [K.rect(838, 1908, 3374, 1917), []]], -.2, 2.82); rise('parapet', [[K.rect(838, 184, 849, 394), []], [K.rect(838, 1696, 849, 1908), []]], -.2, 1.1); rise('foot', [[K.rect(849, 219.5, 2966, 226), []], [K.rect(3262, 219.5, 3682, 226), []], [K.rect(860, 1868, 3318, 1876), []]], -.2, .42)
g0 = [(846, 401), (690, 401), *K.RAIL_W, (690, 1689), (846, 1689)]; pane(g0, -.4, .85, steel, .018); rise('parapet', [[band(K.RAIL_W, 0, 14), []]], -.9, -.12)
# --- the bronze frame outside the front garden; it belongs to the storey below and comes into the films as that one leaves ('trellis')
n0 = set(bpy.data.objects); extrude('trellis', K.PERGOLA, [], -1.75, -.85, bronze, out, Sx, MP); [extrude('trellis', K.rect(a, y - 18.5, b, y + 18.5), [], -1.6, -.92, bronze, out, Sx, MP) for y, a, b in K.CROSS]
for o in set(bpy.data.objects) - n0: o['trellis'] = 1
# --- the pool: water a hand below its rim, planters and marble islands in it
lay([[K.POOL, []]], -.05, deepw); lay([[K.rect(2976, 350, 3181, 671), []], [K.rect(2976, 1456, 3195, 1609), []]], -.049, shallow); lay([[q, []] for q in (K.rect(3180, 990, 3299, 1113), K.rect(3245, 1455, 3297, 1575), K.rect(2977, 1457, 3040, 1502))], -.048, stepw); skirt(K.POOL, -.4, 0, side, True)
for k, p in K.FLOORS:
    if k == 'platform': big = p[0][0] > 3200 and p[0][1] < 1500; rise('raft', [[p, []]], -.3, .12 if big else .012)
tube('handrail', [(*M(3295, 1475), .0), (*M(3295, 1475), .75), (*M(3295, 1575), .75), (*M(3295, 1575), .0)], .02, steel, Sx, smooth=False)
# --- beds: soil, kerb
BASE = {'south-east': LOW, 'rail grass': LAWN, 'big tree': -.16, 'south-west': -.2, 'oval': -.06}; BED = {n: (p, h, t, l, s) for n, p, h, t, l, s in K.BEDS}
for n, (p, h, *_) in BED.items():
    z = BASE.get(n, 0); lay(J['soil'][n], z + h - .06, soil, 'soil'); rise('kerb', J['kerbs'][n], z - .3, z + h)
    if n in ('middle', 'pool head', 'pool south', 'pool west', 'cabana left', 'entrance north', 'entrance south'): skirt(p, -.3, h, side, True)
for ln, w in K.RIMS: rise('rim', [[band(ln, -w / 2, w / 2), []]], 0, .5)
for v in K.VINES: rise('ring', [[v, []]], -.1, .9)
# --- the building: every white wall of the plan, its glass, cut at 2.6 m
bl = np.asarray(K.BUILDING)
def window(o, hs):
    q = np.asarray(o); a = abs((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()) / 2; l = np.hypot(*(q - np.roll(q, -1, 0)).T).sum() / 2; return a / max(l, 1) < 11 and edge(q[:, 0], q[:, 1], bl).max() < 14 and a < 1400
WIN = [w for w in WA['walls'] if window(*w)]; print('windows among the walls', len(WIN)); WA['panes'] += WIN
for o, hs in [w for w in WA['walls'] if w not in WIN]:          # dark layered stone where a wall faces the garden, plaster inside
    n0 = set(bpy.data.objects); extrude('wall', o, hs, 0, CUT, plaster, cap, Sx, MP); w = next(q for q in set(bpy.data.objects) - n0 if q.type == 'MESH'); me = w.data; me.materials.append(clad); c = np.array([(me.vertices[f.vertices[0]].co + me.vertices[f.vertices[1]].co) / 2 for f in me.polygons]); x, y = (c[:, 0] + K.OX) / K.SX, (K.OY - c[:, 1]) / K.SY; me.polygons.foreach_set('material_index', ((edge(x, y, bl) < 7) | ~within(x, y, bl)).astype(np.int32)); me.update()
for o, hs in WA['panes']: extrude('bar', o, hs, .02, CUT - .08, glass, glass, Sx, MP); extrude('fin', o, hs, CUT - .08, CUT, frame, cap, Sx, MP)
def front(a, b):
    """clear glass along the front of the building where the plan has no wall"""
    q = MP(a), MP(b); mesh_obj('bar', [(*q[0], .02), (*q[1], .02), (*q[1], CUT - .02), (*q[0], CUT - .02)], [(0, 1, 2, 3)], glass, Sx)
for a, b in (((905, 481), (1268, 481)), ((1362, 481), (1594, 481)), ((1845, 493), (2090, 493)), ((2170, 480), (2540, 480)), ((900, 646), (900, 876)), ((900, 996), (900, 1108)), ((900, 1226), (900, 1458)), ((905, 1624), (1272, 1624)), ((1350, 1686), (1598, 1686)), ((2235, 1674), (2545, 1674)), ((2544, 652), (2544, 812)), ((2544, 934), (2544, 1150)), ((2544, 1292), (2544, 1504)), ((1645, 650), (1795, 650)), ((1645, 1566), (1795, 1566))): front(a, b)
# --- furniture: a piece is modelled once, facing right, joined, and then set down many times
def made(name, fn):
    c = coll('make'); fn(); q = list(c.objects); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in q]; bpy.context.view_layer.objects.active = q[0]; bpy.ops.object.convert(target='MESH'); q = list(c.objects); [o.select_set(True) for o in q]; bpy.context.view_layer.objects.active = q[0]; bpy.ops.object.join(); o = c.objects[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); me = o.data; me.name = name; bpy.data.objects.remove(o); bpy.data.collections.remove(c); return me
def put(me, x, y, a=0, z=0.0, s=.96): o = bpy.data.objects.new(me.name, me); o.location = (*M(x, y), z); o.rotation_euler.z = math.radians(a); o.scale = (s, s, s); return link(o, A)
T = 'make'; pil = lambda x, y, w, d, h, a, z, m=cream: pillow('p', x, y, w, d, h, a, z, m, T, px=False); sof = lambda pts, z0, z1, r, m, smooth=False: soft('s', pts, z0, z1, r, m, T, smooth=smooth, px=False); rec = lambda x0, y0, x1, y1, r=.05: rrect(x0, y0, x1, y1, r, 4); tb = lambda pts, r, m, smooth=True: tube('t', pts, r, m, T, smooth=smooth)
def rope_chair():          # wood tray, white cushions, an arm loop of rope on either side
    sof(rec(-.42, -.36, .42, .36, .06), .12, .22, .03, teak); pil(.05, 0, .74, .66, .22, 0, .32, snow); pil(-.30, 0, .24, .64, .34, 0, .52, snow)
    for s in (1, -1): tb([(.40, .37 * s, .22), (.40, .39 * s, .46), (.30, .40 * s, .54), (-.25, .40 * s, .56), (-.38, .375 * s, .52), (-.40, .34 * s, .22)], .022, rope); sof([(.36, .372 * s), (.36, .392 * s), (-.36, .392 * s), (-.36, .372 * s)][::s], .24, .50, .008, weave)
    tb([(-.42, .34, .54), (-.45, 0, .56), (-.42, -.34, .54)], .020, rope)
def small_chair():
    sof(rec(-.36, -.31, .38, .31, .07), .24, .42, .05, grey); sof(rec(-.41, -.30, -.24, .30, .06), .34, .70, .05, grey); [box('b', .0, .345 * s, .72, .045, .48, .52, 0, pinew, T, px=False, bevel=.012) for s in (1, -1)]; [box('b', x, .345 * s, .045, .045, 0, .50, 0, pinew, T, px=False) for s in (1, -1) for x in (-.32, .32)]
def daybed():
    r = 51 * PX; sof(polar(0, 0, r, 44), .06, .26, .05, weave, True); sof(polar(.02, 0, r * .95, 44), .24, .42, .07, snow, True); tb([(r * .955 * math.cos(math.radians(q)), r * .955 * math.sin(math.radians(q)), .40 + .16 * math.sin(math.radians((q - 100) * 180 / 160))) for q in range(100, 261, 16)], .035, rope)
    for i, q in enumerate((112, 134, 157, 180, 203, 226, 248)): pil(r * .76 * math.cos(math.radians(q)), r * .76 * math.sin(math.radians(q)), .26, .42, .36, q + (6 if i % 2 else -6), .56, (cream, snow)[i % 2])
    for q in (140, 172, 208): pil(r * .52 * math.cos(math.radians(q)), r * .52 * math.sin(math.radians(q)), .26, .40, .30, q + 14 - (q % 5) * 6, .52, cream)
def lounger():          # head to the left
    box('b', 0, 0, 2.06, .73, .16, .23, 0, pinew, T, px=False, bevel=.02); sof(rec(-.34, -.345, 1.02, .345, .05), .23, .36, .05, snow); v = [(-1.01, -.345, .34), (-.36, -.345, .25), (-.36, .345, .25), (-1.01, .345, .34)]; o = mesh_obj('m', [(a, b, q) for a, b, q in v] + [(a, b, q + .11) for a, b, q in v], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], snow, T); b = o.modifiers.new('b', 'BEVEL'); b.width = .035; b.segments = 3; [box('b', x, y, .06, .06, 0, .18, 0, pinew, T, px=False) for x in (-.9, .9) for y in (-.3, .3)]
def double():          # two wide on the sun deck, heads and cushions to the right
    box('b', 0, 0, 1.70, 1.46, .10, .22, 0, teak, T, px=False, bevel=.02); [sof(rec(-.86, y - .366, .82, y + .366, .05), .21, .38, .05, snow) for y in (-.368, .368)]
    for s in (1, -1): tb([(.02, .75 * s, .28), (.08, .755 * s, .50), (.60, .755 * s, .54), (.84, .70 * s, .52), (.86, .60 * s, .30)], .022, rope); sof([(.06, .742 * s), (.06, .762 * s), (.82, .762 * s), (.82, .742 * s)][::s], .24, .50, .008, weave)
    tb([(.86, .62, .54), (.88, 0, .56), (.86, -.62, .54)], .022, rope); [pil(x, y, w, d, .34, a, z, m) for x, y, w, d, a, z, m in ((.66, .40, .32, .62, 4, .54, cream), (.66, -.30, .32, .62, -5, .54, cream), (.42, .30, .30, .50, 14, .52, grey), (.40, -.10, .30, .46, -18, .51, snow), (.36, -.48, .28, .42, 10, .50, grey))]
def round_table(r, h, m): return lambda: (sof(polar(0, 0, r, 40), h - .045, h, .012, m, True), sof(polar(0, 0, r * .55, 20), 0, h - .045, .01, bronze, True))
def tub(shell, seat, r=.50):          # a round armchair, open to the right
    def f():
        ring = [(r * .98 * math.cos(math.radians(q)), r * .92 * math.sin(math.radians(q))) for q in range(48, 313, 12)] + [(r * .70 * math.cos(math.radians(q)), r * .64 * math.sin(math.radians(q))) for q in range(312, 47, -12)]
        sof(ring, .10, .66, .06, shell); sof(polar(.03, 0, r * .74, 28), .10, .42, .07, shell, True); pil(-.10, .0, .28, .50, .32, 8, .54, seat)
    return f
def armchair(m, r=.36): return lambda: (sof([(r * math.cos(math.radians(q)), r * math.sin(math.radians(q))) for q in range(40, 321, 14)] + [(r * .66 * math.cos(math.radians(q)), r * .66 * math.sin(math.radians(q))) for q in range(320, 39, -14)], .08, .64, .05, m), sof(polar(.03, 0, r * .78, 26), .08, .40, .06, m, True))
ROPEC, SMALLC, DAY, LNG, DBL = made('rope-chair', rope_chair), made('small-chair', small_chair), made('daybed', daybed), made('lounger', lounger), made('double', double); OLV, WHT = made('table-o', round_table(25.7 * PX, .42, olive)), made('table-w', round_table(20.6 * PX, .44, white)); TUB, TUBG = made('tub', tub(shellm, sagec)), made('tub-g', armchair(shellg))
for q in K.ROPE: z = .10 if q[1] < 230 else -.03 if q[0] < 800 else 0; put(ROPEC, q[0], q[1], q[2], z)
for q in K.ROPE_E: put(ROPEC, *q, LOW)
for q in K.SMALL: put(SMALLC, *q)
for x, y in K.DOUBLES: put(DBL, x, y, 0, LOW)
for x, y, r in K.DAYBEDS: put(DAY, x, y)
for x0, y0, x1, y1 in K.LOUNGERS: put(LNG, (x0 + x1) / 2, (y0 + y1) / 2, 0, .12)
for x, y, r in K.OLIVE: put(OLV, x, y, 0, .10 if y < 300 else 0)
for x, y, r in K.WHITE: put(WHT, x, y, 0, -.03)
for x, y, r in K.WHITE_E: put(WHT, x, y, 0, LOW)
def facet(name, p, mid, k, z0, z1, m):
    """a cut stone: the outline below, the same drawn together towards mid above, plain faces between"""
    a = [M(*q) for q in p]; b = [M(mid[0] + (x - mid[0]) * k, mid[1] + (y - mid[1]) * (.80 if i % 2 else .62)) for i, (x, y) in enumerate(p)]; n = len(p); V = [(*q, z0) for q in a] + [(*q, z1 - .12 * (i % 3)) for i, q in enumerate(b)]; mesh_obj(name, V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))], m, A)
def relief(name, p, z0, z1, top, m=black, c=A): return extrude(name, p, [], z0, z1, m, top, c, MP)
def sofa_l(x, y, sx, sy):
    """an L sofa, its outer corner at x, y"""
    q = lambda a, b: M(x + sx * a, y + sy * b); R = lambda x0, y0, x1, y1, z0, z1, r, m: soft('sofa', [q(x0, y0), q(x1, y0), q(x1, y1), q(x0, y1)], z0, z1, r, m, A, smooth=False, px=False); R(0, 0, 152, 50, .06, .28, .03, weave); R(0, 50, 45, 131, .06, .28, .03, weave)
    for a, b in ((1.5, 50), (51, 99), (100, 143)): R(a, 1.5, b, 49, .28, .46, .06, cream)
    for a, b in ((50.5, 90), (91, 130)): R(1.5, a, 44, b, .28, .46, .06, cream)
    R(0, 0, 146, 3, .10, .52, .02, cream); R(0, 0, 3, 74, .10, .52, .02, cream); R(146.5, 0, 152, 47, .10, .50, .02, weave)
    for a, b, w, d, t, z, m in ((14, 15, 27, 15, 45, .62, snow), (13, 36, 15, 25, 6, .60, grey), (14, 55, 14, 25, -8, .60, snow), (76, 13, 27, 15, 4, .60, snow), (99, 12, 28, 15, -4, .60, grey), (121, 13, 26, 15, 7, .60, snow), (109, 25, 24, 13, -10, .56, grey), (135, 20, 15, 26, 28, .60, snow)): u, v = q(a, b); pillow('cushion', u, v, w * PX * 1.12, d * PX * 1.12, .38, -t * sx * sy, z - .02, m, A, px=False)
for q in K.SOFAS: sofa_l(*q)
for q in K.STONES: relief('stone-table', K.rr(*q, 3), .06, .34, tops, pinew)
for q in K.BENCHES: relief('bench', K.rr(q[0][0], q[0][1], q[2][0], q[2][1], 1.5), 0, .45, tops, side)
for q in K.BLACK: soft('settle', [MP(p) for p in q], .04, .30, .03, black, A, smooth=False, px=False); soft('settle', [MP(p) for p in K.rr(q[0][0] + 2, q[0][1] + 1.5, q[2][0] - 2, q[2][1] - 1.5, 3)], .30, .46, .05, darkc, A, smooth=False, px=False)
for x, y, r in K.TERRA: soft('terra', [MP(p) for p in K.circle(x, y, r)], .0, .42, .03, terra, A, px=False)
for x, y, r in K.HEXES: relief('hex', K.circle(x, y, r, 6), .12, .50, hexm, hexm)
for x0, y0, x1, y1 in K.MINT:
    c = lambda a, b, u, v, z0, z1, r, m: soft('mint', [M(a, b), M(u, b), M(u, v), M(a, v)], z0, z1, r, m, A, smooth=False, px=False); c(x0, y0, x1, y1, .12, .30, .03, pinew); c(x0 + 1.5, y0 + 1.5, x1 - 1.5, y1 - 35, .30, .46, .05, mint); c(x0 + 1.5, y1 - 34, x1 - 1.5, y1 - 1.5, .32, .58, .06, mint)
for i, q in enumerate(K.MATS): relief('mat', q, .012, .03, tops, black)
for x, y, r in K.WICKER: relief('pouf', K.circle(x, y, r, 28), .012, .38, tops, weave)
for q in K.REFORMERS: relief('reformer', q, .06, .40, raw)
for q in K.TREADMILLS: (x0, y0), (x1, y1) = q[0], q[2]; relief('mill', q, .02, .22, raw); relief('mill', K.rr(x0, y0 + 2, x0 + 24, y1 - 2, 4), .2, .85, raw)
HIGH = dict(seat=.45, press=.5, bike=.45, stepper=.55, rack=.35, bench=.36, weights=.25, bar=1.2, stand=.7)
for k, ps in J['machines']: [relief('gym', p, .02, HIGH[k], raw) for p in ps]
relief('ramplet', K.RAMPLET, -.2, .30, tops, teak); facet('sculpture', K.SCULPT, (2866, 1056), .42, .24, 1.05, sculpt)
for q in K.SINKS: relief('sink', q, 0, .82, raw, side)
ag = paint('d-agility', '#d8cba6', .5); g = K.AGILITY; [soft('ag', [MP(p) for p in K.circle(*q, 20)], 0, .5, .03, terra if i < 2 else ag, A, px=False) for i, q in enumerate(g['posts'] + g['balls'])]; [tube('ag', [(*M(*a), .42), (*M(*b), .42)], w * PX / 2, ag, A, smooth=False) for a, b, w in g['beams']]; [soft('ag', [MP(p) for p in K.circle(x, y, 7, 18)], 0, .34, .02, ag, A, px=False) for x, y in g['stubs']]
for x, y in K.BOLLARD: bar(x - 10, y - 10, x + 10, y + 10, 0, .55, white, A, 'cube', .02)
for q in K.LANTERNS: (x0, y0), (x1, y1) = q[0], q[2]; z = LOW if x0 > 3500 else 0; bar(x0, y0, x1, y1, z, z + .46, black, A, 'lant', .01); bar(x0 + 4, y0 + 4, x1 - 4, y1 - 4, z + .46, z + .47, shine, A, 'lant')
# the juice bar: two round lounges on their rugs, the island, the stone counter along the wall, two tables for four
B = K.BAR; mp = lambda p: [MP(q) for q in p]
for s, b in (('sofa1', 'back1'), ('sofa2', 'back2')): soft('lounge', mp(B[s]), .06, .42, .07, sage, A, px=False); soft('lounge', mp(B[b]), .06, .72, .07, sage, A, smooth=False, px=False)
for x, y, a, m in ((153, 372, 0, sagec), (160, 318, 5, sage), (154, 262, -8, sagec), (176, 206, -40, sage), (232, 186, -84, sagec), (290, 182, -90, sage), (346, 186, -96, sagec), (402, 194, -104, sage), (161, 1010, 0, sage), (165, 1068, 4, sagec), (170, 1130, 12, sage), (212, 1190, 58, sagec), (272, 1204, 84, sage), (340, 1206, 90, sagec), (412, 1206, 92, sage), (484, 1206, 88, sagec), (556, 1204, 94, sage), (616, 1168, 160, sagec)): u, v = K.J((x, y))[0]; du = 9 if a in (0, 5, -8, 4, 12) else 0; pillow('cushion', *M(u + du * .6 + (5 if a in (160, 58) else 0), v + (4 if a < -30 else -4 if a > 50 else 0)), .30, .50, .38, a, .56, m, A, px=False)
for k, h in (('table1', .36), ('table2', .36), ('table3', .33)): soft('mtable', mp(B[k]), .05, h - .03, .03, wood2, A, px=False); relief('mtable', B[k], h - .03, h, tops, side)
relief('island', B['island'], .012, .90, white, white); relief('island', B['slab'], .88, .93, tops, side); relief('backbar', B['backbar'], .012, .95, tops, side)
for x, y in ((2336.5, 1433), (2336.5, 1450)):
    c = M(x, y); soft('bowl', polar(*c, .15, 24), .93, .97, .015, wood2, A, px=False)
    for i in range(7): t_ = i * 1.05; q = (c[0] + .085 * math.cos(t_) * (i > 0), c[1] + .085 * math.sin(t_) * (i > 0)); soft('fruit', polar(*q, .044, 14), .965, 1.045, .038, paint('d-fruit%d' % (i % 3), ('#e0a030', '#d9762c', '#e2c24a')[i % 3], .5), A, px=False)
for x, y, a in B['seats']: put(TUB, x, y, a)
for x, y, a in B['tubs']: put(TUBG, x, y, a)
for x, y, r in B['rounds']: relief('round', K.circle(x, y, r), .70, .74, tops, bronze); soft('leg', mp(K.circle(x, y, 5)), 0, .70, .01, bronze, A, px=False)
for x, y, r in B['small']: soft('stool', mp(K.circle(x, y, r)), .02, .46, .02, wood2, A, px=False)
for a, b, c, d in B['lamps']: soft('lampfoot', mp(K.circle(c, d, 11)), .012, .05, .01, black, A, px=False); tube('lamparm', [(*M(c, d), .05), (*M(c + (a - c) * .1, d + (b - d) * .1), 1.5), (*M(c + (a - c) * .5, d + (b - d) * .5), 1.95), (*M(a, b), 1.75)], .014, black, A); soft('lampshade', mp(K.circle(a, b, 13)), 1.58, 1.76, .05, glow(paint('d-shade', '#e9e6de', .8), (1, .74, .46), 2.2), A, px=False)
# posts, slats and rails
for x, y in ((2979, 1651), (3186, 1651), (2979, 1713), (3186, 1713)): bar(x - 1.8, y - 1.8, x + 1.8, y + 1.8, .1, 1.05, white)          # the cabana's posts, cut like the walls: whole ones would lean across it
for x, y in ((3005, 187), (3222, 187), (3005, 267), (3222, 267)): bar(x - 2, y - 2, x + 2, y + 2, .1, 2.3, bronze)
for i in range(54): bar(3002 + i * 4.1, 184.5, 3004 + i * 4.1, 188.5, .1, 2.3, bronze, Sx, 'slat')
for ln in (((2852, 1599), (2852, 1860.5), (3311, 1860.5), (3311, 1740), (3567, 1740)), ((2922, 1599), (2922, 1791), (3242, 1791), (3242, 1671), (3565, 1671))):
    q = []
    for a, b in zip(ln, ln[1:]): n = max(1, round(math.dist(a, b) / 55)); q += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    q.append(ln[-1]); z = ramp([p[0] for p in q], [p[1] for p in q]); tube('handrail', [(*MP(p), h + .92) for p, h in zip(q, z)], .032, wood2, Sx, smooth=False); [bar(p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1, h - .1, h + .9, wood2, Sx, 'post') for p, h in zip(q, z)]
tube('handrail', [(*M(3398, 338), .9), (*M(3526, 338), -.3)], .02, steel, Sx, smooth=False)
exec(open(os.path.dirname(os.path.abspath(__file__)) + '/15-deck-planting.py', encoding='utf8').read())
exec(open(os.path.dirname(os.path.abspath(__file__)) + '/15-deck-lamps.py', encoding='utf8').read())
sc['view'] = json.dumps(dict(height=62, ppm=1920 / 77.5, cx=6.2, cy=.5, width=1920, h=1080)); bpy.ops.wm.save_as_mainfile(filepath=W + 'deck-scene.blend'); print('saved; lights', len(coll('lamps').objects), 'objects', len(bpy.data.objects), 'leaves', TOTAL)
