"""Parts of a Taiwanese townhouse (透天厝): styles/taiwan/lowpoly/house_parts/. All shapes are written here, nothing is imported.
  python3 tools/house/build.py        needs numpy
Metres. One house is a lot 4.5 wide (x -2.25..2.25) and 12 deep: the front of the upper floors is z = 0 and faces +z, the back is z = -12.
Stack: ground floor 3.6 high (its back wall with the shutter is at z = -3.2), every upper floor 3.3, then the roof. Where things attach is `sockets` in index.json.
Up to four nodes: tint_1 (nearly white, the game gives the colour, and may add a wall tile texture: uv is in metres), body_1 (own colours), metal_1, glass_1.
Dirt and rain streaks are vertex colours."""
import json, math, os, struct
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, 'styles/taiwan/lowpoly'); KIND = 'house_parts'
W, D, G, F, A = 2.25, 12., 3.6, 3.3, 3.2          # half width, depth, ground floor height, upper floor height, arcade depth
WHITE, CEMENT, SLAB, DARK, ALU, STEEL, RUST = '#f4f2ec', '#a9a69d', '#8f8d86', '#33373a', '#b9bec0', '#c3c8ca', '#7d5a45'
MATS = {'tint': (0, .82), 'body': (0, .85), 'metal': (.75, .34), 'glass': (.1, .12)}
lin = lambda h: np.array([(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))])
def noise(x, y, s=0): return .5 + .25 * (math.sin(x * 2.1 + y * 1.3 + s) + math.sin(x * 5.3 - y * 2.9 + s * 2.7) * .6 + math.sin(x * 11.7 + y * 4.1 + s * 5.1) * .4)

class Mesh:
    def __init__(s): s.v = {}; s.shade = None; s.sockets = {}
    def quad(s, mat, a, b, c, d, col, out=None, smooth=None):
        """counter-clockwise seen from outside; out: turn the quad to face this way; smooth: one normal per corner"""
        P = [np.asarray(p, float) for p in (a, b, c, d)]; n = np.cross(P[2] - P[0], P[3] - P[1])
        if np.linalg.norm(n) < 1e-10: return
        n /= np.linalg.norm(n)
        if out is not None and n @ np.asarray(out, float) < 0: P = P[::-1]; n = -n; smooth = smooth and smooth[::-1]
        N = [np.asarray(x, float) for x in smooth] if smooth else [n] * 4; ax = int(np.argmax(np.abs(n))); rgb = lin(col)
        for i in (0, 1, 2, 0, 2, 3):
            p = P[i]; k = s.shade(p, n) if s.shade else 1.; uv = [(p[2], -p[1]), (p[0], p[2]), (p[0], -p[1])][ax]
            s.v.setdefault(mat, []).append((*p, *(N[i] / np.linalg.norm(N[i])), *uv, *np.clip(rgb * k, 0, 1)))
    def box(s, mat, x0, y0, z0, x1, y1, z1, col, skip=''):
        """skip: faces left out, letters of l r b t k f (left right bottom top back front)"""
        X, Y, Z = (x0, x1), (y0, y1), (z0, z1)
        for f, n in zip('lrbtkf', ((-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1))):
            if f in skip: continue
            ax = next(i for i in range(3) if n[i]); q = []
            for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = [0, 0, 0]; e = 1 if n[ax] > 0 else 0; o = [k for k in range(3) if k != ax]; p[ax] = (X, Y, Z)[ax][e]; p[o[0]] = (X, Y, Z)[o[0]][i]; p[o[1]] = (X, Y, Z)[o[1]][j]; q.append(p)
            s.quad(mat, *q, col, n)
    def wall(s, mat, n, at, u0, u1, v0, v1, col, holes=(), step=.3, deep=0, side=None, up=None):
        """flat wall facing n ('x+', 'x-', 'z+', 'z-') cut into a grid so dirt shows; holes (u0, v0, u1, v1) get a reveal `deep` metres in"""
        sg = 1 if n[1] == '+' else -1; pt = (lambda u, v, d=0: (at - sg * d, v, u)) if n[0] == 'x' else (lambda u, v, d=0: (u, v, at - sg * d)); nv = (sg, 0, 0) if n[0] == 'x' else (0, 0, sg)
        def cuts(a, b, ks, step=step):
            K = sorted({a, b, *[k for k in ks if a < k < b]}); r = []
            for p, q in zip(K, K[1:]): m = max(1, round((q - p) / step)); r += [p + (q - p) * i / m for i in range(m)]
            return r + [b]
        U, V = cuts(u0, u1, [h[i] for h in holes for i in (0, 2)]), cuts(v0, v1, [h[i] for h in holes for i in (1, 3)], up or step)
        for a, b in zip(U, U[1:]):
            for c, d in zip(V, V[1:]):
                if any(h[0] < (a + b) / 2 < h[2] and h[1] < (c + d) / 2 < h[3] for h in holes): continue
                s.quad(mat, pt(a, c), pt(b, c), pt(b, d), pt(a, d), col, nv)
        for a, c, b, d in holes if deep else ():
            m, sc = np.array(pt((a + b) / 2, (c + d) / 2, deep / 2)), side or col
            for p, q in (((a, c), (b, c)), ((b, c), (b, d)), ((b, d), (a, d)), ((a, d), (a, c))):
                x = [pt(*p), pt(*q), pt(*q, deep), pt(*p, deep)]; s.quad(mat, *x, sc, m - np.mean(x, 0))
    def frame(s, a, b):
        d = b - a; d = d / np.linalg.norm(d); u = np.array([1., 0, 0]) if abs(d[1]) > .99 else np.array([0, 1., 0]); x = np.cross(u, d); x /= np.linalg.norm(x); return x, np.cross(d, x)
    def rod(s, mat, a, b, r, col, r2=None, k=8, caps=True):
        a, b = np.array(a, float), np.array(b, float); x, y = s.frame(a, b); r2 = r if r2 is None else r2; R = [math.cos(t) * x + math.sin(t) * y for t in np.linspace(0, 2 * math.pi, k + 1)]
        for u, v in zip(R, R[1:]):
            s.quad(mat, a + u * r, a + v * r, b + v * r2, b + u * r2, col, u + v, [u, v, v, u])
            if caps: s.quad(mat, b, b + u * r2, b + (u + v) / 2 * r2, b + v * r2, col, b - a); s.quad(mat, a, a + u * r, a + (u + v) / 2 * r, a + v * r, col, a - b)
    def bar(s, mat, a, b, w, col, h=None):
        a, b = np.array(a, float), np.array(b, float); x, y = s.frame(a, b); h = w if h is None else h; c = [x * i * w / 2 + y * j * h / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4): j = (i + 1) % 4; s.quad(mat, a + c[i], a + c[j], b + c[j], b + c[i], col, c[i] + c[j])
        s.quad(mat, *[b + q for q in c], col, b - a); s.quad(mat, *[a + q for q in c], col, a - b)
    def lathe(s, mat, c, prof, col, k=20):
        """profile [(radius, height)] around the vertical axis through c"""
        T = np.linspace(0, 2 * math.pi, k + 1); d = lambda t: np.array([math.sin(t), 0, math.cos(t)]); c = np.array(c, float)
        for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
            t = np.array([r1 - r0, h1 - h0]); t = t / np.linalg.norm(t); N = lambda q: d(q) * t[1] + np.array([0, -t[0], 0])
            for p, q in zip(T, T[1:]): s.quad(mat, c + d(p) * r0 + [0, h0, 0], c + d(q) * r0 + [0, h0, 0], c + d(q) * r1 + [0, h1, 0], c + d(p) * r1 + [0, h1, 0], col, N((p + q) / 2), [N(p), N(q), N(q), N(p)])
    def tin(s, a, b, down, n, col='#f2f3f1', mat='tint', pitch=.19, h=.028, two=True, bits=2):
        """corrugated sheet: ribs repeat from a to b, and run along `down`; n points outwards"""
        a, b, down, n = (np.array(v, float) for v in (a, b, down, n)); n /= np.linalg.norm(n); L = np.linalg.norm(b - a); e = (b - a) / L; m = max(1, round(L / pitch)); p = L / m; X = []
        for i in range(m): X += [(i * p, 0), ((i + .52) * p, 0), ((i + .64) * p, h), ((i + .88) * p, h)]
        X.append((L, 0)); P = [a + e * x + n * y for x, y in X]
        for i, (u, v) in enumerate(zip(P, P[1:])):
            for j in range(bits):
                q = [u + down * j / bits, v + down * j / bits, v + down * (j + 1) / bits, u + down * (j + 1) / bits]; s.quad(mat, *q, col, n)
            if two: s.quad(mat, *[x - n * .004 for x in (u, v, v + down, u + down)], '#9fa19e', -n)
    def save(s, name, sub):
        blobs, views, acc, meshes, nodes, mats, tris, lo, hi = b'', [], [], [], [], [], 0, [], []
        def add(b, comp, typ, **k):
            nonlocal blobs
            views.append({'buffer': 0, 'byteOffset': len(blobs), 'byteLength': b.nbytes}); blobs += b.tobytes(); blobs += b'\0' * (-len(blobs) % 4); acc.append({'bufferView': len(views) - 1, 'componentType': comp, 'count': len(b), 'type': typ, **k}); return len(acc) - 1
        for m in (m for m in MATS if m in s.v):
            rows, ix = np.unique(np.round(np.array(s.v[m]), 4), axis=0, return_inverse=True); ix = ix.reshape(-1).astype('<u2' if len(rows) < 65536 else '<u4'); r = rows.astype('<f4'); lo.append(r[:, :3].min(0)); hi.append(r[:, :3].max(0)); tris += len(ix) // 3
            at = {'POSITION': add(r[:, :3], 5126, 'VEC3', min=lo[-1].tolist(), max=hi[-1].tolist()), 'NORMAL': add(r[:, 3:6], 5126, 'VEC3'), 'TEXCOORD_0': add(r[:, 6:8], 5126, 'VEC2'), 'COLOR_0': add(r[:, 8:], 5126, 'VEC3')}
            i = add(ix, 5123 if ix.itemsize == 2 else 5125, 'SCALAR'); mats.append({'name': m, 'pbrMetallicRoughness': {'metallicFactor': MATS[m][0], 'roughnessFactor': MATS[m][1]}})
            meshes.append({'name': m, 'primitives': [{'attributes': at, 'indices': i, 'material': len(mats) - 1}]}); nodes.append({'mesh': len(meshes) - 1, 'name': m + '_1'})
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/house'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'materials': mats, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blobs)}]}
        t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); os.makedirs(os.path.join(OUT, KIND, sub), exist_ok=True)
        open(os.path.join(OUT, KIND, sub, name + '.glb'), 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(blobs)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(blobs), 0x4E4942) + blobs)
        return {'file': f'{KIND}/{sub}/{name}.glb', 'tris': tris, 'size': [round(float(v), 2) for v in np.max(hi, 0) - np.min(lo, 0)], **({'sockets': s.sockets} if s.sockets else {})}

def grime(ledges=(), low=0., foot=.25, top=None, s=0, rough=.1):
    """dirt: darker at the foot, cloudy, and rain streaks below ledges (x0, x1, y)"""
    def f(p, n):
        if abs(n[1]) > .8: return .95 - .12 * noise(p[0] * 2, p[2] * 2, s)
        u = p[0] if abs(n[2]) > abs(n[0]) else p[2]; k = 1 - rough * noise(u, p[1], s) - foot * math.exp(-max(0, p[1] - low) / .35) * (.5 + noise(u * 2, 0, s) / 2)
        for a, b, y in ledges:
            if a - .06 < u < b + .06 and p[1] < y + .01: e = min(abs(u - a), abs(u - b)); k -= (.2 * math.exp(-e / .16) + .1 * noise(u * 4, 0, s + 3)) * math.exp(-(y - p[1]) / .75)
        if top is not None: k -= .5 * max(0, noise(u * 9, 0, s + 1) - .38) * math.exp(-(top - p[1]) / (.5 + 1.6 * noise(u * 6, 0, s + 5))) + .1 * math.exp(-(top - p[1]) / .12)
        return max(.35, k)
    return f

# ---- ground floor
RUST_TINT = np.array([.62, .33, .17]); lerp = lambda a, b, t: a + (b - a) * t
def boxes(m, mat, items, skip='kb'):
    for *q, col in items: m.box(mat, *q, col, skip)

def arcade():                           # 騎樓: open at both sides so a row of houses makes one covered walk
    m = Mesh(); o = 1.85; m.shade = grime(low=.15, foot=.3, top=G)
    for x in (-1, 1):
        a, b = sorted((x * W, x * (W - .32))); m.wall('tint', 'z+', 0, a, b, 0, 2.95, WHITE, up=.42); m.wall('tint', 'z-', -.5, a, b, .15, 3.25, WHITE, up=.6); m.wall('tint', 'x-' if x > 0 else 'x+', x * (W - .32), -.5, 0, .15, 3.25, WHITE, step=.5, up=.42); m.wall('tint', 'x+' if x > 0 else 'x-', x * W, -.5, 0, .15, 3.25, WHITE, step=.5, up=.8)
        a, b = sorted((x * W, x * o)); m.wall('tint', 'z+', -A, a, b, .15, 3.25, WHITE, step=.4)
    m.wall('tint', 'z+', 0, -W, W, 2.95, G, WHITE); m.wall('tint', 'z-', -.3, -W + .32, W - .32, 2.95, 3.25, WHITE, step=.8); m.quad('tint', (-W + .32, 2.95, 0), (W - .32, 2.95, 0), (W - .32, 2.95, -.3), (-W + .32, 2.95, -.3), WHITE, (0, -1, 0))
    m.wall('tint', 'z+', -A, -o, o, 2.9, 3.25, WHITE, step=.6); [m.quad('tint', (x * o, .15, -A), (x * o, .15, -A - .2), (x * o, 2.9, -A - .2), (x * o, 2.9, -A), WHITE, (-x, 0, 0)) for x in (-1, 1)]; m.quad('tint', (-o, 2.9, -A), (o, 2.9, -A), (o, 2.9, -A - .2), (-o, 2.9, -A - .2), WHITE, (0, -1, 0))
    m.shade = lambda p, n: .8 + .2 * noise(p[0] * 3, p[2] * 3) - .12 * (abs(p[0]) > 2.2) - .12 * (p[2] < -A + .1)
    old = m.shade; m.shade = lambda p, n: old(p, n) - .3 * max(0, noise(p[0] * 1.9 + 1, p[2] * 2.3, 4) - .55)            # old damp in the ceiling
    for a, b in ((-.3, -1.2), (-1.2, -2.2), (-2.2, -A)):
        for c, d in zip((-W, -.8, .8), (-.8, .8, W)): m.quad('body', (c, 3.25, a), (d, 3.25, a), (d, 3.25, b), (c, 3.25, b), '#d9d5ca', (0, -1, 0))
    m.shade = old
    [m.quad('body', (x * W, 3.25, -A), (x * W, G, -A), (x * W, G, 0), (x * W, 3.25, 0), CEMENT, (x, 0, 0)) for x in (-1, 1)]
    # 磨石子 floor: big slabs of nearly one shade, thin brass strips between them, a darker border along the walls
    X, Z = (-W, -1.35, -.45, .45, 1.35, W), (-A - .2, -2.45, -1.55, -.65, -.1); m.shade = lambda p, n: .8 + .22 * noise(p[0] * 2, p[2] * 2) - .16 * math.exp(-(p[2] + A) / .3) - .1 * (abs(p[0]) > 2.2)
    for i, (a, b) in enumerate(zip(X, X[1:])):
        for j, (c, d) in enumerate(zip(Z, Z[1:])): m.quad('body', (a, .15, c), (b, .15, c), (b, .15, d), (a, .15, d), ('#a59f92', '#9c9588', '#a29a8a')[(i * 2 + j) % 3], (0, 1, 0))
    m.shade = None
    for x in X[1:-1]: m.quad('body', (x - .008, .153, -A), (x + .008, .153, -A), (x + .008, .153, -.1), (x - .008, .153, -.1), '#8b8069', (0, 1, 0))
    for z in Z[1:-1]: m.quad('body', (-W, .153, z - .008), (W, .153, z - .008), (W, .153, z + .008), (-W, .153, z + .008), '#8b8069', (0, 1, 0))
    m.shade = grime(foot=.35); m.quad('body', (-W, .15, -.1), (W, .15, -.1), (W, .15, .12), (-W, .15, .12), SLAB, (0, 1, 0)); m.quad('body', (-W, 0, .12), (W, 0, .12), (W, .15, .12), (-W, .15, .12), SLAB, (0, 0, 1)); [m.quad('body', (x * W, 0, -A), (x * W, 0, .12), (x * W, .15, .12), (x * W, .15, -A), CEMENT, (x, 0, 0)) for x in (-1, 1)]
    m.quad('body', (-.95, .151, .1), (.95, .151, .1), (.95, 0, .5), (-.95, 0, .5), CEMENT, (0, 1, .3)); [m.quad('body', (x * .95, .15, .1), (x * .95, 0, .1), (x * .95, 0, .5), (x * .95, 0, .5), CEMENT, (x, 0, 0)) for x in (-1, 1)]
    m.shade = None; slope = lambda x, z, u, v, col: m.quad('body', *[(p, .1535 - (q - .1) * .3775, q) for p, q in ((x, z), (u, z), (u, v), (x, v))], col, (0, 1, .3))
    for z in (.16, .22, .28, .34, .4): slope(-.87, z, .87, z + .018, '#6f6c65')            # grooves so scooters do not slip
    m.quad('body', (-o, .1535, -A - .02), (o, .1535, -A - .02), (o, .1535, -A + .05), (-o, .1535, -A + .05), '#77736a', (0, 1, 0))
    m.shade = grime(foot=0, s=5); m.box('tint', -W, 2.95, 0, W, 3.0, .022, '#dedcd4', 'klr')            # drip edge under the front beam
    # stone skirting around the foot of the pillars and under the shutter wall
    m.shade = grime(low=.15, foot=.3); i, s = W - .32 - .018, '#6f6a63'
    for x in (-1, 1):
        a, b = sorted((x * W, x * i)); m.box('body', a, .15, -.518, b, .42, .018, s, 'b' + ('r' if x > 0 else 'l'))
        a, b = sorted((x * W, x * o)); m.box('body', a, .15, -A, b, .42, -A + .018, s, 'kblr')
    m.shade = None; lamp(m, 0, -1.65); m.bar('body', (.62, 3.228, -1.65), (2.08, 3.228, -1.65), .03, '#bdbaae'); m.bar('body', (2.08, 3.228, -1.65), (2.08, 3.228, -A + .02), .03, '#bdbaae')
    # electric meter: round glass on a grey board, the pipe goes up to the ceiling
    f = -A; boxes(m, 'body', [(1.97, 1.42, f, 2.19, 1.84, f + .045, '#8d9698'), (2.0, 1.45, f + .045, 2.16, 1.54, f + .075, '#4a5053')]); m.rod('body', (2.08, 1.68, f + .045), (2.08, 1.68, f + .12), .078, '#3c4346', k=8); m.quad('body', (2.035, 1.675, f + .122), (2.125, 1.675, f + .122), (2.125, 1.725, f + .122), (2.035, 1.725, f + .122), '#e9e8df', (0, 0, 1)); m.quad('body', (2.045, 1.635, f + .122), (2.115, 1.635, f + .122), (2.115, 1.65, f + .122), (2.045, 1.65, f + .122), '#b8433a', (0, 0, 1)); m.bar('body', (2.08, 1.84, f + .025), (2.08, 3.24, f + .025), .028, '#b9b6aa')
    # letter box: sloping lid, slot, folded paper sticking out
    a, b, g = 1.97, 2.19, '#4f7a4c'; m.box('body', a + .01, .98, f, b - .01, 1.24, f + .1, g, 'kt'); m.quad('body', (a, 1.29, f), (b, 1.29, f), (b, 1.225, f + .125), (a, 1.225, f + .125), '#5d8a58', (0, 1, .3)); m.quad('body', (a, 1.225, f + .125), (b, 1.225, f + .125), (b, 1.205, f + .125), (a, 1.205, f + .125), '#38593a', (0, 0, 1)); [m.quad('body', (x, 1.24, f), (x, 1.24, f + .1), (x, 1.29, f), (x, 1.29, f), g, (d, 0, 0)) for x, d in ((a + .01, -1), (b - .01, 1))]
    m.quad('body', (a + .035, 1.165, f + .102), (b - .035, 1.165, f + .102), (b - .035, 1.185, f + .102), (a + .035, 1.185, f + .102), '#1d261e', (0, 0, 1)); m.box('body', a + .06, 1.12, f + .103, b - .05, 1.18, f + .118, '#e4dfcf', 'kb'); m.quad('body', (a + .05, 1.02, f + .102), (b - .05, 1.02, f + .102), (b - .05, 1.075, f + .102), (a + .05, 1.075, f + .102), '#e8e4d2', (0, 0, 1))
    # left of the shutter: the green number plate and a red incense tube
    m.box('body', -2.16, 1.98, f, -1.94, 2.13, f + .012, '#1f6a4c', 'k'); q = f + .014
    for x, y, u, v in ((-2.13, 2.085, -1.97, 2.105), (-2.13, 2.01, -2.09, 2.062), (-2.075, 2.01, -2.035, 2.062), (-2.0, 2.01, -1.97, 2.035)): m.quad('body', (x, y, q), (u, y, q), (u, v, q), (x, v, q), '#e6e8df', (0, 0, 1))      # no readable number: every house in a street uses this file
    m.box('body', -2.1, 1.38, f, -2.0, 1.64, f + .012, '#a5281f', 'k'); m.rod('body', (-2.05, 1.4, f + .045), (-2.05, 1.52, f + .045), .032, '#c23a2a', k=6); [m.bar('body', (-2.05 + d * .4, 1.52, f + .045), (-2.05 + d, 1.68, f + .05), .006, '#7a4b33') for d in (-.022, .004, .026)]
    c = (-W + .37, -.555); m.shade = lambda p, n: 1 - .3 * math.exp(-(p[1] - .15) / .5) - .1 * noise(p[1] * 3, 0); m.rod('body', (c[0], .3, c[1]), (c[0], 3.25, c[1]), .035, '#b5b2a6', k=6, caps=False); m.rod('body', (c[0], .31, c[1]), (c[0] + .1, .2, c[1] - .05), .038, '#a8a598', k=6)      # rain pipe behind the pillar, clamped, with a bent foot
    m.shade = None; [m.box('body', c[0] - .045, y, c[1] - .045, c[0] + .045, y + .035, c[1] + .06, '#7f8280', 'bf') for y in (.95, 2.4)]
    # phone and power cables from house to house along the wall, a junction box where the lamp wire turns
    for r, y, z, sag, col in ((.013, 3.205, -A + .05, .05, '#2b2d2e'), (.01, 3.225, -A + .085, .03, '#4a4c4a')):
        P = [(-W, y, z), (-1.2, y - sag, z), (0, y, z), (1.2, y - sag, z), (W, y, z)]; [m.rod('body', p, q, r, col, k=3, caps=False) for p, q in zip(P, P[1:])]
    m.box('body', 2.02, 3.19, -1.71, 2.14, 3.25, -1.59, '#cfccc0', 't')
    # red paper with four gold characters over the shutter (too far away to read, so only the shapes), notices on the pillars
    q = f + .006; m.quad('body', (-.56, 2.975, q), (.56, 2.975, q), (.56, 3.165, q), (-.56, 3.165, q), '#b3261d', (0, 0, 1)); [m.quad('body', (x, 2.99, q + .002), (x + .08, 3.07, q + .002), (x, 3.15, q + .002), (x - .08, 3.07, q + .002), '#d9a93c', (0, 0, 1)) for x in (-.39, -.13, .13, .39)]
    def note(x, y, z, h, w, col, d=.004): s = 1 if x < 0 else -1; m.quad('body', *[(x + s * d, a, b) for a, b in ((y, z), (y, z + w), (y + h, z + w), (y + h, z))], col, (s, 0, 0))
    i = W - .32; note(-i, 1.42, -.33, .3, .21, '#c9352a'); note(-i, 1.6, -.3, .08, .15, '#f0e6c8', .006); note(-i, 1.47, -.3, .03, .15, '#f0e6c8', .006); note(-i, 1.2, -.24, .13, .17, '#d8d4c6'); note(i, 1.5, -.36, .2, .27, '#e8e3d0'); note(i, 1.63, -.34, .045, .23, '#2f5f9a', .006); note(i, 1.55, -.34, .025, .16, '#5b5b56', .006); note(i, 1.28, -.2, .1, .1, '#d3c25a')
    # mother-in-law's tongue in a clay pot behind the right pillar
    c = np.array([2.03, .15, -.76]); m.lathe('body', c, [(.095, 0), (.135, .2), (.15, .2), (.15, .245), (.12, .245), (.12, .215)], '#a5583a', k=8); m.quad('body', *[c + [x, .215, z] for x, z in ((-.1, -.1), (.1, -.1), (.1, .1), (-.1, .1))], '#4a3a2c', (0, 1, 0))
    m.shade = lambda p, n: .62 + .75 * min(1, max(0, (p[1] - .36) / .5)) - .15 * noise(p[1] * 22, p[0] * 9)
    for k, (t, r, h, lean) in enumerate(((.2, .01, .68, .03), (1.3, .06, .5, .1), (2.3, .05, .56, .08), (3.3, .06, .44, .12), (4.6, .06, .5, .1))):
        d = np.array([math.sin(t), 0, math.cos(t)]); u = np.array([d[2], 0, -d[0]]); u = u * math.cos(k) + d * math.sin(k) * .5; P = [c + d * r + [0, .21, 0], c + d * (r + lean * .4) + [0, .21 + h * .55, 0], c + d * (r + lean) + [0, .21 + h, 0]]; w = (.02, .032, .003); nn = np.cross(u, [0, 1, 0])
        for g in (1, -1):
            for a, b, p, q in ((P[0], P[1], w[0], w[1]), (P[1], P[2], w[1], w[2])): m.quad('body', a - u * p, a + u * p, b + u * q, b - u * q, ('#5f8a4a', '#6f9650')[k % 2], nn * g)
    m.shade = None
    m.sockets = {'shutter': [[0, .15, -A]], 'room': [[0, 0, 0]], 'up': [[0, G, 0]]}; return m

