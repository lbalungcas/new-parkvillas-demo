"""The 360s of the three podium floors and the juice bar as the app fetches them: the renders themselves, at their full 8192 x 4096 and in two smaller copies
that are shown first.   python -I 34-panoramas.py <folder with the renders> [workers]
Which render is which, where it was taken and which way it lies on the plan (up: the plan direction its left edge looks in, clockwise from the top; h: the
lens's height) stands in podium-cams.json. The other floors' 360s come from the showcase's store (PANOS in src/config.ts)."""
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + '/../../public/media/pano/'
def one(a):
    src, name = a; im = Image.open(src).convert('RGB'); assert im.size == (8192, 4096), (src, im.size); n = []
    for w, q, k in ((8192, 84, '8k'), (4096, 85, '4k'), (1024, 82, '1k')):
        f = f'{OUT}{name}-{k}.jpg'; (im if w == 8192 else im.resize((w, w // 2), Image.LANCZOS)).save(f, quality=q, subsampling='4:2:0', progressive=True, optimize=True); n.append(os.path.getsize(f))
    return name, n
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); t = time.time(); jobs = [(sys.argv[1] + '/' + c['from'], c['pano']) for v in json.load(open(HERE + '/podium-cams.json')).values() for c in v]
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 5) as p: R = list(p.map(one, jobs))
    print(len(R), 'panoramas in', round(time.time() - t), 's;', *(f'{k} {sum(n[i] for _, n in R) / 1e6:.0f} MB' for i, k in enumerate(('8k', '4k', '1k'))), '; largest', max(R, key=lambda r: r[1][0]))
