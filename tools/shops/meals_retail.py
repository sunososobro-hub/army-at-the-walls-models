"""Stand-alone shops, second set: styles/taiwan/lowpoly/shops/ (two-storey fast food, open-front hot pot eatery, retail store).
  python3 tools/shops/meals_retail.py        needs numpy
Same plot and rules as food_drink.py (7.2 x 5.6 m, front +z, plinth to y = -1, no lettering or marks; loose things in "sockets")."""
import json, math, os
import numpy as np
from food_drink import *

BRICK, MORTAR, TERRA, GLASS, SILVER, RED, BLUE = '#a8553d', '#c9b7a3', '#a5624a', '#47636b', '#c3c8ca', '#b23a2c', '#34495e'

def plinth(m, front):
    m.box(-3.6, -1, -2.8, 3.6, .1, 2.8, CEMENT)
    for i in range(8):
        for j in range(int((2.75 - front) / .62)): m.box(-3.55 + i * .89, .1, front + .06 + j * .62, -3.55 + i * .89 + .85, .115, front + .06 + j * .62 + .58, FLOOR)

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

def stripes(m, x0, x1, y_back, y_front, z0, z1, cols, n):
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n; col = cols[i % 2]
        for q in (((a, y_front, z1), (b, y_front, z1), (b, y_back, z0), (a, y_back, z0)), ((a, y_front - .14, z1), (b, y_front - .14, z1), (b, y_front, z1), (a, y_front, z1))):
            m.quad(*q, col); m.quad(*q[::-1], col)

def drink_cup(m, x, y, s, z):
    poly(m, [(x - .2 * s, y), (x + .2 * s, y), (x + .28 * s, y + .62 * s), (x - .28 * s, y + .62 * s)], z, RED)
    rect(m, x - .235 * s, y + .22 * s, x + .235 * s, y + .38 * s, z + .003, PAPER)
    rect(m, x - .31 * s, y + .62 * s, x + .31 * s, y + .7 * s, z + .004, DARK)
    poly(m, [(x + .02 * s, y + .7 * s), (x + .09 * s, y + .7 * s), (x + .21 * s, y + .98 * s), (x + .14 * s, y + .98 * s)], z + .004, DARK)

