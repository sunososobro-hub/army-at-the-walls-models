"""Five everyday cars of our own design (no real make, no badge; the plates are blank): saloon, five-door hatchback, boxy city car, two-door coupe, nineties saloon.
  python3 tools/cars/sedans.py <out folder> <sedan|hatchback|citycar|coupe|sedan90|wheel_alloy|wheel_cap> [--look | --again | --far]
--again: write the files again from the saved bake; --far: only the far copy. Needs bpy, opencv-python-headless, scipy. Files go to <out folder>/vehicles/cars. Then: python3 tools/cars/sedans_pack.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sedans_skin import *
from kit import *
import pickup as pk
from pickup import pad, soft, rr, inset
OUT, WHICH = sys.argv[1], sys.argv[2]; LOOK = '--look' in sys.argv; mtx = Matrix

# ---------- surfaces ----------
def mats():
    g = globals()
    def coat(g, c, r, me, bump):
        """looked-after paint after a dry week: dust low down and behind the wheels, faint rain runs, a few hair scratches"""
        sx = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, sx.inputs[0]); z = sx.outputs[2]; up = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.nrm, up.inputs[0]); wall = g.m('SUBTRACT', 1., g.step(up.outputs[2], .35, .8))
        film = g.m('MULTIPLY', g.step(g.noise(1.7, 7, .65), .46, .74), .10); c = g.mix(film, c, (.60, .56, .49)); r = g.m('ADD', r, g.m('MULTIPLY', film, .7))
        run = g.m('MULTIPLY', g.m('MULTIPLY', g.step(g.noise(15, 5, .65, stretch=(1, 1, .04)), .54, .72), wall), .10); c = g.mix(run, c, (.55, .50, .42)); r = g.m('ADD', r, g.m('MULTIPLY', run, .6))
        ln = g.m('SUBTRACT', 1., g.step(g.m('ABSOLUTE', g.m('SUBTRACT', g.noise(3.1, 2, .45, stretch=(.3, .25, 3.)), .5)), .0006, .0022)); ln = g.m('MULTIPLY', ln, g.step(g.noise(1.9, 3), .56, .66)); c = g.mix(g.m('MULTIPLY', ln, .30), c, (.86, .86, .85)); r = g.m('ADD', r, g.m('MULTIPLY', ln, .15))
        low = g.m('SUBTRACT', 1., g.step(z, .16, .62)); f = g.step(g.m('ADD', g.m('MULTIPLY', low, .85), g.m('MULTIPLY', g.m('SUBTRACT', g.noise(6, 8, .7), .5), .75)), .32, 1.0); spots = g.m('MULTIPLY', g.step(g.noise(60, 3, .6), .66, .72), g.m('MULTIPLY', g.m('SUBTRACT', 1., g.step(z, .30, .75)), .45)); f = g.m('MULTIPLY', g.m('MAXIMUM', f, spots), .55)
        c = g.mix(f, c, g.mix(g.noise(24, 6, .65), (.26, .22, .165), (.46, .40, .32))); return c, g.m('ADD', g.m('MULTIPLY', r, g.m('SUBTRACT', 1., f)), g.m('MULTIPLY', f, .62), clamp=True), me, bump
    def quilt(g, c, r, me, bump):
        """seat cloth: finer middle, sewn lines"""
        sx = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, sx.inputs[0]); q = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', g.m('SUBTRACT', sx.outputs[2], sx.outputs[1]), .095)), .5)); k = g.m('SUBTRACT', 1., g.step(q, .0, .07)); return g.mix(g.m('MULTIPLY', k, .5), c, (.012, .012, .013)), r, me, g.m('SUBTRACT', bump, g.m('MULTIPLY', k, .004))
    g['paint'] = surface('paint', (.80, .80, .79), .16, 0., 'Paint', vary=.03, fn=coat); g['black'] = surface('plastic', (.020, .021, .022), .56, 0., mud=.35, mudz=(.12, .55), grain=.00012, grain_scale=900.); g['gloss'] = surface('gloss_black', (.010, .010, .011), .16, 0., vary=.05); g['rubber'] = surface('rubber', (.014, .014, .014), .72, 0.); g['under'] = surface('under', (.020, .019, .018), .85, .1, mud=.6, mudz=(.1, .6))
    g['chrome'] = surface('chrome', (.60, .61, .62), .14, 1., vary=.04); g['alu'] = surface('steel_alloy', (.50, .51, .53), .32, .9, mud=.3, mudz=(.05, .5)); g['iron'] = surface('steel_brake', (.17, .165, .16), .45, .8, chips=.1)
    g['seat'] = surface('seat', (.050, .050, .054), .86, 0., weave=.00025, vary=.2, fn=quilt); g['cloth'] = surface('cloth', (.060, .060, .064), .9, 0., vary=.2); g['dash'] = surface('dash', (.026, .026, .028), .66, 0., vary=.15, grain=.0002, grain_scale=700.); g['liner'] = surface('liner', (.33, .32, .30), .92, 0., vary=.08); g['carpet'] = surface('carpet', (.022, .022, .024), .95, 0., vary=.3); g['tyre'] = surface('tyre', (.017, .017, .0175), .80, 0., ); g['beige'] = surface('beige', (.30, .255, .20), .85, 0., vary=.12, fn=quilt)
    g['glass'] = plain('Glass', (.045, .060, .058), .04, 0., .46); g['cover'] = plain('LampGlass', (.80, .84, .86), .04, 0., .13); g['lamp'] = plain('Headlight', (.88, .90, .92), .10); g['tail'] = plain('Taillight', (.55, .012, .014), .10); g['tglass'] = plain('TailGlass', (.32, .006, .008), .05, 0., .55); g['amber'] = plain('Indicator', (.78, .27, .03), .16); g['mir'] = plain('Mirror', (.75, .78, .80), .05, 1.); g['screen'] = plain('Screen', (.012, .015, .020), .12); g['plate'] = plain('Plate', (.82, .83, .81), .38)
COL = dict(tyre_t=((.019, .019, .0195), .8, 0), pocket=((.03, .03, .031), .5, .3), steel_cap=((.4, .41, .42), .38, .55), paint=((.80, .80, .79), .22, 0), plastic=((.020, .021, .022), .56, 0), gloss_black=((.01, .01, .011), .16, 0), rubber=((.014, .014, .014), .72, 0), under=((.02, .019, .018), .85, .1), chrome=((.6, .61, .62), .14, 1), steel_alloy=((.5, .51, .53), .32, .9), steel_brake=((.17, .165, .16), .45, .8), seat=((.05, .05, .054), .86, 0), cloth=((.06, .06, .064), .9, 0), dash=((.026, .026, .028), .66, 0), liner=((.33, .32, .30), .92, 0), carpet=((.022, .022, .024), .95, 0), tyre=((.017, .017, .0175), .8, 0), beige=((.30, .255, .20), .85, 0))

# ---------- a car ----------
class Car(Skin):
    """f: the solid; YF, YR: axles; R: wheel radius; arch: radius of the opening"""
    def __init__(s, f, YF, YR, R=.32, arch=.365, nose=None, tail=None, noff=.10): s.YF, s.YR, s.R, s.arch = YF, YR, R, arch; super().__init__(f, nose or (0, YF - .02, .52), tail or (0, YR + .10, .55))
    def N(s, q, c=None):
        """nose: (degrees from straight ahead, z)"""
        q = np.atleast_2d(np.array(q, float)); a = np.radians(q[:, 0]); c = s.nc if c is None else c; g = -1 if c[1] < 0 else 1; return s.cast(np.stack([0 * a, 0 * a + c[1], q[:, 1]], 1), np.stack([np.sin(a), g * np.cos(a), 0 * a], 1))
    def M(s, q): return s.N(q, s.tc)
    def put(s, k, q): return dict(S=s.S, T=s.T, F=s.F, B=s.B, N=s.N, M=s.M)[k](q)
    def line(s, *segs, step=.05, smooth=True):
        """('S', points...), ('N', points...): one line on the skin, each piece smooth by itself"""
        out = []
        for k, *p in segs:
            smooth_ = smooth and not k.endswith('|'); k = k.rstrip('|'); sc = np.array([1 / 57. if k in 'NM' else 1., 1.]); q = np.array(p, float) * sc; q = spline(q, step) if smooth_ else np.concatenate([spline(q[i:i + 2], step)[:-1] for i in range(len(q) - 1)] + [q[-1:]]); P = s.put(k, q / sc); out.append(P if not out or np.linalg.norm(P[0] - out[-1][-1]) > .002 else P[1:])
        return np.concatenate(out)
    def path(s, k, P, r, step=.05): sc = np.array([1 / 57. if k in 'NM' else 1., 1.]); return s.put(k, corner(np.array(P, float) * sc, r, step, closed=False, n=3) / sc)
    def deg(s, p, c): return math.degrees(math.atan2(p[0], abs(p[1] - c[1])))
    def ring(s, k, P, r, step=.05, n=5):
        sc = np.array([1 / 57. if k in 'NM' else 1., 1.]); return s.put(k, corner(np.array(P, float) * sc, r, step, n=n) / sc)
def sym(L):
    """left half line that starts and ends on the middle -> closed loop"""
    L = np.asarray(L); R = L[::-1] * FLIP; a = 1 if abs(L[-1][0]) < 1e-3 else 0; b = len(R) - (1 if abs(L[0][0]) < 1e-3 else 0); return np.concatenate([L, R[a:b]])
def join(*L):
    out = [np.asarray(L[0])]
    for l in L[1:]: l = np.asarray(l); out.append(l[1:] if np.linalg.norm(l[0] - out[-1][-1]) < .004 else l)
    return np.concatenate(out)
V3 = lambda *a: Vector(a)
def at(s, y, z, o=0., side=1): p = s.S([(y, z)]); p = (p + s.grad(p) * o)[0]; return Vector((p[0] * side, p[1], p[2]))
def ell(c, ax, r, mat, node='body', n=(14, 9), sq=1.):
    """soft lump: centre, three half axes; sq < 1 makes it boxy"""
    e = lambda v: math.copysign(abs(v) ** sq, v); S = []
    for i in range(n[1]):
        a = -math.pi / 2 + math.pi * i / (n[1] - 1); S.append([Vector(c) + (r @ Vector((ax[0] * e(math.cos(a)) * e(math.cos(t)), ax[1] * e(math.cos(a)) * e(math.sin(t)), ax[2] * e(math.sin(a)))) if r else Vector((ax[0] * e(math.cos(a)) * e(math.cos(t)), ax[1] * e(math.cos(a)) * e(math.sin(t)), ax[2] * e(math.sin(a))))) for t in [2 * math.pi * k / n[0] for k in range(n[0])]])
    loft(S, mat, node, closed=True, angle=70)

def door(s, nm, P, W, hy, hz, rP=.02, rW=.03, frame_=None, card=True, belt=None, hmat=None, handle=True):
    """a door: P outline and W window, both (y, z); rP, rW: corner radii"""
    LP, LW = s.ring('S', P, rP, .06, 3), s.ring('S', W, rW, .055, 4); node = 'door_' + nm; zl = [s.S([(y, z) for y in np.linspace(min(p[0] for p in P) + .03, max(p[0] for p in P) - .03, 14)]) for z in s.rows]
    panel(s, [LP, LW], paint, node, 'side', (.15, .075), (.0045, .0), depth=(.036, .030), side=2, lines=zl + ([s.S([(y, s.char(y) + e) for y in np.linspace(min(p[0] for p in P) + .03, max(p[0] for p in P) - .03, 14)]) for e in (-.011, 0, .011, .045)] if getattr(s, 'char', None) else []))
    window(s, LW, node, frame_)
    if card:
        lo = [p for p in P if p[1] < .98]; lk = s.ring('S', inset(P, .022) if turn_sign(P) > 0 else inset(P[::-1], .022), rP, .12, 2); panel(s, [lk, s.ring('S', W, rW, .11, 2)], dash, node, 'side', (.2, .12), 0., off=-.037, side=2, hem=False, flip=True)
        ys = [p[0] for p in lo]; zb = min(p[1] for p in lo); y0, y1 = min(ys) + .10, max(ys) - .16; zc = belt - .23
        for q in (1, -1):
            a = [at(s, y0 + (y1 - y0) * i / 6, zc, -.075, q) for i in range(7)]; loft([[p + Vector((-q * .045 * math.cos(t) * k, 0, .020 * math.sin(t))) for t in [2 * math.pi * j / 8 for j in range(8)]] for p, k in zip(a, (.3, .8, 1, 1, 1, .8, .3))], dash, node + ('l' if q > 0 else 'r'), closed=True, cap=True, angle=60)
            p = at(s, (y0 + y1) / 2 + .05, belt - .155, -.062, q); box(p, (.016, .34, .10), cloth, node + ('l' if q > 0 else 'r'), .006, seg=1); p = at(s, y0 + .06, zb + .16, -.046, q); cyl(p, .075, .018, 'x', black, node + ('l' if q > 0 else 'r'), 16, .004); p = at(s, y0 + .10, belt - .075, -.054, q); box(p, (.020, .105, .022), chrome, node + ('l' if q > 0 else 'r'), .008)
    if handle: grip(s, hy, hz, node, hmat or paint)
def turn_sign(P): a = np.array(P); b = np.roll(a, -1, 0); return np.sum(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1])
def grip(s, y, z, node, mat, w=.20):
    """pull handle over a pressed cup"""
    H = s.S([(y + .072 * math.cos(t), z + .036 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 20, False)]); n = s.grad(H); c = H.mean(0); c = c + s.grad(c)[0] * 0
    panel(s, [H], gloss, node, 'side', (.03, .018), 0., off=.0015, side=2, hem=False)
    for q in (1, -1):
        nd = node + ('l' if q > 0 else 'r')
        G_ = []
        for d, o, h, t in ((-.5, .0, .020, .004), (-.485, .010, .025, .010), (-.40, .020, .027, .013), (-.2, .026, .025, .013), (0, .028, .024, .013), (.2, .026, .025, .013), (.40, .020, .027, .013), (.485, .010, .025, .010), (.5, .0, .020, .004)):
            p = at(s, y + d * w, z + .004, o, q); G_.append([p + Vector((q * math.copysign(abs(math.cos(a)) ** .6, math.cos(a)) * t / 2, 0, math.copysign(abs(math.sin(a)) ** .6, math.sin(a)) * h / 2)) for a in [2 * math.pi * k / 10 for k in range(10)]])
        loft(G_, mat, nd, cap=True, closed=True, angle=60)
def window(s, LW, node, mat=None, side=2, ch='side', d=(.2, .12), dark=None):
    """rubber channel all round and the pane"""
    L = turn(s, clean(LW), 1); n, m = frame(s, L); band(s, L, ((-.006, -.004), (-.004, .003), (.006, .0035), (.012, .001), (.016, -.004), (.016, -.012)), mat or black, node, True, side); panel(s, [s.near(L + m * .013)], dark or glass, node, ch, d, 0., off=-.008, side=side, hem=False)
def lamp_seat(s, L, node, ch, deep=.07, mat=None, side=2, d=(.08, .06)):
    """tub behind a lamp glass: side walls falling in, floor deep down"""
    if COARSE[0]: L = thin(clean(L), .006)
    L = turn(s, clean(L), 1); n, m = frame(s, L); ax = s.grad(L).mean(0); ax /= np.linalg.norm(ax); R = [L + m * .002 - n * .002, L + m * .006 - ax * deep * .5, L + m * .012 - ax * deep]; k = len(L)
    V = np.concatenate(R + [R[-1].mean(0)[None]]); F = [(a * k + j, a * k + (j + 1) % k, (a + 1) * k + (j + 1) % k, (a + 1) * k + j) for a in range(2) for j in range(k)] + [(2 * k + j, 2 * k + (j + 1) % k, 3 * k) for j in range(k)]
    for q in ((1, -1) if side == 2 else (side,)): me = mesh([Vector(v * np.array([q, 1, 1])) for v in V], F); add(me, mat or gloss, node + (('l' if q > 0 else 'r') if side == 2 and both(node) else ''), angle=40)
    return ax
def cover_glass(s, L, node, ch, side=2, mat=None, d=(.09, .06), off=0., gap=.003): panel(s, [L], mat or cover, node, ch, d, gap, r=.003, depth=.006, side=side, off=off)
def ribbon(s, P3, w, mat, node, side=2, h=.004, off=-.012):
    """light guide: narrow raised strip following a line on the skin"""
    band(s, rail(s, P3, off), ((-w / 2, -h), (-w / 2, 0), (-w / 4, h), (w / 4, h), (w / 2, 0), (w / 2, -h)), mat, node, side=side)
def projector(c, ax, r, node, q=1, bezel=None, n=20, lens=None):
    """round lens in a bright ring, looking along ax"""
    f = Vector((q, 1, 1)); ax = Vector((ax[0] * q, ax[1], ax[2])).normalized(); c = Vector((c[0] * q, c[1], c[2])); M = Matrix.Translation(c) @ Vector((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4()
    def lt(prof, mat): me = bpy.data.meshes.new('m'); k = len(prof); V = [M @ Vector((b * math.cos(t), b * math.sin(t), a)) for t in [2 * math.pi * i / n for i in range(n)] for a, b in prof]; loft([[V[i * k + j] for j in range(k)] for i in list(range(n)) + [0]], mat, node, angle=40)
    lt(((-.03, r * 1.22), (.004, r * 1.22), (.007, r * 1.14), (.002, r * 1.04), (-.01, r * 1.0)), bezel or chrome); lt(((-.008, r * 1.02), (.001, r * .92), (.012, r * .62), (.018, r * .3), (.020, .0005)), lens or lamp)
def side_mirror(s, y, z, node, out=.150, w=.195, h=.108, mat=None, low=None, blink=True):
    """mirror on a foot"""
    for q in (1, -1):
        nd = node + ('l' if q > 0 else 'r'); p = at(s, y, z, 0, q); c = p + Vector((q * out, -.030, .045)); K = [(-.012, 0, 0, 1.5), (.02, -.004, .004, 1.05), (.055, -.014, .016, .85), (.09, -.022, .030, 1.0)]
        loft([[p + Vector((q * x, b + .036 * math.cos(a) * k, u + .014 * math.sin(a) * k)) for a in [2 * math.pi * i / 10 for i in range(10)]] for x, b, u, k in K], low or black, nd, closed=True, cap=True, angle=60)
        S = []; T_ = [(.036, .90), (.030, .985), (.010, 1.0), (-.020, .97), (-.050, .86), (-.074, .64), (-.088, .34), (-.092, .04)]
        for d, k in T_: S.append([c + Vector((q * (x * w * k + .010 * (1 - k)), d + abs(x) * x * q * 0 - .05 * (x if x > 0 else 0) * -0 + .045 * (x + .5) ** 2, u * h * k + .012 * (1 - k))) for x, u in rr(0, 0, 1, 1, .36, 5)])
        loft(S, mat or paint, nd, closed=True, angle=60); f = S[0]; m = sum(f, Vector()) / len(f); R = [f, [m + (v - m) * .955 + Vector((0, -.004, 0)) for v in f], [m + (v - m) * .93 + Vector((0, -.012, 0)) for v in f]]; loft(R, black, nd, closed=True, angle=30); add(mesh([m + (v - m) * .93 + Vector((0, -.012, 0)) for v in f], [tuple(range(len(f)))]), mir, nd)
        e = [c + Vector((q * w * x * .93, d + .045 * (x + .5) ** 2, -.006)) for x, d in ((.10, -.0885), (.30, -.078), (.44, -.056), (.505, -.026))]; tube(e, .0055, amber if blink else black, nd, 0, 6)
def wiper(s, p0, p1, blade, node='body'):
    """arm from p0 to the middle of the blade; all given as T points on the glass"""
    a = rail(s, s.T([p0]), .004)[0]; L = rail(s, s.T(spline(blade, .08)), .012); m = L[len(L) // 2]; tube([Vector(a), Vector(a + (m - a) * .3) + Vector((0, 0, .014)), Vector(m) + Vector((0, 0, .006))], lambda t: .0085 - .004 * t, black, node, 0, 6); cyl(a, .015, .024, 'z', black, node, 10); tube([Vector(p) for p in L], .0055, rubber, node, 0, 5)
def number(s, z, w=.42, h=.125, rear=False, node='plate_f', back=.008):
    """blank plate, a little curved like the bumper"""
    X_ = np.linspace(-w / 2, w / 2, 7); f = s.B if rear else s.F; y = f([(0, z)])[0][1]; g = 1 if rear else -1; e = f([(w / 2, z)])[0][1] - y; Y = [y + e * (x / w * 2) ** 2 * .9 + g * back for x in X_]
    for o, k, m in ((0, 1.0, black), (g * .004, .955, plate)): loft([[Vector((x * k, yy + o - g * .010, z - h / 2 * k)), Vector((x * k, yy + o, z - h / 2 * k)), Vector((x * k, yy + o, z + h / 2 * k)), Vector((x * k, yy + o - g * .010, z + h / 2 * k))] for x, yy in zip(X_, Y)], m, node, cap=True, angle=30)
    [cyl((x, Y[3] + g * .0045 + e * (x / w * 2) ** 2 * .9, z + h * .36), .006, .004, 'y', chrome, node, 8, .001) for x in (-.13, .13)]

def chassis(s, w=.74, z=.19, y0=None, y1=None, pipes=((.45, .06),), xw=(.58, .80), axle=True, ex=.68, lift=0.):
    y0 = y0 or s.YF - .55; y1 = y1 or s.YR + .75; box((0, (s.YF + s.YR) / 2, z + .03), (w * 2, s.YR - s.YF - .78, .05), under, bev=.01, seg=1); box((0, (y0 + s.YF) / 2 + .15, z + .05 + lift), (1.0, s.YF - y0 + .5, .05), under, bev=.01, seg=1); box((0, (y1 + s.YR) / 2 - .1, z + .08 + lift), (1.0, y1 - s.YR + .5, .06), under, bev=.01, seg=1)
    for i, y in enumerate((s.YF, s.YR)):
        for q in (-1, 1):
            A = [math.radians(-14 + 208 * k / 16) for k in range(17)]; r = s.arch + .012; xo = min(s.S([(y + r * math.cos(a), max(.2, s.R + r * math.sin(a)))])[0][0] for a in A[1:-1]) - .016
            loft([[(q * x, y + r * math.cos(a), s.R + r * math.sin(a)) for x in (xw[0] - .06, xo)] for a in A], under, angle=60); prism([(y + r * math.cos(a), s.R + r * math.sin(a)) for a in A], 'x', q * (xw[0] - .075), q * (xw[0] - .06), under, bev=0)
            if axle: tube([(q * .28, y + .02, s.R - .03), (q * (xw[0] + .02), y, s.R - .02)], .022, under, seg=6); tube([(q * (xw[0] - .03), y + .03, s.R), (q * (xw[0] - .05), y + .05, s.R + .34)], .035, under, seg=8)
        for q in (-1, 1): a = math.radians(20 if i else 160); box((q * (xw[1] - .085), y + .108 * math.cos(a), s.R + .108 * math.sin(a)), (.05, .055, .125), iron, bev=.012, r=rot('X', math.degrees(a)), seg=1)
    if axle: tube([(-.5, s.YR + .05, s.R - .05), (.5, s.YR + .05, s.R - .05)], .035, under, seg=8)
    tube([(.05, s.YF + .3, z), (.05, .3, z), (.18, s.YR - .45, z + .02), (.18, s.YR + ex - .33, z + .06), (.35, s.YR + ex - .13, z + .05)], .026, iron, fil=.12, seg=8, n=3); box((.35, s.YR + ex, z + .07 + lift), (.55, .24, .13), iron, bev=.04)

def cabin(s, yd, zb, seats, bench, zr, xw=.72, wheel=None, seatm=None, floor_=.25, old=False, heads=2, shelf=None):
    """yd: y of the dashboard's rear edge, zb: belt height at the cowl; seats: (x, y of the back's foot, cushion height); bench: (y, z, width) or None; zr: roof"""
    c = 'cabin'; seatm = seatm or seat; hd = cloth if seatm is seat else seatm; wx, wy, wz = wheel or (seats[0], yd + .06, zb - .055)
    box((0, (yd + (bench[0] if bench else .6)) / 2, floor_), (xw * 2 - .06, (bench[0] if bench else .6) - yd + .7, .03), carpet, c, bev=0)
    for q in (-1, 1):
        x, yb, zc = q * seats[0], seats[1], seats[2]; lean = Matrix.Translation((x, yb, zc - .02)) @ rot('X', -17); pad(lean, .47, .56, .12, seatm, c, .036, 18); pad(Matrix.Translation((x, yb - .49, zc - .055)) @ rot('X', -86), .49, .51, .13, seatm, c, .028, 18); e = lean @ Vector((0, .005, .60)); pad(Matrix.Translation(e) @ rot('X', -10), .25, .17, .085, hd, c, .008, 12); [tube([lean @ Vector((u * .055, .01, .53)), e + Vector((u * .055, .008, .05))], .006, chrome, c, seg=5) for u in (-1, 1)]
        box((x, yb - .24, (zc + floor_) / 2 - .06), (.40, .42, zc - floor_ - .12), dash, c, bev=.02, seg=1); w = s.S([(yb + .06, zr - .22)])[0][0] - .035; w2 = s.S([(yb + .08, zc + .10)])[0][0] - .07
        b = [Vector((q * w, yb + .06, zr - .20)), Vector((q * w2, yb + .07, zc + .20)), Vector((q * w2, yb + .07, zc - .12))]; loft([[p + Vector((0, d, 0)) for d in (-.022, .022)] for p in b], rubber, c); box(b[0], (.018, .05, .08), dash, c, .006, seg=1)
        p = s.T([(.33, s.wt + .09)])[0]; box((q * .33, p[1], p[2] - .050), (.34, .15, .012), liner, c, .005, r=rot('X', 9), seg=1)
    if bench:
        y, z, w = bench; k = 2 if w < 1.15 else 3
        for i in range(k): x = (i - (k - 1) / 2) * w / k; pad(Matrix.Translation((x, y - .47, z - .055)) @ rot('X', -87), w / k * 1.03, .50, .14, seatm, c, .010, 14); pad(Matrix.Translation((x, y, z - .02)) @ rot('X', -24), w / k * 1.03, .55, .12, seatm, c, .012, 14)
        for i in range(heads): x = (i - (heads - 1) / 2) * w / max(1, heads - 1) * .62; pad(Matrix.Translation((x, y + .235, z + .50)) @ rot('X', -20), .24, .13, .075, hd, c, .006, 12)
        box((0, y - .25, z - .17), (w, .42, .12), carpet, c, bev=0)
    if shelf: box((0, (shelf[0] + shelf[1]) / 2, shelf[2]), (shelf[3], shelf[1] - shelf[0], .02), cloth, c, bev=.004, seg=1); [box((q * shelf[3] * .30, (shelf[0] + shelf[1]) / 2, shelf[2] + .012), (.20, .13, .010), rubber, c, .004, seg=1) for q in (-1, 1)]
    # dashboard: one moulding with a hood over the dials
    yc = s.T([(0, yd - .15)])[0][1] - .22; K = [(yd - .42, zb - .030, 0), (yd - .22, zb - .012, .4), (yd - .08, zb - .014, 1), (yd - .015, zb - .035, 1), (yd, zb - .062, .2), (yd - .012, zb - .16, 0), (yd - .045, zb - .20, 0), (yd - .06, zb - .32, 0), (yd - .16, zb - .42, 0)]
    if old: K = [(yd - .42, zb - .030, 0), (yd - .18, zb - .020, .3), (yd - .05, zb - .022, 1), (yd - .005, zb - .032, 1), (yd, zb - .055, .3), (yd - .004, zb - .20, 0), (yd - .03, zb - .215, 0), (yd - .035, zb - .34, 0), (yd - .14, zb - .42, 0)]
    foot = lambda x: np.interp(abs(x), *np.array(s.foot).T) + .035          # stays behind the foot of the screen
    loft([[(x, max(foot(x), y - .10 * abs(x / xw) ** 3 * (z > zb - .1)), z + .042 * math.exp(-((x - wx) / .20) ** 4) * k) for y, z, k in K] for x in np.linspace(-xw, xw, 23)], dash, c, angle=45)
    box((wx, yd - .014, zb - .052), (.32, .02, .085), gloss, c, .01, r=rot('X', -14), seg=1); [cyl((wx + d, yd - .002, zb - .052), .034, .006, 'y', screen, c, 18, .001) for d in (-.085, .085)]; [lathe([(0, .038), (.006, .037), (.006, .034), (0, .033)], (wx + d, yd - .001, zb - .052), 'y', chrome, c, 18) for d in (-.085, .085)]
    if old: box((0, yd + .001, zb - .115), (.24, .012, .15), black, c, .006, seg=1); [box((0, yd + .009, zb - .115 + d), (.18, .008, .045), rubber, c, .003, seg=1) for d in (-.040, .018)]; [cyl((d, yd - .025, zb - .265), .017, .03, 'y', black, c, 12) for d in (-.07, 0, .07)]
    else: box((0, yd - .02, zb + .025), (.27, .016, .155), gloss, c, .008, r=rot('X', -10)); box((0, yd - .0105, zb + .026), (.245, .003, .130), screen, c, 0, r=rot('X', -10)); box((0, yd - .015, zb - .205), (.25, .03, .055), gloss, c, .008, seg=1); [cyl((d, yd + .004, zb - .205), .019, .03, 'y', alu, c, 14) for d in (-.085, .085)]
    for x in (-xw + .10, -.20, .20, xw - .09): box((x, yd - .012 - .04 * (abs(x) > .4), zb - .105), (.105, .026, .055), gloss, c, .008, seg=1); [box((x, yd + .003 - .04 * (abs(x) > .4), zb - .105 + d), (.088, .006, .005), dash, c, 0) for d in (-.012, .004, .018)]
    box((0, yd + .33, .40 + (seats[2] - .5) * .6), (.19, .86, .24), dash, c, .03); box((0, yd + .68, seats[2] + .085), (.17, .32, .07), hd, c, .025); lathe([(0, .055), (.03, .050), (.055, .022), (.12, .012)], (0, yd + .20, .515 + (seats[2] - .5) * .6), 'z', rubber, c, 12); ell((0, yd + .20, .655 + (seats[2] - .5) * .6), (.022, .026, .032), None, gloss, c, (10, 7)); [cyl((.0, yd + .36 + d, .522 + (seats[2] - .5) * .6), .038, .006, 'z', rubber, c, 14, .001) for d in (0, .095)]
    M = Matrix.Translation((wx, wy, wz)) @ rot('X', -66) @ rot('Z', 180); tube([M @ Vector((.182 * math.cos(t), .182 * math.sin(t) * (1 if old else .96), 0)) for t in [i * math.pi / 14 for i in range(28)]], .0150, rubber, 'steering_wheel', 0, 8, True)
    for t in ((0, math.pi, -math.pi / 2) if not old else (-.25, math.pi + .25, -1.1, math.pi + 1.1)): tube([M @ Vector((0, 0, -.02)), M @ Vector((.175 * math.cos(t), .175 * math.sin(t), 0))], .013, dash if old else alu, 'steering_wheel', seg=6)
    ell(M @ Vector((0, 0, -.012)), (.070, .058, .028), M.to_3x3(), dash, 'steering_wheel', (14, 7), .7); s.sw = (wx, wy, wz); tube([M @ Vector((0, 0, -.02)), M @ Vector((0, 0, -.28))], .030, dash, c, seg=8); [tube([M @ Vector((q * .02, 0, -.07)), M @ Vector((q * .15, .03, -.055))], .007, black, c, seg=6) for q in (-1, 1)]
    r = s.T([(0, s.wt - .10)])[0]; m = Vector((0, r[1] + .055, r[2] - .075)); ell(m, (.115, .012, .032), None, gloss, c, (14, 7), .6); box(m + Vector((0, .0115, 0)), (.20, .002, .048), mir, c, 0); tube([m, Vector(r) - Vector((0, 0, .006))], .008, dash, c, seg=6)

# ---------- 1. saloon ----------
def sedan():
    YF, YR, AR = -1.40, 1.30, .362
    plan = C((-2.36, .70), (-2.1, .800), (-1.75, .868), (-1.4, .892), (-.6, .902), (.4, .905), (1.3, .905), (1.8, .880), (2.1, .835), (2.4, .76)); sec = C((.12, -.085), (.22, -.045), (.32, -.024), (.42, -.018), (.55, -.012), (.66, -.002), (.74, .004), (.80, .001), (.88, -.024), (.95, -.060), (1.05, -.12)); char = C((-1.9, .735), (-1.2, .765), (0, .795), (1.2, .830), (2.2, .865))
    top = C((-2.40, .735), (-2.28, .770), (-2.05, .820), (-1.75, .864), (-1.4, .898), (-1.0, .926), (-.6, .938), (.4, .950), (1.2, .978), (1.6, 1.002), (1.95, 1.016), (2.2, 1.026), (2.34, 1.032), (2.42, 1.03)); front = C((.12, -2.16), (.18, -2.24), (.25, -2.285), (.34, -2.295), (.46, -2.300), (.56, -2.305), (.66, -2.295), (.74, -2.265), (.82, -2.18), (.92, -2.0)); rear = C((.12, 2.14), (.2, 2.24), (.30, 2.315), (.42, 2.345), (.56, 2.350), (.64, 2.330), (.72, 2.315), (.85, 2.315), (.94, 2.325), (1.02, 2.352), (1.12, 2.36))
    ghs = C((.85, .855), (.95, .835), (1.05, .800), (1.20, .738), (1.33, .672), (1.42, .612), (1.5, .55)); ghp = C((-1.1, 1.0), (.2, 1.0), (.9, .975), (1.5, .915), (1.9, .85)); roof = C((-.9, 1.32), (-.4, 1.408), (0, 1.440), (.35, 1.447), (.8, 1.428), (1.2, 1.375), (1.8, 1.22))
    def f(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; X = plan(y) + sec(z)
        zc = char(y); X = X + .010 * ss(z, zc + .008, zc - .008) * ss(np.abs(y - .1), 2.1, 1.6) - .016 * bell(z - .50 - .03 * y, .080) * ss(y, -1.0, -.7) * ss(y, 1.0, .75)          # shoulder crease, hollow along the doors
        for ya in (YF, YR): d = np.hypot(y - ya, z - .32); X = X + .016 * bell(d - AR - .005, .085) * ss(z, .16, .30)
        fr = y * -1 + front(z) + .30 * np.clip(x / .85, 0, 1.3) ** 2.6; fr = fr - .016 * ss(z, .262, .240) + .014 * bell(z - .455, .06) * ss(x, .62, .50) - .010 * ss(np.abs(x - .02 - z * .85 - .02), .05, .0) * ss(z, .25, .35) * ss(z, .70, .58) * 0; rr_ = y - rear(z) + .17 * np.clip(x / .85, 0, 1.3) ** 2.8
        t = top(y) - .050 * (x / .8) ** 2.2 + .013 * ss(x, .488 + .045 * ss(y, -2.2, -1.0), .455 + .045 * ss(y, -2.2, -1.0)) * ss(y, -2.30, -2.0) * ss(y, -.75, -1.0)
        lo = smax(x - X, z - t, .060); lo = smax(lo, fr, .09); lo = smax(lo, rr_, .055 + .05 * ss(z, .9, .7)); lo = smax(lo, .165 + .05 * ss(np.abs(y), 1.7, 2.3) - z, .05)
        ws = (y + 1.045 - .19 * (x / .7) ** 2) * -.545 + (z - .925) * .838 - .012 * bell(y + .62, .35); rw = (y - .92 + .10 * (x / .6) ** 2) * .455 + (z - 1.405) * .890 - .012 * bell(y - 1.3, .3)
        g = smax(smax(ws, z - roof(y) + .050 * (x / .6) ** 2.2, .10), rw, .22); g = smax(smax(g, x - ghs(z) * ghp(y), .075), .80 - z, .02); return smin(lo, g, .035)
    s = Car(f, YF, YR, .32, AR); s.wt, s.tr, s.tint, s.wheel = -.33, .785, [.085, .125, .175], 'car_wheel_alloy'; s.rows, s.char, s.foot = (.42, .52, .62, .70), char, [(0, -1.035), (.35, -.995), (.58, -.905), (.690, -.835)]
    # shared lines, left side
    cowl = s.line(('T', (0, -1.075), (.35, -1.045), (.60, -.952), (.712, -.860))); wl = s.line(('T', (0, -1.035), (.35, -.995), (.58, -.905), (.690, -.835)), ('T', (.690, -.835), (.622, -.52), (.560, -.265)), ('T', (.560, -.265), (.30, -.315), (0, -.330)))
    hs = s.line(('T', (.712, -.860), (.746, -.955), (.758, -1.10), (.755, -1.3), (.735, -1.65), (.700, -1.88), tuple(s.N([(43, .790)])[0][:2]))); LA = [(43, .790), (30, .757), (24.5, .745)]                                       # hood side, then along the lamp's upper edge
    hf = s.line(('N', *LA)); hf0 = s.line(('N', (24.5, .745), (15, .741), (0, .740))); hoodl = join(hs, hf, hf0)
    lamp_ = join(s.line(('N', (24.5, .741), (30, .753), (43, .786), (54, .808), (66, .822))), s.line(('N', (66, .822), (67.5, .800), (58, .752), (45, .712), (33, .690), (26, .682))), s.line(('N', (26, .682), (23.6, .708), (24.5, .741)), step=.03))
    AF = 128; pa = (YF + AR * math.cos(math.radians(AF)), .32 + AR * math.sin(math.radians(AF))); archr = s.S(arc(YR, .32, AR, 162, 14))
    # bonnet
    panel(s, [sym(join(cowl, hoodl))], paint, 'hood', d=(.16, .10), lines=[s.line(('T', (x * .92, -2.1), (x, -1.6), (x * 1.09, -1.05))) for x in (.455, -.455, .485, -.485)], floor={0: .016}, keep=[lamp_, lamp_ * FLIP]); panel(s, [sym(join(cowl, hoodl))], under, 'hood', d=(.3, .2), hem=False, off=-.03, flip=True)
    # wing
    dfx = -.800; lt = s.line(('N', (66, .825), (54, .811), (43, .790))); tip = s.line(('S', pa, (-1.70, .690), (-1.742, .765))); tipn = s.line(('N', (67.8, .800), (66, .825)), step=.03)
    wing = join(hs[::-1], s.line(('S', (-.845, .925), (dfx, .900))), s.line(('S', (dfx, .900), (dfx - .010, .72), (dfx - .012, .50), (dfx, .30))), s.line(('S', (dfx, .30), (-1.035, .275))), s.S(arc(YF, .32, AR, -8, AF)), tip, tipn, lt)
    wing = wing[np.r_[True, np.linalg.norm(np.diff(wing, axis=0), axis=1) > .004]]; panel(s, [wing], paint, ch=('flank', -1.2), side=2, depth=.03, d=(.075, .042), lines=[s.S([(y, char(y) + o) for y in np.linspace(-1.9, dfx - .02, 14)]) for o in (-.009, .009)], floor={0: .012}, keep=[lamp_])
    # front bumper: grille between the lamps, mouth, brake ducts
    bt = join(s.line(('N', (0, .736), (15, .737), (24.0, .741))), s.line(('N', (24.0, .741), (23.0, .708), (25.6, .678)), step=.03), s.line(('N', (25.6, .678), (33, .686), (45, .708), (58, .748), (67.8, .798))), tip[::-1], s.S(arc(YF, .32, AR, AF, 186)), s.line(('N', (71, .262), (50, .232), (25, .228), (0, .228))))
    slot = [(-20.0, .712), (-17.5, .600), (17.5, .600), (20.0, .712)]; mouth = [(-25, .272), (25, .272), (29.5, .405), (-29.5, .405)]; duct = [(37, .290), (50, .305), (55, .520), (50.5, .560), (41, .45)]
    Ls, Lm, Ld = s.ring('N', slot, .022), s.ring('N', mouth, .040), s.ring('N', duct, .03); panel(s, [sym(bt), Ls, Lm, Ld, Ld[::-1] * FLIP], paint, 'bumper_front', 'nose', (.085, .06), (.004, 0, 0, 0, 0), depth=(.02, .05, .07, .05, .05), floor={0: .014}, keep=[lamp_, lamp_ * FLIP])
    chin = s.ring('N', [(-68, .222), (-68, .185), (68, .185), (68, .222)], .01, .08); panel(s, [chin], black, 'bumper_front', 'nose', (.12, .05), 0, off=-.004, depth=.03)
    # what is behind the openings
    for L in (Ls, Lm): panel(s, [s.near(L)], under, 'bumper_front', 'nose', (.2, .1), 0, off=-.068, hem=False)
    band(s, Ls, ((-.004, -.004), (-.003, .004), (.004, .006), (.011, .002), (.011, -.012)), chrome, 'bumper_front', True, 1)
    for i, z in enumerate((.620, .638, .656, .674, .692)): w = 17.3 + (z - .600) * 22; band(s, rail(s, s.N([(a, z) for a in np.linspace(-w, w, 17)]), -.020), ((-.0060, -.012), (-.0040, .006), (.0010, .009), (.0045, -.012)), gloss, 'bumper_front', side=1)
    for i, z in enumerate((.295, .322, .349, .376)): w = 24.6 + (z - .272) * 32; band(s, rail(s, s.N([(a, z) for a in np.linspace(-w, w, 19)]), -.034), ((-.0045, -.012), (-.0035, .008), (.0035, .010), (.0055, -.012)), black, 'bumper_front', side=1)
    lamp_seat(s, Ld, 'bumper_front', 'nose', .055, black); ribbon(s, s.N([(42.5, .320), (47.4, .42), (50.6, .520)]), .013, lamp, 'bumper_front', off=-.020)
    # head lamps
    n = 'headlight_'; ax = lamp_seat(s, lamp_, n, 'nose', .085); cover_glass(s, lamp_, n, 'nose')
    ribbon(s, s.N([(27.5, .729), (33, .744), (43, .772), (54, .795), (64, .811)]), .011, lamp, n, off=-.014); ribbon(s, s.N([(54, .783), (59, .794), (64.5, .805)]), .012, amber, n, off=-.022)
    for q in (1, -1):
        for a, z, r in ((31, .712, .022), (38.5, .730, .025), (46.5, .750, .024)): p = s.N([(a, z)])[0]; g = s.grad(p)[0]; projector(p - g * .034, unit(g + np.array([0, -1.6, 0])), r, n + ('l' if q > 0 else 'r'), q)
        band(s, rail(s, s.N([(28, .695), (35, .704), (45, .725), (56, .758)]), -.030), ((-.004, -.02), (-.004, .004), (.004, .004), (.004, -.02)), chrome, n + ('l' if q > 0 else 'r'), side=q)
    # --- body side: pillar, roof rail, rear quarter in one piece
    rs = s.line(('T', (.560, -.265), (.560, 0), (.552, .40), (.530, .80), (.512, .985))); rwl = s.line(('T', (.512, .985), (.545, 1.25), (.590, 1.50), (.612, 1.640))); rwt = s.line(('T', (0, 1.045), (.30, 1.030), (.512, .985))); rwb = s.line(('T', (.612, 1.640), (.35, 1.712), (0, 1.735)))
    DF = [(dfx, .335), (.150, .335), (.150, 1.340), (.05, 1.352), (-.08, 1.345), (-.20, 1.312), (-.745, .985), (dfx, .900)]; DR = [(.156, .335), (.865, .335), (.915, .47), (.985, .610), (1.075, .700), (1.110, .82), (1.120, .985), (.930, 1.250), (.80, 1.312), (.66, 1.332), (.156, 1.340)]
    lid = s.line(('T', (.612, 1.665), (.655, 1.80), (.668, 1.98), (.662, 2.12), (.652, 2.205))); tz = s.deg(lid[-1], s.tc); tb_ = tz + .6
    tl = [(tb_ + 2.6, .915), (46, .921), (54, .923), (62, .919), (69, .908), (68, .880), (62, .846), (54, .820), (46, .811), (tb_ + 2.6, .808)]; TL = s.ring('M', tl, [.008, 0, 0, 0, .012, .02, 0, 0, 0, .008], .04, 3)
    bs = join(lid[-1:], s.line(('M', (tz, lid[-1][2] - .03), (tb_, .90), (tb_, .80), (tb_, .735)), step=.04)); th = math.degrees(math.asin((.660 - .32) / AR)); ya = YR + AR * math.cos(math.radians(th)); qb = join(s.line(('M', (tb_, .735), (46, .737), (54, .737))), s.line(('S', (1.93, .732), (1.80, .706), (ya, .660)))[1:])
    seam = s.path('S', [(dfx, .900), (-.745, .985), (-.20, 1.312), (-.08, 1.345), (.05, 1.352), (.150, 1.340), (.66, 1.332), (.80, 1.312), (.930, 1.250), (1.120, .985), (1.110, .82), (1.075, .700), (.985, .610), (.915, .47), (.865, .335)], [0, .03, .08, .05, 0, 0, 0, .05, .06, .02, .04, .05, .06, .04, 0])
    side_ = join(s.line(('S', (dfx, .900), (-.845, .925))), s.line(('T', (.712, -.860), (.690, -.835)), step=.04), wl_side(s, (.690, -.835), (.622, -.52), (.560, -.265)), rs, rwl, s.line(('T', (.612, 1.640), (.612, 1.665)), step=.02), lid, bs[0:], qb, s.S(arc(YR, .32, AR, th, 168)), s.line(('S', (YR + AR * math.cos(math.radians(168)), .32 + AR * math.sin(math.radians(168))), (.865, .335))), seam[::-1])
    side_ = side_[np.r_[True, np.linalg.norm(np.diff(side_, axis=0), axis=1) > .004]]; flap = s.ring('S', [(1.33, .760), (1.48, .760), (1.48, .895), (1.33, .895)], .035, .03)
    panel(s, [side_, TL, flap], paint, ch=('flank', .85), side=2, depth=(.045, .03, .02), d=(.075, .042), floor={0: .014}, keep=[TL], lines=[s.S([(y, char(y) + o) for y in np.linspace(1.16, 2.1, 12)]) for o in (-.009, .009)]); panel(s, [flap], paint, side=2)
    jamb(s, (.150, .336), (.156, 1.336)); 
    # doors
    WF = [(-.640, .985), (.098, 1.000), (.098, 1.296), (.03, 1.302), (-.08, 1.292), (-.175, 1.262)]; WR = [(.208, 1.002), (.93, 1.018), (.985, 1.050), (.850, 1.225), (.74, 1.268), (.62, 1.284), (.208, 1.296)]
    door(s, 'f', DF, WF, .015, .850, [.02, .02, 0, 0, .05, .08, .03, .02], [.03, .02, .02, 0, .04, .08], belt=.98); door(s, 'r', DR, WR, .985, .872, [.02, .02, .04, .06, .05, .04, .02, .06, .05, 0, 0], [.02, .02, .03, .05, .04, 0, .02], belt=.98, hmat=paint)
    for nd, a, b in (('door_f', -.655, .146), ('door_r', .160, 1.075)): band(s, s.S([(y, .974 + .017 * (y + .65) + .010 * ss(y, .5, 1.1)) for y in np.linspace(a, b, 9)]), ((-.008, -.002), (-.007, .005), (0, .008), (.007, .005), (.008, -.002)), chrome, nd)
    for nd, a, b in (('door_f', .102, .1475), ('door_r', .1585, .204)): L = s.S([(a, .992), (b, .992), (b, 1.334), (a, 1.334)]); panel(s, [s.ring('S', [(a, .994), (b, .994), (b, 1.326), (a, 1.326)], .003, .08, 1)], gloss, nd, 'side', (.1, .08), 0, off=.0022, depth=.004, side=2)
    side_mirror(s, -.600, 1.000, 'door_f'); panel(s, [s.ring('S', [(-.745, .990), (-.650, .987), (-.560, 1.040), (-.565, 1.062)], .008, .05, 2)], black, 'door_f', 'side', (.1, .06), 0, off=.004, depth=.006, side=2)
    # sill
    sill = s.ring('S', [(-1.030, .270), (-1.03, .205), (.93, .205), (.93, .270), (.862, .329), (-.80, .329)], .01, .10, 2); panel(s, [sill], paint, side=2, ch='side', d=(.2, .05), floor={0: .012})
    # roof, glass
    roofl = join(s.line(('T', (0, -.330), (.30, -.315), (.560, -.265))), rs, rwt[::-1]); panel(s, [sym(roofl)], paint, 'roof', d=(.16, .12), floor={0: .012}); panel(s, [sym(roofl)], liner, 'roof', d=(.3, .2), off=-.032, hem=False, flip=True)
    pane(s, sym(wl), 'windshield', .045); pane(s, sym(join(rwt, rwl, rwb)), 'glass_rear', .05)
    wiper(s, (.52, -.985), None, [(.60, -.915), (.30, -.965), (-.04, -.985)]); wiper(s, (-.10, -1.055), None, [(0.02, -1.0), (-.30, -.955), (-.58, -.865)])
    band_between(s, s.line(('T', (0, -1.075), (.35, -1.045), (.60, -.952), (.702, -.866))), s.line(('T', (0, -1.035), (.35, -.995), (.58, -.905), (.690, -.835))), black)
    # --- boot lid with its own piece of the light bar
    lidb = s.line(('M', (tb_, .735), (15, .728), (0, .727))); L = join(s.line(('T', (0, 1.760), (.35, 1.737), (.612, 1.665))), lid, bs, lidb); w_ = tb_ - 2.6; tb = [(-w_, .912), (w_, .912), (w_, .846), (-w_, .846)]; TB = s.ring('M', tb, .008, .05)
    panel(s, [sym(L), TB], paint, 'trunk', 'tail', (.10, .07), depth=(.025, .02), floor={0: .014}, keep=[TL, TL * FLIP], lines=[s.M([(a, z) for a in np.linspace(-34, 34, 16)]) for z in (1.035, .985)]); band_between(s, s.line(('T', (0, 1.760), (.35, 1.737), (.612, 1.665))), rwb[::-1], black)
    lamp_seat(s, TB, 'trunk', 'tail', .03, side=1); cover_glass(s, TB, 'trunk', 'tail', 1, tglass); ribbon(s, s.M([(a, .875) for a in np.linspace(1 - w_, w_ - 1, 17)]), .016, tail, 'trunk', 1, off=-.014)
    n = 'taillight_'; lamp_seat(s, TL, n, 'tail', .04); cover_glass(s, TL, n, 'tail', mat=tglass, off=.001); ribbon(s, s.M([(tb_ + 3.4, .909), (47, .915), (57, .915), (66, .904)]), .007, chrome, n, off=-.016); ribbon(s, s.M([(tb_ + 4, .828), (46, .831), (55, .841), (62, .857)]), .018, amber, n, off=-.016); ribbon(s, s.M([(tb_ + 4, .870), (46, .875), (56, .882), (65, .888)]), .020, tail, n, off=-.014)
    # --- rear bumper
    bt = join(s.line(('M', (0, .722), (15, .723), (tb_, .731))), qb[1:], s.S(arc(YR, .32, AR, th, -6)), s.line(('M', (74, .262), (50, .250), (25, .250), (0, .250)))); ref = [(38, .395), (56, .405), (56, .430), (38, .420)]; pl = [(-15, .520), (15, .520), (15.6, .668), (-15.6, .668)]; dif = [(-46, .250), (46, .250), (40, .372), (-40, .372)]; RF, PL = s.ring('M', ref, .006, .04, 2), s.ring('M', pl, .02, .05); DI = s.ring('M', [(-46, .262), (46, .262), (40, .368), (-40, .368)], .02, .06)
    panel(s, [sym(bt), RF, RF[::-1] * FLIP, PL, DI], paint, 'bumper_rear', 'tail', (.10, .07), (.004, 0, 0, 0, 0), depth=(.03, .01, .01, .025, .03), floor={0: .014}, keep=[TL, TL * FLIP]); panel(s, [RF], tail, 'bumper_rear', 'tail', (.1, .06), 0, off=-.004, side=2, hem=False); panel(s, [PL], paint, 'bumper_rear', 'tail', (.1, .07), 0, off=-.022, hem=False); panel(s, [DI], black, 'bumper_rear', 'tail', (.1, .06), 0, off=-.016, hem=False)
    for x in (-.30, -.15, 0, .15, .30): p = s.B([(x, .31)])[0]; box((x, p[1] - .012, .315), (.012, .06, .10), black, 'bumper_rear', .003, seg=1)
    for q in (-1, 1): p = s.B([(q * .50, .30)])[0]; lathe([(-.10, .030), (.012, .034), (.016, .031), (.010, .027), (-.08, .025)], (q * .50, p[1] - .022, .300), 'y', chrome, 'bumper_rear', 18)
    chin = s.ring('M', [(-66, .244), (-66, .205), (66, .205), (66, .244)], .01, .08); panel(s, [chin], black, 'bumper_rear', 'tail', (.12, .05), 0, off=-.004, depth=.03)
    number(s, .592, rear=True, node='plate_r', back=-.010); number(s, .500, node='plate_f', back=.012)
    band(s, s.T([(x, 1.735 + .0) for x in (0, .01)]), ((-.01, 0), (0, .001), (.01, 0)), black, side=1) if 0 else None
    p = s.T([(0, .86)])[0]; loft([[(w * u, p[1] + y, p[2] + h - .004) for u in (-1, -.6, 0, .6, 1)] if 0 else [(u * w, p[1] + y, s.T([(0, p[1] + y)])[0][2] + h * (1 - abs(u) ** 2.5) - .002) for u in np.linspace(-1, 1, 9)] for y, w, h in ((-.09, .012, .002), (-.05, .026, .018), (0, .031, .040), (.05, .026, .055), (.075, .012, .050), (.080, .004, .010))], paint, 'roof', cap=True, angle=50)
    chassis(s, pipes=()); cabin(s, -.60, .945, (.37, .06, .50), (1.02, .50, 1.24), 1.41, .745, shelf=(1.24, 1.66, .985, 1.12))
    s.piv = dict(door_fl=(.86, dfx, .33), door_fr=(-.86, dfx, .33), door_rl=(.88, .156, .33), door_rr=(-.88, .156, .33), hood=(0, -1.0, .90), trunk=(0, 1.72, 1.03)); return s
def wl_side(s, *p): return s.line(('T', *p))
def pane(s, L, node, rim, mat=None, ch='body'):
    """glued-in screen: black printed edge, then clear glass"""
    n, m = frame(s, turn(s, clean(L), 1)); L = turn(s, clean(L), 1); I = s.near(L + m * rim); panel(s, [L, I], gloss, node, ch, d=(.2, .15) if ch == 'body' else (.12, .08), gap=(.005, 0), depth=(.012, 0), r=.002, off=-.002, hem=True); panel(s, [I], mat or glass, node, ch, d=(.16, .14) if ch == 'body' else (.10, .07), gap=0, off=-.003, hem=False)
def band_between(s, A, B, mat, node='body', off=-.012, k=16):
    """dark tray between two half lines (wiper well, gap at the back window)"""
    f = lambda L: np.array([[np.interp(t, np.linspace(0, 1, len(L)), L[:, i]) for i in range(3)] for t in np.linspace(0, 1, k)]); A = f(np.asarray(A)); B = np.asarray(B); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))]; la = np.linalg.norm(np.diff(A, axis=0), axis=1).sum(); e = min(d[-1], la); B = np.array([[np.interp(t * e, d, B[:, i]) for i in range(3)] for t in np.linspace(0, 1, k)]); w = unit(B - A); A, B = A - w * .012, B + w * .012; R = lambda L, q: [Vector(p * np.array([q, 1, 1]) + (0, 0, off)) for p in L]
    for q in (1, -1): loft([[a, b] for a, b in zip(R(A, q), R(B, q))], mat, node, angle=50)
def jamb(s, lo, hi):
    """middle post behind the doors"""
    y0, y1 = lo[0] - .055, lo[0] + .06; Z = np.linspace(lo[1] - .01, hi[1], 12); A, B = s.S([(y0, z) for z in Z]), s.S([(y1, z) for z in Z])
    for q in (1, -1): f = np.array([q, 1, 1]); loft([[Vector((a - (.045, 0, 0)) * f), Vector((b - (.045, 0, 0)) * f)] for a, b in zip(A, B)], black, angle=60)

# ---------- what the other four share ----------
def tidy(L, d=.004): return L[np.r_[True, np.linalg.norm(np.diff(L, axis=0), axis=1) > d]]
def shell(s, cowl, base, post, head, hoodside, nose, wingfront, lampk, roofside, rearpath, th, seam, seamr, doors, char=None, tailk=(), holes=(), rooftail=None, sill=(.205, .270, .329), belt=.98, ribs=(), AF=128, trim_=chr(0), wingbase=None, hoodlines=()):
    """bonnet, wings, side panels, doors, sill, roof, screen. All lines run on the left side.
    cowl, base, post, head: T points of the well's front edge, the glass foot (middle to corner), the pillar, the glass top (corner to middle); hoodside: T points from the cowl backwards to the nose;
    nose: N points of the bonnet's front edge, side to middle; wingfront: 3D line from the front arch up to the bonnet's front corner; roofside: T points; rearpath: 3D line from the roof's rear corner down to the rear arch; th: where on the rear arch (degrees);
    seam: S points of the door opening, from the wing's top corner over the doors to the sill"""
    s.foot = base; YF, YR, R, AR = s.YF, s.YR, s.R, s.arch; cw = s.line(('T', *cowl)); wl = join(s.line(('T', *base)), s.line(('T', *post)), s.line(('T', *head))); nl = s.line(('N', *nose)); hs = s.line(('T', *hoodside, tuple(nl[0][:2]))); dfx, dz = seam[0]; dl = seam[-1]
    H = sym(join(cw, hs, nl)); keep = [q for l in lampk for q in (l, l * FLIP)]; panel(s, [H], paint, 'hood', d=(.10, .085), floor={0: .016}, keep=keep, lines=hoodlines); panel(s, [H], under, 'hood', d=(.3, .2), hem=False, off=-.03, flip=True)
    pa = (YF + AR * math.cos(math.radians(AF)), R + AR * math.sin(math.radians(AF))); fb = sill[1] + .005; a0 = math.degrees(math.asin((fb - R) / AR)); ln = [s.S([(y, char(y) + o) for y in np.linspace(YF - .45, dfx - .02, 12)]) for o in (-.009, .009)] if char else ()
    front = s.line(('S', (dfx, dz), (dfx - .004, .72), (dfx - .006, .50), (dfx, sill[2] - .03))); wing = tidy(join(hs[::-1], s.line(('S', wingbase or (dfx - .045, dz + .022), (dfx, dz))), front, s.line(('S', (dfx, sill[2] - .03), (YF + AR * math.cos(math.radians(a0)), fb))), s.S(arc(YF, R, AR, a0, AF)), wingfront)); panel(s, [wing], paint, ch=('flank', YF + .15), side=2, depth=.03, d=getattr(s, 'sided', (.075, .042)), lines=ln, floor={0: .012}, keep=lampk)
    rs = s.line(('T', *roofside)); sm = s.path('S', seam, seamr); a1 = 180 - a0; ln = [s.S([(y, char(y) + o) for y in np.linspace(max(p[0] for p in seam) + .04, YR + .7, 12)]) for o in (-.009, .009)] if char else ()
    side_ = tidy(join(s.line(('S', (dfx, dz), wingbase or (dfx - .045, dz + .022))), s.line(('T', cowl[-1], base[-1]), step=.04), s.line(('T', *post)), rs, rearpath, s.S(arc(YR, R, AR, th, a1)), s.line(('S', (YR + AR * math.cos(math.radians(a1)), fb), dl)), sm[::-1])); panel(s, [side_, *tailk, *holes], paint, ch=('flank', YR - .45), side=2, depth=(.045,) + (.03,) * len(tailk) + (.02,) * len(holes), d=getattr(s, 'sided', (.075, .042)), floor={0: .014}, keep=list(tailk), lines=ln)
    for d in doors: door(s, d['n'], d['P'], d['W'], *d['h'], d['rP'], d['rW'], belt=belt, frame_=d.get('frame'), hmat=d.get('hmat'))
    y0, y1 = YF + AR * math.cos(math.radians(a0)), YR + AR * math.cos(math.radians(a1)); panel(s, [s.ring('S', [(y0, sill[1]), (y0, sill[0]), (y1, sill[0]), (y1, sill[1]), (dl[0], sill[2]), (dfx, sill[2])], .01, .10, 2)], s.sillmat, side=2, ch='side', d=(.2, .05), floor={0: .012})
    top_ = s.line(('T', *head)); RL = sym(join(top_[::-1], rs, s.line(('T', *rooftail)))); panel(s, [RL], paint, 'roof', d=(.16, .12), floor={0: .012}, lines=ribs); panel(s, [RL], liner, 'roof', d=(.3, .2), off=-.032, hem=False, flip=True)
    pane(s, sym(wl), 'windshield', .045); c = [tuple(p) for p in cowl]; c[-1] = (c[-1][0] - .010, c[-1][1] - .006); band_between(s, s.line(('T', *c)), s.line(('T', *base)), black); return s
