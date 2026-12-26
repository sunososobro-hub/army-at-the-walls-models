"""Homes: styles/taiwan/lowpoly/homes/ (townhouse, walk-up apartment, lift tower, three-sided courtyard house, sheet-metal house).
  python3 tools/homes/homes.py        needs numpy
Same rules as tools/civic: one mesh, vertex colours, no texture, no lettering. Metres, origin at the middle of the plot, ground at y = 0, front +z,
walls reach y = -1. Loose things (scooters) are not in the file: index.json "sockets" says where they go."""
import json, math, os, sys
for d in ('street', 'shops', 'civic'): sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d))
import numpy as np
from build import Mesh, OUT
from food_drink import pot, WHITE, CREAM, CEMENT, STEEL, DARK, FRAME, DWOOD
from meals_retail import glazing, GLASS, SILVER
from civic import put

TANK, ZINC, RUST, PIPE, SHUTTER, SLAT, IRON, STONE = '#c2c8cb', '#aeb4b3', '#8a5f45', '#7d8385', '#b4b8b6', '#8f9593', '#474b4d', '#a39e93'

def face(deg, x=0., z=0.):
    """build on a wall facing +z at z = 0, then turn it onto its side of the house: (mesh, place)"""
    w = Mesh(); return w, lambda m: put(m, w, deg, x, 0, z)

def flat(m, x0, y0, x1, y1, z, col):                    # one quad facing +z
    m.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), col)

def grid(m, x0, x1, y0, y1, z, dx, dy, col, t=.018):
    """tile or brick joints"""
    if dy:
        for y in np.arange(y0 + dy, y1 - .02, dy): flat(m, x0, y, x1, y + t, z, col)
    if dx:
        for x in np.arange(x0 + dx, x1 - .02, dx): flat(m, x, y0, x + t, y1, z + .001, col)

def cage(m, x0, x1, y0, y1, z, d=.22, step=.16, col=IRON):
    """iron window grille standing d out from the wall at z"""
    f = z + d
    for y in (y0, y1, y0 + (y1 - y0) * .7): flat(m, x0, y - .022, x1, y + .022, f + .024, col)
    for x in (x0, x1):
        flat(m, x - .022, y0, x + .022, y1, f + .026, col)
        for y in (y0, y1): m.quad((x - .015, y, f), (x + .015, y, f), (x + .015, y, z), (x - .015, y, z), col)
        for y0_ in (y0, y1 - .03):                        # side ties, seen from either side
            q = [(x, y0_, z), (x, y0_, f), (x, y0_ + .03, f), (x, y0_ + .03, z)]; m.quad(*q, col); m.quad(*q[::-1], col)
    for x in np.arange(x0 + step, x1 - .05, step): flat(m, x - .012, y0, x + .012, y1, f + .022, col)

def win(m, x0, x1, y0, y1, z, n=2, grille=False, frame=SILVER, sill=STONE):
    """flat window: frame, dark glass, one glint, mullions and a sill"""
    flat(m, x0 - .07, y0 - .07, x1 + .07, y1 + .07, z + .03, frame); flat(m, x0, y0, x1, y1, z + .045, GLASS)
    w = (x1 - x0) / n
    m.quad((x0 + w * .18, y0 + .08, z + .048), (x0 + w * .34, y0 + .08, z + .048), (x0 + w * .7, y1 - .08, z + .048), (x0 + w * .54, y1 - .08, z + .048), '#6f8d94')
    for i in range(1, n): x = x0 + i * w; flat(m, x - .025, y0, x + .025, y1, z + .052, frame)
    m.box(x0 - .12, y0 - .14, z, x1 + .12, y0 - .07, z + .12, sill)
    if grille: cage(m, x0 - .08, x1 + .08, y0 - .08, y1 + .08, z + .05, .15, max(.17, (x1 - x0) / 10))

def ac(m, x, y, z):
    """outdoor unit hung on a wall facing +z"""
    m.box(x - .4, y, z, x + .4, y + .52, z + .3, WHITE)
    for r, c, d in ((.2, FRAME, .304), (.07, DARK, .308)):
        P = [(x - .12 + r * math.cos(i * math.pi / 4), y + .26 + r * math.sin(i * math.pi / 4), z + d) for i in range(8)]
        for i in range(1, 7): m.tri(P[0], P[i], P[i + 1], c)
    for dy in (.14, .3): flat(m, x + .14, y + dy, x + .36, y + dy + .05, z + .302, SLAT)

def shutter(m, x0, x1, y1, z, col=SHUTTER, line=SLAT):
    m.box(x0, .1, z - .02, x1, y1, z + .03, col)
    for y in np.arange(.3, y1 - .05, .19): flat(m, x0, y, x1, y + .028, z + .032, line)
    for x in (x0, x1): m.box(x - .06, .1, z, x + .06, y1, z + .09, PIPE)
    m.box(x0 - .1, y1, z, x1 + .1, y1 + .26, z + .14, ZINC)

def door(m, x0, x1, y1, z, col='#6c7174', bars=True):
    m.box(x0 - .07, .1, z - .02, x1 + .07, y1 + .07, z + .04, DARK)
    m.box(x0, .1, z, x1, y1, z + .07, col)
    if bars:
        for x in np.arange(x0 + .12, x1 - .06, .14): flat(m, x, .7, x + .03, y1 - .12, z + .075, SILVER)
    flat(m, x0 + .08, .2, x1 - .08, .55, z + .075, IRON); m.box(x1 - .16, 1.05, z + .07, x1 - .1, 1.25, z + .12, SILVER)

def meter(m, x, y, z):
    m.box(x - .13, y, z, x + .13, y + .34, z + .1, '#9ea4a2'); m.rod((x, y + .2, z + .1), (x, y + .2, z + .13), .07, DARK, k=8)

