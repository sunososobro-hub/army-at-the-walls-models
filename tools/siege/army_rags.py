"""Unarmoured soldier (issue #58): worn hemp jacket, rope belt, headcloth over a topknot, muddy leg wraps and straw shoes for the bodies `Cloth` and `Soldier` of army_cloth.glb, with one painted sheet.
  python3 tools/siege/army_rags.py <folder that holds the OLD army_cloth.glb and tex/> <output folder>
Old files: git show d2e8fb5:styles/three-kingdoms-realistic/... (faces and beards may differ).
Jacket, skirt and headcloth are new meshes laid on the old shapes; bone weights come from the nearest old vertices. Shoulders, sleeves, trousers, leg wraps and shoes keep their old mesh with new pictures.
Material `Cloth` (jacket, skirt, sleeves) is painted pale: the game multiplies the team colour in. Everything in `Soldier` has its own colour, sewn-on patches too.
Skin, beards, bones and clips are copied as they are. All pictures are painted by this file (CC0). Headcloth, rope belt, patches and straw shoes are guesses (推測)."""
import json, os, struct, sys, numpy as np, cv2
from scipy.ndimage import gaussian_filter as gf
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
SRC, OUT = sys.argv[1:3]; rng = np.random.default_rng(58); SW, SH = 2048, 1024
# ---------------------------------------------------------------- the old file
d = open(f'{SRC}/army_cloth.glb', 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); BIN = d[28 + n:]
assert not any('army_rags' in i['uri'] for i in J['images']), 'this file already has the new clothes'
def acc(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5123: '<u2', 5121: 'u1'}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; return np.frombuffer(BIN, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
PRS = {m['name']: m['primitives'][0] for m in J['meshes'] if m['name'] in ('Cloth', 'Soldier')}; two = [{k: acc(i) for k, i in PRS[n]['attributes'].items()} for n in ('Cloth', 'Soldier')]; OLD = {k: np.concatenate([t[k] for t in two]) for k in two[0]}
BODY = np.concatenate([acc(PRS['Cloth']['indices']).reshape(-1, 3).astype(int), acc(PRS['Soldier']['indices']).reshape(-1, 3).astype(int) + len(two[0]['POSITION'])])
P, N0, C, UV = OLD['POSITION'].astype(float), OLD['NORMAL'].astype(float), OLD['COLOR_0'][:, :3].max(1) / 65535, OLD['TEXCOORD_0'].astype(float) / 65535 * 2048
W = np.zeros((len(P), 15)); np.add.at(W, (np.arange(len(P))[:, None], OLD['JOINTS_0']), OLD['WEIGHTS_0'] / 255.)
def pieces():
    l = connected_components(coo_matrix((np.ones(len(BODY) * 2), (np.r_[BODY[:, 0], BODY[:, 1]], np.r_[BODY[:, 1], BODY[:, 2]])), (len(P),) * 2), False)[1][BODY[:, 0]]; return [BODY[l == k] for k in np.unique(l)]
L_ = pieces(); box = lambda f: (P[f].reshape(-1, 3).min(0), P[f].reshape(-1, 3).max(0)); mid = lambda f: sum(box(f)) / 2; ncloth = len(two[0]['POSITION'])
CL = [f for f in L_ if f[0, 0] < ncloth]; SO = [f for f in L_ if f[0, 0] >= ncloth]
SKIRT = max(CL, key=lambda f: -box(f)[0][1]); TORSO = [f for f in CL if abs(mid(f)[0]) < .05 and .95 < box(f)[0][1] < 1.05][0]; YOKE = [f for f in CL if abs(mid(f)[0]) < .05 and box(f)[0][1] > 1.1][0]; SLEEVES = [f for f in CL if abs(mid(f)[0]) > .1]
legs = [f for f in SO if box(f)[1][1] < .95]; PANTS = [f for f in legs if .6 < box(f)[1][1] < .8]; WRAPS = [f for f in legs if .3 < box(f)[1][1] < .5 and box(f)[0][1] < .2]; GARTERS = [f for f in legs if box(f)[0][1] > .3 and box(f)[1][1] < .5]; SHOES = [f for f in legs if box(f)[1][1] < .2]; CUFFS = [f for f in legs if box(f)[0][1] > .8]
CAP = [f for f in SO if box(f)[1][1] > 1.7][0]; assert all(len(x) == 2 for x in (SLEEVES, PANTS, WRAPS, GARTERS, SHOES, CUFFS)); HEAD = [J['nodes'][x]['name'] for x in J['skins'][0]['joints']].index('Head')
def ray(fs, O, D):
    """farthest hit along each ray, nan = none"""
    f = np.concatenate(fs); A, B, C_ = P[f].transpose(1, 0, 2); e1, e2 = B - A, C_ - A; r = np.full(len(O), np.nan)
    for i, (o, d) in enumerate(zip(O, D)):
        h = np.cross(d, e2); a = (e1 * h).sum(1); a = np.where(np.abs(a) < 1e-12, 1e-12, a); s = o - A; u = (s * h).sum(1) / a; q = np.cross(s, e1); v = (q @ d) / a; t = (e2 * q).sum(1) / a; k = (u > -1e-3) & (v > -1e-3) & (u + v < 1.001) & (t > 0)
        if k.any(): r[i] = t[k].max()
    return r
def fill(r):                                    # nan -> between the neighbours on the ring
    k = np.isfinite(r); i = np.arange(len(r)); return np.interp(i, np.r_[i[k] - len(r), i[k], i[k] + len(r)], np.tile(r[k], 3))
def carrier(fs): ids = np.unique(np.concatenate(fs)); return cKDTree(P[ids]), ids
def carry(Q, tr):
    D, i = tr[0].query(Q, 5); k = 1 / (D + .004) ** 2; k /= k.sum(1, keepdims=True); return (W[tr[1]][i] * k[..., None]).sum(1)

# ---------------------------------------------------------------- shapes: rings of radii round an upright axis
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
dirs = lambda a: np.stack([np.sin(a), 0 * a, np.cos(a)], -1)
class Ring:
    """r(angle, height); angle 0 = front, axis at depth z0"""
    def __init__(s, r, ys, z0): s.r, s.ys, s.z0 = r, ys, z0; s.n = r.shape[1]
    def at(s, a, y):
        c = (np.asarray(a) / (2 * np.pi) % 1) * s.n; i = np.floor(c).astype(int) % s.n; f = c - np.floor(c); o = np.argsort(s.ys); g = np.clip(np.interp(y, s.ys[o], np.arange(len(o))[o]), 0, len(o) - 1); j = np.minimum(np.floor(g).astype(int), len(o) - 2); h = g - j; q = lambda j_: s.r[j_, i] * (1 - f) + s.r[j_, (i + 1) % s.n] * f; return q(j) * (1 - h) + q(j + 1) * h
    def p(s, a, y, lift=0.): a, y = np.broadcast_arrays(np.asarray(a, float), np.asarray(y, float)); R_ = s.at(a, y) + lift; return np.stack([np.sin(a) * R_, y, s.z0 + np.cos(a) * R_], -1)
def sample(fs, ys, m, z0): a = np.arange(m) / m * 2 * np.pi; return np.stack([ray(fs, np.tile([0, y, z0], (m, 1)), dirs(a)) for y in ys])
M, ZT = 48, .012; TY = np.array([1.335, 1.305, 1.27, 1.235, 1.20, 1.16, 1.12, 1.08, 1.04, 1.01, .985]); aT = np.arange(M) / M * 2 * np.pi
r3 = sample([TORSO], TY, M, ZT); r2 = sample([YOKE], TY, M, ZT); front = np.abs(np.cos(aT)) > .55
for i in range(len(TY)):                        # rows without a hit take the row below
    pass
base_ = np.array([fill(r) if np.isfinite(r).sum() > 8 else np.full(M, np.nan) for r in r3])
for i in range(len(TY) - 2, -1, -1): base_[i] = np.where(np.isfinite(base_[i]) & (np.isfinite(r3[i]) | front), base_[i], base_[i + 1])
base_[-1] = np.maximum(base_[-1], base_[-3] - .004); base_[-2] = np.maximum(base_[-2], base_[-3] - .004); base_ = gf(base_, (.5, .8), mode=('nearest', 'wrap'))
t_ = sm(1.235, 1.325, TY)[:, None]; under = np.where(np.isfinite(r2) & front, r2 - .006, base_ - .02); under = np.minimum(under, base_ + .004); TR = base_ * (1 - t_) + under * t_
# cloth pulled by the belt: soft folds that run up from the waist and out from the armpits
fold = np.zeros_like(TR); g = np.random.default_rng(4)
for k in range(15): c = (k + g.uniform(-.3, .3)) / 15 * 2 * np.pi; w_ = g.uniform(.05, .09); lean = g.uniform(-.5, .5); h = g.uniform(.004, .0085); aa = (aT[None] - c - lean * (TY[:, None] - 1.0) + np.pi) % (2 * np.pi) - np.pi; fold += h * (np.exp(-(aa / w_) ** 2) - .6 * np.exp(-(aa / w_ / 2.4) ** 2)) * sm(1.27, 1.06, TY)[:, None]
blouse = .010 * np.exp(-((TY - 1.075) / .035) ** 2)[:, None]; TOR = Ring(TR + fold + blouse, TY, ZT); TFOLD = fold
K, ZS, YW = 72, .018, 1.004; aS = np.arange(K) / K * 2 * np.pi; ST = np.array([0, .06, .18, .34, .52, .70, .86, .95, 1.]); sy = YW - ST * (YW - .505); r1 = sample([SKIRT], sy, K, ZS)
r1 = np.array([fill(r) if np.isfinite(r).sum() > 8 else np.full(K, np.nan) for r in r1])
for i in range(1, len(sy)): r1[i] = np.where(np.isfinite(r1[i]), r1[i], r1[i - 1])
for i in range(len(sy) - 2, -1, -1): r1[i] = np.where(np.isfinite(r1[i]), r1[i], r1[i + 1])
ext = np.zeros(K); g = np.random.default_rng(9)
for k in range(17): c = (k + g.uniform(-.32, .32)) / 17 * 2 * np.pi; w_ = g.uniform(.055, .10); aa = (aS - c + np.pi) % (2 * np.pi) - np.pi; ext += g.uniform(.5, 1.2) * (np.exp(-(aa / w_) ** 2) - .55 * np.exp(-(aa / w_ / 2.) ** 2))
r1 = r1 + ext[None] * .009 * ST[:, None] ** .8 - .004 * ST[:, None] + .013 * (sm(.1, .5, np.cos(aS)) * (1 - .5 * np.exp(-(np.sin(aS) / .2) ** 2)))[None] * sm(.15, .75, ST)[:, None]; SK = Ring(r1, sy, ZS); SFOLD = r1 - gf(r1, (0, 2.6), mode='wrap')
hem = .007 + .007 * np.abs(g.normal(0, 1, K)); hem = .5 * hem + .5 * gf(hem, 1., mode='wrap')
for c, h, w_ in ((5, .050, 1), (19, .034, 1), (33, .060, 1), (34, .035, 1), (46, .030, 1), (58, .052, 1), (66, .028, 1)): hem[c] += h          # tears

# ---------------------------------------------------------------- painting: x, y, w, h on the sheet and real size in mm
R = dict(front=(0, 0, 480, 440), back=(480, 0, 480, 440), skirt=(0, 440, 960, 440), hemp=(0, 880, 960, 144), sleeve=(960, 0, 448, 512), wrap=(960, 512, 448, 320), dark=(960, 832, 448, 192), pants=(1408, 0, 384, 320), shoe=(1792, 0, 256, 320), head=(1408, 320, 640, 288), roll=(1408, 608, 640, 96), rope=(1408, 704, 640, 96), collar=(1408, 800, 640, 72), p0=(1408, 872, 152, 152), p1=(1560, 872, 152, 152), p2=(1712, 872, 152, 152), p3=(1864, 872, 152, 152))
SIZE = dict(front=(560, 500), back=(560, 500), skirt=(1330, 505), hemp=(900, 135), sleeve=(420, 520), wrap=(410, 330), dark=(420, 180), pants=(520, 290), shoe=(260, 330), head=(620, 200), roll=(620, 80), rope=(600, 60), collar=(900, 60), p0=(130, 130), p1=(130, 130), p2=(130, 130), p3=(130, 130))
XW, YT = .28, 1.46                              # half width and top of the front / back pictures (m)
col = lambda *c: np.array(c) / 255.
mix = lambda a, b, t: a + (b - a) * np.clip(np.asarray(t), 0, 1)[..., None]
class Panel:
    """albedo, height in mm, shade; painted at twice the size (after civs.py)"""
    def __init__(s, reg, seed, tone):
        x, y, w, h = R[reg]; s.reg, s.w, s.h = reg, w * 2, h * 2; s.mx, s.my = SIZE[reg][0] / s.w, SIZE[reg][1] / s.h; s.mm = (s.mx + s.my) / 2; s.r = np.random.default_rng(seed); s.C = np.ones((s.h, s.w, 3)) * tone; s.H = np.zeros((s.h, s.w)); Y, X = np.mgrid[0:s.h, 0:s.w]; s.Y, s.X = Y * s.my, X * s.mx; s.rough = np.full((s.h, s.w), .94); s.metal = 0
    def n(s, sc): v = gf(s.r.standard_normal((s.h, s.w)), sc, mode='wrap'); v = v - v.mean(); return v / v.std()
    def mmn(s, y, x): return s.n((max(y / s.my, .5), max(x / s.mx, .5)))
    def fb(s, mm): return sum(s.mmn(mm / 2 ** i, mm / 2 ** i) * .5 ** i for i in range(4)) / 1.15
    def weave(s, k=1., p=2.6):
        """coarse hand-spun hemp: thread by thread, thick and thin"""
        wob = s.mmn(18, 18) * .35; i, j = s.X / p + wob, s.Y / p + s.mmn(18, 18) * .35; on = (np.floor(i) + np.floor(j)) % 2 == 0; fi, fj = i % 1, j % 1; prof = np.where(on, np.sin(np.pi * fi) ** .7 * (.5 + .5 * np.sin(np.pi * fj)), np.sin(np.pi * fj) ** .7 * (.5 + .5 * np.sin(np.pi * fi)))
        a, c = s.mmn(.9, 28), s.mmn(28, .9); slub = np.clip(s.mmn(1., 9) - 1.8, 0, 1.3) + np.clip(s.mmn(9, 1.) - 1.8, 0, 1.3); s.C *= (1 + k * (.34 * (prof - .5) + .032 * a + .032 * c + .13 * slub))[..., None]; s.H += k * (.45 * prof + .10 * a + .10 * c + .28 * slub); s.C *= (1 + .10 * s.fb(70) + .06 * s.fb(16))[..., None]; return s
    def relief(s, D, shade=.10): s.H += D; e = gf(D, 1.5); s.C *= np.clip(1 + shade * np.clip(e, -5, 2.5), .42, 1.22)[..., None]; return s
    def folds(s, L, shade=.17):
        for pts, wd, ht in L:
            pts = np.array(pts, float); t = np.linspace(0, 1, 40); q = np.linspace(0, 1, len(pts)); c = np.stack([gf(np.interp(t, q, pts[:, k]), 3, mode='nearest') for k in (0, 1)], 1); I = np.zeros((s.h, s.w), np.float32)
            for i in range(39): cv2.line(I, tuple(int(v) for v in c[i] / [s.mx, s.my] * 8), tuple(int(v) for v in c[i + 1] / [s.mx, s.my] * 8), float(np.sin(np.pi * min(1, .12 + i / 39 * .88)) ** .6), max(1, int(wd * .5 / s.mm)), cv2.LINE_AA, 3)
            g1 = gf(I, wd / s.mm * .55); g1 /= max(g1.max(), 1e-6); g2 = gf(I, wd / s.mm * 1.3); g2 /= max(g2.max(), 1e-6); D = ht * (g1 - .55 * g2); s.H += D; s.C *= np.clip(1 + shade * np.clip(D / 2.2, -1.8, .9), .5, 1.2)[..., None]
        return s
    def crumple(s, ht, mm): D = s.fb(mm); s.H += ht * D; s.C *= (1 + .04 * np.clip(D, -2, 2))[..., None]; return s
    def patch(s, cx, cy, w, h, rot, tone, seed):
        r = np.random.default_rng(seed); a = np.radians(rot); x, y = s.X - cx, s.Y - cy; u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a); u = u + 2. * s.mmn(14, 14) + v * r.uniform(-.1, .1); v = v + 2. * s.mmn(14, 14) + u * r.uniform(-.1, .1)
        e = np.minimum(w / 2 - np.abs(u), h / 2 - np.abs(v)); k = sm(-.7, .7, e + .7 * s.mmn(1., 1.)); prof = np.sin(u * np.pi / 2.1) * np.sin(v * np.pi / 2.1); base = s.C.mean((0, 1)) * tone * (1 + .15 * prof + .10 * s.fb(20))[..., None]
        s.C = mix(s.C, s.C * .50, np.exp(-(np.minimum(e, 0) / 3.5) ** 2) * (e < 0)); s.C = mix(s.C, base, k); s.H = s.H * (1 - .6 * k) + k * (1.2 + .4 * prof); return s.stitch(e - 4.5, np.where(w / 2 - np.abs(u) < h / 2 - np.abs(v), v, u), 1.1)
    def stitch(s, e, run, wd=1., c=(52, 42, 32), step=11.): q = np.exp(-(e / wd) ** 2) * sm(-.1, .25, np.sin(run * 2 * np.pi / step)); s.H += .6 * q - .8 * np.exp(-(e / (2.4 * wd)) ** 2) * (1 - q); s.C = mix(s.C, col(*c), .85 * q); return s
    def darn(s, cx, cy, n, l, rot):
        a = np.radians(rot); x, y = s.X - cx, s.Y - cy; u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a); v = v + 2. * s.mmn(10, 10); L = n * 6.; k = sm(L / 2 + 3, L / 2 - 3, np.abs(u)); c = np.exp(-(v / 1.5) ** 2) * k; s.C = mix(s.C, s.C * .25, .9 * c); s.H -= 1.2 * c
        st = np.exp(-((((u + v * .35) + 3) % 6 - 3) / .95) ** 2) * sm(l / 2, l / 2 - 1.2, np.abs(v)) * k; s.C = mix(s.C, col(60, 48, 36), .9 * st); s.H += .7 * st; return s
    def stain(s, k, c=(118, 100, 76), mm=45, lo=.5, where=1.): q = sm(lo, lo + 1.1, s.fb(mm) + .25 * s.fb(8)) * where; s.C = mix(s.C, s.C * (col(*c) / .62), k * q); s.rough += .03 * q; return s
    def mud(s, d, up, k=.9, c=(118, 94, 66)):
        """d = mm above the lower edge; caked at the bottom, splashes above"""
        q = np.clip(sm(up, up * .05, d + .28 * up * s.fb(45)) * .85 + .9 * sm(1.55, 1.9, s.mmn(2.6, 2.2)) * sm(up * 2.2, up * .2, d), 0, 1); s.C = mix(s.C, col(*c) * (.55 + .5 * s.C.mean(-1) / s.C.mean())[..., None], k * q); s.H = s.H * (1 - .5 * q) + .5 * q * s.mmn(3, 3); return s
    def edge(s, d): s.C = mix(s.C, s.C * .45, sm(3., 0, d + s.mmn(4, 1.)) * .8); return s
    def put(s, I):
        x, y, w, h = R[s.reg]; f = lambda a: cv2.resize(a.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA); H = gf(s.H, .7); N = np.stack([-np.gradient(H, axis=1) / s.mx, np.gradient(H, axis=0) / s.my, np.ones_like(H)], -1); N = f(N / np.linalg.norm(N, axis=-1, keepdims=True)); cav = s.H - gf(s.H, 7); ao = np.clip(1 + .16 * np.clip(cav, -3, .6), .55, 1)
        I[0][y:y + h, x:x + w] = f(np.clip(s.C * (.5 + .5 * ao)[..., None], 0, 1)); I[1][y:y + h, x:x + w] = N / np.linalg.norm(N, axis=-1, keepdims=True); I[2][y:y + h, x:x + w] = np.dstack([f(ao), f(np.clip(s.rough, 0, 1)), np.zeros((h, w))])