def grille(s, L, node, bars, w, deep=.03, uprights=0, zr=None, mat=None, ring=None, back=.068, k=1.):
    """dark back, bars that follow the nose; w: half width in degrees at height z"""
    panel(s, [s.near(L)], under, node, 'nose', (.2, .1), 0, off=-back, hem=False)
    for z in bars: a = w(z); band(s, rail(s, s.N([(t, z) for t in np.linspace(-a, a, 17)]), -deep), ((-.0055 * k, -.012), (-.0040 * k, .006), (.0010, .009), (.0045 * k, -.012)), mat or gloss, node, side=1)
    if uprights:
        for t in np.linspace(-.92, .92, uprights): p, q = s.N([(t * w(zr[0]), zr[0]), (t * w(zr[1]), zr[1])]); m = s.N([((t * w(zr[0]) + t * w(zr[1])) / 2, (zr[0] + zr[1]) / 2)])[0]; tube([Vector(v + (0, deep + .006, 0)) for v in (p, m, q)], .0038, mat or gloss, node, 0, 4)
    if ring: band(s, L, ((-.004, -.004), (-.003, .004), (.004, .006), (.011, .002), (.011, -.012)), ring, node, True, 1)
def shift_doors(D, dy=0, dz=0): return [(y + dy, z + dz) for y, z in D]

