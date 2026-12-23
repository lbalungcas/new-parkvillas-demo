"""What stands over (and under) the deck and the street in the films: walls carried up from their cut, the big slab under the tower,
the storeys above, and the glass front of the podium. Used by 41-film-frames.py."""
import bpy, json, math, random
from pvlib import *
import filmpath as FP
S = 35.2; D = lambda x, y: ((x - 1066) / S, (648 - y) / S)
plan = json.load(open(APP + 'src/data/plan.json')); SLAB = [P(*q) for q in plan['slab']]
CURVE = [(425, 1250), (425, 1080), (330, 1072), (260, 1048), (205, 1005), (172, 945), (166, 870), (182, 800), (206, 720), (216, 640), (212, 560), (192, 470), (172, 385), (170, 310), (195, 245), (240, 205), (305, 183), (425, 183), (425, 12)]
FRONT = [D(x - (45 if 1 < i < 17 else 0), y) for i, (x, y) in enumerate(CURVE)]      # the curved street front, south to north
BACK = [D(x, y) for x, y in ((2300, 12), (2440, 20), (2520, 62), (2548, 130), (2548, 1130), (2520, 1200), (2440, 1244), (2300, 1250))]
def normals(p, closed=True):
    n = len(p); ar = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])); sg = 1 if ar > 0 else -1; o = []
    for i in range(n):
        a, b = p[i - 1] if closed or i else p[i], p[(i + 1) % n] if closed or i < n - 1 else p[i]; dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1; o.append((sg * dy / d, -sg * dx / d))
    return o
def ring(name, p, prof, mat, closed=True, smooth=True, nor=None):
    """a profile (outward offset, height) run along an outline"""
    nor = nor or normals(p, closed); V, F = [], []; k, n = len(prof), len(p)
    for (x, y), (nx, ny) in zip(p, nor): V += [(x + nx * o, y + ny * o, z) for o, z in prof]
    for i in range(n if closed else n - 1):
        for j in range(k - 1): a, b = i * k + j, (i + 1) % n * k + j; F.append((a, b, b + 1, a + 1))
    return mesh_obj(name, V, F, mat, 'film', smooth=smooth)
