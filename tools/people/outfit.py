"""Outfit worn over any body with the 15 bones: long raincoat, rain boots, old open-face helmet, black pleated mask (tiecuo #429).
  MH_DATA=<makehuman/data> python3 outfit.py <out folder>
Colours are vertex colours; the pictures are flat. The game moves every point with the bones of whoever wears it."""
import sys, os, numpy as np, body as b, cloth as c, wardrobe as w, person as P
from ink import lin, hexc
NAVY, YELLOW, WHITE, BLACK, DARK = '#1c2748', '#e8b30c', '#d9d5c8', '#1b1b1e', '#232325'
ROUGH = [.32, .25, .42, .9]                                    # coat, boots, helmet, mask: a column of the orm picture each
X = b.shape('male', 1.75, .5, .55, 0., {}); X, J = b.stand(X); Xd, Jd = b.stand(b.shape('male', 1.75, .5, .55, 0., {}), arm_out=np.radians(34))
fit = w.Fit(Xd, Jd, J); bone = lambda n: J[b.BI[n]]; parts = []
def one(i): x = np.zeros(15); x[b.BI[i]] = 1; return x
def put(V, T, col, W, mat, levels=(0, 1, 2)):
    """one colour per call; W one row or one per point"""
    ids, inv = np.unique(T.reshape(-1), return_inverse=True); parts.append(dict(V=V[ids], T=inv.reshape(-1, 3), col=col, W=np.broadcast_to(W, (len(V), 15))[ids], mat=mat, levels=levels))
def grid(rows, col, W, mat, closed=True, out=None):
    """rows (r, n, 3) joined into a surface; W per row (r, 15) or one"""
    r, n = rows.shape[:2]; g = np.arange(r * n).reshape(r, n); g2 = np.concatenate([g, g[:, :1]], 1) if closed else g
    F = np.stack([g2[:-1, :-1], g2[1:, :-1], g2[1:, 1:], g2[:-1, 1:]], -1).reshape(-1, 4); T = P.TRI(F); V = rows.reshape(-1, 3)
    o = V - rows.mean(1).repeat(n, 0) if out is None else V - out
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if (fn * o[T].mean(1)).sum() < 0: T = T[:, ::-1]
    put(V, T, col, np.repeat(W, n, 0) if np.ndim(W) == 2 else W, mat)
def ring(cx, y, cz, rx, rz, n=20, a0=0, a1=2 * np.pi, end=False): a = np.linspace(a0, a1, n, endpoint=end); return np.stack([cx + rx * np.sin(a), np.full(n, y), cz + rz * np.cos(a)], 1)

# ---- the coat: cut from the shell, pulled down to the calf, dropped by the cloth simulation
p = w.top(fit, 'coat', NAVY, hem=.36, sleeve=1.9, wide=.020, loose=.034, neck=0., stiff=12, bend=1.2, mass=.25, grow=.03, frames=24)
V = fit.settle(p['V'], p['W']); V = fit.beside_arms(V, p['W']); Wc = p['W'].copy()
# below the hips the coat goes along with the legs, each side its own, so that no leg comes through at a step
hip, knee = bone('Thigh.L')[1], bone('Shin.L')[1]; arm = Wc[:, 6:9].sum(1) + Wc[:, 12:15].sum(1); low = b.smooth(hip + .08, hip - .12, V[:, 1]) * (arm < .3)
side = b.smooth(-.10, .10, V[:, 0] * np.sign(bone('Thigh.L')[0])); shin = b.smooth(knee + .10, knee - .12, V[:, 1])
legs = np.zeros_like(Wc)
for k, s in (('L', side), ('R', 1 - side)): legs[:, b.BI['Thigh.' + k]] += .85 * s * (1 - shin * .7); legs[:, b.BI['Shin.' + k]] += .85 * s * shin * .7
legs[:, 0] += .15; Wc = Wc * (1 - low)[:, None] + legs * low[:, None]
chest = bone('UpperArm.L')[1] - .10
for lv, levels in ((2, (0,)), (1, (1,)), (0, (2,))):
    n = p['n'][lv]; Vl = V[:n].copy(); F = p['F'][lv]; T = P.TRI(F)
    near = np.abs(Vl[:, 1] - chest) < [.045, .022, .011][lv]; Vl[near, 1] = chest                  # a straight line between the two colours
    Nn = c.normals(V, p['F'][-1])[:n] if lv == 2 else c.normals(Vl, F); Vl = Vl + Nn * .002
    m = Vl[T].mean(1); up = m[:, 1] > chest
    for col, q in ((YELLOW, up), (NAVY, ~up)): put(Vl, T[q], col, Wc[:n], 0, levels)
