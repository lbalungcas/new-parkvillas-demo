"""Shared by the Blender scripts: the plan's coordinates, materials, soft furniture shapes, lamps and the render setup.
Plan pixels are 58 to the metre with the origin at the middle of the villa plan (1178, 678); Blender x to the right, y up the page."""
import bpy, bmesh, math, os, json, time, mathutils, random
from pvpaths import WORK, MAP as APP
PPM = 58.0
P = lambda x, y: ((x - 1178) / PPM, (678 - y) / PPM)
def coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c
def link(o, c): coll(c).objects.link(o); return o
def srgb(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return [((c + .055) / 1.055) ** 2.4 if c > .04045 else c / 12.92 for c in v]
def principled(name, col=(.8, .8, .8), rough=.6, metal=0, **kw):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    if isinstance(col, str): col = srgb(col)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    return m
def noise_bump(m, scale=60, strength=.25, dist=.01, detail=4):
    t = m.node_tree; b = t.nodes['Principled BSDF']; n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    g = t.nodes.new('ShaderNodeNewGeometry'); t.links.new(g.outputs['Position'], n.inputs['Vector'])
    u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = strength; u.inputs['Distance'].default_value = dist; t.links.new(n.outputs['Fac' if 'Fac' in n.outputs else 0], u.inputs['Height']); t.links.new(u.outputs['Normal'], b.inputs['Normal']); return m
def mottled(m, col2, scale=3, fac=.5):
    """vary the base colour softly between its own and col2"""
    t = m.node_tree; b = t.nodes['Principled BSDF']; c = tuple(b.inputs['Base Color'].default_value)
    if isinstance(col2, str): col2 = srgb(col2)
    g = t.nodes.new('ShaderNodeNewGeometry'); n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 6; t.links.new(g.outputs['Position'], n.inputs['Vector'])
    r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .5 - fac / 2; r.color_ramp.elements[1].position = .5 + fac / 2; r.color_ramp.elements[0].color = c; r.color_ramp.elements[1].color = (*col2, 1)
    t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], b.inputs['Base Color']); return m
def plan_image(name, path, rough=.5, size=(2356, 1356), ppm=PPM, origin=(1178, 678), bump=0, gain=1.0, spec=.4, sat=1.0):
    """a material that lays a picture of the plan on whatever wears it, straight down"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    g = t.nodes.new('ShaderNodeNewGeometry'); mp = t.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (ppm / size[0], ppm / size[1], 0); mp.inputs['Location'].default_value = (origin[0] / size[0], 1 - origin[1] / size[1], 0)
    i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(path, check_existing=True); i.extension = 'EXTEND'; i.interpolation = 'Cubic'
    t.links.new(g.outputs['Position'], mp.inputs['Vector']); t.links.new(mp.outputs['Vector'], i.inputs['Vector']); out = i.outputs['Color']
    if gain != 1 or sat != 1:
        h = t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value = gain; h.inputs['Saturation'].default_value = sat; t.links.new(out, h.inputs['Color']); out = h.outputs['Color']
    t.links.new(out, b.inputs['Base Color'])
    if bump:
        u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .004; t.links.new(i.outputs['Color'], u.inputs['Height']); t.links.new(u.outputs['Normal'], b.inputs['Normal'])
    return m
def uv_image(name, path, rough=.5, scale=1.0, nrm=None, spec=.4, gain=1.0, sat=1.0, tint=None):
    """a tiling picture on the UVs (which are in metres), one tile = scale metres"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    c = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / scale, 1 / scale, 1); t.links.new(c.outputs['UV'], mp.inputs['Vector'])
    i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(path, check_existing=True); t.links.new(mp.outputs['Vector'], i.inputs['Vector']); out = i.outputs['Color']
    if gain != 1 or sat != 1:
        h = t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value = gain; h.inputs['Saturation'].default_value = sat; t.links.new(out, h.inputs['Color']); out = h.outputs['Color']
    if tint:
        x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; t.links.new(out, x.inputs[6]); x.inputs[7].default_value = (*tint, 1); out = x.outputs[2]
    t.links.new(out, b.inputs['Base Color'])
    if nrm:
        n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(nrm, check_existing=True); n.image.colorspace_settings.name = 'Non-Color'; t.links.new(mp.outputs['Vector'], n.inputs['Vector'])
        q = t.nodes.new('ShaderNodeNormalMap'); q.inputs['Strength'].default_value = .7; t.links.new(n.outputs['Color'], q.inputs['Color']); t.links.new(q.outputs['Normal'], b.inputs['Normal'])
    return m
