"""The liner (whole ship, outside) and the parts its four decks are built from. python3 tools/cruise/ship.py [name ...]
Wall pieces are 1.6 m wide, 3.4 m high, back at z = 0 and facing +z; floor pieces have their base at y = 0."""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from kit import *; import kit
from shapes import ROOT, drape, sheet, rect
S = {}; sn, cs, pi, lin = np.sin, np.cos, np.pi, np.linspace
ZH = dict(interiors='船艙構件', vehicles='交通工具', furniture='家具', fittings='門窗設備', lighting='燈', nature='植物', machines='機器', props='手持物')
def shape(cat, zh, note='', **kw):
    def d(f): S[f.__name__] = (cat, zh, note, f, kw); return f
    return d
MATS.update({
 'CreamPanel': dict(c='cream_panel_c', r=.55, m=1.6),
 'Teak': dict(c='teak_c', r=.7, m=1.2), 'Marble': dict(c='white_marble_c', r=.3, m=1.6), 'GreenMarble': dict(c='green_marble_c', r=.25, m=1.2), 'Plate': dict(c='deckplate_c', n='deckplate_n', r=.55, metal=.4, m=1.2),
 'CrewWhite': dict(c='crew_white_c', r=.45, m=3.4), 'Navy': dict(col=(.028, .05, .095), r=.45), 'WTDoor': dict(col=(.06, .09, .12), r=.4), 'Skylight': dict(c='skylight_c', r=.4, em=(.95, .85, .65), et='skylight_c', two=1),
 'Hull': dict(col=(.018, .032, .07), r=.35), 'Boot': dict(col=(.23, .03, .03), r=.6), 'White': dict(col=(.72, .68, .58), r=.5), 'Facade': dict(c='balcony_wall_c', r=.7, em=(1, 1, 1), et='balcony_wall_e', two=1), 'Band': dict(c='window_band_c', r=.5, em=(1, 1, 1), et='window_band_e', two=1),
 'Pool': dict(col=(.02, .2, .26), r=.06, em=(.01, .16, .2)), 'Orange': dict(col=(.85, .2, .03), r=.45), 'Tube': dict(col=(.85, .92, 1), r=.4, em=(.85, .93, 1)), 'Alarm': dict(col=(.8, .05, .03), r=.3, em=(.9, .06, .03)), 'Yellow': dict(col=(.8, .52, .03), r=.6), 'Slide': dict(col=(.03, .22, .25), r=.25, two=1)})
for i in range(4): MATS[f'Window{i}'] = dict(c=f'shop_window_{i}_c', r=.35, em=(.55, .55, .55), et=f'shop_window_{i}_c')
W, HT = 1.6, 3.4
def pic(m, mat, x0, y0, x1, y1, z): m.quads(mat, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
def slab(m, mat, x0, y0, x1, y1, z): k = MATS[mat].get('m', 1); m.quads(mat, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]], [[(x0 / k, y0 / k), (x1 / k, y0 / k), (x1 / k, y1 / k), (x0 / k, y1 / k)]])
def crown(m, mat, y, d=.12):
    P = [(0, -.16), (.02, -.16), (.03, -.11), (.07, -.07), (.09, -.02), (d, -.01), (d, 0.0)]; m.grid(mat, [[(-W / 2, y + b, a), (W / 2, y + b, a)] for a, b in P], ang=50)

# ---------- walls
def panelled(m, base, trim, field, rail):
    slab(m, base, -W / 2, 0, W / 2, HT, .02); m.box('Mahogany', 0, .09, .035, W, .18, .05, .008); m.box(trim, 0, .98, .035, W, .06, .045, .012); crown(m, base, HT)
    if field: slab(m, field, -.66, 1.18, .66, 2.98, .024)
    m.panel(trim, 0, 2.08, .03, 1.36, 1.84, .022, .035); m.panel(trim, 0, .57, .03, 1.36, .56, .022, .035)
    if rail: m.tube('Brass', [(-W / 2, .9, .11), (W / 2, .9, .11)], .02, 8); [m.tube('Brass', [(x, .87, .03), (x, .87, .1), (x, .9, .11)], .011, 6) for x in (-.4, .4)]
@shape('interiors', '船艙牆板', '奶油色，客房和走廊用', floor=False)
def wall_cream(m): panelled(m, 'CreamPanel', 'CreamPanel', None, False)
@shape('interiors', '走廊牆板', '奶油色，有黃銅扶手', floor=False)
def wall_cream_rail(m): panelled(m, 'CreamPanel', 'CreamPanel', None, True)
@shape('interiors', '桃花心木牆板', '中間是暗紅錦緞', floor=False)
def wall_mahogany(m): panelled(m, 'Mahogany', 'Mahogany', 'Damask', False); m.panel('Brass', 0, 2.08, .036, 1.26, 1.74, .006, .008)
@shape('interiors', '員工層鋼牆', '白漆鋼板，深藍踢腳，有扶手管', floor=False)
def wall_crew(m):
    slab(m, 'CrewWhite', -W / 2, 0, W / 2, HT, .02); m.box('Navy', 0, .1, .03, W, .2, .03, .004); m.box('CrewWhite', -W / 2 + .06, HT / 2, .06, .12, HT, .1, .012); m.box('CrewWhite', 0, 1.62, .026, W, .02, .014, .003); m.tube('CrewWhite', [(-W / 2, .95, .13), (W / 2, .95, .13)], .024, 8); m.box('CrewWhite', .1, .95, .07, .03, .05, .12, .004); m.tube('Iron', [(.52, 1.7, .04), (.52, HT, .04)], .012, 6)
@shape('interiors', '白磁磚牆', '廚房、洗衣房、浴室用', floor=False)
def wall_tile(m): slab(m, 'Tile', -W / 2, 0, W / 2, 2.2, .025); slab(m, 'CrewWhite', -W / 2, 2.2, W / 2, HT, .02); m.box('Steel', 0, 2.2, .03, W, .03, .03, .004); m.box('GreenMarble', 0, .08, .035, W, .16, .04, .006)
@shape('interiors', '船殼外牆', '頂樓甲板用，白漆鋼板有鉚釘', floor=False)
def wall_deck(m): slab(m, 'White', -W / 2, 0, W / 2, HT, .02); m.box('White', 0, HT - .06, .05, W, .12, .1, .01); m.box('Brass', 0, .1, .03, W, .04, .03, .004); m.box('White', 0, 1.3, .03, W, .05, .03, .006); m.lathe('Lamp', [(0, 0), (.09, 0), (.08, .05), (0, .08)], 12, 0, 2.5, .03, rot('x', 90))
def shop(k):
    def f(m):
        for x in (-1, 1): m.box('Mahogany', x * .7, 1.45, .1, .2, 2.9, .2, .012); m.panel('Brass', x * .7, 1.7, .203, .12, 1.9, .006, .008); m.box('GreenMarble', x * .7, .11, .12, .22, .22, .22, .01); m.box('Brass', x * .7, 2.84, .11, .23, .05, .23, .01)
        m.box('Mahogany', 0, .36, .09, 1.2, .52, .16, .01); m.panel('Brass', 0, .37, .172, 1.06, .34, .008, .01); m.box('GreenMarble', 0, .09, .11, 1.2, .18, .2, .008); m.box('Mahogany', 0, .635, .12, 1.22, .05, .24, .012)
        pic(m, f'Window{k}', -.61, .64, .61, 2.86, -.0 + .02); m.panel('Brass', 0, 1.72, .15, 1.2, 2.12, .03, .03)
        m.box('Mahogany', 0, 3.06, .1, W, .42, .2, .01); m.panel('Brass', 0, 3.05, .203, 1.3, .24, .008, .012); m.box('Brass', 0, 2.87, .13, W, .025, .22, .005); m.box('Mahogany', 0, 3.33, .14, W, .14, .28, .03)
        for x in (-.62, .62): m.lathe('Brass', [(0, 0), (.03, 0), (.045, .03), (.02, .06), (0, .07)], 10, x * 1.13, 1.95, .24); m.lathe('Lamp', [(.03, 0), (.06, .1), (.07, .16), (0, .16)], 10, x * 1.13, 2.02, .24); m.box('Brass', x * 1.13, 1.96, .22, .03, .03, .06, .004)
    return f
