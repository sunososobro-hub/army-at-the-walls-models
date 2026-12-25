#!/usr/bin/env python3
"""Pastry shop (shop_sweet) and bubble-tea shops (shop_tea, shop_tea_2f) of taiwan/lowpoly.  python3 tools/siege/teashop.py <folder with the first versions> [output folder]
Low-poly on purpose, no new pictures. Walls, roof, posts, sign, door boards, trays and flower pots are taken over; the flat brown board becomes a real room and the coloured cubes become goods.
Same conventions as oldstreet.py: origin in the middle of the front wall on the ground, z towards the street, moved into place by shift()."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses import Part, load, DIR
from stall import raw, tube, lin, mul
from clothshop import pieces, ring, shelf, plant, jar, DARK, WOOD, OAK, RED, CREAM, BLACK, BAMBOO, PINK, GOLD, GREEN, TEAL, PLUM, WHITE, SKY, ROSE
from oldstreet import save, room, shift, join, disc, tag, ball, stool, STEEL, FLAT

YELLOW, BRICK, PEARL = lin('ffd34e'), lin('b5603f'), lin('1d1210')

def dome(m, c, rx, rz, prof, cols, n=8, turn=0, wob=0):
    """flat round or oval thing seen from above: profile [(share of the radius, height)], closed at the top; wob pushes every second corner in, for scalloped rims"""
    x, y, z = c; A = [2 * math.pi * k / n for k in range(n)]
    P = [[(x + rx * r * (1 - wob * (k % 2) * (r > .7)) * math.cos(a + turn), y + h, z + rz * r * (1 - wob * (k % 2) * (r > .7)) * math.sin(a + turn)) for k, a in enumerate(A)] for r, h in prof]
    for i in range(len(prof) - 1):
        for k in range(n): q = (k + 1) % n; e = A[k] + math.pi / n + turn; m.poly([P[i][k], P[i][q], P[i + 1][q], P[i + 1][k]], [cols[i]] * 2 + [cols[i + 1]] * 2, (math.cos(e), .6 if prof[i][0] > prof[i + 1][0] else -.2, math.sin(e)))
    m.poly(P[-1], cols[-1], (0, 1, 0))
def quad(m, x0, x1, y0, y1, z, col): m.poly([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], col, (0, 0, 1))

def pots(src, skip):
    """the old flower pots of clutter_1 that stay: [(x, z, r, h)], in file coordinates"""
    j, B = load(src); nd = next(n for n in j['nodes'] if n['name'] == 'clutter_1'); p = j['meshes'][nd['mesh']]['primitives'][0]; X = raw(j, B, p['attributes']['POSITION']); F = raw(j, B, p['indices']).reshape(-1, 3).astype(int); r = pieces(X, F); out = []
    for c in sorted(set(r)):
        q = X[F[r == c].ravel()]; lo, hi = q.min(0), q.max(0)
        if lo[1] < .05 and hi[1] < .35 and not skip(lo, hi): out.append(((lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, (hi[0] - lo[0]) / 2, hi[1] - lo[1]))
    return out
def bush(m, c, y0, h0, r, h, seed, cols, leaves):
    """plant() without its pot: the old pot stays below it"""
    t = Part(); plant(t, c, y0, r * .55, h0, r, h, seed, cols, DARK, leaves); I = t.I[3 * 2 * 3 * 7:]; u = sorted(set(I)); at = {k: i for i, k in enumerate(u)}; t.V = [t.V[k] for k in u]; t.I = [at[i] for i in I]; join(m, t)
def bracket(m, x, y, w, d):
    """wooden shelf on the wall that carries the shop's big trade mark"""
    m.box((x - w, y - .04, 0), (x + w, y, d), WOOD, 'xXyYZ', mul(WOOD, .55))
    for s in (-1, 1): X = x + s * w * .6; m.poly([(X, y - .04, d * .8), (X, y - .04, .15), (X, y - .16, .15)], mul(WOOD, .6), (1, 0, 0)); m.poly([(X, y - .04, d * .8), (X, y - .04, .15), (X, y - .16, .15)], mul(WOOD, .6), (-1, 0, 0))
