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
        for y in (.56, .92): m.beam((x - .32, y, z + u), (x + .36, y + (0 if y > .6 else .08), z + u), .025, STEEL)
        for a in (-.32, -.08, .16, .36): m.beam((x + a, .56 + .08 * (a + .32) / .68, z + u), (x + a, .92, z + u), .018, STEEL)
        m.beam((x - .32, .92, z + u), (x - .42, 1.04, z + u), .03, STEEL); m.beam((x - .28, .6, z + u), (x - .2, .25, z + u), .03, STEEL); m.beam((x - .2, .27, z + u), (x + .28, .27, z + u), .03, STEEL)
        for a in (-.18, .26): m.rod((x + a, .18, z + u - .03), (x + a, .18, z + u + .03), .06, DARK, k=6)
    m.beam((x - .42, 1.04, z - .26), (x - .42, 1.04, z + .26), .05, '#c9483a')

def crate(m, x, y, z, fruit, n=5):
    """open wooden crate heaped with fruit"""
    m.box(x - .42, y, z - .3, x + .42, y + .16, z + .3, WOOD)
    for i in range(n):
        for j in range(3): m.ball((x - .32 + i * .64 / (n - 1), y + .19 + .03 * (j == 1), z - .18 + j * .18), .12, fruit, 4, 2)

def shelves(m, x0, x1, z, h=1.7, seed=0):
    """a gondola of goods"""
    m.box(x0, .1, z - .26, x1, h, z - .2, '#c3c8ca')
    C = ('#c9483a', '#e2a32b', '#40645a', PAPER, '#7a9a44', '#5b7f8a', '#b98552')
    for r, y in enumerate((.3, .75, 1.2)):
        m.box(x0, y, z - .2, x1, y + .04, z + .12, STEEL)
        n = int((x1 - x0) / .6)
        for k in range(n): x = x0 + .03 + k * (x1 - x0) / n; m.box(x, y + .04, z - .14, x + (x1 - x0) / n - .06, y + .24 + .1 * ((k + r) % 3 == 0), z + .06, C[(k * 3 + r + seed) % len(C)])

