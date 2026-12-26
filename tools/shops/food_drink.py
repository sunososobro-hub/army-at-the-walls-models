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

def drink():
    m = Mesh(); shell(m, CREAM, WHITE, TILE)
    board(m, '#2f6b4f', DWOOD)
    for x, t in ((-1.7, '#c98d4e'), (0, '#8a5a36'), (1.7, '#d9a13b')): cup(m, x, 2.92, .95, 1.825, t, x != 1.7)
    for x, y, a in ((-2.75, 3.3, .6), (-.85, 3.55, -.5), (.85, 3.1, .5), (2.75, 3.35, -.7), (-2.45, 3.05, -.4), (2.45, 3.62, .4)):
        oval(m, x, y, .24, .1, 1.826, '#9cc25a', 10, a)
    side_sign(m, '#2f6b4f', '#c98d4e')
    # counter across the front: wooden slats, stone top
    m.box(-2.95, .1, .75, 1.55, 1.05, 1.25, WOOD)
    for k in range(18): x = -2.9 + k * .25; m.box(x, .18, 1.25, x + .07, .95, 1.275, DWOOD)
    m.box(-3.0, 1.05, .7, 1.6, 1.15, 1.38, STONE)
    m.box(-2.6, 1.15, .95, -2.25, 1.45, 1.2, DARK); m.box(-2.57, 1.3, 1.2, -2.28, 1.42, 1.22, '#8fd0c0')      # till
    for k in range(4): x = -.55 + k * .3; m.rod((x, 1.15, 1.05), (x, 1.42, 1.05), .09, PAPER, .11, 8)
    m.rod((1.15, 1.15, 1.0), (1.15, 1.5, 1.0), .14, STEEL, k=10); m.rod((1.15, 1.5, 1.0), (1.15, 1.56, 1.0), .16, DARK, k=10)
    # back bar: tea urns, sealing machine, shelf of jars, menu
    m.box(-3.0, .1, -2.35, 1.7, .95, -1.75, STEEL); m.box(-3.05, .95, -2.38, 1.75, 1.02, -1.7, '#c3c8ca')
    for x in (-2.55, -1.95, -1.35): m.rod((x, 1.02, -2.05), (x, 1.68, -2.05), .24, STEEL, k=12); m.rod((x, 1.68, -2.05), (x, 1.76, -2.05), .26, DARK, k=12); m.box(x - .03, 1.1, -1.82, x + .03, 1.18, -1.74, DARK)
    m.box(-.6, 1.02, -2.3, .1, 1.75, -1.8, '#b8433a'); m.box(-.5, 1.2, -1.8, 0, 1.5, -1.76, DARK)
    for k in range(5): x = .35 + k * .27; m.rod((x, 1.02, -2.05), (x, 1.34, -2.05), .1, ('#c98d4e', '#8a5a36', '#d9a13b', '#7a9a44', '#e3d3ae')[k], k=8)
    menu(m, -2.3, 1.82, .9, 2.46, -2.33)
    m.box(2.05, .1, -2.4, 2.9, 2.2, -2.3, DWOOD); m.box(2.7, 1.1, -2.3, 2.76, 1.18, -2.26, STEEL)             # back door
    lamps(m, (-1.6, 1.0))
    return m

