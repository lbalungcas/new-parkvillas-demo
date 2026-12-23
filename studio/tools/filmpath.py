"""The camera of the films, used by the renderer and by the picture mixer alike. Metres, the open floor at z = 0.
A film starts on the tower picture itself, from exactly where that was taken: camera-official.json, solved from its 49 slab lines and the floor plan
by 47-tower-camera.py. k film pixels go to one of the picture's; q is the point at the middle, for the ground's upright film a higher one: it would
reach below the picture otherwise. It ends straight above the floor, exactly where the plan picture was taken from."""
import math, json, os
from pvpaths import WORK
from podiumplan import HEIGHT          # the podium's own floors above the street: lounge, rooms, spa
FLOORS = dict(villa=dict(k=3.2, q=(0, 0, 1.6), ppm=35, c=(0, 0), rise=0.0, n=2.6, lift=(215, 2.05), secs=1.5),
    deck=dict(k=3.0, q=(-4, -1, 1.5), tall=(-4, -1, 2.9), ppm=1920 / 77.5, c=(6.2, .5), rise=.10, n=2.9, lift=(420, 2.1), secs=1.6),
    ground=dict(k=3.0, q=(-10, -3, 3), tall=(-10, -3, 35), ppm=30, c=(-6.4, .2), rise=.10, n=2.9, lift=(420, 2.1), secs=1.6),
    **{f: dict(k=3.0, q=(-10, -2, 2), tall=(-10, -2, 33 - h), ppm=28, c=(-15, .3), rise=.10, n=2.9, lift=(420, 2.1), secs=1.6) for f, h in HEIGHT.items()})
# the floors' heights above the street, read off the picture: storeys of 4 m; the middle of the slab's white edge is .15 under the floor that lies on it
DECK, storey = 26.9, lambda n: 38.63 + 4 * (n - 6)
# Picked much higher or lower, the tower is seen from another angle, so there are villa films that start from storeys 12, 20, 29 and 46 as well as
# from 38 ('villa20'). From JOIN on their way is the same for all: the one that ROUTE would take from storey 38
JOIN, ROUTE = .46, dict(cam='camera.json', z=156)
def split(name): b = name.rstrip('0123456789'); return b, int(name[len(b):] or 38)
smooth = lambda t: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, t)))
dot = lambda a, b: sum(p * q for p, q in zip(a, b)); mixv = lambda a, b, t: tuple(p + (q - p) * t for p, q in zip(a, b))
def axes(th, ps):
    """looking th down from the horizon, heading ps: right, up, forward"""
    c, s, C, S = math.cos(th), math.sin(th), math.cos(ps), math.sin(ps); return (S, -C, 0), (s * C, s * S, c), (c * C, c * S, -s)
