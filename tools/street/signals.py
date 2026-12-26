"""Taiwanese traffic light: a galvanised pole at the roadside with an arm over the lane, a lying three-lamp head at its end (red on the driver's left) and two heads for walkers on the pole. No power: the lamps are dark glass.
  python3 tools/street/signals.py        needs numpy; writes the file and its line in index.json. Then python3 tools/catalog.py --update and a photo (tools/shots.mjs)
Same frame as build.py: metres, ground at y = 0, one mesh, one primitive, one material `paint`. The pole stands at the origin, the arm reaches to -x, the lamps face +z (towards the traffic coming); the second walkers' head faces -x, across the road."""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
from build import CONCRETE, YELLOW, lin
from furniture import Kit, V, ring2, sin, cos, pi

ZINC, ZINC2, HEAD, FACE, HOOD, INNER = '#99a09f', '#868d8d', '#30373a', '#1d2123', '#272d2f', '#101213'
BLACK, CABINET = '#2a2b2c', '#b3b6af'
RED, AMBER, GREEN = '#521a16', '#54400f', '#143f33'        # glass with nothing behind it

class Signal(Kit):
    """a Kit with parts that can be put down turned about the vertical axis"""
    def put(s, part, at, turn=0.):
        k = Kit(); part(k); at = V(*at); R = np.array([[cos(turn), 0, sin(turn)], [0, 1, 0], [-sin(turn), 0, cos(turn)]])
        for P, f, c, crease in k.T: s.T.append((tuple(R @ p + at for p in P), R @ f, c, crease))

def hood(m, x, y, z, r, l, n=9):
    """visor: a tube cut open below, longer above, seen from outside and inside"""
    A = [-.22 * pi + 1.44 * pi * i / n for i in range(n + 1)]; reach = lambda a: l * (.45 + .55 * max(0, sin(a)))
    P = lambda a, q, e: V(x + (r + e) * cos(a), y + (r + e) * sin(a), z + q)
    for a, b in zip(A, A[1:]):
        o = V(cos((a + b) / 2), sin((a + b) / 2), 0)
        m.face([P(a, 0, .008), P(b, 0, .008), P(b, reach(b), .008), P(a, reach(a), .008)], HOOD, 50, o)
        m.face([P(a, 0, 0), P(b, 0, 0), P(b, reach(b), 0), P(a, reach(a), 0)], INNER, 50, -o)

def lamp(m, x, y, z, r, col):
    dark = '#%02x%02x%02x' % tuple(int(int(col[i:i + 2], 16) * .62) for i in (1, 3, 5))
    m.lathe([(r, 0, dark), (r * .72, .02, col), (r * .3, .034)], 14, col, (x, y, z), (0, 0, 1), crease=60)

def head(m):
    """three lamps lying side by side, middle of the body at the origin"""
    w, h, c = .66, .2, .05
    out = [(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c)]
    m.flat(out, .07, FACE); m.flat([(x * .97, y * .92) for x, y in out], -.09, HEAD, True)
    for i in range(8):
        (a, b), (d, e) = out[i], out[(i + 1) % 8]
        m.face([(a, b, .07), (d, e, .07), (d * .97, e * .92, -.09), (a * .97, b * .92, -.09)], HEAD, 20, ((a + d) / w, (b + e) / h, 0))
    for x in (-.22, .22): m.block(x - .008, -h, .066, x + .008, h, .078, HEAD, 'zyY')               # joints between the three boxes
    for x, col in zip((-.44, 0, .44), (RED, AMBER, GREEN)): lamp(m, x, 0, .072, .15, col); hood(m, x, 0, .07, .172, .3)

def person(m, x, y, z, col, walking):
    q = lambda *p: m.flat([(x + a, y + b) for a, b in p], z, col)
    m.flat(ring2(x, y + .088, .022, 6), z, col)
    if walking: q((-.03, .055), (-.02, -.01), (.02, -.01), (.022, .055)); q((-.02, -.01), (-.062, -.088), (-.036, -.095), (.008, -.01)); q((-.006, -.01), (.038, -.092), (.064, -.082), (.02, -.01)); q((-.03, .055), (-.068, .0), (-.054, -.008), (-.022, .03)); q((.022, .055), (.062, .008), (.05, -.002), (.02, .03))
    else: q((-.04, .055), (-.036, -.02), (.036, -.02), (.04, .055)); q((-.03, -.02), (-.026, -.1), (-.004, -.1), (-.003, -.02)); q((.003, -.02), (.004, -.1), (.026, -.1), (.03, -.02))

