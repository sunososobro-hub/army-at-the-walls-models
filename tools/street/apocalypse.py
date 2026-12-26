"""Ruined-city street pieces, natural colours, no text, no logo: styles/modern/realistic/street|vehicles/wrecks|props/.
  python3 tools/street/apocalypse.py [name ...] [--tex]      needs numpy, scipy, pillow
Metres, +y up, front +z, lowest point y = 0; pieces that hang on a wall have their back at z = 0.
Writes the models, the shared picture (with --tex or when missing) and their lines in styles/modern/realistic/index.json."""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitbash import *

V = lambda *a: np.array(a, float)
TEX = os.path.join(REAL, 'tex/debris_c.jpg')

def section(z, w, y0, y1, e=3.0, n=16, x=0.):
    """one squarish-round ring across the z axis"""
    out = []
    for k in range(n):
        t = 2 * math.pi * k / n; c, s = math.cos(t), math.sin(t); r = (abs(c) ** e + abs(s) ** e) ** (-1 / e)
        out.append((x + w * r * c, (y0 + y1) / 2 + (y1 - y0) / 2 * r * s, z))
    return out
def loft(m, secs, col, tile='paint', e=3.0, gloss=False, x=0.): m.rings([section(z, w, a, b, e, x=x) for z, w, a, b in secs], col, tile, gloss=gloss)

def torus(m, c, R, r, col, tile='rubber', k=22, j=8, axis='x'):
    P = []
    for i in range(k + 1):
        a = 2 * math.pi * i / k; ring = []
        for q in range(j):
            b = 2 * math.pi * q / j; rr = R + r * math.cos(b); d = (r * .8 * math.sin(b), rr * math.cos(a), rr * math.sin(a))
            ring.append(V(*c) + (V(*d) if axis == 'x' else V(d[1], d[0], d[2])))
        P.append(ring)
    m.rings(P, col, tile, (False, False))

def wheel(m, z, burnt):
    if not burnt: torus(m, (0, .235, z), .178, .058, '#262626')
    torus(m, (0, .235, z), .128, .022, '#8a8c8c' if not burnt else '#6e5648', 'steel' if not burnt else 'rust')
    for a in range(6):
        t = a * math.pi / 3; m.tube([(0, .235, z), (0, .235 + .125 * math.cos(t), z + .125 * math.sin(t))], .014, '#77797a' if not burnt else '#5d4a3e', 'steel' if not burnt else 'rust', 5)
    m.tube([(-.07, .235, z), (.07, .235, z)], .04, '#55585a', 'steel', 10)

