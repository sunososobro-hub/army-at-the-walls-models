"""The siege game's plain shapes: tent, tree, war drum, millstone, two roofs. The game gives each ONE colour or texture and stretches it,
so all detail here is geometry and shading; sizes and origins must stay as games/army-at-the-walls/README.md says.
  python3 tools/siege/shapes.py [name ...]      rebuilds games/army-at-the-walls/mods/<name>.glb"""
import math, os, random, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbkit import Mesh
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../games/army-at-the-walls/mods')
DARK = (0, -1, 0)      # a normal that faces the ground gets almost no light: used for openings and gaps, since there is no second colour
lerp = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))

def tent():
    """round army tent, 8 poles: cloth sags between the poles, valance, open door with tied-back flaps, guy ropes. Radius 1, height 1."""
    m = Mesh(); N, S = 8, 2; R, EAVE, WALL, TOP = .76, .82, .43, .94; off = math.pi / N
    def ring(r, y, sag, ysag=0):
        P = []
        for k in range(N * S + 1):
            a = off + 2 * math.pi * k / (N * S); f = 0 if k % S == 0 else 1
            P.append(((r * (1 - sag * f)) * math.sin(a), y - ysag * f, (r * (1 - sag * f)) * math.cos(a)))
        return P
    chord = 1 - math.cos(math.pi / N)
    roof = [ring(EAVE, WALL - .005, chord, .012), ring(.5, .6, chord + .06, .02), ring(.24, .775, chord + .05, .01), ring(.055, TOP, chord)]
    m.grid(roof, None, 24, True)
    m.poly(ring(.055, TOP, chord)[:-1], None, 20)
    val = [ring(EAVE + .006, WALL - .075, chord, -.022), roof[0]]; m.grid(val, None, 24, True); m.grid([val[0], ring(R, WALL - .03, chord)], None, 10, False, DARK)
    door = N * S - 1                                        # the two half panels around +z
    lo, hi = ring(R + .05, 0, chord), ring(R, WALL - .02, chord)
    for k in range(N * S):
        if k in (door, door - 1) : continue
        m.poly([lo[k], lo[k + 1], hi[k + 1], hi[k]], None, 24)
    L, T = lo[door - 1], lo[(door + 1) % (N * S)]; HL, HT = hi[door - 1], hi[(door + 1) % (N * S)]
    back = lambda p: (p[0] * .72, p[1], p[2] * .72)
    m.poly([back(L), back(T), back(HT), back(HL)], None, 10, DARK); m.poly([L, back(L), back(HL), HL], None, 10, DARK); m.poly([back(T), T, HT, back(HT)], None, 10, DARK)
    mid = lerp(HL, HT, .5)
    for a, h, s in ((L, HL, 1), (T, HT, -1)):               # flaps, tied back at a third of the height
        tie = lerp(lerp(a, h, .42), lerp(L, T, .5), .16); foot = lerp(a, lerp(L, T, .5), .34); out = lambda p, d: (p[0] * (1 + d), p[1], p[2] * (1 + d))
        top = lerp(h, mid, .8); q = [h, out(top, .01), out(tie, .07), out(foot, .06), a, out(lerp(a, h, .42), .03)]
        tri = [(q[0], q[5], q[2]), (q[0], q[2], q[1]), (q[5], q[4], q[3]), (q[5], q[3], q[2])]
        for t in tri: m.poly(list(t) if s == 1 else list(t)[::-1], None, 30)
    m.rod((0, TOP - .02, 0), (0, 1, 0), .014, .008, 4)
    for k in range(N):                                      # ropes from each pole to its stake
        a = off + 2 * math.pi * k / N; s, c = math.sin(a), math.cos(a)
        m.rod((EAVE * s, WALL, EAVE * c), (.985 * s, .085, .985 * c), .0045, .0045, 3); m.rod((.965 * s, .04, .965 * c), (.99 * s, .12, .99 * c), .008, .01, 3)
    return m

