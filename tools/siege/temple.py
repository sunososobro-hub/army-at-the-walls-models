#!/usr/bin/env python3
"""Carved slab, incense burner and joss-paper furnace of taiwan/realistic (near and mid).  python3 tools/siege/temple.py <folder with the first versions> [output folder]
Slab: the relief of temple_relief.py becomes the shape (its big forms) and the pictures (everything). Burner: the bronze pot is taken over; stone foot and ash are new.
Furnace: walls, roofs and gourd are taken over; the front gets a real opening with a fire in it, the stone panels get carvings. Nodes, materials and vertex attributes stay as they were."""
import io, json, math, os, struct, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses import Part, load
from stall import raw, CT
from clothshop import pieces
import temple_relief as TR

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/taiwan/realistic/temple')
mul = lambda c, k: tuple(min(1, max(0, v * k)) for v in c)

def save(src, dst, drop={}, add={}, pics={}, warp=None):
    """drop: {node: test(low, high)} pieces that go, or True for all; add: {node: Part}, corner values (r, g, b, u, v); pics: {image number: new jpeg}"""
    j, B = load(src); out, views, acc, tris, lo, hi = b'', [], [], 0, [], []
    def put(d, tgt=None):
        nonlocal out; views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(d), **({'target': tgt} if tgt else {})}); out += d + b'\0' * (-len(d) % 4); return len(views) - 1
    def arr(A, ct, ty, tgt, **k): acc.append({'type': ty, 'componentType': ct, 'count': len(A), 'bufferView': put(A.tobytes(), tgt), **k}); return len(acc) - 1
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        p = j['meshes'][nd['mesh']]['primitives'][0]; at = p['attributes']; old = {k: (raw(j, B, i), j['accessors'][i]) for k, i in at.items()}; F = raw(j, B, p['indices']).reshape(-1, 3).astype(int); X = old['POSITION'][0]; t = drop.get(nd['name']); q = add.get(nd['name'])
        if t is True: F = F[:0]
        elif t:
            r = pieces(X, F)
            for c in set(r):
                v = np.unique(F[r == c]) if len(r) else []
                if t(X[v].min(0), X[v].max(0)): F, r = F[r != c], r[r != c]
        if warp and nd['name'] in warp:
            r = pieces(X, F); X = X.copy()
            for c in set(r): v = np.unique(F[r == c]); X[v] = warp[nd['name']](X[v])
            old['POSITION'] = (X, old['POSITION'][1])
        if len(F): N = old['NORMAL'][0][F].sum(1); P = X[F].astype(float); w = (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * N).sum(1) < 0; F[w] = F[w][:, ::-1]      # the burner's paws and leg masks were inside out
        u, F = np.unique(F, return_inverse=True); F = F.reshape(-1); old = {k: (A[u], a) for k, (A, a) in old.items()}
        if q:
            n0 = len(u); V = np.array(q.V, float); new = {'POSITION': V[:, :3], 'NORMAL': V[:, 3:6], 'COLOR_0': np.c_[V[:, 6:9], np.ones(len(V))], 'TEXCOORD_0': V[:, 9:11]}
            for k, (A, a) in old.items(): W = np.round(np.clip(new[k], 0, 1) * 65535) if a['componentType'] == 5123 else new[k]; old[k] = (np.vstack([A, W.astype(CT[a['componentType']])]), a)
            F = np.concatenate([F, np.array(q.I) + n0])
        for k, (A, a) in old.items(): at[k] = arr(A, a['componentType'], a['type'], 34962, **({'normalized': True} if a.get('normalized') else {}), **({'min': A.min(0).tolist(), 'max': A.max(0).tolist()} if k == 'POSITION' else {}))
        X = old['POSITION'][0]; lo.append(X.min(0)); hi.append(X.max(0)); assert len(X) < 65536; p['indices'] = arr(F.astype(np.uint16), 5123, 'SCALAR', 34963); tris += len(F) // 3
    for i, im in enumerate(j['images']): v = j['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0); im['bufferView'] = put(pics.get(i) or B[o:o + v['byteLength']])
    j['accessors'], j['bufferViews'], j['buffers'] = acc, views, [{'byteLength': len(out)}]; s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    with open(dst, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(out)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(out), b'BIN\0') + out)
    print(os.path.basename(dst), tris, 'triangles', os.path.getsize(dst), 'bytes, box', np.min(lo, 0).round(3), np.max(hi, 0).round(3))

