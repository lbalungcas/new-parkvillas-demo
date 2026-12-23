"""The ground floor from the official render: drop-off, water basins, core, lobby and lounge, cut open 2.9 m above the drive.
Render pixels are 101.2 to the metre; metres share the origin of the villa plan (middle of the lift core's villa).
   blender -b --factory-startup -P 13-ground-scene.py"""
import bpy, sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pvlib import *; from pvplants import *
W = WORK + 'ground/'; TEX = APP + 'public/tex/'; CUT = 2.9; S = 101.2; G = lambda x, y: ((x - 3054) / S, (1805 - y) / S); GP = lambda p: G(*p); rnd = random.Random(5)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sol = json.load(open(W + 'solids.json')); cut = json.load(open(W + 'cutouts.json')); X0, Y1 = G(0, 0)
# --- materials
floor = picture('gf-floor', W + 'base.jpg', X0, Y1, 7393 / S, 3566 / S, .55, bump=.35); walk = picture('gf-walk', W + 'base.jpg', X0, Y1, 7393 / S, 3566 / S, .5, 1.0, .9, .25); obj = picture('gf-objects', W + 'objects-full.jpg', X0, Y1, 4500 / S, 3566 / S, .75, 1.05); paint = picture('gf-cars', W + 'objects-full.jpg', X0, Y1, 4500 / S, 3566 / S, .16, 1.1, 1.0, 0, .5); marble = picture('gf-marble', W + 'objects-full.jpg', X0, Y1, 4500 / S, 3566 / S, .15, 1.1)
trav = uv_image('g-trav', TEX + 'travertine.jpg', .55, 2.2, TEX + 'travertine_n.jpg', .3, 1.0, .55, (1, .97, .92)); wood = uv_image('g-wood', TEX + 'wood_ash.jpg', .5, 1.6, TEX + 'wood_ash_n.jpg', .3, .8, .8); cap = noise_bump(principled('w-cap', '#a8a196', .85), 30, .1, .004); bronze = noise_bump(principled('g-bronze', '#3a2b22', .42, .35), 30, .08, .003); black = noise_bump(principled('g-granite', '#26211f', .28), 60, .15, .003); plaster = noise_bump(principled('g-plaster', '#d6cdbe', .9), 14, .15, .006)
pink = mottled(noise_bump(principled('g-pink', '#a98877', .88), 9, .9, .05, 8), '#7d5d51', 4, .5); grey = mottled(noise_bump(principled('g-boulder', '#7e776c', .9), 8, .8, .05, 8), '#575048', 3, .5); kerb = noise_bump(principled('g-kerb', '#c9c2b5', .8), 30, .1, .003); soil = noise_bump(principled('g-soil', '#2c2119', 1), 20, .8, .03); dark = principled('g-dark', '#141416', .8); conc = noise_bump(principled('g-conc', '#6e6a64', .9), 12, .2, .004); led = glow(principled('g-led', '#efe3cf', .6), (1, .74, .44), 7)
wet = water('g-water', '#0b1113', 7, .4); glass = bpy.data.materials.new('g-glass'); glass.use_nodes = True; t = glass.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .02; tr = t.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.9, .93, .92, 1); mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .08; t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(b.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], t.nodes['Material Output'].inputs['Surface'])
# --- the ground itself: the drive, the raised walk with its kerb, the lobby
flat('drive', [[G(-1400, -700), G(7600, -700), G(7600, 4300), G(-1400, 4300)]], -.03, noise_bump(principled('g-earth', '#39382f', 1), 6, .6, .03), 'floor')
flat('site', [[G(330, 40), G(3996, 40), G(3996, 3445), G(330, 3445)]], 0, floor, 'floor')
pave = uv_image('g-pave', W + 'pave.jpg', .55, 1.0); V = [(*G(x, y), 0) for x, y in ((3996, 40), (7500, 40), (7500, 1060), (3996, 1060))]; mesh_obj('drive-right', V[::-1], [(0, 1, 2, 3)], pave, 'floor', uvs=[((v[0]) / 24.4, v[1] / 3.75) for v in V[::-1]])
wk = [(3995, 1037), (2235, 1037), (2150, 1062), (2085, 1118), (2052, 1190), (2046, 1240), (2046, 2440), (2030, 2540), (1985, 2645), (1925, 2728), (1850, 2785), (1760, 2812), (1640, 2818), (1640, 3055), (2700, 3055), (2700, 3445), (4430, 3445), (4430, 2300), (3995, 2280)]; extrude('walk', wk, [], -.02, .12, kerb, walk, 'floor', GP)
tube('kerbline', [(*G(*p), .10) for p in wk[1:13]], .05, kerb, 'floor', smooth=False)
for s0, r in ((.26, [(2752, 2843), (3587, 2843), (3587, 3425), (2752, 3425)]), (.38, [(2790, 2968), (3587, 2968), (3587, 3425), (2790, 3425)])):
    extrude('lounge', r, [], .1, s0, kerb, walk, 'floor', GP); q = [G(*p) for p in r]
    for a, b in ((q[0], q[1]), (q[3], q[0])): tube('led', [(a[0] - .0, a[1] + .012, s0 - .05), (b[0], b[1] + .012, s0 - .05)] if a[1] == b[1] else [(a[0] - .012, a[1], s0 - .05), (b[0] - .012, b[1], s0 - .05)], .012, led, 'floor', smooth=False)
