"""Vehicles, ships, street and hand props, effects."""
import math
import numpy as np
from kit import Model, lin, quat
from places import *

def utility_pole(lod, broken=False):
    m = Model(lod, 41); c = '#5b4a3a'
    if not broken: m.tube([(0, 0, 0), (0, 4, 0), (0, 8, 0)], [.17, .15, .12], 9, c); base = None
    else: m.tube([(0, 0, 0), (.06, 2.3, 0)], [.17, .155], 9, c); [m.beam((.06 + .08 * math.cos(a), 2.25, .08 * math.sin(a)), (.1 + .1 * math.cos(a), 2.5 + .25 * (i % 3) * .5, .1 * math.sin(a)), .06, .05, '#a88a63') for i, a in enumerate(np.linspace(0, 5.5, 7))]
    m.lathe([(.34, 0), (.26, .12), (.18, .16)], 9, '#5a5148')
    # the head, built upright, then laid over if broken
    def head():
        for y, w in ((7.6, 1.9), (7.05, 1.5)):
            m.box((0, y, .13), (w, .11, .1), WOOD_D, bev=.015); m.beam((-.45, y, .17), (0, y - .42, .15), .03, .03, IRON); m.beam((.45, y, .17), (0, y - .42, .15), .03, .03, IRON)
            for x in (-w / 2 + .12, -w / 5, w / 5, w / 2 - .12): m.lathe([(.02, .05), (.025, .1), (.055, .12), (.05, .19), (.03, .24), (0, .25)], 7, '#cfc9b8', (x, y, .13), crease=60)
        m.tube([(0, 6.3, .1), (0, 6.45, .5), (0, 6.42, .85)], .025, 5, IRON); m.lathe([(.22, -.08), (.07, .04), (.05, .1)], 10, '#3f4a44', (0, 6.36, .9)); m.lathe([(.0, -.16), (.05, -.12), (.055, -.06), (.03, 0)], 8, '#d8c79a', (0, 6.36, .9))
    if not broken:
        head(); [m.box((sx * .17, y, 0), (.16, .03, .03), IRON) for i, y in enumerate(np.arange(2.2, 6, .45)) for sx in ((-1, 1)[i % 2],) if lod == 0]
        m.beam((0, 6.8, -.1), (0, 0, -2.4), .02, .02, IRON) if lod < 2 else None
    else:
        with m.at((.15, 2.35, 0), (0, 0, -108)):
            with m.at((0, -2.35, 0)): m.tube([(0, 2.5, 0), (0, 5, 0), (0, 8, 0)], [.15, .14, .12], 9, c); head()
        for z, a in ((.1, .3), (.2, -.5), (.0, .9)): m.tube([(5.0, .55, z), (4, .12, z + a * .5), (2.6, .03, z + a * 1.6), (1.4, .03, z + a * 2.6)], .012, 4, '#1c1b1a')
    m.split(1.2); m.ao(.7); 
    if broken: soot(m, lambda p: .35 + .2 * wobble(p[0] * 2, p[1] * 2))
    return m

def hull(m, L, B, H, col, low, n=16, bow=.9, stern=.5, draft=1.2, sheer=1.):
    """ship's hull along z (bow +z), waterline y = 0; returns deck edge points"""
    n = n // (1 + m.lod); R = []; levels = [(-draft, .55), (-draft * .3, .9), (.02, .97), (.35, 1.), (1, 1.)]
    for i in range(n + 1):
        t = i / n; z = -L / 2 + L * t; f = min(1, (t / .16) ** .5 * (1 - stern) + stern) * min(1, max(0, (1 - t) / .3)) ** .62; s = sheer * (max(0, t - .55) ** 2 * 5 + max(0, .3 - t) ** 2 * 5); ring = []
        for y, k in levels:
            yy = y if y <= .02 else y * (H + s); rake = bow * (yy + draft) / (H + draft) * max(0, t - .7) / .3; ring.append((B / 2 * f * (k if t < .95 else k), yy, z + rake * 1.4 - (0 if t > .1 else (1 - t / .1) * .5 * (1 - yy / (H + .01)) * -1)))
        R.append(ring)
    C = [low, low, low, col, col]
    for i in range(n):
        for j in range(len(levels) - 1):
            a, b, c, d = R[i][j], R[i + 1][j], R[i + 1][j + 1], R[i][j + 1]; k = lin(low if j < 2 else col) * m.r.uniform(.9, 1.1); m.poly([b, a, d, c], k); x = lambda p: (-p[0], p[1], p[2]); m.poly([x(a), x(b), x(c), x(d)], k)
        a, b = R[i][-1], R[i + 1][-1]; y = lambda p, d=.0: (p[0] * .97, p[1] - .55 - d, p[2]); q = lambda p: (-p[0], p[1], p[2]); dk = m.vary('#6b5a48', .1)
        m.poly([q(y(a)), q(y(b)), y(b), y(a)], dk)
        for s in (1, -1):                                    # bulwark inside and its cap
            f = (lambda p: p) if s > 0 else q; P = [f(y(a)), f(a), f(b), f(y(b))]; m.poly(P[::-1] if s > 0 else P, lin(col) * .8)
    T = [tuple(p) for p in R[0]] + [(-p[0], p[1], p[2]) for p in R[0]][::-1]; m.poly(T, lin(col) * .8); m.poly(T[::-1], lin(col) * .9)
    return R