def mesh_obj(name, verts, faces, mats, col, mat_index=None, uvs=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); [me.materials.append(m) for m in (mats if isinstance(mats, (list, tuple)) else [mats])]
    if mat_index: me.polygons.foreach_set('material_index', mat_index)
    if uvs:
        l = me.uv_layers.new(name='UVMap')
        for i, uv in enumerate(uvs): l.data[i].uv = uv
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update(); return link(bpy.data.objects.new(name, me), col)
def flat(name, rings, z, mat, col, thick=0):
    """a flat polygon with holes at height z (rings in metres, outer first)"""
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = thick / 2
    for r in rings:
        s = c.splines.new('POLY'); s.points.add(len(r) - 1); s.use_cyclic_u = True
        for p, q in zip(s.points, r): p.co = (q[0], q[1], 0, 1)
    c.materials.append(mat); o = bpy.data.objects.new(name, c); o.location.z = z - thick / 2; return link(o, col)
def soft(name, pts, z0, z1, r, mat, col, smooth=True, px=True, segs=5):
    """an upholstered piece: the outline pulled up from z0 to z1 with round edges of radius r"""
    q = [P(*p) for p in pts] if px else pts; c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; h = z1 - z0; r = min(r, h / 2 - .002)
    c.extrude = h / 2 - r; c.bevel_depth = r; c.bevel_resolution = segs; c.offset = -r; c.resolution_u = 10
    if smooth:
        s = c.splines.new('BEZIER'); s.bezier_points.add(len(q) - 1); s.use_cyclic_u = True
        for b, p in zip(s.bezier_points, q): b.co = (*p, 0); b.handle_left_type = b.handle_right_type = 'AUTO'
    else:
        s = c.splines.new('POLY'); s.points.add(len(q) - 1); s.use_cyclic_u = True
        for b, p in zip(s.points, q): b.co = (*p, 0, 1)
    c.materials.append(mat); o = bpy.data.objects.new(name, c); o.location.z = (z0 + z1) / 2; return link(o, col)
def pillow(name, cx, cy, w, d, h, ang, z, mat, col, px=True, tilt=0, n=14):
    """a loose cushion"""
    if px: (cx, cy), w, d = P(cx, cy), w / PPM, d / PPM
    v, f = [], []
    for s in (1, -1):
        for i in range(n + 1):
            for j in range(n + 1):
                a, b = 2 * i / n - 1, 2 * j / n - 1; k = ((1 - a ** 4) * (1 - b ** 4)); t = max(k, 0) ** .5
                v.append((a * w / 2 * (1 - .07 * (1 - b * b)), b * d / 2 * (1 - .07 * (1 - a * a)), s * t * h / 2))
    m = (n + 1) ** 2
    for s in (0, 1):
        for i in range(n):
            for j in range(n):
                q = [s * m + i * (n + 1) + j, s * m + (i + 1) * (n + 1) + j, s * m + (i + 1) * (n + 1) + j + 1, s * m + i * (n + 1) + j + 1]; f.append(q if s == 0 else q[::-1])
    o = mesh_obj(name, v, f, mat, col, smooth=True); o.rotation_euler = (math.radians(tilt), 0, math.radians(ang)); o.location = (cx, cy, z); return o