for k, z in enumerate(('珠寶', '酒吧', '服飾', '香水')): f = shop(k); f.__name__ = 'shop_window_' + ('jewels', 'bar', 'clothes', 'perfume')[k]; shape('interiors', f'{z}店面櫥窗', '櫥窗會發光', floor=False)(f)
@shape('interiors', '迴廊邊', '黃銅欄杆加大理石樓板邊，地板面在 y=0，樓板厚 0.6 m 往下', floor=False)
def gallery_edge(m):
    m.box('Marble', 0, -.3, .0, W, .6, .16, .01); m.box('Marble', 0, -.04, .06, W, .1, .2, .03); m.box('Marble', 0, -.57, .05, W, .08, .18, .03); m.box('Brass', 0, .05, 0, W, .03, .05, .006); m.box('Mahogany', 0, 1.06, 0, W, .055, .085, .02); m.box('Brass', 0, .93, 0, W, .025, .03, .005)
    m.box('Brass', -W / 2 + .03, .53, 0, .055, 1.0, .055, .01)
    for i in range(1, 11): x = -W / 2 + i * W / 11 + .02; m.cyl('Brass', x, .49, 0, .009, .88, 6)
    m.torus('Brass', 0, .72, 0, .12, .008, 16, 5)
@shape('interiors', '彩繪玻璃天窗', '長 4.8 m、寬 8 m 一段，拱形，會發光；邊緣在 y=0', floor=False)
def skylight(m):
    a = lin(0, 1, 13); X = -4 + 8 * a; Yy = 1.1 * sn(pi * a) ** .7
    for sgn in (1, ): m.grid('Skylight', [[(x, y, z) for x, y in zip(X, Yy)] for z in (2.4, -2.4)], uv=np.dstack(np.meshgrid(a * 1.67, [0, 1])), ang=80)
    for z in (-2.4, 2.4): m.tube('Brass', [(x, y + .03, z) for x, y in zip(X, Yy)], .05, 6)
    for x in (-4, 4): m.box('Cream', x, -.05, 0, .3, .3, 4.8, .06); m.box('Brass', x * .97, .06, 0, .04, .05, 4.8, .01)
@shape('interiors', '天花板管線', '員工層，1.6 m 一段沿 x 接；頂在 y=0', floor=False)
def pipe_rack(m):
    for z, y, r, k in ((-1.2, -.18, .07, 'CrewWhite'), (-.95, -.16, .045, 'CrewWhite'), (-.76, -.2, .035, 'Steel'), (1.15, -.2, .08, 'CrewWhite'), (.93, -.15, .04, 'RedEnamel')): m.tube(k, [(-W / 2, y, z), (W / 2, y, z)], r, 9); m.torus('Iron', .3, y, z, r + .008, .012, 10, 4, 'x')
    for z in (.15, .7): m.box('Iron', 0, -.14, z, W, .07, .015, .003)
    for i in range(6): m.box('Iron', -W / 2 + .13 + i * .267, -.165, .425, .03, .015, .55, .003)
    for i in range(5): m.tube('Black', [(-W / 2, -.14, .24 + i * .09), (0, -.13, .25 + i * .09), (W / 2, -.14, .24 + i * .09)], .016, 5)
    m.box('Iron', -.5, -.1, 0, .05, .05, 2.7, .006)
def steps(m, w, tread, carpet, n=20, rise=4., run=6.4):
    h, d = rise / n, run / n
    for i in range(n): m.box(tread, 0, h * (i + .5), run / 2 - d * (i + .5), w, h, d + .02, .008)
    if carpet:
        P = [];
        for i in range(n): z = run / 2 - d * i + .012; P += [(h * i, z), (h * (i + 1) + .012, z)]
        P.append((rise + .012, -run / 2)); m.grid('Velvet', [[(-carpet / 2, y, z), (carpet / 2, y, z)] for y, z in P], ang=30); [m.cyl('Brass', 0, h * i + .02, run / 2 - d * i + .02, .009, carpet + .08, 6, 'x') for i in range(1, n)]
    return h, d
@shape('interiors', '大樓梯', '寬 4.8 m、高 4 m、進深 6.4 m；從 +z 走上 -z', reach=1.2)
def grand_stair(m):
    steps(m, 4.8, 'Marble', 2.6)
    for x in (-2.3, 2.3):
        f = lambda t: (x * (1 + .09 * (1 - t) ** 4), 4 * t + 1.0, 3.2 - 6.4 * t); m.tube('Mahogany', [f(t) for t in lin(0, 1, 14)], .05, 8); m.tube('Brass', [(a, b - .12, c) for a, b, c in map(f, lin(0, 1, 14))], .015, 5)
        for t in lin(.03, .97, 25): a, b, c = f(t); m.cyl('Brass', a, b - .5, c, .012, .98, 6)
        a, b, c = f(0); m.box('Mahogany', a, .6, c, .24, 1.2, .24, .03); m.lathe('Brass', [(0, 0), (.13, 0), (.1, .05), (.04, .1), (.13, .24), (.1, .36), (0, .42)], 16, a, 1.2, c); m.ball('Lamp', a, 1.72, c, .14, 14)
        s = np.sign(x); m.quads('Marble', [[(x + s * .1, 0, 3.2), (x + s * .1, 0, -3.2), (x + s * .1, 4, -3.2), (x + s * .1, .02, 3.2)]][::1] if s > 0 else [[(x + s * .1, .02, 3.2), (x + s * .1, 4, -3.2), (x + s * .1, 0, -3.2), (x + s * .1, 0, 3.2)]], [[(0, 0), (4, 0), (4, 2.5), (0, 0)]])
@shape('interiors', '員工樓梯', '寬 1.6 m、高 4 m、進深 6.4 m；從 +z 走上 -z', reach=1.)
def service_stair(m):
    steps(m, 1.56, 'Plate', 0, 18)
    for x in (-.74, .74): m.tube('Yellow', [(x, .95, 3.2), (x, 4.95, -3.2)], .025, 7); [m.cyl('Iron', x, 4 * t + .48, 3.2 - 6.4 * t, .015, .95, 6) for t in lin(.02, .98, 7)]
    for i in range(18): m.box('Yellow', 0, 4 / 18 * (i + 1) + .003, 3.2 - 6.4 / 18 * i - .02, 1.5, .006, .04, .002)
