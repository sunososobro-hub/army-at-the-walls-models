"""Three flower pots for the Taiwan low-poly shelf, each with _mid and _far: python3 tools/nature/flowerpots.py <folder with the old files> [name]
Nodes, materials and vertex fields are read from the old file and kept; only the shapes (and the free squares of the shop pot's own palette) are new.
The materials are one-sided, so every leaf and petal has a front and a back. All three sizes are drawn from the same random plants, so they do not jump when the game switches."""
import io, json, math, os, random, struct, sys
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/taiwan/lowpoly/nature')
A = lambda *v: np.array(v, float)
unit = lambda v: v / (np.linalg.norm(v) or 1)
around = lambda a: A(math.sin(a), 0, math.cos(a))
UP, DOWN = A(0, 1, 0), A(0, -1, 0)

class Part:
    """triangles of one node: corners, corner normals, corner shade (0 dark .. 1 light)"""
    def __init__(self): self.t = []
    def tri(self, P, N=None, S=(.5, .5, .5)):
        P = np.array(P, float); n = np.cross(P[1] - P[0], P[2] - P[0])
        if np.linalg.norm(n) > 1e-10: self.t.append((P, np.array(N, float) if N is not None else np.array([unit(n)] * 3), S))
    def both(self, P, N, S, back=.9, flat=None):
        """front and back of a thin sheet; the back is a little darker"""
        self.tri(P, N, S); self.tri(P[::-1], [-np.asarray(n) for n in N][::-1], [s * back for s in S][::-1] if flat is None else [flat] * 3)
    def lathe(self, prof, n, dark=False, crease=48, wob=0):
        """profile [(radius, height, shade)] walked so that the outside is on the right hand; flat bands stay flat, corners sharper than crease stay sharp"""
        F = []
        for (r, y, _), (R, Y, _) in zip(prof, prof[1:]): F.append(unit(A(Y - y, r - R)))
        def nv(i, seg):
            m = i - 1 if i == seg else i
            return unit(F[seg] + F[m]) if 0 <= m < len(F) and F[m] @ F[seg] > math.cos(math.radians(crease)) else F[seg]
        for i in range(len(F)):
            (r, y, s), (R, Y, S), a, b = prof[i], prof[i + 1], nv(i, i), nv(i + 1, i)
            for k in range(n):
                p, q = [2 * math.pi * (k + d) / n for d in (0, 1)]; at = lambda r, y, t: around(t) * r + UP * y; no = lambda m, t: DOWN if dark else around(t) * m[0] + UP * m[1]
                self.tri((at(r, y, p), at(r, y, q), at(R, Y, q)), [no(a, p), no(a, q), no(b, q)], (s, s, S)); self.tri((at(r, y, p), at(R, Y, q), at(R, Y, p)), [no(a, p), no(b, q), no(b, p)], (s, S, S))
    def tube(self, pts, r, n=3, S=(.3, .8)):
        pts = [np.asarray(p, float) for p in pts]; R = []
        for i, p in enumerate(pts):
            d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); u = unit(np.cross(A(0, 0, 1) if abs(d[2]) < .9 else A(1, 0, 0), d)); w = np.cross(d, u); R.append([(p + r * e, e) for e in (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * w for k in range(n))])
        sh = np.linspace(S[0], S[1], len(pts))
        for i in range(len(pts) - 1):
            for k in range(n):
                a, b, c, d = R[i][k], R[i][(k + 1) % n], R[i + 1][(k + 1) % n], R[i + 1][k]
                self.tri((a[0], b[0], c[0]), (a[1], b[1], c[1]), (sh[i], sh[i], sh[i + 1])); self.tri((a[0], c[0], d[0]), (a[1], c[1], d[1]), (sh[i], sh[i + 1], sh[i + 1]))
    def leaf(self, root, a, L, W, e0, e1, seg, wide=.5, fold=.22, S=(.15, .9), base=.25, twist=0, thin=True):
        """a leaf folded along its middle: leaves the root at angle e0 above the ground and bends to e1; wide: where it is widest; thin=False: front only, for leaves lying on a bush"""
        sheet = self.both if thin else self.tri; out, side = around(a), around(a + math.pi / 2); p = np.array(root, float); M, E1, E2, T = [], [], [], [i / seg for i in range(seg + 1)] if seg > 1 else [0, .5, 1]
        for i, t in enumerate(T):
            if i:
                for q in range(4): u = T[i - 1] + (t - T[i - 1]) * (q + .5) / 4; e = e0 + (e1 - e0) * u; p = p + (out * math.cos(e) + UP * math.sin(e)) * L * (t - T[i - 1]) / 4
            e = e0 + (e1 - e0) * t; n = UP * math.cos(e) - out * math.sin(e); s = side * math.cos(twist * t) + n * math.sin(twist * t); w = W / 2 * (base + (1 - base) * math.sin(math.pi / 2 * min(1, t / wide)) if t < wide else math.cos(math.pi / 2 * (t - wide) / (1 - wide)) ** .8)
            M.append(p - n * w * fold * 1.6); E1.append(p - s * w); E2.append(p + s * w)
        M[0], M[-1] = M[0], p; sh = [S[0] + (S[1] - S[0]) * t for t in T]
        if seg == 1:                                           # far away: one folded kite
            for P, S in (((M[0], M[2], E2[1]), (sh[0], sh[2], sh[1])), ((M[0], E1[1], M[2]), (sh[0], sh[1], sh[2]))): sheet(P, [unit(np.cross(P[1] - P[0], P[2] - P[0]))] * 3, S)
            return
        for E, flip in ((E1, False), (E2, True)):
            N = []
            for i in range(len(T)):
                t = M[min(i + 1, len(T) - 1)] - M[max(i - 1, 0)]; q = min(max(i, 0), len(T) - 2); s = E[q] - M[q]; n = unit(np.cross(s, t)); N.append(-n if flip else n)
            for i in range(len(T) - 1):
                last = i == len(T) - 2; tris = [((M[i], E[i], M[i + 1]), (i, i, i + 1))] + ([] if last else [((E[i], E[i + 1], M[i + 1]), (i, i + 1, i + 1))])
                for P, ix in tris:
                    if N[i] @ np.cross(P[1] - P[0], P[2] - P[0]) < 0: P, ix = P[::-1], ix[::-1]
                    sheet(P, [N[k] for k in ix], [sh[k] for k in ix])

