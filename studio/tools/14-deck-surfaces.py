"""The deck's surfaces out of its accurate floor plan. The plan is a picture with its own daylight in it; here that light comes out, so that 15-deck-scene.py
can light the same stone, wood and water afresh at any hour: what stands on the floors is taken away and the floor under it completed from the same floor
beside it, and in each material the streaks of sun and the shadows are evened out. Also the outlines of the walls, and the colours of the leaves.
   python -I 14-deck-surfaces.py <FLOOR PLAN_01.png> <work/deck/plan>        writes floor.png, tops.png, leaves.png (4096 x 2048) and walls.json; about 6 minutes ('leaves' as a third word: only those)"""
import sys, os, json, time, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import deckplan as P
H, W = 2048, 4096
def poly(m, p, v, sc=16): cv2.fillPoly(m, [np.int32(np.round(np.float64(p) * sc))], v, cv2.LINE_8, 4); return m
def mask(ps, grow=0):
    m = np.zeros((H, W), np.uint8); [poly(m, p, 1) for p in ps]; return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1,) * 2)) if grow else m
KINDS = ['none', 'pale'] + sorted({k for k, _ in P.FLOORS + P.INSIDE} - {'pale'}) + ['water', 'bronze', 'edge']; ID = {k: i for i, k in enumerate(KINDS)}
# --- the light out: large soft and sharp-edged differences inside one material go, its grain and joints stay
GRAIN = dict(path=11, path2=11, path3=10, pale=9, herring=13, sundeck=9, cabana=8, pavilion=7, boards=10, dark=14, stair=14, gravel=8, pebbles=8, lawn=8, parquet=9, tiles=10, platform=12)
L = lambda x: np.log((x.astype(np.float32) / 255) ** 2.2 + .004); U = lambda l: np.clip(np.maximum(np.exp(l) - .004, 0) ** (1 / 2.2) * 255, 0, 255)
def filled(a, m):
    """outside the mask every pixel takes the nearest one inside"""
    _, lab = cv2.distanceTransformWithLabels((~m).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); n = np.zeros(lab.max() + 1, np.int64); i = np.flatnonzero(m); n[lab.ravel()[i]] = i; return a.reshape(-1, a.shape[2])[n[lab]]
