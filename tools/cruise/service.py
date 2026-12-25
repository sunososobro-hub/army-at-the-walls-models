"""Air duct, cargo crates, luggage pile and roll cage (+ light copy) of the crew deck (#184).
python3 tools/cruise/service.py [name ...]
Same origin, outer size, node names, pivots and material names as the first set in hides.py / ship.py.
A material may be written `Name|r,g,b`: the same material, painted with vertex colour (planks of different age, stencils, stickers), so it costs no extra draw call."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from parlour import *; import struct
import kit, parlour
class Mats(dict):
    def __missing__(s, k): return s[k.split('|')[0]]
S = {}; DIR = 'furniture/service'; MATS = kit.MATS = parlour.MATS = Mats(MATS)
# The game shares materials by name between models, so `Wood` and `Trunk` keep their old values and every new look has a new name
MATS['Plank'] = dict(c='teak_c', r=.86, m=1)                                                 # sawn planks cut out of the deck picture
MATS['Leather'] = dict(c='canvas_c', r=.52, m=.5, col=(.50, .25, .11)); MATS['Cardboard'] = dict(c='canvas_c', r=.88, m=.5, col=(.72, .50, .29))
def shape(mid=False, **kw):
    def d(f): S[f.__name__] = (f, mid, kw); return f
    return d

class Svc(Model):
    def __init__(s, name): super().__init__(name); s.rgb = []
    def bake(s, **kw):
        out = {}
        for n, mats in super().bake(**kw).items():
            by = {}
            for k, (U, i, ao) in mats.items():
                b, _, c = k.partition('|'); c = A([float(v) for v in c.split(',')]) if c else np.ones(3)
                ao = np.clip(ao * (1 + np.where(U[:, 4] < 0, .30, .06) * U[:, 4]), .1, 1)      # what looks down is darker
                if b == 'Plank': ao = .62 + .38 * ao                                             # a plank has corners only, and those sit in the dark under the battens
                if b == 'Steel': ao = .5 + .5 * ao                                              # the same for sheet metal between two flanges
                by.setdefault(b, []).append((U, i, ao[:, None] * c))
            out[n] = {}
            for b, L in by.items():
                at = np.cumsum([0] + [len(U) for U, _, _ in L]); col = np.concatenate([c for _, _, c in L]); s.rgb.append(np.clip(col, 0, 1))
                out[n][b] = (np.concatenate([U for U, _, _ in L]), np.concatenate([i + a for (_, i, _), a in zip(L, at)]), col.mean(1))
        return out
    def save(s, path, **kw):
        r = super().save(path, '../../tex/', **kw); b = bytearray(open(path, 'rb').read()); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); q = iter(s.rgb)
        for m in j['meshes']:
            for p in m['primitives']: a = j['accessors'][p['attributes']['COLOR_0']]; c = next(q); assert a['count'] == len(c); o = 28 + n + j['bufferViews'][a['bufferView']]['byteOffset']; b[o:o + 4 * len(c)] = np.c_[(c * 255).astype(np.uint8), np.full(len(c), 255, np.uint8)].tobytes()
        open(path, 'wb').write(b); return r

def turn(m, x, y, z, a): return m.at(x, y, z, rot('y', a))
def flat(m, mat, pts, z=0, k=None, grain='y'):
    """convex polygon facing +z, counter-clockwise"""
    k = k or MATS[mat.split('|')[0]].get('m', 1); p = [(x, y, z) for x, y in pts]; o = m.rng.random(2); f = (lambda q: (o[0] + q[0] / k, o[1] + q[1] / k)) if grain == 'y' else (lambda q: (o[0] + q[1] / k, o[1] + q[0] / k)); T = [(p[0], p[i], p[i + 1]) for i in range(1, len(p) - 1)]; m.tris(mat, T, [[f(q) for q in t] for t in T], 10)
def bar(m, mat, a, b, w, z=0): a, b = A(a), A(b); d = b - a; d /= np.linalg.norm(d); n = A([-d[1], d[0]]) * w / 2; flat(m, mat, [a - n, b - n, b + n, a + n], z)
def bolt(m, mat, x, y, z, r=.009, h=.007, seg=5): dome(m, mat, x, y, z, r, h, seg, rows=((1, 0), (.8, 1), (0, 1)), ang=30)
def nail(m, mat, x, y, z, r=.006):
    a = np.arange(4) * pi / 2 + .6; R = [(x + r * cs(b), y + r * sn(b), z) for b in a]; m.tris(mat, [(R[i], R[(i + 1) % 4], (x, y, z + .003)) for i in range(4)], np.full((4, 3, 2), .3), 100)
def hoop(m, mat, x, z, w, d, prof, ang=30, sides=4):
    """section [(outwards, y) ...] going up, mitred round a w x d column"""
    R = [[(x + a * (w / 2 + o), y, z + b * (d / 2 + o)) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))] for o, y in prof]; loft(m, mat, R, (0, 0), ang=ang)

# ---------- air duct: cross-broken sheet metal between bolted angle flanges
ST = 'Steel|.92,.94,.95'
def creased(m, mat, w, y0, y1, z, up=.012):
    """a sheet pressed along both diagonals so that it does not drum; faces +z"""
    c = (0, (y0 + y1) / 2, z + up); P = [(-w / 2, y0, z), (w / 2, y0, z), (w / 2, y1, z), (-w / 2, y1, z)]; k = MATS['Steel']['m']; o = m.rng.random(2); T = [(P[i], P[(i + 1) % 4], c) for i in range(4)]; m.tris(mat, T, [[(o[0] + p[0] / k, o[1] + p[1] / k) for p in t] for t in T], 1)
@shape()
def air_duct(m, lite=0):
    W, H, D = 1.36, 1.0, .95; f = D / 2
    # plenum box: floor, roof, two creased sides, dark inside
    bx(m, ST, 0, .055, 0, W, .05, D, 'y'); bx(m, ST, 0, 1.0, 0, W, .04, D)
    for s in (-1, 1):
        with turn(m, s * W / 2, 0, 0, 90 * s): creased(m, 'Steel', D - .02, .08, .98, .004, .008)
        put(m, 'Steel|.6,.62,.64', [[(s * (W / 2 - .02), .08, q), (s * (W / 2 - .02), .08, -q), (s * (W / 2 - .02), .98, -q), (s * (W / 2 - .02), .98, q)] for q in (f * s * -1,)])
        rod(m, ST, [(s * W / 2, .08, -f + .012), (s * W / 2, .98, -f + .012)], .022, 4, (0, 0), turn=pi / 4)
    bx(m, 'Black', 0, .5, -f, W, 1.0, .03, 'xXyY')
    for s in (-1, 1): bx(m, 'Iron', s * .5, .015, 0, .1, .03, D - .1, 'yY')
    # angle-iron mouth
    frame(m, ST, 0, .515, f, W + .06, .97, [(.05, -.03), (0, -.03), (0, .022), (.004, .026), (.066, .026), (.07, .022), (.07, -.03)])
    for x in (-.45, -.15, .15, .45): bolt(m, 'Iron', x, .985 - .02, f + .026)
    for s in (-1, 1):
        for y in (.17, .4, .63, .86): bolt(m, 'Iron', s * .675, y, f + .026)
    # riser
    X, Z, w, d = .1, -.12, .84, .60; ys = [1.02, 1.83, 2.62, 3.27]
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        for q, ww, dd in ((0, w, d), (90, d, w), (-90, d, w), (180, w, d)):
            with turn(m, X, 0, Z, q): creased(m, ST if i != 1 else 'Steel|.84,.87,.88', ww, a, b, dd / 2, .0065 if q != 180 else 0)
        rod(m, ST, [(X - w / 2 + .012, a, Z + d / 2), (X - w / 2 + .012, b, Z + d / 2)], .012, 4, (0, 0), turn=pi / 4)              # lock seam
    L = [(0, -.036), (.05, -.036), (.05, -.029), (.007, -.027), (.007, .027), (.05, .029), (.05, .036), (0, .036)]                  # two angles back to back... with the gasket line between them
    G = [(0, -.04), (.006, -.035), (.044, -.03), (.044, -.004), (.034, -.003), (.034, .003), (.044, .004), (.044, .03), (.006, .035), (0, .04)]
    for y in ys[1:3]: hoop(m, 'Steel|.70,.72,.73', X, Z, w, d, [(o, y + e) for o, e in G])
    hoop(m, 'Steel|.70,.72,.73', X, Z, w, d, [(.05, 1.02), (.05, 1.032), (.008, 1.036), (.008, 1.085), (0, 1.088)]); hoop(m, 'Steel|.70,.72,.73', X, Z, w, d, [(0, 3.215), (.045, 3.225), (.045, 3.3), (0, 3.3)]); put(m, 'Steel|.70,.72,.73', [[(X - w / 2, 3.299, Z + d / 2), (X + w / 2, 3.299, Z + d / 2), (X + w / 2, 3.299, Z - d / 2), (X - w / 2, 3.299, Z - d / 2)]])
    for y in ys[1:3]:
        for q, ww, dd, n in ((0, w, d, 5), (90, d, w, 3), (-90, d, w, 3)):
            with turn(m, X, y, Z, q): [bolt(m, 'Iron', x, e * .017, dd / 2 + .044, .0085, .008, 4) for x in lin(-ww / 2 + .05, ww / 2 - .05, n) for e in ((-1, 1) if q == 0 else (1,))]
    # inspection hatch with four cam latches
    z = Z + d / 2; hx, hy = X + .0, 2.225; frame(m, 'Steel|.80,.83,.85', hx, hy, z, .46, .42, [(0, 0), (0, .020), (.006, .026), (.03, .026), (.034, .022), (.05, .022), (.056, .028)], 'Steel|.88,.91,.92')
    for s in (-1, 1):
        for t in (-1, 1):
            with m.at(hx + s * .205, hy + t * .13, z + .026, rot('z', 90 + 14 * s * t)): bx(m, 'Iron', 0, 0, .008, .06, .018, .012, 'z')
    rod(m, 'Iron', [(hx - .06, hy, z + .022), (hx - .06, hy, z + .05), (hx + .06, hy, z + .05), (hx + .06, hy, z + .022)], .006, 4, (0, 0), up=(0, 1, 0))
    # warning plate: black triangle, exclamation mark, lines of print
    px, py, z = X, 1.45, Z + d / 2 + .009; frame(m, 'Yellow', px, py, z - .009, .40, .15, [(0, 0), (0, .010), (.002, .012)], 'Yellow'); z += .0052
    for x0, x1, y in ((-.05, .175, .034), (-.05, .15, .006), (-.05, .165, -.014), (-.05, .11, -.034)): flat(m, 'Black', [(px + x0, py + y - .005 - .005 * (y > .03)), (px + x1, py + y - .005 - .005 * (y > .03)), (px + x1, py + y + .005 + .005 * (y > .03)), (px + x0, py + y + .005 + .005 * (y > .03))], z)
    t = lambda k, c=-.125: [(px + c + k * .058 * a, py - .012 + k * b) for a, b in ((-1, -.036), (1, -.036), (0, .064))]
    flat(m, 'Black', t(1), z); flat(m, 'Yellow', t(.68), z + .002); flat(m, 'Black', [(px - .129, py - .010), (px - .121, py - .010), (px - .119, py + .020), (px - .131, py + .020)], z + .004); flat(m, 'Black', [(px - .129, py - .024), (px - .121, py - .024), (px - .121, py - .016), (px - .129, py - .016)], z + .004)
    for s in (-1, 1): nail(m, 'Iron', px + s * .188, py, z - .001, .006)
    # painted arrow: supply air, going up
    B = 'Steel|.10,.25,.42'; z = Z + d / 2 + .015; flat(m, B, [(X - .035, 2.74), (X + .035, 2.74), (X + .035, 2.95), (X - .035, 2.95)], z); flat(m, B, [(X - .09, 2.95), (X + .09, 2.95), (X, 3.09)], z)
    # drain pipe on the left: flange, bands, two wall straps
    m.lathe('Steel|.74,.77,.80', [(.105, 1.02), (.105, 1.034), (.066, 1.036), (.066, 1.07), (.056, 1.074), (.056, 2.15), (.064, 2.152), (.064, 2.23), (.056, 2.232), (.056, 3.3)], 10, -.55, 0, -.2, ang=40)
    for y in (1.6, 2.8): m.lathe('Iron', [(.057, -.018), (.063, -.016), (.063, .016), (.057, .018)], 10, -.55, y, -.2, ang=30); bx(m, 'Iron', -.42, y, -.2, .16, .03, .012, 'xX')
    for a in (45, 135, 225, 315):
        with m.at(-.55 + .085 * cs(np.radians(a)), 1.034, -.2 + .085 * sn(np.radians(a)), rot('x', -90)): bolt(m, 'Iron', 0, 0, 0, .009, .008, 4)
    # grille: mitred frame, curved blades, a stiffener, two cam locks and hinge barrels
    with m.part('grille', (0, H - .07, f + .03)):
        z = f + .03; frame(m, ST, 0, .53, z, 1.26, .80, [(0, -.006), (0, .012), (.005, .018), (.043, .018), (.05, .010), (.05, -.006)]); put(m, ST, [[(x0, y0, z - .006), (x0, y1, z - .006), (x1, y1, z - .006), (x1, y0, z - .006)] for x0, x1, y0, y1 in ((-.63, -.58, .13, .93), (.58, .63, .13, .93), (-.58, .58, .13, .18), (-.58, .58, .88, .93))])
        n = 9
        for i in range(n):
            y = .212 + i * .0795; P = [(-.030, -.004), (-.014, .012), (.012, .017), (.022, .022), (.022, .0195), (.013, .0145), (-.011, .0095), (-.026, -.004)]
            loft(m, 'Steel|.86,.88,.90', [[(x, y + a * .86, z + b - .006) for a, b in P] for x in (-.582, .582)], (0, 0), ang=35, grain='y')
        bx(m, ST, 0, .53, z - .004, .022, .70, .006, 'yY')
        for s in (-1, 1):
            with m.at(s * .35, .155, z + .018): m.lathe('Steel|.62,.64,.66', [(.017, 0), (.015, .006), (0, .006)], 8, 0, 0, 0, rot('x', 90)); bar(m, 'Steel|.12,.12,.12', (-.010, -.004), (.010, .004), .004, .0068)
            rod(m, 'Steel|.62,.64,.66', [(s * .42 - .05, .926, z + .014), (s * .42 + .05, .926, z + .014)], .010, 6, (1, 1), up=(0, 1, 0))

# ---------- cargo crates: every board is its own piece
PL = [(i / 8 + .008, (i + 1) / 8 - .008) for i in (0, 1, 2, 3, 5, 6)]                              # clean planks of the teak picture (u from, u to), butt joints left out below
SEAM = [.03, .87, .885, .89, .13, .19]
def board(m, x, y, z, w, h, t, a=0, ends=True, tone=None, ch=.004):
    """a sawn plank facing +z, back at z; w along x, h along y, turned by `a` degrees; four edges eased"""
    long = w >= h; L, B = max(w, h), min(w, h); r = m.rng; j = r.integers(len(PL)); u0, u1 = PL[j]; lo, hi = (SEAM[j] + .01, 1.0) if SEAM[j] < .5 else (0.0, SEAM[j] - .01); k = min(1, (hi - lo) / L); v0 = lo + r.random() * max(0, hi - lo - L * k); q = min((u1 - u0), B * 1.0); c0 = u0 + r.random() * (u1 - u0 - q)
    uv = lambda p, dz: ((c0 + (p[1 if long else 0] / B + .5) * q), v0 + (p[0 if long else 1] / L + .5) * L * k + dz)
    tone = (tone or 1) * r.uniform(.72, 1); g = r.uniform(-.03, .03); mat = f'Plank|{min(1, tone + g):.2f},{tone:.2f},{max(0, tone - g):.2f}'
    O = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]; I = [(p * (1 - 2 * ch / w), q_ * (1 - 2 * ch / h)) for p, q_ in O]; F = [(*p, t) for p in I]; E = [(*p, t - ch) for p in O]; K = [(*p, 0) for p in O]
    Q, U = [F], [[uv(p, 0) for p in F]]
    for i in range(4):
        e = (i % 2 == 1) == long                                                                  # end grain side
        if e and not ends: continue
        n = (i + 1) % 4; Q += [[E[i], E[n], F[n], F[i]], [K[i], K[n], E[n], E[i]]]; U += [[uv(p, 0) for p in Q[-2]], [uv(E[i], 0), uv(E[n], 0), uv(E[n], .02), uv(E[i], .02)]]
    with m.at(x, y, z, rot('z', a) if a else None): m.quads(mat, Q, U, 25)
INK = 'Plank|.13,.10,.09'
def mark_up(m, x, y, z, s):
    """this side up: two arrows on a line"""
    for q in (-1, 1): flat(m, INK, [(x + (q * .5 - .11) * s, y + .12 * s), (x + (q * .5 + .11) * s, y + .12 * s), (x + (q * .5 + .11) * s, y + .7 * s), (x + (q * .5 - .11) * s, y + .7 * s)], z); flat(m, INK, [(x + (q * .5 - .32) * s, y + .7 * s), (x + (q * .5 + .32) * s, y + .7 * s), (x + q * .5 * s, y + 1.15 * s)], z)
    flat(m, INK, [(x - .9 * s, y - .06 * s), (x + .9 * s, y - .06 * s), (x + .9 * s, y + .04 * s), (x - .9 * s, y + .04 * s)], z)
def mark_glass(m, x, y, z, s):
    """fragile: a wine glass"""
    flat(m, INK, [(x - .36 * s, y + 1.15 * s), (x - .30 * s, y + .75 * s), (x - .08 * s, y + .52 * s), (x + .08 * s, y + .52 * s), (x + .30 * s, y + .75 * s), (x + .36 * s, y + 1.15 * s)], z); flat(m, INK, [(x - .045 * s, y + .06 * s), (x + .045 * s, y + .06 * s), (x + .045 * s, y + .55 * s), (x - .045 * s, y + .55 * s)], z); flat(m, INK, [(x - .3 * s, y - .04 * s), (x + .3 * s, y - .04 * s), (x + .3 * s, y + .06 * s), (x - .3 * s, y + .06 * s)], z)
SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '4': 'fgbc', '7': 'abc', '8': 'abcdefg', '3': 'abgcd', '5': 'afgcd', '6': 'afgedc', '9': 'abfgcd', 'H': 'fegbc', 'L': 'fed', 'C': 'afed', 'A': 'efabcg', 'P': 'efabg'}
def digits(m, txt, x, y, z, h):
    """stencil letters: the strokes do not touch"""
    w = h * .5; t = h * .17; g = t * .2; P = {'a': ((g, h), (w - g, h)), 'b': ((w, h - g), (w, h / 2 + g)), 'c': ((w, h / 2 - g), (w, g)), 'd': ((g, 0), (w - g, 0)), 'e': ((0, h / 2 - g), (0, g)), 'f': ((0, h - g), (0, h / 2 + g)), 'g': ((g, h / 2), (w - g, h / 2))}
    for i, c in enumerate(txt):
        for k in SEG.get(c, ''): a, b = P[k]; o = x + (i - len(txt) / 2) * h * .82 + .16 * h; bar(m, INK, (o + a[0], y + a[1]), (o + b[0], y + b[1]), t, z)
def corner(m, w, h, d, s=.085, t=.004):
    """folded steel over the four upper corners"""
    for a in (0, 90, 180, 270):
        W_, D_ = (w, d) if a % 180 == 0 else (d, w)
        with m.at(0, h / 2, 0, rot('y', a)):
            x, z = W_ / 2 + t, D_ / 2 + t; flat(m, 'Iron', [(x - s, .004), (x - s, -s * .45), (x - s * .45, -s), (x, -s), (x, .004)], z); put(m, 'Iron', [[(x, -s, z), (x, -s, z - s * .45), (x, -s * .45, z - s), (x, -s * .45, z - s)], [(x, -s, z), (x, -s * .45, z - s), (x, .004, z - s), (x, .004, z)], [(x - s, .004, z), (x, .004, z), (x, .004, z - s), (x - s * .4, .004, z - s * .4)]], ang=10)
            nail(m, 'Iron|.5,.5,.5', x - s * .62, -s * .25, z + .0005, .007); nail(m, 'Iron|.5,.5,.5', x - s * .22, -s * .72, z + .0005, .007)
def crate(m, w, h, d, style, rows, tone, foot=True):
    """dark core, planks on it, battens on the planks; w x h x d is the outer size, origin in the middle"""
    t, b = .02, .022; bx(m, 'Plank|.10,.08,.07', 0, 0, 0, w - 2 * (t + b) + .01, h - .05, d - 2 * (t + b) + .01, 'y')
    for a in (0, 90, 180, 270):
        W_, D_ = (w, d) if a % 180 == 0 else (d, w); z = D_ / 2 - t - b; iw = W_ - 2 * b; front = a == 0
        with turn(m, 0, 0, 0, a):
            if style == 'V':
                n = max(3, round(iw / .125)); g = iw / n; [board(m, -iw / 2 + (i + .5) * g, 0, z, g - .006, h - .012, t, tone=tone) for i in range(n)]
                for s in (-1, 1):
                    y = s * (h / 2 - .075); board(m, 0, y, z + t, W_ - (.0 if a % 180 == 0 else 2 * b), .10, b, tone=tone * .95); [nail(m, 'Iron|.6,.6,.6', -iw / 2 + (i + .5) * g, y + (.02 if i % 2 else -.02), z + t + b, .007) for i in range(n)]
            else:
                g = h / rows; [board(m, 0, -h / 2 + (i + .5) * g, z, iw, g - (.007 if style != 'S' else .034), t, a=m.rng.uniform(-.25, .25), tone=tone) for i in range(rows)]
                c = .10 if w > 1 else .075
                for s in (-1, 1):
                    x = s * ((W_ - (0 if a % 180 == 0 else 2 * b)) / 2 - c / 2); board(m, x, 0, z + t, c, h, b, tone=tone * .95); [nail(m, 'Iron|.6,.6,.6', x + (.018 if i % 2 else -.018), -h / 2 + (i + .5) * g, z + t + b, .007) for i in range(rows) if a != 180]
                if style == 'X':
                    L = W_ - 2 * c - (0 if a % 180 == 0 else 2 * b) - .004
                    for s in (-1, 1): board(m, 0, s * (h / 2 - .05), z + t, L, .10, b, tone=tone * .95)
                    if a in (90, 270, 180): hh = h - .2; an = np.degrees(np.arctan2(hh - .07, L - .06)); board(m, 0, 0, z + t, np.hypot(L, hh) - .13, .085, b - .003, a=an, tone=tone * .9)
    with m.at(0, h / 2 - t - .004, 0, rot('x', -90)):
        n = max(3, round(d / .15)); g = d / n; [board(m, 0, -d / 2 + (i + .5) * g, 0, w - .012, g - .006, t, a=m.rng.uniform(-.3, .3), tone=tone) for i in range(n)]
@shape()
def cargo_crates(m, lite=0):
    IR = 'Iron'
    with m.at(-.02, .4475, 0):
        crate(m, 1.43, .875, 1.235, 'X', 5, .98); z = .6175 - .022 + .003; corner(m, 1.43, .875, 1.235, .11)
        mark_glass(m, -.42, -.10, z, .20); mark_up(m, .42, -.10, z, .20); digits(m, 'H7 204', 0, .08, z, .105); [flat(m, INK, [(x0, y), (x1, y), (x1, y + .018), (x0, y + .018)], z) for x0, x1, y in ((-.19, .19, .02), (-.19, .10, -.03))]
        for a in (0, 90, 180, 270):                                                              # skids
            if a % 180 == 0:
                for x in (-.5, 0, .5):
                    with turn(m, 0, -.4375, 0, a): bx(m, 'Wood', x, -.005, .56, .12, .01, .1, 'yYz')
    with turn(m, -.25, 1.25, 0, 8):
        crate(m, .81, .70, .90, 'V', 0, .84); mark_up(m, .02, -.12, .45 - .022 + .003, .17)
        for s in (-1, 1):                                                                       # rope handles
            with turn(m, 0, 0, 0, 90 * s): rod(m, 'Plank|.95,.9,.8', [(-.13, .10, .385), (-.12, .05, .42), (0, .005, .428), (.12, .05, .42), (.13, .10, .385)], .011, 5, (0, 0), up=(0, 0, 1))
    with turn(m, .42, 1.15, .1, -12): crate(m, .52, .5, .615, 'H', 4, 1.0); corner(m, .52, .5, .615, .07); digits(m, 'C 18', 0, -.045, .3075 - .022 + .003, .09)
    with turn(m, -.2, 1.78, 0, 20): crate(m, .56, .36, .61, 'S', 3, .92); mark_glass(m, 0, -.055, .305 - .022 + .003, .085)

# ---------- luggage
def case(m, w, h, d, mat, seam=.62, strap='Trunk', caps='Dark', studs=0, r=.035, n=2):
    """a suitcase standing on its bottom: y from 0; lid above the seam, piping, straps with buckles, corner pieces, handle, two catches"""
    ys = h * seam; g = .004; ring = lambda i, y, rr=r: [(a, y, b) for a, b in rloop(w / 2 - i, d / 2 - i, rr, n)]
    loft(m, mat, [ring(.012, 0), ring(0, .014), ring(0, ys - .012), ring(-.002, ys - .012), ring(-.002, h - .02), ring(.014, h - .002)], (0, 1), ang=50, k=.4)
    loft(m, 'Dark', [ring(-.001, ys - .021), ring(-.0065, ys - .0125), ring(-.001, ys - .004)], (0, 0), ang=50)
    if caps:
        for a, b in ((1, 1), (-1, 1), (1, -1), (-1, -1)):                                      # corner leathers
            for low in (0, 1):
                if low and b < 0: continue
                i, o, q, c = .014 if not low else .012, .0035, .07, r; yt, y1, yb, ye = (h - .002 + o, h - .02, h - .07, h - .045) if not low else (0, .014, .07, .045); X, Z = w / 2 + .002 + o, d / 2 + .002 + o
                L = lambda e, *y: [(a * u, t, b * v) for (u, v), t in zip(((X - q, Z - e), (X - e - c, Z - e), (X - e, Z - e - c), (X - e, Z - q)), y)]; K = [L(0, ye, yb, yb, ye), L(0, *[y1] * 4)] + ([] if low else [L(i, *[yt] * 4)])
                F = [[p[j], p[j + 1], u[j + 1], u[j]] for p, u in zip(K, K[1:]) for j in range(3)] + ([] if low else [K[2]]); F = A(F); nn = np.cross(F[:, 2] - F[:, 0], F[:, 3] - F[:, 1]); t = (nn * (F.mean(1) - A([0, h / 2, 0]))).sum(1) < 0; F[t] = F[t][:, ::-1]; put(m, caps, F, ang=50)
    for s in (-1, 1):
        x = s * w * .29; b = .021; e = .007; Z = d / 2 + e; Y = h + e - .002; path = [(-Z, 0), (-Z, h - .022), (-Z + .02, Y), (Z - .02, Y), (Z, h - .022), (Z, 0)]
        if strap:
            Q = []
            for (z0, y0), (z1, y1) in zip(path, path[1:]):
                Q.append([(x + b, y0, z0), (x - b, y0, z0), (x - b, y1, z1), (x + b, y1, z1)])
                for q in ((-1, 1) if max(z0, z1) > 0 else ()): dy, dz = (0, -np.sign(z0) * .010) if abs(z1 - z0) < .03 and y0 != y1 else (-.010, 0); f = [(x + q * b, y0, z0), (x + q * b, y0 + dy, z0 + dz), (x + q * b, y1 + dy, z1 + dz), (x + q * b, y1, z1)]; Q.append(f if q > 0 else f[::-1])
            put(m, strap, Q, ang=35, k=.3)
            yb = ys - .06; frame(m, 'Brass', x, yb, Z - .001, .066, .052, [(0, 0), (.002, .007), (.012, .006)]); flat(m, 'Brass', [(x - .003, yb - .018), (x + .003, yb - .018), (x + .003, yb + .02), (x - .003, yb + .02)], Z + .006); bx(m, strap, x, yb - .05, Z + .003, .046, .012, .008, 'zxX')
        else: frame(m, 'Brass', x, ys + .004, d / 2, .05, .075, [(0, 0), (.003, .010), (.012, .012)], 'Brass'); bx(m, 'Brass', x, ys - .004, d / 2 + .015, .018, .036, .008, 'z')
    f = d / 2; yh = ys - .085 if ys > .17 else ys - .065; L = 'Dark'                                                        # handle hangs from two brass loops
    rod(m, L, [(-.072, yh, f + .012), (-.055, yh - .012, f + .030), (0, yh - .017, f + .034), (.055, yh - .012, f + .030), (.072, yh, f + .012)], [.007, .010, .012, .010, .007], 4, (0, 0), up=(0, 0, 1)); [bx(m, 'Brass', s * .072, yh, f + .006, .028, .034, .014, 'zyY') for s in (-1, 1)]
    bx(m, 'Brass', 0, ys, f + .006, .05, .034, .012, 'zy'); flat(m, 'Dark', [(-.004, ys - .010), (.004, ys - .010), (.004, ys + .002), (-.004, ys + .002)], f + .0135)
def sticker(m, x, y, z, w, h, a, c1, c2, kind=0):
    """old hotel labels, all invented"""
    with m.at(x, y, z, rot('z', a)):
        if kind == 0: flat(m, f'Linen|{c1}', [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]); flat(m, f'Linen|{c2}', [(-w * .44, -h * .4), (w * .44, -h * .4), (w * .44, -h * .1), (-w * .44, -h * .1)], .0012); flat(m, f'Linen|{c2}', [(-w * .2, h * .0), (w * .25, 0), (w * .05, h * .36)], .0012)
        else: q = lambda k: [(w / 2 * k * cs(t), h / 2 * k * sn(t)) for t in np.arange(8) * pi / 4 + .39]; flat(m, f'Linen|{c1}', q(1)); flat(m, f'Linen|{c2}', q(.8), .0012); flat(m, f'Linen|{c1}', [(-w * .3, -h * .08), (w * .3, -h * .08), (w * .3, h * .08), (-w * .3, h * .08)], .0024)
CR, RED, NAVY, GRN, GOLD = '1,.95,.82', '.62,.10,.08', '.08,.14,.30', '.08,.30,.20', '.85,.58,.16'
@shape()
def luggage_pile(m, lite=0):
    T = lambda s, y, t: turn(m, s * .36, y, .12, t)
    with m.part('pile_L', (0, 0, 0)):
        with T(-1, 0, 2): case(m, .72, .418, .46, 'Leather', strap='Dark', caps='Dark'); sticker(m, .285, .16, .2312, .10, .075, 9, CR, NAVY); sticker(m, 0, .09, .2312, .10, .085, -6, RED, CR, 1)
        with T(-1, .42, -5): case(m, .66, .358, .42, 'Costume6', strap='Trunk', caps='Leather'); sticker(m, -.27, .13, .2112, .085, .085, 0, GOLD, NAVY, 1)
        with T(-1, .78, 8): case(m, .5, .255, .36, 'Costume0', .6, strap=None, caps='Leather')
    with m.part('pile_R', (0, 0, 0)):
        with T(1, 0, -3): case(m, .70, .458, .48, 'Costume4', strap='Trunk', caps='Leather'); sticker(m, .02, .11, .2412, .13, .09, 5, CR, RED); sticker(m, -.285, .19, .2412, .075, .10, -8, GRN, CR, 0)
        with T(1, .46, 6): case(m, .6, .318, .42, 'Leather', strap=None, caps='Dark'); sticker(m, .225, .09, .2112, .09, .09, 12, NAVY, GOLD, 1); sticker(m, -.235, .10, .2112, .11, .075, -5, GOLD, RED)
        with T(1, .78, -7): case(m, .55, .295, .34, 'Costume3', strap='Dark', caps='Dark')
        with m.at(.36, 1.075, .12):                                                               # hat box: lid, ribbon round and over it, a bow
            c = 'Costume2'; m.lathe(c, [(.158, 0), (.158, .118), (.170, .118), (.170, .162), (0, .170)], 14, ang=35); m.lathe('Linen|.72,.20,.20', [(.1585, .044), (.162, .045), (.162, .075)], 14, ang=35)
            for a in (20,):
                with turn(m, 0, 0, 0, a): put(m, 'Linen|.72,.20,.20', [[(-.014, .169, .163), (.014, .169, .163), (.014, .1725, 0), (-.014, .1725, 0)], [(-.014, .1725, 0), (.014, .1725, 0), (.014, .169, -.163), (-.014, .169, -.163)], [(-.014, .118, .1725), (.014, .118, .1725), (.014, .169, .1645), (-.014, .169, .1645)], [(.014, .118, -.1725), (-.014, .118, -.1725), (-.014, .169, -.1645), (.014, .169, -.1645)]], k=.3)
            with turn(m, 0, .1725, 0, 35):
                for s in (-1, 1): loft(m, 'Linen|.80,.24,.23', [[(s * x, y, z) for y, z in ((e0, -q), (e0, q), (e1, q), (e1, -q))] for x, e0, e1, q in ((0, .002, .007, .006), (.038, .002, .024, .020), (.062, .004, .012, .016))], (0, 1), ang=60)

# ---------- roll cage
def carton(m, x, y, z, w, h, d, a=0, ink=True, tape=True):
    C = 'Cardboard'
    with turn(m, x, y, z, a):
        bx(m, C, 0, h / 2, 0, w, h, d, 'yY'); g = .003                                              # two flaps that do not quite meet
        put(m, C, [[(-w / 2, h, d / 2), (w / 2, h, d / 2), (w / 2, h + .004, g), (-w / 2, h + .004, g)], [(w / 2, h, -d / 2), (-w / 2, h, -d / 2), (-w / 2, h, -g), (w / 2, h, -g)]], 'x'); put(m, 'Cardboard|.15,.12,.1', [[(-w / 2, h - .002, g), (w / 2, h - .002, g), (w / 2, h - .002, -g), (-w / 2, h - .002, -g)]], 'x')
        if tape:
            b = .026; e = .0055; put(m, 'Canvas', [[(-w / 2 - .002, h + e, b), (w / 2 + .002, h + e, b), (w / 2 + .002, h + e, -b), (-w / 2 - .002, h + e, -b)]] + [[(s * (w / 2 + .002), h + e, s * b), (s * (w / 2 + .002), h - .075, s * b), (s * (w / 2 + .002), h - .068, -s * b), (s * (w / 2 + .002), h + e, -s * b)] for s in (-1, 1)], 'x', ang=20)
        if ink:
            I = 'Cardboard|.22,.16,.14'; f = d / 2 + .002
            for q in (0, 1): X = w / 2 - .06 - q * .05; flat(m, I, [(X - .006, .05), (X + .006, .05), (X + .006, .085), (X - .006, .085)], f); flat(m, I, [(X - .018, .085), (X + .018, .085), (X, .112)], f)
            for yy, l in ((.10, .17), (.075, .12), (.05, .15)): flat(m, I, [(-w / 2 + .05, yy), (-w / 2 + .05 + l, yy), (-w / 2 + .05 + l, yy + .012), (-w / 2 + .05, yy + .012)], f)
@shape(mid=True)
def roll_cage(m, lite):
    G = 'Steel|.88,.90,.92'; X, Z = .58, .38; seg = 5 if lite else 8; ws = 3 if lite else 4; wire = lambda a, b, r, up=(1, 0, 0): rod(m, G, [a, b], r, ws, (0, 0), up=up, turn=pi / 4)
    # base: channel frame, chequered floor, four castors, two with a brake
    hoop(m, G, 0, 0, 1.16, .76, [(-.03, .182), (.02, .182), (.02, .19), (.014, .194), (.014, .212), (.02, .216), (.02, .224), (-.02, .224)]); bx(m, 'Steel|.62,.64,.66', 0, .205, 0, 1.13, .03, .73, 'xXzZ')
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * .50, sz * .305; n = 10 if lite else 16; bx(m, 'Steel|.7,.72,.74', x, .176, z, .10, .012, .09, 'Y'); m.lathe('Steel|.7,.72,.74', [(.030, .150), (.034, .154), (.034, .170)], 6 if lite else 10, x, 0, z)
            with m.at(x, .066, z - (.018 if sz > 0 else -.010)):                                                          # the wheel trails behind its pivot
                m.lathe('Black', [(.024, -.021), (.054, -.021), (.0655, -.013), (.0655, .013), (.054, .021), (.024, .021)], n, r=rot('z', -90), ang=35); m.lathe('Steel|.55,.57,.58', [(0, -.025), (.024, -.022)] if lite else [(0, -.030), (.010, -.029), (.012, -.023), (.025, -.021)], 6 if lite else 10, r=rot('z', -90)); m.lathe('Steel|.55,.57,.58', [(.024, .022), (0, .025)] if lite else [(.025, .021), (.012, .023), (.010, .029), (0, .030)], 6 if lite else 10, r=rot('z', -90))
                for s in (-1, 1): F = [(-.012, -.016), (.014, -.016), (.046, .088), (-.012, .088)]; loft(m, 'Steel|.7,.72,.74', [[(s * u, y, zz) for zz, y in F] for u in (.029, .034)], (1, 1), ang=20, out=None)
                if not lite: rod(m, 'Steel|.5,.5,.52', [(-.037, 0, 0), (.037, 0, 0)], .008, 6, (1, 1), up=(0, 1, 0))
            if sz > 0:
                with m.at(x, .118, z + .050, rot('x', 28)): bx(m, 'Black', 0, 0, 0, .05, .010, .055)
    # posts, rails, wires
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.lathe(G, [(.0195, .20), (.0195, .29), (.0155, .294), (.0155, 1.785), (.010, 1.80), (0, 1.80)], seg, sx * X, 0, sz * Z, ang=40)
            if not lite: m.lathe('Black', [(.0165, .60), (.0205, .605), (.0205, .66), (.0165, .665)], seg, sx * X, 0, sz * Z)      # rubber bumpers
        rod(m, G, [(sx * X, 1.74, -Z), (sx * X, 1.74, Z)], .011, seg - 2, (0, 0)); rod(m, G, [(sx * X, .34, -Z), (sx * X, .34, Z)], .009, seg - 2, (0, 0))
        for y in lin(.34, 1.74, 6)[1:-1]: wire((sx * X, y, -Z), (sx * X, y, Z), .0055)
        for z in lin(-Z, Z, 7 if lite else 9)[1:-1]: wire((sx * (X - .008), .34, z), (sx * (X - .008), 1.74, z), .0042)
        rod(m, 'Black', [(sx * X, 1.06, -.20), (sx * (X - .001), 1.06, .20)], .0165, seg, (1, 1))                                          # grip on the middle rail
    rod(m, G, [(-X, 1.74, -Z), (X, 1.74, -Z)], .011, seg - 2, (0, 0), up=(0, 1, 0)); rod(m, G, [(-X, .34, -Z), (X, .34, -Z)], .009, seg - 2, (0, 0), up=(0, 1, 0))
    for y in lin(.34, 1.74, 6)[1:-1]: wire((-X, y, -Z), (X, y, -Z), .0055, (0, 1, 0))
    for x in lin(-X, X, 10 if lite else 13)[1:-1]: wire((x, .34, -Z + .008), (x, 1.74, -Z + .008), .0042)
    # what it carries, on a wooden floor board
    bx(m, 'Trunk', 0, .226, 0, 1.10, .012, .70, 'y')
    carton(m, -.27, .232, -.05, .50, .328, .55, 0); carton(m, -.255, .56, -.05, .53, .33, .50, 2, tape=not lite); carton(m, .30, .232, 0, .48, .278, .60, 0)
    with m.part('gate', (-X, 0, Z)):
        z = Z; a, b = -X + .022, X - .024; y0, y1 = .352, 1.735
        for p, q, u in (((a, y0, z), (b, y0, z), (0, 1, 0)), ((a, y1, z), (b, y1, z), (0, 1, 0)), ((a, y0, z), (a, y1, z), (1, 0, 0)), ((b, y0, z), (b, y1, z), (1, 0, 0))): rod(m, G, [p, q], .0085, seg - 2, (0, 0), up=u)
        for y in lin(y0, y1, 6)[1:-1]: wire((a, y, z), (b, y, z), .0055, (0, 1, 0))
        for x in lin(a, b, 10 if lite else 13)[1:-1]: wire((x, y0, z - .008), (x, y1, z - .008), .0042)
        for y in (.55, 1.55): m.lathe('Steel|.6,.62,.64', [(.0185, -.03), (.0215, -.028), (.0215, .028), (.0185, .03)], seg, -X, y, z); bx(m, 'Steel|.6,.62,.64', -X + .03, y, z + .004, .04, .03, .012, 'xX')
        bx(m, 'Steel|.6,.62,.64', X - .012, 1.06, z + .012, .075, .05, .010); rod(m, 'Steel|.6,.62,.64', [(X - .035, 1.06, z + .017), (X - .035, 1.06, z + .036), (X - .035, .985, z + .040)], .0065, 4 if lite else 6, (1, 1))
        frame(m, 'Steel|.95,.97,1', -.02, 1.32, z + .004, .22, .13, [(0, 0), (0, .005), (.004, .006)], 'Steel|.80,.83,.80')
        for yy, l, hh in ((1.345, .16, .018), (1.315, .11, .010), (1.29, .14, .010)): flat(m, 'Steel|.10,.14,.20', [(-.10, yy), (-.10 + l, yy), (-.10 + l, yy + hh), (-.10, yy + hh)], z + .0125)
    with m.part('sheets', (0, 0, 0)):                                                                                                 # linen thrown over the boxes: high on the left, sliding down to the right, hem hanging over the edges
        e = .022 * lite; nx, nz = (17, 13) if lite else (23, 17); u, v = np.meshgrid(lin(-1, 1, nx), lin(-1, 1, nz)); x = u * .53; z = v * .345 - .012; r = np.random.default_rng(8)
        far = lambda x0, x1, z0, z1: np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0), np.maximum(np.maximum(z0 - z, z - z1), 0)); wave = sn(x * 23 + z * 27)
        heap = lambda cx, cz, a, sx, sz: a * np.exp(-(((x - cx) / sx) ** 2 + ((z - cz) / sz) ** 2) ** 1.4)
        left = .915 + heap(-.27, -.04, .20, .23, .24) - 2.7 * far(-.60, .045 + e, -.31 - e, .235 + e) * (1 + .22 * wave); right = .545 + heap(.30, 0, .25, .22, .27) - 2.7 * far(-1, .50, -.29 - e, .29 + e) * (1 + .2 * wave)
        y = np.maximum(left, right); dip = np.zeros_like(y)
        for i in range(8): ph = r.random() * 6; f = 6 + 8 * r.random(); w = r.random() * pi; dip += .011 * (1 - np.abs(sn((x * cs(w) + z * sn(w)) * f + ph))) ** 2
        y = np.maximum(y + dip, .40); edge = np.maximum(np.abs(v) - .82, 0) / .18; z = z + .014 * wave * edge * np.sign(v)
        m.grid('Linen', np.dstack([x, y, z])[::-1], ang=80)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, mid, kw = S[n]
        for lite in ((0, 1) if mid else (0,)):
            m = Svc(n); f(m, lite); p = os.path.join(ROOT, DIR, n + '_mid' * lite + '.glb'); tri, size = m.save(p, **kw); print(f'{n + "_mid" * lite:20s}{tri:6d} tris {os.path.getsize(p) // 1024:4d} KB {size}', flush=True)
            if not lite: I['categories'][DIR]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
