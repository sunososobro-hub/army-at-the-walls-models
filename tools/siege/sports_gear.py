"""Baseball gear (#223): fielder's glove, catcher's mask, bat, ball; low-poly. python3 tools/siege/sports_gear.py [name ...]
Needs: pip install numpy scipy scikit-image fast-simplification
cloudball gives each part one material (glove leather: a leather picture through the UVs; web, bat, mask: the file's colour), so the shapes must read without colour.
Vertex colours (red stitches, grip tape, worn pocket) are for other games and the photos: cloudball does not read them. All shapes are made here, CC0."""
import json, os, struct, sys
import numpy as np
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/modern/lowpoly/sports_gear'); pi = np.pi
V = lambda *a: np.array(a, float)
unit = lambda v: np.asarray(v, float) / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

class Part:
    """triangles with a point, normal, uv and colour per corner"""
    def __init__(self): self.v, self.f, self.at = [], [], {}
    def put(self, p, n, uv=(0, 0), c=(1, 1, 1)):
        k = (*np.round(p, 5), *np.round(unit(n), 2), *np.round(uv, 4), *np.round(np.clip(c, 0, 1), 3))
        if k not in self.at: self.at[k] = len(self.v); self.v.append(k)
        return self.at[k]
    def tri(self, a, b, c, out=None):
        P = [np.array(self.v[i][:3]) for i in (a, b, c)]; g = np.cross(P[1] - P[0], P[2] - P[0])
        if np.linalg.norm(g) < 1e-10: return
        o = sum(np.array(self.v[i][3:6]) for i in (a, b, c)) if out is None else out
        self.f.append((a, b, c) if g @ o >= 0 else (a, c, b))
    def quad(self, a, b, c, d, out=None): self.tri(a, b, c, out); self.tri(a, c, d, out)
    def flat(self, P, out, c=(1, 1, 1)):
        P = [np.asarray(p, float) for p in P]; n = np.cross(P[1] - P[0], P[2] - P[0]); n = n if n @ out > 0 else -n; ix = [self.put(p, n, (0, 0), c) for p in P]
        for k in range(1, len(ix) - 1): self.tri(ix[0], ix[k], ix[k + 1], n)
    def tube(self, path, a, b, up, n=4, closed=False, caps=True, c=(1, 1, 1), turn=.5, sharp=False):
        """rod along a path: half width a (across), half height b (along up: one vector or one per point); a and b may differ per point. sharp: strap with hard edges"""
        path = np.asarray(path, float); m = len(path); up = np.broadcast_to(np.asarray(up, float), (m, 3)); a, b = np.broadcast_to(a, m), np.broadcast_to(b, m); R = []
        for i in range(m):
            t = unit(path[(i + 1) % m] - path[i - 1]) if closed else unit(path[min(i + 1, m - 1)] - path[max(i - 1, 0)]); s = unit(np.cross(t, up[i])); u = np.cross(s, t); r = []
            for k in range(n):
                th = 2 * pi * (k + turn) / n; o = np.cos(th) * s * a[i] + np.sin(th) * u * b[i]
                if sharp: o = o * 2 ** .5
                r.append((path[i] + o, np.cos(th) * s / a[i] + np.sin(th) * u / b[i], s, u))
            R.append(r)
        for i in range(m if closed else m - 1):
            A, B = R[i], R[(i + 1) % m]
            for k in range(n):
                l = (k + 1) % n; q = [A[k], A[l], B[l], B[k]]; g = np.cross(q[1][0] - q[0][0], q[3][0] - q[0][0]); g = g if g @ (q[0][1] + q[1][1]) > 0 else -g
                self.quad(*[self.put(p[0], g if sharp else p[1], (0, 0), c) for p in q], out=g)
        if caps and not closed:
            for r, d in ((R[0], path[0] - path[1]), (R[-1], path[-1] - path[-2])): self.flat([p[0] for p in r], d, c)

