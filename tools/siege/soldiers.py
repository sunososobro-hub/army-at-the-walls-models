"""Mid and far soldiers (issue #15): rework of styles/three-kingdoms/realistic/crowd/soldier_* and far_*.
  python3 tools/siege/soldiers.py <out folder>        (numpy only; reads the earlier files from git commit SRC)
Keeps the MakeHuman body, pose and weapons of the earlier files, and replaces what gives the silhouette: ribbed helmet with rim and neck guard,
lapped rows of lamellar, shoulder guards, split tassets, pleated skirt; every vertex is recoloured and darkened where little sky reaches it.
Shield and sword follow the near ones of tools/siege/arms (issue #33).
_ATAG = (part, arm part, joint) moves the men in the game: kept on old vertices, copied from the upper arm for the shoulder guards.
Look follows army_armor.glb / hero_xbow.glb of the same shelf. Details of the armour are conjecture (推測)."""
import json, os, struct, subprocess, sys
import numpy as np
SRC, DIR = 'f1e517cf7e4a305e2c5e69d0f05f7718f4823e68', 'styles/three-kingdoms-realistic/lod/'
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
disp = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
# colours as shown on screen
ROBE = {0: '#445674', 1: '#7a342b', 2: '#a8987a'}; CIV, CIV_D = hexc('#a8987a'), hexc('#6e604a')   # the game dyes civilians only where a vertex has exactly one of these two
IRON, LEATHER, SCARF = hexc('#484745'), hexc('#5f3f29'), hexc('#74382e')
WRAP, PANTS, SHOE, CAP, DARK = hexc('#887a60'), hexc('#66594a'), hexc('#3d3229'), hexc('#6a5a48'), hexc('#43372b')
# vertices per part in the earlier files, in order
BODY = ['armL', 'armR', 'face', 'handL', 'handR', 'helmet', 'legL', 'legR', 'skirt', 'torso'] + ['mark'] * 6; MK = [4, 4, 4, 4, 6, 4]; SH = [25, 25, 25, 21]
PARTS = {('a', 0): [37, 37, 69, 11, 11, 110, 51, 51, 46, 73] + MK + [110, 66, 22, 20, 35, 12], ('a', 1): [36, 37, 71, 11, 10, 110, 51, 51, 46, 75] + MK + [110, 66, 22, 36, 12],
         ('a', 2): [37, 37, 70, 10, 11, 110, 51, 51, 46, 73] + MK + [110, 66, 22, 10, 15] + SH, ('a', 3): [37, 37, 69, 10, 10, 110, 51, 51, 46, 73] + MK + [110, 66, 22, 22],
         ('a', 4): [37, 35, 70, 10, 11, 110, 51, 51, 46, 73] + MK + [110, 66, 22, 10, 12] + SH, ('c', 2): [37, 37, 61, 10, 11, 72, 51, 51, 46, 85] + MK + [10, 15] + SH,
         ('c', 3): [37, 37, 64, 10, 10, 72, 51, 51, 46, 80] + MK + [22], ('c', 5): [37, 37, 61, 10, 11, 72, 51, 51, 46, 86] + MK}
SHO, ELB = {-1: [-.174, 1.336, .006], 1: [.174, 1.336, .006]}, {0: ([-.134, 1.183, .196], [.309, 1.129, .009]), 1: ([-.366, 1.189, .056], [.339, 1.154, -.013]), 2: ([-.365, 1.198, -.065], [.368, 1.223, -.095]),
       3: ([-.224, 1.128, .130], [.241, 1.131, .126]), 4: ([-.365, 1.198, -.065], [.368, 1.213, -.084])}   # shoulder; elbows (left, right) per weapon
GRIP = {0: ([.002, 1.148, .404], [.164, 1.04, .194]), 1: ([-.303, 1.089, .277], [.263, .986, .158]), 2: ([-.324, 1.049, .133], [.312, 1.111, .122]), 3: ([-.106, 1.011, .317], [.138, 1.006, .318]),
        4: ([-.324, 1.049, .133], [.318, 1.069, .115]), 5: ([-.267, .848, .017], [.267, .848, .017])}
rng = np.random.default_rng(15)

def read(name):
    b = subprocess.check_output(['git', '-C', ROOT, 'show', f'{SRC}:{DIR}{name}.glb']); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); D = b[28 + n:]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t, k = {5126: '<f4', 5123: '<u2'}[a['componentType']], {'VEC3': 3, 'SCALAR': 1}[a['type']]
        return np.frombuffer(D, t, a['count'] * k, v['byteOffset']).reshape(-1, k).astype(float if t == '<f4' else int)
    p = j['meshes'][0]['primitives'][0]; A = p['attributes']
    return j, dict(V=acc(A['POSITION']), N=acc(A['NORMAL']), C=disp(acc(A['COLOR_0'])), T=acc(A['_ATAG']) if '_ATAG' in A else None, F=acc(p['indices']).reshape(-1, 3))
