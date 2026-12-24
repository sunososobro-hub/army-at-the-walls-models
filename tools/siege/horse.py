"""The envoys' horse: horse_body.glb and horse_leg.glb. Run: python3 tools/siege/horse.py [out folder]
Needs numpy, scipy, scikit-image, fast-simplification.
Body and leg are carved as a distance field (muscles = blended cones), cut down to a triangle budget, and take their normals from the full-detail field.
The game puts ONE leg file under all four corners (pivot y .82, x +-.17, z +-.58, swings +-.45 rad), so shoulder/forearm and thigh/gaskin belong to the body and
the leg only holds what looks alike front and back: one main joint (knee in front, hock behind), cannon, fetlock with feather, pastern, hoof.
Tack is a guess for 228 AD (推測): low padded saddle on a felt blanket, breast strap, crupper, bit with cheek bars. No stirrups: no evidence for them yet."""
import json, math, os, struct, sys
import numpy as np
import fast_simplification
from skimage.measure import marching_cubes

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '../../games/army-at-the-walls/mods')
RND = np.random.default_rng(228)
lin = lambda h: np.array([((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)])
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
COAT, BLACK, TAN, SKIN, HAIR = lin('#754c30'), lin('#2a201a'), lin('#94683f'), lin('#3a2d27'), lin('#211a16')
LEATHER, FELT, TRIM, PAD, BRONZE = lin('#4a2f1f'), lin('#7a2a22'), lin('#7d5f35'), lin('#5b3a26'), lin('#94763f')

# ---- distance field ----
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def ell(p, c, r): q = p - np.array(c); r = np.array(r); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / r ** 2, axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
def cone(p, a, ra, b, rb, sx=1):
    """rounded cone; sx squeezes it sideways"""
    q = p - np.array(a); d = np.subtract(b, a).astype(float); q = q * [1 / sx, 1, 1]; d[0] /= sx; t = np.clip(q @ d / (d @ d), 0, 1)
    return (np.linalg.norm(q - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)) * min(1, sx + .15)

def body(p):
    x = np.abs(p[..., 0]); q = np.stack([x, p[..., 1], p[..., 2]], -1)
    d = ell(q, (0, 1.05, .10), (.274, .300, .60))
    for f, k in [(ell(q, (0, 1.115, -.30), (.205, .235, .44)), .10), (ell(q, (0, 1.145, -.55), (.215, .222, .33)), .08), (ell(q, (0, 1.03, .55), (.18, .25, .26)), .08),
                 (cone(q, (0, 1.30, .50), .075, (0, 1.305, .14), .05, .75), .09),                              # withers
                 (cone(q, (0, 1.20, .60), .25, (0, 1.69, 1.045), .145, .56), .10), (cone(q, (0, 1.03, .72), .17, (0, 1.42, .93), .13, .62), .12),                               # neck
                 (cone(q, (0, 1.33, .52), .10, (0, 1.80, 1.10), .07, .60), .08), (cone(q, (0, 1.70, 1.05), .135, (0, 1.785, 1.17), .11, .66), .05), # crest, throat
                 (cone(q, (.055, 1.62, 1.08), .05, (.10, 1.18, .72), .055), .05),                               # long neck muscle
                 (cone(q, (.105, 1.30, .45), .06, (.165, 1.05, .73), .078), .045), (cone(q, (.165, 1.05, .73), .072, (.17, .93, .56), .078), .035), # shoulder blade, upper arm
                 (cone(q, (.145, 1.15, .45), .06, (.17, .93, .53), .078), .035), (ell(q, (.075, .99, .78), (.085, .10, .09)), .035),   # triceps, breast
                 (cone(q, (.17, .92, .555), .083, (.17, .785, .578), .062), .05),                                 # forearm
                 (cone(q, (.12, 1.21, -.42), .11, (.165, .95, -.42), .092), .05), (cone(q, (.10, 1.20, -.70), .115, (.155, .92, -.655), .088), .05), # thigh front and back
                 (cone(q, (.15, 1.10, -.55), .11, (.165, .93, -.54), .10), .05), (cone(q, (.168, .90, -.545), .098, (.17, .785, -.582), .064), .05), # stifle, gaskin
                 (cone(q, (.155, 1.285, -.33), .035, (.13, 1.27, -.42), .035), .05)]:                           # point of the hip
        d = smin(d, f, k)
    for f, k in [(cone(q, (.250, 1.20, .60), .022, (.262, .99, .64), .020), .03), (cone(q, (.285, 1.14, -.57), .034, (.262, .90, -.575), .026), .035), # grooves: shoulder/triceps, thigh
                 (cone(q, (.128, 1.55, 1.13), .014, (.178, 1.17, .90), .024), .03), (ell(q, (.262, 1.10, -.27), (.045, .11, .07)), .09), (ell(q, (0, .885, .90), (.020, .08, .045)), .03), (cone(q, (.24, 1.36, .60), .03, (.255, 1.12, .84), .018), .04)]: # jugular, flank, breast line
        d = smax(d, -f, k)
    h = cone(q, (0, 1.825, 1.225), .088, (0, 1.70, 1.42), .078, .80)                                             # head
    for f, k in [(cone(q, (.036, 1.712, 1.235), .086, (.022, 1.63, 1.42), .044, .75), .028), (cone(q, (0, 1.70, 1.42), .072, (0, 1.578, 1.60), .052, .74), .03),
                 (cone(q, (0, 1.782, 1.40), .030, (0, 1.625, 1.63), .022), .03), (ell(q, (0, 1.568, 1.645), (.053, .056, .068)), .03), (ell(q, (0, 1.518, 1.605), (.034, .034, .052)), .018),
                 (ell(q, (.062, 1.775, 1.345), (.024, .026, .036)), .022), (cone(q, (.066, 1.70, 1.35), .010, (.050, 1.635, 1.47), .007), .018), (ell(q, (.038, 1.578, 1.668), (.021, .026, .026)), .015)]:
        h = smin(h, f, k)
    for f, k in [(ell(q, (.060, 1.578, 1.688), (.013, .017, .012)), .010), (ell(q, (.085, 1.768, 1.352), (.012, .012, .018)), .012), (cone(q, (.055, 1.533, 1.665), .004, (.052, 1.548, 1.56), .003), .010), (ell(q, (.078, 1.70, 1.47), (.02, .03, .07)), .04)]:
        h = smax(h, -f, k)
    return smin(d, h, .045)

def leg(p):
    q = p.copy(); y = p[..., 1]
    d = cone(q, (0, .045, .0), .050, (0, -.12, .004), .052, .98)
    for f, k in [(cone(q, (0, -.12, .004), .052, (0, -.31, .008), .033, .92), .02), (cone(q, (.018, -.05, .022), .030, (.012, -.25, .020), .018), .02), (cone(q, (0, -.05, -.024), .036, (0, -.27, -.018), .018), .02),
                 (ell(q, (0, -.365, .010), (.040, .050, .038)), .025), (ell(q, (0, -.335, -.030), (.017, .030, .028)), .018), (ell(q, (0, -.352, .036), (.026, .032, .014)), .015), # joint, point behind, front plate
                 (cone(q, (0, -.41, .007), .029, (0, -.60, .006), .0245, .92), .02), (cone(q, (0, -.40, -.022), .014, (0, -.61, -.022), .013), .008),      # cannon, tendon
                 (ell(q, (0, -.632, .004), (.034, .034, .036)), .02), (ell(q, (0, -.645, -.026), (.020, .034, .018)), .02),                               # fetlock, feather
                 (cone(q, (0, -.64, .006), .030, (0, -.725, .026), .036), .02), (cone(q, (0, -.650, -.026), .020, (0, -.705, -.014), .014), .02)]:
        d = smin(d, f, k)
    for s in (-1, 1): d = smax(d, -ell(q, (s * .042, -.50, -.010), (.017, .085, .007)), .012)                       # groove between bone and tendon
    t = np.clip((-.725 - y) / .075, 0, 1); hx, hz0, hz1 = .040 + .018 * t, -.030 - .008 * t, .056 + .0316 * t          # hoof
    cz = (hz0 + hz1) / 2; hz = (hz1 - hz0) / 2; r = np.sqrt((p[..., 0] / hx) ** 2 + ((p[..., 2] - cz) / hz) ** 2)
    hoof = np.maximum((r - 1) * np.minimum(hx, hz) * .9, np.maximum(-.7989 - y, y + .722))
    return smax(smin(d, hoof, .006), -.7989 - y, .001)

def grad(f, p, e=1.5e-3):
    return unit(np.stack([f(p + np.eye(3)[i] * e) - f(p - np.eye(3)[i] * e) for i in range(3)], -1))
def carve(f, lo, hi, step, tris, keep=None):
    ax = [np.arange(a, b + step, step) for a, b in zip(lo, hi)]; D = np.stack([f(np.stack(np.meshgrid([x], ax[1], ax[2], indexing='ij'), -1))[0] for x in ax[0]])
    v, t, _, _ = marching_cubes(D, 0, spacing=(step,) * 3); v = v + np.array(lo)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; n = np.cross(b - a, c - a)
    if (n * grad(f, (a + b + c) / 3)).sum() < 0: t = t[:, ::-1]
    if keep is not None: t = t[keep((a + b + c) / 3)]
    u, inv = np.unique(t, return_inverse=True); v, t = v[u], inv.reshape(-1, 3)
    v, t = fast_simplification.simplify(v.astype(np.float32), t.astype(np.int32), target_count=tris, agg=3); v = v.astype(float)
    for _ in range(3): g = grad(f, v); v -= g * np.clip(f(v), -.006, .006)[:, None]
    return v, t, grad(f, v)
def shade(f, p, n, reach=(.02, .05, .10), k=.75):
    """darker in folds, a little lighter on the swell of a muscle"""
    hollow = sum(np.clip(1 - f(p + n * r) / r, 0, 1) for r in reach) / len(reach); H = 8e-3
    lap = sum(f(p + np.eye(3)[i] * H) + f(p - np.eye(3)[i] * H) for i in range(3)) / H ** 2 - 6 * f(p) / H ** 2                 # curvature: + ridge, - groove
    return (1 - k * np.clip(hollow, 0, 1)) * (1 + .30 * np.tanh((lap - 8) / 14))

# ---- mesh parts ----
class Parts:
    def __init__(s): s.V, s.N, s.C, s.T, s.n = [], [], [], [], 0
    def add(s, v, n, c, t):
        v = np.asarray(v, float); s.V.append(v); s.N.append(unit(np.asarray(n, float))); s.C.append(np.broadcast_to(c, v.shape).astype(float)); s.T.append(np.asarray(t, int).reshape(-1, 3) + s.n); s.n += len(v)
    def grid(s, P, col, nrm=None, out=None, close=False):
        """rows x columns of points; out: a point the surface faces away from (per row or single), or a direction field"""
        P = np.asarray(P, float); R, C = P.shape[:2]; idx = np.arange(R * C).reshape(R, C); T = []
        for i in range(R - 1):
            for j in range(C - 1): a, b, c, d = idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]; T += [(a, b, c), (a, c, d)]
        T = np.array(T); v = P.reshape(-1, 3); fn = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]); o = np.broadcast_to(out, P.shape).reshape(-1, 3)
        if (fn * o[T[:, 0]]).sum() < 0: T = T[:, ::-1]; fn = -fn
        if nrm is None:
            nn = np.zeros_like(v); [np.add.at(nn, T[:, k], fn) for k in range(3)]
            if close: nn = nn.reshape(R, C, 3); e = nn[:, 0] + nn[:, -1]; nn[:, 0] = nn[:, -1] = e; nn = nn.reshape(-1, 3)
            nrm = nn
        col = np.asarray(col, float); s.add(v, np.asarray(nrm, float).reshape(-1, 3), col.reshape(-1, 3) if col.ndim == 3 else col, T[np.linalg.norm(fn, axis=1) > 1e-10])
    def tube(s, path, rad, n, col, sq=None):
        path = np.asarray(path, float); rad = np.broadcast_to(rad, len(path)); d = unit(np.gradient(path, axis=0)); up = np.array([1., 0, 0]) if abs(d[len(d) // 2][0]) < .8 else np.array([0, 1., 0])
        u = unit(up - (d @ up)[:, None] * d); w = np.cross(d, u); a = 2 * np.pi * np.arange(n + 1) / n; O = np.cos(a)[None, :, None] * u[:, None] * (sq or 1) + np.sin(a)[None, :, None] * w[:, None]
        s.grid(path[:, None] + O * rad[:, None, None], col, None, O, True)
    def save(s, path, name, box, uv):
        V, N, C, T = np.concatenate(s.V), np.concatenate(s.N), np.concatenate(s.C), np.concatenate(s.T); lo, hi = V.min(0), V.max(0); print(name, len(T), 'triangles', len(V), 'vertices', lo.round(3), hi.round(3), 'was', box)
        assert (np.abs(hi - lo - np.subtract(box[1], box[0])) < .05 * np.subtract(box[1], box[0])).all(), 'outer size moved more than 5%'
        U = uv(V); arr = [V.astype('<f4'), N.astype('<f4'), U.astype('<f4'), np.clip(C, 0, 1).astype('<f4'), T.ravel().astype('<u2')]; bv, off = [], 0
        for i, a in enumerate(arr): bv.append({'buffer': 0, 'byteOffset': off, 'byteLength': a.nbytes, 'target': 34963 if i == 4 else 34962}); off += (a.nbytes + 3) // 4 * 4
        A = [{'bufferView': i, 'componentType': 5126, 'count': len(V), 'type': t} for i, t in enumerate(['VEC3', 'VEC3', 'VEC2', 'VEC3'])] + [{'bufferView': 4, 'componentType': 5123, 'count': T.size, 'type': 'SCALAR'}]
        A[0]['min'], A[0]['max'] = arr[0].min(0).tolist(), arr[0].max(0).tolist()
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege/horse.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}], 'materials': [{'name': 'Paint', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 1}}],
             'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2, 'COLOR_0': 3}, 'material': 0, 'indices': 4}]}], 'accessors': A, 'bufferViews': bv, 'buffers': [{'byteLength': off}]}
        js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); B = b''.join(a.tobytes() + b'\0' * (-a.nbytes % 4) for a in arr)
        with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + off) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', off, b'BIN\0') + B)