def keep(lo, hi, uv): return hi[1] - lo[1] > 2.2 or hi[1] < .09 or (lo[1] > 2.3 and hi[0] - lo[0] > 2)      # posts, sill, lintel, sign frame, ridge

# ---------------------------------------------------------------- pastry shop
CRUST, BAKED, FLAKY, LEAFG = lin('e0a048'), lin('9c5a22'), lin('f3e6c4'), lin('4c8a3c')
def mooncake(m, c, r, k):
    x, y, z = c; dome(m, c, r, r, [(1, 0), (1.03, .03), (.88, .046)], [mul(BAKED, .8), CRUST, mul(CRUST, 1.12)], 10, k, .1); disc(m, (x, y + .048, z), r * .56, 6, BAKED, t=k); disc(m, (x, y + .05, z), r * .42, 4, mul(CRUST, 1.2), t=k)
def turtle(m, c, r, k):
    """red turtle cake on its leaf"""
    x, y, z = c; m.poly([(x + a * r * 1.35, y + .003, z + b * r * 1.3) for a, b in ((-1, 0), (-.5, -.85), (.5, -.85), (1, 0), (.5, .85), (-.5, .85))], [LEAFG, mul(LEAFG, 1.4)] * 3, (0, 1, 0))
    R = lin('d8281e'); dome(m, (x, y + .004, z), r * 1.06, r * .86, [(1, 0), (.86, .034), (.4, .052)], [mul(R, .5), R, mul(R, 1.5)], 8); m.poly([(x + a * r * .3, y + .058, z + b * r * .26) for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))], mul(R, .55), (0, 1, 0))
def flaky(m, c, r, k): x, y, z = c; dome(m, c, r, r, [(.8, 0), (1, .022), (.72, .052), (.3, .062)], [mul(CRUST, .8), CRUST, FLAKY, WHITE], 8, k); disc(m, (x, y + .064, z), r * .2, 4, RED)
def giftbox(m, x, y, z, w, h, d, col, lab=GOLD):
    """box with a lid, a gold label and a ribbon. x: middle, z: front"""
    a, b = x - w / 2, x + w / 2; m.box((a, y, z - d), (b, y + h, z), col, 'xXYZ', mul(col, .55)); quad(m, a + w * .3, b - w * .3, y + h * .2, y + h * .8, z + .003, lab); quad(m, a, b, y + h * .66, y + h * .72, z + .002, mul(col, .45)) if h > .1 else None
def cookiejar(m, c, r, h, col, lid, k):
    """glass jar: pale glass above, biscuits showing through below, a coloured lid"""
    x, y, z = c; G = lin('cfe0dc'); tube(m, [(x, y, z), (x, y + h * .72, z)], [r, r], [mul(col, .7), col], 7, turn=k); tube(m, [(x, y + h * .72, z), (x, y + h * .86, z)], [r, r * .8], [G, mul(G, 1.1)], 7, turn=k)
    tube(m, [(x, y + h * .86, z), (x, y + h, z)], [r * .86, r * .86], [mul(lid, .7), lid], 7, (False, True), k)
    for i in range(5): a = .45 + i * .55; b = h * (.14 + .2 * ((i * 2 + k) % 3)); u = (math.cos(a), 0, math.sin(a)); m.poly(ring((x + r * .99 * u[0], y + b, z + r * .99 * u[2]), r * .27, 5, ((-u[2], 0, u[0]), (0, 1, 0)), i), mul(col, 1.45 if i % 2 else .55), u)
