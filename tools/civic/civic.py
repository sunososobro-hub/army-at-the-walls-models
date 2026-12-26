"""Public buildings: styles/taiwan/lowpoly/civic/ (post office, bank, train station, metro entrance, police station, fire station).
  python3 tools/civic/civic.py        needs numpy
Same rules as tools/shops: one mesh, vertex colours, no texture, no lettering, emblems are our own plain shapes. Metres, origin at the middle of the
plot, ground at y = 0, front +z, plinth down to y = -1. Loose things (scooter, bench) are not in the file: index.json "sockets" says where they go."""
import json, math, os, sys
for d in ('street', 'shops'): sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d))
import numpy as np
from build import Mesh, OUT
from food_drink import poly, oval, rect, pot, WHITE, CREAM, BEIGE, STONE, CEMENT, FLOOR, STEEL, DARK, FRAME, WOOD, DWOOD, PAPER, LEAF
from meals_retail import glazing, parapet, aircon, GLASS, SILVER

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

# ---------------------------------------------------------------- post office
def envelope(m, x, y, z, w=1.0, h=.62):
    rect(m, x - w / 2, y - h / 2, x + w / 2, y + h / 2, z, PAPER)
    for a, b in (((-w / 2, h / 2), (0, -.02)), ((w / 2, h / 2), (0, -.02)), ((-w / 2, -h / 2), (-.12, .06)), ((w / 2, -h / 2), (.12, .06))):
        m.beam((x + a[0], y + a[1], z + .006), (x + b[0], y + b[1], z + .006), .04, DARK, .004, up=(0, 0, 1))

def parcel(m, x, y, z):
    poly(m, [(x - .38, y - .31), (x + .2, y - .31), (x + .2, y + .17), (x - .38, y + .17)], z, '#c08a52')
    poly(m, [(x - .38, y + .17), (x + .2, y + .17), (x + .4, y + .33), (x - .18, y + .33)], z, '#d9a86c')
    poly(m, [(x + .2, y - .31), (x + .4, y - .14), (x + .4, y + .33), (x + .2, y + .17)], z, '#9a6b41')
    rect(m, x - .15, y - .31, x - .03, y + .17, z + .004, PAPER)

def mailbox(m, x, z, col):
    """our own street letter box: square body, rounded hood, two legs (not the real post colours)"""
    for u in (-.17, .17): m.box(x + u - .04, .1, z - .06, x + u + .04, .42, z + .06, DARK)
    m.box(x - .26, .42, z - .2, x + .26, 1.2, z + .2, col)
    m.rod((x - .27, 1.2, z), (x + .27, 1.2, z), .2, col, k=12)
    m.box(x - .16, 1.0, z + .2, x + .16, 1.07, z + .215, DARK); m.box(x - .15, .6, z + .2, x + .15, .86, z + .212, PAPER)

