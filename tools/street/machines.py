"""Tower crane, crawler crane and wind turbine: styles/taiwan/lowpoly/machines/. All shapes are written here, nothing is imported.
  python3 tools/street/machines.py     needs numpy; writes the three files and their lines in index.json
Same rules as build.py: one mesh, one primitive, vertex colours, no texture, ground at y = 0, front +z. The wind turbine is 1 m tall, the game scales it.
Thin steel is three-sided with round normals and no end caps; that is what pays for the detail."""
import json, math, os
import numpy as np
from build import Mesh, OUT, CONCRETE, STEEL, DARK, WHITE, YELLOW, BLACK, RED
GLASS, SKY, AMBER, RUBBER, IRON, PLATE, ROPE = '#2c4a5a', '#7fa9ba', '#c9961f', '#33363a', '#55595c', '#8b9296', '#2b2e31'
A = lambda *v: np.array(v, float)

class M(Mesh):
    dirt = None                                             # (height, darkest) soil on the lowest part
    def bar(m, a, b, r, col, k=3, r2=None): m.rod(a, b, r, col, r2, k, False)
    def face(m, pts, col, out):
        """flat convex polygon turned towards `out`"""
        p = [A(*q) for q in pts]; f = sum(np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(p) - 1))
        if f @ A(*out) < 0: p = p[::-1]
        for i in range(1, len(p) - 1): m.tri(p[0], p[i], p[i + 1], col)
    def box(m, x0, y0, z0, x1, y1, z1, col, skip=''):       # skip: faces nobody sees, letters of l r (x) d u (y) b f (z)
        for k, o, p in (('l', (-1, 0, 0), [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)]), ('r', (1, 0, 0), [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]), ('d', (0, -1, 0), [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]),
                        ('u', (0, 1, 0), [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]), ('b', (0, 0, -1), [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]), ('f', (0, 0, 1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])):
            if k not in skip: m.face(p, col, o)
    def loft(m, rings, col, smooth=True, ends=(True, True)):
        """closed rings of equal length joined into a skin; col: one colour or one per step"""
        R = [np.array(r, float) for r in rings]; n = len(R[0]); C = [r.mean(0) for r in R]; N = np.zeros((len(R), n, 3)); Q = []
        for i in range(len(R) - 1):
            for j in range(n):
                k = (j + 1) % n; q = [(i, j), (i, k), (i + 1, k), (i + 1, j)]; P = [R[a][b] for a, b in q]; f = np.cross(P[2] - P[0], P[3] - P[1])
                if f @ (sum(P) / 4 - (C[i] + C[i + 1]) / 2) < 0: q = q[::-1]; f = -f
                Q.append((q, i)); [N[a].__setitem__(b, N[a][b] + f / (np.linalg.norm(f) + 1e-12)) for a, b in q]
        for q, i in Q:
            c = col if isinstance(col, str) else col[i]; nn = [N[a][b] / (np.linalg.norm(N[a][b]) + 1e-12) for a, b in q]; m.quad(*[R[a][b] for a, b in q], c, nn if smooth else None)
        for on, r, o in ((ends[0], 0, C[0] - C[1]), (ends[1], -1, C[-1] - C[-2])):
            if on: m.face(R[r], col if isinstance(col, str) else col[r], o)
    def disc(m, c, r, col, out, k=10, depth=0, rim=None):
        """round plate facing out along +-x, standing `depth` proud"""
        P = [(c[0], c[1] + r * math.cos(2 * math.pi * i / k), c[2] + r * math.sin(2 * math.pi * i / k)) for i in range(k)]; m.face(P, col, (out, 0, 0))
        if depth: m.loft([[(p[0] - out * depth, *p[1:]) for p in P], P], rim or col, ends=(False, False))
    def pane(m, a, b, c, d, out):
        """window glass, corners a b c d in turn: dark with a paler slice of sky"""
        a, b, c, d = map(lambda v: A(*v), (a, b, c, d)); e, f = a + (b - a) * .55, d + (c - d) * .25; m.face([a, e, f, d], SKY, out); m.face([e, b, c, f], GLASS, out)
    def rail(m, pts, h, r, col, posts=1):
        for a, b in zip(pts, pts[1:]):
            a, b = A(*a), A(*b); m.bar(a + (0, h, 0), b + (0, h, 0), r, col); m.bar(a + (0, h * .5, 0), b + (0, h * .5, 0), r * .8, col)
            for i in range(posts): p = a + (b - a) * i / posts; m.bar(p, p + (0, h, 0), r, col)
    def hook(m, x, y, z, w, h):
        """striped pulley block, top at y, with the hook below"""
        for i in range(4): m.box(x - w, y - h * (i + 1) / 4, z - w * .55, x + w, y - h * i / 4, z + w * .55, YELLOW if i % 2 == 0 else BLACK, '' if i in (0, 3) else 'ud')
        for s in (-1, 1): m.disc((x + s * (w + .03), y - h * .4, z), w * .5, IRON, s, 7, .04)
        R = w * 1.05; c = A(x, y - h - w * 1.5, z); T = np.linspace(-.1, 4.3, 7); at = lambda t, r: c + (0, r * math.cos(t), r * math.sin(t)); G = [[(x - w * .28, y - h, z - w * .28), (x + w * .28, y - h, z - w * .28), (x + w * .28, y - h, z + w * .28), (x - w * .28, y - h, z + w * .28)]]
        for i, t in enumerate(T[1:]): q = w * (.36 - .045 * i); G.append([at(t, R - q) - (q, 0, 0), at(t, R - q) + (q, 0, 0), at(t, R + q) + (q, 0, 0), at(t, R + q) - (q, 0, 0)])
        m.loft(G, IRON, True, (False, True))
    def save(m, kind, name):
        if m.dirt:
            top, low = m.dirt
            for i, p in enumerate(m.p):
                if p[1] < top: k = low + (1 - low) * max(0, p[1]) / top; m.c[i] = [v * k * t for v, t in zip(m.c[i], (1, .96, .88))]
        return super().save(kind, name)

