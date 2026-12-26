"""Public buildings: styles/taiwan/lowpoly/civic/ (post office, bank, train station, metro entrance, police station, fire station).
  python3 tools/civic/civic.py        needs numpy
Same rules as tools/shops: one mesh, vertex colours, no texture, no lettering, emblems are our own plain shapes. Metres, origin at the middle of the
plot, ground at y = 0, front +z, plinth down to y = -1. Loose things (scooter, bench) are not in the file: index.json "sockets" says where they go."""
import json, math, os, sys
for d in ('street', 'shops'): sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d))
import numpy as np
from build import Mesh, OUT
from food_drink import poly, oval, rect, pot, WHITE, CREAM, BEIGE, STONE, CEMENT, FLOOR, STEEL, DARK, FRAME, WOOD, DWOOD, PAPER, LEAF
# glazing, parapet and aircon lived in shops/meals_retail.py until it was rewritten
BRICK, MORTAR, TERRA, GLASS, SILVER, RED, BLUE = '#a8553d', '#c9b7a3', '#a5624a', '#47636b', '#c3c8ca', '#b23a2c', '#34495e'
def parapet(m, x, back, front, y, wall, cap):
    m.box(-x + .15, y, back + .15, x - .15, y + .04, front - .15, CEMENT)
    for x0, x1, z0, z1 in ((-x, x, back, back + .18), (-x, x, front - .18, front), (-x, -x + .18, back + .18, front - .18), (x - .18, x, back + .18, front - .18)):
        m.box(x0, y, z0, x1, y + .5, z1, wall); m.box(x0 - .05, y + .5, z0 - .05, x1 + .05, y + .6, z1 + .05, cap)
def aircon(m, x, y, z, side):
    """outdoor unit on a side wall (side = +1 right, -1 left)"""
    m.box(min(x, x + side * .3), y, z - .4, max(x, x + side * .3), y + .55, z + .4, WHITE)
    for r, c, d in ((.2, FRAME, .31), (.07, DARK, .32)): m.rod((x + side * .29, y + .27, z), (x + side * d, y + .27, z), r, c, k=12)
def glazing(m, x0, x1, y0, y1, z, n, col=GLASS):
    """dark glass with frames and two thin highlights per pane, so it reads as a window from afar"""
    m.box(x0, y0, z - .04, x1, y1, z, col); w = (x1 - x0) / n
    for i in range(n):
        a = x0 + i * w
        poly(m, [(a + w * .18, y0 + .1), (a + w * .28, y0 + .1), (a + w * .62, y1 - .1), (a + w * .52, y1 - .1)], z + .004, '#6f8d94')
    for i in range(n + 1): x = x0 + i * w; m.box(x - .035, y0, z - .02, x + .035, y1, z + .06, FRAME)
    for y in (y0, y1): m.box(x0 - .035, y - .035, z - .02, x1 + .035, y + .035, z + .065, FRAME)

BRICK, MORTAR, TERRA, GRANITE, TRIM, ROOF, RED, BLUE, GOLD, WASH = '#a65a44', '#c9b7a3', '#a5624a', '#c4bfb3', '#ddd6c6', '#6f665e', '#b23a2c', '#35537a', '#c9a44c', '#b7b1a4'
TILEW = '#e6e3da'

def put(m, sub, deg, x=0., y=0., z=0.):
    """add sub (built facing +z) turned about y and moved"""
    a = math.radians(deg); R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    m.p += [R @ p + (x, y, z) for p in sub.p]; m.n += [R @ n for n in sub.n]; m.c += sub.c

def pad(m, w, d, front):
    """plinth w x d, paving squares in front of the line z = front"""
    m.box(-w / 2, -1, -d / 2, w / 2, .1, d / 2, CEMENT)
    nx = int(w / .9); nz = int((d / 2 - front) / .65)
    for i in range(nx):
        for j in range(nz):
            x, z = -w / 2 + .05 + i * (w - .1) / nx, front + .05 + j * .65
            m.quad((x, .112, z), (x, .112, z + .61), (x + (w - .1) / nx - .04, .112, z + .61), (x + (w - .1) / nx - .04, .112, z), FLOOR)

def disc(m, x, y, r, z, col, k=18): oval(m, x, y, r, r, z, col, k)

def arch_window(m, x, y0, ys, r, z, trim=TRIM, glass=GLASS, k=8, bars=2, key=True):
    """window with a half-round head: sill at y0, spring line at ys, radius r, on a wall at z"""
    head = [(x + r * math.cos(math.pi * i / k), ys + r * math.sin(math.pi * i / k)) for i in range(k + 1)]
    poly(m, [(x - r, y0), (x + r, y0)] + head, z + .02, glass)
    for a, b in zip(head, head[1:]): m.beam((a[0], a[1], z + .03), (b[0], b[1], z + .03), .12, trim, .14, up=(0, 0, 1))
    for s in (-1, 1): m.box(x + s * r - .06, y0, z - .04, x + s * r + .06, ys, z + .09, trim)
    m.box(x - r - .12, y0 - .1, z - .04, x + r + .12, y0, z + .16, trim)
    for i in range(1, bars + 1): xx = x - r + 2 * r * i / (bars + 1); m.box(xx - .025, y0, z, xx + .025, ys + math.sqrt(max(0, r * r - (xx - x) ** 2)), z + .05, FRAME)
    m.box(x - r, ys - .03, z, x + r, ys + .03, z + .055, FRAME)
    if key: m.box(x - .1, ys + r - .08, z, x + .1, ys + r + .18, z + .14, trim)

def window(x0, y0, x1, y1, n=2, trim=TRIM):
    w = Mesh(); glazing(w, x0, x1, y0, y1, .0, n)
    w.box(x0 - .1, y0 - .12, -.04, x1 + .1, y0 - .035, .14, trim); w.box(x0 - .08, y1 + .035, -.04, x1 + .08, y1 + .11, .1, trim)
    return w

def side_windows(m, x, zs, y0, y1, w=.9, trim=TRIM):
    """windows on both side walls at +-x"""
    for z in zs:
        sub = window(-w / 2, y0, w / 2, y1, 2, trim)
        put(m, sub, 90, x + .03, 0, z); put(m, sub, -90, -x - .03, 0, z)

def back_windows(m, z, xs, y0, y1, w=1.0, trim=TRIM):
    for x in xs: put(m, window(-w / 2, y0, w / 2, y1, 2, trim), 180, x, 0, z - .03)

def steps(m, x0, x1, z, n, rise, run, col=GRANITE):
    """n steps going up toward -z; the top one ends at z"""
    for i in range(n): m.box(x0, .1, z, x1, .1 + rise * (n - i), z + run * (i + 1), col)