def scooter_upright(m, burnt):
    body, dark, tile = ('#d9d8d2', '#2b2c2e', 'paint') if not burnt else ('#8d6248', '#2a2320', 'rust')
    wheel(m, .63, burnt); wheel(m, -.6, burnt)
    # tail and side covers
    loft(m, [(-.93, .045, .6, .7), (-.82, .12, .5, .77), (-.6, .19, .42, .76), (-.3, .2, .27, .71), (-.06, .17, .24, .66), (.02, .1, .26, .5)], body, tile, 3.2)
    if not burnt:
        loft(m, [(-.78, .08, .755, .80), (-.62, .14, .745, .835), (-.3, .13, .70, .80), (-.08, .09, .655, .775), (.0, .04, .65, .72)], '#1d1e20', 'rubber', 2.4)
        for s in (-1, 1): loft(m, [(-.72, .006, .55, .59), (-.4, .008, .48, .57), (-.12, .006, .38, .44)], '#3a3c40', 'plastic', x=s * .2)
        m.box((0, .66, -.925), (.14, .07, .04), '#8e1d17', 'flat', gloss=True)
    else:
        for z in (-.7, -.45, -.2): m.tube([(-.13, .72, z), (.13, .72, z)], .012, '#4d3b30', 'rust', 5)
        for s in (-1, 1): m.tube([(s * .13, .72, -.8), (s * .12, .72, -.15), (s * .08, .42, .05)], .016, '#4d3b30', 'rust', 6)
    # floor, belly, leg shield, nose
    loft(m, [(-.08, .17, .2, .3), (.14, .2, .2, .285), (.4, .19, .21, .3)], body, tile, 5)
    m.box((0, .295, .16), (.3, .02, .42), dark, 'rubber')
    for s in (-1, 1):
        ring = lambda y, z, w: [(s * (w - .012), y, z - .02), (s * w, y, z + .02), (s * .02, y, z + .085), (s * .02, y, z + .03)]
        m.rings([ring(.22, .38, .17), ring(.5, .44, .22), ring(.76, .44, .21), ring(.93, .42, .12)], body, tile, smooth=False)
    loft(m, [(.4, .04, .24, .86), (.44, .045, .26, .9)], dark, 'plastic', 4)
    loft(m, [(.46, .04, .55, .86), (.53, .07, .6, .84), (.56, .03, .66, .8)], body, tile)
    # fender, forks, bar, lamp, mirrors
    P = [[(x, .235 + (.285 - .03 * (x / .09) ** 2) * math.cos(a), .63 + (.285 - .03 * (x / .09) ** 2) * math.sin(a)) for a in np.linspace(-.85, 1.15, 10)] for x in (-.09, -.045, 0, .045, .09)]
    m.rings([list(r) for r in zip(*P)], body, tile, (False, False), closed=False)
    for s in (-1, 1): m.tube([(s * .085, .235, .63), (s * .075, .55, .55), (s * .03, .88, .45)], .025, '#6f7274' if not burnt else '#59463a', 'steel' if not burnt else 'rust')
    m.tube([(0, .82, .45), (0, 1.0, .40)], .04, dark, 'plastic')
    if not burnt:
        loft(m, [(.30, .09, .95, 1.04), (.4, .15, .93, 1.08), (.5, .11, .93, 1.05), (.54, .06, .96, 1.02)], body, tile, 2.6)
        loft(m, [(.535, .065, .955, 1.025), (.56, .045, .97, 1.01)], '#e8e6d8', 'flat', 2.2, True)
    m.tube([(-.36, .99, .37), (-.14, 1.01, .39), (.14, 1.01, .39), (.36, .99, .37)], .018, '#55585a', 'steel')
    for s in (-1, 1):
        m.tube([(s * .26, .995, .378), (s * .37, .99, .368)], .027, '#1c1c1d', 'rubber')
        m.tube([(s * .17, 1.01, .39), (s * .25, 1.14, .36)], .008, '#44474a', 'steel', 5)
        if not burnt or s > 0: loft(m, [(.34, .06, 1.12, 1.19), (.365, .05, 1.125, 1.185)], dark, 'plastic', 2.2, x=s * .27)
    # engine, muffler, stand
    m.box((0, .27, -.34), (.17, .16, .32), '#4a4c4e', 'steel', bev=.04)
    m.tube([(-.08, .28, -.3), (-.09, .25, -.6)], .04, '#3c3e40', 'steel')
    m.tube([(.15, .2, -.2), (.19, .27, -.45), (.2, .33, -.62)], .022, '#6b5446', 'rust')
    m.tube([(.2, .32, -.55), (.21, .37, -.9)], [.065, .075], '#55575a' if not burnt else '#5e4434', 'steel' if not burnt else 'rust', 12)
    m.box((0, .8, -.92), (.02, .1, .02), '#222222', 'plastic'); 
    if not burnt: m.box((0, .5, -.95), (.19, .13, .012), '#dcdcd4', 'flat')

def scooter(burnt):
    m = Kit(3); scooter_upright(m, burnt); n = m.mark()
    m.move(0, rot('z', 79 if not burnt else -81)); m.ground(0)
    for i in range(14):                                       # broken plastic lying round it
        x, z = m.rng.uniform(-1.1, 1.1), m.rng.uniform(-1, 1); shard(m, (x, 0, z), m.rng.uniform(.03, .09), '#c9c8c2' if not burnt else '#332a26', 'paint' if not burnt else 'rust', .008)
    return m

def shard(m, c, r, col, tile, h=.006, gloss=False):
    k = int(m.rng.integers(3, 6)); a = np.sort(m.rng.uniform(0, 2 * math.pi, k)); a = np.arange(k) * 2 * math.pi / k + m.rng.uniform(-.5, .5, k) + m.rng.uniform(0, 6)
    rr = m.rng.uniform(.5, 1.3, k) * r; top = [V(c[0] + rr[i] * math.cos(a[i]), c[1] + h + m.rng.uniform(0, r * .15), c[2] + rr[i] * math.sin(a[i])) for i in range(k)]
    m.poly(top[::-1], col, tile, gloss)
    for i in range(k):
        j = (i + 1) % k; m.poly([top[i], top[j], (top[j][0], c[1], top[j][2]), (top[i][0], c[1], top[i][2])], col, tile, gloss)

def spot(m, R): a, d = m.rng.uniform(0, 2 * math.pi), R * m.rng.uniform(0, 1) ** .7; return V(d * math.cos(a), 0, d * math.sin(a))

