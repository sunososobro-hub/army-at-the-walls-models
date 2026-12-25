"""Red column (near, _mid, _far), gold ingot, three-legged bronze burner, lighthouse and lotus lamp (#175), low-poly. python3 tools/siege/temple_more.py [name ...]
Node and material names, and the root node, come from the glb already on the shelf. Keys of a Kit are (node, 0), (node, hex) for a node with vertex colours, or (new node, hex) for a colour the old file did not have."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from festival import Kit, V, cos, mix, pi, read, sin, unit
from handheld import lin
from lighting import polar
from lighting_more import short, weld, write
DIR = os.path.join(os.path.dirname(__file__), '../../styles/taiwan/lowpoly/temple')

def save(K, name):
    path = f'{DIR}/{name}.glb'; old = read(path); mats = old['materials']; blob, views, acc, meshes, nodes, tris, box = b'', [], [], [], [], 0, []
    def put(a, t, tgt, **k):
        nonlocal blob; d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt}); blob += d + b'\0' * (-len(d) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': a.size if t == 'SCALAR' else len(a), 'type': t, **k}); return len(acc) - 1
    known = {n['name']: old['meshes'][n['mesh']]['primitives'][0] for n in old['nodes'] if 'mesh' in n and not (n['name'], 'new') in K.m}; root = next((n['name'] for n in old['nodes'] if 'children' in n), None)
    known = {k: p for k, p in known.items() if k not in NEW.get(name, ())}; assert set(known) <= {k[0] for k in K.m}, known
    for part in dict.fromkeys([*known, *(k[0] for k in K.m)]):
        n, vs, ix, cs = 0, [], [], []; painted = part in known and 'COLOR_0' in known[part]['attributes']
        for (p, c), m in K.m.items():
            if p != part: continue
            v, i = weld(*m.build(), .7 if name.endswith('_far') else .92 if name.endswith('_mid') else .955); vs.append(v); ix.append(i.astype(np.uint16) + np.uint16(n)); n += len(v)
            if painted: cs.append(np.tile(np.array([*(round(x * 65535) for x in lin(c)), 65535], np.uint16), (len(v), 1)))
        v, i = np.concatenate(vs), np.concatenate(ix); p = v[:, :3]; box.extend([p.min(0), p.max(0)]); tris += len(i) // 3
        if part in known: mat = known[part]['material']
        else:
            h = next(c for q, c in K.m if q == part); mat = next((k for k, m in enumerate(mats) if m['name'] == 'c_' + h), None)
            if mat is None: mats.append({'name': 'c_' + h, 'pbrMetallicRoughness': {'baseColorFactor': [*(round(x, 4) for x in lin(h)), 1], 'roughnessFactor': .45, 'metallicFactor': .4}}); mat = len(mats) - 1
        at = {'POSITION': put(p, 'VEC3', 34962, min=short(p.min(0)), max=short(p.max(0))), 'NORMAL': put(v[:, 3:6], 'VEC3', 34962)}
        if painted: at['COLOR_0'] = put(np.concatenate(cs), 'VEC4', 34962, normalized=True)
        meshes.append({'name': part, 'primitives': [{'attributes': at, 'indices': put(i, 'SCALAR', 34963), 'material': mat}]}); nodes.append({'name': part, 'mesh': len(nodes)})
    top = list(range(len(nodes)))
    if root: nodes.append({'name': root, 'children': top}); top = [len(nodes) - 1]
    j = {'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/temple_more.py'}, 'scene': 0, 'scenes': [{**({'name': root} if root else {}), 'nodes': top}], 'nodes': nodes, 'materials': mats, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {tris} tris, {os.path.getsize(path)} B, from {np.min(box, 0).round(3)} to {np.max(box, 0).round(3)}')
NEW = {'incense_burner_bronze': ('body_5',)}

def frustum(K, key, c, y0, y1, h0, h1, top=False, bottom=False):
    """square block, half width h0 at y0 and h1 at y1"""
    q = lambda y, h: [V(c[0] + a * h, y, c[1] + b * h) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]; A, B = q(y0, h0), q(y1, h1); m = V(c[0], 0, c[1])
    for i in range(4): k = (i + 1) % 4; K.face(key, [A[i], A[k], B[k], B[i]], (A[i] + A[k]) / 2 * (1, 0, 1) - m, 20)
    if top: K.face(key, B, (0, 1, 0), 20)
    if bottom: K.face(key, A, (0, -1, 0), 20)

def bar(K, key, prof, half, along):
    """flat profile [(s, y)] (counter-clockwise, may be concave only at the bottom) made 2 * half thick; s runs along x (0) or z (1)"""
    at = lambda s, y, t: V(s, y, t) if along == 0 else V(t, y, s); n = len(prof); side = (0, 0, 1) if along == 0 else (1, 0, 0); cs, cy = np.mean(prof, 0)
    for t in (half, -half): K.face(key, [at(s, y, t) for s, y in prof], V(*side) * t, 20)
    for (s0, y0), (s1, y1) in zip(prof, prof[1:] + prof[:1]): o = V(y1 - y0, s0 - s1); o = o if o @ V((s0 + s1) / 2 - cs, (y0 + y1) / 2 - cy) > 0 else -o; K.face(key, [at(s0, y0, half), at(s1, y1, half), at(s1, y1, -half), at(s0, y0, -half)], at(o[0], o[1], 0), 20)

def tongues(K, key, R, y, h, n, edge, mid, up, part):
    """ring of n carved tongues on a round body R(y); the outline lies on the body, the middle swells out"""
    for k in range(n):
        a = 2 * pi * k / n; w = pi / n * part; on = lambda x, t, z: polar(R(y + up * h * t) + z, a + w * x, y + up * h * t)
        f = [on(x, t, edge) for x, t in ((-1, 0), (0, 0), (1, 0), (1, .5), (.62, .8), (0, 1), (-.62, .8), (-1, .5))]; m = on(0, .5, mid)
        for i in range(8): K.face(key, [f[i], f[(i + 1) % 8], m], (m[0], 0, m[2]), 25)

# ---------------------------------------------------------------- red column: lobed stone drum, swelling shaft, bracket set on top
def column(q):
    K = Kit(); S, R = ('Mesh_0', 0), ('Mesh_1', 0); n = (24, 12, 8)[q]
    r = lambda y: .28 - .03 * max(0, (y - 1.4) / 3.1) ** 1.6                                                                     # straight below, drawn in towards the top
    ys = [(.38, 1.4, 2.4, 3.3, 4.0, 4.5), (.38, 1.8, 3.3, 4.5), (.38, 4.5)][q]
    K(*R).lathe([(r(y), y) for y in ys], n, crease=60, caps=False)
    k = .412; K(*S).lathe([(k, 0), (k, .07), (k - .03, .1), (.24, .1)], 8, crease=20, caps=False)      # eight-sided slab
    drum = [(.315, .1), (.352, .13), (.374, .19), (.366, .25), (.33, .305), (.305, .32), (.318, .335), (.318, .39), (.305, .405), (.27, .405)] if q == 0 else [(.315, .1), (.372, .18), (.36, .26), (.306, .32), (.316, .335), (.316, .395), (.27, .405)] if q == 1 else [(.33, .1), (.37, .2), (.315, .4), (.26, .4)]
    if q == 0: K(*S).lathe([(.30, .1), (.345, .125), (.385, .175), (.385, .235), (.35, .29), (.305, .32)], 24, crease=30, caps=False, wob=lambda k, y: 1 if k % 2 else .9); drum = drum[5:]      # melon drum with twelve lobes
    K(*S).lathe(drum, n, crease=40, caps=False)
    if q == 0:
        tongues(K, S, r, 4.282, .17, 10, .005, .018, -1, .94)                                                                       # carved tongues hanging from the collar
    c = .262; K(*S).lathe([(.245, 4.28), (c, 4.285), (c + .012, 4.30), (c + .012, 4.345), (c, 4.36), (.245, 4.365)] if q == 0 else [(.25, 4.28), (c + .01, 4.29), (c + .01, 4.355), (.245, 4.365)] if q == 1 else [(c + .012, 4.27), (c + .012, 4.37), (.24, 4.37)], n, crease=40, caps=False)
    K(*R).lathe([(r(4.44), 4.44), (.285, 4.47), (.3, 4.5), (.285, 4.53), (.2, 4.54)] if q == 0 else [(.255, 4.45), (.295, 4.5), (.2, 4.54)] if q == 1 else [(.25, 4.44), (.3, 4.52), (.2, 4.54)], n, crease=60, caps=False)
    if q == 0: frustum(K, R, (0, 0), 4.53, 4.565, .19, .205); frustum(K, R, (0, 0), 4.565, 4.61, .205, .265); frustum(K, R, (0, 0), 4.61, 4.69, .265, .265, True)
    else: frustum(K, R, (0, 0), 4.53, 4.61, .195, .265); frustum(K, R, (0, 0), 4.61, 4.69, .265, .265, True)
    e = .385
    P = [(-e, 4.81), (-e, 4.765), (-.355, 4.715), (-.3, 4.68), (-.24, 4.665), (.24, 4.665), (.3, 4.68), (.355, 4.715), (e, 4.765), (e, 4.81)] if q == 0 else [(-e, 4.81), (-e, 4.76), (-.27, 4.665), (.27, 4.665), (e, 4.76), (e, 4.81)]
    for a in (0, 1): bar(K, R, P, .06, a)
    for x, z in ((.315, 0), (-.315, 0), (0, .315), (0, -.315)) if q < 2 else ():
        if q == 0: frustum(K, R, (x, z), 4.81, 4.85, .058, .08); frustum(K, R, (x, z), 4.85, 4.9, .08, .08)
        else: frustum(K, R, (x, z), 4.81, 4.9, .058, .085)
    frustum(K, R, (0, 0), 4.80, 4.9, (.12, .12, .3)[q], (.15, .15, .36)[q])
    if q == 0: frustum(K, R, (0, 0), 4.9, 4.925, .375, .4, False, True); frustum(K, R, (0, 0), 4.925, 5, .4, .4, True)
    else: frustum(K, R, (0, 0), 4.9, 5, .4, .4, True, True)
    return K

# ---------------------------------------------------------------- gold ingot: a boat with raised ends and a round belly in the middle
def gold_ingot(q):
    K = Kit(); G = ('body_1', 0); n = 16; rows = []
    rim = lambda a: .078 + .082 * abs(sin(a)) ** 2.6
    for A, B, y in ((.105, .046, lambda a: 0), (.182, .071, lambda a: .036 + .034 * sin(a) ** 2), (.234, .08, rim), (.219, .069, lambda a: rim(a) + .0), (.118, .054, lambda a: .064), (.098, .05, lambda a: .098), (.056, .031, lambda a: .127)):
        rows.append([V(A * sin(a), y(a), B * cos(a)) for a in [2 * pi * k / n for k in range(n + 1)]])
    K(*G).grid([[tuple(p) for p in r] for r in rows], None, 38, True); K.face(G, rows[0][:n], (0, -1, 0))
    for k in range(n): K.face(G, [rows[-1][k], rows[-1][k + 1], V(0, .137, 0)], (0, 1, 0), 60)
    return K

# ---------------------------------------------------------------- bronze burner: beast legs, standing ears, gold characters
def incense_burner_bronze(q):
    K = Kit(); B, D, A, S, G = ('body_1', 0), ('body_2', 0), ('body_3', 0), ('body_4', 0), ('body_5', 'd9a441'); n = 16
    P = [(0, .425), (.15, .43), (.25, .485), (.308, .57), (.318, .65), (.288, .745), (.262, .785), (.262, .82), (.318, .845), (.318, .882), (.282, .885), (.27, .83)]; K(*B).lathe(P, n, crease=42, caps=False)
    R = lambda y: float(np.interp(y, [p[1] for p in P[1:6]], [p[0] for p in P[1:6]]))
    for c, x in (('平', -.098), ('安', .098)): write(K, G, c, x, .628, .078, R, .006, 0, 0, .08)
    K(*D).lathe([(.274, .845), (.2, .862)], n, crease=60, caps=False); K(*A).lathe([(.205, .858), (.11, .885), (0, .893)], n, crease=70, caps=False)      # dark rim of old ash, pale heap
    for k in range(3):
        a = pi / 3 + 2 * pi * k / 3; at = lambda r, y: polar(r, a, y)
        K.tube(B, [at(.258, .60), at(.286, .545), at(.288, .455), at(.258, .30), at(.240, .16), at(.246, .06)], [.03, .062, .054, .036, .029, .034], 6, 75, False)
        K.tube(B, [at(.215, .037), at(.265, .037), at(.306, .022)], [.036, .05, .026], 6, 75, True, .84)
    for s in (1, -1): K.tube(B, [(s * .295, .868, -.078), (s * .318, .935, -.084), (s * .34, 1.005, -.06), (s * .345, 1.02, 0), (s * .34, 1.005, .06), (s * .318, .935, .084), (s * .295, .868, .078)], .021, 4, 50, False, 1, (1, 0, 0))
    rng = np.random.default_rng(4)
    for k, (x, z, h) in enumerate(((-.08, 0, 1.2), (-.04, .012, 1.17), (0, -.012, 1.21), (.04, .01, 1.185), (.08, 0, 1.16), (-.13, -.07, 1.02), (.11, .08, .98), (.02, -.1, 1.06))):
        t = rng.normal(0, .012, 2); K.tube(S, [(x, .87, z), (x + t[0], h, z + t[1])], .0065, 3, 130, True)
    return K

# ---------------------------------------------------------------- lotus lamp: three rings of cupped petals, seed pod, flame
def lotus_lamp(q):
    K = Kit(); P, F, B = ('petals_1', 0), ('flame_1', 0), ('body_1', 0)
    def petal(a, w, path, cup):
        """path: (radius, height, width share) from root to tip; a thin closed leaf, because the colour is only drawn on one side"""
        o, s = V(sin(a), 0, cos(a)), V(cos(a), 0, -sin(a)); pts = [o * r + V(0, y, 0) for r, y, _ in path]; rows = []
        for i, (r, y, k) in enumerate(path):
            d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); m = np.cross(s, d); m = m if m @ o > 0 else -m; rows.append((pts[i], s * w * k, m, k))   # m points out of the flower
        out = [[p - u - m * cup * k, p + m * .004, p + u - m * cup * k] for p, u, m, k in rows]; inn = [[p - u - m * cup * k, p - m * .005, p + u - m * cup * k] for p, u, m, k in rows]
        for G, sgn in ((out, 1), (inn, -1)):
            for i in range(len(G) - 1):
                N = (rows[i][2] + rows[i + 1][2]) * sgn
                for j in (0, 1):
                    q = [G[i][j], G[i][j + 1], G[i + 1][j + 1], G[i + 1][j]]
                    if i == len(G) - 2: q = [G[i][j], G[i][j + 1], G[i + 1][1]]
                    K.face(P, q, N, 75)
    for k in range(10): petal(2 * pi * k / 10, .086, [(.05, .022, .4), (.15, .05, .9), (.212, .115, .95), (.241, .2, 0)], .022)
    for k in range(9): petal(2 * pi * (k + .5) / 9, .08, [(.03, .034, .5), (.12, .08, .92), (.168, .16, .97), (.182, .255, 0)], .026)
    for k in range(8): petal(2 * pi * (k + .25) / 8, .066, [(.015, .055, .5), (.085, .115, 1), (.122, .2, .9), (.112, .284, 0)], .024)
    K(*B).lathe([(.0, 0), (.115, 0), (.135, .01), (.05, .02)], 12, crease=40, caps=False)
    for k in range(8):                                                                                                          # green sepals lying under the petals
        a = 2 * pi * (k + .5) / 8; q = [polar(.10, a - .36, .012), polar(.15, a - .26, .022), polar(.186, a, .046), polar(.15, a + .26, .022), polar(.10, a + .36, .012)]; m = polar(.14, a, .018)
        for i in range(4): K.face(B, [q[i], q[i + 1], m], (0, 1, 0), 60); K.face(B, [q[i], q[i + 1], m - V(0, .008, 0)], (0, -1, 0), 60)
    K(*B).lathe([(.036, .05), (.052, .2), (.05, .222), (.03, .228), (.012, .245), (.0, .285)], 8, crease=40, caps=False)
    K(*F).lathe([(0, .262), (.03, .285), (.043, .315), (.034, .355), (.014, .4), (0, .432)], 8, crease=80, caps=False)
    return K

# ---------------------------------------------------------------- lighthouse
def lighthouse(q):
    K = Kit(); N = 'body_1'; W, R, ST, SD, DK, WD, GD, GL = ((N, c) for c in ('f2eee4', 'b8322a', 'b6ae9f', '968e80', '2c3034', '4a3422', 'd9a441', '3f5560')); n = 16; L = lambda k, p, c=30, m=n: K(*k).lathe(p, m, crease=c, caps=False)
    Y = [1.2, 3, 4.8, 6.6, 8.2]; rr = lambda y: 1.0 + .35 * (1 - (y - 1.2) / 7) ** 1.35
    L(SD, [(1.7, 0), (1.7, .18), (1.55, .2)]); L(ST, [(1.6, .2), (1.47, .98), (1.52, 1.02), (1.52, 1.14), (1.44, 1.2), (1.3, 1.2)])
    for i, c in enumerate((W, R, W, R)): L(c, [(rr(Y[i]), Y[i]), (rr(Y[i + 1]), Y[i + 1])], 60)
    # every opening is placed on the round wall: out(a, x, y, d) = x metres sideways, d metres out from the wall
    out = lambda a, x, y, d: V(sin(a), 0, cos(a)) * (rr(max(y, 1.2)) + d) + V(cos(a), 0, -sin(a)) * x + V(0, y, 0)
    def arch(a, w, y0, y1, e): return [(-w, y0), (w, y0)] + [(w * cos(pi * t / e), y1 + w * sin(pi * t / e)) for t in range(e + 1)]
    def opening(a, w, y0, y1, frame, d, pane, dep, e):
        f = arch(a, w * 1.32, y0 - .06, y1, e); g = arch(a, w, y0, y1, e); o = V(sin(a), 0, cos(a)); F, G = [out(a, x, y0, d) * (1, 0, 1) + V(0, y, 0) for x, y in f], [out(a, x, y0, d) * (1, 0, 1) + V(0, y, 0) for x, y in g]; m = len(F)
        for i in range(m):
            k = (i + 1) % m
            if np.linalg.norm(F[i] - F[k]) < 1e-6: continue
            K.face(frame, [F[i], F[k], G[k], G[i]], o, 20); b = -o * dep; K.face(frame, [F[i], F[k], F[k] + b, F[i] + b], (F[i] + F[k]) / 2 - V(*(sum(F) / m)), 40)
        K.face(pane, [p - o * .03 for p in dict.fromkeys(map(tuple, G)) for p in [V(*p)]], o, 20)
    for a, y in ((0, 2.0), (0, 5.4), (pi / 2, 3.75), (-pi / 2, 3.75), (pi, 5.4)): c = ST if 1.2 < y < 3 or 4.8 < y < 6.6 else W; opening(a, .17, y, y + .42, c, .06, GL, .2, 4)
    # door on the back, as before, with a stone surround on a stone block
    opening(pi, .42, 1.2, 2.25, ST, .10, WD, .22, 6)
    K(*GD).box((.27, 1.75, -(rr(1.2) + .085)), (.06, .06, .05))
    K(*ST).box((0, .6, -1.52), (1.1, 1.2, .34)); K(*ST).box((0, 1.17, -1.56), (1.2, .06, .28))
    # gallery
    L(R, [(rr(8.2), 8.2), (1.05, 8.3)], 30); L(W, [(1.05, 8.3), (1.1, 8.42)], 30)
    L(DK, [(1.0, 8.42), (1.41, 8.42), (1.45, 8.46), (1.45, 8.56), (.7, 8.56)], 30)
    for k in range(8):
        a = 2 * pi * (k + .5) / 8; p = [polar(1.0, a, 8.0), polar(1.36, a, 8.42), polar(1.0, a, 8.42)]; s = V(cos(a), 0, -sin(a)) * .035
        for g in (1, -1): K.face(DK, [v + s * g for v in p], s * g, 20)
        K.face(DK, [p[0] + s, p[1] + s, p[1] - s, p[0] - s], V(sin(a), -1, cos(a)), 20)
    for k in range(12): a = 2 * pi * (k + .5) / 12; K.tube(DK, [polar(1.36, a, 8.55), polar(1.36, a, 9.28)], .03, 3, 30, False)
    for y, t in ((9.28, .036), (8.92, .02)): K.ring(DK, (0, y, 0), (0, 1, 0), 1.36, t, 24 if t > .03 else 12, 3)
    # lantern room
    K(*DK).lathe([(.80, 8.56), (.80, 8.74), (.74, 8.76), (.6, 8.76)], n, crease=30, caps=False)
    K('light_1', 'ffe2a0').lathe([(.69, 8.68), (.69, 9.78)], n, crease=60, caps=False)
    for k in range(8): a = 2 * pi * k / 8; K.tube(DK, [polar(.735, a, 8.74), polar(.735, a, 9.8)], .034, 4, 30, False)
    L(DK, [(.6, 9.76), (.94, 9.79), (.94, 9.86)], 30); L(R, [(.94, 9.86), (.80, 10.08), (.56, 10.3), (.26, 10.45), (.13, 10.5)], 50)
    L(W, [(.15, 10.49), (.15, 10.58), (.19, 10.6), (.12, 10.66), (0, 10.68)], 30, 8); L(GD, [(0, 10.66), (.075, 10.70), (.095, 10.76), (.07, 10.83), (0, 10.86)], 70, 8)
    return K

ALL = {'column': (column, 0), 'column_mid': (column, 1), 'column_far': (column, 2), 'gold_ingot': (gold_ingot, 0), 'incense_burner_bronze': (incense_burner_bronze, 0), 'lighthouse': (lighthouse, 0), 'lotus_lamp': (lotus_lamp, 0)}
if __name__ == '__main__':
    for k in sys.argv[1:] or ALL: f, q = ALL[k]; save(f(q), k)
