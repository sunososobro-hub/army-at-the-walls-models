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

def hydrant():
    m = Mesh(); m.rod((0, -.1, 0), (0, .06, 0), .19, RED, k=10); m.rod((0, .06, 0), (0, .62, 0), .115, RED, k=10); m.rod((0, .6, 0), (0, .66, 0), .15, RED, k=10); m.ball((0, .66, 0), .125, RED, 10, 6); m.rod((0, .76, 0), (0, .86, 0), .035, RED, k=5)
    for a, b in (((-.2, .47, 0), (.2, .47, 0)), ((0, .42, 0), (0, .42, .2))): m.rod(a, b, .065, WHITE)
    return m

def bus_stop():                         # shelter: back glass, bench, green roof, round route sign on its own post
    m = Mesh()
    for x in (-1.4, 1.4): m.beam((x, 0, -.5), (x, 2.4, -.5), .09, STEEL); m.beam((x, 2.36, -.5), (x, 2.5, .75), .08, STEEL)
    m.beam((-1.65, 2.5, .15), (1.65, 2.5, .15), 1.5, GREEN, .09); m.box(-1.65, 2.3, .84, 1.65, 2.52, .9, '#f2efe6'); m.box(-1.34, .45, -.52, .5, 2.05, -.48, '#a9c6cc'); m.box(.6, .35, -.56, 1.34, 2.05, -.46, '#e8e2d2'); m.box(.68, .5, -.46, 1.26, 1.9, -.45, '#4f8fb0')
    for i in range(3): m.box(-1.2, .45, -.36 + i * .13, .45, .49, -.26 + i * .13, WOOD)
    for x in (-1, .25): m.box(x - .03, 0, -.34, x + .03, .45, -.02, DARK)
    m.rod((2.05, 0, .55), (2.05, 2.7, .55), .035, STEEL, k=6); m.rod((2.05, 2.75, .52), (2.05, 2.75, .58), .27, '#2a6fa8', k=16); m.rod((2.05, 2.75, .581), (2.05, 2.75, .585), .17, WHITE, k=16); m.box(1.87, 1.25, .57, 2.23, 2.25, .61, WHITE); m.box(1.87, 2.05, .611, 2.23, 2.25, .614, GREEN); return m

def ad_pillar():
    m = Mesh(); m.rod((0, 0, 0), (0, .35, 0), .78, CONCRETE, .72, 16); m.rod((0, .35, 0), (0, 3.2, 0), .62, '#e9e4d6', k=16)
    for i, c in enumerate(('#c9483b', '#3f8ba0', '#e0b13a', '#4f8a5b')):
        a = i * math.pi / 2; u = np.array([math.sin(a), 0, math.cos(a)]); m.beam(u * .6 + [0, .75, 0], u * .6 + [0, 2.85, 0], .78, c, .1, up=u)
    m.rod((0, 3.2, 0), (0, 3.4, 0), .74, GREEN, k=16); m.rod((0, 3.4, 0), (0, 4.0, 0), .74, GREEN, .08, 16); m.ball((0, 4.05, 0), .11, YELLOW); return m

def bench_park():
    m = Mesh()
    for x in (-.6, .6): m.box(x - .04, 0, -.24, x + .04, .42, -.17, DARK); m.box(x - .04, 0, .17, x + .04, .42, .24, DARK); m.box(x - .04, .38, -.24, x + .04, .43, .24, DARK); m.beam((x, .42, -.2), (x, .92, -.33), .07, DARK)
    for i in range(4): m.box(-.8, .43, -.2 + i * .115, .8, .47, -.1 + i * .115, WOOD)
    for i in range(3): y = .56 + i * .13; z = -.2 - (y - .42) * .26; m.box(-.8, y - .045, z + .03, .8, y + .045, z + .065, WOOD)
    return m

def ring_sculpture():                   # three steel rings leaning on each other
    m = Mesh(); m.box(-1.5, -.3, -1.5, 1.5, .35, 1.5, CONCRETE)
    for R, y, tilt, c in ((2.3, 2.75, .25, '#c24a35'), (1.55, 3.0, 1.3, '#d9dcdb'), (.9, 3.1, 2.3, '#e0b13a')):
        k = 28; P = [np.array([math.cos(t) * R * math.cos(tilt), y + math.sin(t) * R, math.cos(t) * R * math.sin(tilt)]) for t in np.linspace(0, 2 * math.pi, k + 1)]
        for a, b in zip(P, P[1:]): m.rod(a, b, .13, c, k=6, caps=False)
    return m

def parts():
    from poles import utility_pole, transmission_tower, stone_stele, shrub_cluster
    return {'street': ('路邊設施', [(utility_pole, '電線杆'), (transmission_tower, '電塔'), (wire, '電線'), (hydrant, '消防栓'), (bus_stop, '公車亭'), (ad_pillar, '廣告柱'), (bench_park, '公園長椅'), (stone_stele, '石碑'), (ring_sculpture, '鋼環雕塑'), (shrub_cluster, '矮樹叢')])}
if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); only = sys.argv[1:]
    for kind, (zh, fs) in parts().items():
        items = ix['categories'].setdefault(kind, {'zh': zh, 'items': {}})['items']
        for f, z in fs:
            k = f.__name__
            if not only or k in only: items[k] = {'zh': z, **f().save(kind, k)}; print(k, items[k]['tris'], items[k]['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