def pipe(m, x, y0, y1, z, col=PIPE, r=.05):
    m.rod((x, y0, z), (x, y1, z), r, col, k=6)
    for y in np.arange(y0 + 1.5, y1, 2.6): m.box(x - r - .02, y, z - r - .04, x + r + .02, y + .07, z + r + .01, DARK)

def tank(m, x, y, z, r=.55, h=1.3, legs=.5):
    """stainless water tank on a steel stand"""
    for u in (-1, 1):
        for v in (-1, 1): m.box(x + u * r * .7 - .035, y, z + v * r * .7 - .035, x + u * r * .7 + .035, y + legs, z + v * r * .7 + .035, IRON)
    y += legs; m.box(x - r * .85, y - .05, z - r * .85, x + r * .85, y, z + r * .85, IRON)
    m.rod((x, y, z), (x, y + h, z), r, TANK, k=10)
    for f in (.33, .66): m.rod((x, y + h * f, z), (x, y + h * f + .035, z), r + .012, SILVER, k=10, caps=False)
    m.rod((x, y + h, z), (x, y + h + .18, z), r, SILVER, r * .25, k=10); m.rod((x, y + h + .16, z), (x, y + h + .26, z), r * .25, ZINC, k=8)

def sheet(m, a, b, c, d, col, rib, n, t=.022):
    """corrugated sheet a b (lower edge) c d, ribs running up from a-b to d-c; seen from the side where a b c d turn counterclockwise"""
    a, b, c, d = (np.array(v, float) for v in (a, b, c, d)); m.quad(a, b, c, d, col)
    f = np.cross(b - a, d - a); f /= np.linalg.norm(f); f *= .006
    w = t / np.linalg.norm(b - a) / 2
    for i in range(1, n):
        u = i / n; L = lambda s: a + (b - a) * s + f; H = lambda s: d + (c - d) * s + f
        m.quad(L(u - w), L(u + w), H(u + w), H(u - w), rib)

def awning(m, x0, x1, y, z, out=.55, drop=.22, col=ZINC, rib=SLAT, step=.28):
    """small sheet-metal canopy on a wall facing +z, high edge at y"""
    A, B, C, D = (x0, y - drop, z + out), (x1, y - drop, z + out), (x1, y, z), (x0, y, z)
    sheet(m, A, B, C, D, col, rib, max(2, int((x1 - x0) / step)))
    m.quad(D, C, B, A, '#7c8283')
    m.box(x0, y - drop - .05, z + out - .02, x1, y - drop, z + out + .01, rib)
    for x in (x0 + .06, x1 - .06): m.beam((x, y - .45, z), (x, y - drop, z + out - .05), .03, IRON)

def rail(m, pts, y, h=.9, step=.35, col=IRON):
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, z1 - z0); dx, dz = (x1 - x0) / L, (z1 - z0) / L; n = max(1, int(L / step))
        m.beam((x0, y + h, z0), (x1, y + h, z1), .05, col)
        for i in range(n + 1):                            # flat bars, seen from both sides
            x, z = x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n
            q = [(x - dx * .015, y, z - dz * .015), (x + dx * .015, y, z + dz * .015), (x + dx * .015, y + h, z + dz * .015), (x - dx * .015, y + h, z - dz * .015)]
            m.quad(*q, col); m.quad(*q[::-1], col)

def roof_slab(m, x0, x1, z0, z1, y, wall, cap, h=.55):
    m.box(x0, y - .15, z0, x1, y + .02, z1, CEMENT)
    for a, b, c, d in ((x0, x1, z0, z0 + .16), (x0, x1, z1 - .16, z1), (x0, x0 + .16, z0 + .16, z1 - .16), (x1 - .16, x1, z0 + .16, z1 - .16)):
        m.box(a, y, c, b, y + h, d, wall); m.box(a - .04, y + h, c - .04, b + .04, y + h + .08, d + .04, cap)