def gable(m, x0, x1, y0, y1, z0, z1, wall, cap):
    """triangular pediment with a capped edge, front z1"""
    cx = (x0 + x1) / 2
    for z, s in ((z1, 1), (z0, -1)):
        t = [(x0, y0, z), (x1, y0, z), (cx, y1, z)]; m.tri(*(t if s > 0 else t[::-1]), wall)
    for a in (x0, x1): m.beam((a, y0, (z0 + z1) / 2), (cx, y1, (z0 + z1) / 2), .18, cap, abs(z1 - z0) + .16, up=(0, 0, 1))
    m.box(x0 - .1, y0 - .08, z0 - .06, x1 + .1, y0 + .08, z1 + .1, cap)
    m.box(cx - .12, y1 - .1, z0 - .1, cx + .12, y1 + .14, z1 + .1, cap)

def lamp(m, x, z, h=2.6):
    m.rod((x, .1, z), (x, .3, z), .1, DARK, k=8); m.rod((x, .3, z), (x, h, z), .04, DARK, k=6)
    m.ball((x, h + .12, z), .14, '#ffe9b0', 6, 4); m.rod((x, h + .22, z), (x, h + .32, z), .16, DARK, .03, 8)

def bollard(m, x, z): m.rod((x, .1, z), (x, .65, z), .075, STEEL, k=8); m.ball((x, .65, z), .08, STEEL, 8, 4)

def roof_kit(m, y, spots, tank=None):
    for x, z in spots: m.box(x - .45, y, z - .32, x + .45, y + .55, z + .32, SILVER); m.rod((x, y + .55, z), (x, y + .59, z), .22, DARK, k=10)
    if tank:
        x, z = tank
        for u in (-.3, .3):
            for v in (-.3, .3): m.rod((x + u, y, z + v), (x + u, y + .35, z + v), .03, FRAME, k=5)
        m.rod((x, y + .35, z), (x, y + 1.3, z), .45, SILVER, k=12); m.rod((x, y + 1.3, z), (x, y + 1.42, z), .46, STEEL, .1, 12)

# ---------------------------------------------------------------- shared by the realistic fronts (#277 style: tiles, weathering)
def mix(h, k): return '#' + ''.join('%02x' % max(0, min(255, int(int(h[i:i + 2], 16) * k))) for i in (1, 3, 5))

def tiles(m, x0, x1, y0, y1, z, col, tw, th, stagger=True, seed=1):
    # wall tiles a hair in front of a wall of mortar colour; each a slightly different shade, darker near the ground
    r = np.random.default_rng(seed); ny = max(1, round((y1 - y0) / th)); th = (y1 - y0) / ny; nx = max(1, round((x1 - x0) / tw)); tw = (x1 - x0) / nx
    for j in range(ny):
        o = tw / 2 if stagger and j % 2 else 0
        for i in range(nx + 1):
            a, b = max(x0, x0 + i * tw - o), min(x1, x0 + (i + 1) * tw - o)
            if b - a > .03: rect(m, a, y0 + j * th, b - .016, y0 + (j + 1) * th - .016, z, mix(col, (.93 + .11 * r.random()) * (.9 if j == 0 else 1)))

def block(m, x0, x1, y0, y1, z0, z1, col, tw=.3, th=.2, stagger=True, faces='fblr', seed=1):
    # a tiled box: mortar body, tiles on the named faces (front, back, left, right)
    m.box(x0, y0, z0, x1, y1, z1, mix(col, .78))
    for face, deg, w, x, z in (('f', 0, x1 - x0, (x0 + x1) / 2, z1), ('b', 180, x1 - x0, (x0 + x1) / 2, z0), ('r', 90, z1 - z0, x1, (z0 + z1) / 2), ('l', -90, z1 - z0, x0, (z0 + z1) / 2)):
        if face in faces:
            sub = Mesh(); tiles(sub, -w / 2, w / 2, y0, y1, .006, col, tw, th, stagger, seed + deg % 7); put(m, sub, deg, x, 0, z)

def rail(m, a, b, h=.7, col=STEEL, gap=.4):
    a, b = np.array(a, float), np.array(b, float); n = max(1, round(np.linalg.norm(b - a) / gap)); up = np.array((0, h, 0.))
    for i in range(n + 1): p = a + (b - a) * i / n; m.rod(tuple(p), tuple(p + up), .02, col, k=4)
    m.beam(tuple(a + up), tuple(b + up), .06, col, .05); m.beam(tuple(a + up * .5), tuple(b + up * .5), .03, col, .03)

def ac(m, x, y, z):
    # air conditioner hung on a front wall
    m.box(x - .34, y, z, x + .34, y + .42, z + .24, '#d8d6cd'); disc(m, x - .1, y + .21, .15, z + .245, '#5f656a', 10)
    for k in range(4): m.box(x + .12, y + .08 + k * .08, z + .24, x + .3, y + .11 + k * .08, z + .246, '#8c9094')

def pipe(m, x, z, y0, y1): m.rod((x, y0, z), (x, y1, z), .05, '#8d9092', k=6); m.box(x - .1, y1, z - .08, x + .1, y1 + .16, z + .08, '#8d9092')

def tall_window(m, x0, x1, y0, y1, z, trim, bars=3, glass='#35434b'):
    rect(m, x0, y0, x1, y1, z + .02, glass)
    for i in range(1, bars + 1): x = x0 + (x1 - x0) * i / (bars + 1); m.box(x - .018, y0, z + .02, x + .018, y1, z + .06, DARK)
    y = y0 + (y1 - y0) * .7; m.box(x0, y - .025, z + .02, x1, y + .025, z + .065, DARK)
    for x in (x0, x1): m.box(x - .05, y0, z, x + .05, y1, z + .09, trim)
    m.box(x0 - .1, y0 - .12, z, x1 + .1, y0, z + .15, trim); m.box(x0 - .08, y1, z, x1 + .08, y1 + .1, z + .12, trim)

# ---------------------------------------------------------------- post office
def envelope(m, x, y, z, w=1.0, h=.62, col=PAPER):
    rect(m, x - w / 2, y - h / 2, x + w / 2, y + h / 2, z, col)
    for a, b in (((-w / 2, h / 2), (0, -.02)), ((w / 2, h / 2), (0, -.02)), ((-w / 2, -h / 2), (-.12, .03)), ((w / 2, -h / 2), (.12, .03))):
        m.beam((x + a[0], y + a[1], z + .006), (x + b[0], y + b[1], z + .006), .025, '#9b9484', .004, up=(0, 0, 1))

def mailbox(m, x, z, col):
    m.rod((x, .1, z), (x, .55, z), .07, mix(col, .8), k=8); m.box(x - .17, .1, z - .14, x + .17, .16, z + .14, mix(col, .7))
    m.box(x - .28, .55, z - .2, x + .28, 1.38, z + .2, col); m.box(x - .31, 1.38, z - .23, x + .31, 1.46, z + .23, mix(col, 1.15))
    m.box(x - .19, 1.2, z + .2, x + .19, 1.25, z + .212, DARK); rect(m, x - .16, .8, x + .16, 1.05, z + .205, PAPER)