def supermarket():
    m = Mesh(); W, F, B, H = 6.2, 2.0, -4.6, 3.7
    G = .9                                          # the glass front sits back, leaving a porch
    m.box(-W - .5, -1, B - .3, W + .5, .1, 4.4, CEMENT)
    for i in range(14):
        for j in range(3): x = -6.6 + i * .943; z = F + .12 + j * .76; m.box(x, .1, z, x + .9, .115, z + .72, FLOOR)
    # shell: back and sides, base course, open front between two end piers
    m.box(-W, .1, B, W, H, B + .2, CREAM); m.box(-W + .2, .1, B + .2, W - .2, H - .1, B + .22, WHITE)
    for s in (-1, 1):
        m.box(min(s * W, s * (W - .2)), .1, B, max(s * W, s * (W - .2)), H, F, CREAM)
        m.box(min(s * (W + .05), s * (W - .55)), .1, F - .4, max(s * (W + .05), s * (W - .55)), H, F + .15, CREAM)
        m.box(min(s * (W + .09), s * (W - .59)), -1, F - .44, max(s * (W + .09), s * (W - .59)), .75, F + .19, TILE)
        m.box(min(s * (W + .03), s * W), -1, B, max(s * (W + .03), s * W), .75, F - .44, TILE)
    m.box(-W - .03, -1, B - .03, W + .03, .75, B, TILE)
    # flat roof, parapet with a coping, rooftop plant
    m.box(-W - .05, H, B - .05, W + .05, H + .25, F + .2, CREAM); m.box(-W + .15, H + .25, B + .15, W - .15, H + .27, F - .05, CEMENT)
    for x0, x1, z0, z1 in ((-W - .05, W + .05, B - .05, B + .15), (-W - .05, -W + .15, B + .15, F + .2), (W - .15, W + .05, B + .15, F + .2), (-W + .15, W - .15, F, F + .2)):
        m.box(x0, H + .25, z0, x1, H + 1.0, z1, CREAM); m.box(x0 - .05, H + 1.0, z0 - .05, x1 + .05, H + 1.1, z1 + .05, STONE)
    for x, z in ((2.6, -2.8), (4.3, -2.8)):
        m.box(x - .65, H + .27, z - .45, x + .65, H + .95, z + .45, STEEL); m.rod((x, H + .95, z), (x, H + .98, z), .34, DARK, k=12)
    m.rod((-4.0, H + .27, -3.0), (-4.0, H + 1.5, -3.0), .7, STEEL, k=14)
    # sign board: green with a cream middle panel; cart, basket, fruit and greens
    z = F + .42; m.box(-W - .15, 3.2, F + .1, W + .15, 4.45, z, '#2f6b4f')
    for y in (3.12, 4.45): m.box(-W - .2, y, F + .08, W + .2, y + .08, z + .05, DWOOD)
    facade(m, [(x, y, z + .006) for x, y in ((-3.9, 3.3), (3.9, 3.3), (4.4, 3.82), (3.9, 4.35), (-3.9, 4.35), (-4.4, 3.82))], PAPER)
    for s in (-1, 1):
        for k, c in enumerate(('#e2a32b', '#c9483a')): x = s * (4.75 + k * .55); facade(m, [(x + s * a, y, z + .006) for a, y in (((0, 3.28), (.28, 3.28), (.68, 3.82), (.28, 4.38), (0, 4.38), (.4, 3.82)))], c, s < 0)
    cart(m, -2.8, 3.42, z + .012, .95, '#c9483a')
    for x in (-1.2,):                                                                    # basket
        poly(m, [(x - .34, 3.45), (x + .34, 3.45), (x + .46, 3.85), (x - .46, 3.85)], z + .012, DWOOD)
        for dx in (-.2, 0, .2): rect(m, x + dx - .03, 3.52, x + dx + .03, 3.78, z + .016, '#c9a44c')
        for a, b in (((-.34, 3.85), (-.08, 4.2)), ((.34, 3.85), (.08, 4.2)), ((-.1, 4.19), (.1, 4.19))): m.beam((x + a[0], a[1], z + .016), (x + b[0], b[1], z + .016), .055, DWOOD, .006, up=(0, 0, 1))
    for x, y, c in ((.1, 3.68, '#c9483a'), (.62, 3.62, '#e2832b')): oval(m, x, y, .27, .25, z + .014, c); oval(m, x + .08, y + .29, .1, .05, z + .016, LEAF, 8, .6)
    poly(m, [(1.35, 3.4), (1.75, 3.98), (1.52, 4.1)], z + .014, '#e2832b')              # carrot
    for a in (.3, .9, 1.5): oval(m, 1.66 + .16 * math.cos(a), 4.07 + .16 * math.sin(a), .16, .055, z + .018, LEAF, 8, a)
    for x, y, r in ((2.6, 3.78, .3), (2.35, 3.64, .23), (2.87, 3.65, .23)): oval(m, x, y, r, r, z + .013 + r * .01, '#5f9140')
    rect(m, 2.52, 3.36, 2.7, 3.6, z + .02, '#cfe0a8')
    # shopfront: low sill, full-width frames, double sliding door in the middle, transom above
    for x0, x1 in ((-5.65, -1.35), (1.35, 5.65)):
        m.box(x0, .1, G - .2, x1, .5, F, TILE); m.box(x0, .5, G - .22, x1, .56, G + .04, STONE)
        glazing(m, x0, x1, .56, 2.62, G - .1, 1.4)
    glazing(m, -1.35, 1.35, .1, 2.62, G - .1, 1.35, '#8c9498', .1)
    glazing(m, -.62, .62, .1, 2.3, G - .02, .62, STEEL, .06)
    for x in (-.14, .14): m.box(x - .025, .9, G + .03, x + .025, 1.35, G + .06, DARK)
    glazing(m, -5.65, 5.65, 2.62, 3.12, G - .1, 1.4)
    m.box(-1.3, .1, G, 1.3, .13, G + .7, DARK)
    for s in (-1, 1): m.box(min(s * W, s * (W - .2)), 2.62, G - .15, max(s * W, s * (W - .2)), H, G, CREAM)
    m.box(-W + .2, 3.12, G - .15, W - .2, H, G - .05, CREAM)
    # inside: gondolas, a checkout, coolers on the back wall
    for i, (x0, x1) in enumerate(((-5.4, -2.2), (-1.4, 1.6), (2.4, 5.4))): shelves(m, x0, x1, -2.4, 2.1, seed=i)
    shelves(m, 2.0, 5.4, -.9, seed=5); shelves(m, -5.4, -2.6, -.9, seed=2)
    m.box(-1.9, .1, -.9, -.9, .95, -.2, DWOOD); m.box(-1.95, .95, -.95, -.85, 1.02, -.15, STONE); m.box(-1.6, 1.02, -.7, -1.25, 1.3, -.45, DARK)
    for x in (-3.8, 0, 3.8): m.box(x - .6, 3.54, -.8, x + .6, 3.6, -.6, '#fff6d8')
    # right side wall: a window and a notice frame; back door
    m.box(W, 1.2, -3.2, W + .03, 2.5, -1.4, GLASS)
    for y in (1.14, 1.82, 2.5): m.box(W, y, -3.26, W + .08, y + .06, -1.34, FRAME)
    for zz in (-3.2, -2.3, -1.4): m.box(W, 1.2, zz - .04, W + .08, 2.5, zz + .04, FRAME)
    m.box(W, 1.2, -.6, W + .05, 2.4, .4, DWOOD); m.box(W + .05, 1.28, -.52, W + .06, 2.32, .32, PAPER)
    m.box(-4.6, .1, B - .06, -3.6, 2.2, B, STEEL)
    # trolley row on the left, produce stand on the right
    for k in range(5): trolley(m, -5.0 + k * .42, 2.1)
    for k, c in enumerate(('#e2832b', '#c9483a', '#8fb545', '#f0c53a')):
        x = 2.55 + k * .92
        crate(m, x, .66, 1.85, c, 4); crate(m, x, .34, 2.45, ('#8fb545', '#f0c53a', '#c9483a', '#e2832b')[k], 4)
    for x in (2.1, 3.92, 5.76):
        m.box(x - .04, .1, 1.55, x + .04, .66, 1.63, DWOOD); m.box(x - .04, .1, 2.68, x + .04, .34, 2.76, DWOOD)
    m.box(2.1, .58, 1.55, 5.76, .66, 2.1, DWOOD); m.box(2.1, .26, 2.15, 5.76, .34, 2.76, DWOOD)
    return m

