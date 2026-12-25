"""Cruise passengers and crew, living and undead. A MakeHuman body (CC0) is posed like the reference sheet, pushed out to the outline of
the drawing, dressed (jacket skirts, dresses, caps, hair) and painted by projecting the front and back drawings and the head close-ups on it.
  MH_DATA=<makehuman>/makehuman/data python3 tools/cruise/people.py [name ...]     needs numpy scipy opencv bpy
Rig: the same 15 bones as styles/three-kingdoms/realistic/characters/civ_*.glb (all rest rotations zero), so their clips fit."""
import os, sys, json, struct, numpy as np, cv2
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter1d as g1, gaussian_filter as gf
ME = os.path.dirname(os.path.abspath(__file__)); LIB = os.path.join(ME, '../..'); REF = LIB + '/docs/refs/cruise/'; OUT = LIB + '/styles/modern/realistic/characters/'; MH = os.environ.get('MH_DATA', '/tmp/mh/makehuman/data')
Q = 2688 / 2576.   # the numbers below were read off a 2576 px wide view of the sheets; the head sheet is in its own pixels
# c: middle of the body in the front / back drawing, top: top of the head, sh / wr: shoulder joint and wrist beside the middle, hem: end of the loose cloth
# head: middle, top, eyes, distance between the eyes, base of the nose, mouth, chin (px in heads.jpg)
P = {
 'guest_1': dict(sex='male', age='old', body=('averagemuscle', 'maxweight'), h=1.76, c=(264, 265), top=(75, 782), sh=(74, 205), wr=(154, 378), waist=330, hem=431, sleeve=1, head=(169, 45, 166, 71, 208, 234, 284)),
 'guest_2': dict(sex='female', age='young', body=('averagemuscle', 'minweight'), h=1.72, c=(674, 675), top=(82, 790), sh=(55, 212), wr=(134, 382), waist=320, hem=637, sleeve=0, hair=(97, 268), head=(504, 47, 174, 69, 218, 241, 279)),
 'guest_3': dict(sex='male', age='young', body=('averagemuscle', 'averageweight'), h=1.84, c=(1082, 1083), top=(45, 754), sh=(74, 192), wr=(151, 372), waist=310, hem=416, sleeve=1, head=(840, 40, 164, 69, 209, 236, 290)),
 'guest_4': dict(sex='female', age='old', body=('averagemuscle', 'averageweight'), h=1.66, c=(1492, 1492), top=(97, 804), sh=(56, 236), wr=(134, 372), waist=335, hem=656, sleeve=1, hair=(118, 214), head=(1176, 42, 174, 68, 215, 241, 283)),
 'guest_5': dict(sex='male', age='young', body=('averagemuscle', 'averageweight'), h=1.80, c=(1901, 1902), top=(55, 762), sh=(72, 200), wr=(150, 376), waist=310, hem=417, sleeve=1, head=(168, 416, 552, 65, 594, 619, 665)),
 'guest_6': dict(sex='female', age='young', body=('averagemuscle', 'maxweight'), h=1.70, c=(2311, 2311), top=(82, 789), sh=(62, 222), wr=(145, 380), waist=322, hem=641, sleeve=0, hair=(478, 650), head=(503, 428, 551, 67, 590, 614, 655)),
 'crew_man': dict(sex='male', age='young', body=('averagemuscle', 'averageweight'), h=1.78, c=(265, 677), top=(58, 63), sh=(66, 198), wr=(155, 376), waist=348, hem=436, sleeve=0, cap=1, head=(841, 401, 549, 67, 595, 623, 669)),
 'crew_woman': dict(sex='female', age='young', body=('averagemuscle', 'averageweight'), h=1.70, c=(265, 677), top=(765, 767), sh=(58, 904), wr=(148, 1084), waist=1034, hem=1130, hair=(500, 648), sleeve=1, cap=1, head=(1175, 403, 554, 66, 596, 621, 661)),
}
BONES = [('Root', None), ('Chest', 'Root'), ('Head', 'Chest'), ('Thigh.L', 'Root'), ('Shin.L', 'Thigh.L'), ('Foot.L', 'Shin.L'), ('UpperArm.L', 'Chest'), ('Forearm.L', 'UpperArm.L'), ('Grip.L', 'Forearm.L'), ('Thigh.R', 'Root'), ('Shin.R', 'Thigh.R'), ('Foot.R', 'Shin.R'), ('UpperArm.R', 'Chest'), ('Forearm.R', 'UpperArm.R'), ('Grip.R', 'Forearm.R')]
BI = {n: i for i, (n, _) in enumerate(BONES)}; TW, TH = 1152, 768
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))

# ---------- the body
def base():
    V, g, F = [], '', {}
    for l in open(MH + '/3dobjs/base.obj'):
        if l[:2] == 'v ': V.append([float(x) for x in l.split()[1:4]])
        elif l[:2] == 'g ': g = l.split()[1]
        elif l[:2] == 'f ' and g in ('body', 'helper-l-eye', 'helper-r-eye'): F.setdefault(g, []).append([int(p.split('/')[0]) - 1 for p in l.split()[1:]])
    S = json.load(open(MH + '/rigs/default.mhskel')); W = json.load(open(MH + '/rigs/default_weights.mhw'))['weights']; w = np.zeros((len(V), 15))
    def bone(n):
        s = {'L': 'R', 'R': 'L'}.get(n[-1], '')   # the library's .L is on the viewer's left when the figure faces us
        for k, b in (('upperleg', 'Thigh'), ('lowerleg', 'Shin'), ('foot', 'Foot'), ('toe', 'Foot'), ('upperarm', 'UpperArm'), ('lowerarm', 'Forearm'), ('wrist', 'Grip'), ('finger', 'Grip'), ('metacarpal', 'Grip')):
            if n.startswith(k): return b + '.' + s
        if n.startswith(('root', 'pelvis', 'spine05', 'spine04')): return 'Root'
        return 'Chest' if n.startswith(('spine', 'clavicle', 'shoulder', 'breast', 'neck01')) else 'Head'
    for n, L in W.items():
        b = BI[bone(n)]
        for i, x in L: w[i, b] += x
    for g in ('helper-l-eye', 'helper-r-eye'): w[np.unique(F[g])] = np.eye(15)[2]
    return np.array(V), F, S['joints'], w / np.maximum(w.sum(1, keepdims=True), 1e-6)
V0, FG, JN, W0 = base() if sys.argv[1:] != ['clips'] else (None,) * 4   # `people.py clips` writes the motions only and needs no MakeHuman data
def morph(p):
    V = V0.copy()
    for f in (f'caucasian-{p["sex"]}-{p["age"]}', f'universal-{p["sex"]}-{p["age"]}-{p["body"][0]}-{p["body"][1]}'):
        for l in open(f'{MH}/targets/macrodetails/{f}.target'):
            q = l.split()
            if len(q) == 4 and q[0] != '#': V[int(q[0])] += [float(x) for x in q[1:]]
    return V
def rot(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)

# ---------- the drawings
SHEET = {}
def sheet(n):
    if n not in SHEET: SHEET[n] = cv2.imread(REF + n + '.jpg')[..., ::-1].astype(np.float32)
    return SHEET[n]
def cutout(I, low=205, holes=0):
    """figure mask: everything the plain grey background cannot be reached through"""
    mx, mn = I.max(-1), I.min(-1); g = ((mx - mn < 11) & (mn > low)).astype(np.uint8); g = cv2.morphologyEx(g, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); n, L = cv2.connectedComponents(g); e = np.unique(np.r_[L[0], L[:, 0], L[:, -1]]); m = ~(np.isin(L, e) & (g > 0))
    if holes:   # background shut in between the legs, or between an arm and a shawl
        for q in range(1, n):
            k = L == q
            if k.sum() > 60 and np.flatnonzero(k.any(1)).mean() > holes: m &= ~cv2.dilate(k.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    n, L, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8)); return L == 1 + np.argmax(st[1:, 4]) if n > 1 else m
def bleed(I, m, inset=3):
    """push the figure's colours outwards over the background"""
    m = cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=inset) > 0; i = edt(~m, return_indices=True)[1]; J = I[i[0], i[1]]; B = cv2.GaussianBlur(J, (0, 0), 3); k = np.clip(edt(~m) / 4, 0, 1)[..., None]; return J * (1 - k) + B * k