SQ = ((-1, -1), (1, -1), (1, 1), (-1, 1))

def tower_crane():
    m = M(); m.dirt = (2.5, .72); H = .95
    # footing, ballast blocks and the four foot plates
    m.box(-3.2, -.5, -3.2, 3.2, .55, 3.2, CONCRETE, 'd')
    for s in (-1, 1): m.box(-2.6, .55, s * 1.85 - .62, 2.6, 1.2, s * 1.85 + .62, '#c3c0b6', 'd'); m.box(s * 1.75 - .5, .55, -1.2, s * 1.75 + .5, 1.12, 1.2, '#a5a299', 'dbf')
    for i, j in SQ: m.box(i * H - .3, .55, j * H - .3, i * H + .3, 1.32, j * H + .3, IRON, 'd')
    # mast: 18 bays, a collar where two sections are bolted
    y = lambda i: 1.2 + 44.8 * i / 18
    for i, j in SQ:
        m.beam_open((i * H, 1.2, j * H), (i * H, 46, j * H), .22, YELLOW)
        for k in range(3, 13, 3): m.box(i * H - .17, y(k) - .22, j * H - .17, i * H + .17, y(k) + .22, j * H + .17, AMBER, 'ud')
    for k in range(18):
        for i in range(4):
            (a, b), (c, d) = SQ[i], SQ[(i + 1) % 4]
            if k and k % 2 == 0: m.bar((a * H, y(k), b * H), (c * H, y(k), d * H), .06, YELLOW)
            if k % 2: a, b, c, d = c, d, a, b
            m.bar((a * H, y(k), b * H), (c * H, y(k + 1), d * H), .06, YELLOW)
    for x in (-.25, .25): m.bar((x, 1.2, -.62), (x, 45.5, -.62), .035, PLATE)
    for k in range(42): q = 1.6 + k * 1.05; m.bar((-.25, q, -.62), (.25, q, -.62), .035, PLATE, 2)
    for k in (6, 12): m.box(-.85, y(k) - .04, -.85, .85, y(k) + .04, -.1, PLATE, 'lr')
    # climbing cage round the top of the mast, with its work platforms
    G = 1.38
    for i, j in SQ: m.beam_open((i * G, 36.4, j * G), (i * G, 43.6, j * G), .2, RED)
    for q0, q1 in ((36.5, 40), (40, 43.5)):
        for i in range(4): (a, b), (c, d) = SQ[i], SQ[(i + 1) % 4]; m.bar((a * G, q0, b * G), (c * G, q1, d * G), .07, RED); m.bar((c * G, q0, d * G), (a * G, q1, b * G), .07, RED)
    for q in (36.5, 43.5):
        for i in range(4): (a, b), (c, d) = SQ[i], SQ[(i + 1) % 4]; m.bar((a * G, q, b * G), (c * G, q, d * G), .1, RED)
    m.deck(37.6, 1.05, 2.05); m.deck(43.7, 1.05, 2.05)
    # slewing ring and turntable
    m.rod((0, 45.7, 0), (0, 46.15, 0), 1.45, IRON, k=12); m.rod((0, 46.15, 0), (0, 46.5, 0), 1.3, DARK, k=12, caps=False); m.rod((0, 46.5, 0), (0, 46.9, 0), 1.5, YELLOW, k=12)
    m.box(-.85, 46.9, -1.1, .85, 47.35, 1.1, AMBER, 'd')
    for s in (-1, 1): m.rod((s * 1.12, 46.85, -.55), (s * 1.12, 47.7, -.55), .2, PLATE, k=6)
    # tower head: four legs closing in, two sheaves, a red lamp
    top = lambda i, j, t: A(i * (.62 - .44 * t), 47.3 + 7.6 * t, j * (.72 - .5 * t))
    for i, j in SQ: m.beam_open(top(i, j, 0), top(i, j, 1), .17, YELLOW)
    for k in range(4):
        for i in range(4):
            u, v = SQ[i], SQ[(i + 1) % 4]
            if k % 2: m.bar(top(*u, k / 4), top(*v, k / 4), .05, YELLOW)
            if k % 2: u, v = v, u
            m.bar(top(*u, k / 4), top(*v, (k + 1) / 4), .05, YELLOW)
    m.box(-.3, 54.85, -.38, .3, 55.05, .38, AMBER)
    for s in (-1, 1): m.disc((s * .12, 55.1, 0), .3, IRON, s, 10, .12)
    m.rod((0, 55.05, 0), (0, 55.35, 0), .05, DARK, k=4, caps=False); m.ball((0, 55.4, 0), .125, '#e0402f', 6, 4)
    # jib: three chords, the last third in red and white
    z = lambda i: 1 + 41 * i / 18; w, lo, hi = .62, 47.35, 48.68; tone = lambda i: YELLOW if i < 13 else (RED if i % 2 else WHITE)
    tip = lambda i: 1 - .55 * max(0, (i - 16) / 2)
    for i in range(18):
        c = tone(i); a, b = z(i), z(i + 1); mid = (a + b) / 2; hi0, hi1 = lo + (hi - lo) * tip(i), lo + (hi - lo) * tip(i + 1); hm = (hi0 + hi1) / 2
        m.bar((0, hi0, a), (0, hi1, b), .1, c, 4)
        for s in (-1, 1): m.beam_open((s * w, lo, a), (s * w, lo, b), .15, c); m.bar((s * w, lo, a), (0, hm, mid), .05, c); m.bar((0, hm, mid), (s * w, lo, b), .05, c)
        if i % 2 == 0: m.bar((-w, lo, a), (w, lo, a), .05, c)
        e = 1 if i % 2 else -1; m.bar((-w * e, lo, a), (w * e, lo, b), .04, c)
    m.box(-.72, 47.2, 41.85, .72, 47.98, 42.02, RED)
    # counter-jib: two girders, a grating with rails, winch, electric cabinet, five slabs of ballast
    for s in (-1, 1): m.box(s * .95 - .1, 47.05, -12.4, s * .95 + .1, 47.4, -1, YELLOW, 'f'); m.rail([(s * 1.05, 47.42, -1.2), (s * 1.05, 47.42, -12.9)], 1.05, .035, AMBER, 5)
    m.box(-.85, 47.3, -12.95, .85, 47.4, -1, PLATE, 'lr'); m.rail([(-1.05, 47.42, -12.95), (1.05, 47.42, -12.95)], 1.05, .035, AMBER, 1)
    for i in range(5): q = -12.85 + i * .56; m.box(-1.2, 45.62 + .1 * (i % 2), q, 1.2, 47.75, q + .47, ('#b4b1a8', '#a8a59c')[i % 2])
    m.rod((-.55, 47.95, -8.3), (.55, 47.95, -8.3), .42, ROPE, k=8, caps=False); [m.rod((s * .55, 47.95, -8.3), (s * .67, 47.95, -8.3), .56, RED, k=8) for s in (-1, 1)]; m.box(-.7, 47.4, -9.5, .3, 48.1, -8.95, IRON, 'd')
    m.box(-.6, 47.4, -5.9, .6, 49, -4.7, WHITE, 'd'); m.face([(-.5, 47.55, -4.69), (-.04, 47.55, -4.69), (-.04, 48.85, -4.69), (-.5, 48.85, -4.69)], '#cfd3d1', (0, 0, 1)); m.face([(.04, 47.55, -4.69), (.5, 47.55, -4.69), (.5, 48.85, -4.69), (.04, 48.85, -4.69)], '#cfd3d1', (0, 0, 1))
    # tie bars from the head
    for q, h in ((z(6), hi), (z(13), hi)): m.bar((0, 54.95, .2), (0, h, q), .07, DARK, 4)
    for s in (-1, 1): m.bar((s * .2, 54.95, -.2), (s * .95, 47.4, -10), .07, DARK, 4)
    # cab: sloping front glass
    P = [(46.95, .3), (46.95, 1.95), (47.55, 2.42), (48.95, 2.2), (49.1, 2.05), (49.1, .3)]; X = (1.0, 2.6)
    m.loft([[(x, *p) for p in P] for x in X], WHITE, False)
    e = .015; m.pane((1.1, 47.6, 2.42 + e), (2.5, 47.6, 2.42 + e), (2.5, 48.88, 2.22 + e), (1.1, 48.88, 2.22 + e), (0, 0, 1)); m.pane((1.15, 47.05, 2.04 + e), (2.45, 47.05, 2.04 + e), (2.45, 47.5, 2.39 + e), (1.15, 47.5, 2.39 + e), (0, -.5, 1))
    for x, o in ((2.6 + e, 1), (1 - e, -1)): m.pane((x, 47.6, 2.28), (x, 47.6, 1.35), (x, 48.88, 1.35), (x, 48.88, 2.1), (o, 0, 0)); m.pane((x, 47.9, 1.2), (x, 47.9, .5), (x, 48.88, .5), (x, 48.88, 1.2), (o, 0, 0))
    m.box(.92, 49.1, .22, 2.68, 49.18, 2.3, AMBER); m.box(1.4, 49.18, .5, 2.2, 49.5, 1.1, '#d8dad6', 'd'); m.box(.8, 46.8, .2, 2.7, 46.95, 2.0, IRON)
    # trolley, four falls of rope, hook
    q = 24.8; m.box(-.72, 47.0, q - .8, .72, 47.14, q + .8, IRON)
    for s in (-1, 1):
        for d in (-.6, .6): m.disc((s * .78, 47.25, q + d), .17, DARK, s, 6)
    m.rail([(-.72, 46.1, q + .85), (-.72, 46.1, q + 1.7), (.72, 46.1, q + 1.7), (.72, 46.1, q + .85)], .95, .035, RED); m.box(-.72, 46.02, q + .8, .72, 46.1, q + 1.7, PLATE)
    for a in (-.22, .22):
        for d in (-.15, .15): m.bar((a, 47, q + d * 2), (a, 27, q + d), .028, ROPE)
    m.hook(0, 27.1, q, .38, .8); return m

