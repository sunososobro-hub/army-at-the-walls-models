"""Present-day Taiwanese people: six heads painted from one photo-like sheet (docs/refs/taiwan-people/heads.jpg), a body in T-shirt and trousers.
A MakeHuman body (CC0) → arms down → head fitted to the sheet (eyes, nose, mouth, chin, outline) → clothes grown out of the body → 3 levels.
  MH_DATA=<makehuman>/makehuman/data python3 tools/taiwan_people/build.py [out folder]        needs numpy scipy opencv bpy
Rig: the library's 15 people bones, all rest rotations zero. One mesh, one picture, one material. The game colours it:
COLOR_0.g = part / 16 (0 skin and hair, 1 shirt, 2 trousers, 3 shoes, 4 vest), COLOR_0.r = shade; a part can be hidden by the game."""
import os, sys, json, struct, numpy as np, cv2
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf, gaussian_filter1d as g1
ME = os.path.dirname(os.path.abspath(__file__)); LIB = os.path.join(ME, '../..'); REF = LIB + '/docs/refs/taiwan-people/heads.jpg'; OUT = sys.argv[1] if len(sys.argv) > 1 else LIB + '/styles/taiwan/realistic/characters'
os.environ.setdefault('MH_DATA', '/tmp/mh/mh/makehuman/data'); sys.path.insert(0, ME); import mhbody as m
TW, TH, HEAD = 1024, 512, 512
# picture: middle, top of hair, eyes y, eye distance, base of nose, mouth, chin (px in the sheet); hang = hair beside / below the ears down to this row
P = {
 'local_1': dict(sex='female', age=.55, muscle=.45, weight=.58, h=1.60, px=(223, 28, 163, 72, 212, 243, 286), hang=296, tail=1),
 'local_2': dict(sex='male', age=.0, muscle=.55, weight=.45, h=1.74, px=(671, 25, 163, 68, 213, 243, 290)),
 'local_3': dict(sex='female', age=1., muscle=.35, weight=.62, h=1.54, px=(1121, 27, 167, 68, 214, 243, 286), hang=256),
 'local_4': dict(sex='male', age=.15, muscle=.5, weight=.68, h=1.70, px=(224, 404, 540, 72, 590, 618, 660)),
 'local_5': dict(sex='female', age=.0, muscle=.42, weight=.4, h=1.62, px=(671, 405, 538, 71, 587, 614, 657), hang=680),
 'local_6': dict(sex='male', age=.9, muscle=.45, weight=.58, h=1.66, px=(1118, 408, 538, 71, 585, 612, 660)),
}
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
BI = {n: i for i, n in enumerate(m.BONES)}; SHEET = cv2.imread(REF)[..., ::-1].astype(np.float32)
def noise(h, w, s, seed): r = np.random.RandomState(seed); n = gf(r.randn(h, w), s, mode='wrap'); return n / n.std()

def photo(p):
    cx, top, ey, ed, nb, mo, ch = p['px']; y0 = 0 if top < 378 else 378; I = SHEET[y0 + 2:y0 + 376, cx - 215:cx + 215]; oy = y0 + 2
    bg = np.median(np.concatenate([I[:40, :20], I[:40, -20:]]).reshape(-1, 3), 0); d = np.abs(I - bg).max(-1); sat = I.max(-1) - I.min(-1); g = ((d < 34) & (sat < 16)).astype(np.uint8)
    n, L = cv2.connectedComponents(g); e = np.unique(np.r_[L[0], L[:300, 0], L[:300, -1]]); k = ~(np.isin(L, e) & (g > 0)); k = cv2.morphologyEx(k.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)); n, L, st, _ = cv2.connectedComponentsWithStats(k); k = L == 1 + np.argmax(st[1:, 4])
    s = cv2.erode(k.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=3) > 0; i = edt(~s, return_indices=True)[1]; J = I[i[0], i[1]]
    lum = I.mean(-1); hair = k & (lum < 100) & (sat < 55); hw = np.array([(np.flatnonzero(r) - 215).__abs__().max() if r.any() else 0 for r in k], float)
    skin = np.median(I[int(nb - oy) - 14:int(nb - oy) - 2, 215 - 62:215 - 42].reshape(-1, 3), 0); hc = I[hair & (np.arange(len(I))[:, None] < ey - oy)]; hc = hc[hc.mean(1) < np.percentile(hc.mean(1), 85)]
    return dict(I=J, k=k, hair=hair, hw=hw, skin=skin, hc=hc, oy=oy, bg=I)

def faces(groups):
    _, _, F, G = m.base(); return [F[f][0] for g in groups for f in G[g]]
