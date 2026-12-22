"""The near city as the backdrop far below a villa: its real streets, blocks and parks, with full tree crowns, worn roofs,
traffic and street lamps.   blender -b --factory-startup -P 09-city-scene.py [-- floor height above the street in metres]"""
import bpy, sys, os, json, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pvlib import *
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; Z = float(A[0]) if A else 112; OUT = A[1] if len(A) > 1 else 'city-scene'; PP, CX, CY = [float(v) for v in A[2].split(',')] if len(A) > 2 else (35, 0, 0); TOP = float(A[3]) if len(A) > 3 else 0
bpy.ops.wm.open_mainfile(filepath=WORK + 'city/city.blend'); sc = bpy.context.scene; random.seed(2); M = bpy.data.materials
# --- trees: note where they stand, take the flat leaf cards away
spots = []
for o in list(bpy.data.objects):
    if o.type != 'MESH': continue
    mats = [s.material.name for s in o.material_slots if s.material]
    if any('foliage' in q or 'leaf' in q for q in mats):
        b = [o.matrix_world @ mathutils.Vector(v) for v in o.bound_box]; x0, x1 = min(p.x for p in b), max(p.x for p in b); y0, y1 = min(p.y for p in b), max(p.y for p in b); z1 = max(p.z for p in b)
        if x1 - x0 < 30 and z1 > 3: spots.append(((x0 + x1) / 2, (y0 + y1) / 2, z1, max(2.2, (x1 - x0) / 2)))
        bpy.data.objects.remove(o)
if TOP: cut_at([o for o in bpy.data.objects if o.type == 'MESH'], TOP)          # neighbours cut below the floor that is shown
# --- surfaces: worn and uneven, not one flat colour
def wear(m, dark, scale, rough=.85, tint=(1, 1, 1)):
    t = m.node_tree; b = t.nodes.get('Principled BSDF')
    if not b: return
    s = b.inputs['Base Color']; g = t.nodes.new('ShaderNodeNewGeometry'); f = None
    for k, d in ((scale, .55), (scale * 7, .3)):
        n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = k; n.inputs['Detail'].default_value = 5; t.links.new(g.outputs['Position'], n.inputs['Vector']); r = t.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .3; r.inputs['From Max'].default_value = .7; r.inputs['To Min'].default_value = 1 - d; r.inputs['To Max'].default_value = 1 + d * .5; t.links.new(n.outputs[0], r.inputs['Value'])
        if f: x = t.nodes.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; t.links.new(f, x.inputs[0]); t.links.new(r.outputs[0], x.inputs[1]); f = x.outputs[0]
        else: f = r.outputs[0]
    v = t.nodes.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; w = t.nodes.new('ShaderNodeVectorMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = [dark * c for c in tint]; t.links.new(f, v.inputs['Scale'])
    if s.is_linked: t.links.new(s.links[0].from_socket, w.inputs[0])
    else: w.inputs[0].default_value = s.default_value[:3]
    t.links.new(w.outputs[0], v.inputs[0]); t.links.new(v.outputs[0], s); b.inputs['Roughness'].default_value = rough
for m in list(M):
    if not m.node_tree: continue
    if m.name.startswith('city_roof'): wear(m, .42, .12)
    elif m.name.startswith('city_'): wear(m, .5, .2, .4)
    elif 'asphalt' in m.name: wear(m, .9, .25, .8)
    elif 'sidewalk' in m.name or 'paving' in m.name: wear(m, .55, .3)
    elif 'greenslope' in m.name or '6f9a58' in m.name or '0_12-0_55' in m.name or 'grass' in m.name: wear(m, .3, .25, .95, (1, .95, .8))
    elif m.name.startswith('Mesh') or m.name.startswith('pv-ground'): wear(m, .55, .2)
# --- crowns: a few lumpy domes in three greens
greens = [mottled(noise_bump(principled(f'crown{i}', c, .9), 2.2, 1, .5, 8), d, 1.6, .5) for i, (c, d) in enumerate((('#33502a', '#5d7a3a'), ('#3f5a2b', '#74863f'), ('#28452b', '#4c6b38')))]
def crown(k):
    bm = bmesh.new(); r = random.Random(k)
    for i in range(9):
        a, d = r.uniform(0, 6.28), r.uniform(0, .62) if i else 0; s = r.uniform(.34, .55); t = mathutils.Matrix.Translation((d * math.cos(a), d * math.sin(a), r.uniform(-.1, .28))) @ mathutils.Matrix.Diagonal((s, s, s * .8, 1)); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1, matrix=t)
    for v in bm.verts:
        n = mathutils.noise.noise_vector(v.co * 7 + mathutils.Vector((k, 0, 0))) * .10 + mathutils.noise.noise_vector(v.co * 19) * .05; v.co += n
    me = bpy.data.meshes.new(f'crown{k}'); bm.to_mesh(me); bm.free(); me.materials.append(greens[k % 3]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); return me