extrude('plinth', [(3420, 2873), (3556, 2873), (3556, 3010), (3420, 3010)], [], .3, .78, kerb, walk, 'floor', GP); tube('led', [(*G(x, y), .33) for x, y in ((3414, 2867), (3562, 2867), (3562, 3016), (3414, 3016))], .014, led, 'floor', True, False)
flat('rug', [[G(x, y) for x, y in ((2813, 3055), (3529, 3055), (3529, 3383), (2813, 3383))]], .392, obj, 'floor', .02)
flat('mat', [[G(x, y) for x, y in ((2716, 2500), (2935, 2500), (2935, 2691), (2716, 2691))]], .127, principled('g-mat', '#2a2c33', .95), 'floor')
# --- the core: lift shafts, stair and rooms that are not shown
for x0, y0, x1, y1, z, m in ((3205, 1325, 3502, 1624, -1.5, dark), (3556, 1325, 3845, 1624, -1.5, dark), (3205, 1902, 3502, 2164, -1.5, dark), (3556, 1902, 3845, 2164, -1.5, dark), (2150, 1330, 2905, 2164, .1, conc), (2930, 1380, 3205, 1624, .1, conc)):
    flat('void', [[G(x0, y0), G(x1, y0), G(x1, y1), G(x0, y1)]], z if z > 0 else .125, m, 'floor')
for x0, y0, x1, y1 in ((3215, 1335, 3495, 1615), (3566, 1335, 3838, 1615), (3215, 1910, 3495, 2155), (3566, 1910, 3838, 2155)):     # lift cars
    c = [(x0 + 22, y0 + 22), (x1 - 22, y0 + 22), (x1 - 22, y1 - 22), (x0 + 22, y1 - 22)]; extrude('car', c, [], .13, .9, principled('g-steel', '#77726a', .35, .8), principled('g-lift', '#3a3836', .5, .5), 'shell', GP)
for i in range(11): box('step', 2330 + i * 46, 1395, 44, 120, .1, .1 + .16 * (11 - i), 0, conc, 'shell') if False else None
# --- walls, columns, fins
def through(p, n=6):
    """a smooth line through the points"""
    q = [[2 * a - b for a, b in zip(p[0], p[1])], *p, [2 * a - b for a, b in zip(p[-1], p[-2])]]; o = [p[0]]
    for i in range(1, len(q) - 2):
        for t in (k / n for k in range(1, n + 1)): o.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(*q[i - 1:i + 3])))
    return o
for o in sol:          # the wall to the closed part: the curve round, as drawn, and the straight piece with the hatched strip beside it, which had left its marks in the outline
    r = [tuple(p) for p in o['o']]
    if (4405, 2832) in r: i, j, e = (r.index(p) for p in ((4083, 2533), (4405, 2832), (4429, 3444))); o['o'] = r[:i] + through(r[i:j + 1]) + r[j + 1:e] + [(4440, 3444)] + through([(4440, 2828), (4429, 2822), (4367, 2781), (4308, 2735), (4246, 2681), (4179, 2615), (4098, 2522), (4027, 2423), (3972, 2330), (3959, 2305)]) + r[-1:]