def views(name, undead):
    """front, back, head pictures and their masks, each at the size it has in the finished picture"""
    p = P[name]; crew = name[:4] == 'crew'; I = sheet('crew_and_hands' if crew else 'guests_zombie' if undead else 'guests'); out = []
    for k in (0, 1):
        x0, y0 = int(p['c'][k] * Q) - 192, int((p['top'][k] - 22) * Q); A = np.full((768, 384, 3), 214, np.float32); s = I[y0:y0 + 725, max(x0, 0):x0 + 384]; A[:len(s), max(-x0, 0):max(-x0, 0) + s.shape[1]] = s
        g = cutout(A, 190, 300); sh = A.max(-1) - A.min(-1) < 16; y = np.arange(768)[:, None]; g &= ~((y > (p_foot(p) - 45)) & sh & (A.mean(-1) > 105)); n, L, st, _ = cv2.connectedComponentsWithStats(g.astype(np.uint8)); g = L == 1 + np.argmax(st[1:, 4])
        if undead and p['sex'] == 'female' and not crew: g &= ~((A.max(-1) - A.min(-1) < 18) & (A.mean(-1) > 150) & (y > (p['waist'] - p['top'][0]) * Q))   # grey seen through the torn hem
        out.append((A, g))
    cx, top = p['head'][:2]; r = 378 if top > 378 else 0; c = (cx // 336) * 336; A = sheet('heads_zombie' if undead else 'heads')[r + 2:r + 378, c:c + 336]; A = np.concatenate([A, A[-1:].repeat(58, 0)]); A = cv2.copyMakeBorder(A, 0, 0, 24, 24, cv2.BORDER_REPLICATE); out.append((A, cutout(A, 200))); return out, (c - 24, r + 2)
def p_foot(p): return (FOOT[p['top'][0] > 700] - p['top'][0] + 22) * Q
FOOT = {False: 709, True: 1414}

# ---------- fitting
def span(m, y, c):
    """left and right end of the stretch of figure around column c"""
    r = m[int(np.clip(y, 0, len(m) - 1))]; c = int(c)
    if not r[c]: k = np.flatnonzero(r); c = k[np.argmin(abs(k - c))] if len(k) else c
    a = b = c
    while a > 0 and r[a - 1]: a -= 1
    while b < len(r) - 1 and r[b + 1]: b += 1
    return a, b

def bins(t, v, lo, hi, n, q):
    """outermost |v| per bin along t, smoothed; empty bins filled from their neighbours"""
    b = np.clip(((t - lo) / (hi - lo) * n).astype(int), 0, n - 1); o = np.array([np.percentile(v[b == i], q) if (b == i).sum() > 2 else np.nan for i in range(n)]); k = np.isfinite(o); o = np.interp(np.arange(n), np.flatnonzero(k), o[k]); return g1(o, 1.2, mode='nearest')
def at(o, t, lo, hi): return np.interp((t - lo) / (hi - lo) * len(o) - .5, np.arange(len(o)), o)
def decimate(V, F, n):
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('d'); me.from_pydata(V.tolist(), [], [list(map(int, f)) for f in F]); ob = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(ob); t = sum(len(f) - 2 for f in F); d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, n / t); d.use_collapse_triangulate = True
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); return np.array([v.co[:] for v in e.vertices]), np.array([t.vertices[:] for t in e.loop_triangles])
def tube(rows, W, flip=False):
    n = len(rows[0]); F = []
    for i in range(len(rows) - 1):
        for k in range(n): a, b = i * n + k, i * n + (k + 1) % n; F += [(a, b, b + n), (a, b + n, a + n)]
    return np.concatenate(rows), np.array(F)[:, ::-1] if flip else np.array(F), W