def mast(m, z, y, h, w=3, booms=True):
    m.tube([(0, y, z), (0, y + h, z)], [.2, .1], 8, '#6a5638'); m.beam((-w / 2, y + h * .72, z), (w / 2, y + h * .72, z), .12, .12, '#6a5638')
    if booms:
        for s in (-1, 1): m.beam((0, y + .8, z + s * .2), (s * .8, y + h * .62, z + s * 4.6), .13, .13, '#6a5638'); m.beam((0, y + h * .95, z), (s * .8, y + h * .62, z + s * 4.6), .03, .03, '#22211f')
    if m.lod < 2:
        for s in (-1, 1):
            for d in (-.7, .7): m.beam((0, y + h * .92, z), (s * 2.6, y - .1, z + d), .03, .03, '#22211f')
def cargo_ship(lod, sunk=False):
    """old steam freighter, 36 m, bow +z, waterline at y = 0"""
    m = Model(lod, 42); T = m.at((0, -2.2, 0), (13, 0, 17)) if sunk else m.at(); c = '#33383b'
    with T:
        R = hull(m, 36, 6.4, 2.5, c, '#6b2f25', draft=1.6, sheer=1.5); d = 1.95; w = '#a59c88'
        for z in (-3, 0): pass
        m.box((0, d + .9, -1.5), (4.6, 1.9, 6), w, bev=.06); m.box((0, d + 2.6, -.9), (4.2, 1.6, 3.6), w, bev=.06); m.box((0, d + 4.1, -.3), (3.4, 1.4, 2.2), WOOD, bev=.05); m.box((0, d + 4.88, -.3), (4, .14, 2.8), '#4a4d4f')
        m.box((0, d + 1.9, -1.5), (5.4, .12, 6.6), '#5c5346'); m.box((0, d + 3.45, -.7), (5.6, .12, 3.6), '#5c5346')
        for y, zf, n, ww in ((d + 4.2, .82, 4, .55), (d + 2.7, .92, 4, .5)): [m.box((-(n - 1) * .45 + i * .9 * (1 if ww < .6 else 1), y, zf), (ww, .55, .06), '#20262a') for i in range(n)]
        for s in (-1, 1):
            for z in (-3.4, -2, -.6, .8): m.lathe([(.2, -.03), (.2, .03)], 8, '#20262a', (s * 2.31, d + 1, z), 'x')
            m.beam((s * 2.6, d + 2.5, -4.6), (s * 2.6, d + 2.5, 1.6), .05, .05, w); m.beam((s * 2.4, d + 2.2, -3.8), (s * 2.4, d + 3, -3.8), .06, .06, IRON)
            if lod < 2: m.box((s * 2.1, d + 2.75, -3.6), (.95, .5, 2.4), '#c9c2b0', bev=.16); m.box((s * 2.1, d + 3.03, -3.6), (.8, .06, 2.1), '#7a7360')
        m.tube([(0, d + 1.9, -2.9), (0, d + 6.9, -3.2)], [.72, .68], 14, '#2b2a29', crease=40); m.lathe([(.74, 0), (.73, .8)], 14, '#7a3126', (0, d + 5.2, -3.1)); m.tube([(.95, d + 1.9, -2.7), (.95, d + 3, -2.7), (.95, d + 3.2, -2.35)], [.14, .14, .26], 8, w)
        for z in (5.6, 9.6, -8.2, -12): m.box((0, d + .28, z), (2.9, .56, 2.7), '#6f665a', bev=.05); m.box((0, d + .6, z), (2.7, .1, 2.5), '#8a8069')
        mast(m, 7.6, d, 9.5); mast(m, -10.1, d, 8.5); m.box((0, d + .35, -15.6), (3.4, .9, 2.6), w, bev=.06)
        m.box((0, d + 1.3, 14.4), (2.6, .6, 2.6), '#5c5346', bev=.05); m.lathe([(.25, -.6), (.25, .6)], 8, IRON, (0, d + 1.9, 14.2), 'x')
        for s in (-1, 1): m.box((s * 1.75, 2.6, 15.1), (.18, .7, .4), IRON, bev=.04)
    m.split(3); m.ao(2, ground=False)
    if sunk: soot(m, lambda p: .45 + .35 * wobble(p[2] * .35, p[1] * .4)); m.tris = [t for t in m.tris if max(p[1] for p in t[2]) > -1.2]
    else: m.shade(lambda p, c: c * (1 - .22 * max(0, wobble(p[2] * 1.3, p[1])))+ (lin(RUST) * .12 if wobble(p[2] * .9 + p[1], p[2]) > .4 and p[1] < 3 else 0))
    return m
