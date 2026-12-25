"""First person hands of the cruise set, living and undead (issue 93): the drawn skin of docs/refs/cruise/crew_and_hands.jpg laid on joint by joint,
nails, knuckles, veins, palm lines and pores, a jacket sleeve with elbow folds and buttons, and a white shirt cuff.
  python3 tools/cruise/hands.py          needs numpy scipy opencv bpy (bpy only unwraps the skin)
The hand itself (shape, pose, size) is the one made by people.py, taken from git (commit BASE). Right hand, fingers to -z, back up, wrist at the origin; the game mirrors it.
All "plan" numbers are pixels of the living hand seen from above: x = (px / 4 - 100) mm, z = (py / 4 - 230) mm."""
import os, io, json, struct, subprocess, numpy as np, cv2
from scipy.interpolate import CubicSpline, RBFInterpolator
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf, map_coordinates
from scipy.spatial import cKDTree
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'); OUT = LIB + '/styles/modern/realistic/characters/'; TEX = LIB + '/styles/modern/realistic/tex/'; BASE = 'a6372dd'
W, H, SK = 1536, 768, 1216; BTN = (SK - 26, H - 26)   # picture: skin on the left square, cloth in the strip on the right
A = lambda *a: np.array(a, float)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)

# ---------- the hand as it was
def base(n):
    b = subprocess.run(['git', '-C', LIB, 'show', f'{BASE}:styles/modern/realistic/characters/{n}.glb'], capture_output=True, check=True).stdout; l = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + l]); B = b[28 + l:]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; c = dict(SCALAR=1, VEC2=2, VEC3=3)[a['type']]; return np.frombuffer(B, {5126: '<f4', 5123: '<u2'}[a['componentType']], a['count'] * c, v.get('byteOffset', 0)).reshape(-1, c)
    V, U, F = acc(0).astype(float), acc(2), acc(5).reshape(-1, 3).astype(int); return V, F[U[F][:, :, 0].max(1) < .75]
def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V); [np.add.at(N, F[:, i], n) for i in range(3)]; return unit(N)
plan = lambda X: np.stack([(X[..., 0] * 1000 + 100) * 4, (X[..., 2] * 1000 + 230) * 4], -1)

# ---------- where the drawing goes: middle line and half width of every finger, in the plan and in the drawing (px of the 2.6x cut-outs)
#         tip, nail root, last joint, middle joint, web, knuckle
FING = {
 'index': ([(240, 130), (240, 190), (246, 222), (262, 325), (280, 420), (295, 505)], [20, 31, 34, 45, 46, 48], [(228, 108), (240, 148), (252, 185), (290, 270), (322, 375), (345, 460)], [18, 31, 36, 40, 43, 48], [(182, 95), (193, 124), (212, 155), (272, 238), (298, 345), (322, 425)], [16, 28, 36, 38, 42, 46]),
 'middle': ([(440, 78), (436, 138), (434, 172), (420, 300), (404, 405), (398, 495)], [20, 32, 34, 44, 46, 46], [(330, 60), (343, 98), (358, 135), (402, 235), (425, 365), (455, 448)], [18, 33, 37, 40, 42, 44], [(312, 50), (324, 80), (342, 110), (408, 204), (405, 330), (435, 418)], [16, 26, 34, 40, 38, 42]),
 'ring': ([(593, 138), (588, 197), (580, 230), (532, 350), (500, 440), (487, 515)], [18, 30, 34, 42, 44, 44], [(428, 100), (437, 135), (458, 172), (505, 262), (512, 385), (530, 460)], [16, 30, 35, 36, 32, 38], [(422, 122), (434, 144), (458, 170), (505, 252), (492, 365), (505, 440)], [12, 20, 28, 34, 32, 36]),
 'pinky': ([(677, 296), (668, 332), (654, 362), (616, 430), (586, 490), (562, 550)], [14, 21, 25, 31, 33, 36], [(528, 200), (543, 235), (558, 262), (580, 335), (578, 405), (584, 480)], [10, 18, 25, 26, 24, 26], [(525, 222), (534, 238), (548, 262), (580, 330), (560, 390), (566, 445)], [8, 12, 18, 25, 26, 28]),
 'thumb': ([(62, 455), (80, 500), (104, 555), (160, 650)], [10, 24, 33, 42], [(100, 390), (128, 450), (157, 512), (222, 608)], [14, 32, 36, 42], [(65, 382), (92, 435), (113, 492), (180, 600)], [14, 32, 36, 42])}
