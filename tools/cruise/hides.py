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
# luggage_pile is made by freight.py
# trash_cart is made by carts.py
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