# ---------- 2. five-door hatchback ----------
def hatchback():
    YF, YR, AR = -1.28, 1.30, .365
    plan = C((-2.2, .70), (-1.9, .800), (-1.6, .862), (-1.28, .888), (-.5, .893), (.5, .893), (1.32, .900), (1.65, .885), (1.85, .850), (2.05, .80)); sec = C((.12, -.080), (.22, -.040), (.32, -.018), (.42, -.014), (.55, -.012), (.68, -.003), (.80, .004), (.88, .000), (.95, -.024), (1.02, -.060), (1.12, -.12)); char = C((-1.8, .800), (-1.2, .822), (0, .850), (1.2, .890), (2.1, .925))
    top = C((-2.2, .770), (-2.05, .828), (-1.8, .884), (-1.5, .925), (-1.2, .953), (-.9, .968), (-.5, .972), (.5, .995), (1.3, 1.02), (2.2, 1.03)); front = C((.12, -1.99), (.18, -2.06), (.26, -2.105), (.40, -2.120), (.56, -2.120), (.68, -2.108), (.78, -2.070), (.86, -1.98), (.96, -1.80)); rear = C((.12, 1.83), (.2, 1.93), (.30, 1.985), (.45, 2.005), (.58, 2.002), (.68, 1.985), (.82, 1.968), (.97, 1.945), (1.1, 1.91))
    ghs = C((.85, .860), (.97, .838), (1.08, .800), (1.20, .750), (1.33, .688), (1.43, .630), (1.52, .56)); ghp = C((-1., 1.0), (.5, 1.0), (1.0, .985), (1.5, .945), (1.9, .89)); roof = C((-.8, 1.35), (-.35, 1.432), (.05, 1.466), (.5, 1.474), (1.0, 1.452), (1.5, 1.402), (1.9, 1.34))
    def f(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; X = plan(y) + sec(z); zc = char(y); X = X + .010 * ss(z, zc + .008, zc - .008) * ss(np.abs(y - .1), 1.9, 1.5) - .015 * bell(z - .56 - .05 * y, .085) * ss(y, -.9, -.6) * ss(y, 1.0, .75) + .010 * bell(z - .40, .03) * ss(y, -.85, -.6) * ss(y, .95, .8)
        for ya in (YF, YR): d = np.hypot(y - ya, z - .32); X = X + .022 * bell(d - AR - .005, .075) * ss(z, .16, .30)
        fr = front(z) - y + .30 * np.clip(x / .85, 0, 1.3) ** 2.5 - .014 * ss(z, .244, .222) + .012 * bell(z - .62, .04) * ss(x, .75, .60); rr_ = y - rear(z) + .20 * np.clip(x / .85, 0, 1.3) ** 3.2
        t = top(y) - .055 * (x / .8) ** 2.2 + .016 * ss(x, .40 + .10 * ss(y, -2.05, -1.0), .37 + .10 * ss(y, -2.05, -1.0)) * ss(y, -2.12, -1.8) * ss(y, -.7, -.95)
        lo = smax(x - X, z - t, .060); lo = smax(lo, fr, .09); lo = smax(lo, rr_, .08); lo = smax(lo, .165 + .05 * ss(np.abs(y), 1.6, 2.1) - z, .05)
        ws = (y + .965 - .19 * (x / .7) ** 2) * -.545 + (z - .952) * .838 - .012 * bell(y + .55, .35); rw = (y - 1.600 + .10 * (x / .6) ** 2) * .732 + (z - 1.385) * .681
        g = smax(smax(ws, z - roof(y) + .050 * (x / .6) ** 2.2, .10), rw, .06); g = smax(smax(smax(g, x - ghs(z) * ghp(y), .070), .80 - z, .02), rr_, .04); return smin(lo, g, .030)
    s = Car(f, YF, YR, .32, AR); s.wt, s.tr, s.tint, s.wheel, s.sillmat = -.24, .775, [.66, .20, .025], 'car_wheel_alloy', black; s.rows, s.char = (.40, .52, .62, .72, .80), char; dfx = -.720
    # face lines
    lamp_ = join(s.line(('N', (29.5, .742), (34, .774), (45, .808), (56, .830), (66, .842))), s.line(('N', (66, .842), (68, .822), (62, .772), (50, .722), (37, .694), (31, .688))), s.line(('N', (31, .688), (28.8, .708), (29.5, .742)), step=.03)); pa = lambda a: (YF + AR * math.cos(math.radians(a)), .32 + AR * math.sin(math.radians(a))); AF = 126
    wf = join(s.line(('S', pa(AF), (-1.590, .70), (-1.632, .765))), s.line(('N', (68.4, .822), (66, .846)), step=.03), s.line(('N', (66, .846), (56, .834), (45, .812)))); under_ = join(s.line(('N', (0, .774), (20, .772), (29.2, .746))), s.line(('N', (29.2, .746), (28.4, .708), (31, .684)), step=.03), s.line(('N', (31, .684), (37, .690), (50, .718), (62, .768), (68.4, .820))), s.line(('S', (-1.632, .765), (-1.590, .70), pa(AF))))
    # tail lines
    gate = s.line(('T', (.562, 1.36), (.556, 1.490))); p = gate[-1]; edge = join(gate[-1:], s.line(('B', (.560, p[2] - .035), (.578, 1.25), (.600, 1.10), (.606, 1.00), (.602, .88), (.598, .76), (.596, .665)), step=.045)); D = s.deg(s.B([(.602, .88)])[0], s.tc)
    th = 62.; ya = pa(th)[0] - YF + YR; qb = join(edge[-1:], s.line(('S', (1.77, .664), (1.66, .658), (ya, pa(th)[1])))); TL = s.ring('M', [(D + 2.4, 1.000), (58, 1.012), (65, 1.006), (72, .978), (73, .940), (66, .892), (60.5, .845), (58.5, .775), (D + 2.2, .770)], [.01, 0, .02, .02, .02, .03, .03, .02, .01], .04, 3)
    seam = [(dfx, .938), (-.665, 1.020), (-.150, 1.352), (-.04, 1.385), (.08, 1.396), (.205, 1.396), (.86, 1.378), (.985, 1.352), (1.075, 1.265), (1.165, 1.040), (1.155, .86), (1.110, .73), (1.015, .625), (.945, .48), (.900, .335)]; sr = [0, .03, .08, .05, 0, 0, 0, .06, .06, .03, .04, .05, .06, .04, 0]
    DF = [(dfx, .335), (.202, .335), (.202, 1.396), (.08, 1.396), (-.04, 1.385), (-.150, 1.352), (-.665, 1.020), (dfx, .938)]; DR = [(.208, .335), *seam[::-1][:9], (.208, 1.396)]
    WF = [(-.560, 1.022), (.150, 1.040), (.150, 1.350), (.07, 1.352), (-.04, 1.338), (-.128, 1.310)]; WR = [(.260, 1.043), (.93, 1.064), (1.085, 1.082), (1.010, 1.250), (.945, 1.316), (.85, 1.334), (.260, 1.350)]
    flap = s.ring('S', [(1.33, .790), (1.47, .790), (1.47, .915), (1.33, .915)], .05, .03)
    shell(s, [(0, -.995), (.35, -.965), (.60, -.872), (.712, -.779)], [(0, -.955), (.35, -.915), (.58, -.825), (.690, -.755)], [(.690, -.755), (.624, -.44), (.568, -.180)], [(.568, -.180), (.30, -.230), (0, -.245)], [(.712, -.779), (.742, -.88), (.752, -1.02), (.742, -1.25), (.715, -1.50), (.680, -1.68)], [(45, .812), (34, .778), (29.0, .770), (18, .777), (0, .779)], wf, [lamp_],
          [(.568, -.180), (.572, .10), (.572, .60), (.566, 1.05), (.562, 1.36), (.556, 1.490)], join(edge, qb), th, seam, sr,
          [dict(n='f', P=DF, W=WF, h=(.055, .905), rP=[.02, .02, 0, 0, .05, .08, .03, .02], rW=[.03, .02, .02, 0, .04, .08]), dict(n='r', P=DR, W=WR, h=(1.025, .925), rP=[.02, .02, .04, .06, .05, .04, .03, .06, .06, 0], rW=[.02, 0, .03, .04, .04, 0, .02])], char, [TL], [flap], [(.556, 1.490), (.30, 1.532), (0, 1.542)], belt=1.02, AF=AF)
    panel(s, [flap], paint, side=2); jamb(s, (.202, .336), (.208, 1.385))
    for nd, a, b in (('door_f', .154, .1995), ('door_r', .2105, .256)): panel(s, [s.ring('S', [(a, 1.034), (b, 1.034), (b, 1.364), (a, 1.364)], .003, .08, 1)], gloss, nd, 'side', (.1, .08), 0, off=.0022, depth=.004, side=2)
    for nd, a, b in (('door_f', -.575, .198), ('door_r', .212, 1.115)): band(s, s.S([(y, 1.010 + .026 * (y + .575)) for y in np.linspace(a, b, 9)]), ((-.008, -.002), (-.007, .005), (0, .008), (.007, .005), (.008, -.002)), gloss, nd)
    side_mirror(s, -.525, 1.040, 'door_f', low=gloss); panel(s, [s.ring('S', [(-.665, 1.024), (-.570, 1.022), (-.480, 1.075), (-.485, 1.098)], .008, .05, 2)], black, 'door_f', 'side', (.1, .06), 0, off=.004, depth=.006, side=2)
    wiper(s, (.52, -.905), None, [(.60, -.835), (.30, -.885), (-.04, -.905)]); wiper(s, (-.10, -.975), None, [(0.02, -.92), (-.30, -.875), (-.58, -.785)])
    # --- front: thin dark slot between the lamps, one big mouth with the plate in it, round fog lamps
    bt = join(under_, s.S(arc(YF, .32, AR, AF, 189)), s.line(('N', (71, .262), (50, .232), (25, .226), (0, .226)))); nb = 'bumper_front'; Ls = s.ring('N', [(-26.5, .744), (-26.5, .708), (26.5, .708), (26.5, .744)], .010); Lm = s.ring('N', [(-23, .282), (23, .282), (30.5, .38), (25.5, .570), (-25.5, .570), (-30.5, .38)], .045); Ld = s.ring('N', [(39, .300), (54, .320), (58, .440), (52, .480), (43, .455), (37.5, .38)], .035)
    panel(s, [sym(bt), Ls, Lm, Ld, Ld[::-1] * FLIP], paint, nb, 'nose', (.085, .06), (.004, 0, 0, 0, 0), depth=(.02, .03, .05, .04, .04), floor={0: .014}, keep=[lamp_, lamp_ * FLIP]); panel(s, [s.ring('N', [(-69, .222), (-69, .182), (69, .182), (69, .222)], .01, .08)], black, nb, 'nose', (.12, .05), 0, off=-.004, depth=.03)
    panel(s, [Ls], gloss, nb, 'nose', (.2, .05), 0, off=-.014, hem=False); band(s, rail(s, s.N([(a, .726) for a in np.linspace(-26, 26, 17)]), -.012), ((-.003, -.002), (-.002, .006), (.002, .006), (.003, -.002)), chrome, nb, side=1)
    wm = lambda z: 23 + 7 * (z - .282) / .098 if z < .38 else 30 - 4.6 * (z - .38) / .19; grille(s, Lm, nb, (.302, .331, .361, .394, .427, .460, .493, .526, .555), wm, .034, 17, (.295, .560), ring=gloss)
    lamp_seat(s, Ld, nb, 'nose', .05, black); n = 'headlight_'
    for q in (1, -1): p = s.N([(47.5, .392)])[0]; g = s.grad(p)[0]; projector(p - g * .030, unit(g + np.array([0, -1.2, 0])), .036, nb, q)
    lamp_seat(s, lamp_, n, 'nose', .09); cover_glass(s, lamp_, n, 'nose')
    ribbon(s, s.N([(31.2, .702), (38, .710), (50, .738), (61, .784), (66, .820)]), .012, lamp, n, off=-.014); ribbon(s, s.N([(50, .802), (57, .816), (64, .828)]), .012, amber, n, off=-.020)
    for q in (1, -1):
        for a, z, r in ((36.5, .736, .026), (47.5, .765, .028)): p = s.N([(a, z)])[0]; g = s.grad(p)[0]; projector(p - g * .040, unit(g + np.array([0, -1.6, 0])), r, n + ('l' if q > 0 else 'r'), q)
    # --- tailgate: glass, lamp wings, plate, spoiler
    TB = s.ring('M', [(D - 2., 1.004), (D - 2., .905), (40, .905), (37.5, .930), (37.5, .985), (39, 1.000)], [.01, .01, .02, .02, .02, .01], .04, 3); G_ = sym(s.path('B', [(0, 1.052), (.515, 1.060), (.480, 1.318), (0, 1.342)], [0, .06, .05, 0])); PL = s.ring('M', [(-20.5, .735), (20.5, .735), (21.5, .880), (-21.5, .880)], .02, .05)
    L = join(s.line(('T', (0, 1.542), (.30, 1.532), (.556, 1.490))), edge, s.line(('B', (.596, .665), (.30, .660), (0, .659)))); t = 'tailgate'; panel(s, [sym(L), G_, TB, TB[::-1] * FLIP, PL], paint, t, 'tail', (.08, .05), (.004, 0, 0, 0, 0), depth=(.03, .02, .02, .02, .025), floor={0: .014}, keep=[TL, TL * FLIP]); pane(s, G_, t, .04, ch='tail'); panel(s, [PL], paint, t, 'tail', (.1, .07), 0, off=-.022, hem=False); panel(s, [sym(L)], dash, t, 'tail', (.2, .15), 0, off=-.05, hem=False, flip=True) if 0 else None
    for q in (1, -1): l = TB if q > 0 else TB[::-1] * FLIP; lamp_seat(s, l, t, 'tail', .03, side=1); cover_glass(s, l, t, 'tail', 1, tglass); band(s, rail(s, s.M([(q * a, .952) for a in ((39, 41, 43, 45, 47) if q > 0 else (47, 45, 43, 41, 39))]), -.014), ((-.012, -.004), (-.010, .003), (.010, .003), (.012, -.004)), tail, t, side=1)
    number(s, .808, rear=True, node='plate_r', back=-.010); band(s, s.M([(a, .888) for a in np.linspace(-21, 21, 11)]), ((-.010, 0), (-.008, .012), (.008, .014), (.010, 0)), chrome, t, side=1)
    S = []
    for u in np.linspace(-1, 1, 21): x = u * .565; p = s.T([(abs(x) * .995, 1.505 - .02 * u * u)])[0]; w = 1 - abs(u) ** 6 * .5; e = .17 * w; S.append([Vector((x, p[1] - .012, p[2] + .0025)), Vector((x, p[1] + .04, p[2] + .010)), Vector((x, p[1] + e * .6, p[2] + .002)), Vector((x, p[1] + e, p[2] - .012)), Vector((x, p[1] + e + .002, p[2] - .024)), Vector((x, p[1] + e * .6, p[2] - .035)), Vector((x, p[1] + .05, p[2] - .055))])
    loft(S, paint, t, cap=True, angle=50); box((0, S[10][3].y + .001, S[10][3].z - .004), (.30, .010, .012), tail, t, .003)
    a = Vector(s.M([(0, 1.072)])[0]) + Vector((0, .012, 0)); m = Vector(s.M([(24, 1.108)])[0]) + Vector((0, .016, 0)); cyl(a, .022, .03, 'y', black, t, 12); tube([a, m], lambda k: .009 - .004 * k, black, t, 0, 6); tube([Vector(p) for p in rail(s, s.M([(12, 1.090), (24, 1.108), (36, 1.130)]), .010)], .0055, rubber, t, 0, 5)
    n = 'taillight_'; lamp_seat(s, TL, n, 'tail', .045); cover_glass(s, TL, n, 'tail', mat=tglass, off=.001); ribbon(s, s.M([(D + 3.6, .945), (61, .950), (69, .955)]), .024, tail, n, off=-.014); ribbon(s, s.M([(D + 3.6, .987), (61, .993), (67, .986)]), .008, chrome, n, off=-.016); ribbon(s, s.M([(D + 4.6, .910), (D + 4.6, .86), (D + 4.6, .79)]), .022, amber, n, off=-.016)
    # --- rear bumper, dark lower half
    nb = 'bumper_rear'; arcb = s.S(arc(YR, .32, AR, th, -9)); cut = s.line(('M', (0, .452), (30, .452), (50, .436), (60, .408))); bl = s.line(('S', (1.78, .386), (1.70, .378), (YR + AR * math.cos(math.radians(9)), .32 + AR * math.sin(math.radians(9))))); bt = join(s.line(('B', (0, .655), (.30, .656), (.594, .661))), qb[1:], s.S(arc(YR, .32, AR, th, 9)), bl[::-1], cut[::-1]); lowr = join(cut, bl, s.S(arc(YR, .32, AR, 9, -9)), s.line(('M', (72, .262), (50, .250), (25, .248), (0, .248))))
    RF = s.ring('M', [(43, .490), (57, .492), (56, .520), (43, .520)], .006, .04, 2); panel(s, [sym(bt), RF, RF[::-1] * FLIP], paint, nb, 'tail', (.10, .07), (.004, 0, 0), depth=(.02, .01, .01), floor={0: .012}, keep=[TL, TL * FLIP]); panel(s, [RF], tail, nb, 'tail', (.1, .06), 0, off=-.004, side=2, hem=False); panel(s, [sym(lowr)], black, nb, 'tail', (.10, .06), .003, off=-.003, depth=.02)
    for x in (-.24, -.08, .08, .24): p = s.B([(x, .30)])[0]; box((x, p[1] - .002, .305), (.012, .05, .09), black, nb, .003, seg=1)
    p = s.B([(.48, .30)])[0]; [lathe([(-.10, .030), (.012, .034), (.016, .031), (.010, .027), (-.08, .025)], (.46 + d, p[1] + .004, .285), 'y', chrome, nb, 16) for d in (-.04, .04)]; number(s, .435, node='plate_f', back=.020)
    fin(s, 1.30)
    chassis(s, y1=YR + .5, ex=.36); cabin(s, -.52, .965, (.37, .12, .53), (1.02, .53, 1.24), 1.44, .745, shelf=(1.24, 1.66, .985, 1.16))
    s.piv = dict(door_fl=(.86, dfx, .33), door_fr=(-.86, dfx, .33), door_rl=(.88, .208, .33), door_rr=(-.88, .208, .33), hood=(0, -.92, .94), tailgate=(0, 1.53, 1.41)); return s
def fin(s, y0, mat=None, node='roof'):
    """aerial"""
    p = s.T([(0, y0)])[0]; loft([[(u * w, p[1] + y, s.T([(0, p[1] + y)])[0][2] + h * (1 - abs(u) ** 2.5) - .002) for u in np.linspace(-1, 1, 9)] for y, w, h in ((-.09, .012, .002), (-.05, .026, .018), (0, .031, .040), (.05, .026, .055), (.075, .012, .050), (.080, .004, .010))], mat or paint, node, cap=True, angle=50)

# ---------- 3. small boxy city car ----------
def citycar():
    YF, YR, AR, R = -1.22, 1.20, .318, .28
    plan = C((-1.78, .675), (-1.5, .728), (-1.22, .744), (-.5, .748), (1.2, .748), (1.5, .738), (1.72, .705)); sec = C((.12, -.055), (.20, -.022), (.30, -.008), (.5, -.002), (.7, .0), (.88, -.002), (.98, -.010), (1.05, -.030), (1.14, -.09))
    top = C((-1.8, .845), (-1.68, .892), (-1.5, .930), (-1.2, .968), (-.95, .995), (-.5, 1.02), (.5, 1.035), (1.72, 1.045)); front = C((.12, -1.60), (.19, -1.675), (.28, -1.712), (.42, -1.722), (.50, -1.722), (.515, -1.700), (.66, -1.698), (.80, -1.680), (.88, -1.635), (.96, -1.50)); rear = C((.12, 1.57), (.19, 1.645), (.28, 1.685), (.45, 1.695), (.585, 1.692), (.605, 1.668), (.8, 1.662), (1.05, 1.650), (1.2, 1.64))
    ghs = C((.9, .728), (1.05, .716), (1.2, .690), (1.4, .648), (1.52, .612), (1.65, .56)); roof = C((-.7, 1.50), (-.35, 1.572), (0, 1.602), (.6, 1.612), (1.2, 1.600), (1.6, 1.565))
    def f(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; X = plan(y) + sec(z) - .009 * bell(z - .815, .011) * ss(y, -1.02, -.90) * ss(y, 1.50, 1.38)          # one pressed groove along the side
        for ya in (YF, YR): d = np.hypot(y - ya, z - R); X = X + .017 * ss(d, AR + .062, AR + .045) * ss(z, .12, .24)
        fr = front(z) - y + .13 * np.clip(x / .72, 0, 1.3) ** 3.2; rr_ = y - rear(z) + .085 * np.clip(x / .72, 0, 1.3) ** 4
        t = top(y) - .040 * (x / .7) ** 2.4 + .012 * ss(x, .36, .33) * ss(y, -1.70, -1.55)
        lo = smax(smax(smax(x - X, z - t, .055), fr, .10), rr_, .07); lo = smax(lo, .15 + .04 * ss(np.abs(y), 1.4, 1.7) - z, .04)
        ws = (y + 1.062 - .10 * (x / .65) ** 2) * -.661 + (z - 1.0) * .750 - .008 * bell(y + .75, .3); rw = (y - 1.500 + .05 * (x / .6) ** 3) * .954 + (z - 1.555) * .299
        g = smax(smax(ws, z - roof(y) + .030 * (x / .6) ** 2.4 - .005 * (bell(x - .18, .022) + bell(x - .38, .022)) * ss(y, -.25, -.12) * ss(y, 1.32, 1.2), .08), rw, .07); g = smax(smax(smax(g, x - ghs(z), .065), .85 - z, .02), rr_, .04); return smin(lo, g, .022)
    s = Car(f, YF, YR, R, AR, nose=(0, -1.24, .52), tail=(0, 1.30, .55)); s.wt, s.tr, s.tint, s.wheel, s.sillmat = -.44, .655, [.30, .56, .47], 'car_wheel_cap', black; s.rows, s.char = (.42, .60, .70, .800, .830, .92), lambda y: .815 + 0 * y; dfx = -.800; pa = lambda a, y=YF: (y + AR * math.cos(math.radians(a)), R + AR * math.sin(math.radians(a))); AF, AB = 116, 136
    circ = lambda r, k=28: s.F([(.497 + r * math.cos(a), .706 + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, k, False)]); lamp_ = circ(.112)
    wf = join(s.line(('S', pa(AF), (-1.440, .66), (-1.468, .760), (-1.480, .835))), s.line(('N', (62.5, .846), (58, .852)), step=.03)); hl = [(58, .852), (40, .848), (20, .850), (0, .851)]
    gate = s.line(('T', (.546, 1.30), (.541, 1.435))); p = gate[-1]; edge = join(gate[-1:], s.line(('B', (.546, p[2] - .035), (.566, 1.40), (.582, 1.20), (.590, 1.00), (.592, .80), (.592, .600)), step=.045)); th = math.degrees(math.asin((.585 - R) / AR)); qb = join(edge[-1:], s.line(('S', (1.585, .597), (1.46, .592), pa(th, YR)))); D = s.deg(s.B([(.592, .95)])[0], s.tc)
    TL = s.ring('M', [(D + 3, 1.190), (74, 1.195), (80, 1.150), (81, .860), (76, .800), (D + 3, .795)], [.015, .02, .04, .04, .02, .015], .04, 4)
    seam = [(dfx, 1.000), (-.745, 1.080), (-.41, 1.448), (-.30, 1.490), (-.20, 1.500), (.100, 1.506), (.88, 1.500), (.95, 1.475), (.985, 1.40), (1.000, 1.00), (.990, .76), (.955, .645), (.90, .56), (.840, .45), (.800, .320)]; sr = [0, .03, .08, .05, 0, 0, .0, .04, .04, .05, .05, .05, .05, .04, 0]
    DF = [(dfx, .320), (.100, .320), (.100, 1.506), (-.20, 1.500), (-.30, 1.490), (-.41, 1.448), (-.745, 1.080), (dfx, 1.000)]; DR = [(.106, .320), *seam[::-1][:9], (.106, 1.506)]
    WF = [(-.640, 1.078), (.052, 1.078), (.052, 1.462), (-.19, 1.456), (-.285, 1.444), (-.372, 1.408)]; WR = [(.154, 1.078), (.950, 1.078), (.938, 1.395), (.912, 1.440), (.86, 1.456), (.154, 1.462)]
    Q = s.ring('S', [(1.060, 1.110), (1.375, 1.110), (1.350, 1.405), (1.310, 1.440), (1.045, 1.448)], [.03, .05, .05, .03, .03], .05, 4); flap = s.ring('S', [(1.12, .865), (1.27, .865), (1.27, .985), (1.12, .985)], .02, .03)
    shell(s, [(0, -1.100), (.32, -1.078), (.54, -1.022), (.645, -.980)], [(0, -1.056), (.32, -1.034), (.52, -.992), (.622, -.955)], [(.622, -.955), (.585, -.66), (.550, -.392)], [(.550, -.392), (.30, -.430), (0, -.440)], [(.645, -.980), (.664, -1.07), (.664, -1.25), (.645, -1.40)], hl, wf, [lamp_],
          [(.550, -.392), (.556, -.1), (.556, .7), (.552, 1.1), (.546, 1.30), (.541, 1.435)], join(edge, qb), th, seam, sr,
          [dict(n='f', P=DF, W=WF, h=(-.045, .905), rP=[.02, .02, 0, 0, .05, .08, .03, .02], rW=[.03, .02, .02, 0, .04, .08], hmat=black), dict(n='r', P=DR, W=WR, h=(.850, .905), rP=[.02, .02, .04, .05, .05, .05, .05, .04, .04, 0], rW=[.02, .03, .04, .03, 0, .02], hmat=black)], None, [TL], [flap, Q], [(.541, 1.435), (.30, 1.462), (0, 1.470)], sill=(.170, .235, .315), belt=1.075, AF=AF, wingbase=(-.850, 1.012))
    panel(s, [flap], paint, side=2); window(s, Q, 'body'); jamb(s, (.100, .321), (.106, 1.50))
    for nd, a, b in (('door_f', .055, .0985), ('door_r', .1075, .151)): panel(s, [s.ring('S', [(a, 1.072), (b, 1.072), (b, 1.474), (a, 1.474)], .003, .08, 1)], black, nd, 'side', (.1, .08), 0, off=.0022, depth=.004, side=2)
    for nd, a, b in (('door_f', -.66, .098), ('door_r', .110, .985)): band(s, s.S([(y, 1.066) for y in np.linspace(a, b, 7)]), ((-.007, -.002), (-.006, .005), (0, .007), (.006, .005), (.007, -.002)), black, nd); band(s, s.S([(y, .520) for y in np.linspace(a + (-.125 if a < 0 else .012), b - (.018 if a < 0 else .150), 7)]), ((-.030, -.002), (-.027, .010), (-.018, .013), (.018, .013), (.027, .010), (.030, -.002)), black, nd)
    side_mirror(s, -.610, 1.085, 'door_f', out=.120, w=.165, h=.135, mat=black); wiper(s, (.45, -1.030), None, [(.52, -.990), (.24, -1.025), (-.08, -1.035)]); wiper(s, (-.12, -1.066), None, [(0.0, -1.03), (-.28, -1.005), (-.52, -.955)])
    # --- face: painted panel with two round lamps, black bumper below
    nb = 'bumper_front'; bt = join(s.line(('N', (0, .847), (20, .846), (40, .844), (58, .848))), wf[::-1], s.S(arc(YF, R, AR, AF, AB)), s.line(('S', pa(AB), (-1.54, .505)), ('N', (56, .506), (40, .506), (20, .506), (0, .506)))); bt = tidy(bt); Lg = s.ring('N', [(-17.5, .640), (17.5, .640), (19, .672), (17.5, .775), (-17.5, .775), (-19, .672)], .022)
    panel(s, [sym(bt), Lg, lamp_, lamp_[::-1] * FLIP], paint, 'body', 'nose', (.08, .06), (.004, 0, .003, .003), depth=(.02, .03, .02, .02), floor={0: .014}); grille(s, Lg, 'body', (.662, .690, .718, .746), lambda z: 18.2, .018, 0, ring=black, k=1.4); band(s, rail(s, s.N([(a, .7075) for a in np.linspace(-17.6, 17.6, 13)]), -.006), ((-.0075, -.01), (-.006, .004), (.006, .004), (.0075, -.01)), chrome, side=1)
    low = join(s.line(('N', (0, .502), (20, .502), (40, .502), (56, .502)), ('S', (-1.54, .501), pa(AB))), s.S(arc(YF, R, AR, AB, 187)), s.line(('N', (74, .222), (50, .195), (25, .190), (0, .190)))); low = tidy(low); Lm = s.ring('N', [(-31, .262), (31, .262), (34, .335), (-34, .335)], .025); Ld = s.ring('N', [(44, .300), (60, .310), (61, .395), (44, .395)], .02)
    panel(s, [sym(low), Lm, Ld, Ld[::-1] * FLIP], black, nb, 'nose', (.09, .06), (.004, 0, 0, 0), depth=(.02, .04, .03, .03)); grille(s, Lm, nb, (.282, .300, .318), lambda z: 31 + (z - .262) * 41, .026, 13, (.268, .330), mat=black); lamp_seat(s, Ld, nb, 'nose', .035, gloss); number(s, .425, node='plate_f', back=.010)
    for q in (1, -1): p = s.N([(52, .352)])[0]; g = s.grad(p)[0]; projector(p - g * .022, unit(g + np.array([0, -1.2, 0])), .029, nb, q, n=16)
    n = 'headlight_'; lamp_seat(s, lamp_, n, 'nose', .07); cover_glass(s, lamp_, n, 'nose', off=.006); band(s, lamp_, ((-.012, -.003), (-.009, .008), (-.002, .012), (.007, .010), (.011, -.004)), chrome, n, True, 2)
    for q in (1, -1): p = s.F([(.497, .706)])[0]; g = s.grad(p)[0]; projector(p - g * .040, unit(g + np.array([0, -2.5, 0])), .052, n + ('l' if q > 0 else 'r'), q, n=26)
    l = circ(.086); band(s, rail(s, l, -.022), ((-.008, -.004), (-.004, .004), (.004, .004), (.008, -.004)), lamp, n, True, 2); ribbon(s, s.S([(-1.375, .770), (-1.345, .770), (-1.310, .770)]), .024, amber, 'body', off=.003)
    # --- tailgate, upright lamps, black bumper
    t = 'tailgate'; G_ = sym(s.path('B', [(0, 1.100), (.520, 1.100), (.490, 1.452), (0, 1.470)], [0, .05, .05, 0])); PL = s.ring('B', [(-.250, .720), (.250, .720), (.265, .880), (-.265, .880)], .02, .05); L = join(s.line(('T', (0, 1.470), (.30, 1.462), (.541, 1.435))), edge, s.line(('B', (.592, .600), (.30, .600), (0, .600)))); panel(s, [sym(L), G_, PL], paint, t, 'tail', (.08, .055), (.004, 0, 0), depth=(.03, .02, .025), floor={0: .014}, keep=[TL, TL * FLIP]); pane(s, G_, t, .035, ch='tail'); panel(s, [PL], paint, t, 'tail', (.1, .07), 0, off=-.022, hem=False)
    number(s, .790, rear=True, node='plate_r', back=-.010); band(s, s.B([(x, .892) for x in np.linspace(-.20, .20, 7)]), ((-.013, 0), (-.010, .014), (.010, .017), (.013, 0)), black, t, side=1); a = Vector(s.B([(0, 1.118)])[0]) + Vector((0, .010, 0)); cyl(a, .020, .03, 'y', black, t, 12); W_ = rail(s, s.B([(.10, 1.130), (.24, 1.148), (.38, 1.170)]), .010); tube([a, Vector(W_[1]) + Vector((0, .006, 0))], lambda k: .008 - .003 * k, black, t, 0, 6); tube([Vector(p) for p in W_], .0055, rubber, t, 0, 5)
    S = []
    for u in np.linspace(-1, 1, 17): x = u * .530; p = s.T([(x, 1.435)])[0]; w = 1 - abs(u) ** 6 * .5; e = .115 * w; S.append([Vector((x, p[1], p[2] + .002)), Vector((x, p[1] + e * .6, p[2] - .002)), Vector((x, p[1] + e, p[2] - .012)), Vector((x, p[1] + e, p[2] - .024)), Vector((x, p[1] + e * .5, p[2] - .034))])
    loft(S, paint, t, cap=True, angle=50); box((0, S[8][2].y + .001, S[8][2].z - .006), (.24, .008, .010), tail, t, .003)
    n = 'taillight_'; lamp_seat(s, TL, n, 'tail', .04); cover_glass(s, TL, n, 'tail', mat=tglass, off=.003); m = (D + 3 + 80.5) / 2
    for z, h, mt in ((1.115, .085, tail), (1.000, .085, amber), (.905, .045, lamp), (.845, .045, tail)): ribbon(s, s.M([(a, z) for a in np.linspace(D + 5.5, 77.5, 5)]), h, mt, n, off=-.013)
    nb = 'bumper_rear'; bt = tidy(join(s.line(('B', (0, .596), (.30, .596), (.592, .596))), qb[1:] - np.array([0, 0, .004]), s.S(arc(YR, R, AR, th - 1, -7)), s.line(('M', (80, .225), (55, .200), (25, .196), (0, .196))))); RF = s.ring('M', [(50, .470), (66, .470), (66, .505), (50, .505)], .006, .04, 2)
    panel(s, [sym(bt), RF, RF[::-1] * FLIP], black, nb, 'tail', (.09, .06), (.004, 0, 0), depth=(.02, .01, .01)); panel(s, [RF], tail, nb, 'tail', (.1, .06), 0, off=-.004, side=2, hem=False); p = s.B([(.42, .24)])[0]; lathe([(-.14, .020), (.012, .023), (.015, .020), (.008, .017), (-.12, .016)], (.42, p[1] - .02, .185), 'y', iron, nb, 14)
    p = s.T([(0, 1.25)])[0]; cyl(Vector(p) + Vector((0, 0, .008)), .020, .022, 'z', black, 'roof', 12, .006); tube([Vector(p) + Vector((0, 0, .012)), Vector(p) + Vector((0, .13, .24))], lambda k: .005 - .003 * k, rubber, 'roof', 0, 6)
    chassis(s, w=.62, z=.17, y1=YR + .20, y0=YF - .30, xw=(.48, .67), ex=.22, lift=.06); cabin(s, -.615, 1.020, (.325, .10, .60), (.90, .58, 1.10), 1.58, .655, wheel=(.325, -.56, .955), floor_=.235, shelf=(1.13, 1.52, 1.02, 1.06))
    s.piv = dict(door_fl=(.72, dfx, .32), door_fr=(-.72, dfx, .32), door_rl=(.73, .106, .32), door_rr=(-.73, .106, .32), hood=(0, -1.04, .98), tailgate=(0, 1.455, 1.56)); return s

# ---------- 4. two-door coupe ----------
def coupe():
    YF, YR, AR, R = -1.36, 1.26, .380, .335
    plan = C((-2.3, .66), (-2.0, .795), (-1.7, .882), (-1.36, .920), (-.9, .905), (-.3, .884), (.3, .892), (.85, .922), (1.26, .938), (1.6, .922), (1.9, .868), (2.2, .78)); sec = C((.10, -.090), (.17, -.045), (.26, -.018), (.38, -.014), (.52, -.008), (.64, .0), (.72, -.003), (.80, -.022), (.87, -.060), (.96, -.13)); char = C((-1.9, .585), (-1.0, .612), (0, .662), (.9, .722), (1.9, .770))
    top = C((-2.3, .590), (-2.15, .632), (-1.9, .682), (-1.6, .726), (-1.36, .756), (-1.0, .792), (-.6, .822), (0, .842), (.6, .862), (1.1, .888), (1.4, .898), (1.75, .898), (1.98, .910), (2.12, .932), (2.25, .945)); front = C((.10, -2.05), (.16, -2.155), (.24, -2.200), (.36, -2.215), (.47, -2.200), (.55, -2.150), (.62, -2.05), (.74, -1.83)); rear = C((.10, 1.90), (.18, 2.01), (.30, 2.080), (.48, 2.105), (.62, 2.095), (.75, 2.100), (.85, 2.135), (.92, 2.165), (1.0, 2.17))
    ghs = C((.76, .795), (.86, .762), (.95, .722), (1.05, .668), (1.15, .604), (1.25, .53)); ghp = C((-1., 1.0), (.2, 1.0), (.8, .955), (1.3, .850), (1.8, .720), (2.2, .62)); roof = C((-.5, 1.14), (-.08, 1.232), (.22, 1.262), (.52, 1.256), (.9, 1.200), (1.3, 1.090), (1.65, .975), (2.0, .85))
    def f(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; X = plan(y) + sec(z); zc = char(y); X = X + .012 * ss(z, zc + .008, zc - .008) * ss(np.abs(y - .1), 1.9, 1.3) - .030 * bell(z - .475 - .06 * y, .095) * ss(y, -.95, -.55) * ss(y, .98, .65)
        for ya in (YF, YR): d = np.hypot(y - ya, z - R); X = X + .022 * bell(d - AR - .005, .085) * ss(z, .14, .28)
        fr = front(z) - y + .36 * np.clip(x / .88, 0, 1.3) ** 2.4 - .016 * ss(z, .222, .200) + .014 * bell(z - .455, .035) * ss(x, .80, .60); rr_ = y - rear(z) + .24 * np.clip(x / .88, 0, 1.3) ** 2.8
        t = top(y) - .040 * (x / .8) ** 2.4 + .050 * bell(x - .73, .15) * bell(y - YF - .05, .50) + .050 * bell(x - .74, .16) * bell(y - YR, .50) + .012 * ss(x, .30 + .12 * ss(y, -2.1, -.8), .275 + .12 * ss(y, -2.1, -.8)) * ss(y, -2.12, -1.8) * ss(y, -.5, -.8)
        lo = smax(smax(smax(x - X, z - t, .070), fr, .08), rr_, .045); lo = smax(lo, .145 + .06 * ss(np.abs(y), 1.7, 2.2) - z, .04)
        ws = (y + .800 - .20 * (x / .7) ** 2) * -.465 + (z - .830) * .885 - .012 * bell(y + .40, .35)
        g = smax(ws, z - roof(y) + .052 * (x / .55) ** 2.2, .10); g = smax(smax(smax(g, x - ghs(z) * ghp(y), .075), .72 - z, .02), rr_, .03); return smin(lo, g, .035)
    s = Car(f, YF, YR, R, AR, nose=(0, -1.38, .42), tail=(0, 1.36, .55)); s.ax = .25; s.sided = (.055, .030); s.wt, s.tr, s.tint, s.wheel, s.sillmat = -.055, .795, [.70, .42, .015], 'car_wheel_alloy', black; s.rows, s.char = (.34, .42, .50, .57), char; dfx = -.660; pa = lambda a, y=YF: (y + AR * math.cos(math.radians(a)), R + AR * math.sin(math.radians(a))); AF = 126
    lamp_ = join(s.line(('N', (34, .556), (42, .588), (52, .624), (62, .652), (70, .672))), s.line(('N', (70, .672), (71, .656), (62, .612), (50, .566), (40, .540), (35, .536))), s.line(('N', (35, .536), (33.2, .543), (34, .556)), step=.03))
    wf = join(s.line(('S', pa(AF), (-1.660, .635)), step=.03), s.line(('N', (71.5, .655), (70, .676)), step=.03), s.line(('N', (70, .676), (62, .656), (50, .621)))); wf = tidy(wf); hl = [(50, .621), (42, .592), (33.6, .560), (20, .562), (0, .565)]
    p = s.T([(.470, 1.500)])[0]; lid = s.line(('T', (.472, 1.525), (.545, 1.64), (.592, 1.80), (.598, 1.94), (.590, 2.050))); D = s.deg(lid[-1], s.tc); th = math.degrees(math.asin((.655 - R) / AR)); zb = .815
    v = s.line(('M', (D + .2, lid[-1][2] - .045), (D + .6, .850), (D + .8, zb)), step=.02); bs = join(lid[-1:], s.near(np.array([lid[-1] + (v[0] - lid[-1]) * k for k in (.2, .4, .6, .8)])), v); qb = join(bs[-1:], s.line(('M', (D + .8, zb), (52, .806), (62, .785))), s.line(('S', (1.80, .745), (1.60, .690), pa(th, YR)))[0:])
    rw = s.line(('T', (.478, .630), (.468, .95), (.460, 1.25), (.470, 1.500))); path = join(rw, s.line(('T', (.470, 1.500), (.472, 1.525)), step=.02), lid, bs, qb)
    seam = [(dfx, .795), (-.545, .872), (0., 1.132), (.12, 1.164), (.25, 1.172), (.40, 1.160), (.600, 1.112), (.628, .90), (.642, .70), (.622, .45), (.590, .290)]; sr = [0, .03, .08, .05, 0, .05, .03, .04, .06, .06, 0]; DF = [(dfx, .290), *seam[::-1]]
    WF = [(-.435, .884), (.566, .902), (.548, 1.076), (.39, 1.116), (.25, 1.128), (.13, 1.120), (.028, 1.092)]; Q = s.ring('S', [(.664, .904), (1.060, .930), (.985, .972), (.800, 1.034), (.652, 1.068)], [.02, .025, .03, .04, .02], .04, 3); flap = s.ring('S', [(1.21 + .07 * math.cos(a), .800 + .058 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, False)], 0, .05)
    lv = [s.line(('T', (x * .80, -2.0), (x * 1.0, -1.5), (x * 1.32, -.85))) for x in (.315, -.315, .335, -.335)]
    shell(s, [(0, -.832), (.32, -.798), (.55, -.698), (.682, -.606)], [(0, -.788), (.32, -.754), (.54, -.664), (.660, -.590)], [(.660, -.590), (.588, -.26), (.508, .005)], [(.508, .005), (.27, -.042), (0, -.055)], [(.682, -.606), (.702, -.72), (.706, -1.0), (.694, -1.3), (.668, -1.6)], hl, wf, [lamp_],
          [(.508, .005), (.514, .20), (.502, .45), (.478, .630)], path, th, seam, sr, [dict(n='f', P=DF, W=WF, h=(.480, .800), rP=[.02, .0, .06, .06, .04, .03, .05, 0, .05, .08, .03, .02], rW=[.03, .03, .04, .05, 0, .04, .07])], char, [], [flap, Q], [(.478, .630), (.25, .668), (0, .678)], sill=(.155, .215, .285), belt=.885, AF=AF, wingbase=(-.712, .812), hoodlines=lv)
    panel(s, [flap], paint, side=2); window(s, Q, 'body', gloss); jamb(s, (.590, .291), (.605, 1.09))
    pane(s, sym(join(s.line(('T', (0, .678), (.25, .668), (.478, .630))), rw, s.line(('T', (.470, 1.500), (.25, 1.572), (0, 1.590))))), 'glass_rear', .04)
    band(s, s.S([(y, .872 + .018 * (y + .55)) for y in np.linspace(-.500, .600, 11)]), ((-.007, -.002), (-.006, .005), (0, .008), (.006, .005), (.007, -.002)), gloss, 'door_f'); panel(s, [s.ring('S', [(-.560, .882), (-.450, .884), (-.330, .944), (-.345, .962)], .008, .05, 2)], gloss, 'door_f', 'side', (.1, .06), 0, off=.004, depth=.006, side=2)
    side_mirror(s, -.420, .905, 'door_f', out=.165, w=.195, h=.098, low=gloss); wiper(s, (.48, -.728), None, [(.56, -.660), (.28, -.745), (-.04, -.765)]); wiper(s, (-.10, -.800), None, [(0.0, -.760), (-.28, -.735), (-.54, -.645)])
    # gills behind the front wheels, vents in the bonnet
    for i in range(3): y = -.905 + .052 * i; panel(s, [s.ring('S', [(y, .455 + .008 * i), (y + .020, .455 + .008 * i), (y + .052, .580 + .008 * i), (y + .030, .580 + .008 * i)], .006, .05, 2)], gloss, 'body', 'side', (.03, .03), 0, off=.006, depth=.010, side=2)
    for q in (1, -1):
        L = s.ring('T', [(.355, -1.520), (.420, -1.500), (.480, -1.240), (.410, -1.250)], .015, .05, 3); L = L if q > 0 else L * FLIP; panel(s, [L], gloss, 'hood', 'body', (.04, .03), 0, off=.0025, depth=.005)
        for i in range(5): a, b = s.T([(.368 + .012 * i, -1.485 + .052 * i), (.420 + .012 * i, -1.475 + .052 * i)]) * np.array([q, 1, 1]); band(s, spline([a, (a + b) / 2 + (0, 0, .001), b], .03), ((-.012, .003), (-.004, .011), (.006, .004)), paint, 'hood', side=1)
    # --- front bumper: wide low mouth, tall side intakes, splitter
    nb = 'bumper_front'; bt = tidy(join(s.line(('N', (0, .561), (20, .558), (33.3, .555))), s.line(('N', (33.3, .555), (32.4, .543), (34.8, .532)), step=.03), s.line(('N', (34.8, .532), (40, .536), (50, .562), (62, .608), (71.5, .653))), s.line(('S', (-1.660, .635), pa(AF)), step=.03), s.S(arc(YF, R, AR, AF, 198)), s.line(('N', (70, .216), (50, .198), (25, .194), (0, .194)))))
    Lm = s.ring('N', [(-28, .218), (28, .218), (33.5, .275), (29, .388), (-29, .388), (-33.5, .275)], .030); Ld = s.ring('N', [(40, .232), (55, .246), (60, .400), (54.5, .425), (43.5, .340)], .03); panel(s, [sym(bt), Lm, Ld, Ld[::-1] * FLIP], paint, nb, 'nose', (.08, .055), (.004, 0, 0, 0), depth=(.02, .02, .03, .03), floor={0: .014}, keep=[lamp_, lamp_ * FLIP])
    w = lambda z: 28 + 5.5 * (z - .218) / .057 if z < .275 else 33.5 - 4.5 * (z - .275) / .113; grille(s, Lm, nb, (.240, .264, .288, .312, .336, .360, .380), w, .036, 21, (.225, .385), k=.8); band(s, Lm, ((-.004, -.004), (-.003, .003), (.004, .004), (.009, -.012)), gloss, nb, True, 1); lamp_seat(s, Ld, nb, 'nose', .055, black)
    for z in (.285, .325, .365): band(s, rail(s, s.N([(a, z + .0012 * (a - 48)) for a in np.linspace(43 if z < .36 else 47, 57.5, 5)]), -.030), ((-.004, -.01), (-.003, .006), (.004, .006), (.005, -.01)), gloss, nb)
    C_ = s.N([(a, .200) for a in np.linspace(-66, 66, 29)]); S = []
    for v, a in zip(C_, np.linspace(-66, 66, 29)): d = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a)), 0]); e = .040 * (1 - .4 * (abs(a) / 66) ** 4); S.append([Vector(v - d * .06 + (0, 0, -.004)), Vector(v + d * e * .8 + (0, 0, -.012)), Vector(v + d * e + (0, 0, -.020)), Vector(v + d * e * .8 + (0, 0, -.028)), Vector(v - d * .06 + (0, 0, -.030))])
    loft(S, black, nb, cap=True, angle=50); number(s, .455, node='plate_f', back=.010)
    n = 'headlight_'; lamp_seat(s, lamp_, n, 'nose', .06); cover_glass(s, lamp_, n, 'nose')
    ribbon(s, s.N([(36.5, .543), (42, .548), (51, .577), (61, .618), (69, .658)]), .009, lamp, n, off=-.012); ribbon(s, s.N([(56, .632), (62, .648), (68, .664)]), .008, amber, n, off=-.014)
    for q in (1, -1):
        for a, z, r in ((42.5, .567, .017), (49, .590, .018), (55.5, .614, .017)): p = s.N([(a, z)])[0]; g = s.grad(p)[0]; projector(p - g * .026, unit(g + np.array([0, -1.6, 0])), r, n + ('l' if q > 0 else 'r'), q, n=16)
    # --- boot lid and tail: black band with four round lamps
    t = 'trunk'; L = join(s.line(('T', (0, 1.615), (.25, 1.597), (.472, 1.525))), lid, bs, s.line(('M', (D + .8, zb), (20, zb + .004), (0, zb + .005)))); panel(s, [sym(L)], paint, t, 'tail', (.055, .026), depth=.025, floor={0: .014}); band_between(s, s.line(('T', (0, 1.615), (.25, 1.597), (.472, 1.525))), s.line(('T', (0, 1.590), (.25, 1.572), (.470, 1.500))), black)
    band(s, rail(s, s.M([(a, .872) for a in np.linspace(-15, 15, 9)]), 0), ((-.005, -.002), (-.004, .003), (.004, .003), (.005, -.002)), tail, t, side=1)
    nb = 'bumper_rear'; bt = tidy(join(s.line(('M', (0, zb), (20, zb - .001), (D + .8, zb - .005))), qb[1:] - np.array([0, 0, .002]), s.S(arc(YR, R, AR, th - .5, -14)), s.line(('M', (74, .222), (50, .204), (25, .200), (0, .200))))); BD = s.ring('M', [(-62, .660), (62, .660), (60, .762), (45, .783), (-45, .783), (-60, .762)], .025, .05); PL = s.ring('M', [(-18.5, .480), (18.5, .480), (19, .625), (-19, .625)], .02, .05); DI = s.ring('M', [(-50, .208), (50, .208), (42, .400), (-42, .400)], .03, .06)
    panel(s, [sym(bt), BD, PL, DI], paint, nb, 'tail', (.09, .06), (.004, 0, 0, 0), depth=(.02, .022, .025, .035), floor={0: .014}); panel(s, [BD], gloss, nb, 'tail', (.09, .05), 0, off=-.018, hem=False); panel(s, [PL], paint, nb, 'tail', (.1, .07), 0, off=-.022, hem=False); panel(s, [DI], black, nb, 'tail', (.1, .06), 0, off=-.022, hem=False); number(s, .553, rear=True, node='plate_r', back=-.010); n = 'taillight_'
    for q in (1, -1):
        for a, r in ((33.5, .046), (49, .046)):
            p = s.M([(a, .721)])[0]; g = s.grad(p)[0]; ax = unit(g + np.array([0, .6, 0])); nd = n + ('l' if q > 0 else 'r'); projector(p - g * .016, ax, r, nd, q, n=24, lens=tail); projector(p - g * .001, ax, r * .36, nd, q, n=14, lens=amber if a < 40 else lamp)
        for d in (0, .105): p = s.B([(.36 + d, .30)])[0]; lathe([(-.12, .044), (.014, .047), (.020, .044), (.014, .039), (-.09, .036)], (q * (.36 + d), p[1] - .002, .290), 'y', chrome, nb, 20)
    for x in (-.24, -.12, 0, .12, .24): p = s.B([(x, .30)])[0]; box((x, p[1] - .010, .285), (.010, .07, .15), black, nb, .003, seg=1)
    RF = s.ring('M', [(56, .470), (68, .490), (67, .520), (56, .500)], .006, .04, 2); panel(s, [RF], tail, nb, 'tail', (.1, .06), 0, off=.002, depth=.004, side=2)
    fin(s, .52, gloss); chassis(s, w=.76, z=.150, y0=YF - .62, y1=YR + .62, xw=(.56, .82), ex=.50, lift=.03); cabin(s, -.300, .838, (.37, .440, .400), (1.03, .435, 1.02), 1.215, .700, floor_=.205, heads=0, shelf=(1.24, 1.50, .845, .86))
    s.piv = dict(door_fl=(.87, dfx, .29), door_fr=(-.87, dfx, .29), hood=(0, -.77, .81), trunk=(0, 1.58, .97)); return s

