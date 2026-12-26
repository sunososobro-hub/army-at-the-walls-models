"""Five everyday cars of our own design (no real make, no badge; the plates are blank): saloon, five-door hatchback, boxy city car, two-door coupe, nineties saloon.
  python3 tools/cars/sedans.py <out folder> <sedan|hatchback|citycar|coupe|sedan90|wheel_alloy|wheel_cap> [--look | --again]
Needs bpy, opencv-python-headless, scipy. Files go to <out folder>/vehicles/cars. Then: python3 tools/cars/sedans_pack.py"""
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
    g['glass'] = plain('Glass', (.045, .060, .058), .04, 0., .46); g['cover'] = plain('LampGlass', (.80, .84, .86), .04, 0., .13); g['lamp'] = plain('Headlight', (.88, .90, .92), .10); g['tail'] = plain('Taillight', (.42, .010, .012), .10); g['tglass'] = plain('TailGlass', (.20, .006, .008), .05, 0., .70); g['amber'] = plain('Indicator', (.78, .27, .03), .16); g['mir'] = plain('Mirror', (.75, .78, .80), .05, 1.); g['screen'] = plain('Screen', (.012, .015, .020), .12); g['plate'] = plain('Plate', (.82, .83, .81), .38)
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
    panel(s, [LP, LW], paint, node, 'side', (.15, .075), (.0045, .0), depth=(.036, .030), side=2, lines=zl)
    window(s, LW, node, frame_)
    if card:
        lo = [p for p in P if p[1] < .98]; lk = s.ring('S', inset(P, .022) if turn_sign(P) > 0 else inset(P[::-1], .022), rP, .12, 2); panel(s, [lk, s.ring('S', W, rW, .11, 2)], dash, node, 'side', (.2, .12), 0., off=-.037, side=2, hem=False, flip=True)
        ys = [p[0] for p in lo]; zb = min(p[1] for p in lo); y0, y1 = min(ys) + .10, max(ys) - .16; zc = belt - .23
        for q in (1, -1):
            a = [at(s, y0 + (y1 - y0) * i / 6, zc, -.075, q) for i in range(7)]; loft([[p + Vector((-q * .045 * math.cos(t) * k, 0, .020 * math.sin(t))) for t in [2 * math.pi * j / 8 for j in range(8)]] for p, k in zip(a, (.3, .8, 1, 1, 1, .8, .3))], dash, node + ('l' if q > 0 else 'r'), closed=True, cap=True, angle=60)
            p = at(s, (y0 + y1) / 2 + .05, belt - .12, -.046, q); box(p, (.016, .34, .14), cloth, node + ('l' if q > 0 else 'r'), .006, seg=1); p = at(s, y0 + .06, zb + .16, -.046, q); cyl(p, .075, .018, 'x', black, node + ('l' if q > 0 else 'r'), 16, .004); p = at(s, y0 + .10, belt - .075, -.054, q); box(p, (.020, .105, .022), chrome, node + ('l' if q > 0 else 'r'), .008)
    if handle: grip(s, hy, hz, node, hmat or paint)
