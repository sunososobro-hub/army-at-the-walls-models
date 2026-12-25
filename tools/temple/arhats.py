"""Nine arhats of the temple: one body and robe, nine people.  python3 tools/temple/arhats.py [name ...]
Left shoulder covered, right shoulder in the under-robe or bare (the old way of wearing the kasaya). Which arhat is which is our own reading of the pose (推測)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figkit import *
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/taiwan/lowpoly/figures/')
S, C = lambda d: np.sin(np.radians(d)), lambda d: np.cos(np.radians(d))
SKIN, CREAM, GOLD, INK, WHITE, WOOD = map(lin, ('#d9b48f', '#dfd0ae', '#c9a24e', '#2c2320', '#ece6d8', '#6f5238'))

# ---------------- head ----------------
AZ = np.array([0, 9, 19, 31, 46, 68, 100, 140]); AZ = np.r_[-AZ[::-1][:-1], AZ, 180]; EL = np.array([-62, -44, -34, -26, -19, -12, -4, 4, 11, 20, 36, 60])
def head_sdf(p, o):
    q = p * A(1, 1, 1); m = q.copy(); m[..., 0] = np.abs(m[..., 0]); f, th = o.get('fat', 0), o.get('thin', 0)
    d = join(.06, ell(q, (0, .048, -.02), (.158, .165, .176)), ell(q, (0, -.055, .03), (.128 + .02 * f - .012 * th, .145, .133)), ell(q, (0, -.14, .062), (.07 + .04 * f, .05 + .012 * f, .062 + .012 * f)))
    d = join(.05, d, ell(m, (.084 + .012 * f, -.045 - .012 * f, .096), .046 + .014 * f), ell(q, (0, -.166 - .006 * f, .112), .032))
    d = join(.03, d, cap(m, (.02, .052, .15), (.088, .055, .118), .021 + .008 * o.get('brow', 0), .016)); d = carve(d, ell(m, (.057, .012, .178), (.036, .025, .034)), .025)
    if th: d = carve(d, ell(m, (.125, -.085, .1), (.03, .045, .05)), .05)
    d = join(.016, d, ell(m, (.055, .006, .13), (.03, .021, .024))); w = 1 + .25 * o.get('nose', 0)
    d = join(.022, d, cap(q, (0, .045, .148), (0, -.045, .187), .012 * w, .022 * w), ell(m, (.022 * w, -.052, .163), (.016 * w, .014, .02)))
    d = join(.03, d, ell(q, (0, -.102, .132), (.045, .026, .03)))
    if o.get('crown'): d = join(.07, d, ell(q, (0, .165, -.035), (.10, .055, .10)))
    if o.get('knobs'): d = join(.05, d, ell(m, (.06, .16, .05), .05), ell(q, (0, .2, -.04), .055), ell(m, (.09, .13, -.08), .055))
    return d

def head(o):
    """local axes, centre between the ears; returns a Fig"""
    f = Fig(); s = lambda p: head_sdf(p, o); AZ_, EL_ = (AZ, EL) if not o.get('coarse') else (AZ[(np.abs(AZ) != 100)], np.array([-62, -42, -30, -20, -11, -2, 8, 20, 38, 60])); az, el = np.meshgrid(AZ_, EL_); D = np.stack([S(az) * C(el), S(el), C(az) * C(el)], -1); O = A(0, -.012, .01); G = O + D * reach(s, O, D, .5, 120)[..., None]; top = O + A(0, 1, 0) * reach(s, O, A(0, 1, 0)[None], .5, 120)[0]
    skin = o.get('skin', SKIN); T = []; K = len(AZ_)
    for i in range(len(EL_) - 1):
        for j in range(K):
            a, b, c, d = G[i, j], G[i, (j + 1) % K], G[i + 1, (j + 1) % K], G[i + 1, j]; T += [[a, b, c], [a, c, d]] if (AZ_[j] >= 0) else [[a, b, d], [b, c, d]]
    if o.get('hood') is not None: T = [t for t in T if np.mean([p[2] for p in t]) > -.03]
    T += [] if o.get('hood') is not None else [[G[-1, j], G[-1, (j + 1) % K], top] for j in range(K)]; T = np.array(T); m = np.abs(T) * A(1, 0, 0) + T * A(0, 1, 1); g = lambda c, r: np.exp(-(((m - A(*c)) / r) ** 2).sum(-1))[..., None]
    col = skin * (1 - .42 * g((.055, .018, .15), A(.036, .022, .05))) * (1 - .2 * g((0, -.075, .16), A(.05, .014, .05))); col = col * (1 - A(-.05, .22, .22) * g((.088, -.05, .11), .05) * o.get('blush', .8)); col = col * (1 - A(0, .12, .14) * g((0, -.04, .19), .03))
    if o.get('stubble'): h = np.clip((T[..., 1:2] - .075 - .25 * np.maximum(T[..., 2:] - .08, 0)) / .04, 0, 1); col = col * (1 - o['stubble'] * h) + lin('#6d6a68') * o['stubble'] * h
    f.tris(T, col, 75)
    face = lambda x, y, up=.003: np.array([x, y, .5 - cast(A(x, y, .5)[None], A(0, 0, -1)[None], T)[0] + up])
    side = lambda a, e, up=.004: O + A(S(a) * C(e), S(e), C(a) * C(e)) * (reach(s, O, A(S(a) * C(e), S(e), C(a) * C(e))[None], .5, 120)[0] + up)
    f.face, f.side = face, side; lid = o.get('lid', .5)                                    # lid: 0 closed, 1 wide open
    for k in (-1, 1):
        L = lid * (o['wink'] if k < 0 and 'wink' in o else 1); xs = np.array([.029, .040, .055, .071, .085]); up_ = np.array([0, .011, .014, .010, -.001]) * (.25 + .75 * L); dn = -np.array([0, .007, .009, .007, -.001 * 0]) * (.5 + .5 * L); y0 = .004 + (.0 if L > .15 else -.004)
        hi = [face(k * x, y0 + u) for x, u in zip(xs, up_)]; lo = [face(k * x, y0 + d) for x, d in zip(xs, dn)]
        if L > .15:
            f.strip(lo[::k], hi[::k], WHITE * .93); ix = .054 if not o.get('look') else .054 + k * o['look']; r = .0095
            f.tris([[face(k * ix, y0 + .001, .006)] + [face(k * ix + r * math.cos(a) * .9, y0 + .001 + np.clip(r * math.sin(a), -.007, up_[2] * .92), .0055) for a in (t, t + math.pi / 3)] for t in np.arange(6) * math.pi / 3], INK)
        th = np.array([.002, .005, .006, .005, .002]) * o.get('liner', 1); f.strip([face(k * x, y0 + u - .001, .0075) for x, u in zip(xs, up_)][::k], [face(k * x, y0 + u + t, .006) for x, u, t in zip(xs, up_, th)][::k], INK if L > .15 else skin * .22)
        # ears: long lobes
        if o.get('hood') is None:
            lobe = o.get('lobe', 1); E = [(-.026, .052), (.004, .06), (.026, .04), (.02, -.008), (.004, -.05), (-.006, -.092 * lobe), (-.022, -.05), (-.032, .005)]; R = rot((0, 1, 0), k * 24); c = side(k * 94, 0, -.012) + A(0, -.005, 0)
            P = lambda u, v, w: c + R @ A(k * w * (1 if v > -.06 else .25), v, -u); rim = [P(-u, v, .024 + .012 * (u < 0)) for u, v in E]; ins = [P(-u * .55 - .002, v * .72, .013) for u, v in E]; bk = [P(-u * .8, v * .9, -.012 if v > -.03 else .012) for u, v in E]; w = -k
            f.grid([rim, ins], skin * A(.86, .74, .7), 40, True, w > 0); f.grid([bk, rim], skin, 60, True, w > 0); m0 = np.mean(ins, 0); f.tris([[ins[i], ins[(i + 1) % 8], m0][::w] for i in range(8)], skin * A(.7, .55, .5), 30)
        # brows
        bc = o.get('brow_col', INK); w0 = o.get('brow_w', .011); sl = o.get('brow_up', 0); bx = np.array([.022, .042, .066, .092]); by = .046 + np.array([-.004, .006, .008, -.004]) + sl * np.array([-.012, -.002, .006, .012]); pts = [face(k * x, y, .004) for x, y in zip(bx, by)]; r = [w0 * .7, w0, w0 * .95, w0 * .35]
        if o.get('brow_long'): L_ = o['brow_long']; pts = pts[:3] + [side(k * 38, 14, .012), side(k * 45, 2, .02), side(k * 47, -14, .022) + A(0, -.02, 0), side(k * 47, -14, .02) + A(0, -.02 - L_, .004)]; r = [w0 * .7, w0, w0 * 1.1, w0 * 1.1, w0, w0 * .75, w0 * .15]
        f.tube(pts, [(q * .75, q, q) for q in r], 4, bc, 80, (False, False), up=(0, 1, .2))
    # mouth
    sm = o.get('smile', .3); mw = o.get('mouth_w', .036); xs = np.linspace(-1, 1, 5); my = -.1 + sm * .012 * (xs ** 2 * 1.6 - .4); op = o.get('open', 0); lip = skin * A(.86, .55, .5)
    up_, dn = [face(x * mw, y + .003 + .004 * op * (1 - x * x), .004) for x, y in zip(xs, my)], [face(x * mw, y - .002 - .022 * op * (1 - x * x) ** .7, .004) for x, y in zip(xs, my)]; f.strip(dn, up_, lin('#4a1f1a'))
    f.strip(up_, [face(x * mw * .92, y + .012 * (1 - .75 * x * x) + .002, .002) for x, y in zip(xs, my)], lip); f.strip([face(x * mw * .7, y - .015 * (1 - .8 * x * x) - .022 * op * (1 - x * x) ** .7, .002) for x, y in zip(xs, my)], dn, lip)
    if op > .4: f.strip([face(x * mw * .78, y - .0035 - .005 * op * (1 - x * x), .0065) for x, y in zip(xs[1:-1], my[1:-1])], [face(x * mw * .78, y + .002 + .003 * op * (1 - x * x), .006) for x, y in zip(xs[1:-1], my[1:-1])], WHITE * .85)
    # hair on the face
    hc = o.get('hair', INK)
    if o.get('mous'):
        L_ = o['mous']
        for k in (-1, 1): f.tube([face(k * .004, -.078, .006), face(k * .026, -.083, .009), face(k * .046, -.104, .008), face(k * .054, -.13, .01) + A(0, 0, 0), face(k * .054, -.13, .01) + A(k * .004, -L_, .006)], [(.008, .008), (.011, .011), (.009, .009), (.007, .007), (.0015, .0015)], 4, hc, 80, (False, False), up=(0, 0, 1))
    if o.get('goat'):
        L_, w = o['goat'], o.get('goat_w', .032); c = face(0, -.15, 0); f.tube([c + A(0, .008, -.012), c + A(0, -.022, .006), c + A(0, -.03 - L_ * .4, .012), c + A(0, -.03 - L_ * .75, .004), c + A(.004, -.03 - L_, -.004)], [(w * .7, .012), (w, .02), (w * .95, .02), (w * .55, .014), (.002, .002)], 6, lambda i, j: hc * (1, .78)[j % 2], 35, (False, False), up=(0, 0, 1))
    if o.get('beard'):                                                                   # full beard: a shell round the jaw, locks at the hem
        L_, hi = o['beard'], o.get('beard_up', -6); a = np.array([-84, -62, -43, -27, -13, 0, 13, 27, 43, 62, 84]); t0 = np.array([hi, hi - 6, -21, -33.5, -38.5, -38.5, -38.5, -33.5, -21, hi - 6, hi]); rows = []
        for v, off, dr in ((0, .001, 0), (.12, .018, 0), (.5, .03, .1), (1, .03, .45)): rows.append([side(x, t + (-58 - t) * v * (.6 + .4 * C(x)), off * (1 - .3 * abs(x) / 84)) + A(0, -L_ * dr * C(x * .95) ** 1.5, .012 * v) for x, t in zip(a, t0)])
        rows.append([p + A(-p[0] * .25, -L_ * .55 * (C(x * .95) ** 1.2) * (1.0 if i % 2 == 0 else .62) - .012, -.012) for i, (p, x) in enumerate(zip(rows[-1], a))]); rows.append([A(p[0] * .6, p[1] + .02, .03) for p in rows[-2]]); f.grid(rows[::-1], lambda i, j: hc * (1, .74)[j % 2], 32)
    if o.get('temple') is not None:
        for k in (-1, 1): f.tube([side(k * 72, 16, 0), side(k * 90, 25, .004), side(k * 118, 17, .006), side(k * 150, 0, -.002)], [(.012, .008), (.034, .012), (.038, .014), (.012, .008)], 5, lambda i, j: o['temple'] * (1, .85)[j % 2], 40, (False, False), up=side(k * 105, 15) - O)
    if o.get('lines'):
        for y in (.092, .112): f.strip([face(x, y - .004 * (abs(x) > .03), .0015) for x in (-.05, -.018, .018, .05)], [face(x, y + .0035 - .004 * (abs(x) > .03), .0015) for x in (-.05, -.018, .018, .05)], skin * A(.62, .52, .46))
    if o.get('earring'): f.lathe(side(94, 0) + A(.012, -.105 * o.get('lobe', 1), 0), [(.015, -.004), (.024, 0), (.015, .004), (.015, -.004)], 6, GOLD, 60, rot((1, 0, 0), 90))
    if o.get('hood') is not None:
        c1 = o['hood']; a = np.array([36, 50, 72, 100, 128, 155, 180, 205, 232, 260, 288, 310, 324]); rows = []
        for e, off, dy in ((-66, .10, -.10), (-40, .058, -.035), (-14, .036, 0), (12, .032, 0), (36, .034, 0)): rows.append([side(x, e if 60 < x < 300 else e, off + .012 * (i % 2) * (e < 0)) + A(0, dy, 0) for i, x in enumerate(a)])
        f.grid(rows, c1, 60); arch = [side(x, e, .034) for x, e in ((36, 36), (24, 47), (8, 52), (-8, 52), (-24, 47), (-36, 36))]; t = side(0, 90, .04) + A(0, 0, -.02); ring = rows[-1]; f.tris([[ring[i], ring[i + 1], t] for i in range(12)] + [[arch[i + 1], arch[i], t] for i in range(5)], c1, 60)
        front = [r[0] for r in rows] + arch[1:-1] + [r[-1] for r in rows[::-1]]; f.grid([[A(0, -.02, .03) + (A(*p) - A(0, -.02, .03)) * .74 for p in front], front], c1 * .6, 40, flip=True); f.grid([front, [p * A(1.05, 1.0, 1) + A(0, .016 * (p[1] > .1), -.012) for p in front]], o.get('hood_trim', c1 * 1.3), 40, flip=True)
    return f

# ---------------- hands, arms, feet ----------------
def hand(f, W, fw, palm, side, curl, thumb=(.6, .3), col=SKIN, z=1.2, spread=0):
    """W wrist, fw where the fingers point, palm the way the palm faces, side +1: the thumb is on cross(fw, palm); curl per finger 0 open .. 1 fist"""
    fw = unit(fw); palm = unit(A(*palm) - fw * (A(*palm) @ fw)); t = np.cross(fw, palm) * side; W = A(*W); curl = [curl] * 4 if np.isscalar(curl) else curl
    f.tube([W - fw * .012 * z, W + fw * .03 * z, W + fw * .07 * z, W + fw * .094 * z], [(.027 * z, .02 * z), (.036 * z, .022 * z), (.043 * z, .02 * z), (.04 * z, .013 * z)], 6, col, 70, (False, True), up=palm)
    def finger(b, d, c, L, r): a1, a2 = c * 1.15, c * 2.7; d1 = d * math.cos(a1) + palm * math.sin(a1); d2 = d * math.cos(a2) + palm * math.sin(a2); m = b + d1 * L * .55; f.tube([b, m, m + d2 * L * .55], [r, r, r * .62], 3, col, 80, (False, True), up=palm, phase=.5)
    for i, c in enumerate(curl): x = (.031 - .0207 * i); finger(W + fw * .088 * z + t * x * z, unit(fw + t * (1.5 - i) * spread), c, (.074, .084, .078, .06)[i] * z, .0112 * z)
    b = W + fw * .03 * z + t * .03 * z; d = unit(fw * (1 - thumb[0]) + t * thumb[0] + palm * thumb[1]); m = b + d * .042 * z; f.tube([b, m, m + unit(d + fw * .7 + palm * thumb[1]) * .036 * z], [.0135 * z, .0125 * z, .008 * z], 3, col, 80, (False, True), up=palm, phase=.5)
    return W + fw * .09 * z + palm * .035 * z

def arm(f, Sh, E, W, col, cuff=.72, droop=.1, bare=False, skin=SKIN, r=1, trim=None, over=None):
    if over is not None: cape(f, Sh, E, *over)
    Sh, E, W = map(lambda v: A(*v), (Sh, E, W)); fa = W - E
    if bare: f.tube([Sh - A(np.sign(Sh[0]) * .06, 0, 0), Sh + (E - Sh) * .3, Sh + (E - Sh) * .8, E + (E - Sh) * .02, E + fa * .3, E + fa * .75, W], [.07 * r, .068 * r, .052 * r, .05 * r, .054 * r, .038 * r, .032 * r], 7, skin, 80, (False, False)); return
    f.tube([E + fa * (cuff - .25), E + fa * (cuff * .5 + .5), W], [.046 * r, .04 * r, .031 * r], 6, skin, 80, (False, False)); up = A(0, 1, 0) if abs(unit(fa)[1]) < .8 else unit(A(0, 0, 1) * (1 if fa[1] > 0 else -1) + A(0, .3, 0))
    e0, e1 = Sh + (E - Sh) * .8, E + fa * .22; st = [Sh - A(np.sign(Sh[0]) * .07, -.012, 0), Sh + (E - Sh) * .3, e0 * .6 + E * .2 + e1 * .2, e1 * .6 + E * .2 + e0 * .2, E + fa * (cuff * .5 + .12), E + fa * (cuff - .05), E + fa * cuff]; rr = [(.085, .085, .085), (.082, .08, .09), (.078, .074, .085), (.078, .066, .085 + droop * .4), (.076, .064, .085 + droop * .75), (.074, .064, .08 + droop), (.078, .067, .084 + droop)]
    G = f.tube(st, [tuple(np.array(q) * r * (.8 if over is not None and i < 2 else 1)) for i, q in enumerate(rr)], 8, lambda i, j: (trim if trim is not None and i == 5 else col), 48, (False, False), up=up); rim = G[-1]; c = rim.mean(0); d = unit(fa); f.grid([rim, c + (rim - c) * .86 - d * .008], col * .8, 30, True); inner = c + (rim - c) * .8 - d * .07; f.grid([c + (rim - c) * .86 - d * .008, inner], col * .35, 60, True); f.tris([[inner[j], inner[(j + 1) % 8], inner.mean(0)] for j in range(8)], col * .2)

def cape(f, Sh, E, col, trim, low=.78):
    """the kasaya where it falls over the left upper arm"""
    Sh, E = A(*Sh), A(*E); d = E - Sh; up = A(0, 1, 0) if abs(unit(d)[1]) < .8 else A(1, 0, 0); G = f.tube([Sh - A(.10, -.035, 0), Sh + A(-.03, .012, 0) + d * .02, Sh + d * .3, Sh + d * (low - .07), Sh + d * low], [(.07, .07), (.098, .094), (.106, .104), (.112, .112), (.116, .116)], 8, lambda i, j: trim if i == 3 else col * (1, .93)[j % 2], 60, (False, False), up=up); c = G[-1].mean(0); f.grid([G[-1], c + (G[-1] - c) * .72 - unit(d) * .03], col * .4, 30, True)

def foot(f, heel, toe, sole, col=SKIN, z=1.0):
    """bare foot; sole: the way the sole faces"""
    heel, toe = A(*heel), A(*toe); d = unit(toe - heel); up = -unit(A(*sole) - d * (A(*sole) @ d)); L = np.linalg.norm(toe - heel); s = np.cross(up, d)
    f.tube([heel, heel + d * L * .12, heel + d * L * .4 + up * .008, heel + d * L * .75, heel + d * L * .9], [(.02 * z, .02 * z, .016 * z), (.034 * z, .04 * z, .022 * z), (.034 * z, .045 * z, .012 * z), (.047 * z, .026 * z, .016 * z), (.044 * z, .016 * z, .014 * z)], 6, col, 70, up=up)
    for i in range(5): b = heel + d * L * (.87 - .012 * i * i * .6) + s * (.034 - .0175 * i) * z; f.tube([b, b + d * (.034 - .003 * i) * z], [(.0105 - .0009 * i) * z, (.008 - .0008 * i) * z], 3, col, 80, (False, True), up=up, phase=.5)

# ---------------- body and robe ----------------
NC = 22
TH = np.arange(NC) * 360 / NC
def torso(p, Ys, o):
    f, th, h = o.get('fat', 0), o.get('thin', 0), o.get('hunch', 0); m = p.copy(); m[..., 0] = np.abs(m[..., 0]); w = 1 + .06 * f - .06 * th
    d = join(.16, ell(p, (0, Ys - .2, -.01 - .03 * h), (.235 * w, .27, .16 + .02 * f)), ell(p, (0, Ys - .44, .03 + .03 * f), (.205 * w + .05 * f, .22, .16 + .075 * f)), cap(m, (.08, Ys - .035, -.015), (.225 * w, Ys - .075, -.005), .075, .085))
    return join(.09, d, cap(p, (0, Ys - .08, -.02), (0, Ys + .06, 0), .1, .07))
def sit_legs(p, o): return join(.12, ell(p, (0, .12, -.1), (.36, .2, .34)), ell(p, (0, .09, .10), (.45, .17, .30)), ell(p, (0, -.035, 0), (.73, .085, .645)))
def folded_leg(f, k, col, o, high=0, front=0, foot_=1):
    """k +1 the figure's left: thigh out to the knee, shin back across the front"""
    y = high; f.tube([(k * .28, .19 + y, .03), (k * .51, .15 + y * .6, .15), (k * .55, .12 + y * .5, .27), (k * .43, .115 + y, .37 + front), (k * .18, .125 + y, .445 + front), (-k * .05, .145 + y, .42 + front)], [(.15, .115, .14), (.14, .105, .13), (.125, .095, .115), (.115, .095, .11), (.095, .085, .115), (.075, .065, .09)], 8, lambda i, j: col * (1, .95)[i % 2] if i < 4 else col * .8, 80, (False, False), up=(0, 1, 0))
    if foot_: foot(f, (-k * .02, .165 + y, .42 + front), (-k * .27, .225 + y, .36 + front), (0, .75, .65), o.get('skin', SKIN), 1.12)