# ---------------------------------------------------------------- townhouse
def townhouse():
    m = Mesh(); W, f, b = 2.5, 3.6, -4.4
    TILE, JOINT, SIDE, SJ, TRIM = '#d8c6b0', '#b7a48f', '#bbb8b0', '#a19e96', '#e4dccd'
    G, H = 3.5, 3.15; top = G + 2 * H
    m.box(-W, -1, b, W, top, f, SIDE)
    m.box(-W - .01, -1, b - .01, W + .01, .35, f + .01, '#8d8a83')
    w, place = face(0, 0, f)
    flat(w, -W, .1, W, top, .012, TILE); grid(w, -W, W, G, top, .016, .3, .2, JOINT, .014)
    for x in (-W + .09, W - .09): w.box(x - .1, .1, 0, x + .1, top, .1, TILE)
    shutter(w, -2.2, .75, 2.65, .03); door(w, 1.15, 2.05, 2.45, .03)
    for i, x in enumerate((1.3, 1.6, 1.9)): flat(w, x - .1, 2.6, x + .1, 2.95, .05, DARK)
    for i in range(3): w.box(1.0, -.2, .0, 2.2, .3 - i * .1, .25 + i * .22, STONE)
    meter(w, .95, 1.25, .02); meter(w, 2.27, 1.25, .02)
    w.box(-W - .02, G - .22, 0, W + .02, G + .06, .34, TRIM)
    for k in range(2):
        y = G + k * H
        # balcony front: tiled parapet with a coping, sitting on the floor slab
        w.box(-W + .12, y, .02, W - .12, y + .95, .42, TILE); grid(w, -W + .12, W - .12, y + .06, y + .93, .422, .3, .2, JOINT, .014)
        w.box(-W + .08, y + .95, 0, W - .08, y + 1.05, .47, TRIM); w.box(-W + .08, y - .1, 0, W - .08, y + .04, .47, TRIM)
        flat(w, -W + .2, y + 1.05, W - .2, y + 2.7, .02, '#5a5650')       # shade of the balcony
        if k:
            win(w, -1.35, .75, y + 1.22, y + 2.55, .03, 4, True)
        else:
            win(w, -1.35, .75, y + 1.05, y + 2.55, .03, 3); cage(w, -1.45, .85, y + 1.05, y + 2.65, .05, .3, .17, ZINC)
            for x in (-1.15, -.35, .55):
                w.rod((x, y + 1.05, .34), (x, y + 1.24, .34), .11, '#a85b3c', .14, 8); w.ball((x, y + 1.38, .34), .19, '#4f7f3c', 6, 3, .8, .4, int(x * 10) + 20)
        win(w, 1.3, 2.1, y + 1.35, y + 2.45, .03, 2, True)
        ac(w, -1.95, y + 1.85, .02)
        w.box(-W, y + H - .25, 0, W, y + H - .12, .2, TRIM)
    pipe(w, W - .14, .1, top, .16); pipe(w, -W + .06, G, top, .12)
    place(m)
    w, place = face(90, W, 0)          # right side: bare plaster, one window
    grid(w, -f, -b, .4, top, .006, 0, 1.05, SJ, .012)
    for y in (G + 1.2, G + H + 1.2): win(w, .4, 1.4, y, y + 1.05, 0, 2, True)
    pipe(w, -f + .5, .1, top, .09); pipe(w, 3.4, .1, top + .4, .09)
    place(m)
    w, place = face(180, 0, b)
    for y in (1.3, G + 1.1, G + H + 1.1):
        for x in (-1.2, 1.2): win(w, x - .6, x + .6, y, y + 1.1, 0, 2, True)
    pipe(w, 2.2, .1, top, .09); place(m)
    roof_slab(m, -W, W, b, f, top, TILE, TRIM, .5)
    rail(m, [(-.4, f - .08), (W - .08, f - .08), (W - .08, b + .08)], top + .58, .5, .28)
    # rooftop room with a tin roof, door and awning
    y = top; m.box(-2.3, y, -1.6, .2, y + 2.3, 1.5, '#b9b6ae')
    sheet(m, (-2.5, y + 2.34, 1.75), (.4, y + 2.34, 1.75), (.4, y + 2.62, -1.85), (-2.5, y + 2.62, -1.85), ZINC, SLAT, 14)
    m.box(-2.5, y + 2.24, -1.85, .4, y + 2.34, 1.72, SLAT)
    w, place = face(0, 0, 1.5)
    door(w, -.75, 0, y + 1.95, 0, '#7f8a88', False); win(w, -1.9, -1.15, y + .9, y + 1.7, 0, 2)
    awning(w, -2.45, -.6, y + 2.2, 0, .85, .25); place(m)
    for x in (-2.4, -.75): m.rod((x, y, 2.28), (x, y + 1.93, 2.28), .025, IRON, k=5)
    m.rod((-1.6, y + 2.5, -.4), (-1.6, y + 2.75, -.4), .13, ZINC, k=10); m.ball((-1.6, y + 2.82, -.4), .2, SILVER, 10, 4, .6)
    tank(m, 1.5, top, -1.0, .6, 1.35, 1.6)
    m.box(1.1, top, -3.6, 1.9, top + .55, -3.0, WHITE)
    return m

