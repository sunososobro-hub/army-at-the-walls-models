"""Buildings, ruins, harbour parts, air-raid gear."""
import math
import numpy as np
from kit import Model, lin, quat

BRICK, BRICK_IN, STONE, PLASTER, TILE, WOOD, WOOD_D, CHAR, ASH, SOOT = '#7d4a3b', '#94806e', '#a89d8a', '#b3a58c', '#4c4f55', '#6d5038', '#4a3628', '#241d1a', '#6f6a64', np.array([.012, .011, .011])
IRON, RUST, CONC = '#4d5357', '#6e4630', '#8d8a82'

def soot(m, amount):
    """amount(point) 0..1: how burnt"""
    m.shade(lambda p, c: c * (1 - a) + SOOT * a if (a := min(.93, max(0, amount(p)))) else c)
def wobble(x, z=0, s=1.7): return math.sin(x * s + 1.3) * .5 + math.sin(x * s * 2.3 + z * 1.9) * .3 + math.sin(z * s * 1.4 + 2) * .3

def tiles(m, w, z0, y0, z1, y1, col, step=.3, keep=lambda x, t: True, thick=.09, n=1):
    """tiled slope from the eave (z0, y0) up to the ridge (z1, y1), across x; keep(x, t) leaves holes"""
    k = max(2, round(w / step / (1, 2, 4)[min(m.lod, 2)])); dx = w / k; d = np.array([0, y1 - y0, z1 - z0], float); d /= np.linalg.norm(d); s = 1 if z0 > z1 else -1; up = np.array([0, d[2] * -s, d[1] * s]) * s; up = up if up[1] > 0 else -up
    for i in range(k):
        for q in range(n):
            x, t0, t1 = -w / 2 + (i + .5) * dx, q / n, (q + 1) / n
            if not keep(x, (t0 + t1) / 2): continue
            a, b = np.array([x, y0 + (y1 - y0) * t0, z0 + (z1 - z0) * t0]), np.array([x, y0 + (y1 - y0) * t1, z0 + (z1 - z0) * t1]); c = m.vary(col, .16); h, r, u = dx / 2, dx * .27, np.array([1., 0, 0])
            def q4(p, r2, e, f, cc):          # strip between two cross-section points, facing up
                P = [a + p, a + r2, b + r2, b + p]; m.poly(P if s > 0 else P[::-1], cc)
            L, M1, M2, R = -u * h, -u * r + up * .015, u * r + up * .015, u * h; T1, T2 = -u * r * .55 + up * r * .85, u * r * .55 + up * r * .85
            for p, r2, cc in ((L, M1, c * .72), (M1, T1, c), (T1, T2, c * 1.08), (T2, M2, c), (M2, R, c * .72)): q4(p, r2, a, b, cc)
            P = [a + L - up * thick, a + R - up * thick, a + R, a + T2, a + T1, a + L]; m.poly(P if s > 0 else P[::-1], c * .8)
            P = [a + L - up * thick, b + L - up * thick, b + R - up * thick, a + R - up * thick]; m.poly(P if s > 0 else P[::-1], lin(WOOD_D))
            if n > 1: P = [b + R - up * thick, b + L - up * thick, b + L, b + T1, b + T2, b + R]; m.poly(P if s > 0 else P[::-1], c * .8)

def window(m, x, y, w, h, z, glass=True, bars=2, broken=False):
    f = .09
    for sx in (-1, 1): m.box((x + sx * (w / 2 - f / 2), y + h / 2, z), (f, h, .1), WOOD_D)
    for yy in (y + f / 2, y + h - f / 2, y + h * .62): m.box((x, yy, z), (w - 2 * f, f, .09), WOOD_D)
    if m.lod < 2:
        for i in range(bars): m.box((x - w / 2 + (i + 1) * w / (bars + 1), y + h / 2, z), (.045, h - .1, .06), WOOD_D)
    if glass: m.poly([(x - w / 2, y, z - .03), (x + w / 2, y, z - .03), (x + w / 2, y + h, z - .03), (x - w / 2, y + h, z - .03)], '#2b3338')