Nf = c.normals(V, p['F'][-1])
def front(y, x=0.):
    """the coat's front at this height"""
    q = (np.abs(V[:, 1] - y) < .03) & (np.abs(V[:, 0] - x) < .04) & (Wc[:, 6:9].sum(1) + Wc[:, 12:15].sum(1) < .3); i = np.where(q)[0]; return (i[np.argmax(V[i, 2])] if len(i) else None)
# the yellow strip down the front, with its snaps
rows, W_ = [], []
for y in np.linspace(bone('Neck' if 'Neck' in b.BI else 'Head')[1] - .03, V[:, 1].min() + .012, 30):
    i = front(y)
    if i is None: continue
    z = V[i, 2] + .010; rows.append([[x, y, z - (.004 if x else 0)] for x in (-.026, -.013, 0, .013, .026)]); W_.append(Wc[i])
rows = np.array(rows); grid(rows, YELLOW, np.array(W_), 0, False, out=rows.reshape(-1, 3) - [0, 0, 1])
for k in range(2, len(rows) - 1, 3):
    ctr = rows[k, 2] + [0, 0, .004]; a = np.linspace(0, 2 * np.pi, 10, endpoint=False); R = np.stack([np.cos(a), np.sin(a), 0 * a], 1); grid(np.stack([ctr + R * .0085, ctr + R * .004 + [0, 0, .004], ctr + R * .0003 + [0, 0, .005]]), '#b9a15a', W_[k], 2, out=ctr - [0, 0, .05])
# elastic cuffs
for k in 'LR':
    e, h = bone('Forearm.' + k), bone('Grip.' + k); d = (h - e) / np.linalg.norm(h - e); u = np.cross(d, [0, 0, 1.]); u /= np.linalg.norm(u); v = np.cross(d, u); a = np.linspace(0, 2 * np.pi, 24, endpoint=False); R = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v; rib = 1 + .06 * np.cos(a * 12)[:, None]; L = np.linalg.norm(h - e)
    grid(np.stack([e + d * L * t + R * r * rib for t, r in ((.70, .046), (.76, .056), (.82, .040), (.88, .038), (.90, .030))]), NAVY, one('Forearm.' + k), 0)
