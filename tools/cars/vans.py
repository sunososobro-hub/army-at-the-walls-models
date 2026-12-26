"""Five street cars of our own design (no real make, no badge, no plate, no company name): small SUV, family SUV, seven-seater with sliding doors, square van, estate taxi; and their wheels.
  python3 tools/cars/vans.py <out folder> <name> [--draft]     --draft: no baking, flat colours, near model only
  python3 tools/cars/vans.py <out folder> pack <name> ...       shrink the pictures, copy the files to the shelf and write index.json (WORK as when they were made)
How a car is made: one smooth skin per car (Skin), wrapped round nose and tail. Every panel is an outline drawn on that skin (sheet), so light runs on over the gaps.
Coordinates on the skin: u along the car (equal to y on the flanks, going on round the corners), z up. On the nose `a` and on the tail `b` count from the middle, left is +."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'offroad'))
from kit import *
import kit
from bisect import bisect_right
from pickup import soft, rr, inset, dense, arc, pad
OUT = sys.argv[1]; DRAFT = '--draft' in sys.argv; PIV = {}; COARSE = 1.35
def box(*a, seg=1, **k): return kit.box(*a, seg=seg, **k)
lerp = lambda a, b, t: a + (b - a) * t
def sstep(x, a, b): t = min(1., max(0., (x - a) / (b - a))); return t * t * (3 - 2 * t)

def curve(P):
    """smooth curve through points without overshoot (monotone cubic); straight on beyond the ends"""
    X = [p[0] for p in P]; Y = [p[1] for p in P]; n = len(P); h = [X[i + 1] - X[i] for i in range(n - 1)]; d = [(Y[i + 1] - Y[i]) / h[i] for i in range(n - 1)]
    m = [d[0]] + [0 if d[i - 1] * d[i] <= 0 else 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i]) for i in range(1, n - 1)] + [d[-1]]
    def f(x):
        if x <= X[0]: return Y[0] + m[0] * (x - X[0])
        if x >= X[-1]: return Y[-1] + m[-1] * (x - X[-1])
        i = bisect_right(X, x) - 1; t = (x - X[i]) / h[i]; a, b = t * t * (3 - 2 * t), t * (1 - t)
        return Y[i] * (1 - a) + Y[i + 1] * a + h[i] * b * (m[i] * (1 - t) - m[i + 1] * t)
    return f

class Round:
    """a quarter of a superellipse, half width w, depth d, exponent n, walked at even speed"""
    def __init__(s, w, d, n):
        P = [(math.cos(t) ** (2 / n), math.sin(t) ** (2 / n)) for t in [math.pi / 2 * i / 3000 for i in range(3001)]]; L = [0]
        for a, b in zip(P, P[1:]): L.append(L[-1] + math.hypot((b[0] - a[0]) * w, (b[1] - a[1]) * d))
        s.L = L[-1]; s.K = 400; s.T = []; j = 0
        for k in range(s.K + 1):
            q = s.L * k / s.K
            while j < 2999 and L[j + 1] < q: j += 1
            f = (q - L[j]) / max(1e-12, L[j + 1] - L[j]); s.T.append((lerp(P[j][0], P[j + 1][0], f), lerp(P[j][1], P[j + 1][1], f)))
    def at(s, l):
        k = max(0, min(1, l / s.L)) * s.K; i = min(s.K - 1, int(k)); a, b = s.T[i], s.T[i + 1]; return lerp(a[0], b[0], k - i), lerp(a[1], b[1], k - i)

class Skin:
    """wide(z): half width; nose(z), tail(z): y of the middle line; yf, yr: where the corners start; nf, nr: how square they are; press(y, z): creases;
    ft(y), rail(y): upper edge before and behind the pillar foot ya; the skin rolls in below it with radius r0, r1
    rake(z): how far the whole nose leans back at this height (cars without a bonnet), fading out over `run` metres of flank"""
    def __init__(s, wide, nose, tail, yf, yr, nf, nr, ft, rail, ya, yh, press=lambda y, z: 0, bow=.02, r0=.055, r1=.10, rake=None, run=1.):
        s.rake, s.run = rake, run; s.wide, s.nose, s.tail, s.yf, s.yr, s.press, s.bow = wide, nose, tail, yf, yr, press, bow; w = wide(.7); s.top = lambda y: (ft(y), r0, 1 - sstep(y, ya - .30, ya - .03)) if y < ya else (rail(max(y, yh)), r1, 1)
        s.F, s.R = Round(w, yf - nose(.6), nf), Round(w, tail(.6) - yr, nr); s.u0, s.u1 = yf - s.F.L, yr + s.R.L; s.nf, s.nr = nf, nr
    def half(s, y, z):
        x = s.wide(z) + s.press(y, z) - s.bow * ((y - .1) / 1.6) ** 2; t, r, m = s.top(y); q = min(.985, max(0, .93 * (z - t + r) / r)); return x - m * r * (1 - math.sqrt(1 - q * q))
    def raw(s, u, z):
        if s.rake: p = s.raw_(u, z); p.y += s.rake(z) * (1 - sstep(u, s.yf, s.yf + s.run)); return p
        return s.raw_(u, z)
    def raw_(s, u, z):
        if u < s.yf: X, Y = s.F.at(s.yf - u); return Vector((s.half(s.yf, z) * X, s.yf - (s.yf - s.nose(z)) * Y, z))
        if u > s.yr: X, Y = s.R.at(u - s.yr); return Vector((s.half(s.yr, z) * X, s.yr + (s.tail(z) - s.yr) * Y, z))
        return Vector((s.half(u, z), u, z))
    def pn(s, u, z, e=.004):
        lo, hi = u - e, u + e
        P = s.raw(u, z); du = (s.raw(hi, z) if hi < s.u1 else P) - (s.raw(lo, z) if lo > s.u0 else P); dz = s.raw(u, z + e) - s.raw(u, z - e)
        if u <= s.u0 + 1e-6: du = Vector((1, 0, 0))
        if u >= s.u1 - 1e-6: du = Vector((-1, 0, 0))
        return P, du.cross(dz).normalized()
    def side(s, k):
        def f(u, z): P, N = s.pn(u, z); return (P, N) if k > 0 else (Vector((-P.x, P.y, P.z)), Vector((-N.x, N.y, N.z)))
        return f
    def front(s, a, z): return s.side(1 if a >= 0 else -1)(s.u0 + abs(a), z)
    def rear(s, b, z): return s.side(1 if b >= 0 else -1)(s.u1 - abs(b), z)
def on(f, u, z, o=0.): P, N = f(u, z); return P + N * o
def numeric(f, e=.004, flip=1):
    """surface point function -> point and normal"""
    def g(a, b): n = (f(a + e, b) - f(a - e, b)).cross(f(a, b + e) - f(a, b - e)).normalized() * flip; return f(a, b), n
    return g

def shape(V, F, N, mat, node, uv=None):
    """mesh with given vertex normals; faces are turned to agree with them"""
    G_ = []
    for f in F:
        a = sum((V[i].cross(V[f[(k + 1) % len(f)]]) for k, i in enumerate(f)), Vector()); G_.append(f if a.dot(sum((N[i] for i in f), Vector())) >= 0 else f[::-1])
    me = bpy.data.meshes.new('s'); me.from_pydata([tuple(v) for v in V], [], G_); me.polygons.foreach_set('use_smooth', [True] * len(G_))
    if uv:
        l = me.uv_layers.new(name='UVMap').data
        for p in me.polygons:
            for i in p.loop_indices: l[i].uv = uv[me.loops[i].vertex_index]
    o = add(me, mat, node, 0, smooth=False); me.normals_split_custom_set_from_vertices([tuple(n) for n in N]); o['sheet'] = bool(uv); return o
def crossing(L):
    """first place where outlines cross each other or themselves"""
    E = [(a, b) for P in L for a, b in zip(P, list(P[1:]) + [P[0]])]; o = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    for i, (a, b) in enumerate(E):
        for c, d in E[i + 1:]:
            if max(a[0], b[0]) < min(c[0], d[0]) or max(c[0], d[0]) < min(a[0], b[0]): continue
            if o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0: return a
def unloop(P, reach=9):
    """cut off the small knots that moving an outline inwards leaves in tight corners"""
    P = [tuple(p) for p in P]; o = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); i = 0
    while i < len(P) and len(P) > 6:
        n = len(P); a, b = P[i], P[(i + 1) % n]; hit = None
        for k in range(2, min(reach, n - 2)):
            c, d = P[(i + k) % n], P[(i + k + 1) % n]; p, q = o(a, b, c), o(a, b, d)
            if p * q < 0 and o(c, d, a) * o(c, d, b) < 0: t = p / (p - q); hit = (k, (lerp(c[0], d[0], t), lerp(c[1], d[1], t)))
        if hit: drop = {(i + j) % n for j in range(1, hit[0] + 1)}; P = [q for j, q in enumerate(P[:i + 1]) if j not in drop] + [hit[1]] + [q for j, q in enumerate(P) if j > i and j not in drop]; i = max(0, i - reach)
        else: i += 1
    return P
def sheet(poly, fn, mat, node='body', t=.016, holes=(), du=.08, dv=.045, off=0., edge=.004, cu=(), cv=(), rim=True, warp=None):
    """an outline (with holes) on a surface fn(a, b) -> point, normal: cut into a grid, bent, its edge rounded and folded in by t. cu, cv: extra cuts; warp(a): the rows run along this line, extra rows close below it"""
    if warp: h = warp; bend = lambda P: [(a, b - h(a)) for a, b in dense(P, .10)]; f0 = fn; fn = lambda a, b: f0(a, b + h(a)); poly, holes, cv = bend(poly), [bend(q) for q in holes], (-.115, -.095, -.075, -.055, -.037, -.020) + tuple(c - h(1.5) for c in cv)
    poly, holes = unloop(poly), [unloop(q) for q in holes]
    if DRAFT and crossing([poly, *holes]): print('CROSSING', mat['m'].name, node, crossing([poly, *holes]))
    du *= COARSE; dv *= COARSE; bm = bmesh.new()
    for loop in (poly, *holes):
        v = [bm.verts.new((a, b, 0)) for a, b in loop]
        for a, b in zip(v, v[1:] + v[:1]): bm.edges.new((a, b))
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bm.edges[:], normal=(0, 0, 1))
    for ax, d, more in ((0, du, cu), (1, dv, cv)):
        lo, hi = min(p[ax] for p in poly), max(p[ax] for p in poly); n = max(1, round((hi - lo) / d)); C = [c for c in more if lo + .006 < c < hi - .006]; C += [c for c in [lo + (hi - lo) * i / n for i in range(1, n)] if all(abs(c - q) > d * .4 for q in C)]
        for c in C: q = [0, 0, 0]; q[ax] = 1; p = [0, 0, 0]; p[ax] = c; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=.005, plane_co=p, plane_no=q)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.003); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:]); bmesh.ops.join_triangles(bm, faces=bm.faces[:], angle_face_threshold=.1, angle_shape_threshold=3.1); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.verts.index_update()
    O2 = {}; B = []
    for e in bm.edges:
        if len(e.link_faces) == 1:
            a, b = e.verts; m = e.link_faces[0].calc_center_median(); d = (b.co - a.co).normalized(); n = Vector((d.y, -d.x, 0)); n = n if n.dot(a.co - m) > 0 else -n; B.append((a.index, b.index))
            for q in (a, b): O2[q.index] = O2.get(q.index, Vector()) + n
    P2 = [v.co.copy() for v in bm.verts]; F = [[v.index for v in f.verts] for f in bm.faces]; bm.free(); O2 = {i: v.normalized() if v.length > 1e-6 else Vector((1, 0, 0)) for i, v in O2.items()}; V = []; N = []; UV = []
    rim = rim and t > 0
    for i, p in enumerate(P2):
        q = p - O2[i] * edge if rim and i in O2 else p; a, n = fn(q.x, q.y); V.append(a + n * off); N.append(n); UV.append((q.x, q.y))
    if rim:
        I = {}
        for i, d in O2.items():
            p = P2[i]; a, n = fn(p.x, p.y); q = p + d * .002; o3 = (fn(q.x, q.y)[0] - a).normalized(); I[i] = len(V); V += [a + n * (off - edge * .7), a + n * (off - t)]; N += [(n + o3).normalized(), (n * .15 + o3).normalized()]; UV += [(q.x, q.y), (p.x + d.x * t, p.y + d.y * t)]
        F += [[a, b, I[b], I[a]] for a, b in B] + [[I[a], I[b], I[b] + 1, I[a] + 1] for a, b in B]
    return shape(V, F, N, mat, node, UV)

# ---------- outlines ----------
def clip(P, f, line=None):
    """part of an outline where f(p) > 0; line(t) -> point between the two crossings, else straight"""
    out = []; X = []
    for i, p in enumerate(P):
        q = P[(i + 1) % len(P)]; a, b = f(p), f(q)
        if a > 0: out.append(tuple(p))
        if (a > 0) != (b > 0):
            lo, hi = (p, q) if a > 0 else (q, p)
            for _ in range(30): m = (lerp(lo[0], hi[0], .5), lerp(lo[1], hi[1], .5)); lo, hi = (m, hi) if f(m) > 0 else (lo, m)
            out.append(tuple(lo)); X.append(len(out) - 1)
    if line and len(X) == 2:
        i, j = X if X[1] - X[0] == 1 else (X[1], X[0]); a, b = out[i], out[j]; mid = [line(a, b, k / 12) for k in range(1, 12)]; out = out[:i + 1] + mid + out[i + 1:] if i < j else out + mid
    return out
def area(P): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) / 2
def ccw(P): return P if area(P) > 0 else P[::-1]
def clean(P, d=.004):
    out = []
    for p in P:
        if not out or math.dist(p, out[-1]) > d: out.append(tuple(p))
    while len(out) > 3 and math.dist(out[0], out[-1]) <= d: out.pop()
    return out
def shrink(P, d): return clean(inset(ccw(clean(P)), d))
mir = lambda P: [(-a, b) for a, b in P][::-1]
sym = lambda P: P + [(-a, b) for a, b in reversed(P) if abs(a) > 1e-6]
def ring(P, fn, prof, mat, node='body', angle=50, closed=True):
    """a moulding along an outline; prof: (distance inwards, height over the skin)"""
    P = clean(P); R = [inset(P, d) if closed else P for d, _ in prof]; n = len(P); loft([[on(fn, *R[k][i % n], prof[k][1]) for k in range(len(prof))] for i in range(n + (1 if closed else 0))], mat, node, angle=angle)
def bead(L, fn, r, mat, node='body', off=0., seg=6, flat=1.):
    """a round strip along a line on the skin"""
    tube([on(fn, a, b, off) for a, b in L], r, mat, node, 0, seg)

# ---------- colours and surfaces ----------
def mats(tint, coarse=1.35):
    global COARSE
    COARSE = coarse
    global paint, black, gloss, rubber, dark, seat, cloth, chrome, alloy, silver, web, carpet, glass, lens, lamp, tail, amber, mirr, screen, white, TINT, redin
    TINT = tint
    if DRAFT:
        def surface(n, c, r=.6, m=0., slot='Trim', **k): return plain('Paint' if slot == 'Paint' else n, tint if slot == 'Paint' else c, r, m)
    else: surface = kit.surface
    def coat(g, c, r, me, bump):
        """washed last month: even gloss, a grey film low down and behind the wheels, thin runs under the edges"""
        sx = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, sx.inputs[0]); z = sx.outputs[2]; low = g.m('SUBTRACT', 1., g.step(z, .24, .78)); f = g.m('MULTIPLY', g.step(g.m('ADD', g.m('MULTIPLY', low, .8), g.m('MULTIPLY', g.m('SUBTRACT', g.noise(5, 8, .68), .5), .9)), .30, 1.0), .42)
        film = g.m('MULTIPLY', g.step(g.noise(2.2, 6, .6), .42, .75), .055); run = g.m('MULTIPLY', g.step(g.noise(15, 4, .6, stretch=(1, 1, .04)), .55, .72), .05); f = g.m('ADD', f, g.m('ADD', film, run)); r = g.m('ADD', .20, g.m('MULTIPLY', g.m('SUBTRACT', g.noise(9, 5), .5), .05))
        return g.mix(f, c, (.50, .47, .42)), g.m('ADD', r, g.m('MULTIPLY', f, .75)), me, 0.
    def sewn(g, c, r, me, bump):
        sx = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, sx.inputs[0]); q = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', g.m('SUBTRACT', sx.outputs[2], sx.outputs[1]), .075)), .5)); k = g.m('SUBTRACT', 1., g.step(q, .0, .09)); return g.mix(g.m('MULTIPLY', k, .5), c, (.012, .012, .013)), r, me, g.m('SUBTRACT', bump, g.m('MULTIPLY', k, .004))
    paint = surface('paint', (.86, .86, .86), .22, 0., 'Paint', vary=.02, fn=coat); black = surface('plastic', (.026, .027, .029), .58, 0., grain=.00012, grain_scale=420., mud=.17, mudz=(.18, .70), vary=.08); gloss = surface('gloss', (.010, .010, .011), .16, 0., vary=.05); rubber = surface('rubber', (.013, .013, .013), .72, 0., vary=.1)
    dark = surface('under', (.020, .019, .018), .86, .1, mud=.7, mudz=(.2, .7)); seat = surface('seat', (.060, .060, .064), .80, 0., vary=.12, fn=sewn); cloth = surface('cloth', (.105, .103, .100), .90, 0., vary=.10); carpet = surface('carpet', (.030, .030, .031), .95, 0., vary=.2); chrome = surface('steel_chrome', (.62, .63, .64), .16, 1., vary=.05); alloy = surface('steel_alloy', (.50, .51, .52), .30, .85, vary=.05, mud=.3, mudz=(.2, .6)); silver = surface('silver', (.34, .35, .36), .38, .6, vary=.06, mud=.25, mudz=(.2, .6)); web = surface('web', (.030, .030, .032), .85, 0.); redin = surface('red_in', (.34, .012, .010), .30, 0.); white = surface('white', (.72, .73, .74), .35, 0., vary=.03)
    glass = plain('Glass', (.045, .060, .058), .04, 0., .52); lens = plain('LampGlass', (.80, .84, .86), .03, 0., .20); lamp = plain('Headlight', (.92, .94, .95), .10); tail = plain('Taillight', (.42, .010, .012), .12); amber = plain('Indicator', (.80, .26, .03), .18); mirr = plain('Mirror', (.75, .78, .80), .05, 1.); screen = plain('Screen', (.012, .015, .020), .12)

# ---------- the parts every car has ----------
class Car:
    """yw: wheel places (front, rear), rw, ra: wheel and arch radius; sill: lower edge of the doors; belt(y), rail(y): window line and roof edge; ft(y): edge of the bonnet
    A: windscreen pillar in side view (foot, head); door: outline of the whole door opening; yb: seam between the doors"""
    def __init__(s, **k): s.__dict__.update(k)
    def edgeline(s, u): return s.rail(max(s.A[1][0], min(u, s.skin.yr)))
    def arch(s, i, r, a0=0, a1=180, n=24): return arc(s.yw[i], s.rw, r, a0, a1, n)
    def ws(s, u, v):
        """windscreen: u from side to side (-1 .. 1), v from foot to head"""
        (y0, z0), (y1, z1) = s.A; y, z = lerp(y0, y1, v), lerp(z0, z1, v) + s.abow * 4 * v * (1 - v); k = 1 - u * u; x = s.skin.half(y, z); return Vector((u * x, y - k * lerp(s.b0, s.b1, v), z + k * lerp(.012, s.crown(y1 - s.b1), v)))
    def crown(s, y): return s.crn
    def H(s, x, y): xe = max(.05, s.skin.half(min(max(y, s.A[1][0]), s.skin.yr), s.rail(y))); return Vector((x, y, s.rail(y) + s.crown(y) * (1 - min(1.2, abs(x) / xe) ** 2.2)))
    def hoodedge(s, y):
        k = s.skin
        if y >= k.yf: return k.half(y, s.ft(y))
        z = s.ft(y); d = k.yf - k.nose(z); q = min(1, (k.yf - y) / d); return max(.02, k.half(k.yf, z) * (1 - q ** k.nf) ** (1 / k.nf))
    def bonnet(s, x, y): c = s.hoodc * sstep(y, s.y0, s.y0 + .55); r = min(1.1, abs(x) / s.hoodedge(y)); return Vector((x, y, s.ft(y) + c * (1 - r ** 2.6) + s.hoodp(x, y) * sstep(y, s.y0 + .02, s.y0 + .30)))
    def edge_at(s, a, d=0.):
        """height of the bonnet gap on the nose at distance a from the middle"""
        z = s.ft(s.skin.yf)
        for _ in range(12): z = s.ft(s.skin.raw(s.skin.u0 + abs(a), z).y)
        return z - d

    def under(s, L, fn, w=.020, off=-.016, mat=None, node='body'):
        """dark strip behind a gap, so that nobody looks through the car"""
        A = []
        for i, p in enumerate(L):
            a, b = L[max(0, i - 1)], L[min(len(L) - 1, i + 1)]; d = Vector((b[0] - a[0], b[1] - a[1])).normalized(); A.append((p, Vector((-d.y, d.x)) * w))
        loft([[on(fn, p[0] - n.x, p[1] - n.y, off), on(fn, p[0] + n.x, p[1] + n.y, off)] for p, n in A], mat or rubber, node, angle=80)
    def lining(s, k, rear_u, z0, wins=()):
        """inside of the car behind the rear door, windscreen pillars and header"""
        f = s.skin.side(k); back = lambda u, z: (f(u, z)[0], -f(u, z)[1]); D = ccw(s.door); m = max(p[0] for p in D); E = [p for p in (dense(D, .10) if s.cab else D) if p[0] > m - (.02 if s.cab else .30) and p[1] > z0]; E = sorted(E, key=lambda p: p[1]); zt = s.rail(s.skin.yr) - .03
        P = [(rear_u(z0) + .0, z0), (rear_u(s.belt(s.skin.yr)), s.belt(s.skin.yr)), (rear_u(zt) - .01, zt)] + [(u, s.rail(u) - .03) for u in [lerp(s.skin.yr, E[-1][0] + .02, i / 5) for i in range(6)]] + [(p[0] + .02, p[1]) for p in E[::-1]]; sheet(ccw(clean(P, .01)), back, cloth, 'body', 0, holes=[ccw(inset(ccw(w), .012)) for w in wins], off=.055, du=.16, dv=.12)
        (y0, z0_), (y1, z1) = s.A; Df = sorted([p for p in D if p[1] > s.belt(p[0]) - .02 and p[0] < y1 + .25], key=lambda p: p[1]); S = []
        for i in range(9):
            v = lerp(.0, 1., i / 8); z = lerp(z0_, z1, v); y = lerp(y0, y1, v); j = min(Df, key=lambda p: abs(p[1] - z)); a = s.ws(k * .93, v); b = on(f, j[0] + .02 if s.cab else max(j[0] + .02, y + .05), min(z, j[1]), -.060); c = s.ws(k * .995, v); S.append([c + Vector((0, .010, -.012)), a + Vector((0, .030, -.022)), (a + b) / 2 + Vector((-k * .012, .02, -.01)), b])
        loft(S, cloth, 'body', angle=60)
    def boot(s, y0, z, mat=None):
        """floor of the luggage space, out to the lining"""
        k = s.skin; e = [(k.raw(u, z + .02).x - .045, k.raw(u, z + .02).y - .03) for u in [lerp(y0, k.u1, i / 16) for i in range(17)]]; e[-1] = (0, e[-1][1]); P = ccw(clean(sym([(0, y0)] + e))); sheet(P, lambda x, y: (Vector((x, y, z)), Vector((0, 0, 1))), mat or carpet, 'cabin', .03, du=.4, dv=.4)
    def header(s):
        n = 14; loft([[s.ws(u, .945) + Vector((0, .012, -.014)), s.ws(u, .95) + Vector((0, .055, -.045)), Vector((s.ws(u, 1).x, s.A[1][0] + .20, s.H(s.ws(u, 1).x * .96, s.A[1][0] + .2).z - .040))] for u in [lerp(-.96, .96, i / n) for i in range(n + 1)]], cloth, 'body', angle=60)
    def chassis(s):
        W = s.skin.half(0, .5); mirror(lambda q: box((q * .46, 0, s.sill - .06), (.08, s.yw[1] - s.yw[0] + .9, .09), dark)); box((0, .1, s.sill - .02), (2 * W - .12, s.yw[1] - s.yw[0] - 2 * s.ra + .02, .03), dark)
        nose, end = s.skin.nose(.4), s.skin.tail(.4); box((0, (nose + s.yw[0]) / 2 + .12, .27), (1.0, s.yw[0] - nose - .10, .03), dark); box((0, s.yw[0] - .02, .46), (.95, .70, .36), dark, bev=.04); box((0, (s.yw[1] + end) / 2 - .02, .38), (.95, end - s.yw[1] - .10, .22), dark, bev=.04)
        for i, y in enumerate(s.yw):
            for q in (-1, 1):
                A = [math.radians(-12 + 204 * k / 16) for k in range(17)]; r = s.ra + .012; loft([[(q * x, y + r * math.cos(a), s.rw + r * math.sin(a)) for x in (.56, s.skin.raw(y + r * math.cos(a), max(.2, s.rw + r * math.sin(a))).x - .022)] for a in A], dark, angle=60); prism([(y + r * math.cos(a), s.rw + r * math.sin(a)) for a in A], 'x', q * .55, q * .56, dark, bev=0)
                tube([(q * .52, y + .10, s.rw - .05), (q * .50, y + .06, s.rw + .30)], .032, dark, fil=0, seg=8); tube([(q * .30, y + .02, s.rw - .10), (q * .64, y, s.rw - .06)], .026, dark, fil=0, seg=6)
            tube([(-.60, y, s.rw), (.60, y, s.rw)], .035 if i else .022, dark, fil=0, seg=8)
        tube([(.18, s.yw[0] + .4, .25), (.18, .6, .25), (.30, s.yw[1] - .3, .27), (.50, s.yw[1] + .1, .30), (.52, end - .16, .27)], .030, silver, fil=.12, seg=8, n=3); cyl((.52, end - .30, .27), .085, .30, 'y', silver, seg=12, bev=.02)
    def flank(s, k, rear_u, low, frame=None, lamp_hole=None, win=(), tailtop=None):
        """the big outer side panel: windscreen pillar, roof edge, rear corner. rear_u(z): gap to the tailgate; low: height of the rear bumper gap"""
        f = s.skin.side(k); (y0, z0), (y1, z1) = s.A; g = .0035; n = 10; D = ccw(s.door)
        up = [(lerp(y0, y1, i / n), lerp(z0, z1, i / n) + s.abow * 4 * i / n * (1 - i / n)) for i in range(n + 1)]
        ye = s.skin.yr; top = [(y, s.rail(y)) for y in [lerp(y1, ye, i / 14) for i in range(1, 15)]]
        if s.cab: up = [(s.cab, lerp(s.belt(s.cab), s.roofend(s.cab), i / n)) for i in range(n + 1)]; top = [(u, s.roofend(u)) for u in [lerp(s.cab, s.skin.yf, i / 6) for i in range(1, 7)]] + [(y, s.rail(y)) for y in [lerp(s.skin.yf, ye, i / 20) for i in range(1, 21)]]
        # round the corner the upper edge follows the roof
        ue = rear_u(s.rail(ye)); wrap = [(u, s.roofend(u)) for u in [lerp(ye, ue, i / 10) for i in range(1, 11)]]
        zt = wrap[-1][1]; back = [(rear_u(z), z) for z in [lerp(zt, low, i / 16) for i in range(1, 17)]]
        ar = [p for p in s.arch(1, s.ra, 0, 180, 40) if p[1] < low]; r_in = [p for p in ar if p[0] > s.yw[1]]
        a1 = math.degrees(math.asin(min(1, max(-1, (low - s.rw) / s.ra)))); A = s.arch(1, s.ra, a1, 178, 26)
        # down the door opening: from its lower rear corner over the top to the pillar foot
        i0 = min(range(len(D)), key=lambda i: math.dist(D[i], (s.yw[1] - s.ra, s.sill))); i1 = min(range(len(D)), key=lambda i: math.dist(D[i], (D[0][0], s.belt(D[0][0])))); i1 = min((i for i in range(len(D)) if D[i][1] <= s.belt(D[i][0]) + .004 and D[i][0] < s.yb), key=lambda i: -D[i][1])
        path = []; i = i0
        while True:
            path.append(D[i])
            if i == i1: break
            i = (i + 1) % len(D)
        P = up + top + wrap + back + A + path; P = clean(P[::-1], .006); s.lining(k, rear_u, low - .02, win); ho = [w for w in win] + ([lamp_hole] if lamp_hole else [])
        sheet(P, f, paint, 'body', .03, holes=[ccw(h) for h in ho], du=.075, dv=.045, cv=s.lines, warp=s.edgeline)
    def jamb(s, k):
        """what shows between and behind the doors: dark frame of the opening, middle post"""
        f = s.skin.side(k); D = clean(dense(ccw(s.door), .10), .01); O_, I_ = inset(D, -.012), inset(D, .045); n = len(D); loft([[on(f, *O_[i % n], -.022), on(f, *O_[i % n], -.034), on(f, *I_[i % n], -.040), on(f, *I_[i % n], -.09)] for i in range(n + 1)], rubber, angle=40)
        yb, zt = s.yb, s.rail(s.yb) - .05; loft([[on(f, yb + a, z, o) for a, o in ((-.05, -.10), (-.05, -.034), (.05, -.034), (.05, -.10))] for z in [lerp(s.sill, zt, i / 14) for i in range(15)]], black, angle=30)
    def door_(s, k, nm, P, wmat=None, hy=None, fw=.034, hinge=None, handle=True, winr=.03, card=True, glassin=None, moulding=True, frame=None):
        """one door: lower panel, window frame, glass, lining. P: its outline; hinge: y of the pivot"""
        f = s.skin.side(k); g = .0035; B = s.belt; line = lambda a, b, t: (lerp(a[0], b[0], t), B(lerp(a[0], b[0], t))); Q = shrink(P, g); lo = ccw(clean(clip(Q, lambda p: B(p[0]) - p[1], line))); hi = ccw(clean(clip(Q, lambda p: p[1] - B(p[0]), line)))
        y0, y1 = min(p[0] for p in lo), max(p[0] for p in lo); PIV[nm] = (k * (s.skin.half(hinge if hinge is not None else y0, .7) - .03), hinge if hinge is not None else y0 + .01, s.sill); wm = wmat or gloss; hz = s.hz(hy) if hy is not None else None
        ho = [rr(hy, hz, .185, .066, .026, 4)] if handle and hy is not None else []; sheet(lo, f, paint, nm, .045, holes=ho, du=.075, dv=.045, cv=s.lines, cu=s.ucuts)
        W = glassin or soft(shrink(hi, fw), winr, 3); W = clean(W); sheet(hi, f, frame or wm, nm, .040, holes=[W], du=.14, dv=.09, edge=.003, warp=s.edgeline); ring(W, f, ((-.002, -.003), (.004, -.003), (.007, -.009), (.007, -.030), (-.01, -.034)), rubber, nm); sheet(inset(W, .003), f, glass, nm, 0, off=-.008, du=.14, dv=.09)
        if moulding: a = [(y, B(y)) for y in [lerp(y0 + .004, y1 - .004, i / 12) for i in range(13)]]; loft([[on(f, y, z + d, o) for d, o in ((-.013, .000), (-.011, .005), (.006, .006), (.011, .002), (.012, -.005))] for y, z in a], s.belt_mat, nm, cap=True, angle=50)
        if card:
            C = shrink(clip(lo, lambda p: B(p[0]) - .012 - p[1], lambda a, b, t: (lerp(a[0], b[0], t), B(lerp(a[0], b[0], t)) - .012)), .028); back = lambda u, z: (f(u, z)[0], -f(u, z)[1]); sheet(C, back, cloth, nm, 0, off=.060, du=.2, dv=.12); ym = (y0 + y1) / 2; zz = B(ym) - .20
            sheet(rr(ym, zz, (y1 - y0) * .62, .085, .035), back, black, nm, .045, off=.100, du=.2, dv=.1); s.cab and 'f' in nm[-2:] or sheet(rr(ym, s.sill + .16, (y1 - y0) * .55, .13, .04), back, black, nm, .03, off=.085, du=.2, dv=.1)
        if handle and hy is not None: s.handle(f, nm, ho[0], hy, hz)
    def handle(s, f, nm, Hh, hy, hz):
        """pressed cup with a grip standing over it"""
        loft([[on(f, hy + (y - hy) * a, hz + (z - hz) * b, o) for y, z in Hh + Hh[:1]] for a, b, o in ((1.02, 1.04, -.002), (.96, .90, -.010), (.86, .74, -.022), (.60, .45, -.028))], paint, nm, angle=60); sheet([(hy + (y - hy) * .62, hz + (z - hz) * .47) for y, z in Hh], f, paint, nm, 0, off=-.028)
        S = []
        for y, o, w, t_ in ((-.104, -.004, .024, .006), (-.100, .010, .031, .012), (-.078, .018, .031, .014), (-.04, .023, .027, .013), (0, .025, .026, .013), (.04, .023, .027, .013), (.078, .018, .031, .014), (.100, .010, .031, .012), (.104, -.004, .024, .006)):
            P, N = f(hy + y, hz + .003); up = Vector((0, 0, 1)); S.append([P + N * (o + math.copysign(abs(math.cos(a)) ** .6, math.cos(a)) * t_ / 2) + up * math.copysign(abs(math.sin(a)) ** .6, math.sin(a)) * w / 2 for a in [2 * math.pi * j / 10 for j in range(10)]])
        loft(S, s.grip, nm, cap=True, closed=True, angle=60)
    def cladding(s, k, i, w=.055, mat=None, a0=0, a1=180, off=.012, square=0., r_=None):
        """moulding round a wheel arch"""
        f = s.skin.side(k); A = arc(s.yw[i], s.rw, s.ra - .004, a0, a1, 30); sq = lambda t: 1 + square * abs(math.sin(2 * t)) ** 1.5; B = [(s.yw[i] + (s.ra + w) * sq(t) * math.cos(t), s.rw + (s.ra + w) * sq(t) * math.sin(t)) for t in [math.radians(lerp(a0, a1, j / 30)) for j in range(31)]]
        loft([[on(f, *a, -.035), on(f, *a, off - .004), on(f, lerp(a[0], b[0], .10), lerp(a[1], b[1], .10), off + .003), on(f, lerp(a[0], b[0], .85), lerp(a[1], b[1], .85), off), on(f, *b, off - .005), on(f, *b, -.004)] for a, b in zip(A, B)], mat or black, cap=True, angle=45)
    def screen_(s, wiper=True, frit=.05):
        s.header()
        g = numeric(s.ws, flip=-1); g = g if g(0, .5)[1].y < 0 else numeric(s.ws); q = .972
        O_ = clean(dense(soft([(-q, .012), (q, .012), (q, .978), (-q, .978)], .05, 4), .12), .002); ew = (-.93, -.87, -.81, -.74, -.66, .66, .74, .81, .87, .93); sheet(O_, g, glass, 'windshield', 0, du=.14, dv=.2, off=.002, cu=ew)
        I_ = clean(dense(soft([(-q + frit * 1.1, .085), (q - frit * 1.1, .085), (q - frit * 1.1, .925), (-q + frit * 1.1, .925)], .10, 5), .12), .002); sheet(O_, g, gloss, 'windshield', 0, holes=[I_], du=.14, dv=.25, off=-.003, cu=ew)
        E = [(-1, v / 10) for v in range(11)]
        for q_ in (-1, 1): tube([g(q_ * .986, lerp(.0, .985, v / 10))[0] for v in range(11)], .0085, rubber, 'body', 0, 6)
        # cowl under the glass, wipers
        if not s.cab: loft([[g(u, -.004)[0] + Vector((0, d, e)) for d, e in ((.03, -.03), (.004, -.004), (-.06, -.012), (-.115, -.022), (-.12, -.06))] for u in [i / 12 - 1 for i in range(25)]], black, angle=50)
        for u, L, sg in s.wipers:
            a = g(u, .010)[0] + Vector((0, -.012 if s.cab else -.050, -.02 if s.cab else .004)); b = g(u + sg * L * .55 / 1.0, .115); b = b[0] + b[1] * .020; cyl(a, .016, .022, 'z', black, seg=10); tube([a + Vector((0, 0, .012)), (a + b) / 2 + g(u, .06)[1] * .016, b], .0065, black, fil=.05, seg=6)
            bl = [g(u + sg * L * t, .055 + .11 * t) for t in [i / 6 for i in range(7)]]; tube([p + n * .012 for p, n in bl], .0055, rubber, fil=0, seg=5)
    def roof_(s, mat, ends, node='roof', gap=.010, ribs=()):
        """roof skin from the windscreen to the outline `ends` [(x, y) from the left edge to the middle]"""
        y1 = s.A[1][0]; xe = lambda y: s.skin.half(min(y, s.skin.yr), s.rail(y)) - gap; fr = [(u * xe(y1), y1 - s.b1 * (1 - u * u) + .010) for u in [1 - i / 8 for i in range(9)]]; L = [(xe(y), y) for y in [lerp(y1 + .02, ends[0][1] - .02, i / 14) for i in range(15)]]
        P = sym(clean(fr[::-1][:0] + [(0, fr[-1][1])] + fr[::-1][1:] + L + ends)); P = ccw(clean(P)); g = numeric(s.H); sheet(P, g, mat, node, .02, du=.10, dv=.10, cu=(-.5, 0, .5)); sheet(shrink(P, .05), lambda x, y: (g(x, y)[0], -g(x, y)[1]), cloth, node, 0, off=.035, du=.25, dv=.25)
        for k in (-1, 1): tube([on(s.skin.side(k), y, s.rail(y), -.004) for y in [lerp(y1, ends[0][1], i / 18) for i in range(19)]] + [on(s.skin.side(k), u, s.roofend(u), .002) for u in [lerp(s.skin.yr, s.skin.u1 - .55, i / 6) for i in range(1, 7)]], .0105, rubber, 'body', 0, 6)
    def hood_(s, gap=.004, mat=None):
        k = s.skin; e = []; yc = s.A[0][0] - .06
        for i in range(24):
            a = (k.yf - k.u0) * i / 23; p = k.raw(k.u0 + a, s.edge_at(a)); e.append((p.x, p.y))
        e += [(s.hoodedge(y), y) for y in [lerp(k.yf, yc, i / 10) for i in range(1, 11)]]; cow = [(u * s.hoodedge(yc), yc - s.b0 * (1 - u * u) - .055 * (1 - u * u)) for u in [1 - i / 10 for i in range(1, 11)]]
        for q in (-1, 1): s.under([(q * a, s.edge_at(a) - .018) for a in [(k.yf - k.u0) * i / 16 for i in range(17)]], k.front, .022, -.020); s.under([(y, s.ft(y) - .016) for y in [lerp(k.yf, yc, i / 6) for i in range(7)]], k.side(q), .022, -.020)
        P = shrink(sym(clean(e + cow)), gap); g = numeric(s.bonnet); sheet(P, g, mat or paint, 'hood', .022, du=.075, dv=.075, cu=s.hoodcuts); PIV['hood'] = (0, yc, s.ft(yc)); I_ = shrink(P, .02); sheet(I_, lambda x, y: (g(x, y)[0], -g(x, y)[1]), dark, 'hood', 0, off=.020, du=.3, dv=.3)
    def fender(s, k, uS, low=None):
        """front wing between the nose, the bonnet, the windscreen pillar and the front door. uS: gap to the nose"""
        f = s.skin.side(k); D = ccw(s.door); y0, z0 = s.A[0]; yd = min(p[0] for p in D); a1 = 180 - math.degrees(math.asin(min(1, ((low or s.rw + .2) - s.rw) / s.ra)))
        top = [(u, s.edge_at(u - s.skin.u0) if u < s.skin.yf else s.ft(u)) for u in [lerp(uS, y0, i / 16) for i in range(17)]]
        fr = [p for p in D if p[0] < yd + .06 and p[1] <= s.belt(p[0]) + .002]; fr = sorted(fr, key=lambda p: -p[1]); z1 = s.yw[0] + s.ra; A = s.arch(0, s.ra, 2, a1, 28); P = top + [(fr[0][0], s.belt(fr[0][0]))] + fr + [(max(z1 + .01, fr[-1][0] - .02), s.sill)] + A + [(uS, A[-1][1])]
        sheet(shrink(P, .0035), f, paint, 'body', .03, du=.075, dv=.045, cv=s.lines, cu=s.ucuts)
    def rocker(s, k, z0=.20, mat=None, off=0.):
        f = s.skin.side(k); y0, y1 = s.yw[0] + s.ra + .004, s.yw[1] - s.ra - .004; loft([[on(f, y, s.sill - .004, off - .02), on(f, y, s.sill - .004, off + .004), on(f, y, s.sill - .035, off + .010), on(f, y, z0 + .05, off + .004), on(f, y, z0, off - .035), on(f, y, z0, off - .16)] for y in [lerp(y0, y1, i / 16) for i in range(17)]], mat or black, cap=True, angle=45)
    def mirror_(s, k, nm, y, z, mat=None, size=(.215, .150), stalk=.075):
        """door mirror: foot, painted shell, glass, repeater"""
        f = s.skin.side(k); p = on(f, y, z, -.004); w, h = size; c = p + Vector((k * (stalk + w / 2), -.015, .045)); loft([[p + Vector((k * x, dy + r1 * math.cos(a), dz + r2 * math.sin(a))) for a in [2 * math.pi * i / 10 for i in range(10)]] for x, dy, dz, r1, r2 in ((-.01, .0, 0, .065, .028), (.02, 0, .003, .050, .022), (stalk * .7, -.01, .014, .042, .020), (stalk + .04, -.012, .024, .040, .026))], black, nm, closed=True, cap=True, angle=60)
        S = [[c + Vector((k * x * a * w, dy + abs(x) ** 2 * w * .12, zz * b * h - .012 * (x > 0) * x)) for x, zz in rr(0, 0, 1, 1, .32, 5)] for a, b, dy in ((.90, .86, .045), (.94, .92, .058), (.99, .985, .055), (1, 1, .030), (.96, .95, -.010), (.84, .82, -.045), (.62, .58, -.068), (.32, .28, -.078), (.06, .05, -.080))]
        loft(S[:4], black, nm, closed=True, angle=60); loft(S[3:], mat or paint, nm, closed=True, cap=True, angle=70); G_ = [c + Vector((k * x * .89 * w, .050 + abs(x) ** 2 * w * .12, zz * .85 * h)) for x, zz in rr(0, 0, 1, 1, .32, 5)]; add(mesh(G_, [tuple(range(len(G_)))]), mirr, nm)
        a = [c + Vector((k * w * t, lerp(-.062, .012, ((t + .1) / .58) ** 2) - .012, -.012)) for t in (.10, .22, .34, .44, .495)]; loft([[p_ + Vector((0, 0, d)) for d in (-.007, .007)] + [p_ + Vector((0, .014, .007)), p_ + Vector((0, .014, -.007))] for p_ in a], amber, nm, closed=True, cap=True)
    def seats(s, y, z, xs, w=.50, h=.60, lean=-14, node='cabin', bench=False, mat=None, n=20):
        """a row: y = foot of the backrest, z = top of the cushion"""
        m = mat or seat
        for x in xs:
            pad(Matrix.Translation((x, y - .50, z - .06)) @ rot('X', -86), w, .52, .14, m, node, .012 if bench else .028, n); pad(Matrix.Translation((x, y - .01, z - .02)) @ rot('X', lean), w, h, .13, m, node, .012 if bench else .036, n)
            t = math.radians(-lean); top = Vector((x, y - .01 + math.sin(t) * h, z - .02 + math.cos(t) * h)); pad(Matrix.Translation(top + Vector((0, .005, .045))) @ rot('X', lean * .6), .26, .17, .085, cloth if mat is None else m, node, .010, 14); [tube([top + Vector((e * .055, -.01, -.04)), top + Vector((e * .055, .008, .09))], .006, chrome, node, 0, 6) for e in (-1, 1)]
            if not bench: box((x, y - .27, z - .20), (w * .72, .46, .16), black, node); box((x + (1 if x > 0 else -1) * -w * .48, y - .20, z - .12), (.035, .34, .09), black, node, .012)
        if bench: box((0, y - .28, z - .19), (abs(xs[0]) + abs(xs[-1]) + w, .46, .16), carpet, node)
    def dash(s, y, z, x=None, drop=.42, sy=.24, node='cabin', sx=.36, tilt=62, wide=None):
        """dashboard: y = its rear edge, z = its top; steering wheel in a node of its own"""
        W = wide or s.skin.half(y, z) - .075; yb = s.A[0][0] - s.b0 * .3; n = 18
        loft([[(x_, y_, z_ + .030 * k_ * math.exp(-((x_ - sx) / .20) ** 4)) for y_, z_, k_ in ((yb, z - .02, 0), (lerp(yb, y, .55), z - .004, .6), (y - .035, z - .004, 1), (y, z - .030, 1), (y + .005, z - .085, .6), (y - .035, z - .14, 0), (y - .020, z - .20, 0), (y - .06, z - .30, 0), (y - .20, z - drop, 0))] for x_ in [lerp(-W, W, i / n) for i in range(n + 1)]], black, node, angle=40)
        box((0, yb + .02, z - .36), (2 * W + .02, .02, .72), dark, node, 0); box((0, y + .006, z + .035), (.255, .016, .150), gloss, node, .006); box((0, y + .0150, z + .035), (.238, .003, .134), screen, node, 0); box((sx, y - .012, z + .012), (.26, .02, .075), screen, node, .006); [box((x_, y + .004, z - .060), (.12, .014, .045), gloss, node, .006) for x_ in (-W + .11, -.13, .13, W - .09)]; box((0, y - .004, z - .165), (.24, .02, .075), gloss, node, .008); [cyl((x_, y + .010, z - .165), .018, .022, 'y', silver, node, 12) for x_ in (-.08, 0, .08)]
        box((0, y + .22, z - .42), (.22, .72, .26), black, node, .04, seg=2); tube([(0, y + .10, z - .30), (0, y + .13, z - .21)], .010, silver, node, 0, 8); cyl((0, y + .134, z - .20), .024, .055, 'z', black, node, 10, .012)
        c = Vector((sx, y + sy * .62, z - .035)); M = Matrix.Translation(c) @ rot('X', tilt); n = 'steering_wheel'; PIV[n] = tuple(c); R = .182; tube([M @ Vector((R * math.cos(t), R * math.sin(t) * .97, 0)) for t in [i * math.pi / 15 for i in range(30)]], .0150, rubber, n, 0, 8, True)
        for t in (0, math.pi, -math.pi / 2): d = Vector((math.cos(t), math.sin(t), 0)); e = Vector((-d.y, d.x, 0)); loft([[M @ (d * r + e * w_ * q + Vector((0, 0, h_))) for q in (-1, 1)] for r, w_, h_ in ((.045, .030, -.010), (.11, .018, -.012), (.175, .015, 0))], black, n); loft([[M @ (d * r + e * w_ * q + Vector((0, 0, h_ + .007))) for q in (-1, 1)] for r, w_, h_ in ((.045, .030, -.010), (.11, .018, -.012), (.175, .015, 0))], silver, n)
        kit.lathe([(0, .068), (.012, .066), (.022, .050), (.026, 0)], (0, 0, 0), 'z', black, n, 20); o = PARTS[-1]; o.data.transform(M @ Matrix.Translation((0, 0, -.012))); tube([M @ Vector((0, 0, -.01)), M @ Vector((0, 0, -.24))], .025, black, node, 0, 10); [tube([M @ Vector((e * .03, .01, -.06)), M @ Vector((e * .17, .03, -.05))], .008, black, node, 0, 6) for e in (-1, 1)]
        for q in (-1, 1): t = s.ws(q * .5, .93); box((q * .36, t.y + .115, t.z - .012), (.34, .14, .016), cloth, node, .006, r=rot('X', 12))
        t = s.ws(0, .90); box((0, t.y + .075, t.z - .035), (.225, .025, .062), black, node, .012); box((0, t.y + .0885, t.z - .035), (.205, .002, .048), mirr, node, 0)
    def floor(s, y0, y1, z, node='cabin'): W = s.skin.half(0, z + .1) - .07; box((0, (y0 + y1) / 2, z), (2 * W, y1 - y0, .02), carpet, node, 0)
    def belts(s, y, zt, z0, node='cabin'):
        for q in (-1, 1): x = s.skin.half(y, zt) - .085; loft([[Vector((q * (x_), y + d, z_)) for d in (-.022, .022)] for x_, z_ in ((x, zt), (s.skin.half(y, .9) - .10, .90), (s.skin.half(y, .6) - .10, z0))], web, node); box((q * x, y, zt), (.02, .05, .06), black, node, .006)

    # lamps: a hole in the panel, a dark box behind it, light units, a clear cover on the skin
    def pocket(s, P, fn, node, d=.05, mat=None, k=.92, floor=None):
        P = ccw(clean(P)); c = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)); I_ = [(lerp(c[0], a, k), lerp(c[1], b, k)) for a, b in P]; n = len(P); loft([[on(fn, *P[i % n], -.002), on(fn, *I_[i % n], -d)] for i in range(n + 1)], mat or gloss, node, angle=50); sheet(I_, fn, floor or mat or gloss, node, 0, off=-d, du=.08, dv=.06)
    def cover(s, P, fn, node, mat=None, off=-.002, t=0): sheet(shrink(P, .003), fn, mat or lens, node, t, off=off, du=.05, dv=.05)
    def reflector(s, a, b, r, fn, node, d=.045, eye=True):
        """a round light unit: bright ring, bowl, projector glass"""
        P, N = fn(a, b); M = Matrix.Translation(P - N * d) @ N.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        def turn(prof, m, seg=22): kit.lathe(prof, (0, 0, 0), 'z', m, node, seg); PARTS[-1].data.transform(M)
        turn([(.034, r), (.036, r * .93), (.020, r * .80), (.004, r * .45), (.0, 0)], chrome); turn([(.030, r * 1.02), (.036, r * 1.02), (.037, r * .97), (.034, r * .94)], silver)
        if eye: turn([(.004, r * .62), (.022, r * .60), (.034, r * .42), (.040, r * .20), (.041, 0)], lamp)
    def strip_(s, L, w, fn, node, mat, off=-.010, t=.018):
        """a glowing bar along a line on the skin"""
        A = []
        for i, p in enumerate(L):
            a, b = L[max(0, i - 1)], L[min(len(L) - 1, i + 1)]; d = Vector((b[0] - a[0], b[1] - a[1])).normalized(); n = Vector((-d.y, d.x)); A.append((p, n))
        loft([[on(fn, p[0] - n.x * w / 2, p[1] - n.y * w / 2, off - t), on(fn, p[0] - n.x * w / 2, p[1] - n.y * w / 2, off - .002), on(fn, p[0] - n.x * w * .3, p[1] - n.y * w * .3, off), on(fn, p[0] + n.x * w * .3, p[1] + n.y * w * .3, off), on(fn, p[0] + n.x * w / 2, p[1] + n.y * w / 2, off - .002), on(fn, p[0] + n.x * w / 2, p[1] + n.y * w / 2, off - t)] for p, n in A], mat, node, cap=True, angle=50)

    # nose and tail
    def roofend(s, u):
        z = s.rail(s.skin.yr)
        for _ in range(8): p = s.skin.raw(u, z); z = s.H(p.x, p.y).z
        return z - .010
    def rim_(s): return [(p.x, p.y) for p in [s.skin.raw(u, s.roofend(u)) for u in [lerp(s.skin.yr, s.skin.u1, i / 16) for i in range(17)]]]
    def nose_(s, uS, low, z0, zc, holes=(), more=()):
        """painted nose from wing to wing; zc(a): its lower edge; below it a dark chin down to z0"""
        f, k = s.skin.front, s.skin; aS = uS - k.u0; ar = [(u - k.u0, z) for u, z in s.arch(0, s.ra, 178, 90, 40)]; up = [p for p in ar if zc(1.) < p[1] < low]; dn = [p for p in ar if z0 + .02 < p[1] < zc(1.)]; join = (up[0][0] if up else ar[0][0], zc(1.))
        top = [(a, s.edge_at(a)) for a in [aS * i / 18 for i in range(19)]]; e = up[-1][0] if up else ar[0][0]; half_ = top + [(aS, low), (e, low)] + up[::-1] + [(a, zc(a)) for a in [(up[0][0] if up else e) * (1 - i / 14) for i in range(15)]]
        P = sym(clean(half_)); sheet(shrink(P, .003), f, paint, 'body', .03, holes=[ccw(h) for h in holes], du=.055, dv=.04, cu=(0,) + tuple(more)); s.under([(a, zc(a)) for a in [e * i / 12 for i in range(-12, 13)]], f); [s.under([(q * aS, z) for z in (low, .7, s.edge_at(aS))], f) for q in (-1, 1)]; return [(a, zc(a) - .004) for a in [e * i / 14 for i in range(15)]] + dn[::-1] + [(ar[0][0] - .015, z0)]
    def tail_(s, low, z0, zc, holes=()):
        """painted bumper of the tail; returns the outline of the dark part under it"""
        f, k = s.skin.rear, s.skin; ar = [(k.u1 - u, z) for u, z in s.arch(1, s.ra, 2, 90, 40)]; up = [p for p in ar if zc(1.) < p[1] < low]; dn = [p for p in ar if z0 + .02 < p[1] < zc(1.)]; e = up[-1][0] if up else ar[0][0]
        P = sym(clean([(a, low) for a in [e * i / 14 for i in range(15)]] + up[::-1] + [(a, zc(a)) for a in [(up[0][0] if up else e) * (1 - i / 14) for i in range(15)]])); s.under([(a, zc(a)) for a in [e * i / 12 for i in range(-12, 13)]], f); s.under([(a, low) for a in [e * i / 12 for i in range(-12, 13)]], f); sheet(shrink(P, .003), f, paint, 'body', .03, holes=[ccw(h) for h in holes], du=.055, dv=.04, cu=(0,)); return [(a, zc(a) - .004) for a in [e * i / 14 for i in range(15)]] + dn[::-1] + [(ar[0][0] - .015, z0)]
    def grille(s, P, fn, d=.035, bars=(), mat=None, rib=.008, slant=0, node='body', back=None):
        """an opening with slats behind it. bars: ('h' | 'v', spacing)"""
        P = ccw(clean(P)); s.pocket(P, fn, node, d + .02, black, .97, back or dark); a0, a1, b0, b1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P); I_ = shrink(P, .004)
        def span(ax, v):
            X = []
            for p, q in zip(I_, I_[1:] + I_[:1]):
                if (p[ax] - v) * (q[ax] - v) < 0: X.append(lerp(p[1 - ax], q[1 - ax], (v - p[ax]) / (q[ax] - p[ax])))
            return (min(X), max(X)) if len(X) > 1 else None
        for kind, sp in bars:
            lo, hi = (b0, b1) if kind == 'h' else (a0, a1); n = max(1, round((hi - lo) / sp))
            for i in range(1, n):
                v = lerp(lo, hi, i / n); q = span(1 if kind == 'h' else 0, v)
                if not q or q[1] - q[0] < .02: continue
                m = max(2, int((q[1] - q[0]) / .09)); L = [(lerp(*q, j / m), v) if kind == 'h' else (v, lerp(*q, j / m)) for j in range(m + 1)]; s.strip_(L, rib, fn, node, mat or black, off=-d * (.45 if kind == 'h' else .6), t=.012)
    def plate(s, z, fn, node='body', w=.17, h=.078): sheet(rr(0, z, 2 * w + .02, 2 * h + .015, .012), fn, black, node, .01, off=.008, du=.1, dv=.1); sheet(rr(0, z, 2 * w, 2 * h, .010), fn, white, node, .003, off=.013, du=.1, dv=.1)       # blank: the game may write on it
    def gate(s, W, low, win, holes=(), fmat=None, frame=.0, wiper=True, split=None):
        """tailgate; W(z): half width; win: outline of the window; split(b): height where the upper, dark part starts"""
        f, k = s.skin.rear, s.skin; n = 'tailgate'; zt = s.roofend(k.u1 - W(s.roofend(k.u1))); half_ = [(W(z), z) for z in [lerp(low, zt, i / 16) for i in range(17)]] + [(b, s.roofend(k.u1 - b)) for b in [W(zt) * (1 - i / 10) for i in range(1, 11)]]; P = shrink(ccw(sym(clean([(0, low)] + half_))), .004); [s.under([(q * W(z), z) for z in [lerp(low, zt, i / 14) for i in range(15)]], f, .026, -.022) for q in (-1, 1)]; win = ccw(clean(win)); PIV[n] = (0, k.tail(zt) - .10, zt)
        if split: line = lambda a, b, t: (lerp(a[0], b[0], t), split(lerp(a[0], b[0], t))); sheet(clip(P, lambda p: split(p[0]) - p[1], line), f, paint, n, .04, holes=[ccw(h) for h in holes], du=.06, dv=.045, cu=(0,)); sheet(clip(P, lambda p: p[1] - split(p[0]), line), f, fmat or gloss, n, .04, holes=[win], du=.10, dv=.08)
        else: sheet(P, f, paint, n, .04, holes=[win] + [ccw(h) for h in holes], du=.06, dv=.045, cu=(0,))
        ring(win, f, ((-.002, -.003), (.004, -.003), (.008, -.010), (.008, -.030)), rubber, n); sheet(inset(win, .003), f, glass, n, 0, off=-.007, du=.08, dv=.08); fr = shrink(win, .045); sheet(inset(win, .003), f, gloss, n, 0, holes=[dense(fr, .1)], off=-.011, du=.10, dv=.10)
        z1 = min(p[1] for p in win) - .03; C = ccw(sym(clean([(0, low + .03)] + [(W(z) - .05, z) for z in [lerp(low + .03, z1, i / 6) for i in range(7)]] + [(0, z1)]))); sheet(C, lambda a, b: (f(a, b)[0], -f(a, b)[1]), cloth, n, 0, off=.045, du=.15, dv=.12)
        if wiper: zb = min(p[1] for p in win) + .015; cyl(on(f, 0, zb, .006), .020, .030, 'y', black, n, 12); s.strip_([(t, zb + .02 + .05 * t) for t in [i * .085 for i in range(5)]], .012, f, n, black, off=.022, t=.008)

    def spoiler(s, W, d, mat, h=.035, node='tailgate'):
        """lip over the rear window"""
        k = s.skin; S = []
        for i in range(21):
            b = lerp(-W, W, i / 20); P = k.rear(b, s.roofend(k.u1 - abs(b)))[0]; e = (1 - abs(i / 10 - 1) ** 6); P = P + Vector((0, 0, .012)); q = P + Vector((0, d * (.45 + .55 * e), -.030 - .008 * (1 - e))); S.append([P + Vector((0, -.06, .004)), P + Vector((0, 0, .002)), P + Vector((0, d * .5, -.008)), q, q + Vector((0, -.004, -.014)), P + Vector((0, d * .35, -h - .025)), P + Vector((0, .0, -h - .02))])
        loft(S, mat, node, cap=True, angle=40); s.strip_([(b, s.roofend(k.u1 - abs(b)) - .055) for b in [i * .03 - .12 for i in range(9)]], .012, k.rear, node, tail, d * .5, .010)
    def rails(s, k, y0, y1, mat, h=.045):
        P = lambda y, d: on(s.skin.side(k), y, s.rail(y), 0) + Vector((-k * .055, 0, d)); tube([P(y0, .005), P(y0 + .10, h)] + [P(lerp(y0 + .10, y1 - .10, i / 6), h) for i in range(1, 6)] + [P(y1 - .10, h), P(y1, .005)], .0135, mat, 'body', .05, 8, n=3); [box(P(y, h / 2), (.022, .07, h), mat, 'body', .006) for y in (y0 + .10, (y0 + y1) / 2, y1 - .10)]

STD = dict(cab=None, abow=.012, b0=.16, b1=.06, crn=.045, hoodc=.035, hoodp=lambda x, y: 0., hoodcuts=(), lines=(), ucuts=(), wipers=((.42, .62, -1), (-.28, .50, -1)))

def suv_small():
    """小型休旅: short, tall, a dark floating roof, slim lamps above and round ones below"""
    mats([.62, .20, .07]); belt = curve([(-1.0, 1.0), (0, 1.012), (.9, 1.045), (1.5, 1.09), (2.1, 1.12)]); rail = curve([(-.26, 1.532), (.25, 1.560), (.8, 1.550), (1.5, 1.505), (1.9, 1.47)]); ft = curve([(-2.08, .865), (-1.95, .905), (-1.6, .953), (-1.29, .975), (-1.0, 1.0)])
    def press(y, z):
        zc = .845 + .03 * (y + .2) / 1.5; d = z - zc; c = .013 * (1 - sstep(d, 0, .035)) * sstep(d, -.22, 0) * sstep(y, -1.6, -.9); lo = -.014 * math.exp(-((z - .52) / .07) ** 2) * sstep(y, -1.0, -.6) * (1 - sstep(y, .6, 1.0))
        return c + lo + .016 * math.exp(-((y - 1.32) / .42) ** 2) * sstep(z, .3, .75) * (1 - sstep(z, .93, 1.08))
    sk = Skin(curve([(.18, .795), (.34, .850), (.5, .872), (.7, .878), (.85, .866), (.97, .848), (1.03, .828), (1.1, .800), (1.3, .738), (1.56, .650)]), curve([(.18, -1.90), (.3, -2.00), (.45, -2.055), (.62, -2.075), (.78, -2.065), (.87, -2.02), (.95, -1.93)]), curve([(.18, 1.95), (.3, 2.04), (.5, 2.085), (.75, 2.075), (.92, 2.05), (1.05, 2.00), (1.25, 1.89), (1.42, 1.76), (1.58, 1.58)]), -1.42, 1.42, 3.0, 3.2, ft, rail, -1.0, -.26, press)
    ra, rw = .385, .335; Y = (-1.29, 1.29); cl = [(p[0], p[1]) for p in arc(Y[1], rw, ra + .072, 178, 122, 10)]
    D = soft([(-.83, .34), (.80, .34)] + cl + [(1.078, 1.03), (1.062, 1.36), (.965, 1.483), (.3, 1.512), (-.14, 1.485), (-.835, 1.004)], [.03, .02] + [0] * 11 + [.03, .06, .07, .2, .06, 0], 4)
    s = Car(**{**STD, **dict(skin=sk, yw=Y, rw=rw, ra=ra, sill=.34, belt=belt, rail=rail, ft=ft, A=((-1.0, 1.0), (-.26, 1.532)), door=D, yb=.12, y0=-2.05, lines=(.845,), hz=lambda y: belt(y) - .115, belt_mat=gloss, grip=gloss, hoodc=.040, hoodp=lambda x, y: .012 * (sstep(abs(x), .22, .30) - 1) * -1 * 0 + .014 * (1 - sstep(abs(abs(x) - .40), 0, .10)), hoodcuts=(-.4, 0, .4))})
    uS, low = -1.70, .55; f, r = sk.front, sk.rear; s.chassis()
    HL = soft([(.47, .765), (.70, .765), (.93, .795), (.955, .862), (.70, .836), (.47, .822)], [.015, .05, .03, .012, .05, .015], 3); ML = soft([(.655, .505), (.86, .505), (.90, .58), (.875, .668), (.70, .660), (.63, .60)], .035, 3); GR = soft([(-.455, .762), (.455, .762), (.455, .826), (-.455, .826)], .012, 2)
    ru = lambda z: sk.u1 - lerp(.68, .57, sstep(z, 1.0, 1.45)); lampP = soft([(1.76, .845), (sk.u1 - .69, .845), (sk.u1 - .69, .985), (1.70, .985)], .025, 3); qw = soft([(1.150, 1.120), (1.66, 1.165), (1.50, 1.395), (1.075, 1.450), (1.138, 1.37)], [.03, .05, .06, .03, .05], 3)
    for k in (-1, 1):
        g = s.skin.side(k); L = 'l' if k > 0 else 'r'; s.flank(k, ru, .62, win=[qw], lamp_hole=lampP); s.jamb(k); yb = s.yb
        s.door_(k, 'door_f' + L, clip(D, lambda p: yb - p[0]), hy=-.045); s.door_(k, 'door_r' + L, clip(D, lambda p: p[0] - yb), hy=.90); s.fender(k, uS, low); s.rocker(k)
        ring(qw, g, ((-.002, -.003), (.005, -.003), (.008, -.010), (.008, -.030)), rubber); sheet(inset(qw, .004), g, glass, 'glass', 0, off=-.008)
        # floating roof: dark skin over the rear pillar
        dk = soft([(1.085, 1.105), (1.68, 1.150), (sk.u1 - .69, 1.165), (sk.u1 - .60, 1.44), (1.9, 1.46), (1.42, 1.485), (1.03, 1.500), (1.072, 1.38)], [.01, 0, .02, .02, .04, 0, .02, .04], 3); sheet(ccw(dk), g, gloss, 'body', .004, holes=[inset(qw, .001)], off=.0065, du=.06, dv=.045, warp=s.edgeline)
        for i in (0, 1): s.cladding(k, i, .058, a0=-3 if i else 4, a1=176 if i else 183, off=.013)
        for nm, h in (('door_f', lambda p: yb - p[0]), ('door_r', lambda p: p[0] - yb)): sheet(clip(shrink(clip(D, h), .0035), lambda p: .43 - p[1]), g, black, nm + L, .014, off=.010, du=.12)
        s.mirror_(k, 'door_f' + L, -.70, 1.045, gloss)
        # upper lamps: a slim blade; main lamps: round, in a dark cheek
        n = 'headlight_' + L; m = lambda P: P if k > 0 else mir(P); s.pocket(m(HL), f, n, .045); s.strip_(m([(.50, .800), (.70, .812), (.90, .838)]) if k > 0 else m([(.50, .800), (.70, .812), (.90, .838)]), .016, f, n, lamp, -.012); s.strip_(m([(.60, .776), (.74, .784), (.90, .806)]), .014, f, n, amber, -.014); s.cover(m(HL), f, n)
        s.pocket(m(ML), f, n, .055); s.reflector(k * .775, .588, .066, f, n, .050); s.strip_(m([(.665, .535), (.66, .60), (.69, .645)]), .010, f, n, silver, -.03); s.cover(m(ML), f, n)
        n = 'taillight_' + L; q = [(k * (sk.u1 - u), z) for u, z in lampP]; s.pocket(q, r, n, .045, redin, .95); lp = [(k * b, z) for b, z in ((.70, .965), (.84, .965), (.915, .950), (.90, .885), (.84, .865), (.72, .865))]; s.strip_(lp, .020, r, n, tail, -.010); s.strip_([(k * .73, .915), (k * .84, .915)], .030, r, n, amber, -.014); s.cover(q, r, n, plain('TailGlass', (.50, .012, .014), .04, 0., .55))
    zc = lambda a: .455 + .05 * sstep(abs(a), .55, .95)
    under = s.nose_(uS, low, .20, zc, [HL, mir(HL), ML, mir(ML), GR]); ch = ccw(sym(clean(under + [(0, .20)]))); lo_ = soft([(-.50, .285), (.50, .285), (.56, .415), (-.56, .415)], .03, 3); sheet(ch, f, black, 'body', .03, holes=[lo_], off=.004, du=.06, dv=.05); s.grille(lo_, f, .04, (('h', .030), ('v', .12)))
    sheet(soft([(-.40, .205), (.40, .205), (.47, .262), (-.47, .262)], .02, 3), f, silver, 'body', .015, off=.012, du=.08); s.grille(GR, f, .03, (('h', .022),), gloss); s.strip_([(a, .808) for a in [i * .05 - .42 for i in range(17)]], .010, f, 'body', chrome, -.002, .010); s.plate(.545, f, w=.165, h=.05)
    # tail
    zc2 = lambda b: .50 - .02 * sstep(abs(b), .5, .9); under = s.tail_(.62, .22, zc2); sheet(ccw(sym(clean(under + [(0, .22)]))), r, black, 'body', .03, off=.004, du=.06, dv=.05); sheet(soft([(-.42, .225), (.42, .225), (.48, .30), (-.48, .30)], .02, 3), r, silver, 'body', .012, off=.012, du=.08); [sheet(rr(q * .80, .435, .16, .028, .010), r, tail, 'body', .006, off=.010, du=.05) for q in (-1, 1)]
    Wg = lambda z: lerp(.68, .57, sstep(z, 1.0, 1.45)); win = soft([(-.60, 1.165), (.60, 1.165), (.50, 1.445), (-.50, 1.445)], .07, 4); pl = soft([(-.24, .660), (.24, .660), (.24, .800), (-.24, .800)], .02, 3); s.gate(Wg, .62, win, [pl], split=lambda b: 1.095)
    s.pocket(pl, r, 'tailgate', .02, paint, .93, paint); s.plate(.728, lambda a, b: (lambda P, N: (P - N * .02, N))(*r(a, b)), 'tailgate', .165, .05); sheet(rr(0, .835, .30, .026, .010), r, black, 'tailgate', .015, off=.012); s.strip_([(b, .945) for b in [i * .08 - .64 for i in range(17)]], .030, r, 'tailgate', tail, .004, .012); s.strip_([(b, .918) for b in [i * .08 - .64 for i in range(17)]], .010, r, 'tailgate', chrome, .004, .010)
    s.roof_(gloss, s.rim_()); s.spoiler(.58, .13, gloss); s.hood_(); s.screen_()
    mirror(lambda q: s.rails(q, -.10, 1.25, black))
    s.floor(-.95, .90, .33); s.dash(-.52, .985); s.seats(.16, .66, (-.36, .36)); s.seats(1.02, .68, (-.33, .33), .62, .56, -16, bench=True); s.belts(.13, 1.38, .45); s.boot(1.12, .64)
    return s

def sides(s, ru, low, uS, lowF, lampP, wins, hy, trim=None, clad=.055, square=0., clad_off=.012, mirror_at=(-.70, 1.045), mmat=None, rock=.20, msize=(.215, .150), clad_mat=None):
    """everything on the flanks that the ordinary four-door bodies share"""
    D, yb = s.door, s.yb
    for k in (-1, 1):
        g = s.skin.side(k); L = 'l' if k > 0 else 'r'; s.flank(k, ru, low, win=wins, lamp_hole=lampP); s.jamb(k); F, R = clip(D, lambda p: yb - p[0]), clip(D, lambda p: p[0] - yb); s.door_(k, 'door_f' + L, F, hy=hy[0]); s.door_(k, 'door_r' + L, R, hy=hy[1]); s.cab or s.fender(k, uS, lowF); s.rocker(k, rock)
        for w in wins: ring(w, g, ((-.002, -.003), (.005, -.003), (.008, -.010), (.008, -.030)), rubber); sheet(inset(ccw(w), .004), g, glass, 'glass', 0, off=-.008)
        if clad: [s.cladding(k, i, clad, clad_mat, a0=-3 if i else 4, a1=176 if i else 183, off=clad_off, square=square) for i in (0, 1)]
        if trim:
            for nm, P in (('door_f', F), ('door_r', R)): sheet(clip(shrink(P, .0035), lambda p: trim - p[1]), g, black, nm + L, .014, off=.010, du=.12)
        s.mirror_(k, 'door_f' + L, *mirror_at, mmat, msize)
def both(f):
    """lamps left and right: f(m, k, L) with m = turn an outline to that side"""
    for k in (1, -1): f((lambda P: P) if k > 0 else mir, k, 'l' if k > 0 else 'r')

def suv_family():
    """中型休旅: long level bonnet, upright cabin with three side windows, tall framed grille, square lamps, upright tail lamps, silver rails"""
    mats([.055, .115, .105], 1.6); A0, A1 = (-1.02, 1.10), (-.42, 1.625); belt = curve([(-1.02, 1.10), (0, 1.108), (1.2, 1.122), (2.4, 1.135)]); rail = curve([(-.42, 1.625), (.1, 1.655), (1.1, 1.655), (1.75, 1.630), (2.2, 1.60)]); ft = curve([(-2.37, .980), (-2.2, 1.022), (-1.8, 1.062), (-1.38, 1.085), (-1.02, 1.10)])
    def press(y, z):
        d = z - .985; c = .010 * (1 - sstep(d, 0, .040)) * sstep(d, -.14, 0); lo = -.013 * sstep(z, .50, .56) * (1 - sstep(z, .62, .80)) * sstep(y, -1.05, -.85) * (1 - sstep(y, .75, 1.0)); fl = sum(math.exp(-((y - q) / .46) ** 4) for q in (-1.38, 1.38)) * .016 * sstep(z, .3, .6) * (1 - sstep(z, .80, .92)); return c + lo + fl
    sk = Skin(curve([(.2, .850), (.38, .895), (.6, .912), (.85, .916), (1.0, .908), (1.08, .892), (1.15, .868), (1.4, .815), (1.66, .748)]), curve([(.2, -2.20), (.33, -2.30), (.5, -2.35), (.8, -2.36), (.95, -2.335), (1.02, -2.27), (1.1, -2.15)]), curve([(.2, 2.20), (.33, 2.30), (.55, 2.355), (.9, 2.345), (1.12, 2.31), (1.4, 2.205), (1.6, 2.09), (1.72, 1.97)]), -1.55, 1.62, 4.2, 4.0, ft, rail, A0[0], A1[0], press, .012)
    ra, rw = .415, .365; Y = (-1.38, 1.38); cl = arc(Y[1], rw, ra + .07, 178, 118, 10); D = soft([(-.86, .38), (.89, .38)] + cl + [(1.185, 1.12), (1.150, 1.50), (1.075, 1.600), (.3, 1.606), (-.31, 1.575), (-.862, 1.103)], [.03, .02] + [0] * 11 + [.03, .06, .06, .2, .06, 0], 4)
    s = Car(**{**STD, **dict(skin=sk, yw=Y, rw=rw, ra=ra, sill=.38, belt=belt, rail=rail, ft=ft, A=(A0, A1), door=D, yb=.13, y0=-2.35, lines=(.940, .965, .985, 1.005, 1.025), hz=lambda y: belt(y) - .155, belt_mat=chrome, grip=paint, hoodc=.030, crn=.050, abow=.010, b0=.17, hoodp=lambda x, y: .018 * (1 - sstep(abs(x), .50, .58)), hoodcuts=(-.58, -.54, -.5, 0, .5, .54, .58))}); f, r = sk.front, sk.rear; U = sk.u1; s.chassis()
    uS, low = -1.88, .60; lampP = soft([(U - .775, .80), (U - .985, .80), (U - .965, 1.06), (U - .865, 1.44), (U - .745, 1.44), (U - .762, 1.10)], [.02, .03, .04, .03, .02, .05], 3); qw = soft([(1.300, 1.195), (1.93, 1.200), (1.865, 1.525), (1.262, 1.560)], [.03, .07, .06, .03], 3); ru = lambda z: U - lerp(.75, .72, sstep(z, 1.1, 1.5))
    sides(s, ru, .66, uS, low, lampP, [qw], (-.03, .955), trim=.50, clad=.060, square=.10, clad_off=.016, mirror_at=(-.70, 1.142), msize=(.225, .175), rock=.24)
    for k in (-1, 1): g = sk.side(k); s.strip_([(y, .510) for y in [i * .1 - .82 for i in range(10)]], .014, g, 'door_f' + 'rl'[k > 0], chrome, .012, .012); s.strip_([(y, .510) for y in [i * .1 + .16 for i in range(8)]], .014, g, 'door_r' + 'rl'[k > 0], chrome, .012, .012)
    HL = soft([(.565, .775), (.90, .775), (1.10, .800), (1.13, .945), (.90, .940), (.565, .935)], [.02, .05, .03, .03, .05, .02], 3); GR = soft([(-.40, .570), (.40, .570), (.535, .80), (.515, .958), (-.515, .958), (-.535, .80)], .03, 3); FG = soft([(.70, .485), (.90, .500), (.93, .640), (.74, .620)], .02, 3); zc = lambda a: .44 + .05 * sstep(abs(a), .6, 1.05)
    under = s.nose_(uS, low, .22, zc, [HL, mir(HL), GR, FG, mir(FG)])
    ch = ccw(sym(clean(under + [(0, .22)]))); lo_ = soft([(-.56, .300), (.56, .300), (.60, .400), (-.60, .400)], .02, 3); sheet(ch, f, black, 'body', .03, holes=[lo_], off=.004, du=.06, dv=.05); s.grille(lo_, f, .04, (('h', .034), ('v', .15))); sheet(soft([(-.46, .222), (.46, .222), (.54, .285), (-.54, .285)], .02, 3), f, silver, 'body', .015, off=.012, du=.08)
    s.grille(GR, f, .045, (('h', .052),), chrome, .020, back=gloss); ring(GR, f, ((-.012, -.002), (-.010, .010), (.004, .013), (.016, .008), (.018, -.012)), chrome); s.plate(.605, f, w=.165, h=.05)
    def fl(m, k, L):
        n = 'headlight_' + L; P = m(HL); s.pocket(P, f, n, .055); [(s.pocket(m(rr(a, .872, .096, .092, .012, 2)), lambda u, v: (lambda p, q: (p - q * .018, q))(*f(u, v)), n, .034, chrome, .55, lamp), ring(ccw(m(rr(a, .872, .100, .096, .014, 2))), f, ((-.003, -.030), (-.003, -.015), (.005, -.015), (.006, -.022)), silver, n)) for a in (.640, .750, .860)]
        s.strip_(m([(.590, .7945), (.90, .7945), (1.08, .8175)]), .013, f, n, lamp, -.012); s.strip_(m([(.945, .855), (1.075, .868)]), .040, f, n, amber, -.022); s.strip_(m([(.945, .905), (1.085, .912)]), .012, f, n, silver, -.022); s.cover(P, f, n)
        s.pocket(m(FG), f, n, .035, black); s.reflector(k * .815, .562, .042, f, n, .030); n = 'taillight_' + L; q = [(k * (U - u), z) for u, z in lampP]; s.pocket(q, r, n, .045, redin, .93); s.strip_([(k * b, z) for b, z in ((.880, .84), (.880, 1.08), (.810, 1.40))], .045, r, n, tail, -.010); s.strip_([(k * .83, .85), (k * .83, 1.06)], .022, r, n, amber, -.016); s.strip_([(k * .945, .84), (k * .935, 1.05)], .022, r, n, lamp, -.018); s.cover(q, r, n, plain('TailGlass', (.50, .012, .014), .04, 0., .55))
    both(fl); zc2 = lambda b: .52 - .02 * sstep(abs(b), .6, 1.); under = s.tail_(.66, .24, zc2); sheet(ccw(sym(clean(under + [(0, .24)]))), r, black, 'body', .03, off=.004, du=.06, dv=.05); sheet(soft([(-.50, .245), (.50, .245), (.56, .33), (-.56, .33)], .02, 3), r, silver, 'body', .012, off=.012, du=.08); [sheet(rr(q * .84, .455, .20, .030, .010), r, tail, 'body', .006, off=.010, du=.05) for q in (-1, 1)]
    win = soft([(-.655, 1.205), (.655, 1.205), (.600, 1.545), (-.600, 1.545)], .06, 4); pl = soft([(-.27, .800), (.27, .800), (.25, .955), (-.25, .955)], .02, 3); s.gate(lambda z: lerp(.75, .72, sstep(z, 1.1, 1.5)), .66, win, [pl]); s.pocket(pl, r, 'tailgate', .02, paint, .93, paint); s.plate(.872, lambda a, b: (lambda P, N: (P - N * .02, N))(*r(a, b)), 'tailgate', .165, .05); s.strip_([(b, .985) for b in [i * .07 - .63 for i in range(19)]], .030, r, 'tailgate', chrome, .010, .014)
    s.roof_(paint, s.rim_()); s.spoiler(.66, .10, paint); s.hood_(); s.screen_(); mirror(lambda q: s.rails(q, -.22, 1.62, alloy, .052)); tube([Vector((0, 1.55, s.H(0, 1.55).z - .01)), Vector((0, 1.62, s.H(0, 1.6).z + .055))], .016, gloss, fil=0, seg=8)
    s.floor(-1.0, 1.0, .37); s.dash(-.60, 1.085); s.seats(.12, .74, (-.39, .39), .53, .64); s.seats(1.05, .77, (-.38, 0, .38), .46, .60, -18, bench=True); s.belts(.14, 1.50, .5); s.boot(1.18, .70)

def mpv():
    """七人座: one sweep from a short nose over a huge windscreen, sliding rear doors on rails, long side glass, three rows of seats"""
    mats([.36, .39, .42], 1.75); A0, A1 = (-1.42, 1.075), (-.42, 1.690); belt = curve([(-1.42, 1.075), (-.6, 1.060), (.6, 1.065), (1.6, 1.105), (2.4, 1.14)]); rail = curve([(-.42, 1.690), (.2, 1.735), (1.1, 1.735), (1.8, 1.700), (2.4, 1.655)]); ft = curve([(-2.36, .800), (-2.2, .870), (-1.95, .945), (-1.7, 1.005), (-1.42, 1.075)])
    def press(y, z):
        zc = .80 + .035 * (y + 1) / 3; d = z - zc; c = .012 * (1 - sstep(d, 0, .045)) * sstep(d, -.18, 0) * sstep(y, -1.7, -1.1); return c - .010 * math.exp(-((z - .50) / .07) ** 2) * sstep(y, -1.05, -.8) * (1 - sstep(y, .85, 1.1)) + .008 * math.exp(-((y - 1.45) / .45) ** 2) * sstep(z, .3, .6) * (1 - sstep(z, .8, .95))
    sk = Skin(curve([(.16, .835), (.30, .885), (.5, .905), (.75, .912), (.95, .898), (1.06, .880), (1.15, .858), (1.4, .805), (1.74, .722)]), curve([(.16, -2.24), (.28, -2.34), (.45, -2.385), (.62, -2.39), (.78, -2.35), (.88, -2.27), (1.0, -2.10)]), curve([(.16, 2.29), (.28, 2.37), (.5, 2.40), (.85, 2.385), (1.1, 2.345), (1.4, 2.255), (1.6, 2.165), (1.74, 2.06)]), -1.66, 1.80, 3.0, 4.2, ft, rail, A0[0], A1[0], press, .012)
    ra, rw = .385, .335; Y = (-1.46, 1.46); cl = arc(Y[1], rw, ra + .06, 178, 112, 11)
    D = soft([(-.98, .32), (.96, .32)] + cl + [(1.31, 1.085), (1.285, 1.60), (1.215, 1.672), (.4, 1.685), (-.20, 1.660), (-.985, 1.176), (-.985, 1.06)], [.03, .02] + [0] * 12 + [.03, .06, .06, .2, .08, .04, 0], 4)
    s = Car(**{**STD, **dict(skin=sk, yw=Y, rw=rw, ra=ra, sill=.32, belt=belt, rail=rail, ft=ft, A=(A0, A1), door=D, yb=.20, y0=-2.38, lines=(.39, .44, .48, .52, .56, .61, .76, .785, .81, .84), hz=lambda y: belt(y) - .15, belt_mat=chrome, grip=paint, hoodc=.035, crn=.050, abow=.030, b0=.26, b1=.10, hoodp=lambda x, y: -.010 * (1 - sstep(abs(x), .28, .42)), hoodcuts=(-.4, -.3, 0, .3, .4), wipers=((.55, .78, -1), (-.55, .70, 1)))}); f, r = sk.front, sk.rear; U = sk.u1; s.chassis()
    uS, low = -1.90, .52; ru = lambda z: U - lerp(.72, .69, sstep(z, 1.1, 1.6))
    lampP = soft([(U - .745, .880), (U - 1.30, 1.005), (U - 1.30, 1.075), (U - .90, 1.10), (U - .86, 1.46), (U - .715, 1.46), (U - .735, 1.10)], [.02, .02, .02, .06, .03, .02, .05], 3)
    qw = soft([(1.440, 1.165), (2.03, 1.195), (1.985, 1.500), (1.90, 1.600), (1.400, 1.635)], [.03, .05, .06, .06, .03], 3); vent = soft([(-1.235, 1.105), (-1.045, 1.105), (-1.045, 1.225)], [.02, .02, .02], 3)
    sides(s, ru, .60, uS, low, lampP, [qw, vent], (.055, .36), clad=0, mirror_at=(-.80, 1.10), msize=(.235, .165), rock=.17)
    for k in (-1, 1):
        g = sk.side(k); L = 'l' if k > 0 else 'r'; [s.cladding(k, i, .030, paint, a0=-2 if i else 2, a1=178 if i else 182, off=.006) for i in (0, 1)]
        # rail of the sliding door, sill strip, dark skin that joins the side windows
        z = belt(1.8) - .070; loft([[on(g, u, z + d, o) for d, o in ((-.016, .000), (-.014, .004), (-.006, .004), (-.004, -.012), (.004, -.012), (.006, .004), (.014, .004), (.016, .000))] for u in [lerp(1.36, 2.10, i / 10) for i in range(11)]], gloss, cap=True, angle=30)
        [s.strip_([(y, .375) for y in [lerp(a, b, i / 8) for i in range(9)]], .022, g, 'door_' + n + L, chrome, .008, .012) for n, a, b in (('f', -.93, .175), ('r', .235, .93))]
        dk = soft([(1.325, 1.120), (2.055, 1.150), (2.015, 1.545), (1.93, 1.655), (1.300, 1.680)], [.01, .05, .07, .06, .01], 3); sheet(ccw(dk), g, gloss, 'body', .004, holes=[inset(ccw(qw), .001)], off=.0065, du=.06, dv=.045, warp=s.edgeline)
    HL = soft([(.62, .690), (.84, .695), (1.0, .765), (1.075, .850), (.93, .835), (.78, .797), (.60, .765)], [.03, .08, .06, .015, .08, .05, .03], 3); GR = soft([(-.58, .700), (.58, .700), (.565, .760), (-.565, .760)], .015, 2); BG = soft([(-.52, .285), (.52, .285), (.68, .56), (.60, .600), (-.60, .600), (-.68, .56)], [.04, .04, .05, .03, .03, .05], 3); FG = soft([(.80, .345), (.93, .360), (.96, .585), (.86, .545)], .025, 3)
    under = s.nose_(uS, low, .16, lambda a: .235 + .03 * sstep(abs(a), .7, 1.1), [HL, mir(HL), GR, BG, FG, mir(FG)]); sheet(ccw(sym(clean(under + [(0, .16)]))), f, black, 'body', .03, off=.002, du=.06, dv=.05)
    s.grille(BG, f, .045, (('h', .042),), gloss, .013); ring(BG, f, ((-.004, -.002), (-.002, .005), (.008, .006), (.012, -.012)), chrome); s.grille(GR, f, .025, (('h', .020),), gloss, .006); s.strip_([(a, .730) for a in [i * .055 - .55 for i in range(21)]], .014, f, 'body', chrome, .003, .014); s.plate(.445, f, w=.165, h=.05)
    def lights(m, k, L):
        n = 'headlight_' + L; P = m(HL); s.pocket(P, f, n, .050); [s.reflector(k * a, z, .040, f, n, .040) for a, z in ((.700, .735), (.810, .750))]; s.strip_(m([(.635, .704), (.84, .710), (.98, .772), (1.045, .835)]), .012, f, n, lamp, -.012); s.strip_(m([(.885, .762), (.96, .795), (1.02, .826)]), .026, f, n, amber, -.022); s.cover(P, f, n)
        s.pocket(m(FG), f, n, .035, black); s.strip_(m([(.865, .385), (.890, .530)]), .030, f, n, lamp, -.012); q = [(k * (U - u), z) for u, z in lampP]; n = 'taillight_' + L; s.pocket(q, r, n, .045, redin, .93); s.strip_([(k * b, z) for b, z in ((.785, 1.43), (.800, 1.10), (.830, 1.035), (1.25, 1.035))], .030, r, n, tail, -.010); s.strip_([(k * b, z) for b, z in ((.80, .955), (.98, .985))], .026, r, n, amber, -.016); s.strip_([(k * .84, 1.12), (k * .825, 1.40)], .020, r, n, lamp, -.020); s.cover(q, r, n, plain('TailGlass', (.50, .012, .014), .04, 0., .55))
    both(lights); zc2 = lambda b: .30 + .01 * sstep(abs(b), .6, 1.); under = s.tail_(.60, .17, zc2); sheet(ccw(sym(clean(under + [(0, .17)]))), r, black, 'body', .03, off=.002, du=.06, dv=.05); [sheet(rr(q * .86, .42, .10, .060, .014), r, tail, 'body', .006, off=.008, du=.05) for q in (-1, 1)]; s.strip_([(b, .335) for b in [i * .1 - .7 for i in range(15)]], .014, r, 'body', chrome, .006, .012)
    win = soft([(-.640, 1.185), (.640, 1.185), (.590, 1.600), (-.590, 1.600)], .07, 4); pl = soft([(-.30, .770), (.30, .770), (.27, .930), (-.27, .930)], .03, 3); s.gate(lambda z: lerp(.72, .69, sstep(z, 1.1, 1.6)), .60, win, [pl]); s.pocket(pl, r, 'tailgate', .02, paint, .93, paint); s.plate(.842, lambda a, b: (lambda P, N: (P - N * .02, N))(*r(a, b)), 'tailgate', .165, .05); s.strip_([(b, 1.035) for b in [i * .08 - .64 for i in range(17)]], .034, r, 'tailgate', tail, .004, .012); s.strip_([(b, 1.008) for b in [i * .08 - .64 for i in range(17)]], .012, r, 'tailgate', chrome, .006, .012)
    s.roof_(paint, s.rim_()); s.spoiler(.63, .13, paint); s.hood_(); s.screen_()
    s.floor(-1.3, 1.05, .32); s.dash(-.72, 1.055, drop=.50, sy=.30); s.seats(.08, .70, (-.38, .38), .53, .66); s.seats(.98, .70, (-.38, .38), .52, .64, -18, n=16); s.seats(1.80, .72, (-.36, 0, .36), .42, .56, -14, bench=True, n=12); s.belts(.20, 1.55, .5); s.boot(1.10, .50)
    PIV.update({n: (PIV[n][0], PIV[n][1], PIV[n][2]) for n in ('door_rl', 'door_rr')})

def van_box():
    """方頭廂型車: no bonnet, flat square face, driver over the front wheels, slab sides with long windows, black bumpers, sliding doors"""
    mats([.70, .71, .69], 1.7); belt = curve([(-2.1, 1.10), (-1.5, 1.09), (-.8, 1.075), (2.4, 1.075)]); rail = curve([(-2.3, 1.800), (-1.9, 1.838), (-1.2, 1.868), (1.5, 1.872), (2.4, 1.850)]); rake = curve([(.95, 0.), (1.05, .004), (1.14, .035), (1.3, .115), (1.6, .265), (1.86, .410), (1.95, .50)]); UW = -2.215
    def press(y, z):
        d = z - .955; return .009 * (1 - sstep(d, 0, .05)) * sstep(d, -.09, 0) + .007 * (sstep(z, .56, .59) - sstep(z, .90, .93)) * (sstep(y, .50, .56) - sstep(y, 1.86, 1.92)) * -1
    sk = Skin(curve([(.18, .785), (.32, .832), (.6, .845), (1.02, .845), (1.10, .836), (1.3, .815), (1.6, .782), (1.88, .745)]), curve([(.18, -2.27), (.30, -2.325), (.5, -2.345), (.8, -2.338), (1.05, -2.315), (1.14, -2.305), (1.4, -2.300), (1.7, -2.29), (1.9, -2.26)]), curve([(.18, 2.32), (.30, 2.385), (.55, 2.40), (1.0, 2.395), (1.12, 2.385), (1.5, 2.345), (1.78, 2.295), (1.90, 2.23)]), -1.95, 2.02, 4.0, 4.6, rail, rail, -9., -9., press, .006, r1=.075, rake=rake, run=.95)
    ra, rw = .372, .32; Y = (-1.42, 1.20); al = arc(Y[0], rw, ra + .055, 166, 4, 18); D = soft([(-1.975, .425)] + al + [(-.975, .345), (.42, .345), (.42, 1.075), (.42, 1.800), (-.5, 1.805), (-1.975, 1.772), (-1.975, 1.098)], [.01] + [0] * 19 + [.01, .02, 0, .045, .2, .05, 0], 4)
    s = Car(**{**STD, **dict(cab=UW, skin=sk, yw=Y, rw=rw, ra=ra, sill=.345, belt=belt, rail=rail, ft=rail, A=((-2.12, 1.10), (-1.62, 1.85)), door=D, yb=-.86, y0=-2.35, lines=(.865, .89, .915, .935, .955, .975, 1.005), hz=lambda y: .885, belt_mat=black, grip=black, crn=.055, b0=.10, b1=.10, wipers=((.62, .72, -1), (-.10, .66, -1)))}); f, r = sk.front, sk.rear; U = sk.u1; aW = UW - sk.u0; aD = -1.98 - sk.u0
    s.ws = lambda u, v: f(u * aW, lerp(1.125, 1.800, v))[0]; s.edge_at = lambda a, d=0.: 1.098 - d; s.chassis()
    ru = lambda z: U - .755; lampP = soft([(U - .775, .640), (U - .925, .640), (U - .925, 1.000), (U - .775, 1.000)], .02, 3); qw = soft([(.505, 1.140), (1.930, 1.140), (1.885, 1.725), (.505, 1.735)], [.05, .06, .07, .05], 4)
    sides(s, ru, .50, -1.98, .44, lampP, [qw], (-1.02, -.70), clad=.035, clad_off=.010, mirror_at=(-1.86, 1.125), mmat=black, msize=(.17, .255), rock=.17)
    for k in (-1, 1):
        g = sk.side(k); L = 'l' if k > 0 else 'r'; mid = rr(1.215, 1.4365, .030, .588, .004, 1); sheet(mid, g, black, 'glass', .010, off=.002)
        z = 1.018; loft([[on(g, u, z + d, o) for d, o in ((-.020, .000), (-.017, .006), (-.008, .006), (-.005, -.014), (.005, -.014), (.008, .006), (.017, .006), (.020, .000))] for u in [lerp(.45, 1.93, i / 12) for i in range(13)]], black, cap=True, angle=30)
        for n, a, b in (('door_f' + L, -1.02, -.875), ('door_r' + L, -.845, .405), ('body', .435, .80), ('body', 1.60, 2.10)): m = max(2, int((b - a) / .1)); s.strip_([(lerp(a, b, i / m), .600) for i in range(m + 1)], .050, g, n, black, .014, .016)
        # drip rail over the doors
        loft([[on(g, u, s.rail(u) - .030, o) + Vector((0, 0, h)) for o, h in ((-.004, .006), (.016, .008), (.018, .000), (-.004, -.006))] for u in [lerp(-1.9, 2.0, i / 24) for i in range(25)]], paint, cap=True, angle=40)
        fl = soft([(.80, 1.245), (.98, 1.245), (.98, 1.65), (.80, 1.65)], .02, 2)
    HL = soft([(.455, .650), (.735, .650), (.765, .875), (.455, .875)], [.02, .03, .03, .02], 3); IL = soft([(.770, .652), (.900, .660), (.905, .872), (.798, .874)], [.02, .03, .03, .02], 3); GR = soft([(-.435, .655), (.435, .655), (.435, .870), (-.435, .870)], .02, 3)
    zc = lambda a: .515; under = s.nose_(-1.98, .54, .20, zc, [HL, mir(HL), IL, mir(IL), GR]); ch = ccw(sym(clean([(a, z - .0) for a, z in under] + [(0, .20)]))); lo_ = soft([(-.50, .235), (.50, .235), (.50, .325), (-.50, .325)], .02, 3); FG = soft([(.60, .345), (.80, .345), (.80, .425), (.60, .425)], .02, 3); sheet(ch, f, black, 'body', .05, holes=[lo_, FG, mir(FG)], off=.030, du=.06, dv=.05); s.under([(a, .512) for a in [i * .09 - .99 for i in range(23)]], f, .02, .010, black); s.grille(lo_, f, .03, (('h', .030),))
    s.grille(GR, f, .035, (('h', .036),), black, .013); ring(GR, f, ((-.010, -.002), (-.008, .006), (.004, .008), (.008, -.012)), black); s.plate(.405, lambda a, b: (lambda P, N: (P + N * .022, N))(*f(a, b)), w=.165, h=.05); sheet(ccw(dense(soft([(-aW, 1.050), (aW, 1.050), (aW, 1.088), (-aW, 1.088)], .01, 2), .08)), f, black, 'body', .006, off=.004, du=.07); [s.strip_([(q * a, 1.069) for a in [.10 + i * .04 for i in range(12)]], .010, f, 'body', gloss, .006, .008) for q in (-1, 1)]
    def lights(m, k, L):
        n = 'headlight_' + L; s.pocket(m(HL), f, n, .055, chrome); [s.reflector(k * a, .765, .066, f, n, .046) for a in (.530, .680)]; s.cover(m(HL), f, n); s.pocket(m(IL), f, n, .040, chrome); sheet(shrink(m(IL), .012), f, amber, n, .02, off=-.016, du=.05); s.cover(m(IL), f, n); s.pocket(m(FG), lambda a, b: (lambda P, N: (P + N * .03, N))(*f(a, b)), n, .03, black); s.reflector(k * .70, .385, .034, f, n, .012)
        n = 'taillight_' + L; q = [(k * (U - u), z) for u, z in lampP]; s.pocket(q, r, n, .040, redin, .95); [sheet(m(soft([(.785, a), (.915, a), (.915, b), (.785, b)], .010, 2)), r, c, n, .016, off=.001, du=.05, dv=.05) for a, b, c in ((.650, .718, lamp), (.726, .815, amber), (.823, .990, tail))]
    both(lights); zc2 = lambda b: .485; dk = s.tail_(.50, .20, zc2); sheet(ccw(sym(clean(dk + [(0, .20)]))), r, black, 'body', .05, off=.034, du=.06, dv=.05); s.under([(a, .490) for a in [i * .09 - .99 for i in range(23)]], r, .02, .014, black); [sheet(rr(q * .74, .40, .16, .036, .010), r, tail, 'body', .006, off=.042, du=.05) for q in (-1, 1)]; [sheet(rr(q * .30, .478, .40, .010, .003), r, rubber, 'body', .004, off=.038, du=.1) for q in (-1, 1)]
    win = soft([(-.665, 1.150), (.665, 1.150), (.640, 1.735), (-.640, 1.735)], .06, 4); pl = soft([(-.25, .640), (.25, .640), (.25, .790), (-.25, .790)], .02, 3); s.gate(lambda z: .755, .50, win, [pl]); s.pocket(pl, r, 'tailgate', .02, paint, .93, paint); s.plate(.710, lambda a, b: (lambda P, N: (P - N * .02, N))(*r(a, b)), 'tailgate', .165, .05); sheet(rr(0, .875, .36, .050, .012), r, black, 'tailgate', .016, off=.018); s.strip_([(b, 1.045) for b in [i * .1 - .7 for i in range(15)]], .012, r, 'tailgate', paint, .006, .012)
    sheet(shrink(ccw(sym([(a, 1.795) for a in [aW * i / 12 for i in range(13)]] + [(a, s.roofend(sk.u0 + a)) for a in [aW * (1 - i / 12) for i in range(13)]])), .003), f, paint, 'body', .03, du=.055, dv=.02); s.under([(q, 1.797) for q in [lerp(-aW, aW, i / 24) for i in range(25)]], f, .02, -.012); [s.under([(q * aW, z) for z in [lerp(1.10, 1.85, i / 8) for i in range(9)]], f, .02, -.03) for q in (-1, 1)]
    # roof: outline from the nose round to the tail
    k = sk; e = [(p.x, p.y) for p in [k.raw(u, s.roofend(u)) for u in [lerp(k.u0, k.yf, i / 14) for i in range(15)]]] + [(k.raw(u, s.rail(u)).x - .010, k.raw(u, s.rail(u)).y) for u in [lerp(k.yf + .1, k.yr - .05, i / 14) for i in range(15)]] + s.rim_(); P = ccw(clean(sym(clean(e)))); g = numeric(s.H); sheet(P, g, paint, 'roof', .02, du=.10, dv=.12, cu=(-.5, 0, .5)); sheet(shrink(P, .05), lambda x, y: (g(x, y)[0], -g(x, y)[1]), cloth, 'roof', 0, off=.035, du=.25, dv=.25)
    for x in (-.48, -.24, 0, .24, .48): loft([[s.H(x + a, y) + Vector((0, 0, h)) for a, h in ((-.034, -.002), (-.022, .009), (.022, .009), (.034, -.002))] for y in [lerp(-1.45, 1.95, i / 10) for i in range(11)]], paint, 'roof', cap=True, angle=20)
    for q in (-1, 1): tube([on(k.side(q), u, s.roofend(u) if u < k.yf or u > k.yr else s.rail(u), .000) for u in [lerp(k.u0 + .02, k.u1 - .60, i / 44) for i in range(45)]], .0095, rubber, 'body', 0, 5)
    s.screen_(); s.under([(a, 1.108) for a in [lerp(-aD, aD, i / 24) for i in range(25)]], f, .03, -.018)
    s.floor(-2.02, 2.05, .58); s.dash(-1.70, 1.12, drop=.52, sy=.22, tilt=38, wide=.72); s.seats(-.93, .93, (-.38, .38), .50, .62, n=18); s.seats(.30, .90, (-.44, 0, .44), .46, .54, -14, bench=True, n=14); s.belts(-.84, 1.66, .7); box((0, -1.30, .72), (1.50, .80, .26), carpet, 'cabin', .03); s.boot(.46, .60, black); [box((x, 1.36, .608), (.05, 1.70, .014), black, 'cabin', 0) for x in (-.5, -.25, 0, .25, .5)]

def taxi_estate():
    """計程車: a low, long estate car in yellow, falling roof line, sloping rear window, rubbing strips, light box on the roof (it only says TAXI)"""
    mats([.80, .42, .012], 1.6); A0, A1 = (-.94, .958), (-.12, 1.392); belt = curve([(-.94, .958), (0, .966), (1.0, .990), (2.3, 1.035)]); rail = curve([(-.12, 1.392), (.35, 1.428), (.9, 1.425), (1.55, 1.375), (2.1, 1.31)]); ft = curve([(-2.35, .690), (-2.2, .752), (-1.9, .830), (-1.6, .882), (-1.36, .912), (-.94, .958)])
    def press(y, z):
        zc = .790 + .020 * y / 2; d = z - zc; return .010 * (1 - sstep(d, 0, .045)) * sstep(d, -.15, 0) * sstep(y, -1.75, -1.1) - .010 * sstep(z, .36, .43) * (1 - sstep(z, .48, .60)) * sstep(y, -1.0, -.75) * (1 - sstep(y, .75, 1.05)) + .010 * sum(math.exp(-((y - q) / .42) ** 2) for q in (-1.36, 1.36)) * sstep(z, .3, .55) * (1 - sstep(z, .72, .88))
    sk = Skin(curve([(.15, .800), (.27, .842), (.45, .860), (.65, .864), (.82, .852), (.94, .832), (1.02, .802), (1.2, .738), (1.42, .650)]), curve([(.15, -2.20), (.26, -2.295), (.42, -2.345), (.56, -2.350), (.66, -2.320), (.74, -2.25), (.85, -2.08)]), curve([(.15, 2.18), (.27, 2.275), (.45, 2.32), (.70, 2.315), (.90, 2.285), (1.00, 2.245), (1.2, 2.06), (1.42, 1.80)]), -1.52, 1.50, 2.9, 3.4, ft, rail, A0[0], A1[0], press, .018)
    ra, rw = .362, .32; Y = (-1.36, 1.36); cl = arc(Y[1], rw, ra + .065, 176, 120, 10); D = soft([(-.77, .30), (.90, .30)] + cl + [(1.170, .985), (1.120, 1.270), (1.010, 1.368), (.4, 1.380), (-.02, 1.345), (-.775, .963)], [.03, .02] + [0] * 11 + [.03, .06, .06, .2, .06, 0], 4)
    s = Car(**{**STD, **dict(skin=sk, yw=Y, rw=rw, ra=ra, sill=.30, belt=belt, rail=rail, ft=ft, A=(A0, A1), door=D, yb=.165, y0=-2.34, lines=(.40, .45, .50, .56, .73, .76, .785, .81, .84), hz=lambda y: belt(y) - .125, belt_mat=black, grip=paint, hoodc=.030, crn=.040, abow=.014, b0=.18, hoodp=lambda x, y: .010 * (1 - sstep(abs(abs(x) - .33 + .06 * (y + 1)), 0, .10)), hoodcuts=(-.4, -.33, 0, .33, .4))}); f, r = sk.front, sk.rear; U = sk.u1; s.chassis()
    uS, low = -1.755, .50; ru = lambda z: U - lerp(.70, .54, sstep(z, .95, 1.36)); lampP = soft([(U - .715, .745), (U - 1.10, .770), (U - 1.06, .905), (U - .90, .955), (U - .715, .945)], [.02, .05, .05, .06, .02], 3); qw = soft([(1.245, 1.045), (1.93, 1.085), (1.60, 1.272), (1.195, 1.318)], [.03, .04, .10, .03], 3)
    sides(s, ru, .56, uS, low, lampP, [qw], (-.01, .985), clad=.022, clad_mat=paint, clad_off=.005, mirror_at=(-.645, 1.000), rock=.16, msize=(.205, .135))
    for k in (-1, 1):
        g = sk.side(k); L = 'l' if k > 0 else 'r'
        for n, a, b in (('door_f' + L, -.755, .150), ('door_r' + L, .180, .945)): m = 9; s.strip_([(lerp(a, b, i / m), .520) for i in range(m + 1)], .042, g, n, black, .013, .015)
    HL = soft([(.500, .575), (.78, .580), (.99, .655), (1.05, .735), (.80, .705), (.500, .655)], [.02, .08, .05, .02, .08, .015], 3); GR = soft([(-.455, .578), (.455, .578), (.440, .650), (-.440, .650)], .012, 2); LO = soft([(-.50, .265), (.50, .265), (.57, .400), (-.57, .400)], .03, 3); FG = soft([(.70, .285), (.88, .300), (.90, .400), (.73, .385)], .025, 3)
    under = s.nose_(uS, low, .15, lambda a: .215 + .02 * sstep(abs(a), .6, 1.), [HL, mir(HL), GR, LO, FG, mir(FG)]); sheet(ccw(sym(clean(under + [(0, .15)]))), f, black, 'body', .03, off=.002, du=.06, dv=.05); s.grille(LO, f, .04, (('h', .030), ('v', .16))); s.grille(GR, f, .028, (('v', .030),), black, .008); ring(GR, f, ((-.007, -.002), (-.005, .005), (.003, .006), (.006, -.010)), chrome); s.plate(.485, f, w=.165, h=.05)
    [s.strip_([(q * lerp(.25, 1.06, i / 9), .455) for i in range(10)], .034, f, 'body', black, .010, .014) for q in (-1, 1)]; [s.strip_([(q * lerp(0, 1.08, i / 11), .455) for i in range(12)], .034, r, 'body', black, .010, .014) for q in (-1, 1)]
    def lights(m, k, L):
        n = 'headlight_' + L; s.pocket(m(HL), f, n, .055, chrome); s.reflector(k * .600, .618, .046, f, n, .042); s.reflector(k * .745, .632, .046, f, n, .042); s.strip_(m([(.855, .650), (.95, .680), (1.005, .710)]), .036, f, n, amber, -.018); s.cover(m(HL), f, n); s.pocket(m(FG), f, n, .035, black); s.reflector(k * .805, .345, .036, f, n, .030)
        n = 'taillight_' + L; q = [(k * (U - u), z) for u, z in lampP]; s.pocket(q, r, n, .045, redin, .94); s.strip_([(k * b, .905) for b in (.735, .85, .95, 1.02)], .050, r, n, tail, -.010); s.strip_([(k * b, .838) for b in (.735, .85, .95, 1.04)], .040, r, n, amber, -.014); s.strip_([(k * b, .787) for b in (.735, .85, .95, 1.03)], .030, r, n, lamp, -.014); s.cover(q, r, n, plain('TailGlass', (.50, .012, .014), .04, 0., .45))
    both(lights); dk = s.tail_(.56, .16, lambda b: .235); sheet(ccw(sym(clean(dk + [(0, .16)]))), r, black, 'body', .03, off=.002, du=.06, dv=.05); [sheet(rr(q * .78, .335, .16, .034, .010), r, tail, 'body', .006, off=.008, du=.05) for q in (-1, 1)]
    win = soft([(-.610, 1.045), (.610, 1.045), (.485, 1.330), (-.485, 1.330)], .06, 4); pl = soft([(-.27, .690), (.27, .690), (.25, .835), (-.25, .835)], .025, 3); s.gate(lambda z: lerp(.70, .54, sstep(z, .95, 1.36)), .56, win, [pl]); s.pocket(pl, r, 'tailgate', .02, paint, .93, paint); s.plate(.760, lambda a, b: (lambda P, N: (P - N * .02, N))(*r(a, b)), 'tailgate', .165, .05); s.strip_([(b, .880) for b in [i * .07 - .56 for i in range(17)]], .026, r, 'tailgate', chrome, .008, .014)
    s.roof_(paint, s.rim_()); s.spoiler(.53, .10, paint); s.hood_(); s.screen_()
    # light box on the roof
    n = 'roof_sign'; y0 = .22; base = s.H(0, y0).z; sign = plain('SignLamp', (.93, .88, .70), .30); PIV[n] = (0, y0, base); [box((x, y0, base + .012), (.05, .12, .030), rubber, n, .006) for x in (-.20, .20)]; ov = lambda w, d, z: [(x, y0 + y, base + z) for x, y in rr(0, 0, w, d, .045, 4)]
    loft([ov(.52, .150, .026), ov(.54, .165, .032), ov(.54, .165, .046), ov(.525, .152, .050)], black, n, closed=True, cap=True, angle=40); loft([ov(.520, .148, .050), ov(.508, .138, .100), ov(.488, .118, .150), ov(.465, .098, .164), ov(.42, .060, .170)], sign, n, closed=True, cap=True, angle=50)
    for q in (-1, 1):
        c = bpy.data.curves.new('t', 'FONT'); c.body = 'TAXI'; c.size = .118; c.align_x, c.align_y = 'CENTER', 'CENTER'; c.space_character = 1.12; c.offset = .0022; c.resolution_u = 2; c.extrude = .0015; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); lean = math.degrees(math.atan2(.010, .05)); me.transform(Matrix.Translation((0, y0 + q * .0695, base + .100)) @ (rot('Z', 180) if q > 0 else Matrix()) @ rot('X', 90 - lean)); me.uv_layers.new(name='UVMap') if not me.uv_layers else None; add(me, gloss, n, 0, smooth=False)
    # cabin, with a fare meter on the dashboard
    s.floor(-.9, .95, .29); s.dash(-.46, .930); s.seats(.20, .60, (-.36, .36), .50, .56); s.seats(1.08, .62, (-.35, 0, .35), .44, .52, -18, bench=True, n=14); s.belts(.175, 1.28, .42); s.boot(1.18, .60); box((-.24, -.60, .985), (.17, .10, .060), black, 'cabin', .008); box((-.24, -.548, .987), (.145, .003, .042), screen, 'cabin', 0); box((-.28, -.546, .987), (.050, .002, .022), tail, 'cabin', 0); box((-.215, -.546, .987), (.030, .002, .022), tail, 'cabin', 0)
    tube([Vector((.42, 1.45, s.H(.42, 1.45).z - .01)), Vector((.42, 1.80, s.H(.42, 1.6).z + .30))], lambda t: .0045 - .0025 * t, gloss, fil=0, seg=5)

def van_wheel():
    """painted steel wheel 0.64 m with a plain hub cap: turns about x, outside towards +x"""
    mats([1, 1, 1]); R = .32; n = 'wheel'; sc = lambda P: [(x, y) for x, y in P]; tyre = rubber if DRAFT else kit.surface('tyre', (.016, .016, .0165), .84, 0., vary=.15, fn=lambda g, c, r, me, b: (g.mix(g.m('MULTIPLY', g.step(g.noise(6, 7, .65), .45, .75), .34), c, (.10, .094, .085)), r, me, b)); P = [(-.080, .196), (-.094, .206), (-.101, .240), (-.099, .278), (-.090, .304), (-.076, .316)]
    for a, b in ((-.050, -.042), (-.005, .005), (.042, .050)): P += [(a, .320), (a + .001, .3125), (b - .001, .3125), (b, .320)]
    P += [(-d, r) for d, r in [(-.076, .316), (-.090, .304), (-.099, .278), (-.101, .240), (-.094, .206), (-.080, .196)]]; lathe(P, (0, 0, 0), 'x', tyre, n, 52, angle=40); paintw = silver
    for q in (-1, 1):
        for i in range(52): m = rot('X', 360 / 52 * i); box(m @ Vector((q * .066, 0, .3165)), (.022, .0040, .009), dark, n, 0, r=m @ rot('Z', q * 18))
        lathe([(q * .100, .262), (q * .103, .264), (q * .103, .268), (q * .0995, .270)], (0, 0, 0), 'x', tyre, n, 44)
    lathe([(.084, .198), (.094, .200), (.096, .195), (.091, .187), (.074, .184), (.066, .176), (.020, .172), (-.066, .182), (-.084, .196)], (0, 0, 0), 'x', paintw, n, 44, angle=40)
    dep = lambda r: .018 + .040 * math.exp(-((r - .118) / .030) ** 2) + .026 * sstep(r, .09, .02); face = numeric(lambda a, b: Vector((dep(math.hypot(a, b)), a, b)), .003); pol = lambda r, t: (r * math.cos(math.radians(t)), r * math.sin(math.radians(t))); H = [[(pol(.146, 30 * i)[0] + .0145 * math.cos(t), pol(.146, 30 * i)[1] + .0145 * math.sin(t)) for t in [math.pi / 4 * j for j in range(8)]] for i in range(12)]
    sheet([pol(.178, 8 * i) for i in range(45)], face, paintw, n, .008, holes=H, du=.022, dv=.022, edge=.002)
    for i in range(5): q = rot('X', 72 * i); cyl(q @ Vector((.052, 0, .072)), .0095, .026, 'x', chrome, n, 6, .002)
    lathe([(.030, .050), (.064, .048), (.078, .040), (.084, .022), (.085, 0)], (0, 0, 0), 'x', black, n, 24, angle=50); lathe([(.004, 0), (.004, .150), (-.02, .150), (-.02, 0)], (0, 0, 0), 'x', dark, n, 24, angle=30)

def suv_wheel():
    """alloy wheel 0.67 m: turns about x, outside towards +x (turn it half round for the right side)"""
    mats([1, 1, 1]); R = .335; n = 'wheel'; tyre = rubber if DRAFT else kit.surface('tyre', (.016, .016, .0165), .84, 0., vary=.15, fn=lambda g, c, r, me, b: (g.mix(g.m('MULTIPLY', g.step(g.noise(6, 7, .65), .45, .75), .30), c, (.10, .094, .085)), r, me, b)); P = [(-.092, .222), (-.104, .232), (-.110, .262), (-.108, .295), (-.098, .320), (-.084, .331)]
    for a, b in ((-.062, -.052), (-.020, -.010), (.010, .020), (.052, .062)): P += [(a, .335), (a + .001, .327), (b - .001, .327), (b, .335)]
    P += [(-d, r) for d, r in [(-.084, .331), (-.098, .320), (-.108, .295), (-.110, .262), (-.104, .232), (-.092, .222)]]; lathe(P, (0, 0, 0), 'x', tyre, n, 56, angle=40)
    for q in (-1, 1):
        for i in range(56): m = rot('X', 360 / 56 * i); box(m @ Vector((q * .073, 0, .3315)), (.020, .0035, .009), dark, n, 0, r=m @ rot('Z', q * 24))
        lathe([(q * .1095, .280), (q * .1125, .282), (q * .1125, .286), (q * .109, .288)], (0, 0, 0), 'x', tyre, n, 48)
    lathe([(.094, .224), (.103, .226), (.105, .220), (.100, .212), (.080, .208), (.030, .204), (-.075, .206), (-.094, .222)], (0, 0, 0), 'x', silver, n, 48, angle=40); lathe([(.105, .2265), (.1065, .2225), (.103, .2125), (.090, .2095)], (0, 0, 0), 'x', alloy, n, 48, angle=60)
    # five split spokes, cut from one dished face
    dep = lambda r: .090 - .030 * sstep(r, .20, .06) - .012 * math.exp(-(r / .05) ** 2); face = numeric(lambda a, b: Vector((dep(math.hypot(a, b)), a, b)), .003); pol = lambda r, t: (r * math.cos(math.radians(t)), r * math.sin(math.radians(t))); H = []
    for i in range(5):
        c = 72 * i + 90; H.append(soft([pol(.075, c + 36 - 13), pol(.075, c + 36 + 13), pol(.199, c + 36 + 20), pol(.203, c + 36), pol(.199, c + 36 - 20)], [.012, .012, .014, .10, .014], 3)); H.append(soft([pol(.110, c), pol(.199, c - 6.5), pol(.2015, c), pol(.199, c + 6.5)], [.006, .008, 0, .008], 2))
    sheet([pol(.2115, 7.5 * i) for i in range(48)], face, alloy, n, .030, holes=[ccw(h) for h in H], du=.05, dv=.05, edge=.004)
    for i in range(5): q = rot('X', 72 * i + 36); cyl(q @ Vector((.054, 0, .052)), .011, .014, 'x', dark, n, 10, .001); cyl(q @ Vector((.056, 0, .052)), .0075, .018, 'x', chrome, n, 6, .001)
    lathe([(.045, .031), (.066, .030), (.070, .024), (.071, 0)], (0, 0, 0), 'x', gloss, n, 20); lathe([(.030, 0), (.030, .155), (.018, .155), (.018, .150), (.010, .150), (.010, .155), (-.002, .155), (-.002, 0)], (0, 0, 0), 'x', surface_disc(), n, 32, angle=30); q = rot('X', -20); lathe([(.034, .06), (.034, .070), (-.03, .075)], (0, 0, 0), 'x', dark, n, 20)
def surface_disc(): return plain('disc', (.30, .30, .30), .3, .9) if DRAFT else kit.surface('steel_disc', (.30, .30, .30), .32, .9, vary=.2)

# ---------- pictures, files ----------
def unwrap(size):
    """panels keep the flat outline they were cut from; the rest is unfolded; then all islands get their share of the picture"""
    for o in PARTS:
        me = o.data
        if not o.get('sheet'): [me.uv_layers.remove(u) for u in list(me.uv_layers)]; me.uv_layers.new(name='UVMap')
        me.uv_layers.active_index = 0
    def edit(L): bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    edit([o for o in PARTS if not o.get('sheet')]); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=.3, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    edit(PARTS); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    for o in PARTS:
        n, m = o.name.split('.')[0], o.data.materials[0].name; z = max(v.co.z for v in o.data.vertices); k = 1. if m == 'paint' else .30 if m == 'under' else 1.5 if n == 'steering_wheel' else .60 if n == 'cabin' else .22 if not MATS[m]['slot'] else .45 if m in ('carpet', 'cloth') else .9
        if n == 'wheel': k = 1
        u = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers[0].data.foreach_get('uv', u); o.data.uv_layers[0].data.foreach_set('uv', u * k)
    edit(PARTS); bpy.ops.uv.pack_islands(margin=2.5 / size, rotate=True, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
def lighter(J, q, small):
    """copy for a distance: drop loose bits under `small` metres, then thin the rest"""
    o = J.copy(); o.data = J.data.copy(); bpy.context.scene.collection.objects.link(o); bm = bmesh.new(); bm.from_mesh(o.data); seen = set(); kill = []; nid = bm.faces.layers.int['nid']; names = json.loads(J['names'])
    for f in bm.faces:
        if f in seen: continue
        st, isl = [f], []; seen.add(f)
        while st:
            c = st.pop(); isl.append(c)
            for e in c.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        P = [v.co for g in isl for v in g.verts]; d = max(max(p[i] for p in P) - min(p[i] for p in P) for i in range(3))
        if d < small and names[isl[0][nid]] != 'roof_sign' and not (d > .025 and o.data.materials[isl[0].material_index].name in ('Headlight', 'Taillight', 'Indicator')): kill += isl
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free(); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; d = o.modifiers.new('d', 'DECIMATE'); have = tri(o.data); d.ratio = min(1, q / have); bpy.ops.object.modifier_apply(modifier='d')
    bpy.ops.mesh.customdata_custom_splitnormals_clear(); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38)); o['names'] = J['names']; return o

ZH = dict(suv_small='小型休旅車身', suv_family='中型休旅車身', mpv='七人座車身', van_box='方頭廂型車車身', van_wheel='廂型車輪子', taxi_estate='計程車車身（旅行車）', suv_wheel='休旅車輪子')
def pack(names):
    import cv2, shutil, struct as st
    shelf = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'styles/modern/realistic'); os.makedirs(shelf + '/vehicles/cars', exist_ok=True); J = json.load(open(shelf + '/index.json', encoding='utf8')); its = J['categories'].setdefault('vehicles/cars', dict(zh='汽車', items={}))['items']
    for n in names:
        i = json.load(open(f'{W}/info_{n}.json'))[n]; e = dict(zh=ZH[n], file=f'vehicles/cars/{n}.glb', mid=f'vehicles/cars/{n}_mid.glb', far=f'vehicles/cars/{n}_far.glb', tris=i['tris'], tris_mid=i['tris_mid'], tris_far=i['tris_far'], size=i['size'], parts=list(i['pivots']))
        if i['pivots']: e['pivots'] = i['pivots']
        if n in NOTE: e['note'] = NOTE[n]
        its[n] = e
        for x in ('', '_mid', '_far'):
            b = open(f'{OUT}/vehicles/cars/{n}{x}.glb', 'rb').read(); k = st.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + k]); B = bytearray(b[28 + k:]); im = {q['bufferView']: c for c, q in enumerate(j['images'])}; out = b''
            for a in [p['attributes']['NORMAL'] for m in j['meshes'] for p in m['primitives']]:        # thinned copies hold slivers without a normal
                v = j['bufferViews'][j['accessors'][a]['bufferView']]; N = np.frombuffer(B, '<f4', v['byteLength'] // 4, v['byteOffset']).reshape(-1, 3); L = np.linalg.norm(N, axis=1, keepdims=True); N[:] = np.where(L > 1e-6, N / np.maximum(L, 1e-6), [0, 1, 0])
            for v, d in enumerate(j['bufferViews']):
                q = bytes(B[d['byteOffset']:d['byteOffset'] + d['byteLength']])
                if v in im and not x:
                    p = cv2.imdecode(np.frombuffer(q, np.uint8), 1); c = im[v]
                    if c == 2: p = cv2.resize(p, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
                    q = cv2.imencode('.jpg', p, [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tobytes()
                d['byteOffset'], d['byteLength'] = len(out), len(q); out += q + b'\0' * (-len(q) % 4)
            j['buffers'][0]['byteLength'] = len(out); j['asset']['generator'] = 'meshmoor cars'; t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); f = f'{shelf}/vehicles/cars/{n}{x}.glb'; open(f, 'wb').write(st.pack('<III', 0x46546C67, 2, 28 + len(t) + len(out)) + st.pack('<II', len(t), 0x4E4F534A) + t + st.pack('<II', len(out), 0x004E4942) + out); print(os.path.basename(f), f'{os.path.getsize(f) / 1e6:.2f} MB')
    open(shelf + '/index.json', 'w', encoding='utf8').write(json.dumps(J, ensure_ascii=False, indent=1) + '\n')
NOTE = dict(suv_small='輪子用 suv_wheel：x=±0.775、y=0.335、z=1.29／-1.29；改顏色改 Paint', suv_family='輪子用 suv_wheel 放大 1.09：x=±0.80、y=0.365、z=1.38／-1.38；改顏色改 Paint', mpv='輪子用 suv_wheel：x=±0.79、y=0.335、z=1.46／-1.46；後門是滑門：先往外移 x ±0.07，再往後移 z -0.80；改顏色改 Paint', van_box='輪子用 van_wheel：x=±0.735、y=0.32、z=1.42／-1.20；後門是滑門：先往外移 x ±0.07，再往後移 z -1.15；改顏色改 Paint', taxi_estate='輪子用 suv_wheel 縮小 0.955：x=±0.75、y=0.32、z=1.36／-1.36；車頂燈是節點 roof_sign（亮燈改材質 SignLamp），藏起來就是一般旅行車；改顏色改 Paint')

CARS = dict(suv_small=suv_small, suv_family=suv_family, mpv=mpv, van_box=van_box, taxi_estate=taxi_estate, van_wheel=van_wheel, suv_wheel=suv_wheel); LOD = dict(suv_wheel=(2600, 700), van_wheel=(2600, 700))
if __name__ == '__main__':
    from collections import Counter
    if sys.argv[2] == 'pack': pack(sys.argv[3:]); sys.exit()
    n = sys.argv[2]; reset(); CARS[n](); C = Counter()
    for o in PARTS: C[o.name.split('.')[0]] += tri(o.data)
    print('tris', sum(C.values()), dict(C), flush=True); P = f'{OUT}/vehicles/cars/{n}'
    if DRAFT:
        for o in PARTS:
            if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
        names = sorted({o.name.split('.')[0] for o in PARTS})
        for o in PARTS: a = o.data.attributes.new('nid', 'INT', 'FACE'); a.data.foreach_set('value', [names.index(o.name.split('.')[0])] * len(o.data.polygons))
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in PARTS]; bpy.context.view_layer.objects.active = PARTS[0]; bpy.ops.object.join(); J = bpy.context.object; J['names'] = json.dumps(names); write(P + '.glb', J, n, pivots=PIV, double=tuple(MATS)); sys.exit()
    SIZE = 1024 if 'wheel' in n else 2048; unwrap(SIZE); J = bake(list(PARTS), n, SIZE, uv=False, quality=86, margin=4); a = dict(pivots=PIV, tints={'Paint': TINT}, double=('Trim', 'Paint', 'Mirror')); mid, far = LOD.get(n, (13500, 3500))
    import cv2; [cv2.imwrite(f'{W}/{n}_far_{t}.jpg', cv2.resize(cv2.imread(f'{W}/{n}_{t}.jpg'), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92]) for t in ('c', 'n', 'orm')]
    info = {n: write(P + '.glb', J, n, **a)}; info[n]['tris_mid'] = write(P + '_mid.glb', lighter(J, mid, .03), n, decimate=.9999, **a)['tris']; info[n]['tris_far'] = write(P + '_far.glb', lighter(J, far, .09), n + '_far', decimate=.9999, **a)['tris']
    info[n].update(pivots={k: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)] for k, v in PIV.items()}); json.dump(info, open(f'{W}/info_{n}.json', 'w'))
