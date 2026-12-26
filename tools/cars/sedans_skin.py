"""Car skins for sedans.py. A car is one smooth solid f(x, y, z) < 0; every panel is an outline laid on that solid, so highlights run on
from panel to panel and shut lines meet. Build space as in tools/offroad/kit.py: metres, z up, front = -y, left side = +x."""
import sys, os, math; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'offroad'))
import numpy as np, bpy, bmesh
from scipy.interpolate import Akima1DInterpolator
from mathutils import Vector, geometry
import kit
from kit import PARTS, MATS

COARSE = [False]        # True while the far copy is built: few points, no folded edges

# ---------- small maths, all on arrays ----------
def C(*pts):
    """smooth line through points, level beyond its ends"""
    a = np.array(pts, float); g = Akima1DInterpolator(a[:, 0], a[:, 1], method='makima'); lo, hi = a[0, 0], a[-1, 0]; return lambda t: g(np.clip(t, lo, hi))
def smax(a, b, r): h = np.maximum(r - np.abs(a - b), 0) / r; return np.maximum(a, b) + h * h * r / 4
def smin(a, b, r): return -smax(-a, -b, r)
def ss(x, lo, hi): t = np.clip((x - lo) / (hi - lo), 0, 1); return t * t * (3 - 2 * t)
bell = lambda x, w: np.exp(-(x / w) ** 2)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
FLIP = np.array([-1., 1, 1])
def spline(P, step=.05):
    """points -> smooth dense line"""
    P = np.array(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if len(P) == 2: t = np.linspace(0, d[-1], max(2, int(math.ceil(d[-1] / step)) + 1)); return P[0] + (P[1] - P[0]) * (t / d[-1])[:, None]
    g = Akima1DInterpolator(d, P, method='makima'); return g(np.linspace(0, d[-1], max(2, int(math.ceil(d[-1] / step)) + 1)))
def corner(P, r, step=.05, closed=True, n=5):
    """straight outline, corners rounded (r: one radius or a list), dense"""
    P = [np.array(p, float) for p in P]; N = len(P); R = list(r) + [0] * N if isinstance(r, (list, tuple)) else [r] * N; out = []
    for i in range(N):
        p = P[i]
        if R[i] <= 0 or not closed and i in (0, N - 1): out.append(p); continue
        a, b = P[i - 1] - p, P[(i + 1) % N] - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); k = min(R[i], la * .49, lb * .49); a, b = p + a / la * k, p + b / lb * k; out += [a * (1 - t) ** 2 + p * 2 * t * (1 - t) + b * t * t for t in np.linspace(0, 1, n + 1)]
    res = []; M = len(out)
    for i in range(M if closed else M - 1):
        a, b = out[i], out[(i + 1) % M]; k = max(1, math.ceil(np.linalg.norm(b - a) / step)); res += [a + (b - a) * j / k for j in range(k)]
    return np.array(res if closed else res + [out[-1]])
def arc(cy, cz, r, a0, a1, step=.05): n = max(4, int(abs(math.radians(a1 - a0)) * r / step)); t = np.radians(np.linspace(a0, a1, n + 1)); return np.stack([cy + r * np.cos(t), cz + r * np.sin(t)], 1)
def inpoly(q, P):
    x, y = q[:, 0:1], q[:, 1:2]; a = P[None]; b = np.roll(P, -1, 0)[None]; c = (a[..., 1] > y) != (b[..., 1] > y); return (np.sum(c & (x < (b[..., 0] - a[..., 0]) * (y - a[..., 1]) / np.where(b[..., 1] == a[..., 1], 1e-12, b[..., 1] - a[..., 1]) + a[..., 0]), 1) % 2) == 1