def fast_food():
    m = Mesh(); f, b = 1.3, -2.6; plinth(m, f)
    m.box(-3.3, .1, b, 3.3, 6.2, f - .3, CREAM)                                        # body behind the glass
    m.box(-3.35, -1, b - .05, 3.35, .65, f - .3, STONE)
    for x in (-3.3, -1.1, 2.0, 3.3):                                                   # tiled pilasters
        m.box(x - .2, .1, f - .35, x + .2, 6.2, f, TERRA); m.box(x - .24, -1, f - .39, x + .24, .65, f + .04, STONE)
        for y in (1.3, 2.0, 2.7, 4.1, 4.8, 5.5): m.box(x - .205, y, f - .355, x + .205, y + .025, f + .005, MORTAR)
    for s in (-1, 1):
        m.box(min(s * 3.3, s * 3.52), .1, b - .05, max(s * 3.3, s * 3.52), 6.2, b + .35, TERRA)
    m.box(-3.55, 3.2, b - .1, 3.55, 3.7, f + .12, TERRA); m.box(-3.6, 3.7, b - .15, 3.6, 3.8, f + .17, STONE)   # floor band
    # upper floor: ribbon windows with tables behind the glass
    for x0, x1, n in ((-3.1, -1.3, 3), (-.9, 1.8, 4), (2.2, 3.1, 1)):
        glazing(m, x0, x1, 4.2, 5.75, f - .25, n)
        m.box(x0, 4.12, f - .3, x1, 4.2, f - .1, STONE)
        for i in range(n):
            x = x0 + (x1 - x0) * (i + .5) / n
            rect(m, x - .2, 4.55, x + .2, 4.61, f - .244, WOOD); rect(m, x - .03, 4.25, x + .03, 4.55, f - .244, WOOD)
            rect(m, x + .12, 4.25, x + .23, 4.95, f - .242, DWOOD)
    for z in (-1.7, -.3):                                                              # side windows, both floors
        for s in (-1, 1):
            for y in (1.15, 4.3):
                m.box(min(s * 3.3, s * 3.33), y, z - .5, max(s * 3.3, s * 3.33), y + 1.3, z + .5, GLASS)
                for yy in (y - .05, y + 1.3): m.box(min(s * 3.3, s * 3.38), yy, z - .56, max(s * 3.3, s * 3.38), yy + .07, z + .56, FRAME)
    # ground floor: window, double door, window with striped awning
    glazing(m, -3.1, -1.3, .75, 2.7, f - .25, 2)
    glazing(m, -.9, 1.8, .14, 2.7, f - .25, 4)
    for x in (.3, .6): m.box(x - .02, 1.0, f - .2, x + .02, 1.5, f - .14, SILVER)
    glazing(m, 2.2, 3.1, .95, 2.45, f - .25, 1)
    stripes(m, 2.08, 3.22, 2.95, 2.55, f, f + .65, ('#c9772e', PAPER), 6)
    m.box(-3.1, .1, f - .3, -1.3, .75, f - .15, BRICK)
    for x in (-2.65, -2.05):                                                           # wall ordering screen and hatch
        m.box(x - .2, 1.15, f - .2, x + .2, 1.75, f - .1, SILVER); rect(m, x - .14, 1.22, x + .14, 1.68, f - .095, BLUE)
    for x in (.85, 1.55):                                                              # ordering kiosks on the pavement
        m.box(x - .22, .1, 2.0, x + .22, .2, 2.4, DARK); m.box(x - .06, .2, 2.12, x + .06, .75, 2.24, SILVER)
        m.box(x - .24, .72, 2.1, x + .24, 1.5, 2.26, PAPER); rect(m, x - .18, .88, x + .18, 1.42, 2.265, BLUE)
        for i, c in enumerate(('#d9a35c', RED, '#e2a32b')): rect(m, x - .14 + i * .1, 1.18, x - .06 + i * .1, 1.34, 2.27, c)
    # roof, parapet and the picture billboard: burger, drink, fries
    m.box(-3.55, 6.2, b - .1, 3.55, 6.36, f + .12, STONE); parapet(m, 3.5, b - .05, f + .07, 6.36, TERRA, '#8a4f3c')
    for x in (-1.6, 1.6): m.box(x - .07, 6.9, .72, x + .07, 7.25, .86, FRAME); m.beam((x, 6.4, .1), (x, 7.6, .75), .07, FRAME)
    m.box(-2.1, 7.1, .8, 2.1, 9.0, .98, DARK); rect(m, -1.95, 7.25, 1.95, 8.85, .985, '#f1d79a')
    bun = lambda y, rx, ry, c, z: poly(m, [(-1.0 + rx * math.cos(math.pi * i / 10), y + ry * math.sin(math.pi * i / 10)) for i in range(11)], z, c)
    poly(m, [(-1.65, 7.45), (-.35, 7.45), (-.3, 7.68), (-1.7, 7.68)], .99, '#c98d4e'); rect(m, -1.72, 7.68, -.28, 7.9, .992, '#6e3b28')
    poly(m, [(-1.7, 7.9), (-.3, 7.9), (-.55, 7.98), (-.8, 7.82), (-1.1, 7.98)], .996, '#f4cf4a'); rect(m, -1.76, 7.97, -.24, 8.08, .998, LEAF); bun(8.08, .7, .55, '#d99a4e', 1.0)
    for x, y in ((-1.3, 8.34), (-1.0, 8.48), (-.72, 8.32), (-.95, 8.24)): oval(m, x, y, .045, .025, 1.004, PAPER, 6)
    drink_cup(m, .2, 7.45, 1.25, .99)
    for i, (dx, h) in enumerate(((-.34, .5), (-.2, .66), (-.06, .56), (.08, .72), (.22, .54), (.34, .62))):
        rect(m, 1.3 + dx - .05, 7.95, 1.3 + dx + .05, 7.95 + h, .988 + i * .001, ('#f4cf4a', '#e8b93c')[i % 2])
    poly(m, [(1.02, 7.45), (1.58, 7.45), (1.75, 8.1), (.85, 8.1)], .997, RED); oval(m, 1.3, 7.75, .14, .14, 1.0, PAPER)
    for x, z in ((-2.6, -1.8), (2.4, -.9)): m.box(x - .45, 6.4, z - .35, x + .45, 7.0, z + .35, SILVER); m.rod((x, 7.0, z), (x, 7.04, z), .24, DARK, k=10)
    # kitchen extract on the left wall, planters
    m.box(-3.62, 1.9, -1.2, -3.32, 2.35, -.7, SILVER); m.rod((-3.47, 2.35, -.95), (-3.47, 6.9, -.95), .11, SILVER, k=8)
    pot(m, -3.0, 1.75); pot(m, 3.1, 1.75)
    return m

