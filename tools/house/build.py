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
    for a, b in ((-.3, -1.6), (-1.6, -A)): m.quad('body', (-W, 3.25, a), (W, 3.25, a), (W, 3.25, b), (-W, 3.25, b), '#d9d5ca', (0, -1, 0))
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
    m.rod('body', (-W + .37, .15, -.555), (-W + .37, 3.25, -.555), .035, '#b5b2a6', k=6, caps=False)      # rain pipe behind the pillar
    m.sockets = {'shutter': [[0, .15, -A]], 'room': [[0, 0, 0]], 'up': [[0, G, 0]]}; return m

def lamp(m, x, z, k=6):                      # 日光燈: a folded tin holder and one tube, on the ceiling at 3.25
    a, b = x - .62, x + .62
    for s in (-1, 1): m.quad('body', (a, 3.25, z + s * .035), (b, 3.25, z + s * .035), (b, 3.2, z + s * .08), (a, 3.2, z + s * .08), '#dcdcd4', (0, .3, s))
    m.quad('body', (a, 3.2, z - .08), (b, 3.2, z - .08), (b, 3.2, z + .08), (a, 3.2, z + .08), '#f1f1ea', (0, -1, 0)); m.rod('body', (a + .05, 3.165, z), (b - .05, 3.165, z), .019, '#fffff8', k=k, caps=False)
    for u in (a + .02, b - .05): m.box('body', u, 3.14, z - .02, u + .03, 3.2, z + .02, '#b9b9b0', 't')