W, D, H1, H2 = 4.8, 9., 3.6, 7.2                      # shophouse: width, depth, floor heights
def shophouse(lod, ruin=False, seed=3):
    m = Model(lod, seed); r = m.r; ZF, ZB, A = D / 2, -D / 2, 2.4    # front, back, depth of the arcade
    top = (lambda x, z=0: 9e9) if not ruin else (lambda x, z=0: 5.3 + 1.7 * wobble(x + z * .7, z) - (z < 0) * 1.1 + (x < -1.6) * 1.2)
    wins = [(-1.45, .95), (0, 1.15), (1.45, .95)]
    # upper front wall and its trims
    with m.at((0, H1 + .3, ZF - .15)): m.blocks(W, 3.3, .3, lambda x, y: y + H1 + .3 < top(x, ZF), BRICK, bw=.5, bh=.25, back=BRICK_IN, holes=[(cx - w / 2, cx + w / 2, .85, 2.75) for cx, w in wins])
    for cx, w in wins:
        if top(cx, ZF) > H1 + 1.2: m.box((cx, H1 + 1.1, ZF + .04), (w + .3, .14, .2), STONE, bev=.02)
        if top(cx, ZF) > H1 + 3.4:
            m.box((cx, H1 + 3.15, ZF + .03), (w + .3, .22, .14), STONE, bev=.02); m.box((cx, H1 + 3.18, ZF + .06), (.22, .34, .16), STONE, top=1.25)
        if not ruin: window(m, cx, H1 + 1.16, w, 1.88, ZF - .12)
        elif top(cx, ZF) > H1 + 2.4: m.box((cx - w / 2 + .05, H1 + 1.95, ZF - .12), (.1, 1.5, .1), CHAR); m.box((cx, H1 + 1.9, ZF - .12), (w, .08, .08), CHAR, (0, 0, 14))
    m.box((0, H1 + .12, ZF - .13), (W, .36, .42), STONE, bev=.03); m.box((0, H1 + .34, ZF - .08), (W, .1, .5), STONE)
    # arcade: two brick piers, stone feet and caps, flat arch
    for sx in (-1, 1):
        x = sx * (W / 2 - .3); m.box((x, .2, ZF - .32), (.68, .4, .7), STONE, bev=.04)
        with m.at((x, .4, ZF - .32)): m.blocks(.56, 2.55, .56, lambda *a: True, BRICK, bw=.56, bh=.25)
        m.box((x, 3.02, ZF - .32), (.7, .16, .72), STONE, bev=.03)
        for i, (px, py) in enumerate(((.42, 3.18), (.75, 3.3))): m.box((sx * (W / 2 - .3 - px + .1), py, ZF - .2), (.42, .3 - .1 * i, .3), m.vary(BRICK))
    m.box((0, 3.27, ZF - .2), (W, .36, .32), BRICK); m.box((0, 3.05, ZF - .62), (W - .6, .16, .2), WOOD_D if not ruin else CHAR)
    if not ruin:
        m.box((0, 3.28, ZF + .02), (2.5, .5, .1), WOOD_D, bev=.02); m.box((0, 3.28, ZF + .075), (2.3, .34, .03), '#7a6a4e')
    # ground floor shop front, set back
    z = ZF - A
    for i, x in enumerate(np.linspace(-W / 2 + .35, W / 2 - .35, 9 if lod == 0 else 5)):
        w = (W - .3) / (9 if lod == 0 else 5) - .03; gone = ruin and r.random() < .4
        if gone: continue
        hgt = 2.35 if not ruin else r.uniform(.7, 2.35); m.box((x, .12 + hgt / 2, z), (w, hgt, .07), m.vary(WOOD if not ruin else CHAR, .2), (0, 0, r.uniform(-5, 5) if ruin else 0))
    m.box((0, 2.56, z), (W - .3, .16, .16), WOOD_D if not ruin else CHAR); m.box((0, .06, z), (W - .3, .14, .2), STONE)
    if not ruin: m.box((0, 3.05, z - .02), (W - .3, .85, .08), PLASTER)
    m.box((0, .06, (ZF + z) / 2), (W, .12, A), CONC, bev=.02)
    # side and back walls
    for sx in (-1, 1):
        with m.at((sx * (W / 2 - .13), 0, -.35), (0, 90 * sx, 0)):
            e = (D - .75) / 2; q = ZF - A + .1 + .35       # the arcade is open at the side
            m.blocks(D - .75, 9, .24, (lambda x, y, sx=sx: y < top(sx * 2.4, -x * sx - .35)) if ruin else None, BRICK if ruin else PLASTER if sx < 0 else BRICK, bw=.75, bh=.3, holes=[(-e - 1, -q, -1, 3.45) if sx > 0 else (q, e + 1, -1, 3.45)], cap=lambda x: H2 - .1 + 1.85 * (1 - abs(x) / (D / 2 - .25)), back=BRICK_IN if ruin else '#4a4038', edge=BRICK, k=.1)
    with m.at((0, 0, ZB + .13), (0, 180, 0)): m.blocks(W - .5, H2, .24, (lambda x, y: y < top(-x, ZB)) if ruin else None, BRICK, bw=.75, bh=.3, holes=[(-.5, .5, -1, 2.1), (-1.65, -.75, 4.7, 6), (.75, 1.65, 4.7, 6)])
    ye, yr, zc = H2 - .05, 9.05, -.35
    if not ruin:
        m.box((0, H1 + .1, -1.2), (W - .5, .14, D - 2.6), WOOD_D); m.box((0, 1.05, ZB + .1), (1., 2.1, .1), WOOD_D)
        for x in (-1.2, 1.2): window(m, -x, 4.65, .9, 1.35, ZB + .14, bars=1)
        # cornice, parapet with openings, roof
        m.box((0, H1 + 3.7, ZF - .06), (W, .24, .56), STONE, bev=.04); m.box((0, H1 + 3.9, ZF - .1), (W, .14, .42), STONE)
        for x in (-W / 2 + .22, -.85, .85, W / 2 - .22): m.box((x, 8.05, ZF - .15), (.44, 1.1, .38), STONE, bev=.03)
        for sx in (-1, 1):
            m.box((sx * 1.51, 8.5, ZF - .15), (.92, .16, .3), STONE)
            for i in range(4 if lod == 0 else 2): m.box((sx * (1.2 + i * (.21 if lod == 0 else .5)), 7.98, ZF - .15), (.1, .9, .14), m.vary('#5e7d6c'))
        m.box((0, 8.3, ZF - .15), (1.3, 1.5, .26), PLASTER, top=.86); m.box((0, 9.1, ZF - .15), (1.35, .14, .42), STONE, bev=.03)
        m.lathe([(.36, -.07), (.36, .07)], 14, '#8a7d66', (0, 8.42, ZF + .02), 'z')
        for z0, sg in ((ZF - .42, 1), (ZB - .3, -1)): tiles(m, W - .02, z0, ye - (.14 if sg < 0 else 0), zc, yr, TILE)
        m.tube([(-W / 2, yr + .03, zc), (W / 2, yr + .03, zc)], .15, 6, '#3c3f45')
    else:
        # what is left of the roof and the upper floor
        for x, a in ((-1.7, .85), (-.5, .55), (.8, .3)): m.beam((x, 6.1, -4), (x + a, 4.6 + a, 1.2 - a), .16, .2, m.vary(CHAR), up=(0, 1, 0))
        m.beam((-2.3, 6.4, zc), (2.1, 3.9, zc - .8), .2, .24, CHAR); m.beam((-2.2, H1, -.5), (2.2, H1 - .15, -.9), .18, .22, CHAR); m.beam((-2.2, H1, -2.4), (1.2, .5, -1.7), .18, .22, CHAR); m.beam((1.8, .3, 1.7), (-.6, 3.1, -.4), .16, .18, CHAR)
        with m.at((-.9, 5.45, -1.7), (0, 0, -9)): tiles(m, 2.2, 2, -.3, 0, .7, '#3b3a3b', keep=lambda x, t: r.random() < .8 - .3 * t)
        hump = lambda x, z: max(0, 1.25 * (1 - (x / 2.4) ** 2 * .6) * (1 - ((z + 1.2) / 3.4) ** 2))
        for i in range(9): m.blob((r.uniform(-1.6, 1.6), .1, r.uniform(-3.4, .9)), r.uniform(.6, 1.0), m.vary(ASH, .2), 1, .25, (1, .85, 1), flat=0)
        with m.at((0, 0, -1.2)): m.rubble(170, (2.1, 3.2), [BRICK, BRICK, '#613a2f', ASH, '#3b3a3b'], (.18, .42), lambda x, z: hump(x, z - 1.2) * .75)
        with m.at((0, 0, ZF + .6)): m.rubble(70, (2.6, 1.3), [BRICK, '#613a2f', STONE], (.14, .36), lambda x, z: .16 * max(0, 1 - x * x / 5))
        m.part('embers', mat='Glow')
        for _ in range(16 if lod == 0 else 5): x, z = r.uniform(-1.6, 1.6), r.uniform(-3.4, .8); m.box((x, max(.2, hump(x, z) * .8), z), (r.uniform(.15, .4), .1, r.uniform(.1, .25)), r.choice(['#ff7a1c', '#ffb03a', '#e2430f']), (r.uniform(-20, 20), r.uniform(0, 180), 0))
    m.split(2.2)
    m.ao(1.6)
    if ruin: soot(m, lambda p: .30 + .75 * max(0, (p[1] - 2.6) / 5) + .25 * wobble(p[0], p[2]) * (p[1] > .8) + (abs(p[2]) < 4.2) * .12)
    else: soot(m, lambda p: .10 + .10 * wobble(p[0], p[1]) + .12 * max(0, 1 - p[1] / 1.2))
    return m