# ---------------------------------------------------------------- slab
def blur(A, r):
    for _ in range(3):
        for ax in (0, 1): C = np.cumsum(np.pad(A, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], 'edge'), ax); n = A.shape[ax]; A = (np.take(C, range(2 * r + 1, 2 * r + 1 + n), ax) - np.take(C, range(n), ax)) / (2 * r + 1)
    return A
def noise(h, w, cell, rng): return np.asarray(Image.fromarray(rng.random((max(2, h // cell), max(2, w // cell))).astype(np.float32)).resize((w, h), Image.BICUBIC)) - .5
def jpg(A, q): b = io.BytesIO(); Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)).save(b, 'JPEG', quality=q, subsampling=0, optimize=True); return b.getvalue()

FACE = .905                                                    # share of the picture that is the carved face; the strip below it is the side of the slab
def slab_pics(R, n, q):
    """colour and normal picture, n x n"""
    H = R.H; px = R.px; rng = np.random.default_rng(74); h, w = H.shape; side = np.zeros((round(h * (1 / FACE - 1)), w)); sy = side.shape[0]
    side += .006 * np.clip(blur(rng.random((sy, w)) - .5, 3) * 14, -1, 1); side[:int(sy * .2)] += .004                # rough-hewn side with a drafted top edge
    A = np.vstack([H, side]); N = TR.shade(A * 1.25, px); N[h - 2:h + 2] = (0, 0, 1)
    cav = np.vstack([np.clip((H - blur(H, 5)) / .0035, -1, 1) * .55 + np.clip((H - blur(H, 28)) / .014, -1, 1) * .5, np.zeros_like(side)]); dark = np.vstack([R.dark, side * 0])
    grain = noise(*A.shape, 90, rng) * .20 + noise(*A.shape, 26, rng) * .14 + noise(*A.shape, 5, rng) * .16
    top = np.vstack([np.clip(H / .06, 0, 1), side * 0 + .3]); v = (.27 + .17 * cav + .14 * top) * (1 + grain) * (1 - .8 * dark); v = np.clip(v, .05, .9)[..., None]
    C = v * np.array([232, 240, 236]) + (1 - v) * np.array([2, 5, 6]); N = N * .5 + .5
    small = lambda I: np.asarray(Image.fromarray(np.clip(I, 0, 255).astype(np.uint8)).resize((n, n), Image.LANCZOS))
    return jpg(small(C), q[0]), jpg(small(N * 255), q[1])

def slab(R, nx, ny):
    m = Part(); W, L = TR.W, TR.L; U, V, N = np.array([1., 0, 0]), np.array([0, .9 / 1.7493, -1.5 / 1.7493]), np.array([0, .8575, .5145]); O = np.array([0, (.15434 + 1.05435) / 2, (.7963 - .7037) / 2]); T = .18
    S = blur(R.H, 10); at = lambda x, y: S[min(max(int((L - y) / R.px), 0), R.m - 1), min(max(int((x + W) / R.px), 0), R.n - 1)]; c = (1, 1, 1)
    # rows of points: the rim stays on the old plane, the picture sinks below it and the head stands out
    ix, iy = W - .222, L - .222; X = [-W, -W + .2, *np.linspace(-ix, ix, nx), W - .2, W]; Y = [-L, -L + .2, *np.linspace(-iy, iy, ny), L - .2, L]
    P = [[O + U * x + V * y + N * (0 if abs(x) > W - .21 or abs(y) > L - .21 else -.020 + at(x, y)) for x in X] for y in Y]; uv = lambda x, y: (*c, (x + W) / (2 * W), (L - y) / (2 * L) * FACE)
    for i in range(len(Y) - 1):
        for k in range(len(X) - 1):
            q = ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)); q = q if (i + k) % 2 else q[1:] + q[:1]
            if (i in (0, len(Y) - 2)) != (k in (0, len(X) - 2)): continue                     # the long sides of the rim are one flat piece each, below
            m.poly([P[a][b] for a, b in q], [uv(X[b], Y[a]) for a, b in q], N, [N] * 4)
    for a, b in ((0, 1), (len(Y) - 2, len(Y) - 1)): m.poly([P[a][1], P[a][-2], P[b][-2], P[b][1]], [uv(X[k], Y[i]) for i, k in ((a, 1), (a, -2), (b, -2), (b, 1))], N, [N] * 4)
    for a, b in ((0, 1), (len(X) - 2, len(X) - 1)): m.poly([P[1][a], P[-2][a], P[-2][b], P[1][b]], [uv(X[k], Y[i]) for i, k in ((1, a), (-2, a), (-2, b), (1, b))], N, [N] * 4)
    e = [O + U * x + V * y for x, y in ((-W, -L), (W, -L), (W, L), (-W, L))]; g = [p - N * T for p in e]; f0, f1 = FACE + .006, .998
    for i, out in enumerate((-V, U, V, -U)): k = (i + 1) % 4; m.poly([e[i], e[k], g[k], g[i]], [(*c, 0, f0), (*c, 1, f0), (*c, 1, f1), (*c, 0, f1)], out)
    m.poly(g, [(*c, x, y) for x, y in ((0, f0), (1, f0), (1, f1), (0, f1))], -N); return m

# ---------------------------------------------------------------- burner
STONE = (.60, .60, .585); ASH = (1.0, .89, .74); STICK = (.62, .035, .03)
def octagon(m, prof, col, k=.62, n=8, turn=0):
    """flat-sided stone turned from a profile [(radius, height, shade)]; the grain runs evenly over every face"""
    a = [turn + 2 * math.pi * i / n for i in range(n)]; run = 0
    for (r0, y0, s0), (r1, y1, s1) in zip(prof[:-1], prof[1:]):
        h = math.hypot(r1 - r0, y1 - y0)
        for i in range(n):
            b, c = a[i], a[(i + 1) % n]; mid = b + math.pi / n; d0, d1 = r0 * math.sin(math.pi / n), r1 * math.sin(math.pi / n); o = (h and (y1 - y0) / h or 0, h and (r0 - r1) / h or 1); K = lambda s: mul(col, s * (.94 + .12 * ((i * 5) % 8) / 8))
            pt = lambda r, y, t: (r * math.sin(t), y, r * math.cos(t)); q = [pt(r0, y0, b), pt(r0, y0, c), pt(r1, y1, c), pt(r1, y1, b)]; uv = [(i * .37 - d0 * k, run * k), (i * .37 + d0 * k, run * k), (i * .37 + d1 * k, (run + h) * k), (i * .37 - d1 * k, (run + h) * k)]
            if r1 < 1e-6: q, uv = q[:3], uv[:3]
            m.poly(q, [(*K(s), *t) for s, t in zip((s0, s0, s1, s1), uv)], (math.sin(mid) * o[0], o[1], math.cos(mid) * o[0]))
        run += h

def paw(X):
    """the pad of a paw swallowed its own claws once it was turned the right way out: make it smaller"""
    lo, hi = X.min(0), X.max(0)
    if abs(lo[1] - .57) > .01 or abs(hi[1] - .71) > .012: return X
    c = (lo + hi) / 2; d = c * (1, 0, 1) / np.hypot(c[0], c[2]); return ((X - c) * (.70, .92, .70) + c - d * .035).astype(np.float32)
def burner(mid):
    m = Part(); rng = np.random.default_rng(5)
    prof = [(1.80, 0, .62), (1.80, .10, 1.0), (1.755, .135, 1.12), (1.68, .145, .8), (1.63, .185, .62), (1.63, .265, .66), (1.69, .305, 1.0), (1.72, .32, 1.05), (1.72, .372, 1.12), (1.695, .395, 1.15), (1.545, .395, .62), (1.545, .53, .95), (1.505, .575, 1.15), (1.44, .60, 1.08), (.95, .60, .82), (0, .60, .55)]
    if mid: prof = [p for i, p in enumerate(prof) if i not in (2, 4, 7, 12, 14)]
    octagon(m, prof, STONE)
    if not mid:                                                # lotus petals round the neck of the foot, four to a side
        for i in range(8):
            t = math.pi / 4 * i + math.pi / 8; ap = math.cos(math.pi / 8); u = np.array([math.cos(t), 0, -math.sin(t)]); o = np.array([math.sin(t), 0, math.cos(t)])
            for e in (-.45, -.15, .15, .45):
                w = .135; P = lambda x, y, r: tuple(u * (e * 1.0 + x) + o * r * ap + np.array([0, y, 0])); pts = [P(-w, .30, 1.665), P(-w * .82, .215, 1.66), P(0, .155, 1.70), P(w * .82, .215, 1.66), P(w, .30, 1.665)]; top = P(0, .29, 1.735)
                for a, b in zip(pts[:-1], pts[1:]): m.poly([a, b, top], [(*mul(STONE, .8), .1 + a[0], a[1]), (*mul(STONE, .8), .1 + b[0], b[1]), (*mul(STONE, 1.25), .1 + top[0], top[1])], o)
    # ash: heaped towards the middle, trodden by countless sticks, lighter where fresh
    n, rr = (16, (0, .42, .80, 1.04)) if mid else (28, (0, .16, .34, .52, .70, .86, .96, 1.03)); z = lambda x, y: .012 * math.sin(7 * x + 2 * y) + .010 * math.sin(9 * y - 3 * x + 1) + .006 * math.sin(17 * x + 11 * y); hh = lambda r: 1.80 - .045 * r ** 2
    H = lambda x, y: hh(math.hypot(x, y)) + z(x, y) * (1 - min(1, math.hypot(x, y)) ** 6); nr = lambda x, y: (H(x - .02, y) - H(x + .02, y), .04, H(x, y - .02) - H(x, y + .02))
    def tone(x, y): r = math.hypot(x, y); return (*mul(ASH, .92 + 9 * z(x, y) - .34 * min(1, max(0, r - .82) / .18)), x * 1.7 + 1.3, y * 1.7)
    for r0, r1 in zip(rr[:-1], rr[1:]):
        for i in range(n):
            q = [(r * math.sin(2 * math.pi * k / n), r * math.cos(2 * math.pi * k / n)) for r, k in ((r0, i), (r1, i), (r1, i + 1), (r0, i + 1))]; q = q[:3] if r0 == 0 else q
            m.poly([(x, H(x, y), y) for x, y in q], [tone(x, y) for x, y in q], (0, 1, 0), [nr(x, y) for x, y in q])
    for i in range(26 if mid else 74):                         # burnt-down sticks: red foot, grey end; a few still long
        a, r = rng.random() * 6.28, .72 * rng.random() ** .6; x, y = r * math.sin(a), r * math.cos(a); long = i % 9 == 0; h = .30 + .08 * rng.random() if long else .05 + .11 * rng.random(); w = .0075 if not mid else .011; lx, ly = rng.normal(0, .05, 2) * h * 3; b = H(x, y) - .01; c = [(w * math.sin(t), w * math.cos(t)) for t in (a, a + 2.09, a + 4.19)]
        for (p, q), t in zip(zip(c, c[1:] + c[:1]), range(3)):
            g = lambda s, e: (x + e[0] + lx * s, b + h * s, y + e[1] + ly * s); s = .62 if long else 1; o = (p[0] + q[0], 0, p[1] + q[1]); k = mul(STICK, 1 if i % 3 else .7)
            m.poly([g(0, p), g(0, q), g(s, q), g(s, p)], [(*k, .3, .3)] * 4, o)
            if long: m.poly([g(s, p), g(s, q), g(1, q), g(1, p)], [(*mul((.42, .22, .12), 1.3), .3, .3)] * 2 + [(1, .85, .7, .3, .3)] * 2, o)
    return m

# ---------------------------------------------------------------- furnace
GOLD, PANEL, CARVE, RED = (.9, 1.0, .359), (.28, .222, .174), (.673, .544, .43), (1, .065, .044)
class Face:
    """draws on one side of the eight-sided tower: x to the right, y up, z out of the wall"""
    def __init__(self, m, k, ap, y): t = math.pi / 4 * k; self.m, self.u, self.o, self.c = m, np.array([math.cos(t), 0, -math.sin(t)]), np.array([math.sin(t), 0, math.cos(t)]), np.array([0, y, 0]) + ap * np.array([math.sin(t), 0, math.cos(t)])
    def p(self, x, y, z): return self.c + self.u * x + self.o * z + np.array([0, y, 0])
    def poly(self, P, col, out, k=.5, nrm=None): C = [col] * len(P) if np.isscalar(col[0]) else col; self.m.poly([self.p(*q) for q in P], [(*c, (q[0] + q[2] * .6) * k + .5, (q[1] + q[2] * .8) * k + .5) for q, c in zip(P, C)], self.u * out[0] + np.array([0, out[1], 0]) + self.o * out[2], nrm and [self.u * a + np.array([0, b, 0]) + self.o * c for a, b, c in nrm])
    def box(self, x0, y0, x1, y1, z0, z1, col, low=None, sides='xXyYZ'):
        l = low or mul(col, .55); F = {'x': ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], [l, l, col, col], (-1, 0, 0)), 'X': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], [l, l, col, col], (1, 0, 0)), 'y': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], mul(col, .5), (0, -1, 0)), 'Y': ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], [l, l, col, col], (0, 1, 0)), 'Z': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], col, (0, 0, 1))}
        for s in sides: self.poly(*F[s])
    def fan(self, ring, tip, col, low):
        """raised boss: a ring on the wall and one high point"""
        for a, b in zip(ring, ring[1:] + ring[:1]): mx, my = (a[0] + b[0]) / 2 - tip[0], (a[1] + b[1]) / 2 - tip[1]; self.poly([a, b, tip], [low, low, col], (mx, my, .02 + math.hypot(mx, my)), nrm=[(*(np.subtract(q[:2], tip[:2]) / (math.dist(q[:2], tip[:2]) + 1e-6)), .55) for q in (a, b)] + [(0, 0, 1)])
    def petal(self, x, y, a, r0, r1, w, h, col=CARVE):
        c, s = math.cos(a), math.sin(a); q = lambda t, v, z: (x + c * t - s * v, y + s * t + c * v, z); L = mul(col, .5); self.fan([q(r0, 0, .0), q((r0 + r1) * .55, -w, .0), q(r1, 0, .0), q((r0 + r1) * .55, w, .0)], q((r0 + r1) * .58, 0, h), col, L)
    def flower(self, x, y, r, n, h, turn=0, col=CARVE, eye=True):
        for i in range(n): self.petal(x, y, turn + 2 * math.pi * i / n, r * .16, r, r * 1.9 / n + .05 * r, h, col)
        if eye: self.fan([(x + r * .24 * math.cos(t), y + r * .24 * math.sin(t), h * .4) for t in (0, 1.05, 2.09, 3.14, 4.19, 5.24)], (x, y, h * 1.25), mul(col, 1.15), mul(col, .55))
    def rim(self, x, y, w, h=.022, thin=False):
        """raised border inside a panel, half sizes x and y"""
        o, i = [(-x, -y), (x, -y), (x, y), (-x, y)], [(-x + w, -y + w), (x - w, -y + w), (x - w, y - w), (-x + w, y - w)]
        for k, d in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
            n = (k + 1) % 4; md = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(o, i)]; 
            if thin: self.poly([(*o[k], h), (*o[n], h), (*i[n], 0), (*i[k], 0)], [mul(CARVE, .95)] * 2 + [mul(CARVE, .4)] * 2, (-d[0], -d[1], 1)); continue
            self.poly([(*o[k], 0), (*o[n], 0), (*md[n], h), (*md[k], h)], [mul(CARVE, .55)] * 2 + [mul(CARVE, .95)] * 2, (*d, 1)); self.poly([(*md[k], h), (*md[n], h), (*i[n], 0), (*i[k], 0)], [mul(CARVE, .95)] * 2 + [mul(CARVE, .4)] * 2, (-d[0], -d[1], 1))