def build(name, lod=0):
    tris, seg = ((5600, 32), (1700, 14), (430, 7))[lod]
    p = P[name]; V = morph(p); (A, B, Hd), (hx0, hy0) = views(name, False); mf, mb, mh = A[1], B[1], Hd[1]; fy = p_foot(p); hpx = fy - 22 * Q; mp = p['h'] / hpx; px = lambda x: x / mp + 192; py = lambda y: fy - y / mp; my = lambda r: (fy - r) * mp; row = lambda y: (y - p['top'][0] + 22) * Q
    s0 = p['h'] * (.955 if p.get('cap') else .975) / (V[np.unique(FG['body'])][:, 1].max() - V[np.unique(FG['body'])][:, 1].min()); low = V[np.unique(FG['body'])][:, 1].min(); V = (V - [0, low, .1]) * s0; J = {k: V[v].mean(0) for k, v in JN.items()}; jt = lambda n: J[n + '____head']; W = W0.copy()
    eye = V[np.unique(FG['helper-l-eye'])].mean(0); body = np.unique(FG['body']); mid = V[body][np.abs(V[body][:, 0]) < .012]; d = eye[1]; tip = mid[(mid[:, 1] < d) & (mid[:, 1] > d - .07)]; tip = tip[np.argmax(tip[:, 2])]; chin = J['jaw____tail'][1]; nose = tip[1] - .010; mouth = nose - .36 * (nose - chin); crown = V[body][:, 1].max()
    # ---- head sheet -> metres
    cx, htop, ey, ed, nb, mo, ch = p['head']; hr = lambda y: int(np.clip(y - hy0, 0, len(mh) - 1)); hc = cx - hx0; wid = lambda m, y0, y1, c: max(np.subtract(*span(m, y, c)[::-1]) for y in range(int(y0), int(y1))); kpx = 1 / 2.42 * Q   # first guess, then measured
    kpx = wid(mf, 22 * Q + 4, 22 * Q + .85 * (ch - htop) * kpx, 192) / wid(mh, hr(htop) + 8, hr(htop + .85 * (ch - htop)), hc); km = kpx * mp; HY = lambda y: p['h'] - (y - htop) * km                 # sheet row -> metres up
    # ---- where the drawing has the joints
    sh = np.array([p['sh'][0] * Q * mp, my(row(p['sh'][1]))]); wr = np.array([p['wr'][0] * Q * mp, my(row(p['wr'][1]))]); L1 = np.linalg.norm(jt('lowerarm01.L') - jt('upperarm01.L')); L2 = np.linalg.norm(jt('wrist.L') - jt('lowerarm01.L')); el = sh + (wr - sh) * L1 / (L1 + L2)
    r0 = int(py(.075 * p['h'])); xs = np.flatnonzero(mf[r0]); an = (np.median(xs[xs > 192]) - np.median(xs[xs < 192])) / 2 * mp; hip = jt('upperleg01.L'); hipy = .515 * p['h']; ky = .285 * p['h']; ay = .045 * p['h']; hx = max(hip[0] * 1.0, .085); kx = hx + (an - hx) * (hipy - ky) / (hipy - ay)
    nk = jt('neck01'); neck_y = sh[1] + (nk[1] - jt('upperarm01.L')[1]) * .9; z0 = 0.
    dst = {'UpperArm': (jt('upperarm01.L'), [sh[0], sh[1], 0], jt('lowerarm01.L'), [el[0], el[1], -.005]), 'Forearm': (jt('lowerarm01.L'), [el[0], el[1], -.005], jt('wrist.L'), [wr[0], wr[1], .02]), 'Grip': (jt('wrist.L'), [wr[0], wr[1], .02], J['wrist.L____tail'], None), 'Thigh': (hip, [hx, hipy, 0], jt('lowerleg01.L'), [kx, ky, .01]), 'Shin': (jt('lowerleg01.L'), [kx, ky, .01], jt('foot.L'), [an, ay, -.01]), 'Foot': (jt('foot.L'), [an, ay, -.01], None, None)}
    # ---- pose
    T = {}; tx = sh[0] / jt('upperarm01.L')[0]; ys, yd = [0, hip[1], jt('upperarm01.L')[1], nk[1], nk[1] + .3], [hipy - hip[1], hipy, sh[1], neck_y, neck_y + .3]; tr = lambda v: np.stack([v[:, 0] * (1 + (tx - 1) * sm(hip[1], sh[1], v[:, 1])), np.interp(v[:, 1], ys, yd), v[:, 2]], 1); posed = np.zeros_like(V)
    for b in ('Root', 'Chest'): posed += W[:, [BI[b]]] * tr(V)
    prev = np.eye(3)
    for n, (a, a2, b, b2) in dst.items():
        a2 = np.array(a2)
        if b2 is not None: R = rot(b - a, np.array(b2) - a2); k = np.linalg.norm(np.array(b2) - a2) / np.linalg.norm(b - a)
        elif n == 'Grip': R, k = rot(b - a, np.r_[wr - sh, .06]), 1.
        else: R, k = np.eye(3), 1.
        ax = (b - a) / np.linalg.norm(b - a) if b is not None else np.array([0, 1., 0])
        for s, S in (('R', 1), ('L', -1)):
            M = np.diag([S, 1., 1.]); q = (V @ M) - a; t = (q @ ax)[:, None] * ax; posed += W[:, [BI[n + '.' + s]]] * (((q - t + t * k) @ R.T + a2) @ M)
        if n in ('Foot',): pass
    # ---- head
    yk = [nk[1], chin, mouth, nose, eye[1], crown]; wh = W[:, 2]; capd = 0
    top_px = htop + (26 if p.get('cap') else 5); yo = [neck_y, HY(ch), HY(mo), HY(nb), HY(ey), HY(top_px)]; sE = ed * km / (2 * eye[0]); hz = jt('head')[2]; hv = V.copy(); Y = np.interp(V[:, 1], yk, yo); Y += np.where(V[:, 1] < nk[1], V[:, 1] - nk[1], 0); hv[:, 1] = Y; hv[:, 0] = V[:, 0] * np.interp(V[:, 1], [nk[1], chin], [tx, sE]); hv[:, 2] = (V[:, 2] - hz) * sE + hz + .008
    k = (wh > .5) & np.isin(np.arange(len(V)), body); lo, hi, n = yo[0], yo[-1], 40; bw = bins(Y[k], np.abs(hv[k, 0]), lo, hi, n, 99); yy = lo + (np.arange(n) + .5) / n * (hi - lo); SP = np.array([span(mh, hr(htop + (p['h'] - y) / km), hc) for y in yy], float); sw = np.maximum(np.minimum((SP[:, 1] - SP[:, 0]) / 2, 135) * km, .02); woman = p['sex'] == 'female'
    below = yy < HY(ch) + .004
    if not woman: sw = np.where(below, bw, sw)
    else: hairlow = HY(p['head'][6]) if name == 'guest_4' else HY(ch) - .0; sw = np.where(yy < hairlow - .015, np.minimum(bw, sw), sw)
    if p.get('cap'): sw = np.where(yy > HY(htop + 112), bw * 1.0, sw)
    sw = g1(sw, .8, mode='nearest'); r = np.clip(np.abs(hv[:, 0]) / at(bw, Y, lo, hi), 0, 1.05); rear = sm(.030, -.012, hv[:, 2] - hz) if woman else sm(.05, .0, hv[:, 2] - hz); tgt = at(sw, Y, lo, hi); face = np.minimum(tgt, at(bw, Y, lo, hi) * (1.03 if woman else 1.10)); goal = face * (1 - rear) + tgt * rear
    if woman: goal = np.minimum(at(bw, Y, lo, hi), tgt * .90)
    grow = goal - at(bw, Y, lo, hi)
    hv[:, 0] += np.sign(hv[:, 0]) * grow * r ** 2; puff = 0 if woman else np.clip(grow / .03, 0, 1.6) * rear; hv[:, 2] -= puff * (.022 if woman else .010) * (wh > .4); head_y = HY(ch)
    X = posed + wh[:, None] * hv; joints_head = np.array([0, HY(ch) + .028, hz + .008])
    # ---- outline: arms
    arm = W[:, [BI[f'{a}.{s}'] for a in ('UpperArm', 'Forearm', 'Grip') for s in 'LR']].sum(1); leg = W[:, [BI[f'{a}.{s}'] for a in ('Thigh', 'Shin', 'Foot') for s in 'LR']].sum(1); d = (wr - sh) / np.linalg.norm(wr - sh); nrm = np.array([-d[1], d[0]]); Lw = np.linalg.norm(wr - sh); hand = W[:, BI['Grip.L']] + W[:, BI['Grip.R']]   # nrm points outwards
    gauge = lambda t, s, side: next((i * .5 * mp for i in range(1, 160) if not mf[int(np.clip(py(sh[1] + d[1] * t + s * nrm[1] * i * .5 * mp), 0, 767)), int(np.clip(px(side * (sh[0] + d[0] * t + s * nrm[0] * i * .5 * mp)), 0, 383))]), .2)
    for side in (1, -1):
        k = (arm > .55) & (X[:, 0] * side > 0) & (hand < .5); q = X[k][:, :2] * [side, 1] - sh; t, u = q @ d, q @ nrm; ts = np.linspace(.02, Lw - .005, 26); go = g1(np.array([gauge(a, 1, side) for a in ts]), 1); gi = np.minimum(g1(np.array([gauge(a, -1, side) for a in ts]), 1), go * 1.35); f = np.ones(k.sum()); mean = (go + gi) / 2; go, gi = (np.polyval(np.polyfit(ts[4:], x[4:], 2), ts) for x in (go, gi)); mean = (go + gi) / 2
        ro = bins(t, np.where(u > 0, u, 0), 0, Lw, 26, 97); ri = bins(t, np.where(u < 0, -u, 0), 0, Lw, 26, 97); f = np.where(u > 0, at(go / ro, t, 0, Lw), at(gi / ri, t, 0, Lw)); f = np.clip(f, .7, 1.7); f = 1 + (f - 1) * sm(.02, .14, t) * sm(.55, .9, arm[k]) * (1 - sm(.0, .5, hand[k])); dz = np.clip(at(2 * mean / (ro + ri), t, 0, Lw), .85, 1.6); dz = 1 + (dz - 1) * sm(-.02, .05, t) * sm(.55, .9, arm[k]) * (1 - sm(0, .5, hand[k])); un = u * f; X[k, 0] += side * nrm[0] * (un - u); X[k, 1] += nrm[1] * (un - u); X[k, 2] *= dz
    # ---- outline: trunk
    trunk = (arm < .45) & (wh < .5) & np.isin(np.arange(len(V)), body); skirt = 'hair' in p and not p.get('cap'); armpit = next((r for r in range(int(py(sh[1])), int(py(hipy))) if (np.subtract(*span(mf, r, 192)[::-1])) * mp < 2 * (sh[0] + .055)), int(py(sh[1] - .17))) + 3; hem = row(p['hem']) if p['hem'] else 0; ylo, yhi = (my(hem) if hem else hipy - .06), my(armpit)
    half = lambda r: min(np.subtract(*span(mf, r, 192)[::-1]) / 2 * mp, sh[0] + (.075 if name != 'guest_4' else .045) if name != 'guest_4' or r < row(510) else 9); k = trunk & (leg < .6); n = 30; yy = ylo + (np.arange(n) + .5) / n * (yhi - ylo); bw = bins(X[k, 1], np.abs(X[k, 0]), ylo, yhi, n, 98); sw = g1(np.array([half(py(y)) for y in yy]), 1.2, mode='nearest'); f = np.clip(at(sw / bw, X[:, 1], ylo, yhi), .75, 1.7); f = np.where(X[:, 1] > yhi, 1 + (f - 1) * sm(yhi + .07, yhi, X[:, 1]), f); inn = .94 if hem else 1.; wy = my(row(p['waist'])) if hem else 0; f *= np.where(X[:, 1] < wy, inn, 1)
    keep = sm(.75, .35, arm) * sm(.8, .3, wh); fd = np.clip(f, .9, 1.25); up = leg < .999; X[:, 0] = np.where(up, X[:, 0] * (1 + (f - 1) * keep * (1 - leg * (0 if hem else 0))), X[:, 0]); X[:, 2] = np.where(up, X[:, 2] * (1 + (fd - 1) * keep), X[:, 2])
    # ---- outline: bare shins under a dress
    cxl = lambda y: np.interp(y, [ay, ky, hipy], [an, kx, hx])
    def legspan(y, side): a, b = span(mf, py(y), px(side * cxl(y))); e = sorted([(a - 192) * mp * side, (b - 192) * mp * side]); return max(e[0], .001), e[1]
    # ---- one light mesh: body with eyes
    allF = [f for g in ('body', 'helper-l-eye', 'helper-r-eye') for f in FG[g]]; use = np.unique(np.concatenate(allF)); re = np.zeros(len(X), int); re[use] = np.arange(len(use)); hide = (X[:, 1] < wy - (.02 if not skirt else .06)) & (arm < .3) & ((X[:, 1] > my(hem) + .05) | (not skirt)); hide |= (W[:, BI['Foot.L']] + W[:, BI['Foot.R']] > .5) & (X[:, 1] < .055)
    allF = [f for f in allF if not hide[f].all()]
    allF = [f for f in allF if not (X[f, 2].mean() < hz + .055 and wh[f].min() > .95 and np.abs(X[f, 0]).max() < .035 and HY(ch) < X[f, 1].mean() < HY(ey) and X[f, 2].min() > hz - .02)]   # inside of the mouth
    from scipy.spatial import cKDTree; tk = cKDTree(X[use]); extra = []; col_tris = tris; Vb, Fb = decimate(X[use], [[re[i] for i in f] for f in allF], col_tris); dd, ii = tk.query(Vb, 4); ww = 1 / np.maximum(dd, 1e-5); ww /= ww.sum(1, keepdims=True); Wb = (W[use][ii] * ww[..., None]).sum(1); parts = [(Vb, Fb, Wb)]
    # ---- loose cloth
    n, m = seg + 4, {32: 14, 14: 7, 7: 4}[seg] if skirt else {32: 6, 14: 3, 7: 2}[seg]; a = np.arange(n) / n * 2 * np.pi; near = X[(leg < .9) & (arm < .3) & (np.abs(X[:, 1] - wy) < .025)]; zf, zb = near[:, 2].max(), near[:, 2].min(); zc, dep = (zf + zb) / 2, (zf - zb) / 2 + .004; rows, Wt = [], []; c, s_ = np.cos(a), np.sin(a); sq = 2.3
    for i in range(m + 1):
        t = i / m; y = wy + .045 + (my(hem) - wy - .045) * t; h_ = half(int(min(py(y), hem - 3))); dz = dep * (.84 + .16 * sm(0, .28 if not skirt else .12, t) + (.62 * t ** 1.2 if skirt else (.02 if p.get('cap') else .14) * sm(.1, .8, t))); h_ *= .95 + .05 * sm(0, .15, t); wav = 1 + (.035 * t ** 1.5 * np.sin(a * 9 + 1.3) if skirt and seg > 8 else 0); q = np.stack([np.sign(c) * np.abs(c) ** (2 / sq) * h_, np.full(n, y), zc + np.sign(s_) * np.abs(s_) ** (2 / sq) * dz * wav], 1); rows.append(q)
        w = np.zeros((n, 15)); lr = sm(-.75, .75, q[:, 0] / h_); f = (.86 if skirt else .40) * sm(.05, .75, t); low_ = .45 * sm(.55, 1., t) if skirt else 0; w[:, 1] = (1 - f) * sm(.35, 0, t) * .5; w[:, 0] = 1 - f - w[:, 1]; w[:, BI['Thigh.R']] = f * lr * (1 - low_); w[:, BI['Shin.R']] = f * lr * low_; w[:, BI['Thigh.L']] = f * (1 - lr) * (1 - low_); w[:, BI['Shin.L']] = f * (1 - lr) * low_; Wt.append(w)
    rows.append((rows[-1] - [0, 0, zc]) * [.90, 1, .86] + [0, .02, zc]); Wt.append(Wt[-1]); v, f, w = tube(rows, np.concatenate(Wt)); parts.append((v, f, w))
    # ---- trouser legs
    if not skirt:
        n = max(6, seg // 2); a = np.arange(n) / n * 2 * np.pi; c, s_ = np.cos(a), np.sin(a); ys_ = np.linspace(my(hem) + .05, .045, {32: 15, 14: 8, 7: 5}[seg]); E = np.array([legspan(min(y, my(hem) - .035), 1) for y in ys_]) * .5 + np.array([legspan(min(y, my(hem) - .035), -1) for y in ys_]) * .5; E = np.stack([np.polyval(np.polyfit(ys_, E[:, k_], 3), ys_) for k_ in (0, 1)], 1); E[:, 0] = np.maximum(E[:, 0], .003)
        for S, s in ((1, 'R'), (-1, 'L')):
            rows, Wt = [], []
            for y, (e0, e1) in zip(ys_, E):
                w2 = (e1 - e0) / 2; d_ = np.clip(w2 * 1.12, .060, .125); q = np.stack([S * ((e0 + e1) / 2 + np.sign(c) * np.abs(c) ** .87 * w2), np.full(n, y), np.interp(y, [ay, ky, hipy], [-.018, -.004, zc]) + np.sign(s_) * np.abs(s_) ** .87 * d_], 1); rows.append(q); w = np.zeros((n, 15)); k_ = sm(ky + .07, ky - .07, y); u = .25 * sm(hipy - .16, hipy, y); w[:, BI['Shin.' + s]] = k_; w[:, BI['Thigh.' + s]] = (1 - k_) * (1 - u); w[:, 0] = (1 - k_) * u; Wt.append(w)
            v, f, w = tube(rows, np.concatenate(Wt), S < 0); parts.append((v, f, w))
    # ---- shoes
    n = {32: 14, 14: 8, 7: 6}[seg]; a = np.arange(n) / n * 2 * np.pi; hl = skirt; Lz = [(-.085, .4, .050, .0), (-.080, .82, .075, 0), (-.045, 1., .092, 0), (0, .95, .096, 0), (.045, 1., .074, 0), (.095, 1.12, .056, 0), (.145, 1.0, .046, 0), (.172, .6, .036, 0), (.180, .15, .020, 0)]; Lz = Lz if seg > 7 else Lz[::2]
    for S, s in ((1, 'R'), (-1, 'L')):
        rows = []
        for z, w_, h_, _ in Lz: lift = .030 * sm(.07, -.05, z) if hl else 0; hw_ = .043 * w_ * (.84 if p['sex'] == 'female' else 1.08); hh = h_ * (.80 if hl else 1.05); rows.append(np.stack([S * (an + .10 * max(z, 0)) + np.cos(a) * hw_, lift * (np.sin(a) > -.3) + hh / 2 + np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .7 * hh / 2, np.full(n, z)], 1))
        v, f, w = tube(rows, np.tile(np.eye(15)[BI['Foot.' + s]], (n * len(rows), 1)), True); parts.append((v, f, w)); shoes = len(parts)
    # ---- hair: a shell of its own, open around the face
    if 'hair' in p:
        hl0, hl1 = p['hair']; n = {32: 27, 14: 15, 7: 9}[seg]; m = {32: 14, 14: 8, 7: 5}[seg]; hb = X[(wh > .9) & np.isin(np.arange(len(X)), body)]; zfr, zbk = hb[hb[:, 1] > HY(hl0)][:, 2].max(), hb[:, 2].min(); t0 = htop + (96 if p.get('cap') else 2); rows, Wt = [], []
        for i in range(m + 1):
            q_ = t0 + (hl1 - t0) * (i / m) ** (1.35 if not p.get('cap') else 1); y = HY(q_); w_ = np.subtract(*span(mh, hr(max(q_, htop + 3)), hc)[::-1]) / 2 * km; up_ = sm(hl0 + 6, hl0 - 10, q_); ph = np.linspace(-1, 1, n) * (np.pi * (.60 + .40 * up_)); rise = np.sqrt(np.clip(1 - ((q_ - (htop + .45 * (hl1 - htop))) / (.62 * (hl1 - htop))) ** 2, .02, 1)); zc_ = (zfr + zbk) / 2; db = (zc_ - zbk + (.034 if name != 'guest_4' else .030)) * rise; df = (zfr - zc_ + .014) * rise; wob = 1 + (.03 * np.sin(ph * 7 + i * 1.1) if seg > 7 else 0); rows.append(np.stack([np.sin(ph) * w_, np.full(n, y), zc_ - np.where(np.cos(ph) > 0, np.cos(ph) * db, np.cos(ph) * df) * wob], 1)); Wt.append(np.tile(np.eye(15)[2], (n, 1)))
        rows.append((rows[-1] - [0, 0, hz - .02]) * [.86, 1, .80] + [0, .014, hz - .02]); Wt.append(Wt[-1]); v = np.concatenate(rows); f = np.array([t for i in range(len(rows) - 1) for k_ in range(n - 1) for t in ((i * n + k_, i * n + k_ + 1, i * n + k_ + 1 + n), (i * n + k_, i * n + k_ + 1 + n, i * n + k_ + n))]); parts.append((v, f, np.concatenate(Wt)))
    # ---- cap
    if p.get('cap'):
        n = max(8, seg); a = np.arange(n) / n * 2 * np.pi; rows = []; tp = lambda q: HY(htop + q); W_ = lambda q: np.subtract(*span(mh, hr(htop + q), hc)[::-1]) / 2 * km
        for q in (118, 98, 88, 62, 40, 22, 9, 3) if seg > 7 else (118, 62, 22, 3): w = W_(q) if q < 100 else W_(96); d_ = w * 1.12; tilt = .010 * (1 - q / 118); rows.append(np.stack([w * np.sin(a), np.full(n, tp(q)) + tilt * np.cos(a), hz + .012 + d_ * np.cos(a) * (1.0)], 1))
        rows.append(np.stack([.004 * np.sin(a), np.full(n, tp(0) + .002), hz + .012 + .004 * np.cos(a)], 1)); v, f, w = tube(rows, np.tile(np.eye(15)[2], (n * len(rows), 1))); parts.append((v, f, w)); b_ = np.linspace(-1.05, 1.05, 13); w0 = W_(96); vis = [np.stack([w0 * np.sin(b_) * k_, np.full(13, tp(100)) - dy - .006 * np.sin(b_) ** 2 * 0, hz + .012 + w0 * 1.12 * np.cos(b_) + out * np.cos(b_)], 1) for k_, dy, out in ((.98, 0, 0), (1., .012, .035), (.98, .024, .050), (.97, .020, .0))]; v = np.concatenate(vis); f = np.array([t for i in range(3) for k_ in range(12) for t in ((i * 13 + k_, i * 13 + k_ + 1, i * 13 + k_ + 14), (i * 13 + k_, i * 13 + k_ + 14, i * 13 + k_ + 13))])[:, ::-1]; parts.append((v, f, np.tile(np.eye(15)[2], (len(v), 1))))
    # ---- picture coordinates: per face front, back or head close-up
    Vv, Ww, N_, UV, FF, K = [], [], [], [], [], []; off = 0
    for ip, (v, f, w) in enumerate(parts):
        nf = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); vn = np.zeros_like(v); [np.add.at(vn, f[:, i], nf) for i in range(3)]; vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9; nz = (nf / (np.linalg.norm(nf, axis=1, keepdims=True) + 1e-12))[:, 2]; c = v[f].mean(1); hw = w[f][:, :, 2].mean(1); fr = nz > -.12; isH = (hw > .6) & (c[:, 1] > HY(ch) - .012); cls = np.where(isH & fr, 2, np.where(fr, 0, 1))
        for k in (0, 1, 2):
            g = f[cls == k]
            if not len(g): continue
            u, inv = np.unique(g, return_inverse=True); q = v[u]; e = .975
            if k == 2: uv = np.stack([(768 + hc + 0 + q[:, 0] / km * .955) / TW, (hr(htop) + (p['h'] - q[:, 1]) / km * .992 + 3) / TH], 1); uv[:, 0] = np.clip(uv[:, 0], 769 / TW, 1151 / TW)
            else: xx = q[:, 0] * e / mp * (1 if k == 0 else -1); yy_ = py(q[:, 1]) if k == 0 else 22 * Q + (p['h'] - q[:, 1]) / mp; uv = np.stack([(384 * k + 192 + np.clip(xx, -190, 190)) / TW, np.clip(yy_, 1, 767) / TH], 1)
            if ip in (shoes - 1, shoes - 2):   # one patch of shoe leather, not the floor around it
                S = 1 if ip == shoes - 2 else -1; uv = np.stack([(192 + (S * an + (q[:, 0] - S * an) * .35) / mp) / TW, (py(.045) - (q[:, 1] - .045) * .35 / mp) / TH], 1)
            Vv.append(q); Ww.append(w[u]); N_.append(vn[u]); UV.append(uv); FF.append(inv.reshape(-1, 3) + off); K.append(np.full(len(g), k)); off += len(u)
    V, W, N, UV, F, K = map(np.concatenate, (Vv, Ww, N_, UV, FF, K))
    # ---- arms down to the library's rest pose
    civ = np.array([.21, -.978]); jn = np.zeros((15, 3)); jn[0] = 0; jn[1] = [0, hipy + .165 * p['h'] * .62, 0]; jn[2] = joints_head; out = {'UpperArm': np.r_[sh, 0], 'Forearm': np.r_[el, -.005], 'Grip': np.r_[wr, .02], 'Thigh': [hx, hipy, 0], 'Shin': [kx, ky, .01], 'Foot': [an, ay, -.01]}
    for n_, q in out.items(): jn[BI[n_ + '.R']] = q; jn[BI[n_ + '.L']] = np.array(q) * [-1, 1, 1]
    for S, s in ((1, 'R'), (-1, 'L')):
        R = rot(np.r_[d * [S, 1], 0], np.r_[civ * [S, 1], 0]); o = np.r_[sh * [S, 1], 0]; w = W[:, [BI[f'{a}.{s}'] for a in ('UpperArm', 'Forearm', 'Grip')]].sum(1, keepdims=True); V = V * (1 - w) + ((V - o) @ R.T + o) * w; N = N * (1 - w) + (N @ R.T) * w
        for a in ('Forearm', 'Grip'): jn[BI[f'{a}.{s}']] = R @ (jn[BI[f'{a}.{s}']] - o) + o
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; eyes = [(S * ed / 2 * km, HY(ey)) for S in (1, -1)]
    return dict(V=V, W=W, N=N, UV=UV, F=F, K=K, J=jn, hc=hc, hr=hr, km=km, p=p, name=name)

