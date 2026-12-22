"""The amenity deck on level 5: gardens, pool, terrace and lower sun deck on the lines of the shot-list drawing, in the stones of the 360s,
and the rooms inside with the walls of the same drawing. Deck pixels are those of deckNav.json (2576 x 1261), 35.2 to the metre.
   blender -b --factory-startup -P 15-deck-scene.py"""
import bpy, sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pvlib import *; from pvplants import *
W = WORK + 'deck/'; TEX = APP + 'public/tex/'; S = 35.2; D = lambda x, y: ((x - 1066) / S, (648 - y) / S); DP = lambda p: D(*p); C = lambda u, v: D(440 + u / 1.4484, 210 + v / 1.4484); CP = lambda p: C(*p); CUT = 2.6; rnd = random.Random(8)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def world_tex(name, f, size, rough, bump=.25, spec=.4, gain=1, sat=1, rot=0):
    """a floor picture that repeats every `size` metres of the world"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    g = t.nodes.new('ShaderNodeNewGeometry'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size, 1 / size, 0); mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot)); i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(f, check_existing=True); i.interpolation = 'Cubic'; t.links.new(g.outputs['Position'], mp.inputs[0]); t.links.new(mp.outputs[0], i.inputs[0]); out = i.outputs[0]
    if gain != 1 or sat != 1: h = t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value = gain; h.inputs['Saturation'].default_value = sat; t.links.new(out, h.inputs['Color']); out = h.outputs[0]
    t.links.new(out, b.inputs['Base Color'])
    if bump: u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .005; t.links.new(i.outputs[0], u.inputs['Height']); t.links.new(u.outputs['Normal'], b.inputs['Normal'])
    return m
green = world_tex('d-green', W + 'green.jpg', 12, .5); silver = world_tex('d-silver', W + 'silver.jpg', 12, .55); silverh = world_tex('d-silverh', W + 'silver.jpg', 12, .55, rot=90); pale = world_tex('d-pale', W + 'pale.jpg', 12, .6); boards = world_tex('d-boards', W + 'boards.jpg', 12, .6, .5, rot=90); terra = world_tex('d-terra', W + 'terra.jpg', 12, .6); lawn = world_tex('d-lawn', W + 'lawn.jpg', 11, .95, .9, .1)
oak = world_tex('d-oak', TEX + 'floor_oak_light.jpg', 2.4, .45, .1, gain=.9, sat=.8); stonef = world_tex('d-stonefl', TEX + 'floor_limestone.jpg', 2.4, .45, .1); rubber = world_tex('d-rubber', TEX + 'rubber_weave.jpg', 1.2, .85, .3, gain=2.1); carpet = world_tex('d-carpet', TEX + 'carpet_tile.jpg', 2.0, .95, .4); mosaic = world_tex('d-mosaic', TEX + 'floor_stone_grey.jpg', 2.4, .4, .1)
soil = noise_bump(principled('d-soil', '#2a2118', 1), 18, .8, .03); clad = uv_image('d-clad', TEX + 'stone_moca.jpg', .7, 2.2, TEX + 'stone_moca_n.jpg', .3, .55, .6); cap = noise_bump(principled('w-cap', '#a8a196', .85), 30, .1, .004); plaster = noise_bump(principled('d-plaster', '#cfc6b8', .9), 14, .15, .006); wood = uv_image('d-wood', TEX + 'wood_ash.jpg', .5, 1.6, TEX + 'wood_ash_n.jpg', .3, .9, .8); bronze = noise_bump(principled('d-bronze', '#2e2622', .42, .4), 30, .08, .003); dark = principled('d-dark', '#141416', .8); conc = noise_bump(principled('d-conc', '#5f5c57', .9), 12, .2, .004); smoked = uv_image('d-smoked', TEX + 'wood_smoked.jpg', .5, 1.2, TEX + 'wood_smoked_n.jpg', .3, .8, .8); teak = uv_image('d-teak', TEX + 'wood_teak.jpg', .5, 1.0, TEX + 'wood_teak_n.jpg', .3, .9, .8)
cream = noise_bump(principled('d-cream', '#e7e2d8', .95), 160, .4, .003); weave = noise_bump(principled('d-weave', '#5b5047', .8), 55, .9, .008); gold = principled('d-gold', '#9a8a55', .4, .3); black = principled('d-black', '#1b1b1d', .5); steel = principled('d-steel', '#8d8d8c', .3, .9); white = principled('d-white', '#e9e8e4', .4); mint = noise_bump(principled('d-mint', '#a9c0ac', .9), 120, .3, .003); wall_green = leaf_material('leaf-wall', '#22391c', '#466129', .5, .25)
led = glow(principled('d-led', '#efe3cf', .6), (1, .74, .44), 7); shine = glow(principled('d-shine', '#fff1da', .4), (1, .72, .42), 9)
glass = bpy.data.materials.new('d-glass'); glass.use_nodes = True; t = glass.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .02; tr = t.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.86, .92, .91, 1); mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .16; t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(b.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], t.nodes['Material Output'].inputs['Surface'])
def pool_mat(name, gain, tint, deep):
    """dark green tiles seen through still water: the tile picture bent a little by the ripples, a wet mirror on top"""
    m = world_tex(name, W + 'pool.jpg', 12, .03, 0, .55, gain, .72); t = m.node_tree; b = t.nodes['Principled BSDF']; g = t.nodes.new('ShaderNodeNewGeometry'); n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.6; n.inputs['Detail'].default_value = 3; t.links.new(g.outputs['Position'], n.inputs['Vector'])
    u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .16; u.inputs['Distance'].default_value = .05; t.links.new(n.outputs[0], u.inputs['Height']); t.links.new(u.outputs[0], b.inputs['Normal'])
    mp = next(q for q in t.nodes if q.type == 'MAPPING'); v = t.nodes.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY_ADD'; k = next(q for q in t.nodes if q.type == 'TEX_NOISE'); v.inputs[1].default_value = (deep, deep, 0); t.links.new(k.outputs['Color'], v.inputs[0]); t.links.new(g.outputs['Position'], v.inputs[2]); t.links.new(v.outputs[0], mp.inputs[0])
    s = b.inputs['Base Color']; x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MIX'; x.inputs[0].default_value = tint[3]; t.links.new(s.links[0].from_socket, x.inputs[6]); x.inputs[7].default_value = (*tint[:3], 1); t.links.new(x.outputs[2], s); return m
shallow = glow(pool_mat('d-shallow', .80, (.020, .042, .040, .35), .12), (.10, .46, .40), .016); deepw = glow(pool_mat('d-deep', .52, (.010, .027, .030, .55), .3), (.08, .42, .40), .011)
F = 'floor'; Sx = 'shell'; A = 'furn'
def box4(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def lay(pts, z, m, name='lay', conv=DP): return flat(name, [[conv(p) for p in pts]], z, m, F)
def rr(x0, y0, x1, y1, r, z, m): return lay(rrect(x0, y0, x1, y1, min(r, (x1 - x0) / 2, (y1 - y0) / 2)), z, m)
def curb(pts, h, w=6, m=pale, inner=soil, z=.0, conv=DP):
    """a planter: a stone rim of width w (pixels) round soil"""
    q = [conv(p) for p in pts]; n = len(q); a = sum(p[0] * r[1] - r[0] * p[1] for p, r in zip(q, q[1:] + q[:1])); sg = 1 if a > 0 else -1; inn = []
    for i in range(n):
        p, r = q[i - 1], q[(i + 1) % n]; dx, dy = r[0] - p[0], r[1] - p[1]; d = math.hypot(dx, dy) or 1; inn.append((q[i][0] - sg * dy / d * w / S, q[i][1] + sg * dx / d * w / S))
    extrude('curb', q, [inn], z, z + h, m, m, Sx); flat('soil', [inn], z + h - .04, inner, F); return inn
def even(p, n, closed=True):
    p = list(p) + ([p[0]] if closed else []); L = [0]; [L.append(L[-1] + math.dist(a, b)) for a, b in zip(p, p[1:])]; o = []
    for i in range(n):
        d = L[-1] * i / (n if closed else n - 1); k = max(j for j in range(len(L)) if L[j] <= d + 1e-9); k = min(k, len(p) - 2); f = (d - L[k]) / max(L[k + 1] - L[k], 1e-6); o.append((p[k][0] + (p[k + 1][0] - p[k][0]) * f, p[k][1] + (p[k + 1][1] - p[k][1]) * f))
    return o
TROP = [('phil', 5, .8), ('fern', 4, .85), ('spike', 3, .85), ('cord', 1.2, .85)]; LOW = [('fern', 5, .6), ('spike', 3, .55), ('phil', 2, .55)]
def garden(pts, z=.2, kinds=TROP, gap=.62, size=.85, limit=400): return scatter([DP(p) for p in pts], kinds, gap, z, size, rnd, tries=6000, limit=limit)
# --- the planted ground of the whole deck and its edge
curve = [(430, 183), (305, 183), (240, 205), (195, 245), (170, 310), (172, 385), (192, 470), (212, 560), (216, 640), (206, 720), (182, 800), (166, 870), (172, 945), (205, 1005), (260, 1048), (330, 1072), (432, 1080)]
outer = [(x - 45 if 0 < i < 16 else x, y) for i, (x, y) in enumerate(curve)]; ring = [(425, 12), (2300, 12), (2440, 20), (2520, 62), (2548, 130), (2548, 1130), (2520, 1200), (2440, 1244), (2300, 1250), (425, 1250)]
extrude('slab', outer + [(425, 1080), (425, 1250)] + ring[::-1][1:-1] + [(425, 12), (425, 183)], [], -1.9, -.02, bronze, soil, Sx, DP) if False else None
lay(outer, .06, soil); lay([(425, 12), (2300, 12), (2300, 1250), (425, 1250)], -.04, soil); lay([(2290, 12), (2440, 20), (2520, 62), (2548, 130), (2548, 1130), (2520, 1200), (2440, 1244), (2290, 1250)], -1.25, soil)
# --- pet park
lay([(317, 184), (470, 184), (470, 1078), (375, 1078), (352, 1030), (350, 945), (300, 880), (290, 815), (330, 760), (345, 690), (345, 487), (372, 455), (362, 400), (376, 330), (370, 285), (317, 262)], .10, silverh); lay([(312, 183), (470, 183), (470, 200), (312, 200)], .099, silverh)
lay([(317, 187), (300, 190), (250, 212), (206, 255), (186, 340), (243, 340), (243, 300), (262, 262), (317, 258)], .115, pale); lay([(186, 340), (243, 335), (262, 365), (285, 420), (305, 487), (310, 690), (290, 745), (250, 800), (200, 790), (222, 700), (228, 620), (214, 540), (192, 440)], .12, lawn)
lay([(200, 790), (250, 800), (262, 860), (300, 930), (350, 965), (350, 1030), (250, 985), (200, 930), (184, 870)], .115, pale)
stp = [(305, 487), (345, 487), (345, 690), (330, 760), (290, 815), (300, 880), (262, 860), (250, 800), (290, 745), (310, 690)]; lay(stp, .118, lawn)
for i in range(4):          # the curved stone steps down to the lawn, grass between them
    f = i / 3.4; ln = [(305 + 40 * f, 487), (310 + 35 * f, 690), (290 + 40 * f, 748), (250 + 42 * f, 800), (262 + 38 * f, 862)]; q = even(ln, 40, False); w = 4.2; extrude('step', [(x - w, y) for x, y in q] + [(x + w, y) for x, y in q[::-1]], [], .08, .15 + .05 * i, pale, pale, Sx, DP)
island = [(262, 262), (317, 258), (370, 285), (376, 330), (362, 400), (372, 455), (345, 487), (305, 487), (285, 420), (262, 365), (243, 335), (243, 300)]; curb(island, .35, 5); garden(island, .3, LOW, .5, .9, 60)
south = [(300, 880), (350, 945), (352, 965), (300, 930), (262, 860)]; curb(south, .3, 4); garden(south, .25, LOW, .45, .8, 24)
edge = [p for p in curve[1:-1]]; band = edge + outer[1:-1][::-1]; garden(band, .10, [('spike', 5, .62), ('fern', 4, .62)], .42, .85, 260)
# --- the garden walks north and south
nw = [(467, 68), (893, 68), (893, 125), (1190, 125), (1190, 68), (1508, 68), (1508, 122), (1652, 122), (1652, 183), (1590, 183), (1590, 236), (1545, 236), (1545, 183), (1098, 183), (1098, 330), (1035, 330), (1035, 183), (712, 183), (712, 128), (515, 128), (515, 183), (470, 183)]
lay(nw, .02, silver); rr(1195, 72, 1505, 118, 6, .03, pale); sw = [(470, 1080), (470, 1168), (1800, 1168), (1800, 1000), (1742, 1000), (1742, 1108), (1330, 1108), (1330, 1096), (1300, 1096), (1300, 1108), (1098, 1108), (1098, 930), (1035, 930), (1035, 1108), (892, 1108), (892, 1085), (846, 1085), (846, 1108), (515, 1108), (515, 1080)]; lay(sw, .02, silver)
for x0, x1 in ((475, 612), (742, 835), (1155, 1220), (1330, 1410)): rr(x0, 1160, x1, 1200, 5, .03, pale)
for x0, y0, x1, y1, h in ((520, 134, 706, 226, .45), (716, 188, 1030, 226, .4), (1103, 188, 1540, 226, .4), (520, 1086, 840, 1104, .4), (898, 1086, 1030, 1104, .4), (1103, 1086, 1296, 1104, .4), (1336, 1086, 1660, 1104, .4), (1596, 188, 1650, 232, .4)): curb(rrect(x0, y0, x1, y1, 7), h, 3.5); garden(box4(x0 + 5, y0 + 5, x1 - 5, y1 - 5), h - .05, TROP, .5, .72, int((x1 - x0) * (y1 - y0) / 300))
for pts, h, n in (([(430, 16), (2262, 16), (2262, 62), (1980, 62), (1965, 72), (1700, 90), (1648, 112), (1512, 112), (1512, 62), (1186, 62), (1186, 118), (898, 118), (898, 62), (462, 62), (462, 180), (430, 180)], .5, 330), ([(430, 1086), (464, 1086), (464, 1206), (1870, 1206), (1870, 1246), (430, 1246)], .5, 230), (box4(616, 1172, 738, 1205), .45, 26), (box4(839, 1172, 1151, 1205), .45, 60), (box4(1224, 1172, 1326, 1205), .45, 22), (box4(1414, 1172, 1798, 1205), .45, 76), ([(1806, 1000), (1862, 1000), (1862, 1200), (1806, 1200)], .45, 40), ([(1745, 1115), (1745, 1004), (1690, 1004), (1690, 1106)], .4, 26), ([(2204, 1136), (2248, 1136), (2248, 1246), (2204, 1246)], .4, 20)): curb(pts, h, 4); garden(pts, h - .05, TROP, .6, .9, n)
rr(2250, 1136, 2415, 1245, 6, .05, noise_bump(principled('d-gravel', '#7b766e', .95), 26, 1, .04))
# clipped green walls along the neighbours, 3 m high in the north, lower in the south
def green_wall(x0, x1, y, h, th=.55, z=.4):
    (ax, ay), (bx, _) = D(x0, y), D(x1, y); n = max(1, round((bx - ax) / 1.2)); w = (bx - ax) / n
    for i in range(n): o = plant('hedge', ax + (i + .5) * w, ay, z, 1, rnd=rnd, ang=rnd.choice((0, math.pi))); o.scale = (w * 1.06, th, h)
green_wall(436, 1010, 22, 2.9); green_wall(1130, 2262, 22, 2.9); green_wall(436, 1866, 1240, 2.3); green_wall(1010, 1130, 22, 2.2)
# --- the terrace
lay([(1655, 122), (1700, 100), (1955, 78), (2268, 78), (2268, 135), (1960, 135), (1960, 360), (2028, 360), (2028, 925), (1960, 925), (1960, 1000), (1935, 1035), (1868, 1035), (1868, 1000), (1684, 1000), (1684, 740), (1660, 740), (1660, 565), (1684, 565), (1684, 280), (1655, 280)], .02, green)
for x0, y0, x1, y1 in ((1796, 284, 1808, 996), (1690, 420, 1868, 428), (1690, 860, 1868, 868), (1796, 600, 1870, 606), (1796, 662, 1870, 668), (1926, 366, 1934, 916), (1690, 584, 1796, 590), (1690, 678, 1796, 684)): rr(x0, y0, x1, y1, 1, .026, pale)
for x0, y0, x1, y1, r, h, k in ((1870, 477, 1922, 795, 14, .45, 44), (1690, 533, 1790, 580, 12, .45, 16), (1690, 690, 1790, 735, 12, .45, 16), (1924, 282, 1954, 356, 4, .5, 12), (1924, 922, 1954, 988, 4, .5, 12), (1656, 186, 1795, 276, 16, .5, 46), (1662, 286, 1682, 530, 4, .35, 16), (1662, 742, 1682, 996, 4, .35, 16)): curb(rrect(x0, y0, x1, y1, r), h, 4); garden(box4(x0 + 6, y0 + 6, x1 - 6, y1 - 6), h - .05, [('phil', 6, .62), ('fern', 3, .62), ('spike', 1, .6)], .42, .85, k)
lay([(x, y) for x, y in ellipse(1880, 638, 11, 62, 0)], .46, noise_bump(principled('d-pebble', '#6a5f55', .9), 30, 1, .03)); br = noise_bump(principled('d-sculpt', '#5a3226', .45, .25), 26, .35, .01)
soft('boat', [DP(p) for p in ((1872, 575), (1884, 568), (1893, 600), (1896, 640), (1892, 684), (1882, 708), (1871, 700), (1866, 660), (1865, 612))], .45, 1.05, .22, br, A, px=False); soft('boat2', [DP(p) for p in ((1876, 590), (1886, 600), (1889, 640), (1884, 680), (1876, 690), (1872, 640))], 1.0, 1.5, .2, br, A, px=False)
# --- the pool
extrude('rim', rrect(1958, 135, 2434, 1057, 34), [rrect(1963, 140, 2424, 1052, 30)], -1.3, .06, pale, pale, Sx, DP); lay(rrect(1962, 139, 2425, 1053, 30), -.02, shallow); lay(rrect(2186, 141, 2424, 1051, 28), -.012, deepw)
lay([(1955, 360), (2028, 360), (2028, 925), (1955, 925)], .022, green); [rr(*q, .03, pale) for q in ((2022, 356, 2030, 929, 1), (1955, 354, 2030, 361, 1), (1955, 924, 2030, 931, 1), (1955, 135, 1963, 361, 1), (1955, 924, 1963, 1036, 1), (1955, 133, 2268, 141, 1))]
for x0, y0, x1, y1 in ((1984, 150, 2092, 344), (2100, 604, 2170, 656), (1970, 936, 2100, 1000), (2146, 940, 2188, 1040), (2034, 452, 2053, 525), (2034, 748, 2053, 820)): rr(x0, y0, x1, y1, 3, -.010, glow(pool_mat('d-step', 1.05, (.032, .066, .060, .25), .08), (.10, .46, .40), .02))
for y0, y1 in ((388, 590), (682, 884)): extrude('raft', rrect(2055, y0, 2168, y1, 9), [], -.05, .14, pale, pale, Sx, DP)
for x0, y0, x1, y1, h in ((2104, 140, 2130, 355, .4), (2058, 282, 2133, 358, .4), (2115, 928, 2140, 1155, .4)): curb(rrect(x0, y0, x1, y1, 4), h, 3); garden(box4(x0 + 4, y0 + 4, x1 - 4, y1 - 4), h - .05, [('phil', 6, .62), ('fern', 3, .6)], .42, .85, 24)
for y0, y1 in ((970, 990), (996, 1030)): extrude('slabstep', box4(1966, y0, 2008, y1), [], -.05, .05, silver, silver, Sx, DP)
# --- cabana, pavilion, ramp, stairs and the lower deck
rr(1925, 1035, 2115, 1150, 3, .10, terra); rr(1978, 26, 2137, 78, 3, .10, terra); [extrude('lip', rrect(*q, 3), [rrect(q[0] + 3, q[1] + 3, q[2] - 3, q[3] - 3, 2)], 0, .12, pale, pale, Sx, DP) for q in ((1922, 1032, 2118, 1153), (1975, 23, 2140, 81))]
lay([(1868, 1035), (1922, 1035), (1922, 1160), (2142, 1160), (2142, 1075), (2385, 1075), (2385, 1130), (2198, 1130), (2198, 1213), (1868, 1213)], .02, silver)
lay([(2340, 48), (2480, 48), (2536, 130), (2536, 1132), (2385, 1132), (2385, 1057), (2440, 1040), (2440, 190), (2412, 135), (2340, 115)], -1.2, boards)
for i in range(7): x = 2268 + i * 10.6; extrude('stair', box4(x, 48, x + 10.6, 115), [], -1.3, -.03 - i * .165, pale, pale, Sx, DP)
def bar(x0, y0, x1, y1, z0, z1, m, conv=D, c=Sx): (a, b), (p, q) = conv(x0, y0), conv(x1, y1); return box('bar', (a + p) / 2, (b + q) / 2, abs(p - a), abs(q - b), z0, z1, 0, m, c, px=False)
bar(2142, 1132, 2385, 1136, -1.2, .35, pale); bar(2340, 40, 2480, 46, -1.2, .4, pale); green_wall(2205, 2246, 1150, 1.4, .8); garden([(2350, 18), (2440, 22), (2500, 60), (2530, 120), (2480, 44), (2350, 44)], -1.2, TROP, .55, .9, 26); garden([(2425, 1140), (2540, 1140), (2515, 1200), (2440, 1240), (2425, 1240)], -1.2, TROP, .55, .95, 60)
for q in ((1925, 1147, 2115, 1151), (2111, 1035, 2115, 1150)):          # slatted screens
    n = int(max(abs(q[2] - q[0]), abs(q[3] - q[1])) / 3.4); hz = abs(q[2] - q[0]) > abs(q[3] - q[1])
    for i in range(n): bar(*((q[0] + i * 3.4, q[1], q[0] + i * 3.4 + 1.5, q[3]) if hz else (q[0], q[1] + i * 3.4, q[2], q[1] + i * 3.4 + 1.5)), .1, CUT, smoked)
for i in range(47): bar(1979 + i * 3.4, 26, 1979 + i * 3.4 + 1.5, 29, .1, CUT, smoked)
for x, y in ((1928, 1038), (1928, 1147), (2112, 1038), (2112, 1147), (1981, 75), (2134, 75), (1981, 29), (2134, 29)): bar(x - 2, y - 2, x + 2, y + 2, .1, CUT, bronze)
# glass railing round the open edges
for ln in ([(2545, 128), (2545, 1134)], [(2545, 128), (2518, 64), (2440, 22), (2342, 14)], [(2545, 1134), (2518, 1198), (2440, 1242), (2300, 1248)]):
    q = [D(*p) for p in ln]; z0 = -1.2
    for a, b in zip(q, q[1:]): mesh_obj('rail', [(*a, z0), (*b, z0), (*b, z0 + 1.5), (*a, z0 + 1.5)], [(0, 1, 2, 3)], glass, Sx); tube('top', [(*a, z0 + 1.52), (*b, z0 + 1.52)], .025, bronze, Sx, smooth=False)
q = [D(*p) for p in [(x - 6, y) for x, y in outer[1:-1]]]; V = [(x, y, z) for x, y in q for z in (.1, 1.45)]; mesh_obj('rail', V, [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(len(q) - 1)], glass, Sx); tube('top', [(x, y, 1.47) for x, y in q], .025, bronze, Sx)
# --- the building: glass front, stone columns, core and rooms
env = [(62, 34), (1752, 34), (1752, 1252), (1400, 1252), (1400, 1275), (992, 1275), (992, 1255), (832, 1255), (832, 1258), (456, 1258), (456, 1202), (62, 1202)]
flat('inside', [[CP(p) for p in env]], .03, stonef, F)
for pts, m in (([(68, 36), (460, 36), (460, 280), (190, 280), (190, 560), (68, 560)], oak), ([(470, 36), (815, 36), (815, 338), (525, 338), (525, 270), (470, 270)], oak), ([(68, 712), (452, 712), (452, 915), (815, 915), (815, 1108), (452, 1108), (452, 1195), (68, 1195)], rubber), ([(1405, 700), (1745, 700), (1745, 1245), (1405, 1245)], oak), ([(1000, 875), (1328, 875), (1328, 1088), (1000, 1088)], carpet), ([(1000, 45), (1735, 45), (1735, 405), (1700, 515), (1380, 550), (1335, 340), (1000, 340)], mosaic), ([(465, 1155), (820, 1155), (820, 1250), (465, 1250)], mosaic), ([(518, 396), (812, 396), (812, 528), (518, 528)], conc), ([(520, 692), (812, 692), (812, 815), (520, 815)], conc), ([(1000, 1100), (1325, 1100), (1325, 1255), (1000, 1255)], conc), ([(1340, 865), (1395, 865), (1395, 1100), (1340, 1100)], conc), ([(370, 285), (520, 285), (520, 555), (370, 555)], conc)): flat('room', [[CP(p) for p in pts]], .036, m, F)
WL = [  # walls of the drawing: x0 y0 x1 y1 in the drawing's own pixels
 (467, 348, 843, 396), (467, 348, 518, 556), (812, 348, 843, 556), (518, 528, 560, 538), (620, 528, 843, 538), (540, 396, 548, 480), (518, 476, 548, 484), (460, 680, 516, 865), (516, 815, 843, 865), (812, 680, 843, 865), (516, 680, 600, 692), (655, 672, 705, 692), (750, 680, 812, 692), (583, 692, 592, 815), (657, 692, 666, 815),
 (975, 348, 1345, 396), (968, 348, 987, 556), (1130, 396, 1157, 556), (1302, 348, 1345, 556), (987, 546, 1002, 556), (1112, 546, 1174, 556), (1286, 546, 1302, 556), (968, 680, 987, 865), (975, 815, 1345, 865), (1130, 680, 1157, 815), (1302, 680, 1345, 815), (987, 680, 1002, 690), (1112, 680, 1174, 690), (1286, 680, 1302, 690),
 (458, 36, 470, 200), (478, 150, 528, 190), (525, 336, 843, 348), (460, 270, 470, 348), (517, 275, 527, 348), (470, 270, 527, 277), (820, 36, 832, 190), (820, 190, 832, 270), (820, 325, 832, 348), (985, 36, 1000, 250), (985, 310, 1000, 348), (187, 281, 402, 291), (398, 281, 406, 345), (187, 291, 196, 560), (360, 470, 368, 556), (125, 455, 134, 512), (120, 552, 196, 562), (368, 552, 470, 562), (62, 700, 125, 712), (180, 700, 455, 712), (360, 675, 455, 685), (443, 700, 455, 905), (443, 865, 575, 880), (570, 868, 830, 880), (445, 905, 828, 918), (816, 905, 828, 1105), (455, 1106, 828, 1118), (455, 1118, 466, 1255), (520, 1143, 828, 1154), (818, 1118, 830, 1258), (985, 865, 1336, 875), (1328, 865, 1338, 1098), (988, 1088, 1338, 1100), (985, 865, 996, 920), (985, 965, 996, 1100), (990, 1100, 1000, 1272), (1325, 1100, 1397, 1262), (1000, 1250, 1397, 1272), (1340, 860, 1397, 868), (1340, 940, 1397, 948), (1340, 1020, 1397, 1028),
 (1395, 688, 1406, 1250), (1395, 688, 1608, 700), (1690, 700, 1745, 712), (1595, 515, 1606, 570), (1595, 655, 1606, 712), (1600, 510, 1750, 520), (1022, 44, 1030, 140), (1095, 44, 1103, 140), (1150, 44, 1158, 210), (1208, 44, 1216, 140), (1322, 44, 1336, 350), (1000, 138, 1100, 146), (1095, 208, 1225, 216), (1000, 244, 1060, 252), (1250, 244, 1325, 252), (1000, 318, 1325, 328), (1336, 138, 1500, 146), (1336, 240, 1500, 250), (1436, 44, 1443, 140), (1495, 44, 1506, 215), (1495, 285, 1506, 345), (1336, 340, 1560, 350), (1555, 150, 1565, 340), (1505, 150, 1560, 157), (1690, 150, 1738, 158), (1728, 44, 1738, 410), (1560, 335, 1605, 344), (1690, 335, 1738, 344), (1380, 350, 1388, 552), (1440, 350, 1448, 440), (1380, 438, 1545, 448), (1536, 345, 1545, 445), (1595, 405, 1740, 413), (1595, 405, 1604, 515), (1702, 405, 1710, 515), (1466, 448, 1475, 480), (1590, 448, 1600, 556), (1466, 548, 1600, 558), (1340, 548, 1400, 558)]
for a, b, c, d in WL: r = min(6, (c - a) / 2.2, (d - b) / 2.2); extrude('wall', rrect(a, b, c, d, r, 3), [], 0, CUT, wood if a in (467, 460, 812, 968, 975, 1302) else plaster, cap, Sx, CP)
for a, b, c, d in ((8, 46, 112, 172), (8, 452, 122, 552), (8, 692, 118, 788), (8, 1108, 112, 1215), (1700, 44, 1808, 180), (1700, 392, 1808, 505), (1700, 706, 1812, 850), (1700, 1102, 1812, 1215), (445, 4, 535, 145), (788, 6, 832, 160), (988, 6, 1026, 160), (1284, 4, 1342, 112), (445, 1125, 528, 1285), (788, 1088, 832, 1285), (988, 1090, 1026, 1288), (1290, 1100, 1410, 1288)): extrude('column', rrect(a, b, c, d, 24, 6), [], 0, CUT, clad, cap, Sx, CP)
def glassline(a, b, step=62):
    (x0, y0), (x1, y1) = a, b; L = math.hypot(x1 - x0, y1 - y0); n = max(1, round(L / step))
    for i in range(n + 1): t = i / n; x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; bar(x - 4, y - 4, x + 4, y + 4, 0, CUT, bronze, C)
    hz = abs(x1 - x0) > abs(y1 - y0); bar(x0 - (0 if hz else 1), y0 - (1 if hz else 0), x1 + (0 if hz else 1), y1 + (1 if hz else 0), .03, CUT - .03, glass, C); bar(x0 - (0 if hz else 5), y0 - (5 if hz else 0), x1 + (0 if hz else 5), y1 + (5 if hz else 0), CUT - .05, CUT, bronze, C)
for a, b in (((112, 34), (445, 34)), ((535, 34), (788, 34)), ((1026, 34), (1284, 34)), ((1342, 34), (1700, 34)), ((66, 172), (66, 452)), ((66, 552), (66, 692)), ((66, 788), (66, 1108)), ((112, 1202), (445, 1202)), ((528, 1256), (788, 1256)), ((1406, 1250), (1700, 1250)), ((1748, 180), (1748, 392)), ((1748, 850), (1748, 1102)), ((1748, 505), (1748, 580)), ((1748, 660), (1748, 706)), ((840, 66), (985, 66)), ((840, 1140), (985, 1140))): glassline(a, b)
for x0, y0, x1, y1 in ((990, 398, 1128, 545), (1160, 398, 1300, 545), (990, 692, 1128, 813), (1160, 692, 1300, 813)): flat('shaft', [[CP(p) for p in box4(x0, y0, x1, y1)]], .05, dark, F); extrude('liftcar', box4(x0 + 14, y0 + 14, x1 - 14, y1 - 14), [], .06, 1.2, principled('d-car', '#6f6a63', .4, .6), principled('d-cartop', '#33302d', .5, .4), Sx, CP)
# the feature stair, a slow oval
for i in range(22):
    a0, a1 = math.radians(205 - i * 11.5), math.radians(205 - (i + 1) * 11.5); r = lambda a, k: (300 + (22 + 78 * k) * math.cos(a), 425 - (56 + 78 * k) * math.sin(a)); extrude('tread', [r(a0, 0), r(a0, 1), r(a1, 1), r(a1, 0)], [], .03, .15 + i * .11, wood, wood, Sx, CP)
tube('stairwall', [(*C(300 + 104 * math.cos(math.radians(q)), 425 - 138 * math.sin(math.radians(q))), 1.3) for q in range(210, -60, -15)], .05, plaster, Sx); garden([(440 + x / 1.4484, 210 + y / 1.4484) for x, y in ellipse(300, 425, 16, 46, 0, 16)], .04, LOW, .3, .5, 8)
# --- furniture inside, on the drawing
for x in (185, 313):
    for y in (92, 162, 232): pillow('mat', *C(x + 46, y + 16), .64 * 2, .30 * 2, .03, 0, .05, principled('d-mat%d' % (y % 3), ('#7d8a78', '#8e8377', '#6f7b84')[y % 3], .95), A, px=False)
for x in (548, 632, 718): extrude('reformer', rrect(x, 50, x + 42, 180, 6), [], .22, .42, teak, principled('d-ref', '#26262a', .7), A, CP); extrude('carriage', rrect(x + 4, 92, x + 38, 140, 5), [], .42, .50, cream, cream, A, CP)
for y in (808, 872, 936, 1000): extrude('tread-mill', rrect(100, y + 6, 203, y + 42, 6), [], .06, .22, black, principled('d-belt', '#2c2c30', .9), A, CP); extrude('console', rrect(92, y + 4, 108, y + 44, 4), [], .22, 1.35, black, steel, A, CP)
for x, y, w, h, z in ((250, 720, 50, 70, 1.5), (365, 720, 45, 70, 1.5), (265, 885, 72, 55, 1.4), (268, 948, 70, 55, 1.4), (145, 1125, 36, 55, 1.1), (210, 1085, 34, 90, 1.1), (275, 1060, 34, 115, 1.4), (325, 1115, 105, 60, 1.2), (505, 1015, 20, 70, .9), (548, 1025, 58, 60, .9), (632, 1012, 20, 72, .9), (672, 960, 95, 120, 2.2)):
    extrude('gym', rrect(x + w * .3, y, x + w * .7, y + h, 5), [], .04, z * .45, black, principled('d-pad', '#3a3a3f', .7), A, CP); [bar(x + w * k, y + 4, x + w * k + 3, y + h - 4, .04, z, steel, C, A) for k in (.08, .88)]; bar(x, y + h * .45, x + w, y + h * .45 + 3, z - .06, z, steel, C, A)
for y in (1000, 1040): pass
extrude('bench1', rrect(90, 565, 116, 692, 11), [], .04, .44, cream, cream, A, CP); extrude('admin-desk', box4(1052, 875, 1140, 905), [], .04, .75, wood, wood, A, CP); [extrude('desk', box4(x, y, x + 58, y + 48), [], .7, .75, wood, wood, A, CP) for x in (1142, 1255) for y in (880, 935, 1035)]; soft('meet', polar(*C(1062, 1022), .5, 24), .70, .74, .015, wood, A, px=False)
for x in (1010, 1112, 1212): extrude('vanity', box4(x, 318, x + 88, 346), [], .04, .85, wood, principled('d-counter', '#cfc8bc', .3), A, CP)
for x, y, w, h in ((1572, 165, 26, 60), (1572, 285, 26, 50), (1700, 165, 24, 170)): extrude('lockers', box4(x, y, x + w, y + h), [], .04, 1.9, smoked, smoked, A, CP)
for x, y in ((1125, 72), (1185, 72), (1468, 72), (1568, 72), (1508, 385), (1575, 532), (1678, 488)): soft('wc', ellipse(*C(x, y), .17, .25, 0, 18), .04, .42, .06, white, A, px=False)
for x, y in ((1010, 192), (1305, 215), (1450, 225), (1450, 268), (1500, 466), (1520, 108), (1618, 440), (1568, 425)): soft('basin', ellipse(*C(x, y), .19, .25, 0, 18), .7, .85, .04, white, A, px=False)
# juice bar: two round lounges, the counter with its stone wall, four tables
rug = noise_bump(principled('d-rug', '#a8a08f', 1), 90, .5, .004); sage = noise_bump(principled('d-sage', '#7d8b76', .95), 120, .35, .003); pat = uv_image('d-patag', TEX + 'marble_patagonia.jpg', .2, 1.8)
for q in ([(1412, 706), (1560, 706), (1598, 750), (1600, 810), (1560, 855), (1500, 880), (1440, 855), (1412, 800)], [(1412, 1092), (1690, 1092), (1692, 1190), (1640, 1240), (1440, 1240), (1412, 1180)]): soft('rugj', [CP(p) for p in q], .04, .055, .005, rug, A, px=False)
soft('js1', [CP(p) for p in ((1416, 760), (1430, 716), (1480, 708), (1570, 716), (1596, 760), (1578, 772), (1548, 742), (1480, 738), (1448, 752), (1440, 830), (1418, 826))], .05, .74, .1, cream, A, px=False); soft('js2', [CP(p) for p in ((1414, 1120), (1436, 1110), (1446, 1180), (1500, 1206), (1600, 1206), (1660, 1180), (1668, 1118), (1690, 1122), (1686, 1206), (1620, 1238), (1480, 1238), (1420, 1208))], .05, .74, .1, sage, A, px=False)
soft('jt1', ellipse(*C(1505, 805), .26, .18, 20, 28), .30, .38, .02, pat, A, px=False); soft('jt2', ellipse(*C(1520, 1160), .40, .19, 10, 28), .30, .38, .02, pat, A, px=False); soft('jt3', ellipse(*C(1600, 1158), .30, .17, -20, 28), .30, .36, .02, pat, A, px=False)
extrude('counter', rrect(1500, 895, 1556, 1048, 16), [], .04, 1.1, wood, pat, A, CP); extrude('backbar', box4(1407, 868, 1436, 1072), [], .04, CUT, pat, cap, A, CP); tube('led', [(*C(1440, 872), 1.5), (*C(1440, 1068), 1.5)], .012, led, A, smooth=False)
for x, y in ((1632, 900), (1632, 1020), (1668, 915), (1668, 1035)):
    pass
for x, y in ((1667, 912), (1667, 1035)):
    soft('jt', polar(*C(x, y), .32, 26), .70, .74, .015, pat, A, px=False); soft('jl', polar(*C(x, y), .06, 12), .04, .7, .01, bronze, A, px=False)
    for a in (45, 135, 225, 315): p = C(x, y); soft('jc', ellipse(p[0] + .68 * math.cos(math.radians(a)), p[1] + .68 * math.sin(math.radians(a)), .27, .25, a, 18), .05, .62, .1, mint if a % 90 else cream, A, px=False)
# --- furniture outside
def lounge_chair(x, y, a, z=.03):
    """woven rope armchair with white cushions, facing angle a (degrees, 0 = to the right on the plan)"""
    c = D(x, y); t = math.radians(a); w = lambda u, v, h: (c[0] + u * math.cos(t) - v * math.sin(t), c[1] + u * math.sin(t) + v * math.cos(t), z + h)
    tube('arm', [w(u, v, .60) for u, v in ((.36, .40), (.05, .43), (-.28, .36), (-.42, .14), (-.42, -.14), (-.28, -.36), (.05, -.43), (.36, -.40))], .035, teak, A); soft('shellc', [w(u, v, 0)[:2] for u, v in ((.36, .38), (0, .42), (-.30, .34), (-.43, .12), (-.43, -.12), (-.30, -.34), (0, -.42), (.36, -.38), (.36, -.30), (0, -.33), (-.24, -.27), (-.34, -.10), (-.34, .10), (-.24, .27), (0, .33), (.36, .30))], z + .1, z + .58, .02, weave, A, px=False); pillow('seat', *w(.04, 0, 0)[:2], .66, .60, .20, a, z + .36, cream, A, px=False); pillow('backc', *w(-.25, 0, 0)[:2], .24, .58, .26, a, z + .56, cream, A, px=False, tilt=0)
def sofa(x, y, a, l=1.9, z=.03):
    c = D(x, y); t = math.radians(a); w = lambda u, v: (c[0] + u * math.cos(t) - v * math.sin(t), c[1] + u * math.sin(t) + v * math.cos(t)); soft('sofb', [w(u, v) for u, v in ((.44, l / 2), (-.40, l / 2), (-.46, l / 2 - .1), (-.46, -l / 2 + .1), (-.40, -l / 2), (.44, -l / 2))], z + .1, z + .32, .03, weave, A, smooth=False, px=False); tube('sofr', [(*w(u, v), z + .62) for u, v in ((.40, l / 2), (-.38, l / 2), (-.45, l / 2 - .15), (-.45, -l / 2 + .15), (-.38, -l / 2), (.40, -l / 2))], .03, teak, A, smooth=False); n = max(2, round(l / .75))
    for i in range(n): v = (i + .5) / n * l * .94 - l * .47; pillow('sofs', *w(.06, v), .78, l * .94 / n * 1.02, .2, a, z + .40, cream, A, px=False); pillow('sofp', *w(-.28, v), .26, l * .94 / n * .95, .30, a, z + .60, cream, A, px=False)
def table(x, y, r, h=.42, m=gold, z=.03): c = D(x, y); soft('tab', polar(*c, r, 30), z + h - .04, z + h, .012, m, A, px=False); soft('tabl', polar(*c, r * .28, 14), z, z + h - .04, .01, bronze, A, px=False)
def daybed(x, y, r=1.05, z=.03):
    c = D(x, y); soft('dbase', polar(*c, r, 40), z + .06, z + .36, .06, weave, A, px=False); soft('dmat', polar(*c, r * .93, 40), z + .34, z + .54, .08, cream, A, px=False); tube('dback', [(c[0] + r * .96 * math.cos(math.radians(q)), c[1] + r * .96 * math.sin(math.radians(q)), z + .52 + .20 * math.sin(math.radians((q - 100) * 180 / 160))) for q in range(100, 261, 16)], .06, weave, A)
    for q, w in ((130, .5), (165, .55), (200, .55), (235, .5)): pillow('dp', c[0] + r * .66 * math.cos(math.radians(q)), c[1] + r * .66 * math.sin(math.radians(q)), .2, w, .3, q + 90 - 90, z + .66, cream, A, px=False)
def lounger(x, y, z=.14):
    c = D(x, y); box('lf', c[0] + .02, c[1], 2.02, .74, z + .20, z + .27, 0, teak, A, px=False, bevel=.02); pillow('lm', c[0] + .32, c[1], 1.36, .68, .16, 0, z + .34, cream, A, px=False)
    v = [(-.98, -.33, .62), (-.36, -.33, .34), (-.36, .33, .34), (-.98, .33, .62)]; o = mesh_obj('lb', [(a, b, q) for a, b, q in v] + [(a, b, q + .11) for a, b, q in v], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], cream, A); o.location = (*c, z); b = o.modifiers.new('b', 'BEVEL'); b.width = .04; b.segments = 3
    for sx, sy in ((-.9, -.36), (-.9, .36)): soft('wheel', polar(c[0] + sx, c[1] + sy, .07, 12), z, z + .14, .02, teak, A, px=False)
for x, y, a in ((1700, 350, 0), (1773, 357, 150), (1762, 425, 160), (1700, 465, 0), (1782, 483, 165), (1700, 815, 0), (1773, 820, 160), (1762, 888, 165), (1700, 925, 0), (1782, 933, 150), (1858, 460, 0), (1915, 460, 180), (1862, 812, 0), (1920, 812, 180), (1900, 292, 270), (1900, 350, 90), (1900, 918, 270), (1900, 978, 90)): lounge_chair(x, y, a)
for x, y, r in ((1746, 345, .42), (1748, 470, .42), (1746, 805, .42), (1748, 900, .42), (1887, 460, .36), (1891, 812, .36), (1901, 321, .36), (1901, 948, .36)): table(x, y, r)
sofa(1735, 296, 270, 2.1); sofa(1735, 518, 90, 2.1); sofa(1735, 754, 270, 2.1); sofa(1735, 980, 90, 2.1)
for y in (505, 595, 690, 782): daybed(1975, y)
for y in (412, 463, 513, 564, 706, 757, 807, 858): lounger(2106, y)
for y in (438, 539, 732, 833): c = D(2106, y); box('lt', *c, .42, .42, .14, .50, 0, teak, A, px=False, bevel=.02)
for x in (1994, 2036, 2080, 2122): lounge_chair(x, 48, 270, .11)
table(2015, 62, .36, .4, gold, .11); table(2101, 62, .36, .4, gold, .11); x, y = D(2083, 1088); soft('cabbed', [(x + u, y + v) for u, v in ((-.70, -1.02), (.70, -1.02), (.70, 1.02), (-.70, 1.02))], .12, .42, .05, smoked, A, smooth=False, px=False); [pillow('cabm', x + u, y + v, .66, .98, .2, 0, .5, mint, A, px=False) for u in (-.34, .34) for v in (-.5, .5)]; [pillow('cabp', x + .52, y + v, .3, .9, .3, 0, .68, mint, A, px=False) for v in (-.5, .5)]
for y0, y1 in ((230, 285), (333, 388), (877, 935), (980, 1038)): lounge_chair(2521, y0, 270, -1.19); lounge_chair(2521, y1, 90, -1.19); table(2521, (y0 + y1) / 2, .36, .42, white, -1.19)
for y in (478, 588, 702, 808): sofa(2518, y, 180, 1.5, -1.19); c = D(2486, y); pillow('otto', *c, .9, 1.3, .3, 0, -.95, cream, A, px=False)
for y in (430, 533, 645, 755): table(2532, y, .30, .42, white, -1.19)
for x, y, a in ((436, 700, 180), (436, 760, 180), (372, 900, 30), (425, 900, 180)): lounge_chair(x, y, a, .1)
table(436, 730, .28, .4, principled('d-orange', '#b5572f', .5), .1); extrude('playramp', [(368, 404), (386, 398), (392, 452), (374, 458)], [], .1, .55, smoked, smoked, A, DP)
for x, y in ((470, 560), (470, 640)): extrude('bench', rrect(x - 10, y - 30, x - 2, y + 30, 3), [], .1, .5, bronze, bronze, A, DP)
for x in (1160, 1230, 1300, 1370, 1440): pass
for i in range(3): tube('frame', [(*D(1225 + i * 90, 96), .03), (*D(1225 + i * 90, 96), 1.9)], .05, white, A, smooth=False)
tube('frame', [(*D(1225, 96), 1.9), (*D(1405, 96), 1.9)], .05, white, A, smooth=False)
# --- trees where the drawing and the 360s have them
for x, y, r, h in ((965, 44, 2.6, 3.9), (1085, 46, 2.7, 4.2), (1625, 48, 2.2, 3.6), (760, 40, 1.9, 3.3), (560, 44, 1.8, 3.2), (1350, 40, 1.8, 3.4), (1800, 46, 1.8, 3.2), (2210, 40, 1.6, 3.0), (1712, 232, 2.0, 3.4), (2097, 320, 2.5, 3.1), (1834, 1072, 2.0, 3.4), (1716, 1068, 1.8, 3.3), (318, 312, 2.2, 3.6), (560, 1226, 2.0, 3.4), (752, 1224, 2.2, 3.7), (930, 1226, 2.0, 3.5), (1090, 1224, 2.7, 4.2), (1280, 1226, 2.3, 3.8), (1470, 1224, 2.1, 3.6), (1640, 1226, 2.3, 3.8), (1836, 1176, 1.9, 3.3), (2226, 1200, 1.5, 2.9), (2480, 1190, 1.6, 2.6), (322, 915, 1.5, 2.8)): big_tree(*D(x, y), .3, r, h, rnd)
# --- lamps
GOLD, SOFT, POOL = (1, .66, .34), (1, .77, .66), (.72, 1, .86)
def down(u, v, p=1): x, y = C(u, v); spot(x, y, CUT - .05, 74 * p, 74, 'lamps', GOLD, 1, .06); spot(x, y, CUT - .04, 15 * p, 158, 'lamps', SOFT, 1, .3)
for u, v in [(u, v) for u in (140, 255, 370) for v in (90, 200)] + [(130, 330), (130, 430), (560, 90), (675, 90), (770, 90), (560, 230), (675, 230), (770, 230), (560, 310), (740, 310)] + [(u, 620) for u in range(120, 1750, 118)] + [(908, v) for v in (110, 220, 330, 440, 540, 700, 800, 940, 1070)] + [(u, v) for u in (145, 255, 365) for v in (770, 880, 990, 1110)] + [(u, v) for u in (510, 620, 735) for v in (960, 1060)] + [(u, v) for u in (1470, 1580, 1690) for v in (760, 870, 980, 1090, 1200)]: down(u, v)
for u, v in ((1060, 95), (1125, 95), (1185, 95), (1265, 95), (1080, 190), (1220, 190), (1060, 285), (1180, 285), (1290, 285), (1385, 95), (1465, 95), (1400, 195), (1400, 295), (1550, 95), (1630, 190), (1630, 290), (1645, 370), (1410, 395), (1490, 395), (1570, 390), (1650, 465), (1430, 500), (1530, 500), (1070, 930), (1190, 980), (1290, 980), (1070, 1040), (640, 1200), (540, 1200), (760, 1200), (1665, 545)): down(u, v, .8)
for u, v in ((660, 460), (1160, 1180), (650, 750), (550, 750), (750, 750), (440, 420), (250, 520)): spot(*C(u, v), CUT - .05, 16, 150, 'lamps', SOFT, 1, .3)
for x, y in [(x, 152) for x in range(520, 1660, 110)] + [(x, 1136) for x in range(500, 1800, 110)] + [(430, y) for y in range(230, 1060, 105)]: spot(*D(x, y), 2.9, 62, 86, 'lamps', GOLD, 1, .1)
for x, y in [(x, y) for x in (1730, 1835) for y in range(320, 980, 105)] + [(1945, y) for y in range(400, 920, 95)] + [(x, 106) for x in range(1720, 2260, 110)] + [(2020, 1090), (1950, 1090), (2060, 52), (1900, 1090), (2000, 1186), (2120, 1186), (2300, 1102)]: spot(*D(x, y), 3.0, 60, 92, 'lamps', GOLD, 1, .12)
for y in range(110, 1130, 92): spot(*D(2490, y), 1.6, 46, 92, 'lamps', GOLD, 1, .1)
for x0, y0, x1, y1 in ((1870, 477, 1922, 795), (1690, 533, 1790, 580), (1690, 690, 1790, 735), (1656, 186, 1795, 276)): point(*D((x0 + x1) / 2, (y0 + y1) / 2), 1.3, 24, 'lamps', GOLD, .15)
for x, y in ((965, 60), (1085, 60), (1625, 60), (1712, 232), (2097, 320), (1834, 1072), (318, 312), (1090, 1212), (752, 1212), (1470, 1212), (560, 60), (1350, 60), (1280, 1212), (1640, 1212), (930, 1212)): point(*D(x, y), 1.0, 26, 'lamps', GOLD, .12); spot(*D(x + 6, y + 6), .6, 60, 70, 'lamps', GOLD, .8, .05, aim=(*D(x, y), 4))
def under(x, y, dx, dy, p=1): c = D(x, y); spot(c[0], c[1], .50, 210 * p, 84, 'lamps', POOL, 1, .05, aim=(c[0] + dx * 2.3, c[1] + dy * 2.3, -.05))          # lights in the pool wall, fanning over the tiles
for y in range(190, 1040, 62): under(2421, y, -1, 0, 1.2)
for y in (400, 470, 540, 610, 680, 750, 820, 890): under(2032, y, 1, 0, .5)
for x in range(1990, 2100, 40): under(x, 143, 0, -1, .5); under(x, 1030, 0, 1, .5)
for x in range(2220, 2410, 60): under(x, 143, 0, -1); under(x, 1049, 0, 1)
for y0, y1 in ((388, 590), (682, 884)): tube('raftled', [(*D(*p), .0) for p in rrect(2053, y0 - 2, 2170, y1 + 2, 10)], .012, led, A, True, False)
for x, y in ((2440, 96), (2452, 108), (2440, 1096), (2452, 1108), (1100, 214), (1032, 214), (1100, 1078), (1032, 1078)): z = -1.2 if x > 2400 else .03; box('lant', *D(x, y), .22, .22, z, z + .5, 0, shine, A, px=False); point(*D(x, y), z + .62, 14, 'lamps', GOLD, .1)
sc['view'] = json.dumps(dict(height=62, ppm=1920 / 75.5, cx=8.0, cy=.45, width=1920, h=1080)); bpy.ops.wm.save_as_mainfile(filepath=W + 'deck-scene.blend'); print('saved; lights', len(coll('lamps').objects), 'objects', len(bpy.data.objects))