@shape('interiors', '大理石圓柱', '高 3.4 m')
def column(m): m.box('GreenMarble', 0, .12, 0, .56, .24, .56, .02); m.lathe('Marble', [(.25, .24), (.25, .3), (.2, .36), (.19, 1.8), (.175, 3.0)], 20); m.lathe('Brass', [(.175, 3.0), (.2, 3.03), (.19, 3.08), (.27, 3.25), (.27, 3.3)], 20); m.box('Brass', 0, 3.35, 0, .58, .1, .58, .015)

# ---------- fittings, machines, lamps
@shape('fittings', '水密門', '門片是獨立零件 leaf，軸心在左邊', floor=False)
def watertight_door(m):
    r = lambda w, h, k=.28: [(x * (w / 2 - k) + k * cs(a + b), h / 2 + .12 + y * (h / 2 - k) + k * sn(a + b)) for x, y, b in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 3 * pi / 2)) for a in lin(0, pi / 2, 6)]
    m.tube('Navy', [(x, y, .0) for x, y in r(1.2, 2.2)], .06, 6, True)
    for sx in (-1, 1): m.box('CrewWhite', sx * .71, 1.7, 0, .18, 3.4, .14, .01)
    m.box('CrewWhite', 0, 2.88, 0, 1.6, 1.04, .14, .01); m.box('Plate', 0, .06, 0, 1.25, .12, .16, .01)
    with m.part('leaf', (-.56, 0, 0)):
        L = r(1.12, 2.1, .24); c = len(L); fr = [(x, y, .05) for x, y in L]; bk = [(x, y, -.05) for x, y in L]; m.grid('WTDoor', [bk, fr], True, ang=50); q = (0, 1.17)
        for P, z in ((fr, .05), (bk[::-1], -.05)): m.tris('WTDoor', [[(0, 1.17, z), P[i], P[(i + 1) % c]] for i in range(c)], [[(0, 0)] * 3] * c)
        for z, s in ((.09, 1), (-.09, -1)):
            m.torus('Steel', .0, 1.15, z + s * .03, .19, .016, 20, 6); m.cyl('Steel', 0, 1.15, z, .035, .1, 10, 'z'); [m.tube('Steel', [(-.19 * cs(a), 1.15 - .19 * sn(a), z + s * .03), (.19 * cs(a), 1.15 + .19 * sn(a), z + s * .03)], .01, 5) for a in (.3, 1.35, 2.4)]
            for y in (.45, 1.85):
                for x in (-.38, .38): m.box('Steel', x, y, z - s * .02, .2, .035, .03, .006)
@shape('fittings', '消防箱', '掛牆，背面在 z=0', floor=False)
def fire_box(m): m.box('RedEnamel', 0, 1.35, .11, .5, .66, .2, .012); m.panel('RedEnamel', 0, 1.35, .215, .42, .58, .012, .02); m.box('Steel', .16, 1.35, .225, .03, .1, .02, .004); m.torus('Canvas', 0, .72, .1, .17, .035, 20, 7); m.torus('Canvas', 0, .72, .16, .13, .035, 20, 7); m.lathe('Alarm', [(0, 0), (.06, 0), (.06, .09), (0, .13)], 12, 0, 1.7, .1); m.tube('RedEnamel', [(.3, 0, .06), (.3, 3.4, .06)], .03, 8); m.torus('RedEnamel', .3, 1.1, .13, .07, .01, 12, 5)
@shape('fittings', '電梯門', '門片是獨立零件 leaf_L、leaf_R', floor=False)
def elevator_door(m):
    for x in (-1, 1): m.box('Mahogany', x * .7, 1.7, .05, .2, 3.4, .12, .012); m.panel('Brass', x * .7, 1.5, .112, .1, 2.3, .006, .008)
    m.box('Mahogany', 0, 2.95, .05, 1.2, .9, .12, .012); P = [(.42 * cs(a), 2.55 + .42 * sn(a), .12) for a in lin(0, pi, 15)]; m.tube('Brass', P, .02, 6); m.tube('Brass', [(0, 2.56, .13), (.25, 2.84, .13)], .012, 5); m.box('Brass', 0, 2.53, .12, .9, .03, .03, .006)
    for x in (-1, 1):
        with m.part('leaf_L' if x < 0 else 'leaf_R', (x * .6, 0, 0)): m.box('Brass', x * .3, 1.24, .02, .59, 2.48, .04, .006); [m.box('Brass', x * (.12 + .12 * i), 1.24, .045, .02, 2.3, .012, .003) for i in range(4)]; m.panel('Mahogany', x * .3, 1.24, .046, .5, 2.36, .012, .03)
@shape('lighting', '日光燈管', '頂在 y=0', floor=False)
def tube_lamp(m): m.box('Steel', 0, -.12, 0, 1.3, .07, .2, .01); m.box('Tube', 0, -.175, 0, 1.24, .05, .13, .015); [m.cyl('Iron', x, -.05, 0, .01, .1, 6) for x in (-.5, .5)]
@shape('lighting', '枝形吊燈', '頂在 y=0，往下 1.1 m', floor=False)
def chandelier(m):
    m.lathe('Brass', [(0, -.04), (.12, -.04), (.1, 0), (0, 0)], 16); m.cyl('Brass', 0, -.35, 0, .012, .65, 8); m.lathe('Brass', [(0, -1.0), (.03, -.97), (.07, -.88), (.03, -.8), (.06, -.7), (.02, -.62), (0, -.6)], 14); m.torus('Brass', 0, -.78, 0, .38, .012, 28, 5, 'y')
    for i in range(8): a = i * pi / 4; c, s = cs(a), sn(a); m.tube('Brass', [(.05 * c, -.85, .05 * s), (.2 * c, -.93, .2 * s), (.36 * c, -.86, .36 * s), (.4 * c, -.76, .4 * s)], .01, 5); m.lathe('Lamp', [(.03, 0), (.075, .09), (.085, .16), (0, .17)], 10, .4 * c, -.75, .4 * s)
@shape('lighting', '壁燈', '背面在 z=0', floor=False)
def wall_sconce(m): m.lathe('Brass', [(0, 0), (.06, 0), (.05, .02), (0, .03)], 14, 0, 2.05, 0, rot('x', 90)); m.tube('Brass', [(0, 2.05, .02), (0, 1.98, .1), (0, 2.02, .16), (0, 2.1, .16)], .01, 6); m.lathe('Lamp', [(.055, 0), (.1, 0.0), (.065, .17), (0, .17)], 14, 0, 2.1, .16)
@shape('lighting', '串燈柱', '柱高 2.6 m，往 +x 拉 4.8 m 的燈串')
def lamp_post(m):
    m.box('Teak', 0, 1.3, 0, .11, 2.6, .11, .012); m.box('Brass', 0, .05, 0, .2, .1, .2, .01); P = [(4.8 * t, 2.52 - 1.6 * t * (1 - t), 0) for t in lin(0, 1, 25)]; m.tube('Black', P, .008, 4); [m.ball('Lamp', x, y - .05, z, .038, 8) for x, y, z in P[1:-1:2]]