#        web of the thumb, side of the hand, wrist and forearm (left, right)
SIDE = ([(203, 592), (240, 700), (605, 590), (583, 700), (553, 800), (150, 700), (210, 795), (272, 855), (285, 930), (515, 930), (283, 1200), (520, 1200), (270, 1520), (535, 1520), (400, 640), (400, 780), (400, 930), (400, 1200), (402, 1520)],
        [(262, 556), (300, 640), (610, 560), (614, 650), (608, 735), (200, 650), (282, 745), (350, 800), (392, 875), (648, 850), (440, 1010), (688, 975), (470, 1130), (738, 1110), (458, 590), (478, 710), (522, 862), (565, 993), (604, 1120)],
        [(222, 534), (262, 620), (580, 520), (585, 620), (578, 720), (160, 632), (246, 725), (318, 785), (356, 870), (628, 840), (410, 1040), (685, 1000), (446, 1240), (752, 1190), (432, 570), (455, 700), (492, 855), (548, 1020), (600, 1215)])
CUT = {0: (slice(925, 1512), slice(1600, 1960)), 1: (slice(925, 1512), slice(2320, 2688))}
def warp(z):
    P, Q = [], []
    for mp, mw, *ph in FING.values():
        pp, pw = ph[2 * z], ph[2 * z + 1]; a, b = A(*mp), A(*pp); da, db = unit(np.gradient(a, axis=0)), unit(np.gradient(b, axis=0)); na, nb = da[:, ::-1] * [-1, 1], db[:, ::-1] * [-1, 1]
        for s in (-1, 0, 1): P.append(a + s * na * np.array(mw)[:, None]); Q.append(b + s * .80 * nb * np.array(pw)[:, None])
    P.append(A(*SIDE[0])); Q.append(A(*SIDE[1 + z])); return RBFInterpolator(np.concatenate(P), np.concatenate(Q), smoothing=2., kernel='thin_plate_spline')
def drawing(z):
    I = cv2.imread(LIB + '/docs/refs/cruise/crew_and_hands.jpg')[CUT[z]].astype(np.float32)[..., ::-1]; mx, mn = I.max(-1), I.min(-1); m = ~((mx - mn < (24, 13)[z]) & (mn > (165, 178)[z])) & (mn < (182, 172)[z]); m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); n, L, st, _ = cv2.connectedComponentsWithStats(m); m = L == 1 + np.argmax(st[1:, 4])
    if not z: yy, xx = np.mgrid[:I.shape[0], :I.shape[1]] * 2.6; m &= yy < 1195 - (xx - 480) * .30   # not the rolled shirt sleeve
    m = cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=(4, 3)[z]) > 0; i = edt(~m, return_indices=True)[1]; J = I[i[0], i[1]]; f = m.astype(np.float32)[..., None]
    blur = lambda s: cv2.GaussianBlur(J * f, (0, 0), s) / (cv2.GaussianBlur(f, (0, 0), s)[..., None] + 1e-3)
    lum = J @ np.float32([.3, .59, .11]); low = cv2.GaussianBlur(J, (0, 0), 20) @ np.float32([.3, .59, .11]); mean = lum[m].mean(); flat = J * ((mean / np.maximum(low, 25)) ** (.75 if not z else .6))[..., None]   # most of the painted light comes out, the marks stay
    return flat / 255, (lum - blur(4.5) @ np.float32([.3, .59, .11])) / 255

# ---------- pictures
def noise(X, s, seed=0):
    """smooth 3D noise at the points X, cell size s metres"""
    g = np.random.default_rng(seed).normal(size=(32, 32, 32)); q = (X / s) % 32; return map_coordinates(g, q.reshape(-1, 3).T, order=1, mode='grid-wrap').reshape(X.shape[:-1])
def line(p, pts, w):
    """1 on the polyline, falling to 0 at w px"""
    d = np.full(p.shape[:-1], 1e9); pts = A(*pts)
    if len(pts) > 2: t = np.linspace(0, len(pts) - 1, 5 * len(pts) - 4); pts = CubicSpline(np.arange(len(pts)), pts)(t)
    for a, b in zip(pts, pts[1:]): t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); d = np.minimum(d, np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1))
    return np.exp(-(d / w) ** 2)
def raster(UV, F, attrs):
    """attributes at every texel of the skin square, spread a little over the edges"""
    out = np.zeros((H, SK, sum(a.shape[1] for a in attrs))); m = np.zeros((H, SK), bool); D = np.concatenate(attrs, 1); px = UV * [W, H] - .5
    for f in F:
        t = px[f]; x0, y0 = np.floor(t.min(0)).astype(int); x1, y1 = np.ceil(t.max(0)).astype(int) + 1; x0, y0 = max(x0, 0), max(y0, 0); x, y = np.meshgrid(np.arange(x0, min(x1, SK)), np.arange(y0, min(y1, H)))
        M = np.array([t[1] - t[0], t[2] - t[0]]).T; d = np.linalg.det(M)
        if abs(d) < 1e-9: continue
        r = np.stack([x - t[0, 0], y - t[0, 1]], -1) @ np.linalg.inv(M).T; b = np.concatenate([1 - r.sum(-1, keepdims=True), r], -1); k = b.min(-1) > -.02; out[y[k], x[k]] = b[k] @ D[f]; m[y[k], x[k]] = True
    i = edt(~m, return_indices=True)[1]; return out[i[0], i[1]], m   # (main() smooths the far fill)

