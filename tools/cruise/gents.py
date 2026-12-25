"""New evening dress for the three gentlemen (guest_1 velvet, guest_3 double-breasted, guest_5 ivory; living and undead, _mid, _far): one jacket with real sleeves, rolled lapels,
collar, flaps and buttons, shirt collar, bow tie, cuffs, one pair of trousers, leather shoes. Head, hair and hands are the ones made by people.py, taken from git (commit BASE).
  python3 tools/cruise/gents.py [guest_1 guest_3 guest_5]      needs what crew.py needs, and git history
Same way of working as crew.py (its helpers are used): shapes are smooth unions measured off docs/refs/cruise/guests.jpg with the arms as drawn, painted by the front and back drawing,
which fades to plain cloth at the outline. The side of the head has a picture of its own, a blend of front and back, so no seam runs behind the ear."""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crew; from crew import sm, smax, smin, grid, normals, noise, edt, g1, cKDTree, BI, TW, TH, Q
crew.BASE = '2835852'; crew.SHEET = cv2.imread(crew.LIB + '/docs/refs/cruise/guests.jpg')[..., ::-1].astype(np.float32)
crew.PATCH = PATCH = dict(sideL=(772, 384, 184, 214), sideR=(962, 384, 184, 214), shoe=(772, 606, 150, 76), sole=(772, 690, 150, 14), white=(930, 606, 100, 76), dark=(1040, 606, 40, 40), skin=(1090, 606, 54, 54), cloth=(1040, 656, 40, 40), button=(1090, 670, 40, 40))
puv = crew.puv; row0 = 22 * Q
# pictures' own pixels: x beside the middle, row in the 768 px high view. inn / out: edges of the lapels from the button up (right side of the picture, left side)
# vee: opening, cut: half open front below the button (row, left, right), hem: jacket front / back, col: shirt collar front, side, back, jacket collar back top, bottom
# depth: (row, front, back) of the jacket in metres
G = {
 'guest_1': dict(h=1.76, c=(264, 265), top=(75, 782), sh=(74, 205), wr=(154, 378), hem=(390.5, 388), col=(130, 110, 97, 101, 117), crotch=.715, arm=.082,
   inn=([(1, 256), (10, 230), (22, 190), (27.5, 152), (29, 128)], [(-1, 256), (-10, 230), (-20, 190), (-25.5, 152), (-28, 128)]), out=([(3, 263), (20, 241), (36, 214), (48, 186), (54.5, 160), (54, 141), (49, 128)], [(-3, 263), (-20, 241), (-37, 214), (-47, 186), (-53, 160), (-52, 141), (-48, 128)]),
   cut=[(314, 0, 0), (326, -3, 2.5), (340, -7, 6.5), (370, -13, 14), (384, -20, 21), (391, -32, 34)], flaps=[((-85, 306), (-57, 305), 18), ((58, 309), (89, 309), 15)], buttons=[(1.5, 273, 4.2)], square=[(51, 192), (66, 179), (76, 191)], bow=(772, 0, 0),
   depth=[(128, .080, .085), (150, .112, .118), (200, .150, .138), (250, .168, .130), (300, .172, .126), (345, .162, .136), (392, .148, .143)], pz=(.140, .118)),
 'guest_3': dict(h=1.84, c=(1082, 1083), top=(45, 754), sh=(74, 192), wr=(151, 372), hem=(409, 405), col=(142, 121, 108, 114, 129), crotch=.735, arm=.076,
   inn=([(-22, 303), (-13, 280), (-6, 257), (0, 240), (8, 215), (20, 180), (26, 150), (28, 136)], [(-1, 243), (-9.5, 215), (-19.5, 180), (-24.5, 152), (-26, 136)]), out=([(-21, 306), (-6, 285), (22, 251), (47, 216), (59, 188), (65.5, 159), (52, 156), (43, 136)], [(-8, 264), (-27, 240), (-47, 205), (-61, 176), (-67.5, 163), (-55, 157), (-44, 136)]),
   cut=None, edge=-25.5, flaps=[((-77, 324), (-46, 323), 19), ((49, 325), (78, 325), 18)], buttons=[(-19, 311, 4.2), (24, 311, 4.2), (44, 262, 4.2)], square=[(49, 205), (66, 194), (70, 204)],
   depth=[(142, .078, .082), (165, .108, .112), (210, .138, .130), (260, .132, .112), (300, .122, .104), (350, .124, .122), (409, .128, .134)], pz=(.104, .108)),
 'guest_5': dict(h=1.80, c=(1901, 1902), top=(55, 762), sh=(72, 200), wr=(150, 376), hem=(403, 399), col=(145, 126, 111, 117, 131), crotch=.725, arm=.076,
   inn=([(1, 277), (10, 250), (23, 200), (27.5, 160), (29, 140)], [(-1, 277), (-10, 240), (-19.5, 195), (-25.5, 160), (-28, 140)]), out=([(4, 282), (22, 262), (40, 236), (52, 205), (55, 176), (51, 152), (45, 140)], [(-3, 281), (-27, 255), (-42, 225), (-48.5, 200), (-51, 162), (-49, 150), (-44, 140)]),
   cut=[(336, 0, 0), (346, -3, 3.5), (360, -6, 9), (380, -9.5, 14), (395, -16, 22), (403, -30, 34)], flaps=[((-75, 316), (-45, 315), 20), ((49, 314), (76, 315), 21)], buttons=[(3.5, 292, 3.6)], square=None,
   depth=[(142, .078, .082), (165, .108, .112), (210, .136, .130), (260, .130, .112), (300, .120, .104), (350, .122, .122), (403, .126, .134)], pz=(.102, .108)),
}
LOD = {'': (.0065, 3300, 1050), '_mid': (.009, 900, 330), '_far': (.014, 260, 110)}