def tinted(name, tint, gloss=.07, mirror=1.0):
    """window glass: what is behind it a little darker, the sky mirrored in it at a slant"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); mx = t.nodes.new('ShaderNodeMixShader'); tr = t.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tint, 1)
    g = t.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .03; g.inputs[0].default_value = (.9, .93, .95, 1)
    f = t.nodes.new('ShaderNodeFresnel'); f.inputs[0].default_value = 1.45; a = t.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = mirror; a.inputs[2].default_value = gloss
    t.links.new(f.outputs[0], a.inputs[0]); t.links.new(a.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(g.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); return m
def curtains(day=False):
    """curtains drawn in some of the rooms only (by day in most, and light): which ones differs from storey to storey"""
    m = bpy.data.materials.new('f-sheer'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; link_ = t.links.new
    o = N('ShaderNodeOutputMaterial'); mx = N('ShaderNodeMixShader'); tr = N('ShaderNodeBsdfTransparent'); q = N('ShaderNodeBsdfTranslucent'); q.inputs[0].default_value = (.70, .62, .50, 1) if day else (.62, .55, .45, 1); d = N('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (.60, .53, .43, 1) if day else (.30, .27, .23, 1); s = N('ShaderNodeAddShader'); link_(q.outputs[0], s.inputs[0]); link_(d.outputs[0], s.inputs[1])
    c = N('ShaderNodeTexCoord'); i = N('ShaderNodeObjectInfo'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.23, .23, 0); k = N('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 90; link_(i.outputs['Random'], k.inputs[0])
    cb = N('ShaderNodeCombineXYZ'); link_(k.outputs[0], cb.inputs[0]); link_(k.outputs[0], cb.inputs[2]); link_(c.outputs['Object'], mp.inputs[0]); link_(cb.outputs[0], mp.inputs[1])
    n = N('ShaderNodeTexNoise'); n.inputs['Detail'].default_value = 0; n.inputs['Scale'].default_value = 1; link_(mp.outputs[0], n.inputs['Vector']); g = N('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .40 if day else .56; link_(n.outputs[0], g.inputs[0])
    z = N('ShaderNodeMath'); z.operation = 'MULTIPLY'; z.inputs[1].default_value = .85; link_(g.outputs[0], z.inputs[0]); link_(z.outputs[0], mx.inputs[0]); link_(tr.outputs[0], mx.inputs[1]); link_(s.outputs[0], mx.inputs[2]); link_(mx.outputs[0], o.inputs[0]); return m
def carried(objs, cut, top, mat, z, parent, fins=None):
    """walls and columns from where they were cut to the ceiling (fins: what the posts of the bronze ring are made of)"""
    n = 0
    for o in objs:
        if o.type == 'CURVE' and '-top' in o.name and o.name.startswith(('wall', 'column', 'core', 'service', 'fin')) and abs(o.location.z - cut) < .06:
            c = o.data.copy(); c.extrude = (top - cut) / 2; c.materials.clear(); c.materials.append(fins if fins and o.name.startswith('fin') else mat); q = bpy.data.objects.new('up', c); q.location = (o.location.x, o.location.y, (top + cut) / 2 + z); link(q, 'film'); q.parent = parent; n += 1
        elif o.type == 'MESH' and o.name.startswith('bar') and o.material_slots and ('glass' in o.material_slots[0].material.name or 'bronze' in o.material_slots[0].material.name) and o.dimensions.z > cut * .9 and (cut > 2.7 or abs(o.location.x) < 18.6 and abs(o.location.y) < 12.6):
            q = bpy.data.objects.new('up', o.data); q.matrix_world = o.matrix_world.copy(); k = (top - cut) / cut; q.scale.z = o.scale.z * k; q.location.z = o.location.z * k + cut + z; link(q, 'film'); q.parent = parent; n += 1
    return n
def clad(z0, z1):
    """the podium's bronze cladding: upright panels with fine joints, uneven in tone, lit from the street below"""
    m = bpy.data.materials.get('f-podium')
    if m: return m
    m = glow(principled('f-podium', '#5a4028', .42, .45), (1, .56, .22), .17); t = m.node_tree; b = t.nodes['Principled BSDF']; N = t.nodes.new; K = t.links.new
    c = N('ShaderNodeTexCoord'); x = N('ShaderNodeSeparateXYZ'); K(c.outputs['Object'], x.inputs[0]); a = N('ShaderNodeMath'); a.operation = 'ADD'; K(x.outputs[0], a.inputs[0]); K(x.outputs[1], a.inputs[1]); cb = N('ShaderNodeCombineXYZ'); K(a.outputs[0], cb.inputs[0]); K(x.outputs[2], cb.inputs[1])
    k = N('ShaderNodeTexBrick'); k.offset = 0; [k.inputs[q].__setattr__('default_value', v) for q, v in (('Scale', 1), ('Mortar Size', .045), ('Mortar Smooth', .3), ('Brick Width', 1.5), ('Row Height', 5.1), ('Bias', 0), ('Color1', (1, 1, 1, 1)), ('Color2', (.62, .60, .58, 1)), ('Mortar', (.12, .11, .10, 1)))]; K(cb.outputs[0], k.inputs['Vector'])
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .35; n.inputs['Detail'].default_value = 6; K(c.outputs['Object'], n.inputs['Vector']); r = N('ShaderNodeMapRange'); [r.inputs[q].__setattr__('default_value', v) for q, v in (('From Min', .3), ('From Max', .7), ('To Min', .55), ('To Max', 1.25))]; K(n.outputs[0], r.inputs['Value'])
    p = N('ShaderNodeVectorMath'); p.operation = 'SCALE'; K(k.outputs['Color'], p.inputs[0]); K(r.outputs[0], p.inputs['Scale']); q = N('ShaderNodeVectorMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = b.inputs['Base Color'].default_value[:3]; K(p.outputs[0], q.inputs[0]); K(q.outputs[0], b.inputs['Base Color'])
    g = N('ShaderNodeMapRange'); [g.inputs[u].__setattr__('default_value', v) for u, v in (('From Min', z0), ('From Max', z1), ('To Min', 1), ('To Max', 0))]; K(x.outputs[2], g.inputs['Value']); w = N('ShaderNodeMath'); w.operation = 'POWER'; w.inputs[1].default_value = 2.2; K(g.outputs[0], w.inputs[0]); o = N('ShaderNodeMath'); o.operation = 'MULTIPLY_ADD'; o.inputs[1].default_value = .9; o.inputs[2].default_value = .10; K(w.outputs[0], o.inputs[0])
    e = N('ShaderNodeVectorMath'); e.operation = 'SCALE'; K(p.outputs[0], e.inputs[0]); K(o.outputs[0], e.inputs['Scale']); f = N('ShaderNodeVectorMath'); f.operation = 'MULTIPLY'; f.inputs[1].default_value = (1, .56, .22); K(e.outputs[0], f.inputs[0]); K(f.outputs[0], b.inputs['Emission Color']); return m
def podium(z, levels, parent):
    """a plainer podium with a warm look, for far below a villa's film only, out of focus and nearly from above"""
    bz = noise_bump(principled('f-bronze', '#5d4630', .42, .5), 9, .15, .01); wall = clad(levels[0][0], levels[-1][1]); room = principled('f-podroom', '#a58d70', .85); rnd = random.Random(12)
    gl = tinted('f-podglass', (.92, .80, .58), .02, .3); cream = bpy.data.materials.get('gfrc') or principled('gfrc', '#ece6da', .55); made = []
    far = [glow(principled(f'f-pod{i}', '#8a7357', .9), c, g) for i, (g, c) in enumerate(((.12, (1, .52, .20)), (.32, (1, .54, .21)), (.55, (1, .56, .22)), (.85, (1, .58, .24)), (1.8, (1, .66, .33))))]
    f = FRONT[1:-1]; L = [0]; [L.append(L[-1] + math.dist(a, b)) for a, b in zip(f, f[1:])]
    def at(d):
        k = min(max(i for i in range(len(L)) if L[i] <= d + 1e-9), len(f) - 2); u = (d - L[k]) / (L[k + 1] - L[k]); a, b = f[k], f[k + 1]
        return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    fine = [at(L[-1] * i / 90)[0] for i in range(91)]; fn = normals(fine, False)
    if fn[45][0] > 0: fn = [(-a, -b) for a, b in fn]          # outward is towards the street
    m = int(L[-1] / 1.42)
    for a, b in levels:
        made.append(ring('band', fine, [(-.4, a - .30), (.22, a - .30), (.22, a + .30), (-.4, a + .30)], bz, False, False, fn)); made.append(ring('pane', fine, [(.02, a), (.02, b)], gl, False, True, fn))
        inn = [(p[0] - n[0] * .3, p[1] - n[1] * .3) for p, n in zip(fine, fn)]; deep = inn + [(-14, inn[-1][1]), (-14, inn[0][1])]; made.append(flat('plate', [deep], a + .12, room, 'film', .2))
        V, F, I = [], [], []; g = 0          # the rooms: walls some way behind the glass, brighter towards the ceiling, each bay lit differently
        for i in range(m):
            (x0, y0), _ = at(L[-1] * i / m); (x1, y1), an = at(L[-1] * (i + 1) / m); nx, ny = math.sin(math.radians(an)), -math.cos(math.radians(an)); nx, ny = (nx, ny) if nx < 0 else (-nx, -ny); dp = 2.6 + 1.6 * ((i // 3) % 3); g = rnd.choice((0, 1, 1, 2, 2, 3)) if i % 2 == 0 or rnd.random() < .4 else g; q = [(x0 - nx * dp, y0 - ny * dp), (x1 - nx * dp, y1 - ny * dp)]
            for z0, z1, k in ((a + .2, a + (b - a) * .58, max(g - 1, 0)), (a + (b - a) * .58, b - .45, g)): s = len(V); V += [(*q[0], z0), (*q[1], z0), (*q[1], z1), (*q[0], z1)]; F.append((s, s + 1, s + 2, s + 3)); I.append(k)
            s = len(V); V += [(x0 - nx * .5, y0 - ny * .5, b - .42), (x1 - nx * .5, y1 - ny * .5, b - .42), (*q[1], b - .42), (*q[0], b - .42)]; F.append((s, s + 1, s + 2, s + 3)); I.append(4 if g else 1)
        made.append(mesh_obj('rooms', V, F, far, 'film', I))
        for i in range(m + 1): p, an = at(L[-1] * i / m); made.append(box('post', *p, .09, .26, a, b, an, bz, 'film', px=False))
        made.append(ring('rail', fine, [(.05, a + (b - a) * .62), (.08, a + (b - a) * .62), (.08, a + (b - a) * .62 + .07), (.05, a + (b - a) * .62 + .07)], bz, False, False, fn))
    z0, z1 = levels[0][0], levels[-1][1]; made.append(ring('band', fine, [(-.3, z1 - .15), (.34, z1 - .15), (.36, z1 + .1), (.34, z1 + .98), (.26, z1 + 1.06), (-.5, z1 + 1.06)], cream, False, True, fn))
    side = [FRONT[0]] + BACK[::-1] + [FRONT[-1]]; V, F = [], []
    for p, q in list(zip(side, side[1:])) + [(FRONT[0], FRONT[1]), (FRONT[-2], FRONT[-1])]: s = len(V); V += [(*p, z0), (*q, z0), (*q, z1 + .9), (*p, z1 + .9)]; F.append((s, s + 1, s + 2, s + 3))
    made.append(mesh_obj('sides', V, F, wall, 'film'))
    for o in made: o.location.z += z; o.parent = parent
# --- the outside as the official picture shows it, read off it with its own camera (47-tower-camera.py): metres above the street and places in the
# plan. It agrees with the deck's CAD plan and with the front line in the ground floor's plan, which are other documents
DECK, RINGS = 26.9, (25.66, 20.74, 15.93, 10.58, 5.02)          # the deck's floor; the bands of the bronze grid on the curved front
GRID = [(-20.4, -13.6), (-22.4, -13.8), (-24.5, -13.8), (-26.4, -13.4), (-27.45, -12.9), (-28.2, -12.1), (-28.8, -11.1), (-29.15, -10), (-29.35, -8.6), (-29.4, -7), (-29.25, -5.4), (-28.95, -3.2), (-28.6, -1), (-28.42, 1.2), (-28.45, 3), (-28.8, 5), (-29.35, 7.5), (-29.8, 9.6), (-29.9, 11.4), (-29.6, 13), (-28.9, 14.4), (-27.7, 15.5), (-26.1, 16.4), (-24.2, 16.9), (-22.2, 16.9), (-20.4, 16.6)]
POSTS = [(-20.4, -13.6, 1), (-24.96, -13.86, 1.3), (-27.88, -12.89, .52), (-28.81, -11.58, .53), (-29.13, -10.31, .86), (-29.25, -6.04, 2), (-28.44, -1.23, 2.4), (-28.32, 2.86, 1.02), (-28.58, 4.57, .69), (-29.33, 7.48, 1), (-29.79, 9.25, .66), (-29.86, 10.81, .6), (-29.7, 12.4, .8), (-28.6, 14.8, .8), (-26, 16.45, .9), (-22.2, 16.9, .9)]
BEAMS, TERRACE, VILLAS = (11.9, 7.5, 3, -.6, -5.5, -10.2), 6.67, 11.73          # the pergola over the front terrace; above the deck: the terrace slab under the tower, the first villa's floor
def along(p, step):
    """points every step metres on a line"""
    L = [0]; [L.append(L[-1] + math.dist(a, b)) for a, b in zip(p, p[1:])]; n = max(1, round(L[-1] / step)); o = []
    for i in range(n + 1): d = L[-1] * i / n; k = min(max(j for j in range(len(L)) if L[j] <= d + 1e-9), len(p) - 2); u = (d - L[k]) / (L[k + 1] - L[k]); o.append((p[k][0] + (p[k + 1][0] - p[k][0]) * u, p[k][1] + (p[k + 1][1] - p[k][1]) * u))
    return o
def outward(line): n = normals(line, False); return [(-a, -b) for a, b in n] if n[len(n) // 2][0] > 0 else n
def moved(line, d): return [(x + a * d, y + b * d) for (x, y), (a, b) in zip(line, outward(line))]
def rounded(p, n=2):
    for _ in range(n): p = [p[0]] + [q for a, b in zip(p, p[1:]) for q in ((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75))] + [p[-1]]
    return p
def ribbed():
    """the bronze walls beside and behind the grid: narrow upright ribs, a joint at every floor"""
    m = bpy.data.materials.get('f-ribs')
    if m: return m
    m = principled('f-ribs', '#25211d', .85); t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .12; N = t.nodes.new; K = t.links.new; c = N('ShaderNodeTexCoord'); x = N('ShaderNodeSeparateXYZ'); K(c.outputs['Object'], x.inputs[0]); a = N('ShaderNodeMath'); K(x.outputs[0], a.inputs[0]); K(x.outputs[1], a.inputs[1]); cb = N('ShaderNodeCombineXYZ'); K(a.outputs[0], cb.inputs[0]); K(x.outputs[2], cb.inputs[1])
    k = N('ShaderNodeTexBrick'); k.offset = 0; [k.inputs[q].__setattr__('default_value', v) for q, v in (('Scale', 1), ('Mortar Size', .09), ('Mortar Smooth', .8), ('Brick Width', .8), ('Row Height', 5.2), ('Bias', 0), ('Color1', (1, 1, 1, 1)), ('Color2', (.78, .77, .76, 1)), ('Mortar', (.42, .41, .40, 1)))]; K(cb.outputs[0], k.inputs['Vector']); q = N('ShaderNodeVectorMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = b.inputs['Base Color'].default_value[:3]; K(k.outputs['Color'], q.inputs[0]); K(q.outputs[0], b.inputs['Base Color']); return m
def glazing(line, z0, z1, seed, odds=(.38, .5, .12), tag=''):
    """upright panes 1.35 m wide between thin frames: dark ones, drawn curtains, a few with the lamps on"""
    dark = principled('f-dark' + tag, '#1b2022', .12); dark.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .7; M = [dark, glow(principled('f-drawn' + tag, '#6d6656', .8), (1, .62, .30), .34), glow(principled('f-lit' + tag, '#8f673c', .8), (1, .60, .26), 1.15), principled('f-frame' + tag, '#2b2521', .5)]
    q, rnd, V, F, I = along(line, 1.35), random.Random(seed), [], [], []; n = outward(q); kind = 0
    for i in range(len(q) - 1):
        if i % 2 == 0 or rnd.random() < .3: kind = rnd.choices((0, 1, 2), odds)[0]
        s = len(V); V += [(*q[i], z0), (*q[i + 1], z0), (*q[i + 1], z1), (*q[i], z1)]; F.append((s, s + 1, s + 2, s + 3)); I.append(kind)
    for (x, y), (a, b) in zip(q, n): s = len(V); u, v = -b * .045, a * .045; V += [(x + u + a * .1, y + v + b * .1, z0), (x - u + a * .1, y - v + b * .1, z0), (x - u + a * .1, y - v + b * .1, z1), (x + u + a * .1, y + v + b * .1, z1)]; F.append((s, s + 1, s + 2, s + 3)); I.append(3)
    return mesh_obj('glazing', V, F, M, 'film', I)
def row(i, R, z, line, edge, nor, tag=''):
    """the glass of one storey of the front, with its balcony (0: the one under the deck, whose floor is at z)"""
    lo, hi = R[i + 1] + .3, R[i] - .3
    if i == 0: return [glazing(moved(edge, -.5), lo, z - .4, 3, tag=tag)]
    if i == 2: return [glazing(moved(line, -1.1), lo, hi, 5, tag=tag)]
    return [glazing(moved(line, -3.4), lo, hi, 7 + i, (.62, .32, .06), tag), ring('balcony', line, [(-1.0, lo), (-1.0, lo + 1.15)], tinted('f-rail' + tag, (.86, .94, .96), .16, 1.0), False, True, nor)]
def posts(line, nor, z0, z1, mat):
    o = []
    for x, y, w in POSTS: k = min(range(len(line)), key=lambda j: math.dist(line[j], (x, y))); (a, b), (nx, ny) = line[k], nor[k]; o.append(box('post', a - nx * .42, b - ny * .42, w, .8, z0, z1, math.degrees(math.atan2(nx, -ny)), mat, 'film', px=False))
    return o
def band(line, nor, r, mat): return ring('band', line, [(-.85, r - .47), (0, r - .47), (0, r + .47), (-.85, r + .47), (-.85, r - .47)], mat, False, False, nor)
def front(z, parent, rows=4, foot=None):
    """the bronze grid of the curved front with the terraces behind it, the pergola, the ribbed walls; the deck's floor at z. foot: the posts run down to there"""
    bz = noise_bump(principled('f-grid', '#211d19', .45, .25), 7, .12, .01); rib = ribbed(); pale = principled('f-pale', '#cdc8be', .8); d = z - DECK; line = along(rounded(GRID), .45); edge = along(rounded(FRONT[1:-1]), .5); nor = outward(line); R = [q + d for q in RINGS[:rows + 1]]; made = []
    for i, r in enumerate(R):
        made.append(band(line, nor, r, bz))
        if i: inn = moved(line, -.4); made.append(flat('plate', [inn + [(-15, inn[-1][1]), (-15, inn[0][1])]], r + .30, pale, 'film', .4))
    made += posts(line, nor, foot if foot is not None else R[-1], R[0], bz)
    for i in range(rows): made += row(i, R, z, line, edge, nor)
    for y in BEAMS: x0, x1 = (min(q, key=lambda v: abs(v[1] - y) + (50 if v[0] > -22.5 else 0))[0] for q in (line, edge)); made.append(box('beam', (x0 + x1) / 2, y, x1 - x0, .62, R[0] - .42, R[0] + .4, 0, bz, 'film', px=False))
    made.append(ring('deck-edge', edge, [(-.9, z - .62), (.10, z - .62), (.14, z - .5), (.14, z - .02), (-.2, z - .02)], pale, False, False))
    lo, hi = max(R[-1] - .47, 3.9 + d), z - .15; side = [GRID[0], (-18.2, -13.3), (-18.2, -17.4)] + BACK[::-1] + [(-18.2, 17.4), (-18.2, 16.4), GRID[-1]]; V, F = [], []
    for p, q in zip(side, side[1:]): s = len(V); V += [(*p, lo), (*q, lo), (*q, hi), (*p, hi)]; F.append((s, s + 1, s + 2, s + 3))
    made.append(mesh_obj('sides', V, F, rib, 'film')); made.append(ring('trim', side[1:-1], [(-.1, hi), (.07, hi), (.07, hi + .16), (-.1, hi + .16)], principled('f-trim', '#40372e', .7), False, False))
    for y0, y1 in ((-17.4, -13.3), (16.4, 17.4)): [made.append(box('frame', -18.3, *q, 0, bz, 'film', px=False)) for q in ((y0 + .15, .3, .3, lo, hi), (y1 - .15, .3, .3, lo, hi), *(((y0 + y1) / 2, .2, abs(y1 - y0), r - .1, r + .1) for r in R if lo < r < hi))]
    for o in made: o.parent = parent; o['podium'] = 1
    return side, line
def opened(h, lift, plate=False, cut=2.6):
    """the podium round one of its own floors (h above the street, this floor at z = 0). What stands over it lifts off with the deck: grid, glass, walls. What lies
    under it stays; its front fades on the way ('podium'), for what one sees of it from above stands in the floor's own scene. plate: only the storey right
    under the floor, for 44-change-mix.py. Gives the outline for the ceiling"""
    import podiumplan as K
    bz, dim, rib, pale = noise_bump(principled('f-grid', '#211d19', .45, .25), 7, .12, .01), noise_bump(principled('f-grid-low', '#211d19', .45, .25), 7, .12, .01), ribbed(), principled('f-pale', '#cdc8be', .8); R = [q - h for q in RINGS]; k = next(i for i, r in enumerate(R) if r < 0); z = DECK - h; line = along(rounded(GRID), .45); edge = along(rounded(FRONT[1:-1]), .5); nor = outward(line); up, low = [], []
    for i in range(k, k + 1 if plate else 4): low += row(i, R, z, line, edge, nor, '-low')
    if not plate or k == 3: low.append(band(line, nor, R[4], dim))          # (the bands from Level 1 upwards belong to the floors' scenes)
    if not plate:
        def walls(name, p, z0, z1, mat, closed=False): p = p + p[:1] if closed else p; V, F = [], []; [(V.extend([(*a, z0), (*b, z0), (*b, z1), (*a, z1)]), F.append(tuple(range(len(V) - 4, len(V))))) for a, b in zip(p, p[1:])]; return mesh_obj(name, V, F, mat, 'film')
        low += posts(line, nor, -h, R[3] - .47, dim) + [walls('body', K.GLASS + [(-18.2, -17), (42, -17), (42, 18), (-18.2, 18)], -h, -.8, principled('f-body-low', '#17130f', .9), True)]
        x0, y0, x1, y1 = -18.46, -17.10, 42.16, 18.11; walls('sides', [(x0, -12.7), (x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, 13.4)], -h, cut, rib)          # (their upper edge so low that the closed roof hides it from above)
        up += [band(line, nor, r, bz) for r in R[:k]]; inn = moved(line, -.4); up += [flat('plate', [inn + [(-15, inn[-1][1]), (-15, inn[0][1])]], r + .30, pale, 'film', .4) for r in R[1:k]]
        for i in range(k - 1): up += row(i, R, z, line, edge, nor)
        if k > 1: up += posts(line, nor, R[k - 1], R[0], bz)
        for y in BEAMS: a, b = (min(q, key=lambda v: abs(v[1] - y) + (50 if v[0] > -22.5 else 0))[0] for q in (line, edge)); up.append(box('beam', (a + b) / 2, y, b - a, .62, R[0] - .42, R[0] + .4, 0, bz, 'film', px=False))
        up.append(ring('deck-edge', edge, [(-.9, z - .62), (.10, z - .62), (.14, z - .5), (.14, z - .02), (-.2, z - .02)], pale, False, False)); side = [GRID[0], (-18.2, -13.3), (-18.2, -17.4)] + BACK[::-1] + [(-18.2, 17.4), (-18.2, 16.4), GRID[-1]]
        up += [walls('sides', side, cut, z - .15, rib), ring('trim', side[1:-1], [(-.1, z - .15), (.07, z - .15), (.07, z + .01), (-.1, z + .01)], principled('f-trim', '#40372e', .7), False, False), flat('under', [line + side[1:-1][::-1]], R[k - 1] - .1, principled('f-plaster', '#d3cabb', .9), 'film')]
    for o in up: o.parent = lift
    for o in low: o['podium'] = 1
def base(z, storey, parent, n):
    """what stands on the deck: the terrace slab with its glass rail, a set-back storey, the villas"""
    cream = next((bpy.data.materials[q] for q in ('f-edge', 'gfrc') if q in bpy.data.materials), None) or principled('gfrc', '#ece6da', .55); t = z + TERRACE; inn = [P(*q) for q in plan['interior']]; a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(inn, inn[1:] + inn[:1])); dark = principled('f-dark', '#1b2022', .12)
    made = [ring('terrace', SLAB, [(-6, t - .36), (.75, t - .36), (1.05, t - .26), (1.16, t), (1.05, t + .26), (.7, t + .36), (-4, t + .36)], cream), ring('terrace-rail', SLAB, [(1.0, t + .36), (1.0, t + 1.45)], tinted('f-rail', (.86, .94, .96), .16, 1.0)), ring('plinth', inn, [(0, t + .3), (0, z + VILLAS - 3.9)], dark, True, False)]
    for o in made: o.parent = parent
    storey(z + VILLAS - 4, True, 1); [storey(z + VILLAS + 4 * i, True, (i * 7 + 2) % 4) for i in range(n)]
def deck_over(z, lift, plaster):
    """the deck as it stands in its own scene, with its walls up to the terrace over it"""
    with bpy.data.libraries.load(WORK + 'deck/deck-scene.blend') as (a, b): b.collections = [c for c in a.collections if c in ('floor', 'shell', 'furn', 'planting')]
    deck = [o for c in b.collections for o in c.objects]
    for o in deck[:]:          # (the bronze frame on its front is the podium's own)
        if o.get('trellis'): deck.remove(o); bpy.data.objects.remove(o)
        else: link(o, 'film')
    bpy.context.view_layer.update(); print('deck pieces', len(deck), 'carried', carried(deck, 2.6, TERRACE - .37, plaster, z, lift))
    for o in deck:
        if not o.parent: o.location.z += z; o.parent = lift
def build(fl, put, storey, lift):
    plaster = principled('f-plaster', '#d3cabb', .9)
    if fl == 'deck': print('carried', carried(list(bpy.data.objects), 2.6, TERRACE - .37, plaster, 0, lift)); base(0, storey, lift, 19); front(0, None, foot=-DECK)
    elif fl in FP.HEIGHT:
        h = FP.HEIGHT[fl]; print('carried', carried(list(bpy.data.objects), 2.9, min(q for q in RINGS if q > h) - h - .3, plaster, 0, lift, noise_bump(principled('f-grid', '#211d19', .45, .25), 7, .12, .01))); deck_over(DECK - h, lift, plaster); base(DECK - h, storey, lift, 19); opened(h, lift)
    else:
        print('carried', carried(list(bpy.data.objects), 2.9, RINGS[-1] - .3, plaster, 0, lift)); deck_over(DECK, lift, plaster); base(DECK, storey, lift, 19); side, line = front(DECK, lift); lid = flat('under', [line + side[1:-1][::-1]], RINGS[-1] - .1, plaster, 'film'); lid.parent = lift
