#!/usr/bin/env python3
"""The two simple ballpark dugouts (styles/modern/lowpoly/ballpark/simple). The road one is the home one mirrored in x.
  python3 tools/siege/dugout.py
Open side is -z. Heights the game's people use stay as they were: floor .08, steps .15 and .30, bench .49, front wall .95, roof 2.25-2.45.
Colours are linear vertex colours, darker under the roof and in the corners; no texture. `_TINT` is kept (0 everywhere, as before)."""
import json, math, os, struct
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/modern/lowpoly/ballpark/simple')
FLOOR, WALL, OUTER = (.115, .105, .092), (.27, .262, .235), (.075, .073, .067)
STEEL, ROOF, TRIM = (.102, .117, .15), (.072, .089, .122), (.42, .43, .43)
CONC, STEP, EDGE = (.323, .314, .279), (.479, .456, .392), (.62, .42, .05)
PAD, WOOD, WOOD2 = (.03, .05, .105), (.33, .165, .062), (.26, .125, .046)
DARK, ASH, BLACK = (.03, .034, .042), (.56, .34, .15), (.018, .018, .02)
ORANGE, WHITE, LAMP = (.62, .15, .012), (.72, .72, .70), (.95, .9, .75)

class Paint:
    def __init__(s): s.V, s.I = [], []
    def poly(s, pts, col, nrm=None, shade=None):
        """convex, counter-clockwise from outside; nrm: one per corner for round things; shade: brightness per corner"""
        if nrm is None:
            n = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0])); nrm = [n / np.linalg.norm(n)] * len(pts)
        b = len(s.V)
        for i, p in enumerate(pts): s.V.append((*p, *nrm[i], *(np.array(col) * (shade[i] if shade else 1))))
        for i in range(1, len(pts) - 1): s.I.append((b, b + i, b + i + 1))
    def box(s, a, b, col, faces='xXyYzZ', shade=None):
        """faces to draw: small letter = the low side. shade: function(x, y, z) -> brightness"""
        (x, y, z), (X, Y, Z) = a, b
        F = {'x': [(x, y, z), (x, y, Z), (x, Y, Z), (x, Y, z)], 'X': [(X, y, Z), (X, y, z), (X, Y, z), (X, Y, Z)], 'y': [(x, y, z), (X, y, z), (X, y, Z), (x, y, Z)],
             'Y': [(x, Y, Z), (X, Y, Z), (X, Y, z), (x, Y, z)], 'z': [(X, y, z), (x, y, z), (x, Y, z), (X, Y, z)], 'Z': [(x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z)]}
        for f in faces: s.poly(F[f], col, None, [shade(*p) for p in F[f]] if shade else None)
    def lathe(s, c, prof, n, cols, lean=(0, 0), cap=True, front=False):
        """[(radius, height)] turned around y at c; one colour per band; lean: x, z shift per metre of height; front: only the half that faces the field"""
        at = lambda r, h, k: (c[0] + r * math.sin(2 * math.pi * k / n) + lean[0] * h, c[1] + h, c[2] + r * math.cos(2 * math.pi * k / n) + lean[1] * h)
        for i in range(len(prof) - 1):
            (r, h), (R, H) = prof[i:i + 2]; t = np.array([H - h, r - R]) / math.hypot(H - h, r - R)
            for k in range(n // 4, n - n // 4) if front else range(n):
                nn = [(t[0] * math.sin(2 * math.pi * q / n), t[1], t[0] * math.cos(2 * math.pi * q / n)) for q in (k, k + 1)]
                P = [at(r, h, k), at(r, h, k + 1), at(R, H, k + 1), at(R, H, k)]; N = [nn[0], nn[1], nn[1], nn[0]]
                if R < 1e-6: P, N = P[:3], N[:3]
                if r < 1e-6: P, N = [P[0], P[2], P[3]], [N[0], N[2], N[3]]
                s.poly(P, cols[i], N)
        if cap and prof[-1][0] > 1e-6: s.poly([at(*prof[-1], k) for k in (range(n // 4, n - n // 4 + 1) if front else range(n))], cols[-1])
    def save(s, name, mirror=False):
        V, I = np.array(s.V, float), np.array(s.I)
        if mirror: V[:, 0] *= -1; V[:, 3] *= -1; I = I[:, ::-1]
        seen, ix, W = {}, [], []
        for v in V:
            k = tuple(np.round(v, 4))
            if k not in seen: seen[k] = len(W); W.append(v)
            ix.append(seen[k])
        W, I = np.array(W), np.array(ix)[I].astype('<u2').ravel(); n = len(W); P = W[:, :3].astype('<f4')
        nb = np.zeros((n, 4), 'i1'); nb[:, :3] = np.round(W[:, 3:6] * 127); cb = np.full((n, 4), 65535, '<u2'); cb[:, :3] = np.round(np.clip(W[:, 6:9], 0, 1) * 65535)
        parts = [P.tobytes(), nb.tobytes(), cb.tobytes(), np.zeros(n, '<f4').tobytes(), I.tobytes()]; views, off = [], 0
        for i, b in enumerate(parts):
            views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), **({'byteStride': [12, 4, 8, 4][i]} if i < 4 else {}), 'target': 34962 if i < 4 else 34963}); parts[i] = b + b'\0' * (-len(b) % 4); off += len(parts[i])
        A = lambda v, c, n, t, **k: {'bufferView': v, 'componentType': c, 'count': n, 'type': t, **k}
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege/dugout.py', 'copyright': 'cloudball (https://github.com/sunososobro-hub/cloudball), CC BY 4.0'}, 'extensionsUsed': ['KHR_mesh_quantization'], 'extensionsRequired': ['KHR_mesh_quantization'],
             'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'shell', 'mesh': 0}], 'meshes': [{'name': 'shell', 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2, '_TINT': 3}, 'indices': 4, 'material': 0}]}],
             'materials': [{'name': 'm0', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': .8}}],
             'accessors': [A(0, 5126, n, 'VEC3', min=P.min(0).tolist(), max=P.max(0).tolist()), A(1, 5120, n, 'VEC3', normalized=True), A(2, 5123, n, 'VEC4', normalized=True), A(3, 5126, n, 'SCALAR'), A(4, 5123, len(I), 'SCALAR')],
             'bufferViews': views, 'buffers': [{'byteLength': off}]}
        js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
        with open(os.path.join(OUT, name + '.glb'), 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + off) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', off, b'BIN\0') + b''.join(parts))
        print(name, len(I) // 3, 'triangles', n, 'vertices', 28 + len(js) + off, 'bytes', P.min(0), P.max(0))

def dugout():
    m = Paint()
    # floor, darker towards the back wall
    m.box((-7, 0, 0), (6.78, .08, 1.58), FLOOR, 'xzY', lambda x, y, z: .7 if z > 1 else 1.15)
    # back wall: rows of brightness (corner, lit middle, shade under the roof); a dado line at the height of the bench back
    rows = [(.08, .5), (.45, .85), (1.45, 1), (2.25, .42)]
    for (y, a), (Y, b) in zip(rows, rows[1:]):
        m.poly([(6.78, y, 1.58), (-7, y, 1.58), (-7, Y, 1.58), (6.78, Y, 1.58)], WALL, None, [a, a, b, b])
        m.poly([(6.78, y, 0), (6.78, y, 1.58), (6.78, Y, 1.58), (6.78, Y, 0)], WALL, None, [a * 1.05, a * .8, b * .8, b * 1.05])
    m.box((-7, 0, 1.58), (7, 2.25, 1.7), OUTER, 'xXZ', lambda x, y, z: 1.35 if y > 1 else .8); m.box((6.78, 0, 0), (7, 2.25, 1.58), OUTER, 'Xz', lambda x, y, z: 1.35 if y > 1 else .8)
    # roof: slab, light edge strip, ribs on top, beams and lamps below
    m.box((-7.15, 2.25, -.35), (7.15, 2.42, 1.7), ROOF, 'xXyzZ'); m.poly([(-7.15, 2.42, 1.7), (7.15, 2.42, 1.7), (7.15, 2.42, -.35), (-7.15, 2.42, -.35)], ROOF, None, [.85, .85, 1.25, 1.25])
    m.box((-7.17, 2.375, -.37), (7.17, 2.45, -.3), TRIM, 'xXyYzZ')
    for i in range(11): x = -7 + i * 1.4; m.poly([(x, 2.45, 1.69), (x, 2.45, -.3), (x - .04, 2.42, -.3), (x - .04, 2.42, 1.69)], ROOF, None, [1.5] * 4); m.poly([(x, 2.45, -.3), (x, 2.45, 1.69), (x + .04, 2.42, 1.69), (x + .04, 2.42, -.3)], ROOF, None, [1.2] * 4)
    for x in (-6.8, -4.53, -2.267, 0, 2.267, 4.53): m.box((x - .06, 2.13, .19), (x + .06, 2.25, 1.58), STEEL, 'xXyz')
    m.box((-6.9, 2.1, .05), (6.87, 2.25, .19), STEEL, 'xXyzZ')
    for x in (-3.4, 1.13, 5.66): m.box((x - .6, 2.2, .75), (x + .6, 2.25, .9), LAMP, 'xXyzZ')
    # posts: full height at the ends, standing on the wall in the middle
    for x, y in ((6.71, .95), (2.267, .95), (-2.267, .95), (-6.8, .08)):
        m.box((x - .05, y, .07), (x + .05, 2.1, .17), STEEL, 'xXzZ'); m.box((x - .1, y, .055), (x + .1, y + .03, .185), STEEL, 'xXYzZ')
    # front wall: concrete panels with gaps, padded top
    m.box((-4.78, 0, .07), (6.98, .8, .23), CONC, 'xZ', lambda x, y, z: .6 if y < .5 else .8); n = 7; w = 11.78 / n
    m.poly([(6.98, 0, .075), (-4.78, 0, .075), (-4.78, .8, .075), (6.98, .8, .075)], CONC, None, [.35] * 4)
    for i in range(n):
        x, X = -4.8 + i * w + .012, -4.8 + (i + 1) * w - .012; f = lambda x, y, z: .78 if y < .4 else 1.05
        m.box((x, .03, .05), (X, .79, .076), CONC, 'Yz', f)
    P = [(.05, .79), (.043, .9), (.08, .95), (.22, .95), (.257, .9), (.25, .79)]; S = [.8, 1.1, 1.5, 1.4, 1, .7]; x, X = -4.81, 6.98
    for a in range(5): (z, y), (Z, Y) = P[a], P[a + 1]; m.poly([(X, y, z), (x, y, z), (x, Y, Z), (X, Y, Z)], PAD, None, [S[a], S[a], S[a + 1], S[a + 1]])
    m.poly([(x, y, z) for z, y in P], PAD)
    # steps with a yellow edge
    for y, z, Z in ((.15, .05, .45), (.3, .4, .7)):
        m.box((-6.9, 0, z), (-4.9, y, Z), STEP, 'xXzYZ', lambda x, y, z: .6 if y < .1 else 1); m.box((-6.9, y - .03, z - .004), (-4.9, y + .004, z + .05), EDGE, 'zY')
    # bench: seat slats, back slats, legs
    x, X = -2.75, 5.6
    for z in (1.16, 1.305, 1.45): m.box((x - 1.55 if z < 1 else x, .45, z), (X, .49, z + .125), WOOD if z != 1.305 else WOOD2, 'xXyzY')
    for y in (.62, .8): m.box((x, y, 1.5), (X, y + .13, 1.535), WOOD if y < .7 else WOOD2, 'xXzY')
    for i in range(5): q = x + .25 + i * (X - x - .5) / 4; m.box((q - .03, .08, 1.2), (q + .03, .45, 1.54), STEEL, 'xXz')
    # bat rack
    m.box((-4.25, .08, 1.22), (-2.95, .2, 1.58), DARK, 'xXzY'); m.box((-4.25, .2, 1.5), (-4.19, 1.0, 1.58), DARK, 'xXzY'); m.box((-3.01, .2, 1.5), (-2.95, 1.0, 1.58), DARK, 'xXzY'); m.box((-4.25, .78, 1.44), (-2.95, .84, 1.58), WOOD2, 'xXyzY')
    for i, c in enumerate((ASH, BLACK, ASH, WOOD, ASH, BLACK, ASH)):
        m.lathe((-4.08 + i * .16, .2, 1.33), [(.036, 0), (.03, .38), (.017, .84)], 4, [c] * 2, (0, .13), front=True)
    # helmet shelf: two rows of open boxes
    m.box((-2.85, 1.1, 1.52), (-1.35, 1.72, 1.579), DARK, 'z')
    for y in (1.1, 1.4, 1.7): m.box((-2.85, y, 1.3), (-1.35, y + .03, 1.58), WOOD, 'xXyzY')
    for i in range(6): q = -2.85 + i * .294; m.box((q, 1.13, 1.31), (q + .03, 1.7, 1.58), WOOD2, 'xXz')
    for i in range(5):
        for y in (1.13, 1.43):
            if (i, y) in ((3, 1.13), (1, 1.43)): continue
            c = (-2.688 + i * .294, y, 1.42); m.lathe(c, [(.1, .03), (.1, .115), (.06, .185), (0, .205)], 8, [(.045, .085, .2)] * 3, cap=False, front=True)
            m.box((c[0] - .075, y + .055, c[2] - .15), (c[0] + .075, y + .075, c[2] - .07), (.045, .085, .2), 'zY')
    # drinks: cooler with a white lid on a steel stand, cups
    m.box((5.76, .5, 1.17), (6.5, .54, 1.56), TRIM, 'xXyzY')
    for x in (5.78, 6.45): m.box((x, .08, 1.2), (x + .035, .5, 1.53), STEEL, 'xXz')
    m.lathe((6.0, .54, 1.37), [(.15, 0), (.17, .4), (.18, .4), (.18, .46), (.1, .5)], 8, [ORANGE, WHITE, WHITE, WHITE]); m.box((5.975, .6, 1.17), (6.025, .65, 1.22), WHITE, 'xXyzY')
    m.lathe((6.33, .54, 1.36), [(.035, 0), (.045, .22)], 6, [WHITE])
    # a towel over the padding
    T = [((3.13, .6, .03), (3.47, .64, .034)), ((3.1, .9, .032), (3.5, .905, .032)), ((3.1, .963, .075), (3.5, .963, .075)), ((3.11, .963, .225), (3.51, .963, .225)), ((3.11, .9, .268), (3.51, .9, .268)), ((3.14, .68, .264), (3.5, .7, .264))]
    for (a, b), (A, B), k in zip(T, T[1:], (.92, 1, 1, .95, .8)): m.poly([b, a, A, B], WHITE, None, [k * .85, k * .85, k, k])
    return m

if __name__ == '__main__':
    m = dugout(); m.save('dugout_home'); m.save('dugout_road', True)