crowns = [crown(k) for k in range(6)]
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def hit(x, y):
    ok, p, n, i, o, mw = sc.ray_cast(dg, (x, y, 260), (0, 0, -1)); 
    if not ok: return None
    return p.z, (o.material_slots[o.data.polygons[i].material_index].material.name if o.type == 'MESH' and o.material_slots else '')
R = 135; pts = [(x, y, z, r) for x, y, z, r in spots]; near = lambda x, y, d: any((x - a) ** 2 + (y - b) ** 2 < d * d for a, b, *_ in pts)
for _ in range(9000):
    x, y = random.uniform(-R, R), random.uniform(-R, R); h = hit(x, y)
    if not h: continue
    z, n = h; g = 'greenslope' in n or '6f9a58' in n or '0_12-0_55' in n or 'grass' in n or 'landuse' in n
    if g and z < 8 and not near(x, y, 5.2): r = random.uniform(2.6, 5); pts.append((x, y, z + r * 1.6, r))
    elif 'sidewalk' in n and not near(x, y, 8.5) and random.random() < .35: r = random.uniform(2, 3.2); pts.append((x, y, z + r * 2, r))
for x, y, z, r in pts:
    o = bpy.data.objects.new('tree', random.choice(crowns)); o.location = (x, y, max(z - r * .7, 1)); o.scale = [r * random.uniform(.9, 1.15)] * 3; o.rotation_euler.z = random.uniform(0, 6.28); link(o, 'crowns')
# --- traffic on the two streets, heading along them
bodies = [principled(f'car{i}', c, .25, .3) for i, c in enumerate(('#e8e8e6', '#c9ccd0', '#1c1d20', '#8b1a1a', '#3b4654', '#f2f2f0'))]; glass = principled('car-glass', '#0c0f12', .08); head = glow(principled('head', (1, 1, 1)), (1, .93, .8), 60); tail = glow(principled('tail', '#7a1010'), (1, .05, .03), 25); cars = []
for _ in range(2600):
    x, y = random.uniform(-R, R), random.uniform(-R, R); h = hit(x, y)
    if h and 'asphalt' in h[1] and h[0] < 2 and all(abs(x - a) > 2.6 or abs(y - b) > 8 for a, b in cars) and len(cars) < 90:
        if any((hit(x + dx, y + dy) or (0, ''))[1].find('asphalt') < 0 for dx, dy in ((1.4, 0), (-1.4, 0), (0, 4), (0, -4))): continue
        cars.append((x, y)); s = 1 if x > (-60 if x < 0 else 62) else -1; m = random.choice(bodies); box('car', x, y, 1.85, 4.5, h[0] + .25, h[0] + .95, 0, m, 'cars', px=False, bevel=.18); box('cab', x, y - .2 * s, 1.6, 2.3, h[0] + .9, h[0] + 1.5, 0, glass, 'cars', px=False, bevel=.25); box('roof', x, y - .2 * s, 1.4, 1.6, h[0] + 1.48, h[0] + 1.54, 0, m, 'cars', px=False)
        for d in (-.62, .62): box('hl', x + d, y + 2.27 * s, .32, .08, h[0] + .6, h[0] + .78, 0, head, 'cars', px=False); box('tl', x + d, y - 2.27 * s, .32, .08, h[0] + .6, h[0] + .78, 0, tail, 'cars', px=False)
        spot(x, y + 2.4 * s, h[0] + .75, 260, 70, 'lamps', (1, .92, .8), aim=(x, y + 9 * s, 0))
# --- street lamps
n = 0; seen = []
for m in M:
    if 'lamp_lens' in m.name: glow(m, (1, .62, .3), 60)
for o in list(bpy.data.objects):
    if o.type == 'MESH' and any(s.material and 'lens' in s.material.name for s in o.material_slots):
        b = [o.matrix_world @ mathutils.Vector(v) for v in o.bound_box]; p = sum(b, mathutils.Vector()) / 8
        if p.to_2d().length < 160 and all((p - q).length > 8 for q in seen): seen.append(p); point(p.x, p.y, p.z - .6, 1500, 'lamps', (1, .56, .25), .25); n += 1
for x, y, z, r in random.sample(pts, min(70, len(pts))): point(x + r * .5, y, max(z - r * 1.6, .8), 60, 'lamps', (1, .7, .4), .2)
H = Z + 62; sc['view'] = json.dumps(dict(height=H, ppm=PP * 62 / H, cx=CX, cy=CY, width=1920, h=1080)); bpy.ops.wm.save_as_mainfile(filepath=WORK + 'city/' + OUT + '.blend'); print('trees', len(pts), 'cars', len(cars), 'street lamps', n)
