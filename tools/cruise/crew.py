"""New uniform for the two ship's officers (crew_man, crew_woman, their undead versions, _mid, _far): one smooth shirt with real sleeves, collar, shoulder boards,
belt and buckle, one pair of trousers, leather shoes. Head, cap, hair, neck and hands are the ones made by people.py, taken from the library itself (commit BASE).
  python3 tools/cruise/crew.py [crew_man crew_woman]      needs numpy scipy opencv scikit-image bpy, and git history
Shapes are smooth unions of simple bodies measured off docs/refs/cruise/crew_and_hands.jpg (they are built with the arms as drawn, then the arms go down to the rig's rest pose),
painted by the front and back drawing. Towards the outline the drawing fades to plain cloth, the same in front and back, so there is no seam at the side."""
import os, sys, json, struct, subprocess, numpy as np, cv2
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter1d as g1, gaussian_filter as gf
from scipy.spatial import cKDTree
ME = os.path.dirname(os.path.abspath(__file__)); LIB = os.path.normpath(os.path.join(ME, '../..')); DIR = 'styles/modern/realistic/'; BASE = 'c938233'
TW, TH = 1152, 768; Q = 2688 / 2576.
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
smax = lambda a, b, k: (a + b + np.sqrt((a - b) ** 2 + k * k)) / 2
smin = lambda a, b, k: -smax(-a, -b, k)
# sheet pixels (2688 wide). c: middle front / back, top: crown, foot: soles, sh / wr: shoulder joint, wrist beside the middle, belt: its top and bottom row, sleeve: length along the arm (share of shoulder to wrist)
P = {
 'crew_man': dict(h=1.78, c=(277, 706), top=(60.5, 65.7), foot=739.8, sh=(68.9, 206.6), wr=(161.7, 392.3), belt=(357, 377), hem=709, sleeve=.52, bust=0,
                  collar=dict(inner=[(-16, 197), (-23, 183), (-28, 171)], outer=[(-45, 210), (-46, 195), (-45, 182)], back=(157, 173))),
 'crew_woman': dict(h=1.70, c=(277, 706), top=(798.3, 800.3), foot=1475.5, sh=(60.5, 943.3), wr=(154.4, 1131.2), belt=(1072, 1090), hem=1446, sleeve=.965, bust=1,
                  collar=dict(inner=[(-17, 933), (-20, 921), (-24, 908)], outer=[(-46, 945), (-46, 932), (-43, 919)], back=(900, 916))),
}
BONES = ['Root', 'Chest', 'Head', 'Thigh.L', 'Shin.L', 'Foot.L', 'UpperArm.L', 'Forearm.L', 'Grip.L', 'Thigh.R', 'Shin.R', 'Foot.R', 'UpperArm.R', 'Forearm.R', 'Grip.R']; BI = {n: i for i, n in enumerate(BONES)}
#        cloth cell, shirt, trousers, ring segments
LOD = {'': (.0065, 1900, 800, 24), '_mid': (.009, 640, 320, 16), '_far': (.014, 230, 130, 8)}

git = lambda p: subprocess.run(['git', '-C', LIB, 'show', f'{BASE}:{p}'], capture_output=True, check=True).stdout
def read(name):
    d = git(DIR + f'characters/{name}.glb'); L = struct.unpack_from('<I', d, 12)[0]; j = json.loads(d[20:20 + L]); B = d[28 + L:]
    def rd(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; k = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[a['type']]; return np.frombuffer(B, {5126: '<f4', 5123: '<u2', 5121: 'u1'}[a['componentType']], a['count'] * k, v.get('byteOffset', 0)).reshape(-1, k)
    p = j['meshes'][0]['primitives'][0]; A = p['attributes']; V = rd(A['POSITION']).astype(float); W = np.zeros((len(V), 15)); np.add.at(W, (np.arange(len(V))[:, None], rd(A['JOINTS_0']).astype(int)), rd(A['WEIGHTS_0'])); return j, V, rd(A['NORMAL']).astype(float), rd(A['TEXCOORD_0']).astype(float), rd(p['indices']).reshape(-1, 3).astype(int), W, -rd(j['skins'][0]['inverseBindMatrices'])[:, 12:15].astype(float)
def rot2(a, b): c, s = a @ b, a[0] * b[1] - a[1] * b[0]; return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])

# ---------- the drawing
SHEET = cv2.imread(LIB + '/docs/refs/cruise/crew_and_hands.jpg')[..., ::-1].astype(np.float32)
def crop(p, k):
    x0, y0 = int(p['c'][k]) - 192, int(p['top'][k] - 22 * Q); A = np.full((768, 384, 3), 214, np.float32); s = SHEET[y0:y0 + 725, max(x0, 0):x0 + 384]; A[:len(s), max(-x0, 0):max(-x0, 0) + s.shape[1]] = s
    g = ((A.max(-1) - A.min(-1) < 11) & (A.min(-1) > 190)).astype(np.uint8); g = cv2.morphologyEx(g, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); n, L, st, _ = cv2.connectedComponentsWithStats(g, connectivity=4); e = np.unique(np.r_[L[0], L[:, 0], L[:, -1]]); m = ~(np.isin(L, e) & (g > 0))
    for q in range(1, n):
        if st[q, 4] > 60 and st[q, 1] > 330: m &= ~cv2.dilate((L == q).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    n, L, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8)); return A, L == 1 + np.argmax(st[1:, 4]), (x0, y0)
def span(m, y, c=192):
    r = m[int(np.clip(round(y), 0, 767))]; a = b = int(c)
    while a > 0 and r[a - 1]: a -= 1
    while b < 383 and r[b + 1]: b += 1
    return a, b