def post_office():
    m = Mesh(); f, b, h = .9, -2.6, 3.4; pad(m, 7.2, 5.6, 2.0)
    wall = '#ded5c2'
    m.box(-3.3, .1, b, 3.3, h, f, wall); m.box(-3.33, -1, b - .03, 3.33, .7, f + .02, WASH)
    # arcade: four tiled columns, beam, pent roof of clay tiles
    for x in (-3.2, -1.25, 1.25, 3.2):
        m.box(x - .18, .1, 1.7, x + .18, 2.75, 2.06, TERRA); m.box(x - .24, .1, 1.66, x + .24, .6, 2.12, WASH); m.box(x - .23, 2.55, 1.67, x + .23, 2.75, 2.11, TRIM)
        for y in (1.0, 1.45, 1.9, 2.3): m.box(x - .185, y, 1.695, x + .185, y + .025, 2.065, MORTAR)
    m.box(-3.45, 2.75, 1.66, 3.45, 3.05, 2.1, TRIM)
    for s in (-1, 1): m.box(s * 3.2 - .12, 2.75, f, s * 3.2 + .12, 3.0, 1.7, TRIM)
    hi, lo = (3.75, .9), (3.05, 2.45)
    for c in ((((-3.55, lo[0], lo[1]), (3.55, lo[0], lo[1]), (3.55, hi[0], hi[1]), (-3.55, hi[0], hi[1]))),):
        m.quad(*c, TERRA); m.quad(*[(x, y - .06, z) for x, y, z in c[::-1]], DWOOD)
    for i in range(29): x = -3.5 + i * .25; m.beam((x, hi[0] + .03, hi[1]), (x, lo[0] + .03, lo[1]), .09, ('#b56a4c', '#a15a40')[i % 2], .07)
    m.box(-3.58, 2.97, 2.4, 3.58, 3.07, 2.5, '#8a4f3c')
    for x in (-3.55, 3.55): m.tri((x, 3.05, 2.45), (x, 3.05, .9), (x, 3.75, .9), wall); m.tri((x, 3.05, 2.45), (x, 3.75, .9), (x, 3.05, .9), wall)
    # front: two display windows with arched heads and a glass double door
    for x in (-2.25, 2.25): arch_window(m, x, .95, 2.0, .68, f, WASH, key=False)
    glazing(m, -.85, .85, .12, 2.5, f + .03, 2); m.box(-.98, 2.55, f, .98, 2.68, f + .12, WASH)
    for x in (-.14, .14): m.box(x - .02, 1.0, f + .09, x + .02, 1.45, f + .14, SILVER)
    # upper wall, parapet, sign with envelope and parcel
    m.box(-3.35, h, b - .05, 3.35, h + .5, f + .05, wall); parapet(m, 3.45, b - .08, f + .1, h + .5, wall, WASH)
    m.box(-2.0, 3.72, f + .12, 2.0, 4.85, f + .32, '#8a4f3c'); rect(m, -1.85, 3.85, 1.85, 4.72, f + .325, '#f1d79a')
    envelope(m, -.7, 4.28, f + .332); parcel(m, .75, 4.27, f + .332)
    for x, l in ((-1.55, .3), (-1.42, .22)):
        for y in (4.12, 4.3, 4.48): rect(m, x - l / 2, y, x + l / 2, y + .05, f + .333, TERRA)
    roof_kit(m, 3.94, [(2.3, -1.6)], (-2.3, -1.6))
    side_windows(m, 3.3, (-1.6, -.2), 1.1, 2.4, .85); back_windows(m, b, (-1.9,), 1.2, 2.3)
    m.box(1.0, .1, b - .05, 1.9, 2.2, b, DWOOD); aircon(m, -3.3, 2.5, -.9, -1); aircon(m, 3.3, 2.5, -.9, 1)
    mailbox(m, -2.55, 2.45, '#d39a2c'); mailbox(m, -1.85, 2.45, '#4d6470')
    pot(m, -3.3, 2.4); pot(m, 1.45, 1.45); pot(m, -1.45, 1.45)
    return m

# ---------------------------------------------------------------- bank
def column(m, x, z, y0, y1, r=.2):
    m.box(x - r - .09, y0, z - r - .09, x + r + .09, y0 + .14, z + r + .09, TRIM); m.rod((x, y0 + .14, z), (x, y0 + .24, z), r + .06, TRIM, k=12)
    m.rod((x, y0 + .24, z), (x, y1 - .24, z), r, TRIM, r * .86, 12, False)
    m.rod((x, y1 - .24, z), (x, y1 - .14, z), r * .86, TRIM, r + .07, 12); m.box(x - r - .1, y1 - .14, z - r - .1, x + r + .1, y1, z + r + .1, TRIM)

def coin_mark(m, x, y, z, s=1.):
    """our own emblem: a square-holed old coin"""
    disc(m, x, y, .34 * s, z, '#8a6d2f'); disc(m, x, y, .28 * s, z + .004, GOLD); rect(m, x - .1 * s, y - .1 * s, x + .1 * s, y + .1 * s, z + .008, '#8a6d2f')
    for dx, dy in ((0, .19), (0, -.19), (.19, 0), (-.19, 0)): rect(m, x + (dx - .03) * s, y + (dy - .03) * s, x + (dx + .03) * s, y + (dy + .03) * s, z + .009, '#8a6d2f')