for o in sol:
    k = o['k']; side = dict(core=trav, column=trav, wall=plaster, fin=bronze)[k]; top = CUT if k != 'fin' else 2.6; extrude(k, o['o'], o['h'], 0, top, side, cap, 'shell', GP)
def bar(x0, y0, x1, y1, z0, z1, m, c='shell'): (a, b), (c0, d) = G(x0, y0), G(x1, y1); box('bar', (a + c0) / 2, (b + d) / 2, abs(c0 - a), abs(d - b), z0, z1, 0, m, c, px=False)
bar(400, -14, 7500, 40, 0, 3.3, plaster); bar(400, 3432, 7500, 3470, 0, 3.0, plaster); flat('wt', [[G(400, -14), G(7500, -14), G(7500, 40), G(400, 40)]], 3.301, cap, 'shell'); flat('wt', [[G(400, 3432), G(7500, 3432), G(7500, 3470), G(400, 3470)]], 3.001, cap, 'shell')
for x, y, d in ((4795, 500, 0), (5675, 500, 0), (6420, 500, 0)): extrude('column', [(x + a, y + b) for a, b in polar(0, 0, 62)], [], 0, CUT, trav, cap, 'shell', GP)
# the lobby's glass front with bronze posts, and its big doors standing open
ys = [2288, 2390, 2503, 2688, 2813, 2936, 3058, 3181, 3304, 3428]
for i, y in enumerate(ys):
    bar(2698, y - 6, 2716, y + 6, .1, CUT, bronze)
    if i < len(ys) - 1 and i != 2: bar(2705, y + 6, 2708, ys[i + 1] - 6, .12, CUT - .04, glass)
bar(2699, 2288, 2715, 3428, CUT - .05, CUT, bronze); bar(2716, 2500, 2794, 2508, .13, CUT - .05, bronze); bar(2716, 2677, 2794, 2685, .13, CUT - .05, bronze)
# the rest of the floor: closed, a stone roof with its drawing left faintly visible; it goes on under the tops of the walls and of the core, so that no gap is left between them
mass = [(3995, 1060), (7500, 1060), (7500, 3445), (4417, 3445), (4417, 2828)] + through([(4386, 2806), (4347, 2778), (4300, 2741), (4240, 2690), (4173, 2623), (4091, 2529), (4021, 2430), (3966, 2338)]) + [(3946, 2300), (3921, 2300), (3921, 2268), (3946, 2230), (3946, 1455), (3995, 1380)]; lid = picture('g-lid', W + 'lid.jpg', X0, Y1, 7393 / S, 3566 / S, .9); extrude('service', mass, [], 0, CUT - .01, plaster, lid, 'shell', GP)
# --- basins and granite islands with their rocks
def island(x0, y0, x1, y1, r, h, holes=(), top=black): extrude('island', rrect(x0, y0, x1, y1, r), [rrect(*q) for q in holes], 0, h, black, top, 'shell', GP)
island(1180, 428, 1452, 2050, 125, .42, [(1236, 716, 1396, 1312, 8)]); flat('w', [[G(*p) for p in rrect(1230, 710, 1402, 1318, 4)]], .33, wet, 'floor'); island(2144, 406, 3986, 600, 60, .42, [(2356, 436, 2790, 570, 8), (2952, 436, 3196, 570, 8), (3354, 436, 3780, 570, 8)])
for q in ((2350, 430, 2796, 576), (2946, 430, 3202, 576), (3348, 430, 3786, 576)): flat('w', [[G(*p) for p in rrect(*q, 4)]], .34, wet, 'floor')
island(2208, 2282, 2690, 2406, 10, .5, [(2236, 2306, 2664, 2382, 4)]); flat('w', [[G(*p) for p in rrect(2230, 2300, 2670, 2388, 4)]], .44, wet, 'floor'); island(2312, 3058, 2682, 3424, 10, .32, [(2340, 3086, 2654, 3396, 4)]); flat('w', [[G(*p) for p in rrect(2334, 3080, 2660, 3402, 4)]], .26, wet, 'floor')
# --- cars: the ones of the official render laid over modelled bodies
import mathutils
def hull(p):
    p = sorted(map(tuple, p)); h = []
    for q in (p, p[::-1]):
        s = []
        for v in q:
            while len(s) > 1 and (s[-1][0] - s[-2][0]) * (v[1] - s[-2][1]) - (s[-1][1] - s[-2][1]) * (v[0] - s[-2][0]) <= 0: s.pop()
            s.append(v)
        h += s[:-1]
    return h
