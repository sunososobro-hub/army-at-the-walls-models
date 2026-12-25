"""Round dining table, buffet table (each with its light copy), kitchen counter and tall dish cupboard (#213, #279).
python3 tools/cruise/dining.py [name ...]
Same origin, outer size, node names and material names as the first set in shapes.py; `Name|r,g,b` paints with vertex colour, see service.py. The `_mid` copies are what the game draws all the time, so they are built here, never thinned by a machine.
The game bends the node `cloth` (game.js `fold`), so cloth has more rows near the table edge, where it bends."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from service import *
S.clear(); DIR = 'furniture/dining'; L, D, G, B, P, F, V, W, T = 'Linen', 'Damask', 'Gold', 'Brass', 'Porcelain', 'Food', 'Greens', 'Water', 'Steel'
c = lambda mat, *rgb: mat + '|' + ','.join(f'{v:.2f}' for v in rgb)
# The dining set has its own look for these: satin sheet steel, ironed linen, jacquard, clean gilt (pictures: dining_tex.py). The game shares materials by name, so they get names of their own in the file.
NAMES = dict(Steel='SteelSheet', Linen='Napery', Damask='Jacquard', Gold='GoldSatin', Brass='Gilt', Water='Crystal')
MATS['Steel'] = dict(c='sheet_steel_c', orm='sheet_steel_orm', m=.9); MATS['Linen'] = dict(c='napery_c', n='napery_n', r=.88, m=.6, two=1); MATS['Damask'] = dict(c='jacquard_c', orm='jacquard_orm', m=.6, two=1)
MATS['Gold'] = dict(col=(.80, .50, .15), r=.40, metal=.45, two=1); MATS['Brass'] = dict(col=(.83, .58, .24), r=.27, metal=.8); MATS['Water'] = dict(col=(.90, .95, .95), a=.30, r=.03)
WINE = (.42, .035, .05); WHITE = P + '|1,1,1'; RIM = c(P, .42, .05, .05); CREAM = c(P, 1, .93, .78); CRUST = c(F, 1, .95, 1); DARK = c(F, .55, .42, .45)

def blob(m, mat, x, y, z, r, seg=6, rows=3, sy=1, sx=1, sz=1, R=None): m.lathe(mat, [(r * max(cs(q), 0), r * sn(q) * sy) for q in lin(-pi / 2, pi / 2, rows + 1)], seg, x, y, z, R, 85, sx, sz)
def disc(m, mat, prof, seg, x=0, y=0, z=0, ang=40, **kw): m.lathe(mat, prof, seg, x, y, z, None, ang, **kw)
def plate(m, x, y, z, r, seg, lite=0, rim=RIM):
    """rounded well, wide rim with a painted band"""
    if lite: disc(m, WHITE, [(r * .6, 0), (r * .90, .010)], seg, x, y, z, 60); disc(m, rim, [(r * .90, .010), (r, .013), (r * .86, .0115)], seg, x, y, z, 60); disc(m, WHITE, [(r * .86, .0115), (r * .62, .005), (0, .005)], seg, x, y, z, 60); return
    disc(m, WHITE, [(r * .58, 0), (r * .94, .012), (r, .0155)], seg, x, y, z, 80); disc(m, rim, [(r, .0155), (r * .90, .0150)], seg, x, y, z, 60); disc(m, WHITE, [(r * .90, .0150), (r * .68, .0095), (r * .60, .006), (0, .0055)], seg, x, y, z, 60)
def leaf(m, x, y, z, a, l, w, up=.3, col=V):
    d = A([sn(a), up, cs(a)]) * l; n = A([cs(a), 0, -sn(a)]) * w; p = A([x, y, z]); m.quads(col, [[p, p + d * .5 + n - [0, w * .3, 0], p + d, p + d * .5 - n - [0, w * .3, 0]]], [[(0, 0), (.1, 0), (.1, .1), (0, .1)]], 30)
def rose(m, x, y, z, r, col, lite, R=None):
    if lite: m.lathe(col, [(r * .5, 0), (r, r * .6), (r * .55, r * 1.05), (0, r * .8)], 6, x, y, z, R, 50); return
    Q = R if R is not None else np.eye(3); m.lathe(col, [(r * .30, 0), (r * .62, r * .35), (r * .50, r * .80), (r * .20, r * 1.02), (0, r * .90)], 7, x, y, z, Q, 80)
    with m.at(x, y, z, Q):
        for k, r0, h, lean, w, sh in ((5, .56, .92, .46, .72, .1), (4, .36, 1.06, .20, .60, .9), (3, .16, 1.10, .06, .42, .3)):       # three whorls of petals, the outer ones curl over
            for i in range(k):
                q = i / k * 2 * pi + sh; P2 = []
                for v, o, c2 in ((0, 0, .8), (.6, .55, 1), (1, 1.15, .45)): P2.append([(r * (r0 + lean * o) * sn(q + u * w * c2 / max(r0, .3) * .75), r * (.28 + (h - .28) * v - .10 * abs(u) * v), r * (r0 + lean * o) * cs(q + u * w * c2 / max(r0, .3) * .75)) for u in (-1, 0, 1)])
                m.grid(col, P2, ang=70); m.grid(col, P2, ang=70, flip=True)

class Din(Svc):
    def tris(s, mat, P, UV, ang=40): super().tris(mat, P, UV if 'c' in MATS[mat] else np.zeros_like(A(UV)), ang)       # no picture, no uv seams: a third fewer vertices
    def bake(s, **kw):
        out = super().bake(**kw); q = 0
        for mats in out.values():
            for b, (U, _, _) in mats.items():
                k = s.rgb[q]
                if b == L and s.name.startswith('round'): w = (U[:, 4] > .8) & (U[:, 1] > .775) & (U[:, 1] < .7845); k[w] = np.maximum(k[w], .93)      # a big flat top with few corners: the shade of a plate must not smear over half the table
                q += 1
        return out

    def save(s, path, **kw):
        r = super().save(path, **kw); b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n])
        for q in j['materials']: q['name'] = NAMES.get(q['name'], q['name'])
        t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); rest = b[20 + n:]; open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20 + len(t) + len(rest)) + struct.pack('<I4s', len(t), b'JSON') + t + rest); return r

# ---------- round table
def goblet(m, x, z, h, r, ink, lite):
    n = 8 if lite else 13
    if lite: disc(m, W, [(r * .85, .002), (.004, .008), (.004, h * .45), (r, h * .68), (r * .85, h)], n, x, 0, z, 70)
    else: disc(m, W, [(r * .92, 0), (r * .92, .002), (.006, .008), (.0042, h * .2), (.0045, h * .42), (r * .7, h * .52), (r, h * .68), (r * .80, h)], n, x, 0, z, 70)
    disc(m, ink, [(0, h * .47), (r * .62, h * .525), (r * .97, h * .68), (0, h * .68)], n, x, 0, z, 50)
    q = .85 if lite else .80; disc(m, c(P, 1, 1, 1), [(r * q, h), (r * (q - .07), h + .0005)], n, x, 0, z); disc(m, c(P, .95, .97, .97), [(r * .92, .0022), (r * .78, .0030)], n, x, 0, z)      # the light caught by the rim and the foot: without it nobody sees the glass
def cutlery(m, x, z, kind, lite):
    """lies along z, handle towards the guest (+z)"""
    y = .004; s = T + '|.95,.97,1'
    up = lambda pts, h=0: m.tris(s, [(pts[0], pts[i], pts[i + 1]) for i in range(1, len(pts) - 1)], np.zeros((len(pts) - 2, 3, 2)) + [[.1, .1], [.2, .1], [.2, .2]], 10)
    q = lambda P2: [(x + a, y, z + b) for a, b in P2]
    if lite:
        up(q([(-.0035, .02), (-.0075, .092), (-.004, .101), (.004, .101), (.0075, .092), (.0035, .02)]))
        if kind == 'knife': up(q([(-.0045, .02), (.0065, .02), (.0095, -.04), (.0080, -.085), (-.0035, -.112)]))
        elif kind == 'spoon': up(q([(-.003, .02), (.003, .02), (.003, -.028), (.0125, -.045), (.0135, -.068), (.007, -.088), (-.007, -.088), (-.0135, -.068), (-.0125, -.045), (-.003, -.028)]))
        else: up(q([(-.003, .02), (.003, .02), (.003, -.026), (.0115, -.042), (.0115, -.066), (-.0115, -.066), (-.0115, -.042), (-.003, -.026)])); [up(q([(i - .0022, -.066), (i + .0022, -.066), (i + .0012, -.110), (i - .0012, -.110)])) for i in (-.0090, 0, .0090)]
        return
    if kind == 'knife': rod(m, s, [(x, y + .001, z + .095), (x, y + .001, z + .05), (x, y + .001, z + .008)], [.0065, .0055, .0045], 6, (1, 1), (1, .7)); loft(m, s, [[(x - .005, y - .002, z + .01), (x + .006, y - .002, z + .01), (x + .006, y + .001, z + .01), (x - .005, y + .002, z + .01)], [(x - .005, y - .002, z - .07), (x + .011, y - .002, z - .07), (x + .011, y - .001, z - .07), (x - .005, y + .002, z - .07)], [(x - .005, y - .002, z - .115), (x - .004, y - .002, z - .115), (x - .004, y - .001, z - .115), (x - .005, y, z - .115)]], (0, 0), ang=30); return
    rod(m, s, [(x, y, z + .10), (x, y + .001, z + .085), (x, y + .003, z + .03), (x, y + .003, z - .03)], [.0055, .0075, .0035, .0035], 5, (1, 0), (1, .55))
    if kind == 'spoon': m.lathe(s, [(0, .0), (.8, .25), (1, .7), (.93, .75), (.6, .35), (0, .2)], 9, x, y - .002, z - .058, np.diag([.0165, .010, .029]), 60)
    else:
        up(q([(-.004, -.028), (.004, -.028), (.0115, -.042), (.0115, -.066), (-.0115, -.066), (-.0115, -.042)]))
        for i in range(4): a = -.0098 + i * .00653; up(q([(a - .0017, -.066), (a + .0017, -.066), (a + .0010, -.112), (a - .0010, -.112)]))
def fan(m, x, y, z, h, lite, col):
    """pleated napkin standing on the plate, held by a brass ring"""
    n = 13 if lite else 21; a = lin(-1.12, 1.12, n); zz = .010 * (-1.) ** np.arange(n)
    rows = [[(x + sn(t) * h * q * (1 if q > .4 else .9), y + max(.002, cs(t) * h * q + .01), z + b * (.25 + q)) for t, b in zip(a, zz)] for q in ((.18, 1) if lite else (.18, .55, 1))]; m.grid(col, rows, ang=20)
    if not lite: m.torus(B, x, y + .022, z, .016, .004, 10, 5, 'x')
def candelabra(m, y, lite):
    n = 10 if lite else 14
    prof = [(.082, 0), (.085, .010), (.045, .024), (.016, .045), (.024, .085), (.011, .115), (.011, .20), (.022, .235), (.010, .262)] if lite else [(.080, 0), (.086, .006), (.082, .014), (.058, .020), (.050, .030), (.024, .040), (.013, .052), (.020, .064), (.025, .085), (.018, .104), (.010, .114), (.010, .19), (.017, .200), (.024, .222), (.017, .244), (.010, .250), (.010, .262)]
    disc(m, B, prof, n, y=y, ang=35)
    for x in (-1, 1):
        t = lin(0, 1, 6 if lite else 10); Q = [(x * (.012 + .118 * q), y + .165 + .055 * q - .055 * sn(pi * q), 0) for q in t]; rod(m, B, Q, .006, 4 if lite else 7, (0, 0), up=(0, 0, 1))
        if not lite: s = lin(0, 1.5 * pi, 9); rod(m, B, [(x * (.075 + .016 * cs(u + 2.4)), y + .172 + .016 * sn(u + 2.4), 0) for u in s], list(lin(.0045, .003, 9)), 5, (1, 1), up=(0, 0, 1))
    for x in (-1, 0, 1):
        yy = y + (.255 if x == 0 else .215); X = x * .13
        disc(m, B, [(.006, 0), (.032, .016), (.013, .018), (.014, .038), (0, .038)] if lite else [(.006, -.004), (.012, .002), (.010, .008), (.030, .014), (.034, .020), (.030, .019), (.012, .017), (.0115, .024), (.016, .030), (.0145, .042), (0, .042)], 8 if lite else 11, X, yy, 0, 40)
        top = yy + .172; k = 7 if lite else 9; disc(m, 'Wax', [(.0098, .036), (.0092, .170), (0, .166)] if lite else [(.0098, .038), (.0092, .164), (.0075, .172), (0, .167)], k, X, yy, 0, 50)
        disc(m, 'Lamp', [(0, -.004), (.0052, .009), (0, .030)] if lite else [(0, -.004), (.0045, .002), (.0056, .010), (.0028, .021), (0, .033)], 4 if lite else 6, X, top, 0, 80)
        if not lite: rod(m, 'Wax', [(X + .009, yy + .160, .003), (X + .0115, yy + .135, .004), (X + .0105, yy + .105, .004)], [.0015, .003, .0035], 4, (1, 1))
@shape(True)
def round_table(m, lite):
    r, H = .72, .78; n = 70 if lite else 128; t = np.arange(n) / n * 2 * pi; g = np.random.default_rng(4); nf = 14 if lite else 16
    w = np.interp(np.arange(n) / n * nf, range(nf + 1), (lambda q: np.r_[q, q[:1]])(.65 + .6 * g.random(nf))); ph = nf * t + .5 * sn(3 * t + 1)
    f = (sn(ph) + .22 * cs(2 * ph)) * w
    under = lambda v: r + .010 + .026 * v ** .7 + (.047 * f - .008) * min(1, v * 1.15) ** 1.3 * (.45 + .55 * v)
    vv = [0, .15, .55, 1] if lite else [0, .045, .10, .17, .25, .36, .52, .75, 1]; y0, y1 = .010, H - .006
    skin = lambda rad, vs, yy: [np.stack([rad(v) * sn(t), np.full(n, yy(v)), rad(v) * cs(t)], 1) for v in vs[::-1]]
    with m.part('body' if lite else 'cloth', (0, 0, 0)):
        m.grid(L, skin(under, vv, lambda v: y1 + (y0 - y1) * v), True, ang=80)
        # the square over-cloth: four corners hang down and flute
        k = 40 if lite else 112; a = np.arange(k) / k * 2 * pi; u = np.abs((a + pi / 4) % (pi / 2) - pi / 4); X = (1 / cs(pi / 4 - u) - 1) / (2 ** .5 - 1); drop = .115 + .225 * X
        flute = (cs(u * 13) if not lite else cs(u * 12)) * X ** .6
        def ov(v0, v1, o, q): return [np.stack([R * sn(a), H - .006 - v * drop, R * cs(a)], 1) for v in lin(v1, v0, q) for R in [r + .020 + o + (.030 * X ** .5 + .013) * v + .013 * flute * v]]
        m.grid(L, ov(0, 1, 0, 3 if lite else 6), True, ang=80); m.grid(D, ov(.66, .90, .0035, 2 if lite else 3), True, ang=80); m.grid(G, ov(.93, 1.0, .0035, 2), True, ang=80)
        if not lite: m.grid(G, ov(.60, .63, .0035, 2), True, ang=80)
        for i in range(4):                                                                         # a tassel on each corner
            b = i * pi / 2; R = r + .020 + .043 + .010; disc(m, G, [(.002, -.052), (.012, -.050), (.007, -.014), (.009, -.006), (0, .004)], 5 if lite else 8, R * sn(b), H - .006 - .34, R * cs(b), 40)
    e = 32 if lite else 64; b = np.arange(e) / e * 2 * pi; top = [np.stack([q * sn(b), np.full(e, h), q * cs(b)], 1) for q, h in ([(r + .021, H - .010), (r + .014, H + .003), (r * .55, H + .004), (0, H + .004)] if lite else [(r + .021, H - .010), (r + .020, H - .002), (r + .012, H + .003), (r * .8, H + .004), (r * .45, H + .004), (0, H + .004)])]
    uv = np.array([np.c_[q[:, 0], q[:, 2]] for q in top]) @ np.array([[.924, .383], [-.383, .924]]) / MATS[L]['m'] + .22; m.grid(L, top, True, uv=np.concatenate([uv, uv[:, :1]], 1), ang=70)      # weave and creases run straight across the top, not round
    if not lite:
        disc(m, 'Mahogany', [(0, H - .05), (r - .03, H - .05), (r - .02, H - .02)], 32); disc(m, 'Mahogany', [(r - .11, H - .05), (r - .11, H - .12), (r - .08, H - .12), (r - .08, H - .05)], 32)
        for i in range(4): b = i * pi / 2 + pi / 4; disc(m, 'Mahogany', [(0, 0), (.020, 0), (.028, .02), (.028, .04), (.018, .06), (.020, .09), (.032, .30), (.034, .48), (.024, .52), (.038, .54), (.038, H - .05)], 10, .56 * sn(b), 0, .56 * cs(b))
    y = H + .004
    for i in range(4):
        with m.at(0, y, 0, rot('y', 45 + 90 * i)):
            z = .495; q = 18 if lite else 26
            disc(m, B, [(.146, .001), (.150, .006), (.118, .004), (.08, .004)] if not lite else [(.150, .001), (.146, .006), (.09, .004)], q, 0, 0, z, 60); plate(m, 0, .005, z, .118, q, lite)
            if not lite: plate(m, 0, .019, z, .082, 22, 0, c(P, .75, .52, .16))
            with m.at(0, .012 if lite else .026, z): fan(m, 0, 0, 0, .105, lite, c(L, *WINE))
            cutlery(m, .178, z, 'knife', lite); cutlery(m, .212, z, 'spoon', lite); cutlery(m, -.180, z, 'fork', lite)
            if not lite: cutlery(m, -.210, z + .004, 'fork', lite)
            goblet(m, .165, .315, .155, .034, c(F, .42, .02, .10), lite); goblet(m, .245, .350, .130, .030, c(P, .72, .70, .44), lite)
    candelabra(m, y, lite)
    k = 7 if lite else 11
    for i in range(k):                                                                             # roses round the foot
        b = i / k * 2 * pi + .1; R = .108 + .014 * (-1) ** i; col = (c(P, .60, .03, .04), c(P, 1, .86, .74), c(P, .85, .28, .26))[i % 3]
        rose(m, R * sn(b), y + .010, R * cs(b), .029 + .004 * (i % 2), col, lite, rot('y', np.degrees(b)) @ rot('x', 28)); [leaf(m, R * sn(b), y + .008, R * cs(b), b + s, .066, .016, .10 + .2 * (s > 0), c(V, .9, .8, .9)) for s in ((.35,) if lite else (-.5, .45))]

# ---------- buffet
def oyster(m, x, y, z, a, s, lite):
    """half shell with the meat in it"""
    n = 8 if lite else 10; t = np.arange(n) / n * 2 * pi; o = lambda q, h, j=0: [(q * s * (.72 + .16 * cs(b)) * sn(b) * 1.0, h * s + j * s * .06 * (-1) ** i, q * s * (1.0 + .18 * cs(b)) * cs(b)) for i, b in enumerate(t)]
    with m.at(x, y, z, rot('y', a) @ rot('x', 10)):
        if lite: loft(m, c(P, .30, .27, .22), [o(.6, 0), o(1, .42, 1)], (0, 0), ang=20); m.grid(c(P, .95, .95, .92), [o(1, .42, 1), o(.62, .28)], True, ang=60); m.grid(c(P, .56, .50, .36), [o(.62, .28), o(0, .40)], True, ang=70); return
        loft(m, c(P, .30, .27, .22), [o(.55, 0), o(.86, .20, 1), o(1, .42, 1)], (0, 0), ang=75); m.grid(c(P, .97, .97, .95), [o(1, .42, 1), o(.90, .42, 1), o(.68, .20)], True, ang=75); m.grid(c(P, .30, .28, .25), [o(.70, .22), o(.62, .34)], True, ang=75); m.grid(c(P, .74, .69, .55), [o(.62, .34), o(.30, .42), o(0, .40)], True, ang=70)
def wedge(m, x, y, z, a, r, lite=0):
    """slice of lemon, cut side up"""
    with m.at(x, y, z, rot('y', a) @ rot('x', 20)):
        q = lin(0, pi, 4 if lite else 6); A0 = [(r * cs(t), 0, 0) for t in q]; lo = [(r * cs(t), -r * sn(t) * .75, 0) for t in q]; e = [(r * cs(t) * .9, 0, r * .42 * sn(t)) for t in q]; f = [(r * cs(t) * .9, 0, -r * .42 * sn(t)) for t in q]
        m.grid(c(P, 1, .72, .12), [lo, e], ang=60, flip=True); m.grid(c(P, 1, .72, .12), [lo, f], ang=60); m.grid(c(P, 1, .88, .40), [f, e], ang=60, flip=True)
def sweet(m, kind, y, r, lite):
    n = 7 if lite else 9
    if kind == 0:                                                                                  # cup cake
        if lite: m.lathe(c(P, .50, .10, .10), [(r * .6, 0), (r * .85, r * .8)], n, 0, y, 0); m.lathe(CREAM, [(r, r * .8), (0, r * 1.9)], n, 0, y, 0, None, 80); return
        m.lathe(c(P, .50, .10, .10), [(r * .62, 0), (r * .86, r * .8)], n, 0, y, 0, None, 88); m.lathe(CREAM, [(r * .86, r * .8), (r, r * .98), (r * .70, r * 1.28), (r * .5, r * 1.6), (0, r * 1.9)], n, 0, y, 0, None, 88); blob(m, c(P, .62, .02, .03), 0, y + r * 1.95, 0, r * .26, 5, 2)
    elif kind == 1:                                                                                # berry tart
        m.lathe(CRUST, [(r * .72, 0), (r, r * .5), (r * .82, r * .46)] if not lite else [(r * .72, 0), (r, r * .5)], n, 0, y, 0, None, 88); m.lathe(c(P, .62, .03, .05), [(r * (1 if lite else .82), r * .46), (r * .5, r * .78), (0, r * .9)], n, 0, y, 0, None, 80)
        if not lite: [blob(m, c(P, .75, .05, .07), r * .42 * sn(b), y + r * .82, r * .42 * cs(b), r * .27, 5, 2) for b in (0, 2.1, 4.2)]; blob(m, CREAM, 0, y + r * 1.0, 0, r * .28, 5, 2)
    else:                                                                                          # macaron
        col = (c(P, .62, .78, .42), c(P, 1, .62, .62), c(P, .95, .74, .36))[kind - 2]; h = r * .9
        m.lathe(col, [(r * .85, 0), (r, h * .34), (r * .86, h * .5), (r, h * .66), (0, h * 1.12)] if not lite else [(r * .85, 0), (r, h * .7), (0, h * 1.1)], n, 0, y, 0, None, 88)
def chafing(m, lite):
    """roll-top dish, lid rolled half open over a tray of roast potatoes and sausages"""
    n = 1 if lite else 3
    for x in (-1, 1):
        for z in (-1, 1): rod(m, B, [(x * .225, .006, z * .150), (x * .195, .020, z * .130), (x * .185, .065, z * .120), (x * .205, .125, z * .135)] if not lite else [(x * .22, 0, z * .145), (x * .19, .05, z * .12), (x * .205, .125, z * .135)], [.012, .009, .008, .010][:3 if lite else 4], 4 if lite else 6, (1, 0))
        disc(m, T + '|.5,.5,.52', [(.036, .004), (.036, .055), (.026, .058), (0, .058)] if not lite else [(.036, 0), (.036, .055), (0, .055)], 6 if lite else 10, x * .10, 0, 0, 40); disc(m, 'Lamp', [(0, .056), (.012, .068), (0, .092)], 4 if lite else 6, x * .10, 0, 0, 80)
    tower(m, B, [(.205, .125, .095), (.232, .150, .112), (.234, .152, .150), (.252, .172, .160), (.252, .172, .172), (.222, .142, .172), (.216, .136, .150)] if not lite else [(.215, .135, .098), (.234, .152, .150), (.252, .172, .172), (.222, .142, .172)], .03, n + 1 if lite else 4, caps=(0, 1), ang=40, k=.5)
    a = lin(1.35, pi, 9 if lite else 14); R = .158; arc = lambda rr: [[(x, .172 + rr * .95 * sn(q), rr * cs(q)) for x in ((-.236, .236) if lite else (-.236, .236))] for q in a]      # lid: +z edge lifted, back closed
    m.grid(B, arc(R), ang=50); m.grid(c(B, .55, .5, .5), arc(R - .006), ang=50, flip=True); f = arc(R)[0]; g0 = arc(R - .006)[0]; m.grid(B, [g0, f], ang=20, flip=True)
    for s in (-1, 1):
        E = [(s * .236, .172 + R * .95 * sn(q), R * cs(q)) for q in a]; O = (s * .236, .172, 0); Tt = [[O, E[i + (s > 0)], E[i + (s < 0)]] for i in range(len(a) - 1)]; m.tris(B, Tt, np.full((len(Tt), 3, 2), .2), 20); m.tris(c(B, .55, .5, .5), [[(p[0] - s * .004, p[1], p[2]) for p in q[::-1]] for q in Tt], np.full((len(Tt), 3, 2), .2), 20)
        with m.at(s * .240, .176, 0, rot('y', 90 * s)): dome(m, B, 0, 0, 0, .022, .014, 6 if lite else 10)
    q = 1.52; hy, hz = .172 + (R + .024) * .95 * sn(q), (R + .024) * cs(q); by, bz = .172 + R * .95 * sn(q), R * cs(q); rod(m, B, [(-.10, by, bz), (-.095, hy, hz), (.095, hy, hz), (.10, by, bz)], .0075, 4 if lite else 8, (0, 0), up=(0, bz - hz, hy - by))
    r = np.random.default_rng(3); m.quads(DARK, [[(-.217, .158, .137), (.217, .158, .137), (.217, .158, -.137), (-.217, .158, -.137)]], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    for i in range(10 if lite else 14):                                                            # left half potatoes, right half sausages, some parsley
        N = 5 if lite else 7; x = -.195 + (i % N) * .18 / (N - 1); z = (-.02, .075)[i // N] + r.uniform(-.015, .015)
        blob(m, c(F, 1, 1, .9) if i % 3 else c(F, 1, .75, .6), x, .168, z, .027 if not lite else .034, 6 if lite else 8, 3 if lite else 4, .8, 1.25, 1, rot('y', 60 * i))
    for i in range(4 if lite else 6): x = .035 + i * (.055 if lite else .034); rod(m, c(F, .62, .30, .35) if i % 2 else c(F, .75, .36, .4), [(x, .164, -.05), (x + .006, .176, -.03), (x + .008, .178, .07), (x + .002, .164, .115)] if not lite else [(x, .165, -.04), (x + .004, .178, .03), (x, .165, .11)], [.010, .0155, .0155, .009] if not lite else [.012, .022, .012], 6 if lite else 8, (1, 1))
    [leaf(m, -.10 + .05 * i, .192, .03 + .03 * (i % 2), i * 2.1, .045, .014, .25) for i in range(3 if lite else 6)]
def urn(m, x, y, z, ink, fruit, lite):
    n = 14 if lite else 22
    with m.at(x, y, z):
        disc(m, B, [(.086, 0), (.030, .030), (.030, .062), (.086, .084), (.086, .100), (0, .100)] if lite else [(.088, .003), (.080, .020), (.034, .032), (.030, .056), (.082, .078), (.088, .098), (0, .101)], n, ang=35)
        disc(m, ink, [(.079, .101), (.0803, .262), (0, .262)], n, ang=50); disc(m, W, [(.0803, .262), (.081, .322)], n, ang=70)      # full to the glass: a pane over the drink only turned it grey
        disc(m, B, [(.085, .318), (.085, .332), (.030, .368), (.010, .378), (.016, .396), (0, .410)] if lite else [(.087, .317), (.087, .332), (.074, .340), (.026, .368), (.010, .376), (.017, .392), (0, .410)], n, ang=40)
        for i in range(2 if lite else 3): b = i * 1.7 - .8; disc(m, fruit, [(.020, .0), (.020, .006), (0, .006)], 8 if lite else 11, .045 * sn(b), .260, .045 * cs(b), 30)
        rod(m, B, [(0, .125, .070), (0, .125, .118), (0, .098, .124)] if not lite else [(0, .125, .07), (0, .125, .12), (0, .10, .122)], [.009, .009, .007], 4 if lite else 8, (0, 1)); bx(m, B, 0, .150, .108, .034 if not lite else .03, .008, .010, 'y'); bx(m, B, 0, .138, .108, .007, .022, .007, 'yY')
def swag(m, x0, x1, y, z, n, rows, dep):
    """gathered cloth between two rosettes"""
    G2 = []
    for j, v in enumerate(lin(0, 1, rows)):
        a = lin(0, 1, n); s = 4 * a * (1 - a); yy = y - (.018 + dep * v) * s - .035 * v * (1 - s) ; G2.append(np.stack([x0 + (x1 - x0) * a, yy, z + (.012 + .020 * sn(pi * v)) * (.35 + .65 * s) + .0085 * (-1) ** j * s], 1))
    m.grid(G, G2[::-1], ang=50)
@shape(True)
def buffet_table(m, lite):
    Wd, Dp, H = 1.6, 1.0, .9; g = np.random.default_rng(9)
    tower(m, D, [(.8, .5, H - .027), (.8, .508, H - .012), (.798, .506, H + .001), (.785, .492, H + .003)] if not lite else [(.8, .505, H - .027), (.795, .5, H + .003)], .012, 1 if lite else 3, caps=(0, 1), ang=60, k=MATS[D]['m'], ax=None)
    def skirt(mat, ln, nf, per, rows, y0, y1, out, amp, seed, off=0, v0=0, v1=1):
        """pleated front, local: x along, +z out; the two ends stay put, so tables join side by side"""
        q = np.random.default_rng(seed); k = nf * per + 1; x = lin(-ln / 2, ln / 2, k); ph = lin(0, 2 * pi * nf, k); w = np.interp(lin(0, nf, k), range(nf + 1), .7 + .5 * q.random(nf + 1)); f = (sn(ph) + .25 * cs(2 * ph) - .25) * w
        vs = [v0 + (v1 - v0) * v for v in rows]; m.grid(mat, [np.stack([x, np.full(k, y1 + (y0 - y1) * v), out * v ** .7 + amp * f * (.30 + .70 * v) + off], 1) for v in vs[::-1]], ang=75)
    rs = [0, .35, 1] if lite else [0, .06, .13, .22, .36, .62, 1]; nf = 12 if not lite else 11; per = 4 if lite else 5; amp = .024
    with m.part('cloth', (0, 0, 0)):
        with m.at(0, 0, Dp / 2): skirt(D, Wd, nf, per, rs, .012, H - .012, .030, amp, 3); skirt(G, Wd, nf, per, [0, 1], .012, H - .012, .030, amp, 3, .004, .925, 1.0)
        for i in range(4): swag(m, -.8 + .4 * i + .01, -.4 + .4 * i - .01, H - .030, .515, 9 if lite else 13, 7 if lite else 11, .150)
        for i in range(5):
            x = max(-.772, min(.772, -.8 + .4 * i))
            with m.at(x, H - .045, .536): dome(m, G, 0, 0, 0, .027, .020, 6 if lite else 10, rows=((1, 0), (.62, .85), (0, .5)) if lite else ((1, 0), (.95, .5), (.6, .9), (.45, .55), (0, 1)), ang=40)
    bx(m, G, 0, H - .020, .511, 1.6, .016, .010, 'xXz') if lite else rod(m, G, [(-.8, H - .020, .511), (.8, H - .020, .511)], .009, 7, (0, 0), up=(0, 1, 0))
    with m.at(0, 0, -Dp / 2, rot('y', 180)): skirt(D, Wd, nf, per, [0, .3, 1], .012, H - .012, .025, amp, 5); skirt(G, Wd, nf, per, [0, 1], .012, H - .012, .025, amp, 5, .004, .925, 1.0)
    for s in (-1, 1):                                                                              # the sides fold inwards only
        with m.at(s * .782, 0, 0, rot('y', 90 * s)): skirt(D, 1.064, 7, per, [0, .3, 1], .012, H - .012, .004, .014, 6 + s); skirt(G, 1.064, 7, per, [0, 1], .012, H - .012, .004, .014, 6 + s, .003, .925, 1.0)
    y = H + .003
    with m.at(-.48, y, -.14): chafing(m, lite)
    # tiered stand
    with m.at(.02, y, -.22):
        n = 16 if lite else 26; rod(m, B, [(0, .04, 0), (0, .49, 0)], .007, 4 if lite else 8, (0, 0)); m.torus(B, 0, .505, 0, .023, .0055, 8 if lite else 16, 4 if lite else 6); disc(m, B, [(.075, 0), (.060, .012), (.012, .024), (.010, .05)], n, ang=40)
        for ti, (yy, r, k, sr) in enumerate(((.05, .170, 11, .026), (.215, .135, 8, .025), (.365, .098, 5, .024))):
            disc(m, B, [(.02, 0), (r * .8, .001), (r, .016), (r * .8, .008), (0, .008)] if lite else [(.015, -.012), (.02, 0), (r * .78, .001), (r * .95, .010), (r, .018), (r * .97, .019), (r * .92, .013), (r * .76, .008), (0, .008)], n, y=yy, ang=60)
            for i in range(k):
                b = i / k * 2 * pi + ti; kind = 2 + i % 3 if ti == 0 else 1 if ti == 1 else 0
                with m.at(r * .67 * sn(b), yy + .008, r * .67 * cs(b), rot('y', 40 * i)): sweet(m, kind, 0, sr, lite)
    # oysters on ice (the dish the game is named after)
    with m.at(-.27, y, .285):
        n = 20 if lite else 30; disc(m, T, [(.12, 0), (.175, .022), (.165, .024)] if lite else [(.110, 0), (.125, .004), (.168, .020), (.176, .024), (.172, .027), (.160, .022)], n, ang=40, sx=1.12); a = np.arange(n) / n * 2 * pi; q = g.random((4, n))
        ice = [[(rr * 1.12 * (1 + .05 * q[i, j]) * sn(b), h + .010 * q[i, j], rr * cs(b)) for j, b in enumerate(a)] for i, (rr, h) in enumerate(((.160, .020), (.120, .036), (.060, .044), (0, .046)))]; m.grid(c(P, .60, .76, .84), ice if not lite else [ice[0], ice[1], ice[3]], True, ang=8)
        for i in range(8): b = i / 8 * 2 * pi + .2; oyster(m, .128 * sn(b), .034, .112 * cs(b), np.degrees(b) + 180, .037, lite)
        for i in range(3): b = i / 3 * 2 * pi; oyster(m, .046 * sn(b), .050, .042 * cs(b), np.degrees(b) + 150, .034, lite)
        for i in range(2 if lite else 4): b = i / 4 * 2 * pi * (2 if lite else 1) + .6; wedge(m, .082 * sn(b), .062, .075 * cs(b), 70 * i, .022, lite)
        [leaf(m, .165 * sn(b), .026, .145 * cs(b), b, .045, .016, .12) for b in np.arange(6 if lite else 9) / (6 if lite else 9) * 2 * pi]
    # fruit bowl
    with m.at(.12, y, .270):
        n = 16 if lite else 26; disc(m, B, [(.055, 0), (.030, .020), (.095, .040), (.135, .075), (.125, .073), (.06, .045)] if lite else [(.055, 0), (.058, .006), (.030, .014), (.026, .026), (.060, .036), (.105, .052), (.134, .078), (.138, .082), (.130, .080), (.100, .058), (.05, .044)], n, ang=45)
        k = (9, 5) if lite else (12, 7)
        for (x, yy, z, r, col) in ((-.065, .095, .030, .040, c(P, .62, .05, .04)), (.010, .092, .072, .038, c(P, 1, .42, .06)), (.070, .095, .020, .040, c(P, 1, .42, .06)), (-.020, .094, -.055, .040, c(P, .46, .60, .12)), (.055, .095, -.060, .037, c(P, .62, .05, .04)), (-.080, .092, -.035, .036, c(P, 1, .42, .06)), (.0, .140, .005, .040, c(P, .46, .60, .12))):
            blob(m, col, x, yy, z, r, *k, .92); rod(m, DARK, [(x, yy + r * .85, z), (x + .006, yy + r * 1.2, z)], .0022, 3, (0, 1)) if not lite else None
        r = np.random.default_rng(1)
        for i in range(7 if lite else 14): u = (i + .5) / (7 if lite else 14); blob(m, c(P, .16, .05, .20) if i % 3 else c(P, .24, .07, .25), .085 + .055 * u + r.uniform(-.018, .018) * (1.2 - u), .125 - .055 * u + r.uniform(-.004, .010), .070 + .045 * u + r.uniform(-.020, .020) * (1.2 - u), .0145 if not lite else .019, 6 if lite else 7, 3 if lite else 4)
        for i in range(2 if lite else 3): b = .3 * i; rod(m, c(P, 1, .68, .08), [(-.03 + .085 * cs(t + 1.75), .110 + .022 * i + .055 * sn(t + 1.75) * .9 + .01, .035 - .028 * i + .012 * t) for t in lin(-.75, .95, 4 if lite else 7)], [.006, .017, .016, .004] if lite else [.005, .012, .0165, .0175, .016, .010, .004], 6, (1, 1), up=(0, 0, 1))
    # bread basket
    with m.at(.53, y, .255):
        wick = c(G, .80, .72, .60); n = 18 if lite else 30; disc(m, wick, [(.110, 0), (.135, .045), (.125, .043), (.10, .02), (0, .02)], n, ang=30, sx=1.35)
        if not lite:
            a = np.arange(23) / 22 * 2 * pi
            for s in (0, pi): rod(m, c(G, 1, .85, .65), [(.180 * sn(b), .047 + .004 * sn(b * 9 + s), .134 * cs(b) + .004 * cs(b * 9 + s)) for b in a], .0065, 4, (0, 0), up=(0, 1, 0))
            for h in (.020,): rod(m, c(G, .62, .55, .45), [((.113 + .025 * h / .045) * 1.35 * sn(b), h, (.113 + .025 * h / .045) * cs(b)) for b in a], .004, 3, (0, 0), up=(0, 1, 0))
        else: rod(m, c(G, 1, .85, .65), [(.180 * sn(b), .047, .134 * cs(b)) for b in np.arange(15) / 14 * 2 * pi], .008, 3, (0, 0), up=(0, 1, 0))
        lt = lambda u: np.interp(u, (0, .1, .5, .9, 1), (.25, .75, 1, .75, .25))
        for i, (x, yy, z, a, l, w) in enumerate(((-.02, .070, -.050, 8, .36, .030), (.03, .078, .015, -10, .34, .030), (-.03, .118, -.018, 4, .33, .028))):       # baguettes with slashes
            with m.at(x, yy, z, rot('y', a)):
                k = lin(0, 1, 5 if lite else 7); rod(m, c(F, 1, .92, .85), [((u - .5) * l, 0, 0) for u in k], [w * lt(u) for u in k], 7 if lite else 10, (1, 1), up=(0, 0, 1))
                [m.quads(c(P, .92, .66, .36), [[((u - .5) * l - .016, w * .985, .010), ((u - .5) * l + .004, w * .985, .012), ((u - .5) * l + .016, w * .985, -.010), ((u - .5) * l - .004, w * .985, -.012)]], [[(0, 0)] * 4], 10) for u in ((.3, .5, .7) if lite else (.22, .36, .50, .64, .78))]
        for i, (x, z, a) in enumerate(((-.10, .080, 20), (.00, .090, -8), (.10, .075, -30))):            # croissants
            with m.at(x, .066, z, rot('y', a)):
                k = lin(-1.25, 1.25, 9 if lite else 12); rod(m, CRUST, [(.050 * sn(t), .006 * cs(t), .038 * cs(t) - .02) for t in k], [.024 * cs(t) ** .7 * (1 + .10 * (-1) ** j) + .003 for j, t in enumerate(k)], 6 if lite else 8, (1, 1), up=(0, 1, 0), ang=62)
    urn(m, .42, y, -.21, c(P, 1, .45, .04), c(P, 1, .62, .10), lite); urn(m, .64, y, -.21, c(P, .62, .035, .06), c(P, 1, .80, .20), lite)
    # plates, napkins, name cards
    for j in range(3 if lite else 5): h = .0 + j * (.016 if lite else .008); disc(m, WHITE, [(.055, h), (.092, h + .012), (.088, h + .0135)], 18 if lite else 26, -.62, y, .29, 50)
    disc(m, RIM, [(.092, .045 if not lite else .045), (.080, .043 if not lite else .043)], 18 if lite else 26, -.62, y, .29); disc(m, WHITE, [(.080, .043 if not lite else .043), (.055, .038 if not lite else .038), (0, .038 if not lite else .038)], 18 if lite else 26, -.62, y, .29)
    for j in range(1 if lite else 3): h = .030 if lite else .010; bx(m, L + '|1,1,1', -.735, y + h * (j + .5), .37, .10, h * .85, .10, 'y')
    for x, z in ((-.27, .466), (.12, .440), (.53, .430)): m.quads(WHITE, [[(x - .032, y, z + .010), (x + .032, y, z + .010), (x + .032, y + .042, z - .004), (x - .032, y + .042, z - .004)], [(x + .032, y, z - .018), (x - .032, y, z - .018), (x - .032, y + .042, z - .004), (x + .032, y + .042, z - .004)]], np.zeros((2, 4, 2)), 10); bx(m, c(P, .35, .22, .10), x, y + .021, z + .0045, .040, .004, .001, 'xXyYz')

# ---------- kitchen
S0, S1, S2 = T, T + '|.86,.88,.90', T + '|.60,.62,.65'; KS = 1.7                                # steel: sheet, trim, shade; KS spreads the brushed picture so that it reads as a sheet, not as stripes
def sb(m, x, y, z, w, h, d, skip='', mat=S0, ch=.005, grain=None): (m.box(mat, x, y, z, w, h, d, ch, grain) if not skip else bx(m, mat, x, y, z, w, h, d, skip, grain, KS))
def steel(m, x, y, z, w, h, steps, field=1, mat=S0):
    """frame() with upright brushing"""
    frame(m, mat, x, y, z, w, h, steps, None, k=KS, grain='x'); i, dz = steps[-1]; a, b = w / 2 - i, h / 2 - i
    if field: put(m, mat, [[(x - a, y - b, z + dz), (x + a, y - b, z + dz), (x + a, y + b, z + dz), (x - a, y + b, z + dz)]], 'x', KS)
def pressed(m, x, y, z, w, h, mat=S0, d=.014, seg=0):
    """door skin with folded edges and a sunk field, facing +z"""
    steel(m, x, y, z, w, h, [(0, -d), (.002, -.001), (.004, 0), (.034, 0), (.042, -.006)], 1, mat)
def bow(m, x, y, z, l, horiz=1, r=.0065, o=.034, mat=S1, seg=6):
    q = [(-l / 2, 0), (-l / 2, o * .7), (-l / 2 + .010, o), (l / 2 - .010, o), (l / 2, o * .7), (l / 2, 0)]; rod(m, mat, [(x + a, y, z + b) if horiz else (x, y + a, z + b) for a, b in q], r, seg, (0, 0), up=(0, 1, 0) if horiz else (1, 0, 0))
    for a in (-l / 2, l / 2): dome(m, mat, x + a * horiz, y + a * (1 - horiz), z, r * 1.9, .004, seg, rows=((1, 0), (0, 1)), ang=30)
def pot(m, x, y, z, r, h, seg=12, lid=1, side=1, mat=S0, turn_=0):
    """straight stock pot with loop handles"""
    with m.at(x, y, z, rot('y', turn_)):
        disc(m, mat, [(r * .93, 0), (r, .012), (r, h - .006), (r * 1.035, h), (r * 1.0, h + .004)], seg, ang=40)
        if lid: disc(m, S1, [(r * 1.03, h + .003), (r * 1.03, h + .009), (r * .75, h + .020), (.022, h + .030), (0, h + .030)], seg, ang=30); disc(m, 'Black', [(.010, h + .028), (.009, h + .038), (.020, h + .044), (.018, h + .054), (0, h + .056)], 8, ang=40)
        else: disc(m, S2, [(r, h + .004), (r * .96, h - .01), (r * .96, h * .15), (0, h * .15)], seg, ang=40)
        for s in (-1, 1) if side else (): rod(m, S1, [(s * r * .98, h * .70, -.034), (s * (r + .030), h * .72, -.028), (s * (r + .030), h * .72, .028), (s * r * .98, h * .70, .034)], .0055, 5, (0, 0), up=(0, 1, 0))
def bowl(m, x, y, z, r, seg=18, mat=S0, inner=S1, deep=.66): disc(m, mat, [(r * .45, 0), (r * .80, r * deep * .42), (r * .98, r * deep * .95), (r * 1.05, r * deep), (r * 1.05, r * deep + .004), (r * .97, r * deep + .002)], seg, x, y, z, 60); disc(m, inner, [(r * .97, r * deep + .002), (r * .78, r * deep * .45), (r * .42, .010), (0, .010)], seg, x, y, z, 60)
def carrot(m, x, y, z, a, l=.17):
    with m.at(x, y, z, rot('y', a)): rod(m, c(P, .92, .24, .03), [(-l / 2, 0, 0), (-l / 2 + .008, 0, 0), (0, -.003, 0), (l / 2, -.010, 0)], [.008, .0165, .012, .002], 7, (1, 1), up=(0, 0, 1)); [leaf(m, -l / 2, 0, 0, -pi / 2 + s, .085, .010, .22) for s in (-.35, 0, .3)]
def tomato(m, x, y, z, r=.030): blob(m, c(P, .68, .045, .02), x, y, z, r, 14, 7, .82); [leaf(m, x, y + r * .80, z, b, r * .75, r * .18, .08) for b in np.arange(5) / 5 * 2 * pi]
@shape()
def kitchen_counter(m, lite=0):
    Wd, Dp, H = 1.6, .8, .9; h = Wd / 2; d = Dp / 2; zf = d - .030
    # top: a sheet folded down all round, with a hole for the sink
    x0, x1, z0, z1 = .275, .725, -.185, .235; ye = H - .045
    q = lambda a, b, e, f: [(a, H, f), (b, H, f), (b, H, e), (a, H, e)]; put(m, S0, [q(-h + .006, x0, -d + .03, d - .006), q(x1, h - .006, -d + .03, d - .006), q(x0, x1, z1, d - .006), q(x0, x1, -d + .03, z0)], 'z', KS)
    lip = [(d - .02, ye - .001), (d - .001, ye), (d, ye + .004), (d, H - .006), (d - .002, H - .0015), (d - .006, H)]; loft(m, S0, [[(x, y, z) for z, y in lip] for x in (-h, h)], (0, 0), close=False, ang=70, out=(0, 0, 1), grain='y', k=KS)
    for s in (-1, 1): put(m, S0, [[(s * h, ye, d), (s * h, ye, -d), (s * h, H - .004, -d), (s * h, H - .004, d)][::s], [(s * h, H - .004, d), (s * h, H - .004, -d), (s * (h - .006), H, -d), (s * (h - .006), H, d)][::s]], 'z', KS)
    sp = [(-d + .034, H), (-d + .026, H + .004), (-d + .022, H + .014), (-d + .020, H + .128), (-d + .016, H + .136), (-d + .002, H + .140), (-d, H + .134), (-d, ye)]; loft(m, S0, [[(x, y, z) for z, y in sp] for x in (-h, h)], (0, 0), close=False, ang=50, out=(0, 1, 0), grain='y', k=KS)
    for s in (-1, 1): flat_ = [(s * h, y, z) for z, y in sp]; cc = (s * h, H + .05, -d + .010); m.tris(S0, [[cc, flat_[i], flat_[i + 1]][::-s] for i in range(len(sp) - 1)], np.full((len(sp) - 1, 3, 2), .3), 10)
    # sink
    cx, cz, w, e = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
    R = [[(cx + a, y, cz + b) for a, b in rloop(w + o, e + o, max(.05 + o, .012), 5)] for o, y in ((.014, H + .0005), (.012, H + .003), (.002, H + .003), (-.004, H - .004), (-.010, H - .170), (-.030, H - .195), (-.16, H - .203))]
    m.grid(S1, R[:4], True, ang=50); m.grid(S0, R[3:], True, ang=60, uv=None)
    flo = [R[-1]]; ce = A(flo[0]).mean(0); m.tris(S0, [[flo[0][i], flo[0][(i + 1) % 20], ce] for i in range(20)], np.full((20, 3, 2), .4), 60)
    disc(m, S1, [(.040, 0), (.034, .004), (.026, .001)], 14, cx, H - .203, cz - .05); disc(m, 'Black', [(.026, .0005), (0, .0005)], 10, cx, H - .203, cz - .05)
    # tap: deck plate, two levers, swan neck
    tz = -.290; tower(m, S1, [(.110, .024, H), (.110, .024, H + .010), (.104, .018, H + .014)], .018, 4, cx, tz, ang=40)
    disc(m, S1, [(.022, .012), (.022, .030), (.014, .038), (.014, .060), (.017, .064), (.0115, .072)], 12, cx, H, tz); rod(m, S1, [(cx, H + .07, tz), (cx, H + .235, tz)] + [(cx, H + .235 + .072 * sn(a), tz + .072 - .072 * cs(a)) for a in lin(.35, pi, 8)] + [(cx, H + .205, tz + .144)], .0105, 10, (0, 0)); disc(m, S1, [(.0145, .001), (.0145, .022), (.0105, .026)], 9, cx, H + .188, tz + .144); disc(m, 'Black', [(0, 0), (.0110, 0)][::-1], 8, cx, H + .1885, tz + .144)
    for s in (-1, 1): disc(m, S1, [(.015, .012), (.013, .040), (.017, .044), (.015, .056), (0, .060)], 10, cx + s * .078, H, tz); rod(m, S1, [(cx + s * .078, H + .050, tz), (cx + s * .115, H + .058, tz + .012), (cx + s * .135, H + .066, tz + .020)], [.006, .005, .0065], 6, (0, 1)); disc(m, (c(P, .6, .03, .03), c(P, .05, .12, .42))[s > 0], [(.007, .058), (.006, .0625), (0, .063)], 7, cx + s * .078, H, tz)
    # frame, feet, back, sides
    for x in (-1, 1):
        for z in (-1, 1): X, Z = x * (h - .036), z * (d - .055); tower(m, S1, [(.0215, .0215, .085), (.0215, .0215, ye)], .006, 2, X, Z, (0, 0), k=KS); disc(m, 'Black', [(.024, 0), (.026, .012), (.014, .022)], 10, X, 0, Z); disc(m, S1, [(.011, .020), (.011, .062), (.020, .064), (.020, .088)], 8, X, 0, Z, 30)
        sb(m, x * (h - .020), .505, 0, .010, .69, .64, 'yYzZ', S0, grain='z')
    sb(m, 0, .515, -d + .046, 1.54, .72, .010, 'xXyY', S0, grain='x'); [sb(m, 0, y, -d + .038, 1.52, .026, .010, 'xXZ', S1) for y in (.30, .62)]
    # shelves with a turned-down lip
    def shelf(xa, xb, y): sb(m, (xa + xb) / 2, y, -.010, xb - xa, .012, .64, 'xXzZ', S0); loft(m, S1, [[(x, y + a, .310 + b) for b, a in ((-.004, .006), (.006, .005), (.008, -.022), (0, -.026))] for x in (xa, xb)], (0, 0), close=False, out=(0, 0, 1), grain='x', k=KS)
    shelf(-.755, .285, .17); shelf(-.755, .285, .455); sb(m, .53, .165, 0, .47, .012, .66, 'xXzZ', S0); sb(m, .290, .50, 0, .014, .68, .68, 'yYz', S1); sb(m, .758, .5, zf - .012, .020, .69, .026, 'xyYz', S1); sb(m, .53, .845, zf - .012, .47, .022, .026, 'yYz', S1); sb(m, .53, .178, zf - .012, .47, .022, .026, 'yYz', S1)
    # drawers and door
    sb(m, -.235, .695, .305, 1.04, .014, .06, 'xXz', S1); sb(m, -.235, .775, .02, 1.04, .010, .60, 'xXzZY', S2)
    for x in (-.4975, .0275): pressed(m, x, .775, zf + .006, .510, .140); bow(m, x, .772, zf + .006, .17); frame(m, S1, x - .185, .812, zf + .006, .070, .026, [(0, 0), (.001, .004), (.005, .004), (.006, .001)], WHITE)
    pressed(m, .525, .510, zf + .006, .445, .640); bow(m, .335, .60, zf + .006, .16, 0)
    for y in (.27, .75): m.cyl(S1, .752, y, zf + .010, .0075, .070, 8); sb(m, .732, y, zf + .007, .030, .052, .004, 'z', S1)
    for i in range(6): y = .255 + i * .020; loft(m, S2, [[(x, y - .006, zf + .0005), (x, y - .003, zf + .008), (x, y + .008, zf + .0005)] for x in (.42, .63)], (1, 1), close=False, out=(0, 0, 1), k=KS)      # louvres
    # pots below
    pot(m, -.56, .176, .02, .150, .195, 24, 1, 1, S0, 20); pot(m, -.20, .176, .04, .120, .140, 22, 1, 1, S1, -15); [disc(m, S0, [(.095, .0), (.120, .028), (.118, .029)], 20, .10, .176 + .012 * i, .03) for i in range(4)]; bowl(m, .10, .222, .03, .112, 14)
    for i in range(4): sb(m, -.52, .470 + i * .016, .02, .42, .004, .30, 'y', S1 if i % 2 else S0); loft(m, S1, [[(-.52 + a * .5, .470 + i * .016 + dy, .02 + b * .5) for a, b in ((-w_, -d_), (w_, -d_), (w_, d_), (-w_, d_))] for w_, d_, dy in ((.42, .30, .001), (.436, .316, .013))], (0, 0), ang=20, k=KS)      # baking trays
    disc(m, c(P, .92, .86, .70), [(.075, 0), (.088, .02), (.088, .150), (.070, .165)], 20, -.10, .461, .05); disc(m, c(P, .42, .05, .05), [(.0885, .060), (.0885, .110)], 20, -.10, .461, .05); disc(m, 'Wood', [(.074, .163), (.076, .185), (0, .186)], 20, -.10, .461, .05)      # flour crock
    disc(m, c(P, .92, .86, .70), [(.055, 0), (.065, .015), (.065, .110), (.052, .122)], 18, .10, .461, .08); disc(m, c(P, .42, .05, .05), [(.0655, .042), (.0655, .080)], 18, .10, .461, .08); disc(m, 'Wood', [(.056, .120), (.058, .138), (0, .139)], 18, .10, .461, .08)
    # on top
    m.box('Wood', -.46, H + .016, .13, .44, .030, .28, .008, 'x'); disc(m, 'Dark', [(.013, 0), (0, 0)], 10, -.275, H + .0315, .13)
    yb = H + .031; carrot(m, -.58, yb + .016, .055, 12); carrot(m, -.56, yb + .016, .100, -6); [disc(m, c(P, .95, .30, .04), [(.0135, 0), (.0135, .005), (0, .0055)], 8, -.42 + .021 * i, yb, .08 + .012 * (i % 2)) for i in range(5)]
    tomato(m, -.60, yb + .024, .200); tomato(m, -.535, yb + .024, .225, .028); disc(m, c(P, .68, .045, .02), [(.020, 0), (.028, .012), (.027, .017)], 10, -.47, yb, .205); disc(m, c(P, .90, .20, .09), [(.027, .017), (0, .017)], 10, -.47, yb, .205)
    # cook's knife
    k = yb + .001; loft(m, S1, [[(x, k, .165), (x, k + .003, .165), (x, k + .001, z), (x, k, z)] for x, z in ((-.40, .208), (-.32, .206), (-.26, .190), (-.225, .168))], (1, 0), ang=20); rod(m, 'Black', [(-.40, k + .008, .176), (-.45, k + .009, .177), (-.505, k + .008, .181)], [.0095, .0085, .0105], 6, (1, 1), (1, .8), up=(0, 1, 0)); [disc(m, S1, [(.003, .0), (0, .001)], 5, x, k + .0165, .177) for x in (-.425, -.46)]
    bowl(m, .060, H, -.14, .140, 26)
    for i, (x, yy, z, r, tilt, col) in enumerate(((-.058, .052, -.030, .041, 12, (.40, .60, .08)), (.026, .050, -.062, .040, -10, (.46, .62, .10)), (.064, .052, .022, .041, 14, (.38, .58, .07)), (-.022, .050, .060, .040, -8, (.62, .10, .05)), (.004, .098, -.004, .041, 9, (.44, .62, .09)))):      # apples
        with m.at(.060 + x, H + yy, -.14 + z, rot('z', tilt) @ rot('x', tilt * 1.4)):
            disc(m, c(P, *col), [(0, -.80 * r), (.42 * r, -.86 * r), (.82 * r, -.50 * r), (1.0 * r, .10 * r), (.90 * r, .56 * r), (.55 * r, .84 * r), (.22 * r, .78 * r), (0, .58 * r)], 14, ang=89); rod(m, DARK, [(0, r * .56, 0), (.004, r * 1.12, .002)], .0018, 4, (0, 1))
            if i % 2 == 0: leaf(m, .003, r * .85, 0, i * 1.9, .030, .009, .35)
    bowl(m, .045, H, .185, .085, 24)
    # crock with ladle, whisk and spatula
    X, Z = -.24, -.235; disc(m, c(P, .92, .86, .70), [(.050, 0), (.058, .008), (.056, .125), (.060, .132), (.054, .132), (.052, .118), (0, .100)], 20, X, H, Z, 40); disc(m, c(P, .42, .05, .05), [(.0580, .085), (.0575, .105)], 20, X, H, Z)
    rod(m, 'Wood', [(X - .02, H + .10, Z), (X - .055, H + .225, Z + .01)], .006, 5, (0, 1)); blob(m, 'Wood', X - .064, H + .258, Z + .012, .026, 7, 4, 1.4, .9, .35, rot('z', 15)); rod(m, S1, [(X + .015, H + .10, Z + .01), (X + .05, H + .270, Z + .015), (X + .062, H + .285, Z + .015)], .0045, 5, (0, 1)); rod(m, S1, [(X, H + .1, Z - .02), (X + .006, H + .20, Z - .03)], .006, 5, (0, 0))
    for i in range(3): b = i * pi / 3; rod(m, S1, [(X + .006 + .026 * sn(u) * cs(b), H + .20 + .055 * (1 - cs(u)) , Z - .03 + .026 * sn(u) * sn(b)) for u in lin(0, 2 * pi, 9)], .0016, 3, (0, 0), up=(sn(b), 0, -cs(b)))
    for j in range(4): disc(m, WHITE, [(.060, j * .009), (.108, j * .009 + .011), (.105, j * .009 + .013)], 26, -.62, H, -.215, 50)
    disc(m, RIM, [(.105, .040), (.094, .038)], 26, -.62, H, -.215); disc(m, WHITE, [(.094, .038), (.062, .031), (0, .031)], 26, -.62, H, -.215)

# ---------- cupboard
def saucer_stack(m, x, y, z, r, k, seg=16, step=.009):
    for j in range(k): disc(m, WHITE, [(r * .55, j * step), (r, j * step + .012), (r * .96, j * step + .0135)], seg, x, y, z, 50)
    h = (k - 1) * step; disc(m, RIM, [(r * .96, h + .0135), (r * .84, h + .011)], seg, x, y, z); disc(m, WHITE, [(r * .84, h + .011), (r * .55, h + .005), (0, h + .005)], seg, x, y, z)
def cup(m, x, y, z, r, h, seg=8, a=0, up=1):
    prof = [(r * .62, 0), (r * .92, h * .35), (r, h), (r * .93, h)]
    if up: disc(m, WHITE, prof[:3], seg, x, y, z, 60); disc(m, RIM, [(r, h), (r * .92, h * .9)], seg, x, y, z, 50); disc(m, c(P, .8, .8, .8), [(r * .92, h * .9), (r * .8, h * .3), (0, h * .15)], seg, x, y, z, 60)
    else: disc(m, RIM, [(r, 0), (r * .99, h * .12)], seg, x, y, z, 60); disc(m, WHITE, [(r * .99, h * .12), (r * .92, h * .65), (r * .62, h), (0, h * .97)], seg, x, y, z, 45)
    with m.at(x, y, z, rot('y', a)): rod(m, WHITE, [(r * .93, h * .80, 0), (r * 1.45, h * .78, 0), (r * 1.45, h * .40, 0), (r * .88, h * .30, 0)] if up else [(r * .93, h * .25, 0), (r * 1.45, h * .28, 0), (r * 1.42, h * .62, 0), (r * .86, h * .70, 0)], r * .11, 4, (0, 0), up=(0, 0, 1))
def bowls(m, x, y, z, r, k, seg=15):
    for j in range(k): q = y + j * r * .24; disc(m, WHITE, [(r * .45, 0), (r * .85, r * .30), (r, r * .58), (r * .96, r * .59)], seg, x, q, z, 60)
    disc(m, RIM, [(r * .96, r * .59), (r * .93, r * .50)], seg, x, q, z); disc(m, c(P, .85, .85, .85), [(r * .93, r * .50), (r * .7, r * .2), (0, r * .1)], seg, x, q, z, 60)
@shape()
def kitchen_cupboard(m, lite=0):
    Wd, Dp, H = 1.35, .66, 2.2; h = Wd / 2; z = Dp / 2; zu = z - .105                               # zu = front of the upper part
    # carcase: sides, back, floor, tops
    for s in (-1, 1):
        sb(m, s * (h - .012), .55, -.010, .024, .80, Dp - .03, 'yYz', S0, grain='z'); sb(m, s * (h - .012), 1.565, -.055, .024, 1.20, Dp - .135, 'yYz', S0, grain='z'); sb(m, s * (h - .017), 1.565, zu - .012, .034, 1.20, .026, 'yYz', S1, grain='y')
        with m.at(s * h, 0, 0, rot('y', 90 * s)): frame(m, S1, s * .005, .56, .0005, .50, .60, [(0, 0), (.004, .005), (.016, .005), (.022, 0)], None, k=KS); frame(m, S1, s * .055, 1.60, .0005, .40, .92, [(0, 0), (.004, .005), (.016, .005), (.022, 0)], None, k=KS)
        for q in (-1, 1): X, Z = s * (h - .055), q * (z - .070); disc(m, 'Black', [(.026, 0), (.028, .014), (.016, .024)], 10, X, 0, Z); disc(m, S1, [(.013, .022), (.013, .070), (.024, .072), (.024, .125)], 10, X, 0, Z, 30)
    sb(m, 0, 1.13, -z + .015, 1.34, 2.04, .012, 'xXyY', S0, grain='x'); sb(m, 0, .140, 0, 1.36, .034, Dp - .006, '', S1, .006)
    # worktop with a rolled front, thin cornice on top
    tower(m, S0, [(h + .012, z + .004, .930), (h + .016, z + .010, .938), (h + .016, z + .010, .956), (h + .012, z + .006, .964), (h - .004, z - .006, .966)], .012, 3, caps=(0, 1), ang=60, k=KS)
    tower(m, S1, [(h - .004, z - .085, 2.140), (h + .006, z - .075, 2.150), (h + .010, z - .070, 2.176), (h + .016, z - .064, 2.184), (h + .016, z - .064, 2.196), (h + .010, z - .070, 2.200)], .010, 2, 0, -.034, (0, 1), ang=35, k=KS)
    sb(m, 0, .925, 0, 1.345, .012, Dp - .012, 'Y', S1)
    for y in (.900, .178): sb(m, 0, y, z - .028, 1.31, .022, .054, 'xXz', S1)                         # door rails
    # sliding doors: node, side, plane
    for i in range(2):
        s = (-1, 1)[i]; X = s * .3305; zz = z - .008 - i * .022
        with m.part(f'door_{i}', (0, 0, 0)):
            steel(m, X, .55, zz, .663, .738, [(0, -.014), (.002, -.001), (.005, 0), (.050, 0), (.058, -.007), (.066, -.007), (.080, -.002)]); put(m, S2, [[(X + .3315, .181, zz - .014), (X - .3315, .181, zz - .014), (X - .3315, .919, zz - .014), (X + .3315, .919, zz - .014)]], 'y', KS)
            hx = s * .568; frame(m, S1, hx, .60, zz - .002, .046, .180, [(0, 0), (.003, .0045), (.008, .0045), (.011, .0008)], 'Black')
            [bolt(m, S1, X + a * .306, .55 + b * .343, zz, .006, .003) for a in (-1, 1) for b in (-1, 1)]
    # plate rack: round bars, plates standing in it
    yr = 1.250; sb(m, 0, yr - .010, -.050, 1.30, .012, .50, 'xXz', S0); sb(m, 0, yr - .022, zu - .020, 1.302, .040, .012, 'xXz', S1)
    for zz in (-.215, .095): [rod(m, S1, [(-.645, y, zz), (.645, y, zz)], .0065, 5, (0, 0), up=(0, 0, 1)) for y in (yr + .030, yr + .115)]
    N = 13; px = [-.585 + .083 * i for i in range(N + 2)]
    for x in px: [rod(m, S1, [(x, yr + .002, zz), (x, yr + .118, zz)], .0045, 3, (0, 0)) for zz in (-.215, .095)]; rod(m, S1, [(x, yr + .030, -.215), (x, yr + .030, .095)], .0045, 3, (0, 0), up=(0, 1, 0))
    for i in range(N):
        if i in (8, 11): continue                                                                 # two are in use
        r = .128 if i < 9 else .105
        with m.at(px[i] + .040, yr + .034 + r, -.060, rot('z', -90 + 7)): disc(m, WHITE, [(0, 0), (r * .58, 0), (r, .015)], 20, ang=60); disc(m, RIM, [(r, .015), (r * .88, .0135)], 20, ang=60); disc(m, WHITE, [(r * .88, .0135), (r * .62, .006), (0, .006)], 20, ang=60)
    # upper cupboard: glazed doors, crockery behind
    sb(m, 0, 1.615, -.055, 1.302, .024, Dp - .135, 'xXz', S0); sb(m, 0, 1.885, -.080, 1.302, .012, Dp - .20, 'xXz', S1); sb(m, 0, 2.128, zu - .014, 1.302, .030, .026, 'xXyYz', S1); sb(m, 0, 1.88, zu - .016, .018, .48, .020, 'yYz', S1)
    for s in (-1, 1):
        X = s * .3205; w, hh = .630, .480; y = 1.872
        steel(m, X, y, zu + .012, w, hh, [(0, -.016), (.002, -.001), (.005, 0), (.046, 0), (.052, -.004), (.052, -.012)], 0); m.quads(W, [[(X - w / 2 + .05, y - hh / 2 + .05, zu + .003), (X + w / 2 - .05, y - hh / 2 + .05, zu + .003), (X + w / 2 - .05, y + hh / 2 - .05, zu + .003), (X - w / 2 + .05, y + hh / 2 - .05, zu + .003)]], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
        bow(m, s * .029, 1.800, zu + .012, .130, 0, .006, .030)
        for yy in (1.70, 2.05): m.cyl(S1, s * .640, yy, zu + .016, .0075, .060, 8); sb(m, s * .612, yy, zu + .013, .048, .034, .004, 'z', S1)
    yy = 1.628; zz = .035
    saucer_stack(m, -.50, yy, zz, .100, 5); bowls(m, -.27, yy, zz, .078, 3); [cup(m, x, yy, zz + .04, .040, .070, 7, a) for x, a in ((-.115, 200), (.115, -30))]; bowls(m, .30, yy, zz, .085, 4); saucer_stack(m, .51, yy, zz, .092, 4)
    yy = 1.892; [cup(m, -.545 + i * .115, yy, zz + .05, .038, .068, 8, -60 + 20 * i, i % 2) for i in range(4)]
    for i in range(5): disc(m, W, [(.026, 0), (.033, .10), (.026, .008), (0, .008)], 7, .10 + i * .098, yy, zz + .04, 60)
    # on the worktop: tureen, cups upside down on a tray, a folded cloth
    yy = .966; Z = .03
    with m.at(-.38, yy, Z):
        disc(m, WHITE, [(.070, 0), (.074, .008), (.050, .020), (.095, .045), (.130, .085), (.132, .115), (.138, .120)], 24, ang=60, sx=1.18); disc(m, RIM, [(.138, .120), (.138, .127), (.128, .130)], 24, ang=60, sx=1.18); disc(m, WHITE, [(.128, .130), (.095, .155), (.040, .172), (.016, .176)], 24, ang=60, sx=1.18); disc(m, RIM, [(.010, .174), (.010, .184), (.020, .194), (.014, .206), (0, .209)], 9, ang=60)
        for s in (-1, 1): rod(m, WHITE, [(s * .150, .100, -.030), (s * .188, .108, -.022), (s * .188, .108, .022), (s * .150, .100, .030)], .0075, 5, (0, 0), up=(0, 1, 0))
    tower(m, S1, [(.200, .130, yy), (.214, .144, yy + .014), (.210, .140, yy + .015), (.196, .126, yy + .003)], .02, 3, .16, Z, ang=40, k=KS)
    for i in range(8): cup(m, .035 + (i % 4) * .083, yy + .003, Z + (.062, -.045)[i // 4], .035, .062, 10, 40 + 50 * i, 0)
    saucer_stack(m, .515, yy, Z, .096, 6)
if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, mid, kw = S[n]
        for lite in (0, 1) if mid else (0,):
            m = Din(n); f(m, lite); p = os.path.join(ROOT, DIR, n + '_mid' * lite + '.glb'); tri, size = m.save(p, **kw); print(f'{n + "_mid" * lite:20s}{tri:6d} tris {os.path.getsize(p) / 1000:4.0f} KB {size}', flush=True)
            if not lite: I['categories'][DIR]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
