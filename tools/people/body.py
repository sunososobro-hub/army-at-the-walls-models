"""A body from the MakeHuman base mesh (CC0): shaped by its own sliders, stood up with the arms hanging, and weighted to the 15 bones every
person of this library has. Only numpy. glTF axes, metres, facing +Z. Bones ending in .L are on -X, as in people_clips.glb.
MH_DATA = folder `makehuman/data` of https://github.com/makehumancommunity/makehuman (only 3dobjs, rigs, targets and eyes are read)."""
import json, os, numpy as np
MH = os.environ.get('MH_DATA', 'makehuman/makehuman/data')
BONES = ['Root', 'Chest', 'Head', 'Thigh.L', 'Shin.L', 'Foot.L', 'UpperArm.L', 'Forearm.L', 'Grip.L', 'Thigh.R', 'Shin.R', 'Foot.R', 'UpperArm.R', 'Forearm.R', 'Grip.R']
PARENT = [-1, 0, 1, 0, 3, 4, 1, 6, 7, 0, 9, 10, 1, 12, 13]
BI = {b: i for i, b in enumerate(BONES)}
ARM_OUT, LEG_OUT = np.radians(12), .035
_c = {}
read = set()                                   # files really used, for SOURCES

def rot(axis, a):
    axis = np.asarray(axis, float); axis = axis / np.linalg.norm(axis); x, y, z = axis; c, s = np.cos(a), np.sin(a)
    return np.eye(3) * c + s * np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]) + (1 - c) * np.outer(axis, axis)
def between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); c = np.cross(a, b); n = np.linalg.norm(c)
    return np.eye(3) if n < 1e-9 else rot(c, np.arctan2(n, a @ b))
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def base():
    if 'b' not in _c:
        V, VT, F, G, g = [], [], [], {}, None; read.add('3dobjs/base.obj')
        for l in open(MH + '/3dobjs/base.obj'):
            p = l.split()
            if not p: continue
            if p[0] == 'v': V.append([float(x) for x in p[1:4]])
            elif p[0] == 'vt': VT.append([float(x) for x in p[1:3]])
            elif p[0] == 'g': g = p[1]
            elif p[0] == 'f':
                c = [[int(y) if y else 0 for y in x.split('/')[:2]] for x in p[1:]]; G.setdefault(g, []).append(len(F)); F.append(([x[0] - 1 for x in c], [x[1] - 1 for x in c]))
        _c['b'] = (np.array(V), np.array(VT), F, G)
    return _c['b']
def quads(*groups):
    """faces and picture corners of the named groups, always four corners (the few triangles repeat one)"""
    _, _, F, G = base(); T, U = [], []
    for g in groups:
        for i in G[g]: f, t = F[i]; T.append((f + f[-1:])[:4]); U.append((t + t[-1:])[:4])
    return np.array(T), np.array(U)
def target(name):
    if name not in _c:
        I, D = [], []; read.add(f'targets/{name}.target')
        for l in open(f'{MH}/targets/{name}.target'):
            if l[0] == '#' or not l.strip(): continue
            a = l.split(); I.append(int(a[0])); D.append([float(x) for x in a[1:4]])
        _c[name] = (np.array(I, int), np.array(D).reshape(-1, 3))
    return _c[name]
def mirror():
    """the point on the other side, for every point"""
    if 'm' not in _c:
        from scipy.spatial import cKDTree
        V = base()[0]; _c['m'] = cKDTree(V).query(V * [-1, 1, 1])[1]
    return _c['m']
def macro(muscle, weight, age, sex):
    """muscle and weight 0..1 (.5 is average); age 0 = 25 years, 1 = old"""
    tri = lambda v, n: {f'min{n}': max(0, 1 - 2 * v), f'average{n}': 1 - abs(2 * v - 1), f'max{n}': max(0, 2 * v - 1)}; T = {}
    for a, wa in (('young', 1 - age), ('old', age)):
        if wa <= 0: continue
        T[f'macrodetails/asian-{sex}-{a}'] = wa
        for m, wm in tri(muscle, 'muscle').items():
            for w, ww in tri(weight, 'weight').items():
                if wa * wm * ww > 1e-4: T[f'macrodetails/universal-{sex}-{a}-{m}-{w}'] = wa * wm * ww
    return T