def save(path, j, M):
    V, F = M['V'].astype('<f4'), M['F'].astype('<u2'); L = [V, M['N'].astype('<f4'), lin(np.clip(M['C'], 0, 1)).astype('<f4')] + ([M['T'].astype('<f4')] if M['T'] is not None else []); K = ['POSITION', 'NORMAL', 'COLOR_0', '_ATAG'][:len(L)]
    views, off, raw = [], 0, b''
    for i, a in enumerate(L + [F]):
        b = a.tobytes(); views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), 'target': 34963 if a is F else 34962}); b += b'\0' * (-len(b) % 4); raw += b; off += len(b)
    ac = [{'bufferView': i, 'componentType': 5126, 'count': len(V), 'type': 'VEC3'} for i in range(len(L))] + [{'bufferView': len(L), 'componentType': 5123, 'count': F.size, 'type': 'SCALAR'}]; ac[0].update(min=V.min(0).tolist(), max=V.max(0).tolist())
    j = dict(j, bufferViews=views, accessors=ac, buffers=[{'byteLength': len(raw)}]); j['asset'] = dict(j['asset'], generator='meshmoor tools/siege/soldiers.py'); p = j['meshes'][0]['primitives'][0]; p['attributes'] = {k: i for i, k in enumerate(K)}; p['indices'] = len(L)
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(raw)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(raw), b'BIN\0') + raw)

def sheet(P, C, tag=(0, 0, 0), closed=False, inside=None, flip=False, tilt=0.):
    """rows of points -> one smooth sheet facing away from `inside` (a point per row or one point); C: a colour per row, or per row and column"""
    P = np.asarray(P, float); r, n = P.shape[:2]; i = np.arange(r * n).reshape(r, n); a, b, c, d = i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]
    F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)]); V = P.reshape(-1, 3); g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ok = np.linalg.norm(g, axis=1) > 1e-9; F, g = F[ok], g[ok]
    ref = np.broadcast_to(np.asarray(inside, float) if np.ndim(inside) == 1 else np.asarray(inside, float)[:, None], P.shape).reshape(-1, 3)
    if (g * (V[F].mean(1) - ref[F].mean(1))).sum() < 0: F, g = F[:, ::-1], -g
    if flip: F, g = F[:, ::-1], -g
    N = np.zeros_like(V); [np.add.at(N, F[:, k], g) for k in range(3)]; N = N.reshape(r, n, 3)
    if closed: N[:, 0] = N[:, -1] = N[:, 0] + N[:, -1]
    for k in range(r):
        if np.ptp(P[k], 0).max() < 1e-6: N[k] = N[k].sum(0)
    N = unit(unit(N.reshape(-1, 3)) + [0, tilt, 0]); C = np.asarray(C, float); C = np.broadcast_to(C if C.ndim == 3 else C[:, None], P.shape).reshape(-1, 3)
    return dict(V=V, N=N, C=C.copy(), T=np.broadcast_to(np.array(tag, float), V.shape).copy(), F=F)
def tube(rows, n, x=0., z=0., th0=0., **k):
    """rows: (y, radius across, radius deep, colour[, dx, dz])"""
    t = np.linspace(0, 2 * np.pi, n + 1) + th0; P = [[[x + (q[4] if len(q) > 4 else 0) + q[1] * np.sin(a), q[0], z + (q[5] if len(q) > 5 else 0) + q[2] * np.cos(a)] for a in t] for q in rows]
    return sheet(P, [q[3] for q in rows], closed=True, inside=[[x + (q[4] if len(q) > 4 else 0), q[0], z + (q[5] if len(q) > 5 else 0)] for q in rows], **k)
def join(L):
    o, F = 0, []
    for x in L: F.append(x['F'] + o); o += len(x['V'])
    return {**{k: np.concatenate([x[k] for x in L]) if L[0][k] is not None else None for k in 'VNCT'}, 'F': np.concatenate(F)}
jit = lambda shape, k=.10: 1 + rng.uniform(-k, k, shape)[..., None]

def shell(rings):
    """earlier rings of the armour (y, 11 points from back round to back) -> radius at any angle and height; angle 0 = front (+z)"""
    Y = rings[:, 0, 1]; th = np.linspace(-np.pi, np.pi, rings.shape[1]); R = np.hypot(rings[..., 0], rings[..., 2] + .005); o = np.argsort(Y)
    def f(y, t, off=0.):
        t = np.asarray(t); r = np.array([np.interp((t + np.pi) % (2 * np.pi) - np.pi, th, q) for q in R[o]]); r = np.array([np.interp(y, Y[o], r[:, i]) for i in range(len(t))]) + off
        return np.stack([r * np.sin(t), np.full(len(t), y), -.005 + r * np.cos(t)], 1)
    return f