def breakfast():
    m = Mesh(); shell(m, WHITE, CREAM, '#8d948c')
    board(m, '#e2a32b', '#b23a2c')
    for x in (-2.95, 2.95): poly(m, [(x - .3, 2.75), (x + .1, 2.75), (x + .3, 3.85), (x - .1, 3.85)], 1.824, '#b23a2c')
    # fried egg, sandwich, cup of soy milk
    for x, y, r in ((-1.75, 3.3, .34), (-1.98, 3.2, .2), (-1.52, 3.44, .2), (-1.55, 3.14, .17)): oval(m, x, y, r * 1.15, r, 1.826 + r * .004, PAPER)
    oval(m, -1.73, 3.31, .15, .15, 1.834, '#f29b1d')
    for y, h, c in ((3.02, .13, '#d9a35c'), (3.15, .06, '#6f9b3c'), (3.21, .06, '#c9483a'), (3.27, .07, '#f4cf4a'), (3.34, .2, '#e8bd7c')): poly(m, [(-.45, y), (.45, y), (.45 - (.08 if y > 3.3 else 0), y + h), (-.45 + (.08 if y > 3.3 else 0), y + h)], 1.828, c)
    poly(m, [(1.5, 3.02), (1.95, 3.02), (2.02, 3.45), (1.43, 3.45)], 1.826, PAPER); oval(m, 2.06, 3.25, .12, .13, 1.825, PAPER); oval(m, 2.05, 3.25, .06, .07, 1.827, '#e2a32b')
    for x in (1.6, 1.8): poly(m, [(x, 3.52), (x + .06, 3.52), (x + .1, 3.72), (x + .04, 3.72)], 1.828, PAPER)
    side_sign(m, '#b23a2c', '#f29b1d')
    # griddle station in front, left; hood above
    m.box(-2.95, .1, .55, -.35, .92, 1.3, STEEL); m.box(-3.0, .92, .5, -.3, .99, 1.38, '#c3c8ca')
    m.box(-2.75, .99, .62, -1.35, 1.05, 1.22, DARK)
    for x, z in ((-2.5, .8), (-2.15, 1.02), (-1.75, .78)): m.rod((x, 1.05, z), (x, 1.075, z), .12, PAPER, k=10); m.rod((x, 1.075, z), (x, 1.095, z), .045, '#f29b1d', k=8)
    for k in range(3): x = -1.15 + k * .25; m.box(x, .99, .7, x + .19, 1.14 + .05 * (k % 2), 1.1, ('#d9a35c', '#e8bd7c', '#c9483a')[k])
    for x in (-2.85, -1.6, -.45): m.box(x - .02, .2, 1.3, x + .02, .82, 1.32, FRAME)
    for a, b in zip([(-2.85, 2.1, .5), (-1.15, 2.1, .5), (-1.15, 2.1, 1.38), (-2.85, 2.1, 1.38)], [(-1.15, 2.1, .5), (-1.15, 2.1, 1.38), (-2.85, 2.1, 1.38), (-2.85, 2.1, .5)]):
        t = lambda p: (-2.0 + (p[0] + 2.0) * .65, 2.45, .94 + (p[2] - .94) * .65); m.quad(b, a, t(a), t(b), STEEL); m.quad(a, b, t(b), t(a), '#7f8588')
    m.box(-2.9, 2.06, .46, -1.1, 2.1, 1.42, STEEL); m.rod((-2.0, 2.45, .94), (-2.0, 3.3, .94), .17, STEEL, k=10)
    # drink barrels on a back counter, menu, fridge
    m.box(-.6, .1, -2.35, 1.7, .9, -1.75, WOOD); m.box(-.65, .9, -2.38, 1.75, .97, -1.7, STONE)
    for x, c in ((-.2, '#8a5a36'), (.45, '#e3d3ae'), (1.1, '#a5522f')): m.rod((x, .97, -2.05), (x, 1.55, -2.05), .25, c, k=12); m.rod((x, 1.55, -2.05), (x, 1.64, -2.05), .27, DARK, k=12)
    m.box(2.05, .1, -2.4, 2.95, 2.05, -1.8, WHITE); m.box(2.13, .35, -1.8, 2.87, 1.9, -1.78, '#5b7f8a'); m.box(2.16, .9, -1.78, 2.84, .93, -1.77, STEEL); m.box(2.16, 1.4, -1.78, 2.84, 1.43, -1.77, STEEL)
    menu(m, -.5, 1.75, 1.75, 2.48, -2.33); menu(m, -2.9, 1.7, -1.1, 2.4, -2.33)
    lamps(m, (-.4, 1.8))
    return m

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

