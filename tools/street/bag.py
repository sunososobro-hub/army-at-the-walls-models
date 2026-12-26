"""A full plastic shopping bag as people carry it home: bulging, pink and white stripes, two loop handles in the hand. Low-poly, vertex colours, no text.
  python3 tools/street/bag.py        needs numpy; writes the file and its line in index.json
Same frame as build.py: metres, lowest point at y = 0, the wide side along z (the walking direction). The hand is at the top, y = .46."""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
from furniture import Kit, V, ramp

PALE, STRIPE, KNOT = '#ece3d6', '#cf6a62', '#c25049'
N = 16                                                          # corners round the bag
# height, half width (x), half depth (z), how square: sags below the middle, pulled together under the handles
RINGS = [(.0, .045, .1, 2.6), (.022, .076, .148, 2.8), (.1, .095, .172, 2.7), (.19, .088, .165, 2.5), (.265, .062, .15, 2.2), (.315, .03, .125, 2.)]


def shopping_bag():
    m = Kit(); P = []
    for i, (y, a, b, e) in enumerate(RINGS):
        ring = []
        for k in range(N):
            t = 2 * math.pi * (k + .5) / N; c, s = math.cos(t), math.sin(t); r = (abs(c) ** e + abs(s) ** e) ** (-1 / e)
            dent = 1 + (.05 if (k + i) % 3 == 0 else -.03 if (k * 2 + i) % 5 == 0 else 0) * (1 if 0 < i < 5 else 0)       # what is inside pushes out here and there
            ring.append(V(a * r * c * dent, y + (.012 * math.sin(3 * t + i) if 1 < i < 5 else 0), b * r * s * dent))
        P.append(ring)
    m.face(P[0][::-1], PALE, 20, (0, -1, 0))
    for i in range(len(P) - 1):
        for k in range(N):
            j = (k + 1) % N; mid = (P[i][k] + P[i + 1][j]) / 2; out = V(mid[0], .0, mid[2] * .5); col = STRIPE if k % 2 else PALE
            m.face([P[i][k], P[i][j], P[i + 1][j]], col, 38, out); m.face([P[i][k], P[i + 1][j], P[i + 1][k]], col, 38, out)
    m.face(P[-1], '#b9aea0', 20, (0, 1, 0))                     # looking into the folds of the mouth
    for x in (-.012, .012):                                     # the handles: each a strap from one corner of the mouth to the other, both in one hand
        m.bar([(x * 1.6, .3, -.115), (x * 1.2, .385, -.07), (x, .447, -.022), (x, .447, .022), (x * 1.2, .385, .07), (x * 1.6, .3, .115)], .016, .02, KNOT, caps=(0, 0), crease=70)
    m.shade = lambda p, n: (.74 + .26 * ramp(p[1], 0, .12)) * (.86 if n[1] < -.4 else 1); return m


if __name__ == '__main__':
    F = os.path.join(build.OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); I = ix['categories']['handheld']['items']; name = 'shopping_bag'
    I.setdefault(name, {'zh': '塑膠提袋', 'file': f'handheld/{name}.glb'}).update(shopping_bag().save('handheld', name))
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
    print(name, I[name], os.path.getsize(f'{build.OUT}/handheld/{name}.glb'))
