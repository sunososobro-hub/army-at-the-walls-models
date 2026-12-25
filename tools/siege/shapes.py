"""The siege game's tree. (tent, war drum, millstone and the two roofs moved to camp.py.) The game stretches it, so sizes and origin must stay as
games/army-at-the-walls/README.md says.
<<<<<<< HEAD
  python3 tools/siege/shapes.py      rebuilds games/army-at-the-walls/mods/tree.glb"""
=======
  python3 tools/siege/shapes.py      rebuilds styles/three-kingdoms/lowpoly/nature/tree.glb"""
>>>>>>> origin/main
import math, os, random, sys
import where
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbkit import Mesh
<<<<<<< HEAD
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../games/army-at-the-walls/mods')
=======
OUT = None
>>>>>>> origin/main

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

if __name__ == '__main__':
<<<<<<< HEAD
    for n in sys.argv[1:] or ['tree']: globals()[n]().save(os.path.join(OUT, n + '.glb'), n)
=======
    for n in sys.argv[1:] or ['tree']: globals()[n]().save(where.put(n, OUT), n)
>>>>>>> origin/main
