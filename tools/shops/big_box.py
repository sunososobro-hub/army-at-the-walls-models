"""Bigger stand-alone businesses: styles/taiwan/lowpoly/shops/ (supermarket, hypermarket, gas station).
  python3 tools/shops/big_box.py        needs numpy
One mesh, vertex colours, no texture, no lettering or real marks. Metres, origin at the middle of the plot, ground at y = 0, front +z.
Plinths, walls and posts reach y = -1 so a sloping street shows no gap."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from food_drink import *

GLASS, ASPHALT, PAINT, BRICK, METAL, RIB = '#46636b', '#5d6062', '#e6e4da', '#a9735c', '#d6d6d0', '#bcbfbc'

def facade(m, pts, col, back=False):
    """flat shape at its own depth: pts = [(x, y, z)], counterclockwise seen from the front"""
    for a, b in zip(pts[1:], pts[2:]): m.tri(pts[0], *((b, a) if back else (a, b)), col)

def glazing(m, x0, x1, y0, y1, z, step, col=FRAME, t=.07, rail=None):
    """open window frames, the room behind shows through"""
    n = max(1, round((x1 - x0) / step))
    for i in range(n + 1): x = x0 + (x1 - x0) * i / n; m.box(x - t / 2, y0, z - .05, x + t / 2, y1, z + .05, col)
    for y in (y0, y1 - t) + ((rail,) if rail else ()): m.box(x0, y, z - .05, x1, y + t, z + .05, col)

def cart(m, x, y, z, s, col):
    """flat shopping-cart icon facing +z"""
    poly(m, [(x - .26 * s, y + .22 * s), (x + .3 * s, y + .22 * s), (x + .4 * s, y + .6 * s), (x - .36 * s, y + .6 * s)], z, col)
    rect(m, x - .55 * s, y + .66 * s, x - .34 * s, y + .73 * s, z, col); poly(m, [(x - .42 * s, y + .66 * s), (x - .36 * s, y + .6 * s), (x - .3 * s, y + .6 * s), (x - .36 * s, y + .7 * s)], z, col)
    rect(m, x - .26 * s, y + .11 * s, x + .3 * s, y + .17 * s, z, col)
    for dx in (-.18, .22): oval(m, x + dx * s, y + .05 * s, .07 * s, .07 * s, z, col, 8)

def trolley(m, x, z):
    """one supermarket trolley seen from its side, nose to +x"""
    for u in (-.24, .24):
        for a, b in (((-.32, .92), (.36, .92)), ((-.32, .56), (.36, .64)), ((-.32, .56), (-.42, 1.04)), ((.36, .64), (.36, .92)), ((.02, .6), (.02, .92)), ((-.28, .6), (-.18, .24))):
            m.beam((x + a[0], a[1], z + u), (x + b[0], b[1], z + u), .028, STEEL)
        for a in (-.18, .26): m.rod((x + a, .18, z + u - .03), (x + a, .18, z + u + .03), .06, DARK, k=5)
    m.beam((x - .2, .27, z), (x + .28, .27, z), .46, STEEL, .025)
    m.beam((x - .42, 1.04, z - .26), (x - .42, 1.04, z + .26), .05, '#c9483a')

def crate(m, x, y, z, fruit, n=3):
    """open wooden crate heaped with fruit"""
    m.box(x - .42, y, z - .3, x + .42, y + .16, z + .3, WOOD)
    for i in range(3):
        for j in range(3): m.ball((x - .27 + i * .27, y + .19 + .03 * (j == 1), z - .18 + j * .18), .13, fruit, 4, 2)

def shelves(m, x0, x1, z, h=1.7, seed=0):
    """a gondola of goods"""
    m.box(x0, .1, z - .26, x1, h, z - .2, '#c3c8ca')
    C = ('#c9483a', '#e2a32b', '#40645a', PAPER, '#7a9a44', '#5b7f8a', '#b98552')
    for r, y in enumerate((.3, .75, 1.2)):
        m.box(x0, y, z - .2, x1, y + .04, z + .12, STEEL)
        n = int((x1 - x0) / .6)
        for k in range(n): x = x0 + .03 + k * (x1 - x0) / n; m.box(x, y + .04, z - .14, x + (x1 - x0) / n - .06, y + .24 + .1 * ((k + r) % 3 == 0), z + .06, C[(k * 3 + r + seed) % len(C)])

# 2026-12-26: reshaped after realistic reference pictures (weathered tile, grey roofs, natural colours)
TAN, TAN2, JOINT, ROOF, SLAB, GREY, GREY2 = '#c6b69a', '#bdac90', '#968a76', '#9b9a93', '#b4b1a8', '#b5b7b4', '#8b8f90'
GRASS, AMBER, TOMATO, BUTTER, AWNING, BRONZE = '#3f7f3f', '#e2a92e', '#c8452f', '#e8d898', '#d8d2b8', '#5c554a'

def tiles(m, x0, x1, y0, y1, z, out, step=.42, col=JOINT):
    """grout lines on a wall facing z (out = +1 or -1)"""
    za, zb = sorted((z, z + out * .006))
    y = y0 + step
    while y < y1 - .05: m.box(x0, y, za, x1, y + .018, zb, col); y += step
    n = max(1, round((x1 - x0) / (step * 1.6)))
    for i in range(1, n): x = x0 + (x1 - x0) * i / n; m.box(x - .009, y0, za, x + .009, y1, zb, col)

def side_tiles(m, x, z0, z1, y0, y1, out, step=.42):
    xa, xb = sorted((x, x + out * .006)); y = y0 + step
    while y < y1 - .05: m.box(xa, y, z0, xb, y + .018, z1, JOINT); y += step
    n = max(1, round((z1 - z0) / (step * 1.6)))
    for i in range(1, n): z = z0 + (z1 - z0) * i / n; m.box(xa, y0, z - .009, xb, y1, z + .009, JOINT)

def ac(m, x, y, z, w=1.3, d=.8, h=.7):
    """outdoor unit on two rails with a fan on top"""
    for u in (-w / 3, w / 3): m.box(x + u - .05, y, z - d / 2 - .06, x + u + .05, y + .1, z + d / 2 + .06, DARK)
    m.box(x - w / 2, y + .1, z - d / 2, x + w / 2, y + .1 + h, z + d / 2, GREY)
    m.rod((x - w * .18, y + .1 + h, z), (x - w * .18, y + .13 + h, z), min(d, w) * .34, DARK, k=10)
    for k in range(3): yy = y + .25 + k * h * .26; m.box(x + w * .12, yy, z + d / 2, x + w * .42, yy + .05, z + d / 2 + .012, GREY2)

def tank(m, x, y, z, r=.6, h=1.3, legs=.35):
    """stainless water tank on a stand"""
    for u in (-r * .7, r * .7):
        for v in (-r * .7, r * .7): m.beam((x + u, y, z + v), (x + u, y + legs, z + v), .07, GREY2)
    m.box(x - r * .85, y + legs - .06, z - r * .85, x + r * .85, y + legs, z + r * .85, GREY2)
    m.rod((x, y + legs, z), (x, y + legs + h, z), r, '#cfd3d3', k=14)
    for f in (.25, .6, .95): m.rod((x, y + legs + h * f, z), (x, y + legs + h * f + .04, z), r + .02, GREY2, k=14, caps=False)
    m.rod((x, y + legs + h, z), (x, y + legs + h + .18, z), r, GREY, r * .25, 14)

def supermarket():
    m = Mesh(); W, F, B, H, T = 6.2, 2.0, -4.6, 3.35, 4.85
    G = 1.55                                          # shop glass, just behind the sign face
    m.box(-W - .5, -1, B - .3, W + .5, .1, 4.4, SLAB)
    for x in (-4.6, -2.3, 0, 2.3, 4.6): m.box(x - .008, .1, F + .1, x + .008, .106, 4.4, STONE)
    m.box(-6.7, .1, 3.2, 6.7, .106, 3.216, STONE)
    # shell: tiled back, sides and end piers
    m.box(-W, -1, B, W, T, B + .2, TAN); tiles(m, -W, W, .1, T, B, -1)
    for s in (-1, 1):
        m.box(min(s * W, s * (W - .2)), -1, B, max(s * W, s * (W - .2)), T, F, TAN); side_tiles(m, s * W, B, F, .1, T, s)
        m.box(min(s * W, s * (W - .55)), -1, F - .5, max(s * W, s * (W - .55)), H, F + .04, TAN); tiles(m, *sorted((s * W, s * (W - .55))), .1, H, F + .04, 1, .3)
        m.box(min(s * (W + .04), s * (W - .59)), -1, F - .54, max(s * (W + .04), s * (W - .59)), .45, F + .08, TAN2)
    # flat weathered roof inside a low parapet
    m.box(-W + .2, H + .5, B + .2, W - .2, T - .42, F - .2, ROOF)
    for x0, x1, z0, z1 in ((-W, W, B, B + .22), (-W, -W + .22, B + .22, F - .22), (W - .22, W, B + .22, F - .22)):
        m.box(x0 - .06, T, z0 - .06, x1 + .06, T + .12, z1 + .06, GREY)
    m.box(-W, H, F - .2, W, T, F + .06, TAN); m.box(-W - .08, T, F - .26, W + .08, T + .12, F + .14, GREY)
    # sign band: green borders, green cart panel, yellow with red slashes, cream with fruit
    y0, y1, z = H + .12, T - .1, F + .09
    m.box(-W + .06, y0 - .08, F, W - .06, y1 + .08, z, GRASS)
    def panel(pts, col, lift): facade(m, [(x, y, z + lift) for x, y in pts], col)
    panel([(-6.0, y0 + .08), (-2.9, y0 + .08), (-2.3, y1 - .08), (-6.0, y1 - .08)], '#4f9440', .004)
    panel([(-2.9, y0 + .08), (1.0, y0 + .08), (1.0, y1 - .08), (-2.3, y1 - .08)], AMBER, .004)
    panel([(1.0, y0 + .08), (6.0, y0 + .08), (6.0, y1 - .08), (1.0, y1 - .08)], BUTTER, .004)
    for x, c, w in ((-2.55, TOMATO, .7), (-1.6, '#e8792a', .35), (-.3, TOMATO, .55), (.5, '#e8792a', .25)):
        panel([(x, y0 + .08), (x + w, y0 + .08), (x + w + .6, y1 - .08), (x + .6, y1 - .08)], c, .008)
    cart(m, -4.35, y0 + .24, z + .012, 1.15, PAPER)
    for x, y, r in ((-5.45, y0 + .95, .13), (-3.35, y0 + .9, .08), (-5.3, y0 + .35, .07)):
        panel([(x - r, y), (x, y - r * .25), (x + r, y), (x, y + r * .25)], BUTTER, .014); panel([(x, y - r), (x + r * .25, y), (x, y + r), (x - r * .25, y)], BUTTER, .016)
    for x, y, r, c in ((2.0, y0 + .5, .3, TOMATO), (3.05, y0 + .78, .24, TOMATO), (3.65, y0 + .45, .29, '#c9362b'), (2.55, y0 + .3, .17, '#e8792a')):
        oval(m, x, y, r, r * .92, z + .012, c); oval(m, x + .03, y + r, r * .42, .06, z + .016, LEAF, 8, .5); oval(m, x - .06, y + r, r * .42, .06, z + .018, LEAF, 8, -.5)
    for x, y, a in ((1.45, y0 + .9, .8), (1.7, y0 + .25, -.5), (4.25, y0 + .9, -.7), (4.45, y0 + .3, .4)): oval(m, x, y, .26, .1, z + .014, '#5f9140', 10, a)
    for k in range(6): a = k * math.pi / 3; oval(m, 2.6 + .13 * math.cos(a), y0 + .85 + .13 * math.sin(a), .12, .075, z + .013 + k * .0005, PAPER, 8, a)
    oval(m, 2.6, y0 + .85, .08, .08, z + .022, AMBER, 8)
    panel([(4.6, y0 + .08), (5.0, y0 + .08), (5.9, y0 + .72), (6.0, y1 - .08), (5.7, y0 + .7)], '#4f9440', .012)
    panel([(5.25, y0 + .08), (6.0, y0 + .08), (6.0, y0 + .75)], GRASS, .016)
    panel([(-6.0, y0 + .02), (2.0, y0 + .02), (2.0, y0 + .17), (-6.0, y0 + .17)], '#c8452f', .02)
    # tiled piers between the three bays, a dim room behind the glass
    for x in (-1.55, 1.55): m.box(x - .28, .1, G - .2, x + .28, H, G + .12, TAN); tiles(m, x - .28, x + .28, .1, H, G + .12, 1, .3)
    m.box(-W + .2, .1, B + .2, W - .2, H, B + .24, '#9a9484'); m.box(-W + .2, .1, B + .2, W - .2, .108, G - .15, '#8e897c')
    # awning: a sloping cream cloth with a green valance over the whole front
    ya, yb, zb = H + .02, H - .26, F + .68
    a, b, c, d = (-W - .12, yb, zb), (W + .12, yb, zb), (W + .12, ya, F + .02), (-W - .12, ya, F + .02)
    m.quad(a, b, c, d, AWNING); m.quad(d, c, b, a, '#cfc9b2')
    for s in (-1, 1):
        x = s * (W + .12); t = [(x, yb, zb), (x, ya, F + .02), (x, yb, F + .02)]
        m.tri(*t, AWNING); m.tri(*t[::-1], AWNING)
    m.box(-W - .14, yb - .14, zb - .03, W + .14, yb + .02, zb + .03, GRASS); m.box(-W - .14, yb - .18, zb - .03, W + .14, yb - .14, zb + .03, PAPER)
    # shopfront: bronze frames full width, double door in the middle
    for x0, x1 in ((-5.65, -1.3), (1.3, 5.65)):
        m.box(x0, .1, G - .15, x1, .34, G + .02, TAN2)
        glazing(m, x0, x1, .34, 2.72, G, 1.09, BRONZE, .08, 2.2)
    glazing(m, -1.3, 1.3, .1, 2.72, G, 1.3, BRONZE, .11, 2.3)
    glazing(m, -.62, .62, .1, 2.3, G + .05, .62, STEEL, .06)
    for x in (-.14, .14): m.box(x - .025, .9, G + .1, x + .025, 1.35, G + .13, DARK)
    m.box(-5.7, 2.72, G - .1, 5.7, H, G + .05, BRONZE)
    m.box(-1.3, .1, G, 1.3, .13, G + .65, DARK)
    # inside: gondolas, a checkout, lights
    for i, (x0, x1) in enumerate(((-5.4, -2.2), (-1.4, 1.6), (2.4, 5.4))): shelves(m, x0, x1, -2.4, 2.1, seed=i)
    shelves(m, 2.0, 5.4, -.7, seed=5); shelves(m, -5.4, -2.6, -.7, seed=2)
    m.box(-1.9, .1, -.5, -.9, .95, .2, DWOOD); m.box(-1.95, .95, -.55, -.85, 1.02, .25, STONE); m.box(-1.6, 1.02, -.3, -1.25, 1.3, -.05, DARK)
    for x in (-3.8, 0, 3.8): m.box(x - .6, 2.9, -.2, x + .6, 2.96, 0, '#fff6d8')
    # produce stands both sides of the door, a chalkboard, trolleys nested right of the door
    for x0, n in ((-5.55, 4), (3.05, 3)):
        x1 = x0 + n * .9
        for k in range(n):
            u = x0 + .45 + k * .9
            crate(m, u, .62, 2.1, ('#e2832b', '#c9483a', '#8fb545', '#f0c53a')[k]); crate(m, u, .28, 2.72, ('#8fb545', '#f0c53a', '#c9483a', '#4f7f3c')[k])
        for u in (x0 + .05, x1 - .05): m.box(u - .04, .1, 1.82, u + .04, .62, 1.9, DWOOD); m.box(u - .04, .1, 2.94, u + .04, .28, 3.02, DWOOD)
        m.box(x0, .54, 1.82, x1, .62, 2.38, GRASS); m.box(x0, .2, 2.42, x1, .28, 3.02, GRASS)
    m.box(-1.85, .25, 2.35, -1.25, 1.15, 2.42, DWOOD); m.box(-1.79, .31, 2.42, -1.31, 1.09, 2.43, '#2e3a34')
    for u in (-1.8, -1.3): m.beam((u, .1, 2.6), (u, .6, 2.38), .05, DWOOD)
    for k in range(5): trolley(m, 1.15 + k * .3, 2.7)
    # roof plant: units, ducts, pipes, a ladder top and the water tank at the back right
    ry = T - .42
    ac(m, -3.6, ry, -2.9, 1.5, .9, .7); ac(m, -1.9, ry, -3.1); ac(m, 1.2, ry, -1.2, 1.1, .7, .55)
    m.box(-4.9, ry, -3.5, -4.5, ry + .55, -1.9, GREY); m.box(-4.9, ry + .2, -1.9, -3.9, ry + .55, -1.6, GREY)
    for z in (-3.9, -3.75): m.rod((-3.0, ry + .12, z), (3.6, ry + .12, z), .045, GREY2, k=5)
    for x in (2.2, 2.65):
        m.rod((x, ry, B + .35), (x, T + .75, B + .35), .035, GREY2, k=5)
        m.rod((x, T + .75, B + .35), (x, T + .75, B - .02), .035, GREY2, k=5)
    for y in (T + .2, T + .5): m.beam((2.2, y, B + .35), (2.65, y, B + .35), .03, GREY2)
    tank(m, 4.6, ry, -3.4, .62, 1.15, .5)
    # right side wall: two high windows, an outdoor unit, conduits; a steel back door
    for zz in (-2.9, -1.5):
        m.box(W, 2.35, zz, W + .03, 3.0, zz + .9, GLASS)
        for y in (2.29, 3.0): m.box(W, y, zz - .05, W + .07, y + .06, zz + .95, BRONZE)
        for u in (zz, zz + .45, zz + .9): m.box(W, 2.35, u - .025, W + .07, 3.0, u + .025, BRONZE)
    ac_x = W + .22
    m.box(W, .9, .2, ac_x + .1, 1.55, 1.1, GREY); m.rod((ac_x + .1, 1.22, .5), (ac_x + .13, 1.22, .5), .24, DARK, k=10)
    for zz in (-3.9, 1.3): m.rod((W + .05, .1, zz), (W + .05, T - .1, zz), .04, GREY2, k=5)
    m.box(-4.6, .1, B - .06, -3.6, 2.2, B, STEEL)
    return m

def car_line(m, x, z0, z1): m.box(x - .06, .02, z0, x + .06, .03, z1, PAINT)

def shutter(m, x, z, w=2.6, h=3.0):
    m.box(x - w / 2 - .12, .1, z - .05, x + w / 2 + .12, h + .15, z + .04, FRAME)
    for k in range(int(h / .25)): y = .1 + k * .25; m.box(x - w / 2, y, z, x + w / 2, y + .23, z + .07, STEEL)

def bollard(m, x, z, col=GREY, h=.8):
    m.rod((x, .02, z), (x, h, z), .08, col, k=6); m.rod((x, h, z), (x, h + .07, z), .1, DARK, k=6)

def hypermarket():
    m = Mesh(); W, F, B, H = 14., 1., -13., 7.4
    METALW, RIBS, ORANGE, BLUE, CONC = '#cfcec6', '#b3b3ac', '#d8742c', '#64798a', '#cbc4b4'
    # parking lot, pavement
    m.box(-W - 1.5, -1, B - .5, W + 1.5, .02, 13., '#8f8e89')
    m.box(-W - .4, .02, F, W + .4, .14, F + 2.6, SLAB)
    for i in range(10):
        x = 1.0 + i * 1.55
        car_line(m, x, 6.6, 11.6)
    m.box(1.0, .02, 11.55, 15.0, .03, 11.67, PAINT); m.box(-15.0, .02, 11.55, -1.0, .03, 11.67, PAINT)
    for x in (-2.0, -5.0): arrow(m, x, 8.6)
    # the shed: concrete footing, ribbed pale metal, an orange and a blue-grey stripe
    m.box(-W, -1, B, W, 1.1, F, CONC); m.box(-W + .02, 1.1, B + .02, W - .02, H, F - .02, METALW)
    for y, h, c in ((4.7, .42, ORANGE), (5.3, .3, BLUE), (1.1, .1, STONE)): m.box(-W - .05, y, B - .05, W + .05, y + h, F + .05, c)
    for i in range(36):
        x = -W + .4 + i * .777
        for z, s in ((F, 1), (B, -1)):
            za, zb = sorted((z, z + s * .03)); m.box(x - .03, 1.2, za, x + .03, 4.7, zb, RIBS); m.box(x - .03, 5.6, za, x + .03, H, zb, RIBS)
    for i in range(17):
        z = B + .5 + i * .81
        for x, s in ((W, 1), (-W, -1)):
            xa, xb = sorted((x, x + s * .03)); m.box(xa, 1.2, z - .03, xb, 4.7, z + .03, RIBS); m.box(xa, 5.6, z - .03, xb, H, z + .03, RIBS)
    m.box(-W + .3, H, B + .3, W - .3, H + .02, F - .3, ROOF)
    for x0, x1, z0, z1 in ((-W, W, B, B + .3), (-W, -W + .3, B + .3, F), (W - .3, W, B + .3, F), (-W, W, F - .3, F)):
        m.box(x0, H, z0, x1, H + .55, z1, METALW); m.box(x0 - .08, H + .55, z0 - .08, x1 + .08, H + .68, z1 + .08, GREY2)
    for x in (-13.6, -9.0, 9.0, 13.6): m.rod((x, .14, F + .12), (x, H, F + .12), .09, GREY2, k=6)
    # roof plant, ducts, tanks
    for x, z in ((-11, -2), (-8, -2), (-11.5, -8), (-7, -10), (8, -2.5), (11, -2.5), (9, -7), (-2, -9)): ac(m, x, H + .02, z, 1.9, 1.3, .85)
    for x, z in ((-12.5, -5), (-5, -5), (4, -9)): m.rod((x, H, z), (x, H + .7, z), .3, GREY, k=8); m.rod((x, H + .7, z), (x, H + .88, z), .5, GREY2, k=8)
    m.box(1.0, H + .25, -11.5, 7.0, H + .75, -10.8, GREY); m.box(6.3, H + .25, -10.8, 7.0, H + .75, -6.0, GREY)
    for x in (1.4, 3.6, 5.8): m.box(x, H, -11.4, x + .2, H + .25, -10.9, GREY2)
    for zz in (-4.4, -4.05): m.rod((-13, H + .15, zz), (13, H + .15, zz), .08, GREY2, k=5)
    for x in (10.4, 12.3): tank(m, x, H + .02, -10.6, .8, 1.7, .3)
    # entrance block of pale concrete with a tall dark curtain wall and a flat steel canopy
    E, EZ = 6.6, F + 1.1
    for s in (-1, 1): m.box(*sorted((s * E, s * 4.7))[:1], -1, F, sorted((s * E, s * 4.7))[1], 8.3, EZ, CONC)
    m.box(-4.7, 6.9, F, 4.7, 8.3, EZ, CONC); m.box(-E - .15, 8.3, F - .5, E + .15, 8.52, EZ + .15, GREY)
    for s in (-1, 1): tiles(m, *sorted((s * E, s * 4.7)), .1, 8.3, EZ, 1, 1.2, STONE)
    tiles(m, -4.7, 4.7, 6.9, 8.3, EZ, 1, 1.2, STONE)
    z = F + .7; m.box(-4.7, .1, F, 4.7, 6.9, z, '#33464f')
    glazing(m, -4.7, 4.7, 3.7, 6.9, z + .05, 1.17, GREY2, .11, 5.3)
    glazing(m, -4.7, 4.7, .1, 3.2, z + .05, 1.17, GREY2, .11, 2.5)
    for x in (-1.55, -.8, .8, 1.55): m.box(x - .03, 1.0, z + .1, x + .03, 1.6, z + .15, DARK)
    m.box(-5.2, 3.25, z, 5.2, 3.5, EZ + 1.6, GREY2); m.box(-5.25, 3.5, z, 5.25, 3.58, EZ + 1.65, GREY)
    for x in (-4.2, -1.4, 1.4, 4.2): m.beam((x, 4.7, z), (x, 3.58, EZ + 1.4), .08, DARK)
    for x in (-4.9, 4.9): m.rod((x, .14, EZ + 1.4), (x, 3.25, EZ + 1.4), .1, GREY2, k=8)
    for i in range(14): bollard(m, -6.5 + i * 1.0, F + 3.0)
    # roof billboard on a steel lattice: red-orange field, white cart, a warehouse, sparkles
    bx, y0, y1, zz = 5.7, 9.2, 13.6, F - .1
    for x in (-4.8, -2.4, 0, 2.4, 4.8):
        for d in (0, -1.3): m.beam((x, H, zz - .2 + d), (x, y0 if d else y1 - .2, zz - .2 + d * .6), .14, DARK)
        m.beam((x, H, zz - 1.5), (x, y1 - .6, zz - .3), .09, DARK)
    for y in (8.75, 9.15): m.beam((-bx - .2, y, zz), (bx + .2, y, zz), .12, DARK)
    for i in range(10): x = -5.0 + i; m.beam((x, 8.55, zz), (x + 1, 9.15, zz), .06, DARK)
    for i in range(12): x = -bx + i * bx * 2 / 11; m.beam((x, 8.52, zz + .3), (x, 9.0, zz + .3), .05, GREY2)
    m.beam((-bx - .2, 9.0, zz + .3), (bx + .2, 9.0, zz + .3), .06, GREY2)
    m.box(-bx - .15, y0, zz - .15, bx + .15, y1, zz + .1, DARK)
    f = zz + .11
    def p(pts, col, lift): facade(m, [(x, y, f + lift) for x, y in pts], col)
    p([(-bx, y0 + .15), (bx, y0 + .15), (bx, y1 - .15), (-bx, y1 - .15)], '#c9452a', 0)
    p([(-.6, y0 + .15), (bx, y0 + .15), (bx, y1 - .15), (1.4, y1 - .15)], '#e0642a', .004)
    for x, w, c in ((-4.9, .5, '#e0642a'), (2.6, .6, AMBER), (3.5, .35, AMBER)): p([(x, y0 + .15), (x + w, y0 + .15), (x + w + 1.6, y1 - .15), (x + 1.6, y1 - .15)], c, .008)
    cart(m, -2.5, y0 + .75, f + .014, 2.7, PAPER)
    p([(.7, y0 + .55), (4.3, y0 + .55), (4.3, y0 + 2.1), (.7, y0 + 2.1)], AMBER, .016)
    p([(.5, y0 + 2.1), (4.5, y0 + 2.1), (4.0, y0 + 2.9), (1.0, y0 + 2.9)], '#f3c85a', .018)
    for x in (1.1, 2.15, 3.2): p([(x, y0 + .55), (x + .7, y0 + .55), (x + .7, y0 + 1.6), (x, y0 + 1.6)], '#b6381f', .022)
    for x, y, r in ((-4.4, y1 - .8, .3), (-.5, y1 - .65, .22), (4.6, y1 - .75, .28), (.1, y0 + .7, .16)):
        p([(x - r, y), (x, y - r * .25), (x + r, y), (x, y + r * .25)], BUTTER, .026); p([(x, y - r), (x + r * .25, y), (x, y + r), (x - r * .25, y)], BUTTER, .028)
    # high windows, loading shutters, side windows, back door
    for s in (-1, 1):
        for k in range(2): x = s * (8.6 + k * 2.4); m.box(x - .6, 3.0, F, x + .6, 3.9, F + .06, GLASS); glazing(m, x - .62, x + .62, 2.98, 3.92, F + .09, .62, GREY2)
    shutter(m, 12.4, F + .02, 1.8, 2.5)
    for k in range(3): m.box(W, 2.0, -10 + k * 3.2, W + .06, 3.2, -8.2 + k * 3.2, GLASS)
    for z0 in (-3.6, -2.4): m.box(W, .1, z0, W + .08, 2.3, z0 + .9, GREY2)
    shutter(m, -9.0, B - .09)
    m.box(5, .02, B - .08, 6.2, 2.3, B, STEEL)
    # corrugated trolley and bike shelter on the left, with trolleys and racks; two lamp posts
    for x in (-13.6, -10.5, -7.4):
        for z in (4.6, 7.0): m.rod((x, .02, z), (x, 2.35 if z < 5 else 2.1, z), .07, GREY2, k=6)
    a, b, c, d = (-14.0, 2.18, 7.3), (-7.0, 2.18, 7.3), (-7.0, 2.6, 4.3), (-14.0, 2.6, 4.3)
    m.quad(a, b, c, d, GREY); m.quad(d, c, b, a, GREY2)
    for i in range(15): x = -14.0 + i * .5; m.beam((x, 2.61, 4.3), (x, 2.19, 7.3), .07, GREY2, .05)
    for k in range(8): trolley(m, -13.0 + k * .4, 5.8)
    for k in range(6): x = -9.6 + k * .4; m.beam((x, .02, 5.2), (x, .65, 5.2), .05, GREY2); m.beam((x, .65, 5.2), (x, .65, 6.4), .05, GREY2); m.beam((x, .65, 6.4), (x, .02, 6.4), .05, GREY2)
    for s in (-1, 1):
        x = s * 15.0; m.rod((x, -1, 6.6), (x, 6.0, 6.6), .09, FRAME, .06, 8); m.beam((x, 6.0, 6.6), (x - s * .9, 6.1, 6.6), .09, FRAME); m.box(x - s * .9 - .3, 5.95, 6.42, x - s * .9 + .3, 6.12, 6.78, '#fff6d8')
    return m

OCHRE, ORED, NAVY = '#e0a826', '#cf5530', '#3c4a57'

def pump(m, x, z):
    """dispenser seen from the street: orange head, cream body with blue-grey face, hoses at both sides"""
    m.box(x - .46, .2, z - .32, x + .46, .42, z + .32, DARK)
    m.box(x - .4, .42, z - .27, x + .4, 1.95, z + .27, '#dad6c9')
    for u in (-.45, .34): m.box(x + u, .42, z - .3, x + u + .11, 2.2, z + .3, NAVY)
    m.box(x - .46, 1.95, z - .33, x + .46, 2.3, z + .33, ORED); m.box(x - .47, 2.3, z - .34, x + .47, 2.38, z + .34, PAPER)
    for s in (-1, 1):
        def slab(a, b, c, d, col, deep): za, zb = sorted((z + s * .27, z + s * (.27 + deep))); m.box(x + a, b, za, x + c, d, zb, col)
        slab(-.28, 1.45, .28, 1.86, DARK, .02); slab(-.2, 1.62, .2, 1.78, '#9fd0c0', .03)
        slab(-.3, .55, .3, 1.3, NAVY, .02); slab(-.22, 1.0, .22, 1.2, ORED, .05)
        for k, c in enumerate((OCHRE, '#40645a', '#b23a2c')): slab(-.24 + k * .18, .66, -.12 + k * .18, .9, c, .07)
    for s in (-1, 1):
        P = [(x + s * .46, 1.75, z), (x + s * .66, 1.45, z), (x + s * .7, .75, z), (x + s * .6, .45, z), (x + s * .54, .85, z + .12), (x + s * .48, 1.15, z + .22)]
        for a, b in zip(P, P[1:]): m.rod(a, b, .028, BLACK, k=5, caps=False)
        m.box(x + s * .48 - .07, 1.08, z + .14, x + s * .48 + .07, 1.28, z + .3, DARK)

BLACK = '#26282a'
def arrow(m, x, z):                                 # painted on the ground, pointing to -z
    m.box(x - .12, .02, z - .2, x + .12, .03, z + 1.0, PAINT); m.tri((x - .4, .031, z - .2), (x, .031, z - 1.0), (x + .4, .031, z - .2), PAINT, [(0, 1, 0)] * 3)

def gas_station():
    m = Mesh()
    CONC, COL = '#aeaba0', '#a9adac'
    m.box(-9, -1, -7, 9, .02, 7, CONC)
    for x in (-6, -3, 0, 3, 6): m.box(x - .01, .02, -7, x + .01, .022, 7, STONE)
    for z in (-3.5, 0, 3.5): m.box(-9, .02, z - .01, 9, .022, z + .01, STONE)
    for x in (-4.9, -2.3, .1, 2.7): m.box(x - .05, .022, -2.4, x + .05, .026, 5.4, OCHRE)
    m.box(-4.9, .022, 5.4, 2.7, .026, 5.5, OCHRE)
    for x, z in ((-7.0, 3.2), (-1.1, 5.9), (3.6, 1.2), (7.2, -.5), (-7.4, 5.8)):
        m.rod((x, .02, z), (x, .035, z), .36, GREY2, k=12); m.rod((x, .035, z), (x, .04, z), .24, DARK, k=12)
    # canopy: grey soffit, deep orange-red fascia between two cream lips
    x0, x1, z0, z1, y = -6.6, 4.4, -2.4, 4.8, 5.0
    m.box(x0 + .1, y, z0 + .1, x1 - .1, y + .14, z1 - .1, GREY)
    m.box(x0 - .02, y + .14, z0 - .02, x1 + .02, y + .34, z1 + .02, NAVY); m.box(x0 + .03, y + .34, z0 + .03, x1 - .03, y + .95, z1 - .03, ORED); m.box(x0, y + .95, z0, x1, y + 1.1, z1, PAPER)
    m.box(x0 + .25, y + 1.1, z0 + .25, x1 - .25, y + 1.12, z1 - .25, ROOF)
    for k in range(1, 8): x = x0 + k * (x1 - x0) / 8; m.box(x - .012, y + .3, z1 - .03, x + .012, y + .95, z1 - .018, '#a9401f')
    for x in (-4.6, -1.1, 2.4):
        for zz in (-.4, 2.8):
            m.box(x - .45, y - .06, zz - .25, x + .45, y, zz + .25, GREY2); m.box(x - .38, y - .075, zz - .18, x + .38, y - .06, zz + .18, '#fff6d8')
    # two pump islands: a grey column, two dispensers, hoops and yellow posts at the ends
    for x in (-3.6, 1.4):
        m.box(x - .8, -1, -1.3, x + .8, .2, 3.9, STONE); m.box(x - .82, .14, -1.32, x + .82, .2, 3.92, OCHRE)
        for zz in (.4, 2.0):
            m.rod((x, .2, zz), (x, y, zz), .19, COL, k=10); m.box(x - .24, .2, zz - .24, x + .24, .7, zz + .24, NAVY)
        m.box(x - .35, 2.55, 2.19, x + .35, 3.05, 2.27, ORED)
        pump(m, x, -.45); pump(m, x, 3.0)
        for zz in (-1.6, 4.25):
            for dx in (-.55, .55): m.rod((x + dx, .02, zz), (x + dx, .95, zz), .07, OCHRE, k=8)
            m.rod((x - .55, .95, zz), (x + .55, .95, zz), .07, OCHRE, k=8)
        m.box(x + .5, .2, 1.0, x + .75, 1.0, 1.4, DARK)
    # shop and office at the back left, flat roof with units
    ax, bx, bz, fz = -8.2, -.6, -6.6, -3.5
    m.box(ax, -1, bz, bx, 3.0, fz, '#cdc3ac'); m.box(ax - .03, -1, bz - .03, bx + .03, .5, fz + .03, STONE)
    m.box(ax - .1, 3.0, bz - .1, bx + .1, 3.3, fz + .1, GREY); m.box(ax + .15, 3.3, bz + .15, bx - .15, 3.32, fz - .15, ROOF)
    for a, b, lo in ((-7.8, -6.0, 1.0), (-5.5, -4.3, .1), (-3.9, -2.1, 1.0), (-1.7, -.9, .1)):
        m.box(a, lo, fz, b, 2.3, fz + .04, GLASS if lo > .5 or a < -4 else GREY2); glazing(m, a, b, lo, 2.3, fz + .08, .6 if a < -2 else .8, NAVY, .08)
    m.box(ax + .2, 2.45, fz, bx - .2, 2.6, fz + .55, ORED)
    m.box(ax - .14, 2.75, bz - .14, bx + .14, 3.12, fz + .14, ORED)
    for zz in (-6.0, -4.7): m.box(ax - .05, 1.0, zz, ax, 2.2, zz + .9, GLASS); m.box(ax - .09, .94, zz - .06, ax, 1.0, zz + .96, GREY)
    ac(m, -6.6, 3.32, -5.2, 1.3, .8, .65); ac(m, -4.7, 3.32, -5.6, 1.0, .7, .55); ac(m, -2.0, 3.32, -4.8)
    for zz in (-6.2, -6.0): m.rod((-7.8, 3.45, zz), (-1.0, 3.45, zz), .04, GREY2, k=5)
    # air stand and bins beside the office
    for x, c in ((.3, NAVY), (1.1, GREY2)): m.box(x - .28, .02, -4.2, x + .28, 1.05, -3.65, c); m.box(x - .3, 1.05, -4.22, x + .3, 1.15, -3.63, DARK)
    m.box(-7.3, .02, -.6, -6.8, 1.1, -.1, GREY); m.rod((-7.05, 1.1, -.35), (-7.05, 1.45, -.35), .2, GREY2, k=8)
    # tall price sign by the road: two dark posts, drop mark on a cream head, coloured rows, no lettering
    m.box(5.5, -1, 4.2, 8.1, .35, 5.4, STONE)
    for x in (5.9, 7.7): m.box(x - .15, .35, 4.6, x + .15, 8.3, 5.0, NAVY)
    m.box(5.8, 1.5, 4.55, 7.8, 6.1, 5.05, NAVY); m.box(5.7, 6.2, 4.5, 7.9, 8.4, 5.1, ORED); m.box(5.75, 8.4, 4.52, 7.85, 8.52, 5.08, PAPER)
    for zz, back in ((5.11, False), (4.49, True)):
        def q(a, b, c, d, col, lift=0.): l = -lift if back else lift; facade(m, [(a, b, zz + l), (c, b, zz + l), (c, d, zz + l), (a, d, zz + l)], col, back)
        q(5.85, 6.35, 7.75, 8.25, PAPER, .002)
        def ring(r, cy, top, col, lift):
            l = -lift if back else lift
            facade(m, [(6.8 + r * math.cos(t), cy + r * math.sin(t), zz + l) for t in (math.radians(a) for a in range(150, 391, 24))] + [(6.8, top, zz + l)], col, back)
        ring(.55, 7.05, 8.1, ORED, .008); ring(.28, 6.98, 7.6, PAPER, .012); ring(.15, 6.95, 7.3, ORED, .016)
        zz2 = 5.06 if not back else 4.54; zz = zz2
        for i, c in enumerate(('#b23a2c', OCHRE, '#4f8a55', '#b23a2c', '#4f8a55', '#d8d4c4')):
            yy = 5.3 - i * .72
            q(5.95, yy, 7.65, yy + .58, DARK, .002); q(6.05, yy + .1, 6.7, yy + .48, c, .006); q(6.85, yy + .1, 7.55, yy + .48, c, .006)
    for x, z in ((5.2, 5.8), (8.4, 5.8), (5.2, 3.8), (8.4, 3.8), (-8.5, 6.4), (-7.2, 6.4)): m.rod((x, .02, z), (x, .85, z), .09, OCHRE, k=8); m.rod((x, .55, z), (x, .68, z), .095, BLACK, k=8, caps=False)
    return m

SHOPS = [(supermarket, 'supermarket', '超市', {}), (hypermarket, 'hypermarket', '大賣場', {}), (gas_station, 'gas_station', '加油站', {})]

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    cat = ix['categories'].setdefault('shops', {'zh': '店面建築', 'items': {}})
    for f, name, zh, sockets in SHOPS:
        item = {'zh': zh, **f().save('shops', name)}
        cat['items'][name] = item; print(name, item['tris'], item['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