def write(name, parts, colour=()):
    """parts: {node: Part}; colour: nodes that carry vertex colours; node, mesh and material names, colours and the rest are taken over from the file being replaced"""
    path = f'{DIR}/{name}.glb'; b = open(path, 'rb').read(); old = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]]); blob, views, acc, meshes, tris, box = b'', [], [], [], 0, []
    def add(a, t, tgt, **k):
        nonlocal blob; d = a.tobytes(); st = {} if t == 'SCALAR' else {'byteStride': a.dtype.itemsize * a.shape[1]}
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt, **st}); blob += d + b'\0' * (-len(d) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': {'f4': 5126, 'u2': 5123, 'i1': 5120, 'u1': 5121}[a.dtype.str[1:]], 'count': len(a), 'type': t, **k}); return len(acc) - 1
    for m in old['meshes']:
        K = parts[m['name']]; A = np.array(K.v); P = A[:, :3].astype('<f4'); N = np.c_[np.round(unit(A[:, 3:6]) * 127), np.zeros(len(A))].astype('i1')
        at = {'POSITION': add(P, 'VEC3', 34962, min=P.min(0).tolist(), max=P.max(0).tolist())}
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': N.nbytes, 'target': 34962, 'byteStride': 4}); blob += N.tobytes(); acc.append({'bufferView': len(views) - 1, 'componentType': 5120, 'normalized': True, 'count': len(N), 'type': 'VEC3'}); at['NORMAL'] = len(acc) - 1
        at['TEXCOORD_0'] = add(np.round(np.clip(A[:, 6:8], 0, 1) * 65535).astype('<u2'), 'VEC2', 34962, normalized=True)
        if m['name'] in colour: at['COLOR_0'] = add(np.c_[np.round(A[:, 8:11] * 255), np.full(len(A), 255)].astype('u1'), 'VEC4', 34962, normalized=True)
        F = np.array(K.f, '<u2').ravel(); meshes.append({'name': m['name'], 'primitives': [{'attributes': at, 'indices': add(F, 'SCALAR', 34963), 'material': m['primitives'][0]['material']}]}); tris += len(F) // 3; box += [P.min(0), P.max(0)]
    j = {**old, 'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege/sports_gear.py', 'copyright': 'CC0'}, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    box = np.array(box); print(f'{name}: {tris} triangles ({", ".join(f"{k} {len(p.f)}" for k, p in parts.items())}), {os.path.getsize(path)} bytes, box {box.min(0).round(4)} {box.max(0).round(4)}')

# ---------------------------------------------------------------- ball
def ball():
    """evenly spread points on a sphere (rounder outline than rings for the same count) and red stitches along the real seam curve"""
    from scipy.spatial import ConvexHull
    R, n = .042, 118; k = np.arange(n) + .5; ph = np.arccos(1 - 2 * k / n); th = pi * (1 + 5 ** .5) * k; P = np.c_[np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)]
    for _ in range(300):
        d = P[:, None] - P[None]; r = np.linalg.norm(d, axis=2) + np.eye(n); P = unit(P + .02 / n * (d / r[..., None] ** 3).sum(1))
    K = Part(); uv = lambda p: (np.arctan2(p[2], p[0]) / 2 / pi + .5, np.arcsin(np.clip(p[1], -1, 1)) / pi + .5); white, red = (1, .985, .95), (.62, .02, .03)
    ix = [K.put(p * R, p, uv(p), white) for p in P]
    for t in ConvexHull(P).simplices: K.tri(*[ix[i] for i in t])
    t = np.linspace(0, 2 * pi, 2001); a = .44; S = unit(np.c_[np.cos(t) * (1 - a) + a * np.cos(3 * t), np.sin(t) * (1 - a) - a * np.sin(3 * t), 2 * (a * (1 - a)) ** .5 * np.sin(2 * t)])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]; m = 36; at = lambda s: unit(np.array([np.interp(s % L[-1], L, S[:, i]) for i in range(3)]))
    for i in range(m):
        s = L[-1] * i / m; p = at(s); T = unit(at(s + .01) - at(s - .01)); B = np.cross(p, T)
        for g in (-1, 1):                                        # one V: two short bars leaning along the seam
            a0, a1 = p + B * g * .02, p + B * g * .15 + T * .085; w = unit(np.cross(a1 - a0, p)) * .026
            K.quad(*[K.put(unit(q) * R * 1.0015, q, uv(unit(q)), red) for q in (a0 - w, a0 + w, a1 + w, a1 - w)], out=p)
    write('ball', {'ball': K}, ['ball'])

