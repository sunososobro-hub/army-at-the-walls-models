"""The liner's two planters: a clipped tree in a teak box, and the round seat with plants in the shopping street.
python3 tools/cruise/planters.py [name ...]   (needs numpy and bpy, see kit.py). Every leaf is real geometry, folded along its middle; no cut-out pictures."""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *; import ship
from shapes import ROOT
sn, cs, pi, lin = np.sin, np.cos, np.pi, np.linspace
unit = lambda v: v / np.linalg.norm(v)
key = lambda p: tuple(int(round(float(q) * 2e3)) for q in p)
JOINT = [493, 80, 67, 64, 262, 444, 423, 87]                     # teak_c.jpg is eight planks side by side; the row of the one joint in each

class Planter(Model):
    """Leaves are lit like one soft mass (normals leaned away from the middle of the clump) and each has its own tint in the vertex colour."""
    def __init__(s, name): super().__init__(name); s.clumps = []; s.soft = .6; s.tint = {}
    def leaf(s, P, UV, shade):
        for t in P:
            for p in t: s.tint[key(p)] = shade
        s.tris('Leaf', P, UV, 170)
    def bake(s, **kw):
        out = super().bake(**kw); U, idx, ao = out['body']['Leaf']; C = np.array([c for c, _ in s.clumps]); R = np.array([r for _, r in s.clumps]); P = U[:, :3]
        k = np.argmin(np.linalg.norm(P[:, None] - C[None], axis=2) / R, axis=1); d = P - C[k]; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        n = U[:, 3:6]; n = n * (1 - s.soft) + d * s.soft; U[:, 3:6] = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
        s.shade = np.array([s.tint.get(key(p), 1.) for p in P]); out['body']['Leaf'] = (U, idx, np.clip((.55 + .45 * ao) * s.shade, .03, 1)); return out

def ivory(m, r, p, d, up, L, w, uv, shade, fold=.3):
    """one leaf from p along d: two triangles meeting on the midrib, tip bent"""
    side = unit(np.cross(d, up)); up = np.cross(side, d); q = p + d * L; mid = p + d * L * .45 - up * w * fold; a, b = p + d * L * .42 + side * w / 2, p + d * L * .42 - side * w / 2; u, v = uv; h = L * 2.2
    T = [[p, a, q], [p, q, b]]; UV = [[(u, v), (u + .05, v + h * .4), (u, v + h)], [(u, v), (u, v + h), (u - .05, v + h * .4)]]
    m.leaf([[x + (up * w * fold if x is a or x is b else 0) for x in t] for t in T], UV, shade)

def clump(m, r, c, R, n, L, w, sy=1., core=True, lo=-1., seg=9):
    """a clipped ball: a dark lumpy inside and n leaves spread evenly over it, pointing out and up"""
    c = np.array(c, float); m.clumps.append((c, R))
    if core:
        a = np.arange(seg) / seg * 2 * pi; B = lin(max(-pi / 2, np.arcsin(lo)), pi / 2, 6); k = lambda i, j: R * (.74 + .08 * r.random())
        rows = [[c + (0, R * .76 * sn(b) * sy, 0) if j in (0, 5) and abs(cs(b)) < .05 else c + k(i, j) * V(cs(b) * sn(q), sn(b) * sy, cs(b) * cs(q)) for i, q in enumerate(a)] for j, b in enumerate(B)]
        for row in rows:
            for p in row: m.tint[key(p)] = .4
        m.grid('Leaf', rows, True, ang=80)
    for i in range(n):
        y = 1 - (i + .5) / n * (1 - lo); q = i * 2.39996 + r.random() * .5; h = np.sqrt(max(0, 1 - y * y)); v = V(h * sn(q), y, h * cs(q)); t = unit(np.cross(v, r.normal(size=3)) + V(0, .35, 0)); d = unit(t + v * r.uniform(.25, .75)); l = L * r.uniform(.8, 1.25)
        ivory(m, r, c + v * V(1, sy, 1) * R * r.uniform(.74, .93) - d * l * .3, d, v, l, w * r.uniform(.85, 1.2), r.random(2), r.uniform(.62, 1.) * (.8 + .2 * y))

