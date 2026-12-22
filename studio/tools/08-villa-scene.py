"""The sky villa, cut open: walls from the plan with the finishes of the 360s, the official floor under the furniture,
the furniture of the 3D model with the pieces that differ from the official render rebuilt on its outlines, and the lamps.
   blender -b --factory-startup -P 08-villa-scene.py [-- fast]"""
import bpy, sys, os, math, json, random, mathutils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pvlib import *
W = WORK + 'villa/'; CUT = 2.45; D = APP + 'src/data/'; TEX = APP + 'public/tex/'
bpy.ops.wm.open_mainfile(filepath=W + 'villa-model.blend'); sc = bpy.context.scene; random.seed(4)
plan = json.load(open(D + 'plan.json')); rooms = json.load(open(D + 'rooms.json'))['rooms']; lamps = json.load(open(W + 'lamps.json'))
# --- what goes: the model's walls, pendants above the cut, and the pieces rebuilt below
GONE = ('a:walls', 'd:l-sect', 'd:l-sofa', 'd:s-sofa', 'd:b2-chaise', 'd:pr-sofa', 'd:d-table', 'd:d-pend', 'd:d-chair', 'd:d-candles', 'd:pr-chaise')
for o in list(bpy.data.objects):
    if o.type == 'MESH' and (o.name.startswith(GONE) or 'skirting' in o.name): bpy.data.objects.remove(o)
cut_at([o for o in bpy.data.objects if o.type == 'MESH' and 'plant' not in o.name and ('sheer' in o.name or 'lass' in o.name)], CUT, cap=False)
cut_at([o for o in bpy.data.objects if o.type == 'MESH' and 'plant' not in o.name], CUT)
# --- floors: the official plan with its light taken out
fl = plan_image('floor-official', W + 'floor-bare.jpg', rough=.42, bump=.12, gain=.92, spec=.35); rug = plan_image('rug-official', W + 'rugs.jpg', rough=.95, bump=.5, spec=.05)
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    if o.name.startswith('a:floor'):
        for i in range(len(o.data.materials)): o.data.materials[i] = fl
    elif '-rug' in o.name and 'st-rug' not in o.name:
        for i in range(len(o.data.materials)): o.data.materials[i] = rug
# the fine detail of the official render over every piece of furniture
det = bpy.data.images.load(W + 'detail.png'); det.colorspace_settings.name = 'Non-Color'
def detail(m, k=1.0):
    t = m.node_tree; b = t.nodes.get('Principled BSDF')
    if not b or m.get('detail'): return
    m['detail'] = 1; s = b.inputs['Base Color']; g = t.nodes.new('ShaderNodeNewGeometry'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (PPM / 2356, PPM / 1356, 0); mp.inputs['Location'].default_value = (.5, .5, 0)
    i = t.nodes.new('ShaderNodeTexImage'); i.image = det; t.links.new(g.outputs['Position'], mp.inputs[0]); t.links.new(mp.outputs[0], i.inputs[0])
    e = t.nodes.new('ShaderNodeMapRange'); e.clamp = False; e.inputs['From Min'].default_value = .2; e.inputs['From Max'].default_value = .8; e.inputs['To Min'].default_value = 1 - .62 * k; e.inputs['To Max'].default_value = 1 + .62 * k; t.links.new(i.outputs['Color'], e.inputs['Value'])
    v = t.nodes.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; t.links.new(e.outputs[0], v.inputs['Scale'])
    if s.is_linked: t.links.new(s.links[0].from_socket, v.inputs[0])
    else: v.inputs[0].default_value = s.default_value[:3]
    t.links.new(v.outputs[0], s)
# --- walls
plaster = noise_bump(principled('w-plaster', '#d9d2c6', .9), 14, .15, .006); linen = uv_image('w-linen', TEX + 'sw_linen.jpg', .95, .6, TEX + 'fab_linen_n.jpg', .1, 1.0, .5, (.93, .9, .86)); oak = uv_image('w-oak', TEX + 'wood_ash.jpg', .5, 1.6, TEX + 'wood_ash_n.jpg', .3, .95, .8)
trav = uv_image('w-trav', TEX + 'travertine.jpg', .4, 1.5, TEX + 'travertine_n.jpg', .4, 1.0, .55); dark = uv_image('w-dark', TEX + 'wood_smoked.jpg', .45, 1.4, TEX + 'wood_smoked_n.jpg', .35, .8, .8); lacq = principled('w-lacquer', '#cfc4b4', .3); stone = uv_image('w-stone', TEX + 'stone_moca.jpg', .75, 1.6, TEX + 'stone_moca_n.jpg', .3)
cap = noise_bump(principled('w-cap', '#a8a196', .85), 30, .1, .004)
FIN = {'lobby': oak, 'living': plaster, 'dining': plaster, 'salon': plaster, 'kitchen': plaster, 'service-kitchen': lacq, 'primary': linen, 'primary-bath': trav, 'bed2-bath': trav, 'primary-closet': lacq, 'bed2': linen, 'bed3': linen, 'bed4': linen, 'gallery': plaster, 'flex': plaster, 'study': linen,
       'living-terrace': stone, 'dining-terrace': stone, 'salon-terrace': stone, 'primary-terrace': stone, 'bed2-terrace': stone, 'bed3-terrace': stone}
MATS = [plaster, linen, oak, trav, dark, lacq, stone]; polys = [(r['id'], r['poly']) for r in rooms]
def finish(x, y):
    for i, p in polys:
        if inside((x, y), p): return MATS.index(FIN.get(i, plaster))
    return 0
V, F, M, U = [], [], [], []
def wall_ring(r, solid):
    n = len(r); L = 0
    for i in range(n):
        a, b = r[i], r[(i + 1) % n]; dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy)
        if d < .01: continue
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; nx, ny = dy / d, -dx / d
        if solid((mx + nx * 1.5, my + ny * 1.5)): nx, ny = -nx, -ny
        k = finish(mx + nx * 9, my + ny * 9); s = len(V); (x0, y0), (x1, y1) = P(*a), P(*b); V.extend([(x0, y0, 0), (x1, y1, 0), (x1, y1, CUT), (x0, y0, CUT)]); q = [s, s + 1, s + 2, s + 3]
        l0, L = L / PPM, L + d; l1 = L / PPM; w = [(l0, 0), (l1, 0), (l1, CUT), (l0, CUT)]
        if nx * dy - ny * dx > 0: pass
        else: q, w = q[::-1], w[::-1]
        F.append(q); M.append(k); U.extend(w)