class Fig:
    """measures of one figure in metres, arms as drawn"""
    def __init__(s, name):
        p = s.p = P[name]; s.name = name; s.A, s.m, (s.x0, s.y0) = crop(p, 0); s.B, s.mb, (s.bx0, s.by0) = crop(p, 1); s.mp = mp = p['h'] / (p['foot'] - p['top'][0]); s.j, s.V, s.N, s.UV, s.F, s.W, s.J = read(name)
        s.Y = lambda row: (p['foot'] - row) * mp; s.row = lambda y: p['foot'] - np.asarray(y) / mp - s.y0; s.col = lambda x: np.asarray(x) / mp + p['c'][0] - s.x0
        s.sh = np.array([p['sh'][0] * mp, s.Y(p['sh'][1])]); s.wr = np.array([p['wr'][0] * mp, s.Y(p['wr'][1])]); s.Lw = np.linalg.norm(s.wr - s.sh); s.d = (s.wr - s.sh) / s.Lw; s.n = np.array([-s.d[1], s.d[0]]); s.L1 = np.linalg.norm(s.J[BI['Forearm.R']] - s.J[BI['UpperArm.R']]); g = s.J[BI['Grip.R']][:2] - s.J[BI['UpperArm.R']][:2]; s.R = rot2(s.d, g / np.linalg.norm(g)); s.sh3 = s.J[BI['UpperArm.R']]
        clean = s.m & ~(s.A.max(-1) < 70); s.top = {}
        def gauge(t, S, sd): return next((i * .5 * mp for i in range(1, 160) if not s.m[int(np.clip(s.row(s.sh[1] + s.d[1] * t + S * s.n[1] * i * .5 * mp), 0, 767)), int(np.clip(s.col(sd * (s.sh[0] + s.d[0] * t + S * s.n[0] * i * .5 * mp)), 0, 383))]), .2)
        s.ts = np.linspace(.0, s.Lw, 30); go, gi = [g1(np.mean([[gauge(t, S, sd) for t in s.ts] for sd in (1, -1)], 0), 1) for S in (1, -1)]; gi = np.where(s.ts < .22, np.minimum(gi, go * 1.1), gi); s.go, s.gi = go, gi
        # shoulder line: highest bright pixel of each column
        xs = np.linspace(.055, s.sh[0] + .05, 24); ro = []
        for x in xs: ro.append(np.mean([np.flatnonzero(clean[int(s.row(s.sh[1]) - 45):, int(round(float(s.col(sd * x))))])[0] + int(s.row(s.sh[1]) - 45) for sd in (1, -1)]))
        s.xs = xs; s.yt = np.array([p['foot'] - (r + s.y0) for r in ro]) * mp
        yb, yp = s.Y(p['belt'][0]), s.sh[1] - .20; s.yb = yb; s.ybl = s.Y(p['belt'][1]); s.ym = (yb + s.ybl) / 2; ys = np.linspace(s.ybl - .02, yp, 26); hw = np.array([np.subtract(*span(s.m, s.row(y))[::-1]) / 2 * mp for y in ys]); hw = np.minimum(hw, s.sh[0] + .035); s.ys, s.hw = ys, g1(hw, 1., mode='nearest')
        s.EAR = .035; s.CHEEK = .060 if not p['bust'] else .050; s.EYE = .045 if not p['bust'] else .062                       # where the face stops, metres
        s.ycr = s.Y(p['belt'][0]) - .27 * p['h'] / 1.78                                                      # crotch
        yl = np.linspace(s.Y(p['hem']), s.ycr - .02, 22); L = []
        for y in yl:
            e = []
            for sd in (1, -1):
                c = np.interp(y, [.08, .5, .92], [s.J[11][0], s.J[10][0], s.J[9][0]]); a, b = span(s.m, s.row(y), s.col(sd * c)); f = sorted([(a - 192) * mp * sd, (b - 192) * mp * sd]); e.append((max(f[0], .004), f[1]))
            L.append(np.mean(e, 0))
        L = np.array(L); ok = yl > s.Y(p['hem']) + .05; L = np.stack([np.interp(yl, yl[ok], np.polyval(np.polyfit(yl[ok], L[ok, i], 4), yl[ok])) for i in (0, 1)], 1); s.yl = yl; s.li = g1(L[:, 0], 1.2, mode='nearest'); s.lo = g1(L[:, 1], 1.2, mode='nearest')
        yh = np.linspace(s.ycr - .05, yb, 16); s.yh = yh; s.hh = g1(np.array([np.subtract(*span(s.m, s.row(y))[::-1]) / 2 * mp for y in yh]), 1, mode='nearest')
    # ---- shapes: negative inside, about metres near the surface
    def depth(s, y):
        """front and back of the shirt"""
        k = s.p['h'] / 1.78; c = s.sh[1]; yy = [s.yb - .05, s.yb + .02, s.yb + .09, c - .19, c - .09, c, c + .06]
        if s.p['bust']: return np.interp(y, yy, np.array([.098, .102, .112, .124, .122, .092, .070])), np.interp(y, yy, np.array([.076, .080, .090, .092, .094, .086, .066]))
        return np.interp(y, yy, np.array([.108, .112, .124, .134, .130, .100, .078]) * k), np.interp(y, yy, np.array([.092, .096, .104, .110, .112, .100, .076]) * k)
    def trunk(s, x, y, z):
        w = np.interp(y, s.ys, s.hw); w = np.where(y > s.ys[-1], s.hw[-1] + (y - s.ys[-1]) * .05, w); zf, zb = s.depth(y); puff = sm(s.yb - .005, s.yb + .03, y) * sm(s.yb + .14, s.yb + .04, y); a = np.arctan2(z, x)
        w = w - .007 * sm(s.yb + .035, s.yb, y); rip = .0030 * puff * (np.sin(a * 11 + 1.) + .6 * np.sin(a * 17 + 2.)); D = np.where(z > 0, zf, zb) + .004 * puff - .008 * sm(s.yb + .03, s.yb - .005, y); q = 2.5
        r = (np.abs(x / w) ** q + np.abs(z / D) ** q) ** (1 / q); f = (r - 1) * np.minimum(w, D) * .9 - rip
        if s.p['bust']: f = f - .020 * np.exp(-((np.abs(x) - .072) / .062) ** 2 - ((y - (s.sh[1] - .125)) / .060) ** 2) * (z > 0) - .006 * np.exp(-(x / .05) ** 2 - ((y - (s.sh[1] - .13)) / .07) ** 2) * (z > 0)
        yt = np.interp(np.abs(x), s.xs, s.yt); yt = yt - 3.2 * np.maximum(np.abs(z + .008) - .028, 0) ** 2 / .1
        return smax(f, (y - yt) * .93, .030)
    def arm(s, x, y, z):
        x = np.abs(x); t = (x - s.sh[0]) * s.d[0] + (y - s.sh[1]) * s.d[1]; u = (x - s.sh[0]) * s.n[0] + (y - s.sh[1]) * s.n[1]; tc = np.clip(t, 0, s.Lw); go, gi = np.interp(tc, s.ts, s.go), np.interp(tc, s.ts, s.gi); c, r = (go - gi) / 2, (go + gi) / 2; rz = np.clip(r * 1.02, .034, .072) + .004 * sm(.12, .0, tc); T = s.p['sleeve'] * s.Lw
        flare = .004 * sm(T - .05, T, t) if s.p['sleeve'] < .8 else .0035 * sm(T - .062, T - .055, t); q = np.sqrt(((u - c) / (r + flare)) ** 2 + ((z - s.armz(t)) / (rz + flare)) ** 2); f = (q - 1) * np.minimum(r, rz)
        if s.p['sleeve'] > .8: f = f - .0022 * np.sin(t * 95 + 2 * np.arctan2(z, u - c)) * sm(.13, .20, t) * sm(T - .06, T - .10, t)
        cap = np.sqrt(np.maximum(f + r, 0) ** 2 + np.minimum(t, 0) ** 2) - r; return np.where(t < 0, cap, np.maximum(f, t - T)), t
    def armz(s, t): return np.interp(t, [0, s.L1, s.Lw], [s.sh3[2], s.J[13][2], s.J[14][2]])
    def shirt(s, X): x, y, z = np.moveaxis(X, -1, 0); a, t = s.arm(x, y, z); b = np.maximum(s.trunk(x, y, z), s.ybl + .008 - y); return smin(a, b, .026)
    def pants(s, X):
        x, y, z = np.moveaxis(X, -1, 0); x = np.abs(x); w = np.interp(y, s.yh, s.hh); k = s.p['h'] / 1.78; fem = s.p['bust']
        zf = np.interp(y, [s.ycr - .02, s.ycr + .10, s.yb], [.088, .108, .104] if not fem else [.082, .102, .094]); zb = np.interp(y, [s.ycr - .02, s.ycr + .04, s.ycr + .12, s.yb], [.090, .112, .120, .088] if not fem else [.086, .104, .108, .072]); D = np.where(z > 0, zf, zb); q = 2.3
        hip = ((np.abs(x / w) ** q + np.abs(z / D) ** q) ** (1 / q) - 1) * np.minimum(w, D) * .9; hip = np.maximum(smax(hip, s.ycr - y, .02), y - s.yb + .004)
        li, lo = np.interp(y, s.yl, s.li), np.interp(y, s.yl, s.lo); lo = lo - .016 * sm(s.ycr - .10, s.ycr, y); c, r = (li + lo) / 2, (lo - li) / 2; y0 = s.Y(s.p['hem']); lf = np.interp(y, [y0, y0 + .10, .50 * k, s.ycr], [.100, .084, .086, .084]); lb = np.interp(y, [y0, y0 + .10, .34 * k, .50 * k, s.ycr], [.082, .080, .086, .082, .094]); D = np.where(z > 0, lf, lb); q = 2.1
        a = np.arctan2(z, x - c); crease = .0035 * np.exp(-((np.abs(a) - np.pi / 2) / .16) ** 2) * sm(s.ycr + .02, s.ycr - .1, y); brk = .0035 * np.sin((y - y0) * 75 + 1.2 * np.cos(a)) * sm(y0 + .13, y0 + .03, y)
        leg = ((np.abs((x - c) / r) ** q + np.abs(z / D) ** q) ** (1 / q) - 1) * np.minimum(r, D) * .92 - crease - brk; return smin(hip, np.maximum(np.maximum(leg, y0 + .004 * np.sign(z) * np.minimum(np.abs(z) / .08, 1) - y), y - s.ycr - .06), .022)
    def down(s, V, N, W):
        for S, n in ((1, 'R'), (-1, 'L')): M = np.diag([S, 1., 1.]); R = M @ s.R @ M; o = np.r_[s.sh * [S, 1], 0]; j = s.J[BI['UpperArm.' + n]]; w = W[:, [BI[f'{a}.{n}'] for a in ('UpperArm', 'Forearm', 'Grip')]].sum(1, keepdims=True); o2 = np.r_[j[:2], 0]; V = V * (1 - w) + ((V - o) @ R.T + o2) * w; N = N * (1 - w) + (N @ R.T) * w
        return V, N
    def up(s, V, N, W):
        for S, n in ((1, 'R'), (-1, 'L')): M = np.diag([S, 1., 1.]); R = M @ s.R @ M; j = s.J[BI['UpperArm.' + n]]; w = W[:, [BI[f'{a}.{n}'] for a in ('UpperArm', 'Forearm', 'Grip')]].sum(1, keepdims=True) > .5; V = np.where(w, (V - np.r_[j[:2], 0]) @ R + np.r_[s.sh * [S, 1], 0], V); N = np.where(w, N @ R, N)
        return V, N

