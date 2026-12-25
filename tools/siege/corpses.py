"""The fallen (corpse_<pose>_t<team>, 15 files): the realistic soldier laid down limp, skirt draped by a small cloth solver, cut to at most 700 triangles.
Source: styles/three-kingdoms/realistic/characters/army_armor.glb and army_cloth.glb (MakeHuman CC0 body, own gear). Needs numpy, scipy, opencv, bpy.
python3 tools/siege/corpses.py [out folder] [pose ...]     Frame: body along y (feet at 0), ground is the lowest z, as the game expects (A373C)."""
import json, os, struct, sys
import where
import numpy as np, cv2
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..'); SRC = os.path.join(ROOT, 'styles/three-kingdoms/realistic/characters/')
ROBE = ['#4d678c', '#8a3a2c', '#cdbf9c']                       # Wei, Shu (same as the living, build_army.py); civilians: undyed hemp
GAME_BOX = {0: ((-.322, 0, -.143), (.332, 1.778, .233)), 1: ((-.165, .02, -.311), (.426, 1.778, .354)), 2: ((-.503, .01, -.188), (.456, 1.778, .144)),
            3: ((-.444, 0, -.199), (.356, 2.013, .38)), 4: ((-.356, 0, -.199), (.444, 2.013, .38))} # outer boxes of the shapes the game draws itself
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
unit3 = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def rot(axis, deg):
    a, t = unit(axis), np.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
def aim(a, b):
    a, b = unit(a), unit(b); c = np.cross(a, b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-8 else rot(c, np.degrees(np.arctan2(s, a @ b)))
disp = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
linear = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def vnorm(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)

# ---------- the living soldier, split into parts ----------
class Man:
    def __init__(s, civ):
        b = open(SRC + ('army_cloth.glb' if civ else 'army_armor.glb'), 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]
        def acc(i):
            a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}[a['componentType']]; c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
            o = v.get('byteOffset', 0) + a.get('byteOffset', 0); z = np.dtype(t).itemsize; st = v.get('byteStride', z * c)
            return np.array(np.ndarray((a['count'], c), t, B, o, (st, z)))
        s.civ = civ; sk = j['skins'][0]; s.bones = [j['nodes'][k]['name'] for k in sk['joints']]; s.J = {}; s.par = {}
        for nme, m in zip(s.bones, acc(sk['inverseBindMatrices'])): s.J[nme] = -m[12:15].astype(float)
        for k in sk['joints']:
            for c in j['nodes'][k].get('children', []): s.par[j['nodes'][c]['name']] = j['nodes'][k]['name']
        tex = {'gear': cv2.GaussianBlur(cv2.imread(SRC + 'tex/gear_base.jpg')[..., ::-1], (0, 0), 5) / 255, 'skin': cv2.GaussianBlur(cv2.imread(SRC + 'tex/skin_base.jpg')[..., ::-1], (0, 0), 2.2) / 255}
        s.parts = {}
        for m in j['meshes'][:3]:
            q = m['primitives'][0]; a = {k: acc(i) for k, i in q['attributes'].items()}; F = acc(q['indices']).reshape(-1, 3).astype(int); P = a['POSITION'].astype(float); U = a['TEXCOORD_0'] / 65535
            T = tex['skin' if m['name'] == 'Skin' else 'gear']; h, w = T.shape[:2]; C = disp(a['COLOR_0'][:, :3] / 65535) * T[np.clip((U[:, 1] * h).astype(int), 0, h - 1), np.clip((U[:, 0] * w).astype(int), 0, w - 1)]
            W = np.zeros((len(P), len(s.bones)))
            for k in range(4): np.add.at(W, (np.arange(len(P)), a['JOINTS_0'][:, k]), a['WEIGHTS_0'][:, k] / 255)
            W /= W.sum(1, keepdims=True); _, inv = np.unique(np.round(P, 4), axis=0, return_inverse=True); g = inv.reshape(-1)[F]; nv = g.max() + 1
            _, l = connected_components(coo_matrix((np.ones(2 * len(F)), (np.r_[g[:, 0], g[:, 1]], np.r_[g[:, 1], g[:, 2]])), (nv, nv)), False); lf = l[g[:, 0]]
            for c in np.unique(lf):
                f = F[lf == c]; i, r = np.unique(f, return_inverse=True); lo, hi = P[i].min(0), P[i].max(0); dom = s.bones[W[i].sum(0).argmax()]; k = s.name(m['name'], lo, hi, dom)
                if k: s.parts.setdefault(k, []).append(dict(V=P[i], F=r.reshape(-1, 3), N=a['NORMAL'][i].astype(float), C=C[i], W=W[i], cloth=np.full(len(i), m['name'] == 'Cloth')))
        for k, L in s.parts.items():
            o = 0
            for x in L: x['F'] = x['F'] + o; o += len(x['V'])
            s.parts[k] = {q: np.concatenate([x[q] for x in L]) for q in L[0]}
    def name(s, mesh, lo, hi, dom):
        sd = 'R' if lo[0] + hi[0] > 0 else 'L'; wide = lo[0] < 0 < hi[0]
        if mesh == 'Skin': return 'face' if wide else 'hand' + sd if hi[1] < 1.2 else None
        if mesh == 'Cloth' and not wide: return 'arm' + sd
        if mesh == 'Cloth': return 'skirt' if lo[1] < .6 else 'torso'
        if dom.startswith(('UpperArm', 'Forearm', 'Grip')): return None                # cuffs
        if hi[1] < .1: return 'shoe' + sd
        if hi[1] < .7: return 'leg' + sd if hi[1] - lo[1] > .1 else None               # garters are too thin to show
        if lo[1] > 1.48 and hi[1] - lo[1] < .2: return 'helmet'
        if s.civ: return 'belt' if lo[1] < 1.0 else None
        if hi[1] > 1.43: return None                                                  # collar, lapels
        if hi[1] - lo[1] < .1 and lo[1] < 1.0 and lo[1] > .7: return 'belt' if hi[1] - lo[1] < .065 and lo[1] > .97 else 'tasset'
        return 'cuirass' if hi[1] - lo[1] < .1 and lo[1] > .99 else None
    def ring(s, keys, y, th, off=0, cz=.02):
        """outermost points of some parts at height y, one per angle (0 = front)"""
        V = np.concatenate([s.parts[k]['V'][s.parts[k]['F']] for k in keys]); o = np.array([0, y, cz]); D = np.stack([np.sin(th), 0 * th, np.cos(th)], 1); r = np.full(len(th), np.nan)
        T = V[(V[:, :, 1].min(1) <= y) & (V[:, :, 1].max(1) >= y)]; e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
        for i, d in enumerate(D):
            p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-12; det = np.where(ok, det, 1); q = o - T[:, 0]; u = (q * p).sum(1) / det; c = np.cross(q, e1); v = (c @ d) / det; t = (e2 * c).sum(1) / det
            h = t[ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > .03)]; r[i] = h.max() if len(h) else np.nan
        ok = ~np.isnan(r); r = np.interp(th, np.r_[th[ok] - 2 * np.pi, th[ok], th[ok] + 2 * np.pi], np.tile(r[ok], 3)); return o + D * (r + off)[:, None]