# ---------- the skin
def nails(Vh):
    """frames of the five nails on the living hand: middle, across, along, out, half width, half length (m)"""
    N = []
    for c, d, w, l, out in NAILS: o = unit(A(*out)); a = A(*d) if len(d) == 3 else A(d[0], -(d[0] * o[0] + d[1] * o[2]) / o[1], d[1]); a = unit(a - a @ o * o); N.append((A(*c), np.cross(a, o), a, o, w, l))
    return N
NAILS = []
def find_nails(V, F):
    """the nail plates are modelled: the flat patches near the finger tips"""
    NAILS.clear(); N = normals(V, F); fn = unit(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])); c = V[F].mean(1); p = plan(c)
    for k, ctr, d in (('index', (240, 160), (0, -1)), ('middle', (435, 108), (0, -1)), ('ring', (590, 168), (.15, -1)), ('pinky', (675, 312), (.4, -1))):
        q = np.linalg.norm(p - ctr, axis=1) < (22 if k != 'pinky' else 14); q &= fn[:, 1] > .2; NAILS.append((tuple(c[q].mean(0)), d, .0068 if k != 'pinky' else .0053, .0078 if k != 'pinky' else .0062, tuple(fn[q].mean(0))))
    NAILS.append(THUMB)
THUMB = ((-.0840, -.0640, -.1068), (-.15, -.75, -.60), .0076, .0090, (-.89, .32, .32))   # it hangs down, seen from the side
def skin(X, N, z, w, ref):
    """colour and height (mm) of the skin at the points X (on the living hand) with normals N"""
    p = plan(X); flat, detail = ref; q = w(p.reshape(-1, 2)).reshape(p.shape) / 2.6; pick = lambda I: np.stack([map_coordinates(I[..., k], [q[..., 1], q[..., 0]], order=1, mode='nearest') for k in range(I.shape[-1])], -1)
    C = pick(flat); D = pick(detail[..., None])[..., 0]; soft = pick(cv2.GaussianBlur(flat, (0, 0), 9)); back = sm(.05, .62, N[..., 1] + .06 * noise(X, .006, 4)); h = np.zeros(p.shape[:-1])
    p = p + 5 * np.stack([noise(X, .009, 11), noise(X, .009, 12)], -1) * sm(860, 700, p[..., 1])[..., None] * sm(480, 560, p[..., 1])[..., None]
    n1, n2, n3 = noise(X, .012, 1), noise(X, .0035, 2), noise(X, .0011, 3)
    if z: under = soft * .86 * A(1.0, .98, .92) * (1 + .07 * n1 + .05 * n2)[..., None]
    else: under = (soft * .5 + A(.86, .62, .50) * .5) * (1 + .025 * n1 + .02 * n2)[..., None]
    up = back[..., None]; C = under * (1 - up) + C * up; palm = sm(.1, -.5, N[..., 1]) * sm(860, 760, p[..., 1])
    if not z: C *= A(1.03, 1., .97); C *= 1 + palm[..., None] * A(.03, -.035, -.03)
    # palm lines and the creases under the finger joints
    lines = [([(212, 640), (290, 625), (400, 660), (490, 730)], 3), ([(575, 590), (480, 560), (380, 540), (330, 500)], 3), ([(215, 635), (290, 690), (320, 780), (310, 850)], 3.4), ([(420, 840), (410, 720), (418, 600)], 2), ([(290, 905), (400, 915), (510, 900)], 2.4), ([(288, 925), (400, 935), (512, 922)], 2)]
    for k, (mp, mw, *_) in FING.items():
        a = A(*mp); d = unit(np.gradient(a, axis=0)); n = d[:, ::-1] * [-1, 1]
        for i, off in ((2, 0), (3, -5), (3, 6), (4, 14 if k != 'thumb' else 0)):
            if i < len(a): e = a[i] + d[i] * off; lines.append(([e - n[i] * mw[i] * 1.2, e + d[i] * 3, e + n[i] * mw[i] * 1.2], 2))
    ln = np.zeros(h.shape)
    for q_, w_ in lines: ln = np.maximum(ln, line(p, q_, w_ * 1.5) * (.55 if w_ < 2.3 else 1))
    ln *= palm * np.clip(.8 + .35 * n1, .25, 1); C *= 1 - ln[..., None] * (A(.13, .23, .24) if not z else A(.36, .38, .36)); h -= .42 * ln
    # knuckle folds, tendons and veins come from the drawing's own marks; pores and fine lines on top
    h += back * D * (5.5 if not z else 6.5) + .035 * n3 + .05 * n2 * (1 + z)
    for k, (mp, mw, *_) in FING.items():
        a = A(*mp); d = unit(np.gradient(a, axis=0)); n = d[:, ::-1] * [-1, 1]
        for i, offs in ((2, (-4, 1, 6)), (3, (-13, -7, -1, 5, 11))):
            if k == 'thumb' and i == 3: continue
            for o in offs:
                e = a[i] + d[i] * o; f = line(p, [e - n[i] * mw[i] * .62, e - d[i] * (o * .10), e + n[i] * mw[i] * .62], 1.7) * back * np.clip(.6 + .5 * noise(X, .004, 20 + abs(o)), .05, 1); h -= .15 * f; C *= 1 - f[..., None] * (A(.07, .11, .12) if not z else A(.18, .19, .19))
    if not z:   # a trace of blue veins and redder knuckles
        for q_ in ([(330, 700), (360, 630), (345, 560)], [(400, 760), (440, 680), (445, 580)], [(400, 760), (375, 690), (360, 630)], [(500, 760), (520, 660), (525, 590)], [(440, 680), (500, 650)]): f = line(p, q_, 7) * back; C = C * (1 - f[..., None] * A(.085, .035, .015)); h += .32 * f
    else:
        for q_ in ([(320, 760), (350, 650), (335, 560), (320, 520)], [(400, 860), (420, 760), (450, 660), (445, 570)], [(420, 760), (375, 690), (350, 650)], [(510, 800), (530, 680), (530, 600)], [(450, 660), (505, 630), (530, 600)], [(390, 1240), (420, 1080), (400, 860)], [(340, 1200), (360, 1060), (420, 960)]): f = line(p, q_, 7) * sm(-.3, .4, N[..., 1]) * np.clip(.7 + .4 * n1, .15, 1); C = C * (1 - f[..., None] * A(.27, .20, .16)); h += .6 * f
        C *= A(.84, .93, .74); r = sm(1.3, 2.0, noise(X, .011, 8))[..., None]; C = C * (1 - .6 * r) + A(.24, .07, .06) * .6 * r; h -= .4 * r[..., 0]   # sores
        C = C * (1 - .20 * sm(.5, 1.8, n2)[..., None])
    # nails
    for c, x_, a_, o_, hw, hl in nails(None):
        d = X - c; u, v, t = d @ x_ / hw, d @ a_ / hl, d @ o_; r = (np.abs(u) ** 2.6 + np.abs(np.where(v < 0, v * 1.02, v)) ** (2.6)) ** (1 / 2.6); near = (np.abs(t) < .006) & (N @ o_ > .3); k = sm(1.02, .94, r) * near; rim = np.exp(-((r - 1.05) / .085) ** 2) * near
        if z: nc = A(.105, .10, .085) * (1 + .22 * n2 + .12 * noise(X * A(1, 1, .15), .0012, 5))[..., None]
        else:
            moon = sm(.12, -.02, np.hypot(u / 1.0, (v + 1.0) / .62) - .55); edge = sm(.80, .88, v + .10 * u * u); nc = np.broadcast_to(A(.83, .59, .50), X.shape).copy(); nc = nc * (1 - .5 * moon[..., None]) + A(.89, .72, .64) * .5 * moon[..., None]; nc = nc * (1 - edge[..., None]) + A(.88, .78, .68) * edge[..., None]; nc *= (1 - .10 * np.abs(u) ** 3)[..., None]
        C = C * (1 - k[..., None]) + nc * k[..., None]; C *= 1 - rim[..., None] * (A(.24, .36, .38) if not z else A(.6, .6, .6)); h = h * (1 - k) + (.18 * k) - .30 * rim
        h += k * .02 * np.sin(u * 28)
    return C, h
