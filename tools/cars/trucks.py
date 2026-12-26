"""Taiwanese street work trucks of our own design (#339; no real make, badge or plate): shared cab-over shell, chassis and wheels, one function per truck.
  WORK=<scratch> python3 tools/cars/trucks.py <shelf folder> <name> [--look | --again]      names: see TRUCKS and WHEELS at the end
  WORK=<scratch> python3 tools/cars/trucks.py <shelf folder> --index       adds the finished ones to index.json
--look only builds and takes quick pictures, --again writes the files from the saved bake. Wheels are files of their own; each body has empty nodes `wheel_*` that carry place, turn and scale."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'offroad'))
import pickup as PK
from kit import *
from functools import lru_cache
import kit
def box(*a, seg=1, **k): return kit.box(*a, seg=seg, **k)
soft, rr, dense, inset, pad, arc = PK.soft, PK.rr, PK.dense, PK.inset, PK.pad, PK.arc
OUT = sys.argv[1]; V3 = Vector; V = 'vehicles/cars'
TURN = {}       # pivots found while building
WHEEL = {}      # name of the empty node -> (x, y, z, turned, scale)

# ---------- surfaces ----------
def split(g, v): s = g.n('ShaderNodeSeparateXYZ'); g.L.new(v, s.inputs[0]); return s.outputs
def worn(dirt=1., top=1.0, seams=()):
    """city dirt on white paint: thin film, rain runs under edges, road spray from below"""
    def fn(g, c, r, me, b):
        p, n = split(g, g.pos), split(g, g.nrm); wall = g.m('SUBTRACT', 1., g.step(n[2], .35, .8))
        film = g.m('MULTIPLY', g.step(g.noise(2.2, 7, .65), .42, .74), .16 * dirt); c = g.mix(film, c, (.50, .47, .41)); r = g.m('ADD', r, g.m('MULTIPLY', film, 1.1))
        run = g.m('MULTIPLY', g.m('MULTIPLY', g.step(g.noise(11, 5, .65, stretch=(1, 1, .04)), .54, .72), wall), .26 * dirt); c = g.mix(run, c, (.36, .33, .28)); r = g.m('ADD', r, g.m('MULTIPLY', run, .5))
        low = g.m('SUBTRACT', 1., g.step(p[2], .34, top)); f = g.step(g.m('ADD', g.m('MULTIPLY', low, .85), g.m('MULTIPLY', g.m('SUBTRACT', g.noise(6, 9, .7), .5), 1.0)), .38, .95); spots = g.m('MULTIPLY', g.step(g.noise(52, 3, .6), .65, .71), g.m('MULTIPLY', low, .6)); f = g.m('MULTIPLY', g.m('MAXIMUM', f, spots), .74 * dirt, clamp=True)
        c = g.mix(f, c, g.mix(g.noise(24, 6, .65), (.17, .155, .13), (.36, .33, .28))); r = g.m('ADD', g.m('MULTIPLY', r, g.m('SUBTRACT', 1., f)), g.m('MULTIPLY', f, .72), clamp=True)
        for z in seams: k = g.m('SUBTRACT', 1., g.step(g.m('ABSOLUTE', g.m('SUBTRACT', p[2], z)), .0015, .004)); c = g.mix(g.m('MULTIPLY', k, .7), c, (.05, .05, .05))
        return c, r, me, g.m('ADD', b, g.m('MULTIPLY', f, .0006))
    return fn
def sewn(g, c, r, me, b):
    s = split(g, g.pos); q = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', s[0], .085)), .5)); k = g.m('SUBTRACT', 1., g.step(q, 0., .09)); return g.mix(g.m('MULTIPLY', k, .5), c, (.014, .014, .015)), r, me, g.m('SUBTRACT', b, g.m('MULTIPLY', k, .005))
def checker(g, c, r, me, b):
    """raised lozenges of tread plate, on what faces up"""
    p, n = split(g, g.pos), split(g, g.nrm); h = None
    for sg, o in ((1, 0.), (-1, .5)):
        u = g.m('ADD', g.m('MULTIPLY', g.m('ADD', p[0], g.m('MULTIPLY', p[1], sg)), 14.), o); w = g.m('ADD', g.m('MULTIPLY', g.m('SUBTRACT', p[0], g.m('MULTIPLY', p[1], sg)), 14.), o)
        a = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', u), .5)); e = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', w), .5)); q = g.m('MULTIPLY', g.m('SUBTRACT', 1., g.step(a, .26, .36)), g.m('SUBTRACT', 1., g.step(e, .05, .12))); h = q if h is None else g.m('MAXIMUM', h, q)
    h = g.m('MULTIPLY', h, g.step(n[2], .6, .9)); return g.mix(g.m('MULTIPLY', h, .5), c, g.mix(1., c, (1.9, 1.9, 1.9), 'MULTIPLY')), g.m('SUBTRACT', r, g.m('MULTIPLY', h, .15)), me, g.m('ADD', b, g.m('MULTIPLY', h, .003))
def tape(g, c, r, me, b):
    """red and white reflective tape"""
    p = split(g, g.pos); q = g.m('GREATER_THAN', g.m('FRACT', g.m('MULTIPLY', g.m('ADD', p[0], p[1]), 3.3)), .5); c = g.mix(g.m('MULTIPLY', q, 1.), c, (.52, .022, .018)); k = g.m('MULTIPLY', g.step(g.noise(16, 7, .7), .45, .7), .5); return g.mix(k, c, (.20, .18, .15)), r, me, b
M = {}
def mats(dirt=1., top=1.0, tread=False):
    s = surface; M.clear()
    M['paint'] = s('paint', (.84, .84, .83), .30, 0., 'Paint', chips=.05, rust=(.24, .10, .045), vary=.05, fn=worn(dirt, top)); M['plastic'] = s('plastic', (.030, .031, .033), .55, grain=.0002, grain_scale=600, mud=.24, mudz=(.3, 1.0)); M['black'] = s('steel_black', (.022, .023, .025), .48, .25, chips=.12, mud=.35, mudz=(.3, 1.1))
    M['rubber'] = s('rubber', (.013, .013, .013), .70, mud=.3, mudz=(.3, 1.)); M['under'] = s('under', (.030, .029, .028), .8, .2, chips=.40, mud=.55, mudz=(.4, 1.1)); M['seat'] = s('seat', (.060, .060, .064), .72, vary=.3, fn=sewn); M['cloth'] = s('cloth', (.055, .055, .058), .85, vary=.25); M['grey'] = s('grey', (.17, .17, .172), .62, vary=.15, grain=.0002, grain_scale=600)
    M['liner'] = s('liner', (.36, .355, .34), .9, vary=.2); M['zinc'] = s('zinc', (.46, .46, .45), .36, .9, chips=.05, vary=.25, mud=.35, mudz=(.3, 1.)); M['steel'] = s('steel_inox', (.60, .60, .59), .28, .95, vary=.15, mud=.25, mudz=(.3, 1.)); M['deck'] = s('deck', (.115, .118, .12), .55, .5, chips=.30, vary=.4, mud=.3, mudz=(.3, 1.6), fn=checker)
    M['hole'] = s('hole', (.006, .006, .006), .95); M['tape'] = s('tape', (.62, .61, .58), .42, fn=tape); M['plate'] = s('blank_plate', (.62, .62, .60), .45, vary=.1, mud=.4, mudz=(.3, 1.)); M['orange'] = s('orange', (.55, .13, .02), .5, chips=.25, mud=.3, mudz=(.3, 1.))
    M['glass'] = plain('Glass', (.09, .12, .12), .05, 0., .30); M['clear'] = plain('LampCover', (.80, .84, .86), .05, 0., .16); M['head'] = plain('Headlight', (.88, .90, .90), .10); M['tail'] = plain('Taillight', (.38, .012, .010), .20); M['amber'] = plain('Indicator', (.80, .25, .02), .22); M['white'] = plain('Reverse', (.80, .80, .78), .2); M['mirror'] = plain('Mirror', (.75, .78, .80), .06, 1.); M['chrome'] = plain('Reflector', (.72, .74, .76), .18, 1.)

# ---------- shapes ----------
def curve(P, w=.03):
    """(z, value) points -> smooth function"""
    a, b = [p[0] for p in P], [p[1] for p in P]; f = lru_cache(None)(lambda z: float(np.mean(np.interp([z + d * w for d in (-1, -.6, -.2, .2, .6, 1)], a, b))) if a[0] < z < a[-1] else float(np.interp(z, a, b))); return lambda z: f(round(float(z), 5))
class Shell:
    """skin of a cab. at(s, z, o): s runs round the plan from the middle of the front, past the corner and back along the side; o = height over the skin"""
    def __init__(q, yf, xs, rx, ry, crown): q.yf, q.xs, q.rx, q.ry, q.crown = curve(yf), curve(xs, .02), rx, ry, crown; q.xf = max(p[1] for p in xs) - rx; q.L = 1.571 * (rx + ry) / 2; q.K = q.xf + q.L
    def pos(q, s, z):
        a = abs(s); e = 1 if s > 0 else -1; X, Y = q.xs(z), q.yf(z)
        if a <= q.xf: u = a / q.xf; x = u * (X - q.rx); return V3((e * x, Y + q.crown * (x / X) ** 2, z))
        c = q.crown * ((X - q.rx) / X) ** 2; t = min(1, (a - q.xf) / q.L) * math.pi / 2; return V3((e * (X - q.rx + q.rx * math.sin(t)), Y + c + (q.crown - c) * math.sin(t) + q.ry * (1 - math.cos(t)) + max(0, a - q.K), z))
    def at(q, s, z, o=0.):
        p = q.pos(s, z)
        if o: e = .004; p = p + (q.pos(s + e, z) - q.pos(s - e, z)).cross(q.pos(s, z + e) - q.pos(s, z - e)).normalized() * o
        return p
    def s(q, y, z): return q.K + y - q.yf(z) - q.crown - q.ry
    def smooth(q, o, lim=.90):
        """give the corners that lie on the skin the true normal of the curve, so long panels show no facets"""
        me = o.data; C = [V3(n.vector) for n in me.corner_normals]; N = {}
        for v in me.vertices:
            x, y, z = v.co; e = 1 if x > 0 else -1
            if y > q.yf(z) + q.crown + q.ry: s = q.s(y, z)
            else:
                a, b = 0., q.K
                for _ in range(4): t = np.linspace(a, b, 9); i = min(range(9), key=lambda i: (q.pos(e * max(t[i], 1e-6), z) - v.co).length_squared); a, b = t[max(0, i - 1)], t[min(8, i + 1)]
                s = (a + b) / 2
            N[v.index] = (q.at(e * s, z, 1.) - q.pos(e * s, z)).normalized()
        me.normals_split_custom_set([N[l.vertex_index] if N[l.vertex_index].dot(C[i]) > lim else C[i] for i, l in enumerate(me.loops)]); return o
    def y(q, x, z):
        """y of the front skin at x"""
        a, X = abs(x), q.xs(z); return q.pos(a / (X - q.rx) * q.xf if a <= X - q.rx else q.xf + q.L * math.asin(min(1, (a - X + q.rx) / q.rx)) / 1.5708, z).y
    def side(q, e): return lambda y, z, o=0.: q.at(e * q.s(y, z), z, o)
def sheet(F, poly, mat, node='body', t=.02, off=0., bev=.004, holes=(), da=.22, db=.13, ca=(), cb=(), both=False, seg=2):
    """flat outline with holes, cut into a grid and bent by F(a, b, height); the back is left out where nobody sees it"""
    bm = bmesh.new()
    for loop in (poly, *holes):
        v = [bm.verts.new((p[0], p[1], 0)) for p in loop]
        for a, b in zip(v, v[1:] + v[:1]): bm.edges.new((a, b))
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bm.edges[:], normal=(0, 0, 1))
    for k, st, ex in ((0, da, ca), (1, db, cb)):
        lo, hi = min(p[k] for p in poly), max(p[k] for p in poly); n = int((hi - lo) / st) + 1
        for d in sorted({lo + (hi - lo) * i / n for i in range(1, n)} | {x for x in ex if lo + .004 < x < hi - .004}):
            c = [0, 0, 0]; c[k] = d; m = [0, 0, 0]; m[k] = 1; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=.0015, plane_co=c, plane_no=m)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:]); bmesh.ops.join_triangles(bm, faces=bm.faces[:], angle_face_threshold=.1, angle_shape_threshold=3.1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); inner = {v for v in bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])['geom'] if isinstance(v, bmesh.types.BMVert)}
    for v in bm.verts: v.co = F(v.co.x, v.co.y, off - (t if v in inner else 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if mat['slot'] and not both: bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v in inner for v in f.verts)], context='FACES')
    me = bpy.data.meshes.new('p'); bm.to_mesh(me); bm.free(); return add(me, mat, node, bev, seg)
def facing(o, F):
    """turn an open strip so that it looks away from the point F"""
    if sum(p.area * p.normal.dot(p.center - V3(F)) for p in o.data.polygons) < 0: o.data.flip_normals()
    return o
def skinstrip(S, mat, node='body', F=(0, 0, 1.), angle=45, **k): return facing(loft(S, mat, node, angle=angle, **k), F)
def trim(F, P, prof, mat, node='body', ref=None):
    """moulding round an outline; prof: (distance inwards, height)"""
    R = [inset(P, d) for d, _ in prof]; o = loft([[F(*R[k][i % len(P)], prof[k][1]) for k in range(len(prof))] for i in range(len(P) + 1)], mat, node, angle=40); c = [sum(p[k] for p in P) / len(P) for k in (0, 1)]; n = F(*c, .1) - F(*c, 0.)
    if sum(p.area * p.normal.dot(n) for p in o.data.polygons) < 0: o.data.flip_normals()
    return o
def ccw(P): return P if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) > 0 else P[::-1]
def bucket(F, P, depth, mat, node, floor=None, shrink=.02):
    """a recess: walls going in from outline P, and a floor"""
    n = len(P); Q = inset(P, shrink); o = loft([[F(*P[i % n], -.004), F(*[(a + b) / 2 for a, b in zip(P[i % n], Q[i % n])], -depth * .5), F(*Q[i % n], -depth)] for i in range(n + 1)], mat, node, angle=50); c = [sum(p[k] for p in P) / n for k in (0, 1)]; ctr = F(*c, -depth / 2)
    if sum(p.area * p.normal.dot(ctr - p.center) for p in o.data.polygons) < 0: o.data.flip_normals()
    sheet(F, Q, floor or mat, node, .01, -depth, 0, da=.3, db=.3)
def keep(o, k=0): o['lvl'] = k; return o
def bolt(p, axis, r=.009, mat='zinc', node='body', d=.008): lathe([(-d / 2, 0), (-d / 2, r), (d / 2, r), (d / 2, 0)], p, axis, M[mat], node, 6)
def lerp(P, t): i = min(int(t * (len(P) - 1)), len(P) - 2); f = t * (len(P) - 1) - i; return V3(P[i]) * (1 - f) + V3(P[i + 1]) * f

# ---------- cab ----------
CAB = []
def cab(q, c):
    """shell with doors, glass, roof, back wall. c: outlines in (y, z) for the side, (s, z) for the front"""
    CAB[:] = [q]; paint, rubber, glass, black = M['paint'], M['rubber'], M['glass'], M['plastic']; yb, zt = c['yb'], c['zt']
    lead = [(q.s(y, z), z) for y, z in dense(c['lead'] + [], .05)[:-max(1, math.ceil(math.dist(c['lead'][-1], c['lead'][0]) / .05)) + 1 or None]]
    front = lead + [(-s, z) for s, z in reversed(lead)]; corner = [e * (q.xf + q.L * i / 5) for e in (-1, 1) for i in range(6)]; ws = ccw(c['ws'])
    q.smooth(sheet(q.at, front, paint, holes=[ws, *c.get('holes', [])], off=0., t=.03, da=.20, db=.075, ca=corner, cb=c.get('rows', ()), bev=.004))
    D = dense(ws, .10); trim(q.at, D, ((-.012, .001), (-.008, .006), (.012, .006), (.020, -.002), (.022, -.016)), rubber, 'windshield'); q.smooth(sheet(q.at, inset(D, .010), glass, 'windshield', .004, -.004, 0, da=.2, db=.2, ca=corner), .2)
    for e in (1, -1):
        F = q.side(e); n = 'door_' + ('l' if e > 0 else 'r'); d, w = ccw(c['door']), ccw(c['window']); [q.smooth(sheet(F, p, paint, cb=c.get('rows', ()), db=.10)) for p in c['sides']]
        h, hz = c['handle']; H = rr(h, hz, .170, .070, .022); q.smooth(sheet(F, d, paint, n, holes=[w, H], db=.10, cb=c.get('rows', ()), t=.03, off=.0015, bev=.0045))
        W = dense(w, .10); trim(F, W, ((-.006, .001), (-.003, .006), (.010, .006), (.016, -.004), (.018, -.020)), rubber, n); sheet(F, inset(W, .010), glass, n, .004, -.010, 0, da=.3, db=.2)
        if 'split' in c: y = c['split']; at_ = [a[1] + (b[1] - a[1]) * (y - a[0]) / (b[0] - a[0]) for a, b in zip(w, w[1:] + w[:1]) if (a[0] - y) * (b[0] - y) < 0]; z0, z1 = min(at_) + .008, max(at_) - .012; skinstrip([[F(y + a, z0 + (z1 - z0) * i / 6 if a <= 0 else z0 + (z1 - z0) * i / 6, o) for a, o in ((-.012, -.006), (-.010, .004), (.010, .004), (.012, -.006))] for i in range(7)], rubber, n)
        # what shows through the gap round the door
        o = inset(dense(d, .10), -.012); i_ = inset(dense(d, .10), .03); m = len(o); skinstrip([[F(*o[j % m], -.020), F(*i_[j % m], -.026)] for j in range(m + 1)], rubber)
        # handle: cup, grip, lock
        C = [(1., 1., .001), (.96, .92, -.010), (.88, .78, -.022), (.70, .45, -.027)]; k = loft([[F(h + (y - h) * a, hz + (z - hz) * b, o_) for y, z in H + H[:1]] for a, b, o_ in C], paint, n, angle=60); ct = F(h, hz, .05)
        if sum(p.area * p.normal.dot(ct - p.center) for p in k.data.polygons) < 0: k.data.flip_normals()
        sheet(F, [(h + (y - h) * .70, hz + (z - hz) * .45) for y, z in H], paint, n, .003, -.0265, 0); G_ = []
        for y, o_, wd, t_ in ((-.094, .000, .026, .004), (-.088, .010, .032, .010), (-.05, .020, .030, .014), (0, .023, .028, .014), (.05, .020, .030, .014), (.088, .010, .032, .010), (.094, .000, .026, .004)): p0 = F(h + y, hz + .004, o_); G_.append([p0 + V3((e * math.copysign(abs(math.cos(a)) ** .6, math.cos(a)) * t_ / 2, 0, math.copysign(abs(math.sin(a)) ** .6, math.sin(a)) * wd / 2)) for a in [2 * math.pi * j / 10 for j in range(10)]])
        loft(G_, black, n, cap=True, closed=True, angle=60); k = F(h + .055, hz - .062, .002); cyl(k, .0145, .007, 'x', black, n, 14, .003); cyl(k + V3((e * .003, 0, 0)), .010, .006, 'x', M['zinc'], n, 12, .002)
        # inside of the door: card, armrest, winder
        z1 = min(p[1] for p in w) - .015; low = [(y, min(z, z1)) for y, z in inset(dense(d, .12), .035)]; k = inset(d, .035); card = [p for i, p in enumerate(low) if i == 0 or math.dist(p, low[i - 1]) > .004]; sheet(lambda a, b, o_=0.: F(a, b, -.05 - o_), card, M['grey'], n, .012, 0, .004); ym = (min(p[0] for p in d) + max(p[0] for p in d)) / 2
        box(F(ym + .06, z1 - .16, -.085), (.055, .34, .045), M['grey'], n, .014); box(F(ym + .06, z1 - .125, -.075), (.03, .11, .012), M['plastic'], n, .004); cyl(F(ym - .10, z1 - .22, -.075), .022, .02, 'x', M['plastic'], n, 12); tube([F(ym - .10, z1 - .22, -.09), F(ym - .06, z1 - .28, -.095)], .008, M['plastic'], n, 0, 6)
    # roof: rings going in from the top edge of the skin
    S1 = q.s(yb, zt); ss = sorted({-S1 + 2 * S1 * i / 14 for i in range(15)} | set(corner)); ed = [(q.pos(s, zt), (q.at(s, zt, .1) - q.pos(s, zt))) for s in ss]; ed = [(p, V3((n.x, n.y, 0)).normalized()) for p, n in ed]; xb = ed[-1][0].x
    ed[0] = (ed[0][0], V3((-1, 1, 0))); ed[-1] = (ed[-1][0], V3((1, 1, 0))); ed += [(V3((xb * k, yb, zt)), V3((0, 1, 0))) for k in (.6, .2, -.2, -.6)]; yc = (yb + q.yf(zt)) / 2; up = c.get('crown', .035); rings = []; r = c.get('edge', .07); rings.append([V3((*(p + n * .0025).xy, zt - .012)) for p, n in ed]); rings.append([V3((*(p + n * .0025).xy, zt)) for p, n in ed])
    for a in (15, 35, 55, 75, 90): t = math.radians(a); rings.append([V3((*(p - n * r * (1 - math.cos(t))).xy, zt + r * .62 * math.sin(t))) for p, n in ed])
    base = rings[-1]; z_ = base[0].z
    for k in (.93, .8, .55, .25, 0): rings.append([V3((p.x * k, yc + (p.y - yc) * k, z_ + up * (1 - k ** 2.2))) for p in base])
    skinstrip([list(x) + [x[0]] for x in rings], paint, 'roof', (0, yc, zt - .5), 30)
    skinstrip([[V3((p.x * k, yc + (p.y - yc) * k, zt + .006 + .02 * (1 - k))) for p in base + base[:1]] for k in (1.0, .6, 0)], M['liner'], 'roof', (0, yc, zt + 3))
    # back wall with a small window
    zb = c['zb']; X = q.xs; bw = [(-X(zb) + .004, zb), (X(zb) - .004, zb)] + [(X(z) - .003, z) for z in np.linspace(zb + .1, zt, 7)] + [(-X(z) + .003, z) for z in np.linspace(zt, zb + .1, 7)]; wh = soft([(-.42 * X(1.) * 1.35, c['rear'][0]), (.42 * X(1.) * 1.35, c['rear'][0]), (.42 * X(1.) * 1.30, c['rear'][1]), (-.42 * X(1.) * 1.30, c['rear'][1])], .05); B = lambda x, z, o=0.: V3((x, yb + o, z))
    sheet(B, bw, paint, holes=[wh], db=.3, da=.4, t=.02); W = dense(wh, .15); trim(B, W, ((-.012, .001), (-.008, .008), (.010, .008), (.018, -.002)), rubber, 'glass_rear'); sheet(B, inset(W, .008), glass, 'glass_rear', .004, -.004, 0, da=.6, db=.6); sheet(lambda x, z, o=0.: V3((x * .955, yb - .035 - o, z)), bw, M['liner'], 'cabin', .005, 0, 0, holes=[wh], da=.5, db=.5)
    # rain gutter over the door
    [tube([q.side(e)(y, z, .003) for y, z in c['gutter']], .007, paint, fil=.04, seg=6) for e in (-1, 1)]
def cabin(c, hw, ys, zs, yd, zd, ywb, zf, seats=((.36, .46), (-.30, .62)), tilt=55, wr=.19, front=None):
    """floor, engine hump, seats, dash, steering wheel. ys: foot of the backrests, zs: top of the cushions, yd: rear face of the dash, zd: its top, ywb: foot of the windscreen, zf: floor"""
    n = 'cabin'; pl, gr, rb, seat, cl = M['plastic'], M['grey'], M['rubber'], M['seat'], M['cloth']; b = c['yb']; ytoe = front or ywb
    box((0, (ytoe + b) / 2 + .10, zf), (hw * 2, b - ytoe - .22, .03), rb, n, .004); xs = np.linspace(-hw, hw, 19); lim = lambda x, y, z, d=.05: (x, max(y, CAB[0].y(x, z) + d), z); facing(loft([[lim(x, y, z) for y, z in ((ytoe + .03, zd - .08), (ytoe + .07, zd - .08), (ytoe + .14, (zf + zd) / 2), (ytoe + .22, zf))] for x in xs], gr, n), (0, ytoe - 1, zf + .2)); box((0, (ys - .50 + b) / 2, (zf + zs - .14) / 2), (hw * 2 - .02, b - ys + .46, zs - .14 - zf), gr, n, .02); box((.03, ys - .64, (zf + zs - .18) / 2), (.26, .36, zs - .20 - zf), gr, n, .03)
    for x, w in seats:
        pad(Matrix.Translation((x, ys, zs - .045)) @ rot('X', -12), w, .56, .12, seat, n, .026); pad(Matrix.Translation((x, ys - .50, zs - .055)) @ rot('X', -90), w + .01, .52, .12, seat, n, .022)
        for hx in ((x,) if w < .5 else (x - .15, x + .15)): pad(Matrix.Translation((hx, ys + .125, zs + .545)) @ rot('X', -8), .25, .15, .075, cl, n, .01, 14); [tube([(hx + k, ys + .10, zs + .48), (hx + k, ys + .13, zs + .58)], .006, M['zinc'], n, 0, 6) for k in (-.05, .05)]
    prof = lambda x: ((ywb + .03, zd - .05), (ywb + .08, zd), (yd - .06, zd + .012), (yd - .015, zd - .02), (yd, zd - .07), (yd - .02, zd - .20), (yd - .07, zd - .27), (yd - .16, zd - .30)); hood = lambda x: math.exp(-((x - seats[0][0]) / .20) ** 4)
    facing(loft([[lim(x, y - .02 * (k == 4) * hood(x), z + .05 * hood(x) * (1 if k in (2, 3) else .3 if k == 1 else 0), .035) for k, (y, z) in enumerate(prof(x))] for x in xs], gr, n, angle=40), (0, ywb + .1, zd - .5)); x0 = seats[0][0]
    box((x0, yd - .012, zd - .025), (.31, .02, .095), M['hole'], n, .01); [lathe([(.0, .036), (.006, .036), (.006, .032), (.001, .031)], (x0 + k, yd + .001, zd - .02), 'y', M['zinc'], n, 18) for k in (-.075, .075)]; box((-.02, yd + .003, zd - .105), (.20, .015, .13), pl, n, .008); box((-.02, yd + .012, zd - .075), (.165, .006, .045), M['hole'], n, .003); [cyl((-.02 + k, yd + .016, zd - .135), .013, .02, 'y', pl, n, 10) for k in (-.06, 0, .06)]; box((-hw * .58, yd - .004, zd - .16), (.34, .012, .13), gr, n, .012); [box((x, yd + .002, zd - .055), (.10, .014, .045), pl, n, .006) for x in (-hw + .08, hw - .08)]
    TURN['steering_wheel'] = (x0, yd + .17, zd + .025); W = Matrix.Translation((x0, yd + .17, zd + .025)) @ rot('X', tilt); tube([W @ V3((wr * math.cos(t), wr * math.sin(t), 0)) for t in [i * math.pi / 14 for i in range(28)]], .0145, pl, 'steering_wheel', 0, 8, True); [tube([W @ V3((0, 0, -.025)), W @ V3((.97 * wr * math.cos(t), .97 * wr * math.sin(t), 0))], .012, pl, 'steering_wheel', 0, 7) for t in (.25, math.pi - .25, -math.pi / 2 - .35, -math.pi / 2 + .35)]; lathe([(.012, 0), (.010, .035), (0, .055), (-.03, .050), (-.045, .03)], (0, 0, 0), 'z', pl, 'steering_wheel', 18); PARTS[-1].data.transform(W); tube([W @ V3((0, 0, -.03)), (x0, yd - .10, zf + .10)], .030, pl, n, 0, 8); [tube([W @ V3((k * .03, .02, -.05)), W @ V3((k * .16, .05, -.05))], .008, pl, n, 0, 6) for k in (-1, 1)]
    [box((x0 + k, ytoe + .26, zf + .13), (.055, .02, .09), rb, n, .005, r=rot('X', -25)) for k in (-.12, 0, .11)]; tube([(.03, ys - .66, zs - .22), (.04, ys - .70, zs + .06)], .010, M['zinc'], n, 0, 6); lathe([(-.03, .012), (-.015, .022), (.012, .024), (.028, .014), (.031, 0)], (.04, ys - .70, zs + .08), 'z', pl, n, 10)
def wiper(q, s0, s1, z0, z1, node='windshield'):
    """arm from a pivot, blade lying on the glass"""
    a, b = q.at(s0, z0, .022), q.at(s1, z1, .030); cyl(a, .016, .03, 'y', M['plastic'], node, 10); tube([a, q.at((s0 + s1) / 2, (z0 + z1) / 2, .042), b], .0065, M['plastic'], node, 0, 5); d = (s1 - s0); g = [q.at(s1 + k * .26 * (1 if d > 0 else -1), z1 + .012 + abs(k) * 0 + k * .045, .012) for k in (-1, -.5, 0, .5, 1)]; tube(g, .006, M['rubber'], node, 0, 5)
def mirror_head(p, e, node, w=.17, h=.27, d=.07):
    """square lorry mirror: shell, glass looking back"""
    p = V3(p); keep(loft([[p + V3((e * x * w * a, y * d, z * h * a)) for x, z in rr(0, 0, 1, 1, .20, 3)] for a, y in ((.60, -.62), (.82, -.52), (.94, -.30), (1., 0), (1., .38), (.96, .42), (.90, .40))], M['plastic'], node, closed=True, cap=True, angle=45)); prism([(p.x + x * w * .90, p.z + z * h * .92) for x, z in rr(0, 0, 1, 1, .16, 3)], 'y', p.y + .38 * d, p.y + .45 * d, M['mirror'], node, 0)
def lamp_glass(F, P, node, depth, bowls, amber=None, floor=None):
    """lamp unit in a hole of the skin: dark bucket, bright bowls with a lens each, clear cover"""
    bucket(F, P, depth, M['chrome'], node, floor or M['hole']); sheet(F, inset(P, .004), M['clear'], node, .004, .002, 0, da=.06, db=.08)
    trim(F, P, ((-.006, .001), (-.003, .005), (.004, .005), (.008, -.003)), M['rubber'], node)
    for a, b, r in bowls:
        p = F(a, b, -depth * .55); n = (F(a, b, .01) - F(a, b, 0)).normalized(); R = n.to_track_quat('Z', 'Y').to_matrix().to_4x4(); T = Matrix.Translation(p) @ R
        for prof, m in (([(.020, r), (.016, r * .97), (-.004, r * .78), (-.018, r * .50)], M['chrome']), ([(-.012, r * .62), (.004, r * .50), (.012, r * .28), (.015, 0)], M['head'])): o = lathe(prof, (0, 0, 0), 'z', m, node, 20); o.data.transform(T); facing(o, p - n * .3)
    if amber: sheet(F, amber, M['amber'], node, .012, -depth * .35, .003, da=.05, db=.1)

# ---------- below ----------
def axle(y, r, half, dual=False, leaf=None, zf=.55, node='body'):
    u = M['under']; cyl((0, y, r), .045 if not dual else .055, half * 2, 'x', u, seg=10)
    if dual or leaf == 'drive': lathe([(-.17, .05), (-.06, .15), (0, .165), (.06, .15), (.17, .05)], (0, y, r), 'x', u, seg=12)
    for e in (-1, 1):
        x = e * (leaf_x := .40); L = .52; P_ = [(x, y - L, zf - .03), (x, y - L * .5, r + .10), (x, y, r + .075), (x, y + L * .5, r + .10), (x, y + L, zf - .03)]
        for i in range(4): k = 1 - i * .2; S = [lerp(P_, .5 + (t - .5) * k) - V3((0, 0, i * .012)) for t in np.linspace(0, 1, 9)]; loft([[p + V3((a * .03, 0, b * .005)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in S], u, closed=True, cap=True, angle=30)
        [box((x + k * .026, y, r + .05), (.014, .08, .13), u, bev=.003) for k in (-1, 1)]; tube([(x + e * .06, y + .08, r + .04), (x - e * .02, y + .26, zf + .06)], .024, u, fil=0, seg=8); box((x, y - L, zf), (.05, .06, .09), u); box((x, y + L, zf), (.05, .06, .09), u)
def frame(y0, y1, z, x=.36, h=.13, cross=()):
    u = M['under']
    for e in (-1, 1): prism([(e * (x + .03), z - h / 2), (e * (x + .03), z + h / 2), (e * (x - .02), z + h / 2), (e * (x - .02), z + h / 2 - .01), (e * (x + .02), z + h / 2 - .01), (e * (x + .02), z - h / 2 + .01), (e * (x - .02), z - h / 2 + .01), (e * (x - .02), z - h / 2)], 'y', y0, y1, u, bev=0); [bolt((e * (x + .033), y, z + k * h * .28), 'x', .008) for y in np.arange(y0 + .5, y1 - .1, .42) for k in (-1, 1)]
    for y in cross: box((0, y, z), (2 * x, .07, h * .8), u)
def arch_well(y, z, r, x0, x1, a0=8, a1=172, mat=None):
    """dark tunnel over a wheel"""
    for e in (-1, 1): A = arc(y, z, r, a0, a1, 12); facing(loft([[(e * x, *p) for x in (x0, x1)] for p in A], mat or M['under'], angle=60), (e * (x0 + x1) / 2, y, z + 5)); 
def arch_guard(y, z, r, x0, x1, e, a0=12, a1=168):
    """rolled mudguard over a rear pair, both faces"""
    A = arc(y, z, r, a0, a1, 14); B = arc(y, z, r + .012, a1, a0, 14); return loft([[(e * x, *p) for p in A + B] for x in (x0, x1)], M['plastic'], angle=40, closed=True, cap=True)
def lip(F, y, z, r, a0, a1, w=.028, h=.022, mat=None):
    """rolled edge round a wheel opening"""
    R, r_ = arc(y, z, r + w, a0, a1, 18), arc(y, z, r - .006, a0, a1, 18); c = V3((0, y, z)); o = loft([[F(*p, .001), F(*[(a * .7 + b * .3) for a, b in zip(p, q_)], h), F(*q_, h), F(*q_, -.03)] for p, q_ in zip(R, r_)], mat or M['plastic'], angle=50); n = F(y, z + r, .1) - F(y, z + r)
    if sum(p.area * p.normal.dot(n) for p in o.data.polygons) < 0: o.data.flip_normals()
def flap(x, y, z, w, h, node='body'): box((x, y, z - h / 2), (w, .008, h), M['rubber'], node, .002); box((x, y - .006, z - .015), (w, .018, .03), M['zinc'], node, .003); [bolt((x + k * w * .35, y + .008, z - .016), 'y', .007) for k in (-1, 0, 1)]
def tail(x, y, z, node, w=.30, h=.11, order=('tail', 'amber', 'white')):
    """row of lamps in a black box, looking back"""
    box((x, y, z), (w, .05, h), M['plastic'], node, .010); e = 1 if x > 0 else -1; k = w / len(order); [box((x + e * (w / 2 - k * (i + .5)), y + .026, z), (k - .016, .022, h - .022), M[m], node, .008, seg=3) for i, m in enumerate(order)]
def hook(p, e): p = V3(p); tube([p, p + V3((e * .035, 0, -.012)), p + V3((e * .035, 0, -.055)), p + V3((e * .005, 0, -.060))], .006, M['zinc'], fil=.012, seg=5, n=1)
def spare(y, z, r=.29):
    """spare wheel hanging flat under the frame"""
    lathe([(-.07, r * .62), (-.08, r * .8), (-.06, r * .97), (0, r), (.06, r * .97), (.08, r * .8), (.07, r * .62)], (0, y, z), 'z', M['rubber'], seg=24); lathe([(-.05, r * .62), (-.02, r * .55), (-.03, r * .2), (-.03, 0)], (0, y, z), 'z', M['zinc'], seg=20)

# ---------- load beds ----------
def gate(L, node, T, hinges, latch, hg=.285, ribs=5):
    """drop side: pressed panel with a rolled top, ribs, hinges below, latches at the ends. T(along, out, up)"""
    paint, zinc = M['paint'], M['zinc']; m = hg / .285; prof = [(-.004, .0), (-.004, .012), (-.004, .055 * m), (.010, .055 * m + .013), (.010, .131 * m - .013), (-.004, .131 * m), (-.004, .165 * m), (.010, .165 * m + .013), (.010, .241 * m - .013), (-.004, .241 * m), (-.004, hg - .03), (.006, hg - .025), (.008, hg - .004), (.0, hg), (-.026, hg), (-.032, hg - .006), (-.032, hg - .03), (-.022, hg - .034), (-.022, 0)]
    keep(loft([[T(a, b, z) for b, z in prof] for a in (-L / 2, L / 2)], paint, node, cap=True, closed=True, angle=28), -1)
    for a in (-L / 2 + .02, *np.linspace(-L / 2, L / 2, ribs)[1:-1], L / 2 - .02): loft([[T(a + k, b, z) for k, b in ((-.026, -.002), (-.020, .016), (.020, .016), (.026, -.002))] for z in (.004, hg - .032)], paint, node, cap=True, closed=True, angle=30); keep(PARTS[-1], -1)
    for a in hinges: loft([[T(a + k, b, z) for k, b in ((-.018, .012), (-.018, .021), (.018, .021), (.018, .012))] for z in (-.045, .06, .17)], zinc, node, cap=True, closed=True, angle=30); k = [T(a - .030, .016, -.012), T(a + .030, .016, -.012)]; tube(k, .013, zinc, node, 0, 8); [tube([T(a, .020, z), T(a, .027, z)], .008, zinc, node, 0, 6) for z in (.05, .13)]
    for a in latch: g = 1 if a > 0 else -1; loft([[T(a + k, b, z) for k, b in ((-.022, .014), (-.022, .026), (.022, .026), (.022, .014))] for z in (.10, .20)], zinc, node, cap=True, closed=True, angle=30); tube([T(a, .030, .19), T(a, .050, .17), T(a, .046, .08)], .008, zinc, node, .02, 6); tube([T(a, .030, .15), T(a + g * .055, .030, .15)], .007, zinc, node, 0, 6)

# ---------- 1: flatbed ----------
def flatbed():
    """little snub-nosed pickup lorry with a low drop-side bed and a ladder rack"""
    mats(1.0, .95); paint, black, u, zinc, inox = M['paint'], M['plastic'], M['under'], M['zinc'], M['steel']; YF, YR, R, ZW = -1.27, 1.16, .29, .29
    q = Shell([(.30, -1.90), (.55, -1.935), (.84, -1.935), (.95, -1.895), (1.055, -1.735), (1.10, -1.69), (1.74, -1.245), (1.82, -1.19)], [(.30, .700), (.45, .728), (.72, .738), (.735, .732), (1.03, .732), (1.045, .738), (1.09, .728), (1.82, .648)], .15, .15, .05); ar = .375
    A = arc(YF, ZW, ar, 180 - 27, 112, 8); B = arc(YF, ZW, ar, 110, 22, 12); hl = ccw(soft([(.345, .705), (.695, .690), (.735, .850), (.370, .880)], [.02, .04, .05, .03]))
    gr = soft([(-.29, .715), (.29, .715), (.315, .845), (-.315, .845)], .025)
    c = dict(yb=-.40, zt=1.80, zb=.52, lead=[(-1.70, .46), *A, (A[-1][0], 1.06), (-1.02, 1.71), (-.975, 1.80)], holes=[hl, ccw([(-a, b) for a, b in hl]), gr], rows=(.72, .735, 1.03, 1.045), ws=soft([(-.700, 1.125), (.700, 1.125), (.655, 1.715), (-.655, 1.715)], [.06, .06, .07, .07]),
        door=soft([*B, (-.505, .43), (-.505, 1.725), (-1.005, 1.725), (B[0][0], 1.06)], [0] * len(B) + [.02, .05, .05, 0]), window=soft([(-1.285, 1.105), (-.575, 1.105), (-.575, 1.665), (-.985, 1.665)], [.03, .04, .05, .05]), split=-1.09, handle=(-.62, .985),
        sides=[[(-1.0, 1.735), (-.495, 1.735), (-.495, .42), (-.40, .42), (-.40, 1.80), (-.965, 1.80)]], rear=(1.16, 1.62), gutter=[(-1.03, 1.735), (-.50, 1.742), (-.47, 1.60)])
    cab(q, c); cabin(c, .665, -.66, .99, -1.36, 1.075, -1.66, .60, tilt=48, wr=.175, seats=((.33, .46), (-.30, .54)), front=-1.72)
    # face: slatted grille, lid under the windscreen, lamps, bumper
    bucket(q.at, gr, .05, black, 'body', M['hole']); [skinstrip([[q.at(s, z + a, o) for a, o in ((-.010, -.022), (-.010, .002), (.006, .004), (.010, -.006))] for s in np.linspace(-.30, .30, 9)], black, F=(0, -1.5, z)) for z in (.747, .780, .813)]; trim(q.at, gr, ((-.012, .001), (-.008, .008), (.004, .008), (.010, -.006)), black)
    sheet(q.at, soft([(-.50, .905), (.50, .905), (.60, 1.045), (-.60, 1.045)], .03), paint, 'hood', .012, .010, .005, da=.12, db=.03); [box(q.at(s, .915, .014), (.07, .012, .014), black, 'hood', .004) for s in (-.0,)]
    skinstrip([[q.at(s, z, o) for z, o in ((1.055, .004), (1.066, .010), (1.105, .010), (1.115, .002))] for s in np.linspace(-.80, .80, 21)], black, F=(0, -1.2, .9))
    wiper(q, .10, .42, 1.095, 1.165); wiper(q, -.52, -.20, 1.095, 1.165)
    for e in (1, -1):
        n = 'headlight_' + ('l' if e > 0 else 'r'); P_ = hl if e > 0 else ccw([(-a, b) for a, b in hl]); lamp_glass(q.at, P_, n, .055, [(e * .435, .792, .066), (e * .560, .785, .058)], ccw([(e * a, b) for a, b in ((.625, .715), (.690, .712), (.715, .835), (.635, .842))]))
        F = q.side(e); lip(F, YF, ZW, ar, 24, 153); box(F(-1.60, .90, .008), (.012, .060, .028), M['amber'], n, .004)
        d = 'door_' + ('l' if e > 0 else 'r'); p = F(-1.27, 1.16, .0); box(p, (.02, .10, .09), black, d, .008); tube([p, p + V3((e * .09, -.03, .04)), p + V3((e * .13, -.03, .06))], .014, black, d, .03, 8); mirror_head(p + V3((e * .185, -.03, .10)), e, d, .15, .20, .075)
    bz = [(.335, -.02), (.335, .030), (.36, .050), (.44, .062), (.452, .052), (.468, .052), (.480, .064), (.575, .055), (.598, .035), (.600, -.01)]; se = q.s(-1.655, .5); skinstrip([[q.at(s, z, o) for z, o in bz] for s in sorted({-se + 2 * se * i / 16 for i in range(17)} | {e * (q.xf + q.L * i / 5) for e in (-1, 1) for i in range(6)})], black, F=(0, -1.0, .47)); lo = soft([(-.28, .365), (.28, .365), (.28, .432), (-.28, .432)], .012); bucket(lambda a, b, o=0.: q.at(a, b, o + .06), lo, .04, M['hole'], 'body'); box((0, -2.005, .525), (.36, .012, .135), black, bev=.004); box((0, -2.012, .525), (.32, .006, .115), M['plate'], 'plate_f', bev=.002)
    for e in (1, -1): p = q.at(e * .47, .40, .060); lathe([(.008, .040), (-.004, .038), (-.006, .030), (.006, .026)], p, 'y', black, seg=16); lathe([(.006, .030), (-.002, .018), (-.004, 0)], p, 'y', M['head'], 'headlight_' + ('l' if e > 0 else 'r'), seg=14)
    # below
    frame(-1.75, 2.0, .50, .34, .11, (-1.6, -.7, .1, .8, 1.6)); axle(YF, ZW, .60, zf=.45); axle(YR, ZW, .62, leaf='drive', zf=.46); tube([(0, -.6, .46), (0, .2, .44), (0, YR, .33)], .032, u, fil=0, seg=8); box((0, -.95, .46), (.42, .85, .24), u, bev=.05); arch_well(YF, ZW, .385, .42, .70); prism([(-.70, .42), (-.70, .50), (.70, .50), (.70, .42)], 'y', -.93, -.42, u)
    box((.50, .15, .47), (.26, .55, .20), M['black'], bev=.03); [box((.50, y, .47), (.268, .025, .208), zinc, bev=.004) for y in (0, .30)]; cyl((.645, .32, .50), .035, .03, 'x', black, seg=14); box((-.52, .02, .47), (.22, .26, .19), black, bev=.015); [cyl((-.52 + k, .02, .575), .012, .02, 'z', zinc, seg=8) for k in (-.06, .06)]; box((-.52, .02, .44), (.25, .30, .015), u)
    cyl((-.26, .55, .40), .08, .52, 'y', u, seg=12, bev=.02); tube([(-.22, -.5, .40), (-.26, .30, .40)], .022, u, fil=0, seg=6); tube([(-.26, .8, .40), (-.30, 1.0, .47), (-.46, 1.4, .47), (-.50, 2.02, .40)], .022, zinc, fil=.12, seg=8, n=3); spare(1.72, .44, .27)
    # bed: steel floor on bearers, drop sides, rack
    z0, y0, y1, W, hg = .775, -.335, 2.08, .750, .285
    box((0, (y0 + y1) / 2, z0 - .015), (W * 2 - .02, y1 - y0, .03), M['deck'], bev=.004); [box((0, y, z0 - .055), (W * 2 - .06, .05, .05), u, bev=.003) for y in np.linspace(y0 + .1, y1 - .1, 8)]; [box((e * .34, (y0 + y1) / 2, .60), (.055, y1 - y0 - .05, .13), u, bev=.003) for e in (-1, 1)]
    for e in (1, -1): prism([(e * W, z0 - .085), (e * W, z0 + .002), (e * (W - .055), z0 + .002), (e * (W - .055), z0 - .01), (e * (W - .02), z0 - .01), (e * (W - .02), z0 - .085)], 'y', y0, y1, paint, bev=.003); [hook((e * (W - .01), y, z0 - .055), e) for y in np.linspace(y0 + .2, y1 - .2, 6)]
    box((0, y1 - .01, z0 - .045), (W * 2, .03, .09), paint, bev=.004)
    for e in (1, -1): gate(y1 - y0 - .075, 'gate_' + ('l' if e > 0 else 'r'), lambda a, b, z, e=e: V3((e * (W + .004 + b), (y0 + y1) / 2 + a, z0 + .004 + z)), np.linspace(-.95, .95, 4), (-1.10, 1.10)); [keep(box((e * (W - .010), y, z0 + .145), (.05, .045, .295), paint, bev=.006)) for y in (y1 - .018, y0 + .018)]
    gate(W * 2 - .09, 'tailgate', lambda a, b, z: V3((-a, y1 + .006 + b, z0 + .004 + z)), (-.45, .45), (-.62, .62)); box((0, y0 - .012, z0 + .16), (W * 2, .028, .33), paint, bev=.006)
    # ladder rack: stainless hoop, mesh to guard the window
    yr = y0 - .012; tube([(-.70, yr, z0 + .02), (-.70, yr, 1.93), (.70, yr, 1.93), (.70, yr, z0 + .02)], .021, inox, 'rack', .09, 12); [tube([(-.70, yr, z), (.70, yr, z)], .014, inox, 'rack', 0, 8) for z in (1.14, 1.78)]; [tube([(x, yr, 1.14), (x, yr, 1.78)], .0075, inox, 'rack', 0, 6) for x in np.linspace(-.6, .6, 13)]; [tube([(e * .70, yr, 1.90), (e * .70, yr + .20, 1.90), (e * .70, yr + .23, 1.99)], .014, inox, 'rack', .04, 8) for e in (-1, 1)]; [tube([(e * .70, yr, 1.45), (e * .72, y0 + .36, z0 + .27)], .014, inox, 'rack', 0, 8) for e in (-1, 1)]
    # rear: lamps, bumper bar, flaps, plate
    for e in (1, -1): n = 'taillight_' + ('l' if e > 0 else 'r'); box((e * .56, 2.03, .635), (.05, .05, .10), u); tail(e * .56, 2.065, .60, n, .30, .10); flap(e * .60, YR + .40, .56, .20, .32); arch_well(YR, ZW, .37, .44, .72, 25, 155); [cyl((e * .62, y, .52), .012, .24, 'x', u, seg=6) for y in (YR + .41,)]
    box((0, 2.045, .455), (1.24, .05, .09), M['black'], bev=.008); [box((e * .34, 1.98, .50), (.05, .10, .12), u) for e in (-1, 1)]; box((0, 2.075, .60), (.34, .012, .13), black, bev=.004); box((0, 2.083, .60), (.32, .006, .115), M['plate'], 'plate_r', bev=.002); box((0, 2.080, .682), (.10, .03, .022), black, bev=.005)
    [box((e * .45, 2.073, .455), (.26, .003, .05), M['tape'], bev=0) for e in (-1, 1)]
    for e, k in ((1, 'l'), (-1, 'r')): WHEEL['wheel_f' + k] = (e * .635, YF, ZW, e < 0, 1.); WHEEL['wheel_r' + k] = (e * .640, YR, ZW, e < 0, 1.)
    return dict(tint=[.10, .22, .40], pivots=dict(door_l=(.735, -1.40, .70), door_r=(-.735, -1.40, .70), hood=(0, -1.72, 1.05), gate_l=(W + .02, (y0 + y1) / 2, z0 - .008), gate_r=(-W - .02, (y0 + y1) / 2, z0 - .008), tailgate=(0, y1 + .022, z0 - .008)))

# ---------- 2: canvas ----------
def bumper(q, bz, y, mat, z=.5, n=16):
    """bar that follows the plan of the cab; bz: (z, height) profile, y: where it ends on the side"""
    se = q.s(y, z); return skinstrip([[q.at(s, a, o) for a, o in bz] for s in sorted({-se + 2 * se * i / n for i in range(n + 1)} | {e * (q.xf + q.L * i / 6) for e in (-1, 1) for i in range(7)})], mat, F=(0, q.yf(z) + .9, z))
def planks(g, c, r, me, b):
    """old boards along the bed"""
    p = split(g, g.pos); u = g.m('DIVIDE', p[0], .145); k = g.m('SUBTRACT', 1., g.step(g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', u), .5)), .47, .49)); k = g.m('SUBTRACT', 1., k); w = g.n('ShaderNodeTexWhiteNoise', noise_dimensions='1D'); g.L.new(g.m('FLOOR', u), w.inputs['W']); c = g.mix(g.m('MULTIPLY', w.outputs[0], .5), c, g.mix(1., c, (.45, .42, .40), 'MULTIPLY'))
    gr = g.noise(26, 6, .65, stretch=(1, .06, 1)); c = g.mix(g.step(gr, .40, .70), c, g.mix(1., c, (.48, .44, .40), 'MULTIPLY')); return g.mix(k, c, (.010, .009, .008)), r, me, g.m('SUBTRACT', g.m('ADD', b, g.m('MULTIPLY', gr, .0015)), g.m('MULTIPLY', k, .003))
def tarp(bows, z1):
    def fn(g, c, r, me, b):
        """sun-bleached canvas: seams at the hoops, streaks, folds"""
        p, n = split(g, g.pos), split(g, g.nrm); up = g.step(n[2], .2, .9); c = g.mix(g.m('MULTIPLY', up, .30), c, (.86, .85, .80)); fold = g.noise(5.5, 5, .55, stretch=(1, 1.6, .5)); c = g.mix(g.step(fold, .52, .72), c, g.mix(1., c, (.78, .78, .78), 'MULTIPLY')); b = g.m('ADD', b, g.m('MULTIPLY', fold, .022))
        run = g.m('MULTIPLY', g.m('MULTIPLY', g.step(g.noise(9, 6, .65, stretch=(1, 1, .05)), .50, .70), g.m('SUBTRACT', 1., up)), .42); c = g.mix(run, c, (.22, .20, .17)); pud = g.m('MULTIPLY', g.m('MULTIPLY', g.step(g.noise(3, 8, .7), .50, .66), up), .45); c = g.mix(pud, c, (.26, .24, .20))
        for y in bows: k = g.m('SUBTRACT', 1., g.step(g.m('ABSOLUTE', g.m('SUBTRACT', p[1], y)), .012, .018)); c = g.mix(g.m('MULTIPLY', k, .28), c, (.16, .16, .15)); b = g.m('ADD', b, g.m('MULTIPLY', k, .0025))
        k = g.m('SUBTRACT', 1., g.step(p[2], z1, z1 + .28)); k = g.m('MULTIPLY', g.step(g.m('ADD', g.m('MULTIPLY', k, .7), g.m('SUBTRACT', g.noise(8, 8, .7), .5)), .25, .7), .65); return g.mix(k, c, (.24, .21, .17)), r, me, b
    return fn
def canvas():
    """cab-over lorry with a square nineties face; hoops and a laced canvas over the bed, back flap rolled up"""
    mats(1.0, 1.0); paint, black, u, zinc, steel = M['paint'], M['plastic'], M['under'], M['zinc'], M['black']; YF, YR, R, sc = -1.86, 1.28, .325, 1.12
    q = Shell([(.40, -2.52), (.95, -2.545), (1.20, -2.505), (1.25, -2.49), (1.98, -2.225), (2.10, -2.15)], [(.40, .805), (.56, .838), (.955, .842), (.97, .834), (1.17, .834), (1.185, .842), (1.23, .834), (2.10, .765)], .13, .13, .06); ar = .41; A = arc(YF, R, ar, 154.7, 130, 7); B = arc(YF, R, ar, 128, 25.4, 12)
    hl = ccw(rr(.555, .755, .30, .175, .022)); gr = rr(0, .755, .70, .125, .02)
    c = dict(yb=-.88, zt=2.10, zb=.62, lead=[(-2.29, .50), *A, (-2.125, 1.23), (-1.985, 2.01), (-1.965, 2.10)], holes=[hl, ccw([(-a, b) for a, b in hl]), gr], rows=(.955, .97, 1.17, 1.185), ws=soft([(-.80, 1.275), (.80, 1.275), (.755, 1.985), (-.755, 1.985)], [.05, .05, .06, .06]),
        door=soft([*B, (-1.02, .50), (-1.02, 2.015), (-1.975, 2.015), (B[0][0], 1.23)], [0] * len(B) + [.02, .04, .05, 0]), window=soft([(-2.02, 1.275), (-1.09, 1.275), (-1.09, 1.955), (-1.93, 1.955)], [.03, .04, .05, .05]), split=-1.86, handle=(-1.15, 1.08), sides=[[(-1.965, 2.025), (-1.01, 2.025), (-1.01, .49), (-.88, .49), (-.88, 2.10), (-1.955, 2.10)]], rear=(1.36, 1.86), gutter=[(-1.99, 2.032), (-1.02, 2.032), (-.99, 1.90)], crown=.04)
    cab(q, c); cabin(c, .765, -1.27, 1.19, -2.02, 1.285, -2.44, .74, tilt=38, wr=.205, seats=((.40, .48), (-.27, .74)), front=-2.50)
    bucket(q.at, gr, .05, black, 'body', M['hole']); [skinstrip([[q.at(s, z + a, o) for a, o in ((-.012, -.02), (-.010, .004), (.010, .004), (.012, -.02))] for s in np.linspace(-.35, .35, 9)], black, F=(0, -2, z)) for z in (.722, .755, .788)]; [box(q.at(s, .755, -.006), (.012, .02, .12), black) for s in (-.17, 0, .17)]; trim(q.at, gr, ((-.012, .001), (-.008, .010), (.004, .010), (.010, -.006)), black)
    sheet(q.at, soft([(-.765, 1.045), (.765, 1.045), (.765, 1.150), (-.765, 1.150)], .02), black, 'hood', .012, .010, .005, da=.12, db=.06); [box(q.at(s, 1.063, .014), (.09, .014, .014), M['rubber'], 'hood', .004) for s in (-.45, .45)]; skinstrip([[q.at(s, z, o) for z, o in ((1.205, .003), (1.212, .010), (1.250, .010), (1.258, .003))] for s in np.linspace(-.80, .80, 25)], black, F=(0, -1.9, 1.1))
    wiper(q, .18, .52, 1.245, 1.325); wiper(q, -.56, -.22, 1.245, 1.325)
    for e in (1, -1):
        k = 'l' if e > 0 else 'r'; n = 'headlight_' + k; P_ = hl if e > 0 else ccw([(-a, b) for a, b in hl]); lamp_glass(q.at, P_, n, .06, [(e * .483, .755, .070), (e * .627, .755, .070)]); am = ccw(soft([(e * .728, .672), (e * .855, .672), (e * .855, .838), (e * .728, .838)], .015)); sheet(q.at, am, M['amber'], n, .014, .012, .005, da=.03, db=.1); trim(q.at, am, ((-.010, .001), (-.007, .011), (.004, .013)), black, n)
        F = q.side(e); lip(F, YF, R, ar, 26, 153, w=.034, mat=black); d = 'door_' + k; box(F(-1.93, .88, .008), (.012, .07, .03), M['amber'], d, .004)
        a0, a1 = F(-2.055, 1.86, .0), F(-2.09, 1.33, .0); o_ = V3((e * .17, -.10, 0)); tube([a0, a0 + o_, a1 + o_, a1], .012, black, d, .04, 8); [box(p, (.03, .06, .06), black, d, .008) for p in (a0, a1)]; mirror_head((a0 + a1) / 2 + o_ + V3((e * .025, -.005, .03)), e, d, .17, .33, .06); mirror_head((a0 + a1) / 2 + o_ + V3((e * .02, -.005, -.215)), e, d, .15, .11, .05)
        z = .40; box(F(-1.25, z, -.05), (.12, .36, .03), steel, bev=.006); box(F(-1.25, z + .017, -.05), (.10, .32, .006), M['zinc'], bev=.002); [box(F(-1.25 + a, z + .06, -.09), (.03, .03, .14), steel) for a in (-.14, .14)]
        tube([F(-1.055, 1.05, .0) + V3((0, .10, 0)), F(-.95, 1.05, .035), F(-.95, 1.55, .035), F(-.95, 1.55, 0.)], .010, black, fil=.03, seg=6)
    bumper(q, [(.375, -.03), (.375, .045), (.40, .070), (.455, .078), (.465, .066), (.480, .066), (.490, .080), (.575, .075), (.602, .055), (.605, -.01)], -2.28, paint); box((0, -2.632, .50), (.36, .012, .14), black, bev=.004); box((0, -2.639, .50), (.32, .006, .115), M['plate'], 'plate_f', bev=.002)
    for e in (1, -1): p = q.at(e * .55, .43, .080); o_ = rr(e * .55, .425, .15, .055, .012); sheet(q.at, ccw(o_), M['head'], 'headlight_' + ('l' if e > 0 else 'r'), .01, .083, .003, da=.1, db=.1); trim(q.at, ccw(o_), ((-.010, .070), (-.008, .086), (.003, .086)), black)
    # below
    zf = .60; frame(-2.35, 2.42, zf, .36, .13, (-2.2, -1.2, -.4, .5, 1.6, 2.35)); axle(YF, R, .70, zf=.55); axle(YR, R, .76, True, 'drive', zf=.56); tube([(0, -1.0, .55), (0, .2, .50), (0, YR, .37)], .036, u, fil=0, seg=8); box((0, -1.5, .60), (.50, .95, .30), u, bev=.06); arch_well(YF, R, .42, .42, .80); prism([(-.78, .50), (-.78, .62), (.78, .62), (.78, .50)], 'y', -1.45, -.90, u); box((0, -2.36, .58), (1.3, .06, .22), u)
    box((.58, -.30, .52), (.34, .62, .26), steel, bev=.035); [box((.58, y, .52), (.35, .028, .27), zinc, bev=.004) for y in (-.48, -.12)]; cyl((.755, -.16, .58), .04, .035, 'x', black, seg=14); box((-.60, -.34, .52), (.30, .50, .24), black, bev=.018); box((-.60, -.34, .39), (.33, .54, .018), steel); [cyl((-.755, -.34 + k, .52), .012, .02, 'x', zinc, seg=8) for k in (-.18, .18)]; cyl((-.24, .30, .47), .09, .62, 'y', u, seg=12, bev=.02); tube([(-.20, -1.0, .50), (-.24, 0, .47)], .024, u, fil=0, seg=6); tube([(-.24, .6, .47), (-.30, .80, .56), (-.48, 1.0, .60), (-.55, 1.9, .56), (-.60, 2.40, .50)], .025, zinc, fil=.12, seg=8, n=3); spare(2.02, .50, .315); cyl((.30, .55, .52), .085, .50, 'y', steel, seg=14, bev=.02)
    z0, y0, y1, W, hg = .905, -.79, 2.55, .905, .40
    M['boards'] = surface('boards', (.26, .185, .115), .82, vary=.3, mud=.25, mudz=(.3, 1.6), fn=planks); bows = [y0 + .03 + (y1 - y0 - .06) * i / 5 for i in range(6)]; M['canvas'] = surface('canvas', (.66, .66, .64), .86, 0., 'Canvas', vary=.10, grain=.00035, grain_scale=420, fn=tarp(bows, z0))
    box((0, (y0 + y1) / 2, z0 - .018), (W * 2 - .02, y1 - y0, .036), M['boards'], bev=.003); [box((0, y, z0 - .062), (W * 2 - .06, .055, .052), u, bev=.003) for y in np.linspace(y0 + .1, y1 - .1, 10)]; [box((e * .36, (y0 + y1) / 2, .745), (.06, y1 - y0 - .05, .165), u, bev=.003) for e in (-1, 1)]
    for e in (1, -1):
        prism([(e * W, z0 - .095), (e * W, z0 + .002), (e * (W - .055), z0 + .002), (e * (W - .055), z0 - .01), (e * (W - .02), z0 - .01), (e * (W - .02), z0 - .095)], 'y', y0, y1, paint, bev=.003); [hook((e * (W - .01), y, z0 - .055), e) for y in np.linspace(y0 + .18, y1 - .18, 9)]
        gate(y1 - y0 - .085, 'gate_' + ('l' if e > 0 else 'r'), lambda a, b, z, e=e: V3((e * (W + .004 + b), (y0 + y1) / 2 + a, z0 + .004 + z)), np.linspace(-1.3, 1.3, 5), (-1.55, 1.55), hg, 7); [keep(box((e * (W - .012), y, z0 + hg / 2 + .004), (.055, .05, hg + .012), paint, bev=.006)) for y in (y1 - .020, y0 + .020)]
        [tube([(e * .80, y, .42), (e * .80, y, .80)], .014, steel, fil=0, seg=6) for y in (-.05 + .02, .70)]; [tube([(e * .815, -.0, z), (e * .815, .74, z)], .016, zinc, fil=0, seg=8) for z in (.45, .62)]
    gate(W * 2 - .10, 'tailgate', lambda a, b, z: V3((-a, y1 + .006 + b, z0 + .004 + z)), (-.6, 0, .6), (-.76, .76), hg, 5); box((0, y0 - .014, z0 + .30), (W * 2, .030, .62), paint, bev=.006); box((0, y1 - .01, z0 - .05), (W * 2, .03, .10), paint, bev=.004)
    # hoops, ridge pole, canvas
    top, sh, wd = 2.44, 2.20, W - .015; sec = [(W + .034, z0 + .20), (W + .034, z0 + hg + .01), (wd + .004, z0 + hg + .07), (wd, z0 + .75), (wd - .012, 1.80), (wd - .03, sh - .10)] + [(wd - .03 - .22 * (1 - math.cos(t)), sh - .10 + (top - sh + .05) * math.sin(t)) for t in [math.pi / 2 * i / 6 for i in range(1, 6)]] + [(x, top - .010 - .045 * (x / .6) ** 2) for x in (.60, .40, .20, 0)]; sec = sec + [(-x, z) for x, z in sec[-2::-1]]
    for y in bows: tube([(math.copysign(min(abs(x) * .985, wd - .035), x), min(max(y, y0 + .035), y1 - .035), z - .014) for x, z in sec], .0135, zinc, 'bows', 0, 7)
    [tube([(x, y0 + .04, z), (x, y1 - .04, z)], .011, zinc, 'bows', 0, 6) for x, z in ((0, top - .075), (wd * .95, 1.75), (-wd * .95, 1.75))]
    rng = np.random.RandomState(4); ph = rng.rand(8) * 6.28; ring = [(x * (1.022 if abs(x) < W else 1.004) + (.004 if x > 0 else -.004 if x < 0 else 0), z + .006) for x, z in (lambda D: D[:D.index(sec[-1]) + 1])(dense(sec, .12))]; NY = 40; S = []
    def off(y, z, x):
        t = min(max((y - bows[0]) / (bows[-1] - bows[0]) * 5, 0), 4.999); f = t - int(t); sag = math.sin(math.pi * f) ** 1.2; w = sum(math.sin(y * a + z * b + x * d + p) for a, b, d, p in ((9, 7, 5, ph[0]), (17, -11, 9, ph[1]), (27, 6, -13, ph[2]))) / 3; return sag, w * sag
    for i in range(NY + 1):
        y = y0 - .012 + (y1 - y0 + .024) * i / NY; row = []
        for x, z in ring:
            sag, w = off(y, z, x); hi = min(1, max(0, (z - sh + .05) / .15)); low = z < z0 + .24; row.append(V3((x * (1 - (.020 * sag - .007 * w) * (1 - hi) * (0.3 if low else 1)), y, z - (.030 * sag - .010 * w) * hi + (.030 * sag * (1 if low else 0)))))
        S.append(row)
    cv = 'canvas'; facing(loft(S, M['canvas'], cv, angle=70), (0, .9, 1.7)); keep(PARTS[-1])
    fr = [(x, z) for x, z in ring]; facing(sheet(lambda x, z, o=0.: V3((x, y0 - .012 - o - .012 * math.sin(x * 5) * math.sin(z * 4), z)), ccw([p for p in fr]), M['canvas'], cv, .004, 0, 0, da=.25, db=.25), (0, 3, 1.7)); keep(PARTS[-1])
    # hem, laces, rolled flap with straps, side returns at the back
    for e in (1, -1):
        hem = [(S[i][0] if e > 0 else S[i][-1]) for i in range(NY + 1)]; tube([p + V3((e * .002, 0, 0)) for p in hem[::4]], .007, M['canvas'], cv, 0, 6); P_ = []; ys = np.linspace(y0 + .18, y1 - .18, 9)
        for i, y in enumerate(ys): P_ += [V3((e * (W + .022), y, z0 - .108)), V3((e * (W + .046), y + .02, z0 + .16)), V3((e * (W + .044), y + (ys[1] - ys[0]) / 2, z0 + .235)), V3((e * (W + .046), y + (ys[1] - ys[0]) / 2 + .02, z0 + .16))] if i < 8 else [V3((e * (W + .022), y, z0 - .108))]
        tube(P_, .005, M['cloth'], cv, .01, 5, n=1); [lathe([(0, .008), (.003, .012), (0, .016)], (e * (W + .042), y + (ys[1] - ys[0]) / 2, z0 + .24), 'x', zinc, cv, 10) for y in ys[:-1]]
        rt = [(e * (wd + .008), z0 + hg + .02), (e * (wd - .11), z0 + hg + .02), (e * (wd - .17), 2.02), (e * (wd - .05), 2.10)]; keep(sheet(lambda x, z, o=0.: V3((x, y1 + .010 + o + .012 * math.sin(z * 14 + x * 20), z)), ccw(rt), M['canvas'], cv, .004, 0, 0, da=.05, db=.08, both=True))
    roll = lathe([(-wd + .04 + (2 * wd - .08) * i / 20, .070 + .008 * math.sin(i * 1.9) + (.008 if i % 5 else -.010)) for i in range(21)], (0, y1 + .055, 2.135), 'x', M['canvas'], cv, 14, angle=60); keep(facing(roll, (0, y1 + .055, 2.135))); [cyl((e * (wd - .045), y1 + .055, 2.135), .055, .012, 'x', M['canvas'], cv, 14) for e in (-1, 1)]
    vl = [(x, z) for x, z in ring if z > 2.13]; keep(sheet(lambda x, z, o=0.: V3((x, y1 + .012 + o, z)), ccw(vl), M['canvas'], cv, .004, 0, 0, da=.25, db=.15, both=True)); [tube([(x, y1 + .012, 2.31), (x, y1 + .115, 2.21), (x, y1 + .135, 2.12), (x, y1 + .055, 2.055), (x, y1 - .02, 2.12)], .006, M['cloth'], cv, .04, 5, n=3) for x in (-.55, 0, .55)]
    # rear
    for e in (1, -1): k = 'l' if e > 0 else 'r'; box((e * .62, 2.44, .70), (.06, .08, .16), u); tail(e * .62, 2.50, .655, 'taillight_' + k, .36, .12); [keep(box((e * .64, YR - .46 + a, .55), (.40, .006, .30), M['rubber'], bev=.001), 1) for a in (0,)]; flap(e * .66, YR + .50, .70, .42, .42); arch_well(YR, R, .41, .44, .885, 30, 150)
    box((0, 2.47, .50), (1.60, .06, .11), steel, bev=.008); [box((e * .36, 2.38, .56), (.06, .12, .18), u) for e in (-1, 1)]; [box((e * .55, 2.502, .50), (.42, .003, .055), M['tape'], bev=0) for e in (-1, 1)]; box((0, 2.50, .665), (.36, .012, .14), black, bev=.004); box((0, 2.508, .665), (.32, .006, .115), M['plate'], 'plate_r', bev=.002); box((0, 2.505, .755), (.10, .03, .022), black, bev=.005)
    for e, k in ((1, 'l'), (-1, 'r')): WHEEL['wheel_f' + k] = (e * .70, YF, R, e < 0, sc); WHEEL[f'wheel_r{k}'] = (e * .775, YR, R, e > 0, sc); WHEEL[f'wheel_r{k}_in'] = (e * .565, YR, R, e < 0, sc)
    return dict(tint=[.80, .79, .74], tints=dict(Canvas=[.10, .27, .17]), pivots=dict(door_l=(.84, -2.11, .70), door_r=(-.84, -2.11, .70), hood=(0, -2.52, 1.15), gate_l=(W + .02, (y0 + y1) / 2, z0 - .008), gate_r=(-W - .02, (y0 + y1) / 2, z0 - .008), tailgate=(0, y1 + .022, z0 - .008)))

# ---------- 3: box van ----------
def panels(step, z0, z1):
    def fn(g, c, r, me, b):
        """riveted sheet: a joint every `step` m, rivets along joints and rails"""
        p, n = split(g, g.pos), split(g, g.nrm); wall = g.m('SUBTRACT', 1., g.step(g.m('ABSOLUTE', n[2]), .3, .6)); a = g.m('ADD', p[0], p[1]); q = g.m('MULTIPLY', g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', a, step)), .5)), step); j = g.m('MULTIPLY', g.m('SUBTRACT', 1., g.step(q, .0012, .003)), wall)
        def dots(u, v, at, sp, rad): f = g.m('MULTIPLY', g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', v, sp)), .5), sp); e = g.m('SUBTRACT', u, at); return g.m('SUBTRACT', 1., g.step(g.m('SQRT', g.m('ADD', g.m('MULTIPLY', f, f), g.m('MULTIPLY', e, e))), rad * .6, rad))
        d = g.m('MAXIMUM', dots(q, p[2], .018, .10, .006), g.m('MAXIMUM', dots(p[2], a, z0 + .03, .10, .006), dots(p[2], a, z1 - .03, .10, .006))); d = g.m('MULTIPLY', d, wall); c = g.mix(g.m('MULTIPLY', j, .6), c, (.10, .10, .10)); b = g.m('ADD', b, g.m('SUBTRACT', g.m('MULTIPLY', d, .0022), g.m('MULTIPLY', j, .001)))
        hz = g.m('MULTIPLY', g.m('MULTIPLY', d, g.step(g.noise(7, 4), .50, .60)), .5); return g.mix(hz, c, (.34, .22, .13)), r, me, b
    both = worn(1.05, z0 + .55); return lambda g, c, r, me, b: both(g, *fn(g, c, r, me, b))
def ply(g, c, r, me, b): p = split(g, g.pos); w = g.noise(5, 7, .62, stretch=(1, .25, 1)); c = g.mix(g.step(w, .35, .72), c, g.mix(1., c, (.62, .55, .48), 'MULTIPLY')); k = g.m('SUBTRACT', 1., g.step(g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', p[1], 1.22)), .5)), .001, .004)); return g.mix(k, c, (.02, .015, .01)), r, me, b
def rail(P_, axis, a, b, mat, node='body', bev=.004): return prism(P_, axis, a, b, mat, node, bev, 1)
def handle_rod(x, y, z0, z1, node, e, mat):
    """locking rod of a cargo door: rod, guides, cams, handle in its catch"""
    cyl((x, y + .030, (z0 + z1) / 2), .0135, z1 - z0, 'z', mat, node, 8); [box((x, y + .018, z), (.07, .030, .05), mat, node, .004) for z in (z0 + .22, (z0 + z1) / 2 + .32, z1 - .22)]; [box((x, y + .030, z), (.045, .034, .05), mat, node, .006) for z in (z0, z1)]; zc = z0 + .62; tube([(x, y + .034, zc), (x - e * .06, y + .046, zc), (x - e * .34, y + .046, zc - .012)], .0095, mat, node, .02, 6); box((x - e * .27, y + .026, zc - .008), (.05, .034, .065), mat, node, .006); box((x, y + .030, zc), (.040, .040, .06), mat, node, .005)
def boxtruck():
    """rounded modern cab with a wind deflector, a tall riveted cargo box with two back doors and a side door, tail lift tucked under"""
    mats(1.0, 1.05); paint, black, u, zinc, steel, inox = M['paint'], M['plastic'], M['under'], M['zinc'], M['black'], M['steel']; YF, YR, R, sc = -2.10, 1.62, .38, .95
    q = Shell([(.42, -2.93), (.62, -2.97), (.98, -2.965), (1.28, -2.905), (1.36, -2.87), (2.10, -2.46), (2.28, -2.32)], [(.42, .89), (.62, .945), (1.16, .95), (1.175, .943), (1.30, .943), (2.28, .86)], .20, .24, .08); ar = .47; A = arc(YF, R, ar, 162.7, 134, 7); B = arc(YF, R, ar, 131.5, 21.2, 13)
    hl = ccw(soft([(.44, .835), (.93, .905), (1.055, 1.03), (1.06, 1.125), (.90, 1.120), (.47, .965)], [.03, .05, .05, .02, .06, .04])); gr = soft([(-.36, .67), (.36, .67), (.405, .985), (-.405, .985)], [.04, .04, .05, .05])
    c = dict(yb=-1.10, zt=2.28, zb=.66, lead=[(-2.60, .52), *A, (-2.425, 1.36), (-2.062, 2.15), (-1.985, 2.28)], holes=[hl, ccw([(-a, b) for a, b in hl]), gr], rows=(1.16, 1.175), ws=soft([(-.915, 1.40), (.915, 1.40), (.875, 2.145), (-.875, 2.145)], [.08, .08, .09, .09]),
        door=soft([*B, (-1.245, .55), (-1.245, 2.155), (-2.052, 2.155), (B[0][0], 1.36)], [0] * len(B) + [.03, .06, .06, 0]), window=soft([(-2.32, 1.405), (-1.32, 1.405), (-1.32, 2.095), (-1.985, 2.095)], [.04, .06, .07, .06]), split=-2.12, handle=(-1.375, 1.20), sides=[[(-2.040, 2.165), (-1.235, 2.165), (-1.235, .54), (-1.10, .54), (-1.10, 2.28), (-1.975, 2.28)]], rear=(1.50, 2.02), gutter=[(-2.03, 2.172), (-1.26, 2.172), (-1.215, 2.02)], crown=.045, edge=.09)
    cab(q, c); cabin(c, .865, -1.50, 1.30, -2.27, 1.40, -2.78, .82, tilt=40, wr=.21, seats=((.44, .50), (-.28, .82)), front=-2.86)
    bucket(q.at, gr, .06, black, 'body', M['hole']); [skinstrip([[q.at(s, z + a, o) for a, o in ((-.018, -.03), (-.016, .002), (.006, .006), (.016, -.02))] for s in np.linspace(-.36 - (z - .67) * .12, .36 + (z - .67) * .12, 9)], black, F=(0, -2.3, z)) for z in (.715, .765, .86, .91)]; trim(q.at, gr, ((-.020, .001), (-.014, .012), (.004, .012), (.012, -.010)), black)
    skinstrip([[q.at(s, z, o) for z, o in ((.788, -.01), (.790, .014), (.800, .019), (.828, .019), (.838, .014), (.840, -.01))] for s in np.linspace(-.375, .375, 11)], paint, F=(0, -2.3, .81))
    sheet(q.at, soft([(-.62, 1.175), (.62, 1.175), (.72, 1.335), (-.72, 1.335)], .04), paint, 'hood', .012, .009, .005, da=.14, db=.05); skinstrip([[q.at(s, z, o) for z, o in ((1.345, .003), (1.352, .010), (1.383, .010), (1.390, .003))] for s in np.linspace(-.95, .95, 23)], black, F=(0, -2.2, 1.2)); wiper(q, .14, .55, 1.375, 1.46); wiper(q, -.62, -.21, 1.375, 1.46)
    bz = [(.405, -.03), (.405, .020), (.44, .045), (.50, .050), (.515, .034), (.60, .034), (.618, .048), (.645, .030), (.650, -.01)]; bumper(q, bz, -2.575, paint, .5, 18); it = soft([(-.52, .512), (.52, .512), (.52, .598), (-.52, .598)], .02); sheet(q.at, it, black, 'body', .01, .038, .003, da=.2, db=.1); box((0, -3.018, .553), (.36, .012, .14), black, bev=.004); box((0, -3.025, .553), (.32, .006, .115), M['plate'], 'plate_f', bev=.002)
    for e in (1, -1):
        k = 'l' if e > 0 else 'r'; n = 'headlight_' + k; P_ = hl if e > 0 else ccw([(-a, b) for a, b in hl]); lamp_glass(q.at, P_, n, .06, [(e * .555, .925, .052), (e * .690, .965, .062), (e * .820, 1.005, .056)], ccw([(e * a, b) for a, b in ((.905, .975), (1.02, 1.045), (1.025, 1.095), (.915, 1.090))])); fg = ccw(rr(e * .66, .555, .13, .06, .02)); sheet(q.at, fg, M['head'], n, .01, .040, .003, da=.1, db=.1); trim(q.at, fg, ((-.012, .030), (-.009, .046), (.003, .046)), black, n)
        F = q.side(e); lip(F, YF, R, ar, 22, 161, w=.030, mat=black); d = 'door_' + k; box(F(-2.50, 1.10, .008), (.012, .07, .03), M['amber'], n, .004); p = F(-2.17, 1.52, 0); box(p, (.03, .12, .16), black, d, .012); tube([p, p + V3((e * .13, -.10, .05)), p + V3((e * .17, -.12, .10))], .020, black, d, .04, 8); m = p + V3((e * .19, -.12, .24)); mirror_head(m, e, d, .19, .32, .085); mirror_head(m + V3((0, 0, -.225)), e, d, .18, .12, .075)
        box(F(-1.46, .45, -.04), (.14, .40, .035), steel, bev=.008); box(F(-1.46, .47, -.04), (.11, .36, .006), zinc, bev=.002); [box(F(-1.46 + a, .51, -.09), (.03, .03, .12), steel) for a in (-.16, .16)]; tube([F(-1.17, 1.15, 0.), F(-1.17, 1.15, .04), F(-1.17, 1.75, .04), F(-1.17, 1.75, 0.)], .011, black, fil=.03, seg=6)
    # wind deflector: a hollow shell on the cab roof
    D = []
    for t in np.linspace(0, 1, 9): y = -2.18 + 1.02 * t; h = 2.345 + .62 * t ** .82 - .05 * t * t; w = .74 + .10 * t; D.append([(x * w, y + .05 * (1 - x * x) * (t - 1), 2.31 + (h - 2.31) * k) for x, k in ((-1.03, 0), (-1.0, .55), (-.97, .85), (-.90, .97), (-.5, 1), (0, 1.02), (.5, 1), (.90, .97), (.97, .85), (1.0, .55), (1.03, 0))])
    skinstrip(D, paint, 'deflector', (0, -1.4, 2.2), 40); [tube([(e * .55, -1.2, 2.32), (e * .55, -1.17, 2.80)], .014, steel, 'deflector', 0, 6) for e in (-1, 1)]
    # below
    zf = .66; frame(-2.75, 2.95, zf, .39, .15, (-2.6, -1.4, -.5, .6, 1.2, 2.1, 2.85)); axle(YF, R, .78, zf=.62); axle(YR, R, .86, True, 'drive', zf=.62); tube([(0, -1.2, .62), (0, .2, .56), (0, YR, .42)], .04, u, fil=0, seg=8); box((0, -1.8, .66), (.55, 1.05, .34), u, bev=.06); arch_well(YF, R, .48, .50, .90); prism([(-.88, .54), (-.88, .70), (.88, .70), (.88, .54)], 'y', -1.62, -1.12, u); box((0, -2.74, .60), (1.4, .06, .22), u)
    box((.66, -.30, .58), (.40, .72, .32), inox, bev=.045, seg=2); [box((.66, y, .58), (.41, .030, .33), steel, bev=.004) for y in (-.50, -.10)]; cyl((.87, -.14, .66), .045, .04, 'x', black, seg=14); box((-.68, -.46, .58), (.34, .46, .28), black, bev=.02); box((-.68, -.46, .43), (.37, .50, .02), steel); [cyl((-.40, y, .60), .11, .5, 'y', steel, seg=14, bev=.03) for y in (.10,)]; cyl((-.66, .10, .56), .12, .42, 'y', u, seg=14, bev=.02); tube([(-.40, -1.2, .60), (-.66, -.12, .56)], .028, u, fil=0, seg=6); tube([(-.66, .3, .56), (-.72, .60, .50), (-.92, .72, .46)], .030, zinc, fil=.08, seg=8, n=3); spare(2.35, .52, .37)
    # cargo box
    y0, y1, wb, z0, z1 = -.985, 3.10, 1.02, .98, 3.06; M['box'] = surface('boxskin', (.80, .80, .79), .34, 0., 'Box', vary=.05, fn=panels(.68, z0, z1)); M['ply'] = surface('plywood', (.34, .24, .145), .75, vary=.2, fn=ply); bx, pw = M['box'], M['ply']; ym, zm = (y0 + y1) / 2, (z0 + z1) / 2; al = surface('alu', (.52, .53, .54), .34, .85, vary=.15, mud=.25, mudz=(.4, 1.4))
    box((0, ym, z0 - .015), (2 * wb - .04, y1 - y0 - .02, .05), pw, bev=.002); [box((0, y, z0 - .085), (2 * wb - .08, .06, .09), u, bev=.003) for y in np.linspace(y0 + .15, y1 - .15, 11)]; [box((e * .39, ym, .785), (.065, y1 - y0 - .06, .10), u, bev=.003) for e in (-1, 1)]
    sd = soft([(.05, z0 + .05), (.95, z0 + .05), (.95, z1 - .22), (.05, z1 - .22)], .05, 2)
    for e in (1, -1):
        F = lambda y, z, o=0., e=e: V3((e * (wb + o), y, z)); keep(sheet(F, [(y0 + .02, z0), (y1 - .02, z0), (y1 - .02, z1), (y0 + .02, z1)], bx, holes=[sd] if e < 0 else [], bev=0, da=1., db=.7)); keep(sheet(lambda y, z, o=0., e=e: V3((e * (wb - .035 - o), y, z)), [(y0 + .03, z0), (y1 - .05, z0), (y1 - .05, z1), (y0 + .03, z1)], pw, holes=[sd] if e < 0 else [], bev=0, da=2., db=2.))
        for z, h in ((z0 - .02, .13), (z1 - .005, .10)): rail([(e * (wb + .014), z - h / 2), (e * (wb + .014), z + h / 2), (e * (wb - .04), z + h / 2), (e * (wb - .04), z - h / 2)], 'y', y0, y1, al)
        keep(tube([(e * (wb - .002), y0 + .004, z0 - .05), (e * (wb - .002), y0 + .004, z1 + .03)], .032, al, 'body', 0, 10)); [box((e * (wb + .018), y, z0 - .02), (.012, .09, .035), M['amber'], 'marker_lamps', .005) for y in np.linspace(y0 + .3, y1 - .3, 5)]; [box((e * (wb + .0165), y, z0 + .024), (.002, .60, .045), M['tape'], bev=0) for y in np.linspace(y0 + .55, y1 - .55, 4)]
        # side guard, mudguard
        [tube([(e * .92, y, z0 - .1), (e * .96, y, .50)], .016, steel, fil=0, seg=6) for y in (.32, .95)]; [box((e * .965, .60, z), (.025, .95, .085), al, bev=.008) for z in (.52, .70)]; k = 'l' if e > 0 else 'r'; keep(arch_guard(YR, R, .47, .53, .985, e)); flap(e * .76, YR + .52, .74, .46, .44)
    keep(sheet(lambda x, z, o=0.: V3((x, y0 - o, z)), [(-wb + .02, z0), (wb - .02, z0), (wb - .02, z1), (-wb + .02, z1)], bx, bev=0, da=1.1, db=.7)); keep(sheet(lambda x, z, o=0.: V3((x, y0 + .035 + o, z)), [(-wb + .02, z0), (wb - .02, z0), (wb - .02, z1), (-wb + .02, z1)], pw, bev=0, da=2.1, db=2.1)); [rail([(y0 - .012, z - .055), (y0 - .012, z + .055), (y0 + .04, z + .055), (y0 + .04, z - .055)], 'x', -wb, wb, al) for z in (z0 - .015, z1 - .005)]
    keep(skinstrip([[(x, y, z1 + .028 + .014 * (1 - (x / wb) ** 2)) for y in np.linspace(y0 + .02, y1 - .02, 7)] for x in np.linspace(-wb + .02, wb - .02, 5)], bx, F=(0, ym, 0))); keep(skinstrip([[(x, y, z1 - .04) for y in (y0 + .03, y1 - .05)] for x in (-wb + .03, wb - .03)], M['liner'], F=(0, ym, 9))); [box((0, y, z1 - .055), (2 * wb - .08, .04, .035), al, bev=0) for y in np.linspace(y0 + .5, y1 - .5, 5)]; [box((e * (wb - .043), ym, z), (.012, y1 - y0 - .2, .09), al, bev=.002) for e in (-1, 1) for z in (z0 + .55, z0 + 1.2)]
    # side door, on the right
    n = 'side_door'; F = lambda y, z, o=0.: V3((-(wb + o), y, z)); keep(sheet(F, inset(sd, .008), bx, n, .035, .004, .003, da=1., db=.8)); trim(F, sd, ((-.020, .001), (-.016, .012), (.000, .012), (.004, .004)), al); trim(F, inset(sd, .008), ((.0, .004), (.004, .011), (.018, .011), (.022, .004)), M['rubber'], n); [box(F(.93, z, .020), (.022, .15, .06), zinc, n, .005) for z in (z0 + .3, zm, z1 - .5)]; box(F(.17, z0 + .85, .008), (.012, .13, .19), black, n, .008); box(F(.17, z0 + .85, .020), (.016, .026, .15), zinc, n, .006); sheet(lambda y, z, o=0.: V3((-(wb - .034 - o), y, z)), inset(sd, .01), pw, n, .003, 0, 0, da=2, db=2)
    # back: portal, two doors, lamps, lift
    yb = y1 - .012; [keep(box((e * (wb - .012), y1 - .03, zm + .01), (.055, .085, z1 - z0 + .11), al, bev=.008)) for e in (-1, 1)]; keep(box((0, y1 - .03, z1 + .0), (2 * wb, .085, .085), al, bev=.008)); keep(box((0, y1 - .03, z0 - .04), (2 * wb, .085, .08), al, bev=.006))
    for e in (1, -1):
        k = 'l' if e > 0 else 'r'; n = 'cargo_door_' + k; G_ = lambda x, z, o=0.: V3((x, yb + o, z)); a, b = e * .006, e * (wb - .045); P_ = ccw([(a, z0 + .008), (b, z0 + .008), (b, z1 - .05), (a, z1 - .05)]); keep(sheet(G_, P_, bx, n, .04, .010, .004, da=1.1, db=.8)); trim(G_, P_, ((-.001, -.01), (.000, .013), (.014, .014), (.020, .010)), M['rubber'], n); keep(sheet(lambda x, z, o=0.: V3((x, yb - .032 - o, z)), P_, pw, n, .003, 0, 0, da=2, db=2))
        [(box((e * (wb - .10), yb + .018, z), (.17, .012, .055), zinc, n, .004), cyl((e * (wb - .014), yb + .026, z), .013, .075, 'z', zinc, n, 8)) for z in np.linspace(z0 + .22, z1 - .28, 4)]; handle_rod(e * .16, yb, z0 + .02, z1 - .065, n, -e, zinc); [box((e * (.27 + .5 * i), yb + .012, z0 + .09), (.40, .004, .05), M['tape'], n, 0) for i in range(2)]
        box((e * (wb - .012), y1 + .016, z1 - .0), (.045, .016, .05), M['tail'], 'marker_lamps', .005); box((e * .70, 3.03, .66), (.06, .05, .22), u); tail(e * .70, 3.075, .70, 'taillight_' + k, .48, .13, ('tail', 'tail', 'amber', 'white'))
    [box((x, y1 + .016, z1 + .0), (.07, .016, .03), M['tail'], 'marker_lamps', .005) for x in (-.12, 0, .12)]
    # tail lift: platform folded flat under the floor, arms and rams, control box
    n = 'tail_lift'; box((0, 2.72, .60), (1.55, .62, .045), M['deck'], n, .005); box((0, 2.72, .645), (1.55, .60, .035), M['deck'], n, .005); [tube([(e * .62, 2.10, .62), (e * .62, 2.98, .57)], .030, steel, n, 0, 8) for e in (-1, 1)]; [(cyl((e * .48, 2.28, .55), .035, .36, 'y', steel, n, 12), cyl((e * .48, 2.58, .555), .018, .30, 'y', inox, n, 10)) for e in (-1, 1)]; box((0, 3.045, .47), (1.75, .06, .11), steel, bev=.008); [box((e * .45, 3.077, .47), (.60, .003, .055), M['tape'], bev=0) for e in (-1, 1)]; [box((e * .62, 2.98, .55), (.05, .10, .16), steel) for e in (-1, 1)]; box((-.95, 2.86, .80), (.10, .24, .14), black, bev=.012); [cyl((-1.002, 2.80 + .06 * i, .80), .013, .012, 'x', M['orange' if i else 'rubber'], seg=10) for i in range(3)]
    box((0, 3.075, .685), (.36, .012, .14), black, bev=.004); box((0, 3.083, .685), (.32, .006, .115), M['plate'], 'plate_r', bev=.002); box((0, 3.08, .772), (.10, .03, .022), black, bev=.005)
    for e, k in ((1, 'l'), (-1, 'r')): WHEEL['wheel_f' + k] = (e * .775, YF, R, e < 0, sc); WHEEL[f'wheel_r{k}'] = (e * .865, YR, R, e > 0, sc); WHEEL[f'wheel_r{k}_in'] = (e * .605, YR, R, e < 0, sc)
    return dict(tint=[.84, .85, .85], tints=dict(Box=[.86, .87, .87]), pivots=dict(door_l=(.95, -2.41, .80), door_r=(-.95, -2.41, .80), hood=(0, -2.86, 1.34), cargo_door_l=(wb - .014, yb + .026, z0), cargo_door_r=(-wb + .014, yb + .026, z0), side_door=(-wb - .02, .945, z0), tail_lift=(0, 2.10, .62)))

# ---------- 4: garbage lorry ----------
def hazard(g, c, r, me, b):
    """slanted red and white warning stripes"""
    p = split(g, g.pos); q = g.m('GREATER_THAN', g.m('FRACT', g.m('MULTIPLY', g.m('ADD', g.m('ADD', p[0], p[1]), p[2]), 4.6)), .5); c = g.mix(q, c, (.50, .022, .018)); k = g.m('MULTIPLY', g.step(g.noise(9, 7, .7), .42, .70), .6); return g.mix(k, c, (.17, .15, .12)), g.m('ADD', r, g.m('MULTIPLY', k, .3)), me, b
def grime(z0, z1):
    base = worn(1.5, 1.7)
    def fn(g, c, r, me, b):
        """leaking refuse: brown runs, scraped edges"""
        c, r, me, b = base(g, c, r, me, b); p, n = split(g, g.pos), split(g, g.nrm); w = g.m('SUBTRACT', 1., g.step(g.m('ABSOLUTE', n[2]), .5, .9)); k = g.m('MULTIPLY', g.m('MULTIPLY', g.step(g.noise(7, 6, .7, stretch=(1, 1, .06)), .50, .70), w), .45); c = g.mix(k, c, (.13, .095, .06)); return c, g.m('ADD', r, g.m('MULTIPLY', k, .4), clamp=True), me, b
    return fn
def ram(a, b, r, node, k=.55):
    """hydraulic cylinder between two pins"""
    a, b = V3(a), V3(b); m = a + (b - a) * k; tube([a, m], r, M['black'], node, 0, 12); tube([m - (b - a) * .02, m + (b - a) * .02], r * 1.15, M['black'], node, 0, 12); tube([m, b], r * .55, M['steel'], node, 0, 10); [cyl(p, r * .95, r * 2.6, 'x', M['zinc'], node, 10) for p in (a, b)]
def beacon(x, y, z, node, r=.075, h=.13):
    """turning amber lamp on a rubber foot"""
    lathe([(0, r * 1.15), (.022, r * 1.1), (.03, r)], (x, y, z), 'z', M['rubber'], node, 18); lathe([(.028, r * .95), (h * .75, r * .88), (h * .95, r * .66), (h, 0)], (x, y, z), 'z', M['beacon'], node, 18); cyl((x, y, z + .055), .022, .06, 'z', M['chrome'], node, 8)
def speaker(x, y, z, node='speakers'):
    """horn loudspeaker, looking ahead: the lorry plays its tune with it"""
    g = M['grey2']; lathe([(.10, .030), (.03, .040), (-.03, .065), (-.09, .115), (-.12, .150), (-.128, .152), (-.120, .143), (-.08, .100), (-.02, .050), (.02, .030)], (x, y, z), 'y', g, node, 22); lathe([(.02, 0), (.0, .034), (-.05, .030), (-.075, .012), (-.078, 0)], (x, y, z), 'y', g, node, 12); cyl((x, y + .135, z), .055, .09, 'y', g, node, 14, .012); tube([(x - .06, y + .06, z - .02), (x - .06, y + .06, z - .16), (x + .06, y + .06, z - .16), (x + .06, y + .06, z - .02)], .010, M['zinc'], node, .02, 6)
def garbage():
    """rear loader: flat-faced cab with round lamps, ribbed container, hopper with its press plate, foot boards, horn speakers and amber beacons"""
    mats(1.25, 1.3); paint, black, u, zinc, steel, inox = M['paint'], M['plastic'], M['under'], M['zinc'], M['black'], M['steel']; YF, YR, R, sc = -2.62, 1.30, .46, 1.15; M['beacon'] = plain('Beacon', (.90, .30, .02), .12, 0., .82); M['haz'] = surface('hazard', (.62, .61, .58), .45, fn=hazard); M['grey2'] = surface('horn', (.40, .41, .41), .45, .1, vary=.15)
    q = Shell([(.55, -3.50), (1.0, -3.525), (1.42, -3.52), (1.50, -3.495), (2.35, -3.27), (2.56, -3.17)], [(.55, 1.075), (.70, 1.10), (1.115, 1.10), (1.13, 1.092), (1.425, 1.092), (1.44, 1.10), (1.50, 1.10), (2.56, 1.02)], .15, .18, .07); ar = .56; A = arc(YF, R, ar, 163.4, 139, 7); B = arc(YF, R, ar, 137, 27.7, 14)
    ci = lambda x, z, r, k=20: [(x + r * math.cos(2 * math.pi * i / k), z + r * math.sin(2 * math.pi * i / k)) for i in range(k)]; hl = ci(.76, .955, .118); gr = rr(0, 1.27, 1.66, .225, .035)
    c = dict(yb=-1.82, zt=2.56, zb=.86, lead=[(-3.21, .62), *A, (-3.045, 1.48), (-2.93, 2.42), (-2.89, 2.56)], holes=[hl, ccw([(-a, b) for a, b in hl]), gr], rows=(1.115, 1.13, 1.425, 1.44), ws=soft([(-1.03, 1.53), (1.03, 1.53), (.985, 2.415), (-.985, 2.415)], [.06, .06, .07, .07]),
        door=soft([*B, (-1.995, .72), (-1.995, 2.425), (-2.92, 2.425), (B[0][0], 1.48)], [0] * len(B) + [.03, .05, .05, 0]), window=soft([(-2.93, 1.52), (-2.08, 1.52), (-2.08, 2.36), (-2.845, 2.36)], [.04, .05, .06, .06]), split=-2.72, handle=(-2.14, 1.33), sides=[[(-2.91, 2.435), (-1.985, 2.435), (-1.985, .71), (-1.82, .71), (-1.82, 2.56), (-2.88, 2.56)]], rear=(1.70, 2.28), gutter=[(-2.89, 2.442), (-2.0, 2.442), (-1.965, 2.28)], crown=.05, edge=.08)
    cab(q, c); cabin(c, 1.02, -2.24, 1.50, -3.00, 1.56, -3.45, 1.0, tilt=34, wr=.225, seats=((.55, .52), (-.30, .90)), front=-3.46)
    bucket(q.at, gr, .06, black, 'body', M['hole']); [skinstrip([[q.at(s, z + a, o) for a, o in ((-.022, -.03), (-.018, .004), (.018, .004), (.022, -.03))] for s in np.linspace(-.83, .83, 13)], paint, F=(0, -2.9, z)) for z in (1.235, 1.305)]; trim(q.at, gr, ((-.012, .001), (-.008, .010), (.004, .010), (.010, -.008)), black); [box(q.at(s, 1.27, -.012), (.014, .02, .22), black) for s in (-.42, 0, .42)]
    skinstrip([[q.at(s, z, o) for z, o in ((1.470, .003), (1.478, .012), (1.512, .012), (1.520, .003))] for s in np.linspace(-1.06, 1.06, 27)], black, F=(0, -2.9, 1.4)); wiper(q, .20, .66, 1.505, 1.60); wiper(q, -.30, .16, 1.505, 1.60); wiper(q, -.80, -.34, 1.505, 1.60)
    se = 1.06; vis = [[(x, q.yf(2.44) + .055 * (x / .95) ** 2 - d, z) for x in np.linspace(-.99, .99, 11)] for d, z in ((-.01, 2.500), (.16, 2.445), (.165, 2.425), (.155, 2.425), (0., 2.475))]; skinstrip(vis, black, 'sun_visor', (0, -3.3, 2.0), 40); [box((e * .9, q.yf(2.44) - .02, 2.47), (.02, .12, .03), black, 'sun_visor') for e in (-1, 1)]
    bumper(q, [(.475, -.04), (.475, .050), (.505, .085), (.70, .095), (.715, .080), (.735, .080), (.750, .095), (.80, .085), (.822, .060), (.825, -.01)], -3.19, paint, .6, 18); lo = soft([(-.60, .545), (.60, .545), (.60, .675), (-.60, .675)], .02); sheet(q.at, lo, black, 'body', .01, .100, .003, da=.2, db=.1); box((0, -3.638, .61), (.36, .012, .14), black, bev=.004); box((0, -3.645, .61), (.32, .006, .115), M['plate'], 'plate_f', bev=.002)
    for e in (1, -1):
        k = 'l' if e > 0 else 'r'; n = 'headlight_' + k; P_ = hl if e > 0 else ccw([(-a, b) for a, b in hl]); lamp_glass(q.at, P_, n, .075, [(e * .76, .955, .104)]); am = ccw(soft([(e * .93, .90), (e * 1.09, .90), (e * 1.09, 1.01), (e * .93, 1.01)], .02)); sheet(q.at, am, M['amber'], n, .016, .014, .005, da=.03, db=.1); trim(q.at, am, ((-.010, .001), (-.007, .013), (.004, .015)), black, n); fg = ccw(rr(e * .83, .61, .16, .075, .02)); sheet(q.at, fg, M['head'], n, .01, .098, .003, da=.06, db=.1); trim(q.at, fg, ((-.012, .085), (-.009, .104), (.003, .104)), black, n)
        F = q.side(e); lip(F, YF, R, ar, 29, 162, w=.036, mat=black); d = 'door_' + k; a0, a1 = F(-2.985, 2.20, .0), F(-3.03, 1.62, .0); o_ = V3((e * .22, -.16, 0)); tube([a0, a0 + o_, a1 + o_, a1], .014, black, d, .05, 8); [box(p, (.03, .07, .07), black, d, .01) for p in (a0, a1)]; mirror_head((a0 + a1) / 2 + o_ + V3((e * .01, -.005, .08)), e, d, .20, .36, .07); mirror_head((a0 + a1) / 2 + o_ + V3((e * .01, -.005, -.20)), e, d, .19, .14, .06)
        for z, x in ((.36, -.06), (.62, -.10)): box(F(-2.03, z + .0, x), (.20, .30, .035), steel, bev=.006); box(F(-2.03, z + .02, x), (.17, .27, .006), zinc, bev=.002)
        [box(F(-2.03 + a, .53, -.12), (.03, .025, .36), steel) for a in (-.14, .14)]; tube([F(-1.90, 1.10, 0.), F(-1.90, 1.10, .045), F(-1.90, 2.05, .045), F(-1.90, 2.05, 0.)], .013, inox, fil=.03, seg=8)
    [beacon(e * .74, -2.45, 2.655, 'beacon_' + k) for e, k in ((1, 'l'), (-1, 'r'))]; box((0, -2.50, 2.67), (1.1, .05, .025), zinc, 'speakers', .004); [speaker(x, -2.60, 2.85) for x in (-.26, .26)]; [box((e * .52, -2.50, 2.645), (.05, .08, .06), zinc, 'speakers') for e in (-1, 1)]
    # below
    zf = .78; frame(-3.25, 2.70, zf, .41, .19, (-3.1, -1.8, -.8, .4, .9, 1.8, 2.5)); axle(YF, R, .90, zf=.74); axle(YR, R, .98, True, 'drive', zf=.74); tube([(0, -1.6, .74), (0, -.2, .66), (0, YR, .50)], .05, u, fil=0, seg=8); box((0, -2.35, .80), (.62, 1.2, .42), u, bev=.07); arch_well(YF, R, .57, .56, 1.05, 14, 166); prism([(-1.02, .70), (-1.02, .90), (1.02, .90), (1.02, .70)], 'y', -2.08, -1.84, u); box((0, -3.28, .68), (1.6, .07, .26), u)
    box((.78, -1.05, .66), (.44, .95, .42), steel, bev=.05, seg=2); [box((.78, y, .66), (.452, .035, .432), zinc, bev=.004) for y in (-1.35, -.75)]; cyl((1.0, -.82, .78), .05, .05, 'x', black, seg=14); cyl((.60, -.18, .68), .15, .5, 'y', u, seg=16, bev=.03); box((-.80, -1.15, .66), (.40, .60, .40), black, bev=.02); box((-.80, -.52, .64), (.42, .50, .44), paint, bev=.02); box((-1.018, -.52, .70), (.012, .10, .05), black, bev=.004); [cyl((-.52, y, .70), .12, .5, 'y', steel, seg=14, bev=.03) for y in (.2,)]; tube([(.60, .05, .68), (.66, .40, .60), (.98, .52, .52)], .036, zinc, fil=.08, seg=8, n=3); [tube([(e * .43, y, .86), (e * .40, y + 1.6, .87)], .014, black, fil=0, seg=5) for e in (-1, 1) for y in (-1.4, .6)]
    # container: smooth curved shell and ribs
    y0, y1, W, z0, z1 = -1.68, 2.06, 1.09, 1.00, 2.82; bd = M['body'] = surface('bodyskin', (.82, .82, .80), .38, 0., 'Body', chips=.13, rust=(.22, .09, .04), vary=.07, fn=grime(z0, z1)); sc_ = lambda o: [(-.52, z0 - .06 - o), (.52, z0 - .06 - o), *[(W - .14 + (.14 + o) * math.cos(t), z0 + .10 + (.16 + o) * math.sin(t)) for t in np.linspace(-1.35, 0, 5)], (W + .018 + o, 1.5), (W + .025 + o, 1.95), (W + .014 + o, 2.40), *[(W - .24 + (.24 + o) * math.cos(t), z1 - .24 + (.24 + o) * math.sin(t)) for t in np.linspace(.08, 1.5, 7)], (.4, z1 + .012 + o)]; full = lambda o: (lambda P_: P_ + [(-x, z) for x, z in P_[::-1] if abs(x) > .53 or z > 2])(sc_(o)[1:])
    keep(facing(loft([[(x, y, z) for x, z in full(0)] for y in np.linspace(y0, y1, 8)], bd, closed=True, cap=True, angle=40), (0, .2, 1.9)))
    for y in np.linspace(y0 + .05, y1 - .05, 6):
        o0, o1 = full(-.004), full(.042); keep(facing(loft([[(x, y + d, z) for x, z in (o0 if k == 0 else o1)] for d, k in ((-.045, 0), (-.036, 1), (.036, 1), (.045, 0))], bd, closed=True, angle=35), (0, y, 1.9)))
    for e in (1, -1):
        for z in (1.32, 2.36): keep(prism([(e * (W + .010), z - .035), (e * (W + .050), z - .025), (e * (W + .050), z + .025), (e * (W + .010), z + .035)], 'y', y0 + .06, y1 - .06, bd, bev=.004, seg=1))
        [box((e * (W + .054), y, 1.32), (.003, .42, .042), M['tape'], bev=0) for y in np.linspace(y0 + .43, y1 - .43, 5)]; [box((e * (W + .05), y, 1.13), (.016, .10, .04), M['amber'], 'marker_lamps', .005) for y in np.linspace(y0 + .42, y1 - .42, 4)]; keep(arch_guard(YR, R, .56, .58, 1.09, e, 14, 166)); flap(e * .82, YR + .60, .80, .52, .48); [tube([(e * .90, y, .98), (e * 1.02, y, .50)], .018, steel, fil=0, seg=6) for y in (-.35, .55)]; [box((e * 1.03, .10, z), (.028, 1.15, .10), zinc, bev=.008) for z in (.52, .74)]
        box((e * .41, (y0 + y1) / 2, .905), (.07, y1 - y0, .07), u, bev=.003)
    [tube([(-1.17, y, 1.40), (-1.17, y, 2.86), (-1.02, y, 2.94), (-.85, y, 2.86)], .016, zinc, 'ladder', .05, 8) for y in (-1.40, -1.08)]; [tube([(-1.17, -1.40, z), (-1.17, -1.08, z)], .012, zinc, 'ladder', 0, 6) for z in np.linspace(1.5, 2.75, 5)]; [box((-1.14, y, z), (.07, .03, .03), zinc, 'ladder', 0) for y in (-1.40, -1.08) for z in (1.55, 2.6)]
    # hopper: side cheeks, roof, trough, press plate, rams
    n = 'tailgate'; H = [(2.075, 2.83), (2.60, 2.76), (3.18, 2.06), (3.30, 1.86), (3.10, 1.80), (3.06, 1.30), (3.42, 1.18), (3.42, 1.04), (3.16, .74), (2.80, .62), (2.42, .66), (2.075, .92)]
    for e in (1, -1):
        keep(prism(H, 'x', e * 1.01, e * 1.105, bd, n, .012, 2)); keep(prism([(2.115, 2.70), (2.56, 2.64), (3.02, 2.06), (2.93, 1.98), (2.50, 2.50), (2.115, 2.56)], 'x', e * 1.10, e * 1.135, bd, n, .008, 1)); keep(prism([(2.10, 1.20), (2.98, 1.12), (3.0, 1.02), (2.10, 1.08)], 'x', e * 1.10, e * 1.135, bd, n, .008, 1)); ram((e * 1.17, 2.24, 2.44), (e * 1.17, 2.94, 1.40), .046, n); [cyl((e * 1.13, y, z), .075, .05, 'x', steel, n, 14, .008) for y, z in ((2.24, 2.44), (2.94, 1.40))]
        E = [(3.18, 2.06), (3.30, 1.86), (3.12, 1.80), (3.08, 1.30), (3.42, 1.18), (3.42, 1.04)]; keep(box((e * 1.058, 3.424, 1.11), (.094, .006, .13), M['haz'], n, 0)); keep(box((e * 1.107, 2.70, .86), (.006, .75, .15), M['haz'], n, 0)); tube([(e * 1.06, 3.30, 1.86), (e * 1.06, 3.40, 1.78), (e * 1.06, 3.40, 1.30), (e * 1.06, 3.34, 1.22)], .016, inox, n, .05, 8)
        ram((e * .88, 2.10, 2.72), (e * .88, 2.50, 2.30), .04, n)
    F = lambda P_, m, x=1.012, k=1, lv=0, ctr=(0, 2.7, 1.6), nd=n: keep(facing(loft([[(a, *p) for p in P_] for a in np.linspace(-x, x, 4)], m, nd, angle=35), ctr), lv); F([(2.08, 2.835), (2.60, 2.765), (3.18, 2.065), (3.30, 1.865), (3.27, 1.845)], bd)
    [keep(facing(loft([[(x + d, y + ny * h, z + nz * h) for d, h in ((-.05, -.002), (-.04, .035), (.04, .035), (.05, -.002))] for (y, z), (ny, nz) in (((2.10, 2.832), (.1, 1)), ((2.60, 2.765), (.45, .9)), ((3.18, 2.065), (.8, .6)))], bd, n, angle=30), (x, 2.2, 1.6))) for x in (-.62, 0, .62)]
    iron = M['iron'] = surface('worn_iron', (.21, .20, .19), .42, .75, chips=.45, rust=(.12, .06, .03), vary=.4); tr = soft([(3.42, 1.19), (3.40, 1.02), (3.14, .75), (2.80, .635), (2.42, .675), (2.08, .93)], [0, .05, .2, .2, .2, 0], 4, False); F(tr, bd); F([(y - .012 if y > 3 else y, z + .02) for y, z in tr] + [(2.08, 1.3)], iron, 1.008, 1, 0, (0, 2.7, -5)); keep(box((0, 3.425, 1.11), (2.02, .012, .13), M['haz'], n, .002)); keep(cyl((0, 3.41, 1.20), .030, 2.14, 'x', steel, n, 10)); F([(3.26, 1.85), (2.62, 2.70), (2.10, 2.76)], iron, 1.005, 1, 0, (0, 3.5, 3.2)); [keep(add(mesh([(e * 1.006, y, z) for y, z in H], [tuple(range(len(H)))]), iron, n, 0)) for e in (-1, 1)]
    for o in PARTS[-2:]: facing(o, (o.data.vertices[0].co.x * 9, 2.7, 1.6))
    n = 'packer'; pk = [(2.36, 2.38), (2.44, 2.42), (2.80, 1.62), (2.92, 1.18), (2.84, 1.14), (2.70, 1.52)]; keep(prism(pk, 'x', -.985, .985, iron, n, .01, 1)); [keep(prism([(2.46, 2.36), (2.60, 2.30), (2.90, 1.62), (2.93, 1.24), (2.82, 1.60)], 'x', x - .03, x + .03, bd, n, .005, 1)) for x in (-.8, -.4, 0, .4, .8)]; keep(box((0, 2.885, 1.165), (1.96, .09, .045), M['haz'], n, .006)); cyl((0, 2.39, 2.40), .055, 2.0, 'x', steel, n, 12)
    # foot boards, buckets for kitchen scraps, lamps
    for e in (1, -1):
        k = 'l' if e > 0 else 'r'; box((e * .80, 3.36, .47), (.56, .34, .035), M['deck'], 'step_' + k, .005); [box((e * x, 3.10, .56), (.045, .40, .05), steel, 'step_' + k) for x in (.60, 1.0)]; [box((e * x, 2.95, .66), (.045, .05, .22), steel, 'step_' + k) for x in (.60, 1.0)]; box((e * .80, 3.532, .47), (.56, .006, .05), M['tape'], 'step_' + k, 0); box((e * .80, 2.86, .60), (.10, .12, .20), u, 'tailgate')
        tail(e * .30, 3.20, .575, 'taillight_' + k, .46, .13, ('tail', 'tail', 'amber', 'white')); box((e * .92, 3.10, 2.20), (.13, .06, .08), black, 'tailgate', .01, r=rot('X', -40)); box((e * .92, 3.125, 2.225), (.11, .03, .06), M['tail'], 'tailgate', .008, r=rot('X', -40))
    box((0, 3.14, .575), (.10, .12, .16), u, 'tailgate'); box((0, 3.17, .45), (.36, .012, .14), black, 'tailgate', bev=.004); box((0, 3.178, .45), (.32, .006, .115), M['plate'], 'plate_r', bev=.002); box((0, 2.98, .575), (1.2, .35, .06), u, 'tailgate'); beacon(0, 2.46, 2.79, 'beacon_rear')
    pl = M['pail'] = surface('pail', (.60, .13, .035), .5, vary=.25, mud=.35, mudz=(.4, 1.2)); n = 'scrap_buckets'
    x, m = .80, pl; lathe([(0, 0), (0, .135), (.02, .145), (.30, .175), (.33, .188), (.345, .188), (.345, .170), (.05, .135), (.05, 0)], (x, 3.36, .49), 'z', m, n, 22); lathe([(.350, 0), (.362, .12), (.350, .19), (.335, .194)], (x, 3.36, .49), 'z', M['grey2'], n, 22); tube([(x - .185, 3.36, .80), (x - .15, 3.40, .90), (x + .15, 3.40, .90), (x + .185, 3.36, .80)], .006, zinc, n, .06, 6)
    box((-1.135, 2.42, 1.62), (.07, .16, .26), M['grey2'], 'tailgate', .012); [cyl((-1.175, 2.42 + a, 1.62 + b), .020, .02, 'x', M[m], 'tailgate', 12) for a, b, m in ((0, .07, 'orange'), (-.04, -.01, 'rubber'), (.04, -.01, 'rubber'), (0, -.08, 'zinc'))]
    for e, k in ((1, 'l'), (-1, 'r')): WHEEL['wheel_f' + k] = (e * .90, YF, R, e < 0, sc); WHEEL[f'wheel_r{k}'] = (e * .965, YR, R, e > 0, sc); WHEEL[f'wheel_r{k}_in'] = (e * .65, YR, R, e < 0, sc)
    return dict(tint=[.86, .56, .07], tints=dict(Body=[.86, .56, .07]), parent={k: 'tailgate' for k in ('packer', 'beacon_rear', 'step_l', 'step_r', 'scrap_buckets', 'taillight_l', 'taillight_r', 'plate_r')}, pivots=dict(door_l=(1.10, -3.03, 1.0), door_r=(-1.10, -3.03, 1.0), tailgate=(0, 2.075, 2.83), packer=(0, 2.39, 2.40), beacon_l=(.74, -2.45, 2.655), beacon_r=(-.74, -2.45, 2.655), beacon_rear=(0, 2.46, 2.79)))

# ---------- 5: concrete mixer ----------
def cement(k, zc=1.4):
    """dry splashes and runs of concrete"""
    base = worn(1.3, 1.9)
    def fn(g, c, r, me, b):
        c, r, me, b = base(g, c, r, me, b); p = split(g, g.pos); back = g.step(p[1], -1.5, 3.2); f = g.step(g.m('ADD', g.noise(6.5, 9, .72), g.m('MULTIPLY', back, .13 * k)), .60, .68); run = g.m('MULTIPLY', g.step(g.noise(10, 6, .65, stretch=(1, 1, .07)), .56, .66), g.m('MULTIPLY', back, .8 * k), clamp=True); f = g.m('MULTIPLY', g.m('MAXIMUM', f, run), min(1, .85 * k))
        return g.mix(f, c, g.mix(g.noise(40, 4), (.25, .24, .225), (.40, .39, .37))), g.m('ADD', r, g.m('MULTIPLY', f, .5), clamp=True), g.m('MULTIPLY', me, g.m('SUBTRACT', 1., f)), g.m('ADD', b, g.m('MULTIPLY', f, .0025))
    return fn
def mixer():
    """three-axle lorry, big barred grille, leaning drum that turns, charging hopper, swinging chute, water tank and rear platform"""
    mats(1.25, 1.5); paint, black, u, zinc, steel, inox = M['paint'], M['plastic'], M['under'], M['zinc'], M['black'], M['steel']; YF, YR, YS, R, sc = -3.15, 1.12, 2.48, .52, 1.3; M['beacon'] = plain('Beacon', (.90, .30, .02), .12, 0., .82)
    q = Shell([(.60, -4.10), (1.15, -4.13), (1.78, -4.12), (1.90, -4.085), (2.78, -3.86), (2.96, -3.76)], [(.60, 1.17), (.80, 1.20), (1.545, 1.20), (1.56, 1.19), (1.74, 1.19), (1.755, 1.20), (1.86, 1.20), (2.96, 1.12)], .18, .20, .08); ar = .63; A = arc(YF, R, ar, 159.6, 137, 7); B = arc(YF, R, ar, 135, 32.7, 14)
    hl = ccw(soft([(.77, 1.00), (1.09, 1.00), (1.13, 1.17), (1.08, 1.46), (.77, 1.46)], [.03, .05, .05, .05, .03])); gr = soft([(-.60, 1.00), (.60, 1.00), (.66, 1.50), (-.66, 1.50)], .05)
    c = dict(yb=-2.36, zt=2.96, zb=1.08, lead=[(-3.76, .74), *A, (B[0][0] - .012, 1.83), (-3.505, 2.80), (-3.465, 2.96)], holes=[hl, ccw([(-a, b) for a, b in hl]), gr], rows=(1.545, 1.56, 1.74, 1.755), ws=soft([(-1.13, 1.89), (1.13, 1.89), (1.085, 2.80), (-1.085, 2.80)], [.08, .08, .09, .09]),
        door=soft([*B, (-2.515, .86), (-2.515, 2.805), (-3.495, 2.805), (B[0][0], 1.83)], [0] * len(B) + [.03, .06, .06, 0]), window=soft([(-3.485, 1.87), (-2.605, 1.87), (-2.605, 2.735), (-3.415, 2.735)], [.04, .06, .07, .06]), split=-3.22, handle=(-2.665, 1.66), sides=[[(-3.485, 2.815), (-2.505, 2.815), (-2.505, .85), (-2.36, .85), (-2.36, 2.96), (-3.455, 2.96)]], rear=(2.05, 2.65), gutter=[(-3.465, 2.822), (-2.52, 2.822), (-2.485, 2.65)], crown=.055, edge=.10)
    cab(q, c); cabin(c, 1.11, -2.78, 1.86, -3.58, 1.92, -4.05, 1.34, tilt=32, wr=.23, seats=((.58, .54), (-.45, .56)), front=-4.06)
    bucket(q.at, gr, .08, black, 'body', M['hole']); trim(q.at, gr, ((-.030, .001), (-.022, .022), (.004, .022), (.014, -.012)), inox)
    for i in range(11): s = -.52 + .104 * i; keep(skinstrip([[q.at((s + a) * (1 + (z - 1.0) * .12), z, o) for a, o in ((-.022, -.05), (-.017, .004), (.017, .004), (.022, -.05))] for z in np.linspace(.99, 1.51, 4)], paint, F=(0, -3.6, 1.25)))
    skinstrip([[q.at(s, z, o) for z, o in ((1.215, 0), (1.217, .016), (1.283, .016), (1.285, 0))] for s in np.linspace(-.62, .62, 11)], inox, F=(0, -3.6, 1.25))
    sheet(q.at, soft([(-.95, 1.60), (.95, 1.60), (.95, 1.70), (-.95, 1.70)], .03), black, 'hood', .012, .010, .005, da=.1, db=.06); skinstrip([[q.at(s, z, o) for z, o in ((1.815, .003), (1.824, .012), (1.868, .012), (1.876, .003))] for s in np.linspace(-1.16, 1.16, 31)], black, F=(0, -3.5, 1.7)); wiper(q, .24, .74, 1.86, 1.97); wiper(q, -.30, .20, 1.86, 1.97); wiper(q, -.86, -.36, 1.86, 1.97)
    skinstrip([[(x, q.yf(2.84) + .06 * (x / 1.04) ** 2 - d, z) for x in np.linspace(-1.08, 1.08, 11)] for d, z in ((-.01, 2.905), (.17, 2.835), (.175, 2.81), (.165, 2.81), (0, 2.875))], black, 'sun_visor', (0, -3.8, 2.3), 40); [box((e * .52, q.yf(2.96) + .22, 3.065), (.12, .07, .05), M['amber'], 'marker_lamps', .012) for e in (-1, 1)]; beacon(-.75, -2.85, 3.065, 'beacon')
    bumper(q, [(.50, -.05), (.50, .070), (.54, .110), (.72, .120), (.735, .105), (.76, .105), (.775, .120), (.88, .105), (.905, .07), (.91, -.01)], -3.74, black, .7, 18); lo = soft([(-.45, .76), (.45, .76), (.45, .85), (-.45, .85)], .015); box((0, -4.262, .64), (.36, .012, .14), steel, bev=.004); box((0, -4.269, .64), (.32, .006, .115), M['plate'], 'plate_f', bev=.002); [tube([q.at(e * .70, .56, .05), q.at(e * .70, .52, .16), q.at(e * .56, .52, .16), q.at(e * .56, .56, .05)], .018, M['orange'], fil=.03, seg=8) for e in (-1, 1)]
    for e in (1, -1):
        k = 'l' if e > 0 else 'r'; n = 'headlight_' + k; P_ = hl if e > 0 else ccw([(-a, b) for a, b in hl]); lamp_glass(q.at, P_, n, .08, [(e * .905, 1.110, .080), (e * .905, 1.300, .080)], ccw([(e * a, b) for a, b in ((1.015, 1.05), (1.085, 1.06), (1.10, 1.17), (1.065, 1.42), (1.015, 1.42))])); fg = ccw(rr(e * .95, .64, .20, .08, .02)); sheet(q.at, fg, M['head'], n, .01, .123, .003, da=.05, db=.1); trim(q.at, fg, ((-.012, .11), (-.009, .129), (.003, .129)), steel, n)
        F = q.side(e); lip(F, YF, R, ar, 34, 158, w=.045, h=.035, mat=black); d = 'door_' + k; a0, a1 = F(-3.545, 2.60, .0), F(-3.585, 1.98, .0); o_ = V3((e * .24, -.18, 0)); tube([a0, a0 + o_, a1 + o_, a1], .015, black, d, .05, 8); [box(p, (.03, .07, .07), black, d, .01) for p in (a0, a1)]; mirror_head((a0 + a1) / 2 + o_ + V3((e * .01, -.005, .10)), e, d, .21, .40, .075); mirror_head((a0 + a1) / 2 + o_ + V3((e * .01, -.005, -.215)), e, d, .20, .16, .065); box(F(-3.68, 1.45, .008), (.012, .08, .035), M['amber'], n, .004)
        for z, x in ((.42, -.06), (.72, -.08)): box(F(-2.47, z, x), (.22, .34, .04), steel, bev=.006); box(F(-2.47, z + .024, x), (.19, .30, .006), M['deck'], bev=.002)
        [box(F(-2.47 + a, .66, -.13), (.03, .03, .50), steel) for a in (-.16, .16)]; tube([F(-2.43, 1.35, 0.), F(-2.43, 1.35, .05), F(-2.43, 2.45, .05), F(-2.43, 2.45, 0.)], .014, inox, fil=.03, seg=8)
    # below
    zf = .92; frame(-3.85, 3.15, zf, .42, .22, (-3.6, -2.3, -1.2, 0, 1.8, 3.05)); axle(YF, R, 1.0, zf=.86); [axle(y, R, 1.05, True, 'drive', zf=.86) for y in (YR, YS)]; tube([(0, -2.1, .86), (0, -.6, .74), (0, YR, .56), (0, YS, .56)], .055, u, fil=0, seg=8); box((0, -2.9, .95), (.70, 1.3, .48), u, bev=.08); arch_well(YF, R, .64, .64, 1.15, 16, 164); prism([(-1.12, .84), (-1.12, 1.10), (1.12, 1.10), (1.12, .84)], 'y', -2.60, -2.38, u); box((0, -3.9, .80), (1.8, .07, .30), u)
    [box((e * .42, .2, 1.075), (.09, 5.3, .09), paint, bev=.004) for e in (-1, 1)]; [box((0, y, 1.07), (.80, .08, .08), paint, bev=.004) for y in (-2.0, -.6, .7, 2.0)]
    cyl((.80, -1.10, .76), .30, 1.05, 'y', inox, seg=26, bev=.03); [cyl((.80, y, .76), .308, .035, 'y', steel, seg=26) for y in (-1.45, -.75)]; cyl((1.02, -1.10, 1.0), .05, .05, 'z', black, seg=14); box((-.82, -1.38, .74), (.44, .62, .44), black, bev=.025); box((-.82, -.72, .74), (.44, .50, .44), steel, bev=.02); [cyl((-.70, y, .78), .13, .55, 'y', steel, seg=14, bev=.03) for y in (-.12,)]; cyl((.62, -.22, .74), .16, .48, 'y', u, seg=16, bev=.03); tube([(-.52, -2.25, 1.15), (-.52, -2.22, 3.02), (-.52, -2.12, 3.14)], .055, zinc, fil=.10, seg=12); cyl((-.52, -2.22, 2.05), .085, .85, 'z', steel, seg=16, bev=.01)
    # drum on its slanted axis: painted spiral of its own colour
    al = math.radians(10.5); P0 = V3((0, -1.86, 2.03)); ax = V3((0, math.cos(al), math.sin(al))); up = V3((0, -math.sin(al), math.cos(al))); X_ = V3((1, 0, 0)); on = lambda d, r, t: P0 + ax * d + (X_ * math.cos(t) + up * math.sin(t)) * r
    dm = M['drum'] = surface('drumskin', (.80, .80, .78), .40, 0., 'Drum', chips=.10, rust=(.22, .10, .05), vary=.08, fn=cement(.8)); st = M['stripe'] = surface('drumstripe', (.82, .82, .80), .40, 0., 'Stripe', chips=.10, rust=(.22, .10, .05), vary=.08, fn=cement(.8)); iron = M['iron'] = surface('worn_iron', (.21, .20, .19), .46, .7, chips=.45, rust=(.12, .06, .03), vary=.4, fn=cement(1.)); n = 'drum'
    rad = curve([(.0, .50), (.05, .62), (.16, .74), (1.15, 1.13), (1.40, 1.165), (2.25, 1.165), (2.50, 1.13), (3.95, .635), (4.20, .60)], .06); DS = [0, .03, .07, .12, .18, .3, .6, .9, 1.1, 1.2, 1.3, 1.4, 1.5, 1.85, 2.2, 2.3, 2.4, 2.5, 2.6, 2.8, 3.1, 3.4, 3.7, 3.9, 4.0, 4.1, 4.2]; tw = .95; NS = 54; sl = lambda d: (rad(d + .01) - rad(d - .01)) / .02
    for m, ks in ((st, (0, 4)), (dm, (4, 18))):
        for b in range(3):
            T_ = [2 * math.pi * (b * 18 + k) / NS for k in range(ks[0], ks[1] + 1)]; o = keep(facing(loft([[on(d, rad(d), t + tw * d) for t in T_] for d in DS], m, n), P0 + ax * 2)); me = o.data; N = []
            for v in me.vertices: w = v.co - P0; d = w.dot(ax); rv = (w - ax * d).normalized(); N.append((rv - ax * sl(d)).normalized())
            me.normals_split_custom_set_from_vertices(N)
    def ring(P_, m, seg=48, lv=0, node=n): o = lathe(P_, (0, 0, 0), 'z', m, node, seg); Q = Matrix((X_, up, ax)).transposed().to_4x4(); Q.translation = P0; o.data.transform(Q); (o.data.flip_normals() if Q.to_3x3().determinant() < 0 else None); return keep(o, lv)
    ring([(.0, .50), (-.015, .30), (-.02, 0)], dm, 27); ring([(-.02, .24), (-.10, .24), (-.11, .20), (-.11, 0)], steel, 24); r3 = rad(3.10); ring([(3.02, r3 - .02), (3.03, r3 + .055), (3.17, r3 + .055), (3.18, r3 - .05)], iron); [ring([(d - .02, rad(d) - .006), (d - .016, rad(d) + .010), (d + .016, rad(d) + .010), (d + .02, rad(d) - .006)], dm, 54, 1) for d in (1.27, 2.38)]
    ring([(4.19, .600), (4.22, .625), (4.25, .625), (4.25, .575), (4.0, .57), (3.2, .80)], iron, 36); ring([(3.55, .74), (3.5, 0)], M['hole'], 18); [keep(facing(loft([[on(d, r_ * (rad(d) - .03), t + tw * 1.6 * d + i * math.pi) for r_ in (.62, 1.)] for d, t in [(3.6 + .06 * j, 0) for j in range(11)]], iron, n), P0), 1) for i in (0, 1)]
    for i in range(3): t = 2 * math.pi * (i * 18 + 11) / NS + tw * 1.8; c0 = on(1.8, 1.165, t); nn = (on(1.8, 2, t) - on(1.8, 1, t)).normalized(); T_ = Matrix.Translation(c0) @ nn.to_track_quat('Z', 'Y').to_matrix().to_4x4(); o = box((0, 0, 0), (.42, .34, .05), dm, n, .012, seg=2); o.data.transform(T_); [cyl((a, b_, .028), .016, .02, 'z', zinc, n, 6).data.transform(T_) for a in (-.17, .17) for b_ in (-.13, .13)]
    # stands, gearbox, rollers
    g0 = P0 - ax * .28; box(g0, (.44, .34, .46), steel, bev=.04, r=rot('X', 10.5), seg=2); cyl(g0 - ax * .22, .13, .22, 'y', steel, seg=16); [prism([(e * .50, 1.10), (e * .40, 1.10), (e * .16, 1.86), (e * .26, 1.86)], 'y', -2.24, -2.02, paint, bev=.008) for e in (-1, 1)]; box((0, -2.13, 1.80), (.62, .24, .05), paint, bev=.006); c3 = P0 + ax * 3.10
    for e in (1, -1):
        t = math.radians(-90 + e * 36); pr = P0 + ax * 3.10 + (X_ * math.cos(t) + up * math.sin(t)) * (r3 + .055 + .10); o = cyl((0, 0, 0), .10, .15, 'y', iron, 'body', 20, .01); o.data.transform(Matrix.Translation(pr) @ rot('X', 10.5)); [box(pr + V3((0, a, -.05)), (.10, .025, .24), steel, bev=.004) for a in (-.10, .10)]
        x = pr.x; keep(prism([(x - .12, pr.z - .15), (x + .12, pr.z - .15), (e * .47 + .10, 1.10), (e * .47 - .10, 1.10)], 'y', c3.y - .15, c3.y + .15, paint, bev=.008)); tube([(x, c3.y + .12, pr.z - .2), (e * .42, 2.35, 1.12)], .035, paint, fil=0, seg=8)
    keep(box((0, c3.y, c3.z - r3 - .22), (1.2, .28, .07), paint, bev=.008))
    # water tank across, behind the cab
    lathe([(-.70, 0), (-.69, .12), (-.65, .19), (-.60, .205), (.60, .205), (.65, .19), (.69, .12), (.70, 0)], (.18, -2.10, 2.86), 'x', inox, 'water_tank', 26); [cyl((.18 + a, -2.10, 2.86), .211, .03, 'x', steel, 'water_tank', 26) for a in (-.42, .42)]; [box((.18 + a, -2.12, 2.38), (.05, .05, .62), paint, 'water_tank', .004) for a in (-.42, .42)]; tube([(.80, -2.10, 2.70), (.84, -2.08, 2.2), (.60, -1.98, 1.4)], .016, black, 'water_tank', .1, 6); tube([(.89, -2.13, 2.76), (.915, -2.13, 2.76), (.915, -2.13, 2.96), (.89, -2.13, 2.96)], .008, M['tail'], 'water_tank', 0, 6)
    # charging hopper over the mouth, collector and chute under it
    mouth = P0 + ax * 4.22; hp = M['hopper'] = surface('hopper', (.80, .80, .78), .45, 0., 'Paint', chips=.16, rust=(.22, .10, .05), vary=.08, fn=cement(.9)); n = 'hopper'; my, mz = mouth.y, mouth.z
    def funnel(R0, R1, mat, node, k=1): o = loft([R0 + R0[:1], R1 + R1[:1]], mat, node, angle=30); ctr = sum((V3(p) for p in R0 + R1), V3()) / len(R0 + R1); facing(o, ctr); (o.data.flip_normals() if k < 0 else None); return keep(o)
    top = [(-.52, my - .16, 3.62), (.52, my - .16, 3.62), (.62, my + .62, 3.62), (-.62, my + .62, 3.62)]; bot = [(-.20, my - .10, mz + .10), (.20, my - .10, mz + .10), (.22, my + .16, mz + .02), (-.22, my + .16, mz + .02)]; funnel(top, bot, hp, n); funnel([(x * .97, y, z + .001) for x, y, z in top], [(x * .95, y, z + .01) for x, y, z in bot], iron, n, -1); tube(top, .022, hp, n, .04, 8, True); [tube([(e * .57, my + .30, 3.45), (e * .62, my + .30, 2.60), (e * .50, my + .20, 1.45)], .028, paint, n, .2, 8) for e in (-1, 1)]
    ct = [(-.60, my + .02, mz + .15), (.60, my + .02, mz + .15), (.42, my + .52, mz + .10), (-.42, my + .52, mz + .10)]; cb = [(-.20, my + .10, 2.02), (.20, my + .10, 2.02), (.18, my + .42, 2.02), (-.18, my + .42, 2.02)]; funnel(ct, cb, hp, n); funnel([(x * .97, y, z) for x, y, z in ct], [(x * .93, y, z) for x, y, z in cb], iron, n, -1)
    n = 'chute'; pc = V3((0, my + .27, 1.92)); cyl(pc - V3((0, .22, .30)), .045, .75, 'z', steel, n, 12); box((0, my + .10, 1.22), (.16, .24, .10), steel, n, .008)
    def gutter(a, b, r0, r1, node=n):
        a, b = V3(a), V3(b); d = (b - a).normalized(); s_ = V3((1, 0, 0)); w = s_.cross(d).normalized(); w = w if w.z > 0 else -w; hs = []
        for k in (1., .955): hs.append(keep(loft([[a + (b - a) * t + (s_ * math.cos(h) + w * (math.sin(h) + .35)) * (r0 + (r1 - r0) * t) * k for h in np.linspace(math.pi, 2 * math.pi, 13)] for t in (0, .33, .66, 1)], hp if k == 1. else iron, node, angle=50)))
        facing(hs[0], (a + b) / 2 + w * .3); facing(hs[1], (a + b) / 2 + w * .3); hs[1].data.flip_normals(); [tube([a + s_ * e * r0 * .98 + w * r0 * .35, b + s_ * e * r1 * .98 + w * r1 * .35], .013, hp, node, 0, 6) for e in (-1, 1)]; [keep(loft([[a + (b - a) * t + d * q_ + (s_ * math.cos(h) + w * (math.sin(h) + .35)) * (r0 + (r1 - r0) * t) * k for h in np.linspace(math.pi, 2 * math.pi, 13)] for q_, k in ((-.02, 1.), (-.018, 1.06), (.018, 1.06), (.02, 1.))], hp, node, angle=30), 1) for t in (.04, .5, .96)]; [facing(o, (a + b) / 2 + w * .3) for o in PARTS[-3:]]
    gutter(pc + V3((0, -.12, -.12)), pc + V3((0, 1.12, -.80)), .26, .20); ram((0, pc.y - .18, 1.32), (0, pc.y + .55, 1.40), .035, n)
    # platform and ladder on the left, levers
    n = 'platform'; box((.84, my + .10, 2.22), (.50, .62, .035), M['deck'], n, .004); [tube([(.62 + .42 * i, my + .44, .85), (.62 + .42 * i, my + .42, 2.22), (.62 + .42 * i, my + .42, 3.15), (.62 + .42 * i, my + .12, 3.20)], .018, zinc, n, .06, 8) for i in (0, 1)]; [tube([(.62, my + .44 - .015 * i / 5, z), (1.04, my + .44 - .015 * i / 5, z)], .014, zinc, n, 0, 6) for i, z in enumerate(np.linspace(1.0, 2.0, 5))]; tube([(1.08, my + .40, 2.24), (1.08, my + .40, 3.18), (1.08, my - .18, 3.18), (1.08, my - .18, 2.24)], .017, zinc, n, .06, 8); tube([(1.08, my + .40, 2.72), (1.08, my - .18, 2.72)], .013, zinc, n, 0, 6); tube([(.84, my - .15, 2.20), (.50, my - .35, 1.15)], .03, paint, n, 0, 8); box((-.88, 3.02, 1.42), (.16, .20, .30), M['grey'], n, .015); box((-.70, 3.02, 1.20), (.40, .06, .06), paint, n, .005); [(tube([(-.88 + a, 3.10, 1.55), (-.88 + a, 3.16, 1.74)], .007, zinc, n, 0, 6), cyl((-.88 + a, 3.165, 1.76), .018, .035, 'z', M['orange'], n, 10)) for a in (-.045, 0, .045)]
    # mudguards, guards, back end
    for e in (1, -1):
        k = 'l' if e > 0 else 'r'; [keep(arch_guard(y, R, .62, .62, 1.20, e, a0, a1)) for y, a0, a1 in ((YR, 40, 165), (YS, 15, 140))]; keep(box((e * .91, (YR + YS) / 2, R + .425), (.58, .42, .014), black, bev=.002)); flap(e * .92, YS + .66, .84, .56, .52); [tube([(e * .55, y, .98), (e * 1.12, y, 1.0)], .022, steel, fil=0, seg=6) for y in ((YR + YS) / 2, YR - .62, YS + .62)]; [box((e * 1.16, -.45, z), (.03, 1.05, .11), zinc, bev=.008) for z in (.52, .78)]; [tube([(e * .98, y, .98), (e * 1.14, y, .50)], .018, steel, fil=0, seg=6) for y in (-.80, -.10)]; [box((e * 1.178, -.45, .52), (.003, .9, .05), M['tape'], bev=0)]; [box((e * 1.18, y, .78), (.014, .10, .04), M['amber'], 'marker_lamps', .005) for y in (-.85, -.05)]
        tail(e * .84, 3.24, .86, 'taillight_' + k, .52, .14, ('tail', 'tail', 'amber', 'white')); box((e * .84, 3.17, .90), (.10, .12, .10), u); [box((e * .55, 3.302, .60), (.95, .003, .065), M['tape'], bev=0)]; box((e * .44, 3.18, .72), (.07, .12, .26), steel)
    box((0, 3.265, .60), (2.2, .07, .13), steel, bev=.01); box((0, 3.18, .92), (1.0, .10, .22), u); box((0, 3.245, .86), (.36, .012, .14), black, bev=.004); box((0, 3.253, .86), (.32, .006, .115), M['plate'], 'plate_r', bev=.002)
    for e, k in ((1, 'l'), (-1, 'r')):
        WHEEL['wheel_f' + k] = (e * 1.0, YF, R, e < 0, sc)
        for i, y in ((1, YR), (2, YS)): WHEEL[f'wheel_r{i}{k}'] = (e * 1.065, y, R, e > 0, sc); WHEEL[f'wheel_r{i}{k}_in'] = (e * .715, y, R, e < 0, sc)
    return dict(tint=[.05, .24, .22], tints=dict(Drum=[.86, .86, .83], Stripe=[.05, .24, .22]), spin=dict(drum=rot('X', 10.5)), apart=['drum'], pivots=dict(door_l=(1.20, -3.58, 1.2), door_r=(-1.20, -3.58, 1.2), drum=tuple(P0), chute=(0, pc.y - .22, 1.55), beacon=(-.75, -2.85, 3.065)))

# ---------- wheels ----------
def wheel(R, W, rim, nuts, holes, hr):
    """steel wheel, outer face +x. Turned round it shows its hollow side: use that for the outer wheel of a rear pair"""
    M.clear(); n = 'wheel'
    def rib(g, c, r, me, b):
        p = split(g, g.pos); a = g.m('ARCTAN2', p[2], p[1]); d = g.m('SQRT', g.m('ADD', g.m('POWER', p[1], 2.), g.m('POWER', p[2], 2.))); ax = g.m('ABSOLUTE', p[0]); on = g.step(d, R - .022, R - .012)
        cut = lambda k, w, off: g.m('SUBTRACT', 1., g.step(g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('ADD', g.m('MULTIPLY', a, k / (2 * math.pi)), off)), .5)), w, w + .05)); wave = g.m('MULTIPLY', p[0], 6.); s = g.m('MULTIPLY', cut(64, .05, wave), on); sh = g.m('MULTIPLY', g.m('MULTIPLY', cut(46, .16, .3), on), g.step(ax, W * .33, W * .36)); k = g.m('MAXIMUM', s, sh); c = g.mix(g.m('MULTIPLY', k, .75), c, (.004, .004, .004)); b = g.m('SUBTRACT', b, g.m('MULTIPLY', k, .005))
        side = g.m('SUBTRACT', 1., on); w = g.n('ShaderNodeTexWave', wave_type='RINGS', rings_direction='X'); w.inputs['Scale'].default_value = 26; g.L.new(g.pos, w.inputs[0]); b = g.m('ADD', b, g.m('MULTIPLY', g.m('MULTIPLY', w.outputs['Fac'], side), .0012)); block = g.m('MULTIPLY', g.m('MULTIPLY', g.m('GREATER_THAN', g.noise(38, 1, .3), .56), side), g.m('MULTIPLY', g.step(d, rim + (R - rim) * .36, rim + (R - rim) * .38), g.step(d, rim + (R - rim) * .60, rim + (R - rim) * .58))); b = g.m('ADD', b, g.m('MULTIPLY', block, .0012))
        f = g.m('MULTIPLY', g.step(g.noise(9, 8, .7), .40, .72), .55); return g.mix(f, c, (.105, .095, .080)), g.m('ADD', r, g.m('MULTIPLY', f, .1), clamp=True), me, b
    def dust(g, c, r, me, b): p = split(g, g.pos); d = g.m('SQRT', g.m('ADD', g.m('POWER', p[1], 2.), g.m('POWER', p[2], 2.))); f = g.m('MULTIPLY', g.step(g.m('ADD', g.noise(8, 8, .7), g.m('MULTIPLY', d, .5)), .50, .85), .6); return g.mix(f, c, (.13, .105, .08)), g.m('ADD', r, g.m('MULTIPLY', f, .3), clamp=True), me, b
    ty, st, nu, dk = surface('tyre', (.022, .022, .023), .84, vary=.2, fn=rib), surface('rimsteel', (.50, .50, .49), .42, .35, chips=.16, vary=.12, fn=dust), surface('nut', (.40, .39, .37), .4, .85, chips=.15, fn=dust), surface('drum', (.055, .042, .034), .85, .3, fn=dust)
    h = W / 2; g_ = .011; T = []       # tread with four grooves
    for x in (-.30, -.105, .105, .30): T += [(x * W - .006, R - .002 * (abs(x) > .2)), (x * W - .0045, R - g_), (x * W + .0045, R - g_), (x * W + .006, R - .002 * (abs(x) > .2))]
    H = R - rim; prof = [(-h * .80, rim - .004), (-h * .93, rim + .012), (-h * 1.02, rim + H * .30), (-h * 1.04, rim + H * .52), (-h * .99, rim + H * .76), (-h * .93, R - .016), (-h * .82, R - .005), *T, (h * .82, R - .005), (h * .93, R - .016), (h * .99, rim + H * .76), (h * 1.04, rim + H * .52), (h * 1.02, rim + H * .30), (h * .93, rim + .012), (h * .80, rim - .004)]
    facing(lathe(prof, (0, 0, 0), 'x', ty, n, 48, angle=40), (0, 0, 0)); d0 = h * .30       # the disc sits towards the outer face
    lp = [(-h * .84, rim + .012), (-h * .90, rim + .010), (-h * .90, rim - .003), (-h * .70, rim - .014), (-h * .45, rim - .018), (-h * .2, rim - .040), (h * .3, rim - .040), (h * .5, rim - .018), (h * .72, rim - .014), (h * .90, rim - .003), (h * .905, rim + .010), (h * .84, rim + .012)]; o = lathe(lp, (0, 0, 0), 'x', st, n, 48, angle=35)
    if sum(p.area * (-(p.normal.y * p.center.y + p.normal.z * p.center.z)) for p in o.data.polygons) < 0: o.data.flip_normals()
    rd = rim - .038; dx = curve([(0, d0 + .034), (hr * 1.45, d0 + .034), (hr * 1.75, d0 + .010), (rd * .78, d0 + .020), (rd * .92, d0 + .004), (rd * 1.01, d0 - .022)], .008)
    circ = lambda cy, cz, r, k=16: [(cy + r * math.cos(2 * math.pi * i / k), cz + r * math.sin(2 * math.pi * i / k)) for i in range(k)]; D = lambda a, b, o_=0.: V3((dx(math.hypot(a, b)) + o_, a, b)); rh = (hr * 1.75 + rd * .92) / 2; hs = (rd * .92 - hr * 1.75) * .36
    sheet(D, circ(0, 0, rd, 40), st, n, .008, 0, .0015, [circ(rh * math.cos(t), rh * math.sin(t), hs, 10) for t in [2 * math.pi * (i + .5) / holes for i in range(holes)]], da=rd / 6, db=rd / 6, both=True, seg=1)
    for i in range(nuts): t = 2 * math.pi * i / nuts; a, b = hr * 1.12 * math.cos(t), hr * 1.12 * math.sin(t); cyl((dx(0) + .012, a, b), .0135 * hr / .075, .024, 'x', nu, n, 6, .002); cyl((dx(0) + .024, a, b), .007 * hr / .075, .016, 'x', nu, n, 6, .001)
    lathe([(d0 - .06, hr * .62), (d0 + .052, hr * .62), (d0 + .066, hr * .54), (d0 + .070, hr * .30), (d0 + .070, 0)], (0, 0, 0), 'x', st, n, 20); facing(lathe([(-h * .2, 0), (-h * .2, rd * .60), (-h * .3, rd * .80), (-h * .02, rd * .84), (d0 - .05, rd * .84), (d0 - .05, 0)], (0, 0, 0), 'x', dk, n, 24), (0, 0, 0)); tube([(h * .55, 0, rim - .022), (h * .80, 0, rim - .045)], .004, nu, n, 0, 5)
    return dict(tint=None, pivots={})

# ---------- files ----------
def levels():
    """-1 always there and never simplified, 0 always there, 1 gone far away, 2 gone at middle distance too"""
    for o in PARTS:
        P_ = np.array([v.co for v in o.data.vertices]); d = float(np.linalg.norm(np.ptp(P_, 0))); th = float(np.sort(np.ptp(P_, 0))[1]); lamp = not o.data.materials[0]['slot'] if 'slot' in o.data.materials[0] else True
        k = 0 if lamp and d > .06 else 2 if d < .11 else 1 if d < .34 or th < .03 or o.data.materials[0].name == 'under' and P_[:, 2].max() < .75 and d < 1.2 else 0; k = o.get('lvl', k); a = o.data.attributes.new('lvl', 'INT', 'FACE'); a.data.foreach_set('value', [k] * len(o.data.polygons))
def unwrap(size, weight):
    for o in PARTS: [o.data.uv_layers.remove(x) for x in list(o.data.uv_layers)]; o.data.uv_layers.new(name='UVMap')
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in PARTS]; bpy.context.view_layer.objects.active = PARTS[0]; edit = lambda: (bpy.ops.object.mode_set(mode='EDIT'), bpy.ops.mesh.select_all(action='SELECT'), bpy.ops.uv.select_all(action='SELECT'))
    edit(); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=.3, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    for o in PARTS:
        n = o.name.split('.')[0]; P_ = np.array([v.co for v in o.data.vertices]); lo, hi = P_.min(0), P_.max(0); m = o.data.materials[0]; k = weight(n, m.name, lo, hi) if weight else 1.
        if not m.get('slot') and not weight: k = 1.
        if not m.get('slot'): k = .05
        x = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers[0].data.foreach_get('uv', x); o.data.uv_layers[0].data.foreach_set('uv', x * k)
    edit(); bpy.ops.uv.pack_islands(margin=2.5 / size, rotate=True, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
def weigh(n, m, lo, hi):
    if m in ('under', 'hole') or hi[2] < .58: return .45
    if n == 'cabin': return .62
    if m in ('liner',): return .4
    return 1.25 if n.startswith(('door', 'hood', 'windshield')) else 1.
def outward(J):
    """glass and lamps are drawn from one side only: turn closed pieces that came out inside out"""
    me = J.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); plainm = {i for i, m in enumerate(me.materials) if not m.get('slot')}; seen, bad = set(), []
    for f in bm.faces:
        if f.index in seen or f.material_index not in plainm: continue
        isl, todo = [], [f]; seen.add(f.index)
        while todo:
            a = todo.pop(); isl.append(a)
            for e in a.edges:
                for b in e.link_faces:
                    if b.index not in seen: seen.add(b.index); todo.append(b)
        if all(e.is_manifold for a in isl for e in a.edges):
            c = isl[0].calc_center_median(); vol = sum((v[0].co - c).cross(v[1].co - c).dot(v[2].co - c) for a in isl for i in range(1, len(a.verts) - 1) for v in [(a.verts[0], a.verts[i], a.verts[i + 1])])
            if vol < 0: bad += [a.index for a in isl]
    bm.free(); [me.polygons[i].flip() for i in bad]; me.update(); print('turned', len(bad), flush=True)
def lighter(J, lvl, target):
    """copy for a distance: small things gone, the rest simplified down to `target` triangles"""
    v = np.empty(len(J.data.polygons), int); J.data.attributes['lvl'].data.foreach_get('value', v); flat = {i for i, m in enumerate(J.data.materials) if m.name in ('boxskin', 'plywood')}; v = np.array([-1 if k == 0 and p.material_index in flat else k for k, p in zip(v, J.data.polygons)]); out = []; act = lambda o: (bpy.ops.object.select_all(action='DESELECT'), o.select_set(True), setattr(bpy.context.view_layer.objects, 'active', o))
    for want in (v < 0, (v >= 0) & (v < 3 - lvl)):
        if not want.any(): continue
        o = J.copy(); o.data = J.data.copy(); bpy.context.scene.collection.objects.link(o); bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if not want[f.index]], context='FACES'); bm.to_mesh(o.data); bm.free(); out.append(o)
    o = out[-1]; t = tri(o.data); target -= tri(out[0].data) if len(out) > 1 else 0
    if t > target: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = target / t; act(o); bpy.ops.object.modifier_apply(modifier='d')
    act(o); [x.select_set(True) for x in out]; len(out) > 1 and bpy.ops.object.join(); o = bpy.context.object; bpy.ops.mesh.customdata_custom_splitnormals_clear(); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38)); o['names'] = J['names']; print('level', lvl, t, '->', tri(o.data), flush=True); return o
def finish(f, spin={}, orm=.5, parent={}):
    """last touches on a written file: unit normals, turned axes (spin: node -> matrix), empty wheel nodes, smaller roughness picture"""
    import cv2; b = open(f, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); B = bytearray(b[28 + n:])
    def arr(k): a = j['accessors'][k]; return np.frombuffer(B, {5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']], a['count'] * {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']], j['bufferViews'][a['bufferView']]['byteOffset']).reshape(a['count'], -1)
    j['nodes'] = [x for x in j['nodes'] if j['meshes'][x['mesh']]['primitives']]
    for x in j['nodes']:
        R = np.array(spin[x['name']].to_3x3()) if x['name'] in spin else None
        for p in j['meshes'][x['mesh']]['primitives']:
            P_, N, I = arr(p['attributes']['POSITION']), arr(p['attributes']['NORMAL']), arr(p['indices']).reshape(-1, 3); L = np.linalg.norm(N, axis=1); F = np.cross(P_[I[:, 1]] - P_[I[:, 0]], P_[I[:, 2]] - P_[I[:, 0]]).astype(float); S = np.zeros((len(P_), 3)); [np.add.at(S, I[:, k], F) for k in range(3)]; l = np.linalg.norm(S, axis=1, keepdims=True); S = np.where(l > 1e-12, S / np.maximum(l, 1e-12), [0, 1, 0]); N[:] = np.where(L[:, None] > .5, N / np.maximum(L, 1e-9)[:, None], S)
            if R is not None: P_[:] = P_ @ R; N[:] = N @ R; a = j['accessors'][p['attributes']['POSITION']]; a['min'], a['max'] = P_.min(0).tolist(), P_.max(0).tolist()
        if R is not None: k = spin[x['name']].to_quaternion(); x['rotation'] = [round(v, 6) for v in (k.x, k.y, k.z, k.w)]
    for k, (x, y, z, turn, sc) in sorted(WHEEL.items()): j['nodes'].append(dict(name=k, translation=[round(x, 4), round(z, 4), round(-y, 4)], **(dict(rotation=[0, 1, 0, 0]) if turn else {}), **(dict(scale=[sc] * 3) if sc != 1 else {})))
    at = {x['name']: i for i, x in enumerate(j['nodes'])}; kids = set()
    for a, b in parent.items():       # carried along by another node
        if a in at and b in at: x, y = j['nodes'][at[a]], j['nodes'][at[b]]; x['translation'] = [p - q_ for p, q_ in zip(x.get('translation', (0, 0, 0)), y['translation'])]; y.setdefault('children', []).append(at[a]); kids.add(at[a])
    j['scenes'][0]['nodes'] = [i for i in range(len(j['nodes'])) if i not in kids]; j['asset']['generator'] = 'meshmoor cars'; im = {i['bufferView']: k for k, i in enumerate(j.get('images', []))}; out = b''
    for v, d in enumerate(j['bufferViews']):
        x = bytes(B[d['byteOffset']:d['byteOffset'] + d['byteLength']])
        if im.get(v) == 2: x = cv2.imencode('.jpg', cv2.resize(cv2.imdecode(np.frombuffer(x, np.uint8), 1), None, fx=orm, fy=orm, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tobytes()
        d['byteOffset'], d['byteLength'] = len(out), len(x); out += x + b'\0' * (-len(x) % 4)
    j['buffers'][0]['byteLength'] = len(out); t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(f, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(out)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(out), 0x004E4942) + out); print('  ', os.path.basename(f), f'{os.path.getsize(f) / 1e6:.2f} MB', len(j['nodes']), 'nodes')

TRUCKS = dict(truck_flatbed=(flatbed, '平斗小貨車', 'truck_wheel_small', 12500, 3400),
    truck_canvas=(canvas, '帆布篷小貨車', 'truck_wheel_small', 14000, 4000),
    truck_box=(boxtruck, '3.5 噸箱型貨車', 'truck_wheel', 14000, 3800),
    truck_garbage=(garbage, '垃圾車', 'truck_wheel', 14500, 4000),
    truck_mixer=(mixer, '水泥預拌車', 'truck_wheel', 15000, 4000))
WHEELS = dict(truck_wheel_small=(lambda: wheel(.29, .165, .175, 5, 8, .055), '小貨車輪子', None, 1500, 700),
    truck_wheel=(lambda: wheel(.40, .235, .255, 8, 8, .092), '貨車輪子', None, 1700, 700))
def main():
    n = sys.argv[2]; fn, _, _, mid, far = (TRUCKS | WHEELS)[n]; SIZE = int(os.environ.get('SIZE', 2048 if n in TRUCKS else 1024)); keep = f'{W}/{n}.blend'; reset(); info = None
    if '--again' in sys.argv:
        info = json.load(open(f'{W}/{n}.json')); WHEEL.update(info['wheel']); bpy.ops.wm.open_mainfile(filepath=keep); J = next(o for o in bpy.data.objects if 'names' in o); MATS.update({m.name: dict(m=m, slot=m.get('slot')) for m in bpy.data.materials})
    else:
        info = fn(); info['pivots'].update(TURN); info['spin'] = {k: [list(r) for r in m] for k, m in info.get('spin', {}).items()}; info['wheel'] = dict(WHEEL); C = {}
        for o in PARTS: k = o.name.split('.')[0]; C[k] = C.get(k, 0) + tri(o.data)
        print(n, 'tris', sum(C.values()), C, flush=True)
        if '--count' in sys.argv: Q = {}; [Q.__setitem__(k, Q.get(k, 0) + tri(o.data)) for o in PARTS for k in [(o.name.split('.')[0], o.data.materials[0].name, tri(o.data))]]; print(sorted(Q.items(), key=lambda x: -x[1])[:28]); return
        if '--look' in sys.argv: views(n); return
        levels(); unwrap(SIZE, weigh if n in TRUCKS else None); far_off = Matrix.Translation((20, 0, 0)); [o.data.transform(far_off) for o in PARTS if o.name.split('.')[0] in info.get('apart', ())]        # what spins is baked by itself, so no shadow of a fixed part turns with it
        J = bake(list(PARTS), n, SIZE, uv=False, quality=86, margin=4)
        if info.get('apart'):
            for v in J.data.vertices: v.co.x -= 20 * (v.co.x > 10)
        json.dump(info, open(f'{W}/{n}.json', 'w')); bpy.ops.wm.save_as_mainfile(filepath=keep)
    outward(J); import cv2; [cv2.imwrite(f'{W}/{n}_{k}_{t}.jpg', cv2.resize(cv2.imread(f'{W}/{n}_{t}.jpg'), None, fx=f, fy=f, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88]) for k, f in (('mid', .5), ('far', .25)) for t in ('c', 'n', 'orm')]
    a = dict(pivots=info['pivots'], tints={k: v for k, v in dict(Paint=info['tint'], **info.get('tints', {})).items() if v}, double=('Trim', 'Paint', 'Canvas', 'Body', 'Box', 'Drum', 'Stripe') if n in TRUCKS else ()); P_ = f'{OUT}/{V}/{n}'; spin = {k: Matrix(m) for k, m in info['spin'].items()}
    r = write(P_ + '.glb', J, n, **a); r['tris_mid'] = write(P_ + '_mid.glb', lighter(J, 1, mid), n + '_mid', **a)['tris']; r['tris_far'] = write(P_ + '_far.glb', lighter(J, 2, far), n + '_far', **a)['tris']; [finish(P_ + s + '.glb', spin, parent=info.get('parent', {})) for s in ('', '_mid', '_far')]
    r['pivots'] = {k: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)] for k, v in info['pivots'].items()}; r['nodes'] = json.loads(J['names']); r['wheels'] = {k: dict(at=[round(v[0], 4), round(v[2], 4), round(-v[1], 4)], **(dict(turn=180) if v[3] else {}), **(dict(scale=v[4]) if v[4] != 1 else {})) for k, v in info['wheel'].items()}; json.dump(r, open(f'{W}/info_{n}.json', 'w'))
def views(n):
    L = np.array([v.co for o in PARTS for v in o.data.vertices]); lo, hi = L.min(0), L.max(0); s = float(max(hi - lo)); c = (lo + hi) / 2
    for k, d in dict(front=(.75, -1.25, .38), back=(-.8, 1.25, .45), side=(1.6, 0, .05)).items():
        if len(sys.argv) > 4 and k not in sys.argv[4]: continue
        look(f'{W}/look_{n}_{k}.jpg', tuple(c + np.array(d) * s * 1.05), tuple(c), (1000, 700), 36, 16)
def index():
    f = OUT + '/index.json'; J = json.load(open(f, encoding='utf8')); I = J['categories'].setdefault(V, dict(zh='汽車', items={}))['items']
    for n, (_, zh, wh, _, _) in (TRUCKS | WHEELS).items():
        g = f'{W}/info_{n}.json'
        if not os.path.exists(g): continue
        i = json.load(open(g)); e = dict(zh=zh, file=f'{V}/{n}.glb', mid=f'{V}/{n}_mid.glb', far=f'{V}/{n}_far.glb', tris=i['tris'], tris_mid=i['tris_mid'], tris_far=i['tris_far'], size=i['size'], parts=[k for k in i['nodes'] if k != 'body'] if wh else [])
        if i['pivots']: e['pivots'] = i['pivots']
        if wh: e['wheel'] = f'{V}/{wh}.glb'; e['wheels'] = i['wheels']
        if n in NOTE: e['note'] = NOTE[n]
        I[n] = e
    open(f, 'w', encoding='utf8').write(json.dumps(J, ensure_ascii=False, indent=1) + '\n')
NOTE = dict(truck_flatbed='藍色小發財型。輪子用 truck_wheel_small，掛在 wheel_* 空節點；改顏色改 Paint；三面斗板 gate_l、gate_r、tailgate 可放下',
    truck_canvas='後輪是雙輪。藏起 canvas 節點就只剩棚架 bows；車身改 Paint、帆布改 Canvas', truck_box='後輪是雙輪。車頭改 Paint、車廂改 Box；cargo_door_l、cargo_door_r、side_door 可開，裡面是空的',
    truck_garbage='後輪是雙輪。車頭改 Paint、車斗改 Body；tailgate 可掀、packer 是壓板；屋頂有喇叭和警示燈（材質 Beacon）', truck_mixer='三軸，後輪是雙輪。滾筒 drum 繞自己的 Z 軸轉；車頭改 Paint、滾筒改 Drum、螺旋色帶改 Stripe；chute 是出料槽，可左右擺')
if __name__ == '__main__': index() if sys.argv[2] == '--index' else main()
