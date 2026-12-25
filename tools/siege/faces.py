"""Soldier faces (issue #27): four painted skins, six head shapes and new beards for army_armor, army_cloth, wei_spear, wei_sword.
  AW_PEOPLE=<army-at-the-walls>/tools/people/mh MH_DATA=<makehuman>/makehuman/data python3 tools/siege/faces.py <gear.npz> <out folder> [--tex]
gear.npz comes from AW_PEOPLE/gear.py; needs numpy scipy numba opencv bpy. The earlier files are read from git commit SRC, so it can be run again.
Heads: MakeHuman CC0 base mesh and targets (same commit as SOURCES.json). Skins, hair and beards are painted here. Bodies, armour, bones and clips are untouched.
Written to each file's scene extras, for the game: faceCells[i] = [du, dv] to add to the head UVs (u < headUV[0] * 1, v < headUV[1]) for head shape i; vet[i] = true for the old soldier.
Without that hook every head uses cell 0. Scars, tan and beard styles are guesses (推測)."""
import os, sys, json, struct, subprocess
ME = os.path.dirname(os.path.abspath(__file__)); LIB = os.path.join(ME, '../..'); SRC = '6e7104e8e55c'; DIR = 'styles/three-kingdoms-realistic/'
GEAR, OUT = sys.argv[1:3]; TEXONLY = '--tex' in sys.argv; sys.path.insert(0, os.environ['AW_PEOPLE']); sys.argv = ['faces', GEAR, OUT]
import numpy as np, cv2, build_army as A, rays
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter as gf
b, K, G, m, tex, kit = A.b, A.K, A.G, A.m, A.tex, A.kit
col, mix, sm, noise, fbm = tex.col, tex.mix, tex.sm, tex.noise, tex.fbm

# ---------------------------------------------------------------- sheet layout (1024 x 1024)
S, CW, CH = 1024, 512, 412; CELL = [(0, 0), (512, 0), (0, 412), (512, 412)]; HAND, EYE = (0, 824, 200, 200), (200, 824, 200, 200); V0, V1 = 72 / 512, 484 / 512; POW = .64
def cell_uv(u, v):
    """old cylinder UV (0..1, front widened by the power .72) -> cell 0 of the sheet, front widened more"""
    s = np.sign(u - .5); t = np.clip(np.abs(u - .5) * 2, 0, 1) ** (1 / .72)
    return np.stack([np.clip(.5 + .5 * s * t ** POW, .002, .998) * CW, np.clip((v - V0) / (V1 - V0), .004, .996) * CH], 1)

# ---------------------------------------------------------------- six head shapes, [width, jaw, eye, nose] the game matches on, which skin
old = lambda k: {n.replace('/', '/./', 1): w * k * s for a, s in ((1., 1), (0., -1)) for n, w in m.macro(.6, .4, a).items()}   # towards MakeHuman's old man; the odd path keeps these from replacing the body's own weights
F = lambda d, age=0.: dict(d, **(old(age) if age else {}))
FACES = [
 (F({'cheek/*-cheek-bones-incr': .9, 'cheek/*-cheek-inner-decr': .5, 'chin/chin-width-incr': .5, 'nose/nose-hump-incr': .45, 'head/head-rectangular': .35, 'neck/neck-scale-horiz-incr': .3}), [.50, .55, .50, .60], 1),
 (F({'head/head-round': .9, 'cheek/*-cheek-volume-incr': .7, 'nose/nose-scale-horiz-incr': .8, 'nose/nose-width2-incr': .6, 'eyes/*-eye-scale-decr': .3, 'mouth/mouth-scale-horiz-incr': .5, 'mouth/mouth-lowerlip-volume-incr': .4, 'chin/chin-width-incr': .8, 'neck/neck-scale-horiz-incr': .7}, .12), [.85, .55, .25, .35], 2),
 (F({'head/head-invertedtriangular': .9, 'cheek/*-cheek-volume-decr': .9, 'cheek/*-cheek-bones-incr': .7, 'nose/nose-scale-vert-incr': .5, 'nose/nose-scale-horiz-decr': .4, 'chin/chin-height-incr': .4, 'eyes/*-eye-eyefold-down': .3}), [.15, .25, .45, .80], 0),
 (F({'head/head-square': 1., 'cheek/*-cheek-inner-decr': .9, 'nose/nose-hump-incr': .7, 'nose/nose-scale-vert-incr': .4, 'eyes/*-eye-eyefold-down': .8, 'eyes/*-eye-bag-incr': .8, 'mouth/mouth-angles-down': .15, 'chin/chin-jaw-drop-incr': .2}, .45), [.75, .85, .40, .60], 3),
 (F({'head/head-oval': 1., 'eyes/*-eye-scale-incr': .5, 'nose/nose-scale-vert-decr': .5, 'mouth/mouth-scale-horiz-decr': .3, 'cheek/*-cheek-volume-incr': .35, 'chin/chin-height-decr': .4, 'chin/chin-width-decr': .4}), [.30, .25, .85, .20], 0),
 (F({'head/head-rectangular': 1., 'nose/nose-scale-vert-incr': .8, 'nose/nose-hump-incr': .9, 'nose/nose-scale-depth-incr': .5, 'chin/chin-prominent-incr': .5, 'chin/chin-height-incr': .5, 'eyebrows/eyebrows-trans-down': .6, 'cheek/*-cheek-bones-incr': .5}, .2), [.55, .45, .35, .90], 1),
]
# skins: 0 young and clean, 1 sunburnt with stubble, 2 scarred and weathered, 3 old soldier
SKIN = [dict(age=.0, tan=.05, red=.75, stubble=.12, brow=.85, fold=.6, dirt=.30, scar=0, grey=0, seed=11),
        dict(age=.25, tan=.55, red=1., stubble=.85, brow=1.15, fold=.2, dirt=.55, scar=0, grey=0, seed=23),
        dict(age=.35, tan=.35, red=.9, stubble=.50, brow=1.3, fold=.0, dirt=.75, scar=1, grey=0, seed=37),
        dict(age=1., tan=.45, red=.8, stubble=.45, brow=.9, fold=.1, dirt=.45, scar=0, grey=.45, seed=41)]