class Film:
    def __init__(s, floor, tall):
        s.base, s.n = split(floor); F = s.F = FLOORS[s.base]; s.floor, s.tall = floor, tall; s.W, s.H = (1080, 1920) if tall else (1920, 1080); s.z = dict(deck=DECK, ground=0, **HEIGHT).get(s.base, storey(s.n)); s.dz = 4 * (38 - s.n) if s.base == 'villa' else 0
        s.Q0 = F.get('tall', F['q']) if tall else F['q']; s.Q1 = (*F['c'], 0); s.th1, s.ps1, s.s1 = math.pi / 2, 0 if tall else math.pi / 2, F['ppm']
        s.p0, s.start = s.seen('camera-official.json', s.z); s.p1 = s.seen(ROUTE['cam'], ROUTE['z'])[0] if s.base == 'villa' else s.p0; s.s0 = math.exp(s.p0['s'])
    def seen(s, cam, z):
        """how a picture's camera looks at the open floor, z metres above the street: distance (log), looking down, heading, how far Q0 is off its middle, scale (log), its pixels' shape; and Q0's place in the picture"""
        c = json.load(open(WORK + 'tower/' + cam)); d = (s.Q0[0] + c['D'] * math.cos(c['az']), s.Q0[1] + c['D'] * math.sin(c['az']), s.Q0[2] + z - c['h']); r0 = math.sqrt(dot(d, d)); th, ps = math.asin(-d[2] / r0), math.atan2(d[1], d[0]); r, u, f = axes(-c['pitch'], c['yaw']); dep = dot(d, f)
        return dict(r=math.log(r0), th=th, ps=ps, dth=-c['pitch'] - th, dps=c['yaw'] - ps, s=math.log(c['f'] * s.F['k'] / dep), a=c['a']), dict(x=round(c['w'] / 2 + c['f'] * dot(d, r) / dep, 2), y=round(c['h_px'] / 2 - c['a'] * c['f'] * dot(d, u) / dep, 2), k=s.F['k'])
    def lift(s, t): a, p = s.F['lift']; return a * t ** p * (1.45 if s.tall else 1)
    def at(s, t):
        F = s.F; j = 1 - smooth(t / JOIN); p = {k: v + (s.p0[k] - v) * j for k, v in s.p1.items()}; e = smooth((t - F['rise']) / (1 - F['rise'])); w = 1 - smooth(t / .62); Q = mixv(s.Q0, s.Q1, smooth(t / .9)); r = math.exp(p['r'] + (math.log(62) - p['r']) * smooth(t * .5 + .5 * e)) if t < 1 else 62; th = p['th'] + (s.th1 - p['th']) * e; ps = p['ps'] + (s.ps1 - p['ps']) * smooth(t / .94)
        _, _, f = axes(th, ps); C = tuple(q - r * v for q, v in zip(Q, f)); tc, pc = th + w * p['dth'], ps + w * p['dps']; R, U, Fw = axes(tc, pc); d = [q - p for p, q in zip(C, Q)]; dep = dot(d, Fw); fx = math.exp(p['s'] + (math.log(s.s1) - p['s']) * (1 - (1 - t) ** F['n'])) * dep; a = 1 + (p['a'] - 1) * w
        return dict(C=C, R=R, U=U, F=Fw, f=fx, sx=fx * dot(d, R) / dep / s.W, sy=fx * dot(d, U) / dep / s.W, a=a, w=w, e=e)
    def project(s, c, p):
        d = [q - o for o, q in zip(c['C'], p)]; z = dot(d, c['F'])
        return None if z <= .1 else (s.W / 2 + c['f'] * dot(d, c['R']) / z - c['sx'] * s.W, s.H / 2 - c['a'] * (c['f'] * dot(d, c['U']) / z - c['sy'] * s.W))
class Plate(Film):
    """a floor lowered into the picture from above its top edge, its front edge leaning towards the eye, until it lies where its plan picture shows it.
    Told as the camera's place seen from the floor, so the floor itself stays put."""
    secs = .8
    def __init__(s, floor, tall):
        Film.__init__(s, floor, tall); s.half = dict(villa=(20.6, 11.6), deck=(39.5, 21), ground=(40, 24)).get(floor, (17.5, 18.2))[0 if tall else 1]; s.c = Film.at(s, 1)
    def lift(s, t): return 0
    def at(s, t):
        e = 1 - (1 - min(1, t)) ** 2.7; b = 1 - (1 - min(1, t)) ** 2.1; c = s.c; th = math.radians(34) * (1 - b); dz = 21 * (1 - e); far = s.H / 2 / c['f'] * 62; du = ((far + s.half) * 1.06) * (1 - e); R, U, Z = c['R'], c['U'], (0, 0, 1)
        turn = lambda v: tuple(dot(v, R) * R[k] + (dot(v, U) * math.cos(th) - dot(v, Z) * math.sin(th)) * U[k] + (dot(v, U) * math.sin(th) + dot(v, Z) * math.cos(th)) * Z[k] for k in range(3))
        d = turn(tuple(-du * U[k] + (62 - dz) * Z[k] for k in range(3))); return dict(C=tuple(s.Q1[k] + d[k] for k in range(3)), R=turn(R), U=turn(U), F=turn(c['F']), f=c['f'], sx=0, sy=0, a=1, w=0, e=e)