def lamp(m, x, z, k=6):                      # 日光燈: a folded tin holder and one tube, on the ceiling at 3.25
    a, b = x - .62, x + .62
    for s in (-1, 1): m.quad('body', (a, 3.25, z + s * .035), (b, 3.25, z + s * .035), (b, 3.2, z + s * .08), (a, 3.2, z + s * .08), '#dcdcd4', (0, .3, s))
    m.quad('body', (a, 3.2, z - .08), (b, 3.2, z - .08), (b, 3.2, z + .08), (a, 3.2, z + .08), '#f1f1ea', (0, -1, 0)); m.rod('body', (a + .05, 3.165, z), (b - .05, 3.165, z), .019, '#fffff8', k=k, caps=False)
    for u in (a + .02, b - .05): m.box('body', u, 3.14, z - .02, u + .03, 3.2, z + .02, '#b9b9b0', 't')

def electrics(m, w):                    # fuse box with its pipe
    m.box('body', w - .09, 1.5, -4.35, w, 1.95, -4.02, '#8f9896', 'rt'); m.quad('body', *[(w - .092, y, q) for y, q in ((1.62, -4.31), (1.62, -4.06), (1.86, -4.06), (1.86, -4.31))], '#6d7674', (-1, 0, 0)); m.quad('body', *[(w - .02, y, q) for y, q in ((1.95, -4.2), (1.95, -4.17), (3.25, -4.17), (3.25, -4.2))], '#bdbaae', (-1, 0, 0))
def shutter_drum(m, z):                 # the drum the shutter winds on
    m.rod('body', (-1.8, 3.04, z - .18), (1.8, 3.04, z - .18), .13, '#7e8688', k=6, caps=False); boxes(m, 'body', [(-1.94, 2.84, z - .34, -1.8, 3.24, z, '#5e6669'), (1.8, 2.84, z - .34, 2.02, 3.24, z, '#5e6669')], 'tf')
def back_door(m):
    m.box('metal', -1.95, .15, -D + .03, -1.05, 2.2, -D + .08, '#8e9497'); m.rod('metal', (-1.15, 1.1, -D - .02), (-1.15, 1.1, -D + .12), .03, STEEL, k=6); [m.quad('metal', (-1.83, a, -D + .083), (-1.17, a, -D + .083), (-1.17, b, -D + .083), (-1.83, b, -D + .083), '#6f7679', (0, 0, 1)) for a, b in ((.35, .95), (1.25, 2.05))]
HOLE = (1.12, -7.6, 2.15, -4.)             # x, z of two corners: where interior/stairs.glb comes up through the ceiling of room_open
def room_open(): return room(True)
def room(bare=False):                   # behind the shutter: outer walls and one empty room, so a half open shutter shows something and the player can walk in. bare: nothing in it, no lamp, and a hole in the ceiling (HOLE) for real stairs
    m = Mesh(); z = -A - .2; back = [(-1.95, .15, -1.05, 2.2), (.5, 1., 1.7, 2.4)]; w, d, h = W - .1, -D + .12, 1.25; m.shade = grime(low=0, foot=.35, s=2)
    m.wall('body', 'x+', W, -D, -A, 0, G, CEMENT, step=3, up=1.2); m.wall('body', 'x-', -W, -D, -A, 0, G, CEMENT, step=3, up=1.2); m.wall('body', 'z-', -D, -W, W, 0, G, CEMENT, back, 1.6, .1, up=.9)
    dark = lambda p: (.78 - .12 * noise(p[0] + p[2], p[1])) * (1 - .42 * min(1, max(0, (-A - p[2]) / 7))); m.shade = lambda p, n: dark(p) * (1 - .3 * math.exp(-(p[1] - .15) / .2))
    for lo, hi, col in ((.15, h, '#7fa596'), (h, 3.25, '#dcd8c8')):             # the lower half is painted green, as in many old houses
        for x in (-1, 1): m.wall('body', 'x-' if x > 0 else 'x+', x * w, d, z, lo, hi, col, step=3, up=2)
        m.wall('body', 'z+', d, -w, w, lo, hi, col, [(a, max(b, lo), c, min(e, hi)) for a, b, c, e in back], 2, up=2); m.wall('body', 'z-', z, -w, w, lo, hi, col, [(-1.85, lo, 1.85, min(hi, 2.9))], 4, up=4)
    # 磨石子 floor with brass strips, dirty along the walls; dark skirting and a painted line between the two wall colours
    X = np.linspace(-w, w, 5); Z = np.linspace(d, z, 7)
    m.shade = lambda p, n: dark(p) * (.94 + .2 * noise(p[0] * 1.3, p[2] * 1.7, 3) - .16 * (abs(p[0]) > w - .1))
    for i, (a, b) in enumerate(zip(X, X[1:])):
        for j, (c, e) in enumerate(zip(Z, Z[1:])): m.quad('body', (a, .15, c), (b, .15, c), (b, .15, e), (a, .15, e), ('#a59b8a', '#a19783', '#a89f8f')[(i * 2 + j) % 3], (0, 1, 0))
    m.shade = lambda p, n: dark(p)
    for x in X[1:-1]: m.quad('body', (x - .009, .153, d), (x + .009, .153, d), (x + .009, .153, z), (x - .009, .153, z), '#6f6552', (0, 1, 0))
    for y in Z[1:-1]: m.quad('body', (-w, .153, y - .009), (w, .153, y - .009), (w, .153, y + .009), (-w, .153, y + .009), '#6f6552', (0, 1, 0))
    for lo, hi, col in ((.15, .27, '#4c443c'), (h - .02, h + .02, '#3f5f55')):
        for x in (-1, 1): m.quad('body', *[(x * (w - .006), a, b) for a, b in ((lo, d), (lo, z), (hi, z), (hi, d))], col, (-x, 0, 0))
        for a, b in ((-1.05, .5 if lo > 1 else w), *(((1.7, w),) if lo > 1 else ())): m.quad('body', (a, lo, d + .006), (b, lo, d + .006), (b, hi, d + .006), (a, hi, d + .006), col, (0, 0, 1))
    # wooden frames around the back door and the window hole
    for (a, b, c, e), col in ((back[0], '#7a5a40'), (back[1], '#a9a498')):
        q = d + .012; F = [(a - .06, b, a, e), (c, b, c + .06, e), (a - .06, e, c + .06, e + .07)] + ([(a - .06, b - .06, c + .06, b)] if b > .5 else [])
        for x, y, u, v in F: m.quad('body', (x, y, q), (u, y, q), (u, v, q), (x, v, q), col, (0, 0, 1))
    for a, b, x in ((d, -7.6, w), (-7.6, HOLE[3], HOLE[0]), (HOLE[3], z, w)) if bare else ((d, -7.6, w), (-7.6, z, w)): m.quad('body', (-w, 3.25, a), (x, 3.25, a), (x, 3.25, b), (-w, 3.25, b), '#c9c6ba', (0, -1, 0))
    if bare: electrics(m, w); shutter_drum(m, z); back_door(m); m.sockets = {'window_half': [[1.1, 1., -D, 180]], 'stairs': [[(HOLE[0] + W - .1) / 2, .15, HOLE[1], 180]]}; return m
    # concrete stairs along the left wall up to a dark opening
    n, a, b, z0, r = 11, -w, -1.3, -6.9, 3.1 / 11; t = .32
    for i in range(n):
        y, q = .15 + i * r, z0 - i * t; m.quad('body', (a, y, q), (b, y, q), (b, y + r, q), (a, y + r, q), '#8f8a80', (0, 0, 1))
        m.quad('body', (a, y + r - .035, q + .004), (b, y + r - .035, q + .004), (b, y + r, q + .004), (a, y + r, q + .004), '#c9bd9a', (0, 0, 1))      # worn edge strip
        if i < n - 1: m.quad('body', (a, y + r, q), (b, y + r, q), (b, y + r, q - t), (a, y + r, q - t), '#b9b3a6', (0, 1, 0)); m.quad('body', (b, y - .3 if i else y, q + t * .1), (b, y + r, q), (b, y + r, q - t), (b, y + r - .3, q - t), '#a7a196', (1, 0, 0))
    m.quad('body', (a, .15, z0 - .3), (b, .15, z0 - .3), (b, 2.95, z0 - n * t), (a, 2.95, z0 - n * t), '#8b877d', (0, -1, -1)); m.quad('body', (a, 3.246, z0 - 1.9), (b, 3.246, z0 - 1.9), (b, 3.246, z0 - n * t - .1), (a, 3.246, z0 - n * t - .1), '#17181a', (0, -1, 0))
    m.bar('body', (b + .02, 1.05, z0 - .1), (b + .02, 3.2, z0 - .1 - 2.15 / r * t), .045, '#6d4a33'); [m.bar('body', (b + .02, .15 + k * r, z0 - k * t - .1), (b + .02, 1.05 + k * r, z0 - k * t - .1), .025, '#5c6266') for k in (0, 6)]; [m.rod('body', (b + .02, .15 + k * r, z0 - k * t - .1), (b + .02, 1.05 + k * r, z0 - k * t - .1), .012, '#5c6266', k=3, caps=False) for k in (2, 4, 8)]
    y = 3.17; e, g = z0 - 1.9, z0 - n * t - .1; m.quad('body', (b, y, e), (b, y, g), (b, 3.25, g), (b, 3.25, e), '#8b877d', (1, 0, 0)); m.quad('body', (a, y, e), (b, y, e), (b, 3.25, e), (a, 3.25, e), '#8b877d', (0, 0, 1))      # rim of the stair opening
    m.shade = None; lamp(m, 0, -6.6, 4)
    # left behind: boxes, a red plastic stool, a calendar; above the opening the drum the shutter winds on
    boxes(m, 'body', [(1.45, .15, -8.6, 2.1, .6, -8.0, '#8d6f4b'), (1.55, .6, -8.5, 2.05, .95, -8.05, '#9a7b55')], 'br')
    # an open carton, turned a little, with its four flaps out
    c, s, g = np.array([1.62, .15, -7.35]), math.sin(.5), math.cos(.5); P = lambda x, y, q: tuple(c + [x * g + q * s, y, -x * s + q * g]); K = [(-.26, -.2), (.26, -.2), (.26, .2), (-.26, .2)]
    for i, ((x, q), (u, v)) in enumerate(zip(K, K[1:] + K[:1])):
        o = np.array([(x + u) / 2, 0, (q + v) / 2]); k = .13 / np.linalg.norm(o); out = np.subtract(P(*o), P(0, 0, 0)); m.quad('body', P(x, 0, q), P(u, 0, v), P(u, .34, v), P(x, .34, q), ('#8d6f4b', '#7f6344')[i % 2], out)
        for f in (1, -1): m.quad('body', P(x, .34, q), P(u, .34, v), P(u + o[0] * k, .34 - (.05, .09, .02, .07)[i], v + o[2] * k), P(x + o[0] * k, .34 - (.05, .09, .02, .07)[i], q + o[2] * k), '#a88a62' if f > 0 else '#8a6d49', (0, f, 0))
    m.quad('body', *[P(x, .3, q) for x, q in K], '#3b2d20', (0, 1, 0)); m.quad('body', P(-.2, .305, -.12), P(.08, .305, -.12), P(.08, .305, .1), P(-.2, .305, .1), '#d8d2c0', (0, 1, 0))
    # the red round table top every family leans against the wall, a fuse box with its pipe, a clock
    C = np.array([w - .17, .15 + .6, -9.75]); T = np.linspace(0, 2 * math.pi, 13); up = np.array([.2, .98, 0]); R = [C + .61 * (math.cos(a) * up + math.sin(a) * np.array([0, 0, 1.])) for a in T]; nn = np.array([-.98, .2, 0]); k = nn * .035
    for i in range(0, 12, 2): m.quad('body', C + k, R[i] + k, R[i + 1] + k, R[i + 2] + k, '#a5322a', nn)
    for a, b in zip(R, R[1:]): m.quad('body', a, b, b + k, a + k, '#c9a24a', a + b - 2 * C)
    electrics(m, w)
    C = np.array([-.3, 2.35, d + .03]); R = [C + [.17 * math.sin(a), .17 * math.cos(a), 0] for a in np.linspace(0, 2 * math.pi, 9)]
    for i in range(0, 8, 2): m.quad('body', C, R[i], R[i + 1], R[i + 2], '#4a3a30', (0, 0, 1)); m.quad('body', *[C + (p - C) * .84 + [0, 0, .004] for p in (C, R[i], R[i + 1], R[i + 2])], '#e9e5d8', (0, 0, 1))
    for x, y in ((.07, .05), (-.02, .11)): u = np.array([y, -x, 0]) * .09; m.quad('body', C + u + [0, 0, .008], C - u + [0, 0, .008], C + [x, y, .008], C + [x, y, .008], '#23211f', (0, 0, 1))
    m.quad('body', (1.7, .601, -7.99), (1.8, .601, -7.99), (1.8, .15, -7.99), (1.7, .15, -7.99), '#c9b78f', (0, 0, 1)); m.quad('body', (1.548, .6, -8.3), (1.548, .6, -8.22), (1.548, .95, -8.22), (1.548, .95, -8.3), '#c9b78f', (-1, 0, 0))
    c, u, v = (1.2, -6.5), .13, .18
    for sx, sz in ((1, 0), (-1, 0), (0, 1), (0, -1)):              # a second one is stacked on top
        a, b = [(c[0] + (sx or e) * (u + .008), .69, c[1] + (sz or e) * (u + .008)) for e in (-1, 1)]; p, q = [(c[0] + (sx or e) * (u + .025), .6, c[1] + (sz or e) * (u + .02)) for e in (-1, 1)]; m.quad('body', p, q, b, a, '#a8322a', (sx, .1, sz))
        T = [(c[0] + (sx or e) * u, .6, c[1] + (sz or e) * u) for e in (-1, 1)]; B = [(c[0] + (sx or e) * v, .15, c[1] + (sz or e) * v) for e in (-1, 1)]; out = (sx, .1, sz); k = lambda s, y: tuple(lerp(np.array(lerp(np.array(B[0]), np.array(B[1]), s)), np.array(lerp(np.array(T[0]), np.array(T[1]), s)), y))
        for q in ((k(0, 0), k(.25, 0), k(.32, .72), k(0, .72)), (k(.75, 0), k(1, 0), k(1, .72), k(.68, .72)), (k(0, .72), k(1, .72), k(1, 1), k(0, 1))): m.quad('body', *q, '#a8322a', out)
    m.quad('body', *[(c[0] + e * (u + .008), .69, c[1] + g * (u + .008)) for e, g in ((-1, -1), (1, -1), (1, 1), (-1, 1))], '#c23f34', (0, 1, 0))
    x = w - .012; m.quad('body', (x, 1.5, -5.3), (x, 1.5, -4.9), (x, 2.1, -4.9), (x, 2.1, -5.3), '#ece8da', (-1, 0, 0)); m.quad('body', (x - .003, 1.88, -5.3), (x - .003, 1.88, -4.9), (x - .003, 2.1, -4.9), (x - .003, 2.1, -5.3), '#b5392d', (-1, 0, 0)); m.quad('body', (x - .003, 1.62, -5.2), (x - .003, 1.62, -5.0), (x - .003, 1.82, -5.0), (x - .003, 1.82, -5.2), '#3a4a44', (-1, 0, 0))
    shutter_drum(m, z)
    back_door(m)
    m.sockets = {'window_half': [[1.1, 1., -D, 180]]}; return m