def post_office():
    m = Mesh(); f, b, h = .7, -2.6, 3.15; pad(m, 7.2, 5.6, 2.0)
    wall, teal, orange = '#c2b89f', '#2c5f53', '#c48d42'
    m.box(-3.15, -1, b - .03, 3.15, .12, 1.95, '#8f8a80')
    block(m, -3.1, 3.1, .12, h, b, f, wall, .26, .16, faces='blr')
    # front wall of the shop: tiled ends and a wide glass front with shelves behind it
    block(m, -3.1, -2.35, .12, h, f - .1, f, wall, .26, .16, faces='f'); block(m, 2.35, 3.1, .12, h, f - .1, f, wall, .26, .16, faces='f')
    rect(m, -2.35, .12, 2.35, 2.5, f + .012, '#46555a')
    for x0 in (-2.15, -1.05, .2):
        for y in (.95, 1.3, 1.65):
            rect(m, x0, y, x0 + .85, y + .04, f + .018, '#b9a98c')
            for i in range(5): rect(m, x0 + .04 + i * .16, y + .04, x0 + .16 + i * .16, y + .2 + .06 * ((i + int(y * 9)) % 3), f + .019, ('#c9a878', '#9fb0b5', '#d7cfbb', '#8f6f4d', '#a5624a')[(i + int(x0 * 7)) % 5])
    rect(m, -2.35, .12, 1.3, .78, f + .022, '#a89f8c')
    for x in (-2.35, -1.2, -.05, 1.3, 1.85, 2.35): m.box(x - .035, .12, f, x + .035, 2.5, f + .07, DARK)
    for y in (.78, 2.05, 2.5): m.box(-2.35, y - .03, f, 2.35, y + .03, f + .08, DARK)
    for x in (1.76, 1.94): m.box(x - .02, 1.0, f + .08, x + .02, 1.45, f + .11, SILVER)
    # arcade: two tiled piers carrying the sign front
    for s in (-1, 1): block(m, s * 2.85 - .25, s * 2.85 + .25, .12, h, 1.5, 1.95, wall, .2, .16)
    block(m, -3.2, 3.2, h, 4.45, b - .04, 1.98, wall, .26, .16)
    m.box(-3.28, 4.45, b - .1, 3.28, 4.57, 2.06, '#a9a08c'); m.box(-3.0, 4.571, b + .2, 3.0, 4.58, 1.75, CEMENT)
    # sign board: teal with orange corner and letters
    rect(m, -2.85, 3.38, 2.85, 4.28, 2.0, teal)
    poly(m, [(-2.85, 3.38), (-1.75, 3.38), (-.95, 4.28), (-2.85, 4.28)], 2.006, PAPER); poly(m, [(-2.85, 3.38), (-2.0, 3.38), (-2.85, 4.0)], 2.012, orange)
    poly(m, [(1.6, 3.38), (2.85, 3.38), (2.85, 4.1)], 2.006, mix(teal, 1.3))
    envelope(m, -2.0, 3.98, 2.018, .72, .46, '#efe6d0'); envelope(m, -1.5, 3.68, 2.026, .5, .32, '#e4d7b8')
    for y0, y1 in ((3.32, 3.38), (4.28, 4.34)): m.box(-2.9, y0, 1.98, 2.9, y1, 2.04, '#8d877a')
    # striped awning with a scalloped edge
    for i in range(24):
        x0, x1 = -3.05 + i * .2542, -3.05 + (i + 1) * .2542; col = (teal, PAPER, orange, PAPER)[i % 4]
        q = [(x0, 3.22, 1.98), (x0, 2.68, 2.55), (x1, 2.68, 2.55), (x1, 3.22, 1.98)]; m.quad(*q, col); m.quad(*q[::-1], mix(col, .7))
        xm = (x0 + x1) / 2
        for a, c, d in (((x0, 2.68), (x0, 2.54), (xm, 2.48)), ((x0, 2.68), (xm, 2.48), (x1, 2.54)), ((x0, 2.68), (x1, 2.54), (x1, 2.68))):
            t = [(*a, 2.551), (*c, 2.551), (*d, 2.551)]; m.tri(*t, col); m.tri(*t[::-1], mix(col, .7))
    # roof plant, pipes, side fittings
    roof_kit(m, 4.58, [(-2.2, .6), (.3, -.4)], (2.3, -1.5)); pipe(m, 3.16, 1.4, .12, 3.9); pipe(m, -3.16, -2.2, .12, 3.9)
    aircon(m, 3.1, 2.2, -.6, 1)
    for x, y in ((3.11, 1.5), (-3.11, 1.5)): m.box(x - .03, y, -1.9, x + .03, y + .9, -1.0, DWOOD)
    side_windows(m, 3.1, (.0,), 1.2, 2.3, .7); back_windows(m, b, (-1.9, 1.9), 1.3, 2.3)
    m.box(-.45, .12, b - .05, .45, 2.2, b, '#5d6468'); m.box(2.62, 1.3, f, 2.92, 1.75, f + .1, '#70777b')
    mailbox(m, -2.05, 2.3, '#356b45'); mailbox(m, -1.3, 2.3, '#b23a2c')
    # hand trolley with two parcels
    for x in (.65, 1.15): m.rod((x, .12, 2.05), (x, 1.05, 1.85), .025, DARK, k=5); m.rod((x - .04, .22, 2.12), (x + .04, .22, 2.12), .1, DARK, k=8)
    m.box(.62, .14, 2.05, 1.18, .19, 2.4, STEEL); m.box(.66, .19, 2.07, 1.14, .55, 2.38, '#b88a55'); m.box(.74, .55, 2.1, 1.08, .82, 2.34, '#c99b64'); rect(m, .86, .19, .94, .55, 2.385, PAPER)
    return m

# ---------------------------------------------------------------- bank
def atm(m, x, z):
    m.box(x - .42, .1, z, x + .42, 2.05, z + .12, '#8f969b'); m.box(x - .34, .62, z + .12, x + .34, 1.75, z + .2, '#c4c9cc')
    rect(m, x - .24, 1.18, x + .24, 1.62, z + .205, '#2f5d8a'); rect(m, x - .17, 1.36, x + .14, 1.42, z + .21, '#9fd0e8')
    m.box(x - .28, .92, z + .2, x + .28, 1.04, z + .34, SILVER); m.box(x - .15, .74, z + .2, x + .15, .78, z + .212, DARK); m.box(x - .46, 2.05, z, x + .46, 2.18, z + .42, '#3d5a73')

def camera(m, x, y, z): m.beam((x, y, z), (x, y, z + .2), .05, SILVER, .05); m.box(x - .08, y - .1, z + .14, x + .08, y + .02, z + .38, '#e6e3da'); disc(m, x, y - .04, .045, z + .385, DARK, 8)