# ---------------------------------------------------------------- bat
def bat():
    """turned wood: wide knob, thin handle, long even swell, round shoulder and a cupped end; the handle is taped"""
    wood, tape, burnt = (1, 1, 1), (.09, .1, .13), (.62, .55, .48)
    Q = [(0, -.03, wood), (.019, -.03, wood), (.0236, -.0245, wood), (.0225, -.0165, wood), (.0137, -.004, tape), (.0128, .1, tape), (.0138, .235, tape), (.0195, .39, wood), (.0285, .52, wood), (.0334, .64, wood), (.034, .755, wood), (.0312, .807, wood), (.0225, .825, burnt), (0, .813, burnt)]
    K = Part(); n = 12; r, y = np.array([q[0] for q in Q]), np.array([q[1] for q in Q]); L = (y - y[0]) / .855
    for i in range(len(Q) - 1):
        def nrm(j):                                              # smooth along the side, sharp at the cup rim
            a, b = (j - 1, j + 1) if 0 < j < len(Q) - 1 else (i, i + 1)
            if j == len(Q) - 2: a, b = i, i + 1
            if j == 1: a, b = i, i + 1
            return y[b] - y[a], r[a] - r[b]
        c = tape if 4 <= i < 6 else burnt if i == len(Q) - 2 else wood; rows = []
        for j in (i, i + 1):
            h, v = nrm(j); rows.append([K.put((r[j] * np.sin(2 * pi * k / n), y[j], r[j] * np.cos(2 * pi * k / n)), (h * np.sin(2 * pi * k / n), v, h * np.cos(2 * pi * k / n)) if r[j] else (0, 1 if i else -1, 0), (k / n, L[j]), c) for k in range(n + 1)])
        for k in range(n):
            if r[i] == 0: K.tri(rows[0][k], rows[1][k], rows[1][k + 1])
            elif r[i + 1] == 0: K.tri(rows[0][k], rows[1][k], rows[0][k + 1])
            else: K.quad(rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k])
    write('bat', {'bat': K}, ['bat'])

# ---------------------------------------------------------------- glove. Frame: -y wrist to finger tips, +x the pocket side, +z the thumb side
smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
def capsule(p, a, b, ra, rb, flat=1.):
    """tapered rod; flat: how much thicker in x than wide"""
    s = V(1 / flat, 1, 1); p, a, b = p * s, a * s, b * s; d = b - a; h = np.clip((p - a) @ d / (d @ d), 0, 1); return (np.linalg.norm(p - a - h[..., None] * d, axis=-1) - (ra + (rb - ra) * h)) * min(flat, 1)
FINGERS = [((-.010, -.098, -.045), (-.011, -.165, -.0550), (.009, -.2025, -.0590), .0152, .0134), ((-.012, -.100, -.0190), (-.013, -.178, -.0260), (.009, -.2220, -.0290), .0153, .0140),
           ((-.012, -.100, .0060), (-.013, -.180, .0030), (.009, -.2245, .0015), .0153, .0140), ((-.010, -.095, .0290), (-.011, -.172, .0310), (.009, -.2140, .0320), .0152, .0136)]