class Gent(crew.Fig):
    def __init__(s, name):
        g = G[name]; p = s.p = {k: v for k, v in g.items()}; s.name = name; p['c'] = tuple(x * Q for x in g['c']); p['top'] = tuple(x * Q for x in g['top']); p['foot'] = 709 * Q; p['sh'] = tuple(x * Q for x in g['sh']); p['wr'] = tuple(x * Q for x in g['wr'])
        s.A, s.m, (s.x0, s.y0) = crew.crop(p, 0); s.B, s.mb, (s.bx0, s.by0) = crew.crop(p, 1); s.mp = mp = p['h'] / (p['foot'] - p['top'][0]); s.j, s.V, s.N, s.UV, s.F, s.W, s.J = crew.read(name)
        s.R_ = lambda r: p['h'] - (np.asarray(r, float) - row0) * mp                       # row of the view -> metres up
        s.row = lambda y: p['foot'] - np.asarray(y) / mp - s.y0; s.col = lambda x: np.asarray(x) / mp + p['c'][0] - s.x0
        s.sh = np.array([p['sh'][0] * mp, (p['foot'] - p['sh'][1]) * mp]); s.wr = np.array([p['wr'][0] * mp, (p['foot'] - p['wr'][1]) * mp]); s.Lw = np.linalg.norm(s.wr - s.sh); s.d = (s.wr - s.sh) / s.Lw; s.n = np.array([-s.d[1], s.d[0]]); s.L1 = np.linalg.norm(s.J[BI['Forearm.R']] - s.J[BI['UpperArm.R']])
        q = s.J[BI['Grip.R']][:2] - s.J[BI['UpperArm.R']][:2]; s.R = crew.rot2(s.d, q / np.linalg.norm(q)); s.sh3 = s.J[BI['UpperArm.R']]; s.T = s.Lw - .002
        def gauge(t, S, sd): return next((i * .5 * mp for i in range(1, 160) if not s.m[int(np.clip(s.row(s.sh[1] + s.d[1] * t + S * s.n[1] * i * .5 * mp), 0, 767)), int(np.clip(s.col(sd * (s.sh[0] + s.d[0] * t + S * s.n[0] * i * .5 * mp)), 0, 383))]), .2)
        s.ts = np.linspace(0, s.Lw, 30); go, gi = [np.mean([[gauge(t, S, sd) for t in s.ts] for sd in (1, -1)], 0) for S in (1, -1)]; gi = np.where(s.ts < .24, np.minimum(gi, go * 1.15), gi); k = s.ts < s.Lw - .03; go, gi = [np.interp(s.ts, s.ts[k], g1(x[k], 1.6, mode='nearest')) for x in (go, gi)]; s.go, s.gi = go - .013 * sm(.45, 1, s.ts / s.Lw), gi - .002 * sm(.6, 1, s.ts / s.Lw)
        xs = np.linspace(.118, s.sh[0] + .02, 14); top = [np.mean([np.flatnonzero(s.m[:, int(round(float(s.col(sd * x))))])[0] for sd in (1, -1)]) for x in xs]; yt = s.R_(top); c = np.polyfit(xs[:9], yt[:9], 1); s.xs = np.r_[.0, .07, xs]; s.yt = np.r_[np.polyval(c, .075) - .010, np.polyval(c, .07) - .004, yt]
        hb = s.R_(p['hem'][0]); s.yh = hb; ys = np.linspace(hb + .004, s.sh[1] - .27, 30); hw = np.array([np.subtract(*crew.span(s.m, s.row(y))[::-1]) / 2 * mp for y in ys]); hw = np.minimum(hw, np.polyval(np.polyfit(ys, hw, 4), ys) + .004); s.ys, s.hw = ys, g1(hw, 1.5, mode='nearest')
        s.ycr = p['crotch']; y0 = s.yt0 = (p['foot'] - 709) * mp; yl = np.linspace(y0, s.ycr - .03, 22); L = []
        for y in yl:
            e = []
            for sd in (1, -1): c_ = np.interp(y, [.08, .5, .92], [s.J[11][0], s.J[10][0], s.J[9][0]]); a, b = crew.span(s.m, s.row(y), s.col(sd * c_)); f = sorted([(a - 192) * mp * sd, (b - 192) * mp * sd]); e.append((max(f[0], .004), f[1]))
            L.append(np.mean(e, 0))
        L = np.array(L); ok = yl > y0 + .05; s.yl = yl; s.li, s.lo = (g1(np.polyval(np.polyfit(yl[ok], L[ok, i], 4), np.maximum(yl, y0 + .05)), 1.2, mode='nearest') for i in (0, 1)); r = [s.row(hb - .012 - .01 * i) for i in range(3)]; s.hip = min(np.mean([np.subtract(*crew.span(s.m, q)[::-1]) / 2 * mp for q in r]), s.hw[0] - .015)
        V = np.array(g['inn'][0] + g['inn'][1][::-1], float); V = np.r_[V, [(-30, 60), (30, 60)]] if V[0, 1] < 1 else np.r_[V[:len(g['inn'][0])], [(26, 90), (-26, 90)], V[len(g['inn'][0]):]]; s.vee = np.stack([V[:, 0] * mp, s.R_(V[:, 1])], 1)
        w, h = 640, 900; M = np.zeros((h, w), np.uint8); cv2.fillPoly(M, [np.round(np.stack([s.vee[:, 0] * 1000 + 320, (1.8 - s.vee[:, 1]) * 1000], 1)).astype(np.int32)], 1); s.vd = (edt(M) - edt(1 - M)) / 1000.
    def invee(s, x, y): i = np.clip(((1.8 - y) * 1000).astype(int), 0, 899); k = np.clip((x * 1000 + 320).astype(int), 0, 639); return s.vd[i, k]
    def hemy(s, z): a, b = s.R_(s.p['hem'][0]), s.R_(s.p['hem'][1]); return b + (a - b) * sm(-.1, .1, z)
    def trunk(s, x, y, z, vee=True):
        w = np.interp(y, s.ys, s.hw); d = np.array(s.p['depth']); yy = s.R_(d[:, 0]); zf, zb = np.interp(y, yy[::-1], d[::-1, 1]), np.interp(y, yy[::-1], d[::-1, 2]); D = np.where(z > 0, zf, zb); q = 2.35
        r = (np.abs(x / w) ** q + np.abs(z / D) ** q) ** (1 / q); f = (r - 1) * np.minimum(w, D) * .9; f = f + .0035 * np.exp(-(x / .012) ** 2) * (z < 0) * sm(s.sh[1] - .02, s.sh[1] - .14, y)      # centre back seam
        if vee: f = f + .011 * sm(0, .010, s.invee(x, y)) * (z > 0)
        if 'edge' in s.p: f = f - .0035 * sm(-.002, .003, x - s.p['edge'] * s.mp) * (z > 0) * sm(s.R_(300), s.R_(310), y)
        yt = np.interp(np.abs(x), s.xs, s.yt) - 3.0 * np.maximum(np.abs(z + .006) - .030, 0) ** 2 / .1; return smax(f, (y - yt) * .93, .024)
    def arm(s, x, y, z):
        x = np.abs(x); t = (x - s.sh[0]) * s.d[0] + (y - s.sh[1]) * s.d[1]; u = (x - s.sh[0]) * s.n[0] + (y - s.sh[1]) * s.n[1]; tc = np.clip(t, 0, s.Lw); go, gi = np.interp(tc, s.ts, s.go), np.interp(tc, s.ts, s.gi); c, r = (go - gi) / 2, (go + gi) / 2; rz = np.clip(r * 1.04, .038, s.p['arm']); a = np.arctan2(z, u - c)
        fold = .0026 * np.sin(t * 88 + 1.6 * np.cos(a - .6)) * np.exp(-((t - s.L1) / .085) ** 2) + .0016 * np.sin(t * 60 + 2 * a) * sm(.05, .12, t) * sm(s.T - .02, s.T - .08, t)
        f = (np.sqrt(((u - c) / r) ** 2 + ((z - s.armz(t)) / rz) ** 2) - 1) * np.minimum(r, rz) - fold; cap = np.sqrt(np.maximum(f + r, 0) ** 2 + np.minimum(t, 0) ** 2) - r; return np.where(t < 0, cap, np.maximum(f, t - s.T)), t
    def pants(s, X):
        x, y, z = np.moveaxis(X, -1, 0); x = np.abs(x); zf, zb = s.p['pz']; yh = s.yh; w = s.hip; D = np.where(z > 0, np.interp(y, [s.ycr - .02, yh], [zf - .008, zf]), np.interp(y, [s.ycr - .02, s.ycr + .05], [zb - .016, zb])); q = 2.3
        hip = ((np.abs(x / w) ** q + np.abs(z / D) ** q) ** (1 / q) - 1) * np.minimum(w, D) * .9; hip = np.maximum(smax(hip, s.ycr - y, .02), y - yh - .26)
        li, lo = np.interp(y, s.yl, s.li), np.interp(y, s.yl, s.lo); lo = np.minimum(lo, s.hip - .003); c, r = (li + lo) / 2, (lo - li) / 2; y0 = s.yt0; lf = np.interp(y, [y0, y0 + .10, .50, s.ycr], [.106, .088, .092, zf - .012]); lb = np.interp(y, [y0, y0 + .10, .34, .50, s.ycr], [.086, .084, .088, .086, zb - .018]); D = np.where(z > 0, lf, lb); q = 2.1
        a = np.arctan2(z, x - c); crease = .0045 * np.exp(-((np.abs(a) - np.pi / 2) / .15) ** 2) * sm(s.ycr + .06, s.ycr - .06, y); brk = .0035 * np.sin((y - y0) * 75 + 1.2 * np.cos(a)) * sm(y0 + .13, y0 + .03, y)
        leg = ((np.abs((x - c) / r) ** q + np.abs(z / D) ** q) ** (1 / q) - 1) * np.minimum(r, D) * .92 - crease - brk; return smin(hip, np.maximum(np.maximum(leg, y0 + .004 * np.sign(z) * np.minimum(np.abs(z) / .08, 1) - y), y - s.yh - .06), .008)
    def cutd(s, x, y):
        c = s.p['cut']
        if c is None: return np.full(np.shape(x), -1.)
        c = np.array(c, float); yy = s.R_(c[:, 0])[::-1]; l, r = (np.interp(y, yy, c[::-1, i] * s.mp, right=-.02 * (1 if i == 2 else -1)) for i in (1, 2)); return np.minimum(x - l, r - x) * .8
    def jacket(s, X):
        x, y, z = np.moveaxis(X, -1, 0); a, t = s.arm(x, y, z); b = np.maximum(s.trunk(x, y, z), s.hemy(z) - y); f = smin(a, b, .022); return f if s.p['cut'] is None else np.maximum(f, np.where(z > 0, np.minimum(s.cutd(x, y), s.pants(X) + .010), -1))

def ray(f, o, d, far=.3):
    o = np.asarray(o, float); r = np.linspace(far, -.02, 420); f_ = f(o[:, None] + r[None, :, None] * np.asarray(d, float)[..., None, :]) < 0; i = np.argmax(f_, 1); q = o + r[i][:, None] * d; q[~f_.any(1), 2 if abs(d[0][2]) > .5 else 1] = np.nan; return q
