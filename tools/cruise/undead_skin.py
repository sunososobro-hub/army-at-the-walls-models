"""Undead skin of the eight cruise people in the grey green of hands_zombie, and sleeves without a seam for guest_4 and guest_6 (issue 114).
  python3 tools/cruise/undead_skin.py [name ...]      needs what crew.py needs, and git history (the old files are read from commit BASE)
Shapes, bones and names stay. Skin: the old pictures were lit bright green; the light and dark of that green goes through the colours measured on hands_zombie_c.jpg, then bruises, dirt and
veins are laid on by place on the body (3D noise), so they run on across the borders of the picture. The glow of the skin is cut down, the eyes keep theirs.
Sleeves: front and back drawing met in a jagged line down the side. Each arm now has a picture of its own, wrapped once round it, in the empty strip at the bottom of the atlas."""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crew; from crew import sm, gf, g1, edt, normals, TW, TH; from gowns import raster, comps, PATCH
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
crew.BASE = '03dd12e'; CH, TEX = crew.LIB + '/' + crew.DIR + 'characters/', crew.LIB + '/' + crew.DIR + 'tex/'
HEAD = dict(guest_1=(0, 0), guest_2=(1, 0), guest_3=(2, 0), guest_4=(3, 0), guest_5=(0, 1), guest_6=(1, 1), crew_man=(2, 1), crew_woman=(3, 1))   # place in docs/refs/cruise/heads_zombie.jpg
jpg = lambda f: cv2.imdecode(np.frombuffer(crew.git(crew.DIR + 'tex/' + f), np.uint8), 1)[..., ::-1].astype(np.float32)
#            light of the old green -> skin
RAMP = np.array([(0, 9, 9, 6), (.15, 27, 26, 17), (.3, 56, 59, 37), (.45, 90, 95, 62), (.6, 120, 129, 88), (.75, 147, 158, 112), (.9, 168, 180, 133), (1.1, 186, 197, 152)])
HAIRP = ('guest_4', 'guest_6'); HAIR = dict(guest_4=1, guest_6=1, guest_2=0, guest_1=.8, guest_3=1, guest_5=1, crew_man=1, crew_woman=1)      # how much of the hair is taken back from the living picture
GLOW = np.array([.185, .275, .120])      # of the skin's own colour scale; eyes are kept

# ---------- 3D noise
class Noise:
    def __init__(s, seed, n=64): g = np.random.default_rng(seed).normal(size=(n,) * 3); g = gf(g, 1., mode='wrap'); s.g = g / g.std(); s.n = n
    def __call__(s, P, cell): q = np.moveaxis(P / cell, -1, 0); return map_coordinates(s.g, q % s.n, order=1, mode='grid-wrap')

def bake(V, F, UV):
    """place on the body of every texel; texels nobody uses take the nearest one"""
    Z, P = raster(UV * [TW, TH] - .5, F, V, TW, TH); i = edt(~Z, return_indices=True)[1]; return Z, P[i[0], i[1]]

