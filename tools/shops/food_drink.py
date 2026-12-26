"""Small one-storey street shops that stand alone: styles/taiwan/lowpoly/shops/ (drink stand, breakfast shop, coffee shop).
  python3 tools/shops/food_drink.py        needs numpy
One mesh, vertex colours, no texture, no lettering or marks. Metres, origin at the middle of the plot, ground at y = 0, front +z.
The plinth and walls reach y = -1 so a sloping street shows no gap. Loose things (stools, tables, scooter) are not in the file: index.json "sockets" says where they go."""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'street'))
from build import Mesh, OUT

WHITE, CREAM, BEIGE, TILE, GROUT, STONE, CEMENT, FLOOR = '#e8e5dc', '#e4d9c0', '#cdb99a', '#b7785a', '#d9d2c4', '#a49c8f', '#9d9c97', '#b8b3a8'
STEEL, DARK, FRAME, WOOD, DWOOD, INSIDE, PAPER, LEAF = '#aab0b3', '#33373a', '#4a4d4c', '#a9784b', '#70482f', '#d8cdb6', '#f4f1e8', '#4f7f3c'

def poly(m, pts, z, col):                       # convex, counterclockwise seen from the front
    for a, b in zip(pts[1:], pts[2:]): m.tri((*pts[0], z), (*a, z), (*b, z), col)
def oval(m, x, y, rx, ry, z, col, k=14, turn=0.):
    c, s = math.cos(turn), math.sin(turn)
    poly(m, [(x + rx * math.cos(t) * c - ry * math.sin(t) * s, y + rx * math.cos(t) * s + ry * math.sin(t) * c) for t in (2 * math.pi * i / k for i in range(k))], z, col)
def rect(m, x0, y0, x1, y1, z, col): poly(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, col)

def shell(m, wall, inner, base, front=1.5, back=-2.6, h=3.3):
    """plinth, floor paving, back and side walls, the two front piers, ceiling, parapet roof; the front stays open"""
    m.box(-3.6, -1, -2.8, 3.6, .1, 2.8, CEMENT)
    for i in range(8):                          # paving squares in front of the door line
        for j in range(2): m.box(-3.55 + i * .89, .1, front + .06 + j * .62, -3.55 + i * .89 + .85, .115, front + .06 + j * .62 + .58, FLOOR)
    m.box(-3.4, .1, back, 3.4, h, back + .2, wall)
    m.box(-3.2, .1, back + .2, 3.2, h - .1, back + .22, inner)
    for s in (-1, 1):
        m.box(min(s * 3.4, s * 3.2), .1, back, max(s * 3.4, s * 3.2), h, front, wall)
        m.box(min(s * 3.45, s * 2.95), .1, front - .3, max(s * 3.45, s * 2.95), h, front + .1, wall)     # pier
        m.box(min(s * 3.49, s * 2.91), -1, front - .34, max(s * 3.49, s * 2.91), .75, front + .14, base)  # its foot
        m.box(min(s * 3.43, s * 3.4), .1, back, max(s * 3.43, s * 3.4), .75, front - .34, base)
    m.box(-3.45, -1, back - .03, 3.45, .75, back, base)
    m.box(-3.45, h, back - .05, 3.45, h + .22, front + .1, wall)                       # roof slab
    m.box(-3.3, h + .22, back + .1, 3.3, h + .24, front - .05, CEMENT)
    for x0, x1, z0, z1 in ((-3.45, 3.45, back - .05, back + .15), (-3.45, -3.25, back + .15, front + .1), (3.25, 3.45, back + .15, front + .1)):
        m.box(x0, h + .22, z0, x1, h + .72, z1, wall); m.box(x0 - .04, h + .72, z0 - .04, x1 + .04, h + .8, z1 + .04, STONE)
    m.box(1.3, h + .24, -1.9, 2.3, h + .8, -1.1, STEEL); m.rod((1.8, h + .8, -1.5), (1.8, h + .83, -1.5), .28, DARK, k=12)   # AC unit
    m.rod((-2.2, h + .24, -1.6), (-2.2, h + 1.15, -1.6), .5, STEEL, k=12)             # water tank

def board(m, col, edge, y0=2.75, y1=3.85, z=1.82):
    """sign board across the front; icons go at z + .005"""
    m.box(-3.55, y0, 1.6, 3.55, y1, z, col)
    for y in (y0 - .07, y1): m.box(-3.6, y, 1.58, 3.6, y + .07, z + .05, edge)

def side_sign(m, col, icon):
    """round light box on an arm, off the left pier, read from both ways along the street"""
    m.box(-3.75, 2.33, 1.36, -3.45, 2.39, 1.44, FRAME)
    m.rod((-3.98, 2.36, 1.32), (-3.98, 2.36, 1.48), .34, col, k=16)
    for face, s in ((1.482, 1), (1.318, -1)):
        k = 14; ring = [(-3.98 + .25 * math.cos(2 * math.pi * i / k), 2.36 + .25 * math.sin(2 * math.pi * i / k), face) for i in range(k)]
        for a, b in zip(ring, ring[1:] + ring[:1]): m.tri((-3.98, 2.36, face), *((a, b) if s > 0 else (b, a)), PAPER)
        dot = [(-3.98 + .11 * math.cos(2 * math.pi * i / 8), 2.36 + .11 * math.sin(2 * math.pi * i / 8), face + s * .004) for i in range(8)]
        for a, b in zip(dot, dot[1:] + dot[:1]): m.tri((-3.98, 2.36, face + s * .004), *((a, b) if s > 0 else (b, a)), icon)