def brick(m, c, sz, col, tile, tumble=True):
    R = rot('y', m.rng.uniform(0, 180))
    if tumble and m.rng.random() < .35: R = R @ rot('z', m.rng.uniform(-35, 35)) @ rot('x', m.rng.uniform(-30, 30))
    n = m.mark(); h = V(*sz) / 2
    pts = [V(sx, sy, sz_) * h * m.rng.uniform(.72, 1.05, 3) for sx in (-1, 1) for sy in (-1, 1) for sz_ in (-1, 1)]
    m.hull([R @ p for p in pts], col, tile); m.ground(n, c[1]); m.move(n, t=(c[0], 0, c[2]))

def litter_bricks():
    m = Kit(11)
    for i in range(46):
        k = m.rng.random(); big = 1.5 if i < 5 else 1
        if k < .4: brick(m, spot(m, 1.15), (.2 * big, .07, .1 * big), m.rng.choice(['#9c5a44', '#8a4f3d', '#a96a50']), 'brick')
        else: brick(m, spot(m, 1.15), tuple(m.rng.uniform(.05, .2, 3) * (big, .6, big)), m.rng.choice(['#9a968d', '#807c74', '#b0ada4']), 'concrete')
    for i in range(130): p = spot(m, 1.3); brick(m, p, tuple(m.rng.uniform(.015, .045, 3)), m.rng.choice(['#8d887f', '#7a6f62', '#9c5a44']), 'concrete')
    for i in range(5): p = spot(m, .8) + V(0, .02, 0); a = m.rng.uniform(0, 6); m.tube([p, p + V(.25 * math.cos(a), .03, .25 * math.sin(a)), p + V(.45 * math.cos(a + .4), .01, .45 * math.sin(a + .4))], .007, '#77503a', 'rust', 5)
    return m

def litter_glass():
    m = Kit(12)
    for i in range(170):
        p = spot(m, 1.0); shard(m, p, m.rng.choice([.015, .025, .04, .075], p=[.45, .3, .18, .07]), m.rng.choice(['#b9d2d2', '#9dbcbc', '#d8e6e4', '#86a89c']), 'flat', .004, True)
    for i in range(3):
        p = spot(m, .7); a = m.rng.uniform(0, 3); d = V(math.cos(a), 0, math.sin(a)) * .42; m.box(p + V(0, .014, 0), (.44, .028, .035), '#8f9294', 'steel', rot('y', -math.degrees(a)))
    return m

def sheet(m, p, w, d, col, tile, lift, yaw):
    """a crumpled flat sheet"""
    R = rot('y', yaw); G = [[p + R @ V((i / 3 - .5) * w, .004 + abs(m.rng.normal(0, lift)) * (1 + .8 * (abs(i - 1.5) > 1 and abs(j - 1.5) > 1)), (j / 3 - .5) * d) for i in range(4)] for j in range(4)]
    for j in range(3):
        for i in range(3):
            q = [G[j][i], G[j + 1][i], G[j + 1][i + 1], G[j][i + 1]]; m.tri([q[0], q[1], q[2]], col, tile); m.tri([q[0], q[2], q[3]], col, tile)

def litter_paper():
    m = Kit(13)
    for i in range(34):
        big = m.rng.random() < .25; sheet(m, spot(m, 1.3), *((.4, .55) if big else (.21, .297)), m.rng.choice(['#d8d5c8', '#c9c6b8', '#e2e0d6', '#b9ad8f']), 'paper', .012, m.rng.uniform(0, 360))
    for i in range(7): sheet(m, spot(m, 1.1), .3 * m.rng.uniform(.6, 1.4), .25, '#a5865c', 'cardboard', .02, m.rng.uniform(0, 360))
    for i in range(16): blob(m, spot(m, 1.2), .035 * m.rng.uniform(.7, 1.6), .028, '#d4d1c5', 'paper', .45)
    return m

def blob(m, c, r, h, col, tile, rough=.2, k=9, j=6, gloss=False, flat=.35, smooth=False):
    """a lumpy sack sitting on the ground: flat below, slumped"""
    P = []; ph = m.rng.uniform(0, 6, 4)
    for i in range(j + 1):
        t = -math.pi / 2 + math.pi * i / j; y = max(math.sin(t), -flat); y = (y + flat) / (1 + flat) * h * 2; w = math.cos(t) * r * (1.08 - .2 * i / j)
        P.append([V(c[0] + w * math.cos(a) * (1 + rough * math.sin(3 * a + ph[0] + i * 2.1) * math.sin(a * 2 + ph[1] + i)) + 1e-3 * math.cos(a), c[1] + y * (1 + rough * .4 * math.sin(a * 2 + ph[2] + i)), c[2] + w * math.sin(a) * (1 + rough * math.sin(4 * a + ph[3] + i * 1.3)) + 1e-3 * math.sin(a)) for a in np.arange(k) * 2 * math.pi / k])
    m.rings(P, col, tile, gloss=gloss, smooth=smooth)

