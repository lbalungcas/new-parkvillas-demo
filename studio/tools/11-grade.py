"""Mix the light layers of 10-passes.py into pictures of any hour, with a film-like (AgX) picture curve.
   python -I 11-grade.py <layers folder> <out folder> <name> <hours,comma separated> [width] [--bg picture-folder]"""
import os, sys, math, json; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import numpy as np, cv2
def solar(hour, doy=51):
    """height and direction of the sun over Makati on 20 February, in degrees"""
    g = 2 * math.pi / 365 * (doy - 1 + (hour - 12) / 24); eq = 229.18 * (.000075 + .001868 * math.cos(g) - .032077 * math.sin(g) - .014615 * math.cos(2 * g) - .040849 * math.sin(2 * g))
    de = .006918 - .399912 * math.cos(g) + .070257 * math.sin(g) - .006758 * math.cos(2 * g) + .000907 * math.sin(2 * g) - .002697 * math.cos(3 * g) + .00148 * math.sin(3 * g)
    ha = math.radians((hour * 60 + eq + 4 * 121.0262 - 480) / 4 - 180); la = math.radians(14.5585); el = math.pi / 2 - math.acos(max(-1, min(1, math.sin(la) * math.sin(de) + math.cos(la) * math.cos(de) * math.cos(ha))))
    return math.degrees(el), math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(de) * math.cos(la)) + math.pi)
def curve(x, ks):
    xs = [k[0] for k in ks]; return np.array([np.interp(x, xs, [k[1][c] for k in ks]) for c in range(3)], np.float32) if hasattr(ks[0][1], '__len__') else float(np.interp(x, xs, [k[1] for k in ks]))
def town(hour):
    """what shines at this hour: strengths and colours of the layers, and the exposure. e = height of the sun in degrees"""
    e = solar(hour)[0]
    return dict(e=e, sun=curve(e, [(-.6, (0, 0, 0)), (1.5, (1.1, .42, .13)), (5, (2.3, 1.18, .52)), (12, (3.3, 2.25, 1.35)), (30, (4.1, 3.45, 2.65)), (64, (4.5, 4.05, 3.4))]),
        sky=curve(e, [(-11, (.070, .079, .130)), (-9.5, (.075, .085, .142)), (-6, (.098, .112, .186)), (-2, (.19, .21, .33)), (2, (.36, .40, .52)), (10, (.60, .70, .88)), (30, (.72, .88, 1.14)), (64, (.80, .98, 1.26))]),
        west=curve(e, [(-9.5, (.010, .006, .010)), (-5, (.07, .034, .035)), (-1, (.34, .16, .11)), (3, (.42, .22, .13)), (10, (.18, .12, .08)), (30, (0, 0, 0))]),
        lamps=curve(e, [(-9.5, 1.5), (-3, 1.35), (2, .8), (8, .34), (18, .12), (30, .05)]), ev=curve(e, [(-9.5, 1.45), (-6, 1.32), (-2, .75), (2, .32), (10, .02), (30, -.12), (64, -.2)]))
def light(hour):
    """the light of the floors themselves. As the sun gets low their own lamps take over (16-evening.py), the sky over them is quieter than over the
    streets ('town' keeps the light for those), and the tops of the cut walls turn dark ('dusk', 0 to 1)"""
    L = town(hour); e = L['e']; L['town'] = dict(L); k = min(1, max(0, (5 - e) / 10)); L['dusk'] = k = k * k * (3 - 2 * k); L['power'], L['sat'] = 1.30 - .05 * k, 1.38 - .04 * k
    L['ev'] = curve(e, [(-9.5, 1.45), (-6, 1.32), (-2, .98), (2, .80), (10, .60), (18, .44), (30, .23), (64, .12)])
    if e < 30:
        L['lamps'] = curve(e, [(-9.5, 1), (-3, .97), (2, .92), (8, .82), (18, .56), (26, .2), (30, .05)])
        L['sky'] = curve(e, [(-11, (.060, .070, .108)), (-9.5, (.064, .075, .118)), (-6, (.086, .100, .158)), (-2, (.172, .192, .29)), (2, (.33, .37, .47)), (10, (.55, .64, .79)), (30, (.72, .88, 1.14))])
    return L
