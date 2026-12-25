"""Scaling ladder and its wheeled base (issues 12, 36).  python3 tools/siege/ladders.py [ladder|ladder_cart]
The game multiplies vertex colour x its 2x2 picture atlas x one brown tint (#8a6a44), front faces only. So: colours here are display values made for that tint
(iron is bluish to come out grey), uv points into an atlas cell: WOOD = tex/wood.jpg (ten planks side by side, grain along v), PLAIN = grey noise.
<<<<<<< HEAD
TEXCOORD_1 lies on our own trim sheet mods/tex/ladder.webp (ladders_paint.py). The game ignores it until it is hooked up: uv = uv2, map = that picture, vertex colours and tint stay.
=======
TEXCOORD_1 lies on our own trim sheet lowpoly/tex/ladder.webp (ladders_paint.py). The game ignores it until it is hooked up: uv = uv2, map = that picture, vertex colours and tint stay.
>>>>>>> origin/main
Fixed by the game: rungs at y = .35 + .4 n, rails at x = +-.42, rail length 12.6, climbers on the +z side, wall on the -z side."""
import json, math, os, random, struct, sys
import where
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbkit import Mesh
from ladders_paint import ROWS, ENDS
<<<<<<< HEAD
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../games/army-at-the-walls/mods')
=======
OUT = None
>>>>>>> origin/main
WOOD, HIDE, PLAIN = (0, .5), (.5, .5), (.5, 0)
OAK, OAK2, END, ROPE, IRON, HOOK = (.82, .94, 1.13), (.69, .79, .95), (.92, .96, .98), (1.34, 1.68, 2.05), (.60, .75, 1.10), (.80, 1.00, 1.44)
A = np.array

