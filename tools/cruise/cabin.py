"""Bookcase and double bed (+ light copy) of the cabins and the library (#205).
python3 tools/cruise/cabin.py [name ...]
Same origin, outer size, node name and material names as the first set in shapes.py / ship.py; `Name|r,g,b` paints with vertex colour, see service.py."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from service import *
S.clear(); DIR = 'furniture/cabin'; M = 'Mahogany'

# parts of the shared pictures without stains (u0, v0, size); cloth and paint stay inside them, the weave keeps its scale (#278)
CLEAN = {'Linen': (.02, .08, .20), 'Velvet': (.02, .10, .24), 'Cream': (.32, .44, .26), 'Canvas': (.02, .02, .20)}
def finish(out, rgb, fold=2.4):
    """last touch on a baked model (#278): cloth and paint without stains, finer wood grain, folds that read as folds (hollows darker, ridges lighter)"""
    q = iter(rgb); L = []
    for mats in out.values():
        for b, (U, idx, _) in mats.items():
            c = next(q)
            k_ = 'Linen' if b.startswith('Costume') else b                                                 # the costumes use the linen picture
            if k_ in CLEAN: u0, v0, w = CLEAN[k_]; t = np.abs((U[:, 6:8] - [u0, v0]) % (2 * w) - w); U[:, 6:8] = np.array([u0, v0]) + w - t
            if b == M: U[:, 6] *= 1.7                                                                 # the picture is a wide plank; furniture is veneered with a tighter figure
            if b in ('Linen', 'Velvet', 'Canvas', 'Damask') or b.startswith('Costume'):
                P, N = U[:, :3], U[:, 3:6]; key = np.unique(np.round(np.c_[P, N * .2], 3), axis=0, return_inverse=True)[1].ravel(); t = idx.reshape(-1, 3); i = np.concatenate([t[:, a] for a in (0, 1, 2, 0, 1, 2)]); j = np.concatenate([t[:, a] for a in (1, 2, 0, 2, 0, 1)])
                d = P[j] - P[i]; l = np.linalg.norm(d, axis=1); h = (N[i] * d).sum(1) / np.maximum(l, 1e-6); k = key.max() + 1; cav = np.bincount(key[i], h, k) / np.maximum(np.bincount(key[i], minlength=k), 1)
                c = c * (1 - np.clip(cav * (fold if b == 'Linen' else 1.5), -.12, .50))[key][:, None]
            L.append(np.clip(c, 0, 1))
    return L
class Cabin(Svc):
    def bake(s, **kw):
        out = super().bake(**kw); q = iter(s.rgb); L = []
        for mats in out.values():
            for b, (U, _, _) in mats.items(): c = next(q); f = (.22 + .33 * np.clip(-U[:, 4], 0, 1))[:, None]; hi = c.max(1, keepdims=True); L.append(f + (1 - f) * c if b == M else np.where(c.min(1, keepdims=True) > hi * .6, .42 * c / np.maximum(hi, 1e-6) + .58 * c, c) if b == 'Linen' else c)     # polished wood never goes black under a shelf, white cloth not under a pillow
        s.rgb = finish(out, L, 1.2); return out

# ---------- joinery
def raised(m, x, y, z, w, h, t=.012, rail=.012):
    """raised-and-fielded panel facing +z: a bead round the opening, a sunk bevel, a flat field that stands proud"""
    b = min(w, h) * .16; frame(m, M, x, y, z, w, h, [(0, 0), (.004, t * .8), (rail, t * .5), (rail + .002, -t * .5), (rail + b, t * .35)], M)
def mould(m, x, y, z, w, prof, side=None, ang=25):
    """moulding that runs along x and returns along both ends back to the depth `side`; profile (out, y), z = front face"""
    R = [[(x - w / 2 - o, y + v, side), (x - w / 2 - o, y + v, z + o), (x + w / 2 + o, y + v, z + o), (x + w / 2 + o, y + v, side)] for o, v in prof]
    loft(m, M, R, (0, 0), close=False, ang=ang, out=(0, 0, 1))
    for i in (0, -1): put(m, M, [R[i][::-1] if i == 0 else R[i]], 'x')

def leaf(m, x, y, z, a, l, w, up=.004):
    c, s = cs(a), sn(a); p = lambda u, v, q: (x + u * c - v * s, y + u * s + v * c, z + q); tip, b0, l_, r_, top = p(l, 0, 0), p(0, 0, 0), p(l * .45, w, 0), p(l * .45, -w, 0), p(l * .45, 0, up)
    m.tris('Brass', [(b0, r_, top), (r_, tip, top), (tip, l_, top), (l_, b0, top)], np.full((4, 3, 2), .3) + A([(0, 0), (.02, 0), (.01, .02)]), 20)
def wreath(m, x, y, z, R, n=9):
    """laurel wreath, tied at the bottom, open at the top"""
    for s in (-1, 1):
        for i in range(n): t = -pi / 2 + s * (.16 + i * (pi - .42) / (n - 1)); [leaf(m, x + R * cs(t), y + R * sn(t), z, t + s * (pi / 2 - o), R * .50, R * .115) for o in ((.55, -.55) if i < n - 1 else (.1,))]
        for a, l in ((-.45, .62), (-1.05, .80)): leaf(m, x, y - R, z, -pi / 2 + s * (pi / 2 + a), R * l, R * .10)
    dome(m, 'Brass', x, y - R, z, R * .16, .007, 7, rows=((1, 0), (.7, .8), (0, 1)), ang=60)

# ---------- bookcase
def tint(c, k): return ','.join(f'{min(1, v * k):.2f}' for v in c)
BOOKS = [('Trunk', (1, .92, .85)), ('Costume0', (1, .85, .85)), ('Costume6', (.85, 1, .9)), ('Costume2', (.8, .95, 1)), ('Gold', (.72, .60, .48)), ('Costume4', (1, .85, .95)), ('Trunk', (.75, .55, .45)), ('Costume0', (.72, .55, .55))]
GILT = 'Gold|1,.94,.62'
def book(m, w, h, d, kind, r, gilt=True, top=True, sides=(1, 1)):
    """stands on y = 0, spine towards +z at z = 0, centred on x: round back, bands, label, paper between two boards"""
    base, c = BOOKS[kind]; k = r.uniform(.62, 1); C = f'{base}|{tint(c, k)}'; b = min(.016, w * .24); e = .0032
    X = [-w / 2, -w * .27, w * .27, w / 2]; Z = [-.004, b * .8, b * .8, -.004]
    band = lambda y0, y1, q, mat, segs=(0, 1, 2): m.quads(mat, [[(X[i], y0, Z[i] + q), (X[i + 1], y0, Z[i + 1] + q), (X[i + 1], y1, Z[i + 1] + q), (X[i], y1, Z[i] + q)] for i in segs], [[(.1 + X[i] * 2, y0 * 2), (.1 + X[i + 1] * 2, y0 * 2), (.1 + X[i + 1] * 2, y1 * 2), (.1 + X[i] * 2, y1 * 2)] for i in segs], 60)
    band(0, h, 0, C)
    sd = [[(w / 2, 0, -.004), (w / 2, 0, -d), (w / 2, h, -d), (w / 2, h, -.004)], [(-w / 2, 0, -d), (-w / 2, 0, -.004), (-w / 2, h, -.004), (-w / 2, h, -d)]]; sd = [q for q, on in zip(sd, sides[::-1]) if on]; put(m, C, sd) if sd else None
    if top:                                                                                       # head: boards and spine edge in cloth, the paper a little lower
        put(m, C, [[(X[0], h, -.010), (X[0], h, Z[0]), (X[1], h, Z[1]), (X[1], h, -.010)], [(X[1], h, -.010), (X[1], h, Z[1]), (X[2], h, Z[2]), (X[2], h, -.010)], [(X[2], h, -.010), (X[2], h, Z[2]), (X[3], h, Z[3]), (X[3], h, -.010)]] + [[(s * w / 2 - (e if s > 0 else 0), h, -d), (s * w / 2 - (e if s > 0 else 0), h, -.010), (s * w / 2 + (e if s < 0 else 0), h, -.010), (s * w / 2 + (e if s < 0 else 0), h, -d)] for s in (-1, 1)])
        put(m, 'Linen|.86,.78,.62', [[(-w / 2 + e, h - .006, -d), (-w / 2 + e, h - .006, -.010), (w / 2 - e, h - .006, -.010), (w / 2 - e, h - .006, -d)]])
    if not gilt: return
    style = r.integers(4); g = .0035; q = .0016
    if style == 0:                                                                                # raised bands, each with a gilt line
        for t in (.14, .36, .86): band(h * t - .004, h * t + .004, .0032, f'{base}|{tint(c, k * .62)}'); band(h * t + .0055, h * t + .0085, q, GILT)
        lab = (.42, .62)
    elif style == 1: [band(h * t, h * t + g, q, GILT) for t in (.07, .10, .90, .93)]; lab = (.62, .82)
    elif style == 2: [band(h * t, h * t + g * 1.8, q, GILT) for t in (.12, .86)]; lab = (.55, .78)
    else: [band(h * t, h * t + g, q, GILT) for t in (.05, .945)]; lab = None
    if lab:
        dark = r.random() < .5; band(h * lab[0], h * lab[1], q + .0004, 'Costume0|.55,.35,.35' if dark and base != 'Costume0' else 'Costume2|.35,.35,.40')
        for i, t in enumerate((.68, .42)): y = h * (lab[0] + (lab[1] - lab[0]) * t); a = w * (.21, .14)[i]; zz = Z[1] + q + .0012; nl = max(3, int(a / .0019)); rl = np.random.default_rng(int(w * 1e5) + i); e_ = np.linspace(-a, a, nl + 1); hh = (.0085, .005)[i]; m.quads(GILT, [[(p + .0004, y, zz), (q_ - .0008, y, zz), (q_ - .0008, y + hh * t_, zz), (p + .0004, y + hh * t_, zz)] for p, q_, t_ in zip(e_, e_[1:], 1 - .3 * (rl.random(nl) < .5) * (np.arange(nl) > 0))], [[(0, 0), (.1, 0), (.1, .1), (0, .1)]] * nl, 20)
    elif w > .06:
        zz = Z[1] + q; s = min(w * .20, .016); y = h * .62; m.quads(GILT, [[(0, y - s * 1.4, zz), (s, y, zz), (0, y + s * 1.4, zz), (-s, y, zz)]], [[(0, 0)] * 4], 20)
def globe(m, x, y, z):
    m.lathe('Mahogany', [(.058, 0), (.058, .010), (.030, .020), (.010, .034), (.010, .066)], 10, x, y, z, ang=35)
    m.lathe('Linen|.32,.54,.63', [(.082 * max(cs(t), 0) + 1e-4, .162 + .082 * sn(t)) for t in lin(-pi / 2, pi / 2, 7)], 12, x, y, z, ang=80)
    with m.at(x, y + .162, z, rot('z', -23) @ rot('y', 25)):
        rod(m, 'Brass', [(.094 * cs(t), .094 * sn(t), 0) for t in lin(-pi / 2, pi / 2, 8)], .0045, 4, (1, 1), up=(0, 0, 1))
        for th, ph, a, b in ((-.35, .38, .62, .34), (-.10, -.32, .26, .46), (1.25, .30, .40, .34), (-1.5, -.1, .34, .4)):   # land
            P = [(th + a * cs(t) * (1 + .25 * sn(3 * t + th)), ph + b * sn(t) * (1 + .2 * cs(2 * t))) for t in np.arange(7) / 7 * 2 * pi]; f = lambda u, v: (.0848 * cs(v) * sn(u), .0848 * sn(v), .0848 * cs(v) * cs(u)); P = [[f(th + (u - th) * k, ph + (v - ph) * k) for u, v in P] for k in (.5, 1)]; m.tris('Linen|.80,.72,.42', [(f(th, ph), P[0][i], P[0][(i + 1) % 7]) for i in range(7)] + [q for i in range(7) for q in ((P[0][i], P[1][i], P[1][(i + 1) % 7]), (P[0][i], P[1][(i + 1) % 7], P[0][(i + 1) % 7]))], np.zeros((21, 3, 2)), 80)
def clock(m, x, y, z):
    a = lin(0, pi, 9); o = [(-.095, 0), (-.095, .11)] + [(-.095 * cs(t), .11 + .085 * sn(t)) for t in a[1:-1]] + [(.095, .11), (.095, 0)]
    loft(m, 'Mahogany', [[(x + p * k, y + .014 + q * k, z + dz) for p, q in o] for k, dz in ((1, -.05), (1, .036), (.94, .044))], (0, 1), ang=35, out=None); bx(m, 'Mahogany', x, y + .007, z, .22, .014, .115)
    c = (x, y + .118, z + .045); dome(m, 'Brass', *c, .066, .007, 14, rows=((1, 0), (.96, 1), (0, 1)), ang=30); dome(m, 'Linen|1,.95,.82', c[0], c[1], c[2] + .0072, .056, .001, 14, rows=((1, 0), (.98, 1), (0, 1)), ang=30)
    with m.at(c[0], c[1], c[2] + .0095): bar(m, 'Costume2|.2,.2,.2', (0, 0), (-.026, .018), .006); bar(m, 'Costume2|.2,.2,.2', (0, 0), (.012, .042), .005, .0006); [bar(m, 'Costume2|.2,.2,.2', (.046 * cs(t), .046 * sn(t)), (.053 * cs(t), .053 * sn(t)), .004) for t in np.arange(12) * pi / 6]
def vase(m, x, y, z): m.lathe('Costume6|1,1,1', [(.036, 0), (.034, .012), (.060, .07), (.066, .11), (.050, .155), (.026, .185), (.024, .205), (.036, .222), (.030, .222), (.018, .200)], 12, x, y, z, ang=60); m.lathe(GILT, [(.0672, .104), (.0672, .112)], 12, x, y, z)
@shape()
def bookcase(m, lite=0):
    H = 2.55; zb, zf = -.25, .225
    bx(m, M + '|.62,.60,.60', 0, 1.27, -.22, 1.50, 2.36, .02, 'xXyYz', 'y'); bx(m, M, 0, 1.27, -.236, 1.585, 2.5, .02, 'yYZ', 'y')
    with turn(m, 0, 0, -.246, 180):                                                                 # the library shows the backs too: three framed fields, plinth and top rail
        for x in (-.52, 0, .52): frame(m, M, x, 1.25, -.001, .50, 1.92, [(0, 0), (.004, .005), (.040, .005), (.052, 0)])
        bx(m, M, 0, .085, -.008, 1.62, .17, .024, 'yz', 'x'); bx(m, M, 0, 2.44, -.008, 1.62, .20, .024, 'z', 'x')
    for s in (-1, 1):
        bx(m, M, s * .775, 1.27, -.015, .035, 2.40, .46, 'yYzZ', 'y')
        with turn(m, s * .7925, 0, -.015, 90 * s):                                                    # ends: two framed panels
            for y, h in ((.62, .80), (1.72, 1.24)): frame(m, M, 0, y, 0, .36, h, [(0, 0), (.004, .008), (.022, .008), (.030, .001)])
        with m.at(s * .760, 0, zf):                                                                   # pilaster: block, two flutes, cap
            w = .072; x = [-w / 2, -w * .34, -w * .24, -w * .05, w * .05, w * .24, w * .34, w / 2]; z = [.018, .018, .008, .008, .018, .018]; zs = [.018, .018, .008, .018, .018, .008, .018, .018]
            loft(m, M, [[(-w / 2, y, -.03)] + [(p, y, q) for p, q in zip([-w / 2, -w * .36, -w * .22, -w * .08, w * .08, w * .22, w * .36, w / 2], zs)] + [(w / 2, y, -.03)] for y in (.36, 2.20)], (0, 0), close=False, ang=20, out=(0, 0, 1), grain='y')
            for y, h, e in ((.27, .18, .006), (2.265, .13, .006)): bx(m, M, 0, y, -.004, w + e * 2, h, .056, 'zyY' if y > 2 else 'z', 'y')
            for y in (.27, 2.265): dome(m, 'Brass', 0, y, .024, .017, .008, 8, rows=((1, 0), (.7, .8), (0, 1)), ang=60)
            for y in (.366, 2.195): bx(m, M, 0, y, -.002, w + .016, .014, .058, 'z', 'x')
    mould(m, 0, 0, .245, 1.55, [(.016, 0), (.016, .115), (.010, .130), (.002, .142), (0, .165)], zb)                                                                   # plinth
    mould(m, 0, 2.33, .245, 1.55, [(0, 0), (0, .070), (.006, .076), (.006, .088), (.002, .094), (.012, .122), (.032, .150), (.034, .158), (.044, .160), (.044, .196), (.038, .204), (-.01, .220)], zb)
    n = 20                                                                                              # dentils under the cornice
    for i in range(n): bx(m, M, -.75 + i * 1.5 / (n - 1), 2.437, .256, .038, .026, .020, 'zy', 'x')
    # gilt laurel on the frieze, as on the wardrobe
    wreath(m, 0, 2.374, .2465, .024, 6)
    for s in (-1, 1):
        for i in range(9): k = 1 - i * .07; [leaf(m, s * (.042 + .034 * i), 2.366, .2465, (0 if s > 0 else pi) + s * o, .044 * k, .010 * k) for o in ((.42, -.42) if i < 8 else (0,))]
        dome(m, 'Brass', s * .760, 2.366, .2465, .017, .007, 8, rows=((1, 0), (.7, .8), (0, 1)), ang=60)
    r = np.random.default_rng(11); x0, x1 = -.722, .722
    for j in range(6):
        y = .165 + j * .385; bx(m, M, 0, y + .0025, -.0, 1.52, .025, .43, 'xXz' , 'x'); y += .015
        mould_z = zf - .010; loft(m, M, [[(-.725, y - .030, mould_z), (.725, y - .030, mould_z)], [(-.725, y - .026, mould_z + .010), (.725, y - .026, mould_z + .010)], [(-.725, y - .006, mould_z + .010), (.725, y - .006, mould_z + .010)], [(-.725, y, mould_z), (.725, y, mould_z)]], (0, 0), close=False, ang=30, out=(0, 0, 1), grain='x')
        m.quads('Brass', [[(-.72, y - .0185, mould_z + .0112), (.72, y - .0185, mould_z + .0112), (.72, y - .0135, mould_z + .0112), (-.72, y - .0135, mould_z + .0112)]], [[(0, 0), (2.8, 0), (2.8, .01), (0, .01)]])
        for x in (-.48, 0, .48):                                                                      # brass card holders on the shelf edge
            frame(m, 'Brass', x, y - .016, mould_z + .0115, .062, .021, [(0, 0), (.0006, .0035), (.0035, .0035), (.0042, .001)], 'Linen|1,.95,.80'); m.quads('Linen|.20,.15,.12', [[(x - .020, y - .018, mould_z + .0131), (x + .016 - .004 * (j % 3), y - .018, mould_z + .0131), (x + .016 - .004 * (j % 3), y - .0145, mould_z + .0131), (x - .020, y - .0145, mould_z + .0131)]], [[(0, 0), (.1, 0), (.1, .01), (0, .01)]])
        plan = {0: ('stack', .30), 1: ('vase', -.40), 2: ('lean', .15), 3: ('clock', -.02), 4: ('lean', -.30), 5: ('globe', .42)}[j]; x = x0; done = False; run = 0
        while True:
            if not done and x > plan[1]:
                done = True; k = plan[0]
                if k == 'stack':
                    yy = y
                    for i in range(3):
                        t = (.055, .046, .040)[i]; hh = (.27, .25, .22)[i]
                        with m.at(x + .150 + (.006, -.008, .010)[i], yy + t / 2, .150 - .008 * i, rot('y', (2, -5, 7)[i]) @ rot('z', 90)):
                            with m.at(0, -hh / 2, 0): book(m, t, hh, .20, (1, 4, 2)[i], r)
                        yy += t
                    x += .31
                elif k == 'lean':
                    with m.at(x + .102, y + .5 * .052 * sn(np.radians(13)), .165, rot('z', 13)): book(m, .052, .30, .22, r.integers(8), r)
                    x += .135
                else: {'vase': vase, 'clock': clock, 'globe': globe}[k](m, x + .135, y, .10); x += .27
                continue
            if run <= 0: run = r.integers(2, 6) if r.random() < .5 else 1; first = True; kind = r.integers(8); sw = r.uniform(.046, .085); sh = r.uniform(.23, .325)     # sets of the same edition stand together
            w = sw * (1 if run > 1 else r.uniform(.9, 1.1)); run -= 1; h = min(sh + r.uniform(-.002, .002), .333 if j < 5 else .30)
            if x + w > x1:
                break
            with m.at(x + w / 2, y, .150 + r.uniform(-.022, .022), rot('y', r.uniform(-1.5, 1.5))): book(m, w - .002, h, r.uniform(.20, .24), kind, r, top=j < 5, sides=(first, run <= 0 or x + 2 * w > x1)); first = False
            x += w + (.0 if r.random() < .8 else .004)

# ---------- double bed
def cover(s, z, a, r, y, t):
    """point on a cloth that lies on the bed and hangs over the long sides: `s` across (0 = middle), `a` half width of the flat, `r` radius of the edge, `t` height above the flat y"""
    q = abs(s); g = np.sign(s) or 1; R = r + t; L = R * pi / 2
    if q <= a: return (s, y + t, z)
    u = (q - a) / R
    if u <= pi / 2: return (g * (a + R * sn(u)), y - r + R * cs(u), z)
    return (g * (a + R), y - r - (q - a - L), z)
def pillow(m, w, d, h, seed, nx, ny, lean=0, lite=0, trim=0):
    """lies on y = 0 with its middle at the origin; flat border, dented middle, creases running in from the corners"""
    r = np.random.default_rng(seed); ph = r.random(4) * 6; f = .024; a = lin(-1, 1, nx); b = lin(-1, 1, ny); ex = np.sign(a) * np.abs(a) ** .8; ey = np.sign(b) * np.abs(b) ** .8
    def pt(X, Y, up):
        t = max(1 - abs(X) ** 2.4, 0) ** .62 * max(1 - abs(Y) ** 2.4, 0) ** .62; x = X * w / 2 * (1 - .055 * (1 - Y * Y)); z = Y * d / 2 * (1 - .075 * (1 - X * X)); c = np.hypot(1 - abs(X), 1 - abs(Y))
        dent = .30 * np.exp(-((X - .1 * sn(ph[0])) ** 2 / .20 + (Y + .1) ** 2 / .16)); cr = .26 * np.exp(-c * 1.9) * sn(np.arctan2(1 - abs(Y), 1 - abs(X) + 1e-3) * 11 + ph[1]) + .09 * sn(X * 5 + Y * 3 + ph[2]) + .06 * sn(X * 8 - Y * 6 + ph[0]); sag = lean * .35 * Y
        return (x, h * (.5 + (.5 * t * (1 - dent + cr + sag) if up else -.5 * t * (1 + sag))), z)
    G = np.array([[pt(X, Y, 1) for X in ex] for Y in ey]); G2 = np.array([[pt(X, Y, 0) for X in ex[::2] if 1] for Y in ey[::2]]) if nx % 2 and ny % 2 else np.array([[pt(X, Y, 0) for X in ex] for Y in ey])
    m.grid('Linen', G[::-1], ang=85); m.grid('Linen|.92,.91,.90', G2, ang=85)
    E = np.concatenate([G[0], G[1:-1, -1], G[-1][::-1], G[1:-1, 0][::-1]]); k = len(E); n = E.copy(); n[:, 1] = 0; o = np.zeros_like(E)
    for i, p in enumerate(E): e = [abs(p[0]) > w * .465 * .985, abs(p[2]) > d * .455 * .985]; o[i] = (np.sign(p[0]) * f * e[0], .006 * sn(i * 1.7 + ph[3]), np.sign(p[2]) * f * e[1])
    F = E + o; m.grid('Linen|.97,.96,.95', [E, F], True, ang=60)
    if trim: n = E - E.mean(0); n[:, 1] = 0; n /= np.linalg.norm(n, axis=1, keepdims=True); up = A([0, .003, 0]); m.grid('Linen|.36,.03,.045', [F - n * .004 + up, F + n * .003 + up * .4, F + n * .003 - up, F - n * .004 - up], True, ang=80)     # wine-red piping
@shape(mid=True)
def double_bed(m, lite=0):
    W, L = 1.56, 2.12; fr = lambda *a, **k: frame(m, *a, **k)
    # posts: square, brass shoe, waisted neck, moulded cap
    for sx in (-1, 1):
        for sz, h in ((-1, 1.16), (1, .66)):
            x, z = sx * (W / 2 - .045), sz * (L / 2 - .045); q = .045
            P = [(q, q, .035), (q, q, h - .105), (q - .008, q - .008, h - .097), (q - .008, q - .008, h - .062), (q + .010, q + .010, h - .048), (q + .0125, q + .0125, h - .034), (q + .0125, q + .0125, h - .022), (q - .010, q - .010, h - .006), (0.004, .004, h)]
            tower(m, M, P if not lite else [P[i] for i in (0, 1, 3, 5, 6, 8)], .008 if not lite else .004, 1, x, z, caps=(0, 1), ang=30)
            tower(m, 'Brass', [(q + .003, q + .003, 0), (q + .003, q + .003, .036), (q - .004, q - .004, .042)], .006, 1, x, z, caps=(0, 0), ang=30)
            if not lite:
                for a, dx, dz in ((0, 0, 1), (90 * sx, sx, 0)):                                       # sunk panel on the outer faces, a brass rosette in the neck
                    with turn(m, x + dx * q, 0, z + dz * q, a): fr(M, 0, h * .5 + .02, .0006, .052, h - .33, [(0, 0), (.003, .004), (.010, .004), (.013, .0005)]); dome(m, 'Brass', 0, h - .080, -.0075, .014, .008, 6, rows=((1, 0), (.7, .8), (0, 1)), ang=70)
        # long rails with a cap mould
        x = sx * (W / 2 - .030); bx(m, M, x, .425, 0, .04, .17, L - .17, 'zZY', 'z'); bx(m, M, sx * (W / 2 - .024), .512, 0, .056, .016, L - .17, 'zZ', 'z')
        if not lite: bx(m, M, sx * (W / 2 - .008), .356, 0, .010, .022, L - .17, 'zZ', 'z')
    # headboard: two raised panels between stiles, moulded top rail with a low crest
    z = -L / 2 + .045; t = .018; iw = W - .17
    bx(m, M + '|.9,.9,.9', 0, .70, z, iw + .01, .74, .024, 'xXY', 'x' if lite else 'y')
    for y, hh in ((.41, .16), (1.030, .07)): bx(m, M, 0, y, z + .006, iw + .01, hh, .040, 'xXz', 'x')
    for x, ww in ((0, .09), (-iw / 2 + .035, .07), (iw / 2 - .035, .07)): bx(m, M, x, .745, z + .006, ww, .51, .038, 'zyY', 'y')
    pw = (iw - .23) / 2
    for s in (-1, 1): raised(m, s * (.045 + pw / 2), .745, z + .0135, pw, .50, .020, .016)
    n = 7 if lite else 15; a = lin(-1, 1, n); crest = .030 * np.maximum(cs(a * pi / 2 * 1.45), 0) ** 1.0
    pr = [(.030, 1.060), (.036, 1.066), (.036, 1.078), (.022, 1.086), (.026, 1.096), (.026, 1.104), (.010, 1.112)] if not lite else [(.036, 1.062), (.036, 1.080), (.022, 1.088), (.026, 1.104), (.010, 1.112)]
    ring = pr + [(-d, y) for d, y in pr[::-1]]; loft(m, M, [[(X * iw / 2, y + c * (y - 1.05) / .062, z + d) for d, y in ring] for X, c in zip(a, crest)], (0, 0), ang=35, grain='x')
    if not lite:
        with m.at(0, 1.030, z + .026): dome(m, 'Brass', 0, 0, 0, .024, .010, 12, sz=(1.7, 1), rows=((1, 0), (.86, .55), (.70, .45), (.45, .95), (0, 1)), ang=50)
        for s in (-1, 1): dome(m, M, s * .075, 1.030, z + .026, .012, .008, 8, sz=(1.8, 1), rows=((1, 0), (.6, .8), (0, 1)))
    # footboard: three raised panels outside
    z = L / 2 - .045; bx(m, M, 0, .455, z, iw + .01, .25, .034, 'xXY', 'x'); mm = [(.024, 0), (.034, .008), (.034, .020), (.026, .028), (.016, .036)]; rg = mm + [(-d, y) for d, y in mm[::-1]]; loft(m, M, [[(X * iw / 2, .576 + y, z + d) for d, y in rg] for X in (-1, 1)], (0, 0), ang=35, grain='x')
    if lite: fr(M, 0, .455, z + .018, iw - .06, .17, [(0, 0), (.006, .010), (.020, .002)])
    else:
        k = (iw - .10) / 3
        for i in (-1, 0, 1): raised(m, i * (k + .012), .455, z + .0205, k, .175, .014, .010)
    for i in range(7): bx(m, 'Wood', 0, .385, -.85 + i * .28, W - .1, .02, .09, 'xX')
    # mattress in a fitted sheet
    q = 5 if not lite else 2; tower(m, 'Linen|.95,.94,.92', [(.715, .965, .400), (.728, .975, .425), (.728, .975, .560), (.715, .965, .590), (.66, .92, .604)], .07, 3 if not lite else 2, caps=(0, 0), ang=80)
    nx, nz = (4, 3) if lite else (9, 7); X, Z = lin(-.675, .675, nx), lin(-.932, -.20, nz); m.grid('Linen|.95,.94,.92', [[(x, .604 + (0 if lite else .004 * sn(x * 9 + zz * 14)), zz) for x in X] for zz in Z[::-1]], ang=80)
    # duvet: one cloth from the foot to the head, rolled over there and laid back on itself, puffed between the creases
    a_, r_, y_ = .665, .070, .604; hang = .105; smax = a_ + (r_ + .06) * pi / 2 + hang; rr = np.random.default_rng(8); wv = [(rr.uniform(-7, 7), rr.uniform(3, 11), rr.random() * 6, rr.uniform(.4, 1)) for _ in range(6)]
    ns = 25 if lite else 61; u = lin(-1, 1, ns); Sx = smax * np.sign(u) * np.abs(u) ** (.80 if not lite else .72)
    def puff(s, z):
        w = sum(d * (1 - abs(sn((a * s + b * z + c) / 2)) ** .7) for a, b, c, d in wv) / 6; c = .29; box = (abs(sn(pi * s / c)) * abs(sn(pi * (z + .06) / c))) ** .45     # creases, and the stitched squares of the filling
        t = .036 + .026 * w * (.5 if lite else 1) + (.030 * box - .008 if not lite else .010); k = np.clip((abs(s) - a_) / .11, 0, 1); return t * (1 - k) + .053 * k
    flow = lambda s, z: np.clip((abs(s) - a_ - .10) / .16, 0, 1) * (.006 * (1 + sn(z * 21 + (2 if s > 0 else 0))) + .004 * (1 + sn(z * 37 + 1)))                               # soft folds of the part that hangs, always outwards
    def row(z, t):
        o = []
        for s in Sx: s2 = s * (1 + (.02 * sn(z * 9 + (1.3 if s > 0 else 0)) + .012 * sn(z * 23)) * (abs(s) > a_ + .15)); p = cover(s2, z, a_, r_, y_, t(s, z)); o.append((p[0] + np.sign(s) * flow(s, z), p[1], p[2]))
        return o
    zh, zt = -.36, -.06; body = lin(.925, zh + .02, 12 if lite else 41); R = [row(.955, lambda s, z: -.055), row(.950, lambda s, z: .012)]
    R += [row(z, puff) for z in body]
    lip = lambda k, h: row(zh - k, lambda s, z, h=h: puff(s, zh) + h)
    m.grid('Linen', R, ang=80); R = [R[-1]] + ([lip(.012, .004), lip(.022, .020), lip(.012, .036)] if not lite else [lip(.020, .018)])
    R += [row(z, lambda s, z: puff(s, z) + .034 + .006 * sn(s * 7 + z * 9)) for z in lin(zh + .02, zt, 3 if lite else 9)] + [row(zt + .010, lambda s, z: puff(s, z) + .020), row(zt + .008, lambda s, z: puff(s, z) + .002)]
    m.grid('Linen|.97,.96,.94', R, ang=80, flip=True)
    if not lite:                                                                                       # two sewn lines along the turned-back edge
        for zz in (zt - .035, zt - .050): m.grid('Linen|.66,.62,.56', [row(zz, lambda s, z: puff(s, z) + .0365 + .006 * sn(s * 7 + z * 9)), row(zz - .004, lambda s, z: puff(s, z) + .0365 + .006 * sn(s * 7 + z * 9))], ang=80)
    # velvet throw across the foot
    n = 21 if lite else 45; u = lin(-1, 1, n); smax = a_ + (r_ + .075) * pi / 2 + .150; Sx = smax * np.sign(u) * np.abs(u) ** (.80 if not lite else .72); z0, z1 = .33, .80
    vv = A([0, .055, .115, .30, .5, .70, .885, .945, 1]) if lite else lin(0, 1, 15)
    def th(v, lift=.010):
        def t(s, z): return puff(s, z) + lift + .008 * bool(lite) + (.006 if not lite else .004) * (sn(v * 19 + s * 2.5) + .6 * sn(v * 33 - s * 4 + 1)) * (.4 + .6 * min(1, abs(s)))
        return t
    def trow(v, lift=.010, ext=0):
        z = z0 + (z1 - z0) * v; o = []
        for s in Sx: c = 1 - .10 * max(0, abs(s) - a_) / .3 ; zz = (z0 + z1) / 2 + (z - (z0 + z1) / 2) * c + .012 * sn(s * 4 + 1); p = cover(s, zz, a_, r_, y_, th(v, lift)(s, zz)); k = np.clip((abs(s) - a_ - .1) / .2, 0, 1); o.append((p[0] + np.sign(s) * (flow(s, zz) + k * .004 * (1 + sn(v * 26 + np.sign(s)))), p[1], p[2]))
        return o
    T = [trow(v) for v in vv]; T = [trow(0, .0)] + T + [trow(1, .0)]; T = np.array(T); m.grid('Velvet', T[::-1], ang=75)
    # two woven gold lines along each edge, a gilt laurel in the middle
    for a, b in (((.055, .115),) if lite else ((.050, .085), (.105, .120))):
        for f_ in (0, 1): p, q = (a, b) if not f_ else (1 - b, 1 - a); m.grid('Gold|1,.92,.62', [trow(q, .010 + .0035), trow(p, .010 + .0035)], ang=75)
    def on(s, v): z = z0 + (z1 - z0) * v + .012 * sn(s * 4 + 1); return cover(s, z, a_, r_, y_, th((z - z0) / (z1 - z0), .0155)(s, z))
    vz = z1 - z0; R_ = .085; tl = []
    def sprig(s, v, a, l, w): c, d = cs(a), sn(a); f_ = lambda p, q: on(s + p * c - q * d, v - (p * d + q * c) / vz); tl.extend([(f_(0, 0), f_(l * .45, -w), f_(l, 0)), (f_(0, 0), f_(l, 0), f_(l * .45, w))])
    n_ = 6 if lite else 11
    for s in (-1, 1):
        for i in range(n_): t = -pi / 2 + s * (.14 + i * (pi - .40) / (n_ - 1)); [sprig(R_ * cs(t), .5 - R_ * sn(t) / vz, t + s * (pi / 2 - o), .046, .0085 if not lite else .012) for o in (.55, -.55)]
        sprig(0, .5 + R_ / vz, -pi / 2 + s * 1.0, .06, .008); sprig(0, .5 + R_ / vz, -pi / 2 + s * .45, .06, .008)
    for i in range(8): sprig(0, .5, i * pi / 4, .044 if i % 2 == 0 else .026, .009)                      # compass star
    m.tris('Gold|1,.92,.62', tl, np.full((len(tl), 3, 2), .3) + A([(0, 0), (.02, 0), (.01, .02)]), 80)
    # gold braid near each end, then a fringe
    for side in (0, -1):
        E = T[:, side]; I = T[:, 1 if side == 0 else -2]; g = np.sign(E[0, 0]); up = A([g * .003, 0, 0]); d0 = A([0, .030, 0]); d1 = A([0, .016, 0]); m.grid('Gold|1,.92,.62', [E + up + d1, E + up + d0], ang=75, flip=g > 0)
        k = 18 if lite else 34; p = lin(1, len(E) - 2, k + 1); F = np.stack([np.interp(p, range(len(E)), E[:, i]) for i in range(3)], 1); r3 = np.random.default_rng(3)
        for i in range(k): a, b = F[i], F[i + 1]; c = (a + b) / 2 - [0, .046 + r3.uniform(-.005, .005), 0] + [g * .003, 0, r3.uniform(-.004, .004)]; w = (b - a) * .22; tq = [[a, b, c + w, c - w]]; m.quads('Gold|1,.92,.62', tq if g > 0 else [q[::-1] for q in tq], [[(0, 0), (.1, 0), (.1, .1), (0, .1)]], 60)
    # pillows: two stand against the headboard, two lie in front
    nx, ny = (7, 5) if lite else (15, 11)
    for s in (-1, 1):
        with m.at(s * .365, .640, -.800, rot('z', s * 1.5) @ rot('y', s * -2) @ rot('x', 58)):
            with m.at(0, -.02, -.21 + .02): pillow(m, .63, .42, .20, 5 + s, nx, ny, 1, lite)
        with m.at(s * .355, .612, -.560, rot('y', s * 4) @ rot('x', 24)): pillow(m, .57, .37, .19, 11 + s, nx, ny, .5, lite, 1)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, mid, kw = S[n]
        for lite in (0, 1) if mid else (0,):
            m = Cabin(n); f(m, lite); p = os.path.join(ROOT, DIR, n + '_mid' * lite + '.glb'); tri, size = m.save(p, **kw); print(f'{n + "_mid" * lite:20s}{tri:6d} tris {os.path.getsize(p) / 1000:4.0f} KB {size}', flush=True)
            if not lite: I['categories'][DIR]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