def even(p, n):
    p = p + p[:1]; L = [0]; [L.append(L[-1] + math.dist(a, b)) for a, b in zip(p, p[1:])]; o = []
    for i in range(n):
        d = L[-1] * i / n; k = max(j for j in range(len(L)) if L[j] <= d); k = min(k, len(p) - 2); f = (d - L[k]) / max(L[k + 1] - L[k], 1e-6); o.append((p[k][0] + (p[k + 1][0] - p[k][0]) * f, p[k][1] + (p[k + 1][1] - p[k][1]) * f))
    return o
# --- the rocks, by their outlines in the official render and (the red ones in the basins) with its picture on them
ROCKS = dict(a=(.30, .95, [(1280, 799), (1287, 793), (1300, 787), (1307, 784), (1310, 786), (1313, 794), (1317, 805), (1327, 819), (1334, 832), (1341, 845), (1346, 860), (1345, 866), (1332, 870), (1321, 873), (1317, 876), (1314, 873), (1310, 863), (1307, 853), (1298, 844), (1292, 834), (1283, 827), (1280, 819)]),
    b=(.30, .85, [(1312, 980), (1318, 980), (1320, 983), (1331, 987), (1341, 990), (1348, 996), (1343, 1005), (1339, 1013), (1334, 1022), (1330, 1032), (1322, 1041), (1320, 1049), (1312, 1053), (1310, 1059), (1304, 1059), (1301, 1053), (1292, 1050), (1284, 1040), (1284, 1032), (1291, 1021), (1297, 1009), (1297, 995), (1301, 986)]),
    c=(.30, .90, [(1299, 1158), (1328, 1158), (1330, 1168), (1331, 1182), (1332, 1195), (1331, 1214), (1331, 1223), (1328, 1228), (1300, 1228), (1298, 1221), (1298, 1210), (1295, 1198), (1294, 1188), (1290, 1179), (1292, 1169), (1296, 1162)]),
    d=(.40, .80, [(2430, 2302), (2449, 2302), (2464, 2304), (2468, 2310), (2473, 2323), (2476, 2340), (2476, 2370), (2470, 2374), (2449, 2375), (2431, 2373), (2427, 2367), (2423, 2351), (2420, 2342), (2410, 2332), (2410, 2326), (2420, 2313)]))