def car_line(m, x, z0, z1): m.box(x - .06, .02, z0, x + .06, .03, z1, PAINT)

def shutter(m, x, z, w=2.6, h=3.0):
    m.box(x - w / 2 - .12, .1, z - .05, x + w / 2 + .12, h + .15, z + .04, FRAME)
    for k in range(int(h / .25)): y = .1 + k * .25; m.box(x - w / 2, y, z, x + w / 2, y + .23, z + .07, STEEL)

def roof_unit(m, x, y, z):
    m.box(x - 1, y, z - .7, x + 1, y + .9, z + .7, STEEL); m.box(x - 1.05, y + .9, z - .75, x + 1.05, y + .98, z + .75, RIB)
    for dx in (-.48, .48): m.rod((x + dx, y + .98, z), (x + dx, y + 1.02, z), .36, DARK, k=10)

def hypermarket():
    m = Mesh(); W, F, B, H = 14., 1., -13., 8.
    # parking lot with bays and a pavement along the front of the building
    m.box(-W - 1.5, -1, B - .5, W + 1.5, .02, 13., ASPHALT)
    m.box(-W - .4, .02, F, W + .4, .14, F + 2.6, FLOOR)
    for i in range(13):
        x = -15.0 + i * 2.5
        if not -2.6 < x < 2.6: car_line(m, x, 7.4, 12.2)
    m.box(-15.0, .02, 12.14, 15.0, .03, 12.26, PAINT)
    # the box: tiled ground floor, ribbed metal above, coloured bands kept thin
    m.box(-W, -1, B, W, 3.6, F, BRICK); m.box(-W + .02, 3.6, B + .02, W - .02, H, F - .02, METAL)
    for y in (.9, 1.8, 2.7): m.box(-W - .012, y, B - .012, W + .012, y + .03, F + .012, GROUT)
    for y, h, c in ((3.6, .25, STONE), (4.7, .3, '#2f6b4f'), (7.1, .12, RIB)): m.box(-W - .06, y, B - .06, W + .06, y + h, F + .06, c)
    for i in range(29):
        x = -W + i * 1.0
        for z in (F, B): m.box(x - .03, 5.0, z - .04, x + .03, 7.1, z + .04, RIB)
    for i in range(15):
        z = B + i * 1.0
        for x in (-W, W): m.box(x - .04, 5.0, z - .03, x + .04, 7.1, z + .03, RIB)
    m.box(-W + .3, H, B + .3, W - .3, H + .02, F - .3, CEMENT)
    for x0, x1, z0, z1 in ((-W, W, B, B + .3), (-W, -W + .3, B + .3, F), (W - .3, W, B + .3, F), (-W, W, F - .3, F)):
        m.box(x0, H, z0, x1, H + .6, z1, METAL); m.box(x0 - .08, H + .6, z0 - .08, x1 + .08, H + .72, z1 + .08, STONE)
    for x, z in ((-9, -9), (-5, -9), (7, -8), (10, -3)): roof_unit(m, x, H + .02, z)
    for x, z in ((-11, -3), (2, -10), (4, -4)): m.rod((x, H, z), (x, H + .8, z), .3, STEEL, k=8); m.rod((x, H + .8, z), (x, H + .95, z), .5, RIB, k=8)
    # entrance block, proud of the front and taller, with the big sign
    m.box(-6.2, .1, F, 6.2, 10.2, F + .8, BRICK); m.box(-6.35, 10.2, F - .6, 6.35, 10.45, F + .95, STONE)
    for s in (-1, 1): m.box(min(s * 6.2, s * 5.3), -1, F + .8, max(s * 6.2, s * 5.3), 10.2, F + 1.05, '#8d5f4c')
    z = F + .86; m.box(-5.0, 6.3, F + .8, 5.0, 9.8, z, PAPER); z += .006
    rect(m, -4.8, 6.5, 4.8, 9.6, z, '#c2572f')
    for s in (-1, 1):
        for x, y in ((4.5, 9.3), (4.5, 6.8)): facade(m, [(s * x - .22, y, z + .004), (s * x, y - .22, z + .004), (s * x + .22, y, z + .004), (s * x, y + .22, z + .004)], '#e2a32b')
    cart(m, -2.2, 7.05, z + .008, 2.6, PAPER)
    x = 2.2                                                                              # house
    facade(m, [(x - 1.5, 8.2, z + .008), (x + 1.5, 8.2, z + .008), (x, 9.35, z + .008)], PAPER)
    rect(m, x - 1.1, 7.0, x + 1.1, 8.2, z + .008, PAPER); rect(m, x - .3, 7.0, x + .3, 7.85, z + .012, '#c2572f')
    for s in (-1, 1): rect(m, x + s * .72 - .22, 7.45, x + s * .72 + .22, 7.9, z + .012, '#c2572f')
    # glass curtain wall, automatic doors and a flat canopy
    z = F + .8; m.box(-3.6, .1, z, 3.6, 5.5, z + .04, GLASS); glazing(m, -3.6, 3.6, 3.5, 5.5, z + .09, 1.2, METAL, .1, 4.5)
    glazing(m, -3.6, 3.6, .1, 3.0, z + .09, 1.2, METAL, .1)
    for x in (-1.8, -.6, .6, 1.8): m.box(x - .03, 1.0, z + .1, x + .03, 1.6, z + .15, DARK)
    m.box(-4.6, 3.1, F + .8, 4.6, 3.4, F + 3.0, STONE); m.box(-4.62, 3.17, F + 2.98, 4.62, 3.33, F + 3.03, '#2f6b4f')
    for x in (-4.35, 4.35): m.rod((x, .14, F + 2.75), (x, 3.1, F + 2.75), .11, FRAME, k=8)
    # windows upstairs each side, loading shutters, back doors
    for s in (-1, 1):
        for k in range(3): x = s * (7.5 + k * 2.2); m.box(x - .7, 5.6, F, x + .7, 6.7, F + .06, GLASS); glazing(m, x - .72, x + .72, 5.58, 6.72, F + .09, .72)
        shutter(m, s * 11.6, F + .02)
    for k in range(3): m.box(W, 1.0, -10 + k * 3.2, W + .06, 2.4, -8.2 + k * 3.2, GLASS)
    shutter(m, -9.0, B - .09)
    m.box(5, .02, B - .08, 6.2, 2.3, B, STEEL)
    # trolley shelter in the lot, with trolleys; two lamp posts
    for x in (4.4, 8.2):
        for z in (5.2, 6.8): m.rod((x, .02, z), (x, 2.3, z), .06, FRAME, k=6)
    m.box(4.2, 2.3, 4.95, 8.4, 2.45, 7.05, RIB); m.box(4.2, 2.45, 4.95, 8.4, 2.5, 7.05, '#2f6b4f')
    for z in (5.25, 6.75): m.beam((4.4, .95, z), (8.2, .95, z), .06, STEEL)
    for k in range(7): trolley(m, 4.95 + k * .42, 6.0)
    for s in (-1, 1):
        x = s * 15.0; m.rod((x, -1, 6.6), (x, 6.0, 6.6), .09, FRAME, .06, 8); m.beam((x, 6.0, 6.6), (x - s * .9, 6.1, 6.6), .09, FRAME); m.box(x - s * .9 - .3, 5.95, 6.42, x - s * .9 + .3, 6.12, 6.78, '#fff6d8')
    return m

