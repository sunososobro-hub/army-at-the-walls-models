"""Street furniture seen from the air and up close: styles/taiwan/lowpoly/street/ and machines/. All shapes are written here, nothing is imported.
  python3 tools/street/build.py        needs numpy
One mesh, one primitive, vertex colours, no texture. Metres, ground at y = 0, front +z.
Wires hang from fixed points, so do not move them: utility_pole x = +-0.5, +-1 at y 9.01; transmission_tower see SOCKETS; wire is 50 m along x, ends at y 0."""
import json, math, os, struct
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

def utility_pole():                     # concrete pole with the yellow and black warning bands every street here has
    m = Mesh(); r = lambda y: .19 - .008 * y; m.rod((0, -.8, 0), (0, 9.5, 0), r(0), CONCRETE, r(9.5))
    for i in range(6): y = .5 + i * .25; m.rod((0, y, 0), (0, y + .25, 0), r(y) + .012, BLACK if i % 2 else YELLOW, r(y + .25) + .012, caps=False)
    for y in (8.75, 7.7): m.beam((-1.2, y, 0), (1.2, y, 0), .1, STEEL)
    for x in (-1, -.5, .5, 1): m.rod((x, 8.8, 0), (x, 9.01, 0), .055, '#7a4a33', .035, 6)
    for s in (-1, 1): m.beam((s * .75, 7.7, 0), (0, 7.1, 0), .05, STEEL)
    for x in (-.48, .48): m.rod((x, 5.9, .12), (x, 6.95, .12), .24, '#a9b0ad', k=10); m.rod((x, 6.95, .12), (x, 7.15, .12), .05, '#7a4a33', k=6)
    m.beam((-.8, 5.85, .12), (.8, 5.85, .12), .1, STEEL); m.box(-.17, 2.2, .15, .17, 2.75, .32, '#c9ccc8'); m.box(-.12, 1.75, .16, .12, 2.1, .2, WHITE); return m

