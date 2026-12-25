"""The nine people under water in 路燈: clothes that were really simulated (loose, almost weightless, a slow current), hair that floats, nine stances.
  python3 tools/drowned/people.py [1 4 9]     all nine or some; writes styles/modern/realistic/apparitions/drowned_N.glb
Needs: pip install bpy (only for its ray casts) numpy scipy scikit-image libigl fast_simplification. About one minute each.
build.mjs still holds the first versions and the spiral picture; after running that script, run this one again (it takes the picture and the size from
the files that are there, so run it on files of the same outer size). Everything is made here from athletes/athlete_normal.glb; stances and clothes are invented.
Order: shape the resting body -> sew clothes round it (distance fields, cut open at neck, cuffs and hem) -> move body to its stance while the cloth follows -> let
the current work -> bend everything softly into the old outer size -> drop what nobody can see -> write."""
import sys, json, struct, math
from pathlib import Path
import numpy as np, igl, fast_simplification
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.measure import marching_cubes

SHELF = Path(__file__).resolve().parents[2] / 'styles/modern/realistic'
CELL = .0125                                                  # metres between cloth points
KEYS, MOVE, SETTLE = 8, 36, 44                                # steps of the stance, frames to get there, frames in the current
TYPES = {5121: 'u1', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; COMPS = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * t
def linear(h): c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
_rng = np.random.default_rng(104); _N = gaussian_filter(_rng.standard_normal((48, 48, 48)), 1.0, mode='wrap'); _N /= _N.std()
def noise(p): return map_coordinates(_N, (np.asarray(p) % 48).reshape(-1, 3).T, order=1, mode='grid-wrap').reshape(np.shape(p)[:-1])
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return mix(b, a, h) - k * h * (1 - h)

# ---------- the body it starts from
def read(path):
    r = open(path, 'rb').read(); n = struct.unpack('<I', r[12:16])[0]; J = json.loads(r[20:20 + n]); B = r[28 + n:]
    def get(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; c = COMPS[a['type']]; d = np.dtype(TYPES[a['componentType']])
        return np.ndarray((a['count'], c), d, B, v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride', d.itemsize * c), d.itemsize)).copy()
    return J, B, get
J0, _, get0 = read(SHELF / 'athletes/athlete_normal.glb'); PR = J0['meshes'][0]['primitives']; A0 = PR[0]['attributes']
REST = get0(A0['POSITION']).astype(float); JI = get0(A0['JOINTS_0']).astype(int); WT = get0(A0['WEIGHTS_0']).astype(float); WT = WT / (255 if WT.max() > 1.5 else 1); WT /= WT.sum(1, keepdims=True)
PART = {J0['materials'][p['material']]['name']: get0(p['indices']).reshape(-1, 3).astype(int) for p in PR}
JOINT = J0['skins'][0]['joints']; NAMES = [J0['nodes'][i]['name'] for i in JOINT]; UP = {c: i for i, n in enumerate(J0['nodes']) for c in n.get('children', [])}; PARENT = [JOINT.index(UP[i]) if UP.get(i) in JOINT else -1 for i in JOINT]
W = np.zeros((len(REST), len(NAMES))); np.add.at(W, (np.arange(len(REST))[:, None], JI), WT); ID = {n: i for i, n in enumerate(NAMES)}
def _deep(i): return 0 if PARENT[i] < 0 else 1 + _deep(PARENT[i])
ORDER = sorted(range(len(NAMES)), key=_deep)
def _place(i): n = J0['nodes'][i]; return np.array(n.get('translation', [0, 0, 0]), float) + (_place(UP[i]) if i in UP else 0)
BONE = np.array([_place(i) for i in JOINT])

CLOSE = .075
class Body:
    """the athlete, reshaped; build = shoulders, waist, hips (1 = as he is), limb = thickness of arms and legs"""
    def __init__(s, build, limb, belly, bust=0):
        sh, wa, hi = build
        def wide(y): return np.where(y > 1.50, mix(sh, 1, ss(1.50, 1.60, y)), np.where(y > 1.10, mix(wa, sh, ss(1.12, 1.38, y)), mix(hi, wa, ss(.94, 1.10, y))))
        P = REST.copy(); arm = W[:, [ID[n + k] for n in ('sh', 'el', 'wr', 'hand') for k in 'LR']].sum(1); leg = W[:, [ID[n + k] for n in ('th', 'kn', 'ft', 'toe') for k in 'LR']].sum(1)
        for a, b in (('sh', 'el'), ('el', 'wr'), ('th', 'kn'), ('kn', 'ft')):
            for k in 'LR':
                p, q = BONE[ID[a + k]], BONE[ID[b + k]]; d = (q - p) / np.linalg.norm(q - p); o = REST - p; r = o - (o @ d)[:, None] * d; P += r * (limb - 1) * (W[:, ID[a + k]] * ss(-.02, .10, o @ d))[:, None]
        y, side = REST[:, 1], np.sign(REST[:, 0]); torso = np.clip(1 - arm - leg, 0, 1)
        P[:, 0] += torso * REST[:, 0] * (wide(y) - 1) + arm * side * .201 * (sh - 1) + leg * side * .116 * (hi - 1)
        t = torso + leg * ss(.80, .95, y); P[:, 2] += t * (P[:, 2] + .02) * (np.clip(wide(y), .8, 1.3) - 1) * .55; front = ss(.0, .06, REST[:, 2])
        P[:, 2] += t * front * (belly * np.clip(1 - ((y - 1.07) / .22) ** 2, 0, 1) + bust * np.exp(-((y - 1.33) / .07) ** 2 - ((np.abs(REST[:, 0]) - .075) / .06) ** 2))
        s.rest = P; s.bone = BONE.copy(); s.bone[:, 0] *= [sh if n[:2] in ('sh', 'el', 'wr', 'ha') else hi if n[:2] in ('th', 'kn', 'ft', 'to') else 1 for n in NAMES]
        for n in NAMES:
            if n[:2] in ('el', 'wr', 'ha'): s.bone[ID[n], 0] = BONE[ID[n], 0] + math.copysign(.201 * (sh - 1), BONE[ID[n], 0])
            if n[:2] in ('kn', 'ft', 'to'): s.bone[ID[n], 0] = BONE[ID[n], 0] + math.copysign(.116 * (hi - 1), BONE[ID[n], 0])
        P, M = s.skin(dict(thL=(0, 0, CLOSE), thR=(0, 0, -CLOSE))); s.rest = P; s.bone = M[:, :3, 3].copy()            # legs closer together, so skirts can be narrow
    def frames(s, pose, t=1):
        M = np.zeros((len(NAMES), 4, 4))
        for i in ORDER:
            n = NAMES[i]; L = np.eye(4); L[:3, :3] = Rotation.from_euler('XYZ', np.array(pose.get(n, (0, 0, 0)), float) * t).as_matrix(); L[:3, 3] = s.bone[i] - (s.bone[PARENT[i]] if PARENT[i] >= 0 else 0); M[i] = (M[PARENT[i]] if PARENT[i] >= 0 else np.eye(4)) @ L
        return M
    def skin(s, pose, t=1, pts=None, w=None):
        """points of the resting body (or of clothes round it) in the stance; the feet are put back on the ground"""
        M = s.frames(pose, t); off = np.eye(4)[None].repeat(len(NAMES), 0); off[:, :3, 3] = -s.bone; K = M @ off
        def go(p, w): return np.einsum('vk,kij,vj->vi', w, K[:, :3], np.c_[p, np.ones(len(p))])
        low = go(s.rest, W)[np.unique(PART['Leather']), 1].min() + .006; q = go(s.rest if pts is None else pts, W if w is None else w); q[:, 1] -= low; M[:, 1, 3] -= low; return q, M

def tight(v, f): u, i = np.unique(f, return_inverse=True); return v[u], i.reshape(-1, 3), u
def distance(v, f, p):
    a, b, _ = tight(v, f); return igl.signed_distance(p.reshape(-1, 3), a, b, sign_type=igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER)[0].reshape(p.shape[:-1])
def cone(p, a, b, ra, rb): d = b - a; t = np.clip((p - a) @ d / (d @ d), 0, 1); return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - mix(ra, rb, t)
def tube(p, rows):
    """an upright tube; rows = (height, half width, half depth, middle z) from low to high"""
    r = np.array(rows, float); y = p[..., 1]; w, d, z = (np.interp(y, r[:, 0], r[:, i]) for i in (1, 2, 3)); D = (np.hypot(p[..., 0] / w, (p[..., 2] - z) / d) - 1) * np.minimum(w, d); return np.maximum(D, np.maximum(r[0, 0] - y, y - r[-1, 0]))
def grid(lo, hi, h=CELL): ax = [np.arange(a, b + h, h) for a, b in zip(lo, hi)]; return ax, np.stack(np.meshgrid(*ax, indexing='ij'), -1)

# ---------- sewing, round the resting body (arms half out, legs apart)
def cut_open(D, ax, cut, h=CELL):
    """surface of D; faces where cut > 0 are the openings"""
    v, f, _, _ = marching_cubes(gaussian_filter(D, .9), 0); v = v * h + [a[0] for a in ax]
    f = f[(cut(v)[f] <= 0).all(1)]; v, f, _ = tight(v, f.astype(int)); C = pieces(len(v), f); big = np.argmax(np.bincount(C)); f = f[C[f[:, 0]] == big]; v, f, _ = tight(v, f)
    nb = [[] for _ in v]; e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0); edge = rim(f); inner = np.ones(len(v), bool); inner[edge] = False
    cnt = np.bincount(e.ravel(), minlength=len(v))[:, None]
    er = rim_edges(f); rc = np.bincount(er.ravel(), minlength=len(v))[:, None]
    for _ in range(6):                                        # even out the points, straighten the cut
        s = np.zeros_like(v); np.add.at(s, e[:, 0], v[e[:, 1]]); np.add.at(s, e[:, 1], v[e[:, 0]]); r = np.zeros_like(v); np.add.at(r, er[:, 0], v[er[:, 1]]); np.add.at(r, er[:, 1], v[er[:, 0]])
        v = np.where(inner[:, None], mix(v, s / cnt, .5), mix(v, r / np.maximum(rc, 1), .5))
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); g = [map_coordinates(q, ((v[f[:, 0]] - [a[0] for a in ax]) / h).T, order=1) for q in np.gradient(D)]
    return v, f if (c * np.stack(g, 1)).sum() > 0 else f[:, ::-1]
def pieces(n, f):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    k, c = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (n, n)), directed=False); return c
def rim_edges(f): e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, c = np.unique(e, axis=0, return_counts=True); return u[c == 1]
def rim(f): return np.unique(rim_edges(f))