def bank():
    m = Mesh(); f, b = 1.5, -3.2; pad(m, 9.2, 7.6, 2.9)
    stone, base, trim, navy, gold = '#ab9b82', '#877a66', '#b8ab93', '#2b3348', '#a98a55'; h = 6.6
    block(m, -4.2, 4.2, .1, h, b, f, stone, .62, .36, seed=3)
    m.box(-4.27, -1, b - .07, 4.27, .12, f + .07, base); block(m, -4.24, 4.24, .12, 1.15, b - .04, f + .04, base, .55, .34, faces='blr')
    block(m, -4.24, -1.9, .12, 1.15, f - .1, f + .05, base, .5, .34, faces='f'); block(m, 1.9, 4.24, .12, 1.15, f - .1, f + .05, base, .5, .34, faces='f')
    # pilasters with inset brown diamonds
    for x in (-3.95, -1.95, 1.95, 3.95):
        m.box(x - .28, .1, f, x + .28, 1.15, f + .24, base); m.box(x - .23, 1.15, f, x + .23, 5.55, f + .16, trim); m.box(x - .3, 5.55, f, x + .3, 5.8, f + .24, trim)
        for y in (3.05,):
            poly(m, [(x, y - .22), (x + .15, y), (x, y + .22), (x - .15, y)], f + .166, '#8d6a50')
    # upper floor: barred windows in pairs
    for x in (-3.3, -2.55, -1.2, -.4, .4, 1.2, 2.55, 3.3): tall_window(m, x - .27, x + .27, 3.85, 5.3, f, trim, 2)
    for x in (-2.95, 2.95): block(m, x - .62, x + .62, 3.3, 3.62, f, f + .08, '#a8846a', 1.3, .4, faces='f')
    # left tall window, entrance with wooden frame, glass doors
    tall_window(m, -3.3, -2.55, 1.35, 3.05, f, trim, 4)
    m.box(-2.1, 2.95, f, 2.1, 3.35, f + .85, trim); m.box(-2.18, 3.35, f, 2.18, 3.48, f + .95, trim)
    m.box(-1.5, .6, f, 1.5, 2.95, f + .05, '#7a5a42'); rect(m, -1.3, .6, 1.3, 2.75, f + .055, '#4a5a60')
    for x in (-1.3, -.65, 0, .65, 1.3): m.box(x - .03, .6, f + .05, x + .03, 2.75, f + .1, '#8a8578')
    m.box(-1.3, 2.25, f + .05, 1.3, 2.33, f + .11, '#8a8578')
    for x in (-.14, .14): m.box(x - .02, 1.15, f + .1, x + .02, 1.7, f + .14, SILVER)
    for x in (-1.75, 1.75): m.box(x - .09, 1.9, f, x + .09, 2.35, f + .14, DARK); rect(m, x - .06, 1.97, x + .06, 2.27, f + .145, '#f3d99a')
    m.box(-1.6, .1, f, 1.6, .6, f + .6, GRANITE); steps(m, -1.5, 1.5, f + .6, 3, .165, .28)
    for x in (-1.55, .5, 1.55):
        m.rod((x, .1, 2.95), (x, .95, 2.95), .025, SILVER, k=6); m.rod((x, .6, 2.1), (x, 1.45, 2.1), .025, SILVER, k=6); m.beam((x, .95, 2.95), (x, 1.45, 2.1), .05, SILVER)
    atm(m, 3.0, f + .06); camera(m, -4.0, 2.9, f + .16); camera(m, 4.0, 2.9, f + .16)
    # frieze: navy band with a lattice of diamonds
    m.box(-4.3, 5.8, b - .1, 4.3, 5.95, f + .2, trim); block(m, -4.22, 4.22, 5.95, 6.75, b - .02, f + .02, stone, .7, .4)
    rect(m, -3.85, 6.02, 3.85, 6.68, f + .035, navy)
    def line(a, c): m.beam((a[0], a[1], f + .045), (c[0], c[1], f + .045), .045, gold, .006, up=(0, 0, 1))
    for i in range(12):
        x = -3.85 + i * .642; line((x, 6.08), (x + .321, 6.62)); line((x + .321, 6.62), (x + .642, 6.08)); line((x, 6.62), (x + .321, 6.08)); line((x + .321, 6.08), (x + .642, 6.62))
    for x in (-1.3, 0, 1.3): poly(m, [(x, 6.1), (x + .28, 6.35), (x, 6.6), (x - .28, 6.35)], f + .055, gold); poly(m, [(x, 6.2), (x + .16, 6.35), (x, 6.5), (x - .16, 6.35)], f + .06, navy)
    m.box(-4.36, 6.75, b - .16, 4.36, 6.95, f + .18, trim); m.box(-4.1, 6.951, b + .2, 4.1, 6.96, f - .2, CEMENT)
    # roof: stair house, railing, plant
    block(m, -3.6, -1.7, 6.95, 8.15, -2.6, -.9, stone, .5, .3, seed=8); m.box(-3.68, 8.15, -2.68, -1.62, 8.28, -.82, trim); m.box(-3.0, 6.96, -.9, -2.3, 7.85, -.86, '#5d6468')
    rail(m, (-1.7, 6.96, -2.9), (4.0, 6.96, -2.9), .65); rail(m, (4.0, 6.96, -2.9), (4.0, 6.96, -1.2), .65)
    roof_kit(m, 6.96, [(1.2, -1.7), (2.2, -1.7)], (3.3, -1.9))
    # sides and back
    for z in (-2.3, -.9, .5):
        for s in (-1, 1):
            for y0, y1 in ((1.45, 2.9), (3.85, 5.3)):
                sub = Mesh(); tall_window(sub, -.32, .32, y0, y1, 0, trim, 2); put(m, sub, 90 * s, s * 4.2, 0, z)
    back_windows(m, b, (-2.6, 0, 2.6), 1.6, 3.0, 1.1); back_windows(m, b, (-2.6, 0, 2.6), 3.9, 5.3, 1.1)
    aircon(m, 4.2, 2.9, -1.6, 1); pipe(m, -4.3, -2.9, .12, 6.4); pipe(m, 4.3, -2.9, .12, 6.4)
    return m

# ---------------------------------------------------------------- train station
def clock(m, x, y, r, z):
    disc(m, x, y, r + .1, z, '#5b564c', 24); disc(m, x, y, r, z + .006, PAPER, 24)
    for i in range(12):
        a = i * math.pi / 6; m.beam((x + (r - .14) * math.sin(a), y + (r - .14) * math.cos(a), z + .015), (x + (r - .05) * math.sin(a), y + (r - .05) * math.cos(a), z + .015), .03, DARK, .004, up=(0, 0, 1))
    m.beam((x, y, z + .022), (x - r * .45, y + r * .28, z + .022), .05, DARK, .004, up=(0, 0, 1)); m.beam((x, y, z + .026), (x + r * .38, y + r * .6, z + .026), .032, DARK, .004, up=(0, 0, 1))

def slab_roof(m, x0, x1, z0, z1, y, trim, deck=CEMENT):
    m.box(x0 - .25, y, z0 - .25, x1 + .25, y + .2, z1 + .25, trim); m.box(x0 - .1, y + .2, z0 - .1, x1 + .1, y + .38, z1 + .1, mix(trim, .85)); m.box(x0, y + .381, z0, x1, y + .39, z1, deck)