def tree():
    """broadleaf: a trunk and one lumpy crown, fuller low down, ragged outline. Radius 1, height 1. 1400 of these stand on the plain, so it stays small."""
    m = Mesh(); rnd = random.Random(11); dark = (.31, .22)
    m.rod((.05, 0, .03), (0, .34, 0), .06, .04, 5); m.tris = [(p, [dark] * 3, c, n) for p, uv, c, n in m.tris]
    V, F = _ico(); V = [np.array(v) for v in V]; mid = {}; G = []
    def half(a, b):
        k = (min(a, b), max(a, b))
        if k not in mid: q = V[a] + V[b]; V.append(q / np.linalg.norm(q)); mid[k] = len(V) - 1
        return mid[k]
    for a, b, c in F: ab, bc, ca = half(a, b), half(b, c), half(c, a); G += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
    lumps = [(np.array(d) / np.linalg.norm(d), k) for d, k in (((1, -.1, .5), .30), ((-1, 0, .35), .26), ((.15, -.1, -1), .30), ((-.35, .5, .9), .20), ((.7, .7, -.4), .20), ((-.6, .65, -.6), .18), ((.1, 1, .1), .16))]
    P = []
    for i, v in enumerate(V):
        k = .74 + sum(h * max(0, (v @ d - .72) / .28) for d, h in lumps) + rnd.uniform(-.1, .1) + (.05 if i < 12 else -.03)
        y = v[1]; y = y * .62 if y < 0 else y; P.append((v[0] * k, .47 + y * k * .57, v[2] * k))
    for f in G:
        q = [P[i] for i in f]; n = np.mean([V[i] for i in f], 0); ax = 0 if abs(n[0]) > abs(n[2]) else 2
        if abs(n[1]) > .85: uv = [(p[0] * .7, p[2] * .7) for p in q]
        else: uv = [((p[2] if ax == 0 else p[0]) * .7 + .2 * ax, p[1] * 1.8) for p in q]
        m.poly(q, uv, 100)
    return m

def _ico():
    t = (1 + 5 ** .5) / 2; V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    n = math.sqrt(1 + t * t); return [tuple(c / n for c in v) for v in V], F

def war_drum():
    """barrel of staves, skins held by a hoop and two rows of nails, two iron ring handles. Axis y, radius .42, length .55."""
    m = Mesh(); N = 56; H = .275; r = lambda y: .42 - .062 * (y / H) ** 2 - .012
    groove = lambda k, h: 0.975 if k % 4 == 0 else 1
    ys = [-.215, -.165, -.11, -.055, 0, .055, .11, .165, .215]; m.lathe([(r(y), y) for y in ys], N, crease=9, caps=False, wob=groove)
    for s in (-1, 1):
        prof = [(r(.2) - .02, .2), (r(.215) + .014, .205), (r(.24) + .016, .24), (r(.262) + .010, .262), (r(.27) - .012, .272), (.30, .270), (.12, .275), (0, .275)]
        P = [(a, b * s) for a, b in prof]; m.lathe(P if s > 0 else P[::-1], 28, crease=35, caps=False)
        for y, n in ((.222, 28), (.248, 28)):
            for k in range(n):
                a = 2 * math.pi * (k + (.5 if y > .23 else 0)) / n; c = r(y) + .014; q = np.array([math.sin(a), 0, math.cos(a)]); u = np.array([math.cos(a), 0, -math.sin(a)]); w = np.array([0, 1, 0]); o = q * c + w * y * s; e = .0135
                ring = [tuple(o + e * (math.cos(j * math.pi / 2) * u + math.sin(j * math.pi / 2) * w)) for j in range(4)]; tip = tuple(o + q * .011)
                for j in range(4): m.poly([ring[j], ring[(j + 1) % 4], tip], None, 80)
    for s in (-1, 1):                                       # ring handles on the two sides
        c = np.array([0, 0, s * (r(0) + .012)]); R = .055
        pts = [c + np.array([R * math.sin(t), -.045 + R * math.cos(t), s * .012]) for t in [2 * math.pi * k / 10 for k in range(11)]]
        for a, b in zip(pts, pts[1:]): m.rod(a, b, .0075, .0075, 4)
        m.box((0, .012, s * (r(0) + .006)), (.03, .03, .03))
    return m