def raised_leg(f, k, col, o):
    f.tube([(k * .12, .2, -.06), (k * .24, .38, .08), (k * .325, .515, .19), (k * .335, .52, .27), (k * .33, .4, .345), (k * .325, .22, .385), (k * .32, .07, .4)], [(.13, .1, .17), (.125, .1, .17), (.105, .085, .13), (.1, .08, .11), (.095, .085, .12), (.1, .09, .13), (.115, .1, .16)], 8, lambda i, j: col * (1, .95)[i % 2] if i < 5 else col * .8, 80, (False, False), up=(0, 1, .3)); foot(f, (k * .32, .035, .38), (k * .34, .03, .57), (0, -1, 0), o.get('skin', SKIN))
def stand_legs(p, Ys, o):
    q = p * A(1, 1, .74); d = join(.2, ell(p, (0, Ys - .64, 0), (.225, .25, .19)), cap(q, (0, Ys - .75, -.02), (0, .02, -.045), .205, .305)); k = o.get('step', 1)
    return join(.12, d, cap(p, (k * .11, Ys - .75, .04), (k * .13, Ys - 1.13, .15), .11, .1), cap(p, (k * .13, Ys - 1.13, .15), (k * .15, .1, .15), .1, .13))
SIT = np.array([(0, .012, 0), (.10, .05, 0), (.2, .1, 6), (.30, .13, 22), (.40, .17, 42), (.5, .30, 34), (.6, .42, 8), (.68, .5, 0), (.85, .72, 0), (.94, .79, 38), (1, .85, 72)], float)
STAND = np.array([(0, .03, 0), (.55, 1.07, 0), (.86, 1.55, 0), (.94, 1.62, 38), (1, 1.68, 72)], float)