def room():                             # behind the shutter: outer walls and one empty room, so a half open shutter shows something and the player can walk in
    m = Mesh(); z = -A - .2; back = [(-1.95, .15, -1.05, 2.2), (.5, 1., 1.7, 2.4)]; w, d, h = W - .1, -D + .12, 1.25; m.shade = grime(low=0, foot=.35, s=2)
    m.wall('body', 'x+', W, -D, -A, 0, G, CEMENT, step=3, up=1.2); m.wall('body', 'x-', -W, -D, -A, 0, G, CEMENT, step=3, up=1.2); m.wall('body', 'z-', -D, -W, W, 0, G, CEMENT, back, 1.6, .1, up=.9)
    dark = lambda p: (.78 - .12 * noise(p[0] + p[2], p[1])) * (1 - .42 * min(1, max(0, (-A - p[2]) / 7))); m.shade = lambda p, n: dark(p) * (1 - .3 * math.exp(-(p[1] - .15) / .2))
    for lo, hi, col in ((.15, h, '#7fa596'), (h, 3.25, '#dcd8c8')):             # the lower half is painted green, as in many old houses
        for x in (-1, 1): m.wall('body', 'x-' if x > 0 else 'x+', x * w, d, z, lo, hi, col, step=3, up=2)
        m.wall('body', 'z+', d, -w, w, lo, hi, col, [(a, max(b, lo), c, min(e, hi)) for a, b, c, e in back], 2, up=2); m.wall('body', 'z-', z, -w, w, lo, hi, col, [(-1.85, lo, 1.85, min(hi, 2.9))], 4, up=4)
    X = np.linspace(-w, w, 3); Z = np.linspace(d, z, 5)
    m.shade = lambda p, n: dark(p)
    for i, (a, b) in enumerate(zip(X, X[1:])):
        for j, (c, e) in enumerate(zip(Z, Z[1:])): m.quad('body', (a, .15, c), (b, .15, c), (b, .15, e), (a, .15, e), ('#a39a89', '#9b9180')[(i + j) % 2], (0, 1, 0))
    for a, b in ((d, -7.6), (-7.6, z)): m.quad('body', (-w, 3.25, a), (w, 3.25, a), (w, 3.25, b), (-w, 3.25, b), '#c9c6ba', (0, -1, 0))
    # concrete stairs along the left wall up to a dark opening
    n, a, b, z0, r = 11, -w, -1.3, -6.9, 3.1 / 11; t = .32
    for i in range(n):
        y, q = .15 + i * r, z0 - i * t; m.quad('body', (a, y, q), (b, y, q), (b, y + r, q), (a, y + r, q), '#8f8a80', (0, 0, 1))
        if i < n - 1: m.quad('body', (a, y + r, q), (b, y + r, q), (b, y + r, q - t), (a, y + r, q - t), '#b9b3a6', (0, 1, 0)); m.quad('body', (b, y - .3 if i else y, q + t * .1), (b, y + r, q), (b, y + r, q - t), (b, y + r - .3, q - t), '#a7a196', (1, 0, 0))
    m.quad('body', (a, .15, z0 - .3), (b, .15, z0 - .3), (b, 2.95, z0 - n * t), (a, 2.95, z0 - n * t), '#8b877d', (0, -1, -1)); m.quad('body', (a, 3.246, z0 - 1.9), (b, 3.246, z0 - 1.9), (b, 3.246, z0 - n * t - .1), (a, 3.246, z0 - n * t - .1), '#17181a', (0, -1, 0))
    m.bar('body', (b + .02, 1.05, z0 - .1), (b + .02, 3.2, z0 - .1 - 2.15 / r * t), .045, '#6d4a33'); [m.bar('body', (b + .02, .15 + k * r, z0 - k * t - .1), (b + .02, 1.05 + k * r, z0 - k * t - .1), .025, '#5c6266') for k in (0, 5)]
    m.shade = None; lamp(m, 0, -6.6, 4)
    # left behind: boxes, a red plastic stool, a calendar; above the opening the drum the shutter winds on
    boxes(m, 'body', [(1.45, .15, -8.6, 2.1, .6, -8.0, '#8d6f4b'), (1.55, .6, -8.5, 2.05, .95, -8.05, '#9a7b55'), (1.5, .15, -7.75, 2.0, .5, -7.3, '#7f6344')], 'br')
    m.quad('body', (1.7, .601, -7.99), (1.8, .601, -7.99), (1.8, .15, -7.99), (1.7, .15, -7.99), '#c9b78f', (0, 0, 1)); m.quad('body', (1.548, .6, -8.3), (1.548, .6, -8.22), (1.548, .95, -8.22), (1.548, .95, -8.3), '#c9b78f', (-1, 0, 0))
    c, u, v = (1.2, -6.5), .13, .18
    for sx, sz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        T = [(c[0] + (sx or e) * u, .6, c[1] + (sz or e) * u) for e in (-1, 1)]; B = [(c[0] + (sx or e) * v, .15, c[1] + (sz or e) * v) for e in (-1, 1)]; out = (sx, .1, sz); k = lambda s, y: tuple(lerp(np.array(lerp(np.array(B[0]), np.array(B[1]), s)), np.array(lerp(np.array(T[0]), np.array(T[1]), s)), y))
        for q in ((k(0, 0), k(.25, 0), k(.32, .72), k(0, .72)), (k(.75, 0), k(1, 0), k(1, .72), k(.68, .72)), (k(0, .72), k(1, .72), k(1, 1), k(0, 1))): m.quad('body', *q, '#a8322a', out)
    m.quad('body', *[(c[0] + e * u, .6, c[1] + g * u) for e, g in ((-1, -1), (1, -1), (1, 1), (-1, 1))], '#b83a30', (0, 1, 0))
    x = w - .012; m.quad('body', (x, 1.5, -5.3), (x, 1.5, -4.9), (x, 2.1, -4.9), (x, 2.1, -5.3), '#ece8da', (-1, 0, 0)); m.quad('body', (x - .003, 1.88, -5.3), (x - .003, 1.88, -4.9), (x - .003, 2.1, -4.9), (x - .003, 2.1, -5.3), '#b5392d', (-1, 0, 0)); m.quad('body', (x - .003, 1.62, -5.2), (x - .003, 1.62, -5.0), (x - .003, 1.82, -5.0), (x - .003, 1.82, -5.2), '#3a4a44', (-1, 0, 0))
    m.rod('body', (-1.8, 3.04, z - .18), (1.8, 3.04, z - .18), .13, '#7e8688', k=6, caps=False); boxes(m, 'body', [(-1.94, 2.84, z - .34, -1.8, 3.24, z, '#5e6669'), (1.8, 2.84, z - .34, 2.02, 3.24, z, '#5e6669')], 'tf')
    m.box('metal', -1.95, .15, -D + .03, -1.05, 2.2, -D + .08, '#8e9497'); m.rod('metal', (-1.15, 1.1, -D - .02), (-1.15, 1.1, -D + .12), .03, STEEL, k=6); [m.quad('metal', (-1.83, a, -D + .083), (-1.17, a, -D + .083), (-1.17, b, -D + .083), (-1.83, b, -D + .083), '#6f7679', (0, 0, 1)) for a, b in ((.35, .95), (1.25, 2.05))]
    m.sockets = {'window_half': [[1.1, 1., -D, 180]]}; return m