def warehouse(lod, ruin=False, seed=5):
    """long brick harbour store, gable to the front, 9 x 14 m"""
    m = Model(lod, seed); r = m.r; W, D, HE, HR = 9., 14., 4.3, 6.9
    top = (lambda x, z: 9e9) if not ruin else (lambda x, z: 3.3 + 1.5 * wobble(x * .6 + z * .45, z * .5) + (z > 5) * 1.5 - (z < -2) * .6 + (x < 0) * .5)
    gab = lambda x: HE + (HR - HE) * (1 - abs(x) / (W / 2))
    for z, ry in ((D / 2 - .18, 0), (-D / 2 + .18, 180)):
        with m.at((0, 0, z), (0, ry, 0)): m.blocks(W, HR, .36, (lambda x, y, z=z, ry=ry: y < top(x if ry == 0 else -x, z)) if ruin else None, BRICK, bw=.75, bh=.3, back=BRICK_IN if ruin else '#3a322c', cap=lambda x: gab(x) - .05, holes=[(-.5, .5, 4.5, 5.5)] + ([(-1.6, 1.6, -1, 3.1)] if ry == 0 else []))
    wz = [-4.8, -1.6, 1.6, 4.8]
    for sx in (-1, 1):
        with m.at((sx * (W / 2 - .18), 0, 0), (0, 90 * sx, 0)): m.blocks(D - .72, HE, .36, (lambda x, y, sx=sx: y < top(sx * 4.4, -x * sx)) if ruin else None, BRICK, holes=[(q - .7, q + .7, 1.9, 3.2) for q in wz], bw=.75, bh=.3, back=BRICK_IN if ruin else '#3a322c')
        for z in np.linspace(-6.4, 6.4, 5):
            h = min(HE - .15, top(sx * 4.4, z)); m.box((sx * (W / 2 + .1), h / 2, z), (.3, h, .5), m.vary('#724335'), top=.92)
        for z in wz:
            m.box((sx * (W / 2 + .03), 1.85, z), (.2, .13, 1.7), STONE)
            if not ruin:
                with m.at((sx * (W / 2 - .15), 0, z), (0, 90 * sx, 0)): window(m, 0, 1.9, 1.4, 1.3, 0, bars=3)
    m.box((0, 3.24, D / 2 - .1), (3.9, .3, .5), STONE if not ruin else ASH, bev=.04); m.box((0, .06, 0), (W + .3, .12, D + .3), CONC, bev=.03)
    if not ruin:
        for sx, o in ((-1, 0), (1, .75)):                # sliding plank doors, one half open
            x = sx * .8 + o; m.box((x, 1.6, D / 2 + .1), (1.58, 3, .08), WOOD)
            for i in range(5 if lod == 0 else 0): m.box((x - .62 + i * .31, 1.6, D / 2 + .15), (.27, 2.94, .03), m.vary(WOOD, .18))
            for y in (.5, 1.6, 2.7): m.box((x, y, D / 2 + .19), (1.56, .16, .05), WOOD_D)
            m.beam((x - .7, .55, D / 2 + .19), (x + .7, 2.65, D / 2 + .19), .14, .05, WOOD_D, up=(0, 0, 1))
        m.beam((-2.4, 3.2, D / 2 + .2), (2.9, 3.2, D / 2 + .2), .07, .12, IRON); m.box((0, 5, D / 2 - .05), (1, 1, .1), WOOD_D)
        m.box((0, 5, -D / 2 + .05), (1, 1, .1), WOOD_D)
        for i in range(5 if lod == 0 else 0):
            for sz in (1, -1): m.box((0, 4.62 + i * .19, sz * (D / 2 + .02)), (.9, .11, .05), WOOD, (25 * sz, 0, 0))
        for sx in (-1, 1):
            tiles_x(m, D + .7, sx * (W / 2 + .45), HE - .2, 0, HR + .06, TILE)
        m.tube([(0, HR + .12, -D / 2 - .35), (0, HR + .12, D / 2 + .35)], .18, 6, '#3c3f45')
        m.box((0, HR - .4, 0), (.2, .3, D), WOOD_D)
        for z in (-3.5, 3.5): m.box((0, HR + .45, z), (.9, .5, 1.5), '#5a4a3c'); m.box((0, HR + .78, z), (1.3, .12, 1.8), TILE, top=.7)
    else:
        for i, z in enumerate((-5, -2.6, 0, 2.6, 5)):      # burnt roof trusses, some standing, some down
            f = (0, .9, .25, 0, .1)[i]; h = 4.2 - f * 2.6; c = m.vary(CHAR, .3)
            m.beam((-4.2, h, z), (4.2, h - f * 1.6, z + f), .2, .24, c)
            if i in (0, 3, 4): m.beam((-4.2, h, z), (0, h + 2.5, z), .18, .2, c); m.beam((0, h, z), (0, h + 2.5, z), .16, .16, c)
            if i in (0, 3): m.beam((4.2, h, z), (0, h + 2.5, z), .18, .2, c); m.beam((-2, h, z), (-1.9, h + 1.2, z), .12, .12, c)
        m.beam((0, 6.6, -5.3), (0, 6.6, -3.3), .16, .2, CHAR); m.beam((-2, 5.5, 2.2), (-2, 5.4, 5.6), .14, .16, CHAR); m.beam((2.2, .4, -3), (1, 4, 2.7), .16, .2, CHAR); m.beam((-3, .3, 1), (-2.4, 3.2, -2.4), .16, .2, CHAR)
        hump = lambda x, z: 1.3 * max(0, 1 - (x / 4.2) ** 2 * .4 - ((z + 2) / 5.5) ** 2)
        for _ in range(16): m.blob((r.uniform(-3.4, 3.4), .1, r.uniform(-5.8, 3)), r.uniform(.7, 1.3), m.vary(ASH, .2), 1, .25, (1, .7, 1), flat=0)
        m.rubble(230, (4, 6.2), [BRICK, BRICK, '#613a2f', ASH, '#3b3a3b'], (.2, .5), lambda x, z: hump(x, z) * .65)
        for sx in (-1, 1):
            with m.at((sx * 5.2, 0, 0)): m.rubble(45, (.9, 5.5), [BRICK, '#613a2f', ASH], (.16, .4))
        m.part('embers', mat='Glow')
        for _ in range(22 if lod == 0 else 6): x, z = r.uniform(-3.4, 3.4), r.uniform(-5.5, 3); m.box((x, max(.25, hump(x, z) * .75), z), (r.uniform(.2, .5), .12, r.uniform(.12, .3)), r.choice(['#ff7a1c', '#ffb03a', '#e2430f']), (r.uniform(-20, 20), r.uniform(0, 180), 0))
    m.split(3.2)
    m.ao(2)
    if ruin: soot(m, lambda p: .28 + .7 * max(0, (p[1] - 1.6) / 4) + .25 * wobble(p[0] * .6, p[2] * .6) * (p[1] > .8))
    else: soot(m, lambda p: .10 + .10 * wobble(p[0] * .7 + p[2] * .7, p[1]) + .12 * max(0, 1 - p[1] / 1.2))
    return m