for w in plan['walls']:
    sol = lambda p, w=w: inside(p, w['o']) and not any(inside(p, h) for h in w['h'])
    wall_ring(w['o'], sol); [wall_ring(h, sol) for h in w['h']]
    flat('cap', [[P(*q) for q in w['o']]] + [[P(*q) for q in h] for h in w['h']], CUT + .001, cap, 'shell')
for t in plan['thin']:
    if t.get('kind') == 'glass': continue
    a = math.radians(t['a']); c, s = math.cos(a), math.sin(a); l, h = t['l'] / 2, max(t['t'], 3) / 2
    r = [(t['c'][0] + x * c - y * s, t['c'][1] + x * s + y * c) for x, y in ((-l, -h), (l, -h), (l, h), (-l, h))]; wall_ring(r, lambda p, r=r: inside(p, r)); flat('cap', [[P(*q) for q in r]], CUT + .001, cap, 'shell')
mesh_obj('walls', V, F, MATS, 'shell', M, U)
# the cream cladding round the slab, in panels
import itertools
slab = plan['slab']; n = len(slab); area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(slab, slab[1:] + slab[:1])); sg = 1 if area > 0 else -1; inn = []
for i in range(n):
    a, b = slab[i - 1], slab[(i + 1) % n]; dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1; inn.append((slab[i][0] - sg * dy / d * 17, slab[i][1] + sg * dx / d * 17))
gfrc = noise_bump(principled('gfrc', '#ece6da', .55), 20, .08, .003); run = 0; V2, F2 = [], []
for i in range(n):
    a, b, c, d = slab[i], slab[(i + 1) % n], inn[(i + 1) % n], inn[i]; L = math.hypot(b[0] - a[0], b[1] - a[1]); k = max(1, int(L / 8))
    for j in range(k):
        t0, t1 = j / k, (j + 1) / k; run += L / k; t1s = t1 - (.9 / (L / k)) / k if int(run / 68) != int((run - L / k) / 68) else t1
        q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (t0, t1s)] + [(d[0] + (c[0] - d[0]) * t, d[1] + (c[1] - d[1]) * t) for t in (t1s, t0)]; s0 = len(V2); w4 = [P(*p) for p in q]
        V2 += [(x, y, .12) for x, y in w4] + [(x, y, -.42) for x, y in w4]; F2 += [(s0, s0 + 1, s0 + 2, s0 + 3), (s0 + 4, s0 + 5, s0 + 1, s0), (s0 + 6, s0 + 7, s0 + 3, s0 + 2), (s0 + 5, s0 + 6, s0 + 2, s0 + 1), (s0 + 7, s0 + 4, s0, s0 + 3)]