def transmission_tower():
    m = Mesh(); W = [(0, 3.9), (9, 2.3), (17, 1.3), (20.4, 1.05), (27.9, .55)]
    for (y0, a), (y1, b) in zip(W, W[1:]):
        C = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; n = 3 if y0 < 17 else 2
        for i in range(4): m.beam((C[i][0] * a, y0 - (1 if y0 == 0 else 0), C[i][1] * a), (C[i][0] * b, y1, C[i][1] * b), .2, STEEL)
        for k in range(n):
            w0, w1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n; h0, h1 = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n
            for i in range(4):
                (p, q), (u, v) = C[i], C[(i + 1) % 4]; m.beam((p * w0, h0, q * w0), (u * w1, h1, v * w1), .1, STEEL); m.beam((u * w0, h0, v * w0), (p * w1, h1, q * w1), .1, STEEL)
    for x, y in SOCKETS:
        if abs(x) > 1:
            e = 1 if x > 0 else -1; t = y + .9
            for z in (-.7, .7): m.beam((0, t + .5, z), (x, t, 0), .13, STEEL); m.beam((0, t - 1, z), (x, t, 0), .11, STEEL)
            for f in (.35, .65): m.beam((x * f, t + .5 * (1 - f), 0), (x * f, t - 1 + f, 0), .08, STEEL)
        else: m.beam((x, y + .9, -1), (x, y + .9, 1), .12, STEEL)
        m.rod((x, y, 0), (x, y + .85, 0), .11, '#7a4a33', k=6)
    for i in range(4): m.box(*[(-4.4, 3.4)[i % 2], -1, (-4.4, 3.4)[i // 2], (-3.4, 4.4)[i % 2], .35, (-3.4, 4.4)[i // 2]], CONCRETE)
    return m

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

def stone_stele():                      # memorial: stepped base, upright slab, dark face, no writing
    m = Mesh()
    for i, w in enumerate((2.9, 2.35, 1.8)): m.box(-w, i * .28 - (.8 if i == 0 else 0), -w, w, i * .28 + .28, w, ('#a8a59c', '#b4b1a8', '#bfbcb2')[i])
    m.box(-1.25, .84, -.8, 1.25, 1.75, .8, '#8f8d86'); m.box(-.85, 1.75, -.42, .85, 6.2, .42, '#a19e95'); m.box(-.6, 2.3, .42, .6, 5.7, .45, '#4c4f50'); m.box(-1.05, 6.2, -.58, 1.05, 6.5, .58, '#8f8d86')
    a = [(-1.05, 6.5, .58), (1.05, 6.5, .58), (1.05, 6.5, -.58), (-1.05, 6.5, -.58)]; t = (0, 7.1, 0)
    for i in range(4): m.tri(a[i], a[(i + 1) % 4], t, '#8f8d86')
    return m

def ring_sculpture():                   # three steel rings leaning on each other
    m = Mesh(); m.box(-1.5, -.3, -1.5, 1.5, .35, 1.5, CONCRETE)
    for R, y, tilt, c in ((2.3, 2.75, .25, '#c24a35'), (1.55, 3.0, 1.3, '#d9dcdb'), (.9, 3.1, 2.3, '#e0b13a')):
        k = 28; P = [np.array([math.cos(t) * R * math.cos(tilt), y + math.sin(t) * R, math.cos(t) * R * math.sin(tilt)]) for t in np.linspace(0, 2 * math.pi, k + 1)]
        for a, b in zip(P, P[1:]): m.rod(a, b, .13, c, k=6, caps=False)
    return m

def shrub_cluster():
    m = Mesh(); r = np.random.default_rng(7); C = ('#4d7a3a', '#5a8a42', '#436d36', '#668f4a')
    for i in range(11): a, d = r.random() * 6.28, 2.9 * math.sqrt(r.random()); R = .7 + r.random() * .55; m.ball((d * math.cos(a), R * .45, d * math.sin(a)), R, C[i % 4], 6, 4, .8, .35, i)
    return m

def lattice(m, a, b, w, col, n, t=.12, up=(0, 1, 0)):
    a, b, x, y = m.frame(a, b, up); C = [x * i * w / 2 + y * j * w / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for c in C: m.beam(a + c, b + c, t, col)
    for k in range(n):
        p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        for i in range(4): j = (i + 1) % 4; m.beam(p + C[i if k % 2 else j], q + C[j if k % 2 else i], t * .6, col)

def tower_crane():
    m = Mesh(); m.box(-3.2, -.5, -3.2, 3.2, 1.2, 3.2, CONCRETE); lattice(m, (0, 1.2, 0), (0, 46, 0), 1.9, YELLOW, 18, .2); m.rod((0, 46, 0), (0, 47, 0), 1.5, DARK, k=12); lattice(m, (0, 47, 0), (0, 55.5, 0), 1.2, YELLOW, 4, .16)
    lattice(m, (0, 48, 1), (0, 48, 42), 1.3, YELLOW, 18, .16); lattice(m, (0, 48, -1), (0, 48, -13), 1.3, YELLOW, 5, .16); m.box(-1.2, 45.7, -13, 1.2, 48.4, -10.2, CONCRETE); m.box(1.0, 46.9, .3, 2.6, 49.1, 2.4, WHITE); m.box(1.1, 47.7, 2.4, 2.5, 48.9, 2.45, '#5d8796')
    for z in (28, 40, -12): m.rod((0, 55.4, 0), (0, 48.6, z), .06, DARK, k=4, caps=False)
    m.box(-.6, 46.9, 24, .6, 47.4, 25.6, DARK); m.rod((0, 47, 24.8), (0, 27, 24.8), .05, DARK, k=4, caps=False); m.box(-.3, 26, 24.5, .3, 27, 25.1, RED); return m

def crawler_crane():
    m = Mesh()
    for s in (-1, 1): m.box(s * 1.75 - .45, .15, -2.9, s * 1.75 + .45, 1.0, 2.9, DARK); [m.rod((s * 1.75 - .46, .57, z), (s * 1.75 + .46, .57, z), .57, DARK, k=10) for z in (-2.85, 2.85)]
    m.box(-1.3, .6, -1.5, 1.3, 1.2, 1.5, DARK); m.rod((0, 1.2, 0), (0, 1.45, 0), 1.1, DARK, k=12); m.box(-1.5, 1.45, -3.6, 1.5, 3.1, 1.2, YELLOW); m.box(-1.6, 1.45, -4.4, 1.6, 2.9, -3.6, '#55595c'); m.box(-1.5, 1.45, 1.2, -.45, 3.3, 2.5, YELLOW); m.box(-1.45, 2.2, 2.5, -.5, 3.15, 2.54, '#5d8796')
    lattice(m, (.4, 1.9, 1.4), (.4, 20.6, 9.6), .95, RED, 13, .13); m.rod((.4, 3.1, -3.2), (.4, 20.4, 9.5), .05, DARK, k=4, caps=False); m.rod((.4, 20.4, 9.9), (.4, 6, 9.9), .04, DARK, k=4, caps=False); m.box(.15, 5.2, 9.65, .65, 6, 10.15, YELLOW); return m

def wind_turbine():                     # hub height 0.66, tip 1.0: the game scales it to the real height
    m = Mesh(); m.rod((0, -.01, 0), (0, .655, 0), .017, WHITE, .010, 12); m.beam((0, .665, -.045), (0, .665, .035), .026, WHITE, .028); m.rod((0, .665, .035), (0, .665, .06), .014, WHITE, .004, 10)
    for i in range(3):
        a = math.radians(90 + i * 120); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); o = np.array([0, .665, .045]); z = np.array([0, 0, .004])
        P = [(.01, -.006, .008), (.07, -.007, .02), (.2, -.005, .011), (.335, -.001, .003)]
        for (r0, a0, b0), (r1, a1, b1) in zip(P, P[1:]):
            c = [o + d * r0 + s * a0, o + d * r0 + s * b0, o + d * r1 + s * b1, o + d * r1 + s * a1]; m.quad(*[c[0] + z, c[3] + z, c[2] + z, c[1] + z][::-1], WHITE) if np.cross(c[1] - c[0], c[2] - c[0])[2] > 0 else m.quad(c[0] + z, c[3] + z, c[2] + z, c[1] + z, WHITE)
            m.quad(c[0], c[3], c[2], c[1], WHITE) if np.cross(c[1] - c[0], c[2] - c[0])[2] > 0 else m.quad(c[0], c[1], c[2], c[3], WHITE)
    return m

PARTS = {'street': ('路邊設施', [(utility_pole, '電線杆'), (transmission_tower, '電塔'), (wire, '電線'), (hydrant, '消防栓'), (bus_stop, '公車亭'), (ad_pillar, '廣告柱'), (bench_park, '公園長椅'), (stone_stele, '石碑'), (ring_sculpture, '鋼環雕塑'), (shrub_cluster, '矮樹叢')]),
         'machines': ('機具', [(tower_crane, '塔式吊車'), (crawler_crane, '履帶吊車'), (wind_turbine, '風力發電機（1 公尺高，遊戲自己放大）')])}
if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    for kind, (zh, fs) in PARTS.items():
        ix['categories'][kind] = {'zh': zh, 'items': {f.__name__: {'zh': z, **f().save(kind, f.__name__)} for f, z in fs}}
        for k, v in ix['categories'][kind]['items'].items(): print(k, v['tris'], v['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