def lapped(at, ys, t, off, tag=(0, 0, 0), closed=True, col=IRON):
    """rows of small plates: each row hangs over the one below, dark where it is tucked in, bright at its lower edge"""
    L = []
    for y0, y1 in ys:
        s = jit((2, len(t)), .13); s[:, -1] = s[:, 0] if closed else s[:, -1]
        L.append(sheet([at(y0, t, off), at(y1, t, off + .017)], col * np.array([.62, 1.22])[:, None, None] * s, tag, closed, [[0, y0, 0], [0, y1, 0]], tilt=.12))
    return L

def helmet(h):
    """fitted to the old helmet's bounds: ribbed bowl, leather rim, knob, two rows of neck guard with a dark inside"""
    cx, cz = 0., (h[:, 2].min() + h[:, 2].max()) / 2; top = h[:, 1].max(); rx, rz = .118, .128; y = top - .118; n = 10; L = []; t = np.linspace(0, 2 * np.pi, n + 1) + np.pi / n
    def ring(yy, k, fore=0.): return np.stack([cx + rx * k * np.sin(t), np.full(n + 1, yy) + fore * np.cos(t), cz + rz * k * np.cos(t)], 1)
    rib = np.array([1.18 if i % 2 else .82 for i in range(n)] + [.82])[None, :, None]; I = [[cx, y - .02, cz]] * 5
    L.append(sheet([ring(y - .012, 1.05, .004), ring(y + .016, 1.045, .004)], [LEATHER * .8, LEATHER * 1.05], closed=True, inside=I[:2]))
    L.append(sheet([ring(y + .012, 1.0), ring(y + .062, .90), ring(y + .101, .58), ring(top, .09)], np.array([.85, 1., 1.12, 1.2])[:, None, None] * IRON * rib, closed=True, inside=I[:4]))
    L.append(tube([(top - .004, .017, .017, IRON * 1.1), (top + .034, .0, .0, IRON * 1.3)], 4, cx, cz))
    a = np.linspace(np.radians(52), np.radians(308), 9)
    def av(yy, k): return np.stack([cx + rx * k * np.sin(a), np.full(9, yy), cz - .004 + rz * k * np.cos(a)], 1)
    for y0, y1, k0, k1 in ((y - .002, y - .070, 1.0, 1.10), (y - .060, y - .142, 1.06, 1.24)): L.append(sheet([av(y0, k0), av(y1, k1)], IRON * np.array([.62, 1.15])[:, None, None] * jit((2, 9), .14), inside=[[cx, y0, cz], [cx, y1, cz]], tilt=.10))
    L.append(sheet([av(y - .004, .97), av(y - .140, 1.20)], [IRON * .62, IRON * .8], inside=[[cx, y, cz], [cx, y - .14, cz]], flip=True)); return L
def shoulder(side, w, tag):
    """three lapped rows over the upper arm; they swing with it"""
    S, E = np.array(SHO[side]), np.array(ELB[w][0 if side < 0 else 1]); a = unit(E - S); o = np.array([side * 1., .55, 0]); o = unit(o - a * (o @ a)); f = np.cross(a, o); th = np.radians(np.linspace(-112, 112, 7)); L = []
    ring = lambda s, r: S + a * s + r * (np.cos(th)[:, None] * o + np.sin(th)[:, None] * f)
    neck = S + np.array([-side * .055, .060, 0]) + np.outer(np.sin(th), f) * .075 + np.outer(np.cos(th), [side * .02, .012, 0])
    L.append(sheet([neck, ring(-.010, .080)], IRON * np.array([.75, 1.15])[:, None, None] * jit((2, 7), .12), tag, inside=[S - a * .06, S], tilt=.1))
    for s0, s1, r0, r1 in ((-.018, .052, .072, .090), (.040, .108, .076, .092), (.096, .160, .078, .093)): L.append(sheet([ring(s0, r0), ring(s1, r1)], IRON * np.array([.62, 1.2])[:, None, None] * jit((2, 7), .13), tag, inside=[S + a * s0, S + a * s1], tilt=.12))
    return L
