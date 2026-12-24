"""Mesh kit for the wartime harbour set (taiwan-lowpoly): coloured polygons in, one glb out, with named nodes, baked vertex shading and looping clips.
Metres, y up, front +z. Needs `pip install bpy` (its ray caster does the soft shadows)."""
import json, math, random, struct
import numpy as np
import bpy  # noqa: F401  (makes mathutils importable)
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def lin(c):
    """'#rrggbb' or an (r, g, b) already linear -> linear rgb"""
    if not isinstance(c, str): return np.array(c, float)
    v = np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
def rot(rx=0, ry=0, rz=0):
    a, b, c = np.radians([rx, ry, rz]); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    return Y @ X @ np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
def quat(rx=0, ry=0, rz=0):
    from mathutils import Matrix
    q = Matrix(rot(rx, ry, rz).tolist()).to_quaternion(); return [q.x, q.y, q.z, q.w]

MATS = {'Paint': dict(rough=.92), 'Metal': dict(rough=.55, metal=.35), 'Glow': dict(unlit=1), 'Haze': dict(unlit=1, blend=1), 'Glass': dict(rough=.3), 'Lit': dict(emissive=[1, .62, .25])}
ICO = None
def ico(sub):
    """unit icosphere"""
    t = (1 + 5 ** .5) / 2; V = [np.array(v, float) / math.hypot(1, t) for v in [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(sub):
        mid, G = {}, []
        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid: v = V[a] + V[b]; mid[k] = len(V); V.append(v / np.linalg.norm(v))
            return mid[k]
        for a, b, c in F: x, y, z = m(a, b), m(b, c), m(c, a); G += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        F = G
    return V, F

class Model:
    def __init__(self, lod=0, seed=1):
        self.lod, self.r, self.T, self.node, self.mat, self.smooth = lod, random.Random(seed), [np.eye(4)], 'body', 'Paint', 0
        self.tris, self.pivot, self.clips, self.order = [], {}, {}, []   # tri: node, material, 3 points, 3 colours, crease
        self.alpha = 1.; self.rest = {}            # rest: node -> quaternion it stands at
    # where and what
    def part(self, name, pivot=(0, 0, 0), mat=None): self.node = name; self.pivot.setdefault(name, tuple(pivot)); self.mat = mat or 'Paint'; return self
    class _At:
        def __init__(s, m, M): s.m, s.M = m, M
        def __enter__(s): s.m.T.append(s.m.T[-1] @ s.M)
        def __exit__(s, *a): s.m.T.pop()
    def at(self, p=(0, 0, 0), r=(0, 0, 0), s=1):
        M = np.eye(4); M[:3, :3] = rot(*r) * s; M[:3, 3] = p; return Model._At(self, M)
    def vary(self, c, k=.12): return np.clip(lin(c) * (1 + self.r.uniform(-k, k)), 0, 1)
    # shapes
    def poly(self, pts, col, crease=None):
        """convex, counter-clockwise from outside; col: one colour, or one per point"""
        M = self.T[-1]; P = [(M @ np.array([*p, 1.]))[:3] for p in pts]; one = isinstance(col, str) or np.ndim(col) == 1 and not isinstance(col[0], (str, tuple, list, np.ndarray))
        C = [lin(col)] * len(P) if one else [lin(c) for c in col]
        for i in range(1, len(P) - 1):
            t = [P[0], P[i], P[i + 1]]
            if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-9: self.tris.append((self.node, self.mat, t, [(*c, self.alpha) if len(c) == 3 else c for c in (C[0], C[i], C[i + 1])], self.smooth if crease is None else crease))
    def box(self, c, s, col, r=(0, 0, 0), bev=0, top=1, skip=''):
        """top: size of the upper end; skip: faces to leave out, from 'xXyYzZ' (capital = positive side)"""
        with self.at(c, r):
            x, y, z = [v / 2 for v in s]; b = min(bev, x * .9, y * .9, z * .9) if self.lod == 0 else 0
            if b <= 0:
                q = lambda a, h, d: (a * x * (top if h > 0 else 1), h * y, d * z * (top if h > 0 else 1))
                for k, F in {'Z': ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), 'z': ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)), 'X': ((1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1)), 'x': ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)), 'Y': ((-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1)), 'y': ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1))}.items():
                    if k not in skip: self.poly([q(*f) for f in F], col)
                return
            H, S = np.array([x, y, z]), 1
            def v(sg, ax):   # corner of face `ax`, pulled in on the two other axes
                p = np.array(sg) * H; p[[i for i in range(3) if i != ax]] -= np.array([sg[i] * b for i in range(3) if i != ax])
                if sg[1] > 0: p[0] *= top; p[2] *= top
                return tuple(p)
            def face(P, n):
                a, c2, d = map(np.array, P[:3])
                if np.dot(np.cross(c2 - a, d - a), n) < 0: P = P[::-1]
                self.poly(P, col)
            for ax in range(3):
                u, w = [i for i in range(3) if i != ax]
                for sg in (-1, 1):
                    n = np.zeros(3); n[ax] = sg; P = []
                    for a, d in ((-1, -1), (1, -1), (1, 1), (-1, 1)): g = [0, 0, 0]; g[ax], g[u], g[w] = sg, a, d; P.append(v(g, ax))
                    face(P, n)
                for a in (-1, 1):
                    for d in (-1, 1):           # the 12 edges
                        g0, g1 = [0, 0, 0], [0, 0, 0]; g0[u] = g1[u] = a; g0[w] = g1[w] = d; g0[ax], g1[ax] = -1, 1; n = np.zeros(3); n[u], n[w] = a, d
                        face([v(g0, u), v(g1, u), v(g1, w), v(g0, w)], n)
            for g in [(a, d, e) for a in (-1, 1) for d in (-1, 1) for e in (-1, 1)]: face([v(g, 0), v(g, 1), v(g, 2)], np.array(g))
    def beam(self, a, b, w, h, col, bev=0, up=(0, 1, 0), skip=''):
        """square timber from a to b"""
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); z = d / L; up = np.array(up, float)
        if abs(z @ up) > .98: up = np.array([1., 0, 0])
        x = np.cross(up, z); x /= np.linalg.norm(x); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, (a + b) / 2
        with Model._At(self, M): self.box((0, 0, 0), (w, h, L), col, bev=bev, skip=skip)
    def tube(self, pts, rad, n, col, caps=True, crease=50, twist=0, sq=1):
        """round bar through points; rad and col: one, or one per point; sq: flatten"""
        n = max(3, n if self.lod == 0 else (n * 2 + 2) // 3 if self.lod == 1 else n // 2); P = [np.array(p, float) for p in pts]; k = len(P)
        rad = [rad] * k if np.isscalar(rad) else rad; cols = [col] * k if isinstance(col, (str, np.ndarray)) else col; R = []; ref = None
        for i in range(k):
            d = P[min(i + 1, k - 1)] - P[max(i - 1, 0)]; d /= np.linalg.norm(d)
            u = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0]) if ref is None else ref - d * (ref @ d); u /= np.linalg.norm(u); ref = u; v = np.cross(d, u)
            R.append([P[i] + rad[i] * (math.cos(t) * u + sq * math.sin(t) * v) for t in [2 * math.pi * j / n + twist * i for j in range(n)]])
        for i in range(k - 1):
            for j in range(n): m = (j + 1) % n; self.poly([R[i][j], R[i][m], R[i + 1][m], R[i + 1][j]], [cols[i], cols[i], cols[i + 1], cols[i + 1]], crease)
        if caps:
            if rad[0] > 1e-4: self.poly(R[0][::-1], cols[0], 20)
            if rad[-1] > 1e-4: self.poly(R[-1], cols[-1], 20)
    def lathe(self, prof, n, col, c=(0, 0, 0), axis='y', crease=40):
        """[(radius, height)] bottom to top around an axis; col: one or one per point"""
        A = {'y': lambda h: (0, h, 0), 'x': lambda h: (h, 0, 0), 'z': lambda h: (0, 0, h)}[axis]; n = max(5, n if self.lod == 0 else n * 2 // 3 if self.lod == 1 else n // 2)
        E = {'y': ((0, 0, 1), (1, 0, 0)), 'x': ((0, 1, 0), (0, 0, 1)), 'z': ((1, 0, 0), (0, 1, 0))}[axis]; u, v = map(np.array, E); C = np.array(c, float); cols = [col] * len(prof) if isinstance(col, (str, np.ndarray)) else col
        R = [[C + np.array(A(h)) + r * (math.cos(2 * math.pi * j / n) * u + math.sin(2 * math.pi * j / n) * v) for j in range(n)] for r, h in prof]
        for i in range(len(R) - 1):
            for j in range(n): m = (j + 1) % n; self.poly([R[i][j], R[i][m], R[i + 1][m], R[i + 1][j]], [cols[i], cols[i], cols[i + 1], cols[i + 1]], crease)
        if prof[0][0] > 1e-4: self.poly(R[0][::-1], cols[0], 20)
        if prof[-1][0] > 1e-4: self.poly(R[-1], cols[-1], 20)
    def blob(self, c, r, col, sub=1, rough=.18, sq=(1, 1, 1), crease=0, low=None, flat=None):
        """lumpy ball; low: colour of the underside; flat: cut off below this height"""
        V, F = ico(max(0, sub - (self.lod > 1))); s = [r * (1 + self.r.uniform(-rough, rough)) for _ in V]; P = [np.array(c) + v * k * np.array(sq) for v, k in zip(V, s)]
        if flat is not None: P = [np.array([p[0], max(p[1], flat), p[2]]) for p in P]
        a = lin(col); b = a if low is None else lin(low)
        C = [b + (a - b) * min(1, max(0, (v[1] + .7) / 1.1)) for v in V]
        for f in F: self.poly([P[i] for i in f], [C[i] for i in f], crease)
    def blocks(self, w, h, th, solid=None, col='#888888', bw=.75, bh=.3, back=None, k=.13, edge=None, holes=(), cap=None):
        """staggered masonry in the x-y plane, centred on x, front at z = th/2; only visible faces are made.
        holes: straight openings (x0, x1, y0, y1); cap(x): straight or bent top line; solid(x, y): False where it has crumbled (blocks left hanging in the air fall too); back: colour of the inside"""
        if self.lod: bw, bh = bw * (2 if self.lod == 1 else 3), bh * (2 if self.lod == 1 else 3)
        ny = max(1, round(h / bh)); Y = sorted({round(i * h / ny, 4) for i in range(ny + 1)} | {round(y, 4) for q in holes for y in q[2:] if 0 < y < h}); edge = edge or col; z = th / 2; rows = []
        for i, (y0, y1) in enumerate(zip(Y, Y[1:])):
            hs = [q for q in holes if q[2] < (y0 + y1) / 2 < q[3]]; xs = [-w / 2]; x = -w / 2 + (bw / 2 if round(y0 / h * ny) % 2 else bw)
            while x < w / 2 - bw * .2: xs.append(x); x += bw
            xs = {round(v, 4) for v in xs + [w / 2] + [v for q in hs for v in q[:2] if -w / 2 < v < w / 2]}
            if cap:
                g = np.linspace(-w / 2, w / 2, 161); c = [cap(v) for v in g]
                for p, q, cp, cq in zip(g, g[1:], c, c[1:]):
                    for y in (y0, y1):
                        if (cp - y) * (cq - y) < 0: xs.add(round(p + (q - p) * (y - cp) / (cq - cp), 4))
                j = int(np.argmax(c)); xs |= {round(g[j], 4)} if y0 < c[j] < y1 else set()
            row = []; xs = sorted(xs)
            for a, b in zip(xs, xs[1:]):
                if b - a < 1e-3 or any(q[0] < (a + b) / 2 < q[1] for q in hs): continue
                ya, yb = (min(y1, cap(a)), min(y1, cap(b))) if cap else (y1, y1)
                if max(ya, yb) - y0 < 1e-3: continue
                if solid:
                    if not solid((a + b) / 2, (y0 + y1) / 2): continue
                    held = sum(max(0, min(b, d) - max(a, c)) for c, d, *_ in rows[-1]) if rows else b - a
                    held += sum(max(0, min(b, q[1]) - max(a, q[0])) for q in holes if abs(q[3] - y0) < 1e-3)
                    if held < .45 * (b - a): continue
                row.append((a, b, max(ya, y0), max(yb, y0)))
            rows.append(row)
        def open_(i, a, b):            # is any of this stretch free in row i
            return not 0 <= i < len(rows) or sum(max(0, min(b, d) - max(a, c)) for c, d, *_ in rows[i]) < (b - a) * .98
        for i, row in enumerate(rows):
            y0 = Y[i]
            for j, (a, b, ya, yb) in enumerate(row):
                c, e = self.vary(col, k), self.vary(edge, k)
                self.poly([(a, y0, z), (b, y0, z), (b, yb, z), (a, ya, z)], c); self.poly([(b, y0, -z), (a, y0, -z), (a, ya, -z), (b, yb, -z)], self.vary(back or col, k))
                if not j or row[j - 1][1] < a - 1e-3: self.poly([(a, y0, -z), (a, y0, z), (a, ya, z), (a, ya, -z)], e)
                if j == len(row) - 1 or row[j + 1][0] > b + 1e-3: self.poly([(b, y0, z), (b, y0, -z), (b, yb, -z), (b, yb, z)], e)
                if ya < Y[i + 1] - 1e-3 or yb < Y[i + 1] - 1e-3 or open_(i + 1, a, b): self.poly([(a, ya, z), (b, yb, z), (b, yb, -z), (a, ya, -z)], e)
                if i and open_(i - 1, a, b): self.poly([(a, y0, -z), (b, y0, -z), (b, y0, z), (a, y0, z)], e)
    def rubble(self, n, area, cols, size=(.08, .3), height=lambda x, z: 0, brick=True):
        """loose bricks and stones in an ellipse area (rx, rz), sitting on a height"""
        for _ in range(n if self.lod == 0 else n // 3 if self.lod == 1 else n // 8):
            t, q = self.r.uniform(0, 6.283), self.r.random() ** .6; x, z = area[0] * q * math.cos(t), area[1] * q * math.sin(t); s = self.r.uniform(*size) * (1.5 if self.lod else 1); col = self.vary(self.r.choice(cols), .25)
            self.box((x, height(x, z) + s * .25, z), (s, s * .5, s * .55) if brick else (s, s * self.r.uniform(.4, .9), s * self.r.uniform(.6, 1)), col, (self.r.uniform(-28, 28), self.r.uniform(0, 360), self.r.uniform(-28, 28)), top=1 if brick else .7)
    # finishing
    def shade(self, f):
        """f(point, colour) -> colour, for soot, wet lines, dust"""
        self.tris = [(n, m, P, [(*np.clip(f(p, np.array(c[:3])), 0, 1), c[3]) for p, c in zip(P, C)] if m in ('Paint', 'Metal') else C, k) for n, m, P, C, k in self.tris]
    def split(self, L):
        """cut long edges so shading has points to land on; shared edges are cut the same way"""
        if self.lod: return
        out, todo = [], list(self.tris)
        while todo:
            n, m, P, C, k = todo.pop(); e = [np.linalg.norm(P[(i + 1) % 3] - P[i]) for i in range(3)]; i = max(range(3), key=lambda q: round(e[q], 5))
            if e[i] <= L or m not in ('Paint', 'Metal'): out.append((n, m, P, C, k)); continue
            a, b, c = i, (i + 1) % 3, (i + 2) % 3; mp, mc = (P[a] + P[b]) / 2, tuple((np.array(C[a]) + np.array(C[b])) / 2)
            todo += [(n, m, [P[a], mp, P[c]], [C[a], mc, C[c]], k), (n, m, [mp, P[b], P[c]], [mc, C[b], C[c]], k)]
        self.tris = out
    def ao(self, reach=1.5, ground=True, power=.8, rays=24):
        """darken corners and undersides"""
        S = [t for t in self.tris if t[1] in ('Paint', 'Metal')]
        if not S: return
        V = [Vector(p) for t in S for p in t[2]]; bvh = BVHTree.FromPolygons(V, [(i, i + 1, i + 2) for i in range(0, len(V), 3)]); g = (1 + 5 ** .5) / 2
        D = [Vector((math.sqrt(1 - y * y) * math.cos(a), y, math.sqrt(1 - y * y) * math.sin(a))) for i in range(rays * 2) for y, a in [(1 - (i + .5) / rays, 6.28318 * i / g)]]; memo = {}
        for q, t in enumerate(self.tris):
            if t[1] not in ('Paint', 'Metal'): continue
            P = t[2]; n = np.cross(P[1] - P[0], P[2] - P[0]); n = n / np.linalg.norm(n); c = sum(P) / 3; N = Vector(n); C = []
            for p, col in zip(P, t[3]):
                k = (*np.round(p, 3), *np.round(n, 1))
                if k not in memo:
                    o = Vector(p + (c - p) * .06 + n * .004); s = w = 0
                    for d in D:
                        cs = d.dot(N)
                        if cs < .08: continue
                        h = bvh.ray_cast(o, d, reach)[3]; w += cs
                        if ground and d.y < -.02: gd = max(0, o.y) / -d.y; h = min(h or 9e9, gd) if gd < reach else h
                        s += cs * (1 if h is None else min(1, h / reach) ** .7)
                    memo[k] = (s / w if w else 1) ** power
                C.append((*(np.array(col[:3]) * (.22 + .78 * memo[k])), col[3]))
            self.tris[q] = (*t[:3], C, t[4])
    def clip(self, name, dur, tracks):
        """tracks: {(node, 'translation' | 'rotation' | 'scale'): [(time, value)]}; translation is an offset from the node's place"""
        self.clips[name] = (dur, tracks)
    def save(self, path):
        near, FN = {}, []; key = lambda p: tuple(np.round(p * 2e3).astype(int))
        for i, t in enumerate(self.tris):
            f = np.cross(t[2][1] - t[2][0], t[2][2] - t[2][0]); FN.append(f)
            if t[4]: [near.setdefault((t[0], key(p)), []).append(i) for p in t[2]]
        G = {}
        for i, (node, mat, P, C, cr) in enumerate(self.tris):
            V, X, seen = G.setdefault(node, {}).setdefault(mat, ([], [], {})); fi = FN[i] / np.linalg.norm(FN[i]); o = np.array(self.pivot.get(node, (0, 0, 0)))
            for p, c in zip(P, C):
                n = fi if not cr else sum(FN[j] for j in set(near[(node, key(p))]) if fi @ FN[j] / np.linalg.norm(FN[j]) >= math.cos(math.radians(cr))); n = n / np.linalg.norm(n)
                k = (*np.round(p, 4), *np.round(n, 2), *np.round(c, 3))
                if k not in seen: seen[k] = len(V); V.append((*(p - o), *n, *c))
                X.append(seen[k])
        W = Writer(); mats, nodes, meshes = [], [], []; ids = {}
        for node, ms in G.items():
            prim = []
            for mat, (V, X, _) in ms.items():
                if mat not in ids: ids[mat] = len(mats); mats.append(material(mat))
                V = np.array(V); prim.append({'attributes': {'POSITION': W.add(V[:, :3], 'VEC3', box=True), 'NORMAL': W.add(V[:, 3:6], 'VEC3'), 'COLOR_0': W.add(V[:, 6:10], 'VEC4', 'u16n')}, 'indices': W.index(X), 'material': ids[mat]})
            ids[('n', node)] = len(nodes); nodes.append({'name': node, 'mesh': len(meshes), 'translation': [float(v) for v in self.pivot.get(node, (0, 0, 0))], **({'rotation': self.rest[node]} if node in self.rest else {})}); meshes.append({'name': node, 'primitives': prim})
        an = []
        for name, (dur, tr) in self.clips.items():
            S, H = [], []
            for (node, prop), K in tr.items():
                off = np.array(self.pivot.get(node, (0, 0, 0))) if prop == 'translation' else 0; H.append({'sampler': len(S), 'target': {'node': ids[('n', node)], 'path': prop}})
                S.append({'input': W.add(np.array([[k[0]] for k in K]), 'SCALAR', box=True, target=None), 'output': W.add(np.array([np.array(k[1]) + off for k in K]), 'VEC4' if prop == 'rotation' else 'VEC3', target=None), 'interpolation': 'LINEAR'})
            an.append({'name': name, 'samplers': S, 'channels': H})
        W.write(path, dict(scenes=[{'nodes': list(range(len(nodes)))}], nodes=nodes, meshes=meshes, materials=mats, **({'animations': an} if an else {})))
        A = np.array([p for t in self.tris if t[1] != 'Haze' for p in t[2]] or [p for t in self.tris for p in t[2]]); return len(self.tris), A.min(0), A.max(0)

def material(m):
    d = MATS[m]; o = {'name': m, 'pbrMetallicRoughness': {'metallicFactor': d.get('metal', 0), 'roughnessFactor': d.get('rough', 1)}}
    if d.get('unlit'): o['extensions'] = {'KHR_materials_unlit': {}}
    if d.get('blend'): o['alphaMode'] = 'BLEND'; o['doubleSided'] = True
    if d.get('emissive'): o['emissiveFactor'] = d['emissive']
    return o

class Writer:
    def __init__(self): self.b, self.v, self.a = b'', [], []
    def raw(self, B, target): self.v.append({'buffer': 0, 'byteOffset': len(self.b), 'byteLength': len(B), **({'target': target} if target else {})}); self.b += B + b'\0' * (-len(B) % 4); return len(self.v) - 1
    def add(self, V, typ, fmt='f', box=False, target=34962):
        V = np.asarray(V, float); B = {'f': lambda: V.astype('<f4'), 'u16n': lambda: np.round(np.clip(V, 0, 1) * 65535).astype('<u2'), 'u8': lambda: V.astype('u1')}[fmt]()
        a = {'bufferView': self.raw(B.tobytes(), target), 'componentType': {'f': 5126, 'u16n': 5123, 'u8': 5121}[fmt], 'count': len(V), 'type': typ, **({'normalized': True} if fmt == 'u16n' else {})}
        if box: B = B.astype(float); a['min'], a['max'] = B.min(0).tolist(), B.max(0).tolist()
        self.a.append(a); return len(self.a) - 1
    def index(self, X): big = max(X) > 65534; self.a.append({'bufferView': self.raw(np.array(X, '<u4' if big else '<u2').tobytes(), 34963), 'componentType': 5125 if big else 5123, 'count': len(X), 'type': 'SCALAR'}); return len(self.a) - 1
    def write(self, path, d):
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/harbor'}, 'scene': 0, **d, 'accessors': self.a, 'bufferViews': self.v, 'buffers': [{'byteLength': len(self.b)}]}
        if any('KHR_materials_unlit' in m.get('extensions', {}) for m in d.get('materials', [])): j['extensionsUsed'] = ['KHR_materials_unlit']
        s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
        open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(self.b)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(self.b), b'BIN\0') + self.b)
