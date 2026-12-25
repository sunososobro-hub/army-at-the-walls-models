"""Ballpark, ordinary quality (#171): dugouts, pitcher's mound, on-deck circle; low-poly. python3 tools/siege/ballpark.py [name ...]
cloudball gives every part its own material: the dugout shell shows vertex colours, mound and mat have one colour each, the ring has the team's.
The game itself draws the dugout's team-coloured pads (rail cap, pad band, helmets, fascia: render/dugout_lite.js) and stands and seats players in it
(render/rail.js), so the front wall, bench, shelf and floor stay where they were. There are no shadows under the roof: the shade is in the colours."""
import json, os, struct, sys
import numpy as np
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/modern/lowpoly/ballpark/simple'); pi = np.pi
V = lambda *a: np.array(a, float)
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
lin = lambda c: np.where(np.asarray(c) <= .04045, np.asarray(c) / 12.92, ((np.asarray(c) + .055) / 1.055) ** 2.4)

class Kit:
    """loose polygons: a point, a normal and a colour per corner"""
    def __init__(self): self.v, self.i = {}, []
    def face(self, P, out, C=None, N=None):
        """convex polygon, turned to face `out`; N: normals per corner (default flat); C: one colour or one per corner"""
        P = [np.asarray(p, float) for p in P]; N = N if N is None else list(N); C = np.zeros(3) if C is None else np.asarray(C, float); C = [C] * len(P) if C.ndim == 1 else list(C)
        g = sum(np.cross(P[k] - P[0], P[k + 1] - P[0]) for k in range(1, len(P) - 1))
        if g @ np.asarray(out, float) < 0: P, C, g = P[::-1], C[::-1], -g; N = N and N[::-1]
        N = N or [unit(g)] * len(P); ix = [self.v.setdefault((*np.round(p, 4), *np.round(unit(n), 2), *np.round(np.clip(c, 0, 1), 3)), len(self.v)) for p, n, c in zip(P, N, C)]
        for k in range(1, len(P) - 1):
            t = (ix[0], ix[k], ix[k + 1])
            if len(set(t)) == 3: self.i.append(t)
    def arrays(self): a = np.array(list(self.v)); return a[:, :3], a[:, 3:6], a[:, 6:9], np.array(self.i)