def tiles_x(m, length, x0, y0, x1, y1, col):
    """a slope facing +-x"""
    s = 1 if x0 > x1 else -1
    with m.at((0, 0, 0), (0, 90 * s, 0)): tiles(m, length, abs(x0), y0, abs(x1), y1, col, step=.42)

def timber_frame_burnt(lod):
    m = Model(lod, 11); r = m.r; c = lambda: m.vary(CHAR, .35); X, Z = (-2.4, 0, 2.4), (-1.7, 1.7)
    tops = {(-2.4, -1.7): 3.3, (0, -1.7): 3.2, (2.4, -1.7): 2.1, (-2.4, 1.7): 3.1, (0, 1.7): 3.25, (2.4, 1.7): 1.5}; lean = lambda y: y * .13
    for (x, z), h in tops.items():
        m.beam((x, 0, z), (x + lean(h), h, z + r.uniform(-.1, .1)), .2, .2, c(), bev=.03); m.box((x, .1, z), (.42, .2, .42), STONE, bev=.04)
    for z in Z: m.beam((-2.4 + .3, 3.1, z), (.55, 3.12, z), .18, .24, c(), bev=.03)
    m.beam((-1.98, 3.2, -1.95), (-1.98, 3.15, 1.95), .18, .22, c(), bev=.03); m.beam((.42, 3.25, -1.95), (.42, 3.2, 1.95), .18, .22, c(), bev=.03)
    for x in (-1.98, .42):
        m.beam((x, 3.25, -1.9), (x, 4.5, 0), .15, .18, c()); m.beam((x, 3.2, 1.9), (x, 4.5, 0), .15, .18, c()); m.beam((x, 3.2, 0), (x, 4.45, 0), .14, .14, c())
    m.beam((-2.5, 4.55, 0), (1.2, 4.5, 0), .16, .2, c()); m.beam((1.0, 4.4, 0), (3.1, .2, .5), .16, .2, c())
    for i, x in enumerate(np.linspace(-2.2, .7, 7)):
        if i not in (2,): m.beam((x, 4.62, 0), (x + r.uniform(-.1, .1), 3.25 + r.uniform(0, .6), -1.6 - r.uniform(0, .5)), .07, .1, c())
        if i in (0, 1, 4): m.beam((x, 4.62, 0), (x, 3.3, 1.9), .07, .1, c())
    m.beam((2.4, 1.9, -1.7), (.4, 3.0, -1.7), .16, .2, c()); m.beam((-2.3, .9, -1.7), (0, 1.0, -1.7), .1, .14, c()); m.beam((-2.2, 0.2, 1.9), (-.2, 2.2, 1.75), .12, .14, c()); m.beam((.2, .15, .9), (3, .5, 2), .16, .18, c())
    for i in range(6): m.box((-2.05 + i * .36, .55 + r.uniform(0, .5), -1.62), (.3, 1.1 + r.uniform(0, 1.), .04), c(), (0, 0, r.uniform(-4, 4)))
    for _ in range(5): m.blob((r.uniform(-1.4, 1.8), .02, r.uniform(-.9, 1)), r.uniform(.45, .75), m.vary(ASH, .3), 1, .25, (1.2, .6, 1), flat=0)
    m.rubble(90, (2.9, 2.2), [ASH, '#3b3a3b', '#613a2f', CHAR], (.12, .34), lambda x, z: .25 * max(0, 1 - x * x / 6 - z * z / 3))
    m.part('embers', mat='Glow')
    for _ in range(18): m.box((r.uniform(-1.8, 2), r.uniform(.2, .42), r.uniform(-1.1, 1.1)), (r.uniform(.1, .3), .07, .12), r.choice(['#ff7a1c', '#ffb03a', '#e2430f']), (r.uniform(-20, 20), r.uniform(0, 180), 0))
    m.split(.9); m.ao(1.2); soot(m, lambda p: .1 + .25 * wobble(p[0] * 2, p[1] * 2)); return m

def wall_brick_broken(lod):
    m = Model(lod, 12); top = lambda x: 1.7 + 1.0 * wobble(x * 1.15, .4) - x * .18
    m.blocks(4.2, 3.4, .36, lambda x, y: y < top(x), BRICK, bw=.42, bh=.19, k=.2, edge='#915645', holes=[(-1.35, -.45, .95, 2.0)])
    r = m.r; m.box((-.9, .9, 0), (1.15, .1, .46), STONE)
    for i in range(26):
        x, y = r.uniform(-2, 1.9), r.uniform(.15, 1.5)
        if y < top(x) - .4 and not (abs(x + .9) < .7 and y > .75): m.box((x, y, .185), (.4, .17, .06), m.vary('#8a5040', .2))
    m.poly([(.35, .3, .184), (1.7, .25, .184), (1.75, 1.0, .184), (1.1, 1.3, .184), (.5, 1.05, .184)], PLASTER)
    for z in (.7, -.6):
        with m.at((.2, 0, z)): m.rubble(48, (2.2, .55), [BRICK, '#613a2f', STONE, PLASTER], (.12, .3), lambda x, z2: .14 * max(0, 1 - x * x / 4))
    m.split(.8); m.ao(1); soot(m, lambda p: .15 + .3 * max(0, p[1] - .8) / 2 + .2 * wobble(p[0], p[1] * .7)); return m

def rubble_pile_brick(lod):
    m = Model(lod, 13); r = m.r; h = lambda x, z: 1.05 * max(0, 1 - (x / 2.1) ** 2 - (z / 1.6) ** 2)
    for x, z, s in ((0, 0, 1.15), (-.8, .2, .85), (.85, -.2, .8), (.1, .75, .6), (-.2, -.7, .65), (1.35, .3, .45), (-1.5, -.1, .4)): m.blob((x, 0, z), s, m.vary('#6b5a4f', .2), 1, .2, (1.15, .85, 1), flat=0)
    m.rubble(190, (2.1, 1.6), [BRICK, BRICK, '#915645', '#613a2f', STONE, '#4c4f55'], (.16, .36), lambda x, z: h(x, z) * .95)
    with m.at((-.55, .62, .55), (-24, 25, 12)): m.blocks(1.1, .8, .24, lambda x, y: x + y < .75, BRICK, bw=.3, bh=.16, k=.2)
    m.beam((-1.6, .15, .9), (.7, 1.35, -.3), .14, .16, CHAR, bev=.02); m.beam((1.7, .1, .8), (.2, 1.1, .1), .12, .14, WOOD_D, bev=.02)
    m.ao(.8); return m