def shutter(gap=0., bent=False):
    """gap: how far it is open; a stuck one hangs a little crooked. bent: a scooter ran into it, the slats bow into one pit and jumped out of the right rail"""
    m = Mesh(); w, H, n = 1.85, 2.75, 28; sl = (H - .12) / n; cx, cy, top = .45, .82, H - .3
    pit = (lambda x, y: max(0, 1 - math.hypot((x - cx) / .85, (y - cy) / .64)) ** 1.1) if bent else (lambda x, y: 0.)
    def move(x, y):                     # rest place -> (x, y, z added)
        if gap: return x, y - .035 * x / w * (top - y) / (top - gap), 0.
        k = pit(x, y); return x, y - .13 * k, -.15 * k - (.05 * math.exp(-((x + 1.0) / .22) ** 2 - ((y - 1.45) / .16) ** 2) if bent else 0)
    def at(x, y, d): a, b, c = move(x, y); return np.array([a, b, -.12 + d + c])
    def nrm(x, y, bend): e = .02; v = np.cross(at(x + e, y, 0) - at(x - e, y, 0), at(x, y + e, 0) - at(x, y - e, 0)); return v / np.linalg.norm(v) + np.array([0, bend, 0])
    def dirt(p, nn):
        x, y = p[0], p[1]; k = 1 - .13 * noise(x * 2, y) - .1 * noise(x * .7, y * 9, 2); low = math.exp(-max(0, y - gap - .12) / .2); r = min(.85, low * max(0, noise(x * 3, 0, 1) - .22) * 1.5); rust = RUST_TINT
        if bent:
            q = pit(x, y); k -= .55 * q; e = max(0, 1 - abs(q - .45) / .25) * max(0, noise(x * 9, y * 9, 4) - .45) * 1.6
            r = max(r, min(.85, e))
        return k * ((1 - r) + r * rust)
    m.shade = dirt; E = w - .05
    for i in range(n):
        y = .12 + i * sl
        if y < gap: continue
        if y > top + .02: continue
        near = bent and abs(y - cy) < .72; X = [-E, -1.15, -.85, -.4, -.25, -.1, .05, .2, .32, .45, .58, .7, .85, 1., 1.15, 1.3, E] if near else list(np.linspace(-E, E, (7 if gap else 11) if y - gap < .45 else 5))
        for a, b in zip(X, X[1:]):
            hi = y + sl; la, lb = (y + sl * (0.17 + .36 * pit(x, y)) for x in (a, b)); open_ = max(pit(a, y), pit(b, y)) > .12        # in the pit the joints gape
            m.quad('body' if open_ else 'tint', at(a, y, 0), at(b, y, 0), at(b, lb, .024), at(a, la, .024), '#33383a' if open_ else '#a4a6a4', (0, -.4, 1)); m.quad('tint', at(a, la, .024), at(b, lb, .024), at(b, hi, .0), at(a, hi, .0), '#eceeec', (0, 0, 1), [nrm(a, la, -.12), nrm(b, lb, -.12), nrm(b, hi, .55), nrm(a, hi, .55)])
        if gap: m.quad('tint', at(-E, y, -.012), at(E, y, -.012), at(E, y + sl, -.012), at(-E, y + sl, -.012), '#a5a7a5', (0, 0, -1))
    m.shade = None
    for j in (19, 21):                  # rows of air slots
        for k in range(13): x = -1.5 + k * .25; y = .12 + (j + .45) * sl; m.quad('body', *[at(u, v, .021) for u, v in ((x - .055, y), (x + .055, y), (x + .055, y + .022), (x - .055, y + .022))], '#23282a', (0, 0, 1))
    # adverts stuck on at eye level: one whole, one torn down to the glue. A bigger one shows the maker on the box
    def paper(x, y, u, v, col, d=.027): m.quad('body', *[at(p, q, d) for p, q in ((x, y), (u, y), (u, v), (x, v))], col, (0, 0, 1))
    s = 1.35 if not gap else 1.52
    paper(-1.42, s, -1.2, s + .13, '#d9c64a'); paper(-1.4, s + .075, -1.22, s + .11, '#b2382c', .029); paper(-1.4, s + .02, -1.27, s + .045, '#3a3a36', .029); paper(-1.1, s + .03, -.98, s + .1, '#cfcabb'); paper(1.05, s + .14, 1.27, s + .23, '#e9e6da'); paper(1.07, s + .165, 1.22, s + .205, '#2f5f9a', .029)
    if bent:                            # red paint and bare metal scraped across the pit
        for j, x, u, col in ((5, .3, .62, '#a83428'), (6, .12, .72, '#a83428'), (7, .22, .58, '#b9bcba'), (8, .3, .8, '#a83428'), (10, .05, .3, '#b9bcba')): y = .12 + (j + .72) * sl; m.quad('body', *[at(p, q, .02) for p, q in ((x, y), (u, y + .006), (u - .05, y + .028), (x + .06, y + .022))], col, (0, 0, 1))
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
        if bent and x > 0: m.quad('body', (E - .06, .4, -.15), (E - .0, .4, -.15), (E, 1.2, -.15), (E - .06, 1.2, -.15), '#1b1d1e', (0, 0, 1))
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
def shell():                            # the two side walls and the back of one floor; the front is a separate part
    m = Mesh(); H = [(-1.6, 1., -.4, 2.4), (.85, 1.75, 1.55, 2.35)]; m.shade = grime([(-1.7, -.3, 1.), (.75, 1.65, 1.75)], foot=.04, top=F + .9, s=4, rough=.14)
    for n, x in (('x+', W), ('x-', -W)): m.wall('body', n, x, -D, 0, 0, F, '#b3b0a7', step=.3, up=.83)
    m.wall('body', 'z-', -D, -W, W, 0, F, '#bdb9ae', H, .4, .12); m.shade = None; [m.box('body', a - .08, b - .07, -D - .09, c + .08, b, -D, SLAB, 'f') for a, b, c, d in H]
    m.rod('body', (2.0, 0, -D - .07), (2.0, F, -D - .07), .05, '#c9c5b6', k=8, caps=False); m.rod('body', (.3, 0, -D - .06), (.3, F, -D - .06), .035, '#b9b5a8', k=6, caps=False)
    m.sockets = {'window_half': [[-1., 1., -D, 180]], 'window_bath': [[1.2, 1.75, -D, 180]], 'ac': [[-1.9, .45, -D, 180]], 'up': [[0, F, 0]]}; return m