def walkers(m):
    """standing red one above, the walking green one below; back of the box at z = 0"""
    m.block(-.165, -.33, 0, .165, .33, .13, HEAD); m.block(-.012, .22, -.09, .012, .27, 0, ZINC2, 'zZ'); m.block(-.012, -.27, -.09, .012, -.22, 0, ZINC2, 'zZ')
    for y, col, go in ((.165, '#5a211c', False), (-.165, '#184c3d', True)):
        m.flat([(-.135, y - .135), (.135, y - .135), (.135, y + .135), (-.135, y + .135)], .134, INNER); person(m, 0, y, .137, col, go)
        t = y + .15
        m.face([(-.155, t, .13), (.155, t, .13), (.155, t - .03, .28), (-.155, t - .03, .28)], HOOD, 20, (0, 1, 0)); m.face([(-.155, t, .13), (.155, t, .13), (.155, t - .03, .28), (-.155, t - .03, .28)], INNER, 20, (0, -1, 0))
        for e in (-1, 1):
            for o in (-1, 1): m.face([(e * .155, t, .13), (e * .155, t - .03, .28), (e * .155, t - .24, .13)], HOOD if o == e else INNER, 20, (o, 0, 0))

def traffic_light():
    m = Signal(); r = lambda y: .118 - .0062 * y; n = 12
    m.block(-.32, -.5, -.32, .32, .035, .32, CONCRETE, 'y'); m.block(-.2, .035, -.2, .2, .06, .2, ZINC2, 'y')
    for x in (-.155, .155):
        for z in (-.155, .155): m.lathe([(.02, .06), (.018, .1)], 5, ZINC2, (x, 0, z), crease=20)
    m.lathe([(r(.06) + .03, .06, ZINC2), (r(.2), .2)], n, ZINC, crease=60, cap=False)
    m.lathe([(r(y), y) for y in (.2, 6.2)] + [(r(6.2) + .008, 6.2), (r(6.2) + .008, 6.24), (.03, 6.29)], n, ZINC, crease=40)
    m.lathe([(r(y) + .004, y, YELLOW if i % 2 == 0 else BLACK) for i, y in enumerate((.35, .55, .75, .95, 1.15, 1.35))], n, YELLOW, crease=60, cap=False)     # warning bands
    tip, foot = V(-4.72, 5.98, 0), V(-.06, 5.62, 0); d = tip - foot; at = lambda t: foot + d * t; l = float(np.linalg.norm(d))
    m.lathe([(.125, -.13), (.125, .13)], 10, ZINC2, (0, 5.62, 0), (0, 1, 0), turn=.3, crease=40); m.lathe([(.1, .1), (.1, .13)], 8, ZINC2, foot, d, crease=20)          # collar and flange
    m.lathe([(.072, .13), (.06, l * .5), (.045, l), (.02, l + .02)], 8, ZINC, foot, d, crease=60, cap=False)
    a, b = V(-.05, 6.17, 0), at(.52) + V(0, .05, 0); m.lathe([(.014, 0), (.014, float(np.linalg.norm(b - a)))], 4, ZINC2, a, b - a, crease=80, cap=False)              # stay
    x0 = -3.98
    for x in (x0 - .42, x0 + .42): y = 5.62 + (5.98 - 5.62) * (x + .06) / -4.66; m.block(x - .025, 5.6, -.062, x + .025, y + .062, .062, ZINC2, 'y')                    # clamps
    m.put(head, (x0, 5.47, .03))
    m.put(walkers, (0, 2.85, .19)); m.put(walkers, (-.19, 2.85, 0), -pi / 2)
    m.block(-.19, 1.55, -.34, .19, 2.15, -.13, CABINET); m.block(-.21, 2.15, -.36, .21, 2.175, -.11, ZINC2); m.block(-.05, 1.6, -.14, .05, 1.65, -.09, ZINC2, 'zZ'); m.block(-.05, 2.02, -.14, .05, 2.07, -.09, ZINC2, 'zZ')
    m.block(-.165, 1.575, -.348, .165, 2.125, -.34, '#a7aaa3', 'Z'); m.block(.1, 1.82, -.362, .13, 1.9, -.348, BLACK, 'Z')
    return m        # no shade(): one game looks colours up in a palette by vertex, a colour that changes inside a triangle comes out as stripes

if __name__ == '__main__':
    F = os.path.join(build.OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); items = ix['categories']['street']['items']
    items['traffic_light'] = {'zh': '紅綠燈', **traffic_light().save('street', 'traffic_light')}; print(items['traffic_light'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
