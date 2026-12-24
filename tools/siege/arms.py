"""First-person arms: fp_hand (right hand closed round a grip) and fp_forearm (narrow sleeve, leather bracer, cuff).
  pip install bpy scipy numpy --break-system-packages;  python3 tools/siege/arms.py [out folder] [--only fp_hand|fp_forearm]
Hand: MakeHuman base mesh, rig and weights (CC0 1.0, files pinned below, downloaded once to ~/.cache/meshmoor-mh), posed here, then
knuckles, tendons, creases, nails and shade are worked in on a dense copy and carried to the light mesh as normals and vertex colours.
Forearm: all code. The bracer (laced leather over the sleeve) is a guess for Three Kingdoms infantry (推測).
Fixed by the game (`HAND` in index.html): right hand, back +Y, knuckles -Z, thumb -X, grip channel along X through y -.006 z -.018."""
import json, os, struct, sys, urllib.request
import numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree
import arms_paint

MH = 'https://raw.githubusercontent.com/makehumancommunity/makehuman/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/'
CACHE = os.path.expanduser('~/.cache/meshmoor-mh'); GC = np.array([-.006, -.018])   # grip centre (y, z)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../games/army-at-the-walls/mods')
uni = lambda v: np.asarray(v, float) / np.linalg.norm(v)
lin = lambda h: np.array([(lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)])
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
bump = lambda x, c, w: np.exp(-((np.asarray(x) - c) / w) ** 2)

def write(path, name, V, N, U, C, I):
    I = np.asarray(I).reshape(-1); arr = [np.asarray(a, '<f4') for a in (V, N, U, C)] + [I.astype('<u2')]; views, blob = [], b''
    for i, a in enumerate(arr):
        q = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(q), 'target': 34963 if i == 4 else 34962}); blob += q + b'\0' * (-len(q) % 4)
    acc = [{'bufferView': i, 'componentType': 5126 if i < 4 else 5123, 'count': len(a), 'type': ['VEC3', 'VEC3', 'VEC2', 'VEC3', 'SCALAR'][i]} for i, a in enumerate(arr)]
    acc[0].update(min=arr[0].min(0).tolist(), max=arr[0].max(0).tolist())
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}],
         'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2, 'COLOR_0': 3}, 'material': 0, 'indices': 4}]}],
         'materials': [{'name': 'Paint', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 1}}], 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {len(I) // 3} triangles, {len(V)} vertices, box {np.min(V, 0).round(4)} {np.max(V, 0).round(4)}')

def normals(V, I):
    FN = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, I[:, k], FN)
    return N / (np.linalg.norm(N, axis=1)[:, None] + 1e-15)

# ---------------------------------------------------------------- hand
def mh(p):
    f = os.path.join(CACHE, os.path.basename(p))
    if not os.path.exists(f): os.makedirs(CACHE, exist_ok=True); urllib.request.urlretrieve(MH + p, f)
    return open(f)
def body():
    V, F, g = [], [], None
    for l in mh('3dobjs/base.obj'):
        p = l.split()
        if not p: continue
        if p[0] == 'v': V.append([float(x) for x in p[1:4]])
        elif p[0] == 'g': g = p[1]
        elif p[0] == 'f' and g == 'body': F.append([int(x.split('/')[0]) - 1 for x in p[1:]])
    V = np.array(V)
    for n, w in (('asian-male-young', 1), ('universal-male-young-averagemuscle-averageweight', .3), ('universal-male-young-maxmuscle-averageweight', .7)):
        for l in mh(f'targets/macrodetails/{n}.target'):
            a = l.split()
            if len(a) == 4 and a[0] != '#': V[int(a[0])] += w * np.array(a[1:], float)
    b = np.unique(F); V *= 1.72 / (V[b, 1].max() - V[b, 1].min()); rig = json.load(mh('rigs/default.mhskel')); J = {k: V[v].mean(0) for k, v in rig['joints'].items()}
    ends = {n[:-2]: (J[b['head']], J[b['tail']]) for n, b in rig['bones'].items() if n.endswith('.R')}
    W = {n[:-2]: np.array(w) for n, w in json.load(mh('rigs/default_weights.mhw'))['weights'].items() if n.endswith('.R') and n.startswith(('finger', 'metacarpal', 'wrist', 'lowerarm'))}
    return V, F, ends, W

SCALE, TILT, GRIP_R, KNUCKLE = .945, np.radians(49), .0165, np.array([-.0015, .0350, -.0205])   # hand size, slope of the back, handle radius, middle of the knuckle row
PAD = (.0092, .0086, .0076); FINGER_X = {2: -.0300, 3: -.0100, 4: .0097, 5: .0274}