def unwrap(V, F):
    """two flat pieces, back and palm, cut low along the sides where the player does not look"""
    import bpy, bmesh
    N = normals(V, F); nb = [[] for _ in F]; ed = {}
    for i, f in enumerate(F):
        for a, b in zip(f, np.roll(f, -1)): ed.setdefault((min(a, b), max(a, b)), []).append(i)
    for e in ed.values():
        if len(e) == 2: nb[e[0]].append(e[1]); nb[e[1]].append(e[0])
    val = N[F].mean(1)[:, 1] + .22
    for _ in range(3): val = np.array([.5 * val[i] + .5 * np.mean(val[nb[i]]) for i in range(len(F))])
    lab = val > 0
    for _ in range(12): lab = np.array([(lab[i] + sum(lab[nb[i]])) * 2 > 1 + len(nb[i]) for i in range(len(F))])
    for want in (True, False):   # one piece each: loose crumbs go to the other side
        seen = np.zeros(len(F), bool); best = []; comps = []
        for s in np.flatnonzero(lab == want):
            if seen[s]: continue
            st, c = [s], []; seen[s] = 1
            while st:
                i = st.pop(); c.append(i)
                for j in nb[i]:
                    if lab[j] == want and not seen[j]: seen[j] = 1; st.append(j)
            comps.append(c)
        for c in sorted(comps, key=len)[:-1]: lab[c] = not want
    bpy.ops.object.select_all(action='DESELECT'); me = bpy.data.meshes.new('h'); me.from_pydata([tuple(v) for v in V], [], [tuple(map(int, f)) for f in F]); ob = bpy.data.objects.new('h', me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    seam = {e for e, f in ed.items() if len(f) == 2 and lab[f[0]] != lab[f[1]]}
    for e in me.edges: e.use_seam = tuple(sorted(e.vertices)) in seam
    me.uv_layers.new(name='u'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', margin=0.); bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.array([d.uv for d in me.uv_layers['u'].data]).reshape(-1, 3, 2); bpy.data.objects.remove(ob); out = np.zeros_like(uv)
    Q_ = []
    for want in (True, False):
        k = np.flatnonzero(lab == want); q = uv[k].reshape(-1, 2); t = plan(V[F[k]].reshape(-1, 3)) / 4000; cq, ct = q.mean(0), t.mean(0); u_, _, vt = np.linalg.svd((q - cq).T @ (t - ct)); q = (q - cq) @ (u_ @ vt); q *= np.sqrt(np.ptp(t[:, 1]) / np.ptp(q[:, 1]) * np.ptp(t[:, 0]) / np.ptp(q[:, 0]))
        y0 = np.median(q[np.abs(t[:, 1] - .235) < .006, 1]); q[:, 1] = np.where(q[:, 1] > y0, y0 + (q[:, 1] - y0) * .5, q[:, 1]); Q_.append((k, q - q.min(0)))   # the forearm gets half the length
    sc = min((SK - 32) / sum(q[:, 0].max() for _, q in Q_), (H - 16) / max(q[:, 1].max() for _, q in Q_)); x = 10
    for k, q in Q_: q = q * sc; out[k] = (q + [x, 8]).reshape(-1, 3, 2); x += q[:, 0].max() + 12
    return out / [W, H], lab

# ---------- the sleeve: rings of points round the arm, angle 0 = +x, 90 = up
class Mesh:
    def __init__(s): s.V, s.N, s.U, s.F, s.n = [], [], [], [], 0
    def add(s, V, U, F, N=None): V = np.asarray(V, float); F = np.asarray(F); s.V.append(V); s.U.append(np.asarray(U, float)); s.F.append(F + s.n); s.N.append(normals(V, F) if N is None else N); s.n += len(V)
    def grid(s, P, U, flip=0, closed=True):
        """P: rows x points; the ring closes on itself, with a doubled column for the picture"""
        r, c = P.shape[:2]; i = np.arange((r - 1) * c).reshape(r - 1, c)[:, :-1].ravel(); f = np.concatenate([np.stack([i, i + 1, i + c + 1], 1), np.stack([i, i + c + 1, i + c], 1)]); f = f[:, ::-1] if flip else f; V = P.reshape(-1, 3); N = normals(V, f).reshape(r, c, 3)
        if closed: N[:, 0] = N[:, -1] = unit(N[:, 0] + N[:, -1])
        s.add(V, U.reshape(-1, 2), f, N.reshape(-1, 3))
def centre(z): return np.stack([0 * z, -.0128 - .10 * (np.minimum(z, .19) - .12) - .02 * (np.maximum(z, .19) - .19)], -1)   # the arm runs a little downwards
def folds(a, z):
    """how far the cloth stands off its cylinder (m): long slanting folds that bunch at the elbow and above the cuff"""
    f = lambda x: 1 - np.abs(np.sin(x)) ** .7
    g = np.zeros(np.broadcast(a, z).shape)
    for c, z0, wa, wz, sl, h in ((-.6, .178, .95, .010, .016, .0038), (1.0, .196, 1.0, .010, -.018, .0036), (2.5, .184, 1.0, .011, .020, .0040), (-2.2, .215, 1.1, .012, -.016, .0042), (.2, .236, 1.1, .012, .022, .0048), (1.9, .252, 1.1, .012, -.022, .0050), (-1.3, .262, 1.1, .013, .020, .0050), (3.0, .284, 1.1, .013, .018, .0050), (.8, .292, 1.0, .013, -.016, .0046), (-.5, .310, 1.1, .012, .012, .0044), (1.6, .156, .9, .008, .008, .0020), (-1.7, .160, .9, .008, -.008, .0020)):
        d = (a - c + np.pi) % (2 * np.pi) - np.pi; g = g + 1.2 * h * np.exp(-(d / wa) ** 2) * (np.exp(-((z - z0 - sl * d) / wz) ** 2) - .55 * np.exp(-((z - z0 - sl * d - wz * 1.7) / wz) ** 2))
    return g
def tear(a, seed, amt): r = np.random.default_rng(seed); n = 96; t = np.convolve(np.tile(r.random(n), 3), [.25, .5, .25], 'same')[n:2 * n]; t = np.clip(t - .42, 0, None) * 3.2; return amt * np.interp((a % (2 * np.pi)) / (2 * np.pi) * n, np.arange(n + 1), np.r_[t, t[0]])
def sleeve(M, z):
    n = 36; a = np.linspace(0, 2 * np.pi, n + 1); X0, X1 = SK + 8, W - 8; u = X0 + (X1 - X0) * a / (2 * np.pi); half = (X1 + X0) / 2
    def ring(zz, r, sq=.97): c = centre(np.asarray(zz)); return np.stack([c[..., 0] + np.cos(a) * r, c[..., 1] + np.sin(a) * r * sq, np.broadcast_to(zz, a.shape)], -1)
    # jacket: turned hem, then the folds; it opens to the same end ring as before
    cut = tear(a, 3, .026) * z; zs = np.r_[.1295, .134, .1405, np.linspace(.149, .322, 15), .34]; R = lambda q: .0446 + .0090 * sm(.13, .20, q) + .0120 * sm(.18, .34, q)
    rows, uv = [], []; vv = lambda q: 190 + (q - .125) / .215 * (H - 200)
    for zz in (.150,): q = zz + cut; rows.append(ring(q, R(zz) - .0030)); uv.append(np.stack([u, 0 * u + 172], 1))
    q = zs[0] + cut; rows.append(ring(q + .0004, R(zs[0]) - .0022)); uv.append(np.stack([u, 0 * u + 186], 1))
    for i, zz in enumerate(zs):
        q = zz + cut * sm(.20, .13, zz); k = sm(.140, .158, zz) * sm(.345, .325, zz); rows.append(ring(q, R(zz) + (.0006 if i == 0 else .0014 if i < 3 else 0) + k * folds(a, q))); uv.append(np.stack([u, vv(q)], 1))
    M.grid(np.array(rows), np.array(uv) / [W, H], flip=1)
    # inside of the open end: a short dark lining and a lid, so nobody looks into the arm
    li = np.array([ring(.34, R(.34)), ring(.318, R(.34) - .006)]); M.grid(li, np.array([np.stack([u, 0 * u + 1019], 1)] * 2) / [W, H], flip=1)
    lid = np.concatenate([li[1][:-1:2], [np.r_[centre(np.array(.318)), .318]]]); m = len(lid) - 1; M.add(lid, np.full((m + 1, 2), [SK + 20, 1021]) / [W, H], [(i, (i + 1) % m, m) for i in range(m)])
    # shirt cuff: folded edge, slightly open towards the hand
    cut = tear(a, 11, .014) * z; r2 = [(.150, .0398), (.1205, .0392), (.1165, .0396), (.1150, .0406), (.1168, .0417), (.122, .0421), (.140, .0420)]
    M.grid(np.array([ring(q + cut * sm(.15, .125, q), r) for q, r in r2]), np.array([np.stack([u, 0 * u + v], 1) for v in (10, 60, 72, 80, 90, 110, 160)]) / [W, H], flip=1)
    # three sleeve buttons on the little-finger side, one on the shirt cuff
    for zz, off, ro, th, patch in ((.146, .0024, .0052, .0022, 0), (.1595, .0024, .0052, .0022, 0), (.173, .0024, .0052, .0022, 0)):
        an = -.30; c = centre(np.array(zz)); r = R(zz) + folds(np.array(an), np.array(zz)) * sm(.140, .158, zz); o = A(np.cos(an), np.sin(an), 0); o = unit(o); e1, e2 = A(0, 0, 1), np.cross(o, A(0, 0, 1)); m = 10; b = np.arange(m) / m * 2 * np.pi; mid = np.r_[c + [np.cos(an) * r, np.sin(an) * r * .97], zz]; cr = lambda q, h: mid + o * h + np.outer(np.cos(b), e1) * q + np.outer(np.sin(b), e2) * q
        V = np.concatenate([cr(ro, -.0005), cr(ro, th * .75), cr(ro * .8, th), cr(ro * .62, th * .72), [mid + o * th * .72]]); cx, cy = BTN; U = np.concatenate([np.stack([cx + np.cos(b) * q, cy + np.sin(b) * q], 1) for q in (19, 18, 15, 11)] + [[[cx, cy]]]); f = []
        for k in range(3): f += [(k * m + i, k * m + (i + 1) % m, (k + 1) * m + (i + 1) % m) for i in range(m)] + [(k * m + i, (k + 1) * m + (i + 1) % m, (k + 1) * m + i) for i in range(m)]
        f += [(3 * m + i, 3 * m + (i + 1) % m, 4 * m) for i in range(m)]; f = np.array(f); fn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]); f = f if (fn[-m:] @ o).sum() > 0 else f[:, ::-1]; M.add(V, U / [W, H], f)
