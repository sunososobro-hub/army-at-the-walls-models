"""Grey slate stones and a driftwood trunk, second round (ticket 97).
  python3 tools/nature/riverside.py <out folder> [name]
A dense shape is made first; every distance version (full, _mid, _far) then gets its own closed mesh, its own
unwrap and its own bake from the dense one. The first round shared one unwrap between them, which tore black holes.
Needs: pip install bpy scikit-image scipy opencv-python-headless. tools/offroad/kit.py is only read, not changed."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'offroad'))
from kit import *
import cv2
from scipy import ndimage as ND
from scipy.spatial import cKDTree
from skimage import measure

# ---------- noise ----------
def vn(p, seed=0):
    """smooth value noise, -1..1, p (..., 3)"""
    t = np.random.default_rng(seed).uniform(-1, 1, (32, 32, 32)).astype(np.float32); i = np.floor(p).astype(int); f = (p - i).astype(np.float32); f = f * f * (3 - 2 * f); i &= 31; j = (i + 1) & 31; r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + t[(j if a else i)[..., 0], (j if b else i)[..., 1], (j if c else i)[..., 2]] * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
    return r
def fbm(p, seed=0, o=4, g=.5): return sum(vn(p * 2.03 ** k + 7.3 * k, seed + k) * g ** k for k in range(o))
sstep = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)

# ---------- dense shapes ----------
def slate_rock(box, seed, vox, dip, bed, sides, worn, breaks, cuts, ragged, groove):
    """a stack of beds. Each bed has its own broken outline; upper beds break away and leave steps; then the river rounds it.
    box: (x0, x1, y0, y1, height). dip: normal of the beds. bed: thickness range. sides: joint planes (angle, distance 0..1, lean).
    breaks: (level 0..1, angle, distance): beds above that level are gone beyond the line. cuts: (angle, rise, distance) worn corners"""
    R = np.random.default_rng(seed); x0, x1, y0, y1, H = box; c = np.array([(x0 + x1) / 2, (y0 + y1) / 2, 0]); h = np.array([(x1 - x0) / 2, (y1 - y0) / 2, H]); m = 4 * vox; D = max(2 * h[0], 2 * h[1], H)
    ax = [np.arange(-h[0] * 1.3 - m, h[0] * 1.3 + m, vox), np.arange(-h[1] * 1.3 - m, h[1] * 1.3 + m, vox), np.arange(-m, H + m, vox)]; P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).astype(np.float32); n = unit(dip)
    warp = fbm(P * 1.6 / D, seed, 2) * .020 * D; s = P @ n.astype(np.float32) + warp
    E = [s.min() - 1e-3]
    while E[-1] < s.max(): E.append(E[-1] + R.uniform(*bed) * (2.2 if R.random() < .22 else 1))
    E = np.array(E); k = np.clip(np.searchsorted(E, s) - 1, 0, len(E) - 2); K = len(E) - 1; near = np.minimum(s - E[k], E[k + 1] - s)
    d = np.full(s.shape, -9., np.float32); lev = lambda t: int(np.clip(np.searchsorted(E, np.quantile(s[(P[..., 2] > 0) & (P[..., 2] < H)], t)), 1, K - 1))
    for q, (a, dist, lean) in enumerate(sides):
        a = math.radians(a); v = unit((math.cos(a), math.sin(a), lean)); r = dist * math.hypot(h[0] * math.cos(a), h[1] * math.sin(a)); walk = np.zeros(K)
        for i in range(1, K): walk[i] = walk[i - 1] * .55 + R.normal(0, ragged) * D
        d = np.maximum(d, P @ v.astype(np.float32) - r + np.maximum(walk, -.02 * D).astype(np.float32)[k])
    for i, (t, a, dist) in enumerate(breaks):
        a = math.radians(a); v = np.array((math.cos(a), math.sin(a), .12), np.float32); r = dist * math.hypot(h[0] * math.cos(a), h[1] * math.sin(a)); jit = R.uniform(0, 1.6 * ragged * D, K).astype(np.float32); jit += np.clip(np.arange(K) - lev(t), 0, 9).astype(np.float32) * .010 * D
        d = np.maximum(d, np.where(k >= lev(t), P @ v - r + jit[k] + (vn(P * 3.3 / D + i * 5, seed + 80 + i) * .05 + vn(P * 9 / D, seed + 90 + i) * .015) * D, -9))
    for i, (a, e, dist) in enumerate(cuts): a, e = math.radians(a), math.radians(e); v = np.array((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); r = dist * np.linalg.norm(v * h) + v[2] * 0; d = np.maximum(d, P @ v.astype(np.float32) - r + vn(P * 4 / D, seed + 100 + i) * .012 * D + (R.normal(0, ragged * .45, K) * D).astype(np.float32)[k])
    q3 = P.copy(); q3[..., 2] += k * 3.7; d += vn(q3 * 9 / D, seed + 20) * ragged * .8 * D + vn(P * 22 / D, seed + 21) * ragged * .22 * D
    d = np.maximum(d, P[..., 2] - H * .995)
    hv = R.random(K); d += (groove * D * np.exp(-(near / (.0045 * D)) ** 2) * (.25 + .75 * hv[k]) * sstep(vn(P * 5 / D, seed + 30), -.5, .35)).astype(np.float32)
    d += (vn(np.stack([s * 95 / D, P[..., 0] * 3 / D, P[..., 1] * 3 / D], -1), seed + 51) * .0030 * D + fbm(P * 30 / D, seed + 52, 2) * .0035 * D).astype(np.float32)
    ck = abs(vn(P * np.array([4.5, 4.5, 1.2]) / D, seed + 40)); d += (.012 * D * np.exp(-(ck / .018) ** 2) * sstep(vn(P * 2.5 / D, seed + 41), .05, .35)).astype(np.float32)
    d = np.maximum(d, -P[..., 2]); d = ND.gaussian_filter(np.clip(d, -6 * vox, 6 * vox), worn)
    for i in (0, -1): d[i] = d[:, i] = d[:, :, i] = 6 * vox
    lab, cnt = ND.label(d < 0)
    if cnt > 1: big = np.bincount(lab.ravel())[1:].argmax() + 1; d[(lab != big) & (d < 0)] = vox
    V, F, _, _ = measure.marching_cubes(d, 0, spacing=(vox,) * 3); V = V + np.array([a[0] for a in ax]); V = V - np.array([(V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 1].min() + V[:, 1].max()) / 2, V[:, 2].min()])
    V0 = V.copy(); V = V * (2 * h[0] / np.ptp(V[:, 0]), 2 * h[1] / np.ptp(V[:, 1]), H / np.ptp(V[:, 2])) + c
    S = V0 @ n + fbm(V0 * 1.6 / D, seed, 2) * .020 * D; kk = np.clip(np.searchsorted(E, S) - 1, 0, K - 1); tone = R.random(K)[kk]; thin = vn(np.stack([S * 95 / D, V0[:, 0] * 1.5 / D, V0[:, 1] * 1.5 / D], 1), seed + 50) * .5 + .5
    # quartz: a few flat sheets that swell, pinch out and stop
    vein = np.zeros(len(V))
    for i in range(2): vv = unit(R.normal(0, 1, 3) * (1, 1, .5)); w = .0065 * D * np.clip(vn(V0 * 3.2 / D + i * 9, seed + 60 + i) - .02, 0, 1) * 1.5; dd = abs(V0 @ vv - R.uniform(-.18, .30) * D + fbm(V0 * 5 / D, seed + 70 + i, 3) * .022 * D); vein = np.maximum(vein, sstep(w - dd, -.0012 * D, .0012 * D) * (w > .0004 * D))
    return V, F[:, ::-1], np.stack([tone, thin, vein], 1), D

def dense(V, F, A, name='dense'):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, len(F) * 3, 3, dtype=np.int32)); me.update(calc_edges=True)
    a = me.attributes.new('A', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([A, np.ones((len(A), 1))], 1).astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True] * len(F)); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    vol = np.einsum('ij,ij->i', V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum()
    if vol < 0: me.flip_normals()
    return o

def rgb(g, name='A'): x = g.n('ShaderNodeAttribute', attribute_name=name); s = g.n('ShaderNodeSeparateColor'); g.L.new(x.outputs['Color'], s.inputs[0]); return s.outputs
def slate_mat(D, dip, wetline, light=1.):
    def fn(g, c, r, me, b):
        tone, thin, vein = rgb(g); k = 1 / D; n = lambda s, d=6, ro=.6: g.noise(s * k, d, ro); sp = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, sp.inputs[0]); z = sp.outputs[2]; L = lambda *v: tuple(x * light for x in v)
        fine = n(60, 8, .7); blot = n(4, 5); up = g.n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); g.L.new(g.nrm, up.inputs[0]); up.inputs[1].default_value = tuple(unit(dip)); face = g.step(up.outputs['Value'], .55, .88)
        lam = g.m('ADD', g.m('MULTIPLY', tone, .5), g.m('MULTIPLY', thin, .5)); c = g.mix(g.step(lam, .15, .85), L(.036, .041, .047), L(.175, .182, .183))
        c = g.mix(g.m('MULTIPLY', face, .55), c, g.mix(g.step(blot, .35, .65), L(.070, .077, .084), L(.158, .163, .162)))                # split faces: even, silky
        c = g.mix(g.m('MULTIPLY', g.step(n(26, 7, .66), .54, .70), .30), c, L(.25, .255, .25)); c = g.mix(g.m('MULTIPLY', g.step(n(7, 7, .68), .53, .68), .50), c, (.160, .112, .066))      # chips, iron stain
        bv = g.n('ShaderNodeBevel', samples=6); bv.inputs[0].default_value = .012 * D; d = g.n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); g.L.new(bv.outputs[0], d.inputs[0]); g.L.new(g.nrm, d.inputs[1]); c = g.mix(g.m('MULTIPLY', g.step(d.outputs['Value'], .985, .90), .38), c, L(.30, .305, .30))   # rubbed arrises
        c = g.mix(g.m('MULTIPLY', vein, .72), c, g.mix(fine, (.36, .35, .32), (.55, .54, .51)))
        r = g.m('ADD', .40, g.m('MULTIPLY', fine, .34), clamp=True); r = g.m('SUBTRACT', r, g.m('MULTIPLY', face, -.06))
        wob = g.m('MULTIPLY', g.m('SUBTRACT', n(5, 6), .5), .30 * wetline); q = g.m('ADD', z, wob); wet = g.step(q, wetline * 1.12, wetline * .80); c = g.mix(g.m('MULTIPLY', wet, .85), c, (.42, .42, .44), 'MULTIPLY'); r = g.m('SUBTRACT', r, g.m('MULTIPLY', wet, .22), clamp=True)
        mud = g.m('MULTIPLY', g.step(g.m('ADD', q, g.m('MULTIPLY', g.m('SUBTRACT', fine, .5), .5 * wetline)), wetline * .62, wetline * .10), .62); c = g.mix(mud, c, g.mix(fine, (.085, .070, .050), (.170, .145, .108))); r = g.m('ADD', r, g.m('MULTIPLY', mud, .30), clamp=True)
        b = g.m('ADD', g.m('MULTIPLY', thin, .0035 * D), g.m('MULTIPLY', fine, .0045 * D)); b = g.m('ADD', b, g.m('MULTIPLY', n(190, 4, .7), .0005 * D)); return c, r, 0., b
    return surface('slate', (.15, .16, .17), .5, fn=fn)

def trunk(P, r0, r1, seed, vox, broken=0., bark=0., flare=0., knots=0):
    """one limb round the line P: grain ridges with a slow twist, drying cracks, bark left in patches, a splintered end.
    Returns points, faces and per point (along the grain, bark, end grain, crack)"""
    R = np.random.default_rng(seed); P = np.array(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = L[-1]; nr = max(8, int(T / vox)); na = max(10, int(2 * math.pi * r0 / vox)); t = np.linspace(0, T, nr)
    from scipy.interpolate import CubicSpline
    C = CubicSpline(L, P)(t); D = np.gradient(C, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); U = np.zeros_like(D); u = np.cross(D[0], (0, 0, 1)); u = np.cross(D[0], (1, 0, 0)) if np.linalg.norm(u) < .1 else u
    for i, d in enumerate(D): u = u - d * (u @ d); u /= np.linalg.norm(u); U[i] = u
    S = np.cross(D, U); a = np.linspace(0, 2 * math.pi, na, endpoint=False); TT, AA = np.meshgrid(t, a, indexing='ij'); tw = AA + TT * .55 + R.uniform(0, 6); x = TT / T; r = r0 + (r1 - r0) * x ** .85 + flare * r0 * np.exp(-TT / (1.6 * r0))
    c3 = lambda k, l, o=0: np.stack([np.cos(tw) * k + o, np.sin(tw) * k + o, TT * l], -1)
    wav = .07 * vn(c3(1.1, 3.1 / max(.35, r0 * 7)), seed) + .045 * vn(c3(2.6, 1.6), seed + 1); ridge = vn(c3(7, 1.3, 5), seed + 2) * .022 + vn(c3(15, 2.2, 9), seed + 3) * .012
    ck = np.exp(-(abs(vn(c3(2.4, 1.15, 3), seed + 4)) / .035) ** 2) * sstep(vn(c3(1.5, 2.3, 8), seed + 5), -.05, .35); bk = sstep(fbm(c3(1.5, 3.4, 11), seed + 6, 4) + bark - 1 + .25 * np.sin(tw), -.02, .03) if bark else 0 * TT
    plate = abs(vn(c3(5.5, 9, 2), seed + 7)); rr = r * (1 + wav + (ridge - .17 * ck) * (1 - bk)) + bk * (.0085 - .006 * np.exp(-(plate / .14) ** 2) + .002 * fbm(c3(9, 40), seed + 8, 2))
    for _ in range(knots): kt, ka = R.uniform(.12, .85) * T, R.uniform(0, 6.28); g = np.hypot((TT - kt) / (r0 * .42), np.angle(np.exp(1j * (AA - ka))) * r / (r0 * .36)); rr = rr + r0 * (.16 * np.exp(-(g - .9) ** 2 / .12) - .10 * np.exp(-g ** 2 / .3)); ck = np.maximum(ck, .8 * np.exp(-g ** 2 / .35))
    tt = TT.copy()
    if broken: sp = np.clip(vn(np.stack([np.cos(a) * 2.6, np.sin(a) * 2.6, a * 0], -1), seed + 9) * .5 + .5 + .35 * vn(np.stack([np.cos(a) * 9, np.sin(a) * 9, a * 0], -1), seed + 10), 0, 1); tt = TT - broken * sp[None] * sstep(x, 1 - 2.2 * broken / T, 1) * 1.0
    ci = np.stack([np.interp(tt, t, C[:, k]) for k in range(3)], -1); V = ci + (U[:, None] * np.cos(AA)[..., None] + S[:, None] * np.sin(AA)[..., None]) * rr[..., None]; A = np.stack([TT, bk, 0 * TT, ck], -1); V = [V.reshape(-1, 3)]; A = [A.reshape(-1, 4)]; n = nr
    F = lambda i, j: [((i * na + k), (i * na + (k + 1) % na), (j * na + (k + 1) % na), (j * na + k)) for k in range(na)]; Q = [q for i in range(nr - 1) for q in F(i, i + 1)]
    for end, row in ((-1, 0), (1, nr - 1)):       # close both ends; a broken one goes in and out in long splinters
        ring = V[0].reshape(nr, na, 3)[row]; mid = ring.mean(0); last = row
        for q in (.86, .7, .52, .34, .17, .03):
            p = mid + (ring - mid) * q
            if broken and end > 0: p = p + D[-1] * (broken * .75 * (vn(np.stack([np.cos(a) * q * 5, np.sin(a) * q * 5, a * 0 + q], -1), seed + 12) - .25) * (1 - q ** 6) * min(1, q * 4))[:, None]
            V.append(p); A.append(np.stack([a * 0 + t[row], a * 0, a * 0 + 1, a * 0], -1)); Q += F(last, n); last = n; n += 1
        Q.append(tuple(last * na + k for k in range(na)))
    return np.concatenate(V), Q, np.concatenate(A)

def driftwood():
    """the trunk of the first round (same line, same branches) with a root foot, bark coming off, cracks and torn ends"""
    R = np.random.default_rng(6); B = []; vox = .0055
    def limb(p, d, L, r0, r1, depth, bend, **k):
        P = [p]; n = max(5, int(L / .13))
        for i in range(n): d = (d + Vector(R.normal(0, bend, 3)) + Vector((0, 0, -.02 * depth))).normalized(); q = P[-1] + d * L / n; q.z = max(q.z, r1 + .01); P.append(q)
        B.append(trunk(P, r0, r1, 100 + len(B) * 17, vox if r0 > .04 else vox * .6, **k)); return P
    T = limb(Vector((-1.35, 0, .13)), Vector((1, .08, .02)), 2.7, .145, .062, 0, .055, broken=.17, bark=.95, flare=.30, knots=3)
    for i, a, L in ((6, .9, .95), (10, -1.1, .8), (13, .7, 1.05), (16, -.7, .6), (18, .5, .7)): d = Vector((.75, math.sin(a), .55 + .3 * R.random())).normalized(); Q = limb(T[i], d, L, .056, .017, 1, .13, broken=.05, bark=.62, flare=.55); limb(Q[len(Q) // 2], (d + Vector((.2, -.8 * a, .3))).normalized(), L * .5, .022, .008, 1, .16, broken=.03)
    for i in range(7): a = i * 2 * math.pi / 7 + .3; limb(T[0] + Vector((.13, 0, 0)), Vector((-.75, math.cos(a), math.sin(a) * .8 + .2)).normalized(), .39 + .24 * R.random(), .078 * (.75 + .5 * R.random()), .020, 0, .22, broken=.06, flare=.35, bark=.5)
    os_ = []; VV = []; AA = []
    for V, Q, A in B: me = bpy.data.meshes.new('l'); me.from_pydata(V.tolist(), [], Q); me.update(); o = bpy.data.objects.new('l', me); bpy.context.scene.collection.objects.link(o); os_.append(o); VV.append(V); AA.append(A)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in os_]; bpy.context.view_layer.objects.active = os_[0]; bpy.ops.object.join(); o = bpy.context.object; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = .005; bpy.ops.object.modifier_apply(modifier='r'); m = o.modifiers.new('t', 'TRIANGULATE'); bpy.ops.object.modifier_apply(modifier='t'); me = o.data
    V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); F = np.empty(len(me.polygons) * 3, np.int32); me.loops.foreach_get('vertex_index', F); F = F.reshape(-1, 3)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    lab = connected_components(coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(len(V),) * 2))[1]; big = np.bincount(lab).argmax(); F = F[lab[F[:, 0]] == big]; use = np.unique(F); V = V[use]; F = np.searchsorted(use, F)
    A = np.concatenate(AA)[cKDTree(np.concatenate(VV)).query(V)[1]]
    lo, hi = np.array((-1.7752, -.4582, -.0493)), np.array((1.4945, 1.2226, .8097)); V = (V - V.min(0)) / np.ptp(V, 0) * (hi - lo) + lo; bpy.data.objects.remove(o); o = dense(V, F, A[:, 1:]); print('  stretch', np.round(np.ptp(np.concatenate(VV), 0) / (hi - lo), 2))
    def fn(g, c, r, me, b):
        bark, end, crack = rgb(g); n = g.noise; sp = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, sp.inputs[0]); fib = n(42, 7, .72, stretch=(.06, 1, 1)); fib2 = n(130, 4, .7, stretch=(.05, 1, 1)); blot = n(3.4, 6, .62); fine = n(70, 6, .7)
        c = g.mix(g.step(fib, .32, .66), (.115, .092, .068), (.330, .292, .238)); c = g.mix(g.m('MULTIPLY', g.step(blot, .42, .64), .60), c, g.mix(g.step(fib, .3, .7), (.115, .112, .104), (.270, .265, .245))); c = g.mix(g.m('MULTIPLY', g.step(n(5, 5, .65), .58, .72), .45), c, (.200, .118, .062))
        c = g.mix(end, c, g.mix(g.step(fib2, .3, .7), (.150, .098, .055), (.400, .300, .195))); c = g.mix(g.m('MULTIPLY', crack, .88), c, (.020, .015, .010))
        bc = g.mix(g.step(n(24, 7, .7), .36, .66), (.030, .022, .016), (.120, .092, .068)); bc = g.mix(g.m('MULTIPLY', g.step(n(9, 6, .7), .55, .68), .55), bc, (.075, .085, .045)); c = g.mix(bark, c, bc)
        r = g.m('ADD', .52, g.m('MULTIPLY', fine, .36), clamp=True); q = g.m('ADD', sp.outputs[2], g.m('MULTIPLY', g.m('SUBTRACT', n(6, 6), .5), .14)); wet = g.step(q, .17, .06); c = g.mix(g.m('MULTIPLY', wet, .8), c, (.46, .43, .40), 'MULTIPLY'); r = g.m('SUBTRACT', r, g.m('MULTIPLY', wet, .18)); mud = g.m('MULTIPLY', g.step(q, .06, .0), .6); c = g.mix(mud, c, (.115, .096, .070))
        wood = g.m('SUBTRACT', 1., bark); b = g.m('ADD', g.m('MULTIPLY', g.m('MULTIPLY', fib, wood), .010), g.m('MULTIPLY', fib2, .0022)); b = g.m('ADD', b, g.m('MULTIPLY', g.m('MULTIPLY', n(24, 7, .7), bark), .014)); return c, r, 0., b
    return o, surface('drift', (.3, .26, .2), .85, fn=fn)

# ---------- distance versions ----------
def low_of(H, tris, angle, name):
    o = H.copy(); o.data = H.data.copy(); bpy.context.scene.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; n = len(o.data.polygons)
    for goal in (tris * 12, tris):
        if n > goal: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = (goal - .5) / n; bpy.ops.object.modifier_apply(modifier='d'); n = len(o.data.polygons)
    co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); b = np.array(H.bound_box); lo, hi = b.min(0), b.max(0); co = (co - co.min(0)) / np.ptp(co, 0) * (hi - lo) + lo; o.data.vertices.foreach_set('co', co.astype(np.float32).ravel()); o.data.update()      # same outer size at every distance
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges); bmesh.ops.triangulate(bm, faces=bm.faces); bad = sum(1 for e in bm.edges if len(e.link_faces) != 2); bm.to_mesh(o.data); bm.free(); me = o.data; me.name = name
    if 'A' in me.attributes: me.attributes.remove(me.attributes['A'])
    me.materials.clear(); me.materials.append(surface('low', (.5, .5, .5))['m']); a = me.attributes.new('nid', 'INT', 'FACE'); o['names'] = json.dumps([name]); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle)); print('  open edges', bad); return o
def bake_from(H, J, hm, stem, size, cage, ao, q, uvang=55, dull=1.):
    s = bpy.context.scene; me = J.data; me.uv_layers.new(name='UVMap'); bpy.ops.object.select_all(action='DESELECT'); J.select_set(True); bpy.context.view_layer.objects.active = J
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(uvang), island_margin=0, area_weight=.4, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=2.5 / size, rotate=True, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    H.select_set(True); s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = ao; low = MATS['low']; res = {}
    for k, src, kind, sp in (('c', 'c', 'EMIT', 8), ('r', 'r', 'EMIT', 4), ('n', 'full', 'NORMAL', 8), ('ao', 'full', 'AO', 48)):
        I = bpy.data.images.new(k, size, size, alpha=True, float_buffer=True); I.colorspace_settings.name = 'Non-Color'; s.cycles.samples = sp; hm['g'].L.new(hm[src], hm['out']); low['img'].image = I
        bpy.ops.object.bake(type=kind, margin=8 if size > 200 else 4, use_clear=True, use_selected_to_active=True, use_cage=True, cage_extrusion=cage, max_ray_distance=0.); A = np.empty(size * size * 4, np.float32); I.pixels.foreach_get(A); res[k] = A.reshape(size, size, 4)[::-1, :, :3].copy(); bpy.data.images.remove(I)
    N = res['n']; hole = N.sum(2) < .05; print('  empty texels', round(float(hole.mean()), 3)); N[hole] = (.5, .5, 1)
    a = res['ao'].mean(2); c = np.clip(res['c'], 0, 1) * (.55 + .45 * a[..., None]) * dull; fill = c[~hole].mean(0); c[hole] = fill; c = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055); orm = np.dstack([a, np.clip(res['r'][..., 1], .04, 1), 0 * a]); orm[hole] = (1, .6, 0)
    for t, x, qq in (('c', c, q), ('n', N, q + 1), ('orm', orm, q - 6)): cv2.imwrite(f'{W}/{stem}_{t}.jpg', np.clip(x[..., ::-1] * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, qq])
    low['img'].image = None; H.select_set(False)

ROCKS = dict(  # box in build space (y = - glTF z), measured from the first round so nothing moves in the game
    slate_boulder=dict(box=(-.619, 1.035, -.584, .593, .9005), seed=5, vox=.0075, dip=(.42, .16, 1), bed=(.030, .080), worn=1.35, ragged=.013, groove=.006,
        sides=((8, .90, .10), (68, .86, .16), (128, .84, .05), (186, .88, .22), (243, .84, .10), (300, .88, .16)), breaks=((.62, 20, .30), (.82, 250, .05)), cuts=((335, 48, .74), (160, 52, .80), (75, 42, .82))),
    slate_slab=dict(box=(-.575, .743, -.445, .385, .3143), seed=11, vox=.0052, dip=(.07, -.05, 1), bed=(.016, .042), worn=1.25, ragged=.012, groove=.005,
        sides=((12, .92, .10), (72, .90, .16), (133, .80, -.05), (185, .92, .12), (250, .90, .14), (318, .78, .05)), breaks=((.45, 5, .55), (.66, 240, .30), (.84, 150, .15)), cuts=((20, 40, .88), (200, 45, .90))),
    slate_shard=dict(box=(-.216, .215, -.170, .166, .1318), seed=24, vox=.0019, dip=(.16, .10, 1), bed=(.008, .020), worn=1.35, ragged=.013, groove=.005,
        sides=((28, .82, .10), (95, .90, .20), (152, .74, .0), (212, .90, .16), (285, .86, .10)), breaks=((.55, 330, .35),), cuts=((30, 45, .80), (215, 50, .86))))
LOD = dict(  # triangles, texture size, picture quality
    slate_boulder=((1640, 1024, 88), (696, 512, 88), (112, 256, 86)), slate_slab=((1040, 1024, 87), (496, 512, 84), (70, 256, 84)), slate_shard=((388, 512, 86), (198, 256, 87), (26, 128, 80)), driftwood=((2590, 1024, 88), (698, 512, 90), (178, 256, 88)))

def make(name, out):
    reset()
    if name in ROCKS: K = ROCKS[name]; V, F, A, D = slate_rock(**K); H = dense(V, F, A); hm = slate_mat(D, K['dip'], K['box'][4] * .30); cage, ao, ang = .035 * D, .22 * D, 48
    else: H, hm = driftwood(); cage, ao, ang = .022, .25, 60
    H.data.materials.append(hm['m']); print(name, 'dense', len(H.data.polygons), flush=True)
    if '--look' in sys.argv:
        z = .45 * np.array(H.dimensions)[2]; R_ = np.linalg.norm(H.dimensions); P = []
        for i, (a, e) in enumerate(((-70, 15), (40, 45), (190, 15), (-70, 60))): a, e = math.radians(a), math.radians(e); m = np.array(H.bound_box).mean(0); look(f'{W}/l{i}.jpg', tuple(m + np.array((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * R_ * 1.7), tuple(m), (560, 400), 36, 16); P.append(cv2.imread(f'{W}/l{i}.jpg'))
        cv2.imwrite(f'{out}/look_{name}.jpg', np.vstack([np.hstack(P[:2]), np.hstack(P[2:])])); return
    for (tris, size, q), sfx in zip(LOD[name], ('', '_mid', '_far')):
        J = low_of(H, tris, ang, name); far = sfx == '_far'; bake_from(H, J, hm, name + sfx, size, cage * (1.8 if far else 1), ao, q); write(f'{out}/{name}{sfx}.glb', J, name + sfx); bpy.data.objects.remove(J)

if __name__ == '__main__':
    for n in LOD:
        if len(sys.argv) < 3 or sys.argv[2] == n: make(n, sys.argv[1])
