"""The official villa plan renders (furnished and bare, 3000 x 1500) laid on the model's plan coordinates.
   python -I 03-plan-register.py <work folder>
   Writes plan-dressed.png / plan-bare.png (4712 x 2712: 116 px per metre, twice the model's 58) and register.json."""
import sys, os, json, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pvpaths import MAP, PICTURES
W = sys.argv[1]
R = PICTURES + 'references/360 renders you can check for realism/'
REF = MAP + 'public/showcase/plan.webp'
def load(f):
    a = np.asarray(Image.open(f).convert('RGBA')).astype(np.float32); k = a[..., 3:] / 255
    return (a[..., :3] * k + 24 * (1 - k)).astype(np.uint8), a[..., 3]
F, FA = load(R + 'FLOOR PLAN FURNISHED.png'); B, BA = load(R + 'FLOOR PLAN UNFURNISHED.png')
ref = cv2.resize(np.asarray(Image.open(REF).convert('RGB')), (2356, 1356), interpolation=cv2.INTER_CUBIC)
def match(a, b, n=20000):
    s = cv2.SIFT_create(nfeatures=n, contrastThreshold=0.02); ka, da = s.detectAndCompute(cv2.cvtColor(a, 7), None); kb, db = s.detectAndCompute(cv2.cvtColor(b, 7), None)
    m = [p for p, q in cv2.BFMatcher().knnMatch(da, db, k=2) if p.distance < 0.7 * q.distance]
    A = np.float32([ka[i.queryIdx].pt for i in m]); Bp = np.float32([kb[i.trainIdx].pt for i in m])
    return A, Bp
A, Bp = match(F, ref)
M, inl = cv2.estimateAffine2D(A, Bp, ransacReprojThreshold=2.0, maxIters=20000, confidence=0.9999)
e = np.hypot(*((A @ M[:, :2].T + M[:, 2]) - Bp)[inl[:, 0] == 1].T)
print('furnished -> plan', np.round(M, 5).tolist(), 'points', int(inl.sum()), 'of', len(A), 'error px median', round(float(np.median(e)), 2), 'p95', round(float(np.percentile(e, 95)), 2))
A2, B2 = match(B, F); M2, in2 = cv2.estimateAffine2D(A2, B2, ransacReprojThreshold=1.0, maxIters=20000, confidence=0.9999)
print('bare -> furnished', np.round(M2, 5).tolist(), 'points', int(in2.sum()))
S = 2
def lay(img, al, m):
    m = np.vstack([m, [0, 0, 1]]); m = np.diag([S, S, 1]) @ m; m[0, 2] += (S - 1) / 2; m[1, 2] += (S - 1) / 2
    o = cv2.warpAffine(img, m[:2], (2356 * S, 1356 * S), flags=cv2.INTER_LANCZOS4, borderValue=(24, 24, 24)); a = cv2.warpAffine(al, m[:2], (2356 * S, 1356 * S), flags=cv2.INTER_LINEAR, borderValue=0)
    return np.dstack([o, a.astype(np.uint8)])
MB = (np.vstack([M, [0, 0, 1]]) @ np.vstack([M2, [0, 0, 1]]))[:2]
Image.fromarray(lay(F, FA, M), 'RGBA').save(os.path.join(W, 'plan-dressed.png'), compress_level=1)
Image.fromarray(lay(B, BA, MB), 'RGBA').save(os.path.join(W, 'plan-bare.png'), compress_level=1)
json.dump({'furnished': M.tolist(), 'bare': MB.tolist()}, open(os.path.join(W, 'register.json'), 'w'))