# ---------------------------------------------------------------- walk-up apartment
def walkup_apartment():
    m = Mesh(); W, f, b = 6.0, 4.0, -4.5
    TILE, JOINT, BAND, SIDE, SJ = '#d6d0c4', '#b4aea2', '#b08f80', '#b6b3aa', '#9b988f'
    G, H = 3.3, 3.0; top = G + 4 * H
    m.box(-W, -1, b, W, top, f, SIDE)
    m.box(-W - .01, -1, b - .01, W + .01, .35, f + .01, '#8d8a83')
    w, place = face(0, 0, f)
    flat(w, -W, .1, W, top, .012, TILE); grid(w, -W, W, G, top, .016, .36, .24, JOINT, .012)
    for x in (-W + .08, W - .08): w.box(x - .08, .1, 0, x + .08, top, .07, TILE)
    for k in range(4):
        y = G + k * H
        for s in (-1, 1):
            flat(w, min(s * W, s * 1.15), y + .35, max(s * W, s * 1.15), y + .75, .022, BAND)
            flat(w, min(s * W, s * 1.15), y - .06, max(s * W, s * 1.15), y + .08, .024, CREAM)
            for j, x in enumerate((s * 2.35, s * 4.55)):
                win(w, x - .75, x + .75, y + 1.05, y + 2.3, .02, 3)
                cage(w, x - .9, x + .9, y + .82, y + 2.45, .02, .42, .15)
                for h in (.82, 1.12): flat(w, x - .9, y + h, x + .9, y + h + .06, .455, IRON)
                w.box(x - .9, y + 2.45, 0, x + .9, y + 2.5, .46, ZINC)
                if (k + j + (s > 0)) % 3 == 0 or (s > 0 and j == 0): ac(w, x + .35 * s, y + .22, .03)
        flat(w, -1.0, y - .06, 1.0, y + .08, .3, JOINT)
    # stair bay, proud of the wall, small windows at the half landings
    w.box(-1.0, 2.75, 0, 1.0, top + 1.3, .28, '#cbc5b9'); grid(w, -1.0, 1.0, 2.75, top + 1.3, .284, .36, .24, JOINT, .012)
    for x in (-1.02, .9): w.box(x, 2.75, 0, x + .12, top + 1.3, .36, CREAM)
    for k in range(5): win(w, -.45, .45, 3.75 + k * H, 4.65 + k * H, .29, 2)
    w.box(-1.1, top + 1.3, -.1, 1.1, top + 1.45, .45, CREAM)
    # ground floor
    for s in (-1, 1):
        shutter(w, min(s * 5.55, s * 4.05), max(s * 5.55, s * 4.05), 2.45, .02)
        win(w, s * 2.85 - .7, s * 2.85 + .7, 1.05, 2.3, .02, 2, True)
        awning(w, min(s * 6.0, s * 2.3), max(s * 6.0, s * 2.3), 3.2, 0, .7, .28, '#93a7a0', '#738a83')
        meter(w, s * 3.8, 1.2, .02); meter(w, s * 1.75, 1.2, .02)
    door(w, -.85, -.04, 2.35, .03); door(w, .04, .85, 2.35, .03)
    w.box(-1.25, 2.55, 0, 1.25, 2.72, .9, STONE); w.box(-1.6, -.2, 0, 1.6, .18, .7, STONE)
    for x in (-5.82, 1.2, 5.82): pipe(w, x, .1, top, .11)
    place(m)
    for deg, x in ((90, W), (-90, -W)):
        w, place = face(deg, x, 0)
        half = (b, f) if deg < 0 else (-f, -b)
        grid(w, *half, .4, top, .006, 0, 1.0, SJ, .012)
        for k in range(4):
            y = G + k * H
            win(w, -1.9, -.7, y + 1.1, y + 2.2, 0, 2, True)
            if deg > 0: win(w, 2.0, 2.9, y + 1.1, y + 2.2, 0, 2, True)
        pipe(w, .8, .1, top, .09); place(m)
    w, place = face(180, 0, b)
    for k in range(5):
        y = 1.2 + k * 3.05
        for x in (-4.2, -1.4, 1.4, 4.2): win(w, x - .7, x + .7, y, y + 1.15, 0, 2, True)
    for x in (-5.6, 0, 5.6): pipe(w, x, .1, top, .09)
    place(m)
    roof_slab(m, -W, W, b, f, top, TILE, CREAM, .6)
    # rooftop addition: green-grey sheet walls, low gable roof
    y = top; x0, x1, z0, z1 = -5.7, 2.7, -3.6, 3.2
    m.box(x0, y, z0, x1, y + 2.3, z1, '#8fa29a')
    for deg, ox, oz, u0, u1 in ((0, 0, z1, x0, x1), (180, 0, z0, -x1, -x0), (-90, x0, 0, z0, z1), (90, x1, 0, -z1, -z0)):
        w, place = face(deg, ox, oz); grid(w, u0, u1, y, y + 2.3, .006, .2, 0, '#718680', .035)
        if deg == 0:
            flat(w, -3.4, y, -1.4, y + 2.3, .012, '#8198a8'); grid(w, -3.4, -1.4, y, y + 2.3, .016, .2, 0, '#677f90', .035)
            for x in (-4.6, .9, 2.0): win(w, x - .45, x + .45, y + 1.0, y + 1.75, .02, 2)
            door(w, -2.9, -2.1, y + 1.95, .02, '#7f8a88', False)
        place(m)
    r0, r1, zc = y + 2.35, y + 3.05, (z0 + z1) / 2; blue, rib = '#7d93a3', '#627889'
    sheet(m, (x0 - .2, r0, z1 + .3), (x1 + .2, r0, z1 + .3), (x1 + .2, r1, zc), (x0 - .2, r1, zc), blue, rib, 34, .04)
    sheet(m, (x1 + .2, r0, z0 - .3), (x0 - .2, r0, z0 - .3), (x0 - .2, r1, zc), (x1 + .2, r1, zc), blue, rib, 34, .04)
    for x, s in ((x0, -1), (x1, 1)):
        t = [(x, r0 - .05, z1), (x, r0 - .05, z0), (x, r1, zc)]; m.tri(*(t if s > 0 else t[::-1]), '#8fa29a')
    m.box(x0 - .25, r1 - .03, zc - .1, x1 + .25, r1 + .08, zc + .1, ZINC)
    m.box(x0 - .2, r0 - .1, z1 + .22, x1 + .2, r0, z1 + .3, rib)
    tank(m, 3.8, top, .6, .52, 1.3, 1.3); tank(m, 5.1, top, .6, .52, 1.3, 1.3)
    rail(m, [(2.8, f - .08), (W - .08, f - .08), (W - .08, b + .08), (2.8, b + .08)], top + .68, .4, .5)
    return m