@shape('machines', '發電機組', '長 3.2 m')
def engine_block(m):
    m.box('Iron', 0, .15, 0, 3.1, .3, 1.3, .02); m.box('WTDoor', -.2, .85, 0, 2.3, 1.1, .95, .05); m.cyl('Steel', 1.28, .85, 0, .48, .7, 20, 'x')
    for i in range(6): x = -1.15 + i * .38; m.box('Steel', x, 1.55, .22, .28, .3, .3, .03); m.box('Steel', x, 1.55, -.22, .28, .3, .3, .03); m.box('Steel', x, .95, .49, .26, .4, .06, .012); m.tube('Brass', [(x, 1.6, .36), (x, 1.5, .5), (x, 1.1, .54)], .018, 5)
    m.tube('Steel', [(-1.3, 1.85, 0), (.9, 1.85, 0), (1.15, 1.95, 0), (1.2, 2.3, 0), (1.2, 3.2, 0)], .12, 10); m.cyl('RedEnamel', -1.42, .9, .3, .05, .12, 10, 'x'); m.torus('RedEnamel', -1.5, .75, 0, .2, .02, 16, 6, 'x'); m.box('CrewWhite', -.9, 1.05, .56, .4, .3, .06, .01); [m.cyl('Lamp', -1.03 + i * .13, 1.12, .6, .02, .02, 8, 'z') for i in range(3)]
@shape('machines', '洗衣機', '工業用')
def washing_machine(m): m.box('Steel', 0, 1.0, 0, 1.3, 1.9, .95, .03); m.box('Iron', 0, .04, 0, 1.24, .08, .9); m.torus('Steel', 0, .95, .49, .42, .05, 28, 8); m.lathe('Dark', [(0, 0), (.4, 0), (.38, .04), (0, .1)], 24, 0, .95, .48, rot('x', 90)); m.lathe('Glass', [(0, .12), (.2, .1), (.37, .04)], 24, 0, .95, .48, rot('x', 90)); m.box('Dark', 0, 1.75, .48, 1.1, .2, .02, .004); [m.cyl('Lamp' if i < 2 else 'Alarm', -.4 + i * .16, 1.75, .5, .025, .02, 8, 'z') for i in range(3)]; m.box('Steel', .47, .95, .54, .05, .2, .05, .01)
# ---------- furniture
@shape('furniture', '不鏽鋼籠車', '裡面堆紙箱和床單，躲得下人；網門是獨立零件 gate（軸心在 -x），床單是 sheets')
def roll_cage(m):
    m.box('Steel', 0, .2, 0, 1.2, .04, .8, .006)
    for x in (-.58, .58):
        for z in (-.38, .38): m.cyl('Steel', x, 1.0, z, .016, 1.6, 7); m.cyl('Black', x * .9, .08, z * .85, .07, .05, 10, 'x')
        for y in lin(.35, 1.75, 6): m.cyl('Steel', x, y, 0, .007, .76, 5, 'z')
        for z in lin(-.3, .3, 6): m.cyl('Steel', x, 1.05, z, .005, 1.4, 4)
    for z, n in ((-.38, 'body'), (.38, 'gate')):
        with m.part(n, (0 if z < 0 else -.58, 0, 0 if z < 0 else .38)): [m.cyl('Steel', 0, y, z, .007, 1.16, 5, 'x') for y in lin(.35, 1.75, 6)]; [m.cyl('Steel', x, 1.05, z, .005, 1.4, 4) for x in lin(-.5, .5, 9)]
    for x, y, z, w, h, d in ((-.28, .4, -.05, .5, .36, .55), (.3, .37, 0, .5, .3, .6), (-.25, .75, -.05, .55, .3, .5)): m.box('Trunk', x, y, z, w, h, d, .01); m.box('Canvas', x, y + h / 2, z, w, .006, .06, .001)
    with m.part('sheets', (0, 0, 0)): sheet(m, 'Linen', .95, .65, .98, .2, 3, 0, 0, 4, 14, 12)
@shape('furniture', '貨箱堆', '高 2 m')
def cargo_crates(m):
    for x, y, z, w, h, d, a in ((-.02, .45, 0, 1.4, .9, 1.2, 0), (-.25, 1.25, 0, .8, .7, .9, 8), (.42, 1.15, .1, .5, .5, .6, -12), (-.2, 1.78, 0, .55, .36, .6, 20)):
        with m.at(x, y, z, rot('y', a)):
            m.box('Wood', 0, 0, 0, w - .05, h - .05, d - .05, .004)
            for sz in (-1, 1): [m.box('Wood', 0, q * (h / 2 - .05), sz * d / 2, w, .1, .03, .004) for q in (-1, 1)]; [m.box('Wood', q * (w / 2 - .05), 0, sz * d / 2, .1, h, .035, .004) for q in (-1, 1)]
            for sx in (-1, 1): [m.box('Wood', sx * w / 2, q * (h / 2 - .05), 0, .03, .1, d, .004) for q in (-1, 1)]
@shape('furniture', '日光浴椅', '椅面高 0.38 m，底下躲得下人；頭朝 -z')
def sun_lounger(m):
    for x in (-.33, .33): m.box('Teak', x, .3, .15, .06, .07, 1.5, .008); [m.box('Teak', x, .15, z, .06, .3, .06, .006) for z in (-.5, .8)]
    for i in range(9): m.box('Teak', 0, .345, -.42 + i * .16, .7, .022, .11, .004)
    with m.at(0, .35, -.52, rot('x', 38)): [m.box('Teak', x, 0, -.4, .05, .04, .85, .006) for x in (-.3, .3)]; [m.box('Teak', 0, .02, -.08 - i * .15, .66, .02, .1, .004) for i in range(5)]; m.box('Canvas', 0, .07, -.4, .64, .09, .82, .04); m.box('Linen', 0, .13, -.66, .46, .09, .22, .04)
    m.box('Canvas', 0, .4, .18, .64, .09, 1.36, .04); [m.cyl('Black', x, .09, .8, .09, .04, 12, 'x') for x in (-.4, .4)]; sheet(m, 'Linen', .5, .4, .45, .05, 4, .05, .5, 8, 10, 10)
@shape('furniture', '吧台', '寬 1.6 m，可以左右接；客人在 +z')
def bar_counter(m):
    m.box('Mahogany', 0, .54, 0, W, 1.0, .62, .006); m.box('GreenMarble', 0, 1.08, .04, W, .06, .84, .015); m.box('Brass', 0, 1.035, .45, W, .02, .02, .004); m.box('GreenMarble', 0, .06, .02, W, .12, .64, .008); m.tube('Brass', [(-W / 2, .2, .48), (W / 2, .2, .48)], .022, 8); m.tube('Brass', [(0, .2, .32), (0, .2, .48)], .014, 5)
    for x in (-.4, .4): m.panel('Mahogany', x, .58, .318, .68, .72, .02, .05); m.panel('Brass', x, .58, .322, .54, .58, .006, .01)
    for i, (x, h) in enumerate(((-.6, .3), (-.5, .26), (.55, .32))): m.lathe('Greens' if i % 2 else 'Food', [(0, 0), (.036, 0), (.036, h * .6), (.013, h * .75), (.013, h), (0, h)], 10, x, 1.11, -.15)
    for x in (.1, .25): m.lathe('Glass', [(.03, 0), (.036, .1)], 10, x, 1.11, .1)
