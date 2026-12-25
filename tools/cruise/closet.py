"""Shower stall (+ light copy) and the clothes in the wardrobe (#210).
python3 tools/cruise/closet.py [name ...]
Same origin, outer size, node names, pivots and material names as the first set in shapes.py; `Name|r,g,b` paints with vertex colour, see service.py.
The game squeezes the node `curtain` towards x = .56 when somebody searches the shower, and seats a person in the middle of the wardrobe (|x| < .28): keep both free."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from cabin import *
S.clear()
WINE = '.30,.035,.045'

class Closet(Svc):
    def bake(s, **kw):
        out = super().bake(**kw); q = iter(s.rgb); L = []
        for mats in out.values():
            for b, (U, _, _) in mats.items():
                c = next(q); hi = c.max(1, keepdims=True); pale = (c.min(1, keepdims=True) > hi * .72)                # white cloth never goes black in a fold; coloured cloth keeps its colour
                if b == 'Linen': c = np.where(pale, .40 * c / np.maximum(hi, 1e-6) + .60 * c, c)
                if b == 'Tile': c = np.where(pale, .25 + .75 * c, A([.24, .035, .04]))                                    # a wall has corners only: one dark corner must not stain all of it
                L.append(c)
        s.rgb = finish(out, L); return out

# ---------- shower stall
def fall(m, path, y0, y1, n, k, rows, amp, seed, tie=None, lite=0):
    """a curtain on rings: `n` soft round pleats along the path [(x, z) ...], k points per pleat, two wine-red bands above the hem.
    `tie` = height of a cord that gathers it"""
    r = np.random.default_rng(seed); P = A(path); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = lin(0, d[-1], n * k + 1); u = t / d[-1]
    C = np.stack([np.interp(t, d, P[:, i]) for i in (0, 1)], 1); T = (P[-1] - P[0]) / np.linalg.norm(P[-1] - P[0]); N = A([-T[1], T[0]]); ph = 2 * pi * n * u + .55 * sn(2 * pi * u * 2 + seed); a = np.interp(u, lin(0, 1, n + 1), r.uniform(.72, 1.12, n + 1)); b = np.interp(u, lin(0, 1, n + 1), r.uniform(-1, 1, n + 1))
    def row(y, out=0):
        v = (y1 - y) / (y1 - y0); g = amp * (.42 + .58 * v ** .6) * a; s = sn(ph + .35 * b * v); w = np.sign(s) * np.abs(s) ** .8 * g + .012 * v * sn(u * 5 + seed); x = .30 * d[-1] / n * sn(2 * ph) * .35 * v; c = 1
        if tie: q = np.exp(-((y - tie) / .16) ** 2); c = 1 - .52 * q - .15 * (y < tie) * (1 - q); w = w * (1 - .25 * q)
        mid = C.mean(0); Q = mid + (C - mid) * c + np.outer(x * c, T) + np.outer(w + out, N); return [(q[0], y, q[1]) for q in Q]
    g = lambda mat, ys: m.grid(mat, [row(y) for y in ys], ang=80)
    b0, b1, b2, b3 = y0 + .075, y0 + .165, y0 + .19, y0 + .205
    g(f'Linen|.95,.91,.82', [y0, b0]); g(f'Linen|{WINE}', [b0, b1]); 
    if not lite: g('Linen|.95,.91,.82', [b1, b2]); g(f'Linen|{WINE}', [b2, b3])
    g('Linen|.95,.91,.82', (sorted([b1, .55, .80, tie - .10, tie, tie + .10, 1.40, y1 - .05]) if lite and tie else list(lin(b1 if lite else b3, y1 - .05, rows)))); g('Canvas', [y1 - .05, y1])
def bottle(m, x, y, z, r, h, col, seg=8):
    m.lathe(f'Cream|{col}', [(r * .9, 0), (r, .006), (r, h * .62), (r * .45, h * .78), (r * .42, h * .84)], seg, x, y, z, ang=45); m.lathe('Brass', [(r * .55, h * .80), (r * .5, h), (0, h)], seg, x, y, z, ang=40)
    a = lin(-.2, 1.5, 4 if seg > 5 else 3); m.grid('Linen|1,.95,.80', [[(x + (r + .0012) * sn(t), y + q, z + (r + .0012) * cs(t)) for t in a] for q in (h * .18, h * .5)], ang=80)
@shape(mid=True)
def shower_stall(m, lite=0):
    W, H = 1.3, 2.25; h = W / 2; sg = 8 if lite else 14; C = 'Cream'; t = .06; yb, yt = .10, H + .0
    # tray: a rounded plinth, a raised curb on the two open sides, a sunk tiled floor
    tower(m, C, [(h - .004, h - .004, 0), (h, h, .006), (h, h, .088), (h - .008, h - .008, .10)], .02, 1 if lite else 2, caps=(0, 0), ang=40)
    e = [(0, .098), (0, .148), (-.010, .160), (-.074, .160), (-.084, .150), (-.084, .108)]; e = [e[i] for i in (0, 1, 2, 3, 5)] if lite else e
    loft(m, C, [[(x + sx * o, y, z + sz * o) for o, y in e] for x, z, sx, sz in ((-h, h - .004, 0, 1), (h - .004, h - .004, 1, 1), (h - .004, -h, 1, 0))], (0, 0), close=False, ang=30, out=(0, 1, 0))
    i = h - t; j = h - .088; put(m, 'Tile', [[(-i, .108, j), (j, .108, j), (j, .108, -i), (-i, .108, -i)]])
    # walls: tiled inside and outside, a wine-red border between two cream beads, a round coping, a bull-nose down each free end
    bs, bt = 1.30, 1.40
    for a, b, nx, nz in (((-h + t, h), (-h + t, -h + t), 1, 0), ((-h + t, -h + t), (h, -h + t), 0, 1), ((-h, -h), (-h, h), -1, 0), ((h, -h), (-h, -h), 0, -1)):
        q = lambda y0, y1, o, mat: put(m, mat, [[(a[0] + nx * o, y0, a[1] + nz * o), (b[0] + nx * o, y0, b[1] + nz * o), (b[0] + nx * o, y1, b[1] + nz * o), (a[0] + nx * o, y1, a[1] + nz * o)]])
        q(yb, bs, 0, 'Tile'); q(bt, yt, 0, 'Tile'); q(bs, bt, .003, 'Tile|.60,.15,.15')
        for y in (bs, bt):
            pr = [(0, y - .012), (.009, y - .007), (.009, y + .007), (0, y + .012)] if not lite else [(0, y - .012), (.010, y), (0, y + .012)]
            loft(m, C, [[(p[0] + nx * o, yy, p[1] + nz * o) for o, yy in pr] for p in (a, b)], (0, 0), close=False, ang=50, out=(nx, 0, nz))
    cp = [(-.012, 0), (-.016, .008), (-.014, .022), (-.002, .030), (t + .002, .030), (t + .014, .022), (t + .016, .008), (t + .012, 0)]; cp = [cp[i] for i in (0, 2, 3, 4, 5, 7)] if lite else cp       # out of the wall towards the inside
    loft(m, C, [[(-h + .008 + o * .9, yt - .004 + y, h + .004) for o, y in cp], [(-h + .008 + o * .9, yt - .004 + y, -h + .008 + o * .9) for o, y in cp], [(h, yt - .004 + y, -h + .008 + o * .9) for o, y in cp]], (1, 1), ang=50, ax=None)
    k = 3 if lite else 6; ar = [(-.004 + (t + .008) * (1 - cs(a)) / 2, .014 * sn(a)) for a in lin(0, pi, k + 1)]
    loft(m, C, [[(-h + o, y, h - .008 + z) for o, z in ar] for y in (.15, yt)], (0, 0), close=False, out=(0, 0, 1), ang=60); loft(m, C, [[(h - .008 + z, y, -h + o) for o, z in ar] for y in (.15, yt)], (0, 0), close=False, out=(1, 0, 0), ang=60)
    # drain
    m.lathe('Brass', [(.058, .108), (.055, .113), (.040, .113), (.037, .110), (0, .110)], sg, .1, 0, .1, ang=30)
    if not lite: [flat3(m, 'Black', .1, .1114, .1, a) for a in np.arange(6) * 60]
    # curtain rail: wall roses, a bend at the open corner, a stay to the wall
    r = .28; y = 2.08; n = 4 if lite else 8; sq = 6 if lite else 8
    path = [(-h + t, y, h - .05), (-.1, y, h - .05), (h - r - .05, y, h - .05)] + [(h - r - .05 + r * sn(a), y, h - r - .05 + r * cs(a)) for a in lin(0, pi / 2, n + 1)[1:-1]] + [(h - .05, y, h - r - .05), (h - .05, y, -h + t)]; rod(m, 'Brass', path, .013, sq, (0, 0), up=(0, 1, 0))
    ros = [(.036, 0), (.036, .006), (.024, .012), (.018, .026), (0, .026)] if not lite else [(.034, 0), (.030, .010), (.013, .022)]
    m.lathe('Brass', ros, 8 if lite else 12, -h + t, y, h - .05, rot('z', -90), ang=35); m.lathe('Brass', ros, 8 if lite else 12, h - .05, y, -h + t, rot('x', 90), ang=35)
    # exposed mixer: bar, two cross taps, riser, overhead rose, hand shower on a hose
    zb = -h + t; zp = zb + .045; q = 5 if lite else 8; B = 'Brass'
    for x in (-.075, .075): m.lathe(B, [(.030, 0), (.030, .006), (.014, .014), (.014, .045)] if not lite else [(.028, 0), (.014, .012), (.014, .045)], q + 1, x, 1.02, zb, rot('x', 90), ang=35)
    rod(m, B, [(-.115, 1.02, zp), (.115, 1.02, zp)], .021, q, (1, 1), up=(0, 1, 0)); m.lathe(B, [(.026, -.03), (.030, -.02), (.030, .02), (.026, .03), (.016, .045)], q, 0, 1.02, zp, ang=45)
    for s in (-1, 1):
        rod(m, B, [(s * .115, 1.02, zp), (s * .150, 1.02, zp)], [.014, .017], q, (0, 1), up=(0, 1, 0))
        for a in ((0, 90) if lite else (20, 110)):
            c_, s_ = .040 * cs(np.radians(a)), .040 * sn(np.radians(a)); rod(m, B, [(s * .142, 1.02 - s_, zp - c_), (s * .142, 1.02 + s_, zp + c_)], .0075, 4 if lite else 6, (1, 1), up=(1, 0, 0))
    ry = 1.86; rod(m, B, [(0, 1.05, zp), (0, 1.5, zp), (0, ry, zp)] + [(0, ry + .11 * sn(a), zp + .11 * (1 - cs(a))) for a in lin(0, pi / 2, 3 if lite else 6)[1:]] + [(0, ry + .11, zp + .20), (0, ry + .085, zp + .235)], .0115, sq, (0, 0), up=(1, 0, 0))
    m.lathe(B, [(.088, 0), (.095, .008), (.090, .016), (.052, .034), (.020, .046), (.013, .066)] if not lite else [(.090, 0), (.092, .014), (.045, .036), (.013, .062)], 10 if lite else 18, 0, ry + .025, zp + .237, ang=40); put(m, 'Brass|.55,.50,.45', [[(.062 * a, ry + .026, zp + .237 + .062 * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]])
    m.lathe(B, [(.030, 0), (.026, .008), (.012, .012), (.012, .045)], q, 0, 1.70, zb, rot('x', 90), ang=35)
    hx = -.0; hc = (hx + .045, 1.52, zp + .02); rod(m, B, [(0, 1.52, zp), hc], .010, 5, (0, 1), up=(0, 1, 0))                                                    # cradle
    with m.at(hc[0] + .012, 1.52, zp + .03, rot('x', 24)):
        m.lathe('Cream|.96,.93,.86', [(.009, -.075), (.013, -.06), (.013, .05), (.009, .065)], q, 0, 0, 0, ang=50)
        with m.at(0, .088, .010, rot('x', 66)): m.lathe(B, [(.010, -.026), (.034, -.006), (.036, .004), (.030, .008), (0, .008)], 8 if lite else 12, 0, 0, 0, ang=40)
    T = lin(0, 1, 7 if lite else 16); p0, p1, p2, p3 = A([.03, .99, zp + .005]), A([.10, .55, zp + .03]), A([.17, .80, zp + .10]), A([hc[0] + .012, 1.45, zp]); rod(m, 'Brass|.85,.85,.88', [p0 * (1 - v) ** 3 + 3 * p1 * v * (1 - v) ** 2 + 3 * p2 * v * v * (1 - v) + p3 * v ** 3 for v in T], .0065, 4 if lite else 5, (0, 0), up=(1, 0, .2))
    # corner basket, two shelves: wire rims, a plate, bottles, a cake of soap
    cx, cz = -h + t, -h + t
    for k, y in enumerate((1.05, 1.47)):
        R = .185 - .02 * k; a = lin(0, pi / 2, 4 if lite else 8); arc = [(cx + R * sn(b), cz + R * cs(b)) for b in a]
        put(m, 'Brass|.75,.72,.68', [[(cx, y, cz), (arc[i][0], y, arc[i][1]), (arc[i + 1][0], y, arc[i + 1][1]), (cx, y, cz)] for i in range(len(arc) - 1)], ax=1); put(m, 'Brass|.4,.38,.35', [[(cx, y - .002, cz), (arc[i + 1][0], y - .002, arc[i + 1][1]), (arc[i][0], y - .002, arc[i][1]), (cx, y - .002, cz)] for i in range(len(arc) - 1)], ax=1)
        for yy in ((y, y + .05) if not lite else (y + .02,)): rod(m, B, [(x, yy, z) for x, z in arc], .005 if not lite else .008, 4, (0, 0), up=(0, 1, 0))
        if not lite: [rod(m, B, [(arc[i][0], y, arc[i][1]), (arc[i][0], y + .05, arc[i][1])], .0035, 4, (0, 0)) for i in (1, 3, 4, 6)]
    bs_ = 5 if lite else 7
    for x, z, k, r_, h_, col in ((.045, .115, 0, .026, .19, WINE), (.110, .050, 0, .030, .155, '.32,.50,.42'), (.050, .050, 0, .027, .21, '.95,.80,.50'), (.050, .095, 1, .028, .17, '.36,.46,.58'), (.100, .045, 1, .024, .14, '.95,.92,.84')): bottle(m, cx + x, (1.05, 1.47)[k] + .001, cz + z, r_, h_, col, bs_)
    with m.at(cx + .115, 1.052, cz + .118, rot('y', 40)): tower(m, 'Linen|1,.86,.74', [(.028, .018, 0), (.033, .022, .008), (.033, .022, .016), (.026, .015, .023)], .012, 1, ang=70)
    # towel on a rail, wine-red border
    x0, x1, y, z = .235, .505, 1.18, zb + .070
    for x in (x0 - .03, x1 + .03): rod(m, B, [(x, y, zb), (x, y, z)], .009, 5, (0, 0), up=(0, 1, 0)); m.lathe(B, [(.024, 0), (.020, .010), (0, .012)], 7 if lite else 10, x, y, zb, rot('x', 90), ang=35); m.ball(B, x, y, z, .014, 6 if lite else 8)
    rod(m, B, [(x0 - .03, y, z), (x1 + .03, y, z)], .009, 6, (0, 0), up=(0, 1, 0)); X = lin(x0, x1, 5 if lite else 13); w = lambda x, v: .008 * v * sn((x - x0) * 46 + 1) + .004 * v * sn((x - x0) * 90)
    def tw(yy, v): return [(x + (x - .37) * -.05 * v, yy + .006 * sn(x * 14) * v, z + .017 + .006 * v + w(x, v)) for x in X]
    L = .62; g = lambda mat, vs: m.grid(mat, [tw(y - L * v, v) for v in vs], ang=80); TW = 'Linen'
    g(TW, [1, .90]); g(f'Linen|{WINE}', [.90, .80]); g(TW, [.80, .77]); g(f'Linen|{WINE}', [.77, .75]); g(TW, lin(.75, .06, 3 if lite else 5))
    m.grid(TW, [tw(y - L * .06, .06), [(x, y + .010, z + .013) for x in X], [(x, y + .015, z) for x in X], [(x, y + .008, z - .014) for x in X], [(x, y - .30, z - .024) for x in X]], ang=80)
    m.grid('Linen|.97,.95,.92', [[(p[0], p[1], p[2] - .012) for p in tw(y - L, 1)], tw(y - L, 1)], ang=30)
    # curtains
    with m.part('curtain', (0, 2.08, h - .05)):
        k = 6 if lite else 8; y1 = 2.052; fall(m, [(-h + .085, h - .05), (.125, h - .05)], .172, y1, 9, k, 3 if lite else 5, .030, 1, lite=lite)
        fall(m, [(h - .052, .33), (h - .052, -.12)], .172, y1, 5, k, 4 if lite else 8, .026, 4, tie=1.06, lite=lite)
        a = np.arange(10 if lite else 16) / (10 if lite else 16) * 2 * pi; zc = .105; loft(m, f'Linen|{WINE}', [[(h - .052 + rx * cs(b), y_, zc + rz * sn(b)) for b in a] for rx, rz, y_ in ((.034, .100, 1.035), (.040, .108, 1.050), (.040, .108, 1.075), (.034, .100, 1.090))], (0, 0), ang=60)
        for i in range(10): ring(m, -h + .105 + i * .0665, 2.068, h - .05, 'x', lite)
        for i in range(5): ring(m, h - .05, 2.068, .30 - i * .1, 'z', lite)
def ring(m, x, y, z, ax, lite):
    if not lite: return m.torus('Brass', x, y, z, .019, .0032, 7, 3, ax)
    for s in (-1, 1): d = s * .018; bar3 = [(x, y + .014, z + d), (x, y - .022, z + d * .4)] if ax == 'x' else [(x + d, y + .014, z), (x + d * .4, y - .022, z)]; rod(m, 'Brass', bar3, .0035, 3, (0, 0))
def flat3(m, mat, x, y, z, a):
    c, s = cs(np.radians(a)), sn(np.radians(a)); p = lambda u, v: (x + u * c - v * s, y, z + u * s + v * c); put(m, mat, [[p(.012, -.003), p(.012, .003), p(.033, .005), p(.033, -.005)]], ax=1)

# ---------- clothes. Local frame: the wearer faces +z, shoulders along x, y = 0 at the hanger's hook eye; `hang` turns it sideways on the rail
def body(m, mat, rows, n, folds=0, seed=0, deep=0, split=None):
    """closed cloth: rows of (y, half width, half depth, droop of the shoulder line, fold strength), top to bottom"""
    a = np.arange(n) / n * 2 * pi; r = np.random.default_rng(seed); f1, f2 = r.random(2) * 6; R = []
    for y, w, d, dr, k in rows:
        c, s = cs(a), sn(a); x = np.sign(c) * np.abs(c) ** .82 * w; z = np.sign(s) * np.abs(s) ** .75 * d; q = 1 + k * (sn(folds * a + f1) + .35 * sn((folds * 2 - 1) * a + f2)); x = x * (1 + (q - 1) * .35); z = z * q + k * .02 * sn(a * 3 + f2)
        R.append(np.stack([x, y - dr * np.abs(x / w) ** 1.4, z], 1))
    G = np.array(R[::-1]); m.grid(mat, G[:, ::-1], True, ang=75); return R
def sleeve(m, mat, sx, y, L, r0, r1, n, rows, seed, cuff=None, x0=.185, out=.055, btn=None):
    """hangs a little forward, bent at the elbow, wrinkled there"""
    v = np.r_[0, .018, .07, lin(.2, 1, rows - 3)]; f = lambda t: A([sx * (x0 + out * np.sqrt(np.clip(t * 5, 0, 1)) - .012 * t), y - .035 * min(t * 6, 1) - L * t, .010 + .030 * t * t]); r = np.random.default_rng(seed); q = r.random() * 6; R = []
    for i, t in enumerate(v):
        c = f(t); a = np.arange(n) / n * 2 * pi; rr = (r0 + (r1 - r0) * t) * (1 + .11 * sn(t * 17 + q + a) * np.exp(-((t - .5) / .28) ** 2) + .05 * sn(a * 3 + q)) * ((.15, .68, .96)[i] if i < 3 else 1); R.append(np.stack([c[0] + rr * cs(a) * .92, c[1] - .3 * rr * sx * cs(a) * (i < 3), c[2] + rr * sn(a) * 1.05], 1))
    G = np.array(R[::-1]); m.grid(mat, G[:, ::-1], True, ang=80); e = f(1); p = lambda t, k: [f(t) + [(r0 + (r1 - r0) * t) * k * cs(b), 0, (r0 + (r1 - r0) * t) * k * 1.05 * sn(b)] for b in np.arange(n) / n * 2 * pi][::-1]
    if cuff:
        c1, c2 = cuff; up = .16 if L > .4 else .12; m.grid(c1, [p(1.0, 1.10), p(1 - up, 1.13), p(1 - up - .012, 1.0)], True, ang=40)
        if c2: m.grid(c2, [p(1.045, .86), p(.99, .90)], True, ang=60)
        if btn: [dome(m, btn, e[0], y - .035 - L * (1 - up * k), e[2] + r1 * 1.17, .008, .005, 6) for k in (.25, .55, .85)]
def surf(R, x, y, off=.004):
    """depth of the front of a body at (x, y)"""
    b = None
    ys = [r[:, 1].mean() for r in R]; best = []
    for r in R:
        f = r[r[:, 2] > 0]; f = f[np.argsort(f[:, 0])]; best.append((np.interp(x, f[:, 0], f[:, 1]), np.interp(x, f[:, 0], f[:, 2])))
    best = A(best)[::-1]; return np.interp(y, best[:, 0], best[:, 1]) + off
def patch(m, mat, R, pts, off=.005, ang=60, sub=1):
    """flat shape laid on the front of a body: pts = rows of (x, y), left to right"""
    m.grid(mat, [[(x, y, surf(R, x, y, off)) for x, y in r] for r in pts], ang=ang)
def hanger(m, y=0):
    rod(m, 'Mahogany', [(-.150, -.100, 0), (-.08, -.070, 0), (0, -.050, 0), (.08, -.070, 0), (.150, -.100, 0)], .011, 4, (1, 1), up=(0, 0, 1))
    rod(m, 'Steel', [(0, -.035, 0), (0, .016, 0)] + [(.021 * cs(t) - .0, .043 + .024 * sn(t), 0) for t in lin(-1.45, 3.3, 7)], .0032, 3, (0, 1), up=(0, 0, 1))
def suit(m, c, L, seed, full, long=False, gold=False):
    """jacket over a shirt with its trousers below, or (long) a belted double-breasted overcoat"""
    n = 24 if full else 20; M_ = f'Costume{c}'; D_ = f'{M_}|.72,.72,.72'; jl = L if long else .72; k = .05
    rows = [(-.048, .195, .010, .048, 0), (-.062, .205, .032, .050, 0), (-.13, .205, .046, .040, 0), (-.28, .195, .047, .012, .03), (-.44, .172 if not long else .160, .042, 0, .05), (-.52, .180 if not long else .172, .044, 0, .06)] + ([(-.70, .205, .048, 0, .10), (-.92, .222, .050, 0, .16), (-jl, .236, .052, 0, .20)] if long else [(-.62, .195, .046, 0, .08), (-jl, .202, .047, 0, .10)])
    R = body(m, M_, rows, n, 5, seed); hanger(m)
    for s in (-1, 1): sleeve(m, M_, s, -.105, .60, .050, .038, 11 if full else 9, 9 if full else 8, seed + s, (D_ if not gold else f'{M_}|.7,.7,.7', 'Linen'), btn='Brass')
    # shirt, tie, lapels, collar
    v = -.40 if not long else -.30; patch(m, 'Linen', R, [[(-.006, v), (.006, v)], [(-.030, -.28), (.030, -.28)], [(-.052, -.13), (0, -.13), (.052, -.13)][::2], [(-.056, -.075), (.056, -.075)], [(-.048, -.055), (.048, -.055)]], .009)
    if not long: patch(m, 'Costume0|.8,.6,.6' if c != 0 else 'Costume2', R, [[(-.004, v + .02), (.004, v + .02)], [(-.020, v * .7), (.020, v * .7)], [(-.013, -.13), (.013, -.13)], [(-.010, -.105), (.010, -.105)]], .014); patch(m, 'Costume0|.8,.6,.6' if c != 0 else 'Costume2', R, [[(-.012, -.112), (.012, -.112)], [(-.018, -.084), (.018, -.084)]], .019)
    for s in (-1, 1):
        o = (lambda r: r) if s > 0 else (lambda r: [(-x, y) for x, y in r][::-1]); wd = .085 if long else .075
        patch(m, D_, R, [o(r) for r in ([(.004, v), (.016, v + .012)], [(.030, v * .62 - .02), (wd + .012, v * .62 + .02)], [(.043, -.17), (wd + .022, -.165)], [(.052, -.13), (wd - .008, -.155)], [(.055, -.075), (wd + .015, -.10)], [(.045, -.045), (.075, -.058)])], .0145)
    a = lin(.35, 2 * pi - .35, 9 if full else 7); m.grid(D_, [[(.062 * sn(b), -.082 + .030 * (1 - abs(b - pi) / pi) * 1.4, -.002 + .040 * cs(b)) for b in a], [(.054 * sn(b), -.034 + .016 * (1 - abs(b - pi) / pi), -.004 + .032 * cs(b)) for b in a]], ang=80)
    bt = 'Brass' if gold or long else 'Costume2|.3,.3,.3'
    for y in ((-.36, -.44, -.52) if not long else (-.36, -.45, -.62, -.72)):
        for x in ((.008,) if not long else (-.05, .05)): dome(m, bt, x, y, surf(R, x, y, .002), .0105, .006, 7 if full else 5, rows=((1, 0), (.75, .8), (0, 1)))
    patch(m, D_, R, [[(-.002 if not long else .072, -jl + .004), (.004 if not long else .078, -jl + .004)], [(-.002 if not long else .072, v - .01), (.004 if not long else .078, v - .01)]], .003)
    for s in (-1, 1): patch(m, D_, R, [[(s * .115 - .045, -.60), (s * .115 + .045, -.60)], [(s * .115 - .045, -.565), (s * .115 + .045, -.565)]], .008)
    if long:
        b = [r for r in R if -.53 < r[:, 1].mean() < -.43]; g = lambda y, k: [((1 - q) * b[0] + q * b[1]) * [k, 1, 1 + (k - 1) * 3] for q in [np.clip((-.44 - y) / .08, 0, 1)]][0][::-1]; m.grid(D_, [g(-.505, 1.0), g(-.505, 1.035), g(-.462, 1.035), g(-.462, 1.0)], True, ang=40); frame(m, 'Brass', 0, -.483, surf(R, 0, -.483, .008), .056, .058, [(0, 0), (.001, .005), (.011, .005), (.012, 0)])
    else:
        patch(m, 'Linen', R, [[(.072, -.232), (.108, -.232)], [(.074, -.205), (.102, -.198)]], .008)
        for s in (-1, 1):                                                                         # trousers
            W_ = [(-jl + .06, .085, .036), (-(jl + L) / 2, .082, .034), (-L + .01, .080, .033), (-L, .078, .031)]; a = np.arange(10) / 10 * 2 * pi; m.grid(D_, [np.stack([s * .090 + w * np.sign(cs(a)) * abs(cs(a)) ** .9, np.full(10, y), -.004 + d * sn(a) * (1 + .3 * (abs(sn(a)) > .9))], 1)[::-1] for y, w, d in W_[::-1]], True, ang=55)
def gown(m, c, L, seed, full):
    n = 45 if full else 35; f = 9 if full else 7; M_ = f'Costume{c}'; hi = f'{M_}|1,1,1'; w = -.40
    top = [(-.050, .165, .010, .040, 0), (-.064, .180, .030, .042, 0), (-.13, .178, .046, .030, 0), (-.22, .172, .052, .008, .02), (-.33, .138, .044, 0, .04), (w, .120, .038, 0, .05)]; ys = lin(w, -L, 7 if full else 5)[1:]; V_ = (ys - w) / (-L - w)
    R = body(m, hi, top + [(y, .125 + .150 * v ** .75, .040 + .022 * v, 0, .10 + .22 * v) for y, v in zip(ys, V_)], n, f, seed); hanger(m)
    G = lambda i, k, dy=0: (R[i] * [k, 1, k] + [0, dy, 0])[::-1]
    # sash with a bow, lace at the hem and the neck
    s_ = 'Gold|1,.92,.62' if c != 3 else 'Costume0'; lo = (R[5] * .72 + R[6] * .28); up = (R[5] * .72 + R[4] * .28); m.grid(s_, [q[::-1] * [1.0 + .05 * (i in (1, 2)), 1, 1 + .12 * (i in (1, 2))] for i, q in enumerate((lo, lo * .9 + up * .1, up * .9 + lo * .1, up))], True, ang=60)
    e = R[-1]; p = R[-2]; q = lambda t, k: ((e * (1 - t) + p * t) * [k, 1, 1 + (k - 1) * 4])[::-1]; hem = .055 / abs(e[0, 1] - p[0, 1]); m.grid('Linen|1,.97,.90', [q(-hem * .35, 1.05), q(hem * .5, 1.055), q(hem, 1.0)], True, ang=80); m.grid(s_, [q(hem * 1.5, 1.016), q(hem * 1.9, 1.016)], True, ang=80)
    nk = [[(x, yy - dd * (1 - (x / .078) ** 2)) for x in (-.078, -.045, 0, .045, .078)] for yy, dd in ((-.150, .045), (-.115, .035), (-.078, .030), (-.057, .012))]; patch(m, 'Linen|1,.97,.90', R, nk, .011, 80)
    if full:
        for x in (-1, 1): patch(m, s_, R, [[(x * (.088 + (-yy - .06) * .04) - .005, yy), (x * (.088 + (-yy - .06) * .04) + .005, yy)] for yy in (-.375, -.33, -.22, -.13, -.066)], .008)
        for y in (-.215, -.25, -.285, -.32): dome(m, 'Brass', 0, y, surf(R, 0, y, .002), .008, .006, 5)
    zf = surf(R, 0, w, .012)
    for s in (-1, 1):                                                                             # bow: two loops, two tails
        loft(m, s_, [[(s * a, w + b * k, zf + d * k2) for b, d in ((-1, 0), (0, .5), (1, 0), (0, -.3))] for a, k, k2 in ((.004, .010, .012), (.034, .024, .022), (.058, .020, .012))], (0, 1), ang=70); m.grid(s_, [[(s * .012 + s * .05 * v - .013, w - .20 * v, surf(R, s * .03, w - .20 * v, .012)), (s * .012 + s * .05 * v + .013, w - .20 * v, surf(R, s * .03, w - .20 * v, .014))] for v in (1, .5, 0)], ang=70)
    # puffed sleeves with a lace edge
    for s in (-1, 1):
        a = np.arange(16) / 16 * 2 * pi; Q = [(.158, -.058, .005), (.172, -.062, .030), (.196, -.080, .052), (.215, -.115, .062), (.228, -.165, .062), (.225, -.205, .046), (.225, -.215, .040)]
        P = [np.stack([s * (x + rr * cs(a) * .62), y + rr * -cs(a) * .35 * (i < 4), rr * sn(a) * (1 + .07 * sn(a * 6 + i))], 1)[::s] for i, (x, y, rr) in enumerate(Q)]; m.grid(hi, P[::-1] if s < 0 else P[::-1], True, ang=80, flip=True); e = P[-1]; c0 = e.mean(0); m.grid('Linen|1,.97,.90', [c0 + (e - c0) * 1.35 + [0, -.045, 0], c0 + (e - c0) * 1.02], True, ang=80, flip=True)
def case(m, x, y, z, s=1, col='1,.92,.85'):
    """leather suitcase lying flat: the handle side faces the door"""
    T_ = f'Trunk|{col}'; dk = 'Trunk|.42,.36,.34'; w, h, d = .15, .08, .2
    with m.at(x, y, z):
        tower(m, T_, [(w - .010, d - .010, -h), (w, d, -h + .010), (w, d, .018)], .022, 2, caps=(0, 0), ang=50); tower(m, dk, [(w - .002, d - .002, .008), (w - .002, d - .002, .034)], .022, 2, caps=(0, 0), ang=50); tower(m, T_, [(w, d, .023), (w, d, h - .012), (w - .012, d - .012, h)], .022, 2, ang=50)
        for q in (-.078, .078):                                                                   # straps go round
            Z = [(d + .003, -h), (d + .003, h - .010), (d - .012, h + .004), (-d + .012, h + .004), (-d - .003, h - .010)]; m.grid(dk, [[(q - .014, b, a), (q + .014, b, a)] for a, b in Z], ang=30)
            frame(m, 'Brass', q, .022, d + .003, .040, .036, [(0, 0), (.001, .005), (.007, .005), (.008, 0)]); bx(m, 'Brass', q, .020, d + .006, .005, .030, .004, 'z')
        for sx in (-1, 1):                                                                        # corner caps and latches
            for sy in (-1, 1): a = [(w - .034, d + .0025), (w - .014, d + .001), (w + .001, d - .014), (w + .0025, d - .034)]; m.grid(dk, [[(sx * p, sy * q, r) for p, r in a][::sx] for q in ((h - .008, h - .044) if sy < 0 else (h - .044, h - .008))], ang=60)
        rod(m, dk, [(-.040, .004, d + .004), (-.036, .004, d + .026), (0, .002, d + .032), (.036, .004, d + .026), (.040, .004, d + .004)], .0075, 5, (0, 0), up=(0, 1, 0)); [bx(m, 'Brass', q, .004, d + .004, .018, .020, .008, 'z') for q in (-.040, .040)]
def hat(m, x, y, z):
    with m.at(x, y, z, rot('y', 25)): m.lathe('Costume2|.8,.8,.8', [(.090, .004), (.150, .012), (.153, .016), (.148, .017), (.090, .010), (.088, .070), (.076, .098), (.040, .092), (0, .088)], 14, 0, 0, 0, ang=60, sx=.82); m.lathe('Costume0|.7,.7,.7', [(.0905, .012), (.0900, .036)], 14, 0, 0, 0, sx=.82)
@shape()
def wardrobe_clothes(m, lite=0):
    for i, (x, l) in enumerate(((-.58, 1.16), (-.50, .95), (-.42, 1.24), (-.33, 1.02), (.36, 1.2), (.45, .9), (.54, 1.1))):
        c = (i * 3 + 1) % 7; full = i in (3, 4)
        with m.at(x, 1.895, 0, rot('y', (90 if x < 0 else -90) + (0, 3, -3, 5, -4, 3, -2)[i]) @ np.diag([.945, 1, 1])): gown(m, c, l + .035, i + 20, full) if i % 3 == 0 else suit(m, c, l + .035, i + 20, full, long=c in (6, 0), gold=c == 4)
    case(m, -.47, .25, .02); case(m, .47, .25, .04, col='.85,.66,.55'); hat(m, -.47, .335, -.01)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, mid, kw = S[n]
        for lite in (0, 1) if mid else (0,):
            m = Closet(n); f(m, lite); p = os.path.join(ROOT, DIR, n + '_mid' * lite + '.glb'); tri, size = m.save(p, **kw); print(f'{n + "_mid" * lite:20s}{tri:6d} tris {os.path.getsize(p) / 1000:4.0f} KB {size}', flush=True)
            if not lite: I['categories'][DIR]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