M = np.array([[.842479062253094, .0784335999999992, .0792237451477643], [.0423282422610123, .878468636469772, .0791661274605434], [.0423756549057051, .0784336, .879142973793104]], np.float32)
Mi = np.array([[1.19687900512017, -.0980208811401368, -.0990297440797205], [-.0528968517574562, 1.15190312990417, -.0989611768448433], [-.0529716355144438, -.0980434501171241, 1.15107367264116]], np.float32)
def agx(x, power=1.22, sat=1.28):
    v = np.clip((np.log2(np.maximum(x @ M.T, 1e-10)) + 12.47393) / 16.5, 0, 1); v2 = v * v; v4 = v2 * v2
    v = 15.5 * v4 * v2 - 40.14 * v4 * v + 31.96 * v4 - 6.868 * v2 * v + .4298 * v2 + .1191 * v - .00232; v = np.maximum(v, 0) ** power; l = (v @ np.array([.2126, .7152, .0722], np.float32))[..., None]; return np.clip((l + sat * (v - l)) @ Mi.T, 0, 1)
def film(x, L):
    """from light to picture: the exposure and the curve of this hour"""
    return agx(x * 2 ** L['ev'], L.get('power', 1.22), L.get('sat', 1.28))
def read(f): a = cv2.imread(f, cv2.IMREAD_UNCHANGED); return cv2.cvtColor(a, cv2.COLOR_BGRA2RGBA).astype(np.float32)
class Layers:
    def __init__(s, d, w=0):
        s.d = {}; s.sun = []
        for f in os.listdir(d):
            if not f.endswith('.exr'): continue
            a = read(d + '/' + f)
            if w and a.shape[1] != w: a = cv2.resize(a, (w, round(w * a.shape[0] / a.shape[1])), interpolation=cv2.INTER_AREA)
            n = f[:-4]
            if n.startswith('sun-'): s.sun.append((float(n[4:]), a[..., :3]))
            else: s.d[n] = a
        s.sun.sort(key=lambda q: q[0])
    def mix(s, hour, sun_hour=None):
        """linear light of this hour; the sun layer nearest to sun_hour is used as it is"""
        L = light(hour); k = s.d; x = k['sky'][..., :3] * L['sky']
        if 'west' in k: x = x + k['west'][..., :3] * L['west']
        if 'lamps' in k: x = x + k['lamps'][..., :3] * L['lamps']
        if L['e'] > -.6 and s.sun: x = x + min(s.sun, key=lambda q: abs(q[0] - (sun_hour or hour)))[1] * L['sun']
        return x, k['sky'][..., 3:4], L
def glare(x, k=.05):
    """the soft glow round bright lights"""
    h, w = x.shape[:2]; s = cv2.resize(x, (w // 4, h // 4), interpolation=cv2.INTER_AREA); b = np.maximum(s - 1.6, 0); b = cv2.GaussianBlur(b, (0, 0), w / 900) * .6 + cv2.GaussianBlur(b, (0, 0), w / 240) * .4; return x + cv2.resize(b, (w, h), interpolation=cv2.INTER_LINEAR) * k * 4
def finish(x, L, vig=.32, sharp=.35):
    h, w = x.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2) * .8); x = x * (1 - vig * np.clip(r - .45, 0, 1) ** 1.6)[..., None]
    o = film(glare(x), L); o = o + (o - cv2.GaussianBlur(o, (0, 0), 1.0)) * sharp; rng = np.random.default_rng(1); return np.clip(o * 255 + rng.random(o.shape[:2])[..., None] - .5, 0, 255).astype(np.uint8)
def backdrop(L, h, w):
    """plain stand-in for what lies below until the city layer is there"""
    L = L.get('town', L); c = L['sky'] * .22 + L['west'] * .1 + np.array([.004, .003, .002]); return np.broadcast_to(np.asarray(c, np.float32), (h, w, 3))
def below(b, L, blur=3.2):
    """the city far under the floor: out of focus, a little hazy (less so by day) and quieter than the floor itself"""
    day = 1 - L.get('dusk', 1); L = L.get('town', L); s = blur * b.shape[1] / 1920; b = cv2.GaussianBlur(b, (0, 0), s); h = L['sky'] * .035 + L['west'] * .02 + L['sun'] * .012; return b * (.5 + .05 * day) + h * (1 - .55 * day)
if __name__ == '__main__':
    d, out, name, hours = sys.argv[1:5]; w = int(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5].isdigit() else 0; bg = Layers(sys.argv[sys.argv.index('--bg') + 1], w) if '--bg' in sys.argv else None; K = Layers(d, w); os.makedirs(out, exist_ok=True)
    for h in [float(q) for q in hours.split(',')]:
        x, a, L = K.mix(h)
        if bg: b, ba, _ = bg.mix(h); b = below(b + (1 - ba) * backdrop(L, *x.shape[:2]), L)
        else: b = backdrop(L, *x.shape[:2])
        x = x + b * (1 - a); f = f'{out}/{name}-{h:05.2f}.jpg'; cv2.imwrite(f, cv2.cvtColor(finish(x, L), cv2.COLOR_RGB2BGR), [1, 93]); print(f, 'sun', round(L['e'], 1), 'mean', round(float(x.mean()), 3))
