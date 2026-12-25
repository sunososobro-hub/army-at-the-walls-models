"""Townsfolk (issue #34): four different faces, patched homespun in three colours, one-piece jackets, wrapped headcloths for civ_farmer, civ_elder, civ_woman, civ_grandmother.
  AW_PEOPLE=<army-at-the-walls>/tools/people/mh MH_DATA=<makehuman>/makehuman/data python3 tools/siege/civs.py <gear.npz> <out folder> [--tex] [--only name,name]
gear.npz comes from AW_PEOPLE/gear.py; needs numpy scipy numba opencv scikit-image trimesh bpy. Skin painting and beards are shared with faces.py.
Heads and bodies: MakeHuman CC0 base mesh and targets (same commit as SOURCES.json). Clothes and pictures are made here. Cut of the clothes, headcloths and patches are guesses (推測)."""
import os, sys
ME = os.path.dirname(os.path.abspath(__file__)); ARGS = sys.argv[1:]; OUT = ARGS[1]; TEXONLY = '--tex' in ARGS; ONLY = ARGS[ARGS.index('--only') + 1].split(',') if '--only' in ARGS else None
sys.path.insert(0, ME); import faces as F
import numpy as np, cv2, rays
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter as gf, distance_transform_edt as edt
b, K, G, m, tex, kit = F.b, F.K, F.G, F.m, F.tex, F.kit
col, mix, sm, noise, fbm = F.col, F.mix, F.sm, F.noise, F.fbm
SKIN_IMG, CLOTH_IMG = ('tex/civ_face_base.jpg', 'tex/civ_face_normal.jpg'), ('tex/civ_cloth_base.jpg', 'tex/civ_cloth_normal.jpg', 'tex/civ_cloth_orm.jpg'); OLD_BEARD = 'tex/civ_beard_old.png'

# ---------------------------------------------------------------- the four people
def plain(L): return [({k: v for k, v in d.items() if '/./' not in k}, t) for d, t, *_ in L]   # head shapes without the extra ageing
soft = lambda L, k: [({n: w * k for n, w in d.items()}, t) for d, t in L]
P = {
 'civ_farmer': dict(body=dict(muscle=.80, weight=.52, age=.30, height_m=1.66, face={'head/head-square': .55, 'chin/chin-width-incr': .5, 'nose/nose-scale-horiz-incr': .4, 'cheek/*-cheek-bones-incr': .4}), shapes=soft(plain(F.FACES), .7),
   tint=dict(robe='#94755a', trim='#6d5744', sash='#b39a68', pants='#6b6156', wrap='#b3a583', shoe='#b09a68', cloth='#b8a988', skirt='#94755a'), skin=dict(age=.30, tan=.80, red=1., stubble=.70, brow=1.25, fold=.15, dirt=.6, scar=0, grey=0, seed=61), flip=False),
 'civ_elder': dict(body=dict(muscle=.30, weight=.22, age=1., height_m=1.62, face={'head/head-oval': .5, 'cheek/*-cheek-inner-decr': .9, 'cheek/*-cheek-volume-decr': .5, 'cheek/*-cheek-bones-incr': .5, 'eyes/*-eye-bag-incr': .5, 'nose/nose-scale-vert-incr': .5, 'nose/nose-hump-incr': .4}), shapes=soft(plain(F.FACES), .5),
   tint=dict(robe='#c4b592', trim='#77695a', sash='#5f564c', pants='#6d6255', wrap='#a99c80', shoe='#6a5c4c', cloth='#77695a', hairc='#e6e2d8', skirt='#c4b592'), skin=dict(age=1., tan=.30, red=.55, stubble=.25, brow=1.1, fold=.1, dirt=.25, scar=0, grey=1., seed=73), flip=True),
 'civ_woman': dict(body=dict(sex='female', muscle=.45, weight=.45, age=.08, height_m=1.56, face={}), shapes=kit.F_WOMAN,
   tint=dict(robe='#696e70', trim='#b9aa88', sash='#8a5a4c', pants='#66707f', wrap='#a99c80', shoe='#6a5c4c', cloth='#b8a988', skirt='#8c7860', hairc='#3a312c'), skin=dict(age=.0, tan=.18, red=.9, stubble=0, brow=.62, fold=.5, dirt=.30, scar=0, grey=0, seed=83), flip=True),
 'civ_grandmother': dict(body=dict(sex='female', muscle=.30, weight=.55, age=1., height_m=1.48, face={'head/head-round': .5, 'eyes/*-eye-bag-incr': .5, 'cheek/*-cheek-volume-incr': .4, 'mouth/mouth-angles-down': .3}), shapes=soft(kit.F_WOMAN, .7),
   tint=dict(robe='#8b7257', trim='#54493f', sash='#5b5148', pants='#6d6255', wrap='#a99c80', shoe='#6a5c4c', cloth='#6f7a82', skirt='#7d5a4c', hairc='#d2ccc0'), skin=dict(age=.95, tan=.45, red=.85, stubble=0, brow=.55, fold=.05, dirt=.25, scar=0, grey=.85, seed=97), flip=False),
}
NAMES = list(P); BIG = {'civ_farmer': ('torso', 'sash', 'turban', 'staff'), 'civ_elder': ('torso', 'sash', 'longrobe', 'hair', 'topknot', 'cane'), 'civ_woman': ('torso', 'jhem', 'sash', 'longskirt', 'hair_f', 'lowbun'), 'civ_grandmother': ('torso', 'jhem', 'sash', 'longskirt', 'hair_f', 'headcloth', 'lowbun')}

# ---------------------------------------------------------------- pictures: skin
def skins():
    C = np.full((F.S, F.S, 3), .5); N = np.zeros((F.S, F.S, 3)); N[..., 2] = 1; real = m.morph
    for n, (x, y) in zip(NAMES, F.CELL):
        q = P[n]; body = dict(q['body'], height_m=1.68); m.morph = lambda _: real(body)
        try: g = F.geometry()
        finally: m.morph = real
        c, nn = F.paint(g, q['skin'])
        M = cv2.resize(g['M'].astype(np.float32), (F.CW, F.CH), interpolation=cv2.INTER_AREA); gr = q['skin']['grey']
        if gr:   # all the hair of the old is white, not only every second one
            lum = c.mean(-1); ey = g['eyes'][0][1]; yy = M[..., 1]; th = np.abs(np.arctan2(M[..., 0], M[..., 2] - .045)); hair = sm(.44, .30, lum) * np.max([sm(ey + .060, ey + .065, yy), sm(.95, 1.15, th), sm(.62, .75, th) * sm(ey + .022, ey + .028, yy)], 0) * (1 - sm(.35, .6, M[..., 10])); brow = sm(.44, .28, lum) * sm(ey + .006, ey + .010, yy) * sm(ey + .036, ey + .030, yy) * (th < .9)
            c = mix(c, (.52 + .9 * lum)[..., None] * col(232, 226, 214), gr * hair); c = mix(c, (.40 + .6 * lum)[..., None] * col(222, 212, 198), .75 * gr * brow)
        if 'sex' in body:   # a little more colour in a woman's lips, less in an old one's
            L = sm(.30, .70, np.maximum(M[..., 6], M[..., 7])); c = mix(c, c * col(255, 205, 198), .55 * L * (1 - .8 * q['skin']['age']))
        C[y:y + F.CH, x:x + F.CW], N[y:y + F.CH, x:x + F.CW] = c, nn
    rd = lambda f: cv2.imdecode(np.frombuffer(F.blob(F.DIR + 'tex/' + f), np.uint8), 1)[..., ::-1] / 255.
    for src, I in (('skin_base.jpg', C), ('skin_normal.jpg', N)):
        J = rd(src)
        for (x, y, w, h), sx in ((F.HAND, 0), (F.EYE, 256)): q = cv2.resize(J[1024:1280, sx:sx + 256], (w, h), interpolation=cv2.INTER_AREA); I[y:y + h, x:x + w] = q if I is C else q * 2 - 1
    save(SKIN_IMG[0], C, 88); save(SKIN_IMG[1], N * .5 + .5, 80)
