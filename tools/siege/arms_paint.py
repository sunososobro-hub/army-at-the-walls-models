"""Paint for the first-person arms (used by arms.py): skin, worn cloth and leather, worked out per texel from the shape itself. All of it is made here, no outside pictures.
<<<<<<< HEAD
The game only shows vertex colours today, so arms.py also samples these pictures down to COLOR_0; `mods/tex/<name>.webp` is the full picture for when the game takes a map
=======
The game only shows vertex colours today, so arms.py also samples these pictures down to COLOR_0; `lowpoly/tex/<name>.webp` is the full picture for when the game takes a map
>>>>>>> origin/main
(then: map alone, no vertex colours, flipY off)."""
import os
import numpy as np
from scipy.ndimage import gaussian_filter, distance_transform_edt
from scipy.spatial import cKDTree

SIZE = 1024
lin1 = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, None) ** (1 / 2.4) - .055)
col = lambda h: lin1(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
bump = lambda x, c, w: np.exp(-((np.asarray(x) - c) / w) ** 2)
def mix(C, h, k): return C + ((col(h) if isinstance(h, str) else h) - C) * np.clip(k, 0, 1)[..., None]

def noise(P, f, seed=0, octaves=1):
    """smooth 3D value noise, about -1..1; P in metres, f in cells per metre"""
    P = np.asarray(P, float); out = np.zeros(P.shape[:-1]); amp = tot = 1.
    for o in range(octaves):
        q = P * f * 2 ** o + 71.3 * o + 13.7 * seed; i = np.floor(q).astype(np.int64); t = q - i; t = t * t * (3 - 2 * t); v = 0
        for c in range(8):
            d = np.array([c & 1, c >> 1 & 1, c >> 2]); k = i + d; h = (k[..., 0] * 73856093 ^ k[..., 1] * 19349663 ^ k[..., 2] * 83492791 ^ (seed * 9176 + 77)) & 0xffffffff
            h = (h ^ h >> 13) * 1274126177 & 0xffffffff; h = (h ^ h >> 16) / 0xffffffff * 2 - 1; v = v + h * np.prod(np.where(d, t, 1 - t), -1)
        out += amp * v; tot += amp if o else 0; amp *= .55
    return out / tot * 1.5

def cells(P, size, seed=0):
    """skin and hide grain: 0 inside a cell, 1 on the line between two; also a random number per cell"""
    P = P.reshape(-1, 3); rng = np.random.default_rng(seed); k = np.unique(np.floor(P / size).astype(int), axis=0); S = (k + rng.random((len(k), 3))) * size
    d, i = cKDTree(S).query(P, 2, workers=-1); return np.exp(-((d[:, 1] - d[:, 0]) / (size * .16)) ** 2), rng.random(len(S))[i[:, 0]]

def save(C, path, quality):
    from PIL import Image
    os.makedirs(os.path.dirname(path), exist_ok=True); Image.fromarray((np.clip(srgb(np.clip(C, 0, 1)), 0, 1) * 255 + .5).astype(np.uint8)).save(path, quality=quality, method=6); print(os.path.basename(path), os.path.getsize(path) // 1024, 'KB')

def fill(C, mask):
    """carry the colour past the island edges so smaller mips do not pick up the empty ground"""
    i = distance_transform_edt(~mask, return_indices=True)[1]; return C[i[0], i[1]]
def sample(C, mask, uv, sig):
    """picture blurred to about one vertex spacing, read at the vertices"""
    w = gaussian_filter(mask.astype(float), sig) + 1e-6; B = np.stack([gaussian_filter(C[..., k] * mask, sig) / w for k in range(3)], -1); n = len(C)
    x, y = np.clip(uv[:, 0] * n - .5, 0, n - 1.001), np.clip(uv[:, 1] * n - .5, 0, n - 1.001); i, j = x.astype(int), y.astype(int); u, v = (x - i)[:, None], (y - j)[:, None]
    return (B[j, i] * (1 - u) + B[j, i + 1] * u) * (1 - v) + (B[j + 1, i] * (1 - u) + B[j + 1, i + 1] * u) * v

# ---------------------------------------------------------------- hand
def unwrap(R, T, up):
    """two flat pieces, back and palm, laid out from the OPEN hand; returns uv per triangle corner"""
    import bpy, bmesh
    FN = np.cross(R[T[:, 1]] - R[T[:, 0]], R[T[:, 2]] - R[T[:, 0]]); FN /= np.linalg.norm(FN, axis=1)[:, None] + 1e-15; side = FN @ up; E = {}
    for f, t in enumerate(T):
        for a, b in ((0, 1), (1, 2), (2, 0)): E.setdefault((min(t[a], t[b]), max(t[a], t[b])), []).append(f)
    nb = [[] for _ in T]
    for v in E.values():
        if len(v) == 2: nb[v[0]].append(v[1]); nb[v[1]].append(v[0])
    for _ in range(12): side = np.array([.5 * s + .5 * np.mean(side[n]) if n else s for s, n in zip(side, nb)])
    lab = side > 0
    for _ in range(40):                                                         # drop small islands of the wrong side
        seen = -np.ones(len(T), int); comp = []
        for s in range(len(T)):
            if seen[s] < 0:
                q = [s]; seen[s] = len(comp); k = 0
                while k < len(q):
                    for m in nb[q[k]]:
                        if seen[m] < 0 and lab[m] == lab[s]: seen[m] = seen[s]; q.append(m)
                    k += 1
                comp.append(q)
        big = {l: max((c for c in comp if lab[c[0]] == l), key=len) for l in (True, False)}; bad = [c for c in comp if c is not big[lab[c[0]]]]
        if not bad: break
        for c in bad: lab[c] = ~lab[c]
    me = bpy.data.meshes.new('u'); me.from_pydata((R * 10).tolist(), [], T.tolist()); o = bpy.data.objects.new('u', me); bpy.context.scene.collection.objects.link(o); me.uv_layers.new()
    for e in me.edges: f = E[tuple(sorted(e.vertices))]; e.use_seam = bool(len(f) != 2 or lab[f[0]] != lab[f[1]])
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=.0); bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.array([l.uv[:] for l in me.uv_layers[0].data]).reshape(-1, 3, 2); bpy.data.objects.remove(o); area = lambda u: np.abs(np.linalg.det(np.stack([u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]], 1))) / 2; A3 = np.linalg.norm(np.cross(R[T[:, 1]] - R[T[:, 0]], R[T[:, 2]] - R[T[:, 0]]), axis=1) / 2
    for l in (True, False): i = lab == l; uv[i] *= (A3[i].sum() / area(uv[i]).sum()) ** .5 * (1 if l else .86)                                         # the palm is seen less: a little smaller
    best = (9,); q = 96; full = max(np.ptp(uv[lab].reshape(-1, 2), 0).max(), np.ptp(uv[~lab].reshape(-1, 2), 0).max()); turn = lambda u, a: (lambda v: v - v.reshape(-1, 2).min(0))(u @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]))
    def low(u): F, _ = raster(u / full * q / 256 * .98 + 3 / 256, 256); return distance_transform_edt(F < 0) < 1.6
    for a in np.radians(range(0, 180, 15)):                                                                                                               # fit the two pieces into the smallest square
        ua = turn(uv[lab], a); fa = np.fft.rfft2(low(ua), (512, 512)); sa = np.ptp(ua.reshape(-1, 2), 0) / full * q
        for b in np.radians(range(0, 360, 15)):
            ub = turn(uv[~lab], b); hit = np.fft.irfft2(fa * np.conj(np.fft.rfft2(low(ub), (512, 512))), (512, 512)) > .5; sb = np.ptp(ub.reshape(-1, 2), 0) / full * q; k = np.fft.fftfreq(512, 1 / 512); X, Y = np.meshgrid(k, k)
            sq = np.maximum(np.maximum(sa[0], X + sb[0]) - np.minimum(0, X), np.maximum(sa[1], Y + sb[1]) - np.minimum(0, Y)); sq[hit] = 1e9; j = np.unravel_index(sq.argmin(), sq.shape)
            if sq[j] / 100 < best[0]: best = (sq[j] / 100, a, b, X[j], Y[j])
    _, a, b, x, y = best; out = np.empty_like(uv); out[lab] = turn(uv[lab], a) / full * q; out[~lab] = turn(uv[~lab], b) / full * q + [x, y]; out -= out.reshape(-1, 2).min(0); out = out / out.max() * .984 + .008; print('uv', len(comp), 'pieces, fill', round(area(out).sum(), 2), 'flat', (area(out) < 1e-9).sum()); return out

