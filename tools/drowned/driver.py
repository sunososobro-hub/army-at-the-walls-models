"""Dress the seated driver: loose T-shirt, work trousers, boots, a sewn cap over cropped hair, calmer skin. Face, hands, pose and bones stay.
  python3 tools/drowned/driver.py <folder with the driver_man.glb that build.mjs made> [out folder]     needs numpy scipy scikit-image fast_simplification libigl
Clothes are grown as distance fields around the seated body, then every point is taken back to the rest pose through its bones, so the file is skinned as before.
build.mjs writes the plain driver over this one: run this again after it. Folds and seams are a guess, no photo was traced."""
import sys, os, json, struct, numpy as np, igl, fast_simplification
from scipy.spatial import cKDTree; from scipy.spatial.transform import Rotation; from scipy.ndimage import gaussian_filter, map_coordinates; from skimage.measure import marching_cubes
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'); SRC = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else LIB + '/styles/modern/realistic/characters'
CT = {5121: 'u1', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

# ---------- read the body, seat it
raw = open(SRC + '/driver_man.glb', 'rb').read(); n0 = struct.unpack('<I', raw[12:16])[0]; J = json.loads(raw[20:20 + n0]); BIN = raw[28 + n0:]
def get(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; c = NC[a['type']]; d = np.dtype(CT[a['componentType']])
    return np.ndarray((a['count'], c), d, BIN, v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride', d.itemsize * c), d.itemsize)).copy()
WORLD = {}
def walk(i, M):                                                     # the outer scale of driver_man is left out: all sizes here are in body metres
    n = J['nodes'][i]; L = np.eye(4); L[:3, :3] = Rotation.from_quat(n.get('rotation', [0, 0, 0, 1])).as_matrix(); L[:3, 3] = n.get('translation', [0, 0, 0]); WORLD[n['name']] = M @ L
    for c in n.get('children', []): walk(c, WORLD[n['name']])
for r in J['scenes'][0]['nodes']: walk(r, np.eye(4))
NAMES = [J['nodes'][k]['name'] for k in J['skins'][0]['joints']]; IBM = get(J['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1); SK = np.stack([WORLD[n] @ IBM[i] for i, n in enumerate(NAMES)])
PR = {J['materials'][p['material']]['name']: p for p in J['meshes'][0]['primitives']}; AT = PR['Skin']['attributes']
P, NRM, UV, JO, WE, COL = [get(AT[k]) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0', 'COLOR_0')]; TRI = {k: get(p['indices']).reshape(-1, 3).astype(int) for k, p in PR.items()}
dense = np.zeros((len(P), len(NAMES))); [np.add.at(dense, (np.arange(len(P)), JO[:, k]), WE[:, k].astype(float)) for k in range(4)]; dense /= dense.sum(1, keepdims=True)
def seat(p, w): return np.einsum('vij,vj->vi', np.einsum('vk,kij->vij', w, SK), np.c_[p, np.ones(len(p))])[:, :3]
S = seat(P, dense); J3 = {k: v[:3, 3] for k, v in WORLD.items()}

# ---------- small tools
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
rng = np.random.RandomState(7); LAT = rng.rand(32, 32, 32)
def noise(p): return map_coordinates(LAT, (np.asarray(p) % 32).reshape(-1, 3).T, order=1, mode='grid-wrap').reshape(np.shape(p)[:-1]) * 2 - 1
def ridge(x): return (1 - np.abs(np.clip(x, -1, 1))) ** 2                      # sharp crest, soft valley: how cloth folds
def along(p, a, b):                                                  # share of the way a -> b, and the vector off the axis
    d = b - a; t = ((p - a) @ d) / (d @ d); return t, p - a - t[..., None] * d
def cone(p, a, b, ra, rb):
    t, off = along(p, a, b); c = np.clip(t, 0, 1); return np.linalg.norm(p - a - c[..., None] * (b - a), axis=-1) - (ra + (rb - ra) * c)
def grid(lo, hi, h):
    ax = [np.arange(l, u, h) for l, u in zip(lo, hi)]; return ax, np.stack(np.meshgrid(*ax, indexing='ij'), -1)
def body_field(parts, p, shape):                                     # signed distance to the seated body (open edges are fine: winding numbers)
    f = np.concatenate([TRI[k] for k in parts]); u, inv = np.unique(f, return_inverse=True); return igl.signed_distance(p.reshape(-1, 3), S[u], inv.reshape(-1, 3), sign_type=igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER)[0].reshape(shape)
def fewer(v, f, want):
    for _ in range(12):
        if len(f) <= want * 1.02: break
        v, f = fast_simplification.simplify(v, f, target_count=want, agg=5)
    return v, f
def surface(D, ax, h, want):                                         # field -> light mesh with the normals of the field
    D = gaussian_filter(D, .85); v, f, _, _ = marching_cubes(D, 0); v, f = v.astype('f4'), f.astype('i4'); v, f = fewer(v, f, want)
    G = np.gradient(gaussian_filter(D, .6)); n = np.stack([map_coordinates(g, v.T, order=1) for g in G], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; v = v * h + [a[0] for a in ax]
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); flip = np.einsum('ij,ij->', c, n[f[:, 0]]) < 0; f = f[:, ::-1] if flip else f
    c = -c if flip else c; keep = np.linalg.norm(c, axis=1) > 1e-10; f = f[keep]; u, inv = np.unique(f, return_inverse=True); return v[u], n[u], inv.reshape(-1, 3)
def drop_inside(v, n, f, hidden):                                    # faces nobody can see
    f = f[~hidden(v)[f].all(1)]; u, inv = np.unique(f, return_inverse=True); return v[u], n[u], inv.reshape(-1, 3)
def unseat(v, n, like, k=6):                                         # take posed points back to rest, with the weights of the nearest body points
    like = np.unique(like); d, i = cKDTree(S[like]).query(v, k); w = 1 / (d + .004) ** 2; w = np.einsum('vk,vkj->vj', w / w.sum(1, keepdims=True), dense[like[i]])
    o = np.argsort(-w, 1)[:, :4]; q = np.take_along_axis(w, o, 1); q /= q.sum(1, keepdims=True); q = np.round(q * 255).astype(int); q[:, 0] += 255 - q.sum(1); w = np.zeros_like(w); np.put_along_axis(w, o, q / 255, 1)
    M = np.linalg.inv(np.einsum('vk,kij->vij', w, SK)); p = np.einsum('vij,vj->vi', M, np.c_[v, np.ones(len(v))])[:, :3]; m = np.einsum('vji,vj->vi', np.linalg.inv(M)[:, :3, :3], n); return p, m / np.linalg.norm(m, axis=1, keepdims=True), o, q
def split(v, u, wrap, f, *more):                                     # cut the texture where it wraps round
    f = f.copy(); add, new = {}, []
    for t in np.where(np.ptp(u[f, 0], axis=1) > wrap / 2)[0]:
        for c in range(3):
            i = f[t, c]
            if u[i, 0] < wrap / 2: 
                if i not in add: add[i] = len(u) + len(new); new.append(i)
                f[t, c] = add[i]
    x = [np.concatenate([a, a[new]]) if new else a for a in (v, u) + more]
    if new: x[1][-len(new):, 0] += wrap
    return x[0], x[1], f, *x[2:]

# ---------- trousers
def leg_field(p):
    hip, knee, ank = J3['thR'], J3['knR'], J3['ftR']                      # one half, mirrored after
    knee = knee + [0, .012, .006]; heel = ank + (ank - knee) * .02; D = body_field(['Pants', 'Leather'], p, p.shape[:3]); D = gaussian_filter(D, 2.2) - .010
    t1, o1 = along(p, hip, knee); t2, o2 = along(p, knee, heel); up = p[..., 1]
    leg = smin(cone(p, hip + [.012, .008, .0], knee, .094, .080), cone(p, knee, heel + [0, -.016, -.010], .081, .083), .03); D = smin(np.where(t2 > .86, 1, D), leg, .035)
    flat = np.where(t2 < .03, -o1[..., 1] - .074, -1); D = -smin(-D, -flat, .025)                              # the seat presses the thighs flat
    a1 = np.arctan2(o1[..., 0], o1[..., 1]); a2 = np.arctan2(o2[..., 0], o2[..., 1] + o2[..., 2])
    N = lambda k, s: noise(p * k + s); w1, w2 = N(9, 3), N(14, 11)
    lap = ss(.42, .02, np.abs(t1 - .02)) * ss(-.06, .02, o1[..., 1]);                                       # creases fanning out of the groin over the lap
    fan = ridge(np.sin((t1 * 9 + np.sin(a1 + .5) * 1.5 + w1 * .55) * np.pi) * 1.25) * lap * .010
    back = ss(.30, .0, np.abs(t1 - 1.0)) * ss(.02, -.05, o1[..., 1]) * ss(.55, .25, t2); hollow = ridge(np.sin((t1 * 15 + t2 * 5 + w1 * .5) * np.pi)) * back * .010
    pull = ridge(np.sin((t2 * 6.5 + np.cos(a2 - .6) * .9 + w1 * .8) * np.pi) * 1.2) * ss(.02, .22, t2) * ss(1.0, .75, t2) * .0075
    stack = ridge(np.sin((t2 * 15 + np.cos(a2) * .7 + w2 * .6) * np.pi) * 1.15) * ss(.66, .86, t2) * ss(1.02, .95, t2) * .009
    slack = (N(6, 5) * .005 + w2 * .0025) * ss(-.1, .2, t1); F = fan + hollow + pull + stack; D = D - F - slack + .004
    return D, F, t1, t2, o1, o2, np.linalg.norm(heel - knee)
def trousers(h=.0055, want=7300):
    ax, p = grid((-.012, .60, -.14), (.32, 1.17, .90), h); D, F, t1, t2, o1, o2, shin = leg_field(p); up = p[..., 1]
    D = np.maximum(D, (t2 - 1.0) * shin); D = np.maximum(D, -np.maximum(D + .011, (.90 - t2) * .4)); D = np.maximum(D, up - 1.125); D = np.maximum(D, -.006 - p[..., 0])
    v, n, f = surface(D, ax, h, want // 2); v, n, f = drop_inside(v, n, f, lambda v: (v[:, 0] < -.003) | (v[:, 1] > 1.115)); at = lambda A: map_coordinates(A, ((v - [a[0] for a in ax]) / h).T, order=1)
    T1, T2 = at(t1), at(t2); lengthwise = np.where(T2 > 0, .46 + T2 * .45, T1 * .46); ang = np.where(T2 > 0.0, at(o2[..., 0]), at(o1[..., 0])); other = np.where(T2 > 0, -at(o2[..., 2]) * .75 - at(o2[..., 1]) * .65, -at(o1[..., 1]))
    turn = (np.arctan2(ang, other) / 2 / np.pi) % 1; tone = .70 + .30 * ss(-.002, .012, at(F)) + .07 * noise(v * 23) + .05 * noise(v * 70); worn = ss(.16, .0, np.abs(T1 - .92)) * ss(-.02, .06, at(o1[..., 1])) * .30 + ss(.3, .7, T1) * ss(.9, .6, T1) * ss(.02, .07, at(o1[..., 1])) * .12
    dirt = ss(.6, 1.05, T2); c = np.clip(tone + worn, .3, 1.35)[:, None] * (1 + dirt[:, None] * np.array([.18, .08, -.06])); c[(T2 > .955) & (T2 < .972)] *= .72; inner = (T2 > .88) & (np.hypot(at(o2[..., 0]), np.hypot(at(o2[..., 1]), at(o2[..., 2]))) < .069); c[inner] *= .35
    v = np.concatenate([v, v * [-1, 1, 1]]); n = np.concatenate([n, n * [-1, 1, 1]]); u = np.c_[turn * 2, lengthwise * 4]; k = len(u); f2 = f[:, ::-1] + k; u = np.concatenate([u, u + [2.0 * 0, .37]]); c = np.concatenate([c, c * .98])
    v1, u1, fa, n1, c1 = split(v[:k], u[:k], 2.0, f, n[:k], c[:k]); v2, u2, fb, n2, c2 = split(v[k:], u[k:], 2.0, f2 - k, n[k:], c[k:])
    v, u, n, c, f = np.concatenate([v1, v2]), np.concatenate([u1, u2]), np.concatenate([n1, n2]), np.concatenate([c1, c2]), np.concatenate([fa, fb + len(v1)])
    return v, n, u, c, f, np.concatenate([TRI['Pants'], TRI['Leather'][(P[TRI['Leather']][:, :, 1] > .13).all(1)], TRI['Socks']])

# ---------- T-shirt
NECK = np.array([0, 1.566, .074]); NAX = np.array([0, .82, .57]); NAX = NAX / np.linalg.norm(NAX)
def neck_ring(p): q = p - NECK; h = q @ NAX; s = q - h[..., None] * NAX; return h, np.hypot(s[..., 0] / 1.13, np.linalg.norm(s[..., 1:], axis=-1))
def shirt(h=.0055, want=7500):
    ax, p = grid((-.36, .98, -.17), (.36, 1.67, .27), h); x = p.copy(); x[..., 0] = np.abs(x[..., 0]); D = body_field(['Shirt'], p, p.shape[:3]); y = p[..., 1]
    torso = gaussian_filter(D, (5, 4, 4)) - .013; k = ss(1.40, 1.50, y); D = torso * (1 - k) + (gaussian_filter(D, 1.6) - .009) * k
    tuck = np.sqrt((p[..., 0] / .205) ** 2 + ((p[..., 2] - .034) / .150) ** 2); skirt = np.maximum((tuck - 1) * .165, np.abs(y - 1.11) - .115); q = p.copy(); q[..., 0] = np.abs(q[..., 0]); lap = np.maximum(np.maximum(gaussian_filter(leg_field(q)[0], 1.2) - .017, ((np.abs(p[..., 0] / .262) ** 3 + np.abs((p[..., 2] - .03) / .158) ** 3) ** (1 / 3) - 1) * .158), y - 1.2); D = smin(smin(D, skirt, .05), lap, .03)                        # loose cloth over the belt
    sh, el = J3['shR'], J3['elR']; ta, oa = along(x, sh, el); sleeve = cone(x, sh + (el - sh) * .12, sh + (el - sh) * .78, .079, .083); D = smin(D, sleeve, .035)
    N = lambda k, s: noise(p * k + s); w1, w2 = N(8, 1), N(15, 9); z = p[..., 2]; front = ss(.0, .06, z)
    sag = ridge(np.sin((y * 15 + np.abs(p[..., 0]) * 5 * np.sign(N(3, 4)) + w1 * .75) * np.pi) * 1.1) * ss(1.30, 1.12, y) * .010                                              # rolls round the belly of a sitting man
    arm = np.array([.19, 1.40, .075]); r = np.linalg.norm(x - arm, axis=-1); th = np.arctan2(x[..., 1] - arm[1], arm[0] - x[..., 0]); star = ridge(np.sin((th * 2.6 + w1 * .6 + r * 4) * np.pi)) * ss(.21, .06, r) * ss(.02, .07, r) * .009     # drawn from the armpit
    ring = ridge(np.sin((ta * 6 + np.arctan2(oa[..., 1], oa[..., 2]) * .35 + w1 * .5) * np.pi)) * ss(.1, .35, ta) * ss(.85, .7, ta) * .006
    drape = ridge(np.sin((np.abs(p[..., 0]) * 9 + (1.55 - y) * 2.2 + w1 * .7) * np.pi)) * ss(1.50, 1.36, y) * ss(1.12, 1.25, y) * ss(.17, .1, np.abs(p[..., 0])) * .0045; F = sag + star + ring + drape
    D = D - F - (N(5, 2) * .004 + w2 * .002) + .003; 
    hem = 1.022 + .016 * np.sin(np.arctan2(p[..., 0], z) * 2 + 1) + w1 * .008 - ss(-.06, .0, z) * .080; cuff = (ta - .80) * np.linalg.norm(el - sh); hn, rn = neck_ring(p); hole = np.maximum(rn - .083, -.012 - hn)
    D = np.maximum(D, hem - y); D = np.maximum(D, np.where((x[..., 0] > .17) & (y > 1.17), cuff, -1)); D = np.maximum(D, -hole); D = np.maximum(D, -np.maximum(D + .010, (np.where((x[..., 0] > .2) & (y > 1.17), -cuff, 1) - .035) * .5))
    v, n, f = surface(D, ax, h, want); at = lambda A: map_coordinates(A, ((v - [a[0] for a in ax]) / h).T, order=1)
    tone = .74 + .28 * ss(-.001, .010, at(F)) + .06 * noise(v * 21) + .04 * noise(v * 60); H, C = at(y - hem), at(np.where((x[..., 0] > .2) & (y > 1.17), -cuff, 1)); line = ((H > .020) & (H < .027)) | ((C > .018) & (C < .025)); c = np.repeat(tone[:, None], 3, 1); c[line] *= .80; join_ = np.exp(-((np.abs(v[:, 0]) - .205 + (v[:, 1] - 1.42) * .16) / .005) ** 2) * ss(1.38, 1.42, v[:, 1]); c *= 1 - .3 * join_[:, None]     # hems, shoulder seam
    sweat = np.exp(-(np.linalg.norm((np.abs(v[:, :1]) * [[1, 0, 0]] + v * [[0, 1, 1]]) - [.175, 1.36, .06], axis=1) / .055) ** 2); c *= 1 - .30 * sweat[:, None]
    in_arm = np.abs(v[:, 0]) > .215; u = np.where(in_arm[:, None], np.c_[v[:, 2], v[:, 1]], np.c_[v[:, 0], v[:, 1]]) * 4.6; return v, n, u, c, f, TRI['Shirt']
def collar(like, A=56, B=8):                                         # the ribbed band: sits on the shirt just outside the opening
    f = np.unique(like[4]); V = like[0]; hn, rn = neck_ring(V); ok = (rn > .080) & (rn < .100) & (hn > -.07); e1 = np.array([1., 0, 0]); e2 = np.cross(NAX, e1); s = V[ok] - NECK; an = np.arctan2(s @ e2 , s @ e1 / 1.13); H = hn[ok]; v, n, u, c = [], [], [], []
    ang = np.linspace(-np.pi, np.pi, A, endpoint=False); lift = np.array([np.sort(H[np.abs((an - a + np.pi) % (2 * np.pi) - np.pi) < .22])[-6:].mean() for a in ang]); lift = np.convolve(np.r_[lift[-3:], lift, lift[:3]], np.ones(7) / 7, 'valid')
    for i in range(A + 1):
        a = ang[i % A]; rad = np.cos(a) * 1.13 * e1 + np.sin(a) * e2
        for q in range(B):
            b = q / B * 2 * np.pi; r = .0835 + np.cos(b) * .0110 + (.0012 if i % 2 else 0) * (np.sin(b) > .3); y = lift[i % A] + .001 + .005 * ss(.3, 1, np.sin(a) * np.sign(e2[2])) + np.sin(b) * .0055 - np.cos(b) * .004
            v.append(NECK + rad * r + NAX * y); m = rad * np.cos(b) * .35 + NAX * np.sin(b); n.append(m / np.linalg.norm(m)); u.append([i / A * 3, q / B * .15]); c.append([.70 if i % 2 else .84] * 3)
    f = [t for i in range(A) for q in range(B) for a, b, d, e in [(i * B + q, (i + 1) * B + q, (i + 1) * B + (q + 1) % B, i * B + (q + 1) % B)] for t in ((a, b, d), (a, d, e))]; v, n, f = np.array(v), np.array(n), np.array(f)
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); f = f if np.einsum('ij,ij->', g, n[f[:, 0]]) > 0 else f[:, ::-1]; return v, n, np.array(u), np.array(c), f

# ---------- boots: made standing on the floor at the right foot, x across, z to the toe
def boots(h=.0042, want=2300):
    cx = .211; ax, p = grid((cx - .085, -.030, -.10), (cx + .085, .215, .275), h); x, y, z = p[..., 0] - cx, p[..., 1], p[..., 2]; bend = x - .012 * ss(0, .2, z) + .010 * ss(.12, .24, z)
    half = np.interp(z, [-.060, -.050, -.02, .05, .12, .165, .20, .226], [.020, .036, .040, .040, .051, .052, .042, .018]); outline = np.maximum((np.abs(bend) - half) * .8, np.maximum(z - .226, -.060 - z))
    sole = np.maximum(outline - .006, np.abs(y - .002) - .014); sole = np.maximum(sole, -np.maximum(np.maximum(y + .006, np.abs(z - .035) - .020), -1)); tread = np.maximum(np.abs((z / .018) % 1 - .5) * .018 - .003, y + .007); sole = np.maximum(sole, -tread)
    top = np.interp(z, [-.060, -.04, .03, .07, .11, .145, .18, .226], [.13, .15, .15, .125, .095, .075, .066, .040]); rel = np.clip(y / top, 0, 1.2); wide = half * np.sqrt(np.clip(1 - np.clip(rel - .25, 0, 1) ** 2 * 1.35, .02, 1))
    foot = smin(np.maximum(np.maximum((np.abs(bend) - wide) * .75, (y - top) * .75), np.maximum(z - .222, -.057 - z)), 1, .01); foot = np.maximum(foot, -y - .002)
    zc = -.008 + ss(.09, .13, y) * .016; shaft = np.maximum((np.hypot(x / .84, z - zc) - .046) * .85, np.maximum(y - .160, .05 - y)); D = gaussian_filter(smin(foot, shaft, .045), 1.3)
    cap = ss(.166, .170, z) * .0022; quarter = ss(.052, .048, z + (y - .05) * .35) * .0018; D = D - cap - quarter; crease = ridge(np.sin((z - .125) * 75 * np.pi + np.abs(x) * 20)) * ss(.05, .0, np.abs(z - .135)) * ss(.045, .07, y) * .0025; D = D + crease
    D = np.maximum(D, -np.maximum(np.maximum(np.hypot(x / .84, z - zc) - .042, .125 - y), -1)); D = np.minimum(D, sole)
    v, n, f = surface(D, ax, h, want); X, Y, Z = v[:, 0] - cx, v[:, 1], v[:, 2]; rubber = Y < .0165; seam = (np.abs(Z - .164) < .0035) | (np.abs(Z + (Y - .05) * .35 - .054) < .0035); c = (.86 + .16 * noise(v * 30) + .1 * noise(v * 90))[:, None] * np.array([1., 1, 1]); c[seam & ~rubber] *= .6
    scuff = ss(.19, .235, Z) * (Y < .06); c *= 1 + .5 * scuff[:, None]; c[rubber] = np.array([.30, .36, .48]) * (.8 + .2 * noise(v[rubber] * 40))[:, None]; c *= 1 - .3 * ss(.04, .015, Y)[:, None] * ~rubber[:, None]; parts = [(v, n, f, c)]
    laces = []                                                       # rungs over the tongue; the trouser leg hides the bow
    surf = cKDTree(v); 
    for i in range(4):
        t = i / 5; zz = .122 - t * .072; yy = np.interp(zz, [.03, .07, .11, .15], [.150, .125, .095, .075]) + (.012 if t > .8 else 0); pts = np.array([[cx + s * .026, yy - .010 * abs(s) ** 2, zz + .008 * s * (-1) ** i] for s in np.linspace(-1, 1, 7)]); laces.append(pts)
    for k, pts in enumerate(laces):
        d, i = surf.query(pts); pts = pts - ((pts - v[i]) * n[i]).sum(1, keepdims=True) * n[i] + n[i] * .0012
        a = tube(pts, .0021, 5); parts.append((*a, np.tile([1.9, 1.75, 1.45], (len(a[0]), 1))))
    o = np.cumsum([0] + [len(q[0]) for q in parts]); v = np.concatenate([q[0] for q in parts]); n = np.concatenate([q[1] for q in parts]); f = np.concatenate([q[2] + o[i] for i, q in enumerate(parts)]); c = np.concatenate([q[3] for q in parts])
    k = len(v); v = np.concatenate([v, v * [-1, 1, 1]]); n = np.concatenate([n, n * [-1, 1, 1]]); f = np.concatenate([f, f[:, ::-1] + k]); c = np.tile(c, (2, 1)); u = np.c_[v[:, 2] + np.abs(v[:, 0]), v[:, 1]] * 6
    jo = np.zeros((2 * k, 4), int); w = np.tile([255, 0, 0, 0], (2 * k, 1)); toe = np.round(ss(.13, .17, v[:, 2]) * 0).astype(int); jo[:k, 0], jo[k:, 0] = NAMES.index('ftR'), NAMES.index('ftL'); return v, n, u, c, f, jo, w
def tube(pts, r, B):
    d = np.gradient(pts, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; a = np.cross(d, [0.03, 1, .1]); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(d, a); A = len(pts); n = np.concatenate([a * np.cos(t) + b * np.sin(t) for t in np.arange(B) / B * 2 * np.pi]).reshape(B, A, 3).transpose(1, 0, 2)
    v = pts[:, None] + n * r; f = np.array([t for i in range(A - 1) for q in range(B) for p0, p1, p2, p3 in [(i * B + q, (i + 1) * B + q, (i + 1) * B + (q + 1) % B, i * B + (q + 1) % B)] for t in ((p0, p1, p2), (p0, p2, p3))]); v, n = v.reshape(-1, 3), n.reshape(-1, 3)
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return v, n, f if np.einsum('ij,ij->', g, n[f[:, 0]]) > 0 else f[:, ::-1]

# ---------- cap and hair, in the frame of the head bone
def sheet(fn, A, B, both=0):                                         # a (A+1) x (B+1) patch from fn(s, t) -> point; normals from the patch
    s, t = np.meshgrid(np.linspace(0, 1, A + 1), np.linspace(0, 1, B + 1), indexing='ij'); v = fn(s, t); e = 1e-3; n = np.cross(fn(s + e, t) - fn(s - e, t), fn(s, t + e) - fn(s, t - e)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
    k = lambda i, q: i * (B + 1) + q; f = np.array([x for i in range(A) for q in range(B) for x in ((k(i, q), k(i + 1, q), k(i + 1, q + 1)), (k(i, q), k(i + 1, q + 1), k(i, q + 1)))]); return v.reshape(-1, 3), n.reshape(-1, 3), f
def rim(a): return .088 - .026 * (1 - np.cos(a)) / 2                 # height of the cap edge, a = 0 at the front
def crown(s, t, out=0.):                                             # s round (0 = front), t from the edge to the top
    a = s * 2 * np.pi; y0 = rim(a); e = t * np.pi / 2; top = .200 + out; fr = np.cos(a); w = .0885 + out; d = np.where(fr > 0, .1285, .131) + out; c = np.clip(np.cos(e), 1e-6, 1) ** .78; lift = np.clip(np.sin(e), 0, 1) ** (1.0 + .10 * np.clip(fr, 0, 1))
    seam = np.exp(-((((s * 6 + .5) % 1) - .5) / .035) ** 2) * ss(1, .9, t) * .0016; band = np.exp(-((t - .13) / .012) ** 2) * .0010; dent = .0022 * np.sin(a * 3 + 1) * np.sin(e * 2.2) * ss(0, .3, t); c = c * (1 - (seam + band - dent) / .1)
    return np.stack([np.sin(a) * w * c, y0 + (top - y0) * lift, np.cos(a) * d * c - .006], -1)
def cap():
    v, n, f = sheet(crown, 48, 15); ok = np.einsum('ij,ij->', n, v - [0, .1, 0]) > 0; n = n if ok else -n; f = f if ok else f[:, ::-1]; s, t = np.meshgrid(np.linspace(0, 1, 49), np.linspace(0, 1, 16), indexing='ij'); s, t = s.ravel(), t.ravel(); c = .92 + .06 * noise(v * 60)
    c = c * (1 - .28 * np.exp(-((((s * 6 + .5) % 1) - .5) / .06) ** 2) * (t < .95)) * (1 - .10 * np.exp(-((t - .13) / .03) ** 2)); parts = [(v, n, f, c)]
    a = lambda s, t: crown(s, t * .0) * [1, 1, 1] + np.stack([-np.sin(s * 2 * np.pi) * .006 * t, .012 * t - .0005, -np.cos(s * 2 * np.pi) * .006 * t], -1); v, n, f = sheet(a, 60, 1); parts.append((v, -np.sign((n * v).sum()) * n, f, np.full(len(v), .45)))          # turned-in sweatband
    e = np.linspace(0, 1, 9); v, n, f = sheet(lambda s, t: np.stack([np.cos(s * 2 * np.pi) * .009 * np.sin(t * 1.5), .199 + .006 * np.cos(t * 1.5), np.sin(s * 2 * np.pi) * .009 * np.sin(t * 1.5) - .006], -1), 12, 3); n *= np.sign(n[:, 1].sum()); parts.append((v, n, f, np.full(len(v), .8)))
    return join(parts)
def brim():
    def pt(s, t, dy=0.):                                             # s across, t from the forehead out
        a = (s - .5) * 2 * 1.12; inner = crown(a / 2 / np.pi, np.zeros_like(a)); side = np.clip(np.cos(a / 1.12 * np.pi / 2), 1e-3, 1); reach = .004 + .074 * side ** .55; z = inner[..., 2] + reach * t; x = inner[..., 0] * (1 + .04 * t); return np.stack([x, inner[..., 1] + .001 - 3.4 * x ** 2 * t * side ** .8 + .004 * np.sin(t * 3) - .020 * t * side + .012 * (1 - np.cos(a)) * 0 + dy, z - .002], -1)
    s, t = [q.ravel() for q in np.meshgrid(np.linspace(0, 1, 33), np.linspace(0, 1, 13), indexing='ij')]; c = .92 - .20 * (np.abs((t * 6) % 1 - .5) > .36) * (t > .1); v, n, f = sheet(lambda s, t: pt(s, t), 32, 12); up = np.sign(n[:, 1].sum()); n, f = n * up, orient(v, n * up, f)
    w, m, g = sheet(lambda s, t: pt(s, t, -.0042), 32, 4); dn = -np.sign(m[:, 1].sum()); m, g = m * dn, orient(w, m * dn, g); e, k, q = sheet(lambda s, t: pt(s, np.ones_like(s), -.0042 * t), 32, 1); o = np.sign((k[:, 2]).sum()); return join([(v, n, f, c), (w, m, g, np.full(len(w), .62)), (e, k * o, orient(e, k * o, q), np.full(len(e), .75))])
def orient(v, n, f): g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return f if np.einsum('ij,ij->', g, n[f[:, 0]]) > 0 else f[:, ::-1]
def join(parts):
    o = np.cumsum([0] + [len(q[0]) for q in parts]); c = np.concatenate([q[3] for q in parts]); return np.concatenate([q[0] for q in parts]), np.concatenate([q[1] for q in parts]), np.concatenate([orient(q[0], q[1], q[2]) + o[i] for i, q in enumerate(parts)]), np.repeat(c[:, None], 3, 1)
HEAD = np.linalg.inv(WORLD['head']); LOC = (HEAD @ np.c_[S, np.ones(len(S))].T).T[:, :3]
def hairline(q):                                                     # > 0 where hair grows, metres from the edge: sideburn, round the ear, nape
    x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]; ear = np.hypot((y - .024) / 1.25, (z + .002) / .95) - .031; line = np.where(z > .006, np.minimum((.036 - z), y - .014), np.where(y < .014, np.minimum(-.020 - z, y + .036), 9)); front = np.where(z > .03, y - .078, 9); return np.where(y > .078, .03, np.minimum(line, np.where(x > .055, ear, 9)))
def hair_back(h=.0036, want=2700):                                   # cropped sides: grown off the scalp, thin at the edge
    ax, p = grid((-.115, -.075, -.145), (.115, .125, .07), h); f = np.concatenate([TRI['Skin'], TRI['Hair']]); w = f[(LOC[f][:, :, 1] > -.12).all(1)]; u, inv = np.unique(w, return_inverse=True); D = igl.signed_distance(p.reshape(-1, 3), LOC[u], inv.reshape(-1, 3), sign_type=igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER)[0].reshape(p.shape[:3]); D = gaussian_filter(D, 1.0)
    E = np.where((p[..., 2] > .004) & (p[..., 1] < .070), -.01, hairline(p)); grow = -.004 + .0080 * ss(-.004, .030, E); strand = noise(p * [260, 45, 260]) * .0011 * ss(0, .01, E); D = np.maximum(D - grow - strand, p[..., 1] - .110); v, n, f = surface(D, ax, h, 10 ** 7); d = map_coordinates(D * 0 + grow, ((v - [a[0] for a in ax]) / h).T, order=1)
    f = f[(d[f] > -.0008).any(1) & ~((v[f][:, :, 1] > .107).all(1))]; keep, inv = np.unique(f, return_inverse=True); v, n, f = v[keep], n[keep], inv.reshape(-1, 3); v2, f2 = fewer(v.astype('f4'), f.astype('i4'), want); n = n[cKDTree(v).query(v2)[1]]; f = f2
    u, inv = np.unique(f, return_inverse=True); v, n, f = v2[u], n[u], inv.reshape(-1, 3); t = 1 + .55 * noise(v * [240, 40, 240]) + .3 * noise(v * 120); g = ss(.018, .002, hairline(v)); return v, n, f, np.clip(t, .4, 2)[:, None] * (1 + g[:, None] * np.array([3.2, 2.7, 2.4]))
def hair_top():                                                      # what the game shows if it takes the cap off
    a = lambda s, t: np.stack([crown(s, t, -.006)[..., i] for i in range(3)], -1) - np.stack([0 * s, .004 * (1 - t), 0 * s], -1); v, n, f = sheet(a, 36, 12); n = n * np.sign((n * (v - [0, .1, 0])).sum()); return v, n, orient(v, n, f), np.repeat((1 + .5 * noise(v * [240, 60, 240]))[:, None], 3, 1)

# ---------- write
buf, views, accs = bytearray(), [], []
def put(a, ct, ty, norm=False, mm=False, target=34962):
    a = np.ascontiguousarray(a, CT[ct]); buf.extend(b'\0' * (-len(buf) % 4)); s = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': a.nbytes, **({'target': target} if target else {})}; buf.extend(a.tobytes()); views.append(s); r = {'bufferView': len(views) - 1, 'componentType': ct, 'count': len(a) if a.ndim > 1 else a.size, 'type': ty}
    if norm: r['normalized'] = True
    if mm: r['min'], r['max'] = a.min(0).tolist(), a.max(0).tolist()
    accs.append(r); return len(accs) - 1
def index(f): f = np.asarray(f).ravel(); return put(f, 5123 if f.max() < 65535 else 5125, 'SCALAR', target=34963)
mats = J['materials']; MAT = {m['name']: i for i, m in enumerate(mats)}; lin = lambda h: [((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)]
def look(name, rough, color=None, cloth=0):
    for m in mats:
        if m['name'] == name:
            q = m['pbrMetallicRoughness']; q['roughnessFactor'] = rough
            if color: q['baseColorFactor'] = [*color, 1]
            if cloth: m['normalTexture'] = {'index': len(J['textures']) - 1, 'scale': cloth}
J['images'].append({'uri': '../../../../base/textures/surface/fabric_n.jpg'}); J['textures'].append({**J['textures'][0], 'source': len(J['images']) - 1})
look('Shirt', .93, lin('#3a473b'), .8); look('Pants', .92, lin('#2b3339'), 1.1); look('Leather', .62, lin('#55402f')); look('Socks', .95, lin('#2a2c2e')); look('Skin', .60, [.52, .56, .62]); look('Hair', .72, lin('#231e1a')); look('Cap', .92, lin('#2c3b42')); look('EyeWhite', .35, [.62, .60, .56])

prims, posed, tris = [], [], 0
def add(name, v, n, u, c, f, jo, w):
    global tris; tris += len(f); a = {'POSITION': put(v, 5126, 'VEC3', mm=True), 'NORMAL': put(n, 5126, 'VEC3'), 'TEXCOORD_0': put(u, 5126, 'VEC2'), 'JOINTS_0': put(jo, 5121, 'VEC4'), 'WEIGHTS_0': put(w, 5121, 'VEC4', norm=True)}
    if c is not None: a['COLOR_0'] = put(np.c_[np.clip(c, 0, 1)], 5126, 'VEC3')
    prims.append({'attributes': a, 'indices': index(f), 'material': MAT[name]}); d = np.zeros((len(v), len(NAMES))); [np.add.at(d, (np.arange(len(v)), np.asarray(jo)[:, k]), np.asarray(w)[:, k] / 255) for k in range(4)]; posed.append(seat(v, d)); print(name, len(f), posed[-1].min(0).round(3), posed[-1].max(0).round(3))
def lift(name, c):                                                   # vertex colours only go up to 1: move the brightest into the material
    k = max(1., float(np.quantile(c, .995))); [m['pbrMetallicRoughness'].__setitem__('baseColorFactor', [min(1, q * k) for q in m['pbrMetallicRoughness']['baseColorFactor'][:3]] + [1]) for m in mats if m['name'] == name]; return c / k
def old(name, c=None): u, inv = np.unique(TRI[name], return_inverse=True); q = np.round(dense[u][np.arange(len(u))[:, None], JO[u]] * 0).astype(int); w = WE[u].astype(int); add(name, P[u], NRM[u], UV[u], None if c is None else c[u], inv.reshape(-1, 3), JO[u], w)

sh = shirt(); co = collar(sh); v, n, u, c, f, like = sh; m = len(v); v, n, u, c, f = np.concatenate([v, co[0]]), np.concatenate([n, co[1]]), np.concatenate([u, co[2]]), np.concatenate([c, co[3]]), np.concatenate([f, co[4] + m]); p, q, o, w = unseat(v, n, like); add('Shirt', p, q, u, lift('Shirt', c), f, o, w)
v, n, u, c, f, like = trousers(); p, q, o, w = unseat(v, n, like); add('Pants', p, q, u, lift('Pants', c), f, o, w)

E3 = np.unique(TRI['Iris']); ey, ex, fz = LOC[E3][:, 1].mean(), np.abs(LOC[E3][:, 0]).mean(), LOC[E3][:, 2].max(); x, y, z = np.abs(LOC[:, 0]), LOC[:, 1], LOC[:, 2]; C = np.ones((len(P), 3)); hl = hairline(LOC); inhead = y > -.115
scalp = np.where(inhead & (z < .06), ss(-.010, .006, hl), 0); lip = np.exp(-(((y - (ey - .066)) / .011) ** 2 + (x / .030) ** 2)); jaw = inhead * ss(-.075, -.045, y - ey + 0 * x) * 0 + inhead * ss(ey - .046, ey - .062, y + np.maximum(0, .052 - x) * .10 - np.maximum(0, x - .052) * .9) * ss(-.012, .030, z) * ss(-.108, -.080, y); jaw = jaw * (1 - lip * .9)
brow = inhead * ss(.012, .005, np.abs(y - ey - .022 + np.maximum(0, x - ex) * .35)) * ss(.008, .014, x) * ss(ex + .032, ex + .018, x) * (z > fz - .06); shade = lambda a, tint: 1 - a[:, None] * (1 - np.array(tint)); C *= shade(scalp * .92, [.10, .10, .12]) * shade(jaw * .95 * (1 + .10 * noise(LOC * 190)), [.26, .32, .40]) * shade(brow * .80, [.18, .16, .16])
C *= 1 - .35 * (inhead * ss(.074, .092, y) * (z > 0))[:, None]                          # under the cap
neck = seat(P, dense); hn, rn = neck_ring(neck); C *= 1 - .45 * (ss(.02, -.03, hn) * (rn < .12) * ~(y > -.05))[:, None]; hand = np.minimum(np.linalg.norm(S - J3['handR'], axis=1), np.linalg.norm(S - J3['handL'], axis=1)); C *= shade(ss(.12, .05, hand) * .18 * (1 + noise(S * 60)), [.55, .48, .42])
old('Skin', C); b = boots(); add('Leather', *b[:3], lift('Leather', b[3]), *b[4:]); old('Socks'); old('Hair'); old('EyeWhite'); old('Iris')
inv = put(get(J['skins'][0]['inverseBindMatrices']), 5126, 'MAT4', target=None); meshes = [{**J['meshes'][0], 'primitives': prims}]; J['skins'][0]['inverseBindMatrices'] = inv
def plain(old_mesh, name, v, n, f, c): global tris; tris += len(f); meshes.append({**old_mesh, 'primitives': [{'attributes': {'POSITION': put(v, 5126, 'VEC3', mm=True), 'NORMAL': put(n, 5126, 'VEC3'), **({} if c is None else {'COLOR_0': put(np.clip(c, 0, 1), 5126, 'VEC3')})}, 'indices': index(f), 'material': old_mesh['primitives'][0]['material']}]}); posed.append((WORLD['head'] @ np.c_[v, np.ones(len(v))].T).T[:, :3]); print(name, len(f))
hb, ht = hair_back(), hair_top(); top = max(float(np.quantile(hb[3], .99)), 1.); hc = lift('Hair', np.concatenate([hb[3], ht[3]])); NEW = {'cap': cap(), 'brim': brim(), 'hair_top': (*ht[:3], hc[len(hb[3]):]), 'hair_back': (*hb[:3], hc[:len(hb[3])])}; Lh = LOC
for m in J['meshes'][1:]:
    if m['name'] in NEW: plain(m, m['name'], *NEW[m['name']]); continue
    a = m['primitives'][0]; v, n, f = get(a['attributes']['POSITION']), get(a['attributes']['NORMAL']), get(a['indices']).reshape(-1, 3).astype(int); q = v.mean(0); t = (np.abs(v[:, 0]) - np.abs(v[:, 0]).min()) / np.ptp(np.abs(v[:, 0])); v[:, 2] -= .0036; mid = np.array([v[np.abs(t - k) < .13].mean(0) for k in t]); v = mid + (v - mid) * (np.array([1, .95, .55]) * (1 - .75 * ss(.55, 1, t))[:, None]); plain(m, m['name'], v, n, f, np.full((len(v), 3), .5))
J.update(meshes=meshes, accessors=accs, bufferViews=views); J['asset']['generator'] = 'meshmoor tools/drowned/build.mjs + driver.py'; buf.extend(b'\0' * (-len(buf) % 4)); J['buffers'] = [{'byteLength': len(buf)}]; js = json.dumps(J, separators=(',', ':'), ensure_ascii=False).encode(); js += b' ' * (-len(js) % 4)
open(OUT + '/driver_man.glb', 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(buf)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf))
A = np.concatenate(posed); s = np.array(next(q for q in J['nodes'] if q.get('name') == 'driver_man')['scale']); print('triangles', tris, 'KB', (28 + len(js) + len(buf)) // 1024, 'box', (A.min(0) * s).round(3), (A.max(0) * s).round(3))