def save(f, I, q): os.makedirs(OUT + '/tex', exist_ok=True); cv2.imwrite(f'{OUT}/{f}', (np.clip(I, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q])

# ---------------------------------------------------------------- pictures: cloth (1024). Light grey cloth; the colour comes from the vertices
A = 1024; R = dict(front=(0, 0, 352, 352), back=(352, 0, 352, 352), sleeve=(704, 0, 320, 352), long=(0, 352, 1024, 304), short=(0, 656, 640, 176), trouser=(640, 656, 192, 176), wrap=(832, 656, 192, 176),
 cloth=(0, 832, 512, 64), collar=(0, 896, 512, 48), wood=(0, 944, 512, 24), rope=(0, 968, 512, 56), hair=(512, 832, 192, 128), shoe=(704, 832, 128, 128), wool=(512, 960, 512, 64))
SIZE = dict(front=(600, 600), back=(600, 600), sleeve=(435, 650), long=(1330, 850), short=(1000, 430), trouser=(460, 300), wrap=(410, 230), cloth=(900, 115), collar=(920, 90), wood=(1000, 48), rope=(512, 60), hair=(300, 200), shoe=(190, 190), wool=(700, 90))   # mm across and down
class Panel:
    """albedo (1 = cloth colour), height in mm, shade. Painted at twice the size."""
    def __init__(s, reg, seed):
        x, y, w, h = R[reg]; s.reg, s.w, s.h = reg, w * 2, h * 2; s.mx, s.my = SIZE[reg][0] / s.w, SIZE[reg][1] / s.h; s.mm = (s.mx + s.my) / 2; s.r = np.random.default_rng(seed); s.sd = seed * 50; s.C = np.ones((s.h, s.w, 3)) * .80; s.H = np.zeros((s.h, s.w)); Y, X = np.mgrid[0:s.h, 0:s.w]; s.Y, s.X = Y * s.my, X * s.mx; s.calm = np.ones((s.h, s.w)); s.rough = np.full((s.h, s.w), .93)
    def n(s, sc): s.sd += 1; return noise(s.h, s.w, sc, s.sd)
    def fb(s, sc): return sum(s.n(tuple(np.atleast_1d(sc) / 2 ** i)) * .5 ** i for i in range(4)) / 1.6
    def weave(s, k=1.):
        """hand-spun: thick and thin threads both ways, uneven dye"""
        a, c = s.n((.7, 16)), s.n((16, .7)); t = .028 * a + .028 * c + .022 * s.n((1.2, 40)) + .022 * s.n((40, 1.2)) + .024 * s.n(.8); slub = np.clip(s.n((.8, 9)) - 1.9, 0, 1.2) + np.clip(s.n((9, .8)) - 1.9, 0, 1.2)
        s.C *= (1 + k * (t + .10 * slub))[..., None]; s.H += k * (.10 * a + .10 * c + .16 * slub); s.C *= (1 + s.calm * .08 * s.fb(60) + .05 * s.fb(14))[..., None]; return s
    def folds(s, L, shade=.17):
        """L: ridges (points in mm, half width mm, height mm). Soft ridge with a tighter valley beside it"""
        D = np.zeros((s.h, s.w))
        for pts, wd, ht in L:
            pts = np.array(pts, float); t = np.linspace(0, 1, 40); q = np.linspace(0, 1, len(pts)); c = np.stack([np.interp(t, q, pts[:, 0]), np.interp(t, q, pts[:, 1])], 1); c = np.stack([gf(c[:, 0], 3, mode='nearest'), gf(c[:, 1], 3, mode='nearest')], 1)
            I = np.zeros((s.h, s.w), np.float32)
            for i in range(39): cv2.line(I, tuple(int(v) for v in c[i] / [s.mx, s.my] * 8), tuple(int(v) for v in c[i + 1] / [s.mx, s.my] * 8), float(np.sin(np.pi * min(1, .12 + i / 39 * .88)) ** .6), max(1, int(wd * .5 / s.mm)), cv2.LINE_AA, 3)
            g = gf(I, wd / s.mm * .55); g /= max(g.max(), 1e-6); g2 = gf(I, wd / s.mm * 1.3); g2 /= max(g2.max(), 1e-6); D += ht * (g - .55 * g2)
        s.H += D; e = gf(D, 2); s.C *= np.clip(1 + shade * np.clip(e / 2.2, -1.8, .9), .45, 1.25)[..., None]; return s
    def crumple(s, ht, sc): d = s.fb(sc if np.ndim(sc) else (sc, sc * 1.7)); s.H += ht * d; s.C *= (1 + .035 * np.clip(d, -2, 2))[..., None]; return s
    def patch(s, cx, cy, w, h, rot, tone, seed):
        """a sewn-on piece: other cloth, frayed edge, running stitch, puckers around it"""
        r = np.random.default_rng(seed); a = np.radians(rot); x, y = s.X - cx, s.Y - cy; u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a); u = u + 1.5 * s.n(18) + v * r.uniform(-.08, .08); v = v + 1.5 * s.n(18) + u * r.uniform(-.08, .08)
        d = np.minimum(w / 2 - np.abs(u), h / 2 - np.abs(v)); k = sm(-.7, .7, d + .5 * s.n(1.2)); t1, t2 = s.n((.7, 12)), s.n((12, .7)); base = np.array(tone) * .80 * (1 + .05 * t1 + .05 * t2 + .07 * s.fb(20))[..., None]
        s.C = mix(s.C, s.C * .62, np.exp(-(np.minimum(d, 0) / 3.) ** 2) * (d < 0) * .9); s.C = mix(s.C, base, k); s.H += k * (.9 + .12 * t1) - .5 * np.exp(-((d + 1.5) / 1.6) ** 2)
        run = np.where(w / 2 - np.abs(u) < h / 2 - np.abs(v), v, u); st = np.exp(-((d - 3.6) / .75) ** 2) * sm(-.15, .25, np.sin(run * 2 * np.pi / 9.)); s.C = mix(s.C, s.C * .36, .9 * st); s.H += .35 * st - .5 * np.exp(-((d - 3.6) / 1.7) ** 2) * (1 - st)
        pk = np.exp(-(np.minimum(d + 1, 0) / 9.) ** 2) * (d < 0); s.H += .5 * pk * np.sin(run * .7 + 3 * s.n(14)); return s
    def darn(s, cx, cy, n, l, rot):
        """a tear pulled shut with a few dark stitches"""
        a = np.radians(rot); x, y = s.X - cx, s.Y - cy; u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a); v = v + 1.6 * s.n(12); L = n * 5.; k = sm(L / 2 + 3, L / 2 - 3, np.abs(u)); c = np.exp(-(v / 1.1) ** 2) * k; s.C = mix(s.C, s.C * .35, .85 * c); s.H -= .9 * c
        st = np.exp(-((((u + v * .35) + 2.5) % 5 - 2.5) / .75) ** 2) * sm(l / 2, l / 2 - 1.2, np.abs(v)) * k; s.C = mix(s.C, np.array(col(74, 62, 50)), .85 * st); s.H += .5 * st; return s
    def stain(s, k, c=(122, 98, 68), sc=36, lo=.7):
        q = sm(lo, lo + 1.1, s.fb(sc) + .25 * s.fb(6)) * s.calm; rim = np.exp(-((q - .25) / .16) ** 2) * (q > .02); s.C = mix(s.C, s.C * (col(*c) / .62), np.clip(k * q + .22 * k * rim, 0, .9)); s.rough += .03 * q; return s
    def hem(s, y0, mud=.8, up=60.):
        """turned hem with stitches at y0 mm; mud creeping up from it"""
        d = y0 - s.Y; e = np.exp(-((d - 14) / 1.3) ** 2); s.H -= .7 * e; s.C = mix(s.C, s.C * .55, e * (.35 + .55 * (np.sin(s.X * 2 * np.pi / 8) > .2))); q = np.clip(sm(up, 0, d + 14 * s.fb(26)) * .8 + .5 * sm(.9, 1.8, s.n(5)) * sm(up * 1.6, 0, d), 0, 1); s.C = mix(s.C, s.C * (col(128, 102, 72) / .70), mud * q); s.C = mix(s.C, s.C * .45, sm(2.5, 0, np.abs(d) + s.n((2, 1.2)))); return s
    def put(s, I):
        x, y, w, h = R[s.reg]; f = lambda a: cv2.resize(a.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA); h_ = gf(s.H, .7); N = np.stack([-np.gradient(h_, axis=1) / s.mx, np.gradient(h_, axis=0) / s.my, np.ones_like(h_)], -1); N = f(N / np.linalg.norm(N, axis=-1, keepdims=True)); cav = s.H - gf(s.H, 7); ao = np.clip(1 + .16 * np.clip(cav, -3, .6), .55, 1)
        I[0][y:y + h, x:x + w] = f(np.clip(s.C * (.45 + .55 * ao)[..., None], 0, 1)); I[1][y:y + h, x:x + w] = N / np.linalg.norm(N, axis=-1, keepdims=True); I[2][y:y + h, x:x + w] = np.dstack([f(ao), f(np.clip(s.rough, 0, 1)), np.zeros((h, w))])