def turn_sign(P): a = np.array(P); b = np.roll(a, -1, 0); return np.sum(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1])
def grip(s, y, z, node, mat, w=.20):
    """pull handle over a pressed cup"""
    H = s.S([(y + .072 * math.cos(t), z + .036 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 20, False)]); n = s.grad(H); c = H.mean(0); c = c + s.grad(c)[0] * 0
    panel(s, [H], gloss, node, 'side', (.05, .03), 0., off=.0012, side=2, hem=False)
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
def projector(c, ax, r, node, q=1, bezel=None, n=20):
    """round lens in a bright ring, looking along ax"""
    f = Vector((q, 1, 1)); ax = Vector((ax[0] * q, ax[1], ax[2])).normalized(); c = Vector((c[0] * q, c[1], c[2])); M = Matrix.Translation(c) @ Vector((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4()
    def lt(prof, mat): me = bpy.data.meshes.new('m'); k = len(prof); V = [M @ Vector((b * math.cos(t), b * math.sin(t), a)) for t in [2 * math.pi * i / n for i in range(n)] for a, b in prof]; loft([[V[i * k + j] for j in range(k)] for i in list(range(n)) + [0]], mat, node, angle=40)
    lt(((-.03, r * 1.22), (.004, r * 1.22), (.007, r * 1.14), (.002, r * 1.04), (-.01, r * 1.0)), bezel or chrome); lt(((-.008, r * 1.02), (.001, r * .92), (.012, r * .62), (.018, r * .3), (.020, .0005)), lamp)
def side_mirror(s, y, z, node, out=.150, w=.195, h=.108, mat=None, low=None):
    """mirror on a foot"""
    for q in (1, -1):
        nd = node + ('l' if q > 0 else 'r'); p = at(s, y, z, 0, q); c = p + Vector((q * out, -.030, .045)); K = [(-.012, 0, 0, 1.5), (.02, -.004, .004, 1.05), (.055, -.014, .016, .85), (.09, -.022, .030, 1.0)]
        loft([[p + Vector((q * x, b + .036 * math.cos(a) * k, u + .014 * math.sin(a) * k)) for a in [2 * math.pi * i / 10 for i in range(10)]] for x, b, u, k in K], low or black, nd, closed=True, cap=True, angle=60)
        S = []; T_ = [(.036, .90), (.030, .985), (.010, 1.0), (-.020, .97), (-.050, .86), (-.074, .64), (-.088, .34), (-.092, .04)]
        for d, k in T_: S.append([c + Vector((q * (x * w * k + .010 * (1 - k)), d + abs(x) * x * q * 0 - .05 * (x if x > 0 else 0) * -0 + .045 * (x + .5) ** 2, u * h * k + .012 * (1 - k))) for x, u in rr(0, 0, 1, 1, .36, 5)])
        loft(S, mat or paint, nd, closed=True, angle=60); f = S[0]; m = sum(f, Vector()) / len(f); R = [f, [m + (v - m) * .955 + Vector((0, -.004, 0)) for v in f], [m + (v - m) * .93 + Vector((0, -.012, 0)) for v in f]]; loft(R, black, nd, closed=True, angle=30); add(mesh([m + (v - m) * .93 + Vector((0, -.012, 0)) for v in f], [tuple(range(len(f)))]), mir, nd)
        e = [c + Vector((q * w * x * .93, d + .045 * (x + .5) ** 2, -.006)) for x, d in ((.10, -.0885), (.30, -.078), (.44, -.056), (.505, -.026))]; tube(e, .0055, amber, nd, 0, 6)
def wiper(s, p0, p1, blade, node='body'):
    """arm from p0 to the middle of the blade; all given as T points on the glass"""
    a = rail(s, s.T([p0]), .004)[0]; L = rail(s, s.T(spline(blade, .08)), .012); m = L[len(L) // 2]; tube([Vector(a), Vector(a + (m - a) * .3) + Vector((0, 0, .014)), Vector(m) + Vector((0, 0, .006))], lambda t: .0085 - .004 * t, black, node, 0, 6); cyl(a, .015, .024, 'z', black, node, 10); tube([Vector(p) for p in L], .0055, rubber, node, 0, 5)
def number(s, z, w=.42, h=.125, rear=False, node='plate_f', back=.008):
    """blank plate, a little curved like the bumper"""
    X_ = np.linspace(-w / 2, w / 2, 7); f = s.B if rear else s.F; y = f([(0, z)])[0][1]; g = 1 if rear else -1; e = f([(w / 2, z)])[0][1] - y; Y = [y + e * (x / w * 2) ** 2 * .9 + g * back for x in X_]
    for o, k, m in ((0, 1.0, black), (g * .004, .955, plate)): loft([[Vector((x * k, yy + o - g * .010, z - h / 2 * k)), Vector((x * k, yy + o, z - h / 2 * k)), Vector((x * k, yy + o, z + h / 2 * k)), Vector((x * k, yy + o - g * .010, z + h / 2 * k))] for x, yy in zip(X_, Y)], m, node, cap=True, angle=30)
    [cyl((x, Y[3] + g * .0045 + e * (x / w * 2) ** 2 * .9, z + h * .36), .006, .004, 'y', chrome, node, 8, .001) for x in (-.13, .13)]

def chassis(s, w=.74, z=.19, y0=None, y1=None, pipes=((.45, .06),), xw=(.58, .80), axle=True):
    y0 = y0 or s.YF - .55; y1 = y1 or s.YR + .75; box((0, (s.YF + s.YR) / 2, z + .03), (w * 2, s.YR - s.YF - .78, .05), under, bev=.01, seg=1); box((0, (y0 + s.YF) / 2 + .15, z + .05), (1.0, s.YF - y0 + .5, .05), under, bev=.01, seg=1); box((0, (y1 + s.YR) / 2 - .1, z + .08), (1.0, y1 - s.YR + .5, .06), under, bev=.01, seg=1)
    for i, y in enumerate((s.YF, s.YR)):
        for q in (-1, 1):
            A = [math.radians(-14 + 208 * k / 16) for k in range(17)]; r = s.arch + .012; xo = min(s.S([(y + r * math.cos(a), max(.2, s.R + r * math.sin(a)))])[0][0] for a in A[2:-2:3]) - .012
            loft([[(q * x, y + r * math.cos(a), s.R + r * math.sin(a)) for x in (xw[0] - .06, xo)] for a in A], under, angle=60); prism([(y + r * math.cos(a), s.R + r * math.sin(a)) for a in A], 'x', q * (xw[0] - .075), q * (xw[0] - .06), under, bev=0)
            if axle: tube([(q * .28, y + .02, s.R - .03), (q * (xw[0] + .02), y, s.R - .02)], .022, under, seg=6); tube([(q * (xw[0] - .03), y + .03, s.R), (q * (xw[0] - .05), y + .05, s.R + .34)], .035, under, seg=8)
        for q in (-1, 1): a = math.radians(20 if i else 160); box((q * (xw[1] - .085), y + .108 * math.cos(a), s.R + .108 * math.sin(a)), (.05, .055, .125), iron, bev=.012, r=rot('X', math.degrees(a)), seg=1)
    if axle: tube([(-.5, s.YR + .05, s.R - .05), (.5, s.YR + .05, s.R - .05)], .035, under, seg=8)
    tube([(.05, s.YF + .3, z), (.05, .3, z), (.18, s.YR - .45, z + .02), (.18, s.YR + .35, z + .06), (.35, s.YR + .55, z + .05)], .026, iron, fil=.12, seg=8, n=3); box((.35, s.YR + .68, z + .07), (.55, .24, .13), iron, bev=.04)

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
    loft([[(x, y - .10 * abs(x / xw) ** 3 * (z > zb - .1), z + .042 * math.exp(-((x - wx) / .20) ** 4) * k) for y, z, k in K] for x in np.linspace(-xw, xw, 23)], dash, c, angle=45)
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
    s = Car(f, YF, YR, .32, AR); s.wt, s.tr, s.tint, s.wheel = -.33, .785, [.085, .125, .175], 'car_wheel_alloy'; s.rows = (.42, .52, .62, .70, .755, .79, .82, .88)
    # shared lines, left side
    cowl = s.line(('T', (0, -1.075), (.35, -1.045), (.62, -.955), (.752, -.86))); wl = s.line(('T', (0, -1.035), (.35, -.995), (.58, -.905), (.690, -.835)), ('T', (.690, -.835), (.622, -.52), (.560, -.265)), ('T', (.560, -.265), (.30, -.315), (0, -.330)))
    hs = s.line(('T', (.752, -.86), (.758, -1.05), (.755, -1.3), (.735, -1.65), (.700, -1.88), tuple(s.N([(43, .790)])[0][:2]))); LA = [(43, .790), (30, .757), (24.5, .745)]                                       # hood side, then along the lamp's upper edge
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
    side_ = join(s.line(('S', (dfx, .900), (-.845, .925))), s.line(('T', (.752, -.86), (.690, -.835)), step=.04), wl_side(s, (.690, -.835), (.622, -.52), (.560, -.265)), rs, rwl, s.line(('T', (.612, 1.640), (.612, 1.665)), step=.02), lid, bs[0:], qb, s.S(arc(YR, .32, AR, th, 168)), s.line(('S', (YR + AR * math.cos(math.radians(168)), .32 + AR * math.sin(math.radians(168))), (.865, .335))), seam[::-1])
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
    band_between(s, s.line(('T', (0, -1.075), (.35, -1.045), (.62, -.955), (.735, -.872))), s.line(('T', (0, -1.035), (.35, -.995), (.58, -.905), (.690, -.835))), black)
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
def pane(s, L, node, rim, mat=None):
    """glued-in screen: black printed edge, then clear glass"""
    n, m = frame(s, turn(s, clean(L), 1)); L = turn(s, clean(L), 1); I = s.near(L + m * rim); panel(s, [L, I], gloss, node, d=(.2, .15), gap=(.005, 0), depth=(.012, 0), r=.002, off=-.002, hem=True); panel(s, [I], mat or glass, node, d=(.16, .14), gap=0, off=-.003, hem=False)
def band_between(s, A, B, mat, node='body', off=-.012, k=16):
    """dark tray between two half lines (wiper well, gap at the back window)"""
    f = lambda L: np.array([[np.interp(t, np.linspace(0, 1, len(L)), L[:, i]) for i in range(3)] for t in np.linspace(0, 1, k)]); A = f(np.asarray(A)); B = np.asarray(B); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))]; la = np.linalg.norm(np.diff(A, axis=0), axis=1).sum(); e = min(d[-1], la); B = np.array([[np.interp(t * e, d, B[:, i]) for i in range(3)] for t in np.linspace(0, 1, k)]); w = unit(B - A); A, B = A - w * .012, B + w * .012; R = lambda L, q: [Vector(p * np.array([q, 1, 1]) + (0, 0, off)) for p in L]
    for q in (1, -1): loft([[a, b] for a, b in zip(R(A, q), R(B, q))], mat, node, angle=50)