PALE = col(224, 214, 193); BROWN, GREY, LIGHT, DARK = np.array([.72, .60, .47]), np.array([.72, .74, .74]), np.array([1.16, 1.14, 1.08]), np.array([.55, .49, .43])
HEMP, RAG = col(168, 148, 112), col(104, 84, 62)
def sheet():
    I = [np.full((SH, SW, 3), .4), np.zeros((SH, SW, 3)), np.zeros((SH, SW, 3))]; I[1][..., 2] = 1; I[2][...] = (1, .94, 0); r = np.random.default_rng(5); j = lambda k: r.normal(0, k); w0 = 560.
    def chest(reg, seed, sgn):                  # the folds of the mesh are painted where they are
        p = Panel(reg, seed, PALE).weave(); X = (p.X - w0 / 2) / 1e3; y = YT - p.Y / 1e3; a = np.arcsin(np.clip(X / .185, -1, 1)); a = a if sgn > 0 else np.pi - a; D = Ring(TFOLD, TY, 0).at(a, np.clip(y, TY.min(), TY.max())) * 1e3; p.relief(D * sm(1.3, 1.1, y), .085)
        pull = [([(w0 / 2 + s * (128 + j(6)), 185 + 22 * i), (w0 / 2 + s * (80 + j(9)), 205 + 34 * i), (w0 / 2 + s * (18 + j(12)), 215 + 50 * i)], 10, 4.6 - .7 * i) for s in (-1, 1) for i in range(4)]; top = [([(w0 / 2 + s * (60 + 22 * i + j(5)), 40 + 10 * i), (w0 / 2 + s * (95 + 20 * i + j(5)), 105 + 14 * i)], 8, 2.6) for s in (-1, 1) for i in range(3)]; return p.folds(pull + top).crumple(1.3, 30)
    p = chest('front', 1, 1); p.patch(368, 300, 78, 88, 5, GREY, 3).patch(196, 372, 70, 62, -8, BROWN, 4).darn(335, 398, 8, 13, 20).stain(.45, mm=28).stain(.35, (96, 84, 70), 60, .7).put(I)
    p = chest('back', 2, -1); p.patch(372, 262, 92, 80, -9, DARK, 8).darn(190, 380, 8, 13, 68); p.C = mix(p.C, p.C * col(204, 188, 164), .6 * np.exp(-((p.X - 280) / 90) ** 2 - ((p.Y - 200) / 130) ** 2)); p.stain(.45, mm=28).stain(.35, (96, 84, 70), 60, .7).put(I)
    p = Panel('skirt', 3, PALE).weave(); F = np.concatenate([SFOLD, SFOLD[:, :1]], 1) * 1e3; p.relief(cv2.remap(F.astype(np.float32), (p.X / p.X.max() * K).astype(np.float32), np.interp(p.Y / p.Y.max(), ST, np.arange(len(ST))).astype(np.float32), cv2.INTER_CUBIC), .075)
    p.folds([([(x := 1330 * (i + .5) / 30 + j(10), 0), (x + j(6), 50), (x + j(10), r.uniform(80, 190))], r.uniform(4, 8), r.uniform(1.4, 3.)) for i in range(30)]).crumple(1.2, 34); p.patch(1105, 200, 96, 84, 6, DARK, 14).patch(470, 330, 84, 96, -7, GREY, 15).patch(760, 170, 76, 72, 9, LIGHT, 16).darn(910, 300, 10, 14, 84).darn(330, 180, 7, 13, 78).stain(.45, mm=30)
    e = p.X - 78 - 10 * np.sin(p.Y / 90.); p.C = mix(p.C, p.C * .35, np.exp(-(np.minimum(e, 0) / 5.) ** 2) * (e < 0)); p.H += 1.6 * sm(-1, 1, e) * sm(60, 0, e); p.stitch(e - 9, p.Y); lo = np.interp(p.X / p.X.max() * K, np.arange(K + 1), np.r_[hem, hem[0]]); p.mud(505 - p.Y, 150, .85, (176, 152, 116)).edge(505 - p.Y).put(I)       # the hem of the mesh is the lower edge of the picture
    p = Panel('sleeve', 4, PALE).weave(); L = []
    for i in range(14): y = 205 + 11 * i + j(4); x = r.uniform(0, 420); L.append(([(x - 85, y + 24 + j(8)), (x, y + j(5)), (x + 85, y + 22 + j(8))], r.uniform(6, 11), r.uniform(3., 5.4)))
    for i in range(9): y = 385 + 12 * i + j(4); x = r.uniform(0, 420); L.append(([(x - 80, y + j(8)), (x, y + 7 + j(4)), (x + 80, y + j(8))], r.uniform(5, 8), r.uniform(1.8, 3.4)))
    for i in range(8): x = 420 * (i + .5) / 8 + j(12); L.append(([(x, 20), (x + j(18), 100), (x + j(24), 200)], r.uniform(8, 13), r.uniform(1.8, 3.4)))
    p.folds(L).crumple(1.2, 24).patch(300, 265, 92, 104, 6, BROWN, 11).stain(.4, mm=28).mud(520 - p.Y, 90, .5).put(I)
    p = Panel('hemp', 5, HEMP).weave(1.2); p.crumple(1.4, 22).stain(.6).edge(np.minimum(p.Y, 135 - p.Y)).put(I); p = Panel('dark', 6, RAG).weave(1.1); p.crumple(1.4, 24).stain(.5, (150, 120, 84)).put(I)
    p = Panel('pants', 7, col(112, 98, 78)).weave(1.1); p.folds([([(520 * (i + .5) / 9 + j(10), 0), (520 * (i + .5) / 9 + j(18), 150), (520 * (i + .5) / 9 + j(20), 285)], r.uniform(8, 14), r.uniform(2.5, 5)) for i in range(9)]).crumple(1.8, 24).patch(150, 190, 96, 90, 6, LIGHT, 21).patch(390, 170, 84, 92, -6, BROWN, 22).stain(.6).mud(290 - p.Y, 70, .7).put(I)
    p = Panel('wrap', 8, col(150, 132, 100)).weave(1.2); v = (p.Y + p.X * (43. / 410) + 2.2 * p.mmn(8, 60)) / 43.; q = v % 1; tone = r.normal(0, .07, 32)[np.floor(v).astype(int) % 32]; p.C *= (1 + tone)[..., None]; p.H += 2.6 * q - 1.2 * np.exp(-(q / .06) ** 2); p.C *= (1 - .60 * np.exp(-(q / .10) ** 2) - .14 * (1 - q) - .22 * sm(.93, 1., q))[..., None]; p.crumple(1., 20).stain(.7).mud(330 - p.Y, 190, .92, (104, 82, 57)).put(I)
    p = Panel('head', 9, col(146, 131, 104)).weave(1.1); v = (p.Y + 26 * np.sin(p.X * 2 * np.pi / 620 + .6) + 5 * p.mmn(22, 50)) / 40.; q = v % 1; p.H += 2.8 * np.sin(np.pi * q) ** .7; p.C *= (.70 + .34 * np.sin(np.pi * q) ** .5)[..., None]; p.crumple(1.4, 20).stain(.5, mm=30).stain(.45, (90, 78, 64), 50, .5).put(I)
    p = Panel('roll', 10, col(138, 123, 97)).weave(1.1); q = (p.X / 52. + p.Y / 80. * 1. + .10 * p.mmn(16, 30)) % 1; p.H += 3.4 * np.sin(np.pi * q) ** .7; p.C *= (.52 + .50 * np.sin(np.pi * q) ** .5)[..., None]; p.stain(.6).put(I)
    p = Panel('rope', 11, col(140, 116, 78)); q = (p.X / 20. + p.Y / 60. * 2. + .06 * p.mmn(9, 20)) % 1; b = np.sin(np.pi * q); fib = p.n((1.0, 7)); p.H += 3.2 * b + .5 * fib; p.C *= (.42 + .60 * b ** .6 + .13 * fib)[..., None]; p.stain(.5).put(I)
    p = Panel('collar', 12, RAG).weave(1.); e = np.minimum(p.Y, 60 - p.Y); p.H += np.minimum(e, 7) * .25; p.stitch(e - 9, p.X, .9, (176, 156, 120), 10.); p.crumple(.9, 16).stain(.5, (150, 120, 84)).put(I)
    for i, t in enumerate((col(150, 124, 88), col(96, 84, 70), col(182, 166, 130), col(126, 92, 62))):
        p = Panel(f'p{i}', 20 + i, t).weave(1.4, 3.0); e = np.minimum(np.minimum(p.X, 130 - p.X), np.minimum(p.Y, 130 - p.Y)); run = np.where(np.minimum(p.X, 130 - p.X) < np.minimum(p.Y, 130 - p.Y), p.Y, p.X); p.crumple(1.2, 26).stitch(e - 15, run, 1.4, (44, 34, 26) if i != 1 else (176, 156, 120), 14.).stain(.5).edge(e).put(I)
    p = Panel('shoe', 13, col(142, 120, 82)); a, c = np.sin(p.X * 2 * np.pi / 13 + .9 * p.mmn(12, 12)), np.sin(p.Y * 2 * np.pi / 10 + .9 * p.mmn(12, 12)); q = np.where((np.floor(p.X / 13) + np.floor(p.Y / 10)) % 2 > 0, a, c); p.H += 1.1 * q + .25 * p.n((.8, 5)); p.C *= (.78 + .20 * q + .09 * p.n((.8, 6)))[..., None]; p.stain(.9, (98, 82, 62), 60, .1).put(I)
    os.makedirs(f'{OUT}/tex', exist_ok=True)
    for k, a, q in (('base', I[0], 88), ('normal', I[1] * .5 + .5, 82), ('orm', I[2], 80)):
        a = a if k != 'orm' else cv2.resize(a.astype(np.float32), (1024, 512), interpolation=cv2.INTER_AREA); f = f'{OUT}/tex/army_rags_{k}.jpg'; cv2.imwrite(f, (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q]); print(k, os.path.getsize(f) // 1024, 'KB')
def uv(n, u, v, pad=2.): x, y, w, h = R[n]; u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); return np.stack([(x + pad + np.clip(u, 0, 1) * (w - 2 * pad)) / SW, (y + pad + np.clip(v, 0, 1) * (h - 2 * pad)) / SH], -1)

