"""The evening of a floor, set over the lamps its scene was built with: wide soft cones that overlap instead of leaving dark spots between them,
a deeper gold, less of the even light that makes rooms look flat, accents over the furniture, a pool that glows, lit gardens. The tops of the cut
walls get a dark colour for the evening ('dusk' on the material; 10-passes.py and 41-film-frames.py put it on).
Works on the saved scene and can be run again: every lamp keeps what it was built with.
   blender -b --factory-startup -P 16-evening.py -- <villa|deck|ground>"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pvlib import *
F = sys.argv[sys.argv.index('--') + 1]; S = f'{WORK}{F}/{F}-scene.blend'; bpy.ops.wm.open_mainfile(filepath=S); L = coll('lamps')
GOLD, SOFT = (1, .60, .27), (1, .67, .42)
for o in [o for o in L.objects if o.get('evening')]: bpy.data.objects.remove(o)
def was(d):
    """what the lamp was built with: kind, power, cone, softness of its edge"""
    if 'was' not in d: d['was'] = [d.energy, math.degrees(d.spot_size) if d.type == 'SPOT' else 0, d.spot_blend if d.type == 'SPOT' else 0, *d.color]
    return list(d['was'])
def now(d, power, cone=None, blend=None, color=GOLD):
    d.energy = power; d.color = color
    if cone: d.spot_size = math.radians(cone)
    if blend is not None: d.spot_blend = blend
def accent(p, z, power=34, cone=50, color=GOLD, size=.05): o = spot(p[0], p[1], z, power, cone, 'lamps', color, 1, size); o['evening'] = 1; o.data['kind'] = 'accent'; return o
def shine(name, k):
    for m in bpy.data.materials:
        if 'glow' in m and m.name.startswith(name):
            if 'was' not in m: m['was'] = m['glow']
            m['glow'] = m['was'] * k
KIND = {}
for d in {o.data for o in L.objects if o.type == 'LIGHT'}:
    p, cone, blend, *c = was(d); at = lambda a, b=None: abs(cone - a) < 1.5 and (b is None or abs(blend - b) < .06); k = None
    if F == 'villa':
        if d.type == 'POINT': k = 'bedside'; now(d, p * 1.5)
        elif cone > 140: k = 'fill'; now(d, p * (.38 if p > 7.5 else .45), color=SOFT)
        elif at(70): k = 'wall'; now(d, p * 1.2, 60, .75)
        elif at(52): k = 'room'; now(d, p * .43, 70, 1)
        elif at(86): k = 'terrace'; now(d, p * 1.15, 92, 1)
        else: k = 'island'; now(d, p * .62, 74, 1)
    elif F == 'deck':
        if d.type == 'POINT': k = 'garden'; now(d, p * (3.9 if p > 20 else 2))
        elif at(84): k = 'pool'; now(d, p * 2.6, 92, 1, (.50, 1, .92))
        elif at(158): k = 'fill'; now(d, p * .57, color=(1, .62, .31))
        elif at(150): k = 'back room'; now(d, p * 2, color=SOFT)
        elif at(74): k = 'room'; now(d, p * .9, 86, 1, (1, .556, .20))
        elif at(70): k = 'tree'; now(d, p * 4.2, 80, 1)
        else: k = 'path'; now(d, p * 2.1, cone, 1)
    else:
        if d.type == 'POINT': k = 'small'; now(d, p * 1.5)
        elif at(158) or p == 26: k = 'fill'; now(d, p, color=SOFT)
        elif at(150) and p > 15: k = 'court fill'; now(d, p * .35, color=SOFT)
        elif at(62): k = 'court'; now(d, p * 1.3, 58, 1)
        elif at(66): k = 'wall'; now(d, p * 1.1, 70, .65)
        elif at(54): k = 'room'; now(d, p * .65, 70, 1)
        elif at(74): k = 'entrance'; now(d, p * .74, 82, 1)
        else: k = 'small'; now(d, p * 1.5, color=tuple(c))
    KIND[k] = KIND.get(k, 0) + 1; d['kind'] = k
if F == 'villa':          # over tables, sofas, beds and the bath, in pixels of the plan
    for x, y, p, z in ((1868, 312, 30, 2.4), (1950, 306, 34, 2.4), (2032, 300, 30, 2.4), (2017, 577, 32, 2.4), (1900, 540, 24, 2.4), (2030, 480, 24, 2.4), (1985, 748, 28, 2.4), (1983, 815, 28, 2.4), (1965, 886, 26, 2.4), (1932, 1178, 36, 2.4), (1852, 1150, 26, 2.4), (2025, 1185, 24, 2.4),
        (342, 253, 22, 2.4), (342, 95, 24, 2.4), (252, 380, 18, 2.4), (336, 1060, 20, 2.4), (283, 901, 20, 2.4), (342, 1270, 22, 2.4), (536, 1282, 34, 2.4), (453, 1060, 24, 2.4), (453, 1130, 24, 2.4), (940, 1131, 22, 2.4), (901, 1266, 22, 2.4), (1120, 1035, 24, 2.4), (1225, 1000, 20, 2.4), (518, 66, 30, 2.4), (316, 672, 26, 2.4)): accent(P(x, y), z, p * 1.3)
    for y in range(306, 1030, 90): accent(P(1758, y), 2.4, 92, 46, size=.03)          # the ceiling track along the core wall of the hall, as in the 360s
    for x, y0, y1 in ((2070, 486, 772), (2146, 172, 400), (2146, 958, 1196), (207, 172, 400), (226, 936, 1180), (250, 566, 780)):          # and the downlights along the windows
        n = round((y1 - y0) / 82)
        for i in range(n + 1): accent(P(x, y0 + (y1 - y0) * i / n), 2.4, 62, 44, size=.03)
    shine('bulb', 1.3); shine('led', 1.6); shine('shade', 1.2)
elif F == 'deck': shine('d-deep', 5.2); shine('d-shallow', 4.2); shine('d-step', 3.6); shine('d-led', 1.3); shine('d-shine', 1.1)
else: shine('g-led', 1.3); shine('g-shine', 1.1)
if F == 'ground':          # no light bulbs mirrored on the car roofs
    for o in L.objects:
        if o.type == 'LIGHT' and o.data.get('kind') in ('court', 'court fill'): o.visible_glossy = False
bpy.data.materials['w-cap']['dusk'] = srgb('#5b544b' if F == 'villa' else '#857c70')          # the two lower floors have large closed blocks: these must not turn into black holes
bpy.ops.wm.save_as_mainfile(filepath=S); print('EVENING', F, KIND, len(L.objects), 'lamps')
