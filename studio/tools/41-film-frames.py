"""The frames of an 'enter' film: the storeys above lift away and the camera rises from the tower picture to straight above the floor.
   blender -b --factory-startup -P 41-film-frames.py -- <villa|villa12..|deck|ground|lounge|rooms|spa> <dusk|day> <wide|tall> <floor|city|plate> <out folder> <frames> [samples] [percent] [first] [last] [step]
Beside each frame of the building comes a map: where in the building (metres) every pixel lies, for laying the tower picture on it and for
the motion blur. x is 1000 higher on the storeys that lift, whose place is told as if they had not moved.
One layer a run: 'floor' is the building with nothing behind it, 'city' what lies below (42-film-mix.py puts them together); 'plate' is the floor
alone, with one lit storey under it, being lowered into the picture (for 44-change-mix.py).
villa20: started from storey 20 of the tower; only what differs from the villa's own film (storey 38) is made."""
import bpy, sys, os, json, math, time, shutil, mathutils
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from pvlib import *; import filmpath as FP
A = sys.argv[sys.argv.index('--') + 1:]; WHAT, WHEN, ASP, KIND, OUT, N = A[0], A[1], A[2], A[3], A[4], int(A[5]); FL, LEVEL = FP.split(WHAT); SPP = int(A[6]) if len(A) > 6 else 40; PCT = int(A[7]) if len(A) > 7 else 100; F0, F1, ST = [int(v) for v in (A[8:11] + [0, N - 1, 1][len(A[8:11]):])]
HOUR = dict(dusk=18.75, day=15.75)[WHEN]; L = json.load(open(WORK + 'film/light.json'))[WHEN]; film = (FP.Plate if KIND == 'plate' else FP.Film)(WHAT, ASP == 'tall'); t0 = time.time()
if film.dz: F1 = min(F1, math.ceil(FP.JOIN * (N - 1)))
OVER = min(52 - LEVEL, 17 if ASP == 'tall' else 14)          # so many storeys above the open one; over the 50th come two more, then the roof
bpy.ops.wm.open_mainfile(filepath=WORK + (f'{FL}/{FL}-scene.blend' if KIND != 'city' else dict(villa='city/city-scene.blend', deck='city/city-deck.blend', ground='city/city-street.blend').get(FL, 'city/city-podium.blend'))); sc = gpu(SPP); os.makedirs(OUT, exist_ok=True)
ZC = 0 if KIND != 'city' else dict(villa=112, deck=22, ground=0).get(FL, 16.2)       # the height of the floor in the city's own metres
lift = bpy.data.objects.new('lift', None); sc.collection.objects.link(lift)
if KIND != 'city':
    with bpy.data.libraries.load(WORK + 'film/parts.blend') as (a, b): b.meshes = [m for m in a.meshes if m.startswith('st-')]
    P_ = {m.name.split('.')[0]: m for m in b.meshes}; have = {}
    for m in P_.values():          # the materials of the scene itself where both have them
        for i, q in enumerate(m.materials):
            if q and q.name.split('.')[0] in bpy.data.materials and q.name != q.name.split('.')[0] and FL == 'villa': m.materials[i] = bpy.data.materials[q.name.split('.')[0]]
    import filmtower as FT, numpy as np; DAY = WHEN == 'day'; pane, sheer = FT.tinted('f-glass', (.58, .66, .74) if DAY else (.60, .58, .54), .09), FT.curtains(DAY); shade = principled('f-wall', '#55585a', .9)
    # the outside as the official picture shows it: white slab edges over a grey slant, blue-grey glass, a bluish balustrade, dark bronze on the walls between the windows
    edge, slant = noise_bump(principled('f-edge', '#eff1f2', .55), 20, .08, .003), principled('f-slant', '#75797b', .7); rail = FT.tinted('f-rail', (.78, .87, .95), .16, 1.0); bronze = principled('f-clad', '#4d3f27', .45, .3); inn = np.array([P(*q) for q in FT.plan['interior']])
    def clad(me, front=99):
        """walls that look outdoors get the bronze"""
        n = len(me.polygons); mi, nr, c = np.empty(n, np.int32), np.empty(n * 3, np.float32), np.empty(n * 3, np.float32); me.polygons.foreach_get('material_index', mi); me.polygons.foreach_get('normal', nr); me.polygons.foreach_get('center', c); nr, c = nr.reshape(-1, 3), c.reshape(-1, 3)
        w = [i for i, q in enumerate(me.materials) if q and q.name.startswith(('w-plaster', 'paint', 'f-wall', 'w-stone'))]; k = np.flatnonzero(np.isin(mi, w) & (abs(nr[:, 2]) < .3) & (c[:, 1] < front)); q = c[k, :2] + nr[k, :2] * .12; o = np.zeros(len(k), bool)
        for a, b in zip(inn, np.roll(inn, -1, 0)):
            if a[1] != b[1]: o ^= ((a[1] > q[:, 1]) != (b[1] > q[:, 1])) & (q[:, 0] < (b[0] - a[0]) * (q[:, 1] - a[1]) / (b[1] - a[1]) + a[0])
        me.materials.append(bronze); mi[k[~o]] = len(me.materials) - 1; me.polygons.foreach_set('material_index', mi); me.update(); return int((~o).sum())
    for m in P_.values():          # seen from outside: darker glass, and curtains in some rooms only
        if m.name.startswith(('st-base', 'st-cap')): print('clad', m.name, clad(m))
        for i, q in enumerate(m.materials):
            if q and q.name.startswith('gfrc'): m.materials[i] = slant if m.name.startswith('st-fascia') else edge
            elif q and q.name.startswith('arch-railGlass'): m.materials[i] = rail
            elif q and q.name.startswith('arch-facadeGlass'): m.materials[i] = pane
            elif q and q.name.startswith('arch-sheer'): m.materials[i] = sheer
            elif DAY and q and q.name.startswith(('w-plaster', 'paint')): m.materials[i] = shade          # sunlit walls behind the glass would shine through as white posts
    def put(part, z, up, sz=1.0, dz=0):
        o = bpy.data.objects.new(part, P_[part]); o.location = (0, 0, z + dz); o.scale.z = sz; link(o, 'film')
        if up: o.parent = lift
        return o
    def storey(z, up, v, sz=1.0): [put(p, z, up, sz) for p in ('st-base', 'st-cap', 'st-ceil', 'st-soffit', 'st-eyes', f'st-light{v}')]; put('st-fascia', z, up)
    if KIND == 'plate':
        if FL == 'villa': storey(-4, False, 3); put('st-fascia', -8, False)
        elif FL in FP.HEIGHT: FT.opened(FP.HEIGHT[FL], None, plate=True)
        else: FT.front(0, None, rows=1)
    elif FL == 'villa':
        for p in ('st-cap', 'st-ceil', 'st-soffit', 'st-fascia'): put(p, 0, True)
        for i in range(1, OVER + 1): storey(4 * i, True, (i * 7 + 1) % 4)
        for i in range(1, 33): storey(-4 * i, False, (i * 5 + 2) % 4)
        if LEVEL + OVER == 52: put('st-ceil', 4 * OVER, True, 1, .5)          # the roof
    else: FT.build(FL, put, storey, lift)