def tri(Q): return np.array([t for q in Q for t in ([q[0], q[1], q[2]], [q[0], q[2], q[3]]) if len(q) == 4] + [q for q in Q if len(q) == 3], int).reshape(-1, 3)
def normals(V, T):
    n = np.zeros_like(V); f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    for i in range(3): np.add.at(n, T[:, i], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
def nbr(n, T):
    from scipy.sparse import coo_matrix; e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr(); A.data[:] = 1; return A.multiply(1 / np.maximum(A.sum(1), 1)).tocsr()
def border(T):
    """directed outline edges"""
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); S = set(map(tuple, E)); return np.array([e for e in map(tuple, E) if (e[1], e[0]) not in S], int).reshape(-1, 2)
def pick(T, keep):
    T = T[keep[T].all(1)]; ids, inv = np.unique(T, return_inverse=True); return ids, inv.reshape(-1, 3)

def garment(V, W, T, keep, off, smooth, drape=None, lip=.010, torso=None):
    ids, t = pick(T, keep); v = V[ids].copy(); w = W[ids].copy(); A = nbr(len(v), t); b = np.unique(border(t)); inner = np.ones(len(v)); inner[b] = 0
    n = normals(v, t)
    for _ in range(4): n = A @ n + n; n /= np.linalg.norm(n, axis=1, keepdims=True)
    v = v + n * off(v)[:, None]
    for i in range(26 if torso else smooth): v = v + .5 * (inner * (1 if i < smooth else torso(v)))[:, None] * (A @ v - v)
    for _ in range(3):   # an even hem
        q = v.copy(); e = border(t); c = np.zeros((len(v), 4)); np.add.at(c, e[:, 0], np.c_[v[e[:, 1]], np.ones(len(e))]); np.add.at(c, e[:, 1], np.c_[v[e[:, 0]], np.ones(len(e))]); q[b] = .5 * v[b] + .5 * c[b, :3] / np.maximum(c[b, 3:], 1); v = q
    if drape: v = drape(v)
    if torso:
        from scipy.spatial import cKDTree
        for _ in range(3):   # cloth does not follow small shapes of the body
            n = normals(v, t); L = cKDTree(v).query_ball_point(v, .055); mean = np.array([(lambda j, g: (v[j] * g[:, None]).sum(0) / g.sum())(np.array(j), (n[j] @ n[i] > .3) * np.exp(-((v[j] - v[i]) ** 2).sum(1) / .0011) / (1 + 0 * np.array(j)) + 1e-9) for i, j in enumerate(L)]); v = v + (((mean - v) * n).sum(1) * inner * torso(v))[:, None] * n
        for _ in range(8): v = v + .5 * (inner * torso(v))[:, None] * (A @ v - v)
    n = normals(v, t); e = border(t); k = len(v); L = {i: k + j for j, i in enumerate(b)}; v = np.concatenate([v, v[b] - n[b] * lip]); w = np.concatenate([w, w[b]]); q = [(a, L[a], L[c]) for a, c in e] + [(a, L[c], c) for a, c in e]; t = np.concatenate([t, np.array(q)])
    return v, w, t

def smooth_normals(v, t):
    """normals without a step along the seam"""
    _, inv = np.unique(np.round(v, 5), axis=0, return_inverse=True); inv = inv.reshape(-1); f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.zeros((inv.max() + 1, 3))
    for i in range(3): np.add.at(n, inv[t[:, i]], f)
    n = n[inv]; l = np.linalg.norm(n, axis=1, keepdims=True); return np.where(l > 1e-12, n / np.maximum(l, 1e-12), [0, 0, 1.])