def upper(b, o):
    """shirt, dress or coat. hem = height, ease = gap to the body, sleeve = 0 none ... 1 elbow ... 2 wrist, bell = extra width at the cuff, skirt = rows of a tube below the waist, open = front cut (half gap)"""
    B = b.bone; allbody = np.concatenate([PART[k] for k in ('Shirt', 'Pants', 'Skin')]); ax, p = grid((-.62, o['hem'] - .06, -.36), (.62, 1.66, .40)); D = distance(b.rest, allbody, p); y = p[..., 1]
    D = gaussian_filter(D, 1.4) - o.get('ease', .014) - o.get('loose', .02) * ss(1.38, 1.10, y); L = o.get('sleeve', .7)
    D = smin(D, tube(p, o['skirt']), .05) if 'skirt' in o else D
    for k in 'LR':
        s, e, w = B[ID['sh' + k]], B[ID['el' + k]], B[ID['wr' + k]]; r = o.get('arm', .062); D = smin(D, cone(p, s, e, r + .006, r), .03)
        if L > 1: D = smin(D, cone(p, e, w + (w - e) * .15, r, r + o.get('bell', 0)), .02)
    def cut(v):
        c = np.maximum(o['hem'] + o.get('ragged', .012) * noise(v * 9 + 3) - v[:, 1], -1); q = v - [0, o.get('neck', 1.535), .035]; h = q @ [0, .86, .51]; r = np.hypot(q[:, 0], q @ [0, -.51, .86]); c = np.maximum(c, np.where(r < o.get('collar', .10), h, -1))
        for k in 'LR':
            s, e, w = B[ID['sh' + k]], B[ID['el' + k]], B[ID['wr' + k]]; d1, d2 = e - s, w - e; t1 = (v - s) @ d1 / (d1 @ d1); t2 = (v - e) @ d2 / (d2 @ d2); off = lambda a, d, t: np.linalg.norm(v - a - np.clip(t, 0, 1.6)[:, None] * d, axis=1); far = (np.abs(v[:, 0]) > abs(s[0]) + .03) & (np.sign(v[:, 0]) == np.sign(s[0])) & (np.minimum(off(s, d1, t1), off(e, d2, t2)) < .115)
            c = np.maximum(c, np.where(far, (t1 - L) * .27 if L <= 1 else (t2 - (L - 1)) * .14, -1))
        if 'open' in o: c = np.maximum(c, np.where(v[:, 2] > .02, o['open'] - np.abs(v[:, 0] - .01), -1))
        return c
    v, f = cut_open(D, ax, cut); far = np.abs(v[:, 0]) / .2; hold = ss(1.44, 1.50, v[:, 1]) * ss(1.35, .8, far); e = rim(f); hold[e] = np.maximum(hold[e], ss(1.42, 1.46, v[e, 1]) * (np.abs(v[e, 0]) < .16))
    if L > 1:                                                 # long sleeves stay down
        for k in 'LR': e, w = B[ID['el' + k]], B[ID['wr' + k]]; t = (v - e) @ (w - e) / ((w - e) @ (w - e)); hold = np.where(np.abs(v[:, 0]) > abs(e[0]) - .03, np.where(np.sign(v[:, 0]) == np.sign(e[0]), np.maximum(hold, .22 * ss(L - 1.5, L - 1.1, t)), hold), hold)
    if o.get('belt'): hold = np.maximum(hold, ss(.03, .012, np.abs(v[:, 1] - o['belt'])) * .7)
    return v, f, hold
def skirt(b, o):
    ax, p = grid((-.5, o['hem'] - .06, -.4), (.5, 1.16, .42)); D = distance(b.rest, np.concatenate([PART['Shirt'], PART['Pants']]), p); D = np.where(p[..., 1] > .93, D - .010, 1); D = smin(D, tube(p, o['skirt']), .03)
    v, f = cut_open(D, ax, lambda v: np.maximum(o['hem'] + .012 * noise(v * 9) - v[:, 1], v[:, 1] - 1.09)); return v, f, ss(1.045, 1.07, v[:, 1])
