"""Big and official cars of our own design: city bus, coach, ambulance, patrol car, fire engine, and their wheels. No real make, badge, unit name or plate.
Every distance is its own build (LOD 0 full, 1 mid, 2 far), as in tools/offroad/truck.py, whose helpers are used here.
  python3 tools/cars/service.py <out folder> <name> [0|1|2] [--draft | --count]   (--draft: flat colours, no bake)      names: bus coach ambulance police fire wheel_heavy wheel_dual wheel_light
  python3 tools/cars/service.py <out folder> [names] --index <shelf>                      tidy, copy to the shelf, write index.json; WORK as when they were made
Build space as in kit.py: metres, z up, front = -y, left (driver) = +x."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../offroad')
import kit, truck as T
from kit import *
from truck import box, prism, tube, lathe, cyl, pressed, bead, fine, near, face_out
DRAFT = '--draft' in sys.argv
if DRAFT: kit.surface = lambda name, color, rough=.6, metal=0., slot='Trim', **k: plain(dict(paint='Paint', accent='Accent').get(name, name), color, rough, metal)
lod = lambda *v: v[min(T.LOD, len(v) - 1)]
X3, Y3, Z3 = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)); mv = Matrix.Translation

# ---------- the skin: a rounded box rolled out flat ----------
def ramp(*P):
    """piecewise smooth function through (z, value) points"""
    def f(z):
        if z <= P[0][0]: return P[0][1]
        for (a, p), (b, q) in zip(P, P[1:]):
            if z <= b: return p + (q - p) * (z - a) / (b - a)
        return P[-1][1]
    f.knots = [p[0] for p in P]; return f
def smooth(*P):
    """like ramp, but one soft curve (monotone cubic, no overshoot)"""
    X, Y = zip(*P); n = len(P); d = [(Y[i + 1] - Y[i]) / (X[i + 1] - X[i]) for i in range(n - 1)]; m = [d[0]] + [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [d[-1]]
    def f(z):
        if z <= X[0]: return Y[0]
        for i in range(n - 1):
            if z <= X[i + 1]: h = X[i + 1] - X[i]; t = (z - X[i]) / h; return Y[i] * (1 + 2 * t) * (1 - t) ** 2 + h * m[i] * t * (1 - t) ** 2 + Y[i + 1] * t * t * (3 - 2 * t) - h * m[i + 1] * t * t * (1 - t)
        return Y[-1]
    f.knots = (); return f
TAIL = 200.
class Shell:
    """Outline of the vehicle seen from above, one for every height z. A place on the skin is (a, z): a = way along the outline from the middle of the nose, + to the left side, - to the right. The tail is rolled out from its own middle, which stands at a = TAIL.
    w half width, yf / yr nose and tail, rf / rr corner radii (functions of z or numbers), bow / bowr how far the middle of nose and tail stands out"""
    def __init__(s, w, yf, yr, rf=.3, rr=.2, bow=.1, bowr=.03, rows=()):
        fn = lambda v: v if callable(v) else (lambda z: v)
        s.w, s.yf, s.yr, s.rf, s.rr, s.bow, s.bowr, s.rows = fn(w), fn(yf), fn(yr), fn(rf), fn(rr), bow, bowr, sorted(set(rows) | {k for f in (w, yf, yr, rf, rr) if callable(f) and T.LOD < 2 for k in f.knots})
    def ends(s, z):
        W, r, R = s.w(z), s.rf(z), s.rr(z); q = math.pi / 2; y0 = s.yf(z) + s.bow + r; y1 = s.yr(z) - s.bowr - R; f0 = W - r; f1 = f0 + r * q; r0 = f1 + y1 - y0; r1 = r0 + R * q; return W, r, R, y0, y1, f0, f1, r0, r1, r1 + W - R
    def pt(s, a, z):
        W, r, R, y0, y1, f0, f1, r0, r1, L = s.ends(z); g = -1 if a < 0 or a > TAIL else 1; a = L - abs(a - TAIL) if a > TAIL / 2 else abs(a)
        nose = lambda x, d: Vector((g * x, s.yf(z) + s.bow * (x / W) ** 2 + d, z)); tail = lambda x, d: Vector((g * x, s.yr(z) - s.bowr * (x / W) ** 2 - d, z))
        if a <= f0: return nose(a, 0)
        if a < f1: t = (a - f0) / r; return nose(f0 + r * math.sin(t), r * (1 - math.cos(t)))
        if a <= r0: return Vector((g * W, y0 + a - f1, z))
        if a < r1: t = (r1 - a) / R; return tail(W - R + R * math.sin(t), R * (1 - math.cos(t)))
        return tail(L - a, 0)
    def n(s, a, z, e=.004):
        v = (s.pt(a + e, z) - s.pt(a - e, z)).cross(s.pt(a, z + e) - s.pt(a, z - e)); return v.normalized()
    def at(s, a, z, o=0.): return s.pt(a, z) + s.n(a, z) * o if o else s.pt(a, z)
    def side(s, y, z):
        lo, hi = 0., s.ends(z)[-1]
        for _ in range(34):
            m = (lo + hi) / 2
            if s.pt(m, z).y < y: lo = m
            else: hi = m
        return (lo + hi) / 2
    def nose(s, x, z): W, r, R, y0, y1, f0, *_ = s.ends(z); a = abs(x); a = a if a <= f0 else f0 + r * math.asin(min(1, (a - f0) / r)); return math.copysign(a, x)
    def tail(s, x, z): W, r, R, y0, y1, f0, f1, r0, r1, L = s.ends(z); a = abs(x); a = a if a <= W - R else L - r1 + R * math.asin(min(1, (a - W + R) / R)); return TAIL - math.copysign(a, x)
    def cols(s, z):
        W, r, R, y0, y1, f0, f1, r0, r1, L = s.ends(z); n, m = lod((7, 5), (4, 3), (2, 2)); c = [f0 * k / lod(3, 2, 1) for k in range(1, lod(4, 3, 2))] + [f0 + (f1 - f0) * k / n for k in range(1, n + 1)] + [r0 + (r1 - r0) * k / m for k in range(m + 1)]
        return [0, TAIL] + c + [-q for q in c] + [TAIL + e * (L - q) for q in c if q >= r0 for e in (-1, 1)]
SH = None
def dense(P, step=.2, closed=True):
    out = []
    for a, b in list(zip(P, P[1:])) + ([(P[-1], P[0])] if closed else []):
        k = max(1, math.ceil(math.dist(a, b) / step)); out += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(k)]
    return out if closed else out + [P[-1]]
def cross(P):
    """add points where the outline crosses a cut row, so that edges follow the skin exactly"""
    out = []
    for a, b in zip(P, P[1:] + P[:1]):
        out.append(a); d = b[1] - a[1]
        if abs(d) > .01: out += [(a[0] + (b[0] - a[0]) * (z - a[1]) / d, z) for z in sorted(SH.rows, reverse=d < 0) if min(a[1], b[1]) + .004 < z < max(a[1], b[1]) - .004]
    return out
def ccw(P): return list(P) if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) > 0 else list(reversed(P))
def sd(s, P, step=.45): return ccw([(s * SH.side(y, z), z) for y, z in cross(dense(list(P), step))])
def fr(P, step=.3): return ccw([(SH.nose(x, z), z) for x, z in cross(dense(list(P), step))])
def bk(P, step=.3): return ccw([(SH.tail(x, z), z) for x, z in cross(dense(list(P), step))])
def soft(P, r, n=None):
    """round the corners of an outline; r: one radius, or one per corner"""
    n = lod(4, 2, 1) if n is None else n; out = []; N = len(P); R = r if isinstance(r, (list, tuple)) else [r] * N
    for i in range(N):
        p = Vector(P[i]); a, b = Vector(P[i - 1]) - p, Vector(P[(i + 1) % N]) - p; k = min(R[i], a.length * .49, b.length * .49)
        if k <= 0: out.append(tuple(p)); continue
        a, b = p + a.normalized() * k, p + b.normalized() * k; out += [tuple(a * (1 - t) ** 2 + p * 2 * t * (1 - t) + b * t * t) for t in [j / n for j in range(n + 1)]]
    return out
rect = lambda y0, z0, y1, z1: [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]
rr = lambda y0, z0, y1, z1, r=.05, n=None: soft(rect(y0, z0, y1, z1), r, n)
def arch(y, z, r, z0, n=None):
    """(y, z) points of a wheel arch from front foot to rear foot at height z0"""
    n = n or lod(14, 8, 5); a0 = math.degrees(math.asin(max(-1, min(1, (z0 - z) / r)))); return [(y - r * math.cos(math.radians(a0 + (180 - 2 * a0) * i / n)), z + r * math.sin(math.radians(a0 + (180 - 2 * a0) * i / n))) for i in range(n + 1)]
levels = lambda z0, z1: [z0] + [z for z in SH.rows if z0 + .004 < z < z1 - .004] + [z1]
def wrap(y, z0, z1, tail=False, step=.4):
    """outline of a panel that wraps round nose or tail and ends at y on both sides"""
    A = lambda z: SH.side(y(z) if callable(y) else y, z); L = lambda z: SH.ends(z)[-1]; e = (lambda z: (TAIL - L(z) + A(z), TAIL + L(z) - A(z))) if tail else (lambda z: (-A(z), A(z))); Z = levels(z0, z1)
    return dense([(e(z0)[0], z0), (e(z0)[1], z0)], step, False) + [(e(z)[1], z) for z in Z[1:-1]] + dense([(e(z1)[1], z1), (e(z1)[0], z1)], step, False) + [(e(z)[0], z) for z in reversed(Z[1:-1])]
def inset(P, d):
    out = []
    for i, p in enumerate(P):
        e = [(Vector(b) - Vector(a)).normalized() for a, b in ((P[i - 1], p), (p, P[(i + 1) % len(P)]))]; m = [Vector((-q.y, q.x)) for q in e]; n = m[0] + m[1]; n = n.normalized() if n.length > 1e-6 else m[0]; out.append(tuple(Vector(p) + n * d / max(.5, n.dot(m[0]))))
    return out
def put(me, mats, node, bev=0., angle=35, seg=1):
    """like kit.add, for a mesh whose faces use several materials"""
    if len(mats) == 1: return add(me, mats[0], node, bev, seg, angle=angle)
    idx = [p.material_index for p in me.polygons]; me.materials.clear(); [me.materials.append(m['m']) for m in mats]; me.polygons.foreach_set('material_index', idx); o = bpy.data.objects.new(node, me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(30); bpy.ops.object.modifier_apply(modifier='b')
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50 if bev else angle))
    if bev: w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True; bpy.ops.object.modifier_apply(modifier='w')
    PARTS.append(o); return o
def line(xs, f, a, low):
    """height of the drawn (many-cornered) line over a; left of its first point it runs level at low"""
    if a <= xs[0]: return low
    for p, q in zip(xs, xs[1:]):
        if a <= q: return f(p) + (f(q - 1e-6) - f(p)) * (a - p) / (q - p)
    return 9.
LIVERY = None        # (cut lines ((a, z), (a, z)) in the rolled-out plane as a function of side; test(a, z) -> True where the second colour goes)
def panel(P, mat, node='body', t=.022, off=0., bev=.005, holes=(), livery=True, rows=None, more=()):
    """a sheet of the skin inside the outline P (rolled-out plane), with holes, bent onto the shell"""
    bm = bmesh.new(); tidy = lambda L: [p for i, p in enumerate(L) if math.dist(p, L[i - 1]) > 2e-4]
    for loop in map(tidy, (P, *holes)):
        v = [bm.verts.new((0, a, z)) for a, z in loop]
        for a, b in zip(v, v[1:] + v[:1]): bm.edges.new((a, b))
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bm.edges[:], normal=(1, 0, 0)); A = [p[0] for p in P]; Z = [p[1] for p in P]; lo, hi, z0, z1 = min(A), max(A), min(Z), max(Z)
    cut = lambda co, no: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=.0012, plane_co=co, plane_no=no)
    [cut((0, 0, z), (0, 0, 1)) for z in (SH.rows if rows is None else rows) if z0 + .008 < z < z1 - .008]; [cut((0, a, 0), (0, 1, 0)) for a in sorted({round(c, 4) for c in SH.cols((z0 + z1) / 2)} | set(more)) if lo + .008 < a < hi - .008]
    two = livery and LIVERY and mat is paint
    if two:
        for (a, p), (b, q) in LIVERY[0]:
            if max(a, b) > lo and min(a, b) < hi: cut((0, a, p), (0, q - p, a - b))
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    if two:
        for f in bm.faces: c = f.calc_center_median(); f.material_index = int(LIVERY[1](c.y, c.z))
    keep = T.LOD < 2 and t > 0; ly = bm.verts.layers.float_vector.new('az')
    for v in bm.verts: v[ly] = v.co; v.co = SH.at(v.co.y, v.co.z, off or 1e-9)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(lod(.5, 1.5, 4)), use_dissolve_boundaries=False, verts=bm.verts[:], edges=bm.edges[:], delimit={'MATERIAL'}); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    big = max(bm.faces, key=lambda f: f.calc_area()); q = sum((v[ly] for v in big.verts), Vector()) / len(big.verts); out = SH.n(q.y, q.z); inner = set()
    if keep:
        inner = {v for v in bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])['geom'] if isinstance(v, bmesh.types.BMVert)}; first = big if not all(v in inner for v in big.verts) else None
        for v in inner: v.co = SH.at(v[ly].y, v[ly].z, off - t)
        big = first or max((f for f in bm.faces if not any(v in inner for v in f.verts)), key=lambda f: f.calc_area()); q = sum((v[ly] for v in big.verts), Vector()) / len(big.verts); out = SH.n(q.y, q.z)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); big.normal_update()
    if big.normal.dot(out) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    if keep: bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v in inner for v in f.verts)], context='FACES')
    me = bpy.data.meshes.new('p'); bm.to_mesh(me); bm.free(); return put(me, [mat, accent, scarlet] if two else [mat], node, bev if T.LOD == 0 and keep else 0)
mid = lambda P: ((min(p[0] for p in P) + max(p[0] for p in P)) / 2, (min(p[1] for p in P) + max(p[1] for p in P)) / 2)
def trim(P, prof, mat, node='body', angle=40):
    """a moulding all the way round an outline; prof: (distance inwards, height over the skin)"""
    if T.LOD and len(prof) > 2: prof = [prof[1], prof[-1]]
    R = [inset(P, d) if d else P for d, _ in prof]; return facing(loft([[SH.at(*R[k][i % len(P)], prof[k][1] or 1e-9) for k in range(len(prof))] for i in range(len(P) + 1)], mat, node, angle=angle), SH.n(*mid(P)))
def facing(o, n):
    """an open sheet: turn it to look along n (a vector, or a function of a point)"""
    if sum(p.normal.dot(n(p.center) if callable(n) else n) * p.area for p in o.data.polygons) < 0: o.data.flip_normals()
    return o
RUB = ((0, -.002), (.002, .004), (.012, .005), (.018, .001), (.019, -.010))
def pane(P, node='glass', off=-.006, seal=RUB, mat=None):
    """a window: rubber seal and a sheet of glass"""
    if T.LOD < 2: trim(P, seal, rubber, node)
    return panel(inset(P, .017) if T.LOD < 2 else P, mat or glass, node, 0, off, 0, livery=False)
def seam(P, w=.006, node='body', mat=None):
    """the dark gap round a flap"""
    if T.LOD == 0: P = dense(P, .15); Q = inset(P, w); facing(loft([[SH.at(*q[i % len(P)], .0025) for q in (P, Q)] for i in range(len(P) + 1)], mat or gap, node, angle=60), SH.n(*mid(P)))
def bar(x0, x1, z, h, d, mat, node='body', tail=False, o=0., n=None, arc_=0.):
    """a slat that follows nose or tail"""
    f = SH.tail if tail else SH.nose; k = n or lod(8, 5, 2); X = [x0 + (x1 - x0) * i / k for i in range(k + 1)]; q = [(-h / 2, o - .002), (-h / 2, o + d * .8), (-h * .3, o + d), (h * .3, o + d), (h / 2, o + d * .8), (h / 2, o - .002)] if T.LOD == 0 else [(-h / 2, o - .002), (-h / 2, o + d), (h / 2, o + d), (h / 2, o - .002)]
    zz = lambda x, e: z + e - arc_ * (2 * (x - x0) / (x1 - x0) - 1) ** 2; return loft([[SH.at(f(x, zz(x, e)), zz(x, e), v or 1e-9) for e, v in q] for x in X], mat, node, cap=True, closed=True, angle=30)
def latch(a, z, w=.07, h=.035, node='body', mat=None):
    """small sunk handle of a flap"""
    if T.LOD == 0: c = SH.at(a, z); m = frame(a, z); plate(m, w, h, .004, mat or black, node); plate(m @ mv((0, -.004, .004)), w * .7, h * .35, .004, gun, node)
def frame(a, z, o=0.):
    """matrix standing on the skin: x along the side, y outwards negative (-y = out), z up the skin"""
    n = SH.n(a, z); u = SH.pt(a + .004, z) - SH.pt(a - .004, z); u.normalize(); v = n.cross(u); return mv(SH.at(a, z, o or 1e-9)) @ Matrix((u, -n, v)).transposed().to_4x4()
def plate(M, w, h, t, mat, node='body', r=.006, seg=2, rings=None):
    """a small raised plate with round corners on frame M"""
    if T.LOD == 2 and max(w, h) < .09: return
    q = [(x, z) for x, z in soft(rect(-w / 2, -h / 2, w / 2, h / 2), min(r, w * .45, h * .45), lod(seg, 1, 1))] if T.LOD < 2 else rect(-w / 2, -h / 2, w / 2, h / 2); rg = rings or [(0, 0), (0, t * .7), (t * .3, t)]
    if T.LOD == 2: rg = [rg[0], rg[-1]]
    return loft([[M @ Vector((x * (1 - 2 * i / w), -d, z * (1 - 2 * i / h))) for x, z in q] for i, d in rg], mat, node, cap=True, closed=True, angle=32)
def disc(M, prof, mat, node='body', seg=20, angle=25):
    """turned part on frame M; prof: (height out, radius)"""
    k = lod(seg, max(8, seg // 2), 6); S = [[M @ Vector((r * math.cos(2 * math.pi * i / k), -d, r * math.sin(2 * math.pi * i / k))) for i in range(k)] for d, r in prof]; o = loft(S, mat, node, cap=False, closed=True, angle=angle)
    c = M @ Vector((0, 0, 0)); n = (M.to_3x3() @ Vector((0, -1, 0)))
    if sum(p.normal.dot(n) * p.area for p in o.data.polygons) < 0: o.data.flip_normals()
    return o
def roof(z0, h, ins, mat, crown=.03, node='roof', steps=None):
    """closes the top: rolls over from the skin at z0, up h and in by ins, then a slight crown to a ridge"""
    W, r, R, y0, y1, f0, f1, q0, q1, L = SH.ends(z0); n, m = lod((6, 4), (3, 2), (2, 2)); a = [f0 * i / 3 for i in range(4)] + [f0 + (f1 - f0) * i / n for i in range(1, n + 1)] + [q0 + (q1 - q0) * i / m for i in range(m + 1)] + [q1 + (L - q1) * i / 2 for i in (1, 2)][lod(0, 0, 1):]
    a = a + [-q for q in reversed(a[1:-1])]; k = steps or lod(5, 3, 1); S = []; base = [(SH.pt(q, z0), SH.n(q, z0), min(ins, .92 * R) if abs(q) > q0 - .001 else ins) for q in a]        # no wider than the corner, or it folds
    for i in range(k + 1): t = math.pi / 2 * i / k; S.append([p - Vector((n_.x, n_.y, 0)).normalized() * e * (1 - math.cos(t)) + Z3 * h * math.sin(t) for p, n_, e in base])
    top = S[-1]
    for f in lod((.55, .0), (.0,), (.0,)): S.append([Vector((p.x * f, p.y + (0 if y0 < p.y < y1 else (y0 - p.y) * .35 * (1 - f) if p.y <= y0 else (y1 - p.y) * .35 * (1 - f)), p.z + crown * (1 - f * f))) for p in top])
    return facing(loft(S, mat, node, closed=True, angle=40), Z3)

# ---------- parts that repeat: baked once, copied after the bake ----------
INST = {}
class many:
    """with many('seat', [Matrix, ...]): build one at the origin of the first matrix; the others share its picture"""
    def __init__(s, name, M): s.name, s.M = name, M
    def __enter__(s): s.k = len(PARTS); return s
    def __exit__(s, *e):
        if e[0]: return
        i = len(INST) + 1; INST[i] = s.M
        for o in PARTS[s.k:]: o.data.transform(s.M[0]); o.data.update(); o.data.attributes.new('inst', 'INT', 'FACE').data.foreach_set('value', [i] * len(o.data.polygons))
def spread(J):
    if 'inst' not in J.data.attributes: return J
    new = []
    for i, Ms in INST.items():
        inv = Ms[0].inverted()
        for M in Ms[1:]:
            o = J.copy(); o.data = J.data.copy(); bpy.context.scene.collection.objects.link(o); v = np.empty(len(o.data.polygons), int); o.data.attributes['inst'].data.foreach_get('value', v); bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if v[f.index] != i], context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.transform(M @ inv); new.append(o)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in new + [J]]; bpy.context.view_layer.objects.active = J; bpy.ops.object.join(); return J

# ---------- surfaces ----------
def mats():
    global paint, accent, black, gloss, rubber, gap, steel, dark, gun, chrome, floor, liner, grey, seat, seat2, pole, white, glass, lamp, tail, amber, clear, mir, led, red, blue, silver, scarlet, navy
    def road(low, k):
        def f(g, c, r, me, b):
            """city paint: film of road dirt from below, faint rain streaks, a few stone chips low down. White, so that the game's colour shows"""
            s = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, s.inputs[0]); z = s.outputs[2]; u = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.nrm, u.inputs[0]); wall = g.m('SUBTRACT', 1., g.step(u.outputs[2], .35, .8))
            film = g.m('MULTIPLY', g.step(g.noise(1.7, 6, .62), .40, .75), .16 * k); c = g.mix(film, c, (.52, .49, .44)); r = g.m('ADD', r, g.m('MULTIPLY', film, .7))
            run = g.m('MULTIPLY', g.m('MULTIPLY', g.step(g.noise(11, 5, .62, stretch=(1, 1, .05)), .52, .74), wall), .22 * k); c = g.mix(run, c, (.40, .37, .33)); r = g.m('ADD', r, g.m('MULTIPLY', run, .6))
            d = g.m('SUBTRACT', 1., g.step(z, low - .25, low + .55)); f = g.m('MULTIPLY', g.step(g.m('ADD', g.m('MULTIPLY', d, .85), g.m('MULTIPLY', g.m('SUBTRACT', g.noise(6, 8, .7), .5), 1.)), .38, 1.0), .72 * k); c = g.mix(f, c, (.27, .245, .21)); r = g.m('ADD', g.m('MULTIPLY', r, g.m('SUBTRACT', 1., f)), g.m('MULTIPLY', f, .75))
            chip = g.m('MULTIPLY', g.step(g.noise(85, 2, .5), .715, .735), g.m('SUBTRACT', 1., g.step(z, low, low + .7))); c = g.mix(g.m('MULTIPLY', chip, .8), c, (.16, .13, .12)); return c, r, me, g.m('SUBTRACT', b, g.m('MULTIPLY', chip, .0004))
        return f
    P = dict(vary=.05, fn=road(.45, 1.)) if not DRAFT else {}
    paint = kit.surface('paint', (.86, .86, .85), .30, 0., 'Paint', **P); accent = kit.surface('accent', (.86, .86, .85), .30, 0., 'Accent', **P); S = lambda n, c, r, m=0., **k: kit.surface(n, c, r, m, **k)
    black = S('plastic', (.026, .027, .028), .55, mud=.35, mudz=(.3, .9)); gloss = S('gloss', (.012, .013, .014), .16, mud=.15, mudz=(.4, 1.6)); rubber = S('rubber', (.016, .016, .016), .75, mud=.2, mudz=(.3, 1.)); gap = S('gap', (.006, .006, .006), .95); steel = S('steel_black', (.035, .036, .038), .48, .4, chips=.10, mud=.5, mudz=(.3, 1.))
    dark = S('under', (.028, .026, .024), .85, .15, chips=.4, mud=.9, mudz=(.4, 1.1)); gun = S('steel_bare', (.36, .355, .35), .38, .9, vary=.2); chrome = S('chrome', (.62, .62, .62), .16, 1., vary=.1); floor = S('floor', (.075, .078, .082), .8, vary=.35); liner = S('liner', (.42, .42, .40), .7, vary=.15); grey = S('dash', (.060, .062, .066), .7, vary=.2)
    seat = S('seat', (.035, .075, .16), .88, weave=.00025, vary=.3); seat2 = S('seat_shell', (.10, .105, .115), .55, vary=.2); pole = S('pole', (.72, .44, .03), .35, vary=.15); white = S('white', (.70, .70, .68), .45, vary=.12); silver = S('silver', (.42, .43, .44), .36, .55, vary=.15, mud=.4, mudz=(.35, .9))
    scarlet = S('letters_red', (.52, .012, .012), .4, vary=.1); navy = S('letters_blue', (.012, .035, .20), .4, vary=.1)
    glass = plain('Glass', (.045, .060, .062), .04, 0., .50); lamp = plain('Headlight', (.88, .90, .90), .10); tail = plain('Taillight', (.42, .012, .010), .20); amber = plain('Indicator', (.80, .25, .02), .22); clear = plain('Lens', (.80, .84, .86), .04, 0., .22); mir = plain('Mirror', (.75, .78, .80), .05, 1.); led = plain('Sign', (1., .42, .04), .5, 0., 1., 1.); red = plain('Beacon_red', (.75, .015, .010), .15); blue = plain('Beacon_blue', (.015, .06, .80), .15)

