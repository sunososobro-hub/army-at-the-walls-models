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
# gallery_edge, skylight, pipe_rack, grand_stair and service_stair are made by stairs.py
@shape('interiors', '大理石圓柱', '高 3.4 m')
def column(m): m.box('GreenMarble', 0, .12, 0, .56, .24, .56, .02); m.lathe('Marble', [(.25, .24), (.25, .3), (.2, .36), (.19, 1.8), (.175, 3.0)], 20); m.lathe('Brass', [(.175, 3.0), (.2, 3.03), (.19, 3.08), (.27, 3.25), (.27, 3.3)], 20); m.box('Brass', 0, 3.35, 0, .58, .1, .58, .015)

# ---------- fittings, machines, lamps
# watertight_door is made by alarms.py
# fire_box is made by alarms.py
# elevator_door is made by doors.py
# tube_lamp is made by lamps.py
# chandelier is made by lamps.py
@shape('lighting', '壁燈', '背面在 z=0', floor=False)
def wall_sconce(m): m.lathe('Brass', [(0, 0), (.06, 0), (.05, .02), (0, .03)], 14, 0, 2.05, 0, rot('x', 90)); m.tube('Brass', [(0, 2.05, .02), (0, 1.98, .1), (0, 2.02, .16), (0, 2.1, .16)], .01, 6); m.lathe('Lamp', [(.055, 0), (.1, 0.0), (.065, .17), (0, .17)], 14, 0, 2.1, .16)
# lamp_post is made by lamps.py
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
# bar_counter and bar_shelf are made by bar.py
# display_case is made by leisure.py
# bookcase is made by cabin.py
# towel_cart is made by carts.py
# dropped_luggage is made by luggage.py
# planter_tree and round_planter are made by planters.py
# ---------- top deck
# lifeboat is made by lifeboat.py; swimming_pool, hot_tub, water_slide, helipad and funnel by topdeck.py

# ocean_liner, the whole ship, is made by liner.py

if __name__ == '__main__':
    pick = sys.argv[1:] or list(S); idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in pick:
        cat, zh, note, f, kw = S[n]; cat = PLACE.get(n, cat); t = time.time(); m = Model(n); f(m); os.makedirs(os.path.join(ROOT, cat), exist_ok=True); tri, size = m.save(os.path.join(ROOT, cat, n + '.glb'), '../' * (cat.count('/') + 1) + 'tex/', **kw)
        it = dict(zh=zh, file=f'{cat}/{n}.glb', tris=tri, size=size, parts=[p for p in m.parts if p != 'body']); it.update(note=note) if note else 0; I['categories'].setdefault(cat, dict(zh=PLACE_ZH.get(cat) or ZH[cat], items={}))['items'][n] = it; print(f'{n:20s}{tri:7d} tris {size} {time.time() - t:.0f}s', flush=True)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