# the hood, lying on the back
hy, hz = bone('Head')[1], bone('Head')[2]; back = V[(np.abs(V[:, 0]) < .03) & (np.abs(V[:, 1] - (chest + .08)) < .04)][:, 2].min()
chestW = one('Head') * 0; chestW[1] = 1
hood = np.array([ring(0, y, z, rx, rz, 20) for y, z, rx, rz in ((hy + .015, hz - .055, .055, .035), (hy - .005, hz - .075, .095, .062), (hy - .07, back - .012, .112, .050), (hy - .14, back - .020, .090, .042), (hy - .20, back - .006, .040, .018), (hy - .215, back + .004, .004, .003))])
grid(hood, NAVY, chestW, 0)
collar = np.array([ring(0, y, hz - .012, r, r * 1.02, 28, .34, 2 * np.pi - .34, True) for y, r in ((hy - .085, .100), (hy - .045, .078), (hy - .015, .073))])
grid(collar, NAVY, chestW * .6 + one('Head') * .4, 0, False, out=np.tile([0, hy - .05, hz], (collar.size // 3, 1)))
# ---- rain boots: foot, shaft up to under the knee, black sole
for k in 'LR':
    for s in w.shoe(fit if False else w.Fit(X, J), k, '#ffffff'):
        S = s['V'].copy(); mid = S.mean(0); big = s['name'] == 'shoe'; S[:, 0] = mid[0] + (S[:, 0] - mid[0]) * 1.14; S[:, 2] = mid[2] + (S[:, 2] - mid[2]) * 1.04
        if s['chart'] == 'sole': S[:, 1] = np.where(S[:, 1] < .02, S[:, 1], S[:, 1] * 1.15)
        put(S, P.TRI(s['F']), YELLOW if big else DARK, one('Foot.' + k), 1)
    f, kn = bone('Foot.' + k), bone('Shin.' + k); axis = lambda y: f + (kn - f) * (y - f[1]) / (kn[1] - f[1])
    rows, W_ = [], []
    for y, rx, dz in ((.055, .058, .012), (.10, .056, .002), (.17, .058, -.004), (.27, .069, -.012), (.37, .076, -.014), (.41, .078, -.014), (.415, .070, -.014), (.36, .064, -.014)):
        a = axis(y); rows.append(ring(a[0], y, a[2] + dz, rx, rx * 1.08, 24)); t = float(b.smooth(.08, .14, y)); W_.append(one('Foot.' + k) * (1 - t) + one('Shin.' + k) * t)
    grid(np.array(rows), YELLOW, np.array(W_), 1)
# ---- helmet: white, open face, a little worn
head = X[np.unique(b.quads('body')[0])]; head = head[head[:, 1] > bone('Head')[1] + .07]; top_, cx = head[:, 1].max(), 0.
cz = (head[:, 2].max() + head[:, 2].min()) / 2; rx = (head[:, 0].max() - head[:, 0].min()) / 2 + .030; rz = (head[:, 2].max() - head[:, 2].min()) / 2 + .030
cy = top_ - .092; H = one('Head'); ry = top_ + .030 - cy
def shell(el, az, k=1.): return np.stack([rx * k * np.cos(el) * np.sin(az), cy + ry * k * np.sin(el), cz + rz * k * np.cos(el) * np.cos(az)], -1)
rng = np.random.default_rng(3)
def cap(el0, el1, az0, az1, col, n=44, m=8, k=1., closed=False):
    az = np.linspace(az0, az1, n, endpoint=not closed); rows = np.stack([shell(np.full(n, e), az, k) for e in np.linspace(el0, el1, m)]); grid(rows, col, H, 2, closed, out=np.tile([0, cy, cz], (n * m, 1)))
brow, chin, A = .16, -.68, 1.02
cap(brow, np.pi / 2 - .01, -np.pi, np.pi, WHITE, closed=True, m=12)
cap(chin, brow, A, 2 * np.pi - A, WHITE)
cap(brow - .05, brow + .05, -A, A, DARK, k=1.025, m=3); cap(chin - .05, chin + .04, A, 2 * np.pi - A, DARK, k=1.02, m=3)
for s in (-1, 1): cap(chin, brow, s * A - .05, s * A + .05, DARK, n=4, k=1.02)
for _ in range(70):                                            # chips in the paint
    e, a = rng.uniform(.3, 1.3), rng.uniform(-np.pi, np.pi); r = rng.uniform(.002, .006); q = np.linspace(0, 2 * np.pi, 6, endpoint=False) ; pts = shell(e + r / ry * np.sin(q), a + r / rx * np.cos(q) / np.cos(e), 1.006); T = np.array([[0, i, i + 1] for i in range(1, 5)]); put(pts, T if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]), pts[0] - [0, cy, cz]) > 0 else T[:, ::-1], '#6e675c', H, 2, (0,))