def shed(m, x0, x1, z0, z1, y, posts, col='#77756c'):
    # thin metal canopy on posts, ribs running front to back, sloping down to the front
    q = [(x0, y - .12, z1), (x1, y - .12, z1), (x1, y + .12, z0), (x0, y + .12, z0)]; m.quad(*q, col); m.quad(*q[::-1], mix(col, .7))
    n = int((x1 - x0) / .35)
    for i in range(n + 1): x = x0 + (x1 - x0) * i / n; m.beam((x, y + .15, z0), (x, y - .09, z1), .05, mix(col, 1.15), .05)
    m.box(x0 - .03, y - .26, z1 - .06, x1 + .03, y - .1, z1 + .02, mix(col, .75))
    for x, z in posts: m.rod((x, .1, z), (x, y - .1, z), .055, '#55595a', k=8); m.box(x - .1, .1, z - .1, x + .1, .3, z + .1, '#8f8a80')

def station():
    m = Mesh(); f, b = 1.0, -3.4; pad(m, 14.4, 9.2, 3.2)
    wall, trim, frame, slate = '#b7ab8c', '#a9a089', '#4f5550', '#6c6a64'
    m.box(-6.6, -1, b - .06, 6.6, .45, f + .06, '#8f8a80')
    # wings, one storey with flat roofs
    for s in (-1, 1):
        x0, x1 = sorted((s * 3.0, s * 6.5))
        block(m, x0, x1, .45, 3.3, b + .5, f - .4, wall, .42, .22, seed=5 + s); slab_roof(m, x0, x1, b + .5, f - .4, 3.3, trim)
        for x in (s * 4.0, s * 5.6): tall_window(m, x - .45, x + .45, 1.35, 2.55, f - .4, frame, 3); m.box(x - .6, 2.75, f - .4, x + .6, 2.83, f - .05, trim)
        for z in (-2.0, -.5):
            sub = Mesh(); tall_window(sub, -.4, .4, 1.35, 2.55, 0, frame, 2); put(m, sub, 90 * s, s * 6.5, 0, z)
    m.box(-4.95, .45, f - .4, -4.65, 2.6, f - .34, '#6a5140')
    # centre hall, two storeys, gable to the front
    block(m, -3.0, 3.0, .45, 6.0, b, f, wall, .42, .22, seed=2)
    for x in (-3.0, -2.1, 2.1, 3.0): m.box(x - .13, .45, f, x + .13, 5.9, f + .12, trim)
    m.box(-3.15, 3.55, b - .1, 3.15, 3.72, f + .18, trim)
    for x in (-1.3, 0, 1.3): tall_window(m, x - .56, x + .56, 3.95, 5.55, f, frame, 2)
    # gable and pitched tile roof, ridge front to back
    za, zb = b - .25, f + .25; ye, yr, hw = 6.0, 7.75, 3.35
    for z, s in ((f + .02, 1), (b - .02, -1)):
        t = [(-3.0, ye, z), (3.0, ye, z), (0, yr - .18, z)]; m.tri(*(t if s > 0 else t[::-1]), wall)
    for s in (-1, 1):
        q = [(s * hw, ye - .05, zb), (s * hw, ye - .05, za), (0, yr, za), (0, yr, zb)]
        if s < 0: q = q[::-1]
        m.quad(*q, slate); m.quad(*q[::-1], mix(slate, .7))
        for i in range(1, 8):
            k = i / 8; x, y = s * hw * (1 - k), ye - .05 + (yr - ye + .05) * k; m.beam((x, y + .03, za), (x, y + .03, zb), .06, mix(slate, .82), .035, up=(0, 1, 0))
        for i in range(17): z = za + (zb - za) * i / 16; m.beam((s * hw, ye - .02, z), (0, yr + .03, z), .045, mix(slate, 1.12), .04, up=(0, 0, 1))
        for z in (za, zb): m.beam((s * (hw + .03), ye - .09, z), (0, yr - .02, z), .16, trim, .1, up=(0, 0, 1))
    m.beam((0, yr + .06, za - .05), (0, yr + .06, zb + .05), .24, mix(slate, .75), .16); m.box(-.14, yr, zb - .1, .14, yr + .32, zb + .08, mix(slate, .75))
    for s in (-1, 1): m.box(min(s * 3.3, s * 1.0), 5.9, f, max(s * 3.3, s * 1.0), 6.05, f + .2, trim)
    clock(m, 0, 6.6, .5, f + .06)
    # entrance: glass doors, metal canopy on posts, wide steps and a ramp rail
    rect(m, -2.0, .45, 2.0, 2.65, f + .012, '#3d4a50')
    for i in range(7): x = -2.0 + i * 4.0 / 6; m.box(x - .035, .45, f, x + .035, 2.65, f + .08, DARK)
    for y in (2.15, 2.65): m.box(-2.0, y - .04, f, 2.0, y + .04, f + .09, DARK)
    shed(m, -3.5, 3.5, f + .05, 2.75, 3.15, [(x, 2.6) for x in (-3.3, -1.3, 1.3, 3.3)])
    m.box(-3.4, .1, f, 3.4, .45, 2.8, GRANITE); steps(m, -3.0, 3.0, 2.8, 2, .12, .32)
    rail(m, (3.5, .1, 2.4), (6.3, .1, 2.4), .8, '#55595a'); rail(m, (3.5, .1, 1.9), (6.3, .1, 1.9), .8, '#55595a')
    # platform canopies reaching out behind the wings
    for s in (-1, 1):
        x0, x1 = sorted((s * 4.6, s * 7.0))
        shed(m, x0, x1, b - .9, b + 1.1, 3.95, [(s * 6.85, b - .8), (s * 6.85, b + .6)])
        for i in range(7): x = x0 + (x1 - x0) * i / 6; m.rod((x, 3.9, b - .9), (x, 4.35, b - .9), .02, DARK, k=4)
        m.beam((x0, 4.35, b - .9), (x1, 4.35, b - .9), .05, DARK)
    roof_kit(m, 3.69, [(-5.0, -.9)], (5.2, -1.2)); aircon(m, -6.5, 2.0, -1.3, -1); aircon(m, 6.5, 2.0, -1.3, 1)
    back_windows(m, b, (-1.8, 0, 1.8), 1.3, 2.8, 1.1); back_windows(m, b, (-1.8, 0, 1.8), 3.95, 5.4, 1.1); back_windows(m, b + .5, (-5.2, 5.2), 1.3, 2.6, .9)
    for x in (-2.6, 2.6): pipe(m, x, f + .2, .45, 3.3)
    for x in (-6.7, 6.7): m.rod((x, .1, 2.9), (x, .7, 2.9), .14, '#8f8a80', k=8)
    return m