def flower(petal, center, c, n, r, k, cup, shape, q, rnd, core=.3, S=(.25, .95), spin=0):
    """k petals around direction n; cup: how steeply they rise; shape 'long' (daisy), 'round' (broad, two-pointed)"""
    c, n = np.asarray(c, float), unit(np.asarray(n, float)); u = unit(np.cross(n, A(.3, .1, 1))); v = np.cross(n, u)
    for i in range(k):
        a = 2 * math.pi * i / k + spin + rnd.uniform(-.06, .06); d = u * math.cos(a) + v * math.sin(a); s = np.cross(n, d); R = r * rnd.uniform(.93, 1.05); w = r * math.tan(math.pi / k) * (1.02 if shape == 'long' else .72)
        at = lambda t, x, h: c + d * R * t + s * x * w + n * R * h
        b, m, l, g = at(core * .5, 0, 0), at(.62, 0, cup * .62 - .05), at(.7, 1, cup * .75), at(.7, -1, cup * .75)
        if shape == 'long' or q: tip = at(1, 0, cup * .8); T = [((b, tip, l), (0, 1, .7)), ((b, g, tip), (0, .7, 1) if shape == 'long' else (0, .2, .4))]
        else: x, y = at(1, .5, cup * .85), at(1, -.5, cup * .85); T = [((b, y, x), (0, 1, 1)), ((b, x, l), (0, 1, .7)), ((b, g, y), (0, .2, .4))]       # one side darker: the petals read one by one
        whole = unit(sum(unit(np.cross(P[1] - P[0], P[2] - P[0])) for P, _ in T))
        for P, sh in T:
            f = unit(np.cross(P[1] - P[0], P[2] - P[0])) if shape == 'long' and q == 0 else whole
            if f @ n < 0: P, sh, f = P[::-1], sh[::-1], -f
            petal.both(P, [f] * 3, [S[0] + (S[1] - S[0]) * z for z in sh], .85, .3 if shape == 'round' else None)
    if center is not None:
        m, h, w = (6, 5, 4)[q], r * core * .75, r * core; ring = [c + (u * math.cos(2 * math.pi * j / m) + v * math.sin(2 * math.pi * j / m)) * w + n * r * .02 for j in range(m)]; top = c + n * h
        up = [c + (x - c) * .62 + n * h * .8 for x in ring]
        for j in range(m):
            o = (j + 1) % m; no = lambda p: unit(p - c + n * h * .3); e = lambda *P: center.tri(P, [no(p) for p in P], [.35 if p is ring[j] or p is ring[o] else .85 for p in P])
            if q: e(ring[j], ring[o], top)
            else: e(ring[j], ring[o], up[o]); e(ring[j], up[o], up[j]); e(up[j], up[o], top)

