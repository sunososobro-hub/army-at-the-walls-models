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
def suitcase(m, x, y, z, w, h, d, t, mat='Trunk'):
    with m.at(x, y + h / 2, z, rot('y', t)):
        m.box(mat, 0, 0, 0, w, h, d, .025); [m.box('Dark' if mat == 'Trunk' else 'Trunk', s * w * .3, 0, 0, .045, h + .008, d + .008, .004) for s in (-1, 1)]; m.box('Brass', 0, h * .2, d / 2 + .004, .07, .05, .01, .003); m.tube('Dark', [(-.07, h * .32, d / 2), (-.06, h * .32, d / 2 + .035), (.06, h * .32, d / 2 + .035), (.07, h * .32, d / 2)], .01, 6)
@shape('furniture', '行李堆', '高約 1.2 m，後面躲得下人；左右兩疊是獨立零件 pile_L、pile_R，往兩邊推')
def luggage_pile(m):
    for s, n, L in ((-1, 'pile_L', ((.72, .42, .46, 2, 'Trunk'), (.66, .36, .42, -5, 'Costume6'), (.5, .26, .36, 8, 'Costume0'))), (1, 'pile_R', ((.7, .46, .48, -3, 'Costume4'), (.6, .32, .42, 6, 'Trunk'), (.56, .3, .34, -7, 'Costume3')))):
        with m.part(n, (0, 0, 0)):
            y = 0
            for w, h, d, t, k in L: suitcase(m, s * .36, y, .12, w, h, d, t, k); y += h
    with m.part('pile_R', (0, 0, 0)): m.lathe('Costume2', [(0, 0), (.17, 0), (.17, .16), (.16, .17), (0, .17)], 20, .36, 1.08, .12)
@shape('furniture', '大垃圾車', '蓋子是獨立零件 lid，軸心在後緣；黑垃圾袋是 bags')
def trash_cart(m):
    W, D, H = 1.2, .82, 1.0; m.box('Bin', 0, .2, 0, W - .1, .04, D - .1, .006)
    for s in (-1, 1): m.box('Bin', s * W / 2, .6, 0, .04, .82, D, .01); m.box('Bin', 0, .6, s * D / 2, W, .82, .04, .01); m.box('Steel', 0, H, s * D / 2, W + .06, .05, .06, .01); m.box('Steel', s * W / 2, H, 0, .06, .05, D, .01); [m.cyl('Black', s * .45, .09, z, .09, .05, 14, 'x') for z in (-.28, .28)]; [m.box('Bin', s * x, .6, D / 2 + .025, .05, .76, .02, .005) for x in (.2, .45)]
    m.box('Porcelain', 0, .72, D / 2 + .024, .3, .2, .006, .002); m.tube('Steel', [(-.4, .86, -D / 2 - .02), (-.38, .96, -D / 2 - .12), (.38, .96, -D / 2 - .12), (.4, .86, -D / 2 - .02)], .016, 8)
    with m.part('lid', (0, H + .03, -D / 2)): m.box('Bin', 0, H + .05, 0, W + .05, .04, D + .05, .015); m.box('Bin', 0, H + .08, 0, W - .2, .03, D - .2, .012); m.tube('Steel', [(-.12, H + .07, D / 2), (-.1, H + .1, D / 2 + .04), (.1, H + .1, D / 2 + .04), (.12, H + .07, D / 2)], .01, 6)
    with m.part('bags', (0, 0, 0)): [m.ball('Black', x, .82, z, r, 14, .75) or m.lathe('Black', [(.02, 0), (.05, .07), (.0, .06)], 8, x, .82 + r * .72, z) for x, z, r in ((-.4, .16, .2), (.38, .2, .19), (.42, -.18, .2), (-.38, -.2, .19))]
