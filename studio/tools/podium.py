"""What the three podium floors have in common: the glass front with the bronze ring before it, core and lifts, the closed roofs, furniture that stands in
more than one room, and how their lamps are set. Used by 18-lounge-scene.py, 18-rooms-scene.py and 18-spa-scene.py; all measures in metres."""
import bpy, os, sys, json, math, random
from pvlib import *; from pvplants import plant, scatter; import podiumplan as K
W = WORK + 'podium/'; TEX = APP + 'public/tex/'; CUT = K.CUT; FL, SH, FU, LA = 'floor', 'shell', 'furn', 'lamps'; GOLD, SOFT = (1, .66, .34), (1, .77, .66); rnd = random.Random(7)
def rot(a): return math.cos(math.radians(a)), math.sin(math.radians(a))
def at(x, y, ang): c, s = rot(ang); return lambda u, v: (x + u * c - v * s, y + u * s + v * c)          # u ahead, v to the left of something that faces ang (0 = east, 90 = up the page)
def rounded(p, n=2, closed=False):
    """corners cut off n times: a drawn line becomes a smooth one"""
    for _ in range(n): z = list(zip(p, p[1:] + (p[:1] if closed else []))); q = [v for a, b in z for v in ((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75))]; p = q if closed else [p[0]] + q + [p[-1]]
    return p
def lobes(parts, n=72, far=1.0):
    """the outline of circles (x, y, r) that run into each other, seen from their middle"""
    k = len(parts); cx, cy = sum(p[0] for p in parts) / k, sum(p[1] for p in parts) / k; o = []
    for i in range(n):
        c, s = rot(360 * i / n); best = 0
        for x, y, r in parts:
            dx, dy = x - cx, y - cy; b = dx * c + dy * s; q = r * r - dx * dx - dy * dy + b * b
            if q >= 0: best = max(best, b + math.sqrt(q))
        o.append((cx + c * best * far, cy + s * best * far))
    return o
