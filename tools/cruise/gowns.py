"""New evening dress, hair and shoes for two of the lady passengers (guest_4 navy lace with a stole, guest_6 plum wrap dress; living and undead, _mid, _far).
  python3 tools/cruise/gowns.py [guest_4 guest_6]      needs what crew.py needs, and git history (the old files are read from commit BASE)
Face, eyes, hands, bones and skirt weights are the ones made by people.py. New: one dress from neckline to hem (a smooth union measured off docs/refs/cruise/guests.jpg, folds pushed out where
the drawing is light), neck, hair grown on the skull, heeled shoes, stole, pearls. Arms are built as drawn, then go down to the rest pose (crew.py does the same).
Paint: the front and back drawing. Round the side the picture is folded back instead of stretched, so no streaks; the hair has a picture of its own, wrapped round the head."""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crew; from crew import sm, smax, smin, grid, normals, noise, edt, g1, gf, cKDTree, BI, TW, TH, Q
from scipy.ndimage import map_coordinates
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
crew.BASE = '54098ea'; crew.SHEET = cv2.imread(crew.LIB + '/docs/refs/cruise/guests.jpg')[..., ::-1].astype(np.float32); row0 = 22 * Q
crew.PATCH = PATCH = dict(hair=(771, 438, 378, 196), shoe=(771, 640, 170, 96), stole=(947, 640, 110, 122), skin=(1063, 640, 40, 40), dark=(1109, 640, 40, 40), pearl=(1063, 686, 40, 40), sole=(771, 742, 170, 20), gem=(1109, 686, 40, 40)); puv = crew.puv
# All pictures' own pixels (front view 384 x 768; head close-up in the whole 1152 px picture). hw: half width of the dress by row, lim: how far from the middle the drawn dress is clean (front, back)
# dep: metres up, front, back. neck: metres up, middle, half depth, half width. vee: neckline, backn: neckline behind (row by |x|), hairw: half width of the hair by close-up row, face: hair line
G = {
 'guest_4': dict(h=1.66, c=(1492, 1492), top=(97, 804), sh=(56, 236), wr=(134, 372), T=.80, hemrow=596, up=304,
   hw=[(150, 56), (200, 58), (220, 57), (250, 54.5), (272, 54), (290, 57), (320, 64), (360, 70), (440, 77), (520, 83), (600, 88)], lim=[[(120, 60), (284, 60), (300, 54), (436, 54), (570, 88)], [(120, 60), (296, 64), (310, 68), (436, 72), (540, 88)]],
   dep=[(1.40, .085, -.015), (1.36, .100, -.030), (1.30, .127, -.050), (1.24, .150, -.057), (1.18, .168, -.056), (1.10, .158, -.047), (1.013, .148, -.044), (.95, .160, -.062), (.85, .182, -.088), (.60, .222, -.112), (.15, .306, -.168)], bust=(.062, 1.185, .013),
   neck=[(1.52, .080, .054, .046), (1.44, .070, .058, .050), (1.40, .060, .060, .052), (1.36, .046, .062, .062), (1.30, .034, .070, .080)], vee=[(158, 128), (162, 152), (168, 178), (212, 179), (222, 152), (227, 128)], backn=[(0, 133), (25, 133), (32, 128)],
   belt=(267, 281), hairw=[(47, 8), (52, 36), (60, 52), (80, 74), (100, 86), (120, 93), (140, 97), (160, 96), (180, 92), (200, 82), (215, 74), (260, 60)], zcut=.085, nape=1.452,
   face=[(890, 214), (897, 196), (894, 178), (897, 150), (905, 125), (915, 112), (930, 102), (945, 96), (965, 95), (985, 98), (1000, 115), (1008, 130), (1018, 141), (1022, 160), (1024, 180), (1022, 200), (1030, 214), (1100, 214), (1100, 430), (820, 430), (820, 214)], skin=1.),
 'guest_6': dict(h=1.70, c=(2311, 2311), top=(82, 789), sh=(62, 222), wr=(145, 380), T=.31, hemrow=606, up=316,
   hw=[(150, 62), (200, 66), (240, 65.5), (262, 64), (276, 64), (300, 70), (330, 74), (360, 76), (440, 79), (520, 84), (606, 87)], lim=[[(120, 200), (700, 200)], [(120, 200), (700, 200)]],
   dep=[(1.42, .070, -.030), (1.36, .096, -.055), (1.30, .130, -.066), (1.227, .158, -.070), (1.14, .150, -.057), (1.045, .144, -.052), (.95, .166, -.080), (.85, .182, -.104), (.60, .212, -.126), (.18, .252, -.163)], bust=(.070, 1.222, .014),
   neck=[(1.54, .034, .052, .050), (1.44, .024, .055, .053), (1.40, .019, .057, .057), (1.35, .014, .068, .075), (1.30, .02, .07, .09)], vee=[(138, 118), (150, 145), (165, 162), (192, 187), (218, 165), (232, 148), (247, 118)], backn=[(0, 147), (25, 144), (45, 138), (56, 120)],
   belt=None, hairw=[(52, 8), (58, 40), (66, 57), (80, 76), (100, 88), (120, 95), (140, 100), (160, 104), (180, 109), (200, 111), (220, 108), (240, 98), (255, 86), (266, 66)], zcut=.05, nape=1.450,
   face=[(909, 268), (903, 244), (897, 218), (893, 190), (893, 166), (905, 158), (917, 142), (921, 122), (923, 106), (932, 101), (950, 98), (975, 97), (995, 103), (1008, 118), (1016, 135), (1020, 160), (1024, 180), (1022, 205), (1018, 228), (1012, 248), (1008, 268), (1008, 430), (909, 430)], skin=1.),
}
OVER = [(233, 262), (244, 300), (252, 340), (262, 400), (264, 419), (250, 432), (232, 447), (229, 460), (240, 474), (250, 486), (239, 514), (224, 543), (202, 568), (172, 588), (140, 599), (108, 602), (40, 602), (40, 200), (150, 215)]
PEARLS = [(163, 131), (165, 141), (170, 150), (179, 158), (192, 161.5), (206, 158), (214, 150), (219, 141), (221, 131)]
#        cloth cell, dress, hair cell, hair
LOD = {'': (.0065, 4100, .005, 1700), '_mid': (.010, 1150, .007, 520), '_far': (.015, 350, .010, 170)}
UP = lambda h, r, mp: h - (np.asarray(r, float) - row0) * mp

def comps(V, F):
    w = np.unique(V.round(5), axis=0, return_inverse=True)[1].ravel(); a, b = w[F[:, [0, 1]].ravel()], w[F[:, [1, 2]].ravel()]; return connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(w.max() + 1,) * 2), False)[1][w]
def split(V, F, W):
    """which vertices are body, old hair"""
    l = comps(V, F); n = np.bincount(l[F[:, 0]]); body = l == n.argmax(); hair = np.zeros(len(V), bool); best = 0
    for i in np.flatnonzero(n):
        q = l == i
        if W[q, 2].min() > .98 and np.ptp(V[q, 0]) > .15 and n[i] > best: hair, best = q, n[i]
    return body, hair
def poly(P, w, h):
    """signed distance in px, positive inside"""
    M = np.zeros((h, w), np.uint8); cv2.fillPoly(M, [np.round(np.array(P, float)).astype(np.int32)], 1); return edt(M) - edt(1 - M)
def orient(V, F, d): fl = normals(V, F)[1]; return F if (fl * (d(V[F].mean(1)) if callable(d) else np.asarray(d, float))).sum() > 0 else F[:, ::-1]
at = lambda I, u, v: map_coordinates(I, [np.clip(v, 0, I.shape[0] - 1), np.clip(u, 0, I.shape[1] - 1)], order=1)
def fold(rho, a, a0=.85, k=.62):
    """share of the half width where the picture is read: straight in front, walking back towards the middle round the side"""
    b = np.maximum(np.abs(a) - a0, 0); return np.sign(rho) * (np.minimum(np.abs(rho), 1.02) - k * b - (np.sin(np.minimum(a0 + b, np.pi / 2)) - np.sin(a0)))