def coin(f, x, y, r, h):                                       # old cash coin: round, square hole
    n = 8; o = [(x + r * math.cos((i + .5) * math.pi / 4), y + r * math.sin((i + .5) * math.pi / 4)) for i in range(n)]; s = [(x + r * .36 * a, y + r * .36 * b) for a, b in ((1, 0), (.8, .8), (0, 1), (-.8, .8), (-1, 0), (-.8, -.8), (0, -1), (.8, -.8))]; s = s[1:] + s[:1]
    for i in range(n): k = (i + 1) % n; a, b, c, d = o[i], o[k], s[k], s[i]; f.poly([(*a, 0), (*b, 0), (*b, h), (*a, h)], [mul(CARVE, .5)] * 2 + [CARVE] * 2, (a[0] + b[0] - 2 * x, a[1] + b[1] - 2 * y, .1)); f.poly([(*a, h), (*b, h), (*c, h * .5), (*d, h * .5)], [CARVE] * 2 + [mul(CARVE, .6)] * 2, (0, 0, 1))

def vase(f, y, k, h):                                          # vase of peonies (平安富貴)
    W = [(.09, -.40), (.12, -.36), (.19, -.22), (.17, -.10), (.075, -.01), (.085, .05), (.12, .08)]
    for (a, p), (b, q) in zip(W[:-1], W[1:]):
        z = lambda w: h * (.5 + w * 3); c0, c1 = mul(CARVE, .75 + p * .3 + .2), mul(CARVE, .75 + q * .3 + .2)
        for s in (-1, 1): f.poly([(0, y + p * k, z(a)), (s * a * k, y + p * k, 0), (s * b * k, y + q * k, 0), (0, y + q * k, z(b))], [c0, mul(c0, .5), mul(c1, .5), c1], (s * .5, 0, 1))
    for x, yy, r in ((0, .27, .15), (-.17, .15, .11), (.17, .15, .11)): f.flower(x * k, y + yy * k, r * k, 6, h, .3)
    for x, yy, a in ((-.2, .31, 2.3), (.2, .31, .85)): f.petal(x * k, y + yy * k, a, 0, .14 * k, .035 * k, h * .7, mul(CARVE, .85))