def write(name, parts):
    """parts: {node: (P, N, C or None, UV or None, F)}; everything else is taken over from the file being replaced"""
    path = f'{DIR}/{name}.glb'; b = open(path, 'rb').read(); old = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]]); blob, views, acc, meshes, tris, box = b'', [], [], [], 0, []
    def put(a, t, tgt, **k):
        nonlocal blob; d = a.tobytes(); st = {} if t == 'SCALAR' else {'byteStride': a.dtype.itemsize * a.shape[1]}; views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt, **st}); blob += d + b'\0' * (-len(d) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': {'f4': 5126, 'u2': 5123, 'i1': 5120}[a.dtype.str[1:]], 'count': len(a), 'type': t, **k}); return len(acc) - 1
    for o in old['nodes']:
        P, N, C, UV, F = parts[o['name']]; P = P.astype('<f4'); was = old['meshes'][o['mesh']]['primitives'][0]; at = {'POSITION': put(P, 'VEC3', 34962, min=P.min(0).tolist(), max=P.max(0).tolist())}
        at['NORMAL'] = put(np.pad(np.round(N * 127).astype('i1'), ((0, 0), (0, 1))), 'VEC3', 34962, normalized=True)
        if C is not None: at['COLOR_0'] = put(np.pad(np.round(lin(C) * 65535).astype('<u2'), ((0, 0), (0, 1)), constant_values=65535), 'VEC4', 34962, normalized=True)
        if UV is not None: at['TEXCOORD_0'] = put(UV.astype('<f4'), 'VEC2', 34962)
        if '_TINT' in was['attributes']: at['_TINT'] = put(np.zeros(len(P), '<f4'), 'SCALAR', 34962)
        assert set(at) == set(was['attributes']), (name, at, was['attributes']); tris += len(F); box += [P.min(0), P.max(0)]
        meshes.append({'name': o['name'], 'primitives': [{'attributes': at, 'indices': put(F.astype('<u2').ravel(), 'SCALAR', 34963), 'material': was['material']}]})
    j = {**old, 'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/ballpark.py'}, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {tris} tris, {os.path.getsize(path) / 1024:.1f} KB, {np.min(box, 0).round(3)} to {np.max(box, 0).round(3)}')

# ---------------------------------------------------------------- dugout (x toward home plate, z away from the field)
WALL, ROOF, FLOOR, STEEL, WOOD, STEP = map(hexc, ('a3a198', '4c5462', '77746c', '5a606c', '9a744a', 'b8b4a8')); LAMPS = (-4.6, 0., 4.6)
def shade(p):
    """light inside: pools under the three lamps, dark in the corners and under the bench"""
    x, y, z = p; g = max(np.exp(-((x - l) / 1.5) ** 2) for l in LAMPS); h = np.clip(y / 2.25, 0, 1); return .40 + .10 * h + .30 * g * (.35 + .65 * h) + .08 * np.clip(1 - z / 1.6, 0, 1)
def dugout(hand):
    K = Kit(); m = lambda p: V(p[0] * hand, p[1], p[2])
    def f(P, out, c, inside=False, k=None, N=None):
        c = np.asarray(c, float); C = [c * (shade(p) if inside else 1) * (1 if k is None else k[i]) for i, p in enumerate(P)]; K.face([m(p) for p in P], m(out), C, N and [m(n) for n in N])
    def grid(o, u, v, nu, nv, out, c, inside=True):
        o, u, v = V(*o), V(*u), V(*v)
        for i in range(nu):
            for j in range(nv): f([o + u * a / nu + v * b / nv for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))], out, c, inside)
    def box(x0, x1, y0, y1, z0, z1, c, sides='xXyYzZ', inside=False):
        c = np.asarray(c, float)
        for s in sides:
            a = 'xyz'.index(s.lower()); hi = s.isupper(); L = [(x0, x1), (y0, y1), (z0, z1)]; o = V(0, 0, 0); o[a] = 1 if hi else -1; b, d = [q for q in range(3) if q != a]; P = []
            for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)): p = V(0, 0, 0); p[a] = L[a][hi]; p[b] = L[b][i]; p[d] = L[d][j]; P.append(p)
            f(P, o, c, inside)
    def rod(a, b, r0, r1, n, c, inside=False, top=False, c1=None):
        """round bar from a to b, smooth"""
        a, b = V(*a), V(*b); d = unit(b - a); u = unit(np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])); w = np.cross(d, u); R = [u * np.cos(2 * pi * i / n) + w * np.sin(2 * pi * i / n) for i in range(n)]; c1 = c if c1 is None else c1
        for i in range(n):
            p, q = R[i], R[(i + 1) % n]; P = [a + p * r0, a + q * r0, b + q * r1, b + p * r1]; s = [shade(x) if inside else 1 for x in P]
            K.face([m(x) for x in P], m(p + q), [c * s[0], c * s[1], c1 * s[2], c1 * s[3]], [m(p), m(q), m(q), m(p)])
        if top: f([b + p * r1 for p in R], d, c1, inside)
    # floor, back wall, end wall
    grid((-6.8, .08, .2), (13.8, 0, 0), (0, 0, 1.4), 6, 1, (0, 1, 0), FLOOR); box(4.8, 7, 0, .08, 0, 1.7, FLOOR * .8, 'zX')
    grid((-6.8, .08, 1.58), (13.8, 0, 0), (0, 2.17, 0), 9, 2, (0, 0, -1), WALL); box(-7, 7, 0, 2.25, 1.58, 1.7, WALL * .75, 'ZX')
    grid((-6.78, .08, 0), (0, 0, 1.58), (0, 2.17, 0), 1, 2, (1, 0, 0), WALL); box(-7, -6.78, 0, 2.25, 0, 1.7, WALL * .8, 'xz')
    # front wall: plinth, concrete panels with open joints, coping under the game's padded rail
    x0, x1 = -7., 4.8; J = np.linspace(x0, x1, 7); g = .022; T = np.array([[.80, 1.]])
    box(x0, x1, 0, .13, .015, .05, WALL * .62, 'zYX'); box(x0, x1, .87, .95, .02, .28, WALL * 1.08, 'zyX')
    for i in range(6):
        a, b = J[i] + g * (i > 0), J[i + 1] - g * (i < 5); t = WALL * (.93, 1., .96, 1.02, .94, .99)[i]
        f([(a, .13, .05), (b, .13, .05), (b, .87, .05), (a, .87, .05)], (0, 0, -1), t, k=[.74, .74, 1, 1])
        if i < 5: f([(J[i + 1] - g, .13, .05), (J[i + 1], .13, .085), (J[i + 1], .87, .085), (J[i + 1] - g, .87, .05)], (.5, 0, -1), WALL * .5); f([(J[i + 1] + g, .13, .05), (J[i + 1], .13, .085), (J[i + 1], .87, .085), (J[i + 1] + g, .87, .05)], (-.5, 0, -1), WALL * .6)
    box(x0, x1, 0, .95, .05, .25, WALL * .9, 'X'); box(-6.78, x1, .08, .95, .05, .25, WALL, 'Z', True)
    # steel posts: round, with a plate on the rail (or the ground) and one under the roof
    for i, x in enumerate((-6.8, -2.267, 2.267, 6.8)):
        y = 0 if i == 3 else 1.03; rod((x, y, .12), (x, 2.25, .12), .052, .052, 8, STEEL * 1.1); box(x - .1, x + .1, y, y + .035, .03, .21, STEEL * .8, 'xXYz'); box(x - .1, x + .1, 2.17, 2.25, .03, .21, STEEL * .7, 'xXyz')
        for s in (-1, 1):
            if abs(x + s * .3) < 7: P = [(x + s * .04, 2.17, .12), (x + s * .04, 1.95, .12), (x + s * .27, 2.17, .12)]; f(P, (0, 0, -1), STEEL * .85); f(P, (0, 0, 1), STEEL * .5)
    # roof: standing-seam sheet on beams; ceiling with lamps
    X = np.linspace(-7.15, 7.15, 15); zf, zb = -.35, 1.7
    for i in range(14):
        a, b = X[i], X[i + 1]; f([(a, 2.42, zf), (b, 2.42, zf), (b, 2.42, zb), (a, 2.42, zb)], (0, 1, 0), ROOF * (1.0 if i % 2 else 1.1), k=[1.06, 1.06, .9, .9])
        if i:
            for s in (-1, 1): f([(a + s * .03, 2.42, zf), (a, 2.462, zf), (a, 2.462, zb), (a + s * .03, 2.42, zb)], (s, .6, 0), ROOF * (1.35 if s > 0 else .7))
    box(-7.15, 7.15, 2.25, 2.45, zf, zb, ROOF * .85, 'xXzZ'); grid((-7.15, 2.25, zf), (14.3, 0, 0), (0, 0, 2.05), 9, 1, (0, -1, 0), ROOF * 1.25)
    for x in (-6.8, -2.267, 2.267, 6.8): box(x - .05, x + .05, 2.13, 2.25, .21, 1.58, STEEL * .9, 'xXy', True)
    for x in LAMPS:
        lo, hi = 2.17, 2.25
        for P in ([(x - .6, lo, .78), (x + .6, lo, .78), (x + .6, lo, .92), (x - .6, lo, .92)], [(x - .6, lo, .78), (x + .6, lo, .78), (x + .6, hi, .74), (x - .6, hi, .74)], [(x - .6, lo, .92), (x + .6, lo, .92), (x + .6, hi, .96), (x - .6, hi, .96)]):
            o = V(0, -1, 0) if P[2][1] == lo else V(0, 0, P[2][2] - .85); f(P, o, hexc('fff4d8'), N=[(0, 1, -.3)] * 4)      # normals up: lit as if it glowed
    # steps with a light edge
    box(4.9, 6.9, 0, .15, .05, .45, STEP, 'xXYz'); box(4.9, 6.9, 0, .3, .4, .7, STEP * .93, 'xXYz')
    for y, z in ((.15, .05), (.3, .4)): f([(4.9, y + .003, z), (6.9, y + .003, z), (6.9, y + .003, z + .05), (4.9, y + .003, z + .05)], (0, 1, 0), hexc('e2b53a'))
    # bench: slats on steel frames
    b0, b1 = -5.55, 2.85
    for z in (1.17, 1.31, 1.45): box(b0, b1, .45, .49, z, z + .12, WOOD * (1.08 if z < 1.2 else 1), 'xXYz' if z < 1.2 else 'xXY', True)
    for y in (.68, .85): box(b0, b1, y, y + .11, 1.52, 1.55, WOOD, 'xXYz', True)
    for x in np.linspace(b0 + .3, b1 - .3, 6): box(x - .03, x + .03, .08, .45, 1.2, 1.26, STEEL * .8, 'xXz', True); box(x - .03, x + .03, .45, .98, 1.555, 1.575, STEEL * .7, 'xX', True)
    # bat rack: seven bats standing between two rails
    a, b = 3., 4.2; D = hexc('3a3f48'); box(a, b, .12, .20, 1.32, 1.56, D * 1.3, 'xXYz', True); box(a, b, .80, .86, 1.40, 1.56, D * 1.5, 'xXYz', True)
    for x in (a, b): box(x - .025, x + .025, .08, 1.0, 1.34, 1.56, D * 1.4, 'xXYz', True)
    for i, c in enumerate(('c99a5b', '2b2320', 'd9b27a', '8c3b24', 'c99a5b', 'd9b27a', '2b2320')):
        x = a + .13 + i * .157; c = hexc(c) * 1.25; z = 1.36; rod((x, .20, z), (x, .62, z), .034, .030, 5, c, True); rod((x, .62, z), (x, .98, z + .02), .030, .013, 5, c, True, True, c * .9)
    # open locker round the game's helmets
    s0, s1 = 1.38, 2.82; box(s0, s1, 1.475, 1.525, 1.33, 1.58, D * 1.5, 'xXyYz', True); box(s0, s1, 1.80, 1.84, 1.33, 1.58, D * 1.5, 'xXyYz', True)
    for x in (s0, s1 - .04): box(x, x + .04, 1.525, 1.80, 1.33, 1.58, D * 1.3, 'xXz', True)
    # water cooler on a stand, cups, line-up card
    cx, cz = -6.05, 1.36; box(cx - .22, cx + .22, .08, .50, cz - .2, cz + .2, STEEL * .9, 'xXYz', True); O = hexc('ef7d1e') * 1.25
    rod((cx, .50, cz), (cx, .90, cz), .155, .170, 10, O, True); rod((cx, .90, cz), (cx, .97, cz), .180, .165, 10, hexc('f2efe6') * 1.2, True, True); box(cx - .02, cx + .02, .54, .60, cz - .22, cz - .15, hexc('f2efe6'), 'xXYz', True)
    f([(-6.35, 1.62, 1.572), (-5.7, 1.62, 1.572), (-5.7, 2.05, 1.572), (-6.35, 2.05, 1.572)], (0, 0, -1), D); f([(-6.29, 1.67, 1.566), (-5.76, 1.67, 1.566), (-5.76, 2.0, 1.566), (-6.29, 2.0, 1.566)], (0, 0, -1), hexc('f2efe6') * .8)
    P, N, C, F = K.arrays(); return {'shell': (P, N, C, None, F)}