def cloth(z):
    """colour and height (mm) of the strip: shirt cuff on top, wool below"""
    y, x = np.mgrid[0:H, 0:W - SK].astype(float); rng = np.random.default_rng(5); g = lambda s: (lambda q: q / q.std())(gf(rng.normal(size=y.shape), s, mode='wrap'))
    n3, n20 = g(2), g(18); a = (x - 8) / (W - SK - 16) * 2 * np.pi; q = .125 + (y - 190) / (H - 200) * .215
    tw = np.sin((x * 1.0 + y) * 2 * np.pi / 4.); C = A(.082, .088, .108) * (1 + .16 * tw + .05 * n3 + .10 * n20)[..., None]; h = .05 * tw + .02 * n3
    fo = folds(a, q) * 1000 * sm(.14, .158, q); C *= np.clip(1 + .11 * fo, .55, 1.4)[..., None]   # light catches the ridges, the valleys stay dark
    st = np.exp(-((y - vv_(.1445)) / 1.6) ** 2) * (np.sin(x * .7) > -.2); h -= .25 * st; C *= 1 - .3 * st[..., None]
    for sx in (.50 * (W - SK), W - SK - 22): s = np.exp(-((x - sx) / 2.2) ** 2) * (y > 190); h -= .35 * s; C *= 1 - .45 * s[..., None]   # the two seams
    lin = sm(188, 178, y) * (y > 164); C = C * (1 - lin[..., None]) + A(.05, .05, .06) * lin[..., None]; C[y > 1012] = .012
    wv = np.sin(x * 2.1) * np.sin(y * 2.1); K = A(.80, .785, .74) * (1 + .02 * wv + .012 * n3)[..., None]; s = np.exp(-((y - 118) / 1.3) ** 2) * (np.sin(x * .8) > -.3); K *= 1 - .16 * s[..., None]; K *= (1 - .35 * sm(130, 158, y) - .45 * sm(58, 20, y))[..., None]; hk = .03 * wv - .2 * s; k = y < 164; C[k], h[k] = K[k], hk[k]
    if z:
        d = sm(-.9 * k, 1.5, g(16) * .7 + g(6) * .5)[..., None]; C = C * (1 - .55 * d) + np.where(k[..., None], A(.30, .27, .18), A(.17, .135, .09)) * .55 * d
        e = (sm(1.2 + .7 * k, 2.8 + .7 * k, g(20) + .3 * g(5) + 1.0 * sm(380, 190, y) + .3 * k))[..., None]; C = C * (1 - .85 * e) + np.where(k[..., None], A(.27, .055, .04), A(.105, .022, .018)) * .85 * e; f = sm(230, 186, y) * (y > 186) * sm(-.2, 1, n3); C = C * (1 - .6 * f[..., None]) + A(.24, .22, .19) * .6 * f[..., None]
    return C, h