def rodr(v):
    a = np.linalg.norm(v)
    if a < 1e-9: return np.eye(3)
    x, y, z = v / a; K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K

def pose(ends, M):
    """joint turns that lay every finger on the handle: name -> (rotation, joint at rest, joint posed)"""
    B = {'wrist': (np.eye(3), M(ends['wrist'][0]), M(ends['wrist'][0]))}; lead = None
    for k in (3, 2, 4, 5):
        J = [M(ends[f'finger{k}-{i}'][0]) for i in (1, 2, 3)] + [M(ends[f'finger{k}-3'][1])]; l = [np.linalg.norm(J[i + 1] - J[i]) for i in range(3)]; pad = [p * (.88 if k == 5 else 1) for p in PAD]
        def pts(a):
            q, ph = [J[0][1:]], 0
            for i in range(3): ph = a[i] if i == 0 else ph - a[i]; q.append(q[-1] + l[i] * np.array([np.sin(ph), -np.cos(ph)]))
            return q
        def cost(a):
            q, c = pts(a), 0
            for i in range(3):
                for t, w in ((.45, 1), (.9, .6)): d = np.linalg.norm(q[i] + (q[i + 1] - q[i]) * t - GC) - GRIP_R - pad[i]; c += w * d * d * (1 if d > 0 else 6) * 1e4
            for i, (lo, hi) in enumerate(((-1.2, .5), (.7, 1.95), (.35, 1.25))): c += 20 * max(0, lo - a[i]) ** 2 + 20 * max(0, a[i] - hi) ** 2
            return c + .02 * (a[2] - .6 * a[1]) ** 2 + (0 if lead is None else .6 * ((a - lead) ** 2).sum())
        a = min((minimize(cost, [s, 1.4, .8], method='Nelder-Mead', options=dict(maxiter=4000)) for s in (-.8, -.4, 0)), key=lambda r: r.fun).x
        if k == 3: lead = a
        ds = [uni(J[i + 1] - J[i]) for i in range(3)]; ax = uni(np.cross(ds[2], ds[0])); ax = ax * (1 if ax[0] > 0 else -1); q = pts(a); at = J[0]
        P = [np.array([J[0][0] + (FINGER_X[k] - J[0][0]) * w, *q[i]]) for i, w in enumerate((0, .6, .9, 1))]
        fr = lambda d, x: (lambda s: np.stack([d, s, np.cross(d, s)], 1))(uni(x - d * (x @ d)))
        for i in range(3): R = fr(uni(P[i + 1] - P[i]), np.array([1., 0, 0])) @ fr(ds[i], ax).T; B[f'finger{k}-{i + 1}'] = (R, J[i], at); at = at + R @ (J[i + 1] - J[i])
        B[f'finger{k}-tip'] = (R, J[3], at); B[f'metacarpal{k - 1}'] = B['wrist']
    J = [M(ends[f'finger1-{i}'][0]) for i in (1, 2, 3)] + [M(ends['finger1-3'][1])]; ax = uni(np.cross(J[1] - J[0], J[3] - J[2])); far = lambda k: [B[f'finger{k}-{i}'][2] for i in (1, 2, 3, 'tip')]
    def thumb(p):
        R = [rodr(p[:3])]; R.append(R[0] @ rodr(ax * p[3])); R.append(R[1] @ rodr(ax * p[4])); h = [J[0]]
        for i in range(3): h.append(h[-1] + R[i] @ (J[i + 1] - J[i]))
        return R, h
    segs = [(far(k)[i], far(k)[i + 1], (.0100, .0093, .0082)[i]) for k in (2, 3) for i in range(3)]; near = lambda p, a, b: np.linalg.norm(p - a - np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1) * (b - a))
    m = [a * .35 + b * .65 for a, b in zip(far(2), far(3))]; c = m[1] * .4 + m[2] * .6 + [.004, 0, 0]; goal = c + uni([0, c[1] - GC[0], c[2] - GC[1]]) * .0178   # thumb pad lies over the middle finger
    def cost(p):
        R, h = thumb(p); c = ((h[3] * .7 + h[2] * .3 - goal) ** 2).sum() * 8e3
        for t in np.linspace(0, 1, 6):
            for i in (1, 2):
                q = h[i] + (h[i + 1] - h[i]) * t; r = (0, .0110, .0098)[i]; c += sum(max(0, r + s - near(q, a, b)) ** 2 for a, b, s in segs) * 2e4 + max(0, r + GRIP_R - np.hypot(q[1] - GC[0], q[2] - GC[1])) ** 2 * 2e4 + max(0, -.049 + r - q[1]) ** 2 * 2e4 + max(0, -.0585 + r - q[2]) ** 2 * 3e4 + max(0, -.0470 + r - q[0]) ** 2 * 9e4
        return c + .8 * ((p[:3] - [-.49, -.40, -.30]) ** 2).sum() + .06 * ((p[3] - .35) ** 2 + (p[4] - .55) ** 2) + 3 * max(0, -.1 - p[3]) ** 2 + 3 * max(0, p[3] - 1) ** 2 + 5 * max(0, .1 - p[4]) ** 2 + 3 * max(0, p[4] - 1.2) ** 2
    best = min((minimize(cost, np.r_[np.array([-.49, -.4, -.3]) + np.random.default_rng(i).normal(0, .1, 3), .4, .7], method='L-BFGS-B', bounds=[(-.9, -.1), (-.8, 0), (-.6, .3), (-.05, .8), (.2, 1.1)]) for i in range(8)), key=lambda r: r.fun); R, h = thumb(best.x); print('thumb', round(best.fun, 3), best.x.round(2), 'tip', h[3].round(3), 'goal', goal.round(3))
    for i in range(3): B[f'finger1-{i + 1}'] = (R[i], J[i], h[i])
    B['finger1-tip'] = (R[2], J[3], h[3]); B['lowerarm01'] = B['lowerarm02'] = B['wrist']; return B