# ---------------------------------------------------------------- mesh pieces
PARTS = []
def put(mesh, V, N, U, F, c, w): N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12); c = np.broadcast_to(np.asarray(c, float), (len(V),)) * (1.14 if mesh == 'Cloth' else 1); PARTS.append([mesh, np.asarray(V, float), N, np.asarray(U, float), np.asarray(F, int), np.clip(np.repeat(c[:, None], 3, 1), 0, 1), w])
def grid(mesh, G, U, c, w, out=None, shut=False):
    """rows x cols x 3; out = outside direction per point (or a point inside); shut = last column repeats the first"""
    r, k = G.shape[:2]; i = np.arange(r * k).reshape(r, k); a, b, e, f = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(); F = np.concatenate([np.stack([a, e, f], 1), np.stack([a, f, b], 1)]); du, dv = np.gradient(G, axis=1), np.gradient(G, axis=0)
    if shut: du[:, 0] = du[:, -1] = (G[:, 1] - G[:, -2]) / 2
    N = np.cross(dv, du).reshape(-1, 3); V = G.reshape(-1, 3); o = V - out if np.ndim(out) == 1 else out.reshape(-1, 3)
    if (N * o).sum() < 0: N = -N; F = F[:, ::-1]
    A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); put(mesh, V, N, U.reshape(-1, 2), F[A > 1e-10], np.asarray(c, float).reshape(-1) if np.ndim(c) else c, w)