# ---------------------------------------------------------------- lift tower
def highrise_apartment():
    m = Mesh(); W, f, b = 11.0, 7.0, -7.0
    TILE, JOINT, BEIGE, TRIM, BASE, BJ = '#ab755d', '#936250', '#d6ccba', '#e6dfd0', '#77716a', '#5f5a54'
    G, H, N = 6.2, 2.75, 11; top = G + N * H
    m.box(-W, -1, b, W, G, f, BASE); m.box(-W, G, b, W, top, f, TILE)
    def shaft(w, u0, u1):                              # joints, floor lines and corner piers of one side
        grid(w, u0, u1, G, top, .006, 0, .25, JOINT, .014)
        grid(w, u0, u1, .1, G, .006, 1.0, .8, BJ, .025)
        for x in (u0, u1 - .5): w.box(x, G, 0, x + .5, top + .2, .16, BEIGE)
        w.box(u0 - .02, G - .2, 0, u1 + .02, G + .15, .28, TRIM)
        w.box(u0, G + 9 * H - .12, 0, u1, G + 9 * H + .12, .24, TRIM)
    TOPW = G + (N - 1) * H
    w, place = face(0, 0, f); shaft(w, -W, W)
    for x0, x1 in ((-W + .5, -4.5), (4.5, W - .5)): flat(w, x0, TOPW + .2, x1, top, .02, BEIGE)
    for x in (-4.5, 4.1): w.box(x, G, 0, x + .4, top + .2, .24, BEIGE)
    for k in range(N):
        y = G + k * H
        for s in (-1, 1):                              # flank bays: two windows and an outdoor unit
            win(w, s * 8.6 - 1.1, s * 8.6 + 1.1, y + .9, y + 2.2, .02, 2, frame=BEIGE, sill=TRIM)
            win(w, s * 5.9 - .65, s * 5.9 + .65, y + 1.05, y + 2.2, .02, 2, frame=BEIGE, sill=TRIM)
            w.box(s * 7.3 - 2.6, y + .12, 0, s * 7.3 + 2.6, y + .26, .4, BEIGE); ac(w, s * 5.9, y + .28, .04)
        flat(w, -4.1, y + .15, 4.1, y + 2.55, .012, '#514a45')
        for x in (-2.75, 0, 2.75): flat(w, x - 1.05, y + .2, x + 1.05, y + 2.2, .03, GLASS); flat(w, x - .03, y + .2, x + .03, y + 2.2, .034, SILVER)
        for x in (-1.38, 1.38): w.box(x - .12, y, 0, x + .12, y + H, .55, BEIGE)
        w.box(-4.1, y - .1, 0, 4.1, y + .16, .72, TRIM)
        rail(w, [(-4.08, .66), (4.08, .66)], y + .16, .85, .55, '#4d5254')
    # podium: two floors of dark stone, shopfront glass, glass canopy over the entrance
    for x0, x1 in ((-10.2, -7.4), (-6.8, -3.9), (3.9, 6.8), (7.4, 10.2)):
        glazing(w, x0, x1, .35, 2.6, .08, 3); glazing(w, x0, x1, 3.9, 5.6, .08, 3)
    glazing(w, -2.3, 2.3, .15, 2.7, .08, 4); glazing(w, -2.3, 2.3, 3.9, 5.6, .08, 4)
    for x in (-11.0, -7.3, -3.2, 2.8, 6.9, 10.6): w.box(x, .1, 0, x + .4, G - .2, .25, BASE)
    w.box(-3.6, 3.0, 0, 3.6, 3.14, 1.9, '#8fa9ad'); w.box(-3.65, 3.0, 1.82, 3.65, 3.2, 1.95, SILVER)
    for x in (-3.5, -1.2, 1.2, 3.5): w.box(x - .04, 3.12, 0, x + .04, 3.18, 1.9, SILVER)
    for x in (-3.3, 3.3): w.rod((x, .1, 1.7), (x, 3.0, 1.7), .08, SILVER, k=8)
    w.box(-4.0, -.3, 0, 4.0, .2, 1.3, STONE); door(w, 9.0, 9.8, 2.2, .3, '#a0453a', False)
    place(m)
    for deg, x, z in ((90, W, 0), (-90, -W, 0), (180, 0, b)):
        u = 7.0 if deg != 180 else 11.0
        w, place = face(deg, x, z); shaft(w, -u, u); flat(w, -u + .5, TOPW + .2, u - .5, top, .02, BEIGE)
        for x_ in (-u / 2 - .2, u / 2 - .2): w.box(x_, G, 0, x_ + .4, top + .2, .2, BEIGE)
        for k in range(N):
            y = G + k * H
            for c in (-u * .7, u * .7):
                win(w, c - .7, c + .7, y + 1.0, y + 2.3, .02, 2, frame=BEIGE, sill=TRIM)
            win(w, -.55, .55, y + 1.2, y + 2.2, .02, 2, frame=BEIGE, sill=TRIM)
            if k % 2 == 0: ac(w, -1.55, y + .5, .03)
        for c in (-u * .6, 0, u * .6): glazing(w, c - .9, c + .9, 3.9, 5.5, .08, 2)
        place(m)
    # crown: cornice, parapet, portico frame and the lift and tank rooms
    m.box(-W - .35, top, b - .35, W + .35, top + .3, f + .35, TRIM)
    roof_slab(m, -W, W, b, f, top + .45, BEIGE, TRIM, 1.0)
    y = top + .3
    for x in (-4.5, -1.6, 1.2, 4.1): m.box(x, y, f - .3, x + .4, y + 2.6, f + .28, BEIGE)
    m.box(-4.75, y + 2.6, f - .5, 4.75, y + 2.95, f + .45, TRIM)
    y = top + .45
    m.box(-3.4, y, -3.2, 3.4, y + 3.2, 2.2, BEIGE); m.box(-3.7, y + 3.2, -3.5, 3.7, y + 3.45, 2.5, TRIM)
    m.box(-2.2, y + 3.45, -2.4, 2.2, y + 5.2, 1.2, BEIGE); m.box(-2.45, y + 5.2, -2.65, 2.45, y + 5.4, 1.45, TRIM)
    for x in (-1.7, -.6, .5, 1.6): m.box(x, y + 3.9, 1.2, x + .25, y + 4.85, 1.26, '#57514b')
    for x in (-2.4, 0, 2.4): win(m, x - .5, x + .5, y + 1.2, y + 2.3, 2.2, 2, frame=BEIGE, sill=TRIM)
    for x in (-7.8, 7.8): tank(m, x, y, -4.0, .7, 1.4, .6)
    return m

# ---------------------------------------------------------------- three-sided courtyard house (sanheyuan)
BRICK, MORTAR, ROOF, RIB, RIDGE, PLINTH, WOODR, PLASTER = '#a8563f', '#c4a08a', '#b4613f', '#94492f', '#6f665f', '#9b968a', '#6e3b2a', '#d9d0bd'

def bricks(w, u0, u1, y1):
    grid(w, u0, u1, .75, y1, .008, 0, .17, MORTAR, .012)
    flat(w, u0, .1, u1, .75, .012, PLINTH); grid(w, u0, u1, .1, .75, .016, .55, .32, '#7f7a70', .02)

