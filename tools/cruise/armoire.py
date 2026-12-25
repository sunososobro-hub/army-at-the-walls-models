"""Wardrobe and bed skirt (+ light copy) of the cabins (#227).
python3 tools/cruise/armoire.py [name ...]
Same origin, outer size, node names, pivots and material names as the first set in shapes.py; `Name|r,g,b` paints with vertex colour, see service.py.
The game turns door_L / door_R by 1.95 rad, hangs wardrobe_clothes on the rail (y 1.95) and seats a person in the middle: |x| < .28, z > -.22, y < 1.3 stay free.
It folds cloth_L / cloth_R upwards from y = .35, so every row of the skirt has one height."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from closet import *; from hiding import pleats
S.clear(); IN = M + '|.80,.74,.72'

class Armoire(Closet):
    def bake(s, **kw):
        out = super().bake(**kw); q = iter(s.rgb); L = []
        for mats in out.values():
            for b in mats: c = next(q); L.append(.45 + .55 * c if b == 'Cream' else c)              # a field has few corners: a dark one must not smudge all of it
        s.rgb = L; return out

# ---------- joinery
def cream(m, x, y, z, w, h, edge=.05):
    """painted field facing +z: an outer ring that takes the shade of the moulding, then the flat; uv stays in the part of cream_c without stains"""
    X = [-w / 2, -w / 2 + edge, w / 2 - edge, w / 2]; Y = [-h / 2, -h / 2 + edge, h / 2 - edge, h / 2]; k = .30 / max(w, h)
    m.grid('Cream|1,.985,.95', [[(x + a, y + b, z) for a in X] for b in Y], uv=A([[(.45 + a * k, .57 + b * k) for a in X] for b in Y]))
def notch(w, h, r, n=5):
    """rectangle with a quarter circle bitten out of each corner, counter-clockwise"""
    P = []
    for sx, sy, t0 in ((-1, -1, pi / 2), (1, -1, pi), (1, 1, 3 * pi / 2), (-1, 1, 0)): P += [(sx * w / 2 + r * cs(t0 - t), sy * h / 2 + r * sn(t0 - t)) for t in lin(0, pi / 2, n)]
    return P
def line(m, x, y, z, w, h, r=.045, t=.0055):
    """brass stringing let into the paint"""
    a, b = notch(w, h, r), notch(w - 2 * t, h - 2 * t, r); f = lambda P: [(x + p, y + q, z) for p, q in P]; loft(m, 'Brass', [f(a), f(b)], (0, 0), out=(0, 0, 1), k=.5)
def leaf(m, x, y, z, a, l, w, up=.004):
    c, s = cs(a), sn(a); p = lambda u, v, q: (x + u * c - v * s, y + u * s + v * c, z + q); tip, b0, l_, r_, top = p(l, 0, 0), p(0, 0, 0), p(l * .45, w, 0), p(l * .45, -w, 0), p(l * .45, 0, up)
    m.tris('Brass', [(b0, r_, top), (r_, tip, top), (tip, l_, top), (l_, b0, top)], np.full((4, 3, 2), .3) + A([(0, 0), (.02, 0), (.01, .02)]), 20)
def wreath(m, x, y, z, R, n=9):
    """laurel wreath, tied at the bottom, open at the top"""
    for s in (-1, 1):
        for i in range(n): t = -pi / 2 + s * (.16 + i * (pi - .42) / (n - 1)); [leaf(m, x + R * cs(t), y + R * sn(t), z, t + s * (pi / 2 - o), R * .50, R * .115) for o in ((.55, -.55) if i < n - 1 else (.1,))]
        for a, l in ((-.45, .62), (-1.05, .80)): leaf(m, x, y - R, z, -pi / 2 + s * (pi / 2 + a), R * l, R * .10)
    dome(m, 'Brass', x, y - R, z, R * .16, .007, 7, rows=((1, 0), (.7, .8), (0, 1)), ang=60)
def panelled(m, x, y, z, w, h, seen=None):
    """opening with an ogee moulding round it; cream field inside unless told otherwise"""
    frame(m, M, x, y, z, w, h, [(0, 0), (.003, .008), (.011, .010), (.019, .003), (.024, -.006)]); g = .024
    frame(m, 'Brass', x, y, z - .006, w - 2 * g, h - 2 * g, [(0, .0045), (.004, .0045), (.0055, 0)]); g += .0055
    if seen is None: cream(m, x, y, z - .006, w - 2 * g, h - 2 * g, min(.05, h * .16))

# ---------- wardrobe
def apron(m, w, z, y1, n, foot=.13, up=.062):
    """front board of the plinth, cut out between two bracket feet; faces +z"""
    X = lin(-w / 2, w / 2, n); q = np.clip((w / 2 - np.abs(X) - foot) / .10, 0, 1); lo = up * (q * q * (3 - 2 * q)); c = np.abs(X); lo = lo - .018 * np.exp(-(c / .045) ** 2) * (w > 1)
    m.grid(M, [[(x, l, z) for x, l in zip(X, lo)], [(x, y1, z) for x in X]], ang=20, uv=A([[(l / .7, x / .7) for x, l in zip(X, lo)], [(y1 / .7, x / .7) for x in X]]))
    m.grid(M + '|.6,.6,.6', [[(x, l, z - .03) for x, l in zip(X, lo)], [(x, l, z) for x, l in zip(X, lo)]], ang=30)
def tie(m, x, y, z, c, L, r):
    """necktie doubled over a rail, hangs in front of z"""
    C = f'Linen|{c}'; d = f'Linen|{",".join(f"{float(v) * .55:.2f}" for v in c.split(","))}'
    for w0, w1, l, o in ((.013, .021, L * .86, .004), (.012, .034, L, .011)):
        Y = [y + .010, y - l * .5, y - l + .035]; W = [w0, (w0 + w1) * .48, w1]; sw = r.uniform(-.006, .006)
        P = [[(x + sw * i - a, q, z + o), (x + sw * i, q, z + o + .004), (x + sw * i + a, q, z + o)] for i, (q, a) in enumerate(zip(Y, W))]; P.append([(x + sw * 3 - .001, y - l, z + o)] * 3); m.grid(C, P[::-1], ang=70)
        if o > .01:
            for t in (.40, .55, .70, .85): a = np.interp(t, [0, .5, .93], W) * .96; q = y - l * t; e = z + o + .0052; x_ = x + sw * 2 * t; m.quads(d, [[(x_ - a, q - .010, e - .004), (x_ + a, q + .010, e - .004), (x_ + a, q + .018, e - .004 ), (x_ - a, q - .002, e - .004)]], [[(0, 0), (.1, 0), (.1, .02), (0, .02)]])
@shape()
def wardrobe(m, lite=0):
    zp = .325; w = .645; zf = zp + .0175; zb = zp - .0175
    # carcase: ends with two fielded panels, plank back, floor, ceiling
    for s in (-1, 1):
        bx(m, M, s * .700, 1.115, -.015, .040, 1.90, .65, 'yYzZ' + ('X' if s < 0 else 'x'), 'y'); bx(m, IN, s * .682, 1.115, -.015, .004, 1.90, .65, 'yYzZ' + ('x' if s < 0 else 'X'), 'y')
        with turn(m, s * .720, 0, -.030, 90 * s):
            for y, h in ((.60, .74), (1.52, .94)): frame(m, M, 0, y, 0, .50, h, [(0, 0), (.004, .010), (.018, .011), (.028, .002), (.060, .009)], M)
        with m.at(s * .6865, 0, .270):                                                                 # fluted pilaster, as on the bookcase
            a = .073; loft(m, M, [[(-a / 2, y, -.02)] + [(p * a, y, q) for p, q in zip((-.5, -.36, -.22, -.08, .08, .22, .36, .5), (.066, .066, .057, .066, .066, .057, .066, .066))] + [(a / 2, y, -.02)] for y in (.335, 1.915)], (0, 0), close=False, ang=20, out=(0, 0, 1), grain='y')
            for y, h in ((.250, .160), (1.985, .130)): bx(m, M, 0, y, .025, a + .010, h, .096, 'zyY', 'y'); dome(m, 'Brass', 0, y, .073, .019, .008, 8, rows=((1, 0), (.7, .8), (0, 1)), ang=60)
            for y in (.338, 1.912): bx(m, M, 0, y, .026, a + .018, .014, .102, 'z', 'x')
    n = 9; X = lin(-.68, .68, n + 1); g = .007                                                         # tongue-and-groove boards with a V between them
    for i in range(n): k = 1 - .16 * (i * 5 % 4) / 3; a, b = X[i], X[i + 1]; loft(m, f'{M}|{.80 * k:.2f},{.74 * k:.2f},{.72 * k:.2f}', [[(p, y, q) for p, q in ((a, -.296), (a + g, -.288), (b - g, -.288), (b, -.296))] for y in (.165, 2.07)], (0, 0), close=False, ang=20, out=(0, 0, 1), grain='y')
    put(m, M + '|.6,.6,.6', [[(.70, .10, -.34), (-.70, .10, -.34), (-.70, 2.19, -.34), (.70, 2.19, -.34)]])
    bx(m, M, 0, .150, -.010, 1.40, .040, .64, 'xXyz', 'x'); bx(m, IN, 0, 2.075, -.010, 1.40, .030, .64, 'xXzY', 'x'); bx(m, M, 0, .184, .298, 1.30, .028, .012, 'xXy', 'x')
    # plinth
    apron(m, 1.47, .362, .105, 33)
    for s in (-1, 1):
        with turn(m, s * .735, 0, 0, 90 * s): apron(m, .724, 0, .105, 15, .11)
    mould(m, 0, .095, .345, 1.45, [(.010, 0), (.022, .004), (.024, .012), (.024, .024), (.018, .030), (.014, .044), (.004, .056), (-.002, .072), (-.03, .074)], -.36)
    # cornice: frieze with a brass string, dentils, cove, fillet
    y = 2.060; mould(m, 0, y, .342, 1.466, [(-.03, 0), (.004, 0), (.008, .004), (.008, .010), (.001, .016), (.001, .056), (.005, .060), (.005, .083), (.019, .086), (.022, .093), (.030, .108), (.043, .121), (.047, .122), (.047, .126), (.060, .127), (.060, .141), (.053, .147), (-.25, .147)], -.38)
    for i in range(30): bx(m, M, -.724 + i * 1.448 / 29, y + .072, .353, .028, .020, .014, 'zY', 'x')
    for s in (-1, 1):
        for i in range(13): bx(m, M, s * .744, y + .072, .322 - i * .0545, .014, .020, .028, ('x' if s > 0 else 'X') + 'Y', 'z')
    bl = lambda x0, x1: put(m, 'Brass', [[(x0, y + .033, .3442), (x1, y + .033, .3442), (x1, y + .038, .3442), (x0, y + .038, .3442)]], k=.5)
    bl(-.63, -.11); bl(.11, .63); wreath(m, 0, y + .040, .343, .017, 4)
    for s in (-1, 1): [leaf(m, s * (.030 + .024 * i), y + .036, .343, 0 if s > 0 else pi, .030, .008 - .0012 * i) for i in range(3)]; dome(m, 'Brass', s * .6865, y + .036, .343, .014, .006, 8, rows=((1, 0), (.7, .8), (0, 1)), ang=60)
    # rail in two rosettes, peg board, cork life jacket
    rod(m, 'Brass', [(-.678, 1.95, 0), (.678, 1.95, 0)], .012, 8, (0, 0), up=(0, 1, 0))
    for s in (-1, 1): m.lathe('Brass', [(.032, 0), (.030, .006), (.019, .011), (.017, .026), (.0125, .028)], 10, s * .680, 1.95, 0, rot('z', 90 * s), ang=35)
    bx(m, IN, 0, 1.800, -.279, 1.35, .070, .018, 'xXz', 'x')
    for x in (-.24, 0, .24): dome(m, 'Brass', x, 1.800, -.270, .016, .005, 8, rows=((1, 0), (0, 1)), ang=60); rod(m, 'Brass', [(x, 1.805, -.268), (x, 1.797, -.238), (x, 1.806, -.222), (x, 1.822, -.219)], [.005, .005, .005, .007], 5, (0, 1), up=(1, 0, 0))
    jacket(m, 0, 1.40, -.284)
    # doors
    for s in (-1, 1):
        cx = s * (w / 2 + .002); a, b = cx - w / 2 + .002, cx + w / 2 - .002; st = .072; x0, x1 = a + st, b - st; pw = x1 - x0; pc = (x0 + x1) / 2; R = [(.200, .288), (.640, .728), (1.752, 1.800), (1.976, 2.056)]
        with m.part('door_L' if s < 0 else 'door_R', (s * (w + .002), 0, zp)):
            for p, q in ((a, x0), (x1, b)): bx(m, M, (p + q) / 2, 1.128, zp, q - p, 1.856, .035, 'z' + ('X' if p == a else 'x'), 'y')
            for i, (p, q) in enumerate(R): bx(m, M, pc, (p + q) / 2, zp, pw, q - p, .035, 'zxX' + ('' if i == 0 else 'y') + ('' if i == 3 else 'Y'), 'x')
            panelled(m, pc, .464, zf, pw, .352); line(m, pc, .464, zf - .0052, pw - .125, .352 - .125, .030); wreath(m, pc, .468, zf - .0055, .046)
            panelled(m, pc, 1.240, zf, pw, 1.024); line(m, pc, 1.240, zf - .0052, pw - .135, 1.024 - .135, .050)
            top = 1.240 + .4445; wreath(m, pc, top - .105, zf - .0055, .040, 7)
            for k in (-1, 1):                                                                            # husks falling from the wreath
                for i in range(4): leaf(m, pc + k * (.050 + .029 * i), top - .150 + .004 * (i - 1.2) ** 2 , zf - .0055, (pi if k < 0 else 0) + k * (-.25 + .17 * i), .034, .0085 - .001 * i)
            for i in range(5): leaf(m, pc, top - .165 - i * .034, zf - .0055, -pi / 2, .038 - .003 * i, .010 - .0012 * i)
            panelled(m, pc, 1.888, zf, pw, .176, 1); lh, lw = .176 - .059, pw - .059                          # louvre: slanted brass slats over a dark hole
            put(m, 'Dark|.5,.5,.5', [[(pc - lw / 2, 1.888 - lh / 2, zf - .012), (pc + lw / 2, 1.888 - lh / 2, zf - .012), (pc + lw / 2, 1.888 + lh / 2, zf - .012), (pc - lw / 2, 1.888 + lh / 2, zf - .012)]])
            for i in range(6): v = 1.888 - lh / 2 + (i + .5) * lh / 6; loft(m, 'Brass', [[(p, v - .0085, zf + .004), (p, v - .0060, zf + .005), (p, v + .0075, zf - .009)] for p in (pc - lw / 2, pc + lw / 2)], (0, 0), close=False, ang=20, out=(0, .3, 1))
            # inside: framed board
            with turn(m, 0, 0, zb, 180):
                c = -pc; put(m, IN, [[(-b, .200, 0), (-a, .200, 0), (-a, 2.056, 0), (-b, 2.056, 0)]], 'y')
                for yy, h in ((.464, .36), (1.350, 1.16)): frame(m, IN, c, yy, 0, pw + .01, h, [(0, 0), (.004, .008), (.016, .009), (.026, .001), (.060, .006)], IN)
                inside(m, c, s)
            # handle on a shaped plate, keyhole, hinges
            hx = s * .040; P = [(-.013, -.135), (0, -.150), (.013, -.135), (.017, -.112), (.013, -.095), (.013, .095), (.017, .112), (.013, .135), (0, .150), (-.013, .135), (-.017, .112), (-.013, .095), (-.013, -.095), (-.017, -.112)]
            loft(m, 'Brass', [[(hx + p * k, 1.10 + q * (1 - (1 - k) * .12), zf + d) for p, q in P] for k, d in ((1, 0), (1, .003), (.8, .0045))], (0, (hx, 1.10, zf + .0045)), ang=30, out=None)
            rod(m, 'Brass', [(hx, 1.10 + .070 * t, zf + .004 + .036 * (1 - abs(t) ** 3.2)) for t in lin(-1, 1, 11)], [.0085, .0065, .006, .0065, .008, .009, .008, .0065, .006, .0065, .0085], 7, (0, 0), up=(1, 0, 0))
            for t in (-.070, .070): dome(m, 'Brass', hx, 1.10 + t, zf + .003, .0125, .007, 8, rows=((1, 0), (.75, .8), (0, 1)), ang=60)
            ky = .985; flat(m, 'Dark|.3,.3,.3', [(hx - .0022, ky - .008), (hx + .0022, ky - .008), (hx + .0035, ky + .006), (hx, ky + .010), (hx - .0035, ky + .006)], zf + .0052) if s < 0 else None
            if s > 0: rod(m, 'Brass', [(hx, ky, zf + .003), (hx, ky, zf + .026)], .0032, 5, (0, 0), up=(0, 1, 0)); m.torus('Brass', hx, ky, zf + .036, .0115, .0030, 10, 4, 'x')
            if s > 0: a_ = lin(0, pi, 6); loft(m, M, [[(-.001 - .013 * cs(t), yy, zf - .001 + .011 * sn(t)) for t in a_] for yy in (.202, 2.054)], (1, 1), ang=60, grain='y')   # bead over the joint
            for yy in (.40, 1.13, 1.90): m.lathe('Brass', [(0, -.056), (.006, -.050), (.0045, -.044), (.009, -.041), (.009, .041), (.0045, .044), (.006, .050), (0, .056)], 7, s * (w - .002), yy, zf - .001, ang=40)
def inside(m, c, s):
    """what hangs on the back of each door; facing +z here, at most 4 cm deep"""
    y = 1.62; x0, x1 = c - .185, c + .185; r = np.random.default_rng(7)
    for x in (x0, x1): m.lathe('Brass', [(.015, 0), (.013, .005), (.006, .008), (.006, .026)], 7, x, y, .001, rot('x', 90), ang=35)
    rod(m, 'Brass', [(x0 - .014, y, .026), (x1 + .014, y, .026)], .0055, 6, (1, 1), up=(0, 1, 0))
    if s < 0:
        for i, k in enumerate(('.42,.05,.07', '.10,.16,.26', '.55,.42,.16', '.13,.27,.20', '.36,.12,.28')): tie(m, c + (-.140, -.072, .002, .070, .142)[i], y, .026, k, (.52, .47, .55, .50, .53)[i], r)
    else:                                                                                                # white silk scarf, and the card with the boat drill
        X = lin(-.055, .055, 7); f = lambda v, o: [(c + .10 + x * (.80 + .25 * v), y + .008 - v * .56, .030 + o + .0055 * sn(x * 95 + 2 * v) * (.5 + .5 * v)) for x in X]
        m.grid('Linen|.97,.94,.86', [f(v, .004) for v in (1, .66, .33, .04, 0)], ang=80); m.grid(f'Linen|{WINE}', [f(v, .0052) for v in (.93, .86)], ang=80)
        for i in range(12): q = f(1, .004); p = c + .10 + 1.05 * (-.052 + i * .0095); m.tris('Linen|.97,.94,.86', [[(p - .003, y - .550, .034), (p, y - .590, .034), (p + .003, y - .550, .034)]], [[(0, 0), (.01, .05), (.02, 0)]], 20)
        x, v = c - .085, y - .20; frame(m, 'Brass', x, v, .006, .150, .210, [(0, -.004), (.002, .004), (.007, .005), (.010, .001)], 'Linen|1,.95,.82')
        for i, (a, h) in enumerate(((.050, .010), (.034, .005), (.052, .003), (.052, .003), (.045, .003), (.052, .003), (.052, .003), (.030, .003))): q = v + .078 - (0, .018, .038, .053, .068, .089, .104, .119)[i]; k = -.052 if i > 1 else -a; e = x + (a if i < 2 else -.052 + 2 * a); m.quads(f'Linen|{WINE}' if i == 0 else 'Linen|.20,.15,.12', [[(x + k, q - h / 2, .0078), (e, q - h / 2, .0078), (e, q + h / 2, .0078), (x + k, q + h / 2, .0078)]], [[(0, 0), (.1, 0), (.1, .01), (0, .01)]])
def jacket(m, x, y, z):
    """cork life jacket: canvas pockets with a slab of cork in each, two shoulder straps on the peg, tapes"""
    C = 'Linen|.86,.70,.44'; bw, bh, g = .112, .104, .012
    put(m, 'Linen|.50,.40,.25', [[(x - .130, y - .180, z + .006), (x + .130, y - .180, z + .006), (x + .130, y + .180, z + .006), (x - .130, y + .180, z + .006)]])
    for i in (-1, 1):
        for j in (-1, 0, 1): loft(m, C, [[(x + i * .061 + a, y + j * (bh + g) + b, z + d) for a, b in rloop(bw / 2 - e, bh / 2 - e, .020 - e * .4, 2)] for e, d in ((0, .006), (.001, .020), (.007, .032), (.020, .040))], (0, 1), ang=80, out=None)
        P = [(x + i * .078, y + .165, z + .020), (x + i * .080, y + .24, z + .034), (x + i * .058, y + .32, z + .046), (x + i * .022, y + .385, z + .054), (x, y + .408, z + .056)]; rod(m, C, P, .024, 4, (0, 0), (1, .14), up=(0, 0, 1), turn=pi / 4)
        rod(m, 'Linen|.95,.90,.78', [(x + i * .118, y + .055, z + .034), (x + i * .142, y - .02, z + .036), (x + i * .136, y - .14, z + .032), (x + i * .146, y - .27, z + .030)], .008, 4, (0, 0), (1, .2), up=(0, 0, 1), turn=pi / 4)
    for v in (-.058, .058): bx(m, 'Linen|.95,.90,.78', x, y + v, z + .028, .244, .016, .018, 'z', 'x')

# ---------- bed skirt
def gathered(m, P, y0, y1, out, w, per, rows, seed, hem):
    """cloth sewn into tight gathers on a tape: folds start small at the top and open downwards; `out` points away from the bed. The hem is part of the same surface"""
    P = A(P); L = np.linalg.norm(P[1] - P[0]); T = (P[1] - P[0]) / L; N = A(out); n = round(L / w * per); s = lin(0, L, n + 1); f = (pleats(s, w, seed) + 1.15) / 2.6; f = np.clip(f, 0, 1.1); r = np.random.default_rng(seed + 50); lean = np.interp(s, lin(0, L, 9), r.uniform(-1, 1, 9))
    V_ = np.r_[lin(0, 1, rows) ** 1.25 * (1 - hem / (y1 - y0)), 1] if rows > 2 else A([0, 1 - hem / (y1 - y0), 1])
    def row(v): q = P[0] + np.outer(s + .012 * lean * v, T) + np.outer(.003 + f * (.009 + .023 * v ** .7) + .008 * v, N); return np.stack([q[:, 0], np.full(n + 1, y1 + (y0 - y1) * v), q[:, 1]], 1)
    G = np.array([row(v) for v in V_]); u = s / .55; uv = np.array([np.stack([u, np.full(n + 1, (1 - v) * .45)], 1) for v in V_]); right = np.cross([T[0], 0, T[1]], [0, 1, 0]) @ [N[0], 0, N[1]] > 0
    g = lambda mat, i: m.grid(mat, G[i][::-1], uv=uv[i][::-1], ang=80, flip=not right); g('Linen|1,.98,.94', slice(0, -1)); g('Damask', slice(-2, None))
@shape(mid=True)
def bed_skirt(m, lite=0):
    x, y1, z0, z1 = .742, .35, -.98, .98; per, rows = (4, 2) if lite else (7, 5)
    for s, n in ((-1, 'cloth_L'), (1, 'cloth_R')):
        with m.part(n, (0, 0, 0)): gathered(m, [(s * x, -s * z0), (s * x, -s * z1)] if s > 0 else [(s * x, z0), (s * x, z1)], .012, y1, (s, 0), .125, per, rows, 5 + s, .05)
    gathered(m, [(-x + .03, z1 + .006), (x - .03, z1 + .006)], .012, y1, (0, 1), .125, per, rows, 9, .05)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, mid, kw = S[n]
        for lite in (0, 1) if mid else (0,):
            m = Armoire(n); f(m, lite); p = os.path.join(ROOT, DIR, n + '_mid' * lite + '.glb'); tri, size = m.save(p, **kw); print(f'{n + "_mid" * lite:20s}{tri:6d} tris {os.path.getsize(p) / 1000:4.0f} KB {size}', flush=True)
            if not lite: I['categories'][DIR]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
