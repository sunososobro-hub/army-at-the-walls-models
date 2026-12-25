"""Bamboo for the Taiwan low-poly shelf (#274), near / mid / far: python3 tools/nature/bamboo.py <folder with the old files> [bamboo|bamboo_mid|bamboo_far]
One file = one planted culm: the game sets hundreds of them side by side, 2 to 3.6 times this size, so a thinner second culm shares the root and the foot is a low heap, not a boulder.
Node `base` is earth coloured (soil, stones, a young shoot), node `culm` is green (stems, twigs, leaves). All three files come from the same numbers: same stems, same twigs."""
import math, os, random, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trees import Part, save, unit

TOP, HALF = 4.1473, (.51, .6)                      # the old outer box: height, half width x / z
sin, cos, pi = math.sin, math.cos, math.pi
V = lambda *a: np.array(a, float)
# sides and rings per node of both stems, leaves per twig, leaf length and width, twigs drawn or not
LOD = {'bamboo': dict(stems=((6, 3), (5, 2)), leaves=8, L=.33, W=.028, twig=True), 'bamboo_mid': dict(stems=((4, 2), (3, 0)), leaves=4, L=.36, W=.04, twig=False), 'bamboo_far': dict(stems=((3, 0), (3, 0)), leaves=2, L=.5, W=.062, twig=False)}

class Stem:
    """a culm: foot, lean, how far the tip hangs over; nodes get further apart up to the middle and close up again"""
    def __init__(self, foot, way, lean, hang, h, r, n):
        self.foot, self.way, self.lean, self.hang, self.h, self.r = V(*foot), V(cos(way), 0, sin(way)), lean, hang, h, r
        gap = [.55 + sin(pi * (i + .6) / (n + 1.2)) for i in range(n)]; self.nodes = [sum(gap[:i + 1]) / sum(gap) for i in range(n - 1)]
    def at(self, t): return self.foot + V(0, self.h * (t - .05 * max(0, t - .7) ** 2 / .09), 0) + self.way * (self.lean * t + self.hang * max(0, (t - .55) / .45) ** 2.2)
    def rad(self, t): return self.r * (1 - .3 * t - .58 * max(0, (t - .6) / .4) ** 1.3)

MAIN = Stem((.05, 0, -.04), -.7, .06, .17, 1, .06, 13)
SIDE = Stem((-.09, 0, .1), 2.2, .1, .13, .7, .038, 11)

def stem(p, S, n, ring, scale):
    """rings: 3 = a narrow ridge at every node, 2 and 1 = plainer, 0 = far"""
    pts, rad = [S.at(0)], [S.rad(0) * 1.04]; e = .017 / scale
    for i, t in enumerate(S.nodes):
        row = {3: [(-e, .96), (0, 1.2), (e, .93)], 2: [(-e, 1.16), (e, .92)], 1: [(0, 1)], 0: [(0, 1)] if i % 4 == 3 else []}[ring if t < .6 else min(ring, 2)]
        for d, k in row: pts.append(S.at(t + d)); rad.append(S.rad(t) * k)
    pts.append(S.at(1)); rad.append(.006)
    p.tube([q * V(1, scale, 1) for q in pts], rad, n)

def leaf(p, a, d, L, W, sag):
    """a blade from a along d, bent at its widest place, the tip hanging down"""
    d = unit(d); s = unit(np.cross(d, (0, 1, 0)) if abs(d[1]) < .97 else V(1, 0, 0)); up = np.cross(s, d); s, up = (s, up) if up[1] > 0 else (-s, -up)
    m = a + d * L * .4; tip = m + unit(d + V(0, -sag, 0)) * L * .6; l, r = m + s * W, m - s * W
    n1 = unit(up); n2 = unit(np.cross(r - tip, l - tip)); n2 = n2 if n2 @ n1 > 0 else -n2; n = unit(n1 + n2)
    for T, N in (((a, r, l), (n1, n, n)), ((l, r, tip), (n, n, n2))):
        ok = np.cross(T[1] - T[0], T[2] - T[0]) @ n > 0; p.tri(T if ok else T[::-1], N if ok else N[::-1])

def twigs():
    """(stem, height, direction, length): nearly every node of the upper part sends out one or two, first left, then right"""
    out = []; rnd = random.Random(11)
    for S, t0, w0 in ((MAIN, .36, .3), (SIDE, .4, 1.9)):
        for i, t in enumerate(t for t in S.nodes if t > t0):
            for k in range(2 if S is MAIN and .5 < t < .9 else 1):
                out.append((S, t, w0 + i * 2.4 + k * 2.7 + rnd.uniform(-.3, .3), (.3 - .2 * abs(t - .62)) * (1 if S is MAIN else .8) * (.6 if t > .85 else 1)))
        out.append((S, 1, math.atan2(S.way[2], S.way[0]), 0))                                     # the tip itself
    return out