@shape('furniture', '酒櫃', '高 2.4 m，靠牆，會發光')
def bar_shelf(m): m.box('Mahogany', 0, .5, 0, W, 1.0, .5, .01); [m.panel('Mahogany', x, .5, .255, .7, .8, .02, .05) for x in (-.38, .38)]; pic(m, 'Window1', -.72, 1.05, .72, 2.4, -.05); [m.box('Mahogany', x, 1.72, .0, .08, 1.45, .36, .01) for x in (-.76, .76)]; m.box('Mahogany', 0, 2.48, .02, W + .04, .14, .44, .03); m.box('GreenMarble', 0, 1.02, .01, W, .04, .54, .01); m.box('Brass', 0, 2.4, .19, W - .1, .02, .02, .004)
@shape('furniture', '玻璃展示櫃', '寬 1.3 m')
def display_case(m):
    m.box('Mahogany', 0, .38, 0, 1.3, .7, .66, .01); [m.panel('Mahogany', x, .4, .335, .56, .5, .02, .04) for x in (-.31, .31)]; m.box('Velvet', 0, .745, 0, 1.22, .03, .58, .01); [m.box('Brass', x, .9, z, .02, .32, .02, .003) for x in (-.62, .62) for z in (-.3, .3)]; [m.box('Brass', 0, 1.06, z, 1.26, .02, .02, .003) for z in (-.3, .3)]; m.box('Glass', 0, .905, 0, 1.23, .3, .59, .002)
    for i, x in enumerate((-.42, -.14, .14, .42)): m.lathe('Velvet', [(0, 0), (.06, 0), (.045, .1), (.02, .13), (0, .13)], 10, x, .76, 0); m.torus('Brass', x, .84, .03, .045, .005, 14, 4)
@shape('furniture', '書櫃', '高 2.5 m')
def bookcase(m):
    m.box('Mahogany', 0, 1.25, -.22, W - .06, 2.4, .03); [m.box('Mahogany', x, 1.25, 0, .05, 2.5, .48, .008) for x in (-.77, .77)]; m.box('Mahogany', 0, 2.5, .02, W + .04, .1, .54, .03); m.box('Mahogany', 0, .08, 0, W, .16, .5, .01); r = np.random.default_rng(4)
    for j in range(6):
        y = .18 + j * .385; m.box('Mahogany', 0, y, 0, 1.5, .03, .44, .004); x = -.73
        while x < .68: w = .05 + r.random() * .07; h = .22 + r.random() * .1; m.box(['Trunk', 'Costume0', 'Costume6', 'Costume2', 'Gold', 'Costume4'][r.integers(6)], x + w / 2, y + .015 + h / 2, .05, w - .006, h, .26, .006); x += w + (.12 if r.random() < .06 else 0)
@shape('furniture', '毛巾車', '堆滿毛巾，後面躲得下人')
def towel_cart(m):
    m.box('Teak', 0, .5, 0, 1.3, .8, .7, .02); m.box('Teak', 0, .92, 0, 1.4, .05, .8, .012); [m.cyl('Black', x, .08, z, .08, .05, 12, 'x') for x in (-.5, .5) for z in (-.25, .25)]
    for x in (-.45, 0, .45): [m.box('Linen', x + (j % 2) * .02, 1.0 + j * .075, 0, .38, .07, .5, .03) for j in range(4)]
    m.tube('Brass', [(-.68, .8, .3), (-.82, .95, .3), (-.82, .95, -.3), (-.68, .8, -.3)], .018, 7)
@shape('props', '散落的行李', '兩個皮箱，一個翻倒')
def dropped_luggage(m):
    for x, z, a, t, w, h, d in ((-.25, 0, 20, 0, .62, .42, .2), (.38, .12, -35, 90, .55, .38, .19)):
        with m.at(x, (h if t == 0 else d) / 2, z, rot('y', a) @ rot('x', t)): m.box('Trunk', 0, 0, 0, w, h, d, .025); [m.box('Dark', q * w * .3, 0, 0, .035, h + .008, d + .008, .004) for q in (-1, 1)]; m.tube('Dark', [(-.08, h / 2, 0), (-.06, h / 2 + .04, 0), (.06, h / 2 + .04, 0), (.08, h / 2, 0)], .012, 6); [m.box('Brass', q * w * .3, h / 2 - .06, d / 2 + .004, .03, .04, .012, .003) for q in (-1, 1)]
@shape('nature', '木箱盆樹', '柚木花箱加修剪過的小樹，高約 2 m')
def planter_tree(m):
    m.box('Teak', 0, .32, 0, 1.3, .62, 1.0, .015); m.box('Teak', 0, .64, 0, 1.38, .05, 1.08, .012); m.box('Dark', 0, .645, 0, 1.2, .06, .9); m.tube('Wood', [(0, .6, 0), (.03, .95, .02), (0, 1.3, 0)], .035, 7); r = np.random.default_rng(7)
    def bush(c, R, n, s):
        for _ in range(n): v = r.normal(size=3); v /= np.linalg.norm(v); p = np.array(c) + v * R * (.65 + .4 * r.random()); u = np.cross(v, r.normal(size=3)); u /= np.linalg.norm(u); w = np.cross(v, u); m.quads('Leaf', [[p - u * s - w * s, p + u * s - w * s, p + u * s + w * s + v * s, p - u * s + w * s + v * s]], [[(0, 0), (.4, 0), (.4, .4), (0, .4)]], 80)
    bush((0, 1.6, 0), .42, 190, .075); bush((-.4, .74, .2), .2, 45, .07); bush((.42, .72, -.15), .2, 45, .07); m.ball('Leaf', 0, 1.6, 0, .34, 12); m.ball('Leaf', -.4, .72, .2, .16, 8); m.ball('Leaf', .42, .72, -.15, .16, 8)
@shape('nature', '圓形花台', '中央大街用，直徑 1.5 m，外圈能坐')
def round_planter(m): m.lathe('GreenMarble', [(0, 0), (.7, 0), (.7, .12), (.62, .16), (.62, .4), (0, .4)], 24); m.lathe('Mahogany', [(.45, .4), (.74, .4), (.76, .43), (.74, .47), (.45, .47)], 24); m.lathe('Brass', [(.45, .4), (.45, .75), (.48, .78), (.42, .78), (.42, .6), (0, .6)], 24); r = np.random.default_rng(3); [m.grid('Leaf', [[(R * cs(a) - w * sn(a), .6 + 1.7 * t * (1 - .45 * t * k), R * sn(a) + w * cs(a)) for w in (-.09 * sn(pi * min(1, t + .12)), .09 * sn(pi * min(1, t + .12)))] for t in lin(0, 1, 6) for R in [k * .75 * t ** 1.4 + .06]], ang=80) for i in range(22) for a, k in [(i * 2.4, .45 + r.random() * .8)]]
# ---------- top deck
@shape('interiors', '泳池', '11.2 x 11.2 m，池邊高 0.5 m，水會發光', reach=1.)
def swimming_pool(m):
    w = 5.55; P = lambda k, y: [(x, y, z) for x, z in rect(2 * k, 2 * k, .9)]; m.grid('Teak', [P(w, 0), P(w, .46), P(w - .05, .5), P(w - .95, .5)][:], True, ang=35, flip=False); m.grid('Tile', [P(w - .95, .5), P(w - .97, .2)], True); L = P(w - .96, .32); m.tris('Pool', [[(0, .32, 0), L[i], L[(i + 1) % len(L)]] for i in range(len(L))], [[(0, 0)] * 3] * len(L)); m.grid('Lamp', [P(w + .012, .04), P(w + .012, .1)], True)
    for x, z in ((-3, w - .5), (3, -w + .5)):
        s = np.sign(z); [m.tube('Steel', [(x + q, .5, z), (x + q, 1.25, z - s * .1), (x + q, 1.35, z - s * .35), (x + q, 1.2, z - s * .55), (x + q, .2, z - s * .62)], .022, 7) for q in (-.28, .28)]