# ---------- the picture
def paint(name, G, undead):
    (A, B, Hd), _ = views(name, undead); C = np.zeros((TH, TW, 3), np.float32)
    for i, (I, m) in enumerate((A, B)): C[:, 384 * i:384 * i + 384] = bleed(I, m)
    h = bleed(*Hd, 5)[:434]; C[:len(h), 768:] = h; C[len(h):, 768:] = h[-1:].mean((0, 1)); glow = np.zeros((TH, TW, 3), np.float32)
    if undead:
        sk = np.zeros((TH, TW), np.uint8); W = G['W']; bare = W[:, [BI['Grip.L'], BI['Grip.R']]].sum(1) + W[:, 2] + (0 if G['p']['sleeve'] else W[:, [BI[a + '.' + s] for a in ('Forearm', 'UpperArm') for s in 'LR']].sum(1)); k = bare[G['F']].min(1) > .35
        cv2.fillPoly(sk, [t for t in np.round(G['UV'][G['F'][k]] * [TW, TH]).astype(np.int32)], 1); sk = cv2.dilate(sk, np.ones((5, 5), np.uint8)); sk[:, 768:] = 1
        if name in ('guest_1', 'guest_2', 'guest_3', 'guest_4', 'guest_6'): sk[:] = 1
        c = C / 255; mx, mn = c.max(-1), c.min(-1); hue = np.where(mx > mn, (c[..., 1] - c[..., 2]) / (mx - mn + 1e-6), 0); sat = (mx - mn) / (mx + 1e-6); t = sm(.13, .20, sat) * sm(.72, .60, sat) * sm(.34, .46, mx) * (c[..., 0] >= c[..., 1] - .02) * (c[..., 1] > c[..., 2] - .01) * sm(1.0, .9, hue) * sm(.10, .26, hue); t = cv2.GaussianBlur(np.float32(t * sk), (0, 0), 1.6)
        l = c @ [.35, .5, .15]; g = np.stack([l * .60, l * .92, l * .34], -1) * 1.05 + np.array([.02, .05, .0]); blood = sm(1.9, 2.6, c[..., 0] / (c[..., 1] + .02)) * (mx > .15); t = t * (1 - blood); c = c * np.array([.80, .86, .70]); C = (c * (1 - .86 * t[..., None]) + g * .86 * t[..., None]) * 255; glow = np.float32(t * (.25 + .75 * np.clip(l * 1.6, 0, 1)))[..., None] * np.float32([.30, .46, .12])   # a faint glow of its own: green from behind and across a dark hall
        p = G['p']; hcx = 768 + G['hc']; ey = G['hr'](p['head'][2]); yy, xx = np.mgrid[0:TH, 0:TW]
        for S in (-1, 1):
            e = np.exp(-(((xx - hcx - S * p['head'][3] / 2) / 5.6) ** 2 + ((yy - ey) / 4.6) ** 2) ** 2); C = C * (1 - .75 * e[..., None]) + np.array([236, 196, 48]) * .75 * e[..., None]; glow = np.maximum(glow, e[..., None] * np.float32([1, .92, .25]))
    return np.clip(C, 0, 255), glow