def atm(m, x, z):
    m.box(x - .34, .1, z, x + .34, 1.65, z + .34, STEEL); m.box(x - .39, 1.65, z - .02, x + .39, 1.82, z + .44, '#3f6b62')
    rect(m, x - .22, 1.05, x + .22, 1.45, z + .345, '#24404a'); rect(m, x - .17, 1.2, x + .12, 1.26, z + .35, '#8fd0c0')
    m.box(x - .24, .82, z + .34, x + .24, .92, z + .44, SILVER); m.box(x - .14, .62, z + .34, x + .14, .66, z + .352, DARK)

def bank():
    m = Mesh(); f, b = 1.3, -3.2; pad(m, 9.2, 7.6, 2.8)
    wall, base = GRANITE, '#8d887e'; h = 4.7
    m.box(-4.2, .1, b, 4.2, h, f, wall); m.box(-4.27, -1, b - .07, 4.27, .85, f + .07, base)
    for y in (1.45, 2.05, 2.65, 3.25, 3.85):
        for s in (-1, 1): m.box(s * 4.2 - .02, y, b, s * 4.2 + .02, y + .03, f, '#aaa59a'); m.box(min(s * 4.2, s * 2.3), y, f, max(s * 4.2, s * 2.3), y + .03, f + .015, '#aaa59a')
    for x in (-4.1, -2.35, 2.35, 4.1): m.box(x - .2, .85, f, x + .2, 4.3, f + .12, TRIM); m.box(x - .26, 4.3, f, x + .26, 4.5, f + .18, TRIM)
    for x in (-3.22, 3.22): arch_window(m, x, 1.35, 3.25, .55, f)
    # entrance: platform, steps, four columns, entablature, pediment
    m.box(-2.25, .1, f, 2.25, .7, 2.35, wall); steps(m, -1.9, 1.9, 2.35, 4, .15, .25)
    for x in (-2.0, -.95, .95, 2.0): column(m, x, 2.05, .7, 4.25)
    m.box(-2.4, 4.25, f, 2.4, 4.7, 2.35, TRIM); m.box(-2.3, 4.45, 2.35, 2.3, 4.5, 2.37, base)
    gable(m, -2.45, 2.45, 4.78, 6.0, f, 2.33, wall, TRIM); coin_mark(m, 0, 5.22, 2.34)
    arch_window(m, 0, .7, 2.85, .68, f, TRIM, '#4a3327', bars=1, key=False)
    for x in (-.12, .12): m.box(x - .02, 1.5, f + .05, x + .02, 1.95, f + .12, GOLD)
    for x in (-1.48, 1.48): glazing(m, x - .28, x + .28, 1.3, 3.1, f + .03, 1); m.box(x - .36, 3.2, f, x + .36, 3.34, f + .14, TRIM)
    # cornice, parapet, plant
    m.box(-4.35, h - .2, b - .15, 4.35, h, f + .15, TRIM)
    for i in range(27): x = -4.2 + i * .32; m.box(x, h - .32, f + .02, x + .14, h - .2, f + .13, TRIM)
    parapet(m, 4.3, b - .1, f + .1, h, wall, TRIM); roof_kit(m, h + .04, [(-2.6, -1.9), (-1.3, -1.9), (2.6, -.6)])
    for x in (-4.3, 4.3): m.box(x - .12, h + .5, f - .1, x + .12, h + .85, f + .14, TRIM)
    for z in (-2.2, -.4):
        for s in (-1, 1):
            sub = Mesh(); arch_window(sub, 0, 1.35, 3.25, .5, 0); put(m, sub, 90 * s, s * 4.2, 0, z)
    back_windows(m, b, (-2.6, 0, 2.6), 1.6, 3.2, 1.1)
    atm(m, -3.6, f + .12); atm(m, -2.85, f + .12)
    for x in (-4.3, -1.6 - .7, 2.3, 4.3): bollard(m, x, 3.55)
    return m