# ---------- sleeves
STRIP = dict(y=612, h=152, x=(4, 388), w=376); TURN = 7.9     # angle covered by the picture: one turn and a bit, so the triangles over the wrap have room
class Arms:
    """arm coordinates in the rest pose: t down the arm, a round it (0 = outside, + = front, +-pi = towards the body)"""
    def __init__(s, name):
        s.name = name; _, V, _, UV, F, W, J = crew.read(name); s.J = J[[12, 13, 14]] * [1, 1, 1]; s.J[:, 0] = np.abs(s.J[:, 0]); d = np.diff(s.J, axis=0); s.l = np.linalg.norm(d, axis=1); s.d = d / s.l[:, None]; s.ts = np.linspace(-.05, s.l.sum() + .02, 40); s.c = np.zeros((40, 2)); s.gap = 0
        q = s.pick(V, UV, F, W)[0]; v = V[np.unique(F[q])]; t, o, z = s.loc(v); c = np.array([[(np.percentile(k[m], 4) + np.percentile(k[m], 96)) / 2 if (m := np.abs(t - x) < .03).sum() > 6 else np.nan for k in (o, z)] for x in s.ts])
        for i in (0, 1): k = ~np.isnan(c[:, i]); s.c[:, i] = g1(np.interp(s.ts, s.ts[k], c[k, i]), 2, mode='nearest')
        cl = s.pick(V, UV, F, W)[1][q]; T = s.loc(V[F[q]].reshape(-1, 3))[0].reshape(-1, 3); s.t0, s.cuff, s.t1 = T[cl].min() - .015, T[cl].max(), T.max() + .01; s.gap = max(s.cuff - T[~cl].min(), 0) + .02 if (~cl).any() else 0
    def loc(s, V):
        x = np.abs(V[:, 0]); y, z = V[:, 1], V[:, 2]; t = (s.J[0, 1] - y) / (s.J[0, 1] - s.J[2, 1]) * s.l.sum(); ax = np.interp(-y, -s.J[:, 1], s.J[:, 0]); k = (s.J[2] - s.J[1]) / (s.J[2, 1] - s.J[1, 1]); ax = np.where(y < s.J[2, 1], s.J[2, 0] + k[0] * (y - s.J[2, 1]), ax); az = np.interp(-y, -s.J[:, 1], s.J[:, 2])
        return t, x - ax, z - az
    def pick(s, V, UV, F, W):
        """triangles that move to the new picture (cloth or bare arm, not hand, not the inside of the cuff); which of them are cloth"""
        l = comps(V, F); c = V[F].mean(1); t, o, z = s.loc(c); arm = W[:, [6, 7, 12, 13]].sum(1)[F].mean(1); hand = W[:, [8, 14]].sum(1)[F].mean(1); old = (UV[F][:, :, 0].max(1) < 768 / TW); trunk = l[F[:, 0]] == np.bincount(l[F[:, 0]][W[F][:, :, 0].min(1) > .5]).argmax()
        q = old & (np.abs(o) < (.085 if len(F) > 5000 else .10)) & np.where(trunk, ((t > .02) & (arm > .45)) if len(F) > 5000 else (s.loc(V)[0][F].max(1) > .045) & (arm > .22), (V[F][:, :, 1].min(1) > s.J[2, 1] + .035)); return q, trunk
    def polar(s, V): t, o, z = s.loc(V); return t, np.arctan2(z - np.interp(t, s.ts, s.c[:, 1]), o - np.interp(t, s.ts, s.c[:, 0]))
    def uv(s, side, t, a, cloth):
        u = (t - s.t0 + np.where(cloth, 0, s.gap)) / (s.t1 - s.t0 + s.gap); return np.stack([STRIP['x'][side] + 4 + u * (STRIP['w'] - 8), STRIP['y'] + 4 + (a + np.pi + .1) / TURN * (STRIP['h'] - 8)], -1)
    def remap(s, V, UV, F, W):
        """new corner UVs (px) of the moved triangles"""
        q, cl = s.pick(V, UV, F, W); f = F[q]; t, a = s.polar(V); A = a[f]; w = np.ptp(A, axis=1) > np.pi; A = np.where(w[:, None] & (A < 0), A + 2 * np.pi, A); side = (V[f][:, :, 0].mean(1) > 0).astype(int); X = np.array(STRIP['x'])[side]
        u = np.clip((t[f] - s.t0 + np.where(cl[q], 0, s.gap)[:, None]) / (s.t1 - s.t0 + s.gap), 0, 1); return q, np.stack([X[:, None] + 4 + u * (STRIP['w'] - 8), STRIP['y'] + 4 + (A + np.pi + .1) / TURN * (STRIP['h'] - 8)], -1), cl[q]
    def move(s, suf):
        j, V, N, UV, F, W, J = crew.read(s.name + suf); q, P, _ = s.remap(V, UV, F, W); C = np.stack([np.repeat(np.arange(len(F)), 3) * 0 + F.ravel()], 1).astype(float); U = UV[F].copy(); U[q] = P / [TW, TH]; key = np.c_[C, U.reshape(-1, 2).round(6)]; u, first, ix = np.unique(key, axis=0, return_index=True, return_inverse=True); o = F.ravel()[first]
        crew.save(CH + s.name + suf + '.glb', s.name + suf, V[o], ix.reshape(-1, 3), N[o], U.reshape(-1, 2)[first], W[o]); return len(V), len(o), len(F)
    def paint(s, pics):
        """wrap the old pictures round the arms, front and back flowing into each other. pics: full size pictures, changed in place"""
        _, V, _, UV, F, W, _ = crew.read(s.name); q, P, cl = s.remap(V, UV, F, W); f = F[q]; H, w = STRIP['h'], STRIP['w']; turn = 2 * np.pi / TURN * (H - 8); row0 = 4 + (np.pi + .1) / TURN * (H - 8); back = (UV[f][:, :, 0].mean(1) > 384 / TW).astype(float)
        for side, X in enumerate(STRIP['x']):
            k = np.flatnonzero((V[f][:, :, 0].mean(1) > 0) == side); p = P[k] - [X, STRIP['y']]; at = np.c_[UV[f[k]].reshape(-1, 2) * [TW, TH], np.repeat(back[k], 3)]; at = np.r_[at, at, at]; p3 = np.concatenate([p.reshape(-1, 2) + [0, o * turn] for o in (0, 1, -1)]); Z, O = raster(p3 - .5, np.arange(len(p3)).reshape(-1, 3), at, w, H)
            col = np.arange(w); tc = col / w; edge = [np.flatnonzero(Z.any(0))[0], np.flatnonzero(Z.any(0))[-1]]; yy = np.arange(H)[:, None] * np.ones(w); th = (yy - row0) / turn * 2 * np.pi; th = (th + np.pi) % (2 * np.pi) - np.pi
            wd = np.interp(col, [edge[0], edge[0] + 26, edge[1] - 26, edge[1]], [.85, .95, .95, .25]); fr = np.sin(th) * 1.0
            for I in pics:
                S = cv2.remap(I, np.float32(O[..., 0] - .5), np.float32(O[..., 1] - .5), cv2.INTER_LINEAR); L = []
                for b in (0, 1):
                    ok = Z & (np.abs(O[..., 2] - b) < .01); ok = cv2.erode(ok.astype(np.uint8), np.ones((9, 1), np.uint8)) > 0; ok |= False; D = S.copy(); lo = np.zeros_like(S)
                    i = edt(~ok, sampling=(1, 2.5), return_indices=True)[1]; m = np.clip(2 * i[0] - yy, 0, H - 1).astype(int); mk = ok[m, i[1]]; r = np.where(mk, m, i[0]); near = S[i[0], i[1]]; D = np.where(ok[..., None], S, S[r, i[1]]); d = edt(~ok)[..., None]; D = np.where(ok[..., None], D, gf(D, (2.5, 1.5, 0)) * np.clip(d / 8, 0, 1) + D * (1 - np.clip(d / 8, 0, 1))); L.append(D)
                a = sm(-wd, wd, fr)[..., None]; R = L[1] * (1 - a) + L[0] * a; per = lambda q: gf(np.tile(q[:int(round(turn))], (3, 1, 1)), (9, 5, 0), mode='nearest')[int(round(turn)):][:H]; lo = per(R); lo = np.concatenate([lo, lo])[:H]; R = R - .8 * (lo - lo[:int(round(turn))].mean(0)) ; i = edt(~Z.any(0)[None].repeat(H, 0), return_indices=True)[1]; I[STRIP['y'] - 2:STRIP['y'] + H, X:X + w] = np.r_[R[:1], R[:1], R][:, i[1][0]]
        return pics