# --- materials
def laid(name, file, size, turn=0, rough=.5, bump=.1, tint=None, sat=1.0, gain=1.0, spec=.35, path=None, mirror=True):
    """a floor picture repeated every size metres over the world, turned by turn degrees"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec; N, L = t.nodes.new, t.links.new
    g = N('ShaderNodeNewGeometry'); mp = N('ShaderNodeMapping'); mp.vector_type = 'TEXTURE'; mp.inputs['Rotation'].default_value = (0, 0, math.radians(turn)); mp.inputs['Scale'].default_value = (size, size, 1); L(g.outputs['Position'], mp.inputs[0]); i = N('ShaderNodeTexImage'); i.image = bpy.data.images.load(path or TEX + file, check_existing=True); i.interpolation = 'Cubic'; i.extension = 'MIRROR' if mirror == 2 else 'REPEAT'; L(mp.outputs[0], i.inputs[0]); out = i.outputs['Color']
    if gain != 1 or sat != 1: h = N('ShaderNodeHueSaturation'); h.inputs['Value'].default_value = gain; h.inputs['Saturation'].default_value = sat; L(out, h.inputs['Color']); out = h.outputs['Color']
    if tint: x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; L(out, x.inputs[6]); x.inputs[7].default_value = (*tint, 1); out = x.outputs[2]
    L(out, b.inputs['Base Color'])
    if bump: u = N('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .004; L(i.outputs['Color'], u.inputs['Height']); L(u.outputs[0], b.inputs['Normal'])
    return m
def fabric(name, col, scale=150, k=.4, rough=.95): return noise_bump(principled(name, col, rough), scale, k, .003)
def glassy(name, tint=(.9, .93, .92), mirror=.08, rough=.02):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; tr = t.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tint, 1); mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = mirror; t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(b.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], t.nodes['Material Output'].inputs['Surface']); return m
class Mats: pass
m = Mats()
def materials():
    m.cap = noise_bump(principled('w-cap', '#a8a196', .85), 30, .1, .004); m.bronze = noise_bump(principled('p-bronze', '#3a2f27', .42, .35), 30, .08, .003); m.ringcap = noise_bump(principled('p-ringcap', '#6a5a4c', .6, .15), 30, .06, .003); m.black = principled('p-black', '#1d1b1a', .45); m.plaster = noise_bump(principled('p-plaster', '#d3cabb', .9), 14, .15, .006); m.dark = principled('p-dark', '#141416', .8); m.conc = noise_bump(principled('p-conc', '#6e6a64', .9), 12, .2, .004); m.steel = principled('p-steel', '#77726a', .35, .8); m.lift = principled('p-lift', '#3a3836', .5, .5); m.glass = glassy('p-glass'); m.rail = glassy('p-railglass', (.88, .94, .94), .10); m.white = principled('p-white', '#ece9e2', .45); m.brass = principled('p-brass', '#a98752', .32, .9)
    m.led = glow(principled('g-led', '#efe3cf', .6), (1, .74, .44), 7); m.shine = glow(principled('g-shine', '#fff1da', .4), (1, .72, .42), 10); m.soil = noise_bump(principled('p-soil', '#2c2119', 1), 20, .8, .03); m.pot = noise_bump(principled('p-pot', '#8f928f', .8), 18, .25, .004); m.paper = principled('p-paper', '#e4dfd4', .8); m.moss = principled('p-moss', '#4d5a24', .95)
    m.panel = uv_image('p-panel', TEX + 'wood_ash.jpg', .5, 1.5, TEX + 'wood_ash_n.jpg', .3, .84, .5); m.smoked = uv_image('p-smoked', TEX + 'wood_smoked.jpg', .5, 1.2, TEX + 'wood_smoked_n.jpg', .3, .62, .7); m.walnut = uv_image('p-walnut', TEX + 'wood_walnut.jpg', .45, 1.0, TEX + 'wood_walnut_n.jpg', .3, 1.0, .7); m.ebony = uv_image('p-ebony', TEX + 'wood_ebony.jpg', .42, 1.0, TEX + 'wood_ebony_n.jpg', .3, 1.3); return m
# --- the outside of the building at this floor
def horse(a, b): return a + b[::-1]
def outside(terrace=None, below=()):
    """the ring's band at floor height with its posts cut open, the glass rail on it, the glass front of the rooms"""
    R, Q = rounded(K.RING), rounded(K.PARAPET); extrude('ring', horse(R, Q), [], -.77, .17, m.bronze, m.bronze, SH)
    for x, y in K.POSTS: extrude('fin', polar(x, y, .43, 8), [], .17, CUT, m.bronze, m.ringcap, SH)
    for x, y, a in K.STONES: p = at(x, y, a); extrude('fin', [p(u, v) for u, v in ((.5, -.33), (.5, .33), (-.32, .33), (-.55, 0), (-.32, -.33))], [], .17, CUT, m.bronze, m.ringcap, SH)
    q = moved(Q, -.10); mesh_obj('rail', [(*p, z) for p in q for z in (.02, 1.16)], [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(len(q) - 1)], m.rail, SH); tube('railtop', [(*p, 1.17) for p in q], .022, m.steel, SH, smooth=False)
    if terrace: flat('terrace', [horse(Q, K.GLASS)], 0, terrace, FL, .02)
def lower(dz, rings=()):
    """what one sees down there between the glass and the ring: the terrace of Level 1 (dz metres below), the posts that run down to it, the rings between"""
    with bpy.data.libraries.load(WORK + 'lounge/lounge-scene.blend') as (a, b): b.collections = ['terrace']
    c = b.collections[0]
    for o in list(c.objects): o.location.z -= dz; coll(LA if o.type == 'LIGHT' else 'below').objects.link(o)
    bpy.data.collections.remove(c); R, Q = rounded(K.RING), rounded(K.PARAPET)
    for z in rings: extrude('ring', horse(R, Q), [], z - .77, z + .17, m.bronze, m.bronze, 'below')
    for x, y in K.POSTS: extrude('post', polar(x, y, .43, 8), [], -dz, -.77, m.bronze, m.bronze, 'below')
    for x, y, a in K.STONES: p = at(x, y, a); extrude('post', [p(u, v) for u, v in ((.5, -.33), (.5, .33), (-.32, .33), (-.55, 0), (-.32, -.33))], [], -dz, -.77, m.bronze, m.bronze, 'below')
