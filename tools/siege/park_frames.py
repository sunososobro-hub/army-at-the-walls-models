"""Ballpark, ordinary quality (#197): scoreboard frame, light tower, batter's eye; low-poly, no textures. python3 tools/siege/park_frames.py [name ...]
cloudball gives each part one material of its own (painted steel, glowing lamp, dark green), so everything here is shape and normals. What the game does with them:
  tower: `mast` stands unturned, `lamp` is turned to face the field and every bit of it glows, so only things round enough to fit any turn go on the mast head;
  scoreboard: the score is a 26 x 10 m plane .35 m in front of `housing`, so from the field only the rim shows; the back is seen in the opening flight;
  batterseye: must stay dark and quiet seen from home plate; the steel is all behind it."""
import sys
import numpy as np
from ballpark import Kit, V, pi, unit, write
TILE = 4                                        # metres of steel per repeat of the game's paint texture

class Steel(Kit):
    def bar(self, a, b, w, d=None, side=(0, 0, 1), ends=True):
        """square bar from a to b, w wide and d deep (depth runs along `side`)"""
        a, b = V(*a), V(*b); t = unit(b - a); s = np.asarray(side, float); s = unit(s - t * (s @ t)); u = np.cross(t, s); d = d or w
        c = [u * w / 2 * i + s * d / 2 * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for k in range(4): q = (k + 1) % 4; self.face([a + c[k], a + c[q], b + c[q], b + c[k]], c[k] + c[q])
        if ends: self.face([a + q for q in c], -t); self.face([b + q for q in c], t)
    def slab(self, lo, hi, skip=''):
        """box between two corners; skip: faces nobody sees, as 'x' (low side) or 'X' (high side)"""
        lo, hi = V(*lo), V(*hi)
        for k in range(3):
            for s, n in ((0, 'xyz'[k]), (1, 'XYZ'[k])):
                if n in skip: continue
                i, j = [q for q in range(3) if q != k]; P = []
                for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)): p = lo.copy(); p[k] = (lo, hi)[s][k]; p[i] = (lo, hi)[a][i]; p[j] = (lo, hi)[b][j]; P.append(p)
                self.face(P, np.eye(3)[k] * (2 * s - 1))
    def turn(self, prof, n, flat=()):
        """(radius, height) turned round y, smooth round the axis; bands named in `flat` have level normals"""
        at = lambda r, y, i: V(r * np.sin(2 * pi * i / n), y, r * np.cos(2 * pi * i / n))
        for (r, y), (R, Y) in zip(prof, prof[1:]):
            t = unit(V(Y - y, r - R, 0))
            for i in range(n):
                N = [V(t[0] * np.sin(2 * pi * q / n), t[1], t[0] * np.cos(2 * pi * q / n)) for q in (i, i + 1)]; o = N[0] + N[1]
                P = [at(r, y, i), at(r, y, i + 1), at(R, Y, i + 1), at(R, Y, i)]; M = [N[0], N[1], N[1], N[0]]
                if r < 1e-6: P, M = P[1:], M[1:]
                elif R < 1e-6: P, M = P[:3], M[:3]
                self.face(P, o, None, M)
    def part(self):
        P, N, _, F = self.arrays(); a = abs(N); k = a.argmax(1); UV = np.where((k == 0)[:, None], P[:, [2, 1]], np.where((k == 1)[:, None], P[:, [0, 2]], P[:, [0, 1]])) / TILE
        return P, N, None, UV, F