def band(m, z=0., out=.06, drain=True):
    m.shade = grime(foot=.1, rough=.2, s=7); m.box('body', -W, 0, z - .02, W, .16, z + out, '#c4c0b4', 'lrk')
    if drain: m.shade = None; m.rod('body', (W - .1, 0, .1), (W - .1, F, .1), .045, '#d2cebf', k=8, caps=False); [m.box('body', W - .16, y, 0, W - .04, y + .04, .15, '#a9a69a', 'k') for y in (.7, 2.6)]

def front_wide():                       # one wide window under a concrete rain ledge
    m = Mesh(); h = (-1.2, 1., 1.2, 2.4); m.shade = grime([(-1.35, 1.35, .93), (-1.5, 1.5, 2.55)], low=.16, foot=.12, top=F, s=1); m.wall('tint', 'z+', 0, -W, W, .0, F, WHITE, [h], .25, .2); band(m)
    m.shade = grime(foot=0, rough=.3, s=3); m.box('body', -1.5, 2.55, 0, 1.5, 2.65, .5, '#c4c0b4', 'k'); m.box('body', -1.32, .92, -.02, 1.32, 1., .1, '#c4c0b4', 'k')
    m.sockets = {'window_wide': [[0, 1., 0]], 'ac': [[1.62, .3, 0]], 'up': [[0, F, 0]]}; return m

def front_two():                        # two windows, vertical fins between them
    m = Mesh(); H = [(-1.65, 1., -.45, 2.4), (.45, 1., 1.65, 2.4)]; m.shade = grime([(-1.75, -.35, .93), (.35, 1.75, .93)], low=.16, foot=.12, top=F, s=5); m.wall('tint', 'z+', 0, -W, W, 0, F, WHITE, H, .25, .2); band(m)
    for a, b, c, d in H: m.shade = grime(foot=0, rough=.3, s=a); m.box('body', a - .1, .92, -.02, c + .1, 1., .1, '#c4c0b4', 'k'); m.box('body', a - .1, 2.4, -.02, c + .1, 2.49, .35, '#c4c0b4', 'k')
    m.shade = grime(foot=.1, top=F, s=9)
    for x in (-.27, 0, .27): m.box('body', x - .05, .16, 0, x + .05, F, .22, '#d6d1c3', 'kbt')
    m.sockets = {'window_half': [[-1.05, 1., 0], [1.05, 1., 0]], 'ac': [[-1.05, .22, 0]], 'up': [[0, F, 0]]}; return m

def front_balcony():                    # recessed balcony: low tiled wall, steel rail, sliding door behind
    m = Mesh(); d = -1.3; o = W - .3; h = (-1.2, .12, 1.2, 2.32); m.shade = grime([(-o, o, .9)], low=.16, foot=.12, top=F, s=8)
    m.wall('tint', 'z+', 0, -W, W, 0, F, WHITE, [(-o, .9, o, 2.85)], .25); m.shade = lambda p, n: .82 - .1 * noise(p[0] * 2, p[1] * 2)
    m.wall('tint', 'z-', -.14, -o, o, .1, .9, WHITE, step=1); m.wall('tint', 'z+', d, -o, o, .1, 2.95, WHITE, [h], .6, .15); [m.wall('tint', 'x-' if x > 0 else 'x+', x * o, d, 0, .1, 2.95, WHITE, step=.7) for x in (-1, 1)]
    m.quad('tint', (-o, 2.85, 0), (o, 2.85, 0), (o, 2.85, -.14), (-o, 2.85, -.14), WHITE, (0, -1, 0)); m.wall('tint', 'z-', -.14, -o, o, 2.85, 2.95, WHITE, step=5)
    m.quad('body', (-o, .1, d), (o, .1, d), (o, .1, -.14), (-o, .1, -.14), '#9a5f4a', (0, 1, 0)); m.quad('body', (-o, 2.95, d), (o, 2.95, d), (o, 2.95, -.1), (-o, 2.95, -.1), '#dedacf', (0, -1, 0)); band(m)
    m.shade = grime(foot=0, rough=.25); m.box('body', -o, .88, -.17, o, .94, .04, '#c4c0b4'); m.shade = None; [m.bar('metal', (-o, y, -.07), (o, y, -.07), .045, STEEL) for y in (1.06, 1.18)]; [m.bar('metal', (x, .94, -.07), (x, 1.18, -.07), .035, STEEL) for x in np.linspace(-o + .1, o - .1, 6)]
    m.rod('metal', (-o, 2.45, -.75), (o, 2.45, -.75), .016, STEEL, k=6, caps=False); m.sockets = {'door_balcony': [[0, .12, d]], 'ac': [[-1.4, .1, -1.05, 90]], 'up': [[0, F, 0]]}; return m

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

