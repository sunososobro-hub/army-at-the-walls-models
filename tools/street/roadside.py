"""What stands on a Taiwanese sidewalk: a street lamp, a transformer cabinet, a pair of post boxes, a traffic cone. Low-poly, vertex colours, no text and no brand.
  python3 tools/street/roadside.py        needs numpy; writes the files and their lines in index.json. Then python3 tools/catalog.py --update and photos (tools/shots.mjs)
Same frame as build.py: metres, ground at y = 0, one mesh, one primitive, one material `paint`. Fronts face +z; the lamp stands at the origin and its arm reaches to +z, over the road. No power: its glass is dark.
Colours stay flat inside a triangle: one game looks them up in a palette by vertex."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
from build import CONCRETE
from furniture import Kit, V, sin, cos, pi

ZINC, ZINC2, GLASS, BLACK = '#99a09f', '#868d8d', '#c4c3b2', '#2a2b2c'

def street_lamp():                      # galvanised, 8 m, one arm that bends out over the lane, a flat head at its end
    m = Kit(); n = 10; r = lambda y: .095 - .0055 * y
    m.block(-.26, -.5, -.26, .26, .04, .26, CONCRETE, 'y'); m.block(-.17, .04, -.17, .17, .062, .17, ZINC2, 'y')
    for a in range(4): t = pi / 4 + a * pi / 2; m.lathe([(.017, .06), (.015, .1)], 5, ZINC2, (.185 * cos(t), 0, .185 * sin(t)), crease=20)
    m.lathe([(r(.06) + .028, .06, ZINC2), (r(.22), .22)], n, ZINC, crease=60, cap=False)
    m.lathe([(r(y), y) for y in (.22, 3, 7.2)], n, ZINC, crease=60, cap=False)
    m.block(-.05, .62, .07, .05, .98, .1, ZINC2, 'z'); m.block(.02, .78, .1, .035, .83, .108, BLACK, 'z')            # hatch for the fuse, and its lock
    path = [V(0, 7.15, 0), V(0, 7.55, .1), V(0, 7.84, .38), V(0, 7.98, .85), V(0, 8.05, 1.55)]
    for i, (a, b) in enumerate(zip(path, path[1:])):
        d = b - a; l = float(np.linalg.norm(d)); w = lambda k: .056 - .004 * k; m.lathe([(w(i), -.012 if i else 0), (w(i + 1), l + .012)], 8, ZINC, a, d, crease=70, cap=i == len(path) - 2)
    a, b, h = 1.42, 2.12, 8.06                                                                                     # the head, wider in the middle, dark glass below
    top = [(-.07, a), (.07, a), (.15, a + .2), (.15, b - .12), (.09, b), (-.09, b), (-.15, b - .12), (-.15, a + .2)]
    low = [(x * 1.06, z) for x, z in top]; P = lambda q, y, k=1.: [V(x * k, y, z) for x, z in q]
    m.face(P(top, h + .075, .72), ZINC2, 20, (0, 1, 0)); m.face(P(low, h - .02), ZINC2, 20, (0, -1, 0)); m.face(P([(x * .78, a + .2 + (z - a) * .68) for x, z in top], h - .026), GLASS, 20, (0, -1, 0))
    A, B = P(low, h - .02), P(top, h + .075, .72)
    for i in range(8): j = (i + 1) % 8; q = [A[i], A[j], B[j], B[i]]; m.face(q, ZINC2, 50, sum(q) / 4 - V(0, h, (a + b) / 2))
    return m

def transformer_box():                  # the grey-green cabinets of the power company: two pairs of doors, louvres, a pitched lid, a concrete foot
    m = Kit(); G, G2, LID, DARK = '#7f8f7c', '#75856f', '#8b9a87', '#4b574a'; w, h, d = .8, 1.38, .42
    m.block(-w - .07, -.3, -d - .07, w + .07, .14, d + .07, CONCRETE, 'y'); m.block(-w, .14, -d, w, h, d, G, 'yY')
    a, e = h, h + .07; A = [V(x * (w + .04), a, z * (d + .04)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; B = [V(x * (w - .02), e, z * (d - .06)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.face(B, LID, 20, (0, 1, 0)); m.face(A, DARK, 20, (0, -1, 0))
    for i in range(4): j = (i + 1) % 4; q = [A[i], A[j], B[j], B[i]]; m.face(q, LID, 20, sum(q) / 4 - V(0, a - .2, 0))
    for s in (1, -1):                                                                                              # the same doors in front and behind
        side = 'z' if s > 0 else 'Z'; Z = lambda f, g: (min(s * f, s * g), max(s * f, s * g))
        for k in range(4):
            x = -w + .03 + k * (2 * w - .06) / 4; x1 = x + (2 * w - .06) / 4 - .015; z = Z(d, d + .016)
            m.block(x, .2, z[0], x1, h - .05, z[1], G2 if k % 2 else LID, side)
            for i in range(4):
                for y in (.3, h - .4): z = Z(d + .016, d + .026); m.block(x + .06, y + i * .055, z[0], x1 - .06, y + .022 + i * .055, z[1], DARK, side)
        for x in (-w / 2 - .008, w / 2 - .008): z = Z(d + .016, d + .045); m.block(x - .035, .72, z[0], x - .01, .86, z[1], BLACK, side)
    q = [(.1, .64), (.3, .64), (.2, .81)]; m.flat(q, d + .02, '#d9b52a'); m.flat([(.1925, .675), (.2075, .675), (.216, .74), (.185, .74)], d + .023, BLACK)      # warning triangle
    return m

def mailbox_pair():                     # green for ordinary, red for fast mail, side by side on one foot. No emblem
    m = Kit(); m.block(-.62, -.2, -.24, .62, .1, .24, CONCRETE, 'y')
    for x, col, deep in ((-.3, '#2c6e4c', '#1f5138'), (.3, '#b5352b', '#86251e')):
        w, d = .25, .2; m.block(x - .17, .1, -.13, x + .17, .32, .13, deep, 'yY'); m.block(x - w, .32, -d, x + w, 1.22, d, col, 'Y')
        arc = [(w * cos(t), 1.22 + .16 * sin(t)) for t in (pi * i / 8 for i in range(9))]                          # round top
        for z in (d, -d): m.face([V(x + a, b, z) for a, b in arc], col, 20, (0, 0, z))
        for (a, b), (c, e) in zip(arc, arc[1:]): m.face([V(x + a, b, d), V(x + c, e, d), V(x + c, e, -d), V(x + a, b, -d)], col, 60, (a + c, b + e - 2.44, 0))
        m.block(x - .17, 1.1, d, x + .17, 1.18, d + .035, deep, 'z'); m.block(x - .14, 1.115, d + .035, x + .14, 1.14, d + .037, BLACK, 'z')      # slot under a lip
        m.block(x - .18, .42, d, x + .18, .8, d + .012, deep, 'z'); m.block(x - .17, .43, d + .012, x + .17, .79, d + .018, col, 'z'); m.block(x + .12, .6, d + .018, x + .145, .64, d + .03, ZINC, 'z')
        m.block(x - .12, .88, d, x + .12, 1.03, d + .006, '#dcdad0', 'z')                                          # plate with the hours, nothing legible
    return m

def traffic_cone():                     # keeps a parking space free
    m = Kit(); O, W = '#d9562b', '#e4e2da'; m.block(-.19, 0, -.19, .19, .03, .19, '#b5451f', 'y'); r = lambda y: .13 - .155 * y
    m.lathe([(r(.03) + .008, .03, O), (r(.26), .26, W), (r(.4), .4, O), (r(.5), .5, W), (r(.6), .6, O), (r(.7), .7)], 12, O, crease=60); return m

if __name__ == '__main__':
    F = os.path.join(build.OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); items = ix['categories']['street']['items']
    for f, zh in ((street_lamp, '路燈'), (transformer_box, '變電箱'), (mailbox_pair, '郵筒（一對）'), (traffic_cone, '交通錐')): items[f.__name__] = {'zh': zh, **f().save('street', f.__name__)}; print(items[f.__name__])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