def jamb(s, lo, hi):
    """middle post behind the doors"""
    y0, y1 = lo[0] - .055, lo[0] + .06; Z = np.linspace(lo[1] - .01, hi[1], 12); A, B = s.S([(y0, z) for z in Z]), s.S([(y1, z) for z in Z])
    for q in (1, -1): f = np.array([q, 1, 1]); loft([[Vector((a - (.045, 0, 0)) * f), Vector((b - (.045, 0, 0)) * f)] for a, b in zip(A, B)], black, angle=60)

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
CARS = dict(sedan=sedan, wheel_alloy=wheel_alloy, wheel_cap=wheel_cap)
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
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; m = o.modifiers.new('t', 'WELD'); m.merge_threshold = .0005; bpy.ops.object.modifier_apply(modifier='t'); bpy.ops.mesh.customdata_custom_splitnormals_clear(); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = max(a, 8) / n; bpy.ops.object.modifier_apply(modifier='d'); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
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
    for nm, x, y in (('wheel_fl', s.tr, s.YF), ('wheel_fr', -s.tr, s.YF), ('wheel_rl', s.tr, s.YR), ('wheel_rr', -s.tr, s.YR)): j['nodes'].append(dict(name=nm, translation=[x, s.R, -y], **({'rotation': [0, 1, 0, 0]} if x < 0 else {}))); j['scenes'][0]['nodes'].append(len(j['nodes']) - 1)
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 20 + len(t) + len(B)) + struct.pack('<II', len(t), 0x4E4F534A) + t + B)
FILES = dict(sedan='sedan_body', hatchback='hatchback_body', citycar='citycar_body', coupe='coupe_body', sedan90='sedan_90s_body', wheel_alloy='car_wheel_alloy', wheel_cap='car_wheel_cap')
if __name__ == '__main__':
    reset(); mats(); s = CARS[WHICH](); n = FILES[WHICH]; wheel = WHICH.startswith('wheel'); KEEP = f'{W}/{n}.blend'; from collections import Counter; C_ = Counter()
    for o in PARTS: C_[o.name.split('.')[0]] += tri(o.data)
    print('tris', sum(C_.values()), dict(C_), 'rays that missed', getattr(s, 'miss', 0), flush=True)
    if LOOK: draft(f'{W}/{WHICH}_draft.glb', COL); sys.exit()
    SIZE = int(os.environ.get('SIZE', 1024 if wheel else 2048)); BAKED = {k for k, v in MATS.items() if v['slot']}
    if '--again' in sys.argv: bpy.ops.wm.open_mainfile(filepath=KEEP); J = next(o for o in bpy.data.objects if 'names' in o); MATS.clear(); MATS.update({m.name: dict(m=m, slot=m.get('slot')) for m in bpy.data.materials})
    else: unwrap(SIZE); J = bake(list(PARTS), n, SIZE, uv=False, quality=86, margin=4, ao_dist=.25); bpy.ops.wm.save_as_mainfile(filepath=KEEP)
    import cv2; half = lambda a, b, k, q: cv2.imwrite(b, cv2.resize(cv2.imread(a), (k, k), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, q])
    if cv2.imread(f'{W}/{n}_orm.jpg').shape[0] == SIZE: half(f'{W}/{n}_orm.jpg', f'{W}/{n}_orm.jpg', SIZE // 2, 88)
    a = dict(double=('Paint', 'Trim')); P = f'{OUT}/vehicles/cars/{n}'
    if not wheel: a.update(pivots=dict(s.piv, steering_wheel=s.sw), tints={'Paint': s.tint})
    info = {n: write(P + '.glb', J, n, **a)}; names = json.loads(J['names']); info[n]['tris_mid'] = write(P + '_mid.glb', lighter(J, s, 3000 if wheel else 13500, 1), n, decimate=.9999, **a)['tris']
    if wheel: [half(f'{W}/{n}_{t}.jpg', f'{W}/{n}_far_{t}.jpg', SIZE // 2, 92) for t in ('c', 'n', 'orm')]; info[n]['tris_far'] = write(P + '_far.glb', lighter(J, s, 800, 2), n + '_far', decimate=.9999, **a)['tris']
    else: reset(); mats(); COARSE[0] = True; s = CARS[WHICH](); far_away(3700); unwrap(640); J = bake(list(PARTS), n + '_far', 640, uv=False, quality=84, margin=3, ao_dist=.25); info[n]['tris_far'] = write(P + '_far.glb', J, n + '_far', **a)['tris']
    if not wheel:
        [finish(P + e + '.glb', s) for e in ('', '_mid', '_far')]; info[n].update(pivots={k: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)] for k, v in a['pivots'].items()}, wheels=dict(file='vehicles/cars/' + s.wheel + '.glb', radius=s.R, front=[s.tr, s.R, -s.YF], rear=[s.tr, s.R, -s.YR], scale=round(s.R / .32, 4)), nodes=names)
    json.dump(info, open(f'{W}/info_{n}.json', 'w'))