# ---------- the solid ----------
class Skin:
    def __init__(s, f, nose, tail, axis=.55): s.f, s.nc, s.tc, s.ax = f, np.array(nose, float), np.array(tail, float), axis
    def grad(s, P, h=.003):
        P = np.atleast_2d(P); E = np.eye(3) * h; return unit(np.stack([s.f(P + e) - s.f(P - e) for e in E], 1))
    def cast(s, O, D, far=3.2, n=128):
        """from outside inwards along each ray: first point on the solid"""
        O, D = np.atleast_2d(O), np.atleast_2d(D); t = np.linspace(far, 0, n); V = np.stack([s.f(O + D * k) for k in t], 1); ins = V < 0; hit = ins.any(1); i = np.where(hit, ins.argmax(1), V.argmin(1)); a, b = t[np.maximum(i - 1, 0)], t[i]
        for _ in range(22): m = (a + b) / 2; v = s.f(O + D * m[:, None]) < 0; b = np.where(v, m, b); a = np.where(v, a, m)
        if (~hit).any(): s.miss = getattr(s, 'miss', 0) + int((~hit).sum())
        return O + D * b[:, None]
    def near(s, P, k=6):
        """pull points onto the skin along its normal"""
        P = np.atleast_2d(P).copy()
        for _ in range(k): P -= s.grad(P) * np.clip(s.f(P), -.05, .05)[:, None]
        return P
    # places seen from the side (y, z), from above (x, y), from the front (x, z), from behind (x, z)
    def _p(s, q, o, d): q = np.atleast_2d(np.array(q, float)); return s.cast(o(q), np.broadcast_to(np.array(d, float), (len(q), 3)))
    def S(s, q): return s._p(q, lambda q: np.stack([0 * q[:, 0], q[:, 0], q[:, 1]], 1), (1, 0, 0))
    def T(s, q): return s._p(q, lambda q: np.stack([q[:, 0], q[:, 1], 0 * q[:, 0] + .45], 1), (0, 0, 1))
    def F(s, q): return s._p(q, lambda q: np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1), (0, -1, 0))
    def B(s, q): return s._p(q, lambda q: np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1), (0, 1, 0))
    # flat maps to mesh in
    def fwd(s, ch, P):
        if ch == 'side': return P[:, 1:3].copy()
        if ch == 'body': return np.stack([P[:, 1], .9 * np.arctan2(P[:, 2] - s.ax, P[:, 0])], 1)
        c, A = s._eye(ch); d = unit(P - c); w = d @ A.T; k = 2 / (1 + np.maximum(w[:, 0], -.95)); return np.stack([w[:, 1] * k, w[:, 2] * k], 1) * .8
    def _eye(s, ch):
        """where the rays of a round map start, and its axes: ahead, across, up. 'flank' looks out sideways from the far side, so it sees a wing round both corners"""
        if ch == 'nose': return s.nc, np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])
        if ch == 'tail': return s.tc, np.array([[0, 1, 0], [1, 0, 0], [0, 0, 1.]])
        return np.array([-.9, ch[1], .62]), np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1.]])
    def inv(s, ch, q):
        if ch == 'side': return s.S(q)
        if ch == 'body': a = q[:, 1] / .9; return s.cast(np.stack([0 * a, q[:, 0], 0 * a + s.ax], 1), np.stack([np.cos(a), 0 * a, np.sin(a)], 1))
        c, A = s._eye(ch); w = q / .8; r2 = (w ** 2).sum(1); k = 4 / (4 + r2); d = np.stack([(4 - r2) / (4 + r2), w[:, 0] * k, w[:, 1] * k], 1) @ A; return s.cast(np.broadcast_to(c, d.shape), d, 3.9)

def obj(V, F, N, mat, node):
    """mesh with its own normals, no guessing"""
    me = bpy.data.meshes.new('m'); me.from_pydata(np.asarray(V).tolist(), [], [tuple(int(i) for i in f) for f in F]); me.materials.append(mat['m']); me.shade_smooth()
    if N is not None: me.normals_split_custom_set_from_vertices(np.asarray(N, float).tolist())
    o = bpy.data.objects.new(node, me); bpy.context.scene.collection.objects.link(o); PARTS.append(o); o['exact'] = 1; return o
def frame(sk, L, n=None):
    """for a closed line on the skin: normal and the way to the inside of the outline, longer in corners"""
    n = sk.grad(L) if n is None else n; e = unit(np.roll(L, -1, 0) - L); p = np.roll(e, 1, 0); a, b = unit(np.cross(n, p)), unit(np.cross(n, e)); m = unit(a + b); return n, m / np.maximum(.5, (m * b).sum(1))[:, None]