# ---------------------------------------------------------------- pitcher's mound
IN, FT = .0254, .3048; H, R, RUB = 10 * IN, 9 * FT, (-.3, .3, -18.5, -18.35); CZ = RUB[3] + 18 * IN
sat = lambda x: np.clip(x, 0, 1); smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(sat((x - a) / (b - a)))
def ground(x, z):
    """the height cloudball stands its players on (render/mound_shape.js regMoundY)"""
    r = np.hypot(x, z - CZ); hw = RUB[1] + 18 * IN; front = sat(1 - np.maximum(0, z - (RUB[3] + 6 * IN)) * IN / FT / H); dT = np.hypot(np.maximum(0, abs(x) - hw), np.maximum(0, RUB[2] - 22 * IN - z)); dE = np.maximum(R - r, 0)
    return H * front * (1 - smooth(0, 1, dT / np.maximum(dT + dE, 1e-9))) * smooth(0, .25, dE)
def mound():
    """rings round the middle instead of a square grid: the edge is a clean circle. One flat colour, so everything else is in the normals:
    a rake pattern, the holes the pitcher's feet dig, the rubber standing out of the clay"""
    n = 48; K = Kit(); e = .004; radii = R * np.array([.10, .22, .34, .46, .58, .69, .79, .87, .935, 1.]); rng = np.random.default_rng(171)
    lift = lambda x, z: .002 + .007 * np.exp(-ground(x, z) / .012)                    # clear of the grass where the mound is thin
    dig = lambda x, z: sum(d * np.exp(-((x - a) / w) ** 2 - ((z - b) / l) ** 2) for a, b, w, l, d in ((-.16, -18.12, .17, .20, .020), (.14, -18.14, .15, .18, .016), (-.12, -16.62, .22, .30, .022), (.20, -16.72, .20, .28, .018)))
    def normal(x, z, k): f = lambda x, z: ground(x, z) - 2.2 * dig(x, z); return unit(V(-(f(x + e, z) - f(x - e, z)) / 2 / e, 1, -(f(x, z + e) - f(x, z - e)) / 2 / e) + k)
    def pt(x, z, k=0): y = float(ground(x, z) + lift(x, z) - dig(x, z) * .5); return V(x, y, z), normal(x, z, k)
    ring = [[pt(r * np.sin(2 * pi * (i + .5 * (q % 2)) / n), CZ + r * np.cos(2 * pi * (i + .5 * (q % 2)) / n), rng.normal(0, .045, 3) * [1, 0, 1]) for i in range(n)] for q, r in enumerate(radii)]
    ring[-1] = [(V(R * np.sin(2 * pi * (i + .5) / n), 0.002, CZ + R * np.cos(2 * pi * (i + .5) / n)), V(0, 1, 0)) for i in range(n)]
    up = (0, 1, 0); c = pt(0, CZ)
    tri = lambda *q: K.face([p for p, _ in q], up, None, [k for _, k in q])
    inner = ring[0]                                                                    # the middle is coarser: every fourth point
    for i in range(0, n, 4): tri(c, inner[i], inner[(i + 4) % n])
    for i in range(0, n, 4):
        a, b = inner[i], inner[(i + 4) % n]; o = [ring[1][(i + k) % n] for k in range(5)]
        for k in range(4): tri(a if k < 2 else b, o[k], o[k + 1])
        tri(a, o[2], b)
    for q in range(1, len(radii) - 1):
        A, B = ring[q], ring[q + 1]; s = q % 2
        for i in range(n):
            j = (i + 1) % n
            if s: tri(A[i], B[j], B[i]); tri(A[i], A[j], B[j])
            else: tri(A[i], A[j], B[i]); tri(A[j], B[j], B[i])
    # the rubber: a slab with a dark rim (normals to the side), lower than a shoe sole is thick
    x0, x1, z0, z1 = RUB; y = H + .002; t = .010; w = .028; S = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; O = [(x0 - w, z0 - w), (x1 + w, z0 - w), (x1 + w, z1 + w), (x0 - w, z1 + w)]
    K.face([V(a, y + t, b) for a, b in S], up)
    for i in range(4): j = (i + 1) % 4; K.face([V(O[i][0], y + .003, O[i][1]), V(O[j][0], y + .003, O[j][1]), V(S[j][0], y + t, S[j][1]), V(S[i][0], y + t, S[i][1])], up, None, [(0, -1, 0)] * 4)
    P, N, _, F = K.arrays(); return {'mound': (P, N, None, None, F)}

