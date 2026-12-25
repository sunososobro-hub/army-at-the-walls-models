"""The siege game's tree. (tent, war drum, millstone and the two roofs moved to camp.py.) The game stretches it, so sizes and origin must stay as
games/army-at-the-walls/README.md says.
  python3 tools/siege/shapes.py      rebuilds styles/three-kingdoms/lowpoly/nature/tree.glb"""
import math, os, random, sys
import where
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbkit import Mesh
OUT = None

R0, H0 = 3.5, 9.5                                 # metres of an average tree in the game; the file is squeezed to radius 1, height 1
BOX = ((-.8412, -.0101, -.9811), (.9698, 1.0177, .8241))   # the outer box the game knows
BARK = ((.1235, .6587), (.1216, .6597))           # two brown twig spots of the leaf picture foliage_c.jpg (the game gives one picture for the whole tree)
LEAF = 1 / 4.6                                    # pictures per metre
SEEN = 2                                         # rays (of about 700) that must get out, or the triangle goes
#        height, distance from the trunk, bearing, radius, height/width
CLUMPS = [(8.05, .2, 40, 1.45, .95), (6.95, 1.2, 330, 1.55, .92), (6.6, 1.25, 165, 1.7, .9), (5.6, 1.75, 60, 1.7, .88), (5.0, 1.9, 118, 1.6, .85),
          (5.35, 1.8, 245, 1.75, .88), (4.75, 1.95, 305, 1.6, .85), (4.3, 1.6, 10, 1.7, .82), (4.05, 1.4, 195, 1.75, .8)]

class Tree(Mesh):
    """keeps a normal and a uv for every corner, so leaves shade as round clumps however few triangles there are"""
    def __init__(self): self.v, self.f, self.at = [], [], {}
    def corner(self, p, n, uv):
        n = np.array(n, float); n /= np.linalg.norm(n); k = tuple(np.round([*p, *n, *uv], 4))
        if k not in self.at: self.at[k] = len(self.v); self.v.append([*p, *n, *uv])
        return self.at[k]
    def tri(self, c): self.f.append([self.corner(*q) for q in c])
    def build(self):
        V = np.array(self.v, float); lo, hi = np.array(BOX); a, b = V[:, :3].min(0), V[:, :3].max(0); k = (hi - lo) / (b - a)
        V[:, :3] = (V[:, :3] - a) * k + lo; n = V[:, 3:6] / k; V[:, 3:6] = n / np.linalg.norm(n, axis=1)[:, None]      # the game stretches it back to metres, normals too
        return V.astype(np.float32), np.array(self.f, np.uint16).ravel()

def limb(m, pts, rad, n):
    """a bent stick without end caps (both ends are hidden)"""
    pts = [np.array(p, float) for p in pts]; ring = []
    for i, (p, r) in enumerate(zip(pts, rad)):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.cross(d, [0, 0, 1]); u /= np.linalg.norm(u); w = np.cross(d, u); row = []
        for k in range(n): o = math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * w; row.append((p + o * r, o, BARK[(i + k) % 2]))
        ring.append(row)
    for A, B in zip(ring, ring[1:]):
        for k in range(n): a, b, c, d = A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]; m.tri((a, b, c)); m.tri((a, c, d))

def seen(m):
    """only the triangles somebody can see: rays from seven spots on each one, outwards in 200 directions (not from far below)"""
    P = np.array(m.v)[:, :3][np.array(m.f)]; a, e, g = P[:, 0], P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; N = np.cross(e, g); keep = []
    y = np.linspace(-.35, .99, 200); t = np.arange(200) * 2.39996; D = np.stack([np.sqrt(1 - y * y) * np.cos(t), y, np.sqrt(1 - y * y) * np.sin(t)], 1)
    W = [(1/3, 1/3, 1/3), (.9, .05, .05), (.05, .9, .05), (.05, .05, .9), (.47, .47, .06), (.06, .47, .47), (.47, .06, .47)]
    def free(o, d):
        h = np.cross(d, g); det = (e * h).sum(1); det = np.where(abs(det) < 1e-12, 1e-12, det); s = o - a; u = (s * h).sum(1) / det; q = np.cross(s, e); v = (q @ d) / det; t = (g * q).sum(1) / det
        return not ((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)).any()
    for i, f in enumerate(m.f):
        if sum(free(np.array(w) @ P[i], d) for w in W for d in D[D @ N[i] > 0]) >= SEEN: keep.append(f)
    return keep

