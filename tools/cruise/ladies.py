"""New evening dress, hair and shoes for the lady guests (now: guest_2, the green satin gown; living and undead, _mid, _far).
Face, arms, neck, hands and bones are the ones made by people.py, taken from git (commit BASE). New: one gown from neckline to hem with turned edges and
straps, a waved bob, court shoes with heels.
  python3 tools/cruise/ladies.py [guest_2]      needs numpy scipy opencv, and git history
The picture is baked: every texel knows its place on the body, front and back drawing are blended there by the way the surface looks, so nothing has a seam at the side."""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crew; from crew import sm, grid, normals, edt, gf, cKDTree, BI, TW, TH, Q
crew.BASE = '2835852'; PI = np.pi
ARM = [BI[a + '.' + b] for a in ('UpperArm', 'Forearm', 'Grip') for b in 'LR']
def noise(seed, s, shape, wrap=False): n = gf(np.random.default_rng(seed).standard_normal(shape), s, mode=('nearest', 'wrap') if wrap else 'nearest'); return n / n.std()
def tab(x, T): T = np.array(T, float); return np.interp(x, T[:, 0], T[:, 1])
def smooth(x, T, s=.4):
    """table looked up with rounded corners"""
    w = (np.array(T)[-1][0] - np.array(T)[0][0]) / (len(T) - 1) * s; return sum(tab(np.asarray(x) + d * w, T) * k for d, k in ((-1, .15), (-.5, .22), (0, .26), (.5, .22), (1, .15)))

# sheet pixels as in people.py. angles in degrees from the front; heights in metres
G = {
 'guest_2': dict(h=1.72, c=(674, 675), top=(82, 790), hem=.198, close=(2, 336),
   neck=[(0, 1.258), (15, 1.292), (30, 1.322), (45, 1.348), (57, 1.366), (67, 1.362), (76, 1.322), (85, 1.290), (92, 1.272), (115, 1.258), (135, 1.246), (158, 1.226), (180, 1.222)],
   front=[(.19, .205), (.40, .158), (.60, .128), (.78, .108), (.90, .102), (1.02, .100), (1.12, .104)], back=[(.19, .212), (.40, .178), (.60, .158), (.78, .150), (.90, .146), (.98, .114), (1.06, .084), (1.12, .070)],
   mid=[(.19, .040), (.60, .024), (.95, .016), (1.10, .012), (1.40, .008)], strap=(.098, .116, .110, .036),
   hairline=[(0, 1.696), (14, 1.693), (25, 1.678), (34, 1.645), (41, 1.580), (47, 1.520), (54, 1.492), (72, 1.482), (110, 1.466), (180, 1.452)], shoe=(92, 77, 52)),
}
#        gown rows, columns, hair rows, columns, strap steps, foot segments
LOD = {'': (34, 52, 24, 48, 15, 12), '_mid': (15, 34, 11, 24, 10, 7), '_far': (7, 20, 6, 14, 5, 5)}
# where things are in the picture (px): x, y, w, h
B = dict(gown=(0, 0, 560, 474), armF=(564, 2, 98, 470), armB=(666, 2, 98, 470), chest=(770, 306, 380, 252), nape=(410, 480, 200, 150), hair=(0, 480, 404, 286), strap=(614, 480, 60, 120), shoe=(410, 636, 150, 90), sole=(410, 732, 150, 30), leg=(680, 480, 84, 140), foot=(566, 636, 100, 100), inner=(770, 566, 60, 60))
def buv(k, u, v): x, y, w, h = B[k]; return np.stack([(x + 2 + np.clip(u, 0, 1) * (w - 4)) / TW, (y + 2 + np.clip(v, 0, 1) * (h - 4)) / TH], -1)

def cast(V, F, o, d):
    """farthest hit of each ray, nan where there is none"""
    out = np.full(len(o), np.nan); a = V[F[:, 0]]; e1, e2 = V[F[:, 1]] - a, V[F[:, 2]] - a
    for i in range(0, len(o), 256):
        O, D = o[i:i + 256, None], d[i:i + 256, None]; p = np.cross(D, e2[None]); det = (p * e1).sum(-1); det = np.where(np.abs(det) < 1e-12, 1e-12, det); t = O - a; u = (t * p).sum(-1) / det; q = np.cross(t, e1[None]); v = (D * q).sum(-1) / det; r = (e2 * q).sum(-1) / det
        r = np.where((u > -1e-4) & (v > -1e-4) & (u + v < 1.0001) & (r > 0), r, -1).max(1); out[i:i + 256] = np.where(r > 0, r, np.nan)
    return out

class Hull:
    """distance of a mesh from an upright axis, by angle and height, holes filled and smoothed"""
    def __init__(s, V, F, axis, y0, y1, blur, lim=9., ny=70, na=120):
        s.y = np.linspace(y0, y1, ny); s.a = np.arange(na) / na * 2 * PI; A, Y = np.meshgrid(s.a, s.y); o = np.stack([0 * A, Y, axis(Y)], -1).reshape(-1, 3); d = np.stack([np.sin(A), 0 * A, np.cos(A)], -1).reshape(-1, 3)
        R = cast(V, F, o, d).reshape(ny, na); R[R > lim] = np.nan; T = np.tile(R, (1, 3)); i = edt(~np.isfinite(T), return_indices=True)[1]; T = T[i[0], i[1]]; s.R = gf(T, blur, mode='nearest')[:, na:2 * na] if blur else T[:, na:2 * na]
    def __call__(s, a, y):
        na = len(s.a); u = (np.asarray(a) % (2 * PI)) / (2 * PI) * na; v = np.clip((np.asarray(y) - s.y[0]) / (s.y[1] - s.y[0]), 0, len(s.y) - 1.001); i, j = np.floor(u).astype(int), np.floor(v).astype(int); f, g = u - i, v - j; R = s.R; i0, i1 = i % na, (i + 1) % na
        return (R[j, i0] * (1 - f) + R[j, i1] * f) * (1 - g) + (R[j + 1, i0] * (1 - f) + R[j + 1, i1] * f) * g