# ---------- posing ----------
class Pose:
    """turn: whole body; R: local turns of Chest and Head; arms and legs are aimed at points given in the lying frame (x across, y along the body, z up from the ground)"""
    def __init__(p, man, roll, chest, head, arms, legs, feet, hands, lift=0.):
        p.m, J = man, man.J; B = rot((0, 1, 0), roll); p.R = {'Root': B}; p.P = {'Root': J['Root'] + [0, 0, lift]}; d = lambda b: J[b] - J[man.par[b]]
        def put(b, R): q = man.par[b]; p.P[b] = p.P[q] + p.R[q] @ d(b); p.R[b] = R
        put('Chest', chest @ B); put('Head', head @ p.R['Chest'])
        for sd in 'LR':
            for a, b, c, t in (('UpperArm.', 'Forearm.', 'Grip.', arms[sd]), ('Thigh.', 'Shin.', 'Foot.', legs[sd])):
                par = p.R[man.par[a + sd]]; put(a + sd, par); r = d(b + sd); U = aim(par @ r, np.array(t[0]) - p.P[a + sd]) @ par; tw = t[2] if len(t) > 2 else 0
                p.R[a + sd] = U = rot(U @ r, tw) @ U; put(b + sd, U); r = d(c + sd); L = aim(U @ r, np.array(t[1]) - p.P[b + sd]) @ U; p.R[b + sd] = L; put(c + sd, L)
            p.R['Foot.' + sd] = feet[sd] @ p.R['Shin.' + sd] if feet[sd].shape == (3, 3) else p.R['Shin.' + sd]; p.R['Grip.' + sd] = hands[sd] @ p.R['Forearm.' + sd]
    def __call__(p, V, W, N=None):
        out, nn = np.zeros_like(V), np.zeros_like(V)
        for i, b in enumerate(p.m.bones):
            out += W[:, i:i + 1] * ((V - p.m.J[b]) @ p.R[b].T + p.P[b])
            if N is not None: nn += W[:, i:i + 1] * (N @ p.R[b].T)
        return out if N is None else (out, nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9))

def settle(V, g, soft=.03):
    """nothing goes under the ground: what would sink is pressed flat, a little rounded"""
    d = V[:, 2] - g; V = V.copy(); V[:, 2] = g + np.where(d > soft, d, soft * np.exp(np.clip((d - soft) / soft, -4, 0))) - soft * np.exp(-4) ; return V

