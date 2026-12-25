"""The parts the four decks of the liner are built from (the whole ship from outside: liner.py). python3 tools/cruise/ship.py [name ...]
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
for i in range(4): MATS[f'Window{i}'] = dict(c=f'shop_window_{i}_c', r=.35, em=(.55, .55, .55), et=f'shop_window_{i}_c')   # ad_board, bar_shelf
W, HT = 1.6, 3.4
def pic(m, mat, x0, y0, x1, y1, z): m.quads(mat, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
def slab(m, mat, x0, y0, x1, y1, z): k = MATS[mat].get('m', 1); m.quads(mat, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]], [[(x0 / k, y0 / k), (x1 / k, y0 / k), (x1 / k, y1 / k), (x0 / k, y1 / k)]])

# ---------- walls
# wall_cream, wall_cream_rail and the four shop windows: tools/cruise/shopfronts.py; the other four walls: tools/cruise/bulkheads.py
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
# watertight_door is made by alarms.py
# fire_box is made by alarms.py
# elevator_door is made by doors.py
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
# roll_cage is made by service.py
# cargo_crates is made by service.py
# sun_lounger is made by parlour.py
@shape('furniture', '吧台', '寬 1.6 m，可以左右接；客人在 +z')
def bar_counter(m):
    m.box('Mahogany', 0, .54, 0, W, 1.0, .62, .006); m.box('GreenMarble', 0, 1.08, .04, W, .06, .84, .015); m.box('Brass', 0, 1.035, .45, W, .02, .02, .004); m.box('GreenMarble', 0, .06, .02, W, .12, .64, .008); m.tube('Brass', [(-W / 2, .2, .48), (W / 2, .2, .48)], .022, 8); m.tube('Brass', [(0, .2, .32), (0, .2, .48)], .014, 5)
    for x in (-.4, .4): m.panel('Mahogany', x, .58, .318, .68, .72, .02, .05); m.panel('Brass', x, .58, .322, .54, .58, .006, .01)
    for i, (x, h) in enumerate(((-.6, .3), (-.5, .26), (.55, .32))): m.lathe('Greens' if i % 2 else 'Food', [(0, 0), (.036, 0), (.036, h * .6), (.013, h * .75), (.013, h), (0, h)], 10, x, 1.11, -.15)
    for x in (.1, .25): m.lathe('Glass', [(.03, 0), (.036, .1)], 10, x, 1.11, .1)
@shape('furniture', '酒櫃', '高 2.4 m，靠牆，會發光')
def bar_shelf(m): m.box('Mahogany', 0, .5, 0, W, 1.0, .5, .01); [m.panel('Mahogany', x, .5, .255, .7, .8, .02, .05) for x in (-.38, .38)]; pic(m, 'Window1', -.72, 1.05, .72, 2.4, -.05); [m.box('Mahogany', x, 1.72, .0, .08, 1.45, .36, .01) for x in (-.76, .76)]; m.box('Mahogany', 0, 2.48, .02, W + .04, .14, .44, .03); m.box('GreenMarble', 0, 1.02, .01, W, .04, .54, .01); m.box('Brass', 0, 2.4, .19, W - .1, .02, .02, .004)
# display_case is made by leisure.py
@shape('furniture', '書櫃', '高 2.5 m')
def bookcase(m):
    m.box('Mahogany', 0, 1.25, -.22, W - .06, 2.4, .03); [m.box('Mahogany', x, 1.25, 0, .05, 2.5, .48, .008) for x in (-.77, .77)]; m.box('Mahogany', 0, 2.5, .02, W + .04, .1, .54, .03); m.box('Mahogany', 0, .08, 0, W, .16, .5, .01); r = np.random.default_rng(4)
    for j in range(6):
        y = .18 + j * .385; m.box('Mahogany', 0, y, 0, 1.5, .03, .44, .004); x = -.73
        while x < .68: w = .05 + r.random() * .07; h = .22 + r.random() * .1; m.box(['Trunk', 'Costume0', 'Costume6', 'Costume2', 'Gold', 'Costume4'][r.integers(6)], x + w / 2, y + .015 + h / 2, .05, w - .006, h, .26, .006); x += w + (.12 if r.random() < .06 else 0)
# towel_cart is made by carts.py
# dropped_luggage is made by luggage.py
# planter_tree and round_planter are made by planters.py
# ---------- top deck
@shape('interiors', '泳池', '11.2 x 11.2 m，池邊高 0.5 m，水會發光', reach=1.)
def swimming_pool(m):
    w = 5.55; P = lambda k, y: [(x, y, z) for x, z in rect(2 * k, 2 * k, .9)]; m.grid('Teak', [P(w, 0), P(w, .46), P(w - .05, .5), P(w - .95, .5)][:], True, ang=35, flip=False); m.grid('Tile', [P(w - .95, .5), P(w - .97, .2)], True); L = P(w - .96, .32); m.tris('Pool', [[(0, .32, 0), L[i], L[(i + 1) % len(L)]] for i in range(len(L))], [[(0, 0)] * 3] * len(L)); m.grid('Lamp', [P(w + .012, .04), P(w + .012, .1)], True)
    for x, z in ((-3, w - .5), (3, -w + .5)):
        s = np.sign(z); [m.tube('Steel', [(x + q, .5, z), (x + q, 1.25, z - s * .1), (x + q, 1.35, z - s * .35), (x + q, 1.2, z - s * .55), (x + q, .2, z - s * .62)], .022, 7) for q in (-.28, .28)]
@shape('interiors', '按摩池', '直徑 3 m，池邊高 0.7 m', reach=1.)
def hot_tub(m): m.lathe('Teak', [(1.5, 0), (1.5, .64), (1.46, .7), (1.15, .7)], 32); m.lathe('Tile', [(1.15, .52), (1.15, .7)], 32, ang=20); m.lathe('Pool', [(1.16, .55), (0, .56)], 32); m.lathe('Brass', [(1.505, .05), (1.52, .08), (1.505, .11)], 32); [m.box('Teak', 0, .12 + .2 * i, 1.75 - .25 * i, 1.0, .24, .3, .012) for i in range(2)]
# lifeboat is made by lifeboat.py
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

# ocean_liner, the whole ship, is made by liner.py

if __name__ == '__main__':
    pick = sys.argv[1:] or list(S); idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in pick:
        cat, zh, note, f, kw = S[n]; cat = PLACE.get(n, cat); t = time.time(); m = Model(n); f(m); os.makedirs(os.path.join(ROOT, cat), exist_ok=True); tri, size = m.save(os.path.join(ROOT, cat, n + '.glb'), '../' * (cat.count('/') + 1) + 'tex/', **kw)
        it = dict(zh=zh, file=f'{cat}/{n}.glb', tris=tri, size=size, parts=[p for p in m.parts if p != 'body']); it.update(note=note) if note else 0; I['categories'].setdefault(cat, dict(zh=PLACE_ZH.get(cat) or ZH[cat], items={}))['items'][n] = it; print(f'{n:20s}{tri:7d} tris {size} {time.time() - t:.0f}s', flush=True)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