def trousers(b, o):
    B = b.bone; ax, p = grid((-.42, o['hem'] - .06, -.30), (.42, 1.17, .36)); D = distance(b.rest, np.concatenate([PART['Pants'], PART['Leather'], PART['Shirt'], PART['Socks']]), p); y = p[..., 1]; D = np.where(y < .17, 1, gaussian_filter(D, 1.2)) - .009
    for k in 'LR':
        h, n, a = B[ID['th' + k]], B[ID['kn' + k]], B[ID['ft' + k]]; D = smin(D, cone(p, h + [0, -.06, 0], n, o['wide'][0], o['wide'][1]), .03); D = smin(D, cone(p, n, a + (a - n) * .1, o['wide'][1], o['wide'][2]), .02)
    v, f = cut_open(D, ax, lambda v: np.maximum(o['hem'] + .008 * noise(v * 11) - v[:, 1], v[:, 1] - 1.09)); return v, f, ss(1.03, 1.06, v[:, 1])

# ---------- the current: loose cloth in slow water
FRAMES, SUB = 40, 8                                           # pictures a second, steps in each
def simulate(b, pose, clothes, water, seed, room):
    """clothes = [(v, f, hold, (slack, bend))] inner first; each settles on the body and on the ones before it. Points on threads (threads may not stretch, folds resist a
    little), carried by the water that goes through them, pushed out of the body and off each other, and kept in the room (low, high) the old model took. Returns the points in the stance."""
    from scipy.sparse import coo_matrix
    solid = np.concatenate([PART[k] for k in ('Shirt', 'Pants', 'Skin', 'Leather', 'Socks')]); _, bf, bu = tight(b.rest, solid); bv, near = b.rest[bu], cKDTree(b.rest[bu]); keys = [b.skin(pose, i / KEYS)[0][bu] for i in range(KEYS + 1)]
    moving = lambda K, t: mix(K[min(int(t * KEYS), KEYS - 1)], K[min(int(t * KEYS), KEYS - 1) + 1], t * KEYS - min(int(t * KEYS), KEYS - 1)); d = np.array(water['drift'][:3], float); d *= water['drift'][3] * .1 / np.linalg.norm(d); out = []; dt = 1 / FRAMES / SUB
    for v, f, hold, (slack, stiff) in clothes:
        n = len(v); q, j = near.query(v, 12); w = 1 / (q + .01) ** 2; w = np.einsum('vk,vkj->vj', w / w.sum(1, keepdims=True), W[bu[j]]); goal = [b.skin(pose, i / KEYS, v, w)[0] for i in range(KEYS + 1)]
        he = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); op = np.r_[f[:, 2], f[:, 0], f[:, 1]]; k = np.sort(he, 1) @ [n, 1]; o = np.argsort(k, kind='stable'); same = k[o][1:] == k[o][:-1]; threads = np.unique(np.sort(he, 1), axis=0); folds = np.c_[op[o][1:][same], op[o][:-1][same]]
        E = np.concatenate([threads, folds]); size = np.linalg.norm(v[E[:, 0]] - v[E[:, 1]], axis=1) * (1 + slack); size[:len(threads)] = mix(size[:len(threads)], CELL * .95 * (1 + slack), .25); push = np.r_[np.ones(len(threads)), np.full(len(folds), stiff)]
        free = 1 - hold ** 2 * .999; a, c = E.T; tot = free[a] + free[c] + 1e-9; ka, kc = push * free[a] / tot, push * free[c] / tot; ends = np.maximum(np.bincount(E.T.ravel(), np.r_[push, push], n), 1); spread = coo_matrix((np.r_[ka, -kc], (np.r_[a, c], np.tile(np.arange(len(E)), 2))), (n, len(E))).tocsr()
        x = goal[0].copy(); vel = np.zeros_like(x)
        puff = (water.get('puff', 0) * ss(1.0, .55, v[:, 1]))[:, None]                      # skirts and coats stand off
        for fr in range(MOVE + SETTLE):
            t0, t1 = min(1, fr / MOVE), min(1, (fr + 1) / MOVE); B = moving(keys, t1); sd, _, near_, _ = igl.signed_distance(x, B, bf, sign_type=igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER)[:4]; sd = np.nan_to_num(sd, nan=1e-6); bn = (x - near_) * np.sign(sd)[:, None]; bn /= np.linalg.norm(bn, axis=1, keepdims=True) + 1e-9; walls = [(near_, bn, .005, sd > -.06)]
            for u, g in out: s2, _, c2, n2 = igl.signed_distance(x, u, g, sign_type=igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[:4]; walls.append((c2, n2, .004, (np.abs(s2) < .035) & (cKDTree(u[rim(g)]).query(c2)[0] > .010)))   # not past its edge
            pr = cKDTree(x).query_pairs(.0085, output_type='ndarray'); pr = pr[np.linalg.norm(v[pr[:, 0]] - v[pr[:, 1]], axis=1) > .018]
            for st in range(SUB):
                t = mix(t0, t1, (st + 1) / SUB); nn = np.zeros_like(x); cr = np.cross(x[f[:, 1]] - x[f[:, 0]], x[f[:, 2]] - x[f[:, 0]])
                for i in range(3): nn += np.stack([np.bincount(f[:, i], cr[:, m], n) for m in range(3)], 1)
                nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12; time = (fr + st / SUB) * .012
                flow = d * min(1, fr / MOVE + .2) + water.get('swirl', 4) * .045 * np.stack([noise(x * 5.5 + [seed * 7.3 + m * 15, time * 4, m * 5]) for m in range(3)], 1) * [1, .35, 1]; rel = flow - vel
                vel += dt * (7 * np.einsum('ij,ij->i', rel, nn)[:, None] * nn + 1.2 * rel + [0, -water.get('fall', .9) * 1.1, 0]); vel += dt * puff * (x - B[:, :].mean(0)) * [1, 0, 1]; y = x + vel * dt * free[:, None]
                y += (moving(goal, t) - y) * (hold ** 2)[:, None] * .5
                for it in range(4):
                    e = y[c] - y[a]; L = np.linalg.norm(e, axis=1) + 1e-12; y += (spread @ (e * ((L - size) / L)[:, None])) * (.9 / ends)[:, None]
                if len(pr): e = y[pr[:, 1]] - y[pr[:, 0]]; L = np.linalg.norm(e, axis=1) + 1e-9; h = (e / L[:, None]) * (np.clip(.0085 - L, 0, .004) * .4)[:, None]; [np.add.at(y[:, m], pr[:, 0], -h[:, m]) or np.add.at(y[:, m], pr[:, 1], h[:, m]) for m in range(3)]
                for c0, cn, gap, on in walls: h = np.einsum('ij,ij->i', y - c0, cn); y += cn * (np.clip(gap - h, 0, .02) * on)[:, None]
                far = np.maximum(y - room[1] * .88, 0) + np.minimum(y - room[0] * .88, 0); far[:, 1] = 0; y -= far * .012 * min(1, fr / MOVE)
                y[:, 1] = np.maximum(y[:, 1], .004)
                vel = (y - x) / dt * .985; sp = np.linalg.norm(vel, axis=1, keepdims=True); vel *= np.minimum(1, 1.5 / (sp + 1e-9)); x = y
        if not np.isfinite(x).all(): raise SystemExit('the cloth blew up')
        out.append((x, f))
    return [u for u, _ in out]

# ---------- head
def dome(rx=.088, ry=.125, out=.098, R=12, A=36):             # the same bowl as in build.mjs, so the spiral looks as before
    r = np.linspace(0, 1, R + 1)[:, None]; a = np.linspace(0, 2 * np.pi, A + 1)[None]; o = np.ones_like(a)
    v = np.stack([np.cos(a) * r * rx, np.sin(a) * r * ry, (np.sqrt(np.maximum(0, 1 - r * r * .97)) * out - np.exp(-r * r * 9) * .05) * o], -1).reshape(-1, 3); u = np.stack([.5 + np.cos(a) * r * .5, .5 + np.sin(a) * r * .5], -1).reshape(-1, 2)
    k = (np.arange(R)[:, None] * (A + 1) + np.arange(A)).ravel(); f = np.concatenate([np.c_[k, k + A + 1, k + 1], np.c_[k + 1, k + A + 1, k + A + 2]]); return v, f[np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) > 1e-9], u
