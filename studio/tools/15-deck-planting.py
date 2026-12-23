# The deck's plants (run by 15-deck-scene.py): leaves in clumps inside the outlines the plan gives them, each leaf in the colour the plan has at its place.
def leaf_mat(name, gain=1.0, through=.30, rough=.5, vary=.30, of='leaves.png'):
    m = pic(name, of, rough=rough, spec=.25, gain=gain); t = m.node_tree; q = t.nodes.new('ShaderNodeAttribute'); q.attribute_name = 'from'; t.links.new(q.outputs['Vector'], next(v for v in t.nodes if v.type == 'MAPPING').inputs[0]); b = t.nodes['Principled BSDF']; s = b.inputs['Base Color'].links[0].from_socket; g = t.nodes.new('ShaderNodeNewGeometry'); r = t.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = 1 - vary; r.inputs['To Max'].default_value = 1 + vary; h = t.nodes.new('ShaderNodeHueSaturation'); t.links.new(g.outputs['Random Per Island'], r.inputs['Value']); t.links.new(r.outputs[0], h.inputs['Value']); h.inputs['Hue'].default_value = .507; t.links.new(s, h.inputs['Color']); t.links.new(h.outputs[0], b.inputs['Base Color'])
    tr = t.nodes.new('ShaderNodeBsdfTranslucent'); t.links.new(h.outputs[0], tr.inputs['Color']); x = t.nodes.new('ShaderNodeMixShader'); x.inputs[0].default_value = through; t.links.new(b.outputs[0], x.inputs[1]); t.links.new(tr.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], t.nodes['Material Output'].inputs['Surface']); return m
LEAF = leaf_mat('leaf-plan', 1.55); TURF = leaf_mat('leaf-turf', 2.1, of='floor.png'); BLADE = leaf_mat('leaf-blade', 2.0); FLOWER = paint('flower', '#ecd98c', .6); STORE = {}; TOTAL = 0; MID, IN = np.array([6.2, .5, 0]), 1.0          # the camera's place, and how far in from the plan's place a crown stands (its leaves keep the colour of the plan's)
def keep(kind, base, along, normal, length, width): base = np.asarray(base); STORE.setdefault(kind, []).append([np.asarray(v, np.float32) for v in (base, along, normal, length, width, MID + (base - MID) / IN)])
def leaf_mesh(name, base, along, normal, length, width, mat, fold=.14, bend=.10, waist=.45, src=None):
    """pointed leaves of two faces each, folded a little along the middle"""
    d = unit(along); s = unit(np.cross(d, normal)); u = unit(np.cross(s, d)); L, w = length[:, None], width[:, None]; n = len(base); V = np.stack([base, base + d * L * waist + s * w / 2 + u * w * fold, base + d * L - u * L * bend, base + d * L * waist - s * w / 2 + u * w * fold], 1).reshape(-1, 3); k = np.arange(n)[:, None] * 4; T3 = np.concatenate([k + [0, 1, 2], k + [0, 2, 3]], 1).reshape(-1, 3)
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(T3) * 3); me.loops.foreach_set('vertex_index', T3.astype(np.int32).ravel()); me.polygons.add(len(T3)); me.polygons.foreach_set('loop_start', np.arange(len(T3), dtype=np.int32) * 3); me.update(calc_edges=True); me.attributes.new('from', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.repeat(base if src is None else src, 4, 0).astype(np.float32).ravel()); me.materials.append(mat); return me
def area(r): r = np.asarray(r); q = np.roll(r, -1, 0); return abs((r[:, 0] * q[:, 1] - q[:, 0] * r[:, 1]).sum()) / 2
def spread(r, n):
    """n points anywhere inside an outline"""
    r = np.asarray(r); a, b = r.min(0), r.max(0); o = np.zeros((0, 2))
    while len(o) < n: p = rng.uniform(a, b, (max(64, 2 * n), 2)); o = np.concatenate([o, p[within(p[:, 0], p[:, 1], r)]])
    return o[:n]