def turn(sk, L, want):
    """order the line so that it runs round its inside counter-clockwise (want=1) or clockwise, seen from outside"""
    c = L.mean(0); n = sk.grad(L).mean(0); a = np.cross(L - c, np.roll(L, -1, 0) - c).sum(0) @ n; return L if a * want > 0 else L[::-1]
def clean(L, d=.0015):
    k = np.linalg.norm(L - np.roll(L, 1, 0), axis=1) > d; return L[k]
def thin(L, tol, closed=True):
    """leave out the points of a line that do not change its shape"""
    L = np.asarray(L); n = len(L)
    def cut(a, b):
        if b <= a + 1: return []
        p, q = L[a], L[b % n]; e = q - p; l = np.linalg.norm(e); v = L[a + 1:b] - p; d = np.linalg.norm(v - np.outer(v @ e / l ** 2, e), axis=1) if l > 1e-9 else np.linalg.norm(v, axis=1); i = int(d.argmax()); return [] if d[i] < tol else cut(a, a + 1 + i) + [a + 1 + i] + cut(a + 1 + i, b)
    if not closed: return L[[0] + cut(0, n - 1) + [n - 1]]
    m = int(np.linalg.norm(L - L[0], axis=1).argmax()); k = [0] + cut(0, m) + [m] + cut(m, n); return L[k]
