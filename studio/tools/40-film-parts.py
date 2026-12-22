"""The parts of the tower for the films: one typical storey made of the real villa (as a single mesh, so that forty of them cost
nothing), what lies between its cut and the floor above, and ceilings lit room by room in four ways.
   blender -b --factory-startup -P 40-film-parts.py      -> work/film/parts.blend"""
import bpy, sys, os, json, math, random, bmesh, mathutils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pvlib import *
W = WORK + 'villa/'; CUT = 2.45; TOP = 3.1; D = APP + 'src/data/'; TEX = APP + 'public/tex/'
bpy.ops.wm.open_mainfile(filepath=W + 'villa-scene.blend'); sc = bpy.context.scene; rnd = random.Random(6)
plan = json.load(open(D + 'plan.json')); rooms = json.load(open(D + 'rooms.json'))['rooms']; M = bpy.data.materials
def joined(objs, name):
    """one mesh of many objects, each with its modifiers and place applied"""
    dg = bpy.context.evaluated_depsgraph_get(); new = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
        if not me or not len(me.polygons): continue
        me.transform(o.matrix_world); q = bpy.data.objects.new('t', me); sc.collection.objects.link(q); new.append(q)
        for u in me.uv_layers: u.name = 'UVMap' if u == me.uv_layers[0] else u.name
    bpy.ops.object.select_all(action='DESELECT')
    for q in new: q.select_set(True)
    bpy.context.view_layer.objects.active = new[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = name
    # the same material only once
    names = [s.material.name if s.material else '' for s in o.material_slots]; first = {}; [first.setdefault(n, i) for i, n in enumerate(names)]; o.data.polygons.foreach_set('material_index', [first[names[p.material_index]] for p in o.data.polygons]); return o
edge_ = lambda o: any(s.material and s.material.name.startswith('arch-slabEdge') for s in o.material_slots)          # (the slab's bare edge lies exactly in the face of its cladding)
lampobj = set(coll('lamps').objects); base = joined([o for o in list(bpy.data.objects) if o.type in ('MESH', 'CURVE') and o not in lampobj and not o.hide_render and not edge_(o)], 'st-base')
keep = {base}
# --- from the cut to the ceiling: the model's own walls, glass and curtains
have = set(bpy.data.objects); mats = {m.name for m in M}
with bpy.data.libraries.load(W + 'villa-model.blend') as (a, b): b.objects = [n for n in a.objects if n.startswith(('a:walls', 'a:part|arch-bronze', 'a:part|arch-facade', 'a:part|arch-mullion', 'a:part|arch-sheer', 'a:part|paint', 'a:part|walnut'))]
up = [o for o in b.objects if o and o.type == 'MESH']
for o in up:
    sc.collection.objects.link(o)
    for s in o.material_slots:
        n = s.material.name.split('.')[0]; s.material = M['w-plaster'] if 'walls' in o.name or n.startswith('paint') else M[n] if n in mats else s.material
bpy.context.view_layer.update()
for o in up:
    o.data = o.data.copy(); o.data.transform(o.matrix_world); o.matrix_world.identity(); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, CUT), plane_no=(0, 0, 1), clear_inner=True); bm.to_mesh(o.data); bm.free()
cap = joined([o for o in up if len(o.data.polygons)], 'st-cap'); keep.add(cap)
# --- under the edge of the slab above, as the official exterior shows it: the white cladding of that floor is half a metre high, below it the slab
# draws back in a slant, as far as the glass (or, over the terraces, to the wooden soffit)
slab = [P(*q) for q in plan['slab']]; area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(slab, slab[1:] + slab[:1])); sg = 1 if area > 0 else -1; n = len(slab); nor = []
for i in range(n):
    a, b = slab[i - 1], slab[(i + 1) % n]; dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1; nor.append((sg * dy / d, -sg * dx / d))