def planter_tree(m):
    r = np.random.default_rng(11); X, Z, H = .65, .5, .6
    def side(k):  # k: 0 front, 1 right, 2 back, 3 left -> place(u along the side, y, out from the case)
        a = k * pi / 2; w, e = ((X, Z), (Z, X))[k % 2]; return w, lambda u, y, o: V(cs(a) * u + sn(a) * (e + o), y, -sn(a) * u + cs(a) * (e + o))
    def timber(at, u0, u1, y0, y1, o0, o1, up, k=None, mitre=0, across=(0, 1)):
        """one face of one timber, cut from a single plank of the picture so no painted joint runs through it"""
        k = r.integers(8) if k is None else k; L = (y1 - y0) if up else (u1 - u0); f = min(1, .95 / (max(L, .01) / 1.2)) / 1.2; v0 = 1 - JOINT[k] / 512 + .015; A = lambda t: k / 8 + .014 + .097 * (across[0] + (across[1] - across[0]) * t)
        g = [(A(0), v0), (A(1), v0), (A(1), v0 + L * f), (A(0), v0 + L * f)] if up else [(A(0), v0), (A(0), v0 + L * f), (A(1), v0 + (L - mitre) * f), (A(1), v0 + mitre * f)]
        m.quads('Teak', [[at(u0, y0, o0), at(u1, y0, o0), at(u1 - mitre, y1, o1), at(u0 + mitre, y1, o1)]], [g], 30)
    for c in range(4):
        w, at = side(c); n = 5 if w > .6 else 4; i = w - .085; ks = r.permutation(8)
        for j in range(n): u0, u1 = -i + 2 * i * j / n, -i + 2 * i * (j + 1) / n; o = -.026 - .005 * r.random(); timber(at, u0 + .004, u1 - .004, .1, H - .05, o, o, True, ks[j])   # upright boards set back between the posts
        m.quads('Dark', [[at(-w, .05, -.042), at(w, .05, -.042), at(w, H, -.042), at(-w, H, -.042)]], [[(0, 0), (1, 0), (1, .5), (0, .5)]], 20)
        timber(at, -i, i, .035, .1, -.005, -.005, False, ks[5]); timber(at, -i, i, .1, .101, -.005, -.032, False, ks[5]); timber(at, -i, i, H - .055, H, -.005, -.005, False, ks[6])
        for s in (-1, 1): a, b = sorted((s * w, s * (w - .085))); timber(at, a, b, 0, H, 0, 0, True, (c + (s > 0)) % 4); q = [at(s * i, y, o) for y, o in ((0, 0), (H, 0), (H, -.042), (0, -.042))]; m.quads('Teak', [q if s > 0 else q[::-1]], [[(.02, .2), (.02, .6), (.05, .6), (.05, .2)][::1 if s > 0 else -1]], 20)
        t = H + .05; rim = [(H, 0), (H, .035), (t - .012, .035), (t, .023), (t, -.072), (H + .01, -.072)]; k = ks[7]     # rim: four boards with mitred corners
        for (y0, o0), (y1, o1), ac in zip(rim, rim[1:], [(0, .2), (.2, .4), (.4, .5), (.5, 1), (0, .3)]): timber(at, -w - o0, w + o0, y0, y1, o0, o1, False, k, o0 - o1, ac)
    a, b = X - .07, Z - .07; m.grid('Dark', [[(x, .625 + (.03 * r.random() if abs(x) < a - .01 and abs(z) < b - .01 else 0), z) for x in lin(-a, a, 5)] for z in lin(b, -b, 4)], ang=80)
    m.tube('Wood', [(0, .6, 0), (.03, .9, .02), (-.01, 1.12, .0), (.02, 1.4, 0)], [.042, .03, .027, .022], 6); m.tube('Wood', [(-.005, 1.08, 0), (-.13, 1.3, .06)], [.02, .014], 4); m.tube('Wood', [(-.005, 1.02, 0), (.15, 1.28, -.05)], [.02, .014], 4)
    clump(m, r, (0, 1.6, 0), .455, 322, .155, .076, seg=9)
    for x, z, R, n in ((-.36, .14, .23, 66), (.38, -.12, .23, 66), (.27, .24, .15, 30), (-.27, -.24, .16, 30)): clump(m, r, (x, .68, z), R, n, .13, .068, .9, False, -.1)