def both(d):
    o = {}
    for k, v in d.items():
        for s in ('l', 'r') if '*' in k else ('',): o[k.replace('*', s)] = v
    return o
def touched(name, n):
    """0..1: how much a slider moves each point; used to find lips, ears, bags under the eyes"""
    d = np.zeros(n)
    for k in both({name: 1}): i, D = target(k); d[i] = np.maximum(d[i], np.linalg.norm(D, axis=1))
    return d / d.max()
def ears():
    """points of the two ears, found by their places in MakeHuman's picture"""
    T, U = quads('body'); m = base()[1][U].mean(1); k = (np.hypot(m[:, 0] - .846, m[:, 1] - .625) < .024) | (np.hypot(m[:, 0] - .846, m[:, 1] - .342) < .024); return np.unique(T[k])
def on_ear(X, P, grow=1.):
    """which of the points P lie on an ear"""
    e = X[ears()]; out = np.zeros(P.shape[:-1], bool)
    for sx in (-1, 1): E = e[e[:, 0] * sx > 0]; lo, hi = E.min(0), E.max(0); c = (lo + hi) / 2; r = (hi - lo) / 2 * grow; out |= (((P[..., 1] - c[1]) / r[1]) ** 2 + ((P[..., 2] - c[2]) / r[2]) ** 2 < 1) & (P[..., 0] * sx > lo[0] if sx > 0 else P[..., 0] < hi[0])
    return out
def shape(sex, height, muscle=.5, weight=.5, age=0., face={}):
    V = base()[0].copy(); T = macro(muscle, weight, age, sex)
    if sex == 'female': T.update({f'breast/female-{"young" if age < .5 else "old"}-averagemuscle-averageweight-averagecup-averagefirmness': 1.} if os.path.exists(f'{MH}/targets/breast/female-young-averagemuscle-averageweight-averagecup-averagefirmness.target') else {})
    T.update(both(face))
    for n, w in T.items(): i, d = target(n); V[i] += w * d
    b = np.unique(quads('body')[0]); y0, y1 = V[b, 1].min(), V[b, 1].max()
    return (V - [0, y0, 0]) * height / (y1 - y0)
def rig():
    if 'r' not in _c:
        read.update(('rigs/default.mhskel', 'rigs/default_weights.mhw')); _c['r'] = (json.load(open(MH + '/rigs/default.mhskel')), json.load(open(MH + '/rigs/default_weights.mhw'))['weights'])
    return _c['r']
def game_bone(n):
    s = n[-2:] if n[-2:] in ('.L', '.R') else ''; g = {'.L': '.R', '.R': '.L', '': ''}[s]; b = n[:-2] if s else n      # MakeHuman's left is +X
    if b.startswith(('root', 'pelvis', 'spine05')): return 'Root'
    if b.startswith(('spine', 'breast', 'clavicle')): return 'Chest'
    for start, name in (('upperleg', 'Thigh'), ('lowerleg', 'Shin'), (('foot', 'toe'), 'Foot'), (('shoulder', 'upperarm'), 'UpperArm'), ('lowerarm', 'Forearm'), (('wrist', 'finger', 'metacarpal'), 'Grip')):
        if b.startswith(start): return name + g
    return 'Head'
SPLIT = {'spine05': {'Root': 1}, 'spine04': {'Root': .6, 'Chest': .4}, 'spine03': {'Chest': 1}, 'shoulder01': {'Chest': .45, 'UpperArm': .55}, 'upperleg01': {'Root': .35, 'Thigh': .65}, 'neck01': {'Chest': .65, 'Head': .35}, 'neck02': {'Chest': .25, 'Head': .75}, 'clavicle': {'Chest': 1}}
def weights():
    if 'w' not in _c:
        W = np.zeros((len(base()[0]), 15))
        for b, L in rig()[1].items():
            g = game_bone(b); core = b[:-2] if b[-2:] in ('.L', '.R') else b; side = {'.L': '.R', '.R': '.L'}.get(b[-2:], ''); L = np.array(L); i = L[:, 0].astype(int)
            for k, f in SPLIT.get(core, {(g[:-2] if g[-2:] in ('.L', '.R') else g): 1}).items(): W[i, BI[k if k in ('Root', 'Chest', 'Head') else k + side]] += f * L[:, 1]
        t = W.sum(1); W[t > 0] /= t[t > 0, None]; _c['w'] = W
    return _c['w']