def shutter(gap=0., bent=False):
    """gap: how far it is open; a stuck one hangs a little crooked. bent: a scooter ran into it: a pit with steep sides and a flat, crumpled bottom, one slat torn loose, the right ends out of the rail"""
    m = Mesh(); w, H, n = 1.85, 2.75, 28; sl = (H - .12) / n; cx, cy, top = .45, .82, H - .3
    def edge(x, y): u = x - cx + .22 * (y - cy); return math.hypot(max(0, abs(u) - .2), max(0, abs(y - cy) - .2))       # distance from the flat bottom of the pit
    def pit(x, y): k = max(0, 1 - edge(x, y) / .34) if bent else 0.; return k * k * (3 - 2 * k)
    def out(x): return .11 * math.exp(-((x[1] - .95) / .2) ** 2) if bent else 0.                                   # how far the right ends slipped out of the rail
    def move(x, y):                     # rest place -> (x, y, z added)
        if gap: return x, y - .035 * x / w * (top - y) / (top - gap), 0.
        k = pit(x, y); return x - out((x, y)) * max(0, (x - 1.1) / .7), y - .085 * k, -.137 * k * (1 - .16 * (1 + math.sin(x * 17 + y * 9)) / 2) + (.034 * math.exp(-((edge(x, y) - .4) / .1) ** 2) if bent else 0) - (.05 * math.exp(-((x + 1.0) / .22) ** 2 - ((y - 1.45) / .16) ** 2) if bent else 0)
    def at(x, y, d): a, b, c = move(x, y); return np.array([a, b, -.12 + d + c])
    def nrm(x, y, bend): e = .02; v = np.cross(at(x + e, y, 0) - at(x - e, y, 0), at(x, y + e, 0) - at(x, y - e, 0)); v = v / np.linalg.norm(v); return v * [2.2, 2.2, 1] + np.array([0, bend, 0]) if bent else v + np.array([0, bend, 0])      # the pit is shallow: lean the light a little more
    def dirt(p, nn):
        x, y = p[0], p[1]; k = 1 - .13 * noise(x * 2, y) - .1 * noise(x * .7, y * 9, 2); low = math.exp(-max(0, y - gap - .12) / .2); r = min(.85, low * max(0, noise(x * 3, 0, 1) - .22) * 1.5); rust = RUST_TINT
        if bent:
            q = pit(x, y); k -= .3 * q * (.35 + .65 * min(1, max(0, (y - cy) / .5 + .5))) - .1 * q * (1 - q) * (y < cy); e = max(0, 1 - abs(q - .5) / .4) * max(0, noise(x * 9, y * 9, 4) - .5) * 1.5
            r = max(r, min(.85, e))
        return k * ((1 - r) + r * rust)
    m.shade = dirt; E = w - .05; TORN = 8
    for i in range(n):
        y = .12 + i * sl
        if y < gap: continue
        if y > top + .02: continue
        near = bent and abs(y + sl / 2 - cy) < .66; q = cx - .22 * (y - cy); X = [-E, -1.12, -.88, q - .68, q - .54, q - .42, q - .32, q - .2, q - .06, q + .08, q + .2, q + .32, q + .42, q + .54, q + .68, 1.35, E] if near else list(np.linspace(-E, E, (7 if gap else 11) if y - gap < .45 else 5))
        for a, b in zip(X, X[1:]):
            hi = y + sl; la = lb = y + sl * .17
            if bent and i == TORN and cx - .3 < (a + b) / 2 < cx + .42: m.quad('body', at(a, y, -.01), at(b, y, -.01), at(b, hi, -.01), at(a, hi, -.01), '#121415', (0, 0, 1)); continue
            m.quad('tint', at(a, y, 0), at(b, y, 0), at(b, lb, .024), at(a, la, .024), '#a4a6a4', (0, -.4, 1)); m.quad('tint', at(a, la, .024), at(b, lb, .024), at(b, hi, .0), at(a, hi, .0), '#eceeec', (0, 0, 1), [nrm(a, la, -.12), nrm(b, lb, -.12), nrm(b, hi, .55), nrm(a, hi, .55)])
        if gap: m.quad('tint', at(-E, y, -.012), at(E, y, -.012), at(E, y + sl, -.012), at(-E, y + sl, -.012), '#a5a7a5', (0, 0, -1))
    m.shade = None
    for j in (19, 21):                  # rows of air slots
        for k in range(13): x = -1.5 + k * .25; y = .12 + (j + .45) * sl; m.quad('body', *[at(u, v, .021) for u, v in ((x - .055, y), (x + .055, y), (x + .055, y + .022), (x - .055, y + .022))], '#23282a', (0, 0, 1))
    # adverts stuck on at eye level: one whole, one torn down to the glue. A bigger one shows the maker on the box
    def paper(x, y, u, v, col, d=.027): m.quad('body', *[at(p, q, d) for p, q in ((x, y), (u, y), (u, v), (x, v))], col, (0, 0, 1))
    s = 1.35 if not gap else 1.52
    paper(-1.42, s, -1.2, s + .13, '#d9c64a'); paper(-1.4, s + .075, -1.22, s + .11, '#b2382c', .029); paper(-1.4, s + .02, -1.27, s + .045, '#3a3a36', .029); paper(-1.1, s + .03, -.98, s + .1, '#cfcabb'); paper(1.05, s + .14, 1.27, s + .23, '#e9e6da'); paper(1.07, s + .165, 1.22, s + .205, '#2f5f9a', .029)
    if bent:                            # the torn slat hangs down on its left end; red paint and bare metal scraped upwards across the pit, one stroke per slat
        y = .12 + TORN * sl; P = [(x, y - .17 * k ** 1.3, .03 + .05 * k) for x, k in ((.2, 0), (.42, .3), (.64, .65), (.84, 1))]; m.shade = lambda p, n: 1 - .25 * noise(p[0] * 6, p[1] * 6, 2)
        for (a, p, d), (b, q, e) in zip(P, P[1:]):
            m.quad('tint', at(a, p + .014, d + .02), at(b, q + .014, e + .02), at(b, q + sl, e), at(a, p + sl, d), '#e6e8e6', (0, .2, 1)); m.quad('body', at(a, p, d), at(b, q, e), at(b, q + .014, e + .02), at(a, p + .014, d + .02), '#54595b', (0, -.4, 1))
        m.shade = None
        for x0, y0, x1, y1, r, col in ((.12, .45, .46, 1.2, .016, '#8f3a2e'), (.2, .4, .58, 1.12, .007, '#c4c8c8'), (.3, .5, .66, 1.05, .024, '#a03a2c'), (.4, .42, .8, 1.0, .008, '#4c5052'), (.52, .5, .82, .92, .011, '#c4c8c8')):
            for i in range(n):              # long thin scratches, each crossing several slats
                y = .12 + (i + .17) * sl; p, q = max(y, y0), min(y + sl * .83, y1)
                if q - p < .02 or i == TORN: continue
                u, v = (x0 + (x1 - x0) * (h - y0) / (y1 - y0) for h in (p, q)); d = lambda h: .0262 - .024 * (h - y) / (sl * .83); g, h = (r * min(1, 5 * min(c - y0, y1 - c) + .15) for c in (p, q)); m.quad('body', at(u - g, p, d(p)), at(u + g, p, d(p)), at(v + h, q, d(q)), at(v - h, q, d(q)), col, (0, 0, 1))
    # foot: aluminium bar with a rubber lip, two pulls and the lock plate
    def foot(mat, x0, y0, z0, x1, y1, z1, col, skip='k'):
        t = Mesh(); t.box(mat, x0, y0, z0, x1, y1, z1, col, skip)
        for r in t.v[mat]: r = list(r); r[1] = move(r[0], r[1])[1]; m.v.setdefault(mat, []).append(tuple(r))
    g = gap; foot('metal', -E, g + .025, -.15, E, g + .12, -.085, '#aab0b2', '' if gap else 'kb'); foot('metal', -E, g + .06, -.085, E, g + .078, -.079, '#7c8385', 'klr'); foot('body', -E, g, -.135, E, g + .025, -.1, '#1e2122', 't')
    for x in (-1.15, 1.15): foot('body', x - .1, g + .082, -.085, x + .1, g + .112, -.055, '#3a3f41')
    foot('metal', -.075, g + .035, -.085, .075, g + .112, -.066, '#d2d6d7'); foot('body', -.014, g + .055, -.066, .014, g + .095, -.063, '#16181a')
    if gap: y = move(.5, g)[1]; m.bar('body', (.5, y + .04, -.1), (.5, y - .3, -.1), .014, '#b8a57c'); m.box('body', .478, y - .36, -.122, .522, y - .3, -.078, '#c23a2a')      # pull rope with a red handle
    # rails: a channel, the slats run in the dark slot
    m.shade = lambda p, n: 1 - .3 * math.exp(-p[1] / .25)
    for x in (-1, 1):
        a, b = sorted((x * w, x * (w - .03))); m.box('metal', a, 0, -.17, b, H - .3, -.06, ALU, 'kbt'); a, b = sorted((x * (w - .03), x * (w - .08))); m.box('metal', a, 0, -.082, b, H - .3, -.07, '#cfd4d6', 'kbt'); m.box('metal', a, 0, -.17, b, H - .3, -.155, ALU, 'bt' if gap else 'kbt')
        if bent and x > 0: m.quad('body', (E - .15, .5, -.152), (E, .5, -.152), (E, 1.4, -.152), (E - .15, 1.4, -.152), '#1b1d1e', (0, 0, 1))
    # box over the opening: folded lower lip, seams, end plates, maker's plate
    f = grime(foot=0, rough=.2); m.shade = lambda p, n: f(p, n) * ((1 - r) + r * RUST_TINT if (r := max(0, 1 - (p[1] - H + .3) / .05) * max(0, noise(p[0] * 5, 1, 3) - .35) * 1.3) > 0 else 1.)
    X = np.linspace(-w, w, 5 if gap else 9); P = [(H - .3, -.075), (H - .3, .0), (H - .27, .02), (H - .24, .008), (H - .03, .008), (H - .012, .02), (H, .02)]
    for a, b in zip(X, X[1:]):
        for (p, c), (q, e) in zip(P, P[1:]): m.quad('tint', (a, p, c), (b, p, c), (b, q, e), (a, q, e), '#e3e5e2', (0, -.5, 1))
    m.quad('tint', (-w, H - .3, -.2), (w, H - .3, -.2), (w, H, -.2), (-w, H, -.2), '#c9cbc8', (0, 0, -1)); [m.quad('tint', (x * w, H - .3, -.2), (x * w, H - .3, .008), (x * w, H, .008), (x * w, H, -.2), '#d5d7d4', (x, 0, 0)) for x in (-1, 1)]; m.shade = None
    for x in (-.62, .62): m.quad('body', (x - .005, H - .24, .0095), (x + .005, H - .24, .0095), (x + .005, H - .03, .0095), (x - .005, H - .03, .0095), '#6c7072', (0, 0, 1))
    for q, x, y, u, v, col in ((.01, 1.3, H - .19, 1.62, H - .08, '#dfe3e2'), (.0115, 1.32, H - .125, 1.6, H - .095, '#2f5f9a'), (.0115, 1.32, H - .175, 1.5, H - .145, '#b2382c')): m.quad('body', (x, y, q), (u, y, q), (u, v, q), (x, v, q), col, (0, 0, 1))
    # switch: grey housing with a rain lid, up / stop / down, the pipe runs up to the box
    a, b = w + .005, w + .1; m.box('body', a, 1.05, 0, b, 1.25, .03, '#c9c8bf', 'k'); m.quad('body', (a, 1.262, .042), (b, 1.262, .042), (b, 1.27, 0), (a, 1.27, 0), '#aeb0aa', (0, 1, .2)); m.quad('body', (a, 1.262, .042), (b, 1.262, .042), (b, 1.245, .042), (a, 1.245, .042), '#97998f', (0, 0, 1))
    for y, col in ((1.2, '#3c8f5a'), (1.15, '#c23a2a'), (1.1, '#d8a93a')): m.box('body', a + .03, y - .018, .03, b - .03, y + .018, .041, col, 'kb')
    m.bar('body', (w + .05, 1.25, .012), (w + .05, H - .1, .012), .02, '#b9b6aa'); m.bar('body', (w + .05, H - .1, .012), (w, H - .1, .012), .02, '#b9b6aa'); return m
def shutter_half(): return shutter(1.25)
def shutter_dented(): return shutter(0, True)

# ---- upper floors
TRIM = '#cbc6b8'
def cells(m, mat, n, at, us, vs, col, out):
    """flat wall facing n with cuts at exactly us x vs; col(u, v) at the middle of a cell gives its colour, None leaves it open"""
    sg = 1 if n[1] == '+' else -1; pt = (lambda u, v: (at, v, u)) if n[0] == 'x' else (lambda u, v: (u, v, at))
    for a, b in zip(us, us[1:]):
        for c, d in zip(vs, vs[1:]):
            k = col((a + b) / 2, (c + d) / 2)
            if k: m.quad(mat, pt(a, c), pt(b, c), pt(b, d), pt(a, d), k, out)
def split(ks, step):                    # the marks ks with even cuts between them, none wider than step
    r = []
    for p, q in zip(ks, ks[1:]): n = max(1, math.ceil((q - p) / step - 1e-6)); r += [p + (q - p) * i / n for i in range(n)]
    return r + [ks[-1]]
def weather(s=0, dark=.3):              # bare concrete: cloudy, black mould on everything that lies flat and along top edges
    def f(p, n): k = 1 - .16 * noise(p[0] * 1.7 + s, p[1] * 2 + p[2], s) - .22 * max(0, noise(p[0] * 7, p[2] * 3, s + 2) - .5); return max(.4, k - (dark * (.55 + .6 * noise(p[0] * 5, p[2] * 6, s)) if n[1] > .5 else .3 if n[1] < -.5 else 0))
    return f

def shell(plain=False):                 # plain: nothing on the side walls that shows the same on every house (hole, crack, streaks, paint): the game draws the dirt by place. The two side walls and the back of one floor; the front is a separate part. Side walls: concrete frame, plastered brick set back between the columns
    m = Mesh(); H = [(-1.6, 1., -.4, 2.4), (.85, 1.75, 1.55, 2.35)]; B, c, e = 2.88, .36, .035; cols = [(-c, 0), (-4.18, -3.82), (-8.18, -7.82), (-D, -D + c)]; r = np.random.default_rng(5)
    for x in (-1, 1):
        n = 'x+' if x > 0 else 'x-'; o = (x, 0, 0); s = 4 + x; frame = grime(foot=.05, top=F + .5, s=s, rough=.16); X = x * W
        m.shade = frame; cells(m, 'body', n, X, split([-D, 0], 1.6), [B, F], lambda u, v: '#bab6ab', o)
        for a, b in cols: cells(m, 'body', n, X, [a, b], split([0, B], 1.), lambda u, v: '#bab6ab', o)
        for i, ((_, a), (b, _)) in enumerate(zip(cols[::-1], cols[::-1][1:])):
            q = X - x * e
            def shade(p, nn, s=s + i * 2): return 1. - .13 * noise(p[2], p[1] * .8, s) - .16 * math.exp(-p[1] / .4) - .12 * math.exp(-(B - p[1]) / .3)
            m.shade = shade; tone = ('#b3aea2', '#a9a59b', '#b8b1a2')[(i + (x > 0)) % 3]; cells(m, 'body', n, q, split([a, b], .75), split([0, B], .96), lambda u, v: tone, o)
            m.shade = None; m.quad('body', (X, B, a), (X, B, b), (q, B, b), (q, B, a), '#5f5c55', (0, -1, 0)); m.quad('body', (X, 0, a), (X, 0, b), (q, 0, b), (q, 0, a), '#8a867b', (0, 1, 0)); [m.quad('body', (X, 0, z), (q, 0, z), (q, B, z), (X, B, z), '#827e74', (0, 0, d)) for z, d in ((a, 1), (b, -1))]
            if plain: m.shade = None; continue
            side = lambda u, y, d=.004: (q + x * d, y, u); T = np.linspace(a + .3, b - .3, 4); runs(m, 'body', tone, shade, o, side, [(z + (r.random() - .5) * .5, .06 + .1 * r.random(), B, B - .7 - 1.7 * r.random(), .3 + .22 * r.random()) for z in T])          # black water from under the beam
            if i == (1 if x > 0 else 2):          # plaster off, brick behind
                z, y, C = a + 1.2, 1.15, ('#a85a46', '#8f4838', '#a05443', '#ad604b', '#98503f'); m.shade = lambda p, n: 1 - .25 * noise(p[1] * 6, p[2] * 6, 2); patch(m, side(z, y), (0, 0, 1), (0, 1, 0), o, .56, .46, 5, '#8d857a', 12, '#c2bdaf', jag=.3)
                for j in range(-3, 4):
                    w = .4 * math.sqrt(1 - (j / 4.2) ** 2) + .05 * math.sin(j * 2.3); e0 = -w + .03 * (j % 3); n0 = 0
                    while e0 < w - .06: l = min(.25, w - e0) if e0 > -w + .1 or j % 2 else .1; m.quad('body', side(z + e0, y + j * .09 - .037, .009), side(z + e0 + l, y + j * .09 - .037, .009), side(z + e0 + l, y + j * .09 + .037, .009), side(z + e0, y + j * .09 + .037, .009), C[(j * 3 + n0) % 5], o); e0 += l + .02; n0 += 1
            if i == (2 if x > 0 else 0):          # a leak painted over with a roller
                z, y = a + .35, 1.7; m.shade = lambda p, n: 1 - .16 * noise(p[1] * 3, p[2] * 8, 6); [m.quad('body', side(z + j * .2, y + v0, .006), side(z + j * .2 + .2, y + v0, .006), side(z + j * .2 + .2, y + v1, .006), side(z + j * .2, y + v1, .006), '#c9c8c0', o) for j, (v0, v1) in enumerate(((-.5, .42), (-.62, .5), (-.55, .56), (-.48, .47)))]
            m.shade = None
            if i == 1: continue          # a crack with a branch in the two outer bays
            f = q + x * .008; pts = [(b - .7, B)]
            while pts[-1][1] > 1.2: pts.append((pts[-1][0] + (r.random() - .5) * .5, pts[-1][1] - .35 - .3 * r.random()))
            crack(m, [(f, y, z) for z, y in pts], o, .016, '#57544c'); z, y = pts[2]; crack(m, [(f, y, z), (f, y - .2, z - .22), (f, y - .28, z - .5), (f, y - .55, z - .62)], o, .011, '#57544c')
    # back: kitchen and bathroom side with its pipes, gas water heater and greasy fan outlet
    m.shade = G = grime([(-1.7, -.3, 1.), (.75, 1.65, 1.75)], foot=.1, top=F + .5, s=4, rough=.1); hole = lambda u, v: None if any(a < u < c and b < v < d for a, b, c, d in H) else '#bdb9ae'
    cells(m, 'body', 'z-', -D, split([-W, -1.6, -.4, .85, 1.55, W], .45), split([0, 1., 1.75, 2.4, F], .8), lambda u, v: hole(u, v) if not (.85 < u < 1.55 and v > 1.75) else None, (0, 0, -1)); cells(m, 'body', 'z-', -D, [.85, 1.55], [2.35, 2.4], lambda u, v: '#bdb9ae', (0, 0, -1)); cells(m, 'body', 'z-', -D, [.85, 1.55], [2.4, F], lambda u, v: '#bdb9ae', (0, 0, -1))
    m.shade = weather(3)
    for a, b, c1, d in H:
        z, y = -D, -D + .12; [m.quad('body', *q, '#a5a197', o) for q, o in ((((a, b, z), (c1, b, z), (c1, b, y), (a, b, y)), (0, 1, 0)), (((a, d, z), (c1, d, z), (c1, d, y), (a, d, y)), (0, -1, 0)), (((a, b, z), (a, d, z), (a, d, y), (a, b, y)), (1, 0, 0)), (((c1, b, z), (c1, d, z), (c1, d, y), (c1, b, y)), (-1, 0, 0)))]
        m.box('body', a - .08, b - .07, -D - .09, c1 + .08, b, -D, SLAB, 'f'); m.box('body', a - .1, d + .02, -D - .11, c1 + .1, d + .08, -D, '#a5a197', 'f')
    m.shade = None; m.rod('body', (2.0, 0, -D - .07), (2.0, F, -D - .07), .05, '#c9c5b6', k=6, caps=False); m.rod('body', (.3, 0, -D - .06), (.3, F, -D - .06), .035, '#b9b5a8', k=6, caps=False); m.bar('body', (.3, .42, -D - .06), (1.95, .34, -D - .06), .05, '#c1bdae'); [m.box('body', x - .06, y, -D - .125 + (x < 1) * .02, x + .06, y + .045, -D, '#8f8b80', 'f') for x in (2.0, .3) for y in (.8, 2.7)]
    m.box('body', 1.62, 1.12, -D - .15, 1.9, 1.6, -D - .01, '#e2e0d8'); m.quad('body', (1.66, 1.17, -D - .152), (1.86, 1.17, -D - .152), (1.86, 1.23, -D - .152), (1.66, 1.23, -D - .152), '#4a4d4c', (0, 0, -1)); m.rod('metal', (1.76, 1.6, -D - .08), (1.76, 1.82, -D - .08), .035, ALU, k=6); m.bar('body', (1.7, .36, -D - .05), (1.7, 1.12, -D - .05), .022, '#b98b4e')
    m.box('metal', -.05, 2.6, -D - .12, .2, 2.82, -D, ALU, 'f'); [m.quad('body', (-.03, y, -D - .122), (.18, y, -D - .122), (.18, y + .03, -D - .122), (-.03, y + .03, -D - .122), '#4b4339', (0, 0, -1)) for y in (2.64, 2.7, 2.76)]
    runs(m, 'body', '#bdb9ae', G, (0, 0, -1), lambda u, y: (u, y, -D - .004), [(-1.66, .05, .95, .1, .5), (-.36, .05, .95, .2, .48), (.8, .045, 1.7, .6, .48), (.08, .11, 2.6, .9, .55, [1.05, .9, .7]), (-1.72, .05, 2.48, 1.4, .4), (-.28, .05, 2.48, 1.2, .42), (1.1, .07, 3.3, 2.5, .35)])
    m.sockets = {'window_half': [[-1., 1., -D, 180]], 'window_bath': [[1.2, 1.75, -D, 180]], 'ac': [[-1.9, .45, -D, 180]], 'up': [[0, F, 0]]}; return m

