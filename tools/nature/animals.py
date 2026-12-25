"""Dolphin, hawk and tiger deity (虎爺) of taiwan/lowpoly/animals.
python3 tools/nature/animals.py [output folder] [name]      needs: pip install numba scikit-image bpy
Metres, front +z. The dolphin has vertex colours; the hawk and the tiger have one node and one flat material per colour (c_<hex>)."""
import json, math, os, struct, sys
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'temple'))
from figkit import A, Fig, cap, cast, ell, join, lin, rot, unit

def write(path, name, nodes, mats, colours=False):
    """nodes: [(node name, material index, P, N, C)] with loose triangle corners"""
    views, acc, blob, meshes, out = [], [], b'', [], []
    def put(a, typ, target, **k):
        nonlocal blob
        comp = {'f': 5126, 'u': 5123}[a.dtype.kind]; views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, 'target': target}); blob += a.tobytes(); blob += b'\0' * (-len(blob) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': comp, 'count': len(a), 'type': typ, **k}); return len(acc) - 1
    lo, hi, total = np.full(3, 9e9), np.full(3, -9e9), 0
    for nm, mat, P, N, C in nodes:
        P, N, C = (x.reshape(-1, 3) for x in (P, N, C)); key = np.round(np.concatenate([P * 2e4, N * 60] + ([C * 200] if colours else []), 1)).astype(int); _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        p = P[ix].astype(np.float32); at = {'POSITION': put(p, 'VEC3', 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), 'NORMAL': put(N[ix].astype(np.float32), 'VEC3', 34962)}
        if colours: at['COLOR_0'] = put(np.round(np.c_[np.clip(C[ix], 0, 1), np.ones(len(ix))] * 65535).astype(np.uint16), 'VEC4', 34962, normalized=True)
        meshes.append({'primitives': [{'attributes': at, 'mode': 4, 'material': mat, 'indices': put(inv.ravel().astype(np.uint16), 'SCALAR', 34963)}]}); out.append({'name': nm, 'mesh': len(meshes) - 1}); lo, hi, total = np.minimum(lo, p.min(0)), np.maximum(hi, p.max(0)), total + len(P) // 3
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/nature/animals.py', 'copyright': 'CC0 1.0, sunososobro-hub'}, 'scene': 0, 'scenes': [{'name': name, 'nodes': [len(out)]}], 'nodes': out + [{'name': name, 'children': list(range(len(out)))}], 'materials': mats, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {total} triangles, {os.path.getsize(path)} bytes, box {lo.round(3)} {hi.round(3)}, size {(hi - lo).round(3)}')

def flat(h, rough, both=False): return {'name': 'c_' + h, **({'doubleSided': True} if both else {}), 'pbrMetallicRoughness': {'baseColorFactor': [*map(float, lin('#' + h)), 1], 'roughnessFactor': rough, 'metallicFactor': 0}}
class Parts:
    """one Fig per (part, colour)"""
    def __init__(self): self.f = {}
    def __call__(self, part, h): return self.f.setdefault((part, h), Fig())
    def save(self, path, name, rough, first, both=(), label=None):
        """first: materials that keep their old place in the list; both: parts whose material shows both faces"""
        cols = list(first) + sorted({h for _, h in self.f} - set(first)); mats = [flat(h, rough, any(p in both for p, c in self.f if c == h)) for h in cols]; n, nodes = {}, []
        for (part, h), f in sorted(self.f.items(), key=lambda kv: (cols.index(kv[0][1]), kv[0][0])): n[part] = n.get(part, 0) + 1; nodes.append((label(n[part] - 1, h) if label else f'{part}_{n[part]}', cols.index(h), *f.merged()))
        write(path, name, nodes, mats)

def mix(a, b, t): return a + (b - a) * np.clip(t, 0, 1)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def curve(P, n):
    """n points along a smooth curve through P"""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for x in np.linspace(0, len(P) - 1, n): i = min(int(x), len(P) - 2); t = x - i; a, b, c, d = Q[i:i + 4]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(o)
def mirror(T): T = np.asarray(T, float).reshape(-1, 3, 3) * A(-1, 1, 1); return T[:, ::-1]