def skirt(old, top, robe, civ, waist=None):
    """pleats: every second hem point falls back into shadow"""
    n = 14; t = np.linspace(0, 2 * np.pi, n + 1); hem = old[old[:, 1] < old[:, 1].min() + .06]; y0 = old[:, 1].min() + .005; rx, rz, hz = np.abs(hem[:, 0]).max(), np.ptp(hem[:, 2]) / 2, (hem[:, 2].min() + hem[:, 2].max()) / 2; rx *= 1.05 if waist else 1.; rz *= 1.02 if waist else .98; k = np.array([1. if i % 2 == 0 else .91 for i in range(n)] + [1.])
    up = old[np.abs(old[:, 1] - top) < .05]; ux, uz = waist or (np.abs(up[:, 0]).max(), np.abs(up[:, 2] + .005).max()); P = []
    for f in (0, .55, 1): q = 1 + (k - 1) * (1 - f) ** .7; P.append(np.stack([(rx + (ux - rx) * f) * np.sin(t) * q, np.full(n + 1, y0 + (top - y0) * f) + (1 - k) * .10 * (1 - f), hz + (-.005 - hz) * f + (rz + (uz - rz) * f) * np.cos(t) * q], 1))
    even = (np.arange(n + 1) % 2 == 0)[None, :, None]
    C = np.where(even, CIV, CIV_D) * np.ones((3, n + 1, 1)) if civ else robe * np.where(even, 1.12, .62) * np.array([.86, 1., 1.])[:, None, None]
    if civ: C[1:] = CIV
    return sheet(P, C, (0, 0, 10), True, [[0, q[0][1], -.005] for q in P])
def strip(P, w, col, up=(0, 1, 0), n=None):
    """flat band along points P lying on the chest"""
    P = np.asarray(P, float); d = unit(np.gradient(P, axis=0)); s = unit(np.cross(d, n if n is not None else [0, 0, 1.])) * w / 2; return sheet([P + s, P - s], [col, col], inside=P.mean(0) - np.array(n if n is not None else [0, 0, 1.]))

DIRS = (lambda i: np.stack([np.cos(i * 2.39996) * np.sqrt(1 - ((i + .5) / 64 * 1.7 - .7) ** 2), (i + .5) / 64 * 1.7 - .7, np.sin(i * 2.39996) * np.sqrt(1 - ((i + .5) / 64 * 1.7 - .7) ** 2)], 1))(np.arange(64))
def occlusion(V, N, tri, reach=.45):
    """share of the sky a vertex sees past the body, 0..1"""
    A, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]; num, den = np.zeros(len(V)), np.zeros(len(V)); O = V + N * .008
    for d in DIRS:
        w = np.clip(N @ d, 0, 1) * (.35 + .65 * max(d[1], 0)); h = np.cross(d, e2); det = (e1 * h).sum(1); ok = np.abs(det) > 1e-10; A_, a1, a2, h_, inv = A[ok], e1[ok], e2[ok], h[ok], 1 / det[ok]
        s = O[:, None] - A_[None]; u = (s * h_).sum(-1) * inv; q = np.cross(s, a1[None]); v = (q * d).sum(-1) * inv; t = (q * a2).sum(-1) * inv; hit = ((u > 0) & (v > 0) & (u + v < 1) & (t > 1e-4) & (t < reach)).any(1); num += w * ~hit; den += w
    return num / np.maximum(den, 1e-6)