THUMB = ((-.006, -.026, .044), (-.004, -.088, .0740), (.012, -.1560, .0845), .0190, .0158)
def glove_sdf(p):
    e = (p - V(-.008, -.066, -.004)) / V(.026, .074, .066); l = np.linalg.norm(e, axis=-1); d = (l - 1) * .03                     # hand part
    d = smin(d, capsule(p, V(.004, -.020, -.030), V(.006, -.072, -.055), .017, .0145), .014)                                        # little-finger heel pad
    d = smin(d, capsule(p, V(.004, -.016, .020), V(.004, -.050, .052), .0175, .017), .014)                                          # thumb heel pad
    d = smin(d, (np.linalg.norm((p - V(-.010, -.100, -.013)) / V(.0150, .058, .052), axis=-1) - 1) * .0150, .008)   # the fingers are joined at the root
    f = np.full(p.shape[:-1], 9.)
    for a, b, c, ra, rb in FINGERS: f = smin(f, smin(capsule(p, V(*a), V(*b), ra, (ra + rb) / 2, 1.25), capsule(p, V(*b), V(*c), (ra + rb) / 2, rb, 1.12), .006), .0008)
    a, b, c, ra, rb = THUMB; t = smin(capsule(p, V(*a), V(*b), ra, (ra + rb) / 2), capsule(p, V(*b), V(*c), (ra + rb) / 2, rb), .006)
    d = smin(smin(d, f, .010), t, .009)
    ball = .080 - np.linalg.norm(p - V(.073, -.100, .014), axis=-1)                                                                # the pocket
    return -smin(-d, -ball, .007)
def grad(p, h=.0012): return unit(np.stack([glove_sdf(p + h * e) - glove_sdf(p - h * e) for e in np.eye(3)], -1))
def surface(y, z, side, off=0.):
    """the point where a line along x meets the glove from the front (+1) or the back (-1)"""
    x = side * np.linspace(.06, -.06, 1201); d = glove_sdf(np.c_[x, np.full(1201, y), np.full(1201, z)]); i = np.argmax(d < 0); p = V(x[i], y, z); n = grad(p[None])[0]; return p + n * off, n

