"""Stand-alone shops, second set: styles/taiwan/lowpoly/shops/ (two-storey fast food, open-front hot pot eatery, retail store).
  python3 tools/shops/meals_retail.py        needs numpy
Same plot and rules as food_drink.py (7.2 x 5.6 m, front +z, plinth to y = -1, no lettering or marks; loose things in "sockets").
Shapes and colours follow the realistic reference pictures of 2026-12-26: open fronts with a real inside behind the frames, tiled walls, sign, awning."""
import json, math, os
from food_drink import *

BRICK, CREAMT, CGROUT, SALMON, ROOFC, SILVER, RED, YEL, TEAL, GLINT = '#a5563f', '#d3c6a6', '#968a72', '#b07f68', '#8d8b84', '#c3c8ca', '#c23b2a', '#eeb52f', '#2f9a96', '#b9d3d6'

def frames(m, x0, x1, y0, y1, z, n, rail=None, col=BLACKM):
    """window frames with no pane, so the inside shows; two thin glints per bay say it is glass"""
    for i in range(n + 1): x = x0 + i * (x1 - x0) / n; m.box(x - .035, y0, z - .03, x + .035, y1, z + .04, col)
    for y in (y0, y1) + ((rail,) if rail else ()): m.box(x0 - .035, y - .035, z - .03, x1 + .035, y + .035, z + .045, col)
    w = (x1 - x0) / n
    for i in range(n):
        a = x0 + i * w
        for u, t in ((.12, .035), (.24, .015)):
            quadz(m, (a + w * u, y1 - .55, z), (a + w * (u + t), y1 - .55, z), (a + w * (u + .2 + t), y1 - .08, z), (a + w * (u + .2), y1 - .08, z), GLINT)

def brickface(m, x0, x1, y0, y1, z, col=CGROUT):
    """running-bond joints on a face that looks to +z"""
    n = max(1, round((y1 - y0) / .12)); dy = (y1 - y0) / n
    for j in range(n):
        y = y0 + j * dy
        if j: rect(m, x0, y - .007, x1, y + .007, z + .004, col)
        x = x0 + (.16 if j % 2 else .32)
        while x < x1 - .05: rect(m, x - .007, y, x + .007, y + dy, z + .005, col); x += .32

def railing(m, x0, x1, z0, z1, y, h=.55):
    pts = [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)]
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        m.beam((ax, y + h, az), (bx, y + h, bz), .04, FRAME); m.beam((ax, y + h * .5, az), (bx, y + h * .5, bz), .025, FRAME)
        n = max(1, round(math.hypot(bx - ax, bz - az) / .8))
        for i in range(n): x, z = ax + (bx - ax) * i / n, az + (bz - az) * i / n; m.box(x - .02, y, z - .02, x + .02, y + h, z + .02, FRAME)

def burger(m, x, y, s, z):
    dome = lambda yy, rx, ry, c, zz: poly(m, [(x + rx * s * math.cos(math.pi * i / 10), y + (yy + ry * math.sin(math.pi * i / 10)) * s) for i in range(11)], zz, c)
    rect(m, x - .34 * s, y, x + .34 * s, y + .11 * s, z, '#c9873f'); rect(m, x - .37 * s, y + .11 * s, x + .37 * s, y + .22 * s, z + .001, '#6e3b28')
    poly(m, [(x - .36 * s, y + .22 * s), (x + .36 * s, y + .22 * s), (x + .1 * s, y + .3 * s), (x, y + .19 * s), (x - .12 * s, y + .3 * s)], z + .003, '#f4cf4a')
    rect(m, x - .39 * s, y + .28 * s, x + .39 * s, y + .36 * s, z + .004, LEAF); dome(.36, .36, .3, '#d99443', z + .005)
    for dx, dy in ((-.18, .5), (0, .57), (.17, .48), (-.02, .44)): oval(m, x + dx * s, y + dy * s, .03 * s, .017 * s, z + .007, PAPER, 6)

