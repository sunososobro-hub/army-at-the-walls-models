"""Cargo crates, luggage pile and round ceiling lamp (+ light copy) of the liner (#283). python3 tools/cruise/freight.py [name ...]
Same origin, outer size, node names, pivots and material names as the set before (service.py, shapes.py); `Name|r,g,b` paints with vertex colour, see service.py.
Pictures: freight_tex.py; places on them: freight_uv.py. The game draws ceiling_lamp_mid; it lights `Lamp` until it is flat white, so the lamp is told by its metal and by the darker `Amber` panes."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from service import *
from freight_uv import MARKS, SKIN, M as SHEET
S.clear()
MATS['Plank'] = dict(c='crate_pine_c', n='crate_pine_n', r=.88, m=1); MATS['Marks'] = dict(c='freight_marks_c', r=.8); MATS['Straw'] = dict(c='canvas_c', r=.95, m=.3, col=(1, .78, .40), two=1)
MATS['CaseSkin'] = dict(c='case_skin_c', n='case_skin_n', r=.56); MATS['Amber'] = dict(col=(.42, .20, .05), r=.3, em=(.66, .27, .05))
def shape(d, mid=False, **kw):
    def g(f): S[f.__name__] = (d, f, mid, kw); return f
    return g
class Freight(Svc):
    LIFT = dict(Marks=.45, CaseSkin=0)
    def bake(s, **kw):
        out = super().bake(**kw); q = 0
        for mats in out.values():
            for b in mats: f = s.LIFT.get(b, .3 if b == 'Brass' and s.name == 'ceiling_lamp' else 0); c = s.rgb[q]; s.rgb[q] = c + f * (c / np.maximum(c.max(1, keepdims=True), 1e-6) - c) if b != 'CaseSkin' else hide(c); q += 1
        return out
    def save(s, path, **kw):
        r = super().save(path, **kw); b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; J = json.loads(b[20:20 + n]); rest = b[20 + n:]
        for i in J.get('images', []): i['uri'] = i['uri'].replace('freight_marks_c.jpg', 'freight_marks_c.png')
        if DIRS.get(s.name) == 'lighting':
            for i in J.get('images', []): i['uri'] = i['uri'].replace('../../tex', '../tex')
        for q in J['materials']:
            if q['name'] == 'Marks': q.update(alphaMode='MASK', alphaCutoff=.45)
        j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20 + len(j) + len(rest)) + struct.pack('<I4s', len(j), b'JSON') + j + rest); return r
DIRS = {}
def hide(c):
    """a big stitched panel has four corners only: half of its baked shadow is lifted, or one dark corner smears over the whole side"""
    T = A([[float(v) for v in k.split(',')] for k in COLS]); u = lambda q: q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9); t = T[(u(c) @ u(T).T).argmax(1)]; return .5 * c + .5 * t
def mark(m, k, x, y, z, w, a=0, tone='1,1,1'):
    """one stencil or label of the sheet, w wide, centre at x, y, facing +z"""
    x0, y0, x1, y1 = MARKS[k]; h = w * (y1 - y0) / (x1 - x0); u0, u1, v0, v1 = x0 / SHEET, x1 / SHEET, 1 - y1 / SHEET, 1 - y0 / SHEET
    with m.at(x, y, z, rot('z', a)): m.quads(f'Marks|{tone}', [[(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]], [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]])

# ---------- cargo crates: every board is its own piece, each with its own knots and its own age
def board(m, x, y, z, w, h, t, a=0, ends=True, tone=1, ch=.004, pick=None, cut=0):
    """a sawn plank facing +z, back at z; w along x, h along y, turned by `a` degrees; `cut`: its right end is broken off"""
    long = w >= h; L, B = max(w, h), min(w, h); r = m.rng; j = r.integers(8) if pick is None else pick; k = min(1, .995 / L); v0 = r.random() * (1 - L * k); q = min(.115, B); c0 = j / 8 + .005 + r.random() * (.115 - q); fl = r.choice((-1, 1))
    uv = lambda p, dz: (c0 + (fl * p[1 if long else 0] / B + .5) * q, v0 + (p[0 if long else 1] / L + .5) * L * k + dz); g = tone * r.uniform(.78, 1); mat = f'Plank|{g:.2f},{g * .98:.2f},{g * .95:.2f}'
    O = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]; I = [(p * (1 - 2 * ch / w), q_ * (1 - 2 * ch / h)) for p, q_ in O]
    with m.at(x, y, z, rot('z', a) if a else None):
        if cut:                                                                               # splinters
            T = [(w / 2 - (.0 if i % 2 else cut * f), -h / 2 + h * i / 6) for i, f in enumerate((.5, 0, 1., 0, .7, 0, .3))]; P = [(-w / 2, h / 2), (-w / 2, -h / 2)] + T; F = [(*p, t) for p in P]; K = [(*p, 0) for p in P]; mid = (-w / 4, 0, t)
            m.tris(mat, [(mid, F[i], F[(i + 1) % len(F)]) for i in range(len(F))], [[uv(mid, 0), uv(F[i], 0), uv(F[(i + 1) % len(F)], 0)] for i in range(len(F))], 10)
            m.quads('Plank|.95,.85,.66', [[K[i], K[(i + 1) % len(K)], F[(i + 1) % len(F)], F[i]] for i in range(1, len(F))], [[uv(K[i], 0), uv(K[(i + 1) % len(K)], 0), uv(K[i], .02), uv(K[i], .02)] for i in range(1, len(F))], 10); return
        F = [(*p, t) for p in I]; E = [(*p, t - ch) for p in O]; K = [(*p, 0) for p in O]; Q, U = [F], [[uv(p, 0) for p in F]]
        for i in range(4):
            e = (i % 2 == 1) == long                                                              # end grain side
            if e and not ends: continue
            n = (i + 1) % 4; Q += [[E[i], E[n], F[n], F[i]], [K[i], K[n], E[n], E[i]]]; U += [[uv(p, 0) for p in Q[-2]], [uv(E[i], 0), uv(E[n], 0), uv(E[n], .02), uv(E[i], .02)]]
        m.quads(mat, Q, U, 25)
NAIL = 'Iron|.62,.52,.46'
def corner(m, w, h, d, s=.085, t=.004):
    """folded steel over the four upper corners"""
    for a in (0, 90, 180, 270):
        W_, D_ = (w, d) if a % 180 == 0 else (d, w); I = 'Iron|.80,.76,.74'
        with m.at(0, h / 2, 0, rot('y', a)):
            x, z = W_ / 2 + t, D_ / 2 + t; flat(m, I, [(x - s, .004), (x - s, -s * .45), (x - s * .45, -s), (x, -s), (x, .004)], z); put(m, I, [[(x, -s, z), (x, -s, z - s * .45), (x, -s * .45, z - s), (x, -s * .45, z - s)], [(x, -s, z), (x, -s * .45, z - s), (x, .004, z - s), (x, .004, z)], [(x - s, .004, z), (x, .004, z), (x, .004, z - s), (x - s * .4, .004, z - s * .4)]], ang=10)
            for u, v in ((.70, .22), (.22, .72), (.22, .22)): bolt(m, 'Iron|1,.98,.95', x - s * u, -s * v, z, .0085, .005, 5)
def crate(m, w, h, d, style, rows, tone, ages, core=True):
    """dark core, planks on it, battens on the planks; w x h x d is the outer size, origin in the middle; `ages` = which boards of the picture"""
    t, b = .02, .022; R = m.rng; p = lambda: ages[R.integers(len(ages))]; core and bx(m, 'Plank|.10,.08,.07', 0, 0, 0, w - 2 * (t + b) + .01, h - .05, d - 2 * (t + b) + .01, 'y')
    for a in (0, 90, 180, 270):
        W_, D_ = (w, d) if a % 180 == 0 else (d, w); z = D_ / 2 - t - b; iw = W_ - 2 * b; full = 0 if a % 180 == 0 else 2 * b
        with turn(m, 0, 0, 0, a):
            if style == 'V':
                n = max(3, round(iw / .125)); g = iw / n; [board(m, -iw / 2 + (i + .5) * g, 0, z, g - R.uniform(.004, .009), h - .012, t, tone=tone, pick=p()) for i in range(n)]
                for s in (-1, 1): y = s * (h / 2 - .05); board(m, 0, y, z + t, W_ - full, .10, b, tone=tone, pick=p()); [nail(m, NAIL, -iw / 2 + (i + .5) * g, y + (.02 if i % 2 else -.02), z + t + b, .007) for i in range(n)]
            else:
                g = h / rows; lo = 0
                for i in range(rows):
                    hh = g - (R.uniform(.005, .010) if style != 'S' else .034); y = -h / 2 + (i + .5) * g
                    if style == 'S' and a == 0 and i == 1: c = iw * .40; board(m, -iw / 2 + c / 2, y, z, c, hh, t, a=-2.5, tone=tone, pick=p(), cut=.055); continue             # somebody has had a look inside
                    board(m, 0, y, z, iw, hh, t, a=R.uniform(-.3, .3), tone=tone, pick=p())
                c = .10 if w > 1 else .075
                for s in (-1, 1):
                    x = s * ((W_ - full) / 2 - c / 2); board(m, x, 0, z + t, c, h, b, tone=tone, pick=p()); [nail(m, NAIL, x + (.018 if i % 2 else -.018), -h / 2 + (i + .5) * g, z + t + b, .007) for i in range(rows) if a != 180]
                if style == 'X':
                    L = W_ - 2 * c - full - .004
                    for s in (-1, 1): board(m, 0, s * (h / 2 - .05), z + t, L, .10, b, tone=tone, pick=p())
                    if a: hh = h - .2; an = np.degrees(np.arctan2(hh - .07, L - .06)); board(m, 0, 0, z + t, np.hypot(L, hh) - .13, .085, b - .003, a=an, tone=tone, pick=p())
    with m.at(0, h / 2 - t - .004, 0, rot('x', -90)):
        n = max(3, round(d / .15)); g = d / n; [board(m, 0, -d / 2 + (i + .5) * g, 0, w - R.uniform(.010, .024), g - R.uniform(.004, .010), t + R.uniform(-.0015, .0015), a=R.uniform(-.35, .35), tone=tone, pick=p()) for i in range(n)]
def band(m, x, w, h, d):
    """steel strapping pulled tight round a crate from front to back, with its crimped seal"""
    y, z, e = h / 2 + .0015, d / 2 + .0015, w / 2; I = 'Iron|.95,.97,1'; put(m, I, [[(x - e, -y, z), (x + e, -y, z), (x + e, y, z), (x - e, y, z)], [(x - e, y, z), (x + e, y, z), (x + e, y, -z), (x - e, y, -z)], [(x + e, -y, -z), (x - e, -y, -z), (x - e, y, -z), (x + e, y, -z)]]); bx(m, I, x, .02, z + .002, w + .008, .042, .006, 'z')
@shape('furniture/service')
def cargo_crates(m, lite=0):
    GREY, FRESH, MIXED = (1, 3, 6, 1, 0), (2, 5, 5, 2, 0), (0, 2, 4, 7, 3)
    with m.at(-.02, .4475, 0):
        crate(m, 1.43, .875, 1.235, 'X', 5, .95, MIXED); z = .6175 - .022 + .003; corner(m, 1.43, .875, 1.235, .11)
        mark(m, 'h7', -.04, .215, z, .52); mark(m, 'kg', -.05, .085, z, .40); mark(m, 'glass', -.46, .06, z, .15); mark(m, 'up', .43, .09, z, .27); mark(m, 'hold', .40, -.17, z, .26); mark(m, 'dry', -.40, -.215, z, .30); mark(m, 'bill', .03, -.155, z + .001, .20, 4)
        for x, y in ((-.055, -.03), (.115, -.02)): nail(m, 'Iron|1,1,1', x, y, z + .002, .005)
        with turn(m, 0, 0, 0, 180): mark(m, 'h7', -.1, .22, z, .40)
        for a in (0, 180):                                                                     # skids
            for x in (-.5, 0, .5):
                with turn(m, 0, -.4375, 0, a): bx(m, 'Wood', x, -.005, .56, .12, .01, .1, 'yYz')
    with turn(m, -.25, 1.25, 0, 8):
        crate(m, .81, .70, .90, 'V', 0, .95, GREY); z = .45 - .022 + .003; [band(m, x, .022, .70, .90) for x in (-.27, .27)]; mark(m, 'bev', 0, .155, z, .46); mark(m, 'up', .115, -.09, z, .20); mark(m, 'fragile', -.115, -.02, z + .001, .215, -5); mark(m, 'hold', -.12, -.17, z, .17)
        for s in (-1, 1):                                                                      # rope handles, knotted behind the boards
            with turn(m, 0, 0, 0, 90 * s): rod(m, 'Straw|.80,.74,.66', [(-.13, .10, .383), (-.12, .05, .420), (-.06, .012, .428), (.06, .012, .428), (.12, .05, .420), (.13, .10, .383)], .0125, 5, (0, 0), up=(0, 0, 1)); [bolt(m, 'Plank|.2,.15,.1', x, .10, .3845, .022, .001, 6) for x in (-.13, .13)]
    with turn(m, .42, 1.15, .1, -12): crate(m, .52, .5, .615, 'H', 4, 1.0, FRESH); corner(m, .52, .5, .615, .07); z = .3075 - .022 + .003; mark(m, 'c18', 0, .07, z, .22); mark(m, 'wet', .09, -.095, z, .12); mark(m, 'glass', -.08, -.095, z, .08)
    with turn(m, -.2, 1.78, 0, 20):
        crate(m, .56, .36, .61, 'S', 3, .95, FRESH, core=False); z = .305 - .022 + .003; mark(m, 'dry', .06, -.125, z, .24)
        r = np.random.default_rng(4); n = 14; a = np.arange(n) / n * 2 * pi; ST = 'Straw|.80,.76,.66'                       # straw packing
        sq = lambda e: np.sign(e) * np.abs(e) ** .45; R = [[(.225 * sq(cs(q)) * k + r.uniform(-.010, .010), y + r.uniform(-.012, .012), .215 * sq(sn(q)) * k + r.uniform(-.010, .010)) for q in a] for y, k in ((-.15, 1), (-.08, .97), (0, 1), (.07, .96), (.125, .9))]; loft(m, 'Straw|.42,.36,.27', R, (0, 0), ang=20, k=.12)
        for i in range(120):
            f = r.random() < .74; u = r.uniform(-.20, .22); y = r.choice((-.065, .06, 0.0 if f else .055)) + r.uniform(-.03, .03); L = r.uniform(.05, .12); t = r.uniform(-1, 1); g = r.uniform(.75, 1); w = .0028; p = A([u, y, .212 if f else .235]); e = p + A([L * sn(t * 2.2), L * .35 * cs(t * 5), r.uniform(.010, .036)])
            with turn(m, 0, 0, 0, 0 if f else 90 * r.choice((-1, 1))):
                if not f: p[2] -= .02; e[2] -= .02
                m.tris(f'Straw|{g:.2f},{g * .95:.2f},{g * .8:.2f}', [(p + [0, -w, 0], e, p + [0, w, 0]), (p + [w, 0, 0], e, p + [-w, 0, 0])], np.full((2, 3, 2), .3), 1)
        for x, y, c in ((.035, .012, '.045,.075,.03'), (.115, -.010, '.045,.075,.03'), (.185, .016, '.085,.035,.015')):                                     # bottle necks
            m.lathe(f'Straw|{c}', [(.038, .19), (.038, .222), (.032, .236), (.016, .254), (.0145, .264)], 8, x, y, 0, rot('x', 90), ang=60); m.lathe('Straw|.30,.03,.03', [(.0155, .258), (.0165, .264), (.0160, .284), (.0148, .289), (0, .289)], 8, x, y, 0, rot('x', 90), ang=50)

# ---------- luggage
def uvr(k, f=(0, 0, 1, 1)): x0, y0, x1, y1 = SKIN[k]; x0, y0, x1, y1 = x0 + 2, y0 + 2, x1 - 2, y1 - 2; g = lambda a, b: ((x0 + a * (x1 - x0)) / SHEET, 1 - (y1 - b * (y1 - y0)) / SHEET); return [g(f[0], f[1]), g(f[2], f[1]), g(f[2], f[3]), g(f[0], f[3])]
def skin(m, col, rings, faces, r, lid=False):
    """hide over rounded rectangles: `faces` = stitched panel for front / side of the tall band, plain hide on the rounded corners"""
    N = len(rings[0]); n = N // 4; Q, U = [], []; tall = int(np.argmax([abs(b[0][1] - a[0][1]) for a, b in zip(rings, rings[1:])])); x0, y0, x1, y1 = SKIN['plain']; K = SHEET / .8
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        for j in range(N):
            q = [a[j], a[(j + 1) % N], b[(j + 1) % N], b[j]]; Q.append(q); side = j % n == n - 1
            if side and i == tall: U.append(uvr(faces[0 if j // n % 2 else 1])); continue
            L = np.linalg.norm(A(q[1]) - q[0]) * K; H_ = np.linalg.norm(A(q[3]) - q[0]) * K; o = m.rng.random(2) * [max(0, x1 - x0 - L), max(0, y1 - y0 - H_)]; L, H_ = min(L, x1 - x0), min(H_, y1 - y0); U.append([((x0 + o[0] + u) / SHEET, 1 - (y0 + o[1] + v) / SHEET) for u, v in ((0, 0), (L, 0), (L, H_), (0, H_))])
    m.quads(f'CaseSkin|{col}', Q, U, 50)
    if lid:
        T = A(rings[-1]); lo, hi = T.min(0), T.max(0); u = uvr('a'); g = lambda p: (u[0][0] + (p[0] - lo[0]) / (hi[0] - lo[0]) * (u[1][0] - u[0][0]), u[0][1] + (hi[2] - p[2]) / (hi[2] - lo[2]) * (u[2][1] - u[0][1])); m.tris(f'CaseSkin|{col}', [(T[0], T[i], T[i + 1]) for i in range(1, N - 1)], [[g(T[0]), g(T[i]), g(T[i + 1])] for i in range(1, N - 1)], 50)
def case(m, w, h, d, col, pipe, seam=.62, strap=None, caps='Dark', keep='Dark', r=.036, tag=None):
    """a suitcase on its bottom, y from 0: stitched hide, piping at the seam, moulded corners with rivets, belts with buckles or two catches, handle, address tag"""
    ys = h * seam; n = 3; ring = lambda i, y, q=n: [(a, y, b) for a, b in rloop(w / 2 - i, d / 2 - i, r - min(i, .02), q)]
    skin(m, col, [ring(.012, 0), ring(0, .014), ring(0, ys - .012)], ('b', 'a'), r); skin(m, col, [ring(-.002, ys - .012), ring(-.002, h - .026), ring(.006, h - .007), ring(.024, h)], ('c', 'b'), r, True)
    loft(m, pipe, [ring(-.001, ys - .022), ring(-.0075, ys - .0125), ring(-.001, ys - .003)], (0, 0), ang=50)
    for a, b in ((1, 1), (-1, 1), (1, -1), (-1, -1)):                                          # moulded corners
        for low in (0, 1):
            if low and b < 0: continue
            i, o, q, c = .016 if not low else .012, .0035, .072, r * .8; yt, y1, yb, ye = (h + o - .001, h - .018, h - .072, h - .046) if not low else (0, .014, .072, .046); X, Z = w / 2 + .002 + o, d / 2 + .002 + o; e2 = c * .29
            L = lambda e, *y: [(a * u, t, b * v) for (u, v), t in zip(((X - q, Z - e), (X - e - c, Z - e), (X - e - e2, Z - e - e2), (X - e, Z - e - c), (X - e, Z - q)), y)]; J = [L(0, ye, yb, yb, yb, ye), L(0, *[y1] * 5)] + ([] if low else [L(i, *[yt] * 5)])
            F = [[p[j], p[j + 1], u[j + 1], u[j]] for p, u in zip(J, J[1:]) for j in range(4)]; F = A(F + ([] if low else [[J[2][0], J[2][1], J[2][2], J[2][2]], [J[2][0], J[2][2], J[2][3], J[2][4]]])); nn = np.cross(F[:, 2] - F[:, 0], F[:, 3] - F[:, 1]); t = (nn * (F.mean(1) - A([0, h / 2, 0]))).sum(1) < 0; F[t] = F[t][:, ::-1]; put(m, caps, F, ang=60)
            if b > 0: [nail(m, 'Brass', a * (X - u), y1 + (-1 if not low else 1) * v, Z, .0055) for u, v in ((.058, .012), (.040, .042))]
    f = d / 2
    for s in (-1, 1):
        x = s * w * .29; b = .021; e = .007; Z = f + e; Y = h + e - .002
        if strap:
            path = [(-Z, 0), (-Z, h - .022), (-Z + .02, Y), (Z - .02, Y), (Z, h - .022), (Z, 0)]; Q, U = [], []; E = []; px = lambda l: min(l / .647, .97)
            for (z0, y0), (z1, y1) in zip(path, path[1:]):
                L = px(np.hypot(z1 - z0, y1 - y0)); o = m.rng.random() * (.99 - L); c = uvr('strap', (o, 0, o + L, 1)); Q.append([(x + b, y0, z0), (x - b, y0, z0), (x - b, y1, z1), (x + b, y1, z1)]); U.append([c[0], c[3], c[2], c[1]])
                for q in ((-1, 1) if max(z0, z1) > 0 else ()): dy, dz = (0, -np.sign(z0) * .010) if abs(z1 - z0) < .03 and y0 != y1 else (-.010, 0); g = [(x + q * b, y0, z0), (x + q * b, y0 + dy, z0 + dz), (x + q * b, y1 + dy, z1 + dz), (x + q * b, y1, z1)]; E.append(g if q > 0 else g[::-1])
            m.quads(f'CaseSkin|{strap}', Q, U, 35); m.quads(f'CaseSkin|{strap}', E, [uvr('strap', (.02, .0, .05, .06))] * len(E), 10)
            yb = ys - .06; frame(m, 'Brass', x, yb, Z - .001, .066, .052, [(0, 0), (.002, .007), (.012, .006)]); flat(m, 'Brass', [(x - .003, yb - .018), (x + .003, yb - .018), (x + .003, yb + .02), (x - .003, yb + .02)], Z + .006); bx(m, keep, x, yb - .05, Z + .003, .050, .013, .009, 'zxX')
        else:
            frame(m, 'Brass', x, ys + .004, f, .052, .078, [(0, 0), (.003, .010), (.012, .012)], 'Brass'); bx(m, 'Brass', x, ys - .004, f + .015, .018, .038, .008, 'z'); nail(m, NAIL, x, ys + .030, f + .012, .004)
    yh = ys - .085 if ys > .17 else ys - .065                                                  # handle: thick in the middle, sewn round two brass rings
    rod(m, 'Dark', [(-.074, yh + .004, f + .012), (-.058, yh - .014, f + .030), (-.03, yh - .019, f + .034), (.03, yh - .019, f + .034), (.058, yh - .014, f + .030), (.074, yh + .004, f + .012)], [.006, .010, .0125, .0125, .010, .006], 5, (0, 0), up=(0, 0, 1)); [bx(m, 'Brass', s * .074, yh, f + .006, .026, .036, .014, 'zyY') for s in (-1, 1)]
    bx(m, 'Brass', 0, ys, f + .006, .05, .034, .012, 'zy'); flat(m, 'Dark', [(-.004, ys - .010), (.004, ys - .010), (.004, ys + .002), (-.004, ys + .002)], f + .0135)
    if tag:
        x, y, z = -.052, yh - .020, f + .036; c = uvr('strap', (.30, .1, .36, .9))
        with m.at(x, y, z, rot('z', tag)): m.quads('CaseSkin|.30,.13,.06', [[(-.026, -.108, .001), (.026, -.108, .001), (.026, -.026, .001), (-.026, -.026, .001)], [(-.026, -.026, .001), (.026, -.026, .001), (.008, -.006, 0), (-.008, -.006, 0)]], [c, c], 10); mark(m, 'voyage', 0, -.067, .0025, .044); bx(m, 'Dark', 0, .004, 0, .004, .026, .004, 'yY')
COLS = ['.44,.245,.125', '.13,.22,.155', '.27,.045,.045', '.20,.10,.165', '.30,.135,.065', '.80,.63,.38', '.075,.055,.045', '.26,.10,.05', '.30,.13,.06']; TAN, GREEN, WINE, PLUM, BROWN, CREAM, BLK, TRK = COLS[:8]
@shape('furniture/service')
def luggage_pile(m, lite=0):
    T = lambda s, y, t: turn(m, s * .36, y, .12, t); LE = 'Leather|.55,.50,.48'; e = .0015
    with m.part('pile_L', (0, 0, 0)):
        with T(-1, 0, 2): case(m, .72, .418, .46, TAN, 'Dark', strap=BLK, tag=6); mark(m, 'line', .285, .15, .23 + e, .10, 7); mark(m, 'lumere', .05, .075, .23 + e, .11, -4)
        with T(-1, .42, -5): case(m, .66, .358, .42, GREEN, 'Costume6|.45,.45,.45', strap=TRK, caps=LE, keep='Trunk'); mark(m, 'orvelle', -.262, .115, .21 + e, .10, 3); mark(m, 'chalet', .265, .105, .21 + e, .085, -8)
        with T(-1, .78, 8):
            case(m, .5, .255, .36, WINE, 'Costume0|.45,.45,.45', .6, caps=LE)
            with m.at(0, .255, 0, rot('x', -90)): mark(m, 'palmera', -.12, -.05, e, .115, 14); mark(m, 'orvelle', .11, .06, e, .12, -10)
    with m.part('pile_R', (0, 0, 0)):
        with T(1, 0, -3): case(m, .70, .458, .48, PLUM, 'Costume4|.5,.45,.45', strap=TRK, caps=LE, keep='Trunk'); mark(m, 'voyage', .02, .10, .24 + e, .16, 4); mark(m, 'palmera', -.283, .165, .24 + e, .085, -7)
        with T(1, .46, 6): case(m, .6, .318, .42, BROWN, 'Leather|.5,.45,.4'); mark(m, 'lumere', .222, .085, .21 + e, .11, 8); mark(m, 'line', -.228, .085, .21 + e, .115, -5)
        with T(1, .78, -7): case(m, .55, .295, .34, CREAM, 'Costume3|.45,.45,.45', strap=BLK, tag=-5)
        with m.at(.36, 1.075, .12):                                                               # striped hat box: lid, ribbon round and over it, a bow
            c, w, RB = 'Costume2|.75,.80,1', 'Linen|.86,.80,.68', 'Linen|.55,.06,.07'; n = 20; t = np.arange(n + 1) / n * 2 * pi; P = lambda r, y, i: (r * sn(t[i]), y, r * cs(t[i]))
            for i in range(n): put(m, w if i % 2 else c, [[P(.158, 0, i), P(.158, 0, i + 1), P(.158, .12, i + 1), P(.158, .12, i)]], ang=5)
            m.lathe(c, [(.158, .118), (.170, .118), (.170, .158), (.166, .163), (0, .168)], n, ang=35); m.lathe(w, [(.1705, .121), (.1715, .124), (.1715, .131), (.1705, .134)], n, ang=60); m.lathe(RB, [(.1585, .040), (.162, .042), (.162, .074), (.1585, .076)], n, ang=35)
            with turn(m, 0, 0, 0, 20): put(m, RB, [[(-.014, .164, .163), (.014, .164, .163), (.014, .1705, 0), (-.014, .1705, 0)], [(-.014, .1705, 0), (.014, .1705, 0), (.014, .164, -.163), (-.014, .164, -.163)], [(-.014, .118, .1735), (.014, .118, .1735), (.014, .165, .1700), (-.014, .165, .1700)], [(.014, .118, -.1735), (-.014, .118, -.1735), (-.014, .165, -.1700), (.014, .165, -.1700)]], k=.3)
            with turn(m, 0, .1705, 0, 35):
                for s in (-1, 1): loft(m, 'Linen|.72,.10,.10', [[(s * x, y, z) for y, z in ((e0, -q), (e0, q), (e1, q), (e1, -q))] for x, e0, e1, q in ((0, .002, .008, .006), (.030, .002, .026, .018), (.056, .003, .024, .021), (.066, .006, .012, .017))], (0, 1), ang=60)
                bx(m, RB, 0, .007, 0, .016, .014, .018, 'y')

# ---------- ceiling lamp: beaded brass rim, amber panes between eight ribs, opal middle, turned knob
@shape('lighting', mid=True, floor=False)
def ceiling_lamp(m, lite):
    n, k = (32, 8) if lite else (64, 8); f = lambda r: -.080 - .065 * np.sqrt(max(0, 1 - (r / .2175) ** 2)); B = 'Brass'
    m.lathe(B, [(.213, -.080), (.219, -.088), (.231, -.088), (.238, -.079), (.238, -.066), (.250, -.052), (.253, -.030), (.2675, -.022), (.2675, 0)] if not lite else [(.213, -.080), (.222, -.089), (.236, -.082), (.238, -.066), (.251, -.050), (.253, -.030), (.2675, -.022), (.2675, 0)], n, ang=32)
    rr = (.216, .19, .150); m.lathe('Amber', [(r, f(r) + .002) for r in rr[::-1]], n, ang=80); m.lathe('Lamp', [(0, f(0)), (.055, f(.055)), (.105, f(.105)), (.150, f(.150) + .001)], n if not lite else 24, ang=80)
    m.torus(B, 0, f(.150) - .001, 0, .150, .0065, n if not lite else 24, 6 if not lite else 4, 'y')
    q = (.217, .200, .178, .150) if not lite else (.217, .192, .150)
    for i in range(k):
        with m.at(r=rot('y', i * 360 / k + 22.5)):
            w, h = .0065, .006; loft(m, B, [[(-w, f(r) + .002, r), (-w * .7, f(r) - h, r), (w * .7, f(r) - h, r), (w, f(r) + .002, r)] for r in q], (0, 0), ang=30)
            dome_ = [(.0, -.010), (.0075, -.0065), (.0105, 0)]; m.lathe(B, dome_, 6 if lite else 10, 0, f(.150) - .004, .150, ang=80)
    b = 24 if lite else 39                                                                  # beads round the rim
    for i in range(b): t = 2 * pi * i / b; m.lathe(B, [(0, -.0062), (.0062, 0), (.0042, .005)] if lite else [(0, -.0065), (.0046, -.0046), (.0066, 0), (.0046, .0046)], 5 if lite else 7, .2435 * sn(t), -.0665, .2435 * cs(t), ang=80)
    m.lathe(B, [(0, -.175), (.008, -.1725), (.0115, -.166), (.008, -.1595), (.010, -.156), (.022, -.152), (.030, -.146), (.031, -.1425)], 12 if lite else 20, ang=50)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        d, f, mid, kw = S[n]; DIRS[n] = d
        for lite in ((0, 1) if mid else (0,)):
            m = Freight(n); f(m, lite); p = os.path.join(ROOT, d, n + '_mid' * lite + '.glb'); tri, size = m.save(p, **kw); print(f'{n + "_mid" * lite:20s}{tri:6d} tris {os.path.getsize(p):8d} B {size}', flush=True)
            if not lite: I['categories'][d]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