# ---------------------------------------------------------------- metro entrance
def metro():
    m = Mesh(); frame, glass, stone, H = '#4d565c', '#93b0b2', '#a9a296', .75
    pad(m, 6.4, 7.6, 2.9)
    for x0, x1, z0, z1 in ((-2.3, -1.75, -3.1, 1.5), (1.75, 2.3, -3.1, 1.5), (-1.75, 1.75, -3.1, -2.45)): block(m, x0, x1, .1, H, z0, z1, stone, .5, .24)
    m.box(-1.75, .1, -2.45, 1.75, .11, 1.5, '#1d2024')
    # landing and front steps
    m.box(-1.75, .1, 1.0, 1.75, H, 1.5, GRANITE); steps(m, -1.75, 1.75, 1.5, 4, (H - .1) / 4, .24)
    # escalators on the left two thirds, stairs on the right, going down to the back
    for i in range(10):
        z1 = 1.0 - i * .33; y = H - (i + 1) * .062; k = 1 - i * .075
        m.box(.45, .1, z1 - .33, 1.7, y, z1, mix('#bcb7ab', k * (1, .9)[i % 2])); m.box(.45, y - .02, z1 - .07, 1.7, y + .008, z1, mix('#d9ae35', k))
        for x0, x1 in ((-1.55, -.95), (-.55, .05)): m.box(x0, .1, z1 - .33, x1, y, z1, mix('#70777b', k * (1, .78)[i % 2]))
    for x in (-1.65, -.85, -.65, .15):
        m.beam((x, H + .12, 1.0), (x, .28, -2.4), .1, SILVER, .36); m.beam((x, H + .36, 1.0), (x, .52, -2.4), .12, '#202326', .09)
        for y, z in ((H + .22, 1.0), (.38, -2.4)): m.rod((x - .06, y, z), (x + .06, y, z), .17, '#202326', k=10)
    for x in (.45, 1.68): m.beam((x, H + .85, 1.0), (x, .95, -2.3), .05, SILVER); m.rod((x, H, 1.0), (x, H + .85, 1.0), .025, SILVER, k=6)
    # walls: glass in a dark frame up to the roof
    arc = lambda x: 3.15 + .75 * (1 - (x / 2.55) ** 2)
    for s in (-1, 1):
        x = s * 2.02; top = arc(x) - .1
        for i in range(5):
            z0, z1 = -3.0 + i * .9, -3.0 + (i + 1) * .9
            q = [(x, H + .1, z0), (x, H + .1, z1), (x, top, z1), (x, top, z0)]; m.quad(*q, glass); m.quad(*q[::-1], glass)
        for i in range(6): z = -3.0 + i * .9; m.box(x - .07, H, z - .045, x + .07, top + .05, z + .045, frame)
        for y in (H + .05, H + 1.15, top): m.box(x - .06, y - .05, -3.0, x + .06, y + .05, 1.5, frame)
        m.box(x - .13, H, 1.42, x + .13, top + .1, 1.68, frame)
        m.beam((x, 2.2, 1.6), (s * 2.6, arc(2.45) - .05, 2.15), .09, frame, .12)
        pipe(m, s * 2.42, 1.3, .1, 2.75)
    for i in range(6):
        x0, x1 = -2.02 + i * 4.04 / 6, -2.02 + (i + 1) * 4.04 / 6
        q = [(x0, H, -3.0), (x1, H, -3.0), (x1, arc(x1) - .05, -3.0), (x0, arc(x0) - .05, -3.0)]; m.quad(*q, glass); m.quad(*q[::-1], glass)
        m.box(x0 - .04, H, -3.05, x0 + .04, arc(x0) - .03, -2.95, frame)
    m.box(-2.02, H + 1.1, -3.06, 2.02, H + 1.2, -2.94, frame)
    # barrel roof: glass panes between curved ribs
    xs = np.linspace(-2.55, 2.55, 11); zs = np.linspace(-3.3, 2.15, 6)
    for x0, x1 in zip(xs, xs[1:]):
        for i, (z0, z1) in enumerate(zip(zs, zs[1:])):
            q = [(x0, arc(x0), z1), (x1, arc(x1), z1), (x1, arc(x1), z0), (x0, arc(x0), z0)]
            m.quad(*q, mix('#7f9da4', 1 + .05 * (i % 2))); m.quad(*q[::-1], '#b4c9cc')
        for z in zs: m.beam((x0, arc(x0) + .04, z), (x1, arc(x1) + .04, z), .11, frame, .1)
        m.beam((x0, arc(x0) - .14, 2.12), (x1, arc(x1) - .14, 2.12), .2, frame, .08)
    for x in (-2.55, -1.02, 1.02, 2.55): m.beam((x, arc(x) + .04, -3.34), (x, arc(x) + .04, 2.19), .12, frame, .1)
    # paving: tactile strip, rails, sign pylon
    for i in range(12): z = 2.5 + i * .11; m.box(-.35, .113, z, .35, .128, z + .08, '#d9ae35')
    for i in range(15): x = -2.6 + i * .35; m.box(x, .113, 3.35, x + .3, .126, 3.6, '#d9ae35')
    rail(m, (-2.75, .1, 1.4), (-2.75, .1, 3.2), .9, SILVER, .6); rail(m, (-2.75, .1, 1.4), (-2.05, .1, 1.4), .9, SILVER, .35)
    m.box(2.45, .1, 2.45, 2.95, .25, 2.75, frame); m.box(2.5, .25, 2.5, 2.9, 2.7, 2.7, '#d8dbd8'); m.box(2.48, 2.7, 2.48, 2.92, 2.8, 2.72, frame)
    for z, s in ((2.706, 1), (2.494, -1)):
        sub = Mesh(); rect(sub, -.16, 2.3, .16, 2.55, 0, '#2f5d8a'); rect(sub, -.16, 2.15, .16, 2.2, 0, RED); rect(sub, -.16, 2.07, .16, 2.12, 0, GOLD)
        for k in range(6): rect(sub, -.14, .7 + k * .2, .1 - .03 * (k % 3), .76 + k * .2, 0, '#8c9094')
        put(m, sub, 0 if s > 0 else 180, 2.7, 0, z)
    return m

# ---------------------------------------------------------------- police station
def shield(m, x, y, z, s=1.):
    """our own badge: a plain shield with a lighthouse-like diamond, no star or laurel"""
    def sh(k, zz, col): poly(m, [(x, y - .5 * k), (x + .36 * k, y - .2 * k), (x + .38 * k, y + .34 * k), (x, y + .44 * k), (x - .38 * k, y + .34 * k), (x - .36 * k, y - .2 * k)], zz, col)
    sh(s, z, SILVER); sh(s * .82, z + .005, '#3d4d63')
    poly(m, [(x, y - .24 * s), (x + .17 * s, y + .02 * s), (x, y + .28 * s), (x - .17 * s, y + .02 * s)], z + .01, GOLD); disc(m, x, y + .02 * s, .06 * s, z + .015, PAPER, 10)

def lightbar(m, x0, x1, y, z):
    m.box(x0, y, z - .12, x1, y + .06, z + .12, DARK); c = (x0 + x1) / 2
    m.box(x0 + .03, y + .06, z - .1, c - .02, y + .2, z + .1, '#d0392b'); m.box(c + .02, y + .06, z - .1, x1 - .03, y + .2, z + .1, '#2f62c4')