def cup(m, x, y, s, z, tea, pearls=True):
    """a tall takeaway cup with a straw"""
    poly(m, [(x - .2 * s, y), (x + .2 * s, y), (x + .28 * s, y + .6 * s), (x - .28 * s, y + .6 * s)], z, PAPER)
    poly(m, [(x - .17 * s, y + .05 * s), (x + .17 * s, y + .05 * s), (x + .23 * s, y + .46 * s), (x - .23 * s, y + .46 * s)], z + .003, tea)
    rect(m, x - .31 * s, y + .6 * s, x + .31 * s, y + .66 * s, z + .004, DWOOD)
    poly(m, [(x + .02 * s, y + .66 * s), (x + .09 * s, y + .66 * s), (x + .2 * s, y + .9 * s), (x + .13 * s, y + .9 * s)], z + .004, DWOOD)
    if pearls:
        for dx, dy in ((-.09, .11), (.02, .09), (.11, .13), (-.03, .18), (.08, .21)): oval(m, x + dx * s, y + dy * s, .045 * s, .045 * s, z + .006, '#2e2019', 8)

def menu(m, x0, y0, x1, y1, z):
    m.box(x0, y0, z - .05, x1, y1, z, DWOOD); rect(m, x0 + .06, y0 + .06, x1 - .06, y1 - .06, z + .004, PAPER)
    w = (x1 - x0 - .3) / 3
    for c in range(3):
        for r in range(4):
            x, y = x0 + .15 + c * w, y1 - .2 - r * (y1 - y0 - .3) / 4
            rect(m, x, y, x + w * .6, y + .045, z + .008, '#8a3b2e' if r == 0 else '#77726a')

def lamps(m, xs, z=.3):
    for x in xs: m.box(x - .45, 3.24, z - .08, x + .45, 3.3, z + .08, '#fff6d8')

def pot(m, x, z, r=.17, h=.34):
    m.rod((x, .1, z), (x, .1 + h, z), r * .75, '#a85b3c', r, 8)
    for i, (dx, dy, dz, k) in enumerate(((0, .2, 0, 1.15), (.09, .37, .03, .8), (-.08, .43, -.04, .7))): m.ball((x + dx, .1 + h + dy, z + dz), r * k, (LEAF, '#659647', '#3f6b32')[i], 7, 4, 1., .3, i)

def chair(m, x, z, turn):
    """round wooden café chair, its back away from the table"""
    c, s = math.cos(turn), math.sin(turn); P = lambda u, y, v: (x + u * c + v * s, y, z - u * s + v * c)
    for u in (-.14, .14):
        for v in (-.14, .14): m.rod(P(u, .11, v), P(u * .85, .52, v * .85), .018, FRAME, k=5)
    m.rod(P(0, .52, 0), P(0, .56, 0), .2, WOOD, k=10)
    for u in (-.13, .13): m.rod(P(u, .55, .14), P(u, .95, .18), .018, FRAME, k=5)
    m.beam(P(-.17, .9, .175), P(.17, .9, .175), .04, DWOOD, .13)

# ---- tiled street front: one-bay shop with a tall tiled parapet, after the realistic reference pictures (2026-12-26) ----
TAN, TGROUT, RAW, STAIN, SHUT, INOX, INOXD, BLACKM = '#b7ad98', '#7d7566', '#a5a196', '#99958a', '#8f9396', '#b9bfc2', '#80878b', '#26282a'

def quadz(m, a, b, c, d, col):                  # both faces
    m.quad(a, b, c, d, col); m.quad(b, a, d, c, col)