@shape('interiors', '按摩池', '直徑 3 m，池邊高 0.7 m', reach=1.)
def hot_tub(m): m.lathe('Teak', [(1.5, 0), (1.5, .64), (1.46, .7), (1.15, .7)], 32); m.lathe('Tile', [(1.15, .52), (1.15, .7)], 32, ang=20); m.lathe('Pool', [(1.16, .55), (0, .56)], 32); m.lathe('Brass', [(1.505, .05), (1.52, .08), (1.505, .11)], 32); [m.box('Teak', 0, .12 + .2 * i, 1.75 - .25 * i, 1.0, .24, .3, .012) for i in range(2)]
@shape('vehicles', '救生艇', '長 1.6 x 8 m 掛在吊架上，艇在離地 1.2 m；人躲在帆布下；上蓋是獨立零件 cover，軸心在 +x 側')
def lifeboat(m):
    n = 15; T = lin(-1, 1, n); b = np.maximum(1 - np.abs(T) ** 2.6, 0) ** .6 * .72 + .02
    row = lambda k, y: [(b[i] * k, y + .22 * T[i] ** 2 * (1 if y < 1.9 else .3), T[i] * 2.3) for i in range(n)]
    R = [row(0, 1.0), row(.62, 1.1), row(.95, 1.45), row(1, 1.85)]; m.grid('Orange', R, flip=True); m.grid('Orange', [[(-x, y, z) for x, y, z in q] for q in R]); Q = [row(1, 1.85), row(.92, 2.15), row(.6, 2.4), row(0, 2.48)]; 
    I = [[(x * .95, y + .04, z * .97) for x, y, z in q] for q in R]; m.grid('White', I); m.grid('White', [[(-x, y, z) for x, y, z in q] for q in I], flip=True); [m.box('Teak', 0, 1.5, z, 1.2, .04, .26, .008) for z in (-1.25, 1.25)]
    with m.part('cover', (.7, 1.9, 0)):
        m.grid('White', Q, flip=True); m.grid('White', [[(-x, y, z) for x, y, z in q] for q in Q]); Q = [[(x * .98, y - .03, z * .98) for x, y, z in q] for q in Q]; m.grid('White', Q); m.grid('White', [[(-x, y, z) for x, y, z in q] for q in Q], flip=True)
    for s in (-1, 1):
        m.tube('Black', [(s * (x + .02), y, z) for x, y, z in R[3]], .03, 5)
        with m.part('cover', (.7, 1.9, 0)): [m.box('Black', s * b[i] * .97, 2.03, T[i] * 2.3, .03, .16, .32, .01) for i in (4, 6, 8, 10)]
    for z in (-1.7, 1.7): m.tube('White', [(.78, 0, z), (.78, 2.6, z), (.6, 2.95, z), (.1, 3.0, z)], .07, 8); m.cyl('Iron', .02, 2.7, z, .012, .55, 5)
@shape('interiors', '煙囪', '奶油色加黃銅環，橢圓，高 13 m', reach=3.)
def funnel(m):
    f = lambda y: -.16 * y; P = [(1, 0), (1, .5), (.97, 1), (.93, 6), (.9, 9.6), (.95, 9.8), (.95, 10.1), (.9, 10.3), (.88, 12.6), (.92, 13), (.8, 13), (.78, 12)]; a = np.arange(36) / 36 * 2 * pi
    ring = lambda k, y: [(3.0 * k * sn(t), y, 4.2 * k * cs(t) + f(y)) for t in a]
    m.grid('White', [ring(*p) for p in P[:5]], True); m.grid('Brass', [ring(*p) for p in P[4:8]], True); m.grid('White', [ring(*p) for p in P[7:9]], True); m.grid('Brass', [ring(*p) for p in P[8:11]], True); m.grid('Dark', [ring(*p) for p in P[10:]], True)
    m.grid('Navy', [ring(.945, 5), ring(.94, 6.4)], True); [m.grid('Brass', [ring(k, y), ring(k + .012, y + .06), ring(k, y + .12)], True) for k, y in ((.947, 4.85), (.942, 6.4))]; [m.cyl('Dark', x, 13, f(13) + z, .55, 1.6, 14) for x, z in ((-.9, -1.4), (.9, -1.4), (0, .6), (-.9, 2.2), (.9, 2.2))]
@shape('interiors', '螺旋滑水道', '高 9 m，佔地直徑約 6 m', reach=2.)
def water_slide(m):
    m.cyl('White', 0, 4.8, 0, .28, 9.6, 14); t = lin(0, 1, 90); P = np.stack([2.5 * cs(t * 5 * pi), 9 - 7.8 * t, 2.5 * sn(t * 5 * pi)], 1); P = np.concatenate([P, [[P[-1][0] - .2, 1.0, -1.6 - 0 * 1]]])[:90]; m.tube('Slide', P, .62, 12); [m.torus('White', *P[i], .64, .04, 14, 5, 'y') for i in range(4, 88, 12)]
    for i in range(8, 88, 10): m.tube('White', [(0, P[i][1] - .3, 0), (P[i][0] * .8, P[i][1] - .62, P[i][2] * .8)], .06, 6)
    m.lathe('White', [(0, 9.0), (1.3, 9.0), (1.3, 9.12), (0, 9.12)], 20); m.torus('Brass', 0, 10.1, 0, 1.25, .03, 24, 6, 'y'); [m.cyl('Brass', 1.25 * cs(a), 9.6, 1.25 * sn(a), .02, 1, 5) for a in lin(0, 2 * pi, 13)[:-1]]
@shape('interiors', '停機坪標線', '直徑 9 m，平貼地面', floor=False)
def helipad(m): m.lathe('Yellow', [(4.0, .012), (4.35, .012)][::-1], 40); m.lathe('White', [(2.7, .012), (2.9, .012)][::-1], 40); [m.box('White', x, .012, z, w, .012, d, .001) for x, z, w, d in ((-.8, 0, .4, 2.6), (.8, 0, .4, 2.6), (0, 0, 1.4, .4))]; [m.ball('Lamp', 4.5 * cs(a), .04, 4.5 * sn(a), .07, 6) for a in lin(0, 2 * pi, 17)[:-1]]