BROWN, GREY, PALE, DARK = (.80, .69, .58), (.74, .78, .80), (1.14, 1.11, 1.03), (.68, .62, .56)
def cloths():
    I = [np.full((A, A, 3), .7), np.zeros((A, A, 3)), np.zeros((A, A, 3))]; I[1][..., 2] = 1; I[2][...] = (1, .93, 0); r = np.random.default_rng(5); j = lambda k: r.normal(0, k)
    W = 599.                                                                          # front and back: 600 x 600 mm, neck at the top, belt about y 540
    drape = lambda n, y0, y1, ht: [([(x := 80 + (W - 160) * (i + .5) / n + j(14), y1 + j(8)), (x + j(10), (y0 + y1) / 2 + j(20)), (x + (300 - x) * .10 + j(16), y0 + j(45))], r.uniform(8, 15), ht * r.uniform(.6, 1.2)) for i in range(n)]
    pull = [([(sx(96) + j(8), 235 + 24 * i), (sx(165) + j(10), 262 + 36 * i), (sx(245) + j(14), 275 + 56 * i)], 11, 4.4 - .6 * i) for sx in (lambda v: v, lambda v: W - v) for i in range(4)]
    def panel(reg, seed): p = Panel(reg, seed); p.calm = sm(20, 130, np.minimum(p.X, W - p.X)); return p.weave()   # quiet edges, so the seams to the sleeves do not show
    p = panel('front', 1); p.folds(drape(11, 400, 575, 4.6) + pull).crumple(1.2, 26); p.patch(178, 352, 92, 74, -7, BROWN, 3).patch(396, 462, 64, 82, 5, PALE, 4).darn(410, 300, 7, 11, 24).stain(.5).stain(.35, (96, 82, 66), 60, .9); p.C = mix(p.C, p.C * .84, .5 * sm(400, 530, p.Y) * p.calm); p.put(I)
    p = panel('back', 2); p.folds(drape(12, 370, 575, 4.8) + pull).crumple(1.2, 28); p.patch(236, 256, 124, 104, 4, GREY, 7).patch(404, 420, 70, 60, -12, BROWN, 8).darn(180, 440, 6, 12, 70); p.C = mix(p.C, p.C * col(214, 196, 170), .5 * np.exp(-((p.X - 300) / 100) ** 2 - ((p.Y - 270) / 120) ** 2)); p.stain(.45).put(I)          # sweat between the shoulders
    p = Panel('sleeve', 3); p.calm = sm(90, 190, p.Y); p.weave(); w = 435.; L = []       # u around the arm, elbow about y 350, cuff at y 640
    for i in range(14): y = 285 + 12 * i + j(4); x = r.uniform(0, w); L.append(([(x - 90, y + 26 + j(8)), (x, y + j(5)), (x + 90, y + 24 + j(8))], r.uniform(6, 11), r.uniform(2.8, 5.)))
    for i in range(10): y = 490 + 13 * i + j(4); x = r.uniform(0, w); L.append(([(x - 80, y + j(8)), (x, y + 7 + j(4)), (x + 80, y + j(8))], r.uniform(5, 8), r.uniform(1.8, 3.4)))
    for i in range(8): x = w * (i + .5) / 8 + j(12); L.append(([(x, 60), (x + j(18), 160), (x + j(24), 275)], r.uniform(8, 13), r.uniform(1.8, 3.4)))
    p.folds(L).crumple(1., 22).patch(250, 352, 100, 112, 6, DARK, 11).stain(.55, (110, 90, 66), 30).hem(642, .5, 60).put(I)
    def skirt(reg, seed, n, k):                                                       # waist at the top, hem at the bottom
        p = Panel(reg, seed).weave(); w, h = SIZE[reg]; L = []
        for i in range(n): x = w * (i + .5) / n + j(16); L.append(([(x, 5), (x + j(9), h * .33), (x + j(18), h * .7), (x + j(24), h)], r.uniform(9, 19), k * r.uniform(2.4, 5.)))
        for i in range(int(n * 1.4)): x = w * (i + .5) / (n * 1.4) + j(8); L.append(([(x, 0), (x + j(5), 45), (x + j(9), r.uniform(70, 150))], r.uniform(4, 8), k * r.uniform(1., 2.4)))
        return p.folds(L, .15).crumple(.7, 30)
    skirt('long', 4, 19, 1.).patch(300, 470, 104, 122, 5, BROWN, 13).patch(392, 556, 84, 72, -9, GREY, 14).patch(905, 330, 86, 78, -4, PALE, 15).patch(1090, 640, 122, 100, 7, DARK, 16).darn(640, 520, 9, 13, 82).stain(.5, sc=44).hem(846, .85, 190).put(I)
    skirt('short', 14, 15, .9).patch(230, 245, 88, 96, 5, BROWN, 23).patch(690, 180, 76, 66, -7, GREY, 24).patch(850, 310, 92, 70, 6, DARK, 26).darn(480, 270, 8, 12, 80).stain(.5, sc=40).hem(427, .8, 90).put(I)
<<<<<<< HEAD
    B = cv2.imread(f'{F.LIB}/{F.DIR}tex/army_beard.png', -1); B = cv2.resize(B, (384, 192), interpolation=cv2.INTER_AREA).astype(float); l = B[..., :3].mean(-1); l = np.clip(l / np.percentile(l[B[..., 3] > 128], 97), 0, 1)       # the old man's beard: the game multiplies it by 2.7, 3, 3.2
=======
    B = cv2.imread(f'{F.LIB}/styles/three-kingdoms/realistic/characters/tex/army_beard.png', -1); B = cv2.resize(B, (384, 192), interpolation=cv2.INTER_AREA).astype(float); l = B[..., :3].mean(-1); l = np.clip(l / np.percentile(l[B[..., 3] > 128], 97), 0, 1)       # the old man's beard: the game multiplies it by 2.7, 3, 3.2