def box(name, cx, cy, w, d, z0, z1, ang, mat, col, px=True, bevel=0):
    if px: (cx, cy), w, d = P(cx, cy), w / PPM, d / PPM
    v = [(sx * w / 2, sy * d / 2, sz) for sz in (z0, z1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    uv = []
    for q in f:
        for i in q: uv.append((v[i][0] + v[i][2] * .5, v[i][1] + v[i][2]))
    o = mesh_obj(name, v, f, mat, col, uvs=uv); o.location = (cx, cy, 0); o.rotation_euler.z = math.radians(ang)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3
    return o
def tube(name, pts, r, mat, col, cyclic=False, smooth=True):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 3; c.resolution_u = 8; s = c.splines.new('BEZIER' if smooth else 'POLY')
    k = s.bezier_points if smooth else s.points; k.add(len(pts) - 1); s.use_cyclic_u = cyclic
    for b, p in zip(k, pts):
        if smooth: b.co = p; b.handle_left_type = b.handle_right_type = 'AUTO'
        else: b.co = (*p, 1)
    c.materials.append(mat); return link(bpy.data.objects.new(name, c), col)
def ellipse(cx, cy, a, b, ang, n=48):
    t = math.radians(ang); return [(cx + a * math.cos(u) * math.cos(t) - b * math.sin(u) * math.sin(t), cy + a * math.cos(u) * math.sin(t) + b * math.sin(u) * math.cos(t)) for u in (2 * math.pi * i / n for i in range(n))]
def inside(p, poly):
    x, y = p; r = False; n = len(poly); j = n - 1
    for i in range(n):
        xi, yi = poly[i][:2]; xj, yj = poly[j][:2]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: r = not r
        j = i
    return r
_spot = {}
def spot(x, y, z, power, angle, col='lamps', color=(1, .72, .45), blend=.55, size=.03, aim=None):
    k = (round(power, 2), round(angle), tuple(color), blend, size); d = _spot.get(k)
    if not d: d = bpy.data.lights.new('spot', 'SPOT'); d.energy = power; d.spot_size = math.radians(angle); d.spot_blend = blend; d.color = color; d.shadow_soft_size = size; _spot[k] = d
    o = bpy.data.objects.new('spot', d); o.location = (x, y, z)
    if aim: o.rotation_euler = (mathutils.Vector(aim) - mathutils.Vector((x, y, z))).to_track_quat('-Z', 'Y').to_euler()
    return link(o, col)
def point(x, y, z, power, col='lamps', color=(1, .68, .38), size=.08):
    d = bpy.data.lights.new('point', 'POINT'); d.energy = power; d.color = color; d.shadow_soft_size = size; o = bpy.data.objects.new('point', d); o.location = (x, y, z); return link(o, col)
def glow(m, color, strength):
    """a material that shines when the lamps are on (the render script reads 'glow')"""
    m['glow'] = strength; m['glow_color'] = list(color); return m
def cut_at(objs, z, cap=True):
    """take away everything above z"""
    bpy.context.view_layer.update()
    for o in objs:
        if o.type != 'MESH' or not len(o.data.vertices): continue
        zs = [(o.matrix_world @ mathutils.Vector(v)).z for v in o.bound_box]
        if max(zs) <= z + .01: continue
        if o.data.users > 1: o.data = o.data.copy()
        if min(zs) >= z: bpy.data.objects.remove(o); continue
        o.data.transform(o.matrix_world); o.matrix_world.identity(); bm = bmesh.new(); bm.from_mesh(o.data)
        g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_outer=True)
        if cap: bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=[e for e in g['geom_cut'] if isinstance(e, bmesh.types.BMEdge)])
        bm.to_mesh(o.data); bm.free()
def gpu(samples=64, bounces=6):
    sc = bpy.context.scene; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'OPTIX'
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'GPU'; c.samples = samples; c.use_denoising = True; c.denoiser = 'OPTIX'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.max_bounces = bounces; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 12
    c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; sc.render.use_persistent_data = True
    if os.environ.get('PV_CPU'): c.device = 'CPU'; c.denoiser = 'OPENIMAGEDENOISE'          # a test beside other renders
    return sc
def extrude(name, outer, holes, z0, z1, side, cap, col, conv=lambda p: p):
    """a wall or plinth from its outline: upright faces with UVs in metres and a closed top"""
    V, F, U = [], [], []; O = [conv(p) for p in outer]; Hs = [[conv(p) for p in h] for h in holes]
    def ring(r, inward):
        a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(r, r[1:] + r[:1])); r = r if (a > 0) != inward else r[::-1]; L = 0
        for p, q in zip(r, r[1:] + r[:1]):
            d = math.hypot(q[0] - p[0], q[1] - p[1])
            if d < 1e-4: continue
            s = len(V); V.extend([(*p, z0), (*q, z0), (*q, z1), (*p, z1)]); F.append((s, s + 1, s + 2, s + 3)); U.extend([(L, z0), (L + d, z0), (L + d, z1), (L, z1)]); L += d
    ring(O, False); [ring(h, True) for h in Hs]; mesh_obj(name, V, F, side, col, uvs=U); return flat(name + '-top', [O] + Hs, z1 + .0005, cap, col)