def keep(mesh, f, name, whole, gain=1., u=None):
    i, F = np.unique(f, return_inverse=True); q = (UV[i] - (np.array(whole[:2]) + 2.)) / (np.array(whole[2:]) - 4.); c = C[i]; c = np.clip(c / np.percentile(c, 92), 0, 1) * gain; put(mesh, P[i], N0[i], uv(name, q[:, 0], q[:, 1]) if u is None else u(i), F.reshape(-1, 3), c, W[i])
def tube(mesh, path, rad, name, reps, c, w, up=np.array([0, 1., 0]), ns=7, shut=False, flat=1.):
    """a rope or roll along a path; picture runs along it"""
    T = np.gradient(path, axis=0)
    if shut: T[0] = T[-1] = path[1] - path[-2]
    T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.cross(T, up); S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-9; B = np.cross(S, T); rad = np.broadcast_to(np.asarray(rad, float), (len(path),)); k = np.linspace(0, 2 * np.pi, ns + 1)
    out = S[None] * np.cos(k)[:, None, None] + B[None] * np.sin(k)[:, None, None]; G = path[None] + (S[None] * np.cos(k)[:, None, None] * flat + B[None] * np.sin(k)[:, None, None]) * rad[None, :, None]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; l /= l[-1]
    # the picture repeats `reps` times: cut the tube there
    cuts = np.unique(np.round(np.linspace(0, len(path) - 1, reps + 1)).astype(int))
    for a, b in zip(cuts[:-1], cuts[1:]): s = np.s_[a:b + 1]; q = (l[s] - l[a]) / (l[b] - l[a]); g_ = G[:, s]; grid(mesh, g_, uv(name, q[None], (k / (2 * np.pi))[:, None]), c, w(g_.reshape(-1, 3)), out[:, s])