def deck(m, y, a, b):
    """square walkway round a mast: hole half-width a, outer half-width b, with a rail"""
    for x0, z0, x1, z1, sk in ((-b, a, b, b, ''), (-b, -b, b, -a, ''), (-b, -a, -a, a, 'bf'), (a, -a, b, a, 'bf')): m.box(x0, y - .05, z0, x1, y + .05, z1, PLATE, sk)
    m.rail([(-b, y, -b), (b, y, -b), (b, y, b), (-b, y, b), (-b, y, -b)], 1.1, .035, AMBER, 2)
def beam_open(m, a, b, w, col):
    a, b, x, y = m.frame(a, b); c = [x * i * w / 2 + y * j * w / 2 for i, j in SQ]
    for i in range(4): j = (i + 1) % 4; m.quad(a + c[i], a + c[j], b + c[j], b + c[i], col)
M.deck, M.beam_open = deck, beam_open

def track(m, s):
    """one crawler: shoes with gaps, recessed wheels; s: side"""
    R, cy, cz = .57, .6, 2.85; L = 2 * 2 * cz + 2 * math.pi * R
    def at(d, r):
        d %= L; a = math.pi * R
        if d < 2 * cz: return cy + r, -cz + d
        d -= 2 * cz
        if d < a: return cy + r * math.cos(d / R), cz + r * math.sin(d / R)
        d -= a
        if d < 2 * cz: return cy - r, cz - d
        d -= 2 * cz; return cy - r * math.cos(d / R), -cz - r * math.sin(d / R)
    X = lambda x, p: (s * (1.75 + x), *p); n = 24; u = L / n; O, I = .46, -.46
    for i in range(n):
        d = i * u; a, b, c, e = at(d, R), at(d + u * .78, R), at(d + u * .89, R - .09), at(d + u, R); C = np.mean([a, b], 0) - A(cy, np.clip(np.mean([a, b], 0)[1], -cz, cz)); o = (0, *C)
        col = ('#4a4d50', '#43464a')[i % 2]; m.face([X(I, a), X(O, a), X(O, b), X(I, b)], col, o); m.face([X(I, b), X(O, b), X(O, c), X(I, c)], BLACK, o); m.face([X(I, c), X(O, c), X(O, e), X(I, e)], BLACK, o)
        f, g = at(d, R - .15), at(d + u, R - .15); m.face([X(O, a), X(O, b), X(O, g), X(O, f)], RUBBER, (s, 0, 0))
        if a[0] < 1:                       # inside of the belt, only the run you look down on
            m.face([X(O, f), X(O, g), X(.1, g), X(.1, f)], BLACK, tuple(-A(*o)))
    P = [at(i * u + t * u * .78, R - .004) for i in range(n) for t in (0, 1)]; m.face([X(.1, p) for p in P], '#1f2123', (s, 0, 0)); m.face([X(I, p) for p in P], RUBBER, (-s, 0, 0))
    for z, r in ((-2.85, .4), (2.85, .38)): m.disc(X(.36, (cy, z)), r, IRON, s, 9, .24, DARK); m.disc(X(.375, (cy, z)), .16, YELLOW, s, 5)
    for i in range(5): m.disc(X(.34, (.38, -2 + i)), .2, IRON, s, 6, .2, DARK)
    x0, x1 = sorted((s * 1.86, s * 2.12)); m.box(x0, .56, -2.35, x1, .86, 2.35, YELLOW, 'l' if s > 0 else 'r')

