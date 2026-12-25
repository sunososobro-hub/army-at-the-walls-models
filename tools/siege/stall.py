#!/usr/bin/env python3
"""Grilled-sausage stall and pavilion (main + mid) of taiwan/lowpoly.  python3 tools/siege/stall.py <folder with the first versions> [output folder]
Low-poly on purpose, no new textures. The vendor, the sign picture and the stripe picture are taken over from the first version; everything around them is drawn here.
Many-coloured small things go into one extra node, m13_vcolor, which uses the vendor's own vertex-colour material, so a game that shows her shows them.
The pavilion keeps its old roof skin: tile rows and eave discs are added on top, and the hip ridges are made new. Its mid file gets a new roof, because the old one had holes."""
import json, math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses import Part, load, DIR

CT = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def raw(j, B, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = np.dtype(CT[a['componentType']]); n = NC[a['type']]
    return np.ndarray((a['count'], n), t, B, v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride', t.itemsize * n), t.itemsize)).copy()

def save(src, dst, parts, add=(), extra=None, keep=None):
    """parts: {node: Part} replace a node's shape, or add to it when the node is in `add` (keep: {node: test on a triangle's centre}, old triangles that fail go); extra: (new node, node whose material and colour format it takes, Part)"""
    j, B = load(src); out, views, acc, tris = b'', [], [], 0; lo, hi = [], []
    def put(A, ct, ty, tgt, **k):
        nonlocal out; d = A.tobytes(); views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(d), **({'target': tgt} if tgt else {})}); out += d + b'\0' * (-len(d) % 4)
        if ct: acc.append({'type': ty, 'componentType': ct, 'count': len(A), 'bufferView': len(views) - 1, **k})
        return len(acc) - 1 if ct else len(views) - 1
    if extra:
        name, like, q = extra; p = j['meshes'][next(n for n in j['nodes'] if n['name'] == like)['mesh']]['primitives'][0]
        j['meshes'].append({'primitives': [dict(p, attributes=dict(p['attributes']))]}); j['nodes'].append({'name': name, 'mesh': len(j['meshes']) - 1}); parts = {**parts, name: q}
        next(n for n in j['nodes'] if 'children' in n)['children'].append(len(j['nodes']) - 1)
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        q = parts.get(nd['name'])
        for p in j['meshes'][nd['mesh']]['primitives']:
            at = p['attributes']; old = {k: (raw(j, B, i), j['accessors'][i]) for k, i in at.items()}; I = raw(j, B, p['indices']).ravel()
            if q and keep and nd['name'] in keep:
                F = I.reshape(-1, 3); F = F[[keep[nd['name']](c) for c in old['POSITION'][0][F].mean(1)]]; u, I = np.unique(F, return_inverse=True); I = I.ravel(); old = {k: (A[u], a) for k, (A, a) in old.items()}
            if q:
                n0 = len(old['POSITION'][0])
                V = np.array(q.V, float); new = {'POSITION': V[:, :3], 'NORMAL': V[:, 3:6], 'TEXCOORD_0': V[:, 6:8], 'COLOR_0': np.hstack([V[:, 6:9], np.ones((len(V), 1))])}; J = np.array(q.I)
                for k, (A, a) in old.items():
                    W = np.round(np.clip(new[k], 0, 1) * 65535) if a['componentType'] == 5123 else new[k]; W = W.astype(CT[a['componentType']]); old[k] = (np.vstack([A, W]) if nd['name'] in add else W, a)
                I = np.concatenate([I, J + n0]) if nd['name'] in add else J
            for k, (A, a) in old.items(): at[k] = put(A, a['componentType'], a['type'], 34962, **({'normalized': True} if a.get('normalized') else {}), **({'min': A.min(0).tolist(), 'max': A.max(0).tolist()} if k == 'POSITION' else {}))
            P = old['POSITION'][0]; lo.append(P.min(0)); hi.append(P.max(0)); assert I.max() < 65536
            p['indices'] = put(I.astype(np.uint16).reshape(-1, 1), 5123, 'SCALAR', 34963); tris += len(I) // 3
    for im in j.get('images', []):
        v = j['bufferViews'][im['bufferView']]; im['bufferView'] = put(np.frombuffer(B, np.uint8, v['byteLength'], v.get('byteOffset', 0)), None, None, None)
    j['accessors'], j['bufferViews'], j['buffers'] = acc, views, [{'byteLength': len(out)}]
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    with open(dst, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(out)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(out), b'BIN\0') + out)
    print(os.path.basename(dst), tris, 'triangles', os.path.getsize(dst), 'bytes, box', np.min(lo, 0).round(3), np.max(hi, 0).round(3))