def soldier(team, w):
    kind = 'c' if team == 2 or w == 5 else 'a'; civ = team == 2; name = f'soldier_t{team}_w{w}'; j, M = read(name); robe = hexc(ROBE[team]); sizes = PARTS[kind, w]; assert sum(sizes) == len(M['V']), name; P, o = {}, 0; P['rest'] = []
    for i, n in enumerate(sizes):
        f = M['F'][(M['F'][:, 0] >= o) & (M['F'][:, 0] < o + n)] - o; q = {k: M[k][o:o + n].copy() for k in 'VNCT'}; q['F'] = f; o += n
        if i < 10: P[BODY[i]] = q
        else: P['rest'].append(q)
    marks, rest = P['rest'][:6], P['rest'][6:]; L, out = [], []
    # --- body: sharp, clean colours instead of the smeared ones
    for s, sd in (('armL', 0), ('armR', 1)):
        q = P[s]; g = np.array(GRIP[w][sd]); e = np.array((ELB[w] if w < 5 else ([-.225, 1.095, .002], [.225, 1.095, .002]))[sd]); ax = unit(g - e); d = (g - q['V']) @ ax; cuff = (np.abs(q['T'][:, 2]) == 5) & (d < .035)
        q['C'][:] = robe; q['C'][cuff] = DARK if kind == 'c' else SCARF; L.append(q)
    q = P['torso']; r = np.hypot(q['V'][:, 0], q['V'][:, 2]); neck = (q['V'][:, 1] > 1.44) & (r < .10); q['C'][:] = robe; q['C'][neck] = DARK if kind == 'c' else SCARF; L.append(q)
    if kind == 'a':   # the shirt stays under the cuirass; the scarf is its own ring
        fit = shell(P['rest'][6]['V'].reshape(-1, 11, 3))
        for i, v in enumerate(q['V']):
            if v[1] < 1.375 and abs(v[0]) < .20:
                m = fit(v[1], [np.arctan2(v[0], v[2] + .005)], -.045)[0]
                if np.hypot(v[0], v[2] + .005) > np.hypot(m[0], m[2] + .005): q['V'][i] = m
        top = q['V'][neck]; cz = (top[:, 2].min() + top[:, 2].max()) / 2 if neck.any() else .0; L.append(tube([(1.425, .092, .098, SCARF * .8), (1.492, .070, .078, SCARF * 1.15)], 8, 0, cz))
    for s in ('legL', 'legR'):
        q = P[s]; y = q['V'][:, 1]; q['C'][:] = PANTS; q['C'][y < .475] = PANTS * .72; q['V'][y > .58, 0] *= .93; k = y < .425; q['C'][k] = WRAP * (1 + .10 * np.sin(y[k] * 90))[:, None]; q['C'][y < .105] = SHOE; q['C'] *= (1 - .22 * np.clip(1 - y / .30, 0, 1))[:, None]; L.append(q)
    for s in ('face', 'handL', 'handR'): L.append(P[s])
    if kind == 'c':
        L.append(P['helmet']); L.append(skirt(P['skirt']['V'], .985, robe, civ)); t = np.linspace(0, 2 * np.pi, 13); b = P['torso']['V']; b = b[np.abs(b[:, 1] - 1.0) < .06]; bx, bz = np.abs(b[:, 0]).max() + .010, np.abs(b[:, 2]).max() + .002
        L.append(tube([(.965, bx + .008, bz + .008, DARK * 1.0), (1.04, bx + .002, bz + .002, DARK * 1.45)], 12))
        lap = []   # crossed collar, left over right
        for x, y in ((.055, 1.41), (.015, 1.29), (-.055, 1.17), (-.10, 1.05)):
            z = P['torso']['V']; k = np.argsort((z[:, 0] - x) ** 2 + (z[:, 1] - y) ** 2 + (z[:, 2] < 0) * 9)[:6]; lap.append([x, y, z[k, 2].max() + .010])
        out.append(strip(lap, .036, DARK * 1.2))
    else:
        cu, ta = [x['V'].reshape(-1, 11, 3) for x in rest[:2]]; rest = rest[3:]; body, hip = shell(cu), shell(ta); t = np.linspace(-np.pi, np.pi, 13)
        L += helmet(P['helmet']['V']) + [skirt(P['skirt']['V'], .955, robe, civ, (np.abs(hip(.955, t, -.05)[:, 0]).max() * .93, np.abs(hip(.955, t, -.05)[:, 2]).max() * .93))]
        L += lapped(lambda y, t, off: body(y, t, off - .034), [(1.352 - .073 * k, 1.352 - .073 * (k + 1) - .012) for k in range(5)], t, .010)
        gap = np.radians(np.linspace(9, 351, 13)); L += lapped(hip, [(.985, .900), (.914, .812), (.826, .713)], gap, -.012, (0, 0, 10), False)
        L.append(sheet([body(1.018, t, .016), body(.962, t, .036)], [LEATHER * 1.15, LEATHER * .8], closed=True, inside=[[0, 1.02, 0], [0, .966, 0]]))
        for sd in (-1, 1):
            tag = P['armL' if sd < 0 else 'armR']['T']; L += shoulder(sd, w, tag[np.abs(tag[:, 2]) == 4][0])
    # --- light: darken what the body hides from the sky (the shield and weapons move, so they cast nothing)
    B = join(L); ao = occlusion(B['V'], B['N'], B['V'][B['F']]); ao = .42 + .58 * np.clip(ao / .80, 0, 1); cloth = (np.abs(B['C'] - CIV).max(1) < 1e-6) | (np.abs(B['C'] - CIV_D).max(1) < 1e-6) if civ else np.zeros(len(ao), bool)
    B['C'] *= np.where(cloth, 1, ao)[:, None]
    if civ: B['C'][cloth & (ao < .62) & (np.abs(B['C'] - CIV).max(1) < 1e-6)] = CIV_D
    # --- weapons
    if len(rest) > 3: arms = rest[:-4]; rest = (ring_sword(*arms) if w == 4 else arms) + shield(rest[-4:], team)
    if w == 1: out += quiver()
    R = join([B] + marks + out + rest); use, F = np.unique(R['F'], return_inverse=True); R = {**{k: R[k][use] for k in 'VNCT'}, 'F': F.reshape(-1, 3)}
    return name, j, R, len(M['F'])