def panel(sk, loops, mat, node='body', ch='body', d=(.12, .06), gap=.004, r=.0035, depth=.018, off=0., back=None, lines=(), side=1, hem=True, flip=False, floor=None, keep=()):
    """sheet inside loops[0], open inside the others (closed 3D lines on the skin). gap: shut line, half on each side; depth: how far the edge is folded in; lines: extra lines the mesh must follow; side: 1 left, -1 right, 2 both (node ends in l / r)
    floor: {loop: width} a ledge under the gap; keep: closed lines (lamp openings) the ledge must stay out of"""
    if COARSE[0]:
        if flip: return
        loops = [l for i, l in enumerate(loops) if i == 0 or np.ptp(np.asarray(l), 0).max() > .16]; loops = [q if len(q) > 2 else l for l, q in ((l, thin(clean(np.asarray(l)), .007 if i == 0 else .006)) for i, l in enumerate(loops))]; hem, gap, lines, d = False, 0., (), (d[0] * 2.3, d[1] * 2.3)
    L = [turn(sk, clean(np.asarray(l)), 1 if i == 0 else -1) for i, l in enumerate(loops)]; V, N, F, rings = [], [], [], []; base = 0
    for i, l in enumerate(L):
        n, m = frame(sk, l); g = gap if not isinstance(gap, (list, tuple)) else gap[min(i, len(gap) - 1)]; dp = depth if not isinstance(depth, (list, tuple)) else depth[min(i, len(depth) - 1)]
        q = sk.near(l + m * (g / 2 + (r if hem else 0))); nq = sk.grad(q); rings.append((base, len(l))); V.append(q + nq * off); N.append(nq); base += len(l)
        L[i] = (l, n, m, g, dp, q)
    uv = [sk.fwd(ch, x[5]) for x in L]; sc = np.array(d); U = [u / sc for u in uv]; lo, hi = U[0].min(0), U[0].max(0); gx, gy = np.meshgrid(np.arange(lo[0] + .5, hi[0], 1.), np.arange(lo[1] + .5, hi[1], .87)); gx = gx + .5 * (np.arange(gx.shape[0]) % 2)[:, None]; q = np.stack([gx.ravel(), gy.ravel()], 1); pts = [np.zeros((0, 2))]; cons = []; cnt = base
    for ln in lines:
        u = sk.fwd(ch, np.asarray(ln)) / sc; ok = inpoly(u, U[0]) & ~np.any([inpoly(u, h) for h in U[1:]] or [np.zeros(len(u), bool)], 0) & (np.min(np.linalg.norm(u[:, None] - np.concatenate(U)[None], axis=2), 1) > .10); idx = np.cumsum(ok) - 1 + cnt; cons += [(int(idx[i]), int(idx[i + 1])) for i in range(len(u) - 1) if ok[i] and ok[i + 1]]; pts.append(u[ok]); cnt += int(ok.sum())
    lp = np.concatenate(pts)
    if len(q):
        ok = inpoly(q, U[0])
        for h in U[1:]: ok &= ~inpoly(q, h)
        q = q[ok]; ring = np.concatenate([np.concatenate(U)] + ([lp] if len(lp) else [])); dense_ = np.concatenate([np.concatenate([u, (u + np.roll(u, -1, 0)) / 2]) for u in U] + ([lp] if len(lp) else []))
        if len(q): q = q[np.min(np.linalg.norm(q[:, None] - dense_[None], axis=2), 1) > .52]
    A = np.concatenate(U + [lp, q]); edges = [(b + i, b + (i + 1) % n) for b, n in rings for i in range(n)] + cons
    vo, _, fo, ov, _, _ = geometry.delaunay_2d_cdt([Vector(p) for p in A], edges, [], 0, 1e-7, True); vo = np.array([tuple(v) for v in vo]); T = np.array(fo); c = vo[T].mean(1); ok = inpoly(c, U[0])
    for h in U[1:]: ok &= ~inpoly(c, h)
    T = T[ok]; src = np.array([o[0] if len(o) else -1 for o in ov]); K = len(vo); P3 = np.zeros((K, 3)); R3 = np.concatenate(V); inner = src >= base; P3[(src >= 0) & ~inner] = R3[src[(src >= 0) & ~inner]]; rest = inner | (src < 0)
    N3 = np.zeros((K, 3)); N3[(src >= 0) & ~inner] = np.concatenate(N)[src[(src >= 0) & ~inner]]
    if rest.any(): p = sk.inv(ch, vo[rest] * sc); nn = sk.grad(p); P3[rest] = p + nn * off; N3[rest] = nn
    fn = np.cross(P3[T[:, 1]] - P3[T[:, 0]], P3[T[:, 2]] - P3[T[:, 0]]); w = (fn * N3[T].sum(1)).sum(1) < 0; T[w] = T[w][:, ::-1]; Vs, Ns, Fs = [P3], [N3], T.tolist(); cnt = K
    if hem:
        for i, (l, n, m, g, dp, q) in enumerate(L):
            k = len(l); e = l + m * (g / 2); n0 = sk.grad(q); W = [(q + n0 * off, n0), (l + m * (g / 2 + r * .3) + n * (off - r * .3), unit(n - m)), (e + n * (off - r), -unit(m)), (e + n * (off - max(dp, r * 1.5)), -unit(m))]
            if floor and i in floor: W += [(e + n * (off - dp), n), (l - m * floor[i] + n * (off - dp), n)]
            for a, b in W: Vs.append(a); Ns.append(b)
            for a in range(len(W) - 1):
                if a == 3: continue
                sk_ = np.zeros(k, bool)
                if a == 4:
                    for z in keep: sk_ |= np.min(np.linalg.norm(l[:, None] - np.asarray(z)[None], axis=2), 1) < .034
                Fs += [(cnt + a * k + j, cnt + (a + 1) * k + j, cnt + (a + 1) * k + (j + 1) % k, cnt + a * k + (j + 1) % k) for j in range(k) if not (sk_[j] or sk_[(j + 1) % k])]
            cnt += len(W) * k
    Vs, Ns = np.concatenate(Vs), np.concatenate(Ns); Fs = np.array([f if len(f) == 4 else (*f, -1) for f in Fs])
    # faces must look the way their normals do
    a = Vs[Fs[:, 1]] - Vs[Fs[:, 0]]; b = Vs[Fs[:, 2]] - Vs[Fs[:, 0]]; w = (np.cross(a, b) * (Ns[Fs[:, 0]] + Ns[Fs[:, 1]] + Ns[Fs[:, 2]])).sum(1) < 0; W3 = Fs[:, 3] < 0; x = Fs[w & W3]; Fs[w & W3] = np.stack([x[:, 2], x[:, 1], x[:, 0], x[:, 3]], 1); x = Fs[w & ~W3]; Fs[w & ~W3] = x[:, ::-1]
    if flip: Ns = -Ns; W3 = Fs[:, 3] < 0; x = Fs[W3]; Fs[W3] = np.stack([x[:, 2], x[:, 1], x[:, 0], x[:, 3]], 1); x = Fs[~W3]; Fs[~W3] = x[:, ::-1]
    faces = [tuple(f[:3]) if f[3] < 0 else tuple(f) for f in Fs]; two(Vs, faces, Ns, mat, node, side)