# ---------------------------------------------------------------- painting
def geometry():
    """position, lips, ear, eye-bag and shade of the head surface at every pixel of a cell, painted at twice the size"""
    X = m.pose(m.morph(dict(muscle=.66, weight=.44, age=.2, height_m=1.68, face={})))[0]; X = X - [0, X[b.used, 1].min(), 0]
    eyes = [X[np.unique(x)].mean(0) for x in (b.eyeL, b.eyeR)]; d = (b.EC[0] + b.EC[1]) / 2 - (eyes[0] + eyes[1]) / 2; X = X + d; eyes = [e + d for e in eyes]
    i, u, Fh = b.HEAD; T = i[Fh]; ids = np.unique(T); n = b.vnorm(X, T); r = np.random.default_rng(3); k = 256; a = r.random(k) * 6.283; z = np.sqrt(1 - (np.arange(k) + .5) / k); q = np.sqrt(1 - z * z); dirs = np.stack([q * np.cos(a), q * np.sin(a), z], 1)
    big, near = np.ones(len(X)), np.ones(len(X)); big[ids] = rays.ao(X[ids], n[ids], X, T, dirs, .05, .0006); near[ids] = rays.ao(X[ids], n[ids], X, T, dirs, .012, .0004)
    N = len(X); dsp = lambda t: tex.disp(t, N); up, lo = dsp('mouth/mouth-upperlip-volume-incr'), dsp('mouth/mouth-lowerlip-volume-incr')
    At = np.concatenate([X, n, up[:, None], lo[:, None], big[:, None], near[:, None], dsp('ears/*-ear-scale-incr')[:, None], dsp('eyes/*-eye-bag-incr')[:, None]], 1)
    h = tex.head_uv(b.XR, b.HC, b.hy0, b.hy1); W, H = CW * 2, CH * 2
    # triangles that wrap round the back of the head stay on one side
    hu = h[T]; w = np.ptp(hu[:, :, 0], axis=1) > .5; T = T[~w]
    M, ok = tex.raster(cell_uv(h[:, 0], h[:, 1]) * 2, T, At, np.hypot(X[:, 0], X[:, 2]), W, H); M = tex.fill(M, ok); mk = np.maximum(up, lo) > .6; mc = X[mk].mean(0)
    f = X[(np.abs(X[:, 0]) < .004) & (X[:, 1] > mc[1] + .012) & (X[:, 1] < eyes[0][1])]; nt = f[f[:, 2].argmax()]
    return dict(M=M, X=X, eyes=eyes, mc=mc, nt=nt, lipX=X[mk], uv=lambda p: cell_uv(*tex.head_uv(np.atleast_2d(p), 0, b.hy0, b.hy1).T) * 2)

def strokes(g, shape_, P0, P1, val, width, soft=1):
    """hairs drawn one by one, at four times the size"""
    I = np.zeros((shape_[0] * 2, shape_[1] * 2), np.float32); p, q = g['uv'](P0) * 2, g['uv'](P1) * 2
    for a, c, v, w in zip(p, q, val, width):
        if abs(a[0] - c[0]) < 200: cv2.line(I, tuple(int(x * 8) for x in a), tuple(int(x * 8) for x in c), float(v), int(w), cv2.LINE_AA, 3)
    return cv2.resize(I, shape_[::-1], interpolation=cv2.INTER_AREA)