def parts_of(V, F):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    ix = np.unique(V.round(5), axis=0, return_inverse=True)[1].ravel(); g = ix[F]; n = ix.max() + 1; return connected_components(coo_matrix((np.ones(len(F) * 2), (np.r_[g[:, 0], g[:, 1]], np.r_[g[:, 1], g[:, 2]])), shape=(n, n)), directed=False)[1][ix]
def deg(a): return np.degrees(np.abs((np.asarray(a) + PI) % (2 * PI) - PI))

class Lady:
    def __init__(s, name):
        s.name = name; p = s.p = dict(G[name]); q = dict(p, c=tuple(x * Q for x in p['c']), top=tuple(x * Q for x in p['top'])); s.A, s.m, _ = crew.crop(q, 0); s.Bk, s.mb, _ = crew.crop(q, 1)
        _, s.V, s.N, s.UV, s.F, s.W, s.J = crew.read(name); L = s.L = parts_of(s.V, s.F); w = s.W[s.F].mean(1); c = s.V[s.F].mean(1)
        size = np.bincount(L[s.F[:, 0]]); s.body = np.argmax(size); f = lambda cond: next(i for i in np.argsort(-size) if i != s.body and cond(s.V[L == i])); s.skirt = f(lambda v: v[:, 1].min() < .5 and v[:, 1].max() > .8)
        # ---- straight lines from metres to the old picture; arms are turned from the rest pose to the drawn one
        px = s.UV * [TW, TH]; t = (np.abs(s.V[:, 0]) < .1) & (s.V[:, 1] > .2); fit = lambda m, i, j: np.polyfit(s.V[m, i], px[m, j], 1); X = px[:, 0]; ks = (X < 384, (X >= 384) & (X < 768), X >= 768); s.map = [(fit(t & k, 0, 0), fit(t & k, 1, 1)) for k in ks]
        j = s.J[BI['UpperArm.R']]; k = (s.W[:, ARM].sum(1) > .995) & ks[0] & (s.V[:, 0] > 0); (ax, bx), (ay, by) = s.map[0]; D = np.stack([(X[k] - bx) / ax, (px[k, 1] - by) / ay], 1); M = np.linalg.lstsq(np.c_[s.V[k][:, :2], np.ones(k.sum())], D, rcond=None)[0]; s.up2 = M
        # ---- the gown over the body
        s.zc = lambda y: tab(y, p['mid']); trunk = (L[s.F[:, 0]] == s.body) & (w[:, ARM].sum(1) < .45) & (w[:, 2] < .6); s.H = Hull(s.V, s.F[trunk], s.zc, 1.0, 1.42, (2.2, 5), .19)
        ys = np.linspace(p['hem'], 1.24, 60); hw = []
        for y in ys: a, b = crew.span(s.m, np.polyval(s.map[0][1], y) + (-4 if y < p['hem'] + .02 else 0)); hw.append((b - a) / 2 / 370)
        s.ys, s.hw = ys, crew.g1(np.array(hw), 2.2, mode='nearest'); s.ht = normals(s.V, s.F[trunk])
        head = (L[s.F[:, 0]] == s.body) & (w[:, 2] > .5); s.hz = lambda y: 0 * y + .036; s.HH = Hull(s.V, s.F[head], s.hz, 1.44, 1.712, (1, 2)); s.sil()
    def draw(s, V, wa):
        """rest pose -> where the point is in the drawing"""
        x = np.abs(V[:, 0]); d = np.c_[x, V[:, 1], 0 * x + 1] @ s.up2; R = s.up2[:2].T; o = s.up2[2]; w = wa[:, None, None]; A = (1 - w) * np.eye(2) + w * np.linalg.inv(R); b = -(np.linalg.inv(R) @ o)[None] * wa[:, None]; q = np.linalg.solve(A, (np.c_[x, V[:, 1]] - b)[..., None])[..., 0]; return np.c_[q[:, 0] * np.where(V[:, 0] < 0, -1, 1), q[:, 1]]
    def sil(s):
        """outline of the hair in the head close-up"""
        r, c = s.p['close']; A = cv2.imread(crew.LIB + '/docs/refs/cruise/heads.jpg')[r:r + 376, c:c + 336, ::-1].astype(np.float32); g = ((A.max(-1) - A.min(-1) < 13) & (A.min(-1) > 170)).astype(np.uint8); n, L = cv2.connectedComponents(g); e = np.unique(np.r_[L[0], L[:, 0], L[:, -1]]); m = ~(np.isin(L, e) & (g > 0)); m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0; s.hm = np.zeros((434, 384), bool); s.hm[:376, 24:360] = m
        (ax, bx), (ay, by) = s.map[2]; ys = np.linspace(1.44, 1.722, 80); w = []
        for y in ys: k = np.flatnonzero(s.hm[int(np.clip(ay * y + by, 0, 375))]); w.append((k[-1] - k[0]) / 2 / ax if len(k) else 0.)
        s.sy, s.sw = ys, crew.g1(np.array(w), 1.5, mode='nearest')
    # ---- gown: distance from the axis
    def edge(s, a): return smooth(deg(a), s.p['neck'], .5)
    def gown(s, a, y):
        S, C = np.sin(a), np.cos(a); w = np.interp(y, s.ys, s.hw) + .002; d = np.where(C > 0, smooth(y, s.p['front']), smooth(y, s.p['back'])); q = 2.15; r = (np.abs(S / w) ** q + np.abs(C / d) ** q) ** (-1 / q)
        k = sm(1.04, 1.15, y); slim = 1 - .20 * sm(.1, .7, C) * sm(1.235, 1.16, y); r = r * (1 - k) + (s.H(a, y) * slim + .0055) * k; f = sm(.84, .22, y); return r + f * (.0085 * np.cos(9 * a + 1.) + .0065 * np.cos(14 * a + 2.3) + .004 * np.cos(5 * a + .5))
    def at(s, a, y, o=0): r = s.gown(a, y) + o; return np.stack([np.sin(a) * r, y + 0 * a, s.zc(y) + np.cos(a) * r], -1)
    # ---- hair: distance from its axis
    def tip(s, a): return smooth(deg(a), s.p['hairline'], .5) + .0045 * np.cos(a * 11 + 1.) * sm(48, 62, deg(a))
    def phase(s, a, y): return y * 2 * PI / .044 + 1.3 * np.cos(2 * a + .4) + .8 * np.sin(3 * a) + 2.4 * np.cos(a) + .5 * np.sin(7 * a)
    def hair(s, a, y):
        top, y0 = s.p['h'] + .006, 1.640; k = np.clip((y - y0) / (top - y0), 0, 1); return np.where(k > 0, s.hair_(a, np.minimum(y, y0)) * np.sqrt(1 - k ** 2.2), s.hair_(a, np.minimum(y, y0)))
    def hair_(s, a, y):
        S, C = np.sin(a), np.cos(a); w = np.maximum(np.interp(y, s.sy, s.sw), .002); top = s.p['h'] - .001; dome = np.sqrt(np.clip(1 - np.clip((y - 1.585) / (top - 1.585), 0, 1) ** 2.3, 1e-4, 1)); db = .143 * dome * (1 - .16 * sm(1.52, 1.45, y)); df = .100 * dome
        q = 2.2; r = (np.abs(S / w) ** q + np.abs(C / np.where(C > 0, df, db)) ** q) ** (-1 / q); h = s.HH(a, np.clip(y, 1.50, 1.705)) + .007; r = np.where(y > 1.50, np.maximum(r, h * sm(top + .002, 1.700, y)), r)
        k = sm(1.655, 1.60, y) * sm(30, 52, deg(a)); r = r + k * (.0048 * np.sin(s.phase(a, y)) + .0022 * np.cos(17 * a + 2 * np.sin(y * 60)))
        e = s.tip(a); free = sm(.0, .055, y - e) * sm(66, 46, deg(a)) + sm(46, 66, deg(a)); return np.where(deg(a) < 66, h - .004 + np.maximum(r - h + .004, 0) * (.25 + .75 * free), r)