# ---------------------------------------------------------------- light tower
def tower():
    M, L = Steel(), Steel(); H = 23; top = 20.1; rad = lambda y: .56 - .20 * (y + H) / (top + H)
    prof = [(.80, -H), (.80, -H + .18), (.60, -H + .5)]                                    # footing plate, then four tubes joined by flanges
    for y in (-9, 5.5): r = rad(y); prof += [(r, y - .16), (r + .13, y - .14), (r + .13, y + .14), (rad(y + .2), y + .16)]
    prof += [(rad(top), top), (.80, top + .55), (.80, top + .67), (.20, top + .68), (.17, H)]; M.turn(prof + [(0, H)], 8)     # service ring under the lamps, thin spine between them
    P = [V(.76 * np.sin(2 * pi * i / 8), top + 1.62, .76 * np.cos(2 * pi * i / 8)) for i in range(9)]
    for a, b in zip(P, P[1:]): M.bar(a, b, .08, side=(0, 1, 0), ends=False)
    for i in range(0, 8, 2): a = 2 * pi * i / 8; M.bar((.76 * np.sin(a), top + .6, .76 * np.cos(a)), (.76 * np.sin(a), top + 1.6, .76 * np.cos(a)), .06, ends=False)
    ys = [-20.6, -9, 5.5, top + .3]                                              # ladder up the back
    for x in (-.2, .2):
        for a, b in zip(ys, ys[1:]): M.bar((x, a, -rad(a) - .16), (x, b, -rad(b) - .16), .06, ends=False)
    for y in np.arange(-19, top, 4.8): M.bar((-.2, y, -rad(y) - .16), (.2, y, -rad(y) - .16), .1, .06, ends=False); M.bar((0, y, -rad(y) + .02), (0, y, -rad(y) - .16), .1, side=(0, 1, 0), ends=False)
    r, n = .43, 8; ring = lambda c, q, z: [V(c[0] + q * np.sin(2 * pi * (i + .5) / n), c[1] + q * np.cos(2 * pi * (i + .5) / n), z) for i in range(n)]
    for x in (-4.07, -3.09, -2.11, -1.13, 1.13, 2.11, 3.09, 4.07):                       # 32 floodlights with sky between them
        for y in (-1.57, -.523, .523, 1.57):
            A = ring((x, y), r, .3); L.face(A, (0, 0, 1))
            for i in range(n): j = (i + 1) % n; L.face([A[i], A[j], V(x, y, -.2)], A[i] + A[j] - 2 * V(x, y, .4))
    for y in (-1.57, -.523, .523, 1.57): L.bar((-4.5, y, -.2), (4.5, y, -.2), .09, .08)
    for x in (-3.58, -1.62, 1.62, 3.58): L.bar((x, -2, -.26), (x, 2, -.26), .09, .08)
    return {'mast': M.part(), 'lamp': L.part()}

# ---------------------------------------------------------------- scoreboard
def scoreboard():
    H, G = Steel(), Steel(); X, Y = 13.5, 5.5; rect = lambda i, z: [V(-X + i, -Y + i, z), V(X - i, -Y + i, z), V(X - i, Y - i, z), V(-X + i, Y - i, z)]
    loops = [rect(0, -.12), rect(0, .18), rect(.12, .30), rect(.40, .30), rect(.52, .16)]            # the rim: rounded outside, stepping down to the screen
    for a, b in zip(loops, loops[1:]):
        for i, o in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
            j = (i + 1) % 4; e = V(*o, 0); H.face([a[i], a[j], b[j], b[i]], (e if a is loops[0] or a is loops[1] else -e * .5) + V(0, 0, .5 if a is not loops[0] else 0))
    H.face(loops[-1], (0, 0, 1)); H.face(rect(0, -.12), (0, 0, -1))
    for x in (-13.38, -10.3, -7.2, -4.1, -1.03, 1.03, 4.1, 7.2, 10.3, 13.38): H.slab((x - .11, -Y, -.30), (x + .11, Y, -.12), 'Z')       # back: posts, rails and braces
    for y in (-5.38, -1.9, 1.9, 5.38): H.slab((-X, y - .1, -.26), (X, y + .1, -.12), 'xXZ')
    for a, b in ((-13.2, -10.4), (-7.1, -4.2), (4.2, 7.1), (10.4, 13.2)):
        H.bar((a, -1.8, -.2), (b, 1.8, -.2), .12, .08, ends=False); H.bar((a, 1.8, -.2), (b, -1.8, -.2), .12, .08, ends=False)
    for x in (-8.75, -5.65, 5.65, 8.75):                                                 # cooling louvres
        for k in range(5): y = 2.35 + k * .55; H.face([V(x - 1.1, y, -.13), V(x + 1.1, y, -.13), V(x + 1.1, y + .42, -.28), V(x - 1.1, y + .42, -.28)], (0, -.3, -1)); H.face([V(x - 1.1, y + .42, -.28), V(x + 1.1, y + .42, -.28), V(x + 1.1, y + .42, -.13), V(x - 1.1, y + .42, -.13)], (0, 1, 0))
    H.slab((-.5, -5.2, -.22), (.5, -2.6, -.12), 'Z')                                     # service door
    for s in (-1, 1):                                                                    # leg: two columns laced together
        for t in (-1, 1): G.bar((s * .84, -6.3, t * .36), (s * .84, 6.4, t * .36), .22, ends=False)
    lv = np.linspace(-6.2, 6.1, 6)
    for a, b in zip(lv, lv[1:]):
        for z in (-.36, .36): G.bar((-.84, a, z), (.84, b, z), .12, .08, ends=False); G.bar((.84, a, z), (-.84, b, z), .12, .08, ends=False); G.bar((-.84, b, z), (.84, b, z), .14, .1, ends=False)
        for x in (-.84, .84): G.bar((x, a, -.36), (x, b, .36), .1, .08, side=(1, 0, 0), ends=False)
    G.slab((-1, -6.5, -.5), (1, -6.25, .5), 'y'); G.slab((-1, 6.3, -.5), (1, 6.5, .5))
    return {'housing': H.part(), 'leg': G.part()}