vv_ = lambda q: 190 + (q - .125) / .215 * (H - 200)

def button():
    y, x = np.mgrid[-24:24, -24:24] + .5; r = np.hypot(x, y); C = A(.06, .05, .045) * (1 + 1.1 * np.exp(-((r - 14) / 2.) ** 2) + .5 * (r > 17))[..., None]
    for i in range(4): C[np.hypot(x - 4.2 * (-1) ** i, y - 4.2 * (-1) ** (i // 2)) < 2] = .012
    return C
def bump(h, mm):
    """height in mm -> normal picture; mm = size of a pixel in mm"""
    gx, gy = cv2.Sobel(h, cv2.CV_64F, 1, 0, ksize=3) / 8 / mm, cv2.Sobel(h, cv2.CV_64F, 0, 1, ksize=3) / 8 / mm; n = unit(np.stack([-gx, gy, np.ones_like(gx)], -1)); return n
def save(name, V, N, U, F):
    b, bv, ac = bytearray(), [], []
    def add(a, t, ty, target, mm=False):
        while len(b) % 4: b.append(0)
        a = np.ascontiguousarray(a, t); bv.append(dict(buffer=0, byteOffset=len(b), byteLength=a.nbytes, target=target)); b.extend(a.tobytes()); d = dict(bufferView=len(bv) - 1, componentType={'<f4': 5126, '<u2': 5123}[t], count=a.size if ty == 'SCALAR' else len(a), type=ty)
        if mm: d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        ac.append(d); return len(ac) - 1
    at = dict(POSITION=add(V, '<f4', 'VEC3', 34962, True), NORMAL=add(N, '<f4', 'VEC3', 34962), TEXCOORD_0=add(U, '<f4', 'VEC2', 34962)); i = add(F.ravel(), '<u2', 'SCALAR', 34963)
    while len(b) % 4: b.append(0)
    j = dict(asset=dict(version='2.0', generator='meshmoor tools/cruise/hands.py'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name='hand', mesh=0)], meshes=[dict(name='person', primitives=[dict(attributes=at, indices=i, material=0)])], materials=[dict(name='Person', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.74), normalTexture=dict(index=1), doubleSided=True)],
             textures=[dict(source=0, sampler=0), dict(source=1, sampler=0)], images=[dict(uri=f'../tex/{name}_c.jpg'), dict(uri=f'../tex/{name}_n.jpg')], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], accessors=ac, bufferViews=bv, buffers=[dict(byteLength=len(b))])
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4); open(OUT + name + '.glb', 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(b)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(b), b'BIN\0') + b)

