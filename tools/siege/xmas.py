"""Big and small Christmas tree (#191), low-poly, each near, _mid, _far (level q = 0, 1, 2). python3 tools/siege/xmas.py [name ...]
Node and material names come from the glb already on the shelf. Colours are per corner: the first uv number is the place in PAL, so a bough can fade from dark at the trunk to light at the tip.
The outline follows the old trees, because the game hangs its own light bulbs on it."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from festival import V, cos, mix, pi, read, sin, unit
from glbkit import Mesh
from handheld import lin
DIR = os.path.join(os.path.dirname(__file__), '../../styles/taiwan/lowpoly/festival')
PAL = []
def col(h):
    if h not in PAL: PAL.append(h)
    return PAL.index(h)
short = lambda a: [float(str(x)) for x in a]                                                       # shortest text that is still exactly this float32
rnd = lambda *k: (sin(sum(x * w for x, w in zip(k, (12.9898, 78.233, 37.719)))) * 43758.5453) % 1  # same number every run

class Tree:
    def __init__(self): self.m = {}
    def face(self, node, P, C, out, crease=180):
        """polygon with one colour per corner; it faces the side of `out`"""
        P = [V(*p) for p in P]; C = [C] * len(P) if isinstance(C, str) else C; n = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1))
        if n @ V(*out) < 0: P, C = P[::-1], C[::-1]
        self.m.setdefault(node, Mesh()).poly([tuple(p) for p in P], [(col(c), 0) for c in C], crease)
    def ball(self, node, c, r, n, m, cols):
        """round ball, light above and dark below"""
        R = [[V(c[0] + r * sin(t) * cos(a), c[1] + r * cos(t), c[2] + r * sin(t) * sin(a)) for a in [2 * pi * k / n for k in range(n)]] for t in [pi * i / m for i in range(m + 1)]]
        for i in range(m):
            for k in range(n):
                l = (k + 1) % n; q = [R[i][k], R[i][l], R[i + 1][l], R[i + 1][k]]; d = [cols[i], cols[i], cols[i + 1], cols[i + 1]]
                if i == 0: q, d = q[1:], d[1:]
                if i == m - 1: q, d = q[:3], d[:3]
                self.face(node, q, d, sum(q) / len(q) - V(*c))

def save(T, name):
    path = f'{DIR}/{name}.glb'; old = read(path); mats = json.loads(json.dumps(old['materials']), parse_float=lambda x: round(float(x), 5)); blob, views, acc, meshes, nodes, tris, box = b'', [], [], [], [], 0, []
    known = {n['name']: old['meshes'][n['mesh']]['primitives'][0]['material'] for n in old['nodes']}; assert set(known) == set(T.m), (known, list(T.m))
    def put(a, t, tgt, **k):
        nonlocal blob; d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt}); blob += d + b'\0' * (-len(d) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': a.size if t == 'SCALAR' else len(a), 'type': t, **k}); return len(acc) - 1
    allp = np.array([p for m in T.m.values() for t in m.tris for p in t[0]]); X, Z = SIZE[name.startswith('xmas_tree_big')]; lo, hi = allp.min(0), allp.max(0)
    k = V(2 * X / (hi[0] - lo[0]), 1, 2 * Z / (hi[2] - lo[2])); assert abs(k - 1).max() < .08, k                                 # the last few percent: same outer box as before
    lift = V((hi[0] + lo[0]) / 2, 0, (hi[2] + lo[2]) / 2)
    for m in T.m.values(): m.tris = [([tuple((V(*p) - lift * min(1, abs(V(*p)[[0, 2]]).max() / X)) * k) for p in t[0]], *t[1:]) for t in m.tris]
    for part, mat in known.items():
        v, i = T.m[part].build(); at, new, keep = {}, np.zeros(len(v), int), []; painted = mats[mat]['name'] == 'vcolor'
        for a, x in enumerate(v):                                                                       # nearly equal normals become one corner
            L = at.setdefault((*np.round(x[:3] * 1e4).astype(int), x[6] if painted else 0), []); b = next((o for o in L if v[keep[o]][3:6] @ x[3:6] > .9), None)
            if b is None: b = len(keep); keep.append(a); L.append(b)
            new[a] = b
        v, i = v[keep], new[i].astype(np.uint16); p = v[:, :3]; box += [p.min(0), p.max(0)]; tris += len(i) // 3
        A = {'POSITION': put(p, 'VEC3', 34962, min=short(p.min(0)), max=short(p.max(0))), 'NORMAL': put(v[:, 3:6], 'VEC3', 34962)}
        if painted: A['COLOR_0'] = put(np.array([[*(round(x * 65535) for x in lin(PAL[int(c)])), 65535] for c in v[:, 6]], np.uint16), 'VEC4', 34962, normalized=True)
        meshes.append({'name': part, 'primitives': [{'attributes': A, 'indices': put(i, 'SCALAR', 34963), 'material': mat}]}); nodes.append({'name': part, 'mesh': len(nodes)})
    j = {'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/xmas.py'}, 'scene': 0, 'scenes': [{'name': name, 'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'materials': mats, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    if '-v' in sys.argv: print({m['name']: (acc[m['primitives'][0]['attributes']['POSITION']]['count'], acc[m['primitives'][0]['indices']]['count'] // 3) for m in meshes}, 'json', len(js))
    print(f'{name}: {tris} tris, {os.path.getsize(path)} B, from {np.min(box, 0).round(3)} to {np.max(box, 0).round(3)}')
SIZE = {True: (5.594, 5.32), False: (1.498, 1.425)}

class Bough:
    """one hanging branch: a spear with side twigs, folded along its ridge, bulging in the middle and lifted at the tip"""
    def __init__(self, a, r0, y0, r1, y1, w, drop): self.a, self.r0, self.y0, self.r1, self.y1, self.w, self.drop = a, r0, y0, r1, y1, w, drop
    def at(self, s, t, up=0):
        """s 0 trunk .. 1 tip, t -1 .. 1 across"""
        r = mix(self.r0, self.r1, s); f = s - .10 * sin(pi * s) + .05 * max(0, s - .8) * (1 - s) * 25; y = mix(self.y0, self.y1, f) - abs(t) * self.drop + up; x = t * self.w
        return V(r * cos(self.a) - x * sin(self.a), y, r * sin(self.a) + x * cos(self.a))
    def leaf(self, T, node, C, twigs=2):
        """8 triangles, or 4 with one pair of twigs"""
        p = self.at; up = (cos(self.a) * .5, 1, sin(self.a) * .5); d, m, l, t = C
        for k in (-1, 1):
            if twigs == 2:
                T.face(node, [p(0, 0), p(.6, k), p(.42, 0)], [d, l, m], up)
                T.face(node, [p(.42, 0), p(.50, .52 * k), p(.86, .62 * k), p(.72, 0)], [m, m, t, l], up)
                T.face(node, [p(.72, 0), p(.78, .28 * k), p(1, 0)], [l, l, t], up)
            else:
                T.face(node, [p(0, 0), p(.68, k), p(.5, 0)], [d, t, m], up); T.face(node, [p(.5, 0), p(.58, .48 * k), p(1, 0)], [m, m, t], up)
    def snow(self, T, node, s0, w, h, q=0):
        """pillow of snow on the outer part of the ridge: thin towards the trunk, fat and round at the tip (6 or 4 triangles)"""
        p = self.at; up = (0, 1, 0); s = lambda x: mix(s0, .97, x); a, c, b = p(s0, 0, h * .4), p(s(.6), 0, h), p(s(1), 0, h * .3)
        for k in (-1, 1):
            z = (k > 0) == (rnd(self.a, self.y1) > .5); e = p(s(.72 if z else .54), w * (1.1 if z else .72) * k, h * .5)              # one side longer, so that no two look alike
            if q == 0: g = p(s(.38 if z else .2), w * (.45 if z else .55) * k, h * .5); T.face(node, [a, g, c], [SN, SH, SN], up); T.face(node, [g, e, c], [SH, SH, SN], up)
            else: T.face(node, [a, e, c], [SN, SH, SN], up)
            T.face(node, [e, b, c], [SH, SN, SN], up)
SN, SH = 'fafcff', 'd3e1ee'

def skirt(T, node, n, a0, r0, y0, r1, y1, C, notch=.74, lift=.22):
    """closed zigzag ring behind the boughs, so that nobody looks through the tree; 3 triangles a point"""
    P = lambda r, y, k: V(r * cos(a0 + 2 * pi * k / n), y, r * sin(a0 + 2 * pi * k / n))
    for k in range(n):
        i, i2, v, v2, t = P(r0, y0, k - .5), P(r0, y0, k + .5), P(r1 * notch, mix(y1, y0, lift), k - .5), P(r1 * notch, mix(y1, y0, lift), k + .5), P(r1, y1, k); o = (cos(a0 + 2 * pi * k / n), .6, sin(a0 + 2 * pi * k / n))
        T.face(node, [i, v, t], [C[0], C[1], C[2]], o); T.face(node, [i2, v2, t], [C[0], C[1], C[2]], o); T.face(node, [i, i2, t], [C[0], C[0], C[2]], o)

def star(T, node, c, R, r, d, cols=('ffffff',) * 3):
    """five points, a ridge down every arm, both sides (20 triangles)"""
    c = V(*c); P = [c + V(sin(pi * k / 5), cos(pi * k / 5), 0) * (R if k % 2 == 0 else r) for k in range(10)]
    for z in (d, -d):
        for k in range(10): T.face(node, [c + V(0, 0, z), P[k], P[(k + 1) % 10]], [cols[0], *((cols[1], cols[2]) if k % 2 == 0 else (cols[2], cols[1]))], (0, 0, z), 10)

def trunk(T, node, r, y0, y1, n, C, roots):
    """trunk with root feet"""
    R = lambda k: r * (1.0 if not roots else 1.55 if k % 2 == 0 else 1.12); P = lambda q, y, k: V(q * cos(2 * pi * k / n), y, q * sin(2 * pi * k / n))
    for k in range(n):
        l = k + 1; o = P(1, 0, k + .5)
        if roots: h = mix(y0, y1, .38); T.face(node, [P(R(k), y0, k), P(R(l % n), y0, l), P(r, h, l), P(r, h, k)], [C[0], C[0], C[1], C[1]], o, 40); T.face(node, [P(r, h, k), P(r, h, l), P(r * .92, y1, l), P(r * .92, y1, k)], [C[1], C[1], C[0], C[0]], o, 40)
        else: T.face(node, [P(r * 1.25, y0, k), P(r * 1.25, y0, l), P(r * .92, y1, l), P(r * .92, y1, k)], [C[0], C[0], C[1], C[1]], o, 60)

GREEN = ('16301f', '1f4a30', '2f6f45', '4d9a5c')
FROST = '5f9670'
RED, GOLD = ('ff7a6a', 'd8242a', '8e1218'), ('fff2b0', 'f2b92e', 'a86c12')
def cols(c, m): return [c[0], *([c[1]] * (m - 1)), c[2]]

def big(q):
    T = Tree(); core = 'core'; tiers = []
    ys, rs = [1.05, 3.05, 5.0, 6.75, 8.35, 9.8, 11.15, 12.45], [5.6, 4.8, 4.08, 3.42, 2.8, 2.2, 1.62, 1.08]; ns = [(11, 10, 9, 8, 6, 5, 5, 4), (9, 8, 7, 6, 5, 5, 4, 4), (9, 8, 8, 7, 6, 5, 5, 4)][q]
    trunk(T, core, .62, 0, 2.4 if q else 2.6, (8, 6, 5)[q], ('4a301c', '7a5233'), q < 2)
    if q == 2:                                                                                          # dark inside, so that the gaps between the rings are not empty
        for k in range(5): P = lambda r, y, a: V(r * cos(2 * pi * a / 5), y, r * sin(2 * pi * a / 5)); T.face('foliage', [P(3.6, 2.2, k), P(3.6, 2.2, k + 1), V(0, 14.2, 0)], 'ffffff', P(1, .3, k + .5)); T.face('foliage', [P(3.6, 2.2, k), P(3.6, 2.2, k + 1), V(0, 2.2, 0)], 'ffffff', (0, -1, 0))
    for i, (y, r, n) in enumerate(zip(ys, rs, ns)):
        top = ys[i + 1] + .75 if i < 7 else 14.6; r0 = r * .30 if i < 7 else .14; a0 = i * 1.9
        if q == 2: skirt(T, core, n, a0, r0, top, r, y, (GREEN[1], GREEN[2], FROST))
        else: skirt(T, 'foliage', max(4, round(n * .7)), a0 + pi / n, r0, top - .35, r * .84, y + .05, GREEN[:3])
        for k in range(n):
            a = a0 + 2 * pi * k / n; j = rnd(i, k, 1); R = r * (1 if i == 0 else .97 + .05 * j)
            if q == 2:
                if i < 7 and (k + i) % 3 == 0:
                    c = (cos(a) * r * .95, y - .1, sin(a) * r * .95); node = 'red' if (k + 2 * i) % 2 else 'gold'; T.ball(node, c, .26, 4, 2, ['ffffff'] * 3)
                continue
            b = Bough(a, r0, top, R, y + (.25 * rnd(i, k, 2) if i else 0), r * pi / n * .98, r * .13); b.leaf(T, core, GREEN, 2 - q if i < 5 else 1)
            if j > (.34, .36)[q]: b.snow(T, core, .72 - .42 * j, .30 + .16 * j, (.15, .24)[q], int(i > 0 or q))
            if i < 7 and ((k * 2 + i) % 5 < 2 if q == 0 else (k + i) % 3 == 0):
                p = b.at(.93, 0); s = .27 - .012 * i; e = p - V(0, s * .95, 0); w = (k // 2 + i) % 4; m, f = (4, 6) if q == 0 and i < 2 else (3, 5) if q == 0 else (3, 4)
                if w == 0: T.ball(core, e, s, f, m, cols(RED, m))
                elif w == 1: T.ball(core, e, s, f, m, cols(GOLD, m))
                else: T.ball('red' if w == 2 else 'gold', e, s, f, m, ['ffffff'] * (m + 1))
        if q < 2 and i in ((0, 2, 4), (0, 2))[q]:                                                                 # gold garland: rests on every bough, sags in between
            K = []
            for k in range(n):
                a = a0 + 2 * pi * k / n; b = Bough(a, r0, top, r, y + .1, r * pi / n, r * .13); K.append(b.at(.70, 0, .17)); c = Bough(a + pi / n, r0, top, r, y, 1, 0).at(.66, 0, -.02); 
                if q == 0: K.append(c)
            t = .085; N = len(K)
            for k in range(N):
                A, B = K[k], K[(k + 1) % N]; ring = lambda p: [p + unit(p * (1, 0, 1)) * x + V(0, z, 0) for x, z in ((t, t * .6), (-t, t * .9), (0, -t))]; u, v = ring(A), ring(B); mid = (A + B) / 2
                for s in range(3): l = (s + 1) % 3; g = ('ffe28a', 'f4c542', 'b98218'); T.face(core, [u[s], u[l], v[l], v[s]], [g[s], g[l], g[l], g[s]], (u[s] + u[l] + v[s] + v[l]) / 4 - mid)
    for k in range(5): a = 2 * pi * k / 5; P = lambda r, y, x: V(r * cos(a + x), y, r * sin(a + x)); T.face(core, [P(.34, 13.7, 0), P(.34, 13.7, 2 * pi / 5), V(0, 15.1, 0)], [GREEN[1], GREEN[1], GREEN[3]], P(1, .3, pi / 5))
    star(T, 'star', (0, 15.47, 0), .62, .26, .12)
    return T

def small(q):
    T = Tree(); N = 'tree'; G = ('1d4a33', '2b6b4a', '3c8a5c', '62b077')
    ys, rs = [.32, 1.0, 1.62, 2.24, 2.84, 3.42, 3.98], [1.5, 1.24, 1.03, .82, .62, .46, .33]; ns = [(9, 8, 8, 7, 6, 5, 5), (8, 7, 7, 6, 5, 5, 4), (7, 7, 6, 6, 5, 5, 4)][q]
    trunk(T, N, .2, 0, .8, (8, 6, 5)[q], ('4a301c', '7a5233'), q == 0)
    for i, (y, r, n) in enumerate(zip(ys, rs, ns)):
        top = ys[i + 1] + .28 if i < 6 else 4.75; r0 = r * .3 if i < 6 else .07; a0 = i * 2.2
        if q == 2: skirt(T, N, n, a0, r0, top, r, y, (G[0], G[1], '7db596'))
        else: skirt(T, N, n, a0 + pi / n, r0, top - .1, r * .84, y + .02, G[:3])
        for k in range(n):
            a = a0 + 2 * pi * k / n; j = rnd(i, k, 3); b = Bough(a, r0, top, r * (1 if i == 0 else .97 + .05 * j), y + (.07 * rnd(i, k, 4) if i else 0), r * pi / n * .98, r * .13)
            if q < 2: b.leaf(T, N, G, 2 - q)
            if q < 2 and j > .18: b.snow(T, N, .72 - .46 * j, .32 + .18 * j, (.05, .085)[q], q)
            if i < 6 and (k * 2 + i) % 5 < 2:
                p = b.at(.93, 0); s = .078 - .005 * i; m = (4, 3, 2)[q]; T.ball(N, p - V(0, s * .95, 0), s, (6, 4, 4)[q], m, cols(RED if (k + i) % 2 else GOLD, m))
    for k in range(5): a = 2 * pi * k / 5; P = lambda r, y, x: V(r * cos(a + x), y, r * sin(a + x)); T.face(N, [P(.17, 4.42, 0), P(.17, 4.42, 2 * pi / 5), V(0, 5.16, 0)], [SH, SH, SN], P(1, .3, pi / 5))
    star(T, N, (0, 5.28, 0), .21, .088, .05, ('ffe680', 'f7c93a', 'd9971e'))
    return T

if __name__ == '__main__':
    for n in ('xmas_tree_big', 'xmas_tree_small'):
        for q, e in enumerate(('', '_mid', '_far')):
            if not [a for a in sys.argv[1:] if a != '-v'] or n + e in sys.argv[1:]: save((big if 'big' in n else small)(q), n + e)