# ---------- things every big car has ----------
def onside(text, s, y, z, h, mat, o=.0025, on=None):
    """letters standing upright on a flank, read from outside; on: the door they hang on"""
    letters(text, frame(s * SH.side(y, z), z), h, mat, 'marking' + ('_' + on if on else ''), bend=lambda x, q, t: SH.at(s * SH.side(y + s * x, z + q), z + q, o))
def dots(text, M, h, mat, node, px=16, font=5, fill=.82):
    """text as rows of small lit bars on frame M (centred)"""
    from PIL import Image, ImageDraw, ImageFont
    if T.LOD == 2: return
    F = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', px, index=3); b = F.getbbox(text); I = Image.new('L', (b[2] - b[0] + 2, b[3] - b[1] + 2)); ImageDraw.Draw(I).text((1 - b[0], 1 - b[1]), text, 255, F); A = np.array(I) > 120; q = h / A.shape[0]; V = []; f = []
    for j, row in enumerate(A):
        i = 0
        while i < len(row):
            if row[i]:
                k = i
                while k < len(row) and row[k]: k += 1
                x0, x1 = (i - len(row) / 2) * q, (k - len(row) / 2 - 1 + fill) * q; z1 = (A.shape[0] / 2 - j) * q; z0 = z1 - q * fill; n = len(V); V += [M @ Vector(p) for p in ((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1))]; f.append((n, n + 1, n + 2, n + 3)); i = k
            else: i += 1
    me = bpy.data.meshes.new('t'); me.from_pydata([tuple(v) for v in V], [], f); return add(me, mat, node, smooth=False)