# the hide square of the game's texture sheet, between its two stitched seams
UVB = lambda V: np.stack([.545 + (V[:, 2] + 1.14) / 2.87 * .405, .68 + (V[:, 1] - .59) / 1.49 * .118], -1)
UVL = lambda V: np.stack([.58 + (V[:, 2] + .07) * .75, .675 + (V[:, 1] + .8) / .9 * .125], -1)

def push(f, c, dirs, off):
    """from inside point c along each direction to where the field equals off"""
    c = np.broadcast_to(np.asarray(c, float), dirs.shape); t = np.zeros(dirs.shape[:-1]); 
    lo, hi = np.zeros_like(t), np.full_like(t, .6)
    for _ in range(22): m = (lo + hi) / 2; i = f(c + dirs * m[..., None]) < off; lo, hi = np.where(i, m, lo), np.where(i, hi, m)
    return c + dirs * lo[..., None]
def snap(f, p, off):
    p = np.asarray(p, float).copy()
    for _ in range(12): p -= grad(f, p) * (f(p) - off)[..., None] * .8
    return p
def resample(P, n):
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, P[:, i]) for i in range(3)], -1)
def strap(M, f, pts, n, w, off=.009, col=LEATHER, both=True):
    P = resample(pts, 60); P = snap(f, P, off); P = snap(f, resample(P, n), off); d = unit(np.gradient(P, axis=0)); g = grad(f, P); s = unit(np.cross(d, g)); rows = np.stack([P - s * w / 2 - g * off * 1.3, P - s * w / 2, P + s * w / 2, P + s * w / 2 - g * off * 1.3], 1)
    nr = np.stack([unit(g - s * .9), unit(g - s * .35), unit(g + s * .35), unit(g + s * .9)], 1); c = np.broadcast_to(col, rows.shape) * np.array([.55, 1, 1, .55])[None, :, None]
    for m in ((1, -1) if both else (1,)): F = np.array([m, 1, 1]); M.grid(rows * F, c, nr * F, g[:, None] * F)
    return P, g