def darts(r, gap, tries=9):
    """points inside an outline at least gap apart"""
    p = spread(r, int(area(r) / gap ** 2 * tries) + 4); o = np.zeros((0, 2)); g = {}
    for q in p:
        c = (int(q[0] // gap), int(q[1] // gap))
        if all((q[0] - w[0]) ** 2 + (q[1] - w[1]) ** 2 >= gap * gap for i in (-1, 0, 1) for j in (-1, 0, 1) for w in g.get((c[0] + i, c[1] + j), ())): g.setdefault(c, []).append(q)
    return np.array([w for v in g.values() for w in v])
def ball(n): return unit(rng.normal(size=(n, 3)))
def tufts(c, z, rad, tall, leaf, cover, ring=None, kind='leaf', over=.05, wide=.55):
    """leaves over the upper half of low round clumps: centres c, their height z, radius and height of each"""
    a = 2 * math.pi * rad * np.maximum(rad, tall); n = np.maximum(6, (a * cover / (leaf * leaf * wide * .5))).astype(int); own = np.repeat(np.arange(len(c)), n); q = ball(len(own)); q[:, 2] = np.where(q[:, 2] < -.25, -q[:, 2], q[:, 2]); k = rng.uniform(.70, 1.06, (len(q), 1)); p = np.concatenate([c[own], z[own][:, None]], 1) + q * np.stack([rad[own], rad[own], tall[own]], 1) * k
    if ring is not None: ok = within(p[:, 0], p[:, 1], ring) | (edge(p[:, 0], p[:, 1], ring) < over); p, q = p[ok], q[ok]
    nn = unit(q * .8 + [0, 0, .7] + rng.normal(size=q.shape) * .38); al = unit(np.cross(nn, rng.normal(size=q.shape))); L = leaf * rng.uniform(.7, 1.3, len(q)); keep(kind, p, al, nn, L, L * wide)
def shrubs(ring, z, h, leaf, cover=1.5):
    r = [MP(p) for p in ring]; c = darts(r, .24); d = np.clip(edge(c[:, 0], c[:, 1], r) / .25, .35, 1); t = h * rng.uniform(.62, 1.08, len(c)) * d; rad = rng.uniform(.15, .24, len(c)); tufts(c, z + t * .55, rad, t * .5, leaf, cover, r)
    p = spread(r, int(area(r) * 90)); nn = unit(rng.normal(size=(len(p), 3)) * .3 + [0, 0, 1]); keep('leaf', np.column_stack([p, np.full(len(p), z + h * .25)]), np.cross(nn, ball(len(p))), nn, np.full(len(p), leaf * 1.5), np.full(len(p), leaf))
def grasses(ring, z, h, leaf, gap=.15, blades=13):
    r = [MP(p) for p in ring]; c = darts(r, gap, 7); n = blades; own = np.repeat(np.arange(len(c)), n); az = rng.uniform(0, 6.283, len(own)); el = rng.uniform(.25, 1.25, len(own)); d = np.stack([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)], 1); L = leaf * rng.uniform(1.0, 1.9, len(own)); keep('blade', np.column_stack([c[own], np.full(len(own), z) + h * .25 * np.sin(el)]), d, np.array([0, 0, 1]) - d * .3 + rng.normal(size=d.shape) * .1, L, L * .16)
def rosettes(c, z, leaf, n=11, wide=.34, kind='leaf', low=.10, high=.95):
    """rosettes of long leaves, like frangipani and dracaena"""
    own = np.repeat(np.arange(len(c)), n); i = np.tile(np.arange(n), len(c)); az = i * 2.39996 + rng.uniform(0, 6.283, len(c))[own]; el = np.interp(i, [0, n - 1], [high, low]) + rng.normal(size=len(own)) * .12; d = np.stack([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)], 1); L = leaf * rng.uniform(.8, 1.15, len(own)); keep(kind, np.column_stack([c[own], z[own]]) + d * leaf * .12, d, np.array([0, 0, 1]) - d * .2 + rng.normal(size=d.shape) * .12, L, L * wide)