def pump(m, x, z):
    m.box(x - .42, .2, z - .3, x + .42, 1.75, z + .3, WHITE); m.box(x - .46, 1.75, z - .34, x + .46, 1.98, z + .34, '#c2572f')
    m.box(x - .44, .2, z - .32, x + .44, .5, z + .32, DARK)
    for s in (-1, 1):
        f = z + s * .3
        m.box(x - .3, 1.2, min(f, f + s * .02), x + .3, 1.62, max(f, f + s * .02), DARK); m.box(x - .2, 1.35, min(f, f + s * .03), x + .2, 1.52, max(f, f + s * .03), '#9fd0c0')
        for k, c in enumerate(('#e2a32b', '#40645a', '#b23a2c')):
            u = x - .24 + k * .24
            m.box(u - .07, .78, min(f, f + s * .08), u + .07, 1.02, max(f, f + s * .08), c)
    for s in (-1, 1):                               # hose looping from the side down to the island and back up
        P = [(x + s * .42, 1.6, z), (x + s * .62, 1.3, z), (x + s * .66, .7, z), (x + s * .55, .45, z), (x + s * .5, .8, z + .12), (x + s * .46, 1.05, z + .2)]
        for a, b in zip(P, P[1:]): m.rod(a, b, .028, BLACK, k=5, caps=False)
        m.box(x + s * .42 - .07, .98, z + .14, x + s * .42 + .07, 1.16, z + .28, DARK)