def drape(P0, X, caps, g, wind, it=260):
    """ring cloth, first row pinned: keeps its lengths, falls on the legs and the ground"""
    r, n = P0.shape[:2]; i = np.arange(r * n).reshape(r, n); E = [(i[:-1], i[1:]), (i, np.roll(i, -1, 1)), (i[:-1], np.roll(i, -1, 1)[1:]), (np.roll(i, -1, 1)[:-1], i[1:]), (i[:-2], i[2:]), (i, np.roll(i, -2, 1))]
    A, B = [np.concatenate([e[k].ravel() for e in E]) for k in (0, 1)]; stiff = np.concatenate([np.full(e[0].size, w) for e, w in zip(E, (1, 1, .6, .6, .25, .12))])
    Q = P0.reshape(-1, 3); L = np.linalg.norm(Q[A] - Q[B], axis=1); X = X.reshape(-1, 3).copy(); old = X.copy(); pin = np.arange(len(X)) < n; X0 = X.copy(); cnt = np.bincount(np.r_[A, B], minlength=len(X))[:, None] / 2.2
    for s in range(it):
        v = (X - old) * .90; old = X.copy(); X = X + v + np.array([wind[0], wind[1], -.0011 + wind[2]]); X[pin] = X0[pin]
        for _ in range(14):
            d = X[B] - X[A]; l = np.linalg.norm(d, axis=1); c = (d * ((l - L) / np.maximum(l, 1e-9) * .5 * stiff)[:, None]); D = np.zeros_like(X); np.add.at(D, A, c); np.add.at(D, B, -c); X += D / cnt * 1.6; X[pin] = X0[pin]
        for a, b, ra, rb in caps:
            u = b - a; t = np.clip((X - a) @ u / (u @ u), 0, 1); q = a + t[:, None] * u; w = X - q; h = np.linalg.norm(w, axis=1); R = ra + (rb - ra) * t; k = (h < R) & ~pin; X[k] = q[k] + w[k] * (R / np.maximum(h, 1e-6))[k][:, None]; old[k] = X[k] + (old[k] - X[k]) * .3
        k = X[:, 2] < g + .004; X[k, 2] = g + .004; old[k] = X[k]
    return X.reshape(r, n, 3)

# ---------- cutting down ----------
def dec(M, n):
    """collapse to n triangles; colour and normal come from the full model"""
    import bpy
    P, F = M['V'], M['F']; _, i, inv = np.unique(np.round(P, 4), axis=0, return_index=True, return_inverse=True); f = inv.reshape(-1)[F]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('h'); me.from_pydata(P[i].tolist(), [], f.tolist()); ob = bpy.data.objects.new('h', me); bpy.context.scene.collection.objects.link(ob)
    d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, n / len(f)); d.use_collapse_triangulate = True; e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    V = np.array([v.co for v in e.vertices]); T = np.array([t.vertices[:] for t in e.loop_triangles]); dd, j = cKDTree(P).query(V, 12); w = 1 / (dd + .004) ** 2; w /= w.sum(1, keepdims=True); nn = vnorm(V, T); near = (M['N'][j] * w[..., None]).sum(1)
    a = nn * .6 + near * .4 if True else nn; fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); flip = (fn * near[T].sum(1)).sum(1).sum() < 0
    if flip: T = T[:, ::-1]; a = near * .4 - nn * .6
    return dict(V=V, F=T, N=a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9), C=(M['C'][j] * w[..., None]).sum(1))
def tube(P, C, out, close=True, nrm=None):
    """ring grid rows x columns; out: a point inside each row, to know which side faces out"""
    r, n = P.shape[:2]; i = np.arange(r * n).reshape(r, n); a, b, c, d = i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]
    F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)]); V = P.reshape(-1, 3); N = vnorm(V, F); s = (N * (V - np.repeat(out, n, 0))).sum()
    if s < 0: F, N = F[:, ::-1], -N
    C = np.asarray(C, float); return dict(V=V, F=F, N=N, C=np.repeat(C, n, 0) if C.ndim == 2 else C.reshape(-1, 3))

def limb(path, rows, cols, z=(0, 0, 1)):
    """rings round a bent limb; path: joints; rows: (place along the path: 0 = first joint, 1 = second ..., radius). At a joint the ring leans halfway, so the bend stays round"""
    p = np.array(path, float); d = unit3(np.diff(p, axis=0)); O, P, a = [], [], np.arange(cols) * 2 * np.pi / cols
    for t, r in rows:
        k = min(int(t), len(d) - 1); f = t - k; o = p[k] + (p[k + 1] - p[k]) * f; w = d[k]
        if k and f < .25: w = d[k - 1] * (.5 - 2 * f) + d[k] * (.5 + 2 * f)
        if k + 1 < len(d) and f > .75: w = d[k] * (2.5 - 2 * f) + d[k + 1] * (2 * f - 1.5)
        w = unit(w); u = np.array(z, float); u = unit(u - (u @ w) * w + 1e-6); v = np.cross(w, u); O.append(o); P.append(o + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v))
    return np.array(P), np.array(O)
def plates(P, out, C, seed, edge=(.75, 1.18), side=.11, vary=.09):
    """a row of plates out of two rings: every quad has its own four corners, dark where it goes under the row above, light at the free edge, so plates read as plates (kept soft: the game shows vertex colours with more contrast than a viewer does) with no extra triangle"""
    n = P.shape[1]; q = np.random.default_rng(seed).uniform(1 - vary, 1 + vary, n); V, F, K = [], [], []; i = np.arange(n); j = (i + 1) % n
    V = np.stack([P[0][i], P[0][j], P[1][i], P[1][j]], 1).reshape(-1, 3); f = np.stack([i * 4, i * 4 + 2, i * 4 + 3, i * 4, i * 4 + 3, i * 4 + 1], 1).reshape(-1, 3)
    c = np.outer(q, [edge[0] * (1 - side), edge[0] * (1 + side), edge[1] * (1 - side), edge[1] * (1 + side)]).reshape(-1)[:, None] * C
    t = tube(P, np.ones((2, 3)), out); N = t['N'].reshape(2, n, 3); w = unit(out[1] - out[0]); N = unit3(N - (N @ w)[..., None] * w * .75); N = np.stack([N[0][i], N[0][j], N[1][i], N[1][j]], 1); m = unit3(N.mean(1))[:, None]; N = unit3(N * .5 + m * .5).reshape(-1, 3)
    fn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]); f = f if (fn * N[f[:, 0]]).sum() > 0 else f[:, ::-1]; return dict(V=V, F=f, N=N, C=c)