def person(name):
    p = P[name]; ph = photo(p); cx, top, ey, ed, nb, mo, ch = p['px']; V = m.morph(dict(muscle=p['muscle'], weight=p['weight'], age=p['age'], sex=p['sex'], height_m=p['h'] * .985)); W = m.weights15(len(V)); Q = faces(['body']); T = tri(Q); used = np.unique(T); eyeI = [np.unique(np.concatenate(faces([g])).astype(int)) for g in ('helper-l-eye', 'helper-r-eye')]
    for i in eyeI: W[i] = np.eye(15)[2]
    X, JP, _ = m.pose(V, fist=.12, relax=.3); J = m.joints15(JP); d = X[used, 1].min(); X[:, 1] -= d; J[:, 1] -= d; J[0] = 0
    # ---- head: the drawing's heights and widths
    hd = W[:, 2]; el, er = X[eyeI[0]].mean(0), X[eyeI[1]].mean(0); eyeY = (el[1] + er[1]) / 2; ex = abs(el[0] - er[0]) / 2; mid = X[used][np.abs(X[used][:, 0]) < .010]; tip = mid[(mid[:, 1] < eyeY) & (mid[:, 1] > eyeY - .07)]; tip = tip[np.argmax(tip[:, 2])]
    prof = mid[(mid[:, 1] < tip[1] - .02) & (mid[:, 1] > tip[1] - .10)]; nose = tip[1] - .009; r_, _w = m.mhrig(); chinV = JP['jaw'] if 'jaw' in JP else None; H, Tt = m.heads(V); s0 = X[used, 1].max(); chin = eyeY - (H['eye.L'][1] - Tt['jaw'][1]) - .004; mouth = nose - .36 * (nose - chin); crown = X[used, 1].max(); neck = J[2][1]
    k = 2 * ex / ed * 1.02; Y = lambda row: eyeY + (ey - row) * k   # sheet row → metres
    ys = [neck - .03, chin, mouth, nose, eyeY, crown]; yd = [neck - .03, Y(ch), Y(mo), Y(nb), eyeY, Y(top + 6)]
    yd[0] = min(yd[0], yd[1] - .035); head = hd > .02; f = sm(neck - .03, neck + .02, X[:, 1]) * (hd > 0); X[:, 1] = np.where(X[:, 1] > neck - .03, np.interp(X[:, 1], ys, yd), X[:, 1])
    row = lambda y: ey - (y - eyeY) / k - ph['oy']; S = used[(hd[used] > .5)]; yy = np.arange(yd[1] + .004, yd[-1] - .003, .004)
    hang = 'hang' in p; own = np.array([np.abs(X[S][np.abs(X[S][:, 1] - y) < .006][:, 0]).max() for y in yy]); want = np.interp(row(yy), np.arange(len(ph['hw'])), g1(ph['hw'], 1.5)) * k
    ear = eyeY + .035
    if hang:   # the outline is hair there: keep the head's own width, only brought to the drawing's scale
        want = np.where(yy < ear, own * 1.0, own + (want - own) * sm(ear, ear + .03, yy) * .97)
    rat = np.clip(want / own, .8, 1.45); hi = yy > yd[-1] - .035; rat[hi] = rat[~hi][-1]; rat = g1(rat, 2.5, mode='nearest'); rr = np.interp(X[:, 1], yy, rat, left=rat[0]); rr = 1 + (rr - 1) * sm(yd[1] - .05, yd[1] + .01, X[:, 1]); front = X[:, 2] > J[2][2] + .02
    X[:, 0] *= np.where(hd > .02, rr, 1); zc = J[2][2] + .02; up = sm(ear, ear + .04, X[:, 1]); grow = 1 + (rr - 1) * (.35 + .65 * up); back = X[:, 2] < zc; X[:, 2] = np.where((hd > .02), zc + (X[:, 2] - zc) * np.where(back, np.maximum(grow, 1.05 if not hang else 1.0), 1 + (grow - 1) * up * .6), X[:, 2])
    N = normals(X, T)
    parts = []   # V, W, T, uv, part, shade
    # ---- head and neck, eyes
    hk = X[:, 1] > J[2][1] - .075; hk &= (W[:, 6] + W[:, 12]) < .25; hk &= (X[:, 1] > J[2][1] + .01) | (np.hypot(X[:, 0], X[:, 2] - J[2][2]) < .080); ids, t = pick(T, hk); E = tri(faces(['helper-l-eye', 'helper-r-eye'])); ie, te = np.unique(E, return_inverse=True); t = np.concatenate([t, te.reshape(-1, 3) + len(ids)]); ids = np.r_[ids, ie]; v = X[ids]; w = W[ids]
    v0, v1 = yd[-1] + .006, J[2][1] - .08
    def wrap(v, w, t):
        """unroll the head on a cylinder; the seam runs down the back"""
        th = np.arctan2(v[:, 0], v[:, 2] - zc); uv = np.stack([.5 + .5 * np.where(th < 0, -1, 1) * (np.abs(th) / np.pi) ** .72, (v0 - v[:, 1]) / (v0 - v1)], 1); far = np.ptp(uv[t][:, :, 0], 1) > .5; t = t.copy(); new = []; at = {}
        for j in np.flatnonzero(far):
            for c in range(3):
                a = t[j, c]
                if uv[a, 0] < .5: t[j, c] = at.setdefault(a, len(v) + len(at))
        a = np.array(sorted(at, key=at.get), int); v = np.concatenate([v, v[a]]); w = np.concatenate([w, w[a]]); uv = np.concatenate([uv, uv[a] + [1, 0]]); uv[:, 0] = uv[:, 0] * .90 + .015; return v, w, t, uv
    base_ = (v, w, t); v, w, t, uvh = wrap(v, w, t); nh = smooth_normals(v, t)
    tex = np.zeros((TH, TW, 3), np.float32); tex[:] = ph['skin']; paint_head(tex, ph, p, v, t, uvh, nh, k, eyeY, ey, zc, yd, ear, hang)
    parts.append((*base_, wrap, 0, None))
    # ---- hair beside and behind the face
    if hang: parts.append(curtain(p, ph, X, S, k, Y, yy, zc, eyeY, ear, yd, tex))
    # ---- arms and hands
    ua = lambda s: ((X - J[BI['UpperArm.' + s]]) @ (lambda a: a / (a @ a))(J[BI['Forearm.' + s]] - J[BI['UpperArm.' + s]])); arm = np.zeros(len(X), bool)
    along = np.full(len(X), -9.)
    for s in 'LR': q = W[:, [BI[b + s] for b in ('UpperArm.', 'Forearm.', 'Grip.')]].sum(1) > .5; along[q] = ua(s)[q]
    ids, t = pick(T, along > .38); v = X[ids]; u = np.stack([.5 + .24 * np.clip((v[:, 0] % .12) / .12, 0, 1), .77 + .2 * np.clip(v[:, 1] / 1.5, 0, 1)], 1); parts.append((v, W[ids], t, u, 0, None))
    # ---- shirt
    hip = J[BI['Thigh.L']][1]; hem = hip - .035; slim = p['sex'] == 'female'; cz = np.median(X[used][np.abs(X[used][:, 1] - hip - .2) < .03][:, 2])
    keep = (X[:, 1] > hem) & (hd < .30) & ~((X[:, 1] > J[2][1] - .035) & (np.hypot(X[:, 0], X[:, 2] - J[2][2]) < .062)) & ~(along > .72) & ((W[:, [0, 1, 3, 9]].sum(1) > .5) | (along > -9) | (W[:, [6, 12]].sum(1) > .2)); keep &= ~((along > -9) & (X[:, 1] < hem + .02)); body = along < -.0
    def off(v): a = np.zeros(len(v)) + .010; return a + .012 * sm(J[1][1] + .25, J[1][1] - .05, v[:, 1])
    trunk = lambda v: sm(abs(J[BI['UpperArm.R']][0]) + .03, abs(J[BI['UpperArm.R']][0]) - .02, np.abs(v[:, 0])) + (v[:, 1] < J[1][1]) * .0
    def drape(v, wide=.30):
        tr = (np.abs(v[:, 0]) < .30); r = np.hypot(v[:, 0], (v[:, 2] - cz) * 1.25); th = np.arctan2(v[:, 0], (v[:, 2] - cz) * 1.25); nb_ = 40; bi = ((th + np.pi) / 2 / np.pi * nb_).astype(int) % nb_; o = v.copy(); torso = (np.abs(v[:, 0]) < J[BI['UpperArm.R']][0] + .02) | (v[:, 1] < J[1][1] + .06); best = np.zeros(nb_)
        for y in np.arange(J[1][1] + .20, hem - .03, -.015):
            q = torso & (np.abs(v[:, 1] - y) <= .0075)
            for i in np.flatnonzero(q): best[bi[i]] = max(best[bi[i]], r[i])
            bs = g1(best, 1.5, mode='wrap'); tgt = bs[bi[q]] * .985; f = np.where(r[q] < tgt, 1 + (tgt / r[q] - 1) * .8, 1); o[q, 0] = v[q, 0] * f; o[q, 2] = cz + (v[q, 2] - cz) * f; best *= .996
        a = np.zeros(len(v))   # wider sleeves
        for s, sx in (('L', -1), ('R', 1)):
            A, B = J[BI['UpperArm.' + s]], J[BI['Forearm.' + s]]; d_ = (B - A) / np.linalg.norm(B - A); q = (v[:, 0] * sx > abs(A[0])) & (v[:, 1] > J[1][1] + .03); tt = (v - A) @ d_ / np.linalg.norm(B - A); ax = A + ((v - A) @ d_)[:, None] * d_; e = v - ax; g = 1 + wide * sm(.15, .7, tt); o[q] = (ax + e * g[:, None])[q]
        f = .010 * sm(hem + .12, hem + .04, o[:, 1]); a = np.stack([o[:, 0], np.zeros(len(o)), o[:, 2] - cz], 1); a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-6); return o + a * f[:, None]
    gv, gw, gt = garment(X, W, T, keep, off, 5, drape, torso=trunk); parts.append((gv, gw, gt, cloth_uv(gv, cz, 0), 1, None)); kv = keep & (along < .3) & ((np.abs(X[:, 0]) < abs(J[BI['UpperArm.R']][0]) + .004) | (X[:, 1] < J[BI['UpperArm.R']][1] - .13))
    ids, t = pick(T, kv)
    vv, vw, vt = garment(X, W, T, kv, lambda v: off(v) + .017, 5, lambda v: drape(v, 0), torso=trunk); parts.append((vv, vw, vt, cloth_uv(vv, cz, 0), 4, None))
    # ---- trousers
    leg = W[:, [0, 3, 4, 5, 9, 10, 11]].sum(1) > .5; ank = J[BI['Foot.L']][1] - .035; keep = leg & (X[:, 1] < hem + .10) & (X[:, 1] > ank) & ~(along > -9)
    def offl(v): return np.where(v[:, 1] > hem - .01, .001, .010)
    def legs(v):
        o = v.copy()
        for s, sx in (('L', -1), ('R', 1)):
            A, K, F = (J[BI[b + s]] for b in ('Thigh.', 'Shin.', 'Foot.')); q = (v[:, 0] * sx > 0) & (v[:, 1] < A[1] - .10); y = v[q, 1]; ax = np.where(y[:, None] > K[1], K + (A - K) * ((y - K[1]) / (A[1] - K[1]))[:, None], F + (K - F) * ((y - F[1]) / (K[1] - F[1]))[:, None]); ax[:, 2] += -.004; e = v[q] - ax; e[:, 1] = 0; r = np.linalg.norm(e, axis=1); tgt = np.interp(y, [ank, K[1], A[1] - .1], [.064, .074, .02]) * (p['h'] / 1.7) * (.95 if slim else 1.02); f = np.maximum(1, tgt / np.maximum(r, .01)); z = v[q] + e * (f - 1)[:, None]; z[:, 0] = np.where(z[:, 0] * sx < .008, .008 * sx, z[:, 0]); o[q] = z
        return o
    tv, tw, tt_ = garment(X, W, T, keep, offl, 4, legs); parts.append((tv, tw, tt_, cloth_uv(tv, cz, 1), 2, np.interp(tv[:, 1], [hem - .06, hem + .01], [1, .45])))
    # ---- shoes
    keep = W[:, [5, 11]].sum(1) > .45; ids, t = pick(T, keep & (X[:, 1] < ank + .05)); sv = X[ids].copy(); A = nbr(len(sv), t); n = normals(sv, t)
    for _ in range(6): n = A @ n + n; n /= np.linalg.norm(n, axis=1, keepdims=True)
    sv = sv + n * .009
    for _ in range(45): sv += .5 * (A @ sv - sv)
    sv += normals(sv, t) * .013; lo = sv[:, 1].min(); sv[:, 1] = np.maximum(sv[:, 1], lo + .012); sv[:, 1] -= sv[:, 1].min(); parts.append((sv, W[ids], t, cloth_uv(sv, cz, 1), 3, np.where(sv[:, 1] < .016, 1.6, 1.)))
    paint_cloth(tex, ph); return parts, tex, J