# ---------------------------------------------------------------- train station
def train_icon(m, x, y, z, s=1.):
    """our own mark: a plain loco seen from the front"""
    poly(m, [(x - .2 * s, y - .16 * s), (x + .2 * s, y - .16 * s), (x + .2 * s, y + .16 * s), (x + .12 * s, y + .24 * s), (x - .12 * s, y + .24 * s), (x - .2 * s, y + .16 * s)], z, PAPER)
    rect(m, x - .14 * s, y + .02 * s, x + .14 * s, y + .14 * s, z + .004, DWOOD)
    for u in (-.1, .1): disc(m, x + u * s, y - .08 * s, .035 * s, z + .005, DWOOD, 8); m.beam((x + u * s, y - .16 * s, z + .002), (x + u * 2 * s, y - .28 * s, z + .002), .04 * s, PAPER, .004, up=(0, 0, 1))

def clock(m, x, y, r, z):
    disc(m, x, y, r + .12, z, TRIM); disc(m, x, y, r, z + .006, '#4a3327'); disc(m, x, y, r - .06, z + .01, PAPER)
    for i in range(12):
        a = i * math.pi / 6; m.beam((x + (r - .18) * math.sin(a), y + (r - .18) * math.cos(a), z + .015), (x + (r - .09) * math.sin(a), y + (r - .09) * math.cos(a), z + .015), .03, DARK, .004, up=(0, 0, 1))
    m.beam((x, y, z + .022), (x - r * .42, y + r * .25, z + .022), .055, DARK, .004, up=(0, 0, 1)); m.beam((x, y, z + .026), (x + r * .35, y + r * .58, z + .026), .035, DARK, .004, up=(0, 0, 1))

def hip_roof(m, x0, x1, z0, z1, y0, y1, col, inset):
    zc = (z0 + z1) / 2; a, b, c, d = (x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0); e, f = (x0 + inset, y1, zc), (x1 - inset, y1, zc)
    m.quad(a, b, f, e, col); m.quad(c, d, e, f, col); m.tri(b, c, f, col); m.tri(d, a, e, col)
    m.beam(e, f, .2, '#564f48', .14)
    for u, v in ((a, e), (d, e), (b, f), (c, f)): m.beam(u, v, .14, '#564f48', .1)

def bricklines(m, x0, x1, y0, y1, z, step=.3):
    y = y0 + step
    step *= 1.25
    while y < y1: m.box(x0, y, z - .02, x1, y + .022, z + .008, MORTAR); y += step