def tree():
    """broadleaf: a flared, slightly bent trunk with three limbs, and a crown of nine leaf clumps whose hems hang in tips, so the outline is ragged.
    Radius 1, height 1. 1400 of these stand on the plain, so it stays small."""
    m = Tree(); rnd = random.Random(5); mid = np.array([0, 5.2, 0]); C = []
    limb(m, [(.12, 0, .06), (.03, .5, .02), (-.1, 1.9, -.04), (.02, 4.9, 0)], [.4, .23, .18, .11], 5)
    for y, d, b, r, q in CLUMPS: b = math.radians(b); d *= .9; C.append((np.array([d * math.sin(b), y, d * math.cos(b)]), r * 1.05, q))
    for k, h in ((3, 2.0), (8, 1.3), (6, 1.7)): c = C[k][0]; limb(m, [(-.09, h, -.04), (c[0] * .62, c[1] - .7, c[2] * .62)], [.12, .06], 3)
    for k, (c, r, q) in enumerate(C):
        o = c - mid; o[1] = max(o[1], 0) + 1.0; o /= np.linalg.norm(o); u = np.cross([0, 1, 0], o); u = u / np.linalg.norm(u) if np.linalg.norm(u) > .01 else np.array([1., 0, 0]); w = np.cross(u, o); at = (rnd.random(), rnd.random())
        def corner(d, k=1.):
            """the point of the clump in direction d: normal = round clump mixed with round crown, picture unrolled from the middle of its outer side"""
            d = np.array(d, float); d /= np.linalg.norm(d); p = c + d * (r, r * q, r) * k
            s = p - mid; s = s / np.linalg.norm(s); n = d * .75 + s * .45; n[1] += .1 if d[1] > -.2 else -.5
            a = math.acos(max(-1, min(1, float(d @ o)))) * r * LEAF; e = np.array([d @ u, d @ w]); e = e / (np.linalg.norm(e) + 1e-6) * a
            return p, n, (at[0] + e[0], at[1] + e[1])
        N = 5; t0 = rnd.random() * 6; at_ = lambda t, h, s, k: corner(u * math.sin(t) * s + o * h + w * math.cos(t) * s, k)        # the clump leans outwards: its top looks along o
        top = corner(o + u * rnd.uniform(-.2, .2) + w * rnd.uniform(-.2, .2), rnd.uniform(.95, 1.08)); bot = corner(-o - (0, .5, 0), .55)
        A = [at_(t0 + i * 2 * math.pi / N, rnd.uniform(.45, .75), .8, rnd.uniform(.9, 1.08)) for i in range(N)]
        B = [at_(t0 + (i / 2 + .25 + rnd.uniform(-.1, .1)) * 2 * math.pi / N, *((-.12, .95, rnd.uniform(.84, .94)) if i % 2 else (rnd.uniform(-.62, -.42), .85, rnd.uniform(1.04, 1.2))))
             for i in range(2 * N)]                            # hem: tips hang out and down, notches between them
        T = []
        for i in range(N):
            j = (i + 1) % N; p, q_, r_ = B[2 * i], B[2 * i + 1], B[(2 * i + 2) % (2 * N)]
            T += [(top, A[i], A[j]), (A[i], p, A[j]), (A[j], p, q_), (A[j], q_, r_), (q_, p, bot), (r_, q_, bot)]
        for t in T: m.tri(t)
    m.f = seen(m); return m

if __name__ == '__main__':
    for n in sys.argv[1:] or ['tree']: globals()[n]().save(where.put(n, OUT), n)
