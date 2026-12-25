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
@shape('furniture', '賭桌布', '圍在 roulette_table 底下，同原點、同方向直接疊上去；正面（+z）是獨立零件 cloth，從 y=0.74 垂到地')
def roulette_skirt(m): around(m, 'Velvet', ('Gold', .05), 1.46, .92, .74, sides=2, n=13)
@shape('furniture', '躺椅大毛巾', '蓋在 sun_lounger 腳那頭，同原點、同方向直接疊上去；正面（+z）是獨立零件 cloth，從 y=0.46 垂到地')
def lounger_towel(m):
    y = .46; m.grid('Linen', [[(x, y + .006 * sn(x * 9 + z * 7), z) for x in lin(-.42, .42, 9)] for z in lin(.92, -.42, 9)]); [m.grid('Costume6', [[(x, y + .006 + .006 * sn(x * 9 + z * 7), z) for x in lin(-.42, .42, 9)] for z in (q + .06, q - .06)]) for q in (.7, .4, .1)]
    around(m, 'Linen', ('Costume6', .07), .84, 1.34, y, z=.25, n=7, amp=.012, fl=.012)
@shape('furniture', '平台鋼琴', '底下圍布，正面（+z）是獨立零件 cloth，從 y=0.64 垂到地；琴蓋撐開')
def grand_piano(m):
    o = [(-.74, .62), (.74, .62)] + [(.74 + .0 * t, .62 - .5 * t) for t in lin(.2, 1, 3)] + [(.74 - .62 * t, .12 - .66 * (.5 - .5 * cs(pi * t))) for t in lin(.1, 1, 9)] + [(.12 - .4 * sn(t), -.54 - .16 * (1 - cs(t))) for t in lin(.3, pi / 2, 4)] + [(-.6, -.66), (-.74, -.56)]
    ring = lambda k, y: [(x * k, y, z * k) for x, z in o]; n = len(o); m.grid('Black', [ring(.97, .63), ring(1, .65), ring(1, .93), ring(.985, .95)], True, ang=35); m.grid('Black', [[(0, .63, 0)] * n, ring(.97, .63)], True); m.grid('Gold', [ring(.93, .86), [(0, .86, 0)] * n], True); m.grid('Black', [ring(.985, .95), ring(.93, .95), ring(.93, .86)], True, ang=35)
    for i in range(16): m.tube('Brass', [(-.55 + i * .066, .885, .4), (-.6 + i * .04, .885, -.45 + i * .03)], .003, 4)
    with m.at(-.73, .96, 0, rot('z', 38)): m.grid('Black', [[(x * .97 + .72, .02, z * .97) for x, z in o], [(.72, .02, 0)] * n], True); m.grid('Black', [[(.72, 0, 0)] * n, [(x * .97 + .72, 0, z * .97) for x, z in o]], True)
    m.tube('Black', [(.62, .93, .1), (.36, 1.75, .1)], .012, 6); m.box('Black', 0, .74, .72, 1.4, .05, .22, .01); m.box('Porcelain', 0, .775, .74, 1.2, .02, .16, .002); [m.box('Black', -.57 + i * .0343, .79, .71, .016, .016, .09, .002) for i in range(34) if i % 7 not in (2, 6)]; [m.box('Black', s * .67, .8, .72, .08, .09, .22, .015) for s in (-1, 1)]
    for x, z in ((-.55, .4), (.55, .4), (-.25, -.45)): m.lathe('Black', [(0, 0), (.03, .02), (.035, .1), (.05, .5), (.06, .63)], 10, x, 0, z)
    around(m, 'Velvet', ('Gold', .05), 1.42, 1.1, .64, sides=2, n=13)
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
@shape('furniture', '泳池更衣間', '藍白木板小屋，寬 1.4 m、高 2.5 m；兩片門是獨立零件 door_L、door_R，軸心在外側')
def beach_cabin(m):
    W, D, H = 1.4, 1.3, 2.1; z = D / 2; two = lambda i: 'White' if i % 2 else 'Costume6'
    for i in range(8): x = -W / 2 + (i + .5) * W / 8; m.box(two(i), x, H / 2 + .05, -z, W / 8 - .004, H, .03, .004); y = H + .05; h = .36 * (1 - abs(x) / (W / 2)) + .05; m.box(two(i), x, y + h / 2, z, W / 8 - .004, h, .03, .004)
    for s in (-1, 1): [m.box(two(i), s * W / 2, H / 2 + .05, -z + (i + .5) * D / 7, .03, H, D / 7 - .004, .004) for i in range(7)]; m.box('Teak', s * (W / 2 - .02), H / 2, z, .09, H + .1, .09, .008)
    for s in (-1, 1):
        with m.at(s * W / 4, H + .27, 0, rot('z', -s * 27)): m.box('Teak', 0, 0, 0, W / 2 + .16, .04, D + .2, .008)
    m.box('Teak', 0, .03, 0, W, .06, D, .006); m.box('Teak', 0, H + .06, z, W, .08, .06, .008); m.box('Teak', 0, 1.7, -z + .05, W - .1, .06, .03, .004); [m.tube('Brass', [(x, 1.7, -z + .06), (x, 1.68, -z + .12), (x, 1.72, -z + .13)], .008, 6) for x in (-.4, 0, .4)]
    for s, n in ((-1, 'door_L'), (1, 'door_R')):
        w = W / 2 - .07
        with m.part(n, (s * w, 0, z)):
            [m.box(two(i + (s > 0)), s * (i + .5) * w / 4, 1.09, z, w / 4 - .003, 1.96, .025, .004) for i in range(4)]; [m.box('Teak', s * w / 2, y, z + .018, w - .02, .08, .015, .004) for y in (.35, 1.85)]; m.ball('Brass', s * .06, 1.08, z + .04, .022, 10)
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
@shape('furniture', '立式看板', '寬 1.3 m、高 2.1 m，後面躲得下人；看板是獨立零件 board，軸心在 -x 側')
def ad_board(m):
    [m.box('Brass', s * .5, .03, 0, .08, .06, .6, .015) for s in (-1, 1)]; m.cyl('Brass', -.66, 1.05, .1, .025, 2.1, 12); m.ball('Brass', -.66, 2.13, .1, .045, 12)
    with m.part('board', (-.66, 0, .1)):
        m.box('Mahogany', 0, 1.12, .1, 1.26, 1.94, .05, .01); pic(m, 'Window3', -.56, .5, .56, 1.86, .131); m.panel('Brass', 0, 1.18, .13, 1.18, 1.42, .02, .03); m.box('Damask', 0, .32, .13, 1.12, .26, .01, .003); m.box('Brass', 0, 2.0, .13, .9, .1, .02, .01)
        for x in (-.4, 0, .4): m.cyl('Lamp', x, 2.12, .13, .035, .05, 12)
if __name__ == '__main__':
    pick = sys.argv[1:] or list(S); idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in pick:
        cat, zh, note, f, kw = S[n]; cat = PLACE.get(n, cat); t = time.time(); m = Model(n); f(m); os.makedirs(os.path.join(ROOT, cat), exist_ok=True); tri, size = m.save(os.path.join(ROOT, cat, n + '.glb'), '../' * (cat.count('/') + 1) + 'tex/', **kw)
        it = dict(zh=zh, file=f'{cat}/{n}.glb', tris=tri, size=size, parts=[p for p in m.parts if p != 'body']); it.update(note=note) if note else 0; I['categories'].setdefault(cat, dict(zh=PLACE_ZH.get(cat) or ZH[cat], items={}))['items'][n] = it; print(f'{n:20s}{tri:7d} tris {size} {time.time() - t:.0f}s', flush=True)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
