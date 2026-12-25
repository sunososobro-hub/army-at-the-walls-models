"""Utility pole, transmission tower, memorial stele and shrub cluster of styles/taiwan/lowpoly/street/ (#309); written into the shelf by build.py.
  python3 tools/street/build.py utility_pole transmission_tower stone_stele shrub_cluster
Wires hang from fixed points, do not move them: pole x = +-0.5, +-1 at y 9.01; tower SOCKETS. Faces are single-sided: every polygon is turned to face `out`."""
import math
import numpy as np
from build import Mesh, SOCKETS, CONCRETE, STEEL, DARK, WHITE, YELLOW, BLACK, lin

V = lambda *a: np.array(a, float)
unit = lambda v: v / np.linalg.norm(v)
def mix(a, b, t): return '#' + ''.join(f'{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}' for i in (1, 3, 5))
BROWN, CREAM, GALV, SHADE = '#7a4a33', '#d8d3c4', '#a9b0ad', '#7d868b'

class Kit(Mesh):
    def face(s, pts, col, out, n=None):
        """convex polygon turned towards `out`; col is one colour or one per corner, n one normal per corner"""
        pts = [np.asarray(p, float) for p in pts]; N = sum(np.cross(pts[i] - pts[0], pts[i + 1] - pts[0]) for i in range(1, len(pts) - 1)); ix = list(range(len(pts)))
        if N @ out < 0: ix.reverse()
        C = [col] * len(pts) if isinstance(col, str) else col
        for i in range(1, len(ix) - 1):
            t = [ix[0], ix[i], ix[i + 1]]; k = len(s.p); s.tri(*[pts[q] for q in t], C[t[0]], n and [n[q] for q in t])
            if len(s.p) > k: s.c[-3:] = [lin(C[q]) for q in t]
    def bar(s, a, b, w, col, h=None, up=(0, 1, 0), ends=''):
        """square bar; its ends stay open unless named ('a', 'b', 'ab')"""
        a, b, x, y = s.frame(a, b, up); h = w if h is None else h; c = [x * i * w / 2 + y * j * h / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4): j = (i + 1) % 4; s.face([a + c[i], a + c[j], b + c[j], b + c[i]], col, c[i] + c[j])
        for e, p, o in (('a', a, a - b), ('b', b, b - a)):
            if e in ends: s.face([p + q for q in c], col, o)
    def rib(s, a, b, w, col):
        """three-sided bar with open ends, for thin members"""
        a, b, x, y = s.frame(a, b); c = [(x * math.sin(t) + y * math.cos(t)) * w * .62 for t in (0, 2.0944, 4.1888)]
        for i in range(3): j = (i + 1) % 3; s.face([a + c[i], a + c[j], b + c[j], b + c[i]], col, c[i] + c[j])
    def lathe(s, x, z, prof, k, top=False, bottom=False, turn=0):
        """[(radius, height, colour), ...] from bottom to top; the colour belongs to the band above that row"""
        D = [V(math.sin(t), 0, math.cos(t)) for t in (2 * math.pi * (i + turn) / k for i in range(k + 1))]; c = V(x, 0, z); at = lambda r, y, i: c + D[i] * r + V(0, y, 0)
        for (r0, y0, col), (r1, y1, _) in zip(prof, prof[1:]):
            sl = unit(V(y1 - y0, r0 - r1)); N = lambda i: D[i] * abs(sl[0]) + V(0, sl[1], 0)
            for i in range(k):
                p, n = ([at(r0, y0, i), at(r0, y0, i + 1), at(r1, y1, i + 1), at(r1, y1, i)], [N(i), N(i + 1), N(i + 1), N(i)])
                if r1 < 1e-6: p, n = p[:3], n[:3]
                if r0 < 1e-6: p, n = p[1:], n[1:]
                s.face(p, col, D[i] + D[i + 1] + V(0, 4 * sl[1], 0), n)
        for on, (r, y, col), o in ((top, prof[-1], 1), (bottom, prof[0], -1)):
            if on: s.face([at(r, y, i) for i in range(k)], col, V(0, o, 0))
    def loft(s, rings, cols, top=None):
        """rows of points going up, one colour per band"""
        for A, B, col in zip(rings, rings[1:], cols):
            m = (np.mean(A, 0) + np.mean(B, 0)) / 2; up = V(0, .6 * np.sign(np.linalg.norm(A[0] - A[len(A) // 2]) - np.linalg.norm(B[0] - B[len(B) // 2])), 0)
            for i in range(len(A)): j = (i + 1) % len(A); q = [A[i], A[j], B[j], B[i]]; o = np.mean(q, 0) - m; o[1] = 0; s.face(q, col, unit(o) + up)
        if top: s.face(rings[-1], top, V(0, 1, 0))

def utility_pole():                     # concrete pole with the yellow and black warning bands every street here has
    m = Kit(); r = lambda y: .19 - .008 * y
    m.lathe(0, 0, [(r(0), -.8, '#a5a298'), (r(9.42), 9.42, CONCRETE), (.06, 9.5, CONCRETE)], 8, top=True)
    for i in range(6): y = .5 + i * .25; m.lathe(0, 0, [(r(y) + .012, y, BLACK if i % 2 else YELLOW), (r(y + .25) + .012, y + .25, WHITE)], 8)
    for y in (8.75, 7.7): m.bar((-1.2, y, 0), (1.2, y, 0), .1, STEEL, ends='ab')
    for e in (-1, 1): m.rib((e * .75, 8.7, 0), (0, 8.2, 0), .05, SHADE); m.rib((e * .75, 7.65, 0), (0, 7.1, 0), .05, SHADE)
    for x in (-1, -.5, .5, 1): m.lathe(x, 0, [(.045, 8.8, BROWN), (.085, 8.87, BROWN), (.05, 8.93, BROWN), (.03, 9.01, BROWN)], 5, top=True)   # skirted insulators, wire on top
    for e in (-1, 1):                                                                                                       # transformers: ribbed tank, wide lid, two bushings
        x = e * .48; T = [(.17, 5.9, '#8f9794'), (.2, 5.96, GALV), (.2, 6.84, SHADE), (.235, 6.86, '#c2c8c4'), (.235, 6.92, '#c2c8c4'), (.1, 7.0, GALV)]; m.lathe(x, .12, T, 8, top=True)
        for a in (-.9, 0, .9, math.pi / 2 * e):
            d = V(math.sin(a), 0, math.cos(a)); s = V(d[2], 0, -d[0]) * .014; c = V(x, 0, .12); lo, hi = V(0, 6.08, 0), V(0, 6.72, 0); q = c + d * .24
            for f in (1, -1): p = c + d * .17 + s * f; m.face([p + lo, q + s * f + lo, q + s * f + hi, p + hi], '#8d9592', s * f)
            m.face([q - s + lo, q + s + lo, q + s + hi, q - s + hi], '#c2c8c4', d)
        for dx in (-.09, .09): m.lathe(x + dx, .12, [(.05, 6.95, CREAM), (.02, 7.14, CREAM)], 4, top=True)
        t = (x + e * .09, 7.12, .12); f = (e * .95, 7.3, .1); m.rib(t, f, .02, BLACK); m.rib((e * .95, 7.3, .1), (e * .95, 7.66, .05), .07, CREAM); m.rib((e * .95, 7.66, 0), (e, 8.78, 0), .02, BLACK)     # lead, fuse, lead
    m.bar((-.8, 5.85, .12), (.8, 5.85, .12), .1, STEEL, ends='ab'); m.rib((0, 5.4, .1), (0, 5.82, .3), .05, SHADE)
    def box(x, y0, y1, z0, z1, col, lid):
        P = lambda a, y, z: V(a * x, y, z); m.face([P(-1, y0, z1), P(1, y0, z1), P(1, y1, z1), P(-1, y1, z1)], col, V(0, 0, 1)); m.face([P(-1, y1, z0), P(1, y1, z0), P(1, y1, z1), P(-1, y1, z1)], lid, V(0, 1, 0)); m.face([P(-1, y0, z0), P(1, y0, z0), P(1, y0, z1), P(-1, y0, z1)], SHADE, V(0, -1, 0))
        for a in (1, -1): m.face([P(a, y0, z0), P(a, y0, z1), P(a, y1, z1), P(a, y1, z0)], col, V(a, 0, 0))
    box(.17, 2.2, 2.75, .1, .32, '#c9ccc8', '#dfe2de'); box(.12, 1.95, 2.1, .1, .2, WHITE, WHITE)
    m.face([(-.14, 2.24, .323), (.14, 2.24, .323), (.14, 2.7, .323), (-.14, 2.7, .323)], '#b7bbb6', V(0, 0, 1)); m.face([(-.07, 2.5, .326), (.07, 2.5, .326), (0, 2.63, .326)], YELLOW, V(0, 0, 1)); m.face([(.1, 2.36, .326), (.125, 2.36, .326), (.125, 2.46, .326), (.1, 2.46, .326)], DARK, V(0, 0, 1)); return m

def transmission_tower():
    m = Kit(); W = [(0, 3.9), (9, 2.3), (17, 1.3), (20.4, 1.05), (27.9, .55), (29.17, .5)]; C = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    w = lambda y: float(np.interp(y, *zip(*W))); at = lambda i, y: V(C[i % 4][0] * w(y), y, C[i % 4][1] * w(y))
    for (y0, _), (y1, _) in zip(W, W[1:]):
        for i in range(4): m.bar(at(i, y0 - (1 if y0 == 0 else 0)) if y0 else at(i, 0) + V(0, -1, 0), at(i, y1), .2 if y0 < 20 else .16, STEEL)
    Y = [0, 3.4, 6.4, 9, 12.2, 15.2, 17.9, 20.15, 21.65, 24.2, 26.67, 29.17]
    for a, b in zip(Y, Y[1:]):
        for i in range(4):
            m.rib(at(i, a), at(i + 1, b), .1, STEEL); m.rib(at(i + 1, a), at(i, b), .1, STEEL)
            m.bar(at(i, b), at(i + 1, b), .09, SHADE)
    for x, y in SOCKETS:
        t = y + .9
        if abs(x) > 1:                                                                                                      # arm: two chords from the front face, two from the back, meeting at the tip
            e = 1 if x > 0 else -1; hi, lo = t + .5, t - 1; tip = V(x, t, 0); F = (0, .3, .55, .78); P = {}
            for z in (-1, 1):
                for h, wd in ((hi, .13), (lo, .11)):
                    r = V(e * w(h), h, z * w(h)); m.bar(r, tip, wd, STEEL); P[z, h] = [r + (tip - r) * f for f in F]
                for i in range(3): m.rib(P[z, lo][i], P[z, hi][i + 1], .07, SHADE); m.rib(P[z, hi][i + 1], P[z, lo][i + 1], .07, SHADE)
            for i in (1, 2, 3): m.rib(P[-1, lo][i], P[1, lo][i], .07, SHADE); m.rib(P[-1, lo][i - 1], P[1, lo][i], .07, SHADE)
        else: m.bar((x, t, -w(t)), (x, t, w(t)), .12, STEEL)
        D = [(.03, y, DARK), (.03, y + .1, BROWN)]                                                                          # string of glass discs
        for q in range(3): h = y + .1 + q * .23; D += [(.125, h + .03, '#93603f'), (.035, h + .17, DARK)]
        m.lathe(x, 0, D + [(.03, y + .87, DARK)], 5, bottom=True)
    for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):                                                                       # footings, sloped on top
        R = lambda r, y: [V(a * 3.9 + p * r, y, b * 3.9 + q * r) for p, q in C]; m.loft([R(.5, -1), R(.5, .2), R(.3, .4)], [CONCRETE, '#c2bfb6'], '#c2bfb6')
    for i in range(4):                                                                                                      # spikes that stop climbers
        a, b = at(i, 4.4), at(i + 1, 4.4); o = unit(V(a[0] + b[0], 0, a[2] + b[2])); m.bar(a + o * .3, b + o * .3, .05, DARK)
        for f in np.linspace(.04, .96, 8): p = a + (b - a) * f; g = unit(b - a) * .05; m.face([p + o * .3 - g, p + o * .3 + g, p + o * .42 + V(0, .4, 0)], DARK, o); m.face([p + o * .3 - g, p + o * .3 + g, p + o * .42 + V(0, .4, 0)], DARK, -o)
        for p in (a, b): m.bar(p, p + o * .32, .05, DARK)
    for k in range(20):                                                                                                     # step bolts up one leg, both sides in turn
        y = 5.4 + k * 1.05; p = at(2, y); d = V(1, 0, 0) if k % 2 else V(0, 0, 1); m.rib(p + d * .08, p + d * .3, .05, DARK)
    z = w(2.6) + .03; Q = lambda s, h, y, e: [V(-s, y - h, e), V(s, y - h, e), V(s, y + h, e), V(-s, y + h, e)]
    m.bar((-w(2.6), 2.6, w(2.6)), (w(2.6), 2.6, w(2.6)), .07, SHADE); m.face(Q(.5, .36, 2.6, z + .04), YELLOW, V(0, 0, 1)); m.face(Q(.5, .36, 2.6, z + .03), SHADE, V(0, 0, -1))
    m.face([(.1, 2.88, z + .045), (-.14, 2.57, z + .045), (.03, 2.57, z + .045)], BLACK, V(0, 0, 1)); m.face([(-.1, 2.32, z + .045), (.14, 2.63, z + .045), (-.03, 2.63, z + .045)], BLACK, V(0, 0, 1)); return m

def stone_stele():                      # memorial: stepped base, moulded pedestal, framed dark face, hip roof with raised corners; no writing
    m = Kit(); R = lambda x, z, y, c=0: [V(a * x, y, b * z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] if not c else [V(p, y, q) for p, q in ((-x, -z + c), (-x + c, -z), (x - c, -z), (x, -z + c), (x, z - c), (x - c, z), (-x + c, z), (-x, z - c))]
    r, col = [], []
    for i, s in enumerate((2.9, 2.35, 1.8)):
        g = ('#a8a59c', '#b4b1a8', '#bfbcb2')[i]; y = i * .28; r += [R(s, s, y if i else -.8), R(s, s, y + .22), R(s - .06, s - .06, y + .28)]; col += [mix(g, '#6f6c64', .18), mix(g, '#ffffff', .25), g]
    r += [R(1.38, .93, .84), R(1.38, .93, 1.0), R(1.2, .75, 1.1), R(1.2, .75, 1.42), R(1.33, .88, 1.52), R(1.33, .88, 1.68), R(.98, .55, 1.78)]
    m.loft(r, col + ['#99968e', '#aaa79e', '#7f7d76', '#8f8d86', '#99968e', '#aaa79e'])
    for e in (1, -1):                                                                                                       # lotus petals round the waist of the pedestal
        for i in range(5): x = (i - 2) * .44; m.face([(x - .17, 1.12, e * .765), (x + .17, 1.12, e * .765), (x + .1, 1.38, e * .775), (x - .1, 1.38, e * .775)], '#a8a59c', V(0, 0, e))
        for i in range(3): z = (i - 1) * .46; m.face([(e * 1.215, 1.12, z - .17), (e * 1.215, 1.12, z + .17), (e * 1.225, 1.38, z + .1), (e * 1.225, 1.38, z - .1)], '#a8a59c', V(e, 0, 0))
    m.loft([R(.95, .52, 1.74), R(.95, .52, 1.95), R(.85, .42, 2.03)], ['#99968e', '#aeaba2'])
    B, T = R(.85, .42, 2.03, .1), R(.85, .42, 6.12, .1)
    for i in range(8):
        j = (i + 1) % 8; o = np.mean([B[i], B[j]], 0) * V(1, 0, 1)
        if i not in (1, 5): m.face([B[i], B[j], T[j], T[i]], '#b4b1a8' if i % 2 == 0 else '#a19e95', o)
    for e in (1, -1):                                                                                                       # frame, sunk face; gold line and ring on the front
        S = lambda x, y0, y1, z: [V(-x, y0, z * e), V(x, y0, z * e), V(x, y1, z * e), V(-x, y1, z * e)]; o = V(0, 0, e)
        a, b, c = S(.75, 2.03, 6.12, .42), S(.6, 2.3, 5.7, .42), S(.55, 2.35, 5.65, .36)
        for i in range(4): j = (i + 1) % 4; m.face([a[i], a[j], b[j], b[i]], '#a19e95', o); m.face([b[i], b[j], c[j], c[i]], '#85827a', o * 3 - (b[i] + b[j] - V(0, 8, 0)) * V(1, 1, 0))
        m.face(c, '#4c4f50', o)
        if e < 0: continue
        g, h = S(.47, 2.45, 5.55, .362), S(.44, 2.48, 5.52, .362)
        for i in range(4): j = (i + 1) % 4; m.face([g[i], g[j], h[j], h[i]], '#b0955a', o)
        P = lambda q, i: V(math.sin(.7854 * i + .3927) * q, 4.95 + math.cos(.7854 * i + .3927) * q, .364)
        for i in range(8): m.face([P(.27, i), P(.27, i + 1), P(.2, i + 1), P(.2, i)], '#b0955a', o)
    m.loft([R(.86, .43, 6.1), R(1.06, .62, 6.24), R(1.06, .62, 6.4)], ['#7f7d76', '#99968e'])
    X, Z, y0 = 1.3, .84, 6.38                                                                                        # roof: eaves rise to the corners, slope flattens towards them
    n = lambda s: 6 if abs(s) == 1 else 4; ed = lambda s, i: (lambda t: ((V(t * X, 0, s * Z) if abs(s) == 1 else V(s / 2 * X, 0, t * Z)) + V(0, y0 + .13 * abs(t) ** 2.5, 0)))(2 * i / n(s) - 1); rg = lambda s, i: V((2 * i / n(s) - 1) * .5, 6.92, 0) if abs(s) == 1 else V(s / 2 * .5, 6.92, 0)
    for s in (1, -1, 2, -2):
        o = V(0, 0, s) if abs(s) == 1 else V(s / 2, 0, 0); N = n(s)
        for i in range(N):
            a, b, c, d = ed(s, i), ed(s, i + 1), rg(s, i + 1), rg(s, i); M = lambda p, q: p * .45 + q * .55 - V(0, .07, 0); g = '#85837b' if i % 2 else '#99968e'; dn = V(0, .09, 0)
            m.face([a, b, M(b, c)], g, o + V(0, 1, 0)); m.face([a, M(b, c), M(a, d)], g, o + V(0, 1, 0)); m.face([M(a, d), M(b, c), c, d], g, o + V(0, 1, 0)); m.face([a - dn, b - dn, b, a], '#aeaba2', o)
        m.face([ed(s, 0) - dn, ed(s, N // 2) - dn, ed(s, N) - dn, V(0, 6.36, 0)], '#6b6962', V(0, -1, 0))
    m.bar((-.56, 6.93, 0), (.56, 6.93, 0), .1, '#aeaba2', ends='ab'); m.lathe(0, 0, [(.07, 6.95, '#aeaba2'), (.11, 7.03, '#aeaba2'), (0, 7.1, WHITE)], 4); return m

def shrub_cluster():                    # same eleven spots as the first version, each now a mound of overlapping leaf skirts
    m = Kit(); r = np.random.default_rng(7); C = ('#4d7a3a', '#5a8a42', '#436d36', '#668f4a'); L = []
    for i in range(11): a, d = r.random() * 6.28, 2.9 * math.sqrt(r.random()); R = .7 + r.random() * .55; L.append((V(d * math.cos(a), R * .45, d * math.sin(a)), R, C[i % 4]))
    q = np.random.default_rng(3); inside = lambda p, me: any(o is not me and np.linalg.norm((p - o[0]) / V(1, .8, 1)) < o[1] * .86 for o in L)
    for me in L:
        c, R, g = me; spin = q.random() * 6.28; ax = unit(V(q.uniform(-.38, .38), 1, q.uniform(-.38, .38))); u = unit(np.cross(ax, V(0, 0, 1))); w = np.cross(u, ax)
        at = lambda th, a, k: c + (u * math.sin(th) * math.cos(a) + ax * math.cos(th) + w * math.sin(th) * math.sin(a)) * V(1, .86, 1) * R * k
        for k, (t0, t1, n) in enumerate(((0, 46, 6), (21, 80, 9), (45, 112, 7))):
            t0, t1 = math.radians(t0), math.radians(t1); s = spin + k * .5; hi, lo = mix(g, '#b5d468', .42 - .16 * k), mix(g, '#1f3d22', .16 + .22 * k); T, D, B = [], [], []
            for i in range(n):
                a, b = s + 6.2832 * (i + q.uniform(-.22, .22)) / n, s + 6.2832 * (i + .5) / n
                T.append(at(t1 * q.uniform(1.0, 1.2), a, 1.02 + .07 * q.random())); D.append(at(t0 + (t1 - t0) * q.uniform(.66, .74), b, 1.0)); B.append(at(t0, a, (1, .94, .8)[k]))
            if k == 2: T = [V(c[0] + (p[0] - c[0]) * 1.0, -.56 + .1 * q.random(), c[2] + (p[2] - c[2]) * 1.0) for p in T]            # skirts reach into the ground, also on a slope
            if k == 2: D = [V(c[0] + (p[0] - c[0]) * .97, -.04 - .1 * q.random(), c[2] + (p[2] - c[2]) * .97) for p in D]
            top = at(0, 0, 1.02); nm = lambda p: unit((p - c) * V(1, 1.3, 1) + V(0, .15 * R, 0))
            for i in range(n):
                j = (i + 1) % n; F = [((top, T[i], D[i]), (lo, hi, lo)), ((top, D[i], T[j]), (lo, lo, hi))] if k == 0 else [((B[i], T[i], D[i]), (lo, hi, lo)), ((B[i], D[i], B[j]), (lo,) * 3), ((B[j], D[i], T[j]), (lo, lo, hi))]
                for f, cs in F:
                    if all(inside(p, me) for p in f): continue
                    e = np.cross(f[1] - f[0], f[2] - f[0]); o = np.mean(f, 0) - c; e = unit(e) * (1 if e @ o > 0 else -1); m.face(f, cs, o, [unit(nm(p) + e * .5) for p in f])
    return m