def body(f, o):
    global NC, TH; NC = o.get('nc', 22); TH = np.arange(NC) * 360 / NC
    """the under-robe below, the kasaya over the left shoulder, the chest above"""
    sit = o['sit']; Ys = .9 if sit else 1.73; keys = SIT if sit else STAND; s_ = lambda p: join(.12, torso(p, Ys, o), sit_legs(p, o) if sit else stand_legs(p, Ys, o)); kc, uc, tc = o['robe'], o.get('under', CREAM), o.get('trim', GOLD); th = np.radians(TH)
    def at(s, off): y, pt = np.interp(s, keys[:, 0], keys[:, 1]), np.interp(s, keys[:, 0], keys[:, 2]); O = np.stack([0 * y, y, 0 * y], -1); t = np.broadcast_to(TH, s.shape); D = np.stack([S(t) * C(pt), S(pt), C(t) * C(pt)], -1); G = O + D * (reach(s_, O, D) + off)[..., None]; G[..., 1] = np.maximum(G[..., 1], .004); return G
    lift = (1 + np.cos(th - math.radians(98))) / 2; arm_s, neck_s = (.80, .985) if sit else (.825, .985); Tp = arm_s + (neck_s - arm_s) * lift ** .8; back = (1 - np.cos(th)) / 2
    H = (.335 - .27 * back + .04 * np.cos(th - 1.2)) if sit else (.27 + .07 * np.cos(th + 1.9)); alt = np.where(np.arange(NC) % 2 == 0, 1, -1)
    # skirt
    n = o.get('skirt', 3 if sit else 4); v = np.linspace(0, 1, n)[:, None]; s = v * (H + .035); pl = (1 - v) ** .7 * (.022 if sit else .026) * alt; pl[0] *= 1.3; G = at(s, pl + .0); f.grid(G, lambda i, j: uc * (1, .93)[j % 2] if i else o.get('hem', uc * .8), 38, True, mul=1 + np.clip(pl * 9, -.25, .1))
    # chest and right shoulder
    bare = o.get('bare'); v = np.array([0, .55, 1])[:, None]; s = np.minimum(Tp - .05, .95) + v * (1.0 - np.minimum(Tp - .05, .95)); f.grid(at(s, 0 * s + .004), o.get('skin', SKIN) if bare else o.get('collar', uc), 70, True)
    # kasaya: cut along the slanting neckline, so its folds follow the drape
    n = o.get('swags', 9 if sit else 10); v = np.r_[0, .045, np.linspace(.14, .93, n - 4), .965, 1][:, None]; fr = np.clip(np.cos(th - .25), 0, 1); s = H + v * (Tp - H) - np.sin(np.pi * v) * (fr ** 1.5 * (.035 if sit else .06) - (0 if sit else .03)); sw = np.where(np.arange(len(v)) % 2 == 0, 1, -1)[:, None] * np.sin(np.pi * v) ** .5 * (.02 if sit else .021) * (.45 + .75 * fr); pl = alt * .012 * (1 - v) ** 1.5; G = at(s, .026 + sw + pl); inn = at(s[[0, -1]] + np.array([[.012], [-.008]]), np.full((2, NC), .0)); R = len(v)
    rng = np.random.default_rng(o.get('seed', 1)); tint = 1 + rng.uniform(-.07, .07, (R, NC // 2)); f.grid(np.concatenate([inn[:1], G, inn[1:]]), lambda i, j: tc if i in (1, R - 1) else kc * .5 if i == 0 else tc if i == R else kc * tint[i % R, (j + i // 2) // 2 % (NC // 2)], 34, True, mul=np.concatenate([np.ones((1, NC)), 1 + np.clip((sw + pl) * 11, -.3, .12), np.ones((1, NC))]))
    if not bare:                                                                         # crossed collar of the under-robe
        for k in (1, -1):
            a = np.array([170, 130, 95, 60, 30, 8, -14]) * k; q = np.array([.995, .985, .97, .955, .935, .905, .87]) - (0 if sit else .004); wd = .022; g = []
            for d_, up in ((0, .012), (wd, .024), (wd * 1.3, .004)): y, pt = np.interp(q + d_, keys[:, 0], keys[:, 1]), np.interp(q + d_, keys[:, 0], keys[:, 2]) + max(0, 0); O = np.stack([0 * y, y, 0 * y], -1); D = np.stack([S(a) * C(pt), S(pt), C(a) * C(pt)], -1); g.append(O + D * (reach(s_, O, D) + up + .004 * (k > 0))[..., None])
            f.grid(g, o.get('collar_edge', kc * .55), 40, False, k > 0)
    # hook and ring on the chest
    if o.get('nohook'): return s_, Ys
    t = 27; y = .915 if sit else .915; yy, pt = np.interp(y, keys[:, 0], keys[:, 1]), np.interp(y, keys[:, 0], keys[:, 2]); D = A(S(t) * C(pt), S(pt), C(t) * C(pt)); c = A(0, yy, 0) + D * (reach(s_, A(0, yy, 0), D[None])[0] + .04); z = unit(D + A(0, .1, 0)); x = unit(np.cross(A(0, 1, 0), z)); f.lathe(c, [(.022, .006), (.034, .004), (.034, -.012)], 6, GOLD * .9, 40, np.stack([x, z, np.cross(x, z)], 1)); f.neck = Ys
    return s_, Ys

def figure(o):
    f = Fig(); s_, Ys = body(f, o); nb = f.count(); h = head(o); print('  body', nb, 'head', h.count(), end=' '); R = rot((0, 1, 0), o.get('turn', 0)) @ rot((1, 0, 0), o.get('nod', 0)) @ rot((0, 0, 1), o.get('tilt', 0)); c = A(*o.get('head_at', (0, 0, 0))) + A(0, Ys + .27, .035 + .02 * o.get('hunch', 0)); f.add(h, R, c); skin = o.get('skin', SKIN); f.R, f.c = R, c
    f.tube([(0, Ys - .05, -.015), (0, Ys + .055, .0), c + R @ A(0, -.1, -.01)], [.135, .074 + .012 * o.get('fat', 0), .078 + .012 * o.get('fat', 0)], 9, skin, 80, (False, False)); return f, s_, Ys

GREY, BLACK, SNOW = lin('#8d8781'), lin('#2a2422'), lin('#e6e0d4'); WHO = {}
def who(fn): WHO[fn.__name__] = fn; return fn

@who
def arhat_sit_chin_hand():
    """thinking: the oldest one, eyebrows down to the chest, elbow on the raised knee"""
    o = dict(sit=1, thin=1, hunch=1, nohook=1, robe=lin('#8a5a3c'), trim=lin('#c49a55'), knee_up=1, brow_col=SNOW, brow_long=.13, brow_w=.013, hair=SNOW, goat=.1, mous=.05, lines=1, lid=.42, smile=.2, skin=lin('#cfa682'), turn=-8, nod=9, tilt=-7, lobe=1.15, head_at=(-.03, -.02, .03), seed=2, blush=.4)
    f, s_, Ys = figure(o); chin = f.c + f.R @ A(-.045, -.19, .12)
    E = A(-.325, .665, .2); W = chin + A(-.035, -.115, .03); arm(f, (-.24, Ys - .09, 0), E, W, CREAM, .3, .05, skin=o['skin'], trim=o['robe']); hand(f, W, (.25, 1, -.12), (.5, .1, -1), -1, (.9, 1, 1, 1), (.35, .3), o['skin'])
    arm(f, (.25, Ys - .09, 0), (.37, Ys - .36, .06), (.24, .37, .22), CREAM, .74, .07, skin=o['skin'], trim=o['robe'], over=(o['robe'], o['trim'])); hand(f, (.24, .37, .22), (-.8, -.15, .45), (0, -1, 0), 1, .25, (.5, .1), o['skin'])
    raised_leg(f, -1, CREAM, o); folded_leg(f, 1, CREAM, o); return f

@who
def arhat_stand_bowl_up():
    """bowl held high: strong, bare arm, big black beard, laughing"""
    o = dict(sit=0, bare=1, robe=lin('#a8703a'), trim=lin('#5d3324'), fat=.35, beard=.1, hair=BLACK, mous=.02, brow_w=.0135, brow=1, nose=.6, open=.6, smile=1.1, mouth_w=.042, lid=.62, stubble=.45, skin=lin('#c9976b'), turn=-10, nod=-8, tilt=4, step=1, seed=3, earring=1)
    f, s_, Ys = figure(o); W = A(-.40, 1.915, .15); arm(f, (-.235, Ys - .08, 0), (-.46, Ys - .15, .1), W, None, bare=True, skin=o['skin'], r=1.08); hand(f, W, (.02, .35, .5), (0, 1, -.35), 1, .22, (.8, .1), o['skin'], 1.25, .12)
    c = A(-.40, 2.03, .22); f.lathe(c, [(.05, -.035), (.06, -.028), (.12, .02), (.15, .085), (.148, .13), (.155, .14), (.135, .135), (.12, .07), (0, .03)], 10, lambda i, j: lin('#4a3a30') if i != 4 else lin('#8c6a3a'), 40)
    W2 = A(.2, Ys - .5, .3); arm(f, (.25, Ys - .09, 0), (.40, Ys - .37, .02), W2, CREAM, .72, .17, skin=o['skin'], trim=o['robe'] * .6, over=(o['robe'], o['trim'])); hand(f, W2, (-.9, .12, .35), (.1, .2, -1), -1, (.3, .35, .4, .5), (.3, .1), o['skin'])
    feet(f, o); return f

def leaf(f, P, w, col, rib, sag=.35, seed=0):
    """banana leaf along the path P: folded at the rib, torn along the veins; both faces drawn"""
    P = np.array(P, float); n = len(P); rng = np.random.default_rng(seed); L, M, Q = [], [], []
    for i, p in enumerate(P):
        d = unit(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]); s_ = unit(np.cross(d, A(0, 1, 0))); u = np.cross(s_, d); q = w * np.sin(np.pi * min(.97, (i + .55) / n) ** .8) ** .75 * (1 if i % 2 else .8) * rng.uniform(.93, 1.05); L.append(p - s_ * q - u * q * sag - d * .05); Q.append(p + s_ * q - u * q * sag - d * .05); M.append(p)
    c = lambda i, j: col * (1.08, .84)[i % 2]
    for a, b in ((L, M), (M, Q)): f.grid([a, b], lambda i, j: c(j, i), 20); f.grid([[x - A(0, .006, 0) for x in a], [x - A(0, .006, 0) for x in b]], lambda i, j: c(j, i) * .72, 20, False, True)
    f.tube([p + A(0, .004, 0) for p in P], [.02 * (1 - .75 * i / n) for i in range(n)], 4, rib, 60, (False, False), up=(0, 1, .1))

@who
def arhat_sit_banana_leaf():
    """under the banana plant: fat, bare-chested and cheerful"""
    o = dict(sit=1, bare=1, fat=1, robe=lin('#6f7f5a'), trim=lin('#c9a860'), smile=1.2, lid=.35, brow_w=.008, nose=.4, mouth_w=.046, skin=lin('#dcb48d'), turn=8, nod=-4, seed=4, lobe=1.25, blush=1.1)
    f, s_, Ys = figure(o); arm(f, (-.24, Ys - .08, 0), (-.42, Ys - .33, .06), (-.40, Ys - .28, .33), None, bare=True, skin=o['skin'], r=1.05); hand(f, (-.40, Ys - .28, .33), (.1, .5, .8), (.3, .9, -.4), 1, (.1, .2, .45, .6), (.6, .2), o['skin'])
    W = (.24, .39, .28); arm(f, (.25, Ys - .09, 0), (.40, Ys - .37, .05), W, CREAM, .74, .07, skin=o['skin'], trim=o['robe'] * .6, over=(o['robe'], o['trim'])); hand(f, W, (-.7, -.2, .5), (0, -1, .1), 1, .2, (.5, .1), o['skin'])
    for k, h, z in ((-1, 0, 0), (1, .02, -.09)): folded_leg(f, k, CREAM, o, h, z)
    g1, g2, tr = lin('#6f9a4a'), lin('#b9c878'), lin('#8a8a4c'); st = [A(.90, 0, -.34), A(.84, .3, -.34), A(.74, .75, -.32), A(.62, 1.2, -.29), A(.55, 1.5, -.27)]; f.tube(st, [.075, .064, .056, .046, .03], 7, lambda i, j: tr * ((1, .82)[(i + j) % 2]) if i else lin('#6e5a34'), 40, (False, True), up=(0, 0, 1)); t = st[-1]
    leaf(f, [t + A(*v) for v in ((-.02, -.04, .02), (-.16, .13, .1), (-.36, .24, .16), (-.58, .27, .2), (-.8, .22, .22), (-.99, .09, .22), (-1.12, -.08, .2))], .27, g1, g2, seed=1)
    leaf(f, [t + A(*v) for v in ((0, -.05, 0), (.08, .1, .03), (.18, .13, .08), (.28, .05, .14), (.34, -.12, .19), (.37, -.32, .22))], .17, g1 * .9, g2, seed=2); return f

@who
def arhat_sit_lotus_open_hands():
    """sitting still: young, eyes closed, both hands open on the lap"""
    o = dict(sit=1, robe=lin('#a5803f'), trim=lin('#7a3b26'), crown=1, lid=.05, smile=.45, brow_w=.0065, mouth_w=.031, lobe=1.35, skin=lin('#e0bd97'), seed=5, stubble=.3, blush=.5)
    f, s_, Ys = figure(o)
    for k in (-1, 1): W = (k * .27, .37, .29); arm(f, (k * .25, Ys - .09, 0), (k * .39, Ys - .37, .05), W, CREAM, .76, .09, skin=o['skin'], trim=o['robe'] * .6, over=(o['robe'], o['trim']) if k > 0 else None); hand(f, W, (-k * .55, .04, .75), (0, 1, 0), k, .22, (.75, .12), o['skin'])
    for k, h, z in ((1, 0, 0), (-1, .035, -.08)): folded_leg(f, k, CREAM, o, h, z)
    return f

@who
def arhat_sit_side_earpick():
    """cleaning his ear: head to one side, one eye shut, a small grin"""
    o = dict(sit=1, bare=1, fat=.45, robe=lin('#7d4640'), trim=lin('#c9a860'), lid=.75, wink=.08, smile=1.3, mouth_w=.04, brow_w=.010, brow_up=.6, hair=BLACK, mous=.03, stubble=.55, nose=.3, skin=lin('#d3a57c'), turn=10, nod=4, tilt=14, head_at=(-.04, -.005, .0), seed=6)
    f, s_, Ys = figure(o); ear = f.c + f.R @ A(-.17, -.0, .0); W = ear + A(-.105, -.075, .10); arm(f, (-.24, Ys - .08, 0), (-.47, Ys - .10, .10), W, None, bare=True, skin=o['skin'], r=1.02); hand(f, W, (.45, .75, -.35), (.9, -.3, .1), 1, (.75, .8, 1, 1), (.45, .55), o['skin'], 1.1)
    f.tube([ear + A(-.135, .055, .11), ear + A(-.012, .004, .012)], [.006, .0045], 4, lin('#e8d9a8'), 80)
    W = (.27, .375, .27); arm(f, (.25, Ys - .09, 0), (.41, Ys - .37, .04), W, CREAM, .74, .07, skin=o['skin'], trim=o['robe'] * .6, over=(o['robe'], o['trim'])); hand(f, W, (-.2, -.25, .9), (0, -1, -.2), 1, .3, (.5, .1), o['skin'])
    for k, h, z in ((-1, 0, 0), (1, .03, -.08)): folded_leg(f, k, CREAM, o, h, z)
    return f

def tiger(f, x, col, dark, pale):
    """lying tiger, nose to +z, along the line x"""
    B = [(-.52, .16, .10, .09), (-.42, .20, .165, .15), (-.22, .235, .175, .175), (0, .22, .155, .165), (.22, .25, .17, .17), (.42, .30, .15, .16), (.55, .36, .125, .13)]; fine = [tuple(np.array(B[i]) * (1 - t) + np.array(B[i + 1]) * t) for i in range(6) for t in ((0, .5) if 0 < i < 4 else (0,))] + [B[-1]]
    f.tube([A(x, y, z) for z, y, _, _ in fine], [(a, b, b * .95) for _, _, a, b in fine], 8, lambda i, j: pale if j in (5, 6) else dark if (i % 2 == 1 and (i // 2 + j) % 3) else col, 60, up=(0, 1, 0))
    for k in (-1, 1):
        if k > 0: f.tube([(x + k * .10, .24, -.36), (x + k * .19, .17, -.30), (x + k * .2, .06, -.16), (x + k * .2, .045, -.02)], [(.07, .12), (.085, .13), (.055, .06), (.05, .045)], 5, lambda i, j: dark if i == 1 and j % 2 else col, 60, (False, True), up=(0, .4, 1))
        f.tube([(x + k * .12, .26, .36), (x + k * .15, .12, .42), (x + k * .14, .05, .52), (x + k * .14, .048, .70), (x + k * .14, .04, .745)], [.09, .075, .052, .058, .035], 5, lambda i, j: dark if i == 1 and j % 2 else pale if i > 2 else col, 60, (False, True), up=(0, .3, 1))
    f.tube([(x, .18, -.50), (x + .06, .2, -.72), (x - .04, .21, -.92), (x - .14, .30, -.95)], [.05, .042, .036, .02], 4, lambda i, j: (col, dark)[i % 2], 60, (False, True), up=(0, 1, 0))
    c = A(x, .44, .70); hs = lambda p: join(.05, ell(p, (0, 0, 0), (.165, .15, .15)), ell(p, (.07, -.05, .1), (.075, .06, .075)), ell(p, (-.07, -.05, .1), (.075, .06, .075)), ell(p, (0, -.105, .09), (.07, .045, .07)), cap(p, (0, .05, .11), (0, -.015, .185), .04, .034), ell(p, (.15, -.06, .0), (.05, .08, .06)), ell(p, (-.15, -.06, .0), (.05, .08, .06)))
    az = np.array([0, 16, 36, 62, 105]); az = np.r_[-az[::-1][:-1], az, 180]; el = np.array([-60, -38, -22, -6, 10, 28, 52]); a, e = np.meshgrid(az, el); D = np.stack([S(a) * C(e), S(e), C(a) * C(e)], -1); G = c + D * reach(hs, A(0, 0, 0), D, .5, 80)[..., None]; K = len(az); pt = c + A(0, reach(hs, A(0, 0, 0), A(0, 1, 0)[None], .5, 80)[0], 0)
    hc = lambda i, j: pale if (i < 3 and abs(az[j] + 5) < 75 and az[j] < 150) else dark if (i in (4, 5) and j % 2 == 0) or (i == 3 and j in (1, 7)) else col
    f.grid(G, hc, 65, True, False, [([G[-1][j], G[-1][(j + 1) % K], pt], dark if j % 3 == 0 else col) for j in range(K)])
    at = lambda u, v, up=.004: c + A(u, v, reach(lambda p: hs(p), A(u, v, 0), A(0, 0, 1)[None], .5, 80)[0] + up)
    for k in (-1, 1):
        q = [(.045, .028), (.066, .018), (.092, .030), (.098, .052), (.07, .058)]; f.tris([[at(k * .072, .04, .014)] + [at(k * u, v, .010) for u, v in ((q[i], q[(i + 1) % 5]) if k > 0 else (q[(i + 1) % 5], q[i]))] for i in range(5)], lin('#e2b43c'), 80); r = [(math.cos(t) * .011, math.sin(t) * .011) for t in np.arange(4) * math.pi / 2]; f.tris([[at(k * .072 + r[i][0], .04 + r[i][1], .018) for i in t] for t in ((0, 1, 2), (0, 2, 3))], INK)
        f.tube([at(k * .035, .055, .008), at(k * .075, .078, .01), at(k * .115, .062, .006)], [.006, .012, .004], 4, WHITE, 60, (False, False), up=(0, 1, .3)); e0 = c + A(k * .115, .10, -.02); f.tube([e0, e0 + A(k * .022, .055, 0), e0 + A(k * .028, .085, .0)], [(.05, .025), (.045, .02), (.02, .01)], 3, lambda i, j: dark if i else col, 60, up=(0, 0, 1))
    f.tris([[at(-.03, -.002, .006), at(0, -.034, .008), at(.03, -.002, .006)]], lin('#7a3a34'), 80); f.strip([at(-.075, -.088, .004), at(-.035, -.092, .006), at(0, -.074, .006), at(.035, -.092, .006), at(.075, -.088, .004)], [at(-.078, -.08, .004), at(-.035, -.082, .006), at(0, -.062, .006), at(.035, -.082, .006), at(.078, -.08, .004)], INK)
    return c

@who
def arhat_sit_tiger_head():
    """taming the tiger: fierce, short thick beard, one hand on the tiger's head"""
    o = dict(sit=1, nc=18, swags=9, skirt=2, nohook=1, fat=.15, robe=lin('#7a3a2a'), trim=lin('#c9a24e'), beard=.045, beard_up=8, hair=BLACK, mous=.02, brow=1.2, brow_w=.014, brow_up=1, lid=.8, smile=-.5, nose=.6, stubble=.6, skin=lin('#c4926a'), turn=22, nod=6, seed=7)
    f, s_, Ys = figure(o); x = .80; c = tiger(f, x, lin('#d18a35'), lin('#33241c'), lin('#eadfc4')); W = c + A(-.115, .215, -.14); arm(f, (.25, Ys - .08, .02), (.47, Ys - .17, .28), W, CREAM, .66, .09, skin=o['skin'], trim=o['robe'] * .6, over=(o['robe'], o['trim'])); hand(f, W, (.45, -.22, .75), (.15, -1, -.25), 1, .16, (.5, .15), o['skin'], 1.3, .12)
    W = (-.27, .375, .27); arm(f, (-.25, Ys - .09, 0), (-.41, Ys - .37, .04), W, CREAM, .74, .07, skin=o['skin'], trim=o['robe'] * .6); hand(f, W, (.4, -.2, .8), (0, -1, -.2), -1, .35, (.5, .1), o['skin'])
    for k, h, z in ((1, 0, 0), (-1, .03, -.08)): folded_leg(f, k, CREAM, o, h, z, k > 0)
    return f

def feet(f, o, step=1):
    for k in (-1, 1): z = .40 if k == step else .27; foot(f, (k * .12, .035, z - .17), (k * .15, .03, z + .1), (0, -1, 0), o.get('skin', SKIN), 1.15)

@who
def arhat_stand_pagoda():
    """carrying the pagoda: a grave elder, long grey beard"""
    o = dict(sit=0, skirt=3, robe=lin('#4f6068'), trim=lin('#c9a860'), goat=.24, goat_w=.046, mous=.06, hair=GREY, brow_col=GREY, brow_w=.012, temple=GREY, lid=.4, smile=0, thin=.5, lines=1, knobs=1, skin=lin('#d2a983'), turn=10, nod=5, seed=8, step=-1)
    f, s_, Ys = figure(o); W = A(.35, 1.66, .27); arm(f, (.25, Ys - .09, 0), (.42, Ys - .36, .08), W, CREAM, .5, .1, skin=o['skin'], trim=o['robe'] * .6, over=(o['robe'], o['trim'])); hand(f, W, (.02, .3, .6), (0, 1, -.3), -1, .15, (.75, .1), o['skin'], 1.25, .1)
    c = A(.365, 1.765, .345); w, rf, gd = lin('#c9b48c'), lin('#4d6a5c'), GOLD; f.lathe(c, [(.0, 0), (.135, .0), (.14, .035), (.11, .04)], 6, gd * .8, 20); y = .035
    for i in range(4):
        q = 1 - .18 * i; f.lathe(c, [(.088 * q, y), (.084 * q, y + .075 * q ** .5)], 6, lambda a, b: w * (1, .8)[b % 2], 15); y += .07 * q ** .5; f.lathe(c, [(.075 * q, y - .002), (.152 * q, y + .008), (.158 * q, y + .018), (.075 * q, y + .05)], 6, lambda a, b: gd if a == 1 else rf * (1, .85)[b % 2], 15); y += .046
        for j in range(6): t = j * math.pi / 3; e = c + A(math.sin(t) * .152 * q, y - .036, math.cos(t) * .152 * q); d = A(math.sin(t), 0, math.cos(t)); n = A(d[2], 0, -d[0]) * .012; f.tris([[e - n, e + n, e + d * .03 + A(0, .03, 0)]], gd, 10)
    f.lathe(c, [(.034, y - .012), (.02, y + .02), (.03, y + .045), (.014, y + .08), (.0, y + .19)], 6, gd, 50)
    W = (-.17, Ys - .47, .31); arm(f, (-.25, Ys - .09, 0), (-.41, Ys - .37, .03), W, CREAM, .72, .17, skin=o['skin'], trim=o['robe'] * .6); hand(f, W, (.75, .45, .3), (.35, -.5, -.8), -1, (.2, .3, .45, .5), (.3, .2), o['skin']); feet(f, o, -1); return f

@who
def arhat_stand_raft():
    """crossing the river: hood over the head, round eyes, curly beard, bamboo raft at his side"""
    o = dict(sit=0, skirt=3, robe=lin('#8e3a2a'), under=lin('#cdbb98'), trim=lin('#d0a75a'), hood=lin('#94402e'), hood_trim=lin('#c9a860'), beard=.05, beard_up=4, hair=lin('#3a2a22'), mous=.015, brow=1, brow_w=.014, lid=1, nose=1, smile=-.2, skin=lin('#bd8a63'), turn=-6, nod=3, seed=9)
    f, s_, Ys = figure(o); top = A(.46, 1.05, .08); ax = unit(A(.52, -.90, -.02)); L = 1.17; ac = unit(np.cross(ax, A(1, .5, 0))); bam, dk = lin('#a8924e'), lin('#6b5c30')
    for i in range(5):
        o0 = top + ac * (i - 2) * .115 + ax * (.05, 0, .035, -.02, .04)[i]; e = L + (.0, .04, -.03, .03, -.05)[i]; st = [0, .36 + .06 * (i % 2), .38 + .06 * (i % 2), 1]; f.tube([o0 + ax * e * t for t in st], [.052, .052, .058, .05], 5, lambda a, b, i=i: dk if a == 1 else bam * (1, .88, 1.08)[(i + b) % 3], 50, up=ac)
    n = np.cross(ax, ac)
    for t in (.17, .55, .88):
        q = top + ax * L * t; f.tube([q - ac * .31, q + ac * .31], [(.022, .066), (.022, .066)], 4, lin('#d8c79a'), 30, up=n, phase=.5)
    W = top + A(-.02, .10, .02); arm(f, (.25, Ys - .09, 0), (.43, Ys - .34, -.02), W, CREAM, .7, .12, skin=o['skin'], trim=o['robe'] * .6, over=(o['robe'], o['trim'])); hand(f, W, (.55, -.75, .25), (-.5, -.6, 0), -1, .35, (.4, .3), o['skin'], 1.2)
    W = (-.16, Ys - .43, .31); arm(f, (-.25, Ys - .09, 0), (-.41, Ys - .37, .03), W, o['under'], .72, .17, skin=o['skin'], trim=o['robe'] * .6); hand(f, W, (.45, .85, .25), (.9, -.4, -.1), -1, 0, (.15, .1), o['skin']); feet(f, o); return f

@who
def arhat_stand_staff_broom():
    """ringed staff and broom: a thin old man with wisps over the ears"""
    o = dict(sit=0, skirt=3, coarse=1, nohook=1, robe=lin('#7c7360'), trim=lin('#a8683a'), thin=1, hunch=.8, temple=lin('#cfc9bd'), hair=lin('#cfc9bd'), brow_col=lin('#cfc9bd'), brow_w=.011, brow_up=-.8, mous=.045, goat=.06, goat_w=.018, lid=.3, smile=1, lines=1, nose=.5, skin=lin('#cda27c'), turn=6, nod=6, seed=10, step=-1)
    f, s_, Ys = figure(o); X = A(-.47, 0, .18); f.tube([X, X + A(0, 2.24, 0)], [.019, .017], 6, lin('#5b3d29'), 60, up=(0, 0, 1)); t = X + A(0, 2.22, 0); f.lathe(t, [(.017, 0), (.034, .02), (.026, .045), (.012, .07)], 6, GOLD, 40)
    a = np.radians(np.array([0, 38, 70, 105, 140, 180, 220, 255, 290, 322])); r = np.array([.13, .11, .10, .092, .09, .088, .09, .092, .10, .11]); ring = np.array([t + A(math.sin(x) * q * .95, .17 + math.cos(x) * q * 1.05, 0) for x, q in zip(a, r)]); mid = ring.mean(0); G = [[mid + (p - mid) * k + A(0, 0, z) for p in ring] for k, z in ((1.13, 0), (1, .014), (.87, 0), (1, -.014), (1.13, 0))]; f.grid(G, GOLD, 60, True, True); f.tube([t + A(0, .06, 0), t + A(0, .13, 0), t + A(0, .19, 0)], [.012, .024, .004], 5, GOLD, 60, up=(0, 0, 1))
    for k in (-1, 1):
        for z in (.0,): c = t + A(k * .095, .07, z); f.lathe(c, [(.026, -.005), (.038, 0), (.026, .005), (.026, -.005)], 6, GOLD * .85, 60, rot((1, 0, 0), 90) @ rot((0, 0, 1), 20 * k))
    W = X + A(.035, 1.22, -.075); arm(f, (-.24, Ys - .09, 0), (-.42, Ys - .36, -.04), W, CREAM, .7, .13, skin=o['skin'], trim=o['robe'] * .6); hand(f, W, (.05, .05, 1), (-1, 0, .15), -1, 1, (.35, .9), o['skin'], 1.15)
    b0, b1 = A(.36, 1.30, .24), A(.55, .40, .50); d = unit(b1 - b0); f.tube([b0 - d * .06, b0 + (b1 - b0) * .5, b1], [.016, .016, .018], 6, lin('#a8924e'), 60, up=(0, 0, 1)); tw, td = lin('#a37f48'), lin('#6d4e2a'); R = np.stack([unit(np.cross(d, A(0, 0, 1))), d, np.cross(unit(np.cross(d, A(0, 0, 1))), d)], 1)
    e = np.arange(12) * math.pi / 6; G = [[b1 + d * h * (1 if h < .3 else (1 + .10 * (j % 2))) + (R[:, 0] * math.cos(x) * wx + R[:, 2] * math.sin(x) * wz) * (1 if h < .1 else (1.08, .84)[j % 2]) for j, x in enumerate(e)] for h, wx, wz in ((-.05, .022, .022), (.0, .05, .04), (.06, .046, .036), (.16, .10, .055), (.36, .185, .08))]; f.grid(G, lambda i, j: lin('#7a2f22') if i == 1 else tw if j % 2 else td, 25, True, True, [([G[-1][j], G[-1][(j + 1) % 12], b1 + d * .30], td * .5) for j in range(12)])
    W = b0 + d * .12 + A(-.04, 0, -.07); arm(f, (.24, Ys - .09, 0), (.42, Ys - .37, .02), W, CREAM, .72, .14, skin=o['skin'], trim=o['robe'] * .6, over=(o['robe'], o['trim'])); hand(f, W, (.12, -.05, 1), (1, .1, -.1), 1, 1, (.35, .9), o['skin'], 1.15); feet(f, o, -1); return f

def bake(name, ao=True):
    f = WHO[name](); P, N, C = f.merged(); old = json.loads(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'boxes.json')).read())[name]; P, s = fit(P, old); k = seen(P); P, N, C = P[k], N[k], C[k]
    if ao: C = shade(P, N, C)
    print(name, *save(os.path.join(os.environ.get('OUT', OUT), name + '.glb'), name, [('body_1', 0, P, N, C)], [{'name': 'vcolor', 'pbrMetallicRoughness': {'roughnessFactor': .92, 'metallicFactor': 0}}]), 'stretch', s.round(3))

if __name__ == '__main__':
    for n in sys.argv[1:] or WHO: bake(n)