>>>>>>> origin/main
    cv2.imwrite(OUT + '/' + OLD_BEARD, np.dstack([(.50 + .50 * l)[..., None] * [70, 76, 88], B[..., 3]]).round().astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    p = Panel('cloth', 5).weave(1.2); p.crumple(.9, (9, 26)).stain(.45).put(I)
    p = Panel('trouser', 6).weave(); p.crumple(1.6, 20).stain(.6).patch(230, 200, 90, 80, 5, GREY, 21).put(I)
    p = Panel('wrap', 7).weave(1.1); v = (p.Y + p.X * .10 + 2 * p.n(30)) / 25.; f_ = v - np.floor(v); p.H += 1.6 * f_ - 1.0 * np.exp(-(f_ / .06) ** 2); p.C *= (1 - .42 * np.exp(-(f_ / .10) ** 2) - .10 * (1 - f_))[..., None]; p.stain(.7).hem(227, .8, 120).put(I)
    p = Panel('hair', 8); s1, s2 = p.n((26, .8)), p.n((40, 2.2)); p.C = np.ones_like(p.C) * np.clip(.70 + .12 * s1 + .12 * s2 + .06 * p.n((30, 5)), .3, 1)[..., None]; p.H = .25 * s1 + .5 * s2; p.rough[:] = .62; p.put(I)
    p = Panel('shoe', 9); a, c = np.sin(p.X * 2 * np.pi / 9 + 1.2 * p.n(16)), np.sin(p.Y * 2 * np.pi / 7 + 1.2 * p.n(16)); q = np.where((np.floor(p.X / 9) + np.floor(p.Y / 7)) % 2 > 0, a, c); p.H = .8 * q + .15 * p.n((.8, 5)); p.C *= (.86 + .14 * q + .06 * p.n((.8, 6)))[..., None]; p.stain(.8).put(I)
    p = Panel('wood', 10); g = p.n((1.1, 60)); g2 = p.n((2.5, 120)); p.C = mix(np.broadcast_to(col(100, 74, 50), p.C.shape), col(56, 40, 28), np.clip(.45 + .25 * g + .3 * g2, 0, 1)); p.H = .3 * g + .4 * g2; p.rough[:] = .72; p.put(I)
    p = Panel('collar', 11).weave(.9); e = np.minimum(p.Y, p.Y.max() - p.Y); q = np.exp(-((e - 7) / 1.2) ** 2); p.H -= .5 * q; p.C = mix(p.C, p.C * .5, q * (np.sin(p.X * 2 * np.pi / 8) > .1) * .8); p.H += np.minimum(e, 6) * .25; p.crumple(.5, (8, 30)).stain(.55).put(I)
    p = Panel('rope', 12); v = p.Y / p.Y.max(); f_ = (p.X / 17. + v * 2.4 + .1 * p.n(20)) % 1; q = np.sin(np.pi * f_); p.H = 3. * q + .3 * p.n((1, 7)); p.C *= (.55 + .45 * q ** .6 + .10 * p.n((1, 9)))[..., None]; p.put(I)
    p = Panel('wool', 13).weave(1.1); v = p.Y / p.Y.max(); w_ = (v * 3.1 + .20 * np.sin(p.X / 60.) + .10 * p.n((14, 60))) % 1; p.H += 3. * np.sin(np.pi * w_) ** .7; p.C *= (.60 + .40 * np.sin(np.pi * w_) ** .5)[..., None]; p.stain(.4).put(I)       # twisted headcloth roll
    save(CLOTH_IMG[0], I[0], 86); save(CLOTH_IMG[1], I[1] * .5 + .5, 82); O = cv2.resize(I[2].astype(np.float32), (512, 512), interpolation=cv2.INTER_AREA); save(CLOTH_IMG[2], O, 80)
def rect(reg, u, v, pad=2.): x, y, w, h = R[reg]; return np.stack([(x + pad + np.clip(u, 0, 1) * (w - 2 * pad)) / A, (y + pad + np.clip(v, 0, 1) * (h - 2 * pad)) / A], 1)

# ---------------------------------------------------------------- headcloths (drawn on the reference body, so they follow every head shape)
def roll(name, base, r_, dy, tilt, tint='cloth', hc=None):
    """a twisted roll of cloth lying along the closed line `base`"""
    c = base.copy(); c[:, 1] += dy + tilt * (c[:, 2] - c[:, 2].mean()) ; o = c - hc; o[:, 1] = 0; o /= np.linalg.norm(o, axis=1, keepdims=True); ph = np.linspace(-.5 * np.pi, 1.5 * np.pi, 9); wob = 1 + .10 * np.sin(np.linspace(0, 2 * np.pi, len(c)) * 5 + dy * 300)
    G_ = np.array([c + o * (r_ * .75 + r_ * wob[:, None] * np.cos(p)) + np.array([0, 1., 0]) * r_ * 1.25 * np.sin(p) * wob[:, None] for p in ph])
    return kit.piece(G_, 'cloth', tint, 'head', closed=True, uv=np.stack(np.meshgrid(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(ph))), -1), set='headcloth', two=True)
def tails(x0, y0, z0, L, w, side, tint='cloth'):
    return kit.piece(np.array([[[x0 + side * (.006 + .22 * t * L) + x * w * (1 - .15 * t), y0 - L * t, z0 - .010 - .018 * np.sin(t * 2.2) + .004 * np.sin(x * 3 + t * 5)] for x in np.linspace(-1, 1, 4)] for t in np.linspace(0, 1, 5)]), 'cloth', tint, 'head', set='headcloth', two=True)
def headwear(name):
    hd = b.XR[b.used & (b.W[:, 2] > .98)]; zb = hd[:, 2].min(); EY = kit.EY; hc = np.array([0, EY, (hd[:, 2].max() + zb) / 2]); o = {}
    if name == 'civ_farmer':
        line = lambda a: float(np.interp(a, [0, .8, 1.4, 2.2, np.pi], [.052, .046, .030, .004, -.004])); d = kit.dome('headcloth', line, .015, 'cloth', 'cloth', rows=9); lo = d['P'][1]; d['P'][2:, :, 1] += .010 * np.linspace(0, 1, 7)[:, None]
        o = {'headcloth': d, 'headroll1': roll('r1', lo, .0095, -.002, .06, hc=hc), 'headroll2': roll('r2', lo, .0090, .017, -.10, hc=hc), 'headknot': kit.blob(np.array([.012, EY + .008, zb - .024]), .022, .017, .015, 'cloth', 'cloth', 'headcloth'), 'headtail1': tails(.004, EY + .004, zb - .018, .085, .015, -1), 'headtail2': tails(.018, EY + .004, zb - .018, .068, .013, 1)}
    if name == 'civ_grandmother':
        line = lambda a: float(np.interp(a, [0, .8, 1.4, 2.2, np.pi], [.058, .048, .020, -.030, -.040])); d = kit.dome('headcloth', line, .022, 'cloth', 'cloth', rows=9); lo = d['P'][1]
        o = {'headcloth': d, 'headroll1': roll('r1', lo, .0070, -.003, .0, hc=hc), 'headknot': kit.blob(np.array([0, EY - .040, zb - .034]), .019, .014, .013, 'cloth', 'cloth', 'headcloth'), 'headtail1': tails(-.004, EY - .044, zb - .026, .095, .024, -1), 'headtail2': tails(.006, EY - .044, zb - .026, .080, .022, 1)}
    return o