def trash_bag(m, c, r):
    col = m.rng.choice(['#26282a', '#1d1e20', '#303235']); blob(m, c, r, r * .78, col, 'plastic', .2, 16, 10, True, smooth=True)
    top = V(*c) + V(m.rng.uniform(-.04, .04), r * 1.3, m.rng.uniform(-.04, .04))
    m.tube([top - V(0, .1 * r, 0), top + V(0, r * .1, 0)], [r * .2, r * .07], col, 'plastic', 8, gloss=True)
    for s in (-1, 1): m.tube([top + V(0, r * .07, 0), top + V(s * r * .14, r * .24, m.rng.uniform(-.05, .05)), top + V(s * r * .28, r * .2, 0)], [r * .06, r * .045, .008], col, 'plastic', 6, gloss=True)

def trash_bags():
    m = Kit(14)
    for x, z, r, y in ((-.45, 0, .36, 0), (.2, -.12, .42, 0), (.68, .2, .3, 0), (-.05, .36, .28, 0), (-.18, -.12, .3, .43), (.42, .12, .25, .46), (-.8, .34, .22, 0)): trash_bag(m, (x, y, z), r)
    for i in range(9): sheet(m, spot(m, 1.0) * V(1.1, 1, .7) + V(0, 0, .15), .18, .24, '#c9c6b8', 'paper', .02, m.rng.uniform(0, 360))
    return m

def dumpster():
    m = Kit(15); G, G2, D = '#3f5f50', '#345044', '#222628'
    W, Zf, Zb = .95, .55, -.55
    def side(y, w, zf, zb): return [V(-w, y, zf), V(w, y, zf), V(w, y, zb), V(-w, y, zb)]
    low, high = side(.22, W - .07, Zf - .09, Zb + .03), side(1.2, W, Zf, Zb)
    for i in range(4): j = (i + 1) % 4; m.poly([low[i], low[j], high[j], high[i]], G, 'paint')
    m.poly(low[::-1], G2, 'paint')
    for i in range(4):                                        # rim
        j = (i + 1) % 4; m.tube([high[i], high[j]], .032, G2, 'paint', 6)
    for x in (-.62, -.2, .22, .64): m.box((x, .69, Zf - .033), (.07, .9, .05), G2, 'paint', rot('x', 5.3))
    for s in (-1, 1):
        for y in (.5, .98): m.box((s * (W - .02 - (1.2 - y) * .07), y, 0), (.05, .09, 1.0), G2, 'paint')
        m.tube([(s * (W + .06), .98, -.22), (s * (W + .06), .98, .22)], .03, D, 'steel')
    # two lids, one shut and one half open
    for s, a in ((-1, 6), (1, -34)):
        n = m.mark(); m.box((s * .485, .03, .57), (.93, .045, 1.16), '#26292b', 'plastic', bev=.02)
        for z in (.2, .5, .8, 1.02): m.box((s * .485, .062, z), (.82, .022, .07), '#2c3032', 'plastic')
        m.move(n, rot('x', a), (0, 1.22, -.56))
    for i in range(6): trash_bag(m, (m.rng.uniform(.15, .7), .93, m.rng.uniform(-.25, .2)), .22)
    for x in (-.74, .74):
        for z in (-.4, .36):
            m.tube([(x - .035, .09, z), (x + .035, .09, z)], .09, '#1e1f20', 'rubber', 12); m.box((x, .19, z), (.12, .07, .14), '#55585a', 'steel')
    return m

def sign_fallen():
    m = Kit(16); G = '#1f6b4a'; W = '#d9ddd6'
    n = m.mark()
    m.box((0, 0, 0), (2.4, .05, 1.2), G, 'paint')
    for y in (.028, ):
        for x, z, w, d in ((0, .53, 2.26, .035), (0, -.53, 2.26, .035), (1.13, 0, .035, 1.09), (-1.13, 0, .035, 1.09)): m.box((x, y, z), (w, .006, d), W, 'paint', bev=.001)
    # an arrow and blank bars where the writing was
    m.poly([(-.95, .029, -.06), (-.95, .029, .06), (-.62, .029, .06), (-.62, .029, -.06)][::1], W, 'paint')
    m.poly([(-.62, .029, -.15), (-.62, .029, .15), (-.4, .029, 0)], W, 'paint')
    for x, z, w in ((.1, -.2, .5), (.68, -.2, .42), (.2, .12, .68), (.78, .12, .26)): m.box((x, .028, z), (w, .006, .13), '#b7c4ba', 'paint', bev=.001)
    for z in (-.3, .3): m.box((0, -.045, z), (2.3, .04, .08), '#7d8285', 'steel')
    m.move(n, rot('y', -12) @ rot('z', 4) @ rot('x', -5), (-.7, .17, .1))
    # its post, snapped off and lying under one edge
    m.tube([(-.6, .08, .5), (.9, .09, .42), (2.9, .075, .35)], .068, '#9a9fa2', 'steel', 12)
    m.tube([(2.9, .075, .35), (3.05, .09, .33)], [.075, .03], '#6c5142', 'rust', 8)
    for x in (.4, .9): m.box((x, .09, .45), (.06, .2, .2), '#7d8285', 'steel')
    for i in range(10): brick(m, spot(m, .4) + V(2.9, 0, .4), tuple(m.rng.uniform(.04, .13, 3)), '#8a867e', 'concrete')
    return m