def terraced(x, y, r, gap=.12):
    """the nearest place on the terrace where something of radius r stands clear of the rail and of the glass"""
    Q = rounded(K.PARAPET); area = horse(Q, K.GLASS)
    for _ in range(6):
        for line, d in ((Q, r + gap), (K.GLASS, r + .08)):
            best = None
            for a, b in zip(line, line[1:]):
                L = math.dist(a, b) ** 2 or 1e-9; u = min(1, max(0, ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / L)); p = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u); e = math.dist(p, (x, y))
                if best is None or e < best[0]: best = (e, p)
            e, p = best; out = not inside((x, y), area)
            if (e < d or out) and e > 1e-6: k = (-d if out and e < 1.2 else d) / e; x, y = p[0] + (x - p[0]) * k, p[1] + (y - p[1]) * k
    return x, y
def moved(line, d):
    """a line set off sideways by d, to its right as it runs"""
    o = []; n = len(line)
    for i, (x, y) in enumerate(line): a, b = line[max(i - 1, 0)], line[min(i + 1, n - 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; k = math.hypot(dx, dy) or 1; o.append((x + dy / k * d, y - dx / k * d))
    return o
def front(skip=(), sill=.06, g=None):
    """the glass front: dark frames at every joint, a rail at the foot, at hip height and on top; skip: the bays without a pane"""
    P = K.GLASS
    for i, (a, b) in enumerate(zip(P, P[1:])):
        L = math.dist(a, b); an = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        box('bar', *c, L, .07, CUT - .06, CUT, an, m.bronze, SH, px=False)
        if i in skip: continue
        box('bar', *c, L, .10, 0, sill, an, m.bronze, SH, px=False); box('bar', *c, L, .06, 1.02, 1.08, an, m.bronze, SH, px=False); box('bar', *c, L, .012, sill, CUT - .06, an, g or m.glass, SH, px=False)
    for i, p in enumerate(P[1:-1], 1): a, b = P[i - 1], P[i + 1]; box('bar', *p, .07, .17, 0, CUT, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), m.bronze, SH, px=False)
def leaf(x, y, ang, w=1.0, mat=None, h=None, name='door', t=.05): p = at(x, y, ang); c = p(w / 2, 0); return box(name, *c, w, t, .02, h or CUT - .06, ang, mat or m.panel, SH, px=False)          # a door leaf hung at x, y and standing open towards ang
def glassleaf(x, y, ang, w=1.2):
    p = at(x, y, ang); box('bar', *p(w / 2, 0), w, .012, .1, CUT - .1, ang, m.glass, SH, px=False)
    for u in (.03, w - .03): box('bar', *p(u, 0), .06, .06, .02, CUT - .04, ang, m.bronze, SH, px=False)
    for z in (.02, CUT - .1): box('bar', *p(w / 2, 0), w, .05, z, z + .07, ang, m.bronze, SH, px=False)
def shell(floor, side, corridor, cside=None, lid=True):
    """the walls of this floor, the core with its lifts, everything closed under a plain roof"""
    J = json.load(open(W + 'plans.json')); D = J[floor]; q = json.load(open(W + 'lid.json')); roof = picture('p-lid', f'{W}lid-{floor}.jpg', q['x0'], q['y1'], q['w'], q['h'], .9, gain=.25)
    [extrude('wall', o, hs, 0, CUT, side, m.cap, SH) for o, hs in D['walls']]; [extrude('core', o, hs, 0, CUT, cside or side, m.cap, SH) for o, hs in J['core']]; [extrude('service', o, hs, 0, CUT + .02, m.plaster, roof, SH) for o, hs in D['mass']]
    R = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for r in K.SHAFTS: flat('void', [R(*r)], -1.5, m.dark, FL)
    for r in K.CARS: extrude('car', R(*r), [], .1, .9, m.steel, m.lift, SH)
    flat('corefloor', [R(-7.64, 1.9, -1.88, 4.65)], .006, m.conc, FL); flat('corefloor', [R(-7.64, -3.58, -1.88, -1.0)], .006, m.conc, FL); flat('corefloor', [R(-1.33, 1.75, 1.387, 5.58)], .006, m.conc, FL); flat('corefloor', [R(-1.33, -4.51, 1.387, -1.0)], .006, m.conc, FL)
    for i in range(9): box('step', -4.9 + i * .28, 3.95, .27, 1.15, .006, .006 + .16 * (9 - i), 0, m.conc, SH, px=False); box('step', -4.9 + i * .28, 2.68, .27, 1.15, .006, 1.44 + .16 * i, 0, m.conc, SH, px=False)          # the stair in the core
    box('step', -5.6, 3.3, 1.1, 2.5, .006, 1.44, 0, m.conc, SH, px=False); flat('corridor', [R(*K.CORRIDOR)], .008, corridor, FL)
    return D
def columns(mat, r=.36):
    for x, y in K.COLUMNS: extrude('column', polar(x, y, r, 40), [], 0, CUT, mat, m.cap, SH)
# --- furniture
def arc(x, y, r, a0, a1, n=20): return [(x + r * rot(a0 + (a1 - a0) * i / n)[0], y + r * rot(a0 + (a1 - a0) * i / n)[1]) for i in range(n + 1)]
def ringpart(name, x, y, r0, r1, a0, a1, z0, z1, e, mat): return soft(name, arc(x, y, r1, a0, a1) + arc(x, y, r0, a1, a0), z0, z1, e, mat, FU, smooth=False, px=False)
def tub(x, y, ang, r=.42, mat=None, h=.72, seat=None):
    """a round armchair whose back runs into its arms"""
    c, s = rot(ang); soft('seat', polar(x + c * .06, y + s * .06, r * .80, 26), .10, .43, .07, seat or mat, FU, smooth=False, px=False); ringpart('back', x, y, r * .68, r, ang + 58, ang + 302, .08, h, .07, mat)
def taper(name, line, k, z0, z1, mat, col=FU):
    """a body that widens from k of its outline at the foot to all of it on top"""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(line, line[1:] + line[:1])) < 0: line = line[::-1]
    n = len(line); cx, cy = sum(p[0] for p in line) / n, sum(p[1] for p in line) / n; return mesh_obj(name, [(cx + (x - cx) * k, cy + (y - cy) * k, z0) for x, y in line] + [(x, y, z1) for x, y in line], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))], mat, col)