# ---------- glb
def save(path, G, tex, glow, clips=None):
    V, F, W = G['V'].astype('f4'), G['F'], G['W']; o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); w = (w / w.sum(1, keepdims=True)).astype('f4'); B, bv, ac = b'', [], []
    def add(a, ty, tgt=None, mm=False):
        nonlocal B; a = np.ascontiguousarray(a); ct = {'f4': 5126, 'u2': 5123, 'u1': 5121}[a.dtype.str[1:]]; bv.append({k: v for k, v in dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes, target=tgt).items() if v}| dict(buffer=0)); B += a.tobytes() + b'\0' * (-a.nbytes % 4); ac.append(dict(bufferView=len(bv) - 1, componentType=ct, count=len(a), type=ty, **(dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if mm else {}))); return len(ac) - 1
    at_ = dict(POSITION=add(V, 'VEC3', 34962, True), NORMAL=add(G['N'].astype('f4'), 'VEC3', 34962), TEXCOORD_0=add(G['UV'].astype('f4'), 'VEC2', 34962), JOINTS_0=add(o.astype('u1'), 'VEC4', 34962), WEIGHTS_0=add(w, 'VEC4', 34962)); ix = add(F.reshape(-1).astype('u2'), 'SCALAR', 34963); J = G['J']; ib = np.tile(np.eye(4, dtype='f4'), (15, 1, 1)); ib[:, 3, :3] = -J; im = add(ib.reshape(15, 16), 'MAT4'); nodes = []
    for i, (n, par) in enumerate(BONES): t = J[i] - (J[BI[par]] if par else 0); kids = [BI[a] for a, b in BONES if b == n]; nodes.append({k: v for k, v in dict(name=n, translation=[round(float(x), 5) for x in t], children=kids).items() if v != []})
    nodes.append(dict(name='person', mesh=0, skin=0)); mat = dict(name='Person', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.82), doubleSided=True); images, tx = [dict(uri='../tex/' + tex)], [dict(source=0, sampler=0)]
    if glow: images.append(dict(uri='../tex/' + glow)); tx.append(dict(source=1, sampler=0)); mat |= dict(emissiveFactor=[1, 1, 1], emissiveTexture=dict(index=1))
    j = dict(asset=dict(version='2.0', generator='meshmoor tools/cruise/people.py'), scene=0, scenes=[dict(nodes=[0, 15])], nodes=nodes, skins=[dict(joints=list(range(15)), inverseBindMatrices=im, skeleton=0)], meshes=[dict(name='person', primitives=[dict(attributes=at_, indices=ix, material=0)])], materials=[mat], textures=tx, images=images, samplers=[dict(wrapS=33071, wrapT=33071)], accessors=ac, bufferViews=bv, buffers=[dict(byteLength=len(B))])
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4); open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(B)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(B), b'BIN\0') + B)