def sampan(lod):
    m = Model(lod, 43); R = []; n = 10
    for i in range(n + 1):
        t = i / n; z = -2.9 + 5.8 * t; f = max(.28, math.sin(math.pi * (.12 + .8 * t)) ** .7); u = (abs(t - .5) * 2) ** 2.2; R.append([(.42 * f, -.22 + u * .5, z), (.78 * f, .3 + u * .5, z)])
    P, I = '#77583b', '#8c6c4a'
    for i in range(n):
        (a, b), (c, d) = R[i], R[i + 1]; x = lambda p: (-p[0], p[1], p[2]); g = lambda p, k=.9, h=.06: (p[0] * k, p[1] + h, p[2]); k = m.vary(P); m.poly([c, a, b, d], k); m.poly([x(a), x(c), x(d), x(b)], k); m.poly([a, c, x(c), x(a)], lin(P) * .7)
        for s in (0, 1): f = x if s else (lambda p: p); Q = [f(g(a)), f(g(c)), f(g(d, .93, 0)), f(g(b, .93, 0))]; m.poly(Q if not s else Q[::-1], m.vary(I)); m.beam(f(b), f(d), .08, .07, WOOD_D)
        m.poly([g(a), x(g(a)), x(g(c)), g(c)], m.vary(I))
    for i, f in ((0, 1), (n, -1)): a, b = R[i]; Q = [(a[0], a[1], a[2]), (b[0], b[1], b[2]), (-b[0], b[1], b[2]), (-a[0], a[1], a[2])]; m.poly(Q if f > 0 else Q[::-1], P); m.poly(Q[::-1] if f > 0 else Q, I)
    for z in (-1.3, 0, 1.4): m.box((0, .22, z), (1.35, .06, .28), WOOD)
    k = 7; A = [(.68 * math.cos(q), .3 + .85 * math.sin(q)) for q in np.linspace(0, math.pi, k + 1)]      # woven cover
    for i in range(k):
        (x0, y0), (x1, y1) = A[i], A[i + 1]; c = m.vary('#a38f5c', .1); m.poly([(x0, y0, -1.1), (x1, y1, -1.1), (x1, y1, .9), (x0, y0, .9)][::-1], c); m.poly([(x0 * .96, y0 * .97, -1.1), (x1 * .96, y1 * .97, -1.1), (x1 * .96, y1 * .97, .9), (x0 * .96, y0 * .97, .9)], c * .6)
        for z in (-1.08, -.1, .88): m.beam((x0 * 1.01, y0 + .01, z), (x1 * 1.01, y1 + .01, z), .05, .03, '#6d5a35')
    m.beam((.5, .5, -2.5), (.15, -.5, -4), .05, .05, WOOD); m.box((.1, -.6, -4.25), (.05, .5, .7), WOOD, (-35, 0, 0)); m.split(1); m.ao(.7, ground=False); return m
def bomber_twin_hull(lod):
    """invented aircraft: glass-nosed pod between two hulls, wings bent like a gull's, one propeller at each end of both hulls; no markings.
    Nose +z, origin at the middle, wings along x; nodes prop_1 to prop_4 spin"""
    m = Model(lod, 44); c, low, dk, gl = '#4c5560', '#8a8d88', '#2a2d30', '#2b3338'; n = 14 if lod == 0 else 8
    def hull(F, x0=0, y0=0):
        R = [[(x0 + rx * math.sin(a), y0 + yo + ry * math.cos(a), z) for a in [6.2832 * j / n for j in range(n)]] for z, rx, ry, yo in F]
        for i in range(len(F) - 1):
            for j in range(n): k = (j + 1) % n; a = 6.2832 * (j + .5) / n; m.poly([R[i][j], R[i + 1][j], R[i + 1][k], R[i][k]], m.vary(c if math.cos(a) > -.3 else low, .05), 30)
        m.poly(R[0], c); m.poly(R[-1][::-1], dk)
    def slab(P0, P1):
        """wing piece between two sections (x, y, z, chord, thickness)"""
        s = 1 if P1[0] > P0[0] else -1; S = lambda x, y, z, ch, t: [(x, y, z + ch * .5), (x, y + t * .55, z + ch * .28), (x, y + t * .45, z - ch * .1), (x, y, z - ch * .5), (x, y - t * .3, z - ch * .1), (x, y - t * .45, z + ch * .25)]; A, B = S(*P0), S(*P1)
        for i in range(6): k = (i + 1) % 6; P = [A[i], A[k], B[k], B[i]]; m.poly(P[::-1] if s > 0 else P, m.vary(c if i < 3 else low, .06))
        m.poly(B[::-1] if s > 0 else B, c)
    hull([(-4.2, .1, .12, .35), (-3.2, .6, .7, .15), (-1, 1.15, 1.25, 0), (2, 1.3, 1.35, 0), (4, 1.15, 1.15, -.05), (4.6, 1.0, 1.0, -.08)])
    m.lathe([(1.0, 4.6), (.95, 5.1), (.72, 5.7), (.38, 6.05), (0, 6.15)], n, gl, (0, -.08, 0), 'z', crease=20)
    for a in range(6 if lod == 0 else 0): t = a * 1.047; m.tube([(1.02 * math.cos(t), -.08 + 1.02 * math.sin(t), 4.6), (.97 * math.cos(t), -.08 + .97 * math.sin(t), 5.1), (.74 * math.cos(t), -.08 + .74 * math.sin(t), 5.7), (0, -.08, 6.18)], .035, 4, dk)
    m.blob((0, 1.2, 2.2), .6, gl, 1, 0, (.9, .7, 1.5), 30); m.box((0, -1.32, .6), (.9, .14, 3.2), dk)
    p = 0
    for s in (-1, 1):
        X = 4.6 * s; hull([(-9.6, .22, .3, .55), (-6, .42, .5, .4), (-2.6, .62, .75, .1), (1.5, .74, .9, 0), (4.6, .72, .8, 0), (5.3, .5, .55, 0)], X, 1.35)
        slab((.9 * s, .25, .6, 4.6, .7), (X, 1.5, .5, 4.3, .75)); slab((X, 1.5, .5, 4.3, .75), (10.5 * s, .55, -.1, 3.1, .5)); slab((10.5 * s, .55, -.1, 3.1, .5), (15.6 * s, .95, -1.3, 1.2, .16))
        fin = [(X, 1.7, -9.7), (X, 1.75, -7.2), (X, 4.0, -8.9), (X, 4.15, -9.9)]; w = np.array([.1, 0, 0]); A, B = [np.array(q) + w for q in fin], [np.array(q) - w for q in fin]
        m.poly(A[::-1], c); m.poly(B, c); [m.poly([A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]], dk) for i in range(4)]
        for z, d in ((5.42, 1), (-2.9, -1)):                                 # pulling in front, pushing behind the wing on a pylon
            p += 1; y = 1.35 if d > 0 else 3.0
            if d < 0: m.part('body'); m.box((X, 2.35, -1.6), (.22, 1.1, 1.5), c, top=.8); m.lathe([(.12, -2.75), (.4, -2.3), (.5, -1.2), (.42, -.4), (.15, -.1)], n, c, (X, y, 0), 'z', crease=35)
            q = (X, y, z); m.part(f'prop_{p}', q); m.lathe([(.05, -.3), (.2, -.1), (.18, .12), (0, .32)] if d > 0 else [(0, -.32), (.18, -.12), (.2, .1), (.05, .3)], 9, dk, q, 'z')
            for a in range(4):
                with m.at(q, (0, 0, a * 90 + p * 23)): m.box((0, .95, 0), (.22, 1.7, .05), dk, (0, 24 * d, 0), top=.6)
    m.part('body'); slab((-4.6, 4.0, -9.35, 1.7, .22), (4.6, 4.0, -9.35, 1.7, .22))
    m.ao(2, ground=False); m.clip('Spin', .5, {(f'prop_{i}', 'rotation'): [(t * .125, (0, 0, math.sin(-t * math.pi / 4), math.cos(t * math.pi / 4))) for t in range(5)] for i in range(1, 5)}); return m
