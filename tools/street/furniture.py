"""Street furniture, second round (#307): advertising pillar, park bench, bus stop, hydrant, ring sculpture. Low-poly, vertex colours, no text and no brand.
  python3 tools/street/furniture.py [name ...]        needs numpy; writes the files and their lines in index.json (build.py takes these shapes too)
Same frame as build.py: metres, ground at y = 0, front +z, one mesh, one primitive, one material `paint`."""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
from build import CONCRETE, STEEL, DARK, WHITE, YELLOW, RED, GREEN, WOOD, lin
V = lambda *a: np.array(a, float)
sin, cos, pi = math.sin, math.cos, math.pi
unit = lambda v: v / np.linalg.norm(v)

class Kit(build.Mesh):
    """polygons with a crease angle: edges flatter than it are shaded smooth, so neighbours share corners and the file stays small"""
    def __init__(s): s.T = []; s.shade = lambda p, n: 1.
    def face(s, pts, col, crease=30, out=None):
        pts = [np.asarray(p, float) for p in pts]
        if out is not None and np.cross(pts[1] - pts[0], pts[2] - pts[0]) @ np.asarray(out, float) < 0: pts = pts[::-1]
        for i in range(1, len(pts) - 1):
            f = np.cross(pts[i] - pts[0], pts[i + 1] - pts[0])
            if np.linalg.norm(f) > 1e-8: s.T.append(((pts[0], pts[i], pts[i + 1]), f, lin(col), crease))
    def lathe(s, prof, n, col, o=(0, 0, 0), axis=(0, 1, 0), crease=40, turn=0., cap=True):
        """[(radius, height, colour of the band that starts here)]; a band without a colour takes `col`"""
        o, d = V(*o), unit(V(*axis)); u = unit(np.cross(d, V(0, 0, 1) if abs(d[2]) < .9 else V(1, 0, 0))); v = np.cross(d, u)
        P = [[o + d * q[1] + q[0] * (cos(2 * pi * k / n + turn) * u + sin(2 * pi * k / n + turn) * v) for k in range(n)] for q in prof]
        for i in range(len(prof) - 1):
            c = prof[i][2] if len(prof[i]) > 2 else col
            for k in range(n): j = (k + 1) % n; s.face([P[i][k], P[i][j], P[i + 1][j]], c, crease); s.face([P[i][k], P[i + 1][j], P[i + 1][k]], c, crease)
        if cap and prof[-1][0] > 1e-6: s.face(P[-1], prof[-1][2] if len(prof[-1]) > 2 else col, 20)
    def bar(s, path, w, h, col, side=(1, 0, 0), caps=(1, 1), skip=(), crease=40):
        """flat bar along a path: w wide along `side`, h thick; skip: faces nobody sees (0 under, 1 +side, 2 top, 3 -side)"""
        P = [V(*p) for p in path]; e = unit(V(*side)); R = []
        for i, p in enumerate(P):
            d0, d1 = unit(P[i] - P[i - 1]) if i else None, unit(P[i + 1] - P[i]) if i < len(P) - 1 else None
            d = unit((d0 if d1 is None else d1 if d0 is None else d0 + d1)); t = unit(np.cross(d, e)); k = 1 / max(.5, abs(t @ unit(np.cross(d1 if d1 is not None else d0, e))))
            R.append([p + e * a * w / 2 + t * b * h / 2 * k for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for i in range(len(P) - 1):
            m = (sum(R[i]) + sum(R[i + 1])) / 8
            for j in range(4):
                if j in skip: continue
                q = [R[i][j], R[i][(j + 1) % 4], R[i + 1][(j + 1) % 4], R[i + 1][j]]; s.face(q, col, crease, sum(q) / 4 - m)
        for c, r, o in ((caps[0], R[0], P[0] - P[1]), (caps[1], R[-1], P[-1] - P[-2])):
            if c: s.face(r, col, 20, o)
    def block(s, x0, y0, z0, x1, y1, z1, col, skip=''):
        """axis box; skip: sides nobody sees, from x X y Y z Z (capital = the + side)"""
        for ax, lo, hi in ((0, 'x', 'X'), (1, 'y', 'Y'), (2, 'z', 'Z')):
            a, b = V(x0, y0, z0), V(x1, y1, z1); u, v = [i for i in range(3) if i != ax]
            for name, at, sg in ((lo, a, -1), (hi, b, 1)):
                if name in skip: continue
                q = []
                for f, g in ((0, 0), (1, 0), (1, 1), (0, 1)): p = at.copy(); p[u] = (a, b)[f][u]; p[v] = (a, b)[g][v]; q.append(p)
                n = np.zeros(3); n[ax] = sg; s.face(q, col, 20, n)
    def flat(s, pts, z, col, back=False): s.face([(x, y, z) for x, y in pts], col, 20, (0, 0, -1 if back else 1))
    def torus(s, c, R, r, turn, col, n, k):
        """upright ring; its plane is turned about the vertical axis"""
        c, e, y = V(*c), V(cos(turn), 0, sin(turn)), V(0, 1, 0); w = np.cross(e, y)
        def at(i, j): a, b = 2 * pi * (i % n) / n - pi / 2, 2 * pi * (j % k) / k; d = e * cos(a) + y * sin(a); return c + d * (R + r * cos(b)) + w * r * sin(b)
        for i in range(n):
            a = 2 * pi * (i + .5) / n - pi / 2; m = c + (e * cos(a) + y * sin(a)) * R
            for j in range(k):
                q = [at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)]; s.face(q, col, 80, sum(q) / 4 - m)
    def save(s, kind, name):
        near = {}; key = lambda p: tuple(np.round(p * 1e4).astype(int)); U = [unit(f) for _, f, _, _ in s.T]; s.p, s.n, s.c = [], [], []
        for i, (P, *_) in enumerate(s.T):
            for p in P: near.setdefault(key(p), []).append(i)
        for i, (P, f, c, crease) in enumerate(s.T):
            lim = cos(math.radians(crease)) - 1e-6
            for p in P: n = unit(sum(s.T[j][1] for j in set(near[key(p)]) if U[i] @ U[j] >= lim)); s.p.append(p); s.n.append(n); s.c.append([v * s.shade(p, n) for v in c])
        return super().save(kind, name)

ring2 = lambda x, y, r, n, t=0.: [(x + r * cos(2 * pi * k / n + t), y + r * sin(2 * pi * k / n + t)) for k in range(n)]
ramp = lambda x, a, b: min(1., max(0., (x - a) / (b - a)))

def hydrant():
    m = Kit(); n = 10; DEEP = '#a02c20'
    m.lathe([(.19, -.1), (.19, .03), (.128, .055), (.114, .1), (.112, .55), (.152, .57), (.152, .6, DEEP), (.152, .612), (.15, .642), (.118, .7), (.046, .766)], n, RED, turn=pi / n, crease=46)
    m.lathe([(.046, .764), (.034, .8), (.027, .86)], 5, RED, crease=75)                                                           # operating nut, five-sided as on real ones
    for d, y, r, l, k in (((1, 0, 0), .47, .058, .2, 6), ((-1, 0, 0), .47, .058, .2, 6), ((0, 0, 1), .4, .075, .2, 8)):            # outlets: red collar, white cap, square nut
        o = V(0, y, 0); a = l - .026
        m.lathe([(r + .014, .09), (r + .012, .125)], k, RED, o, d, turn=pi / k, crease=62); m.lathe([(r, .125), (r, a - .014), (r - .018, a)], k, WHITE, o, d, turn=pi / k, crease=62); m.lathe([(.024, a), (.02, l)], 4, STEEL, o, d, turn=pi / 4, crease=20)
    for k in range(4):                                                                                                          # bolts on the foot
        a = 2 * pi * (k + .5) / 4; m.lathe([(.017, .04), (.015, .068)], 4, STEEL, (.153 * sin(a), 0, .153 * cos(a)), turn=a, crease=20)
    m.shade = lambda p, n: (.72 + .28 * ramp(p[1], -.02, .16)) * (.8 if n[1] < -.5 else 1); return m

def bench_park():
    m = Kit(); IRON = '#34383c'; W2 = '#8d5f38'
    for x in (-.6, .6):
        m.bar([(x, .004, .225), (x, .2, .175), (x, .4, .215), (x, .6, .2), (x, .66, .1), (x, .645, -.27)], .05, .035, IRON, caps=(0, 0), crease=50)     # front leg that bends over into the arm rest
        m.bar([(x, .006, -.28), (x, .22, -.2), (x, .42, -.215), (x, .925, -.345)], .05, .038, IRON, caps=(0, 1), crease=50)
        m.bar([(x, .4, .2), (x, .385, -.2)], .045, .04, IRON, caps=(0, 0))
    seat = [(.2, .432, -.12), (.1, .418, .03), (-.005, .416, .04), (-.105, .424, .1)]                                            # z, y, slope: the seat dips in the middle
    for i, (z, y, t) in enumerate(seat): d = V(0, sin(-t), cos(t)) ; plank(m, V(0, y + .012, z), d, .088, .032, WOOD if i % 2 else W2)
    for i, (h, t) in enumerate(((.12, .22), (.25, .25), (.38, .27), (.47, .3))[:4]):
        z = -.2 - h * .257; plank(m, V(0, .42 + h, z + .035), V(0, cos(t), -sin(t)), (.1, .1, .1, .06)[i], .03, W2 if i % 2 else WOOD)
    m.shade = lambda p, n: .82 + .18 * ramp(p[1], 0, .3) if abs(n[1]) < .5 or n[1] > 0 else .7
    return m

def plank(m, c, d, w, t, col):
    """1.6 m plank centred on c, w wide along d"""
    m.bar([c - V(.8, 0, 0), c + V(.8, 0, 0)], w, t, col, side=d)

def bus_stop():
    m = Kit(); FRAME, CREAM, GLASS, BLUE, LEAF = '#6f787d', '#f2efe6', '#a9c6cc', '#2a6fa8', '#276a4d'
    for x in (-1.4, 1.4):
        m.block(x - .05, 0, -.55, x + .05, 2.62, -.45, STEEL, 'yY'); m.block(x - .1, 0, -.6, x + .1, .03, -.4, FRAME, 'y')
        m.bar([(x, 2.28, -.46), (x, 2.45, -.1), (x, 2.5, .72)], .07, .07, STEEL, caps=(0, 0), skip=(2,))
    Z = [-.6, -.3, .15, .6, .86]; top = [2.585, 2.635, 2.655, 2.625, 2.58]; X = 1.65                                            # low vaulted roof, cream edge all round
    for i in range(4): m.face([(-X, top[i], Z[i]), (X, top[i], Z[i]), (X, top[i + 1], Z[i + 1]), (-X, top[i + 1], Z[i + 1])], GREEN, 40, (0, 1, 0))
    m.face([(-X, 2.5, -.6), (X, 2.5, -.6), (X, 2.5, .86), (-X, 2.5, .86)], CREAM, 20, (0, -1, 0))
    for s in (-1, 1): m.face([(s * X, 2.5, .86), (s * X, 2.5, -.6), *[(s * X, y, z) for y, z in zip(top, Z)]], LEAF, 20, (s, 0, 0))
    m.face([(-X, 2.5, -.6), (X, 2.5, -.6), (X, top[0], -.6), (-X, top[0], -.6)], LEAF, 20, (0, 0, -1))
    m.block(-X, 2.4, .86, X, 2.6, .9, CREAM); m.flat([(-X, 2.43), (X, 2.43), (X, 2.47), (-X, 2.47)], .906, GREEN)
    for x in (-1.1, -.55, 0, .55, 1.1):                                                                                          # standing seams
        for i in range(4):
            a, b = V(x, top[i], Z[i]), V(x, top[i + 1], Z[i + 1])
            for s in (-1, 1): m.face([a + V(s * .03, 0, 0), b + V(s * .03, 0, 0), b + V(0, .032, 0), a + V(0, .032, 0)], GREEN, 20, (s, .5, 0))
    for y in (.42, 2.08): m.block(-1.35, y - .025, -.53, .55, y + .025, -.47, FRAME, 'xX')                                         # framed glass in two panes
    for x in (-.4, .55): m.block(x - .025, .42, -.53, x + .025, 2.08, -.47, FRAME, 'yY')
    for a, b in ((-1.35, -.425), (-.375, .525)):
        for z, bk in ((-.49, 0), (-.51, 1)): m.flat([(a, .445), (b, .445), (b, 2.055), (a, 2.055)], z, GLASS, bk)
        w = b - a; m.flat([(a, 1.4), (a, 1.05), (a + w * .8, 2.055), (a + w * .52, 2.055)], -.486, '#c3d9dc'); m.flat([(a, .92), (a, .84), (b, 1.96), (b, 2.055)], -.486, '#c3d9dc')
        m.flat([(a, 1.2), (b, 1.2), (b, 1.27), (a, 1.27)], -.482, CREAM)
    m.block(.62, .35, -.57, 1.33, 2.1, -.45, '#e8e2d2'); f = -.446                                                              # light box with a picture of hills and sea
    m.flat([(.68, .5), (1.27, .5), (1.27, 1.98), (.68, 1.98)], f, '#8fc4d6'); m.flat([(.68, .5), (1.27, .5), (1.27, .86), (.68, .86)], f + .004, BLUE)
    m.flat(ring2(1.08, 1.62, .11, 8), f + .004, '#f3c64b')
    m.flat([(.86, .86), (1.27, .86), (1.27, 1.2), (1.13, 1.4)], f + .006, '#5a9a6b'); m.flat([(.68, .86), (1.12, .86), (.84, 1.24), (.68, 1.1)], f + .01, GREEN)
    m.flat([(.8, .66), (1.02, .66), (.98, .6), (.84, .6)], f + .008, WHITE); m.flat([(.9, .68), (1.0, .68), (.9, .82)], f + .008, WHITE)
    for i in range(3): m.block(-1.2, .43, -.37 + i * .135, .45, .47, -.26 + i * .135, WOOD)                                       # bench
    for x in (-1, .25): m.block(x - .03, 0, -.33, x + .03, .43, -.25, DARK, 'yY'); m.block(x - .03, 0, -.08, x + .03, .43, 0, DARK, 'yY')
    x, y = 2.05, 2.75                                                                                                           # sign post, round sign with a bus, route board
    m.lathe([(.035, 0), (.035, 2.6)], 6, STEEL, (x, 0, .55), cap=False); m.lathe([(.13, 0), (.11, .035)], 8, FRAME, (x, 0, .55))
    m.lathe([(.27, 0), (.27, .05), (.235, .051, WHITE)], 16, BLUE, (x, y, .525), (0, 0, 1), turn=pi / 16); m.flat(ring2(x, y, .27, 16, pi / 16), .525, BLUE, True)
    m.flat([(x - .15, y - .08), (x + .15, y - .08), (x + .15, y + .1), (x - .15, y + .1)], .581, BLUE); m.flat([(x - .12, y), (x + .12, y), (x + .12, y + .065), (x - .12, y + .065)], .585, WHITE)
    for e in (-.08, .08): m.flat(ring2(x + e, y - .085, .035, 6), .585, DARK)
    a, b = 1.87, 2.23; m.block(a, 1.25, .585, b, 2.25, .62, WHITE); m.flat([(a, 2.05), (b, 2.05), (b, 2.25), (a, 2.25)], .625, GREEN); m.flat([(a + .05, 2.12), (b - .12, 2.12), (b - .12, 2.18), (a + .05, 2.18)], .629, WHITE)
    m.flat([(1.94, 1.36), (1.965, 1.36), (1.965, 1.96), (1.94, 1.96)], .625, BLUE)
    for i in range(5): y = 1.38 + i * .14; c = RED if i == 2 else BLUE; m.flat(ring2(1.9525, y, .03, 4), .629, c); m.flat([(2.01, y - .014), (2.18 - .03 * (i % 2), y - .014), (2.18 - .03 * (i % 2), y + .014), (2.01, y + .014)], .625, '#8b9296')
    m.shade = lambda p, n: .8 if n[1] < -.5 else .86 + .14 * ramp(p[1], 0, .5); return m

def ad_pillar():
    m = Kit(); N = 16; r0 = .62; FRAME, CREAM = '#255f46', '#e9e4d6'; st = 2 * pi / N
    m.lathe([(.78, 0), (.78, .24), (.72, .3), (.66, .36)], N, CONCRETE, turn=st / 2, crease=20, cap=False)
    P = lambda a, y, r: V(r * sin(a), y, r * cos(a)); Y0, Y1 = .62, 2.98; flat = cos(st / 2)
    def on(a, y, lift):                                                                                                          # a point on the flat sides of the drum
        k = round(a / st); d = a - k * st; return P(a, y, (r0 + lift) * flat / cos(d))
    def decal(poly, lift, col, mid):
        """flat drawing (x -1.5..1.5 sides wide, y up) laid on the drum: cut where the drum bends"""
        for k in (-1, 0, 1):
            q = poly
            for s, lim in ((1, k + .5), (-1, -(k - .5))):
                out = []
                for i in range(len(q)):
                    a, b = q[i - 1], q[i]; ia, ib = s * a[0] <= lim + 1e-9, s * b[0] <= lim + 1e-9
                    if ia != ib: t = (s * lim - a[0]) / (b[0] - a[0]); out.append((s * lim, a[1] + t * (b[1] - a[1])))
                    if ib: out.append(b)
                q = out
                if not q: break
            if len(q) > 2: c = mid + k * st; m.face([on(c + max(-.49999, min(.49999, x - k)) * st, y, lift) for x, y in q], col, 40, P(c, 0, 1))
    for k in range(N): a = (k - .5) * st; m.face([P(a, .36, r0), P(a + st, .36, r0), P(a + st, 3.1, r0), P(a, 3.1, r0)], CREAM, 40, P(a + st / 2, 0, 1))
    X = 1.45; box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    disc = lambda x, y, r, n: [(px, y + (py - y) * .245) for px, py in ring2(x, y, r, n)]                                           # one side is .245 m wide, so this is a true circle
    art = [('#c9483b', [(disc(0, 2.25, 1.0, 10), '#f0c24f'), (box(-.32, 2.44, .32, 2.52), '#8e2f25'), (box(-.32, 1.98, .32, 2.06), '#8e2f25'), (box(-.05, 1.62, .05, 1.98), '#f0c24f'), (box(-X, .66, X, 1.02), '#8e2f25'), (box(-1., 1.22, 1., 1.3), CREAM), (box(-.65, 1.1, .65, 1.16), CREAM)]),
           ('#3f8ba0', [(disc(.6, 2.45, .62, 8), '#f4e3b0'), ([(-X, 1.5), (X, 1.5), (X, 1.95), (.3, 1.75), (-.6, 2.25), (-X, 1.9)], '#2c6478'), (box(-X, .66, X, 1.5), '#235266'), ([(-.8, 1.3), (-.5, 1.12), (.5, 1.12), (.85, 1.3)], '#c9483b'), ([(.06, 1.36), (.06, 1.95), (.85, 1.36)], CREAM), ([(-.06, 1.36), (-.06, 1.8), (-.6, 1.36)], '#f4e3b0'), (box(-1., .84, 1., .92), CREAM)]),
           ('#e0b13a', [([(-1.05, 1.75), (-.55, 1.32), (.55, 1.32), (1.05, 1.75)], '#c9483b'), (box(-1.15, 1.75, 1.15, 1.84), CREAM), (box(-.5, 1.24, .5, 1.32), '#8e2f25'), (box(-.55, 2.0, -.4, 2.5), CREAM), (box(-.07, 2.08, .08, 2.7), CREAM), (box(.4, 2.0, .55, 2.5), CREAM), (box(-X, .66, X, .98), '#a5742a')]),
           ('#4f8a5b', [(disc(-.45, 2.5, .55, 8), '#f0c24f'), ([(-X, 1.3), (X, 1.3), (X, 1.75), (.55, 2.2), (-.3, 1.55), (-X, 1.8)], '#33684a'), ([(-X, .66), (X, .66), (X, 1.25), (0, 1.5), (-X, 1.15)], '#8fbf6a'), ([(-X, .66), (X, .66), (X, .85), (-X, 1.0)], CREAM)])]
    for i, (bg, A) in enumerate(art):
        c = i * pi / 2
        for k in (-1, 0, 1):                                                                                                     # frame: a dark sheet behind the paper
            a, b = c + (k - .5) * st, c + (k + .5) * st; m.face([P(a, Y0, r0 + .015), P(b, Y0, r0 + .015), P(b, Y1, r0 + .015), P(a, Y1, r0 + .015)], FRAME, 40, P(c + k * st, 0, 1))
        decal(box(-X + .08, .7, X - .08, 2.9), .025, bg, c)
        clip = lambda q: [(max(-X + .08, min(X - .08, x)), max(.7, y)) for x, y in q]
        for j, (q, col) in enumerate(A): decal(clip(q), .033 + .007 * min(j, 3), col, c)
    ROOF = GREEN; m.lathe([(r0, 3.1), (.74, 3.2, CREAM), (.74, 3.28), (.77, 3.3), (.77, 3.37), (.46, 3.62), (.09, 4.0)], N, ROOF, turn=st / 2, crease=24, cap=False)
    m.lathe([(.05, 3.98), (.11, 4.06), (.075, 4.13), (0, 4.16)], 6, YELLOW, crease=80)
    m.shade = lambda p, n: (.78 if n[1] < -.3 else 1) * (.8 + .2 * ramp(p[1], 0, .5)); return m

def ring_sculpture():
    """three steel rings, one inside the other, all standing on the same spot and welded there"""
    m = Kit(); foot = .32
    for y0, y1, w, c in ((-.3, .14, 1.5, '#a5a299'), (.14, .35, 1.22, '#bdbab0')):
        b = .05; Q = lambda w, y: [(-w, y, w), (w, y, w), (w, y, -w), (-w, y, -w)]; A, B, C = Q(w, y0), Q(w, y1 - b), Q(w - b, y1)
        for i in range(4): j = (i + 1) % 4; m.face([A[i], A[j], B[j], B[i]], c, 20); m.face([B[i], B[j], C[j], C[i]], c, 20)
        m.face(C, c, 20)
    m.lathe([(.46, .35), (.44, .4), (.27, .42)], 12, '#5a6165', crease=20)
    for k in range(6): a = 2 * pi * k / 6; m.lathe([(.035, .4), (.03, .45)], 4, STEEL, (.36 * sin(a), 0, .36 * cos(a)), turn=a, crease=20)
    y = foot
    for R, r, turn, c, n, k in ((2.3, .13, .25, '#c24a35', 38, 8), (1.55, .125, 1.3, '#d9dcdb', 28, 8), (.9, .12, 2.3, '#e0b13a', 20, 8)): m.torus((0, y + r + R, 0), R, r, turn, c, n, k); y += 2 * r - .03
    m.shade = lambda p, n: (.75 + .25 * ramp(p[1], -.1, .3)) if p[1] < .36 else .85 + .15 * ramp(p[1], .36, 1.2); return m

ITEMS = {f.__name__: f for f in (hydrant, bus_stop, ad_pillar, bench_park, ring_sculpture)}
if __name__ == '__main__':
    F = os.path.join(build.OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); I = ix['categories']['street']['items']
    for k in sys.argv[1:] or ITEMS: I[k].update(ITEMS[k]().save('street', k)); print(k, I[k]['tris'], I[k]['size'], os.path.getsize(f'{build.OUT}/street/{k}.glb'))
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