# ---- air conditioners: origin on the wall, bottom of the unit
def ac_split():
    m = Mesh(); w, h, z0, z1 = .41, .56, .12, .44; m.shade = grime(foot=.18, rough=.2, s=2); m.box('body', -w, 0, z0, w, h, z1, '#dedcd2'); m.shade = None; c = np.array([-.11, .28, z1 + .004]); R = .225
    P = [c + R * np.array([math.cos(t), math.sin(t), 0]) for t in np.linspace(0, 2 * math.pi, 21)]
    for p, q in zip(P, P[1:]): m.quad('body', c, p, (p + q) / 2, q, '#2d3133', (0, 0, 1))
    for r in (.06, .12, .175, .228): Q = [c + [r * math.cos(t), r * math.sin(t), .012] for t in np.linspace(0, 2 * math.pi, 17)]; [m.bar('body', p, q, .009, '#c9c8c0') for p, q in zip(Q, Q[1:])]
    for t in np.arange(0, 2 * math.pi, math.pi / 4): m.bar('body', c + [0, 0, .014], c + [.228 * math.cos(t), .228 * math.sin(t), .014], .01, '#c9c8c0')
    for y in np.arange(.08, .5, .05): m.box('body', .2, y, z1, .36, y + .02, z1 + .008, '#9b9a92', 'k')
    for x in (-.3, .3): m.bar('metal', (x, -.02, 0), (x, -.02, .5), .035, RUST); m.bar('metal', (x, -.34, .01), (x, -.03, .42), .028, RUST); m.bar('metal', (x, -.36, .015), (x, 0, .015), .035, RUST)
    m.rod('body', (w, .15, .25), (w + .09, .15, .22), .03, '#e6e4da', k=6); m.rod('body', (w + .08, .16, .2), (w + .08, .16, 0), .03, '#e6e4da', k=6); m.rod('body', (w + .08, .13, .22), (w + .08, -.3, .05), .012, '#b9b7ac', k=5); return m

def ac_window():                        # sits in the wall under a small tin roof
    m = Mesh(); w = .33; m.shade = grime(foot=.2, rough=.2, s=6); m.box('body', -w, 0, 0, w, .43, .42, '#d3cfc1', 'k'); m.shade = None; m.quad('body', (-w + .04, .05, .423), (w - .04, .05, .423), (w - .04, .38, .423), (-w + .04, .38, .423), '#3a3d3c', (0, 0, 1))
    for x in np.linspace(-w + .05, w - .05, 14): m.bar('body', (x, .05, .43), (x, .38, .43), .012, '#c2beb1')
    for x in (-1, 1): [m.box('body', *((x * w, y, .1) if x > 0 else (x * w - .006, y, .1)), *((x * w + .006, y + .02, .36) if x > 0 else (x * w, y + .02, .36)), '#8f8c80') for y in np.arange(.08, .36, .05)]; m.bar('metal', (x * .27, -.02, 0), (x * .27, -.02, .44), .035, RUST); m.bar('metal', (x * .27, -.33, .01), (x * .27, -.03, .36), .025, RUST)
    m.tin((-w - .08, .66, 0), (w + .08, .66, 0), (0, -.13, .56), (0, 1, .23), '#a5b0ac', 'body', .13, .015, bits=1); return m