class Painted(Mesh):
    """Mesh + a colour per corner and atlas uv. self.c = colour, or a function point -> colour."""
    def __init__(self, seed=1): super().__init__(); self.cols = []; self.uv2 = []; self.mat = None; self.c = OAK; self.tile = WOOD; self.rnd = random.Random(seed); self.rnd2 = random.Random(seed + 50); self.shift = 0
    def sheet(self, raw, pts):
        """place on the trim sheet; raw: the uv before it goes into the atlas cell. self.mat = (row, function raw -> along, across); None = timber face, or sawn end / iron by colour"""
        if self.mat: row, f = self.mat; q = [f(u, v) for u, v in raw]
        elif self.tile == WOOD: k = math.floor(sum(u for u, _ in raw) / len(raw) * 10 + 1e-6); row = f'wood{(k * 5 + self.shift) % 6}'; q = [(v * .8 + self.shift * .137, (u * 10 - k - .1) / .8) for u, v in raw]
        else:
            lo, hi = A(raw).min(0), A(raw).max(0); row = 'end'; e = self.rnd2.randrange(ENDS); q = [((e + .04 + .92 * (u - lo[0]) / max(hi - lo)) / ENDS, .04 + .92 * (v - lo[1]) / max(hi - lo)) for u, v in raw]
        y, h = ROWS[row]; return [(a, (y + .5 + (h - 1) * min(1, max(0, b))) / 1024) for a, b in q]
    def poly(self, pts, uvs=None, crease=40, nrm=None):
        n = len(self.tris)
        if uvs is None:                                    # end grain, iron, rope: flat projection on the main plane, 1 m = 1 cell
            q = A(pts, float); k = np.argmax(abs(np.cross(q[1] - q[0], q[2] - q[0]))); ax = [i for i in range(3) if i != k]; q = q[:, ax] - q[:, ax].min(0); o = self.rnd.random() * .4; uvs = [(o + a, o + b) for a, b in q]
        w = self.sheet(uvs, pts); uvs = [(self.tile[0] + .012 + .476 * min(1, max(0, u)), self.tile[1] + .012 + .476 * min(1, max(0, v))) for u, v in uvs]
        super().poly(pts, uvs, crease, nrm); c = [self.c(A(p)) if callable(self.c) else self.c for p in pts]
        for i in range(1, len(self.tris) - n + 1): self.cols.append((c[0], c[i], c[i + 1])); self.uv2.append((w[0], w[i], w[i + 1]))
    def beam(self, a, b, w, h, up=(0, 0, 1), segs=1, bev=.012, caps=(1, 1), tone=OAK, end=END, wob=0, sag=0):
        """hewn timber from a to b, w across, h along `up`, eight-sided when bev > 0; one plank of the picture per face, grain along it"""
        a, b, up = A(a, float), A(b, float), A(up, float); L = np.linalg.norm(b - a); d = (b - a) / L; up = up - d * (up @ d); up /= np.linalg.norm(up); s = np.cross(up, d)
        x, y = w / 2, h / 2; prof = [(x, -y + bev), (x, y - bev), (x - bev, y), (-x + bev, y), (-x, y - bev), (-x, -y + bev), (-x + bev, -y), (x - bev, -y)] if bev else [(x, -y), (x, y), (-x, y), (-x, -y)]
        j = 1 + self.rnd.uniform(-.07, .07); base = tuple(v * j for v in tone); R = []; n = len(prof); v0 = self.rnd.random() * .5 if segs == 1 and L < .7 else 0
        for i in range(segs + 1):
            t = i / segs; o = (s * self.rnd.uniform(-wob, wob) + up * self.rnd.uniform(-wob, wob)) if 0 < i < segs else 0
            R.append([tuple(a + d * L * t + o + s * p + up * q - A([0, sag * 4 * t * (1 - t), 0])) for p, q in prof])
        ln = max(1.4, L / segs); keep = self.c, self.tile, self.mat; self.shift = self.rnd2.randrange(6); self.tile, self.mat = (PLAIN, ('hook', lambda u, v: (v * .2, u * 10 % 1))) if tone == IRON else (WOOD, None); self.c = self.shade(base)
        for i in range(segs):
            va, vb = (v0, v0 + L / segs / ln); 
            if i % 2: va, vb = vb, va
            for k in range(n):
                pl = (k * 3 + i // 2 * 0 + int(abs(a[0] * 7 + a[1] * 5))) % 10; ua, ub = (pl + .1) / 10, (pl + .9) / 10
                if bev and k % 2: ua, ub = (pl + .1) / 10, (pl + .3) / 10
                m = (k + 1) % n; self.poly([R[i][k], R[i][m], R[i + 1][m], R[i + 1][k]], [(ua, va), (ub, va), (ub, vb), (ua, vb)], 30)
        self.c, self.tile, self.mat = self.shade(end), PLAIN, self.mat
        if caps[0]: self.poly(R[0][::-1], None, 10)
        if caps[1]: self.poly(R[-1], None, 10)
        self.c, self.tile, self.mat = keep; return self
    def shade(self, base): f = self.dirt; return lambda p: tuple(v * k for v, k in zip(base, f(p)))
    dirt = staticmethod(lambda p: (1, 1, 1))
    def tube(self, P, r, n=5, tone=ROPE, tip=0, cap=False):
        """round bar or rope along points P; tip: length of a point at the far end"""
        P = [A(p, float) for p in P]; r = r if isinstance(r, (list, tuple)) else [r] * len(P); rows = []; prev = None
        for i, p in enumerate(P):
            d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; d /= np.linalg.norm(d)
            u = prev if prev is not None else (A([1., 0, 0]) if abs(d[0]) < .8 else A([0, 0, 1.])); u = u - d * (u @ d); u /= np.linalg.norm(u); prev = u; v = np.cross(d, u)
            rows.append([tuple(p + r[i] * (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * v)) for k in range(n + 1)])
        if tip: rows.append([tuple(P[-1] + d * tip)] * (n + 1))
        self.c, self.tile = self.shade(tone), WOOD if tone == ROPE else PLAIN; keep = self.mat; l = [0]
        for p, q in zip(P, P[1:]): l.append(l[-1] + np.linalg.norm(q - p))
        if tip: l.append(l[-1] + tip)
        iron = tone in (IRON, HOOK); k = 1 if iron else .333; j = self.rnd2.random(); self.mat = ('hook' if iron else 'rope' if tone == ROPE else 'wood2', lambda u, v: (v * 4 / (.9 if iron else .77) + j, (u - .01) / .08 * k))
        self.grid(rows, [[(.01 + .08 * q / n, a / 4) for q in range(n + 1)] for a in l], 80, True); self.mat = keep; self.tile = PLAIN
        if cap: self.poly(rows[0][:n][::-1], None, 10); self.poly(rows[-1][:n], None, 10)
    def band(self, c, w, h, t, tone=IRON, axis=1, grow=.006):
        """iron strap round a timber lying along `axis`; w, h: the timber's section; t: strap width"""
        i, j = [(1, 2), (2, 0), (0, 1)][axis]; w, h = w / 2 + grow, h / 2 + grow; Q = [(w, -h), (w, h), (-w, h), (-w, -h), (w, -h)]; rows = []
        for e in (-1, 1):
            r = []
            for x, y in Q: p = A(c, float); p[i] += x; p[j] += y; p[axis] += e * t / 2; r.append(tuple(p))
            rows.append(r)
        self.c, self.tile = self.shade(tone), PLAIN; keep = self.mat; j = self.rnd2.random(); self.mat = ('iron', lambda u, v: (u + j, v)); d = [0, h, h + w, 2 * h + w, 2 * h + 2 * w]
        self.grid(rows, [[(2 * a, e) for a in d] for e in (0, 1)], 20, True); self.mat = keep
    def nail(self, p, d, r=.014):
        d = A(d, float); u = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); v = np.cross(d, u); p = A(p, float); R = [tuple(p + r * (math.cos(k * math.pi / 2) * u + math.sin(k * math.pi / 2) * v)) for k in range(4)]
        self.c, self.tile = self.shade(tuple(v * 1.15 for v in IRON)), PLAIN; keep = self.mat; self.mat = ('hook', lambda u, v: (u, v))
        for k in range(4): self.poly([R[k], R[(k + 1) % 4], tuple(p + d * r * .7)], None, 80)
        self.mat = keep
    def ao(self, reach=.5, rays=48, k=.75):
        """darken corners that other parts close in on: rays from every corner, brute force"""
        self.normals(); T = A([t[0] for t in self.tris], float); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; e1, e2, o0 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0], T[:, 0]
        g = np.arange(rays) + .5; ph = math.pi * (1 + 5 ** .5) * g; z = 1 - g / rays; S = np.stack([np.sqrt(1 - z * z) * np.cos(ph), np.sqrt(1 - z * z) * np.sin(ph), z], 1); memo = {}; ctr = T.mean(1); rad = np.linalg.norm(T - ctr[:, None], axis=2).max(1)
        for i, t in enumerate(self.tris):
            n = N[i]; u = np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); D = S[:, :1] * u + S[:, 1:2] * np.cross(n, u) + S[:, 2:] * n; new = []
            for p, c in zip(t[0], self.cols[i]):
                key = (tuple(np.round(p, 4)), tuple(np.round(n, 1)))
                if key not in memo:
                    q = A(p) + (ctr[i] - A(p)) * .06 + n * .003; m = np.linalg.norm(ctr - q, axis=1) < reach + rad; a, b, o = e1[m], e2[m], q - o0[m]
                    P = np.cross(D[:, None], b[None]); det = (P * a).sum(2); det = np.where(abs(det) < 1e-12, 1e-12, det); U = (P * o).sum(2) / det; Q = np.cross(o, a); V = (D[:, None] * Q).sum(2) / det; W = (b * Q).sum(1) / det
                    hit = (U > 0) & (V > 0) & (U + V < 1) & (W > 1e-4) & (W < reach); near = np.where(hit, 1 - W / reach, 0).max(1); w = S[:, 2]; memo[key] = 1 - k * (near * w).sum() / w.sum()
                new.append(tuple(v * memo[key] for v in c))
            self.cols[i] = tuple(new)
    def save(self, path, name):
        V, I = [], []; out = {}; nor = self.normals()
        for t, c, n3, w3 in zip(self.tris, self.cols, nor, self.uv2):
            for p, uv, col, n, w in zip(t[0], t[1], c, n3, w3):
                lin = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in col]; v = (*p, *n, *lin, *uv, *w); k = tuple(np.round(v, 4))
                if k not in out: out[k] = len(V); V.append(v)
                I.append(out[k])
        V = A(V, np.float32); I = A(I, np.uint16); assert len(V) < 65535; parts = [V[:, :3], V[:, 3:6], V[:, 6:9], V[:, 9:11], V[:, 11:], I]; views, off, raw = [], 0, b''
        for i, q in enumerate(parts): b = q.tobytes(); views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), 'target': 34963 if i == 5 else 34962}); b += b'\0' * (-len(b) % 4); raw += b; off += len(b)
        acc = [{'bufferView': i, 'componentType': 5126, 'count': len(V), 'type': t} for i, t in enumerate(('VEC3', 'VEC3', 'VEC3', 'VEC2', 'VEC2'))] + [{'bufferView': 5, 'componentType': 5123, 'count': len(I), 'type': 'SCALAR'}]; acc[0].update(min=V[:, :3].min(0).tolist(), max=V[:, :3].max(0).tolist())
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}], 'materials': [{'name': 'Paint', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 1}}],
             'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2, 'TEXCOORD_0': 3, 'TEXCOORD_1': 4}, 'indices': 5, 'material': 0}]}], 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': off}]}
        js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + off) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', off, b'BIN\0') + raw)
        print(f'{name}: {len(I) // 3} triangles, {len(V)} vertices, box {V[:, :3].min(0).round(3)} {V[:, :3].max(0).round(3)}')
    def normals(self):
        keep = [i for i, t in enumerate(self.tris) if np.linalg.norm(np.cross(np.subtract(t[0][1], t[0][0]), np.subtract(t[0][2], t[0][0]))) > 1e-10]; self.tris = [self.tris[i] for i in keep]; self.cols = [self.cols[i] for i in keep]; self.uv2 = [self.uv2[i] for i in keep]
        F = [np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0])) for p, *_ in self.tris]; U = [f / np.linalg.norm(f) for f in F]; near = {}; key = lambda p: tuple(np.round(A(p) * 1e4).astype(int)); out = []
        for i, t in enumerate(self.tris):
            for p in t[0]: near.setdefault(key(p), set()).add(i)
        for i, (P, _, crease, nrm) in enumerate(self.tris):
            c = math.cos(math.radians(min(crease, 179))); r = []
            for p in P: n = A(nrm, float) if nrm is not None else sum(F[j] for j in near[key(p)] if U[i] @ U[j] >= c - 1e-6); r.append(n / np.linalg.norm(n))
            out.append(r)
        return out