def carve(f, lo, hi, cell, n):
    """surface of f(points) < 0 in a box, with about n triangles"""
    from skimage.measure import marching_cubes; import bpy
    ax = [np.arange(a, b + cell, cell) for a, b in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); V, F, _, _ = marching_cubes(f(G), 0, spacing=(cell,) * 3); V = V + lo; F = F[:, ::-1]
    e = 1e-3; g = lambda V: np.stack([f(V + np.eye(3)[i] * e) - f(V - np.eye(3)[i] * e) for i in range(3)], -1) / (2 * e)
    if n < len(F):
        bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('d'); me.from_pydata(V.tolist(), [], F.tolist()); ob = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(ob); d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = n / len(F); d.use_symmetry = False; m = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); m.calc_loop_triangles(); V = np.array([v.co[:] for v in m.vertices]); F = np.array([t.vertices[:] for t in m.loop_triangles])
    c = V[F].mean(1); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); F = F if (nf * g(c)).sum() > 0 else F[:, ::-1]; return V, F
def normals(V, F, weld=True):
    nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ix = np.unique(V.round(6), axis=0, return_inverse=True)[1].ravel() if weld else np.arange(len(V)); n = np.zeros((ix.max() + 1, 3)); [np.add.at(n, ix[F[:, i]], nf) for i in range(3)]; n = n[ix]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12), nf / (np.linalg.norm(nf, axis=1, keepdims=True) + 1e-12)
def grid(rows, wrap=False):
    m, n = len(rows), len(rows[0]); F = [t for i in range(m - 1) for k in range(n if wrap else n - 1) for t in ((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n), (i * n + k, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))]; return np.concatenate(rows).astype(float), np.array(F)

# ---------- patches under the head picture (px): x0, y0, w, h
PATCH = dict(board=(772, 442, 150, 62), shoe=(772, 512, 150, 100), sole=(772, 620, 150, 24), belt=(932, 442, 210, 34), brass=(932, 484, 40, 40), dark=(980, 484, 40, 40), collar=(772, 656, 370, 60), cloth=(932, 534, 100, 100), navy=(1040, 534, 100, 100))
def puv(k, u, v): x, y, w, h = PATCH[k]; return np.stack([(x + 2 + np.clip(u, 0, 1) * (w - 4)) / TW, (y + 2 + np.clip(v, 0, 1) * (h - 4)) / TH], -1)