@shape('nature', '樹籬花箱', '長 1.5 m、高約 1.8 m，後面躲得下人；左右兩邊的葉子是獨立零件 leaf_L、leaf_R，往兩邊撥')
def hedge_box(m):
    m.box('Teak', 0, .25, .12, 1.5, .5, .5, .015); m.box('Teak', 0, .51, .12, 1.56, .05, .56, .012); m.box('Dark', 0, .52, .12, 1.4, .05, .42); r = np.random.default_rng(3)
    for s, n in ((-1, 'leaf_L'), (1, 'leaf_R')):
        with m.part(n, (s * .4, .5, .12)):
            [m.tube('Wood', [(s * x, .52, .12), (s * (x + .02), 1.0, .13), (s * x, 1.6, .12)], .016, 5) for x in (.16, .38, .6)]; m.box('Leaf', s * .38, 1.12, .12, .58, 1.0, .2, .08)
            for _ in range(230):
                p = np.array([s * (.02 + .72 * r.random()), .56 + 1.2 * r.random(), .12 + (.16 + .1 * r.random()) * r.choice([-1, 1])]); v = r.normal(size=3) * [.6, .6, .3] + [0, .5, np.sign(p[2] - .12)]; v /= np.linalg.norm(v); u = np.cross(v, r.normal(size=3)); u /= np.linalg.norm(u); w = np.cross(v, u); q = .062; m.quads('Leaf', [[p - u * q - w * q, p + u * q - w * q, p + u * q + w * q + v * q, p - u * q + w * q + v * q]], [[(0, 0), (.4, 0), (.4, .4), (0, .4)]], 80)
# beach_cabin is made by leisure.py
@shape('furniture', '通風管', '從天花板接下來的大風管，靠牆；網罩是獨立零件 grille，軸心在上緣')
def air_duct(m):
    W, H, D = 1.36, 1.0, .95; m.box('Steel', 0, .06, 0, W, .04, D, .006); m.box('Steel', 0, H, 0, W, .04, D, .006); [m.box('Steel', s * W / 2, H / 2 + .03, 0, .04, H, D, .006) for s in (-1, 1)]; m.box('Black', 0, H / 2, -D / 2, W, H, .03, .004)
    for y in (.09, H - .03): m.box('Steel', 0, y, D / 2, W + .06, .08, .05, .006)
    for s in (-1, 1): m.box('Steel', s * (W / 2 - .01), H / 2 + .03, D / 2, .08, H, .05, .006); [m.ball('Iron', s * (W / 2 - .01), y, D / 2 + .027, .012, 6) for y in (.2, .5, .8)]
    m.box('Steel', .1, 2.15, -.12, .86, 2.3, .62, .01); [m.box('Steel', .1, y, -.12, .94, .06, .7, .008) for y in (1.06, 1.9, 2.75, 3.25)]; m.box('Yellow', .1, 1.45, .195, .4, .14, .006, .002); m.tube('Steel', [(-.55, 1.02, -.2), (-.55, 3.3, -.2)], .06, 10)
    with m.part('grille', (0, H - .07, D / 2 + .03)):
        [m.box('Steel', 0, y, D / 2 + .04, W - .1, .04, .03, .005) for y in (.15, H - .09)]; [m.box('Steel', s * (W / 2 - .08), H / 2 + .03, D / 2 + .04, .05, H - .2, .03, .005) for s in (-1, 1)]
        for i in range(9):
            with m.at(0, .22 + i * .077, D / 2 + .04, rot('x', 35)): m.box('Steel', 0, 0, 0, W - .18, .05, .006, .002)
# ad_board is made by leisure.py
if __name__ == '__main__':
    pick = sys.argv[1:] or list(S); idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in pick:
        cat, zh, note, f, kw = S[n]; cat = PLACE.get(n, cat); t = time.time(); m = Model(n); f(m); os.makedirs(os.path.join(ROOT, cat), exist_ok=True); tri, size = m.save(os.path.join(ROOT, cat, n + '.glb'), '../' * (cat.count('/') + 1) + 'tex/', **kw)
        it = dict(zh=zh, file=f'{cat}/{n}.glb', tris=tri, size=size, parts=[p for p in m.parts if p != 'body']); it.update(note=note) if note else 0; I['categories'].setdefault(cat, dict(zh=PLACE_ZH.get(cat) or ZH[cat], items={}))['items'][n] = it; print(f'{n:20s}{tri:7d} tris {size} {time.time() - t:.0f}s', flush=True)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