# ---------------------------------------------------------------- jacket: body and sleeves as one smooth skin
VX = .0055
def solid(X, T, lo, n):
    """filled voxels inside a closed surface, by counting crossings along z"""
    gx, gy = lo[0] + (np.arange(n[0]) + .5) * VX, lo[1] + (np.arange(n[1]) + .5) * VX; O = np.stack(np.meshgrid(gx, gy, indexing='ij'), -1).reshape(-1, 2) + 1.7e-5; O = np.concatenate([O, np.full((len(O), 1), lo[2] - .1)], 1); E = X[T]; H = rays._hits(O, np.tile([0, 0, 1.], (len(O), 1)), E[:, 0], E[:, 1] - E[:, 0], E[:, 2] - E[:, 0], 24)
    H.sort(axis=1); z = lo[2] + (np.arange(n[2]) + .5) * VX - (lo[2] - .1); inside = (H[:, :, None] < z[None, None]).sum(1) % 2 == 1; return inside.reshape(n)
def jacket(M, X, J, loose, ny_):
    from skimage.measure import marching_cubes
    i_ = {n: i for i, n in enumerate(m.BONES)}; T = b.BT; arm = b.armA; used = np.unique(T); lo, hi = X[used].min(0) - .09, X[used].max(0) + .09; lo[1], hi[1] = J[8][1] - .05, ny_ + .10; n = np.ceil((hi - lo) / VX).astype(int)
    B = solid(X, T, lo, n); g = np.stack(np.meshgrid(*[lo[k] + (np.arange(n[k]) + .5) * VX for k in range(3)], indexing='ij'), -1)
    k = cKDTree(X[used]); q = B | (edt(~B) * VX < .06); near = np.zeros(n + 0, int); near[q] = used[k.query(g[q])[1]]; a = np.zeros(n); a[q] = arm[near[q]]; gw = np.zeros(n); gw[q] = (b.W[:, i_['Grip.L']] + b.W[:, i_['Grip.R']])[near[q]]; hd = np.zeros(n); hd[q] = b.W[near[q], 2]
    arms = B & (a > .5) & (gw < .5); chest = B & (a <= .5) & (hd < .55)
    # chest and belly hang in one sheet: convex slices, wider just above the belt
    V = M['V'][M['tag'] == 'torso']; hull = np.zeros(n, bool); belt = V[:, 1].min()
    for j in range(n[1]):
        y = lo[1] + (j + .5) * VX; s = V[np.abs(V[:, 1] - y) < .024]
        if len(s) > 8 and belt - .02 < y < V[:, 1].max() - .035:
            c = s[:, [0, 2]].copy(); c *= 1 + .06 * np.exp(-((y - belt - .085) / .035) ** 2) - .11 * np.clip((belt + .05 - y) / .05, 0, 1); I = np.zeros((n[0], n[2]), np.uint8); cv2.fillConvexPoly(I, cv2.convexHull(((c - lo[[0, 2]]) / VX)[:, ::-1].astype(np.int32)), 1); hull[:, j] = I > 0
    sd = lambda Q: (edt(~Q) - edt(Q)) * VX; ys = J[i_['UpperArm.R']][1]; ye = J[i_['Forearm.R']][1]; yw = J[i_['Grip.R']][1]; y = g[..., 1]; ease = np.interp(y, [yw, yw + .05, ye - .02, ye + .10, ys], [.021 + loose, .022 + loose, .021 + loose * .8, .017, .011])
    chest &= y > belt + .05; f = np.minimum(np.minimum(sd(arms) - ease, sd(chest) - .0115), sd(hull) - .001); f = gf(f, 2.1)
    # openings: neck (scooped lower in front), waist, cuffs
    nz = J[2][2]; f = np.maximum(f, y - (ny_ - .012 - .30 * np.clip(g[..., 2] - nz - .01, 0, .2) - .0 * y)); mid = gf(np.minimum(sd(chest), sd(hull)) - sd(arms) + ease, 2.1) < 0; f = np.where(mid, np.maximum(f, belt + .004 - y), f)
    for s in 'LR':
        w, e = J[i_['Grip.' + s]], J[i_['Forearm.' + s]]; d = (w - e) / np.linalg.norm(w - e); side = np.sign(w[0]); t = (g - w) @ d; f = np.where((g[..., 0] * side > .13) & (y < ye), np.maximum(f, t + .026), f)
    v, F_, _, _ = marching_cubes(f, 0.); v = lo + (v + .5) * VX; F_ = F_[:, ::-1]
    c = v[F_].mean(1); lid = (np.abs(c[:, 1] - belt - .004) < VX * .8) & mid[tuple(np.clip(((c - lo) / VX).astype(int), 0, n - 1).T)]; nl = ny_ - .012 - .30 * np.clip(c[:, 2] - nz - .01, 0, .2); lid |= (np.abs(c[:, 1] - nl) < VX * .8) & (np.abs(c[:, 0]) < .075)
    for s in 'LR': w, e = J[i_['Grip.' + s]], J[i_['Forearm.' + s]]; d = (w - e) / np.linalg.norm(w - e); lid |= (np.abs((c - w) @ d + .026) < VX * .8) & (c[:, 0] * np.sign(w[0]) > .13) & (c[:, 1] < ye)
    import trimesh; tm = trimesh.Trimesh(v, F_[~lid], process=False); tm.merge_vertices(); parts = tm.split(only_watertight=False); tm = max(parts, key=lambda x: len(x.faces)); v, F_ = np.array(tm.vertices), np.array(tm.faces)
    ed = np.sort(np.concatenate([F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]]), 1); ed, cnt = np.unique(ed, axis=0, return_counts=True); e_ = np.unique(ed[cnt == 1]); q = v[e_]; nl = ny_ - .012 - .30 * np.clip(q[:, 2] - nz - .01, 0, .2)       # clean edges: pull the rims onto their planes
    neck, waist = (np.abs(q[:, 1] - nl) < .02) & (np.abs(q[:, 0]) < .1), (np.abs(q[:, 1] - belt - .004) < .015) & (np.abs(q[:, 0]) < .24); q[neck, 1] = nl[neck]; q[waist, 1] = belt + .004
    for s in 'LR': w, e = J[i_['Grip.' + s]], J[i_['Forearm.' + s]]; d = (w - e) / np.linalg.norm(w - e); t = (q - w) @ d + .026; k = (np.abs(t) < .02) & (q[:, 0] * np.sign(w[0]) > .13); q[k] -= t[k, None] * d
    v[e_] = q
    o = np.sign(((v - v.mean(0)) * b.vnorm(v, F_)).sum()); F_ = F_ if o > 0 else F_[:, ::-1]; return v, F_, belt
def simplify(V, F_, target):
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('j'); me.from_pydata(V.tolist(), [], F_.tolist()); ob = bpy.data.objects.new('j', me); bpy.context.scene.collection.objects.link(ob); d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = target / len(F_); d.use_collapse_triangulate = True
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); return np.array([v.co for v in e.vertices]), np.array([t.vertices[:] for t in e.loop_triangles])
def flat(V, F_):
    """unwrap one open sheet, in metres, upright"""
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('u'); me.from_pydata(V.tolist(), [], F_.tolist()); me.uv_layers.new(); ob = bpy.data.objects.new('u', me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=0); bpy.ops.object.mode_set(mode='OBJECT'); lv = np.array([l.vertex_index for l in me.loops]); uv = np.array([x.uv[:] for x in me.uv_layers[0].data]); U = np.zeros((len(V), 2)); U[lv] = uv
    ar = lambda Q: np.linalg.norm(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]), axis=-1).sum() if Q.shape[2] == 3 else np.abs((Q[:, 1] - Q[:, 0])[:, 0] * (Q[:, 2] - Q[:, 0])[:, 1] - (Q[:, 1] - Q[:, 0])[:, 1] * (Q[:, 2] - Q[:, 0])[:, 0]).sum()
    U *= np.sqrt(ar(V[F_]) / ar(U[F_])); U -= U.mean(0); Y = V[:, 1] - V[:, 1].mean(); g = np.linalg.lstsq(U, Y, rcond=None)[0]; g /= np.linalg.norm(g); return np.stack([U @ np.array([g[1], -g[0]]), -U @ g], 1)