def millstone():
    """grindstone used as a drop weight: eye, raised rim round it, ten cut grooves, worn and chipped edge. Axis y, radius .62, thickness .3."""
    m = Mesh(); N = 40; rnd = random.Random(3); chip = [1 - (rnd.random() ** 5) * .07 for _ in range(N)]; wear = [rnd.uniform(-.006, .006) for _ in range(N)]
    at = lambda r, h, k: (r * math.sin(2 * math.pi * k / N), h, r * math.cos(2 * math.pi * k / N))
    side = [(.60, -.128), (.62, -.098), (.62, .0), (.62, .098), (.60, .128)]
    rows = [[at(r * chip[k % N] + (0 if r < .61 else wear[k % N] - .006), h, k) for k in range(N + 1)] for r, h in side]; m.grid(rows, None, 32, True)
    for s in (-1, 1):
        def y(r, k): g = k % 4 == 0 and .2 < r < .6; return s * ((.15 if r < .2 else .137 if r < .59 else .128) - (.017 if g else 0))
        rad = [.075, .185, .205, .56, .60]; R = [[at(r * (chip[k % N] if r > .55 else 1), y(r, k), k) for k in range(N + 1)] for r in rad]; m.grid(R, None, 18, s < 0)
    m.grid([[at(.075, -.15, k) for k in range(N + 1)], [at(.075, .15, k) for k in range(N + 1)]], None, 30, False, DARK)
    return m

def _slope(m, P, UV, under, edge=.0):
    m.grid(P, UV, 30); 

def roof_gable():
    """two sagging slopes with real thickness, a ridge with raised ends, boards on the gable ends. Base 1 x 1 at y = 0, height 1. Used for tile, thatch and planks."""
    m = Mesh(); RID, TH = .90, .075; NX, NY = 4, 4
    dip = lambda x: -.028 * (1 - (2 * x) ** 2)              # the ridge line of an old house hangs a little
    hgt = lambda t: .045 + (RID - .045) * (t * .82 + .18 * t * t)            # t: 0 eave .. 1 ridge, slightly hollow
    for s in (-1, 1):
        P = [[(-.5 + i / NX, hgt(j / NY) + dip(-.5 + i / NX) * j / NY, s * .5 * (1 - j / NY)) for i in range(NX + 1)] for j in range(NY + 1)]
        U = [[(i / NX, j / NY * RID) for i in range(NX + 1)] for j in range(NY + 1)]; m.grid(P, U, 30, s < 0)
        low = [(x, y - TH, z * .985) for x, y, z in P[0]]; f = [(i / NX, .0) for i in range(NX + 1)]; g = [(i / NX, .05) for i in range(NX + 1)]
        m.grid([low, P[0]], [f, g], 20, s < 0); m.grid([[(x, 0.0, s * .40) for x, _, _ in P[0]], low], None, 10, s < 0, DARK)
        for e in (-1, 1):                                  # thickness of the roof seen from the gable end
            k = 0 if e < 0 else NX; A = [r[k] for r in P]; B = [(x, y - TH * 1.25, z) for x, y, z in A]; u = lambda p: (p[2] + .5, p[1])
            for j in range(NY): q = [A[j], A[j + 1], B[j + 1], B[j]]; q = q if s * e < 0 else q[::-1]; m.poly(q, [u(p) for p in q], 20)
    for e in (-1, 1):                                      # gable wall, set back under the roof
        x = e * .465; Z = [(s_ * .5 * (1 - j / NY), hgt(j / NY) - .03) for s_, js in ((1, range(1, NY + 1)), (-1, range(NY - 1, 0, -1))) for j in js]; Z = [(z, y + dip(x) * (1 - abs(z) * 2)) for z, y in Z]
        for (za, ya), (zb, yb) in zip(Z, Z[1:]): q = [(x, 0, za), (x, 0, zb), (x, yb, zb), (x, ya, za)]; m.poly(q if e > 0 else q[::-1], [(p[2] + .5, p[1]) for p in q], 20)
    xs = [-.5, -.44, -.2, .2, .44, .5]; top = [1, .955, .925, .925, .955, 1]; W = .026
    for s in (-1, 1): m.grid([[(x, RID - .05 + dip(x), s * W * 1.5) for x in xs], [(x, t + dip(x) * .5, s * W) for x, t in zip(xs, top)]], [[(x + .5, .0) for x in xs], [(x + .5, .06) for x in xs]], 30, s < 0)
    m.grid([[(x, t + dip(x) * .5, W) for x, t in zip(xs, top)], [(x, t + dip(x) * .5, -W) for x, t in zip(xs, top)]], [[(x + .5, .06) for x in xs], [(x + .5, .09) for x in xs]], 30, False)
    for e in (-1, 1): q = [(e * .5, RID - .05, W * 1.5), (e * .5, RID - .05, -W * 1.5), (e * .5, 1, -W), (e * .5, 1, W)]; m.poly(q if e > 0 else q[::-1], None, 20)
    return m

