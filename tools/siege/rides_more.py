"""Second round of the cable car cabin, the bicycle and the parachute (#315), low-poly. python3 tools/siege/rides_more.py [name ...]
Same nodes, materials, origin and outside size as flyers.py / rides.py, which still write the older versions: run this one last. Front is +z."""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from festival import V, cos, mix, pi, rad, sin, step, unit
from flyers import Craft, RAW
from rides import Ride, COL
RAW.update(belt=(60500, 58200, 53000), tyre=(3600, 3700, 4000), hem=(40000, 5200, 900))
COL.update(navy='24588f', lens='fff0b8', rim='d3d6d9', brass='c9a552')

def cablecar_cabin():
    K = Craft(); X, Z, r = 1.036, 1.136, .23; UP = V(0, 1, 0)
    def O(k, y):
        """rounded rectangle, three points a corner: 0 1 2 is the corner at +x +z"""
        P = []
        for sx, sz, turn in ((1, 1, 0), (1, -1, 1), (-1, -1, 0), (-1, 1, 1)):
            q = [(X - r + r * cos(a), Z - r + r * sin(a)) for a in (0, pi / 4, pi / 2)]; q = q[::-1] if not turn else q
            P += [(sx * x * k, y, sz * z * k) for x, z in q]
        return P
    corner = lambda j: j % 3 != 2                                                                            # patches 2 5 8 11 are the flat sides
    # tub: tucked in under the floor, red panels between cream corners, a dark skirt
    R = [O(.76, 0), O(.90, .09), O(.975, .36), O(1.0, .80)]; K.skin(R, [(0, .5, 0)] * 4, lambda i, j: 'cdark' if i == 0 else 'cred', 60)
    K.skin([O(1.0, .80), O(1.014, .905), O(.985, .925)], [(0, .86, 0)] * 3, lambda i, j: 'belt', 40)
    K.face(('cdark',), R[0], -UP); K.face(('seat',), O(.89, .10), UP)
    # slim posts, and a roof that swells up from a cream gutter
    a, b = O(.985, .92), O(.935, 2.14); K.skin([a, b], [(0, 1, 0)] * 2, lambda i, j: 'post' if corner(j) else None, 60)
    P = [O(.935, 2.11), O(1.012, 2.135), O(1.026, 2.215), O(.93, 2.355), O(.52, 2.485)]
    K.skin(P[:3], [(0, 2.25, 0)] * 3, lambda i, j: 'belt', 30); K.skin(P[2:], [(0, 1.0, 0)] * 3, lambda i, j: 'cred', 60); K.face(('cred',), P[-1], UP, 60)
    a, b = [V(*q) for q in a], [V(*q) for q in b]
    for j in (2, 5, 8, 11):
        q = [a[j], a[(j + 1) % 12], b[(j + 1) % 12], b[j]]; m = sum(q) / 4; n = unit(m * (1, 0, 1)); s = unit(q[1] - q[0]); w0, w1 = np.linalg.norm(q[1] - q[0]) / 2, np.linalg.norm(q[2] - q[3]) / 2
        n = unit(np.round(n)); at = lambda u, t, o=0: mix((q[0] + q[1]) / 2 + s * u * w0, (q[3] + q[2]) / 2 + s * u * w1, t) + n * o
        K.part = 'glass_1'; K.face(('glass',), [at(-1, 0), at(1, 0), at(1, 1), at(-1, 1)], n); K.part = 'body_1'
        def bar(u, t, v, y, col='arm', o=.008): K.face((col,), [at(u, t, o), at(v, t, o), at(v, y, o), at(u, y, o)], n)
        bar(-1, .0, 1, .045); bar(-1, .95, 1, 1); bar(-1, .045, -.95, .95); bar(.95, .045, 1, .95)
        low = lambda x, y, o=.010: s * x + V(0, y, 0) + n * (o + (Z if abs(n[2]) > .5 else X) * np.interp(y, [.09, .36, .80], [.90, .975, 1.0]))
        if abs(n[0]) > .5:                                                                                   # double doors on the platform sides
            bar(-.028, .045, .028, .95)
            for x in (-.56, .56): bar(x - .022, .045, x + .022, .95)
            for x in (-.56 * w0, 0, .56 * w0): K.face(('wine',), [low(x - .013, .36), low(x + .013, .36), low(x + .013, .80), low(x - .013, .80)], n); K.face(('wine',), [low(x - .013, .10), low(x + .013, .10), low(x + .013, .36), low(x - .013, .36)], n)
            for u in (-.12, .12): bar(u - .022, .08, u + .022, .36, 'belt', .022)
        else:                                                                                                # bow and stern: a cream band
            K.face(('belt',), [low(-.60, .50), low(.60, .50), low(.60, .565), low(-.60, .565)], n)
    for s in (-1, 1): K.cube('seat', (-.72, .10, min(s * .55, s * .97)), (.72, .52, max(s * .55, s * .97)), 'yxX'); K.face(('seat',), [V(x, y, s * z) for x, y, z in ((-.72, .52, .90), (.72, .52, .90), (.68, 1.06, .985), (-.68, 1.06, .985))], (0, 0, -s), 20)
    # hanger: a round foot, a curved arm around the rope, a grip with two rollers
    K.tube(('arm',), [(0, 2.46, 0), (0, 2.55, 0)], [.26, .15], 6, 30, False); K.face(('arm',), [V(.15 * cos(pi * k / 3), 2.55, .15 * sin(pi * k / 3)) for k in range(6)], UP)
    K.tube(('arm',), [(0, 2.52, 0), (.20, 2.64, 0), (.335, 2.86, 0), (.29, 3.13, 0), (.13, 3.25, 0)], [.085, .075, .068, .066, .07], 4, 80, False)
    K.cube('arm', (.055, 3.17, -.33), (.145, 3.31, .33)); n = 8
    for z in (-.21, .21):
        c = lambda x, q: [V(x, 3.38 + q * cos(2 * pi * k / n), z + q * sin(2 * pi * k / n)) for k in range(n)]; K.skin([c(-.055, .12), c(.045, .12)], [(-.055, 3.38, z), (.045, 3.38, z)], lambda i, j: 'tyre', 50)
        for x, s in ((-.055, -1), (.045, 1)): K.face(('steel',), c(x, .12), (s, 0, 0))
    return K, lambda p, n, c: (.80 + .20 * step(0, .8, p[1])) if c in ('cred', 'post') and p[1] < .9 else .82 if c == 'cred' and n[1] < .35 else 1