def stand(V, curl=.42, arm_out=ARM_OUT):
    """from MakeHuman's pose with the arms out to arms hanging, hands loose. Bent with MakeHuman's own 160 bones, so shoulders keep their shape"""
    r, w = rig(); B = r['bones']; J = {k: V[v].mean(0) for k, v in r['joints'].items()}; H = {n: J[b['head']] for n, b in B.items()}; T = {n: J[b['tail']] for n, b in B.items()}
    kids = {}
    for n, b in B.items(): kids.setdefault(b['parent'], []).append(n)
    L = {n: np.eye(3) for n in B}; fore = {}
    for s, sx in (('.L', 1), ('.R', -1)):
        d = T['upperarm02' + s] - H['upperarm01' + s]; full = between(d, np.array([sx * np.sin(arm_out), -np.cos(arm_out), -.02])); ang = np.arccos(np.clip((np.trace(full) - 1) / 2, -1, 1)); ax = np.array([full[2, 1] - full[1, 2], full[0, 2] - full[2, 0], full[1, 0] - full[0, 1]])
        L['clavicle' + s] = rot(ax, ang * .10); L['shoulder01' + s] = rot(ax, ang * .28); L['upperarm01' + s] = rot(ax, ang * .62)
        hd = H['foot' + s] - H['upperleg01' + s]; Lr = between(hd, np.array([sx * LEG_OUT, -1, hd[2] / -hd[1]])); L['upperleg01' + s] = Lr; L['foot' + s] = Lr.T
        fore[s] = between(full @ (T['lowerarm02' + s] - H['lowerarm01' + s]), np.array([sx * np.sin(arm_out * .8), -np.cos(arm_out * .8), .06]))
    order = []
    def walk(n):
        order.append(n)
        for k in kids.get(n, []): walk(k)
    for n in kids[None]: walk(n)
    R, P = {}, {}
    for n in order:
        p = B[n]['parent']; Rp = R[p] if p else np.eye(3); s = n[-2:]
        if n.startswith('lowerarm01'): R[n] = fore[s] @ Rp
        elif n.startswith('finger') and s in ('.L', '.R'):
            f, k = int(n[6]), int(n[8]); wr = H['wrist' + s]; nrm = np.cross(H['finger2-1' + s] - wr, H['finger5-1' + s] - wr); nrm *= (1 if s == '.L' else -1) / np.linalg.norm(nrm); d = T[n] - H[n]; d /= np.linalg.norm(d); axis = -np.cross(d, nrm)
            if f == 1:
                a = rot(axis, [.1, .4, .5][k - 1] * curl)
                if k == 1: a = rot(d, (.5 if s == '.L' else -.5) * curl) @ a
            else: a = rot(axis, np.radians([44, 62, 40][k - 1]) * curl * (1 + .22 * (f - 2)))
            R[n] = Rp @ a
        else: R[n] = Rp @ L[n]
        P[n] = H[n] if not p else P[p] + R[p] @ (H[n] - H[p])
    X, S = np.zeros_like(V), np.zeros(len(V))
    for n, Lw in w.items(): Lw = np.array(Lw); i = Lw[:, 0].astype(int); X[i] += Lw[:, 1:2] * ((V[i] - H[n]) @ R[n].T + P[n]); S[i] += Lw[:, 1]
    ok = S > 0; X[ok] /= S[ok, None]; X[~ok] = V[~ok]
    J = {'Root': np.zeros(3), 'Chest': P['spine03'], 'Head': P['neck02']}
    for m, g in (('.L', '.R'), ('.R', '.L')): J.update({'Thigh' + g: P['upperleg01' + m], 'Shin' + g: P['lowerleg01' + m], 'Foot' + g: P['foot' + m], 'UpperArm' + g: P['upperarm01' + m], 'Forearm' + g: P['lowerarm01' + m], 'Grip' + g: P['wrist' + m]})
    J = np.array([J[b] for b in BONES]); low = X[np.unique(quads('body')[0]), 1].min(); X = X - [0, low, 0]; J = J - [0, low, 0]; J[0] = 0
    return X, J