def wheel(m, c, r, w, col, n=16, spokes=10):
    m.tube([(c[0], c[1] + r * math.cos(a), c[2] + r * math.sin(a)) for a in np.linspace(0, 6.2832, n + 1)], w, 4, col, caps=False); m.lathe([(r * .16, -w * 1.6), (r * .16, w * 1.6)], 8, WOOD_D, c, 'x')
    for i in range(spokes // (1 + m.lod)): a = 6.2832 * i / (spokes // (1 + m.lod)); m.beam(c, (c[0], c[1] + r * .96 * math.cos(a), c[2] + r * .96 * math.sin(a)), w * .9, w * .9, WOOD)
def handcart(lod):
    """two-wheeled cart loaded for flight; shafts to +z"""
    m = Model(lod, 45); r = m.r
    for s in (-1, 1): wheel(m, (s * .68, .5, 0), .47, .035, '#3b352f'); m.beam((s * .45, .62, -1.1), (s * .4, .8, 2.1), .08, .08, WOOD_D); m.beam((s * .5, .92, -1.05), (s * .5, .95, .95), .05, .1, WOOD); [m.beam((s * .5, .66, z), (s * .5, .95, z), .05, .05, WOOD_D) for z in (-1, 0, .9)]
    m.beam((-.68, .5, 0), (.68, .5, 0), .07, .07, IRON); m.beam((-.42, .8, 2.05), (.42, .8, 2.05), .06, .06, WOOD); m.beam((0, .62, -1), (0, .02, -1.1), .07, .07, WOOD_D)
    for i in range(7): m.box((0, .7, -1 + i * .32), (.95, .04, .29), m.vary(WOOD, .2))
    m.box((-.18, .95, -.6), (.5, .46, .6), '#7a3a2c', (0, 6, 0), bev=.03); m.box((-.18, 1.19, -.6), (.54, .05, .64), '#5e2c22', (0, 6, 0)); m.box((.22, .88, .45), (.44, .3, .66), '#7d6243', (0, -8, 0), bev=.03)
    m.blob((.24, 1.0, -.45), .33, '#5c6e7c', 2, .07, (1, .8, 1.1), 50); m.blob((-.2, .98, .35), .36, '#8b7a5b', 2, .07, (.95, .75, 1.15), 50); m.blob((.1, 1.3, -.1), .34, '#7f4a44', 2, .07, (1.15, .6, 1.1), 50)
    m.tube([(-.3, 1.42, -.75), (.35, 1.45, .75)], .13, 9, '#b59f6b'); m.lathe([(.2, 0), (.24, .1), (.21, .12), (.19, .03)], 12, '#3a3c3e', (.38, .98, .85), 'y')
    for z in (-.55, .15, .6): m.tube([(-.5, .92, z), (-.34, 1.3, z), (.02, 1.64 if z == .15 else 1.5, z), (.4, 1.3, z), (.5, .92, z)], .013, 4, '#b9a477')
    m.split(.8); m.ao(.7); return m
def truck_old(lod):
    """1930s flatbed lorry, front +z"""
    m = Model(lod, 46); c = '#4f5a4c'
    for z in (1.75, -1.35):
        for s in (-1, 1): m.lathe([(.28, -.1), (.42, -.1), (.44, -.05), (.44, .05), (.42, .1), (.28, .1)], 16, '#262423', (s * .8, .44, z), 'x'); m.lathe([(.27, -.07), (.1, -.09), (.1, .11), (.27, .07)], 12, c, (s * .8, .44, z), 'x')
        m.beam((-.8, .44, z), (.8, .44, z), .1, .1, IRON)
    for s in (-1, 1):
        m.beam((s * .35, .68, -2.4), (s * .35, .68, 2.3), .1, .14, IRON); P = [(s * .82, .5, 2.42), (s * .82, .9, 2.2), (s * .82, 1.02, 1.75), (s * .82, .9, 1.3), (s * .82, .55, .95), (s * .82, .5, .3)]
        for a, b in zip(P, P[1:]): m.beam(a, b, .34, .05, '#2e332e')
        m.lathe([(.05, -.16), (.13, -.02), (.15, .05), (.13, .06)], 10, IRON, (s * .5, 1.06, 2.2), 'z'); m.mat = 'Lit'; m.lathe([(.125, .062), (0, .07)], 10, '#d8b878', (s * .5, 1.06, 2.2), 'z'); m.mat = 'Paint'
    m.box((0, 1.02, 1.6), (.78, .62, 1.2), c, bev=.06, top=.9); m.box((0, 1.0, 2.23), (.72, .62, .08), IRON, bev=.02); [m.box((-.28 + i * .093, 1.0, 2.285), (.03, .54, .03), '#777b7c') for i in range(7) if lod == 0]
    for s in (-1, 1): [m.box((s * .38, 1.0, 1.25 + i * .16), (.03, .34, .06), '#2e332e') for i in range(5) if lod == 0]
    m.box((0, 1.05, .45), (1.42, .75, 1.05), c, bev=.05); m.box((0, 2.05, .4), (1.5, .1, 1.25), '#3a4038', bev=.04); m.box((0, 1.72, -.05), (1.4, .62, .05), c)
    for s in (-1, 1): m.box((s * .68, 1.72, .93), (.07, .62, .07), c); m.box((s * .7, 1.5, .45), (.05, .16, 1), c); m.box((s * .7, 1.75, -.02), (.05, .55, .1), c); m.box((s * .73, 1.3, .3), (.03, .04, .14), '#8a8c8a')
    m.mat = 'Glass'; m.poly([(-.66, 1.44, .94), (.66, 1.44, .94), (.66, 2.0, .92), (-.66, 2.0, .92)], '#26313a'); m.mat = 'Paint'; m.box((0, .62, 2.5), (1.7, .12, .08), IRON, bev=.02)
    m.box((0, .88, -1.35), (1.8, .1, 2.5), WOOD_D)
    for i in range(6): m.box((-.75 + i * .3, .95, -1.35), (.28, .04, 2.5), m.vary(WOOD, .18))
    for s in (-1, 1):
        for y in (1.08, 1.28): m.box((s * .9, y, -1.35), (.05, .16, 2.5), m.vary(WOOD, .15))
        [m.box((s * .93, 1.15, z), (.05, .5, .08), WOOD_D) for z in (-2.5, -1.35, -.2)]
    for y in (1.08, 1.28): m.box((0, y, -.12), (1.8, .16, .05), m.vary(WOOD)); m.box((0, y, -2.6), (1.8, .16, .05), m.vary(WOOD))
    m.split(.9); m.ao(.8); soot(m, lambda p: .22 * max(0, 1 - p[1] / .9) + .06 * wobble(p[0] * 3, p[2] * 2)); return m
def suitcase(lod):
    m = Model(lod, 51); m.box((0, .22, 0), (.62, .42, .2), '#7b4f33', bev=.025); m.box((0, .22, 0), (.63, .025, .205), '#4a2f20')
    for x in (-.17, .17): m.box((x, .22, 0), (.045, .43, .21), '#4a2f20'); m.box((x, .33, .11), (.05, .05, .02), '#b0985a')
    for sx in (-1, 1):
        for y in (.05, .39):
            for z in (-.075, .075): m.box((sx * .285, y, z), (.075, .075, .066), '#5b3a27')
    m.tube([(-.09, .43, 0), (-.08, .49, 0), (.08, .49, 0), (.09, .43, 0)], .014, 5, '#4a2f20'); m.tube([(-.32, .15, .02), (0, .14, .115), (.32, .16, .02)], .008, 4, '#b9a477'); m.ao(.3); return m
def cloth_bundle(lod):
    m = Model(lod, 52); c = '#4d6076'; m.blob((0, .2, 0), .27, c, 2, .05, (1.15, .8, .95), 50, low='#33404f', flat=.0)
    m.blob((0, .43, 0), .065, '#3f5063', 1, .05)
    for a, L in ((20, .2), (200, .2), (110, .15), (290, .15)):
        t = math.radians(a); d = np.array([math.cos(t), 0, math.sin(t)]); m.tube([(0, .43, 0), d * L * .5 + (0, .49, 0), d * L + (0, .42, 0)], [.03, .055, .02], 5, m.vary(c), sq=.4)
    for a in range(0, 360, 45): t = math.radians(a); m.tube([(math.cos(t) * k * .3, y, math.sin(t) * k * .25) for k, y in ((.12, .425), (.5, .385), (.86, .28))], [.028, .02, .006], 4, '#5d7189', crease=60)
    m.ao(.3); return m
def kerosene_lamp(lod):
    """node `flame` can be hidden"""
    m = Model(lod, 53); m.mat = 'Metal'; c = '#5c4a34'; m.lathe([(.075, 0), (.08, .015), (.08, .055), (.05, .075), (.04, .09), (.045, .1)], 12, c, crease=40); m.lathe([(.05, .235), (.055, .25), (.035, .285), (.03, .31), (.0, .32)], 12, c, crease=40)
    for s in (-1, 1): m.tube([(s * .065, .05, 0), (s * .085, .1, 0), (s * .085, .24, 0), (s * .045, .275, 0)], .008, 5, c)
    m.tube([(-.085, .22, 0), (-.08, .35, 0), (0, .4, 0), (.08, .35, 0), (.085, .22, 0)], .004, 4, '#2f2d2b')
    for a in range(4): t = a * 1.5708 + .78; m.tube([(.05 * math.cos(t), .1, .05 * math.sin(t)), (.068 * math.cos(t), .165, .068 * math.sin(t)), (.05 * math.cos(t), .24, .05 * math.sin(t))], .003, 3, '#2f2d2b')
    m.ao(.2); m.part('flame', (0, .12, 0), 'Glow'); m.tube([(0, .1, 0), (0, .125, 0), (0, .155, 0), (0, .2, 0)], [.012, .024, .018, 0], 7, ['#ff8a2a', '#ffc04a', '#ffe9a0', '#ffd070'], crease=60)
    m.part('glass', (0, .1, 0), 'Haze'); co = lin('#ffc878'); m.lathe([(.042, .1), (.062, .15), (.058, .2), (.046, .235)], 12, [np.array([*co, .22])] * 4, crease=60)
    m.clip('Burn', 1.2, {('flame', 'scale'): [(i * .1, (1 + .08 * math.sin(i * 2.6), 1 + .16 * math.sin(i * 1.0472), 1 + .08 * math.cos(i * 2.1) - .08 * (math.cos(0) if i in (0, 12) else math.cos(i * 2.1)))) if i not in (0, 12) else (i * .1, (1, 1, 1)) for i in range(13)]}); return m

# ---- effects: unlit, loop unless said otherwise
F0, F1, F2, F3 = '#fff0a8', '#ffb53a', '#f2641a', '#a3240c'
def tongue(m, p, h, r, seed, lean=(0, 0), inner=False):
    """one lick of flame"""
    k = 7; R = [0, .62, 1, .92, .66, .34, 0]; C = [F1, F1, F0, F1, F2, F2, F3] if not inner else [F0, F0, F0, F0, F1, F1, F2]
    pts = [(p[0] + lean[0] * (i / 5) ** 1.6 + r * .32 * math.sin(i * 1.5 + seed), p[1] + h * i / 5, p[2] + lean[1] * (i / 5) ** 1.6 + r * .32 * math.cos(i * 1.3 + seed)) for i in range(6)]; pts = [(pts[0][0], pts[0][1] - r * .4, pts[0][2])] + pts
    m.tube(pts, [r * q for q in R], 6, C, caps=False, crease=0, twist=.35)
def flicker(m, name, dur, i, amp=.22, sway=5):
    n = 12; w = 6.2832 / n; ph = i * 2.1
    m.clips.setdefault('Burn', (dur, {}))[1].update({(name, 'scale'): [(dur * t / n, (1 + amp * .4 * math.sin(2 * w * t + ph), 1 + amp * math.sin(w * t * (1 + i % 2) + ph), 1 + amp * .4 * math.cos(2 * w * t + ph))) for t in range(n + 1)], (name, 'rotation'): [(dur * t / n, quat(sway * math.sin(w * t + ph), 0, sway * math.cos(w * t + ph * 1.7))) for t in range(n + 1)]})
def fire(lod, size, spots, seed, dur):
    m = Model(lod, seed); r = m.r
    for i, (x, z, h) in enumerate(spots):
        n = f'flame_{i + 1}'; p = (x * size, 0, z * size); m.part(n, p, 'Glow'); H, q = h * size, .24 * size * (h ** .5)
        tongue(m, p, H, q, i * 1.7, (r.uniform(-.12, .12) * size, r.uniform(-.1, .1) * size))
        for j in range(3): a = j * 2.1 + i; tongue(m, (p[0] + q * .75 * math.cos(a), 0, p[2] + q * .75 * math.sin(a)), H * r.uniform(.38, .66), q * .55, j + i, (q * .5 * math.cos(a), q * .5 * math.sin(a)), j == 0)
        flicker(m, n, dur, i)
    return m
def fire_small(lod): return fire(lod, 1, [(0, 0, 1.1), (-.3, .12, .7), (.28, -.1, .78)], 61, 1.)
def fire_large(lod):
    m = fire(lod, 2.6, [(0, 0, 1.35), (-.5, .1, .95), (.48, .05, 1.05), (-.2, -.4, .85), (.22, .38, .8), (.85, -.12, .6), (-.9, -.1, .55)], 62, 1.4); r = m.r
    for i in range(4):
        n = f'spark_{i + 1}'; p = (r.uniform(-1.4, 1.4), 2.2, r.uniform(-.8, .8)); m.part(n, p, 'Glow'); m.box(p, (.09, .16, .05), F1, (20, 40, 30)); [m.box((p[0] + r.uniform(-.7, .7), p[1] + r.uniform(-.9, .9), p[2] + r.uniform(-.5, .5)), (.05, .1, .04), F0, (0, 30, 40)) for _ in range(2)]
        t0 = i / 4 * 1.4; f = lambda t: (.35 * math.sin(t * 5 + i), 3.4 * ((t + t0) % 1.4) / 1.4, .2 * math.cos(t * 4)); g = lambda t: max(.01, max(0, math.sin(math.pi * (((t + t0) % 1.4) / 1.4))) ** .5); K = [1.4 * k / 24 for k in range(25)]
        m.clips['Burn'][1].update({(n, 'translation'): [(t, f(t if k < 24 else 0)) for k, t in enumerate(K)], (n, 'scale'): [(t, (g(t if k < 24 else 0),) * 3) for k, t in enumerate(K)]})
    return m
def smoke_column(lod):
    """12 m black smoke; clip Rise loops"""
    m = Model(lod, 63); n, dur = 11, 9.; at = lambda k: np.array([.35 * math.sin(k * 1.1) + .035 * k * k, .5 + 1.15 * k, .3 * math.cos(k * .9)]); size = lambda k: .55 + .21 * k; m.r.seed(5)
    for i in range(n):
        name = f'puff_{i + 1}'; p = at(i); s = size(i); t = i / n; m.part(name, tuple(p), 'Glow'); u, d = lin('#474240'), lin('#1c1918')
        for q in range(4): m.blob(p + np.array([m.r.uniform(-.5, .5), m.r.uniform(-.35, .35), m.r.uniform(-.5, .5)]) * s, s * m.r.uniform(.62, .95), u * m.r.uniform(.85, 1.15), 1, .14, crease=0, low=d)
        T, S, R = [], [], []
        for k in range(23):                              # each puff rises one step past the top, then starts again at the bottom
            f = i + k / 22 * n; w = f >= n; e = f - n if w else f
            if w and T and not hasattr(m, '_w'): m._w = 1
            T.append((dur * k / 22, at(e) - p)); fade = min(1, (n - e) / 1.5) * min(1, .25 + e); S.append((dur * k / 22, (max(.01, size(e) / s * fade),) * 3)); R.append((dur * k / 22, quat(0, 360 * k / 22, 0)))
        cut = [k for k in range(1, 23) if (i + k / 22 * n >= n) != (i + (k - 1) / 22 * n >= n)]
        for k in cut[:1]:                                # jump down while invisible
            t0 = dur * k / 22 - 1e-3; T.insert(k, (t0, at(n) - p)); S.insert(k, (t0, (.01,) * 3)); 
            if k + 1 < len(S): S[k + 1] = (S[k + 1][0], (.01,) * 3)
        m.clips.setdefault('Rise', (dur, {}))[1].update({(name, 'translation'): T, (name, 'scale'): S, (name, 'rotation'): R})
    m.part('hot_base', (0, 0, 0), 'Glow')
    for a in range(5): m.blob((.42 * math.cos(a * 1.26), .3 + .12 * (a % 2), .42 * math.sin(a * 1.26)), .42, '#4a2a1e', 1, .16, low='#d9541c')
    return m
def explosion(lod):
    """clip Burst plays once, 1.8 s; hide the model when it ends"""
    m = Model(lod, 64); r = m.r; D = 1.8; K = lambda f, n=18: [(D * i / n, f(i / n)) for i in range(n + 1)]; tr = {}
    m.part('flash', (0, .5, 0), 'Glow')
    for i in range(16):
        a, e = i * 2.4, r.uniform(.1, 1.2); d = np.array([math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)]); L = r.uniform(1.8, 3.2); m.tube([d * .3 + (0, .5, 0), d * L * .5 + (0, .5, 0), d * L + (0, .5, 0)], [.2, .11, 0], 4, [F0, F1, F2], caps=False, crease=0)
    m.blob((0, .55, 0), .7, F0, 1, .1); tr[('flash', 'scale')] = K(lambda t: (max(.01, min(1, t * 12) * max(0, 1 - max(0, t - .1) * 3.2)),) * 3)
    for i in range(9):
        a = i * 2.4; q = .0 if i == 0 else .75; p = np.array([q * math.cos(a), .75 + (i % 3) * .55, q * math.sin(a)]); n = f'ball_{i + 1}'; m.part(n, tuple(p), 'Glow')
        for j in range(3): m.blob(p + np.array([r.uniform(-.3, .3), r.uniform(-.2, .3), r.uniform(-.3, .3)]), r.uniform(.42, .68), lin(F2) if j else lin('#5a2a1c'), 1, .16, low=F0 if j else F1)
        out = p * (.9, .9, .9); tr[(n, 'translation')] = K(lambda t: tuple(out * (1 - (1 - t) ** 3) - out * .6 + (0, 1.2 * t, 0))); tr[(n, 'scale')] = K(lambda t: (max(.01, min(1, t * 7) * (1 + .5 * t) * max(0, 1 - max(0, t - .35) * 1.9)),) * 3)
    for i in range(6):
        a = i * 1.05 + .4; p = np.array([.7 * math.cos(a), 1.7 + .35 * (i % 2), .7 * math.sin(a)]); n = f'smoke_{i + 1}'; m.part(n, tuple(p), 'Glow'); m.blob(p, .75, '#3a3432', 1, .16, low='#4d2415'); m.blob(p + (.3, .3, .1), .55, '#443e3b', 1, .16, low='#2a1e19')
        tr[(n, 'translation')] = K(lambda t: tuple(np.array([p[0], 0, p[2]]) * .8 * t + (0, 2.6 * t - .8, 0))); tr[(n, 'scale')] = K(lambda t: (max(.01, min(1, max(0, t - .08) * 3.2) * (1 + .5 * t) * min(1, (1 - t) * 3.2)),) * 3)
    for i in range(14):
        a = i * 2.4; v = r.uniform(1.6, 3.6); u = r.uniform(3.5, 6.5); p = np.array([math.cos(a) * 1.5, 1.2 + (i % 4) * .5, math.sin(a) * 1.5]); n = f'chunk_{i + 1}'; m.part(n, tuple(p)); m.box(p, (.24, .13, .15), m.vary(r.choice([BRICK, CHAR, ASH]), .2), (r.uniform(0, 90), a * 57, 20))
        g = lambda t, a=a, v=v, u=u, p=p: tuple(np.array([math.cos(a) * v * t * D, max(.08, .4 + u * t * D - 4.9 * (t * D) ** 2), math.sin(a) * v * t * D]) - p); tr[(n, 'translation')] = K(g); tr[(n, 'rotation')] = K(lambda t: quat(min(t, .8) * 700 % 360, a * 57, min(t, .8) * 400 % 360)); tr[(n, 'scale')] = K(lambda t: (max(.01, min(1, t * 20) * min(1, (1 - t) * 8)),) * 3)
    m.clip('Burst', D, tr); return m