def build(s, suf):
    cell, nS, nP, seg = LOD[suf]; p = s.p; parts = []; near = suf == ''; J = s.J                                    # parts: V F N UV W, arms as drawn
    # ---- kept: head, cap, hair, neck, hands
    _, V, N, UV, F, W, _ = read(s.name + suf); V, N = s.up(V, N, W); hand = W[:, [BI[a + '.' + b] for a in ('Forearm', 'Grip', 'UpperArm') for b in 'LR']].sum(1); t = (np.abs(V[:, 0]) - s.sh[0]) * s.d[0] + (V[:, 1] - s.sh[1]) * s.d[1]; T = p['sleeve'] * s.Lw; yn = s.Y(p['collar']['back'][1]) - .055
    legs = W[:, [BI[a + '.' + b] for a in ('Thigh', 'Shin', 'Foot') for b in 'LR']].sum(1); arm = (hand > .9) & (legs < .05); keepv = (arm & (t > T - .06)) | ((W[:, 2] > .02) & (hand < .3) & (np.abs(V[:, 0]) < np.where(V[:, 1] > s.Y(p['collar']['back'][0]), .125, .078)) & (V[:, 1] > yn)); k = keepv[F].all(1) if near else keepv[F].sum(1) >= 2; k &= ~((legs[F].max(1) > .05)); F = F[k]
    a_ = arm & (t < T + .002); u = (np.abs(V[:, 0]) - s.sh[0]) * s.n[0] + (V[:, 1] - s.sh[1]) * s.n[1]; go, gi = np.interp(t, s.ts, s.go), np.interp(t, s.ts, s.gi); c = (go - gi) / 2
    slim = np.where(arm, 1 - (.10 if p['sleeve'] < .8 else 0) * sm(s.Lw - .02, s.Lw - .10, t), 1); inn = np.where(a_, .86 if near else .62, 1.); du = (u - c) * (slim * inn - 1) * arm; V[:, 0] += np.sign(V[:, 0]) * s.n[0] * du; V[:, 1] += s.n[1] * du; za = s.armz(t); V[:, 2] = np.where(arm, za + (V[:, 2] - za) * slim * inn, V[:, 2])
    
    if not near: e_ = np.where(arm, np.maximum(T - .015 - t, 0), 0); V[:, 0] += np.sign(V[:, 0]) * s.d[0] * e_; V[:, 1] += s.d[1] * e_
    for _ in range(25): q = (W[:, 2] > .02) & (~arm) & (V[:, 1] < s.Y(p['collar']['inner'][1][1])) & (s.shirt(V) > -.006); V[q] = V[q] * [.93, 1, .93] - [0, .001, 0]
    UV = UV.copy(); px, py = UV[:, 0] * TW, UV[:, 1] * TH; hd = (px > 768) & (W[:, 2] > .6); fx = np.polyfit(V[hd & (np.abs(px - 960) < 180), 0], px[hd & (np.abs(px - 960) < 180)], 1); fy = np.polyfit(V[hd, 1], py[hd], 1)
    first = first_part(*[read(s.name + suf)[i] for i in (1, 4)]); yc = (p['foot'] - p['collar']['back'][0]) * s.mp; jaw = yc + .012
    c = V[F].mean(1); wrong = (px[F] < 768).all(1) & (px[F] > 384).all(1) & first[F].all(1) & (W[F][:, :, 2].mean(1) > .5) & (c[:, 1] > jaw) & (c[:, 2] > s.EAR); side = (px[F] < 768).all(1) & (px[F] > 384).all(1) & first[F].all(1) & (W[F][:, :, 2].mean(1) > .02) & (np.abs(c[:, 0]) < .13) & (c[:, 1] <= jaw) & (c[:, 2] > -.012)
    q = np.unique(F[side]); n0 = len(V); lut = np.arange(n0); lut[q] = n0 + np.arange(len(q)); F = F.copy(); F[side] = lut[F[side]]; UV = np.r_[UV, np.stack([(p['c'][0] - s.x0 + V[q, 0] / s.mp) / TW, (p['foot'] - V[q, 1] / s.mp - s.y0) / TH], 1)]; V, N, W, first = np.r_[V, V[q]], np.r_[N, N[q]], np.r_[W, W[q]], np.r_[first, first[q]]
    q = np.unique(F[wrong]); n0 = len(V); V, N, W = np.r_[V, V[q]], np.r_[N, N[q]], np.r_[W, W[q]]; UV = np.r_[UV, np.stack([np.polyval(fx, V[q, 0]) / TW, np.polyval(fy, V[q, 1]) / TH], 1)]; lut = np.arange(n0); lut[q] = n0 + np.arange(len(q)); F = F.copy(); F[wrong] = lut[F[wrong]]; first = np.r_[first, np.ones(len(q), bool)]; hd = (UV[:, 0] * TW > 768) & first
    lim = s.CHEEK; mid = np.polyval(fx, 0) / TW; k_ = hd & (V[:, 1] < s.J[2][1] + s.EYE) & (V[:, 2] > (-.05 if not p['bust'] else s.EAR - .01)); lim = np.where((V[k_, 1] < jaw + .04) & (V[k_, 2] < .03), np.minimum(lim, .040), lim) * abs(fx[0]) / TW; UV[k_, 0] = mid + np.clip(UV[k_, 0] - mid, -lim, lim)       # side of the cheek: skin, not the hair or the wall behind it
    nk_ = first & (np.abs(V[:, 0]) < .13) & (V[:, 1] < jaw + .02); b_ = nk_ & (UV[:, 0] * TW > 384) & (UV[:, 0] * TW < 768); UV[b_, 1] = np.minimum(UV[b_, 1], (p['collar']['back'][0] - s.by0 + p['top'][1] - p['top'][0] - 4) / TH); f_ = nk_ & (UV[:, 0] * TW < 384); cx = p['c'][0] - s.x0; UV[f_, 0] = (cx + np.minimum(np.abs(UV[f_, 0] * TW - cx), 14)) / TW; UV[f_, 1] = np.minimum(UV[f_, 1], (p['collar']['inner'][0][1] - s.y0 - 4) / TH)
    ar = W[:, [BI[a + '.' + b] for a in ('Forearm', 'Grip', 'UpperArm') for b in 'LR']].sum(1) > .5; ta = (np.abs(V[:, 0]) - s.sh[0]) * s.d[0] + (V[:, 1] - s.sh[1]) * s.d[1]; sh_ = ar * (T + .014 - np.minimum(ta, T + .014)) / s.mp; bk = UV[:, 0] * TW > 384; UV[:, 0] += sh_ * s.d[0] * np.sign(V[:, 0]) * np.where(bk, -1, 1) / TW; UV[:, 1] += sh_ * -s.d[1] / TH
    u_, ix = np.unique(F, return_inverse=True); parts.append((V[u_], ix.reshape(-1, 3), N[u_], UV[u_], W[u_])); nhead = len(F)
    # ---- shirt
    lo, hi = np.array([-s.wr[0] - .06, min(s.ybl, s.wr[1]) - .03, -.16]), np.array([s.wr[0] + .06, s.sh[1] + .13, .20]); V, F = carve(s.shirt, lo, hi, cell, nS); c = V[F].mean(1); F = F[~((c[:, 1] < s.ybl + .010) & (s.trunk(*c.T) < .02) & (s.arm(*c.T)[0] > .01))]
    t = s.arm(*V.T)[1]; e_ = np.where((t > T - cell * 1.1) & (s.arm(*V.T)[0] > -.02) & (s.trunk(*V.T) > .01), T - t, 0); V = V + np.stack([np.sign(V[:, 0]) * s.d[0] * e_, s.d[1] * e_, 0 * e_], 1); lw = (V[:, 1] < s.ym) & (s.arm(*V.T)[0] > .01); V[lw] *= [.94, 1, .94]; V[lw, 1] = np.where(suf == '_far', s.ym, V[lw, 1]); x, y, z = V.T; a, t = s.arm(x, y, z); b = s.trunk(x, y, z); am = sm(-.016, .020, b - a) * sm(-.055, .045, t); fa = sm(s.L1 - .05, s.L1 + .05, t) * am; ch = sm(J[1][1] - .09, J[1][1] + .10, y); W = np.zeros((len(V), 15)); W[:, 1] = (1 - am) * ch; W[:, 0] = (1 - am) * (1 - ch); gr = sm(s.Lw - .03, s.Lw + .02, t) * fa * .5
    for S, n in ((1, 'R'), (-1, 'L')): q = x * S > 0; W[q, BI['UpperArm.' + n]] = (am - fa)[q]; W[q, BI['Forearm.' + n]] = (fa - gr)[q]; W[q, BI['Grip.' + n]] = gr[q]
    from scipy.sparse import coo_matrix; e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; e = np.r_[e, e[:, ::-1]]; A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(V),) * 2).tocsr(); A.data[:] = 1; dg = np.maximum(np.asarray(A.sum(1)), 1)
    for _ in range(4 if near else 1): W = .5 * W + .5 * (A @ W) / dg
    shirt = (V, W); parts += project(s, V, F, W, 'cloth', lambda c, nf: (nf @ np.array([0, 0, 0]) > 1) | ((s.arm(*c.T)[1] > T - .004) & (s.arm(*c.T)[0] < s.trunk(*c.T)) & ((np.abs(nf[:, 0]) * s.d[0] + nf[:, 1] * s.d[1]) > .8)))
    # ---- trousers
    lo, hi = np.array([-.26, s.Y(p['hem']) - .02, -.16]), np.array([.26, s.yb + .02, .16]); V, F = carve(s.pants, lo, hi, cell, nP); c = V[F].mean(1); F = F[~(c[:, 1] > s.yb - .010)]; x, y, z = V.T; W = np.zeros((len(V), 15)); th = sm(J[9][1] + .07, J[9][1] - .10, y); shn = sm(J[10][1] + .07, J[10][1] - .07, y); side = sm(-.022, .022, x)
    for q, n in ((side, 'R'), (1 - side, 'L')): W[:, BI['Thigh.' + n]] = th * (1 - shn) * q; W[:, BI['Shin.' + n]] = th * shn * q
    W[:, 0] = 1 - th; trousers = (V, W); parts += project(s, V, F, W, 'navy', lambda c, nf: (nf[:, 1] < -.7) & (c[:, 1] < s.Y(p['hem']) + .015))
    tree = {}
    def follow(V, which): k = tree.setdefault(id(which), cKDTree(which[0])); d, i = k.query(V, 3); w = 1 / np.maximum(d, 1e-4); w /= w.sum(1, keepdims=True); return (which[1][i] * w[..., None]).sum(1)
    def add(V, F, UV, W, flat=False):
        if flat: V, UV, W, F = V[F].reshape(-1, 3), UV[F].reshape(-1, 2), W[F].reshape(-1, 15), np.arange(F.size).reshape(-1, 3)
        N = normals(V, F, not flat)[0]; parts.append((V, F, N, UV, W))
    def ray(f, o, d, far=.3):
        """first point of the shape seen from outside: from o + d * far back towards o"""
        o = np.asarray(o, float); r = np.linspace(far, -.02, 330); f_ = f(o[:, None] + r[None, :, None] * np.asarray(d, float)[..., None, :]) < 0; i = np.argmax(f_, 1); return o + r[i][:, None] * d
    # ---- belt and buckle
    n = seg; a = np.arange(n) / n * 2 * np.pi; di = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); both = lambda X: np.minimum(s.shirt(X), s.pants(X)); w_ = (s.yb - s.ybl) / 2; ring = [ray(lambda X: np.minimum(s.trunk(*np.moveaxis(X, -1, 0)), s.pants(X)), np.stack([0 * a, 0 * a + y, 0 * a], 1), di) for y in (s.ym + w_, s.ym, s.ym - w_)]; r = np.maximum.reduce([np.linalg.norm(q[:, [0, 2]], axis=1) for q in ring]) + {'': .0035, '_mid': .0065, '_far': .014}[suf]
    dip = -.006 * np.cos(a) * (1 if near else 0); prof = [(w_, -.010), (w_, 0), (-w_, 0), (-w_, -.010)] if suf != '_far' else [(w_, 0), (-w_, 0)]; rows = [np.stack([np.sin(a) * (r + o), s.ym + h + dip, np.cos(a) * (r + o)], 1) for h, o in prof]; rows = [np.r_[q, q[:1]] for q in rows]; V, F = grid(rows); F = F[:, ::-1]; u = np.tile(np.linspace(0, 1, n + 1), len(rows)); v = np.repeat(np.linspace(0, 1, len(rows)) if len(rows) == 2 else [0, .04, .96, 1], n + 1)
    fl = normals(V, F)[1]; F = F if (fl * V[F].mean(1) * [1, 0, 1]).sum() > 0 else F[:, ::-1]; add(V, F, puv('belt', u, v), follow(V, trousers))
    if suf != '_far':
        bz = (r + .002)[0]; hw, hh, b_ = .021, w_ + .002, .0045; o = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]; i_ = [(-hw + b_, -hh + b_), (hw - b_, -hh + b_), (hw - b_, hh - b_), (-hw + b_, hh - b_)]; mk = lambda q, z: np.array([(x, s.ym + y + dip[0], bz + z) for x, y in q]); V, F = grid([mk(o, -.004), mk(o, .004), mk(i_, .004), mk(i_, -.002)], True); fl = normals(V, F)[1]; F = F if fl[8:16, 2].sum() > 0 else F[:, ::-1]; add(V, F, puv('brass', (V[:, 0] / hw + 1) / 2, (V[:, 1] - V[:, 1].min()) / (2 * hh)), follow(V, trousers), True)
        V, F = grid([np.array([(-.002, s.ym - .0025 + dip[0], bz + .004), (hw, s.ym - .0025 + dip[0], bz + .0055)]), np.array([(-.002, s.ym + .0025 + dip[0], bz + .004), (hw, s.ym + .0025 + dip[0], bz + .0055)])]); add(V, F, puv('brass', np.array([0, 1, 0, 1.]), np.array([0, 0, 1, 1.])), follow(V, trousers))
    # ---- shoulder boards
    m = {'': 7, '_mid': 3, '_far': 2}[suf]; q = {'': 5, '_mid': 3, '_far': 2}[suf]
    for S in (1, -1):
        xi = np.linspace(.110 if not p['bust'] else .100, s.sh[0] + (.036 if not p['bust'] else .030), m); g = np.linspace(-1, 1, q); hw = .027 * (1 - .22 * sm(.35, 0, np.linspace(0, 1, m))); X = np.array([[(S * x, 0, -.006 + h * v) for v in g] for x, h in zip(xi, hw)]); q0 = X.reshape(-1, 3).copy(); q0[:, 1] = s.sh[1] - .02; top = ray(s.shirt, q0, np.tile([0, 1., 0], (len(q0), 1)), .16)[:, 1].reshape(m, q); mid = np.polyval(np.polyfit(xi, top.max(1), 2 if m > 2 else 1), xi); Yb = .75 * mid[:, None] + .25 * top + .0045; X[..., 1] = Yb; th = .005
        V = np.concatenate([X.reshape(-1, 3) + [0, th, 0], X.reshape(-1, 3) - [0, .004, 0]]); U = np.tile(np.stack(np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, q), indexing='ij'), -1).reshape(-1, 2), (2, 1)); _, F = grid([X[i] for i in range(m)]); rim = [i for i in range(q)] + [i * q + q - 1 for i in range(1, m)] + [(m - 1) * q + i for i in range(q - 2, -1, -1)] + [i * q for i in range(m - 2, 0, -1)]; k0 = m * q; side = np.array([t for a, b in zip(rim, rim[1:] + rim[:1]) for t in ((a, b, b + k0), (a, b + k0, a + k0))]); up_ = normals(V, F)[1][:, 1].sum(); F = F if up_ > 0 else F[:, ::-1]; add(V, F, puv('board', U[:, 0], U[:, 1]), follow(V, shirt)); cen = V.mean(0); fl = normals(V, side)[1]; side = side if (fl * (V[side].mean(1) - cen)).sum() > 0 else side[:, ::-1]; add(V, side, puv('board', U[:, 0] * .96 + .02, U[:, 1] * 0 + .02), follow(V, shirt), True)
    # ---- collar: folded over, lies on the shirt; painted by the drawing it covers
    C = p['collar']; mp = s.mp; b0, b1 = s.Y(C['back'][0]), s.Y(C['back'][1]); I = np.array([(abs(x) * mp, s.Y(r)) for x, r in C['inner']]); O = np.array([(abs(x) * mp, s.Y(r)) for x, r in C['outer']]); fr = lambda q, o: ray(s.shirt, np.c_[q, 0 * q[:, 0]], np.tile([0, 0, 1.], (len(q), 1)))[:, 2] + o
    neck = parts[0][0]; nk = neck[(np.abs(neck[:, 1] - (b0 + b1) / 2 - .01) < .025) & (np.abs(neck[:, 0]) < .085) & (neck[:, 2] < .088)]; zc = (np.percentile(nk[:, 2], 97) + np.percentile(nk[:, 2], 3)) / 2; zr = (np.percentile(nk[:, 2], 97) - np.percentile(nk[:, 2], 3)) / 2; xr = np.percentile(np.abs(nk[:, 0]), 98)
    if suf != '_far':
        na = {'': 7, '_mid': 3}[suf]; an = np.linspace(np.radians(100), np.radians(180), na); ti = np.stack([np.sin(an) * (xr + .010), I[2][1] + (b0 - I[2][1]) * (1 - np.cos((an - an[0]) / (an[-1] - an[0]) * np.pi)) / 2, zc + np.cos(an) * (zr + .010)], 1); to = np.stack([np.sin(an) * (xr + .036), O[2][1] + (b1 - O[2][1]) * (1 - np.cos((an - an[0]) / (an[-1] - an[0]) * np.pi)) / 2, zc + np.cos(an) * (zr + .030)], 1)
        fz = fr(I, .008); inner = np.r_[np.c_[I, fz], ti]; outer = np.r_[np.c_[O, fr(O, .005)], to]
        for E_, o_ in ((outer, .004), (inner, .012)): surf = ray(s.shirt, E_[3:] * [1, 0, 1] + [0, s.sh[1] - .10, 0], np.tile([0, 1., 0], (len(E_) - 3, 1)), .30)[:, 1] + o_; surf = np.where(surf > s.sh[1] - .08, surf, 0); E_[3:, 1] = np.maximum(E_[3:, 1], np.minimum(surf, E_[3:, 1] + .035))
        for j_, q in enumerate(outer):   # rest the edge on the cloth
            for _ in range(40):
                f = s.shirt(q[None])[0]
                if f > .003: break
                q += [0, .0012 if j_ < 3 else 0, .0006 if j_ < 3 else -.0010 if q[2] < zc else 0]
        full = lambda E: np.r_[E, (E[:-1] * [-1, 1, 1])[::-1]]; mid = (inner + outer) / 2 + np.c_[(outer - inner)[:, :1] * .10, 0 * inner[:, 1] + .006, .004 * np.sign(inner[:, 2] - zc)]; low = inner * [.93, 1, 1] - [0, .034, 0]; low[:, 2] = zc + (low[:, 2] - zc) * .92; low[0] = inner[0] - [0, .004, .012]; low[1] = inner[1] - [0, .012, .012]; under = outer + (inner - outer) * .12 - [0, .005, 0]; under[:3, 2] -= .006
        E = [low, inner, mid, outer, under] if near else [inner, outer]; V, F = grid([full(e) for e in E]); fl = normals(V, F)[1]; sel = np.abs(V[F].mean(1) - [0, 0, zc]); out = V[F].mean(1) - [0, b0 - .02, zc]; k = 2 * (len(E[0]) * 2 - 2); F = F if (fl[k * (len(E) - 3 if near else 0):] * out[k * (len(E) - 3 if near else 0):]).sum() > 0 else F[:, ::-1]; nc = len(full(E[0])); ln = np.linspace(0, 1, nc); vv = [.02, .10, .55, .97, .03] if near else [.10, .97]; add(V, F, puv('collar', np.tile(ln, len(E)), np.repeat(vv, nc)), follow(V, shirt))
    # ---- pocket flaps
    if near:
        c0 = p['c'][0]; r0 = 215 if not p['bust'] else 0; y1, y2, y3 = (s.Y(q) for q in ((241, 257, 263) if not p['bust'] else (973, 989, 994)))
        for S, x1, x2 in ((1, 24, 66), (-1, 26, 70)) if not p['bust'] else ((1, 22, 61), (-1, 24, 63)):
            xs = np.linspace(x1, x2, 5) * mp; lowy = np.interp(np.linspace(0, 1, 5), [0, .5, 1], [y2, y3, y3 + .002]); rows = []
            for f_, o in ((0, .0005), (.5, .005), (1, .0065), (1, -.002)): q = np.stack([S * xs, y1 + (lowy - y1) * f_], 1); rows.append(np.c_[q, fr(q, o)])
            V, F = grid(rows); F = F if normals(V, F)[1][:, 2].sum() > 0 else F[:, ::-1]; parts += project(s, V, F, follow(V, shirt), 'cloth', lambda c, nf: np.zeros(len(c), bool), e=1.)
    # ---- shoes: upper, welt, heel
    n = {'': 14, '_mid': 8, '_far': 5}[suf]; fem = .90 if p['bust'] else 1.; a = np.linspace(0, np.pi, n // 2 + 1) if suf != '_far' else np.linspace(0, np.pi, 4)
    #      z     half width inside / outside  top
    Lz = [(-.080, .020, .020, .062), (-.074, .029, .030, .082), (-.045, .034, .036, .094), (-.005, .034, .037, .094), (.035, .036, .040, .080), (.075, .041, .046, .062), (.110, .042, .046, .053), (.140, .037, .039, .047), (.158, .029, .029, .041), (.169, .019, .019, .036), (.1735, .008, .008, .030)]; Lz = Lz if near else Lz[::3] + [Lz[-1]] if suf == '_mid' else [Lz[0], Lz[4], Lz[-1]]
    for S, nm in ((1, 'R'), (-1, 'L')):
        f = J[BI['Foot.' + nm]]; cx = lambda z: abs(f[0]) + .10 * max(z, 0) + .004; rows, U = [], []; zz = [l[0] for l in Lz]
        for z, wi, wo, h in Lz:
            ca, sa = np.cos(a), np.sin(a); hw = np.where(ca > 0, wo, wi) * fem; y = .018 + (h - .018) * np.abs(sa) ** .62; rows.append(np.stack([S * (cx(z) + np.sign(ca) * np.abs(ca) ** .8 * hw), y, np.full(len(a), z * (.97 if p['bust'] else 1.02))], 1)); U.append(np.stack([np.full(len(a), (z + .08) / .252), a / np.pi], 1))
        V, F = grid(rows); U = np.concatenate(U); fl = normals(V, F)[1]; F = F if fl[:, 1].sum() > 0 else F[:, ::-1]; Wf = np.tile(np.eye(15)[BI['Foot.' + nm]], (len(V), 1)); add(V, F, puv('shoe', U[:, 0], U[:, 1]), Wf)
        for r_ in (rows[0], rows[-1]): V = np.r_[r_, [r_.mean(0)]]; k = len(r_); F = np.array([(i, (i + 1) % k, k) for i in range(k)]); F = F if normals(V, F)[1][:, 2].sum() * (r_[0, 2]) > 0 else F[:, ::-1]; add(V, F, puv('shoe', np.full(k + 1, .02 if r_ is rows[0] else .97), np.linspace(0, 1, k + 1)), np.tile(np.eye(15)[BI['Foot.' + nm]], (k + 1, 1)))
        # sole: the outline a little wider, thin under the arch
        ed = np.array([(S * (cx(z) + (wo * fem + .004)), z) for z, wi, wo, h in Lz] + [(S * (cx(z) - (wi * fem + .004)), z) for z, wi, wo, h in Lz[::-1]]); ed[:, 1] *= (.97 if p['bust'] else 1.02) * 1.02; hz = lambda z: np.where((z > -.030) & (z < .040), .009, .0002); top = np.c_[ed[:, 0], np.full(len(ed), .021), ed[:, 1]]; bot = np.c_[ed[:, 0], hz(ed[:, 1]) if near else np.full(len(ed), .0002), ed[:, 1]]; V, F = grid([top, bot], True); cen = V.mean(0); F = F if (normals(V, F)[1] * (V[F].mean(1) - cen)).sum() > 0 else F[:, ::-1]; Wf = np.tile(np.eye(15)[BI['Foot.' + nm]], (len(V), 1)); add(V, F, puv('sole', np.tile(np.linspace(0, 1, len(ed)), 2), np.repeat([0, 1.], len(ed))), Wf)
        k = len(Lz); _, F = grid([top[:k], top[k:][::-1]]); F = F if normals(top, F)[1][:, 1].sum() > 0 else F[:, ::-1]; add(top, F, puv('sole', np.linspace(0, 1, 2 * k), np.zeros(2 * k)), Wf[:2 * k])
    off, out = 0, [[], [], [], [], []]
    for V, F, N, UV, W in parts:
        for l, x in zip(out, (V, F + off, N, UV, W)): l.append(x)
        off += len(V)
    V, F, N, UV, W = map(np.concatenate, out); V, N = s.down(V, N, W); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; return V, F, N, UV, W, nhead

def first_part(V, F):
    """vertices of the biggest connected piece (the body itself, not cap, hair or shoes)"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; w = np.unique(V.round(5), axis=0, return_inverse=True)[1].ravel(); a, b = w[F[:, [0, 1]].ravel()], w[F[:, [1, 2]].ravel()]; l = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(w.max() + 1,) * 2), False)[1][w]; return l == np.bincount(l[F[:, 0]]).argmax()

def project(s, V, F, W, plain, dark, e=.985):
    """front and back drawing on a cloth part; `dark` picks faces that look into a sleeve or trouser leg"""
    N, nf = normals(V, F); c = V[F].mean(1); cls = np.where(dark(c, nf), 2, np.where(nf[:, 2] > -.02, 0, 1)); out = []; p = s.p
    for k in (0, 1, 2):
        g = F[cls == k]
        if not len(g): continue
        u, ix = np.unique(g, return_inverse=True); q = V[u]
        if k == 2: uv = puv('dark', np.full(len(q), .5), np.full(len(q), .5))
        elif k == 0: uv = np.stack([(p['c'][0] - s.x0 + q[:, 0] / s.mp * e) / TW, (p['foot'] - q[:, 1] / s.mp - s.y0) / TH], 1)
        else: uv = np.stack([(384 + p['c'][1] - s.bx0 - q[:, 0] / s.mp * e) / TW, (p['top'][1] + (p['h'] - q[:, 1]) / s.mp - s.by0) / TH], 1)
        out.append((q, ix.reshape(-1, 3), N[u], uv, W[u]))
    return out

# ---------- the picture
def noise(seed, sig, shape): n = gf(np.random.default_rng(seed).normal(size=shape), sig); return n / n.std()
def paint(s):
    """living picture, and where it is new cloth (1) or still the old skin and head (0)"""
    old = cv2.imdecode(np.frombuffer(git(DIR + f'tex/{s.name}_c.jpg'), np.uint8), 1)[..., ::-1].astype(np.float32); C = old.copy(); new = np.zeros((TH, TW), np.float32); p = s.p; yy, xx = np.mgrid[0:768, 0:384]; tone = {}
    for k, (I, m, x0, y0) in enumerate(((s.A, s.m, s.x0, s.y0), (s.B, s.mb, s.bx0, s.by0))):
        off = 0 if k == 0 else (p['top'][1] - s.by0) - (p['top'][0] - s.y0); br = p['belt'][0] - s.y0 + off; bl = p['belt'][1] - s.y0 + off; cx = p['c'][k] - x0; mx, mn = I.max(-1), I.min(-1); col = p['collar']['back'][0] - s.y0 + off - 4; hem = p['hem'] - s.y0 + off
        shirt = m & (mx > 118) & (I[..., 0] - I[..., 2] < 42) & (yy > col) & (yy < br + 6); sk = m & (I[..., 0] - I[..., 2] > 48) & (mx > 90); sk = cv2.morphologyEx(sk.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
        shirt &= ~cv2.dilate(sk.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); shirt = cv2.morphologyEx(shirt.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0; shirt &= ~sk
        keepdark = m & (yy > col) & (yy < br - 2) & (np.abs(xx - cx) < 46) & ~sk; shirt |= keepdark; shirt[int(br) - (5 if k == 0 else 11):] = False
        trous = m & (I[..., 2] >= I[..., 0] - 4) & (mx < 110) & (yy > bl + 3) & (yy < hem - 3); trous = cv2.morphologyEx(trous.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
        X = np.abs(xx - cx - .5) * s.mp; Yy = (p['foot'] - p['top'][0] - (yy - (p['top'][k] - (y0)))) * s.mp; ta = (X - s.sh[0]) * s.d[0] + (Yy - s.sh[1]) * s.d[1]; ua = (X - s.sh[0]) * s.n[0] + (Yy - s.sh[1]) * s.n[1]; Ts = p['sleeve'] * s.Lw; onarm = (ua > -np.interp(ta, s.ts, s.gi) - .012) & (ta > .10) & (X > np.interp(Yy, s.ys, s.hw) + .004)
        bare = onarm & (ta > Ts + .003); ii = p['collar']['inner']; vx = np.interp(yy, [q[1] - s.y0 for q in ii[::-1]] + [ii[0][1] - s.y0 + 17], [abs(q[0]) for q in ii[::-1]] + [0]); neckz = (np.abs(xx - cx) < vx) & (yy < ii[0][1] - s.y0 + 17) if k == 0 else yy < p['collar']['back'][0] - s.y0 + off + 1; bare |= neckz
        tl = np.array([np.flatnonzero(m[int(col):, x])[0] + int(col) if m[int(col):, x].any() else 999 for x in range(384)]); board = (np.abs(xx - cx) > 38) & (np.abs(xx - cx) < 100) & (yy < tl[None] + 13); shirt = (shirt | (onarm & (ta < Ts - .004) & m & (mx > 118) & ~sk)) & ~bare & ~board & ~(onarm & (ta > Ts * (.86 if p['sleeve'] < .8 else 1))) & ~(cv2.dilate((m & (mx < 98) & (np.abs(xx - cx) > (72 if not p['bust'] else 57)) & (yy < br - 14)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0); sk = sk & (bare | (yy > bl))
        if p['sleeve'] < .8:
            zone = onarm & (ta > Ts - .02); ok = cv2.erode((m & sk & zone).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2) > 0; med = np.median(I[ok & (ta < s.Lw - .06)], 0); tone.setdefault('skin', med); D = I * (1 + (tone['skin'] / med - 1) * sm(s.Lw + .02, s.Lw - .06, ta)[..., None]); i = edt(~ok, return_indices=True)[1]; f = cv2.GaussianBlur(np.float32(sm(8, 2, edt(m & zone))), (0, 0), 1.2)[..., None]; G = D[i[0], i[1]] * (1 - f) + tone['skin'] * (1 + noise(15, 3, (768, 384)) * .015)[..., None] * f; a = (sm(s.Lw - .01, s.Lw - .07, ta) * (onarm | (edt(~(m & zone)) < 14)) * (ta > Ts - .02) * (X > np.interp(Yy, s.ys, s.hw) + .01))[..., None]; O = C[:768, 384 * k:384 * k + 384]; O[:] = O * (1 - a) + G * a
        for nm, M, fade in (('shirt', shirt, 9), ('trous', trous, 9)):
            med = np.median(I[M & (mx > (170 if nm == 'shirt' else 0))], 0)
            if k == 0: tone[nm] = med * (1.0 if nm == 'shirt' else 1.12)
            gain = (tone[nm] / med) if k else (tone[nm] / med); D = I * gain; l = D.mean(-1, keepdims=True); L = cv2.GaussianBlur(np.where(M[..., None], l, l[M].mean()).astype(np.float32), (0, 0), 1.3)[..., None]; D = D + .55 * (l - L)      # a little crisper
            E = cv2.erode(M.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2) > 0; i = edt(~E, return_indices=True)[1]; B = D[i[0], i[1]]; dist = edt(m & ~sk if nm == 'shirt' else M)
            row = noise(5, 5, 768)[:, None] * .010 + noise(6, (5, 2), (768, 384)) * .010; weave = noise(7, .6, (768, 384)) * .012; T = tone[nm] * (1 + (row + weave) * (1 if nm == 'shirt' else 2.2))[..., None]; f = sm(fade, 1.5, dist)[..., None]; f = np.where(M[..., None] | (dist < 2)[..., None], f, 1.); f = cv2.GaussianBlur(f.astype(np.float32), (0, 0), 1.2)[..., None] if f.ndim == 3 and f.shape[2] == 1 else f
            G = B * (1 - f) + T * f; G = G * (1 - (.16 * sm(.0035, .0012, np.abs(ta - Ts + (.028 if p['sleeve'] < .8 else .056))) * onarm)[..., None]) if nm == 'shirt' else G; zone = (yy > col - 6) & ((yy < br + 12) | (onarm & (ta < Ts + .003))) if nm == 'shirt' else (yy > bl - 14) & (yy < hem + 30); near_ = edt(~M) < 26; z = zone & near_
            hold = cv2.dilate((sk & (np.abs(xx - cx) < 60) if nm == 'shirt' else sk).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0                    # skin stays skin
            arms = sk & (np.abs(xx - cx) > 60); arms = cv2.dilate(arms.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; z &= ~hold & ~arms & (~bare if nm == 'shirt' else ~(onarm & (sk | (ta > Ts - .02)) & (X > np.interp(Yy, s.yh, s.hh) + .012))); a = z.astype(np.float32); O = C[:768, 384 * k:384 * k + 384]; O[:] = O * (1 - a[..., None]) + G * a[..., None]; new[:, 384 * k:384 * k + 384] = np.maximum(new[:, 384 * k:384 * k + 384], a)
    new[434:, 768:] = 1; C[434:, 768:] = tone['shirt'] * .8
    def put(k, I): x, y, w, h = PATCH[k]; C[y - 3:y + h + 3, x - 3:x + w + 3] = cv2.copyMakeBorder(np.clip(I, 0, 255).astype(np.float32), 3, 3, 3, 3, cv2.BORDER_REPLICATE)
    def sz(k): x, y, w, h = PATCH[k]; return h, w
    h, w = sz('board'); g = np.array([24, 27, 40.]) * (1 + .10 * noise(1, .6, (h, w)))[..., None]; y, x = np.mgrid[0:h, 0:w]; edge = np.minimum(np.minimum(y, h - 1 - y), np.minimum(x, w - 1 - x)); g = g * (1 + .5 * ((edge > 1) & (edge < 4)))[..., None]
    for c in (.66, .80): b = sm(.032, .020, np.abs(x / w - c)); br_ = .78 + .30 * np.sin((x + y) * 1.1) * .5 + .25 * sm(.02, 0, np.abs(x / w - c + .008)); g = g * (1 - b[..., None]) + np.array([198, 158, 78.]) * br_[..., None] * b[..., None]
    r = np.hypot(x - w * .11, y - h / 2); b = sm(8.5, 7, r); g = g * (1 - b[..., None]) + np.array([205, 168, 92.]) * (.65 + .5 * sm(8, 0, np.hypot(x - w * .11 + 2, y - h / 2 + 3)))[..., None] * b[..., None]; put('board', g)
    h, w = sz('shoe'); y, x = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]; g = np.array([40, 35, 33.] if not p['bust'] else [52, 38, 31.]) * (1 + .05 * noise(2, 1, (h, w)))[..., None]; g += 52 * np.exp(-((x - .84) / .07) ** 2 - ((y - .40) / .13) ** 2)[..., None] + 20 * np.exp(-((x - .16) / .06) ** 2)[..., None]; g *= (1 - .55 * sm(.012, .004, np.abs(x - .74 - .10 * (y - .5) ** 2)))[..., None]; lace = (np.abs(y - .5) < .085) & (x > .40) & (x < .66); g = np.where((lace & (np.sin(x * 150) > .1))[..., None], g * .45, np.where((np.abs(np.abs(y - .5) - .10) < .012)[..., None] & (x > .38)[..., None] & (x < .67)[..., None], g * .5, g)); g *= (.72 + .28 * sm(0, .12, np.minimum(y, 1 - y)))[..., None]; put('shoe', g)
    h, w = sz('sole'); y, x = np.mgrid[0:h, 0:w]; g = np.array([26, 23, 22.]) * (1 + .5 * (y < 5) * (x % 3 > 0))[..., None]; put('sole', g)
    h, w = sz('belt'); y, x = np.mgrid[0:h, 0:w]; g = np.array([44, 35, 31.]) * (1 + .10 * noise(3, (.8, 3), (h, w)) + .30 * np.exp(-((y - h * .35) / 6) ** 2))[..., None]; st = ((np.abs(y - 4) < 1) | (np.abs(y - h + 5) < 1)) & (x % 5 < 3); g = np.where(st[..., None], g * 1.7, g); g *= (.6 + .4 * sm(0, 3, np.minimum(y, h - 1 - y)))[..., None]; put('belt', g)
    h, w = sz('brass'); y, x = np.mgrid[0:h, 0:w]; put('brass', np.array([188, 152, 88.]) * (.80 + .35 * (1 - y / h) + .05 * noise(4, 1, (h, w)))[..., None]); h, w = sz('collar'); y, x = np.mgrid[0:h, 0:w]; g = tone['shirt'] * 1.02 * (1 + .012 * noise(8, 1, (h, w)) + .02 * noise(9, (5, 12), (h, w)))[..., None]; g *= (1 - .10 * sm(3, 0, np.abs(y - h * .86)) * (x % 4 < 3) - .16 * sm(h * .10, 0, y) - .07 * sm(h * .30, h * .08, y))[..., None]; put('collar', g); put('dark', np.full(sz('dark') + (3,), 1.) * np.array([44, 40, 36.])); put('cloth', np.full(sz('cloth') + (3,), 1.) * tone['shirt']); put('navy', np.full(sz('navy') + (3,), 1.) * tone['trous']); return C, new, old
def undead(s, C, new, old):
    """same person after the bite: skin and face from the old undead picture, the new uniform soiled"""
    o = cv2.imdecode(np.frombuffer(git(DIR + f'tex/{s.name}_zombie_c.jpg'), np.uint8), 1)[..., ::-1].astype(np.float32); D = C * np.array([.84, .85, .72]); cloth = C.mean(-1) > 105; n1, n2, n3 = noise(11, 16, (TH, TW)), noise(12, 5, (TH, TW)), noise(13, 1.6, (TH, TW)); g = sm(.3, 1.9, n1 + .35 * n2)[..., None] * .45; D = D * (1 - g) + D * np.array([.62, .56, .44]) * g
    p = s.p; yy, xx = np.mgrid[0:TH, 0:TW]
    def stain(cx, cy, rx, ry, seed, drip=0):
        nonlocal D; q = np.hypot((xx - cx) / rx, (yy - cy) / ry) + .22 * noise(seed, 7, (TH, TW)) + .10 * noise(seed + 1, 2, (TH, TW)); a = sm(1.0, .72, q)
        if drip: d = np.abs(noise(seed + 2, 3.2, TW))[None] * ry * drip; a = np.maximum(a, sm(4, 0, yy - cy - d) * sm(-2, 6, yy - cy) * (np.abs(xx - cx) < rx * .85) * .9)
        rim = sm(.30, .75, a) * sm(1., .8, a); a = (a * (.72 + .10 * noise(seed + 3, 4, (TH, TW))).clip(.4, .92))[..., None] * new[..., None]; D = D * (1 - a) + np.array([66, 15, 11.]) * (.16 + .74 * C.mean(-1, keepdims=True) / 220 - .05 * rim[..., None]) * a
    c = p['c'][0] - s.x0; r = lambda y: y - s.y0; col = p['collar']['back'][1]; b = p['c'][1] - s.bx0 + 384
    stain(c + 10, r(col + 40), 24, 17, 21, 1.5); stain(c - 46, r(col + 122), 13, 18, 31, .5); stain(c + 52, r(col + 330), 22, 34, 41); stain(b - 30, r(col + 44), 18, 20, 51, .9); stain(b + 30, r(col + 360), 20, 30, 61)
    hm = r(p['hem']); mud = (sm(hm - 90, hm, yy + 14 * n2) * .5 * (xx < 768))[..., None] * new[..., None]; D = D * (1 - mud) + np.array([58, 50, 38.]) * mud; k = new[..., None]; E = cv2.imdecode(np.frombuffer(git(DIR + f'tex/{s.name}_zombie_e.jpg'), np.uint8), 1).astype(np.float32); kk = cv2.dilate(new, np.ones((5, 5), np.uint8)); return D * k + o * (1 - k), E * (1 - cv2.resize(kk, (TW // 3, TH // 3), interpolation=cv2.INTER_AREA))[..., None]

def save(path, src, V, F, N, UV, W):
    """the old file with a new mesh in it: nodes, bones, material and picture names stay"""
    o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); w = (w / w.sum(1, keepdims=True)).astype('f4'); d = git(DIR + f'characters/{src}.glb'); L = struct.unpack_from('<I', d, 12)[0]; j = json.loads(d[20:20 + L]); ib = -np.zeros(1); J = read(src)[6]; m4 = np.tile(np.eye(4, dtype='f4'), (15, 1, 1)); m4[:, 3, :3] = -J; B, bv, ac = b'', [], []
    for a, ty, tg in ((V.astype('f4'), 'VEC3', 34962), (N.astype('f4'), 'VEC3', 34962), (UV.astype('f4'), 'VEC2', 34962), (o.astype('u1'), 'VEC4', 34962), (w, 'VEC4', 34962), (F.reshape(-1).astype('<u2'), 'SCALAR', 34963), (m4.reshape(15, 16), 'MAT4', None)):
        a = np.ascontiguousarray(a); bv.append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes, **({'target': tg} if tg else {}))); ac.append(dict(bufferView=len(bv) - 1, componentType={'f4': 5126, 'u2': 5123, 'u1': 5121}[a.dtype.str[1:]], count=len(a), type=ty, **(dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if len(ac) == 0 else {}))); B += a.tobytes() + b'\0' * (-a.nbytes % 4)
    j['meshes'][0]['primitives'][0].update(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2, JOINTS_0=3, WEIGHTS_0=4), indices=5); j['skins'][0]['inverseBindMatrices'] = 6; j['accessors'], j['bufferViews'], j['buffers'] = ac, bv, [dict(byteLength=len(B))]; j['asset']['generator'] = 'meshmoor tools/cruise/crew.py'
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(B)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(B), b'BIN\0') + B)

if __name__ == '__main__':
    for name in sys.argv[1:] or list(P):
        s = Fig(name); C, new, old = paint(s); Z, E = undead(s, C, new, old); T = f'{LIB}/{DIR}tex/{name}'; wr = lambda f, I, q=88: cv2.imwrite(f, np.clip(I, 0, 255).astype(np.uint8), [1, q]); wr(T + '_c.jpg', C[..., ::-1]); wr(T + '_zombie_c.jpg', Z[..., ::-1]); wr(T + '_zombie_e.jpg', E, 85)
        for suf in LOD:
            V, F, N, UV, W, nh = build(s, suf); O = f'{LIB}/{DIR}characters/'; save(O + name + suf + '.glb', name + suf, V, F, N, UV, W)
            if not suf: save(O + name + '_zombie.glb', name + '_zombie', V, F, N, UV, W)
            v0 = read(name + suf)[1]; print(name + suf, len(F), 'tris', nh, 'kept', os.path.getsize(O + name + suf + '.glb') // 1024, 'KB', 'box', V.min(0).round(3), V.max(0).round(3), 'was', v0.min(0).round(3), v0.max(0).round(3), flush=True)