def paint(g, s):
    M = g['M']; h, w = M.shape[:2]; P = M[..., :3]; x, y, z = P[..., 0], P[..., 1], P[..., 2]; ax = np.abs(x); up, lo, big, near, ear, bag = [M[..., k] for k in range(6, 12)]
    e = g['eyes'][0]; ey, ex, ez = e[1], abs(e[0]), e[2]; mc, nt = g['mc'], g['nt']; r = np.random.default_rng(s['seed']); tex.rng = r; age = s['age']; no = lambda sc, k: noise(h, w, sc, s['seed'] * 100 + k); fb = lambda sc: fbm(h, w, sc)
    D = lambda c, q: np.exp(-(((x - c[0]) / q[0]) ** 2 + ((y - c[1]) / q[1]) ** 2 + ((z - c[2]) / q[2]) ** 2)); D2 = lambda c, q: D(c, q) + D([-c[0], c[1], c[2]], q)
    front = sm(-.01, .03, z); H = np.zeros((h, w))
    # skin: layered tones, no flat areas
    C = mix(np.broadcast_to(col(192, 150, 119), (h, w, 3)), col(170, 126, 97), np.clip(.5 + .30 * fb(70) + .14 * fb(18), 0, 1)); C = C * (1 + .018 * no(1.4, 1) + .020 * no(4, 2) + .016 * no(11, 3))[..., None]
    C = mix(C, col(184, 118, 94), np.clip(.10 * sm(.3, 1.6, no(7, 4)), 0, 1) * front)                                                        # broken veins
    red = .60 * D(nt, (.017, .014, .03)) + .62 * D2([.040, nt[1] + .006, nt[2] - .03], (.022, .017, .04)) + .55 * ear + .30 * D([0, mc[1] - .032, mc[2]], (.018, .012, .04)) + .25 * D([0, ey + .055, ez + .02], (.04, .014, .04))
    C = mix(C, col(178, 98, 76), np.clip(red * s['red'] * (.34 + .12 * fb(9)), 0, .6))
    sun = np.clip(.65 * sm(ey - .035, ey + .05, y) + .75 * D(nt, (.016, .03, .03)) + .6 * D2([.045, ey - .025, ez - .005], (.024, .014, .04)) + .35, 0, 1.2) * front * (1 - .55 * sm(mc[1] - .030, mc[1] - .060, y)); C = mix(C, C * col(196, 168, 146), np.clip(s['tan'] * sun, 0, .95))
    C = mix(C, col(120, 76, 54), .30 * (s['tan'] + .4 * age) * sm(1.1, 2.1, no(4.5, 5)) * front)                                                # freckles, sun spots
    # eye sockets, lids
    eyed = np.minimum(np.linalg.norm(P - g['eyes'][0], axis=-1), np.linalg.norm(P - g['eyes'][1], axis=-1)); er = b.ER; dx = ax - ex
    C = mix(C, col(132, 86, 66), np.clip(.34 * D2([ex * .90, ey + .004, ez + .012], (.021, .012, .03)) + (.22 + .30 * age) * np.clip(bag, 0, 1) * sm(ey + .004, ey - .007, y), 0, .7))
    lash = sm(er + .0019, er + .0005, eyed) * sm(ey - .0030, ey + .0008, y); C = mix(C, col(34, 22, 19), .92 * lash); C = mix(C, col(158, 92, 78), .55 * sm(er + .0020, er + .0004, eyed) * (1 - sm(ey - .003, ey + .001, y)))
    crease = np.exp(-((eyed - er - .0052 - .0015 * age) / .0009) ** 2) * sm(ey + .003, ey + .006, y) * sm(.019, .013, np.abs(dx)); C = mix(C, col(116, 70, 54), np.clip(.55 * (s['fold'] + .5 * age) * crease, 0, 1)); H -= .22 * crease
    # lips: thin, dry, close to the skin colour
    yl = mc[1]; lip = np.clip(np.maximum(up, lo), 0, 1); L = sm(.34, .70, lip); lc = mix(np.broadcast_to(col(160, 100, 84), (h, w, 3)), col(134, 78, 66), np.clip(.5 + .35 * no((5, 1.4), 6) + .5 * sm(yl - .001, yl + .003, y), 0, 1)); C = mix(C, lc, (.72 - .25 * age) * L)
    seam = np.exp(-(((y - yl - .0006 * np.cos(x * 220)) / .0012) ** 2)) * sm(.027, .020, ax) * (z > mc[2] - .03); C = mix(C, col(66, 32, 28), .80 * seam); C = mix(C, col(110, 70, 56), .35 * np.exp(-(((y - yl + .013) / .0035) ** 2)) * sm(.022, .008, ax) * (z > mc[2] - .03)); H += .06 * L * no((7, 1.), 7)
    nost = D2([.0075, nt[1] - .0085, nt[2] - .010], (.0042, .0026, .008)); C = mix(C, col(58, 32, 27), np.clip(.95 * nost, 0, .9))
    # lines: faint on the young, deep on the old soldier
    ln = np.zeros((h, w)); wob = .0012 * no((3, 40), 8)
    for k, q in enumerate((.040, .048, .057)): ln += (.10 + .90 * age) * np.exp(-(((y - ey - q - wob - .6 * x * x + .0008 * np.sin(x * 120 + k * 2)) / .0011) ** 2)) * sm(.046, .022, ax) * (.55 + .45 * np.clip(no((6, 26), 9 + k), -1, 1))
    ln += (.25 + .55 * age) * sum(np.exp(-(((ax - q - .06 * (y - ey - .018)) / .0009) ** 2)) for q in (.0055,)) * sm(ey + .008, ey + .014, y) * sm(ey + .030, ey + .022, y) * front
    dd = ax - ex - .021
    for k in (-1.3, -.3, .7): ln += (.10 + .80 * age) * np.exp(-(((y - ey + .001 - k * .0042 - k * .42 * dd) / .0009) ** 2)) * sm(-.001, .003, dd) * sm(.020, .007, dd)
    t = np.clip((nt[1] + .003 - y) / .040, 0, 1); fold = np.exp(-(((ax - .0175 - .0145 * t ** .8) / (.0020 + .0012 * age)) ** 2)) * sm(nt[1] + .005, nt[1] - .002, y) * sm(yl - .014, yl - .002, y) * (z > mc[2] - .04); ln += (.22 + .60 * age) * fold
    ln += .55 * age * np.exp(-(((y - ey + .0135 + 14 * dx ** 2) / .0011) ** 2)) * sm(.018, .008, np.abs(dx)); ln = np.clip(ln, 0, 1); C = mix(C, C * col(158, 116, 98), .85 * ln); H -= .30 * ln
    # hair line, sideburns, brows
    th = np.abs(np.arctan2(x, z - .045)); hl = ey + np.interp(th, [0, .55, .85, 1.02, 1.12, 1.22, 1.42, 1.75, 2.2, np.pi], [.070, .068, .060, .038, .010, -.016, -.018, -.022, -.050, -.058]); hk = sm(-.005, .006, y - hl + .0040 * no((9, 2), 12)) * (1 - np.maximum(sm(.55, .75, ear), sm(.0735, .0765, ax) * sm(.0, .012, z)))
    st = no((16, .9), 13); hc = mix(np.broadcast_to(col(24, 20, 19), (h, w, 3)), col(54, 44, 39), np.clip(.4 + .35 * st, 0, 1)); hc = mix(hc, np.array(col(132, 126, 119)), s['grey'] * sm(.2, 1., no((18, .9), 14)))
    near_ = np.zeros((h, w)); n_ = int(420 * s['brow']); br = np.zeros((h, w), np.float32); Xv = g['X'][b.used & (g['X'][:, 2] > .02)]; tr = cKDTree(Xv[:, :2]); zf = lambda p: Xv[tr.query(p)[1], 2]
    for sx in (1, -1):
        t = r.random(n_) ** .92; bx = .0130 + .0385 * t + r.normal(0, .0007, n_); th_ = .0036 * s['brow'] * np.interp(t, [0, .15, .55, 1], [.75, 1., .80, .22]); o = r.uniform(-1, 1, n_); by = ey + .0155 + np.interp(t, [0, .62, 1], [0, .0056, .0024]) + (.0012 if sx > 0 else 0) + o * th_
        a = np.radians(np.interp(t, [0, .25, .7, 1], [70, 28, 2, -26]) - o * 16 + r.normal(0, 7, n_)); ln_ = r.uniform(.0042, .0075, n_); p0 = np.stack([sx * bx, by], 1); p1 = p0 + np.stack([sx * np.cos(a) * ln_, np.sin(a) * ln_], 1); br += strokes(g, (h, w), np.c_[p0, zf(p0)], np.c_[p1, zf(p1)], r.uniform(.35, .95, n_), r.integers(1, 3, n_))
    br = np.clip(br, 0, 1); C = mix(C, C * col(150, 112, 96), np.clip(gf(br, 5) * .9, 0, .6)); C = mix(C, mix(np.broadcast_to(col(32, 24, 21), (h, w, 3)), col(128, 118, 108), s['grey'] * sm(.4, 1.2, no(1.2, 15))), .90 * br); H += .10 * br
    # stubble: single hairs over a cool shadow
    top = np.interp(th, [0, .22, .45, .75, 1.05, 1.25, 1.5, 3.2], [nt[1] - .010, nt[1] - .011, yl - .001, yl + .003, yl + .024, ey - .014, ey - .03, yl - .05]) + .0025 * no(9, 16); bd = sm(.003, -.010, y - top) * sm(ey - .150, ey - .105, y) * sm(1.62, 1.25, th) * (1 - sm(.12, .45, lip)) * np.interp(th, [0, .5, .9, 1.3], [1, .80, .55, .75])
    C = mix(C, col(108, 88, 78), np.clip(s['stubble'] * .52 * bd * (.8 + .2 * no(16, 17)), 0, 1)); dots = gf(((r.random((h, w)) < .075) * bd).astype(float), (.9, .55)) * 2.6; C = mix(C, mix(np.broadcast_to(col(38, 30, 28), (h, w, 3)), col(150, 144, 138), s['grey'] * sm(.2, .9, no(1., 18))), np.clip(s['stubble'] * dots, 0, .75)); H += .05 * np.clip(dots, 0, 1) * s['stubble']
    if s['scar']:                                                                                                                            # sabre cut from the brow over the cheek, healed; a nick on the chin
        for A_, B_, wd in (([-.049, ey + .030], [-.026, yl + .010], .0013), ([.012, yl - .020], [.021, yl - .031], .0010)):
            A_, B_ = np.array(A_), np.array(B_); v = B_ - A_; q = np.clip(((x - A_[0]) * v[0] + (y - A_[1]) * v[1]) / (v @ v), 0, 1); dist = np.hypot(x - A_[0] - q * v[0] - .0016 * np.sin(q * 7), y - A_[1] - q * v[1]) + .0003 * no(3, 19); f = front * sm(0, .10, q) * sm(1, .88, q) * (1 - .9 * sm(er + .003, er + .001, eyed))
            C = mix(C, col(160, 88, 74), .60 * np.exp(-(dist / (wd * 2.6)) ** 2) * f); C = mix(C, col(222, 178, 154), .85 * np.exp(-(dist / wd) ** 2) * f); H += (.35 * np.exp(-(dist / wd) ** 2) - .25 * np.exp(-((dist - wd * 2) / wd) ** 2)) * f
    C = mix(C, hc, hk); H += hk * .22 * st
    dirt = sm(.45, 2.0, fb(60) + .35 * fb(12)) + .7 * (1 - near) * sm(.3, 1.6, fb(20) + 1); C = mix(C, C * col(158, 130, 104), np.clip(.55 * s['dirt'] * dirt, 0, .7) * (1 - hk))
    C = C * (.58 + .42 * np.clip(big, 0, 1))[..., None] * (mix(np.broadcast_to(col(214, 172, 156), (h, w, 3)), np.ones(3), np.clip(near, 0, 1)))
    # pores and fine creases, mm
    H += .024 * no(1.3, 20) * (1 - hk) + .014 * fb(3.5) - .05 * np.clip(-no(1.7, 21) - 1.1, 0, 1) * (1 + D(nt, (.03, .03, .05))) + (.012 + .020 * age) * no((3, 4), 22)
    f = lambda I: cv2.resize(I.astype(np.float32), (CW, CH), interpolation=cv2.INTER_AREA); N = tex.nrm(gf(H, .6), .20); N = f(N); return f(np.clip(C, 0, 1)), N / np.linalg.norm(N, axis=-1, keepdims=True)