def stud(M, p, n, r, col=BRONZE, h=.35, k=6):
    n = unit(np.asarray(n, float)); u = unit(np.cross(n, [0, 1, .3])); w = np.cross(n, u); a = 2 * np.pi * np.arange(k) / k; O = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
    for m in (1, -1) if abs(p[0]) > .01 else (1,): F = np.array([m, 1, 1]); M.add(np.r_[[p + n * r * h], p + O * r] * F, np.r_[[n], n * .5 + O] * F, np.r_[[col * 1.15], np.tile(col * .8, (k, 1))], [((0, 1 + i, 1 + (i + 1) % k) if m > 0 else (0, 1 + (i + 1) % k, 1 + i)) for i in range(k)])

def make_body():
    M = Parts(); TH = math.radians(112)
    def edge(z): return TH - .10 * ss(.10, .34, np.abs(z - .0))
    hidden = lambda p: (np.abs(p[:, 2] - .0) < .27) & (np.arctan2(np.abs(p[:, 0]), p[:, 1] - 1.08) < TH - .28)
    v, t, n = carve(body, (-.32, .60, -.95), (.32, 1.95, 1.78), .008, 2760, lambda p: ~hidden(p))
    x, y, z = v.T; c = np.tile(COAT, (len(v), 1)); mix = lambda c, k, w: c * (1 - w[:, None]) + k * w[:, None]
    wob = .5 + .25 * np.sin(z * 9 + y * 5) + .25 * np.sin(y * 13 - z * 4 + np.abs(x) * 9)
    c = mix(c, TAN, .75 * ss(-.15, -.75, n[:, 1]) * ss(1.0, .3, z)); c = mix(c, TAN, .5 * ss(.12, .0, np.abs(z + .28)) * ss(1.2, 1.0, y)); c = mix(c, COAT * .62, .6 * ss(.5, 1, n[:, 1])); c *= (.90 + .2 * wob)[:, None]
    hz = z + (1.70 - y) * .35; c = mix(c, SKIN, .85 * ss(1.58, 1.70, hz) * (z > 1.3))
    eye = np.linalg.norm((v - np.array([0, 1.768, 1.350])) * [0, 1, .8], axis=1); c = mix(c, SKIN * .8, .8 * ss(.045, .018, eye) * (np.abs(x) > .04)); c *= shade(body, v, n)[:, None]
    M.add(v, n, c, t)
    # eyes, ears
    for s in (1, -1):
        F = np.array([s, 1, 1]); a = np.linspace(0, 2 * np.pi, 9); E0 = np.array([.0665, 1.768, 1.350]); od = unit(np.array([1, .12, .22])); u = unit(np.cross(od, [0, 1, -.75])); w = np.cross(od, u)
        R = np.stack([E0 + od * h + (np.cos(a)[:, None] * u * r * 1.25 + np.sin(a)[:, None] * w * r) for h, r in ((.002, .023), (.015, .015), (.0195, .0005))]); M.grid(R * F, lin('#120d0a'), unit(R - E0 + od * .004) * F, od * F)
        a = np.linspace(0, 2 * np.pi, 7)[:-1]; nc = np.array([.047, 1.586, 1.690]); nn = grad(body, nc[None])[0]; u = unit(np.cross(nn, [0, 1, .5])); w = np.cross(nn, u); ring = snap(body, nc + np.cos(a)[:, None] * u * .010 + np.sin(a)[:, None] * w * .017, .0025); ce = snap(body, nc[None], .0028)
        M.add(np.r_[ce, ring] * F, np.tile(nn * F, (7, 1)), np.r_[[SKIN * .1], np.tile(SKIN * .25, (6, 1))], [(0, 1 + i, 1 + (i + 1) % 6)[::1 if s * np.cross(ring[1] - ring[0], ce[0] - ring[0]) @ nn > 0 else -1] for i in range(6)])
        b, tip = np.array([.050, 1.865, 1.195]), np.array([.066, 2.068, 1.232]); ax = unit(tip - b); fr = unit(np.array([.42, -.15, 1])); fr = unit(fr - ax * (fr @ ax)); sd = np.cross(ax, fr); rows = []
        for q, r in ((0, .030), (.28, .040), (.62, .031), (.88, .012), (1, .002)): rows.append([b + (tip - b) * q + sd * r * math.sin(g) - fr * r * .75 * math.cos(g) for g in np.radians([-150, -75, 0, 75, 150])])
        rows = np.array(rows); cen = b + (tip - b) * np.array([0, .28, .62, .88, 1])[:, None]; o = rows - cen[:, None]; cc = np.broadcast_to(COAT, rows.shape) * np.array([.8, .9, .85, .5, .35])[:, None, None]; M.grid(rows * F, cc, None, o * F)
        inn = np.stack([rows[:, 0], cen - fr * .012, rows[:, 4]], 1); M.grid(inn * F, np.broadcast_to(np.stack([TAN * .8, SKIN * .45, TAN * .8]), inn.shape), None, fr * F)
    # felt blanket with a woven border, folded edge
    zs = np.array([-.315, -.285, -.18, -.06, .06, .18, .285, .315]); K = 15; rows, nr, col = [], [], []
    for z0 in zs:
        lim = float(edge(z0)); th = np.r_[-lim, np.linspace(-(lim - .13), lim - .13, K - 2), lim]; d = np.stack([np.sin(th), np.cos(th), np.zeros(K)], -1); wav = .013 + .004 * np.sin(z0 * 17 + th * 2) * ss(.9, 1.7, np.abs(th))
        P = push(body, (0, 1.08, z0), d, wav); rows.append(P); nr.append(grad(body, P))
    rows, nr = map(np.array, (rows, nr)); felt = FELT * (.88 + .18 * np.cos(np.arange(K) * 1.9 + zs[:, None] * 21))[..., None]; M.grid(rows[1:-1, 1:-1], felt[1:-1, 1:-1], nr[1:-1, 1:-1], nr[1:-1, 1:-1])
    for a in (np.s_[:2, :], np.s_[-2:, :], np.s_[1:-1, :2], np.s_[1:-1, -2:]): M.grid(rows[a], np.broadcast_to(TRIM, rows[a].shape), nr[a], nr[a])
    ring = np.concatenate([rows[0], rows[1:-1, -1], rows[-1][::-1], rows[1:-1, 0][::-1], rows[:1, 0]]); rn = np.concatenate([nr[0], nr[1:-1, -1], nr[-1][::-1], nr[1:-1, 0][::-1], nr[:1, 0]])
    side = unit(ring - np.array([0, 1.08, 0]) - ((ring - np.array([0, 1.08, 0])) * rn).sum(1)[:, None] * rn); M.grid(np.stack([ring, ring - rn * .016], 1), np.broadcast_to(TRIM * .55, (len(ring), 2, 3)), np.stack([side + rn * .4] * 2, 1), side[:, None])
    # saddle: leather pad with rolled seat, low arches front and back
    sz = np.array([-.235, -.21, -.12, 0, .11, .195, .22]); th = np.radians([-62, -50, -30, -12, 0, 12, 30, 50, 62]); R = []
    for i, z0 in enumerate(sz):
        d = np.stack([np.sin(th), np.cos(th), 0 * th], -1); lift = np.array([.012, .030, .040, .042, .046, .042, .040, .030, .012]) * (1 if 0 < i < 6 else .45); R.append(push(body, (0, 1.08, z0), d, .014 + lift))
    R = np.array(R); M.grid(R, np.broadcast_to(PAD, R.shape) * np.where(np.abs(np.degrees(th)) > 55, .6, 1)[None, :, None], None, R - np.array([0, 1.08, 0]))
    for zc, top, lean, sp in ((.205, .098, .035, 46), (-.225, .108, -.045, 52)):
        th = np.radians(np.linspace(-sp, sp, 9)); d = np.stack([np.sin(th), np.cos(th), 0 * th], -1); base = push(body, (0, 1.08, zc), d, .03); hh = top * np.cos(th / math.radians(sp) * 1.35) ** .7 * .62; up = base + d * hh[:, None] + np.array([0, 0, 1]) * (lean * hh / top)[:, None]; q = np.array([0, 0, .013])
        P = np.stack([base - q, up - q * .8, up + d * .006, up + q * .8, base + q], 1); cc = np.broadcast_to(LEATHER * 1.05, P.shape) * np.array([.7, 1, 1.35, 1, .7])[None, :, None]; M.grid(P, cc, None, P - (base + d * hh[:, None] * .4)[:, None])
    # straps: girth, breast, crupper
    gz = .13; th = np.linspace(math.radians(100), math.pi, 7); d = np.stack([np.sin(th), np.cos(th), 0 * th], -1); strap(M, body, push(body, (0, 1.08, gz), d, .01), 7, .055)
    P, g = strap(M, body, [(.24, 1.16, .30), (.24, 1.12, .48), (.24, 1.08, .66), (.17, 1.05, .83), (.08, 1.035, .90), (0, 1.03, .90)], 12, .036)
    for i in (3, 6, 8): stud(M, P[i] + g[i] * .002, g[i], .017)
    stud(M, P[-1] + g[-1] * .002, g[-1], .026)
    P, g = strap(M, body, [(.235, 1.19, -.30), (.23, 1.15, -.50), (.21, 1.11, -.70), (.13, 1.09, -.86), (.045, 1.09, -.90)], 11, .034)
    for i in (3, 6): stud(M, P[i] + g[i] * .002, g[i], .017)
    strap(M, body, [(.02, 1.37, -.30), (.02, 1.37, -.50), (.03, 1.30, -.76)], 5, .028); strap(M, body, [(.03, 1.36, -.52), (.13, 1.30, -.53), (.20, 1.2, -.54), (.22, 1.13, -.55)], 6, .026)
    # bridle: cheek strap, brow, throat, nose band; bit with bronze cheek bar; reins
    B = np.array([.052, 1.553, 1.578]); C0 = np.array([.075, 1.80, 1.27])
    strap(M, body, [B, (.07, 1.64, 1.46), (.08, 1.73, 1.33), C0, (.05, 1.89, 1.18), (.0, 1.90, 1.165)], 9, .018, .007); strap(M, body, [C0, (.055, 1.86, 1.31), (0, 1.88, 1.31)], 5, .018, .007)
    strap(M, body, [C0, (.08, 1.70, 1.17), (.0, 1.62, 1.19)], 5, .015, .007); strap(M, body, [(.0, 1.715, 1.53), (.045, 1.685, 1.50), (.055, 1.62, 1.46), (0, 1.575, 1.43)], 7, .018, .007)
    strap(M, body, [(0, 1.532, 1.70), (.035, 1.533, 1.67), (.05, 1.545, 1.60)], 5, .007, .002, SKIN * .2)
    for p in (C0, np.array([.062, 1.655, 1.475])): p = snap(body, p[None], .011)[0]; stud(M, p, grad(body, p[None])[0], .015)
    b = snap(body, B[None], .010)[0]
    for s in (1, -1):
        F = np.array([s, 1, 1]); M.tube(np.array([b + [0, .052, .022], b + [.004, .015, .004], b + [.004, -.02, -.008], b + [0, -.052, -.034]]) * F, [.004, .0065, .0065, .004], 4, BRONZE * .8)
        q = np.array([0, .08, .2, .35, .5, .65, .8, .92, 1])[:, None]; a, e = b + [.008, -.006, -.004], np.array([.045, 1.462, .235]); path = a + (e - a) * q; path[:, 1] -= .13 * np.sin(np.pi * q[:, 0] ** .85); path[:, 0] += .135 * np.sin(np.pi * q[:, 0]) ** .8
        f0 = body(path); g = grad(body, path); path += g * np.clip(.012 - f0, 0, .2)[:, None]; M.tube(path * F, .0062, 3, LEATHER * .85)
    # mane: falls to the right (-x), clumps with ragged ends; short roots on the left; forelock
    N = 27; q = np.linspace(0, 1, N); zc = .50 + (1.175 - .50) * q; top = np.array([push(body, (0, np.interp(z0, [.5, .8, 1.1, 1.18], [1.2, 1.4, 1.68, 1.78]), z0), np.array([[0, .80, -.60]]), .004)[0] for z0 in zc]); clump = np.arange(N) % 3
    L = (.15 + .05 * np.sin(q * 9) + .035 * RND.random(N)) * (.45 + .55 * ss(0, .18, q)) * 1.15 * np.array([1.12, .98, .80])[clump]; rows, nr, col = [], [], []
    for sd, w in ((1, .62), (1, .30), (1, .08), (0, 0), (-1, .10), (-1, .40), (-1, .72), (-1, 1.0)):
        if sd == 0: p = top + np.outer(.15 + .85 * ss(1, .86, q) * ss(0, .1, q), [0, .020, -.012]) + np.outer(clump - 1, [0, -.004, .003]); g = np.tile([0, .8, -.6], (N, 1))
        else:
            p = top + np.outer(L * w, unit(np.array([sd * .42, -.90, .06]))); p = p + grad(body, p) * (np.clip(.017 - .013 * w / (.62 if sd > 0 else 1) + .004 * (clump == 1), .002, 1) - body(p))[:, None]; g = grad(body, p); p[:, 2] += (clump - 1) * -.02 * w
        rows.append(p); nr.append(unit(g + np.outer(np.array([-.5, 0, .5])[clump], [0, .55, .83]))); col.append(HAIR * (np.array([.8, 1.3, 1.0])[clump] * (1.1 - .3 * w))[:, None])
    rows, nr, col = (np.array(a).transpose(1, 0, 2) for a in (rows, nr, col)); M.grid(rows, col, nr, np.tile(np.array([[1, 0, 0], [1, .1, 0], [1, .5, 0], [0, 1, 0], [-1, .5, 0], [-1, .1, 0], [-1, 0, 0], [-1, 0, 0]]), (N, 1, 1)))
    for dx, le, kk in ((-.020, .13, 1.2), (.004, .165, 1.0), (.024, .12, 1.4)):
        a = np.array([dx * .5, 1.905, 1.215]); P = np.array([a + np.array([dx * 1.2 * w, -.62 * le * w + .012 * math.sin(math.pi * w), .78 * le * w]) for w in (0, .2, .45, .7, 1)]); P = snap(body, P, .001); wd = np.array([.012, .016, .017, .012, .001])[:, None] * np.array([1, 0, 0]); g = unit(np.array([0, .7, .7])); M.grid(np.stack([P - wd, P + g * .011, P + wd], 1), HAIR * kk, None, g)
    # tail: dock, then hair in lobes
    T = np.array([[0, 1.262, -.835], [0, 1.262, -.905], [0, 1.205, -.975], [0, 1.09, -1.02], [0, .95, -1.045], [0, .81, -1.062], [0, .69, -1.075], [0, .605, -1.09]]); r = np.array([.030, .036, .044, .055, .062, .058, .040, .006]); a = 2 * np.pi * np.arange(11) / 10; d = unit(np.gradient(T, axis=0)); P, O, cc = [], [], []
    for i in range(len(T)):
        w = np.cross(d[i], [1, 0, 0]); lob = 1 + (.17 * np.cos(5 * a + i * .25)) * min(1, i / 3); o = np.cos(a)[:, None] * [1, 0, 0] * .85 + np.sin(a)[:, None] * w; P.append(T[i] + o * (r[i] * lob)[:, None]); O.append(o); cc.append(HAIR * (1.05 + .45 * np.cos(5 * a + i * .25))[:, None])
    P, O, cc = map(np.array, (P, O, cc)); P[-1, :, 1] += np.abs(np.sin(2.5 * a)) * .03; M.grid(P, cc, None, O, True)
    M.save(os.path.join(OUT, 'horse_body.glb'), 'horse_body', ((-.2923, .5978, -1.1352), (.2923, 2.0701, 1.7208)), UVB)

def make_leg():
    M = Parts(); v, t, n = carve(leg, (-.075, -.81, -.08), (.075, .11, .10), .004, 780); x, y, z = v.T
    flat = np.abs(y + .7989) < .002; c = COAT * (1 - ss(-.12, -.34, y))[:, None] + BLACK * ss(-.12, -.34, y)[:, None]; h = ss(-.722, -.730, y)[:, None]; c = c * (1 - h) + lin('#4a4038') * h; c = np.where(((y < -.700) & (y > -.728))[:, None], BLACK * 1.5, c); c *= shade(leg, v, n, (.012, .03), .5)[:, None]
    M.add(v, n, c, t); M.save(os.path.join(OUT, 'horse_leg.glb'), 'horse_leg', ((-.0581, -.7989, -.0639), (.0584, .0962, .0876)), UVL)

if __name__ == '__main__':
    if 'leg' not in sys.argv[2:]: make_body()
    if 'body' not in sys.argv[2:]: make_leg()