def main():
    Vh, F = base('hands_human'); Vz, _ = base('hands_zombie'); key = np.unique(np.round(Vh, 6), axis=0, return_inverse=True)[1].ravel(); use = np.unique(F); first = np.full(key.max() + 1, -1); first[key[use[::-1]]] = use[::-1]; ids = np.flatnonzero(first >= 0); re = np.full(len(first), -1); re[ids] = np.arange(len(ids)); Vh, Vz, F = Vh[first[ids]], Vz[first[ids]], re[key[F]]
    F = F[Vh[F][:, :, 2].min(1) < .150]; Vh[:, 2] = np.minimum(Vh[:, 2], .160); Vz[:, 2] = np.minimum(Vz[:, 2], .160); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; k = np.unique(F); r = np.full(len(Vh), -1); r[k] = np.arange(len(k)); Vh, Vz, F = Vh[k], Vz[k], r[F]
    for A_ in (Vh, Vz): k = sm(.128, .150, A_[:, 2])[:, None]; c = centre(A_[:, 2]); A_[:, :2] = c + (A_[:, :2] - c) * (1 - .10 * k)   # thinner where the cloth covers it
    find_nails(Vh, F); UV, lab = unwrap(Vh, F); Nh = normals(Vh, F); flat_uv = UV.reshape(-1, 2); corner = np.stack([F.ravel(), np.round(flat_uv[:, 0] * 1e5), np.round(flat_uv[:, 1] * 1e5)], 1).astype(int); _, one, inv = np.unique(corner, axis=0, return_index=True, return_inverse=True); vi = F.ravel()[one]; uvs = flat_uv[one]; Fs = inv.reshape(-1, 3)
    R, m = raster(uvs, Fs, [Vh[vi], Nh[vi]]); X, Nn = R[..., :3], unit(R[..., 3:]); mm = 1000 * np.sqrt(np.abs(np.linalg.norm(np.cross(Vh[F[:, 1]] - Vh[F[:, 0]], Vh[F[:, 2]] - Vh[F[:, 0]]), axis=1)).sum() / np.abs(np.linalg.det(np.stack([(UV[:, i] - UV[:, 0]) * [W, H] for i in (1, 2)], 1))).sum())
    for z, name, Vb in ((0, 'hands_human', Vh), (1, 'hands_zombie', Vz)):
        w, ref = warp(z), drawing(z); C, h = skin(X, Nn, z, w, ref); shade = 1 - .35 * sm(.095, .125, X[..., 2]); C = C * shade[..., None]; Cv, hv = skin(Vh, Nh, z, w, ref)
        N0 = normals(Vb, F); V = Vb + N0 * np.clip(low(Vh, h, X, m), -.5, .9)[:, None] * 1e-3 * (1.1 if z else .9); N0 = normals(V, F)
        I, G = np.zeros((H, W, 3)), np.zeros((H, W, 3)); cc, hc = cloth(z); far = sm(5, 22, edt(~m))[..., None]; C = C * (1 - far) + C[m].mean(0) * far; h = h * (1 - far[..., 0]); I[:, :SK], I[:, SK:] = C, cc; bx, by = BTN; I[by - 24:by + 24, bx - 24:bx + 24] = button(); h[by - 24:by + 24, bx - 24:bx + 24] = 0; G[:, :SK], G[:, SK:] = bump(h, mm), bump(hc, .8)
        M = Mesh(); M.add(V[vi], uvs, Fs, N0[vi]); sleeve(M, z); V, N, U, FF = np.concatenate(M.V), np.concatenate(M.N), np.concatenate(M.U), np.concatenate(M.F); save(name, V, N, U, FF)
        cv2.imwrite(TEX + name + '_c.jpg', (np.clip(I, 0, 1) * 255).round().astype(np.uint8)[..., ::-1], [1, Q[0]]); G = cv2.resize(G, (W * 2 // 3, H * 2 // 3), interpolation=cv2.INTER_AREA); cv2.imwrite(TEX + name + '_n.jpg', (unit(G) * 127.5 + 127.5).round().astype(np.uint8)[..., ::-1], [1, Q[1]])
        s = [os.path.getsize(p) for p in (OUT + name + '.glb', TEX + name + '_c.jpg', TEX + name + '_n.jpg')]; print(name, len(FF), 'tris', s, sum(s), V.min(0).round(3), V.max(0).round(3), 'mm/px %.2f' % mm)
Q = (89, 84)
def low(P, h, X, m):
    """the broad part of the height picture, at the corner points of the mesh"""
    T = cKDTree(X[m][::7]); d, i = T.query(P, k=60); v = h[m][::7][i]; w = np.exp(-(d / .0025) ** 2); return (v * w).sum(1) / (w.sum(1) + 1e-9)
if __name__ == '__main__': main()
