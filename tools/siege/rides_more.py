"""Scooter, Christmas boat, small ferry, second round (#317), low-poly. python3 tools/siege/rides_more.py [name ...]
Same nodes, materials and box as the files on the shelf. The boat's `light_1` (bulbs and star, lit by the game) is copied byte for byte; bulbs sit at x +-.9, y 1.10, every .55 along z. Front is +z."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import flyers, rides
from festival import V, cos, mix, pi, rad, sin, step, unit
from rides import Ride
from flyers import Craft

rides.COL.update(chrome='d3d6d8', groove='1f1f22', ivory='efe6d2', dial='f4f1e6', w0='8a6844', w1='775737', w2='5c422a', w3='4a3423', seam='33241a', band='a8322a', deck0='9a7850', deck1='866440', deck2='907048',
                 ring_r='c8372e', ring_w='f0ece0', rope='c9b184', lamp='d8412f', glow='ffd98a')
flyers.RAW.update(pane=(65535, 45500, 19500), garland=(2600, 17500, 4600), garland2=(4300, 24500, 7000), bow=(50500, 3000, 1900), box1=(47000, 3300, 2400), box2=(3300, 23500, 8200), box3=(60000, 44000, 9000), ribbon=(63000, 55500, 38000), snow2=(48500, 53500, 60000))

class Soft(Ride):
    skin = Craft.skin
def flat_ring(K, col, c, n, r0, r1, k, lift=.0, ref=(0, 1, 0)):
    """wreath or life ring lying on a wall: outer and inner slope around a raised middle; col(i) per piece"""
    n = unit(n); u = unit(np.cross(ref, n)); v = np.cross(n, u); c = V(*c); at = lambda r, i, h: c + r * (cos(2 * pi * i / k) * u + sin(2 * pi * i / k) * v) + n * h; m = (r0 + r1) / 2
    for i in range(k):
        for a, b, ha, hb in ((r1, m, 0, lift), (m, r0, lift, 0)):
            q = [at(a, i, ha), at(a, i + 1, ha), at(b, i + 1, hb), at(b, i, hb)]; K.face((col(i),), q, n, 50)

def scooter():
    K = Soft(); WZ, HY, n = .62, .24, 14
    for z in (WZ, -WZ):
        P = [[(x, HY + r * cos(2 * pi * i / n), z + r * sin(2 * pi * i / n)) for i in range(n + 1)] for r, x in ((.166, -.046), (.218, -.056), (.24, 0), (.218, .056), (.166, .046))]
        for a in range(4):
            for i in range(n):
                q = [V(*P[a][i]), V(*P[a][i + 1]), V(*P[a + 1][i + 1]), V(*P[a + 1][i])]; t = 2 * pi * (i + .5) / n; mid = V(0, HY + .19 * cos(t), z + .19 * sin(t)); K.face(('black',), q, sum(q) / 4 - mid, 50)
        hub = .034 if z > 0 else .062
        for s in (-1, 1):
            at = lambda r, a, o=0: V(s * (hub + (.046 - hub) * r / .166 + o), HY + r * cos(a), z + r * sin(a))
            for i in range(n): a, b = 2 * pi * i / n, 2 * pi * (i + 1) / n; K.face(('steel',), [at(.166, a), at(.166, b), at(0, 0)], (s, 0, 0), 20)
            for k in range(5): a = 2 * pi * k / 5; K.face(('groove',), [at(.062, a - .22, .002), at(.062, a + .22, .002), at(.142, a + .44, .002), at(.142, a - .44, .002)], (s, 0, 0))
            K.face(('chrome',), [at(.036, 2 * pi * k / 5, .012) for k in range(5)], (s, 0, 0))
    # front mudguard: rounded roof over the wheel with a chrome lip at the tail
    A = [rad(a) for a in (-53, -32, -9, 14, 37, 60)]; g = [[(x, HY + (.262 + d) * cos(a), WZ + (.262 + d) * sin(a)) for x, d in ((-.080, -.062), (-.060, .004), (0, .022), (.060, .004), (.080, -.062))] for a in A]
    c = [V(0, HY + .12 * cos(a), WZ + .12 * sin(a)) for a in A]; K.sheet(('red',), g, c, 75)
    for i in range(5): K.face(('groove',), [V(*g[i][0]), V(*g[i][4]), V(*g[i + 1][4]), V(*g[i + 1][0])], c[i] - V(*g[i][0]))
    for s in (-1, 1): K.tube(('chrome',), [(s * .074, HY, WZ), (s * .070, .50, .53)], .017, 4, cap=False)
    # leg shield: one swelling form from the floor to the neck, wide at the knees, thin edges, cream line down the edge
    X = (-1, -.90, -.5, 0, .5, .90, 1); B = (1, .68, .2, 0, .2, .68, 1)
    def ring(y, w, front, back, bow): return [(x * w, y, front - f * bow) for x, f in zip(X, B)] + [(x * w, y, back) for x in (.8, -.8)]
    R = [ring(.285, .135, .425, .355, .03), ring(.40, .194, .467, .381, .07), ring(.62, .205, .505, .428, .070), ring(.75, .180, .505, .442, .058), ring(.85, .125, .495, .436, .050), ring(.905, .082, .485, .42, .04)]
    K.skin(R, [(0, r[0][1], (r[3][2] + r[-1][2]) / 2) for r in R], lambda i, j: 'ivory' if j in (0, 5) and 0 < i < 4 else 'mat' if j == 7 and i < 4 else 'red', 50); K.face(('red',), R[0], (0, -1, 0))
    # horn grille and side lamps on the shield, glove box and key hole on the rider's side
    for k in range(3): y = .575 + k * .032; K.face(('groove',), [V(-.045, y, .508), V(.045, y, .508), V(.045, y + .015, .510), V(-.045, y + .015, .510)], (0, 0, 1))
    for s in (-1, 1): K.face(('amber',), [V(s * .148, .695, .478), V(s * .092, .705, .505), V(s * .088, .752, .505), V(s * .140, .738, .478)], (s * .4, 0, 1))
    K.face(('groove',), [V(-.10, .60, .420), V(.10, .60, .420), V(.095, .72, .434), V(-.095, .72, .434)], (0, 0, -1)); K.face(('grey',), [V(-.092, .61, .416), V(.092, .61, .416), V(.088, .712, .430), V(-.088, .712, .430)], (0, 0, -1)); K.face(('chrome',), [V(.016 * cos(pi * k / 3), .765 + .016 * sin(pi * k / 3), .436) for k in range(6)], (0, 0, -1))
    # handlebar cowl, lamp in a chrome ring, dial facing the rider
    o = lambda z, y, w, h: [(w * x, y + h * v, z) for x, v in ((-.55, -1), (.55, -1), (.95, -.4), (1, .25), (.62, .85), (0, 1), (-.62, .85), (-1, .25), (-.95, -.4))]
    K.loft('red', [o(.385, .925, .070, .040), o(.45, .935, .115, .070), o(.535, .928, .108, .072), o(.563, .925, .090, .063)], (0, 0), 60); K.loft('chrome', [o(.560, .925, .090, .063), o(.574, .925, .074, .052)], (0, 0), 20); K.loft('cream', [o(.572, .925, .072, .050), o(.594, .923, .050, .034)], (0, 1), 60)
    K.face(('dark',), o(.385, .925, .070, .040), (0, .3, -1)); K.face(('dial',), [V(.040 * cos(2 * pi * k / 6), .928 + .026 * sin(2 * pi * k / 6), .382) for k in range(6)], (0, 0, -1))
    for s in (-1, 1):
        K.tube(('chrome',), [(s * .09, .94, .455), (s * .19, .95, .44)], .014, 4, cap=False); K.tube(('dark',), [(s * .18, .95, .442), (s * .31, .945, .405)], .022, 5, cap=False); K.face(('dark',), [V(s * .3104, .945 + .022 * cos(2 * pi * i / 5), .405 + .022 * sin(2 * pi * i / 5)) for i in range(5)], (s, 0, 0))
        K.slat('chrome', (s * .15, .945, .49), (s * .29, .94, .455), (0, 1, 0), .009); K.slat('chrome', (s * .17, .95, .445), (s * .235, 1.0, .44), (.6, -.8 * s, 0), .008)
        m = [(s * .235 + .052 * cos(a), 1.022 + .034 * sin(a)) for a in [2 * pi * i / 6 for i in range(6)]]; K.loft('dark', [[(x, y, .436) for x, y in m], [(mix(s * .235, x, .7), mix(1.022, y, .7), .466) for x, y in m]], (0, 1), 40); K.face(('chrome',), [V(x, y, .436) for x, y in m], (0, 0, -1))
    # floor: red sill with a cream line, black mat with three ribs
    f = lambda z, w, y0, y1: [(-w * .9, y1, z), (w * .9, y1, z), (w, y1 - .022, z), (w, y1 - .045, z), (w * .86, y0, z), (-w * .86, y0, z), (-w, y1 - .045, z), (-w, y1 - .022, z)]
    K.skin([f(.405, .150, .275, .335), f(.18, .180, .25, .33), f(-.13, .190, .25, .33)], [(0, .29, z) for z in (.4, .18, -.13)], lambda i, j: 'ivory' if j in (2, 6) else 'groove' if j == 4 else 'red', 40); K.face(('red',), f(.405, .150, .275, .335), (0, 0, 1)); K.face(('red',), f(-.13, .190, .25, .33), (0, 0, -1)); K.face(('mat',), [V(-.125, .338, .37), V(.125, .338, .37), V(.155, .334, .04), V(-.155, .334, .04)], (0, 1, 0))
    for z in (.31, .22, .13): w = .125 + (.37 - z) * .08; K.face(('grey',), [V(-w, .3405, z), V(w, .3405, z), V(w, .3405, z - .03), V(-w, .3405, z - .03)], (0, 1, 0))
    # body: round shoulders, belly swelling over the engine, tail kicked up; a chrome line runs back and up along the side
    def b(z, w, y0, y1, t=.55): ym = mix(y0, y1, t); return [(w * .66, y1, z), (w * .93, mix(ym, y1, .72), z), (w, ym + .013, z), (w, ym - .013, z), (w * .95, mix(y0, ym, .42), z), (w * .70, y0, z)] + [(-x, y, z) for x, y, z in ((w * .70, y0, z), (w * .95, mix(y0, ym, .42), z), (w, ym - .013, z), (w, ym + .013, z), (w * .93, mix(ym, y1, .72), z), (w * .66, y1, z))]
    Q = [b(.035, .120, .315, .625, .45), b(-.05, .170, .30, .665, .47), b(-.34, .206, .395, .685, .54), b(-.52, .188, .455, .698, .58), b(-.66, .150, .525, .710, .60), b(-.755, .100, .590, .716, .56)]
    K.skin(Q, [(0, mix(q[5][1], q[0][1], .5), q[0][2]) for q in Q], lambda i, j: None if j == 11 and 0 < i < 3 else 'groove' if j == 5 else 'chrome' if j in (2, 8) else 'red', 60); K.face(('red',), Q[0], (0, 0, 1)); K.face(('red',), Q[-1], (0, 0, -1))
    # seat: driver low, passenger a step up, cream piping under it
    q = lambda z, w, y, h: [(-w, y, z), (-w * 1.0, y + h * .55, z), (-w * .72, y + h * .95, z), (0, y + h, z), (w * .72, y + h * .95, z), (w * 1.0, y + h * .55, z), (w, y, z)]
    S = [q(.060, .080, .632, .035), q(.015, .118, .645, .075), q(-.12, .152, .668, .082), q(-.265, .162, .676, .078), q(-.325, .158, .680, .118), q(-.55, .126, .697, .108), q(-.62, .085, .704, .055)]
    K.skin(S, [(0, s[0][1] - .02, s[0][2]) for s in S], lambda i, j: 'black', 55, False); K.face(('black',), S[0], (0, 0, 1)); K.face(('black',), S[-1], (0, 0, -1))
    for s in (-1, 1): K.skin([[(s * (abs(r[0][0]) + .004), r[0][1] - .006, r[0][2]), (s * (abs(r[0][0]) + .004), r[0][1] + .012, r[0][2])] for r in S[1:6]], [(0, .67, r[0][2]) for r in S[1:6]], lambda i, j: 'ivory', 60, False)
    # grab rail, tail lamp, winkers, plate on its flap
    K.tube(('chrome',), [(-.125, .70, -.50), (-.105, .755, -.735), (.105, .755, -.735), (.125, .70, -.50)], .014, 4, cap=False)
    K.loft('tail', [[(-.082, .61, -.745), (.082, .61, -.745), (.074, .685, -.745), (-.074, .685, -.745)], [(-.060, .622, -.792), (.060, .622, -.792), (.055, .672, -.785), (-.055, .672, -.785)]], (0, 1), 30)
    for s in (-1, 1): K.face(('amber',), [V(s * .084, .615, -.768), V(s * .132, .628, -.725), V(s * .130, .668, -.722), V(s * .080, .670, -.764)], (s * .5, 0, -1))
    for col, P, d in (('dark', ((.060, .60, -.735), (.078, .37, -.845)), .0), ('plate', ((.082, .552, -.768), (.082, .457, -.816)), .0)):
        q = [V(-P[0][0], *P[0][1:]), V(*P[0]), V(*P[1]), V(-P[1][0], *P[1][1:])]; K.face((col,), q, (0, .4, -1)); K.face(('dark',), q, (0, -.4, 1))
    # engine case on the left with a round cover, silencer with a heat shield on the right, rear spring, stand
    K.loft('grey', [[(.062, y, z), (.122, y, z), (.128, y + h * .6, z), (.10, y + h, z), (.062, y + h, z)] for z, y, h in ((-.08, .215, .13), (-.24, .165, .19), (-.44, .165, .17), (-.70, .195, .09))], (1, 1), 40)
    K.face(('steel',), [V(.1295, .255 + .058 * cos(2 * pi * k / 8), -.27 + .058 * sin(2 * pi * k / 8)) for k in range(8)], (1, 0, 0))
    K.tube(('steel',), [(-.10, .20, -.12), (-.125, .22, -.40)], .02, 4, cap=False); K.tube(('grey',), [(-.128, .222, -.38), (-.130, .235, -.46), (-.133, .275, -.765)], [.030, .050, .052], 7); K.face(('chrome',), [V(-.186, .225, -.48), V(-.186, .275, -.48), V(-.188, .305, -.72), V(-.188, .255, -.72)], (-1, 0, 0))
    K.tube(('chrome',), [(.115, .25, -.60), (.115, .50, -.54)], .022, 4, cap=False); K.tube(('dark',), [(.10, .22, -.02), (.165, .02, -.10)], .011, 3)
    def shade(p, nrm, c):
        if c in ('red', 'ivory'): return (.62 + .38 * step(.24, .56, p[1])) * (1.10 if nrm[1] > .6 else 1)
        return 1 if c != 'black' or p[1] < .5 else 1 + .7 * max(0, nrm[1]) ** 2
    return K, lambda: K.save('vehicles/scooter', shade)

def ferry_small():
    K = Soft(); Z = [-2.42, -1.9, -1.1, -.2, .7, 1.35, 1.9, 2.25, 2.425]
    W = [.68, .79, .86, .88, .83, .70, .47, .22, .03]; G = [1.24, 1.18, 1.14, 1.12, 1.14, 1.20, 1.30, 1.39, 1.44]; Y0 = [.22, .08, 0, 0, .02, .10, .30, .60, .92]; D, T = .92, .06
    # clinker hull: four boards a side, each lapping over the one below
    prof = [(1.0, 1.0), (.985, .76), (.93, .52), (.76, .28), (0, 0)]; lap = .028
    def pt(i, k, o=0): x, t = prof[k]; return (x * W[i] + o * min(1, W[i] * 4), mix(Y0[i], G[i], t), Z[i])
    for s in (-1, 1):
        for k, col in enumerate(('w0', 'w1', 'w2', 'w3')):
            for i in range(8):
                m = V(0, .9, (Z[i] + Z[i + 1]) / 2); fl = lambda p: V(s * p[0], p[1], p[2]); o = lap if k < 2 else 0; q = [fl(pt(i, k)), fl(pt(i + 1, k)), fl(pt(i + 1, k + 1, o)), fl(pt(i, k + 1, o))]; K.face((col,), q, sum(q) / 4 - m, 35)
                if k < 2: q = [fl(pt(i, k + 1, o)), fl(pt(i + 1, k + 1, o)), fl(pt(i + 1, k + 1)), fl(pt(i, k + 1))]; K.face(('seam',), q, (0, -1, 0), 5)
    S = [pt(0, 0), pt(0, 1, lap), pt(0, 2, lap), pt(0, 3), pt(0, 4)]; K.face(('w2',), S + [(-x, y, z) for x, y, z in S[-2::-1]], (0, 0, -1)); K.face(('band',), [V(-.33, 1.03, -2.424), V(.33, 1.03, -2.424), V(.33, .89, -2.424), V(-.33, .89, -2.424)], (0, 0, -1))
    # red line under the rail
    for s in (-1, 1): K.skin([[(s * (mix(1, .985, .25) * W[i] + .006), mix(G[i], mix(Y0[i], G[i], .76), .25), Z[i]), (s * (mix(1, .985, .52) * W[i] + .006 + lap * .5 * min(1, W[i] * 4)), mix(G[i], mix(Y0[i], G[i], .76), .55), Z[i])] for i in range(9)], [(0, .9, z) for z in Z], lambda i, j: 'band', 50, False)
    # inside: walls and a planked deck at the old height
    for i in range(6):
        for s in (-1, 1): K.face(('w2',), [V(s * (W[i] - T), G[i], Z[i]), V(s * (W[i + 1] - T), G[i + 1], Z[i + 1]), V(s * (W[i + 1] - T - .03), D, Z[i + 1]), V(s * (W[i] - T - .03), D, Z[i])], (-s, 0, 0), 50)
    e = [W[i] - T - .02 for i in range(7)]
    for i in range(6):
        for k in range(5): a, b = -1 + k * .4, -.6 + k * .4; K.face((('deck0', 'deck1', 'deck2')[(k + (i > 2)) % 3],), [V(a * e[i], D, Z[i]), V(b * e[i], D, Z[i]), V(b * e[i + 1], D, Z[i + 1]), V(a * e[i + 1], D, Z[i + 1])], (0, 1, 0), 10)
    K.face(('w2',), [V(-W[0] + T, G[0], Z[0] + .02), V(W[0] - T, G[0], Z[0] + .02), V(W[0] - T, D, Z[0] + .02), V(-W[0] + T, D, Z[0] + .02)], (0, 0, 1))
    F = lambda i: [V(-W[i] + .02, G[i] - .03, Z[i]), V(W[i] - .02, G[i] - .03, Z[i])]
    K.face(('w2',), [F(6)[0], F(6)[1], V(e[6], D, Z[6]), V(-e[6], D, Z[6])], (0, 0, -1)); K.face(('deck0',), [*F(6), *F(7)[::-1]], (0, 1, 0)); K.face(('deck2',), [*F(7), V(0, G[8] - .03, Z[8])], (0, 1, 0))
    for s in (-1, 1):
        r = [[(s * (w - T - .01), g - .02, z), (s * (w - T), g + .045, z), (s * (w + .035), g + .045, z), (s * (w + .035), g - .045, z)] for w, g, z in zip(W[:8], G, Z)] + [[(s * -.0, G[8] - .02, Z[8] - .01), (s * -.0, G[8] + .045, Z[8] - .01), (s * .03, G[8] + .045, Z[8]), (s * .03, G[8] - .045, Z[8])]]
        K.sheet(('plank',), r, [(V(s * (W[i] - .02), G[i] - .06, Z[i]) + V(s * (W[i + 1] - .02), G[i + 1] - .06, Z[i + 1])) / 2 for i in range(8)] + [V(0, 1.4, 2.4)], 35)
    K.cube('plank', (-.70, G[0] - .045, -2.425), (.70, G[0] + .05, -2.34), 'xX'); K.tube(('trim',), [(0, .90, 2.43), (0, 1.52, 2.43)], [.026, .042], 5)
    # benches: two boards each on two legs
    for z0, z1 in ((.03, .52), (-1.68, -1.17)):
        m = (z0 + z1) / 2
        K.cube('deck0', (-.69, 1.07, z0), (.69, 1.13, m - .012), 'xXy'); K.cube('plank', (-.69, 1.07, m + .012), (.69, 1.13, z1), 'xXy')
        for x in (-.42, .42): K.cube('w1', (x - .04, D, z0 + .07), (x + .04, 1.07, z1 - .07), 'yY' + ('X' if x < 0 else 'x'))
    # canopy: posts, side beams, arched red cloth between gold hems, scalloped edge
    for x in (-.65, .65):
        for z in (.075, -1.825): K.tube(('w1',), [(x, D, z), (x, 2.36, z)], [.042, .034], 5, cap=False)
        K.cube('w1', (x - .03, 2.32, -2.0), (x + .03, 2.375, .25), 'Y')
    X = [-.95, -.66, -.34, 0, .34, .66, .95]; y = lambda x: 2.335 + .175 * (1 - (x / .95) ** 2); Z2 = [-2.08, -1.95, .20, .33]
    for i in range(3): K.sheet(('trim' if i != 1 else 'canopy',), [[(x, y(x), Z2[k]) for x in X] for k in (i, i + 1)], (0, 1, -.9), 50)
    K.sheet(('tail',), [[(x, y(x) - .02, z) for x in X] for z in (Z2[0], Z2[-1])], (0, 9, -.9), 50)
    for z, s in ((Z2[0], -1), (Z2[-1], 1)):
        for i in range(6):
            q = [V(X[i], y(X[i]) + .002, z), V(X[i + 1], y(X[i + 1]) + .002, z), V(mix(X[i], X[i + 1], .8), y(mix(X[i], X[i + 1], .8)) - .085, z), V(mix(X[i], X[i + 1], .2), y(mix(X[i], X[i + 1], .2)) - .085, z)]
            for o in (1, -1): K.face(('canopy' if i % 2 else 'trim',), q, (0, 0, o), 5)
    for s in (-1, 1):
        for i in range(8):
            a, b = mix(-2.08, .33, i / 8), mix(-2.08, .33, (i + 1) / 8); q = [V(s * .95, 2.337, a), V(s * .95, 2.337, b), V(s * .95, 2.25, mix(a, b, .80)), V(s * .95, 2.25, mix(a, b, .20))]
            for o in (1, -1): K.face(('canopy' if i % 2 else 'trim',), q, (o, 0, 0), 5)
    # tyres on ropes, life ring on the rail post side, oars laid along the benches, rope coil on the fore deck, lantern under the cloth
    for s in (-1, 1):
        for z in (-1.35, .35):
            w = np.interp(z, Z, W); g = np.interp(z, Z, G); K.ring(('rubber',), (s * (w + .045), .78, z), (1, 0, 0), .15, .052, 8, 3)
            for d in (-.05, .05): K.face(('rope',), [V(s * (w + .10), .905, z + d - .012), V(s * (w + .10), .905, z + d + .012), V(s * (w + .040), g + .047, z + d + .012), V(s * (w + .040), g + .047, z + d - .012)], (s, 0, 0))
    flat_ring(K, lambda i: 'ring_r' if i % 4 < 2 else 'ring_w', (0, 1.09, 1.876), (0, 0, -1), .07, .15, 8, .04)
    for s in (1,):
        a, b = V(.50, 1.165, -1.75), V(.33, 1.165, 1.15); K.tube(('deck0',), [a, b], .021, 4, cap=False); u = unit(b - a); c = np.cross(u, (0, 1, 0)); t = [b + c * .02, b + u * .10 + c * .065, b + u * .42 + c * .06, b + u * .42 - c * .06, b + u * .10 - c * .065, b - c * .02]
        for o in (1, -1): K.face(('band',), t, (0, o, 0))
    K.ring(('rope',), (0, 1.325, 2.03), (0, 1, -.27), .12, .04, 8, 3)
    L = [(.03, 2.27), (.105, 2.21), (.125, 2.12), (.105, 2.03), (.03, 1.97)]
    for i in range(4): K.sheet(('trim' if i in (0, 3) else 'lamp',), [[(r * cos(2 * pi * k / 6), h, -.875 + r * sin(2 * pi * k / 6)) for k in range(7)] for r, h in L[i:i + 2]], (0, 2.12, -.875), 50)
    K.slat('trim', (0, 1.97, -.875), (0, 1.82, -.875), (1, 0, 0), .010, .026); K.slat('w1', (0, 2.27, -.875), (0, 2.49, -.875), (1, 0, 0), .008)
    K.cube('w1', (-.03, .30, -2.57), (.03, 1.33, -2.42), 'Z'); K.tube(('plank',), [(0, 1.31, -2.52), (0, 1.42, -1.86)], .026, 4)
    return K, lambda: K.save('vehicles/ferry_small', lambda p, n, c: (.60 + .40 * step(.05, .75, p[1])) if c in ('w0', 'w1', 'w2', 'w3') and p[1] < 1.3 else 1)

def boat_festive():
    K = Craft(); Z = [-3.05, -1.9, 1.0, 1.75, 2.32, 2.76, 3.05]; W = [.86, .90, .90, .87, .71, .42, .03]; G = [1.0, .98, .98, 1.0, 1.07, 1.165, 1.26]; Y = [.14, 0, 0, .05, .21, .46, .86]; D, T = .36, .07; NZ = len(Z)
    def sec(i):
        w, g, y, z = W[i], G[i], Y[i], Z[i]; h = [(w, g, z), (w * .985, mix(y, g, .40), z), (w * .965, mix(y, g, .30), z), (w * .74, mix(y, g, .07), z)]; return h + [(0, y, z)] + [(-x, q, r) for x, q, r in h[::-1]]
    S = [sec(i) for i in range(NZ)]; K.skin(S, [(0, .75, z) for z in Z], lambda i, j: ('cream', 'red', 'brown', 'brown')[min(j, 7 - j)], 45, False)
    a = S[0]; K.face(('cream',), [a[0], a[1], a[7], a[8]], (0, 0, -1)); K.face(('red',), [a[1], a[2], a[6], a[7]], (0, 0, -1)); K.face(('brown',), a[2:7], (0, 0, -1)); K.tube(('brown',), [(0, .83, 3.045), (0, 1.33, 3.045)], [.05, .06], 4)
    for i in range(3):
        for s in (-1, 1): K.face(('cream',), [V(s * (W[i] - T), G[i], Z[i]), V(s * (W[i + 1] - T), G[i + 1], Z[i + 1]), V(s * (W[i + 1] - T - .02), D, Z[i + 1]), V(s * (W[i] - T - .02), D, Z[i])], (-s, 0, 0))
    for k in range(6): a, b = (-1 + k / 3) * .81, (-1 + (k + 1) / 3) * .81; K.face(('deck' if k % 2 else 'cabin',), [V(a, D, Z[0]), V(b, D, Z[0]), V(b, D, Z[3]), V(a, D, Z[3])], (0, 1, 0))
    K.face(('cream',), [V(-.8, D, -2.98), V(.8, D, -2.98), V(.8, .98, -2.98), V(-.8, .98, -2.98)], (0, 0, 1))
    F = [[(-W[i] + .03, G[i] - .02, Z[i]), (W[i] - .03, G[i] - .02, Z[i])] for i in range(3, NZ - 1)]; K.face(('cabin',), [*F[0], (.79, D, Z[3]), (-.79, D, Z[3])], (0, 0, -1))
    for k in range(len(F) - 1): K.face((('deck', 'cabin')[k % 2],), [*F[k], *F[k + 1][::-1]], (0, 1, 0))
    K.face(('deck',), [*F[-1], (0, G[-1] - .02, Z[-1])], (0, 1, 0))
    for s in (-1, 1): K.skin([[(s * max(w - .09, 0), g - .03, z), (s * max(w - .09, 0), g + .04, z), (s * (w + .05), g + .04, z), (s * (w + .05), g - .05, z)] for w, g, z in zip(W, G, Z)], [(s * (w - .02), g - .06, z) for w, g, z in zip(W, G, Z)], lambda i, j: 'brown', 40, False)
    K.cube('brown', (-.9, .95, -3.06), (.9, 1.04, -2.96), 'xX')
    # bulbs of light_1 get a green socket on the rail; a garland hangs from bulb to bulb, a red bow under every second one
    B = [-2.79 + .55 * k for k in range(9)]
    for s in (-1, 1):
        for z in B:
            c = V(s * .9, 1.018, z); q = [c + .062 * V(cos(2 * pi * i / 3), 0, sin(2 * pi * i / 3)) for i in range(3)]
            for i in range(3): K.face(('garland',), [q[i], q[(i + 1) % 3], c + V(0, .075, 0)], (q[i] + q[(i + 1) % 3]) / 2 - c, 170)
        for k in range(8):
            a, b = B[k], B[k + 1]; f = lambda t, d: V(s * (.955 + .012 * sin(pi * t)), 1.0 - .15 * 4 * t * (1 - t) - d, mix(a, b, t)); h = .16
            K.face(('garland2' if k % 2 else 'garland',), [f(.3, h), f(0, 0), f(.3, 0), f(.7, 0), f(1, 0), f(.7, h)], (s, 0, 0), 5)
        for z in B[::2]:
            for d in (-1, 1): K.face(('bow',), [V(s * .975, .955, z), V(s * .972, 1.005, z + d * .085), V(s * .972, .895, z + d * .085)], (s, 0, 0))
    # cabin: framed windows with warm light, a door aft
    K.cube('cabin', (-.58, D, -2.04), (.58, 1.56, -.54), 'yY')
    def pane(P, n, bar=True):
        P = [V(*q) for q in P]; c = sum(P) / 4; n = V(*n); K.face(('cream',), P, n); u = unit(P[1] - P[0]); q = [p + (c - p) * .16 + n * .006 for p in P]
        if not bar: return K.face(('pane',), q, n)
        for i, j in ((0, 1), (1, 0)): m = (q[i] + q[j]) / 2 + (q[i] - q[j]) * .035; M = (q[3 - i] + q[3 - j]) / 2 + (q[i] - q[j]) * .035; K.face(('pane',), [q[i], m, M, q[3 - i]], n)
    for s in (-1, 1):
        x = s * .586; pane([(x, .98, -1.93), (x, .98, -1.39), (x, 1.40, -1.39), (x, 1.40, -1.93)], (s, 0, 0)); pane([(x, .98, -1.19), (x, .98, -.65), (x, 1.40, -.65), (x, 1.40, -1.19)], (s, 0, 0))
    flat_ring(K, lambda i: 'red' if i % 4 < 2 else 'cream', (0, .69, -.538), (0, 0, 1), .09, .19, 8, .05)
    pane([(-.42, .98, -.534), (.42, .98, -.534), (.42, 1.40, -.534), (-.42, 1.40, -.534)], (0, 0, 1)); K.face(('brown',), [(-.24, D, -2.046), (.24, D, -2.046), (.24, 1.36, -2.046), (-.24, 1.36, -2.046)], (0, 0, -1)); pane([(-.15, .98, -2.05), (.15, .98, -2.05), (.15, 1.27, -2.05), (-.15, 1.27, -2.05)], (0, 0, -1), False)
    # roof: red boards, a thick quilt of snow with a soft wavy lip
    X = [-.75, -.40, 0, .40, .75]; y = lambda x: 1.74 - .20 * (x / .75) ** 2; z0, z1 = -2.22, -.36; O = X + [.75, -.75]; oy = [y(x) for x in X] + [1.50, 1.50]
    for s in (-1, 1): K.face(('roof',), [(s * .75, y(.75), z0), (s * .75, y(.75), z1), (s * .75, 1.50, z1), (s * .75, 1.50, z0)], (s, 0, 0)); K.face(('roof',), [(s * .75, y(.75), z0), (s * .75, y(.75), z1), (s * .5, y(.5), z1), (s * .5, y(.5), z0)], (0, 1, 0))
    K.face(('wine',), [(-.75, 1.50, z0), (.75, 1.50, z0), (.75, 1.50, z1), (-.75, 1.50, z1)], (0, -1, 0))
    for z, s in ((z0, -1), (z1, 1)): K.face(('roof',), [(p, q, z) for p, q in zip(O, oy)], (0, 0, s))
    E = [(-2.235, .60), (-1.65, .71), (-.95, .63), (-.345, .69)]
    for s in (-1, 1): K.skin([[(0, 1.84, z), (s * .36, 1.785, z), (s * x, y(x) + .055, z), (s * (x + .025), y(x) - .015, z)] for z, x in E], [(0, 1, z) for z, _ in E], lambda i, j: 'snow2' if j == 2 else 'snow', 70, False)
    for z, s, x in ((E[0][0], -1, .60), (E[-1][0], 1, .69)): K.face(('snow2',), [(-x - .025, y(x) - .015, z), (-x, y(x) + .055, z), (-.36, 1.785, z), (0, 1.84, z), (.36, 1.785, z), (x, y(x) + .055, z), (x + .025, y(x) - .015, z), (.42, 1.66, z), (.2, 1.60, z), (0, 1.67, z), (-.2, 1.61, z), (-.42, 1.66, z)], (0, 0, s))
    # mast, flag, pennants down to the bow
    M = .56; K.tube(('brown',), [(0, D, M), (0, 2.72, M)], [.055, .03], 5, cap=False); f = [(M, 0), (.26, .07), (-.02, -.05), (-.34, .03)]
    for (a, p), (b, q) in zip(f, f[1:]):
        for o in (1, -1): K.face(('red',), [(p, 2.62, a), (q, 2.62, b), (q * 1.3, 2.14, b), (p * 1.3, 2.14, a)], (o, 0, 0), 60)
    L = lambda t: V(0, mix(2.56, 1.34, t) - .55 * t * (1 - t), mix(M, 3.0, t))
    for k in range(7):
        a, b = L((k + .08) / 7), L((k + .92) / 7)
        for o in (1, -1): K.face((('green', 'red', 'cream')[k % 3],), [a, b, (a + b) / 2 - V(0, .27, 0)], (o, 0, 0))
    for k in range(3): K.slat('brown', L(k / 3), L((k + 1) / 3), (0, 1, 0), .012)
    # presents by the mast
    for (x, z), w, h, col, rib in (((-.42, 1.38), .20, .30, 'box1', 'ribbon'), ((.40, 1.40), .17, .40, 'box2', 'bow')):
        K.cube(col, (x - w, D, z - w), (x + w, D + h, z + w), 'y'); t = D + h + .004; K.face((rib,), [V(x - .03, t, z - w), V(x + .03, t, z - w), V(x + .03, t, z + w), V(x - .03, t, z + w)], (0, 1, 0)); K.face((rib,), [V(x - .03, t, z - w - .004), V(x + .03, t, z - w - .004), V(x + .03, D, z - w - .004), V(x - .03, D, z - w - .004)], (0, 0, -1))
        for d in (-1, 1): K.tooth((rib,), (x + d * .015, t, z), .035, (x + d * .10, t + .07, z))
    return K, lambda: K.save('boat_festive', lambda p, n, c: .72 + .28 * step(.1, .7, p[1]) if c in ('brown', 'cream') and p[1] < .9 else 1)

ALL = dict(scooter=scooter, boat_festive=boat_festive, ferry_small=ferry_small)
if __name__ == '__main__':
    for name in sys.argv[1:] or ALL: ALL[name]()[1]()