def cap(R, tip, up, C):
    """close a ring with a fan"""
    n = len(R); V = np.r_[R, [tip]]; f = np.array([[i, (i + 1) % n, n] for i in range(n)]); fn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]).sum(0); f = f if fn @ up > 0 else f[:, ::-1]
    return dict(V=V, F=f, N=unit3(np.r_[unit3(R - R.mean(0)) + up, [up]]), C=np.tile(C, (n + 1, 1)))

DYE = dict(shoe=(.33, .27, .21)); TROU = np.array([.52, .455, .35])          # the source comes nearly white, to be dyed: boots, trousers
def seen(V, F, most=700, rays=160):
    """keep the triangles that show from above the ground, more than a sliver of them; only fronts hide what is behind them, as in the game"""
    k = np.arange(rays) + .5; z = 1 - k / rays * .95; a = k * 2.399963; D = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)
    T = V[F]; e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; n = np.cross(e1, e2); B = np.array([[1, 1, 1], [8, 1, 1], [1, 8, 1], [1, 1, 8], [5, 5, 1], [1, 5, 5], [5, 1, 5]], float); B /= B.sum(1, keepdims=True)
    S = np.einsum('bk,fkc->fbc', B, T); ok = np.zeros(len(F), int); nu = unit3(n)
    for d in D:
        i = np.where((ok < 90) & (nu @ d > .18))[0]; h = np.where(n @ d > 1e-9)[0]
        if not len(i): continue
        det = n[h] @ d; q = S[i].reshape(-1, 1, 3) - T[h, 0]; t = -(q * n[h]).sum(-1) / det; c = np.cross(q, d); u = -(c * e2[h]).sum(-1) / det; v = (c * e1[h]).sum(-1) / det
        ok[i] += (~((t > 1e-4) & (u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6)).any(1).reshape(len(i), -1)).sum(1)
    return F[ok >= max(8, np.sort(ok)[::-1][min(most, len(F)) - 1] + (len(F) > most))]