# ---------- 5. nineties saloon ----------
def sedan90():
    YF, YR, AR, R = -1.32, 1.25, .335, .30
    plan = C((-2.3, .785), (-1.9, .826), (-1.32, .845), (0, .850), (1.25, .847), (1.9, .826), (2.3, .785)); sec = C((.13, -.055), (.22, -.024), (.34, -.009), (.52, -.003), (.68, .0), (.80, -.003), (.87, -.014), (.93, -.042), (1.0, -.10)); char = lambda y: .735 + .012 * y
    top = C((-2.3, .792), (-2.1, .812), (-1.6, .850), (-1.1, .882), (-.8, .893), (.5, .905), (1.4, .925), (1.9, .937), (2.25, .935)); front = C((.13, -2.09), (.20, -2.170), (.28, -2.200), (.42, -2.206), (.495, -2.198), (.512, -2.140), (.64, -2.132), (.745, -2.112), (.80, -2.07), (.90, -1.95)); rear = C((.13, 2.07), (.20, 2.150), (.28, 2.182), (.42, 2.190), (.495, 2.180), (.512, 2.125), (.70, 2.118), (.86, 2.105), (.94, 2.095))
    ghs = C((.85, .818), (.93, .796), (1.05, .748), (1.20, .684), (1.32, .628), (1.42, .575)); ghp = C((-1., 1.0), (.4, 1.0), (1.0, .985), (1.6, .945)); roof = C((-.7, 1.300), (-.3, 1.366), (.1, 1.393), (.5, 1.394), (.9, 1.374), (1.2, 1.33))
    def f(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; zc = char(y); X = plan(y) + sec(z) + .009 * ss(z, zc + .006, zc - .006)
        for ya in (YF, YR): d = np.hypot(y - ya, z - R); X = X + .013 * ss(d, AR + .050, AR + .030) * ss(z, .14, .26)
        fr = front(z) - y + .115 * np.clip(x / .8, 0, 1.3) ** 3; rr_ = y - rear(z) + .075 * np.clip(x / .8, 0, 1.3) ** 3.5
        t = top(y) - .028 * (x / .75) ** 2.6 + .010 * ss(x, .40, .375) * ss(y, -2.08, -1.92) * ss(y, -.78, -.95) - .007 * ss(x, .50, .47) * ss(y, 1.52, 1.62) * ss(y, 2.02, 1.92)
        lo = smax(smax(smax(x - X, z - t, .038), fr, .055), rr_, .045); lo = smax(lo, .150 + .03 * ss(np.abs(y), 1.8, 2.2) - z, .04)
        ws = (y + .930 - .105 * (x / .65) ** 2) * -.568 + (z - .905) * .823 - .008 * bell(y + .6, .3); rw = (y - .930 + .070 * (x / .6) ** 2) * .652 + (z - 1.358) * .758
        g = smax(smax(ws, z - roof(y) + .036 * (x / .6) ** 2.6, .055), rw, .07); g = smax(smax(g, x - ghs(z) * ghp(y), .050), .78 - z, .02); return smin(lo, g, .016)
    s = Car(f, YF, YR, R, AR, nose=(0, -1.34, .45), tail=(0, 1.35, .55)); s.wt, s.tr, s.tint, s.wheel, s.sillmat = -.290, .745, [.040, .115, .080], 'car_wheel_cap', paint; s.sided = (.060, .030); s.rows, s.char = (.40, .50, .60, .82), char; dfx = -.740; pa = lambda a, y=YF: (y + AR * math.cos(math.radians(a)), R + AR * math.sin(math.radians(a))); th = math.degrees(math.asin(.216 / AR)); AF = 180 - th; zb = .516
    wf = tidy(join(s.line(('S', pa(AF), (-1.65, zb), (-1.700, zb + .002))), s.line(('N', (65.5, .535), (65.5, .65), (65, .762)), step=.04), s.line(('N', (65, .765), (55, .776), (46, .779))))); hl = [(46, .779), (30, .780), (15, .780), (0, .780)]
    lamp_ = s.ring('N', [(24.6, .570), (41.3, .570), (41.6, .742), (24.4, .742)], .010, .05, 2); turn_ = s.ring('N', [(42.7, .570), (63.6, .574), (63.4, .728), (56, .740), (42.9, .742)], [.008, .012, .012, 0, .008], .05, 2); Lg = s.ring('N', [(-22.8, .578), (22.8, .578), (23, .742), (-23, .742)], .012)
    lid = s.line(('T', (.628, 1.402), (.655, 1.55), (.662, 1.80), (.658, 1.95), (.655, 2.022))); D = s.deg(lid[-1], s.tc); v = s.line(('M', (D + .2, .885), (D + .4, .78), (D + .5, .65), (D + .5, zb + .004)), step=.05); bs = join(lid[-1:], s.near(np.array([lid[-1] + (v[0] - lid[-1]) * k for k in (.25, .5, .75)])), v); qb = join(bs[-1:], s.line(('M', (D + .5, zb + .004), (62, zb + .003))), s.line(('S', (1.62, zb + .001), pa(th, YR))))
    rw_ = s.line(('T', (.545, .915), (.588, 1.15), (.626, 1.375))); path = join(rw_, s.line(('T', (.626, 1.375), (.628, 1.402)), step=.02), lid, bs, qb); TL = s.ring('M', [(D + 2, .572), (67, .572), (67, .790), (62, .800), (D + 2, .802)], [.008, .02, .02, 0, .008], .05, 2)
    seam = [(dfx, .858), (-.668, .922), (-.205, 1.276), (-.12, 1.300), (0, 1.308), (.170, 1.309), (.74, 1.300), (.850, 1.268), (1.078, .945), (1.072, .80), (1.030, .665), (.955, .565), (.900, .44), (.868, .300)]; sr = [0, .03, .06, .04, 0, 0, .05, .05, .03, .04, .06, .05, .04, 0]
    DF = [(dfx, .300), (.170, .300), (.170, 1.309), (0, 1.308), (-.12, 1.300), (-.205, 1.276), (-.668, .922), (dfx, .858)]; DR = [(.176, .300), *seam[::-1][:8], (.176, 1.309)]
    WF = [(-.565, .926), (.128, .930), (.128, 1.264), (0, 1.264), (-.10, 1.258), (-.172, 1.236)]; WR = [(.216, .930), (1.010, .936), (.820, 1.212), (.785, 1.240), (.73, 1.254), (.216, 1.264)]
    flap = s.ring('S', [(1.46, .775), (1.60, .775), (1.60, .895), (1.46, .895)], .015, .03)
    shell(s, [(0, -.948), (.35, -.925), (.56, -.880), (.684, -.828)], [(0, -.905), (.35, -.880), (.55, -.842), (.664, -.804)], [(.664, -.804), (.614, -.50), (.565, -.238)], [(.565, -.238), (.30, -.278), (0, -.290)], [(.684, -.828), (.700, -.95), (.706, -1.3), (.704, -1.7), (.700, -1.9)], hl, wf, [lamp_, turn_],
          [(.565, -.238), (.570, 0), (.567, .5), (.558, .80), (.545, .915)], path, th, seam, sr,
          [dict(n='f', P=DF, W=WF, h=(.055, .800), rP=[.02, .02, 0, 0, .04, .06, .03, .02], rW=[.02, .015, .015, 0, .03, .05], hmat=chrome), dict(n='r', P=DR, W=WR, h=(.930, .808), rP=[.02, .02, .04, .05, .06, .04, .03, .05, .05, 0], rW=[.015, .02, .03, .04, 0, .015], hmat=chrome)], char, [TL], [flap], [(.545, .915), (.30, .953), (0, .963)], sill=(.175, .235, .295), belt=.925, AF=AF, wingbase=(-.785, .872))
    panel(s, [flap], paint, side=2); jamb(s, (.170, .301), (.176, 1.30)); pane(s, sym(join(s.line(('T', (0, .963), (.30, .953), (.545, .915))), rw_, s.line(('T', (.626, 1.375), (.35, 1.424), (0, 1.438))))), 'glass_rear', .035)
    for w_ in (sym(join(s.line(('T', (0, .963), (.30, .953), (.545, .915))), rw_, s.line(('T', (.626, 1.375), (.35, 1.424), (0, 1.438))))), sym(join(s.line(('T', (0, -.905), (.35, -.880), (.55, -.842), (.664, -.804))), s.line(('T', (.664, -.804), (.614, -.50), (.565, -.238))), s.line(('T', (.565, -.238), (.30, -.278), (0, -.290)))))): band(s, turn(s, clean(w_), 1), ((-.004, -.003), (-.002, .005), (.006, .006), (.012, .001)), chrome, 'body', True, 1)
    for nd, a, b in (('door_f', .131, .1675), ('door_r', .1785, .213)): panel(s, [s.ring('S', [(a, .924), (b, .924), (b, 1.278), (a, 1.278)], .003, .08, 1)], black, nd, 'side', (.1, .08), 0, off=.0022, depth=.004, side=2)
    band(s, s.S([(.745, z) for z in (.932, 1.04, 1.15, 1.25)]), ((-.012, -.008), (-.011, .002), (.011, .002), (.012, -.008)), black, 'door_r')          # post of the quarter light
    for nd, W_ in (('door_f', WF), ('door_r', WR)): L = turn(s, clean(s.ring('S', W_, .03, .06, 3)), 1); band(s, L, ((-.016, -.002), (-.014, .004), (-.008, .005), (-.006, .0)), chrome, nd, True, 2)
    for nd, a, b in (('door_f', dfx + .012, .160), ('door_r', .186, .905)): band(s, s.S([(y, .485) for y in np.linspace(a, b, 7)]), ((-.024, -.002), (-.021, .010), (-.013, .013), (.013, .013), (.021, .010), (.024, -.002)), black, nd); band(s, s.S([(y, .497) for y in np.linspace(a + .004, b - .004, 7)]), ((-.005, .011), (-.003, .0155), (.003, .0155), (.005, .011)), chrome, nd)
    for a, b in ((-.950, dfx - .016), (1.03, 1.03)):
        if b > a: band(s, s.S([(y, .485) for y in np.linspace(a + .0, b, 4)]), ((-.024, -.002), (-.021, .010), (-.013, .013), (.013, .013), (.021, .010), (.024, -.002)), black, 'body')
    side_mirror(s, -.535, .950, 'door_f', out=.130, w=.185, h=.105, low=black, blink=False); wiper(s, (.48, -.878), None, [(.57, -.835), (.28, -.875), (-.04, -.888)]); wiper(s, (-.10, -.918), None, [(0.0, -.882), (-.28, -.865), (-.55, -.810)])
    # rain gutters
    for q in (1, -1): f_ = np.array([q, 1, 1]); tube([Vector(p * f_) + Vector((0, 0, .003)) for p in rail(s, s.line(('T', (.580, -.30), (.584, 0), (.581, .5), (.572, .80), (.565, .93)), step=.12), .002)], .0055, chrome, 'body', 0, 5)
    # --- face: chrome framed grille between square lamps, amber corners
    bt = tidy(join(s.line(('N', (0, .776), (15, .776), (30, .776), (46, .775), (55, .772), (65, .762))), s.line(('N', (65.2, .758), (65.2, .65), (65.2, .535)), step=.04), s.line(('N', (65, zb + .006), (45, zb + .006), (20, zb + .006), (0, zb + .006))))); panel(s, [sym(bt), Lg, lamp_, lamp_[::-1] * FLIP, turn_, turn_[::-1] * FLIP], paint, 'body', 'nose', (.08, .06), (.004, 0, .003, .003, .003, .003), depth=(.02, .02, .02, .02, .02, .02), floor={0: .012})
    grille(s, Lg, 'body', (.600, .622, .644, .666, .688, .710, .730), lambda z: 22.6, .014, 17, (.580, .740), mat=black, k=.55); band(s, Lg, ((-.006, -.003), (-.005, .008), (.004, .011), (.013, .008), (.014, -.010)), chrome, 'body', True, 1); [band(s, rail(s, s.N([(a, z) for a in np.linspace(-22.2, 22.2, 15)]), -.004), ((-.004, -.01), (-.003, .004), (.003, .004), (.004, -.01)), chrome, side=1) for z in (.633, .688)]
    n = 'headlight_'; lamp_seat(s, lamp_, n, 'nose', .07, chrome); cover_glass(s, lamp_, n, 'nose', off=.002); band(s, lamp_, ((-.004, -.003), (-.003, .004), (.003, .005), (.007, -.004)), chrome, n, True, 2); lamp_seat(s, turn_, n, 'nose', .030, chrome); cover_glass(s, turn_, n, 'nose', off=.002); [ribbon(s, s.N([(a, z) for a in np.linspace(44.5, 61, 6)]), .052, amber, n, off=-.018) for z in (.622, .690)]
    for q in (1, -1):
        for a, r in ((29.0, .058), (37.2, .058)): p = s.N([(a, .656)])[0]; g = s.grad(p)[0]; projector(p - g * .034, unit(g + np.array([0, -2.5, 0])), r, n + ('l' if q > 0 else 'r'), q, n=24)
    # --- bumpers with a black rubbing strip and a thin bright line
    nb = 'bumper_front'; low = tidy(join(s.line(('N', (0, zb), (20, zb), (45, zb), (65, zb))), s.line(('S', (-1.65, zb - .002), pa(AF))), s.S(arc(YF, R, AR, AF, 187)), s.line(('N', (74, .222), (50, .198), (25, .194), (0, .194))))); Lm = s.ring('N', [(-26, .238), (26, .238), (26, .312), (-26, .312)], .014); Ld = s.ring('N', [(34, .242), (48, .246), (48, .308), (34, .308)], .012)
    panel(s, [sym(low), Lm, Ld, Ld[::-1] * FLIP], paint, nb, 'nose', (.09, .055), (.004, 0, 0, 0), depth=(.05, .04, .02, .02)); grille(s, Lm, nb, (.256, .275, .294), lambda z: 25.8, .026, 11, (.242, .308), mat=black); lamp_seat(s, Ld, nb, 'nose', .028, chrome); cover_glass(s, Ld, nb, 'nose', mat=cover); [projector(s.N([(41, .276)])[0] + np.array([0, .018, 0]), (0, -1, 0), .024, nb, q, n=14) for q in (1, -1)] if 0 else None
    P_ = ((-.030, -.002), (-.026, .014), (-.016, .018), (.016, .018), (.026, .014), (.030, -.002)); Q_ = ((-.005, .015), (-.003, .021), (.003, .021), (.005, .015))
    fl = join(s.line(('N', (0, .405), (20, .405), (45, .405), (60, .405))), s.line(('S', (-1.75, .405), (-1.668, .405)))); fl = np.concatenate([(fl[::-1] * FLIP)[:-1], fl]); band(s, fl, P_, black, nb, side=1); band(s, rail(s, fl, 0) + np.array([0, 0, .012]), Q_, chrome, nb, side=1); number(s, .400, node='plate_f', back=.030)
    nb = 'bumper_rear'; low = tidy(join(s.line(('M', (0, zb), (20, zb), (45, zb), (62, zb))), s.line(('S', (1.62, zb - .002), pa(th, YR))), s.S(arc(YR, R, AR, th, -7)), s.line(('M', (74, .222), (50, .202), (25, .198), (0, .198))))); panel(s, [sym(low)], paint, nb, 'tail', (.09, .055), .004, depth=.05)
    rl = join(s.line(('M', (0, .405), (20, .405), (45, .405), (60, .405))), s.line(('S', (1.70, .405), (1.598, .405)))); rl = np.concatenate([(rl[::-1] * FLIP)[:-1], rl]); band(s, rl, P_, black, nb, side=1); band(s, rail(s, rl, 0) + np.array([0, 0, .012]), Q_, chrome, nb, side=1)
    p = s.B([(.45, .23)])[0]; lathe([(-.16, .019), (.020, .022), (.024, .020), (.014, .016), (-.12, .015)], (.45, p[1] - .012, .185), 'y', chrome, nb, 14)
    # --- boot lid: plate well between two red wings
    t = 'trunk'; L = join(s.line(('T', (0, 1.466), (.35, 1.452), (.628, 1.402))), lid, bs, s.line(('M', (D + .5, zb + .004), (20, zb + .004), (0, zb + .004)))); w_ = D - 1.4; TB = s.ring('M', [(19.5, .572), (w_, .572), (w_, .802), (19.5, .802)], .008, .06, 2); PL = s.ring('M', [(-17.5, .572), (17.5, .572), (17.5, .802), (-17.5, .802)], .010, .06, 2); panel(s, [sym(L), TB, TB[::-1] * FLIP, PL], paint, t, 'tail', (.07, .04), (.004, 0, 0, 0), depth=(.025, .012, .012, .025), floor={0: .012}, keep=[TL, TL * FLIP])
    band_between(s, s.line(('T', (0, 1.466), (.35, 1.452), (.628, 1.402))), s.line(('T', (0, 1.438), (.35, 1.424), (.626, 1.375))), black); panel(s, [PL], black, t, 'tail', (.1, .07), 0, off=-.022, hem=False); number(s, .672, rear=True, node='plate_r', back=-.008); band(s, s.M([(a, .818) for a in np.linspace(-w_, w_, 15)]), ((-.009, -.001), (-.007, .008), (.007, .009), (.009, -.001)), chrome, t, side=1)
    for q in (1, -1): l = TB if q > 0 else TB[::-1] * FLIP; lamp_seat(s, l, t, 'tail', .022, side=1, mat=chrome); cover_glass(s, l, t, 'tail', 1, tglass); [band(s, rail(s, s.M([(q * a, z) for a in np.linspace(*((20.5, w_ - 1) if q > 0 else (w_ - 1, 20.5)), 7)]), -.010), ((-.018, -.004), (-.016, .003), (.016, .003), (.018, -.004)), tail, t, side=1) for z in (.602, .646, .690, .734, .776)]
    n = 'taillight_'; lamp_seat(s, TL, n, 'tail', .032, chrome); cover_glass(s, TL, n, 'tail', mat=tglass, off=.004, d=(.030, .030))
    for z, m_ in ((.602, tail), (.646, lamp), (.690, tail), (.734, amber), (.776, amber)): ribbon(s, s.M([(a, z) for a in np.linspace(D + 3, 65.5, 6)]), .036, m_, n, off=-.017)
    p = s.S([(1.72, .925)])[0]; b = Vector(p) + Vector((-.045, 0, .002)); cyl(b, .010, .016, 'z', chrome, 'body', 10); tube([b, b + Vector((0, .05, .62))], lambda k: .0032 - .0016 * k, chrome, 'body', 0, 5)
    chassis(s, w=.70, z=.165, y0=YF - .52, y1=YR + .68, xw=(.54, .76), ex=.60, lift=.02); cabin(s, -.500, .905, (.350, .160, .465), (.935, .450, 1.18), 1.355, .715, seatm=beige, floor_=.225, old=True, shelf=(1.20, 1.40, .915, 1.08))
    s.piv = dict(door_fl=(.82, dfx, .30), door_fr=(-.82, dfx, .30), door_rl=(.84, .176, .30), door_rr=(-.84, .176, .30), hood=(0, -.89, .89), trunk=(0, 1.44, .93)); return s

# ---------- wheels (axis x, outside +x, middle at the origin) ----------
def tyre_(R, r, w):
    """R outside radius, r rim radius, w width; tread cut into the picture and the ribs into the shape"""
    h = w / 2; g = .0065; P = [(-h + .020, r - .012), (-h + .006, r + .002), (-h - .001, r + (R - r) * .30), (-h + .002, r + (R - r) * .62), (-h + .012, R - .016), (-h + .026, R - .004)]
    for a, b in ((-.60, -.55), (-.19, -.14), (.14, .19), (.55, .60)): P += [(a * h, R - .001), (a * h + .002, R - g), (b * h - .002, R - g), (b * h, R - .001)]
    P += [(-a, b) for a, b in P[5::-1]]; lathe(P, (0, 0, 0), 'x', tyre, 'wheel', 64, angle=50)
def tread(g, c, r, me, bump):
    sx = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, sx.inputs[0]); x, y, z = sx.outputs; rad = g.m('SQRT', g.m('ADD', g.m('MULTIPLY', y, y), g.m('MULTIPLY', z, z))); a = g.m('DIVIDE', g.m('ARCTAN2', z, y), 2 * math.pi); on = g.step(rad, .306, .311); ax = g.m('ABSOLUTE', x)
    t = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('ADD', g.m('MULTIPLY', a, 60.), g.m('MULTIPLY', ax, 9.))), .5)); k = g.m('MULTIPLY', g.m('MULTIPLY', g.m('SUBTRACT', 1., g.step(t, .05, .09)), on), g.step(ax, .012, .018)); side = g.m('MULTIPLY', g.m('SUBTRACT', 1., on), g.m('SUBTRACT', 1., g.step(g.m('ABSOLUTE', g.m('SUBTRACT', rad, .285)), .0008, .0024)))
    dust = g.m('MULTIPLY', g.step(g.noise(9, 7, .7), .35, .75), .35); c = g.mix(dust, c, (.105, .092, .072)); c = g.mix(g.m('MULTIPLY', k, .8), c, (.004, .004, .004)); return c, r, me, g.m('SUBTRACT', g.m('SUBTRACT', bump, g.m('MULTIPLY', k, .004)), g.m('MULTIPLY', side, .0012))