def round_planter(m):
    m.soft = 0
    r = np.random.default_rng(5); n = 28; a = np.arange(n + 1) / n * 2 * pi
    def turn(mat, prof, ang=40, reps=None):                         # turned shape whose picture closes without a seam
        s = MATS[mat]['m']; R = max(q[0] for q in prof); k = reps or max(1, round(2 * pi * R / s)); v = np.r_[0, np.cumsum([np.hypot(b[0] - c[0], b[1] - c[1]) for b, c in zip(prof, prof[1:])])] / s
        m.grid(mat, [[(q * sn(t), y, q * cs(t)) for t in a] for q, y in prof], uv=np.array([[(k * i / n, v[j]) for i in range(n + 1)] for j in range(len(prof))]), ang=ang)
    turn('GreenMarble', [(.7, 0), (.7, .1), (.665, .14), (.6, .165), (.6, .4)], 35)
    prof = [(.6, .4), (.742, .4), (.76, .43), (.738, .47), (.45, .47)]; w = n // 7
    for s in range(7):                                              # seat: seven boards, grain along the seat, mitred joints
        c = (s + .5) / 7 * 2 * pi; f = r.random(2); t = a[s * w:s * w + w + 1]; P = np.array([[(q * sn(k), y, q * cs(k)) for k in t] for q, y in prof]); g = np.array([cs(c), 0, -sn(c)]); o = np.array([sn(c), 0, cs(c)])
        m.grid('Mahogany', P, uv=np.dstack([(P @ o + P[..., 1]) / .7 + f[0], P @ g / .7 + f[1]]), ang=35)
    turn('Brass', [(.455, .47), (.455, .74), (.485, .76), (.475, .785), (.425, .785), (.42, .7)], 50)
    e = np.arange(14) / 14 * 2 * pi; rows = [[(q * sn(t), y + .015 * r.random(), q * cs(t)) for t in e] for q, y in ((.425, .725), (.22, .76))] + [[(0, .775, 0)] * 14]
    for row in rows:
        for p in row: m.tint[key(p)] = .16           # soil: the leaf picture almost black, so no new material
    m.grid('Leaf', rows, True, ang=80); m.clumps.append((V(0, .7, 0), 1.))
    def blade(az, k, H, w, y0, r0, shade, nseg=4, tw=0.):
        """sword leaf: narrow foot, widest at a third, long point; two strips folded on the midrib near the foot"""
        t = lin(0, 1, nseg + 1); R = r0 + k * t ** 1.5; y = y0 + H * t * (1 - .42 * t ** 2 * min(1, k)); wd = w * np.array([.55, 1, .82, .5, 0])[:nseg + 1] if nseg == 4 else w * np.array([.5, 1, .6, 0]); o, s = V(sn(az), 0, cs(az)), V(cs(az + tw), 0, -sn(az + tw)); u, v = r.random(2)
        c = [o * q + V(0, h, 0) for q, h in zip(R, y)]; e = [(p + s * z / 2, p - s * z / 2) for p, z in zip(c, wd)]; P, U = [], []
        for i in range(nseg):
            (a0, b0), (a1, b1) = e[i], e[i + 1]; h0, h1 = v + t[i] * H * 1.2, v + t[i + 1] * H * 1.2; x = w * 1.4
            if i < nseg - 1: P += [[a0, b0, b1], [a0, b1, a1]]; U += [[(u + x, h0), (u, h0), (u, h1)], [(u + x, h0), (u, h1), (u + x, h1)]]
            else: P += [[a0, b0, a1]]; U += [[(u + x, h0), (u, h0), (u + x / 2, h1)]]
        m.leaf(P, U, shade)
    N = 34
    for i in range(N): f = i / (N - 1); blade(i * 2.4 + r.random() * .3, .08 + .85 * f ** 1.2, (1.36 - .5 * f) * r.uniform(.9, 1.02), .108 + .03 * r.random(), .74, .03 + .05 * f, r.uniform(.75, 1), 4, r.uniform(-.5, .5))
    for i in range(82):                                             # low broad leaves that hang over the brass
        az = i * 2.4 + .3 * r.random(); f = r.random(); o = V(sn(az), 0, cs(az)); p = o * (.14 + .22 * f) + V(0, .77 + .16 * r.random() * (1 - f), 0); d = unit(o + V(0, .75 - .75 * f, 0) + V(cs(az), 0, -sn(az)) * r.uniform(-.5, .5)); ivory(m, r, p, d, V(0, 1, 0), r.uniform(.2, .3), .115, r.random(2), r.uniform(.75, 1.), .22)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or ['planter_tree', 'round_planter']:
        m = Planter(n); globals()[n](m); tri, size = m.save(os.path.join(ROOT, 'nature', n + '.glb')); I['categories']['nature']['items'][n].update(tris=tri, size=size); print(n, tri, size, os.path.getsize(os.path.join(ROOT, 'nature', n + '.glb')))
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