def tiles(m, x0, y0, x1, y1, z, w=.26, h=.14, seed=1):
    """grout grid and a few darker tiles on a face that looks to +z"""
    nx, ny = max(1, round((x1 - x0) / w)), max(1, round((y1 - y0) / h)); dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
    for k in range(nx * ny // 11):
        i, j = (seed * 7 + k * 13) % nx, (seed * 3 + k * 5) % ny
        rect(m, x0 + i * dx, y0 + j * dy, x0 + (i + 1) * dx, y0 + (j + 1) * dy, z + .002, ('#a2977f', '#c2b9a5', '#998f7c')[k % 3])
    for i in range(1, nx): rect(m, x0 + i * dx - .008, y0, x0 + i * dx + .008, y1, z + .004, TGROUT)
    for j in range(1, ny): rect(m, x0, y0 + j * dy - .008, x1, y0 + j * dy + .008, z + .005, TGROUT)

def sidetiles(m, x, z0, z1, y0, y1, s, h=.14, w=.26):
    """the same grout grid on a face that looks to s * x"""
    X = x + s * .004
    def q(a, b, c, d): m.quad(*((a, b, c, d) if s > 0 else (b, a, d, c)), TGROUT)
    for i in range(1, max(1, round((z1 - z0) / w))):
        z = z0 + i * (z1 - z0) / round((z1 - z0) / w); q((X, y0, z + .008), (X, y0, z - .008), (X, y1, z - .008), (X, y1, z + .008))
    for j in range(1, round((y1 - y0) / h)):
        y = y0 + j * (y1 - y0) / round((y1 - y0) / h); q((X, y - .008, z1), (X, y - .008, z0), (X, y + .008, z0), (X, y + .008, z1))

def paving(m):
    m.box(-3.6, -1, -2.8, 3.6, .1, 2.8, '#8f8d86')
    for i in range(8):
        for j in range(2): m.box(-3.55 + i * .89, .1, 1.56 + j * .62, -3.55 + i * .89 + .86, .115, 1.56 + j * .62 + .59, ('#aaa79e', '#a19e95', '#b1aea5')[(i + 2 * j) % 3])

def tilehouse(m, inner='#8d8a82', top=4.95, side_open=()):
    """side_open: ((side, z),) leaves that side wall open in front of z, under a beam"""
    paving(m)
    m.box(-3.45, -1, -2.65, 3.45, top - .35, -2.4, RAW); m.box(-3.2, .1, -2.4, 3.2, 2.85, -2.38, inner)
    for s in (-1, 1):
        a, b = sorted((s * 3.45, s * 3.2))
        zo = dict(side_open).get(s, 1.1)
        m.box(a, -1, -2.4, b, top - .35, zo, RAW)                        # side wall, bare render
        if zo < 1.1: m.box(a, 2.85, zo, b, top - .35, 1.1, RAW); m.box(a, -1, zo, b, .1, 1.1, RAW)
        x = s * 3.45
        for k, (z, y, w, h) in enumerate(((-2.0, .1, .5, 1.1), (-.7, 2.6, .7, 1.4), (.35, .1, .35, .7), (-1.5, 3.3, .3, 1.2))):   # damp stains
            X = x + s * .004; p = [(X, y, z + w), (X, y, z), (X, y + h, z + w * .25), (X, y + h * .7, z + w)]
            m.quad(*(p if s > 0 else p[::-1]), STAIN)
        a, b = sorted((s * 3.45, s * 2.85))
        m.box(a, -1, 1.1, b, 2.85, 1.6, TAN)                             # tiled pier
        tiles(m, a, .5, b, 2.85, 1.6, .2, .14, s + 2); sidetiles(m, x, 1.1, 1.6, .5, 2.85, s, .14, .25)
        sidetiles(m, s * 2.85, 1.1, 1.6, .5, 2.85, -s, .28, .25)
        m.box(a - .03, -1, 1.07, b + .03, .5, 1.63, '#8a857a')
    m.box(-3.45, 2.85, 1.1, 3.45, top, 1.6, TAN)                          # parapet front
    tiles(m, -3.45, 2.85, 3.45, top, 1.6, .27, .14, 4)
    for s in (-1, 1): sidetiles(m, s * 3.45, 1.1, 1.6, 2.85, top, s, .14, .25)
    m.box(-3.52, top, 1.04, 3.52, top + .12, 1.68, '#a9a498')
    for s in (-1, 1):
        a, b = sorted((s * 3.47, s * 3.2)); m.box(a, top - .35, -2.67, b, top - .25, 1.1, '#a9a498')
    m.box(-3.47, top - .35, -2.67, 3.47, top - .25, -2.4, '#a9a498')
    m.box(-3.2, 2.85, -2.4, 3.2, 3.0, 1.1, '#a7a398'); m.box(-3.2, top - .6, -2.4, 3.2, top - .55, 1.1, '#8b8981')   # ceiling, roof deck
    m.box(.7, top - .55, -1.9, 1.7, top - .1, -1.2, INOXD); m.rod((-2.0, top - .55, -1.6), (-2.0, top + .25, -1.6), .42, INOX, k=12)
    # meter boxes and pipes on the right pier, conduit on the left
    for y in (1.55, 2.0):
        m.box(3.02, y, 1.6, 3.3, y + .34, 1.72, '#7f8589'); m.rod((3.16, y + .19, 1.72), (3.16, y + .19, 1.75), .09, '#c5d2d6', k=10)
    m.rod((3.38, .2, 1.65), (3.38, 2.85, 1.65), .025, '#6d7175', k=5); m.rod((3.16, 1.55, 1.66), (3.16, .5, 1.66), .02, '#6d7175', k=5)
    m.rod((-3.36, .2, 1.65), (-3.36, 2.85, 1.65), .02, '#6d7175', k=5)

def shutter(m, x0, x1, y1=2.5, z=-2.36):
    m.box(x0 - .06, .1, z - .02, x1 + .06, y1 + .22, z, '#6e7275'); m.box(x0 - .04, y1, z, x1 + .04, y1 + .2, z + .12, SHUT)
    n = int((y1 - .1) / .13)
    for k in range(n): y = .1 + k * (y1 - .1) / n; m.box(x0, y, z, x1, y + .09, z + .03, SHUT)

def awning(m, cols, y_top=3.3, y_edge=2.78, z0=1.62, z1=2.55, half=3.4, n=15):
    for i in range(n):
        x0, x1 = -half + 2 * half * i / n, -half + 2 * half * (i + 1) / n; c = cols[i % len(cols)]
        quadz(m, (x0, y_edge, z1), (x1, y_edge, z1), (x1, y_top, z0), (x0, y_top, z0), c)
        quadz(m, (x0, y_edge - .14, z1), (x1, y_edge - .14, z1), (x1, y_edge, z1), (x0, y_edge, z1), c)
        oval_pts = [(x0 + (x1 - x0) * t / 4, y_edge - .14 - .05 * math.sin(math.pi * t / 4), z1) for t in range(5)]
        for a, b in zip(oval_pts[1:], oval_pts[2:]): m.tri(oval_pts[0], a, b, c); m.tri(oval_pts[0], b, a, c)
    for x in (-half, half):
        m.tri((x, y_edge, z1), (x, y_top, z0), (x, y_edge, z0), cols[0]); m.tri((x, y_edge, z1), (x, y_edge, z0), (x, y_top, z0), cols[0])
        m.rod((x, y_edge, z1 - .02), (x, 2.3, z0), .022, FRAME, k=5)
    m.rod((-half, y_edge, z1), (half, y_edge, z1), .025, FRAME, k=5)

def signbox(m, col, y0=3.55, y1=4.65, half=3.0):
    m.box(-half - .09, y0 - .09, 1.6, half + .09, y1 + .09, 1.68, '#74706a')
    m.box(-half, y0, 1.66, half, y1, 1.72, col)
    return 1.722

def menuboard(m, x0, x1, y0, y1, z, seed=0):
    """lit menu panels hanging over the counter"""
    m.box(x0 - .05, y0 - .05, z - .08, x1 + .05, y1 + .05, z, BLACKM)
    n = max(1, round((x1 - x0) / .45))
    for i in range(n):
        a, b = x0 + i * (x1 - x0) / n + .025, x0 + (i + 1) * (x1 - x0) / n - .025
        rect(m, a, y0 + .03, b, y1 - .03, z + .004, '#f3ecd6')
        rect(m, a + .03, y1 - .14, b - .03, y1 - .07, z + .008, ('#d9762b', '#3d8a5a', '#2b8fa6', '#b8433a')[(i + seed) % 4])
        for r in range(4): y = y1 - .22 - r * (y1 - y0 - .28) / 4; rect(m, a + .04, y, b - .06 - .05 * ((r + i) % 3), y + .025, z + .008, '#6f6a62')

def cabinet(m, x0, x1, z0, z1, h=.95):
    """stainless counter with door seams on the front"""
    m.box(x0, .18, z0, x1, h, z1, INOX); m.box(x0 - .04, h, z0 - .04, x1 + .04, h + .07, z1 + .06, '#d0d4d6')
    n = max(1, round((x1 - x0) / .7))
    for i in range(n + 1):
        x = x0 + i * (x1 - x0) / n; rect(m, x - .012, .2, x + .012, h - .04, z1 + .004, INOXD)
    for i in range(n): x = x0 + (i + .5) * (x1 - x0) / n; m.box(x - .12, h - .2, z1, x + .12, h - .16, z1 + .03, INOXD)
    for x in (x0 + .06, x1 - .06):
        for z in (z0 + .06, z1 - .06): m.box(x - .03, .1, z - .03, x + .03, .18, z + .03, INOXD)

def drink():
    m = Mesh(); tilehouse(m)
    z = signbox(m, '#3ba3b4')
    for base, amp, ph, col, dz in ((4.05, .2, .0, '#f2c23a', .002), (3.78, .15, 2.2, '#f08f2e', .004), (3.6, .08, 4.0, '#f6d35a', .006)):
        n = 24; top = [(-3.0 + 6.0 * i / n, base + amp * math.sin(i * .5 + ph)) for i in range(n + 1)]
        for (ax, ay), (bx, by) in zip(top, top[1:]): poly(m, [(ax, 3.55), (bx, 3.55), (bx, by), (ax, ay)], z + dz, col)
    for x, y, r in ((-2.6, 4.35, .13), (-2.3, 4.5, .07), (-2.75, 4.05, .06), (1.0, 4.4, .06), (-.6, 3.85, .05)): oval(m, x, y, r, r, z + .009, PAPER, 10); oval(m, x, y, r * .6, r * .6, z + .011, '#3ba3b4', 10)
    for x0, y0, x1, y1, x2, y2 in ((1.15, 3.95, 2.3, 4.05, 1.85, 4.42), (1.6, 4.05, 2.55, 4.0, 2.4, 4.34), (1.0, 3.9, 1.7, 4.05, 1.3, 4.26)):
        poly(m, [(x0, y0), (x1, y1), (x2, y2)], z + .010, '#1f86b8')
    for x, y, r in ((1.85, 4.45, .07), (2.45, 4.38, .055), (1.27, 4.3, .045), (2.15, 4.5, .04), (2.68, 4.2, .04), (1.55, 4.46, .035)): oval(m, x, y, r, r * 1.25, z + .012, '#1f86b8', 8)
    awning(m, ('#377aab', '#dfb647', '#538f5e', '#dfb647'))
    shutter(m, 1.35, 3.05)
    menuboard(m, -2.45, .95, 1.86, 2.4, .9)
    cabinet(m, -2.75, .85, .35, 1.0)
    # counter top: till, sealing machine, cup stacks, shaker
    m.box(-2.55, 1.02, .55, -2.2, 1.32, .85, BLACKM); m.box(-2.52, 1.2, .85, -2.23, 1.3, .87, '#8fd0c0')
    m.box(.1, 1.02, .45, .6, 1.55, .85, '#3c4043'); m.box(.18, 1.18, .85, .52, 1.36, .88, '#b8433a')
    for k in range(5): x = -1.75 + k * .2; m.rod((x, 1.02, .72), (x, 1.24 + .05 * (k % 3), .72), .06, PAPER, .08, 8)
    m.rod((-.45, 1.02, .7), (-.45, 1.32, .7), .09, INOX, .11, 10)
    # back bar: two rows of tea urns
    cabinet(m, -3.05, 1.05, -2.3, -1.75, .9)
    for k in range(5):
        x = -2.7 + k * .72; m.rod((x, .97, -2.02), (x, 1.62, -2.02), .24, BLACKM, k=12); m.rod((x, 1.62, -2.02), (x, 1.72, -2.02), .26, INOX, k=12)
        rect(m, x - .1, 1.2, x + .1, 1.42, -1.775, '#e8e0c8'); m.box(x - .025, 1.0, -1.79, x + .025, 1.07, -1.7, INOX)
    for k in range(9): x = -2.85 + k * .46; m.rod((x, 1.75, -2.22), (x, 2.02, -2.22), .08, ('#e3d3ae', '#8a5a36', '#d9a13b')[k % 3], k=7)
    m.box(-3.0, 1.71, -2.38, 1.05, 1.75, -2.12, INOXD)
    lamps(m, (-1.6, .6), -.4)
    return m

def breakfast():
    m = Mesh(); tilehouse(m)
    z = signbox(m, '#e2571f')
    n = 24
    for base, amp, ph, col, dz in ((4.3, .14, 1.0, '#f08a22', .002), (3.98, .18, 2.6, '#f6b22c', .004)):
        top = [(-3.0 + 6.0 * i / n, base + amp * math.sin(i * .33 + ph)) for i in range(n + 1)]
        for (ax, ay), (bx, by) in zip(top, top[1:]): poly(m, [(ax, 3.55), (bx, 3.55), (bx, by), (ax, ay)], z + dz, col)
    for x, y, r in ((-2.15, 4.05, .3), (-2.4, 3.92, .2), (-1.95, 4.2, .2), (-1.92, 3.9, .17)): oval(m, x, y, r * 1.15, r, z + .008 + r * .004, PAPER)
    oval(m, -2.13, 4.06, .15, .15, z + .014, '#f29b1d')
    poly(m, [(-1.55, 3.82), (-1.02, 3.74), (-.95, 4.22), (-1.48, 4.3)], z + .009, '#b8742f')
    poly(m, [(-1.49, 3.88), (-1.08, 3.82), (-1.02, 4.16), (-1.43, 4.22)], z + .011, '#f6dfae')
    for x, y, r in ((-1.25, 4.25, .13), (-1.45, 4.24, .11), (-1.08, 4.2, .11)): oval(m, x, y, r, r, z + .0105, '#f6dfae', 10)
    poly(m, [(1.75, 3.82), (2.3, 3.82), (2.45, 4.2), (1.6, 4.2)], z + .009, PAPER)
    oval(m, 2.48, 4.04, .15, .12, z + .008, PAPER); oval(m, 2.48, 4.04, .08, .06, z + .012, '#f08a22'); oval(m, 2.02, 3.78, .55, .05, z + .009, PAPER)
    for x in (1.85, 2.1):
        for k, dx in enumerate((0, .08, 0)): poly(m, [(x + dx, 4.27 + k * .1), (x + dx + .05, 4.27 + k * .1), (x + (.08 if k != 1 else 0) + .05, 4.37 + k * .1), (x + (.08 if k != 1 else 0), 4.37 + k * .1)], z + .009, PAPER)
    for dx, dy in ((-.62, .1), (-.55, .27), (-.5, -.05), (.6, .12), (.55, .28)): poly(m, [(-2.0 + dx * 1.2, 4.05 + dy), (-1.93 + dx * 1.2, 4.03 + dy), (-1.9 + dx * 1.2, 4.12 + dy)], z + .013, PAPER)
    awning(m, ('#cb4a31', '#e6b53a'), n=19)
    shutter(m, 1.2, 3.05)
    menuboard(m, -.55, 1.35, 1.82, 2.38, .1, 1)
    # griddle cart in front on the left, with the flat hood and its duct
    m.box(-2.9, .25, .45, -.75, .92, 1.35, INOX); m.box(-2.95, .92, .4, -.7, 1.0, 1.42, '#d0d4d6')
    for x in (-2.2, -1.45): rect(m, x - .012, .27, x + .012, .88, 1.354, INOXD)
    for k in range(3): x = -2.55 + k * .73; m.box(x - .15, .72, 1.35, x + .15, .76, 1.39, INOXD)
    for x in (-2.82, -.83):
        for z_ in (.53, 1.27): m.rod((x, .2, z_), (x, .26, z_), .03, INOXD, k=6); m.rod((x - .03, .16, z_), (x + .03, .16, z_), .06, BLACKM, k=8)
    m.box(-2.7, 1.0, .55, -1.6, 1.07, 1.25, BLACKM)
    for x, zz in ((-2.45, .75), (-2.1, 1.02), (-1.85, .72)): m.rod((x, 1.07, zz), (x, 1.09, zz), .12, PAPER, k=10); m.rod((x, 1.09, zz), (x, 1.11, zz), .045, '#f29b1d', k=8)
    for k in range(3): x = -1.45 + k * .22; m.box(x, 1.0, .65, x + .17, 1.14 + .05 * (k % 2), .95, ('#d9a35c', '#e8bd7c', '#c9483a')[k])
    for k, c in enumerate(('#b8433a', '#e2a32b', '#4c7f3c')): x = -1.35 + k * .2; m.rod((x, 1.0, 1.2), (x, 1.22, 1.2), .05, c, k=7)
    low, high = [(-2.95, 1.86, .35), (-1.05, 1.86, .35), (-1.05, 1.86, 1.4), (-2.95, 1.86, 1.4)], [(-2.55, 2.18, .6), (-1.45, 2.18, .6), (-1.45, 2.18, 1.15), (-2.55, 2.18, 1.15)]
    for i in range(4): quadz(m, low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i], (INOXD, INOX, INOX, INOXD)[i])
    m.quad(*high[::-1], INOX); m.box(-2.97, 1.8, .33, -1.03, 1.87, 1.42, '#d0d4d6')
    m.rod((-2.0, 2.18, .88), (-2.0, 2.62, .88), .16, INOX, k=12); m.rod((-2.0, 2.55, .88), (-2.0, 2.66, .6), .17, INOX, k=12); m.rod((-2.0, 2.66, .6), (-2.0, 2.7, -.4), .16, INOXD, k=12)
    for x in (-2.9, -1.1): m.rod((x, 1.0, .45), (x, 1.82, .4), .025, INOXD, k=5)
    # back kitchen: counter, soy milk pots, red warmer, shelf
    cabinet(m, -3.05, .8, -2.3, -1.75, .9)
    for x, c, r, h in ((-2.6, INOX, .25, .5), (-1.95, '#b0342b', .24, .62), (-1.35, '#b0342b', .2, .52), (-.7, INOX, .22, .4), (-.05, INOXD, .18, .35)):
        m.rod((x, .97, -2.02), (x, .97 + h, -2.02), r, c, k=12); m.rod((x, .97 + h, -2.02), (x, 1.04 + h, -2.02), r + .02, BLACKM if c != INOX else INOXD, k=12)
    m.box(-3.0, 1.85, -2.38, .8, 1.9, -2.1, INOXD)
    for k in range(10): x = -2.8 + k * .36; m.box(x, 1.9, -2.32, x + .24, 2.05 + .08 * (k % 3), -2.16, (PAPER, '#d9a35c', INOX)[k % 3])
    m.box(2.55, .1, -1.2, 3.15, 1.6, -.5, '#d5d8d8'); rect(m, 2.6, .9, 3.1, .93, -.495, INOXD)
    lamps(m, (-.4, 1.6), -.2)
    return m