# ---------------------------------------------------------------- batter's eye
def batterseye():
    K = Steel(); X, T, B, Z0, Z1 = 16.0, 9.75, -9.75, -122.2, -121.59; n = 16; xs = np.linspace(-X, X, n + 1); z = lambda x: Z0 + (Z1 - Z0) * (x / X) ** 2; back = -122.6
    nrm = lambda x, k=0: unit(V(-2 * (Z1 - Z0) * x / X ** 2 + k, 0, 1))
    for a, b in zip(xs, xs[1:]):                                                         # sheets: each bends a little, so each takes the light its own way
        m = (a + b) / 2; P = lambda x, y, d=0: V(x, y, z(x) - d)
        K.face([P(a, B), P(m, B, .05), P(m, T, .05), P(a, T)], (0, 0, 1), None, [nrm(a, .10), nrm(m), nrm(m), nrm(a, .10)]); K.face([P(m, B, .05), P(b, B), P(b, T), P(m, T, .05)], (0, 0, 1), None, [nrm(m), nrm(b, -.10), nrm(b, -.10), nrm(m)])
        K.face([P(a, B, .06), P(b, B, .06), P(b, T, .06), P(a, T, .06)], (0, 0, -1))
    for a, b in zip(xs[::2], xs[2::2]):                                                  # coping and foot rail, following the bend
        for y0, y1 in ((T - .35, T), (B, B + .35)):
            Q = lambda x, y, d: V(x, y, z(x) + d); f = .04
            K.face([Q(a, y0, f), Q(b, y0, f), Q(b, y1, f), Q(a, y1, f)], (0, 0, 1))
        K.face([Q(a, T, f), Q(b, T, f), V(b, T, back), V(a, T, back)], (0, 1, 0)); K.face([V(a, T, back), V(b, T, back), V(b, T - .5, back), V(a, T - .5, back)], (0, 0, -1))
    for x in xs[::2]: s = np.sign(x) * .12 * (abs(x) == X); K.slab((x - s - .12, B, back), (x - s + .12, T if s else T - .5, z(abs(x)) + (.04 if s else -.02)), 'yY')
    for y in (-6.2, -2.2, 1.8, 5.8): K.slab((-X, y - .1, back + .08), (X, y + .1, back + .26), 'xXZ')
    for i in range(0, 8, 2):
        a, b = xs[2 * i] + .1, xs[2 * i + 2] - .1
        for u, v in ((-6.2, -2.2), (-2.2, 1.8), (1.8, 5.8)): K.bar((a, u, back + .1), (b, v, back + .1), .12, .08, ends=False); K.bar((a, v, back + .1), (b, u, back + .1), .12, .08, ends=False)
    return {'screen': K.part()}

MAKE = {'scoreboard': scoreboard, 'tower': tower, 'batterseye': batterseye}
if __name__ == '__main__':
    for k in sys.argv[1:] or MAKE: write(k, MAKE[k]())
