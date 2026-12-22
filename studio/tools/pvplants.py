"""Planting made of real leaves: broadleaf trees, feather palms, philodendron, cordyline, ferns and trimmed hedges.
Each kind is built once and then placed many times (instances), so a whole garden stays light."""
import bpy, math, random, numpy as np
from pvlib import *
def leaf_material(name, c1, c2, rough=.42, through=.35):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = .35
    g = t.nodes.new('ShaderNodeNewGeometry'); r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*srgb(c1), 1); r.color_ramp.elements[1].color = (*srgb(c2), 1); t.links.new(g.outputs['Random Per Island'], r.inputs[0])
    o = t.nodes.new('ShaderNodeObjectInfo'); h = t.nodes.new('ShaderNodeHueSaturation'); v = t.nodes.new('ShaderNodeMapRange'); v.inputs['To Min'].default_value = .78; v.inputs['To Max'].default_value = 1.18; t.links.new(o.outputs['Random'], v.inputs['Value']); t.links.new(v.outputs[0], h.inputs['Value']); t.links.new(r.outputs[0], h.inputs['Color']); t.links.new(h.outputs[0], b.inputs['Base Color'])
    tr = t.nodes.new('ShaderNodeBsdfTranslucent'); t.links.new(h.outputs[0], tr.inputs['Color']); x = t.nodes.new('ShaderNodeMixShader'); x.inputs[0].default_value = through; out = t.nodes['Material Output']; t.links.new(b.outputs[0], x.inputs[1]); t.links.new(tr.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], out.inputs['Surface']); return m
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def leaves(name, base, along, normal, length, width, mat, bend=.18, waist=.45):
    """a mesh of pointed leaves: base points, directions, normals, sizes; folded a little along the middle and bent down at the tip"""
    n = len(base); d = unit(along); s = unit(np.cross(d, normal)); u = unit(np.cross(s, d)); L, Wd = length[:, None], width[:, None]
    p = [base, base + d * L * waist + s * Wd / 2 + u * Wd * .12, base + d * L * waist, base + d * L * waist - s * Wd / 2 + u * Wd * .12, base + d * L - u * L * bend]
    V = np.stack(p, 1).reshape(-1, 3); k = np.arange(n)[:, None] * 5; F = np.concatenate([k + [0, 1, 2], k + [1, 4, 2], k + [0, 2, 3], k + [2, 4, 3]], 0)
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * 3); me.update(calc_edges=True); me.materials.append(mat); return me
def sphere(rng, n): return unit(rng.normal(size=(n, 3)))
def tree_mesh(k, mat, r=1.0, tall=.62, clumps=120, per=230, leaf=.05):
    """a broadleaf crown of radius 1 (scale the instance): clumps of leaves on a flattened dome"""
    g = np.random.default_rng(k); c = sphere(g, clumps); c[:, 2] = np.abs(c[:, 2]) * .9 - .15; rad = g.uniform(.30, .88, clumps)[:, None]; lob = 1 + .16 * np.sin(np.arctan2(c[:, 1], c[:, 0]) * g.integers(3, 6) + g.uniform(0, 6))[:, None]; c = c * rad * lob * [1, 1, tall]
    cr = g.uniform(.13, .25, clumps); q = sphere(g, clumps * per); own = np.repeat(np.arange(clumps), per); q[:, 2] = np.where(q[:, 2] < -.2, -q[:, 2], q[:, 2]); p = c[own] + q * cr[own][:, None] * g.uniform(.72, 1.05, (len(q), 1)) * [1, 1, .75]
    n = unit(q * .7 + [0, 0, .8] + g.normal(size=q.shape) * .35); a = unit(np.cross(n, g.normal(size=q.shape))); L = leaf * g.uniform(.7, 1.3, len(q)); return leaves(f'tree{k}', p, a, n, L, L * .55, mat)
def palm_mesh(k, mat, fronds=19, length=1.0, pairs=30, droop=1.0):
    """a feather palm seen best from above, fronds of length 1"""
    g = np.random.default_rng(100 + k); B, A, Nn, Le, Wi = [], [], [], [], []
    for i in range(fronds):
        az = 2 * math.pi * (i * .381966 % 1) + g.normal() * .1; lift = np.interp(i, [0, fronds], [1.25, .25]) + g.normal() * .08; L = length * np.interp(i, [0, fronds], [.72, 1.0]) * g.uniform(.9, 1.08); s = np.linspace(.0, 1, pairs + 6); el = lift - s ** 1.4 * (1.25 + .5 * g.random()) * droop
        st = L / (len(s) - 1); x = np.cumsum(np.cos(el)) * st; z = np.cumsum(np.sin(el)) * st; h = np.array([math.cos(az), math.sin(az), 0]); side = np.array([-h[1], h[0], 0]); P0 = np.outer(x, h) + np.outer(z, [0, 0, 1]); tg = np.outer(np.cos(el), h) + np.outer(np.sin(el), [0, 0, 1]); up = np.cross(tg, np.broadcast_to(side, tg.shape)) * -1; up = np.where(up[:, 2:3] < 0, -up, up)
        for sd in (1, -1):
            j = np.arange(4, len(s)); t = s[j]; ll = L * .34 * np.sin(np.pi * np.clip(t * .93 + .05, 0, 1)) ** .6 * g.uniform(.88, 1.1, len(j)); d = tg[j] * np.interp(t, [0, 1], [.35, 1.1])[:, None] + side * sd + [0, 0, -.18]; B.append(P0[j]); A.append(d); Nn.append(up[j] + side * sd * -.35); Le.append(ll); Wi.append(np.full(len(j), .034 * length))
        B.append(P0[::3][:-1]); q = np.diff(P0[::3], axis=0); A.append(q); Nn.append(up[::3][:-1]); Le.append(np.linalg.norm(q, axis=1) * 1.15); Wi.append(np.full(len(q), .02 * length))
    return leaves(f'palm{k}', *[np.concatenate(v) for v in (B, A, Nn)], np.concatenate(Le), np.concatenate(Wi), mat, bend=.12, waist=.35)