def raster(uv, n):
    """for every texel: triangle number (-1 = none) and the three weights"""
    F = -np.ones((n, n), int); W = np.zeros((n, n, 3))
    for f, t in enumerate(uv * n - .5):
        lo, hi = np.maximum(np.floor(t.min(0)).astype(int) - 1, 0), np.minimum(np.ceil(t.max(0)).astype(int) + 2, n); x, y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); a, b, c = t; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9: continue
        w1 = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / d; w2 = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / d; w = np.stack([1 - w1 - w2, w1, w2], -1); m = w.min(-1) >= -.02
        s = (slice(lo[1], hi[1]), slice(lo[0], hi[0])); m &= (F[s] < 0) | (w.min(-1) > 0); F[s][m] = f; W[s][m] = w[m]
    return F, np.clip(W, 0, 1)

def skin(R, NR, ao, H):
    """R, NR: place and direction on the open hand; H: joints and frame from arms.hand"""
    loc, wrist, fwd, back = H['loc'], H['wrist'], H['fwd'], H['back']; uni = lambda v: v / np.linalg.norm(v)
    seg = lambda a, b: np.linalg.norm(R - a - np.clip((R - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)[:, None] * (b - a), axis=1)
    D = np.stack([np.min([seg(loc[f][i], loc[f][i + 1]) for i in range(3)], 0) for f in range(1, 6)]); own, best = D.argmin(0) + 1, D.min(0)
    n1, n2, n3, n4 = noise(R, 45, 1, 3), noise(R, 160, 2, 3), noise(R, 520, 3, 2), noise(R, 18, 4, 2); warp = R + np.stack([noise(R, 220, 5), noise(R, 220, 6), noise(R, 220, 7)], -1) * .0006
    bk = NR @ back; top = step(-.25, .45, bk); palm = 1 - top; along = (R - wrist) @ fwd; x = R[:, 0]; Z = lambda: np.zeros(len(R)); red, line, nail, grime, rim, pale = Z(), Z(), Z(), Z(), Z(), Z()
    for f in range(1, 6):
        J = loc[f]; m = (own == f) * step(.0175, .0135, best); ax = uni(np.cross(J[1] - J[0], J[3] - J[2])) if f == 1 else np.array([1., 0, 0])
        for i, wide in ((1, .0050), (2, .0038)):                                                     # finger joints: redder, with a fan of folds
            dr = uni(uni(J[i] - J[i - 1]) + uni(J[i + 1] - J[i])); s = (warp - J[i]) @ dr; u = uni(np.cross(dr, ax)); u = u * H['up'][f, i]; t = step(.05, .65, NR @ u) * m; sd = (R - J[i]) @ uni(np.cross(dr, u)); red += t * bump(s, 0, wide * 1.7) * .9; pale += t * bump(s, 0, wide * .55) * .35
            for q, c in enumerate(np.linspace(-1, 1, 7)): line += t * bump(s, c * wide * (1 + .25 * np.cos(sd * 260)) + .0004 * np.sin(q * 2.3 + f), .00021 + .00009 * (q % 2)) * (.85 - .35 * abs(c)) * (.75 + .5 * n2)
            lo = step(-.05, -.6, NR @ u) * m
            for c, k in ((0, 1.), (.0017, .5)): line += lo * bump(s, c, .00032) * k
            red += lo * bump(s, 0, .004) * .3
        dr = uni(J[3] - J[2]); L = np.linalg.norm(J[3] - J[2]); s = (R - J[2]) @ dr / L; ref = H['nail_up'] if f == 1 else back; side = uni(np.cross(ref, dr)); u = uni(np.cross(dr, side)); la = (R - J[2]) @ side; r = .0072 if f == 1 else .0052 if f == 5 else .0060
        e = ((np.abs(la) / r) ** 3.2 + (np.abs(s - .77) / .30) ** 3.2) ** (1 / 3.2); face = step(.05, .35, NR @ u) * (own == f); nl = step(1.0, .93, e) * face; nail = np.maximum(nail, nl); rim = np.maximum(rim, bump(e, 1.02, .055) * face)
        tip = nl * step(.93, .985, s); grime += tip * 1.1 + nl * step(.72, .98, e) * .35; pale += nl * bump(s, .52, .055) * .5; line += nl * .16 * np.clip(np.sin(la * 9000 + n2) * .5 + .2, 0, 1); red += (own == f) * step(.45, 1, s) * (1 - nl) * .55
        K = J[0]
        if f > 1:                                                                                      # knuckles
            ks = (warp - K) @ fwd; kx = x - K[0]; g = step(.1, .6, bk); kn = np.exp(-(kx / .0072) ** 2 - (ks / .0078) ** 2) * g; red += kn * .95; pale += np.exp(-(kx / .0032) ** 2 - (ks / .0035) ** 2) * g * .4; grime += kn * step(-.1, .9, n2) * .35
            for c in (-.0052, -.0030, -.0011, .0012, .0036): line += kn * bump(ks, c + .10 * kx + 9 * kx ** 2, .00028) * .75
            base = wrist[0] + (-.004, 0, .004, .008)[f - 2]; t = np.clip(along / .1, 0, 1); pale += bump(x, base + (K[0] - base) * t, .0016) * step(.03, .06, along) * step(.1, .085, along) * g * .22
    g = step(.3, .75, bk); vein = Z()
    for x0, w0, ph, a, b in ((.012, .006, .5, .012, .088), (-.012, .005, 2.2, .018, .084), (.002, .009, 4., .03, .07)): vein += bump(x + noise(R, 90, 9) * .0012, wrist[0] + x0 + w0 * np.sin(along * 75 + ph) * .5, .0015) * step(a, a + .012, along) * step(b, b - .015, along) * g
    for c0, k0, w in ((.082, -.25, .00042), (.068, .45, .00050)): line += step(-.35, -.7, bk) * bump((warp - wrist) @ fwd - c0 - k0 * x, 0, w) * (np.abs(x) < .036) * (own != 1) * .9
    cell, tone = cells(warp, .00115, 3); C = np.tile(col('#a57f66'), (len(R), 1)); C = mix(C, '#b88f78', palm * .85); C = mix(C, '#8d6549', step(.0, 1.1, n1) * top * .55); C = mix(C, '#bd977a', step(.0, 1.1, -n1) * .45); C = mix(C, '#a8584a', np.clip(red, 0, 1) * (.46 + .22 * n2)); C = mix(C, '#b86f5c', palm * step(.1, 1., n4 + .4 * n2) * .45)
    C = mix(C, '#6f6a63', vein * .34); C = mix(C, '#cba78c', np.clip(pale, 0, 1) * .55); fr = step(.55, .95, noise(R, 330, 12)) * step(.1, .8, n1 + .4) * top; C = mix(C, '#7d5640', fr * .16)
    C *= (1 + .10 * n3 + .09 * (tone - .5) - cell * (.17 * top + .08) * (1 - nail))[:, None]
    C = mix(C, '#bf9683', nail * .85); C = mix(C, '#d2b7a2', nail * np.clip(pale, 0, 1) * .6); C = mix(C, '#4a2c1f', rim * .75); C = mix(C, '#4b2b1e', np.clip(line, 0, 1) * .5)
    along_x = lambda a, b: (lambda p, q, r: (np.linalg.norm(r - p - np.clip((r - p) @ (q - p) / ((q - p) @ (q - p)), 0, 1)[:, None] * (q - p), axis=1), np.clip((r - p) @ (q - p) / ((q - p) @ (q - p)), 0, 1)))(np.array(a), np.array(b), np.stack([x - wrist[0], along], 1) + np.stack([noise(R, 260, 14), noise(R, 260, 15)], 1) * .00045)
    for a, b, w, kind in (((-.010, .056), (.007, .071), .00055, 0), ((.018, .036), (.022, .058), .00075, 1), ((-.020, .070), (-.016, .079), .0005, 0), ((.022, .074), (.017, .079), .00028, 0)):
        d, t = along_x(a, b); w = w * (.35 + 1.3 * np.sin(np.pi * np.clip(t, .06, .94))); k = np.exp(-(d / w) ** 2) * g; h = np.exp(-(d / (w * 4)) ** 2) * g                      # cuts: dark scab in sore skin; one old pale scar
        C = mix(C, '#96503f' if kind == 0 else '#8f6a55', h * (.38 if kind == 0 else .3)); C = mix(C, '#3d1712' if kind == 0 else '#d6b39c', k * (.92 if kind == 0 else .75) * (.8 + .3 * n3))
    K = loc[3][0]; sc = np.exp(-((x - K[0] + .003) / .0040) ** 2 - (((R - K) @ fwd - .002) / .0034) ** 2) * g * step(-.35, .5, noise(R, 750, 17, 2)); C = mix(C, '#6e241b', sc * .8)                             # skinned knuckle
    dirt = step(.05, 1.05, n1 * .5 + n2 * .55 + .35 * n4); grime += dirt * (.42 * top + .30 * palm) + step(.02, -.01, along) * .3 + np.clip(line, 0, 1) * .25; C = mix(C, '#4b3627', np.clip(grime, 0, 1) * (.62 + .2 * n3)); C = mix(C, '#8d7a62', step(.5, 1.2, noise(R, 70, 21, 3)) * top * .28)
    occ = np.clip(.16 + .84 * ao ** .85, 0, 1); return C * np.stack([occ ** .85, occ, occ ** 1.1], 1)

def paint_hand(R, NR, ao, T, H, path):
    """returns uv per corner and one linear colour per vertex; writes the picture"""
    up = H['back']; uv = unwrap(R, T, up); n = SIZE; F, W = raster(uv, n); m = F >= 0; t = T[F[m]]; w = W[m]; g = lambda a: np.einsum('nk,nk...->n...', w, a[t]); N = g(NR); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    C = np.zeros((n, n, 3)); C[m] = skin(g(R), N, g(ao), H); save(fill(C, m), path, 74); c = sample(C, m, uv.reshape(-1, 2), 1.6); V = np.zeros((len(R), 3)); k = np.zeros(len(R)); np.add.at(V, T.reshape(-1), c); np.add.at(k, T.reshape(-1), 1); V /= k[:, None]; g = V.mean(1, keepdims=True); return uv, np.clip(V * (g / .17) ** .22, 0, 1)     # vertices only: a little more light and dark

# ---------------------------------------------------------------- forearm
ROWS = dict(sleeve=(6, 286), leather=(298, 700), gap=(712, 730), strap0=(742, 790), strap1=(802, 850), cuff=(862, 990), bits=(1002, 1020))   # strips of the picture, top to bottom; across = once round the arm
BITS = dict(lace0=(.02, .16), lace1=(.18, .32), knot0=(.34, .48), knot1=(.50, .64), lining=(.66, .80), wrist=(.82, .98))
class Arm:
    """picture of the forearm, painted strip by strip; the shapes hand over their fold heights"""
    def __init__(self, seam, length, lace, straps):
        self.C, self.V, self.mask, self.plain = np.zeros((SIZE, SIZE, 3)), np.zeros((SIZE, SIZE, 3)), np.zeros((SIZE, SIZE), bool), False; self.seam, self.length, self.lace, self.straps = seam, length, lace, straps; self.rng = np.random.default_rng(11)
        x = (np.arange(SIZE) + .5) / SIZE; y = (np.arange(8) - 4) / 8
        for k, (u0, u1) in BITS.items():
            a, b = ROWS['bits']; n0, n1 = int(u0 * SIZE) - 4, int(u1 * SIZE) + 4; X, Y = np.meshgrid(np.arange(n0, n1) / SIZE * .27, np.arange(a - 5, min(b + 3, SIZE)) / 3800); P = np.stack([X, Y, 0 * X], -1); v = (np.arange(a - 5, min(b + 3, SIZE)) - (a + b) / 2)[:, None] / ((b - a) / 2)
            c = {'lace0': '#92805f', 'lace1': '#77664b', 'knot0': '#4b3524', 'knot1': '#3e2a1c', 'lining': '#4a4234', 'wrist': '#8a6852'}[k]; C = np.tile(col(c), X.shape + (1,)); tw = np.sin(X * 2 * np.pi / .0042 + v * 2.2) * .5 + .5 if 'lace' in k else .6
            C *= ((.62 + .5 * tw) * (1 - .45 * np.abs(v) ** 3) * (1 + .22 * noise(P, 700, 31, 2)))[..., None]; s = slice(a - 5, min(b + 3, SIZE)); self.C[s, n0:n1] = self.V[s, n0:n1] = C; self.mask[s, n0:n1] = True
    def uv(self, strip, frac, v):
        """frac: 0..1 round the arm; v: 0..1 across the strip"""
        a, b = ROWS[strip]; return np.stack([np.broadcast_to(frac, np.shape(v)) if np.ndim(v) else frac, (a + np.asarray(v) * (b - a)) / SIZE], -1)
    def bit(self, k, t, v): u0, u1 = BITS[k]; a, b = ROWS['bits']; return np.stack([u0 + (u1 - u0) * np.asarray(t, float), np.full(np.shape(t), (a + v * (b - a)) / SIZE)], -1)
    def strip(self, name, a0, span, y0, y1, rad, fold, kind, over=5):
        r0, r1 = ROWS[name]; rows = np.arange(r0 - over, r1 + over); A, Y = np.meshgrid(a0 + (np.arange(SIZE) + .5) / SIZE * span, y0 + (rows + .5 - r0) / (r1 - r0) * (y1 - y0)); f = fold(A, np.clip(Y, min(y0, y1), max(y0, y1))); r = rad(Y); S = Y * self.length
        P = np.stack([r * np.sin(A), S, r * np.cos(A)], -1); d = np.angle(np.exp(1j * (A - self.seam))); self.mask[rows] = True
        for self.plain, out in ((False, self.C), (True, self.V)): out[rows] = getattr(self, kind)(A, Y, S, P, f, d, r)                       # V: no lines finer than the vertices, stronger light and dark
    def weave(self, A, S, P, pitch, r):
        """plain weave of uneven hand-spun thread: brightness and which thread lies on top"""
        n = np.round(2 * np.pi * r.mean() / pitch); w = noise(P, 260, 41) * .35; i, j = A / (2 * np.pi) * n + w, S / pitch + noise(P, 260, 42) * .35; ii, jj = np.floor(i), np.floor(j); fi, fj = i - ii, j - jj; on = (ii.astype(int) + jj.astype(int)) % 2 == 0
        R1, R2 = np.random.default_rng(5).random(4096), np.random.default_rng(6).random(4096); slub = lambda q, R, along: R[(q.astype(int) * 7) % 4096] + .5 * noise(np.stack([q * .37, along * 90, 0 * q], -1), 1, 43); th = np.where(on, slub(ii, R1, S), slub(jj, R2, A * r)); prof = np.where(on, np.sin(np.pi * fi) ** .7 * (.55 + .45 * np.sin(np.pi * fj)), np.sin(np.pi * fj) ** .7 * (.55 + .45 * np.sin(np.pi * fi))); return prof, th
    def cloth(self, A, Y, S, P, f, d, r):
        f = .86 * np.tanh(1.35 * np.clip(f, 0, 1)); prof, th = self.weave(A, S, P, .00105, r); fine = step(.4, -.05, -Y - .0) if Y.mean() < 0 else np.ones_like(Y); n1, n2, n3 = noise(P, 38, 51, 3), noise(P, 140, 52, 3), noise(P, 900, 53)
        C = np.tile(col('#3a4a66'), A.shape + (1,)); C = mix(C, '#22314c', step(.55, .05, f) * .8); C = mix(C, '#6f8094', step(.45, 1., f + .22 * n2) * .72); C = mix(C, '#8795a0', step(.80, 1.15, f + .28 * n2) * .30); C = mix(C, '#53626f', step(.1, 1., n1) * .5)          # indigo washed thin on the ridges
        k = .55 * np.where(Y < .1, .45, 1.); C *= ((1 - k) + k * (.45 + .95 * prof) + .17 * (th - .6) + .06 * n3)[..., None]; C = mix(C, '#6a5640', step(.25, 1.15, n1 * .6 + n2 * .6 + .15) * (.12 if self.plain else .40)); C = mix(C, '#2c2822', step(.55, 1.1, noise(P, 75, 54, 3)) * (.1 if self.plain else .38))               # mud and old stains
        C *= (.42 + .58 * step(-.05, .55, f))[..., None]; C = C * 1.12 if not self.plain else np.clip(C.mean(axis=(0, 1)) * [.94, 1.02, 1.08] + (C - C.mean(axis=(0, 1))) * 1.2, .002, 1) * 1.35; return C * (1 - .55 * bump(Y, .082, .016) - .5 * bump(Y, .388, .010))[..., None]
    def cuffs(self, A, Y, S, P, f, d, r):
        C = self.cloth(A, Y, S, P, f, d, r); prof, th = self.weave(A, S, P, .0009, r); edge = step(.4385, .4395, Y + .0006 * noise(P, 300, 61)); L = np.tile(col('#8f866f'), A.shape + (1,)) * (.45 + .6 * prof + .2 * (th - .6))[..., None]; L = mix(L, '#5b4a36', step(-.2, 1., noise(P, 120, 62, 3)) * .6); L *= (.6 + .4 * step(0, .6, f))[..., None]
        C = C * (1 - edge)[..., None] + L * edge[..., None]; stitch = bump(Y, .4362, .0007) * step(.10, .22, np.abs(((A * r / .0036) % 1) - .5)) * (0 if self.plain else 1); C = mix(C, '#8d866f', stitch * .7); C = mix(C, '#3f3226', step(.426, .447, Y + .012 * noise(P, 90, 63, 2)) * (.12 if self.plain else .30)); return C * (1 - .45 * bump(Y, .4392, .0011))[..., None]    # hem: undyed tape, whip-stitched, grubby
    def hide(self, A, Y, S, P, f, d, r, strap=False):
        cl, tone = cells(P * [1, 1, 1], .0021, 7); cl, tone = cl.reshape(A.shape), tone.reshape(A.shape); n1, n2, n3 = noise(P, 34, 71, 3), noise(P, 120, 72, 3), noise(P, 800, 73, 2)
        C = np.tile(col('#523a28' if not strap else '#3f2a1c'), A.shape + (1,)); C = mix(C, '#38261a', step(.0, 1., n1) * .7); C = mix(C, '#6d5039', step(.0, 1.1, -n1 + .3 * n2) * .6); C = mix(C, '#86694d', step(.55, 1.15, np.clip(f, 0, 1) * .55 + .45 * n2 + .2 * n3) * .7)                 # dry, rubbed high spots
        C *= (1 - .30 * cl * step(-.6, .5, n2) + .10 * (tone - .5) + .09 * n3)[..., None]; ed = Y.min(), Y.max(); rng = self.rng; X = np.angle(np.exp(1j * (A - self.seam - np.pi))) * r
        if self.plain: return np.clip(C.mean(axis=(0, 1)) + (C - C.mean(axis=(0, 1))) * 1.5, .004, 1) * .92
        for _ in range(11 if not strap else 4):                                                                                                                                       # scratches: a pale line with a dark side
            a, s = rng.uniform(-np.pi, np.pi) * r.mean(), rng.uniform(S.min(), S.max()); t = rng.normal(1.0, .6); l = rng.uniform(.006, .026); w = rng.uniform(.00016, .0004); q = np.array([np.cos(t), np.sin(t)]); u = (X - a) * q[0] + (S - s) * q[1]; v = (S - s) * q[0] - (X - a) * q[1] + .0008 * np.sin(u * 160); k = step(l / 2, l / 3, np.abs(u)); C = mix(C, '#b0967a', np.exp(-(v / w) ** 2) * k * .42); C = mix(C, '#22160e', np.exp(-((v - 2 * w) / w) ** 2) * k * .5)
        return C
    def bracer(self, A, Y, S, P, f, d, r):
        C = self.hide(A, Y, S, P, f, d, r); X = d * r; g = .13 * r
        for y0, sg in ((.074, 1), (.386, -1)): t = (Y - y0) * sg * self.length; C = mix(C, '#96785a', bump(t, .0010, .0016) * (.55 + .4 * noise(P, 200, 81, 2)) * (0 if self.plain else 1)); C *= (1 - .45 * bump(t, .0050, .0008))[..., None]; C = mix(C, '#a08a68', (0 if self.plain else 1) * bump(t, .0050, .00050) * step(.14, .26, np.abs((A * r / .0050) % 1 - .5)) * .6)      # worn rims, a row of stitches
        t = np.abs(X) - g; C = mix(C, '#8d7052', bump(t, .0008, .0014) * (.25 if self.plain else .7)); C *= (1 - .4 * step(.0004, -.0006, t))[..., None]
        for y in () if self.plain else self.lace:                                                                                                                                                          # lace holes, pulled oval, dark ring
            for sg in (-1, 1): h = np.hypot((d - sg * .30) * r * .8, (Y - y) * self.length); C = mix(C, '#7d6247', bump(h, .0036, .0012) * .5); C = mix(C, '#140d08', step(.0027, .0018, h) * .95)
        for y in self.straps: C *= (1 - .55 * step(.0125, .0010, np.abs(Y - y) * self.length - .0055))[..., None]
        for y in (.100, .165, .200, .262, .300, .355): C *= (1 - .30 * bump(Y + .010 * np.sin(A * 2 + y * 60) + .004 * noise(P, 150, 83), y, .0022) * step(-.3, .6, noise(P, 60, int(y * 1000))))[..., None]                                                                       # bend creases
        C = mix(C, '#7b6a53', step(.35, 1.2, noise(P, 60, 84, 3) + .1) * .42); C = mix(C, '#24180f', step(.6, 1.2, noise(P, 48, 85, 3)) * .5); return C
    def belt(self, A, Y, S, P, f, d, r):
        C = self.hide(A, Y, S, P, .5 + 0 * f, d, r, True); y = self.straps[0] if abs(Y.mean() - self.straps[0]) < .05 else self.straps[1]; t = .012 - np.abs(Y - y); C = mix(C, '#8a6d4f', bump(t, .0010, .0018) * (.2 if self.plain else .7)); C *= (1 - .5 * step(0, -.002, t))[..., None]; C *= (1 - .35 * bump(t, .0048, .0009))[..., None]; return mix(C, '#7b6a53', step(.4, 1.2, noise(P, 90, 86, 3)) * .35)
    def shadow(self, A, Y, S, P, f, d, r): prof, th = self.weave(A, S, P, .0011, r); C = np.tile(col('#26344d'), A.shape + (1,)) * (.5 + .6 * prof)[..., None]; return C * (.35 + .65 * step(.14, .05, np.abs(d)))[..., None]
    def finish(self, uv, path): C = fill(self.C, self.mask); save(C, path, 78); return sample(fill(self.V, self.mask), np.ones_like(self.mask), uv, 4.)