def police():
    m = Mesh(); f, b = .6, -3.4; pad(m, 11.0, 8.8, 2.6)
    m.box(-4.6, .1, b, 4.6, 5.6, f, TILEW); m.box(-4.65, -1, b - .05, 4.65, 1.0, f + .05, '#8f8a80')
    for y in (1.5, 2.0, 2.5, 3.5, 4.0, 4.5, 5.0):
        for s in (-1, 1): m.box(s * 4.6 - .008, y, b, s * 4.6 + .008, y + .015, f, '#cfccc3')
        m.box(-4.6, y, f, 4.6, y + .015, f + .006, '#cfccc3')
    m.box(-4.68, 2.95, b - .08, 4.68, 3.2, f + .1, '#8f8a80')
    m.box(-1.7, .1, f, 1.7, 6.3, f + .35, '#b9b4a8'); m.box(-1.8, 6.3, f - .1, 1.8, 6.45, f + .45, '#8f8a80'); shield(m, 0, 4.7, f + .36, 1.35)
    for x in (-1.55, 1.55): m.box(x - .14, .1, f + .35, x + .14, 6.3, f + .42, '#8f8a80')
    for y0, y1 in ((1.15, 2.5), (3.7, 5.0)):
        for s in (-1, 1):
            for x0 in (1.95, 3.25): put(m, window(min(s * x0, s * (x0 + 1.05)), y0, max(s * x0, s * (x0 + 1.05)), y1, 2), 0, 0, 0, f + .02)
    glazing(m, -1.0, 1.0, .14, 2.45, f + .37, 3)
    for x in (-.4, .4): m.box(x - .02, 1.0, f + .43, x + .02, 1.45, f + .47, SILVER)
    # entrance canopy with the light bar, steps, ramp
    m.box(-1.7, 2.75, f + .35, 1.7, 3.0, 2.15, TILEW); m.box(-1.72, 2.82, f + .35, 1.72, 2.92, 2.17, BLUE)
    for x in (-1.55, 1.55): m.rod((x, .1, 2.0), (x, 2.75, 2.0), .07, STEEL, k=8)
    lightbar(m, -.65, .65, 3.0, 1.95); steps(m, -1.3, 1.3, f + .35, 2, .1, .35)
    parapet(m, 4.65, b - .08, f + .1, 5.6, TILEW, '#8f8a80')
    for x in (-4.2, 4.2): lightbar(m, x - .28, x + .28, 6.2, f)
    roof_kit(m, 5.64, [(-3.0, -1.4), (-1.7, -2.3)], (-3.6, -2.4))
    # radio mast
    for u, v in ((-.3, -.3), (.3, -.3), (0, .3)): m.beam((2.9 + u, 5.64, -1.8 + v), (2.9 + u * .2, 8.6, -1.8 + v * .2), .045, DARK)
    for y in (6.3, 7.0, 7.7):
        k = 1 - (y - 5.64) / 2.96 * .8; P = [(2.9 + u * k, y, -1.8 + v * k) for u, v in ((-.3, -.3), (.3, -.3), (0, .3))]
        for i in range(3): m.beam(P[i], P[(i + 1) % 3], .03, DARK)
    m.rod((2.9, 8.5, -1.8), (2.9, 9.3, -1.8), .02, RED, k=5)
    for y in (7.6, 8.1): m.box(3.0, y, -1.85, 3.1, y + .35, -1.75, PAPER)
    side_windows(m, 4.6, (-2.4, -.8), 1.15, 2.5); side_windows(m, 4.6, (-2.4, -.8), 3.7, 5.0)
    back_windows(m, b, (-3.2, -1.1, 1.1, 3.2), 3.7, 5.0); back_windows(m, b, (-3.2, 3.2), 1.2, 2.5)
    m.box(-.6, .1, b - .05, .6, 2.3, b, '#5d6468'); aircon(m, -4.6, 2.3, -1.6, -1); aircon(m, 4.6, 2.3, -1.6, 1)
    # forecourt: parking bays, lamps, plain flag, bollards
    for x in (-5.2, -3.8, -2.4, 2.4, 3.8, 5.2): m.box(x - .05, .115, 2.0, x + .05, .125, 4.2, PAPER)
    for s in (-1, 1): m.box(min(s * 5.2, s * 2.4), .115, 1.95, max(s * 5.2, s * 2.4), .125, 2.05, PAPER); lamp(m, s * 5.1, .9, 3.2)
    for s in (-1, 1):
        for x in (s * 4.5, s * 3.1): m.box(x - .35, .12, 2.2, x + .35, .24, 2.38, '#d9b23a')
    m.rod((4.45, .1, 1.7), (4.45, 4.6, 1.7), .04, SILVER, k=8); m.ball((4.45, 4.65, 1.7), .07, GOLD, 8, 4)
    for z, s in ((1.7, 1), (1.699, -1)):
        q = [(4.49, 3.85, z), (5.4, 3.85, z), (5.4, 4.5, z), (4.49, 4.5, z)]; m.quad(*(q if s > 0 else q[::-1]), '#2f6470')
    disc(m, 4.95, 4.17, .17, 1.706, PAPER, 14)
    for x in (-1.75, 1.75): pot(m, x * 1.15, f + .5, .2, .4)
    return m

# ---------------------------------------------------------------- fire station
def shutter(m, x0, x1, y1, z, drop):
    # garage bay: dark inside, red roller shutter pulled `drop` metres down
    rect(m, x0, .12, x1, y1, z + .012, '#2b2d2e')
    for k in range(3): rect(m, x0 + .2 + k * .55, .12, x0 + .55 + k * .55, 1.1 + .25 * (k % 2), z + .016, '#3b3f42')
    y = y1
    while y > y1 - drop: m.box(x0, max(y - .16, y1 - drop), z, x1, y, z + .07, '#a23b30'); m.box(x0, y - .03, z + .07, x1, y, z + .085, '#7e2c24'); y -= .17
    m.box(x0, y1 - drop - .07, z, x1, y1 - drop, z + .1, DARK); m.box(x0 - .02, y1, z, x1 + .02, y1 + .22, z + .16, '#8c2c22')