def fries(m, x, y, s, z):
    for i, (dx, h) in enumerate(((-.18, .48), (-.09, .62), (0, .54), (.09, .68), (.18, .5))):
        rect(m, x + (dx - .035) * s, y + .3 * s, x + (dx + .035) * s, y + (.3 + h * .65) * s, z + i * .001, ('#f6d24c', '#eab53a')[i % 2])
    poly(m, [(x - .18 * s, y), (x + .18 * s, y), (x + .27 * s, y + .42 * s), (x - .27 * s, y + .42 * s)], z + .006, RED); oval(m, x, y + .2 * s, .08 * s, .08 * s, z + .008, YEL)

def booth(m, x, y, z):
    """table with a bench back on each side, seen through the window"""
    m.box(x - .3, y + .5, z - .25, x + .3, y + .57, z + .25, '#c08a52'); m.box(x - .04, y, z - .04, x + .04, y + .5, z + .04, FRAME)
    for s in (-1, 1):
        a, b = sorted((x + s * .4, x + s * .52)); m.box(a, y, z - .3, b, y + .95, z + .3, '#9a4a34')
        a, b = sorted((x + s * .3, x + s * .4)); m.box(a, y, z - .3, b, y + .38, z + .3, '#b4603f')

def fast_food():
    m = Mesh(); f, b, top = 1.6, -2.5, 6.0; paving(m)
    # shell: back and side walls; the front is piers and bands, so both floors have a real inside
    m.box(-3.25, -1, b, 3.25, top, b + .2, CREAMT)
    for s in (-1, 1):
        x = s * 3.25; a, c = sorted((x, s * 3.05))
        m.box(a, -1, b + .2, c, top, f - .25, CREAMT); sidetiles(m, x, b, f - .25, .9, top - .25, s, .16, .22)
        m.box(*sorted((x, x + s * .03))[:1], -1, b, sorted((x, x + s * .03))[1], .9, f - .25, SALMON)
        for y, h in ((3.05, .2), (top - .2, .2)): m.box(min(x, x + s * .06), y, b - .03, max(x, x + s * .06), y + h, f, BRICK)
        for z in (-.2,) if s < 0 else (.2,):                                          # side window upstairs
            m.box(min(x, x + s * .03), 3.85, z - .55, max(x, x + s * .03), 5.05, z + .55, '#3f5358')
            for yy in (3.8, 4.42, 5.05): m.box(min(x, x + s * .07), yy, z - .6, max(x, x + s * .07), yy + .06, z + .6, BLACKM)
            for zz in (-.58, 0, .58): m.box(min(x, x + s * .07), 3.8, z + zz - .025, max(x, x + s * .07), 5.1, z + zz + .025, BLACKM)
    m.rod((3.38, .2, -1.4), (3.38, top, -1.4), .05, '#6d7175', k=6); m.rod((-3.38, .2, .9), (-3.38, 3.0, .9), .04, '#6d7175', k=6)
    for y in (1.3, 1.85): m.box(3.25, y, -.9, 3.4, y + .4, -.55, '#8b9092')
    # floors and inside walls
    for y, c in ((.1, '#a99a80'), (3.05, '#a99a80')): m.box(-3.05, y, b + .2, 3.05, y + .06, f - .25, c)
    m.box(-3.05, .16, b + .2, 3.05, 3.05, b + .22, '#c9a97c'); m.box(-3.05, 3.11, b + .2, 3.05, top - .2, b + .22, '#dccfae')
    m.box(-3.05, 2.95, b + .2, 3.05, 3.05, f - .25, '#d8d2c0')
    for y in (2.9, 5.55):
        for x in (-2.0, 0, 2.0): m.box(x - .4, y, .2, x + .4, y + .05, .4, '#fff1c4')
    m.box(-3.05, 3.11, -1.0, 3.05, 3.55, f - .26, '#a99a80')
    for x in (-2.2, -.73, .73, 2.2): booth(m, x, 3.55, .65)
    for x, c in ((-2.2, '#8a3b2e'), (-.9, '#40645a'), (1.4, '#c98d4e')): rect(m, x - .4, 4.5, x + .4, 5.1, b + .225, c); rect(m, x - .3, 4.6, x + .3, 5.0, b + .228, PAPER)
    # ground floor: counter with lit menu boards, one table by the door
    cabinet(m, -2.85, .2, -1.3, -.7, 1.05); menuboard(m, -2.8, .85, 1.7, 2.2, -.95)
    for x in (-2.4, -1.3, -.3): m.box(x - .15, 1.12, -1.1, x + .15, 1.4, -.85, BLACKM)
    booth(m, -1.9, .16, .55)
    # upper front: brick band, ribbon window of five bays, cornice
    for s in (-1, 1):
        a, c = sorted((s * 3.25, s * 2.85)); m.box(a, -1, f - .25, c, top, f, CREAMT); tiles(m, a, 3.25, c, top - .2, f, .13, .14, s + 2)
    m.box(-2.85, 3.05, f - .25, 2.85, 3.95, f, CREAMT); tiles(m, -2.85, 3.25, 2.85, 3.95, f, .2, .14, 3)
    m.box(-2.85, 5.45, f - .25, 2.85, top, f, CREAMT); tiles(m, -2.85, 5.45, 2.85, top - .2, f, .2, .14, 5)
    m.box(-2.9, 3.9, f, 2.9, 3.97, f + .09, '#a9a498'); frames(m, -2.8, 2.8, 3.97, 5.42, f - .06, 5, 5.05)
    for y, h in ((3.05, .2), (top - .2, .22)): m.box(-3.33, y, f - .2, 3.33, y + h, f + .09, BRICK)
    # ground front: brick piers, glass doors in the middle left, service window at the right
    for x0, x1 in ((-3.25, -2.85), (.95, 1.3)):
        m.box(x0, -1, f - .25, x1, 3.05, f, SALMON); brickface(m, x0, x1, .1, 3.05, f)
    m.box(2.85, -1, f - .25, 3.25, 3.05, f, SALMON); brickface(m, 2.85, 3.25, .1, 3.05, f)
    m.box(1.3, -1, f - .25, 2.85, 1.0, f, '#8e8a80'); m.box(1.3, 2.25, f - .25, 2.85, 3.05, f, SALMON); brickface(m, 1.3, 2.85, 2.25, 3.05, f)
    m.box(1.3, 1.0, f - .6, 2.85, 2.25, f - .55, '#4a3b30')
    for x in (1.55, 2.05): m.box(x, 1.05, f - .5, x + .35, 1.4, f - .3, SILVER)
    frames(m, 1.36, 2.79, 1.05, 2.2, f - .03, 3, col='#8b9092')
    m.box(1.24, .97, f - .05, 2.91, 1.05, f + .2, '#d0d4d6')
    quadz(m, (1.2, 2.3, f + .42), (2.95, 2.3, f + .42), (2.95, 2.55, f), (1.2, 2.55, f), '#8b9092')
    m.box(-2.85, .1, f - .12, .95, .22, f, '#8e8a80'); m.box(-2.85, 2.55, f - .25, .95, 3.05, f - .05, CREAMT)
    frames(m, -2.82, .92, .22, 2.55, f - .1, 5, 2.15)
    for x in (-.93, -.78): m.box(x - .015, .95, f - .06, x + .015, 1.45, f - .02, SILVER)
    for i, c in enumerate((RED, RED, YEL, YEL, YEL, RED, RED)):
        x0, x1 = -3.05 + i * .6, -3.05 + (i + 1) * .6
        quadz(m, (x0, 2.62, f + .8), (x1, 2.62, f + .8), (x1, 3.08, f + .1), (x0, 3.08, f + .1), c)
        quadz(m, (x0, 2.45, f + .8), (x1, 2.45, f + .8), (x1, 2.62, f + .8), (x0, 2.62, f + .8), c)
    for x, c in ((-3.05, RED), (1.15, RED)): m.tri((x, 2.62, f + .8), (x, 3.08, f + .1), (x, 2.62, f + .1), c); m.tri((x, 2.62, f + .8), (x, 2.62, f + .1), (x, 3.08, f + .1), c)
    # litter bin by the door, wall lamp
    m.box(.95, .11, f + .15, 1.4, .85, f + .55, '#8e8a80'); m.box(.92, .85, f + .12, 1.43, .98, f + .58, BLACKM); rect(m, 1.05, .6, 1.3, .75, f + .553, BLACKM)
    m.box(-3.15, 2.0, f, -2.98, 2.3, f + .12, BLACKM)
    # roof: slab, railing, stair-head box, air units, water tank, billboard on a steel frame
    m.box(-3.3, top, b - .05, 3.3, top + .1, f + .08, ROOFC)
    railing(m, -3.22, 3.22, b + .05, f - .02, top + .1)
    m.box(.5, top + .1, -2.1, 1.7, top + 1.15, -1.1, '#a5a196'); m.box(.44, top + 1.15, -2.16, 1.76, top + 1.25, -1.04, '#8d8b84')
    for x in (.3, 1.25): m.box(x, top + .1, -.4, x + .75, top + .65, .2, SILVER); m.rod((x + .38, top + .38, .2), (x + .38, top + .38, .23), .22, FRAME, k=10)
    for x in (2.35, 2.75):
        for z in (-.95, -.55): m.rod((x, top + .1, z), (x, top + .45, z), .03, FRAME, k=4)
    m.rod((2.55, top + .45, -.75), (2.55, top + 1.45, -.75), .42, INOX, k=14); m.rod((2.55, top + 1.45, -.75), (2.55, top + 1.6, -.75), .42, INOXD, .12, 14)
    y0, y1, z = top + .9, top + 2.75, 1.15
    for x in (-2.65, -1.4, -.15):
        m.rod((x, top + .1, z - .06), (x, y1, z - .06), .045, BLACKM, k=5); m.beam((x, top + .1, .2), (x, y0 + .5, z - .08), .06, BLACKM)
    for xa, xb in ((-2.65, -1.4), (-1.4, -.15)): m.beam((xa, top + .15, z - .06), (xb, y0, z - .06), .04, BLACKM); m.beam((xb, top + .15, z - .06), (xa, y0, z - .06), .04, BLACKM)
    m.box(-2.85, y0, z, .05, y1, z + .14, '#4a4d4c'); zz = z + .145
    rect(m, -2.75, y0 + .1, -.05, y1 - .1, zz, YEL); rect(m, -2.75, y0 + .1, -.05, y0 + .55, zz + .002, RED); rect(m, -2.75, y0 + .55, -.05, y0 + .65, zz + .003, '#e8762c')
    fries(m, -2.25, y0 + .38, 1.2, zz + .006); burger(m, -1.4, y0 + .32, 1.45, zz + .02); drink_cup(m, -.55, y0 + .35, 1.05, zz + .006)
    return m