def cloth_uv(v, cz, z):
    th = np.arctan2(v[:, 0], v[:, 2] - cz); u = np.abs(th) / np.pi; return np.stack([(HEAD + 8 + (z * .5 + u * .48) * 496) / TW, (6 + np.clip(v[:, 1] / 1.6, 0, 1) * 366) / TH], 1)
def paint_cloth(tex, ph):
    a = np.zeros((384, 512)); y, x = np.mgrid[:384, :512]
    for s, amp in (((22, 7), .035), ((9, 4), .022), ((3, 2), .012)): a += noise(384, 512, s, int(s[0])) * amp
    a += .03 * np.sin((x * .5 + y * .9) / 13 + noise(384, 512, 20, 3) * 1.6) * sm(-.2, 1.2, noise(384, 512, 30, 5)); a += noise(384, 512, .6, 8) * .018; c = np.clip(.84 + a * .6, .5, 1); tex[:384, 512:] = c[..., None] * 255
    s = ph['skin'] * (1 + .035 * noise(128, 256, 7, 11)[..., None] + .02 * noise(128, 256, 1.2, 12)[..., None]); tex[384:, 512:768] = s
def strands(h, w, ph, seed):
    c = ph['hc']; o = c[np.argsort(c.mean(1))]; n = .8 * noise(h, w, (26, .8), seed) + .5 * noise(h, w, (40, 2.4), seed + 1) + .25 * noise(h, w, (9, .5), seed + 2); q = np.clip(.42 + .20 * n, .02, .98); t = np.array([o[int(i * (len(o) - 1))] for i in np.linspace(0, 1, 65)]); t = gf(t, (3, 0)); i = q * 64; j = i.astype(int); f = (i - j)[..., None]; return t[j] * (1 - f) + t[np.minimum(j + 1, 64)] * f
