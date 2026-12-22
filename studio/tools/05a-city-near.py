"""Keep only the parts of the exported city that stand near the tower (whole objects by their place; big merged meshes by
their triangles), so Blender can open them fast.   python -I 05a-city-near.py <export folder> <out folder> <radius m>"""
import sys, json, struct, numpy as np, os, time, math
SRC, OUT, R = sys.argv[1], sys.argv[2], float(sys.argv[3]); os.makedirs(OUT, exist_ok=True)
CT = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def mat(n):
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    M = np.eye(4); x, y, z, w = n.get('rotation', [0, 0, 0, 1]); s = n.get('scale', [1, 1, 1])
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M[:3, :3] = r * np.array(s); M[:3, 3] = n.get('translation', [0, 0, 0]); return M
for part in ['landmarks', 'buildings', 'roofs', 'ground', 'landuse', 'streets', 'streetscape', 'lamps', 'trees', 'ayala']:
    f = f'{SRC}/parkvillas_{part}.glb'
    if not os.path.exists(f): print('missing', part); continue
    t = time.time(); b = open(f, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl]); bl = struct.unpack('<I', b[20 + jl:24 + jl])[0]; bin_ = bytearray(b[28 + jl:28 + jl + bl])
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; dt = np.dtype('<' + CT[a['componentType']]); nc = NC[a['type']]; off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0) or dt.itemsize * nc
        if st == dt.itemsize * nc: return np.frombuffer(bin_, dt, a['count'] * nc, off).reshape(-1, nc)
        q = np.ndarray((a['count'], nc), dt, bin_, off, (st, dt.itemsize)); return np.array(q)
    W = {}
    def walk(i, P):
        M = P @ mat(j['nodes'][i]); W[i] = M
        for c in j['nodes'][i].get('children', []): walk(c, M)
    for r in j['scenes'][j.get('scene', 0)]['nodes']: walk(r, np.eye(4))
    keep = set(); newidx = []; cut = {}
    for i, n in enumerate(j['nodes']):
        if 'mesh' not in n or i not in W: continue
        M = W[i]; lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for p in j['meshes'][n['mesh']]['primitives']:
            a = j['accessors'][p['attributes']['POSITION']]
            if 'min' in a: mn, mx = np.array(a['min']), np.array(a['max'])
            else: q = acc(p['attributes']['POSITION']); mn, mx = q.min(0), q.max(0)
            c = np.array([[x, y, z, 1] for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])]) @ M.T; lo = np.minimum(lo, c[:, :3].min(0)); hi = np.maximum(hi, c[:, :3].max(0))
        inst = 'EXT_mesh_gpu_instancing' in n.get('extensions', {})
        if not inst and np.hypot(max(lo[0], -hi[0], 0), max(lo[2], -hi[2], 0)) > R: continue
        keep.add(i)
        if inst: continue
        if max(hi[0] - lo[0], hi[2] - lo[2]) > 1.2 * R and n['mesh'] not in cut:
            cut[n['mesh']] = True
            for p in j['meshes'][n['mesh']]['primitives']:
                pos = acc(p['attributes']['POSITION']).astype('f8') @ M[:3, :3].T + M[:3, 3]
                ix = acc(p['indices']).reshape(-1).astype('u4') if 'indices' in p else np.arange(len(pos), dtype='u4')
                if p.get('mode', 4) != 4: continue
                tr = ix.reshape(-1, 3); tri = pos[tr]; d = np.hypot(tri[..., 0], tri[..., 2]); size = np.ptp(tri[..., 0], 1) + np.ptp(tri[..., 2], 1)
                tr = tr[(d.min(1) < R) | (size > R)]
                if not len(tr): tr = ix[:3].reshape(1, 3)
                while len(bin_) % 4: bin_.append(0)
                o = len(bin_); raw = tr.reshape(-1).astype('<u4').tobytes(); bin_ += raw
                j['bufferViews'].append(dict(buffer=0, byteOffset=o, byteLength=len(raw), target=34963)); j['accessors'].append(dict(bufferView=len(j['bufferViews']) - 1, componentType=5125, count=int(tr.size), type='SCALAR')); p['indices'] = len(j['accessors']) - 1
    # flatten to a plain list of the kept meshes with their full placement; repeated ones (trees, cars, lamps) become one entry each
    nodes = []
    for i in sorted(keep):
        n = j['nodes'][i]; ins = n.get('extensions', {}).get('EXT_mesh_gpu_instancing', {}).get('attributes')
        if not ins: nodes.append(dict(name=n.get('name', part), mesh=n['mesh'], matrix=[float(x) for x in W[i].T.reshape(-1)])); continue
        T = acc(ins['TRANSLATION']).astype(float) if 'TRANSLATION' in ins else None; k = len(T); Q = acc(ins['ROTATION']).astype(float) if 'ROTATION' in ins else np.tile([0, 0, 0, 1.], (k, 1)); Sc = acc(ins['SCALE']).astype(float) if 'SCALE' in ins else np.ones((k, 3))
        if np.abs(Q).max() > 1.5: Q = Q / (32767 if np.abs(Q).max() > 200 else 127)
        for t0, q0, s0 in zip(T, Q, Sc):
            m = W[i] @ mat(dict(translation=t0, rotation=q0, scale=s0))
            if math.hypot(m[0, 3], m[2, 3]) < R: nodes.append(dict(name=n.get('name', part), mesh=n['mesh'], matrix=[float(x) for x in m.T.reshape(-1)]))
    for q in ('extensionsUsed', 'extensionsRequired'):
        if q in j: j[q] = [x for x in j[q] if x != 'EXT_mesh_gpu_instancing'] or j.pop(q) and None
        if q in j and not j[q]: j.pop(q)
    total = sum('mesh' in n for n in j['nodes']); j['nodes'] = nodes; j['scenes'] = [dict(nodes=list(range(len(nodes))))]; j['scene'] = 0; j.pop('animations', None); j['buffers'][0]['byteLength'] = len(bin_)
    while len(bin_) % 4: bin_.append(0)
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    with open(f'{OUT}/{part}.glb', 'wb') as o: o.write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(bin_)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(bin_), b'BIN\0') + bin_)
    print(part, 'kept', len(nodes), 'of', total, 'ext', j.get('extensionsUsed'), round(time.time() - t, 1), 's', flush=True)
