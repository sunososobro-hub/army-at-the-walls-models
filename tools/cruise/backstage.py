"""Staff locker, laundry cart (+ light copy), towel cart and roll cage (+ light copy) of the crew deck (#282).
python3 tools/cruise/backstage.py [name ...]
Same origin, outer size, node names, pivots and material names as the sets before (shapes.py, carts.py, service.py); `Name|r,g,b` paints with vertex colour, see service.py.
The game shows laundry_cart_mid and roll_cage_mid all the time; somebody sits in the cart (y > .24), on the boxes in the cage (y > .6) and stands behind door_1 of the locker (x near 0, up to y = 1.8): keep those free."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from closet import *; import carts, service
from carts import castor
S.clear(); DIR = 'furniture/service'; ridge = lambda t: np.abs(sn(t))

class Back(Closet):
    def bake(s, **kw):
        for mats in s.parts.values():
            for k in [k for k in mats if k.startswith('Plank')]: mats.setdefault('Teak' + k[5:], []).extend(mats.pop(k))
        out = super().bake(**kw); q = 0
        for n, mats in out.items():
            for b, (U, _, _) in mats.items():
                c = s.rgb[q]; hi = np.maximum(c.max(1, keepdims=True), 1e-6)
                if b == 'Teak': c = .42 * hi ** .5 * c / hi + .58 * c
                if b == 'Canvas': c = c * (.34 / hi * np.minimum(hi * 1.6, 1) + .66)
                if b == 'Steel': U[:, 7] *= .22                                                    # the brushed lines of the picture would ring a tube like a bamboo cane
                if b == 'Locker': c = paint(U, .30 * c / hi + .70 * c)
                s.rgb[q] = np.clip(c, 0, 1); q += 1
        return out
def paint(U, c):
    """old enamel: the clean corner of the picture, dust and rust creeping up from the floor, a few runs"""
    w = A([.22, .14]); U[:, 6:8] = A([.52, .69]) + w - np.abs((U[:, 6:8] * .22) % (2 * w) - w); x, y, z = U[:, 0], U[:, 1], U[:, 2]
    d = np.clip((.40 + .10 * sn(x * 19) + .07 * sn(x * 47 + z * 9) - y) / .40, 0, 1) ** 1.5; return c * (1 - d[:, None] * A([.10, .38, .55]))

# ---------- lettering made of strokes, on any surface: at(x, y, out) -> point
GLYPH = {'1': [[(.12, .78), (.36, 1), (.36, 0)]], '2': [[(.03, .76), (.07, .88), (.17, .97), (.31, 1), (.45, .96), (.54, .86), (.56, .72), (.50, .56), (.38, .40), (.05, .05)], [(.02, .05), (.60, .05)]], '3': [[(.05, .86), (.14, .96), (.27, 1), (.42, .96), (.51, .86), (.51, .70), (.42, .58), (.24, .53)], [(.24, .53), (.44, .49), (.55, .38), (.57, .24), (.49, .09), (.35, .01), (.20, .01), (.04, .12)]],
         'L': [[(.05, 1), (.05, 0)], [(.05, .04), (.52, .04)]], 'I': [[(.15, 1), (.15, 0)]], 'N': [[(.05, 0), (.05, 1)], [(.05, 1), (.55, 0)], [(.55, 0), (.55, 1)]], 'E': [[(.05, 1), (.05, 0)], [(.05, .96), (.52, .96)], [(.05, .52), (.44, .52)], [(.05, .04), (.52, .04)]]}
WIDE = {'I': .32, '1': .52}
def write(m, mat, txt, x, y, h, at, t=.13, gap=.16):
    ws = [WIDE.get(c, .62) for c in txt]; x -= (sum(ws) + gap * (len(txt) - 1)) * h / 2; Q = []
    for c, w in zip(txt, ws):
        for L in GLYPH[c]:
            P = A(L) * h + [x, y]; d = np.diff(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); v = np.concatenate([d[:1], (d[1:] + d[:-1]) / 2, d[-1:]]); n = np.c_[-v[:, 1], v[:, 0]]; n *= t * h / 2 / np.maximum((n ** 2).sum(1, keepdims=True), .4); a, b = P - n, P + n
            Q += [[at(*a[i]), at(*a[i + 1]), at(*b[i + 1]), at(*b[i])] for i in range(len(P) - 1)]
        x += (w + gap) * h
    put(m, mat, Q, ang=20)
on_z = lambda z: lambda x, y: (x, y, z)
on_z2 = lambda z: lambda x, y, o: (x, y, z + o)

# ---------- staff locker
def louvre(m, x, y, z, w, h=.021, out=.011):
    """a slot pressed out of the sheet: a hood that opens downwards, dark under it"""
    a, b = w / 2, w / 2 - .016; T = [(-a, y + h, z), (a, y + h, z)]; M_ = [(-b, y + h * .45, z + out), (b, y + h * .45, z + out)]; B_ = [(-b, y, z + out), (b, y, z + out)]; E_ = [(-a, y, z), (a, y, z)]
    p = lambda q: (q[0] + x, q[1], q[2]); put(m, 'Locker', [[p(q) for q in r] for r in ([M_[0], M_[1], T[1], T[0]], [B_[0], B_[1], M_[1], M_[0]], [E_[0], B_[0], M_[0], T[0]], [B_[1], E_[1], T[1], M_[1]])], ang=50)
    put(m, 'Black', [[p(q) for q in ((-a, y - .007, z + .001), (a, y - .007, z + .001), (b, y + .001, z + out - .001), (-b, y + .001, z + out - .001))]])
def padlock(m, x, y, z):
    rod(m, 'Brass|.72,.80,.92', [(x - .012, y, z), (x - .012, y + .020, z)] + [(x - .012 * cs(a), y + .020 + .013 * sn(a), z) for a in (pi / 4, pi / 2, 3 * pi / 4)] + [(x + .012, y + .020, z), (x + .012, y, z)], .0036, 4, (0, 0), up=(0, 0, 1))
    with m.at(x, y - .036, z): m.box('Brass', 0, .018, 0, .040, .036, .015, .004); put(m, 'Black', [[(-.0025, .008, .0078), (.0025, .008, .0078), (.0025, .020, .0078), (-.0025, .020, .0078)]])
@shape()
def staff_locker(m, lite=0):
    W, H, D = 1.35, 2.05, .52; z = D / 2; L = 'Locker'; w = (W - .024) / 3; fz = z - .012; LT = 'Locker|.92,.94,.92'
    # carcass: folded sheet, pressed side panels, a lid that laps over
    put(m, L, [[(W / 2 - .012, .12, -z + .004), (-W / 2 + .012, .12, -z + .004), (-W / 2 + .012, H - .03, -z + .004), (W / 2 - .012, H - .03, -z + .004)], [(-W / 2 + .012, .12, -z + .012), (W / 2 - .012, .12, -z + .012), (W / 2 - .012, H - .03, -z + .012), (-W / 2 + .012, H - .03, -z + .012)]])
    for s in (-1, 1):
        bx(m, L, s * (W / 2 - .010), (H + .10) / 2, 0, .012, H - .14, D - .008, 'yY' + ('X' if s > 0 else 'x'))
        with turn(m, s * (W / 2 - .004), 0, 0, 90 * s):
            frame(m, L, 0, 1.075, 0, D - .008, 1.90, [(0, 0), (.028, 0), (.036, .0035), (.052, .0035)]); frame(m, L, 0, 1.075, .0035, D - .112, 1.796, [(0, 0), (.010, -.005)], L)
            for x_, y_, s_ in ((.16 * s, .20, .013), (-.12, .33, .016), (.05, .27, .008), (.10, 1.25, .010), (-.14, 1.78, .007)): chip(m, x_, y_, s_, np.random.default_rng(int(y_ * 100)), on_z2(-.0010))
            for y in (.24, 1.92): [bolt(m, L, q * .225, y, 0, .007, .004, 5) for q in (-1, 1)]
    m.box(L, 0, H - .012, 0, W, .030, D, .006); put(m, L, [[(-W / 2 + .02, H - .028, z - .02), (-W / 2 + .02, H - .028, -z + .02), (W / 2 - .02, H - .028, -z + .02), (W / 2 - .02, H - .028, z - .02)]])
    bx(m, L, 0, .135, 0, W - .012, .028, D - .008, ''); bx(m, L, 0, .105, z - .03, W - .03, .045, .012, 'Y')
    for i in (1, 2): x = -W / 2 + .012 + i * w; bx(m, L, x, H / 2 + .06, -.004, .008, H - .16, D - .03, 'yYz')
    for i in range(4): x = -W / 2 + .012 + i * w; bx(m, LT, x + (.004 if i == 0 else -.004 if i == 3 else 0), H / 2 + .055, fz - .002, .024, H - .17, .014, 'yYz')          # the frame the doors shut against
    for x in (-1, 1):
        for q in (-1, 1): tower(m, L, [(.030, .030, 0), (.030, .030, .008), (.017, .017, .014), (.021, .021, .122)], .004, 1, x * (W / 2 - .045), q * (z - .045), (0, 0), ang=30)
    # inside every locker: hat shelf and rail; only the middle one is ever seen open, so only that one is furnished
    for i in range(3): cx = -W / 2 + .012 + w * (i + .5); bx(m, L, cx, 1.86, -.02, w - .012, .012, D - .10, 'xXz')
    for i in range(3): x = -.10 + i * .055; bx(m, 'Cream|' + ('.98,.95,.86', '.60,.70,.80', '.98,.95,.86')[i], 0, 1.878 + i * .024, -.04, .26 - i * .02, .022, .25 - i * .02, 'z')
    for s in (-1, 1): rod(m, 'Brass', [(s * .13, 1.70, -z + .012), (s * .13, 1.695, -z + .045), (s * .13, 1.715, -z + .055)], .005, 4, (0, 1))
    # doors
    y0, y1 = .160, H - .040; hh = y1 - y0; yc = (y0 + y1) / 2; dw = w - .030; r = np.random.default_rng(3)
    for i in range(3):
        cx = -W / 2 + .012 + w * (i + .5); zf = z - .008
        with m.part(f'door_{i}', (cx + w / 2 - .015, 0, zf)):
            f = zf + .012; loft(m, LT, [[(cx + a * (dw / 2 - o), yc + b * (hh / 2 - o), q) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for o, q in ((.002, zf - .010), (0, zf + .007), (.005, f), (.030, f), (.036, f - .005))], (0, 0), out=(0, 0, 1), ang=30)
            # the field: thin sheet with a dent or two, so light runs over it
            X, Y = lin(-dw / 2 + .036, dw / 2 - .036, 6), np.r_[lin(y0 + .036, y0 + .5, 5), lin(y0 + .5, y1 - .036, 9)[1:]]; dents = [((-.07, .72, .10, .010), (.10, .55, .08, .008)), ((.06, 1.42, .09, .007),), ((.05, .66, .12, .013), (-.08, 1.50, .07, .006))][i]
            m.grid('Locker|.97,.98,.97', [[(cx + x, y, f - .005 + .0025 * (1 - (x / dw * 2.4) ** 2) - sum(k * np.exp(-((x - a) ** 2 + (y - b) ** 2) / q ** 2) for a, b, q, k in dents)) for x in X] for y in Y], ang=60)
            put(m, L, [[(cx + dw / 2, y0, zf - .009), (cx - dw / 2, y0, zf - .009), (cx - dw / 2, y1, zf - .009), (cx + dw / 2, y1, zf - .009)]]); bx(m, LT, cx, yc, zf - .015, .10, hh - .24, .012, 'Zy')          # back sheet and its stiffener
            for b in (1.735, .245): [louvre(m, cx, b + k * .034, f - .004, .235) for k in range(5)]
            # stencilled number, brass card holder
            write(m, 'Cream|.90,.88,.80', f'2{i + 1}', cx, 1.50, .105, on_z(f + .0005), .15)
            Y_ = 1.945; frame(m, 'Brass', cx, Y_, f - .003, .110, .046, [(0, 0), (.001, .007), (.007, .008), (.009, .005)], 'Cream|1,.98,.9'); put(m, 'Black', [[(cx - .038, Y_ + q - .0025, f + .0026), (cx - .038 + l, Y_ + q - .0025, f + .0026), (cx - .038 + l, Y_ + q + .0025, f + .0026), (cx - .038, Y_ + q + .0025, f + .0026)] for q, l in ((.006, .074), (-.006, .05))])
            # latch: a pressed brass cup with a lever in it, a hasp under it
            hx, hy = cx - dw / 2 + .066, 1.15; frame(m, 'Brass', hx, hy, f - .002, .062, .150, [(0, 0), (.002, .006), (.009, .007), (.014, .001)], 'Black'); rod(m, 'Brass', [(hx, hy + .040, f + .001), (hx, hy + .036, f + .014), (hx, hy - .020, f + .021), (hx, hy - .034, f + .019)], [.007, .009, .009, .007], 6, (0, 1), sq=(1, .6)); [bolt(m, 'Brass|.7,.66,.6', hx, hy + q * .068, f + .005, .004, .002, 4) for q in (-1, 1)]
            bx(m, 'Brass', hx, hy - .098, f + .001, .030, .034, .006, 'z')
            if i != 1: padlock(m, hx, hy - .118, f + .012)
            for x_, y_, s_ in (((-.150, .215, .016), (-.128, .200, .008), (.155, .30, .010), (-.16, .90, .006), (.02, .43, .007)), ((.150, .205, .015), (.120, .212, .007), (-.155, .52, .009), (.158, 1.62, .008), (.05, .60, .005)), ((-.148, .22, .012), (.140, .205, .018), (.158, .245, .009), (-.158, 1.70, .007), (-.06, .47, .008)))[i]: chip(m, cx + x_, y_, s_, r, on_z2(f - .0030 if abs(x_) < .145 else f))
            for y in (.36, 1.10, 1.84): m.lathe(LT, [(.0062, -.040), (.0072, -.036), (.0072, .036), (.0062, .040)], 6, cx + dw / 2 + .003, y, zf + .006, ang=40)
            # what people stick on their doors
            tape = lambda x, y, ww, h_, a, c, q=.001: put(m, 'Cream|' + c, [[(cx + x + (u * cs(a) - v * sn(a)), y + u * sn(a) + v * cs(a), f + q) for u, v in ((-ww, -h_), (ww, -h_), (ww, h_), (-ww, h_))]])
            if i == 0: tape(.065, 1.30, .050, .030, .10, '1,.97,.88'); tape(.0645, 1.306, .044, .017, .10, '.13,.30,.50', .0018); tape(.065, 1.306, .030, .0035, .10, '1,.97,.88', .0026)
            if i == 2: tape(.055, 1.28, .052, .068, -.05, '1,.97,.86'); tape(.057, 1.348, .022, .008, .06, '.88,.74,.42', .002); [tape(.055 + q, 1.315 - k * .017, l, .0022, -.05, '.25,.25,.30', .0018) for k, (l, q) in enumerate(((.026, -.012), (.038, 0), (.036, -.002), (.038, 0), (.022, -.016)))]
            if i == 1:                                                                             # inside of the middle door: mirror and two snapshots
                back = lambda x, y, ww, h_, a, mt, q=.0225: put(m, mt, [[(cx + x - (u * cs(a) - v * sn(a)), y + u * sn(a) + v * cs(a), zf - q) for u, v in ((-ww, -h_), (ww, -h_), (ww, h_), (-ww, h_))]])
                back(0, 1.52, .072, .100, 0, 'Brass'); back(0, 1.52, .064, .092, 0, 'Cream|.70,.78,.82', .0232)
                for x, y, a, c in ((.02, 1.30, .08, '.35,.55,.70'), (-.03, 1.18, -.12, '.72,.50,.36')): back(x, y, .055, .042, a, 'Cream|1,.98,.92'); back(x, y, .048, .035, a, 'Cream|' + c, .0232)

def chip(m, x, y, s, r, at):
    """paint gone: a ragged rust spot with a lighter rim, a thin run of rust below the bigger ones"""
    n = 9; a = np.arange(n) / n * 2 * pi; q = s * r.uniform(.55, 1.15, n); P = lambda k, o: [at(x + q[i] * k * cs(a[i]), y + q[i] * k * 1.25 * sn(a[i]), o) for i in range(n)]
    for k, o, c in ((1, .0006, '.52,.34,.20'), (.78, .0011, '.42,.22,.12')): p = P(k, o); m.tris('Cream|' + c, [(p[0], p[i], p[i + 1]) for i in range(1, n - 1)], np.full((n - 2, 3, 2), .4), 20)
    if s > .009: l = s * r.uniform(3, 6); w = s * .22; put(m, 'Cream|.62,.50,.38', [[at(x - w * .4, y - l, .0004), at(x + w * .4, y - l, .0004), at(x + w, y, .0004), at(x - w, y, .0004)]])

# ---------- linen
WHITE, IVORY_, BLUE, ROSE, SKY = '1,1,.98', '.98,.94,.86', '.20,.33,.47', '.86,.60,.56', '.66,.78,.86'
def bundle(m, x, y, z, rx, rz, h, tint, seed, n, rows, a=0, sink=.5, amp=1, low=None, shut=False):
    """a sheet thrown down in a ball: soft folds in several directions, bent and broken, with sharp creases between them"""
    r = np.random.default_rng(seed); t = np.arange(n) / n * 2 * pi; ph = r.random(12) * 6; G = []; c, s = cs(a), sn(a); wob = 1 + .10 * sn(2 * t + ph[0]) + .08 * sn(3 * t + ph[1]) + .04 * sn(5 * t + ph[2]); ox, oz = r.uniform(-.32, .32, 2); W_ = r.uniform(0, pi, 5); fine = n > 24
    for q in lin(1, 0, rows):
        u, v = q * cs(t) * wob + ox * (1 - q ** 2), q * sn(t) * wob + oz * (1 - q ** 2); uu, vv = u + .22 * sn(3.1 * v + ph[3]) + .10 * sn(5.3 * v + ph[4]), v + .22 * sn(2.9 * u + ph[5]) + .10 * sn(6.1 * u + ph[6]); f = lambda i, k: ridge((uu * cs(W_[i]) + vv * sn(W_[i])) * k + ph[7 + i]) ** .7
        puff = .50 * f(0, 2.6) + .42 * f(1, 4.1) + (.30 * f(2, 6.3) * (.4 + .6 * f(3, 1.7)) if fine else .12)
        H = h * ((1 - q ** 2.2) - sink * q ** 5) + amp * h * .62 * (puff - .68) * (1 - .3 * q ** 4); R = 1 + .12 * amp * (puff - .68); X, Z = rx * u * R, rz * v * R; G.append(np.stack([x + X * c + Z * s, y + H, z - X * s + Z * c], 1))
    if low is not None: G = [np.c_[g[:, 0], np.maximum(g[:, 1], low), g[:, 2]] for g in G]
    if shut: e = G[0]; c0 = e.mean(0) - [0, .01, 0]; m.tris(f'Linen|{tint}', [(e[i], e[(i + 1) % n], c0) for i in range(n)], np.zeros((n, 3, 2)) + .3, 85)
    G[-1][:] = G[-1].mean(0); m.grid(f'Linen|{tint}', [g[::-1] for g in G], True, ang=85)
def hang(m, x, wd, path, bands, nc, seed, side=1, wave=.007):
    """cloth over an edge: path [(z, y) ...] from inside to the hem, bands [(share of the length, colour) ...]"""
    p = A(path); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; d /= d[-1]; u = lin(-1, 1, nc); r = np.random.default_rng(seed); ph = r.random(3) * 6
    def row(v): zz, yy = np.interp(v, d, p[:, 0]), np.interp(v, d, p[:, 1]); g = v ** 1.5; fold = wave * (ridge(u * 3.1 + ph[0]) * 1.6 - .7 + .4 * sn(u * 9 + ph[1])) * g * 1.6; return [(x + side * (q * wd / 2 * (1 - .10 * g * abs(q)) + .012 * g * sn(ph[2])), yy + .008 * sn(q * 2.2 + ph[2]) * g, side * (zz + max(f, -.004))) for q, f in zip(u, fold)]
    at = 0
    for e, c in bands: V_ = [v for v in d if at < v < e]; m.grid(f'Linen|{c}', [row(v) for v in [at, *V_, e]][::-1], ang=80); at = e

# ---------- laundry cart
CV, NAVY = 'Canvas|1,.97,.90', 'Canvas|.17,.31,.72'
def outline(nb, na):
    """the bag from above: bottom point, top point, way out, how much the cloth swells there (0 at the wires); and the places of the wires"""
    W, D, r = 1.12, .72, .06; P, posts = [], []; tw, td, bw, bd = W / 2, D / 2, W * .45, D * .43
    for (dx, dz), l, ct, cb, U in (((1, 0), 0, td, bd, (-1, -.44, .44, 1)), ((0, -1), 1, tw, bw, (-1, 0, 1)), ((-1, 0), 0, td, bd, (-1, -.44, .44, 1)), ((0, 1), 1, tw, bw, (-1, 0, 1))):
        nx, nz = -dz, dx; ht, hb = (tw - r, bw - r) if l == 0 else (td - r, bd - r)
        for i, (a, b) in enumerate(zip(U, U[1:])):
            for t in lin(0, 1, nb + 1)[:-1] if i < len(U) - 2 else lin(0, 1, nb + 1):
                u = a + (b - a) * t
                if t == 0: posts.append(len(P))
                P.append(((dx * u * hb + nx * cb, dz * u * hb + nz * cb), (dx * u * ht + nx * ct, dz * u * ht + nz * ct), (nx, nz), sn(pi * t) ** .8 if 0 < t < 1 else 0))
        posts.append(len(P) - 1)
        for a in lin(0, pi / 2, na + 1)[1:-1]:                                                # round the corner, clockwise seen from above
            c, s = cs(a), sn(a); n = (nx * c + dx * s, nz * c + dz * s); e = lambda h, cc: (dx * h + nx * cc - n[0] * 0 - nx * r + n[0] * r, dz * h + nz * cc - nz * r + n[1] * r); P.append((e(hb, cb), e(ht, ct), n, 0))
    return [A(q) for q in zip(*P)], posts
@shape(mid=True)
def laundry_cart(m, lite):
    y0, y1 = .2, .86; (Bt, Tp, N, sw), posts = outline(2 if lite else 6, 2 if lite else 4); sg = 5 if lite else 7; ST_ = 'Steel|.95,.97,1'
    def bag(v, o=0, k=1): return np.c_[Bt * (1 - v) + Tp * v + N * (o + k * .020 * sw[:, None] * sn(pi * min(v * 1.05, 1)) ** .7 - .010), np.full(len(sw), y0 + (y1 - y0) * v)][:, [0, 2, 1]]
    # canvas bag that swells between the wires, seam line near the bottom, a blue cuff turned over the rim
    V_ = [0, .10, .40, .72, .97] if lite else [0, .05, .12, .28, .45, .62, .80, .97]; m.grid(CV, [bag(v) - (np.c_[N[:, 0], 0 * sw, N[:, 1]] * .02 if v == 0 else 0) for v in V_], True, ang=85)
    f = bag(0) - np.c_[N[:, 0], 0 * sw, N[:, 1]] * .02; k_ = len(f); c = f.mean(0); m.tris(CV, [(f[i], f[(i + 1) % k_], c + [0, .004, 0]) for i in range(k_)], [[(p[0], p[2]) for p in (f[i], f[(i + 1) % k_], c)] for i in range(k_)], 60)
    rim = lambda o, y, q=0: np.c_[Tp[:, 0] + N[:, 0] * (o + q * sw), np.full(len(sw), y), Tp[:, 1] + N[:, 1] * (o + q * sw)]
    m.grid(NAVY, [rim(o, y, q)[::-1] for o, y, q in (((-.020, .80, 0), (-.014, .874, 0), (.010, .882, 0), (.021, .866, 0), (.023, .785, .006)) if lite else ((-.020, .79, 0), (-.018, .862, 0), (-.006, .882, 0), (.010, .884, 0), (.021, .870, 0), (.022, .83, .002), (.024, .784, .007)))][::-1][::-1], True, ang=80, flip=True)
    if not lite: m.grid('Canvas|.92,.88,.78', [rim(.0253, .799, .0066), rim(.0250, .809, .0052)], True, ang=80)
    # print on the front and on the back
    j = [i for i in range(len(sw)) if N[i][1] > .99]
    def on(s):
        def at(x, y): v = (y - y0) / (y1 - y0); hx = .44 * ((.56 - .06) * v + (1.12 * .45 - .06) * (1 - v)); t = np.clip(abs(x) / hx, 0, 1); b = np.interp(t, np.abs(lin(-1, 1, 7)[3:]), sn(pi * lin(.5, 1, 4)) ** .8) if not lite else 1 - t; return (s * x, y, s * (.72 * .43 * (1 - v) + .36 * v - .010 + .020 * b * sn(pi * min(v * 1.05, 1)) ** .7 + .0025))
        return at
    for s in (1, -1): write(m, 'Canvas|.09,.17,.40', 'LINEN', 0, .595, .100, on(s), .17, .2)
    # frame: rails, uprights with an elbow under the bag, cross bars
    ro = lambda v, o: [(Bt[i] * (1 - v) + Tp[i] * v + N[i] * o) for i in range(len(sw)) if sw[i] == 0]; ring = lambda y, v, o, r: m.tube(ST_, [(p[0], y, p[1]) for p in ro(v, o)], r, sg, True)
    ring(y0 - .004, 0, .012, .014); ring(.52, .485, .013, .008 if lite else .0085)
    for i in posts:
        g = lambda v, o: (Bt[i][0] * (1 - v) + Tp[i][0] * v + N[i][0] * o, y0 + (y1 - y0) * v, Bt[i][1] * (1 - v) + Tp[i][1] * v + N[i][1] * o); rod(m, ST_, [g(0, .012), g(.93, .012)], .0075, 4 if lite else 6, (0, 0), up=(.3, 0, 1), turn=pi / 4)
    for z in (-1, 1): bx(m, ST_, 0, y0 - .012, z * .26, .98, .022, .040, 'xXY' if lite else 'Y')
    # push handles on both ends, black sleeves, clamps
    for s in (-1, 1):
        X = s * .583; P = [(X - s * .010, .66, -.22), (X, .88, -.22), (X + s * .006, .955, -.215), (X + s * .012, .990, -.185), (X + s * .012, .990, .185), (X + s * .006, .955, .215), (X, .88, .22), (X - s * .010, .66, .22)]; rod(m, ST_, P, .0135, sg + 1, (1, 1), up=(1, .01, 0)); m.cyl('Black', X + s * .012, .990, 0, .0165, .27, 6 if lite else 10, 'z')
        for z in (-.22, .22):
            for y in (.69, .755): bx(m, 'Steel|.62,.64,.66', X - s * .012, y, z, .030, .022, .042, 'x' if s > 0 else 'X')
    for x in (-1, 1):
        for z in (-1, 1): castor(m, x * .448, z * .262, .070, y0 - .022, z, brake=z > 0, n=10 if lite else 18, w=.034, metal='Steel')
    # the wash
    with m.part('sheets', (0, y1, 0)):
        n, k = (18, 6) if lite else (38, 13); m.grid('Linen|.92,.90,.86', [[(x, .796 - (0 if abs(x) > .5 or abs(z) > .3 else .035 * ridge(9 * x + 5 * z) + .02 * ridge(13 * z - 4 * x)), z) for x in lin(-.545, .545, 7 if lite else 17)] for z in lin(.345, -.345, 5 if lite else 11)], ang=80)      # the underside is seen when somebody lifts the wash
        for i, (x, y, z, rx, rz, h, c, a) in enumerate(((-.335, .865, -.10, .205, .205, .115, WHITE, .3), (.345, .865, .06, .195, .215, .105, WHITE, 1.2), (.05, .87, -.13, .24, .175, .145, IVORY_, -.3), (-.10, .87, .14, .225, .165, .125, WHITE, .5), (.36, .865, -.18, .165, .135, .100, SKY, .2), (-.39, .835, .16, .15, .135, .060, ROSE, -.5), (.13, .90, .10, .165, .150, .125, WHITE, 2.0))): bundle(m, x, y, z, rx, rz, h, c, i + 11, n, k, a, sink=.62, low=.800)
        over = lambda l: [(.17, .945), (.30, .925), (.375, .900), (.394, .872), (.396, .80), (.397, .88 - l * .55), (.398, .88 - l)]
        nc = 5 if lite else 13; hang(m, -.375, .22, over(.36), ((.60, WHITE), (.67, BLUE), (.71, WHITE), (.78, BLUE), (1, WHITE)) if not lite else ((.62, WHITE), (.76, BLUE), (1, WHITE)), nc, 2)
        hang(m, .345, .20, over(.23), ((1, IVORY_),), nc, 5); hang(m, -.12, .30, over(.30), ((.74, WHITE), (.86, ROSE), (1, WHITE)), nc, 8, -1)

# ---------- towel cart: the teak cabinet of carts.py, everything on it is new
def folded(m, x, y, z, w, t, d, a, tint, stripe, dz=0):
    """a bath towel folded over twice: two soft rolls at the front, plump top, ends that show the layers"""
    f = d / 2; P = [(f - .020, 0), (f - .004, .13), (f - .003, .36), (f - .022, .50), (f - .003, .64), (f - .004, .87), (f - .022, 1.0), (0, 1.05), (-f + .012, .97), (-f + .008, 0)]; c, s = cs(np.radians(a)), sn(np.radians(a)); X = [(-w / 2, .86), (-w / 2 + .012, 1), (-w * .30, 1.02), (-w * .20, 1.02), (w / 2 - .012, 1), (w / 2, .86)]; R = []
    for xx, k in X: R.append([(x + xx * c + q * s, y + t * (.5 + (v - .5) * k), z - xx * s + q * c + dz) for q, v in P])
    for i, k in enumerate((tint, tint, stripe, tint, tint)): Q = [[R[i][j], R[i + 1][j], R[i + 1][j + 1], R[i][j + 1]] for j in range(9)]; put(m, f'Linen|{k}', Q, 'x', ang=85)
    dk = 'Linen|' + ','.join(f'{float(v) * .86:.2f}' for v in tint.split(','))
    for r, sg in ((R[0], 0), (R[-1], 1)): q = [[r[0], r[1], r[2], r[9]], [r[2], r[3], r[4], r[9]], [r[4], r[8], r[9], r[9]], [r[4], r[5], r[6], r[8]], [r[6], r[7], r[8], r[8]]]; put(m, dk, q if sg else [p[::-1] for p in q], 'x', ang=10)
def rolled(m, x, y, z, r, d, tint, seed):
    """a hand towel rolled up, end towards +z with the spiral showing"""
    n = 8; ph = seed * 1.3; ring = lambda k, zz: [(x + r * k * sn(t + ph), y + r * k * cs(t + ph), z + zz) for t in np.arange(n) / n * 2 * pi][::1]
    loft(m, f'Linen|{tint}', [ring(.97, -d / 2), ring(1, -d / 2 + .02), ring(1, d / 2 - .014), ring(.90, d / 2)], (1, 0), ang=80); loft(m, f'Linen|{tint}', [ring(.90, d / 2), ring(.02, d / 2 - .004)], (0, 0), out=(0, 0, 1), ang=30)
    t = lin(0, 4.1 * pi, 12); q = r * (.90 - .80 * t / t[-1]); w = .0035; P = lambda e: np.c_[x + (q + e) * sn(t + ph), y + (q + e) * cs(t + ph), z + d / 2 + .001 - .003 * t / t[-1]]; m.grid('Linen|' + ','.join(f'{float(v) * .50:.2f}' for v in tint.split(',')), [P(-w), P(w)], ang=30)
@shape()
def towel_cart(m, lite=0):
    carts.towel_cart_cabinet(m); z = .35; B = 'Brass'
    # brass: corner guards, a kick strip, a crest on each door
    for sx in (-1, 1):
        for y in (.175, .845):
            for q, l, f in ((0, .65, .35), (90 * sx, .35, .65)):
                with turn(m, 0, 0, 0, q): e = (1 if q <= 0 else -1) if q else sx; e = sx if q == 0 else -1 if sx > 0 else 1; e = sx if q == 0 else (-1 if q > 0 else 1); xa, xb = sorted((e * (l + .0015), e * (l - .055))); bx(m, B, (xa + xb) / 2, y, f + .001, .056, .055, .004, 'zy')
    for s in (-1, 1): [leaf(m, s * .292, .565, z - .0055, i * pi / 4 + pi / 2, .056 if i % 2 == 0 else .036, .011) for i in range(8)]
    bx(m, B, 0, .152, z + .001, 1.16, .012, .003, 'zxX')
    # folded bath towels left and right, a pyramid of rolled hand towels between them, soap and bottles in front
    y = .9455; r = np.random.default_rng(4)
    for x, n, c, s, w in ((-.455, 3, WHITE, BLUE, .36), (.455, 3, WHITE, BLUE, .36)):
        q = y
        for j in range(n): t = (.098, .104, .100)[j]; folded(m, x + r.uniform(-.006, .006), q, -.010, w - .010 * j, t, .50 - .014 * j, r.uniform(-2, 2), IVORY_ if (j == 1) == (x < 0) else c, '.70,.50,.24' if (j == 1) == (x < 0) else s, r.uniform(-.004, .004)); q += t * .985
    R = .062
    for i, (a, b) in enumerate(((-1, 0), (0, 0), (1, 0), (-.5, 1), (.5, 1), (0, 2))): rolled(m, a * R * 2.02, y + R * .98 + b * R * 1.72, -.060, R, .34 + .012 * (i % 3), (WHITE, SKY, WHITE, SKY, WHITE, WHITE)[i], i)
    for i, c in enumerate(('.80,.62,.28', '.36,.55,.50', '.80,.62,.28')): x = -.10 + i * .055; m.lathe(f'Linen|{c}', [(.0175, 0), (.0185, .055), (.008, .068)], 6, x, y, .235, ang=45); m.lathe(B, [(.0095, .066), (.0095, .084), (0, .085)], 5, x, y, .235, ang=40)
    for i in range(2): m.box('Linen|1,.96,.84', .095, y + .010 + i * .019, .235, .070, .018, .046, .006)

# ---------- roll cage
def sack(m, x, y, z, r, h, tint, band, seed, n):
    """a full laundry bag, tied at the neck, the free cloth standing up like a rosette"""
    g = np.random.default_rng(seed); t = np.arange(n) / n * 2 * pi; ph = g.random(4) * 6; rows = []; alt = np.where(np.arange(n) % 2, 1, -1)
    for f, v, fold in ((.62, 0, 0), (.95, .10, .01), (1.04, .34, .015), (.96, .60, .03), (.66, .80, .10), (.16, .90, .22), (.15, .925, .20), (.44, 1.0, .20)):
        k = 1 + fold * alt + .05 * sn(2 * t + ph[0] + v) + .035 * sn(3 * t + ph[1] + 2 * v); rows.append(np.stack([x + r * f * k * sn(t), y + h * (v + .012 * sn(2 * t + ph[2]) * (0 < v < .8)), z + r * f * k * cs(t)], 1))
    for a, b, c in ((0, 3, tint), (2, 4, band), (3, 6, tint), (5, 7, band if n > 14 else '.62,.42,.22'), (6, 8, tint)):
        L = rows[a:b + (a == 0) * 0]
        if len(L) > 1: m.grid(f'Canvas|{c}', L, True, ang=75)
    m.grid(f'Canvas|{tint}', [rows[7], np.c_[(rows[7][:, 0] - x) * .15 + x, np.full(n, y + h * .93), (rows[7][:, 2] - z) * .15 + z]], True, ang=75)
def label(m, x, y, z, w=.13, h=.085):
    P = 'Canvas|1,1,.95'; frame_ = lambda x0, x1, a, b, c, q: put(m, c, [[(x + x0 * w, y + a * h, z + q), (x + x1 * w, y + a * h, z + q), (x + x1 * w, y + b * h, z + q), (x + x0 * w, y + b * h, z + q)]]); frame_(0, 1, 0, 1, 'Linen|1,1,1', .001); K = 'Linen|.10,.10,.12'
    [frame_(a, b, .10, .48, K, .002) for a, b in ((.08, .13), (.17, .19), (.24, .31), (.35, .37), (.42, .46), (.51, .58), (.62, .64), (.69, .76))]; frame_(.08, .62, .78, .86, K, .002); frame_(.08, .46, .62, .69, K, .002); frame_(.80, .94, .60, .88, 'Linen|.75,.15,.12', .002)
@shape(mid=True)
def roll_cage(m, lite):
    service.roll_cage_frame(m, lite); z0 = .38; C = service.carton
    # two cartons on the left, a third one and a tied laundry bag on the right
    C(m, -.27, .232, -.02, .50, .328, .55, 0); C(m, -.262, .564, -.03, .47, .300, .50, 3, tape=True); C(m, .30, .232, -.16, .46, .278, .33, -2)
    label(m, -.20, .395, .2575); 
    with turn(m, -.262, .564, -.03, 3): label(m, .05, .16, .2525)
    sack(m, .295, .232, .165, .165, .40, '1,.97,.88', '.17,.31,.72', 5, 12 if lite else 20)
    with m.part('gate', (-.58, 0, z0)):                                                                      # a nylon strap across the front, hooked to both sides, with its ratchet
        y, zz = .985, z0 + .008; O = 'Canvas|1,.52,.16'; k = 5 if lite else 9; m.grid(O, [[(x, y + e - .018 * (1 - (x / .56) ** 2), zz + .006) for x in lin(-.555, .545, k)] for e in (-.020, .020)], ang=60)
        with m.at(.26, y - .014, zz + .008): bx(m, 'Steel|.70,.72,.74', 0, 0, .008, .085, .058, .012, 'z'); rod(m, 'Steel|.55,.57,.60', [(-.02, -.032, .018), (-.02, .032, .018)], .010, 5 if lite else 8, (1, 1)); bx(m, 'Steel|.60,.62,.65', .022, 0, .020, .050, .044, .006, 'z')
        put(m, O, [[(.150, y - .040, zz + .009), (.186, y - .040, zz + .009), (.180, y - .235, zz + .012), (.144, y - .232, zz + .012)]])
    with m.part('sheets', (0, 0, 0)):
        nx, nz = (19, 15) if lite else (31, 23); drapery(m, nx, nz, lite); n, k = (16, 6) if lite else (24, 9)
        bundle(m, .30, .56, -.17, .20, .155, .15, SKY, 23, n, k, .2, sink=.35, shut=True); bundle(m, -.275, .925, -.05, .215, .20, .085, WHITE, 31, n, k, .8, sink=.30)
def drapery(m, nx, nz, lite):
    """one sheet over the two cartons on the left: tight on the lid, hanging in cones from the edges, a blue border along the hem"""
    x0, x1, z_0, z_1, top = -.515, -.005, -.30, .235, .885; u, v = np.meshgrid(lin(-1, 1, nx), lin(-1, 1, nz)); cx, cz = (x0 + x1) / 2, (z_0 + z_1) / 2; hx, hz = (x1 - x0) / 2, (z_1 - z_0) / 2; hem = .255
    U, V_ = u * (hx + hem), v * (hz + hem); ex, ez = np.maximum(np.abs(U) - hx, 0), np.maximum(np.abs(V_) - hz, 0); d = np.hypot(ex, ez); w = U + 1.7 * V_
    fold = (ridge(U * 11 + .6) * (ez > ex) + ridge(V_ * 11 + 1.1) * (ex >= ez)) * np.clip(d / hem, 0, 1) ** .8; corner = np.minimum(ex, ez) / hem
    out = .012 * np.minimum(d / .03, 1) + .030 * fold + .035 * corner; sx, sz = np.sign(U) * (ex > 0), np.sign(V_) * (ez > 0); l = np.maximum(np.hypot(sx * ex, sz * ez), 1e-6)
    X = cx + np.clip(U, -hx, hx) + sx * ex / l * out; Z = cz + np.clip(V_, -hz, hz) + sz * ez / l * out; r = np.random.default_rng(6); soft = np.zeros_like(U)
    for i in range(5): ph = r.random() * 6; q = r.random() * pi; soft += .008 * ridge((U * cs(q) + V_ * sn(q)) * (7 + 7 * r.random()) + ph)
    Y = top + soft * (d == 0) + .012 * (d == 0) - d * (1 + .10 * sn(U * 9 + V_ * 7)); X = np.clip(X, -.560, .10); Z = np.clip(Z, -.355, .345); G = np.dstack([X, Y, Z])[::-1]
    m.grid('Linen|1,1,.98', G, ang=80)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, mid, kw = S[n]
        for lite in (0, 1) if mid else (0,):
            m = Back(n); f(m, lite); p = os.path.join(ROOT, DIR, n + '_mid' * lite + '.glb'); tri, size = m.save(p, **kw); print(f'{n + "_mid" * lite:20s}{tri:6d} tris {os.path.getsize(p):8d} B {size}', flush=True)
            if not lite: I['categories'][DIR]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