def crawler_crane():
    m = M(); m.dirt = (1.5, .7)
    for s in (-1, 1): track(m, s)
    m.box(-1.32, .55, -1.3, 1.32, 1.12, 1.3, IRON, 'u'); m.rod((0, 1.12, 0), (0, 1.45, 0), 1.12, DARK, k=10, caps=False)
    # machinery house: base frame, body with chamfered roof, doors, louvres
    m.box(-1.5, 1.42, -3.6, 1.5, 1.62, 2.5, IRON); e = .012; W, T, c = 1.46, 3.1, .16
    P = [(-W, 1.62), (W, 1.62), (W, T - c), (W - c, T), (-W + c, T), (-W, T - c)]; m.loft([[(x, y, z) for x, y in P] for z in (-3.6, 1.15)], YELLOW, False)
    for s in (-1, 1):
        o = (s, 0, 0); x = s * (W + e); f = lambda y0, y1, z0, z1, col, k=1: m.face([(s * (W + e * k), y0, z0), (s * (W + e * k), y1, z0), (s * (W + e * k), y1, z1), (s * (W + e * k), y0, z1)], col, o)
        for z0, z1 in ((-3.45, -2.35), (-2.25, -1.15), (-1.05, .05)): f(1.72, 2.86, z0, z1, AMBER); f(1.76, 2.82, z0 + .04, z1 - .04, '#edbd31', 2); f(2.2, 2.34, z1 - .2, z1 - .12, BLACK, 3)
        for z0 in (-3.45, -2.25):
            for i in range(4): f(2.42 + i * .1, 2.47 + i * .1, z0 + .14, z0 + .96, BLACK, 3)
        f(1.62, 1.7, -3.55, 1.1, BLACK, 1); m.rail([(s * 1.3, T, .9), (s * 1.3, T, -1.0)], .6, .03, AMBER, 2); m.bar((s * 1.3, T, -1.0), (s * 1.3, T + .6, -1.0), .03, AMBER)
    m.rod((-.85, 3.1, -2.2), (-.85, 3.75, -2.2), .1, IRON, k=4); m.box(-1.1, 3.1, -1.7, -.4, 3.28, -.7, IRON, 'd')
    # stacked counterweight with a warning stripe
    for i in range(3): y0 = 1.45 + i * .49; m.loft([[(x, y0 + d, z) for x, z in ((-1.6, -3.62), (-1.6, -4.15), (-1.3, -4.4), (1.3, -4.4), (1.6, -4.15), (1.6, -3.62))] for d in (0, .45)], ('#5d6164', '#54585b')[i % 2], False)
    for x, w, d, c in [(-1.2, 2.4, 4.408, BLACK)] + [(-1.05 + i * .6, .3, 4.42, YELLOW) for i in range(4)]: m.face([(x - .06, 1.5, -d), (x + w - .06, 1.5, -d), (x + w + .06, 1.85, -d), (x + .06, 1.85, -d)], c, (0, 0, -1))
    # cab
    P = [(1.62, 1.18), (1.62, 2.3), (2.15, 2.5), (3.12, 2.32), (3.3, 2.12), (3.3, 1.18)]; X = (-1.5, -.45); m.loft([[(x, *p) for p in P] for x in X], YELLOW, False)
    m.pane((-1.42, 2.2, 2.5 + e), (-.53, 2.2, 2.5 + e), (-.53, 3.08, 2.34 + e), (-1.42, 3.08, 2.34 + e), (0, 0, 1)); m.pane((-1.38, 1.72, 2.35 + e), (-.57, 1.72, 2.35 + e), (-.57, 2.1, 2.49 + e), (-1.38, 2.1, 2.49 + e), (0, 0, 1))
    for x, o in ((-1.5 - e, -1), (-.45 + e, 1)): m.pane((x, 2.2, 2.38), (x, 2.2, 1.85), (x, 3.08, 1.85), (x, 3.08, 2.22), (o, 0, 0)); m.pane((x, 1.95, 1.76), (x, 1.95, 1.28), (x, 3.08, 1.28), (x, 3.08, 1.76), (o, 0, 0))
    m.box(-1.55, 3.3, 1.15, -.4, 3.36, 2.3, IRON); m.bar((-1.6, 2.1, 2.3), (-1.75, 2.75, 2.45), .03, DARK, 2); m.box(-1.9, 2.45, 2.42, -1.66, 2.85, 2.48, DARK, 'lrud'); m.box(-1.95, 1.42, 1.2, -1.5, 1.5, 2.3, PLATE); m.rod((-1, 3.36, 1.5), (-1, 3.52, 1.5), .09, '#e08a1e', k=4)
    # gantry behind the boom, and its ropes
    gx = (-.35, 1.15); g = 5.35
    for x in gx: m.beam_open((x, 3.05, -.6), (x, g, -2.9), .16, RED); m.beam_open((x, 3.05, -3.3), (x, g, -2.9), .16, RED); m.bar((x, 4.15, -1.7), (x, 4.15, -3.1), .05, RED)
    m.rod((gx[0] - .12, g, -2.9), (gx[1] + .12, g, -2.9), .13, IRON, k=5)
    for x in (.1, .4, .7): m.disc((x + .05, g, -2.9), .27, DARK, 1, 7, .1); m.disc((x - .05, g, -2.9), .27, DARK, -1, 7)
    # boom: foot and head taper to a point, white bands near the top
    a, b, ux, uy = m.frame((.4, 1.9, 1.4), (.4, 20.45, 9.53)); n = 13
    def ring(i): t = i / n; h = min(1, .22 + t / .16, .3 + (1 - t) / .16); wx = min(1, .72 + (1 - t) / .3); return [a + (b - a) * t + ux * p * .45 * wx + uy * q * .45 * h for p, q in SQ]
    G = [ring(i) for i in range(n + 1)]
    for i in range(n):
        col = WHITE if i in (9, 11) else RED
        for k in range(4):
            j = (k + 1) % 4; p, q = (k, j) if i % 2 else (j, k); m.bar(G[i][p], G[i + 1][q], .04, col)
            if i in (2, 5, 9, 12): m.bar(G[i][k], G[i][j], .04, col)
    for i, j in ((0, 1), (1, 2), (2, 9), (9, 10), (10, 11), (11, 12), (12, 13)):
        for k in range(4): m.bar(G[i][k], G[j][k], .075, WHITE if i in (9, 11) else RED, 4)
    m.box(-.15, 1.62, 1.15, .95, 2.05, 1.6, IRON); m.rod((-.12, 1.95, 1.4), (.92, 1.95, 1.4), .12, DARK, k=5)
    m.rod((-.05, 20.4, 9.55), (.85, 20.4, 9.55), .1, IRON, k=5)
    for x in (.22, .58): m.disc((x + .05, 20.42, 9.62), .37, YELLOW, 1, 9, .1, DARK)
    m.disc((.17, 20.42, 9.62), .37, YELLOW, -1, 9)
    for s in (-1, 1): m.bar((.4 + s * .5, g, -2.9), (.4 + s * .34, 20.4, 9.45), .045, ROPE)
    m.bar((.4, 3.1, -2.3), (.4, 20.7, 9.35), .03, ROPE)
    for x in (.24, .56): m.bar((x, 20.4, 9.95), (x, 5.95, 9.9), .03, ROPE)
    m.hook(.4, 6.05, 9.9, .25, .62); return m