def ridge(m, a, b, rise=.45, col=RIDGE):
    """swallowtail ridge from a to b: flat in the middle, sweeping up into two forked tips"""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); n = 10
    P = [a + (b - a) * i / n + (0, rise * abs(2 * i / n - 1) ** 3, 0) for i in range(n + 1)]
    for i, (p, q) in enumerate(zip(P, P[1:])):
        m.beam(p, q + (q - p) * .06, .22, col, .2); m.beam(p + (0, .13, 0), q + (0, .13, 0) + (q - p) * .06, .3, '#8a4a38', .07)
    for p, q in zip(P, P[1:]):                            # fill between the roof and the sweep
        p0, q0 = (p[0], a[1] - .1, p[2]), (q[0], a[1] - .1, q[2]); m.quad(p0, q0, q, p, '#d9d0bd'); m.quad(q0, p0, p, q, '#d9d0bd')
    for end, s in ((P[0], -1), (P[-1], 1)):
        side = np.cross((0, 1, 0), d)
        for k in (-1, 1): m.rod(end + (0, .08, 0), end + s * d * .55 + side * k * .14 + (0, .5, 0), .09, col, .02, k=5)

def tiled(m, a, b, c, d, step=.4):
    """roof slope a b (eave) c d (ridge): dark underside, rows of half-round tiles, an eave board"""
    a, b, c, d = (np.array(v, float) for v in (a, b, c, d)); m.quad(a, b, c, d, ROOF)
    dn = np.array((0, .08, 0)); m.quad(d - dn, c - dn, b - dn, a - dn, WOODR)
    n = max(2, int(np.linalg.norm(b - a) / step))
    for i in range(n + 1):
        u = i / n; p, q = a + (b - a) * u, d + (c - d) * u
        x = np.cross(q - p, (0, 1, 0)); x /= np.linalg.norm(x); x *= .065; hi = np.array((0, .085, 0))
        m.quad(p - x + hi, p + x + hi, q + x + hi, q - x + hi, RIB); m.quad(p + x, q + x, q + x + hi, p + x + hi, '#7d3f2a'); m.quad(q - x, p - x, p - x + hi, q - x + hi, '#7d3f2a')
        m.quad(p - x - hi * .6, p + x - hi * .6, p + x + hi, p - x + hi, '#7f8a7c')
    m.beam(a - dn / 2, b - dn / 2, .08, WOODR, .1)

def hall(m, x0, x1, z0, z1, h, rise, over=.55, tail=.45):
    """brick room with a gable roof, ridge along x, eaves front and back"""
    zc = (z0 + z1) / 2; top = h + rise
    m.box(x0, -1, z0, x1, h, z1, BRICK)
    for deg, ox, oz, u0, u1 in ((0, 0, z1, x0, x1), (180, 0, z0, -x1, -x0), (-90, x0, 0, z0, z1), (90, x1, 0, -z1, -z0)):
        w, place = face(deg, ox, oz); bricks(w, u0, u1, h); place(m)
    for x, s in ((x0, -1), (x1, 1)):
        t = [(x, h, z1), (x, h, z0), (x, top, zc)]; m.tri(*(t if s > 0 else t[::-1]), BRICK)
        for z in (z0, z1): m.beam((x + s * .06, h + .05, z), (x + s * .06, top + .05, zc), .3, RIDGE, .14, up=(1, 0, 0))
        m.box(x - .06, h + rise * .35, zc - .28, x + .06, h + rise * .35 + .5, zc + .28, PLASTER)
    k = over / ((z1 - z0) / 2); e = h - rise * k + .1
    tiled(m, (x0 - .12, e, z1 + over), (x1 + .12, e, z1 + over), (x1 + .12, top + .1, zc), (x0 - .12, top + .1, zc))
    tiled(m, (x1 + .12, e, z0 - over), (x0 - .12, e, z0 - over), (x0 - .12, top + .1, zc), (x1 + .12, top + .1, zc))
    ridge(m, (x0 - .2, top + .2, zc), (x1 + .2, top + .2, zc), tail)

def hole(w, x, y0, y1, hw, bars=4):
    """stone-framed window with upright wooden bars"""
    w.box(x - hw - .1, y0 - .1, 0, x + hw + .1, y1 + .1, .06, PLINTH); flat(w, x - hw, y0, x + hw, y1, .065, '#2c2723')
    for i in range(1, bars): u = x - hw + 2 * hw * i / bars; w.box(u - .025, y0, .05, u + .025, y1, .09, WOODR)

def red_door(w, x, y1, hw, lintel=True):
    w.box(x - hw - .14, .1, 0, x + hw + .14, y1 + .14, .06, PLINTH); flat(w, x - hw, .25, x + hw, y1, .065, '#3a2a22')
    for s in (-1, 1): w.box(min(x + s * hw, x + s * .03), .25, .04, max(x + s * hw, x + s * .03), y1, .085, WOODR)
    w.box(x - hw, .1, 0, x + hw, .25, .14, PLINTH)
    if lintel: flat(w, x - hw, y1 + .2, x + hw, y1 + .48, .02, '#b23a2c')
    for s in (-1, 1): flat(w, min(x + s * (hw + .18), x + s * (hw + .36)), .9, max(x + s * (hw + .18), x + s * (hw + .36)), y1 - .1, .022, '#b23a2c')