def bicycle():
    K = Ride(); R, HY, WZ, n = .315, .315, .515, 20; BB = V(0, .27, -.06); t = lambda a, b, r=.017, m=5, col='blue': K.tube((col,), [a, b], r, m, cap=False)
    for z in (WZ, -WZ):
        hub = V(0, HY, z); at = lambda i, r, x: V(x, HY + r * cos(2 * pi * i / n), z + r * sin(2 * pi * i / n))
        for i in range(n):
            mid = (at(i, .290, 0) + at(i + 1, .290, 0)) / 2
            for col, (r0, x0), (r1, x1) in (('black', (R, 0), (.288, .021)), ('black', (R, 0), (.288, -.021)), ('rim', (.288, .021), (.266, 0)), ('rim', (.288, -.021), (.266, 0))):
                q = [at(i, r0, x0), at(i + 1, r0, x0), at(i + 1, r1, x1), at(i, r1, x1)]; K.face((col,), q, sum(q) / 4 - mid, 60)
        for k in range(10): a = 2 * pi * k / 10; d = V(0, cos(a), sin(a)); K.slat('steel', hub + d * .02, hub + d * .272, (0, -sin(a), cos(a)), .0036)
        t(V(-.05, HY, z), V(.05, HY, z), .026, 6, 'steel')
        # mudguard: one smooth arc over the tyre, a stay from the hub to its tail
        A = [rad(mix(*((-100, 38) if z > 0 else (-112, 36)), i / 7)) for i in range(8)]; P = [[V(x, HY + q * cos(a), z + q * sin(a)) for x, q in ((-.034, .328), (0, .347), (.034, .328))] for a in A]
        K.sheet(('blue',), P, [hub] * 8, 70)
        for i in range(7): K.face(('navy',), [P[i][0], P[i][2], P[i + 1][2], P[i + 1][0]], hub - P[i][1], 70)
        for s in (-1, 1): K.slat('steel', V(s * .046, HY, z), P[1][0 if s < 0 else 2], (0, .7, .7), .005)
    # frame: low step-through tube bent like the old ladies' bikes, a second one above it
    H0, H1, S1 = V(0, .60, .375), V(0, .80, .315), V(0, .70, -.21); t(V(0, .56, .388), V(0, .83, .305), .024, 6)
    K.tube(('blue',), [H0, (0, .47, .30), (0, .355, .185), (0, .295, .06), BB], .021, 5, 80, cap=False); K.tube(('blue',), [mix(H0, H1, .75), (0, .615, .22), (0, .505, .08), mix(BB, S1, .50)], .017, 5, 80, cap=False); t(BB - V(0, .02, 0), S1, .019)
    for s in (-1, 1):
        t(BB + V(s * .025, 0, 0), V(s * .045, HY, -WZ), .010, 3); t(mix(BB, S1, .85) + V(s * .015, 0, 0), V(s * .045, HY, -WZ), .009, 3); K.tube(('blue',), [(s * .03, .58, .385), (s * .045, .50, .42), (s * .045, HY, WZ)], .013, 4, cap=False)
    # chain case: a tapering box round the chain, the chainring showing on it
    a0, a1, c0, c1 = BB, V(0, HY, -WZ), .105, .058; g = [(a0[1] + c0 * sin(a), a0[2] + c0 * cos(a)) for a in [rad(v) for v in (-94, -60, -25, 12, 48, 86)]] + [(a1[1] + c1 * sin(a), a1[2] + c1 * cos(a)) for a in [rad(v) for v in (88, 145, 205, 266)]]
    K.loft('blue', [[(-.048, y, z) for y, z in g], [(-.066, y, z) for y, z in g]], (1, 1), 40)
    d = lambda x, q, m: [V(x, BB[1] + q * cos(2 * pi * k / m), BB[2] + q * sin(2 * pi * k / m)) for k in range(m)]; K.face(('rim',), d(-.068, .070, 10), (-1, 0, 0)); K.face(('navy',), d(-.070, .040, 6), (-1, 0, 0))
    for s in (-1, 1):
        e = BB + V(s * .085, s * .05, s * .15); K.tube(('steel',), [BB + V(s * .07, 0, 0), e], .012, 3); K.cube('black', e - V(.045 if s < 0 else .0, .012, .035), e + V(.045 if s > 0 else 0, .012, .035))
    # saddle on its post
    t(S1, (0, .82, -.25), .013, 4, 'steel'); q = lambda z, w, y, h: [(-w, y, z), (0, y - h * .1, z), (w, y, z), (w * .7, y + h, z), (-w * .7, y + h, z)]
    K.loft('dark', [q(-.10, .018, .815, .03), q(-.24, .045, .815, .04), q(-.32, .085, .82, .05), q(-.40, .07, .83, .045)], (1, 1), 50)
    # bars sweep back, grips at the ends, a round lamp over the front wheel
    t(V(0, .82, .308), V(0, .90, .285), .014, 4, 'steel'); K.tube(('steel',), [(-.18, .95, .18), (-.155, .95, .25), (-.09, .94, .30), (0, .90, .29), (.09, .94, .30), (.155, .95, .25), (.18, .95, .18)], .011, 4, 80, cap=False)
    for s in (-1, 1): K.tube(('black',), [(s * .178, .95, .19), (s * .245, .945, .09)], .019, 5)
    K.tube(('rim',), [(0, .725, .345), (0, .725, .385)], [.018, .038], 7, 50, cap=False); K.face(('lens',), [V(.038 * cos(2 * pi * k / 7), .725 + .038 * sin(2 * pi * k / 7), .386) for k in range(7)], (0, 0, 1))
    # basket: a rim, two rows of wire, a floor
    top, bot = [(-.16, .80, .40), (.16, .80, .40), (.16, .80, .68), (-.16, .80, .68)], [(-.115, .60, .43), (.115, .60, .43), (.115, .60, .62), (-.115, .60, .62)]
    for i in range(4):
        a, b, c, e = (V(*v) for v in (top[i], top[(i + 1) % 4], bot[(i + 1) % 4], bot[i])); u = unit(b - a)
        for k, w in ((0, .012), (.35, .0055), (.68, .0055), (1, .010)): K.slat('steel', mix(a, e, k), mix(b, c, k), (0, 1, 0), w)
        for k in ((.0, .25, .5, .75) if i % 2 == 0 else (0, .33, .67)): K.slat('steel', mix(a, b, k), mix(e, c, k), u, .005)
    q = [V(*p) for p in bot]; K.face(('steel',), q, (0, 1, 0)); K.face(('steel',), q, (0, -1, 0))
    # carrier over the back wheel, kick stand, red reflector
    for s in (-1, 1): t(V(s * .015, .672, -.215), V(s * .065, .695, -.34), .008, 3, 'steel'); t(V(s * .065, .695, -.34), V(s * .065, .695, -.74), .008, 3, 'steel'); t(V(s * .065, .695, -.64), V(s * .048, HY, -WZ), .007, 3, 'steel')
    for z in (-.36, -.48, -.60, -.73): K.slat('steel', (-.068, .70, z), (.068, .70, z), (0, 0, 1), .013)
    K.tube(('steel',), [(.05, .29, -.42), (.13, .0, -.47)], .010, 3); K.face(('tail',), [V(-.030, .44, -.848), V(.030, .44, -.848), V(.030, .50, -.836), V(-.030, .50, -.836)], (0, 0, -1))
    return K, 'vehicles/bicycle', lambda p, n, c: 1.10 if c == 'blue' and n[1] > .6 else 1