def hair():
    """beard cards, 512 x 256: root at the top, tips below, both ends of a card thin out. Left half chin and cheeks, right half moustache"""
    r = np.random.default_rng(27); W, H = 512, 256; k = 4; a = np.zeros((H * k, W * k), np.float32); c = np.zeros_like(a)
    def tuft(x0, span, n, lo, hi, bend, edge, ragged):
        for i in range(n):
            q = r.random(); x = (x0 + q * span) * k; dens = min(1, min(q, 1 - q) / edge); L = r.uniform(lo, hi) * (.45 + .55 * dens) * H * k; s0 = r.uniform(0, ragged + .15 * (1 - dens)) * H * k; bx = r.normal(0, bend) * k + (q - .5) * -bend * k; v = float(r.uniform(.15, 1)); ph = r.uniform(0, 6)
            p = np.array([(x + bx * t ** 1.5 + 2.2 * k * np.sin(t * 4 + ph) * t, s0 + (L - s0) * t) for t in np.linspace(0, 1, 12)])
            for j in range(11): wd = max(1, int(round((2.1 - 1.7 * j / 10) * k * .62))); cv2.line(a, tuple(int(z * 8) for z in p[j]), tuple(int(z * 8) for z in p[j + 1]), 1., wd, cv2.LINE_AA, 3); cv2.line(c, tuple(int(z * 8) for z in p[j]), tuple(int(z * 8) for z in p[j + 1]), v, wd, cv2.LINE_AA, 3)
    tuft(8, 240, 270, .45, 1., 12, .16, .22); tuft(264, 240, 125, .55, 1., 14, .22, .25); f = lambda I: cv2.resize(I, (W, H), interpolation=cv2.INTER_AREA); al, cc = f(a), f(c); sh = cc / np.maximum(al, .05); sh = np.where(al > .05, sh, gf(cc, 6) / np.maximum(gf(al, 6), .05)); rgb = mix(np.broadcast_to(col(26, 20, 18), (H, W, 3)), col(80, 62, 52), np.clip(sh, 0, 1) ** 1.3)
    return np.dstack([rgb[..., ::-1], np.clip(al * 1.25, 0, 1)])