mesh_obj('cladding', V2, F2, gfrc, 'shell')
st = bpy.data.objects.get('d:st-rug|rug-terracotta')
for o in bpy.data.objects:
    if o.name.startswith('d:st-rug'):
        for i in range(len(o.data.materials)): o.data.materials[i] = noise_bump(principled('st-pavers', '#d3a48c', .8), 40, .2, .003)
m0 = bpy.data.materials['wool-slate']; q0 = m0.copy(); q0.name = 'salon-grey'; q0.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb('#8d8583'), 1)
# --- furniture rebuilt on the outlines of the official render (plan pixels)
m = bpy.data.materials; bou = m['boucle-ivory']; mauve = m['wool-mauve']; stonef = m['boucle-stone']; bronze = m['bronze']; olive = m['velvet-olive']; brass = m['brass']; flax = m['linen-flax']
def at(x0, y0, z): return lambda pts: [(x / z + x0, y / z + y0) for x, y in pts]
A = at(1860, 440, 3.2)     # grand living
soft('l-sect-a', A([(118, 104), (515, 108), (580, 112), (630, 140), (648, 175), (635, 215), (605, 255), (580, 268), (520, 265), (430, 246), (274, 245), (118, 245)]), .06, .42, .09, bou, 'furn')
soft('l-sect-b', A([(112, 240), (270, 247), (270, 390), (290, 450), (298, 510), (290, 575), (240, 605), (190, 615), (140, 590), (118, 530), (112, 400)]), .06, .41, .09, bou, 'furn')
soft('l-sect-back', A([(62, 420), (61, 270), (62, 130), (90, 95), (140, 65), (275, 62), (455, 65), (490, 80), (515, 110), (514, 142), (498, 146), (470, 125), (440, 113), (275, 111), (195, 113), (150, 125), (125, 150), (118, 190), (118, 360), (125, 410), (157, 466), (150, 481), (125, 483), (90, 465)]), .06, .74, .1, bou, 'furn')
for i, (x, y, w, d, a) in enumerate([(230, 128, 76, 40, 6), (305, 127, 80, 42, -4), (272, 155, 62, 28, -14), (136, 272, 40, 66, 8), (134, 344, 44, 76, -6)]): p = A([(x, y)])[0]; pillow(f'l-cush{i}', *p, w / 3.2, d / 3.2, .16, -a, .52, bou, 'furn', tilt=8)
soft('l-sofa-a', A([(80, 1440), (85, 1370), (105, 1325), (130, 1312), (160, 1316), (210, 1340), (303, 1343), (303, 1490), (180, 1490)]), .06, .42, .09, bou, 'furn')
soft('l-sofa-b', A([(306, 1343), (440, 1343), (520, 1318), (570, 1317), (600, 1335), (626, 1410), (610, 1460), (575, 1490), (500, 1492), (306, 1490)]), .06, .42, .09, bou, 'furn')
soft('l-sofa-back', A([(80, 1435), (71, 1470), (80, 1505), (110, 1540), (150, 1546), (305, 1547), (430, 1546), (480, 1526), (513, 1492), (512, 1457), (498, 1455), (440, 1481), (305, 1484), (140, 1483), (112, 1470), (95, 1445)]), .06, .76, .1, bou, 'furn')
for i, (x, y, w, d, a) in enumerate([(346, 1443, 66, 32, 4), (317, 1477, 58, 44, 12), (384, 1476, 84, 48, -6)]): p = A([(x, y)])[0]; pillow(f'l-cushb{i}', *p, w / 3.2, d / 3.2, .16, -a, .55, bou, 'furn', tilt=-6)
B = at(1780, 1040, 3.0)    # salon
soft('s-sofa-seat', B([(330, 122), (370, 145), (376, 180), (365, 203), (340, 225), (310, 260), (285, 300), (272, 340), (265, 380), (250, 410), (225, 450), (200, 468), (165, 470), (125, 430), (118, 380), (135, 320), (170, 245), (215, 180), (265, 135)]), .08, .43, .09, m['salon-grey'], 'furn')
soft('s-sofa-back', B([(388, 130), (370, 95), (335, 78), (300, 75), (240, 95), (190, 140), (150, 190), (110, 260), (85, 340), (77, 400), (85, 440), (110, 480), (150, 503), (178, 503), (184, 488), (165, 470), (145, 440), (135, 400), (150, 345), (160, 300), (185, 250), (215, 200), (250, 160), (290, 130), (330, 122), (380, 138)]), .08, .78, .1, m['salon-grey'], 'furn')
for i, (x, y, w, d, a) in enumerate([(277, 150, 84, 50, 18), (246, 200, 84, 48, 8)]): p = B([(x, y)])[0]; pillow(f's-cush{i}', *p, w / 3, d / 3, .16, a, .56, m['wool-charcoal'], 'furn', tilt=10)
throw = noise_bump(principled('throw', '#a3806d', .95), 40, .5, .01); soft('s-throw', B([(72, 308), (150, 322), (272, 342), (268, 408), (200, 416), (66, 408)]), .44, .80, .03, throw, 'furn', smooth=False) if False else None
C = lambda pts: [((x) / 3.6 + 170, (y - 880) / 3.6 + 300) for x, y in pts]     # bedroom 2 daybed
soft('b2-day-seat', C([(100, 1040), (130, 1025), (180, 1025), (215, 1045), (240, 1085), (280, 1120), (330, 1150), (380, 1168), (430, 1175), (470, 1195), (495, 1230), (498, 1272), (460, 1290), (400, 1296), (330, 1290), (260, 1262), (200, 1225), (140, 1180), (108, 1115)]), .08, .43, .09, stonef, 'furn')
soft('b2-day-back', C([(103, 1042), (78, 1038), (60, 1070), (62, 1120), (85, 1175), (130, 1222), (200, 1270), (270, 1310), (330, 1330), (400, 1335), (470, 1325), (505, 1300), (508, 1283), (490, 1271), (460, 1285), (400, 1290), (330, 1280), (260, 1250), (200, 1215), (140, 1170), (112, 1110), (106, 1060)]), .08, .72, .09, stonef, 'furn')
Q = lambda pts: [((x - 586) / 3.6 + 190, (y - 880) / 3.6 + 850) for x, y in pts]    # primary bedroom sofa
brown = noise_bump(principled('sofa-brown', '#7d665a', .95), 160, .35, .004)
soft('pr-base', Q([(627, 1040), (905, 922), (1206, 920), (1206, 1137), (905, 1137), (682, 1222)]), .04, .2, .02, m['lacquer-black'], 'furn', smooth=False)
soft('pr-seat-a', Q([(634, 1048), (903, 938), (903, 1130), (690, 1204)]), .2, .45, .07, brown, 'furn', smooth=False); soft('pr-seat-b', Q([(907, 936), (1175, 936), (1175, 1131), (907, 1131)]), .2, .45, .07, brown, 'furn', smooth=False)
soft('pr-back-a', Q([(706, 1010), (896, 934), (906, 972), (724, 1048)]), .44, .78, .07, brown, 'furn', smooth=False); soft('pr-back-b', Q([(906, 930), (1115, 930), (1115, 986), (906, 986)]), .44, .78, .07, brown, 'furn', smooth=False)
for i, (x, y, w, d, a) in enumerate([(832, 1031, 68, 48, -8), (892, 1006, 80, 56, 10)]): p = Q([(x, y)])[0]; pillow(f'pr-cush{i}', *p, w / 3.6, d / 3.6, .16, -a, .56, brown, 'furn', tilt=12)
# the dining table: an oval of oak with a pale runner, twelve chairs with brass hoops
T = at(1780, 220, 4.2); top = uv_image('table-oak', TEX + 'wood_ash.jpg', .45, 1.3, TEX + 'wood_ash_n.jpg', .4, .8, .8)
o = flat('d-table', [[P(*q) for q in ellipse(1937.6, 301.5, 112.5, 48, -6.4)]], .755, plan_image('table-top', W + 'rugs.jpg', rough=.5, gain=1.05), 'furn', .045); o.data.bevel_depth = .008
for k in (-1, 0, 1): soft(f'd-leg{k}', ellipse(1937.6 + k * 58, 301.5 - k * 6.5, 11, 17, -6.4, 24), 0, .72, .02, m['smoked-oak'], 'furn')
run = noise_bump(principled('runner', '#ddd8d0', .95), 300, .3, .002); soft('d-runner', T([(190, 333), (1122, 226), (1135, 290), (1132, 353), (215, 460), (188, 400)]), .756, .764, .003, run, 'furn', smooth=False)
CH = [((297, 187), (26, 106)), ((466, 125), (13, 106)), ((630, 95), (7, 111)), ((805, 80), (0, 108)), ((989, 98), (-18, 108)), ((1178, 287), (-108, 3)), ((144, 402), (104, -5)), ((347, 597), (12, -106)), ((525, 607), (0, -104)), ((692, 593), (-14, -107)), ((853, 566), (-13, -104)), ((1033, 515), (-40, -104))]
gold = principled('chair-gold', '#b9a457', .32, .9)
for i, ((x, y), (fx, fy)) in enumerate(CH):
    (cx, cy), a = P(*T([(x, y)])[0]), math.atan2(-fy, fx); ca, sa = math.cos(a), math.sin(a); w = lambda u, v, z: (cx + u * ca - v * sa, cy + u * sa + v * ca, z)
    soft(f'ch{i}', [w(u, v, 0)[:2] for u, v in ellipse(.04, 0, .235, .235, 0, 20)], .38, .47, .035, olive, 'furn', px=False)
    hoop = [(.20, .285), (.05, .29), (-.13, .25), (-.235, .13), (-.262, 0), (-.235, -.13), (-.13, -.25), (.05, -.29), (.20, -.285)]
    tube(f'chh{i}', [w(u, v, .70 + .05 * (u < 0)) for u, v in hoop], .02, gold, 'furn'); tube(f'chb{i}', [w(u * .96, v * .96, .64) for u, v in hoop[1:-1]], .035, olive, 'furn')
    for u, v in ((.17, .2), (.17, -.2), (-.17, .17), (-.17, -.17)): tube(f'chl{i}', [w(u, v, .0), w(u * .96, v * .96, .4)], .013, gold, 'furn', smooth=False)
