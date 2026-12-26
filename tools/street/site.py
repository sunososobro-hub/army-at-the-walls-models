"""A half-built steel high-rise: styles/taiwan/lowpoly/construction/. All shapes are written here, nothing is imported.
  python3 tools/street/site.py        needs numpy; writes the files and their lines in index.json
Same rules as build.py: one mesh, one primitive, vertex colours, no texture, ground at y = 0, front +z. No signs, no writing.
The floors are 18 x 12 m and 3.2 m high and stack: the game puts floor i at y = 3.2 i, with site_top on the last one. The fence is 23 x 17 m around them."""
import json, os
from build import Mesh, OUT, CONCRETE, DARK, WHITE, YELLOW

H = 3.2
XS, ZS = (-8.75, -3, 3, 8.75), (-5.75, 0, 5.75)
IRON, IRON_LIGHT = '#7d4536', '#94574a'                 # steel with its red-brown primer
NET, NET_DARK, NET_LIGHT = '#3d8a5c', '#2b6644', '#55a372'

def steel(m, braces=True):
    """columns, the beams on top of this storey and crosses in the end bays"""
    for x in XS:
        for z in ZS: m.box(x - .22, 0, z - .22, x + .22, H, z + .22, IRON)
    for z in ZS: m.box(XS[0], H - .42, z - .12, XS[-1], H - .02, z + .12, IRON_LIGHT)
    for x in XS: m.box(x - .12, H - .4, ZS[0], x + .12, H - .04, ZS[-1], IRON_LIGHT)
    if not braces: return
    for z in (ZS[0], ZS[-1]):
        for a, b in ((XS[0], XS[1]), (XS[2], XS[3])):
            m.beam((a, 0, z), (b, H - .4, z), .16, IRON); m.beam((b, 0, z), (a, H - .4, z), .16, IRON)
    for x in (XS[0], XS[-1]):
        m.beam((x, 0, ZS[0]), (x, H - .4, ZS[1]), .16, IRON); m.beam((x, H - .4, ZS[1]), (x, 0, ZS[2]), .16, IRON)

def slab(m): m.box(-9, H - .02, -6, 9, H + .16, 6, CONCRETE)

def site_floor_net():                   # poured floor behind the green dust net
    m = Mesh(); steel(m, False); slab(m)
    for length, at, flip in ((18.4, 6.3, False), (12.4, 9.3, True)):
        for side in (-1, 1):
            p = lambda u, y, out=0: (side * (at + out), y, u) if flip else (u, y, side * (at + out))
            def panel(u0, u1, y0, y1, col, out=0):
                q = [p(u0, y0, out), p(u1, y0, out), p(u1, y1, out), p(u0, y1, out)]
                if (side > 0) == flip: q = q[::-1]
                m.quad(*q, col); m.quad(*q[::-1], col)
            n = round(length / 1.8); w = length / n
            for i in range(n):
                u = -length / 2 + i * w
                panel(u, u + w, 0, H, NET if i % 3 else NET_LIGHT)
                panel(u - .05, u + .05, 0, H, NET_DARK, .03)
            for y in (0, H / 2): panel(-length / 2, length / 2, y, y + .08, NET_DARK, .05)
    return m

def site_floor_slab():                  # poured floor, open, with a yellow guard rail
    m = Mesh(); steel(m); slab(m); y = H + .16
    corners = [(-8.9, -5.9), (8.9, -5.9), (8.9, 5.9), (-8.9, 5.9)]
    for (x0, z0), (x1, z1) in zip(corners, corners[1:] + corners[:1]):
        for k in range(6): x, z = x0 + (x1 - x0) * k / 6, z0 + (z1 - z0) * k / 6; m.box(x - .04, y, z - .04, x + .04, y + 1.05, z + .04, YELLOW)
        for h in (.6, 1.05): m.beam((x0, y + h, z0), (x1, y + h, z1), .06, YELLOW)
    return m

def site_floor_frame():                 # bare steel
    m = Mesh(); steel(m); return m

def site_top():                         # where the next storey is being put up
    m = Mesh()
    for i, x in enumerate(XS):
        for j, z in enumerate(ZS):
            h = (2.4, 1.6, 0, 2.4)[(i * 3 + j) % 4]
            if h: m.box(x - .22, 0, z - .22, x + .22, h, z + .22, IRON)
    m.box(XS[0], 2.0, ZS[0] - .12, XS[1], 2.4, ZS[0] + .12, IRON_LIGHT)
    for k in range(4): m.box(-1.5, .02 + k * .04, -3.6 + k * .45, 4.5, .28 + k * .04, -3.36 + k * .45, IRON_LIGHT)   # beams waiting to go up
    return m

def site_fence():                       # hoarding around the site, the gate on the front left open
    m = Mesh(); X, Z = 11.5, 8.5
    def run(x0, z0, x1, z1):
        length = ((x1 - x0) ** 2 + (z1 - z0) ** 2) ** .5; n = round(length / 2.3)
        for i in range(n):
            a = (x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n); b = (x0 + (x1 - x0) * (i + 1) / n, z0 + (z1 - z0) * (i + 1) / n)
            m.beam((a[0], -2, a[1]), (a[0], 2.5, a[1]), .12, DARK)
            for y0, y1, col in ((-2, .45, '#8d9093'), (.45, 2.05, WHITE if i % 4 else '#d9d7cf'), (2.05, 2.4, '#3d8a5c')):
                m.beam((a[0], (y0 + y1) / 2, a[1]), (b[0], (y0 + y1) / 2, b[1]), .07, col, y1 - y0)
    run(-X, -Z, X, -Z); run(X, -Z, X, Z); run(-X, Z, -X, -Z); run(X, Z, 3, Z); run(-3, Z, -X, Z)
    return m

if __name__ == '__main__':
    PARTS = [(site_floor_net, '鋼骨樓層（防塵網）'), (site_floor_slab, '鋼骨樓層（灌好樓板）'), (site_floor_frame, '鋼骨樓層（只有鋼架）'), (site_top, '鋼骨樓頂'), (site_fence, '工地圍籬')]
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); items = {}
    for f, zh in PARTS: items[f.__name__] = {'zh': zh, **f().save('construction', f.__name__)}; print(f.__name__, items[f.__name__]['tris'], items[f.__name__]['size'])
    ix['categories']['construction'] = {'zh': '蓋房子', 'items': items}; open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