# the near shield and sword (tools/siege/arms/shape.py `surf`, art.py `SIDE` and `SIDES`) in few triangles: same outline, bow, colours and painting, so nothing jumps when the near model takes over
EDGE = np.array([(.188, -.300), (.213, -.268), (.222, .232), (.147, .277), (.136, .325), (.089, .397)])      # right half, bottom to top; (0, -.302) and (0, .422) close it
LACQ = {0: dict(field='#1d3a5c', band='#241310', line='#d9b878', ring='#a8321f'), 1: dict(field='#8c2415', band='#241a12', line='#e0bd7c', ring='#17100d')}
WOOD, HIDE, STEEL, GILT = hexc('#6d5034'), hexc('#5d3b24'), hexc('#a4a9ad'), hexc('#b48a45')
GRIP0 = np.array([-.285, 1.05, .200])          # the near shield's own origin (its grip) in this body
bow = lambda x, y: .052 + .020 * (1 - abs(x) / .222) - .058 * (abs(x) / .222) ** 1.8 - .010 * ((y - .06) / .36) ** 2
def bow_n(x, y): return unit([(.020 / .222 + .058 * 1.8 / .222 * (abs(x) / .222) ** .8) * np.sign(x), .020 * (y - .06) / .36 ** 2, 1])
def loop(d):
    """the outline moved out by d, corner by corner: (x, y) from bottom middle up the right side to top middle"""
    P = np.vstack([[0, -.302], EDGE, [0, .422]]); Q = np.vstack([[-EDGE[0, 0], EDGE[0, 1]], P, [-EDGE[-1, 0], EDGE[-1, 1]]]); e = unit(np.diff(Q, axis=0)); n = np.stack([e[:, 1], -e[:, 0]], 1); m = n[:-1] + n[1:]; m /= (m * n[1:]).sum(1)[:, None]; O = P + m * d; O[[0, -1], 0] = 0; return O
def patch(V, N, C, F, tag):
    """loose triangles, turned to agree with their normals"""
    V, N, F = np.asarray(V, float), np.asarray(N, float), np.asarray(F, int); g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); f = (g * N[F].sum(1)).sum(1) < 0; F[f] = F[f][:, ::-1]
    return dict(V=V + GRIP0, N=unit(N), C=np.broadcast_to(np.asarray(C, float), V.shape).copy(), T=np.broadcast_to(np.array(tag, float), V.shape).copy(), F=F)
def ringband(d0, d1, z0, z1, c, tag, side=0.):
    """closed strip between two copies of the outline"""
    V, N = [], []
    for d, z in ((d0, z0), (d1, z1)):
        h = loop(d); h = np.vstack([h, h[-2:0:-1] * [-1, 1]])
        for x, y in h: o = np.array([x, (y - .06) * .6, 0]); V.append([x, y, bow(x, y) + z]); N.append(bow_n(x, y) + side * unit(o))
    n = len(h); return patch(V, N, c, [t for i in range(n) for k in [(i + 1) % n] for t in ((i, k, n + k), (i, n + k, n + i))], tag)
def panel(d, z, c, tag, back=False):
    """the board inside the outline moved by d: rows of left, middle, right"""
    h = loop(d); R = h[1:-1]; V = [(0, *h[0][1:])] + [(x * s, y) for x, y in R for s in (-1, 0, 1)] + [(0, h[-1][1])]; n = len(R); F = [(0, 1, 2), (0, 2, 3), (3 * n + 1, 3 * n - 2, 3 * n - 1), (3 * n + 1, 3 * n - 1, 3 * n)]
    for i in range(n - 1):
        a = 1 + 3 * i; F += [(a, a + 1, a + 4), (a, a + 4, a + 3), (a + 2, a + 1, a + 4), (a + 2, a + 4, a + 5)]
    s = -1 if back else 1; y = np.array([v[1] for v in V]); x = np.abs([v[0] for v in V]); C = c * (np.where(x > 0, .80, 1.08) if back else 1.05 - .10 * np.clip((.1 - y) / .4, 0, 1))[:, None]
    return patch([(a, b, bow(a, b) + z) for a, b in V], [bow_n(a, b) * s for a, b in V], C, F, tag)
def on_field(x, y, d=-.044):
    h = loop(d)[1:-1]; w = np.interp(y, h[:, 1], h[:, 0]); return bow(0, y) + (bow(w, y) - bow(0, y)) * min(abs(x) / w, 1)
# brush strokes of the cloud scrolls, right half (points and widths; mirrored): the big ones only
STROKES = [([(.008, .160), (.028, .206), (.070, .238), (.120, .228), (.143, .188), (.120, .158), (.099, .178)], .0125), ([(.003, .268), (.040, .318), (.086, .300)], .0125),
           ([(.008, -.042), (.032, -.104), (.080, -.156), (.134, -.150), (.153, -.100), (.126, -.068), (.104, -.090)], .0130)]