def crown(name, ring, zc, leaf):
    """a tree: clumps of leaves on a dome that fills the crown's outline, more leaves below to close it, a trunk with its limbs.
    The plan shows crowns straight from above; the camera, 62 m up, sees high things pushed outwards: they stand that much further in"""
    global IN
    r = [MP(p) for p in ring]; foot = np.mean(r, 0); IN = 1 - zc / 62; r = [tuple(MID[:2] + (np.array(q) - MID[:2]) * IN) for q in r]; a = area(r); R = math.sqrt(a / math.pi); c = darts(r, .27, 10); d = edge(c[:, 0], c[:, 1], r); c, d = c[d > .06], d[d > .06]; e = np.clip(d / (.8 * R), 0, 1); H = .62 * R; z = zc - .45 * H + H * np.sqrt(1 - (1 - e) ** 2) + rng.normal(size=len(c)) * .09; rad = np.minimum(rng.uniform(.17, .30, len(c)), d + .10)
    if leaf > .13: q = darts(r, leaf * 1.12, 10); f = edge(q[:, 0], q[:, 1], r); q, f = q[f > .05], f[f > .05]; e2 = np.clip(f / (.8 * R), 0, 1); rosettes(q, zc - .45 * H + H * np.sqrt(1 - (1 - e2) ** 2) + rng.normal(size=len(q)) * .10, leaf, 12)
    if leaf > .2: w_ = rng.random(len(q)) < .55; b_ = np.repeat(q[w_], 9, 0); az = rng.uniform(0, 6.283, len(b_)); d_ = np.stack([np.cos(az), np.sin(az), np.full(len(b_), .5)], 1); keep('flower', np.column_stack([b_ + rng.normal(size=b_.shape) * .035, np.repeat((zc - .45 * H + H * np.sqrt(1 - (1 - e2) ** 2))[w_], 9) + .17]), d_, np.tile([0, 0, 1.0], (len(b_), 1)), np.full(len(b_), .062), np.full(len(b_), .045))
    else: tufts(c, z, rad, rad * .8, leaf, 1.35, r, over=.08, wide=.42)
    p = spread(r, int(a * 260)); f = edge(p[:, 0], p[:, 1], r); p, f = p[f > .12], f[f > .12]; e2 = np.clip(f / (.8 * R), 0, 1); nn = unit(rng.normal(size=(len(p), 3)) * .45 + [0, 0, 1]); L = rng.uniform(.9, 1.5, len(p)) * max(leaf, .10); keep('leaf', np.column_stack([p, zc - .6 * H + H * .62 * np.sqrt(1 - (1 - e2) ** 2)]), np.cross(nn, ball(len(p))), nn, L, L * .5)
    m = np.mean(r, 0); g = -.05; bark = noise_bump(paint('bark', '#7d6b57', .95), 22, .6, .02); tube('trunk', [(*foot, g), (*(foot * .45 + m * .55), zc * .5), (*m, zc - .5 * H)], max(.05, R * .055), bark, 'planting')
    for i in rng.choice(len(c), min(6, len(c)), replace=False): tube('limb', [(*m, zc - .75 * H), (*((m + c[i]) / 2), zc - .5 * H), (*c[i], z[i] - .1)], .025, bark, 'planting')
for n, (p, h, tl, leaf, shape) in BED.items():
    z = BASE.get(n, 0) + h - .06
    if shape == 'blade': grasses(p, z, tl, leaf)
    else: shrubs(p, z, tl, leaf)