def drink_cup(m, x, y, s, z):
    poly(m, [(x - .2 * s, y), (x + .2 * s, y), (x + .28 * s, y + .8 * s), (x - .28 * s, y + .8 * s)], z, RED)
    rect(m, x - .235 * s, y + .28 * s, x + .235 * s, y + .48 * s, z + .003, PAPER)
    rect(m, x - .31 * s, y + .8 * s, x + .31 * s, y + .9 * s, z + .004, PAPER)
    poly(m, [(x + .02 * s, y + .9 * s), (x + .09 * s, y + .9 * s), (x + .21 * s, y + 1.18 * s), (x + .14 * s, y + 1.18 * s)], z + .004, BLACKM)

def lantern(m, x, y, z, r=.2):
    m.rod((x, y + r, z), (x, y + r + .22, z), .01, BLACKM, k=4)
    m.ball((x, y, z), r, '#e2482a', 8, 4, .9); oval(m, x, y, r * .4, r * .55, z + r + .002, '#f8a23c', 8)
    for dy in (r * .82, -r * 1.02): m.rod((x, y + dy, z), (x, y + dy + .06, z), r * .5, '#5a2a1c', k=8)
    m.rod((x, y - r - .18, z), (x, y - r, z), .02, '#d9a13b', k=4)

