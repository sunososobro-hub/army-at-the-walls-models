"""A double-cab pickup of our own design (no real make, no plate, no badge), made to be flooded: four doors that open and a full cabin.
  python3 tools/offroad/pickup.py <out folder> [--look | --again]      wheels: offroad_wheel at x +-0.85, y 0.44, z 1.62 / -1.68"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
OUT = sys.argv[1]; LOOK = '--look' in sys.argv; YF, YR = -1.62, 1.68; GREY = [.34, .355, .37]      # tint of `Paint`; the picture holds grey / tint, so that dried mud can be lighter than the paint
import kit
def box(*a, seg=1, **k): return kit.box(*a, seg=seg, **k)

def X(y, z):
    """half width of the skin: barrel sides, a shoulder under the windows, glass leaning in, nose and tail drawn in a little"""
    if z <= 1.22: x = .921 - .055 * ((z - .98) / .36) ** 2 + .008 * (1 - min(1, max(0, (z - 1.098) / .016)))       # pressed shoulder line at 1.10
    else: t = (z - 1.22) / .62; x = .885 - .115 * t - .045 * t * t
    return x - .075 * max(0, (-y - 1.95) / .55) ** 2 - .02 * max(0, (y - 2.2) / .45) ** 2
def ft(y):
    P = [(-2.50, .985), (-2.36, 1.045), (-2.0, 1.105), (-1.3, 1.170), (-.90, 1.205)]
    for (a, p), (b, q) in zip(P, P[1:]):
        if y <= b: t = max(0, (y - a) / (b - a)); return p + (q - p) * t
    return 1.205
ROWS = [.70, .77, .84, .91, .98, 1.05, 1.098, 1.114, 1.17, 1.29, 1.36, 1.43, 1.50, 1.57, 1.64, 1.71, 1.77]
def panel(poly, s, mat, node='body', t=.022, off=0., bev=.006, rows=ROWS, holes=(), cols=.24, more=()):
    """(y, z) outline bent onto the skin, s = side; holes: outlines cut out of it"""
    bm = bmesh.new()
    for loop in (poly, *holes):
        v = [bm.verts.new((0, y, z)) for y, z in loop]
        for a, b in zip(v, v[1:] + v[:1]): bm.edges.new((a, b))
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bm.edges[:], normal=(1, 0, 0)); zs = [p[1] for p in poly]; ys = [p[0] for p in poly]; n = int((max(ys) - min(ys)) / cols) + 1
    for a, at in ((2, [z for z in rows if min(zs) + .008 < z < max(zs) - .008]), (1, [min(ys) + (max(ys) - min(ys)) * i / n for i in range(1, n)] + list(more))):
        for d in at:
            q = [0, 0, 0]; q[a] = 1; c = [0, 0, 0]; c[a] = d; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=.0015, plane_co=c, plane_no=q)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:]); bmesh.ops.join_triangles(bm, faces=bm.faces[:], angle_face_threshold=.1, angle_shape_threshold=3.1)
    top = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])['geom']; inner = {v for v in top if isinstance(v, bmesh.types.BMVert)}
    for v in bm.verts: v.co.x = s * (X(v.co.y, v.co.z) + off - (t if v in inner else 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if mat['slot']: bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v in inner for v in f.verts)], context='FACES')        # nobody sees the back of a panel
    me = bpy.data.meshes.new('p'); bm.to_mesh(me); bm.free(); return add(me, mat, node, bev)
def soft(P, r, n=4, closed=True):
    """round the corners of a (y, z) outline; r: one radius, or one per corner"""
    out = []; N = len(P); R = r if isinstance(r, (list, tuple)) else [r] * N
    for i in range(N):
        p = Vector(P[i])
        if R[i] <= 0 or not closed and i in (0, N - 1): out.append(tuple(p)); continue
        a, b = Vector(P[i - 1]) - p, Vector(P[(i + 1) % N]) - p; k = min(R[i], a.length * .49, b.length * .49); a, b = p + a.normalized() * k, p + b.normalized() * k
        out += [tuple(a * (1 - t) ** 2 + p * 2 * t * (1 - t) + b * t * t) for t in [j / n for j in range(n + 1)]]
    return out
rr = lambda cy, cz, w, h, r, n=3: soft([(cy - w / 2, cz - h / 2), (cy + w / 2, cz - h / 2), (cy + w / 2, cz + h / 2), (cy - w / 2, cz + h / 2)], r, n)
def dense(P, step=.13):
    out = []
    for a, b in zip(P, P[1:] + P[:1]):
        k = max(1, math.ceil(math.dist(a, b) / step)); out += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(k)]
    return out
def inset(P, d):
    """counter-clockwise outline moved inwards by d"""
    out = []
    for i, p in enumerate(P):
        e = [(Vector(b) - Vector(a)).normalized() for a, b in ((P[i - 1], p), (p, P[(i + 1) % len(P)]))]; m = [Vector((-q.y, q.x)) for q in e]; n = (m[0] + m[1]).normalized(); out.append(tuple(Vector(p) + n * d / max(.5, n.dot(m[0]))))
    return out
def trim(P, s, prof, mat, node):
    """a moulding all the way round an outline; prof: (distance inwards, height over the skin)"""
    R = [inset(P, d) for d, _ in prof]; loft([[skin(s, *R[k][i % len(P)], prof[k][1]) for k in range(len(prof))] for i in range(len(P) + 1)], mat, node, angle=40)
def pad(M, w, h, th, mat, node, bol=.03, n=20):
    """a stuffed cushion: up is z, the side you lean on is -y, bolsters left and right"""
    S = []
    for v, k in ((0, .80), (.03, .95), (.12, 1), (.35, 1), (.60, 1), (.82, .97), (.93, .90), (.98, .78), (1, .60)):
        row = []
        for i in range(n):
            a = 2 * math.pi * (i + .5) / n; c, q = math.cos(a), math.sin(a); u = math.copysign(abs(c) ** .5, c); y = math.copysign(abs(q) ** .55, q) * th / 2; row.append(M @ Vector((u * w / 2 * k, (y - (bol * max(0, (abs(u) - .55) / .45) ** .8 * min(1, v * 6) * min(1, (1 - v) * 5) if y < 0 else 0)) * (.55 + .45 * k), v * h)))
        S.append(row)
    loft(S, mat, node, cap=True, closed=True, angle=60)
arc = lambda cy, cz, r, a0, a1, n=14: [(cy + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
skin = lambda s, y, z, o=0.: Vector((s * (X(y, z) + o), y, z))

ws = lambda u, v, o=0.: Vector((u * (.848 - .100 * v), -1.055 + .605 * v - .055 * (1 - u * u) * (1 - .4 * v) - o, 1.222 + .548 * v + o))

def pickup():
    def coat(g, c, r, me, bump):
        """old grey paint in the rain: thin dirt, runs of water, branch scratches, river mud from below"""
        sx = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, sx.inputs[0]); z = sx.outputs[2]; up = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.nrm, up.inputs[0]); wall = g.m('SUBTRACT', 1., g.step(up.outputs[2], .35, .8))
        film = g.m('MULTIPLY', g.step(g.noise(2.6, 7, .65), .44, .72), .13); c = g.mix(film, c, (.62, .57, .48)); r = g.m('ADD', r, g.m('MULTIPLY', film, .8))
        dirt = g.m('MULTIPLY', g.m('MULTIPLY', g.step(g.noise(13, 5, .65, stretch=(1, 1, .045)), .52, .70), wall), .17); c = g.mix(dirt, c, (.60, .52, .40)); r = g.m('ADD', r, g.m('MULTIPLY', dirt, .5))
        wet = g.m('MULTIPLY', g.step(g.noise(19, 4, .6, stretch=(1, 1, .035)), .50, .60), wall); belt = g.m('MULTIPLY', g.step(z, 1.02, 1.19), g.m('SUBTRACT', 1., g.step(z, 1.80, 1.84))); wet = g.m('MULTIPLY', wet, g.m('ADD', .35, g.m('MULTIPLY', belt, .65))); c = g.mix(g.m('MULTIPLY', wet, .30), c, g.mix(1., c, (.55, .56, .58), 'MULTIPLY')); r = g.m('MULTIPLY', r, g.m('SUBTRACT', 1., g.m('MULTIPLY', wet, .62)))
        where = g.step(g.noise(1.9, 3), .50, .66)
        for sc, st, lv in ((3.6, (.3, .22, 3.4), .50), (2.6, (.3, .7, 2.2), .47)):
            ln = g.m('SUBTRACT', 1., g.step(g.m('ABSOLUTE', g.m('SUBTRACT', g.noise(sc, 2, .45, stretch=st), lv)), .0010, .0042)); ln = g.m('MULTIPLY', ln, where); c = g.mix(g.m('MULTIPLY', ln, .62), c, (.88, .87, .84)); r = g.m('ADD', r, g.m('MULTIPLY', ln, .25)); bump = g.m('SUBTRACT', bump, g.m('MULTIPLY', ln, .0004))
        low = g.m('SUBTRACT', 1., g.step(z, .50, 1.04)); f = g.step(g.m('ADD', g.m('MULTIPLY', low, .95), g.m('MULTIPLY', g.m('SUBTRACT', g.noise(7, 9, .72), .5), 1.15)), .40, .88); spots = g.m('MULTIPLY', g.step(g.noise(46, 3, .6), .64, .70), g.m('MULTIPLY', g.m('SUBTRACT', 1., g.step(z, .72, 1.20)), .7)); f = g.m('MULTIPLY', g.m('MAXIMUM', f, spots), .92)
        c = g.mix(f, c, g.mix(g.noise(24, 6, .65), (.36, .30, .21), (.66, .56, .42))); r = g.m('ADD', g.m('MULTIPLY', r, g.m('SUBTRACT', 1., f)), g.m('MULTIPLY', f, .66), clamp=True); return c, r, me, g.m('ADD', bump, g.m('MULTIPLY', f, .0012))
    def sewn(g, c, r, me, bump):
        """stitched channels across the seats"""
        sx = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, sx.inputs[0]); q = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', g.m('SUBTRACT', sx.outputs[2], sx.outputs[1]), .085)), .5)); k = g.m('SUBTRACT', 1., g.step(q, .0, .10)); return g.mix(g.m('MULTIPLY', k, .55), c, (.012, .012, .013)), r, me, g.m('SUBTRACT', bump, g.m('MULTIPLY', k, .006))
    def faded(g, c, r, me, bump):
        """sun bleached plastic, dirt left where hands and tyres do not rub"""
        k = g.step(g.noise(5, 7, .7), .40, .72); c = g.mix(g.m('MULTIPLY', k, .45), c, (.42, .21, .14)); d = g.step(g.noise(11, 8, .7), .46, .64); return g.mix(g.m('MULTIPLY', d, .60), c, (.10, .082, .060)), g.m('ADD', r, g.m('MULTIPLY', k, .12)), me, bump
    paint = surface('paint', (.105 / GREY[0], .112 / GREY[1], .120 / GREY[2]), .27, 0., 'Paint', chips=.07, rust=(.27, .11, .05), vary=.10, fn=coat); steel = surface('steel_black', (.022, .023, .025), .46, .35, chips=.14, mud=.6, mudz=(.3, 1.)); black = surface('plastic', (.021, .022, .023), .52, 0., mud=.6, mudz=(.35, 1.1)); rubber = surface('rubber', (.012, .012, .012), .62, 0., mud=.4, mudz=(.3, 1.))
    dark = surface('under', (.028, .026, .024), .8, .2, chips=.45, mud=1., mudz=(.5, 1.2)); seat = surface('seat', (.046, .045, .046), .82, 0., vary=.3, fn=sewn); cloth = surface('cloth', (.050, .049, .048), .88, 0., vary=.25); gun = surface('steel_bare', (.32, .31, .30), .42, .9, chips=.2, mud=.5, mudz=(.3, 1.)); orange = surface('hook', (.42, .085, .03), .55, 0., chips=.35, mud=.35, mudz=(.3, 1.)); liner = surface('liner', (.10, .10, .098), .9, 0., vary=.3)
    board = surface('board', (.235, .046, .022), .60, 0., vary=.3, fn=faded); canm = surface('can', (.060, .105, .135), .46, 0., vary=.4, mud=.45, mudz=(1.1, 1.5)); web = surface('web', (.075, .070, .058), .9, 0., vary=.3); zinc = surface('zinc', (.42, .42, .41), .34, .95, vary=.2)
    glass = plain('Glass', (.10, .13, .13), .05, 0., .42); lamp = plain('Headlight', (.85, .87, .85), .12); tail = plain('Taillight', (.33, .012, .010), .22); amber = plain('Indicator', (.75, .22, .02), .25); mir = plain('Mirror', (.75, .78, .80), .06, 1.)
    # --- chassis
    mirror(lambda s: box((s * .42, .05, .57), (.09, 4.7, .13), dark))
    for y in (-2.2, -.9, .3, 1.2, 2.4): box((0, y, .57), (.84, .08, .10), dark)
    for y, d in ((YF, -1), (YR, 1)):
        cyl((0, y, .44), .045, 1.34, 'x', dark, seg=8); lathe([(-.15, .05), (-.04, .155), (.04, .155), (.15, .05)], (0, y, .44), 'x', dark, seg=10)
        mirror(lambda s: [tube([(s * .50, y + .14, .46), (s * .47, y + .20, .95)], .030, steel, seg=6), tube([(s * .50, y + .14, .46), (s * .485, y + .165, .70)], .041, orange, seg=8)])
        # wheel housings: a dark barrel over each wheel
        for s in (-1, 1): loft([[(s * x, y + .56 * math.cos(a), .46 + .56 * math.sin(a)) for x in (.60, .915)] for a in [math.radians(12 + 156 * i / 12) for i in range(13)]], dark, angle=60); prism([(y + .56 * math.cos(a), .46 + .56 * math.sin(a)) for a in [math.radians(12 + 156 * i / 12) for i in range(13)]], 'x', s * .585, s * .60, dark, bev=0)
    for s in (-1, 1): tube([(s * .52, .95, .56), (s * .50, YR, .50), (s * .52, 2.30, .60)], .022, dark, fil=.3, seg=5, n=2)
    tube([(0, -1.4, .50), (0, -.4, .60), (0, .3, .60), (0, YR, .48)], .035, dark, fil=0, seg=6); box((0, -.75, .60), (.38, .75, .18), dark, bev=.04); cyl((-.24, .75, .60), .09, .60, 'y', dark, seg=10, bev=.02); tube([(-.24, .4, .60), (-.24, 1.15, .60), (-.55, 1.45, .74), (-.55, 2.2, .66), (-.72, 2.45, .60)], .028, gun, fil=.15, seg=8, n=3); box((.55, .55, .60), (.30, .80, .16), dark, bev=.03); box((0, -.02, .665), (1.66, 2.02, .03), dark); box((0, -2.38, .56), (1.0, .42, .02), steel, r=rot('X', -18))
    # --- skin, both sides
    def side(s):
        A = arc(YF, .46, .575, 30, 158)       # over the front wheel, from its rear side to its front side
        a0, a1 = A[0], A[-1]; tops = [(y, ft(y) - .004) for y in (-2.36, -2.2, -2.0, -1.75, -1.5, -1.3, -1.1, -.968)]
        panel([(-.968, .640), (a0[0] + .03, .640), *A, (-2.30, .70), (-2.44, .76), (-2.44, .98)] + tops, s, paint)
        B = arc(YR, .46, .575, 22, 158); panel([(1.045, .655), *reversed(B), (2.30, .70), (2.655, .76), (2.655, 1.250), (1.045, 1.250)], s, paint)
        panel([(-1.02, .560), (1.02, .560), (1.02, .632), (-1.02, .632)], s, black, off=-.012)
        # flares
        for y in (YF, YR): R = arc(y, .46, .640, 14, 166, 18); r = arc(y, .46, .565, 14, 166, 18); o = [[skin(s, *p, .004), skin(s, *p, .040) * 1.0, skin(s, *q, .046), skin(s, *q, -.03)] for p, q in zip(R, r)]; loft(o, black, bev=0, angle=50); [cyl(skin(s, *arc(y, .46, .605, a, a, 1)[0], .043), .010, .008, 'x', gun, seg=6, bev=.002) for a in range(25, 160, 22)]
        # what shows through the gaps between the doors
        for y0, y1, z1 in ((-1.00, -.925, 1.215), (.012, .122, 1.79), (1.010, 1.075, 1.215)): loft([[skin(s, y, z, -.026) for y in (y0, y1)] for z in [.60 + (z1 - .60) * i / 14 for i in range(15)]], rubber, angle=60)
        # doors
        for nm, P, O, R in (('door_f', [(-.960, .640), (.060, .640), (.060, 1.214), (-.960, 1.214)], [(-.945, 1.216), (.062, 1.216), (.062, 1.784), (-.310, 1.767), (-.415, 1.712)], (.02, .02, .045, .10, .06)), ('door_r', [(.072, .640), (1.030, .640), (1.030, 1.214), (.072, 1.214)], [(.074, 1.216), (.893, 1.216), (.813, 1.712), (.742, 1.771), (.074, 1.785)], (.02, .02, .10, .06, .045))):
            n = nm + ('l' if s > 0 else 'r'); m = sum(p[0] for p in P) / 4; h = P[1][0] - .165; hz = 1.030; H = rr(h, hz, .190, .076, .024); panel(soft(P, .016, 2), s, paint, n, holes=[H], bev=.0045, off=.001, rows=[.70, .77, .84, .91, .980, hz, 1.080, 1.098, 1.114, 1.17], more=(h - .115, h + .115))
            # window: painted frame, rubber channel, glass
            O = dense(soft(O, list(R))); trim(O, s, ((0, -.030), (0, -.004), (.004, .001), (.026, .001), (.030, -.003), (.030, -.012)), paint, n); trim(O, s, ((.026, -.004), (.029, .0035), (.036, .0035), (.041, -.004), (.043, -.014), (.041, -.030), (.0, -.030)), rubber, n); panel(inset(O, .038), s, glass, n, .004, -.014, 0)
            x = P[1][0] if nm[-1] == 'f' else P[0][0]; e = -1 if nm[-1] == 'f' else 1; panel([(x + e * a, z) for a, z in ((.003, 1.245), (.030, 1.245), (.030, 1.735), (.003, 1.735))][::e], s, black, n, .004, .0035, .0015)        # black tape on the middle post
            loft([[skin(s, y, z, o) for z, o in ((1.203, .001), (1.207, .009), (1.222, .012), (1.236, .008), (1.247, .003), (1.250, -.012))] for y in [P[0][0] + .006 + (P[1][0] - P[0][0] - .012) * i / 4 for i in range(5)]], rubber, n, cap=True, angle=50)
            panel(soft([(P[0][0] + .035, .672), (P[1][0] - .035, .672), (P[1][0] - .035, .750), (P[0][0] + .035, .750)], .014, 2), s, black, n, .012, .011, .005)
            panel([(P[0][0] + .03, .68), (P[1][0] - .03, .68), (P[1][0] - .03, 1.21), (P[0][0] + .03, 1.21)], s, cloth, n, .02, -.045, .006, ()); box(skin(s, m, 1.02, -.085), (.05, .30, .035), black, n)
            # handle: pressed cup, grip on two feet, lock below
            C = [(1.0, 1.0, .000), (.97, .93, -.010), (.90, .80, -.024), (.70, .45, -.030)]; loft([[skin(s, h + (y - h) * a, hz + (z - hz) * b, o) for y, z in H + H[:1]] for a, b, o in C] , paint, n, angle=60); add(mesh([skin(s, h + (y - h) * .70, hz + (z - hz) * .45, -.030) for y, z in H], [tuple(range(len(H)))]), paint, n)
            G_ = []
            for y, o, w, t_ in ((-.108, .000, .030, .004), (-.104, .010, .036, .010), (-.082, .019, .036, .015), (-.045, .025, .031, .015), (0, .027, .029, .015), (.045, .025, .031, .015), (.082, .019, .036, .015), (.104, .010, .036, .010), (.108, .000, .030, .004)):
                c0 = skin(s, h + y, hz + .004, o); G_.append([c0 + Vector((s * math.copysign(abs(math.cos(a)) ** .6, math.cos(a)) * t_ / 2, 0, math.copysign(abs(math.sin(a)) ** .6, math.sin(a)) * w / 2)) for a in [2 * math.pi * k / 12 for k in range(12)]])
            loft(G_, black, n, cap=True, closed=True, angle=60); [cyl(skin(s, h + d, hz + .004, .003), .017, .020, 'x', black, n, 10, .003) for d in (-.098, .098)]
            if nm[-1] == 'f': k = skin(s, h + .070, .955, .002); cyl(k, .0165, .007, 'x', black, n, 18, .003); cyl(k + Vector((s * .003, 0, 0)), .0115, .007, 'x', zinc, n, 16, .002); box(k + Vector((s * .0068, 0, 0)), (.0015, .0032, .012), rubber, n, 0)
        # frame of the greenhouse: A pillar, roof rail, C pillar in one, and a black B pillar
        T_ = soft([(-1.085, 1.212), (-.440, 1.772), (-.34, 1.806), (.10, 1.828), (.76, 1.815), (.86, 1.765), (1.030, 1.224)], [0, .05, .14, .2, .12, .10, 0], 4); I_ = soft([(.905, 1.214), (.825, 1.722), (.752, 1.782), (.05, 1.797), (-.312, 1.780), (-.425, 1.724), (-.985, 1.212)], [0, .10, .06, .1, .10, .06, 0], 4)
        panel(T_ + I_, s, paint, off=0., bev=.005); panel([(.040, 1.225), (.092, 1.225), (.092, 1.790), (.040, 1.790)], s, black, off=-.022, bev=.003)
        Q = dense(I_, .10); A_, B_ = inset(Q, -.010), inset(Q, .032); loft([[skin(s, *A_[i % len(Q)], -.012), skin(s, *A_[i % len(Q)], -.030), skin(s, *B_[i % len(Q)], -.032)] for i in range(len(Q) + 1)], rubber, angle=50)        # door seal
        lip = [T_[0]] + [p for p in T_[1:-1]] + [T_[-1]]; tube([skin(s, y, z, .002) + Vector((0, 0, .001)) for y, z in lip], .0065, paint, fil=0, seg=6)                          # rain gutter
        loft([[ws(s, v, .002), (ws(s, v, .002) + skin(s, -1.085 + .645 * v, 1.212 + .560 * v, -.004)) / 2 + Vector((0, -.006, .006)), skin(s, -1.085 + .645 * v, 1.212 + .560 * v, -.004)] for v in [i / 6 for i in range(7)]], paint)      # front face of the A pillar
        tube([skin(s, -.20, 1.822, -.055), skin(s, -.16, 1.862, -.065), skin(s, .62, 1.866, -.065), skin(s, .66, 1.822, -.055)], .014, black, fil=.04, seg=8); [box(skin(s, y, 1.838, -.060), (.030, .060, .030), black, bev=.008) for y in (-.19, .23, .65)]
        # step
        tube([(s * .80, -.95, .56), (s * .97, -.84, .50), (s * .97, .84, .50), (s * .80, .95, .56)], .034, steel, fil=.10, seg=12); [box((s * .97, y, .533), (.075, .42, .010), rubber, bev=.003) for y in (-.45, .45)]; [box((s * .70, y, .53), (.50, .05, .04), steel) for y in (-.6, 0, .6)]
        # mirror, on the front door
        n = 'door_fl' if s > 0 else 'door_fr'; p = skin(s, -.80, 1.27); panel(soft([(-.905, 1.243), (-.715, 1.243), (-.715, 1.300), (-.742, 1.388)], [.01, .012, .02, .02], 2), s, black, n, .016, .010, .004, ()); c = p + Vector((s * .205, 0, .07))
        loft([[p + Vector((s * x, y + .038 * math.cos(a) * k, z + .030 * math.sin(a) * k)) for a in [2 * math.pi * i / 10 for i in range(10)]] for x, y, z, k in ((-.004, .01, .005, 1.25), (.012, .008, .008, 1.0), (.050, 0, .022, .72), (.090, -.008, .040, .75), (.125, -.012, .050, .9))], black, n, closed=True, cap=True, angle=60)
        loft([[c + Vector((s * x * a, y, z * b)) for x, z in rr(0, 0, 1, 1, .30, 4)] for a, b, y in ((.180, .166, .034), (.186, .172, .050), (.196, .182, .053), (.208, .194, .047), (.212, .200, .020), (.204, .192, -.018), (.176, .164, -.046), (.120, .112, -.060), (.050, .045, -.064))], black, n, closed=True, cap=True, angle=50)
        V = [(x * .183, z * .169) for x, z in rr(0, 0, 1, 1, .30, 4)]; prism([(c.x + s * x, c.z + z) for x, z in V], 'y', c.y + .036, c.y + .0405, mir, n, 0); box(c + Vector((s * .010, -.0590, -.028)), (.100, .012, .016), amber, n, .004)
        # tail lamp and bed corner
        box((s * .862, 2.655, 1.02), (.105, .050, .400), rubber, bev=.014); box((s * .866, 2.676, 1.10), (.082, .030, .190), tail, bev=.012, seg=3); box((s * .866, 2.676, .955), (.082, .030, .070), amber, bev=.010); box((s * .866, 2.676, .872), (.082, .030, .060), lamp, bev=.010); box((s * .862, 2.640, .755), (.105, .040, .11), paint, bev=.010)
        # bed
        box((s * .745, 1.85, 1.02), (.030, 1.60, .46), liner, bev=.006); loft([[(s * .735, y, 1.252), (s * .765, y, 1.272), (s * (X(y, 1.24) + .004), y, 1.268), (s * (X(y, 1.24) + .006), y, 1.235)] for y in (1.04, 1.5, 2.0, 2.4, 2.66)], black); box((s * .64, YR, .93), (.20, .95, .27), liner, bev=.04)
        # head lamp: two stacked squares beside a slim upright light
        box((s * .690, -2.478, .905), (.30, .10, .235), black, bev=.018, r=rot('Z', s * 9), seg=2)
        for z in (.955, .855): q = Vector((s * .665, -2.527, z)); lathe([(.010, .054), (-.006, .052), (-.008, .046), (.004, .043)], q, 'y', zinc, seg=20); lathe([(.004, .044), (-.004, .036), (-.009, .020), (-.011, 0)], q, 'y', lamp, seg=20)
        box((s * .775, -2.505, .905), (.036, .024, .185), lamp, bev=.010, r=rot('Z', s * 16)); box((s * .828, -2.462, .905), (.030, .060, .185), amber, bev=.010, r=rot('Z', s * 28))
    mirror(side)
    # --- bonnet
    S = []
    for k in range(13):
        t = k / 12; y = -2.47 + 1.42 * t; row = []; e = ft(y)
        for i in range(25): u = -1 + i / 12; a = abs(u); b = .052 * (1 - a ** 5) * min(1, .35 + t * 3) + (.024 if a < .42 else .012 if a < .52 else 0) * min(1, t * 6); row.append((u * (X(y, e - .02) - .002), y + .10 * a ** 4 * (1 - t) ** 3 - .05 * (1 - a * a) * (1 - t) ** 4 + .055 * a * a * t ** 6 * -1, e + b))
        S.append([(-X(y, e) + .012, row[0][1], e - .035)] + row + [(X(y, e) - .012, row[-1][1], e - .035)])
    loft(S, paint, 'hood', angle=30); loft([[(x * .985, y, z - .022) for x, y, z in s_] for s_ in S], dark, 'hood'); mirror(lambda s: box((s * .56, -1.42, ft(-1.42) + .052), (.13, .30, .014), black, 'hood', .006, r=rot('X', 4)))
    box((0, -1.06, 1.205), (1.60, .20, .020), black, bev=.006, r=rot('X', 6)); [box((-.70 + .05 * i, -1.075, 1.219), (.030, .11, .006), rubber, bev=0, r=rot('X', 6)) for i in range(29)]; box((0, -1.02, 1.00), (1.62, .05, .60), dark)
    # --- face
    prism([(-.80, .72), (.80, .72), (.83, 1.01), (-.83, 1.01)], 'y', -2.42, -2.47, dark, bev=.01); box((0, -2.515, 1.010), (1.50, .06, .038), black, bev=.014, seg=3); box((0, -2.505, .775), (1.08, .06, .040), black, bev=.012); box((0, -2.535, .905), (1.05, .040, .050), paint, bev=.014, seg=3)
    for i in range(13): x = -.48 + .08 * i; [box((x + .02 * (z > .9), -2.490, z), (.016, .05, .085), black, bev=0, r=rot('Y', 24 if z > .9 else -24)) for z in (.965, .845)]
    prism([(-.94, .60), (-.80, .50), (.80, .50), (.94, .60), (.93, .745), (-.93, .745)], 'y', -2.68, -2.46, steel, bev=.018); mirror(lambda s: [box((s * .90, -2.42, .665), (.10, .34, .13), steel, bev=.018), box((s * .62, -2.686, .625), (.15, .016, .070), black, bev=.006), box((s * .62, -2.694, .625), (.115, .012, .042), lamp, bev=.004)]); tube([(-.46, -2.60, .74), (-.40, -2.64, .98), (.40, -2.64, .98), (.46, -2.60, .74)], .027, steel, fil=.10, seg=12); box((0, -2.688, .625), (.50, .014, .09), rubber, bev=.006); [cyl((0, -2.69, z), .013, .46, 'x', gun, seg=10) for z in (.60, .65)]
    prism([(-.90, .60), (-.78, .53), (.78, .53), (.90, .60), (.90, .695), (-.90, .695)], 'y', 2.68, 2.84, steel, bev=.014); box((0, 2.76, .700), (1.30, .13, .010), rubber, bev=.003); box((0, 2.84, .60), (.09, .08, .09), gun)
    def shackle(x, y, d): box((x, y + d * .02, .59), (.022, .07, .085), orange); tube([(x - .032, y + d * .05, .605), (x - .040, y + d * .075, .565), (x - .030, y + d * .085, .515), (x + .030, y + d * .085, .515), (x + .040, y + d * .075, .565), (x + .032, y + d * .05, .605)], .012, orange, fil=.03, seg=8); cyl((x, y + d * .05, .605), .011, .11, 'x', gun, seg=8)
    for s in (-1, 1): shackle(s * .40, 2.84, 1); shackle(s * .36, -2.68, -1)
    # --- roof, glass, cab back
    RP = soft([(-.468, 1.762), (-.34, 1.806), (.10, 1.829), (.76, 1.816), (.872, 1.758)], [0, .14, .2, .12, 0], 4, False); S = [[(x * (X(y, z) - .002), y, z + d) for x, d in ((-1.0, -.004), (-.985, .004), (-.93, .016), (-.6, .028), (-.3, .034), (0, .036), (.3, .034), (.6, .028), (.93, .016), (.985, .004), (1.0, -.004))] for y, z in RP]; loft(S, paint, 'roof'); loft([[(x * .985, y, z - .025) for x, y, z in s_] for s_ in S[::2]], liner, 'roof'); [box((x, .20, 1.861), (.05, .90, .010), paint, 'roof', .004) for x in (-.38, 0, .38)]
    loft([[ws(-1 + i / 6, v / 4.2) for i in range(13)] for v in range(5)], glass, 'windshield'); tube([ws(u, v, .004) for u, v in [(-1 + i / 5, 0) for i in range(11)] + [(1 - i / 5, .955) for i in range(11)]], .014, rubber, 'windshield', .03, 6, True, 2)
    for u, d in ((.62, -1), (-.10, -1)): a = ws(u, -.02, .02); b = ws(u + d * .62, .06, .016); cyl(a, .018, .02, 'z', black, seg=10); tube([a, (a + b) / 2 + Vector((0, -.012, .012)), b], .007, black, fil=0, seg=6)
    box((0, .985, .955), (1.66, .045, .54), paint, bev=.012); rw = [(-.66, .955, 1.26), (.66, .955, 1.26), (.60, .865, 1.72), (-.60, .865, 1.72)]; add(mesh(rw, [(0, 1, 2, 3)]), glass, 'glass'); tube(rw, .016, rubber, 'glass', .06, 8, True)
    prism([(-.80, 1.225), (.80, 1.225), (.72, 1.79), (-.72, 1.79)], 'y', 0, .001, paint, bev=0); o = PARTS.pop(); bpy.data.objects.remove(o)
    loft([[(q[0] * k + c[0], q[1], q[2])for q, k, c in ((rw[i], 1, (0, 0)), (((-.80, .985, 1.225), (.80, .985, 1.225), (.715, .862, 1.780), (-.715, .862, 1.780))[i], 1, (0, 0)))] for i in (0, 1, 2, 3, 0)], paint, angle=20)
    # --- bed and tailgate
    box((0, 1.85, .795), (1.50, 1.62, .025), liner); [box((-.45 + .15 * i, 1.85, .812), (.05, 1.56, .012), liner, bev=.004) for i in range(7)]; box((0, 1.055, 1.02), (1.50, .030, .46), liner)
    t = 'tailgate'; box((0, 2.640, 1.005), (1.610, .050, .490), paint, t, .014, seg=3); box((0, 2.668, 1.215), (1.56, .020, .050), black, t, .008); box((0, 2.668, .985), (1.10, .014, .20), paint, t, .010); box((0, 2.672, 1.130), (.24, .018, .070), rubber, t, .010); box((0, 2.684, 1.140), (.18, .014, .024), black, t, .006); box((0, 2.612, 1.00), (1.46, .012, .42), liner, t); box((0, 2.672, .83), (.34, .012, .13), rubber, t, .006)
    # --- rack over the bed with two recovery boards and two water cans
    r = 'bed_rack'; mirror(lambda s: [tube([(s * .80, 1.14, 1.27), (s * .78, 1.16, 1.60), (s * .78, 2.48, 1.60), (s * .80, 2.50, 1.27)], .021, steel, r, .07), tube([(s * .785, 1.16, 1.43), (s * .785, 2.48, 1.43)], .013, steel, r, seg=8), [tube([(s * .80, y, 1.27), (s * .78, y, 1.60)], .015, steel, r, seg=8) for y in (1.6, 2.04)], [box((s * .797, y, 1.280), (.075, .085, .010), steel, r, .003) for y in (1.145, 1.6, 2.04, 2.495)], [cyl((s * .797, y + d, 1.287), .008, .008, 'z', zinc, r, 6, .001) for y in (1.145, 2.495) for d in (-.030, .030)]])
    for y in (1.18, 1.62, 2.04, 2.46): tube([(-.78, y, 1.60), (.78, y, 1.60)], .017, steel, r)
    def sheet(poly, holes, at, t, mat, bev):
        """flat plate with holes; at(a, b, d): plate coordinates and depth to world"""
        bm = bmesh.new()
        for loop in (poly, *holes): v = [bm.verts.new((*p, 0)) for p in loop]; [bm.edges.new((a, b)) for a, b in zip(v, v[1:] + v[:1])]
        bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bm.edges[:], normal=(0, 0, 1)); bmesh.ops.join_triangles(bm, faces=bm.faces[:], angle_face_threshold=.1, angle_shape_threshold=3.1); top = {v for v in bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])['geom'] if isinstance(v, bmesh.types.BMVert)}
        for v in bm.verts: v.co = at(v.co.x, v.co.y, t if v in top else 0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('p'); bm.to_mesh(me); bm.free(); add(me, mat, r, bev, 1)
    # side plates with slots to strap things to
    for s in (-1, 1): sheet(rr(1.38, 1.440, .40, .28, .02, 2), [rr(1.38 + .118 * i, 1.440 + .066 * j, .082, .024, .011, 2) for i in (-1, 0, 1) for j in (-1, 0, 1)], lambda a, b, d: Vector((s * (.803 + d), a, b)), .005, steel, 0)
    # traction boards: moulded plastic, shovel nose, hand holes at both ends, rows of teeth
    BX, BY, L_ = .40, 1.82, 1.18
    def recovery(z, teeth):
        out = soft([(-.115, -L_ / 2), (.115, -L_ / 2), (.165, -L_ / 2 + .10), (.165, L_ / 2 - .10), (.115, L_ / 2), (-.115, L_ / 2), (-.165, L_ / 2 - .10), (-.165, -L_ / 2 + .10)], .035, 2); at = lambda a, b, d: Vector((BX + a, BY + b, z + d + .018 * max(0, (abs(b) - .47) / .12) ** 2)); slots = [rr(0, e * (L_ / 2 - .055), .120, .034, .016, 2) for e in (-1, 1)] + [rr(q * .088, e * .415, .060, .026, .012, 2) for q in (-1, 1) for e in (-1, 1)]
        sheet(out, slots, at, .010, board, .002); P = inset(out, .004); n = len(P); loft([[at(*q, d) for q, d in ((out[i % n], .006), (out[i % n], .023), (inset(out, .013)[i % n], .023), (inset(out, .017)[i % n], .009))] for i in range(n + 1)], board, r)
        for x in (-.125, 0, .125): box((BX + x, BY, z + .014), (.012, .74, .014), board, r, 0)
        if not teeth: return
        for i in range(12):
            for x in (-.094, -.0625, -.031, .031, .0625, .094): box((BX + x + (.006 if i % 2 else -.006), BY - .352 + .064 * i, z + .019), (.021, .030, .022), board, r, 0, taper=(.45, .5))
    recovery(1.626, False); recovery(1.656, True)
    for y in (1.44, 2.20): tube([(BX - .186, y, 1.600), (BX - .184, y, 1.684), (BX + .184, y, 1.684), (BX + .186, y, 1.600)], .004, web, r, .02, 4, n=2); [box((BX + x, y, z), d, web, r, 0) for x, z, d in ((0, 1.687, (.350, .034, .003)), (-.187, 1.645, (.003, .034, .084)), (.187, 1.645, (.003, .034, .084)))]; box((BX + .110, y, 1.691), (.046, .046, .010), zinc, r, .003)
    def can(s, y):
        """20 litre water can, standing in a tray and strapped to the rack"""
        x = s * .868; ring = lambda w, d, z, q=.034: [(x + a, y + b, z) for a, b in rr(0, 0, w, d, q, 3)]
        loft([ring(.090, .285, 1.284), ring(.112, .308, 1.290), ring(.124, .320, 1.304), ring(.124, .320, 1.340), ring(.114, .310, 1.348), ring(.114, .310, 1.388), ring(.124, .320, 1.396), ring(.124, .320, 1.424), ring(.114, .310, 1.432), ring(.114, .310, 1.472), ring(.124, .320, 1.480), ring(.124, .320, 1.532), ring(.114, .306, 1.558), ring(.086, .270, 1.572)], canm, r, closed=True, cap=True, angle=30)
        for d in (-.030, .030): tube([(x + d, y - .115, 1.562), (x + d, y - .085, 1.612), (x + d, y + .040, 1.612), (x + d, y + .062, 1.566)], .0095, canm, r, .02, 7, n=2)
        cyl((x, y + .115, 1.578), .030, .030, 'z', canm, r, 14, .002); cyl((x, y + .115, 1.600), .026, .026, 'z', rubber, r, 12, .004); [box((x, y, z), (.134, .012, .012), steel, r, 0) for z in (1.278,)]
        [box(c_, d_, steel, r, .002) for c_, d_ in (((x + s * .0665, y, 1.300), (.005, .335, .044)), ((x, y - .166, 1.300), (.134, .005, .044)), ((x, y + .166, 1.300), (.134, .005, .044)))]; box((x + s * .0640, y, 1.505), (.0035, .326, .032), web, r, 0); [box((x, y + e * .1620, 1.505), (.130, .0035, .032), web, r, 0) for e in (-1, 1)]; box((x + s * .067, y + .06, 1.505), (.008, .040, .042), zinc, r, .002)
    can(1, 2.26); can(1, 1.82)
    # --- snorkel on the right
    tube([skin(-1, -1.42, 1.10, .0), skin(-1, -1.30, 1.13, .055), skin(-1, -1.06, 1.21, .055), skin(-1, -.44, 1.755, .050), skin(-1, -.40, 1.90, .035)], .040, black, fil=.10, seg=12); p = skin(-1, -.42, 1.955, .035); box(p, (.105, .12, .13), black, bev=.03, seg=3); box(p + Vector((0, -.062, 0)), (.078, .008, .095), rubber); box(skin(-1, -1.42, 1.09, .005), (.03, .20, .10), black, bev=.012)
    tube([(.62, -1.18, 1.21), (.66, -1.08, 1.98)], lambda t: .005 - .003 * t, black, seg=6)
    # --- cabin: seats, bench, dash
    c = 'cabin'
    def fs(s):
        x = s * .40; lean = Matrix.Translation((x, .10, .95)) @ rot('X', -13); pad(lean, .50, .64, .13, seat, c, .038); pad(Matrix.Translation((x, -.56, .93)) @ rot('X', -90), .52, .54, .13, seat, c, .030); pad(Matrix.Translation((x, .125, 1.555)) @ rot('X', -9), .27, .17, .085, cloth, c, .012, 16); [tube([(x + q * .06, .085, 1.50), (x + q * .06, .11, 1.60)], .006, zinc, c, seg=6) for q in (-1, 1)]; box((x, -.28, .80), (.40, .44, .16), black, c)
        pad(Matrix.Translation((x, .40, .93)) @ rot('X', -90), .62, .48, .15, seat, c, .012); pad(Matrix.Translation((x, .80, .96)) @ rot('X', -10), .62, .56, .12, seat, c, .014); pad(Matrix.Translation((x, .895, 1.505)) @ rot('X', -10), .25, .15, .07, cloth, c, .008, 14)
        # belt from the middle post, sun visor, grab handle
        b = [Vector((s * .745, .070, 1.66)), Vector((s * .800, .085, 1.22)), Vector((s * .800, .085, .78))]; loft([[p + Vector((0, d, 0)) for d in (-.023, .023)] for p in b], web, c); box(b[0] + Vector((0, 0, .02)), (.018, .050, .070), black, c, .006); box((x, -.372, 1.742), (.40, .150, .016), cloth, c, .006, r=rot('X', 14)); tube([(s * .715, -.56, 1.57), (s * .690, -.53, 1.565), (s * .670, -.41, 1.655), (s * .690, -.38, 1.70)], .010, black, c, .02, 6)
    mirror(fs); box((0, .1, .70), (1.62, 1.75, .03), liner, c); box((0, -.28, .88), (.20, .90, .26), black, c, .04, seg=3); tube([(0, -.48, 1.0), (0, -.44, 1.13)], .012, gun, c); cyl((0, -.44, 1.14), .026, .05, 'z', black, c, 12)
    loft([[(x, y, z + .035 * math.exp(-((x - .40) / .22) ** 4) * k) for y, z, k in ((-1.00, 1.215, 0), (-.80, 1.215, 1), (-.72, 1.185, 1), (-.70, 1.08, 0), (-.76, .92, 0), (-.92, .84, 0))] for x in [-.80 + .1 * i for i in range(17)]], black, c, angle=40); box((0, -.715, 1.17), (.27, .020, .16), rubber, c, .008); box((0, -.703, 1.17), (.235, .004, .125), plain('Screen', (.015, .018, .022), .15), c, 0); [box((x, -.708, 1.13), (.14, .016, .05), rubber, c, .008) for x in (-.62, -.24, .22, .66)]
    M = Matrix.Translation((.40, -.56, 1.17)) @ rot('X', 64); tube([M @ Vector((.185 * math.cos(t), .185 * math.sin(t), 0)) for t in [i * math.pi / 15 for i in range(30)]], .0155, rubber, c, 0, 8, True); [tube([M @ Vector((0, 0, -.02)), M @ Vector((.18 * math.cos(t), .18 * math.sin(t), 0))], .013, black, c, seg=8) for t in (0, math.pi, -math.pi / 2)]; box(M @ Vector((0, 0, -.015)), (.13, .10, .045), black, c, .02, r=rot('X', 64)); tube([M @ Vector((0, 0, 0)), M @ Vector((0, 0, -.30))], .028, black, c); box((0, -.46, 1.70), (.23, .03, .07), black, c, .015)

PIV = dict(door_fl=(.90, -.955, .64), door_fr=(-.90, -.955, .64), door_rl=(.90, .077, .64), door_rr=(-.90, .077, .64), tailgate=(0, 2.640, .765), hood=(0, -1.06, 1.20))
def unwrap(size):
    """more of the picture for what the player swims up to (driver's door, window frames, load), less for the far side and the underside"""
    for o in PARTS:
        me = o.data; [me.uv_layers.remove(u) for u in list(me.uv_layers)]; me.uv_layers.new(name='UVMap')
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in PARTS]; bpy.context.view_layer.objects.active = PARTS[0]; edit = lambda: (bpy.ops.object.mode_set(mode='EDIT'), bpy.ops.mesh.select_all(action='SELECT'), bpy.ops.uv.select_all(action='SELECT'))
    edit(); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=.3, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    for o in PARTS:
        n = o.name.split('.')[0]; P = np.array([v.co for v in o.data.vertices]); lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; near = c[0] > .1 or n in ('roof', 'tailgate', 'windshield')
        k = 1.9 if n == 'door_fl' else 1.35 if n in ('door_rl', 'bed_rack') else .42 if hi[2] < .62 or o.data.materials[0].name == 'under' else 1.15 if n == 'cabin' and near else .75 if n == 'cabin' else 1.3 if near and hi[2] > 1.2 else .95 if n != 'body' or hi[2] > 1. else .7
        u = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers[0].data.foreach_get('uv', u); o.data.uv_layers[0].data.foreach_set('uv', u * k); a = o.data.attributes.new('keep', 'INT', 'FACE'); a.data.foreach_set('value', [int(n in ('door_fl', 'door_rl', 'bed_rack', 'roof') or n == 'body' and hi[2] > 1.4 and c[0] > 0)] * len(o.data.polygons))
    edit(); bpy.ops.uv.pack_islands(margin=2.5 / size, rotate=True, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
def lighter(J, near, far):
    """copy for a distance: the driver's side keeps more of its triangles"""
    out = []
    for keep, q in ((1, near), (0, far)):
        o = J.copy(); o.data = J.data.copy(); bpy.context.scene.collection.objects.link(o); v = np.empty(len(o.data.polygons), int); o.data.attributes['keep'].data.foreach_get('value', v); bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if v[f.index] != keep], context='FACES'); bm.to_mesh(o.data); bm.free()
        d = o.modifiers.new('d', 'DECIMATE'); d.ratio = q; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d'); out.append(o)
    [o.select_set(True) for o in out]; bpy.ops.object.join(); o = bpy.context.object; o['names'] = J['names']
    bpy.ops.mesh.customdata_custom_splitnormals_clear(); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))        # the old normals no longer fit the bigger triangles
    return o