# ---- roof
def roof_flat():                        # green waterproof floor inside a one metre wall; everything on the roof stands on y = 0
    m = Mesh(); h, t = 1.0, .15; m.shade = grime([(-W, W, h)], foot=.1, top=h, s=11); m.wall('tint', 'z+', 0, -W, W, 0, h, WHITE, step=.25); m.shade = grime(foot=0, top=h, s=4, rough=.14)
    m.wall('body', 'z-', -D, -W, W, 0, h, '#bdb9ae', step=.3); [m.wall('body', n, x, -D, 0, 0, h, '#b3b0a7', step=.3) for n, x in (('x+', W), ('x-', -W))]
    m.shade = grime(foot=.4, top=h, s=13, rough=.2); m.wall('body', 'z-', -t, -W + t, W - t, 0, h, '#c0bcb0', step=.6); m.wall('body', 'z+', -D + t, -W + t, W - t, 0, h, '#c0bcb0', step=.6); [m.wall('body', n, x, -D + t, -t, 0, h, '#c0bcb0', step=.8) for n, x in (('x-', W - t), ('x+', -W + t))]
    m.shade = grime(rough=.3, foot=0, s=14); m.box('body', -W, h, -t - .02, W, h + .06, .05, '#a5a299', 'lr'); m.box('body', -W, h, -D - .04, W, h + .06, -D + t + .02, '#a5a299', 'lr'); [m.box('body', *sorted((x * W, x * (W - t - .02)))[:1], h, -D + t, sorted((x * W, x * (W - t - .02)))[1], h + .06, -t, '#a5a299', 'kf') for x in (-1, 1)]
    m.shade = lambda p, n: 1.05 - .42 * noise(p[0] * 1.4, p[2] * 1.1, 2) - .25 * math.exp(-min(W - t - abs(p[0]), -t - p[2], p[2] + D - t) / .3); X, Z = np.linspace(-W + t, W - t, 9), np.linspace(-D + t, -t, 21)
    for a, b in zip(X, X[1:]):
        for c, d in zip(Z, Z[1:]): m.quad('body', (a, .004, c), (b, .004, c), (b, .004, d), (a, .004, d), '#5f8a74', (0, 1, 0))
    m.sockets = {'stair_house': [[0, 0, -8.6]], 'water_tank': [[-1., 0, -10.6], [1., 0, -10.6]], 'roof_tin': [[0, 0, 0]], 'tin_room': [[0, 0, -4.2]]}; return m

def stair_house():                      # 樓梯間: 2.8 wide, 3.2 deep, 2.4 high, flat top holds a water tank
    m = Mesh(); w, d, h = 1.4, 3.2, 2.4; hole = (-.95, .05, -.05, 2.05); m.shade = grime([(-w, w, h)], foot=.25, top=h, s=15); m.wall('tint', 'z+', 0, -w, w, 0, h, WHITE, [hole, (.35, 1.2, 1.05, 1.8)], .3, .12); m.wall('tint', 'z-', -d, -w, w, 0, h, WHITE, step=.5); [m.wall('tint', n, x, -d, 0, 0, h, WHITE, step=.5) for n, x in (('x+', w), ('x-', -w))]
    m.shade = grime(rough=.35, foot=0, s=16); m.box('body', -w - .18, h, -d - .18, w + .18, h + .14, .45, '#a5a299'); m.shade = grime(low=.05, foot=.3, rough=.2, s=17); m.box('body', -.95, .05, -.12, -.05, 2.05, -.07, '#5b7f86', 'kbt'); m.shade = None
    m.box('body', -.85, 1.15, -.07, -.15, 1.9, -.055, '#4b6c73', 'k'); m.box('body', -.85, .2, -.07, -.15, .95, -.055, '#4b6c73', 'k'); m.rod('metal', (-.17, 1.03, -.07), (-.17, 1.03, 0), .025, STEEL, k=6); m.box('body', -1.05, 0, 0, .05, .05, .3, CEMENT, 'kb')
    m.sockets = {'window_bath': [[.7, 1.2, 0]], 'water_tank': [[0, h + .14, -1.7]]}; return m

def roof_tin():                         # 鐵皮屋頂: open steel frame over the whole roof, gable to the street; eaves 2.4, ridge 3.4
    m = Mesh(); e, r, x1, z0, z1 = 2.4, 3.4, W + .12, -D - .25, .35; m.shade = lambda p, n: 1 - .16 * noise(p[0] * 3, p[2] * .8) - .14 * min(1, abs(p[0]) / W) * noise(p[2] * 6, 0)
    for s in (-1, 1): m.tin((0, r, z0), (0, r, z1), (s * x1, e - r, 0), (s * (r - e), x1, 0), pitch=.24)
    m.shade = None; m.bar('tint', (0, r + .03, z0), (0, r + .03, z1), .3, '#dfe2df', .03); P, B = '#6f7b80', '#7d888c'
    for z in np.linspace(-D + .3, -.3, 5):
        for s in (-1, 1): m.bar('body', (s * (W - .25), 0, z), (s * (W - .25), e + .06, z), .09, P); m.bar('body', (s * (W + .05), e - .06, z), (0, r - .07, z), .07, B)
        m.bar('body', (-W + .2, e, z), (W - .2, e, z), .07, B); m.bar('body', (0, e, z), (0, r - .08, z), .05, B)
    for s in (-1, 1): [m.bar('body', (s * (W + .05) * k, r + (e - r) * k - .05, z0 + .1), (s * (W + .05) * k, r + (e - r) * k - .05, z1 - .1), .05, B) for k in (.2, .6, .97)]
    m.shade = lambda p, n: 1 - .2 * noise(p[0] * 3, p[1] * 3); n = 24                 # closed gable triangles
    for z, o in ((z1 - .15, 1), (z0 + .15, -1)):
        for i in range(n):
            a, b = -W + 2 * W * i / n, -W + 2 * W * (i + 1) / n; ya, yb = (r - (r - e) * abs(v) / x1 - .03 for v in (a, b)); k, q = .03 * (i % 2), .03 * (1 - i % 2); [m.quad('tint', (a, e, z + k), (b, e, z + q), (b, yb, z + q), (a, ya, z + k), c, (0, 0, f)) for c, f in (('#eef0ed', o), ('#a4a6a3', -o))]
    return m