def disc():
    lathe([(-.030, .072), (-.030, .142), (-.012, .142), (-.012, .072)], (0, 0, 0), 'x', iron, 'wheel', 36, angle=30); lathe([(-.012, .074), (.020, .070), (.022, .0)], (0, 0, 0), 'x', iron, 'wheel', 20, angle=30)
def wheel_alloy():
    """five split spokes, a little dished"""
    globals()['tyre'] = surface('tyre_t', (.019, .019, .0195), .80, 0., fn=tread); tyre_(.320, .216, .215); disc(); D = surface('pocket', (.05, .05, .052), .45, .5)
    lathe([(-.100, .222), (-.096, .208), (-.060, .200), (.040, .198), (.076, .204), (.088, .211), (.096, .222), (.092, .226), (.084, .222)], (0, 0, 0), 'x', alu, 'wheel', 56, angle=40)
    for i in range(5):
        for e in (-1, 1):
            S = []
            for t in np.linspace(0, 1, 7):
                r = .040 + .166 * t; a = 2 * math.pi * i / 5 + math.pi / 2 + e * math.radians(15 - 5 * t + 8.5 * t * t) * (1 if t > .0 else 1); w = .0145 - .0040 * math.sin(math.pi * t) + .004 * t ** 4; x = .048 - .012 * t + .040 * t ** 2.4; ca, sa = math.cos(a), math.sin(a); q = lambda u, d: Vector((d, r * ca - u * sa, r * sa + u * ca)); S.append([q(-w, x - .038), q(-w * 1.05, x - .007), q(-w * .70, x), q(w * .70, x), q(w * 1.05, x - .007), q(w, x - .038)])
            loft(S, alu, 'wheel', closed=True, cap=True, angle=40)
        a = 2 * math.pi * i / 5 + math.pi / 2 + math.pi / 5; cyl((.040, .056 * math.cos(a), .056 * math.sin(a)), .0085, .016, 'x', iron, 'wheel', 6, .001)
    lathe([(.004, .078), (.036, .074), (.045, .062), (.0465, .038), (.052, .034), (.054, .028), (.0535, 0)], (0, 0, 0), 'x', alu, 'wheel', 30, angle=35); lathe([(.0541, .026), (.0548, .024), (.0545, 0)], (0, 0, 0), 'x', gloss, 'wheel', 20); tube([(.082, -.2055, .010), (.104, -.194, .010)], .0042, rubber, 'wheel', 0, 6)