def slab(name, x0, y0, x1, y1, z0, z1, mat, r=0, col=FU, e=0): return soft(name, rrect(x0, y0, x1, y1, r or .02), z0, z1, e, mat, col, smooth=False, px=False) if e else extrude(name, rrect(x0, y0, x1, y1, r) if r else [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [], z0, z1, mat, mat, col)
def office(x, y, ang, mat):
    """a desk chair on its star foot"""
    p = at(x, y, ang); soft('oseat', [p(u, v) for u, v in ((.25, .23), (-.2, .23), (-.24, 0), (-.2, -.23), (.25, -.23), (.28, 0))], .43, .51, .035, mat, FU, px=False); soft('oback', [p(u, v) for u, v in ((-.24, .22), (-.29, .22), (-.33, 0), (-.29, -.22), (-.24, -.22), (-.27, 0))], .56, 1.12, .02, mat, FU, px=False)
    for v in (-.29, .29): tube('oarm', [(*p(-.15, v), .66), (*p(.13, v), .66)], .022, mat, FU, smooth=False)
    for k in range(5): q = at(x, y, ang + 72 * k); tube('ofoot', [(*q(0, 0), .12), (*q(.30, 0), .05)], .018, m.black, FU, smooth=False)
def seat(x, y, ang, mat, legs, w=.46, back=.80):
    """a plain upholstered chair"""
    p = at(x, y, ang); soft('chseat', [p(u, v) for u, v in ((.24, w / 2 - .02), (-.2, w / 2 - .03), (-.2, .03 - w / 2), (.24, .02 - w / 2))], .38, .47, .03, mat, FU, px=False); ringpart('chback', *p(.04, 0), .25, .30, ang + 112, ang + 248, .44, back, .025, mat)
    for u, v in ((.2, .18), (.2, -.18), (-.19, .17), (-.19, -.17)): box('chleg', *p(u, v), .035, .035, 0, .4, ang, legs, FU, px=False)
def round_table(x, y, r, h, top, leg=None, lr=None, t=.03, f=0.0): soft('table', polar(x, y, r, 48), f + h - t, f + h, min(.012, t / 3), top, FU, smooth=False, px=False); extrude('leg', polar(x, y, lr or r * .45, 24), [], f, f + h - t, leg or top, leg or top, FU)
def pebble(name, parts, z0, z1, e, mat, far=1.0): return soft(name, lobes(parts, 72, far), z0, z1, e, mat, FU, smooth=False, px=False)
def pot(x, y, r, h, kind='phil', size=.5, mat=None, z=0, up=.0):
    """a round planter, a little wider above its foot, with what grows in it"""
    V, F = [], []; prof = ((.62, 0), (.86, .10), (1, .42), (.96, .75), (.88, .97), (.90, 1), (.80, 1), (.78, .88), (0, .88)); n = 28
    for k, t in prof: V += [(x + r * k * math.cos(6.28318 * i / n), y + r * k * math.sin(6.28318 * i / n), z + h * t) for i in range(n)]
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)]; I = [1 if f[0] >= n * 7 else 0 for f in F]; mesh_obj('pot', V, F, [mat or m.pot, m.soil], FU, I, smooth=True)
    for k in ([kind] if isinstance(kind, str) else kind): plant(k, x, y, z + h * .86 + up, size, 'planting', rnd)