mul = lambda c, k: tuple(min(1, v * k) for v in c)
def lin(h): return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 3294 for v in bytes.fromhex(h))

def tube(m, pts, rads, cols, n=6, ends=(False, False), turn=0):
    """round shape along a line of points with one radius and colour per point; radius 0 closes to a tip"""
    P = [np.array(p, float) for p in pts]; d = P[-1] - P[0]; d /= np.linalg.norm(d); u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (0, 1, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); L = [float((p - P[0]) @ d) for p in P]
    D = [u * math.cos(a) + w * math.sin(a) for a in (turn + 2 * math.pi * k / n for k in range(n))]
    for i in range(len(P) - 1):
        r, s, h = rads[i], rads[i + 1], L[i + 1] - L[i]
        def end(e):
            a = d * (r - s) + e * h; a /= np.linalg.norm(a)
            if i + 2 < len(P): b = d * (rads[i + 1] - rads[i + 2]) + e * (L[i + 2] - L[i + 1]); b /= np.linalg.norm(b); return a + b if a @ b > .35 else a
            return a
        def start(e):
            a = d * (r - s) + e * h; a /= np.linalg.norm(a)
            if i: b = d * (rads[i - 1] - r) + e * (L[i] - L[i - 1]); b /= np.linalg.norm(b); return a + b if a @ b > .35 else a
            return a
        for k in range(n):
            a, b = D[k], D[(k + 1) % n]; q = [(P[i] + a * r, start(a), cols[i]), (P[i] + b * r, start(b), cols[i]), (P[i + 1] + b * s, end(b), cols[i + 1]), (P[i + 1] + a * s, end(a), cols[i + 1])]
            if r < 1e-6: q = [q[0], q[2], q[3]]
            elif s < 1e-6: q = q[:3]
            m.poly([v[0] for v in q], [v[2] for v in q], a + b + d * ((r - s) / max(abs(h), 1e-6)) if abs(h) > 1e-6 else d * (r - s), [v[1] for v in q])
    for e, i, o in ((ends[0], 0, -d), (ends[1], -1, d)):
        if e: m.poly([P[i] + a * rads[i] for a in D], cols[i], o)

def sausage(m, a, b, r, dark, light, n=5):
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a) * r * .8; tube(m, [a, a + d, b - d, b], [0, r, r, 0], [dark, light, light, dark], n, turn=.3)

STEEL, RED, YEL, CREAM, BLACK, WOOD = lin('b0b4b8'), lin('c8281e'), lin('f2b13c'), lin('f2e8d2'), lin('2a2725'), lin('c89a58')
X0, X1, Z0, Z1 = -1.247, .93, -.725, .088                     # the cart
def roof(x, z): return 1.9378 + (x + 1.547) * .036 + (z - .688) * .0287      # the awning hangs a little crooked, as before