# ---- dolphin ----
def dolphin(path):
    f = Fig(); BACK, SIDE, BELLY, DARK = lin('#3f566c'), lin('#8298a8'), lin('#eef0ec'), lin('#12181e')
    #     z     top   bottom  half width
    S = [(1.612, -.035, -.06, .022), (1.57, .005, -.10, .062), (1.36, .035, -.125, .083), (1.27, .10, -.14, .112), (1.19, .195, -.16, .160), (1.02, .262, -.21, .222), (.72, .305, -.285, .288), (.30, .325, -.332, .322), (-.15, .322, -.322, .312), (-.60, .285, -.262, .255), (-1.0, .228, -.155, .170), (-1.33, .172, -.035, .088), (-1.56, .135, .035, .040), (-1.70, .105, .065, .012)]
    K = 12; G, C = [], []
    for z, t, b, w in S:
        a = np.arange(K) * 2 * math.pi / K; m, h = (t + b) / 2, (t - b) / 2; G.append(np.stack([w * np.cos(a), m + h * np.sin(a), np.full(K, z)], 1)); s = np.sin(a)
        cape = .30 - .35 * smooth(-.4, -1.4, z) + .10 * smooth(.4, 1.1, z); c = np.stack([mix(mix(BELLY, SIDE, smooth(-.62, -.05, v)), BACK, smooth(cape - .3, cape + .42, v)) for v in s]); C.append(c)
    G, C = np.array(G), np.array(C); T, D = [], []
    for i in range(len(G) - 1):
        for j in range(K):
            q = [(i, j), (i, (j + 1) % K), (i + 1, (j + 1) % K), (i + 1, j)]
            for t in ((0, 1, 2), (0, 2, 3)): T.append([G[q[k]] for k in t][::-1]); D.append([C[q[k]] for k in t][::-1])
    c = G[0].mean(0)
    for j in range(K): T.append([c, G[0][j], G[0][(j + 1) % K]]); D.append([C[0][3], C[0][j], C[0][(j + 1) % K]])
    T, D = np.array(T), np.array(D); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]).sum(1)
    if np.einsum('ij,ij', np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), T.mean(1) - A(0, 0, 0)) < 0: T, D = T[:, ::-1], D[:, ::-1]
    skin = f.tris(T, D, 75)
    def fin(rows, up, both, tone=(BACK, BACK), thick=.02):
        """rows root -> tip: (leading edge, trailing edge); a lens section with a thick front"""
        R = []
        for i, (a, b) in enumerate(rows): a, b = np.asarray(a, float), np.asarray(b, float); w = thick * (1 - i / (len(rows) - 1)) ** .7; m = a + (b - a) * .32; R.append([a, m + up * w, b, m - up * w])
        T, D = [], []
        for i in range(len(R) - 1):
            for j in range(4):
                q = [R[i][j], R[i][(j + 1) % 4], R[i + 1][(j + 1) % 4], R[i + 1][j]]; c = tone[0] if j < 2 else tone[1]
                for t in ((0, 1, 2), (0, 2, 3)): T.append([q[k] for k in t]); D.append([c] * 3)
        T, D = np.array(T), np.array(D); F = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); mid = T.mean(1); side = np.array([up * (1 if (k // 2) % 4 < 2 else -1) for k in range(len(T))])
        if (F * side).sum() < 0: T = T[:, ::-1]
        f.tris(T, D, 50)
        if both: f.tris(mirror(T), D[:, ::-1], 50)
    bez = lambda a, b, c, t: (1 - t) ** 2 * A(*a) + 2 * t * (1 - t) * A(*b) + t * t * A(*c); t5, t6 = np.linspace(0, 1, 6), np.linspace(0, 1, 7)
    fin([(bez((0, .28, .17), (0, .60, -.10), (0, .71, -.47), t), bez((0, .26, -.40), (0, .42, -.25), (0, .705, -.475), t)) for t in t5], A(1, 0, 0), False, thick=.036)
    fin([(bez((.22, -.17, .84), (.47, -.23, .76), (.573, -.315, .33), t), bez((.24, -.20, .50), (.38, -.24, .52), (.57, -.317, .325), t)) for t in t5], unit(A(.25, 1, 0)), True, (BACK, mix(BACK, SIDE, .5)), .03)
    fin([(bez((0, .10, -1.36), (.30, .115, -1.42), (.50, .10, -1.79), t), bez((0, .10, -1.66), (.20, .105, -1.62), (.495, .10, -1.79), t)) for t in t6], A(0, 1, 0), True, (BACK, mix(BACK, SIDE, .35)), .03)
    # mouth line, eye, blowhole lie on the skin
    def stick(P, lift, axis=0):
        P = np.asarray(P, float); O = P.copy(); d = np.zeros_like(P)
        if axis == 0: O[:, 0] = 2; d[:, 0] = -1
        else: O[:, 1] = 2; d[:, 1] = -1
        h = cast(O, d, skin); return O + d * (h - lift)[:, None]
    L = curve([(0, -.059, 1.545), (0, -.058, 1.44), (0, -.050, 1.28), (0, -.005, 1.13)], 8); w = np.r_[.007, np.full(5, .008), .007, .001]; up, dn = stick(L + np.c_[w * 0, w, w * 0], .006), stick(L - np.c_[w * 0, w, w * 0], .006)
    M = [t for i in range(7) for t in ([dn[i], up[i], up[i + 1]], [dn[i], up[i + 1], dn[i + 1]])]
    def face(T, c, n):
        T = np.asarray(T, float)
        if (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) @ n).sum() < 0: T = T[:, ::-1]
        f.tris(T, c, 60); return T
    f.tris(mirror(face(M, DARK, A(1, 0, 0))), DARK, 60); a = np.arange(8) * math.pi / 4
    for r, c, lift in ((.052, mix(BACK, DARK, .35), .004), (.027, DARK, .012)): E = stick(np.stack([a * 0, .058 + r * .8 * np.sin(a), 1.04 + r * 1.25 * np.cos(a)], 1), lift); f.tris(mirror(face([[E.mean(0) + A(.004, 0, 0), E[i], E[(i + 1) % 8]] for i in range(8)], c, A(1, 0, 0))), c, 60)
    B = stick(np.stack([.035 * np.cos(a), a * 0, .93 + .016 * np.sin(a)], 1), .004, 1); face([[B[0], B[i], B[i + 1]] for i in range(1, 7)], DARK, A(0, 1, 0))
    P, N, C = f.merged(); write(path, 'dolphin', [('body_1', 0, P, N, C)], [{'name': 'vcolor', 'pbrMetallicRoughness': {'roughnessFactor': .6, 'metallicFactor': 0}}], True)

# ---- hawk: crested serpent eagle (大冠鷲), soaring ----
def hawk(path):
    K = Parts(); DK, BR, TAN, WH, YE, BL = '3c2e22', '4e3a2a', '6a4c34', 'e6dcc6', 'e0a92c', '15110e'
    def face(part, c, T, n, crease=30):
        T = np.asarray(T, float).reshape(-1, 3, 3); s = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) @ np.asarray(n, float); T = np.where((s < 0)[:, None, None], T[:, ::-1], T); K(part, c).tris(T, (1, 1, 1), crease); return T
    quad = lambda a, b, c, d: [[a, b, c], [a, c, d]]
    lift = lambda x: .012 + .085 * (x / 2.1) ** 2.2                                                # the wing bends up towards the tip
    def wing(c, T, n):
        T = face('wing', c, T, n); K('pose', c).tris(mirror(T), (1, 1, 1), 30)
    X = np.array([0, .26, .52, .78, 1.04, 1.30]); LE = np.interp(X, [0, .42, .86, 1.08, 1.30], [.20, .27, .372, .385, .33]); TE = np.interp(X, [0, .2, .42, .64, .86, 1.08, 1.30], [-.27, -.345, -.375, -.36, -.32, -.27, -.20])
    def row(k, y, notch=0):
        """points across the wing at chord fraction k (0 front, 1 back)"""
        return [A(x, lift(x) + y, l + (t - l) * k) for x, l, t in zip(X, LE, TE)]
    def saw(P, back=.030):
        """feather ends: between two ribs the edge steps in"""
        o = []
        for a, b in zip(P[:-1], P[1:]): o.append((a, a + (b - a) * .82 + A(0, 0, -back * .2), b + A(0, 0, back)))
        return o
    front, end = row(0, 0), row(1, 0)
    for y, n, bands in ((.022, A(0, 1, 0), ((.30, TAN), (.62, BR), (1, DK))), (-.010, A(0, -1, 0), ((.58, TAN), (.82, WH), (1, BL)))):
        prev = front
        for k, c in bands:
            if k < 1: cur = row(k, y * (1 - k * .6)); wing(c, [t for i in range(len(X) - 1) for t in quad(prev[i], prev[i + 1], cur[i + 1], cur[i])], n); prev = cur
            else: wing(c, [t for i, (p, q, r) in enumerate(saw(end)) for t in ([prev[i], p, q], [prev[i], q, prev[i + 1]], [prev[i + 1], q, r])], n)
    # six spread primaries
    for i in range(6):
        s = i / 5; root = A(1.235 + .05 * (1 - s), 0, .30 - .47 * s); ang = math.radians(4 - 44 * s ** 1.15); ln = [.70, .80, .80, .72, .60, .47][i]; d = A(math.cos(ang), 0, math.sin(ang)); b = A(-d[2], 0, d[0]); w = .058
        def at(t, side): p = root + d * ln * t + b * w * side * (1.15 if t < .2 else 1 if t < .7 else .72); p[1] = lift(p[0]) + .006 * (3 - i) * t; return p
        tip = root + d * ln * 1.0 + b * w * -.2; tip[0] = min(tip[0], 2.1); tip[1] = lift(tip[0])
        for y, n, bands in ((.007, A(0, 1, 0), ((0, .62, DK), (.62, 1, BL))), (-.007, A(0, -1, 0), ((0, .34, BR), (.34, .62, WH), (.62, 1, BL)))):
            o = A(0, y, 0)
            for t0, t1, c in bands:
                if t1 < 1: wing(c, quad(at(t0, 1) + o, at(t1, 1) + o, at(t1, -1) + o, at(t0, -1) + o), n)
                else: wing(c, [[at(t0, 1) + o, at(.86, 1) + o, at(t0, -1) + o], [at(t0, -1) + o, at(.86, 1) + o, tip]], n)
    # body: back dark, breast lighter; head with crest
    S = [(.565, .056, .016, .022), (.535, .082, -.008, .048), (.47, .108, -.030, .066), (.39, .098, -.045, .068), (.12, .098, -.105, .122), (-.10, .088, -.103, .118), (-.30, .062, -.070, .085), (-.46, .038, -.028, .050)]; n = 8
    G = [[A(w * math.cos(a), (t + b) / 2 + (t - b) / 2 * math.sin(a), z) for a in (np.arange(n) + .5) * 2 * math.pi / n] for z, t, b, w in S]; TT = {DK: [], TAN: [], WH: []}
    for i in range(len(G) - 1):
        for j in range(n):
            low = 4 <= j <= 6; c = TAN if low and i > 2 else DK; TT[c] += quad(G[i][j], G[i][(j + 1) % n], G[i + 1][(j + 1) % n], G[i + 1][j])
    for c, T in TT.items():
        if T: T = np.array(T); T = T if (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * (T.mean(1) * A(1, 1, 0))).sum() > 0 else T[:, ::-1]; K('body', c).tris(T, (1, 1, 1), 70)
    b = Fig(); b.tube([(0, .036, .545), (0, .038, .606), (0, .029, .634), (0, .004, .652), (0, -.030, .650)], [.027, .020, .0165, .012, .001], 6, (1, 1, 1), 60, (False, True), (0, 1, 0), .5); T, N, _ = b.merged(); row = np.arange(len(T)) // 12
    K('body', YE).tris(T[row == 0], (1, 1, 1), 40, N[row == 0]); K('body', BL).tris(T[row > 0], (1, 1, 1), 40, N[row > 0])      # yellow cere, dark hook
    for s in (1, -1):
        c = A(s * .057, .062, .500); e = [c + A(-s * .35 * .019 * math.cos(k * math.pi / 3), .017 * math.sin(k * math.pi / 3), .019 * math.cos(k * math.pi / 3)) for k in range(6)]; o = c + A(s * .010, 0, 0); face('body', YE, [[o, e[k], e[(k + 1) % 6]] for k in range(6)], A(s, 0, 0)); p = c + A(s * .012, 0, 0); face('body', BL, quad(p + A(0, .010, 0), p + A(-s * .0035, 0, .010), p + A(0, -.010, 0), p + A(s * .0035, 0, -.010)), A(s, 0, 0))
        # legs tucked under the tail, claws closed
        kn, an = A(s * .050, -.075, -.16), A(s * .055, -.088, -.32); K('body', YE).tube([kn, an], [.017, .013], 4, (1, 1, 1), 30, (False, True), (0, 1, 0))
        for q in (-1, 0, 1): face('body', BL, [[an + A(q * .014 - .007, .008, 0), an + A(q * .014 + .007, .008, 0), an + A(q * .024, -.018, -.075)]], A(0, -1, 0))
    for q, z, h in ((0, -.02, .154), (-.030, .0, .142), (.030, .0, .142)): b = A(q, .092, .44); face('body', BL, [[b + A(-.017, 0, .02), b + A(.017, 0, .02), A(q * 1.5, h, .325 + z)], [b + A(-.017, 0, .02), A(q * 1.5, h, .325 + z), A(q, .088, .375)], [b + A(.017, 0, .02), A(q * 1.5, h, .325 + z), A(q, .088, .375)]], A(0, 1, .2))
    # fan tail of seven feathers, one white bar
    root, m7 = A(0, .012, -.40), 7
    for i in range(m7):
        a0, a1 = (math.radians(27.5 * (2 * k / m7 - 1)) for k in (i, i + 1)); y = .004 * (3 - abs(i - 3)); p = lambda a, r, o: root + A(r * math.sin(a), y + o, -r * math.cos(a))
        L = .584 if i == 3 else .580
        for o, n_, bands in ((.006, A(0, 1, 0), ((.04, .26, BR), (.26, .36, WH), (.36, 1, DK))), (-.006, A(0, -1, 0), ((.04, .26, BR), (.26, .42, WH), (.42, 1, BL)))):
            for r0, r1, c in bands:
                if r1 < 1: face('body', c, quad(p(a0, r0 * L, o), p(a1, r0 * L, o), p(a1, r1 * L, o), p(a0, r1 * L, o)), n_)
                else: am = (a0 + a1) / 2; face('body', c, [[p(a0, r0 * L, o), p(a1, r0 * L, o), p(a1, .95 * L, o)], [p(a0, r0 * L, o), p(a1, .95 * L, o), p(a0, .95 * L, o)], [p(a0, .95 * L, o), p(a1, .95 * L, o), p(am, L, o)]], n_)
    K.save(path, 'hawk', .9, [DK, BR], ('wing', 'pose'))

# ---- tiger deity ----
def tiger_sdf(p):
    q = np.abs(p) * A(1, 0, 0) + p * A(0, 1, 1)
    trunk = join(.07, cap(p, (0, .165, -.15), (0, .29, .05), .150, .130), ell(p, (0, .25, .09), (.128, .15, .105)))
    hind = join(.02, ell(q, (.128, .135, -.12), (.072, .130, .130)), ell(q, (.150, .036, .015), (.050, .038, .085)))
    fore = join(.03, cap(q, (.088, .25, .11), (.098, .06, .185), .062, .046), *[ell(q, (.098 + o, .036, .225 + z), (.026, .037, .050)) for o, z in ((-.036, 0), (0, .010), (.036, 0))])
    head = join(.045, ell(p, (0, .480, .155), (.168, .150, .140)), ell(q, (.100, .420, .195), (.075, .070, .075)), ell(q, (.064, .548, .262), (.058, .026, .036)))
    muz = join(.022, ell(q, (.042, .438, .298), (.056, .044, .064)), ell(p, (0, .475, .285), (.040, .034, .070)), ell(p, (0, .345, .255), (.074, .034, .092)))
    head = np.maximum(join(.03, head, muz), -ell(p, (0, .387, .335), (.080, .027, .105)))
    ear = ell(q, (.128, .605, .110), (.054, .056, .030))
    return join(.02, join(.045, trunk, head), hind, fore, ear)
def surface(sdf, lo, hi, step, target):
    """distance shape -> mesh of about `target` triangles"""
    import bpy; from skimage.measure import marching_cubes
    ax = [np.arange(a, b, step) for a, b in zip(lo, hi)]; V = sdf(np.stack(np.meshgrid(*ax, indexing='ij'), -1)); v, fc, *_ = marching_cubes(V, 0, spacing=(step,) * 3); v = v + np.array(lo); half = v[:, 0] >= -1e-9
    bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('m'); me.from_pydata(v.tolist(), [], fc.tolist()); ob = bpy.data.objects.new('m', me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob
    d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = target / len(fc); d.use_symmetry = True; d.symmetry_axis = 'X'; e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    P = np.array([x.co[:] for x in e.vertices]); T = P[np.array([t.vertices[:] for t in e.loop_triangles])]; F = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); g = grad(sdf, T.mean(1))
    return T[:, ::-1] if (F * g).sum() < 0 else T
def grad(sdf, p, e=1e-3): return np.stack([sdf(p + d) - sdf(p - d) for d in np.eye(3) * e], -1) / (2 * e)
def split(T, N, f):
    """cut triangles where f = 0 -> (inside f < 0, outside), normals carried along"""
    I, O = [], []
    for t, n in zip(T, N):
        v = f(t); v = np.where(v == 0, 1e-9, v); s = v < 0
        if s.all() or (~s).all(): (I if s[0] else O).append((t, n)); continue
        k = next(i for i in range(3) if s[i] != s[(i + 1) % 3] and s[i] != s[(i + 2) % 3]); a, b, c = k, (k + 1) % 3, (k + 2) % 3; cut = lambda M, i, j: M[i] + (M[j] - M[i]) * v[i] / (v[i] - v[j])
        ab, ac, nab, nac = cut(t, a, b), cut(t, a, c), unit(cut(n, a, b)), unit(cut(n, a, c)); one, two = (I, O) if s[a] else (O, I); one.append((np.array([t[a], ab, ac]), np.array([n[a], nab, nac]))); two.append((np.array([ab, t[b], t[c]]), np.array([nab, n[b], n[c]]))); two.append((np.array([ab, t[c], ac]), np.array([nab, n[c], nac])))
    pack = lambda L: (np.array([x[0] for x in L]).reshape(-1, 3, 3), np.array([x[1] for x in L]).reshape(-1, 3, 3)); return pack(I), pack(O)

def tiger(path):
    K = Parts(); OR, WH, BK, RED, GOLD, PINK = 'e08a2a', 'f2efe8', '1a1612', 'b3221c', 'd9a531', 'd8786a'; put = lambda c, T, N=None, cr=50: K('m', c).tris(T, (1, 1, 1), cr, N)
    T = surface(tiger_sdf, (-.27, -.02, -.33), (.27, .70, .40), .008, 740); T = T[T[:, :, 1].max(1) > .004]
    N = grad(tiger_sdf, T.reshape(-1, 3), 4e-3); N /= np.linalg.norm(N, axis=1)[:, None]; N = N.reshape(-1, 3, 3)
    ax = lambda t: np.abs(t[:, 0])
    mouth = lambda t: ell(t, (0, .387, .335), (.089, .035, .113))
    white = lambda t: np.minimum.reduce([ell(np.c_[ax(t), t[:, 1:]], (.046, .425, .315), (.066, .050, .080)), ell(t, (0, .335, .27), (.095, .045, .11)), ell(np.c_[ax(t), t[:, 1:]], (.135, .405, .21), (.052, .050, .070)), ell(np.c_[ax(t), t[:, 1:]], (.066, .553, .29), (.050, .020, .050)), ell(t, (0, .20, .20), (.075, .13, .09)), ell(np.c_[ax(t), t[:, 1:]], (.098, .010, .25), (.075, .040, .055)), ell(np.c_[ax(t), t[:, 1:]], (.150, .005, .07), (.06, .035, .05))])
    (m, mn), (T, N) = split(T, N, mouth); put(RED, m, mn); (m, mn), (T, N) = split(T, N, white); put(WH, m, mn); put(OR, T, N); skin = np.concatenate([x for f in K.f.values() for x in f.P])
    def onto(P, lift, D):
        """move points onto the skin along direction D (from outside)"""
        P, D = np.broadcast_arrays(np.asarray(P, float), np.asarray(D, float)); D = D / np.linalg.norm(D, axis=1)[:, None]; h = cast(P + D * .5, -D, skin); h = np.where(np.isfinite(h), h, .5); return P + D * (.5 - h + lift)[:, None]
    def stroke(P, w, D, c=BK, n=5, both=True, lift=.0025):
        """painted brush line: centre points P, width at start / middle / end, seen from direction D"""
        C = curve(P, n); D = np.asarray(D, float); D = curve(D, n) if D.ndim == 2 else np.repeat(D[None], n, 0); t = np.gradient(C, axis=0); s = np.cross(D, t); s /= np.linalg.norm(s, axis=1)[:, None]; w = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(w)), w)[:, None] / 2; D = D / np.linalg.norm(D, axis=1)[:, None]; L, R = onto(C + s * w, lift, D), onto(C - s * w, lift, D); up = np.zeros(n)
        for i in range(n - 1):                                 # lift the ends where the skin bulges through the strip
            q = np.array([(L[i] * (1 - t) + L[i + 1] * t) * (1 - v) + (R[i] * (1 - t) + R[i + 1] * t) * v for t in (.2, .4, .6, .8) for v in (0, .5, 1)]); d = unit(D[i] + D[i + 1]); h = cast(q + d * .05, np.broadcast_to(-d, q.shape), skin, .1); e = max(0, np.where(np.isfinite(h), .05 - h, 0).max() + .001); up[i], up[i + 1] = max(up[i], min(e, .012)), max(up[i + 1], min(e, .012))
        L, R = L + D * up[:, None], R + D * up[:, None]; T = np.array([x for i in range(n - 1) for x in ([L[i], R[i], R[i + 1]], [L[i], R[i + 1], L[i + 1]])]); F = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); T = np.where(((F * np.repeat(D[:-1], 2, 0)).sum(1) < 0)[:, None, None], T[:, ::-1], T)
        put(c, T)
        if both: put(c, mirror(T))
    # 王 on the forehead, brows, cheek and body stripes
    up = A(0, .4, 1)
    for y, w in ((.606, .036), (.585, .028), (.563, .030)): stroke([(-w, y, .25), (0, y + .003, .25), (w, y, .25)], (.011, .011, .011), up, n=3, both=False)
    stroke([(0, .606, .25), (0, .563, .25)], (.011, .011), up, n=3, both=False)
    stroke([(.026, .538, .29), (.068, .572, .28), (.125, .575, .22)], (.012, .022, .003), A(.2, .7, 1), n=5)
    for a, b, c, w in (((.118, .478, .2), (.145, .485, .17), (.165, .505, .13), .016), ((.125, .445, .2), (.155, .445, .17), (.175, .455, .12), .016), ((.115, .405, .2), (.145, .398, .17), (.165, .40, .13), .013)): stroke([a, b, c], (w, w, .002), A(1, .1, .6), n=4)
    stroke([(.125, .30, .045), (.15, .25, .045), (.16, .185, .05)], (.022, .020, .002), A(1, .2, 0), n=4)
    for z, y0, w in ((-.03, .20, .034), (-.105, .17, .034), (-.18, .15, .030)): stroke([(0, .40, z), (.09, .36, z - .008), (.15, y0 + .03, z + .012), (.16, y0 - .045, z + .03)], (w, w * .8, w * .6, .002), [(0, 1, 0), (.6, .8, 0), (1, .25, 0), (1, 0, 0)], n=6)
    for y in (.16, .115): stroke([(.125, y, .10), (.15, y + .004, .16), (.115, y, .215)], (.002, .015, .002), [(1, 0, -.4), (1, 0, .3), (.45, 0, 1)], n=4)
    # eyes: round, white rim, black pupil with a glint; nose
    def disc(c, r, D, col, n=8, bulge=.0, sq=1, rim=.0):
        D = unit(D); s = unit(np.cross((0, 1, 0), D)); u = np.cross(D, s); a = np.arange(n) * 2 * math.pi / n; E = np.asarray(c) + r * (np.cos(a)[:, None] * s + sq * np.sin(a)[:, None] * u) - D * rim; m = np.asarray(c) + D * bulge; T = [[m, E[i], E[(i + 1) % n]] for i in range(n)]; put(col, T, None, 80)
    for s in (1, -1):
        D = unit(A(s * .42, .02, 1)); c = onto([A(s * .068, .508, .25)], .0, [D])[0]; disc(c, .037, D, BK, 10, .010, .95, .004); disc(c + D * .006, .029, D, GOLD, 10, .012, .95, .004); disc(c + D * .0165, .0145, D, BK, 8, .005, 1, .001); disc(c + D * .0225 + A(-.005, .007, 0), .005, D, WH, 4, .001)
        D = unit(A(s * .12, .12, 1)); disc(onto([A(s * .131, .608, .2)], .004, [D])[0], .031, D, PINK, 7, .003, 1.1, .001)
    n = A(0, .478, .358); put(BK, [[n + A(-.026, .010, -.006), n + A(0, -.018, .006), n + A(0, .006, .013)], [n + A(0, -.018, .006), n + A(.026, .010, -.006), n + A(0, .006, .013)], [n + A(-.026, .010, -.006), n + A(0, .006, .013), n + A(0, .018, -.012)], [n + A(0, .006, .013), n + A(.026, .010, -.006), n + A(0, .018, -.012)], [n + A(0, -.018, .006), n + A(-.026, .010, -.006), n + A(0, -.012, -.02)], [n + A(.026, .010, -.006), n + A(0, -.018, .006), n + A(0, -.012, -.02)]], None, 30)
    # teeth, tongue, coin
    def fang(b, t, r): b, t = np.asarray(b, float), np.asarray(t, float); d = unit(t - b); s = unit(np.cross(d, (0, 0, 1))); v = np.cross(d, s); E = [b + r * (math.cos(a) * s + math.sin(a) * v) for a in np.arange(5) * 2 * math.pi / 5]; put(WH, [[t, E[i], E[(i + 1) % 5]][::1] for i in range(5)], None, 80)
    for s in (1, -1): fang((s * .052, .412, .322), (s * .050, .366, .332), .011); fang((s * .044, .360, .318), (s * .044, .398, .322), .009); [fang((s * x, .410, .345), (s * x, .394, .350), .008) for x in (.012, .030)]
    E = A(0, .366, .356); out8 = np.stack([.037 * np.sin(np.arange(8) * math.pi / 4 + math.pi / 8), .037 * np.cos(np.arange(8) * math.pi / 4 + math.pi / 8), np.zeros(8)], 1); hole = np.array([(.012, .012, 0), (.012, -.012, 0), (-.012, -.012, 0), (-.012, .012, 0)]); F = []
    for k in range(4): a, b, c, d = out8[(2 * k) % 8], out8[(2 * k + 1) % 8], out8[(2 * k + 2) % 8], hole[k]; F += [[d, b, a], [d, c, b], [d, hole[(k + 1) % 4], c]]
    F = np.array(F); W = np.array([t for k in range(8) for a, b in [(out8[k], out8[(k + 1) % 8])] for t in ([a, b, b - A(0, 0, .008)], [a, b - A(0, 0, .008), a - A(0, 0, .008)])]); C = np.concatenate([F, W]) @ rot((1, 0, 0), 12).T + E; put(GOLD, C, None, 30)      # the coin it holds in its teeth
    # red neck cloth with a gold hem and a bell
    a = np.linspace(0, 2 * math.pi, 15)[:-1]; ring = lambda y, k, z=0: np.stack([k * .150 * np.sin(a), y + .035 * -np.cos(a) + z * 0, .075 + k * .132 * np.cos(a)], 1); f = K('m', RED); f.grid([ring(.315, 1.02), ring(.335, 1.10), ring(.355, 1.0)], (1, 1, 1), 70, True)
    bib = [[A(x * w, y, 0) for x in (-1, -.5, 0, .5, 1)] for y, w in ((.300, .100), (.245, .092), (.190, .070), (.158, .046))]; B = np.array([onto(r, .010, A(0, .05, 1)) for r in bib]); B[..., 2] += np.array([0, .006, 0, .006, 0]); B[0, :, 2] = np.maximum(B[0, :, 2], .185)
    def sheet(col, B):
        T = np.array([x for i in range(len(B) - 1) for j in range(len(B[0]) - 1) for x in ([B[i + 1][j], B[i + 1][j + 1], B[i][j + 1]], [B[i + 1][j], B[i][j + 1], B[i][j]])]); put(col, T, None, 60); put(col, T[:, ::-1] - A(0, 0, .002), None, 60)
    sheet(RED, B); low = B[-1] + A(0, -.018, .002); low[:, 0] *= .72; sheet(GOLD, np.array([B[-1] + A(0, .003, .003), low]))
    f = K('m', GOLD); f.lathe((0, .272, .243), [(.003, -.026), (.020, -.018), (.027, 0), (.020, .018), (.003, .026)], 8, (1, 1, 1), 100)
    # tail: thick S curve, rings, black tip
    P = curve([(0, .10, -.23), (0, .085, -.31), (0, .17, -.375), (0, .29, -.355), (0, .37, -.315), (0, .425, -.345)], 12); r = [.036, .036, .036, .035, .035, .034, .034, .034, .034, .034, .028, .010]
    f = Fig(); f.tube(P, r, 7, (1, 1, 1), 80, (False, True), (1, 0, 0)); T, N, _ = f.merged(); dark = np.isin(np.arange(len(T)) // 14, (4, 7, 10, 11)); put(BK, T[dark], N[dark]); put(OR, T[~dark], N[~dark])
    # the figure stands turned a little to its right, as the old one did
    R = rot((0, 1, 0), -20.2); al = [f for f in K.f.values()]; Q = np.concatenate([p.reshape(-1, 3) for f in al for p in f.P]) @ R.T; lo, hi = Q.min(0), Q.max(0); LO, HI = A(-.2403, 0, -.3723), A(.2403, .658, .3723); s = (HI - LO) / (hi - lo); print('fit', s.round(3)); s = np.clip(s, .95, 1.05); off = (LO + HI) / 2 - (lo + hi) / 2 * s; off[1] = -lo[1] * s[1]
    for f in al: f.P = [p @ R.T * s + off for p in f.P]; f.N = [n @ R.T for n in f.N]
    K.save(path, 'tiger_deity', .85, [OR, WH, BK], label=lambda i, h: f'm{i}_c_{h}')

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'styles', 'taiwan', 'lowpoly', 'animals')
    for n, f in (('dolphin', dolphin), ('hawk', hawk), ('tiger_deity', tiger)):
        if len(sys.argv) < 3 or n in sys.argv[2:]: f(os.path.join(out, n + '.glb'))