def tin(m, c, r, h, col, k): x, y, z = c; tube(m, [(x, y, z), (x, y + h * .6, z), (x, y + h * .6, z), (x, y + h, z)], [r, r, r * 1.05, r * 1.05], [mul(col, .55), col, mul(GOLD, .9), GOLD], 8, turn=k); disc(m, (x, y + h, z), r * 1.05, 8, mul(col, 1.1), t=k)
def mould(m, x, y, z, k):
    """carved wooden mooncake mould hanging by its handle"""
    m.poly(ring((x, y, z), .105, 8, t=.39), mul(OAK, 1.1), (0, 0, 1)); m.poly([(x + a, y + b, z - .03) for a, b in ((-.12, -.1), (.12, -.1), (.12, .1), (.03, .14), (.03, .3), (-.03, .3), (-.03, .14), (-.12, .1))], WOOD, (0, 0, 1)); m.poly(ring((x, y, z + .003), .08, 8), mul(WOOD, .55), (0, 0, 1)); m.poly(ring((x, y, z + .006), .045, 6 - k % 2), OAK, (0, 0, 1))

def sweet_shop(src, dst):
    m, s, foot = Part(), Part(), Part(); hx = 1.58; wall, back, yo, zf = room(m, src, hx, 2.42, (.55, foot)); zb = -.62; zs = zb + .42
    for y in (.98, 1.42, 1.86): shelf(m, y, hx, zb)
    # the counter: wooden boards, dark foot, a band with small gold moons; the old trays stay on top
    a, b, zc = -1.1, 1.1, .72; n = 8
    for i in range(n): x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; c = mul(CREAM, (.96, .84)[i % 2]); quad(m, x0, x1, .08, .62, zc, [mul(c, .72)] * 2 + [c] * 2)
    for q, X in ((-1, a), (1, b)): m.poly([(X, .0, .17), (X, .0, zc), (X, .8, zc), (X, .8, .17)], [mul(CREAM, .6)] * 2 + [mul(CREAM, .85)] * 2, (q, 0, 0))
    m.box((a, 0, .3), (b, .08, zc + .012), DARK, 'YZ'); m.box((a - .01, .62, .6), (b + .01, .8, zc + .015), BRICK, 'YyZ', mul(BRICK, .8)); m.box((a - .03, .8, .15), (b + .03, .85, .75), DARK, 'xXYZ', mul(DARK, .7))
    for i in range(5): m.poly(ring((-.84 + i * .42, .71, zc + .018), .05, 6), GOLD, (0, 0, 1))
    for t, (cx, f) in enumerate(((-.735, mooncake), (0, turtle), (.735, flaky))):
        for i in range(6): f(m, (cx - .2 + .2 * (i % 3), .884, .345 + .2 * (i // 3)), (.085, .076, .085)[t], i * .7)
        quad(m, cx - .1, cx + .1, .79, .865, .757, CREAM); quad(m, cx - .07, cx + .07, .815, .84, .759, (BAKED, RED, LEAFG)[t])
    # shelves: gift boxes in piles, glass jars of biscuits, round wedding-cake tins
    P = (RED, lin('e8b93c'), BRICK, RED, PLUM, lin('d88a2c'))
    for i, (x, k) in enumerate(((-.82, 2), (-.42, 3), (.02, 2), (.44, 3), (.86, 2), (1.29, 3))):
        for q in range(k): giftbox(m, x + .01 * ((q * 5 + i) % 3 - 1), .98 + q * .11, zs - .03 - .015 * (q % 2), .36, .105, .28, mul(P[(i + q) % 6], 1), GOLD if P[(i + q) % 6] in (RED, PLUM, BRICK) else RED)
    for i, x in enumerate((-.86, -.55, .5, .81, 1.12)): cookiejar(m, (x, 1.42, zs - .14), .12, .33, (lin('d8a050'), lin('f0dca8'), lin('8a5430'), lin('e8b45c'), lin('a8c070'))[i], (RED, TEAL, RED, GOLD, TEAL)[i], i)
    for i, (x, q, c) in enumerate(((-.22, 0, RED), (.1, 0, PINK), (-.06, 1, RED))): tin(m, (x, 1.42 + q * .13, zs - .17), .15, .13, c, i)
    for i, x in enumerate((-.8, -.36, .08, .52, .96)): giftbox(m, x, 1.86, zs - .04, .34, .2, .26, (lin('e8b93c'), RED, lin('e8b93c'), RED, PLUM)[i], (RED, GOLD, RED, GOLD, GOLD)[i]); quad(m, x - .014, x + .014, 1.86, 2.06, zs - .034, CREAM)
    for i in range(3): mould(m, 1.74, 1.98 - i * .42 - .02, .175, i)
    # the big mooncake over the lintel, on two boxes tied with ribbon, carries the shop's own character for cake
    x, y, z = -1.56, 2.68, .46; bracket(m, x, y, .3, .78); Y = lin('eec04a')
    for w, y0, y1, d in ((.27, y, y + .2, .25),): m.box((x - w, y0, z - d), (x + w, y1 - .05, z + d), Y, 'xXZ', mul(Y, .7)); m.box((x - w - .015, y1 - .05, z - d - .015), (x + w + .015, y1, z + d + .015), BRICK, 'xXYZ', mul(BRICK, .7)); m.box((x - .03, y0, z), (x + .03, y1 + .004, z + d + .02), RED, 'xXYZ')
    cy = y + .41; R = .22; n = 18; rr = [R * (1.0 if k % 3 else .92) for k in range(n)]; pt = lambda k, f, zz: (x + rr[k % n] * f * math.cos(2 * math.pi * k / n), cy + rr[k % n] * f * math.sin(2 * math.pi * k / n), zz)
    for k in range(n):
        e = 2 * math.pi * (k + .5) / n; o = (math.cos(e), math.sin(e), 0); m.poly([pt(k, 1, z - .02), pt(k + 1, 1, z - .02), pt(k + 1, 1, z + .1), pt(k, 1, z + .1)], [BAKED, BAKED, CRUST, CRUST], o); m.poly([pt(k, 1, z + .1), pt(k + 1, 1, z + .1), pt(k + 1, .84, z + .125), pt(k, .84, z + .125)], [mul(CRUST, .85)] * 2 + [mul(CRUST, 1.1)] * 2, (o[0], o[1], 1.5))
    m.poly([pt(k, .84, z + .125) for k in range(n)], CRUST, (0, 0, 1)); m.poly([pt(k, 1, z - .02) for k in range(n)], BAKED, (0, 0, -1)); tag(s, src, x, cy, z + .13, .115, (.51, .70), (.16, .84))
    stool(m, -.68, 1.0, RED)
    skip = lambda lo, hi: lo[0] > 0 and hi[1] < .3 or (lo[0] < 0 and hi[1] > .4)
    for p in (m, s, foot): shift(p, yo, zf)
    for i, (px, pz, pr, ph) in enumerate(pots(src, skip)): bush(m, (px, pz), yo, ph, pr * 1.55, pr * 2.6, i + 4, (PINK, WHITE, ROSE) if i else (WHITE, GOLD), 25 if pr > .2 else 17)
    kept = pots(src, skip); potkeep = lambda lo, hi, uv: any(abs((lo[0] + hi[0]) / 2 - k[0]) < .01 and abs(hi[1] - lo[1] - k[3]) < .01 for k in kept)
    save(src, dst, 'body_1', {'body_2': lambda *a: not keep(*a), 'body_4': lambda *a: True, 'clutter_1': lambda *a: not potkeep(*a)}, {'body_1': join(wall, m), 'body_2': foot, 'body_4': back, 'sign_1': s})

# ---------------------------------------------------------------- bubble tea
MILK, MATCHA, TARO, FRUIT, BROWN, BERRY = lin('c99a6a'), lin('9dba6a'), lin('b79acb'), lin('f0a030'), lin('6e3a1c'), lin('ea8a9c')
def cup(m, c, r, h, col, top, straw, k, n=8, pearls=5, big=False, lean=None):
    """see-through cup: dark pearls at the bottom, tea getting paler upwards, foam, sealed lid, fat straw"""
    x, y, z = c; R = lambda t: r * (.72 + .28 * t); 
    for a, b, c0, c1 in ((0, .3, mul(col, .42), mul(col, .5)), (.3, .84, mul(col, .8), mul(col, 1.15)), (.84, 1 if not big else .94, top, WHITE)) + (((.94, 1, mul(WHITE, .85), WHITE),) if big else ()): q = r * 1.08 if a > .8 and (not big or a > .9) else 0; tube(m, [(x, y + h * a, z), (x, y + h * b, z)], [q or R(a), q or R(b)], [c0, c1], n, turn=k)
    disc(m, (x, y + h, z), r * 1.08, n, WHITE if big else mul(top, 1.05), t=k)
    for i in range(pearls):                                   # pearls against the wall of the cup, only where the street sees them
        a = math.pi * (.16 + .68 * (i + .5) / pearls); t = .1 + .15 * (i % 2); u = np.array((math.cos(a), 0, math.sin(a))); p = np.array((x, y + h * t, z)) + u * R(t) * (.95 if not big else .9); q = r * (.2 if not big else .17)
        if big: tube(m, [p, p + u * q * .75, p + u * q * 1.2], [q, q * .8, 0], [PEARL, mul(PEARL, 1.6), mul(PEARL, 6)], 5)
        else: m.poly(ring(p + u * r * .07, q, 5, ((-u[2], 0, u[0]), (0, 1, 0)), i), PEARL, u)
    b = np.array((x + r * .2, y + h * .98, z + r * (.15 if not lean else .55))); e = b + np.array(lean) if lean else b + np.array((.22 * r * (1 if k % 2 else -1), h * .5, 0) if not big else (.05, h * .7, .2)); tube(m, [b, e], [r * .13] * 2, [mul(straw, .7), straw], 4 if not big else 6, (False, True))
def urn(m, c, r, h, lab):
    """steel tea urn with tap, black lid and a coloured label"""
    x, y, z = c; tube(m, [(x, y, z), (x, y + h * .82, z), (x, y + h * .86, z)], [r, r, r * 1.07], [mul(STEEL, .55), mul(STEEL, 1.1), mul(STEEL, 1.3)], 8); tube(m, [(x, y + h * .86, z), (x, y + h, z)], [r * 1.05, r * .55], [BLACK, mul(BLACK, 2.2)], 8, (False, True))
    quad(m, x - r * .42, x + r * .42, y + h * .4, y + h * .72, z + r + .004, lab); quad(m, x - r * .2, x + r * .2, y + h * .5, y + h * .62, z + r + .008, CREAM); m.box((x - .02, y + h * .14, z + r * .8), (x + .02, y + h * .24, z + r + .07), BLACK, 'xXYZ')
def bottle(m, c, col, cap, h=.28): x, y, z = c; tube(m, [(x, y, z), (x, y + h * .62, z), (x, y + h * .78, z), (x, y + h, z)], [.05, .05, .018, .018], [mul(col, .55), col, cap, cap], 5, (False, True), .3); quad(m, x - .03, x + .03, y + h * .2, y + h * .5, z + .051, CREAM)
def caddy(m, c, col, k): x, y, z = c; tube(m, [(x, y, z), (x, y + .2, z)], [.085] * 2, [mul(col, .55), col], 7, turn=k); tube(m, [(x, y + .2, z), (x, y + .26, z)], [.09] * 2, [mul(col, .6), mul(col, 1.1)], 7, (False, True), k); m.poly([(x + a, y + b, z + .09) for a, b in ((-.04, .1), (0, .05), (.04, .1), (0, .15))], GOLD, (0, 0, 1))
def stack(m, c, n, col): x, y, z = c; [tube(m, [(x, y + i * .055, z), (x, y + i * .055 + .11, z)], [.064, .05], [(WHITE, col)[i == 0], mul(WHITE, .7)], 6, (False, i == n - 1)) for i in range(n)]
def smallcup(m, x, y, z, w, col): m.poly([(x - w * .36, y, z), (x + w * .36, y, z), (x + w * .5, y + w * 1.2, z), (x - w * .5, y + w * 1.2, z)], [mul(col, .5)] * 2 + [col] * 2, (0, 0, 1)); m.poly([(x + w * .05, y + w * 1.2, z), (x + w * .18, y + w * 1.2, z), (x + w * .34, y + w * 1.75, z), (x + w * .21, y + w * 1.75, z)], RED, (0, 0, 1))

def tea_shop(src, dst, two):
    m, s, foot = Part(), Part(), Part(); f = -1 if two else 1; hx = 1.58; wall, back, yo, zf = room(m, src, hx, 2.42, None if two else (.55, foot)); zb = -.62; zs = zb + .42; t = 1.0
    shelf(m, .95, hx, zb); shelf(m, 1.6, hx, zb, .34)
    # the bar: boards under the old wooden top, brown band, and a cup in a yellow moon
    a, b, zc = -1.1, 1.1, .7; n = 8
    for i in range(n): x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; c = mul(CREAM, (.98, .85)[i % 2]); quad(m, x0, x1, .08, .95, zc, [mul(c, .7)] * 2 + [c] * 2)
    for q, X in ((-1, a), (1, b)): m.poly([(X, 0, .2), (X, 0, zc), (X, .95, zc), (X, .95, .2)], [mul(CREAM, .55)] * 2 + [mul(CREAM, .85)] * 2, (q, 0, 0))
    m.box((a, 0, .5), (b, .08, zc + .012), DARK, 'YZ'); m.box((a - .005, .74, .6), (b + .005, .84, zc + .014), mul(OAK, .8), 'xXYyZ')
    m.poly(ring((0, .5, zc + .02), .25, 14), YELLOW, (0, 0, 1)); m.poly(ring((0, .5, zc + .012), .275, 14), mul(OAK, .7), (0, 0, 1)); X, Y, Z, w = 0, .34, zc + .024, .2
    m.poly([(X - w * .36, Y, Z), (X + w * .36, Y, Z), (X + w * .5, Y + .24, Z), (X - w * .5, Y + .24, Z)], [mul(MILK, .7)] * 2 + [mul(MILK, 1.2)] * 2, (0, 0, 1)); quad(m, X - w * .58, X + w * .58, Y + .235, Y + .262, Z + .002, WHITE); m.poly([(X + .01, Y + .26, Z), (X + .035, Y + .26, Z), (X + .075, Y + .365, Z), (X + .05, Y + .365, Z)], RED, (0, 0, 1))
    for i in range(5): m.poly(ring((X - .046 + .046 * (i % 3) + .023 * (i // 3), Y + .03 + .042 * (i // 3), Z + .003), .021, 5, t=i), PEARL, (0, 0, 1))
    # drinks waiting on the bar, straws in a jar, a bowl of lemons
    K = [(MILK, CREAM, RED), (MATCHA, WHITE, BLACK), (TARO, WHITE, RED), (BROWN, lin('e8cda0'), BLACK), (FRUIT, lin('ffd070'), RED), (BERRY, WHITE, BLACK), (MILK, CREAM, YELLOW)]
    for i in range(7): c, p, st = K[(i + 3 * two) % 7]; cup(m, (f * (-.98 + .215 * i), t, .5 - .07 * (i % 2)), .067, .2, c, p, st, i, 7, 0 if c == FRUIT else 4)
    jar(m, (f * .66, t, .42), [(.05, 0), (.055, .13)], [mul(TEAL, .6), TEAL], 6, DARK)
    for i in range(5): e = i * 1.3; tube(m, [(f * .66 + .02 * math.cos(e), t + .1, .42 + .02 * math.sin(e)), (f * .66 + .05 * math.cos(e), t + .27, .42 + .05 * math.sin(e))], [.009] * 2, [(RED, YELLOW, SKY, GREEN, PINK)[i]] * 2, 3)
    x, z = f * .92, .47; tube(m, [(x, t, z), (x, t + .075, z)], [.07, .13], [mul(WOOD, .5), OAK], 8); disc(m, (x, t + .06, z), .12, 8, mul(WOOD, .5))
    for i in range(4): e = i * 2.1; ball(m, (x + .058 * math.cos(e) * (i < 3), t + .085 + .055 * (i == 3), z + .058 * math.sin(e) * (i < 3)), .046, (lin('f6d838'), lin('f6d838'), lin('8cc040'), lin('f09030'))[i], i)
    # behind: tea urns, the sealing machine, pot of pearls
    for i, x in enumerate((-.93, -.56, -.19)): urn(m, (f * x, .95, zb + .2), .15, .53, (GREEN, BRICK, GOLD)[i])
    x = f * .3; m.box((x - .15, .95, zb + .06), (x + .15, 1.4, zb + .24), RED, 'xXYZ', mul(RED, .5)); m.box((x - .15, 1.27, zb + .24), (x + .15, 1.42, zs), mul(RED, 1.1), 'xXYyZ', mul(RED, .6)); m.box((x - .13, .95, zb + .24), (x + .13, .99, zs), STEEL, 'xXYZ'); quad(m, x - .09, x + .09, 1.31, 1.38, zs + .003, BLACK); quad(m, x - .07, x - .02, 1.33, 1.36, zs + .005, lin('70e080')); cup(m, (x, .99, zs - .09), .06, .18, MILK, CREAM, RED, 1, 6, 0)
    x = f * .74; jar(m, (x, .95, zs - .17), [(.14, 0), (.15, .2), (.165, .22)], [mul(STEEL, .5), STEEL, mul(STEEL, 1.3)], 9, PEARL)
    for i in range(6): e = i * 2.4; q = .1 * math.sqrt(i / 6); m.poly(ring((x + q * math.cos(e), 1.165, zs - .17 + q * math.sin(e)), .03, 5, FLAT, i), mul(PEARL, 3.5), (0, 1, 0))
    tube(m, [(x + f * .05, 1.15, zs - .15), (x + f * .16, 1.36, zs - .08)], [.012] * 2, [STEEL] * 2, 4)
    # shelf: syrup, tea caddies, paper cups upside down
    for i, x in enumerate((-1.36, -1.22, -1.08, .0, .14)): bottle(m, (f * x, 1.6, zb + .2), (BROWN, FRUIT, BERRY, MATCHA, lin('d8b040'))[i], (WHITE, RED, WHITE, RED, BLACK)[i])
    for i, x in enumerate((-.86, -.65, -.44, -.23)): caddy(m, (f * x, 1.6, zb + .2), (GREEN, RED, TEAL, BRICK)[i], i)
    for i, x in enumerate((.36, .53, .7)): stack(m, (f * x, 1.6, zb + .2), (4, 2, 3)[i], (YELLOW, RED, YELLOW)[i])
    # lit menu under the ceiling: three panels with a drink and its lines
    z = zb + .1; m.box((-1.32, 1.98, zb), (1.32, 2.37, z), DARK, 'xXyZ')
    for p in range(4):
        x0 = -1.29 + p * .65; quad(m, x0, x0 + .63, 2.01, 2.34, z + .003, (lin('fff3d0'), YELLOW)[p % 2]); smallcup(m, x0 + .12, 2.06, z + .006, .13, (MILK, MATCHA, BERRY, TARO)[p])
        for i in range(4): y = 2.275 - i * .068; quad(m, x0 + .25, x0 + .43 + .03 * ((i + p) % 2), y, y + .03, z + .006, BLACK); quad(m, x0 + .51, x0 + .58, y, y + .03, z + .006, RED)
    # chalk menu on the post
    x = f * 1.745; m.box((x - .2, 1.18, .145), (x + .2, 1.9, .18), OAK, 'xXyYZ', mul(OAK, .6)); quad(m, x - .17, x + .17, 1.215, 1.865, .183, lin('26332e')); quad(m, x - .13, x + .13, 1.78, 1.825, .186, YELLOW)
    for i in range(5): y = 1.71 - i * .062; quad(m, x - .14, x + .02 + .03 * (i % 2), y, y + .024, .186, CREAM); quad(m, x + .08, x + .14, y, y + .024, .186, lin('f0a0a0'))
    smallcup(m, x, 1.24, .186, .1, MILK)
    # the big cup over the lintel now stands on a shelf instead of floating
    x = f * 1.45; bracket(m, x, 2.68, .27, .86); H = .47 if two else .52; cup(m, (x, 2.68, .58), .225, H, MILK, CREAM, RED, 0, 12, 7, True, (.04, .3, .26) if two else None)   # on the two-storey shop the straw leans out past the canopy
    for i in range(4): a = math.pi * (.2 + .2 * i); u = np.array((math.cos(a), 0, math.sin(a))); p = np.array((x, 2.68 + H * (.4 + .03 * (i % 2)), .58)) + u * .172; tube(m, [p, p + u * .03, p + u * .045], [.037, .03, 0], [PEARL, mul(PEARL, 1.6), mul(PEARL, 6)], 5)
    # meter box on the other post gets a dial
    x = -f * 1.7; m.poly(ring((x, 1.74 if not two else 1.72, .153), .075, 8), CREAM, (0, 0, 1)); m.poly([(x - .008, 1.72, .156), (x + .008, 1.72, .156), (x + .04, 1.775, .156)], RED, (0, 0, 1))
    if two:                                                   # washing over the first floor: two shirts and a towel
        z = .398; y = 5.49; W = lambda P, c, k=1: [m.poly([(px, py, z) for px, py in P], [mul(c, k * (1 if py > y - .2 else .82)) for px, py in P], (0, 0, q)) for q in (1, -1)]
        def shirt(x, w, h, c):
            W([(x - w, y - h), (x + w, y - h - .02), (x + w * .92, y), (x - w * .92, y)], c); quad(m, x - w * .3, x + w * .3, y - .06, y - .002, z + .004, mul(c, .45))
            for q in (-1, 1): W([(x + q * w * .92, y), (x + q * w * .93, y - .17), (x + q * w * 1.5, y - .27), (x + q * w * 1.85, y - .17), (x + q * w * 1.2, y - .01)], c, .88)
        shirt(-1.46, .14, .46, RED); shirt(-.86, .14, .5, WHITE)
        for i in range(4): quad(m, .62 + i * .1, .72 + i * .1, y - .42, y, z, (SKY, WHITE)[i % 2])
        m.poly([(.62, y - .42, z - .01), (1.02, y - .42, z - .01), (1.02, y, z - .01), (.62, y, z - .01)], mul(SKY, .7), (0, 0, -1))
    skip = lambda lo, hi: two and lo[0] > 0 and hi[1] < .27
    for p in (m, s, foot): shift(p, yo, zf)
    kept = pots(src, skip); S = [(YELLOW, WHITE), (GOLD, WHITE, PINK)]
    for i, (px, pz, pr, ph) in enumerate(kept): bush(m, (px, pz), yo, ph, pr * 1.6, pr * 2.7, i + 11 + 5 * two, S[i % 2] if not two else (PINK, GOLD, WHITE), 32 if pr > .16 else 24)
    potkeep = lambda lo, hi, uv: any(abs((lo[0] + hi[0]) / 2 - k[0]) < .01 and abs(hi[1] - lo[1] - k[3]) < .01 for k in kept)
    stay = lambda lo, hi, uv: keep(lo, hi, uv) or (lo[1] > 1.45 and hi[1] < 1.95 and .27 < hi[0] - lo[0] < .29) or (lo[0] < -1.4 and hi[2] < zf + .75 and hi[1] - lo[1] > 1 and not two) or (hi[1] < .3 and lo[1] < .01 and not two and hi[0] < -1.4) or (two and lo[1] > 4 and not (lo[2] > 1.99 and hi[0] - lo[0] < 1))
    paint = 'body_3' if two else 'body_1'; add = {'body_1': wall, 'body_3': m} if two else {'body_1': join(wall, m), 'body_2': foot}
    save(src, dst, paint, {'body_3' if two else 'body_2': lambda *a: not stay(*a), 'body_4': lambda *a: True, 'clutter_1': lambda *a: not potkeep(*a)}, {**add, 'body_4': back, 'sign_1': s})

def main():
    src, dst = sys.argv[1], (sys.argv[2:] or [DIR])[0]; os.makedirs(dst, exist_ok=True); P = lambda n: (os.path.join(src, n + '.glb'), os.path.join(dst, n + '.glb'))
    sweet_shop(*P('shop_sweet')); tea_shop(*P('shop_tea'), 0); tea_shop(*P('shop_tea_2f'), 1)

if __name__ == '__main__': main()