def large(l, s, c=.30, turns=4):
    """the large shapes of a picture with their edges sharp, whatever is finer than s pixels gone (a rolling guidance filter)"""
    import torch
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'; x = torch.from_numpy(l.astype(np.float32)).to(dev).permute(2, 0, 1); g = torch.from_numpy(cv2.GaussianBlur(l, (0, 0), s * .8)).to(dev).permute(2, 0, 1); r = int(1.6 * s); st = max(1, s // 5); wide = lambda q: torch.nn.functional.pad(q[None], (r,) * 4, mode='replicate')[0]; pad = wide(x); h, w = x.shape[1:]
    for _ in range(turns):
        gp = wide(g); num, den = torch.zeros_like(x), torch.zeros_like(x[:1])
        for dy in range(-(r // st) * st, r + 1, st):
            for dx in range(-(r // st) * st, r + 1, st):
                if dy * dy + dx * dx > r * r: continue
                q = gp[:, r + dy:r + dy + h, r + dx:r + dx + w]; k = torch.exp(-((q - g).abs().sum(0, keepdim=True) / c) ** 2 / 2 - (dy * dy + dx * dx) / (2. * s * s)); num += pad[:, r + dy:r + dy + h, r + dx:r + dx + w] * k; den += k
        g = num / den
    return g.permute(1, 2, 0).cpu().numpy()
def even(img, m, k):
    """one material evened out; also where the edges of sun and shadow were: a faint line stays there, to be healed"""
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=4); out = img.copy(); parts = []; s = GRAIN.get(k, 9); seam = np.zeros((H, W), bool)
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if area < 30: continue
        p = 3 * s; x0, y0, x1, y1 = max(x - p, 0), max(y - p, 0), min(x + w + p, W), min(y + h + p, H); c = lab[y0:y1, x0:x1] == i; l = filled(L(img[y0:y1, x0:x1]), c); parts.append((y0, y1, x0, x1, c, l, large(l, s)))
    if not parts: return out, seam
    t = np.median(np.concatenate([q[6][q[4]] for q in parts]), 0)
    for y0, y1, x0, x1, c, l, S in parts:
        v = U(l - S + t); out[y0:y1, x0:x1][c] = v[c]; g = S.mean(2); g = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(g, cv2.CV_32F, 0, 1, scale=.125)); seam[y0:y1, x0:x1] |= (cv2.dilate((g > .045).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & c
    return out, seam
def heal(img, bad, ok, blk=44, rim=13, reach=300):
    """bad places filled block by block with the best fitting piece of the same material nearby (joints run on)"""
    cv2.setNumThreads(2); H, W = bad.shape; img = img.astype(np.float32); left = bad.copy(); good = ok & ~bad; know = good.copy(); rng = np.random.default_rng(5)
    while left.any():
        d = cv2.boxFilter(know.astype(np.float32), -1, (2 * rim + 5,) * 2) * left; y, x = np.unravel_index(int(np.argmax(d)), d.shape)
        if d[y, x] <= 0: break
        for b_ in (blk, 22, 10):          # a smaller piece where no large one is free
            y0, y1, x0, x1 = max(y - b_ // 2, 0), min(y + b_ // 2, H), max(x - b_ // 2, 0), min(x + b_ // 2, W); a, b, c, e = max(y0 - rim, 0), min(y1 + rim, H), max(x0 - rim, 0), min(x1 + rim, W); hole = np.zeros((b - a, e - c), bool); hole[y0 - a:y1 - a, x0 - c:x1 - c] = left[y0:y1, x0:x1]; k = know[a:b, c:e]
            sy0, sy1, sx0, sx1 = max(a - reach, 0), min(b + reach, H), max(c - reach, 0), min(e + reach, W); R = img[sy0:sy1, sx0:sx1]
            cost = cv2.matchTemplate(R, img[a:b, c:e], cv2.TM_SQDIFF, mask=np.repeat(k.astype(np.float32)[..., None], 3, 2)); cost = np.where(cv2.matchTemplate((~good[sy0:sy1, sx0:sx1]).astype(np.float32), hole.astype(np.float32), cv2.TM_CCORR) > .5, np.inf, cost)
            if np.isfinite(cost).any(): v, u = np.unravel_index(int(np.argmin(cost)), cost.shape); src = R[v:v + b - a, u:u + e - c]; img[a:b, c:e][hole] = src[hole]; break
        know[a:b, c:e] |= hole; left[a:b, c:e] &= ~hole
    return np.clip(img, 0, 255).astype(np.uint8)
def healed(img, jobs):
    """many of them side by side: (bad, all of the material)"""
    todo = []
    for bad, m in jobs:
        n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(bad.astype(np.uint8), np.ones((41, 41), np.uint8)))
        for i in range(1, n): x, y, w, h, _ = st[i]; box = max(y - 330, 0), min(y + h + 330, H), max(x - 330, 0), min(x + w + 330, W); b = bad & (lab == i); s = np.s_[box[0]:box[1], box[2]:box[3]]; todo.append((s, b[s], (m & ~(bad & ~b))[s]))
    todo.sort(key=lambda q: -int(q[1].sum())); out = img.copy()
    with ProcessPoolExecutor(9) as ex:
        for (s, b, _), r in zip(todo, ex.map(heal, [img[q[0]] for q in todo], [q[1] for q in todo], [q[2] for q in todo])): out[s][b] = r[b]
    return out
def outlines(m, least, eps):
    c, h = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); o = []
    for i, q in enumerate(c):
        if h[0][i][3] >= 0 or cv2.contourArea(q) < least: continue
        g = lambda r: [[round(float(a[0][0] + .5) / 2, 2), round(float(a[0][1] + .5) / 2, 2)] for a in cv2.approxPolyDP(r, eps, True)]; holes = []; j = h[0][i][2]
        while j >= 0: (cv2.contourArea(c[j]) > 60) and holes.append(g(c[j])); j = h[0][j][0]
        if len(g(q)) > 2: o.append([g(q), [r for r in holes if len(r) > 2]])
    return o
def soft(x, s):
    if s < 8: return cv2.GaussianBlur(x, (0, 0), s)
    q = int(s // 3); y = cv2.resize(x, (W // q, H // q), interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(y, (0, 0), s / q), (W, H), interpolation=cv2.INTER_LINEAR)
def leaves(im):
    """the colours of the leaves, carried on past the edge of the planting; where the plan has them in the shade they are brought back to the light"""
    beds = mask([q[1] for q in P.BEDS] + [P.rect(*q) for q, _ in P.HEDGES] + P.VINES) > 0; f = im.astype(np.float32); B, G, R = f[..., 0], f[..., 1], f[..., 2]; top = f.max(2); s = (top - f.min(2)) / np.maximum(top, 1); w = ((G > B * 1.10) & (s > .16) & ~((top > 150) & (s < .32)) | (R > B * 1.25) & (top < 150) & (s > .2)).astype(np.float32) + .25 * ((top < 135) & (s <= .2)); w *= (beds | (mask([q[1] for q in P.TREES], 2) > 0)) & ~(mask([P.RAMPLET], 3) > 0); lin = (f / 255) ** 2.2
    acc, wt = np.zeros_like(lin), np.zeros((H, W), np.float32)
    for sg, g in ((1.6, 1), (4, .08), (12, .004), (40, 2e-5)): acc += soft(lin * w[..., None], sg) * g; wt += soft(w, sg) * g
    c = acc / np.maximum(wt, 1e-9)[..., None]; y = c @ np.float32([.0722, .7152, .2126]); has = (wt > 1e-4).astype(np.float32); near = soft(y * has, 16) / np.maximum(soft(has, 16), 1e-3); k = np.median(y[w > .5]) / np.maximum(near, .006); c = c * np.where(k > 1, k ** .75, k ** .30)[..., None]; return np.clip(c ** (1 / 2.2) * 255, 0, 255).astype(np.uint8)
def plan(SRC): big = cv2.imread(SRC, cv2.IMREAD_UNCHANGED); al = big[..., 3:4].astype(np.float32) / 255; return (big[..., :3] * al + 60 * (1 - al)).astype(np.uint8)
def main(SRC, OUT):
    os.makedirs(OUT, exist_ok=True); t0 = time.time(); big = plan(SRC); im = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA)
    kind = np.zeros((H, W), np.uint8); poly(kind, P.LOWER, ID['edge']); poly(kind, P.MAIN, ID['pale']); [poly(kind, p, ID[k]) for k, p in P.FLOORS if k not in ('platform', 'cabana')]; poly(kind, P.POOL, ID['water']); [poly(kind, p, ID[k]) for k, p in P.FLOORS if k in ('platform', 'cabana')]
    build = mask([P.BUILDING]) > 0; ins = np.zeros((H, W), np.uint8); [poly(ins, p, ID[k]) for k, p in P.INSIDE]; kind = np.where(build, ins, kind).astype(np.uint8); poly(kind, P.PERGOLA, ID['bronze']); [poly(kind, P.rect(a, y - 18.5, b, y + 18.5), ID['bronze']) for y, a, b in P.CROSS]
    # --- walls: the white tops inside the building, thick ones and the thin lines of glass
    f8 = big.astype(np.float32); lo, sat = f8.min(2), f8.max(2) - f8.min(2); b8 = np.zeros((4096, 8192), np.uint8); poly(b8, P.BUILDING, 1, 32); [poly(b8, q, 0, 32) for q in P.NOWALL]; wh = cv2.morphologyEx(((lo > 196) & (sat < 15)).astype(np.uint8) & b8, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    wh |= ((cv2.GaussianBlur(((lo > 222) & (sat < 9)).astype(np.float32), (0, 0), 3) > .97) & (b8 > 0)).astype(np.uint8); core = cv2.morphologyEx(wh, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)); thin = wh & (cv2.dilate(core, np.ones((5, 5), np.uint8)) == 0)
    walls, panes = outlines(core, 220, 2.2), outlines(thin, 90, 1.6); json.dump(dict(walls=walls, panes=panes), open(OUT + '/walls.json', 'w')); solid = cv2.resize(cv2.dilate(wh, np.ones((3, 3), np.uint8)), (W, H), interpolation=cv2.INTER_AREA) > 0; print('walls', len(walls), 'thin', len(panes))
    beds = mask([q[1] for q in P.BEDS] + [P.rect(*q) for q, _ in P.HEDGES] + P.VINES) > 0; crowns = mask([q[1] for q in P.TREES], 9) > 0; pieces = mask(P.things(), 4) > 0; rugs = mask([P.BAR['rug1'], P.BAR['rug2']]) > 0; floor = im.copy(); jobs = []; report = {}
    for k in KINDS[1:]:
        m = (kind == ID[k]) & ~solid & ~beds & ~rugs
        if k == 'edge' or not m.any(): continue
        bad = m & (crowns | pieces) if k != 'bronze' else np.zeros_like(m)
        if k not in ('water', 'mat'): floor, seam = even(floor, m & ~bad, k); bad |= seam & m
        jobs.append((bad, m))
    print('light out', round(time.time() - t0), 's', flush=True)
    # --- the tops of what is built as a piece: the plan's own picture of it, evened out piece by piece
    tops = im.copy(); R = [P.BAR[k] for k in ('sofa1', 'sofa2', 'table1', 'table2', 'table3')] + [P.circle(x, y, 18.5) for x, y, _ in P.BAR['tubs']] + [P.circle(x, y, 9) for x, y, _ in P.BAR['small']]; on = mask(R, 3) > 0; rj = []
    for name, ps in (('mat', P.MATS), ('bench', P.BENCHES), ('stone', [P.rect(*q) for q in P.STONES]), ('wicker', [P.circle(*q) for q in P.WICKER]), ('ramplet', [P.RAMPLET]), ('sculpt', [P.SCULPT]), ('slab', [P.BAR['slab']]), ('backbar', [P.BAR['backbar']]), ('table', [P.BAR['table1'], P.BAR['table2'], P.BAR['table3']]), ('round', [P.circle(*q) for q in P.BAR['rounds']])): tops, _ = even(tops, mask(ps) > 0, name)
    for k in ('rug1', 'rug2'): m = mask([P.BAR[k]]) > 0; floor, seam = even(floor, m & ~on, k); jobs.append((m & on | seam, m))
    floor = healed(floor, jobs); print('floors complete', round(time.time() - t0), 's', flush=True)
    for k in KINDS[1:]:
        m = (kind == ID[k]) & ~solid & ~beds & ~rugs
        if m.any(): report[k] = [int(v) for v in np.median(floor[m], 0)[::-1]]
    floor[beds] = (floor[beds] * .8).astype(np.uint8)
    cv2.imwrite(OUT + '/leaves.png', leaves(im)); cv2.imwrite(OUT + '/floor.png', floor); cv2.imwrite(OUT + '/tops.png', tops)
    json.dump(report, open(OUT + '/tones.json', 'w')); print(report); print('done', round(time.time() - t0), 's')
if __name__ == '__main__': cv2.imwrite(sys.argv[2] + '/leaves.png', leaves(cv2.resize(plan(sys.argv[1]), (W, H), interpolation=cv2.INTER_AREA))) if 'leaves' in sys.argv[3:] else main(*sys.argv[1:3])