def station():
    m = Mesh(); f, b = 1.0, -3.6; pad(m, 14.4, 9.2, 3.0)
    m.box(-3.0, .1, b, 3.0, 6.0, f, BRICK); m.box(-3.07, -1, b - .07, 3.07, .9, f + .07, STONE)
    for s in (-1, 1):
        x0, x1 = sorted((s * 3.0, s * 6.6))
        m.box(x0, .1, b + .4, x1, 4.2, f - .4, BRICK); m.box(x0, -1, b + .33, x1 + .05 * (s > 0), .9, f - .33, STONE)
        bricklines(m, x0, x1, .9, 3.8, f - .4)
        for x in (s * 3.95, s * 5.45): arch_window(m, x, 1.25, 2.7, .5, f - .4)
        m.box(x0 - .1, 3.85, b + .3, x1 + .1, 4.05, f - .3, TRIM); parapet_w = (x0, x1)
        for q0, q1, z0, z1 in ((x0, x1, f - .55, f - .4), (x0, x1, b + .4, b + .55), (s * 6.45 - .075 + 0, s * 6.45 + .075, b + .55, f - .55)):
            m.box(min(q0, q1), 4.2, z0, max(q0, q1), 4.65, z1, BRICK); m.box(min(q0, q1) - .04, 4.65, z0 - .04, max(q0, q1) + .04, 4.77, z1 + .04, TRIM)
        m.box(x0, 4.2, b + .55, x1, 4.24, f - .55, CEMENT)
        for x in (s * 3.18, s * 6.5):                                                  # quoins on the wing corners
            for i in range(8): m.box(x - .14 - .05 * (i % 2), .95 + i * .36, f - .42, x + .14 + .05 * (i % 2), 1.17 + i * .36, f - .36, TRIM)
        for x in (s * 2.75, s * 6.5): m.box(x - .2, 4.77 if abs(x) > 4 else 6.0, f - .6 if abs(x) > 4 else f - .25, x + .2, 5.3 if abs(x) > 4 else 7.0, f - .3 if abs(x) > 4 else f + .12, TRIM)
        for z in (-2.3, -.7):
            sub = Mesh(); arch_window(sub, 0, 1.25, 2.7, .5, 0); put(m, sub, 90 * s, s * 6.6, 0, z)
    # centre block: great arched window, cornice, gable with the clock
    bricklines(m, -3.0, -2.2, .9, 5.6, f); bricklines(m, 2.2, 3.0, .9, 5.6, f)
    for s in (-1, 1):
        for i in range(14): m.box(s * 2.88 - .14 - .05 * (i % 2), .95 + i * .36, f - .02, s * 2.88 + .14 + .05 * (i % 2), 1.17 + i * .36, f + .06, TRIM)
    arch_window(m, 0, 3.35, 3.85, 1.85, f, k=18, bars=6)
    for a in (30, 60, 90, 120, 150): m.beam((0, 3.85, f + .06), (1.78 * math.cos(math.radians(a)), 3.85 + 1.78 * math.sin(math.radians(a)), f + .06), .05, FRAME, .04, up=(0, 0, 1))
    m.box(-3.15, 5.95, b - .12, 3.15, 6.22, f + .2, TRIM)
    gable(m, -2.3, 2.3, 6.25, 7.75, f - .4, f + .1, BRICK, TRIM); clock(m, 0, 6.82, .46, f + .11)
    hip_roof(m, -3.0, 3.0, b, f - .4, 6.22, 7.5, ROOF, 1.6)
    back_windows(m, b, (-1.8, 0, 1.8), 1.3, 3.0, 1.1); back_windows(m, b, (-1.8, 0, 1.8), 3.9, 5.3, 1.1)
    back_windows(m, b + .4, (-5.3, -4.0, 4.0, 5.3), 1.3, 3.0, .9)
    # doors and canopy
    for x in (-1.7, 0, 1.7): glazing(m, x - .68, x + .68, .14, 2.45, f + .03, 2); m.box(x - .8, 2.5, f, x + .8, 2.62, f + .1, TRIM)
    m.box(-3.3, 2.75, f, 3.3, 2.95, 2.55, '#5b4636'); m.box(-3.35, 2.95, f, 3.35, 3.05, 2.6, ROOF)
    for i in range(22): x = -3.3 + i * .3; m.box(x, 2.6, 2.5, x + .2, 2.75, 2.56, '#5b4636')
    for x in (-3.15, -.85, .85, 3.15): m.rod((x, .1, 2.35), (x, 2.75, 2.35), .065, DARK, k=8); m.box(x - .12, .1, 2.23, x + .12, .35, 2.47, DARK)
    m.box(-1.5, 3.05, 2.3, 1.5, 3.75, 2.5, '#5b4636'); rect(m, -1.38, 3.13, 1.38, 3.67, 2.505, '#8a5a36')
    train_icon(m, -.85, 3.42, 2.512, .95)
    for x in (-.35, .15, .65): poly(m, [(x, 3.28), (x + .28, 3.4), (x, 3.52), (x + .1, 3.4)], 2.512, PAPER)
    for x in (-3.9, 3.9, -6.3, 6.3): lamp(m, x, 2.2)
    for s in (-1, 1):
        for x in (s * 4.5, s * 5.9): m.box(x - .4, .1, .9, x + .4, .55, 1.3, WASH); m.ball((x, .72, 1.1), .3, LEAF, 6, 4, .8, .3, int(abs(x) * 3))
    return m