def wheel_cap():
    """steel wheel behind a plastic cover with nine windows"""
    globals()['tyre'] = surface('tyre_t', (.019, .019, .0195), .80, 0., fn=tread); tyre_(.320, .200, .190); disc(); cap = surface('steel_cap', (.40, .41, .42), .38, .55, mud=.35, mudz=(-.35, .2)); D = surface('pocket', (.030, .030, .031), .6, .2)
    lathe([(-.088, .206), (-.082, .192), (-.050, .184), (.030, .180), (.030, .06), (.020, 0)], (0, 0, 0), 'x', D, 'wheel', 40, angle=40); lathe([(.060, .186), (.074, .196), (.083, .207), (.079, .211), (.070, .207)], (0, 0, 0), 'x', D, 'wheel', 48, angle=40)
    N_ = 9; K = 72; prof = lambda r: .062 + .018 * math.cos((r - .035) / .17 * math.pi * .9) * .6 - .006 * (r / .2) ** 3
    def ringr(r, o=0.): return [Vector((prof(r) + o, r * math.cos(2 * math.pi * k / K), r * math.sin(2 * math.pi * k / K))) for k in range(K)]
    loft([ringr(r, o) for r, o in ((.001, .003), (.030, .003), (.033, -.002), (.040, -.002), (.044, .001), (.075, 0), (.108, 0), (.113, -.012))], cap, 'wheel', closed=True, angle=35); loft([ringr(r, o) for r, o in ((.160, -.014), (.165, 0), (.185, .002), (.194, .000), (.199, -.010))], cap, 'wheel', closed=True, angle=35)
    for i in range(N_):
        S = []; a0 = 2 * math.pi * i / N_
        for r in np.linspace(.106, .168, 5): w = .0190 + .006 * abs((r - .137) / .031) ** 2; q = lambda u, d: Vector((prof(r) + d, r * math.cos(a0) - u * math.sin(a0), r * math.sin(a0) + u * math.cos(a0))); S.append([q(-w, -.022), q(-w, -.004), q(-w * .8, .001), q(0, .003), q(w * .8, .001), q(w, -.004), q(w, -.022)])
        loft(S, cap, 'wheel', angle=40)
    tube([(.066, -.172, .02), (.088, -.180, .02)], .0042, rubber, 'wheel', 0, 6)