def shell_plain(): return shell(True)

def band(m, out=.06, wires=3.07):
    """floor line with a sloping top and a drip edge, the rain pipe, and the cables every old street has; they meet those of the next house"""
    m.shade = weather(7, .4); X = split([-W, W], .75)
    for a, b in zip(X, X[1:]): m.quad('body', (a, .03, out), (b, .03, out), (b, .15, out), (a, .15, out), TRIM, (0, 0, 1)); m.quad('body', (a, .15, out), (b, .15, out), (b, .2, 0), (a, .2, 0), TRIM, (0, 1, .5))
    m.shade = None; m.quad('body', (-W, 0, .02), (W, 0, .02), (W, .03, .02), (-W, .03, .02), '#77736a', (0, 0, 1)); m.quad('body', (-W, .03, .02), (W, .03, .02), (W, .03, out), (-W, .03, out), '#77736a', (0, -1, 0))
    x, z = W - .1, .1; m.shade = lambda p, n: .8 + .2 * noise(p[1], 0, 3); m.rod('body', (x, 0, z), (x, F, z), .042, '#d2cebf', k=6, caps=False); m.shade = None; m.rod('body', (x, 1.6, z), (x, 1.72, z), .05, '#bfbbab', k=6, caps=False); [m.box('body', x - .06, y, 0, x + .06, y + .035, .15, '#99958a', 'k') for y in (.7, 2.6)]
    for y, z0, sag, r, col in ((wires, .035, .022, .015, '#2c2e30'), (wires - .042, .03, .014, .009, '#c9c5b8')):
        P = [(x, y - sag * (i % 2), z0) for i, x in enumerate(np.linspace(-W, W, 7))]
        for (a, h, z), (b, g, _) in zip(P, P[1:]): m.quad('body', (a, h - r, z), (b, g - r, z), (b, g + r, z), (a, h + r, z), col, (0, 0, 1))
    for x in np.linspace(-W, W, 7)[2:-1:2]: m.box('body', x - .012, wires - .07, 0, x + .012, wires + .03, .045, '#8b8880', 'kb')

def surround(m, h, w=.09, out=.055):    # raised cement frame around a window
    a, b, c, d = h; q = lambda *p, n: m.quad('body', *p, TRIM, n)
    for x, y in ((a, a - w), (c, c + w)): l, r = sorted((x, y)); s = -1 if y < x else 1; q((l, b, out), (r, b, out), (r, d + w, out), (l, d + w, out), n=(0, 0, 1)); q((y, b, 0), (y, d + w, 0), (y, d + w, out), (y, b, out), n=(s, 0, 0)); q((x, b, 0), (x, d, 0), (x, d, out), (x, b, out), n=(-s, 0, 0))
    q((a, d, out), (c, d, out), (c, d + w, out), (a, d + w, out), n=(0, 0, 1)); q((a, d, 0), (c, d, 0), (c, d, out), (a, d, out), n=(0, -1, 0))
def ledge(m, x0, x1, y, out, th=.09, rise=.08, seg=.5, ends=True):
    """concrete slab over or under a window: top slopes to the street, a drip groove below its edge"""
    X = split([x0, x1], seg)
    for a, b in zip(X, X[1:]): m.quad('body', (a, y, out), (b, y, out), (b, y + th, out), (a, y + th, out), TRIM, (0, 0, 1)); m.quad('body', (a, y + th, out), (b, y + th, out), (b, y + th + rise, 0), (a, y + th + rise, 0), TRIM, (0, 1, .1))
    m.quad('body', (x0, y, 0), (x1, y, 0), (x1, y, out), (x0, y, out), TRIM, (0, -1, 0))
    if out > .2: m.quad('body', (x0 + .04, y - .002, out - .07), (x1 - .04, y - .002, out - .07), (x1 - .04, y - .002, out - .045), (x0 + .04, y - .002, out - .045), '#4c4a44', (0, -1, 0))
    for x, s in ((x0, -1), (x1, 1)): m.quad('body', (x, y, 0), (x, y, out), (x, y + th, out), (x, y + th + rise, 0), TRIM, (s, 0, 0))
DEEP = '#a79f92'                        # tint_1 again but darker: the same tiles in a second shade
def runs(m, mat, col, base, out, at, L):
    """rain streaks lying on a wall: (u, half width, top, bottom, strength[, tint]), dark in the middle of the top, fading to the wall's own shade `base` at the edges and the foot. at(u, y): point on the wall"""
    for u, w, y1, y0, k, *t in L:
        t = np.array(t[0]) if t else np.array([1, 1, 1]); c, b = at(u, y1), at(u + w * .3, y0); m.shade = lambda p, n: (base(p, n) if base else 1) * (t * (1 - k) if np.allclose(p, c) else 1)
        for s in (-1, 1): m.quad(mat, at(u + s * w, y1), c, b, at(u + w * .3 + s * w * .45, y0), col, out)
    m.shade = None
RUSTY = [1.12, .84, .66]                # tint of a rust stain
def bare(m, rows, z=.003):
    """wall tiles that fell off, cement behind: rows of (course, first tile, how many); a tile is .24 x .06 and every other course is half a tile over, as in the tile texture"""
    m.shade = lambda p, n: .98 - .2 * noise(p[0] * 9, p[1] * 7, 2) - .2 * (round(p[1] / .06 * 2) % 4 // 2)
    for j, a, n in rows: x = .24 * a + .12 * ((j + 1) % 2); y = j * .06; m.quad('body', (x, y, z), (x + .24 * n, y, z), (x + .24 * n, y + .06, z), (x, y + .06, z), '#a39d90', (0, 0, 1))
    m.shade = None; j, a, n = max(rows); x = .24 * a + .12 * ((j + 1) % 2); m.quad('body', (x, j * .06 + .05, z + .001), (x + .24 * n, j * .06 + .05, z + .001), (x + .24 * n, j * .06 + .06, z + .001), (x, j * .06 + .06, z + .001), '#5b574e', (0, 0, 1))
def spall(m, x, y, z, w, h, s=1):       # edge of a slab burst open by the rusting steel inside
    m.shade = lambda p, n: .95 - .3 * noise(p[0] * 11, p[1] * 9, s); patch(m, (x, y, z + .002), (1, 0, 0), (0, 1, 0), (0, 0, 1), w, h, s, '#91887a', 8, '#b9b2a3', jag=.5); m.shade = None; m.bar('body', (x - w * .8, y + h * .1, z + .006), (x + w * .75, y - h * .15, z + .004), .01, '#7d4a33')
def cabling(m, x, y):                   # cable TV box, its feed from the street cables and a coil nobody cut off
    B = '#2c2e30'; m.box('body', x - .07, y - .1, 0, x + .07, y + .1, .06, '#d9d6ca', 'k'); m.quad('body', (x - .05, y - .06, .061), (x + .05, y - .06, .061), (x + .05, y - .035, .061), (x - .05, y - .035, .061), '#4a6f96', (0, 0, 1))
    line = lambda P, z=.02, r=.009: [m.quad('body', (a - r * (d - b) / L, b + r * (c - a) / L, z), (c - r * (d - b) / L, d + r * (c - a) / L, z), (c + r * (d - b) / L, d - r * (c - a) / L, z), (a + r * (d - b) / L, b - r * (c - a) / L, z), B, (0, 0, 1)) for (a, b), (c, d) in zip(P, P[1:]) for L in [math.hypot(c - a, d - b)]]
    line([(x + .03, y + .1), (x + .035, 3.05)]); T = np.linspace(.35, 2 * math.pi + .2, 9); line([(x + .055 * math.sin(t) - .02, y - .24 + .14 * math.cos(t)) for t in T], .02, .007); line([(x + .05, y - .1), (x + .075, y - .5), (x + .06, 1.35), (x + .07, .2)], .012)

def front_wide():                       # one wide window in a deep concrete frame, darker tiles below it
    m = Mesh(); h = (-1.2, 1., 1.2, 2.4); m.shade = G = grime([(-1.44, 1.44, .93)], low=.2, foot=.16, top=F, s=1, rough=.08)
    col = lambda u, v: None if h[0] < u < h[2] and h[1] < v < h[3] else DEEP if abs(u) < 1.44 and v < 1. else WHITE
    cells(m, 'tint', 'z+', 0, split([-W, -1.44, -1.2, 1.2, 1.44, W], .3), [0, .32, .6, 1., 1.7, 2.4, 2.72, F], col, (0, 0, 1)); m.shade = None; m.wall('tint', 'z+', 0, *h[::2], *h[1::2], WHITE, [h], 9, .2); band(m)
    m.shade = weather(3); surround(m, h); ledge(m, -1.5, 1.5, 2.55, .5, .08, .1); ledge(m, -1.46, 1.46, .9, .13, .06, .045, .75)
    for x in (-1, 1):                   # side fins carry the slab; they stay clear of the window cage (1.32)
        a, b = sorted((x * 1.36, x * 1.45)); [m.quad('body', *q, TRIM, n) for q, n in ((((a, 1.0, .12), (b, 1.0, .12), (b, 2.55, .36), (a, 2.55, .36)), (0, 0, 1)), (((a, 1.0, 0), (a, 1.0, .12), (a, 2.55, .36), (a, 2.55, 0)), (-1, 0, 0)), (((b, 1.0, 0), (b, 1.0, .12), (b, 2.55, .36), (b, 2.55, 0)), (1, 0, 0)))]
    wall = lambda u, y: (u, y, .004); runs(m, 'tint', WHITE, G, (0, 0, 1), wall, [(-1.5, .055, 2.62, 1.2, .5), (1.5, .05, 2.62, 1.55, .45), (-1.49, .045, .95, .22, .5), (1.49, .05, .95, .24, .55), (.62, .06, 3.3, 2.76, .35), (-.8, .05, 3.3, 2.8, .3), (2.12, .07, 2.6, 1.75, .3, RUSTY), (2.12, .06, .7, .24, .32, RUSTY)])
    runs(m, 'tint', DEEP, G, (0, 0, 1), wall, [(-1.02, .06, .9, .3, .5), (.3, .07, .9, .26, .5), (.93, .05, .9, .42, .42)]); bare(m, [(6, -4, 1), (7, -4, 2), (8, -4, 2), (9, -4, 1)]); bare(m, [(50, 6, 1), (51, 5, 2), (52, 6, 1)])
    spall(m, .78, 2.585, .5, .2, .042, 3); spall(m, -1.36, 2.58, .5, .1, .036, 5); cabling(m, -1.86, 2.55)
    m.sockets = {'window_wide': [[0, 1., 0]], 'ac': [[1.62, .3, 0]], 'up': [[0, F, 0]]}; return m

def front_two():                        # two windows, tall concrete fins between them
    m = Mesh(); H = [(-1.65, 1., -.45, 2.4), (.45, 1., 1.65, 2.4)]; m.shade = G = grime([(-1.78, -.35, .93), (.35, 1.78, .93)], low=.2, foot=.16, top=F, s=5, rough=.08)
    col = lambda u, v: None if any(a < u < c and b < v < d for a, b, c, d in H) else DEEP if abs(u) < .36 else WHITE
    cells(m, 'tint', 'z+', 0, split([-W, -1.65, -.45, -.36, .36, .45, 1.65, W], .4), [0, .34, .62, 1., 1.7, 2.4, 2.75, F], col, (0, 0, 1)); m.shade = None; [m.wall('tint', 'z+', 0, *h[::2], *h[1::2], WHITE, [h], 9, .2) for h in H]; band(m)
    for h in H: m.shade = weather(h[0]); surround(m, h, .07); ledge(m, h[0] - .11, h[2] + (.11 if h[0] > 0 else .09), 2.47, .35, .07, .08, .7); ledge(m, h[0] - .11, h[2] + .11, .9, .12, .06, .045, .75)
    m.shade = grime(foot=.12, low=.2, top=F, s=9, rough=.2); z = .2
    for x in (-.27, 0, .27): cells(m, 'body', 'z+', z, [x - .035, x + .035], [.16, .9, 2., F], lambda u, v: '#d6d1c3', (0, 0, 1)); [cells(m, 'body', 'x+', x + s * .035, [0, z], [.16, 1.6, F], lambda u, v: '#cbc6b8', (s, 0, 0)) for s in (-1, 1)]
    m.shade = None
    for x in (-.135, .135):             # tied together at the sill, the middle and the lintel of the windows
        for y in (.88, 1.66, 2.46): a, b, z1 = x - .1, x + .1, .17; m.quad('body', (a, y, z1), (b, y, z1), (b, y + .1, z1), (a, y + .1, z1), '#c9c4b5', (0, 0, 1)); m.quad('body', (a, y + .1, 0), (b, y + .1, 0), (b, y + .1, z1), (a, y + .1, z1), '#8d897e', (0, 1, 0)); m.quad('body', (a, y, 0), (b, y, 0), (b, y, z1), (a, y, z1), '#807c72', (0, -1, 0))
    wall = lambda u, y: (u, y, .004); runs(m, 'tint', WHITE, G, (0, 0, 1), wall, [(-1.79, .05, 2.54, 1.3, .48), (1.79, .055, 2.54, 1.15, .52), (-1.76, .045, .95, .22, .5), (1.77, .045, .95, .25, .5), (.62, .06, .9, .24, .5), (1.1, .045, .9, .45, .4), (-.62, .05, .9, .26, .45), (-1.4, .05, .9, .4, .4), (1.02, .06, 3.3, 2.62, .32), (-1.2, .05, 3.3, 2.7, .3), (2.12, .07, 2.6, 1.75, .3, RUSTY), (2.12, .06, .7, .24, .32, RUSTY)])
    bare(m, [(7, 5, 1), (8, 5, 1), (9, 4, 2), (10, 5, 1)]); bare(m, [(47, -8, 1), (48, -8, 1)]); spall(m, 1.45, 2.503, .35, .17, .036, 3); spall(m, -.72, 2.5, .35, .1, .032, 6)
    m.shade = lambda p, n: .8 + .25 * noise(p[1] * 3, 0, 4); patch(m, (.0, .72, .203), (1, 0, 0), (0, 1, 0), (0, 0, 1), .034, .16, 2, '#8d8475', 6, jag=.5); m.shade = None; m.bar('body', (.005, .6, .207), (-.004, .84, .207), .012, '#8a4a2c'); cabling(m, -1.98, 2.3)
    m.sockets = {'window_half': [[-1.05, 1., 0], [1.05, 1., 0]], 'ac': [[-1.05, .22, 0]], 'up': [[0, F, 0]]}; return m

def cloth(m, x, y, z, C, col, rows=((0, 1),), cols=None):
    """washing: columns (x, top, bottom), folded like a fan, a little turned on the line, both sides; rows: bands from 0 (top) to 1 (hem), cols: a colour for each band"""
    p = lambda i, t: (x + C[i][0], y + C[i][1] + (C[i][2] - C[i][1]) * t, z + C[i][0] * .25 + (.022 if i % 2 else -.022) * (.35 + .65 * t))
    for i in range(len(C) - 1):
        for (t0, t1), c in zip(rows, cols or [col]): m.shade = lambda q, n, i=i: (1.03 if i % 2 else .88) - .1 * (q[1] < y - .5); q = [p(i, t1), p(i + 1, t1), p(i + 1, t0), p(i, t0)]; m.quad('body', *q, c, (0, 0, 1)); m.quad('body', *[(a, b, e - .006) for a, b, e in q], c, (0, 0, -1))
    m.shade = None
def shirt(m, x, y, z, col, rows=((0, 1),), cols=None):
    cloth(m, x, y, z, [(-.2, -.1, -.66), (-.09, -.045, -.68), (0, -.13, -.65), (.09, -.045, -.68), (.2, -.1, -.65)], col, rows, cols)
    for s in (-1, 1): q = [(x + s * u, y + v, z + s * u * .25) for u, v in ((.19, -.1), (.33, -.3), (.24, -.37), (.19, -.27))]; m.quad('body', *q, (cols or [col])[0], (0, 0, 1)); m.quad('body', *[(a, b, e - .006) for a, b, e in q], (cols or [col])[0], (0, 0, -1))
    m.quad('body', (x - .09, y - .047, z - .03), (x + .09, y - .047, z - .03), (x + .05, y - .15, z - .03), (x - .05, y - .15, z - .03), '#6d6f6e', (0, 0, 1)); m.bar('body', (x, y - .05, z - .01), (x, y + .045, z - .01), .009, '#3f6fa0')          # inside of the neck, hanger hook
def bush(m, c, r, rows, n, seed, leaf, flower):          # an egg covered with leaves like roof tiles, tips lifted; flowers scattered between them
    c, r = np.array(c, float), np.array(r, float); R = np.random.default_rng(seed); wild = lambda i, j: 1 + .16 * math.sin(i * 4.1 + j % n * 2.6 + seed)
    def at(i, j, k=1.): h = min(1, max(0, i / rows)) * math.pi; t = 2 * math.pi * j / n; return c + np.array([math.sin(h) * math.cos(t), math.cos(h), math.sin(h) * math.sin(t)]) * r * k * wild(i, j)
    for i in range(1, rows):
        for j in range(n):
            u = j + .5 * (i % 2); P = [at(i - 1, u), at(i, u + .5), at(i + 1.25, u, 1.18), at(i, u - .5)]; o = np.mean(P, 0) - c; pink = (2 * i + j + seed) % 5 in (0, 2); m.shade = lambda p, q, k=.82 + .3 * R.random(), i=i: k * (1.12 - .3 * i / rows); m.quad('body', *P, (flower if pink else leaf)[int(R.random() * 3)], o)
    m.shade = None
def front_balcony():                    # recessed balcony: pierced cement blocks in the low wall, steel rail, washing, sliding door behind
    m = Mesh(); d = -1.3; o = W - .3; h = (-1.2, .12, 1.2, 2.32); g = (-1.4, .34, 1.4, .74); m.shade = G = grime([(-o, o, .9)], low=.2, foot=.14, top=F, s=8, rough=.08)
    col = lambda u, v: None if (abs(u) < o and .9 < v < 2.85) or (g[0] < u < g[2] and g[1] < v < g[3]) else DEEP if abs(u) < o and v < .9 else WHITE
    cells(m, 'tint', 'z+', 0, split([-W, -o, g[0], g[2], o, W], .95), [0, .34, .74, .9, 1.8, 2.85, F], col, (0, 0, 1)); m.shade = lambda p, n: (.84 - .1 * noise(p[0] * 2, p[1] * 2)) * (1 - .22 * (p[1] > 2.9) - .15 * (p[2] < d + .01 and p[1] < .2))
    m.wall('tint', 'z-', -.14, -o, o, .1, .9, WHITE, [g], 9); m.wall('tint', 'z+', d, -o, o, .1, 2.95, WHITE, [h], 1.3, .15); [m.wall('tint', 'x-' if x > 0 else 'x+', x * o, d, 0, .1, 2.95, WHITE, step=1.4) for x in (-1, 1)]
    for x in (-1, 1): m.quad('tint', (x * o, .9, 0), (x * o, .9, -.14), (x * o, 2.85, -.14), (x * o, 2.85, 0), WHITE, (-x, 0, 0))
    m.quad('tint', (-o, 2.85, 0), (o, 2.85, 0), (o, 2.85, -.14), (-o, 2.85, -.14), WHITE, (0, -1, 0)); m.quad('tint', (-o, 2.85, -.14), (o, 2.85, -.14), (o, 2.95, -.14), (-o, 2.95, -.14), WHITE, (0, 0, -1))
    m.quad('body', (-o, .1, d), (o, .1, d), (o, .1, -.14), (-o, .1, -.14), '#9a5f4a', (0, 1, 0)); m.quad('body', (-o, 2.95, d), (o, 2.95, d), (o, 2.95, -.1), (-o, 2.95, -.1), '#dedacf', (0, -1, 0)); band(m)
    # pierced blocks (花磚): seven squares, each with a diamond between its four corners
    m.shade, k = None, (g[2] - g[0]) / 7; P = '#d3cdbd'
    for y, n in ((g[1], 1), (g[3], -1)): m.quad('body', (g[0], y, 0), (g[2], y, 0), (g[2], y, -.14), (g[0], y, -.14), '#a8a294', (0, n, 0))
    for i in range(8):
        x = g[0] + i * k; a, b = max(g[0], x - .022), min(g[2], x + .022); m.quad('body', (a, g[1], -.02), (b, g[1], -.02), (b, g[3], -.02), (a, g[3], -.02), P, (0, 0, 1)); [m.quad('body', (u, g[1], -.02), (u, g[3], -.02), (u, g[3], -.12), (u, g[1], -.12), '#a8a294', (s, 0, 0)) for u, s in ((a, -1), (b, 1)) if g[0] < u < g[2]]
    for i in range(7):
        c = np.array([g[0] + (i + .5) * k, (g[1] + g[3]) / 2]); Q = [c + v for v in np.array([[k / 2, 0], [0, .2], [-k / 2, 0], [0, -.2]])]
        for p, q in zip(Q, Q[1:] + Q[:1]): i0, i1 = c + (p - c) * .76, c + (q - c) * .76; m.quad('body', (*p, -.03), (*q, -.03), (*i1, -.03), (*i0, -.03), P, (0, 0, 1)); v = c - (p + q) / 2; m.quad('body', (*i0, -.03), (*i1, -.03), (*i1, -.11), (*i0, -.11), '#978f80', (v[0], v[1], 0))
    m.shade = weather(5); m.box('body', -o, .88, -.17, o, .94, .04, TRIM, 'lr'); m.shade = None
    m.rod('metal', (-o, 1.2, -.07), (o, 1.2, -.07), .03, STEEL, k=5, caps=False); m.bar('metal', (-o, 1.0, -.07), (o, 1.0, -.07), .025, STEEL)
    for x in np.linspace(-o + .1, o - .1, 6): m.box('metal', x - .017, .94, -.087, x + .017, 1.18, -.053, STEEL, 'bt')
    m.rod('metal', (-o, 2.45, -.75), (o, 2.45, -.75), .016, STEEL, k=4, caps=False); [m.box('metal', x - .006, 2.45, -.756, x + .006, 2.95, -.744, STEEL, 'bt') for x in (-1.1, 1.1)]
    y = 2.42; shirt(m, -1.5, y, -.75, '#ece8dc'); shirt(m, -.8, y, -.75, None, ((0, .42), (.42, .56), (.56, 1)), ('#5f86ab', '#e4e0d2', '#5f86ab'))
    for s in (-1, 1): cloth(m, -.2, y, -.75 - .02 * s, [(s * u, 0, v) for u, v in ((.0, -.3), (.03, -.84), (.1, -.86), (.17, -.83))][::s], '#454c5c')
    cloth(m, .42, y, -.75, [(-.22, .01, -.68), (-.11, .01, -.7), (0, .01, -.68), (.11, .01, -.7), (.22, .01, -.68)], None, ((0, .7), (.7, .8), (.8, 1)), ('#d9a9a0', '#f0e3d8', '#b9786c')); [m.box('body', x - .012, y - .05, -.76 + (x > .2) * .05, x + .012, y + .05, -.7 + (x > .2) * .05, c, 'kblrt') for x, c in ((.24, '#c94f43'), (.6, '#4a7fb5'))]
    runs(m, 'tint', DEEP, G, (0, 0, 1), lambda u, y: (u, y, .004), [(-1.86, .05, .88, .22, .5), (1.5, .05, .88, .3, .48), (1.88, .05, .88, .22, .5)]); runs(m, 'tint', WHITE, G, (0, 0, 1), lambda u, y: (u, y, .004), [(-1.3, .06, 3.3, 2.88, .34), (.55, .05, 3.3, 2.9, .3), (2.12, .07, 2.6, 1.75, .3, RUSTY)])
    m.rod('body', (1.62, .1, -.42), (1.62, .42, -.42), .13, '#8a4a34', .17, 6, False); [m.bar('body', (1.62, .4, -.42), q, .028, '#6f5a40') for q in ((1.56, 1.2, -.34), (1.7, 1.15, -.2))]                                  # bougainvillea (九重葛) in the corner, over the rail and down the front
    L, P = ('#3f6a31', '#517c3b', '#355a2a'), ('#a8336c', '#bd4a83', '#b03f78')
    bush(m, (1.58, 1.33, -.28), (.3, .24, .24), 5, 8, 1, L, P); bush(m, (1.64, 1.04, -.03), (.25, .23, .125), 4, 6, 5, L, P); bush(m, (1.7, .76, .04), (.15, .2, .07), 4, 5, 3, L, P)
    m.rod('body', (0, 2.95, -.55), (0, 2.88, -.55), .14, '#f4f1e4', .11, 6); m.sockets = {'door_balcony': [[0, .12, d]], 'ac': [[-1.4, .1, -1.05, 90]], 'up': [[0, F, 0]]}; return m

# ---- windows: origin is the bottom middle of the opening, on the wall face
def pane(w, h, n, mull=.045, z=-.13, col=ALU, tint=None, rail=None):
    m = Mesh(); a = -w / 2; f = .05; r = np.random.default_rng(int(w * 100 + h * 10)); C = tint or ('#33454b', '#2c3d43', '#3a4c50', '#30424a')
    m.box('metal', a, 0, z - .06, -a, f, z + .05, col, 'kb'); m.box('metal', a, h - f, z - .06, -a, h, z + .05, col, 'kt'); m.box('metal', a, 0, z - .06, a + f, h, z + .05, col, 'kl'); m.box('metal', -a - f, 0, z - .06, -a, h, z + .05, col, 'kr'); s = (w - 2 * f) / n
    for i in range(n):
        x, zz = a + f + i * s, z - .02 - .025 * (i % 2); k = C[i % len(C)]; m.shade = lambda p, q: 1.1 - .35 * (p[1] / h) - .1 * noise(p[0] * 3, p[1] * 2)
        m.quad('glass', (x, f, zz), (x + s, f, zz), (x + s, h - f, zz), (x, h - f, zz), k, (0, 0, 1)); m.shade = None
        for u in (x, x + s - mull): m.box('metal', u, f, zz, u + mull, h - f, zz + .025, col, 'kbt')
        for v in (f, h - f - mull): m.box('metal', x, v, zz, x + s, v + mull, zz + .024, col, 'klr')
        if rail: m.box('metal', x, rail, zz, x + s, rail + mull, zz + .024, col, 'klr')
    return m
def window_wide(): return pane(2.4, 1.4, 4)
def window_half(): return pane(1.2, 1.4, 2)
def window_bath(): return pane(.7, .6, 2, .03, col='#d9dbd8', tint=('#8fa3a0', '#859a98'))
def door_balcony(): return pane(2.4, 2.2, 3, .06, z=-.08, rail=.85)

def grille(w):                          # 鐵窗: a steel cage outside the window with a small tin roof
    m = Mesh(); a, h, d = w / 2 + .1, 1.6, .55; b0 = -.12; m.shade = lambda p, n: 1 - .25 * noise(p[0] * 6, p[1] * 5); c = '#dfe1de'; t = .022
    for y in (b0, b0 + .5, h - .35, h): m.bar('tint', (-a, y, d), (a, y, d), .032, c); [m.bar('tint', (x * a, y, .0), (x * a, y, d), .032, c) for x in (-1, 1)]
    n = round(2 * a / .125); [m.bar('tint', (x, b0, d), (x, h, d), t if abs(x) < a - .01 else .034, c) for x in np.linspace(-a, a, n + 1)]
    for x in (-a, a): [m.bar('tint', (x, b0, z), (x, h, z), t, c) for z in np.linspace(.02, d, 5)[:-1]]
    for z in np.linspace(.06, d - .06, 4): m.bar('tint', (-a, b0, z), (a, b0, z), t, c)
    for i in range(round(w / 1.2)):     # hoop pattern in the middle row, one per window sash
        cx = -w / 2 + .6 + i * 1.2; T = np.linspace(0, 2 * math.pi, 13); [m.bar('tint', (cx + .2 * math.cos(p), .82 + .2 * math.sin(p), d + .02), (cx + .2 * math.cos(q), .82 + .2 * math.sin(q), d + .02), .02, c) for p, q in zip(T, T[1:])]
    m.shade = lambda p, n: 1 - .2 * noise(p[0] * 3, p[2] * 4); m.tin((-a - .08, h + .3, .0), (a + .08, h + .3, .0), (0, -.24, d + .2), (0, 1, .32), '#a8b8b0', 'body', .16, .018, bits=1); m.shade = None
    m.rod('body', (-w * .3, b0 + .02, .3), (-w * .3, b0 + .2, .3), .08, '#9a5a40', .11, 8); r = np.random.default_rng(3)
    for i in range(7): t0 = i * .9; m.quad('body', (-w * .3, b0 + .18, .3), (-w * .3 + .05 * math.cos(t0 + 1), b0 + .38, .3 + .05 * math.sin(t0 + 1)), (-w * .3 + .2 * math.cos(t0), b0 + .48, .3 + .15 * math.sin(t0)), (-w * .3 + .05 * math.cos(t0 - 1), b0 + .36, .3 + .05 * math.sin(t0 - 1)), ('#4f7d3c', '#6a9450')[i % 2], (0, 1, .4)); m.quad('body', (-w * .3, b0 + .175, .3), (-w * .3 + .05 * math.cos(t0 + 1), b0 + .375, .3 + .05 * math.sin(t0 + 1)), (-w * .3 + .2 * math.cos(t0), b0 + .475, .3 + .15 * math.sin(t0)), (-w * .3 + .05 * math.cos(t0 - 1), b0 + .355, .3 + .05 * math.sin(t0 - 1)), '#44692f', (0, -1, -.4))
    return m
def grille_wide(): return grille(2.4)
def grille_half(): return grille(1.2)

# ---- pieces shared by the air conditioners and the water tanks
def tri(m, mat, P, N, col):
    """one triangle, turned to face its normals"""
    P = [np.asarray(p, float) for p in P]; N = [np.asarray(n, float) for n in N]; g = np.cross(P[1] - P[0], P[2] - P[0])
    if np.linalg.norm(g) < 1e-10: return
    if g @ sum(N) < 0: P = P[::-1]; N = N[::-1]
    for p, n in zip(P, N): n = n / np.linalg.norm(n); m.v.setdefault(mat, []).append((*p, *n, p[0] + p[2], -p[1], *np.clip(lin(col) * (m.shade(p, n) if m.shade else 1), 0, 1)))
def turn(m, mat, c, prof, col, k=24, axis='y', sharp=50, t0=0., t1=2 * math.pi):
    """profile [(radius, height)] turned around an axis through c, rounded over wherever the profile bends less than `sharp` degrees"""
    T = np.linspace(t0, t1, k + 1); ax, u, v = {'y': ((0, 1, 0), (0, 0, 1), (1, 0, 0)), 'x': ((1, 0, 0), (0, 1, 0), (0, 0, 1)), 'z': ((0, 0, 1), (1, 0, 0), (0, 1, 0))}[axis]; ax, u, v = map(np.array, (ax, u, v)); d = lambda t: math.cos(t) * u + math.sin(t) * v
    S = [np.array([h1 - h0, r0 - r1]) / math.hypot(r1 - r0, h1 - h0) for (r0, h0), (r1, h1) in zip(prof, prof[1:])]; c = np.array(c, float); lim = math.cos(math.radians(sharp))
    for i, ((r0, h0), (r1, h1)) in enumerate(zip(prof, prof[1:])):
        a = S[i] + S[i - 1] if i and S[i] @ S[i - 1] > lim else S[i]; b = S[i] + S[i + 1] if i + 1 < len(S) and S[i] @ S[i + 1] > lim else S[i]
        for p, q in zip(T, T[1:]):
            A, B, C, E = c + d(p) * r0 + ax * h0, c + d(q) * r0 + ax * h0, c + d(q) * r1 + ax * h1, c + d(p) * r1 + ax * h1; na, nb, nc, ne = d(p) * a[0] + ax * a[1], d(q) * a[0] + ax * a[1], d(q) * b[0] + ax * b[1], d(p) * b[0] + ax * b[1]
            tri(m, mat, (A, B, C), (na, nb, nc), col); tri(m, mat, (A, C, E), (na, nc, ne), col)
def pipe(m, mat, pts, r, col, k=6, bend=.05, end=True):
    """tube through the points, every corner a rounded elbow"""
    P = [np.array(p, float) for p in pts]; Q = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); e = min(bend, lu * .45, lv * .45); s, t = b + u / lu * e, b + v / lv * e; Q += [s, (s + t) / 4 + b / 2, t]
    Q.append(P[-1]); D = [np.subtract(b, a) / np.linalg.norm(np.subtract(b, a)) for a, b in zip(Q, Q[1:])]; x, _ = m.frame(Q[0], Q[1]); R = []
    for i, q in enumerate(Q):
        d = D[0] if i == 0 else D[-1] if i == len(Q) - 1 else D[i - 1] + D[i]; d = d / np.linalg.norm(d); x = x - d * (x @ d); x /= np.linalg.norm(x); y = np.cross(d, x); R.append([x * math.cos(t) + y * math.sin(t) for t in np.linspace(0, 2 * math.pi, k + 1)])
    for i in range(len(Q) - 1):
        for a, b, c, d in zip(R[i], R[i][1:], R[i + 1][1:], R[i + 1]): m.quad(mat, Q[i] + a * r, Q[i] + b * r, Q[i + 1] + c * r, Q[i + 1] + d * r, col, a + b, [a, b, c, d])
    if end: [tri(m, mat, (Q[-1], Q[-1] + a * r, Q[-1] + b * r), [D[-1]] * 3, col) for a, b in zip(R[-1], R[-1][1:])]