# ---------------------------------------------------------------- metro entrance
def metro():
    m = Mesh(); frame, glass, H = '#6d8288', '#a9c4c8', .9
    pad(m, 6.4, 7.6, 2.9)
    # raised floor (flood step) with a stair well in it: well x -1.5..1.5, z -2.2..0.9
    for x0, x1, z0, z1 in ((-2.6, -1.5, -3.0, 1.8), (1.5, 2.6, -3.0, 1.8), (-1.5, 1.5, -3.0, -2.2), (-1.5, 1.5, .9, 1.8)): m.box(x0, .1, z0, x1, H, z1, GRANITE)
    steps(m, -1.7, 1.7, 1.8, 5, (H - .1) / 5, .22)
    for x in (-1.7, 0, 1.7): m.beam((x, H + .9, 1.75), (x, 1.0, 2.9), .05, SILVER); m.rod((x, H, 1.75), (x, H + .9, 1.75), .025, SILVER, k=6); m.rod((x, .1, 2.9), (x, 1.0, 2.9), .025, SILVER, k=6)
    # inside the well: left half escalator, right half stairs, both going down to the back
    for i in range(9):
        z1 = .9 - i * .31; y = H - .02 - (i + 1) * .085; k = 1 - i * .085                 # darker the deeper it goes
        shade = lambda h, k=k: '#' + ''.join('%02x' % int(int(h[j:j + 2], 16) * k) for j in (1, 3, 5))
        m.box(.1, .1, z1 - .31, 1.45, y, z1, shade(('#b9b5aa', '#a8a49a')[i % 2])); m.box(.1, y - .02, z1 - .06, 1.45, y + .008, z1, shade('#e2b830'))
        m.box(-1.35, .1, z1 - .31, -.25, y, z1, shade(('#565c60', '#767d81')[i % 2])); m.box(-1.35, y - .02, z1 - .06, -.25, y + .008, z1, shade('#e2b830'))
    m.box(-1.5, .1, -2.2, 1.5, .12, -1.89, '#22262a')
    for x in (-1.45, -.15):                                                            # escalator sides with black handrails
        a, c = (x, H - .1, .9), (x, .15, -1.9); m.beam((x, H + .2, .9), (x, .5, -1.9), .1, STEEL, .5); m.beam((x, H + .49, .9), (x, .79, -1.9), .14, DARK, .09)
        for p in ((x, H + .34, .9), (x, .64, -1.9)): m.rod((p[0] - .07, p[1], p[2]), (p[0] + .07, p[1], p[2]), .2, DARK, k=12)
    m.beam((.75, H + .85, .9), (.75, 1.1, -1.9), .05, SILVER); m.rod((.75, H, .9), (.75, H + .85, .9), .025, SILVER, k=6)
    for x0, z0, x1, z1 in ((-1.55, -2.25, -1.55, .9), (1.55, -2.25, 1.55, .9), (-1.55, -2.25, 1.55, -2.25)):   # guard round the well
        m.beam((x0, H + .95, z0), (x1, H + .95, z1), .07, '#2f6470'); n = 5
        for i in range(n + 1): x, z = x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n; m.rod((x, H, z), (x, H + .95, z), .025, SILVER, k=5)
    # walls: tinted lower panels, open frame above
    def wall(length, n, y_top0, y_top1):
        w = Mesh()
        for i in range(n + 1):
            x = -length / 2 + length * i / n; y = y_top0 + (y_top1 - y_top0) * i / n; w.box(x - .045, H, -.045, x + .045, y, .045, frame)
        w.box(-length / 2, H, -.02, length / 2, H + 1.0, .0, glass); w.box(-length / 2, H + 1.0, -.05, length / 2, H + 1.08, .05, frame); w.box(-length / 2, H, -.06, length / 2, H + .14, .06, frame)
        for i in range(n):
            a = -length / 2 + length * i / n; L = length / n
            for s, z in ((1, .004), (-1, -.024)):
                t = [(a + L * .2, H + .2, z), (a + L * .32, H + .2, z), (a + L * .7, H + .92, z), (a + L * .58, H + .92, z)]; w.quad(*(t if s > 0 else t[::-1]), '#cfe0e2')
        return w
    y_at = lambda z: 3.35 + (z + 2.95) * (4.15 - 3.35) / 4.6
    put(m, wall(4.6, 4, y_at(-2.95), y_at(1.65)), -90, -2.05, 0, -.65); put(m, wall(4.6, 4, y_at(1.65), y_at(-2.95)), 90, 2.05, 0, -.65)
    put(m, wall(4.1, 4, y_at(-2.95), y_at(-2.95)), 180, 0, 0, -2.95)
    # glass roof rising to the front
    xs = np.linspace(-2.4, 2.4, 5); zs = np.linspace(-3.25, 2.1, 5)
    R = lambda x, z: (x, y_at(z) + .08, z)
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            q = [R(x0, z1), R(x1, z1), R(x1, z0), R(x0, z0)]; m.quad(*q, '#8fb0b8'); m.quad(*q[::-1], '#b9d0d3')
    for x in xs: m.beam(R(x, -3.3), R(x, 2.15), .09, frame, .14)
    for z in zs: m.beam(R(-2.45, z), R(2.45, z), .09, frame, .14)
    for x in (-2.05, 2.05):
        m.rod((x, H, 1.65), (x, y_at(1.65), 1.65), .09, frame, k=8); m.beam((x, H, 2.0), (x * 1.04, y_at(2.0), 2.1), .16, frame, .1)
    m.box(-1.0, y_at(1.65) - .62, 1.62, 1.0, y_at(1.65) - .22, 1.7, '#2f6470')
    for x in (-.6, -.1, .4): rect(m, x, y_at(1.65) - .46, x + .3, y_at(1.65) - .38, 1.705, PAPER)
    # sign post: square panel with a down arrow over two rails
    m.rod((-2.75, .1, 2.6), (-2.75, 2.5, 2.6), .06, STEEL, k=8); m.box(-3.12, 2.5, 2.54, -2.38, 3.25, 2.66, '#2f6470')
    for face, ang in ((0, 0), (1, 180)):
        s = Mesh(); poly(s, [(-.09, -.02), (.09, -.02), (.09, .27), (-.09, .27)], .066, PAPER); poly(s, [(-.22, -.02), (0, -.26), (.22, -.02)], .066, PAPER)
        put(m, s, ang, -2.75, 2.9, 2.6)
    for x in (-3.0, -2.2, 2.2, 3.0): bollard(m, x, 3.45)
    for i in range(3): x = 2.95; z = -1.6 + i * .7; m.rod((x, .1, z - .2), (x, .65, z - .2), .025, SILVER, k=6); m.rod((x, .1, z + .2), (x, .65, z + .2), .025, SILVER, k=6); m.rod((x, .65, z - .2), (x, .65, z + .2), .025, SILVER, k=6)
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
def drop_mark(m, x, y, z, s=1.):
    """our own badge: a water drop in a ring (no flames, no cross)"""
    disc(m, x, y, .55 * s, z, GOLD); disc(m, x, y, .46 * s, z + .005, PAPER)
    disc(m, x, y - .08 * s, .24 * s, z + .01, BLUE); poly(m, [(x - .208 * s, y + .04 * s), (x + .208 * s, y + .04 * s), (x, y + .38 * s)], z + .01, BLUE)
    oval(m, x - .09 * s, y - .06 * s, .045 * s, .09 * s, z + .015, PAPER, 8, -.3)