def pole_fallen():
    """a concrete power pole lying along +x from its broken stump at x = 0, wires trailing"""
    m = Kit(17); C = '#aaa69c'
    m.tube([(0, -.02, 0), (0, .45, 0)], [.19, .185], C, 'concrete', 14)
    for i in range(7): a = i * .9; p = V(.13 * math.cos(a), .42, .13 * math.sin(a)); m.tube([p, p + V(.04 * math.cos(a) + .1, m.rng.uniform(.1, .28), .04 * math.sin(a))], .009, '#70503c', 'rust', 5)
    A, B = V(.55, .2, .05), V(8.4, .5, .15); at = lambda f: A + (B - A) * f; r = lambda f: .185 - .075 * f
    m.tube([at(f) for f in np.linspace(0, 1, 9)], [r(f) for f in np.linspace(0, 1, 9)], C, 'concrete', 14)
    for i in range(6): m.tube([at(.03 + i * .027), at(.03 + (i + 1) * .027)], r(.03 + i * .027) + .008, '#2a2b2c' if i % 2 else '#c99a1e', 'paint', 14, cap=False)
    for f in (.93, .83):
        c = at(f) + V(0, 0, 0); ends = [c + V(0, -.36 * (1 if f > .9 else .9), -1.0), c + V(0, .42, 1.0)]
        m.tube(ends, .045, '#7c8285', 'steel', 6)
        for t in (.08, .3, .7, .92): p = ends[0] + (ends[1] - ends[0]) * t; m.tube([p, p + V(.02, .15, 0)], [.045, .03], '#70402e', 'flat', 8, gloss=True)
    m.tube([at(.68) + V(0, -.1, 0), at(.68) + V(0, .55, .05)], .23, '#8f9694', 'paint', 14)
    for k, (z0, z1, x1) in enumerate(((-.9, -1.7, 2.5), (-.45, -.9, 3.6), (.5, 1.3, 1.8), (.9, 2.0, 4.2))):
        f = .93 if k % 2 == 0 else .83; s = at(f) + V(0, .1 + .25 * (z0 > 0) - .25 * (z0 < 0), z0)
        path = [s, s + V(-.3, -.1, (z1 - z0) * .15), V(s[0] - 1.0, .03, (z0 + z1) / 2), V(x1 + 1.3, .02, z1 + math.sin(k * 2) * .5), V(x1 + .6, .015, z1 * .8), V(x1, .015, z1 + .3), V(x1 - .6, .015, z1)]
        dense = []
        for i in range(len(path) - 1):
            p0, p1, p2, p3 = path[max(i - 1, 0)], path[i], path[i + 1], path[min(i + 2, len(path) - 1)]
            for t in np.linspace(0, 1, 7)[:-1]:
                q = .5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3); q[1] = max(q[1], .015); dense.append(q)
        m.tube(dense + [path[-1]], .014, '#242526', 'rubber', 5)
    for i in range(16): brick(m, spot(m, .7) + V(.3, 0, 0), tuple(m.rng.uniform(.04, .15, 3)), '#98948a', 'concrete')
    return m

def rail(m, a, b, h=1.0, col='#7a7f82', tile='steel', every=.9, r=.03):
    a, b = V(*a), V(*b); L = np.linalg.norm(b - a); n = max(1, round(L / every))
    for i in range(n + 1): p = a + (b - a) * i / n; m.tube([p, p + V(0, h, 0)], r, col, tile, 6)
    for y in (h, h * .55): m.tube([a + V(0, y, 0), b + V(0, y, 0)], r * 1.1, col, tile, 6)