def iron(m, mat, a, b, u, v, w, col, t=.006, bits=2):
    """angle iron from a to b: two plates along the unit directions u and v, their shared corner on the line a-b; bits: pieces along it, so rust can fade"""
    a, b, u, v = (np.array(q, float) for q in (a, b, u, v))
    if bits > 1: [iron(m, mat, lerp(a, b, i / bits), lerp(a, b, (i + 1) / bits), u, v, w, col, t, 1) for i in range(bits)]; return
    for p, n in ((u, v), (v, u)): m.quad(mat, a, a + p * w, b + p * w, b, col, -n); m.quad(mat, a + n * t, a + p * w + n * t, b + p * w + n * t, b + n * t, col, n); m.quad(mat, a + p * w, a + p * w + n * t, b + p * w + n * t, b + p * w, col, p)
def old_iron(joints=(), s=0., most=.85, reach=.09, span=None):
    """paint or zinc that has rusted, worst at the joints (heights; span: half width and half depth, rails rust at their ends only)"""
    def f(p, n): r = max([math.exp(-abs(p[1] - j) / reach) for j in joints] or [0]) * (.1 + 1.1 * noise(p[0] * 7, p[2] * 7, s)) * (1 if span is None else min(1, .12 + max(abs(p[0]) / span[0], abs(p[2]) / span[1]) ** 6 * .9)) + .8 * max(0, noise(p[0] * 5 + p[1] * 9, p[2] * 5, s) - .55); r = min(most, r); return (1 - .16 * noise(p[0] * 9, p[1] * 7, s)) * (1 - r + r * np.array([.62, .3, .16]))
    return f

# ---- air conditioners: origin on the wall, bottom of the unit
def ac_split():
    m = Mesh(); w, h, z0, z1, e = .405, .55, .12, .435, .022; I, O = '#e3e1d6', '#d5d2c5'; T = 2 * math.pi
    def dirt(p, n): k = .93 - .22 * noise(p[0] * 3, p[1] * 3, 2) - .3 * math.exp(-max(0, p[1]) / .06) * (.4 + noise(p[0] * 6, p[2] * 6, 1)); r = .8 * math.exp(-max(0, p[1]) / .05) * max(0, noise(p[0] * 8, p[2] * 5, 4) - .3) * 1.6; return k * (1 - r + r * np.array([.7, .42, .25]))
    m.shade = dirt; c = np.array([-.115, .272]); R, r2 = .225, .238; x0, x1, y0, y1 = -w + e, .15, 0., h - .03
    # front, fan side: a plate with a round hole, a pressed rim, a dark well with the blades in it
    A = sorted([*np.linspace(0, T, 20, endpoint=False), *[math.atan2(y - c[1], x - c[0]) % T for x in (x0, x1) for y in (y0, y1)]]); A.append(A[0] + T); d = lambda t: np.array([math.cos(t), math.sin(t)])
    def edge(t): u = d(t); s = min([((x1 if u[0] > 0 else x0) - c[0]) / u[0] if abs(u[0]) > 1e-6 else 9, ((y1 if u[1] > 0 else y0) - c[1]) / u[1] if abs(u[1]) > 1e-6 else 9]); return c + u * s
    at = lambda t, r, z: (*(c + d(t) * r), z)
    for p, q in zip(A, A[1:]):
        m.shade = dirt; m.quad('body', at(p, r2, z1), at(q, r2, z1), (*edge(q), z1), (*edge(p), z1), I, (0, 0, 1)); o = (*d((p + q) / 2), .8); m.quad('body', at(p, r2, z1), at(q, r2, z1), at(q, R, z1 + .012), at(p, R, z1 + .012), I, o)
        m.shade = None; u = -np.array(o); m.quad('body', at(p, R, z1 + .012), at(q, R, z1 + .012), at(q, R - .012, z1 - .07), at(p, R - .012, z1 - .07), '#6d6f6b', (u[0], u[1], 0)); tri(m, 'body', (at(p, R, z1 - .07), at(q, R, z1 - .07), (*c, z1 - .07)), [(0, 0, 1)] * 3, '#23282a')
    m.shade = lambda p, n: .75 + .9 * math.hypot(p[0] - c[0], p[1] - c[1])
    for i in range(3):                  # blades: broad at the tip, twisted
        t = i * T / 3 + .5; r = (.05, .13, .205); lo = [at(t - .10, r[0], z1 - .062), at(t - .30, r[1], z1 - .064), at(t - .12, r[2], z1 - .066)]; hi = [at(t + .75, r[0], z1 - .026), at(t + .95, r[1], z1 - .03), at(t + 1.32, r[2], z1 - .04)]
        for j in (0, 1): m.quad('body', lo[j], lo[j + 1], hi[j + 1], hi[j], '#7e8789', (0, 0, 1))
    m.shade = None; turn(m, 'body', (*c, z1), [(.058, -.06), (.05, -.022), (0, -.016)], '#646d70', 10, 'z')
    m.shade = lambda p, n: 1 - .25 * noise(p[0] * 9, p[1] * 9, 3); zz = lambda r: z1 + .016 + .014 * (1 - (r / R) ** 2)     # wire guard, slightly domed
    for r, k in ((.055, 10), (.112, 16), (.168, 20)):
        for p, q in zip(np.linspace(0, T, k + 1), np.linspace(0, T, k + 1)[1:]):
            for a, b in ((-.0045, 0), (0, .0045)): m.quad('body', at(p, r + a, zz(r) + (a == 0) * .005), at(q, r + a, zz(r) + (a == 0) * .005), at(q, r + b, zz(r) + (b == 0) * .005), at(p, r + b, zz(r) + (b == 0) * .005), '#cfcdc3', (*(d(p) * np.sign(a + b)), 1))
    for i in range(12):
        t = i * T / 12; s = np.array([-math.sin(t), math.cos(t), 0]) * .0035; P = [np.array(at(t, r, zz(r) + .003)) for r in (.055, .15, R)]
        for a, b in zip(P, P[1:]): m.quad('body', a - s, a + s, b + s, b - s, '#cfcdc3', (0, 0, 1))
    tri_c = [at(t, .056, zz(.03) + .004) for t in np.linspace(0, T, 11)]; [tri(m, 'body', ((*c, zz(0) + .006), a, b), [(0, 0, 1)] * 3, '#d8d6cb') for a, b in zip(tri_c, tri_c[1:])]
    # front, compressor side: seam, louvres that throw a shadow, name plate, coloured energy label
    m.shade = dirt; m.wall('body', 'z+', z1, x1, w - e, 0, h - .03, I, step=.26); m.shade = None; m.quad('body', (x1 - .002, .01, z1 + .001), (x1 + .003, .01, z1 + .001), (x1 + .003, y1, z1 + .001), (x1 - .002, y1, z1 + .001), '#77766e', (0, 0, 1))
    for y in np.arange(.235, .47, .034): m.quad('body', (.18, y, z1 + .001), (.355, y, z1 + .001), (.355, y + .02, z1 + .001), (.18, y + .02, z1 + .001), '#34393a', (0, 0, 1)); m.quad('body', (.18, y + .024, z1), (.355, y + .024, z1), (.355, y + .009, z1 + .014), (.18, y + .009, z1 + .014), I, (0, 1, 1))
    f = z1 + .002; [m.quad('body', (a, b, f), (u, b, f), (u, v, f), (a, v, f), col, (0, 0, 1)) for a, b, u, v, col in ((.19, .125, .27, .2, '#eceae0'), (.197, .18, .263, .193, '#3f7f5c'), (.197, .135, .235, .172, '#d9a13a'), (.29, .15, .35, .185, '#a4a7a5'))]
    # rounded corners, sides, back, lid with a lip
    m.shade = dirt; B = (0, .07, h - .03)
    for x in (-1, 1):
        for a, b in zip(B, B[1:]): m.quad('body', (x * (w - e), a, z1), (x * w, a, z1 - e), (x * w, b, z1 - e), (x * (w - e), b, z1), I, (x, 0, 1), [(0, 0, 1), (x, 0, 0), (x, 0, 0), (0, 0, 1)])
        m.wall('body', 'x+' if x > 0 else 'x-', x * w, z0, z1 - e, 0, h - .03, O, step=.26)
    m.shade = None; m.box('body', -w, 0, z0, w, h - .03, z1 - e, '#8f8f88', 'lrtf'); m.shade = dirt; g = .006; lid = [(-w - g, z0 - g), (w + g, z0 - g), (w + g, z1 - e), (w - e, z1 + g), (-w + e, z1 + g), (-w - g, z1 - e)]; q = .014
    for (a, b), (u, v) in zip(lid, lid[1:] + lid[:1]):
        o = np.array([a + u, .0, b + v - 2 * (z0 + z1) / 2]); s = lambda x, z: (x - math.copysign(q, x), z - math.copysign(q, z - .27)); m.quad('body', (a, h - .034, b), (u, h - .034, v), (u, h - .008, v), (a, h - .008, b), O, o); (a2, b2), (u2, v2) = s(a, b), s(u, v); m.quad('body', (a, h - .008, b), (u, h - .008, v), (u2, h + .003, v2), (a2, h + .003, b2), '#ebe9df', o + [0, 1, 0]); tri(m, 'body', ((a2, h + .003, b2), (u2, h + .003, v2), (0, h + .008, .27)), [(0, 1, 0)] * 3, '#e6e4d9')
    # left side: grab hole and coil slots; right side: valve cover, two brass valves, taped copper pipes into the wall, grey drain pipe
    m.shade = None
    for z in np.arange(.15, .39, .03): m.quad('body', (-w - .001, .06, z), (-w - .001, .06, z + .017), (-w - .001, .47, z + .017), (-w - .001, .47, z), '#4a4f4f', (-1, 0, 0))
    m.shade = dirt; m.box('body', w, .2, .17, w + .03, .42, .37, O, 'l'); m.shade = None
    for z, y in ((.23, .13), (.31, .1)): m.rod('body', (w, y, z), (w + .045, y, z), .016, '#b08d4a', k=6)
    m.shade = lambda p, n: 1 - .3 * noise(p[0] * 20 + p[2] * 25, p[1] * 25, 1)
    for z, y, x, r in ((.31, .1, .05, .021), (.23, .13, .085, .021)): pipe(m, 'body', [(w + .03, y, z), (w + x, y, z), (w + x, .04 + y * .3, z - .06), (w + x, .02 + y * .4, .04), (w + x, -.12, .024), (w + x, -.3, .024)], r, '#e4e1d3', k=6, bend=.04)
    m.shade = None; pipe(m, 'body', [(w, .165, .2), (w + .02, .165, .16), (w + .02, .1, .02), (w + .02, -.22, .014)], .007, '#3b3e40', k=4, bend=.03)
    for y in (-.09, -.23): m.box('body', w + .022, y, .0, w + .112, y + .014, .048, '#b9bdbd', 'k')
    # brackets of angle iron: post on the wall, arm, brace, bolts; rubber feet between arm and unit
    m.shade = old_iron((-.02, -.33), 2)
    for x in (-1, 1): X = x * .305; iron(m, 'metal', (X, -.355, .0), (X, -.004, .0), (-x, 0, 0), (0, 0, 1), .038, '#a9adab'); iron(m, 'metal', (X, -.012, .0), (X, -.012, .498), (-x, 0, 0), (0, -1, 0), .038, '#a9adab'); m.bar('metal', (X - x * .006, -.32, .02), (X - x * .006, -.04, .4), .012, '#a9adab', .03)
    m.shade = None
    for x in (-1, 1): [m.rod('metal', (x * .287, y, .006), (x * .287, y, .018), .011, '#8d8f8d', k=6) for y in (-.31, -.1)]; [m.box('body', x * .287 - .025, -.014, z - .025, x * .287 + .025, .0, z + .025, '#2f3233', 't') for z in (.17, .39)]
    return m