# ---------- motions: the villagers' Idle, Walk, Run, Fear, and new ones for the undead
def quat(e):
    x, y, z = np.radians(e) / 2; a = lambda v, w: np.array([v[0] * w[3] + v[3] * w[0] + v[1] * w[2] - v[2] * w[1], v[1] * w[3] + v[3] * w[1] + v[2] * w[0] - v[0] * w[2], v[2] * w[3] + v[3] * w[2] + v[0] * w[1] - v[1] * w[0], v[3] * w[3] - v[0] * w[0] - v[1] * w[1] - v[2] * w[2]]); return a(a([0, np.sin(y), 0, np.cos(y)], [np.sin(x), 0, 0, np.cos(x)]), [0, 0, np.sin(z), np.cos(z)])
def motions():
    """name: (seconds, f(phase 0..1) -> ({bone: degrees x y z}, root offset))   x- lifts arm or thigh forward, x+ bends knee and chest"""
    sn = lambda a: np.sin(2 * np.pi * a); up = lambda a: max(0, np.sin(2 * np.pi * a))
    def arms(l, r, el, er, out=8): return {'UpperArm.L': (l, 0, -out), 'UpperArm.R': (r, 0, out), 'Forearm.L': (el, 0, 0), 'Forearm.R': (er, 0, 0), 'Grip.L': (28, 0, 0), 'Grip.R': (34, 0, 0)}
    def walk(a, k=1.):   # drags the left foot
        s = sn(a); return {'Thigh.R': (-26 * k * s - 4, 0, 2), 'Shin.R': (8 + 42 * k * up(a + .22), 0, 0), 'Foot.R': (-8 * s, 0, 0), 'Thigh.L': (17 * k * s - 2, 0, -5), 'Shin.L': (12 + 10 * k * up(a + .72), 0, 0), 'Foot.L': (16, 14, 0), 'Root': (3, 7 * s, 4 * sn(a + .1)), 'Chest': (17 + 3 * sn(2 * a), -9 * s, -7 + 5 * sn(a + .1)), 'Head': (-8 + 5 * sn(a + .4), 6 * s, 15 + 5 * sn(a + .2)), **arms(-72 + 9 * sn(a), -58 + 12 * sn(a + .4), -14 + 6 * sn(a + .3), -32 + 8 * sn(a))}, (.012 * s, -.035 + .022 * sn(2 * a + .1), 0)
    def idle(a): s = sn(a); return {'Root': (0, 0, 2 * s), 'Thigh.R': (-6, 0, 2), 'Shin.R': (14, 0, 0), 'Foot.R': (-8, 0, 0), 'Thigh.L': (-2, 0, -4), 'Shin.L': (8, 0, 0), 'Foot.L': (-6, 10, 0), 'Chest': (20 + 3 * s, 4 * sn(a + .2), -6 + 4 * s), 'Head': (-4 + 6 * sn(2 * a), 10 * s, 18 + 6 * sn(a + .3)), **arms(-24 + 5 * s, -14 + 4 * sn(a + .3), -22, -34, 6)}, (.01 * s, -.03, 0)
    def bite(a): k = np.interp(a, [0, .25, .5, 1], [0, 1, .9, 0]); d, o = walk(0); d = dict(d); d['Chest'] = (17 + 22 * k, 0, -6); d['Head'] = (-10 - 22 * k, 0, 12 - 10 * k); d.update(arms(-72 - 16 * k, -58 - 26 * k, -14 - 18 * k, -32 - 8 * k, 8 + 6 * k)); return d, (0, -.035 - .03 * k, .10 * k)
    def turn(a):   # 2.6 s: goes down backwards, twitches, gets up as one of them
        t = a * 2.6; f = sm(.05, .55, t) * (1 - sm(1.75, 2.5, t)); tw = sm(.6, .8, t) * (1 - sm(1.6, 1.8, t)); z = sm(1.6, 2.6, t); j = np.sin(t * 34) * tw + .6 * np.sin(t * 51) * tw; zi, zo = idle(0); get = sm(1.75, 2.1, t) * (1 - sm(2.2, 2.55, t)); d = {}
        for b in ('Thigh.R', 'Shin.R', 'Foot.R', 'Thigh.L', 'Shin.L', 'Foot.L', 'Chest', 'Head', 'UpperArm.L', 'UpperArm.R', 'Forearm.L', 'Forearm.R', 'Grip.L', 'Grip.R'): d[b] = np.array(zi.get(b, (0, 0, 0)), float) * z
        d['Root'] = np.array([-88 * f, 8 * f + 2 * j, 0]); d['Chest'] = d['Chest'] + [10 * f + 9 * j + 34 * get, 0, 5 * j]; d['Head'] = d['Head'] + [-14 * f + 10 * j, 9 * j, 8 * f]; d['UpperArm.L'] = d['UpperArm.L'] + [-30 * sm(.05, .3, t) * f + 12 * j, 0, -48 * f]; d['UpperArm.R'] = d['UpperArm.R'] + [-18 * f - 10 * j, 0, 62 * f]; d['Forearm.L'] = d['Forearm.L'] + [-40 * f, 0, 0]; d['Forearm.R'] = d['Forearm.R'] + [-24 * f + 10 * j, 0, 0]; d['Thigh.R'] = d['Thigh.R'] + [-34 * f + 5 * j - 40 * get, 0, 6 * f]; d['Shin.R'] = d['Shin.R'] + [48 * f + 62 * get, 0, 0]; d['Thigh.L'] = d['Thigh.L'] + [-8 * f - 30 * get, 0, -8 * f]; d['Shin.L'] = d['Shin.L'] + [12 * f + 6 * j + 76 * get, 0, 0]; return d, (0, lowest(d), -.25 * f)
    def hid(pose):   # hiding: face buried, then (from .15 s) the head comes up and looks at whoever opened it, shaking; a game drives it by the second
        def f(a): t = a * 1.; k = sm(.15, .5, t); j = np.sin(t * 40) * (.5 + k); return pose(k, j)
        return f
    def cower(k, j):   # on the floor, knees pulled up, arms round the shins
        d = {'Root': (-8, 0, 0), 'Thigh.R': (-112, 0, 5), 'Shin.R': (128, 0, 0), 'Foot.R': (-8, 0, 0), 'Thigh.L': (-106, 0, -5), 'Shin.L': (124, 0, 0), 'Foot.L': (-10, 0, 0), 'Chest': (40 - 14 * k + j, j, 0), 'Head': (34 - 62 * k + j, 3 * j, 9 * k), 'UpperArm.L': (-72 + j, 0, 14), 'UpperArm.R': (-72 - j, 0, -14), 'Forearm.L': (-42, 38, 0), 'Forearm.R': (-42, -38, 0), 'Grip.L': (10, 0, 0), 'Grip.R': (10, 0, 0)}
        return d, (0, lowest(d), 0)
    def flat(k, j):   # on the stomach in a low space (.34 m), forehead on the hands, then the face comes up
        d = {'Root': (88, 0, 0), 'Thigh.R': (-6, 0, 12), 'Shin.R': (14, 0, 0), 'Foot.R': (60, 0, 0), 'Thigh.L': (-4, 0, -9), 'Shin.L': (10, 0, 0), 'Foot.L': (60, 0, 0), 'Chest': (-3 - 5 * k + .4 * j, 0, 0), 'Head': (4 - 74 * k + j, 2 * j, 0), 'UpperArm.L': (-128, 0, -34), 'UpperArm.R': (-128, 0, 34), 'Forearm.L': (-62, 58, 0), 'Forearm.R': (-62, -58, 0)}
        return d, (0, lowest(d), 0)
    def low(k, j):   # on knees and elbows under something .7 m high, bottom over the origin
        d = {'Root': (58, 0, 0), 'Thigh.R': (-112, 0, 9), 'Shin.R': (138, 0, 0), 'Foot.R': (40, 0, 0), 'Thigh.L': (-108, 0, -9), 'Shin.L': (136, 0, 0), 'Foot.L': (40, 0, 0), 'Chest': (24 - 14 * k + .6 * j, 0, 0), 'Head': (22 - 72 * k + j, 3 * j, 8 * k), 'UpperArm.L': (-118 + 14 * k, 0, -4), 'UpperArm.R': (-118 + 14 * k, 0, 4), 'Forearm.L': (-58, 26, 0), 'Forearm.R': (-58, -26, 0)}
        return d, (0, lowest(d), -1.02)
    def press(k, j):   # standing, squeezed against something, hands at the chest
        d = {'Root': (0, 0, 0), 'Thigh.R': (-14, 0, -3), 'Shin.R': (24, 0, 0), 'Foot.R': (-10, 0, 0), 'Thigh.L': (-10, 0, 3), 'Shin.L': (18, 0, 0), 'Foot.L': (-8, 0, 0), 'Chest': (14 - 10 * k + j, j, 0), 'Head': (26 - 34 * k + j, 3 * j, 6 * k), 'UpperArm.L': (-34 + j, 0, 9), 'UpperArm.R': (-34 - j, 0, -9), 'Forearm.L': (-104, 24, 0), 'Forearm.R': (-104, -24, 0), 'Grip.L': (12, 0, 0), 'Grip.R': (12, 0, 0)}
        return d, (0, lowest(d), 0)
    return dict(Press=(1., hid(press)), Cower=(1., hid(cower)), CowerLow=(1., hid(low)), CowerFlat=(1., hid(flat)), ZIdle=(3.4, idle), ZWalk=(1.3, walk), ZBite=(.5, bite), Turn=(2.6, turn))
