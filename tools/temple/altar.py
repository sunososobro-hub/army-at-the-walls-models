"""Gold ingot, three-legged bronze burner and lotus lamp, second round (#304), low-poly. python3 tools/temple/altar.py [name ...]
Same nodes, materials and box as before (tools/siege/temple_more.py made the first round and still does the writing); a colour that was not there gets a node of its own."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../siege'))
import temple_more
from festival import Kit, V, cos, mix, pi, sin, unit
from lighting import polar
from lighting_more import CHAR, write
temple_more.NEW.update({'gold_ingot': ('body_2',), 'lotus_lamp': ('body_2',)})

def gold_ingot():
    """a boat on an oval foot: the sides swell, the ends sweep up to round tips, a dome sits in a groove; the character for luck stands out on both sides"""
    K = Kit(); G, D = ('body_1', 0), ('body_2', '9a6416'); n = 18; T = [pi / 2 + 2 * pi * k / n for k in range(n + 1)]
    rim = lambda a: .076 + .084 * abs(sin(a)) ** 3
    def hull(a, t):
        """t = 0 at the foot, 1 at the rim"""
        s = abs(sin(a)); w = sin(t * pi / 2); return V(mix(.098, .234, mix(t, w, .35)) * sin(a), rim(a) * (t ** (1 + .25 * s)), mix(.046, .08, w ** .8) * cos(a))
    rows = [[hull(a, t) for a in T] for t in (0, .33, .7, 1)]
    K(*G).grid([[tuple(p) for p in r] for r in rows], None, 60, True); K.face(G, rows[0][:n], (0, -1, 0))
    lip = [V(.216 * sin(a), rim(a) - .001, .066 * cos(a)) for a in T]; low = [V(.108 * sin(a), .056, .055 * cos(a)) for a in T]
    K(*G).grid([[tuple(p) for p in r] for r in (rows[-1], lip)], None, 30, True); K(*G).grid([[tuple(p) for p in r] for r in (lip, low)], None, 60, True)
    dome = [[V(.108 * c * sin(a), .056 + .088 * s, .055 * c * cos(a)) for a in T] for c, s in ((1, 0), (.86, .56), (.5, .88))]
    K(*G).grid([[tuple(p) for p in r] for r in dome], None, 80, True)
    for k in range(n): K.face(G, [dome[-1][k], dome[-1][k + 1], V(0, .144, 0)], (0, 1, 0), 80)
    def on(x, y, side):
        t = y / .076; w = sin(t * pi / 2); A = mix(.098, .234, mix(t, w, .35)); return V(x * side, y, side * (mix(.046, .08, w ** .8) * (1 - (x / A) ** 2) ** .5 + .0022))
    for side in (1, -1):
        for s in CHAR['吉']:
            P = [(V(s[i], s[i + 1]), s[i + 2] / 2) for i in range(0, len(s), 3)]
            for (a, wa), (b, wb) in zip(P, P[1:]):
                d = unit(b - a); m = V(-d[1], d[0]); K.face(D, [on(p[0] * .036, .04 + p[1] * .029, side) for p in (a - m * wa, b - m * wb, b + m * wb, a + m * wa)], (0, 0, side), 75)
    return K

def incense_burner_bronze():
    """fat beast legs with a lion mask at the root, a fret band between two gold lines on the shoulder, 平安 (peace) on the front and 大吉 (great luck) on the back"""
    K = Kit(); B, D, A, S, G = ('body_1', 0), ('body_2', 0), ('body_3', 0), ('body_4', 0), ('body_5', 'd9a441'); n = 16
    P = [(0, .42), (.14, .425), (.245, .475), (.308, .56), (.32, .65), (.296, .735), (.262, .79), (.262, .815), (.318, .845), (.318, .882), (.274, .885), (.27, .845)]; K(*B).lathe(P, n, crease=42, caps=False)
    R = lambda y: float(np.interp(y, [p[1] for p in P[1:7]], [p[0] for p in P[1:7]]))
    for c, x in (('平', -.09), ('安', .09)): write(K, G, c, x, .607, .07, R, .007, 0, 0, .08)
    for c, x in (('大', -.155), ('吉', .155)): write(K, G, c, x, .607, .066, R, .007, pi, 0, .12)
    on = lambda a, y, z=.006: polar(R(y) + z, a, y)
    for y in (.703, .772): K(*G).lathe([(R(y - .005) + .004, y - .005), (R(y + .005) + .004, y + .005)], n, crease=75, caps=False)
    for k in range(n // 2 * 2):                                                                                                # fret: one square hook per side of the body
        a0 = 2 * pi * k / n; w = 2 * pi / n
        for x0, y0, x1, y1 in ((.10, .718, .22, .758), (.22, .748, .86, .758), (.74, .728, .86, .748), (.42, .728, .74, .738)):
            f = lambda x, y: mix(on(a0, y), on(a0 + w, y), x); q = [f(x0, y0), f(x1, y0), f(x1, y1), f(x0, y1)]; K.face(G, q, polar(1, a0 + w / 2, 0), 75)
    K(*D).lathe([(.274, .845), (.2, .862)], n, crease=60, caps=False); K(*A).lathe([(.212, .857), (.13, .896), (0, .914)], n, crease=70, caps=False)
    for k in range(3):
        a = pi / 3 + 2 * pi * k / 3; o, s = polar(1, a, 0), V(cos(a), 0, -sin(a)); at = lambda r, y, x=0: o * r + V(0, y, 0) + s * x
        K.tube(B, [at(.25, .62), at(.262, .55), at(.268, .455), at(.258, .32), at(.242, .19), at(.247, .07)], [.045, .075, .07, .048, .036, .042], 6, 75, False)
        K.tube(B, [at(.205, .037), at(.265, .037), at(.312, .022)], [.04, .052, .032], 6, 75, True, .7)
        K.blob(B, at(.330, .49), (.036, .026, .028), 6, 2, o, 0, 90)                                                           # muzzle
        for x in (1, -1):
            K.tooth(G, at(.329, .535, x * .028), .014, at(.345, .533, x * .028))                                            # eyes
            K.tuft(B, at(.33, .556, x * .01), at(.335, .605, x * .08), .016, .7, (0, 1, 0), o * .012)                         # brow sweeping up into a horn
            K.face(G, [at(.348, .474, x * .01), at(.346, .474, x * .027), at(.35, .438, x * .018)], o)                                                # fangs
    for s in (1, -1): K.tube(B, [(s * .284, .868, -.07), (s * .318, .935, -.09), (s * .338, .995, -.066), (s * .343, 1.016, 0), (s * .338, .995, .066), (s * .318, .935, .09), (s * .284, .868, .07)], .024, 4, 60, False, 1, (1, 0, 0))
    rng = np.random.default_rng(4)
    for x, z, h in ((-.08, 0, 1.2), (-.04, .012, 1.17), (0, -.012, 1.21), (.04, .01, 1.185), (.08, 0, 1.16), (-.13, -.07, 1.02), (.11, .08, .98), (.02, -.1, 1.06)):
        t = rng.normal(0, .012, 2); K.tube(S, [(x, .87, z), (x + t[0], h, z + t[1])], .0065, 3, 130, False)
    return K

def lotus_lamp():
    """three open rings of folded petals with tips turned out, on a round lotus leaf; a seed pod holds a small candle"""
    K = Kit(); P, F, B, C = ('petals_1', 0), ('flame_1', 0), ('body_1', 0), ('body_2', 'f4e7c6')
    def petal(a, w, path, cup):
        """path: (radius, height, width share) root to tip; the two halves meet in a sharp fold, so each petal shows a light and a dark half"""
        o, s = V(sin(a), 0, cos(a)), V(cos(a), 0, -sin(a)); pts = [o * r + V(0, y, 0) for r, y, _ in path]; rows = []
        for i, (r, y, k) in enumerate(path):
            d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); m = np.cross(s, d); m = m if m @ V(o[0], -.6, o[2]) > 0 else -m; rows.append((pts[i], s * w * k, m, k))
        for t in (1, -1):
            Q = [[p - u - m * cup * k, p + m * .003 * t, p + u - m * cup * k] for p, u, m, k in rows]
            for i in range(len(Q) - 1):
                N = (rows[i][2] + rows[i + 1][2]) * t
                for j in (0, 1): K.face(P, [Q[i][j], Q[i][j + 1], Q[i + 1][1]] if i == len(Q) - 2 else [Q[i][j], Q[i][j + 1], Q[i + 1][j + 1], Q[i + 1][j]], N, 32)
    for k in range(8): petal(2 * pi * k / 8, .078, [(.05, .03, .35), (.135, .046, .85), (.195, .088, 1), (.228, .142, .62), (.245, .175, 0)], .03)
    for k in range(8): petal(2 * pi * (k + .5) / 8, .066, [(.04, .04, .4), (.105, .08, .9), (.145, .145, 1), (.166, .205, .6), (.184, .24, 0)], .03)
    for k in range(6): petal(2 * pi * (k + .25) / 6, .056, [(.03, .06, .5), (.07, .12, 1), (.092, .195, .95), (.102, .25, .5), (.116, .284, 0)], .026)
    n = 18; edge = [polar(.212 + .012 * cos(3 * a), a, .02 + .012 * cos(k * pi)) for k in range(n) for a in [2 * pi * k / n]]; mid = [polar(.12, 2 * pi * k / n, .026) for k in range(n)]
    for k in range(n):                                                                                                         # leaf: every second vein raised
        j = (k + 1) % n; K.face(B, [mid[k], mid[j], edge[j], edge[k]], (0, 1, 0), 12); K.face(B, [mid[k], mid[j], V(0, .03, 0)], (0, 1, 0), 30); K.face(B, [V(0, 0, 0), edge[j], edge[k]], (0, -1, 0), 40)
    K(*B).lathe([(.05, .012), (.03, .06), (.034, .13), (.06, .205), (.062, .222), (.02, .226)], 9, crease=40, caps=False)
    K(*C).lathe([(.024, .215), (.024, .288), (.019, .296), (0, .29)], 8, crease=40, caps=False)
    K(*F).lathe([(0, .296), (.016, .308), (.025, .333), (.019, .368), (.008, .404), (0, .432)], 8, crease=80, caps=False)
    return K

ALL = {f.__name__: f for f in (gold_ingot, incense_burner_bronze, lotus_lamp)}
if __name__ == '__main__':
    for k in sys.argv[1:] or ALL: temple_more.save(ALL[k](), k)