def culm(o):
    p = Part(); rnd = random.Random(5); H = TOP - .02; up = V(1, H, 1)
    for S, (n, ring) in zip((MAIN, SIDE), o['stems']): stem(p, S, n, ring, H)
    for S, t, w, L in twigs():
        a = S.at(t) * up; d = V(cos(w), .85, sin(w)); b = a + unit(d) * L
        if L and o['twig']:
            s = unit(np.cross(unit(d), (0, 1, 0))); u = np.cross(s, unit(d)); A = [a + .009 * (cos(q) * s + sin(q) * u) for q in (0, 2.1, 4.2)]
            for i in range(3): p.tri([A[i], A[(i + 1) % 3], b])
        n = o['leaves']
        for i in range(n):
            f = (i + .5) / n - .5; g = w + f * 3.8 + rnd.uniform(-.2, .2); at = a + (b - a) * (1 if n < 3 else (1, .7, .9, .5)[i % 4])
            leaf(p, at, V(cos(g), rnd.uniform(-.5, .25) - .5 * abs(f), sin(g)), o['L'] * rnd.uniform(.8, 1.15), o['W'] * rnd.uniform(.9, 1.1), rnd.uniform(.4, 1))
    return p

def base(o):
    p = Part(); rnd = random.Random(3); near, mid = o['leaves'] == 8, o['leaves'] == 4; X, Z = HALF[0] * .93, HALF[1] * .93
    n = 11 if near else 8 if mid else 6; wob = lambda a: 1 + .06 * sin(2 * a + 1) + .05 * sin(5 * a)
    rows = [(1, 0), (.62, .062)] if near else [(1, 0), (.55, .066)] if mid else [(1, 0)]; c = V(0, .1, 0); ang = [2 * pi * i / n for i in range(n)]
    R = [[V(X * k * wob(a) * cos(a), h * (1 + .3 * sin(3 * i)), Z * k * wob(a) * sin(a)) for i, a in enumerate(ang)] for k, h in rows]; heap = []
    for A, B in zip(R, R[1:]):
        for i in range(n): q = (i + 1) % n; heap += [(A[i], B[i], B[q]), (A[i], B[q], A[q])]
    heap += [(R[-1][i], c, R[-1][(i + 1) % n]) for i in range(n)]; N = {}
    for T in heap:
        for q in T: N[tuple(q)] = N.get(tuple(q), 0) + np.cross(T[1] - T[0], T[2] - T[0])
    for T in heap: p.tri(T, [unit(N[tuple(q)]) for q in T])
    # one young shoot: sheaths wrapped over each other, each lip standing off the next (kept low and plump, a grove repeats it hundreds of times)
    for x, z, h, r, tilt in ((.24, .2, .185, .05, .02),)[:0 if not (near or mid) else 1]:
        m = 5 if near else 4; steps = [(.1, 1), (.42, 1.08), (.42, .9), (.7, .8), (.7, .6), (1, 0)] if near else [(.1, 1), (.6, .88), (1, 0)]
        P = [[V(x + tilt * k + r * q * cos(2 * pi * i / m + k), h * k, z + r * q * sin(2 * pi * i / m + k)) for i in range(m)] for k, q in steps[:-1]]; tip = V(x + tilt, h, z)
        for A, B in zip(P, P[1:]):
            for i in range(m): q = (i + 1) % m; p.tri([A[i], B[i], B[q]]); p.tri([A[i], B[q], A[q]])
        for i in range(m): p.tri([P[-1][i], tip, P[-1][(i + 1) % m]])
    # stones half sunk in the rim of the heap
    for x, z, r, h in ((.36, -.2, .13, .11), (-.38, .16, .12, .09), (.02, .47, .11, .08))[:3 if near else 1 if mid else 0]:
        m = 5 if near else 4; a0 = rnd.uniform(0, 6); q = [(cos(a0 + 2 * pi * i / m) * rnd.uniform(.85, 1.1), sin(a0 + 2 * pi * i / m) * rnd.uniform(.85, 1.1)) for i in range(m)]
        A = [V(x + r * u, 0, z + r * v) for u, v in q]; t = V(x + r * .2, h * 1.12, z - r * .1); B = [V(x + r * .68 * u, h * rnd.uniform(.6, .95), z + r * .68 * v) for u, v in q]
        for i in range(m): k = (i + 1) % m; p.tri([A[i], B[i], B[k]]); p.tri([A[i], B[k], A[k]]); p.tri([B[i], t, B[k]])
    return p

def fit(p, lo, hi, inside=False):
    """stretch to the box; inside: only pull back what sticks out (sideways), the height always fits"""
    P = np.concatenate([t[0] for t in p.t]); a, b = P.min(0), P.max(0)
    if inside: k = lambda q: q * np.where(q > 0, np.minimum(1, hi / b), np.minimum(1, lo / np.minimum(a, -1e-9))) * V(1, 0, 1) + V(0, 1, 0) * q * hi[1] / b[1]
    else: k = lambda q: lo + (q - a) / (b - a) * (hi - lo)
    p.t = [(k(q), N, C) for q, N, C in p.t]

if __name__ == '__main__':
    for name in sys.argv[2:] or LOD:
        o = LOD[name]; b, c = base(o), culm(o); lo, hi = V(-HALF[0], 0, -HALF[1]), V(HALF[0], .185 if o['leaves'] > 2 else .1, HALF[1])
        fit(b, lo, hi); hi[1] = TOP; fit(c, lo, hi, True)
        P = np.concatenate([t[0] for t in c.t]); print(name, 'base', len(b.t), 'culm', len(c.t), P.min(0).round(3), P.max(0).round(3)); save(name, sys.argv[1], [b, c])