# ---------- the whole ship
@shape('vehicles', '超大型郵輪', '全長 330 m，船頭朝 +z；水線在 y=0，水下 9 m。遠景和選單用', floor=False, reach=9., rays=24)
def ocean_liner(m):
    B = 21.; tz = lin(0, 1, 61); Z = -160 + 330 * tz
    def half(z, y):   # half breadth of the hull at height y
        q = np.clip((z - 60 - y * .9) / (100 + y * .1), 0, 1); bow = (1 - q ** 1.9); st = np.clip((-120 - z) / 42, 0, 1); f = 1 if y > 1 else .86 + .14 * (y + 9) / 10; k = np.clip((-60 - z) / 100, 0, 1) * np.clip((2 - y) / 11, 0, 1); return max(B * bow * (1 - .22 * st ** 2) * f * (1 - .85 * k), .05)
    top = lambda z: 15 + 3.2 * np.clip((z - 90) / 80, 0, 1) ** 2
    lev = [(-9, .55), (-8.4, .8), (-7, .95), (-4, 1), (0, 1)]; hull = lambda y, k=1: [(half(z, y) * k, y, z + (y * .06 if z > 150 else 0)) for z in Z]
    def both(mat, rows, **kw): m.grid(mat, rows, flip=True, **kw); m.grid(mat, [[(-x, y, z) for x, y, z in r] for r in rows], **kw)
    both('Boot', [hull(y, k) for y, k in lev]); both('White', [hull(0, 1.002), hull(.5, 1.002)]); shear = lambda f: [(half(z, .5 + f * 14), .5 + f * (top(z) - .5), z + f * (.9 if z > 150 else 0)) for z in Z]
    both('Hull', [shear(f) for f in (0, .3, .6, .82)]); both('Brass', [[(x * 1.003, y, z) for x, y, z in shear(f)] for f in (.8, .82)]); both('White', [shear(f) for f in (.82, 1)]); both('White', [[(x, y + d, z) for x, y, z in shear(1)] for d in (0, 1.1)])
    m.box('Boot', 0, -5.6, 168, 5, 5, 11, 2.4); m.grid('Hull', [[(x * half(-160, y) , y, -160) for x in lin(1, -1, 5)] for y in (.5, 7, 12)]); m.grid('White', [[(x * half(-160, 12), y, -160) for x in lin(1, -1, 5)] for y in (12, 16)]); m.grid('Boot', [[(x * half(-160, y), y, -160) for x in lin(1, -1, 5)] for y in (-8, 0.5)])
    for y in (5.2, 8.4):   # portholes
        for z in np.arange(-130, 110, 5.2):
            for s in (-1, 1): x = s * (half(z, y) + .05); q = [(x, y - .4, z - s * -.4), (x, y - .4, z - s * .4), (x, y + .4, z - s * .4), (x, y + .4, z - s * -.4)]; m.quads('Lamp' if (int(z * 7) % 5) < 3 else 'Black', [q, q[::-1]], [[(0, 0)] * 4] * 2)
    def cap(mat, y, z0, z1, hw, hole=None, n=16):
        zs = sorted(set(np.r_[lin(z0, z1, n), hole or []].tolist())); q = []
        for a, b in zip(zs[:-1], zs[1:]):
            c = (a + b) / 2; inn = hole and hole[0] < c < hole[1]
            for l, r in (((-1, -7), (7, 1)) if inn else ((-1, 1),)): f = lambda e, z: e * hw(z) if abs(e) == 1 else e; q.append([(f(r, b), y, b), (f(r, a), y, a), (f(l, a), y, a), (f(l, b), y, b)])
        m.quads(mat, q, [[(p[0] / 9, p[2] / 9) for p in a] for a in q])
    cap('Teak', 15.02, 84, 169, lambda z: max(half(z, 15) - .3, .05), n=24); cap('Teak', 15.02, -159, -112, lambda z: half(z, 15) - .3)
    FL = 3.0; N = 12; y0 = 15.; slot = (-6, 18)
    def outline(i, off=0):
        zf = 112 - i * 3.3 + off; zb = -148 + i * 3.4 - off; w = min(B - .4, 99) + off; R = 26; A = lin(0, pi / 2, 9); hw = lambda z: w if z < zf - R else w * np.sqrt(max(1 - ((z - zf + R) / R) ** 2, 0)) ** .8 if z < zf else .05
        F = [(hw(z), z) for z in zf - R + R * sn(A)]; K = [(w * (.62 + .38 * cs(a)), zb + 8 - 8 * sn(a)) for a in A]; return F, K, w, zf, zb, hw
    for i in range(N):
        y = y0 + i * FL; F, K, w, zf, zb, hw = outline(i); side = [(w, zf - 26), (w, zb + 8)]
        front = [(-x, z) for x, z in F] + F[::-1]; back = K + [(-x, z) for x, z in K[::-1]]   # seen from above: port to starboard round the bow
        for L in (front, back):
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(L), axis=0), axis=1))] / 30; m.grid('Band', [[(x, y + h, z) for x, z in L] for h in (.35, FL)], uv=np.dstack(np.meshgrid(d, [0, 1])), ang=60)
        for L in (outline(i, 1.5)[0], ): e = [(-x, z) for x, z in L] + L[::-1]; m.grid('White', [[(x, y - .1, z) for x, z in e], [(x, y + 1.15, z) for x, z in e]], ang=60)
        e = [(a[0], a[1]) for a in outline(i, 1.5)[1]]; e = e + [(-x, z) for x, z in e[::-1]]; m.grid('White', [[(x, y - .1, z) for x, z in e], [(x, y + 1.15, z) for x, z in e]], ang=60)
        o = outline(i, 1.5); cap('Teak', y + .02, zf - 24, o[3], lambda z, o=o: o[5](z), n=10); cap('Teak', y + .02, o[4], zb + 9, lambda z, o=o: np.interp(z, [p[1] for p in o[1]][::-1], [p[0] for p in o[1]][::-1]), n=8)
        for s in (-1, 1):
            zz = [zf - 26, slot[1], slot[0], zb + 8]
            for a, b in ((zz[0], zz[1]), (zz[2], zz[3])) if 2 <= i <= 8 else ((zz[0], zz[3]),):
                p = [(s * w, y, a), (s * w, y, b), (s * w, y + FL, b), (s * w, y + FL, a)]; u = [(q[2] / 29, (q[1] - y0) / 15) for q in p]; p, u = (p, u) if s > 0 else (p[::-1], u[::-1])
                if i == 0: m.quads('White', [p], [u])
                else: m.quads('Facade', [p], [u])
            for a, d in ((slot[1], 1), (slot[0], -1)):   # cheeks of the side opening
                if 2 <= i <= 8: q = [(s * w, y, a), (s * 7, y, a), (s * 7, y + FL, a), (s * w, y + FL, a)]; q = q if s * d > 0 else q[::-1]; m.quads('Facade', [q], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
            if i >= 2: # canyon walls between the two blocks, seen from above
                for a, b in ((60, slot[1]), (slot[0], -34)): q = [(s * 7, y, a), (s * 7, y, b), (s * 7, y + FL, b), (s * 7, y + FL, a)]; q = q if s < 0 else q[::-1]; m.quads('Facade', [q], [[(p[2] / 29, (p[1] - y0) / 15) for p in q]])
    yt = y0 + N * FL; F, K, w, zf, zb, hw = outline(N); cap('Teak', yt, zb, zf, lambda z: hw(z) if z > zf - 26 else np.interp(z, [zb, zb + 8], [w * .62, w]), (-34, 60), 40)
    for s in (-1, 1): q = [(s * w * 1.0, yt - FL, slot[1]), (s * w, yt - FL, slot[0]), (s * w, yt, slot[0]), (s * w, yt, slot[1])]; m.quads('Band', [q if s > 0 else q[::-1]], [[(0, 0), (2, 0), (2, 1), (0, 1)]])
    for z, d in ((60, -1), (-34, 1)): q = [(-7, y0 + 6, z), (7, y0 + 6, z), (7, yt, z), (-7, yt, z)]; m.quads('Facade', [q if d > 0 else q[::-1]], [[(0, 0), (.48, 0), (.48, 2), (0, 2)]])
    m.quads('Greens', [[(w, y0 + 6.05, 60), (w, y0 + 6.05, -34), (-w, y0 + 6.05, -34), (-w, y0 + 6.05, 60)]], [[(0, 0)] * 4]); m.box('Marble', 0, y0 + 6.1, 13, 3, .15, 92, .02); r = np.random.default_rng(2)
    for _ in range(46): z = r.uniform(-32, 58); x = r.uniform(3, 6.4) * r.choice([-1, 1]) if not slot[0] < z < slot[1] else r.uniform(3, 18) * r.choice([-1, 1]); q = r.uniform(1.3, 2.4); m.ball('Leaf', x, y0 + 7.5 + q, z, q, 8, .9)
    for s in (-1, 1):
        for z in (92 - 11 * k for k in range(5)): boat(m, s * (w + 1.6), y0 + .9, z - 12, s)
        for z in (-42 - 11 * k for k in range(6)): boat(m, s * (w + 1.6), y0 + .9, z, s)
        q = [(w * s, yt, z) for z in lin(zf - 26, zb + 8, 30)]; m.tube('White', [(x, yt + 1.1, z) for x, _, z in q], .09, 4); [m.box('White', x, yt + .55, z, .1, 1.1, .1, .02) for x, _, z in q]
    # bridge with wings, houses, funnels, mast
    m.box('White', 0, yt - 4.2, 78, 50, 3.2, 6, .5); m.box('Black', 0, yt - 3.9, 81.02, 49, 1.3, .1, .01); m.box('White', 0, yt + 1.6, 66, 24, 3.2, 14, 1); m.box('Band', 0, yt + 1.7, 73.02, 22, 2.4, .1, .01); m.box('White', 0, yt + 4.4, 66, 15, 2.6, 10, .8)
    m.box('White', 0, yt + 1.7, -66, 30, 3.4, 56, 1.2); m.box('White', 0, yt + 4.6, -66, 20, 2.6, 46, 1)
    for z in (-54, -78):
        a = np.arange(24) / 24 * 2 * pi; ring = lambda k, h: [(4.2 * k * sn(t), yt + 5.5 + h, z - h * .2 + 6 * k * cs(t)) for t in a]; m.grid('White', [ring(1, 0), ring(.95, 6)], True); m.grid('Navy', [ring(.955, 6), ring(.945, 8.4)], True); m.grid('White', [ring(.94, 8.4), ring(.9, 14)], True); m.grid('Brass', [ring(.94, 14), ring(.94, 15), ring(.8, 15)], True); m.grid('Dark', [ring(.8, 15), ring(.75, 13), ring(.01, 13)], True); [m.grid('Brass', [ring(k, h), ring(k, h + .4)], True) for k, h in ((.965, 5.7), (.955, 8.3))]
    m.tube('White', [(0, yt + 5, 66), (0, yt + 19, 63)], [.7, .25], 8); [m.box('White', 0, yt + h, 65.2, l, .25, .4, .05) for h, l in ((11, 7), (14, 4.6))]; [m.ball('White', x, yt + 7.2, z, 1.6, 12) for x, z in ((-5, 62), (5, 62), (0, -92))]; m.ball('Alarm', 0, yt + 19.2, 63, .5, 8)
    for x, z, l, b in ((-12.5, 40, 9, 5), (12.5, 40, 9, 5), (-12.5, 8, 11, 5), (12.5, 8, 11, 5), (0, -100, 9, 7), (0, 58 + 26, 0, 0)):
        if l: m.box('White', x, yt + .3, z, b + 1.6, .6, l + 1.6, .2); m.box('Pool', x, yt + .52, z, b, .25, l, .02)
    for s in (-1, 1): t = lin(0, 1, 60); m.tube('Slide', np.stack([s * 13 + 3.2 * cs(t * 6 * pi), yt + 11 - 9.6 * t, 56 + 3.2 * sn(t * 6 * pi)], 1), .75, 8); m.cyl('White', s * 13, yt + 6, 56, .5, 12, 10)
    m.lathe('Yellow', [(9, .1), (9.8, .1)][::-1], 32, 0, 15.1, 138); [m.box('White', x, 15.2, 138 + z, a, .08, d, .01) for x, z, a, d in ((-2, 0, .9, 6), (2, 0, .9, 6), (0, 0, 3.2, .9))]
    for x in range(-15, 16, 3):
        for z in (28, 20, -4, -10): 
            if abs(x) > 8: m.box('Canvas', x, yt + .35, z, .8, .3, 2.1, .08)
def boat(m, x, y, z, s):
    n = 7; T = lin(-1, 1, n); b = np.maximum(1 - np.abs(T) ** 2.6, 0) ** .6 * 1.7 + .05; row = lambda k, h: [(x + b[i] * k, y + h, z + T[i] * 4.4) for i in range(n)]; mir = lambda q: [(2 * x - a, h, c) for a, h, c in q]
    for mat, R in (('Orange', [row(0, 0), row(.9, .8), row(1, 1.6)]), ('White', [row(1, 1.6), row(.7, 2.6), row(0, 2.9)])): m.grid(mat, R, flip=True); m.grid(mat, [mir(q) for q in R])
    for q in (-3, 3): m.box('White', x - s * .6, y + 3.4, z + q, 2.4, .3, .3, .05)

if __name__ == '__main__':
    pick = sys.argv[1:] or list(S); idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in pick:
        cat, zh, note, f, kw = S[n]; cat = PLACE.get(n, cat); t = time.time(); m = Model(n); f(m); os.makedirs(os.path.join(ROOT, cat), exist_ok=True); tri, size = m.save(os.path.join(ROOT, cat, n + '.glb'), '../' * (cat.count('/') + 1) + 'tex/', **kw)
        it = dict(zh=zh, file=f'{cat}/{n}.glb', tris=tri, size=size, parts=[p for p in m.parts if p != 'body']); it.update(note=note) if note else 0; I['categories'].setdefault(cat, dict(zh=PLACE_ZH.get(cat) or ZH[cat], items={}))['items'][n] = it; print(f'{n:20s}{tri:7d} tris {size} {time.time() - t:.0f}s', flush=True)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