# ---------- bake, three distances ----------
CARS = dict(sedan=sedan, hatchback=hatchback, citycar=citycar, coupe=coupe, sedan90=sedan90, wheel_alloy=wheel_alloy, wheel_cap=wheel_cap)
def share(n, o):
    """how much picture a part gets, and at which distance it goes: 2 = only close up, 1 = gone far away, 0 = always there"""
    P = np.array([v.co for v in o.data.vertices]); lo, hi = P.min(0), P.max(0); size = float(np.linalg.norm(hi - lo)); m = o.data.materials[0].name; k = .30 if m == 'under' else .5 if n in ('cabin', 'steering_wheel') else 1.35 if n.startswith(('headlight', 'taillight')) else 1.
    if m in ('gloss_black', 'plastic', 'rubber', 'chrome') and n not in ('cabin', 'steering_wheel'): k *= .75
    if n == 'cabin' and (m in ('carpet', 'rubber')): k *= .6
    return k, 2 if size < .035 or (m == 'under' and size < .3) else 1 if size < (.30 if n in ('cabin', 'steering_wheel') else .13) or m == 'under' and hi[2] < .3 else 0
def unwrap(size):
    for o in PARTS:
        me = o.data; [me.uv_layers.remove(u) for u in list(me.uv_layers)]; me.uv_layers.new(name='UVMap')
    edit = lambda: (bpy.ops.object.mode_set(mode='EDIT'), bpy.ops.mesh.select_all(action='SELECT'), bpy.ops.uv.select_all(action='SELECT')); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in PARTS]; bpy.context.view_layer.objects.active = PARTS[0]
    edit(); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0, area_weight=.3, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    for o in PARTS:
        k, l = share(o.name.split('.')[0], o); u = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers[0].data.foreach_get('uv', u); o.data.uv_layers[0].data.foreach_set('uv', u * (k if o.data.materials[0].name in BAKED else .02)); a = o.data.attributes.new('lod', 'INT', 'FACE'); a.data.foreach_set('value', [l] * len(o.data.polygons))
    edit(); bpy.ops.uv.pack_islands(margin=2.5 / size, rotate=True, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
def far_away(target):
    """the far copy is built again with few points; seats and other solid parts are thinned one by one"""
    free = []
    for o in list(PARTS):
        k, l = share(o.name.split('.')[0], o)
        if 'exact' in o: continue
        if l: PARTS.remove(o); bpy.data.objects.remove(o); continue
        free.append(o)
    keep = sum(tri(o.data) for o in PARTS if 'exact' in o); left = max(target - keep, 500); T = np.array([tri(o.data) for o in free], float); w = np.array([np.linalg.norm(o.dimensions) for o in free]) ** .7; w = w / w.sum() * left
    for o, a, n in zip(free, w, T):
        if a >= n: continue
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; m = o.modifiers.new('t', 'WELD'); m.merge_threshold = .0005; bpy.ops.object.modifier_apply(modifier='t'); bpy.ops.mesh.customdata_custom_splitnormals_clear(); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1., max(a, 60 if o.name.startswith('plate') else 36 if o.name.startswith(('headlight', 'taillight')) else 8) / n); bpy.ops.object.modifier_apply(modifier='d'); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
    print('far:', keep, 'on the skin,', sum(tri(o.data) for o in PARTS) - keep, 'other', flush=True)