def paraglider_canopy():
    """round parachute of twelve gores: seams pulled in by the ropes, cloth puffed between them, a clean scalloped hem, an open vent"""
    K = Craft(); G, X, Z = 12, 3.53, 2.69; ROW = [(.955, 2.20), (1.0, 2.52), (.90, 2.98), (.665, 3.37), (.36, 3.61), (.105, 3.665)]
    def at(i, u):
        """row i, u in gores: whole numbers are seams"""
        q, y = ROW[i]; w = 1 - (2 * (u % 1) - 1) ** 2; a = 2 * pi * u / G; f = 1 - (.045, .055, .050, .040, .02, 0)[i] * (1 - w)
        return V(X * q * f * cos(a), y + (.17, .07, .045, .035, .02, 0)[i] * w, Z * q * f * sin(a))
    for g in range(G):
        col = 'orange' if g % 2 else 'white'; out = lambda P: sum(P) / len(P) - V(0, 2.2, 0) + V(0, .3, 0); f = lambda *P: K.face((col,), P, out(P), 80)
        h = [at(0, g + k / 4) for k in range(5)]; m = [at(1, g + k / 2) for k in range(3)]                    # hem: four steps a gore, so the arc is round
        f(h[0], h[1], m[0]); f(h[1], m[1], m[0]); f(h[1], h[2], m[1]); f(h[2], h[3], m[1]); f(h[3], m[2], m[1]); f(h[3], h[4], m[2])
        for i in range(1, 4):
            for k in (0, .5): f(at(i, g + k), at(i, g + k + .5), at(i + 1, g + k + .5), at(i + 1, g + k))
        f(at(4, g), at(4, g + .5), at(5, g)); f(at(4, g + .5), at(4, g + 1), at(5, g + 1)); f(at(4, g + .5), at(5, g + 1), at(5, g))
        c = lambda v, y: V(v[0], y, v[2]); a, b = at(5, g), at(5, g + 1); K.face(('hem',), [a, b, c(b, 3.70), c(a, 3.70)], (a + b) * (1, 0, 1), 80)       # raised ring round the vent
    K.part = 'body_2'
    for s in (-1, 1):
        for w in ((1, 0, 0), (0, 0, 1)): K.slat('rope', (s * .02, 0, 0), (s * .16, .42, 0), w, .024)
    for g in range(G):
        p = at(0, g); s = 1 if p[0] > 1e-6 or (abs(p[0]) < 1e-6 and p[2] > 0) else -1; a = V(s * .16, .42, 0); d = unit(np.cross(p - a, (0, 1, 0))) * .013; K.face(('rope',), [a - d, a + d, p + d, p - d], (0, 1, 0))
    def shade(p, n, c):
        if c not in ('orange', 'white') or p[1] < 2.19: return 1
        u = np.arctan2(p[2] / Z, p[0] / X) / (2 * pi) * G; w = 1 - abs(2 * (u % 1) - 1); return .84 + .16 * min(1, w * 2)      # soft shadow along the seams
    return K, shade

ALL = dict(cablecar_cabin=cablecar_cabin, bicycle=bicycle, paraglider_canopy=paraglider_canopy)
if __name__ == '__main__':
    for name in sys.argv[1:] or ALL: K, *how = ALL[name](); K.save(*how) if name == 'bicycle' else K.save(name, *how)