def border(j, V, N, UV, F, W, J):
    """points on the borders between the pictures, round the shoulders, arms and neck"""
    l = comps(V, F)[F[:, 0]]; trunk = l == np.bincount(l[W[F][:, :, 0].min(1) > .5]).argmax(); u, y = UV[F][:, :, 0] * TW, UV[F][:, :, 1] * TH; k = np.where((u.max(1) < 768) & (y.min(1) > STRIP['y'] - 1), 2, np.where(u.max(1) < 768, (u.mean(1) > 384) * 1, np.where((u.min(1) > 768) & (y.max(1) < 436) & trunk, 3, 9)))
    w = np.unique(V.round(5), axis=0, return_inverse=True)[1].ravel(); E = {}; low = J[12][1] - .13
    for i in np.flatnonzero((k < 9) & (W[:, [8, 14]].sum(1)[F].max(1) < .5) & (trunk | (k == 2))):
        for q in ((0, 1), (1, 2), (2, 0)): E.setdefault(tuple(sorted((w[F[i][q[0]]], w[F[i][q[1]]]))), []).append((k[i], F[i][q[0]], F[i][q[1]]))
    return np.array([V[e[0][1]] + (V[e[0][2]] - V[e[0][1]]) * t for e in E.values() if len({x[0] for x in e}) > 1 and {x[0] for x in e} != {0, 3} and (V[e[0][1]][1] > low or not trunk.any()) for t in (.1, .3, .5, .7, .9)])
