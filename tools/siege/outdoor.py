"""Things that stand outside (#143): basketball hoop, folding chair, gift box, picnic table; low-poly. python3 tools/siege/outdoor.py [name ...]
The game paints `tint` (chair) and `body` / `ribbon` (gift box) itself, so nothing may depend on those colours. Faces are single-sided except on the picnic table."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import snacks
from festival import Kit, V, cos, mix, pi, read, sin, unit
from handheld import lin
DIR = snacks.DIR = os.path.join(os.path.dirname(__file__), '../../styles/taiwan/lowpoly/outdoor')

def save_painted(K, name):
    """vertex colours, one mesh per old node; keys of K are (part, '<hex>')"""
    path = f'{DIR}/{name}.glb'; old = read(path); blob, views, acc, meshes, nodes, tris, box = b'', [], [], [], [], 0, []
    def put(a, t, tgt, **k):
        nonlocal blob; d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt}); blob += d + b'\0' * (-len(d) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': a.size if t == 'SCALAR' else len(a), 'type': t, **k}); return len(acc) - 1
    for o in old['nodes']:
        if 'mesh' not in o: continue
        n = 0; vs, ix, cs = [], [], []
        for (part, c), m in K.m.items():
            if part != o['name'].split('_')[0]: continue
            v, i = m.build(); vs.append(v); ix.append(i.astype(np.uint16) + np.uint16(n)); cs.append(np.tile(np.array([*(round(x * 65535) for x in lin(c)), 65535], np.uint16), (len(v), 1))); n += len(v)
        v, i, c = np.concatenate(vs), np.concatenate(ix), np.concatenate(cs); p = v[:, :3]; box.extend([p.min(0), p.max(0)]); tris += len(i) // 3
        at = {'POSITION': put(p, 'VEC3', 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), 'NORMAL': put(v[:, 3:6], 'VEC3', 34962), 'COLOR_0': put(c, 'VEC4', 34962, normalized=True)}
        meshes.append({'primitives': [{'attributes': at, 'indices': put(i, 'SCALAR', 34963), 'material': 0}]}); nodes.append({'name': o['name'], 'mesh': len(nodes)})
    j = {'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/outdoor.py'}, 'scene': 0, 'scenes': [{'name': name, 'nodes': [len(nodes)]}], 'nodes': nodes + [{'name': name, 'children': list(range(len(nodes)))}], 'materials': old['materials'], 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {tris} tris, {os.path.getsize(path) / 1024:.1f} KB, from {np.min(box, 0).round(3)} to {np.max(box, 0).round(3)}')

def beam(K, key, a, b, w, h, side=(1, 0, 0), bevel=0, caps=(1, 1), bottom=True):
    """squared timber from a to b, w wide along `side`, h thick; bevel cuts the two long edges on top"""
    a, b = V(*a), V(*b); d = unit(b - a); s = unit(V(*side) - d * (V(*side) @ d)); t = np.cross(s, d); t = t if t[1] >= 0 else -t; w, h = w / 2, h / 2; c = bevel
    S = [(-w, -h), (w, -h), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c)] if c else [(-w, -h), (w, -h), (w, h), (-w, h)]; n = len(S); at = lambda p, q: p + s * q[0] + t * q[1]
    for i in range(n):
        p, q = S[i], S[(i + 1) % n]
        if i == 0 and not bottom: continue
        K.face(key, [at(a, p), at(b, p), at(b, q), at(a, q)], s * (p[0] + q[0]) / w + t * (p[1] + q[1]) / h, 20)
    for e, p, o in ((0, a, -d), (1, b, d)):
        if caps[e]: K.face(key, [at(p, q) for q in S], o, 20)

# ---------------------------------------------------------------- school-yard basketball hoop
def basketball_hoop():
    K = Kit(); IRON, WHITE, ORANGE, BLUE = '4a5058', 'f0f0ec', 'e0561f', '2f62a0'; F, B, R = ('frame', IRON), ('board', WHITE), ('rim', ORANGE); z0 = -.746
    beam(K, F, (0, .0125, z0 - .11), (0, .0125, z0 + .11), .28, .025, bottom=False)                                             # foot plate
    K.tube(F, [(0, .02, z0), (0, 3.4, z0)], [.08, .072], 8, 60, up=(0, 0, 1))
    for x, z in ((1, 0), (-1, 0), (0, 1)):                                                                                   # webs that stiffen the foot
        o = V(x, 0, z); s = V(z, 0, x) * .012; q = [V(0, .025, z0) + o * r + V(0, h, 0) for r, h in ((.07, 0), (.115 + .03 * abs(x), 0), (.07, .2))]
        for e in (1, -1): K.face(F, [p + s * e for p in q], s * e, 20)
        K.face(F, [q[1] + s, q[2] + s, q[2] - s, q[1] - s], o + V(0, .3, 0), 20)
    beam(K, F, (0, 3.2, z0), (0, 3.2, .25), .09, .1, caps=(0, 0)); beam(K, F, (0, 2.62, z0), (0, 3.16, -.12), .06, .06, caps=(0, 0))
    for y, h in ((3.3, 3.62), (3.14, 2.95)):
        for s in (1, -1): beam(K, F, (0, y, -.36), (s * .52, h, .245), .035, .035, caps=(0, 0))
        beam(K, F, (-.8, h, .262), (.8, h, .262), .045, .036, side=(0, 1, 0))
    beam(K, B, (-.9, 3.3, .305), (.9, 3.3, .305), .05, 1.05, side=(0, 0, 1))
    def lines(key, x0, x1, y0, y1, w, z):                                                                                      # painted rectangle
        P = lambda x, y: V(x, y, z); a, b = [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)], [P(x0 + w, y0 + w), P(x1 - w, y0 + w), P(x1 - w, y1 - w), P(x0 + w, y1 - w)]
        for i in range(4): K.face(key, [a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]], (0, 0, 1), 20)
    lines(('board', BLUE), -.9, .9, 2.775, 3.825, .06, .3325); lines(('board', ORANGE), -.3, .3, 3.05, 3.5, .05, .3325)
    c = V(0, 3.05, .58); K.ring(R, c, (0, 1, 0), .229, .0155, 12, 4)
    beam(K, R, (0, 2.98, .338), (0, 3.12, .338), .2, .02); beam(K, R, (0, 3.05, .345), (0, 3.05, .358), .16, .026, caps=(0, 0))
    for s in (1, -1): beam(K, R, (s * .05, 2.99, .345), (s * .1, 3.04, .385), .016, .016, caps=(0, 0))
    n = 8; rows = [(.226, 3.04), (.178, 2.905), (.148, 2.765), (.138, 2.625)]; at = lambda i, k: c * V(1, 0, 1) + V(rows[i][0] * sin(2 * pi * (k + i % 2 / 2) / n), rows[i][1], rows[i][0] * cos(2 * pi * (k + i % 2 / 2) / n))
    for i in range(3):                                                                                                         # knotted net, seen from both sides
        for k in range(n):
            for e in (0, 1):
                p, q = at(i, k), at(i + 1, k + e - 1 + i % 2); o = (p + q) / 2 - c; o[1] = 0; w = unit(np.cross(q - p, o)) * .0075
                for d in (1, -1): K.face(B, [p - w, p + w, q + w, q - w], o * d, 20)
    return K

# ---------------------------------------------------------------- steel folding chair
def folding_chair():
    K = Kit(); T, S, G = ('tint', 'c8302a'), ('body', 'b6bcc2'), ('body', '33363a'); X = .168
    side = lambda s: [V(s * X, .012, .168), V(s * X, .42, -.092), V(s * X, .5, -.128), V(s * X, .705, -.168), V(s * (X - .028), .729, -.173)]
    K.tube(S, side(-1) + side(1)[::-1], .0115, 6, 70, False, up=(0, 0, 1))                                                    # front legs and back in one bent tube
    for s in (1, -1):
        K.tube(S, [(s * .146, .012, -.172), (s * .146, .405, .118)], .0105, 6, 70, False)
        for x, z, d in ((X, .168, -.637), (.146, -.172, .738)): K.tube(G, [(s * x, .009, z - .003 * d), (s * x, .038, z + .026 * d)], [.0165, .015], 6, 60)                     # rubber feet
    for x, y, z in ((X, .115, .102), (.146, .1, -.107)): K.tube(S, [(-x, y, z), (x, y, z)], .008, 4, 70, False)
    # seat: pressed steel, dished, with a rounded front edge
    xs = [-.153, -.125, 0, .125, .153]; zs = [(-.118, .428), (-.09, .434), (.13, .434), (.17, .43), (.186, .414)]
    top = [[V(x * (.93 if j == 4 else 1), y + (-.006 if abs(x) > .15 else 0) - (.007 if x == 0 and j in (1, 2) else 0), z) for x in xs] for j, (z, y) in enumerate(zs)]
    K.sheet(T, top, (0, 0, .03), 40); down = V(0, -.022, 0); e = [r[0] for r in top] + top[-1][1:-1] + [r[-1] for r in top[::-1]] + top[0][1:-1][::-1]
    for a, b in zip(e, e[1:] + e[:1]):
        K.face(T, [a, b, b + down, a + down], (a + b) / 2 - V(0, a[1], .03), 40)
    K.face(T, [p + down for p in e], (0, -1, 0), 20)
    # back rest: one curved plate held between the tubes
    A = [i / 4 * 2 - 1 for i in range(5)]; f = lambda a, y, o: V(a * .16, y - .012 * a * a * (1 if y > .6 else -1), np.interp(y, [.5, .705], [-.128, -.168]) - .017 * (1 - a * a) + o)
    P = [[f(a, y, .006) for a in A] for y in (.545, .7)]; Q = [[f(a, y, -.006) for a in A] for y in (.545, .7)]
    K.sheet(T, P, (0, .62, -1), 50); K.sheet(T, Q, (0, .62, 1), 50)
    for r, o in ((0, -1), (1, 1)):
        for i in range(4): K.face(T, [P[r][i], P[r][i + 1], Q[r][i + 1], Q[r][i]], (0, o, 0), 40)
    return K

# ---------------------------------------------------------------- present with a lid and a bow
def gift_box():
    K = Kit(); B, R, IN = ('body', 'c23026'), ('ribbon', 'f2d049'), ('ribbon', 'd2a92e'); H, L, w = .47, .5, .08; quad = lambda key, P, o: K.face(key, [V(*p) for p in P], o, 20)
    turn = lambda k, x, y, z: [(x, y, z), (z, y, -x), (-x, y, -z), (-z, y, x)][k]
    for k in range(4):
        T = lambda *P: [turn(k, *p) for p in P]; o = V(*turn(k, 0, 0, 1)); s = V(*turn(k, 1, 0, 0))
        quad(B, T((-H, .008, H), (H, .008, H), (H, .8, H), (-H, .8, H)), o); quad(B, T((-L, .76, L), (L, .76, L), (L, .99, L), (-L, .99, L)), o)
        quad(B, T((-L, .76, L), (L, .76, L), (H, .76, H), (-H, .76, H)), (0, -1, 0)); quad(B, T((-L, .99, L), (L, .99, L), (L - .018, 1.008, L - .018), (.018 - L, 1.008, L - .018)), o + V(0, 1, 0))
        def band(P, n):                                                                                                    # ribbon: outer face and its two thin edges
            for (y, z), (h, q) in zip(P, P[1:]):
                quad(R, T((-w, y, z), (w, y, z), (w, h, q), (-w, h, q)), o * n[0] + V(0, n[1], 0)); d = [.012 * n[0], .012 * n[1]]
                for e in (1, -1): quad(R, T((e * w, y, z), (e * w, h, q), (e * w, h - d[1], q - d[0]), (e * w, y - d[1], z - d[0])), s * e)
        band([(0, H + .009), (.765, H + .009)], (1, 0)); band([(.755, L + .008), (1.016, L + .008)], (1, 0)); band([(1.016, L + .008), (1.016, 0 if k % 2 else w)], (0, 1))
    quad(B, [(-L + .018, 1.008, L - .018), (L - .018, 1.008, L - .018), (L - .018, 1.008, .018 - L), (.018 - L, 1.008, .018 - L)], (0, 1, 0)); quad(B, [(-H, .008, H), (H, .008, H), (H, .008, -H), (-H, .008, -H)], (0, -1, 0))
    def loop(a, L, h, W):                                                                                                     # one loop of the bow, with its inside
        d, s = V(cos(a), 0, sin(a)), V(-sin(a), 0, cos(a)); C = [(.02, .06, .3), (.4, .8, .75), (.78, 1, 1), (1, .62, 1), (.84, .14, .9), (.4, .02, .65), (.02, .02, .3)]
        P = [[d * L * x + V(0, 1.016 + h * y, 0) + s * W * u * e for e in (-1, 1)] for x, y, u in C]; m = d * L * .6 + V(0, 1.016 + h * .45, 0)
        for p, q in zip(P, P[1:]): f = [p[0], p[1], q[1], q[0]]; o = sum(f) / 4 - m; K.face(R, f, o, 60); K.face(IN, f, -o, 60)
    for a, l, h, W in ((pi / 4, .34, .178, .1), (pi * 5 / 4, .34, .178, .1), (pi * 3 / 4, .25, .15, .08), (pi * 7 / 4, .25, .15, .08)): loop(a, l, h, W)
    for a in (.42, pi + .42):                                                                                                    # two tails with a swallow cut
        d, s = V(cos(a), 0, sin(a)), V(-sin(a), 0, cos(a)); at = lambda x, y, e: d * x + s * e * .062 + V(0, 1.02 + y, 0)
        K.face(R, [at(.04, .05, -.5), at(.04, .05, .5), at(.2, .035, .9), at(.2, .035, -.9)], (0, 1, 0), 60); K.face(R, [at(.2, .035, -.9), at(.2, .035, .9), at(.41, .004, 1), at(.35, .008, 0), at(.41, .004, -1)][0:4], (0, 1, 0), 60); K.face(R, [at(.2, .035, -.9), at(.35, .008, 0), at(.41, .004, -1)], (0, 1, 0), 60)
    K.blob(R, (0, 1.095, 0), (.072, .066, .062), 6, 3, (0, 1, 0), 0, 180, 80)
    return K

# ---------------------------------------------------------------- picnic table with benches
def picnic_table():
    K = Kit(); W = lambda c: ('body', c); TOP, SEAT, LEG = ['8d6640', '7f5a37', '97704a', '86603b', '926b45'], ['745334', '6a4a2d', '6e4e30', '785737'], '5e4228'
    for i, c in enumerate(TOP): z = (i - 2) * .163; d = (.0, .012, .004, .014, .002)[i]; beam(K, W(c), (-.9 + d, .75, z), (.9 - d * .6, .75, z), .148, .06, (0, 0, 1), .01)
    for i, c in enumerate(SEAT): z = (-.6975, -.5425, .5425, .6975)[i]; d = (0, .012, .009, 0)[i]; beam(K, W(c), (-.9 + d, .445, z), (.9 - d, .445, z), .145, .05, (0, 0, 1), .01)
    def leg(x, s):                                                                                                             # splayed, sawn level at the ground
        Q = [(x + a * .03, y, s * (z + b * .064)) for y, z in ((0, .62), (.715, .2)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; c = V(x, .3575, s * .41)
        for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (0, 1, 2, 3)): P = [V(*Q[i]) for i in f]; K.face(W(LEG), P, sum(P) / 4 - c, 20)
    for x in (-.66, .66):
        o = x / abs(x)
        for s in (1, -1): leg(x, s)
        beam(K, W('654830'), (x + o * .055, .375, -.75), (x + o * .055, .375, .75), .05, .09); beam(K, W('654830'), (x + o * .055, .68, -.37), (x + o * .055, .68, .37), .05, .08)
        beam(K, W(LEG), (x - o * .02, .385, 0), (o * .2, .72, 0), .07, .045, side=(0, 0, 1), caps=(0, 0))                         # brace to the middle of the top
        for s in (1, -1):                                                                                                    # bolt heads where leg and rail cross
            for y in (.375, .68): z = s * mix(.62, .2, (y + .02) / .73); K.face(W('2f2a26'), [V(x + o * .0815, y + .016 * sin(a), z + .016 * cos(a)) for a in [pi / 3 * q for q in range(6)]], (o, 0, 0), 20)
    beam(K, W(LEG), (-.12, .705, 0), (.12, .705, 0), .1, .04, side=(0, 0, 1))
    return K

if __name__ == '__main__':
    A = dict(basketball_hoop=basketball_hoop, folding_chair=folding_chair, gift_box=gift_box, picnic_table=picnic_table)
    for n in sys.argv[1:] or A: (save_painted if n in ('gift_box', 'picnic_table') else snacks.save)(A[n](), n)
