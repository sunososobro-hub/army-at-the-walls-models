"""Street furniture seen from the air and up close: styles/taiwan/lowpoly/street/ (cranes and wind turbine: machines.py). All shapes are written here, nothing is imported.
  python3 tools/street/build.py [name ...]        needs numpy; pole, tower, stele and shrubs are in poles.py
One mesh, one primitive, vertex colours, no texture. Metres, ground at y = 0, front +z.
Wires hang from fixed points, so do not move them: utility_pole x = +-0.5, +-1 at y 9.01; transmission_tower see SOCKETS; wire is 50 m along x, ends at y 0."""
import json, math, os, struct, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, 'styles/taiwan/lowpoly')
SOCKETS = [(-8.66, 20.256), (-6.706, 27.766), (7.0, 27.766), (8.948, 20.256), (.142, 20.256)]
CONCRETE, STEEL, DARK, WHITE = '#b4b1a8', '#9aa3a8', '#3b3f43', '#eceae4'
YELLOW, BLACK, RED, GREEN, WOOD = '#e6b422', '#26282a', '#c0392b', '#2f7d5b', '#9a6b41'
lin = lambda h: [(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))]

class Mesh:
    def __init__(s): s.p, s.n, s.c = [], [], []
    def tri(s, a, b, c, col, n=None):
        a, b, c = map(np.asarray, (a, b, c)); f = np.cross(b - a, c - a); l = np.linalg.norm(f)
        if l < 1e-9: return
        s.p += [a, b, c]; s.n += list(n) if n else [f / l] * 3; s.c += [lin(col)] * 3
    def quad(s, a, b, c, d, col, n=None):
        s.tri(a, b, c, col, n and [n[0], n[1], n[2]]); s.tri(a, c, d, col, n and [n[0], n[2], n[3]])
    def frame(s, a, b, up=(0, 1, 0)):
        a, b = np.array(a, float), np.array(b, float); d = b - a; d /= np.linalg.norm(d); u = np.array(up, float)
        if abs(d @ u) > .99: u = np.array([1., 0, 0])
        x = np.cross(u, d); x /= np.linalg.norm(x); return a, b, x, np.cross(d, x)
    def rod(s, a, b, r, col, r2=None, k=8, caps=True):
        a, b, x, y = s.frame(a, b); r2 = r if r2 is None else r2; A = [2 * math.pi * i / k for i in range(k + 1)]; R = [math.cos(t) * x + math.sin(t) * y for t in A]
        for i in range(k):
            u, v = R[i], R[i + 1]; s.quad(a + u * r, a + v * r, b + v * r2, b + u * r2, col, [u, v, v, u])
            if caps: s.tri(b, b + u * r2, b + v * r2, col); s.tri(a, a + v * r, a + u * r, col)
    def beam(s, a, b, w, col, h=None, up=(0, 1, 0)):
        a, b, x, y = s.frame(a, b, up); h = w if h is None else h; c = [x * i * w / 2 + y * j * h / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4): j = (i + 1) % 4; s.quad(a + c[i], a + c[j], b + c[j], b + c[i], col)
        s.quad(b + c[0], b + c[1], b + c[2], b + c[3], col); s.quad(a + c[3], a + c[2], a + c[1], a + c[0], col)
    def box(s, x0, y0, z0, x1, y1, z1, col): s.beam(((x0 + x1) / 2, y0, (z0 + z1) / 2), ((x0 + x1) / 2, y1, (z0 + z1) / 2), abs(z1 - z0), col, abs(x1 - x0))
    def ball(s, c, r, col, k=8, m=5, squash=1., rough=0., seed=0):
        rnd = np.random.default_rng(seed); c = np.array(c, float); J = 1 + rough * (rnd.random((m + 1, k)) - .5); J[0] = J[0, 0]; J[-1] = J[-1, 0]
        d = lambda i, j: np.array([math.sin(math.pi * i / m) * math.sin(2 * math.pi * j / k), math.cos(math.pi * i / m) * squash, math.sin(math.pi * i / m) * math.cos(2 * math.pi * j / k)])
        P = lambda i, j: c + d(i, j) * r * J[i, j % k]
        for i in range(m):
            for j in range(k):
                q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]; n = [d(*t) for t in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]; s.quad(*q, col, None if rough else n)
    def save(s, kind, name):
        p, n, c = (np.array(v, '<f4') for v in (s.p, s.n, s.c)); n /= np.linalg.norm(n, axis=1)[:, None]
        rows, ix = np.unique(np.round(np.hstack([p, n, c]), 5), axis=0, return_inverse=True); ix = ix.reshape(-1).astype('<u2' if len(rows) < 65536 else '<u4')
        blobs = [rows[:, :3].astype('<f4'), rows[:, 3:6].astype('<f4'), rows[:, 6:].astype('<f4'), ix]; buf = b''; views = []
        for b in blobs: views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': b.nbytes}); buf += b.tobytes(); buf += b'\0' * (-len(buf) % 4)
        N = len(rows); acc = [{'bufferView': i, 'componentType': 5126, 'count': N, 'type': 'VEC3'} for i in range(3)] + [{'bufferView': 3, 'componentType': 5123 if ix.itemsize == 2 else 5125, 'count': len(ix), 'type': 'SCALAR'}]
        lo, hi = rows[:, :3].min(0), rows[:, :3].max(0); acc[0].update(min=lo.astype('<f4').tolist(), max=hi.astype('<f4').tolist())
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/street'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}], 'materials': [{'name': 'paint', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': .85}}],
             'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2}, 'indices': 3, 'material': 0}]}], 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(buf)}]}
        t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); d = os.path.join(OUT, kind); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, name + '.glb'), 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(buf)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(buf), 0x4E4942) + buf)
        return {'file': f'{kind}/{name}.glb', 'tris': len(ix) // 3, 'size': [round(float(v), 2) for v in hi - lo]}

def wire():
    m = Mesh(); y = lambda x: -1.38 * (1 - (x / 25) ** 2); X = np.linspace(-25, 25, 17)
    for a, b in zip(X, X[1:]): m.rod((a, y(a), 0), (b, y(b), 0), .028, BLACK, k=4, caps=False)
    return m

if __name__ == '__main__':
    import furniture, poles             # second rounds (#307, #309), both import this file
    PARTS = {'street': ('路邊設施', [(poles.utility_pole, '電線杆'), (poles.transmission_tower, '電塔'), (wire, '電線'), (furniture.hydrant, '消防栓'), (furniture.bus_stop, '公車亭'), (furniture.ad_pillar, '廣告柱'), (furniture.bench_park, '公園長椅'), (poles.stone_stele, '石碑'), (furniture.ring_sculpture, '鋼環雕塑'), (poles.shrub_cluster, '矮樹叢')])}
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); only = sys.argv[1:]
    for kind, (zh, fs) in PARTS.items():
        items = ix['categories'].setdefault(kind, {'zh': zh, 'items': {}})['items']
        for f, z in fs:
            k = f.__name__
            if not only or k in only: items[k] = {'zh': z, **f().save(kind, k)}; print(k, items[k]['tris'], items[k]['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
