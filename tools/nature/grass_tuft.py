"""One tuft of green grass for whole meadows: styles/taiwan/lowpoly/nature/grass_tuft.glb. Every blade is real geometry, no texture.
  python3 tools/nature/grass_tuft.py        needs numpy
White, a little uneven from blade to blade: the game gives it its green or its straw (partmoor `grass` mixes root, tip and dry by height). Metres, base at y = 0, 0.3 m high."""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'street'))
import numpy as np
from build import Mesh, OUT

BLADES, HEIGHT, WIDTH, REACH = 10, .3, .0065, .16

def grass_tuft():
    m = Mesh(); r = np.random.default_rng(223)
    for b in range(BLADES):
        a = b / BLADES * 2 * math.pi + r.normal(0, .25); inner = b % 3 == 0; h = HEIGHT * (r.uniform(.85, 1) if inner else r.uniform(.5, .9)); out = REACH * (r.uniform(.15, .4) if inner else r.uniform(.6, 1))
        d = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-math.sin(a), 0, math.cos(a)]); root = d * r.uniform(.01, .045) + s * r.uniform(-.02, .02); turn = r.uniform(-.5, .5); s = s * math.cos(turn) + d * math.sin(turn)
        # a blade stands up first and falls over towards its tip; the tip hangs a little
        P = lambda t: root + d * out * t ** 2 + np.array([0, h * t * (1.12 - .12 * t - (0 if inner else .18 * t ** 3)), 0]); w = lambda t: WIDTH * r_w * (1 - .35 * t); r_w = r.uniform(.8, 1.25)
        n = d * .3 + np.array([0, .95, 0]); g = int(255 * r.uniform(.8, 1)); col = f'#{g:02x}{g:02x}{g:02x}'
        q = [(P(t) - s * w(t), P(t) + s * w(t)) for t in (0, .55)]; tip = P(1)
        for (l0, r0), (l1, r1) in zip(q, q[1:]): m.quad(l0, r0, r1, l1, col, [n] * 4)
        m.tri(q[-1][0], q[-1][1], tip, col, [n] * 3)
    lo = min(p[1] for p in m.p); m.p = [np.array([p[0], p[1] - lo, p[2]]) for p in m.p]
    return m

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    item = {'zh': '草叢（一叢，白底，鋪整片用）', **grass_tuft().save('nature', 'grass_tuft')}; ix['categories']['nature']['items']['grass_tuft'] = item; print(item)
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