class Lady(crew.Fig):
    def __init__(s, name):
        g = G[name]; p = s.p = dict(g); s.name = name; s.far = False; p['c'] = tuple(x * Q for x in g['c']); p['top'] = tuple(x * Q for x in g['top']); p['foot'] = 709 * Q; h = p['h']; s.A, s.m, (s.x0, s.y0) = crew.crop(p, 0); s.B, s.mb, (s.bx0, s.by0) = crew.crop(p, 1); s.mp = mp = h / (p['foot'] - p['top'][0]); s.cx = (p['c'][0] - s.x0, p['c'][1] - s.bx0)
        s.j, s.V, s.N, s.UV, s.F, s.W, s.J = crew.read(name); s.R_ = lambda r: UP(h, r, mp); s.row = lambda y: row0 + (h - np.asarray(y)) / mp
        s.sh = np.array([p['sh'][0] * Q * mp, (709 - p['sh'][1]) * Q * mp]); s.wr = np.array([p['wr'][0] * Q * mp, (709 - p['wr'][1]) * Q * mp]); s.Lw = np.linalg.norm(s.wr - s.sh); s.d = (s.wr - s.sh) / s.Lw; s.n = np.array([-s.d[1], s.d[0]]); J = s.J; s.L1 = np.linalg.norm(J[13] - J[12]); q = J[14][:2] - J[12][:2]; s.R = crew.rot2(s.d, q / np.linalg.norm(q)); s.sh3 = J[12]; s.T = p['T'] * s.Lw
        def gauge(t, S, sd): return next((i * .5 * mp for i in range(1, 160) if not s.m[int(np.clip(s.row(s.sh[1] + s.d[1] * t + S * s.n[1] * i * .5 * mp), 0, 767)), int(np.clip(s.cx[0] + sd * (s.sh[0] + s.d[0] * t + S * s.n[0] * i * .5 * mp) / mp, 0, 383))]), .2)
        s.ts = np.linspace(0, s.Lw, 30); go, gi = [np.mean([[gauge(t, S, sd) for t in s.ts] for sd in (1, -1)], 0) for S in (1, -1)]; gi = np.where(s.ts < .26, np.minimum(gi, go * 1.1), gi); s.go, s.gi = [g1(np.minimum(x, .060), 1.8, mode='nearest') for x in (go, gi)]
        xs = np.linspace(.116, s.sh[0] + .02, 12); top = [np.mean([np.flatnonzero(s.m[119:, int(round(s.cx[0] + sd * x / mp))])[0] + 119 for sd in (1, -1)]) for x in xs]; yt = s.R_(top); c = np.polyfit(xs[:7], yt[:7], 1); s.xs = np.r_[0, .07, xs]; s.yt = np.r_[np.polyval(c, .075) - .004, np.polyval(c, .07), g1(yt, 1., mode='nearest')]
        r, w = np.array(g['hw'], float).T; s.ys = s.R_(r)[::-1]; s.hw = (w * mp)[::-1]; s.hem = s.R_(g['hemrow']); s.dep = np.array(g['dep'])[::-1]; s.nk = np.array(g['neck'])[::-1]
        px, py = s.UV[:, 0] * TW, s.UV[:, 1] * TH; k = (px > 768) & (s.W[:, 2] > .6); c = k & (np.abs(s.V[:, 0]) < .06); s.fx, s.fy = np.polyfit(s.V[c, 0], px[c], 1), np.polyfit(s.V[k, 1], py[k], 1)
        s.vd = poly(g['vee'] + [(g['vee'][-1][0], 40), (g['vee'][0][0], 40)], 384, 768) * mp; s.od = poly(OVER, 384, 768) * mp; s.fd = poly([(x - 768, y) for x, y in g['face']], 384, 440) / abs(s.fx[0])
        L = np.stack([s.A.mean(-1), s.B.mean(-1)]); s.relief = []
        for k, m in enumerate((s.m, s.mb)):
            l = np.where(m, L[k], np.median(L[k][m])); d = gf(l, (14, 2.2)) - gf(l, (20, 13)); s.relief.append(np.clip(d / (2.2 * d[300:590, 130:250].std()), -1, 1))
        # skull: signed distance from the old head
        body, _ = split(s.V, s.F, s.W); f = s.F[body[s.F].all(1) & (s.W[s.F][:, :, 2].min(1) > .3)]; n = normals(s.V, f)[0]; rg = np.random.default_rng(1).dirichlet((1, 1, 1), 14); s.sk = (np.einsum('kc,fcx->fkx', rg, s.V[f]).reshape(-1, 3), np.einsum('kc,fcx->fkx', rg, n[f]).reshape(-1, 3)); s.tree = cKDTree(s.sk[0])
        s.chin = (dict(guest_4=279, guest_6=276)[name] - s.fy[1]) / s.fy[0]
    # ---- cross sections
    def sec(s, y): z = s.dep; zf, zb = np.interp(y, z[:, 0], z[:, 1]), np.interp(y, z[:, 0], z[:, 2]); return np.interp(y, s.ys, s.hw), (zf + zb) / 2, (zf - zb) / 2
    def turn(s, x, y, z):
        """share of the half width, angle from the middle of the front or back, half width, front or not. The wrap's edge lies near the side, there the back drawing begins sooner"""
        w, c, D = s.sec(y); a = np.arctan2(np.abs(x) / w, (z - c) / D); fr = a < (np.where((x > 0) & (y < s.R_(285)), 1.16, np.pi / 2) if s.name == 'guest_6' else np.pi / 2); return x / w, np.where(fr, a, np.pi - a), w, fr
    def px(s, k, x, y): return s.cx[k] + (x if k == 0 else -x) / s.mp
    def look(s, x, y, z):
        """column of the drawing seen by a point of the dress (0 = middle), metres"""
        rho, a, w, fr = s.turn(x, y, z); r = s.row(y); lm = np.where(fr, *(np.interp(r, *np.array(l, float).T) * s.mp for l in s.p['lim'])); k = 1 * sm(s.sh[1] - .10, s.sh[1] - .20, y); f = fold(rho, a, k=.62 if s.name == 'guest_4' else .32); return (rho * w) * (1 - k) + f * np.minimum(w, lm) * k
    def trunk(s, x, y, z):
        w, c, D = s.sec(y); q = 2.25; r = (np.abs(x / w) ** q + np.abs((z - c) / D) ** q) ** (1 / q); f = (r - 1) * np.minimum(w, D) * .92; fr = s.turn(x, y, z)[3]; low = sm(s.R_(300), s.hem, y); row = s.row(y); u = s.look(x, y, z)
        bx, by, ba = s.p['bust']; f = f - ba * (np.exp(-((np.abs(x) - bx) / .052) ** 2 - ((y - by) / np.where(y < by, .040, .062)) ** 2) + .62 * np.exp(-(x / .05) ** 2 - ((y - by) / .055) ** 2)) * (z > c)
        rel = np.where(fr, at(s.relief[0], s.cx[0] + u / s.mp, row), at(s.relief[1], s.cx[1] - u / s.mp, row)); f = f - rel * (.0025 + .0115 * low) * sm(s.sh[1] - .06, s.sh[1] - .14, y) * sm(0, .35, np.abs(z - c) / D)
        i = lambda M: at(M, s.cx[0] + x / s.mp, row)
        f = f + .0045 * sm(-.0005, .0045, i(s.vd)) * (z > c); bn = s.R_(np.interp(np.abs(x) / s.mp, *np.array(s.p['backn'], float).T)); f = f + .0045 * sm(-.001, .004, y - bn) * (z <= c)
        if s.p['belt']: a, b = (s.R_(v) for v in s.p['belt']); f = f - .0045 * sm(b - .003, b + .002, y) * sm(a + .003, a - .002, y); e = np.interp(row, [128, 142, 168, 205, 262], [36, 40, 48, 52, 54]) * s.mp; f = f - .005 * sm(-.002, .003, np.abs(x) - e) * (z > c) * sm(272, 264, row)
        else: f = f - (.0025 if s.far else .0080) * sm(-.002, .0035, at(s.od, s.cx[0] + u / s.mp, row)) * fr * sm(262, 285, row) * np.where(x > 0, sm(1.12, .84, s.turn(x, y, z)[1]), 1); a, b = s.R_(265), s.R_(281); f = f - .0045 * sm(b - .003, b + .002, y) * sm(a + .003, a - .002, y) * (z < c)
        yt = np.interp(np.abs(x), s.xs, s.yt) - 3.0 * np.maximum(np.abs(z - .018) - .030, 0) ** 2 / .1; f = smax(f, (y - yt) * .93, .024)
        nc, nz, nx = (np.interp(y, s.nk[:, 0], s.nk[:, i]) for i in (1, 2, 3)); in_ = .004 * sm(s.chin - .004, s.chin + .02, y); nk = (np.sqrt((x / (nx - in_)) ** 2 + ((z - nc) / (nz - in_)) ** 2) - 1) * np.minimum(nx, nz); nk = np.maximum(nk, np.maximum(1.30 - y, y - s.nk[-1, 0])); return smin(f, nk, .024)
    def armloc(s, x, y): x = np.abs(x); return (x - s.sh[0]) * s.d[0] + (y - s.sh[1]) * s.d[1], (x - s.sh[0]) * s.n[0] + (y - s.sh[1]) * s.n[1]
    def rad(s, t): t = np.clip(t, 0, s.Lw); go, gi = np.interp(t, s.ts, s.go), np.interp(t, s.ts, s.gi); r = (go + gi) / 2; return (go - gi) / 2, r, np.clip(r * 1.02, .030, .062)
    def arm(s, x, y, z):
        t, u = s.armloc(x, y); c, r, rz = s.rad(t); wide = s.name == 'guest_6'; a = np.arctan2(z - s.armz(t), u - c); fl = (.012 * sm(.0, s.T, t) + .004 * np.sin(7 * a + 1) * sm(.05, s.T, t) if wide else .0028 * np.sin(t * 70 + 2 * np.cos(a - .5)) * sm(.06, .14, t) + .003 * sm(s.T - .02, s.T, t)); f = (np.sqrt(((u - c) / (r + fl)) ** 2 + ((z - s.armz(t)) / (rz + fl)) ** 2) - 1) * np.minimum(r, rz)
        cap = np.sqrt(np.maximum(f + r, 0) ** 2 + np.minimum(t, 0) ** 2) - r; e = s.T - (.10 * u if wide else 0); return np.where(t < 0, cap, np.maximum(f, t - e)), t
    def dress(s, X): x, y, z = np.moveaxis(X, -1, 0); return smin(s.arm(x, y, z)[0], s.trunk(x, y, z), .020)
    # ---- hair
    def skull(s, X): d, i = s.tree.query(X.reshape(-1, 3), 4); P, N = s.sk; return (((X.reshape(-1, 1, 3) - P[i]) * N[i]).sum(-1).mean(1) * .5 + .5 * np.sign(((X.reshape(-1, 1, 3) - P[i]) * N[i]).sum(-1).mean(1)) * d[:, 0]).reshape(X.shape[:-1])
    def hair(s, X):
        x, y, z = np.moveaxis(X, -1, 0); r = np.polyval(s.fy, y); w = np.interp(r, *np.array(s.p['hairw'], float).T) / abs(s.fx[0]); a = np.arctan2(x, z - .06 if s.name == 'guest_4' else z - .03); d = s.skull(X); ytop = s.p['h'] - .002; fr = at(s.fd, np.polyval(s.fx, x) - 768, r)
        if s.name == 'guest_4':
            T = .013 + .005 * sm(1.60, 1.55, y) - .009 * sm(1.63, 1.66, y) + .0045 * np.sin(5.5 * a + 60 * (y - 1.55) + 1.2 * np.sin(3 * a)) * sm(1.655, 1.62, y); T = T + .007 * np.exp(-((z - .165) / .03) ** 2) * sm(1.58, 1.61, y) - .012 * sm(1.50, 1.455, y); T = T * (1 - .85 * sm(1.532, 1.488, y) * sm(.04, .08, z)); f = d - T
            q = np.sqrt((x / .047) ** 2 + ((y - 1.508) / .044) ** 2 + ((z + .040) / .034) ** 2); th = np.arctan2(y - 1.508, x); rr = np.hypot(x / .047, (y - 1.508) / .044); f = smin(f, (q - 1) * .036 + .0035 * np.cos(2 * th + 9 * rr), .010); low = np.where(z > s.p['zcut'] - .02, 1.484, s.p['nape'] - .010 * np.exp(-(x / .03) ** 2)); f = smax(f, (low - y) * .8, .010)
        else:
            wav = np.sin((y - .012 * np.sin(3 * a + 25 * y) - .006 * np.sin(7 * a)) * 2 * np.pi / .040 + 1.3 * np.abs(a)) * (.75 + .35 * np.sin(5 * a + 50 * y)); T = .015 + .016 * sm(1.64, 1.57, y) * sm(.4, 1.1, np.abs(a)) - .008 * sm(1.67, 1.70, y) +   .0040 * wav * sm(1.675, 1.62, y) + .006 * np.exp(-((z - .13) / .03) ** 2) * sm(1.60, 1.63, y); f = d - T
            zf, zb = .118, -.098; c, D = (zf + zb) / 2, (zf - zb) / 2; tw = np.interp(y, [1.44, 1.455, 1.475, 1.51, 1.56, 1.60, 1.64], [.55, .78, .93, 1., .98, .90, .70]); q = (np.abs(x / (.124 * tw)) ** 2.3 + np.abs((z - c) / (D * tw)) ** 2.3) ** (1 / 2.3); b = (q - 1) * .1 -   .0045 * wav - .003 * np.sin(9 * a + 40 * y); f = smin(f, np.maximum(b, np.maximum(s.p['nape'] + .004 * np.sin(6 * a) - y, y - 1.62)), .016)
        f = np.maximum(f, y - ytop - .012); 
        if s.name == 'guest_6': f = smax(f, s.p['nape'] + .004 * np.sin(6 * a) - y, .008)
        return smax(f, np.minimum(fr, (z - s.p['zcut']) * 1.0), .009)