def broad_mesh(k, mat, n=34, big=.42):
    """philodendron or alocasia: big leaves on arching stems, about 1 m across the radius"""
    g = np.random.default_rng(200 + k); az = np.arange(n) * 2.39996 + g.normal(size=n) * .25; r = np.linspace(.12, .78, n) * g.uniform(.85, 1.1, n); z = np.interp(r, [0, .8], [.78, .28]) + g.normal(size=n) * .05; h = np.stack([np.cos(az), np.sin(az), np.zeros(n)], 1); p = h * r[:, None] * .72 + np.stack([np.zeros(n), np.zeros(n), z], 1); L = big * g.uniform(.75, 1.2, n); return leaves(f'broad{k}', p, h + [0, 0, -.12] + g.normal(size=(n, 3)) * .12, np.array([0, 0, 1]) + h * .35 + g.normal(size=(n, 3)) * .15, L, L * .62, mat, bend=.22, waist=.4)
def spike_mesh(k, mat, n=60, length=.7):
    """cordyline or dracaena: a rosette of long blades"""
    g = np.random.default_rng(300 + k); az = np.arange(n) * 2.39996; e = np.linspace(1.3, .1, n) + g.normal(size=n) * .1; d = np.stack([np.cos(az) * np.cos(e), np.sin(az) * np.cos(e), np.sin(e)], 1); p = d * .06 + [0, 0, .35]; L = length * g.uniform(.75, 1.1, n); return leaves(f'spike{k}', p, d, np.array([0, 0, 1]) - d * .2, L, L * .13, mat, bend=.3, waist=.5)
def hedge_mesh(k, mat, w=1.0, d=1.0, h=1.0, n=2600, leaf=.075):
    """one metre of clipped hedge, box shaped"""
    g = np.random.default_rng(400 + k); u, v = g.uniform(-.5, .5, (2, n)); f = g.integers(0, 6, n); p = np.stack([u * w, v * d, np.full(n, h)], 1); nn = np.tile([0, 0, 1.0], (n, 1))
    for i, (ax, sg) in enumerate(((0, 1), (0, -1), (1, 1), (1, -1))):
        m = f == i; p[m, ax] = sg * (w if ax == 0 else d) / 2; p[m, 2] = g.uniform(.05, 1, m.sum()) * h; nn[m] = 0; nn[m, ax] = sg; nn[m, 2] = .5
    p += g.normal(size=p.shape) * [.02, .02, .03]; nn = unit(nn + g.normal(size=p.shape) * .45); a = unit(np.cross(nn, g.normal(size=p.shape))); L = leaf * g.uniform(.7, 1.3, n); return leaves(f'hedge{k}', p, a, nn, L, L * .6, mat)
_lib = {}
def library():
    if _lib: return _lib
    A = leaf_material('leaf-tree', '#27391d', '#52682f'); A2 = leaf_material('leaf-tree2', '#2f4220', '#667a38'); Pm = leaf_material('leaf-palm', '#2a4a26', '#547236', .38, .3); Bm = leaf_material('leaf-phil', '#1d3d20', '#3c662f', .3, .3); C = leaf_material('leaf-cord', '#3c1720', '#7c2c3b', .35, .4); Fm = leaf_material('leaf-fern', '#37572a', '#6d8a42', .5, .4); H = leaf_material('leaf-hedge', '#274520', '#4b6a2e', .5, .3)
    _lib.update(tree=[tree_mesh(i, A if i % 2 else A2) for i in range(5)], palm=[palm_mesh(i, Pm) for i in range(4)], phil=[broad_mesh(i, Bm) for i in range(4)], cord=[spike_mesh(i, C) for i in range(3)], fern=[palm_mesh(10 + i, Fm, 16, 1.0, 18, 1.2) for i in range(3)], hedge=[hedge_mesh(i, H) for i in range(3)], spike=[spike_mesh(5 + i, Bm) for i in range(2)]); return _lib
def plant(kind, x, y, z, size, col='planting', rnd=random, sz=None, ang=None):
    o = bpy.data.objects.new(kind, rnd.choice(library()[kind])); o.location = (x, y, z); s = size * rnd.uniform(.9, 1.1); o.scale = (s, s, sz or s); o.rotation_euler.z = rnd.uniform(0, 6.283) if ang is None else ang; return link(o, col)
def trunk(x, y, z0, z1, r, col='planting'): return tube('trunk', [(x, y, z0), (x + r * .6, y - r * .4, (z0 + z1) / 2), (x, y, z1)], r, noise_bump(principled('bark', '#6b5a48', .95), 22, .6, .02), col)
def big_tree(x, y, z, r, h, rnd=random, col='planting'):
    """a tree with a trunk: crown radius r, crown centre at height h"""
    trunk(x, y, z, z + h, max(.08, r * .045), col); plant('tree', x, y, z + h - r * .1, r, col, rnd)
def scatter(poly, kinds, gap, z, size, rnd, col='planting', edge=None, tries=4000, limit=999):
    """fill a polygon (metres) with plants at least gap apart; kinds = [(kind, weight, scale)]"""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]; got = []
    for _ in range(tries):
        if len(got) >= limit: break
        x, y = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
        if not inside((x, y), poly) or any((x - a) ** 2 + (y - b) ** 2 < gap * gap for a, b in got): continue
        got.append((x, y)); k, w, s = rnd.choices(kinds, [q[1] for q in kinds])[0]; plant(k, x, y, z, size * s, col, rnd)
    return got