def searchlight_beam(lod):
    """60 m of light along +z from the lens; hang it on the `head` node of wartime/searchlight"""
    m = Model(lod, 66); m.part('beam', mat='Haze'); co = lin('#cfe0ee'); n = 20; q = lambda r, z, a: (r * math.cos(a), r * math.sin(a), z)
    for r0, r1, al in ((.52, 5.5, .16), (.36, 3.2, .16)):
        for j in range(n): a, b = 6.2832 * j / n, 6.2832 * (j + 1) / n; m.poly([q(r0, .56, a), q(r0, .56, b), q(r1, 60, b), q(r1, 60, a)], [np.array([*co, al])] * 2 + [np.array([*co, 0])] * 2)
    return m
def bomb_shadow(lod):
    """shadow of something falling: soft dark blot with a finned bomb's outline, grows to 1 m radius over 2 s; put it on the ground, scale to need, start the hit when clip Fall ends"""
    m = Model(lod, 65); K = lin('#07080a'); n = 40; m.part('blot', (0, .02, 0), 'Haze'); q = lambda r, a, y: (r * math.cos(a), y, r * math.sin(a))
    for r0, r1, a0, a1 in ((0, .45, .5, .42), (.45, .8, .42, .16), (.8, 1.0, .16, 0)):
        for j in range(n): a, b = 6.2832 * j / n, 6.2832 * (j + 1) / n; A, B = np.array([*K, a0]), np.array([*K, a1]); m.poly([q(r0, b, .02), q(r1, b, .02), q(r1, a, .02), q(r0, a, .02)] if r0 else [q(r1, b, .02), q(r1, a, .02), (0, .02, 0)], [A, B, B, A] if r0 else [B, B, A])
    m.part('shape', (0, .03, 0), 'Haze'); d = np.array([*K, .55]); L = [(-.52, .06), (-.34, .15), (0, .19), (.24, .15), (.40, .07)]
    for (x0, w0), (x1, w1) in zip(L, L[1:]): m.poly([(x0, .03, w0), (x1, .03, w1), (x1, .03, -w1), (x0, .03, -w0)], d)
    m.poly([(.40, .03, .07), (.58, .03, .22), (.58, .03, -.22), (.40, .03, -.07)], d)
    m.clip('Fall', 2, {(k, 'scale'): [(i * .1, (v := .18 + .82 * (i / 20) ** 1.8, 1, v)) for i in range(21)] for k in ('blot', 'shape')}); return m