def glove(target=800):
    import fast_simplification as fs
    from skimage.measure import marching_cubes
    h = .002; lo, hi = V(-.05, -.25, -.085), V(.05, .02, .115); ax = [np.arange(a, b, h) for a, b in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    P, F, *_ = marching_cubes(glove_sdf(G), 0, spacing=(h,) * 3); P = (P + lo) * 100                                               # in cm: the simplifier stops early on tiny numbers
    for n in (6000, 2500, target): P, F = fs.simplify(P.astype('f4'), F.astype('i4'), target_count=n, agg=4)
    P = P.astype(float) / 100
    for _ in range(3): P -= .8 * glove_sdf(P)[:, None] * grad(P)
    N = grad(P); K, W = Part(), Part(); pocket = np.clip(1 - np.linalg.norm(P - V(0, -.094, .012), axis=1) / .06, 0, 1) * (N[:, 0] > 0)
    dark = np.clip((glove_sdf(P + N * .008) / .008 - .35) / .5, 0, 1)                                                              # valleys darker, pocket worn
    ix = [K.put(p, n, (p[2] / .25 + .5, p[1] / .25 + 1), V(1, 1, 1) * (.45 + .5 * a) * (1 - .3 * q)) for p, n, a, q in zip(P, N, dark, pocket)]
    for t in F: K.tri(*[ix[i] for i in t])
    strap = lambda pts, a, b=.0024, up=(1, 0, 0), **k: W.tube(pts, a, b, up, sharp=True, **k)
    # web between thumb and first finger: top strap, bottom strap, two posts, cross lace
    T = lambda s: V(.006 - .016 * (1 - s), -.082 - .080 * s, .058 + .017 * s); I = lambda s: V(.000 - .012 * (1 - s), -.098 - .098 * s, .040 + .003 * s)   # along the thumb, along the finger
    M = lambda s, u: T(s) * (1 - u) + I(s) * u + V(-.002 * np.sin(pi * u), 0, 0)
    U = unit(np.cross(I(.5) - T(.5), M(1, .5) - M(0, .5))); U = U * np.sign(U[0])                                                 # out of the web
    for s, a in ((.95, .0085), (.60, .0045), (.28, .0045)): strap([M(s, u) for u in (-.05, .25, .5, .75, 1.05)], a, .0034, U, caps=False)
    for u, a in ((.27, .0038), (.73, .0038)): strap([M(s, u) for s in (1.07, .53, .06)], a, .0046, U)
    strap([M(s, .5) for s in (.98, .53, .06)], (.0165, .0150, .0105), .0008, U, caps=False, c=(.45, .45, .45))                         # closed behind the straps, so nothing white shines through
    # lace through the finger tips, knotted at the little finger
    for (p, q) in zip(FINGERS[:-1], FINGERS[1:]):
        a, b = V(*p[2]), V(*q[2]); m = (a + b) / 2; W.tube([a + (0, .016, 0), m + V(.004, .014, 0), b + (0, .016, 0)], .0032, .0032, (1, 0, 0), n=4, caps=False)
    # stitches over the rim of the heel, strap over the back of the wrist
    for y, z in ((-.082, -.0600), (-.064, -.0610), (-.046, -.0565), (-.030, -.0480), (-.018, -.0350)):
        p, n = surface(y, z, 1, .0008); o = unit(V(0, -.066, -.004) - p); W.tube([p + o * .008, p + n * .0012, p - o * .0065 - V(.006, 0, 0)], .0026, .0016, n, n=3, turn=.25, caps=False)
    strap([surface(-.030, z, -1, o)[0] for z, o in ((-.056, -.004), (-.044, .0010), (-.014, .0014), (.014, .0014), (.046, .0010), (.058, -.004))], (.0065, .008, .0085, .0085, .008, .0065), .0022, caps=False)
    write('glove', {'leather': K, 'web': W}, ['leather', 'web'])

# ---------------------------------------------------------------- mask. +z out of the face
def mask():
    """round steel bars bent around the face with a wide gap for the eyes, on a padded frame: forehead, both cheeks, chin"""
    B, D = Part(), Part(); r = .0052
    def on(x, y): return V(x, y, .1225 - 2.9 * x * x - 1.1 * max(0, y + .02) ** 2 * 4 - 2.2 * max(0, -.105 - y) ** 2)              # the cage: a bowl in front of the face
    rod = lambda P, **k: B.tube(P, r, r, k.pop('up', (0, 0, 1)), **k)
    ring = [(0, .0245), (.045, .021), (.082, -.002), (.097, -.045), (.090, -.092), (.062, -.134), (.026, -.1545)]; ring += [(-x, y) for x, y in ring[:0:-1]]
    rod([on(x, y) for x, y in ring], closed=True)
    for y, w in ((-.006, .080), (-.066, .096), (-.104, .083)): rod([on(x, y + .004 * (1 - (x / w) ** 2)) + V(0, 0, .003) for x in np.linspace(-w, w, 5)], caps=False)
    for s in (-1, 1): rod([on(s * x, y) for x, y in ((.030, -.064), (.024, -.153))], caps=False, up=(0, 0, 1)); rod([on(s * x, y) for x, y in ((.030, .022), (.031, -.004))], caps=False)
    def pad(path, w, t, up):                                       # cushion: flat back, round front, thinner ends
        m = len(path); k = np.r_[.62, np.ones(m - 2), .62]; D.tube(path, w * k, t * k, up, n=6, turn=0)
    for s in (-1, 1): pad([V(s * x, y, z) for x, y, z in ((.093, -.004, .073), (.1015, -.036, .070), (.1015, -.085, .071), (.080, -.128, .085))], .0215, .0185, V(s, 0, 0))
    pad([V(x, .012 - 1.6 * x * x, .099 - 3 * x * x) for x in (-.062, -.024, .024, .062)], .0125, .0095, (0, 0, 1))
    pad([V(x, -.133 + 2 * x * x, .098 - 3 * x * x) for x in (-.040, 0, .040)], .0125, .009, (0, 0, 1))
    write('mask', {'bars': B, 'pads': D}, [])

ALL = dict(ball=ball, bat=bat, glove=glove, mask=mask)
if __name__ == '__main__':
    for n in sys.argv[1:] or ALL: ALL[n]()