def footbridge():
    """a covered road footbridge: deck along x (clear span 16 m, 4.6 m under it), one stair down at each end towards +z"""
    m = Kit(18); C, P, R = '#a9a59b', '#7f9390', '#647a78'
    H, L, w = 5.1, 9.2, 1.15
    m.box((0, H - .12, 0), (2 * L, .2, 2 * w), C, 'concrete')
    m.box((0, H - .012, 0), (2 * L - .1, .03, 2 * w - .2), '#77756e', 'asphalt', bev=.002)
    for z in (-w, w): m.box((0, H - .33, z * .97), (2 * L, .5, .16), P, 'paint', bev=.03)
    for x in np.arange(-L + .6, L, 1.55): m.box((x, H - .33, w), (.07, .46, .05), R, 'paint')
    for z in (-w + .06, w - .06):
        a, b = (-L + 1.9 if z > 0 else -L, H, z), (L - 1.9 if z > 0 else L, H, z); rail(m, a, b, 1.1, R, 'paint', 1.0, .035)
        m.box(((a[0] + b[0]) / 2, H + .4, z), (b[0] - a[0], .7, .03), P, 'ribbed')
    for x in np.arange(-L + .1, L, 3.0):
        for z in (-w + .06, w - .06): m.tube([(x, H + 1.0, z), (x, H + 2.35, z)], .045, R, 'paint', 8)
    n = 0
    for x0, x1 in ((-L, -3.2), (-3.2, 2.9), (2.9, L)):          # roof sheets, the middle one torn and sagging
        k = m.mark(); m.box(((x0 + x1) / 2, H + 2.42, 0), (x1 - x0 - .06, .07, 2 * w + .3), '#8d9a98' if n != 1 else '#83705f', 'ribbed' if n != 1 else 'rust')
        if n == 1: m.move(k, t=(0, -H - 2.42, 0)); m.move(k, rot('z', -5) @ rot('x', 7), (0, H + 2.2, 0))
        n += 1
    for x in (-L + 1.9 + 1.2, L - 1.9 - 1.2):
        m.tube([(x, 0, 0), (x, H - .5, 0)], .3, C, 'concrete', 16); m.box((x, H - .42, 0), (.9, .36, 2 * w + .1), C, 'concrete', bev=.05)
        m.tube([(x, 0, 0), (x, .5, 0)], .32, '#c99a1e', 'paint', 16)
    steps, run = 26, 8.4
    for s in (-1, 1):
        x = s * (L - .9)
        for i in range(steps):
            y = H * (steps - i) / (steps + 1); z = w + run * (i + .5) / steps; m.box((x, y - .06, z), (1.7, .12, run / steps + .04), C, 'concrete')
        for e in (-.9, .9):
            a, b = V(x + e, H - .25, w), V(x + e, .2, w + run - .2)
            d = b - a; ang = math.degrees(math.atan2(-d[1], d[2])); m.box((a + b) / 2, (.1, .42, np.linalg.norm(d)), P, 'paint', rot('x', ang))
            top, bot = V(x + e, H, w), V(x + e, H / (steps + 1), w + run)
            for i in range(9): p = top + (bot - top) * i / 8; m.tube([p, p + V(0, 1.05, 0)], .03, R, 'paint', 6)
            for h in (1.05, .6): m.tube([top + V(0, h, 0), bot + V(0, h, 0)], .034, R, 'paint', 6)
        rail(m, (x - .9, H, -w + .06), (x + .9, H, -w + .06), 1.1, R, 'paint', .9, .035)
        m.tube([(x, 0, w + run * .55), (x, H * .42, w + run * .55)], .14, C, 'concrete', 12)
    return m

def fire_escape():
    """iron fire escape on a wall (back at z = 0): three landings 3 m apart with stairs between, a drop ladder below"""
    m = Kit(19); I, J = '#2f3132', '#4a3a30'
    W, D, H = 3.0, 1.05, 3.0
    for k in range(3):
        y = 3.0 + k * H
        for x in np.arange(-W / 2 + .04, W / 2, .13): 
            if k == 2 or not (-1.2 < x < 1.2): m.box((x, y, D / 2), (.04, .03, D), I, 'rust', bev=.003)
        for x in np.arange(-W / 2 + .04, W / 2, .13):
            if k < 2 and -1.2 < x < 1.2: m.box((x, y, .24), (.04, .03, .46), I, 'rust', bev=.003)
        for z in (.03, D, .48 if k < 2 else .5): m.box((0, y - .02, z), (W, .07, .05), I, 'rust')
        for x in (-W / 2, W / 2):
            m.box((x, y - .02, D / 2), (.05, .07, D), I, 'rust'); m.tube([(x, y - .75, .03), (x, y - .05, D - .08)], .024, I, 'rust', 6); m.box((x, y - .4, .02), (.09, .9, .04), J, 'rust')
        rail(m, (-W / 2, y, D), (W / 2, y, D), 1.0, I, 'rust', .25 if False else .3, .014)
        for x in (-W / 2, W / 2): rail(m, (x, y, .04), (x, y, D), 1.0, I, 'rust', .34, .014)
        if k < 2:                                             # stair to the next landing
            s = 1 if k % 2 == 0 else -1; a, b = V(-1.15 * s, y, .75), V(1.0 * s, y + H, .75)
            for e in (-.26, .26):
                m.tube([a + V(0, 0, e), b + V(0, 0, e)], .032, I, 'rust', 6); m.tube([a + V(0, .9, e), b + V(0, .9, e)], .018, I, 'rust', 6)
                for f in (.0, .33, .66, 1): p = a + (b - a) * f + V(0, 0, e); m.tube([p, p + V(0, .9, 0)], .014, I, 'rust', 5)
            for i in range(1, 14): p = a + (b - a) * i / 14; m.box(p, (.2, .025, .54), I, 'rust', bev=.003)
    for x in (.7, 1.12): m.tube([(x, .9, D + .05), (x, 3.9, D + .05)], .022, I, 'rust', 6)
    for y in np.arange(1.05, 3.0, .28): m.tube([(.7, y, D + .05), (1.12, y, D + .05)], .013, I, 'rust', 5)
    return m