def cut(V, F_, p, n):
    """split along a plane: (V, F_) in front, then behind"""
    from trimesh.intersections import slice_faces_plane as sl; out = []
    for s in (1, -1): r = sl(V, F_, np.asarray(n, float) * s, np.asarray(p, float)); out.append((np.asarray(r[0]), np.asarray(r[1])))
    return out
def sheets(V, F_, J, flip, hv, hf):
    """front, back and two sleeves with their place in the picture"""
    i_ = {n: i for i, n in enumerate(m.BONES)}; out = []; body = (V, F_); hn = b.vnorm(hv, hf); tr = cKDTree(hv)
    for s in 'LR':
        a, e = J[i_['UpperArm.' + s]], J[i_['Forearm.' + s]]; sx = np.sign(a[0]); d = (e - a) / np.linalg.norm(e - a); n = np.array([sx, sx * -d[0] / d[1] * 1., 0]); n = np.cross(d, [0, 0, 1.]); n *= np.sign(n[0]) * sx; p = a - n * .042; sl, body = cut(*body, p, n); out.append(('sleeve', sl, a, e, J[i_['Grip.' + s]], sx))
    zc = (J[i_['UpperArm.R']][2]) - .004; fr, bk = cut(*body, [0, 0, zc], [0, 0, 1.]); R_ = []
    for reg, q in (('front', fr), ('back', bk)):
        v, f = q; k = np.unique(f); re = np.zeros(len(v), int); re[k] = np.arange(len(k)); v, f = v[k], re[f]; uu, inv = np.unique(np.round(v, 6), axis=0, return_inverse=True); f = inv.reshape(-1)[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; U = flat(uu, f)
        cx = U[np.abs(uu[:, 0]) < .03].mean(0)[0]; sg = np.sign(((U[:, 0] - cx) * uu[:, 0]).sum()) * (1 if reg == 'front' else -1); y1 = U[uu[:, 1] < uu[:, 1].min() + .02, 1].mean(); U = U * min(1, .59 / np.ptp(U[:, 0])); cx = (U[:, 0].max() + U[:, 0].min()) / 2; y1 = U[uu[:, 1] < uu[:, 1].min() + .02, 1].mean(); u, v_ = .5 + sg * (U[:, 0] - cx) / .60, .92 + (U[:, 1] - y1) / .60; u = 1 - u if flip else u; R_.append((reg, uu, f, rect(reg, u, v_), (u.min(), u.max(), v_.min(), v_.max())))
    for reg, (v, f), a, e, w, sx in out:
        ax = np.where((v[:, 1] > e[1])[:, None], a + (e - a) * np.clip(((v - a) @ (e - a)) / ((e - a) @ (e - a)), -1, 1)[:, None], e + (w - e) * np.clip(((v - e) @ (w - e)) / ((w - e) @ (w - e)), 0, 1)[:, None]); d = v - ax; th = np.arctan2(d[:, 2], d[:, 0] * sx)     # 0 = outside of the arm; seam on the inside
        L1, L2 = np.linalg.norm(e - a), np.linalg.norm(w - e); t = np.where(v[:, 1] > e[1], ((v - a) @ (e - a)) / L1, L1 + ((v - e) @ (w - e)) / L2); vv = (t + .10) / (L1 + L2 - .026 + .10) * .99; back = -th / (2 * np.pi) + .5       # elbow side faces back
        uu, inv = np.unique(np.round(v, 6), axis=0, return_inverse=True); uc = back[f]; wr = np.ptp(uc, axis=1) > .5; uc[wr] = np.where(uc[wr] < .5, uc[wr] + 1, uc[wr]); uc = np.clip(uc, 0, 1); f2 = inv.reshape(-1)[f]; ok = (f2[:, 0] != f2[:, 1]) & (f2[:, 1] != f2[:, 2]) & (f2[:, 0] != f2[:, 2])
        i, u, F3 = b.split_uv(f2[ok], np.stack([uc, vv[f]], 2)[ok]); k = np.unique(F3); re = np.zeros(len(i), int); re[k] = np.arange(len(k)); i, u, F3 = i[k], u[k], re[F3]; U = flat(uu[i], F3); mid_ = np.abs(u[:, 0] - .5) < .06; cu = u[:, 1] > .93
        U[:, 0] = np.sign(np.corrcoef(U[:, 0], u[:, 0])[0, 1]) * (U[:, 0] - U[mid_, 0].mean()); k_ = min(1, .43 / np.ptp(U[:, 0]), .64 / np.ptp(U[:, 1])); u_, v_ = .5 + (U[:, 0] - (U[:, 0].max() + U[:, 0].min()) / 2) * k_ / .435, .985 + (U[:, 1] - U[cu, 1].max()) * k_ / .65; R_.append((reg, uu[i], F3, rect(reg, u_, v_), (u_.min(), u_.max(), v_.min(), v_.max())))
    out = []
    for reg, v, f, U, rng in R_: d, j = tr.query(v, 6); w = 1 / (d + 1e-4); N = (hn[j] * w[..., None]).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True); f = f.copy(); bad = (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * N[f].sum(1)).sum(1) < 0; f[bad] = f[bad][:, ::-1]; out.append((reg, v, f, U, N)); print('   ', reg, len(f), [round(float(x), 2) for x in rng])
    return out
def ribbon(hv, hf, pts, width, lift, seg, end=0., axis=None):
    """a folded band laid on the jacket along pts"""
    tr = cKDTree(hv); hn = b.vnorm(hv, hf); q = np.array(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; from_ = np.linspace(0, s[-1], seg)
    from scipy.interpolate import PchipInterpolator as PC; c = PC(s, q)(from_)
    def on(p): d, j = tr.query(p, 14); w = np.exp(-(d / .012) ** 2) + 1e-9; w /= w.sum(1, keepdims=True); n = (hn[j] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True); return p + n * (((hv[j] - p[:, None]) * n[:, None]).sum(2) * w).sum(1)[:, None], n
    if axis is not None:                                                              # a free ring round `axis` instead of one lying on the cloth
        n = c - axis; n[:, 1] = 0; n /= np.linalg.norm(n, axis=1, keepdims=True); on = lambda p: (p, n)
    for _ in range(3): c, n = on(c)
    t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); w = np.cross(n, t); w /= np.linalg.norm(w, axis=1, keepdims=True); rows = []
    for x, h in ((-1.02, -.004), (-1., .0030), (-.5, .0052), (.5, .0052), (1., .0030), (1.02, -.004)): p, nn = on(c + w * width * x); nn = gf(nn, (1.2, 0)); p = np.stack([gf(p[:, k], 1.0, mode='nearest') for k in range(3)], 1); rows.append(p + nn * (h + lift - end * np.clip(np.linspace(-2, 1, seg), 0, 1) ** .5)[:, None])
    Pt = np.array(rows); N = np.cross(np.gradient(Pt, axis=1), np.gradient(Pt, axis=0)); N[[0, -1]] = N[[1, -2]]; N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9; N *= np.sign((N * n[None]).sum()); r, k = Pt.shape[:2]; g = np.arange(r * k).reshape(r, k); a, b_, c_, d_ = g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]; f = np.concatenate([np.stack([a, d_, c_], -1).reshape(-1, 3), np.stack([a, c_, b_], -1).reshape(-1, 3)])
    V, N = Pt.reshape(-1, 3), N.reshape(-1, 3); bad = (np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]) * N[f].sum(1)).sum(1) < 0; f[bad] = f[bad][:, ::-1]; v = np.array([0, .04, .3, .7, .96, 1]); return V, f, rect('collar', np.tile(np.linspace(0, 1, k), r), np.repeat(v, k)), N