def roller_door(m, x, y1, z):
    m.box(x - 1.15, .1, z - .02, x + 1.15, y1, z + .04, '#b23a2c')
    y = .3
    while y < y1 - .65: m.box(x - 1.15, y, z + .04, x + 1.15, y + .035, z + .065, '#8c2c22'); y += .24
    for i in range(5):
        a = x - 1.05 + i * .42; rect(m, a, y1 - .55, a + .36, y1 - .22, z + .045, GLASS)
    for s in (-1, 1): m.box(x + s * 1.21 - .06, .1, z - .02, x + s * 1.21 + .06, y1 + .06, z + .14, TRIM)
    m.box(x - 1.27, y1, z - .02, x + 1.27, y1 + .14, z + .16, TRIM)

def fire():
    m = Mesh(); f, b = .8, -3.6; pad(m, 11.6, 9.4, 1.0)
    wall = '#d9cbb0'
    m.box(-4.9, .1, b, 4.9, 5.8, f, wall); m.box(-4.95, -1, b - .05, 4.95, .5, f + .03, '#8f8a80')
    for y in (.95, 1.4, 1.85, 2.3, 2.75, 4.0, 4.45, 4.9, 5.35):
        for s in (-1, 1): m.box(s * 4.9 - .008, y, b, s * 4.9 + .008, y + .016, f, '#bfb097')
        m.box(-4.9, y, f, 4.9, y + .016, f + .006, '#bfb097')
    for x in (-3.0, 0, 3.0): roller_door(m, x, 2.9, f + .02)
    m.box(-5.0, 3.25, b - .1, 5.0, 3.55, f + .15, '#a8453a')
    for x in (-3.9, -2.4, 2.4, 3.9): put(m, window(-.48, 3.95, .48, 5.3, 2), 0, x, 0, f + .02)
    m.box(-1.2, 3.55, f, 1.2, 6.3, f + .14, '#a8453a'); m.box(-1.3, 6.3, f - .15, 1.3, 6.45, f + .24, TRIM); drop_mark(m, 0, 4.9, f + .15, 1.35)
    m.box(-5.0, 5.8, b - .1, 5.0, 5.98, f + .12, TRIM); parapet(m, 4.95, b - .05, f + .08, 5.95, wall, '#a8453a')
    # hose-drying tower at the back right
    m.box(2.9, 5.95, -3.2, 4.6, 8.3, -1.5, wall); m.box(2.8, 8.3, -3.3, 4.7, 8.5, -1.4, '#a8453a')
    put(m, window(-.35, 6.9, .35, 7.8, 1), 0, 3.75, 0, -1.48); put(m, window(-.35, 6.9, .35, 7.8, 1), 90, 4.62, 0, -2.35)
    roof_kit(m, 5.99, [(-3.3, -1.0), (-1.8, -1.0)], (-3.6, -2.5))
    m.rod((0, 6.45, f), (0, 6.7, f), .12, DARK, k=8); m.ball((0, 6.82, f), .17, '#d0392b', 10, 5)
    side_windows(m, 4.9, (-2.5, -.6), 1.3, 2.6); side_windows(m, 4.9, (-2.5, -.6), 3.95, 5.3)
    back_windows(m, b, (-3.6, -1.2, 1.2, 3.6), 3.95, 5.3); back_windows(m, b, (-3.6, -1.2), 1.3, 2.6)
    m.box(2.0, .1, b - .05, 3.0, 2.3, b, '#8c2c22')
    for x in (-4.55, 4.55):
        put_lamp = (x, 2.45, f + .12); m.box(x - .1, 2.3, f, x + .1, 2.6, f + .18, DARK); m.ball(put_lamp, .1, '#ffe9b0', 8, 4)
    # apron: driveway with lane lines, hydrant
    m.box(-4.45, .113, 1.0, 4.45, .122, 4.6, '#8c8b86')
    for x in (-4.4, -1.5, 1.5, 4.4): m.box(x - .05, .123, 1.0, x + .05, .13, 4.6, '#d9b23a')
    m.rod((-5.3, .1, 1.5), (-5.3, .75, 1.5), .14, RED, k=10); m.ball((-5.3, .75, 1.5), .15, RED, 10, 5)
    for s in (-1, 1): m.rod((-5.3, .5, 1.5), (-5.3 + s * .24, .5, 1.5), .06, SILVER, k=8)
    for x in (-5.35, 5.35): bollard(m, x, 4.3)
    return m

MODELS = [(post_office, '郵局', {'vehicles/scooter': [[2.45, .11, 2.45, 80]]}),
          (bank, '銀行', {'street/bench_park': [[3.3, .11, 2.6, 0]]}),
          (station, '火車站', {'street/bench_park': [[x, .11, 2.1, 0] for x in (-5.2, -2.0, 2.0, 5.2)]}),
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
