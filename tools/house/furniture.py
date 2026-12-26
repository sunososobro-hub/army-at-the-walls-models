"""Living-room and kitchen furniture of a Taiwanese townhouse: sofa, coffee table, TV cabinet, fridge
(styles/modern/realistic/furniture/home/) and the family altar (styles/taiwan/realistic/furniture/).
  python3 tools/house/furniture.py [name ...]       needs numpy, Pillow, bpy (ray caster for the baked shade)
Metres, base at y = 0, front +z, centred: put the back (-z) against the wall. Textures are the shared ones in
styles/modern/realistic/tex/; altar_scroll_c.jpg (our own painting of the hanging) is made here."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cruise'))
from kit import Model, MATS, V, rot

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX = os.path.join(ROOT, 'styles/modern/realistic/tex')
# new looks get names of their own: the game shares materials by name between models
MATS.update({
 'SofaCloth': dict(c='linen_c', r=.95, m=.35, col=(.16, .21, .2)), 'SofaPillow': dict(c='linen_c', r=.95, m=.3, col=(.55, .27, .1)),
 'Walnut': dict(c='teak_c', r=.45, m=.8, col=(.5, .42, .36)), 'Oak': dict(c='teak_c', r=.55, m=.8, col=(1.25, 1.2, 1.1)),
 'Rosewood': dict(c='mahogany_c', n='mahogany_n', r=.3, m=.7, col=(.75, .5, .45)),
 'White': dict(col=(.72, .73, .72), r=.28), 'Gasket': dict(col=(.14, .14, .14), r=.7), 'Chrome': dict(col=(.55, .56, .58), r=.22, metal=.9),
 'Screen': dict(col=(.012, .016, .022), r=.08), 'Plastic': dict(col=(.02, .02, .021), r=.45),
 'Lacquer': dict(col=(.33, .012, .01), r=.25), 'Gilt': dict(col=(.85, .58, .2), r=.3, metal=.8),
 'Celadon': dict(col=(.3, .45, .38), r=.2), 'Tea': dict(col=(.2, .08, .01), r=.1), 'Ash': dict(col=(.36, .34, .3), r=1),
 'Incense': dict(col=(.3, .1, .03), r=.9), 'Ember': dict(col=(1, .25, .05), r=.6, em=(1, .25, .03)),
 'RedLamp': dict(col=(.8, .06, .03), r=.3, em=(.9, .08, .03)), 'Orange': dict(col=(.9, .28, .005), r=.55),
 'MagnetA': dict(col=(.6, .05, .03), r=.4), 'MagnetB': dict(col=(.03, .2, .5), r=.4), 'MagnetC': dict(col=(.8, .55, .02), r=.4), 'Paper': dict(col=(.82, .8, .72), r=.9),
 'Scroll': dict(c='altar_scroll_c', r=.8),
})

def cushion(m, mat, x, y, z, w, h, d, r=.05, n=5, puff=.012, R=None):
    """a soft block: every side a grid pulled round at the edges and swollen in the middle"""
    S = V(w, h, d) / 2; r = min(r, min(S) * .9); I = S - r; off = m.rng.random(2)
    with m.at(x, y, z, R):
        for a in range(3):
            b, c = (a + 1) % 3, (a + 2) % 3
            for sg in (1, -1):
                def line(k): return np.r_[-S[k], np.linspace(-I[k], I[k], n), S[k]]
                P = []
                for v in line(c):
                    row = []
                    for u in line(b):
                        p = np.zeros(3); p[a] = sg * S[a]; p[b] = u; p[c] = v
                        core = np.clip(p, -I, I); e = p - core; q = core + e / np.linalg.norm(e) * r
                        fb = max(0, 1 - (u / S[b]) ** 2); fc = max(0, 1 - (v / S[c]) ** 2); q[a] += sg * puff * fb * fc
                        row.append(q)
                    P.append(row)
                P = np.array(P); tile = MATS[mat].get('m', 1); uv = np.stack([P[..., b], P[..., c]], 2) / tile + off
                m.grid(mat, P, uv=uv, ang=80, flip=sg < 0)

def leg(m, mat, x, z, h, r0, r1, seg=10): m.lathe(mat, [(0, 0), (r0, 0), (r1, h), (0, h)], seg, x, 0, z, ang=40)

def sofa(m):
    W = 1.92
    for sx in (-1, 1):
        for sz in (-1, 1): leg(m, 'Walnut', sx * .86, sz * .33, .11, .02, .034)
    m.box('Walnut', 0, .135, 0, W - .04, .05, .82, .012)
    cushion(m, 'SofaCloth', 0, .235, .0, W - .3, .15, .82, .04, puff=0)
    for x in (-.54, 0, .54):
        cushion(m, 'SofaCloth', x, .375, .09, .535, .14, .65, .055, puff=.018)
        cushion(m, 'SofaCloth', x, .62, -.22, .53, .40, .17, .07, puff=.03, R=rot('x', -10))
    cushion(m, 'SofaCloth', 0, .52, -.35, W - .3, .52, .12, .045, puff=0)
    for sx in (-1, 1): cushion(m, 'SofaCloth', sx * .885, .39, 0, .15, .46, .84, .068, puff=.008)
    for sx in (-1, 1): cushion(m, 'SofaPillow', sx * .64, .60, -.06, .36, .34, .11, .05, puff=.04, R=rot('x', -14) @ rot('z', sx * 9))

def teacup(m, x, y, z):
    m.lathe('Celadon', [(0, 0), (.016, 0), (.027, .038), (.0235, .038), (.015, .008), (0, .008)], 10, x, y, z, ang=50)
    m.lathe('Tea', [(.022, .03), (0, .03)], 10, x, y, z)

def coffee_table(m):
    W, D, H = 1.1, .6, .44
    for sz in (-1, 1): m.box('Oak', 0, H - .02, sz * (D / 2 - .035), W, .04, .07, .008)
    for sx in (-1, 1): m.box('Oak', sx * (W / 2 - .035), H - .02, 0, .07, .04, D - .14, .008, 'z')
    m.box('Walnut', 0, H - .024, 0, W - .14, .03, D - .14, .002, 'x')
    for sx in (-1, 1):
        for sz in (-1, 1): leg(m, 'Oak', sx * .48, sz * .23, H - .04, .02, .03)
    for sz in (-1, 1): m.box('Oak', 0, H - .075, sz * .23, .94, .06, .022)
    for sx in (-1, 1): m.box('Oak', sx * .48, H - .075, 0, .022, .06, .44)
    m.box('Oak', 0, .14, 0, .94, .022, .42, .005, 'x')
    # tea tray, pot and cups
    m.box('Rosewood', -.14, H + .009, .02, .40, .018, .26, .006)
    y = H + .018
    m.lathe('Celadon', [(0, 0), (.042, 0), (.07, .028), (.072, .055), (.05, .085), (.03, .09), (.034, .098), (.012, .106), (.014, .12), (0, .124)], 16, -.22, y, .0, ang=60)
    m.tube('Celadon', [(-.16, y + .04, 0), (-.125, y + .06, 0), (-.105, y + .09, 0)], [.016, .012, .008], 8)
    m.tube('Celadon', [(-.285, y + .075, 0), (-.325, y + .068, 0), (-.322, y + .035, 0), (-.285, y + .025, 0)], .009, 6)
    for x, z in ((-.06, .08), (-.02, -.03), (-.11, .1)): teacup(m, x, y, z)
    # two magazines on the lower shelf, a remote on top
    m.box('MagnetB', .18, .157, .02, .24, .012, .31, .002); m.box('Paper', .19, .169, .0, .22, .012, .29, .002)
    with m.at(.3, H, .08, rot('y', 24)): m.box('Plastic', 0, .011, 0, .045, .02, .17, .006); m.box('MagnetA', 0, .022, -.06, .012, .004, .012, .001)

def tv_cabinet(m):
    W, D, H = 1.6, .45, .52
    for sx in (-1, 1):
        for sz in (-1, 1): leg(m, 'Walnut', sx * .72, sz * .16, .1, .016, .028)
    m.box('Walnut', 0, .115, 0, W, .03, D, .006, 'x'); m.box('Walnut', 0, H - .016, 0, W + .02, .032, D + .01, .008, 'x')
    for x in (-W / 2 + .015, -.3, .3, W / 2 - .015): m.box('Walnut', x, .31, 0, .03, .37, D - .01, .004, 'y')
    m.box('Walnut', 0, .31, -D / 2 + .012, W - .03, .37, .014, .001, 'x')
    for sx in (-1, 1):
        x = sx * .54; m.box('Oak', x, .31, D / 2 - .012, .445, .35, .022, .006, 'y')
        for i in range(-3, 4): m.box('Oak', x + i * .056, .31, D / 2 + .001, .02, .30, .01, .003, 'y')
        m.cyl('Gilt', x - sx * .18, .31, D / 2 + .02, .016, .024, 10, 'z')
    m.box('Oak', 0, .31, 0, .57, .022, D - .05, .003, 'x')
    m.box('Plastic', 0, .355, -.02, .38, .068, .26, .008)                                                            # player in the open middle
    for i in range(3): m.box('Chrome', .08 + i * .035, .355, .112, .016, .016, .004, .001)
    for i, c in enumerate(('MagnetB', 'Paper', 'MagnetA', 'Paper', 'MagnetC', 'MagnetB', 'Paper')):
        m.box(c, -.2 + i * .037, .215 - (i % 3) * .004, .06, .026, .155 - (i % 3) * .008, .2, .002)
    # the set: thin frame, dark screen, two feet
    y = H + .06
    m.box('Plastic', 0, y + .36, -.05, 1.26, .72, .035, .008); m.box('Screen', 0, y + .366, -.031, 1.232, .686, .004, .001)
    m.box('Plastic', 0, y + .3, -.085, .7, .36, .04, .012)
    for sx in (-1, 1): m.tube('Plastic', [(sx * .42, H + .006, .07), (sx * .4, H + .012, -.04), (sx * .39, y + .04, -.055), (sx * .42, H + .012, -.04), (sx * .46, H + .006, -.14)], .009, 6)
    m.cyl('Ember', .56, y + .012, -.031, .004, .004, 6, 'z')

def fridge(m):
    W, D, H = .68, .66, 1.74
    for sx in (-1, 1):
        for sz in (-1, 1): m.cyl('Plastic', sx * .28, .015, sz * .27, .025, .03, 8)
    m.box('White', 0, .9, -.04, W, H - .06, D - .1, .018, 'y')
    m.box('Plastic', 0, .075, D / 2 - .1, W - .06, .07, .02)
    for i in range(9): m.box('Chrome', -.24 + i * .06, .075, D / 2 - .088, .034, .006, .004, .001)
    for y0, y1 in ((.12, 1.17), (1.19, H)):
        h = y1 - y0; y = y0 + h / 2
        m.box('Gasket', 0, y, D / 2 - .084, W - .03, h - .02, .016, .002)
        m.box('White', 0, y, D / 2 - .045, W, h, .066, .022, 'y')
    for y, h in ((.86, .48), (1.34, .22)):                                                                            # handles by the left edge
        m.box('Chrome', -W / 2 + .075, y, D / 2 + .03, .028, h, .022, .008, 'y')
        for s in (-1, 1): m.box('Chrome', -W / 2 + .075, y + s * (h / 2 - .03), D / 2 + .004, .022, .03, .045, .004)
    for x, y, c in ((.14, 1.55, 'MagnetA'), (.23, 1.47, 'MagnetB'), (.05, 1.42, 'MagnetC')): m.cyl(c, x, y, D / 2 - .008, .022, .012, 10, 'z')
    with m.at(.13, .93, D / 2 - .011, rot('z', -4)): m.box('Paper', 0, 0, 0, .17, .23, .002, .0005); m.cyl('MagnetA', 0, .1, .006, .018, .01, 10, 'z')
    m.box('Chrome', .16, H - .05, D / 2 - .011, .14, .022, .002, .0005)

def altar_table(m):
    W = 1.62; zb = -.18
    # the hanging on the wall behind: a painted panel in a lacquer and gilt frame
    z = -.405; y0, y1, w = 1.27, 2.12, 1.24
    P = np.array([[(-w / 2, y0, z + .022), (w / 2, y0, z + .022)], [(-w / 2, y1, z + .022), (w / 2, y1, z + .022)]])
    m.grid('Scroll', P, uv=np.array([[(0, 0), (1, 0)], [(0, 1), (1, 1)]], float))
    for y in (y0 - .03, y1 + .03): m.box('Lacquer', 0, y, z + .02, w + .12, .06, .04, .01, 'x'); m.box('Gilt', 0, y + (.028 if y < 1.5 else -.028), z + .04, w + .012, .012, .008, .002)
    for sx in (-1, 1): m.box('Lacquer', sx * (w / 2 + .03), (y0 + y1) / 2, z + .02, .06, y1 - y0, .04, .01, 'y'); m.box('Gilt', sx * (w / 2 + .003), (y0 + y1) / 2, z + .04, .012, y1 - y0, .008, .002)
    # the long high table with upturned ends
    T = 1.14
    m.box('Rosewood', 0, T - .03, zb, W - .1, .06, .44, .008, 'x')
    for sx in (-1, 1):
        m.tube('Rosewood', [(sx * (W / 2 - .06), T - .02, zb), (sx * (W / 2 - .01), T - .005, zb), (sx * (W / 2 + .012), T + .035, zb), (sx * (W / 2 - .008), T + .06, zb)], [.028, .028, .024, .016], 6)
        for s in (-1, 1): m.tube('Rosewood', [(sx * (W / 2 - .06), T - .02, zb + s * .2), (sx * (W / 2 + .005), T + .03, zb + s * .2)], .018, 6)
        for s in (-1, 1): m.box('Rosewood', sx * .68, (T - .06) / 2, zb + s * .17, .065, T - .06, .065, .01, 'y')
        m.box('Rosewood', sx * .68, .16, zb, .04, .05, .3); m.box('Rosewood', sx * .68, .74, zb, .03, .28, .28)
    m.box('Lacquer', 0, T - .14, zb + .185, 1.31, .15, .024, .004, 'x')
    for x in (-.43, 0, .43): m.panel('Gilt', x, T - .14, zb + .199, .36, .105, .008, .012); m.torus('Gilt', x, T - .14, zb + .2, .028, .006, 12, 5)
    m.box('Rosewood', 0, T - .14, zb - .19, 1.31, .15, .024, .004, 'x')
    # the lower square table in front
    t = .84; zf = .2
    m.box('Rosewood', 0, t - .025, zf, .92, .05, .46, .008, 'x')
    for sx in (-1, 1):
        for s in (-1, 1): m.box('Rosewood', sx * .41, (t - .05) / 2, zf + s * .18, .055, t - .05, .055, .01, 'y')
        m.box('Lacquer', sx * .41, t - .13, zf, .022, .16, .31, .003)
    m.box('Lacquer', 0, t - .16, zf + .19, .765, .22, .022, .004, 'x')
    m.panel('Gilt', 0, t - .16, zf + .202, .72, .18, .008, .012); m.torus('Gilt', 0, t - .16, zf + .204, .06, .008, 20, 5); m.ball('Gilt', 0, t - .16, zf + .2, .03, 10, .9)
    for sx in (-1, 1):
        for k in (.2, .28): m.torus('Gilt', sx * k, t - .16, zf + .203, .028, .005, 10, 4)
    # ancestor tablet in its little shrine, and the two red lamps
    x = .4
    m.box('Gilt', x, T + .02, zb - .03, .26, .04, .14, .008); m.box('Lacquer', x, T + .2, zb - .06, .2, .32, .05, .006, 'y')
    m.box('Gilt', x, T + .2, zb - .032, .12, .26, .008, .002); m.box('Lacquer', x, T + .2, zb - .027, .085, .22, .006, .001)
    for i in range(5): m.box('Gilt', x, T + .28 - i * .04, zb - .022, .03, .024, .004, .001)
    for sx in (-1, 1): m.box('Gilt', x + sx * .11, T + .2, zb - .06, .022, .32, .05, .004, 'y')
    m.lathe('Gilt', [(0, 0), (.15, 0), (.13, .03), (.05, .05), (0, .06)], 4, x, T + .36, zb - .06, rot('y', 45), ang=20, sz=.45)
    for sx in (-1, 1):
        x = sx * .66
        m.lathe('Gilt', [(0, 0), (.06, 0), (.055, .015), (.018, .03), (.012, .17), (.03, .19), (0, .19)], 12, x, T, zb, ang=40)
        m.lathe('RedLamp', [(0, 0), (.028, 0), (.052, .05), (.048, .11), (.022, .15), (0, .155)], 12, x, T + .19, zb, ang=70)
        m.lathe('Gilt', [(.024, 0), (.018, .02), (0, .035)], 10, x, T + .34, zb)
    # incense burner with three sticks
    y = T; zc = zb + .08
    for a in range(3): m.ball('Gilt', .06 * np.sin(a * 2.094), y + .018, zc + .06 * np.cos(a * 2.094), .02, 8)
    m.lathe('Gilt', [(0, .025), (.055, .025), (.098, .06), (.095, .1), (.078, .125), (.09, .14), (.078, .14), (.07, .13)], 16, 0, y, zc, ang=50)
    m.lathe('Ash', [(.072, .13), (0, .135)], 16, 0, y, zc)
    for sx in (-1, 1): m.torus('Gilt', sx * .105, y + .105, zc, .025, .007, 10, 5)
    for dx in (-.02, 0, .02): m.tube('Incense', [(dx, y + .13, zc), (dx * 1.6, y + .36, zc)], .0025, 4); m.ball('Ember', dx * 1.6, y + .362, zc, .004, 6)
    # a vase of green on the left, oranges and three cups on the low table
    x = -.4
    m.lathe('Celadon', [(0, 0), (.045, 0), (.075, .07), (.06, .14), (.028, .18), (.028, .22), (.045, .24), (.032, .24)], 14, x, T, zb - .02, ang=60)
    for i in range(7):
        a = i * 2.4; e = (x + .09 * np.sin(a), T + .38 + .03 * (i % 3), zb - .02 + .07 * np.cos(a))
        m.tube('Greens', [(x, T + .22, zb - .02), ((x + e[0]) / 2, T + .34, (zb - .02 + e[2]) / 2), e], [.004, .012, .001], 4)
    for sx in (-1, 1):
        x = sx * .29
        m.lathe('Gilt', [(0, 0), (.055, 0), (.025, .012), (.02, .045), (.1, .065), (.09, .068), (0, .058)], 14, x, t, zf, ang=40)
        for dx, dy, dz in ((-.04, .09, -.02), (.04, .09, -.02), (0, .09, .045), (0, .15, 0)): m.ball('Orange', x + dx, t + dy, zf + dz, .038, 10)
    for x in (-.08, 0, .08): teacup(m, x, t, zf + .12)

def scroll_picture():
    """the hanging: a red ground, a gilt halo over a lotus seat, the household's four wishes and a couplet, all drawn here"""
    W, H = 1024, 702; im = Image.new('RGB', (W, H), (122, 14, 12)); d = ImageDraw.Draw(im); gold, pale = (226, 176, 70), (250, 222, 140)
    font = lambda s: ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', s, index=3)
    rng = np.random.default_rng(3)
    d.rectangle((14, 14, W - 15, H - 15), outline=gold, width=5); d.rectangle((28, 28, W - 29, H - 29), outline=gold, width=2)
    for x, line in ((W - 100, '金爐不斷千年火'), (100, '玉盞常明萬歲燈')):
        d.rectangle((x - 46, 52, x + 46, H - 52), fill=(152, 22, 16), outline=gold, width=3)
        for i, c in enumerate(line): d.text((x, 98 + i * 84), c, font=font(64), fill=pale, anchor='mm')
    for i, c in enumerate('闔家平安'): d.text((W / 2 + (i - 1.5) * -108, 98), c, font=font(78), fill=pale, anchor='mm')
    cx, cy = W / 2, 385
    for k in range(36):
        a = k / 36 * 2 * np.pi; d.line((cx + 150 * np.cos(a), cy + 150 * np.sin(a), cx + (205 + 25 * (k % 2)) * np.cos(a), cy + (205 + 25 * (k % 2)) * np.sin(a)), fill=(196, 122, 42), width=5)
    for r, c in ((158, gold), (146, (242, 208, 126)), (128, (188, 40, 22)), (116, (206, 62, 30))): d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c)
    d.text((cx, cy), '福', font=font(170), fill=pale, anchor='mm')
    for k in (-3, 3, -2, 2, -1, 1, 0):
        x = cx + k * 66; y = 600 + abs(k) * 4; d.polygon([(x, y - 58), (x + 30, y - 22), (x + 36, y + 16), (x, y + 40), (x - 36, y + 16), (x - 30, y - 22)], fill=(214, 100, 92), outline=pale, width=3)
    d.rectangle((cx - 260, 642, cx + 260, 660), fill=gold)
    a = np.asarray(im, float) + rng.normal(0, 5, (H, W))[..., None]                                                   # the weave of the cloth
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(TEX, 'altar_scroll_c.jpg'), quality=88)