def ac_window():                        # sits in the wall under a small tin roof
    m = Mesh(); w, h, z = .33, .43, .42; C = '#d8d4c6'; f = z - .045
    def dirt(p, n): r = min(.8, .9 * math.exp(-max(0, p[1]) / .04) * noise(p[0] * 7, p[2] * 7, 6) + .5 * max(0, noise(p[0] * 9, p[2] * 9, 3) - .55) * math.exp(-max(0, p[1]) / .2)); return (.92 - .22 * noise(p[0] * 3, p[1] * 3 + p[2] * 3, 6)) * (1 - r + r * np.array([.66, .38, .22]))
    m.shade = dirt; hole = (-w + .03, .04, w - .03, h - .045); m.wall('body', 'z+', z, -w, w, 0, h, C, [hole], step=.34, deep=.045)
    for s, n in ((-1, 'x-'), (1, 'x+')): m.wall('body', n, s * w, 0, z, 0, h, C, step=.22)
    m.quad('body', (-w, h, 0), (w, h, 0), (w, h, z), (-w, h, z), C, (0, 1, 0)); m.quad('body', (-w, 0, 0), (w, 0, 0), (w, 0, z), (-w, 0, z), '#8d8a80', (0, -1, 0))
    # the coil: fins stand in front of a dark back, copper bends at one end, two flat guard bars across
    m.shade = None; a, b, c, d = hole; m.quad('body', (a, b, f), (c, b, f), (c, d, f), (a, d, f), '#2c3132', (0, 0, 1)); m.shade = lambda p, n: 1 - .35 * noise(p[0] * 8, p[1] * 8, 2) - .25 * math.exp(-(p[1] - b) / .05)
    for x in np.linspace(a + .012, c - .075, 25): m.quad('body', (x, b, f + .016), (x + .0115, b, f + .004), (x + .0115, d, f + .004), (x, d, f + .016), '#aeb4b3', (.5, 0, 1))
    for y in np.linspace(b + .03, d - .06, 4):
        q = [(c - .07, y, f + .008), (c - .034, y, f + .013), (c - .018, y + .018, f + .014), (c - .034, y + .036, f + .013), (c - .07, y + .036, f + .008)]; [m.rod('body', p, r, .0065, '#a8704a', k=3, caps=False) for p, r in zip(q, q[1:])]
    m.shade = dirt
    for y in (.155, .285): m.quad('body', (a, y, z - .004), (c, y, z - .004), (c, y + .012, z - .004), (a, y + .012, z - .004), C, (0, 0, 1)); m.quad('body', (a, y, z - .004), (c, y, z - .004), (c, y, z - .016), (a, y, z - .016), '#77746a', (0, -1, 0))
    for s in (-1, 1):                   # side louvres: dark slot under a pressed lip
        for y in np.arange(.1, .36, .052): X = s * (w + .001); m.shade = None; m.quad('body', (X, y, .13), (X, y, .37), (X, y + .024, .37), (X, y + .024, .13), '#3b3f3e', (s, 0, 0)); m.shade = dirt; m.quad('body', (X, y + .034, .13), (X, y + .034, .37), (X + s * .016, y + .014, .37), (X + s * .016, y + .014, .13), C, (s, 1, 0))
    # wooden frame that closes the hole in the wall, with putty; drip hose; name plate
    m.shade = lambda p, n: 1 - .4 * noise(p[0] * 12, p[1] * 12, 1)
    for q in ((-w - .035, -.0, 0, -w, h + .035, .022), (w, -.0, 0, w + .035, h + .035, .022), (-w, h, 0, w, h + .035, .022)): m.box('body', *q, '#a58f70', 'k')
    m.shade = None; pipe(m, 'body', [(.2, .0, .37), (.2, -.05, .36), (.21, -.12, .03), (.21, -.3, .012)], .009, '#c9c7bb', k=5, bend=.04); m.quad('body', (-.29, .394, z + .002), (-.19, .394, z + .002), (-.19, .42, z + .002), (-.29, .42, z + .002), '#8f9694', (0, 0, 1))
    m.shade = old_iron((-.02, -.32), 5)
    for s in (-1, 1): X = s * .285; iron(m, 'metal', (X, -.335, 0), (X, -.003, 0), (-s, 0, 0), (0, 0, 1), .032, '#a9adab'); iron(m, 'metal', (X, -.003, 0), (X, -.003, .438), (-s, 0, 0), (0, -1, 0), .034, '#a9adab'); m.bar('metal', (X - s * .008, -.3, .016), (X - s * .008, -.03, .36), .01, '#a9adab', .024)
    # tin roof: ribs run to the front, folded strip against the wall, front edge turned down, held by two struts
    m.shade = old_iron((.66,), 1, .5, .05); r = lambda z: .655 - .13 * z / .56
    m.tin((-w - .08, .655, 0), (w + .08, .655, 0), (0, -.13, .56), (0, 1, .23), '#a5b5ae', 'body', .13, .015, bits=2); m.quad('body', (-.41, .675, .004), (.41, .675, .004), (.41, .66, .04), (-.41, .66, .04), '#b9beb9', (0, 1, .5))
    for s in (-1, 1): m.bar('body', (s * .36, r(0) - .012, .0), (s * .36, r(.55) - .012, .55), .016, '#8d9491'); m.bar('body', (s * .36, .47, .006), (s * .36, r(.4) - .02, .4), .012, '#8d9491'); m.bar('body', (s * .36, .45, .006), (s * .36, .64, .006), .016, '#8d9491', .01)
    m.bar('body', (-.4, r(.54) - .014, .54), (.4, r(.54) - .014, .54), .014, '#8d9491'); return m

