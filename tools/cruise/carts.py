"""Towel cart and trash cart of the crew deck (#200): two things a player hides behind or inside.
python3 tools/cruise/carts.py [name ...]
Same origin, outer size, node names, pivots and material names as the first set in ship.py / hides.py; `Name|r,g,b` paints with vertex colour, see service.py."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from service import *
S.clear(); MATS['Bin'] = dict(col=(.05, .13, .085), r=.45)

class Cart(Svc):
    def bake(s, **kw):
        for mats in s.parts.values():                                          # board() cuts clean planks out of the teak picture; here they stay the material `Teak`
            for k in [k for k in mats if k.startswith('Plank')]: mats.setdefault('Teak' + k[5:], []).extend(mats.pop(k))
        out = super().bake(**kw); q = iter(s.rgb); s.rgb = []
        for n, mats in out.items():
            for b, (U, i, ao) in mats.items():
                c = next(q); x, y, z = U[:, 0], U[:, 1], U[:, 2]
                if b == 'Teak': c = .42 * c.max(1, keepdims=True) ** .5 * c / np.maximum(c.max(1, keepdims=True), 1e-6) + .58 * c
                if b == 'Bin':                                                 # splashed and scuffed towards the floor, a few runs down the sides
                    d = np.clip((.52 - y) / .34, 0, 1) ** 1.3 * (.75 + .25 * sn(x * 31 + z * 17)); run = np.clip(sn(x * 13 + 1) * sn(z * 11 + 2) - .35, 0, 1) * .35 * (n == 'body')
                    c = c * (1 - d[:, None] * A([.10, .42, .48])) * (1 - run[:, None])
                s.rgb.append(np.clip(c, 0, 1))
        return out

def castor(m, x, z, r, top, side=1, brake=False, n=12, low=False, w=.034, metal='Steel', lag=.018):
    """swivel castor: plate, swivel, fork and a wheel that trails behind its pivot; axle along x"""
    dk = lambda v: f'{metal}|{v},{v},{v}'; h = w / 2
    if not low: bx(m, dk(.75), x, top - .004, z, .09, .008, .075, 'Y'); m.lathe(dk(.6), [(.026, top - .026), (.030, top - .008)], 8, x, 0, z)
    with m.at(x, r, z - side * lag):
        m.lathe('Black', [(r * .48, -h), (r, -h * .72), (r, h * .72), (r * .48, h)], n, r=rot('z', -90), ang=35)
        for q in (-1, 1):
            m.lathe(dk(.62), [(r * .46, q * h * .8), (0, q * h * 1.05)][::q], 6, r=rot('z', -90))
            F = [(-.011, -.013), (.013, -.013), (.030 + lag, top - r - .022), (-.012, top - r - .022)]; loft(m, dk(.8), [[(q * u, y, side * a) for a, y in F] for u in (h + .004, h + .008)], (0, 1), ang=20, out=(q, 0, 0))
        if brake:
            with m.at(0, r * .62, side * -(r + .004), rot('x', side * -32)): bx(m, dk(.45), 0, 0, 0, .044, .008, .05)

# ---------- towel cart: teak frame and panels, two doors, brass gallery, folded towels
def towel(m, x, y, z, w, t, d, a, tint, stripe, r):
    """a towel folded in three, the round folds to the front; stripe woven near one end, middle a little sunk"""
    f = d / 2; P = [(-f, .10), (f - .016, 0), (f, .24 + .04 * r.random()), (f - .012, .50), (f - .001, .74), (f - .018, 1.0), (-f + .012, .97)]
    c, n, s = cs(np.radians(a)), sn(np.radians(a)), r.choice((-1, 1)); X = [-w / 2, *sorted((s * w * .24, s * w * .34)), w / 2]; sag = [.10, 0, 0, .10]; R = []
    for xx, g in zip(X, sag): R.append([(x + xx * c + q * n, y + v * t * (1 - g) + g * .02, z - xx * n + q * c) for q, v in P])
    for i in range(3):
        k = f'Linen|{stripe if i == 1 else tint}'; Q = [[R[i][j], R[i + 1][j], R[i + 1][(j + 1) % 7], R[i][(j + 1) % 7]] for j in range(1, 7)]
        put(m, k, Q, 'x', ang=62)
    dk = 'Linen|' + ','.join(f'{float(v) * .80:.2f}' for v in tint.split(','))
    for e, sg in ((R[0], -1), (R[3], 1)): q = [[e[0], e[1], e[2], e[3]], [e[0], e[3], e[3], e[6]], [e[6], e[3], e[4], e[5]]]; put(m, dk, q if sg < 0 else [p[::-1] for p in q], 'x', ang=10)
@shape()
def towel_cart(m, lite=0):
    W, D, y0, y1 = 1.30, .70, .135, .895; h = y1 - y0; yc = (y0 + y1) / 2; b = .016; DK = 'Teak|.34,.25,.18'
    bx(m, DK, 0, yc, 0, W - 2 * b - .02, h - .01, D - 2 * b - .02, 'Y')                             # dark core: what shows between the boards
    for a in (0, 180, 90, 270):
        L, dz = (W, D / 2) if a % 180 == 0 else (D - 2 * b, W / 2)
        with turn(m, 0, 0, 0, a):
            z = dz - b
            for s in (-1, 1): board(m, s * (L / 2 - .035), yc, z, .07, h, b, ends=False, tone=.86)
            iw = L - .14
            for y, hh in ((y0 + .045, .09), (y1 - .035, .07)): board(m, 0, y, z, iw, hh, b - .002, ends=False, tone=.86)
            by0, by1 = y0 + .09, y1 - .07; bh = by1 - by0; bc = (by0 + by1) / 2
            if a == 0:
                board(m, 0, bc, z, .05, bh, b - .002, ends=False, tone=.86); dw = (iw - .05) / 2 - .008
                for s in (-1, 1):                                                                  # doors: a frame of their own, a field of two boards, brass pull and hinges
                    x = s * (.025 + dw / 2 + .004)
                    for q in (-1, 1): board(m, x + q * (dw / 2 - .025), bc, z - .004, .05, bh - .008, b + .002, ends=False, tone=1.0); board(m, x, bc + q * (bh / 2 - .031), z - .004, dw - .10, .054, b + .001, ends=False, tone=1.0)
                    for q in (-1, 1): board(m, x + q * (dw - .10) / 4, bc, z - .008, (dw - .10) / 2 - .003, bh - .11, .010, ends=False, tone=.92)
                    hx = s * .058; rod(m, 'Brass', [(hx, bc + .02, dz - .004), (hx, bc + .035, dz + .020), (hx, bc + .145, dz + .020), (hx, bc + .16, dz - .004)], .0065, 5, (0, 0))
                    for q in (-1, 1): bx(m, 'Brass', s * (iw / 2 - .002), bc + q * .20, dz + .001, .022, .062, .006, 'zyY')
            else:
                n = 5 if a == 180 else 3; g = iw / n; [board(m, -iw / 2 + (i + .5) * g, bc, z - .006, g - .004, bh, .012, ends=False, tone=.95) for i in range(n)]
    # top: long boards in a bull-nosed edge, brass gallery on posts
    with m.at(0, .930, 0, rot('x', -90)): [board(m, 0, (i - 1.5) * .185, 0, 1.30, .182, .013, ends=False, tone=1.0) for i in range(4)]
    for a in (0, 90, 180, 270):
        L, dz = (.70, .40) if a % 180 == 0 else (.40, .70)
        with turn(m, 0, 0, 0, a):
            P = [[(q * (L - i), y, dz - i) for q in (-1, 1)] for i, y in ((.055, .895), (.004, .895), (0, .903), (0, .934), (.008, .945), (.052, .945), (.052, .940))]; u0, u1 = PL[1 + a // 90 % 2]; v = np.r_[0, np.cumsum([np.hypot(P[i + 1][0][1] - P[i][0][1], P[i + 1][0][2] - P[i][0][2]) for i in range(6)])]; v = u0 + v / v[-1] * (u1 - u0)
            Q, U = [], []
            for i in range(6): Q.append([P[i][0], P[i][1], P[i + 1][1], P[i + 1][0]]); U.append([(v[i], .2), (v[i], .8), (v[i + 1], .8), (v[i + 1], .2)])
            m.quads('Teak|.80,.74,.68', Q, U, 40)
    gx, gz, gy = .668, .368, 1.000
    for s in (-1, 1): rod(m, 'Brass', [(-gx, gy, s * gz), (gx, gy, s * gz)], .0075, 5, (1, 1), up=(0, 1, 0)); rod(m, 'Brass', [(s * gx, gy, -gz), (s * gx, gy, gz)], .0075, 5, (0, 0))
    for sx in (-1, 0, 1):
        for sz in (-1, 1): m.lathe('Brass', [(.013, .945), (.0055, .954), (.0055, 1.006)] + ([(0, 1.012)] if sx else []), 5, sx * gx, 0, sz * gz)
    # push handle on the left end, on two round plates
    rod(m, 'Brass', [(-.655, .80, .30), (-.72, .845, .30), (-.80, .925, .30), (-.822, .951, .285), (-.822, .951, -.285), (-.80, .925, -.30), (-.72, .845, -.30), (-.655, .80, -.30)], .014, 7, (0, 0), up=(.5, -1, .02)); m.cyl('Black', -.822, .951, 0, .0155, .40, 7, 'z')
    for s in (-1, 1):
        with m.at(-.65, .80, s * .30, rot('y', -90)): dome(m, 'Brass', 0, 0, 0, .030, .007, 8, rows=((1, 0), (.85, 1), (0, 1)), ang=30)
    for x in (-1, 1):
        for z in (-1, 1): castor(m, x * .5, z * .25, .062, .135, 1, n=11, low=True, w=.036, metal='Brass')
    r = np.random.default_rng(21); y = [.945] * 3; WH, CRM, BL, GD = '1,1,.98', '.96,.90,.78', '.16,.30,.42', '.72,.50,.22'
    for i, x in enumerate((-.45, .005, .45)):
        for j in range(4): t = (.0785, .080, .076, .079)[j] * (1 - .012 * (i == 1)); towel(m, x + r.uniform(-.008, .008), y[i], r.uniform(-.012, .012), .37, t, .485, r.uniform(-2.2, 2.2), CRM if i == 1 else WH, GD if i == 1 else BL, r); y[i] += t - .0005

# ---------- trash cart: moulded tub on a steel frame, domed lid, tied bags
def tub_ring(w, d, y, rib=0, r=.05, front=(-.47, -.30, .30, .47), side=(-.17, .17), back=(-.27, .27)):
    """rounded rectangle; ribs of 7 cm stand `rib` out of the four walls"""
    arc = lambda sx, sz, a0: [(sx * (w - r) + r * sn(a), sz * (d - r) + r * cs(a)) for a in lin(a0, a0 + pi / 2, 3)]
    P = arc(1, 1, 0) + [(w + k, t) for t, k in rib_line(side, rib)[::-1]] + arc(1, -1, pi / 2) + [(t, -d - k) for t, k in rib_line(back, rib)[::-1]] + arc(-1, -1, pi) + [(-w - k, t) for t, k in rib_line(side, rib)] + arc(-1, 1, 3 * pi / 2) + [(t, d + k) for t, k in rib_line(front, rib)]
    return [(a, y, b) for a, b in P]
def rib_line(at, rib): return [(c + o, k) for c in sorted(at) for o, k in ((-.044, 0), (-.026, rib), (.026, rib), (.044, 0))]
def sack(m, x, y, z, r, top, a, seed):
    """a full bin bag: slack bottom, folds running up into a tied neck, two ears"""
    g = np.random.default_rng(seed); n = 12; t = np.arange(n) / n * 2 * pi; ph = g.random(3) * 6; rows = []
    for f, h, fold in ((.55, -.150, .04), (1.0, -.075, .07), (.97, .02, .10), (.62, .10, .20), (.12, top - .05, .15), (.09, top - .036, 0)):
        k = 1 + fold * (np.where(np.arange(n) % 2, 1, -1) * .55 + .6 * sn(3 * t + ph[0]) + .4 * sn(2 * t + ph[1])); rows.append(np.stack([x + r * f * k * sn(t), y + h * (1 + .06 * sn(2 * t + ph[2])) if h < top - .06 else np.full(n, y + h), z + r * f * k * cs(t) * .96], 1))
    loft(m, 'Black', rows, (1, 0), ang=48)
    with m.at(x, y + top - .045, z, rot('y', a)):
        for s in (-1, 1): put(m, 'Black', [[(0, -.004, .012), (s * .085, .046, .036), (s * .062, .058, -.040), (0, -.004, -.012)][::s], [(0, .004, -.012), (s * .062, .064, -.040), (s * .085, .052, .036), (0, .004, .012)][::s]], ang=20)
@shape()
def trash_cart(m, lite=0):
    H = 1.0; G = 'Steel|.80,.82,.84'
    # steel frame and castors
    hoop(m, G, 0, 0, 1.06, .72, [(-.03, .150), (0, .150), (0, .186), (-.03, .186)])
    for x in (-1, 1): bx(m, G, x * .45, .168, 0, .09, .034, .70, 'zZY')
    for x in (-1, 1):
        for z in (-1, 1): castor(m, x * .45, z * .28, .070, .152, z, brake=z > 0, n=14, w=.042)
    # tub: narrower at the foot, pressed ribs, rolled lip
    T = lambda y: (.566 + .042 * (y - .18) / .76, .372 + .040 * (y - .18) / .76); R = lambda y, k, i=0: tub_ring(T(y)[0] - i, T(y)[1] - i, y, k)
    loft(m, 'Bin', [R(.182, 0, .03), R(.212, 0), R(.255, .013), R(.80, .013), R(.845, 0), R(.93, 0)], (1, 0), ang=28)
    rl = lambda w, d, y: [(a, y, b) for a, b in rloop(w, d, .05, 4)]; w, d = T(.93)
    loft(m, 'Bin', [rl(w + .001, d + .001, .925), rl(w + .013, d + .011, .932), rl(w + .015, d + .013, .995), rl(w + .008, d + .006, 1.008), rl(w - .016, d - .016, 1.008), rl(w - .022, d - .022, .995)], (0, 0), ang=40, out=None)
    i0, i1 = rl(w - .022, d - .022, .995), rl(.535, .342, .215); Q = [[i0[k], i0[(k + 1) % 16], i1[(k + 1) % 16], i1[k]] for k in range(16)]; c = A(Q).mean(1); nn = np.cross(A(Q)[:, 2] - A(Q)[:, 0], A(Q)[:, 3] - A(Q)[:, 1]); Q = A(Q); f = (nn[:, 0] * c[:, 0] + nn[:, 2] * c[:, 2]) > 0; Q[f] = Q[f][:, ::-1]; put(m, 'Bin|.55,.55,.55', Q, ang=50); flat_y(m, 'Bin|.45,.45,.42', i1)
    # push bar behind, lifting pins on the ends, grab handles in front of nothing: all bolted to plates
    zb = -T(.86)[1]; rod(m, G, [(-.40, .845, zb - .006), (-.40, .875, zb - .045), (-.385, .94, zb - .108), (-.36, .952, zb - .120), (.36, .952, zb - .120), (.385, .94, zb - .108), (.40, .875, zb - .045), (.40, .845, zb - .006)], .015, 7, (0, 0), up=(.01, .5, .9)); m.cyl('Black', 0, .952, zb - .120, .0165, .46, 8, 'x')
    for s in (-1, 1):
        bx(m, G, s * .40, .86, zb - .008, .06, .085, .008, 'Z'); xx = T(.88)[0]
        with m.at(s * xx, .885, 0, rot('y', 90 * s)): frame(m, G, 0, -.002, 0, .17, .075, [(0, 0), (.003, .006)], G); [bolt(m, G, q * .065, -.002, .006, .010, .006) for q in (-1, 1)]; m.lathe('Steel|.7,.72,.74', [(.017, 0), (.017, .016), (0, .017)], 8, 0, 0, .004, rot('x', 90))
    # sign: a figure putting litter in a bin
    z = T(.72)[1]; k = 'Porcelain'; I = 'Porcelain|.06,.16,.10'; tilt = np.degrees(np.arctan2(.040, .76))
    with m.at(0, .72, z + .004, rot('x', tilt)):
        frame(m, k, 0, 0, 0, .30, .20, [(0, -.004), (0, .004), (.002, .006)], k); q = .0072
        frame(m, I, 0, 0, q - .0004, .285, .185, [(0, 0), (.006, 0)])
        a = np.arange(8) * pi / 4 + .39; flat(m, I, [(-.055 + .0155 * cs(t), .062 + .0155 * sn(t)) for t in a], q)
        flat(m, I, [(-.072, -.012), (-.040, -.012), (-.038, .040), (-.072, .040)], q)
        for p, e, t in (((-.063, -.010), (-.078, -.075), .013), ((-.049, -.010), (-.040, -.075), .013), ((-.045, .032), (.004, .014), .011), ((-.068, .032), (-.086, -.008), .010)): bar(m, I, p, e, t, q)
        flat(m, I, [(.024, -.075), (.072, -.075), (.080, -.018), (.016, -.018)], q); bar(m, I, (.010, -.010), (.086, -.010), .006, q)
        for x, y, t in ((.020, .012, .4), (.043, .014, .9), (.034, .034, .1)): flat(m, I, [(x + .008 * cs(t + j * pi / 2), y + .008 * sn(t + j * pi / 2)) for j in range(4)], q)
    with m.part('lid', (0, H + .03, -.41)):
        X = [-.60, -.53, -.50, -.485, -.375, -.36, -.13, -.115, .115, .13, .36, .375, .485, .50, .53, .60]; up = [0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 0]; Z = [-.408, -.35, -.31, 0, .31, .35, .408]
        P = np.zeros((7, 16, 3))
        for i, zz in enumerate(Z):
            for j, xx in enumerate(X): P[i, j] = (xx, 1.047 + .034 * (1 - (abs(xx) / .60) ** 2.6) * (1 - (abs(zz) / .408) ** 2.6) + .011 * up[j] * (2 <= i <= 4), zz)
        for i in (0, 6):
            for j in (0, 15): P[i, j] *= [.972, 1, .965]
        m.grid('Bin', P[::-1], ang=32)
        E = np.concatenate([P[0], P[1:-1, -1], P[-1][::-1], P[1:-1, 0][::-1]]); c = np.zeros(3); n = E - c; n[:, 1] = 0; ax = np.abs(E[:, 0]) / .60 >= np.abs(E[:, 2]) / .408 - 1e-6; az = np.abs(E[:, 2]) / .408 > .93; ax &= np.abs(E[:, 0]) > .55
        o = np.stack([np.sign(E[:, 0]) * ax, np.zeros(len(E)), np.sign(E[:, 2]) * az], 1); ring = lambda k, y: np.c_[(E + o * k)[:, 0], np.full(len(E), y), (E + o * k)[:, 2]]
        loft(m, 'Bin', [E, ring(.021, 1.040), ring(.023, 1.014)], (0, 0), ang=40)
        B = ring(.023, 1.014); k = [j for j in range(len(B)) if abs(B[j][0]) > .50 and abs(B[j][2]) > .30 and not (.50 < abs(B[j][0]) < .52)]; flat_y(m, 'Bin|.8,.8,.8', [B[j] for j in k], -1)
        for x in (-.30, .30): bx(m, 'Bin', x, 1.009, 0, .05, .010, .66, 'Y')
        rod(m, G, [(-.125, 1.052, .418), (-.115, 1.088, .438), (-.10, 1.098, .444), (.10, 1.098, .444), (.115, 1.088, .438), (.125, 1.052, .418)], .010, 7, (0, 0), up=(.01, .5, -.9))
        for s in (-1, 1):
            m.cyl(G, s * .33, 1.030, -.436, .012, .13, 7, 'x'); put(m, G, [[(s * .33 + .05, 1.040, -.432), (s * .33 - .05, 1.040, -.432), (s * .33 - .05, 1.066, -.352), (s * .33 + .05, 1.066, -.352)]], ang=20)
    with m.part('bags', (0, 0, 0)):
        for i, (x, zz, r) in enumerate(((-.38, .16, .19), (.37, .17, .185), (.39, -.165, .19), (-.37, -.18, .18))): sack(m, x, .82, zz, r, .19, (20, 75, -30, 110)[i], 5 + i)
def flat_y(m, mat, ring, up=1): c = A(ring).mean(0); n = len(ring); T = [(ring[i], ring[(i + 1) % n], c) for i in range(n)]; T = T if np.cross(A(T[0][1]) - A(T[0][0]), c - A(T[0][0]))[1] * up > 0 else [t[::-1] for t in T]; m.tris(mat, T, np.zeros((n, 3, 2)), 20)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, mid, kw = S[n]; m = Cart(n); f(m); p = os.path.join(ROOT, DIR, n + '.glb'); tri, size = m.save(p, **kw); print(f'{n:20s}{tri:6d} tris {os.path.getsize(p) // 1024:4d} KB {size}', flush=True)
        I['categories'][DIR]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