REST = {'Chest': (0, 1.14, 0), 'Head': (0, .46, .05), 'Thigh': (.11, .95, 0), 'Shin': (.01, -.42, .01), 'Foot': (.01, -.44, -.02)}
def lowest(d):   # how far the root has to move so that the lowest part of the body lies on the floor
    def m(b): x, y, z, w = quat(d.get(b, (0, 0, 0))); return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    R0 = m('Root'); ch = R0 @ np.array(REST['Chest']); R1 = R0 @ m('Chest'); P_ = [(R0 @ np.array([0, .95, 0]), .12), (ch, .12), (ch + R1 @ np.array([0, .30, 0]), .13), (ch + R1 @ np.array(REST['Head']) + R1 @ m('Head') @ np.array([0, .12, 0]), .11)]
    for S, s in ((1, 'R'), (-1, 'L')):
        mir = np.array([S, 1, 1]); o = R0 @ (np.array(REST['Thigh']) * mir); R = R0 @ m('Thigh.' + s); o = o + R @ (np.array(REST['Shin']) * mir); R = R @ m('Shin.' + s); P_.append((o, .07)); o = o + R @ (np.array(REST['Foot']) * mir); R = R @ m('Foot.' + s); P_ += [(o + R @ np.array(q), .0) for q in ((0, -.085, -.07), (0, -.085, .17))]
    return -min(q[1] - r_ for q, r_ in P_)
def clips(path, src):
    raw = open(src, 'rb').read(); L = struct.unpack_from('<I', raw, 12)[0]; q = json.loads(raw[20:20 + L]); D = raw[28 + L:]; nm = {b[0]: i for i, b in enumerate(BONES)}; B, bv, ac, an = b'', [], [], []
    def add(a, ty, mm=False): nonlocal B; a = np.ascontiguousarray(a, '<f4'); bv.append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes)); B += a.tobytes(); ac.append(dict(bufferView=len(bv) - 1, componentType=5126, count=len(a), type=ty, **(dict(min=[float(a.min())], max=[float(a.max())]) if mm else {}))); return len(ac) - 1
    def rd(i): a = q['accessors'][i]; v = q['bufferViews'][a['bufferView']]; n = dict(SCALAR=1, VEC3=3, VEC4=4)[a['type']]; return np.frombuffer(D, '<f4', a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n), a['type']
    for a in q['animations']:
        S, C, tm = [], [], {}
        for c in a['channels']:
            s_ = a['samplers'][c['sampler']]; b = q['nodes'][c['target']['node']]['name']
            if s_['input'] not in tm: tm[s_['input']] = add(rd(s_['input'])[0].ravel(), 'SCALAR', True)
            v, ty = rd(s_['output']); C.append(dict(sampler=len(S), target=dict(node=nm[b], path=c['target']['path']))); S.append(dict(input=tm[s_['input']], output=add(v, ty), interpolation=s_.get('interpolation', 'LINEAR')))
        an.append(dict(name=a['name'], samplers=S, channels=C))
    for n, (T, f) in motions().items():
        k = 53 if n == 'Turn' else 25; ti = add(np.linspace(0, T, k), 'SCALAR', True); R = [f(i / (k - 1)) for i in range(k)]; S, C = [], []
        for b in nm:
            v = np.array([quat(d.get(b, (0, 0, 0))) for d, _ in R])
            for i in range(1, k): v[i] *= 1 if v[i] @ v[i - 1] >= 0 else -1
            C.append(dict(sampler=len(S), target=dict(node=nm[b], path='rotation'))); S.append(dict(input=ti, output=add(v, 'VEC4')))
        C.append(dict(sampler=len(S), target=dict(node=0, path='translation'))); S.append(dict(input=ti, output=add(np.array([o for _, o in R]), 'VEC3'))); an.append(dict(name=n, samplers=S, channels=C))
    nodes = [{k: v for k, v in dict(name=n, children=[nm[a] for a, b in BONES if b == n]).items() if v != []} for n, _ in BONES]; j = dict(asset=dict(version='2.0', generator='meshmoor tools/cruise/people.py'), scene=0, scenes=[dict(nodes=[0])], nodes=nodes, animations=an, accessors=ac, bufferViews=bv, buffers=[dict(byteLength=len(B))]); s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4); open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(B)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(B), b'BIN\0') + B)

