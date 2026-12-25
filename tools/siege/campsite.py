"""Two tents and the stone-legged bench (#162), low-poly. python3 tools/siege/campsite.py [name ...]
The game paints `tint` itself, so everything that must keep its colour (door, ropes, poles, floor) is in `body`. The bench keeps its two pictures; uv is worked out from the position."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import outdoor
from festival import Kit, V, cos, mix, pi, read, sin, unit
from outdoor import DIR, beam
T, B = ('tint', 'd9662b'), lambda c: ('body', c)
CREAM, CUFF, LINER, FLOOR, POLE, ROPE, MESH, STEEL = 'e6dcc6', 'c9b994', '8f7f68', '4a443c', 'a87a48', 'efe6cc', '2e3338', '8d9499'

def line(K, a, b, w=.008):
    """rope: three-sided, no ends"""
    K.tube(B(ROPE), [a, b], w, 3, 80, False)
def peg(K, x, z, s):
    """bent steel peg leaning away from the tent"""
    K.tube(B(STEEL), [(x - s * .012, 0, z), (x + s * .02, .085, z)], .013, 3, 60)
def rolled(K, a, b, r, ties):
    """door flap rolled up along its edge and held by two ties"""
    K.tube(B(CREAM), [a, mix(a, b, .5), b], [r, r * 1.1, r * .8], 5, 70)
    for t in ties: d = unit(b - a) * .014; c = mix(a, b, t); K.tube(B(CUFF), [c - d, c + d], r * 1.22, 5, 70, False)
def bag(K, x, z0, z1, c, inner):
    """sleeping bag with a turned-back top and a pillow"""
    S = [(-.23, .03), (-.2, .13), (0, .165), (.2, .13), (.23, .03)]; m = z1 - .3
    R = [[V(x + p * k, y * h + .01, z) for p, y in S] for z, k, h in ((z0, .8, .75), (z0 + .12, .92, 1), (m, 1, 1), (m, 1.05, 1.12), (m + .14, 1.05, 1.08))]
    K.sheet(B(c), R[:3], (x, -.2, mix(z0, m, .5)), 50); K.sheet(B(inner), R[3:], (x, -.2, m), 50); K.face(B(c), R[0], (0, 0, -1)); K.face(B(inner), R[3], (0, 0, -1)); K.face(B(inner), R[4], (0, 0, 1))
    P = [[V(x + p, y, z) for p, y in ((-.2, .02), (-.16, .13), (.16, .13), (.2, .02))] for z in (m + .15, m + .3)]
    K.sheet(B(CREAM), P, (x, -.1, m + .22), 50); K.face(B(CREAM), P[1], (0, 0, 1)); K.face(B(CREAM), P[0], (0, 0, -1))

# ---------------------------------------------------------------- ridge tent on two pairs of crossed poles
def tent():
    K = Kit(); H, W, F, R = 1.5, 1.1, .98, -1.02; zs = [R, -.4, .36, F]; hs = [0, .45, 1]
    def at(s, z, h, d=0):                                                                                                      # cloth hangs between the pole pairs: the ridge drops, the sides draw in
        u = (z - R) / (F - R); q = 4 * u * (1 - u); y = h * (H - .06 * q)
        return V(s * (W * (1 - h) - .05 * q * sin(pi * h) - d * (h < 1)), y - d * 1.8 * (h == 1), z)
    for s in (1, -1):
        K.sheet(T, [[at(s, z, h) for h in hs] for z in zs], (0, .3, 0), 40)
        K.sheet(B(LINER), [[at(s, z, h, .035) for h in hs] for z in (R + .01, *zs[1:3], F - .01)], (s * 9, 6, 0), 40)
        K.sheet(B(CUFF), [[at(s, z, h) + V(s * .006, .003, 0) for h in (0, .055)] for z in zs], (0, .0, 0), 40)              # hem
        K.sheet(B(CREAM), [[at(s, z, 1) + V(0, .008, 0), at(s, z, .955) + V(s * .008, .006, 0)] for z in zs], (0, .3, 0), 40)    # ridge tape
    K.face(B(FLOOR), [V(-W + .02, .012, F - .02), V(W - .02, .012, F - .02), V(W - .02, .012, R + .02), V(.02 - W, .012, R + .02)], (0, 1, 0))
    # front: two cream wings, the door between them is open and rolled to the sides
    D, top = .52, 1.2; z = F - .004; edge = lambda s, t, o=0: V(s * D * (1 - t) ** .8, .0 + top * t, z + o); ts = [0, .5, 1]
    for s in (1, -1):
        for a, b in zip(ts, ts[1:]): K.face(B(CREAM), [edge(s, a), at(s, z, a * top / H), at(s, z, b * top / H), edge(s, b)], (0, 0, 1), 20); K.face(B(LINER), [edge(s, a, -.01), at(s, z - .01, a * top / H, .01), at(s, z - .01, b * top / H, .01), edge(s, b, -.01)], (0, 0, -1), 20)
        rolled(K, edge(s, .04, .02) + V(s * .02, 0, 0), edge(s, .93, .02) + V(s * .012, 0, 0), .046, (.55,))
    K.face(B(CREAM), [at(1, z, top / H), at(1, z, 1), at(-1, z, top / H)], (0, 0, 1), 20)
    # back: closed, with a small meshed vent under a hood
    for q in ((-1, 0), (0, 1)): K.face(T, [V(q[0] * W, 0, R), V(q[1] * W, 0, R), V(0, H, R)], (0, 0, -1), 20)
    K.face(B(LINER), [V(-W, 0, R + .012), V(W, 0, R + .012), V(0, H - .02, R + .012)], (0, 0, 1), 20)
    K.face(B(CREAM), [V(-.23, .8, R - .006), V(.23, .8, R - .006), V(0, 1.13, R - .006)], (0, 0, -1), 20); K.face(B(MESH), [V(-.17, .83, R - .01), V(.17, .83, R - .01), V(0, 1.075, R - .01)], (0, 0, -1), 20)
    # crossed poles outside the cloth at both ends
    for z, e in ((F, 1), (R, -1)):
        for s in (1, -1): o = e * (.03 if s > 0 else .062); K.tube(B(POLE), [(s * (W + .03), 0, z + o), (-s * .075, 1.62, z + o)], [.02, .016], 5, 60)
        K.tube(B(ROPE), [(0, 1.485, z + e * .046), (0, 1.55, z + e * .046)], .046, 5, 70)
    # side guys from tabs half way up
    for s in (1, -1):
        for z in zs[1:3]: a = at(s, z, .45); K.face(B(CUFF), [a + V(s * .006, -.05, -.05), a + V(s * .006, -.05, .05), a + V(-s * .03, .06, 0)], (s, .7, 0), 20); line(K, a, (s * 1.205, .06, z * 1.18)); peg(K, s * 1.2, z * 1.18, s)
    bag(K, .42, -.75, .5, '3b6a8c', 'd9c08a')
    return K

# ---------------------------------------------------------------- wall tent with a porch
def tent_large():
    K = Kit(); H, E, X, W, F, R = 1.62, .84, 1.1, 1.06, .5, -1.17; zs = [R, -.62, -.06, F]
    def roof(s, z, t, d=0): u = min(1, max(0, (z - R) / (F - R))); q = 4 * u * (1 - u); return V(s * X * t, mix(H, E, t) - .05 * q * (1 - t * .4) - .035 * sin(pi * t) - d, z)
    wall = lambda s, z, y, d=0: V(s * (W - d), y, z); ZR = [R - .04, *zs[1:3], F + .02]
    for s in (1, -1):
        K.sheet(T, [[roof(s, z, t) for t in (0, .5, 1)] for z in ZR], (0, -1, 0), 40)
        K.sheet(B(LINER), [[roof(s, z, t, .04) for t in (0, .5, 1)] for z in (R + .01, *zs[1:3], F - .01)], (s * 3, 9, 0), 40)
        K.sheet(B(CREAM), [[roof(s, z, 0) + V(0, .008, 0), roof(s, z, .06) + V(0, .01, 0)] for z in ZR], (0, -1, 0), 40)
        # scalloped valance along the eave
        n = 5
        for i in range(n):
            a, b = mix(ZR[0], ZR[3], i / n), mix(ZR[0], ZR[3], (i + 1) / n); p, q = roof(s, a, 1), roof(s, b, 1); K.face(B(CREAM), [p, q, q - V(0, .06, .0), (p + q) / 2 - V(0, .115, 0), p - V(0, .06, 0)], (s, 0, 0), 20)
        # side wall with a meshed window, its blind rolled up above it
        K.face(T, [wall(s, R, 0), wall(s, F, 0), wall(s, F, .86), wall(s, R, .86)], (s, 0, 0), 20); K.face(B(LINER), [wall(s, R, 0, .012), wall(s, F, 0, .012), wall(s, F, .84, .012), wall(s, R, .84, .012)], (-s, 0, 0), 20)
        K.face(B(CUFF), [wall(s, R, 0, -.006), wall(s, F, 0, -.006), wall(s, F, .075, -.006), wall(s, R, .075, -.006)], (s, 0, 0), 20)
        c = -.335; f = lambda a, y0, y1, o: [wall(s, c - a, y0, -o), wall(s, c + a, y0, -o), wall(s, c + a, y1, -o), wall(s, c - a, y1, -o)]
        K.face(B(CREAM), f(.36, .25, .66, .007), (s, 0, 0), 20); K.face(B(MESH), f(.32, .29, .62, .011), (s, 0, 0), 20)
        K.face(B(CREAM), f(.014, .29, .62, .015), (s, 0, 0), 20); K.tube(B(CREAM), [wall(s, c - .35, .645, -.03), wall(s, c + .35, .645, -.03)], .028, 4, 70)
    K.face(B(FLOOR), [V(-W, .012, F), V(W, .012, F), V(W, .012, R), V(-W, .012, R)], (0, 1, 0))
    # ends: back closed with a window, front open with the wings tied back
    sk = lambda z: [V(-W, 0, z), V(W, 0, z), V(W, .85, z), V(.55, 1.18, z), V(0, H - .015, z), V(-.55, 1.18, z), V(-W, .85, z)]
   
    for c, z, o in ((T, R, -1), (B(LINER), R + .012, 1)):
        q = sk(z); K.face(c, [q[i] for i in (0, 1, 2, 6)], (0, 0, o), 20); K.face(c, [q[i] for i in (2, 3, 5, 6)], (0, 0, o), 20); K.face(c, q[3:6], (0, 0, o), 20)
    g = lambda a, y0, y1, o: [V(-a, y0, R - o), V(a, y0, R - o), V(a, y1, R - o), V(-a, y1, R - o)]
    K.face(B(CREAM), g(.4, .5, .96, .006), (0, 0, -1), 20); K.face(B(MESH), g(.36, .54, .92, .01), (0, 0, -1), 20); K.face(B(CREAM), g(.014, .54, .92, .014), (0, 0, -1), 20); K.tube(B(CREAM), [(-.39, .95, R - .03), (.39, .95, R - .03)], .03, 5, 70); K.face(B(CUFF), g(W, 0, .075, .005), (0, 0, -1), 20)
    top = 1.22; D = [(.62, 0), (.7, .5), (.5, .95), (0, top)]; O = [(W, 0), (W, .85), (.55, 1.18), (0, H - .015)]                                     # door edge, outer edge
    for s in (1, -1):
        for i in range(3):
            for o, c, e in ((0, CREAM, 1), (-.012, LINER, -1)): K.face(B(c), [V(s * D[i][0], D[i][1], F + o), V(s * O[i][0], O[i][1], F + o), V(s * O[i + 1][0], O[i + 1][1], F + o), V(s * D[i + 1][0], D[i + 1][1], F + o)], (0, 0, e), 20)
        P = [V(s * x, y, F + .03) for x, y in ((.62, .015), (.71, .5), (.5, .96), (.12, 1.17))]; K.tube(B(CREAM), P, [.075, .04, .055, .03], 5, 70); K.tube(B(CUFF), [P[1] - V(0, .02, 0), P[1] + V(0, .02, 0)], .056, 5, 70, False)
        # porch: one sheet let out from the ridge line, on two poles
        for a, b in ((0, .5), (.5, 1)):
            Q = lambda t, z: V(s * mix(X, 1.02, z) * t, mix(roof(1, F, t)[1], mix(1.4, 1.2, t), z) - .05 * sin(pi * z) + .012, mix(F - .02, 1.15, z)); K.sheet(T, [[Q(t, z) for t in (a, b)] for z in (0, .5, 1)], (0, -2, .8), 40)
        for i in range(3):
            p, q = Q(i / 3, 1), Q((i + 1) / 3, 1); K.face(B(CREAM), [p, q, q - V(0, .06, 0), (p + q) / 2 - V(0, .115, 0), p - V(0, .06, 0)], (0, 0, 1), 20)
        K.tube(B(POLE), [(s * 1.0, 0, 1.13), (s * 1.0, 1.25, 1.13)], [.022, .018], 5, 60)
        line(K, (s * 1.0, 1.22, 1.13), (s * 1.29, .05, 1.2)); peg(K, s * 1.285, 1.2, s)
        for z in (-1.0, .3): line(K, roof(s, z, 1), (s * 1.3, .05, z)); peg(K, s * 1.295, z, s)
    K.tube(B(POLE), [(0, H - .08, R - .05), (0, H + .075, R - .05)], .02, 5, 60)
    K.tube(B(POLE), [(0, 0, R + .06), (0, H - .03, R + .06)], .022, 4, 60, False); bag(K, .55, -.98, .3, '3b6a8c', 'd9c08a'); bag(K, -.55, -.98, .3, '9a4438', 'd9c08a')
    return K

# ---------------------------------------------------------------- bench: stone trestles, oak slats
def bench_stone(far=False):
    K = Kit(); S = ('stone', ''); w = [0]
    def slat(a, b, W, h, side, bevel=.008, grain='x'): w[0] += 1; beam(K, ('wood', (grain, w[0] * .37)), a, b, W, h, side, 0 if far else bevel)
    z0 = .01                                                                                                                  # stone stands from -.19 to .21
    prof = [(0, .2), (.045, .2), (.065, .172), (.12, .142), (.2, .128), (.285, .145), (.335, .178), (.35, .2), (.41, .2)] if not far else [(0, .2), (.05, .2), (.12, .14), (.28, .14), (.35, .2), (.41, .2)]
    half = lambda y: float(np.interp(y, [0, .045, .07, .345, .36, .41], [.07, .07, .056, .052, .066, .066]))
    for s in (1, -1):                                                                                                          # trestle: scooped front and back, plinth and cap a little wider
        b = .014; C8 = [(-1, 1, b, 0), (1, 1, -b, 0), (1, 1, 0, -b), (1, -1, 0, b), (1, -1, -b, 0), (-1, -1, b, 0), (-1, -1, 0, b), (-1, 1, 0, -b)] if not far else [(-1, 1, 0, 0), (1, 1, 0, 0), (1, -1, 0, 0), (-1, -1, 0, 0)]; n = len(C8)
        R = [[V(s * .6 + p * half(y) + e, y, z0 + q * d + f) for p, q, e, f in C8] for y, d in prof]
        for (A, C) in zip(R, R[1:]):
            for i in range(n): k = (i + 1) % n; o = A[i] + A[k] - A[0] - A[n // 2] + C[i] + C[k] - C[0] - C[n // 2]; o[1] = 0; K.face(S, [A[i], A[k], C[k], C[i]], o, 35)
        K.face(S, R[-1], (0, 1, 0), 20)
        if not far:                                                                                                           # the stretcher comes through and is wedged
            beam(K, S, (s * .65, .205, z0), (s * .67, .205, z0), .062, .075, (0, 0, 1), .01, caps=(s < 0, s > 0)) if s > 0 else beam(K, S, (s * .67, .205, z0), (s * .65, .205, z0), .062, .075, (0, 0, 1), .01, caps=(1, 0))
    beam(K, S, (-.56, .205, z0), (.56, .205, z0), .062, .075, (0, 0, 1), 0 if far else .01, caps=(0, 0))
    # seat: four slats in a shallow dip, front one rounded over
    for z, y, tilt in ((.17, .448, -.1), (.062, .443, 0), (-.046, .445, .05), (-.142, .452, .1)): W = .092 if z > 0 else .09 if z > -.1 else .074; slat((-.75, y, z), (.75, y, z), W, .056, (0, tilt, 1), .012)
    # raked posts behind the back slats, tenoned through the seat
    zb = lambda y: mix(-.135, -.196, (y - .41) / .48)
    for x in (-.59, .59):
        w[0] += 1; k = ('wood', ('y', w[0] * .37)); L = [(.415, .022), (.62, .022), (.875, .016)] if not far else [(.44, .022), (.875, .017)]
        R = [[V(x + p * .032, y, min(-.02, zb(y) + q * d) - (.012 if y < .5 else 0)) for p, q in ((-1, 1), (1, 1), (1, -1), (-1, -1))] for y, d in L]
        for A, C in zip(R, R[1:]):
            for i in range(4): j = (i + 1) % 4; K.face(k, [A[i], A[j], C[j], C[i]], [(0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0)][i], 20)
        K.face(k, R[-1], (0, 1, 0), 20)
    for y, h in ((.61, .07), (.715, .07)): slat((-.7, y, zb(y) + .036), (.7, y, zb(y) + .036), .028, h, (0, .127, 1), .007)
    # crest rail, higher in the middle
    w[0] += 1; k = ('wood', ('x', w[0] * .37)); xs = [-.72, -.45, 0, .45, .72] if not far else [-.72, -.4, .4, .72]; up = lambda x: .862 + .03 * cos(pi / 2 * min(1, abs(x) / .72)) if not far else (.89 if abs(x) < .5 else .862); c = zb(.84) + .036
    for (a, b) in zip(xs, xs[1:]):
        P = lambda x: [V(x, .785, c + .018), V(x, up(x), c + .006), V(x, up(x), c - .022), V(x, .785, c - .012)]; A, C = P(a), P(b)
        for i, o in enumerate(((0, .1, 1), (0, 1, 0), (0, 0, -1), (0, -1, 0))): j = (i + 1) % 4; K.face(k, [A[i], C[i], C[j], A[j]], o, 35)
    for x, o in ((xs[0], -1), (xs[-1], 1)): K.face(k, P(x), (o, 0, 0), 20)
    return K

def save_grain(K, name):
    """one mesh per old node with its old material and pictures; stone keys (node, ''), wood keys (node, (grain axis, shift))"""
    path = f'{DIR}/{name}.glb'; old = read(path); raw = open(path, 'rb').read(); body = raw[28 + struct.unpack('<I', raw[12:16])[0]:]; blob, views, acc, meshes, tris, box = b'', [], [], [], 0, []
    def view(d, **k):
        nonlocal blob; views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), **k}); blob += d + b'\0' * (-len(d) % 4); return len(views) - 1
    def put(a, t, tgt, **k): acc.append({'bufferView': view(a.tobytes(), target=tgt), 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': a.size if t == 'SCALAR' else len(a), 'type': t, **k}); return len(acc) - 1
    for o in old['nodes']:
        m = old['meshes'][o['mesh']]; vs, us, ix, n = [], [], [], 0
        for (part, g), q in K.m.items():
            if part != o['name']: continue
            v, i = q.build(); x, y, z = v[:, :3].T; d = np.abs(v[:, 3:6]).argmax(1)
            if g: a, c, t = (x, np.where(d == 1, z, y), g[1]) if g[0] == 'x' else (y, np.where(d == 0, z, x), g[1]); uv = np.stack([2 * c + t, a + t * 1.7], 1)
            else: uv = np.stack([1.5 * np.where(d == 0, z, x), 2 - 1.5 * np.where(d == 1, z, y)], 1)
            vs.append(v); us.append(uv); ix.append(i.astype(np.uint16) + np.uint16(n)); n += len(v)
        v, u, i = np.concatenate(vs), np.concatenate(us).astype(np.float32), np.concatenate(ix); p = v[:, :3]; tris += len(i) // 3; box += [p.min(0), p.max(0)]
        at = {'POSITION': put(p, 'VEC3', 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), 'NORMAL': put(v[:, 3:6], 'VEC3', 34962), 'TEXCOORD_0': put(u, 'VEC2', 34962)}
        meshes.append({**m, 'primitives': [{'attributes': at, 'indices': put(i, 'SCALAR', 34963), 'material': m['primitives'][0]['material']}]})
    for g in old.get('images', []): w = old['bufferViews'][g['bufferView']]; g['bufferView'] = view(body[w.get('byteOffset', 0):][:w['byteLength']])
    j = {**old, 'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/campsite.py'}, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {tris} tris, {os.path.getsize(path) / 1024:.1f} KB, from {np.min(box, 0).round(3)} to {np.max(box, 0).round(3)}')

if __name__ == '__main__':
    for n in sys.argv[1:] or ('tent', 'tent_large', 'bench_stone', 'bench_stone_mid'):
        if n.startswith('tent'): outdoor.save_painted({'tent': tent, 'tent_large': tent_large}[n](), n)
        else: save_grain(bench_stone(n.endswith('_mid')), n)