def rubble_beams(lod):
    m = Model(lod, 14); r = m.r
    for x, z, s in ((0, 0, .8), (-.9, .3, .5), (1, -.2, .55)): m.blob((x, 0, z), s, m.vary(ASH, .2), 1, .25, (1.3, .55, 1), flat=0)
    for a, b in (((-2, .1, .6), (1.3, .95, -.5)), ((2, .1, .7), (-.9, 1.15, -.3)), ((-1.6, .1, -.9), (1.5, .55, .8)), ((.3, .1, 1.3), (.1, 1.4, -.6)), ((-.7, .1, -1.2), (.9, .8, .5)), ((1.9, .12, -.7), (-.4, .4, -.9))): m.beam(a, b, r.uniform(.13, .2), r.uniform(.15, .22), m.vary(CHAR, .4), bev=.025, up=(.2, 1, .1))
    for i in range(12): m.box((r.uniform(-1.6, 1.6), r.uniform(.2, .6), r.uniform(-.9, 1)), (r.uniform(.7, 1.4), .04, .2), m.vary(r.choice([WOOD, WOOD_D, CHAR]), .2), (r.uniform(-25, 25), r.uniform(0, 180), r.uniform(-15, 15)))
    m.rubble(70, (2.1, 1.4), ['#4c4f55', BRICK, ASH], (.1, .28), lambda x, z: .25 * max(0, 1 - x * x / 3 - z * z / 2)); m.split(.8); m.ao(.8); return m
def stones(m, n, r0, r1, tilt, col='#7d776c'):
    """ring of paving stones around a hole"""
    for i in range(n):
        a = i / n * 6.283 + m.r.uniform(-.1, .1); q = m.r.uniform(r0, r1); t = tilt * (1 - (q - r0) / (r1 - r0 + 1e-6))
        with m.at((q * math.cos(a), .06 + t / 90 * .32, q * math.sin(a)), (0, -math.degrees(a), 0)): m.box((0, 0, 0), (.42, .13, .34), m.vary(col, .16), (m.r.uniform(-9, 9), m.r.uniform(-14, 14), t + m.r.uniform(-8, 8)), bev=.025)
def bomb_crater(lod):
    """stands on flat ground: a thrown-up rim around a shallow bowl, so no hole has to be cut"""
    m = Model(lod, 15); r = m.r; n = 26; prof = [(0, .02), (.6, .04), (1.1, .2), (1.5, .47), (1.85, .52), (2.35, .26), (2.95, .0)]; C = ['#2a221d', '#2f2620', '#43362c', '#5a4a3c', '#6b5a49', '#64574a', '#5b5348']; R = []
    for q, h in prof: R.append([(q * (1 + .07 * math.sin(3 * a + q) + r.uniform(-.04, .04)) * math.cos(a), h + (r.uniform(-.05, .05) if 1 < q < 2.8 else 0), q * (1 + .07 * math.sin(3 * a + q)) * math.sin(a)) for a in [6.2832 * j / n for j in range(n)]])
    for i in range(len(R) - 1):
        for j in range(n): k = (j + 1) % n; m.poly([R[i][j], R[i][k], R[i + 1][k], R[i + 1][j]], [C[i], C[i], C[i + 1], C[i + 1]])
    m.T.append(np.array([[1, 0, 0, 0], [0, 1, 0, .3], [0, 0, 1, 0], [0, 0, 0, 1.]])); stones(m, 24, 1.7, 2.05, 38); m.T[-1][1, 3] = .06; stones(m, 26, 2.45, 2.95, 12); m.T.pop()
    for _ in range(40): a, q = r.uniform(0, 6.283), r.uniform(1.4, 3); s = r.uniform(.08, .22); m.box((q * math.cos(a), (.5 if 1.4 < q < 2.05 else .28 if q < 2.5 else .08), q * math.sin(a)), (s, s * .7, s), m.vary('#5a4a3c', .25), (r.uniform(0, 40), r.uniform(0, 180), r.uniform(0, 40)), top=.7)
    m.ao(1.2, ground=False); soot(m, lambda p: .6 * max(0, 1 - math.hypot(p[0], p[2]) / 1.9)); return m
def paving_broken(lod):
    """2 x 2 m tile of stone paving, some stones lifted or gone; lays next to itself"""
    m = Model(lod, 16); r = m.r; m.box((0, .01, 0), (2, .02, 2), '#3a332c', skip='y')
    for i in range(8):
        n = 5; w = 2 / n; off = w / 2 if i % 2 else 0
        for j in range(n + (i % 2)):
            a, b = max(-1, -1 + j * w - off), min(1, -1 + (j + 1) * w - off); d = math.hypot((a + b) / 2 - .15, (i - 3.5) * .25 + .1)
            if b - a < .05 or d < .3 and r.random() < .75: continue
            t = 14 * max(0, 1 - d / .75); m.box(((a + b) / 2, .07 + t * .003, -1 + (i + .5) * .25), (b - a - .025, .11, .225), m.vary('#7d776c', .15), (r.uniform(-t, t), r.uniform(-t, t), r.uniform(-t, t)), bev=.018)
    m.rubble(24, (.5, .4), ['#7d776c', '#5a4a3c'], (.06, .16), lambda x, z: .03); m.ao(.4); return m