elif FL == 'villa':          # far below a villa: the podium with the pool deck, as the deck's own picture of this hour shows it
    import filmtower as FT; FT.podium(22, [(-22, -14.5), (-14.5, -9.6), (-9.6, -5.1), (-5.1, -1.1)], None); g = bpy.data.materials.new('deck-below'); g.use_nodes = True; t = g.node_tree; t.nodes.clear(); o, e, m, x, i = (t.nodes.new('ShaderNode' + q) for q in ('OutputMaterial', 'Emission', 'MixShader', 'BsdfTransparent', 'TexImage')); i.image = bpy.data.images.load(WORK + f'film/deck-{WHEN}.exr'); i.image.colorspace_settings.name = 'Non-Color'; i.extension = 'CLIP'
    t.links.new(i.outputs[0], e.inputs[0]); t.links.new(i.outputs[1], m.inputs[0]); t.links.new(x.outputs[0], m.inputs[1]); t.links.new(e.outputs[0], m.inputs[2]); t.links.new(m.outputs[0], o.inputs[0]); w_, h_ = 77.5 / 2, 77.5 * 9 / 32; mesh_obj('deck-below', [(6.2 - w_, .5 - h_, 22), (6.2 + w_, .5 - h_, 22), (6.2 + w_, .5 + h_, 22), (6.2 - w_, .5 + h_, 22)], [(0, 1, 2, 3)], g, 'film', uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    if WHEN == 'day':          # it throws no shadow on the streets: those under the plan picture, which follows, have none either
        for q in coll('film').objects: q.visible_shadow = False
if FL == 'villa' and KIND != 'city':          # the open floor's own outside likewise (the top of its cladding stays as in the plan picture)
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and any(q.material and q.material.name.startswith('arch-slabEdge') for q in o.material_slots): o.hide_render = True
        elif o.type == 'MESH' and o.name.startswith('walls'): print('clad', o.name, clad(o.data, -7))          # (only the street front: the rest is seen from above in the plan picture)
        elif o.type == 'MESH' and o.name.startswith('cladding'): o.data.materials.append(edge); [setattr(p, 'material_index', len(o.data.materials) - 1) for p in o.data.polygons if abs(p.normal.z) < .3]
# the podium under the deck fades before the end: the deck's plan picture shows the deck alone, and of the podium only the bronze frame round its front, which comes as the rest goes;
# likewise the front under one of the podium's own floors
GOES, COMES = [], []
if FL == 'deck' and KIND != 'city':
    q = next(o for o in bpy.data.objects if o.get('trellis')).material_slots[0].material.copy(); q.name = 'd-trellis'
    for o in bpy.data.objects:
        if o.get('trellis'): o.data.materials.clear(); o.data.materials.append(q)
    t = q.node_tree; o = next(v for v in t.nodes if v.type == 'OUTPUT_MATERIAL'); src = o.inputs[0].links[0].from_socket; mx = t.nodes.new('ShaderNodeMixShader'); t.links.new(t.nodes.new('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[1]); t.links.new(src, mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); COMES.append(mx.inputs[0])
for m in {q.material for o in bpy.data.objects if FL not in ('villa', 'ground') and o.get('podium') for q in o.material_slots if q.material}: t = m.node_tree; o = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL'); src = o.inputs[0].links[0].from_socket; mx = t.nodes.new('ShaderNodeMixShader'); t.links.new(t.nodes.new('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[1]); t.links.new(src, mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); GOES.append(mx.inputs[0])
# the curtains of the open floor: nearly drawn aside while it is seen from the front, as in the plan picture at the end
CLOTH = []
for m in bpy.data.materials:
    if m.name.startswith('arch-sheer') and m.node_tree and FL == 'villa':
        t = m.node_tree; o = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL'); src = o.inputs[0].links[0].from_socket; mx = t.nodes.new('ShaderNodeMixShader'); tr = t.nodes.new('ShaderNodeBsdfTransparent'); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(src, mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); CLOTH.append(mx.inputs[0])
# --- the light of the hour, as the plan pictures are mixed
PHI = 0.426872049929378; EAST = mathutils.Vector((math.cos(PHI), math.sin(PHI), 0)); NORTH = mathutils.Vector((-math.sin(PHI), math.cos(PHI), 0))
def toward(el, az): el, az = math.radians(el), math.radians(az); return (EAST * math.sin(az) + NORTH * math.cos(az)) * math.cos(el) + mathutils.Vector((0, 0, math.sin(el)))
def sunlamp(n, d, col, ang):
    m = max(max(col), 1e-6); s = bpy.data.objects.new(n, bpy.data.lights.new(n, 'SUN')); sc.collection.objects.link(s); s.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); s.data.energy = math.pi * m; s.data.color = [c / m for c in col]; s.data.angle = ang; s.hide_render = m < 1e-3; return s
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (*(L['town'] if KIND == 'city' else L)['sky'], 1); bg.inputs[1].default_value = 1
if L['e'] > -.6: sunlamp('sun', toward(L['e'], L['az']), L['sun'], .0093)
sunlamp('west', toward(13, 258), L['west'], 1.1)
TOWN = L['town']['lamps']          # lit windows of other storeys and the streets keep their own strength
for d in {o.data for o in coll('lamps').objects if o.type == 'LIGHT'}: d.energy *= TOWN if KIND == 'city' else L['lamps']
if 'w-cap' in bpy.data.materials and 'dusk' in bpy.data.materials['w-cap'] and L['dusk']: bpy.data.materials['w-cap'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*bpy.data.materials['w-cap']['dusk'], 1)
for m in bpy.data.materials:
    if 'glow' in m and m.node_tree: b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (*m['glow_color'], 1); b.inputs['Emission Strength'].default_value = m['glow'] * (TOWN if KIND == 'city' or m.name.startswith('f-') else L['lamps'])
# the last of the sunset on the front, as in the tower picture; gone by the time the floor is seen from above
gold = sunlamp('gold', mathutils.Vector((-.80, -.34, .30)).normalized(), (1.0, .52, .22) if WHEN == 'dusk' else (0, 0, 0), .35); GOLD = gold.data.energy * .42
# --- camera
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; K = cam.data; K.sensor_width = 36; K.sensor_fit = 'HORIZONTAL'; K.clip_start = 1; K.clip_end = 6000
r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = film.W, film.H, PCT; r.film_transparent = True; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGBA'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'DWAA'; sc.view_settings.view_transform = 'Raw'
def pose(t):
    c = film.at(t); R, U, Fw = c['R'], c['U'], c['F']; cam.matrix_world = mathutils.Matrix(((R[0], U[0], -Fw[0], c['C'][0]), (R[1], U[1], -Fw[1], c['C'][1]), (R[2], U[2], -Fw[2], c['C'][2] + ZC), (0, 0, 0, 1)))
    K.lens = 36 * c['f'] / film.W; K.shift_x, K.shift_y = c['sx'], c['sy']; q = 1 / c['a']; r.pixel_aspect_x, r.pixel_aspect_y = (1, q) if q >= 1 else (1 / q, 1)
    lift.location.z = film.lift(t)
    k = 1 if KIND == 'plate' else t
    for q in CLOTH: q.default_value = .16 + .84 * FP.smooth((k - .55) / .4)
    for q in GOES: q.default_value = 1 - FP.smooth((t - .42) / .36)
    for q in COMES: q.default_value = FP.smooth((t - .42) / .36)
    gold.data.energy = GOLD * (1 - FP.smooth(k / .55)); gold.hide_render = k > .55 or GOLD < 1e-3; return c
up = [o for o in bpy.data.objects if o.parent == lift]; box = [mathutils.Vector((x, y)) for x in ((-30, 42) if FL in FP.HEIGHT else (-21, 21)) for y in ((-17, 18) if FL in FP.HEIGHT else (-12, 12))]
def gone(t, c): z = 2.45 + film.lift(t); ys = [film.project(c, (p.x, p.y, z)) for p in box]; return c['C'][2] > z and not any(ys) or all(y is None or y[1] < -30 for y in ys)
for i in range(F0, F1 + 1, ST):
    t = i / (N - 1); c = pose(t); g = gone(t, c)
    for o in up: o.hide_render = g
    r.filepath = f'{OUT}/{KIND}-{i:03d}.exr'; t1 = time.time(); sc.cycles.samples = SPP if t > (.55 if KIND == 'plate' else .7) else round(SPP * (.62 if t > .12 or not film.dz else .3))
    r.resolution_percentage = 72 if PCT == 100 and t < (.45 if KIND == 'plate' else .62) else PCT          # while it moves fast it is blurred anyway
    if os.environ.get('PV_RESUME') and os.path.exists(r.filepath): continue
    bpy.ops.render.render(write_still=True); print('FRAME', i, 'of', N, round(time.time() - t1, 1), 's', 'block gone' if g else '', flush=True)
if KIND != 'city':
    m = bpy.data.materials.new('map'); m.use_nodes = True; T = m.node_tree; T.nodes.clear(); n = T.nodes.new; k = T.links.new; geo, info, high, rise, cmb, sub, em, out = (n('ShaderNode' + q) for q in ('NewGeometry', 'ObjectInfo', 'Math', 'Math', 'CombineXYZ', 'VectorMath', 'Emission', 'OutputMaterial'))
    for q in (high, rise): q.operation = 'MULTIPLY_ADD'; k(info.outputs['Object Index'], q.inputs[0])
    high.inputs[1].default_value = 1000; high.inputs[2].default_value = 500; rise.inputs[2].default_value = 500; k(high.outputs[0], cmb.inputs[0]); cmb.inputs[1].default_value = 500; k(rise.outputs[0], cmb.inputs[2]); sub.operation = 'ADD'; k(geo.outputs['Position'], sub.inputs[0]); k(cmb.outputs[0], sub.inputs[1]); k(sub.outputs[0], em.inputs[0]); k(em.outputs[0], out.inputs[0])
    for o in up: o.pass_index = 1
    bpy.context.view_layer.material_override = m; q = sc.cycles; q.samples = 1; q.use_denoising = q.use_adaptive_sampling = False; q.pixel_filter_type = 'BOX'; q.filter_width = .01; q.sample_clamp_indirect = q.sample_clamp_direct = 0; q.max_bounces = 0; r.image_settings.color_depth = '32'; r.image_settings.exr_codec = 'ZIP'; t1 = time.time()
    for o in bpy.data.objects:
        if o.type == 'LIGHT': o.hide_render = True
    r.resolution_percentage = PCT
    for i in range(F0, F1 + 1, ST):
        t = i / (N - 1); c = pose(t); gold.hide_render = True; g = gone(t, c); rise.inputs[1].default_value = -film.lift(t)
        for o in up: o.hide_render = g
        r.filepath = f'{OUT}/map-{i:03d}.exr'; twin = r.filepath.replace(f'-{WHEN}-', '-dusk-' if WHEN == 'day' else '-day-')
        if os.environ.get('PV_RESUME') and os.path.exists(r.filepath): continue
        if twin != r.filepath and os.path.exists(twin): shutil.copyfile(twin, r.filepath); continue          # the same by day and in the evening
        bpy.ops.render.render(write_still=True)
    print('MAPS', round(time.time() - t1), 's')
print('FILM', WHAT, WHEN, ASP, KIND, round(time.time() - t0), 's')