def fire():
    m = Mesh(); f, b = .8, -3.6; pad(m, 11.6, 9.4, 1.0)
    brick, conc, trim = '#94594a', '#a6a196', '#bab4a6'; x0, x1 = -5.2, 2.7; fy = 3.9; h = 9.3
    m.box(x0 - .06, -1, b - .06, x1 + .06, .12, f + .06, '#8f8a80')
    block(m, x0, x1, .12, h, b, f, brick, .62, .26, faces='blr')
    block(m, x0, x1, fy, h, f - .1, f, brick, .62, .26, faces='f', seed=4)
    # ground floor: three bays between concrete piers with warning stripes
    block(m, x0, x1, .12, fy, f - .1, f, conc, .5, .3, faces='f')
    for k, (a, c) in enumerate(((-4.85, -2.75), (-2.3, -.2), (.25, 2.35))): shutter(m, a, c, 2.95, f, (1.0, .7, 1.25)[k])
    for x in (-5.0, -2.52, .02, 2.52):
        block(m, x - .22, x + .22, .12, 3.2, f, f + .45, brick, .22, .15)
        for i in range(6): m.box(x - .235, .12 + i * .2, f - .005, x + .235, .32 + i * .2, f + .465, ('#d9ae35', '#2b2d2e')[i % 2])
    # sign band, left blank
    m.box(x0 - .1, 3.2, b - .1, x1 + .1, 3.95, f + .55, trim); rect(m, -3.6, 3.32, 1.1, 3.83, f + .556, '#8d877a'); rect(m, -3.53, 3.39, 1.03, 3.76, f + .562, PAPER)
    # two floors of rooms behind balconies
    for y in (4.2, 6.6):
        for x in (-4.3, -2.85, -1.25, .2, 1.75):
            put(m, window(-.5, y + .55, .5, y + 1.75, 2, trim), 0, x, 0, f + .02)
        for a, c in ((-5.0, -2.15), (.95, 2.55)):
            block(m, a, c, y - .12, y + .72, f, f + .6, conc, .3, .18); m.box(a - .05, y + .72, f, c + .05, y + .8, f + .66, trim)
        for x in (-1.5, -.1): ac(m, x, y, f + .02)
        for x in (-4.3, 1.75): ac(m, x, y + 1.85, f + .02)
        rail(m, (-2.15, y - .05, f + .4), (.95, y - .05, f + .4), .6); m.box(-2.2, y - .15, f, 1.0, y - .05, f + .45, trim)
    for x in (x0 + .12, -2.15, .95, x1 - .12): m.box(x - .12, fy, f, x + .12, h, f + .14, mix(brick, 1.08))
    m.box(x0 - .1, 6.2, b - .08, x1 + .08, 6.34, f + .16, trim); m.box(x0 - .14, h, b - .14, x1 + .1, h + .2, f + .2, trim)
    m.box(x0, h + .201, b, x1, h + .21, f, CEMENT)
    rail(m, (x0, h + .2, f + .05), (x1, h + .2, f + .05), .7); rail(m, (x0, h + .2, b), (x1, h + .2, b), .7); rail(m, (x0, h + .2, b), (x0, h + .2, f), .7)
    # roof: stair house, plant, tank, aerial
    block(m, -5.0, -3.7, h + .2, h + 1.25, -3.3, -1.7, conc, .4, .25); m.box(-5.08, h + 1.25, -3.38, -3.62, h + 1.35, -1.62, trim)
    roof_kit(m, h + .21, [(-2.4, -1.0), (-1.3, -1.0)], (.8, -2.4)); m.rod((-4.4, h + 1.35, -2.5), (-4.4, h + 2.4, -2.5), .025, DARK, k=4)
    # training tower at the right: open concrete floors with stairs
    tx0, tx1, tz0, tz1 = 2.75, 5.05, -2.4, .5; step = 2.35; top = .12 + step * 5
    for x in (tx0 + .14, tx1 - .14):
        for z in (tz0 + .14, tz1 - .14): m.box(x - .14, .12, z - .14, x + .14, top, z + .14, conc)
    block(m, tx0, tx1, .12, top, tz0, tz0 + .15, mix(conc, .92), .6, .4)
    block(m, tx1 - .12, tx1, .12, 2.6, tz0, tz1, conc, .5, .3)
    for k in range(1, 6):
        y = .12 + k * step
        m.box(tx0 - .06, y - .18, tz0 - .06, tx1 + .06, y, tz1 + .06, trim)
        if k < 5:
            rail(m, (tx0, y, tz1 - .08), (tx1, y, tz1 - .08), .8, '#6f7476', .35); rail(m, (tx1 - .08, y, tz0), (tx1 - .08, y, tz1), .8, '#6f7476', .5)
    for k in range(5):
        y = .12 + k * step; a, c = (tx0 + .3, tx1 - .3) if k % 2 == 0 else (tx1 - .3, tx0 + .3)
        m.beam((a, y, -.7), (c, y + step - .18, -.7), .7, '#8f8b82', .16, up=(0, 0, 1))
        m.beam((a, y + .85, -.33), (c, y + step + .67, -.33), .05, '#55595a', .05)
    rail(m, (tx0, top, tz1), (tx1, top, tz1), .85, '#6f7476', .35); rail(m, (tx0, top, tz0), (tx1, top, tz0), .85, '#6f7476', .35); rail(m, (tx1, top, tz0), (tx1, top, tz1), .85, '#6f7476', .5); rail(m, (tx0, top, tz0), (tx0, top, tz1), .85, '#6f7476', .5)
    m.rod((4.6, top, -2.0), (4.6, top + 1.5, -2.0), .025, DARK, k=4)
    # sides and back, pipes
    for y0, y1 in ((1.3, 2.6), (4.75, 5.95), (7.15, 8.35)):
        for z in (-2.5, -.7):
            put(m, window(-.45, y0, .45, y1, 2, trim), -90, x0 - .03, 0, z)
        put(m, window(-.45, y0, .45, y1, 2, trim), 180, -3.6, 0, b - .03); put(m, window(-.45, y0, .45, y1, 2, trim), 180, -1.2, 0, b - .03); put(m, window(-.45, y0, .45, y1, 2, trim), 180, 1.2, 0, b - .03)
    pipe(m, x0 - .08, f - .3, .12, 8.8); aircon(m, -5.2, 5.0, -1.6, -1)
    # apron with yellow lane lines, hose reel
    m.box(-5.1, .113, 1.0, 2.65, .122, 4.6, '#8c8b86')
    for x in (-4.85, -2.52, .02, 2.45): m.box(x - .05, .123, 1.3, x + .05, .13, 4.5, '#d9ae35')
    for a, c in ((-4.4, -2.95), (-1.9, -.45), (.6, 2.0)): m.box(a, .123, 3.9, c, .13, 4.0, '#d9ae35')
    m.rod((3.3, .65, .62), (3.3, .65, .8), .38, '#2b2d2e', k=12); m.rod((3.3, .65, .78), (3.3, .65, .82), .14, RED, k=10)
    put(m, window(-.3, .5, .3, 1.6, 1, trim), 0, 4.4, 0, tz1 + .02)
    return m

MODELS = [(post_office, '郵局', {'vehicles/scooter': [[2.45, .11, 2.45, 80]]}),
          (bank, '銀行', {'street/bench_park': [[3.3, .11, 2.6, 0]]}),
          (station, '火車站', {'street/bench_park': [[x, .11, 3.6, 0] for x in (-5.9, -4.2, 4.2, 5.9)]}),
          (metro, '捷運出入口', {}),
          (police, '派出所', {'vehicles/scooter': [[x, .12, 3.1, 180] for x in (-4.5, -3.1, 3.1, 4.5)]}),
          (fire, '消防隊', {})]
NAMES = {post_office: 'post_office', bank: 'bank', station: 'train_station', metro: 'metro_entrance', police: 'police_station', fire: 'fire_station'}

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    cat = ix['categories'].setdefault('civic', {'zh': '公共建築', 'items': {}})
    for fn, zh, sockets in MODELS:
        item = {'zh': zh, **fn().save('civic', NAMES[fn])}
        if sockets: item['sockets'] = sockets
        cat['items'][NAMES[fn]] = item; print(NAMES[fn], item['tris'], item['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