def smooth(V, F, W, n):
    e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; e = np.r_[e, e[:, ::-1]]; A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(V),) * 2).tocsr(); A.data[:] = 1; dg = np.maximum(np.asarray(A.sum(1)), 1)
    for _ in range(n): W = .5 * W + .5 * (A @ W) / dg
    return W
def cut(V, F, cls, *more):
    """one piece per class, vertices of its own"""
    for k in np.unique(cls): u, ix = np.unique(F[cls == k], return_inverse=True); yield (k, V[u], ix.reshape(-1, 3), *(m[u] for m in more))

def build(s, suf):
    cell, nD, hc, nH = LOD[suf]; s.far = suf == '_far'; p, J, mp, near, far = s.p, s.J, s.mp, suf == '', suf == '_far'; parts, late = [], []; bone = lambda n: np.eye(15)[BI[n]]; full = lambda k, x, y: np.stack([(384 * k + s.px(k, x, y)) / TW, s.row(y) / TH], 1); close = lambda x, y: np.stack([np.polyval(s.fx, x) / TW, np.polyval(s.fy, y) / TH], 1)
    def add(V, F, UV, W, flat=False, to=parts):
        if flat: V, UV, W, F = V[F].reshape(-1, 3), UV[F].reshape(-1, 2), W[F].reshape(-1, 15), np.arange(F.size).reshape(-1, 3)
        to.append((V, F, normals(V, F, not flat)[0], UV, W))
    # ---- kept: face, eyes, hands (and bare arms)
    _, V, N, UV, F, W, _ = crew.read(s.name + suf); body, old = split(V, F, W); V, N = s.up(V, N, W); hand = W[:, [6, 7, 8, 12, 13, 14]].sum(1); legs = W[:, 3:6].sum(1) + W[:, 9:12].sum(1); t, u = s.armloc(V[:, 0], V[:, 1]); isarm = body & (hand > .9) & (legs < .05)
    k = (isarm & (t > s.T - (.055 if near else .06)))[F]; k = k.any(1) & (isarm[F].all(1) if near else (isarm | (body & (np.abs(V[:, 0]) > .09) & (legs < .05) & (W[:, 2] < .02)))[F].all(1)); isarm = isarm.copy(); isarm[np.unique(F[k])] = True; lim_ = s.rad(t); u0 = u; u = np.where(isarm & (t < s.T), np.clip(u, lim_[0] - lim_[1], lim_[0] + lim_[1]), u); V[:, 0] += np.sign(V[:, 0]) * s.n[0] * (u - u0); V[:, 1] += s.n[1] * (u - u0); aF = F[k]; c, r, rz = s.rad(t); q = np.where(isarm, 1 - (.55 if not near and s.name == 'guest_6' else .34 if not near else .16 if s.name == 'guest_6' else .14) * sm(s.T + .035, s.T + .004, t), 1.); du = (u - c) * (q - 1); V[:, 0] += np.sign(V[:, 0]) * s.n[0] * du; V[:, 1] += s.n[1] * du; V[:, 2] = np.where(isarm, s.armz(t) + (V[:, 2] - s.armz(t)) * q, V[:, 2])
    e = np.where(isarm, np.maximum(s.T - (.030 if near else .014) - t, 0), 0); V[:, 0] += np.sign(V[:, 0]) * s.d[0] * e; V[:, 1] += s.d[1] * e
    k_hand = k & (t[F].min(1) > s.Lw - .045); aF = F[k & ~k_hand]; Na, nf = normals(V, F[k])[0], normals(V, aF)[1]; t, u = s.armloc(V[:, 0], V[:, 1]); c, r, rz = s.rad(t); tf, uf = t[aF].mean(1), u[aF].mean(1); low = sm(s.Lw - .015, s.Lw - .05, t)
    for k, v, f, n, w, tt, uu, cc, rr, zz, lo in cut(V, aF, np.where(V[aF][:, :, 2].mean(1) > s.armz(tf), 0, 1), Na, W, t, u, c, r, rz, low):
        rho = (uu - cc) / rr; a = np.arctan2(np.abs(rho), np.abs(v[:, 2] - s.armz(tt)) / zz); g_ = (fold(rho * .96, a) - rho) * rr * lo; tt2 = np.maximum(tt, s.T + .012) - tt; x, y = np.abs(v[:, 0]) + g_ * s.n[0] + tt2 * s.d[0], v[:, 1] + g_ * s.n[1] + tt2 * s.d[1]; parts.append((v, f, n, full(k, x * np.sign(v[:, 0]), y), w))
    F1 = F[k_hand]; u_, ix = np.unique(F1, return_inverse=True); parts.append((V[u_], ix.reshape(-1, 3), normals(V, F1)[0][u_], UV[u_], W[u_]))
    hf = F[(W[F][:, :, 2].min(1) > .02) & ~old[F].any(1) & (hand[F].max(1) < .3)]; c = V[hf].mean(1); lim = np.where(V[:, 2] > .09, s.chin - .010, s.chin - .010 + .028 * sm(.12, .05, V[:, 2])); hf = hf[(V[hf, 1] > lim[hf]).any(1) | ~body[hf].all(1)]; q = body & (hand < .3) & (V[:, 1] < lim); zc = np.interp(lim, s.nk[:, 0], s.nk[:, 1]); V[:, 1] = np.where(q, lim, V[:, 1]); V[:, 0] *= np.where(q, .90, 1); V[:, 2] = np.where(q, zc + (V[:, 2] - zc) * .90, V[:, 2])   # the throat goes into the new neck with a clean edge
   
    hid = s.hair(V[np.unique(hf)]); H = np.zeros(len(V)); H[np.unique(hf)] = hid; hf = hf[~((H[hf] < -.004).all(1) & body[hf].all(1))]; Nh = normals(V, hf)[0]; u, ix = np.unique(hf, return_inverse=True); v = V[u]; r = np.polyval(s.fy, v[:, 1]); lm = np.interp(r, s.fr, s.fw) - 5; eye = ~body[u]; xx = v[:, 0] * abs(s.fx[0]); d_ = np.maximum(np.abs(xx) - lm, 0); xc = np.sign(xx) * (np.where(d_ > 0, lm - .5 * np.minimum(d_, 14), np.abs(xx)) - .30 * np.clip((.140 if s.name == 'guest_4' else .105) - v[:, 2], 0, .045) * abs(s.fx[0]) * sm(.6, .9, np.abs(xx) / np.maximum(lm, 1))); uv = np.stack([(s.fx[1] + xc) / TW, np.minimum(r, np.polyval(s.fy, s.chin) - 2) / TH], 1); uv[eye] = UV[u][eye]
    parts.append((v, ix.reshape(-1, 3), np.where(eye[:, None], N[u], Nh[u]), uv, W[u])); headV = v
    # ---- dress and neck
    lo, hi = np.array([-s.wr[0] - .08, s.hem - (0 if near else .04), -.20]), np.array([s.wr[0] + .08, s.nk[-1, 0] + .02, .31]); V, F = crew.carve(s.dress if near else lambda X: np.maximum(s.dress(X), s.hem - X[..., 1]), lo, hi, cell, nD + (0 if near else 60 if suf == '_mid' else 24)); F = F if near else F[~((V[F][:, :, 1].max(1) < s.hem + cell * .6) & (normals(V, F)[1][:, 1] < -.6))]; x, y, z = V.T; a, t = s.arm(x, y, z); b = s.trunk(x, y, z); q = y < s.hem + cell * (.25 if near else .8); V[q, 1] = s.hem
    T_ = s.T - (.10 * s.armloc(x, y)[1] if s.name == 'guest_6' else 0); e = np.where((t > T_ - cell * 1.1) & (a > -.02) & (b > .01), T_ - t, 0); V = V + np.stack([np.sign(x) * s.d[0] * e, s.d[1] * e, 0 * e], 1); x, y, z = V.T; a, t = s.arm(x, y, z); b = s.trunk(x, y, z)
    am = sm(-.016, .020, b - a) * sm(-.055, .045, t) * sm(s.T + .06, s.T + .03, t); fa = sm(s.L1 - .05, s.L1 + .05, t) * am; ch = sm(J[1][1] - .12, J[1][1] + .10, y); hd = .55 * sm(s.chin - .06, s.chin + .02, y) * (np.hypot(x, z - .05) < .1); W = np.zeros((len(V), 15)); W[:, 1] = ch * (1 - hd); W[:, 0] = 1 - ch; W[:, 2] = hd * ch
    l = comps(s.V, s.F); sk = l == l[np.argmin(np.where(s.W[:, 0] > .1, s.V[:, 1], 9))]; tr = cKDTree(s.V[sk]); dd, i = tr.query(V, 8); w_ = 1 / (dd + .01) ** 2; Ws = (s.W[sk][i] * w_[..., None]).sum(1) / w_.sum(1, keepdims=True); m_ = sm(J[1][1] - .02, J[1][1] - .13, y)[:, None]; W = W * (1 - m_) + Ws * m_; W *= (1 - am)[:, None]
    for S, n in ((1, 'R'), (-1, 'L')): q = x * S > 0; W[q, BI['UpperArm.' + n]] = (am - fa)[q]; W[q, BI['Forearm.' + n]] = fa[q]
    W = smooth(V, F, W, 5 if near else 1); cloth = (V, W); N, nf = normals(V, F); c = V[F].mean(1); ca, ct = s.arm(*c.T); cb = s.trunk(*c.T); _, ccz, _ = s.sec(c[:, 1]); arm_ = ca < cb; mid = np.where(arm_, s.armz(ct), np.where(c[:, 1] > s.sh[1] - .06, 0, ccz)); ncz = np.interp(c[:, 1], s.nk[:, 0], s.nk[:, 1]); neck = (c[:, 1] > s.R_(128)) & (np.abs(c[:, 0]) < .09)
    front = np.where(neck, c[:, 2] > ncz, np.where((c[:, 1] > s.sh[1] - .06) & ~arm_, nf[:, 2] > -.02, np.where(arm_, c[:, 2] > mid, s.turn(*c.T)[3]))); inside = (arm_ & (ct > s.T - .03) & ((np.abs(nf[:, 0]) * s.d[0] + nf[:, 1] * s.d[1]) > .75) & (cb > .004)); clos = front & (V[F][:, :, 1].min(1) > s.yup) & (np.abs(V[F][:, :, 0]).max(1) < .150)
    cls = np.where(inside, 3, np.where(clos, 2, np.where(front, 0, 1)))
    for k, v, f, n, w in cut(V, F, cls, N, W):
        x, y, z = v.T
        if k == 3: parts.append((v, f, n, puv('dark', 0 * x + .5, 0 * x + .5), w)); continue
        kk = 1 if k == 1 else 0; A, tt = s.arm(x, y, z); B = s.trunk(x, y, z); c, r, rz = s.rad(tt); A = np.where(tt < s.T + .035, A, 9); _, uu = s.armloc(x, y); rho = (uu - c) / r; an = np.arctan2(np.abs(rho), np.abs(z - s.armz(tt)) / rz); g_ = (fold(rho * .95, an) - rho) * r * sm(.09, .15, tt) * sm(-.002, .004, B - A); lx = s.look(x, y, z); wt = sm(-.002, .012, A - B)
        X = np.sign(x) * (np.abs(x) + g_ * s.n[0]) + (lx - x) * wt; Y = y + g_ * s.n[1]; bk = np.maximum(tt - (s.T - .016 - (.10 * uu if s.name == 'guest_6' else 0)), 0) * (B > A); X = X - np.sign(x) * bk * s.d[0]; Y = Y - bk * s.d[1]; n0 = np.interp(y, s.nk[:, 0], s.nk[:, 3]); nk = sm(s.R_(136), s.R_(124), y) * (np.abs(x) < .1); X = X * (1 - nk) + nk * np.clip(X, -n0 * .80, n0 * .80)
        if k == 2: uv = close(X, np.minimum(Y, s.chin - .012))
        else: uv = full(kk, X, np.minimum(Y, s.R_(dict(guest_4=124, guest_6=130)[s.name]) if kk else 9)); uv[:, 1] = np.minimum(uv[:, 1], (p['hemrow'] - 4) / TH)
        parts.append((v, f, n, uv, w))
    # ---- hair, wrapped once round the head
    lo, hi = np.array([-.17, s.p['nape'] - .04, -.15]), np.array([.17, p['h'] + .03, .25]); V, F = crew.carve(s.hair, lo, hi, hc, nH); c = V[F].mean(1); d = s.skull(c); F = F[(d > .0005) | (c[:, 1] < s.chin + .04)]; l = comps(V, F)[F[:, 0]]; F = F[np.bincount(l)[l] > .15 * len(F)]; u, ix = np.unique(F, return_inverse=True); V, F = V[u], ix.reshape(-1, 3); N = normals(V, F)[0]
    zc = s.hc; an = np.arctan2(V[:, 0], -(V[:, 2] - zc)); af = an[F]; wrap = np.ptp(af, axis=1) > np.pi; n0 = len(V); V2, N2, A2 = V.copy(), N.copy(), (an / (2 * np.pi)) % 1.; A_ = A2[F]; wrap = np.ptp(A_, axis=1) > .5; mv = np.unique(F[wrap][A_[wrap] < .5]); lut = np.arange(n0); lut[mv] = n0 + np.arange(len(mv)); Fw = F[wrap]; F[wrap] = np.where(A2[Fw] < .5, lut[Fw], Fw); V, N, A2 = np.r_[V, V[mv]], np.r_[N, N[mv]], np.r_[A2, A2[mv] + 1]
    uv = hairuv(s, V, A2); parts.append((V, F, N, uv, np.tile(bone('Head'), (len(V), 1))))
    if near: s.hairmesh = (V, F, N, uv)
    k = cKDTree(cloth[0]); follow = lambda V: (lambda d, i: (cloth[1][i] * (1 / (d + 1e-4))[..., None]).sum(1) / (1 / (d + 1e-4)).sum(1, keepdims=True))(*k.query(V, 3))
    def frontz(P):
        z = np.linspace(.30, .02, 300); f = s.trunk(*np.moveaxis(np.stack(np.broadcast_arrays(P[:, None, 0], P[:, None, 1], z[None]), -1), -1, 0)) < 0; return z[np.argmax(f, 1)]
    def bead(o, r, W, patch, sc=(1, 1, 1)): B = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); f = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]); parts.append((o + B * r * sc, f, B, puv(patch, .5 + B[:, 0] * .4, .5 - B[:, 1] * .4), np.tile(W, (6, 1))))
    if s.name == 'guest_4' and not far:                                                        # pearls, ear drops, stole
        P = np.array(PEARLS, float); P = np.stack([(P[:, 0] - s.cx[0]) * mp, s.R_(P[:, 1])], 1); Z = frontz(P) + .003; th = np.linspace(.62, 2 * np.pi - .62, 9)[1:-1] - 0; bk = np.stack([np.sin(th) * .066, P[0, 1] + .010 * (1 - np.cos(th - np.pi)) * 0 + .012, .052 - np.cos(th) * -.066], 1); L = np.r_[np.c_[P, Z], bk]; L = np.r_[L, L[:1]]
        for i in range(9, len(L) - 1):
            for _ in range(40):
                if s.dress(L[i][None])[0] > .002: break
                L[i] += (L[i] - [0, L[i][1] - .004, .045]) * .03
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; L = np.stack([g1(np.interp(np.linspace(0, l[-1], 200, endpoint=False), l, L[:, i]), 5, mode='wrap') for i in range(3)], 1)
        for q in L:
            for _ in range(40):
                if s.dress(q[None])[0] > .003: break
                q += (q - [0, q[1] - .003, .045]) * .02
        L = np.r_[L, L[:1]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; n = min(50, int(l[-1] / .0112)) if near else 26
        for q in np.linspace(0, l[-1], n, endpoint=False): bead(np.array([np.interp(q, l, L[:, i]) for i in range(3)]), .0058 if near else .0085, bone('Chest'), 'pearl')
        for S in (1, -1): q = headV[(np.abs(headV[:, 1] - 1.468) < .012) & (headV[:, 0] * S > 0)]; o = q[np.argmax(q[:, 0] * S)]; bead(np.array([o[0] + .002 * S, 1.460, o[2]]), .006, bone('Head'), 'pearl')
    if s.name == 'guest_4': stole(s, suf, lambda *a: add(*a, to=late))
    if s.name == 'guest_6' and not far: b = np.array([(233 - s.cx[0]) * mp, s.R_(273)]); o = np.r_[b, frontz(b[None]) + .003]; n = 10 if near else 6; a = np.arange(n) / n * 2 * np.pi; V, F = grid([o + np.stack([np.cos(a) * r, np.sin(a) * r * 1.05, 0 * a + z], 1) for r, z in ((.021, -.008), (.021, .002), (.013, .008), (.001, .010))], True); add(V, orient(V, F, lambda c: c - o + [0, 0, .004]), puv('gem', .5 + (V[:, 0] - o[0]) / .044, .5 - (V[:, 1] - o[1]) / .046), follow(V))
    shoes(s, suf, add); off, out = 0, [[], [], [], [], []]
    def join(ps, off):
        o = [[], [], [], [], []]
        for V, F, N, UV, W in ps:
            for l, x in zip(o, (V, F + off, N, UV, W)): l.append(x)
            off += len(V)
        return [np.concatenate(x) for x in o], off
    (V, F, N, UV, W), off = join(parts, 0); V, N = s.down(V, N, W)
    if late: o, _ = join(late, off); V, F, N, UV, W = (np.concatenate(x) for x in zip((V, F, N, UV, W), o))
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; return V, F, N, UV, W

def hairuv(s, V, A): y0, y1 = s.p['nape'] - .012, s.p['h'] + .012; r = np.hypot(V[:, 0], V[:, 2] - s.hc); v = np.arctan2(V[:, 1] - s.hy, r); return puv('hair', A / 1.04 + .01, .5 - v / np.pi * .98)

def stole(s, suf, add):
    """a long strip: across the small of the back, over the crook of both arms, both ends hanging. Built in the rest pose"""
    near, far = suf == '', suf == '_far'; J = s.J; el, gr = J[13], J[14]; b = lambda n: np.eye(15)[BI[n]]; y0 = s.R_(281)
    P = np.array([(0, y0, -.082), (.055, y0 + .003, -.081), (.105, y0 + .013, -.074), (.150, y0 + .030, -.066), (.190, y0 + .046, -.066), (.228, y0 + .052, -.058), (.262, y0 + .050, -.030), (.272, y0 + .044, .008), (.262, y0 + .036, .040), (.236, y0 + .026, .062), (.206, y0 + .018, .070)]); hh = np.array([.046, .046, .044, .040, .034, .030, .028, .028, .028, .028, .026]); P = np.r_[P[:0:-1] * [-1, 1, 1], P]; hh = np.r_[hh[:0:-1], hh]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = {'': 33, '_mid': 15, '_far': 9}[suf]; q = np.linspace(0, l[-1], n)
    C = np.stack([g1(np.interp(np.linspace(0, l[-1], 200), l, P[:, i]), 5, mode='nearest') for i in range(3)], 1); C = np.stack([np.interp(q, np.linspace(0, l[-1], 200), C[:, i]) for i in range(3)], 1); H = np.interp(q, l, hh); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); up = np.array([0, 1., 0]); O = np.cross(T, up); O /= np.linalg.norm(O, axis=1, keepdims=True); O = O * np.sign((O * (C - [0, 0, .02])).sum(1))[:, None]
    m = {'': 10, '_mid': 5, '_far': 3}[suf]; v = np.linspace(1, -1, m); out_ = [C + up * (H * k)[:, None] + O * ((.011 * (1 - k * k) + (.0065 * np.cos(k * 8.5 + 1.2 * np.sin(q * 7)) if near else 0 * q)))[:, None] for k in v]; back = [C + up * (H * k * .9)[:, None] - O * .006 for k in ((-.7, .7) if not far else ())]; rows = np.array(out_ + back); rows = np.array([r for r in rows]); V, F = grid(list(rows), False)
    if back: k = len(rows); F = np.r_[F, [t for i in range(n - 1) for t in (((k - 1) * n + i, (k - 1) * n + i + 1, i + 1), ((k - 1) * n + i, i + 1, i))]]
    F = F if (normals(V, F)[1][:2 * (n - 1)] * np.repeat(O[:-1], 2, 0)).sum() > 0 else F[:, ::-1]
    side = np.abs(V[:, 0]); fa = sm(.10, .20, side); W = np.zeros((len(V), 15)); lw = sm(.17, .0, side); W[:, 0] = (1 - fa) * .5; W[:, 1] = (1 - fa) * .5
    for S, n_ in ((1, 'R'), (-1, 'L')): k = V[:, 0] * S > 0; W[k, BI['Forearm.' + n_]] = fa[k] * .62; W[k, BI['UpperArm.' + n_]] = fa[k] * .38
    add(V, F, puv('stole', np.repeat(np.linspace(.03, .97, len(rows)), n), np.tile((q * 4.2) % 2, len(rows)) * 0 + np.tile(np.abs((q / .42) % 2 - 1), len(rows))), W)
    nu, nv = {'': (11, 9), '_mid': (6, 4), '_far': (3, 3)}[suf]
    for S, n_ in ((1, 'R'), (-1, 'L')):
        top = np.array([.206 * S, y0 + .022, .070]); rows = []; ln = .395 if S > 0 else .375
        for i, k in enumerate(np.linspace(0, 1, nv)):
            w = .022 + .060 * sm(0, .75, k); g = np.linspace(-1, 1, nu); mid = np.array([(.206 + .006 * k) * S, y0 + .040 - ln * k, .074 + .070 * sm(0, .30, k) + .012 * k]); wd = np.array([.84 * S, 0, -.54]); nm = np.array([.54 * S, 0, .84]); wave = np.cos(g * 8.2 + S + .6 * k) * (.006 + .011 * k) * (near or suf == '_mid'); rows.append(mid + g[:, None] * w * wd + (wave - .012 * g ** 2)[:, None] * nm + np.array([0, -.010, 0]) * (np.cos(g * 3) * k)[:, None])
        V, F = grid(rows); F = orient(V, F, [.4 * S, 0, 1]); k = np.repeat(np.linspace(0, 1, nv), nu); W = np.zeros((len(V), 15)); W[:, BI['Forearm.' + n_]] = 1 - .55 * k; W[:, 0] = .25 * k; W[:, BI['Thigh.' + n_]] = .30 * k; add(V, F, puv('stole', np.tile(np.linspace(.02, .98, nu), nv), .02 + .96 * k), W)

