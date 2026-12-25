"""Grand stair, crew stair, gallery railing, ceiling pipes and glass roof of the liner (#228).
python3 tools/cruise/stairs.py [name ...]
Same origin, outer size, node name and material names as the first set in ship.py; `Name|r,g,b` paints with vertex colour, see service.py."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from service import *
S.clear(); DIR = 'interiors/structure'; M = 'Mahogany'; W = 1.6

class Fit(Svc):
    def bake(s, **kw):
        out = super().bake(**kw); q = iter(s.rgb); L = []
        for mats in out.values():
            for b, (U, _, _) in mats.items(): c = next(q); f = {'Brass': .30, M: .25, 'Yellow': .35, 'Marble': .22, 'CrewWhite': .30}.get(b, 0); L.append(f * c / np.maximum(c.max(1, keepdims=True), 1e-6) + (1 - f) * c)      # thin bars and polished stone never go black
        s.rgb = L; return out

# ---------- helpers
def sweep(m, mat, P, sect, side=(1, 0, 0), up=(0, 1, 0), caps=(1, 1), **kw):
    """a moulding pushed along a path without turning: stairs cut it upright, so that neighbours meet"""
    P, side, up = A(P), A(side), A(up); loft(m, mat, [[p + side * a + up * b for a, b in sect] for p in P], caps, **kw)
def curl(r, w, n, odd):
    """wrought-iron scroll as (across, along), centred, 1 long, w across: a nearly straight stem that winds into an eye of radius r at both ends; odd = S, else C; n points in each eye"""
    a = lin(0, 1, n); b = pi * (-.06 + 1.62 * a); R = r * (1 - .50 * a ** 1.5); top = np.stack([-R * cs(b), .5 - r + R * sn(b)], 1); top[:, 0] -= top[:, 0].min() + w / 2
    return np.concatenate([(top * ([-1, -1] if odd else [1, -1]))[::-1], top])
def polyframe(m, mat, pts, steps, at, out):
    """moulding inside any convex outline; steps (inset, height), `at` turns (u, v, height) into a point"""
    p = A(pts); n = len(p); c = p.mean(0); R = []
    for ins, h in steps:
        q = []
        for i in range(n):
            e0, e1 = p[i] - p[i - 1], p[(i + 1) % n] - p[i]; f = [A([-e[1], e[0]]) / np.linalg.norm(e) for e in (e0, e1)]; f = [g if g @ (c - p[i]) > 0 else -g for g in f]; q.append(p[i] + ins * (f[0] + f[1]) / (1 + f[0] @ f[1]))
        R.append([at(u, v, h) for u, v in q])
    loft(m, mat, R, (0, 0), out=out, ang=25)
RAIL = [(-.026, -.05), (.026, -.05), (.030, -.026), (.047, -.014), (.050, .012), (.030, .036), (0, .044), (-.030, .036), (-.050, .012), (-.047, -.014), (-.030, -.026)]

# ---------- grand stair
@shape(reach=1.2)
def grand_stair(m, lite=0):
    n, H, L = 20, 4., 6.4; h, d = H / n, L / n; nose = .024
    def prof(lift=0, flat=0):                                                          # one line from the floor to the landing: riser, round nosing, tread
        P = []
        for i in range(n):
            z = L / 2 - d * i - nose; y = h * i; P += [(y + (lift if i else 0), z + lift), (y + h - .032, z + lift), (y + h - .026, z + nose + .006 + lift), (y + h + lift, z + nose - .006 + lift)]
        P.append((H + lift, -L / 2 - .008)); return P
    def run(mat, x0, x1, lift, ang=35): m.grid(mat, [[(x0, y, z), (x1, y, z)] for y, z in prof(lift)], ang=ang)
    for s in (-1, 1): a, b = sorted((s * 1.27, s * 2.4)); run('Marble', a, b, 0)
    run('Velvet', -1.3, 1.3, .010, 60)
    for s in (-1, 1): a, b = sorted((s * 1.13, s * 1.20)); run('Gold|1,.92,.62', a, b, .0125, 60)
    for s in (-1, 1):                                                                  # the woven edge of the carpet
        Q = []; P0, P1 = prof(0), prof(.010)
        for i in range(len(P0) - 1): q = [(s * 1.3, *P0[i]), (s * 1.3, *P1[i]), (s * 1.3, *P1[i + 1]), (s * 1.3, *P0[i + 1])]; Q.append(q if s < 0 else q[::-1])
        put(m, 'Velvet|.7,.6,.6', Q)
    for i in range(1, n):                                                              # stair rods with a small pear at each end
        y, z = h * i + .022, L / 2 - d * i - nose + .022; m.lathe('Brass', [(.008, -1.33), (.008, 1.33)], 5, 0, y, z, rot('z', -90))
        for s in (-1, 1): m.lathe('Brass', [(.008, 0), (.020, .018), (0, .046)], 4, s * 1.325, y, z, rot('z', -90 * s), ang=80)
    # open string: step ends, a raised band under them, panels, plinth
    line = lambda z: (L / 2 - z) * H / L
    for s in (-1, 1):
        X = s * 2.385; at = lambda z, y, o: (X + s * o, y, z); T = []
        for i in range(n):
            z0, z1 = L / 2 - d * i - nose, L / 2 - d * (i + 1) - nose; T.append([(s * 2.4, h * i, z0), (s * 2.4, h * i, z1), (s * 2.4, h * (i + 1), z1), (s * 2.4, h * (i + 1), z0)]); T.append([(s * 2.4, h * (i + 1) - .032, z0), (s * 2.4, h * (i + 1), z0), (s * 2.4, h * (i + 1), z0 + nose - .006), (s * 2.4, h * (i + 1) - .026, z0 + nose + .006)])
        put(m, 'Marble', T if s > 0 else [q[::-1] for q in T], 'y')
        band = lambda up, lo, o: [(L / 2, 0 + max(up, 0)), (-L / 2, H + up), (-L / 2, H + lo), (L / 2 + lo * L / H, 0)]
        def strip(mat, a0, a1, ins, o0, o1):                                           # sloped moulding between two lines below the nosings
            za, zb = L / 2 + a0 * L / H, L / 2 + a1 * L / H; f = lambda a, z0, o: [at(z0, 0, o), at(-L / 2, H + a, o)]
            loft(m, mat, [f(a0, za, o0), f(a0 - ins, za - ins * L / H, o1), f(a1 + ins, zb + ins * L / H, o1), f(a1, zb, o0)], (0, 0), close=False, out=(s, 0, 0), ang=25)
        w = [at(L / 2, 0, 0), at(-L / 2, 0, 0), at(-L / 2, H, 0)]; put(m, 'Marble|.93,.91,.88', [[w[0], w[1], w[2], w[2]] if s > 0 else [w[2], w[2], w[1], w[0]]])
        strip('Marble', -.02, -.26, .02, 0, .022); strip('Brass', -.285, -.315, .010, 0, .014)
        loft(m, 'Marble', [[at(L / 2 - .02, y, o), at(-L / 2, y, o)] for y, o in ((0, .03), (.16, .03), (.20, .012), (.215, 0))], (0, 0), close=False, out=(s, .3, 0), ang=25)
        zs = [1.95, .72, -.62, -1.96, -3.12]
        for a, b in zip(zs, zs[1:]): P = [(a - .07, .30), (b + .07, .30), (b + .07, line(b + .07) - .46), (a - .07, max(line(a - .07) - .46, .34))]; polyframe(m, 'Marble', P, [(0, 0), (.012, .020), (.035, .016), (.060, -.004)], at, (s, 0, 0))
        # balustrade
        X0 = 2.3; f = lambda t, y=0: (s * (X0 + .207 * (1 - t) ** 12), H * t + y, L / 2 - L * t)
        ts = A([.012, .03, .055, .09, .15, .5, .99])
        sweep(m, M, [f(t, 1.0) for t in ts], RAIL, grain='z')
        for y, r in ((.875, .011), (.315, .011)): sweep(m, 'Brass', [f(t, y) for t in ts], [(-.016, -r), (.016, -r), (.016, r), (-.016, r)], caps=(0, 0))
        q = curl(.155, .44, 6, 1)
        for i in range(1, n):
            t = (i + .5) / n; x, y, z = f(t); y0 = h * (i + 1); y1 = H * t + .95
            rod(m, 'Brass', [(x, y0, z), (x, y1, z)], .0105, 4, (0, 0), up=(1, 0, 0), turn=pi / 4)
            m.lathe('Brass', [(.010, -.045), (.025, 0), (.010, .045)], 5, x, (H * t + .595), z, ang=80)
            if i < n - 1:
                e = lambda a, b: (lambda tt: f(tt, .595 + b * .515))(t + .5 / n + a * .50 / L)
                rod(m, 'Brass', [e(-a, b) for a, b in q], np.r_[.012, np.full(len(q) - 2, .009), .012], 4, up=(1, 0, 0), sq=(1, 1.25))
        # foot newel: plinth, sunk panels, cap; urn and globe
        x, _, z = f(0); x = s * 2.507
        with m.at(x, 0, z):
            tower(m, M, [(.130, .130, 0), (.130, .130, .15), (.112, .112, .175), (.100, .100, .19), (.100, .100, 1.02), (.108, .108, 1.03), (.108, .108, 1.05), (.100, .100, 1.06), (.100, .100, 1.10), (.128, .128, 1.14), (.130, .130, 1.175), (.112, .112, 1.20)], r=.010, n=1, caps=(0, 1))
            for a in (0, 90, 180, 270):
                with m.at(0, 0, 0, rot('y', a)): frame(m, M, 0, .605, .100, .15, .74, [(0, .001), (.006, .010), (.018, .007), (.022, .001)]); frame(m, 'Brass', 0, 1.0 - .42, .100, .075, .52, [(0, .001), (.004, .006), (.009, .001)])
            m.lathe('Brass', [(.105, 1.20), (.10, 1.215), (.045, 1.235), (.030, 1.27), (.052, 1.30), (.088, 1.36), (.100, 1.43), (.094, 1.455), (.045, 1.48), (.035, 1.52), (.075, 1.565), (.085, 1.60)], 12, ang=60)
            m.lathe('Lamp', [(.076, 1.59), (.118, 1.64), (.138, 1.71), (.128, 1.78), (.085, 1.835), (.05, 1.85)], 12, ang=80)
            m.lathe('Brass', [(.056, 1.846), (.050, 1.862), (.014, 1.872), (.018, 1.890), (0, 1.912)], 10, ang=60)
        # head newel, where the rail ends
        with m.at(s * X0, H, -L / 2 + .07): tower(m, M, [(.062, .062, .0), (.062, .062, .10), (.050, .050, .115), (.050, .050, .955), (.066, .066, .975), (.068, .068, 1.01), (.040, .040, 1.040)], r=.006, n=1, caps=(0, 1))

# ---------- crew stair: steel plate treads between two channels
@shape()
def service_stair(m, lite=0):
    n, H, L = 18, 4., 6.4; h, d = H / n, L / n; w = .712; P = []; k = 1.2
    for i in range(n):
        z = L / 2 - d * i; y = h * i; P += [(y, z - .045), (y + h - .045, z - .022), (y + h - .042, z + .010), (y + h, z + .010)]
    P.append((H, -L / 2 - .010)); m.grid('Plate', [[(-w, y, z), (w, y, z)] for y, z in P], ang=20)
    for i in range(n):                                                                 # painted edge, worn off where people walk
        z = L / 2 - d * i; y = h * (i + 1) + .003; xs = [-w, -.36, -.12, .2, .42, w]; c = ['1,1,1', '.8,.74,.62', '.5,.45,.4', '.72,.66,.56', '1,1,1']
        for a, b, q in zip(xs, xs[1:], c): put(m, 'Yellow|' + q, [[(a, y, z + .012), (b, y, z + .012), (b, y, z - .040), (a, y, z - .040)], [(a, y - .030, z + .0125), (b, y - .030, z + .0125), (b, y, z + .012), (a, y, z + .012)]], 'x')
    for s in (-1, 1):
        sec = [(.0, .10), (.066, .10), (.066, .085), (.012, .085), (.012, -.225), (.066, -.225), (.066, -.24), (.0, -.24)]; f = lambda z, a, b: (s * (w + a), max(0, (L / 2 - z) * H / L + h + b), z)
        zz = [L / 2 + .0, L / 2 - .10, L / 2 - .40, -L / 2]; loft(m, 'Steel|.50,.53,.55', [[f(z, a, b) for a, b in sec] for z in zz], (0, 0), ang=20, grain='z')
        x = s * .745; g = lambda t, y: (x, H * t + y, L / 2 - L * t)
        top = [g(.024, .40), g(.022, .80), g(.026, .90), g(.040, .985), g(.060, 1.0), g(.955, 1.0), g(.970, .99), g(.978, .95), g(.980, .55)]; rod(m, 'Yellow', top, .021, 7, (0, 0), ang=70, up=(1, 0, 0))
        rod(m, 'Yellow', [g(.024, .585), g(.980, .585)], .015, 6, (0, 0), up=(1, 0, 0), ang=70)
        for i, t in enumerate(lin(.024, .980, 8)):
            x0, y0, z0 = g(t, 0); y0 += h + .10; e = .40 if i == 0 else .55 if i == 7 else .98
            rod(m, 'Yellow', [(x0, y0, z0), (x0, H * t + max(e, .62), z0)], .017, 7, (0, 0), up=(1, 0, 0), ang=70)
            with m.at(x0, y0 - .004, z0, rot('x', np.degrees(np.arctan2(H, L)))):
                bx(m, 'Iron|1.0,1.0,1.0', 0, .008, 0, .058, .014, .13, 'y')
                for q in (-.045, .045): m.lathe('Steel', [(.011, .014), (.011, .024), (0, .026)], 5, 0, 0, q, ang=30)
            m.lathe('Yellow', [(.030, .010), (.018, .040)], 7, x0, y0, z0, ang=60)
            if 0 < i < 7: m.ball('Yellow', x0, H * t + .585, z0, .024, 6)

# ---------- gallery railing on its marble cornice; 1.6 m, a neighbour on both sides; +z looks into the hall
@shape(floor=False)
def gallery_edge(m, lite=0):
    ends = [(-W / 2, 0, 0), (W / 2, 0, 0)]; sw = lambda mat, sect, **k: sweep(m, mat, ends, sect[::1], side=(0, 0, 1), grain='x', **k)
    sw('Marble', [(-.08, -.61), (.140, -.61), (.140, -.555), (.118, -.535), (.085, -.520), (.080, -.50), (.080, -.150), (.092, -.140), (.092, -.085), (.125, -.070), (.150, -.045), (.160, -.040), (.160, -.004), (.148, .010), (-.080, .010)], ang=25)
    for i in range(16): bx(m, 'Marble', -W / 2 + .05 + i * .1, -.114, .106, .052, .046, .030, 'zY')
    for i in (-1, 1): frame(m, 'Marble', i * .4, -.325, .080, .66, .25, [(0, 0), (.010, .014), (.026, .010), (.034, 0)])
    frame(m, 'Brass', 0, -.325, .080, .066, .25, [(0, 0), (.006, .008), (.018, .004), (.0325, .012)])
    # rails
    sw('Mahogany', [(-.024, 1.0325), (.024, 1.0325), (.028, 1.046), (.0425, 1.054), (.0405, 1.072), (.022, 1.0865), (-.022, 1.0865), (-.0405, 1.072), (-.0425, 1.054), (-.028, 1.046)], caps=(1, 1))
    for y, a, b in ((1.022, .018, .011), (.915, .0135, .008), (.085, .0135, .009)): sw('Brass', [(-a, y - b), (a, y - b), (a, y + b), (-a, y + b)], caps=(0, 0))
    m.lathe('Brass', [(.040, .010), (.040, .045), (.026, .06), (.020, .11), (.026, .30), (.018, .80), (.028, .83), (.018, .855), (.021, .95), (.036, 1.012)], 8, -W / 2 + .042, 0, 0, ang=40)
    for x in (-.625, -.49, -.355, .435, .57, .705):
        rod(m, 'Brass', [(x, .085, 0), (x, .915, 0)], .0085, 4, (0, 0), up=(0, 0, 1), turn=pi / 4); m.lathe('Brass', [(.008, -.055), (.020, 0), (.008, .055)], 5, x, .5, 0, ang=80)
    c = .04; a = np.arange(20) / 20 * 2 * pi; m.tube('Brass', [(c + .235 * cs(t), .5 + .403 * sn(t), 0) for t in a], .0095, 4, True)
    q = curl(.19, .20, 9, 0)
    for s in (-1, 1):
        rod(m, 'Brass', [(c + s * (.022 + (u + .10) * .46), .5 + v * .60, 0) for u, v in q], .0085, 4, up=(0, 0, 1), sq=(1, 1.2))
    for y in (.165, .835): m.ball('Brass', c, y, 0, .024, 6)
    for z, r in ((.004, None), (-.004, rot('y', 180))):
        with m.at(c, .5, z, r): dome(m, 'Brass', 0, 0, 0, .045, .022, 8, rows=((1, 0), (.55, .5), (.35, .6), (0, 1)), ang=40)

# ---------- pipes under the crew deck; 1.6 m, everything runs through at both ends
@shape(floor=False)
def pipe_rack(m, lite=0):
    def pipe(mat, y, z, r, seg=10): m.lathe(mat, [(0, -W / 2), (r, -W / 2), (r, W / 2), (0, W / 2)], seg, 0, y, z, rot('z', -90), ang=60)
    def ring(mat, x, y, z, prof, seg=10, ang=30): m.lathe(mat, prof, seg, x, y, z, rot('z', -90), ang=ang)
    band = lambda mat, x, y, z, r, w, seg=10: ring(mat, x, y, z, [(r, -w / 2), (r + .004, -w / 2), (r + .004, w / 2), (r, w / 2)], seg)
    big, sml, wat, exh, fire = (-.18, -1.2, .07), (-.16, -.95, .045), (-.2, -.76, .034), (-.2, 1.15, .08), (-.15, .93, .04)
    pipe('CrewWhite', *big); pipe('CrewWhite', *sml, 8); pipe('Steel', *wat, 8); pipe('CrewWhite|.86,.84,.78', *exh); pipe('RedEnamel', *fire, 8)
    # flanged joint on the big pipe, tin bands on the lagged one, colour codes
    y, z, r = big; ring('CrewWhite|.50,.53,.55', .32, y, z, [(r, -.040), (r + .012, -.028), (r + .034, -.024), (r + .034, .024), (r + .012, .028), (r, .040)], 10)
    for i in range(8): a = i * pi / 4 + .39; m.lathe('Iron', [(.0085, -.034), (.0085, .034)], 4, .32, y + (r + .022) * cs(a), z + (r + .022) * sn(a), rot('z', -90))
    band('CrewWhite|.16,.42,.22', -.10, *big, .10); band('CrewWhite|.12,.28,.52', .05, *sml, .09, 8)
    for x in (-.28, .28, .74): band('Steel', x, *exh, .028)
    y, z, r = fire; ring('RedEnamel|.8,.8,.8', .10, y, z, [(r, -.055), (r + .010, -.050), (r + .010, .050), (r, .055)], 8)       # tee and sprinkler
    m.lathe('Brass', [(.017, -.105), (.017, -.075), (.024, -.070), (.024, -.04)], 6, .10, y, z); m.lathe('Brass', [(0, -.139), (.030, -.137), (.030, -.133), (.004, -.131), (.004, -.105)], 8, .10, y, z)
    y, z, r = wat; ring('Steel|.8,.8,.8', .45, y, z, [(r, -.05), (r + .008, -.045), (r + .008, -.012), (r + .014, -.010), (r + .014, .010), (r + .008, .012), (r + .008, .045), (r, .05)], 8)
    # trapeze: slotted channel on threaded rods, one clamp for each pipe
    x = -.5; sweep(m, 'Iron|1,1,1', [(x, -.10, -1.35), (x, -.10, 1.35)], [(-.025, -.025), (-.025, .025), (.025, .025), (.025, -.025)], grain='z')
    for z in (-1.32, 0, 1.32): m.lathe('Steel', [(.007, -.15), (.007, 0)], 5, x, 0, z); m.lathe('Steel', [(0, -.139), (.017, -.139), (.017, -.125)], 6, x, 0, z, ang=30); m.lathe('Iron', [(.034, -.012), (.034, 0)], 6, x, 0, z); m.lathe('Iron', [(0, -.012), (.034, -.012)], 6, x, 0, z)
    for (y, z, r) in (big, sml, wat, exh, fire):
        a = lin(-pi / 2, pi / 2, 5); P = [(x, -.08, z - r - .006)] + [(x, y - (r + .007) * cs(t), z + (r + .007) * sn(t)) for t in a] + [(x, -.08, z + r + .006)]; rod(m, 'Iron', P, .0075, 4, (0, 0), up=(1, 0, 0), sq=(1, 2.2), turn=pi / 4)
    # cable ladder
    for s in (-1, 1): sweep(m, 'Steel|.62,.64,.66', ends := [(-W / 2, -.145, .425 + s * .275), (W / 2, -.145, .425 + s * .275)], [(0, -.035), (-s * .022, -.035), (-s * .022, -.031), (-s * .004, -.028), (-s * .004, .035), (0, .035)], side=(0, 0, 1), caps=(0, 0), grain='x', ang=20)
    for i in range(6): bx(m, 'Steel|.62,.64,.66', -W / 2 + .13 + i * .267, -.172, .425, .034, .012, .545, 'zZY', 'z')
    for i, (z, r, c) in enumerate(((.205, .022, 'Black'), (.262, .017, 'Black'), (.312, .015, 'CrewWhite|.30,.31,.33'), (.362, .021, 'Black'), (.43, .026, 'CrewWhite|.17,.18,.20'), (.50, .017, 'CrewWhite|.42,.20,.08'), (.555, .022, 'Black'), (.62, .019, 'CrewWhite|.30,.31,.33'))):
        j = .012 * (-1) ** i; rod(m, c, [(-W / 2, -.166 + r, z), (-W / 6, -.166 + r, z + j * .8), (W / 6, -.166 + r, z - j * .5), (W / 2, -.166 + r, z)], r, 5, (0, 0), up=(0, 1, 0), ang=80)

# ---------- glass roof: 8 m wide, 4.8 m long, seen from the hall below and from the top deck
@shape(floor=False)
def skylight(m, lite=0):
    n = 12; fx = lambda a: (-4 + 8 * a, 1.1 * max(sn(pi * a), 0) ** .7); C = A([fx(a) for a in lin(0, 1, 801)]); g = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; g /= g[-1]
    at = lambda u: A([np.interp(u, g, C[:, 0]), np.interp(u, g, C[:, 1])]); us = lin(0, 1, n + 1); P = A([at(u) for u in us])
    m.grid('Skylight', [[(x, y, z) for x, y in P] for z in (2.4, -2.4)], uv=np.dstack(np.meshgrid(us * 2, [0, 1])), ang=80)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], 1)
    def rib(z, w, up, dn, step=1, mat='Brass'):                                         # T-bar: a deep web below the glass, a cap above
        sec = [(-w, up), (-w, -dn * .35), (-w * .45, -dn), (w * .45, -dn), (w, -dn * .35), (w, up)]; I = list(range(0, n + 1, step))
        loft(m, mat, [[(P[i, 0] + N[i, 0] * b, P[i, 1] + N[i, 1] * b, z + a) for a, b in sec] for i in I], (0, 0), ang=35)
    for z in (-2.4, 2.4): rib(z, .05, .065, .10, 1)
    rib(0, .022, .03, .045, 2)
    for u, w, dn in ((.25, .022, .05), (.5, .045, .09), (.75, .022, .05)):
        c = at(u); i = int(round(u * n)); t, k = T[i], N[i]; sec = [(-w, .035), (-w, -dn * .35), (-w * .45, -dn), (w * .45, -dn), (w, -dn * .35), (w, .035)]
        loft(m, 'Brass', [[(c[0] + t[0] * a + k[0] * b, c[1] + t[1] * a + k[1] * b, z) for a, b in sec] for z in (-2.4, 2.4)], (0, 0), ang=35, grain='z')
        if u == .5: m.lathe('Brass', [(0, -.21), (.035, -.185), (.03, -.165), (.10, -.14), (.16, -.105), (.17, -.07)], 10, c[0], c[1], 0, ang=50)
    for s in (-1, 1):                                                                  # curb: a stepped cornice towards the hall, dentils under the glass
        sec = [(.15, -.20), (.15, .06), (.11, .10), (-.02, .10), (-.06, .07), (-.075, .03), (-.095, .02), (-.095, -.05), (-.13, -.07), (-.15, -.11), (-.15, -.20)]
        loft(m, 'Cream', [[(s * (4 + a), b, z) for a, b in sec] for z in (-2.4, 2.4)], (0, 0), ang=25, grain='z')
        loft(m, 'Brass', [[(s * (4 + a), b, z) for a, b in ((-.152, -.150), (-.166, -.160), (-.166, -.178), (-.152, -.188))] for z in (-2.4, 2.4)], (0, 0), close=False, out=(-s, 0, 0), grain='z', ang=30)
        for i in range(10): bx(m, 'Cream', s * 3.885, -.028, -2.16 + i * .48, .06, .05, .20, 'YX' if s > 0 else 'Yx')

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, mid, kw = S[n]; m = Fit(n); f(m); p = os.path.join(ROOT, DIR, n + '.glb'); tri, size = m.save(p, **kw); I['categories'][DIR]['items'][n].update(tris=tri, size=size); print(f'{n:15s}{tri:6d} tris {os.path.getsize(p) / 1000:4.0f} KB {size}', {k: sum(len(a) for a, _, _ in v) for k, v in m.parts['body'].items()}, flush=True)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