def tin_room():                         # 頂樓加蓋: a closed tin room 4.2 wide, 5.2 deep, roof slopes to the back
    m = Mesh(); w, d, hf, hb = 2.1, 5.2, 2.75, 2.3; m.shade = grime(foot=.35, top=2.6, s=20, rough=.15); Y = lambda z: hf + (hb - hf) * (-z / d)
    def sheet(a, b, y0, ya, yb, n):     # upright ribbed wall between two ground points
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); k = max(1, round(L / .2)); nn = np.array(n, float)
        for i in range(k):
            for t0, t1, o0, o1 in ((0, .55, 0, 0), (.55, .65, 0, 1), (.65, .9, 1, 1), (.9, 1, 1, 0)):
                p, q = (i + t0) / k, (i + t1) / k; P, Q = a + (b - a) * p + nn * .025 * o0, a + (b - a) * q + nn * .025 * o1; tp, tq = ya + (yb - ya) * p, ya + (yb - ya) * q
                for u in range(2): m.quad('tint', *[(X[0], y0 + (T - y0) * v / 2, X[1]) for X, T, v in ((P, tp, u), (Q, tq, u), (Q, tq, u + 1), (P, tp, u + 1))], '#eef0ed', (n[0], 0, n[1]))
    sheet((-w, 0), (-1.25, 0), 0, hf, hf, (0, 1)); sheet((-.35, 0), (.1, 0), 0, hf, hf, (0, 1)); sheet((1.7, 0), (w, 0), 0, hf, hf, (0, 1)); sheet((-1.25, 0), (-.35, 0), 2.05, hf, hf, (0, 1)); sheet((.1, 0), (1.7, 0), 0, 1., 1., (0, 1)); sheet((.1, 0), (1.7, 0), 2., hf, hf, (0, 1))
    sheet((-w, -d), (w, -d), 0, hb, hb, (0, -1)); sheet((w, 0), (w, -d), 0, hf, hb, (1, 0)); sheet((-w, 0), (-w, -d), 0, hf, hb, (-1, 0)); m.shade = None
    for x, y, u, v in ((.1, 1., 1.7, 2.),): m.box('metal', x, y, -.06, u, v, .03, ALU, 'kf'); m.quad('glass', (x, y, 0), (u, y, 0), (u, v, 0), (x, v, 0), '#33454b', (0, 0, 1)); [m.box('metal', a, y, 0, a + .05, v, .04, ALU, 'k') for a in (x, (x + u) / 2 - .025, u - .05)]; [m.box('metal', x, b, 0, u, b + .05, .04, ALU, 'k') for b in (y, v - .05)]
    m.shade = grime(foot=.3, rough=.2, s=22); m.box('body', -1.25, 0, -.04, -.35, 2.05, .01, '#8c9698', 'kbt'); m.shade = None; m.rod('metal', (-.47, 1.0, 0), (-.47, 1.0, .07), .025, STEEL, k=6)
    for x in (-w, w): m.bar('body', (x, 0, .01), (x, hf, .01), .06, '#d5d8d5')
    m.shade = lambda p, n: 1 - .28 * noise(p[0] * 3, p[2] * 1.2, 4); m.tin((-w - .2, hf + .06, .4), (w + .2, hf + .06, .4), (0, (hb - hf) * (d + .7) / d, -d - .7), (0, d, hf - hb)); return m

# ---- water tanks
def water_tank():                       # stainless steel, upright, on a steel stand
    m = Mesh(); y, R, H = .75, .55, 1.35; m.shade = lambda p, n: 1 - .15 * noise(p[0] * 4, p[1] * 6); P = [(0, 0), (R * .55, 0), (R, .1)]; n = 5; s = (H - .1) / n
    for i in range(n): b = .1 + i * s; P += [(R, b + s * .35), (R + .022, b + s * .5), (R, b + s * .65), (R, b + s)]
    P += [(R * .93, H + .06), (R * .42, H + .25), (R * .4, H + .3), (0, H + .33)]; m.lathe('metal', (0, y, 0), P, '#dfe3e4', 24); m.lathe('metal', (0, y + H + .3, 0), [(.17, 0), (.17, .07), (.12, .1), (0, .11)], '#c5cacc', 14)
    L = .42; c = '#7f8a8e'; m.shade = lambda p, n: 1 - .4 * noise(p[0] * 9, p[1] * 7)
    for x in (-L, L):
        for z in (-L, L): m.bar('body', (x, 0, z), (x, y + .05, z), .06, c); m.box('body', x - .08, 0, z - .08, x + .08, .04, z + .08, CEMENT, 'b')
    for q in (y - .03, .25):
        for u in (-L, L): m.bar('body', (-L, q, u), (L, q, u), .05, c); m.bar('body', (u, q, -L), (u, q, L), .05, c)
    for u in (-L, L): m.bar('body', (-L, .25, u), (L, y - .05, u), .03, c)
    m.shade = None; m.rod('body', (.3, y + .02, 0), (.3, 0, 0), .028, '#c9c5b6', k=6); m.rod('body', (0, y + 1.25, -R - .03), (0, 0, -R - .03), .022, '#5f7fa0', k=6); m.rod('body', (0, y + 1.25, -R - .03), (0, y + 1.25, -R + .05), .022, '#5f7fa0', k=6); return m