def sanheyuan():
    m = Mesh()
    m.box(-11, -1, -8.5, 11, .08, 9, '#b0aa9c')
    for i in range(9):                                 # flagstones in the courtyard
        for j in range(10):
            x, z = -5.4 + i * 1.2, -2.2 + j * 1.12
            m.quad((x, .09, z), (x, .09, z + 1.06), (x + 1.14, .09, z + 1.06), (x + 1.14, .09, z), ('#c2bcae', '#b9b3a5', '#c7c1b4')[(i * 2 + j) % 3])
    hall(m, -5.0, 5.0, -8.0, -3.6, 3.4, 1.5, .75, .6)     # main hall
    for s in (-1, 1): hall(m, min(s * 5.0, s * 9.0), max(s * 5.0, s * 9.0), -7.8, -4.0, 2.85, 1.2, .5, .28)
    w, place = face(0, 0, -3.6)
    red_door(w, 0, 2.3, .75)
    for x in (-3.7, 3.7): hole(w, x, 1.15, 2.15, .5)
    for x in (-2.1, 2.1): red_door(w, x, 2.1, .45, False)
    for x in (-.95, .95):
        w.rod((x, 2.45, .35), (x, 2.8, .35), .17, '#c23b2b', k=10); w.rod((x, 2.8, .35), (x, 2.9, .35), .07, '#d9a93a', k=8)
    w.box(-1.6, -.2, 0, 1.6, .22, .8, PLINTH)
    place(m)
    w, place = face(0, 0, -4.0)
    for s in (-1, 1): hole(w, s * 7.1, 1.05, 1.9, .45)
    place(m)
    # wings: gable end toward the road, doors and windows on the courtyard side
    for s in (-1, 1):
        cx = s * 7.4; hw, z0, z1, h, rise = 1.9, -3.6, 7.6, 2.7, 1.15
        x0, x1 = cx - hw, cx + hw; top = h + rise
        m.box(x0, -1, z0, x1, h, z1, BRICK)
        for deg, ox, oz, u0, u1 in ((0, 0, z1, x0, x1), (-90, x0, 0, z0, z1), (90, x1, 0, -z1, -z0)):
            w, place = face(deg, ox, oz); bricks(w, u0, u1, h)
            if deg == 0:
                hole(w, cx - .8, 1.05, 1.85, .38); hole(w, cx + .8, 1.05, 1.85, .38)
            elif deg == -90 * s:                        # courtyard side
                sg = 1 if deg > 0 else -1
                for z in (-1.6, 2.0, 5.6): red_door(w, -sg * z, 2.05, .45, False)
                for z in (.2, 3.8): hole(w, -sg * z, 1.1, 1.95, .42)
            else:
                for z in (-1.5, 2.0, 5.5): hole(w, -z if deg > 0 else z, 1.15, 1.85, .35)
            place(m)
        t = [(x0, h, z1), (x1, h, z1), (cx, top, z1)]; m.tri(*t, BRICK)
        for x in (x0, x1): m.beam((x, h + .05, z1 + .08), (cx, top + .08, z1 + .08), .14, RIDGE, .32, up=(0, 0, 1))
        m.rod((cx, h + .4, z1), (cx, h + .4, z1 + .05), .26, PLASTER, k=10)
        e = h - rise * .45 / hw + .1
        tiled(m, (cx + hw + .45, e, z1 + .25), (cx + hw + .45, e, z0), (cx, top + .1, z0), (cx, top + .1, z1 + .25))
        tiled(m, (cx - hw - .45, e, z0), (cx - hw - .45, e, z1 + .25), (cx, top + .1, z1 + .25), (cx, top + .1, z0))
        ridge(m, (cx, top + .2, z0 - .2), (cx, top + .2, z1 + .35), .32)
    # porch on posts along the left wing's courtyard side
    tiled(m, (-3.9, 2.2, -1.6), (-3.9, 2.2, 6.6), (-5.3, 2.72, 6.6), (-5.3, 2.72, -1.6), .32)
    for z in (-1.45, .55, 2.55, 4.55, 6.45):
        m.rod((-4.1, .08, z), (-4.1, 2.18, z), .09, WOODR, k=8); m.box(-4.25, .08, z - .15, -3.95, .28, z + .15, PLINTH)
    for x, z in ((-2.4, -2.9), (2.4, -2.9), (5.0, 7.0)): pot(m, x, z, .3, .5)
    return m