def fallen(man, team, pose, g, wind=(0, 0, 0), dirt=.25):
    robe, civ, parts, pts = hexc(ROBE[team]), man.civ, [], man.parts; Pj, Rj = pose.P, pose.R; bud = dict(face=80, shoe=24) if civ else dict(face=66, shoe=20)
    body = [q for q in pts if q not in ('armL', 'armR', 'handL', 'handR')]; bt = {k: np.concatenate([pts[q][k] for q in body]) for k in 'VW'}; btree = cKDTree(bt['V'])
    def wts(V): dd, j = btree.query(V, 6); w = 1 / (dd + .01); w /= w.sum(1, keepdims=True); return (bt['W'][j] * w[..., None]).sum(1)
    for k, n in bud.items():
        for q in ([k] if k in pts else [k + 'L', k + 'R']):
            M = pts[q]; F = M['F']
            if k == 'face': F = F[M['V'][F][:, :, 1].min(1) < 1.655]                             # the scalp is under the helmet or the hair
            i, r = np.unique(F, return_inverse=True); V, N = pose(M['V'][i], M['W'][i], M['N'][i]); C = M['C'][i].copy()
            if k in DYE: C = np.array(DYE[k]) * np.clip(C.mean(1) / np.median(C), .6, 1.5)[:, None] ** .5
            parts.append(dec(dict(V=settle(V, g), F=r.reshape(-1, 3), N=N, C=C), n))
    I0, BELT = np.array([.285, .28, .275]) * 1.12, hexc('#5b3b26'); SKIN = np.median(pts['face']['C'], 0); clean = lambda P: settle(P.reshape(-1, 3), g).reshape(P.shape)
    dye = .74 if civ else .82; sleeve = robe * dye * 1.05
    def rings(rows, cols, C, arc=None, turn=0.):
        """rows of (parts, height, extra radius, middle z) measured on the standing man, then posed"""
        a = np.arange(cols) * 2 * np.pi / cols + turn if arc is None else np.radians(np.linspace(*arc, cols)); P = np.array([man.ring(k, y, a, o, z) for k, y, o, z in rows]); mid = np.array([[0, y, z] for _, y, _, z in rows])
        q = P.reshape(-1, 3); V = settle(pose(q, wts(q)), g).reshape(P.shape); t = tube(V, C, settle(pose(mid, wts(mid)), g)); return t if arc is None else dict(t, F=t['F'][np.ptp(t['F'] % cols, axis=1) <= 1])
    # arms and legs: rings round the bones, so sleeve ends and trouser legs have clean edges
    for i, sd in enumerate('LR'):
        A, B, C = [Pj[b + sd] for b in ('Thigh.', 'Shin.', 'Foot.')]; p = [A, B, C]
        P, O = limb(p, [(.62, .070), (.98, .064), (1.13, .063)], 6); parts.append(tube(clean(P), np.array([TROU * 1.08, TROU * 1.12, TROU * .8]), O))
        w = [(1.10, .064), (1.36, .066), (1.64, .056), (1.98, .043)]                              # leg wraps: three turns; only the shade changes, no gap to see through
        for k in range(3): P, O = limb(p, [w[k], w[k + 1]], 6); parts.append(tube(clean(P), np.array([TROU * .84, TROU * 1.10]), O))
        A, B, C = [Pj[b + sd] for b in ('UpperArm.', 'Forearm.', 'Grip.')]; p = [A, B, C]; dn = unit(C - B)
        P, O = limb(p, [(-.06, .050), (.30, .063), (.98, .053), (1.93, .058)], 6); P = clean(P); parts.append(tube(P, np.array([sleeve, sleeve * 1.05, sleeve, sleeve * .95]), O))
        parts.append(cap(P[-1], P[-1].mean(0) - dn * .025, dn, sleeve * .35))                      # the dark inside of the sleeve
        if not civ:
            for k, (u, v) in enumerate((((-.20, .026), (.24, .077)), ((.20, .071), (.52, .076)))): P, O = limb(p, [u, v], 6); parts.append(plates(clean(P), O, I0, 40 + i * 2 + k))
        # the hand: open, limp, back of the hand up
        h = unit(dn * .6 + unit(Rj['Grip.' + sd] @ man.J['Grip.' + sd] - Rj['Grip.' + sd] @ man.J['Forearm.' + sd]) * .4); up = np.array([0, 0, 1.]); up = unit(up - (up @ h) * h); e = np.cross(h, up); o = C - dn * .040; a = np.radians([0, 60, 120, 180, 240, 300])
        lay = lambda x, wd, th, dz: o + h * x + up * dz + np.cos(a)[:, None] * e * wd + np.sin(a)[:, None] * up * th
        P = clean(np.array([lay(0, .027, .021, 0), lay(.108, .043, .017, .004), lay(.196, .027, .010, -.016)])); parts.append(tube(P, np.array([SKIN * .8, SKIN * 1.05, SKIN * .92]), P.mean(1))); parts.append(cap(P[-1], P[-1].mean(0) + h * .012, h, SKIN * .85))
        t = e * (1 if (e @ (Pj['Chest'] - C)) > 0 else -1); T = clean(np.array([o + h * .042 + t * .026, o + h * .090 + t * .040, o + h * .118 + t * .071 - up * .010, o + h * .075 + t * .034 + up * .014])); f = np.array([[0, 2, 3], [3, 2, 1], [0, 1, 2]]); m = T.mean(0)
        fn = np.cross(T[f[:, 1]] - T[f[:, 0]], T[f[:, 2]] - T[f[:, 0]]); f = np.where(((fn * (T[f].mean(1) - m)).sum(1) > 0)[:, None], f, f[:, ::-1]); parts.append(dict(V=T, F=f, N=unit3(T - m + up * .02), C=np.tile(SKIN * .95, (4, 1))))
    # shoulders of the robe up to the collar
    b = robe * dye
    parts.append(rings([(['torso'], y, .004, z) for y, z in ((1.345, .0), (1.41, -.005), (1.45, .0))], 10, [b * .9, b * 1.08, b * .95]))
    k = parts[-1]; q = k['V'][-10:]; up = unit(q.mean(0) - k['V'][:10].mean(0)); parts.append(cap(q, q.mean(0) + up * .012, up, b * .6))     # no hole round the neck
    h, hup = ['helmet', 'face'] if civ else ['helmet'], Rj['Head'] @ [0, 1, 0]; sh = lambda P: settle(pose(P.reshape(-1, 3), wts(P.reshape(-1, 3))), g).reshape(P.shape); n = 10
    if civ:                                                                                       # headcloth tied round the brow, knot of hair under it at the back, hair down to the nape
        a = np.arange(n) * 2 * np.pi / n + np.pi / n; HC, HAIR = np.array([.40, .33, .25]), np.array([.17, .13, .10]); R = sh(np.array([man.ring(h, 1.635, a, .008, .035), man.ring(h, 1.665, a, .008, .035), man.ring(h, 1.712, a, .004, .035)])); M = R.mean(1); tip = sh(np.array([[0, 1.750, .035]]))[0]
        parts.append(tube(R[:2], np.array([HC * .62, HC * .72]), M[:2])); parts.append(tube(R[1:], np.array([HC * .95, HC * 1.12]), M[1:])); parts.append(cap(R[2], tip, hup, HC * 1.15))
        a = np.radians(np.linspace(80, 280, 7)); q = sh(np.array([man.ring(h, 1.642, a, .002, .02), man.ring(h, 1.545, a, .001, .01)])); t = tube(q, np.array([HAIR, HAIR * 1.2]), sh(np.array([[0, 1.64, .02], [0, 1.545, .01]]))); parts.append(dict(t, F=t['F'][np.ptp(t['F'] % 7, axis=1) <= 1]))
        a = np.arange(6) * np.pi / 3; k = np.stack([.030 * np.cos(a), 1.700 + .030 * np.sin(a), 0 * a - .050], 1); kn = np.array([k, k * [.9, 1, 1] + [0, .012, -.045]]); q = sh(kn); parts.append(tube(q, np.array([HC * .7, HC]), q.mean(1))); parts.append(cap(q[1], q[1].mean(0) + Rj['Head'] @ [0, .004, -.014], Rj['Head'] @ [0, 0, -1], HC * 1.1))
    else:
        a = np.arange(n) * 2 * np.pi / n + np.pi / n
        R = sh(np.array([man.ring(h, 1.632, a, .014, .04), man.ring(h, 1.652, a, .009, .04), man.ring(h, 1.705, a, .003, .04)])); M = R.mean(1); tip = sh(np.array([[0, 1.752, .042]]))[0]
        parts.append(tube(R[:2], np.array([I0 * .95, I0 * 1.35]), M[:2])); parts.append(plates(np.array([R[2], R[1]]), M[[2, 1]], I0, 7, (1.10, .88), .10)); k = cap(R[2], tip, hup, I0 * 1.25); parts.append(k)
        a = np.radians(np.linspace(78, 282, 7)); lo = man.ring(h, 1.575, a, .004, .01); lw = man.ring(h, 1.505, a, .012, 0)
        for k, (u, v) in enumerate(((man.ring(h, 1.640, a, .002, .02), lo), (lo * [.97, 1, .97] + [0, .008, 0], lw))): # neck guard: two rows of plates
            q = sh(np.array([u, v])); t = plates(q, sh(np.array([[0, 1.64, .02], [0, 1.54, .01]])), I0, 20 + k); parts.append(dict(t, F=t['F'][:-2]))
    P, O = limb([Pj['Chest'] + Rj['Chest'] @ (man.J['Head'] - man.J['Chest'] - [0, .05, 0]), Pj['Head'], Pj['Head'] + Rj['Head'] @ [0, .09, .005]], [(0, .056), (1, .054), (1.98, .050)], 6); parts.append(tube(clean(P), np.array([SKIN * .7, SKIN * .8, SKIN * .8]), O)) # neck
    # features of the face: brows, shut eyes, moustache, small beard
    H = pts['face']; hv = H['V'][H['V'][:, 1] > 1.44]; DK = np.array([.15, .105, .08])
    def patch(x0, x1, y0, y1, c, bow=0, cols=2):
        xs = np.linspace(x0, x1, cols); P = []
        for y in (y1, y0):
            for x in xs: q = hv[(abs(hv[:, 0] - x) < .011) & (abs(hv[:, 1] - y) < .011)]; P.append([x, y - bow * abs(x - (x0 + x1) / 2), (q[:, 2].max() if len(q) else .1) + .005])
        P = np.array(P); m = cols; F = np.array([t for k in range(m - 1) for t in ((k, m + k, m + k + 1), (k, m + k + 1, k + 1))]); V = settle(pose(P, wts(P)), g); N = np.tile(unit(pose.R['Head'] @ [0, .25, .97]), (len(P), 1)); parts.append(dict(V=V, F=F, N=N, C=np.tile(c, (len(P), 1))))
    for x in (-.0335, .0335): patch(x - .016, x + .016, 1.614, 1.620, DK * 1.3); patch(x - .013, x + .013, 1.594, 1.598, DK * 1.6)
    patch(-.027, .027, 1.543, 1.550, DK * 1.7, .25, 3)
    # skirt: one cloth surface; the scale skirt is the same surface a little further out
    n = 24; th = np.arange(n) * 2 * np.pi / n; ys = np.linspace(.985, .50, 11); keys = ['skirt']; P0 = np.array([man.ring(keys, y, th) for y in np.maximum(ys, pts['skirt']['V'][:, 1].min() + .006)]); P0[:, :, 1] = ys[:, None]
    X = pose(P0.reshape(-1, 3), wts(P0.reshape(-1, 3))); X[:, 2] = np.maximum(X[:, 2], g + .004); q = pose.P; mid = (q['Thigh.L'] + q['Thigh.R']) / 2
    up = (q['Chest'] - mid) * .5 + mid; caps = [(q['Thigh.' + s], q['Shin.' + s], .108, .092) for s in 'LR'] + [(q['Shin.' + s], q['Foot.' + s], .084, .060) for s in 'LR'] + [(q['Thigh.L'] * .9 + mid * .1, q['Thigh.R'] * .9 + mid * .1, .105, .105), (mid, up, .11, .11), (mid + [0, 0, .012], (q['Shin.L'] + q['Shin.R']) / 2 * .8 + mid * .2 + [0, 0, .008 if abs(q['Shin.L'][2] - q['Shin.R'][2]) < .08 else -.04], .118, .085)] # the last: cloth hangs across between the legs instead of sinking in
    X = drape(P0, X.reshape(P0.shape), caps, g, wind); ins = X.mean(1); full_ = tube(X, np.ones((len(X), 3)), ins); NX = full_['N'].reshape(X.shape)
    c = np.arange(0, n, 2); base = robe * dye
    fold = np.clip(1 + 7 * ((X - (np.roll(X, 1, 1) + np.roll(X, -1, 1)) / 2) * NX).sum(-1) / .05 * .5, .62, 1.22)          # valleys darker, ridges lighter
    def lay(P): Q = P.copy(); Q[..., 2] = np.maximum(Q[..., 2], g + .001); return Q
    at = lambda y, off, c: (lambda k, f: (X[k] * (1 - f) + X[k + 1] * f) + (NX[k] * (1 - f) + NX[k + 1] * f) * off)(*(lambda t: (min(max(int(t), 0), 9), max(t, 0) - min(max(int(t), 0), 9)))((.985 - y) / .0485))[c]
    trim = base * .72; tuck = lambda A, f=.93: A.mean(0) + (A - A.mean(0)) * f
    if civ:
        t = [(['torso'], 1.355, .004, .0), (['torso'], 1.27, .004, .01), (['torso'], 1.14, .006, .01), (['torso'], 1.02, .010, .01)]; parts.append(rings(t, 11, [b * .92, b * 1.08, b, b * .85]))
        parts.append(rings([(['torso'], 1.050, .016, .02), (['torso'], .992, .010, .02)], 11, [BELT * 1.1, BELT * .8]))
        xs = [(.050, 1.445), (.012, 1.33), (-.045, 1.20), (-.085, 1.08)]; tv = pts['torso']['V']; Q = []                  # the crossed collar: a dark band from the neck to the waist, his left over his right
        for x, y in xs:
            for dx in (-.019, .019): r = tv[(abs(tv[:, 0] - x - dx) < .03) & (abs(tv[:, 1] - y) < .03)]; Q.append([x + dx, y, (r[:, 2].max() if len(r) else .12) + .016])
        Q = np.array(Q); f = np.array([t for k in range(3) for t in ((2 * k, 2 * k + 2, 2 * k + 3), (2 * k, 2 * k + 3, 2 * k + 1))]); V = settle(pose(Q, wts(Q)), g); parts.append(dict(V=V, F=f, N=np.tile(unit(Rj['Chest'] @ [0, .1, 1]), (8, 1)), C=np.tile(b * .5, (8, 1))))
        rows = [0, 4, 7, 9]; k0 = .88
    else:                                                                                         # rows of plates, top to bottom; each row starts inside the one above and sits half a plate further round
        k, rows, k0 = ['cuirass'], [3, 7, 9], 1.05; trunk = np.concatenate([pts[q]['W'] for q in ('cuirass', 'belt')]); tt = cKDTree(np.concatenate([pts[q]['V'] for q in ('cuirass', 'belt')])); n = 11
        put = lambda y, o, k, a: (lambda q: settle(pose(q, trunk[tt.query(q, 5)[1]].mean(1)), g))(man.ring(k, y, a, o)); Y = [1.392, 1.305, 1.215, 1.125, 1.030]
        for i in range(4): a = np.arange(n) * 2 * np.pi / n + (i % 2) * np.pi / n; A, B = put(Y[i] + .010, .014 if i == 0 else .007, k, a), put(Y[i + 1], .015, k, a); A = tuck(A, .96 if i == 0 else 1.); parts.append(plates(lay(np.array([A, B])), np.array([A.mean(0), B.mean(0)]), I0, i))
        a = np.arange(n) * 2 * np.pi / n; A, B = put(1.036, .018, k, a), put(.985, .018, ['belt'], a); B = tuck(np.minimum(B, B.mean(0) + (B - B.mean(0)) * 1.0), .95); L = tuck(A, .86) + unit(B.mean(0) - A.mean(0)) * .004; Q = np.array([L, A, B]); parts.append(tube(lay(Q), np.array([BELT * .8, BELT * 1.25, BELT * .85]), Q.mean(1) * [1, 1, 1] + np.array([1, 0, 0])[:, None] * (B.mean(0) - A.mean(0))))    # with its upper edge, so nothing shows through from the head side
        for i, (u, v, o) in enumerate(((.990, .885, .022), (.892, .775, .029))): q = c + i % 2; A, B = at(u, .015 + i * .005, q), at(v, o, q); A = A if i else tuck(A, .90) + unit(A.mean(0) - B.mean(0)) * .012; parts.append(plates(lay(np.array([A, B])), np.array([A.mean(0), B.mean(0)]), I0, 10 + i))
    if civ: lift = unit(X[0].mean(0) - X[2].mean(0)); X[0] = tuck(X[0], .97) + lift * .035          # up under the belt
    P = X[rows][:, c]; C = base * fold[rows][:, c][..., None] * k0
    if not civ: C[0] *= .55; P[0] = tuck(P[0], .95)                                                                        # the robe comes out from under the scale skirt, in its shade
    parts.append(tube(lay(P), C, ins[rows])); parts.append(tube(lay(X[[9, 10]][:, c]), np.array([trim, trim * 1.15]), ins[[9, 10]]))                    # woven border along the hem
    down = unit(ins[10] - ins[8]); Q = lay(X[10][c]); parts.append(cap(Q, lay(X[8]).mean(0), down, base * .28))     # dark inside of the skirt
    o, F = 0, []
    for x in parts: F.append(x['F'] + o); o += len(x['V'])
    M = {k: np.concatenate([x[k] for x in parts]) for k in 'VNC'}; F = np.concatenate(F)
    M['F'] = seen(M['V'], F)                                                                       # triangles nobody can see go to the rest of him
    h = np.clip((M['V'][:, 2] - g) / .10, 0, 1); M['C'] = M['C'] * (.62 + .38 * h)[:, None]; mud = hexc('#6b5a44') * .75; k = dirt * (1 - h)[:, None]; M['C'] = M['C'] * (1 - k) + mud * k  # dirt and shade where he touches the ground
    return M

