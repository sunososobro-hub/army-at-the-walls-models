"""Things at the temple's viewing terrace (#157): stone railing, red stool, wooden table (near and _mid), surfboard rack, coin telescope; low-poly.
python3 tools/siege/lookout.py [name ...]     The _mid files are built here too, not decimated: that is what tore them before.
Node and material names, and the table's wood picture, are taken from the file on the shelf."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import outdoor, snacks
from festival import Kit, V, cos, mix, pi, read, sin, unit
from outdoor import DIR, beam

def save_plain(K, name):
    """one mesh per old node, material as it was; keys of K are (node name, ''); a textured material gets uv from the position (wood grain along x)"""
    path = f'{DIR}/{name}.glb'; old = read(path); raw = open(path, 'rb').read(); body = raw[28 + struct.unpack('<I', raw[12:16])[0]:]; blob, views, acc, meshes, tris, box = b'', [], [], [], 0, []
    def view(d, **k):
        nonlocal blob; views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), **k}); blob += d + b'\0' * (-len(d) % 4); return len(views) - 1
    def put(a, t, tgt, **k): acc.append({'bufferView': view(a.tobytes(), target=tgt), 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': a.size if t == 'SCALAR' else len(a), 'type': t, **k}); return len(acc) - 1
    for o in old['nodes']:
        m = old['meshes'][o['mesh']]; mat = m['primitives'][0]['material']; v, i = K.m[(o['name'], '')].build(); p = v[:, :3]; tris += len(i) // 3; box += [p.min(0), p.max(0)]
        at = {'POSITION': put(p, 'VEC3', 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), 'NORMAL': put(v[:, 3:6], 'VEC3', 34962)}
        if 'TEXCOORD_0' in m['primitives'][0]['attributes']:
            n = np.abs(v[:, 3:6]); at['TEXCOORD_0'] = put(np.stack([np.where(n[:, 1] > .6, -2 * p[:, 2], 2 * p[:, 1]), 1 - p[:, 0]], 1).astype(np.float32), 'VEC2', 34962)
        meshes.append({**m, 'primitives': [{'attributes': at, 'indices': put(i.astype(np.uint16), 'SCALAR', 34963), 'material': mat}]})
    for g in old.get('images', []): w = old['bufferViews'][g['bufferView']]; g['bufferView'] = view(body[w.get('byteOffset', 0):][:w['byteLength']])
    j = {**old, 'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/lookout.py'}, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {tris} tris, {os.path.getsize(path) / 1024:.1f} KB, from {np.min(box, 0).round(3)} to {np.max(box, 0).round(3)}')

def moulding(K, key, S, x0, x1, crease=30, caps=True, skip=()):
    """outline S of (z, y), drawn out along x; skip: edges nobody sees"""
    n = len(S); g = np.sign(sum(S[i][0] * S[(i + 1) % n][1] - S[(i + 1) % n][0] * S[i][1] for i in range(n)))
    for i in range(n):
        (z, y), (w, h) = S[i], S[(i + 1) % n]
        if i in skip: continue
        K.face(key, [V(x0, y, z), V(x1, y, z), V(x1, h, w), V(x0, h, w)], V(0, z - w, h - y) * g, crease)
    if caps:
        for x, o in ((x0, -1), (x1, 1)): K.face(key, [V(x, y, z) for z, y in S], (o, 0, 0), 20)

def turned(K, key, prof, c, n, crease=50, caps=(0, 0), turn=0, ell=1):
    """profile of (radius, y) turned round the upright through c; ell squeezes it in z"""
    at = lambda r, y, k: V(c[0] + r * sin(2 * pi * (k + turn) / n), y, c[1] + ell * r * cos(2 * pi * (k + turn) / n))
    for (r, y), (q, h) in zip(prof, prof[1:]):
        for k in range(n):
            f = [at(r, y, k), at(r, y, k + 1), at(q, h, k + 1), at(q, h, k)]; f = [f[0], f[2], f[3]] if r < 1e-6 else f[:3] if q < 1e-6 else f
            m = V(sin(2 * pi * (k + .5 + turn) / n), 0, cos(2 * pi * (k + .5 + turn) / n)); K.face(key, f, m * (h - y) + V(0, r - q, 0), crease)
    for e, o in ((0, -1), (-1, 1)):
        if caps[e]: K.face(key, [at(*prof[e], k) for k in range(n)], (0, o, 0), 20)

# ---------------------------------------------------------------- stone railing, vase balusters
def railing(far=False):
    K = Kit(); B, C = ('rail_body', ''), ('rail_cap', ''); quad = lambda P, o, key=B: K.face(key, [V(*p) for p in P], o, 20); X, W = 1, .125
    mirror = lambda H: H + [(-z, y) for z, y in H[::-1]]                                                                       # half outline from the bottom up -> closed outline
    foot = mirror([(.15, 0), (.13, .12)] if far else [(.15, 0), (.15, .062), (.135, .078), (.135, .1), (.1, .13)]); n = len(foot)
    moulding(K, B, foot, -X, X, skip=(n - 1,))
    top = mirror([(.075, .625), (.105, .655), (.105, .75)]); moulding(K, B, top, -.78, .78, caps=False, skip=(2,))
    cap = mirror([(.13, .75), (.19, .785), (.19, .825), (.155, .855)] if far else [(.128, .75), (.15, .768), (.165, .772), (.19, .79), (.19, .828), (.178, .843), (.14, .855)]); moulding(K, C, cap, -1.04, 1.04, 40)
    for s in (1, -1):                                                                                                          # posts with a sunk panel on both faces
        a, b = .78, X; q = lambda x, y, z: (s * x, y, z); y0, y1 = .078, .75
        quad([q(b, y0, W), q(b, y0, -W), q(b, y1, -W), q(b, y1, W)], (s, 0, 0)); quad([q(a, y0, W), q(a, y0, -W), q(a, y1, -W), q(a, y1, W)], (-s, 0, 0))
        for f in (1, -1):
            O = [(a, y0), (b, y0), (b, y1), (a, y1)]
            if far: quad([q(x, y, f * W) for x, y in O], (0, 0, f)); continue
            I = [(a + .042, .185), (b - .042, .185), (b - .042, .695), (a + .042, .695)]; J = [(a + .056, .2), (b - .056, .2), (b - .056, .68), (a + .056, .68)]
            for i in range(4):
                k = (i + 1) % 4; quad([q(*O[i], f * W), q(*O[k], f * W), q(*I[k], f * W), q(*I[i], f * W)], (0, 0, f)); m = V(*q(.89, .44, f * W)); e = (V(*q(*I[i], 0)) + V(*q(*I[k], 0))) / 2
                quad([q(*I[i], f * W), q(*I[k], f * W), q(*J[k], f * (W - .016)), q(*J[i], f * (W - .016))], V(s * .89 - e[0], .44 - e[1], f * .3))
            quad([q(x, y, f * (W - .016)) for x, y in J], (0, 0, f))
    P = [(.058, .115), (.036, .2), (.062, .33), (.03, .52), (.058, .635)] if far else [(.064, .125), (.064, .165), (.034, .195), (.064, .3), (.061, .355), (.03, .515), (.031, .555), (.056, .585), (.056, .63)]
    for i in range(7): turned(K, B, P, (-.78 + 1.56 * (i + .5) / 7, 0), 5 if far else 6, 62, turn=.5)
    return K

# ---------------------------------------------------------------- round red stool
def stool_red(far=False):
    K = Kit(); S = ('stool', ''); n = 12 if far else 18; R = .17
    P = [(.12, .362), (.158, .366), (R, .388), (.162, .412), (.0, .416)] if far else [(.125, .37), (.157, .37), (R, .381), (R, .404), (.159, .418), (.142, .42), (0, .411)]
    turned(K, S, P, (0, 0), n, 40 if far else 32); K.face(S, [V(P[0][0] * sin(2 * pi * k / n), P[0][1], P[0][0] * cos(2 * pi * k / n)) for k in range(n)], (0, -1, 0), 20)
    at = lambda y: mix(.118, .083, y / .37)                                                                                        # how far out a leg stands at height y
    for a in range(4):
        t = pi / 4 + a * pi / 2; o, s = V(sin(t), 0, cos(t)), V(cos(t), 0, -sin(t)); d = 2 ** .5
        def ring(y, w):
            c = o * at(y) * d + V(0, y, 0); u, v = (o + s) / d, (o - s) / d; b = .28 if not far else 0
            Q = [(1, 1 - b), (1 - b, 1), (-1, 1), (-1, -1), (1, -1)] if b else [(1, 1), (-1, 1), (-1, -1), (1, -1)]
            return [c + u * p * w + v * q * w for p, q in Q]
        L = [ring(0, .0155), ring(.37, .0215)]; m = len(L[0])
        for i in range(m): f = [L[0][i], L[0][(i + 1) % m], L[1][(i + 1) % m], L[1][i]]; K.face(S, f, sum(f) / 4 - (o * at(.185) * d + V(0, .185, 0)), 20)
        K.face(S, L[0], (0, -1, 0), 20)
        u = (o + s) / d; w = np.cross(V(0, 1, 0), u); y = .115 if a % 2 else .15; r = at(y)                                                      # rungs, two high and two low
        beam(K, S, u * r - w * r + V(0, y, 0), u * r + w * r + V(0, y, 0), .017, .024, side=u, caps=(0, 0))
        if not far: beam(K, S, u * .092 - w * .092 + V(0, .345, 0), u * .092 + w * .092 + V(0, .345, 0), .016, .042, side=u, caps=(0, 0))                    # apron under the seat
    return K

# ---------------------------------------------------------------- wooden table
def table_wood(far=False):
    K = Kit(); F, T = ('frame', ''), ('top', ''); b = .008
    for i in range(4):                                                                                                         # four planks, a slit between them
        z = (i - 1.5) * .2; L, w = .7, .097; a = (-L, L)
        S = [(z + w, .735), (z + w, .772), (z + w - b, .78), (z - w + b, .78), (z - w, .772), (z - w, .735)] if not far else [(z + w + .002, .735), (z + w - .003, .78), (z - w + .003, .78), (z - w - .002, .735)]
        moulding(K, T, S, *a, crease=20)
    if not far:
        for x in (-.5, .5): beam(K, T, (x, .72, -.35), (x, .72, .35), .07, .034)
    X, Z = .625, .325
    for s in (1, -1):
        for f in (1, -1):                                                                                                      # square legs that taper to a block foot
            P = [(.7355, .034, 0), (.60, .034, 0), (.062, .023, 0)] if not far else [(.7355, .034, 0), (0, .024, 0)]
            P += [] if far else [(.05, .031, 0), (0, .028, 0)]; R = [[V(s * X + p * w, y, f * Z + q * w) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y, w, _ in P]
            for A, B in zip(R, R[1:]):
                for i in range(4): k = (i + 1) % 4; o = V(*[(0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0)][i]); K.face(F, [A[i], A[k], B[k], B[i]], o + V(0, .01, 0), 20)
            K.face(F, R[-1], (0, -1, 0), 20)
    def apron(p, q, o):                                                                                                        # rail under the top with a bracket cut into it at both ends
        p, q, o = V(*p), V(*q), V(*o); S = [(0, .06), (1, .06), (1, -.075), (.955, -.07), (.9, -.03), (.1, -.03), (.045, -.07), (0, -.075)]; t = .011
        if np.linalg.norm(q - p) < 1: S = [(u if v > 0 or u in (0, 1) else .5 + (u - .5) * (.88 if abs(u - .5) > .42 else .78), v) for u, v in S]
        if far: S = [(0, .06), (1, .06), (1, -.04), (0, -.04)]
        G = lambda e: [mix(p, q, u) + V(0, v, 0) + o * t * e for u, v in S]; A, B = G(1), G(-1)
        for e, Q in ((1, A), (-1, B)):
            if far: K.face(F, Q, o * e, 20); continue
            for I in ((0, 1, 4, 5), (1, 2, 3, 4), (5, 6, 7, 0)): K.face(F, [Q[i] for i in I], o * e, 20)
        for i in range(2, len(S) - 1) if not far else (2,): K.face(F, [A[i], A[i + 1], B[i + 1], B[i]], (0, -1, 0), 20)
    for f in (1, -1): apron((-X + .03, .675, f * Z), (X - .03, .675, f * Z), (0, 0, f)); apron((f * X, .675, -Z + .03), (f * X, .675, Z - .03), (f, 0, 0))
    y = .24
    for s in (1, -1):                                                                                                          # rungs: ends low, one long rail in the middle, pegged through
        beam(K, F, (s * X, y, -Z), (s * X, y, Z), .026, .036, caps=(0, 0))
        if not far:
            beam(K, F, (s * (X + .012), y, 0), (s * (X + .034), y, 0), .02, .03, side=(0, 0, 1), caps=(s < 0, s > 0)) if s > 0 else beam(K, F, (s * (X + .034), y, 0), (s * (X + .012), y, 0), .02, .03, side=(0, 0, 1), caps=(1, 0))
    beam(K, F, (-X, y, 0), (X, y, 0), .034, .04, side=(0, 0, 1), caps=(0, 0))
    return K

# ---------------------------------------------------------------- three surfboards on a rack
def surfboard_rack():
    K = Kit(); WOOD, DARK, ROPE = ('body', '7a4f30'), ('body', '5f3c24'), ('body', 'cdb68a')
    for s in (1, -1):
        beam(K, DARK, (s * 1.11, .035, -.197), (s * 1.11, .035, .197), .09, .07, bottom=False); beam(K, WOOD, (s * 1.11, .07, -.07), (s * 1.11, 1.5, -.07), .075, .06, caps=(0, 1), side=(1, 0, 0))
        beam(K, WOOD, (s * 1.11, .07, .13), (s * 1.11, .5, -.06), .05, .045, caps=(0, 0), bottom=False)
    beam(K, DARK, (-1.2, .13, .115), (1.2, .13, .115), .13, .04, side=(0, 0, 1), bottom=False); beam(K, WOOD, (-1.2, 1.2, -.025), (1.2, 1.2, -.025), .045, .08, side=(0, 0, 1)); beam(K, WOOD, (-1.11, .42, -.07), (1.11, .42, -.07), .04, .07, side=(0, 0, 1), caps=(0, 0))
    for x in (-.93, -.31, .31, .93):                                                                                            # padded pegs between the boards
        K.tube(ROPE, [(x, 1.2, -.005), (x, 1.211, .1)], .024, 5, 60, False); K.tube(DARK, [(x, 1.211, .1), (x, 1.2145, .13)], [.032, .028], 5, 40)
    a, b = V(0, .152, .15), V(0, 2.046, -.055); up = unit(b - a); out = np.cross(V(1, 0, 0), up); LEN = np.linalg.norm(b - a)
    T = [0, .06, .2, .4, .62, .8, .92, 1]; W = [.52, .75, .93, 1, .94, .72, .42, .05]; ROCK = [.012, .006, 0, 0, 0, .008, .028, .055]; N = len(T) - 1
    def board(cx, half, main, line, band, rows):
        at = lambda i, u, t: V(cx, 0, 0) + a + up * LEN * T[i] + V(u, 0, 0) + out * (.02 + ROCK[i] * .55 + t)
        for i in range(N):
            w, q = half * W[i], half * W[i + 1]; c = ('body', band if i in rows else main); r = .014; g, h = min(r, w * .5), min(r, q * .5)
            for s in (1, -1):
                K.face(c, [at(i, s * g, .024), at(i, s * w * .86, .018), at(i + 1, s * q * .86, .018), at(i + 1, s * h, .024)], out, 50)
                K.face(('body', main), [at(i, s * w * .86, .018), at(i, s * w, -.002), at(i + 1, s * q, -.002), at(i + 1, s * q * .86, .018)], V(s, 0, 0) + out * .6, 50)
            K.face(('body', line), [at(i, -g, .024), at(i, g, .024), at(i + 1, h, .024), at(i + 1, -h, .024)], out, 50); K.face(('body', main), [at(i, -w, -.002), at(i, w, -.002), at(i + 1, q, -.002), at(i + 1, -q, -.002)], -out, 50)
        w = half * W[0]; K.face(('body', main), [at(0, -w, -.002), at(0, w, -.002), at(0, w * .86, .018), at(0, -w * .86, .018)], -up, 20)
        for x, l in ((0, .16), (-half * .55, .11), (half * .55, .11)):                                                                 # fins at the back
            f = V(cx + x, 0, 0) + a + up * .12 + out * .018; P = [f, f + up * l, f + up * l * .45 - out * l * .7, f + up * l * .02 - out * l * .9]
            for s in (1, -1): K.face(('body', '2f3338'), [p + V(s * .004, 0, 0) for p in P], (s, 0, 0), 20)
    board(-.62, .235, 'f4efe2', 'c8402c', '2f8f8a', (2, 5)); board(0, .25, 'eda63a', 'f6efdc', 'd4572a', (0, 1, 5, 6)); board(.62, .235, '3a93bb', 'f4efe2', 'f4efe2', (4,))
    return K

# ---------------------------------------------------------------- coin telescope
def telescope_coin():
    K = Kit(); D, G, R = ('body', '2c2a28'), ('body', 'b8893a'), ('body', 'a3361f'); ST, W, GL = ('body', '6b6f70'), ('body', 'e9e2cf'), ('body', '4f86a0'); n = 9
    turned(K, D, [(.23, 0), (.23, .034), (.205, .052), (.056, .085)], (0, 0), 12, 30)
    for k in range(4): a = 2 * pi * (k + .5) / 4; c = V(.165 * sin(a), .058, .165 * cos(a)); K.blob(ST, c, (.017, .017, .016), 5, 1, (0, 1, 0), 0, 90, 20)
    turned(K, D, [(.062, .07), (.052, 1.06), (.075, 1.08), (.075, 1.118)], (0, 0), 8, 40, caps=(0, 1))
    # coin box: body with a sloped roof, plate, slot, return cup
    z0, z1 = .03, .135; box = lambda key, c, s: K(*key).box(c, s)
    moulding(K, R, [(z1, .79), (z1, .99), (z0, 1.025), (z0, .79)], -.1, .1, 20); q = lambda key, x0, y0, x1, y1, z: K.face(key, [V(x0, y0, z), V(x1, y0, z), V(x1, y1, z), V(x0, y1, z)], (0, 0, 1), 20)
    q(W, -.08, .9, .08, .975, z1 + .002); q(D, -.066, .945, .03, .958, z1 + .004); q(D, -.066, .92, .066, .93, z1 + .004)
    box(G, (.045, .856, z1 + .004), (.05, .058, .012)); q(D, .041, .834, .049, .878, z1 + .0115); box(D, (-.04, .83, z1 + .008), (.07, .04, .02)); q(ST, -.066, .835, -.014, .845, z1 + .0185)
    # fork that carries the barrel
    p = V(0, 1.235, 0); d = unit(V(0, .19, 1)); u = np.cross(d, V(1, 0, 0)); at = lambda z: p + d * z
    for s in (1, -1): beam(K, D, (s * .02, 1.115, 0), (s * .085, 1.135, 0), .05, .022, side=(0, 0, 1), caps=(0, 0)); beam(K, D, (s * .085, 1.127, 0), (s * .085, 1.27, 0), .022, .05, side=(1, 0, 0), caps=(0, 1)); K.tube(ST, [(s * .09, 1.235, 0), (s * .112, 1.235, 0)], .024, 5, 30)
    def barrel(key, P, cap=False): K.tube(key, [at(z) for z, r in P], [r for z, r in P], n, 35, cap)
    barrel(G, [(-.2, .046), (-.05, .052), (-.045, .061), (.0, .062), (.24, .067)]); barrel(D, [(.226, .066), (.23, .08), (.345, .083), (.347, .071)])
    c = at(.3478); K.face(GL, [c + .0745 * (cos(2 * pi * k / n) * V(1, 0, 0) + sin(2 * pi * k / n) * u) for k in range(n)], d, 20)
    K.tube(D, [at(-.195), at(-.21), at(-.29), at(-.345)], [.05, .036, .034, .05], 7, 35); c = at(-.3465); K.face(GL, [c + .03 * (cos(2 * pi * k / 8) * V(1, 0, 0) + sin(2 * pi * k / 8) * u) for k in range(8)][::2], -d, 20)
    for s in (1, -1): K.tube(D, [at(-.14) + V(s * .045, 0, 0), at(-.17) + V(s * .1, -.01, 0), at(-.25) + V(s * .115, -.02, 0)], [.012, .013, .017], 3, 60)                    # handles
    return K

if __name__ == '__main__':
    A = {'railing': railing, 'stool_red': stool_red, 'table_wood': table_wood}; ALL = [n + e for n in A for e in ('', '_mid')] + ['surfboard_rack', 'telescope_coin']
    for n in sys.argv[1:] or ALL:
        if n == 'surfboard_rack': outdoor.save_painted(surfboard_rack(), n)
        elif n == 'telescope_coin': snacks.save(telescope_coin(), n)
        else: save_plain(A[n.replace('_mid', '')](n.endswith('_mid')), n)