def stall():
    steel, cream, card, pole, cloth, sign, blue, red, foam, m = (Part() for _ in range(10))
    # cart: worktop, corner posts and rails in steel; panels, wheels and everything small in vertex colour
    steel.box((X0, .75, Z0), (X1, .8, Z1)); POSTS = (X0 + .02, -.62, .255, X1 - .07)
    for x in POSTS: steel.box((x, .17, .03), (x + .05, .75, .07), faces='xXZ')
    for x in (POSTS[0], POSTS[3]): steel.box((x, .17, Z0 + .03), (x + .05, .75, Z0 + .07), faces='xXz')
    steel.box((X0 + .02, .15, .03), (X1 - .02, .2, .075), faces='xXyYZ')
    top, mid, low = mul(STEEL, .32), mul(STEEL, .8), mul(STEEL, .5)
    def panel(a, b, out, c0=top, c1=mid, c2=low):             # darker under the worktop and near the ground
        a, b = np.array(a, float), np.array(b, float); at = lambda p, y: (p[0], y, p[1])
        m.poly([at(a, .64), at(b, .64), at(b, .75), at(a, .75)], [c1, c1, c0, c0], out); m.poly([at(a, .17), at(b, .17), at(b, .64), at(a, .64)], [c2, c2, c1, c1], out)
    zf = .045; panel((X0 + .03, zf), (-.6, zf), (0, 0, 1)); panel((-.6, zf), (.28, zf), (0, 0, 1), mul(RED, .4), RED, mul(RED, .6)); panel((.28, zf), (X1 - .03, zf), (0, 0, 1))
    panel((X0 + .03, Z0 + .04), (X0 + .03, zf), (-1, 0, 0)); panel((X1 - .03, Z0 + .04), (X1 - .03, zf), (1, 0, 0)); panel((X0 + .03, Z0 + .04), (X1 - .03, Z0 + .04), (0, 0, -1), mul(STEEL, .15), mul(STEEL, .4), mul(STEEL, .3))
    for a, b in ((-1.15, -.66), (.345, .82)):                 # doors with a handle
        m.box((a, .69, zf), (b, .702, zf + .008), mul(STEEL, 1.35), 'YZ')
        x = b - .09 if a < 0 else a + .05; m.box((x, .4, zf), (x + .025, .54, zf + .03), mul(STEEL, 1.6), 'xXYZ', mul(STEEL, .9))
    c = np.array((-.17, .455)); disc = [(c[0] + .2 * math.cos(a), c[1] + .2 * math.sin(a), zf + .006) for a in np.arange(10) * math.pi / 5]; m.poly(disc, [YEL if p[1] > c[1] else mul(YEL, .8) for p in disc], (0, 0, 1))
    tube(m, [(-.32, .33, zf + .02), (-.02, .6, zf + .02)], [.009] * 2, [mul(WOOD, .8)] * 2, 3); sausage(m, (-.27, .375, zf + .012), (-.07, .555, zf + .012), .058, mul(RED, .5), mul(RED, .85), 6)   # the painted trade mark: a sausage on a stick
    for x in (X0 + .16, X1 - .16):
        for z in (Z0 + .13, Z1 - .1): tube(m, [(x - .03, .075, z), (x + .03, .075, z)], [.075] * 2, [BLACK] * 2, 6, (True, True)); m.box((x - .012, .07, z - .02), (x + .012, .17, z + .02), mul(STEEL, .5), 'xX')
    # charcoal grill with the row of sausages
    gx0, gx1, gz0, gz1, gy = .22, .885, -.56, -.17, .93
    m.box((gx0, .8, gz0), (gx1, gy, gz1), mul(BLACK, 1.5), 'xXzZ', mul(BLACK, .7)); R = .022
    for a, b in (((gx0, gz0), (gx1, gz0 + R)), ((gx0, gz1 - R), (gx1, gz1)), ((gx0, gz0 + R), (gx0 + R, gz1 - R)), ((gx1 - R, gz0 + R), (gx1, gz1 - R))): m.poly([(a[0], gy, a[1]), (b[0], gy, a[1]), (b[0], gy, b[1]), (a[0], gy, b[1])], mul(STEEL, .55), (0, 1, 0))
    HOT = [lin('ff7a1e'), lin('3a1a12'), lin('ffb040'), lin('8a2a10'), lin('2c2422')]; nx, nz = 7, 3; G = [[(gx0 + R + (gx1 - gx0 - 2 * R) * i / nx, .885 + .03 * ((i * 7 + k * 5) % 4) / 3, gz0 + R + (gz1 - gz0 - 2 * R) * k / nz) for k in range(nz + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for k in range(nz): q = [(i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)]; m.poly([G[a][b] for a, b in q], [HOT[(a * 3 + b * 2 + a * b) % 5] for a, b in q], (0, 1, 0))
    for z in (-.5, -.365, -.23): m.box((gx0, gy, z - .005), (gx1, gy + .008, z + .005), mul(STEEL, .8), 'YZz')
    for i in range(6):
        x = gx0 + .07 + i * .105; k = (.75, 1, .85, 1.1, .7, .95, .9)[i]; dz = (0, .015, -.01, .01, 0, -.015, .005)[i]
        tube(m, [(x, .962, -.27 + dz), (x, .962, -.09 + dz)], [.006] * 2, [WOOD] * 2, 3); sausage(m, (x, .965, -.52 + dz), (x + .012, .965, -.235 + dz), .034, lin('5a1c10'), mul(lin('b8402a'), k))
    # sloping tray of raw sausages
    foam.poly([(-1.19, .84, -.06), (-.64, .84, -.06), (-.64, .94, -.62), (-1.19, .94, -.62)], out=(0, 1, 0)); foam.box((-1.19, .8, -.075), (-.64, .865, -.06), faces='xXYZz')
    for x in (-1.19, -.64): foam.poly([(x, .8, -.06), (x, .8, -.62), (x, .965, -.62), (x, .865, -.06)], out=(x + .9, 0, 0)); foam.poly([(x, .8, -.06), (x, .8, -.62), (x, .965, -.62), (x, .865, -.06)], out=(-x - .9, 0, 0))
    foam.box((-1.19, .8, -.635), (-.64, .965, -.62), faces='Yz')
    for r, (z, y) in enumerate(((-.17, .885), (-.34, .915), (-.51, .945))):
        for i in range(3): x = -1.165 + i * .172 + (r % 2) * .01; sausage(m, (x, y, z), (x + .155, y + .004, z + .012 * (i - 1)), .036, lin('7a2018'), mul(lin('d4574a'), (1, .88, 1.08)[(i + r) % 3]), 4)
    # sauces, garlic, sticks, paper bags
    for x, z, c, cap in ((-.53, -.2, lin('4a2010'), RED), (-.44, -.32, RED, CREAM), (-.54, -.44, YEL, lin('2f8a4a'))): tube(m, [(x, y, z) for y in (.8, .92, .95, 1.0)], [.036, .036, .018, .012], [mul(c, .6), c, cap, cap], 5, (False, True))
    bx, bz = -.2, -.18; tube(m, [(bx, .8, bz), (bx, .855, bz)], [.05, .085], [mul(CREAM, .55), CREAM], 7); m.poly([(bx + .078 * math.cos(a), .852, bz + .078 * math.sin(a)) for a in np.arange(7) * math.pi * 2 / 7], mul(CREAM, .5), (0, 1, 0))
    for x, z in ((-.03, -.02), (.035, -.03), (0, .035)): tube(m, [(bx + x, .845, bz + z), (bx + x, .875, bz + z), (bx + x, .915, bz + z)], [.02, .034, 0], [mul(CREAM, .7), CREAM, lin('d8c0b0')], 5)
    cx, cz = .1, -.14; tube(m, [(cx, .8, cz), (cx, .9, cz)], [.036, .042], [lin('2f6fb0'), lin('5a9ad8')], 6); m.poly([(cx + .04 * math.cos(a), .89, cz + .04 * math.sin(a)) for a in np.arange(6) * math.pi / 3], mul(BLACK, .8), (0, 1, 0))
    for i in range(5): a = i * 1.3; tube(m, [(cx + .015 * math.cos(a), .87, cz + .015 * math.sin(a)), (cx + .04 * math.cos(a), 1.0, cz + .04 * math.sin(a))], [.005] * 2, [WOOD, mul(WOOD, 1.3)], 3)
    for y, t in ((.8, .05), (.835, -.12)): cream_box(cream, (-.1, y, -.45), (.24, .035, .19), t)
    # cardboard box on the ground, flaps open
    box_open(card, m, (1.0, .0, .24), (.34, .26, .28), -.25)
    # awning: eight stripes, sagging between its ribs, a round-edged flap in every stripe
    x0, x1, z0, z1 = -1.547, 1.2295, -1.1265, .6897; ST = [x0 + (x1 - x0) * i / 8 for i in range(9)]; U = lambda i, f: (i + .2 + .6 * f) / 8
    def sag(x, z): t = (z - z0) / (z1 - z0) * 2; return roof(x, z) - .016 * math.sin(math.pi * (t % 1)) ** 2
    for i in range(8):
        for k in range(4):
            q = [(ST[i], k), (ST[i + 1], k), (ST[i + 1], k + 1), (ST[i], k + 1)]; Z = lambda k: z0 + (z1 - z0) * k / 4; nr = []
            for x, k2 in q: dz = (sag(x, min(z1, Z(k2) + .2)) - sag(x, max(z0, Z(k2) - .2))) / (min(z1, Z(k2) + .2) - max(z0, Z(k2) - .2)); nr.append((-.036, 1, -dz * 3))
            cloth.poly([(x, sag(x, Z(kk)), Z(kk)) for x, kk in q], [(U(i, 0), Z(k) % 1, 0), (U(i, 1), .5, 0), (U(i, 1), .5, 0), (U(i, 0), .5, 0)], (0, 1, 0), nr)
    def flap(a, b, i, out):                                   # one scallop, a and b are (x, z)
        a, b, o = np.array(a, float), np.array(b, float), np.array(out, float) * .018; T = (0, .25, .75, 1); D = (.075, .125, .125, .075)
        for t, s, dt, ds in zip(T, T[1:], D, D[1:]):
            p, q = a + (b - a) * t, a + (b - a) * s; cloth.poly([(p[0] + o[0], roof(*p) - dt, p[1] + o[2]), (q[0] + o[0], roof(*q) - ds, q[1] + o[2]), (q[0], roof(*q), q[1]), (p[0], roof(*p), p[1])], [(U(i, t), .1, 0), (U(i, s), .1, 0), (U(i, s), .9, 0), (U(i, t), .9, 0)], out)
    for i in range(8): flap((ST[i], z1 - .018), (ST[i + 1], z1 - .018), i, (0, 0, 1)); flap((ST[i], z0 + .018), (ST[i + 1], z0 + .018), i, (0, 0, -1))
    ZS = [z0 + .018 + (z1 - z0 - .036) * i / 5 for i in range(6)]
    for i in range(5): flap((x0 + .018, ZS[i]), (x0 + .018, ZS[i + 1]), i, (-1, 0, 0)); flap((x1 - .018, ZS[i]), (x1 - .018, ZS[i + 1]), i + 1, (1, 0, 0))
    # frame
    px, pz = (-1.397, 1.08), (-1.0225, .3905)
    for x in px:
        for z in pz: tube(pole, [(x, 0, z), (x, roof(x, z) - .03, z)], [.0225] * 2, [(1, 1, 1)] * 2, 6); m.box((x - .05, 0, z - .05), (x + .05, .035, z + .05), mul(BLACK, 1.6), 'xXYzZ')
        tube(pole, [(x, roof(x, -1.1) - .035, -1.1), (x, roof(x, .66) - .035, .66)], [.015] * 2, [(1, 1, 1)] * 2, 4)
    for z in (*pz, -.316): tube(pole, [(-1.52, roof(-1.52, z) - .045, z), (1.2, roof(1.2, z) - .045, z)], [.015] * 2, [(1, 1, 1)] * 2, 4)
    # sign: the old picture, a little smaller so it no longer pokes through the awning, now on a board that hangs from two straps
    s, cx = .92, -.03; TL, BL, TR, BR = ((cx + (x + .03) * s, 1.915 + (y - 1.974) * s, .1378) for x, y in ((-.77, 1.974), (-.786, 1.34), (.73, 1.93), (.71, 1.30)))
    sign.poly([BL, BR, TR, TL], [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], (0, 0, 1)); back = lambda p, d: (p[0], p[1], p[2] - d); W = mul(WOOD, .45)
    m.poly([back(p, .03) for p in (BL, BR, TR, TL)], W, (0, 0, -1))
    for p, q, o in ((TL, TR, (0, 1, 0)), (BL, BR, (0, -1, 0)), (TL, BL, (-1, 0, 0)), (TR, BR, (1, 0, 0))): m.poly([p, q, back(q, .03), back(p, .03)], W, o)
    for x in (-.6, .5): tube(m, [(x, 1.88, .12), (x, roof(x, .12) - .04, .12)], [.008] * 2, [BLACK] * 2, 3)
    # links of sausage and a price board on the front rail, two shaded lamps
    for x, n in ((-1.25, 3), (-1.12, 3), (-.99, 3)):
        y = roof(x, .39) - .06; m.poly([(x - .004, y - .06, .39), (x + .004, y - .06, .39), (x + .004, y, .39), (x - .004, y, .39)], CREAM, (0, 0, 1)); y -= .05
        for i in range(n): s = .016 * (-1) ** i; sausage(m, (x - s, y, .39), (x + s, y - .125, .39), .027, lin('6a1812'), lin('c8443a') if i % 2 else lin('b03428'), 4); y -= .118
    x, y, z = .9, 1.72, .4; m.box((x - .125, y - .36, z - .01), (x + .125, y, z), CREAM, 'xXyYzZ', mul(CREAM, .85)); m.poly([(x - .125, y - .08, z + .002), (x + .125, y - .08, z + .002), (x + .125, y, z + .002), (x - .125, y, z + .002)], RED, (0, 0, 1))
    for i in range(3): h = y - .135 - i * .075; m.poly([(x - .1, h - .035, z + .002), (x + .01, h - .035, z + .002), (x + .01, h, z + .002), (x - .1, h, z + .002)], mul(BLACK, 1.3), (0, 0, 1)); m.poly([(x + .045, h - .035, z + .002), (x + .1, h - .035, z + .002), (x + .1, h, z + .002), (x + .045, h, z + .002)], RED, (0, 0, 1))
    for d in (-.09, .09): tube(m, [(x + d, y, z - .005), (x + d, roof(x + d, z) - .05, z - .005)], [.005] * 2, [BLACK] * 2, 3)
    for x in (-.95, .8):
        z = -.316; y = 1.6; tube(m, [(x, y + .06, z), (x, roof(x, z) - .05, z)], [.005] * 2, [BLACK] * 2, 3); tube(m, [(x, y - .02, z), (x, y + .07, z)], [.1, .015], [lin('2f8a5a'), lin('1d5a3a')], 7); tube(m, [(x, y - .005, z), (x, y - .02, z)], [.02, .099], [lin('fff0c0')] * 2, 7); tube(m, [(x, y - .065, z), (x, y - .03, z), (x, y + .01, z)], [0, .036, .02], [lin('fff6d8')] * 3, 5)
    # foam boxes with lids, plastic stools
    foam.box((.995, 0, -.803), (1.465, .26, -.433), faces='xXzZ'); foam.box((.98, .26, -.818), (1.48, .32, -.418), faces='xXyYzZ'); foam.box((1.076, .32, -.803), (1.546, .58, -.433), faces='xXzZ'); foam.box((1.0612, .58, -.818), (1.5612, .64, -.418), faces='xXyYzZ')
    for y, x in ((.13, .995), (.45, 1.076)): m.box((x - .003, y - .025, -.806), (x + .473, y + .025, -.43), lin('4a90c8'), 'XZz')
    for p, x, z in ((blue, -1.409, 1.26), (blue, .028, .889), (red, -.3725, .757)): stool(p, x, z)
    return {'m0_c_b0b4b8': steel, 'm1_c_f2efe8': cream, 'm2_c_b07a3a': card, 'm3_c_9a9a9a': pole, 'm4_tex': cloth, 'm5_tex': sign, 'm10_c_2f6fb0': blue, 'm11_c_d8342a': red, 'm12_c_e8e8e8': foam}, m

def turned(c, t): k, s = math.cos(t), math.sin(t); return lambda x, y, z: (c[0] + x * k + z * s, c[1] + y, c[2] - x * s + z * k)
def cream_box(m, c, s, t):
    f = turned(c, t); x, h, z = s[0] / 2, s[1], s[2] / 2; o = np.array(f(0, 0, 0)); C = [(-x, -z), (x, -z), (x, z), (-x, z)]
    m.poly([f(a, h, b) for a, b in C], out=(0, 1, 0))
    for (a, b), (d, e) in zip(C, C[1:] + C[:1]): m.poly([f(a, 0, b), f(d, 0, e), f(d, h, e), f(a, h, b)], out=np.array(f((a + d) / 2, 0, (b + e) / 2)) - o)
def box_open(m, dark, c, s, t):
    f = turned(c, t); x, h, z = s[0] / 2, s[1], s[2] / 2; o = np.array(f(0, 0, 0)); C = [(-x, -z), (x, -z), (x, z), (-x, z)]; dark.poly([f(a, h - .04, b) for a, b in C], mul(lin('b07a3a'), .25), (0, 1, 0))
    for (a, b), (d, e) in zip(C, C[1:] + C[:1]):
        n = np.array(f((a + d) / 2, 0, (b + e) / 2)) - o; m.poly([f(a, 0, b), f(d, 0, e), f(d, h, e), f(a, h, b)], out=n)
        k = 1.4 if abs(a - d) > .01 else 1.3; q = [f(a, h, b), f(d, h, e), f(d * (k if a == d else .94), h + .03, e * (k if b == e else .94)), f(a * (k if a == d else .94), h + .03, b * (k if b == e else .94))]; m.poly(q, out=(0, 1, 0)); m.poly(q, out=(0, -1, 0))
def stool(m, x, z, n=8, h=.42):
    R = lambda y: .152 - (.152 - .115) * y / h; P = lambda k, y, r=None: (x + (r or R(y)) * math.sin((k + .5) * 2 * math.pi / n), y, z + (r or R(y)) * math.cos((k + .5) * 2 * math.pi / n)); W = (1, 1, 1)
    m.poly([P(k, h, .1) for k in range(n)], out=(0, 1, 0))
    for k in range(n):
        o = np.array(P(k + .5, 0)) - (x, 0, z); m.poly([P(k, h - .02), P(k + 1, h - .02), P(k + 1, h, .1), P(k, h, .1)], out=o + (0, .15, 0)); m.poly([P(k, .31), P(k + 1, .31), P(k + 1, h - .02), P(k, h - .02)], out=o)
        if k % 2: q = [P(k - .06, 0), P(k + 1.06, 0), P(k + 1.2, .31), P(k - .2, .31)]; m.poly(q, out=o); m.poly([(x + (a - x) * .97, b, z + (c - z) * .97) for a, b, c in q], out=-o)

def tiles(src, mid):
    """rows of round tiles that follow the old roof, a disc at each eave end, a hip ridge over the old jagged one, its gold band again on top.
    mid: roof skin, ridges, top block and finial are made new, because the first one was thinned until it had holes. src is always the main file: both take their height from its roof"""
    j, B = load(src); p = next(m for m in j['meshes'] if m['name'] == 'roof')['primitives'][0]; P = raw(j, B, p['attributes']['POSITION']).astype(float); T = P[raw(j, B, p['indices']).reshape(-1, 3)]
    def tris(T, x, z):
        a, b, c = T[:, 0], T[:, 1], T[:, 2]; d = (b[:, 2] - c[:, 2]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 2] - c[:, 2]); ok = abs(d) > 1e-9; d = np.where(ok, d, 1)
        u = ((b[:, 2] - c[:, 2]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (z - c[:, 2])) / d; v = ((c[:, 2] - a[:, 2]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (z - c[:, 2])) / d; ok &= (u > -1e-4) & (v > -1e-4) & (u + v < 1.0001); return (u * a[:, 1] + v * b[:, 1] + (1 - u - v) * c[:, 1])[ok]
    r, cap, gold = Part(), Part(), Part(); E, w, hh, step = 2.395, .052, .055, 4.8 / (8 if mid else 14)
    if mid:
        g = [-2.4 + 4.8 * i / 8 for i in range(9)]; h = lambda x, z: tris(T, max(-2.399, min(2.399, x)), max(-2.399, min(2.399, z))); up = {(x, z): float(h(x, z).max()) for x in g for z in g}; dn = {q: float(h(*q).min()) for q in up}; new = []
        nn = lambda x, z: (-(h(x + .1, z).max() - h(x - .1, z).max()) / .2, 1, -(h(x, z + .1).max() - h(x, z - .1).max()) / .2)
        for a, b in zip(g, g[1:]):
            for c, d in zip(g, g[1:]):
                q = [(a, c), (a, d), (b, d), (b, c)]; q = q if a * c > 0 or (a + b) * (c + d) > 0 else q[1:] + q[:1]      # the fold runs along the hip
                r.poly([(x, up[x, z], z) for x, z in q], out=(0, 1, 0), nrm=[nn(*e) for e in q]); r.poly([(x, dn[x, z], z) for x, z in q], out=(0, -1, 0)); K = [np.array((x, up[x, z], z)) for x, z in q]; new += [(K[0], K[1], K[2]), (K[0], K[2], K[3])]
            for e in (-2.4, 2.4): r.poly([(a, up[a, e], e), (b, up[b, e], e), (b, dn[b, e], e), (a, dn[a, e], e)], out=(0, 0, e)); r.poly([(e, up[e, a], a), (e, up[e, b], b), (e, dn[e, b], b), (e, dn[e, a], a)], out=(e, 0, 0))
        T = np.array(new)
        cap.box((-.23, 4.25, -.23), (.23, 4.59, .23), faces='xXYyzZ'); tube(gold, [(0, y, 0) for y in (4.59, 4.64, 4.71, 4.8, 4.88, 4.98, 5.11)], [.2, .2, .075, .17, .19, .13, 0], [(1, 1, 1)] * 7, 8)
    top = lambda x, z: float(tris(T, x, z).max())
    PROF = ((-1, -.25), (0, 1), (1, -.25)) if mid else ((-1, -.25), (-.55, .85), (.55, .85), (1, -.25))
    for side in range(4):
        k, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]; at = lambda x, z: (x * k + z * s, z * k - x * s)
        for i in range(-11, 12):
            x = i * .2; z0 = max(abs(x) + .06, .24)
            if E - z0 < .12: continue
            Z = [z0] + [z for z in (2.4 - step * q for q in range(14, 0, -1)) if z > z0 + .08] + [E + .015]; Y = [max(top(*at(x + e, min(z, 2.39))) for e in (-.03, 0, .03)) + .004 for z in Z]; n = len(Z) - 1
            pt = lambda q, a, h: (lambda c: (c[0], Y[q] + h * hh, c[1]))(at(x + a * w, Z[q]))
            for q in range(n):
                sl = (Y[q] - Y[q + 1]) / (Z[q + 1] - Z[q])
                for (a, h), (b, g) in zip(PROF, PROF[1:]):
                    f = lambda a, h: (lambda c: (c[0], max(h, .35), c[1]))(at(a * .9, sl * .7)); o = at((a + b) / 2, 0)
                    r.poly([pt(q, a, h), pt(q + 1, a, h), pt(q + 1, b, g), pt(q, b, g)], out=(o[0], .5, o[1]), nrm=None if mid else [f(a, h), f(a, h), f(b, g), f(b, g)])
            if not mid: c = at(0, 1); r.poly([(lambda e: (e[0], Y[-1] + .008 + .05 * math.sin(t), e[1]))(at(x + .056 * math.cos(t), E + .02)) for t in np.arange(6) * math.pi / 3], out=(c[0], 0, c[1]))
        # hip ridge along the diagonal, from the top block to the corner, closed at the end
        q2 = lambda d, a: at(d + a * .7071, d - a * .7071); SEC = ((-.085, -.09), (-.07, .1), (0, .135), (.07, .1), (.085, -.09)); D = [.17] + [2.4 - step * q for q in range(14, 0, -1) if 2.4 - step * q > .25] + [2.385]
        def band(m, D, fat, ends):
            f = lambda d, a, h: (lambda c, e: (c[0], top(*e) + h, c[1]))(q2(d, a * (1 + fat * 12)), at(d * .999, d * .999)); q = [[f(d, a, h + (fat if h > 0 else 0)) for a, h in SEC] for d in D]
            for u, v in zip(q, q[1:]):
                for i in range(4): o = q2(0, SEC[i][0] + SEC[i + 1][0]); m.poly([u[i], v[i], v[i + 1], u[i + 1]], out=(o[0] * 5, .1, o[1] * 5))
            c = at(1, 1)
            for u, o in zip((q[0], q[-1]), (-1, 1)):
                if o > 0 or ends: m.poly(u, out=(c[0] * o, 0, c[1] * o))
        band(cap, D, 0, False); band(gold, (2.05, 2.15), .012, True)
    return {'roof': r, 'cap': cap, 'gold': gold}

if __name__ == '__main__':
    old = sys.argv[1]; d = sys.argv[2] if len(sys.argv) > 2 else DIR; P, m = stall(); os.path.samefile(old, d) and sys.exit('the first versions must sit in another folder')
    save(f'{old}/market_stall.glb', f'{d}/market_stall.glb', P, extra=('m13_vcolor', 'm6_vcolor', m))
    save(f'{old}/pavilion.glb', f'{d}/pavilion.glb', tiles(f'{old}/pavilion.glb', False), add=('roof', 'cap', 'gold'), keep={'cap': lambda c: max(abs(c[0]), abs(c[2])) < .235, 'gold': lambda c: not 3.3 < c[1] < 4})
    save(f'{old}/pavilion_mid.glb', f'{d}/pavilion_mid.glb', tiles(f'{old}/pavilion.glb', True), add=('gold',), keep={'gold': lambda c: c[1] < 3.3})