def fit(M, box):
    """small stretch so the outer box is the one the game knows"""
    lo, hi = np.array(box[0]), np.array(box[1]); a, b = M['V'].min(0), M['V'].max(0); s = (hi - lo) / (b - a); s = np.where(s > 1, np.maximum(1, s * .962), np.minimum(1, s * 1.038)); M['V'] = (M['V'] - (a + b) / 2) * s + (lo + hi) / 2; M['V'][:, 2] += lo[2] - M['V'][:, 2].min(); n = M['N'] / s; M['N'] = n / np.linalg.norm(n, axis=1, keepdims=True); return s

def save(path, name, M):
    F = M['F']; a = np.linalg.norm(np.cross(M['V'][F[:, 1]] - M['V'][F[:, 0]], M['V'][F[:, 2]] - M['V'][F[:, 0]]), axis=1); F = F[a > 1e-8]; u, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 3)
    B = [M['V'][u].astype('<f4').tobytes(), M['N'][u].astype('<f4').tobytes(), np.clip(linear(np.clip(M['C'][u], 0, 1)), 0, 1).astype('<f4').tobytes(), F.astype('<u2').tobytes()]; views, off = [], 0
    for i, b in enumerate(B): views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), 'target': 34963 if i == 3 else 34962}); B[i] = b + b'\0' * (-len(b) % 4); off += len(B[i])
    V = M['V'][u].astype('<f4'); A = lambda v, **k: {'bufferView': v, 'componentType': 5126, 'count': len(u), 'type': 'VEC3', **k}
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege/corpses.py', 'copyright': 'Body: MakeHuman (CC0 1.0). Gear: own work.'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': name, 'mesh': 0}],
         'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2}, 'indices': 3, 'material': 0, 'mode': 4}]}], 'materials': [{'name': 'Paint', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 1}}],
         'accessors': [A(0, min=V.min(0).tolist(), max=V.max(0).tolist()), A(1), A(2), {'bufferView': 3, 'componentType': 5123, 'count': F.size, 'type': 'SCALAR'}], 'bufferViews': views, 'buffers': [{'byteLength': off}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + off) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', off, b'BIN\0') + b''.join(B))
    return len(F)