def pouch(m, c, size, col, tile='canvas', R=None):
    R = np.eye(3) if R is None else R; m.box(c, size, col, tile, R, bev=min(size) * .3)
    m.box(V(*c) + R @ V(0, size[1] * .3, size[2] * .5), (size[0] * 1.03, size[1] * .28, .02), col, tile, R, bev=.008)

def military_backpack():
    """about 0.52 m tall; the straps and back panel face -z, the pockets +z"""
    m = Kit(20); A, B, S = '#77735a', '#69654e', '#55533f'
    loft_y = [(0, .13, .08), (.02, .155, .1), (.12, .17, .115), (.32, .165, .11), (.44, .15, .09), (.5, .10, .06), (.52, .05, .03)]
    def ring(y, w, d, n=18):
        return [V(w * math.copysign(abs(math.cos(t)) ** .55, math.cos(t)), y + .006 * math.sin(5 * t + y * 30), d * math.copysign(abs(math.sin(t)) ** .55, math.sin(t))) for t in np.arange(n) * 2 * math.pi / n]
    m.rings([ring(*r) for r in loft_y], A, 'canvas')
    pouch(m, (0, .12, .135), (.25, .17, .075), A); pouch(m, (0, .32, .128), (.22, .16, .05), B)
    for s in (-1, 1): pouch(m, (s * .2, .15, .0), (.075, .22, .14), B)
    m.box((0, .465, .055), (.25, .05, .11), B, 'canvas', rot('x', 28), bev=.02)
    for i in range(3):                                        # webbing rows
        for z, y0, w in ((.175, .075 + i * .045, .24),): m.box((0, y0, z), (w, .018, .008), S, 'canvas', bev=.002)
    for y in (.29, .345): m.box((0, y, .157), (.2, .017, .008), S, 'canvas', bev=.002)
    for s in (-1, 1):
        m.tube([(s * .085, .50, .05), (s * .09, .4, .14), (s * .09, .22, .185), (s * .09, .06, .175)], .009, S, 'canvas', 6)
        for y, z in ((.24, .19), (.4, .148)): m.box((s * .09, y, z), (.04, .03, .02), '#2a2b26', 'plastic')
        P = [(s * .06, .485, -.075), (s * .085, .44, -.15), (s * .1, .3, -.17), (s * .115, .16, -.15), (s * .14, .05, -.1)]
        m.rings([[V(*p) + V(dx, 0, dz) for dx, dz in ((-.028, -.012), (.028, -.012), (.028, .012), (-.028, .012))] for p in P], S, 'canvas', smooth=False)
        for y in (.13, .36): m.box((s * .166, y, .06), (.02, .026, .13), S, 'canvas')
    m.tube([(-.05, .5, -.05), (-.035, .56, -.05), (.035, .56, -.05), (.05, .5, -.05)], .011, S, 'canvas', 8)
    m.box((0, .25, -.112), (.22, .34, .03), S, 'canvas', bev=.014)
    return m