def scrolls(c, tag):
    V, F = [], []
    for P, w in STROKES:
        P = np.array(P); t = unit(np.gradient(P, axis=0)); s = np.stack([-t[:, 1], t[:, 0]], 1) * w / 2 * np.array([1.] + [1.15] * (len(P) - 2) + [0])[:, None]
        for m in (1, -1):
            o = len(V); n = len(P); V += [(m * q[0], q[1], on_field(q[0], q[1]) + .0065) for q in np.vstack([P + s, P[:-1] - s[:-1]])]
            for i in range(n - 1): F.append((o + i, o + i + 1, o + n + i)); F += [(o + i + 1, o + n + i + 1, o + n + i)] if i < n - 2 else []
    return patch(V, [bow_n(x, y) for x, y, _ in V], c, F, tag)
def disc(r, z, c, tag, n=8):
    """flat ring under the boss, folded along the middle like the board"""
    a = np.arange(n) * 2 * np.pi / n; V = [(r * np.sin(t), .06 + r * np.cos(t)) for t in a]; h = n // 2; F = [(0, i, i + 1) for i in range(1, h)] + [(h, i, (i + 1) % n) for i in range(h + 1, n)]
    return patch([(x, y, on_field(x, y) + z) for x, y in V], [bow_n(x * .5, y) for x, y in V], c, F, tag)
def boss(tag, n=6):
    V, N, C = [], [], []
    for r, z, k, t in ((.053, .060, .72, .9), (.030, .115, 1.25, .5)):
        for a in np.arange(n) * 2 * np.pi / n: V.append((r * np.sin(a), .06 + r * np.cos(a), z)); N.append([np.sin(a) * t, np.cos(a) * t, 1 - t * .6]); C.append(hexc('#85868a') * k)
    return patch(V, N, C, [t for k in (0,) for i in range(n) for j in [(i + 1) % n] for t in ((k + i, k + j, k + n + j), (k + i, k + n + j, k + n + i))] + [(n, n + i, n + i + 1) for i in range(1, n - 1)], tag)
def shield(S, team):
    """Han lacquer shield: hide edge, dark band, gold line, side colour, gold cloud scrolls, iron boss; planks, battens and a grip behind. Civilians (team 2) carry the same board unpainted."""
    rng.uniform(size=50); tag = S[1]['T'][0]; K = LACQ.get(team)          # (keeps the plates of the later figures as they were)
    L = [ringband(-.012, .007, .0055, -.013, HIDE * 1.1, tag, .8), panel(.005, -.013, WOOD, tag, True)]
    if K: L += [ringband(-.0345, -.012, .0, .003, hexc(K['band']), tag), ringband(-.044, -.0345, .0, .0, hexc(K['line']) * .92, tag), panel(-.044, .0, hexc(K['field']), tag), scrolls(hexc(K['line']), tag), disc(.098, .007, hexc(K['line']) * .92, tag)]
    else: L += [panel(-.012, .003, WOOD * 1.12, tag)]
    L += [disc(.080, .012, IRON * 1.25, tag), boss(tag)]
    for y, w in ((.172, .15), (-.052, .15)):          # battens and the grip between them
        V = [(x, y + s, bow(x, y) - .034 + .010 * (x == 0)) for x in (-w, 0, w) for s in (-.017, .017)]; L.append(patch(V, [[0, .2, -1]] * 6, WOOD * .62, [(0, 1, 2), (1, 3, 2), (2, 3, 4), (3, 5, 4)], tag))
    V = [(x, .06 + s, z) for s in (-.10, .10) for x, z in ((-.016, .012), (0, -.004), (.016, .012))]; L.append(patch(V, [[x * 40, 0, -1] for x, _, _ in V], DARK * .8, [(0, 1, 3), (1, 4, 3), (1, 2, 4), (2, 5, 4)], tag)); return L
def ring_sword(hilt, blade):
    """bright steel, dark cord grip and the gilt ring at its end; blade and grip stay where they were"""
    blade['C'][:] = STEEL * np.where(blade['V'][:, 1] > blade['V'][:, 1].min() + .05, 1.05, .8)[:, None]; hilt['C'][:] = hexc('#33231c'); a = unit(blade['V'].mean(0) - hilt['V'].mean(0)); o = hilt['V'][np.argmin(hilt['V'] @ a)]; o = hilt['V'][hilt['V'] @ a < o @ a + .02].mean(0) - a * .024; f = unit(np.cross([1, 0, 0], a)); n = 6
    V, N, F = [], [], []
    for k, s in enumerate((1, -1)):
        for r, x in ((.034, 0), (.021, .0045)):
            for t in np.arange(n) * np.pi / 3: V.append(o + r * (np.cos(t) * a + np.sin(t) * f) + [s * x, 0, 0]); N.append([s, 0, 0] + .5 * (np.cos(t) * a + np.sin(t) * f) * (1 if x == 0 else -1))
        b = 2 * n * k; F += [t for i in range(n) for j in [(i + 1) % n] for t in ((b + i, b + j, b + n + j), (b + i, b + n + j, b + n + i))]
    q = patch(V, N, GILT * 1.1, F, hilt['T'][0]); q['V'] -= GRIP0; return [hilt, blade, q]