# ---------- the five ways to lie; points are in the lying frame, z up ----------
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); I = np.eye(3)
def poses(m):
    g = -.125
    yield dict(g=g, wind=(.0001, 0, 0), pose=Pose(m, 0, rot(X, -3) @ rot(Z, 2), rot(Y, 38) @ rot(X, -14),                                # on the back, one hand on the belly
        dict(L=((-.27, 1.12, -.065), (-.33, .88, -.075), 40), R=((.29, 1.12, -.02), (.10, 1.075, .125), -30)),
        dict(L=((-.16, .49, -.035), (-.20, .075, -.06), -18), R=((.20, .51, .135), (.23, .115, -.055), 28)),
        dict(L=rot(X, 28) @ rot(Y, -30), R=rot(X, 18) @ rot(Y, 34)), dict(L=rot(X, -15), R=rot(Y, -38))))
    g = -.27
    yield dict(g=g, wind=(.0002, 0, 0), pose=Pose(m, 78, rot(Z, 5) @ rot(X, 2), rot(X, 4) @ rot(Z, -14) @ rot(Y, 8),                     # on his right side, knees drawn up
        dict(L=((.02, 1.12, .325), (.17, .985, .13), 0), R=((.22, 1.24, -.215), (.34, 1.02, -.22), 0)),
        dict(L=((.20, .57, .02), (.11, .17, -.12), 0), R=((.10, .48, -.19), (.00, .08, -.215), 0)),
        dict(L=rot(Z, -24), R=rot(Z, -30)), dict(L=rot(X, 25), R=I)))
    g = -.15
    yield dict(g=g, wind=(0, 0, 0), pose=Pose(m, 180, rot(X, 6) @ rot(Z, -3), rot(Y, 62) @ rot(X, -2),                                      # face down, arms thrown out
        dict(L=((.36, 1.23, -.085), (.42, 1.45, -.10), 25), R=((-.33, 1.17, -.085), (-.44, .97, -.10), -25)),
        dict(L=((.17, .49, -.045), (.26, .10, -.05), 24), R=((-.13, .48, -.05), (-.13, .085, -.05), -20)),
        dict(L=rot(X, -52) @ rot(Y, 25), R=rot(X, -52) @ rot(Y, -25)), dict(L=rot(X, -10), R=rot(X, 0))))
    def crawl(k): # k = 1: his left hand is ahead (pose 3); k = -1: mirror (pose 4)
        a, b = ('L', 'R') if k > 0 else ('R', 'L'); s = lambda x, y, z, *t: (np.array([k * x, y, z]),) + t
        return Pose(m, 180, rot(X, 10) @ rot(Z, 4 * k), rot(X, 12) @ rot(Y, 12 * k),
            {a: ((k * .30, 1.55, -.06), (k * .20, 1.80, -.09), 20 * k), b: ((-k * .40, 1.36, -.10), (-k * .30, 1.60, -.11), -25 * k)},
            {a: ((k * .14, .49, -.05), (k * .14, .085, -.05), 10 * k), b: ((-k * .18, .52, -.04), (-k * .16, .30, .32), -10 * k)},
            {a: rot(X, -52), b: rot(X, -40)}, {a: rot(X, -8), b: rot(X, -8)}, lift=0)
    for k in (1, -1): yield dict(g=-.15, wind=(0, 0, 0), pose=crawl(k))

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else None; want = [int(a) for a in sys.argv[2:]] or range(5); men = [Man(False), Man(True)]
    for t in range(3):
        for i, k in enumerate(poses(men[t == 2])):
            if i not in want: continue
            M = fallen(men[t == 2], t, **k); s = fit(M, GAME_BOX[i]); n = save(where.put(f'corpse_{i}_t{t}', out), f'corpse_{i}_t{t}', M); print(f'corpse_{i}_t{t}: {n} triangles, stretched {s.round(3)}', flush=True)