def wind_turbine():                     # hub height 0.66, tip 1.0: the game scales it to the real height
    m = M(); C = lambda y, r, k=12: [(r * math.sin(2 * math.pi * i / k), y, r * math.cos(2 * math.pi * i / k)) for i in range(k)]
    m.loft([C(-.01, .036), C(.004, .036), C(.007, .024)], CONCRETE, False, (False, True))
    r = lambda y: .0175 - .0077 * y / .65
    Y = [.007, .2, .204, .42, .424, .656]
    m.loft([C(y, r(y)) for y in Y], [WHITE, '#aeb4b4', WHITE, '#aeb4b4', WHITE], True, (False, False))
    z = r(.02) + .0004; m.face([(-.0045, .014, z), (.0045, .014, z), (.0045, .034, z - .0003), (-.0045, .034, z - .0003)], '#5f7f86', (0, 0, 1)); m.box(-.0055, .011, .0165, .0055, .0135, .026, PLATE, 'db')
    for i in range(3): m.box(-.0055, .0085 - i * .0025, .026 + i * .0035, .0055, .011 - i * .0025, .0295 + i * .0035, PLATE, 'db')
    # nacelle: rounded box, narrower at the back
    def nac(z, w, h, dy=0): return [(math.copysign(abs(math.cos(t)) ** .55, math.cos(t)) * w, .667 + dy + math.copysign(abs(math.sin(t)) ** .55, math.sin(t)) * h, z) for t in (2 * math.pi * (i + .5) / 12 for i in range(12))]
    m.loft([nac(-.045, .0085, .0085, .001), nac(-.041, .0118, .0115), nac(-.025, .0142, .0145), nac(.02, .0142, .0145), nac(.029, .0115, .0115)], WHITE)
    m.box(-.0095, .68, -.036, .0095, .69, -.032, '#c4c8c8', 'd'); m.bar((.004, .679, -.022), (.004, .69, -.022), .0006, DARK); m.box(-.006, .68, -.022, -.002, .6845, -.018, '#e0402f', 'd')
    for s in (-1, 1): m.face([(s * .0146, .662, -.006), (s * .0146, .662, .014), (s * .0146, .672, .014), (s * .0146, .672, -.006)], '#b9bfc0', (s, 0, 0))
    # hub and nose
    N = lambda z, r: [(r * math.cos(2 * math.pi * i / 10), .665 + r * math.sin(2 * math.pi * i / 10), z) for i in range(10)]
    m.loft([N(.029, .0125), N(.034, .0148), N(.049, .0142), N(.056, .0098), N(.06, .003)], WHITE, True, (False, True))
    # blades: round root, widest at a quarter of the length, twisting towards the tip; two red bands
    S = [(.008, .0105, .0098, 1.0, 0), (.032, .0105, .0095, .85, 0), (.075, .0265, .0072, .42, .005), (.13, .0225, .005, .25, .004), (.225, .0155, .0033, .12, .0022), (.262, .0127, .0028, .08, .0016), (.29, .0106, .0023, .05, .0012), (.314, .0082, .0018, .03, .0008), (.335, .0015, .0007, 0, 0)]
    prof = lambda t: (math.cos(t), math.sin(t) * (.62 - .38 * math.cos(t)) / .8)
    for i in range(3):
        a = math.radians(90 + i * 120); d = A(math.cos(a), math.sin(a), 0); s = A(-d[1], d[0], 0); f = A(0, 0, 1); R = []
        for q, ch, th, tw, off in S:
            u, v = s * math.cos(tw) + f * math.sin(tw), f * math.cos(tw) - s * math.sin(tw); R.append([A(0, .665, .042) + d * q - s * off + u * x * ch / 2 + v * y * th / 2 for x, y in (((math.cos(t), math.sin(t)) if q < .04 else prof(t)) for t in (2 * math.pi * k / 6 for k in range(6)))])
        m.loft(R, [WHITE] * 4 + ['#cf4a37', WHITE, '#cf4a37', '#cf4a37'], True, (False, True))
    return m

PARTS = [(tower_crane, '塔式吊車'), (crawler_crane, '履帶吊車'), (wind_turbine, '風力發電機（1 公尺高，遊戲自己放大）')]
if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); items = {}
    for f, zh in PARTS: items[f.__name__] = {'zh': zh, **f().save('machines', f.__name__)}; print(f.__name__, items[f.__name__]['tris'], items[f.__name__]['size'])
    ix['categories']['machines'] = {'zh': '機具', 'items': items}; open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