# ---------------------------------------------------------------- sheet-metal house
def tin_house_2f():
    m = Mesh(); W, f, b = 3.3, 2.8, -2.8
    ZN, ZR, GN, GR, BL, BR = '#b9bdba', '#999f9d', '#93ab98', '#77907c', '#7397ac', '#5d7f93'
    G, eave, peak = 3.0, 5.7, 6.55
    m.box(-W, -1, b, W, eave, f, ZN)
    m.box(-W - .03, -1, b - .03, W + .03, .2, f + .03, CEMENT)
    def skin(w, u0, u1, patches, seed):
        r = np.random.default_rng(seed)
        for x0, x1, y0, y1, c, rc in [(u0, u1, .2, eave, ZN, ZR)] + patches:
            z = .006 if x0 == u0 and x1 == u1 else .014
            flat(w, x0, y0, x1, y1, z, c); grid(w, x0, x1, y0, y1, z + .002, .19, 0, rc, .035)
        for _ in range(18):                             # rust runs
            x = u0 + .1 + r.random() * (u1 - u0 - .3); y = (G, .2, eave)[int(r.integers(3))]; h = .2 + r.random() * .6
            y0, y1 = (y - h, y) if y > 1 else (y, y + h * .6)
            w.tri((x, y1, .022), (x + .03, y0, .022), (x + .09, y1, .022), RUST) if y > 1 else w.tri((x, y0, .022), (x + .12, y0, .022), (x + .05, y1, .022), RUST)
        for x in (u0, u1): w.box(x - .05, .2, -.02, x + .05, eave, .06, PIPE)
    w, place = face(0, 0, f)
    skin(w, -W, W, [(-W, -1.5, .2, eave, GN, GR), (.2, 1.6, G, eave, BL, BR), (-.2, .9, .2, G, ZN, ZR)], 1)
    shutter(w, -2.95, -.75, 2.3, .03, '#a9b5ae', '#83928a'); door(w, -.35, .55, 2.25, .03, '#8a9698', False)
    win(w, 1.15, 2.45, 1.05, 2.05, .03, 3, True)
    meter(w, .85, 1.1, .03); meter(w, 2.85, .8, .03)
    w.box(.1 - .09, 2.55, 0, .1 + .09, 2.66, .25, DARK)
    awning(w, -W - .15, W + .15, 3.22, .02, .75, .3, ZN, ZR)
    for x0, x1 in ((-2.35, -1.15), (.45, 1.75)):
        win(w, x0, x1, 4.0, 5.0, .03, 3, True); awning(w, x0 - .25, x1 + .25, 5.4, .02, .45, .18, ZN, ZR)
    ac(w, 2.35, 3.4, .03)
    for i in range(3): w.box(-.5, -.2, 0, .7, .24 - i * .08, .2 + i * .18, STONE)
    pipe(w, -W + .1, .2, eave, .08)
    place(m)
    for deg, x, z, u, seed, pt in ((90, W, 0, 2.8, 2, [(-.2, 1.4, .2, eave, BL, BR)]), (-90, -W, 0, 2.8, 3, [(-2.8, -.9, .2, eave, GN, GR)]), (180, 0, b, 3.3, 4, [(-1.4, .6, .2, eave, GN, GR)])):
        w, place = face(deg, x, z); skin(w, -u, u, pt, seed)
        if deg == -90: win(w, -.6, .6, 4.0, 5.0, .03, 2, True); awning(w, -.85, .85, 5.35, .02, .45, .18, ZN, ZR)
        if deg == 180:
            for x_ in (-1.6, 1.6): win(w, x_ - .5, x_ + .5, 4.0, 4.9, .03, 2, True); win(w, x_ - .5, x_ + .5, 1.2, 2.1, .03, 2, True)
        if deg == 90:
            door(w, .35, 1.25, 5.0, .03, '#8d999a', False)     # upstairs door, its foot hidden under the landing
            awning(w, .1, 1.55, 5.45, .02, .7, .22, ZN, ZR); win(w, -1.7, -.7, 1.2, 2.0, .03, 2, True)
        place(m)
    # the upstairs door sill sits at the landing: cover the part of the leaf below it
    y1 = 3.05; m.box(W + .02, G - .05, -1.3, W + 1.15, y1, -.1, IRON)
    # steel stair up the right side, from the front down
    n = 14; z0, z1 = f + .45, -.1
    for i in range(n):
        t = (i + 1) / (n + 1); y = y1 * t; z = z0 + (z1 - z0) * t
        m.box(W + .12, y - .04, z - .11, W + 1.1, y, z + .11, RUST)
    for x in (W + .1, W + 1.12):
        m.beam((x, 0, z0 + .1), (x, y1, z1), .06, IRON, .2)
    m.beam((W + 1.12, .95, z0), (W + 1.12, y1 + .95, z1), .05, IRON)
    for i in range(0, 6):
        t = i / 5; y = y1 * t; z = z0 + (z1 - z0) * t; m.beam((W + 1.12, y, z), (W + 1.12, y + .95, z), .03, IRON, up=(0, 0, 1))
    rail(m, [(W + 1.12, -.1), (W + 1.12, -1.3), (W + .05, -1.3)], y1, .95, .3)
    for z in (-.15, -1.25): m.beam((W + 1.08, -.3, z), (W + 1.08, y1, z), .07, IRON, up=(0, 0, 1))
    # roof: ridge along x, gables on the sides
    o = .25; e = eave - (peak - eave) * .3 / 2.8
    sheet(m, (-W - o, e + .05, f + .3), (W + o, e + .05, f + .3), (W + o, peak + .05, 0), (-W - o, peak + .05, 0), '#a9aeac', '#858b89', 32, .045)
    sheet(m, (W + o, e + .05, b - .3), (-W - o, e + .05, b - .3), (-W - o, peak + .05, 0), (W + o, peak + .05, 0), '#a9aeac', '#858b89', 32, .045)
    for u0, u1, c in ((-2.6, -1.5, '#9a8577'), (.5, 1.3, '#8fa1ac'), (2.3, 2.8, '#9a8577')):   # patched and rusted sheets
        P = lambda x, t: (x, e + .062 + (peak - e) * t, (f + .3) * (1 - t)); m.quad(P(u0, .02), P(u1, .02), P(u1, .5), P(u0, .5), c)
    m.box(-W - o, e - .08, f + .24, W + o, e + .05, f + .31, ZR); m.box(-W - o, e - .08, b - .31, W + o, e + .05, b - .24, ZR)
    for x, s in ((-W, -1), (W, 1)):
        t = [(x, eave, f), (x, eave, b), (x, peak, 0)]; m.tri(*(t if s > 0 else t[::-1]), ZN)
        for z in (f + .3, b - .3): m.beam((x + s * o, e, z), (x + s * o, peak + .02, 0), .06, ZR, .12, up=(1, 0, 0))
    m.box(-W - o, peak, -.12, W + o, peak + .1, .12, ZN)
    tank(m, -1.7, peak - .35, .2, .45, .95, .75)
    m.rod((1.9, peak - .1, 0), (1.9, peak + .3, 0), .16, ZINC, k=10); m.ball((1.9, peak + .42, 0), .28, SILVER, 12, 5, .65)
    return m

MODELS = [(townhouse, '透天厝', {'vehicles/scooter': [[-1.6, .0, 4.5, 100]]}),
          (walkup_apartment, '老公寓', {'vehicles/scooter': [[x, .0, 5.1, 180] for x in (-5.0, -4.0, 4.0, 5.0)]}),
          (highrise_apartment, '電梯大樓', {}),
          (sanheyuan, '三合院', {}),
          (tin_house_2f, '鐵皮屋', {})]

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    cat = ix['categories'].setdefault('homes', {'zh': '住宅', 'items': {}})
    for fn, zh, sockets in MODELS:
        item = {'zh': zh, **fn().save('homes', fn.__name__)}
        if sockets: item['sockets'] = sockets
        cat['items'][fn.__name__] = item; print(fn.__name__, item['tris'], item['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
