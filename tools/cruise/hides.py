"""Places to hide in, for the cruise ship: each one opens. python3 tools/cruise/hides.py [name ...]
+z faces whoever searches it; the parts a game moves are separate nodes, named in the note."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__)); from kit import *; import ship
import json, time; from ship import ROOT, ZH, shape, S, pic, sn, cs, pi, lin; from shapes import drape, sheet, rect
S.clear(); MATS['Bin'] = dict(col=(.05, .13, .085), r=.45)
def around(m, mat, hem, w, d, y, z=0, sides=1, n=12, amp=.018, fl=.02, x=0):
    """cloth to the floor on all sides of a box; the +z side is the node `cloth`"""
    a, b = w / 2, d / 2
    with m.part('cloth', (0, 0, 0)): drape(m, mat, [(x + q, z + b) for q in lin(-a - .03, a + .03, 9)], .012, y, amp, n, 8, fl, seed=3, close=False, hem=hem)
    for s in (-1, 1): drape(m, mat, [(x + s * a, z - s * q) for q in lin(-b, b, 9)], .012, y, amp, max(4, int(n * d / w)), 6, fl, seed=5 + s, close=False, hem=hem)
    if sides > 1: drape(m, mat, [(x - q, z - b) for q in lin(-a, a, 9)], .012, y, amp, n, 6, fl, seed=8, close=False, hem=hem)
# roulette_skirt is made by hiding.py
# lounger_towel is made by hiding.py
# grand_piano is made by hiding.py
# luggage_pile is made by service.py
@shape('furniture', '大垃圾車', '蓋子是獨立零件 lid，軸心在後緣；黑垃圾袋是 bags')
def trash_cart(m):
    W, D, H = 1.2, .82, 1.0; m.box('Bin', 0, .2, 0, W - .1, .04, D - .1, .006)
    for s in (-1, 1): m.box('Bin', s * W / 2, .6, 0, .04, .82, D, .01); m.box('Bin', 0, .6, s * D / 2, W, .82, .04, .01); m.box('Steel', 0, H, s * D / 2, W + .06, .05, .06, .01); m.box('Steel', s * W / 2, H, 0, .06, .05, D, .01); [m.cyl('Black', s * .45, .09, z, .09, .05, 14, 'x') for z in (-.28, .28)]; [m.box('Bin', s * x, .6, D / 2 + .025, .05, .76, .02, .005) for x in (.2, .45)]
    m.box('Porcelain', 0, .72, D / 2 + .024, .3, .2, .006, .002); m.tube('Steel', [(-.4, .86, -D / 2 - .02), (-.38, .96, -D / 2 - .12), (.38, .96, -D / 2 - .12), (.4, .86, -D / 2 - .02)], .016, 8)
    with m.part('lid', (0, H + .03, -D / 2)): m.box('Bin', 0, H + .05, 0, W + .05, .04, D + .05, .015); m.box('Bin', 0, H + .08, 0, W - .2, .03, D - .2, .012); m.tube('Steel', [(-.12, H + .07, D / 2), (-.1, H + .1, D / 2 + .04), (.1, H + .1, D / 2 + .04), (.12, H + .07, D / 2)], .01, 6)
    with m.part('bags', (0, 0, 0)): [m.ball('Black', x, .82, z, r, 14, .75) or m.lathe('Black', [(.02, 0), (.05, .07), (.0, .06)], 8, x, .82 + r * .72, z) for x, z, r in ((-.4, .16, .2), (.38, .2, .19), (.42, -.18, .2), (-.38, -.2, .19))]
# hedge_box is made by hedge.py
# beach_cabin is made by leisure.py
# air_duct is made by service.py
# ad_board is made by leisure.py
if __name__ == '__main__':
    pick = sys.argv[1:] or list(S); idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in pick:
        cat, zh, note, f, kw = S[n]; cat = PLACE.get(n, cat); t = time.time(); m = Model(n); f(m); os.makedirs(os.path.join(ROOT, cat), exist_ok=True); tri, size = m.save(os.path.join(ROOT, cat, n + '.glb'), '../' * (cat.count('/') + 1) + 'tex/', **kw)
        it = dict(zh=zh, file=f'{cat}/{n}.glb', tris=tri, size=size, parts=[p for p in m.parts if p != 'body']); it.update(note=note) if note else 0; I['categories'].setdefault(cat, dict(zh=PLACE_ZH.get(cat) or ZH[cat], items={}))['items'][n] = it; print(f'{n:20s}{tri:7d} tris {size} {time.time() - t:.0f}s', flush=True)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