def coffee():
    m = Mesh(); shell(m, BEIGE, '#c8a67e', '#8a8378', front=1.3)
    # window wall: frames only, the room behind shows through; half-height tiled sill, door in the middle-right
    for x0, x1 in ((-2.95, .2), (1.6, 2.95)):
        m.box(x0, .1, 1.05, x1, .62, 1.3, '#6f4a36'); m.box(x0, .62, 1.02, x1, .69, 1.36, STONE)
        m.box(x0, 2.28, 1.12, x1, 2.34, 1.2, FRAME)
        n = max(1, round((x1 - x0) / 1.05))
        for i in range(n + 1): x = x0 + (x1 - x0) * i / n; m.box(x - .035, .69, 1.12, x + .035, 2.65, 1.2, FRAME)
    m.box(-2.95, 2.65, 1.05, 2.95, 3.3, 1.3, BEIGE)
    for x in (.2, .9, 1.6): m.box(x - .04, .1, 1.12, x + .04, 2.65, 1.22, DWOOD)
    for y in (.1, .55, 2.3): m.box(.2, y, 1.12, 1.6, y + (.45 if y == .1 else .08), 1.2, DWOOD)
    for x in (.8, 1.0): m.box(x - .02, 1.05, 1.22, x + .02, 1.4, 1.26, '#c9a44c')
    # a window in the right side wall, and a wall lamp on each pier
    m.box(3.4, .95, -1.85, 3.43, 2.35, .35, '#3f5a60')
    for y in (.95, 1.95, 2.35): m.box(3.4, y - .04, -1.89, 3.47, y + .04, .39, DWOOD)
    for z in (-1.85, -.75, .35): m.box(3.4, .95, z - .04, 3.47, 2.35, z + .04, DWOOD)
    for x in (-3.2, 3.2): m.box(x - .09, 1.75, 1.4, x + .09, 2.02, 1.5, '#ffe3a0'); m.box(x - .12, 2.02, 1.4, x + .12, 2.07, 1.52, FRAME)
    # inside: counter with the espresso machine, shelves, a bench and table
    m.box(.3, .1, -1.55, 2.9, 1.05, -.95, DWOOD); m.box(.25, 1.05, -1.6, 2.95, 1.12, -.9, WOOD)
    m.box(1.7, 1.12, -1.45, 2.45, 1.55, -1.05, STEEL); m.box(1.65, 1.55, -1.48, 2.5, 1.62, -1.02, DARK)
    for x in (1.9, 2.25): m.box(x - .05, 1.28, -1.05, x + .05, 1.38, -.98, DARK); m.rod((x, 1.12, -1.0), (x, 1.22, -1.0), .05, PAPER, k=8)
    m.rod((.75, 1.12, -1.25), (.75, 1.45, -1.25), .12, DARK, .15, 8)
    for y in (1.75, 2.25):
        m.box(.4, y, -2.38, 2.8, y + .05, -2.18, DWOOD)
        for k in range(8): x = .52 + k * .29; m.rod((x, y + .05, -2.28), (x, y + .27, -2.28), .075, (PAPER, '#8a3b2e', '#40645a', '#c9a44c')[(k + int(y)) % 4], k=7)
    menu(m, -2.7, 1.65, -.6, 2.45, -2.33)
    m.box(-3.2, .1, -2.35, -.7, .5, -1.85, '#6d7f5e'); m.box(-3.2, .5, -2.4, -.7, 1.15, -2.2, '#6d7f5e')
    for x in (-2.5, -1.3): m.rod((x, .1, -1.35), (x, .72, -1.35), .04, FRAME, k=6); m.rod((x, .72, -1.35), (x, .77, -1.35), .33, WOOD, k=12)
    lamps(m, (-1.7, 1.4), -.3)
    # striped awning, both faces, with a valance
    n = 16
    for i in range(n):
        x0, x1 = -3.1 + 6.2 * i / n, -3.1 + 6.2 * (i + 1) / n; col = '#8e3b32' if i % 2 == 0 else '#eadfc4'
        a, b, c, d = (x0, 2.32, 2.2), (x1, 2.32, 2.2), (x1, 2.78, 1.32), (x0, 2.78, 1.32)
        m.quad(a, b, c, d, col); m.quad(b, a, d, c, col)
        e, f = (x0, 2.17, 2.2), (x1, 2.17, 2.2); m.quad(e, f, b, a, col); m.quad(f, e, a, b, col)
    for x in (-3.1, 3.1): m.tri((x, 2.32, 2.2), (x, 2.78, 1.32), (x, 2.32, 1.32), '#8e3b32'); m.tri((x, 2.32, 2.2), (x, 2.32, 1.32), (x, 2.78, 1.32), '#8e3b32')
    board(m, '#4a3327', '#c9a44c', 2.87, 3.87, 1.6 + .2)
    cup_y = 3.12
    poly(m, [(-.24, cup_y), (.24, cup_y), (.34, cup_y + .42), (-.34, cup_y + .42)], 1.806, PAPER)
    oval(m, .36, cup_y + .24, .15, .14, 1.804, PAPER); oval(m, .36, cup_y + .24, .08, .07, 1.808, '#4a3327'); rect(m, -.45, cup_y - .09, .45, cup_y - .03, 1.806, PAPER)
    for x in (-.12, .09): poly(m, [(x, 3.58), (x + .06, 3.58), (x + .12, 3.78), (x + .06, 3.78)], 1.806, PAPER)
    for x, y, a in ((-2.6, 3.4, .7), (-1.85, 3.2, -.6), (-1.15, 3.52, .4), (1.15, 3.2, -.5), (1.85, 3.52, .8), (2.6, 3.34, -.3)):
        oval(m, x, y, .2, .14, 1.806, '#b98552', 12, a); m.beam((x - .15 * math.cos(a), y - .15 * math.sin(a), 1.808), (x + .15 * math.cos(a), y + .15 * math.sin(a), 1.808), .022, '#4a3327', .006, up=(0, 0, 1))
    side_sign(m, '#4a3327', '#8a5a36')
    # terrace: one round table with two chairs, planters and pots
    m.rod((-1.75, .11, 2.3), (-1.75, .14, 2.3), .2, FRAME, k=10); m.rod((-1.75, .14, 2.3), (-1.75, .78, 2.3), .035, FRAME, k=6); m.rod((-1.75, .78, 2.3), (-1.75, .82, 2.3), .36, WOOD, k=14)
    chair(m, -2.45, 2.3, -math.pi / 2); chair(m, -1.05, 2.3, math.pi / 2)
    for x0 in (1.75,):
        m.box(x0, .1, 1.45, x0 + 1.15, .48, 1.8, DWOOD)
        for i in range(5): m.ball((x0 + .14 + i * .22, .62, 1.62), .17, (LEAF, '#659647')[i % 2], 7, 4, 1., .35, i + 3)
    pot(m, -.05, 1.55); pot(m, 3.25, 1.85, .2, .4)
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