def fill(P):
    k = np.isfinite(P[:, 2]); P = P.copy(); P[:, 2] = np.interp(np.arange(len(P)), np.flatnonzero(k), P[k, 2]); return P
def resample(P, n): P = np.asarray(P, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return np.stack([np.interp(np.linspace(0, l[-1], n), l, P[:, i]) for i in range(P.shape[1])], 1)
def orient(V, F, d): fl = normals(V, F)[1]; return F if (fl * (d(V[F].mean(1)) if callable(d) else np.asarray(d, float))).sum() > 0 else F[:, ::-1]

def headmap(s, V, UV, W):
    """straight lines from metres to the head close-up in the old picture"""
    px, py = UV[:, 0] * TW, UV[:, 1] * TH; k = (px > 768) & (W[:, 2] > .6); c = k & (np.abs(V[:, 0]) < .06); return np.polyfit(V[c, 0], px[c], 1), np.polyfit(V[k, 1], py[k], 1)
def head_side(s):
    """what the side pictures cover: z from, y from, pixels per metre"""
    k = s.W[:, 2] > .6; V = s.V[k]; z0, z1, y1 = V[:, 2].min() - .004, V[:, 2].max() + .004, V[:, 1].max() + .004; return z0, y1, min(180 / (z1 - z0), 210 / (y1 - s.chin + .03))

def build(s, suf):
    cell, nJ, nP = LOD[suf]; p, J, mp, near, far = s.p, s.J, s.mp, suf == '', suf == '_far'; parts = []; c5 = p['col']; Y = s.R_
    # ---- kept: head and hands
    _, V, N, UV, F, W, _ = crew.read(s.name + suf); V, N = s.up(V, N, W); hand = W[:, [BI[a + '.' + b] for a in ('Forearm', 'Grip', 'UpperArm') for b in 'LR']].sum(1); legs = W[:, 3:6].sum(1) + W[:, 9:12].sum(1); t = (np.abs(V[:, 0]) - s.sh[0]) * s.d[0] + (V[:, 1] - s.sh[1]) * s.d[1]
    isarm = (hand > .9) & (legs < .05); keep = (isarm & (t > s.T - (.03 if near else .05))) | ((W[:, 2] > .02) & (hand < .3) & (np.abs(V[:, 0]) < .125) & (V[:, 1] > Y(c5[2]) - .06)); k = keep[F].all(1) if near else keep[F].sum(1) >= 2; F = F[k & (legs[F].max(1) < .05)]
    u = (np.abs(V[:, 0]) - s.sh[0]) * s.n[0] + (V[:, 1] - s.sh[1]) * s.n[1]; za = s.armz(t); c = (np.interp(t, s.ts, s.go) - np.interp(t, s.ts, s.gi)) / 2; q = np.where(isarm, 1 - .14 * sm(s.T + .022, s.T + .002, t), 1); du = (u - c) * (q - 1) * isarm; V[:, 0] += np.sign(V[:, 0]) * s.n[0] * du; V[:, 1] += s.n[1] * du; V[:, 2] = np.where(isarm, za + (V[:, 2] - za) * q, V[:, 2])
    if not near: e = np.where(isarm, np.maximum(s.T - .012 - t, 0), 0); V[:, 0] += np.sign(V[:, 0]) * s.d[0] * e; V[:, 1] += s.d[1] * e
    e = np.where(isarm, np.maximum(s.T + .016 - t, 0), 0) / mp; bk = UV[:, 0] * TW > 384; UV = UV.copy(); UV[:, 0] += e * s.d[0] * np.sign(V[:, 0]) * np.where(bk, -1, 1) / TW; UV[:, 1] -= e * s.d[1] / TH      # no painted cuff on the hand
    hv = V[~isarm]; nk = hv[(np.abs(hv[:, 1] - Y(c5[1])) < (.03 if near else .06)) & (hv[:, 2] < .085)]; lo, hi = np.percentile(nk[:, 2], [4, 96]); zc, zr, xr = (lo + hi) / 2, (hi - lo) / 2, np.percentile(np.abs(nk[:, 0]), 96)
    if near: s.neck = (zc, zr, xr)
    zc, zr, xr = s.neck; nk = ~isarm & (V[:, 1] < s.chin - .004); r = np.hypot(V[:, 0] / xr, (V[:, 2] - zc) / zr); f = np.where(nk, np.minimum(1, (.90 if near else .82) / np.maximum(r, 1e-6)), 1); f = 1 + (f - 1) * sm(s.chin + .000, s.chin - .02, V[:, 1]); V[:, 0] *= f; V[:, 2] = zc + (V[:, 2] - zc) * f
    fx, fy = s.fx, s.fy; hF = F[~isarm[F].any(1)]; aF = F[isarm[F].any(1)]; un, ix = np.unique(aF, return_inverse=True); parts.append((V[un], ix.reshape(-1, 3), N[un], UV[un], W[un]))
    Nh, nf = normals(V, hF); c = V[hF].mean(1); z0, y1, k = s.side; cls = np.where((np.abs(nf[:, 0]) > .60) & (np.abs(nf[:, 2]) < .62) & (c[:, 2] < s.V[s.W[:, 2] > .6][:, 2].max() - .062), np.where(c[:, 0] > 0, 2, 3), np.where(nf[:, 2] > -.02, 0, 1)); cls = np.where((cls == 1) & (np.abs(c[:, 0]) > s.half(c[:, 1]) - .012), np.where(c[:, 0] > 0, 2, 3), cls); cls = np.where((c[:, 1] < Y(c5[2]) - .003) & (cls == 1), 4, cls)
    cls = np.where((c[:, 2] > s.V[s.W[:, 2] > .6][:, 2].max() - .085) & (np.abs(c[:, 0]) < .05), 0, cls)
    cls = np.where((V[hF][:, :, 1].max(1) < s.chin - .003) & (c[:, 2] > zc), 9, cls)          # the throat below is new
    for g in range(5):
        fc = hF[cls == g]
        if not len(fc): continue
        un, ix = np.unique(fc, return_inverse=True); q = V[un]
        if g == 0: lim = .030 + .06 * sm(s.chin - .004, s.chin + .045, q[:, 1]); uv = np.stack([np.polyval(fx, np.clip(q[:, 0], -lim, lim)) / TW, np.polyval(fy, np.maximum(q[:, 1], s.chin + .004)) / TH], 1)
        elif g == 1: uv = np.stack([(384 + p['c'][1] - s.bx0 - np.clip(q[:, 0], -s.half(q[:, 1]) + .008, s.half(q[:, 1]) - .008) / mp) / TW, np.maximum(row0 + (p['h'] - q[:, 1]) / mp, 27) / TH], 1)
        elif g < 4: x, y, w, h = PATCH['sideR' if g == 2 else 'sideL']; uv = np.stack([(x + 1 + (q[:, 2] - z0) * k) / TW, (y + 1 + (y1 - q[:, 1]) * k) / TH], 1)
        else: uv = puv('skin', .5 + q[:, 0] * 4, np.clip((s.chin - q[:, 1]) / .1, 0, 1))
        parts.append((q, ix.reshape(-1, 3), Nh[un], uv, W[un]))
    # ---- jacket
    lo, hi = np.array([-s.wr[0] - .08, min(s.yh, s.wr[1]) - .04, -.19]), np.array([s.wr[0] + .08, s.sh[1] + .16, .22]); V, F = crew.carve(s.jacket, lo, hi, cell, nJ); x, y, z = V.T; a, t = s.arm(x, y, z); b = s.trunk(x, y, z)
    e = np.where((t > s.T - cell * 1.1) & (a > -.02) & (b > .01), s.T - t, 0); V = V + np.stack([np.sign(x) * s.d[0] * e, s.d[1] * e, 0 * e], 1); q = (y < s.hemy(z) + cell * .9) & (a > .004) & (s.cutd(x, y) < -.004); V[q, 1] = s.hemy(z)[q]
    x, y, z = V.T; a, t = s.arm(x, y, z); b = s.trunk(x, y, z); am = sm(-.016, .020, b - a) * sm(-.055, .045, t); fa = sm(s.L1 - .05, s.L1 + .05, t) * am; ch = sm(J[1][1] - .12, J[1][1] + .10, y); W = np.zeros((len(V), 15)); gr = sm(s.Lw - .03, s.Lw + .02, t) * fa * .4; f = sm(J[9][1] + .07, J[9][1] - .10, y); lr = sm(-.05, .05, x); ch = np.maximum(ch - f, 0)
    W[:, 1] = (1 - am) * ch; W[:, 0] = (1 - am) * (1 - ch) * (1 - f); W[:, BI['Thigh.R']] = (1 - am) * (1 - ch) * f * lr; W[:, BI['Thigh.L']] = (1 - am) * (1 - ch) * f * (1 - lr)
    for S, n in ((1, 'R'), (-1, 'L')): q = x * S > 0; W[q, BI['UpperArm.' + n]] = (am - fa)[q]; W[q, BI['Forearm.' + n]] = (fa - gr)[q]; W[q, BI['Grip.' + n]] = gr[q]
    from scipy.sparse import coo_matrix; e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; e = np.r_[e, e[:, ::-1]]; A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(V),) * 2).tocsr(); A.data[:] = 1; dg = np.maximum(np.asarray(A.sum(1)), 1)
    for _ in range(4 if near else 1): W = .5 * W + .5 * (A @ W) / dg
    coat = (V, W); ax = lambda nf: np.abs(nf[:, 0]) * s.d[0] + nf[:, 1] * s.d[1]
    parts += hemrows(s, crew.project(s, V, F, W, 'cloth', lambda c, nf: ((s.arm(*c.T)[1] > s.T - .005) & (s.arm(*c.T)[0] < s.trunk(*c.T)) & (ax(nf) > .8)) | ((c[:, 2] > 0) & (s.cutd(c[:, 0], c[:, 1]) > -.004) & (s.trunk(*c.T) < -.007)) | ((nf[:, 1] < -.75) & (c[:, 1] < s.hemy(c[:, 2]) + .004) & (s.arm(*c.T)[0] > .004))), True)
    tree = {}
    def follow(V, which): k = tree.setdefault(id(which), cKDTree(which[0])); d, i = k.query(V, 3); w = 1 / np.maximum(d, 1e-4); w /= w.sum(1, keepdims=True); return (which[1][i] * w[..., None]).sum(1)
    def add(V, F, UV, W, flat=False):
        if flat: V, UV, W, F = V[F].reshape(-1, 3), UV[F].reshape(-1, 2), W[F].reshape(-1, 15), np.arange(F.size).reshape(-1, 3)
        parts.append((V, F, normals(V, F, not flat)[0], UV, W))
    front = lambda P: ray(lambda X: s.trunk(*np.moveaxis(X, -1, 0), vee=False), np.c_[P, 0 * P[:, 0]], np.tile([0, 0, 1.], (len(P), 1)))
    pic = lambda V: np.stack([(p['c'][0] - s.x0 + V[:, 0] / mp) / TW, (row0 + (p['h'] - V[:, 1]) / mp) / TH], 1); never = lambda c, nf: np.zeros(len(c), bool); chest = np.eye(15)[1]
    # ---- trousers
    lo, hi = np.array([-.28, s.yt0 - .02, -.18]), np.array([.28, s.yh + .28, .20]); V, F = crew.carve(s.pants, lo, hi, cell, int(nP * 1.3)); c = V[F].mean(1); top = s.yh + (.10 if near else .05); F = F[(c[:, 1] < top) | ((s.cutd(c[:, 0], c[:, 1] - .02) > -.03) & (c[:, 2] > 0) & (c[:, 1] < s.yh + .24))]; x, y, z = V.T; W = np.zeros((len(V), 15)); th = sm(J[9][1] + .07, J[9][1] - .10, y); shn = sm(J[10][1] + .07, J[10][1] - .07, y); wd = .022 + .028 * sm(s.ycr - .02, s.ycr + .04, y); sd = sm(-wd, wd, x)
    for q, n in ((sd, 'R'), (1 - sd, 'L')): W[:, BI['Thigh.' + n]] = th * (1 - shn) * q; W[:, BI['Shin.' + n]] = th * shn * q
    W[:, 0] = 1 - th; q = np.where((s.cutd(x, y) < -.025) | (z < 0), sm(s.yh, s.yh + .03, y), 0); V = V * np.stack([1 - .07 * q, 1 + 0 * q, 1 - .12 * q], 1); un, ix = np.unique(F, return_inverse=True); parts += hemrows(s, crew.project(s, V[un], ix.reshape(-1, 3), W[un], 'cloth', lambda c, nf: (nf[:, 1] < -.7) & (c[:, 1] < s.yt0 + .015)), False)
    # ---- lapels and the collar round the neck, one strip a side
    m = {'': 13, '_mid': 6, '_far': 4}[suf]; mb = {'': 7, '_mid': 3, '_far': 2}[suf]; an = np.linspace(np.radians(78), np.pi, mb + 1)[1:]; ring = lambda a, dx, dz, y: np.stack([np.sin(a) * (xr + dx), y, zc + np.cos(a) * (zr + dz)], 1)
    ease = lambda a, y0, y1: y0 + (y1 - y0) * (1 - np.cos((a - np.radians(78)) / np.radians(102) * np.pi)) / 2
    for sd, (I, O) in enumerate(zip(p['inn'], p['out'])):
        S = 1 if sd == 0 else -1; I, O = resample(I, m), resample(O, m); wd = lambda P: np.stack([P[:, 0] * mp, Y(P[:, 1])], 1); I3, O3 = front(wd(I)), front(wd(O)); k = np.linspace(0, 1, m); open_ = sm(0, .15, k)
        bi = ring(an, .016, .014, ease(an, Y(c5[1] + 3), Y(c5[3]))); bo = ring(an, .046, .034, ease(an, Y(c5[1] + 9), Y(c5[4]))); bi[:, 0] *= S; bo[:, 0] *= S; on = ray(lambda X: s.trunk(*np.moveaxis(X, -1, 0), vee=False), bo * [1, 0, 1] + [0, s.sh[1], 0], np.tile([0, 1., 0], (len(bo), 1)), .2)[:, 1] + .004; bo[:, 1] = np.where(np.isfinite(on), np.clip(on, bo[:, 1] - .012, bo[:, 1] + .004), bo[:, 1])
        I3, O3 = fill(np.r_[I3, bi]), fill(np.r_[O3, bo]); nb = len(an); op = np.r_[open_, np.ones(nb)]; isb = np.r_[np.zeros(m), np.ones(nb)][:, None]; zz = np.array([0, 0, 1.]); away = np.c_[O3[:, 0] * 0, 0 * op, np.where(isb[:, 0] > 0, 0, 1)]; rad = isb * np.stack([np.sin(np.r_[np.zeros(m), an]) * S, 0 * op, np.cos(np.r_[np.zeros(m), an])], 1); d = away + rad
        inner = I3 + d * (.0055 * op + .003)[:, None] * (1 - isb); outer = O3 + d * (.0070 * np.maximum(op, .6))[:, None]; mid = (I3 + O3) / 2; hump = (front(mid[:m, :2])[:, 2]); hump = np.where(np.isfinite(hump), hump, mid[:m, 2]); mid[:m, 2] = np.maximum(mid[:m, 2], hump); mid = mid + d * .0085 + isb * [0, .006, 0]; under = O3 + (I3 - O3) * .06 - d * .006 - isb * [0, .004, 0]; back_ = I3 - d * (.012 * op)[:, None] - isb * [0, .035, 0] + (I3 - O3) * [.0, 0, 0]
        E = [back_, inner, mid, outer, under] if near else [back_, inner, outer]; V, F = grid(E); n_ = m + nb - 1; top_ = F[2 * n_:4 * n_] if near else F[2 * n_:]; fl = normals(V, top_)[1]; F = F if (fl * np.where(V[top_].mean(1)[:, 2:] > zc + .02, zz, V[top_].mean(1) - [0, Y(c5[4]) - .1, zc])).sum() > 0 else F[:, ::-1]
        parts += crew.project(s, V, F, follow(V, coat) * .3 + chest * .7 * 1. if near else follow(V, coat), 'cloth', never, e=1.)
    # ---- neck and shirt collar
    n = {'': 24, '_mid': 12, '_far': 7}[suf]; a = np.arange(n + 1) / n * 2 * np.pi; V, F = grid([np.stack([np.sin(a) * xr * k_, s.chin + dy - (1 - np.cos(a)) * .006, zc + np.cos(a) * zr * k_ + dz * np.maximum(np.cos(a), 0)], 1) for dy, k_, dz in (((.034, .84, .012), (.004, .92, .034), (-.008, .97, .024), (-.022, .97, .006), (-.075, .97, 0)) if near else ((.022, .84, .02), (-.004, .95, .02), (-.06, .95, 0)))]); F = orient(V, F, lambda c: (c - [0, 0, zc]) * [1, 0, 1]); add(V, F, puv('skin', np.tile(np.linspace(0, 1, n + 1), len(V) // (n + 1)), np.repeat([.9, .8, .5, .2, 1] if near else [.8, .5, 1], n + 1)), np.tile(chest * .5 + np.eye(15)[2] * .5, (len(V), 1)))
    a = np.arange(n + 1) / n * 2 * np.pi; ca = (1 - np.cos(a)) / 2; yt = np.interp(ca, [0, .5, 1], [Y(c5[0]), Y(c5[1]), Y(c5[2])]); rg = lambda dx, y: np.stack([np.sin(a) * (xr + dx), y, zc + np.cos(a) * (zr + dx)], 1); rows = [rg(-.006, yt - .010), rg(.0015, yt), rg(.0055, yt - .002), rg(.010, yt - .024), rg(.001, yt - .034)] if near else [rg(.002, yt), rg(.007, yt - .032)]
    V, F = grid(rows); F = orient(V, F[-2 * n * (2 if near else 1):], lambda c: (c - [0, 0, zc]) * [1, 0, 1]) if not near else (F if (normals(V, F)[1][4 * n:6 * n] * ((V[F].mean(1) - [0, 0, zc]) * [1, 0, 1])[4 * n:6 * n]).sum() > 0 else F[:, ::-1]); add(V, F, puv('white', np.tile(np.linspace(0, 1, n + 1), len(rows)), np.repeat([.02, .10, .16, .80, .98] if near else [.1, .8], n + 1)), np.tile(chest * .85 + np.eye(15)[2] * .15, (len(V), 1)))
    # ---- bow tie, painted by the head close-up
    bx, by, bw, bh = s.bow; w2, h2 = bw / 2 / abs(fx[0]), bh / 2 / abs(fy[0]); x0, y0 = (bx - np.polyval(fx, 0)) / fx[0], (by - fy[1]) / fy[0]; zb = max(zc + zr + .010, np.nanmax(front(np.array([[0, y0 - .02]]))[:, 2]) - .006) + .004
    if not far:
        kx = np.array([.10, .32, .62, .88, 1.]) if near else np.array([.1, .6, 1.]); hh = np.interp(kx, [.1, .32, .62, .88, 1.], [.42, .66, .90, 1., .93]) * h2; th = np.interp(kx, [.1, .32, .62, .88, 1.], [.007, .011, .012, .008, .003]); a = np.arange(8 if near else 5) / (8 if near else 5) * 2 * np.pi
        for S in (1, -1):
            V, F = grid([np.stack([x0 + S * np.full(len(a), k * w2), y0 + np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .6 * h_, zb + np.cos(a) * t_ - .010 * k ** 2], 1) for k, h_, t_ in zip(kx, hh, th)], True); F = orient(V, F, lambda c: (c - [0, y0, zb - .005]) * [0, 1, 1]); add(V, F, np.stack([np.polyval(fx, x0 + (V[:, 0] - x0) * .94) / TW, np.polyval(fy, y0 + (V[:, 1] - y0) * .90) / TH], 1), np.tile(chest, (len(V), 1)))
        V, F = grid([np.stack([x0 + np.sin(a_) * w2 * .17 * np.ones(3), y0 + np.array([-1, 0, 1]) * h2 * .50, np.full(3, zb + .004 + np.cos(a_) * .012) + [-.003, 0, -.003]], 1) for a_ in np.linspace(-1.9, 1.9, 5 if near else 3)]); F = orient(V, F, [0, 0, 1]); add(V, F, np.stack([np.polyval(fx, V[:, 0]) / TW, np.polyval(fy, V[:, 1]) / TH], 1), np.tile(chest, (len(V), 1)))
    else:
        V = np.array([(x0 + S * w2, y0 + q * h2, zb + .002) for S in (-1, 1) for q in (-1, 1)] + [(x0, y0, zb + .014)]); F = np.array([(0, 4, 1), (2, 3, 4), (1, 4, 3), (0, 2, 4)]); F = np.array([f if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[2] > 0 else f[::-1] for f in F]); add(V, F, np.stack([np.polyval(fx, V[:, 0] * .94) / TW, np.polyval(fy, y0 + (V[:, 1] - y0) * .9) / TH], 1), np.tile(chest, (len(V), 1)))
    # ---- flaps, breast handkerchief, buttons
    if not far:
        for (x1, r1), (x2, r2), h_ in p['flaps']:
            n = 5 if near else 2; X_ = np.linspace(x1, x2, n); T_ = np.linspace(r1, r2, n); lim = s.hw[np.argmin(np.abs(s.ys - Y(r1 + 8)))] * .945; rows = []
            for f_, o in ((0, .0005), (.12, .0055), (.93, .0065), (1, .005), (1, -.002)) if near else ((0, .001), (1, .007), (1, -.002)):
                q = np.stack([np.clip(X_ * mp, -lim, lim), Y(T_ + h_ * f_)], 1); d = front(q); d = fill(d) if np.isfinite(d).any() else np.c_[q, 0 * q[:, 0]]; nx = d[:, 0] / lim; rows.append(d + np.stack([nx ** 3 * o, 0 * nx, np.full(n, o)], 1))
            V, F = grid(rows); F = orient(V, F, [0, 0, 1]); add(V, F, pic(V), follow(V, coat))
    if near:
        if p['square']: q = np.array(p['square'], float); P_ = np.stack([q[:, 0] * mp, Y(q[:, 1])], 1); b_ = front(P_)[:, 2]; V = np.r_[np.c_[P_, b_ + [.002, .004, .002]], [np.r_[P_.mean(0), b_.mean() + .008]]]; F = np.array([(0, 1, 3), (1, 2, 3), (2, 0, 3)]); F = orient(V, F, [0, 0, 1]); add(V, F, pic(np.r_[V[:3] * .8 + V[3:] * .2, V[3:]]), follow(V, coat), True)
        for bx_, br, r_ in p['buttons']: a = np.arange(8) / 8 * 2 * np.pi; o = front(np.array([[bx_ * mp, Y(br)]]))[0] + [0, 0, .0035 if 'edge' in p else 0]; r_ = r_ * mp; mk = lambda k, z: o + np.stack([np.cos(a) * r_ * k, np.sin(a) * r_ * k, 0 * a + z], 1); V, F = grid([mk(1, -.002), mk(1, .003), mk(.8, .0045), mk(.05, .0035)], True); F = orient(V, F, lambda c: c - o + [0, 0, .003]); add(V, F, puv('button', .5 + (V[:, 0] - o[0]) / r_ * .48, .5 - (V[:, 1] - o[1]) / r_ * .48), follow(V, coat))
        # three little buttons on each sleeve, outside back
        for S, n_ in ((1, 'R'), (-1, 'L')):
            for i in range(3):
                t_ = s.T - .022 - .017 * i; go, gi = np.interp(t_, s.ts, s.go), np.interp(t_, s.ts, s.gi); r = (go + gi) / 2; b_ = np.radians(-52); u_ = (go - gi) / 2 + np.cos(b_) * r; o = np.r_[(s.sh + s.d * t_ + s.n * u_) * [S, 1], s.armz(t_) + np.sin(b_) * np.clip(r * 1.04, .038, p['arm'])]; ou = np.r_[s.n * np.cos(b_) * [S, 1], np.sin(b_)]; al = np.r_[s.d * [S, 1], 0]; cr = np.cross(al, ou); a = np.arange(5) / 5 * 2 * np.pi; V = np.r_[o + .0052 * (np.cos(a)[:, None] * al + np.sin(a)[:, None] * cr), [o + ou * .005]]; F = orient(V, np.array([(k, (k + 1) % 5, 5) for k in range(5)]), ou); add(V, F, puv('button', np.r_[.5 + .45 * np.cos(a), .5], np.r_[.5 + .45 * np.sin(a), .5]), np.tile(np.eye(15)[BI['Forearm.' + n_]], (6, 1)))
    # ---- shirt cuffs
    n = {'': 14, '_mid': 8, '_far': 5}[suf]; a = np.arange(n + 1) / n * 2 * np.pi; go, gi = np.interp(s.T, s.ts, s.go), np.interp(s.T, s.ts, s.gi); r = (go + gi) / 2; rz = np.clip(r * 1.04, .038, p['arm'])
    for S, n_ in ((1, 'R'), (-1, 'L')):
        mk = lambda t_, k: np.c_[(s.sh + s.d * t_)[None] * [S, 1] + s.n * [S, 1] * ((go - gi) / 2 + np.cos(a) * r * k)[:, None], s.armz(t_) + np.sin(a) * rz * k]; V, F = grid([mk(s.T - .012, .90), mk(s.T + .0105, .89), mk(s.T + .011, .84), mk(s.T - .002, .50)] if near else [mk(s.T - .012, .92), mk(s.T + .011, .90)]); o = np.r_[(s.sh + s.d * s.T + s.n * (go - gi) / 2) * [S, 1], s.armz(s.T)]; q = 2 * n; F = F if (normals(V, F)[1][:q] * (V[F[:q]].mean(1) - o)).sum() > 0 else F[:, ::-1]
        add(V, F, puv('white', np.tile(np.linspace(0, 1, n + 1), len(V) // (n + 1)), np.repeat([.3, .66, .72, .98] if near else [.3, .7], n + 1)), np.tile(np.eye(15)[BI['Forearm.' + n_]] * .55 + np.eye(15)[BI['Grip.' + n_]] * .45, (len(V), 1)))
    # ---- shoes (the shape of crew.py's)
    n = {'': 14, '_mid': 8, '_far': 5}[suf]; a = np.linspace(0, np.pi, n // 2 + 1) if not far else np.linspace(0, np.pi, 4); Lz = [(-.080, .020, .020, .062), (-.074, .029, .030, .082), (-.045, .034, .036, .094), (-.005, .034, .037, .094), (.035, .036, .040, .080), (.075, .041, .046, .062), (.110, .042, .046, .053), (.140, .037, .039, .047), (.158, .029, .029, .041), (.169, .019, .019, .036), (.1735, .008, .008, .030)]; Lz = Lz if near else Lz[::3] + [Lz[-1]] if suf == '_mid' else [Lz[0], Lz[4], Lz[-1]]
    for S, nm in ((1, 'R'), (-1, 'L')):
        f = J[BI['Foot.' + nm]]; cx = lambda z: abs(f[0]) + .10 * max(z, 0) + .004; rows, U = [], []; bone = np.eye(15)[BI['Foot.' + nm]]
        for z, wi, wo, h in Lz: ca, sa = np.cos(a), np.sin(a); hw = np.where(ca > 0, wo, wi) * 1.06; rows.append(np.stack([S * (cx(z) + np.sign(ca) * np.abs(ca) ** .8 * hw), .018 + (h - .018) * np.abs(sa) ** .62, np.full(len(a), z * 1.05)], 1)); U.append(np.stack([np.full(len(a), (z + .08) / .252), a / np.pi], 1))
        V, F = grid(rows); U = np.concatenate(U); F = orient(V, F, [0, 1, 0]); add(V, F, puv('shoe', U[:, 0], U[:, 1]), np.tile(bone, (len(V), 1)))
        for r_ in (rows[0], rows[-1]): V = np.r_[r_, [r_.mean(0)]]; k = len(r_); F = orient(V, np.array([(i, (i + 1) % k, k) for i in range(k)]), [0, 0, np.sign(r_[0, 2])]); add(V, F, puv('shoe', np.full(k + 1, .02 if r_ is rows[0] else .97), np.linspace(0, 1, k + 1)), np.tile(bone, (k + 1, 1)))
        ed = np.array([(S * (cx(z) + wo * 1.06 + .004), z) for z, wi, wo, h in Lz] + [(S * (cx(z) - wi * 1.06 - .004), z) for z, wi, wo, h in Lz[::-1]]); ed[:, 1] *= 1.07; top = np.c_[ed[:, 0], np.full(len(ed), .021), ed[:, 1]]; bot = np.c_[ed[:, 0], np.where((ed[:, 1] > -.030) & (ed[:, 1] < .040), .009 if near else .0002, .0002), ed[:, 1]]; V, F = grid([top, bot], True); cen = V.mean(0); F = orient(V, F, lambda c: c - cen); add(V, F, puv('sole', np.tile(np.linspace(0, 1, len(ed)), 2), np.repeat([0, 1.], len(ed))), np.tile(bone, (len(V), 1)))
        k = len(Lz); _, F = grid([top[:k], top[k:][::-1]]); add(top, orient(top, F, [0, 1, 0]), puv('sole', np.linspace(0, 1, 2 * k), np.zeros(2 * k)), np.tile(bone, (2 * k, 1)))
    off, out = 0, [[], [], [], [], []]
    for V, F, N, UV, W in parts:
        for l, x in zip(out, (V, F + off, N, UV, W)): l.append(x)
        off += len(V)
    V, F, N, UV, W = map(np.concatenate, out); V, N = s.down(V, N, W); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; return V, F, N, UV, W
def hemrows(s, parts, top):
    """keep the picture rows of jacket (top) and trousers apart at the hem"""
    for V, F, N, UV, W in parts:
        for k in (0, 1):
            q = (UV[:, 0] > k / 3) & (UV[:, 0] < (k + 1) / 3); h = s.p['hem'][k]; w_ = s.cutd(V[:, 0], V[:, 1]); UV[:, 0] += (np.sign(V[:, 0] - .002) * .007 * sm(-.014, -.003, w_) / s.mp / TW) * q if top and k == 0 else 0; UV[q, 1] = np.minimum(UV[q, 1], (h - 2) / TH) if top else np.where((k == 1) | (s.cutd(V[q, 0], V[q, 1]) < -.004), np.maximum(UV[q, 1], (h + 6) / TH), UV[q, 1])
    return parts

# ---------- the picture
def measure(s, old):
    """where things are in the old head close-up"""
    V, N = s.up(s.V, s.N, s.W); s.fx, s.fy = headmap(s, V, s.UV, s.W); k = (s.W[:, 2] > .6); h = V[k]; mid = np.abs(h[:, 0]) < .012; q = h[mid & (h[:, 2] > .08)]
    s.chin = CHIN[s.name](s); s.side = head_side(s); ys = np.linspace(s.chin - .03, h[:, 1].max(), 40); hw = []
    for y in ys: r = int(np.clip(row0 + (s.p['h'] - y) / s.mp, 0, 767)); a, b = crew.span(s.mb, r); hw.append((b - a) / 2 * s.mp)
    hw = np.array(hw); s.half = lambda y: np.interp(y, ys, hw)
    s.bow = BOW[s.name]
CHIN = {n: (lambda ch: lambda s: s.p['h'] - (ch) * 1.)(0) for n in G}
HEADCH = {'guest_1': 282, 'guest_3': 288, 'guest_5': 285}
for n_ in G: CHIN[n_] = (lambda r: lambda s: (r - s.fy[1]) / s.fy[0])(HEADCH[n_])
BOWR = {'guest_1': 153, 'guest_3': 160, 'guest_5': 166}
BOW = {'guest_1': (958, 332, 112, 56), 'guest_3': (960, 335, 104, 52), 'guest_5': (960, 337, 106, 54)}

def raster(P2, F, val, w, h, depth):
    """nearest surface: values (n x k) interpolated over triangles P2 (px), biggest depth wins"""
    Z = np.full((h, w), -9.); O = np.zeros((h, w, val.shape[1])); A = P2[F]
    for f, a in zip(F, A):
        x0, y0 = np.floor(a.min(0)).astype(int); x1, y1 = np.ceil(a.max(0)).astype(int); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w - 1), min(y1, h - 1); d = (a[1, 0] - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (a[1, 1] - a[0, 1])
        if x1 < x0 or y1 < y0 or abs(d) < 1e-9: continue
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]; b1 = ((xx - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (yy - a[0, 1])) / d; b2 = ((a[1, 0] - a[0, 0]) * (yy - a[0, 1]) - (xx - a[0, 0]) * (a[1, 1] - a[0, 1])) / d; b0 = 1 - b1 - b2; ins = (b0 > -.01) & (b1 > -.01) & (b2 > -.01); z = b0 * depth[f[0]] + b1 * depth[f[1]] + b2 * depth[f[2]]; ok = ins & (z > Z[y0:y1 + 1, x0:x1 + 1]); Z[y0:y1 + 1, x0:x1 + 1][ok] = z[ok]; O[y0:y1 + 1, x0:x1 + 1][ok] = (b0[..., None] * val[f[0]] + b1[..., None] * val[f[1]] + b2[..., None] * val[f[2]])[ok]
    return Z, O
def sample(C, u, v): return cv2.remap(C.astype(np.float32), np.float32(u), np.float32(v), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

def paint(s, src, glow=None):
    """src: old picture (living or undead). New picture: old one with the cloth bled and faded at the outline, head sides, patches. Also returns the glow picture without the clothes"""
    C = src.astype(np.float32).copy(); O = C.copy(); p, mp = s.p, s.mp; rng = np.mgrid[0:768, 0:384]; yy, xx = rng; new = np.zeros((TH, TW), np.float32); tone = {}; living = glow is None
    for k, (m, I0) in enumerate(((s.m, s.A), (s.mb, s.B))):
        before = [x[:, 384 * k:384 * k + 384].copy() for x in ([C] if living else [C, glow])]
        cx = p['c'][k] - (s.x0, s.bx0)[k]; D = (I0 if living else O[:, 384 * k:384 * k + 384]).copy(); X = np.abs(xx - cx) * mp; Yy = s.R_(yy + 0.); ta = (X - s.sh[0]) * s.d[0] + (Yy - s.sh[1]) * s.d[1]; ua = (X - s.sh[0]) * s.n[0] + (Yy - s.sh[1]) * s.n[1]; wide = np.interp(Yy, s.ys, s.hw); onarm = (ua > -np.interp(ta, s.ts, s.gi) - .02) & (ta > .05) & (X > wide + .003); hem = p['hem'][k]
        coat = m & ((onarm & (ta < s.T - .020)) | (~onarm & (yy < hem - 2.5))) & (yy > p['col'][1 if k == 0 else 3] + 3); vee = np.zeros((768, 384), bool)
        if k == 0: vee = cv2.dilate((s.invee((xx - cx) * mp, Yy) > -.002).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; vee |= (s.cutd((xx - cx) * mp, Yy) > -.004) & (yy < hem + 3)
        gap = cv2.dilate(np.uint8((I0.mean(-1) > 88) & (yy > hem + 6) & (X < s.hip)), np.ones((7, 7), np.uint8)) > 0; legs = m & ~gap & (yy > hem + 4) & (X < s.hip + .03) & (yy < s.row(s.yt0) - 2); keep = coat & ~vee
        for nm, M, reach in (('coat', keep, coat | (~m)), ('legs', legs, None)):
            E = cv2.erode(M.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2) > 0; inner = E & (edt(m) > 6); med = np.median(D[inner], 0)
            if k == 0: tone[nm] = med
            gain = 1 + (tone[nm] / np.maximum(med, 1) - 1) * .8; L = D.mean(-1); B = D * gain; lo_ = cv2.GaussianBlur(np.where(M, L, med.mean()).astype(np.float32), (0, 0), 1.3); B = B + (.6 * (L - lo_))[..., None]
            i = edt(~E, return_indices=True)[1]; dist = edt(m if nm == 'coat' else m & ~gap) - np.where(onarm, 1.5 + 9 * sm(.3, .95, ta / s.Lw), 0); Bx = np.where((M & (dist > 5))[..., None], B, B[i[0], i[1]]); f = sm(10, 3.5, dist); f = np.where(m, f, 1.); f = cv2.GaussianBlur(f.astype(np.float32), (0, 0), 1.2)[..., None]; g = 1 + noise(5 + k * 0, 2.5, (768, 384)) * .03 + noise(7, .6, (768, 384)) * .03; blur = cv2.GaussianBlur(Bx, (0, 0), 6); T = (.12 * blur + .88 * tone[nm]) * (1 + (g - 1) * .35)[..., None]; Gx = Bx * (1 - f) + T * f
            cu = (.5 * onarm * sm(.5, .95, ta / s.Lw))[..., None] if nm == 'coat' else 0; Gx = Gx * (1 - cu) + T * cu
            if nm == 'coat': z = (yy > p['col'][1 if k == 0 else 3] - 14) & (yy <= hem + 1) & ~vee & (~onarm | (ta < s.T + .001)) & ((edt(~coat) < 40)) & ~((~coat) & m & (yy < p['col'][1 if k == 0 else 3] + 8)) & ~((X < .075) & ~coat)
            else: z = (yy > hem + 1) & (X < s.hip + .06) & ~(onarm & (ta > s.T - .03) & (X > s.hip + .014) & (yy < 440)) & (yy < s.row(s.yt0) + 25)
            a = z.astype(np.float32); W_ = C[:, 384 * k:384 * k + 384]; W_[:] = W_ * (1 - a[..., None]) + Gx * a[..., None]; new[:, 384 * k:384 * k + 384] = np.maximum(new[:, 384 * k:384 * k + 384], a)
        # hands: their own skin back, spread a little over the edge
        hand = m & (I0[..., 0] - I0[..., 2] > 35) & (I0[..., 1] > 85) & (X > wide + .02) & (ta > s.T + .010) & (yy < 470); hand = cv2.morphologyEx(hand.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0; E = cv2.erode(hand.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; dd, i = edt(~E, return_indices=True); q = (dd < 18) & (ta > s.T + .004) & (X > s.hip + .02)
        for x, b_ in zip([C] if living else [C, glow], before): x[:, 384 * k:384 * k + 384][q] = b_[i[0], i[1]][q]
        new[:, 384 * k:384 * k + 384][q] = 0
        if not living:      # the old undead picture took white shirts for skin
            W_ = C[:, 384 * k:384 * k + 384]; sq = np.zeros((768, 384), bool)
            if k == 0 and p['square']: a_ = np.array(p['square'], float); sq = (xx - cx > a_[:, 0].min() - 4) & (xx - cx < a_[:, 0].max() + 4) & (yy > a_[:, 1].min() - 5) & (yy < a_[:, 1].max() + 5)
            g_ = (cv2.GaussianBlur(np.float32((vee & (yy > p['col'][0])) | sq), (0, 0), 1.) * sm(1.02, 1.18, W_[..., 1] / (W_[..., 0] + 1)))[..., None] if k == 0 else 0; W_[:] = W_ * (1 - g_) + W_[..., 1:2] / .95 * np.array([.80, .73, .59]) * g_
        if living and k == 0: W_ = C[:, :384]; W_[vee & m] = D[vee & m]
        if k == 0: W_ = C[:, :384]; q = (s.cutd((xx - cx) * mp, Yy) > -.003) & (yy < hem + 2) & (W_.mean(-1) > 1.35 * tone['legs'].mean()); W_[q] = tone['legs']
        if k == 0: R = BOWR[s.name]; W_ = C[:, :384]; q = (s.invee((xx - cx) * mp, Yy) > .0015) & (np.abs(xx - cx) < 24.5) & (yy <= R) & (yy > 95); src_ = np.broadcast_to(W_[np.clip(2 * R + 3 - yy, R + 1, R + 14), np.clip(xx, int(cx) - 22, int(cx) + 22)], W_.shape); W_[q] = src_[q]          # the drawn bow tie goes, a real one sits there
        if not living and k == 0: new[:, :384][vee] = 1
    if living: C[:, 768:] = O[:, 768:]
    # ---- the head sides
    pics = [C, glow] if glow is not None else [C]; V, N = s.up(s.V, s.N, s.W); k = s.W[:, 2] > .05; F = s.F[k[s.F].all(1)]; Nh = normals(V, F)[0]; z0, y1, sc = s.side; hdr = []; out = []
    for im in pics:
        H = im[:434, 768:]; res = {}
        for nm, S in (('sideR', 1), ('sideL', -1)):
            x, y, w, h = PATCH[nm]; f = F[(V[F].mean(1)[:, 0] * S > 0)]; P2 = np.stack([1 + (V[:, 2] - z0) * sc, 1 + (y1 - V[:, 1]) * sc], 1); Z, val = raster(P2, f, np.c_[V, Nh], w, h, V[:, 0] * S); ok = Z > 0; i = edt(~ok, return_indices=True)[1]; val = val[i[0], i[1]]; X, Y_, nz = val[..., 0], val[..., 1], val[..., 5]
            nz = cv2.GaussianBlur(np.float32(nz), (0, 0), 4); r_f = np.polyval(s.fy, np.maximum(Y_, s.chin + .034)); wf = np.array([width(s.hm, r) for r in range(434)]); lim = np.interp(r_f, np.arange(434), g1(wf[:, 1 if S > 0 else 0], 2)) - 9; pxf = np.clip(np.polyval(s.fx, X) - 768 - 192, -lim if S < 0 else -400, lim if S > 0 else 400) + 192 + 768
            cf = sample(im, pxf, r_f); hb = s.half(Y_) - .015; Xb = np.clip(X, -hb, hb); yb = np.maximum(row0 + (p['h'] - Y_) / mp, 28); yb = np.minimum(yb, p['col'][2] - 4); cb = sample(im, 384 + p['c'][1] - s.bx0 - Xb / mp, yb); a = np.maximum(sm(-.30, .22, nz), sm(s.chin + .055, s.chin + .025, Y_))[..., None]; r = cf * a + cb * (1 - a); sd_ = np.clip(1.6 * (1 - np.abs(2 * sm(-.45, .45, nz) - 1)), 0, 1)[..., None]; r = r * (1 - sd_) + cv2.GaussianBlur(np.float32(r), (0, 0), sigmaX=1.2, sigmaY=3.) * sd_
            if im is C: st = noise(31, (3.5, .7), (h, w)); hair = sm(120, 60, r.mean(-1)) if s.name != 'guest_1' else sm(1.45, 1.2, r[..., 0] / (r[..., 2] + 1)); side_ = 1 - np.abs(2 * a[..., 0] - 1); r = r * (1 + (st * .10 * hair + noise(33, 1.2, (h, w)) * .015) * np.clip(side_ * 1.5, .15, 1))[..., None]
            res[nm] = r
        out.append(res)
    for im, res in zip(pics, out):
        im[378:, 768:] = im[int(np.polyval(s.fy, s.chin + .05)), 960]
        for nm, r in res.items(): x, y, w, h = PATCH[nm]; im[y - 3:y + h + 3, x - 3:x + w + 3] = cv2.copyMakeBorder(np.clip(r, 0, 255).astype(np.float32), 3, 3, 3, 3, cv2.BORDER_REPLICATE)
    def put(k, I, im=C): x, y, w, h = PATCH[k]; im[y - 3:y + h + 3, x - 3:x + w + 3] = cv2.copyMakeBorder((np.clip(I, 0, 255) * np.ones((h, w, 3))).astype(np.float32), 3, 3, 3, 3, cv2.BORDER_REPLICATE)
    def sz(k): x, y, w, h = PATCH[k]; return h, w
    r0, c0 = int(np.polyval(s.fy, s.chin + .035)), int(np.polyval(s.fx, .035)); y_ = np.mgrid[0:54, 0:54][0] / 54
    for im in pics: sk = np.median(im[r0 - 8:r0 + 8, c0 - 8:c0 + 8].reshape(-1, 3), 0); put('skin', sk * (1.02 - .12 * y_)[..., None] * (1 + .03 * noise(41, 2, (54, 54)))[..., None], im)
    if glow is not None:
        for k in ('shoe', 'sole', 'white', 'dark', 'cloth', 'button'): put(k, np.zeros(3), glow)
        glow *= (1 - cv2.dilate(new, np.ones((3, 3), np.uint8)))[..., None]; b = s.bow; glow[int(b[1] - b[3] / 2 - 4):378, 768:] = 0
    dirt = 1. if living else .72; h, w = sz('shoe'); y, x = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]; g = np.array([31, 29, 29.]) * (1 + .05 * noise(2, 1, (h, w)))[..., None]; g += 70 * np.exp(-((x - .84) / .06) ** 2 - ((y - .40) / .12) ** 2)[..., None] + 24 * np.exp(-((x - .16) / .06) ** 2)[..., None]; g *= (1 - .55 * sm(.012, .004, np.abs(x - .74 - .10 * (y - .5) ** 2)))[..., None]; lace = (np.abs(y - .5) < .085) & (x > .40) & (x < .66); g = np.where((lace & (np.sin(x * 150) > .1))[..., None], g * .4, np.where((np.abs(np.abs(y - .5) - .10) < .014)[..., None] & (x > .38)[..., None] & (x < .67)[..., None], g * .5, g)); g *= (.72 + .28 * sm(0, .12, np.minimum(y, 1 - y)))[..., None]
    if not living: q = sm(.2, 1.4, noise(43, 6, (h, w)))[..., None] * .6; g = g * (1 - q) + np.array([62, 52, 38.]) * q
    put('shoe', g); h, w = sz('sole'); y, x = np.mgrid[0:h, 0:w]; put('sole', np.array([22, 20, 20.]) * (1 + .5 * (y < 4) * (x % 3 > 0))[..., None])
    v = s.vee; hh, ww = sz('white'); q = C[int(p['col'][0] + 35):int(p['col'][0] + 70), int(p['c'][0] - s.x0) - 12:int(p['c'][0] - s.x0) + 13].reshape(-1, 3); wh = np.percentile(q, 70, 0); y, x = np.mgrid[0:hh, 0:ww]; g = wh * 1.02 * (1 + .012 * noise(8, 1, (hh, ww)) + .012 * noise(9, (3, 9), (hh, ww)))[..., None] * (1 - .20 * sm(hh * .82, hh, y) - .10 * sm(6, 0, y) - .05 * (np.abs(y - hh * .72) < 1) * (x % 3 < 2))[..., None]
    if not living: q = sm(.2, 1.8, noise(44, 7, (hh, ww)))[..., None] * .5; g = g * (1 - q) + g * np.array([.66, .55, .42]) * q
    put('white', g); put('dark', np.minimum(tone['coat'] * .3, 34)); put('cloth', tone['coat']); h, w = sz('button'); y, x = np.mgrid[0:h, 0:w] / h - .5; r = np.hypot(x, y); base = {'guest_1': np.array([52, 24, 26.]), 'guest_3': np.array([24, 24, 26.]), 'guest_5': np.array([176, 160, 132.])}[s.name] * (1 if living else .75); hole = (np.abs(np.abs(x) - .09) < .035) & (np.abs(np.abs(y) - .09) < .035); g = base * (1 + .5 * sm(.12, .0, np.abs(r - .40)) * (y < 0) + .25 * sm(.3, 0, np.hypot(x + .15, y + .18)))[..., None]; put('button', np.where(hole[..., None], g * .4, g)); return C, glow
def width(m, r):
    q = m[r]; a = b = 192
    if not q[192]: return 0, 0
    while a > 0 and q[a - 1]: a -= 1
    while b < 383 and q[b + 1]: b += 1
    return 192 - a, b - 192

if __name__ == '__main__':
    jpg = lambda f: cv2.imdecode(np.frombuffer(crew.git(crew.DIR + 'tex/' + f), np.uint8), 1)[..., ::-1].astype(np.float32); HS = cv2.imread(crew.LIB + '/docs/refs/cruise/heads.jpg')[..., ::-1].astype(np.float32)
    for name in sys.argv[1:] or list(G):
        s = Gent(name); old = jpg(name + '_c.jpg'); H = old[:434, 768:]; r = {'guest_1': (2, 0), 'guest_3': (2, 672), 'guest_5': (380, 0)}[name]; A = HS[r[0]:r[0] + 376, r[1]:r[1] + 336]; g = ((A.max(-1) - A.min(-1) < 11) & (A.min(-1) > 200)).astype(np.uint8); g = cv2.morphologyEx(g, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); L = cv2.connectedComponents(g)[1]; e = np.unique(np.r_[L[0], L[:, 0], L[:, -1]]); m = ~(np.isin(L, e) & (g > 0)); s.hm = np.pad(m, ((0, 58), (24, 24)), mode='edge')
        measure(s, old); T = f'{crew.LIB}/{crew.DIR}tex/{name}'; wr = lambda f, I, q=88: cv2.imwrite(f, np.clip(I, 0, 255).astype(np.uint8)[..., ::-1], [1, q])
        C, _ = paint(s, old); wr(T + '_c.jpg', C); Ez = cv2.resize(jpg(name + '_zombie_e.jpg'), (TW, TH), interpolation=cv2.INTER_CUBIC); Z, E = paint(s, jpg(name + '_zombie_c.jpg'), Ez); wr(T + '_zombie_c.jpg', Z); wr(T + '_zombie_e.jpg', cv2.resize(np.float32(E), (TW // 3, TH // 3), interpolation=cv2.INTER_AREA), 85)
        for suf in LOD:
            V, F, N, UV, W = build(s, suf); O = f'{crew.LIB}/{crew.DIR}characters/'; crew.save(O + name + suf + '.glb', name + suf, V, F, N, UV, W)
            if not suf: crew.save(O + name + '_zombie.glb', name + '_zombie', V, F, N, UV, W)
            v0 = crew.read(name + suf)[1]; print(name + suf, len(F), 'tris', len(V), 'verts', os.path.getsize(O + name + suf + '.glb') // 1024, 'KB', 'box', V.min(0).round(3), V.max(0).round(3), 'was', v0.min(0).round(3), v0.max(0).round(3), flush=True)