def mush(rest, posed, F, it=10):
    """smooth the bent skin, then put back the shape it had at rest (joints keep their volume)"""
    n = len(rest); E = np.array(sorted({(min(a, b), max(a, b)) for f in F for a, b in zip(f, np.roll(f, -1))})); deg = np.bincount(E.reshape(-1), minlength=n)[:, None]; one = np.zeros(n, int); one[E[:, 0]] = E[:, 1]; one[E[:, 1]] = E[:, 0]; I = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    def sm(X):
        for _ in range(it): Y = np.zeros_like(X); np.add.at(Y, E[:, 0], X[E[:, 1]]); np.add.at(Y, E[:, 1], X[E[:, 0]]); X = X * .4 + .6 * Y / deg
        return X
    def fr(X): N = normals(X, I); T = X[one] - X; T -= N * (T * N).sum(1)[:, None]; T /= np.linalg.norm(T, axis=1)[:, None] + 1e-15; return np.stack([T, N, np.cross(T, N)], 2)
    A, C = sm(rest), sm(posed); d = np.einsum('nji,nj->ni', fr(A), rest - A); return C + np.einsum('nij,nj->ni', fr(C), d)

def blender(V, F, level=0, target=0):
    """Catmull-Clark, or thin out to a triangle count"""
    import bpy
    me = bpy.data.meshes.new('m'); me.from_pydata(np.asarray(V).tolist(), [], np.asarray(F).tolist()); o = bpy.data.objects.new('o', me); bpy.context.scene.collection.objects.link(o)
    if level: x = o.modifiers.new('s', 'SUBSURF'); x.levels = x.render_levels = level; x.boundary_smooth = 'ALL'
    else: x = o.modifiers.new('d', 'DECIMATE'); x.use_collapse_triangulate = True; x.ratio = target / len(F)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); P = np.array([v.co[:] for v in e.vertices]); Q = np.array([p.vertices[:] for p in e.polygons]); bpy.data.objects.remove(o); return P, Q

def shade(P, N, V, I, reach, rays=72):
    """how open each point is, 0..1"""
    from mathutils.bvhtree import BVHTree
    t = BVHTree.FromPolygons(V.tolist(), I.tolist()); k = np.arange(rays) + .5; z = 1 - k / rays; a = np.pi * (1 + 5 ** .5) * k; r = np.sqrt(1 - z * z); D = np.stack([r * np.cos(a), r * np.sin(a), z], 1); o = np.empty(len(P))
    for i, (p, n) in enumerate(zip(P, N)):
        u = uni(np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0])); L = D @ np.stack([u, np.cross(n, u), n]); s = p + n * 4e-4; o[i] = sum(w for d, w in zip(L, z) if t.ray_cast(s.tolist(), d.tolist(), reach)[0] is None) / z.sum()
    return o