def ring(n): return np.arange(n + 1) / n * 2 * PI - PI
def orient(V, F, d): fl = normals(V, F)[1]; return F if (fl * d(V[F].mean(1))).sum() > 0 else F[:, ::-1]

def build(s, suf):
    """parts: V F N UV W K, K = what to paint it with"""
    nr, nc, hr_, hc_, ns, nf = LOD[suf]; near, far, p = suf == '', suf == '_far', s.p; P = []; UPY = [0, 1, 0]
    def add(kind, V, F, UV, W, N=None, d=None):
        if d is not None: F = orient(V, F, d)
        P.append((V, F, normals(V, F)[0] if N is None else N, UV, W, kind))
    # ---- kept: face, neck, arms, hands
    _, V, N, UV, F, W, _ = crew.read(s.name + suf); L = parts_of(V, F); size = np.bincount(L[F[:, 0]]); body = np.argmax(size); eyes = [i for i in range(len(size)) if size[i] and V[L == i][:, 1].min() > 1.55 and size[i] < 80]
    F = F[np.isin(L[F[:, 0]], [body] + eyes)]; wa = W[:, ARM].sum(1); a = np.arctan2(V[:, 0], V[:, 2] - s.zc(V[:, 1])); r = np.hypot(V[:, 0], V[:, 2] - s.zc(V[:, 1])); under = (wa < .6) & (W[:, 2] < .5) & (V[:, 1] < s.edge(a) - (.022 if near else .03))
    ah = np.arctan2(V[:, 0], V[:, 2] - .036); rh = np.hypot(V[:, 0], V[:, 2] - .036); under |= (W[:, 2] > .5) & (V[:, 1] > s.tip(ah) + (.030 if near else .05)) & (rh < s.hair(ah, np.minimum(V[:, 1], 1.70)) - .002) & ((deg(ah) > 50) | (V[:, 1] > 1.69)); F = F[~under[F].all(1)]
    # what still shows through the gown is pulled in
    q = (wa < .6) & (W[:, 2] < .5) & (V[:, 1] < s.edge(a) - .002); lim = s.gown(a, V[:, 1]) - (.006 + .010 * sm(.07, .09, np.abs(V[:, 0])) if near else .022 if not far else .058); k = np.where(q, np.minimum(1, lim / np.maximum(r, 1e-6)), 1); V = V.copy(); V[:, 0] *= k; V[:, 2] = s.zc(V[:, 1]) + (V[:, 2] - s.zc(V[:, 1])) * k
    c = V[F].mean(1); fn = normals(V, F)[1]; arm = wa[F].mean(1) > .5; hd = (UV[F][:, :, 0].min(1) * TW > 767) & (W[F][:, :, 2].mean(1) > .5) & ((fn[:, 2] > .30) | (c[:, 1] > 1.53)) & (c[:, 1] > 1.462); NV = normals(V, F)[0]; NV[~np.isfinite(NV)] = 0
    for kind, m in (('face', hd), ('armF', arm & (fn[:, 2] >= 0)), ('armB', arm & (fn[:, 2] < 0)), ('chest', ~arm & ~hd & (fn[:, 2] >= -.05)), ('nape', ~arm & ~hd & (fn[:, 2] < -.05))):
        if not m.any(): continue
        u, i = np.unique(F[m], return_inverse=True); v = V[u]
        if kind == 'face': uv = UV[u]; 
        elif kind[:3] == 'arm': uv = buv(kind, (np.abs(v[:, 0]) - .10) / .197, (1.47 - v[:, 1]) / .79)
        elif kind == 'chest': uv = buv(kind, .5 + v[:, 0] / .40, (1.53 - v[:, 1]) / .32)
        else: uv = buv(kind, .5 - v[:, 0] / .40, (1.53 - v[:, 1]) / .32)
        add(kind, v, i.reshape(-1, 3), uv, W[u], np.where(np.abs(N[u]).sum(1, keepdims=True) > 0, N[u], NV[u]))
    # ---- gown
    t1 = cKDTree(s.V[(s.L == s.body)]); w1 = s.W[s.L == s.body].copy(); w1[:, ARM] *= .35; w1[:, 1] += 1 - w1.sum(1); t2 = cKDTree(s.V[s.L == s.skirt]); w2 = s.W[s.L == s.skirt]
    def near_w(t, w, X, k=6): d, i = t.query(X, k); q = 1 / np.maximum(d, 4e-3); return (w[i] * (q / q.sum(1, keepdims=True))[..., None]).sum(1)
    def cloth(X):      # the back of the hem goes further with the shins than it did
        k = sm(1.00, 1.11, X[:, 1])[:, None]; w = near_w(t2, w2, X); q = .35 * sm(.55, .25, X[:, 1]) * sm(.02, -.10, X[:, 2])
        for n in 'LR': i, o = BI['Thigh.' + n], BI['Shin.' + n]; m = w[:, i] * q; w[:, i] -= m; w[:, o] += m
        return w * (1 - k) + near_w(t1, w1, X, 8) * k
    A = ring(nc); e = s.edge(A); v = np.linspace(0, 1, nr) ** .92; hem = p['hem'] + .006 * np.cos(9 * A + 1.) * sm(0, 1, 1.)
    fat = {'': 0, '_mid': .004, '_far': .009}[suf]; rows = [s.at(A, e + (hem - e) * k, fat) for k in v]; top = [s.at(A, e - .030, -.007), s.at(A, e - .002, -.0045)] if near else [s.at(A, e - .02, -.004)]; low = [s.at(A, hem + .004, -.007), s.at(A, hem + .05, -.012)] if near else []
    R = top + rows + low; X, F_ = grid(R); u = (np.tile(A, len(R)) + PI) / (2 * PI); vv = (1.392 - X[:, 1]) / (1.392 - .186); 
    if near: vv[-2 * (nc + 1):] = (1.392 - np.tile(hem + .004, 2)) / (1.392 - .186)
    Fo = orient(X, F_[len(top) * nc * 2:len(F_) - len(low) * nc * 2], lambda c: (c - np.stack([0 * c[:, 0], c[:, 1], s.zc(c[:, 1])], 1))); flip = (Fo[0] != F_[len(top) * nc * 2]).any(); Fg = F_[:, ::-1] if flip else F_; add('gown', X, Fg, buv('gown', u, vv), cloth(X))
    # ---- straps: over the shoulder, close to the skin
    m0 = (s.L[s.F[:, 0]] == s.body) & (s.W[s.F][:, :, 2].mean(1) < .25); x0, x1, x2, wd = p['strap']
    for S in (1, -1):
        if not ns: break
        th = np.linspace(.0, PI + .95, ns); k = (th - th[0]) / (th[-1] - th[0]); xm = np.where(k < .5, x0 + (x1 - x0) * sm(0, .5, k), x1 + (x2 - x1) * sm(.5, 1, k)); rows = []; prof = [(-.5, -.004), (-.5, .003), (-.17, .0048), (.17, .0048), (.5, .003), (.5, -.004)] if near else [(-.5, -.001), (0, .006), (.5, -.001)]
        c0 = np.array([0, 1.335, .012]); d = np.stack([0 * th, np.sin(th), np.cos(th)], 1)
        for o, h in prof: x = S * (xm + o * wd); O = np.stack([x, 0 * x + c0[1], 0 * x + c0[2]], 1); r = cast(s.V, s.F[m0 & (s.V[s.F].mean(1)[:, 1] > 1.15)], O, d); r = np.interp(k, k[np.isfinite(r)], r[np.isfinite(r)]); r = np.maximum(crew.g1(r, 1., mode='nearest'), r) + .0022; rows.append(O + d * (r + h + (0 if near else .004 if not far else .011))[:, None])
        R = [np.stack([q[i] for q in rows]) for i in range(ns)]; X, F_ = grid(R); uv = buv('strap', np.tile([.5 + o for o, _ in prof], ns), np.repeat(k, len(prof))); wt = near_w(t1, s.W[s.L == s.body], X, 4); add('strap', X, F_, uv, wt, d=lambda c: c - [S * .11, c0[1], c0[2]])
    # ---- hair
    A = ring(hc_); e = s.tip(A); top = p['h'] + .006; g = (1 - np.cos(np.linspace(0, 1, hr_) ** .95 * PI / 2 * 1.0)); g = .55 * g + .45 * np.linspace(0, 1, hr_) ** 1.3; R = []; xyz = lambda r, y: np.stack([np.sin(A) * r, y + 0 * A, .036 + np.cos(A) * r], 1)
    for k in g: y = top - (top - e) * k; R.append(xyz(s.hair(A, y) * (0 if k == 0 else 1), y))
    hh = s.HH(A, np.maximum(e, 1.50)); last = s.hair(A, e); fr = sm(66, 50, deg(A)); r1 = last * .90 * (1 - fr) + np.minimum(last - .003, hh + .003) * fr; r2 = last * .66 * (1 - fr) + (hh - .006) * fr; R += [xyz(r1, e - .003 * (1 - fr)), xyz(r2, e + .012 * (1 - fr) + .004 * fr)] if near else [xyz(r2, e + .006)]
    X, F_ = grid(R); vv = np.repeat(np.r_[np.linspace(0, 1, hr_) * .94, [.97, 1.] if near else [1.]], hc_ + 1); w = np.zeros((len(X), 15)); w[:, 2] = 1; F_ = F_[normals(X, F_)[1].any(1)] if False else F_; ar = np.linalg.norm(np.cross(X[F_[:, 1]] - X[F_[:, 0]], X[F_[:, 2]] - X[F_[:, 0]]), axis=1); F_ = F_[ar > 1e-9]
    fl = normals(X, F_)[1]; k = X[F_].mean(1); good = (fl * (k - [0, 1.58, .036])).sum(1); F_ = F_ if good.sum() > 0 else F_[:, ::-1]; n0 = hr_ * (hc_ + 1); Nn = normals(X, F_)[0]; Nn[:n0] = normals(X[:n0], F_[(F_ < n0).all(1)])[0]; add('hair', X, F_, buv('hair', (np.tile(A, len(R)) + PI) / (2 * PI), vv), w, Nn)
    # ---- legs, feet, court shoes
    for S, n in ((1, 'R'), (-1, 'L')):
        f = s.J[BI['Foot.' + n]]; x = abs(f[0]); bone, shin = np.eye(15)[BI['Foot.' + n]], np.eye(15)[BI['Shin.' + n]]; cx = lambda z: x + .10 * np.maximum(z, 0) + .002; a = ring(nf); lift = lambda z: .040 * (1 - sm(-.035, .070, z))
        T = [(.400, .036, .038, -.012), (.300, .040, .043, -.018), (.215, .037, .038, -.020), (.150, .031, .034, -.020), (.112, .029, .038, -.022), (.086, .027, .042, -.026), (.060, .026, .046, -.018)]; T = T if near else T[::2] + T[-1:]
        R = [np.stack([S * (x + rx * np.sin(a) * 1.), y + 0 * a, zc + rz * np.cos(a)], 1) for y, rx, rz, zc in T]; X, F_ = grid(R); w = sm(.060, .13, X[:, 1])[:, None]; add('leg', X, F_, buv('leg', np.tile(np.linspace(0, 1, nf + 1), len(R)), (.30 - X[:, 1]) / .24), shin * w + bone * (1 - w), d=lambda c: (c - [S * x, 0, 0]) * [1, 0, 1])
        # sections along the foot: z, inside, outside, height, how far the shoe is open (0 closed)
        Z = [(-.085, .015, .015, .078, 0), (-.080, .023, .023, .084, .55), (-.062, .029, .030, .080, .88), (-.035, .030, .032, .066, .95), (.0, .030, .034, .057, .95), (.030, .032, .038, .053, .90), (.054, .036, .042, .049, .74), (.072, .038, .044, .046, .30), (.084, .038, .044, .044, 0), (.115, .036, .040, .037, 0), (.142, .029, .032, .031, 0), (.159, .019, .021, .024, 0), (.169, .007, .008, .014, 0)]
        if not near: Z = [Z[i] for i in ((0, 2, 4, 7, 8, 10, 12) if not far else (0, 3, 8, 12))]
        nn = nf + 1 if not far else 5; R, I = [], []
        for z, wi, wo, h, op in Z:
            g0 = PI / 2 * op * .92; t = np.linspace(g0, PI - g0, nn); b = lift(z) + .004; ca, sa = np.cos(t), np.sin(t); half = np.where(ca > 0, wo, wi); 
            # t runs over the top; an open section is two walls, joined below by the sole
            t2 = np.linspace(-1, 1, nn); side = np.sign(t2) * np.abs(t2); half = np.where(side > 0, wo, wi); 
            ht = b + (h - b) * (1 - np.abs(side) ** 2.6) ** (1 / 2.2) if op == 0 else None
            if op == 0: R.append(np.stack([S * (cx(z) + side * half), ht, 0 * side + z], 1))
            else:   # outer wall up to the top line, then a step down inside: the skin is below
                m = nn // 2; q = np.linspace(0, 1, m + 1); wall = lambda sg, w_: np.stack([S * (cx(z) + sg * w_ * (1 - (.04 + .96 * (1 - op)) * q ** 2.6)), b + (h - b) * (1 - (1 - q) ** 1.5), 0 * q + z], 1); lo_, hi_ = wall(-1, wi), wall(1, wo)[::-1]; hi_ = hi_[-(nn - m - 1):]; R.append(np.r_[lo_, hi_])
        X, F_ = grid(R); m = nn // 2; isopen = np.array([z[4] > 0 for z in Z]); fi = np.arange(len(F_)); i, k = fi // 2 // (nn - 1), fi // 2 % (nn - 1); hole = (k == m) & isopen[i] & isopen[i + 1]; u = np.repeat([(z[0] + .084) / .252 for z in Z], nn); vv = np.tile(np.linspace(0, 1, nn), len(Z))
        F2 = orient(X, F_[~hole], lambda c: np.stack([c[:, 0] - S * cx(c[:, 2]), 0 * c[:, 0] + .02, 0 * c[:, 0]], 1)); add('shoe', X, F2, buv('shoe', u, vv), np.tile(bone, (len(X), 1)))
        q = R[0]; X = np.r_[q, [q.mean(0)]]; F_ = np.array([(i, (i + 1) % nn, nn) for i in range(nn)]); add('shoe', X, F_, buv('shoe', np.full(nn + 1, .06), np.r_[np.linspace(.1, .9, nn), .5]), np.tile(bone, (nn + 1, 1)), d=lambda c: np.tile([0, 0, -1.], (len(c), 1)))
        # instep skin inside the opening
        zs = [z for z in Z if z[4] > 0]; zs = zs + [Z[[z[0] for z in Z].index(zs[-1][0]) + 1]]; na = 5 if near else 3; q = np.linspace(-1, 1, na); R = [np.stack([S * (cx(z) + q * np.where(q > 0, wo, wi) * (.96 * op if op else .3)), (h - .005 + (.020 if -.05 < z < .045 else .010 if 0 < z < .06 else 0) * (1 - q ** 2) * (op > 0)) + 0 * q, 0 * q + z], 1) for z, wi, wo, h, op in zs]; X, F_ = grid(R)
        if not far: add('foot', X, F_, buv('foot', np.tile(np.linspace(0, 1, na), len(R)), np.repeat(np.linspace(0, 1, len(R)), na)), np.tile(bone, (len(X), 1)), d=lambda c: np.tile([0, 1., 0], (len(c), 1)))
        # sole and heel
        bt = lambda z: 0 * z + lift(z); ed = [(S * (cx(z) + wo + .0015), z) for z, wi, wo, h, op in Z] + [(S * (cx(z) - wi - .0015), z) for z, wi, wo, h, op in Z[::-1]]; ed = np.array(ed); k = len(Z); tp = np.c_[ed[:, 0], bt(ed[:, 1]) + .0055, ed[:, 1]]; bo = np.c_[ed[:, 0], np.maximum(bt(ed[:, 1]), .0004), ed[:, 1]]
        cl = lambda q: np.r_[q, q[:1]]; X, F_ = grid([cl(tp), cl(bo)]); cc = np.array([S * cx(.03), 0, .04]); add('sole', X, F_, buv('sole', np.tile(np.linspace(0, 1, 2 * k + 1), 2), np.repeat([.1, .5], 2 * k + 1)), np.tile(bone, (len(X), 1)), d=lambda c: (c - cc) * [1, 0, 1])
        _, F_ = grid([bo[:k], bo[k:][::-1]]); add('sole', np.r_[bo[:k], bo[k:][::-1]], F_, buv('sole', np.tile(np.linspace(0, 1, k), 2), np.full(2 * k, .9)), np.tile(bone, (2 * k, 1)), d=lambda c: np.tile([0, -1., 0], (len(c), 1)))
        m = {'': 10, '_mid': 6, '_far': 4}[suf]; a = np.arange(m + 1) / m * 2 * PI; H = [(.046, .026, .027, -.056), (.032, .018, .018, -.062), (.016, .0115, .0115, -.066), (.0003, .0095, .010, -.068)]; H = H if near else H[::3] ; R = [np.stack([S * (cx(-.06) + np.sin(a) * rx), y + 0 * a, z + np.cos(a) * rz * np.where(np.cos(a) > 0, .8, 1)], 1) for y, rx, rz, z in H]; X, F_ = grid(R)
        add('heel', X, F_, buv('shoe', np.full(len(X), .012), np.tile(np.linspace(.1, .9, m + 1), len(R))), np.tile(bone, (len(X), 1)), d=lambda c: (c - [S * cx(-.06), 0, -.062]) * [1, 0, 1])
    return P