# ---- harbour
def lattice(m, a, b, w0, w1, n, col, t=.09, up=(0, 1, 0)):
    """square lattice mast from a to b"""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); u = np.cross(up, d); u /= np.linalg.norm(u); v = np.cross(d, u); P = []
    n = max(2, n // (1 + m.lod))
    for i in range(n + 1): k = i / n; w = (w0 + (w1 - w0) * k) / 2; P.append([a + (b - a) * k + sx * w * u + sy * w * v for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for j in range(4):
        m.beam(P[0][j], P[-1][j], t, t, col)
        if m.lod > 1: continue
        for i in range(n):
            q, s = (j, (j + 1) % 4) if i % 2 else ((j + 1) % 4, j); m.beam(P[i][q], P[i + 1][s], t * .55, t * .55, m.vary(col))
            if m.lod == 0: m.beam(P[i][j], P[i][(j + 1) % 4], t * .55, t * .55, col)
def quay_crane(lod):
    """steam-age portal crane; node `turn` swings, rails run along x"""
    m = Model(lod, 21); c = '#4a5552'
    for x in (-2.3, 2.3):
        for z in (-2, 2): m.beam((x, .45, z), (x * .72, 5, z * .78), .28, .28, c); m.box((x, .32, z), (.9, .4, .42), RUST, bev=.04); [m.lathe([(.24, -.07), (.24, .07)], 10, '#33302d', (x + q, .24, z), 'z') for q in (-.26, .26)]
        m.beam((x * .9, 2, -1.85), (x * .9, 2, 1.85), .16, .2, c)
    for z in (-2, 2): m.beam((-2.1, 1.9, z * .92), (1.72, 4.7, z * .8), .13, .13, c); m.beam((2.1, 1.9, z * .92), (-1.72, 4.7, z * .8), .13, .13, c)
    m.box((0, 5.1, 0), (3.9, .3, 3.7), c, bev=.04); m.lathe([(1.35, 5.25), (1.35, 5.5)], 16, RUST)
    for i in range(12 if lod == 0 else 0): m.box((2.02, .7 + i * .36, 0), (.05, .05, .5), IRON)
    for z in (-.25, .25): m.beam((2.02, .4, z), (2.02, 5, z), .06, .06, IRON)
    m.part('turn', (0, 5.5, 0)); m.box((0, 5.65, -.3), (2.5, .3, 3.9), c, bev=.04); m.box((0, 6.85, -.55), (2.2, 2.1, 2.6), '#5c5346', bev=.05); m.box((0, 7.98, -.55), (2.5, .16, 2.9), '#3c3f42', bev=.03)
    for i in range(8 if lod == 0 else 0): m.box((-1.0 + i * .285, 6.8, .77), (.05, 1.95, .04), '#4c4438')
    m.box((0, 7.1, .8), (1.3, .8, .05), '#262c30'); [m.box((sx * 1.12, 7.1, -.2), (.05, .7, 1), '#262c30') for sx in (-1, 1)]
    m.box((0, 6.3, -2.35), (2.3, 1.2, .8), RUST, bev=.06); m.tube([(.7, 8, -1.3), (.7, 9.3, -1.3)], .16, 8, '#2f2d2b')
    tip = (0, 14.6, 9.4); lattice(m, (0, 6, .95), tip, 1.25, .45, 14, c, .1); m.lathe([(.34, -.1), (.34, .1)], 12, IRON, tip, 'x')
    m.beam((-.7, 8, -1.6), (0, 10.6, -.9), .13, .13, c); m.beam((.7, 8, -1.6), (0, 10.6, -.9), .13, .13, c); m.beam((0, 10.6, -.9), (0, 7.9, .9), .1, .1, c)
    m.beam((0, 10.6, -.9), tip, .045, .045, '#22211f'); m.beam((0, 10.6, -.9), (0, 6.5, -2.4), .045, .045, '#22211f')
    m.beam((0, 14.4, 9.72), (0, 5.6, 9.72), .05, .05, '#22211f'); m.box((0, 5.35, 9.72), (.34, .5, .24), RUST, bev=.05); m.tube([(0, 5.12, 9.72), (0, 4.9, 9.72), (.13, 4.76, 9.72), (.2, 4.9, 9.72)], [.05, .06, .06, .02], 6, IRON)
    m.split(1.6); m.ao(1.4); soot(m, lambda p: .12 + .18 * wobble(p[0] * 2, p[1])); m.clip('Swing', 12, {('turn', 'rotation'): [(t, (0, math.sin(math.radians(a) / 2), 0, math.cos(math.radians(a) / 2))) for t, a in [(i * .5, 32 * math.sin(i / 24 * 6.2832)) for i in range(25)]]}); return m
def quay_wall(lod):
    """6 m of stone quay, top at y = 0, face to +z, 3 m down; lays next to itself"""
    m = Model(lod, 22); r = m.r
    with m.at((0, -3, -.6)): m.blocks(6, 2.62, 1.2, lambda *a: True, '#7c766a', bw=1, bh=.52, k=.14)
    n = 5
    for i in range(n): m.box((-3 + (i + .5) * 6 / n, -.19, -.55), (6 / n - .02, .38, 1.3), m.vary('#948d7f', .1), bev=.05)
    for x in (-1.8, 1.8): m.box((x, -1.3, .1), (.3, 2.4, .22), WOOD_D, bev=.04); m.box((x, -.45, .11), (.4, .12, .26), IRON)
    for i in range(7 if lod == 0 else 0): m.box((0, -.5 - i * .34, .14), (.5, .05, .05), RUST)
    for x in (-.25, .25): m.box((x, -1.5, .1), (.06, 2.5, .08), RUST)
    m.split(1); m.ao(.9, ground=False); m.shade(lambda p, c: c * (.45 + .55 * min(1, max(0, (p[1] + 2.1 + .15 * wobble(p[0])) / .5))) * (np.array([.8, 1.05, .8]) if p[1] < -1.7 else 1)); return m
def pier_wood(lod):
    """8 m timber jetty along z, deck at y = 0"""
    m = Model(lod, 23); r = m.r
    for z in (-3.4, 0, 3.4):
        for x in (-1.1, 1.1): m.tube([(x, -3, z), (x, .55 if z != 0 else -.2, z)], [.17, .15], 8, m.vary(WOOD_D)); m.box((x, .56, z), (.34, .06, .34), IRON) if z else None
        m.beam((-1.45, -.28, z), (1.45, -.28, z), .22, .24, WOOD_D); m.beam((-1.1, -2.3, z), (1.1, -.5, z), .12, .14, WOOD_D)
    for x in (-.9, 0, .9): m.beam((x, -.12, -4), (x, -.12, 4), .16, .14, WOOD_D)
    k = 30 if lod == 0 else 10
    for i in range(k):
        if lod == 0 and i in (9, 21): continue
        m.box((r.uniform(-.05, .05), 0, -4 + (i + .5) * 8 / k), (2.7 + r.uniform(-.1, .1), .06, 8 / k - .025), m.vary('#77675a', .2), (0, r.uniform(-1, 1), 0))
    m.split(1.2); m.ao(.9, ground=False); return m
def bollard(lod):
    m = Model(lod, 24); m.box((0, .06, 0), (.62, .12, .62), CONC, bev=.03); m.mat = 'Metal'; m.lathe([(.24, .12), (.24, .17), (.16, .24), (.15, .5), (.25, .58), (.27, .66), (.2, .74), (0, .77)], 14, '#3b3d3f', crease=50); m.mat = 'Paint'
    m.tube([(.2 * math.cos(a) * (1 + .05 * math.sin(3 * a)), .28 + a * .016, .2 * math.sin(a)) for a in np.linspace(0, 18, 40)], .035, 5, '#8f7b57', crease=60); m.tube([(.2, .3, 0), (.36, .16, .12), (.42, .03, .4), (.3, .03, .7)], .035, 5, '#8f7b57', crease=60); m.ao(.5); return m
def crate(m, c, s, col, ry=0):
    with m.at(c, (0, ry, 0)):
        x, y, z = s; t = .06; m.box((0, y / 2, 0), (x - t, y - t, z - t), m.vary(col, .1))
        for sx in (-1, 1):
            for sz in (-1, 1): m.box((sx * (x / 2 - .04), y / 2, sz * (z / 2 - .04)), (.09, y, .09), m.vary(WOOD_D, .15))
        for yy in (.05, y - .05):
            for sz in (-1, 1): m.box((0, yy, sz * (z / 2 - .025)), (x - .1, .1, .055), m.vary(col, .15))
            for sx in (-1, 1): m.box((sx * (x / 2 - .025), yy, 0), (.055, .1, z - .1), m.vary(col, .15))
        for sz in (-1, 1): m.beam((-x / 2 + .1, .1, sz * (z / 2 - .02)), (x / 2 - .1, y - .1, sz * (z / 2 - .02)), .09, .04, m.vary(col, .15), up=(0, 0, 1))
        for i in range(4 if m.lod == 0 else 0): m.box((-x / 2 + (i + .5) * x / 4, y, 0), (x / 4 - .02, .035, z), m.vary(col, .18))
def crate_wood(lod): m = Model(lod, 25); crate(m, (0, 0, 0), (1, .8, .8), '#8a6b48'); m.ao(.6); return m
def crate_stack(lod):
    m = Model(lod, 26); crate(m, (-.62, 0, 0), (1.1, .85, .9), '#7d6243', 4); crate(m, (.6, 0, .1), (1, .75, .85), '#8a6b48', -7); crate(m, (-.35, .87, 0), (.9, .65, .75), '#8f7350', 13); crate(m, (.1, 0, 1.05), (.75, .55, .6), '#7d6243', 24)
    for i, (x, y, z, a) in enumerate(((.75, .78, .1, 10), (.72, .98, .12, -8))): m.blob((x, y + .12, z), .34, m.vary('#a08f6d', .1), 2, .05, (1.15, .42, .8), 40)
    m.ao(.8); return m
def oil_drum(lod):
    m = Model(lod, 27); m.mat = 'Metal'; m.lathe([(.27, 0), (.29, .02), (.285, .28), (.3, .3), (.285, .32), (.285, .57), (.3, .59), (.285, .61), (.29, .86), (.27, .88)], 16, '#5a4a3a'); m.lathe([(.25, .87), (.25, .872)], 16, '#4a3d31'); m.lathe([(.045, .87), (.045, .9)], 8, '#2f2d2b', (.15, 0, .05))
    m.ao(.6); m.shade(lambda p, c: c * (1 - .4 * (wobble(p[0] * 9, p[1] * 5) > .45)) + (lin(RUST) * .35 if wobble(p[2] * 8, p[1] * 7) > .3 else 0)); return m

# ---- air-raid gear
def bag(m, c, ry, col='#94866a'):
    with m.at(c, (0, ry, 0)): m.blob((0, 0, 0), .5, m.vary(col, .13), 1, .05, (.62, .2, .34), 45)
def sandbag_wall(lod):
    m = Model(lod, 31)
    for y in range(6):
        for x in np.arange(-1.55 + (y % 2) * .28, 1.6 - y * .06, .57):
            for z in ((-.17, .17) if y < 4 else (0,)): bag(m, (x + m.r.uniform(-.03, .03), .1 + y * .17, z), m.r.uniform(-7, 7))
    m.ao(.6); return m
def shelter_entrance(lod):
    """mouth of an earth-covered dugout; front +z"""
    m = Model(lod, 32); r = m.r
    n, k = 18, 9; P = []                                          # grassy mound with a cut in front
    for i in range(k + 1):
        t = i / k; ring = []
        for j in range(n):
            a = 6.2832 * j / n; q = (1 - t) ** .8; x, z = 2.9 * q * math.cos(a) * (1 + .05 * math.sin(4 * a)), 3.2 * q * math.sin(a) - 1.15; y = 2.3 * math.sin(t * 1.5708) ** .9
            if z > 0: z = min(z, .05 + (abs(x) > 1.0) * .9 * (1 - t))
            ring.append((x, y + r.uniform(-.05, .05) * (0 < i < k), z))
        P.append(ring)
    G = lambda t: lin('#5a5138') * (1 - t) + lin('#6a6d3c') * t
    for i in range(k):
        for j in range(n): q = (j + 1) % n; m.poly([P[i][j], P[i + 1][j], P[i + 1][q], P[i][q]], [m.vary(G(i / k)), m.vary(G((i + 1) / k)), G((i + 1) / k), G(i / k)])
    m.box((0, 1.0, .12), (1.3, 1.95, .1), '#0c0b0a'); m.box((0, 1.05, -.25), (1.75, 2.1, .7), CONC)
    for sx in (-1, 1):
        m.box((sx * .72, .98, .28), (.2, 1.95, .5), CONC, bev=.03)
        for y in range(6):
            bag(m, (sx * (1.14 + (y % 2) * .08), .1 + y * .17, .5 - y * .02), r.uniform(-6, 6))
        for y in range(4):                                       # low blast wall on each side of the path
            for i in range(3 - y // 2): bag(m, (sx * (1.15 + (y % 2) * .27 + i * .55), .1 + y * .17, 1.28 + r.uniform(-.03, .03)), r.uniform(-6, 6))
    m.box((0, 2.05, .3), (1.8, .24, .62), CONC, bev=.04); m.box((0, 1.0, .3), (.03, .01, .01), CONC)
    for i in range(5): bag(m, (-.95 + i * .47, 2.27, .25), r.uniform(-6, 6))
    for i in range(3): m.box((0, .28 - i * .13, .28 + i * .02), (1.2, .06, .4 - .02 * i), m.vary(WOOD), (12, 0, 0)) if i == 0 else None
    m.box((.36, 1.0, .5), (.62, 1.75, .06), WOOD, (0, -62, 0)); m.split(.8); m.ao(.9)
    for _ in range(26 if lod == 0 else 0):
        a, q = r.uniform(3.3, 6.1), r.uniform(.2, .95); x, z, y = 2.5 * q * math.cos(a), 2.8 * q * math.sin(a) - 1.15, 2.3 * math.sin((1 - q ** 1.25) * 1.5708) ** .9
        for i in range(3): b = r.uniform(0, 6.28); d = .09; c = m.vary('#7b7f42', .2); m.poly([(x - .03, y - .03, z), (x + .03, y - .03, z), (x + d * math.cos(b), y + r.uniform(.18, .34), z + d * math.sin(b))], [c * .5, c * .5, c]); m.poly([(x + .03, y - .03, z), (x - .03, y - .03, z), (x + d * math.cos(b), y + .25, z + d * math.sin(b))], [c * .5, c * .5, c])
    return m
def searchlight(lod):
    """nodes: yaw turns, head tilts (add effects/searchlight_beam to it)"""
    m = Model(lod, 33); c = '#5a6153'
    for sx in (-1, 1):
        for z in (-.75, .75): m.lathe([(.32, -.06), (.32, .06)], 14, '#2b2a28', (sx * .72, .32, z), 'x'); m.lathe([(.17, -.075), (.17, .075)], 8, c, (sx * .72, .32, z), 'x')
    for z in (-.75, .75): m.beam((-.7, .32, z), (.7, .32, z), .1, .1, IRON)
    m.box((0, .5, 0), (1.15, .16, 2.1), c, bev=.03); m.beam((0, .5, 1), (0, .35, 2.1), .1, .1, c); m.lathe([(.42, .58), (.42, .72), (.3, .78)], 14, IRON)
    m.part('yaw', (0, .78, 0)); m.box((0, .86, 0), (1.5, .14, .5), c, bev=.03)
    for sx in (-1, 1): m.box((sx * .74, 1.4, 0), (.09, 1.1, .36), c, bev=.02, top=.6)
    H = (0, 1.8, 0); m.part('head', H)
    with m.at(H):
        m.lathe([(0, -.5), (.38, -.42), (.55, -.22), (.6, 0), (.6, .42), (.64, .42), (.64, .5), (.56, .5)], 20, c, axis='z', crease=35); m.lathe([(.67, .1), (.67, .16)], 20, IRON, axis='z'); m.box((0, .66, 0), (.2, .16, .4), c, bev=.02)
        for a in range(6 if lod == 0 else 0): m.box((.5 * math.cos(a * 1.047), .5 * math.sin(a * 1.047), -.36), (.1, .1, .12), IRON, (0, 0, a * 60))
        m.beam((-.76, 0, 0), (.76, 0, 0), .1, .1, IRON); m.mat = 'Glow'; m.lathe([(.555, .505), (.4, .52), (0, .53)], 20, ['#ffe9b8', '#fff6dc', '#ffffff'], axis='z'); 
        for i in range(5 if lod == 0 else 0): m.box((-.4 + i * .2, 0, .55), (.02, 2 * math.sqrt(.3 - (-.4 + i * .2) ** 2), .015), '#5a5a50')
    m.rest['head'] = quat(-50); m.split(.8); m.ao(.6, ground=False)
    A = [(i * .5, 38 * math.sin(i / 32 * 6.2832), -50 + 9 * math.sin(i / 16 * 6.2832)) for i in range(33)]
    m.clip('Sweep', 16, {('yaw', 'rotation'): [(t, quat(0, y)) for t, y, _ in A], ('head', 'rotation'): [(t, quat(x, y)) for t, y, x in A]}); return m
def siren_post(lod):
    m = Model(lod, 34); m.box((0, .12, 0), (.7, .24, .7), CONC, bev=.04); m.tube([(0, .2, 0), (0, 4.6, 0)], [.13, .1], 9, m.vary(WOOD_D)); m.box((0, 4.62, 0), (.9, .1, .9), WOOD)
    m.mat = 'Metal'; m.lathe([(.13, 4.67), (.13, 4.85), (.3, 4.9), (.34, 5.05), (.3, 5.18), (.12, 5.2), (.14, 5.35), (0, 5.42)], 14, '#7a3a2c', crease=35)
    for i in range(10 if lod == 0 else 5): a = i / (10 if lod == 0 else 5) * 6.283; m.box((.33 * math.cos(a), 5.04, .33 * math.sin(a)), (.05, .2, .05), '#1e1c1b', (0, -math.degrees(a), 0))
    m.mat = 'Paint'
    for i in range(9 if lod == 0 else 4): m.box((0, .7 + i * (.42 if lod == 0 else .9), .13), (.34, .05, .05), IRON)
    m.box((0, 1.6, -.17), (.32, .44, .16), IRON, bev=.02); m.tube([(0, 1.8, -.14), (.02, 3, -.14), (0, 4.6, -.12)], .02, 4, '#22211f'); m.split(.8); m.ao(.6); return m
def water_tank_fire(lod):
    """concrete fire-water basin with buckets"""
    m = Model(lod, 35); w, d, h, t = 1.5, .95, .8, .12
    for sz in (-1, 1): m.box((0, h / 2, sz * (d / 2 - t / 2)), (w, h, t), CONC, bev=.025)
    for sx in (-1, 1): m.box((sx * (w / 2 - t / 2), h / 2, 0), (t, h, d - 2 * t), CONC, bev=.0)
    m.mat = 'Glass'; m.poly([(-w / 2 + t, h - .1, d / 2 - t), (w / 2 - t, h - .1, d / 2 - t), (w / 2 - t, h - .1, -d / 2 + t), (-w / 2 + t, h - .1, -d / 2 + t)], '#1f3238'); m.mat = 'Paint'
    for x, z, c in ((1.0, .2, '#8c3426'), (1.12, -.3, '#6d6455')):
        m.lathe([(.11, 0), (.15, .27), (.16, .28), (.14, .28), (.1, .04)], 12, c, (x, 0, z)); m.tube([(x - .15, .27, z), (x - .1, .42, z + .02), (x + .1, .42, z + .02), (x + .15, .27, z)], .01, 4, IRON)
    m.tube([(-.95, 0, .3), (-.82, 1.6, .1)], .022, 6, WOOD)                    # beating pole with a rope mop
    for i in range(7): a = i * .9; m.tube([(-.82, 1.58, .1), (-.82 + .06 * math.cos(a), 1.5, .1 + .06 * math.sin(a)), (-.83 + .09 * math.cos(a), 1.18, .1 + .09 * math.sin(a))], [.02, .025, .01], 4, m.vary('#a08f6d'))
    m.split(.5); m.ao(.6); soot(m, lambda p: .15 * max(0, 1 - p[1] / .4)); return m
def bomb_falling(lod):
    """nose down, origin at the middle"""
    m = Model(lod, 36); c = '#4b5147'; m.lathe([(0, -.86), (.1, -.8), (.2, -.62), (.235, -.35), (.235, .2), (.16, .55), (.07, .78), (.07, .84)], 14, c, crease=35); m.lathe([(.05, -.92), (.05, -.82)], 8, '#8a7a45'); m.lathe([(.24, -.32), (.24, -.27)], 14, '#8a7a45')
    for i in range(4): m.box((.0, .72, 0), (.44, .3, .015), c, (0, 45 * i + 0, 0)) if i % 2 == 0 else None
    for a in range(4):
        with m.at((0, 0, 0), (0, 90 * a, 0)): m.box((0, .8, .2), (.41, .26, .015), c)
    m.ao(.5, ground=False); return m
def flak_gun(lod):
    """twin 25 mm type; nodes: yaw turns, guns tilt"""
    m = Model(lod, 37); c = '#5b6052'; m.lathe([(.95, 0), (.95, .06), (.5, .12)], 16, IRON); m.lathe([(.32, .1), (.24, .55), (.3, .6)], 12, c)
    m.part('yaw', (0, .6, 0)); m.lathe([(.42, .6), (.42, .7)], 14, c)
    for sx in (-1, 1): m.box((sx * .3, 1.0, 0), (.07, .65, .5), c, bev=.02, top=.7); m.box((sx * .62, .62, -.55), (.34, .06, .34), WOOD_D); m.beam((sx * .32, .68, -.1), (sx * .62, .6, -.55), .06, .06, IRON); m.box((sx * .62, .8, -.74), (.34, .3, .05), WOOD_D, (-10, 0, 0))
    P = (0, 1.25, 0); m.part('guns', P)
    with m.at(P, (-42, 0, 0)):
        m.box((0, 0, -.05), (.52, .14, .3), c, bev=.02)
        for sx in (-1, 1):
            m.box((sx * .14, .02, -.1), (.16, .2, .95), IRON, bev=.02); m.mat = 'Metal'; m.tube([(sx * .14, .02, .35), (sx * .14, .02, 1.3), (sx * .14, .02, 1.9)], [.05, .034, .03], 8, '#2f3234'); m.tube([(sx * .14, .02, 1.9), (sx * .14, .02, 2.08)], [.035, .055], 8, '#26282a'); m.mat = 'Paint'; m.box((sx * .14, .28, .02), (.08, .34, .2), '#3a3d38', (12, 0, 0))
        for k in (.09, .15): m.tube([(.34 + k * math.cos(a), .3 + k * math.sin(a), .55) for a in np.linspace(0, 6.283, 13)], .008, 4, IRON, caps=False)
        m.beam((.3, .05, .2), (.34, .3, .55), .02, .02, IRON)
    m.split(.6); m.ao(.6); return m