# ---- roof
RUSTY = np.array([.72, .47, .33])
def sheeting(m, a, b, down, n, col='#f2f3f1', pitch=.24, h=.03, bits=3, clear=(), under='#9fa19e', screws=()):
    """corrugated roof sheets: like Mesh.tin, plus single clear plastic bays (`clear`, rib numbers), a slightly different tone per sheet of four ribs, and rows of screws at these parts of the slope"""
    a, b, down, n = (np.array(v, float) for v in (a, b, down, n)); n /= np.linalg.norm(n); L = np.linalg.norm(b - a); e = (b - a) / L; k = max(1, round(L / pitch)); p = L / k; base = m.shade; f = down / np.linalg.norm(down)
    for i in range(k):
        w = [(0, 0), (.52, 0), (.64, h), (.88, h), (1, 0)]; own = i in clear; t = 1 - .055 * ((i // 4 * 7) % 4 == 1) - .03 * ((i // 4) % 3 == 0) - .05 * (i % 4 == 3); P = [a + e * (i + x) * p + n * y for x, y in w]
        for q, (u, v) in enumerate(zip(P, P[1:])):
            m.shade = (lambda x, n: (.72 + .28 * noise(x[0] * 2.4, x[2] * 2.4))) if own else lambda x, n, t=t: base(x, n) * t
            for j in range(1 if own else bits): c = 1 if own else bits; m.quad('body' if own else 'tint', u + down * j / c, v + down * j / c, v + down * (j + 1) / c, u + down * (j + 1) / c, '#aab7a6' if own else col, n)
            m.shade = None; m.quad('body' if own else 'tint', *[x - n * .004 for x in (u, v, v + down, u + down)], '#dfe6d2' if own else under, -n)
        if i % 2 == 0 and not own:
            for y in screws: c = a + e * (i + .76) * p + n * (h + .002) + down * y; m.quad('body', c - e * .017 - f * .017, c + e * .017 - f * .017, c + e * .017 + f * .017, c - e * .017 + f * .017, '#6d5648', n)
    m.shade = base

def patch(m, c, u, v, n, ru, rv, seed, col, k=10, rim=None, lift=.003, jag=.3):
    """a flat patch with a broken edge around c, k (even) points, u and v its two directions; rim: colour of the raised edge of the paint or plaster around it"""
    c, u, v, n = (np.array(x, float) for x in (c, u, v, n)); R = [1 - jag * (.5 + .5 * math.sin(i * 2.4 + seed * 1.7)) * (.4 + .6 * (i * 5 + seed) % 3 / 2) for i in range(k)]
    ring = lambda s, y: [c + n * y + u * ru * r * s * math.cos(2 * math.pi * i / k) + v * rv * r * s * math.sin(2 * math.pi * i / k) for i, r in enumerate(R)]
    for s, y, q in ([(1 + .05 / min(ru, rv) * .5, 0, rim)] if rim else []) + [(1, lift if rim else 0, col)]:
        P = ring(s, y); o = c + n * y; [m.quad('body', o, P[i], P[i + 1], P[(i + 2) % k], q, n) for i in range(0, k, 2)]
def crack(m, P, n, w, col):             # a line of filler along points P on a surface facing n
    P = [np.array(p, float) for p in P]; n = np.array(n, float); D = [np.cross(n, P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]) for i in range(len(P))]; D = [d / np.linalg.norm(d) * w * (.35 if i in (0, len(P) - 1) else 1) for i, d in enumerate(D)]
    for a, b, d, e in zip(P, P[1:], D, D[1:]): m.quad('body', a - d, a + d, b + e, b - e, col, n)
def crate(m, x, z, w, d, h, kind, seed):        # 保麗龍箱: vegetables in a white foam box, against the wall
    t = .03; W1, S1 = '#dcdcd4', '#4b3a2c'; m.shade = lambda p, n: 1.04 - .22 * noise(p[0] * 6, p[1] * 7 + p[2] * 5, seed) - .35 * math.exp(-p[1] / .04)
    x0, x1, z0, z1 = x - w / 2, x + w / 2, z - d / 2, z + d / 2; m.box('body', x0, 0, z0, x1, h, z1, W1, 'bt'); m.shade = None; s = h - .045
    O = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; I = [(x0 + t, z0 + t), (x1 - t, z0 + t), (x1 - t, z1 - t), (x0 + t, z1 - t)]
    for i in range(4): j = (i + 1) % 4; m.quad('body', *[(p[0], h, p[1]) for p in (O[i], O[j], I[j], I[i])], '#ebebe4', (0, 1, 0)); mid = np.array([x, 0, z]) - [(I[i][0] + I[j][0]) / 2, 0, (I[i][1] + I[j][1]) / 2]; m.quad('body', (I[i][0], h, I[i][1]), (I[j][0], h, I[j][1]), (I[j][0], s, I[j][1]), (I[i][0], s, I[i][1]), '#b9b8ae', mid)
    m.quad('body', *[(p[0], s, p[1]) for p in I], S1, (0, 1, 0))
    def leaf(a, b, wd, col, tip=.15):   # one blade, both sides
        a, b = np.array(a), np.array(b); e = b - a; q = np.cross(e, [0, 1, 0]); q = np.array([1., 0, 0]) if np.linalg.norm(q) < 1e-6 else q / np.linalg.norm(q); o = np.cross(q, e); o = o if o[1] > 0 else -o; k = a + e * .55 + np.array([0, .22 * np.linalg.norm(e[[0, 2]]), 0])
        for sg, c in ((1, col), (-1, col)): m.shade = (lambda p, n: .78 + .5 * min(1, max(0, (p[1] - s) / .2))) if sg > 0 else (lambda p, n: .62); m.quad('body', a, k + q * wd / 2, b, k - q * wd / 2, c, o * sg)
    if kind == 'lettuce':
        for i in range(3):
            cx, cz = x0 + w * (i + .5) / 3, z + .02 * (-1) ** i
            for j in range(6): t0 = j * 2.4 + i + seed; r, y = (.12, .12) if j < 4 else (.05, .18); leaf((cx, s, cz), (cx + r * math.cos(t0), s + y, cz + r * math.sin(t0)), .13, ('#7fae4e', '#6b9c43', '#93bd5c')[(i + j) % 3])
    else:                               # spring onions
        for i in range(10): cx, cz = x0 + .08 + (w - .16) * (i % 5) / 4, z + (.055 if i < 5 else -.055); t0 = i * 2.1 + seed; leaf((cx, s, cz), (cx + .07 * math.cos(t0), s + .27 + .06 * math.sin(i * 3.3), cz + .06 * math.sin(t0)), .034, ('#4f8a45', '#639c50')[i % 2])
    m.shade = None

def roof_flat():                        # green waterproof floor inside a one metre wall; everything on the roof stands on y = 0
    m = Mesh(); h, t = 1.0, .15; i, k = W - t, -D + t; m.shade = grime([(-W, W, h)], foot=.1, top=h, s=11); m.wall('tint', 'z+', 0, -W, W, 0, h, WHITE, step=.35)
    m.shade = grime(foot=0, top=h, s=4, rough=.14); m.wall('body', 'z-', -D, -W, W, 0, h, '#bdb9ae', step=.4); [m.wall('body', n, x, -D, 0, 0, h, '#b3b0a7', step=.4, up=.5) for n, x in (('x+', W), ('x-', -W))]
    dry, wet = grime(foot=.25, top=h, s=13, rough=.18), lambda p, n: .98 - .3 * noise(p[0] * 2 + 1, p[2] * 2, 6) - .2 * math.exp(-p[1] / .07)     # the paint goes a hand up the walls, with an uneven brushed edge
    def inner(a, b, n):
        a, b = np.array(a), np.array(b); c = max(1, round(np.linalg.norm(b - a) / .7)); T = [.25 + .018 * math.sin(q * 2.7 + a[0] * 3) * (0 < q < c) for q in range(c + 1)]; pt = lambda q, y: (a[0] + (b[0] - a[0]) * q / c, y, a[1] + (b[1] - a[1]) * q / c)
        for q in range(c):
            m.shade = wet; m.quad('body', pt(q, 0), pt(q + 1, 0), pt(q + 1, T[q + 1]), pt(q, T[q]), '#5a8a72', n); m.shade = dry
            for u, v in ((0, .5), (.5, 1)): y = lambda j, w: T[j] + (h - T[j]) * w; m.quad('body', pt(q, y(q, u)), pt(q + 1, y(q + 1, u)), pt(q + 1, y(q + 1, v)), pt(q, y(q, v)), '#c6c2b6', n)
    inner((-i, -t), (i, -t), (0, 0, -1)); inner((-i, k), (i, k), (0, 0, 1)); inner((i, k), (i, -t), (-1, 0, 0)); inner((-i, k), (-i, -t), (1, 0, 0))
    m.shade = lambda p, n: (1.08 if n[1] > .5 else .82) - .3 * noise(p[0] * 2, p[2] * 2, 14); g = .022                                            # coping stones with a small slope to both sides
    def cope(a, b, o0, o1, ax):         # from a to b along x or z; o0, o1: its two long edges
        c = max(1, round((b - a) / 1.5)); mid = (o0 + o1) / 2; P = lambda u, o, y: (u, y, o) if ax == 'x' else (o, y, u); N = lambda o: (0, 0, o - mid) if ax == 'x' else (o - mid, 0, 0)
        for q in range(c):
            u, v = a + (b - a) * q / c, a + (b - a) * (q + 1) / c; v -= .014 * (q < c - 1)
            for o in (o0, o1): r = mid + (o - mid) * .55; m.quad('body', P(u, o, h + .04), P(v, o, h + .04), P(v, r, h + .06), P(u, r, h + .06), '#b0ada3', (0, 1, 0)); m.quad('body', P(u, o, h - .0), P(v, o, h - .0), P(v, o, h + .04), P(u, o, h + .04), '#a5a299', N(o))
            m.quad('body', P(u, mid + (o0 - mid) * .55, h + .06), P(v, mid + (o0 - mid) * .55, h + .06), P(v, mid + (o1 - mid) * .55, h + .06), P(u, mid + (o1 - mid) * .55, h + .06), '#b0ada3', (0, 1, 0))
            if q < c - 1: m.quad('body', P(v, o0, h + .036), P(v + .014, o0, h + .036), P(v + .014, o1, h + .036), P(v, o1, h + .036), '#4d4b46', (0, 1, 0))
        for o, d in ((o0, 1), (o1, -1)): m.quad('body', P(a, o, h), P(b, o, h), P(b, o + d * (.05 if ax == 'x' else .02), h), P(a, o + d * (.05 if ax == 'x' else .02), h), '#77756d', (0, -1, 0))
    cope(-W, W, -t - g, .05, 'x'); cope(-W, W, -D - .04, k + g, 'x'); [cope(k + g, -t - g, *sorted((x * W, x * (i - g))), 'z') for x in (-1, 1)]
    X, Z = np.array([-i, -i + .2, -1.3, -.65, 0, .65, 1.3, i - .2, i]), np.array([k, k + .2, *np.linspace(k + .8, -t - .8, 16), -t - .2, -t])
    def floor(p, n):                    # sun-bleached in the middle, dirt along the walls, water stands by the drain
        e = min(i - abs(p[0]), -t - p[2], p[2] - k); return 1.08 - .24 * noise(p[0] * 2.2, p[2] * 1.9, 9) - .4 * math.exp(-e / .12) - .34 * math.exp(-((p[0] - 1.6) ** 2 + (p[2] + .9) ** 2) / .5)
    m.shade = floor
    for a, b in zip(X, X[1:]):
        for c, d in zip(Z, Z[1:]): m.quad('body', (a, .004, c), (b, .004, c), (b, .004, d), (a, .004, d), '#5f8f77', (0, 1, 0))
    m.shade = lambda p, n: .96 - .2 * noise(p[0] * 9, p[2] * 1.5, 3)
    for x0, z0, x1, z1 in ((.3, -2.9, 1.25, -2.05), (-1.9, -5.95, -.75, -5.35), (.12, -8.3, .9, -7.2)):          # later coats of paint: rolled on in lanes, so the ends are uneven
        L = np.linspace(x0, x1, 4); [m.quad('body', (u, .007, z0 - .07 * (j % 2)), (v, .007, z0 - .07 * (j % 2)), (v, .007, z1 + .09 * (j == 1)), (u, .007, z1 + .09 * (j == 1)), '#4d826a', (0, 1, 0)) for j, (u, v) in enumerate(zip(L, L[1:]))]
    for x, z, a, b, q in ((-.6, -1.75, .62, .3, 1), (.0, -2.25, .2, .12, 4), (-1.5, -3.1, .26, .5, 2), (.4, -3.9, .66, .3, 6), (1.68, -4.7, .24, .6, 3), (-.4, -5.0, .3, .2, 9), (-.7, -7.1, .6, .42, 7), (-.05, -6.6, .17, .12, 5), (1.72, -7.6, .22, .5, 8), (-1.8, -8.9, .2, .6, 4)):
        m.shade = lambda p, n, x=x, z=z, a=a, b=b: 1.04 - .3 * math.hypot((p[0] - x) / a, (p[2] - z) / b) - .16 * noise(p[0] * 6, p[2] * 6, 4); patch(m, (x, .01, z), (1, 0, 0), (0, 0, 1), (0, 1, 0), a, b, q, '#aaa598', 12 if a * b > .06 else 8, '#86b39b', jag=.55)                    # paint flaked off down to the cement
    m.shade = None; crack(m, [(-2.05, .012, -4.1), (-1.5, .012, -4.25), (-1.0, .012, -4.0), (-.5, .012, -4.4), (-.05, .012, -4.6)], (0, 1, 0), .02, '#a9b3a2'); J = [-3., -6., -9.]
    for z in J: m.quad('body', (-i, .016, z - .014), (i, .016, z - .014), (i, .016, z + .014), (-i, .016, z + .014), '#39584a', (0, 1, 0))
    for z0, z1 in zip([-t, *J], [*J, k]): m.quad('body', (-.012, .016, z1 + .014 * (z1 != k)), (.012, .016, z1 + .014 * (z1 != k)), (.012, .016, z0 - .014 * (z0 != -t)), (-.012, .016, z0 - .014 * (z0 != -t)), '#39584a', (0, 1, 0))
    x, z = i - .14, -t - .16; m.quad('body', (x - .11, .017, z - .11), (x + .11, .017, z - .11), (x + .11, .017, z + .11), (x - .11, .017, z + .11), '#2c3a34', (0, 1, 0)); m.lathe('body', (x, .017, z), [(.075, 0), (.075, .025), (.05, .055), (0, .065)], '#8b8f8c', 8)                           # drain with a dome grate
    F = '#bdb9ac'; crack(m, [(-i + .004, .27, -2.2), (-i + .004, .5, -2.32), (-i + .004, .72, -2.2), (-i + .004, h, -2.3)], (1, 0, 0), .022, F); crack(m, [(i - .004, .27, -5.3), (i - .004, .55, -5.2), (i - .004, .78, -5.4), (i - .004, h, -5.3)], (-1, 0, 0), .025, F); crack(m, [(.5, .27, -t - .004), (.58, .6, -t - .004), (.47, h, -t - .004)], (0, 0, -1), .022, F)              # filled cracks in the wall
    x, y, V = -i + .03, .34, '#93a9b5'; m.rod('body', (x, y, -10.9), (x, y, -.75), .017, V, k=5, caps=False); m.rod('body', (x, y, -.75), (x, .62, -.75), .017, V, k=5, caps=False); [m.box('body', -i, y - .025, z - .015, x + .021, y + .025, z + .015, '#6f7a80', 'l') for z in (-1.3, -3.6, -6.6)]      # water pipe on the wall, up to a brass tap
    m.bar('body', (x, .6, -.75), (x + .1, .6, -.75), .026, '#b08d43'); m.bar('body', (x + .09, .6, -.75), (x + .09, .54, -.75), .022, '#b08d43'); m.box('body', x + .03, .625, -.785, x + .05, .64, -.715, '#a23a30')
    crate(m, -1.2, -t - .2, .6, .34, .27, 'lettuce', 1); crate(m, -.52, -t - .19, .56, .32, .25, 'onion', 2)
    m.sockets = {'stair_house': [[0, 0, -8.6]], 'water_tank': [[-1., 0, -10.6], [1., 0, -10.6]], 'roof_tin': [[0, 0, 0]], 'tin_room': [[0, 0, -4.2]]}; return m

def stair_house():                      # 樓梯間: 2.8 wide, 3.2 deep, 2.4 high, flat top holds a water tank
    m = Mesh(); w, d, h = 1.4, 3.2, 2.4; f = .22; hole, win = (-.95, .05, -.05, 2.05), (.35, 1.2, 1.05, 1.8); m.shade = grime([(-w, w, h), (.3, 1.1, 1.17)], foot=.3, low=f, top=h, s=15)
    m.wall('tint', 'z+', 0, -w, w, f, h, WHITE, [hole, win], .42, .12); m.wall('tint', 'z-', -d, -w, w, f, h, WHITE, step=.7); [m.wall('tint', n, x, -d, 0, f, h, WHITE, step=.65) for n, x in (('x+', w), ('x-', -w))]
    m.shade = lambda p, n: .92 - .3 * noise(p[0] * 3 + p[2] * 3, p[1], 3) - .25 * math.exp(-p[1] / .06); s = .018; C = '#8f8c83'                    # cement foot
    m.box('body', -w - s, 0, 0, -.95, f, s, C, 'bk'); m.box('body', -.05, 0, 0, w + s, f, s, C, 'bk'); [m.box('body', *((w, 0, -d) if x > 0 else (-w - s, 0, -d)), *((w + s, f, 0) if x > 0 else (-w, f, 0)), C, 'bf' + ('l' if x > 0 else 'r')) for x in (-1, 1)]; m.box('body', -w - s, 0, -d - s, w + s, f, -d, C, 'bf')
    e = .18; X0, X1, Z0, Z1 = -w - e, w + e, -d - e, .45; q = .035; m.shade = grime(rough=.35, foot=0, s=16); E = '#a5a299'                       # roof slab: bent edge on top, drip edge below
    ring = lambda o, y: [(X0 + o, y, Z1 - o), (X1 - o, y, Z1 - o), (X1 - o, y, Z0 + o), (X0 + o, y, Z0 + o)]; A, B, T = ring(0, h), ring(0, h + .14 - q), ring(q, h + .14); U = ring(.07, h)
    for k, n in enumerate(((0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0))): j = (k + 1) % 4; m.quad('body', A[k], A[j], B[j], B[k], E, n); m.quad('body', B[k], B[j], T[j], T[k], '#b4b1a7', (n[0], 1, n[2])); m.quad('body', A[k], A[j], U[j], U[k], '#6f6d66', (0, -1, 0))
    m.quad('body', *U, '#bab7ac', (0, -1, 0)); m.shade = lambda p, n: 1.08 - .3 * noise(p[0] * 2, p[2] * 2, 5) - .3 * (max(abs(p[0]), abs(p[2] + 1.45)) > 1.5); x, z = [X0 + q, 0, X1 - q], [Z0 + q, -2.2, -.9, Z1 - q]; [m.quad('body', (a, h + .14, c), (b, h + .14, c), (b, h + .14, g), (a, h + .14, g), '#5f8f77', (0, 1, 0)) for a, b in zip(x, x[1:]) for c, g in zip(z, z[1:])]
    m.shade = lambda p, n: 1 - .2 * noise(p[0] * 6, p[2] * 6, 4); [patch(m, (a, h + .146, c), (1, 0, 0), (0, 0, 1), (0, 1, 0), u, v, q, '#aaa598', 10, '#86b39b', jag=.5) for a, c, u, v, q in ((-.75, -.45, .5, .3, 1), (.85, -1.0, .32, .5, 6))]                                 # the same green paint as the roof, flaking
    m.shade = None; G = '#3f5a60'                                          # steel door in its frame: two pressed panels, louvres at the foot, lever, hinges
    for a, b in ((-.95, -.89), (-.11, -.05)): m.box('body', a, .05, -.12, b, 2.05, .012, G, 'kb')
    m.box('body', -.89, 1.99, -.12, -.11, 2.05, .012, G, 'klrt'); m.shade = grime(low=.05, foot=.3, rough=.16, s=17); m.quad('body', (-.89, .05, -.07), (-.11, .05, -.07), (-.11, 1.99, -.07), (-.89, 1.99, -.07), '#5b7f86', (0, 0, 1))
    m.box('body', -.79, 1.2, -.07, -.21, 1.86, -.052, '#6b9198', 'k'); m.box('body', -.79, .62, -.07, -.21, 1.0, -.052, '#6b9198', 'k'); m.shade = None
    m.quad('body', (-.76, .16, -.068), (-.24, .16, -.068), (-.24, .5, -.068), (-.76, .5, -.068), '#1f2c30', (0, 0, 1)); [m.quad('body', (-.76, y, -.045), (-.24, y, -.045), (-.24, y + .05, -.066), (-.76, y + .05, -.066), '#7da1a7', (0, .4, 1)) for y in (.165, .235, .305, .375, .445)]
    m.rod('metal', (-.18, 1.08, -.07), (-.18, 1.08, -.01), .016, STEEL, k=5, caps=False); m.bar('metal', (-.165, 1.08, -.01), (-.3, 1.08, -.01), .022, STEEL); m.box('metal', -.21, .99, -.07, -.15, 1.14, -.062, STEEL, 'k')
    m.shade = grime(foot=.1, rough=.25); m.box('body', -1.05, 0, 0, .05, .05, .3, CEMENT, 'kb'); m.box('body', .3, 1.13, 0, 1.1, 1.18, .07, '#aaa79d', 'k'); m.box('body', .28, 1.84, 0, 1.12, 1.89, .16, '#b4b1a7', 'k'); m.shade = None      # step, window sill and hood
    m.box('body', -.56, 2.16, 0, -.44, 2.28, .03, '#d6d4ca', 'k'); m.rod('body', (-.5, 2.22, .03), (-.5, 2.22, .1), .035, '#f6f0d2', .05, 6); m.box('body', -.51, 2.28, 0, -.49, h, .015, '#c9c5b6', 'kbt')                             # lamp over the door
    m.rod('body', (w + .05, 0, -1.7), (w + .05, h, -1.7), .024, '#8fa7b8', k=5, caps=False); [m.box('body', w, y, -1.735, w + .08, y + .025, -1.665, '#7d8488', 'l') for y in (.6, 1.8)]                                                    # water pipe to the tank
    x = -w; m.box('body', x - .025, 1.75, -1.85, x, 2.05, -1.45, '#c9c7be', 'r'); m.quad('body', (x - .026, 1.78, -1.82), (x - .026, 1.78, -1.48), (x - .026, 2.02, -1.48), (x - .026, 2.02, -1.82), '#2a2d2c', (-1, 0, 0)); [m.quad('body', (x - .05, y, -1.82), (x - .05, y, -1.48), (x - .028, y + .045, -1.48), (x - .028, y + .045, -1.82), '#d6d4cb', (-1, .4, 0)) for y in (1.785, 1.845, 1.905, 1.965)]      # air vent
    m.rod('body', (-1.1, h, -d - .05), (-1.1, .08, -d - .05), .038, '#c3c0b2', k=6, caps=False); [m.box('body', -1.15, y, -d - .1, -1.05, y + .03, -d, '#8d8a80', 'f') for y in (.7, 1.9)]                   # rain pipe at the back
    x, a, b, I = -w - .22, -.95, -.55, '#8a5a44'; [m.rod('body', (x, .3, z), (x, h + .24, z), .02, I, k=4, caps=False) for z in (a, b)]; [m.rod('body', (x, y, a), (x, y, b), .014, I, k=3, caps=False) for y in np.arange(.5, 2.62, .34)]; [m.rod('body', (x, y, z), (-w, y, z), .014, I, k=3, caps=False) for y in (.6, 2.1) for z in (a, b)]             # rusty ladder to the tank, clear of the slab
    m.shade = lambda p, n: 1 - .25 * noise(p[1] * 8, p[2] * 8, 2); patch(m, (w + .003, .62, -2.62), (0, 0, 1), (0, 1, 0), (1, 0, 0), .42, .34, 2, '#8d857a', 12, '#cfcabd', jag=.2)                                                                                                     # plaster off, brick behind
    [m.quad('body', (w + .009, y, z), (w + .009, y, z + l), (w + .009, y + .058, z + l), (w + .009, y + .058, z), c, (1, 0, 0)) for y, z, l, c in ((.47, -2.86, .2, '#a85a46'), (.47, -2.64, .2, '#8f4838'), (.54, -2.93, .17, '#a05443'), (.54, -2.74, .2, '#ad604b'), (.54, -2.52, .19, '#98503f'), (.61, -2.86, .2, '#93493a'), (.61, -2.64, .2, '#a65845'), (.61, -2.42, .1, '#9c5140'), (.68, -2.9, .15, '#a85a46'), (.68, -2.73, .2, '#984d3c'), (.68, -2.51, .15, '#a05443'), (.75, -2.82, .17, '#9c5140'), (.75, -2.63, .2, '#ad604b'), (.82, -2.71, .16, '#93493a'))]
    m.shade = lambda p, n: 1.05 - .3 * noise(p[0] * 9, p[1] * 5, 2); q = .006                                                                                              # faded red paper round the door, a switch box, a broom
    for a, b, c, d in ((-1.1, .95, -.99, 1.8), (-.01, .95, .1, 1.8), (-.78, 2.075, -.22, 2.15)): m.quad('body', (a, b, q), (c, b, q), (c, d, q), (a, d, q), '#b4483c', (0, 0, 1))
    for a in (-1.045, .045): [m.quad('body', (a - .03, y, q + .004), (a, y - .045, q + .004), (a + .03, y, q + .004), (a, y + .045, q + .004), '#c9a24f', (0, 0, 1)) for y in (1.1, 1.37, 1.64)]
    m.shade = None; m.box('body', .14, 1.36, 0, .27, 1.62, .06, '#c4c7c2', 'k'); m.box('body', .16, 1.42, .06, .25, 1.52, .066, '#3d4446', 'k'); m.rod('body', (.205, 1.62, .025), (.205, h, .025), .012, '#c9c5b6', k=3, caps=False)
    m.rod('body', (1.18, 1.12, .03), (1.0, .26, .15), .012, '#b98f56', k=3, caps=False); m.bar('body', (1.0, .27, .15), (.957, .024, .18), .05, '#a5813f', .2)
    m.sockets = {'window_bath': [[.7, 1.2, 0]], 'water_tank': [[0, h + .14, -1.7]]}; return m

def roof_tin():                         # 鐵皮屋頂: open steel frame over the whole roof, gable to the street; eaves 2.4, ridge 3.4
    m = Mesh(); e, r, x1, z0, z1 = 2.4, 3.4, W + .12, -D - .25, .35; P, B, white = '#6f7b80', '#7d888c', '#e6e9e6'
    def old(p, n):                      # rust creeps up from the eaves, dust runs down in stripes
        u = min(1, abs(p[0]) / x1); k = 1.02 - .13 * noise(p[0] * 3, p[2] * .8) - .16 * u * noise(p[2] * 6, 0); c = u ** 3 * max(0, noise(p[2] * 2.3, 1, 4) - .3) * 1.1 + .5 * max(0, noise(p[2] * 1.1, p[0] * 2, 8) - .8); return k * (1 - c + c * RUSTY)
    m.shade = old
    for s in (-1, 1): sheeting(m, (0, r, z0), (0, r, z1), (s * x1, e - r, 0), (s * (r - e), x1, 0), clear=(11, 36), screws=(.2, .6, .95))
    m.shade = lambda p, n: 1 - .2 * noise(p[2] * 3, p[0] * 9); sl = (r - e) / x1; Q = [z0 - .01 + (z1 - z0 + .02) * i / 5 for i in range(6)]                         # ridge cap in five lengths, edges turned down over the ribs
    for i, (a, b) in enumerate(zip(Q, Q[1:])):
        y = .062 + .006 * (i % 2)
        for s in (-1, 1): m.quad('tint', (0, r + y, a), (0, r + y, b), (s * .24, r + y - .24 * sl - .01, b), (s * .24, r + y - .24 * sl - .01, a), white, (s * .4, 1, 0)); m.quad('tint', (0, r + y - .004, a), (0, r + y - .004, b), (s * .24, r + y - .24 * sl - .014, b), (s * .24, r + y - .24 * sl - .014, a), '#9fa19e', (-s * .4, -1, 0)); m.quad('tint', (s * .24, r + y - .24 * sl - .01, a), (s * .24, r + y - .24 * sl - .01, b), (s * .25, r - .25 * sl, b), (s * .25, r - .25 * sl, a), '#c6c9c6', (s, 0, 0))
    m.shade = None
    for z, o in ((z1, 1), (z0, -1)):    # flashing along the gable ends
        for s in (-1, 1): p = lambda x, y: (s * x, r - x * sl + y, z + o * .012); m.quad('tint', p(0, .05), p(x1, .05), p(x1, -.09), p(0, -.09), white, (0, 0, o)); m.quad('tint', p(0, .05), p(x1, .05), (s * x1, e + .05, z - o * .07), (0, r + .05, z - o * .07), white, (s * .4, 1, 0)); m.quad('tint', *[(a, b, c - o * .008) for a, b, c in (p(0, .05), p(x1, .05), p(x1, -.09), p(0, -.09))], '#9fa19e', (0, 0, -o))
    for z in np.linspace(-D + .3, -.3, 5):
        for s in (-1, 1):
            m.bar('body', (s * (W - .25), 0, z), (s * (W - .25), e + .06, z), .09, P); m.bar('body', (s * (W + .05), e - .06, z), (0, r - .07, z), .07, B); m.box('body', s * (W - .25) - .09, 0, z - .08, s * (W - .25) + .09, .02, z + .08, '#5d686c', 'b')
            m.bar('body', (s * (W - .27), e - .42, z), (s * (W - .75), e, z), .045, B)
        m.bar('body', (-W + .2, e, z), (W - .2, e, z), .07, B); m.bar('body', (0, e, z), (0, r - .08, z), .05, B)
    for s in (-1, 1): [m.bar('body', (s * (W + .05) * k, r + (e - r) * k - .05, z0 + .1), (s * (W + .05) * k, r + (e - r) * k - .05, z1 - .1), .05, B) for k in (.2, .6, .97)]
    m.shade = lambda p, n: 1 - .25 * noise(p[2] * 4, p[1] * 3); g0, g1, y = W + .015, x1 + .02, e - .02                                                  # gutters under both eaves, one downpipe each
    for s in (-1, 1):
        a, b = sorted((s * g0, s * g1)); m.box('body', a, y - .1, z0 + .02, b, y, z1 - .02, '#aab3b4', 't'); m.quad('body', (a, y - .03, z0 + .03), (b, y - .03, z0 + .03), (b, y - .03, z1 - .03), (a, y - .03, z1 - .03), '#4d5557', (0, 1, 0)); z = -.52 if s > 0 else -D + .52
        c = '#c3c0b2'; m.rod('body', (s * (g0 + .05), y - .1, z), (s * (W - .2), y - .3, z), .035, c, k=6, caps=False); m.rod('body', (s * (W - .2), y - .29, z), (s * (W - .2), .1, z), .035, c, k=6)
    n = 24                              # closed gable triangles, with a louvred vent
    for z, o in ((z1 - .15, 1), (z0 + .15, -1)):
        m.shade = lambda p, n: 1 - .2 * noise(p[0] * 3, p[1] * 3) - .14 * math.exp(-(p[1] - e) / .12)
        for i in range(n):
            a, b = -W + 2 * W * i / n, -W + 2 * W * (i + 1) / n; ya, yb = (r - (r - e) * abs(v) / x1 - .03 for v in (a, b)); k, q = .03 * (i % 2), .03 * (1 - i % 2); [m.quad('tint', (a, e, z + k), (b, e, z + q), (b, yb, z + q), (a, ya, z + k), c, (0, 0, f)) for c, f in (('#eef0ed', o), ('#a4a6a3', -o))]
        m.shade = None; m.box('tint', -W, e - .05, z - .02, W, e + .05, z + .05, white, 'lr'); f = z + (.035 if o > 0 else -.005); a, b = sorted((f, f + o * .03)); m.box('body', -.27, 2.72, a, .27, 3.02, b, '#b9c0c1', 'f' if o < 0 else 'k'); u = f + o * .031
        m.quad('body', (-.23, 2.76, u), (.23, 2.76, u), (.23, 2.98, u), (-.23, 2.98, u), '#23292b', (0, 0, o)); [m.quad('body', (-.23, v, u + o * .022), (.23, v, u + o * .022), (.23, v + .04, u + o * .002), (-.23, v + .04, u + o * .002), '#a3abac', (0, .4, o)) for v in (2.765, 2.82, 2.875, 2.93)]
    return m

def tin_room():                         # 頂樓加蓋: a closed tin room 4.2 wide, 5.2 deep, roof slopes to the back
    m = Mesh(); w, d, hf, hb = 2.1, 5.2, 2.75, 2.3; trim = '#dfe2df'; dirt = grime([(.05, 1.75, 1.)], foot=.35, top=2.6, s=20, rough=.15)
    def wall(p, n): c = math.exp(-p[1] / .16) * (.15 + .75 * noise(p[0] * 3 + p[2] * 3, 0, 6)); return dirt(p, n) * (1 - .8 * c + .8 * c * RUSTY)
    def sheet(a, b, y0, ya, yb, n):     # upright ribbed wall between two ground points
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); k = max(1, round(L / .2)); nn = np.array(n, float)
        for i in range(k):
            t = 1 - .05 * (i // 4 % 2); m.shade = lambda p, n, t=t: wall(p, n) * t
            for t0, t1, o0, o1 in ((0, .55, 0, 0), (.55, .65, 0, 1), (.65, .9, 1, 1), (.9, 1, 1, 0)):
                p, q = (i + t0) / k, (i + t1) / k; P, Q = a + (b - a) * p + nn * .025 * o0, a + (b - a) * q + nn * .025 * o1; tp, tq = ya + (yb - ya) * p, ya + (yb - ya) * q
                for u in range(2): m.quad('tint', *[(X[0], y0 + (T - y0) * v / 2, X[1]) for X, T, v in ((P, tp, u), (Q, tq, u), (Q, tq, u + 1), (P, tp, u + 1))], '#eef0ed', (n[0], 0, n[1]))
    sheet((-w, 0), (-1.25, 0), 0, hf, hf, (0, 1)); sheet((-.35, 0), (.1, 0), 0, hf, hf, (0, 1)); sheet((1.7, 0), (w, 0), 0, hf, hf, (0, 1)); sheet((-1.25, 0), (-.35, 0), 2.05, hf, hf, (0, 1)); sheet((.1, 0), (1.7, 0), 0, 1., 1., (0, 1)); sheet((.1, 0), (1.7, 0), 2., hf, hf, (0, 1))
    sheet((-w, -d), (w, -d), 0, hb, hb, (0, -1)); sheet((w, 0), (w, -d), 0, hf, hb, (1, 0)); sheet((-w, 0), (-w, -d), 0, hf, hb, (-1, 0))
    m.shade = lambda p, n: 1 - .2 * noise(p[1] * 3, p[0]) - .25 * math.exp(-p[1] / .15); s = .035                                                  # bent sheet over the four corners
    for x in (-1, 1):
        for z, o, H in ((0, 1, hf), (-d, -1, hb)): X, Z = x * (w + s), z + o * s; q = lambda a, b, n: m.quad('tint', (a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], H, b[1]), (a[0], H, a[1]), trim, n); q((X, Z), (X - x * .13, Z), (0, 0, o)); q((X, Z), (X, Z - o * .13), (x, 0, 0)); q((X - x * .13, Z), (X - x * .13, Z - o * s), (-x, 0, 0)); q((X, Z - o * .13), (X - x * s, Z - o * .13), (0, 0, -o))
    m.shade = None; x, y, u, v = .1, 1., 1.7, 2.; c = (x + u) / 2; m.box('metal', x - .05, y - .05, -.06, u + .05, y, .06, ALU, 'k'); m.box('metal', x - .05, v, -.06, u + .05, v + .05, .06, ALU, 'k'); [m.box('metal', a, y, -.06, a + .05, v, .06, ALU, 'ktb') for a in (x - .05, u)]                 # window: outer frame, two sashes one behind the other
    for a, b, z in ((x, c + .03, .004), (c - .03, u, .03)):
        m.quad('glass', (a, y, z), (b, y, z), (b, v, z), (a, v, z), '#33454b', (0, 0, 1)); [m.box('metal', e, y, z, e + .04, v, z + .018, '#cdd2d3', 'ktb') for e in (a, b - .04)]; [m.box('metal', a + .04, e, z, b - .04, e + .04, z + .018, '#cdd2d3', 'klr') for e in (y, v - .04)]
    for a, b, k in ((x + .04, x + .3, '#8b8570'), (u - .32, u - .04, '#8b8570')): z = .006 if a < c else .032; m.quad('body', (a, y + .04, z), (b, y + .04, z), (b, v - .04, z), (a, v - .04, z), '#6f7468', (0, 0, 1))                    # curtains drawn aside
    m.shade = grime(foot=.35, rough=.2, s=22); m.quad('body', (-1.25, 0, .005), (-.35, 0, .005), (-.35, 2.05, .005), (-1.25, 2.05, .005), '#8c9698', (0, 0, 1)); m.box('body', -1.1, 1.15, .005, -.5, 1.85, .02, '#9ba5a7', 'k'); m.box('body', -1.1, .2, .005, -.5, .9, .02, '#9ba5a7', 'k'); m.shade = None
    m.box('body', -1.31, 0, 0, -1.25, 2.11, .05, '#c9cdcc', 'kb'); m.box('body', -.35, 0, 0, -.29, 2.11, .05, '#c9cdcc', 'kb'); m.box('body', -1.25, 2.05, 0, -.35, 2.11, .05, '#c9cdcc', 'klr'); m.box('metal', -.5, .97, .005, -.42, 1.13, .014, STEEL, 'k'); m.rod('metal', (-.46, 1.04, .01), (-.46, 1.04, .075), .026, STEEL, .03, 6)
    m.shade = lambda p, n: 1 - .2 * noise(p[0] * 5, p[2] * 3)
    for a, b, y in ((-1.42, -.18, 2.3), (-.02, 1.84, 2.26)): sheeting(m, (a, y, .02), (b, y, .02), (0, -.1, .34), (0, .34, .1), pitch=.155, h=.018, bits=1); m.quad('tint', (a, y + .035, .025), (b, y + .035, .025), (b, y - .0, .09), (a, y - .0, .09), trim, (0, 1, 1)); [m.bar('body', (k, y - .17, .03), (k, y - .085, .3), .022, '#8b9396') for k in (a + .06, b - .06)]      # small awnings over door and window
    X = -w - .026; m.shade = lambda p, n: .95 - .3 * noise(p[1] * 4, p[2] * 4); m.box('body', X - .012, .55, -3.3, X, 1.25, -2.45, '#98a3a6', 'r'); m.shade = None; [m.quad('body', *[(X - .0135, a + i * .012, b + j * .012) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], '#5a4335', (-1, 0, 0)) for a in (.6, 1.2) for b in (-3.24, -2.88, -2.51)]                     # a patch riveted on
    X = w + .026; m.box('body', X, 1.55, -3.9, X + .05, 1.95, -3.5, '#d5d5cb', 'l'); m.rod('body', (X + .05, 1.75, -3.7), (X + .056, 1.75, -3.7), .16, '#262c2e', k=10); [m.box('body', X + .05, y, -3.87, X + .075, y + .02, -3.53, '#c2c3ba', 'l') for y in (1.6, 1.67, 1.74, 1.81, 1.88)]                      # fan with slats
    m.shade = lambda p, n: (1 - .28 * noise(p[0] * 3, p[2] * 1.2, 4)) * (lambda c: 1 - c + c * RUSTY)(max(0, min(1, -p[2] / 5.5)) ** 3 * max(0, noise(p[0] * 2.7, 1, 5) - .25))
    D1 = np.array([0, (hb - hf) * (d + .7) / d, -d - .7]); sheeting(m, (-w - .2, hf + .06, .4), (w + .2, hf + .06, .4), D1, (0, d, hf - hb), pitch=.19, h=.028, bits=3, clear=(16,), screws=(.08, .5, .92))
    m.shade = None; y = hf + .06; yb = y + D1[1]; zb = .4 + D1[2]
    m.box('tint', -w - .2, y - .09, .385, w + .2, y + .03, .4, trim)     # fascia, side flashing, back gutter with its pipe
    for x in (-1, 1): a = np.array([x * (w + .2), y, .4]); b = a + D1; up, dn, i = np.array([0, .035, 0]), np.array([0, -.08, 0]), np.array([-x * .07, 0, 0]); m.quad('tint', a + dn, b + dn, b + up, a + up, trim, (x, 0, 0)); m.quad('tint', a + up, b + up, b + up + i, a + up + i, trim, (0, 1, 0)); j = np.array([-x * .006, 0, 0]); m.quad('tint', a + dn + j, b + dn + j, b + up + j, a + up + j, '#9fa19e', (-x, 0, 0))
    m.box('body', -w - .18, yb - .12, zb - .02, w + .18, yb - .02, zb + .09, '#aab3b4', 't'); m.quad('body', (-w - .17, yb - .05, zb - .01), (w + .17, yb - .05, zb - .01), (w + .17, yb - .05, zb + .08), (-w - .17, yb - .05, zb + .08), '#4d5557', (0, 1, 0)); x = w - .25; m.rod('body', (x, yb - .12, zb + .035), (x, yb - .3, -d - .075), .033, '#c3c0b2', k=6, caps=False); m.rod('body', (x, yb - .29, -d - .075), (x, .08, -d - .075), .033, '#c3c0b2', k=6); return m