def textures():
    os.makedirs(OUT + '/tex', exist_ok=True); g = geometry(); C = np.full((S, S, 3), .5); N = np.zeros((S, S, 3)); N[..., 2] = 1
    for s, (x, y) in zip(SKIN, CELL): C[y:y + CH, x:x + CW], N[y:y + CH, x:x + CW] = paint(g, s)
    rd = lambda f: cv2.imdecode(np.frombuffer(blob(DIR + 'tex/' + f), np.uint8), 1)[..., ::-1] / 255.
    for src, I in (('skin_base.jpg', C), ('skin_normal.jpg', N)):
        J = rd(src)
        for (x, y, w, h), sx in ((HAND, 0), (EYE, 256)): q = cv2.resize(J[1024:1280, sx:sx + 256], (w, h), interpolation=cv2.INTER_AREA); I[y:y + h, x:x + w] = q if I is C else q * 2 - 1
    w8 = lambda f, I, q: cv2.imwrite(f'{OUT}/tex/{f}', (np.clip(I, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q]); w8('army_face_base.jpg', C, 88); w8('army_face_normal.jpg', N * .5 + .5, 80)
    cv2.imwrite(OUT + '/tex/army_beard.png', (hair() * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])

# ---------------------------------------------------------------- beards: a few curved cards of hair lying on the skin
def beards(X, style, _):
    if style not in G.BEARDS: return []
    ey = X[np.unique(b.eyeL)].mean(0)[1]; T = b.BT[(b.W[b.BT][:, :, 2].min(1) > .9) & (X[b.BT][:, :, 1].max(1) < ey - .005)]; M = type('M', (), dict(vertices=X, faces=T)); n = len(X)
    mp = X[np.maximum(tex.disp('mouth/mouth-lowerlip-volume-incr', n), tex.disp('mouth/mouth-upperlip-volume-incr', n)) > .6]; mc = mp.mean(0); y1, y0 = mp[:, 1].max(), mp[:, 1].min(); cz = mc[2] - .075; out = []
    def surf(t, y):
        o, d = np.array([0, y, cz]), np.array([np.sin(t), 0, np.cos(t)]); q = rays.hits(M, [o], [d])[0]; return (q[np.linalg.norm(q - o, axis=1).argmax()] if len(q) else o + d * .05), d
    def card(th, y, L, u, side=0., lift=.0008, puff=.003, rows=4, fwd=0., layer=0):
        """th, y: where the roots sit; L: hair length; side: how far the hair leans outward; puff: how far it stands off the skin"""
        c = len(th); V, N = np.zeros((rows, c, 3)), np.zeros((rows, c, 3)); L = np.broadcast_to(L, c); y = np.broadcast_to(y, c)
        for j in range(c):
            edge = min(1, 4 * min(j, c - 1 - j) / (c - 1) + .25)
            for i in range(rows):
                s = i / (rows - 1); tj, yj = th[j] + side * L[j] * s / .06, y[j] - L[j] * s * (1 - .3 * abs(side)); q, d = surf(tj, max(yj, y0 - .030)); over = max(0, y0 - .030 - yj)   # past the chin the hair hangs free
                V[i, j] = q + d * (lift + edge * puff * np.sin(min(s * 1.9, 1.57)) - .0010 * s * s) + [0, -over, 0] + d * fwd * s - d * over * .22; N[i, j] = d + [0, .35 * (1 - s) - .1, 0]
        g = np.arange(rows * c).reshape(rows, c); a, b_, c_, d_ = g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]; Fc = np.concatenate([np.stack([a, d_, c_], -1).reshape(-1, 3), np.stack([a, c_, b_], -1).reshape(-1, 3)]); N = N.reshape(-1, 3); N /= np.linalg.norm(N, axis=1, keepdims=True)
        V = V.reshape(-1, 3); q = (np.cross(V[Fc[:, 1]] - V[Fc[:, 0]], V[Fc[:, 2]] - V[Fc[:, 0]]) * N[Fc].sum(1)).sum(1) < 0; Fc[q] = Fc[q][:, ::-1]
        out.append((layer, V, N, np.stack(np.meshgrid(np.linspace(*u, c), np.linspace(.02, .98, rows)), -1).reshape(-1, 2), Fc))
    chin, lip = (.02, .48), (.52, .98)
    for sx in (1, -1):
        for k in (0, 1): t = np.linspace(.0, .50, 7); card(sx * t, np.interp(t, [0, .2, .5], [y1 + .0085, y1 + .0080, y1 - .0005]) - .0022 * k, np.interp(t, [0, .25, .5], [.0085, .0100, .0170]), lip[::1 if (sx > 0) ^ (k > 0) else -1], side=sx * .32, puff=.0022 + .0008 * k, rows=3, layer=k)
    if style != 'mustache':
        L = dict(goatee=.024, full=.030, long=.080)[style]; w = .36 if style == 'goatee' else .64
        for k in range(3): t = np.linspace(-w, w, 9) * (1 - .12 * k); card(t, y0 - .0055 - .0075 * k - .005 * (1 - (t / w) ** 2) * (k == 0), np.maximum(L * np.exp(-(t / .30) ** 2), .020) * (1 - .12 * k), chin[::-1 if k == 1 else 1], side=0., lift=.0022, puff=.0035 + .0010 * k, rows=5, fwd=.004 if style == 'long' else .002, layer=k)
    if style in ('full', 'long'):
        for sx in (1, -1):
            for k in range(5): t = np.linspace(.30, 1.34 - .05 * k, 8); card(sx * t, np.interp(t, [.30, .7, 1.05, 1.30], [y0 + .002, y0 + .014, mc[1] + .022, mc[1] + .052]) - .0095 * k, np.interp(t, [.30, .8, 1.30], [.024, .021, .017]), chin[::1 if (sx > 0) ^ (k % 2 == 1) else -1], lift=.0016, puff=.0020 + .0003 * k, rows=3, layer=k)
    return out