HOME = ('styles/modern/realistic', 'furniture/home', '家具・住家', '../../tex/')
ALTAR = ('styles/taiwan/realistic', 'furniture', '家具', '../../../modern/realistic/tex/')
ITEMS = {
 'sofa': (sofa, '三人沙發', HOME, '布沙發，寬 1.9 m，靠牆放'),
 'coffee_table': (coffee_table, '茶几', HOME, '上面有茶盤茶壺，寬 1.1 m'),
 'tv_cabinet': (tv_cabinet, '電視櫃加電視', HOME, '寬 1.6 m，靠牆；螢幕是關著的'),
 'fridge': (fridge, '冰箱', HOME, '雙門，高 1.74 m，靠牆'),
 'altar_table': (altar_table, '神明廳神桌', ALTAR, '長案桌加八仙桌、神明燈、香爐、公媽牌位、牆上掛圖；背面 z=-0.41 貼牆'),
}

if __name__ == '__main__':
    scroll_picture()
    for name in sys.argv[1:] or ITEMS:
        fn, zh, (shelf, cat, catzh, tex), note = ITEMS[name]
        m = Model(name); fn(m); os.makedirs(os.path.join(ROOT, shelf, cat), exist_ok=True); f = os.path.join(ROOT, shelf, cat, name + '.glb')
        tri, size = m.save(f, tex, reach=.5); print(name, tri, size, os.path.getsize(f))
        idx = os.path.join(ROOT, shelf, 'index.json'); raw = open(idx, encoding='utf8').read(); I = json.loads(raw)
        I['categories'].setdefault(cat, {'zh': catzh, 'items': {}})['items'][name] = {'zh': zh, 'file': f'{cat}/{name}.glb', 'tris': tri, 'size': size, 'parts': [], 'note': note}
        ind = len(raw.split('\n')[1]) - len(raw.split('\n')[1].lstrip()) if '\n ' in raw else None
        open(idx, 'w', encoding='utf8').write(json.dumps(I, ensure_ascii=False, indent=ind) + ('\n' if raw.endswith('\n') else ''))
