"""Folding screen, theatre seat, grand piano, prop trunk (#281); all but the piano with the light copy (`_mid`) the game draws all the time, built here and never thinned by a machine.
python3 tools/cruise/salon.py [name ...]      (pictures: salon_tex.py)
Same origin, outer size and node names as before. The game shares materials by name, so this set has names of its own. It turns `lid` of the trunk about its back edge and folds the node `cloth` of the piano upwards from y = .64."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from dining import *; import struct
from parlour import loft, put, dome, rod, rloop, seat_back, dome_up, bx as pbx
from hiding import curtain, slabxz, cap, strip, inset, bez, dome as crown
S.clear(); DIR = 'furniture/leisure'
MATS.update({'FrenchPolish': dict(c='french_c', orm='french_orm', m=.55), 'Plush': dict(c='plush_c', r=.88, m=.28, two=1), 'Gilt': dict(col=(.83, .58, .24), r=.27, metal=.8), 'GoldSatin': dict(col=(.80, .50, .15), r=.40, metal=.45, two=1),
 'SilkDeco': dict(c='silk_deco_c', r=.55), 'PianoLacquer': dict(col=(.010, .009, .010), r=.10), 'Spruce': dict(c='honey_c', r=.38, m=.45), 'Score': dict(c='score_c', r=.9), 'Wire': dict(col=(.70, .69, .66), r=.3, metal=.8), 'Copper': dict(col=(.62, .30, .15), r=.35, metal=.8), 'Ivory': dict(col=(.86, .82, .72), r=.16), 'Ebony': dict(col=(.02, .018, .017), r=.28),
 'Hide': dict(c='hide_c', n='hide_n', r=.5, m=.34), 'Slat': dict(c='honey_c', r=.5, m=.42), 'Strap': dict(col=(.045, .040, .038), r=.42, metal=.55), 'TrunkBrass': dict(col=(.66, .44, .17), r=.34, metal=.75), 'Labels': dict(c='labels_c', r=.75), 'Ticking': dict(c='ticking_c', r=.95, m=.34)})
WD, PL, GI, GS = 'FrenchPolish', 'Plush', 'Gilt', 'GoldSatin'

def smooth(P, n, closed=True):
    """n points on a rounded curve through P"""
    P = A(P); k = len(P); t = lin(0, k if closed else k - 1, n, endpoint=not closed); i = np.minimum(np.floor(t).astype(int), k - 1 if closed else k - 2); f = (t - i)[:, None]; g = (lambda j: P[j % k]) if closed else (lambda j: P[np.clip(j, 0, k - 1)]); a, b, c_, d = g(i - 1), g(i), g(i + 1), g(i + 2)
    return .5 * (2 * b + (c_ - a) * f + (2 * a - 5 * b + 4 * c_ - d) * f ** 2 + (3 * b - a - 3 * c_ + d) * f ** 3)
def bar(m, mat, P, w, d, z=0, closed=False, back=True, ang=32):
    """flat bar bent along P in the x-y plane, `w` wide and `d` deep"""
    P = A(P); n = len(P); D = lambda a, b: (b - a) / np.maximum(np.linalg.norm(b - a, axis=1, keepdims=True), 1e-9); t1 = D(P, np.roll(P, -1, 0)); t0 = np.roll(t1, 1, 0)
    if not closed: t1[-1] = t0[-1]; t0[0] = t1[0]
    t = t0 + t1; t /= np.linalg.norm(t, axis=1, keepdims=True); N = np.stack([-t[:, 1], t[:, 0]], 1); N *= (w / 2 / np.maximum((N * np.stack([-t1[:, 1], t1[:, 0]], 1)).sum(1), .5))[:, None]; a, b = P + N, P - N; v = lambda q, h: np.c_[q, np.full(n, z + h)]
    R = [v(a, d / 2), v(b, d / 2), v(b, -d / 2), v(a, -d / 2)]; R = R + R[:1] if back else R[3:] + R[:3]; G = A(R)[:, list(range(n)) + ([0] if closed else [])]; m.grid(mat, G, ang=ang, flip=True)
arcp = lambda cx, cy, rx, ry, a0, a1, n: [(cx + rx * cs(q), cy + ry * sn(q)) for q in lin(a0, a1, n)]

# ---------- folding screen
@shape('')
def folding_screen(m, lite):
    w, H = .43, 1.95; x = -.79; z = .06; hw = w / 2 - .031; ya = H - .11; k = lambda a, b: b if lite else a; e = w / 2 - .016
    for i in range(4):
        a = 22 * (-1) ** i; cx, cz = x + w / 2 * cs(np.radians(a)), z - w / 2 * sn(np.radians(a))
        with m.at(cx, 0, cz, rot('y', a)):
            # frame: posts, three rails with a bead on each side, an arch as deep as the posts
            for s in (-1, 1): m.box(WD, s * e, (ya + .05) / 2, 0, .030, ya - .05, .035, .006); m.box(GI, s * e, .025, 0, .036, .05, .041, .005); lite or m.box(GI, s * e, .058, 0, .034, .006, .039, .002)
            for y in (.12, .62, 1.42):
                m.box(WD, 0, y, 0, 2 * hw + .004, .030, .029, .006)
                if not lite: [pbx(m, GI, 0, y, s * .015, 2 * hw, .005, .003, 'xX') for s in (-1, 1)]
            n = k(27, 15); O = arcp(0, ya, e, .1, 0, pi, n); C = [(px, py) for px, py in O]; R = []
            for o, h in ((.015, .0115), (.009, .0175), (-.009, .0175), (-.015, .0115), (-.015, -.0115), (-.009, -.0175), (.009, -.0175), (.015, -.0115)): R.append([(px * (1 + o / e), ya + (py - ya) * (1 + o / .1), h) for px, py in C])
            if lite: R = [R[0], R[3], R[4], R[7]]
            m.grid(WD, (R + R[:1])[::-1], uv=np.dstack(np.meshgrid(lin(0, .62, n) / .55, lin(0, .12, len(R) + 1) / .55))[..., ::-1], ang=35, flip=True)
            top = lambda q: ya + .085 * np.sqrt(max(1 - (q / hw) ** 2, 0)) + .002
            # brass work above and below: an oval between two uprights, bows outside, a crossing scroll with rings
            t, d = .0075, .010
            for y0, y1, up in ((.135, .605, 0), (1.435, 1.86, 1)):
                c_, h = (y0 + y1) / 2, (y1 - y0) / 2; lo = y0; hi = top(.06) if up else y1
                bar(m, GI, arcp(0, c_, .056, h * .56, 0, 2 * pi, k(30, 18) + 1)[:-1], t, d, closed=True)
                for s in (-1, 1):
                    bar(m, GI, [(s * .06, lo), (s * .06, hi)], t, d); bar(m, GI, [(s * .06 + s * .066 * sn(q), c_ + h * .92 * cs(q)) for q in lin(0, pi, k(17, 9))], t, d * .8)
                    P = [(s * hw, c_ + h * .92), (s * .135, c_ + h * .56), (s * .082, c_ + h * .22), (s * .06, c_), (s * .082, c_ - h * .22), (s * .135, c_ - h * .56), (s * hw, c_ - h * .92)]; bar(m, GI, smooth(P, k(19, 9), False), t, d * .9)
                    for q in (-1, 1): bar(m, GI, arcp(s * .122, c_ + q * h * .60, .030, .030, 0, 2 * pi, k(16, 9) + 1)[:-1], t * .9, d * 1.1, closed=True)
                    [m.lathe(GI, [(.013, 0), (.011, .004), (0, .0065)], k(10, 5), s * .06, c_, g * .004, rot('x', 90 * g), 60) for g in (1, -1)]
                for a0, a1 in ((lo, c_ - h * .56), (c_ + h * .56, top(0) if up else y1)): bar(m, GI, [(0, a0), (0, a1)], t, d)
            # the medallion: embroidered silk under a brass rim, held by a ladder on each side
            yc, r, L_ = 1.02, .088, .222; ring = lambda q, n: arcp(0, yc + L_, r + q, r + q, 0, pi, n) + arcp(0, yc - L_, r + q, r + q, pi, 2 * pi, n); n = k(18, 11); I = A(ring(-.002, n))
            for g in (1, -1): c0 = (0, yc, g * .0045); f = lambda p: (.5 + g * p[0] / (2 * r), .5 + (p[1] - yc) / (2 * (L_ + r))); J = len(I); m.tris('SilkDeco', [[c0, (*I[j], g * .0022), (*I[(j + 1) % J], g * .0022)][::g] for j in range(J)], [[(.5, .5), f(I[j]), f(I[(j + 1) % J])][::g] for j in range(J)], 60)
            bar(m, GI, ring(.004, n), .015, .017, closed=True); lite or bar(m, GI, ring(.0165, n), .004, .010, closed=True)
            for s in (-1, 1):
                bar(m, GI, [(s * .135, .634), (s * .135, 1.406)], t, d)
                for j in range(k(7, 5)): y = yc + (j - k(3, 2)) * k(.105, .15); x0 = r if abs(y - yc) < L_ else np.sqrt(max(r * r - (abs(y - yc) - L_) ** 2, 0)); bar(m, GI, [(s * (x0 + .009), y), (s * .132, y)], .006, .008)
                for y, y_ in ((.70, .634), (1.34, 1.406)): bar(m, GI, smooth([(s * .135, y), (s * .075, y + (.012 if y < 1 else -.012)), (s * .012, y_)], k(8, 4), False), .006, .008)
        x += w * cs(np.radians(a)); z -= w * sn(np.radians(a))
        if i < 3:
            for y in (.35, 1.0, 1.65): m.cyl(GI, x, y, z, .0095, .075, k(12, 8)); lite or [m.ball(GI, x, y + s * .040, z, .009, 8) for s in (-1, 1)]

# ---------- theatre seat
@shape('')
def theatre_seat(m, lite):
    n = 15 if lite else 21
    for s in (-1, 1):
        x = s * .3; e = [(.085, .185), (.155, .235), (.196, .33), (.226, .46), (.228, .56), (-.2, .56), (-.205, .44), (-.19, .30), (-.13, .185)]; r = 2 if lite else 3
        E = []                                                                                   # round the corners of the side board
        for i in range(9): p0, p1, p2 = A(e[i - 1]), A(e[i]), A(e[(i + 1) % 9]); E += [(1 - q) ** 2 * (p1 + (p0 - p1) * .32) + 2 * q * (1 - q) * p1 + q * q * (p1 + (p2 - p1) * .32) for q in lin(0, 1, r)]
        c_ = A(E).mean(0); ring = lambda q, dx: [(x + s * dx, c_[1] + (y - c_[1]) * q, c_[0] + (z - c_[0]) * q) for z, y in E]
        loft(m, WD, [ring(1, -.018), ring(1, .010), ring(.965, .018), ring(.86, .018), ring(.83, .012)], (1, 1), ang=32, grain='y'); loft(m, GI, [ring(.835, .0125), ring(.815, .0145), ring(.795, .0125)], (0, 0), ang=60, out=(s, 0, 0))
        with m.at(s * .311, .37, .012, rot('y', 90 * s)): dome(m, GI, 0, 0, 0, .030, .010, 10 if lite else 16, rows=((1, 0), (.95, .55), (.72, .6), (.55, 1), (0, 1.1)) if not lite else ((1, 0), (.8, .6), (0, 1)))
        P = smooth([(.215, .024), (.170, .045), (.128, .110), (.075, .178), (-.055, .178), (-.13, .110), (-.19, .045), (-.245, .024)], 11 if lite else 15, False); rod(m, 'Strap', [(x, y, z) for z, y in P], .024, 4, sq=(.8, 1.05), turn=pi / 4, ang=40)
        for z in (.195, -.21): (m.box('Strap', x, .012, z, .06, .024, .085, .006), m.lathe(GI, [(.012, 0), (.009, .006), (0, .008)], 8, x, .023, z + (.026 if z > 0 else -.026))) if not lite else pbx(m, 'Strap', x, .011, z, .06, .022, .085, 'y')
        q = smooth([(-.215, .578, .80), (-.12, .588, 1), (.08, .592, 1.08), (.18, .588, 1.1), (.235, .572, 1.04), (.262, .540, .80)], 9 if lite else 14, False); rod(m, WD, [(x - s * .002, y, z) for z, y, _ in q], [.0275 * w for *_, w in q], 8 if lite else 11, sq=(.85, 1), grain='z')
        q = smooth([(-.165, .604, .45), (-.13, .611, .95), (0, .615, 1.04), (.13, .613, .98), (.180, .602, .45)], 7 if lite else 12, False); rod(m, PL, [(x - s * .002, y, z) for z, y, _ in q], [.022 * w for *_, w in q], 7 if lite else 10, sq=(.8, 1), ang=85)
    with m.at(0, .42, -.2, rot('x', -13)):
        ring = lambda k, z: [(a, b, z) for a, b in seat_back(k, n)]
        loft(m, WD, [ring(.05, -.022), ring(.008, -.026), ring(0, -.018), ring(0, .02), ring(.010, .034), ring(.032, .036), ring(.0445, .008)], (0, 0), ang=38, grain='y')
        loft(m, WD, [ring(.045, -.0205)], (0, (0, .3, -.034)), out=(0, 0, -1), ang=80, grain='y'); g = lambda k, z, b0=.05: [(a, max(b, b0), z) for a, b in seat_back(k, n)]; loft(m, GI, [g(.060, -.0215), g(.0665, -.0255, .056)], (0, 0), out=(0, 0, -1), ang=60)
        loft(m, PL, [ring(.040, .0085)], (0, (0, .3, .0085)), out=(0, 0, 1), ang=80)                                                                  # cloth behind the tufting: no light through the gap
        rod(m, GS, [(a, b, .0335) for a, b in seat_back(.0455, n)], .0052, 4 if lite else 6, up=(0, 0, 1), caps=(0, 0))                                     # gold piping between wood and plush
        st = 2 if lite else 4; NX, NY = 6, 7; a, b = lin(0, NX, NX * st + 1), lin(0, NY, NY * st + 1); G = []
        for q in b:
            v = q / NY; row = []
            for p in a:
                u = 2 * p / NX - 1; top = .40 + .1435 * max(1 - abs(u) ** 2.6, 0) ** .5; edge = max((1 - abs(u) ** 5) * (1 - abs(2 * v - 1) ** 7), 0) ** .6; puff = abs(sn(pi * (p + q) / 2) * sn(pi * (p - q) / 2)) ** .55; row.append((u * .2435, .014 + v * (top - .014), .012 + edge * (.026 + .044 * puff)))
            G.append(row)
        G = A(G); Q = []
        for j in range(len(b) - 1):
            for i in range(len(a) - 1): c4 = [G[j, i], G[j, i + 1], G[j + 1, i + 1], G[j + 1, i]]; anti = (i + j + 1) % (2 * st) == 0 or ((i - j) % (2 * st) != 0 and abs(((i + j + 1) % (2 * st)) - st) > abs(((i - j) % (2 * st)) - st)); Q.append(c4[1:] + c4[:1] if anti else c4)      # fold every square along the crease of the tufting
        put(m, PL, Q, ang=85, ax=2)
        for i in range(1, NX):
            for j in range(1, NY):
                if (i + j) % 2 == 0: p = G[j * st][i * st]; dome(m, PL, p[0], p[1], p[2] - .002, .012 if lite else .0100, .010, 5 if lite else 7, rows=((1, 0), (0, 1)) if lite else ((1, 0), (0, 1)))
        # carved shell on the crown, gilt, with a scroll to each side
        k = 13 if lite else 23; t = lin(-.12, pi + .12, k); w = np.where(np.arange(k) % 2, 1, .84); R = lambda f, z, h: [(f * .062 * cs(q) * g, .575 + f * .07 * sn(q) * g, z + h * (g > .9)) for q, g in zip(t, w)]
        for sg in (1, -1): loft(m, GS, [R(1, 0, 0), R(.94, sg * .016, sg * .008), R(.3, sg * .026, 0), R(.02, sg * .034, 0)], (0, 0), False, out=(0, 0, sg), ang=35)
        for s in (-1, 1): rod(m, GS, smooth([(s * .05, .588, .02), (s * .1, .583, .028), (s * .15, .555, .032), (s * .195, .512, .036)], 5 if lite else 9, False), lin(.012, .004, 5 if lite else 9), 5 if lite else 8, up=(0, 0, 1), caps=(0, 1))
    with m.part('seat', (0, .4, -.14)):
        m.box(WD, 0, .385, .04, .55, .035, .42, .010); c_ = 4 if lite else 5; loop = lambda i, y: [(a, y, b + .045) for a, b in rloop(.2725 - i, .205 - i, .045 - min(i, .02), c_)]
        loft(m, PL, [loop(.014, .402), loop(.001, .412), loop(0, .455), loop(.010, .474), loop(.045, .487), loop(.12, .493)], (0, (0, .495, .045)), ang=80)
        for y, r in ((.4575, .0052), (.4085, .0045)): q = sorted([p for p in loop(-.001, y) if p[2] > .05], key=lambda p: p[0]); rod(m, GS, q, r, 4 if lite else 6, up=(0, 1, 0), caps=(0, 0))

# ---------- grand piano
def case(n):
    """the case seen from above, counter-clockwise from the front left: straight bass side at -x, S-shaped bent side at +x"""
    P = np.concatenate([bez((.74, .24), (.74, -.22), (.20, -.05), (.115, -.42), n), bez((.115, -.42), (.06, -.66), (-.10, -.70), (-.32, -.70), n // 2 + 2)[1:], bez((-.32, -.70), (-.60, -.70), (-.74, -.62), (-.74, -.42), n // 2 + 2)[1:]]); return np.array([(-.74, .62), (.74, .62), *P])
def lyre(m, x, y, z, k):
    with m.at(x, y, z):
        for s in (-1, 1): bar(m, GI, smooth([(s * .003 * k, 0), (s * .013 * k, .004 * k), (s * .017 * k, .017 * k), (s * .010 * k, .032 * k), (s * .012 * k, .046 * k), (s * .020 * k, .049 * k)], 12, False), .0032 * k, .0022, back=False)
        bar(m, GI, [(-.0125 * k, .038 * k), (.0125 * k, .038 * k)], .0028 * k, .002, back=False); [bar(m, GI, [(q * .0042 * k, .003 * k), (q * .0042 * k, .037 * k)], .0009 * k, .001, back=False) for q in (-1, 0, 1)]
@shape('')
def grand_piano(m, lite):
    K, E = 'PianoLacquer', 'Ebony'; O = case(17); n = len(O); r = lambda d, y: (lambda I: np.stack([I[:, 0], np.full(n, y), I[:, 1]], 1))(inset(O, d))
    m.grid(K, [r(.03, .63), r(.004, .636), r(.004, .655), r(.014, .662), r(.0, .672), r(.0, .945), r(.006, .953), r(.036, .953), r(.040, .947), r(.040, .862)], True, ang=38); cap(m, K, inset(O, .03), .63, -1)
    m.grid(GI, [r(-.0008, .690), r(-.0008, .6945)], True, ang=60); m.grid(WD, [r(.0395, .950), r(.0395, .8635)], True, ang=60)                          # gilt line round the case, red-brown inside of the rim
    I = inset(O, .04); c0 = A([.0, .1]); tr = [[c0, I[i], I[(i + 1) % n]] for i in range(n)]; m.tris('Spruce', [[(p[0], .864, p[1]) for p in t] for t in tr], [[(p[0] / .45, p[1] / .9) for p in t] for t in tr], 30)      # sound board
    # cast plate: a band that follows the rim, the pin block in front, five struts that spread where they land
    m.grid(GS, [r(.041, .864), r(.043, .886), r(.092, .888), r(.104, .864)], True, ang=30); pbx(m, GS, 0, .8765, .4375, 1.32, .025, .165, 'yzxX'); rim = inset(O, .10)
    def back(x): Q = rim[1:]; return min(p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]) for p, q in zip(Q, Q[1:]) if (p[0] - x) * (q[0] - x) <= 0 and p[0] != q[0])
    for x, w in ((-.47, -.03), (-.23, -.03), (.02, -.02), (.27, -.01), (.49, 0)):
        z = back(x + w); f = lin(0, 1, 6); m.grid(GS, [[(x + w * t + o * (.0085 + .022 * (abs(2 * t - 1) ** 6)), y - .006 * (abs(2 * t - 1) ** 6), .38 + (z - .38) * t) for t in f] for o, y in ((-1.2, .884), (-.8, .914), (.8, .914), (1.2, .884))], ang=40, flip=True)
    for x in lin(-.56, .56, 6): m.lathe(E, [(.017, 0), (0, .0002)], 10, x, .8893, .375, ang=80); m.torus(GS, x, .8895, .375, .0185, .0022, 10, 4, 'y')
    for i in range(38): x = -.36 + i * .0264; strip(m, 'Wire', (x, .895, .43), (x - .02, .895, back(x - .02)), .0022)
    for i in range(14): x = -.64 + i * .018; x1 = -.60 + i * .0345; strip(m, 'Copper', (x, .902, .43), (x1, .902, back(x1)), .0052)
    for i in range(58): x = -.64 + i * .0224; zz = .462 + .018 * (i % 3); m.quads('Wire', [[(x - .003, .889, zz), (x + .003, .889, zz), (x + .0025, .908, zz - .002), (x - .0025, .908, zz - .002)], [(x - .0025, .908, zz - .002), (x + .0025, .908, zz - .002), (x + .0025, .908, zz - .007), (x - .0025, .908, zz - .007)]], np.zeros((2, 4, 2)))       # tuning pins
    m.box('Plush', -.02, .909, .325, 1.22, .010, .035, .002); m.box(K, -.02, .922, .325, 1.23, .018, .022, .004)                                            # dampers on their felt
    # keyboard: 52 white keys, the black ones in twos and threes; the fall board behind them with a gilt lyre
    pbx(m, K, 0, .7125, .706, 1.48, .045, .212); m.box(K, 0, .728, .819, 1.48, .056, .022, .008); m.box(GI, 0, .7525, .8265, 1.24, .0025, .002, .0008); m.box(K, 0, .862, .632, 1.40, .150, .018, .006); m.box(GI, 0, .800, .6425, 1.22, .004, .003, .001); m.box('Plush', 0, .779, .645, 1.222, .008, .010, .002); lyre(m, 0, .836, .6420, 1.05)
    for s in (-1, 1): bar(m, GI, [(s * .06, .862), (s * .30, .862)], .0022, .0012, .6416, back=False); bar(m, GI, [(s * .060, .855), (s * .053, .862), (s * .060, .869), (s * .067, .862)], .0022, .0012, .6416, True, False)
    p = 1.222 / 52
    for i in range(52):
        a, b = -.611 + i * p + .0006, -.611 + (i + 1) * p - .0006; m.quads('Ivory', [[(a, .7765, .7995), (b, .7765, .7995), (b, .7765, .645), (a, .7765, .645)], [(a, .7735, .8035), (b, .7735, .8035), (b, .7765, .7995), (a, .7765, .7995)], [(a, .745, .803), (b, .745, .803), (b, .7735, .8035), (a, .7735, .8035)]], np.zeros((3, 4, 2)), 40)
        if i < 51 and (i + 5) % 7 not in (2, 6):
            x = b + .0006; F = lambda w, y, z: ((x - w, y, z), (x + w, y, z)); (a0, a1), (b0, b1), (c0_, c1), (d0, d1), (e0, e1) = F(.0066, .7762, .7445), F(.0056, .7865, .7400), F(.0044, .7890, .7340), F(.0044, .7890, .646), F(.0066, .7762, .646)
            m.quads(E, [[a0, a1, b1, b0], [b0, b1, c1, c0_], [c0_, c1, d1, d0], [a1, e1, d1, c1], [e0, a0, c0_, d0]], np.zeros((5, 4, 2)), 42)
    for s in (-1, 1):
        m.box(K, s * .6775, .777, .722, .125, .062, .19, .012); C = [(.70, .62), (.70, .80)] + [(b_, a_) for a_, b_ in smooth([(.808, .72), (.828, .765), (.800, .815), (.755, .855), (.700, .885), (.655, .915), (.62, .940)], 13, False)]; C = [(y, z) for y, z in C]
        a_, b_ = sorted((s * .74, s * .71)); m.grid(K, [[(xx, y, z) for xx in (a_, b_)] for y, z in C], ang=50)
        for xx, sg in ((b_, 1), (a_, -1)): c_ = (xx, .70, .62); m.tris(K, [[c_, (xx, *C[j + 1]), (xx, *C[j])][::sg] for j in range(len(C) - 1)], np.zeros((len(C) - 1, 3, 2)), 20)
    # music desk with a waisted top and a gilt line; an open score on it
    with m.at(0, .952, .475, rot('x', -16)):
        T = smooth([(0, .222), (.10, .214), (.17, .196), (.235, .190), (.29, .200), (.325, .188)], 11, False); D = [(.330, .004), (.330, .176)] + [tuple(q) for q in T[::-1]]; D = A(D + [(-a, b) for a, b in D[::-1][1:]]); mid = A([0, .1]); J = len(D); at = lambda q, z: [(*(mid + (p - mid) * [1 - q / .33, 1 - q / .1]), z) for p in D]
        m.grid(K, [at(.004, -.006), at(0, -.003), at(0, .003), at(.004, .006)], True, ang=40); m.tris(K, [[(*mid, z), at(.004, z)[j], at(.004, z)[(j + 1) % J]][::g] for z, g in ((.006, 1), (-.006, -1)) for j in range(J)], np.zeros((2 * J, 3, 2)), 20); m.grid(GI, [at(.0125, .0066), at(.0155, .0066)], True, ang=20)
        m.box(K, 0, .006, .022, .60, .012, .045, .004)
        for s in (-1, 1): u = lin(0, 1, 7); m.grid('Score', [[(s * .150 * q, y, .015 + .012 * sn(pi * q ** .55)) for q in u][::s] for y in (.013, .208)], uv=np.array([[(.5 + s * .5 * q, v) for q in u][::s] for v in (0, 1)]), ang=60)
        pbx(m, 'Ivory', 0, .110, .0100, .292, .186, .008, 'z')
    # lid: a real board, the front flap folded back on top of it
    c, s_ = cs(np.radians(38)), sn(np.radians(38))
    with m.at(-.74, .957, 0, rot('z', 38)):
        L_ = O.copy(); L_[0, 1] = L_[1, 1] = .335; L_ = np.array([(x + .74 + .006, z) for x, z in L_ if z <= .336]); slabxz(m, K, L_ * [.985, 1], .004, .024, .005); m.box(K, .74, .035, .205, 1.45, .018, .25, .005); [m.cyl(GI, x, .026, .339, .006, .06, 8, 'x', .001) for x in (.25, .74, 1.23)]
        T = A([(x, z) for x, z in L_ * [.985, 1]]); ct = T.mean(0); g = lambda q: [(*(ct + (p - ct) * (1 - q))[[0]], .0036, (ct + (p - ct) * (1 - q))[1]) for p in T]; m.grid(GI, [g(.075), g(.067)], True, ang=40, flip=True)                                                 # gilt line on the under side
    for z in (.22, -.12, -.42): m.cyl(GI, -.742, .957, z, .008, .07, 8, 'z', .001)
    m.tube(K, [(.665, .885, .10), (-.74 + 1.13 * c, .957 + 1.13 * s_, .10)], [.013, .010], 10); m.lathe(GI, [(.022, 0), (.020, .008), (.013, .012)], 12, .665, .886, .10); d = A([-.74 + 1.13 * c - .665, .957 + 1.13 * s_ - .885, 0]); m.tube(GI, [A([.665, .885, .10]) + d * t for t in (.93, .955)], .0125, 10)
    for x, z in ((-.55, .4), (.55, .4), (-.3, -.42)): m.lathe(K, [(.022, .03), (.030, .08), (.026, .12), (.052, .50), (.058, .54), (.044, .55), (.060, .57), (.060, .63)], 10, x, 0, z); m.lathe(GI, [(0, 0), (.026, .004), (.026, .03), (.018, .035)], 10, x, 0, z)
    Q = inset(O, .035); Q = np.array([(-.705, .55), (.705, .55)] + [(.72 - .012 * (1 - t), .55 - .03 * t) for t in (.5, 1)] + [(x, z) for x, z in Q if z < .5] + [(-.72, .50), (-.705, .55)]); curtain(m, Q, .012, .64, cut=1.41, per=6, rows=6, w=.12, seed=4, flare=.010, amp=.018, mat='Plush', trim=GS, hem=.034)

# ---------- prop trunk: hide on a wooden box, honey coloured slats, black iron, brass
def iron(m, x0, y0, x1, y1, z, t, eased=1):
    """flat strap on a wall facing +z, `t` proud of it"""
    e = min(.0035, t * .5) if eased else 0; a = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]; b = [(x + (e if x == x0 else -e), y + (e if y == y0 else -e), z + t) for x, y, _ in a]; m.quads('Strap', [b] + [[a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]] for i in range(4)], np.zeros((5, 4, 2)), 20)
def nail(m, x, y, z, r=.0075, k=6): q = lin(0, 2 * pi, k + 1); R = [(x + r * cs(t), y + r * sn(t), z) for t in q]; m.tris('TrunkBrass', [[(x, y, z + r * .6), R[i], R[i + 1]] for i in range(k)], np.zeros((k, 3, 2)), 80)
def label(m, i, x, y, z, w, turn, h=None):
    """luggage label number i, stuck on a wall facing +z"""
    h = h or w; u, v = (i % 2) * .5, .5 - (i // 2) * .5; e = .012
    with m.at(x, y, z, rot('z', turn)): m.quads('Labels', [[(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]], [[(u + e, v + e), (u + .5 - e, v + e), (u + .5 - e, v + .5 - e), (u + e, v + .5 - e)]])
@shape('')
def prop_trunk(m, lite):
    W_, D_, HY = 1.25, .74, .6; a, b = W_ / 2, D_ / 2; ST = (-a + .025, -.235, .235, a - .025); w = .014; k = 5 if lite else 6; Bx = (lambda mat, x, y, z, *q, ch=0, g=None: pbx(m, mat, x, y, z, *q)) if lite else (lambda mat, x, y, z, *q, ch=.004, g=None: m.box(mat, x, y, z, *q, ch, g))
    SIDES = ((0, a, b, ST), (180, a, b, ST), (90, b, a, (-b + .025, b - .025)), (-90, b, a, (-b + .025, b - .025)))
    def walls(y0, y1, nails):
        for ry, half, zz, X_ in SIDES:
            with m.at(0, 0, 0, rot('y', ry)):
                o = m.rng.random(2)
                for p, q in zip(X_, X_[1:]): p, q = p + .024, q - .024; c4 = [(p, y0 + .033), (q, y0 + .033), (q, y1 - .033), (p, y1 - .033)]; m.quads('Hide', [[(*v, zz - w) for v in c4]], [[(o[0] + v[0] / .34, o[1] + v[1] / .34) for v in c4]])      # one piece per bay: corners under a strap would bake black
                for x in X_:
                    thick = w - .0005 if abs(x) > .3 else .007; iron(m, x - .025, y0, x + .025, y1, zz - w, thick, not lite)
                    for s in (-.013, .013): [nail(m, x + s, y, zz - w + thick, k=k) for y in nails] if not lite or ry == 0 else None
                for y in ((y0, y0 + .034), (y1 - .034, y1)): iron(m, -half, y[0], half, y[1], zz - w, w, not lite)
    walls(.022, HY - .003, (.095, .30, .510) if lite else (.077, .16, .245, .355, .44, .535))
    for x in (-1, 1):
        for z in (-1, 1): Bx('Strap', x * (a - .05), .012, z * (b - .05), .1, .024, .1, ch=.006)
    def corner(y0, y1, up):
        """brass cap round a corner: two plates with a scalloped inner edge"""
        n = 4 if lite else 8; L_ = .088
        for x in (-1, 1):
            for z in (-1, 1):
                for f in (0, 1):
                    c_ = (0, y1 if up else y0); arc = [(L_ * cs(t), (y1 - (y1 - y0) * sn(t)) if up else (y0 + (y1 - y0) * sn(t))) for t in lin(0, pi / 2, n + 1)]; pt = (lambda p, o=.0032: (x * (a + o - p[0]), p[1], z * (b + o))) if f == 0 else (lambda p, o=.0032: (x * (a + o), p[1], z * (b + o - p[0])))
                    T = [[pt(c_), pt(p), pt(q)] for p, q in zip(arc, arc[1:])]; nrm = A([0, 0, z]) if f == 0 else A([x, 0, 0]); T = [t if np.cross(A(t[1]) - A(t[0]), A(t[2]) - A(t[0])) @ nrm > 0 else t[::-1] for t in T]; m.tris('TrunkBrass', T, np.zeros((len(T), 3, 2)), 20)
                    R = [[pt(p, -.002), pt(q, -.002), pt(q), pt(p)] for p, q in zip(arc, arc[1:])]; ctr = A(pt((L_ * .3, c_[1]))); R = [q if np.cross(A(q[1]) - A(q[0]), A(q[2]) - A(q[0])) @ (A(q[0]) - ctr) > 0 else q[::-1] for q in R]; m.quads('TrunkBrass', R, np.zeros((len(R), 4, 2)), 40)
                if not lite: [nail(m, x * (a - q), p, b + .003, .006, 6) for q, p in ((.018, (y0 * .3 + y1 * .7)), (.052, (y0 * .72 + y1 * .28) if not up else (y0 * .28 + y1 * .72)))] if z > 0 else None
    corner(.024, .112, 0)
    for ry in (0, 180):                                                                          # two rows of slats let in between the straps
        for x0, x1 in zip(ST, ST[1:]):
            for y in (.165, .425):
                if y > .4 and x0 < 0 < x1 and ry == 0: continue                                  # the lock sits here
                with m.at(0, 0, 0, rot('y', ry)): Bx('Slat', (x0 + x1) / 2, y, b - .009, x1 - x0 - .054, .050, .020, ch=.007)
    for s in (-1, 1):
        with m.at(0, 0, 0, rot('y', 90 * s)): Bx('Slat', 0, .165, a - .009, 2 * b - .104, .050, .020, ch=.007)
    label(m, 1, -.43, .292, b - w + .0015, .185, 5); label(m, 0, .02, .292, b - w + .0015, .175, -4); label(m, 3, .405, .30, b - w + .0015, .165, -9)
    with m.at(0, 0, 0, rot('y', 90)): label(m, 2, .13, .285, a - w + .0015, .16, 7)
    # inside: striped ticking on the walls, a dark floor; somebody hides in here
    i, j = a - .034, b - .034; m.quads('Dark', [[(-i, .045, j), (i, .045, j), (i, .045, -j), (-i, .045, -j)]], [[(0, 0), (2, 0), (2, 1.3), (0, 1.3)]])
    for f in ([(i, .045, j), (-i, .045, j)], [(-i, .045, -j), (i, .045, -j)], [(-i, .045, j), (-i, .045, -j)], [(i, .045, -j), (i, .045, j)]):
        p, q = map(A, f); nx = 5; e = np.linalg.norm(q - p) / .34; m.grid('Ticking', [[p + (q - p) * u + [0, v * (HY - .051), 0] for u in lin(0, 1, nx)] for v in lin(0, 1, 4)], uv=np.dstack(np.meshgrid(lin(0, round(e * 4) / 4, nx), lin(0, 1.6, 4))), ang=20)
    y = HY - .006; [pbx(m, 'Slat', *c_, 'y') for c_ in ((0, y - .005, (j + b - .012) / 2, 2 * a - .02, .014, b - .012 - j), (0, y - .005, -(j + b - .012) / 2, 2 * a - .02, .014, b - .012 - j), (-(i + a - .012) / 2, y - .005, 0, a - .012 - i, .014, 2 * j), ((i + a - .012) / 2, y - .005, 0, a - .012 - i, .014, 2 * j))]
    # leather handles on brass plates, lock, side catches
    for s in (-1, 1):
        with m.at(s * (a - w), 0, 0, rot('y', 90 * s)):
            for x in (-.135, .135): Bx('TrunkBrass', x, .42, .006, .062, .085, .010, ch=.003); nail(m, x, .450, .011, .007, k); nail(m, x, .390, .011, .007, k); m.torus('TrunkBrass', x, .42, .017, .017, .0045, 6 if lite else 10, 4 if lite else 6, 'x')
            H_ = smooth([(-.137, .420, .028, .8), (-.118, .392, .042, 1), (-.070, .356, .052, 1.25), (0, .343, .055, 1.4), (.070, .356, .052, 1.25), (.118, .392, .042, 1), (.137, .420, .028, .8)], 9 if lite else 13, False); rod(m, 'Hide|.62,.55,.5', [q[:3] for q in H_], [.0125 * q[3] for q in H_], 6 if lite else 10, sq=(1.05, .8), up=(0, 0, 1), k=.34)
    Bx('TrunkBrass', 0, .505, b + .001, .135, .135, .010, ch=.004); [nail(m, x, y, b + .006, .0065, k) for x in (-.054, .054) for y in (.452, .558)]; Bx('TrunkBrass', 0, .485, b + .009, .046, .064, .008, ch=.003); m.box('Ebony', 0, .490, b + .0135, .008, .022, .001, .0003) if not lite else None; m.lathe('Ebony', [(.0062, 0), (0, .0004)], 8, 0, .494, b + .0135, rot('x', 90)); m.quads('Ebony', [[(-.0045, .472, b + .0138), (.0045, .472, b + .0138), (.0022, .492, b + .0138), (-.0022, .492, b + .0138)]], np.zeros((1, 4, 2)))
    for x in (-.43, .43): Bx('TrunkBrass', x, .535, b + .001, .062, .085, .009, ch=.003)
    with m.part('lid', (0, HY, -b)):
        y0 = HY + .003; ye = .752; walls(y0, ye, (.678,)); n = 10 if lite else 14; Z = lin(-b, b, n + 1); Y_ = crown(Z, ye - .004, .826); Y_[0] = Y_[-1] = ye - .002; Yl = Y_ - w * .4
        s_ = np.r_[0, np.cumsum(np.hypot(np.diff(Z), np.diff(Y_)))]; m.grid('Hide', [[(x, y, z) for x in (-a + .006, a - .006)] for z, y in zip(Z, Yl)][::-1], uv=A([[(x / .34, -q / .34) for x in (-a, a)] for q in s_])[::-1], ang=60)
        for x in ST:                                                                             # straps over the dome
            T = list(zip(Z, Y_ + .004)); m.grid('Strap', [[(xx, y - d, z) for xx, d in ((x - .025, .012), (x - .025, .002), (x - .022, 0), (x + .022, 0), (x + .025, .002), (x + .025, .012))] for z, y in T][::-1], ang=40) if not lite else m.grid('Strap', [[(xx, y - d, z) for xx, d in ((x - .025, .012), (x - .025, 0), (x + .025, 0), (x + .025, .012))] for z, y in T][::-1], ang=40)
            for t in lin(-.30, .30, 4 if lite else 7):
                yy, an = np.interp(t, Z, Y_), np.degrees(np.arctan2(np.interp(t - .03, Z, Y_) - np.interp(t + .03, Z, Y_), .06))
                for s in (-.013, .013):
                    with m.at(x + s, yy + .0036, t, rot('x', -90 + an)): nail(m, 0, 0, 0, k=k)
        for s in (-1, 1): P = [(s * (a - .004), Yl[t], Z[t]) for t in range(n + 1)]; c_ = (s * (a - .004), ye - .01, 0); T = [[c_, P[t], P[t + 1]][::s] for t in range(n)]; m.tris('Hide', T, [[(p[2] / .34, p[1] / .34) for p in t] for t in T], 20)
        for x0, x1 in zip(ST, ST[1:]):
            for z in (-.245, 0, .245):
                yy = np.interp(z, Z, Y_); an = np.degrees(np.arctan2(np.interp(z - .03, Z, Y_) - np.interp(z + .03, Z, Y_), .06))
                with m.at((x0 + x1) / 2, yy, z, rot('x', an)): Bx('Slat', 0, .0005, 0, x1 - x0 - .054, .017, .052, ch=.006)
        yy = np.interp(.12, Z, Y_) - w * .4 + .0022; an = np.degrees(np.arctan2(np.interp(.09, Z, Y_) - np.interp(.15, Z, Y_), .06))
        with m.at(.415, yy, .122, rot('x', -90 + an)): label(m, 2, 0, 0, .0006, .150, 6)
        corner(ye - .070, ye + .003, 1)
        # underside: rim, ticking and two straps
        for c_ in ((0, y0 + .015, (j + b - .012) / 2, 2 * a - .02, .03, b - .012 - j), (0, y0 + .015, -(j + b - .012) / 2, 2 * a - .02, .03, b - .012 - j), (-(i + a - .012) / 2, y0 + .015, 0, a - .012 - i, .03, 2 * j), ((i + a - .012) / 2, y0 + .015, 0, a - .012 - i, .03, 2 * j)): pbx(m, 'Slat', *c_, 'Y')
        nx, nz = (7, 5) if lite else (11, 7); m.grid('Ticking', [[(x, y0 + .028 + .055 * (1 - (x / i) ** 4) * (1 - (z / j) ** 4), z) for x in lin(-i, i, nx)] for z in lin(-j, j, nz)], uv=np.dstack(np.meshgrid(lin(0, 3.5, nx), lin(0, 2, nz))), ang=70)
        for x in (-.3, .3): pbx(m, 'Hide|.62,.55,.5', x, y0 + .016, 0, .04, .008, 2 * j)
        Bx('TrunkBrass', 0, HY + .045, b + .003, .062, .118, .010, ch=.003); Bx('TrunkBrass', 0, HY - .012, b + .013, .044, .030, .008, ch=.002); m.lathe('TrunkBrass', [(.016, 0), (.014, .007), (0, .011)], 7 if lite else 12, 0, HY + .055, b + .008, rot('x', 90), 70)
        for x in (-.43, .43): Bx('TrunkBrass', x, HY + .038, b + .003, .062, .070, .008, ch=.003); Bx('TrunkBrass', x, HY - .004, b + .010, .030, .105, .007, ch=.002); Bx('TrunkBrass', x, HY - .050, b + .012, .044, .016, .010, ch=.003)
        for x in (-.42, 0, .42): m.cyl('Strap', x, HY, -b - .004, .008, .10, 6, 'x', .001)

MID = ('folding_screen', 'theatre_seat', 'prop_trunk')
if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        for lite in (0, 1) if n in MID else (0,):
            m = Din(n); S[n][0](m, lite); p = os.path.join(ROOT, DIR, n + '_mid' * lite + '.glb'); tri, size = m.save(p); print(f'{n + "_mid" * lite:20s}{tri:6d} tris {os.path.getsize(p) / 1000:4.0f} KB {size}', flush=True)
            if not lite: I['categories'][DIR]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