OX, OY0, OY1, ARC = .33, 1.12, 1.62, .33                       # opening: half width, sill, spring of the arch, radius
def is_front(P): return P[:, 1].min() < .8 and P[:, 1].max() > 2.9 and P[:, 1].max() < 3 and P[:, 2].min() > 1.3 and abs(P[:, 0]).max() < .6      # the brick face with the door, one triangle at a time
def arch(r, n, y0): return [(r, y0)] + [(r * math.cos(math.pi * i / n), OY1 + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(-r, y0)]

def furnace(src, mid):
    j, B = load(src); walls, stone, gold = Part(), Part(), Part(); n = 5 if mid else 9
    # the brick front with a hole (its old picture coordinates), and the brick throat behind it
    p = j['meshes'][next(x for x in j['nodes'] if x['name'] == 'body_1')['mesh']]['primitives'][0]; X, N, U = [raw(j, B, p['attributes'][k]) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0')]
    F = raw(j, B, p['indices']).reshape(-1, 3).astype(int); front = [t for t in F if is_front(X[t])]; q = np.unique(front); lo, hi = X[q].min(0), X[q].max(0); ap = 1.395; Z = lambda y: hi[2] + (lo[2] - hi[2]) * (y - lo[1]) / (hi[1] - lo[1]); w0, w1 = (X[q][abs(X[q][:, 1] - y) < .01][:, 0].max() for y in (lo[1], hi[1])); HX = lambda y: w0 + (w1 - w0) * (y - lo[1]) / (hi[1] - lo[1])     # the wall leans in a little
    M = np.linalg.lstsq(np.c_[X[q][:, :2], np.ones(len(q))], U[q], rcond=None)[0]; BR = (.796,) * 3; at = lambda x, y, c=BR: (*c, *(np.array([x, y, 1]) @ M)); wall = lambda P, c=BR: walls.poly([(x, y, Z(y)) for x, y in P], [at(x, y, c) for x, y in P], (0, 0, 1))
    a = arch(ARC, n, OY0); y0, y1 = lo[1], hi[1]; wall([(-HX(y0), y0), (HX(y0), y0), (HX(OY0), OY0), (-HX(OY0), OY0)])
    for s in (-1, 1): wall([(s * OX, OY0), (s * HX(OY0), OY0), (s * HX(OY1), OY1), (s * OX, OY1)])
    for (p0, q0), (p1, q1) in zip(a[1:-2], a[2:-1]):
        up = lambda x: (x / ARC * HX(y1), y1)
        wall([(p0, q0), up(p0), up(p1), (p1, q1)])
    for s in (-1, 1): wall([(s * OX, OY1), (s * HX(OY1), OY1), (s * HX(y1), y1)])
    D = .62; dk = lambda k: mul(BR, k)
    for (x0, y0), (x1, y1) in zip(a[:-1], a[1:]): walls.poly([(x0, y0, Z(y0)), (x1, y1, Z(y1)), (x1 * .9, y1, ap - D), (x0 * .9, y0, ap - D)], [(*dk(.42), y0 * 1.67, 0), (*dk(.42), y1 * 1.67 + x1 - x0, 0), (.16, .05, .02, y1 * 1.67 + x1 - x0, 1), (.16, .05, .02, y0 * 1.67, 1)], (-(x0 + x1), -(y0 + y1 - 2 * OY1) if y0 + y1 > 2 * OY1 else 0, .0))
    f = Face(stone, 0, ap, 0); g = Face(gold, 0, ap, 0); BL = (.012, .008, .006)
    f.poly([(x * .9, y, -D) for x, y in a], [(.05, .018, .008) if y < 1.3 else BL for x, y in a], (0, 0, 1)); f.poly([(-OX, OY0, 0), (OX, OY0, 0), (OX * .9, OY0, -D), (-OX * .9, OY0, -D)], [(.2, .17, .15)] * 2 + [(.10, .05, .03)] * 2, (0, 1, 0))
    # paper ash with embers and small flames
    ring = [(-.27, -.12), (0, -.07), (.27, -.13), (.28, -.42), (0, -.55), (-.28, -.42)]; tip = (.02, OY0 + .17, -.32)
    for (x0, z0), (x1, z1) in zip(ring, ring[1:] + ring[:1]): f.poly([(x0, OY0 + .004, z0), (x1, OY0 + .004, z1), tip], [(.5, .47, .44), (.36, .33, .31), (1, .30, .06)], ((x0 + x1) / 2, .2, (z0 + z1) / 2 + .32))
    for x, z, h, w in ((-.13, -.24, .27, .055), (.02, -.30, .42, .075), (.14, -.24, .24, .05)) + (() if mid else ((-.05, -.18, .17, .035), (.09, -.36, .33, .055), (-.17, -.36, .2, .04))):
        y = OY0 + .06; R = [(0, w * .7, 0, (1, 1, .45)), (h * .28, w, w * .2, (1, .85, .25)), (h * .62, w * .5, -w * .3, (1, .45, .08))]; q = lambda i, v: (x + R[i][2] + R[i][1] * math.sin(v), y + R[i][0], z + R[i][1] * math.cos(v)); tip = (x + w * .5, y + h, z)
        for v in range(4):
            v0, v1 = v * 1.571 + x * 9, v * 1.571 + 1.571 + x * 9; o = (math.sin(v0 + .785), .15, math.cos(v0 + .785)); nn = lambda *V: [(math.sin(u), .2, math.cos(u)) for u in V]
            for i in (0, 1): g.poly([q(i, v0), q(i, v1), q(i + 1, v1), q(i + 1, v0)], [R[i][3]] * 2 + [R[i + 1][3]] * 2, o, nrm=nn(v0, v1, v1, v0))
            g.poly([q(2, v0), q(2, v1), tip], [R[2][3]] * 2 + [(1, .2, .03)], o, nrm=nn(v0, v1, v0 + .785))
    # gold arch round the mouth: bevelled face, inner and outer edge
    b0, b1, b2 = arch(ARC, n, OY0), arch(ARC + .035, n, OY0), arch(ARC + .085, n, OY0); z1, z2 = .085, .05; G = GOLD
    for i in range(len(b0) - 1):
        mx, my = b0[i][0] + b0[i + 1][0], (b0[i][1] + b0[i + 1][1] - 2 * OY1) if 0 < i < len(b0) - 2 else 0; o = (mx, my)
        g.poly([(*b0[i], .0), (*b0[i + 1], .0), (*b1[i + 1], z1), (*b1[i], z1)], [mul(G, .45)] * 2 + [G] * 2, (-o[0], -o[1], .3)); g.poly([(*b1[i], z1), (*b1[i + 1], z1), (*b2[i + 1], z2), (*b2[i], z2)], [G] * 2 + [mul(G, .75)] * 2, (o[0] * .2, o[1] * .2, 1)); g.poly([(*b2[i], z2), (*b2[i + 1], z2), (*b2[i + 1], 0), (*b2[i], 0)], [mul(G, .75)] * 2 + [mul(G, .4)] * 2, (*o, .1))
    # stone ledge under the mouth, red name board above, red boards at the sides
    f.box(-.52, 1.02, .52, 1.12, 0, .25, CARVE, mul(CARVE, .6)); f.box(-.44, .92, -.32, 1.02, 0, .16, mul(CARVE, .8)); f.box(.32, .92, .44, 1.02, 0, .16, mul(CARVE, .8))
    f.box(-.40, 2.12, .40, 2.38, 0, .05, RED); g.box(-.44, 2.38, .44, 2.42, 0, .09, G); g.box(-.44, 2.08, .44, 2.12, 0, .07, G)
    for s in (-1, 1): x = s * .505; f.box(x - .055, 1.18, x + .055, 2.0, 0, .035, RED, sides='xXYZ'); g.box(x - .065, 2.0, x + .065, 2.03, 0, .05, G); g.box(x - .065, 1.15, x + .065, 1.18, 0, .05, G); g.box(s * .42 - .02, 2.12, s * .42 + .02, 2.38, 0, .07, G, sides='xXZ')
    if not mid:
        for x in (-.24, 0, .24): g.petal(x, 2.25, 0, -.075, .075, .05, .075, G); g.petal(x, 2.25, math.pi / 2, -.075, .075, .05, .075, G)
        for s in (-1, 1): [g.petal(s * .505, y, math.pi / 2, -.055, .055, .034, .055, G) for y in (1.32, 1.50, 1.68, 1.86)]
    # carved panels: low tier vase / coin / peony, middle tier peony and coin by turns, top tier small flowers, foot lotus
    for k in range(8):
        A = Face(stone, k, 1.4815, 1.84)
        if k:
            if not mid: A.rim(.40, .665, .06)
            if k % 2: vase(A, -.04, 1.15, .035) if not mid else A.flower(0, 0, .24, 6, .04, eye=False)
            else:
                coin(A, 0, 0, .19, .035) if not mid else A.flower(0, 0, .22, 4, .04, .785, eye=False)
                if not mid: [A.flower(0, s * .40, .13, 6, .03, .52) for s in (-1, 1)]; [A.petal(sx * .19, sy * .27, math.atan2(sy, sx), -.02, .13, .035, .025) for sx in (-1, 1) for sy in (-1, 1)]
        C = Face(stone, k, 1.112, 4.03); E = Face(stone, k, .807, 5.56); Z = Face(stone, k, 1.912, .28)
        if not mid: C.rim(.29, .355, .045, .02, True); E.rim(.205, .27, .035, .016, True)
        C.flower(0, 0, .19, 4 if mid else 6, .035, .785 if mid else 0, eye=not mid) if k % 2 == 0 or mid else coin(C, 0, 0, .165, .03); E.flower(0, 0, .13, 4 if mid else 6, .028, .785 if mid else .52, eye=not mid)
        for x, a, r in ((0, math.pi / 2, .22), (.10, .9, .24), (-.10, math.pi - .9, .24)) + (() if mid else ((.17, .35, .27), (-.17, math.pi - .35, .27))): Z.petal(x * .6, -.11, a, .02, r, .045, .03)
    return {'body_1': walls, 'body_2': stone, 'body_3': gold}

def main():
    src = sys.argv[1]; dst = sys.argv[2] if len(sys.argv) > 2 else DIR; g = lambda n: (f'{src}/{n}.glb', f'{dst}/{n}.glb'); only = os.environ.get('ONLY', '')
    if not only or 'slab' in only:
        R = TR.dragon(TR.Relief(1024)); c, n = slab_pics(R, 512, (50, 58)); save(*g('carved_dragon_slab'), {'body_1': True}, {'body_1': slab(R, 22, 25)}, {1: c, 2: n}); c, n = slab_pics(R, 256, (50, 58)); save(*g('carved_dragon_slab_mid'), {'body_1': True}, {'body_1': slab(R, 12, 14)}, {1: c, 2: n})
    if not only or 'burner' in only:
        for n, m in (('incense_burner', 0), ('incense_burner_mid', 1)): save(*g(n), {'body_1': True}, {'body_1': burner(m)}, warp={'body_2': paw})
    if not only or 'furnace' in only:
        for n, m in (('jinlu_furnace', 0), ('jinlu_furnace_mid', 1)): parts = furnace(g(n)[0], m); save_furnace(*g(n), parts, m)

def save_furnace(src, dst, parts, mid):
    """old diamonds, old door bars and the one brick face with the door go"""
    def dia(l, h): e, y = h - l, (l + h)[1] / 2; return any(abs(y - c) < .02 and abs(e[1] - s) < .02 for c, s in ((1.84, .40), (4.03, .29), (5.56, .21), (.27, .25)))
    j, B = load(src); p = j['meshes'][next(x for x in j['nodes'] if x['name'] == 'body_1')['mesh']]['primitives'][0]; tmp = dst + '.tmp'
    # cut the front face out of the index list first
    X = raw(j, B, p['attributes']['POSITION']); F = raw(j, B, p['indices']).reshape(-1, 3); keep = [not is_front(X[t]) for t in F.astype(int)]; F2 = F[keep]; a = j['accessors'][p['indices']]; v = j['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); B = bytearray(B); d = F2.tobytes(); B[o:o + len(d)] = d; a['count'] = F2.size
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    with open(tmp, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(B)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(B), b'BIN\0') + B)
    save(tmp, dst, {'body_2': dia, 'body_3': lambda l, h: h[1] < 3}, parts); os.remove(tmp)

if __name__ == '__main__': main()
