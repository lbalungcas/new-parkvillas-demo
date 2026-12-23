"""The small pictures on the cards of the places whose first look was chosen here (LOOK in 30-app-data.mjs; all those of the levels 1 to 3
   and the juice bar), cut from the same exact 360s in the direction they open in. The other cards' pictures are the showcase's.
     python -I 31-card-pictures.py [<folder with the 360s>] [<floor>/<place> ...]        run after:  npm run data"""
import os, sys, json, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + '/../..'); A = sys.argv[1:]
SRC = A.pop(0) if A and os.path.isdir(A[0]) else ROOT + '/../parkvillas-3d-v0.4-project/app/public/showcase/pano'
OWN = ['living-terrace', 'dining-terrace', 'salon-terrace', 'flex', 'primary-terrace', 'bed2-bath', 'bed2-terrace', 'bed3-terrace', 'cabana', 'ledge', 'reception', 'lift-lobby']; HERE_ = ROOT + '/public/media/pano'          # (the 360s that came with the levels 1 to 4)
W, H, FOV, OVER = 480, 272, 80, 4          # drawn four times as large and scaled down
def look(im, yaw, pitch):                  # degrees into the picture from its left edge, and up from level
    h, w = im.shape[:2]; f = W * OVER / 2 / np.tan(np.radians(FOV) / 2)
    x, y = np.meshgrid(np.arange(W * OVER) - W * OVER / 2 + .5, H * OVER / 2 - np.arange(H * OVER) - .5); n = np.sqrt(x * x + y * y + f * f); p = np.radians(pitch)
    up, ahead = (y * np.cos(p) + f * np.sin(p)) / n, (f * np.cos(p) - y * np.sin(p)) / n
    lon, lat = np.degrees(np.arctan2(x / n, ahead)) + yaw, np.degrees(np.arcsin(up))
    q = cv2.remap(im, (lon % 360 / 360 * w - .5).astype(np.float32), ((90 - lat) / 180 * h - .5).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)
    return cv2.resize(q, (W, H), interpolation=cv2.INTER_AREA)
D = json.load(open(ROOT + '/src/data/places.json', encoding='utf-8'))
for floor in ('villa', 'deck', 'spa', 'rooms', 'lounge', 'ground'):
    for q in D[floor]:
        v = q['views'][0]; new = os.path.exists(f"{HERE_}/{v['pano']}-4k.jpg"); src = HERE_ if new else SRC
        if f"{floor}/{q['id']}" not in A if A else q['id'] not in OWN and not new: continue
        im = next((cv2.imread(f"{src}/{v['pano']}-{s}.jpg") for s in ('8k', '4k') if os.path.exists(f"{src}/{v['pano']}-{s}.jpg")), None)
        if im is None: print('no 360 for', q['id']); continue
        cv2.imwrite(f"{ROOT}/public/media/thumbs/{q['thumb']}", look(im, *v['look']), [cv2.IMWRITE_JPEG_QUALITY, 88]); print(floor, q['no'], q['id'], q['thumb'])