def stem(part, root, top, n, r, q):
    """from the soil to the back of the flower, arriving along its direction"""
    root, top = np.asarray(root, float), np.asarray(top, float); mid = root * .5 + top * .5 + A(root[0] - top[0], 0, root[2] - top[2]) * .18
    part.tube([root, mid, top - unit(n) * .004] if q == 0 else [root, top], r, 3)

def ground(part, r, y, n, rnd, dark, h=.02):
    """bumpy soil, higher in the middle"""
    ring = [around(2 * math.pi * k / n) * r + UP * y for k in range(n)]; m = max(5, n // 2); inn = [around(2 * math.pi * (k + .25) / m) * r * .55 + UP * (y + h * rnd.uniform(.5, 1.1)) for k in range(m)]; top = UP * (y + h * 1.1); N = [DOWN] * 3 if dark else None
    ang = lambda i, c: 2 * math.pi * (i + (.25 if c == m else 0)) / c; i = j = 0
    while i < n or j < m:
        if j >= m or (i < n and ang(i + 1, n) <= ang(j + 1, m)): part.tri((ring[i % n], ring[(i + 1) % n], inn[j % m]), N, (.1, .1, .6)); i += 1
        else: part.tri((ring[i % n], inn[(j + 1) % m], inn[j % m]), N, (.1, .6, .6)); j += 1
    for k in range(m): part.tri((inn[k], inn[(k + 1) % m], top), N, (.6, .6, .9))

# ---- the three pots: each returns {node: Part}, q = 0 near, 1 mid, 2 far ----
def large(q):
    """white daisies over broad leaves in a wide pot with a saucer"""
    P = {k: Part() for k in 'centers leaves petals pot soil stems trim'.split()}; rnd = random.Random(5); n = (20, 14, 10)[q]
    P['trim'].lathe([(.30, 0, .2), (.338, .018, .5), (.35, .05, .9), (.334, .054, 1), (.315, .03, .5), (.155, .026, .1)] if q == 0 else [(.30, 0, .2), (.35, .05, .9), (.325, .05, .9), (.155, .026, .1)], n)
    P['pot'].lathe([(.165, .026, .05), (.172, .05, .25), (.212, .125, .6), (.238, .196, .8)] if q == 0 else [(.165, .026, .05), (.238, .196, .8)], n)
    P['trim'].lathe([(.236, .194, .4), (.256, .202, .8), (.256, .222, .9), (.243, .232, .6)] if q == 0 else [(.236, .194, .4), (.256, .21, .9), (.243, .232, .6)], n)
    P['pot'].lathe([(.243, .23, .85), (.25, .31, .35)], n)
    P['trim'].lathe([(.248, .306, 0), (.284, .316, .4), (.298, .342, .8), (.294, .376, 1), (.276, .392, 1), (.256, .386, .8), (.246, .345, .1)] if q == 0 else [(.248, .306, 0), (.298, .335, .7), (.292, .388, 1), (.256, .388, .8), (.246, .345, .1)], n)
    ground(P['soil'], .249, .35, n, rnd, False)
    L = []
    for k in range(13): L.append((k * 2 * math.pi / 13 + rnd.uniform(-.12, .12), .07, rnd.uniform(.30, .36), rnd.uniform(.105, .125), rnd.uniform(.95, 1.15), rnd.uniform(-.75, -.45), rnd.uniform(.72, .95)))
    for k in range(10): L.append((k * 2 * math.pi / 10 + .3 + rnd.uniform(-.15, .15), .045, rnd.uniform(.24, .29), rnd.uniform(.085, .105), rnd.uniform(1.2, 1.35), rnd.uniform(-.1, .25), rnd.uniform(.85, 1.1)))
    for k in range(5): L.append((k * 2 * math.pi / 5 + .7, .02, rnd.uniform(.17, .21), .07, 1.45, rnd.uniform(.7, 1.0), 1.15))
    for i, (a, r, l, w, e0, e1, s) in enumerate(L):
        if (q == 1 and i % 7 == 6) or (q == 2 and i % 3 == 2): continue
        P['leaves'].leaf(around(a) * r + UP * .352, a, l, w * (1.2 if q == 2 else 1), e0, e1, (4, 2, 1)[q], .55, .2, (.05, .85 * s), .22, .25 * math.sin(i * 7))
    F = [(0, 0, .705, .072)] + [(k * 2 * math.pi / 5 + .5, .125 + .025 * (k % 2), .655 - .03 * (k % 2) + rnd.uniform(-.01, .01), .066) for k in range(5)] + [(k * 2 * math.pi / 4 + 1.3, .215, .575 + rnd.uniform(-.02, .02), .058) for k in range(4)]
    for i, (a, r, y, s) in enumerate(F):
        c = around(a) * r + UP * y; d = UP + around(a) * (r * 4.2 + .12) + A(.0, 0, .12); f = (9, 6, 5)[q]
        flower(P['petals'], P['centers'], c, d, s, f, .16, 'long', q, rnd, .34, (.3, 1), i); stem(P['stems'], around(a) * r * .35 + UP * .35, c, d, .0055 if q < 2 else .007, q)
    return P

def shop(q):
    """a round bush of small leaves full of pink and white flowers, spilling over a tall pot"""
    P = {k: Part() for k in 'pot_center pot_leaf pot_pink pot_pot pot_soil pot_stem pot_trim pot_white'.split()}; rnd = random.Random(9); n = (18, 11, 9)[q]
    P['pot_trim'].lathe([(.128, 0, 0), (.14, .004, 0), (.142, .024, 0), (.132, .034, 0)] if q == 0 else [(.13, 0, 0), (.142, .02, 0), (.132, .034, 0)], n)
    P['pot_pot'].lathe([(.132, .032, .6), (.158, .13, .6), (.175, .218, .6)] if q == 0 else [(.132, .032, .6), (.175, .218, .6)], n)
    P['pot_trim'].lathe([(.174, .214, 0), (.197, .222, 1), (.202, .27, 1), (.19, .284, 1), (.172, .28, 1), (.166, .25, 0)] if q == 0 else [(.174, .214, 0), (.202, .225, 1), (.198, .284, 1), (.172, .284, 1), (.166, .25, 0)], n)
    ground(P['pot_soil'], .168, .255, n, rnd, False, .012)
    m = (9, 7, 6)[q]; P['pot_leaf'].lathe([(.135, .265, 0), (.175, .35, .1), (.15, .45, .5), (.07, .52, .5), (0, .53, .5)] if q == 0 else [(.135, .265, 0), (.17, .38, .4), (.07, .52, .5), (0, .53, .5)], m, True)   # the dark inside of the bush
    N = 93
    for k in range(N):                                         # leaves spread evenly over an egg and lie on it like shingles, tips lifted
        t = (k + .5) / N; el = math.asin(1 - 1.36 * t); a = k * 2.39996; d = around(a) * math.cos(el) + UP * math.sin(el); c = around(a) * (.178 * math.cos(el)) + UP * (.41 + .135 * math.sin(el)); l, w, j, z, e = rnd.uniform(.105, .135), rnd.uniform(.094, .114), rnd.uniform(-.5, .5), rnd.random(), rnd.uniform(-.2, .25)
        if (q == 1 and k % 3 == 2) or (q == 2 and k % 2): continue
        f = (1, 1.15, 1.45)[q]; s = .12 + .55 * (1 - t) + .4 * z
        P['pot_leaf'].leaf(c, a + j, l * f ** .5, w * f, el - .55 + e, el - 1.55 + e, (2, 1, 1)[q], .48, .2, (s, s), .1, 0, False)
    for k in range((6, 6, 3)[q]): P['pot_leaf'].leaf(UP * .535, k * 2 * math.pi / (6, 6, 3)[q] + .4, .1, .085 * (1, 1, 1.5)[q], .75, -.1, (2, 1, 1)[q], .5, .2, (.5 + .3 * (k % 2),) * 2, .1, 0, False)      # the crown
    F = [(k * 2.39996 + .4, math.asin(1 - .86 * (k + .3) / 13)) for k in range(13)]
    for i, (a, el) in enumerate(F):
        if q == 2 and i % 2: continue
        d = around(a) * math.cos(el) + UP * math.sin(el); r = 1 + rnd.uniform(-.03, .07); c = around(a) * (.245 * r * math.cos(el)) + UP * (.43 + .30 * r * math.sin(el)); f = unit(d + UP * .35 + A(0, 0, .15)); s = rnd.uniform(.054, .064)
        flower(P['pot_white' if i % 3 == 1 else 'pot_pink'], P['pot_center'], c, f, s, 5, .2, 'round', q, rnd, .34, (.2, .95), i); stem(P['pot_stem'], around(a) * .1 * math.cos(el) + UP * (.42 + .1 * math.sin(el)), c, f, .0045 if q < 2 else .006, q)
    return P

def street(q):
    """long arching leaves and a few double flowers in a wide old pot"""
    P = {k: Part() for k in 'pot_center pot_leaf pot_pink pot_pot pot_soil pot_stem pot_trim pot_white'.split()}; rnd = random.Random(21); n = (20, 12, 9)[q]
    P['pot_trim'].lathe([(.155, 0, 0), (.17, .004, 0), (.172, .026, 0), (.16, .036, 0)] if q == 0 else [(.155, 0, 0), (.172, .022, 0), (.16, .036, 0)], n)
    P['pot_pot'].lathe([(.16, .034, 0), (.192, .1, 0), (.212, .17, 0), (.216, .228, 0)] if q == 0 else [(.16, .034, 0), (.216, .228, 0)], n)
    P['pot_trim'].lathe([(.214, .226, 0), (.236, .234, 0), (.24, .262, 0), (.238, .292, 0), (.226, .306, 0), (.208, .303, 0)] if q == 0 else [(.214, .226, 0), (.24, .24, 0), (.236, .304, 0), (.208, .304, 0)], n)
    P['pot_trim'].lathe([(.208, .303, 0), (.198, .262, 0)], n, True); ground(P['pot_soil'], .2, .266, n, rnd, True)
    L = []
    for k in range(15): L.append((k * 2 * math.pi / 15 + rnd.uniform(-.1, .1), .115, rnd.uniform(.30, .35), .056, rnd.uniform(1.15, 1.3), rnd.uniform(-1.0, -.7)))
    for k in range(11): L.append((k * 2 * math.pi / 11 + .2 + rnd.uniform(-.1, .1), .06, rnd.uniform(.32, .37), .052, rnd.uniform(1.35, 1.45), rnd.uniform(-.55, -.1)))
    for k in range(6): L.append((k * 2 * math.pi / 6 + .5, .02, rnd.uniform(.26, .31), .046, 1.5, rnd.uniform(.5, .9)))
    for i, (a, r, l, w, e0, e1) in enumerate(L):
        if (q == 1 and i % 4 == 3) or (q == 2 and i % 3 == 2): continue
        P['pot_leaf'].leaf(around(a) * r + UP * .27, a, l, w * (1, 1.25, 1.6)[q], e0, e1, (3, 2, 1)[q], .4, .3, (.5, .5), .55, .3 * math.sin(i * 5))
    F = [(.3, .02, .70, .062, 0), (1.5, .115, .655, .058, 1), (2.9, .12, .625, .06, 0), (4.2, .125, .665, .056, 1), (5.4, .13, .61, .058, 0)]
    for i, (a, r, y, s, white) in enumerate(F):
        c = around(a) * r + UP * y; d = unit(UP + around(a) * (r * 4 + .1) + A(0, 0, .2)); p = P['pot_white' if white else 'pot_pink']
        flower(p, None if q < 2 else P['pot_center'], c, d, s, (6, 5, 5)[q], .22, 'round' if q == 0 else 'long', q, rnd, .3, spin=i)
        if q < 2: flower(p, P['pot_center'], c + d * s * .1, d, s * .68, 5 - q, .55, 'round' if q == 0 else 'long', q, rnd, .38, spin=i + .5)
        stem(P['pot_stem'], around(a) * r * .4 + UP * .27, c, d, .005 if q < 2 else .0065, q)
    return P

# ---- colour ----
hexlin = lambda h: A(*[(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))])
RAMP = {'centers': ((.62, .30, .015), (.95, .62, .05)), 'leaves': ((.012, .062, .012), (.085, .30, .05)), 'petals': ((.72, .60, .42), (.96, .90, .82)), 'pot': ((.23, .050, .017), (.40, .095, .033)), 'soil': ((.018, .010, .005), (.062, .036, .018)), 'stems': ((.02, .085, .015), (.06, .22, .036)), 'trim': ((.10, .023, .008), (.255, .060, .019))}
# the shop pot's palette is 4 x 4 flat squares; these squares were free in this file. (column, row): new colour
SHADES = {(0, 0): '8f4a2f', (1, 0): '284f2a', (2, 0): '4d8f45', (3, 0): 'e27aa6', (1, 1): '7a3d26', (2, 3): 'e6dfcf'}
TILE = {'pot_center': [(3, 1)], 'pot_leaf': [(1, 0), (2, 2), (2, 0)], 'pot_pink': [(3, 0), (2, 1)], 'pot_pot': [(0, 1)], 'pot_soil': [(0, 3)], 'pot_stem': [(2, 2)], 'pot_trim': [(1, 1), (0, 0)], 'pot_white': [(2, 3), (0, 2)]}