def ladder():
    """two spliced poles, 31 rungs let into them and lashed crosswise, iron hooks that bite the parapet. 12.6 long."""
    m = Painted(12); L = 12.6; X = .42; W, H = .11, .14
    def dirt(p):                                           # foot muddy, middle handled, head sooty; slow blotches
        s = p[1]; k = .86 + .10 * math.sin(s * 2.1 + p[0] * 5) + .06 * math.sin(s * 5.3 + p[2] * 20); mud = max(0, 1 - s / 1.1); top = max(0, (s - 11) / 1.6); k *= 1 - .45 * mud - .28 * top; return (k, k * (1 - .03 * mud), k * (1 - .12 * mud))
    m.dirt = dirt
    for s in (-1, 1):
        m.beam((s * X, 0, 0), (s * X, L, 0), W, H, segs=7, bev=0, wob=.004)
        for y in (.13, 4.16, 8.36): m.band((s * X, y, 0), .118, H, .09 if y < 1 else .13)
        hook = [(s * X, L - .32, -.075), (s * X, L + .10, -.13), (s * X, L + .235, -.23), (s * X, L + .272, -.36), (s * X, L + .22, -.49), (s * X, L - .02, -.645)]; m.tube(hook, [.030, .036, .036, .034, .030, .024], 5, HOOK, tip=.15)
    m.beam((-.48, L - .06, 0), (.48, L - .06, 0), .16, .12, up=(0, 1, 0), bev=0, tone=OAK2)
    for i in range(31):
        y = .35 + .4 * i; j = m.rnd.uniform(.9, 1.08); r = .035
        ring = lambda x, q: [(x, y + q * math.sin(a), q * math.cos(a)) for a in [math.pi / 2 * (k + .5) for k in range(5)]]       # square stick with eased edges, worn in the middle
        rows = [ring(-X + .03, r * 1.25), ring(0, r * 1.16), ring(X - .03, r * 1.25)]; pl = i * 7 % 10
        base = lambda p: (.86 if abs(p[0]) > .3 else 1.30) * j; m.mat = (f'rung{i % 2}', lambda u, v, a=.03 * (i % 5), f=i % 4 > 1: ((lambda t: 1 - t if f else t)(.004 + .992 * (v - a) / (.7 - a)), (u * 10 - pl - .1) / .8)); m.c = lambda p, b=base: tuple(v * d * b(p) for v, d in zip(OAK, dirt(p))); m.tile = WOOD
        m.grid(rows, [[((pl + .1 + .2 * k) / 10, v) for k in range(5)] for v in (.03 * (i % 5), .015 * (i % 5) + .35, .7)], 100, False); m.mat = None
        for s in (-1, 1):                                  # rope, three strands side by side: one full turn climbing round the pole and a second pass that makes the crosses
            x, z, t = W / 2 + .006, H / 2 + .006, .024; f = m.rnd.uniform(.85, 1.08); m.c, m.tile = m.shade(tuple(v * f for v in ROPE)), WOOD; m.mat = ('rope', lambda u, v: (v, (u * 10 - pl + .02) / 3.04)); lo, hi = y - .058, y + .058; pl = m.rnd.randrange(7)
            def strap(a, b, crease=100):
                P = [(s * X + p[0], p[1] + d, p[2]) for p, d in ((a, -t), (b, -t), (b, t), (a, t))]; v = m.rnd.random() * .6; ua, ub = (pl - .02) / 10, (pl + 3.02) / 10; m.poly(P, [(ua, v), (ua, v + .3), (ub, v + .3), (ub, v)], crease)
            strap((-x, lo, z), (x, hi, z)); strap((x, hi, z), (x, hi, -z)); strap((x, hi, -z), (-x, lo, -z)); strap((-x, lo, -z), (-x, lo, z))
            strap((-x, hi, z + .003), (x, lo, z + .003), 10); strap((x, lo, -z - .003), (-x, hi, -z - .003), 10); m.mat = None
    m.ao(.22, 32, .32); return m