def arm_bandage():
    """a gauze wrap with a blood patch towards +z, for an upper arm along y: inner radius 0.058 m, 0.11 m tall, centred on the axis"""
    m = Kit(21); n = 64
    spots = [(.0, .058, .017), (.012, .05, .013), (-.016, .064, .011), (.02, .07, .007), (.006, .036, .007), (-.024, .046, .005), (.034, .055, .004), (.004, .02, .003)]   # blood: (round the arm, height, radius), uneven blots
    Y = np.linspace(0, .11, 34); P = []
    for y in Y:                                               # one wrapped tube; the layers of gauze show as small steps
        lay = (y * 34 + .35 * math.sin(y * 90)) % 1
        P.append([V((.0622 + .0024 * lay + e) * math.sin(t), y + .004 * math.sin(t + 1) * math.sin(math.pi * y / .11), (.0622 + .0024 * lay + e) * math.cos(t)) for t, e in ((t, .0005 * math.sin(9 * t + y * 200)) for t in np.arange(n) * 2 * math.pi / n)])
    for i in range(len(Y) - 1):
        for j in range(n):
            q = [P[i][j], P[i][(j + 1) % n], P[i + 1][(j + 1) % n], P[i + 1][j]]; nn = [V(p[0], 0, p[2]) / math.hypot(p[0], p[2]) for p in q]
            for ix in ((0, 1, 2), (0, 2, 3)):
                c = sum(q[k] for k in ix) / 3; u = math.atan2(c[0], c[2]) * .064
                d = min(math.hypot(u - a_, (c[1] - y_) * 1.2) / r for a_, y_, r in spots) + .28 * math.sin(u * 700 + c[1] * 310) * math.sin(c[1] * 520 - u * 230)
                col = '#63110d' if d < .7 else '#86291d' if d < 1.0 else '#b9806a' if d < 1.3 else '#d9d3c4'
                m.tri([q[k] for k in ix], col, 'burlap', [nn[k] for k in ix])
    m.box((-.052, .05, -.043), (.03, .014, .006), '#c9c2ae', 'burlap', rot('y', 50))
    m.tube([(-.05, .03, -.045), (-.062, -.005, -.052), (-.058, -.03, -.05)], .004, '#cfc8b6', 'burlap', 5)
    m.ground(0)
    return m

# name: (folder, zh, builder, options, note)
MODELS = {
 'scooter_fallen': ('vehicles/wrecks', '倒地機車', lambda: scooter(False), {}, '側倒、散落碎片'),
 'scooter_burnt': ('vehicles/wrecks', '燒毀機車', lambda: scooter(True), {'grime': .5}, '只剩鐵架和輪框'),
 'litter_bricks': ('street', '碎磚碎石', litter_bricks, {'grime': .25}, '約 2.6 m 一片，可轉向重複撒'),
 'litter_glass': ('street', '碎玻璃', litter_glass, {'grime': .1, 'ao': False}, '約 2 m 一片，可重複撒'),
 'litter_paper': ('street', '紙屑紙板', litter_paper, {'grime': .3}, '約 2.6 m 一片，可重複撒'),
 'dumpster': ('street', '子母車', dumpster, {}, '一蓋半開'),
 'trash_bags': ('street', '黑垃圾袋堆', trash_bags, {'grime': .2}, ''),
 'sign_fallen': ('street', '倒下的路牌', sign_fallen, {}, '綠底、無文字'),
 'pole_fallen': ('street', '倒下的電線桿', pole_fallen, {}, '斷樁在原點，桿往 +x，電線拖地'),
 'footbridge': ('street', '天橋', footbridge, {'mx': 2.2, 'grime': .4}, '橋面沿 x 長 18.4 m，橋下淨高 4.6 m，兩端樓梯往 +z'),
 'fire_escape': ('street', '鐵製防火梯', fire_escape, {'mx': 1.3}, '背面 z = 0 貼牆，三層平台'),
 'military_backpack': ('props', '軍用後背包', military_backpack, {'mx': .09, 'grime': .25}, '背帶朝 -z'),
 'arm_bandage': ('props', '手臂包紮帶', arm_bandage, {'ao': False, 'grime': .1, 'mx': .05}, '套上臂，內徑 11.6 cm'),
}

def register(name, folder, zh, info, note):
    F = os.path.join(REAL, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    key, czh = {'vehicles/wrecks': ('wrecks', '毀損車輛'), 'street': ('street', '街道殘骸'), 'props': ('props', '道具')}[folder]
    cats = ix['categories']; key = next((k for k, c in cats.items() if c['zh'] == czh), key)
    I = cats.setdefault(key, {'zh': czh, 'items': {}})['items']; it = I.setdefault(name, {'zh': zh}); it.update(info); it.setdefault('parts', [])
    if note: it['note'] = note
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))

if __name__ == '__main__':
    want = [a for a in sys.argv[1:] if a != '--tex']
    if '--tex' in sys.argv or not os.path.exists(TEX): atlas(TEX)
    for name, (folder, zh, make, opt, note) in MODELS.items():
        if want and name not in want: continue
        info = make().save(folder, name, os.path.relpath(TEX, os.path.join(REAL, folder)).replace(os.sep, '/'), **opt); register(name, folder, zh, info, note)
