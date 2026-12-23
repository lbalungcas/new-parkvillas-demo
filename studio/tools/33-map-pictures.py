"""The floor plans as the small map in a 360 shows them (src/ui/PlanMap.tsx): each floor early in the afternoon, cut to the part that
has to stay in sight (`safe` in src/data/floors.ts), a little darker, so that the place one stands at and the way one looks stand out.
   python -I 33-map-pictures.py        after 21-plan-pictures.py; writes public/media/plan/<floor>/map.webp (large) and map-s.webp"""
import os, re
import numpy as np
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); STEP = 8
for floor, safe in re.findall(r"id: '(\w+)'.*?safe: \[([\d, ]+)\]", open(ROOT + '/src/data/floors.ts', encoding='utf8').read()):
    d = f'{ROOT}/public/media/plan/{floor}/'; im = Image.open(f'{d}l-{STEP:02d}.webp').convert('RGB'); k = im.width / 1920
    im = im.crop([round(int(v) * k) for v in safe.split(',')]); im = Image.fromarray((np.asarray(im) * .92).round().astype('uint8'))
    for name, longest, q in (('map', 1520, 82), ('map-s', 560, 86)):
        z = longest / max(im.size); im.resize((round(im.width * z), round(im.height * z)), Image.LANCZOS).save(f'{d}{name}.webp', quality=q, method=6)
        print(floor, name, os.path.getsize(f'{d}{name}.webp') // 1024, 'KB', end='   ')
    print()