def water_tank_flat():                  # stainless steel, lying on its side
    m = Mesh(); R, L, y = .48, .85, .95; m.shade = lambda p, n: 1 - .15 * noise(p[0] * 5, p[1] * 5); T = np.linspace(0, 2 * math.pi, 23); P = [(0, -L - .2), (.25, -L - .17), (.42, -L - .08), (R, -L)]
    for i in range(6): b = -L + 2 * L * i / 6; s = 2 * L / 6; P += [(R, b + s * .35), (R + .02, b + s * .5), (R, b + s * .65), (R, b + s)]
    P += [(.42, L + .08), (.25, L + .17), (0, L + .2)]; d = lambda t: np.array([0, math.cos(t), math.sin(t)]); c = np.array([0, y, 0])
    for (r0, a), (r1, b) in zip(P, P[1:]):
        t = np.array([r1 - r0, b - a]); t = t / np.linalg.norm(t); N = lambda q: d(q) * t[1] + np.array([-t[0], 0, 0])
        for p, q in zip(T, T[1:]): m.quad('metal', c + d(p) * r0 + [a, 0, 0], c + d(q) * r0 + [a, 0, 0], c + d(q) * r1 + [b, 0, 0], c + d(p) * r1 + [b, 0, 0], '#dfe3e4', N((p + q) / 2), [N(p), N(q), N(q), N(p)])
    m.lathe('metal', (0, y + R - .02, 0), [(.17, 0), (.17, .1), (.12, .13), (0, .14)], '#c5cacc', 14); g = '#7f8a8e'
    for x in (-.6, .6):
        for z in (-.36, .36): m.bar('body', (x, 0, z), (x, y - .22, z), .06, g)
        m.bar('body', (x, y - .5, -.4), (x, y - .5, .4), .06, g); m.bar('body', (x, y - .5, 0), (x, y - .46, 0), .3, g)
    for z in (-.36, .36): m.bar('body', (-.6, .2, z), (.6, .2, z), .05, g)
    m.rod('body', (.3, y - R, 0), (.3, 0, 0), .028, '#c9c5b6', k=6); return m

PARTS = [(arcade, '騎樓', 'wall_tile'), (room, '一樓空屋', None), (shutter, '鐵捲門', None), (shutter_half, '鐵捲門（半開）', None), (shutter_dented, '鐵捲門（撞凹）', None),
         (shell, '樓層側牆和後牆', None), (front_wide, '外牆：一扇大窗', 'wall_tile'), (front_two, '外牆：兩扇窗', 'wall_tile'), (front_balcony, '外牆：陽台', 'wall_tile'),
         (window_wide, '鋁窗（四片）', None), (window_half, '鋁窗（兩片）', None), (window_bath, '浴室氣窗', None), (door_balcony, '陽台落地門', None), (grille_wide, '鐵窗（大）', None), (grille_half, '鐵窗（小）', None),
         (ac_split, '分離式冷氣室外機', None), (ac_window, '窗型冷氣', None),
         (roof_flat, '頂樓和女兒牆', 'wall_tile'), (stair_house, '樓梯間', None), (roof_tin, '鐵皮屋頂', None), (tin_room, '頂樓加蓋鐵皮屋', None), (water_tank, '水塔（直立）', None), (water_tank_flat, '水塔（橫躺）', None)]
FOLDER = {n: d for d, names in {'ground_floor': 'arcade room shutter shutter_half shutter_dented', 'walls': 'shell front_wide front_two front_balcony', 'windows': 'window_wide window_half window_bath door_balcony grille_wide grille_half', 'utilities': 'ac_split ac_window water_tank water_tank_flat', 'roofs': 'roof_flat stair_house roof_tin tin_room'}.items() for n in names.split()}
if __name__ == '__main__':
    f = os.path.join(OUT, 'index.json'); raw = open(f, encoding='utf8').read(); ix = json.loads(raw); items = {}
    for fn, zh, tex in PARTS: n = fn.__name__; items[n] = {'zh': zh, **fn().save(n, FOLDER[n]), **({'tint_texture': f'base/textures/surface/{tex}_c.webp'} if tex else {})}; print(n, items[n]['tris'], items[n]['size'])
    ix['categories'][KIND] = {'zh': '房屋零件', 'items': items}; open(f, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