def hand(path):
    V, F, ends, W = body(); wr = ends['wrist'][0]; k = [ends[f'finger{i}-1'][0] for i in (2, 3, 4, 5)]; fw = uni((k[1] + k[2]) / 2 - wr); ac = k[3] - k[0]; ac = uni(ac - fw * (ac @ fw)); A = np.array([ac, np.cross(-fw, ac), -fw])
    T = np.array([[1, 0, 0], [0, np.cos(TILT), -np.sin(TILT)], [0, np.sin(TILT), np.cos(TILT)]]); mid = (k[1] + k[2]) / 2; M = lambda p: ((np.asarray(p) - mid) @ A.T * SCALE) @ T.T + KNUCKLE
    axis = T @ [0, 0, 1.]; B = pose(ends, M); P = M(V); X = np.zeros_like(P); S = np.zeros(len(P)); fin = np.zeros(len(P))
    for n, L in W.items():
        i = L[:, 0].astype(int); R, a, b = B[n]; X[i] += L[:, 1:2] * ((P[i] - a) @ R.T + b); S[i] += L[:, 1]; fin[i] += L[:, 1] * (n.startswith('finger') and not n.endswith('1-1'))
    ok = S > .5; X[ok] /= S[ok, None]; Q = np.array([f for f in F if ok[f].all() and ((P[f] - B['wrist'][1]) @ axis).max() < .05]); u, Q = np.unique(Q, return_inverse=True); Q = Q.reshape(-1, 4); P, X, fin = P[u], X[u], fin[u]
    I = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); P0 = P.copy(); grow = normals(P, I) * (.0009 * fin)[:, None]; X = X * (1 - MUSH) + MUSH * mush(P, X, Q); X = X + normals(X, I) * (.0009 * fin)[:, None]; P = P + grow
    R, q = blender(P, Q, 2); H, _ = blender(X, Q, 2); f2, _ = blender(np.c_[fin, fin, fin], Q, 2); E = np.unique(np.sort(np.concatenate([q[:, [i, (i + 1) % 4]] for i in range(4)]), 1), axis=0); deg = np.bincount(E.reshape(-1), minlength=len(H))[:, None]
    for it in range(28):                                                                          # rounder fingers: smooth, with a push back so they do not shrink
        Y = np.zeros_like(H); np.add.at(Y, E[:, 0], H[E[:, 1]]); np.add.at(Y, E[:, 1], H[E[:, 0]]); H = H + (.6 if it % 2 == 0 else -.5) * step(.3, .9, f2[:, :1]) * (Y / deg - H)
    I = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    # --- where each point sits on its finger, measured on the open hand
    NR = normals(R, I); N = normals(H, I); d = np.zeros(len(H)); red = np.zeros(len(H)); dark = np.zeros(len(H)); nail = np.zeros(len(H)); back = T @ [0, 1., 0]; best = np.full(len(H), 9.); own = np.zeros(len(H), int); loc = {}
    for f in range(1, 6):
        J = [B[f'finger{f}-{i}'][1] for i in (1, 2, 3, 'tip')]; w = np.min([np.linalg.norm(R - a - np.clip((R - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)[:, None] * (b - a), axis=1) for a, b in zip(J, J[1:])], 0); own = np.where(w < best, f, own); best = np.minimum(w, best); loc[f] = J
    rnd = np.zeros(len(H)); ups = np.ones((6, 3)); segd = lambda a, b: np.linalg.norm(R - a - np.clip((R - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)[:, None] * (b - a), axis=1)
    for f in range(1, 6):                                                                         # the base mesh has square fingers: pull each cross-section most of the way to round
        J = loc[f]; which = np.argmin([segd(J[i], J[i + 1]) for i in range(3)], 0)
        for i in range(3):
            a, b = J[i], J[i + 1]; ln = np.linalg.norm(b - a); dr = (b - a) / ln; s = (R - a) @ dr / ln; m = (own == f) & (which == i) & (s > (.45 if i == 0 else -.1)) & (s < 1) & (best < .0165); o = R - a - ((R - a) @ dr)[:, None] * dr; bins = np.linspace(0, 1, 7); ctr, rm = [], []
            for c in bins: z = m & (np.abs(s - c) < .13); q0 = (o[z].max(0) + o[z].min(0)) / 2 if z.sum() > 12 else np.full(3, np.nan); ctr.append(q0); rm.append(np.mean(np.linalg.norm(o[z] - q0, axis=1)) if z.sum() > 12 else np.nan)
            ctr, rm = np.array(ctr), np.array(rm); g = ~np.isnan(rm); ce = np.stack([np.interp(s, bins[g], ctr[g, k]) for k in range(3)], 1); rnd += m * (.75 * (np.interp(s, bins[g], rm[g]) - np.linalg.norm(o - ce, axis=1)) - bump(s, .5, .22) * (.0006 if i < 2 else 0)) * step(1, .85, s) * step(.45 if i == 0 else -.1, .6 if i == 0 else .08, s)
    for _ in range(14): Y = np.zeros(len(H)); np.add.at(Y, E[:, 0], rnd[E[:, 1]]); np.add.at(Y, E[:, 1], rnd[E[:, 0]]); rnd = .5 * rnd + .5 * Y / deg[:, 0]
    d += np.clip(rnd, -.002, .002)
    alongH = (R - B['wrist'][1]) @ -axis; bk = NR @ back                                        # wrist 0 -> knuckles .104
    for f in range(1, 6):
        J = loc[f]; m = (own == f) * step(.0165, .0125, best); ax = uni(np.cross(J[1] - J[0], J[3] - J[2])) if f == 1 else np.array([1., 0, 0])
        for i, wide in ((1, .0045), (2, .0036)):
            dr = uni(uni(J[i] - J[i - 1]) + uni(J[i + 1] - J[i])); s = (R - J[i]) @ dr; up = uni(np.cross(dr, ax)); up = up * (1 if f == 1 or up @ back > 0 else -1)
            if f == 1: up = -up if (NR[(own == 1) & (np.abs(s) < .004)] @ up * ((R - J[i])[(own == 1) & (np.abs(s) < .004)] @ up)).sum() < 0 else up
            ups[f, i] = 1 if up @ np.cross(dr, ax) > 0 else -1
            top = step(.15, .75, NR @ up) * m; d += top * bump(s, 0, wide) * (.0013 if i == 1 else .0007); red += top * bump(s, 0, wide * 1.5) * .8                      # bony joint
            for c in (-.0042, -.0012, .0018): cr = top * bump(s, c + .0006 * np.sin(f * 2.1 + i), .00055); d -= cr * .00035; dark += cr * .6                             # skin folds on the joint
            low = step(-.05, -.6, NR @ up) * m; cr = low * bump(s, 0, .0009); d -= cr * .0007; dark += cr * .7                                                            # crease on the inside
        dr = uni(J[3] - J[2]); L = np.linalg.norm(J[3] - J[2]); s = (R - J[2]) @ dr / L; side = uni(np.cross(back if f > 1 else ax_n(R, NR, own, J, dr), dr)); up = uni(np.cross(dr, side)); la = (R - J[2]) @ side; r = .0072 if f == 1 else .0052 if f == 5 else .0060
        e = ((np.abs(la) / r) ** 3.2 + (np.abs(s - .77) / .30) ** 3.2) ** (1 / 3.2); face = step(.05, .35, NR @ up) * (own == f)
        nail = np.maximum(nail, step(1.0, .90, e) * face); rim = bump(e, 1.03, .07) * face; d -= rim * .0005; dark += rim * .9; red += (own == f) * step(.55, 1, s) * .45
    for f, top, w in ((2, .0013, .0052), (3, .0018, .0054), (4, .0013, .0050), (5, .0011, .0046)):                                                                        # knuckle heads and the tendons behind them
        K = loc[f][0]; x = R - K; s = x @ -axis; la = x[:, 0]; g = step(.2, .7, bk); kn = np.exp(-(la / w) ** 2 - ((s + .001) / .0062) ** 2) * g; d += kn * top; red += kn * .75
        base = B['wrist'][1] + [(-.004, 0, .004, .008)[f - 2], 0, 0]; t = np.clip(alongH / .1, 0, 1); cx = base[0] + (K[0] - base[0]) * t; ten = bump(R[:, 0], cx, .0021) * step(.030, .06, alongH) * step(.103, .092, alongH) * g; d += ten * .0014
        if f < 5: v = (K[0] + loc[f + 1][0][0]) / 2; va = np.exp(-((R[:, 0] - v) / .0034) ** 2 - ((s + .000) / .010) ** 2) * g; d -= va * .0014; dark += va * .30
    for x0, w0, ph, a, b in ((.012, .006, .5, .02, .085), (-.012, .005, 2.2, .025, .08)):                                                                                # two veins
        cx = B['wrist'][1][0] + x0 + w0 * np.sin(alongH * 75 + ph) * .5; ve = bump(R[:, 0], cx, .0013) * step(a, a + .012, alongH) * step(b, b - .015, alongH) * step(.4, .8, bk); d += ve * .0009; dark += ve * .10
    for c0, k0 in ((.082, -.25), (.068, .45)): cr = step(-.35, -.7, bk) * bump(alongH - c0 - k0 * R[:, 0], 0, .0011) * (np.abs(R[:, 0]) < .036) * (own != 1); d -= cr * .0007; dark += cr * .5    # palm lines
    heel = np.exp(-((alongH - .030) / .020) ** 2 - ((R[:, 0] - B['wrist'][1][0] - .022) / .014) ** 2) * step(0, -.6, bk); d += heel * .0022                                                         # heel of the hand
    rng = np.random.default_rng(5); G = rng.normal(size=(24, 3)); grain = sum(np.sin(R @ (g / np.linalg.norm(g) * f0) + p0) for g, f0, p0 in zip(G, rng.uniform(250, 900, 24), rng.uniform(0, 6.3, 24))) / 24 ** .5
    H = H + N * d[:, None]
    # --- round the wrist off so it reads as a wrist whichever way the sleeve comes
    s = (H - B['wrist'][2]) @ axis; u = np.clip((s - CUT) / DOME, 0, 1) * np.pi / 2; near = np.abs(s - CUT) < .004; ctr = H[near].mean(0) - axis * ((H[near].mean(0) - B['wrist'][2]) @ axis); rad = H - axis * s[:, None] - ctr
    dome = s > CUT; H[dome] = (ctr + rad * np.cos(u)[:, None] + axis * (CUT + DOME * np.sin(u))[:, None])[dome]; keep = (s[I] < CUT + DOME).any(1); I = I[keep]; _, a, b = np.unique(np.round(H, 6), axis=0, return_index=True, return_inverse=True); I = a[b.reshape(-1)][I]; I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]; hu, I = np.unique(I, return_inverse=True); I = I.reshape(-1, 3); H = H[hu]; N = normals(H, I)
    R, NR = R[hu], NR[hu]; p, t = blender(H, I, 0, TRIS); n = normals(p, t); tr = cKDTree(H); dd, ii = tr.query(p, 10); w = np.exp(-(dd / .0006) ** 2) * np.clip((N[ii] * n[:, None]).sum(2), 1e-3, 1) ** 2 + 1e-9; w /= w.sum(1)[:, None]; g = lambda a: np.einsum('nk,nk...->n...', w, a[ii]); n = g(N); n /= np.linalg.norm(n, axis=1)[:, None]
    J = loc[1]; dr = uni(J[3] - J[2]); info = dict(loc=loc, wrist=B['wrist'][1], fwd=-axis, back=back, up=ups, nail_up=ax_n(R, NR, own, J, dr)); ao = shade(p, n, p, t, .03)
    uv, C = arms_paint.paint_hand(g(R), g(NR), ao, t, info, os.path.join(os.path.dirname(path), 'tex/fp_hand.webp'))
    key = np.c_[t.reshape(-1), np.round(uv.reshape(-1, 2) * 8192)].astype(int); _, a, b = np.unique(key, axis=0, return_index=True, return_inverse=True); c = t.reshape(-1)[a]; write(path, 'fp_hand', p[c], n[c], uv.reshape(-1, 2)[a], C[c], b.reshape(-1, 3))
def ax_n(R, NR, own, J, dr):
    """which way the thumb nail faces: away from the bend"""
    a = uni(J[1] - J[0]); return uni(a * -1 + dr * (a @ dr)) * -1
MUSH = .5; CUT, DOME, TRIS = -.006, .014, 3960

# ---------------------------------------------------------------- forearm
ARM, SEG, SEAM = .5, 22, np.radians(38)   # usual stretched length in the game (m), columns, where the lacing sits (0 = +Z, the side the player sees)
def forearm(path):
    ring = SEAM + np.r_[-.13, .13, np.linspace(.13, 2 * np.pi - .13, SEG - 1)[1:]]; ring = ring[:SEG]                 # two columns hug the lacing gap
    base = lambda y: np.interp(y, [-.5, -.3, -.1, .1, .3, .45], [.0560, .0498, .0445, .0415, .0400, .0395])
    ridge = lambda x: 1 - np.abs(np.sin(x)) ** .65
    def sleeve(th, y):                                                                                           # wind-tight cloth: slanting folds, bunched where the leather squeezes it and at the elbow
        s = y * ARM; w = .5 * np.sin(2 * th + 9 * y) + .35 * np.sin(3 * th - 14 * y + 1); a = .0026 + .0034 * step(-.22, .05, y) + .0022 * step(-.3, -.48, y)
        f = ridge(s * 52 + 1.05 * np.sin(th + .6) + w) * .75 + .55 * ridge(s * 41 - 1.4 * np.sin(th - 1.1) + .7 * w + 1.3) * (.5 + .5 * np.sin(th * 2 + 5 * y)); return a * f + .0008 * np.sin(th * 2 + 1), np.clip(f / .95, 0, 1) ** .8
    def cuff(th, y): f = ridge(th * 3.5 + 1.2 * np.sin(y * 60) + .4 * np.sin(5 * th)); return .0022 + .0030 * bump(y, .418, .016) + .0024 * f, .25 + .75 * f
    def leather(th, y): f = .5 + .5 * np.sin(5 * th + 23 * y) * np.sin(3 * th - 31 * y + 2); return .0050 + .0010 * f + .0010 * (bump(y, .088, .008) + bump(y, .372, .008)), .25 + .75 * f
    V, N, U, W, T = [], [], [], [], []; n0 = lambda: sum(map(len, V))
    lace = np.linspace(.152, .298, 6); lace = np.r_[.092, lace, .358]; pic = arms_paint.Arm(SEAM, ARM, lace[1:-1], (.128, .322)); turn = 2 * np.pi; cl = lambda fn: lambda a, y: fn(a, y)[1]
    def surf(fn, at, ys, lim=(-1, 1), close=True, th=ring):                                                          # at = (strip of the picture, first angle, span, y at its top, y at its bottom)
        th = np.r_[th, th[0] + 2 * np.pi] if close else th; ys = np.asarray(ys, float); A, Y = np.meshgrid(th, ys); b = base
        def P(a, y): r = b(y) + fn(a, y)[0]; return np.stack([r * np.sin(a), y * ARM, r * np.cos(a)], -1)
        e = .02; n = np.cross(P(A, Y + e / ARM * .25) - P(A, Y - e / ARM * .25), P(A + e, Y) - P(A - e, Y)); n = -n if (n[0, 0] @ [np.sin(th[0]), 0, np.cos(th[0])]) < 0 else n
        n[..., 1] *= ARM; n /= np.linalg.norm(n, axis=-1)[..., None]; p = P(A, Y); p[..., 1] /= ARM; k = n0(); w = len(th)                        # the game stretches Y: undo it for the normals
        V.append(p.reshape(-1, 3)); N.append(n.reshape(-1, 3)); uv = lambda q: pic.uv(at[0], (A - at[1]) / at[2], (q - at[3]) / (at[4] - at[3])).reshape(-1, 2); U.append(uv(Y)); W.append(uv(np.clip(Y, *lim)))          # W: where its vertex colour is read, kept off the neighbour's paint
        for i in range(len(ys) - 1):
            for j in range(w - 1): a = k + i * w + j; T.extend([(a, a + 1, a + w + 1), (a, a + w + 1, a + w)])
    R0 = ring[0]; side = np.r_[ring[1:], R0 + turn]                                                                # the hide stops at the lacing gap
    at = ('sleeve', R0, turn, -.5, .084); pic.strip(*at, base, cl(sleeve), 'cloth'); surf(sleeve, at, np.r_[-.5, -.40, -.32, np.linspace(-.25, .052, 7), .084])
    at = ('leather', R0, turn, .070, .390); pic.strip(*at, base, cl(leather), 'bracer'); one = lambda q: np.ones_like(q)
    surf(lambda a, y: (np.interp(y, [.070, .074], [-.0010, .0050]), one(a)), at, [.070, .074], close=False, th=side)
    surf(leather, at, [.074, .092, .108, .152, .178, .205, .235, .265, .298, .345, .366, .386], close=False, th=side)
    surf(lambda a, y: (np.interp(y, [.386, .390], [.0052, .0002]), one(a)), at, [.386, .390], close=False, th=side)
    at = ('gap', R0 - .25, .76, .070, .390); pic.strip(*at, base, lambda a, y: .5 * one(a), 'shadow'); surf(lambda a, y: (.0042 + 0 * a, .3 + 0 * a), at, [.070, .390], close=False, th=np.r_[ring[0] - .25, ring[:2], ring[1] + .25])      # sleeve seen through the gap
    for i, y in enumerate((.128, .322)):                                                                         # two straps drawn tight over it
        at = (f'strap{i}', R0, turn, y - .014, y + .014); pic.strip(*at, base, cl(leather), 'belt')
        for ys, up in (((y - .014, y - .012), (.0002, .0026)), ((y - .012, y + .012), (.0026, .0026)), ((y + .012, y + .014), (.0026, .0002))): surf(lambda a, q, ys=ys, up=up: (leather(a, q)[0] + np.interp(q, ys, up), np.ones_like(a * q)), at, ys)
    at = ('cuff', R0, turn, .374, .450); pic.strip(*at, base, lambda a, y: cuff(a, np.minimum(y, .440))[1], 'cuffs'); surf(cuff, at, [.374, .392, .404, .417, .429, .440], (0, .4355))
    hem = lambda th, y: (cuff(th, .440)[0] * np.interp(y, [.440, .446, .450], [1, .96, .62]), np.ones_like(th * y)); surf(hem, at, [.440, .446, .450], (.4435, .4475))      # linen edge
    def bit(*a): U.append(pic.bit(*a)); W.append(U[-1])
    k = n0(); m = SEG; inn = [((.0395 + .0016), .450, .30), (.0355, .434, .10)]                                                                         # turned-in lining, then the wrist that fills the hole
    for (r, y, g) in inn: V.append(np.stack([r * np.sin(ring), np.full(m, y), r * np.cos(ring)], 1)); N.append(np.stack([-np.sin(ring) * .5, np.full(m, .85), -np.cos(ring) * .5], 1)); bit('lining', np.linspace(0, 1, m), .35 + g)
    for j in range(m): a, b = k + j, k + (j + 1) % m; T.extend([(a, b, b + m), (a, b + m, a + m)])
    k = n0(); th = np.arange(12) / 12 * 2 * np.pi; rows = [(.0410, .425, .12), (.0345, .4365, .42), (.0200, .4445, .85)]
    for i, (r, y, g) in enumerate(rows): V.append(np.stack([r * np.sin(th), np.full(12, y), r * np.cos(th)], 1)); nn = np.stack([np.sin(th) * (1, .7, .3)[i], np.full(12, (.3, .7, .95)[i]), np.cos(th) * (1, .7, .3)[i]], 1); N.append(nn); bit('wrist', np.linspace(0, 1, 12), g)
    V.append([[0, .4465, 0]]); N.append([[0, 1, 0]]); bit('wrist', [.5], .95)
    for i in range(2):
        for j in range(12): a, b = k + i * 12 + j, k + i * 12 + (j + 1) % 12; T.extend([(a, b, b + 12), (a, b + 12, a + 12)])
    for j in range(12): T.append((k + 24 + j, k + 24 + (j + 1) % 12, k + 36))
    def strip(p, wide, col):                                                                                    # flat cord lying on the arm; p = [(angle, y, height)]
        p = np.array([[(base(y) + h) * np.sin(a), y * ARM, (base(y) + h) * np.cos(a)] for a, y, h in p]); k = n0(); d = np.gradient(p, axis=0); up = p * [1, 0, 1]; up /= np.linalg.norm(up, axis=1)[:, None]; sd = np.cross(d, up); sd /= np.linalg.norm(sd, axis=1)[:, None]
        for s in (-1, 1): q = p + sd * s * wide / 2; q[:, 1] /= ARM; V.append(q); nn = up + sd * s * .5; nn[:, 1] *= ARM; N.append(nn / np.linalg.norm(nn, axis=1)[:, None]); bit(col, np.linspace(0, 1, len(p)), .5 + .42 * s)
        m = len(p)
        for i in range(m - 1): T.extend([(k + i, k + i + 1, k + m + i + 1), (k + i, k + m + i + 1, k + m + i)])
    ys = lace; h = .0068
    for a, b in list(zip(ys[1:-1], ys[2:-1])):
        for s in (1, -1): strip([(SEAM - s * .30, a, .0052), (SEAM, (a + b) / 2, h + (.0008 if s > 0 else 0)), (SEAM + s * .30, b, .0052)], .0034, 'lace0' if s > 0 else 'lace1')
    for y in (.128, .322):                                                                                      # knots: two short tails and a lump on each strap
        for a1, y1 in ((.42, -.030), (.30, -.040)): strip([(SEAM + .05, y, .0088), (SEAM + a1 * .6, y + y1 * .5, .0080), (SEAM + a1, y + y1, .0056)], .0060, 'knot0')
        for q in (-1, 1): strip([(SEAM - .15, y + q * .006, .0082), (SEAM, y + q * .004, .0102), (SEAM + .15, y - q * .006, .0082)], .0085, 'knot1')
    V, N, U, T = np.concatenate(V), np.concatenate(N), np.concatenate(U), np.array(T); g = np.cross((V[T[:, 1]] - V[T[:, 0]]) * [1, ARM, 1], (V[T[:, 2]] - V[T[:, 0]]) * [1, ARM, 1]); bad = (g * [1, 1 / ARM, 1] * N[T].sum(1)).sum(1) < 0; T[bad] = T[bad][:, ::-1]
    C = pic.finish(np.concatenate(W), os.path.join(os.path.dirname(path), 'tex/fp_forearm.webp')); write(path, 'fp_forearm', V, N, U, np.clip(C, 0, 1), T)

if __name__ == '__main__':
    only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else ''; a = [x for x in sys.argv[1:] if not x.startswith('--') and x != only]; out = a[0] if a else OUT
    for n, f in (('fp_hand', hand),) + (('fp_forearm', forearm),):
        if only in ('', n): f(os.path.join(out, n + '.glb'))