def roof_hip():
    """gate-tower hip roof: hollow slopes, corners that lift, main ridge with upright end tiles, four hip ridges, thick eaves with rafter ends. Base +-.7071, height 1."""
    m = Mesh(); C = .70711; RX = .30; RID = .86; N = 10; NY = 6; TH = .05
    lift = lambda u: .085 * abs(u) ** 5; prof = lambda t: .07 + (RID - .07) * (.62 * t + .38 * t * t)
    def pt(side, u, t):                                    # side 0/2: long slopes (+z/-z), 1/3: ends (+x/-x); u -1..1 along the eave, t 0 eave..1 ridge
        y = prof(t) + lift(u) * (1 - t) ** 3
        if side in (0, 2): s = 1 if side == 0 else -1; return (s * u * (C + (RX - C) * t), y, s * C * (1 - t))
        s = 1 if side == 1 else -1; return (s * (C + (RX - C) * t), y, -s * u * C * (1 - t))
    for side in range(4):
        P = [[pt(side, -1 + 2 * i / N, j / NY) for i in range(N + 1)] for j in range(NY + 1)]
        U = [[((p[0] if side % 2 == 0 else p[2]) * .95, j / NY * .72) for p in r] for j, r in enumerate(P)]; m.grid(P, U, 30)
        low = [(x * .992, y - TH, z * .992) for x, y, z in P[0]]; inn = [(x * .80, .02, z * .80) for x, y, z in P[0]]
        m.grid([low, P[0]], [[(q[0], 0) for q in U[0]], [(q[0], .04) for q in U[0]]], 20); m.grid([inn, low], None, 10, False, DARK)
        for i in range(1, 24):                             # rafter ends under the eave
            u = -1 + 2 * i / 24; p = pt(side, u, 0); q = pt(side, u, .1); d = (0, 0) ; a = (p[0] * .985, p[1] - TH - .012, p[2] * .985); b = (p[0] * .84 if side % 2 else p[0], .045, p[2] if side % 2 else p[2] * .84); m.rod(b, a, .010, .010, 4)
    def bar(P, w, h, up=None):                             # ridge of square section following points P
        P = [np.array(p, float) for p in P]; rows = [[], [], [], []]
        for i, p in enumerate(P):
            d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; n = np.array([-d[2], 0, d[0]]); n /= np.linalg.norm(n); k = h[i] if isinstance(h, list) else h
            for r, q in zip(rows, (p + n * w * 1.25 - [0, .02, 0], p + n * w + [0, k, 0], p - n * w + [0, k, 0], p - n * w * 1.25 - [0, .02, 0])): r.append(tuple(q))
        uv = [[(i / 3, v) for i in range(len(P))] for v in (0, .05, .08, .13)]; m.grid(rows, uv, 30, True)
        a = [r[0] for r in rows]; b = [r[-1] for r in rows]; m.poly(a, None, 20); m.poly(b[::-1], None, 20)
    for sx in (-1, 1):
        for sz in (-1, 1):
            side = 0 if sz > 0 else 2; u = sx * sz; pts = [pt(side, u, t) for t in (0, .12, .3, .5, .75, 1)]; bar(pts, .013, [.07, .045, .038, .038, .038, .038])
    bar([(x, RID, 0) for x in (-RX - .035, -RX + .02, -.12, .12, RX - .02, RX + .035)], .018, [.14, .085, .06, .06, .085, .14])
    return m

if __name__ == '__main__':
    for n in sys.argv[1:] or ['tent', 'tree', 'war_drum', 'millstone', 'roof_gable', 'roof_hip']: globals()[n]().save(os.path.join(OUT, n + '.glb'), n)