for n in m:
    if n.node_tree and not n.name.startswith(('w-', 'floor', 'rug-off', 'arch', 'leaf', 'soil', 'trunk', 'water', 'mirror', 'glass', 'runner', 'table')): detail(n, .85)
# --- lamps: warm downlights, bedside and floor lamps, lit shelves
GOLD, SOFT = (1, .66, .34), (1, .77, .66)
SHAFT = [(1272, 410, 1435, 545), (1272, 735, 1435, 890), (1460, 735, 1630, 890)]
for l in lamps:
    x, y = l['x'] * PPM + 1178, 678 - l['y'] * PPM
    if any(a < x < c and b < y < d for a, b, c, d in SHAFT): continue
    dim = .55 if l['r'] in ('other', 'service-kitchen', 'study', 'more') else 1
    if l['k'] == 'wall': spot(l['x'], l['y'], CUT - .05, 74 * dim, 70, 'lamps', GOLD, .45)
    else: spot(l['x'], l['y'], CUT - .05, 88 * l['p'] * dim, 52, 'lamps', GOLD, .75)
    spot(l['x'], l['y'], CUT - .04, 15 * (.75 if l['k'] == 'wall' else 1) * (.7 if dim < 1 else 1), 158, 'lamps', SOFT, 1, .3)          # the soft light that walls and ceiling throw back