PIV = dict(door_fl=(.90, -.955, .64), door_fr=(-.90, -.955, .64), door_rl=(.90, .077, .64), door_rr=(-.90, .077, .64), tailgate=(0, 2.640, .765), hood=(0, -1.06, 1.20))
if __name__ == '__main__':
    n = 'pickup_body'; SIZE = int(os.environ.get('SIZE', 2048)); KEEP = f'{W}/{n}.blend'
    if '--again' in sys.argv:       # only write the files again: packing differs from run to run, so the baked pictures fit this saved mesh and no other
        bpy.ops.wm.open_mainfile(filepath=KEEP); J = next(o for o in bpy.data.objects if 'names' in o); MATS.update({m.name: dict(m=m, slot=m.get('slot')) for m in bpy.data.materials})
    else:
        reset(); pickup(); from collections import Counter; C = Counter()
        for o in PARTS: C[o.name.split('.')[0]] += tri(o.data)
        print('tris', sum(C.values()), dict(C), flush=True)
        if LOOK: sys.exit()
        unwrap(SIZE); J = bake(list(PARTS), n, SIZE, uv=False, quality=86, margin=4); bpy.ops.wm.save_as_mainfile(filepath=KEEP)
    a = dict(pivots=PIV, tints={'Paint': GREY}, double=('Trim', 'Paint')); P = f'{OUT}/vehicles/{n}'
    import cv2; [cv2.imwrite(f'{W}/{n}_far_{t}.jpg', cv2.resize(cv2.imread(f'{W}/{n}_{t}.jpg'), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92]) for t in ('c', 'n', 'orm')]
    info = {n: write(P + '.glb', J, n, **a)}; info[n]['tris_mid'] = write(P + '_mid.glb', lighter(J, .42, .21), n, decimate=.9999, **a)['tris']; info[n]['tris_far'] = write(P + '_far.glb', lighter(J, .095, .069), n + '_far', decimate=.9999, **a)['tris']
    info[n].update(pivots={k: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)] for k, v in PIV.items()}); json.dump(info, open(f'{W}/info_pickup.json', 'w'))