JN = [J['nodes'][x]['name'] for x in J['skins'][0]['joints']]
def skirt_w(V):
    """old weights, but the front follows the thigh more closely: the knee came through when running"""
    w = carry(V, wS).copy(); k = .8 * sm(.93, .72, V[:, 1]) * sm(.0, .09, V[:, 2]) * sm(.0, .05, np.abs(V[:, 0])); r_ = JN.index('Root'); g_ = w[:, r_] * k; w[:, r_] -= g_; t = np.where(V[:, 0] > 0, JN.index('Thigh.R'), JN.index('Thigh.L')); w[np.arange(len(V)), t] += g_; return w
wT, wS, wY = carrier([TORSO]), carrier([SKIRT]), carrier([YOKE]); head = lambda V: np.eye(15)[np.full(len(V), HEAD)]

def chest_uv(V, back, arc=None):
    x = V[:, 0] if arc is None else arc; Yr = YT - .02 - .28 * np.sqrt(V[:, 0] ** 2 + .07 ** 2); y = np.hypot(np.maximum(Yr - V[:, 1], 0), .55 * (V[:, 2] - .0)) + .02; k = sm(1.28, 1.12, V[:, 1]); y = y * (1 - k) + (YT - V[:, 1]) * k; return uv('back' if back else 'front', .5 + (x if not back else x) / (2 * XW), y / .50)
def rim(f):
    """the old shoulder mesh ends in a saw edge at the neck and on the arms: move the edge onto a clean line"""
    _, wd = np.unique(P.round(4), axis=0, return_inverse=True); wd = wd.ravel(); g = wd[f]; e = np.sort(np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]), 1); e, n_ = np.unique(e, axis=0, return_counts=True); b = np.zeros(wd.max() + 1, bool); b[e[n_ == 1]] = True; b = b[wd] & np.isin(np.arange(len(P)), f)
    k = b & (P[:, 1] > 1.40) & (np.abs(P[:, 0]) < .11); P[k, 1] = np.where(P[k, 2] > .02, np.maximum(P[k, 1], 1.446), np.maximum(P[k, 1], 1.462))
    for i, s in enumerate((-1, 1)):
        q = P[np.unique([x for x in SLEEVES if mid(x)[0] * s > 0][0])]; hi, lo = q[q[:, 1] > 1.22].mean(0), q[(q[:, 1] < 1.12) & (q[:, 1] > 1.0)].mean(0); D = (lo - hi) / np.linalg.norm(lo - hi); k = b & (P[:, 0] * s > .172) & (P[:, 1] < 1.33); t = (P[k] - hi) @ D; end = np.percentile(t, 80) + .006; m = t > end - .07; j = np.flatnonzero(k)[m]; P[j] += np.outer(end - t[m], D); ax = P[j] - hi; ax -= np.outer(ax @ D, D); ax /= np.linalg.norm(ax, axis=1, keepdims=True); o = hi + D * end; rs = ray([x for x in SLEEVES if mid(x)[0] * s > 0], np.tile(o, (len(j), 1)), ax); g_ = np.isfinite(rs); P[j[g_]] = (o + ax * (rs + .0035)[:, None])[g_]
        j = np.unique([x for x in SLEEVES if mid(x)[0] * s > 0][0]); t = (P[j] - hi) @ D; ax = P[j] - hi - np.outer(t, D); P[j] -= ax * (.13 * sm(end - .004, end - .022, t))[:, None]      # the sleeve starts inside the shoulder