def paint(png):
    from PIL import Image
    im = Image.open(io.BytesIO(png)).convert('RGBA'); s = im.size[0] // 4
    for (x, y), h in SHADES.items(): im.paste(tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,), (x * s, y * s, x * s + s, y * s + s))
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True); return b.getvalue()

def save(name, src, parts, box):
    """box: outer size of the old near file; only the plants are stretched to it, the pot is drawn to size"""
    b = open(f'{src}/{name}.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); old = b[28 + n:]; acc, views, blob, tris = [], [], b'', 0
    def view(raw, **k):
        nonlocal blob
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw), **k}); blob += raw + b'\0' * (-len(raw) % 4); return len(views) - 1
    def add(a, kind, comp, target, **k): acc.append({'bufferView': view(a.tobytes(), target=target), 'componentType': comp, 'count': a.size if kind == 'SCALAR' else len(a), 'type': kind, **k}); return len(acc) - 1
    if j.get('images'):
        v = j['bufferViews'][j['images'][0]['bufferView']]; o = v.get('byteOffset', 0); pic = view(paint(old[o:o + v['byteLength']])); j['images'][0]['bufferView'] = pic
    lo = np.min([P.min(0) for p in parts.values() for P, *_ in p.t], 0); hi = np.max([P.max(0) for p in parts.values() for P, *_ in p.t], 0)
    for node in j['nodes']:
        part = parts[node['name']]; pr = j['meshes'][node['mesh']]['primitives'][0]; at0 = pr['attributes']; seen, V, I = {}, [], []
        for P, N, S in part.t:
            if 'COLOR_0' in at0: a, z = map(np.array, RAMP[node['name']]); C = [np.r_[a + (z - a) * min(max(s, 0), 1.1), 1] for s in S]
            elif 'TEXCOORD_0' in at0: t = TILE[node['name']]; x, y = t[min(len(t) - 1, max(0, int(sum(S) / 3 * len(t))))]; C = [A(x / 4 + .125, y / 4 + .125)] * 3
            else: C = [A()] * 3
            for v in zip(P, N, C):
                v = np.concatenate([v[0], v[1], v[2]]); k = tuple(np.round(v, 4))
                if k not in seen: seen[k] = len(V); V.append(v)
                I.append(seen[k])
        V = np.array(V); X = V[:, :3].astype('<f4'); tris += len(I) // 3; pr['indices'] = add(np.array(I, '<u2'), 'SCALAR', 5123, 34963)
        at = {'POSITION': add(X, 'VEC3', 5126, 34962, min=X.min(0).tolist(), max=X.max(0).tolist()), 'NORMAL': add(V[:, 3:6].astype('<f4'), 'VEC3', 5126, 34962)}
        if 'COLOR_0' in at0: at['COLOR_0'] = add((V[:, 6:10].clip(0, 1) * 65535).round().astype('<u2'), 'VEC4', 5123, 34962, normalized=True)
        if 'TEXCOORD_0' in at0: at['TEXCOORD_0'] = add(V[:, 6:8].astype('<f4'), 'VEC2', 5126, 34962)
        pr['attributes'] = at
    j.update(accessors=acc, bufferViews=views, buffers=[{'byteLength': len(blob)}]); j['asset']['generator'] = 'meshmoor tools/nature/flowerpots.py'
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    d = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob
    open(f'{OUT}/{name}.glb', 'wb').write(d); print(f'{name}: {tris} triangles, {len(d)} bytes (was {len(b)}), box {lo.round(3)} {hi.round(3)}, old {box[0].round(3)} {box[1].round(3)}')

