"""Four original townspeople in 1940s clothes on the shared 15-bone rig, with its Idle, Walk, Run and Fear clips.
Faces, hands and clips come from styles/three-kingdoms-lowpoly (ours, CC0); clothes and things carried are made here."""
import json, math, os, struct
import bpy, numpy as np
from kit import Model, Writer, lin, material, rot
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/three-kingdoms-lowpoly')
FMT = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; DIM = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def load(f):
    b = open(os.path.join(SRC, f), 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]
    def get(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = np.dtype(FMT[a['componentType']]); d = DIM[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); s = v.get('byteStride', t.itemsize * d)
        return np.ndarray((a['count'], d), t, B, o, (s, t.itemsize)).copy()
    return j, get
def piece(f, mat, keep=lambda p: True, ratio=.3, paint=None):
    """triangles of one material: (points, colours, bone names), thinned"""
    j, get = load(f); names = [j['nodes'][i]['name'] for i in j['skins'][0]['joints']]; out = []
    for m in j['meshes']:
        for p in m['primitives']:
            if j['materials'][p['material']]['name'] != mat: continue
            A = p['attributes']; P, C, J, W = [get(A[k]) for k in ('POSITION', 'COLOR_0', 'JOINTS_0', 'WEIGHTS_0')]; I = get(p['indices']).reshape(-1, 3)
            bone = J[np.arange(len(J)), W.argmax(1)]; key = {}; V, vid = [], []
            for q in P:
                k = tuple(np.round(q, 5)); 
                if k not in key: key[k] = len(V); V.append(q)
                vid.append(key[k])
            F = [(tuple(vid[i] for i in t), C[t].mean(0), int(bone[t[0]])) for t in I if keep(P[t].mean(0)) and len({vid[i] for i in t}) == 3]
            me = bpy.data.meshes.new('x'); me.from_pydata([tuple(map(float, v)) for v in V], [], [f[0] for f in F])
            groups = sorted({tuple(np.round(f[1], 3)) + (f[2],) for f in F}); gi = {g: i for i, g in enumerate(groups)}
            for i, g in enumerate(groups): me.materials.append(bpy.data.materials.new('m'))
            for i, f in enumerate(F): me.polygons[i].material_index = gi[tuple(np.round(f[1], 3)) + (f[2],)]
            o = bpy.data.objects.new('x', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o
            if ratio < 1: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = ratio; d.delimit = {'MATERIAL'}
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
            for t in e.loop_triangles: g = groups[e.polygons[t.polygon_index].material_index]; c = np.array(g[:3]); out.append(([np.array(e.vertices[v].co) for v in t.vertices], paint(c) if paint else c, names[g[3]]))
            bpy.data.objects.remove(o)
    return out

class Person(Model):
    def __init__(s, seed): super().__init__(0, seed); s.w = {}
    def wear(s, node, weight):
        """weight(point) -> {bone: share} for what is drawn next"""
        s.part(node); s.w[node] = weight; return s
    def add(s, node, tris):
        by = {}
        for P, c, b in tris: by.setdefault(b, []).append((P, c))
        for b, L in by.items():
            s.wear(f'{node}_{b}', lambda p, b=b: {b: 1})
            for P, c in L: s.poly(P, c, 35)
def ramp(v, a, b): t = min(1, max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t)
def leg(sd): return lambda p: {'Foot.' + sd: 1 - (k := ramp(p[1], .06, .13)), 'Shin.' + sd: k * (1 - (t := ramp(p[1], .36, .54))), 'Thigh.' + sd: k * t * (1 - (r := ramp(p[1], .8, .95))), 'Root': k * t * r}
def arm(sd): return lambda p: {'Forearm.' + sd: 1 - (t := ramp(p[1], 1.1, 1.22)), 'UpperArm.' + sd: t * (1 - (r := ramp(p[1], 1.36, 1.47) * ramp(-abs(p[0]), -.27, -.17))), 'Chest': t * r}
def body(p): s = 'L' if p[0] < 0 else 'R'; t = ramp(p[1], .86, 1.04); k = (1 - ramp(p[1], .7, .92)) * ramp(abs(p[0]), .0, .1) * .85; return {'Chest': t, 'Root': (1 - t) * (1 - k), 'Thigh.' + s: (1 - t) * k}
only = lambda b: lambda p: {b: 1}
def ell(m, rows, n, c=0, crease=45):
    """rows of (y, half width x, half depth z, colour[, z shift]); body tube, open at both ends"""
    R = [[(rx * math.sin(a), y, rz * math.cos(a) + (z[0] if z else 0)) for a in [6.2832 * (j + .5) / n for j in range(n)]] for y, rx, rz, _, *z in rows]; C = [m.vary(r[3], .03) for r in rows]
    for i in range(len(R) - 1):
        for j in range(n): k = (j + 1) % n; m.poly([R[i][j], R[i][k], R[i + 1][k], R[i + 1][j]], [C[i], C[i], C[i + 1], C[i + 1]], crease)

def dress(m, top, trousers, trim, shoe, gaiter=None, loose=1., hem=.8, sleeve=.95, sock='#b9b2a2', legs=.12):
    for sd, s in (('L', -1), ('R', 1)):
        x = s * .115; m.wear('leg' + sd, leg(sd)); T = lin(trousers); L = lambda y, r, z=0: ((x * (1 + (y > .7) * .0), y, z), r)
        g = lin(gaiter) if gaiter else T
        P = [L(legs, .062), L(max(.2, legs + .05), .073 * (loose if not gaiter else 1)), L(.36, .079 * (loose if not gaiter else 1)), L(.47, .088 * loose, .008), L(.66, .097 * loose), L(.84, .096), L(.95, .075)]; Q = [T * .85, g, g, T * .93, T, T, T] if gaiter else [T * .7, T * .92, T * .96, T, T, T, T]
        m.tube([p for p, _ in P], [r for _, r in P], 9, Q, crease=50, caps=False)
        if gaiter:
            for y in (.18, .24, .30, .36): m.tube([(x + .079 * math.cos(a), y + .02 * a / 6.28, .079 * math.sin(a)) for a in np.linspace(0, 6.2832, 9)], .006, 3, g * .72, caps=False)
        m.wear('sock' + sd, only('Shin.' + sd)); m.tube([(x, legs + .06, 0), (x, .075, 0)], [.05, .043], 7, sock, crease=60)
        m.wear('foot' + sd, only('Foot.' + sd)); m.blob((x, .08, .0), .052, shoe, 1, .02, crease=45); m.blob((x, .055, .045), .1, shoe, 1, .02, (.62, .55, 1.3), 45, flat=.004); m.box((x, .012, .045), (.115, .024, .25), lin(shoe) * .5)
        m.wear('arm' + sd, arm(sd)); c = lin(top); A = [((s * .15, 1.425, 0), .045), ((s * .2, 1.395, 0), .066), ((s * .234, 1.3, 0), .068), ((s * .247, 1.17, .0), .064), ((s * .25, 1.05, .004), .06), ((s * .251, sleeve, .006), .056)]
        m.tube([p for p, _ in A], [r * (loose * .5 + .5) for _, r in A], 8, [c, c, c, c * .92, c, c * .97], crease=50); m.tube([(s * .251, sleeve + .03, .006), (s * .251, sleeve - .012, .006)], .061 * (loose * .5 + .5), 8, trim)
    m.wear('jacket', body); c = lin(top); ell(m, [(hem - .02, .232, .17, c * .75), (hem, .236, .174, c), (.93, .206, .15, c), (1.06, .186, .132, c), (1.2, .205, .142, c), (1.33, .218, .14, c), (1.42, .185, .115, c), (1.475, .105, .085, c), (1.495, .084, .082, c * .9), (1.53, .075, .074, c * .95), (1.531, .066, .066, c * .5)], 14)
    m.poly([(.21 * math.sin(a), hem - .015, .156 * math.cos(a)) for a in [6.2832 * j / 14 for j in range(14)]][::-1], c * .3)
    z = lambda y: .15 if y < 1.0 else .146
    for y in np.linspace(hem + .06, 1.36, 5): m.blob((.0, y, z(y) + (.012 if y < .95 else .0) - (.01 if 1 < y < 1.1 else 0) - max(0, y - 1.3) * .14), .011, trim, 0, 0, (1, 1, .6))
    m.box((.02, (hem + 1.4) / 2, .1345), (.012, 1.36 - hem, .012), c * .6)
def head(m, src, hair=None, skin=.45, paint=None, soft=False, brow='#1c1613'):
    def slim(T):                                  # softer jaw and calmer brows for the women
        for P, _, _ in T:
            for p in P: p[0] *= 1 - .15 * (1 - ramp(p[1], 1.52, 1.64))
        return T
    eyes = piece(f'parts/{src}/head.glb', 'Leather', ratio=.7, keep=lambda p: p[2] > .075 and 1.587 < p[1] < 1.638 and abs(p[0]) < .078); face = piece(f'parts/{src}/head.glb', 'Skin', ratio=skin, paint=paint)
    m.wear('brow', only('Head')); [m.tube([(k * .016, 1.655, .106), (k * .04, 1.652, .101), (k * .062, 1.642, .088)], [.0045, .005, .002], 4, brow, crease=60) for k in (-1, 1)]
    m.add('eyes', eyes); m.add('face', slim(face) if soft else face); m.add('hand', piece('parts/recruit/outfit.glb', 'Skin', ratio=.6, keep=lambda p: p[1] < .96 or p[1] > 1.44))
    if hair: m.add('hair', piece(f'parts/common/{hair[0]}.glb', 'Leather', ratio=1, paint=lambda c: lin(hair[1]) * (.75 + c.mean() * 3)))
def cap_ring(m, rows, col, n=14, z=-.012):
    """something on the head: (radius, height)"""
    m.lathe([(r, h) for r, h in rows], n, col, (0, 0, z), crease=50)
def hood(m, col, inner):
    """padded air-raid hood, open at the face, down to the shoulders"""
    rows = [(1.47, .15, .62), (1.53, .128, .72), (1.6, .124, .92), (1.655, .128, .9), (1.69, .129, 0), (1.75, .115, 0), (1.795, .06, 0), (1.808, .0, 0)]; n = 14; m.wear('hood', lambda p: {'Head': (t := ramp(p[1], 1.46, 1.54)), 'Chest': 1 - t})
    def ring(r, y, f, k): return [(r * k * math.sin(a), y, r * k * math.cos(a) * 1.06 - .012) for a in [f + (6.2832 - 2 * f) * i / n for i in range(n + 1)]]
    A = [ring(r, y, f, 1) for y, r, f in rows]; B = [ring(r, y, f, .9) for y, r, f in rows]
    for i in range(len(rows) - 1):
        c = m.vary(col, .06)
        for j in range(n):
            m.poly([A[i][j], A[i][j + 1], A[i + 1][j + 1], A[i + 1][j]], c, 60)
            if i < 3: m.poly([B[i][j + 1], B[i][j], B[i + 1][j], B[i + 1][j + 1]], inner, 60)
        if i < 3: m.poly([B[i][0], A[i][0], A[i + 1][0], B[i + 1][0]], inner); m.poly([A[i][-1], B[i][-1], B[i + 1][-1], A[i + 1][-1]], inner)
    for y, r, f in rows[1:4]: m.tube([(x * 1.015, yy + .02, z * 1.015) for x, yy, z in ring(r, y, f, 1)], .004, 3, inner, caps=False)
    m.tube([(-.085, 1.53, .085), (0, 1.492, .115), (.085, 1.53, .085)], .009, 4, inner)
def strap(m, pts, r, col): m.tube(pts, r, 5, col, crease=60, sq=.45)

def dock_worker():
    m = Person(71); head(m, 'farmer', ('hair_loose', '#1d1917')); m.tris = [t for t in m.tris if not (t[0].startswith('hair') and min(p[1] for p in t[2]) < 1.585)]
    dress(m, '#7d7a6c', '#3f4650', '#5a574c', '#3a2f26', loose=1.06, sleeve=1.08, legs=.2, sock='#b57b58'); m.wear('band', only('Head')); m.lathe([(.112, 1.655), (.118, 1.67), (.116, 1.7), (.108, 1.71)], 14, '#c9c0a8', (0, 0, -.005), crease=50); m.tube([(.03, 1.68, -.11), (.05, 1.63, -.15), (.04, 1.57, -.155)], [.02, .022, .006], 5, '#c9c0a8', sq=.4)
    for sd, s in (('L', -1), ('R', 1)): m.wear('fore' + sd, only('Forearm.' + sd)); m.tube([(s * .25, 1.1, .004), (s * .251, .93, .006)], [.044, .034], 7, '#b57b58', crease=60)
    m.wear('towel', only('Chest')); m.tube([(.1, 1.16, .145), (.115, 1.36, .115), (.09, 1.49, .02), (0, 1.505, -.08), (-.09, 1.49, .02), (-.115, 1.36, .115), (-.1, 1.22, .145)], .032, 6, '#b9b39f', sq=.5, crease=60)
    m.wear('sash', body); ell(m, [(.93, .2, .147, '#33383f'), (1.0, .197, .144, '#33383f')], 14)
    # rice sack on the left shoulder side of the back
    m.wear('sack', only('Chest')); m.blob((-.03, 1.27, -.27), .25, '#a3946f', 2, .06, (.95, 1.15, .62), 50); m.tube([(-.03, 1.55, -.27), (-.03, 1.61, -.27)], [.045, .07], 7, '#a3946f'); strap(m, [(.13, 1.05, -.2), (.2, 1.15, -.03), (.15, 1.35, .125), (.03, 1.47, .08), (-.06, 1.47, -.09)], .017, '#6f5d3b'); strap(m, [(-.17, 1.05, -.2), (-.21, 1.18, 0), (-.16, 1.35, .125), (-.12, 1.45, .0), (-.1, 1.45, -.12)], .017, '#6f5d3b')
    return m, 'basic', '碼頭工人'
def mother():
    m = Person(72); head(m, 'woman', ('hair_bun', '#191514'), soft=True); m.tris = [t for t in m.tris if not (t[0].startswith('hair') and (min(p[2] for p in t[2]) < -.08 or max(p[1] for p in t[2]) > 1.76))]; dress(m, '#6d5a66', '#3b4252', '#4a3d47', '#43362c', loose=1.16, hem=.84, sleeve=.95, legs=.105)
    for x, y, z in ((-.09, 1.2, .135), (.1, 1.1, .125), (.12, 1.3, .128), (-.11, 1.02, .125), (-.12, 1.34, .122), (.08, .93, .145)): m.wear('print', body); m.box((x, y, z), (.028, .028, .012), '#b9a7a0', (0, x * 200, 45))
    hood(m, '#7f7a62', '#5f5b49')
    # baby tied to the back in a quilted wrap
    m.wear('baby', only('Chest')); m.blob((0, 1.2, -.235), .2, '#8d5347', 2, .03, (.95, 1.1, .72), 50); m.blob((.05, 1.44, -.23), .088, '#c79270', 2, .0, (1, 1.05, 1), 60); m.blob((.052, 1.465, -.246), .097, '#6f7f86', 2, .02, (1.02, 1.0, 1), 60, flat=1.44)
    for x in (.022, .078): m.blob((x, 1.44, -.148), .007, '#2a1d18', 0, 0)
    ell(m, [(1.09, .19, .16, '#a5695a', -.09), (1.13, .192, .162, '#a5695a', -.09)], 12)
    for a, b in ((1, -1), (-1, 1)): strap(m, [(a * .14, 1.32, -.2), (a * .15, 1.47, -.06), (a * .12, 1.42, .105), (0, 1.24, .152), (b * .14, 1.12, .12), (b * .2, 1.07, -.02), (b * .15, 1.03, -.18)], .021, '#a5695a')
    m.blob((0, 1.24, .16), .03, '#8d5347', 1, .05)
    return m, 'woman', '背孩子的母親'
def grandmother():
    m = Person(73); head(m, 'grandmother', ('hair_bun', '#8f8a84'), soft=True, brow='#6e6963'); dress(m, '#4c5560', '#2f3238', '#343b44', '#2b2523', loose=1.12, hem=.72, sleeve=.97, legs=.14)
    for i, y in enumerate((1.4, 1.34, 1.24, 1.12)): m.wear('frog', body); m.box((.03 + i * .035, y, .118 + i * .008), (.05, .011, .014), '#a89a72', (0, 15, -28))     # side-fastened jacket
    m.wear('bundle', only('Chest')); m.blob((0, 1.27, -.27), .23, '#5f7a5c', 2, .05, (1.25, .85, .7), 50); m.blob((0, 1.44, -.24), .045, '#4c634a', 1, .05); [m.tube([(0, 1.44, -.24), (s * .07, 1.5, -.25), (s * .12, 1.45, -.27)], [.02, .034, .01], 5, '#6c8868', sq=.4) for s in (-1, 1)]
    strap(m, [(.2, 1.22, -.2), (.19, 1.4, -.05), (.13, 1.44, .09), (.02, 1.33, .148), (-.1, 1.2, .15), (-.2, 1.13, .02), (-.19, 1.15, -.2)], .026, '#5f7a5c'); m.blob((.02, 1.33, .155), .034, '#4c634a', 1, .05)
    m.wear('hairtop', only('Head')); m.lathe([(.108, 1.7), (.112, 1.725), (.098, 1.765), (.06, 1.79), (0, 1.798)], 14, '#8f8a84', (0, 0, -.012), crease=60); m.blob((0, 1.66, -.135), .05, '#8f8a84', 1, .04, crease=60); m.tube([(-.075, 1.675, -.14), (.075, 1.655, -.14)], .006, 4, '#a08b52')
    m.wear('browband', only('Head')); m.lathe([(.113, 1.678), (.117, 1.69), (.117, 1.722), (.112, 1.735)], 16, '#23252b', (0, 0, -.004), crease=50); m.blob((0, 1.706, .113), .014, '#5f8a72', 1, 0, (1, 1, .5), 60)
    return m, 'grandmother', '背包袱的阿嬤'
def warden():
    m = Person(74); head(m, 'veteran'); dress(m, '#58604a', '#4d5442', '#454c3a', '#2c2622', gaiter='#7d7758', loose=1.0, hem=.78)
    m.wear('helmet', only('Head')); m.lathe([(.15, 1.665), (.17, 1.66), (.165, 1.685), (.142, 1.72), (.128, 1.775), (.09, 1.825), (.04, 1.848), (0, 1.852)], 18, '#4a5140', (0, 0, -.01), crease=45); m.lathe([(.143, 1.7), (.146, 1.7), (.139, 1.728), (.136, 1.728)], 18, '#c9bd98', (0, 0, -.01))
    strap(m, [(.118, 1.67, 0), (.098, 1.57, .03), (.0, 1.502, .1), (-.098, 1.57, .03), (-.118, 1.67, 0)], .008, '#3a2f26')
    m.wear('belt', body); ell(m, [(.94, .201, .148, '#4a3726'), (.985, .198, .145, '#4a3726')], 14); m.box((0, .962, .15), (.05, .045, .012), '#a08b52'); strap(m, [(.14, .97, .11), (.02, 1.22, .152), (-.12, 1.42, .1), (-.13, 1.47, 0), (-.08, 1.4, -.12), (.06, 1.2, -.143), (.16, .97, -.1)], .014, '#4a3726')
    for s in (-1, 1): m.box((s * .1, 1.27, .138), (.085, .09, .014), '#505843'); m.box((s * .1, 1.305, .146), (.09, .028, .01), '#454c3a')
    m.wear('bag', body); m.box((.225, .84, -.03), (.08, .2, .22), '#6d6547', bev=.015); m.box((.262, .89, -.03), (.02, .1, .225), '#5e573d'); m.wear('armband', only('UpperArm.L')); m.tube([(-.236, 1.3, 0), (-.242, 1.22, 0)], .076, 9, '#d6d0be'); m.tube([(-.238, 1.27, 0), (-.24, 1.25, 0)], .0775, 9, '#8c3426')
    m.wear('horn', only('Grip.R')); m.tube([(.25, .915, -.12), (.25, .905, .03), (.25, .89, .24)], [.02, .032, .1], 12, '#8b8468', crease=60, caps=False); m.tube([(.25, .89, .24), (.25, .905, .03)], [.097, .02], 12, '#3a382e', crease=60, caps=False)
    return m, 'basic', '防空指揮員'

def save(m, anims, path):
    from kit import MATS
    near, FN = {}, []; key = lambda p: tuple(np.round(p * 5e3).astype(int)); m.ao(.35, power=.7); grp = lambda n: n.split('_')[0]
    for i, t in enumerate(m.tris): FN.append(np.cross(t[2][1] - t[2][0], t[2][2] - t[2][0])); [near.setdefault((grp(t[0]), key(p)), []).append(i) for p in t[2]]
    j, get = load('anims/' + anims + '.glb'); rig, _ = load('rig.glb'); bones = [n['name'] for n in rig['nodes'][1:]]; bi = {b: i for i, b in enumerate(bones)}
    V, X, seen = [], [], {}
    for i, (node, _, P, C, cr) in enumerate(m.tris):
        fi = FN[i] / np.linalg.norm(FN[i])
        for p, c in zip(P, C):
            n = fi if not cr else sum(FN[q] for q in set(near[(grp(node), key(p))]) if fi @ FN[q] / np.linalg.norm(FN[q]) >= math.cos(math.radians(cr))); n = n / np.linalg.norm(n)
            w = sorted(((v, bi[b]) for b, v in m.w[node](p).items() if v > .01), reverse=True)[:4]; s = sum(v for v, _ in w); w = [(v / s, b) for v, b in w] + [(0, 0)] * (4 - len(w)); k = (*np.round(p, 5), *np.round(n, 2), *np.round(c, 3), *[b for _, b in w])
            if k not in seen: seen[k] = len(V); V.append((*p, *n, *c, *[b for _, b in w], *[v for v, _ in w]))
            X.append(seen[k])
    V = np.array(V); W = Writer(); at = {'POSITION': W.add(V[:, :3], 'VEC3', box=True), 'NORMAL': W.add(V[:, 3:6], 'VEC3'), 'COLOR_0': W.add(V[:, 6:10], 'VEC4', 'u16n'), 'JOINTS_0': W.add(V[:, 10:14], 'VEC4', 'u8'), 'WEIGHTS_0': W.add(V[:, 14:18], 'VEC4')}
    world = {}                                   # bones rest unscaled; meshes are drawn in that space
    def walk(i, o): n = rig['nodes'][i]; p = o + np.array(n.get('translation', (0, 0, 0))); world[i] = p; [walk(c, p) for c in n.get('children', [])]
    walk(1, np.zeros(3)); inv = []
    for i in range(1, len(rig['nodes'])): M = np.eye(4); M[:3, 3] = -world[i]; inv.append(M.T.ravel())
    nodes = [{**n} for n in rig['nodes']]; nodes[0] = {'name': 'person', 'children': [1, len(nodes)]}; nodes.append({'name': 'clothes', 'mesh': 0, 'skin': 0}); an = []; ix = {n['name']: i for i, n in enumerate(nodes)}
    for a in j['animations']:
        S = [{'input': W.add(get(s['input']), 'SCALAR', box=True, target=None), 'output': W.add(o := get(s['output']), 'VEC4' if o.shape[1] == 4 else 'VEC3', target=None), 'interpolation': s.get('interpolation', 'LINEAR')} for s in a['samplers']]
        an.append({'name': a['name'], 'samplers': S, 'channels': [{'sampler': c['sampler'], 'target': {'node': ix[j['nodes'][c['target']['node']]['name']], 'path': c['target']['path']}} for c in a['channels'] if j['nodes'][c['target']['node']]['name'] in ix]})
    W.write(path, dict(scenes=[{'nodes': [0]}], nodes=nodes, skins=[{'joints': list(range(1, len(rig['nodes']))), 'skeleton': 1, 'inverseBindMatrices': W.add(np.array(inv), 'MAT4', target=None)}], materials=[material('Paint')], animations=an, meshes=[{'name': 'clothes', 'primitives': [{'attributes': at, 'indices': W.index(X), 'material': 0}]}]))
    return len(m.tris), V[:, :3].min(0), V[:, :3].max(0), [a['name'] for a in an]
def build(out):
    R = {}
    for f in (dock_worker, mother, grandmother, warden):
        m, a, zh = f(); rel = f'people/{f.__name__}.glb'; n, lo, hi, clips = save(m, a, os.path.join(out, rel)); s = (hi - lo) * (.84, .947, .92); R[f.__name__] = {'zh': zh, 'file': rel, 'tris': n, 'size': [round(float(v), 2) for v in s], 'clips': clips}; print(rel, n, 'tris', os.path.getsize(os.path.join(out, rel)) // 1024, 'KB', clips, flush=True)
    return R