def shrub(x, y, r, z=.35, n=5):
    """a leafy bush of radius r: small crowns close together"""
    for i in range(n): a = 6.28 * i / n + rnd.random(); d = r * (.45 if i else 0); plant('tree', x + d * math.cos(a), y + d * math.sin(a), z + rnd.uniform(-.05, .12) + (.12 if not i else 0), r * rnd.uniform(.55, .72), 'planting', rnd)
def moss(x, y, z, r=.17): extrude('bowl', polar(x, y, r, 28), [], z, z + .045, m.black, m.black, FU); o = plant('hedge', x, y, z + .02, 1, FU, rnd, ang=0); o.scale = (r * 1.45, r * 1.45, .10)
def book(x, y, z, ang, w=.24, d=.32, h=.03, mat=None): return box('book', x, y, w, d, z, z + h, ang, mat or m.paper, FU, px=False)
def vase(x, y, z, r=.05, h=.2, mat=None): return extrude('vase', polar(x, y, r, 16), [], z, z + h, mat or m.white, mat or m.white, FU)
def bed(x, y, ang, w, l, mat, sheet, h=.62): p = at(x, y, ang); soft('bed', [p(u, v) for u, v in ((-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2))], .12, h, .05, mat, FU, smooth=False, px=False); return p
def pan(x, y, ang, mat=None): p = at(x, y, ang); soft('wc', [p(u, v) for u, v in ((.27, .09), (.17, .17), (-.24, .17), (-.24, -.17), (.17, -.17), (.27, -.09))], .06, .42, .04, mat or m.white, FU, px=False)
def basin(x, y, r=.18, z=.86, mat=None, k=1.0, ang=0): extrude('bowl', ellipse(x, y, r * k, r, ang, 28), [], z, z + .10, mat or m.white, mat or m.white, FU); extrude('bowl-in', ellipse(x, y, r * k * .8, r * .8, ang, 28), [], z + .1, z + .102, m.steel, mat or m.white, FU)
def pane(a, b, z0=.02, z1=2.1, g=None, frame=True):
    """a glass partition from a to b"""
    L = math.dist(a, b); an = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); box('bar', *c, L, .014, z0, z1, an, g or m.glass, SH, px=False)
    if frame: box('bar', *c, L, .035, z1, z1 + .035, an, m.bronze, SH, px=False); box('bar', *c, L, .035, 0, z0 + .02, an, m.bronze, SH, px=False)