b.beards = beards

# ---------------------------------------------------------------- files
def blob(p): return subprocess.run(['git', '-C', LIB, 'show', f'{SRC}:{p}'], capture_output=True, check=True).stdout
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}; CT = {5126: '<f4', 5123: '<u2', 5121: 'u1', 5125: '<u4'}
class File:
    def __init__(s, name): d = blob(DIR + name + '.glb'); n = struct.unpack('<I', d[12:16])[0]; s.name, s.j, s.bin = name, json.loads(d[20:20 + n]), d[28 + n:]
    def view(s, i): v = s.j['bufferViews'][i]; o = v.get('byteOffset', 0); return s.bin[o:o + v['byteLength']]
    def get(s, i): a = s.j['accessors'][i]; return np.frombuffer(s.view(a['bufferView']), CT[a['componentType']], a['count'] * NC[a['type']], a.get('byteOffset', 0)).reshape(a['count'], -1)
    def add(s, a, ct, ty, tgt=None, norm=False, mm=False):
        a = np.ascontiguousarray(a, CT[ct]); s.j['bufferViews'].append({'buffer': 0, 'raw': a.tobytes(), **({'target': tgt} if tgt else {})}); d = {'bufferView': len(s.j['bufferViews']) - 1, 'componentType': ct, 'count': len(a), 'type': ty, **({'normalized': True} if norm else {})}
        if mm: d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        s.j['accessors'].append(d); return len(s.j['accessors']) - 1
    def sparse(s, d):
        i = np.where(np.linalg.norm(d, axis=1) > G.EPS)[0]; i = i if len(i) else np.array([0]); v = d[i].astype('<f4'); B = s.j['bufferViews']; B += [{'buffer': 0, 'raw': i.astype('<u2').tobytes()}, {'buffer': 0, 'raw': v.tobytes()}]
        s.j['accessors'].append({'componentType': 5126, 'count': len(d), 'type': 'VEC3', 'min': np.minimum(v.min(0), 0).tolist(), 'max': np.maximum(v.max(0), 0).tolist(), 'sparse': {'count': len(i), 'indices': {'bufferView': len(B) - 2, 'componentType': 5123}, 'values': {'bufferView': len(B) - 1}}}); return len(s.j['accessors']) - 1
    def save(s, path):
        """keep only what is still used"""
        j, A_, B_ = s.j, s.j['accessors'], s.j['bufferViews']; am, vm, na, nv, buf = {}, {}, [], [], bytearray()
        def view(i):
            if i not in vm: v = {k: x for k, x in B_[i].items() if k != 'raw'}; d = B_[i].get('raw') or s.view(i); buf.extend(b'\0' * (-len(buf) % 4)); v.update(byteOffset=len(buf), byteLength=len(d)); buf.extend(d); vm[i] = len(nv); nv.append(v)
            return vm[i]
        def acc(i):
            if i not in am:
                a = json.loads(json.dumps(A_[i]))
                if 'bufferView' in a: a['bufferView'] = view(a['bufferView'])
                for k in ('indices', 'values') if 'sparse' in a else (): a['sparse'][k]['bufferView'] = view(a['sparse'][k]['bufferView'])
                am[i] = len(na); na.append(a)
            return am[i]
        for me in j['meshes']:
            for p in me['primitives']:
                p['attributes'] = {k: acc(i) for k, i in p['attributes'].items()}; p['indices'] = acc(p['indices'])
                if 'targets' in p: p['targets'] = [{k: acc(i) for k, i in t.items()} for t in p['targets']]
        for k in j['skins']: k['inverseBindMatrices'] = acc(k['inverseBindMatrices'])
        for a in j.get('animations', []):
            for q in a['samplers']: q['input'], q['output'] = acc(q['input']), acc(q['output'])
        for im in j['images']:
            if 'bufferView' in im: im['bufferView'] = view(im['bufferView'])
        buf.extend(b'\0' * (-len(buf) % 4)); j['accessors'], j['bufferViews'], j['buffers'] = na, nv, [{'byteLength': len(buf)}]; t = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode(); t += b' ' * (-len(t) % 4)
        open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(buf)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)); return len(t) + len(buf) + 28