def close_seams(name, V, F, UV, W, pics):
    """dress, neck and arms: next to the border between front drawing, back drawing and arm picture the colour becomes a mean of its surroundings on the body, the same on both sides"""
    kind = lambda f: np.where(UV[f][:, :, 1].min(1) * TH > STRIP['y'] - 1, 2, np.where(UV[f][:, :, 0].max(1) * TW > 768, 9, np.where(UV[f][:, :, 0].mean(1) * TW > 384, 1, 0))); k = kind(F); k[(UV[F][:, :, 1].min(1) * TH > STRIP['y'] - 1) & (UV[F][:, :, 0].max(1) * TW > 768)] = 9; c = V[F].mean(1); hand = W[:, [8, 14]].sum(1)[F].max(1)
    l = comps(V, F)[F[:, 0]]; trunk = l == np.bincount(l[W[F][:, :, 0].min(1) > .5]).argmax(); k[(k == 9) & trunk & (UV[F][:, :, 0].min(1) * TW > 768) & (UV[F][:, :, 1].max(1) * TH < 436)] = 3; T = cKDTree(np.concatenate([border(*new(name + q)) for q in ('', '_mid', '_far')]))
    keep = (k < 9) & (hand < .5); arm = ~trunk
    fk = np.flatnonzero(keep); fk = fk[np.argsort(-T.query(V[F[fk]].mean(1))[0])]          # where the picture is folded and read twice, the place nearer to a border counts
    Z, P = raster(UV * [TW, TH] - .5, F[fk], V, TW, TH); Za = raster(UV * [TW, TH] - .5, F[keep & arm], V, TW, TH)[0]; D = np.full((TH, TW), 9.); D[Z] = T.query(P[Z])[0]
    sel = Z & (D < .05); near = Z & (D < .13); yx = np.argwhere(near); pn = P[near] + Za[near][:, None] * [0, 5., 0]; hi = lambda p: (np.abs(p[:, 0]) < .11) & (p[:, 1] > 1.32) & (p[:, 1] < 3); sc = lambda p, h: p / np.where(h[:, None], np.array([.030, .006, .030]), np.array([.026, .020, .026])); al = sm(.050, .016, D[sel])[:, None]; ps = P[sel] + Za[sel][:, None] * [0, 5., 0]; src = [I[near].copy() for I in pics]; out = [np.zeros((len(ps), 3)) for _ in pics]
    for h in (True, False):
        m = np.flatnonzero(hi(ps) == h)
        bx = np.unique(np.round(pn / ([.006, .003, .006] if h else .006)).astype(int), axis=0, return_inverse=True)[1].ravel(); nb = np.bincount(bx); mean = lambda q: np.stack([np.bincount(bx, q[:, i]) / nb for i in range(3)], 1); pc = mean(pn); cs = [mean(q) for q in src]; t = cKDTree(sc(pc, np.full(len(pc), h)))   # one sample for every 6 mm
        for a in range(0, len(m), 4000):
            mm = m[a:a + 4000]; d, i = t.query(sc(ps[mm], np.full(len(mm), h)), 160, distance_upper_bound=3.); g = np.exp(-d ** 2 / 2) * np.isfinite(d); i = np.minimum(i, len(pc) - 1); g /= g.sum(1, keepdims=True) + 1e-9
            for o, s_ in zip(out, cs): o[mm] = (s_[i] * g[..., None]).sum(1)
    grain = crew.noise(71, 1.3, (TH, TW))[sel][:, None] * .025
    for I, o in zip(pics, out): I[sel] = I[sel] * (1 - al) + o * (1 + grain) * al
    for I in pics: i = edt(~Z, return_indices=True)[1]; r = ~Z & (edt(~Z) < 4) & (np.arange(TW)[None] < 768); I[r] = I[i[0], i[1]][r]