# ---- water tanks
STAINLESS = '#e3e7e8'
def bead(r, a, b, n, up=.018):
    """profile of a straight wall from height a to b with n rounded ribs pressed out"""
    P, s = [(r, a)], (b - a) / n
    for i in range(n): c = a + (i + .5) * s; P += [(r, c - .034), (r + up, c), (r, c + .034)]
    return P + [(r, b)]
def water_stain(axis=1, s=0.):
    """dull patches and chalky runs below the ribs"""
    return lambda p, n: 1 - .16 * noise(p[0] * 4, p[1] * 5 + p[2] * 3, s) - .13 * max(0, noise(p[0] * 13, p[2] * 13, s + 2) - .35) * (abs(n[1]) < .5)
def manhole(m, y, r=.19):
    """neck, lid with an overhanging rim, handle, clasp; y: where the neck starts"""
    turn(m, 'metal', (0, y, 0), [(r - .02, 0), (r - .02, .05)], '#b9bfc1', 14); turn(m, 'metal', (0, y, 0), [(r - .004, .045), (r, .05), (r, .078), (r - .02, .092), (r * .45, .108), (0, .112)], '#d3d8da', 14)
    pipe(m, 'metal', [(-.055, y + .1, 0), (-.055, y + .137, 0), (.055, y + .137, 0), (.055, y + .1, 0)], .008, '#aab0b2', k=4, bend=.02, end=False); m.box('metal', -.018, y + .0, r - .022, .018, y + .075, r + .012, '#9ba1a3', 'kb')
def valve(m, p, d, col='#b8322a'):
    """ball valve: brass body on the pipe, coloured lever; d: pipe direction, 0 x, 1 y, 2 z"""
    p = np.array(p, float); e = np.eye(3)[d]; m.rod('body', p - e * .04, p + e * .04, .036, '#a98b4e', k=6); o = np.array([0, 0, 1.]) if d != 2 else np.array([0, 1., 0]); m.rod('body', p, p + o * .055, .012, '#a98b4e', k=5, caps=False); m.bar('body', p + o * .06 - e * .015, p + o * .06 + e * .1, .024, col, .012)
def sticker(m, R, y, t, half, tall, axis='y', c=0.):
    """maker's label glued around the shell: white sheet, red band, blue drop, grey lines"""
    m.shade = None
    def patch(a0, a1, y0, y1, r, col, k):
        for a, b in zip(np.linspace(a0, a1, k + 1), np.linspace(a0, a1, k + 1)[1:]):
            P = [(math.sin(q) * r, v, math.cos(q) * r) for q, v in ((a, y0), (b, y0), (b, y1), (a, y1))]; N = [(math.sin(q), 0, math.cos(q)) for q in (a, b, b, a)]
            if axis == 'x': P = [(v, c + math.cos(q) * r, math.sin(q) * r) for v, q in ((y0, a), (y1, a), (y1, b), (y0, b))]; N = [(0, math.cos(q), math.sin(q)) for q in (a, a, b, b)]
            m.quad('body', *P, col, np.sum(N, 0), N)
    return patch

def stand(m, X, Z, top, low, col, s=0):
    """four angle iron legs on cement blocks, two rows of rails, braces at the back and the sides"""
    m.shade = old_iron((.06, low, top), s, .85, .06, (X, Z))
    for x in (-1, 1):
        for z in (-1, 1): iron(m, 'body', (x * X, .05, z * Z), (x * X, top, z * Z), (-x, 0, 0), (0, 0, -z), .055, col)
    for y, w in ((top, .05), (low, .04)):
        for z in (-1, 1): iron(m, 'body', (-X, y, z * Z), (X, y, z * Z), (0, -1, 0), (0, 0, -z), w, col)
        for x in (-1, 1): iron(m, 'body', (x * X, y, -Z), (x * X, y, Z), (0, -1, 0), (-x, 0, 0), w, col)
    for x in (-1, 1): m.bar('body', (x * (X - .012), low, -Z + .02), (x * (X - .012), top - .05, Z - .02), .01, col, .03)
    m.bar('body', (-X + .02, low, -Z + .012), (X - .02, top - .05, -Z + .012), .03, col, .01)
    m.shade = lambda p, n: 1 - .4 * noise(p[0] * 9, p[1] * 7 + p[2] * 9)
    for x in (-1, 1):
        for z in (-1, 1): a, b = x * (X - .02), z * (Z - .02); m.box('body', a - .08, 0, b - .08, a + .08, .06, b + .08, CEMENT, 'b')

def water_tank():                       # stainless steel, upright, on a steel stand
    m = Mesh(); y, R, H = .75, .554, 1.37; m.shade = water_stain()
    turn(m, 'metal', (0, y, 0), [(0, .03), (R * .8, .012), (R - .03, .0), (R, .035), *bead(R, .07, H - .05, 5), (R - .004, H - .015), (R - .035, H + .012), (R * .8, H + .075), (R * .55, H + .165), (R * .3, H + .24)], STAINLESS, 24)
    manhole(m, y + H + .232); m.shade = None; t = 2.2; u = np.array([math.sin(t), 0, math.cos(t)]); v = np.array([math.cos(t), 0, -math.sin(t)]) * .009      # weld down the side
    m.quad('metal', u * (R + .002) - v + [0, y + .05, 0], u * (R + .002) + v + [0, y + .05, 0], u * (R + .002) + v + [0, y + H - .03, 0], u * (R + .002) - v + [0, y + H - .03, 0], '#8f9698', u)
    p = sticker(m, R, 0, 0, 0, 0); k = y + .07 + (H - .12) * .5; q = R + .0195; p(-.42, .42, k - .14, k + .14, q, '#eceae2', 5); p(-.42, .42, k + .07, k + .14, q + .002, '#b23a32', 5); p(-.36, -.2, k - .09, k + .04, q + .002, '#2f6ea3', 1); [p(-.12, .34 - .1 * (i == 2), k + .015 - i * .045, k + .032 - i * .045, q + .002, '#7d8488', 3) for i in range(3)]
    stand(m, .43, .43, y + .012, .25, '#8b979a', 1); [m.bar('body', (x, y - .02, -.42), (x, y - .02, .42), .05, '#7d888b', .05) for x in (-.2, .2)]
    m.shade = lambda p, n: 1 - .25 * noise(p[0] * 9, p[1] * 5, 3); B = -R - .024
    pipe(m, 'body', [(0, 0, B), (0, y + 1.22, B), (0, y + 1.22, -R + .03)], .022, '#5f87ad', bend=.07); m.rod('body', (0, y + 1.22, B + .03), (0, y + 1.22, B + .044), .04, '#8d9496', k=8); [m.box('body', -.04, h, B - .018, .04, h + .02, -R + .02, '#9aa1a2', 'k') for h in (y + .3, y + .84)]
    pipe(m, 'body', [(.3, y + .02, .1), (.3, y - .16, .1), (.3, y - .16, .3), (.3, 0, .3)], .026, '#cfccbf', bend=.06); valve(m, (.3, .4, .3), 1)                                          # to the house
    pipe(m, 'body', [(-.3, y + .02, .0), (-.3, y - .2, .0), (-.3, .1, .1), (-.3, .05, .34)], .018, '#9aa09f', k=5); valve(m, (-.3, y - .16, .0), 1, '#3f6f9d'); return m      # drain

def water_tank_flat():                  # stainless steel, lying on its side
    m = Mesh(); R, L, y = .475, .85, .95; m.shade = water_stain(0, 3); cap = [(0, .2), (.13, .195), (.2, .18), (.215, .186), (.23, .172), (.33, .13), (.42, .07), (.462, .025)]
    turn(m, 'metal', (0, y, 0), [*[(r, -L - h) for r, h in cap], *bead(R, -L, L, 6, .02), *[(r, L + h) for r, h in cap[::-1]]], STAINLESS, 20, 'x')
    manhole(m, y + R - .025); m.shade = None; m.quad('metal', (-L, y - .335, .3395), (L, y - .335, .3395), (L, y - .322, .352), (-L, y - .322, .352), '#8f9698', (0, -1, 1))
    p = sticker(m, R, 0, 0, 0, 0, 'x', y); q = R + .0215; p(1.1, 1.52, -.23, .23, q, '#eceae2', 3); p(1.1, 1.22, -.23, .23, q + .002, '#b23a32', 1); p(1.28, 1.46, -.2, -.11, q + .002, '#2f6ea3', 1); [p(1.28 + i * .08, 1.31 + i * .08, -.06, .2 - .08 * (i == 2), q + .002, '#7d8488', 1) for i in range(3)]
    # cradle: legs up the sides, saddles bent to the shell, straps over it
    g = '#8b979a'; stand(m, .62, .37, y - .36, .2, g, 4); m.shade = old_iron((y - .36,), 4, .8, .1)
    for x in (-.565, .565):
        T = np.linspace(math.pi - .86, math.pi + .86, 7); S = lambda t, r: np.array([x, y + math.cos(t) * r, math.sin(t) * r])
        for a, b in zip(T, T[1:]):
            for r0, r1 in ((R + .001, R + .05),): [m.quad('body', *[S(t, r) + [s * .025, 0, 0] for t, r in ((a, r0), (b, r0), (b, r1), (a, r1))], g, (s, 0, 0)) for s in (-1, 1)]; o = S((a + b) / 2, 1) - [x, y, 0]; m.quad('body', S(a, r1) - [.025, 0, 0], S(b, r1) - [.025, 0, 0], S(b, r1) + [.025, 0, 0], S(a, r1) + [.025, 0, 0], g, o)
        m.bar('body', (x, y - R - .06, -.36), (x, y - R - .06, .36), .05, g, .05)
    m.shade = lambda p, n: 1 - .25 * noise(p[0] * 9, p[1] * 5, 3)
    pipe(m, 'body', [(.3, y - R + .02, 0), (.3, .3, 0), (.3, .3, .2), (.3, 0, .2)], .026, '#cfccbf', bend=.06); valve(m, (.3, .16, .2), 1)
    pipe(m, 'body', [(-.28, 0, -.455), (-.28, y, -.468), (-.28, y + .27, -.468), (-.28, y + .27, -.36)], .021, '#5f87ad', k=5, bend=.06); m.rod('body', (-.28, y + .27, -.415), (-.28, y + .27, -.4), .038, '#8d9496', k=8); return m

PARTS = [(arcade, '騎樓', 'wall_tile'), (room, '一樓空屋', None), (room_open, '一樓空屋（沒有東西，天花板留樓梯口）', None), (shutter, '鐵捲門', None), (shutter_half, '鐵捲門（半開）', None), (shutter_dented, '鐵捲門（撞凹）', None),
         (shell, '樓層側牆和後牆', None), (shell_plain, '樓層側牆和後牆（側牆乾淨，髒污給遊戲畫）', None), (front_wide, '外牆：一扇大窗', 'wall_tile'), (front_two, '外牆：兩扇窗', 'wall_tile'), (front_balcony, '外牆：陽台', 'wall_tile'),
         (window_wide, '鋁窗（四片）', None), (window_half, '鋁窗（兩片）', None), (window_bath, '浴室氣窗', None), (door_balcony, '陽台落地門', None), (grille_wide, '鐵窗（大）', None), (grille_half, '鐵窗（小）', None),
         (ac_split, '分離式冷氣室外機', None), (ac_window, '窗型冷氣', None),
         (roof_flat, '頂樓和女兒牆', 'wall_tile'), (stair_house, '樓梯間', None), (roof_tin, '鐵皮屋頂', None), (tin_room, '頂樓加蓋鐵皮屋', None), (water_tank, '水塔（直立）', None), (water_tank_flat, '水塔（橫躺）', None)]
FOLDER = {n: d for d, names in {'ground_floor': 'arcade room room_open shutter shutter_half shutter_dented', 'walls': 'shell shell_plain front_wide front_two front_balcony', 'windows': 'window_wide window_half window_bath door_balcony grille_wide grille_half', 'utilities': 'ac_split ac_window water_tank water_tank_flat', 'roofs': 'roof_flat stair_house roof_tin tin_room'}.items() for n in names.split()}
if __name__ == '__main__':
    f = os.path.join(OUT, 'index.json'); raw = open(f, encoding='utf8').read(); ix = json.loads(raw); items = {}
    for fn, zh, tex in PARTS: n = fn.__name__; items[n] = {'zh': zh, **fn().save(n, FOLDER[n]), **({'tint_texture': f'base/textures/surface/{tex}_c.webp'} if tex else {})}; print(n, items[n]['tris'], items[n]['size'])
    ix['categories'][KIND] = {'zh': '房屋零件', 'items': items}; open(f, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