SKULL_AT, SKULL = np.array([0, .095, -.03]), np.array([.092, .112, .108])
def ball(nu, nv, c, r, bump=None):
    a = np.linspace(0, 2 * np.pi, nu + 1)[:-1]; t = np.linspace(0, np.pi, nv + 1)[1:-1]; d = np.concatenate([[[0, 1, 0]], np.stack([np.outer(np.sin(t), np.cos(a)), np.outer(np.cos(t), np.ones(nu)), np.outer(np.sin(t), np.sin(a))], -1).reshape(-1, 3), [[0, -1, 0]]])
    f = [(0, 1 + (j + 1) % nu, 1 + j) for j in range(nu)]; last = len(d) - 1
    for i in range(nv - 2):
        for j in range(nu): p, q = 1 + i * nu + j, 1 + i * nu + (j + 1) % nu; f += [(p, q, p + nu), (q, q + nu, p + nu)]
    f += [(last, 1 + (nv - 2) * nu + j, 1 + (nv - 2) * nu + (j + 1) % nu) for j in range(nu)]; k = 1 if bump is None else 1 + bump(d)[:, None]; return c + d * r * k, np.array(f)

def hair(o, H, solid, water, seed, room):
    """locks that leave the scalp, then go with the water. o: long, spread (how they differ), locks, wide, lift (how much they rise), curl, fringe. Returns points, faces, normals, tone"""
    rng = np.random.default_rng(seed); R = H[:3, :3]; at = lambda q: q @ R.T + H[:3, 3]; V, F, Nn, C = [], [], [], []; S = o.get('steps', 9); drift = np.array(water['drift'][:3], float); drift /= np.linalg.norm(drift); lean = np.array(o.get('lean', drift), float); n = 0; P, D0, L, G, TW, K = [], [], [], [], [], []
    while n < o['locks']:
        d = rng.standard_normal(3); d /= np.linalg.norm(d)
        if d[1] < -.35 or (d[2] > .30 and d[1] < .62): continue                                     # neck and face stay free
        if o.get('front') and (d[2] < .25 or d[1] < .66): continue
        if d[2] > .2 and rng.random() > o.get('fringe', .6): continue
        for q in range(o.get('bunch', 3)):
            e = d + rng.standard_normal(3) * .10; e /= np.linalg.norm(e); P.append(at(SKULL_AT + e * SKULL * .97)); D0.append(R @ e); K.append(n); L.append(o['long'] * (1 + rng.uniform(-1, .6) * o.get('spread', .35)) * (.55 if d[2] > .25 else 1)); TW.append(rng.uniform(0, 6.28)); n += 1
    P, D0, L, TW, K = map(np.array, (P, D0, L, TW, K)); guide = rng.standard_normal((n + 9, 3))[K]; path = [P]; fall = np.array([0, -1, 0.]) + D0[:, 1:2] * D0; d = D0 * (1 - o.get('lay', 0)) + (fall + D0 * [.5, 0, .5]) * o.get('lay', 0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; q = P.copy(); step = L[:, None] / S
    down = np.array([0, -1, 0.])
    for i in range(S):
        t = (i + 1) / S; w = np.stack([noise(q * 5 + 7 * seed + k * 13 + guide * .10) for k in range(3)], 1); side = np.where(D0[:, :1] > 0, 1, -1) * np.array([1, 0, 0])
        want = down * o.get('hang', .8) * (1 - t * o.get('lift', .6)) + lean * o.get('go', .7) * t + side * o.get('fan', .25) + w * o.get('wave', .55) + D0 * .35 * (1 - t) * (1 - o.get('lay', 0)) + guide * .10
        if o.get('curl'): a = i * o['curl'] + TW; want += (np.cos(a)[:, None] * np.cross(d, [0, 1, .2]) + np.sin(a)[:, None] * np.array([0, 1, 0])) * 1.3
        c = (room[0] + room[1]) / 2; x = (q - c) / (room[1] - c); want -= np.sign(x) * ss(.45, 1.0, np.abs(x)) * 2.2 * (x > [-9, 0, -9])
        want /= np.linalg.norm(want, axis=1, keepdims=True); d = mix(d, want, .45 if i else .25); d /= np.linalg.norm(d, axis=1, keepdims=True); q = q + d * step
        loc = (q - H[:3, 3]) @ R - SKULL_AT; r = np.linalg.norm(loc / (SKULL * 1.05), axis=1, keepdims=True); loc = np.where(r < 1, loc / np.maximum(r, 1e-6), loc)
        face = (loc[:, 2] > .05) & (loc[:, 1] < .075) & (np.abs(loc[:, 0]) < .115); keep = np.full(n, bool(o.get('front'))); loc[:, 0] += np.where(face & ~keep, np.sign(loc[:, 0]) * np.maximum(0, .12 - np.abs(loc[:, 0])) * .55, 0); loc[:, 2] = np.where(face & keep, np.maximum(loc[:, 2], .135), loc[:, 2]); q = (loc + SKULL_AT) @ R.T + H[:3, 3]
        s, _, c, nn = igl.signed_distance(q, *solid, sign_type=igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[:4]; q = np.where((s < .010)[:, None] & (q[:, 1:2] < H[1, 3] - .02), q + nn * (.010 - s)[:, None], q); path.append(q)
    X = np.stack(path, 1); T = np.gradient(X, axis=1); T /= np.linalg.norm(T, axis=2, keepdims=True) + 1e-9; mid = H[:3, 3] + R @ SKULL_AT
    for i in range(n):
        t = np.linspace(0, 1, S + 1); wd = o['wide'] * rng.uniform(.6, 1.3) * (np.minimum(1, .55 + t * 2.5)) * (1 - t ** 2.2) ; out = X[i] - mid; out /= np.linalg.norm(out, axis=1, keepdims=True); a = np.cross(T[i], out); a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; m = np.cross(a, T[i]); tw = (TW[i] - 3.1) * .22 + t * (TW[i] - 3.1) * .35
        a = a * np.cos(tw)[:, None] + m * np.sin(tw)[:, None]; k = len(V) and sum(map(len, V)); l, r = X[i] - a * wd[:, None], X[i] + a * wd[:, None]; pts = np.concatenate([l[:-1], r[:-1], X[i][-1:]]); V.append(pts); up = np.cross(a, T[i]); up *= np.sign((up * out).sum(1))[:, None] + 1e-6
        nl, nr = up * .75 - a * .5, up * .75 + a * .5; Nn.append(np.concatenate([nl[:-1], nr[:-1], up[-1:]])); shade = rng.uniform(.7, 1.25); tone = shade * mix(.6, 1.15, t); C.append(np.r_[tone[:-1], tone[:-1] * .85, tone[-1]])
        for j in range(S - 1): F += [(k + j, k + S + j, k + j + 1), (k + S + j, k + S + j + 1, k + j + 1)]
        F.append((k + S - 1, k + 2 * S - 1, k + 2 * S))
    N = np.concatenate(Nn); return np.concatenate(V), np.array(F), N / np.linalg.norm(N, axis=1, keepdims=True), np.concatenate(C)
def hood(H, seed):
    """a rain hood: pointed at the back, open round the face, fallen in folds"""
    ax, p = grid((-.22, -.20, -.26), (.22, .30, .20), .010); q = p - [0, .085, -.035]; r = np.hypot(np.hypot(q[..., 0] / .128, q[..., 1] / .158), q[..., 2] / .152); D = (r - 1) * .13; D = smin(D, cone(p, np.array([0, .14, -.09]), np.array([.02, .06, -.185]), .10, .040), .06); D = smin(D, cone(p, np.array([0, -.02, -.04]), np.array([0, -.13, -.05]), .105, .135), .05)
    D = D - .004 * np.sin(p[..., 2] * 40 + p[..., 1] * 45 + noise(p * 14)) * ss(.02, -.08, p[..., 2]) - .006 * noise(p * 12)
    v, f = cut_open(D, ax, lambda v: np.maximum(-.13 + .012 * noise(v * 20) - v[:, 1], np.minimum(v[:, 2] - .052 + .10 * np.maximum(0, v[:, 1] - .1), 1)), .010); return v @ H[:3, :3].T + H[:3, 3], f

# ---------- finishing
def normals(v, f): n = np.nan_to_num(igl.per_vertex_normals(v, f, igl.PER_VERTEX_NORMALS_WEIGHTING_TYPE_AREA)); n[np.linalg.norm(n, axis=1) < .5] = [0, 0, 1]; return n
def fewer(v, f, want, back=None):
    """lighter mesh that keeps the normals of the heavy one"""
    n0 = normals(v, f); a, b = v.astype('f4'), f.astype('i4')
    for ag in (3, 5, 7):
        if len(b) > want * 1.02: a, b = fast_simplification.simplify(a, b, target_count=int(want), agg=ag)
    a, b, _ = tight(np.asarray(a, float), np.asarray(b, int)); c = np.cross(a[b[:, 1]] - a[b[:, 0]], a[b[:, 2]] - a[b[:, 0]]); b = b[np.linalg.norm(c, axis=1) > 1e-9]; a, b, _ = tight(a, b)
    d, i = cKDTree(v).query(a, 4); w = 1 / (d + 1e-4); own = normals(a, b); w = w * np.maximum(np.einsum('vkj,vj->vk', n0[i], own), .02); n = np.einsum('vk,vkj->vj', w, n0[i]); m = np.linalg.norm(n, axis=1, keepdims=True); return a, b, np.where(m > 1e-9, n / np.maximum(m, 1e-9), own)
DIRS = (lambda k: np.stack([np.sqrt(1 - (1 - 2 * k / 63) ** 2) * np.cos(k * 2.39996), 1 - 2 * k / 63, np.sqrt(1 - (1 - 2 * k / 63) ** 2) * np.sin(k * 2.39996)], 1))(np.arange(64))
class Seen:
    """what can be seen, how dark it is"""
    def __init__(s, parts):
        import bpy; from mathutils.bvhtree import BVHTree; k = 0; V, F = [], []
        for v, f in parts: V.append(v); F.append(f + k); k += len(v)
        s.t = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())
    def light(s, v, n, both):
        """share of open directions on the outside, and on the inside"""
        a, b = np.zeros(len(v)), np.zeros(len(v))
        for i in range(len(v)):
            c = DIRS @ n[i]; o = v[i] + n[i] * .004; u = v[i] - n[i] * .004
            for d, q in zip(DIRS, c):
                if q > .08: a[i] += q * (s.t.ray_cast(o.tolist(), d.tolist(), 3)[0] is None)
                elif both and q < -.08: b[i] -= q * (s.t.ray_cast(u.tolist(), d.tolist(), 3)[0] is None)
        return a / 16, b / 16

def write(path, name, mats, nodes, png):
    """nodes = [(name, material, v, n, f, colour or None, uv or None)]"""
    bin_, views, acc = bytearray(), [], []
    def put(a, kind, target, norm=False, low=False):
        while len(bin_) % 4: bin_.append(0)
        view = {'buffer': 0, 'byteOffset': len(bin_), 'byteLength': a.nbytes, 'target': target}; row = a.itemsize * (a.shape[1] if a.ndim > 1 else 1)
        if a.ndim > 1 and row % 4: b = np.zeros((len(a), a.shape[1] + 1), a.dtype); b[:, :-1] = a; view.update(byteLength=b.nbytes, byteStride=row + a.itemsize); raw = b.tobytes()
        else: raw = a.tobytes()
        bin_.extend(raw); views.append(view); q = {'bufferView': len(views) - 1, 'componentType': {'f4': 5126, 'u2': 5123}[a.dtype.str[1:]], 'count': len(a), 'type': kind}
        if norm: q['normalized'] = True
        if low: q['min'], q['max'] = a.min(0).tolist(), a.max(0).tolist()
        acc.append(q); return len(acc) - 1
    G = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/drowned/people.py'}, 'scene': 0, 'scenes': [{'name': name, 'nodes': list(range(len(nodes)))}], 'nodes': [], 'meshes': [], 'materials': list(mats.values())}; order = list(mats)
    for nm, mat, v, n, f, c, uv in nodes:
        at = {'POSITION': put(v.astype('f4'), 'VEC3', 34962, low=True), 'NORMAL': put(n.astype('f4'), 'VEC3', 34962)}
        if uv is not None: at['TEXCOORD_0'] = put(uv.astype('f4'), 'VEC2', 34962)
        if c is not None: at['COLOR_0'] = put(np.round(np.clip(c, 0, 1) * 65535).astype('u2'), 'VEC3', 34962, True)
        G['nodes'].append({'name': nm, 'mesh': len(G['meshes'])}); G['meshes'].append({'name': nm, 'primitives': [{'attributes': at, 'indices': put(f.astype('u2').ravel(), 'SCALAR', 34963), 'material': order.index(mat), 'mode': 4}]})
    while len(bin_) % 4: bin_.append(0)
    views.append({'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(png)}); bin_.extend(png + b'\0' * (-len(png) % 4)); G.update(images=[{'name': 'spiral', 'mimeType': 'image/png', 'bufferView': len(views) - 1}], samplers=[{'wrapS': 10497, 'wrapT': 10497}], textures=[{'source': 0, 'sampler': 0}], bufferViews=views, accessors=acc, buffers=[{'byteLength': len(bin_)}])
    j = json.dumps(G, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); path.write_bytes(struct.pack('<4sIII4s', b'glTF', 2, 28 + len(j) + len(bin_), len(j), b'JSON') + j + struct.pack('<I4s', len(bin_), b'BIN\0') + bytes(bin_))

# ---------- the nine. zh, size, dyes and rough age are the ones of build.mjs. x tips forward, y turns, z swings sideways; L is the left side of the picture
SKIN = '#6f7f78'
def rows(*r): return sorted(r)
PEOPLE = {
 1: dict(size=.86, build=(.80, .84, 1.06), limb=.84, belly=0, bust=.035, legs=SKIN, shoes=None, dye='#8f978f',                                              # long hair, white dress: hangs in the water, hair all round her
         pose=dict(head=(.12, 0, .10), neck=(.05, 0, .05), shL=(.10, 0, .42), shR=(-.12, 0, -.50), elL=(-.25, 0, .10), elR=(-.45, 0, .0), thL=(.05, 0, 0.025), thR=(-.06, 0, -0.035), knL=(.10, 0, 0), knR=(.16, 0, 0)),
         garment=dict(hem=.30, ease=.012, loose=.012, sleeve=.75, arm=.060, neck=1.51, belt=1.12, ragged=.02, skirt=rows((.24, .30, .26, 0), (.6, .255, .215, 0), (.9, .20, .17, 0), (1.10, .135, .115, 0))),
         water=dict(drift=(.8, .10, -.45, 2.8), swirl=3.5, fall=.5, puff=14), hair=dict(long=.60, locks=246, wide=.0085, lay=.9, lift=1.05, go=.85, fan=.0, wave=.8, hang=1.0, steps=9, fringe=.4)),
 2: dict(size=.98, build=(1.08, 1.04, 1), limb=1, belly=.01, top='#4a5358', vest='#8a8f88', legs='#2f3638',                                                                # broad man, open work shirt blown out on one side, weight on one leg
         pose=dict(head=(.05, 0, -.14), chest=(0, .10, -.05), spine=(0, 0, .06), shL=(.25, 0, .55), shR=(-.10, 0, -.45), elL=(.2, 0, .1), elR=(-.35, 0, .1), thL=(-.10, 0, -0.055), thR=(.03, 0, -0.025), knL=(.20, 0, 0), knR=(.02, 0, 0)),
         shirt=dict(hem=.80, ease=.014, loose=.03, sleeve=1.75, arm=.064, bell=.012, open=.05, skirt=rows((.74, .255, .21, 0), (.95, .225, .185, 0), (1.1, .195, .165, 0))), trousers=dict(hem=.05, wide=(.108, .090, .100)),
         water=dict(drift=(-.6, .15, -.6, 2.6), swirl=4, fall=.5), hair=dict(long=.085, locks=190, wide=.0075, lift=1.2, go=.8, fan=.1, wave=.8, hang=.2, steps=5, fringe=.7)),
 3: dict(size=.85, build=(.80, .84, 1.08), limb=.84, belly=0, bust=.035, top='#6e4a44', legs='#6d7a74', dye='#2d3436',                                         # bob and short skirt, holds her own arm, knees together
         pose=dict(head=(0, .05, .20), neck=(0, 0, .12), shL=(-.10, 0, .52), shR=(-.30, 0, -.55), elL=(-.1, 0, .1), elR=(-.95, 0, -.75), thL=(-.03, 0, 0.055), thR=(-.10, 0, -0.085), knL=(.05, 0, 0), knR=(.18, 0, .02)),
         shirt=dict(hem=1.02, ease=.012, loose=.012, sleeve=.62, arm=.058), garment=dict(hem=.62, skirt=rows((.54, .265, .23, 0), (.75, .235, .20, 0), (.95, .195, .165, 0), (1.04, .150, .125, 0))),
         water=dict(drift=(-.8, .1, -.4, 2.6), swirl=3, fall=1.6, puff=16), hair=dict(long=.27, lay=.7, locks=200, wide=.0065, lift=1.4, go=1.1, fan=.10, wave=.6, hang=.7, steps=8, fringe=.5)),
 4: dict(size=.88, build=(.86, .92, .92), limb=.86, belly=.02, top='#77756a', vest='#94938a', legs='#4c4a42',                                                                  # bald and bent, arms hang free in front, cardigan and trousers far too wide
         pose=dict(spine=(.28, 0, 0), chest=(.20, 0, .03), neck=(-.05, 0, 0), head=(.12, 0, .10), shL=(-.62, 0, .52), shR=(-.48, 0, -.55), elL=(-.30, 0, .1), elR=(-.12, 0, -.1), thL=(-.14, 0, -0.015), thR=(-.02, 0, -0.005), knL=(.26, 0, 0), knR=(.14, 0, 0)),
         shirt=dict(hem=.82, ease=.016, loose=.03, sleeve=1.6, arm=.062, bell=.020, open=.035, skirt=rows((.76, .235, .22, -.01), (.95, .205, .185, 0), (1.1, .175, .155, 0))), trousers=dict(hem=.06, wide=(.112, .100, .108)),
         water=dict(drift=(.25, .25, -.95, 3.4), swirl=4, fall=.4), hair=None),
 5: dict(size=.95, build=(1.10, 1.30, 1.18), limb=1.14, belly=.11, top='#858d88', legs='#3b4240',                                                             # big man, arms float out, undershirt ridden up, legs apart
         pose=dict(head=(-.06, 0, .04), shL=(-.10, 0, .14), shR=(.05, 0, -.20), elL=(-.45, 0, .25), elR=(-.15, 0, -.05), thL=(-.03, 0, -0.095), thR=(.03, 0, 0.095), knL=(.04, 0, 0), knR=(.02, 0, 0)),
         shirt=dict(hem=.93, ease=.014, loose=.030, sleeve=.8, arm=.078, skirt=rows((.87, .285, .26, .04), (1.0, .275, .25, .05), (1.12, .25, .21, .03))), trousers=dict(hem=.07, wide=(.128, .108, .110)),
         water=dict(drift=(.5, .7, .1, 2.6), swirl=4, fall=.3), hair=dict(long=.06, locks=170, wide=.0075, lift=1.2, go=.6, fan=.1, wave=.8, hang=.1, steps=4, fringe=.6)),
 6: dict(size=.87, build=(.82, .86, 1.04), limb=.84, belly=0, bust=.03, top='#3e4744', legs='#2a2f2f', dye='#4b4438', bun=True,                                 # hair up, long coat come open, one foot behind
         pose=dict(head=(.02, -.10, .05), neck=(0, 0, -.05), shL=(.05, 0, .56), shR=(.12, 0, -.60), elL=(-.55, 0, .15), elR=(-.1, 0, 0), thL=(-.16, 0, 0.035), thR=(.10, 0, -0.055), knL=(.14, 0, 0), knR=(.12, 0, 0)),
         shirt=dict(hem=.98, ease=.008, loose=.004, sleeve=.35, arm=.054), trousers=dict(hem=.06, wide=(.082, .058, .054)), garment=dict(hem=.47, ease=.030, loose=.016, sleeve=1.7, arm=.066, bell=.016, open=.030, neck=1.53, skirt=rows((.32, .30, .27, 0), (.7, .255, .225, 0), (1.0, .20, .175, 0), (1.12, .165, .145, 0))),
         water=dict(drift=(.75, 0, -.5, 2.4), swirl=2.5, fall=1.9, puff=7), hair=dict(long=.17, spread=.8, locks=130, wide=.0055, lift=1.6, go=.8, fan=.2, wave=1.0, hang=.4, steps=7, fringe=.35)),
 7: dict(size=.97, build=(.96, .92, .92), limb=.94, belly=0, top='#39465a', legs='#4a5257',                                                                    # young and thin, one arm reaching, T-shirt full of water, hair straight up
         pose=dict(head=(-.08, 0, -.16), chest=(.05, -.12, -.03), shR=(-1.05, 0, -.45), elR=(.05, 0, -.1), shL=(.45, 0, .42), elL=(-.25, 0, .15), thL=(-.20, 0, -0.025), thR=(.12, 0, -0.015), knL=(.30, 0, 0), knR=(.18, 0, 0)),
         shirt=dict(hem=.84, ease=.016, loose=.030, sleeve=.95, arm=.074, skirt=rows((.78, .225, .20, 0), (.95, .205, .18, 0), (1.1, .18, .155, 0))), trousers=dict(hem=.06, wide=(.092, .072, .075)),
         water=dict(drift=(-.4, .75, -.5, 3.0), swirl=4.5, fall=.2), hair=dict(long=.15, locks=200, wide=.0070, lift=1.8, go=1.1, fan=.1, wave=.7, hang=.0, steps=6, fringe=.7, lean=(-.35, .9, -.2))),
 8: dict(size=.80, build=(.84, 1.06, 1.14), limb=.92, belly=.05, bust=.03, top='#6b5a6a', legs='#4d5650', grey=True,                                            # small old woman, white curls, long loose blouse, hands in front of her
         pose=dict(spine=(.26, 0, 0), chest=(.18, 0, 0), neck=(-.08, 0, 0), head=(.0, 0, .12), shL=(-.35, -.1, .58), shR=(-.40, .1, -.60), elL=(-.80, 0, .55), elR=(-.70, 0, -.60), thL=(-.12, 0, 0.015), thR=(-.16, 0, -0.025), knL=(.20, 0, 0), knR=(.26, 0, 0)),
         shirt=dict(hem=.68, ease=.014, loose=.020, sleeve=1.5, arm=.062, bell=.022, skirt=rows((.62, .275, .25, -.01), (.85, .245, .215, 0), (1.1, .195, .175, .01))), trousers=dict(hem=.12, wide=(.108, .098, .112)),
         water=dict(drift=(.35, .3, -.9, 3.0), swirl=4, fall=.35), hair=dict(long=.15, locks=210, wide=.0075, lift=1, go=.35, fan=.1, wave=.5, hang=-.1, curl=1.1, steps=7, fringe=.6)),
 9: dict(size=.94, build=(1.02, 1, 1), limb=1, belly=.01, top='#6f6b3c', legs='#30383a', dye='#77723f', hood=True,                                             # raincoat to the shins, hood up, the coat stands off like a bell
         pose=dict(head=(.20, 0, -.04), neck=(.06, 0, 0), shL=(.05, 0, .52), shR=(.0, 0, -.44), elL=(-.1, 0, .1), elR=(-.2, 0, .0), thL=(.04, 0, -0.015), thR=(-.06, 0, -0.005), knL=(.06, 0, 0), knR=(.12, 0, 0)),
         garment=dict(hem=.36, ease=.026, loose=.03, sleeve=1.95, arm=.076, bell=.022, neck=1.55, skirt=rows((.30, .325, .28, 0), (.7, .28, .24, 0), (1.0, .235, .20, 0), (1.12, .21, .18, 0))), trousers=dict(hem=.05, wide=(.100, .085, .092)),
         water=dict(drift=(-.6, .45, -.4, 2.8), swirl=3.5, fall=.3, puff=12), hair=dict(long=.045, locks=36, wide=.007, lift=.2, go=.1, fan=.0, wave=.4, hang=1.2, steps=5, fringe=1, front=True)),
}
BUDGET = 13900

def make(n, out, old):
    who = PEOPLE[n]; b = Body(who['build'], who['limb'], who['belly'], who.get('bust', 0)); pose = who['pose']; water = who['water']; sew = []; room = np.array([old['lo'], old['hi']]) / who['size']
    if 'trousers' in who: sew.append(('body', who['legs'], *trousers(b, who['trousers']), (.05, .12)))
    if 'shirt' in who: sew.append(('body', who['top'], *upper(b, who['shirt']), (.07, .12)))
    if 'garment' in who: sew.append(('garment', None, *(skirt if n == 3 else upper)(b, who['garment']), (.06, .16 if n != 9 else .5)))
    print(n, 'sewn', [len(s[3]) for s in sew], flush=True); cloth = simulate(b, pose, [s[2:] for s in sew], water, n, room); P, M = b.skin(pose); H = M[ID['head']]; print(n, 'settled', flush=True)
    parts = [(s[0], s[1], q, s[3]) for s, q in zip(sew, cloth)]                                                         # name, colour, v, f
    feet = PART['Leather'] if not who.get('shoes', 1) else PART['Leather'][(REST[PART['Leather'], 1] > .07).any(1)]; v, f, u = tight(P, np.concatenate([PART['Skin'], PART['Socks'], feet, PART['Pants']])); parts.append(('body', 'flesh', v, f)); v, f, u = tight(P, PART['Shirt']); parts.append(('body', who.get('vest', who.get('top', SKIN)), v, f))
    if who.get('shoes', 1):                                                                                             # plain shoes, grown round the feet
        for k in 'LR':
            c = P[np.unique(PART['Leather'])]; a = M[ID['ft' + k]][:3, 3]; c = c[(np.linalg.norm((c - a)[:, [0, 2]], axis=1) < .26) & (c[:, 1] < .12) & (np.sign(c[:, 0] - (M[ID['ftL']][0, 3] + M[ID['ftR']][0, 3]) / 2) == (-1 if k == 'L' else 1))]
            ax, p = grid(np.array([c[:, 0].min(), 0, c[:, 2].min()]) - .04, np.array([c[:, 0].max(), .10, c[:, 2].max()]) + .04, .008); D = gaussian_filter(distance(P, PART['Leather'], p), 1.5) - .015; D = np.maximum(D, .002 - p[..., 1]); q, g = cut_open(D, ax, lambda v: v[:, 1] - .088, .008); parts.append(('body', 'shoe', q, g))
    # soft bend into the old outer size, hair included
    solid = tight(np.concatenate([P] + cloth), np.concatenate([np.concatenate([PART[k] for k in ('Shirt', 'Pants', 'Skin')])] + [s[3] + len(P) + sum(map(len, cloth[:i])) for i, s in enumerate(sew)]))[:2]
    locks = hair(who['hair'], H, solid, water, n + 20, room) if who['hair'] else None; skull = ball(18, 11, SKULL_AT, SKULL * (1.03 if who['hair'] else 1)); skull = (skull[0] @ H[:3, :3].T + H[:3, 3], skull[1])
    bun = None
    if who.get('bun'): q, g = ball(20, 14, np.array([.012, .205, -.095]), np.array([.056, .050, .054]), lambda d: .10 * np.sin(np.arctan2(d[:, 2], d[:, 0]) * 3 + d[:, 1] * 6) + .05 * noise(d * 4)); bun = (q @ H[:3, :3].T + H[:3, 3], g)
    cap = hood(H, n) if who.get('hood') else None
    fv, ff, fu = dome(); face = ((fv + [0, .055, .045]) @ H[:3, :3].T + H[:3, 3], ff)
    S = who['size']; every = [p[2] for p in parts] + [x[0] for x in (locks, bun, cap, skull) if x is not None]; lo, hi = np.min([q.min(0) for q in every], 0) * S, np.max([q.max(0) for q in every], 0) * S; print(n, 'box', lo.round(3), hi.round(3), 'old', old['lo'].round(3), old['hi'].round(3), flush=True)
    def bend(q):
        q = q * S
        for a in range(3):
            for sg, got, want in ((1, hi[a], old['hi'][a]), (-1, -lo[a], -old['lo'][a])):
                if a == 1 and sg < 0: continue
                k = want * (.45 if a != 1 else .86); x = q[:, a] * sg; r = np.clip((x - k) / (got - k), 0, 1); m = (got - k) / (want - k)                       # past k: same slope at first, then packed or stretched
                q[:, a] = np.where(x > k, sg * (k + (want - k) * (r * m + (1 - m) * r ** 2 if .5 <= m <= 2 else r)), q[:, a])
        return q
    parts = [(a, c, bend(v), f) for a, c, v, f in parts]; face, skull = [(bend(v), f) for v, f in (face, skull)]
    if locks: locks = (bend(locks[0]), *locks[1:])
    if bun: bun = (bend(bun[0]), bun[1])
    if cap: cap = (bend(cap[0]), cap[1])
    seen = Seen([(v, f) for _, _, v, f in parts] + [face, skull] + [x[:2] for x in (bun, cap) if x])
    # what lies just under a coat goes, so nothing pokes through it
    under = {}; outer = [(v, f) for (a, c, v, f), _ in zip(parts, sew)]
    for i, (a, c, v, f) in enumerate(parts):
        hid = np.zeros(len(v), bool)
        for j, (ov, of) in enumerate(outer):
            if j > i or (i >= len(sew) and c != 'shoe'):
                d, _, near = igl.point_mesh_squared_distance(v, ov, of); hid |= (d < .016 ** 2) & (cKDTree(ov[rim(of)]).query(near)[0] > .03)
        under[i] = hid
    parts = [(a, c, *tight(v, f[~under[i][f].all(1)])[:2]) for i, (a, c, v, f) in enumerate(parts)]
    # how many triangles each part may have
    fixed = len(face[1]) + len(skull[1]) + (len(locks[1]) if locks else 0) + (len(bun[1]) if bun else 0); light = []; mats = {}; nodes = {}
    for a, c, v, f in parts + ([('hood', None, *cap)] if cap else []):
        nn = normals(v, f); step = fewer(v, f, min(len(f), 5000 if c == 'flesh' else 6000)); o, i = seen.light(step[0], step[2], c != 'flesh'); near = cKDTree(step[0]).query(v)[1]; vis = (o + i)[near] > .012; keep = vis[f].any(1); light.append((a, c, *tight(v, f[keep])[:2]))
    area = [np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1).sum() * (3.2 if c == 'flesh' else 1.8 if c == 'shoe' else 1) for _, c, v, f in light]; group = {}
    for (a, c, v, f), r in zip(light, area):
        q, g, nn = fewer(v, f, max(160, (BUDGET - fixed) * r / sum(area))); o, i = seen.light(q, nn, c != 'flesh'); o = np.maximum(o, i * .8); shade = mix(.62 if a in ('garment', 'hood') else .42, 1.2 if a in ('garment', 'hood') else 1.12, np.clip(o * 1.25, 0, 1)); y = q[:, 1]
        spot = np.clip(1 + .16 * noise(q * 9 + n) + .10 * noise(q * 30), .5, 1.4); ground = mix(.42, 1, ss(.1, 1.35, y))
        col = {'flesh': linear(SKIN) * .8, 'shoe': linear('#23292a') * .8}.get(c); col = np.ones(3) if a in ('garment', 'hood') else linear(c) * .72 if col is None else col
        if c == 'flesh' and 'trousers' not in who: leg = ss(.80, .75, y / S)[:, None]; col = mix(col[None], linear(who['legs'])[None] * .75, leg)
        C = np.clip(col * (shade * spot * (1 if a in ('garment', 'hood') else ground if c not in ('flesh',) else mix(.7, 1, ss(.1, .9, y))))[:, None], 0, 1); e = group.setdefault(a, []); e.append((q, nn, g, C))
    mats['Cloth'] = {'name': 'Cloth', 'doubleSided': True, 'pbrMetallicRoughness': {'roughnessFactor': .62, 'metallicFactor': 0}}; mats['SpiralFace'] = old['face']; hairy = {'name': 'Hair', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [.349, .376, .361, 1] if who.get('grey') else [.0196, .0275, .0275, 1], 'roughnessFactor': .4, 'metallicFactor': 0}}
    top = 'Hair' if who['hair'] else 'Bald'; mats[top] = hairy if who['hair'] else {'name': 'Bald', 'pbrMetallicRoughness': {'baseColorFactor': [*linear(SKIN).tolist(), 1], 'roughnessFactor': .5, 'metallicFactor': 0}}
    if who.get('dye'): mats['Dyed'] = {'name': 'Dyed', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [*linear(who['dye']).round(4).tolist(), 1], 'roughnessFactor': .55 if n != 9 else .35, 'metallicFactor': 0}}
    def join(g): k = np.cumsum([0] + [len(x[0]) for x in g]); return np.concatenate([x[0] for x in g]), np.concatenate([x[1] for x in g]), np.concatenate([x[2] + o for x, o in zip(g, k)]), np.concatenate([x[3] for x in g])
    streak = lambda v: np.clip(.75 + .22 * noise(v * [40, 9, 40]), .3, 1)[:, None].repeat(3, 1); L = []; v, nn, f, C = join(group['body']); L.append(('body', 'Cloth', v, nn, f, C, None)); L.append(('face', 'SpiralFace', face[0], normals(*face), face[1], None, fu)); L.append(('skull', top, skull[0], normals(*skull), skull[1], streak(skull[0]) if who['hair'] else None, None))
    if locks: L.append(('hair', 'Hair', locks[0], locks[2], locks[1], np.clip(locks[3] * .8, 0, 1)[:, None].repeat(3, 1), None))
    if bun: L.append(('bun', 'Hair', bun[0], normals(*bun), bun[1], streak(bun[0]), None))
    for a in ('garment', 'hood'):
        if a in group: v, nn, f, C = join(group[a]); L.append((a, 'Dyed', v, nn, f, C, None))
    write(out / f'drowned_{n}.glb', f'drowned_{n}', mats, L, old['png']); lo, hi = np.min([x[2].min(0) for x in L], 0), np.max([x[2].max(0) for x in L], 0); print(n, 'done', sum(len(x[4]) for x in L), 'tris', (out / f'drowned_{n}.glb').stat().st_size, 'bytes', 'size', (hi - lo).round(3), 'was', (old['hi'] - old['lo']).round(3), flush=True)

def before(n, folder):
    J, B, _ = read(folder / f'drowned_{n}.glb'); a = [J['accessors'][p['attributes']['POSITION']] for m in J['meshes'] for p in m['primitives']]; v = J['bufferViews'][J['images'][0]['bufferView']]; o = v.get('byteOffset', 0)
    return dict(lo=np.min([x['min'] for x in a], 0), hi=np.max([x['max'] for x in a], 0), png=B[o:o + v['byteLength']], face=next(m for m in J['materials'] if m['name'] == 'SpiralFace'))
if __name__ == '__main__':
    import os
    home = SHELF / 'apparitions'; out = Path(os.environ.get('OUT', home)); out.mkdir(exist_ok=True, parents=True)
    for n in [int(a) for a in sys.argv[1:]] or PEOPLE: make(n, out, before(n, home))