def picture(name, path, x0, y1, w, h, rough=.6, gain=1.0, sat=1.0, bump=0, spec=.4):
    """a picture lying on the world: its left edge at x0, its top edge at y1, w by h metres"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    g = t.nodes.new('ShaderNodeNewGeometry'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / w, 1 / h, 0); mp.inputs['Location'].default_value = (-x0 / w, 1 - y1 / h, 0)
    i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(path, check_existing=True); i.extension = 'EXTEND'; i.interpolation = 'Cubic'; t.links.new(g.outputs['Position'], mp.inputs[0]); t.links.new(mp.outputs[0], i.inputs[0]); out = i.outputs['Color']
    if gain != 1 or sat != 1: q = t.nodes.new('ShaderNodeHueSaturation'); q.inputs['Value'].default_value = gain; q.inputs['Saturation'].default_value = sat; t.links.new(out, q.inputs['Color']); out = q.outputs['Color']
    t.links.new(out, b.inputs['Base Color'])
    if bump: u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .006; t.links.new(i.outputs['Color'], u.inputs['Height']); t.links.new(u.outputs['Normal'], b.inputs['Normal'])
    return m
def rock(name, x, y, sx, sy, sz, z, mat, col, seed=0, ang=0, rough=.22):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
    for v in bm.verts:
        d = v.co.normalized(); k = 1 + rough * mathutils.noise.noise(d * 1.3 + mathutils.Vector((seed * 3.1, 0, 0))) * 2 + .10 * mathutils.noise.noise(d * 4 + mathutils.Vector((0, seed, 0))) + .03 * mathutils.noise.noise(d * 13); c = d * k; m = max(abs(c.x), abs(c.y), abs(c.z)); v.co = c * (.72 + .28 / m)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new(name, me); o.scale = (sx / 2, sy / 2, sz / 2); o.location = (x, y, z + sz * .42); o.rotation_euler.z = math.radians(ang); return link(o, col)
def broken(p, seed, freq, size):
    """how far a rough-broken stone stands out at a point (metres): coarse chips with a finer grain"""
    q = mathutils.Vector(p) * freq + mathutils.Vector((seed * 5.7, seed * 2.3, seed)); return size * (1.5 * mathutils.noise.fractal(q, 1, 2.1, 4) + .8 * mathutils.noise.noise(q * .9, noise_basis='VORONOI_F2F1') - .3)
def stone(name, outline, z0, h, mat, col, seed=0, size=.03, freq=3.2):
    """a rock that has this outline from above (metres, evenly spaced points): steep broken sides, the top nearly flat"""
    n = len(outline); cx, cy = sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n; V, F = [], []; R = ((.90, 0), (.97, .14), (1, .3), (.99, .46), (.965, .6), (.92, .73), (.85, .84), (.75, .92), (.62, .97), (.47, 1), (.3, 1.01), (.13, 1.01))
    for s, t in R:
        for x, y in outline:
            u = mathutils.Vector((x - cx, y - cy, 0)); d = u.normalized(); p = mathutils.Vector((cx + u.x * s, cy + u.y * s, z0 + h * t)); e = broken(p, seed, freq, size); k = max(0, min(1, (t - .55) / .4)); V.append(p + d * e * (1 - k) * (.4 + .6 * min(1, t * 4)) + mathutils.Vector((0, 0, e * k * 2.2 + .12 * h * k * mathutils.noise.noise(mathutils.Vector((p.x * 1.6 + seed, p.y * 1.6, 0))))))
    V.append(mathutils.Vector((cx, cy, z0 + h * 1.01 + broken((cx, cy, z0 + h), seed, freq, size) * 2.2)))
    for j in range(len(R) - 1): F += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    j = len(R) - 1; F += [(j * n + i, j * n + (i + 1) % n, len(V) - 1) for i in range(n)]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1])) < 0: F = [f[::-1] for f in F]
    return mesh_obj(name, V, F, mat, col, smooth=True)
def hewn(name, x, y, sx, sy, z0, z1, ang, mat, col, top=(1, 1), lean=(0, 0), foot=0, size=.02, freq=5, seed=0, n=40):
    """a block of rough-hewn stone, narrower at its top by `top`, leaning by `lean` (metres), its lower edges cut back by `foot` (metres)"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=n, use_grid_fill=True); h = z1 - z0
    for v in bm.verts:
        t = v.co.z + .5; c = foot * max(0, 1 - t * h / (foot * 1.6)) if foot else 0; r = .03 * (abs(v.co.x) > .49 and abs(v.co.y) > .49)
        v.co = (v.co.x * (sx * (1 + (top[0] - 1) * t) - 2 * c - r) + lean[0] * t, v.co.y * (sy * (1 + (top[1] - 1) * t) - 2 * c - r) + lean[1] * t, z0 + t * h)
    bm.normal_update(); D = [(v, v.normal * broken(v.co, seed, freq, size)) for v in bm.verts]
    for v, d in D: v.co += d
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new(name, me); o.location = (x, y, 0); o.rotation_euler.z = math.radians(ang); return link(o, col)
def scatter_plants(kinds, places, col, rnd):
    """instances of ready plant meshes: places = (x, y, z, size)"""
    for x, y, z, s in places:
        for me, mw in rnd.choice(kinds): pass
def water(name, col='#0d2a2c', scale=3.2, strength=.12):
    m = principled(name, col, .03); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .6; return noise_bump(m, scale, strength, .03, 3)
def polar(cx, cy, r, n=28): return [(cx + r * math.cos(6.28318 * i / n), cy + r * math.sin(6.28318 * i / n)) for i in range(n)]
def rrect(x0, y0, x1, y1, r, n=7):
    p = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(n + 1): t = math.radians(a0 + 90 * i / n); p.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return p