def sheer(line, z0=.03, z1=None, mat=None, wave=.035, step=.11):
    """a drawn curtain: a thin sheet in folds along a line"""
    L = [0]; [L.append(L[-1] + math.dist(a, b)) for a, b in zip(line, line[1:])]; n = max(2, int(L[-1] / step * 2)); q = []
    for i in range(n + 1): d = L[-1] * i / n; k = min(max(j for j in range(len(L)) if L[j] <= d + 1e-9), len(line) - 2); u = (d - L[k]) / max(L[k + 1] - L[k], 1e-9); a, b = line[k], line[k + 1]; dx, dy = b[0] - a[0], b[1] - a[1]; e = math.hypot(dx, dy) or 1; w = wave * math.sin(math.pi * d / step); q.append((a[0] + dx * u + dy / e * w, a[1] + dy * u - dx / e * w))
    z1 = z1 or CUT - .03; mesh_obj('curtain', [(*p, z) for p in q for z in (z0, z1)], [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(len(q) - 1)], mat, SH, smooth=True); tube('curtaintop', [(*p, z1) for p in q[::2]], .012, mat, SH, smooth=False)
# --- lamps, by the kinds 16-evening.py knows: 54 and 158 degrees = rooms, 66 = walls washed from above
def lamps(poly, step=1.6, p=1.0, edge=.55, z=None, f=1.0):
    """downlights over a room, evenly, none closer than edge to its walls, each with a wide soft companion"""
    xs, ys = [q[0] for q in poly], [q[1] for q in poly]; nx, ny = max(1, round((max(xs) - min(xs) - 2 * edge) / step)), max(1, round((max(ys) - min(ys) - 2 * edge) / step)); z = z or CUT - .05; n = 0
    def far(x, y): return min(abs((b[0] - a[0]) * (a[1] - y) - (a[0] - x) * (b[1] - a[1])) / max(math.dist(a, b), 1e-6) if 0 <= ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / max(math.dist(a, b) ** 2, 1e-9) <= 1 else min(math.dist((x, y), a), math.dist((x, y), b)) for a, b in zip(poly, poly[1:] + poly[:1]))
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = min(xs) + edge + (max(xs) - min(xs) - 2 * edge) * i / nx, min(ys) + edge + (max(ys) - min(ys) - 2 * edge) * j / ny
            if inside((x, y), poly) and far(x, y) > edge * .8: spot(x, y, z, 80 * p, 54, LA, GOLD, .75); spot(x, y, z + .01, 15 * p * f, 158, LA, SOFT, 1, .3); n += 1
    return n
def wash(line, step=1.3, off=.22, p=1.0, z=None):
    """light down a wall: lamps off its face, to the right of the line as it runs"""
    q = moved(line, off); L = [0]; [L.append(L[-1] + math.dist(a, b)) for a, b in zip(q, q[1:])]; n = max(1, round(L[-1] / step))
    for i in range(n): d = L[-1] * (i + .5) / n; k = max(j for j in range(len(L) - 1) if L[j] <= d); u = (d - L[k]) / (L[k + 1] - L[k]); spot(q[k][0] + (q[k + 1][0] - q[k][0]) * u, q[k][1] + (q[k + 1][1] - q[k][1]) * u, z or CUT - .05, 74 * p, 66, LA, GOLD, .5)
def strip(line, z, r=.012, closed=False): return tube('led', [(*p, z) for p in line], r, m.led, FL, closed, False)
def roofs():
    """a soft light on the closed parts, or they would be black holes in the evening"""
    for x in (-15, -9, -3, 3, 9, 15, 21):
        for y in (16, 10.5, -8.5, -14): spot(x, y, 8, 95, 132, LA, (1, .70, .50), 1, .6)
    for x, y in ((13, 4.5), (13, -2.5), (19, 4.5), (19, -2.5), (-13, 4.6)): spot(x, y, 8, 95, 132, LA, (1, .70, .50), 1, .6)
def start(): bpy.ops.wm.read_factory_settings(use_empty=True); [coll(c) for c in (FL, SH, FU, 'planting', LA)]; return materials()
def save(floor): sc = bpy.context.scene; sc['view'] = json.dumps(K.VIEW); os.makedirs(WORK + floor, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}{floor}/{floor}-scene.blend'); print('saved', floor, '; lights', len(coll(LA).objects), 'objects', len(bpy.data.objects))