# ---------------------------------------------------------------- putting a person together
AT = [(('longskirt', 'longrobe'), 'long'), (('jhem', 'skirt'), 'short'), (('trouser',), 'trouser'), (('wrap', 'garter'), 'wrap'), (('shoe', 'sole'), 'shoe'), (('hair', 'topknot', 'lowbun'), 'hair'), (('headroll',), 'wool'), (('staff', 'cane'), 'wood')]
def place(tag, name):
    if tag.endswith('_pin') : return 'wood'
    for keys, r in AT:
        if tag.startswith(keys): return r
    if tag == 'sash' and name == 'civ_farmer': return 'rope'
    return 'cloth'
def local(U):
    """old atlas position -> (region, u, v)"""
    q = U * tex.S; reg = np.empty(len(U), object); uv = np.zeros_like(U)
    for r, (x, y, w, h) in tex.REG.items(): k = (q[:, 0] >= x) & (q[:, 0] <= x + w) & (q[:, 1] >= y) & (q[:, 1] <= y + h); reg[k] = r; uv[k] = (q[k] - [x + 1.5, y + 1.5]) / [w - 3, h - 3]
    return reg, np.clip(uv, 0, 1)
def join(L): o = 0; R_ = {k: np.concatenate([x[k] for x in L]) for k in ('V', 'N', 'U', 'C', 'wi', 'wv')}; f = []; [f.append(x['F'] + s) for x, s in zip(L, np.cumsum([0] + [len(x['V']) for x in L[:-1]]))]; R_['F'] = np.concatenate(f); return R_
def person(name):
    q = P[name]; e = dict(kit.KIT[name]); e.update(body=q['body'], tint=dict(kit.KIT[name]['tint'], **q['tint']), extra=[x for x in BIG[name] if x not in ('turban', 'headcloth')], dust=.35); female = e['female']; src = K.Source(e['src']); J = K.joints(dict(e['body']), e['fist'], e['relax']); rig = K.Rig(src, J)
    HL = kit.hair_f; kit.hair_f = lambda: {'hair': kit.dome('hair', kit.HAIRLINE_F, .0075 if name == 'civ_grandmother' else .0125, 'hairc', 'wrapg', rows=10)}
    try: b.PC = K.extras(e, None, J, rig, b.gz)
    finally: kit.hair_f = HL
    b.PC.update(headwear(name)); shapes = q['shapes']; beards = [] if female else G.BEARDS
    vr = lambda f, st: b.assemble(dict(K.variant(name, e, f, st))); base = vr(shapes[0][0], 'none'); var = [vr(f, 'none') for f, _ in shapes[1:]]; NY = base['J'][2][1] + (b.NY - b.JR[2][1]); J = base['J']
    def delta(Mv, ids): Q = base['V'][ids]; d = Mv['V'][ids] - Q; d *= b.smooth(NY + G.NECK_LO, NY + G.NECK_HI, Q[:, 1])[:, None]; d[np.isin(base['tag'][ids], ['handR', 'handL'])] = 0; d[np.linalg.norm(d, axis=1) < G.EPS] = 0; return d
    # long skirts: the two halves must not cross in front, so spread the body's movement round the hem
    for t in ('longskirt', 'longrobe'):
        k = base['tag'] == t
        if k.any(): Q = b.PC[t]['P']; d = base['V'][k].reshape(Q.shape) - Q; d = gf(d[:, :-1], (0, 6, 0), mode=('nearest', 'wrap', 'nearest')); base['V'][k] = (Q + np.concatenate([d, d[:, :1]], 1)).reshape(-1, 3); c = gf(base['C'][k].reshape(Q.shape)[:, :-1], (.7, 5, 0), mode=('nearest', 'wrap', 'nearest')); base['C'][k] = np.concatenate([c, c[:, :1]], 1).reshape(-1, 3)
    # the body these clothes sit on
    X = m.pose(m.morph(dict(e['body'], face=dict(e['body']['face'], **shapes[0][0]))), fist=e['fist'], relax=e['relax'])[0]; X = X - [0, X[b.used, 1].min(), 0]
    gone = lambda t: t in ('torso', 'yoke', 'neckband') or t.startswith(('sleeve', 'cuff', 'collar')); robe = np.array([gone(t) and not t.startswith('collar') for t in base['tag']]); hv, hf, belt = jacket(base, X, J, .010 if name != 'civ_farmer' else .003, NY)
    lv, lf = simplify(hv, hf, 1500); wt = cKDTree(base['V'][robe]); W0 = base['W'][robe]; WS = base['W'][base['tag'] == 'sash'].mean(0); T0 = base['F'][base['mat'] == 0]; r = np.random.default_rng(1); n = 64; a = r.random(n) * 6.283; z = np.sqrt(1 - (np.arange(n) + .5) / n); s_ = np.sqrt(1 - z * z); dirs = np.stack([s_ * np.cos(a), s_ * np.sin(a), z], 1)
    T0 = T0[~np.array([gone(t) for t in base['tag']])[T0[:, 0]]]; OV, OF = np.concatenate([base['V'], hv]), np.concatenate([T0, hf + len(base['V'])]); hexl = lambda h: b.lin(b.hexc(h))
    def dress(v, f, U, N, tint, dirty=.0):
        d, i = wt.query(v, 10); w = 1 / (d + .006) ** 2; w /= w.sum(1, keepdims=True); W = (W0[i] * w[..., None]).sum(1); k = (b.smooth(belt + .10, belt + .02, v[:, 1]) * b.smooth(.5, .1, W[:, [6, 7, 8, 12, 13, 14]].sum(1)))[:, None]; W = W * (1 - k) + WS * k; ix = np.argsort(-W, 1)[:, :4]; wv = np.take_along_axis(W, ix, 1); wv /= wv.sum(1, keepdims=True); ao = rays.ao(v, N, OV, OF, dirs, .16, .004); C = np.broadcast_to(hexl(tint), v.shape) * (.34 + .66 * b.smooth(.02, .80, ao))[:, None]
        return dict(V=v, N=N, U=U, C=np.clip(C, 0, 1), wi=ix, wv=wv, F=f)
    cloth = [dress(v, f, U, N, e['tint']['robe']) for reg, v, f, U, N in sheets(lv, lf, J, q['flip'], hv, hf)]
    zf = hv[(np.abs(hv[:, 0]) < .02), 2].max(); by = belt + .048; ny = NY - .012; nr = .062 if female else .070; nz = J[2][2]; back = lambda t: [nr * np.sin(t), ny - .012 + .010 * np.cos(t), nz + .004 - (nr + .006) * np.cos(t)]       # t 0 = nape
    path = [[-.115, by, zf - .03], [-.070, by + .10, zf], [-.010, ny - .135, zf], [.042, ny - .055, nz + .075], back(1.75), back(1.2), back(.6), back(0), back(-.6), back(-1.2), back(-1.75), [-.040, ny - .055, nz + .075], [-.014, ny - .105, zf], [.004, ny - .140, zf]]
    v, f, U, N = ribbon(hv, hf, path, .0185 if female else .0205, .0050, 46, .0040); cloth.append(dress(v, f, U, N, e['tint']['trim']))
    ring = [[(nr - .004) * np.sin(t), ny - .010 + .014 * np.cos(t), nz + .004 - (nr + .002) * np.cos(t)] for t in np.linspace(-3.3, 3.3, 21)]; v, f, U, N = ribbon(hv, hf, ring, .0130, .0010, 30, axis=np.array([0, 0, nz + .004])); cloth.append(dress(v, f, U, N, '#b9ac8d'))         # the shirt underneath
    # everything else keeps its shape; only the picture changes
    is_skin = K.is_skin; meshes = []; body = K.sub(base, K.ftag(base, lambda t: not (is_skin(t) or K.is_beard(t) or gone(t)))); tags = body['tag']; low = lambda t: t.startswith(K.CLOTH_TAGS)
    for nm, pred, mat, target in (('Cloth', low, 3, 1150 if female else 1000), ('Soldier', lambda t: not low(t), 0, 2700 if female else 2400)):
        Q = K.sub(body, K.ftag(body, pred)); D = b.decimate(Q, min(target, len(Q['F']))); _, j = cKDTree(np.concatenate([Q['V'], Q['U'] * .35], 1)).query(np.concatenate([D['V'], D['U'] * .35], 1)); tg = Q['tag'][j]; reg, uv = local(D['U']); pl = np.array([place(t, name) for t in tg]); full = [delta(x, body['ids'][Q['ids']])[j] for x in var]; hair = np.array([K.is_hair(t) for t in tg])[:, None]
        # skirts take the picture twice round
        FV = D['F']; uc = uv[FV].copy(); sk = np.isin(pl[FV], ['long', 'short']).all(1); c = uc[sk]; two = c[:, :, 0] * 2; two -= (two.mean(1) > 1)[:, None]; two = np.clip(two, 0, 1); c[:, :, 0] = 1 - two if q['flip'] else two; uc[sk] = c; k_ = np.arange(len(D['V'])); vi, uu, F3 = b.split_uv(FV, uc); U2 = np.zeros((len(vi), 2))
        for g in set(pl): k = pl[vi] == g; U2[k] = rect(g, uu[k, 0], uu[k, 1])
        o = dict(V=D['V'][vi], N=D['N'][vi], U=U2, C=D['C'][vi], wi=D['wi'][vi], wv=D['wv'][vi], F=F3); dl = [x[vi] * hair[vi] for x in full] if hair.any() else []
        if nm == 'Cloth': o = join(cloth + [o]); dl = []
        meshes.append([nm, o, mat, dl])
    skin = K.sub(base, K.ftag(base, is_skin)); head = K.sub(skin, K.ftag(skin, lambda t: not t.startswith('hand'))); hands = K.sub(skin, K.ftag(skin, lambda t: t.startswith('hand'))); H = b.decimate(head, K.HEAD_TRIS); D = {k: np.concatenate([H[k], hands[k]]) for k in ('V', 'N', 'U', 'C', 'wi', 'wv')}; D['F'] = np.concatenate([H['F'], hands['F'] + len(H['V'])]).copy()
    _, j = cKDTree(np.concatenate([skin['V'], skin['U'] * .35], 1)).query(np.concatenate([D['V'], D['U'] * .35], 1)); tg = skin['tag'][j]; cell = np.array(F.CELL[NAMES.index(name)]); nu = np.zeros_like(D['U']); q_ = D['U'] * tex.S
    for k, pred in (('head', lambda t: t == 'head'), ('hand', lambda t: t.startswith('hand')), ('eye', lambda t: t == 'eye')):
        w = np.array([pred(t) for t in tg]); x, y, rw, rh = tex.REG[k]; l = (q_[w] - [x, y]) / [rw, rh]; nu[w] = cell + F.cell_uv(l[:, 0], l[:, 1]) if k == 'head' else np.array(dict(hand=F.HAND, eye=F.EYE)[k][:2]) + np.clip(l, .004, .996) * 200
    D['U'] = nu / F.S; meshes.append(['Skin', D, 1, [delta(x, skin['ids'])[j] for x in var]])
    for st in beards:
        L = []
        for fc, _ in shapes: B0 = vr(fc, st); p = K.sub(B0, K.ftag(B0, K.is_beard)); L.append(p)
        
        if name == 'civ_elder':   # longer, and clear of the collar; the game bleaches this hair, so keep it warm
            for p in L: y0 = p['V'][:, 1].max() - .052; dn = np.clip(y0 - p['V'][:, 1], 0, 1); p['V'] = p['V'] + np.stack([-.25 * p['V'][:, 0] * np.clip(dn / .08, 0, 1), -.65 * dn, .42 * dn], 1)
        p = L[0]; p['C'] = np.ones_like(p['V']); meshes.append(['beard_' + st, p, 2, [x['V'] - p['V'] for x in L[1:]]])
    write(name, meshes, J, rig, shapes, beards)