redpic = picture('gf-rock', W + 'objects-full.jpg', X0, Y1, 4500 / S, 3566 / S, .85, 1.0, 1.05, .5)
for i, (k, (z, h, p)) in enumerate(ROCKS.items()): stone('rock-' + k, even([G(*q) for q in p], 80), z, h, redpic, 'shell', i + 1, .028)
red = mottled(noise_bump(principled('g-red', '#94705f', .9), 9, .9, .05, 8), '#69493e', 4, .5); brown = mottled(noise_bump(principled('g-brown', '#6d5c45', .9), 9, .9, .05, 8), '#463a2a', 4, .5)
stone('rock-e', even([G(*q) for q in ((1449, 2886), (1465, 2880), (1486, 2864), (1504, 2859), (1524, 2867), (1542, 2868), (1555, 2884), (1560, 2904), (1557, 2925), (1548, 2943), (1524, 2939), (1488, 2935), (1461, 2934), (1455, 2912))], 90), .03, .85, red, 'shell', 6, .035)
stone('rock-f', even([G(*q) for q in ((1560, 2898), (1585, 2902), (1601, 2915), (1607, 2941), (1614, 2959), (1609, 2973), (1593, 2980), (1569, 2975), (1540, 2965), (1516, 2955), (1492, 2945), (1490, 2937), (1520, 2920))], 90), .03, .5, brown, 'shell', 7, .03)
stone('boulder', even([G(*q) for q in ((340, 2742), (360, 2747), (378, 2761), (384, 2781), (393, 2800), (380, 2814), (356, 2820), (324, 2820), (305, 2812), (295, 2787), (297, 2767), (311, 2755))], 90), 0, .75, grey, 'shell', 8, .018, 2)
stone('boulder', even([G(*q) for q in ((502, 2828), (522, 2827), (547, 2836), (567, 2852), (573, 2872), (578, 2901), (569, 2923), (547, 2937), (518, 2943), (482, 2941), (473, 2925), (482, 2884), (494, 2852))], 100), 0, .95, grey, 'shell', 9, .018, 2)
stone('boulder', even([G(*q) for q in ((396, 2812), (418, 2806), (434, 2818), (430, 2834), (408, 2838), (394, 2828))], 60), 0, .4, grey, 'shell', 10, .015, 2)
# the sculpture in its basin: three rough-hewn blocks, their heights from the 360 at the entrance, lit from its foot
hew = mottled(noise_bump(principled('g-hewn', '#806157', .8), 16, 1, .05, 10), '#523c37', 6, .6)
hewn('totem', *G(2501.5, 3245), 1.08, 1.09, .3, .92, 0, hew, 'shell', size=.026, freq=8, seed=1, n=70); hewn('totem', *G(2500.5, 3245), 1.09, 1.05, .93, 2.13, 29, hew, 'shell', (.95, .95), foot=.16, size=.036, freq=7, seed=2, n=70); hewn('totem', *G(2498.8, 3246), .51, 1.02, 2.14, 3.25, 5.2, hew, 'shell', (.75, .93), (-.06, 0), size=.028, freq=8, seed=3, n=70)
for x, y in ((2500, 3172), (2427, 3245), (2575, 3245), (2500, 3318)): spot(*G(x, y), .29, 9, 130, 'lamps', (1, .62, .3), 1, .05, aim=(*G(2500, 3245), .9))
# --- the cars
for n, (cx, cy, l, w, a, c0, c1) in dict(car1=(1838, 246, 536, 206, 0, -.20, .43), car2=(628, 1544, 528, 212, 90, -.40, .22), car3=(850, 2572, 560, 212, 7.5, -.40, .22)).items():
    h = [G(*p) for p in even(hull(cut[n]), 40)]; t = math.radians(-a); ux, uy = math.cos(t), math.sin(t); C = G(cx, cy); at = lambda u, v: (C[0] + ux * u * l / S - uy * v * w / S, C[1] + uy * u * l / S + ux * v * w / S)
    soft(n, h, .20, .86, .17, paint, 'cars', px=False); soft(n + '-cabin', [at(u, v) for u, v in ((c0, -.36), (c0 + .1, -.41), (0 if c0 < -.3 else .1, -.42), (c1 - .1, -.41), (c1, -.33), (c1 + .015, 0), (c1, .33), (c1 - .1, .41), (0 if c0 < -.3 else .1, .42), (c0 + .1, .41), (c0, .36), (c0 - .015, 0))], .70, 1.42, .34, paint, 'cars', px=False)
    soft(n + '-under', [at(u, v) for u, v in ((-.45, -.20), (-.42, -.31), (-.35, -.37), (.35, -.37), (.42, -.31), (.45, -.20), (.45, .20), (.42, .31), (.35, .37), (-.35, .37), (-.42, .31), (-.45, .20))], .02, .34, .03, dark, 'cars', smooth=False, px=False)
# --- lobby: reception desk, shelf wall, chairs, lamps
extrude('desk', rrect(3302, 2395, 3392, 2643, 44), [], .13, 1.12, black, black, 'furn', GP); extrude('desk2', rrect(3273, 2550, 3347, 2689, 36), [], .13, .82, black, black, 'furn', GP); box('d1', *G(3322, 2428), .16, .2, 1.12, 1.24, 8, principled('g-brass', '#b9975a', .3, .9), 'furn', px=False)
bar(3500, 2396, 3516, 2682, .12, CUT, wood, 'furn'); [bar(3479, 2396, 3502, 2682, z, z + .03, wood, 'furn') for z in (.5, .95, 1.4, 1.85, 2.3, CUT - .04)]; [bar(3479, y - 2, 3502, y + 2, .12, CUT - .01, wood, 'furn') for y in range(2398, 2684, 40)]; [tube('led', [(*G(3498, 2400), z), (*G(3498, 2680), z)], .008, led, 'furn', smooth=False) for z in (.9, 1.35, 1.8, 2.25, 2.8)]
def tubchair(x, y, a, r=.40):
    c = G(x, y); w = lambda u, v, z: (c[0] + u * math.cos(a) - v * math.sin(a), c[1] + u * math.sin(a) + v * math.cos(a), z); soft('seat', [w(u, v, 0)[:2] for u, v in ellipse(.05, 0, .30, .29, 0, 16)], .14, .52, .09, obj, 'furn', px=False); tube('back', [w(r * math.cos(q), r * math.sin(q), .66) for q in [math.radians(k) for k in range(65, 300, 23)]], .115, obj, 'furn')