def pot_of_soup(m, x, y, z, r, h):
    m.rod((x, y, z), (x, y + h, z), r, SILVER, k=10); m.rod((x, y + h, z), (x, y + h + .04, z), r * 1.08, INOXD, k=10)
    m.rod((x, y + h + .04, z), (x, y + h + .09, z), .045, BLACKM, k=5)

def gas(m, x, z, col='#9da3a5'):
    m.rod((x, .11, z), (x, .65, z), .18, col, k=10); m.rod((x, .65, z), (x, .74, z), .18, col, .08, 10); m.rod((x, .74, z), (x, .84, z), .09, INOXD, k=8)

def eatery():
    m = Mesh(); tilehouse(m, inner='#77736a', top=4.95, side_open=((1, -.9),))
    z = signbox(m, '#c8432c', 3.6, 4.75, 3.05)
    # sign picture: flames, a wide pot with two handles, the food in it
    for x, w, h, c in ((-1.25, .55, .8, '#f08a22'), (1.2, .6, .9, '#f08a22'), (-.6, .75, 1.0, '#f6a42a'), (.55, .7, .95, '#f6a42a'), (0, .9, 1.08, '#f9c33a')):
        poly(m, [(x - w / 2, 3.62), (x + w / 2, 3.62), (x + w * .2, 3.62 + h * .6), (x + w * .05, 3.62 + h)], z + .002 + h * .001, c)
    for x, y, r in ((-2.4, 4.1, .34), (2.4, 4.15, .3)): oval(m, x, y, r * 1.5, r, z + .002, '#d9622c', 12)
    pz = z + .008
    poly(m, [(-.65, 3.72), (.65, 3.72), (.95, 4.15), (-.95, 4.15)], pz, '#3a2a24'); oval(m, 0, 4.15, .95, .2, pz + .002, '#7a5a48', 16); oval(m, 0, 4.16, .82, .14, pz + .004, '#c9401f', 16)
    for s in (-1, 1): rect(m, s * .93 - .12, 4.0, s * .93 + .12, 4.08, pz + .003, '#3a2a24')
    for x, y, rx, c in ((-.45, 4.19, .14, '#f3e2b0'), (-.1, 4.14, .12, LEAF), (.22, 4.2, .15, '#f1c7a0'), (.5, 4.14, .11, '#659647'), (.02, 4.23, .09, PAPER)): oval(m, x, y, rx, .065, pz + .006, c, 8)
    for x in (-.35, .05, .42):
        for k, dx in enumerate((0, .07, 0)): poly(m, [(x + dx, 4.34 + k * .1), (x + dx + .05, 4.34 + k * .1), (x + (.07 if k != 1 else 0) + .05, 4.44 + k * .1), (x + (.07 if k != 1 else 0), 4.44 + k * .1)], pz + .007, PAPER)
    awning(m, ('#d9482a', '#f09a2c'), 3.4, 2.88, 1.62, 2.45, 3.45, 21)
    for x in (-2.7, -2.3, -1.35, .15, 1.6, 2.2, 2.65): lantern(m, x, 2.22 + (.07 if x in (-1.35, .15) else 0), 1.8)
    for zz in (.7, .15, -.4): lantern(m, 3.36, 2.3, zz, .18)
    m.box(3.2, 2.72, -.9, 3.45, 2.85, 1.1, '#6e7275')
    # back wall: shutter, fridge, shelf of pots
    shutter(m, -.9, 1.2, 2.3)
    m.box(1.4, .1, -2.36, 2.2, 2.0, -1.9, '#d5d8d8'); rect(m, 1.48, .35, 2.12, 1.85, -1.895, '#3f5358')
    for y in (.8, 1.3): rect(m, 1.5, y, 2.1, y + .04, -1.89, SILVER)
    for k in range(9): x = 1.55 + (k % 3) * .2; rect(m, x, .84 + .5 * (k // 3), x + .12, 1.1 + .5 * (k // 3), -1.888, ('#c9483a', YEL, '#4c7f3c')[(k + k // 3) % 3])
    m.box(-3.1, 1.6, -2.38, -1.1, 1.65, -2.05, INOXD)
    for k in range(5): pot_of_soup(m, -2.85 + k * .4, 1.65, -2.2, .13, .2)
    cabinet(m, -3.1, -1.1, -2.3, -1.75, .9)
    # stove at the front left: burners, soup pots, hood and the duct that bends out above the awning line
    cabinet(m, -2.8, -.85, .75, 1.45, .85)
    for x in (-2.4, -1.75, -1.15): rect(m, x - .18, .28, x + .18, .55, 1.458, BLACKM); oval(m, x, .7, .05, .05, 1.458, BLACKM, 8)
    pot_of_soup(m, -2.45, .92, 1.1, .28, .34); pot_of_soup(m, -1.8, .92, 1.15, .22, .26); pot_of_soup(m, -1.25, .92, 1.05, .2, .2)
    lo, hi = [(-2.85, 1.75, .6), (-1.3, 1.75, .6), (-1.3, 1.75, 1.55), (-2.85, 1.75, 1.55)], [(-2.55, 2.1, .75), (-1.6, 2.1, .75), (-1.6, 2.1, 1.3), (-2.55, 2.1, 1.3)]
    for i in range(4): quadz(m, lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i], (INOXD, INOX, INOX, INOXD)[i])
    m.quad(*hi[::-1], INOX); m.box(-2.87, 1.69, .58, -1.28, 1.76, 1.57, '#d0d4d6')
    m.rod((-2.08, 2.1, 1.0), (-2.08, 2.55, 1.0), .15, INOX, k=10); m.rod((-2.08, 2.48, 1.0), (-1.6, 2.65, .9), .15, INOX, k=10); m.rod((-1.66, 2.63, .9), (-.2, 2.65, -.5), .15, INOXD, k=10)
    gas(m, -.55, 1.3); gas(m, -3.0, 2.1) 
    # hot pots on the tables (the tables themselves come from sockets), menu strips on the right wall
    for x, zz in ((1.15, .55), (2.2, -.75)): pot_of_soup(m, x, .89, zz, .17, .09)
    for k in range(5): x = 2.3 + 0 * k; m.box(3.17, 1.45, -2.38 + k * .28, 3.2, 2.45, -2.18 + k * .28, ('#e8dfc8', '#c9402c')[k % 2])
    # duct up the right side wall
    for a, b_ in (((3.55, .1, -1.05), (3.55, 3.9, -1.05)), ((3.55, 3.9, -1.05), (3.55, 3.9, -1.9)), ((3.55, 3.9, -1.9), (3.55, 4.95, -1.9))): m.rod(a, b_, .11, INOXD, k=8)
    lamps(m, (-.5, 1.6), -.3)
    return m

def parcel(m, x, y, s, z, col):
    rect(m, x - .22 * s, y, x + .22 * s, y + .34 * s, z, col); poly(m, [(x - .22 * s, y + .34 * s), (x + .22 * s, y + .34 * s), (x + .32 * s, y + .47 * s), (x - .12 * s, y + .47 * s)], z, '#f6d98a')
    rect(m, x - .04 * s, y, x + .04 * s, y + .34 * s, z + .003, PAPER)

def bag(m, x, y, s, z, col):
    poly(m, [(x - .25 * s, y), (x + .25 * s, y), (x + .19 * s, y + .45 * s), (x - .19 * s, y + .45 * s)], z, col)
    for a, b in (((-.11, .43), (-.08, .62)), ((.11, .43), (.08, .62)), ((-.08, .62), (.08, .62))): m.beam((x + a[0] * s, y + a[1] * s, z), (x + b[0] * s, y + b[1] * s, z), .035, col, .006, up=(0, 0, 1))

GOODS = ('#d98a6a', '#7fa8b4', '#e8c47a', PAPER, '#a9b98a', '#e3d6bd', '#c9a27a')

def shelves(m, x0, x1, z, rows=4, y0=.3, dy=.45, seed=0):
    m.box(x0, .1, z - .25, x1, y0 + rows * dy, z - .2, '#8a6a48')
    for r in range(rows):
        y = y0 + r * dy; m.box(x0, y - .04, z - .2, x1, y, z, '#b98d5e')
        x = x0 + .03; k = seed + r * 3
        while x < x1 - .14:
            w, h = .09 + .03 * (k % 3), .17 + .06 * ((k * 2) % 4); rect(m, x, y, x + w, y + h, z - .03 - .001 * (k % 4), GOODS[(k * 3 + r) % 7]); x += w + .025; k += 1

def retail():
    m = Mesh(); tilehouse(m, inner='#e3d3ac', top=4.95, side_open=((-1, .25), (1, .25)))
    # sign: teal with orange waves and yellow panel, bag, parcels
    z = signbox(m, TEAL, 3.6, 4.75, 3.05)
    n = 24
    for base, amp, ph, col, dz in ((4.3, .2, .5, '#e8762c', .002), (4.05, .2, 2.4, YEL, .004)):
        top = [(-3.0 + 6.0 * i / n, base + amp * math.sin(i * .42 + ph)) for i in range(n + 1)]
        for (ax, ay), (bx, by) in zip(top, top[1:]): poly(m, [(ax, 3.62), (bx, 3.62), (bx, by), (ax, ay)], z + dz, col)
    bag(m, -2.25, 3.72, 1.1, z + .008, TEAL); bag(m, -1.75, 3.72, .8, z + .01, '#e8762c')
    parcel(m, 1.6, 3.72, 1.0, z + .008, '#d9822c'); parcel(m, 2.2, 3.72, .85, z + .01, '#c9742a'); parcel(m, 1.9, 4.1, .8, z + .012, '#e29a35')
    for x, y in ((-.9, 4.45), (.9, 4.5), (-2.7, 4.4), (2.7, 4.45)): oval(m, x, y, .07, .07, z + .014, PAPER, 8)
    awning(m, (TEAL, '#f2c23a', '#f08f2e', '#f2c23a'), 3.4, 2.85, 1.62, 2.45, 3.0, 17)
    # glass front set back a little: window of goods, double door, window
    f = .2
    for s in (-1, 1): m.box(*sorted((s * 3.2, s * 2.75))[:1], .1, f - .1, sorted((s * 3.2, s * 2.75))[1], 2.85, f, TAN)
    m.box(-2.75, 2.55, f - .1, 2.75, 2.85, f, '#6e7275'); m.box(-2.75, .1, f - .1, -.55, .4, f, '#8a857a'); m.box(1.05, .1, f - .1, 2.75, .4, f, '#8a857a')
    frames(m, -2.72, -.55, .4, 2.52, f, 2); frames(m, 1.05, 2.72, .4, 2.52, f, 2); frames(m, -.55, 1.05, .14, 2.52, f, 2, 2.1)
    for x in (.17, .33): m.box(x - .015, .95, f + .04, x + .015, 1.45, f + .08, SILVER)
    shelves(m, -2.9, -.8, -.25, seed=1); shelves(m, -2.4, -.4, -1.4, seed=4); shelves(m, .7, 1.9, -1.3, seed=2); shelves(m, 1.3, 2.9, -.25, seed=6); shelves(m, -1.2, 1.4, -2.05, 4, .5, .48, 5)
    cabinet(m, -.55, .45, -1.0, -.55, .9); m.box(-.35, .97, -.85, -.02, 1.22, -.6, BLACKM)
    lamps(m, (-1.6, 1.4), -.4); lamps(m, (-1.6, 1.4), -1.2)
    # rack of goods on the pavement at the right, box sign standing off the right corner
    for x in (2.3, 3.0): m.box(x - .025, .11, 1.95, x + .025, 1.3, 2.0, BLACKM); m.box(x - .025, .11, 2.3, x + .025, .9, 2.35, BLACKM)
    for r, (y, zz) in enumerate(((.25, 2.36), (.62, 2.22), (.98, 2.08))):
        m.box(2.28, y, zz - .2, 3.02, y + .05, zz, '#b98d5e')
        for k in range(5): x = 2.32 + k * .14; m.box(x, y + .05, zz - .16, x + .11, y + .22 + .04 * ((k + r) % 2), zz - .02, GOODS[(k + r * 2) % 7])
    for y in (4.15, 4.8): m.box(3.45, y, 1.35, 3.62, y + .06, 1.45, FRAME)
    m.box(3.55, 3.9, 1.05, 3.8, 5.6, 1.75, TEAL)
    for s, x in ((1, 3.805), (-1, 3.545)):
        P = lambda y, u, d=0: (x + s * d, y + .4, 1.4 - s * u)
        m.quad(P(3.6, -.28), P(3.6, .28), P(5.1, .28), P(5.1, -.28), YEL)
        m.quad(P(3.85, -.2, .004), P(3.85, .2, .004), P(4.35, .15, .004), P(4.35, -.15, .004), PAPER)
        for u0, u1, y0, y1 in ((-.1, -.06, 4.35, 4.55), (.06, .1, 4.35, 4.55), (-.1, .1, 4.52, 4.57)): m.quad(P(y0, u0, .006), P(y0, u1, .006), P(y1, u1, .006), P(y1, u0, .006), PAPER)
        m.quad(P(4.7, -.18, .004), P(4.7, .18, .004), P(4.98, .18, .004), P(4.98, -.18, .004), '#d9822c')
    # air unit on the right wall, meter, step
    m.box(3.45, 2.2, -.8, 3.85, 2.85, .15, '#d8d8d2'); m.rod((3.85, 2.52, -.45), (3.88, 2.52, -.45), .25, INOXD, k=12); m.rod((3.88, 2.52, -.45), (3.89, 2.52, -.45), .07, '#d8d8d2', k=8)
    for zz in (-.7, .05): m.box(3.45, 2.14, zz - .03, 3.8, 2.2, zz + .03, FRAME)
    m.box(-.6, .1, f, 1.1, .16, f + .5, '#a9a498')
    return m

SHOPS = [(fast_food, 'fast_food_shop', '速食店', {'vehicles/scooter': [[-2.3, .11, 2.55, 90]]}),
         (eatery, 'hot_pot_eatery', '小吃火鍋店', {'outdoor/stool_red': [[x + dx, .1, z + dz, 0] for x, z in ((1.15, .55), (2.2, -.75), (.2, -.9)) for dx, dz in ((-.6, 0), (.6, 0), (0, -.55), (0, .55))],
                                                  'outdoor/table_wood': [[x, .1, z, 0] for x, z in ((1.15, .55), (2.2, -.75), (.2, -.9))]}),
         (retail, 'retail_shop', '零售門市', {'vehicles/scooter': [[-2.3, .11, 2.55, 90]]})]

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    cat = ix['categories'].setdefault('shops', {'zh': '店面建築', 'items': {}})
    for fn, name, zh, sockets in SHOPS:
        item = {'zh': zh, **fn().save('shops', name), 'sockets': sockets}
        cat['items'][name] = item; print(name, item['tris'], item['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
