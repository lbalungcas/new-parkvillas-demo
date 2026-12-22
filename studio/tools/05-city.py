"""The near city (05a-city-near.py) as one Blender file, with a test view from straight above.
   blender -b --factory-startup -P 05-city.py -- <work/city folder>"""
import bpy, sys, os, time, mathutils, math
OUT = sys.argv[sys.argv.index('--') + 1]; t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
for part in ['landmarks', 'buildings', 'roofs', 'ground', 'landuse', 'streets', 'streetscape', 'trees', 'ayala', 'lamps']:
    old = set(bpy.data.objects)
    try: bpy.ops.import_scene.gltf(filepath=f'{OUT}/near/{part}.glb')
    except Exception as e: print(part, 'failed', str(e)[:200]); continue
    c = bpy.data.collections.new(part); sc.collection.children.link(c); new = [o for o in bpy.data.objects if o not in old]
    for o in new:
        for k in list(o.users_collection): k.objects.unlink(o)
        c.objects.link(o)
    print(part, len(new), round(time.time() - t0, 1), 's', flush=True)
for m in bpy.data.materials:
    b = m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
    if b: print('mat', m.name, [round(x, 2) for x in b.inputs['Base Color'].default_value[:3]], 'linked' if b.inputs['Base Color'].is_linked else '')
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/city.blend')
print('faces', sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'objects', len(bpy.data.objects), round(time.time() - t0, 1))