def paint_head(tex, ph, p, v, t, uv, n, k, eyeY, ey, zc, yd, ear, hang):
    S = HEAD; pos = np.zeros((S, S, 3)); nn = np.zeros((S, S, 3)); hit = np.zeros((S, S), bool); q = uv * S
    zb = np.full((S, S), -9.)
    for f in t:
        a, b, c = q[f]; x0, y0 = np.floor(q[f].min(0)).astype(int); x1, y1 = np.ceil(q[f].max(0)).astype(int); x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, S - 1), min(y1, S - 1); d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9 or x1 < x0 or y1 < y0: continue
        Yg, Xg = np.mgrid[y0:y1 + 1, x0:x1 + 1]; w1 = ((Xg - a[0]) * (c[1] - a[1]) - (Yg - a[1]) * (c[0] - a[0])) / d; w2 = ((b[0] - a[0]) * (Yg - a[1]) - (b[1] - a[1]) * (Xg - a[0])) / d; w0 = 1 - w1 - w2; ok = (w0 > -.02) & (w1 > -.02) & (w2 > -.02); P_ = w0[..., None] * v[f[0]] + w1[..., None] * v[f[1]] + w2[..., None] * v[f[2]]; r = np.hypot(P_[..., 0], P_[..., 2] - zc); ok &= r > zb[y0:y1 + 1, x0:x1 + 1]; yy, xx = Yg[ok], Xg[ok]; zb[yy, xx] = r[ok]; pos[yy, xx] = P_[ok]; nn[yy, xx] = (w0[..., None] * n[f[0]] + w1[..., None] * n[f[1]] + w2[..., None] * n[f[2]])[ok]; hit[yy, xx] = True
    i = edt(~hit, return_distances=False, return_indices=True); pos = pos[i[0], i[1]]; nn = nn[i[0], i[1]]
    mx = (215 + pos[..., 0] / k).astype(np.float32); my = (ey - (pos[..., 1] - eyeY) / k - ph['oy']).astype(np.float32); C = cv2.remap(ph['I'], mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    skin = ph['skin'] * (1 + .03 * noise(S, S, 8, 1)[..., None] + .02 * noise(S, S, 1.3, 2)[..., None]); hair = strands(S, S, ph, 21); jag = .010 * noise(S, S, (2, 1.2), 9)
    nape = yd[1] + .030; th = np.abs(np.arctan2(pos[..., 0], pos[..., 2] - zc)); isH = sm(-.006, .006, np.where(th > 1.8, pos[..., 1] - nape, pos[..., 1] - (eyeY + .022) - .05 * sm(1.0, .72, th)) + jag); isH = np.maximum(isH, sm(.0, .01, pos[..., 1] - ear - .03))
    side = skin * (1 - isH[..., None]) + hair * isH[..., None]
    ww = sm(.10, .42, nn[..., 2]) * sm(yd[1] - .022, yd[1] + .010, pos[..., 1]) * sm(1.62, 1.15, th); ww = np.where(pos[..., 1] > ear + .02, ww * sm(.0, .5, nn[..., 2] + .15), ww); ww = gf(ww, 2)[..., None]
    if hang: dark = sm(105, 80, C.mean(-1)) * sm(ear, ear - .02, pos[..., 1]) * sm(.75, .95, th); ww = ww * (1 - gf(dark, 1.5)[..., None])   # loose hair in front of the cheek belongs to the hair, not to the skin
    tex[:, :HEAD] = side * (1 - ww) + C * ww
def curtain(p, ph, X, S, k, Y, yy, zc, eyeY, ear, yd, tex):
    """hair beside and behind the face: from the hairline out to the outline of the picture and round the back of the head"""
    y0 = min(ear + .085, yd[-1] - .035); y1 = Y(p['hang']); R, C = 20, 41; rows = np.linspace(y0, y1, R); row = lambda y: p['px'][2] - (y - eyeY) / k - ph['oy']; V = []; uv = []; W = []; cols = []; B = X[S]
    for j, y in enumerate(rows):
        r = int(np.clip(row(y), 0, len(ph['hw']) - 1)); o = g1(ph['hw'], 3)[r] * k; near = B[np.abs(B[:, 1] - y) < .012] if (np.abs(B[:, 1] - y) < .012).any() else B[B[:, 1] < B[:, 1].min() + .02]; hx = np.abs(near[:, 0]).max(); zb = near[:, 2].min(); low = sm(ear - .01, ear - .08, y); o = min(max(o, hx + .012), hx + .045 if y > yd[1] else .115); o = hx + (o - hx) * sm(y0, y0 - .055, y) + .001
        if p.get('tail'): o = min(o, hx + .010)
        zb_ = zb - (.010 if p.get('tail') else .020) * sm(y0, y0 - .055, y) - .002
        if y < yd[1] + .02: zb_ = min(zb_, zc - .085)
        xi, zf = hx * .95 + .002, zc + .028 - .02 * low; cols.append((xi, o))
        for c in range(C):
            a = (c / (C - 1) * 2 - 1); s = np.sign(a) if a else 1; q = 1 - abs(a)      # 0 at the front edge, 1 at the back
            if q < .22: f = q / .22 * np.pi / 2; x = xi + (o - xi) * np.sin(f); z = zf - .05 * (1 - np.cos(f))
            else: f = (q - .22) / .78 * np.pi / 2; x = o * np.cos(f) ** .8 if f < np.pi / 2 - 1e-6 else 0; z = (zf - .05) + (zb_ - zf + .05) * np.sin(f) ** .9
            V.append((s * x, y - (.012 * np.sin(c * 2.1) * (j == R - 1)), z)); uv.append(((770 + (1 - q) * 0 + q * 250) / TW, (388 + j / (R - 1) * 120) / TH)); e = np.zeros(15); d = sm(yd[1] - .01, yd[1] - .07, y) * .55; e[2] = 1 - d; e[1] = d; W.append(e)
    T = []
    for j in range(R - 1):
        for c in range(C - 1): a = j * C + c; T += [(a, a + 1, a + C), (a + 1, a + C + 1, a + C)]
    V, T, W, uv = np.array(V), np.array(T), np.array(W), np.array(uv); h = strands(128, 256, ph, 44) * 1.25; q = np.clip((np.arange(256) - 2) / 250, 0, 1); jr = np.clip((np.arange(128) - 4) / 120, 0, 1); cl = np.array(cols); xi = np.interp(jr, np.linspace(0, 1, R), cl[:, 0]); xo = np.interp(jr, np.linspace(0, 1, R), cl[:, 1]); yr = y0 + (y1 - y0) * jr
    px = xi[:, None] + (xo - xi)[:, None] * np.sin(np.clip(q / .22, 0, 1) * np.pi / 2)[None] * .92; mx = (215 + px / k).astype(np.float32); my = np.broadcast_to(row(yr)[:, None], mx.shape).astype(np.float32); C = cv2.remap(ph['I'], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); ok = sm(105, 75, C.mean(-1)) * sm(.40, .18, q)[None]; tex[384:, 768:] = h * (1 - ok[..., None]) + C * ok[..., None]
    n = normals(V, T); c = V.mean(0)
    if ((V - c) * n).sum() < 0: T = T[:, ::-1]
    if p.get('tail'):
        a = []; tv = []; tu = []; tw = []; zt = B[np.abs(B[:, 1] - (yd[1] + .05)) < .015][:, 2].min()
        for j in range(12):
            q = j / 11; rad = .030 * np.sin(np.pi * min(1, .25 + q * .72)) + .004; y = yd[1] + .05 - q * .17; z = zt - .022 - .03 * np.sin(q * 2)
            for c in range(9): f = c / 8 * 2 * np.pi; tv.append((rad * np.cos(f), y, z + rad * .7 * np.sin(f))); tu.append(((772 + c * 28) / TW, (390 + q * 116) / TH)); e = np.zeros(15); e[2] = 1 - .5 * q; e[1] = .5 * q; tw.append(e)
        for j in range(11):
            for c in range(8): i = j * 9 + c; a += [(i, i + 1, i + 9), (i + 1, i + 10, i + 9)]
        a = np.array(a); tv = np.array(tv); n = normals(tv, a); a = a if ((tv - tv.mean(0)) * n).sum() > 0 else a[:, ::-1]; T = np.concatenate([T, a + len(V)]); V = np.concatenate([V, tv]); W = np.concatenate([W, tw]); uv = np.concatenate([uv, tu])
    return V, W, T, uv, 5, None

def decimate(part, n):
    if callable(part[3]): v, w, t, _, _, _ = thin((part[0], part[1], part[2], np.zeros((len(part[0]), 2)), 0, None), n); v, w, t, uv = part[3](v, w, t); return v, w, t, uv * [HEAD / TW, 1], 0, None
    return thin(part, n)
def thin(part, n):
    v, w, t, uv, k, sh = part
    if len(t) <= n: return part
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('d'); me.from_pydata(v.tolist(), [], t.tolist()); ob = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(ob); mo = ob.modifiers.new('d', 'DECIMATE'); mo.ratio = n / len(t)
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); V = np.array([x.co[:] for x in e.vertices]); T = np.array([x.vertices[:] for x in e.loop_triangles]); from scipy.spatial import cKDTree; d, i = cKDTree(v).query(V, k=3); c = 1 / np.maximum(d, 1e-5) ** 2; c /= c.sum(1, keepdims=True); U = uv[i]; j = np.abs(U[..., 0] - U[:, :1, 0]) > .1; c = np.where(j, 0, c); c /= c.sum(1, keepdims=True)
    return V, (w[i] * c[..., None]).sum(1), T, (U * c[..., None]).sum(1), k, None if sh is None else (sh[i] * c).sum(1)