def letters(text, M, h, mat, node='marking', t=.0025, mirror_=False, bend=None, font='Black'):
    """cut-out letters lying on frame M, centred, h high"""
    c = bpy.data.curves.new('t', 'FONT'); c.font = bpy.data.fonts.load(f'/usr/share/fonts/opentype/noto/NotoSansCJK-{font}.ttc', check_existing=True); c.body = text; c.resolution_u = lod(3, 1, 1); o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    P = np.array([v.co for v in me.vertices]); lo, hi = P.min(0), P.max(0); k = h / (hi[1] - lo[1]); bm = bmesh.new(); bm.from_mesh(me)
    for v in bm.verts:
        x, z = (v.co.x - (lo[0] + hi[0]) / 2) * k * (-1 if mirror_ else 1), (v.co.y - (lo[1] + hi[1]) / 2) * k; v.co = bend(x, z, t) if bend else M @ Vector((x, -t, z))
    n = M.to_3x3() @ Vector((0, -1, 0)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.dot(n) < 0: f.normal_flip()
    bm.to_mesh(me); bm.free(); return add(me, mat, node, smooth=False)
def chassis(x, y0, y1, axles, z=.56, rw=.48, w=1.25, ball=.19):
    mirror(lambda s: box((s * x, (y0 + y1) / 2, z), (.09, y1 - y0, .20), dark, bev=0)); near(lambda: [box((0, y, z), (2 * x, .08, .14), dark, bev=0) for y in np.arange(y0 + .3, y1, 1.3)])
    for y in axles:
        cyl((0, y, rw), .065, 2 * w - .5, 'x', dark, seg=10); lathe([(-.22, .07), (-.08, ball), (.08, ball), (.22, .07)], (0, y, rw), 'x', dark, seg=14); near(lambda: mirror(lambda s: cyl((s * (x + .06), y + .22, z + .02), .11, .20, 'z', rubber, seg=12, bev=.03)))
    near(lambda: tube([(0, axles[0], z - .06), (0, axles[-1] + (.0 if len(axles) > 1 else 1.6), z - .06)], .045, dark, fil=0, seg=8))
def well(y, z, r, x0, x1, z0=.3):
    """dark barrel over a wheel, both sides"""
    A = arch(y, z, r, z0, lod(12, 8, 5))
    for s in (-1, 1):
        o = loft([[(s * x, *p) for x in (x0, x1)] for p in A], dark, angle=60)
        if sum((Vector((0, y, z)) - p.center).dot(p.normal) for p in o.data.polygons) < 0: o.data.flip_normals()
        o = add(mesh([(s * x0, *p) for p in A], [tuple(range(len(A)))]), dark, smooth=False)
        if o.data.polygons[0].normal.x * s < 0: o.data.flip_normals()
def lip(s, y, z, r, z0, mat=None, w=.05, h=.014):
    """the rolled edge of a wheel arch, on the skin"""
    if T.LOD == 2: return
    a, b = arch(y, z, r, z0, lod(20, 10)), arch(y, z, r + w, z0, lod(20, 10)); M = lambda p, o: SH.at(s * SH.side(*p), p[1], o); mix = lambda p, q, f: (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)
    facing(loft([[M(mix(p, q, f), o) for f, o in ((0, -.05), (0, h), (.35, h + .003), (.85, h * .7), (1, .0005))[::lod(1, 2)]] for p, q in zip(a, b)], mat or black, angle=50), X3 * s)
def wheel_hand(c, tilt, r=.225, node='steering_wheel', col=.45):
    """steering wheel with column"""
    M = mv(c) @ rot('X', tilt); n = lod(30, 14, 8); tube([M @ Vector((r * math.cos(t), r * math.sin(t), 0)) for t in [i * 2 * math.pi / n for i in range(n)]], .016, rubber, node, 0, 8, True)
    near(lambda: [tube([M @ Vector((0, 0, -.03)), M @ Vector(((r - .005) * math.cos(t), (r - .005) * math.sin(t), 0))], .013, grey, node, seg=6) for t in (.35, math.pi - .35, -math.pi / 2)]); lathe([(.0, .0), (.0, .05), (-.04, .062), (-.07, .04)], (0, 0, 0), 'z', grey, node, 14).data.transform(M); PARTS[-1].data.update(); tube([M @ Vector((0, 0, -.05)), M @ Vector((0, 0, -col))], .035, grey, 'cabin', seg=8)
def big_seat(M, w=.50, mat=None, node='cabin', h=.78, arm=False, foot=True):
    """driver's or crew seat: shell, stuffed pads, head rest; M: floor point under the seat, looking to -y"""
    m = mat or seat; B = lambda c, s, mt, b, r=None, tp=(1, 1): (box(c, s, mt, node, b, r, tp), PARTS[-1].data.transform(M), PARTS[-1].data.update())
    B((0, 0, .47), (w, .50, .13), m, .045, rot('X', -4)); B((0, .27, .53 + h / 2), (w, .13, h), m, .050, rot('X', -9), (.86, .9)); near(lambda: [B((q * (w / 2 - .035), -.0, .515), (.07, .46, .09), m, .03) for q in (-1, 1)]); near(lambda: [B((q * (w / 2 - .045), .225, .80), (.075, .11, .42), m, .03, rot('X', -9)) for q in (-1, 1)]); B((0, .375, .60 + h), (.28, .09, .20), m, .035, rot('X', -9)); foot and B((0, .02, .22), (w * .7, .36, .38), grey, .03)
    if arm: near(lambda: [B((q * (w / 2 + .03), .06, .68), (.055, .30, .05), grey, .018) for q in (-1, 1)])
def mirror_arm(P, c, w, h, s, node='mirror', d=.075, mat=None):
    """outside mirror: arm P, housing at c, glass looking back"""
    m = mat or black; tube(P, .016, m, node, .05, 8); q = soft(rect(-w / 2, -h / 2, w / 2, h / 2), .04, lod(4, 2, 1)); c = Vector(c)
    loft([[c + Vector((x * k, y, z * k)) for x, z in q] for y, k in ((d * .5, .93), (d * .55, 1.0), (d * .1, 1.0), (-d * .3, .93), (-d * .5, .74))[::lod(1, 1, 2)]], m, node, cap=True, closed=True, angle=45)
    add(mesh([c + Vector((x * .88, d * .56, z * .88)) for x, z in q], [tuple(range(len(q)))]), mir, node, smooth=False)
def wiper(a0, z0, a1, z1, L=.62, o=.030):
    """arm from a pivot on the skin to the middle of a blade lying on the glass; places in the rolled-out plane"""
    if T.LOD == 2: return
    p, q = SH.at(a0, z0, o), SH.at(a1, z1, o + .006); cyl(tuple(SH.at(a0, z0, o * .5)), .022, .05, 'y', black, seg=10); tube([p, p.lerp(q, .5) + SH.n((a0 + a1) / 2, (z0 + z1) / 2) * .012, q], .008, black, fil=.05, seg=5); d = Vector((a1 - a0, z1 - z0)).normalized(); e = d
    k = lod(8, 4); tube([SH.at(a1 + e.x * L * (i / k - .5) , z1 + e.y * L * (i / k - .5), .010) for i in range(k + 1)], .007, rubber, fil=0, seg=4)
def lamp_round(M, r, mat, node, depth=.03, ring=True):
    """round reflector lamp on frame M: chrome bowl and domed glass"""
    if T.LOD == 2: return disc(M, [(0, r), (.012, r * .7), (.014, .001)], mat, node, 8)
    if ring: disc(M, [(-.002, r * 1.16), (.010, r * 1.14), (.012, r * 1.02), (.0, r * .98)], chrome if mat is lamp else black, node, 22)
    disc(M, [(.004, r), (.013, r * .82), (.019, r * .45), (.021, .001)], mat, node, 22, 60)
def lamp_bar(M, w, h, mat, node, d=.016, r=.012, ribs=0):
    plate(M, w, h, d, mat, node, r, 3, [(0, 0), (0, d * .6), (d * .35, d * .95), (d * .8, d)])
    if ribs: fine(lambda: [plate(M @ mv((-w / 2 + w * (i + .5) / ribs, -d + .001, 0)), .004, h * .82, .0025, mat, node, .001, 1) for i in range(ribs)])
def licence(M, w=.38, h=.16):
    """blank plate in a black holder"""
    plate(M, w + .03, h + .03, .010, black, r=.01); plate(M @ mv((0, -.010, 0)), w, h, .004, white, r=.012); near(lambda: [disc(M @ mv((x, -.014, h * .36)), [(0, .008), (.003, .006), (.004, .001)], gun, seg=8) for x in (-w * .36, w * .36)])

PIV = {}; META = {}

# ---------- city bus ----------
def seat_pair(shell=True):
    """one city bus seat at the origin (floor point under its front edge, looking to -y)"""
    c = 'cabin'; w = .43
    if T.LOD == 2: box((0, .22, .42), (w, .44, .06), seat, c, 0); return box((0, .44, .74), (w, .05, .64), seat, c, 0, rot('X', -9))
    prism(soft([(0, .40), (.42, .37), (.50, 1.06), (.46, 1.07), (.38, .44), (0, .455)], [.02, .06, .02, .02, .05, .02], lod(3, 0)) if T.LOD == 0 else [(0, .40), (.42, .37), (.50, 1.06), (.46, 1.07), (.38, .44), (0, .455)], 'x', -w / 2, w / 2, seat2, c, .008 if T.LOD == 0 else 0, 1)
    box((0, .19, .462), (w - .05, .36, .045), seat, c, .018, rot('X', -4)); box((0, .405, .77), (w - .05, .045, .48), seat, c, .018, rot('X', -9)); fine(lambda: tube([(-w / 2 + .05, .47, 1.05), (-w / 2 + .05, .475, 1.12), (w / 2 - .05, .475, 1.12), (w / 2 - .05, .47, 1.05)], .013, pole, c, .04, 6, n=2)); box((0, .22, .20), (.05, .30, .40), steel, c, 0)
def bus():
    """12 m low-floor city bus: upright nose, one big windscreen with a route sign above, two double doors on the kerb side"""
    global SH, LIVERY
    w = ramp((.3, 1.235), (.62, 1.25), (1.1, 1.25), (2.86, 1.205)); SH = Shell(w, ramp((.28, -5.80), (.62, -5.88), (1.0, -5.87), (2.40, -5.79), (2.86, -5.70)), ramp((.28, 5.93), (.60, 6.0), (1.3, 6.0), (2.86, 5.90)), .34, .20, .12, .03, lod([.62, 1.0, 1.5, 2.0, 2.45, 2.7], [.62, 1.1, 2.0], [1.05])); R, ZW, YF, YR, AR = .478, .478, -3.25, 2.70, .575
    # livery: the second colour sweeps up towards the tail
    q0 = SH.side(1.2, 1.5); q1 = SH.side(3.4, 1.5); q2 = SH.side(5.6, 1.5); L = SH.ends(1.5)[-1]
    def edge(a):
        return .80 if a < q0 else .80 + 2.3 * ((a - q0) / (q2 - q0)) ** 1.7 if a < q2 + .4 else 9
    def test(a, z): return z < line(xs, edge, L - abs(a - TAIL) if a > TAIL / 2 else abs(a), .80)
    xs = [q0 + (q2 + .4 - q0) * i / lod(9, 5, 3) for i in range(lod(9, 5, 3) + 1)]; half = [((-q0, .80), (q0, .80))] + [((a, edge(a)), (b, edge(b - 1e-6))) for a, b in zip(xs, xs[1:])]; LIVERY = (half + [((-a, p), (-b, q)) for (a, p), (b, q) in half[1:]] + [((TAIL + e * (L - a), p), (TAIL + e * (L - b), q)) for (a, p), (b, q) in half[1:] for e in (-1, 1)], test)
    chassis(.42, 1.5, 5.4, (YR,), .52, ZW, 1.2); cyl((0, YF, .27), .06, 1.9, 'x', dark, seg=8); box((0, -.2, .318), (1.10, 10.4, .02), dark, bev=0); [box((s * .87, y, .318), (.64, l, .02), dark, bev=0) for s in (-1, 1) for y, l in ((-4.65, 1.5), (-.35, 4.4), (4.35, 2.0))]; [well(y, ZW, AR + .02, x0, 1.225, .33) for y, x0 in ((YF, .78), (YR, .56))]
    # --- floor and lining
    c = 'cabin'; box((0, -2.0, .355), (1.50, 6.7, .03), floor, c, 0); [box((s * .97, y, .355), (.46, l, .03), floor, c, 0) for s in (-1, 1) for y, l in ((-4.60, 1.40), (-.64, 3.98))]; box((0, 3.55, .745), (1.10, 4.3, .03), floor, c, 0); [box((s * .87, y, .745), (.64, l, .03), floor, c, 0) for s in (-1, 1) for y, l in ((1.72, .70), (4.50, 2.4))]; box((0, 1.36, .56), (2.40, .03, .38), floor, c, 0); near(lambda: box((0, 1.34, .745), (2.3, .05, .02), pole, c, 0)); box((0, .05, 2.83), (2.26, 10.7, .03), liner, c, 0)
    for s in (-1, 1):
        for y, x, zt in ((YF, .755, 1.10), (YR, .535, 1.10)): box((s * (x + 1.2) / 2, y, zt), (1.2 - x, 1.30, .03), grey, c, .008); box((s * x, y, (zt + .37) / 2), (.03, 1.30, zt - .37), grey, c, .008); [box((s * (x + 1.2) / 2, y + e * .64, (zt + .37) / 2), (1.2 - x, .02, zt - .37), grey, c, 0) for e in (-1, 1)]
        for y0, y1, zz in (((-5.3, -3.9, .37), (-2.6, 1.35, .37), (1.35, 2.05, .75), (3.35, 5.7, .75)) if s > 0 else ((-4.1, -3.9, .37), (-2.6, -.72, .37), (.72, 1.35, .37), (1.35, 2.05, .75), (3.35, 5.7, .75))): facing(add(mesh([(s * 1.20, y0, zz), (s * 1.20, y1, zz), (s * 1.21, y1, 1.09), (s * 1.21, y0, 1.09)], [(0, 1, 2, 3)]), liner, c, smooth=False), X3 * -s)
        near(lambda: box((s * 1.03, -.1, 2.66), (.30, 9.2, .16), liner, c, .05)); near(lambda: box((s * .74, -.1, 2.79), (.16, 9.0, .02), white, c, 0))
    facing(add(mesh([(-1.15, 5.70, .75), (1.15, 5.70, .75), (1.15, 5.70, 1.62), (-1.15, 5.70, 1.62)], [(0, 1, 2, 3)]), liner, c, smooth=False), -Y3)
    # --- sides
    sill, top = 1.10, 2.46
    def skirt(s, y0, y1, z0=.31, z1=1.085, ay=None):
        lo = [(y0, z0), (y1, z0)] if ay is None else [(y0, z0)] + arch(ay, ZW, AR, z0) + [(y1, z0)]; panel(sd(s, lo + [(y1, z1), (y0, z1)]), paint)
    def flap(s, y0, z0, y1, z1): P = sd(s, rr(y0, z0, y1, z1, .02)); seam(P); latch(s * SH.side((y0 + y1) / 2, z0 + .07), z0 + .07)
    def band(s, y0, y1, holes):
        """black window band with its panes"""
        H = [sd(s, rr(a, sill + .02, b, top - .03, .07)) for a, b in holes]; panel(sd(s, rect(y0, sill, y1, top)), gloss, holes=[inset(h, -.0005) for h in H], off=-.001, bev=.003); [pane(h) for h in H]
        for a, b in holes[lod(1, 1, 9):]:      # tilting top light
            if b - a > .9: fine(lambda: (box(tuple(SH.at(s * SH.side((a + b) / 2, 2.12), 2.12, .001)), (.012, b - a - .05, .028), black, bev=.003), box(tuple(SH.at(s * SH.side((a + b) / 2, 2.15), 2.15, .008)), (.012, .10, .03), black, bev=.004)))
    fn = YF - .90
    for s in (1, -1):
        cove = rect(-5.42, top + .004, 5.72, 2.86); panel(sd(s, cove, .7), paint, bev=.004)
        lip(s, YF, ZW, AR - .012, .32); lip(s, YR, ZW, AR - .012, .32)
    skirt(1, -5.42, -4.18); skirt(1, -4.17, -2.32, ay=YF); [skirt(1, a, b) for a, b in ((-2.31, -.72), (-.71, .88), (.89, 1.78))]; skirt(1, 1.79, 3.62, ay=YR); skirt(1, 3.63, 4.80); skirt(1, 4.81, 5.72)
    skirt(-1, -4.10, -2.32, ay=YF); [skirt(-1, a, b) for a, b in ((-2.31, -.75), (.75, 1.78))]; skirt(-1, 1.79, 3.62, ay=YR); skirt(-1, 3.63, 4.80); skirt(-1, 4.81, 5.72)
    band(1, -5.42, 5.72, [(-5.36, -4.24), (-4.16, -2.56), (-2.48, -.88), (-.80, .80), (.88, 2.48), (2.56, 4.16), (4.24, 5.10)]); band(-1, -4.10, -.75, [(-4.04, -2.50), (-2.42, -.82)]); band(-1, .75, 5.72, [(.82, 2.48), (2.56, 4.16), (4.24, 5.10)])
    flap(1, -4.95, .42, -4.45, .92); flap(1, -1.9, .42, -1.1, .92); flap(-1, 3.80, .42, 4.62, .95); flap(1, 3.80, .42, 4.62, .95); flap(1, 1.02, .62, 1.30, .92)
    for s in (1, -1):       # grille of the engine bay, side lamps
        G = sd(s, rr(4.95, .45, 5.55, 1.0, .03)); trim(G, ((0, 0), (.004, .010), (.018, .010), (.022, 0)), black); near(lambda: [box(tuple(SH.at(s * SH.side(5.25, .50 + .05 * i), .50 + .05 * i, .004)), (.018, .55, .020), black, bev=0, r=rot('Y', s * 35)) for i in range(lod(10, 6))]); panel(inset(G, .01), gap, t=0, off=.001, bev=0)
        for y in (-3.95, -1.6, 1.4, 4.0): near(lambda: lamp_bar(frame(s * SH.side(y, 1.03), 1.03), .085, .030, amber, 'indicator_' + 'rl'[s > 0], .012, .006))
        lamp_bar(frame(s * SH.side(-5.15, 1.02), 1.02), .16, .055, amber, 'indicator_' + 'rl'[s > 0], .016, .012)
    # --- nose
    nz = lambda z0, z1: wrap(-5.426, z0, z1)
    panel(nz(.29, .60), paint, off=.012, bev=.012, t=.03); fog = lambda s: lamp_round(frame(s * SH.nose(.88, .45), .45, .011), .045, lamp, 'headlight_' + 'rl'[s > 0])
    near(lambda: mirror(fog)); P = [(x, z) for x, z in rr(-.55, .335, .55, .425, .02)]; near(lambda: (panel([(SH.nose(x, z), z) for x, z in P], gap, t=0, off=.0135, bev=0), [bar(-.53, .53, z, .012, .012, black, o=.013) for z in (.355, .38, .405)])); licence(frame(0, .515, .012))
    HL = [ccw([(s * SH.nose(x, z), z) for x, z in soft([(.70, .655), (1.17, .69), (1.215, .885), (.78, .865)], .05)]) for s in (1, -1)]
    panel(nz(.606, 1.03), paint, holes=HL)
    for s, H in zip((1, -1), HL):
        n = 'headlight_' + 'rl'[s > 0]; trim(H, ((0, .001), (.003, -.02), (.012, -.055)), black); panel(inset(H, .004), gap, t=0, off=-.055, bev=0, livery=False)
        [lamp_round(frame(s * SH.nose(x, .775), .775, -.045), r, lamp, n) for x, r in ((.85, .062), (1.02, .058))]; near(lambda: [plate(frame(s * SH.nose(x, z), z, -.03), .062, .013, .010, lamp, n, .004) for x, z in ((.80, .688), (.88, .692), (.96, .698), (1.04, .706), (1.11, .714))]); lamp_bar(frame(s * SH.nose(1.145, .80), .80, -.045), .07, .13, amber, 'indicator_' + 'rl'[s > 0], .03, .012, 5)
        near(lambda: panel(inset(H, .002), clear, n, 0, -.001, 0, livery=False))
    near(lambda: [bar(-.53, .53, z, .016, .012, black) for z in (.74, .78, .82)]); near(lambda: (panel(wrap(-5.44, .36, 1.05), grey, 'cabin', 0, -.030, 0).data.flip_normals(), panel(wrap(5.70, 1.45, 2.80, True), liner, 'cabin', 0, -.030, 0, holes=[bk(rr(-.87, 1.67, .87, 2.39, .08))]).data.flip_normals())); seam(ccw([(SH.nose(x, z), z) for x, z in rr(-.60, .70, .60, .98, .03)]))
    WS = ccw(soft([(-SH.nose(1.18, 1.08), 1.08), (0, 1.055), (SH.nose(1.18, 1.08), 1.08), (SH.nose(1.145, 2.42), 2.42), (0, 2.43), (-SH.nose(1.145, 2.42), 2.42)], [.10, .6, .10, .08, .6, .08])); WS = dense(WS, .25)
    panel(nz(1.036, 2.862), gloss, holes=[WS], off=-.001, bev=.003); pane(WS, 'windshield')
    S = ccw([(SH.nose(x, z), z) for x, z in rr(-.92, 2.52, .92, 2.78, .03)]); panel(S, gap, 'sign_front', 0, lod(.0015, .010, .016), 0); trim(S, ((0, .0), (.002, .005), (.010, .005), (.012, .001)), black, 'sign_front'); dots('市區公車', frame(0, 2.65, lod(.003, .014)), .215, led, 'sign_front')
    if T.LOD == 2: panel(ccw([(SH.nose(x, z), z) for x, z in rect(-.42, 2.57, .42, 2.73)]), led, 'sign_front', 0, .022, 0)
    wiper(-.95, 1.09, -.62, 1.42, 1.0); wiper(-.02, 1.07, .38, 1.38, 1.0)
    for s in (1, -1):
        r0 = SH.at(s * SH.nose(1.10, 2.66), 2.66); mirror_arm([r0, r0 + Vector((s * .10, -.16, .02)), r0 + Vector((s * .20, -.22, -.08)), r0 + Vector((s * .20, -.22, -.30))], r0 + Vector((s * .20, -.22, -.44)), .22, .36, s, 'mirror_' + 'rl'[s > 0])
    # --- doors: glazed leaves that swing or slide outwards
    def door(n, y0, y1, flip):
        z0, z1 = .335, top - .002; P = sd(-1, rect(y0, z0, y1, z1)); H = sd(-1, rr(y0 + .055, z0 + .10, y1 - .055, z1 - .07, .06)); panel(P, gloss, n, holes=[H], off=.004, bev=.004); pane(H, n, -.004); y = y1 - .10 if flip else y0 + .10
        near(lambda: tube([SH.at(-SH.side(y, z), z, -o) for z, o in ((.80, .02), (.86, .07), (1.55, .07), (1.61, .02))], .014, pole, n, .03, 6)); fine(lambda: panel(sd(-1, rect(y1 - .012, z0 + .02, y1 + .012, z1 - .02)), rubber, n, .01, .010, .003)); PIV[n] = (-1.22, y0 if not flip else y1, z0)
    for k, y0, y1 in (('1', -5.415, -4.11), ('2', -.74, .74)):
        m = (y0 + y1) / 2; door(f'door_{k}a', y0 + .004, m - .004, 0); door(f'door_{k}b', m + .004, y1 - .004, 1); box((-1.10, m, .325), (.24, y1 - y0, .035), steel, bev=.004); near(lambda: box((-1.205, m, .345), (.03, y1 - y0 - .04, .012), pole, bev=0))
    sb = sd(-1, rr(-2.36, 2.20, -1.70, 2.40, .02)); panel(sb, gap, 'sign_side', 0, .006, 0); dots('市區公車', frame(-SH.side(-2.03, 2.30), 2.30, .008), .12, led, 'sign_side')
    # --- tail
    tz = lambda z0, z1: wrap(5.726, z0, z1, True)
    panel(tz(.29, .62), paint, off=.012, bev=.012, t=.03); GR = bk(rr(-.84, .72, .84, 1.36, .05)); RW = bk(rr(-.88, 1.66, .88, 2.40, .09)); panel(tz(.626, 2.862), paint, holes=[GR, RW]); trim(GR, ((0, .001), (.004, .008), (.02, .006), (.026, -.03)), black); panel(GR, gap, t=0, off=-.05, bev=0); pane(RW, 'glass')
    for i in range(lod(14, 8, 4)): z = .75 + .58 * i / (lod(14, 8, 4) - 1); bar(-.82, .82, z, .016, .02, black, tail=True, o=-.02)
    seam(bk(rr(-.93, .66, .93, 1.52, .04))); latch(SH.tail(0, 1.44), 1.44, .12, .04); sr = bk(rr(-.36, 2.50, .36, 2.70, .02)); panel(sr, gap, 'sign_rear', 0, .003, 0); dots('公車', frame(SH.tail(0, 2.60), 2.60, .005), .15, led, 'sign_rear')
    for s in (1, -1):
        n = 'taillight_' + 'rl'[s > 0]; m = lambda z, o=0: frame(SH.tail(s * 1.035, z), z, o); plate(m(1.12), .17, .74, .012, gloss, n, .04, 3)
        for z, mt, nn in ((1.38, amber, 'indicator_' + 'rl'[s > 0]), (1.21, tail, n), (1.04, tail, n), (.87, lamp, n)): lamp_round(m(z, .012), .060, mt, nn)
        lamp_bar(m(2.56), .15, .05, tail, n, .014, .01); near(lambda: lamp_bar(frame(SH.tail(s * .80, .45), .45, .012), .16, .05, tail, n, .008, .008))
    licence(frame(SH.tail(0, .46), .46, .012))
    # --- roof
    roof(2.86, .12, .16, paint); box((0, -1.4, 3.07), (1.75, 3.0, .24), white, 'roof', .09, taper=(.94, .97), seg=3); near(lambda: [[cyl((x, -1.4 + 0.62 * k, 3.195), .20, .012, 'z', gap, 'roof', 18, 0), [tube([(x + .19 * q, -1.4 + .62 * k - (.2 ** 2 - (.19 * q) ** 2) ** .5, 3.206), (x + .19 * q, -1.4 + .62 * k + (.2 ** 2 - (.19 * q) ** 2) ** .5, 3.206)], .005, black, 'roof', seg=4) for q in (-.6, -.2, .2, .6)][:lod(4, 0)]] for x in (-.42, .42) for k in (-1.5, -.5, .5, 1.5)]); [box((s * .872, -1.4, 3.05), (.012, 2.4, .09), gap, 'roof', 0) for s in (-1, 1)]
    for y in (1.2, 3.4): box((0, y, 3.02), (.72, .62, .05), white, 'roof', .02); 
    box((0, 4.9, 3.05), (1.5, .9, .13), black, 'roof', .05)
    # --- inside: passengers
    F = lambda x, y, z: mv((x, y, z)); M = [F(x, y, .37) for x in (.93, .48) for y in (-2.45, -1.65, -.85, -.05, .72)] + [F(x, y, .37) for x in (-.93, -.48) for y in (-1.45,)] + [F(x, y, .755) for x in (.93, .48, -.48, -.93) for y in (1.55, 2.35, 3.15, 3.95)] + [F(x, 4.85, .755) for x in (-.9, -.45, 0, .45, .9)]
    with many('seat', M): seat_pair()
    pp = [F(x, y, 0) for x, y in ((.24, -2.0), (.24, -.4), (-.24, .95), (-.62, -.80), (-.62, .80), (-.70, -4.05), (.24, 1.40))]
    if T.LOD < 2:
        with many('pole', pp): tube([(0, 0, .37), (0, 0, 2.80)], .017, pole, c, 0, 8)
        mirror(lambda s: tube([(s * .52, -3.9, 2.80), (s * .52, -3.8, 2.24), (s * .52, 4.5, 2.24), (s * .52, 4.6, 2.80)], .016, pole, c, .06, 8))
    if T.LOD == 0:
        with many('strap', [F(s * .52, y, 2.24) for s in (-1, 1) for y in np.arange(-3.3, 1.3, .46)]): box((0, 0, -.09), (.006, .024, .20), seat2, c, 0); tube([(0, -.012, -.18), (0, -.055, -.27), (0, .055, -.27), (0, .012, -.18)], .009, white, c, .02, 6, True, 2)
    # driver's place
    big_seat(F(.72, -4.72, .42), .50, arm=False); box((.72, -4.70, .39), (.95, 1.35, .06), floor, c, 0); loft([[(x, y, z) for y, z in ((-5.62, 1.04), (-5.36, 1.08), (-5.16, 1.02), (-5.14, .92), (-5.36, .80), (-5.42, .42))] for x in (.22, .32, .72, 1.12, 1.18)], grey, c, cap=True, angle=30); box((-.45, -5.55, .72), (1.35, .30, .66), grey, c, .04); near(lambda: (box((.72, -5.24, 1.09), (.40, .10, .10), grey, c, .03), box((.72, -5.183, 1.085), (.34, .004, .07), plain('Screen', (.02, .03, .04), .15), c, 0, rot('X', -20)), [box((.36 + i * .05, -5.20, 1.055), (.026, .03, .012), white if i % 2 else pole, c, .003) for i in range(3)]))
    wheel_hand((.72, -5.06, 1.10), 28); PIV['steering_wheel'] = (.72, -5.06, 1.10); near(lambda: (panel_wall((.24, -4.10), (1.18, -4.10), .37, 1.30, seat2, c), panel_wall((.24, -4.10), (1.18, -4.10), 1.32, 2.10, glass, 'glass'), box((.12, -4.72, .80), (.30, .34, .86), pole, c, .03), box((.12, -4.72, 1.28), (.22, .24, .12), grey, c, .03)))
    META['bus'] = dict(note='輪子放 wheels 寫的位置，右邊轉 180 度；改顏色改 Paint（上半）和 Accent（下半）；車門 door_1a…door_2b 往外開', wheels=[('service_wheel_large', 1.085, ZW, YF), ('service_wheel_dual', 1.085, ZW, YR)])
# ---------- coach ----------
def coach_seat():
    """reclining seat with wings, white head cloth and a net behind; floor point under its front edge"""
    c = 'cabin'; w = .45
    if T.LOD: box((0, .22, .40), (w, .44, .18), seat, c, 0); box((0, .54, .86), (w, .11, .88), seat, c, 0, rot('X', -13), (.86, .8)); return near(lambda: box((0, .59, 1.20), (.30, .135, .19), white, c, 0, rot('X', -13)))
    box((0, .22, .42), (w, .46, .14), seat, c, .040, rot('X', -4), seg=lod(2, 1)); R = rot('X', -13)
    S = [(0, .80, .055), (.10, .98, .062), (.35, 1, .058), (.62, .98, .055), (.74, .90, .060), (.86, .84, .058), (.92, .62, .04)]; k = lod(10, 6); B = mv((0, .47, .46)) @ R
    loft([[B @ Vector((math.copysign(abs(math.cos(a)) ** .45, math.cos(a)) * w / 2 * u, math.copysign(abs(math.sin(a)) ** .6, math.sin(a)) * t, z)) for a in [2 * math.pi * (i + .5) / k for i in range(k)]] for z, u, t in S[::lod(1, 2)]], seat, c, cap=True, closed=True, angle=60)
    loft([[B @ Vector((x, y, z)) for y, z in ((-.066, .66), (-.068, .84), (-.02, .935), (.03, .925), (.066, .78))] for x in (-.15, .15)], white, c, angle=60)
    near(lambda: [box((q * (w / 2 + .012), .24, .62), (.05, .34, .05), grey, c, .012, seg=1) for q in (1,)]); box((0, .25, .18), (.30, .30, .32), grey, c, 0)
def coach():
    """high-deck touring coach: raked one-piece nose, windows above a deep luggage deck, long drooping mirrors, one door"""
    global SH, LIVERY
    w = ramp((.3, 1.225), (.7, 1.25), (1.7, 1.25), (3.22, 1.165)); SH = Shell(w, ramp((.30, -6.02), (.62, -6.10), (1.0, -6.08), (1.5, -5.97), (2.1, -5.77), (2.7, -5.50), (3.05, -5.28), (3.22, -5.14)), ramp((.30, 6.02), (.62, 6.10), (1.6, 6.10), (2.3, 6.0), (3.22, 5.72)), ramp((.3, .36), (1.5, .42), (3.22, .50)), .30, .15, .06, lod([.46, .62, .8, 1.0, 1.25, 1.5, 1.7, 1.9, 2.1, 2.3, 2.5, 2.7, 2.88, 3.05], [.62, 1.0, 1.5, 2.1, 2.7, 3.05], [.62, 1.5, 2.6])); ZW, YF, YR, AR = .478, -3.30, 3.05, .575
    yc = lambda z: SH.yf(z) + SH.bow + SH.rf(z) + .04; yb = lambda z: SH.yr(z) - .40; a_ = lambda y: SH.side(y, 1.5); L = SH.ends(1.5)[-1]; A0, A1 = a_(-5.0), a_(6.0)
    # livery: a wave from the tail over the luggage doors down to the front wheel, with a thin echo above it
    def e1(a): t = min(1, max(0, (a - A0) / (A1 - A0))); return .20 + 1.30 * t ** 1.3 + 40 * max(0, t - .66) ** 2
    def e2(a): t = min(1, max(0, (a - A0) / (A1 - A0))); return e1(a) + .06 + .10 * t
    def e3(a): t = min(1, max(0, (a - A0) / (A1 - A0))); return e2(a) + .015 + .07 * t
    fold = lambda a: L - abs(a - TAIL) if a > TAIL / 2 else abs(a); g = lambda e, a: line(xs, e, fold(a), -1.); test = lambda a, z: z < g(e1, a) or T.LOD < 2 and g(e2, a) < z < g(e3, a); m = lod(30, 12, 6); xs = [A0 + (A1 + .3 - A0) * i / m for i in range(m + 1)]
    half = [((a, e(a)), (b, e(b))) for e in (e1, e2, e3)[:lod(3, 3, 1)] for a, b in zip(xs, xs[1:])]; LIVERY = (half + [((-a, p), (-b, q)) for (a, p), (b, q) in half] + [((TAIL + e * (L - a), p), (TAIL + e * (L - b), q)) for (a, p), (b, q) in half for e in (-1, 1)], test)
    chassis(.42, -5.5, 5.5, (YF, YR), .55, ZW, 1.2); box((0, 0, .335), (1.10, 11.0, .02), dark, bev=0); [box((s * .87, y, .335), (.62, l, .02), dark, bev=0) for s in (-1, 1) for y, l in ((-4.72, 1.5), (-.12, 4.9), (4.65, 1.9))]; [well(y, ZW, AR + .02, x0, 1.23, .34) for y, x0 in ((YF, .78), (YR, .56))]
    # --- sides
    sill, top = 1.72, 3.03
    def side(s, y0, y1, z0, z1, mat=None, ay=None, node='body', holes=(), **k):
        f0, f1 = [(y if callable(y) else (lambda z, y=y: y)) for y in (y0, y1)]; Z = levels(z0, z1); lo = [(f0(z0), z0)] + (arch(ay, ZW, AR, z0) if ay is not None else []) + [(f1(z0), z0)]
        return panel(sd(s, lo + [(f1(z), z) for z in Z[1:]] + [(f0(z), z) for z in reversed(Z[1:])]), mat or paint, node, holes=holes, **k)
    B = [-2.70, -1.32, .06, 1.44, 2.45]
    for s in (1, -1):
        n0 = yc if s > 0 else -4.335; side(s, n0, -2.705, .32, 1.335, ay=YF)
        for a, b in zip(B[:3], B[1:4]): side(s, a + .003, b - .003, .32, 1.335, bev=.007); latch(s * SH.side((a + b) / 2, .44), .44, .16, .05); near(lambda: box(tuple(SH.at(s * SH.side((a + b) / 2, 1.325), 1.325, .004)), (.012, b - a - .06, .016), black, bev=0))
        side(s, 1.443, 3.72, .32, 1.335, ay=YR); side(s, 3.726, 4.70, .32, 1.335); side(s, 4.706, yb, .32, 1.335); lip(s, YF, ZW, AR - .012, .33, w=.035); lip(s, YR, ZW, AR - .012, .33, w=.035)
        G = sd(s, rr(4.82, .58, 5.52, 1.18, .05)); trim(G, ((0, 0), (.004, .010), (.018, .010), (.022, 0)), black); panel(inset(G, .01), gap, t=0, off=.001, bev=0); [box(tuple(SH.at(s * SH.side(5.17, z), z, .004)), (.018, .70, .022), black, bev=0, r=rot('Y', s * 35)) for z in [.63 + .5 * i / lod(10, 6, 3) for i in range(lod(11, 7, 4))]]
        # belt between the luggage deck and the glass, lower edge of the glass steps down at the driver
        if s > 0: P = [(yc(1.34), 1.34), (yb(1.34), 1.34), (yb(1.5), 1.5), (yb(sill), sill), (-4.20, sill), (-4.42, 1.46), (yc(1.46), 1.46)]
        else: P = [(-4.335, 1.34), (yb(1.34), 1.34), (yb(1.5), 1.5), (yb(sill), sill), (-4.335, sill)]
        panel(sd(s, P), paint)
        Z = [sill + (top - sill) * i / 6 for i in range(7)]; tail_ = [(yb(z), z) for z in Z]
        if s > 0: P = [(yc(1.463), 1.463), (-4.42, 1.463), (-4.197, sill + .003)] + tail_ + [(yc(z), z) for z in reversed([1.6] + Z)]
        else: P = [(-4.335, sill + .003)] + tail_ + [(yc(top), top), (yc(2.9), 2.9), (yc(2.665), 2.665), (-4.335, 2.665)]
        ed = [-4.18 + 1.525 * i for i in range(7)]; H = [sd(s, rr(a + .03, sill + .05, b - .03, top - .06, .06)) for a, b in zip(ed[:-1], ed[1:])]; H[-1] = sd(s, soft([(ed[-2] + .03, sill + .05), (ed[-1] - .55, sill + .05), (ed[-1] - .03, sill + .62), (ed[-1] - .03, top - .06), (ed[-2] + .03, top - .06)], .06))
        if s > 0: H.append(sd(s, soft([(yc(1.55) + .10, 1.52), (-4.46, 1.52), (-4.28, 1.80), (-4.28, 2.56), (yc(2.56) + .12, 2.56), (yc(2.0) + .11, 2.0)], .06)))
        panel(sd(s, P), gloss, holes=[inset(h, -.0005) for h in H], off=-.001, bev=.003); [pane(h, seal=((0, -.002), (.001, .0015), (.010, .0015), (.017, -.008))) for h in H]
        side(s, yc, yb, top + .004, 3.22, bev=.004)
        for y in (-4.05 if s > 0 else -4.2, -2.0, .75, 2.2, 3.85, 5.3): near(lambda: lamp_bar(frame(s * SH.side(y, 1.285), 1.285), .085, .026, amber, 'indicator_' + 'rl'[s > 0], .012, .006))
        lamp_bar(frame(s * SH.side(-4.55 if s > 0 else -4.25, 1.18), 1.18), .15 if s > 0 else .09, .045, amber, 'indicator_' + 'rl'[s > 0], .016, .012)
    # --- door
    n = 'door_front'; Zd = [.34 + (2.655 - .34) * i / 9 for i in range(10)]; f = lambda z: yc(z) + .006; P = sd(-1, [(f(z), z) for z in reversed(Zd)] + [(-4.341, z) for z in Zd]); H = sd(-1, soft([(f(.62) + .09, .62), (-4.43, .62), (-4.43, 2.56), (f(2.56) + .10, 2.56), (f(2.0) + .09, 2.0), (f(1.4) + .09, 1.4)], .07)); panel(P, gloss, n, holes=[H], off=.003, bev=.005); pane(H, n, -.004); PIV[n] = (-1.23, f(.34), .34)
    near(lambda: (tube([SH.at(-SH.side(-4.48, z), z, -o) for z, o in ((1.0, .02), (1.06, .07), (1.75, .07), (1.81, .02))], .015, gun, n, .03, 6), latch(-SH.side(-4.385, 1.25), 1.25, .06, .12, n)))
    # --- nose
    nz = lambda z0, z1: wrap(lambda z: yc(z) - .005, z0, z1, step=.3)
    HL = [ccw([(s * SH.nose(x, z), z) for x, z in soft([(.62, .76), (1.02, .80), (1.19, 1.12), (1.20, 1.24), (1.10, 1.20), (.90, .965), (.62, .90)], [.03, .08, .04, .02, .05, .10, .03])]) for s in (1, -1)]
    lw = [ccw([(SH.nose(x, z), z) for x, z in soft([(-.62, .40), (.62, .40), (.74, .56), (-.74, .56)], .04)])]
    panel(nz(.32, .66), paint, off=.010, bev=.010, t=.03, holes=lw); trim(lw[0], ((0, .009), (.004, .0), (.012, -.03)), black); panel(lw[0], gap, t=0, off=-.03, bev=0); near(lambda: [bar(-.66, .66, z, .014, .015, black, o=-.012) for z in (.44, .48, .52)]); licence(frame(0, .478, .012))
    panel(nz(.666, 1.36), paint, holes=HL)
    for s, H in zip((1, -1), HL):
        n = 'headlight_' + 'rl'[s > 0]; trim(H, ((0, .001), (.003, -.02), (.012, -.05)), black); panel(inset(H, .004), gap, t=0, off=-.05, bev=0, livery=False); X = lambda x, z, o: frame(s * SH.nose(x, z), z, o)
        [lamp_round(X(x, z, -.042), r, lamp, n) for x, z, r in ((.70, .83, .046), (.83, .845, .050), (.965, .885, .050))]; q = [(.66, .885), (.80, .905), (.91, .945), (1.00, 1.03), (1.09, 1.135), (1.165, 1.20)]; Q = [SH.at(s * SH.nose(x, z), z, -.022) for x, z in q]; near(lambda: tube(Q, .010, lamp, n, .05, 6)); lamp_bar(X(1.105, 1.03, -.035), .045, .16, amber, 'indicator_' + 'rl'[s > 0], .02, .01, 3)
        near(lambda: (panel(inset(H, .002), clear, n, 0, -.001, 0, livery=False), lamp_round(frame(s * SH.nose(.93, .48), .48, .011), .040, lamp, n)))
    near(lambda: [bar(-.5 + i * .06, .5 - i * .06, z, .020, .012, chrome, arc_=.02) for i, z in enumerate((1.02, .95, .88))])
    WS = dense(ccw([(SH.nose(x, z), z) for x, z in soft([(-1.10, 1.44), (0, 1.40), (1.10, 1.44), (1.10, 2.0), (1.05, 2.74), (0, 2.77), (-1.05, 2.74), (-1.10, 2.0)], [.12, .8, .12, 0, .10, .8, .10, 0])]), .25); panel(nz(1.366, 3.222), gloss, holes=[WS], off=-.001, bev=.003); pane(WS, 'windshield')
    S = ccw([(SH.nose(x, z), z) for x, z in rr(-.60, 2.86, .60, 3.03, .02)]); panel(S, gap, 'sign_front', 0, lod(.0015, .010, .016), 0); dots('遊覽車', frame(0, 2.945, lod(.003, .014)), .14, led, 'sign_front'); wiper(-1.0, 1.42, -.60, 1.80, 1.15); wiper(.05, 1.38, .45, 1.78, 1.15)
    for s in (1, -1):
        r0 = SH.at(s * SH.nose(.98, 3.0), 3.0); c0 = Vector((s * 1.30, -6.02, 2.13)); mirror_arm([r0, r0 + Vector((s * .10, -.28, .05)), Vector((s * 1.27, -5.98, 2.82)), c0 + Vector((0, 0, .20))], c0, .20, .46, s, 'mirror_' + 'rl'[s > 0], .10, gloss)
    # --- tail
    tz = lambda z0, z1: wrap(lambda z: yb(z) + .006, z0, z1, True, .3); GR = bk(soft([(-.80, .74), (.80, .74), (.86, 1.42), (-.86, 1.42)], .06)); RW = bk(soft([(-.90, 2.22), (.90, 2.22), (.84, 2.90), (-.84, 2.90)], .10)); panel(tz(.32, .62), paint, off=.010, bev=.010, t=.03); panel(tz(.626, 3.22), paint, holes=[GR, RW]); trim(GR, ((0, .001), (.004, .008), (.02, .006), (.026, -.03)), black); panel(GR, gap, t=0, off=-.05, bev=0); pane(RW, 'glass')
    k = lod(16, 9, 4); [bar(-.82, .82, z, .016, .02, black, tail=True, o=-.02) for z in [.77 + .62 * i / (k - 1) for i in range(k)]]; seam(bk(rr(-.93, .67, .93, 1.98, .05))); latch(SH.tail(0, 1.86), 1.86, .14, .045); near(lambda: bar(-.70, .70, 1.63, .06, .014, chrome, tail=True))
    for s in (1, -1):
        n = 'taillight_' + 'rl'[s > 0]; H = bk([(s * x, z) for x, z in soft([(.99, .86), (1.15, .92), (1.17, 1.40), (1.12, 1.86), (1.02, 1.78), (.99, 1.40)], .04)]); trim(H, ((0, .000), (.003, .012), (.010, .012), (.014, .002)), gloss, n); panel(inset(H, .008), gap, n, 0, .001, 0)
        for z, h, mt, nn in ((1.70, .13, amber, 'indicator_' + 'rl'[s > 0]), (1.52, .19, tail, n), (1.31, .19, tail, n), (1.13, .12, lamp, n), (.99, .12, tail, n)): lamp_bar(frame(SH.tail(s * (1.075 if z < 1.6 else 1.07), z), z, .002), .115 if z < 1.65 else .095, h, mt, nn, .020, .018, 4)
        lamp_bar(frame(SH.tail(s * .85, 3.02), 3.02), .16, .045, tail, n, .014, .01)
    licence(frame(SH.tail(0, .46), .46, .012))
    # --- roof: air conditioning in a long fairing
    roof(3.22, .16, .24, paint); box((0, .7, 3.43), (1.55, 3.6, .17), white, 'roof', .07, taper=(.90, .94), seg=3); near(lambda: [cyl((x, .7 + .8 * k, 3.518), .24, .012, 'z', gap, 'roof', 18, 0) for x in (-.36, .36) for k in (-1.5, -.5, .5, 1.5)]); near(lambda: [tube([(x + .22 * q, .7 + .8 * k - (.24 ** 2 - (.22 * q) ** 2) ** .5, 3.53), (x + .22 * q, .7 + .8 * k + (.24 ** 2 - (.22 * q) ** 2) ** .5, 3.53)], .005, black, 'roof', seg=4) for x in (-.36, .36) for k in (-1.5, -.5, .5, 1.5) for q in (-.6, -.2, .2, .6)] if T.LOD == 0 else None)
    for y in (-2.9, 4.0): box((0, y, 3.42), (.80, .80, .07), white, 'roof', .025)
    # --- inside
    c = 'cabin'; zf = 1.30; box((0, .75, zf - .02), (2.38, 9.9, .04), floor, c, 0); box((0, -4.9, .98), (2.30, 1.5, .04), floor, c, 0); box((0, .25, 3.16), (2.2, 9.9, .03), liner, c, 0); near(lambda: mirror(lambda s: box((s * .90, .6, 2.93), (.46, 9.4, .20), liner, c, .06)))
    for s in (-1, 1): facing(add(mesh([(s * 1.20, -4.2, zf), (s * 1.20, 5.6, zf), (s * 1.20, 5.6, sill + .02), (s * 1.20, -4.2, sill + .02)], [(0, 1, 2, 3)]), liner, c, smooth=False), X3 * -s)
    facing(add(mesh([(-1.1, 5.55, zf), (1.1, 5.55, zf), (1.1, 5.55, 2.2), (-1.1, 5.55, 2.2)], [(0, 1, 2, 3)]), liner, c, smooth=False), -Y3)
    F = lambda x, y, z: mv((x, y, z))
    with many('seat', [F(x, -3.75 + .84 * i, zf) for x in (.93, .46, -.46, -.93) for i in range(10) if not (x < 0 and i == 0)] + [F(x, 4.70, zf) for x in (-.92, -.46, 0, .46, .92)]): coach_seat()
    if T.LOD < 2:
        def curtain():
            k = lod(14, 6); loft([[(.018 * math.sin(i * 2.1) * (.6 + .4 * v), (i / k - .5) * (.26 - .10 * math.exp(-((v - .42) / .16) ** 2)), v * 1.18) for i in range(k + 1)] for v in (0, .2, .34, .42, .5, .65, 1)[::lod(1, 2)]], curt, c, angle=70)
        curt = kit.surface('curtain', (.30, .035, .035), .9, 0., vary=.25)
        with many('curtain', [F(s * x_, y, sill + .06) @ rot('Y', -s * 3.2) for s, x_ in ((1, 1.185), (-1, 1.185)) for y in ed[1:6]]): curtain()
    # driver
    big_seat(F(.66, -4.62, 1.0), .52); box((-.35, -4.55, 1.12), (.9, .06, .36), grey, c, .02); loft([[(x, y, z) for y, z in ((-5.86 + .10 * abs(x), 1.42), (-5.35, 1.50), (-5.12, 1.46), (-5.10, 1.36), (-5.30, 1.24), (-5.36, 1.0))] for x in (-1.05, .20, .30, .66, 1.02, 1.12)], grey, c, cap=True, angle=30); near(lambda: (box((.66, -5.18, 1.53), (.44, .10, .12), grey, c, .035), box((.66, -5.124, 1.52), (.36, .004, .08), plain('Screen', (.02, .03, .04), .15), c, 0, rot('X', -15)), big_seat(F(-.55, -4.45, 1.0), .44)))
    wheel_hand((.66, -5.00, 1.60), 32, .23); PIV['steering_wheel'] = (.66, -5.00, 1.60); [box((-.95, -4.95 + .28 * i, .50 + .17 * i), (.50, .28, .04), floor, c, 0) for i in range(3)]
    META['coach'] = dict(note='輪子放 wheels 寫的位置，右邊轉 180 度；改顏色改 Paint 和 Accent（波浪）；車門 door_front', wheels=[('service_wheel_large', 1.085, ZW, YF), ('service_wheel_dual', 1.085, ZW, YR)])
# ---------- ambulance ----------
def beacon(M, w, h, d, mat, node, cells=4):
    """one coloured half of a light bar on frame M (x along the bar, -y the way it shines): lamp cells inside a clear coloured cover"""
    if T.LOD == 2: return box((0, 0, 0), (w, d, h), mat, node, 0).data.transform(M)
    q = lod(5, 2); S = []
    for i in range(9 if T.LOD == 0 else 5):
        u = -1 + 2 * i / (8 if T.LOD == 0 else 4); k = (1 - max(0, abs(u) - .82) / .18 * .22); S.append([M @ Vector((u * w / 2, y * d / 2 * k, z * h / 2 * k)) for y, z in rr(-1, -1, 1, 1, .5, q)])
    loft(S, mat, node, cap=True, closed=True, angle=35)
    fine(lambda: [[lamp_bar(M @ mv((-w / 2 + w * (i + .5) / cells, f * (d / 2 - .002), 0)) @ (rot('Z', 180) if f > 0 else Matrix()), w / cells * .78, h * .52, mat, node, .008, .008, 3)] for i in range(cells) for f in (-1, 1)])
def lightbar(z, y, w, cols, h=.105, d=.26, node='beacon'):
    """roof bar: aluminium foot, dark tray, coloured halves as nodes <node>_l and <node>_r, a siren between them"""
    box((0, y, z + .035), (w, d * .92, .03), black, 'roof', .010); near(lambda: mirror(lambda s: box((s * w * .36, y, z + .008), (.07, d * .7, .05), gun, 'roof', .008))); m = .30 if w > 1.2 else .20
    for s, c in zip((1, -1), cols): L = (w - m) / 2 - .01; beacon(mv((s * (m / 2 + L / 2 + .003), y, z + .053 + h / 2)), L, h, d, c, node + ('_l' if s > 0 else '_r'), max(3, round(L / .13))); PIV[node + ('_l' if s > 0 else '_r')] = (s * (m / 2 + L / 2), y, z + .053 + h / 2)
    box((0, y, z + .05 + h / 2), (m - .01, d * .90, h), black, 'roof', .015); near(lambda: [box((0, y - d * .45 - .003, z + .065 + .016 * i), (m * .8, .008, .006), gun, 'roof', 0) for i in range(5)])
def handle(a, z, node, flip=1, w=.17, mat=None):
    """pull handle: sunk cup and a bar over it"""
    M = frame(a, z); near(lambda: disc(M @ Matrix.Diagonal((1.35, 1, 1, 1)), [(.0015, .040), (.002, .034), (.0012, .001)], gap, node, 14)); tube([M @ Vector((x, -o, 0)) for x, o in ((-w / 2, .001), (-w / 2 + .012, .026), (0, .033), (w / 2 - .012, .026), (w / 2, .001))], .0115, mat or black, node, .02, 8, n=3)
def van_dash(y, z, w, x0=.42, back=.42):
    c = 'cabin'; loft([[(x, y + a, z + b + .05 * math.exp(-((x - x0) / .20) ** 4) * k) for a, b, k in ((-back, .02, 0), (-.16, .02, 1), (-.02, -.02, 1), (.0, -.12, 0), (-.06, -.32, 0), (-.18, -.42, 0))] for x in np.linspace(-w, w, lod(15, 9, 3))], grey, c, angle=40)
    near(lambda: (box((0, y + .012, z - .13), (.24, .02, .17), black, c, .01), box((0, y + .0235, z - .10), (.20, .003, .09), plain('Screen', (.02, .03, .04), .15), c, 0), [disc(mv((x, y + .022, z - .19)) @ rot('Z', 180), [(0, .016), (.014, .014), (.015, .001)], silver, c, 12) for x in (-.07, 0, .07)], [box((x, y + .004, z - .06), (.15, .012, .05), black, c, .006) for x in (-w + .12, w - .12)], box((x0, y - .06, z + .035), (.24, .06, .05), plain('Screen', (.02, .03, .04), .15), c, .01)))
def ambulance():
    """high-roof van with a short nose: red band and letters, sliding door on the kerb side, two tail doors, stretcher inside. No protected emblem anywhere"""
    global SH, LIVERY
    w = ramp((.28, .955), (.60, 1.0), (1.18, 1.0), (1.98, .925), (2.42, .870)); SH = Shell(w, ramp((.28, -2.66), (.52, -2.76), (.80, -2.74), (.92, -2.66), (1.0, -2.52), (1.10, -2.26), (1.21, -1.93), (1.985, -1.24), (2.20, -1.02), (2.42, -.72)), ramp((.28, 2.60), (.55, 2.70), (1.2, 2.70), (2.42, 2.58)), ramp((.28, .30), (.9, .34), (1.21, .30), (2.0, .24), (2.42, .30)), .12, .13, .03, lod([.52, .66, .8, .86, .92, .96, 1.0, 1.05, 1.10, 1.155, 1.21, 1.4, 1.6, 1.8, 1.985, 2.2], [.52, .8, .92, 1.0, 1.10, 1.21, 1.6, 1.985, 2.2], [.8, 1.0, 1.21, 1.985]))
    ZW, YF, YR, AR = .335, -1.75, 1.55, .405; yc = lambda z: SH.yf(z) + SH.bow + SH.rf(z) + .02; yb = lambda z: SH.yr(z) - .165
    L = SH.ends(1.1)[-1]; f_ = lambda a: L - abs(a - TAIL) if a > TAIL / 2 else abs(a); aw = SH.side(-1.28, 1.05)
    LIVERY = ([((-2 * L, z), (2 * TAIL, z)) for z in (.98, 1.115, 1.14, 1.165)], lambda a, z: f_(a) > aw - .02 and (.98 < z < 1.115 or 1.14 < z < 1.165))
    chassis(.36, -2.3, 2.5, (YF, YR), .30, ZW, .90, .09); box((0, .1, .345), (1.18, 4.7, .02), dark, bev=0); [box((s * .77, y, .345), (.36, l, .02), dark, bev=0) for s in (-1, 1) for y, l in ((-.10, 2.4), (2.22, .5))]; [well(y, ZW, AR + .015, .62, .985, .34) for y in (YF, YR)]
    def poly(s, y0, y1, z0, z1, ay=None):
        f0, f1 = [(y if callable(y) else (lambda z, y=y: y)) for y in (y0, y1)]; Z = levels(z0, z1)
        return sd(s, [(f0(z0), z0)] + (arch(ay, ZW, AR, z0) if ay is not None else []) + [(f1(z0), z0)] + [(f1(z), z) for z in Z[1:]] + [(f0(z), z) for z in reversed(Z[1:])])
    # --- nose: plastic bumper, lamps, short bonnet
    nz = lambda y, z0, z1: wrap(y, z0, z1, step=.25); lw = ccw([(SH.nose(x, z), z) for x, z in rr(-.50, .36, .50, .52, .03)]); panel(nz(-2.162, .285, .60), black, off=.012, bev=.012, t=.03, holes=[lw]); panel(lw, gap, t=0, off=-.02, bev=0); near(lambda: [bar(-.49, .49, z, .014, .015, black, o=-.010) for z in (.40, .44, .48)]); licence(frame(0, .505, .014), .32, .15)
    HL = [ccw([(s * SH.nose(x, z), z) for x, z in soft([(.56, .665), (.93, .69), (.975, .90), (.90, .935), (.62, .80)], [.03, .04, .03, .04, .06])]) for s in (1, -1)]; GR = ccw([(SH.nose(x, z), z) for x, z in soft([(-.48, .655), (.48, .655), (.55, .80), (-.55, .80)], .03)])
    panel(nz(-2.162, .606, .945), paint, holes=HL + [GR]); trim(GR, ((0, .0), (.004, .012), (.016, .012), (.022, -.03)), chrome); panel(GR, gap, t=0, off=-.03, bev=0); near(lambda: [bar(-.50 - q, .50 + q, z, .018, .020, black, o=-.016) for z, q in ((.685, .0), (.725, .02), (.765, .035))])
    for s, H in zip((1, -1), HL):
        n = 'headlight_' + 'rl'[s > 0]; X = lambda x, z, o: frame(s * SH.nose(x, z), z, o); trim(H, ((0, .001), (.003, -.02), (.012, -.05)), black); panel(inset(H, .004), gap, t=0, off=-.05, bev=0, livery=False)
        lamp_round(X(.70, .745, -.042), .050, lamp, n); lamp_round(X(.83, .785, -.042), .052, lamp, n); lamp_bar(X(.925, .80, -.036), .045, .13, amber, 'indicator_' + 'rl'[s > 0], .02, .01, 3)
        near(lambda: (panel(inset(H, .002), clear, n, 0, -.001, 0, livery=False), lamp_round(frame(s * SH.nose(.72, .43), .43, .012), .040, lamp, n)))
        panel(poly(s, -2.158, -1.285, .40, .945, YF), paint); lip(s, YF, ZW, AR - .01, .41, w=.03, h=.010); lamp_bar(frame(s * SH.side(-1.40, .84), .84), .06, .024, amber, 'indicator_' + 'rl'[s > 0], .010, .006)
        panel(poly(s, -1.28, YR - AR - .03, .30, .395), black, off=-.006); panel(poly(s, YR + AR + .03, yb, .30, .445), black, off=-.006)
    panel(nz(-1.285, .951, 1.210), paint, more=()); bl = [(SH.nose(x, z), z) for x, z in dense([(-.62, .975), (.62, .975), (.74, 1.195), (-.74, 1.195)], .2)]; seam(ccw(bl)); near(lambda: mirror(lambda s: box(tuple(SH.at(s * SH.nose(.30, 1.17), 1.17, .001)), (.24, .06, .010), black, bev=.003, r=rot('X', 18))))
    # --- windscreen and its frame, quarter panels
    WS = dense(ccw([(SH.nose(x, z), z) for x, z in soft([(-.90, 1.262), (0, 1.245), (.90, 1.262), (.80, 1.925), (0, 1.945), (-.80, 1.925)], [.06, .5, .06, .08, .5, .08])]), .2); panel(nz(yc, 1.216, 1.982), paint, holes=[WS], bev=.004); pane(WS, 'windshield'); wiper(-.62, 1.235, -.28, 1.45, .60); wiper(.10, 1.23, .42, 1.45, .60)
    zq = 1.216
    while yc(zq) < -1.29: zq += .01
    for s in (1, -1): Z = [1.216 + (zq - 1.216) * i / 4 for i in range(5)]; panel(sd(s, [(yc(z) + .006, z) for z in reversed(Z[:-1])] + [(-1.285, 1.216), (-1.285, zq - .02)]), black, bev=.003)
    # --- high roof
    panel(nz(yc, 1.989, 2.42), paint); [panel(poly(s, lambda z: yc(z) + .006, yb, 1.989, 2.42), paint) for s in (1, -1)]; roof(2.42, .13, .20, paint)
    # --- front doors
    df = lambda z: max(-1.279, yc(z) + .008)
    for s in (1, -1):
        n = 'door_f' + 'rl'[s > 0]; Z = [.40 + (1.982 - .40) * i / 14 for i in range(15)]; H = sd(s, soft([(df(1.27) + .07, 1.27), (-.375, 1.27), (-.375, 1.90), (df(1.90) + .075, 1.90), (df(1.55) + .075, 1.55)], [.04, .05, .06, .08, .1])); panel(sd(s, [(-.315, .40)] + [(-.315, 1.982)] + [(df(z), z) for z in reversed(Z)]), paint, n, holes=[H]); pane(H, n); handle(s * SH.side(-.44, 1.075), 1.075, n); PIV[n] = (s * .985, -1.279, .40)
        near(lambda: (panel(poly(s, -1.24, -.36, .50, 1.20), liner, n, .015, -.05, .004, livery=False, rows=()), box(tuple(SH.at(s * SH.side(-.80, 1.0), 1.0, -.075)), (.05, .42, .05), grey, n, .015))); near(lambda: panel(poly(s, -1.20, -.34, .50, .58), black, n, .012, .010, .004))
        r0 = SH.at(s * SH.side(-1.12, 1.30), 1.30); mirror_arm([r0, r0 + Vector((s * .09, -.02, .02)), r0 + Vector((s * .15, -.03, .10))], r0 + Vector((s * .20, -.04, .20)), .20, .30, s, n, .10)
    # --- side walls and the sliding door
    def wall(s, y0, y1, win, node='body', ay=None, z0=.40):
        H = [sd(s, rr(a, 1.27, b, 1.90, .06)) for a, b in win]; P = poly(s, y0, y1, z0, 1.982, ay); panel(P, paint, node, holes=H); [(trim(h, RUB, rubber, node) if T.LOD < 2 else None, panel(inset(h, .017), frost, node, 0, -.006, 0, livery=False)) for h in H]
    frost = plain('Glass_frosted', (.80, .84, .85), .45, 0., .78)
    wall(1, -.309, .76, [(-.16, .62)]); wall(1, .766, yb, [(.92, 2.38)], ay=YR); wall(-1, .766, yb, [(.92, 2.38)], ay=YR); wall(-1, -.309, .76, [(-.16, .62)], 'door_slide'); PIV['door_slide'] = (-1.0, .22, .40); handle(-SH.side(-.20, 1.075), 1.075, 'door_slide'); [lip(s, YR, ZW, AR - .01, .41, w=.03, h=.010) for s in (1, -1)]
    near(lambda: (box(tuple(SH.at(-SH.side(1.55, 1.225), 1.225, .002)), (.014, 1.55, .022), black, bev=.003), seam(sd(1, rr(1.02, .86, 1.20, .97, .02)))))
    for s in (1, -1): near(lambda: [lamp_bar(frame(s * SH.side(y, 2.20), 2.20), .22, .075, red, f'beacon_side_{"rl"[s > 0]}', .022, .012, 5) for y in (-.35, 2.05)]); lamp_bar(frame(s * SH.side(.9, 2.20), 2.20), .16, .06, lamp, 'worklight', .018, .012, 4)
    # --- tail doors
    tz = lambda z0, z1: wrap(lambda z: yb(z) + .006, z0, z1, True, .25); D = rect(-.80, .452, .80, 2.12); panel(tz(.448, 2.42), paint, holes=[ccw([(SH.tail(x, z), z) for x, z in dense(D, .2)])], bev=.004)
    for s in (1, -1):
        n = 'door_r' + 'rl'[s > 0]; x = lambda q: s * q; P = bk([(x(.004), .456), (x(.796), .456), (x(.796), 2.116), (x(.004), 2.116)], .2); H = bk(soft([(x(.07), 1.27), (x(.70), 1.27), (x(.68), 1.90), (x(.07), 1.90)], .05)); panel(P, paint, n, holes=[H]); trim(H, RUB, rubber, n) if T.LOD < 2 else None; panel(inset(H, .017), frost, n, 0, -.006, 0); PIV[n] = (s * .80, SH.yr(.5), .456); near(lambda: [cyl(tuple(SH.at(SH.tail(s * .81, z), z, .012)), .014, .10, 'z', gun, n, 10) for z in (.60, 1.18, 1.98)])
        n = 'taillight_' + 'rl'[s > 0]; m = lambda z: frame(SH.tail(s * .905, z), z, .001); [lamp_bar(m(z), .12, h, mt, nn, .028, .016, 4) for z, h, mt, nn in ((1.05, .13, amber, 'indicator_' + 'rl'[s > 0]), (.88, .18, tail, n), (.72, .11, lamp, n))]
        lamp_bar(frame(SH.tail(s * .62, 2.27), 2.27), .24, .085, red, 'beacon_rear_' + 'rl'[s > 0], .026, .014, 5)
    handle(SH.tail(-.10, 1.075), 1.075, 'door_rr', w=.14)
    panel(tz(.285, .442), black, off=.03, bev=.012, t=.05); box((0, SH.yr(.43) + .05, .435), (1.30, .16, .02), gun, bev=.004); near(lambda: [box((0, SH.yr(.43) + .01 + .025 * i, .449), (1.24, .008, .006), rubber, bev=0) for i in range(5)]); licence(frame(SH.tail(0, .365), .365, .031), .32, .13)
    # --- lining, so that nobody inside sees the back of the sheet
    def line_(P, node, holes=()): near(lambda: panel(P, liner, node, 0, -.024, 0, livery=False, holes=holes).data.flip_normals())
    W_ = lambda s, a, b: [sd(s, rr(a - .02, 1.25, b + .02, 1.92, .06))]; line_(poly(1, -.20, .75, .45, 1.975), 'cabin', W_(1, -.16, .62)); line_(poly(-1, -.29, .75, .42, 1.975), 'door_slide', W_(-1, -.16, .62)); [line_(poly(s, .77, lambda z: yb(z) - .01, .75, 1.975), 'cabin', W_(s, .92, 2.38)) for s in (1, -1)]
    [line_(bk([(s * .02, .48), (s * .78, .48), (s * .78, 2.10), (s * .02, 2.10)], .2), 'door_r' + 'rl'[s > 0], [bk(rr(s * .05, 1.25, s * .72, 1.92, .04))]) for s in (1, -1)]; line_(fr(rect(-.70, 2.0, .70, 2.36)), 'cabin'); line_(bk(rect(-.72, 2.13, .72, 2.36)), 'cabin')
    # --- letters
    sk = lambda a0, z0, o=.0025: (lambda x, z, t: SH.at(a0 + x, z0 + z, o))
    onside('救護車', 1, .22, .80, .20, scarlet); onside('救護車', -1, .22, .80, .20, scarlet, on='door_slide')
    letters('救護車', frame(0, 2.155), .17, scarlet, bend=lambda x, z, t: SH.at(-SH.nose(x, 2.155 + z) , 2.155 + z, .0025)); letters('救護車', frame(TAIL, 2.27), .15, scarlet, bend=sk(TAIL, 2.27))
    # --- light bar, vent
    lightbar(2.545, -.35, 1.42, (red, red)); lathe([(0, .16), (.05, .16), (.075, .13), (.08, .001)], (0, 1.2, 2.565), 'z', white, 'roof', 22); cyl((.55, .55, 2.66), .006, .24, 'z', black, 'roof', 6)
    # --- cab
    c = 'cabin'; F = lambda x, y, z: mv((x, y, z)); box((0, -.80, .43), (1.86, 1.0, .03), floor, c, 0); van_dash(-1.40, 1.18, .90, .42, .50); big_seat(F(.42, -.66, .40), .48, h=.66); big_seat(F(-.42, -.66, .40), .48, h=.66); wheel_hand((.42, -1.16, 1.13), 52, .195, col=.30); PIV['steering_wheel'] = (.42, -1.16, 1.13)
    # --- patient room: bulkhead, lockers, bench, stretcher
    box((0, -.22, .80), (1.84, .03, .74), white, c, 0); mirror(lambda s: box((s * .62, -.22, 1.62), (.60, .03, .92), white, c, 0)); box((0, -.22, 2.05), (.70, .03, .10), white, c, 0); box((0, 1.2, .42), (1.84, 2.8, .03), floor, c, 0); box((0, 1.2, 2.36), (1.60, 2.7, .02), liner, c, 0)
    near(lambda: mirror(lambda s: box((s * .22, 1.2, 2.335), (.10, 2.2, .025), plain('Cabin_light', (.9, .92, .95), .4, 0., 1., .6), 'cabin_light', .008)))
    box((.76, .53, .78), (.34, 1.10, .70), white, c, .012); box((.76, 1.80, .97), (.34, 1.42, .32), white, c, .012); box((.70, 1.25, 2.13), (.24, 2.5, .30), white, c, .012)
    near(lambda: [(plate(mv((.588, .24 + .50 * i, .97)) @ rot('Z', -90), .46, .26, .006, liner, c, .02), plate(mv((.579, .24 + .50 * i, 2.12)) @ rot('Z', -90), .46, .26, .006, liner, c, .02), plate(mv((.581, .24 + .50 * i, 1.05)) @ rot('Z', -90), .12, .022, .012, gun, c, .006)) for i in range(5)])
    [box((-.72, y, z), (.42, l, h), white, c, .012) for y, l, z, h in ((.80, .60, .62, .40), (1.75, 1.30, .795, .05))]; box((-.72, 1.45, .855), (.44, 1.88, .08), seat, c, .025); box((-.90, 1.45, 1.13), (.06, 1.8, .22), seat, c, .02); near(lambda: (cyl((.72, -.06, 1.42), .065, .52, 'z', plain('Oxygen', (.05, .28, .10), .35), c, 14, .03), cyl((.72, -.06, 1.72), .025, .08, 'z', gun, c, 8)))
    n = 'stretcher'; PIV[n] = (-.08, 1.25, .435); mat_ = kit.surface('blanket', (.62, .20, .03), .9, 0., weave=.00025, vary=.2)
    box((-.08, 1.42, .90), (.52, 1.50, .09), mat_, n, .035); box((-.08, .50, .965), (.52, .55, .09), mat_, n, .035, rot('X', 20)); box((-.08, .40, 1.055), (.40, .28, .08), white, n, .03, rot('X', 20)); tube([(-.36, .30, .845), (.20, .30, .845), (.20, 2.24, .845), (-.36, 2.24, .845)], .016, gun, n, .06, 8, True)
    near(lambda: ([tube([(-.08 + q * .24, .45, .845), (-.08 + q * .20, 2.05, .52)], .013, gun, n, seg=6) for q in (-1, 1)], [tube([(-.08 + q * .24, 2.05, .845), (-.08 + q * .20, .45, .52)], .013, gun, n, seg=6) for q in (-1, 1)], [cyl((-.08 + q * .22, y, .495), .055, .03, 'x', rubber, n, 12) for q in (-1, 1) for y in (.45, 2.05)], [box((-.08, y, .95), (.535, .05, .012), black, n, 0) for y in (1.05, 1.7)]))
    META['ambulance'] = dict(note='輪子放 wheels 寫的位置，右邊轉 180 度；警示燈 beacon_l／beacon_r／beacon_side_*／beacon_rear_* 各自可閃；door_slide 往後滑；stretcher 可拿掉；字在 marking', wheels=[('service_wheel_small', .865, ZW, YF), ('service_wheel_small', .865, ZW, YR)])
# ---------- patrol car ----------
def police():
    """four-door patrol saloon: light bar, push bar, blue and red bands, screen behind the front seats. No unit name, no badge"""
    global SH, LIVERY
    ZR = [.32, .44, .54, .60, .66, .70, .735, .765, .79, .815, .84, .865, .89, .915, .94, .965, .985, 1.0, 1.02, 1.04, 1.06, 1.12, 1.2, 1.28, 1.34, 1.37]
    w = smooth((.18, .85), (.45, .905), (.68, .912), (.90, .895), (1.0, .865), (1.2, .795), (1.40, .690)); SH = Shell(w, smooth((.18, -2.24), (.40, -2.36), (.58, -2.37), (.70, -2.30), (.77, -2.12), (.86, -1.72), (.93, -1.36), (.975, -1.19), (1.2, -.82), (1.36, -.52), (1.40, -.38)), smooth((.18, 2.26), (.45, 2.37), (.80, 2.36), (.93, 2.31), (.985, 2.16), (1.03, 1.80), (1.06, 1.66), (1.2, 1.42), (1.36, 1.12), (1.40, .98)), smooth((.18, .44), (.60, .42), (.80, .34), (.98, .22), (1.40, .22)), smooth((.18, .34), (.85, .28), (1.05, .18), (1.40, .18)), .10, .07, lod(ZR, [.44, .60, .70, .765, .84, .915, .965, 1.0, 1.04, 1.12, 1.28, 1.36], [.60, .77, .86, .975, 1.04, 1.36]))
    ZW, YF, YR, AR = .335, -1.40, 1.40, .385; yc = lambda z: SH.yf(z) + SH.bow + SH.rf(z) + .02; yt = lambda z: SH.yr(z) - SH.bowr - SH.rr(z) - .02; ar = lambda z: math.sqrt(max(0, AR ** 2 - (z - ZW) ** 2)); L = SH.ends(.7)[-1]
    A0 = SH.side(-1.785, .70); fold = lambda a: L - abs(a - TAIL) if a > TAIL / 2 else abs(a); LIVERY = ([((-2 * L, z), (2 * TAIL, z)) for z in (.55, .70, .715, .745)[:lod(4, 4, 2)]] + [((e * (A0 + .02), .3), (e * (A0 + .22), 1.0)) for e in (-1, 1)], lambda a, z: 0 if fold(a) < A0 + .02 + .2857 * (z - .3) or a > TAIL / 2 else 1 if .55 < z < .70 else 2 if T.LOD < 2 and .715 < z < .745 else 0)
    [cyl((0, y, .28), .05, 1.1, 'x', dark, seg=8) for y in (YF, YR)]; box((0, 0, .215), (1.12, 4.1, .02), dark, bev=0); [box((s * .70, 0, .215), (.30, 1.9, .02), dark, bev=0) for s in (-1, 1)]; [well(y, ZW, AR + .012, .56, .885, .22) for y in (YF, YR)]
    def outline(s, *runs): return ccw([p for r in runs for p in r])
    col = lambda s, f, z0, z1: [(s * SH.side(f(z), z), z) for z in levels(z0, z1)]
    nz = lambda y, z0, z1: wrap(y, z0, z1, step=.2); tz = lambda y, z0, z1: wrap(y, z0, z1, True, .2)
    # --- nose: bumper with a wide mouth, slim lamps, bonnet
    MO = fr(soft([(-.60, .30), (.60, .30), (.52, .45), (-.52, .45)], .04), .2); panel(nz(lambda z: YF - ar(z) - .002, .20, .598), paint, holes=[MO], t=.03, bev=.006); trim(MO, ((0, .001), (.004, -.006), (.014, -.03)), black); panel(MO, gap, t=0, off=-.03, bev=0); near(lambda: [bar(-.56 + q, .56 - q, z, .016, .018, black, o=-.018) for z, q in ((.335, 0), (.375, .015), (.415, .03))]); panel(nz(lambda z: YF - ar(z) - .002, .165, .205), black, off=.010, bev=.004)
    HL = [ccw([(s * SH.nose(x, z), z) for x, z in cross(dense(soft([(.50, .625), (.80, .628), (.885, .665), (.900, .745), (.70, .735), (.52, .705)], [.02, .03, .03, .02, .05, .03]), .12))]) for s in (1, -1)]; GR = fr(soft([(-.44, .628), (.44, .628), (.46, .705), (-.46, .705)], .025), .2)
    panel(nz(lambda z: YF - ar(z) - .002, .603, .757), paint, holes=HL + [GR], bev=.004); trim(GR, ((0, 0), (.003, .008), (.012, .008), (.017, -.03)), chrome); panel(GR, gap, t=0, off=-.028, bev=0); near(lambda: [bar(-.43, .43, z, .010, .018, black, o=-.016) for z in (.645, .667, .689)])
    for s, H in zip((1, -1), HL):
        n = 'headlight_' + 'rl'[s > 0]; X = lambda x, z, o: frame(s * SH.nose(x, z), z, o); trim(H, ((0, .001), (.003, -.015), (.010, -.04)), black); panel(inset(H, .003), gap, t=0, off=-.04, bev=0, livery=False)
        lamp_round(X(.585, .668, -.034), .030, lamp, n); lamp_round(X(.685, .680, -.034), .032, lamp, n); lamp_bar(X(.80, .690, -.030), .10, .040, amber, 'indicator_' + 'rl'[s > 0], .018, .008, 4); near(lambda: (tube([SH.at(s * SH.nose(x, z), z, -.018) for x, z in ((.53, .635), (.70, .640), (.82, .650), (.875, .685))], .006, lamp, n, .03, 5), panel(inset(H, .002), clear, n, 0, -.001, 0, livery=False), lamp_round(frame(s * SH.nose(.73, .375), .375, .001), .036, lamp, n)))
    hx = lambda z: .56 + .16 * min(1, max(0, (z - .757) / .19)); hb = [(SH.nose(hx(z), z), z) for z in levels(.762, .966)]; hood = ccw(dense([(-hb[0][0], .762), (hb[0][0], .762)], .2, False) + hb[1:-1] + dense([(hb[-1][0], .966), (-hb[-1][0], .966)], .2, False) + [(-a, z) for a, z in reversed(hb[1:-1])]); panel(hood, paint, 'hood', bev=.004); PIV['hood'] = (0, SH.yf(.966), .966); near(lambda: panel(hood, dark, 'hood', 0, -.03, 0, livery=False))
    panel(nz(-.868, .970, .998), black, off=-.004, bev=.002)
    near(lambda: (box((0, -1.55, .36), (1.10, 1.15, .22), dark, bev=.02), box((0, -1.50, .56), (.62, .56, .22), steel, bev=.03), box((0, -1.50, .69), (.50, .44, .05), black, bev=.02), box((.44, -1.22, .62), (.20, .26, .20), black, bev=.01), box((-.42, -1.75, .56), (.26, .30, .20), black, bev=.03), tube([(-.42, -1.62, .60), (-.40, -1.35, .68), (-.20, -1.32, .70)], .04, rubber, fil=.06, seg=10), cyl((-.44, -1.25, .64), .07, .16, 'z', white, seg=12), box((0, -1.96, .52), (.90, .06, .28), steel)))        # what shows under the open bonnet
    for s in (1, -1):
        F = [(s * SH.side(y, z), z) for y, z in dense([p for p in arch(YF, ZW, AR, .235, lod(18, 10, 6)) if p[0] > YF or p[1] > .605], .12, False)]; f0 = YF - ar(.606)
        panel(outline(s, [(s * SH.side(f0, .606), .606)] + F, col(s, lambda z: -.868, .235, .966), [(s * SH.nose(hx(z) + .006, z), z) for z in reversed(levels(.762, .966))], [(s * (SH.nose(hx(.762), .762) + (SH.side(f0 - .004, .762) - SH.nose(hx(.762), .762)) * i / 6), .762) for i in range(1, 6)], [(s * SH.side(f0 - .004, z), z) for z in (.762, .70)]), paint, bev=.004)
        lip(s, YF, ZW, AR - .006, .24, paint, .022, .008); lip(s, YR, ZW, AR - .006, .24, paint, .022, .008); lamp_bar(frame(s * SH.side(-.93, .80), .80), .05, .020, amber, 'indicator_' + 'rl'[s > 0], .008, .005)
        panel(sd(s, rect(-1.00, .175, 1.00, .232)), black, off=-.008, bev=.003)
    # --- windscreen
    WS = dense(fr(soft([(-.775, 1.012), (0, 1.008), (.775, 1.012), (.625, 1.355), (0, 1.365), (-.625, 1.355)], [.04, .4, .04, .05, .4, .05]), .15), .15); panel(nz(lambda z: max(yc(z), -.868 if z < 1.001 else -9), 1.002, 1.398), paint, holes=[WS], bev=.003); pane(WS, 'windshield'); near(lambda: (wiper(-.52, 1.003, -.18, 1.055, .56, .018), wiper(.06, 1.003, .40, 1.055, .56, .018)))
    # --- doors
    df = lambda z: max(-.862, yc(z) + .008); re_ = ramp((.235, .93), (.45, .985), (.66, 1.075), (.80, 1.135), (.95, 1.15), (1.05, 1.09), (1.394, .795)); G0, G1 = 1.000, 1.352
    for s in (1, -1):
        S = 'rl'[s > 0]; n = 'door_f' + S; panel(outline(s, col(s, lambda z: .172, .235, 1.394), list(reversed(col(s, df, .235, 1.394)))), paint, n, holes=[H1 := sd(s, soft([(df(G0) + .16, G0), (.115, G0), (.115, G1), (df(G1) + .06, G1), (df(1.18) + .07, 1.18)], [.03, .03, .04, .06, .2]), .15)], bev=.004); pane(H1, n); PIV[n] = (s * .90, -.862, .235); handle(s * SH.side(.06, .865), .865, n, w=.15, mat=paint)
        n = 'door_r' + S; panel(outline(s, col(s, lambda z: .178, .235, 1.394), list(reversed(col(s, re_, .235, 1.394)))), paint, n, holes=[H2 := sd(s, soft([(.235, G0), (re_(G0) - .075, G0), (re_(1.12) - .075, 1.12), (re_(G1) - .075, G1), (.235, G1)], [.03, .04, .1, .06, .04]), .15)], bev=.004); pane(H2, n); PIV[n] = (s * .90, .178, .235); handle(s * SH.side(.98, .875), .875, n, w=.15, mat=paint)
        near(lambda: [panel(sd(s, rr(a, .30, b, .95, .04)), liner, m, .012, -.05, .003, livery=False, rows=()) or 0 for a, b, m in ((-.82, .13, 'door_f' + S), (.22, .92, 'door_r' + S))]); near(lambda: [box(tuple(SH.at(s * SH.side(y, .74), .74, -.075)), (.05, l, .045), grey, m, .015) for y, l, m in ((-.35, .5, 'door_f' + S), (.55, .45, 'door_r' + S))])
        panel(sd(s, [(.120, .99), (.230, .99), (.230, 1.36), (.120, 1.36)]), black, off=-.012, bev=0, livery=False)
        # rear quarter with the back post
        B = [p for p in arch(YR, ZW, AR, .235, lod(18, 10, 6)) if p[0] < YR or p[1] > .605]; f1 = YR + ar(.606); tq = lambda z: max(yt(z), re_(z) + .05)
        panel(outline(s, list(reversed(col(s, lambda z: re_(z) + .006, .235, 1.394))), [(s * SH.side(y, z), z) for y, z in dense(B, .12, False)], [(s * SH.side(f1, .606), .606)], [(s * SH.side(tq(z), z), z) for z in levels(.606, 1.394)]), paint, bev=.004)
        r0 = SH.at(s * SH.side(-.66, 1.005), 1.005); m = 'door_f' + S; c0 = r0 + Vector((s * .16, -.02, .075)); near(lambda: tube([r0, r0 + Vector((s * .06, -.01, .01)), c0 + Vector((0, 0, -.04))], .020, black, m, .03, 8)); mirror_arm([c0 + Vector((-s * .06, 0, -.03)), c0], c0, .215, .135, s, m, .10, paint)
    # --- tail
    panel(tz(lambda z: YR + ar(z) + .002, .20, .598), paint, t=.03, bev=.006); panel(tz(lambda z: YR + ar(z) + .002, .165, .205), black, off=.010, bev=.004); near(lambda: (panel(bk(rr(-.55, .235, .55, .33, .03), .2), black, t=.004, off=.004, bev=0), [disc(mv((s * .50, 2.31, .205)) @ rot('Z', 180) @ mv((0, -.01, 0)), [(-.09, .032), (.03, .034), (.032, .028), (-.05, .026)], gun, seg=16) for s in (-1, 1)]))
    TL = [ccw([(SH.tail(s * x, z), z) for x, z in cross(dense(soft([(.50, .735), (.86, .725), (.893, .80), (.885, .885), (.52, .865)], .025), .12))]) for s in (1, -1)]; panel(tz(lambda z: tq(z) + .006, .606, 1.050), paint, holes=TL, bev=.004)
    for s, H in zip((1, -1), TL):
        n = 'taillight_' + 'rl'[s > 0]; trim(H, ((0, .001), (.004, -.010), (.010, -.025)), black); panel(inset(H, .003), gap, t=0, off=-.025, bev=0, livery=False); X = lambda x, z: frame(SH.tail(s * x, z), z, -.024)
        [lamp_bar(X(x, z), wd, h, mt, nn, .024, .010, 4) for x, z, wd, h, mt, nn in ((.80, .835, .13, .055, tail, n), (.80, .775, .13, .045, amber, 'indicator_' + 'rl'[s > 0]), (.655, .830, .145, .055, tail, n), (.655, .772, .145, .042, tail, n), (.545, .800, .05, .10, lamp, n))]
    near(lambda: seam(ccw(cross(dense([(SH.tail(x, z), z) for x, z in ((-.47, .665), (.47, .665), (.47, .90), (.70, .955), (.68, 1.035), (-.68, 1.035), (-.70, .955), (-.47, .90))], .15))), .007)); licence(frame(SH.tail(0, .76), .76, .002)); near(lambda: bar(-.24, .24, .865, .022, .020, chrome, tail=True))
    RW = dense(bk(soft([(-.70, 1.085), (0, 1.080), (.70, 1.085), (.60, 1.355), (0, 1.362), (-.60, 1.355)], [.04, .4, .04, .05, .4, .05]), .15), .15); panel(tz(lambda z: tq(z) + .006, 1.055, 1.398), paint, holes=[RW], bev=.003); pane(RW, 'glass')
    roof(1.398, .050, .16, paint, .018)
    # --- letters
    [(onside('POLICE', s, .60, .625, .105, white, on='door_r' + 'rl'[s > 0]), onside('警察', s, -.33, .855, .15, navy, on='door_f' + 'rl'[s > 0])) for s in (1, -1)]
    inv = lambda y: min((abs(SH.yf(z) - y), z) for z in np.linspace(.76, .97, 400))[1]; letters('警察', mv((0, -1.72, 0)) @ rot('X', -78), .27, navy, 'marking_hood', bend=lambda x, z, t: (lambda q: SH.at(SH.nose(x, q), q, .003))(inv(-1.72 + z))); letters('POLICE', frame(SH.tail(0, .628), .628), .040, navy, bend=lambda x, z, t: SH.at(TAIL + x, .632 + z, .0025))
    # --- light bar, push bar, aerials
    lightbar(1.462, .02, 1.16, (red, blue), .092, .27); p = 'push_bar'; mirror(lambda s: (tube([(s * .30, -2.36, .26), (s * .30, -2.47, .30), (s * .30, -2.49, .60), (s * .29, -2.44, .72)], .022, steel, p, .05, 10), near(lambda: box((s * .30, -2.40, .34), (.05, .14, .07), steel, p))))
    [tube([(-.30, -2.485, z), (.30, -2.485, z)], .018, steel, p, 0, 8) for z in (.40, .58)]; near(lambda: [box((s * .30, -2.505, .47), (.055, .035, .24), rubber, p, .012) for s in (-1, 1)]); mirror(lambda s: lamp_bar(mv((s * .17, -2.49, .49)), .11, .045, red if s > 0 else blue, 'beacon_front_' + 'rl'[s > 0], .02, .008, 4)); near(lambda: [tube([(x, y, z), (x + .01, y + .10, z + h)], .004, black, 'roof', 0, 5) for x, y, z, h in ((.45, .72, 1.43, .42), (-.35, 1.95, 1.0, .60))])
    # --- inside
    c = 'cabin'; Q = lambda x, y, z: mv((x, y, z)); box((0, .1, .24), (1.60, 1.96, .03), floor, c, 0); van_dash(-.66, .97, .80, .37, .44); [(big_seat(Q(s * .37, -.10, .00), .49, h=.56, foot=False), box((s * .37, -.08, .33), (.36, .40, .15), grey, c, .02)) for s in (1, -1)]; wheel_hand((.37, -.44, .90), 62, .185, col=.26); PIV['steering_wheel'] = (.37, -.44, .90)
    box((0, .86, .44), (1.36, .52, .18), seat, c, .05); box((0, 1.13, .78), (1.32, .15, .60), seat, c, .05, rot('X', -18)); near(lambda: [box((s * .36, 1.24, 1.13), (.26, .09, .14), seat, c, .03, rot('X', -14)) for s in (-1, 1)]); box((0, 1.50, 1.035), (1.30, .55, .02), black, c, 0); box((0, -.14, .42), (.20, .80, .24), grey, c, .03)
    near(lambda: (box((0, .34, .72), (1.36, .02, .52), black, c, 0), panel_wall((-.62, .34), (.62, .34), .98, 1.33, glass, 'glass'), [tube([(x, .33, .98), (x, .33, 1.34)], .008, black, c, seg=5) for x in (-.62, -.31, 0, .31, .62)], tube([(0, -.40, .55), (0, -.42, .82)], .015, black, c, seg=6), box((0, -.42, .835), (.30, .21, .02), black, c, .006, rot('X', -8)), box((0, -.53, .935), (.29, .015, .19), black, c, .005, rot('X', 12)), box((0, -.52, .935), (.26, .004, .16), plain('Screen', (.02, .03, .04), .15), c, 0, rot('X', 12)), box((0, -.36, 1.325), (.20, .03, .055), black, c, .015)))
    META['police'] = dict(note='輪子放 wheels 寫的位置，右邊轉 180 度；警示燈 beacon_l（紅）／beacon_r（藍）／beacon_front_* 各自可閃；改顏色改 Paint（底）和 Accent（色帶）；字在 marking、push_bar 可拿掉', wheels=[('service_wheel_small', .775, ZW, YF), ('service_wheel_small', .775, ZW, YR)])
# ---------- fire engine ----------
def shutter(s, y0, y1, z0, z1, tail=False):
    """aluminium roller shutter in its frame"""
    P = bk(rect(y0, z0, y1, z1)) if tail else sd(s, rect(y0, z0, y1, z1)); trim(P, ((-.030, .001), (-.028, .010), (-.004, .010), (0, .004), (0, -.03)), silver); f = (lambda y, z: SH.tail(y, z)) if tail else (lambda y, z: s * SH.side(y, z)); n = lod(round((z1 - z0) / .052), round((z1 - z0) / .15), 1); h = (z1 - z0) / n; S = []
    for i in range(n): S += [[SH.at(f(y, z0 + h * (i + q)), z0 + h * (i + q), o) for y in (y0 + .002, y1 - .002)] for q, o in (((.02, -.026), (.10, -.018), (.90, -.018), (.98, -.026)) if T.LOD < 2 else ((0, -.02), (1, -.02)))]
    facing(loft(S, alu, angle=30), SH.n(f((y0 + y1) / 2, z0 + .1), z0 + .1)); near(lambda: (tube([SH.at(f(y, z0 + .10), z0 + .10, .010) for y in (y0 + .10, y1 - .10)], .013, gun, fil=0, seg=8), [box(tuple(SH.at(f(y, z0 + .10), z0 + .10, -.004)), (.03, .03, .05), black, bev=.004) for y in (y0 + .10, y1 - .10)]))
def coupling(M, r, node='body', cap=True):
    """hose coupling with two lugs and a cap"""
    if T.LOD: return disc(M, [(0, r * 1.4), (.100, r * 1.3), (.104, .001)], gun, node, lod(20, 16))
    disc(M, [(0, r * 1.5), (.012, r * 1.5), (.014, r * 1.05), (.060, r * 1.05), (.062, r * 1.32), (.100, r * 1.32), (.104, r * 1.15)] + ([(.112, r * .9), (.114, .001)] if cap else [(.05, r * .95)]), gun, node, 20); near(lambda: [plate(M @ mv((q * r * 1.42, -.062, 0)), r * .5, r * .5, .030, gun, node, r * .1) for q in (-1, 1)])
def fire():
    """pumper with a crew cab: roller shutters, pump panel, water cannon, ladder on the roof, chevrons behind. Letters say only what it is"""
    global SH, LIVERY, alu
    alu = kit.surface('alu', (.50, .51, .52), .42, .75, vary=.18); ZW, YF, YR, AR = .478, -2.75, 1.75, .575
    CAB = Shell(smooth((.40, 1.19), (.90, 1.225), (1.5, 1.225), (2.70, 1.15)), smooth((.40, -4.02), (.85, -4.08), (1.45, -4.06), (2.0, -3.96), (2.70, -3.74)), -1.24, .26, .06, .10, .0, lod([.62, .85, 1.05, 1.3, 1.45, 1.6, 1.8, 2.0, 2.2, 2.4, 2.55], [.85, 1.45, 2.0, 2.4], [.9, 1.45, 2.0])); BODY = Shell(1.24, -1.18, 4.08, .04, .05, 0., 0., [])
    ar = lambda z, r=AR: math.sqrt(max(0, r * r - (z - ZW) ** 2)); chassis(.42, -3.9, 3.9, (YF, YR), .62, ZW, 1.2); box((0, 0, .50), (1.05, 7.6, .02), dark, bev=0); [well(y, ZW, AR + .02, x0, 1.215, .42) for y, x0 in ((YF, .78), (YR, .56))]
    SH = CAB; LIVERY = ([((-9, z), (2 * TAIL, z)) for z in (1.20, 1.38, 1.41, 1.45)[:lod(4, 4, 2)]], lambda a, z: 1 if 1.20 < z < 1.38 or T.LOD < 2 and 1.41 < z < 1.45 else 0)
    outline = lambda s, *runs: ccw([p for r in runs for p in r]); col = lambda s, f, z0, z1: [(s * SH.side(f(z) if callable(f) else f, z), z) for z in levels(z0, z1)]; yc = lambda z: SH.yf(z) + SH.bow + SH.rf(z) + .03; nz = lambda y, z0, z1: wrap(y, z0, z1, step=.25)
    # --- cab nose
    yw = YF - ar(.45) - .01; panel(nz(yw, .40, .86), silver, off=.055, bev=.012, t=.08); near(lambda: panel(fr(rect(-.95, .855, .95, .862)), black, off=.054, bev=0, t=.05)); near(lambda: [box((x, -4.02, .872), (.30, .15, .012), rubber, bev=.003) for x in (-.55, 0, .55)]); MO = fr(rr(-.42, .50, .42, .74, .03), .2); trim(MO, ((0, .056), (.004, .064), (.016, .064), (.02, .057)), black); panel(MO, gap, t=0, off=lod(.057, .060, .075), bev=0); near(lambda: [bar(-.40, .40, z, .018, .014, black, o=.058) for z in (.55, .60, .65, .70)])
    HL = [ccw([(s * SH.nose(x, z), z) for x, z in cross(dense(rr(.60, .92, 1.13, 1.16, .05), .15))]) for s in (1, -1)]; GR = fr(soft([(-.52, .93), (.52, .93), (.56, 1.17), (-.56, 1.17)], .03), .2); panel(nz(lambda z: yc(z) - .006, .866, 1.50), paint, holes=HL + [GR]); trim(GR, ((0, 0), (.004, .014), (.022, .014), (.028, -.03)), chrome); panel(GR, gap, t=0, off=-.03, bev=0); near(lambda: [bar(-.53, .53, z, .020, .022, silver, o=-.014) for z in (.965, 1.01, 1.055, 1.10, 1.145)])
    for s, H in zip((1, -1), HL):
        n = 'headlight_' + 'rl'[s > 0]; X = lambda x, z, o: frame(s * SH.nose(x, z), z, o); trim(H, ((-.012, .001), (-.008, .012), (.004, .012), (.010, -.03)), chrome); panel(inset(H, .003), gap, t=0, off=-.03, bev=0, livery=False)
        [lamp_round(X(x, 1.04, -.026), .078, lamp, n) for x in (.715, .895)]; lamp_bar(X(1.055, 1.04, -.026), .085, .17, amber, 'indicator_' + 'rl'[s > 0], .026, .012, 4); lamp_bar(X(.72, .62, .056), .20, .085, lamp, n, .018, .012, 5); lamp_bar(X(.74, 1.29, .001), .22, .07, red, 'beacon_front_' + 'rl'[s > 0], .024, .012, 5)
    licence(frame(0, .455, .056), .36, .10) if T.LOD == 0 else None
    WS = dense(fr(soft([(-1.10, 1.60), (0, 1.58), (1.10, 1.60), (1.06, 2.44), (0, 2.46), (-1.06, 2.44)], [.10, .5, .10, .09, .5, .09]), .2), .2); panel(nz(lambda z: yc(z) - .006, 1.506, 2.70), paint, holes=[WS], bev=.004); pane(WS, 'windshield'); wiper(-.80, 1.565, -.40, 1.85, .80); wiper(.10, 1.56, .50, 1.85, .80)
    near(lambda: panel(fr(rect(-.95, 2.50, .95, 2.66)), liner, 'cabin', 0, -.03, 0, livery=False).data.flip_normals()); letters('消防', frame(0, 2.575), .16, white, bend=lambda x, z, t: SH.at(SH.nose(x, 2.575 + z), 2.575 + z, .0025))
    # --- cab doors, four of them; the wheel arch cuts into both
    for s in (1, -1):
        S = 'rl'[s > 0]; m = -2.66; e = -1.40; z0 = .62; AF = arch(YF, ZW, AR, z0, lod(20, 12, 8)); front = [p for p in AF if p[0] < m - .02]; back = [p for p in AF if p[0] > m + .02]; zm = ZW + ar(ZW) * math.sqrt(1 - ((m - YF) / AR) ** 2); up = lambda y: [(s * SH.side(y, z), z) for z in levels(zm, 2.42)]
        n = 'door_f' + S; H1 = sd(s, soft([(yc(1.6) + .09, 1.50), (m - .09, 1.50), (m - .09, 2.33), (yc(2.33) + .09, 2.33), (yc(1.9) + .09, 1.9)], [.05, .05, .06, .07, .2]), .2); panel(outline(s, [(s * SH.side(y, z), z) for y, z in front], up(m - .003), reversed(col(s, yc, z0, 2.42))), paint, n, holes=[H1]); pane(H1, n); handle(s * SH.side(m - .13, 1.29), 1.29, n, w=.18); PIV[n] = (s * 1.20, yc(z0), z0)
        n = 'door_r' + S; H2 = sd(s, rr(m + .09, 1.50, e - .10, 2.33, .06), .2); panel(outline(s, [(s * SH.side(y, z), z) for y, z in back], col(s, e, z0, 2.42), reversed(up(m + .003))), paint, n, holes=[H2]); pane(H2, n); handle(s * SH.side(e - .13, 1.29), 1.29, n, w=.18); PIV[n] = (s * 1.20, m, z0)
        near(lambda: [panel(sd(s, rr(a, 1.10, b, 1.46, .04)), liner, q, .012, -.05, .003, livery=False, rows=()) for a, b, q in ((-3.62, m - .06, 'door_f' + S), (m + .06, e - .05, 'door_r' + S))])
        panel(sd(s, rect(m - .05, 1.30, m + .05, 2.40)), black, off=-.014, bev=0, livery=False); panel(sd(s, rect(e + .005, .45, -1.31, 2.42)), paint, bev=.004); panel(outline(s, col(s, -1.31, 2.425, 2.70), reversed(col(s, yc, 2.425, 2.70))), paint, bev=.004)
        lip(s, YF, ZW, AR - .012, .46, black, .05, .016); [box((s * 1.02, y, z), (.34, l, .035), silver, bev=.006) for y, l, z in ((-3.60, .42, .60), (-3.60, .46, .43), (-1.79, .62, .60), (-1.79, .62, .43))]
        near(lambda: [tube([SH.at(s * SH.side(y, z), z, o) for z, o in ((1.50, .002), (1.54, .06), (2.18, .06), (2.22, .002))], .015, gun, fil=.03, seg=8) for y in (e + .045,)]); r0 = SH.at(s * SH.side(-3.52, 2.36), 2.36); mirror_arm([r0, r0 + Vector((s * .14, -.14, .03)), r0 + Vector((s * .22, -.20, -.05)), r0 + Vector((s * .22, -.20, -.20))], r0 + Vector((s * .22, -.20, -.38)), .21, .40, s, 'mirror_' + S)
        lamp_bar(frame(s * SH.side(m - .55, 1.12), 1.12), .07, .03, amber, 'indicator_' + S, .012, .008)
    roof(2.70, .10, .16, paint); box((0, -1.27, 1.65), (2.24, .03, 2.0), paint, bev=0); lightbar(2.825, -3.10, 1.86, (red, red), .13, .32); near(lambda: mirror(lambda s: (lathe([(-.22, .055), (-.20, .058), (-.16, .030), (.12, .022), (.16, .03)], (s * .62, -2.55, 2.88), 'y', chrome, 'roof', 18), box((s * .62, -2.50, 2.83), (.04, .20, .05), gun, 'roof'))))
    # --- the box behind: lockers, pump, shutters
    SH = BODY; LIVERY = ([((-9, z), (2 * TAIL, z)) for z in (2.52, 2.62)], lambda a, z: 1 if 2.52 < z < 2.62 and a < TAIL / 2 else 0); yb = 4.02
    for s in (1, -1):
        S = 'rl'[s > 0]; W1 = [(-1.10, -.42, .62, 2.38), (-.30, .98, .62, 2.38), (1.10, 2.40, 1.14, 2.38), (2.52, 3.92, .62, 2.38)]; A = arch(YR, ZW, AR, .44); panel(sd(s, [(-1.17, .44)] + A + [(yb, .44), (yb, 2.76), (-1.17, 2.76)]), paint, holes=[sd(s, rect(a, c0, b, d)) for a, b, c0, d in W1], bev=.005); lip(s, YR, ZW, AR - .012, .45, black, .05, .016); [shutter(s, *w_) for w_ in W1[1:]]
        # pump panel, sunk in
        a, b, c0, d = W1[0]; trim(sd(s, rect(a, c0, b, d)), ((0, .001), (.004, -.02), (.004, -.12)), black); M = lambda y, z: frame(s * SH.side(y, z), z, -.12); panel(sd(s, rect(a, c0, b, d)), alu, t=0, off=-.12, bev=0, livery=False)
        for i in range(lod(6, 6, 2)): disc(M(-.97 + .21 * (i % 3), 2.14 - .22 * (i // 3)), [(.0, .080), (.028, .080), (.030, .068), (.022, .066), (.022, .001)][lod(0, 1, 1):lod(9, 3, 3)] + ([(.0301, .001)] if T.LOD else []), white if T.LOD else black, seg=20); fine(lambda: (disc(M(-.97 + .21 * (i % 3), 2.14 - .22 * (i // 3)) @ mv((0, -.0225, 0)), [(.0, .064), (.001, .001)], white, seg=18), plate(M(-.97 + .21 * (i % 3), 2.14 - .22 * (i // 3)) @ rot('Y', 40 + 50 * i) @ mv((.018, -.024, 0)), .055, .006, .002, scarlet, r=.001)))
        [coupling(M(y, .84), .075) for y in (-.94, -.58)[:lod(2, 2, 1)]]; [coupling(M(y, 1.20), .045) for y in (-.97, -.76, -.55)]
        fine(lambda: [(tube([M(y, 1.56) @ Vector(p) for p in ((0, 0, 0), (0, -.05, 0), (0, -.10, .07))], .010, gun, fil=.02, seg=6), disc(M(y, 1.56) @ mv((0, -.10, .08)), [(-.02, .001), (-.018, .02), (.01, .022), (.02, .012), (.022, .001)], scarlet if i % 2 else black, seg=10)) for i, y in enumerate((-1.0, -.88, -.76, -.64, -.52))]); near(lambda: box(tuple(SH.at(s * SH.side(-.76, 2.34), 2.34, -.06)), (.10, .60, .03), lamp, 'worklight', .008))
        [lamp_bar(frame(s * SH.side(y, 2.69), 2.69), .24, .075, red, 'beacon_side_' + S, .026, .014, 5) for y in (-.95, 3.72)]; [lamp_bar(frame(s * SH.side(y, 2.69), 2.69), .20, .075, lamp, 'worklight', .026, .014, 4) for y in (.34, 1.75)]; near(lambda: [lamp_bar(frame(s * SH.side(y, .53), .53), .08, .03, amber, 'indicator_' + S, .012, .008) for y in (-.76, .34, 3.2)])
        tube([(s * 1.21, -1.05, 2.78), (s * 1.21, -1.05, 2.98), (s * 1.21, 3.70, 2.98), (s * 1.21, 3.70, 2.78)], .020, gun, 'roof', .06, 8); near(lambda: [tube([(s * 1.21, y, 2.77), (s * 1.21, y, 2.98)], .015, gun, 'roof', seg=6) for y in (.14, 1.32, 2.50)])
    box((0, 1.42, 2.755), (2.42, 5.15, .03), alu, 'roof', 0); near(lambda: [box((x, 1.42, 2.775), (.012, 5.0, .010), silver, 'roof', 0) for x in np.arange(-.9, .91, .15)] if T.LOD == 0 else None)
    # --- tail: shutter, steps, lamps, chevrons
    panel(wrap(yb + .004, .44, 2.76, True, .3), paint, holes=[bk(rect(-.62, 1.02, .62, 2.38))], bev=.005, livery=False); shutter(1, -.62, .62, 1.02, 2.38, True)
    def chevron(s, i):
        x0 = .06 + .20 * i; P = [(x0, .50), (x0 + .10, .50), (x0 + .10 + .40, .92), (x0 + .40, .92)]; X = P
        if x0 + .50 > 1.16: zc = lambda x: .50 + (1.16 - x) / .40 * .42; X = [(x0, .50), (min(1.16, x0 + .10), .50)] + ([(1.16, zc(x0 + .10))] if x0 + .10 < 1.16 else []) + ([(1.16, zc(x0)) if x0 + .40 > 1.16 else (1.16, .92)]) + ([(x0 + .40, .92)] if x0 + .40 < 1.16 else [])
        panel(bk([(s * x, z) for x, z in X], .5), pole, t=0, off=.003, bev=0, livery=False)
    [chevron(s, i) for s in (1, -1) for i in range(6)]
    for s in (1, -1):
        S = 'rl'[s > 0]; m = lambda z: frame(SH.tail(s * .92, z), z); near(lambda: plate(m(1.22), .22, .52, .012, black, 'taillight_' + S, .03)); [lamp_bar(m(z) @ mv((0, -.012, 0)), .17, h, mt, nn, .026, .014, 5) for z, h, mt, nn in ((1.40, .10, amber, 'indicator_' + S), (1.25, .16, tail, 'taillight_' + S), (1.06, .12, lamp, 'taillight_' + S))]; lamp_bar(m(2.58), .26, .10, red, 'beacon_rear_' + S, .03, .016, 5)
        near(lambda: tube([SH.at(SH.tail(s * .76, z), z, o) for z, o in ((1.50, 0), (1.54, .07), (2.26, .07), (2.30, 0))], .016, gun, fil=.03, seg=8))
    near(lambda: ([box((.92, 4.13, z), (.26, .10, .03), alu, bev=.006) for z in (1.62, 1.92, 2.22)])); box((0, 4.20, .47), (2.30, .30, .05), alu, bev=.010); near(lambda: [box((x, 4.20, .498), (.012, .27, .008), silver, bev=0) for x in np.arange(-1.05, 1.06, .15)] if T.LOD == 0 else None); licence(mv((0, 4.355, .47)) @ rot('Z', 180) @ mv((0, 0, -.09)), .34, .13); letters('消防車', frame(SH.tail(0, 2.57), 2.57), .20, white, bend=lambda x, z, t: SH.at(TAIL + x, 2.57 + z, .0025))
    # --- roof load
    n = 'ladder'; PIV[n] = (-.62, 1.4, 2.96); L0, L1 = -.95, 3.95
    for k, (x0, w_, z, a, b) in enumerate(((-.62, .46, 2.94, L0, L1), (-.62, .37, 3.03, L0 + .15, L1 - .2))):
        mirror(lambda s: box((x0 + s * w_ / 2, (a + b) / 2, z), (.032, b - a, .075), alu, n, .006)); k_ = lod(16, 14, 5); [cyl((x0, a + .15 + (b - a - .3) * i / (k_ - 1), z), .015, w_, 'x', alu, n, 8, 0) for i in range(k_)]
    near(lambda: [box((-.62, y, 2.85), (.62, .06, .10), steel, 'roof') for y in (-.5, 1.4, 3.3)])
    [(tube([(.86 - .17 * i, .75, 2.86), (.86 - .17 * i, 3.75, 2.86)], .062, rubber, 'hoses', 0, 12), [disc(mv((.86 - .17 * i, y, 2.86)) @ rot('Z', 0 if y < 1 else 180), [(-.10, .070), (.0, .075), (.05, .075), (.055, .050), (.056, .001)], gun, 'hoses', 14) for y in (.72, 3.78)]) for i in (0, 1)]; near(lambda: [box((.775, y, 2.90), (.36, .05, .05), steel, 'hoses') for y in (1.3, 3.2)])
    n = 'monitor'; PIV[n] = (.42, -.45, 2.78); lathe([(0, .13), (.03, .13), (.035, .075), (.16, .070), (.165, .09), (.22, .09), (.225, .001)], (.42, -.45, 2.77), 'z', scarlet, n, 18); tube([(.42, -.45, 2.95), (.42, -.40, 3.10), (.42, -.55, 3.20), (.42, -.80, 3.23)], .048, scarlet, n, .10, 12); lathe([(0, .050), (-.35, .036), (-.36, .055), (-.50, .062), (-.50, .048), (-.42, .03), (-.42, .001)], (.42, -.80, 3.23), 'y', gun, n, 18); near(lambda: tube([(.36, -.42, 3.12), (.22, -.30, 3.12), (.22, -.18, 3.20)], .011, black, n, .04, 6))
    # --- inside the cab
    c = 'cabin'; F = lambda x, y, z: mv((x, y, z)); box((0, -2.35, 1.00), (2.2, 2.1, .04), floor, c, 0); box((0, -3.62, .92), (2.2, .60, .04), floor, c, 0); box((0, -2.75, 1.16), (.70, 1.3, .34), grey, c, .06); box((0, -2.4, 2.66), (2.05, 2.2, .02), liner, c, 0); loft([[(x, y, z) for y, z in ((-3.86 + .06 * x * x, 1.56), (-3.62, 1.60), (-3.44, 1.55), (-3.42, 1.42), (-3.56, 1.25), (-3.62, .95))] for x in (-1.08, -.6, 0, .35, .62, .9, 1.08)], grey, c, cap=True, angle=30)
    [big_seat(F(x, -2.98, .84), .50, h=.70) for x in (.66, -.66)]; box((0, -1.62, 1.33), (2.05, .46, .14), seat, c, .04); near(lambda: [(box((x, -1.38, 1.72), (.46, .10, .66), seat, c, .03), box((x, -1.38, 2.13), (.26, .08, .16), seat, c, .025)) for x in (-.78, -.26, .26, .78)]); T.LOD == 2 and box((0, -1.38, 1.72), (2.0, .10, .66), seat, c, 0); box((0, -1.62, 1.13), (2.0, .40, .28), grey, c, 0)
    wheel_hand((.66, -3.34, 1.62), 30, .22); PIV['steering_wheel'] = (.66, -3.34, 1.62); near(lambda: (box((.66, -3.50, 1.62), (.36, .08, .10), grey, c, .03), box((-.05, -3.44, 1.60), (.34, .06, .18), black, c, .012), box((-.05, -3.407, 1.60), (.29, .004, .13), plain('Screen', (.02, .03, .04), .15), c, 0)))
    META['fire'] = dict(note='輪子放 wheels 寫的位置，右邊轉 180 度；警示燈 beacon_l／beacon_r／beacon_front_*／beacon_side_*／beacon_rear_* 各自可閃；monitor（水砲，繞 y 轉）、ladder、hoses 可拿掉；改顏色改 Paint 和 Accent（反光帶）', wheels=[('service_wheel_large', 1.075, ZW, YF), ('service_wheel_dual', 1.075, ZW, YR)])
def panel_wall(p, q, z0, z1, mat, node, t=.02):
    """upright screen between two floor points"""
    c = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z0 + z1) / 2); box(c, (abs(q[0] - p[0]) or t, abs(q[1] - p[1]) or t, z1 - z0), mat, node, 0 if mat is glass else .006)

# ---------- wheels: turn about x, outside towards +x ----------
def wheel(R, w, rim, disc_x, nuts, pcd, holes, hub, dual=0.):
    """road tyre with four grooves and moulded wall, pressed steel rim. disc_x: where the disc stands; hub: (radius, how far it sticks out); dual: a second tyre this far inside"""
    n = 'wheel'; o = Matrix.Rotation(math.pi / 2, 4, 'Z'); h = w / 2
    def polar(g): q = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, q.inputs[0]); x, y, z = q.outputs; return x, g.m('SQRT', g.m('ADD', g.m('MULTIPLY', y, y), g.m('MULTIPLY', z, z))), g.m('ARCTAN2', z, y)
    band = lambda g, r, a, b, e=.0010: g.m('MULTIPLY', g.step(r, a - e, a + e), g.m('SUBTRACT', 1., g.step(r, b - e, b + e))); D = R - rim
    def tf(g, c, r, me, b):
        x, rad, th = polar(g); k = round(R * 150); sip = g.m('MULTIPLY', g.step(g.m('SINE', g.m('ADD', g.m('MULTIPLY', th, float(k)), g.m('MULTIPLY', x, 22.))), .72, .90), g.step(rad, R - .012, R - .004)); sh = g.m('MULTIPLY', g.step(g.m('SINE', g.m('MULTIPLY', th, float(k // 2))), .2, .5), band(g, rad, R - .20 * D, R - .10 * D)); wall = g.m('ADD', g.m('MULTIPLY', band(g, rad, rim + .34 * D, rim + .36 * D), .0016), g.m('MULTIPLY', band(g, rad, rim + .14 * D, rim + .17 * D), .0018)); bars = g.m('MULTIPLY', g.m('MULTIPLY', band(g, rad, rim + .45 * D, rim + .62 * D), g.step(g.m('SINE', g.m('MULTIPLY', th, 40.)), -.1, .15)), g.step(g.m('SINE', g.m('MULTIPLY', th, 2.)), .55, .6))
        d = g.step(g.noise(9, 7, .66), .36, .74); c = g.mix(g.m('MULTIPLY', d, .42), c, (.115, .105, .09)); c = g.mix(g.m('MULTIPLY', g.step(rad, R - .007, R - .002), .5), c, (.038, .038, .038)); c = g.mix(g.m('MULTIPLY', sip, .8), c, (.004, .004, .004)); return c, r, me, g.m('ADD', g.m('SUBTRACT', b, g.m('MULTIPLY', g.m('ADD', sip, sh), .003)), g.m('ADD', wall, g.m('MULTIPLY', bars, .0015)))
    def rf(g, c, r, me, b): x, rad, th = polar(g); d = g.step(g.m('ADD', g.noise(8, 8, .7), g.m('MULTIPLY', g.step(rad, rim * .3, rim), .10)), .46, .74); c = g.mix(g.m('MULTIPLY', d, .7), c, (.085, .070, .055)); return c, g.m('ADD', r, g.m('MULTIPLY', d, .35), clamp=True), g.m('MULTIPLY', me, g.m('SUBTRACT', 1., g.m('MULTIPLY', d, .8))), b
    kw = lambda f: {} if DRAFT else dict(fn=f)
    tyre = kit.surface('tyre', (.020, .020, .021), .86, 0., vary=.2, **kw(tf)); st = kit.surface('rim', (.44, .45, .46), .40, .55, vary=.12, chips=.06, **kw(rf)); nut = kit.surface('nut', (.40, .39, .38), .4, .9, chips=.25, **kw(rf)); hb = kit.surface('hub', (.16, .16, .165), .5, .6, chips=.2, **kw(rf)); hole = kit.surface('hole', (.008, .008, .008), .95)
    g = .011; e = [(-.62, 0), (-.21, 0), (.21, 0), (.62, 0)]; tread = []
    for u, _ in e: x = u * h; tread += [(x - g / 2, R - .003 * u * u * 4), (x - g / 2 + .0015, R - .013), (x + g / 2 - .0015, R - .013), (x + g / 2, R - .003 * u * u * 4)]
    if T.LOD: tread = [] if T.LOD == 2 else [(-.4 * h, R - .001), (.4 * h, R - .001)]
    side_ = [(.80, .000), (.62, .06), (.80, .16), (.93, .30), (1.0, .50), (.985, .66), (.90, .86), (.76, .965), (.66, .985)]; side_ = side_[lod(1, 1, 1):] if T.LOD < 2 else [(.62, .06), (.96, .35), (.96, .72), (.72, .98)]
    P = [(-u * h, rim + D * v) for u, v in side_] + tread + [(u * h, rim + D * v) for u, v in reversed(side_)]; xs = [0] + ([-dual] if dual else [])
    for x in xs: facing(T._lathe([(d + x, r) for d, r in P], (0, 0, 0), 'x', tyre, n, lod(64, 32, 14), angle=34), lambda p: Vector((0, p.y, p.z)))
    # rim: rolled edge, gutter, well, then the disc
    e = h * .70; f = lambda pr, m, seg=48, a=30: facing(lathe(pr, (0, 0, 0), 'x', m, n, seg, angle=a), X3); q = disc_x
    f([(e - .004, rim + .012), (e + .006, rim + .012), (e + .010, rim + .004), (e + .006, rim - .004), (e - .012, rim - .006), (e - .020, rim - .014)] if T.LOD < 2 else [(e, rim + .01), (e - .01, rim - .012)], st)
    facing(lathe([(e - .020, rim - .014), (e - .05, rim - .020), (min(q, e) - .06, rim - .034)], (0, 0, 0), 'x', st, n, 48, angle=40), lambda p: Vector((0, -p.y, -p.z)))
    r1 = rim - .030; f([(q - .055, r1), (q - .030, r1 - .012), (q - .004, r1 * .80), (q, pcd + .030), (q, pcd - .026), (q - .006, hub[0])] if T.LOD < 2 else [(q - .05, r1), (q, pcd + .03), (q, hub[0])], st, 48, 24)
    for x in xs[1:]: f([(x + e - .004, rim + .012), (x + e + .006, rim + .010), (x + e - .02, rim - .02)], st)
    rh = (r1 * .80 + pcd + .030) / 2 + .004; hr = (r1 - pcd) * .21
    for i in range(holes if T.LOD < 2 else 0):
        M = rot('X', 360 / holes * i) @ mv((q + .0005, 0, rh)) @ rot('Y', -4) @ o; disc(M, [(.0008, hr * 1.18), (.0030, hr * 1.10), (.0015, hr)], st, n, 14, 60); add(mesh([M @ Vector((hr * math.cos(a), -.0020, hr * math.sin(a))) for a in [2 * math.pi * k / lod(14, 7) for k in range(lod(14, 7))]], [tuple(range(lod(14, 7)))]), hole, n, smooth=False); facing(PARTS[-1], X3)
    for i in range(nuts if T.LOD < 2 else 0): M = rot('X', 360 / nuts * (i + .5)) @ mv((q, 0, pcd)) @ o; nr = .0145 if nuts > 6 else .011; disc(M, [(0, nr * 1.35), (.003, nr * 1.3), (.003, nr)], nut, n, 10, 20); disc(M, [(.003, nr), (.020, nr), (.022, nr * .75), (.022, nr * .5), (.030, nr * .45), (.030, .0005)][:lod(6, 4)], nut, n, 6, 20)
    a, b = hub; f([(q - .006, a * 1.02), (q + b * .55, a), (q + b * .60, a * .92), (q + b * .60, a * .72), (q + b * .94, a * .66), (q + b, a * .56), (q + b, .0005)] if T.LOD < 2 else [(q, a), (q + b, a * .6), (q + b, .001)], hb, 28)
    if nuts > 6: fine(lambda: [disc(rot('X', 45 * i) @ mv((q + b * .60, 0, a * .82)) @ o, [(0, .008), (.007, .007), (.008, .001)], nut, n, 6) for i in range(8)])
def wheel_heavy(): wheel(.478, .275, .290, .088, 10, .1675, 10, (.112, .075))
def wheel_dual(): wheel(.478, .275, .290, -.040, 10, .1675, 10, (.118, .125), .335)
def wheel_light(): wheel(.335, .215, .212, .062, 5, .060, 10, (.036, .030))

# ---------- build ----------
TINT = dict(fire=dict(Paint=[.50, .010, .008], Accent=[.92, .92, .86]), police=dict(Paint=[.90, .90, .90], Accent=[.012, .06, .42]), ambulance=dict(Paint=[.90, .90, .89], Accent=[.60, .012, .012]), coach=dict(Paint=[.80, .78, .72], Accent=[.30, .012, .03]), bus=dict(Paint=[.90, .91, .90], Accent=[.02, .27, .24])); SIZE = dict(big=(2048, 1024, 512), wheel=(1024, 512, 256)); TAG = ('', '_mid', '_far')
T.SCALE.update(under=.35, floor=.45, liner=.40, dash=.65, seat=.9, seat_shell=.75, gap=.10, plastic=.8, gloss=.75, pole=.5, white=.7, paint=1.25, accent=1.25)
FILE = dict(bus='bus_city', coach='coach', ambulance='ambulance', police='police_car', fire='fire_engine', wheel_heavy='service_wheel_large', wheel_dual='service_wheel_dual', wheel_light='service_wheel_small')
ZHN = dict(service_wheel_large='大車輪子（前，單胎）', service_wheel_dual='大車輪子（後，雙胎）', service_wheel_small='公務車輪子', bus_city='市區公車車身', coach='遊覽車車身', ambulance='救護車車身', police_car='警車車身', fire_engine='消防車車身')
def index(shelf, only=()):
    """tidy the files, copy them to the shelf and add them to its list; other groups' lines stay"""
    f = shelf + '/index.json'; j = json.load(open(f, encoding='utf8')); items = j['categories'].setdefault('vehicles/cars', dict(zh='汽車', items={}))['items']; done = json.load(open(W + '/info_service.json'))
    for n, z in ZHN.items():
        i = done.get(n)
        if not i or 'tris_far' not in i or only and n not in only: continue
        e = dict(zh=z, **{k: f'vehicles/cars/{n}{t}.glb' for k, t in (('file', ''), ('mid', '_mid'), ('far', '_far'))}, **{k: i[k] for k in ('tris', 'tris_mid', 'tris_far', 'size')}, parts=list(i['pivots']))
        if i['pivots']: e['pivots'] = i['pivots']
        if i.get('wheels'): (w, x, y, q), (v, _, _, p) = i['wheels']; e['wheels'] = dict(file=f'vehicles/cars/{w}.glb', **({'file_rear': f'vehicles/cars/{v}.glb'} if v != w else {}), radius=y, front=[x, y, -q], rear=[x, y, -p], scale=1.0)
        if i.get('note'): e['note'] = i['note']
        items[n] = e
        for t in TAG: d, bad = finish(f'{sys.argv[1]}/{e["file"][:-4]}{t}.glb'); open(f'{shelf}/{e["file"][:-4]}{t}.glb', 'wb').write(d); print(n + t, f'{len(d) / 1e6:.2f} MB', 'normals mended', bad)
    open(f, 'w', encoding='utf8').write(json.dumps(j, ensure_ascii=False, indent=1) + '\n')
def build(nm, L, out, draft=False, count=False):
    reset(); T.LOD = L; mats(); INST.clear(); PIV.clear(); globals()[nm](); W_ = nm.startswith('wheel'); stem = FILE[nm] + TAG[L]; c = {}
    for o in PARTS: i = o.data.attributes.get('inst'); k = len(INST[i.data[0].value]) if i else 1; q = (o.name.split('.')[0], o.data.materials[0].name); c[q] = c.get(q, 0) + tri(o.data) * k
    print(nm, L, 'tris', sum(c.values()), flush=True)
    if count: return print(sorted(c.items(), key=lambda x: -x[1])[:24])
    if draft:
        J, names = join_only()
    else: J = T.bake_joined(stem, SIZE['wheel' if W_ else 'big'][L], .15 if W_ else .5)
    J = spread(J); tint = TINT.get(nm, {}); path = f'{out}/vehicles/cars/{stem}.glb'; r = write(path, J, stem, pivots={**PIV, **{'marking_' + k: v for k, v in PIV.items()}}, tints=tint, double=('Trim', 'Paint', 'Accent') if not W_ else ()); hang(path); f = W + '/info_service.json'; info = json.load(open(f)) if os.path.exists(f) else {}; e = info.setdefault(stem[:-len(TAG[L])] if L else stem, {}); e['tris' + TAG[L]] = r['tris']
    if L == 0: e.update(size=r['size'], pivots={k: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)] for k, v in PIV.items()}, **META.get(nm, {}))
    json.dump(info, open(f, 'w'))
def hang(f):
    """node marking_<door> becomes a child of <door>, so letters go with it"""
    b = open(f, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); N = {q['name']: i for i, q in enumerate(j['nodes'])}; kids = [k for k in N if k.startswith('marking_')]
    if not kids: return
    for k in kids:
        q, p = j['nodes'][N[k]], j['nodes'][N[k[8:]]]; p.setdefault('children', []).append(N[k]); q.pop('translation', None); j['scenes'][0]['nodes'].remove(N[k])
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); r = b[20 + n:]; open(f, 'wb').write(struct.pack('<III', 0x46546C67, 2, 20 + len(t) + len(r)) + struct.pack('<II', len(t), 0x4E4F534A) + t + r)
def finish(f):
    """thin triangles can lose their normal: give them the face's; and save the big pictures smaller (as tools/offroad/pack.py)"""
    import cv2
    b = bytearray(open(f, 'rb').read()); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); B = bytearray(b[28 + n:]); bad = 0
    def arr(k): a = j['accessors'][k]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]; return np.frombuffer(B, {5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']], a['count'] * w, j['bufferViews'][a['bufferView']]['byteOffset']).reshape(-1, w)
    for p in [p for m in j['meshes'] for p in m['primitives']]:
        P, N, I = arr(p['attributes']['POSITION']), arr(p['attributes']['NORMAL']), arr(p['indices']).reshape(-1, 3); l = np.linalg.norm(N, axis=1); q = ~(abs(l - 1) < 4e-4)
        if not q.any(): continue
        bad += int(q.sum()); F = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); V = np.zeros((len(P), 3)); [np.add.at(V, I[:, k], F) for k in range(3)]; w = np.linalg.norm(V, axis=1, keepdims=True); V = np.where(w > 1e-12, V / np.maximum(w, 1e-12), [0, 1, 0]); N[q] = V[q]
    im = {i['bufferView']: k for k, i in enumerate(j.get('images', []))}; out = b''; big = len(b) > 1.6e6
    for v, d in enumerate(j['bufferViews']):
        x = bytes(B[d['byteOffset']:d['byteOffset'] + d['byteLength']])
        if v in im and big:
            a = cv2.imdecode(np.frombuffer(x, np.uint8), 1); k = im[v]; a = cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA) if k == 2 else a; x = cv2.imencode('.jpg', a, [cv2.IMWRITE_JPEG_QUALITY, (82, 84, 84)[k]])[1].tobytes()
        d['byteOffset'], d['byteLength'] = len(out), len(x); out += x + b'\0' * (-len(x) % 4)
    j['buffers'][0]['byteLength'] = len(out); t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); return struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(out)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(out), 0x004E4942) + out, bad
def join_only():
    names = sorted({o.name.split('.')[0] for o in PARTS})
    for o in PARTS: o.data.attributes.new('nid', 'INT', 'FACE').data.foreach_set('value', [names.index(o.name.split('.')[0])] * len(o.data.polygons)); [o.data.uv_layers.remove(u) for u in list(o.data.uv_layers)]; o.data.uv_layers.new(name='UVMap')
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in PARTS]; bpy.context.view_layer.objects.active = PARTS[0]; bpy.ops.object.join(); J = bpy.context.object; J['names'] = json.dumps(names); return J, names
if __name__ == '__main__':
    A = sys.argv[1:]
    if '--index' in A: index(A[-1], [FILE[a] for a in A if a in FILE]); sys.exit()
    names = [a for a in A[1:] if a in ('bus', 'coach', 'ambulance', 'police', 'fire', 'wheel_heavy', 'wheel_dual', 'wheel_light')]
    for nm in names:
        for L in [int(a) for a in A[1:] if a.isdigit()] or [0, 1, 2]: build(nm, L, A[0], DRAFT, '--count' in A)
