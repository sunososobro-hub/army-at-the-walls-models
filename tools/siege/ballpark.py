"""Ballpark, ordinary quality (#171): pitcher's mound and on-deck circle; low-poly. python3 tools/siege/ballpark.py [name ...]
cloudball gives every part its own material: mound and mat have one colour each, the ring has the team's. The dugouts are in dugout.py (#168)."""
import json, os, struct, sys
import numpy as np
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/modern/lowpoly/ballpark/simple'); pi = np.pi
V = lambda *a: np.array(a, float)
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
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
    x0, x1, z0, z1 = RUB; y = H + .002; t = .007; w = .028; S = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; O = [(x0 - w, z0 - w), (x1 + w, z0 - w), (x1 + w, z1 + w), (x0 - w, z1 + w)]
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

MAKE = {'mound': mound, 'ondeck': ondeck}
if __name__ == '__main__':
    for k in sys.argv[1:] or MAKE: write(k, MAKE[k]())
