"""Things people hold, last four (#138): cakes in a paper bag, grilled sausage, tea picker's basket, oil-paper umbrella; low-poly. python3 tools/siege/handheld_more.py [name ...]
The game paints every `tint` node (cakes, sausage) itself, so nothing here may depend on that colour. Basket and umbrella are one mesh with vertex colours, as before.
Faces are single-sided: whatever can be seen from both sides (bag, straps, umbrella) is built twice."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from festival import Kit, V, cos, mix, pi, sin, unit
from handheld import disc, save as save_painted, turn
from snacks import save
import numpy as np

# ---------------------------------------------------------------- two round cakes in a paper bag
def snack_pack():
    K = Kit(); BAG, CAKE, INSIDE, RED, CREAM = 'd8c09a', '5a8a3a', 'a98d62', 'c4382e', 'f2e6cc'; t = .1; O = V(0, -.27, .05)
    P = lambda x, y, z: O + V(x * cos(t) - y * sin(t), x * sin(t) + y * cos(t), z)                                         # the bag hangs a little askew, as it did
    X = [-.04, -.02, 0, .02, .04]; top = {1: .032, -1: .046}                                                                 # the front is shorter, so the cakes show
    z = lambda x, h: .0165 + .0075 * (1 - (x / .04) ** 2) * (1 - .5 * abs(h * 2 - 1))
    for s in (1, -1):
        H = top[s]; Y = [-.05, mix(-.05, H, .5), H - .006]
        g = [[P(x, y, s * z(x, i / 2)) for x in X] for i, y in enumerate(Y)]
        for key, d in ((BAG, 1), (INSIDE, -1)):
            for i in range(len(Y) - 1):
                if d < 0 and (i == 0 or s > 0): continue                                                                # nobody sees that deep
                for a in range(4): K.face(('body', key), [g[i][a], g[i][a + 1], g[i + 1][a + 1], g[i + 1][a]], (0, 0, s * d), 40)
            for a in range(8):                                                                                               # pinked edge
                x0, x1 = -.04 + a * .01, -.03 + a * .01; q = lambda x: mix(g[2][min(3, int((x + .04) / .02))], g[2][min(3, int((x + .04) / .02)) + 1], (x + .04) / .02 - min(3, int((x + .04) / .02)))
                K.face(('body', key), [q(x0), q(x1), (q(x0) + q(x1)) / 2 + P(0, .006, 0) - P(0, 0, 0)], (0, 0, s * d), 40)
    zz = .0165; lo, m = -.05, -.01
    for s in (1, -1):                                                                                                      # sides folded inwards
        for key, d in ((BAG, 1), (INSIDE, -1)):
            for e in (1, -1):
                fold = [P(s * .04, lo, 0), P(s * .033, m, 0), P(s * .031, .036, 0)]; edge = [P(s * .04, lo, e * z(.04, 0)), P(s * .04, mix(-.05, top[e], .5), e * z(.04, .5)), P(s * .04, top[e] - .006, e * z(.04, 1))]
                for i in range(2): K.face(('body', key), [fold[i], fold[i + 1], edge[i + 1], edge[i]], (s * d, 0, 0), 20)
    K.face(('body', BAG), [P(-.04, lo, z(.04, 0)), P(0, lo, z(0, 0)), P(.04, lo, z(.04, 0)), P(.04, lo, -z(.04, 0)), P(0, lo, -z(0, 0)), P(-.04, lo, -z(.04, 0))], (0, -1, 0), 20)
    # wheel cakes: a rim, a sunken face, the seam round the middle
    for cx, cy, cz, tilt, r in ((-.0085, .041, .0065, .1, .0285), (.0075, .0465, -.0085, -.14, .0285)):
        n = 10; ax = unit((tilt, .12, 1)); u = unit(np.cross((0, 1, 0), ax)); w = np.cross(ax, u); c = P(cx, cy, cz)
        prof = [(.64, .0045), (.76, .0074), (.94, .0064), (1, 0), (.9, -.007)]
        R = [[c + (u * cos(a) + w * sin(a)) * r * k + ax * h for a in [2 * pi * i / n for i in range(n)]] for k, h in prof]
        for A, B, (k, h), (l, g) in zip(R, R[1:], prof, prof[1:]):
            for i in range(n):
                a, b = A[i], A[(i + 1) % n]; q = [a, b, B[(i + 1) % n], B[i]]; mid = sum(q) / 4
                if (mid - O)[1] < .014: continue                                                                               # down in the bag
                K.face(('tint', CAKE), q, unit(mid - c - ax * ((mid - c) @ ax)) * (g - h) * -1 + ax * (l - k) * r, 50)
        for i, o in ((0, ax), (-1, -ax)): K.face(('tint', CAKE), R[i], o, 20)
    row = lambda x, i: float(np.interp(x, X, [z(v, i / 2) for v in X])); s = lambda a, r, h: (lambda x, y: P(x, y, np.interp(y, [-.05, -.009, .026], [row(x, 0), row(x, 1), row(x, 2)]) + h))(r * sin(a), -.014 + r * cos(a)); ring = [2 * pi * i / 10 for i in range(10)]                       # red shop stamp
    for i in range(10):
        a, b = ring[i], ring[(i + 1) % 10] + (2 * pi if i == 9 else 0); K.face(('body', RED), [s(a, .0165, .0007), s(b, .0165, .0007), s(b, .0135, .0007), s(a, .0135, .0007)], (0, 0, 1), 60)
    for i in range(6): a = 2 * pi * i / 6; K.face(('body', RED), [s(a, .002, .0009), s(a - .3, .0085, .0009), s(a, .0108, .0009), s(a + .3, .0085, .0009)], (0, 0, 1), 60)
    return K

# ---------------------------------------------------------------- grilled sausage on a stick
def snack_sausage():
    K = Kit(); STICK, MEAT, CHAR, FLESH, SHINE = 'c8a46a', '9a3020', '3c140c', 'dc9466', 'ffe6d2'; n = 12; y0, y1 = -.237, -.066
    prof = [(0, 0), (.0105, .0035), (.0175, .012), (.0208, .03), (.0202, .085), (.0208, .141), (.0178, .159), (.0108, .1675), (0, .171)]
    mid = lambda y: V(.0014 * cos((y - y0) / (y1 - y0) * 2 * pi), y, .051)                                                      # a slight bend
    def at(a, y, off=0): k = 2 * pi / n; r = np.interp(y - y0, [p[1] for p in prof], [p[0] for p in prof]) * cos(k / 2) / cos(a % k - k / 2) + off; return mid(y) + V(r * sin(a), 0, r * cos(a))
    K.sheet(('tint', MEAT), [[at(2 * pi * (k % n) / n, y0 + h) for k in range(n + 1)] for _, h in prof], [mid(y0 + h) for _, h in prof], 70)
    K.tube(('body', STICK), [(0, -.37, .05), (0, -.23, .051)], [.0046, .0052], 6, 40, up=(0, 0, 1)); K.tube(('body', STICK), [mid(-.07), (0, -.0555, .051)], [.0036, .0004], 5, 40)
    E = 2 * pi / n
    def slash(a0, y, T, w, col, off, rise):                                                                           # a lens wrapped round the sausage
        T = [-t for t in T[::-1]] + [0] + T; c = [(a0 + t * E, y + rise * t, w * (1 - (t / T[-1]) ** 2) ** .7) for t in T]      # bends only where the sausage does
        for (a, h, p), (b, k, q) in zip(c, c[1:]):
            Q = [at(a, h - p, off)] + ([at(a, h + p, off)] if p > 1e-6 else []) + [at(b, k + q, off)] + ([at(b, k - q, off)] if q > 1e-6 else []); K.face(('body', col), Q, at((a + b) / 2, y, 0) - mid(y), 70)
    for a, y in ((0, -.108), (0, -.147), (0, -.186), (pi, -.128), (pi, -.168)):
        slash(a, y, [1, 2], .0074, CHAR, .0005, .006); slash(a, y, [1, 1.7], .0044, FLESH, .0009, .006)
    for s in (pi / 2, -pi / 2):                                                                                          # grill marks on the sides
        for y in (-.1, -.128, -.156, -.184): slash(s, y, [.9], .003, CHAR, .0005, -.004)
    for a, y in ((.785, -.087), (.785, -.196), (.785 + pi, -.087)): K.face(('body', SHINE), [at(a - .16, y - .005, .0006), at(a + .1, y - .0085, .0006), at(a + .16, y + .004, .0006), at(a - .08, y + .0085, .0006)], at(a, y) - mid(y), 60)
    return K

# ---------------------------------------------------------------- tea picker's basket, worn on the back
def tea_basket():
    K = Kit(); LIGHT, DARK, RIM, LEAF, YOUNG, DEEP, STRAP = 'b08a50', '9c7842', '8a6a3a', '4f7a3a', '86a94e', '35582a', '6e4a2c'; c = V(0, 0, -.133); n = 12; B = lambda col: ('body', col)
    prof = [(.108, 0), (.119, .07), (.131, .14), (.142, .21), (.152, .28), (.16, .35)]; pt = lambda r, y, k: c + V(r * sin(2 * pi * k / n), y, r * cos(2 * pi * k / n))
    for i, ((r, y), (q, h)) in enumerate(zip(prof, prof[1:])):                                                             # broad bamboo strips, over and under
        for k in range(n): d = pt(1, 0, k + .5) - c; K.face(B(DARK if (i + k) % 2 else LIGHT), [pt(r, y, k), pt(r, y, k + 1), pt(q, h, k + 1), pt(q, h, k)], d, 60)
    disc(K, DARK, tuple(c), .108, n, (0, -1, 0)); turn(K, RIM, [(.16, .35), (.17, .358), (.17, .392), (.156, .4), (.146, .375)], tuple(c), n, crease=40)
    for j in range(2):                                                                                                     # heap of leaves
        R = [(.16, .372), (.095, .428), (0, .452)][j:j + 2]
        for k in range(8): a = lambda k, r: c + V(r[0] * sin(2 * pi * k / 8), r[1], r[0] * cos(2 * pi * k / 8)); K.face(B(DEEP), [a(k, R[0]), a(k + 1, R[0]), a(k + 1, R[1])] + ([a(k, R[1])] if R[1][0] else []), a(k + .5, R[0]) - c + V(0, .2, 0), 60)
    def leaf(p, d, L, w, col):
        d = unit(d); s = unit(np.cross((0, 1, 0), d)); m = p + d * L * .5; up = np.cross(d, s)
        for e in (1, -1): K.face(B(col), [p, m + s * w * e + up * w * .5, p + d * L, m], up + s * -e * .3, 10)
    for i in range(26):                                                                                                    # top ones stand up, the others lie on the heap and hang to the rim
        a = i * 2.4; r = .128 * ((i + .3) / 26) ** .55; y = np.interp(r, [0, .095, .16], [.452, .428, .372]); o = V(sin(a), 0, cos(a)); q = a + .7 * sin(i * 5)
        leaf(c + o * (r - .012) + V(0, y + .01, 0), V(sin(q), .8 if i < 4 else .22 - r, cos(q)), .066, .018, (YOUNG, LEAF, LEAF, '6a9442')[i % 4])
    for s in (1, -1):                                                                                                      # cloth straps: rim, over the shoulder, down the chest, under the arm, foot of the basket
        path = [(.085, .372, .008), (.108, .425, .055), (.122, .432, .135), (.133, .395, .225), (.14, .27, .287), (.145, .13, .286), (.148, .06, .21), (.13, .035, .08), (.075, .04, -.032)]; path = [V(x * s, y, z) for x, y, z in path]; w = .015
        side = [V(w, 0, 0)] * 6 + [V(w * .6, w * .7, 0), V(0, w, 0), V(0, w, 0)]
        for (p, a), (q, b) in zip(zip(path, side), list(zip(path, side))[1:]):
            nn = np.cross(q - p, a + b)
            for e in (1, -1): K.face(B(STRAP), [p - a, p + a, q + b, q - b], nn * e, 50)
    return K

# ---------------------------------------------------------------- oil-paper umbrella
def umbrella():
    K = Kit(); RED, DEEP, UNDER, WOOD, BAMBOO, CREAM, GOLD = 'c23a2a', '8e2418', 'c8402e', '5a3a22', 'b98d52', 'f2e4c4', 'd9a033'; n = 10; B = lambda c: ('body', c)
    H = lambda r: float(np.interp(r, [0, .2, .4, .56], [1.0, .948, .879, .805]))                                        # paper sags out a little
    def on(a, r, off=0): k = 2 * pi / n; b = (a % k) - k / 2; q = r * cos(b) / cos(k / 2); return V(r * sin(a), H(q) + off, r * cos(a))        # each panel between two ribs is flat
    A = lambda k: 2 * pi * k / n
    for k in range(n):
        for col, r, q in ((RED, 0, .2), (RED, .2, .4), (RED, .4, .49), (CREAM, .49, .503), (DEEP, .503, .53)):
            K.face(B(col), ([on(A(k), r), on(A(k + 1), r)] if r else [V(0, 1.0, 0)]) + [on(A(k + 1), q), on(A(k), q)], (0, 1, 0), 9)
        m = on(A(k + .5), .53 * cos(pi / n)) ; e0, e1 = on(A(k), .56), on(A(k + 1), .56); em = (e0 + e1) / 2 * V(.968, 1, .968) + V(0, .008, 0); a, b = on(A(k), .53), on(A(k + 1), .53)     # hem curves in between the ribs
        K.face(B(DEEP), [a, e0, em], (0, 1, 0), 9); K.face(B(DEEP), [a, em, b], (0, 1, 0), 9); K.face(B(DEEP), [b, em, e1], (0, 1, 0), 9)
        d = V(0, -.004, 0); tip = V(0, .985, 0); K.face(B(UNDER), [tip, a + d, b + d], (0, -1, 0), 9); K.face(B(UNDER), [a + d, e0, em, b + d], (0, -1, 0), 9); K.face(B(UNDER), [b + d, em, e1], (0, -1, 0), 9)
        o = V(sin(A(k)), 0, cos(A(k))); s = V(o[2], 0, -o[0])                                                               # ribs, and stretchers from the runner
        def bar(p, q, w, h, col):
            low = V(0, -h, 0); [K.face(B(col), [p + s * w * e, q + s * w * e, q + low, p + low], s * e + V(0, -.5, 0), 20) for e in (1, -1)]
        bar(o * .02 + V(0, .962, 0), o * .553 + V(0, .806, 0), .0055, .012, BAMBOO); bar(o * .016 + V(0, .772, 0), o * .3 + V(0, .876, 0), .0042, .009, BAMBOO)
    turn(K, WOOD, [(.011, .0), (.0155, .012), (.0155, .13), (.011, .15), (.0105, .985)], (0, 0, 0), 6, crease=50); disc(K, WOOD, (0, 0, 0), .011, 6, (0, -1, 0))
    turn(K, WOOD, [(.0105, .752), (.026, .758), (.026, .782), (.0105, .788)], (0, 0, 0), 8, crease=40); turn(K, WOOD, [(.0105, .935), (.026, .94), (.026, .97)], (0, 0, 0), 8, crease=40)
    turn(K, WOOD, [(.056, .984), (.034, 1.012), (.02, 1.022), (.021, 1.044), (.0, 1.06)], (0, 0, 0), 10, crease=50)            # cap that ties the paper
    for k, r, R, t in ((0, .33, .075, .2), (2, .37, .062, 1), (4, .32, .078, .6), (6, .36, .064, .1), (8, .335, .072, 1.3)):       # painted plum blossom, one on every other panel
        a = A(k + .5); c = V(sin(a), 0, cos(a)) * r; u = V(cos(a), 0, -sin(a)); v = V(sin(a), 0, cos(a)); q = lambda b, l, off: (lambda p: on(np.arctan2(p[0], p[2]), np.hypot(p[0], p[2]), off))(c + (u * cos(b) + v * sin(b)) * R * l)
        for i in range(5): b = t + 2 * pi * i / 5; K.face(B(CREAM), [q(b, .12, .003), q(b - .5, .66, .003), q(b - .27, .98, .003), q(b + .27, .98, .003), q(b + .5, .66, .003)], (0, 1, 0), 30)
        K.face(B(GOLD), [q(t + pi / 5 + 2 * pi * i / 5, .27, .0045) for i in range(5)], (0, 1, 0), 30)
        for e in (-1, 1): h = q(0, 0, 0); K.face(B(DEEP), [q(pi / 2 + e * .75, .9, .0022), q(pi / 2 + e * .95, 1.32, .0022), q(pi / 2 + e * .72, 1.62, .0022), q(pi / 2 + e * .55, 1.25, .0022)], (0, 1, 0), 30)
    return K

if __name__ == '__main__':
    A = dict(snack_pack=snack_pack, snack_sausage=snack_sausage, tea_basket=tea_basket, umbrella=umbrella)
    for n in sys.argv[1:] or A: (save if n.startswith('snack') else save_painted)(A[n](), n)