# ---------- the picture
def raster(D, N_, uv, F):
    """texel -> place and way it looks (nan where nothing is)"""
    Z = np.full((TH, TW, 6), np.nan, np.float32); P2 = uv * [TW, TH] - .5; val = np.c_[D, N_]
    for f in F:
        a = P2[f]; x0, y0 = np.maximum(np.floor(a.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(a.max(0)).astype(int), [TW - 1, TH - 1]); d = (a[1, 0] - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (a[1, 1] - a[0, 1])
        if abs(d) < 1e-9: continue
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]; b1 = ((xx - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (yy - a[0, 1])) / d; b2 = ((a[1, 0] - a[0, 0]) * (yy - a[0, 1]) - (xx - a[0, 0]) * (a[1, 1] - a[0, 1])) / d; b0 = 1 - b1 - b2; k = (b0 > -.02) & (b1 > -.02) & (b2 > -.02); Z[yy[k], xx[k]] = (b0[k][:, None] * val[f[0]] + b1[k][:, None] * val[f[1]] + b2[k][:, None] * val[f[2]])
    return Z
def fill(I, m, blur=2.5):
    """keep I where m, carry its colours outwards elsewhere"""
    i = edt(~m, return_indices=True)[1]; J = I[i[0], i[1]]; S = cv2.GaussianBlur(J, (0, 0), blur * 2); k = np.clip(edt(~m) / 5, 0, 1)[..., None]; return (J * (1 - k) + S * k).astype(np.float32)
def look(I, u, v): n = len(u); r = lambda x: np.float32(np.resize(x, (n // 1000 + 1, 1000))); return cv2.remap(I, r(u), r(v), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(-1, 3)[:n]
er = lambda m, n: cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=n, borderValue=0) > 0

def masks(s, C):
    f, b, h = C[:, :384], C[:, 384:768], C[:434, 768:]; M = {}
    for k, I, m in (('f', f, s.m), ('b', b, s.mb), ('h', h, s.hm)):
        r, g, bl = np.moveaxis(I, -1, 0); L = I.mean(-1); green = m & (g > r * 1.06); skin = m & (r > g * 1.07) & (L > 104) & (r - bl > 14); yy = np.arange(len(I))[:, None]
        if k != 'h': skin &= (yy > 92) & (yy < 600); green &= (yy > 118) & (yy < 604)
        else: skin &= ~((yy < 285) & (r < 0)); green &= yy > 270
        green = cv2.morphologyEx(green.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0; skin &= ~cv2.dilate(green.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2).astype(bool)
        M[k + 'dress'], M[k + 'skin'] = er(green, 2), er(cv2.morphologyEx(skin.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0, dict(f=2, b=4, h=3)[k])
        M[k + 'hair'] = er(m & (L < 112) & (r >= g) & (yy < (130 if k != 'h' else 290)), 1)
    return M

def paint(s, P, src, living, base=None, glow=False):
    """one picture for everything; src: old picture, base: masks of the living one"""
    C = src.astype(np.float32); pics = dict(f=C[:, :384], b=C[:, 384:768], h=C[:434, 768:]); M = base; O = np.zeros((TH, TW, 3), np.float32); O[:434, 768:] = pics['h']; K = {k + q: fill(np.ascontiguousarray(pics[k]), M[k + q]) for k in 'fbh' for q in ('skin', 'dress', 'hair')}; low = lambda k: cv2.GaussianBlur(K[k + 'skin'], (0, 0), 7)
    (fx, fy), (bx, by), (hx, hy) = s.map; bx = bx - [0, 384]; hx = hx - [0, 768]; pv = np.polyval; med = lambda I, m: np.median(I[m], 0)
    if not glow:      # same skin tone in the three drawings
        yy = np.arange(768)[:, None]; tf = med(pics['f'], M['fskin'] & (yy > 122) & (yy < 175)); tb = med(pics['b'], M['bskin'] & (yy > 122) & (yy < 205)); th = med(pics['h'], M['hskin'] & (np.arange(434)[:, None] > 300)); K['bskin'] = K['bskin'] * (1 + (tf / tb - 1) * .8); K['hskin'] = K['hskin'] * (1 + (tf / th - 1) * .5); K['fskin'] = K['fskin'] * (1 + (th / tf - 1) * .5)
        s.skin = (tf + th) / 2; df, db = med(pics['f'], M['fdress'] & (yy > 230)), med(pics['b'], M['bdress'] & (yy > 230)); K['bdress'] = K['bdress'] * (1 + (df / db - 1) * .7); satin = (df + db * (1 + (df / db - 1) * .7)) / 2; hue = med(pics['h'], M['hhair']); s.hue = hue
    yy, xx = np.mgrid[0:434, 0:384]; side = np.abs(xx - pv(hx, 0)) / hx[0]; low_ = sm(1.60, 1.575, (yy - hy[1]) / hy[0]) * sm(.034, .040, side); m = M['hskin'] & ((side < .050) | (yy < 200)); dk = cv2.dilate(np.float32(~M['hskin']), np.ones((5, 5))); k = cv2.GaussianBlur(np.float32(low_ * np.maximum(dk, sm(.042, .066, side))), (0, 0), 2.)[..., None]; O[:434, 768:] = O[:434, 768:] * (1 - k) + cv2.GaussianBlur(fill(np.ascontiguousarray(pics['h']), m), (0, 0), 3) * k * .45 + (0 if glow else s.skin * [.96, .90, .86]) * .55 * k * (1 - .10 * sm(.06, .085, side))[..., None]
    Lf, Lb = low('f'), low('b'); done = np.zeros((TH, TW), bool)
    for kinds in (('gown',), ('armF', 'armB', 'chest', 'nape'), ('strap',), ('hair',), ('leg',), ('foot',), ('shoe',), ('sole',)):
        for V, F, N, UV, W, kind in P:
            if kind not in kinds or (kind[:3] == 'arm' and False): continue
            Dp = V.copy(); wa = W[:, ARM].sum(1)
            if kind in ('armF', 'armB', 'chest', 'nape'): Dp[:, :2] = s.draw(V, wa)
            if kind[:3] == 'arm': k = (V[F].mean(1)[:, 0] > 0); F = F[k]
            Z = raster(Dp, N, UV, F); ok = np.isfinite(Z[..., 0]) & ~done; 
            if kind == 'gown' or kind == 'hair': x, y, w, h = B[kind]; reg = np.zeros_like(ok); reg[y:y + h, x:x + w] = 1; ok &= reg
            i = np.flatnonzero(ok); X, Y, zz, nx, ny, nz = Z.reshape(-1, 6)[i].T; v_, u_ = np.divmod(i, TW); wf = sm(-.38, .38, nz)[:, None]
            if kind in ('armF', 'armB', 'chest', 'nape'):
                Xm = np.where(X < 0, X + (np.abs(X) - X) * sm(.10, .14, np.abs(X)), X); cf = look(K['fskin'], pv(fx, Xm), pv(fy, Y)); ch = look(K['hskin'], pv(hx, X), pv(hy, Y)); k = (sm(1.385, 1.415, Y) * sm(.125, .095, np.abs(X)))[:, None]; cb = look(K['bskin'], pv(bx, Xm), pv(by, Y)); col = (cf * (1 - k) + ch * k) * wf + cb * (1 - wf); ch = look(O[:434, 768:].copy(), pv(hx, X), pv(hy, Y)); k = (sm(1.452, 1.462, Y) * sm(-.95, -.6, nz) * sm(.115, .095, np.abs(X)))[:, None] * (kind[:3] != 'arm'); col = col * (1 - k) + ch * k; k = (sm(.45, .85, np.abs(nx)) * (.92 if kind[:3] == 'arm' else .5) * sm(.80, .90, Y) * sm(1.46, 1.44, Y))[:, None]; col = col * (1 - k) + (look(Lf, pv(fx, Xm), pv(fy, Y)) + look(Lb, pv(bx, Xm), pv(by, Y))) / 2 * k
                if not glow: col = col * (1 - .16 * sm(1.46, 1.485, Y) * sm(-.45, -.9, ny))[:, None]
            elif kind == 'gown':
                g = np.interp(Y, s.ys, s.hw); lim = .90 * g; q = np.clip(X, -lim, lim); cf, cb = look(K['fdress'], pv(fx, q), pv(fy, Y)), look(K['bdress'], pv(bx, q), pv(by, Y)); col = cf * wf + cb * (1 - wf)
                if not glow:
                    a = np.arctan2(X, zz - s.zc(Y)); side = (sm(.62, .93, np.abs(nx)) * sm(1.30, 1.22, Y))[:, None]; L = satin * (1.0 + .24 * np.sin(9 * a + 1.9 + .5 * np.sin(5 * Y)) * sm(.85, .4, Y) + .14 * np.sin(14 * a + 3.1) * sm(.9, .5, Y) + .10 * np.sin(5 * a + 7 * Y))[:, None]
                    if not living: L = L * (.62 + .38 * col.mean(-1, keepdims=True) / satin.mean())
                    col = col * (1 - .72 * side) + L * .72 * side; e = s.edge(a) - Y; lace = sm(.013, .009, e) ; col = col * (1 - .30 * lace * (.6 + .4 * np.sin(a * 190)))[:, None]; col = col * (1 - .16 * sm(.0045, .002, np.abs(Y - s.p['hem'] - .012)))[:, None]; col = col * (1 + .025 * noise(5, .7, (TH, TW)).ravel()[i])[:, None]
            elif kind == 'strap':
                cf, cb = look(K['fdress'], pv(fx, np.sign(X) * .135), pv(fy, np.minimum(Y, 1.42))), look(K['bdress'], pv(bx, np.sign(X) * .13), pv(by, np.minimum(Y, 1.40))); col = (cf * wf + cb * (1 - wf)); x, y, w, h = B['strap']; t = (u_ - x) / w; v = (v_ - y) / h
                if not glow: bead = np.sin(v * 95 + 5 * np.sin(t * 9)) * np.sin(t * 21); col = satin * .84 * .5 + col * .5; col = col * (1 + .22 * bead - .28 * (np.abs(t - .5) > .40) + .30 * (np.abs(np.abs(t - .5) - .33) < .03))[:, None]
            elif kind == 'hair' and glow: col = np.zeros((len(i), 3))
            elif kind == 'hair':
                x, y, w, h = B['hair']; a = (u_ - x - 2) / (w - 4) * 2 * PI - PI; t = (v_ - y - 2) / (h - 4); ph = s.phase(a, Y); wave = sm(1.665, 1.60, Y); 
                sh = np.round(u_ + wave * 3.5 * np.cos(ph) + 0 * t).astype(int); st = noise(11, (26, .75), (TH, TW)); st2 = noise(12, (40, 2.4), (TH, TW)); q = st[v_, np.clip(sh, 0, TW - 1)] * .13 + st2[v_, np.clip(sh, 0, TW - 1)] * .15; lum = 1.0 + q + .20 * np.sin(ph + 1.0) * wave - .16 * sm(.86, 1., t) - .20 * wave * sm(.5, -1, np.sin(ph + .6)) + .22 * np.exp(-((Y - 1.668) / .016) ** 2) * (1 + q)
                pr = hue * [.97, 1, 1.03] * np.maximum(lum, .25)[:, None]; pr = pr * (1 + np.array([.05, .0, -.05]) * sm(1, 1.5, lum)[:, None]); m = pics['h'][..., 0] * 0; ch = look(K['hhair'], pv(hx, X * .97), pv(hy, Y - .012 * sm(1.66, 1.722, Y))); kf = (sm(.28, .62, nz))[:, None] * .92; cb = look(K['bhair'], pv(bx, X * .93), pv(by, Y)); cb = cb * (hue / med(pics['b'], M['bhair'])).mean() * (1 + .8 * q)[:, None]; kb = (.55 * sm(-.35, -.8, nz))[:, None]
                col = pr * (1 - kf) * (1 - kb) + ch * kf + cb * kb
                if not living: n = noise(13, 5, (TH, TW))[v_, u_]; col = col * (1 - .25 * sm(.3, 1.5, n))[:, None]
            elif kind in ('leg', 'foot'):
                col = np.zeros((len(i), 3)) + (0 if glow else s.skin * [.93, .88, .86])
                if not glow: col = col * (1 - .20 * sm(.17, .26, Y) - .10 * np.abs(nx))[:, None]; col = col if living else col * (1 - .35 * sm(.2, 1.4, noise(17, 5, (TH, TW))[v_, u_]))[:, None]
            else:
                col = np.zeros((len(i), 3)); x, y, w, h = B[kind]; u, v = (u_ - x) / w, (v_ - y) / h
                if not glow and kind == 'shoe':
                    c = np.array(s.p['shoe'], float); n = noise(21, 1.5, (TH, TW))[v_, u_]; pat = sm(.2, .9, np.abs(n)) * sm(.05, .12, u); col = c * (.84 + .26 * pat + .06 * noise(22, .8, (TH, TW))[v_, u_])[:, None] * (1 + .5 * np.exp(-((v - .5) / .16) ** 2) * sm(.7, .85, u))[:, None]; col[u < .05] = c * .66; col *= (1 - .45 * ((v < .045) | (v > .955)))[:, None]
                    if not living: q = sm(.1, 1.3, noise(23, 6, (TH, TW))[v_, u_])[:, None] * .6; col = col * .8 * (1 - q) + np.array([50, 43, 32.]) * q
                elif not glow: col = np.tile([34., 27, 21], (len(i), 1)) * (1 + .4 * (v < .2))[:, None]
            O.reshape(-1, 3)[i] = col; done.reshape(-1)[i] = 1
    # spread every block over its own margin
    for k, (x, y, w, h) in B.items():
        d = done[y:y + h, x:x + w]
        if d.any(): j = edt(~d, return_indices=True)[1]; O[y:y + h, x:x + w] = O[y:y + h, x:x + w][j[0], j[1]]
    return np.clip(O, 0, 255)

if __name__ == '__main__':
    jpg = lambda f: cv2.imdecode(np.frombuffer(crew.git(crew.DIR + 'tex/' + f), np.uint8), 1)[..., ::-1].astype(np.float32); D = f'{crew.LIB}/{crew.DIR}'; crew.SHEET = cv2.imread(crew.LIB + '/docs/refs/cruise/guests.jpg')[..., ::-1].astype(np.float32)
    for name in sys.argv[1:] or list(G):
        s = Lady(name); parts = {k: build(s, k) for k in LOD}; C = jpg(name + '_c.jpg'); M = masks(s, C); T = f'{D}tex/{name}'; wr = lambda f, I, q=88: cv2.imwrite(f, np.uint8(I)[..., ::-1], [1, q])
        Pn = parts['']; wr(T + '_c.jpg', paint(s, Pn, C, True, M)); wr(T + '_zombie_c.jpg', paint(s, Pn, jpg(name + '_zombie_c.jpg'), False, M)); E = cv2.resize(jpg(name + '_zombie_e.jpg'), (TW, TH), interpolation=cv2.INTER_CUBIC); wr(T + '_zombie_e.jpg', np.clip(cv2.resize(np.float32(paint(s, Pn, E, False, M, True)), (TW // 3, TH // 3), interpolation=cv2.INTER_AREA), 0, 255), 85)
        for suf, P in parts.items():
            off, out = 0, [[], [], [], [], []]
            for V, F, N, UV, W, _ in P:
                u, i = np.unique(F, return_inverse=True)
                for l, x in zip(out, (V[u], i.reshape(-1, 3) + off, N[u], UV[u], W[u])): l.append(x)
                off += len(u)
            V, F, N, UV, W = map(np.concatenate, out); N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9); N[np.abs(N).sum(1) < .5] = [0, 1, 0]; O = f'{D}characters/{name}'; crew.save(O + suf + '.glb', name + suf, V, F, N, UV, W)
            if not suf: crew.save(O + '_zombie.glb', name + '_zombie', V, F, N, UV, W)
            v0 = crew.read(name + suf)[1]; print(name + suf, len(F), 'tris', len(V), 'verts', os.path.getsize(O + suf + '.glb') // 1024, 'KB', 'box', V.min(0).round(3), V.max(0).round(3), 'was', v0.min(0).round(3), v0.max(0).round(3), {k: sum(len(x[1]) for x in P if x[5] == k) for k in dict.fromkeys(x[5] for x in P)}, flush=True)
