"""Villa model -> villa-model.blend, and a flat-coloured view straight from above (for checking it against the plan).
   blender -b --factory-startup -P 02-import-villa.py -- <work folder>"""
import bpy, sys, os, math, colorsys
W = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(W, 'villa.glb'))
sc = bpy.context.scene
obs = [o for o in bpy.data.objects if o.type == 'MESH']
print('meshes', len(obs))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(W, 'villa-model.blend'), compress=False)
# plan pixels: 2356 x 1356 at 58 px per metre, origin in the middle (x right, y up in Blender)
cam = bpy.data.objects.new('top', bpy.data.cameras.new('top')); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2356 / 58; cam.location = (0, 0, 40); sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 2356, 1356
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'OBJECT'; sc.display.render_aa = 'OFF'
sc.view_settings.view_transform = 'Raw' if 'Raw' in [i.name for i in type(sc.view_settings).bl_rna.properties['view_transform'].enum_items] else 'Standard'
sc.world = bpy.data.worlds.new('w')
items = {}
for o in obs:
    k = o.name.split('|')[0]
    if k.startswith('d:') or k.startswith('f:'):
        i = items.setdefault(k, len(items)); c = colorsys.hsv_to_rgb((i * 0.381966) % 1, 0.9, 1.0); o.color = (*c, 1)
    else:
        o.hide_render = not ('walls' in o.name or 'arch-mullion' in o.name or 'arch-bronzeFrame' in o.name); o.color = (0.5, 0.5, 0.5, 1)
sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.render.filepath = os.path.join(W, 'model-top.png'); bpy.ops.render.render(write_still=True)
print('done')