def shoes(s, suf, add):
    """court shoes on a heel; guest_4 has a strap. One surface for foot and stocking, the shoe a little bigger on top of it"""
    near, far = suf == '', suf == '_far'; J = s.J; k4 = s.name == 'guest_4'; hl = .040 if k4 else .050; b = lambda n, m: np.tile(np.eye(15)[BI[n]], (m, 1))
    #       z,   half width, underside, top of the foot, edge of the shoe (height)
    L = np.array([(-.074, .012, hl + .004, hl + .050, hl + .052), (-.068, .021, hl, hl + .060, hl + .054), (-.050, .028, hl - .002, hl + .075, hl + .046), (-.022, .029, hl - .008, hl + .078, hl + .030), (.012, .029, hl * .62, hl + .062, hl * .62 + .034), (.045, .034, hl * .26, hl + .034, hl * .26 + .031), (.078, .039, .006, hl + .010, .038), (.100, .040, .003, .046, .047), (.125, .037, .003, .040, .042), (.148, .029, .003, .034, .036), (.164, .018, .004, .027, .029), (.172, .006, .006, .018, .019)])
    L = L if near else L[[0, 2, 4, 6, 8, 10, 11]] if suf == '_mid' else L[[0, 3, 7, 11]]; m = {'': 11, '_mid': 7, '_far': 5}[suf]; a = np.linspace(-.12, np.pi + .12, m)
    for S, n in ((1, 'R'), (-1, 'L')):
        f = J[BI['Foot.' + n]]; cx = lambda z: abs(f[0]) + .12 * max(z, 0); rows, skin = [], []
        for z, w, u, top, ed in L:
            ca, sa = np.cos(a), np.sin(a); hh = top - u; y = u + hh * np.clip(sa * 1.0, 0, 1) ** .75; x = np.sign(ca) * np.abs(ca) ** .75 * w; y = np.where(sa < 0, u, y); skin.append(np.stack([S * (cx(z) + x * (.93 if z < .07 else .8)), np.maximum(y - .002 - .006 * (z > .07), .012), np.full(m, z * 1.0 + (0.003 if z < 0 else -.004))], 1)); ys = np.minimum(y, ed); q = np.stack([S * (cx(z) + x), ys, np.full(m, z)], 1); rows.append(q)
        h_ = (m + 1) // 2
        for q in (0, 1):
            st = []
            for z, w, u, top, ed in L: e = np.arcsin(np.clip((ed - u) / (top - u), 0, 1) ** (1 / .75)) if ed < top else np.pi / 2; g = np.linspace(-.12, e, h_); ca = np.cos(g) * (1 if q == 0 else -1); st.append(np.stack([S * (cx(z) + np.sign(ca) * np.abs(ca) ** .75 * w), u + (top - u) * np.clip(np.sin(g), 0, 1) ** .75, np.full(h_, z)], 1))
            if not far: st = [np.r_[r, [r[-1] + [-S * (.004 if q == 0 else -.004) * o, -.003 * o, 0]]] for r, o in zip(st, L[:, 4] < L[:, 3])]
            V, F = grid(st); F = orient(V, F, lambda c: (c - np.stack([S * np.array([cx(z) for z in c[:, 2]]), 0 * c[:, 0] + .02, c[:, 2]], 1))); n_ = len(st[0]); add(V, F, puv('shoe', (V[:, 2] + .076) / .25, np.tile(np.linspace(.04, .5, n_) if q == 0 else np.linspace(.96, .5, n_), len(L))), b('Foot.' + n, len(V)))
        if not far: Vs, Fs = grid(skin); c = Vs[Fs].mean(1); Fs = Fs[(c[:, 2] < .092) & (c[:, 2] > -.012)]; Fs = orient(Vs, Fs, [0, 1, 0]); add(Vs, Fs, puv('skin', np.tile(np.linspace(.2, .8, m), len(L)), np.full(len(Vs), .8)), b('Foot.' + n, len(Vs)))
        r_ = rows[0]; Vc = np.r_[r_, [r_.mean(0)]]; Fc = orient(Vc, np.array([(i, (i + 1) % m, m) for i in range(m)]), [0, 0, -1]); add(Vc, Fc, puv('shoe', np.full(m + 1, .02), np.linspace(.04, .96, m + 1)), b('Foot.' + n, m + 1))
        # sole, then the heel
        zs = L[:, 0]; lo_ = np.array([[S * (cx(z) + q * (w + .001)), u - .004 if u > .006 else .0002, z] for q in (1, -1) for z, w, u, *_ in L]); hi_ = lo_ + [0, .0045, 0]; k = len(L); loop = list(range(k)) + list(range(2 * k - 1, k - 1, -1)); V, F = grid([hi_[loop], lo_[loop]], True); F = orient(V, F, lambda c: c - V.mean(0)); add(V, F, puv('sole', np.tile(np.linspace(0, 1, 2 * k), 2), np.repeat([.1, .9], 2 * k)), b('Foot.' + n, len(V))); V, F = grid([lo_[:k], lo_[k:]]); add(V, orient(V, F, [0, -1, 0]), puv('sole', np.tile(np.linspace(0, 1, k), 2), np.full(2 * k, .9)), b('Foot.' + n, 2 * k))
        t = np.arange(8 if near else 5) / (8 if near else 5) * 2 * np.pi; ring = lambda y, w, z0, z1: np.stack([S * cx(0) + np.cos(t) * w, 0 * t + y, (z0 + z1) / 2 + np.sin(t) * (z1 - z0) / 2], 1); V, F = grid([ring(hl + .004, .024, -.070, -.018), ring(hl * .6, .017 if k4 else .014, -.068, -.034 if k4 else -.042), ring(.0002, .017 if k4 else .011, -.066, -.036 if k4 else -.046)], True); F = orient(V, F, lambda c: c - [S * cx(0), c[0, 1], -.05]); add(V, F, puv('shoe', np.full(len(V), .10), np.tile(np.linspace(.1, .4, len(t)), 3)), b('Foot.' + n, len(V)))
        if k4 and near:                                                                       # strap over the instep and its button
            z, w, u, top, ed = [np.interp(.022, L[:, 0], L[:, i]) for i in range(5)]; g = np.linspace(.12, np.pi - .12, 9); arc = lambda dz, o: np.stack([S * (cx(z) + np.sign(np.cos(g)) * np.abs(np.cos(g)) ** .75 * (w + o)), u + (top - u + o) * np.sin(g) ** .75, 0 * g + z + dz], 1); V, F = grid([arc(-.006, 0), arc(-.005, .003), arc(.005, .003), arc(.006, 0)]); add(V, orient(V, F, [0, 1, 0]), puv('shoe', np.full(len(V), .16), np.tile(np.linspace(.2, .8, 9), 4)), b('Foot.' + n, len(V)))
        # ankle and calf, up under the skirt
        an = np.arange(12 if near else 7 if not far else 4) / (12 if near else 7 if not far else 4) * 2 * np.pi; sj = J[BI['Shin.' + n]]; top = s.hem + .06; R = [(hl + .030, .026, .036, -.026), (hl + .062, .0265, .034, -.030), (hl + .095, .028, .033, -.028), (top, .040, .046, -.026)]; R = R if not far else R[::3]; V, F = grid([np.stack([S * np.interp(y, [f[1], sj[1]], [abs(f[0]), abs(sj[0])]) + np.sin(an) * rx, 0 * an + y, zc + np.cos(an) * rz + .004], 1) for y, rx, rz, zc in R], True); k = sm(.07, .15, V[:, 1])[:, None]; add(V, orient(V, F, lambda c: (c - [S * abs(f[0]), 0, -.026]) * [1, 0, 1]), puv('skin', .5 + .3 * np.tile(np.sin(an), len(R)), (V[:, 1] / top)), b('Foot.' + n, len(V)) * (1 - k) + b('Shin.' + n, len(V)) * k)