def write(path, parts, J, img):
    V, N, U, C, Ji, Wv, F = [], [], [], [], [], [], []; b = 0
    for v, w, t, uv, k, sh in parts:
        hn = smooth_normals(v, t)
        if k == 5: t = np.concatenate([t, t[:, ::-1]]); k = 0   # hair is seen from both sides
        n = smooth_normals(v, t) if k else hn
        s = np.ones(len(v)) if sh is None else sh; c = np.stack([np.clip(s / 2, 0, 1) * 255, np.full(len(v), k * 16), np.zeros(len(v)), np.full(len(v), 255)], 1).round(); i = np.argsort(-w, 1)[:, :4]; q = np.take_along_axis(w, i, 1); q /= q.sum(1, keepdims=True); q = np.floor(q * 255 + .5); q[:, 0] += 255 - q.sum(1); V.append(v); N.append(n); U.append(uv); C.append(c); Ji.append(np.where(q > 0, i, 0)); Wv.append(q); F.append(t + b); b += len(v)
    V, N, U, C, Ji, Wv, F = map(np.concatenate, (V, N, U, C, Ji, Wv, F)); buf = bytearray(); bv, ac = [], []
    def add(a, ct, ty, tg=None, norm=False, mm=False):
        while len(buf) % 4: buf.append(0)
        d = a.tobytes(); bv.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(d), **({'target': tg} if tg else {})}); buf.extend(d); e = {'bufferView': len(bv) - 1, 'componentType': ct, 'count': len(a), 'type': ty}
        if norm: e['normalized'] = True
        if mm: e['min'], e['max'] = a.min(0).tolist(), a.max(0).tolist()
        ac.append(e); return len(ac) - 1
    at = {'POSITION': add(V.astype('<f4'), 5126, 'VEC3', 34962, mm=True), 'NORMAL': add(N.astype('<f4'), 5126, 'VEC3', 34962), 'TEXCOORD_0': add(U.astype('<f4'), 5126, 'VEC2', 34962), 'COLOR_0': add(C.astype('u1'), 5121, 'VEC4', 34962, True), 'JOINTS_0': add(Ji.astype('u1'), 5121, 'VEC4', 34962), 'WEIGHTS_0': add(Wv.astype('u1'), 5121, 'VEC4', 34962, True)}; fi = add(F.reshape(-1).astype('<u2'), 5123, 'SCALAR', 34963)
    nodes = []; ib = []
    for i, n in enumerate(m.BONES): q = m.PARENT[i]; o = {'name': n, 'translation': (J[i] - (J[q] if q >= 0 else 0)).round(5).tolist()}; c = [j for j in range(15) if m.PARENT[j] == i]; o.update({'children': c} if c else {}); nodes.append(o); M = np.eye(4); M[3, :3] = -J[i]; ib.append(M.reshape(-1))
    nodes.append({'name': 'person', 'mesh': 0, 'skin': 0}); js = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/taiwan_people/build.py'}, 'scene': 0, 'scenes': [{'nodes': [0, 15]}], 'nodes': nodes, 'meshes': [{'name': 'person', 'primitives': [{'attributes': at, 'indices': fi, 'material': 0}]}], 'skins': [{'joints': list(range(15)), 'skeleton': 0, 'inverseBindMatrices': add(np.array(ib, '<f4'), 5126, 'MAT4')}],
        'materials': [{'name': 'Person', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0, 'roughnessFactor': .85}}], 'textures': [{'source': 0, 'sampler': 0}], 'samplers': [{'wrapS': 33071, 'wrapT': 33071}], 'images': [{'uri': img}], 'accessors': ac, 'bufferViews': bv, 'buffers': [{'byteLength': len(buf)}]}
    s = json.dumps(js, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4); buf += b'\0' * (-len(buf) % 4); open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(buf)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(buf), b'BIN\0') + buf); return len(F), len(V)

if __name__ == '__main__':
    os.makedirs(OUT + '/tex', exist_ok=True)
    for name in P:
        parts, tex, J = person(name); cv2.imwrite(f'{OUT}/tex/{name}_c.jpg', np.clip(tex, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90]); r = []
        for lod, bud in (('', dict(h=5200, a=1700, g=2000)), ('_mid', dict(h=1300, a=420, g=560)), ('_far', dict(h=260, a=90, g=140))):
            L = []; hs = 0
            for q in parts:
                n = bud['h'] if q[4] == 0 and hs == 0 else bud['a'] if q[4] in (0, 5) else bud['g'] // (3 if q[4] == 3 else 1); hs += q[4] == 0; L.append(decimate(q, n))
            r.append(write(f'{OUT}/{name}{lod}.glb', L, J, f'tex/{name}_c.jpg'))
        print(name, r, flush=True)