def lighter(J, s, target, level):
    """copy for a distance: small things go, the rest is thinned out, and the shine is taken from the skin again"""
    o = J.copy(); o.data = J.data.copy(); bpy.context.scene.collection.objects.link(o); v = np.empty(len(o.data.polygons), int); o.data.attributes['lod'].data.foreach_get('value', v); bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if v[f.index] >= 3 - level], context='FACES'); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008 if level == 1 else .004); bm.to_mesh(o.data); bm.free()
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.mesh.customdata_custom_splitnormals_clear(); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1., target / tri(o.data)); bpy.ops.object.modifier_apply(modifier='d'); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40)); me = o.data
    if s:
        N = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3).astype(float); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(float); fn = np.repeat(np.array([p.normal for p in me.polygons]), 3, 0); g = s.grad(co)[vi]; ok = (np.abs(s.f(co))[vi] < .010) & ((g * fn).sum(1) > .72); N[ok] = g[ok]; me.normals_split_custom_set(N.tolist())
    o['names'] = J['names']; return o
def finish(path, s):
    """empty nodes where the wheels go (right-hand ones turned round)"""
    b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); B = b[20 + n:]
    for nm, x, y in (('wheel_fl', s.tr, s.YF), ('wheel_fr', -s.tr, s.YF), ('wheel_rl', s.tr, s.YR), ('wheel_rr', -s.tr, s.YR)): j['nodes'].append(dict(name=nm, translation=[x, s.R, -y], **({} if s.R == .32 else {'scale': [s.R / .32] * 3}), **({'rotation': [0, 1, 0, 0]} if x < 0 else {}))); j['scenes'][0]['nodes'].append(len(j['nodes']) - 1)
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 20 + len(t) + len(B)) + struct.pack('<II', len(t), 0x4E4F534A) + t + B)
FILES = dict(sedan='sedan_body', hatchback='hatchback_body', citycar='citycar_body', coupe='coupe_body', sedan90='sedan_90s_body', wheel_alloy='car_wheel_alloy', wheel_cap='car_wheel_cap')
if __name__ == '__main__':
    reset(); mats(); s = CARS[WHICH](); n = FILES[WHICH]; wheel = WHICH.startswith('wheel'); KEEP = f'{W}/{n}.blend'; from collections import Counter; C_ = Counter()
    for o in PARTS: C_[o.name.split('.')[0]] += tri(o.data)
    print('tris', sum(C_.values()), dict(C_), 'rays that missed', getattr(s, 'miss', 0), flush=True)
    if LOOK: draft(f'{W}/{WHICH}_draft.glb', COL); sys.exit()
    SIZE = int(os.environ.get('SIZE', 1024 if wheel else 2048)); BAKED = {k for k, v in MATS.items() if v['slot']}
    import cv2; half = lambda a, b, k, q: cv2.imwrite(b, cv2.resize(cv2.imread(a), (k, k), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, q])
    a = dict(double=('Paint', 'Trim')); P = f'{OUT}/vehicles/cars/{n}'
    if not wheel: a.update(pivots=dict(s.piv, steering_wheel=s.sw), tints={'Paint': s.tint})
    if '--far' in sys.argv: info = json.load(open(f'{W}/info_{n}.json')); names = info[n]['nodes']
    else:
        if '--again' in sys.argv: bpy.ops.wm.open_mainfile(filepath=KEEP); J = next(o for o in bpy.data.objects if 'names' in o); MATS.clear(); MATS.update({m.name: dict(m=m, slot=m.get('slot')) for m in bpy.data.materials})
        else: unwrap(SIZE); J = bake(list(PARTS), n, SIZE, uv=False, quality=86, margin=4, ao_dist=.25); bpy.ops.wm.save_as_mainfile(filepath=KEEP)
        if cv2.imread(f'{W}/{n}_orm.jpg').shape[0] == SIZE: half(f'{W}/{n}_orm.jpg', f'{W}/{n}_orm.jpg', SIZE // 2, 88)
        info = {n: write(P + '.glb', J, n, **a)}; names = json.loads(J['names']); info[n]['tris_mid'] = write(P + '_mid.glb', lighter(J, s, 3000 if wheel else 13500, 1), n, decimate=.9999, **a)['tris']
    if wheel: [half(f'{W}/{n}_{t}.jpg', f'{W}/{n}_far_{t}.jpg', SIZE // 2, 92) for t in ('c', 'n', 'orm')]; info[n]['tris_far'] = write(P + '_far.glb', lighter(J, s, 800, 2), n + '_far', decimate=.9999, **a)['tris']
    else: reset(); mats(); COARSE[0] = True; s = CARS[WHICH](); far_away(3700); unwrap(640); J = bake(list(PARTS), n + '_far', 640, uv=False, quality=84, margin=3, ao_dist=.25); info[n]['tris_far'] = write(P + '_far.glb', J, n + '_far', **a)['tris']
    if not wheel:
        [finish(P + e + '.glb', s) for e in (('_far',) if '--far' in sys.argv else ('', '_mid', '_far'))]; info[n].update(pivots={k: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)] for k, v in a['pivots'].items()}, wheels=dict(file='vehicles/cars/' + s.wheel + '.glb', radius=s.R, front=[s.tr, s.R, -s.YF], rear=[s.tr, s.R, -s.YR], scale=round(s.R / .32, 4)), nodes=names)
    json.dump(info, open(f'{W}/info_{n}.json', 'w'))