inn = [P(*q) for q in plan['interior']]
def off(q, L): return min(math.hypot(q[0] - a[0] - (b[0] - a[0]) * t, q[1] - a[1] - (b[1] - a[1]) * t) for a, b in zip(L, L[1:] + L[:1]) for t in [max(0, min(1, ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 or 1)))])
deep = [min(1.05, off(q, inn) - .04) for q in slab]; deep = [min(deep[i - 1], deep[i], deep[(i + 1) % n]) for i in range(n)]
prof = [(.004, 3.60), (.03, 3.565), (.12, 3.51), (.42, 3.33), (.74, 3.17), (1, 3.10)]; V, F = [], []
for (x, y), (nx, ny), q in zip(slab, nor, deep): V += [(x - nx * o * q, y - ny * o * q, z) for o, z in prof]
k = len(prof)
for i in range(n):
    for j in range(k - 1): a, b = i * k + j, (i + 1) % n * k + j; F.append((a, b, b + 1, a + 1) if sg < 0 else (a + 1, b + 1, b, a))
fas = mesh_obj('st-fascia', V, F, M['gfrc'], 'film', smooth=True); keep.add(fas)
# --- the oak soffit over the terraces with its small lights, and the ceilings
rim = [(x - nx * q * .97, y - ny * q * .97) for (x, y), (nx, ny), q in zip(slab, nor, deep)]; oak = uv_image('f-soffit', TEX + 'wood_ash.jpg', .5, 1.8, TEX + 'wood_ash_n.jpg', .3, .8, .9); s = flat('st-soffit', [rim, inn], TOP + .005, oak, 'film'); keep.add(s)
eye = glow(principled('f-eye', '#fff3df', .4), (1, .70, .42), 38); eyes = []
for r in rooms:
    if r['zone'] != 'outdoor': continue
    q = [P(*p) for p in r['poly']]; xs, ys = [p[0] for p in q], [p[1] for p in q]
    for _ in range(500):
        p = (rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys)))
        if inside(p, q) and inside(p, rim) and off(p, rim) > .2 and all(math.dist(p, e) > 1.7 for e in eyes): eyes.append(p)
V, F = [], []
for x, y in eyes: a = len(V); V += [(x + .06 * math.cos(t * .785), y + .06 * math.sin(t * .785), TOP - .004) for t in range(8)]; F.append(tuple(range(a + 7, a - 1, -1)))
keep.add(mesh_obj('st-eyes', V, F, eye, 'film'))
white = principled('f-ceiling', '#ece7dd', .9); keep.add(flat('st-ceil', [inn], TOP + .002, white, 'film'))
lit = [glow(principled(f'f-room{i}', '#f3e6d0', .8), c, g) for i, (g, c) in enumerate(((.22, (1, .64, .34)), (1.2, (1, .60, .29)), (2.5, (1, .57, .26)), (3.8, (1, .55, .24))))]
for v in range(4):
    V, F, I = [], [], []; r2 = random.Random(20 + v)
    for r in rooms:
        if r['zone'] == 'outdoor': continue
        q = [P(*p) for p in r['poly']]; a = len(V); V += [(x, y, TOP - .002) for x, y in q]; ar = sum(p[0] * t[1] - t[0] * p[1] for p, t in zip(q, q[1:] + q[:1])); F.append(tuple(range(a, a + len(q)))[::1 if ar < 0 else -1]); u = r2.random(); big = r['zone'] == 'living'; I.append(0 if u < (.12 if big else .3) else 1 if u < .42 else 2 if u < .8 else 3)
    keep.add(mesh_obj(f'st-light{v}', V, F, lit, 'film', I))
for o in list(bpy.data.objects):
    if o not in keep: bpy.data.objects.remove(o)
for o in list(keep):
    if o.type == 'CURVE': dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); q = bpy.data.objects.new(o.name + '-m', me); me.name = o.name; coll('film').objects.link(q); bpy.data.objects.remove(o)
bpy.ops.outliner.orphans_purge(do_recursive=True); os.makedirs(WORK + 'film', exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=WORK + 'film/parts.blend')
for o in bpy.data.objects: b = [mathutils.Vector(c) for c in o.bound_box]; print('PART', o.name, o.data.name, len(o.data.polygons), len(o.material_slots), 'z', round(min(c.z for c in b), 2), round(max(c.z for c in b), 2))