# ---------------------------------------------------------------- on-deck circle
def ondeck():
    n = 32; R0, h, b = .762, .009, .022; M = Kit(); G = Kit(); at = lambda r, y, i: V(r * np.sin(2 * pi * i / n), y, r * np.cos(2 * pi * i / n)); up = (0, 1, 0)
    M.face([at(R0 - b, h, i) for i in range(n)], up)
    for i in range(n): o = at(1, 0, i + .5); M.face([at(R0, -h, i), at(R0, -h, i + 1), at(R0 - b, h, i + 1), at(R0 - b, h, i)], o + V(0, .4, 0), None, [at(1, .5, i), at(1, .5, i + 1), at(.8, .8, i + 1), at(.8, .8, i)])
    for i in range(n): G.face([at(.6, 0, i), at(.6, 0, i + 1), at(.7, 0, i + 1), at(.7, 0, i)], up)
    for s in (1, -1):                                                                   # two crossed bats and a ball above them, in the ring's colour
        a = s * .72; d, w = V(np.sin(a), 0, -np.cos(a)), V(np.cos(a), 0, np.sin(a)); prof = [(-.43, .034), (-.405, .034), (-.40, .014), (-.10, .019), (.20, .046), (.38, .050), (.43, .028)]
        for (u, p), (v, q) in zip(prof, prof[1:]):
            G.face([d * u - w * p, d * u + w * p, d * v + w * q, d * v - w * q], up)
    G.face([V(.075 * np.sin(2 * pi * i / 10), 0, -.36 + .075 * np.cos(2 * pi * i / 10)) for i in range(10)], up)
    out = {}
    for k, q, r in (('mat', M, .762), ('ring', G, .7)): P, N, _, F = q.arrays(); out[k] = (P, N, None, np.stack([.5 + P[:, 0] / 2 / r, .5 - P[:, 2] / 2 / r], 1), F)
    return out

MAKE = {'dugout_home': lambda: dugout(-1), 'dugout_road': lambda: dugout(1), 'mound': mound, 'ondeck': ondeck}
if __name__ == '__main__':
    for k in sys.argv[1:] or MAKE: write(k, MAKE[k]())