def lantern(m, x, y, z):
    m.rod((x, y + .27, z), (x, y + .55, z), .012, DARK, k=4)
    m.ball((x, y, z), .25, '#c2402f', 10, 6, .95)
    for dy in (.21, -.27): m.rod((x, y + dy, z), (x, y + dy + .06, z), .12, '#c9a44c', k=10)
    m.rod((x, y - .42, z), (x, y - .27, z), .03, '#c9a44c', k=5)

def pot_of_soup(m, x, y, z, r, h):
    m.rod((x, y, z), (x, y + h, z), r, SILVER, k=12); m.rod((x, y + h, z), (x, y + h + .05, z), r * 1.07, STEEL, k=12)
    m.rod((x, y + h + .05, z), (x, y + h + .1, z), .05, DARK, k=6)
    for i, (dx, dy, k) in enumerate(((.02, .26, .09), (-.07, .45, .12), (.05, .68, .09))): m.ball((x + dx, y + h + dy, z), k, '#e9e9e4', 6, 4, .8, .3, i)

def eatery():
    m = Mesh(); f, b, h = 1.5, -2.6, 3.5; plinth(m, f)
    m.box(-3.4, .1, b, 3.4, h, b + .2, CREAM); m.box(-3.2, .1, b + .2, 3.2, 1.1, b + .22, '#8f6a4c')
    for s in (-1, 1):
        m.box(min(s * 3.4, s * 3.2), .1, b, max(s * 3.4, s * 3.2), h, f if s < 0 else -.55, CREAM)      # the right side opens toward the front
        m.box(min(s * 3.5, s * 3.0), .1, f - .35, max(s * 3.5, s * 3.0), h, f + .1, WHITE)           # pier
        m.box(min(s * 3.54, s * 2.96), -1, f - .39, max(s * 3.54, s * 2.96), .85, f + .14, TERRA)
        m.box(min(s * 3.43, s * 3.4), .1, b, max(s * 3.43, s * 3.4), .85, f - .39 if s < 0 else -.55, TERRA)
    m.box(3.2, 2.75, -.55, 3.45, h, f - .2, BRICK)
    for k in range(4):
        z = -.45 + k * .42; m.box(3.3, 2.2, z, 3.34, 2.75, z + .39, '#8e3b32')
    for i in range(7):
        for j in range(9): x, z = -3.2 + i * .915, b + .25 + j * .42; m.quad((x, .112, z), (x, .112, z + .39), (x + .885, .112, z + .39), (x + .885, .112, z), '#c9bfae')
    m.box(-3.45, -1, b - .03, 3.45, .85, b, TERRA)
    # brick front over the opening, roof
    m.box(-3.5, 2.75, f - .2, 3.5, h + .1, f + .1, BRICK)
    for j, y in enumerate((2.9, 3.07, 3.24, 3.41)):
        m.box(-3.5, y, f + .1, 3.5, y + .022, f + .104, MORTAR)
        for i in range(12): x = -3.45 + i * .6 + (j % 2) * .3; m.box(x, y - .14, f + .1, x + .022, y, f + .104, MORTAR)
    m.box(-3.45, h, b - .05, 3.45, h + .15, f + .05, WHITE); parapet(m, 3.55, b - .08, f + .12, h + .12, WHITE, STONE)
    aircon(m, 3.4, 2.3, -1.3, 1); aircon(m, -3.4, 2.3, -1.6, -1)
    m.box(3.4, 1.5, -2.35, 3.45, 1.56, -.7, STEEL)
    m.box(1.2, h + .15, -1.9, 2.2, h + .7, -1.1, STEEL); m.rod((-2.2, h + .15, -1.6), (-2.2, h + 1.05, -1.6), .48, STEEL, k=12)
    # sign: bowl, noodles, chopsticks
    m.box(-2.1, 3.05, f + .1, 2.1, 4.55, f + .28, DARK); z = f + .285; rect(m, -1.95, 3.18, 1.95, 4.42, z, RED)
    poly(m, [(-.35, 3.32), (.35, 3.32), (.68, 3.78), (-.68, 3.78)], z + .005, PAPER); rect(m, -.55, 3.52, .55, 3.58, z + .008, BLUE)
    oval(m, 0, 3.79, .66, .13, z + .007, '#d9963b', 16)
    for x in (-.32, -.02, .28): oval(m, x, 3.81, .16, .055, z + .01, '#f4dc9a', 8, x)
    for y in (3.93, 4.1): m.beam((.05, y - .08, z + .02), (1.45, y + .18, z + .02), .05, '#e3c48a', .02, up=(0, 0, 1))
    for x, y in ((-1.3, 3.55), (-1.05, 3.9), (-1.55, 4.05), (1.4, 3.5)): oval(m, x, y, .14, .08, z + .006, '#f1d79a', 8, x)
    # short curtains across the opening
    for i in range(7):
        x0 = -3.0 + i * .86; x1 = x0 + .8
        if i == 0: continue                                                            # the duct and stoves stand there
        for dx in (0, .41):
            m.box(x0 + dx, 2.25, f - .12, x0 + dx + .39, 2.75, f - .08, '#8e3b32')
        oval(m, x0 + .4, 2.5, .14, .14, f - .072, PAPER, 10); rect(m, x0 + .27, 2.47, x0 + .53, 2.53, f - .068, '#8e3b32')
    m.box(-3.0, 2.72, f - .13, 3.0, 2.78, f - .07, DWOOD)
    for x in (-3.25, 3.25): lantern(m, x, 2.3, f + .4); m.beam((x, 2.85, f + .05), (x, 2.85, f + .45), .04, DARK)
    # inside: kitchen hatch, fridge, menu boards
    m.box(-2.8, 1.15, b + .2, -1.1, 2.2, b + .24, '#4a3327'); m.box(-2.9, 1.08, b + .2, -1.0, 1.16, b + .42, WOOD)
    menu(m, -.7, 1.45, 1.5, 2.3, b + .28)
    m.box(2.2, .1, b + .2, 3.1, 2.0, b + .75, WHITE); m.box(2.27, .35, b + .75, 3.03, 1.85, b + .77, GLASS)
    for y in (.85, 1.35): m.box(2.3, y, b + .77, 3.0, y + .03, b + .78, SILVER)
    lamps(m, (-1.2, 1.4), -.4)
    # stove counter at the front left, soup pots, extract duct up past the roof
    m.box(-2.95, .1, 1.55, -1.45, .85, 2.25, STEEL); m.box(-3.0, .85, 1.5, -1.4, .93, 2.3, SILVER)
    for x in (-2.55, -1.85): rect(m, x - .2, .25, x + .2, .65, 2.254, DARK); rect(m, x - .06, .3, x + .06, .4, 2.258, '#e2762b')
    pot_of_soup(m, -2.55, .93, 1.9, .3, .42); pot_of_soup(m, -1.9, .93, 2.0, .22, .3)
    m.box(-1.35, .1, 1.65, -.8, .7, 2.15, WHITE); pot_of_soup(m, -1.08, .7, 1.9, .2, .22)
    m.box(-2.95, 1.75, 1.45, -2.0, 2.0, 2.05, SILVER); m.box(-2.7, 2.0, 1.5, -2.3, 2.3, 1.9, SILVER)
    m.box(-2.68, 2.3, 1.62, -2.32, 4.75, 1.98, SILVER); m.box(-2.68, 4.75, 1.2, -2.32, 5.11, 1.98, SILVER)
    for y in (2.9, 3.7, 4.5): m.box(-2.72, y, 1.58, -2.28, y + .07, 2.02, STEEL)
    return m