# ---------- skin
def skin(name, Z, E, L, V, F, UV):
    """Z: undead picture, E: its glow (same size), L: living picture"""
    used, P = bake(V, F, UV); R, G, B = np.moveaxis(Z, -1, 0); ex = (G - R) / (G + 6); m = sm(.05, .20, ex) * sm(.32, .44, (G - B) / (G + 6)); l = G / 232.
    # hair and cloth that caught the green light: the living picture, faded. Skin the old mask had left out: into the same colours
    lr, lg, lb = np.moveaxis(gf(L, (1.5, 1.5, 0)), -1, 0); lum = (lr + lg + lb) / 3; sat = (lr - lb) / (lr + 6); isskin = sm(88, 118, lum) * sm(.20, .28, sat) * sm(.62, .50, sat)
    box = np.zeros((TH, TW), bool); box[:434, 768:] = 1; box[:125, :768] = 1; x, y, w, h = PATCH['hair']; hairy = np.zeros((TH, TW)); hairy[box] = (1 - isskin)[box]
    if name in HAIRP: x, y, w, h = PATCH['hair']; hairy[y - 3:y + h + 3, x - 3:x + w + 3] = 1; m[y - 3:y + h + 3, x - 3:x + w + 3] = 1
    fade = (L.mean(-1, keepdims=True) * .35 + L * .65) * (np.array([.74, .73, .64]) + sm(140, 175, lum)[..., None] * (name != 'guest_4') * np.array([.02, .05, .0])); c0, r0 = HEAD[name]; mx, my = crew_mouth(name); yy, xx = np.mgrid[0:TH, 0:TW]; fc = sm(1.15, .9, np.hypot((xx - 792 - mx) / 78, (yy - my + 45) / 105)); reach = cv2.dilate(np.uint8(m > .5), np.ones((41, 41), np.uint8)) * used; pale = sm(130, 160, lum) * sm(.07, .13, sat) * sm(.62, .50, sat) * (np.ones((TH, TW)) if name == 'guest_2' else fc); isskin = np.maximum(isskin, pale); hairy = hairy * (1 - fc * sm(95, 125, lum)); hk = (hairy * m)[..., None] * HAIR.get(name, 0); miss = np.maximum(fc, reach) * isskin; l = l * m + (1 - m) * (.35 * R / .80 + .5 * G / .86 + .15 * B / .70) / 255; pm = miss * (1 - m); lp = gf(l * pm, 7) / (gf(pm, 7) + 1e-3); lg = gf(l * m, 16) / (gf(m, 16) + .02); fx = miss * (1 - m) * (gf(m, 16) > .05); l = l + (np.minimum(lp, lg) - lp) * fx; m = np.maximum(m, miss)
    m0 = m; m = m * (1 - hk[..., 0]); Z = Z * (1 - hk) + fade * hk; 
    n = [Noise(i) for i in range(1, 9)]
    warp = np.stack([n[i](P, .05) for i in (0, 1, 2)], -1) * .012 + np.stack([n[i](P, .016) for i in (3, 4, 5)], -1) * .003; Q = P + warp
    l = np.where(l > .62, .62 + (l - .62) * .6, l)
    col = np.stack([np.interp(l, RAMP[:, 0], RAMP[:, i]) for i in (1, 2, 3)], -1)
    face = np.zeros((TH, TW)); face[:434, 768:] = 1
    big, mid_, fine = n[0](Q, .030), n[1](Q, .012), n[2](Q, .0035)
    col *= (1 + .06 * np.clip(big, -2, 2) + .07 * np.clip(mid_, -2, 2) + .05 * fine)[..., None]
    k = (sm(.55, 1.7, n[3](Q, .026) + .35 * mid_) * .42)[..., None]; col = col * (1 - k) + col * np.array([1.02, .74, .82]) * .86 * k          # bruises
    k = (sm(.7, 1.9, n[4](Q, .020) + .5 * n[5](Q, .006)) * .62)[..., None]; col = col * (1 - k) + (col * .35 + np.array([24, 17, 9.])) * k        # dirt
    v = np.abs(n[6](Q, .034)); g = sm(.075, .012, v) * sm(-.3, .8, n[7](P, .06)); g2 = sm(.09, .02, np.abs(n[5](Q + .3, .019))) * sm(.3, 1.2, n[7](P + .5, .05)) * .7; g = (np.maximum(g, g2) * .50 * sm(.12, .4, l))[..., None]; col = col * (1 - g) + col * np.array([.56, .74, .80]) * .92 * g       # veins
    eye = sm(.10, .30, (np.minimum(R, G) - B) / (G + 30)) * sm(.86, .96, R / (G + 1)) * face * sm(110, 150, R); m = m * (1 - eye)
    out = Z * (1 - m[..., None]) + col * m[..., None]
    c, r = HEAD[name]; A = cv2.imread(crew.LIB + '/docs/refs/cruise/heads_zombie.jpg')[..., ::-1].astype(np.float32)[r * 378 + 2:r * 378 + 378, c * 336:c * 336 + 336]; A = np.concatenate([A, A[-1:].repeat(58, 0)]); A = cv2.copyMakeBorder(A, 0, 0, 24, 24, cv2.BORDER_REPLICATE); rd = (A[..., 0] - A[..., 1:].max(-1)) / (A[..., 0] + 12); base = gf(rd, 14)
    p = crew_mouth(name); yy, xx = np.mgrid[0:434, 0:384]; near = sm(1.15, .85, np.hypot((xx - p[0] - 24) / 40, (yy - p[1] - 8) / 38)); b = (sm(.10, .24, rd - base) * near)[..., None]; b *= m[:434, 768:, None] > .15; H = out[:434, 768:]; H[:] = H * (1 - b) + (A * np.array([.85, .55, .5])) * b
    E = np.maximum(E, 0); g = E.max(-1); ey = sm(.75, .95, np.maximum(E[..., 0], 0) / (np.maximum(E[..., 1], 0) + 1)) * sm(60, 110, g) * face; ey = cv2.GaussianBlur(np.float32(ey), (0, 0), 1.); sk = (np.clip(l, 0, 1) * 255)[..., None] * GLOW * (np.clip(E[..., 1] / 117 / np.maximum(l, .12), 0, 1) * m)[..., None]
    return out, E * ey[..., None] + sk * (1 - ey[..., None]), m