# the visor is pushed up over the brow (the shader of people has no see-through): its rim and a pale tinted band
cap(brow + .07, brow + .42, -A - .1, A + .1, '#9fb0b6', k=1.075, m=5)
for e in (brow + .07, brow + .42): cap(e - .02, e + .02, -A - .1, A + .1, DARK, k=1.085, m=3)
for s in (-1, 1):
    ctr = shell(np.array(brow + .1), np.array(s * (A + .22)), 1.09); a = np.linspace(0, 2 * np.pi, 14, endpoint=False); o = ctr - [0, cy, cz]; o /= np.linalg.norm(o); u = np.cross(o, [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(o, u); R = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v; grid(np.stack([ctr + R * .020 - o * .01, ctr + R * .018, ctr + R * .002 + o * .004]), DARK, H, 2, out=ctr - o)
    st = np.array([shell(np.array(chin), np.array(s * (A + .45)), .98), [s * .058, bone('Head')[1] - .012, cz + .045], [0, bone('Head')[1] - .030, cz + .072]]); grid(np.stack([st - [0, .007, 0], st + [0, .007, 0]]), DARK, H, 3, False, out=np.tile([0, cy, cz], (6, 1)))
# ---- the mask: pleated, wrapped round the face, loops to the ears
face = X[np.unique(b.quads('body')[0])]; eye = X[np.unique(b.quads('helper-l-eye')[0])].mean(0)[1]; face = face[(face[:, 1] > eye - .12) & (face[:, 1] < eye) & (face[:, 2] > cz)]
ys = np.linspace(eye - .028, eye - .112, 13); th = np.linspace(-1., 1., 17); ax = cz - .005; rows = []
for j, y in enumerate(ys):
    s = face[np.abs(face[:, 1] - y) < .008]; r = np.hypot(s[:, 0], s[:, 2] - ax); ang = np.arctan2(s[:, 0], s[:, 2] - ax)
    R = np.array([r[np.abs(ang - a) < .2].max() if (np.abs(ang - a) < .2).any() else np.median(r) for a in th]); R = np.maximum(R, np.convolve(np.pad(R, 2, 'edge'), np.ones(5) / 5, 'valid'))
    pleat = .004 * ((j % 3) == 1) - .001 * ((j % 3) == 2); R = R + .014 + pleat * np.cos(th * 1.2); rows.append(np.stack([R * np.sin(th), np.full(len(th), y), ax + R * np.cos(th)], 1))
rows = np.array(rows)
for k in range(12): grid(rows[k:k + 2], BLACK if k % 3 else DARK, H, 3, False, out=np.tile([0, eye - .07, ax], (34, 1)))
for sx, col in ((-1, 0), (1, 16)):
    ear = np.array([sx * (rx - .045), eye + .002, cz - .015])
    for j in (0, 12):
        t = np.linspace(0, 1, 8)[:, None]; L = rows[j, col] * (1 - t) + ear * t + [sx * .008, 0, 0] * np.sin(np.pi * t); grid(np.stack([L - [0, .0016, 0], L + [0, .0016, 0]]), BLACK, H, 3, False, out=np.tile([0, eye, cz], (16, 1)))

def join(l):
    out = {k: [] for k in 'VNAWCT'}; o = 0
    for q in [q for q in parts if l in q['levels']]:
        V, T = q['V'], q['T']; n = len(V)
        for k, x in (('V', V), ('N', c.normals(V, T)), ('A', np.tile([(q['mat'] + .5) / 4, .5], (n, 1))), ('W', q['W']), ('C', np.tile(lin(hexc(q['col'])), (n, 1))), ('T', T + o)): out[k].append(x)
        o += n
    return {**{k: np.concatenate(v) for k, v in out.items()}, 'spans': {'outfit': [0, o]}}
levels = [join(0), join(1), join(2)]; S = 64
col = np.ones((S, S, 4)); nor = np.ones((S, S, 3)) * [.5, .5, 1]; orm = np.zeros((S, S, 3)); orm[..., 0] = 1; orm[..., 1] = np.repeat(ROUGH, S // 4)[None, :]
os.makedirs(sys.argv[1], exist_ok=True)
P.save(os.path.join(sys.argv[1], 'raincoat_rider.glb'), levels, J, [col, nor, orm], S, dict(sex='male', height=1.75, wear_tints={}), {})
print('triangles', [len(l['T']) for l in levels])