def bag(m, x, y, z, col):
    poly(m, [(x - .3, y), (x + .3, y), (x + .22, y + .5), (x - .22, y + .5)], z, col)
    for a, b in (((-.12, .48), (-.09, .68)), ((.12, .48), (.09, .68)), ((-.09, .68), (.09, .68))): m.beam((x + a[0], y + a[1], z), (x + b[0], y + b[1], z), .045, col, .006, up=(0, 0, 1))

def book(m, x, y, z, col):
    for s in (-1, 1):
        q = [(x + s * .03, y + .02), (x + s * .48, y + .1), (x + s * .48, y + .6), (x + s * .03, y + .52)]
        poly(m, q if s > 0 else q[::-1], z, col)
        for k in (.18, .29, .4): m.beam((x + s * .1, y + k, z + .006), (x + s * .4, y + k + .055, z + .006), .025, PAPER, .004, up=(0, 0, 1))

def leaf(m, x, y, z, col):
    oval(m, x, y + .32, .34, .17, z, col, 14, .75); m.beam((x - .3, y + .03, z + .006), (x + .2, y + .5, z + .006), .03, DWOOD, .004, up=(0, 0, 1))

def retail():
    m = Mesh(); f, b, h = .9, -2.6, 3.3; plinth(m, f)
    wall = '#d5cbb8'                                                                   # washed-stone render
    m.box(-3.3, .1, b, 3.3, h, f - .05, wall)
    m.box(-3.35, -1, b - .05, 3.35, .6, f - .05, STONE)
    r = np.random.default_rng(5)
    for i in range(60):                                                                # pebbles of the washed stone, on both sides
        s = 1 if i % 2 else -1; y, z = .7 + r.random() * 2.4, b + .1 + r.random() * 3.1
        m.box(min(s * 3.3, s * 3.308), y, z, max(s * 3.3, s * 3.308), y + .04, z + .05, (STONE, BEIGE)[i // 2 % 2])
    # glass front with shelves behind it, double door right of the middle
    for x0, x1, n, y0 in ((-2.9, -.35, 3, .55), (-.15, 1.65, 2, .14), (1.85, 2.9, 1, .55)):
        m.box(x0, y0, f - .05, x1, 2.55, f - .03, '#9db4b4' if y0 > .2 else GLASS)
        if y0 > .2:
            m.box(x0, .1, f - .05, x1, .55, f + .03, TERRA)
            w = (x1 - x0) / n
            for i in range(n):
                x = x0 + i * w + .14
                for row, y in enumerate((.75, 1.25, 1.75)):
                    m.box(x, y - .05, f - .03, x + w - .28, y, f, DWOOD)
                    for k in range(4):
                        xx = x + k * (w - .28) / 4 + .02
                        rect(m, xx, y, xx + .11, y + .2 + .1 * ((k + row + i) % 2), f - .022, ('#8a3b2e', '#40645a', '#c9a44c', PAPER, BLUE)[(k + row * 2 + i) % 5])
        for i in range(n + 1): x = x0 + (x1 - x0) * i / n; m.box(x - .035, y0, f - .03, x + .035, 2.55, f + .06, FRAME)
        for y in (y0, 2.55): m.box(x0 - .035, y - .035, f - .03, x1 + .035, y + .035, f + .065, FRAME)
    for x in (.67, .83): m.box(x - .018, 1.0, f + .06, x + .018, 1.5, f + .1, SILVER)
    m.box(-.15, 2.1, f - .01, 1.65, 2.17, f + .06, FRAME)
    # canopy on two columns, sign fascia on top of it
    for x in (-3.2, 3.2):
        m.box(x - .17, .1, 2.0, x + .17, 2.85, 2.34, wall); m.box(x - .22, .1, 1.95, x + .22, .55, 2.39, STONE)
    m.box(-3.5, 2.8, f - .05, 3.5, 3.05, 2.5, WHITE); m.box(-3.55, 3.05, f - .05, 3.55, 3.12, 2.55, STONE)
    for x in (-2.0, 0, 2.0): m.box(x - .3, 2.77, 1.5, x + .3, 2.8, 1.75, '#fff6d8')
    m.box(-2.6, 3.12, 2.15, 2.6, 4.25, 2.4, '#2f5f6b'); rect(m, -2.45, 3.24, 2.45, 4.13, 2.405, PAPER)
    bag(m, -1.35, 3.34, 2.412, '#2f5f6b'); book(m, 0, 3.34, 2.412, '#2f5f6b'); leaf(m, 1.35, 3.34, 2.412, '#5c8a4a')
    for x in (-2.25, 2.25): poly(m, [(x - .1, 3.685), (x, 3.55), (x + .1, 3.685), (x, 3.82)], 2.41, '#c9772e')
    m.box(-3.45, h, b - .05, 3.45, h + .15, f + .05, wall); parapet(m, 3.5, b - .08, f + .1, h + .12, wall, STONE)
    # upright sign off the right corner, read along the street
    for y in (2.55, 4.0): m.box(3.3, y, .98, 3.66, y + .06, 1.06, FRAME)
    m.box(3.64, 2.3, .72, 3.8, 4.25, 1.32, '#2f5f6b')
    for s, x in ((1, 3.805), (-1, 3.635)):
        P = lambda y, u: (x, y, 1.02 - s * u)
        m.quad(P(2.42, -.23), P(2.42, .23), P(4.13, .23), P(4.13, -.23), PAPER)
        for y, c in ((2.62, '#5c8a4a'), (3.12, '#2f5f6b'), (3.62, '#c9772e')): m.quad(*[(x + s * .004, py, pz) for _, py, pz in (P(y, -.13), P(y, .13), P(y + .3, .13), P(y + .3, -.13))], c)
    # back door, meters, umbrella stand, planters, step
    m.box(-2.4, .1, b - .03, -1.5, 2.1, b, DWOOD); m.box(1.0, 1.2, b - .12, 1.6, 1.8, b, SILVER)
    aircon(m, -3.3, 1.9, -1.4, -1)
    m.box(-.2, .1, f, 1.7, .16, f + .45, STONE)
    m.rod((-2.45, .1, 1.95), (-2.45, .5, 1.95), .15, FRAME, k=8, caps=False)
    for dx, c in ((-.07, BLUE), (.02, RED), (.08, DARK)): m.rod((-2.45 + dx, .15, 1.95), (-2.45 + dx * 2.2, 1.0, 1.95), .035, c, .012, 6)
    for x0 in (-1.75, 2.0):
        m.box(x0, .1, 1.1, x0 + .85, .42, 1.42, DWOOD)
        for i in range(4): m.ball((x0 + .14 + i * .19, .55, 1.26), .15, (LEAF, '#659647')[i % 2], 7, 4, 1., .35, i + 3)
    return m

SHOPS = [(fast_food, 'fast_food_shop', '速食店', {'vehicles/scooter': [[-2.3, .11, 2.2, 90]]}),
         (eatery, 'hot_pot_eatery', '小吃火鍋店', {'outdoor/stool_red': [[x + dx, .1, z + dz, 0] for x, z in ((-1.0, -1.1), (1.5, -1.1), (.5, .5), (2.4, .5)) for dx, dz in ((-.55, 0), (.55, 0), (0, -.55), (0, .55))],
                                                  'outdoor/table_wood': [[x, .1, z, 0] for x, z in ((-1.0, -1.1), (1.5, -1.1), (.5, .5), (2.4, .5))]}),
         (retail, 'retail_shop', '零售門市', {'vehicles/scooter': [[2.5, .11, 2.55, 90]]})]

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    cat = ix['categories'].setdefault('shops', {'zh': '店面建築', 'items': {}})
    for fn, name, zh, sockets in SHOPS:
        item = {'zh': zh, **fn().save('shops', name), 'sockets': sockets}
        cat['items'][name] = item; print(name, item['tris'], item['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