def bush(m, x, z, r, h, seed):
    m.rod((x, .1, z), (x, .1 + h, z), r * .7, ('#a85b3c', '#b9b3a6', '#7d5a48')[seed % 3], r, 10)
    for i, (dx, dy, dz, k) in enumerate(((0, .28, 0, 1.3), (.13, .55, .04, .95), (-.12, .66, -.05, .9), (.02, .9, 0, .7))):
        m.ball((x + dx * r * 4, .1 + h + dy * r * 4, z + dz * r * 4), r * k, (LEAF, '#659647', '#3f6b32', '#557f3a')[(i + seed) % 4], 6, 3, 1., .55, i + seed)

def coffee():
    m = Mesh(); tilehouse(m, inner='#b08d63')
    # upper facade: a band of dark roof-light panels on a ledge
    m.box(-3.45, 4.55, 1.6, 3.45, 4.62, 1.66, '#a9a498')
    for i in range(5):
        x = -2.95 + i * 1.19; m.box(x, 5.07, 1.2, x + 1.1, 5.42, 1.27, '#3d4b52'); rect(m, x + .06, 5.12, x + 1.04, 5.37, 1.272, '#566a73')
    for i in range(6): x = -2.99 + i * 1.19; m.box(x, 5.07, 1.16, x + .06, 5.46, 1.24, BLACKM)
    # brown awning with green bands and round orange marks
    awning(m, ('#8a4a2c', '#8a4a2c', '#8a4a2c', '#4f6b45', '#4f6b45'), 3.55, 2.78, half=3.3, n=15)
    slope = lambda x, t, lift: (x, 2.78 + (3.55 - 2.78) * t + lift, 2.55 - (2.55 - 1.62) * t + lift)
    for cx in (-2.5, -.2, 2.2):
        for r, col, l in ((.34, '#c9773a', .006), (.26, '#8a4a2c', .010), (.17, '#d99a55', .014), (.09, '#8a4a2c', .018)):
            ring = [slope(cx + r * 1.1 * math.cos(2 * math.pi * i / 14), .5 + r * math.sin(2 * math.pi * i / 14), l) for i in range(14)]
            for a, b in zip(ring, ring[1:] + ring[:1]): m.tri(slope(cx, .5, l), a, b, col)
    # shop window wall: black frames, door in the middle-left, wooden sill counter
    for x0, x1 in ((-2.85, -.75), (.55, 2.85)):
        m.box(x0, .1, 1.12, x1, .55, 1.3, '#6b655c'); m.box(x0, .55, 1.12, x1, .62, 1.3, BLACKM)
    for x in (-2.82, -1.8, -.75, -.1, .55, 1.3, 2.1, 2.82): m.box(x - .035, .1 if x in (-.75, -.1, .55) else .62, 1.16, x + .035, 2.85, 1.24, BLACKM)
    for y in (2.28, 2.78): m.box(-2.85, y, 1.16, 2.85, y + .07, 1.24, BLACKM)
    m.box(-.75, .1, 1.16, .55, .28, 1.22, BLACKM)
    for x in (-.19, -.04): m.box(x - .015, 1.05, 1.24, x + .015, 1.45, 1.28, '#c9a44c')
    m.box(.6, .9, 1.24, 2.82, .97, 1.5, WOOD)
    for x in (.8, 2.6): m.box(x - .02, .62, 1.3, x + .02, .9, 1.34, BLACKM)
    # inside: counter, espresso machine, cake case, shelves, pendant lamps, pictures, stools
    m.box(-.4, .1, -1.0, 2.9, 1.02, -.45, DWOOD)
    for k in range(13): x = -.3 + k * .25; m.box(x, .15, -.45, x + .07, .95, -.425, '#5a3a26')
    m.box(-.45, 1.02, -1.05, 2.95, 1.09, -.4, WOOD)
    m.box(.2, 1.09, -.9, 1.05, 1.52, -.55, INOX); m.box(.16, 1.52, -.93, 1.09, 1.6, -.52, BLACKM)
    for x in (.4, .85): m.box(x - .06, 1.25, -.55, x + .06, 1.36, -.48, BLACKM); m.rod((x, 1.09, -.5), (x, 1.19, -.5), .05, PAPER, k=8)
    m.box(1.55, 1.09, -.9, 2.75, 1.5, -.55, '#d9e4e2'); m.box(1.53, 1.5, -.92, 2.77, 1.55, -.53, DWOOD)
    for k in range(5): x = 1.65 + k * .22; m.box(x, 1.14, -.55, x + .15, 1.24, -.53, ('#d9a35c', '#c9483a', '#8a5a36')[k % 3])
    for y in (1.55, 2.0):
        m.box(-.2, y, -2.38, 2.9, y + .05, -2.15, DWOOD)
        for k in range(10): x = -.08 + k * .3; m.rod((x, y + .05, -2.27), (x, y + .3, -2.27), .075, (PAPER, '#8a3b2e', '#40645a', '#c9a44c')[(k + int(y * 2)) % 4], k=7)
    for x in (-1.9, .2, 1.9): m.rod((x, 2.85, .2), (x, 2.45, .2), .008, BLACKM, k=4); m.rod((x, 2.45, .2), (x, 2.25, .2), .06, '#4a3327', .17, 10); m.ball((x, 2.24, .2), .07, '#ffe3a0', 6, 4)
    for x, w, h in ((-2.75, .5, .65), (-2.05, .65, .5), (-1.2, .4, .55)): m.box(x, 1.5, -2.38, x + w, 1.5 + h, -2.34, DWOOD); rect(m, x + .06, 1.56, x + w - .06, 1.44 + h, -2.338, '#e8dfc8'); oval(m, x + w / 2, 1.5 + h / 2, w * .2, h * .2, -2.335, '#8a6a48', 8)
    m.box(-3.2, .1, -.9, -2.75, .5, .9, '#6d7f5e'); m.box(-3.2, .5, -.9, -3.05, 1.1, .9, '#6d7f5e')
    for x, zz in ((-2.25, .0), (-1.45, -.5)): m.rod((x, .1, zz), (x, .75, zz), .035, BLACKM, k=6); m.rod((x, .75, zz), (x, .8, zz), .3, WOOD, k=12)
    lamps(m, (-1.7, 1.4), -.9)
    # hanging light box with a cup, high on the right pier
    m.box(3.45, 4.35, 1.3, 3.62, 4.43, 1.42, FRAME); m.box(3.45, 3.75, 1.3, 3.62, 3.83, 1.42, FRAME)
    m.box(3.6, 3.62, 1.2, 4.0, 4.58, 1.52, '#5a4332'); m.box(3.64, 3.68, 1.18, 3.96, 4.52, 1.54, '#f3e7c4')
    for Z, s in ((1.542, 1), (1.178, -1)):
        for pts in ([(3.69, 4.16), (3.88, 4.16), (3.85, 3.96), (3.72, 3.96)], [(3.86, 4.11), (3.93, 4.11), (3.93, 4.02), (3.86, 4.02)], [(3.67, 3.89), (3.92, 3.89), (3.92, 3.93), (3.67, 3.93)], [(3.75, 4.22), (3.78, 4.22), (3.82, 4.36), (3.79, 4.36)]):
            P = [(x, y, Z) for x, y in pts]; m.quad(*(P[::-1] if (s > 0) == (pts[1][1] == pts[0][1] and pts[2][1] < pts[0][1]) else P), '#6b4327') ; m.quad(*(P if (s > 0) == (pts[1][1] == pts[0][1] and pts[2][1] < pts[0][1]) else P[::-1]), '#6b4327')
    # air conditioner on the right wall
    m.box(3.45, 2.3, -.3, 3.85, 2.95, .65, '#d8d8d2'); m.rod((3.85, 2.62, .02), (3.88, 2.62, .02), .25, INOXD, k=14); m.rod((3.88, 2.62, .02), (3.89, 2.62, .02), .07, '#d8d8d2', k=8)
    for y in (2.45, 2.62, 2.79): m.box(3.885, y - .008, -.24, 3.9, y + .008, .28, '#5f656a')
    for z_ in (-.2, .55): m.box(3.45, 2.24, z_ - .03, 3.8, 2.3, z_ + .03, FRAME)
    # pavement: potted plants at both ends, A-board, one table and two chairs
    for x, zz, r, h, s in ((-3.2, 2.05, .24, .36, 0), (-2.7, 2.35, .18, .28, 1), (-2.55, 1.85, .2, .5, 2), (3.2, 2.3, .22, .34, 3), (2.95, 1.9, .2, .48, 4)): bush(m, x, zz, r, h, s)
    a, b, c, d = (-.55, .12, 2.55), (.05, .12, 2.55), (.05, .95, 2.36), (-.55, .95, 2.36)
    m.quad(a, b, c, d, WOOD); m.quad(b, a, d, c, WOOD); e, f = (-.55, .12, 2.17), (.05, .12, 2.17); m.quad(f, e, d, c, DWOOD); m.quad(e, f, c, d, DWOOD)
    on = lambda x, y: (x, y, 2.55 - (y - .12) / .83 * .19 + .006); m.quad(on(-.49, .2), on(-.01, .2), on(-.01, .88), on(-.49, .88), PAPER)
    m.rod((1.35, .11, 2.3), (1.35, .14, 2.3), .2, BLACKM, k=10); m.rod((1.35, .14, 2.3), (1.35, .78, 2.3), .035, BLACKM, k=6); m.rod((1.35, .78, 2.3), (1.35, .82, 2.3), .36, WOOD, k=14)
    m.rod((1.35, .82, 2.3), (1.35, .94, 2.3), .07, '#a85b3c', k=8); m.ball((1.35, 1.0, 2.3), .09, LEAF, 6, 4, 1., .5, 2)
    chair(m, .65, 2.3, -math.pi / 2); chair(m, 2.05, 2.3, math.pi / 2)
    return m

SHOPS = [(drink, 'drink_shop', '飲料店', {'vehicles/scooter': [[2.55, .11, 2.25, 75]]}),
         (breakfast, 'breakfast_shop', '早餐店', {'outdoor/stool_red': [[x, .11, z, 0] for x, z in ((-2.55, 2.1), (-1.75, 2.45), (-.95, 2.05), (.2, 1.5), (.9, 1.5), (.2, 2.65), (.9, 2.65))], 'outdoor/table_wood': [[.55, .11, 2.08, 0]], 'vehicles/scooter': [[2.6, .11, 2.3, 75]]}),
         (coffee, 'coffee_shop', '咖啡店', {})]

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    cat = ix['categories'].setdefault('shops', {'zh': '店面建築', 'items': {}})
    for f, name, zh, sockets in SHOPS:
        item = {'zh': zh, **f().save('shops', name)}
        if sockets: item['sockets'] = sockets
        cat['items'][name] = item; print(name, item['tris'], item['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