BLACK = '#26282a'
def arrow(m, x, z):                                 # painted on the ground, pointing to -z
    m.box(x - .12, .02, z - .2, x + .12, .03, z + 1.0, PAINT); m.tri((x - .4, .031, z - .2), (x, .031, z - 1.0), (x + .4, .031, z - .2), PAINT, [(0, 1, 0)] * 3)

def gas_station():
    m = Mesh()
    m.box(-9, -1, -7, 9, .02, 7, CEMENT)
    for x in (-6, -3, 0, 3, 6): m.box(x - .012, .02, -7, x + .012, .022, 7, STONE)
    for z in (-3.5, 0, 3.5): m.box(-9, .02, z - .012, 9, .022, z + .012, STONE)
    # canopy: white deck on four posts, one thin orange line in a dark fascia
    x0, x1, z0, z1, y = -6.6, 4.4, -2.8, 4.6, 5.0
    m.box(x0 + .1, y, z0 + .1, x1 - .1, y + .12, z1 - .1, WHITE); m.box(x0, y + .12, z0, x1, y + .95, z1, METAL)
    for a, b, c in ((.3, .48, '#c2572f'), (.48, .7, '#4a4d4c')): m.box(x0 - .03, y + a, z0 - .03, x1 + .03, y + b, z1 + .03, c)
    m.box(x0 + .25, y + .95, z0 + .25, x1 - .25, y + .97, z1 - .25, RIB)
    for zz in (-1.0, .9, 2.8): m.box(x0 + .25, y + .97, zz - .04, x1 - .25, y + 1.02, zz + .04, STEEL)
    for x in (-4.0, -1.1, 1.8):
        for zz in (-.9, 2.7): m.box(x - .45, y - .05, zz - .25, x + .45, y, zz + .25, '#fff6d8')
    for x in (-4.6, 2.4):                                                               # badge on the canopy edge
        zz = z1 + .06; facade(m, [(x + a, b, zz) for a, b in ((-.6, y - .05), (.6, y - .05), (.6, y + 1.1), (-.6, y + 1.1))], PAPER)
        facade(m, [(x + .3 * math.cos(t), y + .4 + .3 * math.sin(t), zz + .006) for t in (math.radians(a) for a in range(150, 391, 30))] + [(x, y + .97, zz + .006)], '#c2572f')
    for s in (-1, 1):
        m.box(min(s * 8.6, s * 9), .02, 2.6, max(s * 8.6, s * 9), .16, 7, '#e2a32b'); m.box(min(s * 6.8, s * 9), .02, 6.6, max(s * 6.8, s * 9), .16, 7, '#e2a32b')
    # pump islands, two pumps each side of a post, bollards at the ends
    for x in (-3.7, 1.5):
        m.box(x - .75, -1, -1.6, x + .75, .2, 3.4, STONE)
        for zz in (-.9, 2.7): m.rod((x, .2, zz - .65 * (1 if zz < 0 else -1)), (x, y, zz - .65 * (1 if zz < 0 else -1)), .2, WHITE, k=10)
        pump(m, x, -.35); pump(m, x, 2.15)
        for zz in (-1.9, 3.7):
            for dx in (-.45, .45): m.rod((x + dx, .02, zz), (x + dx, .9, zz), .08, '#e2a32b', k=8); m.rod((x + dx, .55, zz), (x + dx, .72, zz), .085, BLACK, k=8, caps=False)
    for x in (-6.0, -1.1, 3.8): arrow(m, x, 4.8)
    # shop and office at the back right
    ax, bx, bz, fz = 1.6, 8.2, -6.6, -3.4
    m.box(ax, -1, bz, bx, 3.1, fz, BEIGE); m.box(ax - .03, -1, bz - .03, bx + .03, .7, fz + .03, TILE)
    m.box(ax - .08, 3.1, bz - .08, bx + .08, 3.35, fz + .08, STONE); m.box(ax + .15, 3.35, bz + .15, bx - .15, 3.6, fz - .15, BEIGE); m.box(ax + .1, 3.6, bz + .1, bx - .1, 3.68, fz - .1, STONE)
    m.box(ax - .05, 2.55, fz, bx + .05, 3.0, fz + .14, '#c2572f')
    for a, b, lo in ((2.0, 4.4, .8), (4.8, 6.0, .1), (6.4, 7.9, .8)):
        m.box(a, lo, fz, b, 2.3, fz + .04, GLASS); glazing(m, a, b, lo, 2.3, fz + .08, .75 if lo > .5 else .6, WHITE, .09)
    for x in (5.32, 5.48): m.box(x - .02, 1.0, fz + .1, x + .02, 1.4, fz + .14, DARK)
    for zz in (-5.9, -4.6): m.box(bx, 1.0, zz, bx + .05, 2.2, zz + .9, GLASS); m.box(bx, .94, zz - .06, bx + .09, 1.0, zz + .96, WHITE); m.box(bx, 1.58, zz, bx + .08, 1.64, zz + .9, WHITE)
    m.box(6.0, 3.68, -6.0, 7.3, 4.2, -5.1, STEEL); m.rod((3.0, 3.68, -5.4), (3.0, 4.5, -5.4), .45, STEEL, k=12)
    # price tower by the road: drop mark, three price rows of blocks, no lettering
    m.box(5.6, -1, 4.2, 8.0, .4, 5.4, STONE)
    m.box(5.85, .4, 4.5, 7.75, 6.2, 5.1, METAL); m.box(5.8, 6.2, 4.45, 7.8, 6.4, 5.15, '#4a4d4c')
    for face, back in ((5.11, False), (4.49, True)):
        zz = face
        def q(a, b, c, d, col, lift=0.): facade(m, [(a, b, zz + (-lift if back else lift)), (c, b, zz + (-lift if back else lift)), (c, d, zz + (-lift if back else lift)), (a, d, zz + (-lift if back else lift))], col, back)
        drop = [(6.8 + .42 * math.cos(t), 5.25 + .42 * math.sin(t), zz) for t in (math.radians(a) for a in range(150, 391, 30))] + [(6.8, 6.05, zz)]
        facade(m, drop, '#c2572f', back)
        for i, c in enumerate(('#40645a', '#e2a32b', '#b23a2c')):
            yy = 3.7 - i * 1.15
            q(5.98, yy, 7.62, yy + .9, DARK); q(6.08, yy + .25, 6.45, yy + .65, c, .004)
            for k in range(3): u = 6.62 + k * .32; q(u, yy + .2, u + .23, yy + .7, '#f4d97a', .004); q(u + .07, yy + .3, u + .16, yy + .4, DARK, .008); q(u + .07, yy + .5, u + .16, yy + .6, DARK, .008)
    return m

SHOPS = [(supermarket, 'supermarket', '超市', {}), (hypermarket, 'hypermarket', '大賣場', {}), (gas_station, 'gas_station', '加油站', {})]

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    cat = ix['categories'].setdefault('shops', {'zh': '店面建築', 'items': {}})
    for f, name, zh, sockets in SHOPS:
        item = {'zh': zh, **f().save('shops', name)}
        cat['items'][name] = item; print(name, item['tris'], item['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
