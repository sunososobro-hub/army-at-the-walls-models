"""Bar counter and bottle cabinet of the lounge and the sun deck (#209).
python3 tools/cruise/bar.py [name ...]
Same origin, outer size, node name and material names as the first set in ship.py; `Name|r,g,b` paints with vertex colour, see service.py. Bottles, labels and stoppers all share `Porcelain`."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from service import *
S.clear(); DIR = 'furniture/dining'; M, G, B, P = 'Mahogany', 'GreenMarble', 'Brass', 'Porcelain'

class Bar(Svc):
    def bake(s, **kw):
        out = super().bake(**kw); q = iter(s.rgb); L = []
        for mats in out.values():
            for b, (U, _, _) in mats.items(): c = next(q); L.append(.20 + .80 * c if b == M else np.maximum(c, .0) if b == P else c)     # polished wood and glass never go black in a corner
        s.rgb = L; return out

def along(m, mat, prof, x0, x1, caps=(1, 1), ang=30, **kw): loft(m, mat, [[(x, y, z) for z, y in prof] for x in (x0, x1)], caps, ang=ang, **kw)
def cornice(m, mat, y, z, w, prof, back):
    """moulding along the front that returns down both sides; profile (out, up)"""
    R = [[(-w / 2 - o, y + v, back), (-w / 2 - o, y + v, z + o), (w / 2 + o, y + v, z + o), (w / 2 + o, y + v, back)] for o, v in prof]; loft(m, mat, R, (0, 0), close=False, ang=25, out=(0, 0, 1))
def panel(m, x, y, z, w, h, stile=.055, brass=0, d=.010):
    """stiles and rails, a bead, a sunk edge and a raised field, all one skin facing +z"""
    frame(m, M, x, y, z, w, h, [(0, 0), (stile, 0), (stile + .005, d * .8), (stile + .016, d * .6), (stile + .022, -d * 1.2), (stile + .058, 0)], M)
    if brass: frame(m, B, x, y, z, w, h, [(stile + .064, 0), (stile + .068, .006), (stile + .076, .006), (stile + .080, 0)])

# ---------- bottles: rows of (radius, height), as parts of the full height; the first colour is the drink, then glass, then stopper
KIND = {
 'whisky': ([(.92, 0), (1, .03), (1, .60), (.88, .67), (.36, .75), (.34, .86)], (.12, .48)), 'wine': ([(.95, 0), (1, .02), (1, .55), (.80, .66), (.40, .76), (.36, .86)], (.14, .42)),
 'gin': ([(.94, 0), (1, .02), (1, .66), (.80, .72), (.42, .76), (.40, .88)], (.10, .54)), 'round': ([(.62, 0), (.92, .08), (1, .26), (.80, .44), (.34, .56), (.30, .78)], (.17, .36)),
 'decanter': ([(.90, 0), (1, .04), (.98, .30), (.66, .46), (.30, .56), (.40, .72)], None)}
INK = {'amber': (.33, .11, .015), 'rust': (.22, .055, .015), 'green': (.035, .11, .035), 'clear': (.42, .48, .45), 'blue': (.03, .08, .20), 'dark': (.045, .03, .02), 'gold': (.62, .34, .05), 'red': (.24, .015, .015)}
CAPS = [(.03, .03, .03), (.25, .03, .02), (.50, .33, .10), (.16, .08, .035)]; LABEL = [(.80, .70, .50), (.03, .03, .035), (.84, .78, .66), (.28, .03, .025), (.62, .46, .20)]
pc = lambda c, k=1: P + '|' + ','.join(f'{min(1, v * k):.2f}' for v in c)
def bottle(m, x, y, z, r, h, kind, ink, cap=0, lab=0, seg=8, half=False):
    prof, tag = KIND[kind]; a = lin(-1.75, 1.75, 6) if half else np.arange(seg) / seg * 2 * pi
    ring = lambda q, v: [(x + r * q * sn(t), y + h * v, z + r * q * cs(t)) for t in a]; g = lambda mat, L, ang=60: m.grid(mat, [ring(*q) for q in L], not half, ang=ang)
    c = INK[ink]; i = 4 if ink in ('green', 'dark', 'blue') else 3; g(pc(c), prof[:i + 1]); g(pc([.6 * v + .10 for v in c]) if i == 3 else pc(c), prof[i:])                   # above the drink the glass is lighter
    n, v = prof[-1]; g(pc(CAPS[cap]) if kind != 'decanter' else pc((.50, .50, .44)), [(n * 1.18, v - .02), (n * 1.18, 1), (0, 1)] if kind != 'decanter' else [(.16, .72), (.42, .84), (.22, .97), (0, 1)], 50)
    if tag:
        t0, t1 = tag; q = 1.02; rr = [(q, t0), (q, t1)] if kind != 'round' else [(.98, t0), (.97, t1)]; k = [i for i, t in enumerate(a) if abs((t + pi) % (2 * pi) - pi) < .9] if not half else [1, 2, 3, 4]; k = k if half else sorted(k, key=lambda i: (a[i] + pi) % (2 * pi))
        L = lambda lo, hi, o=0: [[(x + (r * q + o) * sn(a[i]), y + h * (t0 + (t1 - t0) * u), z + (r * q + o) * cs(a[i])) for i in k] for q, u in ((rr[0][0], lo), (rr[1][0], hi))]
        m.grid(pc(LABEL[lab]), L(0, 1), ang=60); m.grid(pc((.30, .05, .04) if lab in (0, 2) else (.62, .46, .20)), L(.56, .74, .0012), ang=60)
def tumbler(m, x, y, z, drink=1):
    m.lathe('Glass', [(.030, 0), (.036, .1)], 8, x, y, z); m.lathe('Glass', [(.0, .012), (.029, .012)][::-1], 8, x, y, z) if not drink else m.lathe('Food', [(.028, .004), (.032, .042), (0, .042)], 8, x, y, z)

# ---------- counter
@shape()
def bar_counter(m, lite=0):
    W = 1.6; h = W / 2; zf = .300; y0, y1 = .12, 1.05
    bx(m, G, 0, .06, .02, W, .12, .64, 'y', 'x')
    for s in (-1, 1): panel(m, s * .4, (y0 + y1) / 2, zf, .70, y1 - y0, .06, 1, .013)
    F = [(-.050, 0), (-.050, .024), (-.036, .024), (-.029, .014), (-.013, .014), (-.006, .024)]; F += [(-a, b) for a, b in F[::-1]]                          # pilaster with two flutes; the half ones at the ends meet those of the next counter
    for x, f, w, c in ((0, F, .10, 0), (-h, [(0, 0), (0, .024)] + F[6:], .05, 1), (h, F[:6] + [(0, .024), (0, 0)], .05, -1)):
        loft(m, M, [[(x + a, y, zf + b) for a, b in f] for y in (.27, 1.05)], (0, 0), close=False, ang=20, out=(0, 0, 1), grain='y'); cx = x + c * (w / 2)
        e = .006
        bx(m, M, cx + c * e / 2, .195, zf + .014, w + e * (1 if c else 2), .15, .038, 'zy', 'y')
        ww = w * .78; cx = x + c * ww / 2; o = [(zf, .79), (.335, .79), (.340, .84), (.352, .90), (.385, .945), (.420, .965), (.430, .99), (.430, 1.05), (zf, 1.05)]    # bracket that carries the marble
        along(m, M, o, cx - ww / 2, cx + ww / 2, (1, 1), 35)
    along(m, G, [(-.38, 1.05), (-.38, 1.11), (.436, 1.11), (.453, 1.103), (.460, 1.086), (.455, 1.066), (.436, 1.055), (.42, 1.05)], -h, h, ang=50, grain='x')
    along(m, B, [(.424, 1.036), (.446, 1.036), (.446, 1.056), (.424, 1.056)], -h, h)
    rod(m, B, [(-h, .2, .48), (h, .2, .48)], .022, 8, up=(0, 1, 0))
    for s in (-1, 1):                                                                                 # rail brackets: plate, arm, collar
        dome(m, B, s * .4, .085, .34, .030, .012, 8, rows=((1, 0), (.8, 1), (0, 1)), ang=30); rod(m, B, [(s * .4, .085, .345), (s * .4, .088, .43), (s * .4, .12, .468), (s * .4, .19, .48)], .011, 5, (0, 0)); rod(m, B, [(s * .4 - .022, .2, .48), (s * .4 + .022, .2, .48)], .028, 8, up=(0, 1, 0))
    for s in (-1, 1):                                                                                 # ends, seen only where a row stops
        with turn(m, s * h, 0, 0, 90 * s): frame(m, M, 0, (y0 + y1) / 2, 0, .62, y1 - y0, [(0, 0), (.075, 0), (.084, -.010), (.095, -.010), (.135, -.001)], M)
    with m.at(0, 0, 0, rot('y', 180)):                                                                # working side: open shelves and three drawers
        D = M + '|.62,.60,.60'; zb = .31; xm = .06
        for x, w in ((-h + .02, .04), (xm, .04), (h - .02, .04)): bx(m, M, x, .585, zb - .16, w, .93, .32, 'zyY' + ('x' if x < 0 else 'X' if x > .5 else ''), 'y')
        bx(m, M, 0, 1.015, zb - .02, W - .08, .07, .04, 'xXzY', 'x'); put(m, D, [[(-h, .12, zb - .30), (xm, .12, zb - .30), (xm, 1.05, zb - .30), (-h, 1.05, zb - .30)]], 'x')
        for y in (.14, .56): bx(m, M, (xm - h) / 2, y, zb - .16, xm + h - .08, .03, .30, 'xXz' + ('y' if y < .2 else ''), 'x')
        for i in range(3):
            y = .27 + i * .285; cx = (xm + h) / 2; w = h - xm - .05; frame(m, M, cx, y, zb - .018, w + .01, .285, [(0, 0), (.006, 0), (.006, .014), (.012, .020)], M); rod(m, B, [(cx - .07, y + .03, zb), (cx - .06, y + .03, zb + .022), (cx + .06, y + .03, zb + .022), (cx + .07, y + .03, zb)], .007, 4, (0, 0), up=(0, 1, 0))
        for x, y, r, t, k, c, l in ((-.66, .155, .040, .31, 'wine', 'dark', 0), (-.53, .155, .040, .30, 'wine', 'green', 4), (-.38, .155, .043, .27, 'whisky', 'rust', 1), (-.60, .575, .042, .27, 'gin', 'clear', 3), (-.45, .575, .043, .28, 'whisky', 'amber', 2)): bottle(m, x, y, zb - .13, r, t, k, c, 0, l, half=True)
        for i in range(3): bx(m, P + '|.95,.92,.86', -.14, .587 + i * .026, zb - .14, .24 - i * .012, .023, .18 - i * .01, 'zy' if i else 'zyY'[:2], 'x')     # folded towels
    t = 1.11
    for x, z, r, H, k, c, q, l in ((-.60, -.150, .038, .32, 'wine', 'green', 1, 0), (-.497, -.165, .040, .275, 'whisky', 'amber', 0, 1), (.545, -.150, .039, .29, 'gin', 'blue', 2, 2)): bottle(m, x, t, z, r, H, k, c, q, l)
    tumbler(m, .10, t, .1); tumbler(m, .235, t, .125, 0)
    m.lathe(B, [(.034, 0), (.026, .010), (.060, .030), (.078, .058), (.072, .056), (0, .036)], 10, -.20, t, -.10, ang=50)                                          # lemons, limes
    for i, (a, c) in enumerate(((0, 'Food|1,1,.6'), (2.1, 'Greens|1,1,1'), (4.2, 'Food|1,1,.6'))): m.lathe(c, [(0, -.024), (.022, -.010), (.022, .012), (0, .026)], 6, -.20 + .036 * cs(a), t + .062, -.10 + .036 * sn(a), rot('z', 70) @ rot('x', 40 * i), ang=80)

# ---------- cabinet: real bottles in front of the lit photo, which now plays the mirror behind them
@shape()
def bar_shelf(m, lite=0):
    W = 1.6; zf = .235; h = W / 2
    bx(m, M, 0, 1.24, -.235, 1.60, 2.48, .03, 'yYZ', 'y'); bx(m, M, 0, 2.372, -.05, 1.46, .02, .34, 'xXzY', 'x'); bx(m, M, 0, 2.53, -.03, 1.56, .02, .44, 'xXzZy', 'x')
    # lower cupboard
    for s in (-1, 1):
        bx(m, M, s * .775, .5, 0, .05, 1.0, .47, 'yYz' + ('X' if s < 0 else 'x'), 'y')
        with turn(m, s * h, 0, 0, 90 * s): panel(m, 0, .57, .0005, .46, .82, .06, 0, .008)
        panel(m, s * .372, .565, zf, .724, .81, .07, 1, .012); bx(m, M, s * .767, .565, zf - .01, .066, .81, .032, 'zyY', 'y')
        rod(m, B, [(s * .045, .60, zf), (s * .045, .605, zf + .026), (s * .045, .70, zf + .026), (s * .045, .705, zf)], .007, 5, (0, 0)); [dome(m, B, s * .045, y, zf, .013, .005, 6, rows=((1, 0), (.8, 1), (0, 1)), ang=30) for y in (.60, .705)]
    bx(m, M, 0, .565, zf + .002, .020, .81, .014, 'zyY', 'y')
    cornice(m, M, 0, zf + .005, W - .01, [(.014, 0), (.014, .10), (.010, .115), (.002, .128), (-.004, .160)], -.25)
    along(m, M, [(zf - .02, .968), (zf + .002, .968), (zf + .012, .985), (zf + .012, 1.0), (zf - .02, 1.0)], -h, h)
    along(m, G, [(-.26, 1.0), (-.26, 1.04), (.262, 1.04), (.275, 1.034), (.280, 1.022), (.275, 1.008), (.264, 1.0)], -h, h, ang=50, grain='x')
    # upper part: pilasters, head, cornice
    y0, y1 = 1.04, 2.36
    for s in (-1, 1):
        bx(m, M, s * .76, 1.72, -.03, .08, 1.36, .36, 'yYzZ', 'y'); F = [(-.04, 0), (-.04, .018), (-.027, .018), (-.020, .008), (.020, .008), (.027, .018), (.04, .018), (.04, 0)]
        loft(m, M, [[(s * .76 + a, y, .150 + b) for a, b in F] for y in (1.04, 2.40)], (0, 0), close=False, ang=20, out=(0, 0, 1), grain='y')
        for y, t in ((1.09, .10), (2.33, .08)): bx(m, M, s * .76, y, .155, .092, t, .040, 'z' + ('y' if y < 2 else ''), 'y')
        dome(m, B, s * .76, 2.33, .175, .018, .008, 8, rows=((1, 0), (.7, .8), (0, 1)), ang=60)
    along(m, M, [(.10, 2.36), (.155, 2.36), (.155, 2.42), (.10, 2.42)], -.722, .722, (0, 0)); along(m, B, [(.156, 2.366), (.164, 2.370), (.156, 2.376)], -.714, .714, (0, 0))
    cornice(m, M, 2.40, .20, 1.58, [(-.03, 0), (0, 0), (0, .040), (.006, .046), (.006, .056), (.012, .074), (.024, .092), (.026, .100), (.030, .102), (.030, .136), (.022, .150), (-.25, .150)], -.25)
    for i in range(17): bx(m, M, -.76 + i * .095, 2.424, .206, .042, .022, .016, 'z', 'x')
    # lit photo: its four lower-middle rows line up with the real shelves
    v = lambda px: 1 - px / 512; m.quads('Window1', [[(-.72, y0, -.17), (.72, y0, -.17), (.72, y1, -.17), (-.72, y1, -.17)]], [[(0, v(412)), (1, v(412)), (1, v(96)), (0, v(96))]])
    r = np.random.default_rng(7); K = [('whisky', 'amber'), ('whisky', 'rust'), ('wine', 'green'), ('gin', 'clear'), ('whisky', 'gold'), ('round', 'amber'), ('wine', 'dark'), ('gin', 'blue'), ('round', 'red'), ('whisky', 'amber')]; dy = (y1 - y0) / 4
    for j in range(4):
        y = y0 + j * dy
        if j: bx(m, M, 0, y - .009, -.03, 1.44, .018, .28, 'xXz', 'x'); along(m, B, [(.111, y - .016), (.116, y - .016), (.116, y - .002), (.111, y - .002)], -.72, .72, (0, 0)); rod(m, B, [(-.72, y + .040, .105), (.72, y + .040, .105)], .0045, 4, (0, 0), up=(0, 1, 0))
        n = 10; k0 = -1
        for i in range(n):
            x = -.72 + (i + .5) * 1.44 / n + r.uniform(-.012, .012); q = r.integers(len(K)); q = (q + 1) % len(K) if q == k0 else q; k0 = q; k, c = K[q]
            if i == (4, 5)[j % 2]: k, c = 'decanter', ('amber', 'rust', 'gold', 'amber')[j]
            R = {'round': .050, 'decanter': .058, 'wine': .038, 'gin': .042}.get(k, .044) * r.uniform(.94, 1.06); bottle(m, x, y, -.02 + r.uniform(-.02, .035), R, {'round': .235, 'decanter': .25, 'wine': .285, 'gin': .255}.get(k, .26) * r.uniform(.94, 1.04), k, c, r.integers(4), r.integers(5), half=True)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S): m = Bar(n); S[n][0](m, 0); p = os.path.join(ROOT, DIR, n + '.glb'); tri, size = m.save(p); print(f'{n:14s}{tri:6d} tris {os.path.getsize(p) // 1024:4d} KB {size}'); I['categories'][DIR]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