# ---------- the picture
def raster(P2, F, val, w, h):
    O = np.zeros((h, w, val.shape[1])); Z = np.zeros((h, w), bool)
    for f in F:
        a = P2[f]; x0, y0 = np.maximum(np.floor(a.min(0)).astype(int), 0); x1, y1 = np.ceil(a.max(0)).astype(int); x1, y1 = min(x1, w - 1), min(y1, h - 1); d = (a[1, 0] - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (a[1, 1] - a[0, 1])
        if x1 < x0 or y1 < y0 or abs(d) < 1e-9: continue
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]; b1 = ((xx - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (yy - a[0, 1])) / d; b2 = ((a[1, 0] - a[0, 0]) * (yy - a[0, 1]) - (xx - a[0, 0]) * (a[1, 1] - a[0, 1])) / d; b0 = 1 - b1 - b2; ok = (b0 > -.02) & (b1 > -.02) & (b2 > -.02); O[y0:y1 + 1, x0:x1 + 1][ok] = (b0[..., None] * val[f[0]] + b1[..., None] * val[f[1]] + b2[..., None] * val[f[2]])[ok]; Z[y0:y1 + 1, x0:x1 + 1] |= ok
    return Z, O
samp = lambda C, u, v: cv2.remap(C.astype(np.float32), np.float32(u), np.float32(v), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def width(m, r):
    q = m[r]; a = b = 192
    if not q[192]: return 0, 0
    while a > 0 and q[a - 1]: a -= 1
    while b < 383 and q[b + 1]: b += 1
    return 192 - a, b - 192
def measure(s, living):
    """on the living picture: where hair and face are"""
    s.hc = .070 if s.name == 'guest_4' else .030; s.hy = 1.545 if s.name == 'guest_4' else 1.565; s.yup = (s.p['up'] - s.fy[1]) / s.fy[0]; yy, xx = np.mgrid[0:434, 0:384]; H = living[:434, 768:]; hw = np.interp(yy, *np.array(s.p['hairw'], float).T); cx = s.fx[1] - 768; rg = H[..., 0] - H[..., 2]; bright = H.mean(-1)
    if s.name == 'guest_4': hair = (rg < 34) & (s.fdpx() < -3) & (np.abs(xx - cx) < hw - 5) & (yy < 206)
    else: hair = (H[..., 0] > 1.55 * H[..., 2]) & (bright < 150) & (bright > 24) & (s.fdpx() < -3) & (np.abs(xx - cx) < hw - 6) & (yy < 256) & ~((np.abs(yy - 236) < 28) & (np.abs(np.abs(xx - cx) - 64) < 9))
    s.hm = cv2.erode(cv2.morphologyEx(hair.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), np.ones((3, 3), np.uint8)) > 0
    B = living[:, 384:768]; yb, xb = np.mgrid[0:768, 0:384]; rows = [np.array(width(s.mb, r)).mean() for r in range(768)]; lo = dict(guest_4=110, guest_6=117)[s.name]; hb = (np.abs(xb - s.cx[1]) < np.array(rows)[:, None] - 4) & (yb > 27) & (yb < lo); s.hmb = hb & (B[..., 0] - B[..., 2] < (45 if s.name == 'guest_4' else 200)); s.hwb = np.array(rows)
    d = s.fdpx(); fr = np.arange(434); s.fr = fr; f = np.array(s.p['face'], float); w = []
    for r in fr: q = d[r] > 0; q[:int(cx) - 110] = False; q[int(cx) + 110:] = False; i = np.flatnonzero(q); w.append(min(cx - i[0], i[-1] - cx) if len(i) else 0)
    w = np.array(w); lo_ = dict(guest_4=(205, 64), guest_6=(262, 48))[s.name]; w = np.where(fr > lo_[0], np.interp(fr, [lo_[0], 250, 282], [lo_[1], 56 if s.name == 'guest_4' else 50, 40]), w); s.fw = g1(np.where(fr < 100, 20, w), 3)
Lady.fdpx = lambda s: poly([(x - 768, y) for x, y in s.p['face']], 384, 434)

def paint(s, src, glow=None):
    O = src.astype(np.float32); C = O.copy(); mp, p = s.mp, s.p; yy, xx = np.mgrid[0:768, 0:384]; living = glow is None; cl = [None, None]
    # ---- drawings: nearest clean cloth or skin beyond the outline, back toned to the front
    for k, m in enumerate((s.m, s.mb)):
        D = C[:, 384 * k:384 * k + 384]; cx = s.cx[k]; X = np.abs(xx - cx) * mp; Y = s.R_(yy + 0.); w = np.interp(Y, s.ys, s.hw); t, u = s.armloc(X, Y); c, r, _ = s.rad(t); onarm = (np.abs(u - c) < r * .86) & (t > .06); lm = np.interp(yy, *np.array(p['lim'][k], float).T) * mp; trunk = (X < np.minimum(w * .93, lm * .92)) & (yy < p['hemrow'] - 5) & (yy > 118); ok = (onarm & (t < s.Lw) | trunk | (yy < 262)) & m; ok = cv2.erode(ok.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; legs = yy > p['hemrow'] - 5
        i = edt(~ok, return_indices=True)[1]; z = ~ok & (yy > 150) & (t < s.Lw - .03) & (edt(~ok) < 45); D[z] = D[i[0], i[1]][z]; cl[k] = (D, X, Y, t, onarm, trunk)
        z = legs & (yy < p['hemrow'] + 20); D[z] = D[np.full_like(yy, p['hemrow'] - 8), xx][z]
    for k, m in enumerate((s.m, s.mb)):        # wall beside the neck -> skin
        D = cl[k][0]; r0 = dict(guest_4=(122, 121), guest_6=(124, 126))[s.name][k]; ok = (cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0) & (yy > r0); i = edt(~ok, return_indices=True)[1]; z = ~ok & (yy > 100 if k == 0 else yy > 105) & (yy < 185) & (np.abs(xx - s.cx[k]) < 125) & ((yy > r0) | (np.abs(xx - s.cx[k]) > 30)); D[z] = D[i[0], i[1]][z]
    if s.name == 'guest_4': M = np.zeros((768, 384), np.uint8); L_ = np.round(np.array(PEARLS)).astype(np.int32); [cv2.polylines(M, [L_ + [0, o]], False, 1, 5) for o in (0, -4, 2)]; F_ = C[:, :384]; F_[:] = cv2.inpaint(np.clip(F_, 0, 255).astype(np.uint8), M, 4, cv2.INPAINT_TELEA) * (M[..., None] > 0) + F_ * (M[..., None] == 0)
    for sl in ((0, 1) if s.name == 'guest_6' else (0,)):      # sleeves and bare arms: the same tone in front and behind, flat towards the outline
        zs = [on & ((t > s.T + .02) & (t < s.Lw - .03) if sl else (t > .08) & (t < s.T - .03)) for D, X, Y, t, on, _ in cl]; md = [np.median(D[z], 0) for (D, *_), z in zip(cl, zs)]; tn = md[0] if sl else (md[0] + md[1]) / 2
        for (D, X, Y, t, on, tr), m_ in zip(cl, md):
            z = (X > np.interp(Y, s.ys, s.hw) + .006) & (t > -.02); w_ = z * (sm(s.T - .005, s.T + .008, t) * sm(s.Lw + .02, s.Lw - .05, t) if sl else sm(.03, .10, t) * sm(s.T + .010, s.T - .005, t)); w_ = w_ * (sm(-.002, .014, X - np.interp(Y, s.ys, s.hw)) if not sl else 1); w_ = cv2.GaussianBlur(np.float32(w_), (0, 0), 1.2)[..., None]; cc, rr, _ = s.rad(t); fl = (.55 + .40 * sm(.25, .8, np.abs(s.armloc(X, Y)[1] - cc) / rr))[..., None]; D[:] = D * (1 - w_) + w_ * ((D * tn / m_) * (1 - fl) + fl * tn * (1 + .02 * noise(61, 1.5, D.shape[:2]))[..., None])
    if 0:          # bare arms: the back a little darker in the drawing
        md = [np.median(D[onarm & (t > s.T + .05) & (t < s.Lw - .06)], 0) for D, X, Y, t, onarm, _ in cl]; a = (cl[1][4] | (np.abs(cl[1][3] - .3) < .25) & (cl[1][1] > np.interp(cl[1][2], s.ys, s.hw) + .01)) & (cl[1][3] > s.T + .01) & (cl[1][3] < s.Lw + .15); g = md[0] / np.maximum(md[1], 1); D = cl[1][0]; D[a] = (D * (1 + (g - 1) * .75))[a]
    # skirt: same tone in front and behind
    sk = [np.median(D[tr & (yy > 330) & (yy < 590)], 0) for D, *_, tr in cl]; g = cv2.GaussianBlur(np.float32(yy > 300), (0, 0), 12)[..., None]; cl[1][0][:] = cl[1][0] * (1 + (sk[0] / sk[1] - 1) * .8 * g); tone = sk[0]
    for D, X, Y, *_ in cl:                     # skirt shading evens out towards the side seam
        l = D.mean(-1); lo = gf(l, (30, 9)); D *= (1 + (np.clip(tone.mean() / lo, .6, 1.8) - 1) * .85 * sm(*((.30, .72) if D is cl[0][0] or s.name == 'guest_4' else (-.25, .30)), X / np.interp(Y, s.ys, s.hw)) * g[..., 0])[..., None]
    lift = 1 + .10 * g if s.name == 'guest_4' else 1 + .14 * g
    for D, *_ in cl: b = cv2.GaussianBlur(D, (0, 0), 1.4); D[:] = np.where(yy[..., None] > 128, D * lift + .55 * (D - b), D)
    # close-up of the breast into the front drawing, so the two meet
    y_ = s.R_(yy + 0.); xm = (xx - s.cx[0]) * mp; cu = samp(C, np.polyval(s.fx, xm), np.polyval(s.fy, y_)); a = (sm(s.yup - .012, s.yup + .035, y_) * sm(.172, .148, np.abs(xm)) * sm(s.R_(112), s.R_(120), y_))[..., None]; F_ = C[:, :384]
    q = (np.abs(xm) < .12) & (np.abs(y_ - s.yup - .01) < .012); gain = np.clip(np.median(F_[q], 0) / np.median(cu[q], 0), .8, 1.25); F_[:] = F_ * (1 - a) + cu * a
    b_ = np.polyval(s.fy, s.yup - .012); rr = np.mgrid[0:434, 768:1152]; ym, xm = (rr[0] - s.fy[1]) / s.fy[0], (rr[1] - s.fx[1]) / s.fx[0]; fl = samp(C, s.cx[0] + xm / mp, s.row(ym)); a = (sm(p['up'] - 34, p['up'] - 2, rr[0]) * 1.)[..., None]; a = np.maximum(a, (sm(.135, .150, np.abs(xm)) * sm(s.R_(112), s.R_(120), ym))[..., None] * (rr[0] > 270)[..., None]); C[:434, 768:] = C[:434, 768:] * (1 - a) + fl * a
    # throat: skin beside the neck instead of the wall
    H = C[:434, 768:]; nx = np.interp((np.arange(434) - s.fy[1]) / s.fy[0], s.nk[:, 0], s.nk[:, 3]) * abs(s.fx[0]) * .84; cx = s.fx[1] - 768; r0, r1 = int(np.polyval(s.fy, s.chin)) - 4, int(np.polyval(s.fy, s.R_(128)))
    for r in range(r0, r1): X_ = np.arange(384); q = np.clip(X_, cx - nx[r], cx + nx[r]); H[r] = H[r][q.astype(int)]
    # ---- hair picture
    V, F, N, uv = s.hairmesh; x, y, w, h = PATCH['hair']; P2 = np.stack([uv[:, 0] * TW - x + 3, uv[:, 1] * TH - y + 3], 1); Z, val = raster(P2, F, np.c_[V, N], w + 6, h + 6); i = edt(~Z, return_indices=True)[1]; val = val[i[0], i[1]]; X, Y, Zz = val[..., 0], val[..., 1], val[..., 2]; pics = [C] if living else [C, glow]
    sick = lambda I: I[..., 1] > (1.06 if s.name == 'guest_4' else 1.0) * I[..., 0]          # the undead picture has green light on some locks
    H = O[:434, 768:]; i = edt(~(s.hm & ~sick(H)), return_indices=True)[1]; Hf = H[i[0], i[1]]; B = O[:, 384:768]; i = edt(~(s.hmb & ~sick(B)), return_indices=True)[1]; Bf = B[i[0], i[1]]; an = np.arctan2(np.abs(X), np.abs(Zz - s.hc)); r = np.polyval(s.fy, Y); hw = np.interp(r, *np.array(p['hairw'], float).T); rho = X * abs(s.fx[0]) / hw; f = samp(Hf, s.fx[1] - 768 + fold(rho, np.where(Zz > s.hc, an, np.pi / 2 + (np.pi / 2 - an)), .9, .30) * hw * .93, np.clip(r, 50, 256)); rb = s.row(Y); hb = np.interp(rb, np.arange(768), s.hwb); b = samp(Bf, s.cx[1] - fold(X / mp / np.maximum(hb, 5), an, .9, .35) * hb * .92, np.clip(rb, 28, dict(guest_4=109, guest_6=116)[s.name]))
    mf, mb = np.median(f.reshape(-1, 3), 0), np.median(b.reshape(-1, 3), 0); b = b * (1 + (mf / mb - 1) * .9); bb = cv2.GaussianBlur(np.float32(b), (0, 0), 1.6); b = b + .7 * (b - bb); a = sm(-.060, .045, Zz - s.hc)[..., None]; R = b * (1 - a) + f * a
    A = np.arctan2(X, Zz - s.hc); sd = np.clip(1.5 * np.sin(np.abs(A)) ** 4, 0, 1); yy2 = np.mgrid[0:h + 6, 0:w + 6][0]; st = noise(31, (.8, 7), (h + 6, w + 6)) * .6 + noise(32, (1.6, 14), (h + 6, w + 6)) * .5; wv = np.arange(w + 6)[None] / 9.; st = cv2.remap(np.float32(st), np.float32(np.mgrid[0:h + 6, 0:w + 6][1]), np.float32(yy2 + 3 * np.sin(wv)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); R = R * (1 + st * (.05 + .11 * sd))[..., None]
    f_ = s.hair(np.stack([X, Y, Zz], -1) + val[..., 3:6] / (np.linalg.norm(val[..., 3:6], axis=-1, keepdims=True) + 1e-9) * .012); occ = np.clip((f_ - .012) / .005, -1, .6); R = R * (1 + .30 * cv2.GaussianBlur(np.float32(occ), (0, 0), 1.5))[..., None]; R *= (.62 + .38 * sm(p['nape'] - .004, p['nape'] + .03, Y))[..., None]
    C[y - 3:y + h + 3, x - 3:x + w + 3] = R
    # ---- small patches
    def put(k, I, im=C): x, y, w, h = PATCH[k]; im[y - 3:y + h + 3, x - 3:x + w + 3] = cv2.copyMakeBorder((np.clip(I, 0, 255) * np.ones((h, w, 3))).astype(np.float32), 3, 3, 3, 3, cv2.BORDER_REPLICATE)
    sz = lambda k: PATCH[k][:1:-1]; r0, c0 = int(np.polyval(s.fy, s.chin + .035)), int(np.polyval(s.fx, .035)); y = np.mgrid[0:40, 0:40][0] / 40
    for im in pics: skn = np.median(im[r0 - 8:r0 + 8, c0 - 8:c0 + 8].reshape(-1, 3), 0); put('skin', skn * (.80 + .16 * y)[..., None] * (1 + .03 * noise(41, 2, (40, 40)))[..., None], im)
    put('dark', tone * (.32 if s.name == 'guest_4' else .55)); y, x = (np.mgrid[0:40, 0:40] - 19.5) / 19.5; r = np.hypot(x, y); base = np.array([226, 214, 196.]) * (1 if living else .72); put('pearl', base * (.80 - .30 * sm(-.3, 1, y) + .42 * np.exp(-((x + .15) ** 2 + (y + .3) ** 2) / .08))[..., None])
    th = np.arctan2(y, x); g = np.array([150, 128, 138.]) * (1 if living else .7) * (.55 + .5 * (np.abs(np.sin(th * 4)) ** .5) * (r > .32) + .9 * np.exp(-(((x + .12) ** 2 + (y + .14) ** 2) / .03)) + .5 * (np.abs(r - .30) < .06))[..., None]; put('gem', g)
    h, w = sz('shoe'); y, x = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]; base = dict(guest_4=np.array([44, 48, 68.]), guest_6=np.array([74, 34, 36.]))[s.name]; g = base * (1 + .05 * noise(2, 1, (h, w)))[..., None]; g = g + (70 * np.exp(-((x - .86) / .05) ** 2 - ((y - .42) / .12) ** 2) + 26 * np.exp(-((x - .1) / .05) ** 2) + 18 * np.exp(-((np.abs(y - .5) - .30) / .06) ** 2))[..., None]
    if not living: q = sm(.2, 1.4, noise(43, 6, (h, w)))[..., None] * .6; g = g * (1 - q) + np.array([62, 52, 38.]) * q
    put('shoe', g); h, w = sz('sole'); put('sole', np.array([34, 28, 27.])); h, w = sz('stole'); y, x = np.mgrid[0:h, 0:w]; base = dict(guest_4=np.array([38, 46, 70.]), guest_6=tone)[s.name] * (1 if living else np.array([.72, .74, .60])); fo = noise(51, (30, 2.6), (h, w)) * .20 + noise(52, (18, 1.), (h, w)) * .10; g = base * (1 + fo + .05 * noise(53, .6, (h, w)))[..., None]; e = np.minimum(np.minimum(x, w - 1 - x), h - 1 - y); g = g * (1 - .35 * ((e > 2) & (e < 4)))[..., None]
    if not living: q = sm(.6, 1.7, noise(54, 7, (h, w)))[..., None] * .7; g = g * (1 - q) + np.array([52, 45, 32.]) * q
    put('stole', g)
    if glow is not None:
        keep = np.zeros((TH, TW), np.float32); keep[int(np.polyval(s.fy, s.V[:, 1].max())):r0 + 30, 768:] = 1; keep[:, :768] = 1; x, y, w, h = PATCH['hair']; keep[434:, 768:] = 0; glow *= keep[..., None]
        x, y, w, h = PATCH['skin']; put('skin', np.median(glow[r0 - 8:r0 + 8, c0 - 8:c0 + 8].reshape(-1, 3), 0), glow)
    return C, glow

if __name__ == '__main__':
    jpg = lambda f: cv2.imdecode(np.frombuffer(crew.git(crew.DIR + 'tex/' + f), np.uint8), 1)[..., ::-1].astype(np.float32); T0 = f'{crew.LIB}/{crew.DIR}'
    for name in sys.argv[1:] or list(G):
        s = Lady(name); old = jpg(name + '_c.jpg'); measure(s, old); wr = lambda f, I, q=88: cv2.imwrite(f'{T0}tex/{name}{f}', np.clip(I, 0, 255).astype(np.uint8)[..., ::-1], [1, q])
        for suf in LOD:
            V, F, N, UV, W = build(s, suf); O = f'{T0}characters/'; crew.save(O + name + suf + '.glb', name + suf, V, F, N, UV, W)
            if not suf: crew.save(O + name + '_zombie.glb', name + '_zombie', V, F, N, UV, W)
            v0 = crew.read(name + suf)[1]; print(name + suf, len(F), 'tris', len(V), 'verts', os.path.getsize(O + name + suf + '.glb') // 1024, 'KB', 'box', V.min(0).round(3), V.max(0).round(3), 'was', v0.min(0).round(3), v0.max(0).round(3), flush=True)
        C, _ = paint(s, old); wr('_c.jpg', C); Ez = cv2.resize(jpg(name + '_zombie_e.jpg'), (TW, TH), interpolation=cv2.INTER_CUBIC); Z, E = paint(s, jpg(name + '_zombie_c.jpg'), Ez); wr('_zombie_c.jpg', Z); wr('_zombie_e.jpg', cv2.resize(np.float32(E), (TW // 3, TH // 3), interpolation=cv2.INTER_AREA), 85)