def oldbox(f):
    b = open(f, 'rb').read(); j = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]]); a = [j['accessors'][m['primitives'][0]['attributes']['POSITION']] for m in j['meshes']]
    return np.min([x['min'] for x in a], 0), np.max([x['max'] for x in a], 0)

PLANT = {'centers', 'leaves', 'petals', 'stems', 'pot_center', 'pot_leaf', 'pot_pink', 'pot_stem', 'pot_white'}
def fit(parts, lo, hi, pot):
    """stretch the plant sideways and upwards (from the soil) to the old outer box"""
    X = np.concatenate([P for k, p in parts.items() if k in PLANT for P, *_ in p.t]); a, b = X.min(0), X.max(0); y0 = pot
    def f(P):
        Q = P.copy()
        for i in (0, 2): Q[:, i] = np.where(P[:, i] > 0, P[:, i] * hi[i] / b[i], P[:, i] * lo[i] / a[i])
        Q[:, 1] = np.where(P[:, 1] > y0, y0 + (P[:, 1] - y0) * (hi[1] - y0) / (b[1] - y0), P[:, 1]); return Q
    for k, p in parts.items():
        if k in PLANT: p.t = [(f(P), N, S) for P, N, S in p.t]
    return parts

if __name__ == '__main__':
    for f, soil in ((large, .36), (shop, .27), (street, .28)):
        name = 'flower_pot_' + f.__name__
        if len(sys.argv) > 2 and f.__name__ not in sys.argv[2:]: continue
        box = oldbox(f'{sys.argv[1]}/{name}.glb')
        for q, tail in enumerate(('', '_mid', '_far')): save(name + tail, sys.argv[1], fit(f(q), *box, soil), box)