tubchair(2873, 2325, math.radians(-70)); tubchair(2794, 2402, math.radians(-5)); shine = glow(principled('g-shine', '#fff1da', .4), (1, .72, .42), 10)
for x, y, h, z in ((2766, 2316, 1.9, .13), (2797, 2322, 1.5, .13), (2835, 3311, 1.8, .39), (2868, 3327, 1.4, .39)): extrude('lamp', [(x + a, y + b) for a, b in polar(0, 0, 10, 16)], [], z, z + h, shine, shine, 'furn', GP); point(*G(x, y), z + h + .05, 26, 'lamps', (1, .7, .42), .12)
# --- lounge, on the outlines of the render
U = lambda p: [G(2720 + u / 2, 2810 + v / 2) for u, v in p]; f0 = .39
soft('sofa-a', U([(232, 600), (362, 600), (368, 690), (386, 742), (432, 776), (600, 822), (783, 880), (745, 1012), (600, 962), (430, 932), (345, 902), (290, 852), (250, 782), (235, 700)]), f0 + .06, f0 + .44, .09, obj, 'furn', px=False); soft('sofa-back', U([(150, 600), (228, 600), (232, 700), (248, 780), (290, 850), (345, 900), (430, 932), (600, 962), (745, 1012), (735, 1090), (560, 1032), (400, 1003), (330, 980), (258, 930), (200, 870), (165, 800), (150, 700)]), f0 + .06, f0 + .74, .1, obj, 'furn', px=False)
soft('sofa-c', U([(792, 886), (1036, 946), (1004, 1086), (758, 1022)]), f0 + .06, f0 + .44, .08, obj, 'furn', smooth=False, px=False); soft('sofa-cb', U([(757, 1024), (1003, 1088), (985, 1153), (738, 1088)]), f0 + .06, f0 + .74, .08, obj, 'furn', smooth=False, px=False)
for x, y, w, d, a in ((290, 826, 105, 58, -48), (482, 940, 130, 62, -8), (610, 976, 130, 58, -10), (870, 1043, 130, 62, -14)): c = U([(x, y)])[0]; pillow('cush', *c, w / 2 / S, d / 2 / S, .17, a, f0 + .56, obj, 'furn', px=False, tilt=10)
for sh, bk in (([(1372, 600), (1455, 575), (1500, 540), (1572, 628), (1487, 733), (1420, 660)], [(1370, 582), (1480, 500), (1520, 488), (1572, 520), (1610, 580), (1612, 618), (1500, 742), (1478, 736), (1560, 636), (1556, 594), (1502, 538), (1470, 552), (1376, 602)]), ([(1500, 818), (1550, 880), (1580, 920), (1540, 1000), (1510, 1008), (1402, 962)], [(1520, 803), (1545, 805), (1635, 900), (1645, 962), (1620, 1012), (1572, 1056), (1530, 1050), (1400, 988), (1402, 966), (1512, 1010), (1548, 1006), (1590, 950), (1584, 915), (1518, 822)]), ([(1210, 915), (1362, 1008), (1300, 1090), (1270, 1080), (1180, 1020), (1165, 1000)], [(1186, 902), (1208, 908), (1164, 1000), (1166, 1030), (1210, 1080), (1262, 1108), (1300, 1090), (1362, 1022), (1366, 1040), (1262, 1140), (1236, 1146), (1160, 1112), (1118, 1052), (1126, 985)])): soft('arm-seat', U(sh), f0 + .06, f0 + .45, .08, obj, 'furn', px=False); soft('arm-back', U(bk), f0 + .06, f0 + .72, .05, obj, 'furn', px=False)
soft('coffee', U([(556, 604), (572, 562), (620, 556), (700, 575), (757, 602), (830, 575), (892, 585), (940, 630), (946, 672), (920, 710), (860, 742), (760, 770), (700, 757), (642, 702), (580, 662)]), f0 + .30, f0 + .37, .02, marble, 'furn', px=False); soft('coffee-leg', U([(640, 610), (720, 620), (800, 660), (850, 690), (760, 720), (690, 690)]), f0, f0 + .3, .02, black, 'furn', px=False)
for x, y, r, h in ((1346, 805, 106, .42), (187, 543, 49, .55), (246, 567, 30, .45), (1587, 762, 33, .5), (1422, 1073, 33, .5), (1068, 1032, 33, .5)): c = U([(x, y)])[0]; soft('side', polar(*c, r / 2 / S, 24), f0 + h - .05, f0 + h, .015, marble, 'furn', px=False); soft('sideleg', polar(*c, r / 5 / S, 16), f0, f0 + h - .05, .01, black, 'furn', px=False)
box('idol', *U([(1545, 267)])[0], .30, .44, .78, 1.7, 0, black, 'furn', px=False, bevel=.04)
# --- planting: hedge along the screen, tropical beds, trees outside
kn = [(330, 330), (215, 420), (145, 560), (105, 760), (100, 960), (118, 1130), (160, 1330), (205, 1540), (215, 1760), (195, 1980), (150, 2200), (110, 2380), (100, 2560), (125, 2750), (190, 2920), (300, 3060)]
line = [G(*p) for p in even(kn + kn[::-1][1:-1], 200)][:101]
for i, (a, b) in enumerate(zip(line[::3], line[3::3])): m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); o = plant('hedge', *m, 0, 1, rnd=rnd, ang=math.atan2(b[1] - a[1], b[0] - a[0])); d = math.dist(a, b); o.scale = (d * 1.08, .62, 1.25)
bed = [G(*p) for p in ((330, 560), (322, 900), (322, 2400), (345, 2600), (285, 2600), (215, 2300), (262, 1900), (268, 1560), (215, 1250), (165, 1000), (180, 640), (260, 470))]; TROP = [('phil', 5, .75), ('cord', 3, .85), ('fern', 4, .75), ('spike', 2, .8), ('palm', 1, 1.2)]
scatter(bed, TROP, .62, .02, .8, rnd, limit=95); beds = ([(440, 2835), (1230, 2835), (1230, 3010), (440, 3010)], [(180, 2700), (420, 2700), (520, 2820), (430, 3010), (420, 3120), (330, 3120), (190, 2900)], [(410, 60), (560, 60), (450, 240), (350, 330), (340, 250)])
for b in beds: scatter([G(*p) for p in b], TROP + [('palm', 5, 1.55)], .55, .02, .85, rnd, limit=70)
extrude('planter', rrect(1984, 2928, 2168, 3050, 8), [rrect(1996, 2940, 2156, 3038, 6)], 0, .5, black, black, 'shell', GP); flat('ps', [[G(*p) for p in rrect(1990, 2934, 2162, 3044, 4)]], .45, soil, 'floor'); scatter([G(*p) for p in ((2005, 2950), (2150, 2950), (2150, 3030), (2005, 3030))], [('phil', 2, .6), ('fern', 2, .6)], .3, .45, .8, rnd, limit=16)
for x, y in ((-31.6, -14.5), (-34.8, -10.2), (-31.8, -5.6), (-35.6, -2.0), (-32.6, 2.8), (-36.2, 6.6), (-32.2, 9.6), (-35.2, 14.0), (-31.2, 16.8), (-38.6, 1.8), (-39.2, 11), (-38.8, -7), (-38.2, -14), (-27.5, 20.6), (-20, 21.6), (-24.5, -20.8), (-15, -21.6), (-4, -21.4), (8, -21.6), (18, -21.6), (-10, 21.8), (2, 22), (14, 21.8)): big_tree(x, y, 0, rnd.uniform(2.6, 3.7), rnd.uniform(5.2, 6.8), rnd)
under = [G(*p) for p in ((-1100, -60), (30, -60), (60, 500), (0, 1000), (120, 1500), (120, 2000), (0, 2600), (120, 3100), (330, 3560), (-1100, 3560))]; scatter(under, [('phil', 3, 1), ('fern', 3, 1), ('hedge', 1, .9)], 1.0, 0, .95, rnd, limit=150)
# --- lamps
GOLD, SOFT = (1, .66, .34), (1, .77, .66)
def pool(x, y, p=1, z=6.4): spot(*G(x, y), z, 330 * p * rnd.choice((.55, .8, 1, 1.25)), 62, 'lamps', GOLD, 1, .1); spot(*G(x, y), z, 34 * p, 150, 'lamps', SOFT, 1, .5)
for x, y in [(x + (y % 7) * 9, y) for x in (640, 960) for y in range(330, 2760, 330)] + [(x, y + (x % 5) * 8) for x in range(1560, 5900, 340) for y in (210, 830)] + [(1700, y) for y in range(1130, 2760, 330)] + [(1950, y) for y in range(1300, 2600, 330)]: pool(x, y, .62)
WG = lambda x, y, p=1: spot(*G(x, y), CUT - .05, 74 * p, 66, 'lamps', GOLD, .5)          # wall washers, their light ends below the cut
for x in list(range(2215, 2925, 130)) + list(range(3225, 3940, 130)): WG(x, 1190); WG(x, 2262) if x < 2205 else None
for y in range(1270, 2230, 130): WG(2146, y)
for c, hx, hy in (((1315, 531), 75, 79), ((1315, 1508), 75, 79), ((1315, 1950), 75, 79), ((2240, 501), 75, 84), ((2872, 501), 60, 86), ((3275, 501), 60, 86), ((3875, 501), 75, 84), ((2250, 2968), 74, 83), ((1314, 2975), 74, 76)):
    for dx, dy in ((hx + 22, 0), (-hx - 22, 0), (0, hy + 22), (0, -hy - 22)): WG(c[0] + dx, c[1] + dy, .9)