for nm, p, zc, leaf in K.TREES: crown(nm, p, zc, leaf)
IN = 1.0
for x, y, r in K.BUSH: q = K.circle(x, y, r, 24); c = darts([MP(p) for p in q], .13); d = np.hypot(*(c - np.array(M(x, y))).T) / (r * PX); tufts(c, .28 + .75 * np.sqrt(np.clip(1 - d ** 2, .05, 1)), np.full(len(c), .13), np.full(len(c), .12), .055, 1.6, [MP(p) for p in q])
for v in K.VINES: r = [MP(p) for p in v]; c = darts(r, .15); tufts(c, np.full(len(c), .92), np.full(len(c), .14), np.full(len(c), .13), .07, 1.5, [MP(p) for p in K.offset(v, 3)], over=.05)
g = [MP(p) for p in Z['lawn'][0][0]]; p = spread(g, 26000); q = [spread([MP(w) for w in Z[k][0][0]], 2600) for k in ('tread1', 'tread2')]
for s, z in ((p, LAWN), (q[0], LAWN + .135), (q[1], LAWN + .275)): az = rng.uniform(0, 6.283, len(s)); el = rng.uniform(.3, 1.1, len(s)); d = np.stack([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)], 1); keep('turf', np.column_stack([s, np.full(len(s), z)]), d, np.array([0, 0, 1]) - d * .4, rng.uniform(.05, .10, len(s)), np.full(len(s), .012))
for x, y, r in K.FANS:          # philodendrons: big leaves cut into fingers
    c = np.array(M(x, y)); R = r * PX
    for i in range(15):
        az = i * 2.39996 + rng.normal() * .2; f = (.20 + .80 * i / 15) * R * .62; h = np.array([math.cos(az), math.sin(az)]); o = np.array([*(c + h * f), .95 - .40 * i / 15]); w = R * rng.uniform(.62, .80); g = np.linspace(-1.15, 1.15, 9); d = np.stack([np.cos(az + g), np.sin(az + g), np.full(9, -.12)], 1); l = w * (.55 + .45 * np.cos(g * .9)); keep('fan', np.repeat(o[None], 9, 0) + np.column_stack([h[0] * .05 * np.cos(g), h[1] * .05 * np.cos(g), np.zeros(9)]), d, np.tile([h[0] * .25, h[1] * .25, 1.0], (9, 1)), l, l * .27)
for kind, v in STORE.items(): b_ = [np.concatenate(q) for q in zip(*v)]; TOTAL += len(b_[0]); link(bpy.data.objects.new('leaves-' + kind, leaf_mesh('leaves-' + kind, *b_[:5], {'flower': FLOWER, 'turf': TURF, 'blade': BLADE}.get(kind, LEAF), bend=.22 if kind in ('blade', 'turf') else .10, src=b_[5])), 'planting')
# the clipped green walls: a dark core with a coat of small leaves, in lengths of about a metre
coat = []
for i in range(4):
    n = 5200; w, d, h = 1.0, 1.0, 1.0; f = rng.choice(5, n, p=(.34, .06, .06, .27, .27)); u, v = rng.uniform(-.5, .5, (2, n)); t = rng.uniform(.02, 1, n); p = np.stack([u, v, np.ones(n)], 1); nn = np.tile([0, 0, 1.0], (n, 1))
    for k, (ax, sg) in enumerate(((0, 1), (0, -1), (1, 1), (1, -1)), 1): m_ = f == k; p[m_, ax] = sg * .5; p[m_, 2] = t[m_]; nn[m_] = 0; nn[m_, ax] = sg; nn[m_, 2] = .6
    coat.append((p, unit(nn + rng.normal(size=p.shape) * .42)))
for (x0, y0, x1, y1), h in K.HEDGES:
    a, b = M(x0, y1), M(x1, y0); n = max(1, round((b[0] - a[0]) / 1.1)); w = (b[0] - a[0]) / n; core = box('hedge-core', (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, b[0] - a[0] - .08, b[1] - a[1] - .10, .1, h - .06, 0, paint('d-core', '#2c3a1d', 1), 'planting', px=False)
    P_, N_ = [], []
    for i in range(n): p, nn = coat[int(rng.integers(4))]; s = np.array([1 if rng.random() < .5 else -1, 1 if rng.random() < .5 else -1, 1]); P_.append(p * s * [w, b[1] - a[1] - .05, h - .3] + [a[0] + (i + .5) * w, (a[1] + b[1]) / 2, .3]); N_.append(nn * s)
    P_, N_ = np.concatenate(P_) + rng.normal(size=(n * 5200, 3)) * [.02, .02, .028], np.concatenate(N_); L = .075 * rng.uniform(.7, 1.3, len(P_)); TOTAL += len(P_); link(bpy.data.objects.new('hedge', leaf_mesh('hedge', P_, np.cross(N_, ball(len(P_))), N_, L, L * .6, LEAF)), 'planting')