import re
def crew_mouth(name):
    """middle and height of the mouth in the close-up, from the table in people.py"""
    t = open(os.path.join(crew.ME, 'people.py')).read(); h = [float(x) for x in re.search(r"'%s'.*?head=\(([^)]*)\)" % name, t)[1].split(',')]; return h[0] - (h[0] // 336) * 336, h[5] - (378 if h[1] > 378 else 0)

def new(n):
    g, crew.git = crew.git, lambda p: open(crew.LIB + '/' + p, 'rb').read()
    try: return crew.read(n)
    finally: crew.git = g

if __name__ == '__main__':
    for name in sys.argv[1:] or list(HEAD):
        C, Z, E = jpg(name + '_c.jpg'), jpg(name + '_zombie_c.jpg'), cv2.resize(jpg(name + '_zombie_e.jpg'), (TW, TH), interpolation=cv2.INTER_CUBIC)
        def wr(f, I, q):
            lim = 1.08 * len(crew.git(crew.DIR + 'tex/' + name + f))
            while (d := cv2.imencode('.jpg', np.clip(I, 0, 255).astype(np.uint8)[..., ::-1], [1, q])[1]).size > lim: q -= 1
            open(TEX + name + f, 'wb').write(d.tobytes())
        if name in ('guest_4', 'guest_6'):
            A = Arms(name); A.paint([C, Z, E]); print(name, *[A.move(s) for s in ('', '_mid', '_far', '_zombie')]); _, V, _, UV, F, W, _ = new(name); close_seams(name, V, F, UV, W, [C, Z, E]); wr('_c.jpg', C, 88)
        _, V, _, UV, F, W, _ = new(name + '_zombie'); Z, E, m = skin(name, Z, E, C, V, F, UV); wr('_zombie_c.jpg', Z, 88); wr('_zombie_e.jpg', cv2.resize(np.float32(E), (TW // 3, TH // 3), interpolation=cv2.INTER_AREA), 85)
        print(name, 'skin', round(float(m.mean()), 3), *[f'{k} {os.path.getsize(TEX + name + k)} was {len(crew.git(crew.DIR + "tex/" + name + k))}' for k in ('_c.jpg', '_zombie_c.jpg', '_zombie_e.jpg')], flush=True)