# ---------- first person hands: right forearm and hand, fingers towards -z, back of the hand up, wrist at the origin; mirror it for the left
def hand(undead):
    vt, fv, ft, g = [], [], [], ''
    for l in open(MH + '/3dobjs/base.obj'):
        if l[:3] == 'vt ': vt.append([float(x) for x in l.split()[1:3]])
        elif l[:2] == 'g ': g = l.split()[1]
        elif l[:2] == 'f ' and g == 'body': q = [p.split('/') for p in l.split()[1:]]; fv.append([int(a[0]) - 1 for a in q]); ft.append([int(a[1]) - 1 for a in q])
    p = P['guest_3']; V = morph(p); J = {k: V[v].mean(0) for k, v in JN.items()}; vt = np.array(vt); w = W0[:, BI['Forearm.R']] + W0[:, BI['Grip.R']]; keep = [i for i, f in enumerate(fv) if w[f].min() > .6]; a, b, m = J['lowerarm01.L____head'], J['wrist.L____head'], J['finger3-1.L____head']; idx, pin = J['finger2-1.L____head'], J['finger5-1.L____head']
    f_ = m - b; f_ /= np.linalg.norm(f_); side = idx - pin; side -= side @ f_ * f_; side /= np.linalg.norm(side); upv = np.cross(side, f_); M = np.stack([-side, upv if undead is None else upv, -f_]); M = np.stack([-side, np.cross(-f_, -side), -f_]); X = (V - b) @ M.T * .108 * [1, -1, 1]   # mirrored: a left hand becomes a right one, back of the hand up
    fa = (a - b) @ M.T * [1, -1, 1]; fa /= np.linalg.norm(fa); to = np.array([0, -.10, 1.]); to /= np.linalg.norm(to); R = rot(fa, to); wf = W0[:, [BI['Forearm.R']]]; X = X * (1 - wf) + (X @ R.T) * wf
    curl = (W0[:, BI['Grip.R']] > .5) & (X[:, 2] < -.085); t = np.clip((-.085 - X[:, 2]) / .10, 0, 1); X[curl, 1] -= (.035 if undead else .016) * t[curl] ** 1.6; X[curl, 2] += (.022 if undead else .006) * t[curl] ** 2
    key, VV, UU, FF = {}, [], [], []
    for i in keep:
        q = []
        for a_, t_ in zip(fv[i], ft[i]):
            if (a_, t_) not in key: key[a_, t_] = len(VV); VV.append(X[a_]); UU.append(vt[t_])
            q.append(key[a_, t_])
        q = q[::-1]; FF += [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if len(q) == 4 else [tuple(q)]
    V_, U_, F_ = np.array(VV), np.array(UU), np.array(FF); lo, hi = U_.min(0) - .004, U_.max(0) + .004; S = cv2.imread(LIB + '/base/textures/skin/skin_light.jpg').astype(np.float32); h, w_ = S.shape[:2]; C = S[int((1 - hi[1]) * h):int((1 - lo[1]) * h), int(lo[0] * w_):int(hi[0] * w_)]; C = cv2.resize(C, (512, 512), interpolation=cv2.INTER_AREA)[..., ::-1] / 255
    if undead:
        n = gf(np.random.default_rng(4).normal(size=(512, 512)), 14); n /= n.std(); v = np.abs(gf(np.random.default_rng(6).normal(size=(512, 512)), 9)); v /= v.std(); l = (C @ [.35, .5, .15])[..., None]; l = .55 * l + .45 * (l / (cv2.GaussianBlur(l, (0, 0), 25)[..., None] + .01)) * .55; C = l * np.array([.70, .84, .48]) * (1 + .10 * n[..., None]); k = sm(.16, .02, v)[..., None]; C = C * (1 - .38 * k) + np.array([.17, .10, .14]) * .38 * k; k = sm(.9, 1.8, n)[..., None]; C = C * (1 - .45 * k) + np.array([.30, .19, .20]) * .45 * k
    uv = (U_ - lo) / (hi - lo); uv[:, 1] = 1 - uv[:, 1]; uv = np.clip(uv, .002, .998) * [.75, 1]
    n = 22; a = np.arange(n) / n * 2 * np.pi; back = V_[V_[:, 2] > .16]; cy = np.interp([.11, .5], np.sort(V_[:, 2]), V_[np.argsort(V_[:, 2]), 1]); r_ = .047; al = V_[V_[:, 2] > .08]; mid_ = [np.polyfit(al[:, 2], al[:, k_], 1) for k_ in (0, 1)]; rows = [np.stack([np.polyval(mid_[0], z) + np.cos(a) * (r_ + d), np.polyval(mid_[1], z) + np.sin(a) * (r_ + d) * .95, np.full(n, z)], 1) for z, d in ((.135, -.010), (.125, -.002), (.13, .004), (.16, .008), (.24, .012), (.34, .020))]
    tv, tf, _ = tube(rows, None); tu = np.stack([.76 + .23 * np.tile(np.abs(np.linspace(-1, 1, n)), len(rows)), np.repeat(np.linspace(.02, .98, len(rows)), n)], 1); c0, c1 = tv.mean(0), tv[:, :2]; fn = np.cross(tv[tf[:, 1]] - tv[tf[:, 0]], tv[tf[:, 2]] - tv[tf[:, 0]]); tf = tf if (fn[:, :2] * (tv[tf].mean(1)[:, :2] - [0, -.03])).sum() > 0 else tf[:, ::-1]
    I = np.zeros((512, 684, 3)); I[:, :512] = C; y, x = np.mgrid[0:512, 0:172]; tw = .5 + .5 * np.sin((x + y) * .9); base_ = np.array([.055, .060, .075]) * (1 + .35 * tw[..., None]); base_ = np.where((y < 66)[..., None], np.array([.80, .78, .73]) * (.96 + .04 * tw[..., None]), base_)
    if undead: q = gf(np.random.default_rng(9).normal(size=(512, 172)), 12); q /= q.std(); k = sm(.2, 1.4, q)[..., None]; base_ = base_ * (1 - .7 * k) + np.array([.20, .13, .08]) * .7 * k
    I[:, 512:] = base_; F_ = np.concatenate([F_, tf + len(V_)]); V_ = np.concatenate([V_, tv]); uv = np.concatenate([uv * [512 / 684 / .75, 1], np.stack([(512 + 4 + (tu[:, 0] - .76) / .23 * 164) / 684, tu[:, 1]], 1)]); nf = np.cross(V_[F_[:, 1]] - V_[F_[:, 0]], V_[F_[:, 2]] - V_[F_[:, 0]]); N = np.zeros_like(V_); [np.add.at(N, F_[:, i], nf) for i in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    return V_, F_, N, uv, np.clip(I * 255, 0, 255)
def hands():
    for z in (0, 1):
        V, F, N, uv, I = hand(z); n = 'hands_zombie' if z else 'hands_human'; cv2.imwrite(LIB + f'/styles/modern/realistic/tex/{n}_c.jpg', I[..., ::-1].astype(np.uint8), [1, 88]); W = np.zeros((len(V), 15)); W[:, 0] = 1; save(OUT + n + '.glb', dict(V=V, F=F, W=W, N=N, UV=uv, J=np.zeros((15, 3))), n + '_c.jpg', None); raw = open(OUT + n + '.glb', 'rb').read(); L = struct.unpack_from('<I', raw, 12)[0]; j = json.loads(raw[20:20 + L]); j['nodes'] = [dict(name='hand', mesh=0)]; j['scenes'] = [dict(nodes=[0])]; j.pop('skins'); [j['meshes'][0]['primitives'][0]['attributes'].pop(k) for k in ('JOINTS_0', 'WEIGHTS_0')]; s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4); rest = raw[20 + L:]; open(OUT + n + '.glb', 'wb').write(struct.pack('<4sII', b'glTF', 2, 20 + len(s) + len(rest)) + struct.pack('<I4s', len(s), b'JSON') + s + rest); print(n, len(F), 'tris', np.round(V.min(0), 2), np.round(V.max(0), 2))
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); T = LIB + '/styles/modern/realistic/tex/'
    if sys.argv[1:] in ([], ["hands"], ["clips"]): clips(OUT + 'people_clips.glb', LIB + '/styles/three-kingdoms/realistic/characters/civ_farmer.glb')
    if sys.argv[1:] in ([], ["hands"]): hands()
    for n in [a for a in sys.argv[1:] if a not in ("hands", "clips")] or (list(P) if len(sys.argv) < 2 else []):
        for t, suf in enumerate(('', '_mid', '_far')):
            G = build(n, t)
            for z in (0, 1):
                tn = f'{n}{"_zombie" if z else ""}'
                if not suf: C, gl = paint(n, G, z); cv2.imwrite(T + tn + '_c.jpg', C[..., ::-1].astype(np.uint8), [1, 88]); z and cv2.imwrite(T + tn + '_e.jpg', cv2.resize(gl[..., ::-1] * 255, (TW // 3, TH // 3), interpolation=cv2.INTER_AREA).astype(np.uint8), [1, 85])
                if z and suf: continue   # same body: a game puts the undead picture on the living one's simpler shapes
                save(OUT + tn + suf + '.glb', G, tn + '_c.jpg', tn + '_e.jpg' if z else None)
            print(n + suf, len(G['F']), 'tris', np.round(G['V'].min(0), 2), np.round(G['V'].max(0), 2), flush=True)