for x, y in [(x, y) for x in range(2250, 2700, 190) for y in (2480, 2660, 2850)] + [(x, 3150) for x in (700, 1000, 1300, 1800, 2100)]: spot(*G(x, y), 4.6, 150, 74, 'lamps', GOLD, 1, .06)
for x, y in [(x, y) for x in range(2790, 3480, 165) for y in (2345, 2480, 2620, 2760)] + [(x, y) for x in range(2830, 3560, 165) for y in (2905, 3040, 3180, 3330)] + [(x, 1762) for x in range(3000, 3900, 180)] + [(3060, y) for y in (1950, 2080, 2210)] + [(3600, 2350), (3780, 2350), (3650, 2740)]: spot(*G(x, y), CUT - .05, 80, 54, 'lamps', GOLD, .75); spot(*G(x, y), CUT - .04, 15, 158, 'lamps', SOFT, 1, .3)
for x, y in ((3650, 2540), (3900, 2560), (3750, 3000), (3750, 3250), (4050, 3200), (4250, 3000), (4050, 2850), (2500, 1450), (2500, 1750), (3060, 1500), (2350, 2030), (2700, 2030)): spot(*G(x, y), CUT - .05, 26, 150, 'lamps', SOFT, 1, .3)
for y in range(780, 1300, 120): [spot(*G(x, y), .36, 5, 150, 'lamps', (1, .8, .6), 1, .05, aim=(*G(1316, y), .3)) for x in (1240, 1392)]
for x, y in ((2091, 2425), (2091, 2545), (2060, 2690), (1880, 2800)): extrude('bollard', [(x + a, y + b) for a, b in polar(0, 0, 9, 14)], [], .1, 1.0, shine, bronze, 'shell', GP); point(*G(x, y), 1.06, 22, 'lamps', GOLD, .08)
for i, p in enumerate(line[4::9]): spot(p[0] + .9, p[1], .15, 22, 80, 'lamps', GOLD, .6, aim=(p[0] - .3, p[1], 2.2))
for x, y in ((520, 2920), (760, 2920), (1000, 2920), (1180, 2920), (330, 2990), (440, 150)): point(*G(x, y), .9, 9, 'lamps', GOLD, .15)
for x, y in ((4650, 1500), (4800, 2250), (5650, 1500), (5650, 2300), (5300, 3050), (6300, 3050)): spot(*G(x, y), 9, 105, 128, 'lamps', SOFT, 1, .6)          # a soft light on the closed part, or it would be a black hole in the evening
for x, y in ((-35.5, -12.4), (-35, -4), (-35.6, 4.4), (-35, 12.2)): spot(x, y, 10.5, 330, 118, 'lamps', GOLD, 1, .3)          # street lamps over the trees outside
sc['view'] = json.dumps(dict(height=62, ppm=30, cx=-6.4, cy=.2, width=1920, h=1080)); bpy.ops.wm.save_as_mainfile(filepath=W + 'ground-scene.blend'); print('saved; lights', len(coll('lamps').objects), 'objects', len(bpy.data.objects))