# joinery: dark smoked wood as in the 360s, its light strips thinner than the lamps
wal = m['walnut']; t = wal.node_tree; q = t.nodes['Principled BSDF'].inputs['Base Color']; h = t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = .5; h.inputs['Value'].default_value = .62; src = q.links[0].from_socket; t.links.new(src, h.inputs['Color']); t.links.new(h.outputs['Color'], q)
led = m['bulb'].copy(); led.name = 'led'; glow(led, (1, .78, .55), 3.2)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith(('f:d-shelves|bulb', 'f:l-wine1|bulb', 'f:l-wine2|bulb')): o.data.materials[0] = led
shade = glow(m['shade-linen'], (1, .66, .36), 9); glow(m['bulb'], (1, .62, .32), 14)
for x, y in ((411, 166), (411, 336), (867, 1066), (1010, 1066), (386, 1000), (386, 1172), (1900, 488)): point(*P(x, y), .82 if x < 1500 else 1.5, 9)
for x, y in ((1905, 301.7), (1951.4, 297)): spot(*P(x, y), 2.1, 60, 80, color=(1, .7, .42))
for r in rooms:     # terrace soffit lights
    if r['zone'] != 'outdoor': continue
    n = 0
    for _ in range(400):
        xs, ys = [q[0] for q in r['poly']], [q[1] for q in r['poly']]; x, y = random.uniform(min(xs), max(xs)), random.uniform(min(ys), max(ys))
        if inside((x, y), r['poly']) and all((x - a) ** 2 + (y - b) ** 2 > 105 ** 2 for a, b in globals().setdefault('_t', [])): _t.append((x, y)); spot(*P(x, y), 2.4, 16, 86, 'lamps', GOLD, .8); spot(*P(x, y), 2.4, 7, 158, 'lamps', SOFT, 1, .3); n += 1
# --- what the render script needs to know
sc['view'] = json.dumps(dict(height=62, ppm=35, cx=0, cy=0, width=1920, h=1080)); 
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=W + 'villa-scene.blend'); print('saved; lights', len(coll('lamps').objects), 'meshes', len(bpy.data.objects))