def wheel(m, cx, cz, r=.365, w=.12, side=1):
    """spoked wheel, axis x: nave with two iron hoops, 12 spokes, thick felloes, linchpin"""
    cy = .36; N = 24; pt = lambda x, q, a: (cx + x, cy + q * math.cos(a), cz + q * math.sin(a)); an = [2 * math.pi * k / N for k in range(N + 1)]; ri = r - .075
    joint = lambda k: .72 if k % 4 == 0 else 1
    rows = [[pt(x, q, a) for a in an] for x, q in ((-w / 2, ri), (-w / 2, r - .008), (-w / 2 + .012, r), (w / 2 - .012, r), (w / 2, r - .008), (w / 2, ri), (-w / 2, ri))]
    m.tile = WOOD; tone = m.shade(OAK2)
    for i in range(6):
        for k in range(N):
            q = [rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]]; v = (k % 4) / 5; f = 1.0 if i != 2 else .72; e = [joint(k), joint(k + 1)]; ce = [tuple(x * f * g for x in tone(A(p))) for p, g in zip(q, (e[0], e[1], e[1], e[0]))]; pl = (k // 4 * 3 + i) % 10
            n = len(m.tris); m.poly(q, [((pl + .1) / 10, v), ((pl + .1) / 10, v + .2), ((pl + .9) / 10, v + .2), ((pl + .9) / 10, v)], 30); m.cols[n:] = [(ce[0], ce[1], ce[2]), (ce[0], ce[2], ce[3])]
    for k in range(12): a = 2 * math.pi * (k + .5) / 12; m.beam(pt(0, .07, a), pt(0, ri + .01, a), .042, .034, up=(1, 0, 0), bev=0, caps=(0, 0), tone=OAK)
    def nave(prof, tone, tile, n=10):
        m.c, m.tile = m.shade(tone), tile; R = [[pt(x, q, 2 * math.pi * k / n) for k in range(n + 1)] for x, q in prof]; m.mat = ('hook', lambda u, v: ((u - .5) * 1.6, v)) if tile == PLAIN else None; m.grid(R, [[(.5 + .04 * k, .1 + i * .12) for k in range(n + 1)] for i in range(len(prof))] if tile == PLAIN else [[(.31 + .008 * k, i * .1) for k in range(n + 1)] for i in range(len(prof))], 35, True); m.mat = None
    nave([(-.10, .0), (-.10, .062), (-.05, .088), (.05, .088), (.115, .06), (.115, .036)], OAK, WOOD)
    for s, q in ((-1, .079), (1, .079)): x = s * .07; nave([(x - .016, q - .012), (x - .014, q + .008), (x + .014, q + .008), (x + .016, q - .012)], IRON, PLAIN)

def ladder_cart():
    """the wheeled base: two sills, tenoned cross pieces with wedges, four posts, a windlass with wound rope between the rear posts, spoked wheels on two axles."""
    m = Painted(7); m.dirt = lambda p: (lambda k, d: (k, k * (1 - .04 * d), k * (1 - .16 * d)))((.93 + .07 * math.sin(p[0] * 9 + p[2] * 7 + p[1] * 5)) * (1 - .38 * max(0, 1 - p[1] / .55)), max(0, 1 - p[1] / .55))
    S = .62
    for s in (-1, 1):
        x = s * S; m.beam((x, .5, -1.16), (x, .5, 1.16), .14, .17, up=(0, 1, 0), segs=2, bev=.014)
        for z in (-.7, .7): m.beam((x, .585, z), (x, 1.36 if z < 0 else 1.30, z), .12, .12, bev=.013); m.band((x, .64, z), .12, .12, .05)
        m.beam((x, .57, .56), (x, 1.24, -.60), .075, .085, up=(1, 0, 0), bev=.010, tone=OAK2)
        for z, y in ((-.7, 1.17), (.7, .72)): m.nail((x + s * .062, y, z), (s, 0, 0), .02)
        for z in (-1.1, 1.1, -.45, .45): m.band((x, .5, z), .14, .17, .045, axis=2)
        for z in (-.8, .8):                                # axle block under the sill, wheel, linchpin
            m.beam((x, .40, z - .12), (x, .40, z + .12), .13, .10, up=(0, 1, 0), bev=.012, tone=OAK2); wheel(m, s * .80, z)
            m.tube([(s * .86, .36, z), (s * .938, .36, z)], .034, 8, OAK2, cap=True) if s > 0 else m.tube([(s * .938, .36, z), (s * .86, .36, z)], .034, 8, OAK2, cap=True)
            m.beam((s * .925, .30, z), (s * .925, .425, z), .012, .022, bev=0, tone=IRON, end=IRON)
    for z in (-1.02, 1.02, 0):                             # cross pieces run through the sills; a wedge locks each tenon
        m.beam((-.74, .5, z), (.74, .5, z), .11, .09, up=(0, 1, 0), bev=.010)
        for s in (-1, 1): m.beam((s * .712, .435, z), (s * .712, .575, z), .018, .034, bev=0, tone=END)
    for z in (-.8, .8): m.beam((-.72, .36, z), (.72, .36, z), .09, .09, up=(0, 1, 0), bev=.012, tone=OAK2, caps=(0, 0))
    m.beam((-.70, 1.40, -.7), (.70, 1.40, -.7), .20, .15, up=(0, 1, 0), bev=.02, segs=2)          # head beam the ladder rests on, faced with iron
    for x in (-.62, .62, -.24, .24): m.band((x, 1.40, -.7), .15, .20, .06, axis=0)
    m.beam((-.68, 1.24, .7), (.68, 1.24, .7), .08, .09, up=(0, 1, 0), bev=.01, tone=OAK2)
    y, z = .95, .7                                         # windlass
    ring = lambda x, q, n=10: [(x, y + q * math.cos(2 * math.pi * k / n), z + q * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
    m.c, m.tile = m.shade(OAK2), WOOD; m.grid([ring(-.74, .045), ring(-.56, .045)], None, 40, True); m.grid([ring(-.56, .045), ring(-.55, .088), ring(.55, .088), ring(.56, .045)], [[((3.1 + .08 * k) / 10, v) for k in range(11)] for v in (0, .02, .8, .82)], 40, True); m.grid([ring(.56, .045), ring(.74, .045)], None, 40, True)
    m.c, m.tile = m.shade(END), PLAIN; m.poly(ring(.74, .045)[:10], None, 10); m.poly(ring(-.74, .045)[:10][::-1], None, 10)
    prof = [(-.22, .088)]                                  # rope turns: a ridged sleeve
    for i in range(9): prof += [(-.215 + i * .05, .098), (-.19 + i * .05, .118)]
    prof += [(.235, .098), (.24, .086)]
    for i in range(len(prof) - 1):
        f = lambda q: tuple(v * (.45 if q < .1 else 1) for v in ROPE); a, b = prof[i], prof[i + 1]; n = len(m.tris); m.c, m.tile = ROPE, WOOD; h = .5 if a[1] > .1 else 0; m.mat = ('rope', lambda u, v, h=h: (u * 8.5, .333 * (h + v / 2))); m.grid([ring(*a), ring(*b)], [[(k / 100, v) for k in range(11)] for v in (0, 1)], 60, True); m.mat = None; base = A([a[0], b[0]])
        for t in range(n, len(m.tris)): m.cols[t] = tuple(tuple(v * d for v, d in zip(f(a[1] if abs(p[0] - a[0]) < 1e-6 else b[1]), m.dirt(p))) for p in m.tris[t][0])
    for s in (-1, 1):                                      # hand bars through the drum
        for a in (.5, 2.07): c, q = math.cos(a), math.sin(a); m.beam((s * .42, y - .30 * c, z - .30 * q), (s * .42, y + .30 * c, z + .30 * q), .036, .036, up=(1, 0, 0), bev=0, tone=END)
    m.tube([(.03, y + .112, z - .03), (.02, 1.30, -.05), (.01, 1.485, -.60), (0, 1.487, -.78), (0, 1.36, -.822), (0, 1.27, -.75)], .018, 6)      # line over the head beam
    m.tube([(-.05, 1.40, -.812), (.05, 1.40, -.812)], .022, 6, cap=True)
    m.ao(.45, 48, .55); return m

if __name__ == '__main__':
    for n in sys.argv[1:] or ['ladder', 'ladder_cart']: globals()[n]().save(where.put(n, OUT), n)