def assembler(name):
    """the function that builds this soldier with a given face and beard, as the earlier files were built"""
    if name == 'wei_spear': return lambda f, st: G.assemble(f, st)
    if name == 'wei_sword':
        e = kit.KIT[name]; J = K.joints(dict(e['body']), e['fist'], e['relax']); rig = K.Rig(K.Source(e['src']), J); PC = K.extras(e, None, J, rig, b.gz)
        def f_(f, st): b.PC = PC; return b.assemble(K.variant(name, e, f, st))
        return f_
    e, J, rig = A.body(name[5:]); PC = b.PC
    def f_(f, st): b.PC = PC; return A.asm(e, f, st)
    return f_

def normals(P, I): _, k = np.unique(np.round(P, 6), axis=0, return_inverse=True); return b.vnorm(P, I, k.reshape(-1))
def soldier(name):
    f = File(name); j = f.j; asm = assembler(name); ref = asm(G.FACES[0][0], 'none'); var = [asm(x, 'none') for x, _, _ in FACES]; NY = ref['J'][2][1] + (b.NY - b.JR[2][1]); EY = ref['V'][ref['tag'] == 'eye'][:, 1].mean(); fade = lambda y: (b.smooth(NY + G.NECK_LO, NY + G.NECK_HI, y) * (1 - b.smooth(EY + .030, EY + .056, y)))[:, None]   # under the cap or helmet every head is the same size
    skin = np.array([K.is_skin(t) and not t.startswith('hand') for t in ref['tag']]); isEye = ref['tag'] == 'eye'; ring = skin & ~isEye & (np.abs(ref['V'][:, 1] - NY + .01) < .015); off = [(v['V'] - ref['V'])[ring].mean(0) for v in var]   # an older body stands differently: put the neck back in place
    D = [v['V'] - ref['V'] - o for v, o in zip(var, off)]
    pr = next(x for x in j['meshes'] if x['name'] == 'Skin')['primitives'][0]; at = pr['attributes']; P, N0, U = f.get(at['POSITION']).astype(float), f.get(at['NORMAL']).astype(float), f.get(at['TEXCOORD_0']).astype(float); I = f.get(pr['indices']).reshape(-1, 3).astype(int)
    # which part each vertex belongs to, from the earlier atlas
    if name == 'wei_spear': q = U * 2048; R = dict(head=(0, 0, 1024, 1024), hand=(0, 1024, 512, 512), eye=(1536, 1536, 256, 256))
    else: q = U / 65535 * [1024, 1280]; R = dict(head=(0, 0, 512, 512), hand=(0, 1024, 256, 256), eye=(256, 1024, 256, 256))
    part = {k: (q[:, 0] >= x - .01) & (q[:, 0] <= x + w + .01) & (q[:, 1] >= y - .01) & (q[:, 1] <= y + h + .01) for k, (x, y, w, h) in R.items()}; assert (sum(v.astype(int) for v in part.values()) == 1).all(); nu = np.zeros_like(q)
    for k, (x, y, w, h) in R.items():
        l = (q[part[k]] - [x, y]) / [w, h]; nu[part[k]] = cell_uv(l[:, 0], l[:, 1]) if k == 'head' else np.array(dict(hand=HAND, eye=EYE)[k][:2]) + np.clip(l, .004, .996) * 200
    def carry(k, ids):
        d, i = cKDTree(ref['V'][ids]).query(P[part[k]], 4); w = 1 / (d + 2e-4) ** 2; w /= w.sum(1, keepdims=True); return lambda v: (v[ids][i] * w[..., None]).sum(1)
    ce, ch = carry('eye', np.where(isEye)[0]), carry('head', np.where(skin & ~isEye)[0]); new = []
    for d in D: q = np.zeros_like(P); q[part['head']] = ch(d); q[part['eye']] = ce(d); new.append(P + q * fade(P[:, 1]))
    n0 = N0 + normals(new[0], I) - normals(P, I); n0 /= np.linalg.norm(n0, axis=1, keepdims=True)
    at['POSITION'] = f.add(new[0], 5126, 'VEC3', 34962, mm=True); at['NORMAL'] = f.add(n0, 5126, 'VEC3', 34962); at['TEXCOORD_0'] = f.add(np.round(nu / S * 65535), 5123, 'VEC2', 34962, True); pr['targets'] = [{'POSITION': f.sparse(x - new[0])} for x in new[1:]]
    for st in G.BEARDS:
        L = []
        for (fc, _, _), o in zip(FACES, off): B0 = asm(fc, st); p = K.sub(B0, K.ftag(B0, K.is_beard)); p['V'] = p['V'] - o; L.append(p)
        p = L[0]; pr = next(x for x in j['meshes'] if x['name'] == 'beard_' + st)['primitives'][0]; at = pr['attributes']; c = np.concatenate([p['C'], np.ones((len(p['V']), 1))], 1); w = np.zeros((len(p['V']), 4), int); w[:, 0] = 255; bone = w * 0; bone[:, 0] = 2
        at.update(POSITION=f.add(p['V'], 5126, 'VEC3', 34962, mm=True), NORMAL=f.add(p['N'], 5126, 'VEC3', 34962), TEXCOORD_0=f.add(np.round(np.clip(p['U'], 0, 1) * 65535), 5123, 'VEC2', 34962, True), COLOR_0=f.add(np.round(c * 65535), 5123, 'VEC4', 34962, True), JOINTS_0=f.add(bone, 5121, 'VEC4', 34962), WEIGHTS_0=f.add(w, 5121, 'VEC4', 34962, True))
        pr['indices'] = f.add(p['F'].reshape(-1, 1), 5123, 'SCALAR', 34963); pr['targets'] = [{'POSITION': f.sparse(x['V'] - p['V'])} for x in L[1:]]; assert all(len(x['V']) == len(p['V']) for x in L)
    # pictures: the skin and beard ones are new and shared by the four files
    new_ = ['tex/army_face_base.jpg', 'tex/army_face_normal.jpg', 'tex/army_beard.png']
    if name == 'wei_spear': j['images'] = j['images'][:3] + [{'uri': u} for u in new_]; j['textures'] = j['textures'][:3] + [{'source': 3 + i, 'sampler': i // 2, 'name': u} for i, u in enumerate(new_)]
    else:
        for i, u in enumerate(new_): j['images'][3 + i] = {'uri': u}; j['textures'][3 + i]['name'] = u
    for k, mt in enumerate(j['materials']):
        if mt['name'] == 'MHSkin': j['materials'][k] = {'name': 'MHSkin', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorTexture': {'index': 3}, 'metallicFactor': 0, 'roughnessFactor': .62}, 'normalTexture': {'index': 4}}
        if mt['name'] == 'Hair': mt['pbrMetallicRoughness']['baseColorTexture']['index'] = 5
    j['scenes'][0]['extras'].update(faces=[t for _, t, _ in FACES], headUV=[CW / S, CH / S], faceCells=[[CELL[c][0] / S, CELL[c][1] / S] for _, _, c in FACES], vet=[c == 3 for _, _, c in FACES])
    print(name, 'bytes', f.save(f'{OUT}/{name}.glb'), 'was', len(blob(DIR + name + '.glb')), 'face moves up to mm', [round(float(np.linalg.norm(x - P, axis=1).max() * 1000), 1) for x in new], flush=True)

if __name__ == '__main__':
    textures()
    if not TEXONLY:
        for n in ('army_armor', 'army_cloth', 'wei_spear', 'wei_sword'): soldier(n)
