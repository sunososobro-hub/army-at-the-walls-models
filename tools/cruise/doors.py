"""Cabin door, balcony door, lift doors, balcony railing (+ light copy) and balcony screen (#173).
python3 tools/cruise/doors.py [name ...]
Same origin, outer size, node names, pivots and materials as the first set in shapes.py / ship.py. The doors open towards -z, so the stop bead is on the +z side."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from parlour import *
S = {}; FIT = 'fittings'
def shape(mid=False, **kw):
    def d(f): S[f.__name__] = (f, mid, kw); return f
    return d
# clean part of the two blotchy maps: u from, u to, v from, v to (v up); every piece is laid inside it, so no stain repeats
CLEAN = {'Brass': (.50, .86, .59, .89), 'Cream': (.19, .69, .37, .77)}
class Fit(Model):
    def quads(s, mat, P, UV, ang=40):
        if mat in CLEAN and len(UV):
            u0, u1, v0, v1 = CLEAN[mat]; UV = A(UV); lo = UV.reshape(-1, 2).min(0); e = np.maximum(UV.reshape(-1, 2).max(0) - lo, 1e-6); room = A([u1 - u0, v1 - v0]); k = np.minimum(1, room / e); UV = (UV - lo) * k + [u0, v0] + s.rng.random(2) * (room - e * k)
        super().quads(mat, P, UV, ang)
    def bake(s, plain=False, **kw):
        out = super().bake(**kw)
        if plain:                                                                         # thin round bars shade themselves in the ray test; darken only the foot
            for n in out.values():
                if 'Brass' in n: U, i, ao = n['Brass']; n['Brass'] = (U, i, .70 + .30 * np.clip((U[:, 1] - .05) / .13, 0, 1))
        return out
def mirrored(m, f):
    """f builds the +x half; the other half is its mirror image"""
    t = Fit(m.name); f(t); R, o = m.M[-1]
    for mat, L in t.parts['body'].items():
        for P, U, a in L: m.tris(mat, (P * [-1, 1, 1])[:, ::-1], U[:, ::-1], a)
def sweep(m, mat, prof, path, ang=30, k=None):
    """closed moulding section [(outwards, z)] carried round an opening: path(o) gives the line `o` outside its edge, starting up the left side"""
    p = A(prof); c = np.concatenate([p, p[:1]]); area = (c[:-1, 0] * c[1:, 1] - c[1:, 0] * c[:-1, 1]).sum(); L = A([[(x, y, z) for x, y in path(o)] for o, z in c])
    Q = np.stack([L[:-1, :-1], L[:-1, 1:], L[1:, 1:], L[1:, :-1]], 2); n = np.cross(Q[:, 0, 2] - Q[:, 0, 0], Q[:, 0, 3] - Q[:, 0, 1]); d = np.diff(c, axis=0) * np.sign(area); want = np.stack([-d[:, 1], 0 * d[:, 0], -d[:, 0]], 1)
    Q = Q.reshape(-1, 4, 3); put(m, mat, Q if (n * want).sum() > 0 else Q[:, ::-1], 'long', k, ang)
def stack(m, mat, prof, x=0, z=0, caps=(0, 1), grain=None, ang=30, k=None): loft(m, mat, [[(x + a * w, y, z + b * d) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))] for w, d, y in prof], caps, ang=ang, grain=grain, k=k)
def flat(m, mat, x0, x1, y0, y1, z, grain='y', k=None): put(m, mat, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]], grain, k)
def plate(m, mat, x, y, z, w, h, d, b=.003, k=None): loft(m, mat, [[(x + a * (w / 2 - i), y + c * (h / 2 - i), z + q) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i, q in ((0, 0), (0, d - b * .6), (b, d))], (0, 1), out=(0, 0, 1), ang=20, k=k)
def both(m):
    for a in (0, 180):
        with m.at(r=rot('y', a)): yield a == 0

# ---------- doors
W, H = .92, 2.28
def door_frame(m):
    path = lambda o: [(-(W / 2 + o), 0), (-(W / 2 + o), H + o), (W / 2 + o, H + o), (W / 2 + o, 0)]
    sweep(m, 'Mahogany', [(0, -.1), (0, .028), (-.013, .028), (-.013, .092), (.004, .096), (.004, .106), (.014, .113), (.026, .110), (.032, .101), (.07, .103), (.077, .113), (.092, .119), (.106, .113), (.11, .1), (.11, -.1), (.106, -.113), (.092, -.119), (.077, -.113), (.07, -.103), (.032, -.101), (.026, -.110), (.014, -.113), (.004, -.106)], path)
    for s in (-1, 1): stack(m, 'Mahogany', [(.0655, .126, 0), (.0655, .126, .185), (.061, .1215, .205), (.0565, .117, .212), (.0565, .117, .222)], s * .5275)
    stack(m, 'Mahogany', [(.572, .108, 2.372), (.576, .116, 2.384), (.576, .118, 2.391), (.584, .122, 2.399), (.597, .131, 2.408), (.6, .135, 2.413), (.6, .135, 2.424), (.592, .127, 2.428)], grain='x')
    loft(m, 'Brass', [[(x, y, z) for z, y in ((.1, 0), (.092, .010), (.05, .016), (.03, .012), (.01, .016), (-.01, .012), (-.03, .016), (-.05, .012), (-.092, .010), (-.1, 0))] for x in (-.4605, .4605)], (0, 0), False, out=(0, 1, 0), ang=20)
def lever(m, x, y):
    """long plate with stepped ends, a lever that swells and turns back at the tip, and a keyhole; faces +z, the lever points to +x or -x by its side"""
    s = 1 if x < 0 else -1; z = .021
    loft(m, 'Brass', [[(x + a * (.0235 - i), y + b * (.112 - i) , z + d) for a, b in ((-.55, -1), (.55, -1), (1, -.88), (1, .88), (.55, 1), (-.55, 1), (-1, .88), (-1, -.88))] for i, d in ((0, 0), (0, .004), (.003, .007), (.006, .007), (.008, .0055))], (0, 1), out=(0, 0, 1), ang=25)
    dome(m, 'Brass', x, y + .035, z + .005, .0175, .012, 12, rows=((1, 0), (.92, .5), (.6, .8), (.55, 1)))
    rod(m, 'Brass', [(x, y + .035, z + .012), (x, y + .035, .058), (x + s * .012, y + .036, .0675), (x + s * .04, y + .038, .067), (x + s * .08, y + .035, .066), (x + s * .108, y + .031, .0645), (x + s * .121, y + .03, .058), (x + s * .122, y + .03, .05)], [.0095, .0085, .0095, .0095, .0115, .0095, .0085, .005], 8, up=(0, 1, 0), sq=(1, .8))
    for q in (-.094, .094): dome(m, 'Brass', x, y + q, z + .005, .0045, .003, 6)
    a = lin(pi * -.32, pi * 1.32, 8); K = [(x + .006 * cs(t), y - .035 + .006 * sn(t), z + .0062) for t in a] + [(x - .0045, y - .055, z + .0062), (x + .0045, y - .055, z + .0062)]; c = (x, y - .038, z + .0062); put(m, 'Black', [[K[i], K[(i + 1) % 10], c, c] for i in range(10)])
def hinges(m):
    for y in (.3, 1.15, 2.0):
        m.lathe('Brass', [(0, -.066), (.006, -.062), (.0045, -.054), (.009, -.05), (.009, -.018), (.0078, -.017), (.0078, -.015), (.009, -.014), (.009, .014), (.0078, .015), (.0078, .017), (.009, .018), (.009, .05), (.0045, .054), (.006, .062), (0, .066)], 8, W / 2, y, -.022)
def edges(m, x, y0, y1, z):
    for a, b, c, d in (((-x, y0), (-x, y1), 0, 0), ((x, y1), (x, y0), 0, 0), ((-x, y1), (x, y1), 0, 0), ((x, y0), (-x, y0), 0, 0)): put(m, 'Mahogany', [[(*a, -z), (*a, z), (*b, z), (*b, -z)]], 'y' if a[0] == b[0] else 'x')
MOULD = [(0, 0), (.001, .008), (.008, .0135), (.018, .0125), (.024, .006), (.030, .004), (.036, -.010)]     # stands proud of the frame, then drops into the panel
RAISE = [(.052, -.010), (.054, -.006), (.105, .0035), (.107, .0055)]                                         # flat margin, small step, broad bevel, field
@shape()
def cabin_door(m, lite):
    door_frame(m); z = .021; x = W / 2 - .004; w = .32; y0, y1, y2, y3 = .30, .82, 1.0, 2.05; R = 1.05; yc = lambda: y3 - (R * R - w * w) ** .5
    def outline(i, arch):
        if not arch: return [(-(w - i), y0 + i), (w - i, y0 + i), (w - i, y1 - i), (-(w - i), y1 - i)]
        e = w - i; q = (R - i); t = lin(e, -e, 9); return [(-e, y2 + i), (e, y2 + i)] + [(a, yc() + (q * q - a * a) ** .5) for a in t]
    with m.part('leaf', (W / 2, 0, 0)):
        edges(m, x, .012, H - .001, z)
        for front in both(m):
            for s in (-1, 1): flat(m, 'Mahogany', *sorted((s * x, s * w)), .012, H - .001, z)
            for a, b in ((.012, y0), (y1, y2)): flat(m, 'Mahogany', -w, w, a, b, z, 'x')
            t = lin(-w, w, 9); g = [yc() + (R * R - a * a) ** .5 for a in t]; put(m, 'Mahogany', [[(t[i], g[i], z), (t[i + 1], g[i + 1], z), (t[i + 1], H - .001, z), (t[i], H - .001, z)] for i in range(8)], 'x')
            for arch in (0, 1):
                L = lambda i, d: [(a, b, z + d) for a, b in outline(i, arch)]; loft(m, 'Mahogany', [L(*q) for q in MOULD], (0, 0), out=(0, 0, 1), ang=34); loft(m, 'Mahogany', [L(*q) for q in MOULD[-1:] + RAISE], (0, 0), out=(0, 0, 1), ang=20, grain='y')
                r = L(*RAISE[-1]); put(m, 'Mahogany', [[r[0], r[1], r[2], r[3]]] if not arch else [[r[0], r[1], r[2], r[10]]] + [[r[2 + i], r[3 + i], r[9 - i], r[10 - i]] for i in range(4)], 'y')
            plate(m, 'Brass', 0, .142, z, W - .06, .215, .0035)
            for a in (-.41, -.205, 0, .205, .41):
                for b in (.05, .234): dome(m, 'Brass', a, b, z + .003, .0055, .003, 6)
            lever(m, (-1 if front else 1) * (W / 2 - .078), 1.015)
        hinges(m)
@shape()
def balcony_door(m, lite):
    door_frame(m); z = .021; x = W / 2 - .004; w = .336; L = ((.25, 1.055), (1.205, 2.13))
    with m.part('leaf', (W / 2, 0, 0)):
        edges(m, x, .012, H - .001, z)
        for front in both(m):
            for s in (-1, 1): flat(m, 'Mahogany', *sorted((s * x, s * w)), .012, H - .001, z)
            for a, b in ((.012, L[0][0]), (L[0][1], L[1][0]), (L[1][1], H - .001)): flat(m, 'Mahogany', -w, w, a, b, z, 'x')
            for a, b in L:
                c, h = (a + b) / 2, b - a; frame(m, 'Mahogany', 0, c, z, w * 2, h, [(0, 0), (.001, .007), (.008, .010), (.016, .007), (.021, -.001)]); frame(m, 'Brass', 0, c, z, w * 2, h, [(.021, -.001), (.024, .0015), (.029, .001), (.032, -.004), (.032, -.0175)]); flat(m, 'Glass', -w + .03, w - .03, a + .03, b - .03, .0035)
            # brass shoes on the four corners, a push rail across the middle
            for s in (-1, 1):
                for y in (.082, 2.212):
                    plate(m, 'Brass', s * .395, y, z, .1, .1, .0035); [dome(m, 'Brass', s * .395 + a * .034, y + b * .034, z + .003, .0055, .003, 6) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            lever(m, (-1 if front else 1) * (W / 2 - .062), 1.105)
        sec = [(.0115, -.005), (.0115, .005), (.0085, .008), (.0045, .0165), (-.0045, .0165), (-.0085, .008), (-.0115, .005), (-.0115, -.005), (-.0085, -.008), (-.0045, -.0165), (.0045, -.0165), (.0085, -.008)]
        for a, b in L: c = (a + b) / 2; loft(m, 'Mahogany', [[(u, y, v) for u, v in sec] for y in (a + .02, b - .02)], (0, 0), grain='y'); loft(m, 'Mahogany', [[(q, c + u, v) for u, v in sec] for q in (-w + .02, w - .02)], (0, 0), grain='x')
        hinges(m)

# ---------- lift: a fluted deco front, floor dial over the doors, a sunrise across both leaves
@shape(floor=False)
def elevator_door(m, lite):
    def half(t):
        # pilaster: plinth, shaft, stepped head; three brass reeds, the middle one longest
        X = .7; box4 = lambda w, zf, y: (w, (zf + .01) / 2, y)
        for prof in ([(.1, .124, 0), (.1, .124, .22), (.094, .116, .25), (.094, .11, .262)], [(.094, .104, .262), (.094, .104, 2.72)], [(.094, .11, 2.72), (.1, .118, 2.735), (.1, .124, 2.75), (.1, .124, 2.80), (.096, .112, 2.815), (.096, .106, 2.83)]):
            loft(t, 'Mahogany', [[(X + a * w, y, b) for a, b in ((-1, -.01), (-1, zf), (1, zf), (1, -.01))] for w, zf, y in prof], (0, 0), False, out=None, ang=30, grain='y')
        flat(t, 'Mahogany', .604, .796, 2.83, 3.27, .106); put(t, 'Mahogany', [[(.796, 2.83, .106), (.796, 2.83, -.01), (.796, 3.27, -.01), (.796, 3.27, .106)]])
        for i, (a, b) in enumerate(((.42, 2.36), (.34, 2.58), (.42, 2.36))): rod(t, 'Brass', [(X + (i - 1) * .042, y, .106) for y in (a, a + .012, b - .012, b)], [.004, .0145, .0145, .004], 8, (0, 0), grain='y', turn=pi / 8)
        for i, y in enumerate((2.90, 2.94, 2.98)): plate(t, 'Brass', X, y, .106, .13 - .036 * i, .016, .012)
        flat(t, 'Mahogany', .58, .612, 0, 2.5, .002)                                      # closes the slit beside the leaf
    half(m); mirrored(m, half)
    # head: field, dial, cornice
    F = .092; flat(m, 'Mahogany', -.61, .61, 2.482, 3.27, F, 'x'); put(m, 'Mahogany', [[(-.61, 2.482, -.01), (.61, 2.482, -.01), (.61, 2.482, F), (-.61, 2.482, F)]], 'x')
    loft(m, 'Mahogany', [[(-.8, y, -.01), (-.8, y, z), (.8, y, z), (.8, y, -.01)] for z, y in ((.106, 3.262), (.118, 3.27), (.118, 3.30), (.126, 3.31), (.126, 3.34), (.138, 3.355), (.138, 3.4))], (0, 0), False, ang=30, grain='x'); put(m, 'Mahogany', [[(-.8, 3.4, .138), (.8, 3.4, .138), (.8, 3.4, -.01), (-.8, 3.4, -.01)]], 'x')
    loft(m, 'Brass', [[(x, y, z) for y, z in ((2.482, F), (2.482, .112), (2.492, .118), (2.522, .118), (2.532, .110), (2.545, .110), (2.55, F))] for x in (-.606, .606)], (0, 0), False, out=(0, 0, 1), ang=30)
    cy = 2.60; n = 24; T = lin(0, pi, n + 1); at = lambda r, a, z: (r * cs(a), cy + r * sn(a), z)
    loft(m, 'Brass', [[at(r, a, F + z) for a in T] for r, z in ((.365, 0), (.365, .014), (.372, .018), (.40, .018), (.404, .024), (.424, .024), (.430, .016), (.430, 0))], (0, 0), False, out=(0, 0, 1), ang=30)
    k = 9; a = lin(0, pi, k * 2 + 1)                                                    # folded rays of the dial: every wedge is a ridge
    ridge = [[at(r, t, F + .002 + (.016 if i % 2 else 0) * (.45 + .55 * (r > .2))) for i, t in enumerate(a)] for r in (.09, .366)]
    for i in range(k * 2): put(m, 'Mahogany', [[ridge[0][i + 1], ridge[0][i], ridge[1][i], ridge[1][i + 1]]], ang=10)
    loft(m, 'Brass', [[at(r, t, F + z) for t in lin(0, pi, 13)] for r, z in ((.1, 0), (.1, .02), (.09, .026), (.05, .026))], (0, 0), False, out=(0, 0, 1), ang=30); put(m, 'Brass', [[at(.05, u, F + .026), at(.05, v, F + .026), (0, cy, F + .026), (0, cy, F + .026)] for u, v in zip(lin(0, pi, 13)[:-1], lin(0, pi, 13)[1:])])
    loft(m, 'Brass', [[(x, y, z) for y, z in ((cy - .022, F), (cy - .022, F + .022), (cy, F + .026), (cy + .004, F))] for x in (-.44, .44)], (1, 1), False, out=(0, 0, 1), ang=30)
    for t in np.radians([22, 67, 112, 158]): dome(m, 'Brass', .386 * cs(t), cy + .386 * sn(t), F + .017, .0135, .010, 8)
    t = np.radians(67); d, q = A([cs(t), sn(t), 0]), A([-sn(t), cs(t), 0]); o = A([0, cy, F + .034]); N = [o - d * .05 - q * .010, o - d * .05 + q * .010, o + d * .24 + q * .012, o + d * .335, o + d * .24 - q * .012]; tip = o + d * .24 + A([0, 0, .010]); bk = o - d * .05 + A([0, 0, .010]); put(m, 'Brass', [[N[0], N[4], tip, bk], [N[1], bk, tip, N[2]], [N[4], N[3], tip, tip], [N[2], tip, N[3], N[3]]]); dome(m, 'Brass', 0, cy, F + .026, .03, .022, 12)
    def leaf(t):
        a, b, top = .005, .595, 2.48; z = .034; put(t, 'Brass', [[(a, 0, 0), (a, 0, z), (a, top, z), (a, top, 0)], [(b, 0, z), (b, 0, 0), (b, top, 0), (b, top, z)]]); flat(t, 'Brass', a, b, 0, .06, z); flat(t, 'Brass', a, b, 2.42, top, z); flat(t, 'Brass', a, .035, .06, 2.42, z); flat(t, 'Brass', .565, b, .06, 2.42, z)
        put(t, 'Brass', [[(a, top, 0), (a, top, z), (b, top, z), (b, top, 0)]])
        ST = [(0, 0), (.001, .010), (.008, .015), (.020, .015), (.026, .010), (.028, .001)]; frame(t, 'Mahogany', .3, 1.7, z, .53, 1.44, ST); frame(t, 'Mahogany', .3, .47, z, .53, .82, ST)
        flat(t, 'Brass', .035, .565, .88, .98, z); loft(t, 'Brass', [[(x, y, z + q) for y, q in ((.895, 0), (.895, .008), (.905, .012), (.915, .008), (.92, .008), (.93, .012), (.94, .008), (.945, .008), (.955, .012), (.965, .008), (.965, 0))] for x in (.035, .565)], (0, 0), False, out=(0, 0, 1), ang=50)
        # sunrise: rays from the middle of the closed doors
        x0, x1, y0, y1 = .063, .537, 1.008, 2.392; c = (0, 1.008); tc = np.arctan2(y1 - c[1], x1); ta = np.arctan2(y1 - c[1], x0); e = np.r_[lin(0, tc, 7), lin(tc, ta, 5)[1:]]
        B = lambda u: (x1, c[1] + x1 * np.tan(u)) if u <= tc + 1e-9 else ((y1 - c[1]) / np.tan(u), y1); r = .19
        def I(u):
            p = (r * cs(u), c[1] + r * sn(u)); return p if p[0] >= x0 else (x0, c[1] + x0 * np.tan(u))
        for i, (u, v) in enumerate(zip(e[:-1], e[1:])):
            w = (u + v) / 2; P = [(*I(u), z + .001), (*B(u), z + .001), (*B(w), z + .0125), (*I(w), z + .006), (*B(v), z + .001), (*I(v), z + .001)]; put(t, 'Mahogany' if i % 2 else 'Brass', [[P[0], P[1], P[2], P[3]], [P[3], P[2], P[4], P[5]]], 'y', ang=8)
        ts = lin(0, np.arccos(x0 / r), 7); ring = lambda q, d: [(max(q * cs(s), x0), c[1] + min(q * sn(s), (q * q - x0 * x0) ** .5), z + d) for s in ts]
        R = [ring(r, 0), ring(r, .012), ring(r - .008, .016), ring(r - .03, .016), ring(r - .036, .010)]; loft(t, 'Brass', R, (0, 0), False, out=(0, 0, 1), ang=30); L = R[-1]; put(t, 'Brass', [[L[i], L[i + 1], (x0, c[1], z + .010), (x0, c[1], z + .010)] for i in range(6)])
        # lower field: upright brass flutes
        g = lin(.063, .537, 25); put(t, 'Brass', [[(g[i], .088, z + [.001, .010][i % 2]), (g[i + 1], .088, z + [.010, .001][i % 2]), (g[i + 1], .852, z + [.010, .001][i % 2]), (g[i], .852, z + [.001, .010][i % 2])] for i in range(24)], ang=20)
    for s in (1, -1):
        with m.part('leaf_R' if s > 0 else 'leaf_L', (s * .6, 0, 0)): leaf(m) if s > 0 else mirrored(m, leaf)

# ---------- balcony
@shape(mid=True, plain=True)
def balcony_railing(m, lite):
    X = .8; j = (lambda P, near: P if not lite else near)
    cap = [(-.026, 1.026), (.026, 1.026), (.030, 1.040), (.0405, 1.052), (.042, 1.068), (.037, 1.086), (.022, 1.100), (0, 1.104)]; cap += [(-a, b) for a, b in cap[2:7][::-1]]
    if lite: cap = [(-.026, 1.026), (.026, 1.026), (.042, 1.058), (.036, 1.088), (.014, 1.104), (-.014, 1.104), (-.036, 1.088), (-.042, 1.058)]
    loft(m, 'Mahogany', [[(x, y, -z) for z, y in cap] for x in (-X, X)], (1, 1), grain='x', ang=62 if lite else 42)
    sill = [(-.08, 0), (.08, 0), (.08, .036), (.068, .05), (-.068, .05), (-.08, .036)]; loft(m, 'Wood', [[(x, y, -z) for z, y in (sill[1:] + sill[:1])] for x in (-X, X)], (1, 1), grain='y', ang=30)
    n = 6 if lite else 10; ys = (.17, .92)
    for y in ys: rod(m, 'Brass', [(-X, y, 0), (X, y, 0)], .0165, n, (0, 0) if lite else (1, 1), up=(0, 1, 0), grain='x')
    P = [(.055, .05), (.052, .066), (.025, .092), (.024, .885), (.037, .92), (.024, .955), (.034, 1.03)] if lite else [(0, .05), (.055, .05), (.055, .060), (.048, .067), (.031, .072), (.024, .10), (.024, .138), (.030, .144), (.038, .158), (.038, .182), (.030, .196), (.024, .202), (.024, .888), (.030, .894), (.038, .908), (.038, .932), (.030, .946), (.024, .952), (.024, .99), (.040, 1.02), (.042, 1.035)]
    for x in (-X + .06, 0, X - .06): loft(m, 'Brass', [[(x + r * sn(a), y, r * cs(a)) for a in np.arange(6 if lite else 14) / (6 if lite else 14) * 2 * pi] for r, y in P], (0, 0), ang=70 if lite else 42, grain='y')
    b = [(.0085, .182), (.0115, .54), (.0085, .908)] if lite else [(.013, .182), (.0135, .196), (.0085, .204), (.0078, .49), (.0135, .51), (.017, .545), (.0135, .58), (.0078, .60), (.0085, .886), (.0135, .894), (.013, .908)]
    b = [(.0095, .18), (.0095, .91)] if lite else b
    for x in np.r_[lin(-.64, -.1, 5), lin(.1, .64, 5)]: q = 4 if lite else 6; loft(m, 'Brass', [[(x + r * sn(a), y, r * cs(a)) for a in np.arange(q) / q * 2 * pi] for r, y in b], (0, 0), ang=95 if lite else 65, grain='y')
@shape()
def balcony_divider(m, lite):
    X = .70
    for s in (-1, 1):
        x = s * X; stack(m, 'Cream', [(.05, .05, .02), (.05, .05, 1.775)], x, caps=(0, 0)); stack(m, 'Brass', [(.09, .08, 0), (.09, .08, .013), (.082, .072, .019), (.056, .056, .024), (.056, .056, .15), (.052, .052, .156), (.05, .05, .156)], x, caps=(0, 0))
        stack(m, 'Mahogany', [(.05, .05, 1.765), (.058, .058, 1.772), (.058, .058, 1.784), (.07, .07, 1.800), (.07, .07, 1.822), (.062, .062, 1.832), (0.001, .001, 1.855)], x, caps=(0, 0), grain='x')
        for front in both(m): [dome(m, 'Brass', (x if front else -x) + a, y, .056, .006, .004, 6) for a in (-.032, .032) for y in (.05, .128)]
    sec = [(1.722, -.028), (1.722, .028), (1.732, .040), (1.752, .046), (1.772, .040), (1.784, .022), (1.788, 0), (1.784, -.022), (1.772, -.040), (1.752, -.046), (1.732, -.040)]; loft(m, 'Mahogany', [[(x, y, z) for y, z in sec] for x in (-.652, .652)], (0, 0), grain='x', ang=40)
    e = .65; w = .565; z = .03; low = (.20, 1.27); up = (1.36, 1.62); put(m, 'Cream', [[(-e, .075, -z), (e, .075, -z), (e, .075, z), (-e, .075, z)]])
    for front in both(m):
        for s in (-1, 1): flat(m, 'Cream', *sorted((s * e, s * w)), .075, 1.73, z)
        for a, b in ((.075, low[0]), (low[1], up[0]), (up[1], 1.73)): flat(m, 'Cream', -w, w, a, b, z, 'x')
        BEAD = [(0, 0), (.001, .005), (.007, .008), (.014, .004), (.018, -.012)]
        c = (low[0] + low[1]) / 2; frame(m, 'Cream', 0, c, z, w * 2, low[1] - low[0], BEAD); q = w - .018; n = 11; g = lin(-q, q, n + 1); Q = []                # tongue-and-groove boards with a V at every joint
        for i in range(n):
            a, b = g[i] + (.006 if i else 0), g[i + 1] - (.006 if i < n - 1 else 0); L = [(a, .018), (b, .018)] + ([(g[i + 1], .009), (g[i + 1] + .006, .018)] if i < n - 1 else []); Q = [[(x0, low[0] + .018, d0), (x1, low[0] + .018, d1), (x1, low[1] - .018, d1), (x0, low[1] - .018, d0)] for (x0, d0), (x1, d1) in zip(L, L[1:])]; put(m, 'Cream', Q, 'y', ang=15)
        for i in (-1, 0, 1):                                                              # three raised panels above, muntins between
            p = (w * 2 - .16) / 3; x = i * (p + .08); h = up[1] - up[0]; frame(m, 'Cream', x, sum(up) / 2, z, p, h, BEAD + [(.03, -.012), (.032, -.008), (.066, -.001)], 'Cream')
        for s in (-1, 1): flat(m, 'Cream', *sorted((s * (p / 2), s * (p / 2 + .08))), *up, z)
        for s in (-1, 1):                                                                 # brass corner irons, one screw at each end and one in the angle
            for y, t in ((.137, 1), (1.675, -1)):
                x = s * .607; L = [(-.0165, -.0165), (.0165 + .095, -.0165), (.0165 + .095, .0165), (.0165, .0165), (.0165, .0165 + .095), (-.0165, .0165 + .095)]; R = lambda k, d: [(x - s * (a - np.sign(a) * k), y + t * (b - np.sign(b) * k), z + d) for a, b in L]
                r = R(.002, .005); o = [R(0, 0), R(0, .0035), r]; loft(m, 'Brass', o, (0, 0), out=(0, 0, 1), ang=20)
                for f in ([r[0], r[1], r[2], r[3]], [r[0], r[3], r[4], r[5]]): put(m, 'Brass', [f if s * t < 0 else f[::-1]])
                for a, b in ((0, 0), (.09, 0), (0, .09)): dome(m, 'Brass', x - s * a, y + t * b, z + .0045, .006, .0035, 6)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, mid, kw = S[n]
        for lite in ((0, 1) if mid else (0,)):
            m = Fit(n); f(m, lite); p = os.path.join(ROOT, FIT, n + '_mid' * lite + '.glb'); tri, size = m.save(p, **kw); print(f'{n + "_mid" * lite:20s}{tri:6d} tris {os.path.getsize(p) // 1024:4d} KB {size}', flush=True)
            if not lite: I['categories'][FIT]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