rest_mid = lambda q: (q['V'].min(0) + q['V'].max(0)) / 2
def quiver():
    c, a = np.array([.215, .86, -.095]), unit([.10, 1, -.09]); o = unit(np.cross(a, [0, 0, 1])); f = np.cross(a, o); t = np.linspace(0, 2 * np.pi, 6); ring = lambda s, r: c + a * s + r * (np.cos(t)[:, None] * o + np.sin(t)[:, None] * f); H = hexc('#cfc3a4')
    L = [sheet([ring(0, .036), ring(.44, .048)], [LEATHER * .7, LEATHER * 1.1], closed=True, inside=[c, c + a * .44])]
    for x, y, h in ((-.02, .01, .17), (.015, -.012, .20), (.012, .02, .15)): p = c + a * .40 + o * x + f * y; e = p + a * (h + .05); L += [sheet([[p - f * .013, p + f * .013], [e - f * .016, e + f * .016]], [DARK, H], inside=p - o * s) for s in (1,)] + [sheet([[p - f * .013, p + f * .013], [e - f * .016, e + f * .016]], [DARK, H], inside=p + o)]
    return L

def far(team):
    """under 102 triangles: hard edges between helmet, robe, armour and skirt read further than smooth ones"""
    name = f'far_t{team}' if team is not None else 'far_n'; j, M = read(name); n = team is None
    # far_n is multiplied by a (mostly blue) coat colour in the game: warm greys come out as iron, not as more blue
    R, I = (np.full(3, .86), np.array([.72, .60, .46])) if n else (hexc(ROBE[team]) * .85, IRON)
    SK, PT, WR, SO = (np.array([1., .84, .62]), PANTS, np.array([.80, .66, .47]), np.array([.40, .33, .26])) if n else (hexc('#a9765a'), PANTS * .75, WRAP * .8, SHOE); L = []; h = np.pi / 6
    L.append(tube([(.55, .230, .156, R * .72), (.80, .195, .150, R * .9)], 5, th0=np.pi / 5)); L.append(tube([(.745, .228, .156, I * 1.15), (1.02, .175, .125, I * .75)], 6, th0=h)); L.append(tube([(.98, .195, .140, I * .85), (1.36, .215, .135, I * 1.15)], 6, th0=h))
    L.append(tube([(1.335, .232, .150, R * .85), (1.50, .070, .065, R * 1.1)], 6, th0=h)); t5 = np.pi / 5; hd = tube([(1.47, .140, .135, I * .8), (1.635, .122, .125, I)], 5, th0=t5); k = hd['V'][:, 2] > .08; hd['C'][k] = SK * np.where(hd['V'][k, 1] > 1.55, 1., .72)[:, None]; hd['V'][k] *= [.72, 1, .86]; L.append(hd)
    L.append(tube([(1.625, .135, .142, I * .7), (1.735, .092, .095, I * 1.2)], 5, th0=t5)); L.append(tube([(1.735, .092, .095, I * 1.2), (1.80, 0, 0, I * 1.3)], 5, th0=t5))
    for s in (1, -1):
        L.append(tube([(.0, .048, .080, SO), (.62, .075, .08, WR)], 3, s * .115, 0, 0)); L.append(tube([(1.10, .052, .058, R * .75, s * .070, .0), (1.42, .085, .085, R * 1.05, 0, 0)], 3, s * .215))
        e, g = np.array([s * .285, 1.12, .0]), np.array([s * .13, 1.07, .150]); d = unit(g - e); u = unit(np.cross(d, [0, 1, 0])); v = np.cross(u, d); t = np.linspace(0, 2 * np.pi, 4); L.append(sheet([e + .052 * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v), np.repeat(g[None], 4, 0)], [R * .8, SK], closed=True, inside=[e, g - d * .05]))
    for x in L: x['T'] = None
    return name, j, join(L), len(M['F'])

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for name, j, R, was in [soldier(t, w) for t in (0, 1) for w in range(6)] + [soldier(2, w) for w in (2, 3, 5)] + [far(t) for t in (0, 1, None)]:
        save(f'{out}/{name}.glb', j, R); n = len(R['F']); print(f'{name}: {was} -> {n} triangles ({(n / was - 1) * 100:+.0f}%), {len(R["V"])} vertices, box {R["V"].min(0).round(2)} {R["V"].max(0).round(2)}'); assert n <= {'soldier_t0_w2': 1258, 'soldier_t1_w2': 1258, 'soldier_t0_w4': 1255, 'soldier_t1_w4': 1255, 'soldier_t2_w2': 904}.get(name, was * (1.1 if name[0] == 's' else 1)), 'too many triangles'   # with a shield: 10% over the version before issue #33
