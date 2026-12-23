"""Render the light of a floor in layers, each with plain white light: sky, west (the afterglow), lamps, and the sun at given hours.
Mixing them later (11-grade.py) gives any time of day.
   blender -b --factory-startup -P 10-passes.py -- <scene.blend> <out folder> <width> <samples> sky,west,lamps,sun@12.33,...
'sky-dusk' and 'west-dusk' are the same light on the evening's dark wall tops (16-evening.py); the lamps always shine on those.
The view comes from the scene's own 'view' note: height of the camera, pixels per metre at its width, centre.
PV_PART=x0,y0,x1,y1 (metres of the plan) renders only that part, as sharp as the whole would be."""
import bpy, sys, os, math, json, time, mathutils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pvlib import *
A = sys.argv[sys.argv.index('--') + 1:]; SC, OUT, WID, SPP, PS = A[0], A[1], int(A[2]), int(A[3]), A[4].split(',')
bpy.ops.wm.open_mainfile(filepath=SC); sc = gpu(SPP); os.makedirs(OUT, exist_ok=True); v = json.loads(sc['view'])
PHI = 0.426872049929378; EAST = mathutils.Vector((math.cos(PHI), math.sin(PHI), 0)); NORTH = mathutils.Vector((-math.sin(PHI), math.cos(PHI), 0))
def solar(hour, doy=51):     # 20 February over Makati (the showcase's own formula, src/solar.ts)
    g = 2 * math.pi / 365 * (doy - 1 + (hour - 12) / 24); eq = 229.18 * (.000075 + .001868 * math.cos(g) - .032077 * math.sin(g) - .014615 * math.cos(2 * g) - .040849 * math.sin(2 * g))
    de = .006918 - .399912 * math.cos(g) + .070257 * math.sin(g) - .006758 * math.cos(2 * g) + .000907 * math.sin(2 * g) - .002697 * math.cos(3 * g) + .00148 * math.sin(3 * g)
    ha = math.radians((hour * 60 + eq + 4 * 121.0262 - 480) / 4 - 180); la = math.radians(14.5585); cz = math.sin(la) * math.sin(de) + math.cos(la) * math.cos(de) * math.cos(ha)
    return math.pi / 2 - math.acos(max(-1, min(1, cz))), math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(de) * math.cos(la)) + math.pi
def toward(el, az): return (EAST * math.sin(az) + NORTH * math.cos(az)) * math.cos(el) + mathutils.Vector((0, 0, math.sin(el)))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
wm = v['width'] / v['ppm']; cam.location = (v['cx'], v['cy'], v['height']); cam.data.sensor_width = 36; cam.data.lens = 36 * v['height'] / wm; cam.data.clip_start = 1; cam.data.clip_end = 4000
sc.render.resolution_x = WID; sc.render.resolution_y = round(WID * v['h'] / v['width']); sc.render.film_transparent = True
if os.environ.get('PV_PART'):
    r = sc.render; r.use_border = r.use_crop_to_border = True; k = [float(q) for q in os.environ['PV_PART'].split(',')]; hm = wm * v['h'] / v['width']; r.border_min_x, r.border_max_x = [(q - v['cx']) / wm + .5 for q in (k[0], k[2])]; r.border_min_y, r.border_max_y = [(q - v['cy']) / hm + .5 for q in (k[1], k[3])]
sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'; sc.render.image_settings.exr_codec = 'DWAA'; sc.view_settings.view_transform = 'Raw'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (1, 1, 1, 1)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
lamps = coll('lamps'); glows = [m for m in bpy.data.materials if 'glow' in m]
def mode(sky, sn, lm):
    bg.inputs[1].default_value = sky; sun.hide_render = not sn; lamps.hide_render = not lm
    for m in glows: b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (*m['glow_color'], 1); b.inputs['Emission Strength'].default_value = m['glow'] if lm else 0
cap = bpy.data.materials.get('w-cap'); light = tuple(cap.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value) if cap else None
for p in PS:
    if cap and 'dusk' in cap: cap.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*cap['dusk'], 1) if p == 'lamps' or p.endswith('-dusk') else light
    if p.startswith('sky'): mode(1, False, False)
    elif p == 'lamps': mode(0, False, True)
    else:
        mode(0, True, False); el, az = solar(float(p[4:])) if p.startswith('sun@') else (math.radians(13), math.radians(258)); d = toward(max(el, math.radians(.4)), az)
        sun.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); sun.data.energy = math.pi; sun.data.angle = .0093 if p.startswith('sun@') else 1.1; sun.data.color = (1, 1, 1)
    t = time.time(); sc.render.filepath = f"{OUT}/{p.replace('@', '-')}.exr"; bpy.ops.render.render(write_still=True); print('PASS', p, round(time.time() - t, 1), 's', flush=True)
