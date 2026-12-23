"""The plan pictures of the app: 24 steps from 12:20 PM to 6:45 PM, each large (2880 wide) and small (1440), mixed from the
light layers of 10-passes.py with the picture curve of 11-grade.py.
   python -I 21-plan-pictures.py <project> <villa|deck|ground|lounge|rooms|spa> [workers]      about 1 minute a floor with 4 workers
   python -I 21-plan-pictures.py <project> films      what the films need of it: the light of their two hours, and the deck as it lies far below a villa"""
import sys, os, importlib.util, time, json
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); spec = importlib.util.spec_from_file_location('grade', HERE + '/11-grade.py'); G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
import numpy as np, cv2
from PIL import Image
MINI = {'lounge': (330, 72, 1912, 962), 'rooms': (330, 72, 1912, 962), 'spa': (199, 72, 1920, 1040)}      # the part on the card beside the tower: the levels 1 to 3 closer up
STEPS = 24; HOUR = lambda k: 12 + 20 / 60 + k * (6 + 25 / 60) / (STEPS - 1)
CITY = dict(villa='final-villa', deck='final-deck', lounge='final-podium', rooms='final-podium', spa='final-podium')
def layers(d, hour, town=False):
    """linear light at this hour from only the layers it needs; town: the streets below, whose walls are not cut"""
    L = G.light(hour); L = L['town'] if town else L; k = L.get('dusk', 0)
    def of(n): a = G.read(f'{d}/{n}.exr') if k < 1 else 0; return a * (1 - k) + G.read(f'{d}/{n}-dusk.exr') * k if k else a
    s = of('sky'); x = s[..., :3] * L['sky'] + of('west')[..., :3] * L['west'] + G.read(d + '/lamps.exr')[..., :3] * L['lamps']
    if L['e'] > -.6:
        q = sorted((abs(float(f[4:-4]) - hour), f) for f in os.listdir(d) if f.startswith('sun-'))[0][1]; x += G.read(d + '/' + q)[..., :3] * L['sun']
    return x, s[..., 3:4], L
def picture(a):
    root, floor, k = a; cv2.setNumThreads(2); h = HOUR(k); w = f'{root}/studio/work/'; x, al, L = layers(w + floor + '/final', h); H, W = x.shape[:2]
    if floor in CITY and os.path.isdir(w + 'city/' + CITY[floor]):
        b, ba, _ = layers(w + 'city/' + CITY[floor], h, True); b = G.below(b + (1 - ba) * G.backdrop(L, *b.shape[:2]), L); b = cv2.resize(b, (W, H), interpolation=cv2.INTER_CUBIC)
    else: b = G.backdrop(L, H, W)
    im = Image.fromarray(G.finish(np.maximum(x + b * (1 - al), 0), L)); o = f'{root}/public/media/plan/{floor}/'
    im.save(f'{o}l-{k:02d}.webp', quality=84, method=4); s = im.resize((1440, 810), Image.LANCZOS); s.save(f'{o}s-{k:02d}.webp', quality=78, method=4)
    if k == STEPS - 1: z = im.width / 1920; im.resize((640, 360), Image.LANCZOS, box=[v * z for v in MINI.get(floor, (0, 0, 1920, 1080))]).save(f'{o}mini.webp', quality=82, method=5)
    return k
def films(root):
    w, o = f'{root}/studio/work/', {}; plain = lambda v: {k: plain(q) for k, q in v.items()} if isinstance(v, dict) else [float(q) for q in v] if hasattr(v, '__len__') else float(v); os.makedirs(w + 'film', exist_ok=True)
    for n, h in (('dusk', 18.75), ('day', 15.75)):
        o[n] = dict(plain(G.light(h)), az=G.solar(h)[1]); x, a, _ = layers(w + 'deck/final', h); q = np.dstack([x / np.maximum(a, 1e-3), a]).astype(np.float32); q[..., :3] *= a > 0
        cv2.imwrite(f'{w}film/deck-{n}.exr', cv2.cvtColor(cv2.resize(q, (1440, 810), interpolation=cv2.INTER_AREA), cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_EXR_TYPE, cv2.IMWRITE_EXR_TYPE_HALF])
    json.dump(o, open(w + 'film/light.json', 'w'), indent=1); print('light.json, deck-dusk.exr, deck-day.exr')
if __name__ == '__main__':
    if sys.argv[2] == 'films': films(sys.argv[1]); sys.exit()
    root, floor = sys.argv[1:3]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 4; os.makedirs(f'{root}/public/media/plan/{floor}', exist_ok=True); t = time.time()
    with ProcessPoolExecutor(n) as p: ks = list(p.map(picture, [(root, floor, k) for k in range(STEPS)]))
    d = f'{root}/public/media/plan/{floor}/'; z = {q: sum(os.path.getsize(d + f) for f in os.listdir(d) if f.startswith(q)) / 1e6 for q in 'ls'}; print(floor, len(ks), 'steps in', round(time.time() - t), 's; large', round(z['l'], 1), 'MB, small', round(z['s'], 1), 'MB')