def write(name, meshes, J, rig, shapes, beards):
    rig.J = J; g = K.Glb(); gm, nodes, st = [], [], {}
    for nm, M, mat, dl in meshes:
        w = np.round(M['wv'] * 255).astype(int); w[:, 0] += 255 - w.sum(1); wi = np.where(w > 0, M['wi'], 0); c = np.concatenate([M['C'], np.ones((len(M['V']), 1))], 1)
        pr = {'attributes': {'POSITION': g.acc(M['V'].astype('<f4'), 5126, 'VEC3', 34962, mm=True), 'NORMAL': g.acc(M['N'].astype('<f4'), 5126, 'VEC3', 34962), 'TEXCOORD_0': g.acc((np.clip(M['U'], 0, 1) * 65535 + .5).astype('<u2'), 5123, 'VEC2', 34962, True), 'COLOR_0': g.acc((c * 65535 + .5).astype('<u2'), 5123, 'VEC4', 34962, True), 'JOINTS_0': g.acc(wi.astype('u1'), 5121, 'VEC4', 34962), 'WEIGHTS_0': g.acc(w.astype('u1'), 5121, 'VEC4', 34962, True)}, 'indices': g.acc(M['F'].reshape(-1).astype('<u2'), 5123, 'SCALAR', 34963), 'material': mat, 'mode': 4}
        if dl: pr['targets'] = [{'POSITION': g.sparse(d)} for d in dl]
        gm.append({'name': nm, 'primitives': [pr]}); nodes.append({'name': nm, 'mesh': len(gm) - 1, 'skin': 0}); st[nm] = len(M['F'])
    n0 = len(nodes); bn, ibm = g.bones(J, n0); nodes += bn; ex = {'faces': [t for _, t in shapes], 'beards': beards, 'weapons': []}; ex.update(dict(beard='long', grey=True) if name == 'civ_elder' else {}); img = [*CLOTH_IMG, *SKIN_IMG, OLD_BEARD if name == 'civ_elder' else 'tex/army_beard.png']
    js = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege/civs.py', 'copyright': K.split.NOTE_MODEL}, 'scene': 0, 'scenes': [{'nodes': list(range(n0 + 1)), 'extras': ex}], 'nodes': nodes, 'meshes': gm, 'skins': [{'joints': list(range(n0, n0 + 15)), 'skeleton': n0, 'inverseBindMatrices': g.acc(ibm, 5126, 'MAT4')}],
        'animations': g.anims(rig, K.PUBLIC, n0), 'images': [{'uri': u} for u in img], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}, {'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 33071}], 'textures': [{'source': i, 'sampler': 1 if i == 5 else 0, 'name': u} for i, u in enumerate(img)], 'materials': K.materials()}
    g.save(f'{OUT}/{name}.glb', js); print(name, 'tris', sum(v for k, v in st.items() if not k.startswith('beard')), st, 'bytes', os.path.getsize(f'{OUT}/{name}.glb'), 'was', len(F.blob(F.DIR + name + '.glb')), flush=True)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if not {'--notex', '--clothtex'} & set(ARGS): skins()
    if '--notex' not in ARGS: cloths()
    if not TEXONLY:
        for n_ in NAMES:
            if not ONLY or n_ in ONLY: person(n_)