def jacket():
    for back in (0, 1):                         # torso, two halves that meet under the arms
        a = np.linspace(-np.pi / 2, np.pi / 2, M // 2 + 1) + np.pi * back; G = np.stack([TOR.p(a, y) for y in TY]); s = np.linalg.norm(np.diff(G, axis=1), axis=2); s = np.concatenate([np.zeros((len(TY), 1)), np.cumsum(s, 1)], 1); s -= s[:, M // 4:M // 4 + 1]; s *= (1 if not back else -1); b = sm(1.30, 1.15, TY)[:, None]; arc = G[..., 0] * (1 - b) + s * b
        ao = np.clip(.80 + 14 * TFOLD[:, (np.round(a / (2 * np.pi) * M).astype(int)) % M], .55, 1) * (1 - .30 * np.exp(-(TY - 1.03) / .025))[:, None] * (1 - .30 * np.abs(np.sin(a))[None] ** 6); D = 1e-3; Nn = dirs(a)
        grid('Cloth', G, chest_uv(G.reshape(-1, 3), back, arc.ravel()), ao, carry(G.reshape(-1, 3), wT), np.broadcast_to(Nn, G.shape))
        q = PARTS[-1]; a2 = a[None] * np.ones((len(TY), 1)); y2 = TY[:, None] * np.ones(len(a)); da = .06; tu = TOR.p(a2 + da, y2) - TOR.p(a2 - da, y2); tv = TOR.p(a2, np.minimum(y2 + .02, TY[0])) - TOR.p(a2, np.maximum(y2 - .02, TY[-1])); N = np.cross(tv, tu).reshape(-1, 3); N *= -np.sign((N * np.broadcast_to(Nn, G.shape).reshape(-1, 3)).sum(1, keepdims=True)) * -1; q[2] = N / np.linalg.norm(N, axis=1, keepdims=True)
    # shoulders: the old mesh, without what the torso hides, shaded like the torso where they meet
    f = YOKE; q = P[f]; a = np.arctan2(q[..., 0], q[..., 2] - ZT); rr = np.hypot(q[..., 0], q[..., 2] - ZT); f = f[~((rr < TOR.at(a, np.clip(q[..., 1], TY.min(), TY.max())) - .003) & (q[..., 1] < 1.32)).all(1)]
    rim(f)
    tn = np.concatenate([p[2] for p in PARTS]); tv = np.concatenate([p[1] for p in PARTS]); tc = np.concatenate([p[5][:, 0] for p in PARTS]); tr = cKDTree(tv); vest = (P[f][..., 2] > .02).all(1) & (np.abs(P[f][..., 0].mean(1) + .0) < .75 * (P[f][..., 1].mean(1) - 1.335)); L = []
    for sel, mesh in ((~vest, 'Cloth'), (vest, 'Soldier')):
        g = f[sel]
        for back in ((0, 1) if mesh == 'Cloth' else (0,)):
            h = g[(P[g][..., 2].mean(1) < .0) == bool(back)] if mesh == 'Cloth' else g; i, F = np.unique(h, return_inverse=True); D, k = tr.query(P[i], 3); m = (sm(.045, .008, D[:, 0]) * sm(.17, .12, np.abs(P[i, 0])))[:, None]; N = N0[i] * (1 - m) + tn[k].mean(1) * m; c = np.clip(C[i] / np.percentile(C[YOKE], 85), 0, 1); c = .55 + .42 * c; c = c * (1 - m[:, 0]) + tc[k].mean(1) * m[:, 0]
            put(mesh, P[i], N, chest_uv(P[i], back) if mesh == 'Cloth' else uv('hemp', .5 + P[i, 0] * 1.1, (1.47 - P[i, 1]) / .135), F.reshape(-1, 3), c * (.8 if mesh == 'Soldier' else 1), W[i])
    for f in SLEEVES: keep('Cloth', f, 'sleeve', (512, 1024, 512, 512))
    a = np.linspace(0, 2 * np.pi, K + 1); h = np.r_[hem, hem[0]]; G = np.stack([SK.p(a, y) for y in sy]); G[..., 1] += h[None] * sm(.55, 1., ST)[:, None]; fo = np.concatenate([SFOLD, SFOLD[:, :1]], 1); ao = np.clip(.88 + 14 * fo, .55, 1) * (1 - .2 * np.exp(-ST / .05))[:, None]
    grid('Cloth', G, uv('skirt', a[None] / (2 * np.pi), ST[:, None]), ao, skirt_w(G.reshape(-1, 3)), np.broadcast_to(dirs(a), G.shape), True)
def front_z(x, y):
    """depth of the outermost cloth in front of (x, y)"""
    o = np.stack([x, y, np.full(len(x), -.0)], 1); t = ray([YOKE], o, np.tile([0, 0, 1.], (len(x), 1))); a = np.linspace(-1.5, 1.5, 121); r = []
    for xi, yi, ti in zip(x, y, t): q = TOR.p(a, np.full(121, yi)) if yi < TY[0] else np.zeros((1, 3)); z = np.interp(xi, q[:, 0], q[:, 2]) if yi < TY[0] else -9; r.append(np.nanmax([z, ti if np.isfinite(ti) else -9]))
    return np.array(r)
def collar():
    neck = [f for f in SO if box(f)[0][1] > 1.38 and box(f)[1][1] < 1.5][0]; q = P[np.unique(neck)]; cz = (q[:, 2].min() + q[:, 2].max()) / 2; tr = carrier([YOKE, TORSO])
    def band(path, out, wid, lift, name, rep, c, nc=4):
        T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.cross(out, T); S /= np.linalg.norm(S, axis=1, keepdims=True); e = np.array([-1, -.93, 0, .93, 1]) * wid / 2; h = np.array([-.003, 1, 1.25, 1, -.003]) * lift; G = np.stack([path + S * x + out * y for x, y in zip(e, h)]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; V = G.reshape(-1, 3); grid('Soldier', G, uv(name, (l / .9)[None], np.array([0, .04, .5, .96, 1])[:, None]), np.array([.55, .95, 1, .95, .55])[:, None] * np.ones(len(path)) * c, carry(V, tr), np.broadcast_to(out, G.shape))
    def lay(x, y): z = gf(front_z(x, y), 1.2, mode='nearest'); return np.stack([x, y, z], 1)
    def nout(p): o = np.stack([1.1 * p[:, 0], np.interp(p[:, 1], [1.2, 1.45], [.02, .12]), p[:, 2] - ZT], 1); return o / np.linalg.norm(o, axis=1, keepdims=True)
    t = np.linspace(0, .74, 9); un = lay(-.070 + .125 * t, 1.432 - .165 * t); t = np.linspace(0, 1, 17); ov = lay(.070 - .208 * t ** 1.05, 1.432 - .395 * t); a = np.linspace(.62, 2 * np.pi - .62, 21); rx, rz = .083, .066; ne = np.stack([rx * np.sin(a), 1.446 + .010 * (1 - np.cos(a)) / 2, cz + rz * np.cos(a)], 1)
    one = np.concatenate([un[::-1][:-1], ne[::-1][1:-1]]); band_out = np.concatenate([nout(un[::-1][:-1]), (lambda o: o / np.linalg.norm(o, axis=1, keepdims=True))(np.stack([ne[::-1][1:-1, 0], np.full(19, .045), ne[::-1][1:-1, 2] - cz], 1))])
    full = np.concatenate([one, ov]); fo = np.concatenate([band_out, nout(ov)]); k = len(un) - 1; sf = gf(full, (1., 0), mode='nearest'); full[1:-1] = sf[1:-1]; fo = gf(fo, (1.2, 0), mode='nearest'); fo /= np.linalg.norm(fo, axis=1, keepdims=True); band(full, fo, .043, .0065, 'collar', 1, .95)
    full[-17:] += fo[-17:] * .004               # the left side lies over the right one
def belt():
    a = np.linspace(0, 2 * np.pi, 41); tr = carrier([SKIRT, TORSO]); w = lambda V: carry(V, tr); path = lambda y, tilt, ph: np.stack([np.sin(a) * (R_ := np.maximum(TOR.at(a, 1.01), SK.at(a, 1.0)) + .006), y + tilt * np.sin(a + ph), ZS * .5 + ZT * .5 + np.cos(a) * R_], 1)
    for y, t, p in ((1.030, .006, .5), (1.004, .005, 2.2)): tube('Soldier', path(y, t, p), .0125, 'rope', 2, .95, w, ns=5, shut=True, flat=.85)
    k = .34; c = SK.p(k, 1.0, .020) + [0, .016, 0]; t = np.linspace(0, 2 * np.pi, 11); o = dirs(np.array(k)); s = np.array([o[2], 0, -o[0]]); tube('Soldier', c + np.outer(np.sin(t), s) * .017 + np.outer(np.cos(t), [0, 1., 0]) * .015 + np.outer(np.sin(2 * t), o) * .004, .0105, 'rope', 1, 1., w, up=o, ns=6)       # knot
    for da, L, bend in ((.05, .23, .5), (-.05, .17, -.7)):
        t = np.linspace(0, 1, 9); aa = k + da + bend * .12 * np.sin(2.2 * t); pp = SK.p(aa, np.maximum(.995 - L * t, .52), .0125 + .006 * np.sin(np.pi * t)); pp[:, 1] = 1.004 - L * t; tube('Soldier', pp, np.interp(t, [0, .82, .87, 1], [.0085, .0085, .0125, .015]), 'rope', 1, .95, skirt_w, up=o, ns=6)
def patches():
    from scipy.ndimage import maximum_filter
    flat = {id(S): Ring(gf(maximum_filter(S.r, (1, 5), mode=('nearest', 'wrap')), (0, 1.2), mode=('nearest', 'wrap')), S.ys, S.z0) for S in (SK, TOR)}
    def sew(S, a, y, w, h, rot, i, tr, c=1.):
        q, qy = np.array([-1, -.94, -.5, 0, .5, .94, 1]), np.array([-1, -.93, 0, .93, 1]); X, Y = np.meshgrid(q * w / 2, qy * h / 2); r = np.radians(rot); jx, jy = rng.normal(0, .0022, X.shape), rng.normal(0, .0022, X.shape); x, yy = X * np.cos(r) - Y * np.sin(r) + jx, X * np.sin(r) + Y * np.cos(r) + jy; ed = np.maximum(np.abs(X) / w * 2, np.abs(Y) / h * 2) > .99; Ra = S.at(a, y); G = np.where(ed[..., None], S.p(a + x / Ra, y - yy, .0005), flat[id(S)].p(a + x / Ra, y - yy, .0014)); grid('Soldier', G, uv(f'p{i}', (q[None] + 1) / 2, (qy[:, None] + 1) / 2), np.where(ed, .5, c), skirt_w(G.reshape(-1, 3)) if tr is wS else carry(G.reshape(-1, 3), tr), np.broadcast_to(dirs(np.array(a)), G.shape))
    sew(SK, .50, .70, .125, .115, 6, 0, wS); sew(SK, 5.80, .80, .095, .105, -8, 1, wS); sew(SK, 3.45, .72, .13, .12, 5, 3, wS); sew(SK, 2.1, .66, .10, .11, -6, 2, wS); sew(TOR, 3.55, 1.17, .105, .10, 7, 0, wT)
def headcloth():
    cc = np.array([0, 1.622, .036]); m = 32; a = np.linspace(0, 2 * np.pi, m + 1)[:-1]; E = np.radians(np.arange(-25, 90, 2.5)); D = lambda e: np.stack([np.sin(a) * np.cos(e), np.sin(e) + 0 * a, np.cos(a) * np.cos(e)], 1); H = np.stack([ray([CAP], np.tile(cc, (m, 1)), D(np.full(m, e))) for e in E]); lo = np.array([E[np.flatnonzero(np.isfinite(H[:, i]))[0]] for i in range(m)]); lo = gf(lo, 1.2, mode='wrap') + .02
    H = np.array([np.interp(np.arange(len(E)), np.flatnonzero(k := np.isfinite(H[:, i])), H[k, i]) for i in range(m)]).T; t = np.array([0, .12, .28, .46, .66, .84, 1.]); e = lo[None] + (np.radians(89.9) - lo[None]) * t[:, None]; rr = np.stack([[np.interp(e[j_, i], E, H[:, i]) for i in range(m)] for j_ in range(len(t))]); rr[-1] = rr[-1].mean()
    ph = a[None] * 1 + 9 * t[:, None] * 1.3; rr = rr + .0045 + .0028 * np.sin(ph * 2 + 1) * np.sin(np.pi * t)[:, None]; G = cc + np.stack([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)], -1) * rr[..., None]; G = np.concatenate([G, G[:, :1]], 1); grid('Soldier', G, uv('head', np.linspace(0, 1, m + 1)[None], 1 - t[:, None]), np.array([.7, .85, .95, 1, 1, 1, 1])[:, None] * np.ones(m + 1), head(G.reshape(-1, 3)), cc, True)
    rim = G[0]; o = rim - cc; o[:, 1] = 0; o /= np.linalg.norm(o, axis=1, keepdims=True); th = np.linspace(0, 2 * np.pi, m + 1); tube('Soldier', rim + o * .003 + [0, .007, 0], .0125 + .0022 * np.sin(th * 7), 'roll', 1, 1., head, ns=6, shut=True, flat=.8)
    top = np.array([0, 1.722, .006]); prof = np.array([(.030, -.012), (.0255, .002), (.0285, .012), (.0275, .022), (.018, .031), (.0005, .034)]); b = np.linspace(0, 2 * np.pi, 13); V = top + np.stack([prof[:, :1] * np.sin(b), prof[:, 1:] * np.ones(13), prof[:, :1] * np.cos(b)], -1); V[..., 2] -= .25 * (V[..., 1] - top[1]); grid('Soldier', V, uv('head', np.linspace(.1, .45, 13)[None], np.linspace(.9, .3, 6)[:, None]), np.array([.55, .6, .9, 1, 1, 1])[:, None] * np.ones(13), head(V.reshape(-1, 3)), top, True)
    tube('Soldier', top + np.stack([.0265 * np.sin(b), .002 + 0 * b, .0265 * np.cos(b)], 1), .0042, 'rope', 1, .8, head, ns=5, shut=True)      # cord round the topknot
    bk = rim[m // 2] + [0, .006, -.012]; t = np.linspace(0, 1, 5); K_ = np.linspace(0, np.pi, 6); S = bk + np.stack([np.linspace(-1, 1, 7)[None] * .019 * np.ones((6, 1)), np.cos(K_)[:, None] * .0135 * (1 - .35 * np.linspace(-1, 1, 7) ** 2), -np.sin(K_)[:, None] * .013 * (1 - .4 * np.linspace(-1, 1, 7) ** 2)], -1); grid('Soldier', S, uv('roll', np.linspace(.1, .3, 7)[None], np.linspace(0, 1, 6)[:, None]), 1., head(S.reshape(-1, 3)), bk + [0, 0, .01])
    for sx, L, w_ in ((-1, .105, .017), (1, .080, .015)):
        t = np.linspace(0, 1, 6); x = np.linspace(-1, 1, 4); T = bk + np.stack([sx * (.006 + .020 * t[:, None]) + x[None] * w_ * (.55 + .45 * np.sin(np.pi * np.minimum(t * .7 + .1, 1)))[:, None], -.004 - L * t[:, None] - .012 * t[:, None] * x[None] * sx, -.006 - .016 * np.sin(2.4 * t)[:, None] + .003 * np.sin(x[None] * 3 + 5 * t[:, None])], -1); grid('Soldier', T, uv('hemp', .3 + .12 * sx + x[None] * .02, .1 + .8 * t[:, None]), .85, head(T.reshape(-1, 3)), np.broadcast_to([0, 0, -1.], T.shape))
def limbs():
    for f in PANTS: keep('Soldier', f, 'pants', (1024, 1024, 384, 256))
    for f in WRAPS: keep('Soldier', f, 'wrap', (1408, 1024, 640, 256))
    for f in SHOES: keep('Soldier', f, 'shoe', (1536, 1280, 256, 256))
    for f in GARTERS + CUFFS:
        c = mid(f); dark = c[1] > .8; keep('Soldier', f, 'dark', None or (0, 0, 9, 9), .95, lambda i: (lambda a: uv('dark' if dark else 'rope', 1 - np.abs(a) / np.pi if dark else (np.abs(a) / np.pi) * .5, (P[i, 1] - P[i, 1].min()) / np.ptp(P[i, 1]) * (.3 if dark else 1.)))(np.arctan2(P[i, 0] - c[0], P[i, 2] - c[2])))

# ---------------------------------------------------------------- write
def joined(mesh):
    A = {k: [] for k in OLD}; F = []; n = 0
    for m, V, N, U, f, c, w in PARTS:
        if m != mesh: continue
        o = np.argsort(-w, 1)[:, :4]; q = np.take_along_axis(w, o, 1); q = np.round(q / q.sum(1, keepdims=True) * 255).astype(int); q[:, 0] += 255 - q.sum(1); o = np.where(q > 0, o, 0)
        for k, v in (('POSITION', V.astype('<f4')), ('NORMAL', (N / np.linalg.norm(N, axis=1, keepdims=True)).astype('<f4')), ('TEXCOORD_0', (np.clip(U, 0, 1) * 65535 + .5).astype('<u2')), ('COLOR_0', (np.c_[c, np.ones(len(c))] * 65535 + .5).astype('<u2')), ('JOINTS_0', o.astype('u1')), ('WEIGHTS_0', q.astype('u1'))): A[k].append(v)
        F.append(f.reshape(-1) + n); n += len(V)
    A = {k: np.concatenate(v) for k, v in A.items()}; F = np.concatenate(F); u, F = np.unique(F, return_inverse=True); assert len(u) < 65535 and all(np.isfinite(v).all() for v in A.values()); print(mesh, len(F) // 3); return {k: v[u] for k, v in A.items()}, F.reshape(-1)
def save():
    for i, im in enumerate(J['images']):
        if 'gear_' in im['uri']: im['uri'] = im['uri'].replace('gear_', 'army_rags_'); J['textures'][i]['name'] = im['uri']            # no other mesh of this file uses the old sheet
    used, buf, av, ab, seen = {}, bytearray(), [], [], {}
    def view(data, target=None): buf.extend(b'\0' * (-len(buf) % 4)); v = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(data)}; v.update({'target': target} if target else {}); buf.extend(data); ab.append(v); return len(ab) - 1
    def old(i):
        if i in used: return used[i]
        a = json.loads(json.dumps(J['accessors'][i]))
        def mv(o):
            if 'bufferView' in o:
                b = o['bufferView']
                if b not in seen: v = J['bufferViews'][b]; assert 'byteStride' not in v; seen[b] = view(BIN[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']], v.get('target'))
                o['bufferView'] = seen[b]
        mv(a); [mv(a['sparse'][k]) for k in ('indices', 'values') if 'sparse' in a]; av.append(a); used[i] = len(av) - 1; return used[i]
    def fresh(X, ct, ty, tg, norm=False, mm=False): a = {'bufferView': view(np.ascontiguousarray(X).tobytes(), tg), 'componentType': ct, 'count': len(X), 'type': ty}; a.update({'normalized': True} if norm else {}); a.update({'min': X.min(0).tolist(), 'max': X.max(0).tolist()} if mm else {}); av.append(a); return len(av) - 1
    spec = dict(POSITION=(5126, 'VEC3', False, True), NORMAL=(5126, 'VEC3', False, False), TEXCOORD_0=(5123, 'VEC2', True, False), COLOR_0=(5123, 'VEC4', True, False), JOINTS_0=(5121, 'VEC4', False, False), WEIGHTS_0=(5121, 'VEC4', True, False))
    for m in J['meshes']:
        for p in m['primitives']:
            if m['name'] in PRS: A, F = joined(m['name']); p['attributes'] = {k: fresh(A[k], spec[k][0], spec[k][1], 34962, spec[k][2], spec[k][3]) for k in A}; p['indices'] = fresh(F.astype('<u2'), 5123, 'SCALAR', 34963); continue
            p['attributes'] = {k: old(i) for k, i in p['attributes'].items()}; p['indices'] = old(p['indices'])
            if 'targets' in p: p['targets'] = [{k: old(i) for k, i in t.items()} for t in p['targets']]
    for s in J['skins']: s['inverseBindMatrices'] = old(s['inverseBindMatrices'])
    for a in J.get('animations', []):
        for s in a['samplers']: s['input'], s['output'] = old(s['input']), old(s['output'])
    buf.extend(b'\0' * (-len(buf) % 4)); J['accessors'], J['bufferViews'], J['buffers'] = av, ab, [{'byteLength': len(buf)}]; js = json.dumps(J, separators=(',', ':'), ensure_ascii=False).encode(); js += b' ' * (-len(js) % 4); f = f'{OUT}/army_cloth.glb'
    open(f, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(buf)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf)); V = np.concatenate([p[1] for p in PARTS]); i = np.unique(BODY)
    print('triangles', sum(J['accessors'][p['indices']]['count'] // 3 for m in J['meshes'] for p in m['primitives']), 'KB', os.path.getsize(f) // 1024, 'box old', P[i].min(0).round(3), P[i].max(0).round(3), 'new', V.min(0).round(3), V.max(0).round(3))
if __name__ == '__main__': jacket(); collar(); belt(); patches(); headcloth(); limbs(); os.makedirs(f'{OUT}/tex', exist_ok=True); save(); sheet()