def two(V, F, N, mat, node, side):
    if side in (1, 2): obj(V, F, N, mat, node + ('l' if side == 2 and node.endswith('_') or side == 2 and node[-2:] in ('_f', '_r') else ''))
    if side in (-1, 2): obj(V * FLIP, [f[::-1] for f in F], N * FLIP if N is not None else None, mat, node + ('r' if side == 2 and node.endswith('_') or side == 2 and node[-2:] in ('_f', '_r') else ''))
def both(node): return node.endswith('_') or node[-2:] in ('_f', '_r')

def band(sk, L, prof, mat, node='body', closed=False, side=2, caps=True, ang=40, n=None, m=None):
    """a moulding along a line on the skin; prof: (sideways, height), sideways is to the left of the walk seen from outside"""
    if COARSE[0]:
        if max(p[0] for p in prof) - min(p[0] for p in prof) < .0085: return
        L = thin(L, .006, closed); prof = [prof[0], prof[len(prof) // 2], prof[-1]]
    L = np.asarray(L); nn = sk.grad(L) if n is None else np.broadcast_to(np.array(n, float), L.shape)
    if closed: nn, mm = frame(sk, L, nn)
    else: e = np.gradient(L, axis=0); mm = unit(np.cross(nn, e))
    S = [[Vector(L[i] + mm[i] * a + nn[i] * h) for a, h in prof] for i in range(len(L))]
    if closed: S.append(S[0])
    for s in ((1,) if side == 1 else (-1,) if side == -1 else (1, -1)):
        kit.loft([[Vector((s * p.x, p.y, p.z)) for p in r] for r in S], mat, node + (('l' if s > 0 else 'r') if side == 2 and both(node) else ''), cap=caps and not closed, angle=ang)
def rail(sk, L, off=0.): L = np.asarray(L); return L + sk.grad(L) * off

# ---------- quick look: colours only, no baking ----------
def draft(path, colours):
    import json, struct; blob = b''; views, acc, mats, meshes, nodes = [], [], [], [], []; G = {}
    def put(a, ct, ty, mm=False):
        nonlocal blob; d = a.tobytes(); views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(d))); blob += d + b'\0' * (-len(d) % 4); x = dict(bufferView=len(views) - 1, componentType=ct, count=len(a), type=ty)
        if mm: x['min'], x['max'] = a.min(0).tolist(), a.max(0).tolist()
        acc.append(x); return len(acc) - 1
    for o in PARTS:
        me = o.data; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', T); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); nr = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', nr)
        G.setdefault((o.name.split('.')[0], me.materials[0].name), []).append((co.reshape(-1, 3)[vi[T]], nr.reshape(-1, 3)[T]))
    idx = {}
    for (nd, mn), L in G.items():
        if mn not in idx:
            b = MATS[mn]; idx[mn] = len(mats); q = next((x for x in b['m'].node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None).inputs
            if b['slot']: c, r, me_ = colours.get(mn, ((.2, .2, .2), .6, 0.)); mats.append(dict(name='Paint' if b['slot'] == 'Paint' else mn, doubleSided=True, pbrMetallicRoughness=dict(baseColorFactor=[*c, 1], roughnessFactor=r, metallicFactor=me_)))
            else:
                a = q['Alpha'].default_value; mats.append(dict(name=mn, doubleSided=True, pbrMetallicRoughness=dict(baseColorFactor=[*q['Base Color'].default_value[:3], a], roughnessFactor=q['Roughness'].default_value, metallicFactor=q['Metallic'].default_value)))
                if a < 1: mats[-1]['alphaMode'] = 'BLEND'
        P = np.concatenate([l[0] for l in L]); N = np.concatenate([l[1] for l in L]); y = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype('<f4'); meshes.append(dict(primitives=[dict(attributes=dict(POSITION=put(y(P), 5126, 'VEC3', True), NORMAL=put(y(N), 5126, 'VEC3')), material=idx[mn])])); nodes.append(dict(name=nd, mesh=len(meshes) - 1))
    j = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))]); t = json.dumps(j).encode(); t += b' ' * (-len(t) % 4)
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(blob)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(blob), 0x004E4942) + blob)
