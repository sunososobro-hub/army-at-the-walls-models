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
def arcade():                           # 騎樓: open at both sides so a row of houses makes one covered walk
    m = Mesh(); o = 1.85; m.shade = grime(low=.15, foot=.3, top=G)
    for x in (-1, 1):
        a, b = sorted((x * W, x * (W - .32))); m.wall('tint', 'z+', 0, a, b, 0, 2.95, WHITE); m.wall('tint', 'z-', -.5, a, b, .15, 3.25, WHITE); m.wall('tint', 'x-' if x > 0 else 'x+', x * (W - .32), -.5, 0, .15, 3.25, WHITE); m.wall('tint', 'x+' if x > 0 else 'x-', x * W, -.5, 0, .15, 3.25, WHITE)
        a, b = sorted((x * W, x * o)); m.wall('tint', 'z+', -A, a, b, .15, 3.25, WHITE)
    m.wall('tint', 'z+', 0, -W, W, 2.95, G, WHITE); m.wall('tint', 'z-', -.3, -W + .32, W - .32, 2.95, 3.25, WHITE); m.quad('tint', (-W + .32, 2.95, 0), (W - .32, 2.95, 0), (W - .32, 2.95, -.3), (-W + .32, 2.95, -.3), WHITE, (0, -1, 0))
    m.wall('tint', 'z+', -A, -o, o, 2.9, 3.25, WHITE); [m.quad('tint', (x * o, .15, -A), (x * o, .15, -A - .2), (x * o, 2.9, -A - .2), (x * o, 2.9, -A), WHITE, (-x, 0, 0)) for x in (-1, 1)]; m.quad('tint', (-o, 2.9, -A), (o, 2.9, -A), (o, 2.9, -A - .2), (-o, 2.9, -A - .2), WHITE, (0, -1, 0))
    m.shade = lambda p, n: .8 + .2 * noise(p[0] * 3, p[2] * 3) - .12 * (abs(p[0]) > 2.2)
    m.quad('body', (-W, 3.25, -.3), (W, 3.25, -.3), (W, 3.25, -A), (-W, 3.25, -A), '#d9d5ca', (0, -1, 0)); [m.quad('body', (x * W, 3.25, -A), (x * W, G, -A), (x * W, G, 0), (x * W, 3.25, 0), CEMENT, (x, 0, 0)) for x in (-1, 1)]
    n = 6                               # terrazzo floor squares, two close shades
    for i in range(n):
        for j in range(4): x0, x1 = -W + 2 * W * i / n, -W + 2 * W * (i + 1) / n; z0, z1 = -A - .2 + (A + .1) * j / 4, -A - .2 + (A + .1) * (j + 1) / 4; m.quad('body', (x0, .15, z0), (x1, .15, z0), (x1, .15, z1), (x0, .15, z1), ('#a39d90', '#948e82')[(i + j) % 2], (0, 1, 0))
    m.shade = grime(foot=.35); m.quad('body', (-W, .15, -.1), (W, .15, -.1), (W, .15, .12), (-W, .15, .12), SLAB, (0, 1, 0)); m.quad('body', (-W, 0, .12), (W, 0, .12), (W, .15, .12), (-W, .15, .12), SLAB, (0, 0, 1)); [m.quad('body', (x * W, 0, -A), (x * W, 0, .12), (x * W, .15, .12), (x * W, .15, -A), CEMENT, (x, 0, 0)) for x in (-1, 1)]
    m.quad('body', (-.95, .151, .1), (.95, .151, .1), (.95, 0, .5), (-.95, 0, .5), CEMENT, (0, 1, .3)); [m.quad('body', (x * .95, .15, .1), (x * .95, 0, .1), (x * .95, 0, .5), (x * .95, 0, .5), CEMENT, (x, 0, 0)) for x in (-1, 1)]
    m.shade = None; m.box('body', -.62, 3.17, -1.72, .62, 3.25, -1.58, '#e8e8e2', 't'); m.rod('body', (-.58, 3.14, -1.65), (.58, 3.14, -1.65), .018, '#fbfbf4', k=6)
    m.box('body', 1.98, 1.35, -A, 2.18, 1.75, -A + .1, ALU, 'k'); m.box('body', 1.99, 1.0, -A, 2.17, 1.27, -A + .11, '#7f9a4a', 'k')      # meter and letter box
    m.sockets = {'shutter': [[0, .15, -A]], 'room': [[0, 0, 0]], 'up': [[0, G, 0]]}; return m

def room():                             # behind the shutter: outer walls and one empty room, so a half open shutter shows something and the player can walk in
    m = Mesh(); z = -A - .2; back = [(-1.95, .15, -1.05, 2.2), (.5, 1., 1.7, 2.4)]; m.shade = grime(low=0, foot=.35, s=2)
    m.wall('body', 'x+', W, -D, -A, 0, G, CEMENT, step=.8); m.wall('body', 'x-', -W, -D, -A, 0, G, CEMENT, step=.8); m.wall('body', 'z-', -D, -W, W, 0, G, CEMENT, back, .5, .1)
    m.shade = lambda p, n: (.75 - .1 * noise(p[0] + p[2], p[1])) * (1 - .45 * min(1, max(0, (-A - p[2]) / 7)))
    for x in (-1, 1): m.wall('body', 'x-' if x > 0 else 'x+', x * (W - .1), -D + .12, z, .15, 3.25, '#d5d2c4', step=1.4)
    m.wall('body', 'z+', -D + .12, -W + .1, W - .1, .15, 3.25, '#d5d2c4', back, .8); m.wall('body', 'z-', z, -W + .1, W - .1, .15, 3.25, '#d5d2c4', [(-1.85, .15, 1.85, 2.9)], .8)
    for i in range(6): a, b = -D + (D + z) * i / 6, -D + (D + z) * (i + 1) / 6; m.quad('body', (-W, .15, a), (W, .15, a), (W, .15, b), (-W, .15, b), '#8c867a', (0, 1, 0)); m.quad('body', (-W, 3.25, a), (W, 3.25, a), (W, 3.25, b), (-W, 3.25, b), '#c9c6ba', (0, -1, 0))
    m.shade = None; m.box('metal', -1.95, .15, -D + .03, -1.05, 2.2, -D + .08, '#8e9497'); m.rod('metal', (-1.15, 1.1, -D - .02), (-1.15, 1.1, -D + .12), .03, STEEL, k=6)
    m.sockets = {'window_half': [[1.1, 1., -D, 180]]}; return m

def shutter(gap=0., bent=False):
    m = Mesh(); w, H, n = 1.85, 2.75, 28; sl = (H - .12) / n; r = np.random.default_rng(5)
    def dent(x, y): return -.16 * math.exp(-((x - .35) / .5) ** 2 - ((y - .75) / .42) ** 2) - .07 * math.exp(-((x + .9) / .3) ** 2 - ((y - 1.3) / .3) ** 2) if bent else 0.
    m.shade = lambda p, n: 1 - .1 * noise(p[0] * 2, p[1]) - .28 * math.exp(-max(0, p[1] - gap) / .3) * (.4 + .6 * noise(p[0] * 4, 0)) - (.35 * min(1, -dent(p[0], p[1]) / .16) if bent else 0)
    X = list(np.linspace(-w + .05, w - .05, 12 if bent else 5))
    for i in range(n):
        y = .12 + i * sl
        if y < gap: continue
        for a, b in zip(X, X[1:]):
            P = [(y, .0), (y + sl * .18, .022), (y + sl * .82, .022), (y + sl, .0)]
            for (p, d), (q, e) in zip(P, P[1:]): m.quad('tint', (a, p, -.12 + d + dent(a, p)), (b, p, -.12 + d + dent(b, p)), (b, q, -.12 + e + dent(b, q)), (a, q, -.12 + e + dent(a, q)), '#eceeec', (0, 0, 1))
            if gap: m.quad('tint', (a, y, -.13 + dent(a, y)), (b, y, -.13 + dent(b, y)), (b, y + sl, -.13 + dent(b, y + sl)), (a, y + sl, -.13 + dent(a, y + sl)), '#a5a7a5', (0, 0, -1))
    g = gap; m.shade = None; m.box('metal', -w + .05, g, -.15, w - .05, g + .12, -.085, '#9aa0a2')
    for x in (-1, 1): a, b = sorted((x * w, x * (w - .08))); m.box('metal', a, 0, -.17, b, H, -.06, ALU, 'k')
    m.box('metal', -.13, g + .03, -.085, .13, g + .09, -.06, DARK, 'k')
    m.shade = grime(foot=0, rough=.15); m.box('tint', -w, H - .3, -.2, w, H, .02, '#e3e5e2', 't'); m.shade = None; m.box('body', w - .02, 1.05, 0, w + .1, 1.25, .035, '#d8d6cc', 'k'); m.box('body', w + .01, 1.09, .035, w + .07, 1.21, .042, '#3c8f5a', 'k'); return m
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
RUSTY = np.array([.72, .47, .33])
def sheeting(m, a, b, down, n, col='#f2f3f1', pitch=.24, h=.03, bits=3, clear=(), under='#9fa19e', screws=()):
    """corrugated roof sheets: like Mesh.tin, plus single clear plastic bays (`clear`, rib numbers), a slightly different tone per sheet of four ribs, and rows of screws at these parts of the slope"""
    a, b, down, n = (np.array(v, float) for v in (a, b, down, n)); n /= np.linalg.norm(n); L = np.linalg.norm(b - a); e = (b - a) / L; k = max(1, round(L / pitch)); p = L / k; base = m.shade; f = down / np.linalg.norm(down)
    for i in range(k):
        w = [(0, 0), (.52, 0), (.64, h), (.88, h), (1, 0)]; own = i in clear; t = 1 - .055 * ((i // 4 * 7) % 4 == 1) - .03 * ((i // 4) % 3 == 0) - .05 * (i % 4 == 3); P = [a + e * (i + x) * p + n * y for x, y in w]
        for q, (u, v) in enumerate(zip(P, P[1:])):
            m.shade = (lambda x, n: (.94 + .06 * noise(x[0] * 4, x[2] * 4))) if own else lambda x, n, t=t: base(x, n) * t
            for j in range(1 if own else bits): c = 1 if own else bits; m.quad('body' if own else 'tint', u + down * j / c, v + down * j / c, v + down * (j + 1) / c, u + down * (j + 1) / c, '#d3dccb' if own else col, n)
            m.shade = None; m.quad('body' if own else 'tint', *[x - n * .004 for x in (u, v, v + down, u + down)], '#eef3e2' if own else under, -n)
        if i % 2 == 0 and not own:
            for y in screws: c = a + e * (i + .76) * p + n * (h + .002) + down * y; m.quad('body', c - e * .017 - f * .017, c + e * .017 - f * .017, c + e * .017 + f * .017, c - e * .017 + f * .017, '#6d5648', n)
    m.shade = base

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
    bare = lin('#a19d92') / lin('#5f8f77'); X, Z = np.linspace(-i, i, 10), np.linspace(k, -t, 24)
    def floor(p, n):                    # paint worn through to cement where people walk and water stands
        w = noise(p[0] * 1.7 + 2, p[2] * 1.3, 2) * .6 + noise(p[0] * 4, p[2] * 3.1, 7) * .4; r = min(1, max(0, (w - .66) / .16)) * .75; e = min(i - abs(p[0]), -t - p[2], p[2] - k)
        return (1.06 - .22 * noise(p[0] * 2.2, p[2] * 1.9, 9) - .3 * math.exp(-e / .22) - .28 * math.exp(-((p[0] - 1.6) ** 2 + (p[2] + .9) ** 2) / .6)) * (1 - r + r * bare)
    m.shade = floor
    for a, b in zip(X, X[1:]):
        for c, d in zip(Z, Z[1:]): m.quad('body', (a, .004, c), (b, .004, c), (b, .004, d), (a, .004, d), '#5f8f77', (0, 1, 0))
    m.shade = None; J = [-3., -6., -9.]
    for z in J: m.quad('body', (-i, .008, z - .014), (i, .008, z - .014), (i, .008, z + .014), (-i, .008, z + .014), '#39584a', (0, 1, 0))
    for z0, z1 in zip([-t, *J], [*J, k]): m.quad('body', (-.012, .008, z1 + .014 * (z1 != k)), (.012, .008, z1 + .014 * (z1 != k)), (.012, .008, z0 - .014 * (z0 != -t)), (-.012, .008, z0 - .014 * (z0 != -t)), '#39584a', (0, 1, 0))
    x, z = i - .14, -t - .16; m.quad('body', (x - .11, .009, z - .11), (x + .11, .009, z - .11), (x + .11, .009, z + .11), (x - .11, .009, z + .11), '#2c3a34', (0, 1, 0)); m.lathe('body', (x, .009, z), [(.075, 0), (.075, .025), (.05, .055), (0, .065)], '#8b8f8c', 8)                           # drain with a dome grate
    m.sockets = {'stair_house': [[0, 0, -8.6]], 'water_tank': [[-1., 0, -10.6], [1., 0, -10.6]], 'roof_tin': [[0, 0, 0]], 'tin_room': [[0, 0, -4.2]]}; return m

def stair_house():                      # 樓梯間: 2.8 wide, 3.2 deep, 2.4 high, flat top holds a water tank
    m = Mesh(); w, d, h = 1.4, 3.2, 2.4; f = .22; hole, win = (-.95, .05, -.05, 2.05), (.35, 1.2, 1.05, 1.8); m.shade = grime([(-w, w, h), (.3, 1.1, 1.17)], foot=.3, low=f, top=h, s=15)
    m.wall('tint', 'z+', 0, -w, w, f, h, WHITE, [hole, win], .42, .12); m.wall('tint', 'z-', -d, -w, w, f, h, WHITE, step=.7); [m.wall('tint', n, x, -d, 0, f, h, WHITE, step=.65) for n, x in (('x+', w), ('x-', -w))]
    m.shade = lambda p, n: .92 - .3 * noise(p[0] * 3 + p[2] * 3, p[1], 3) - .25 * math.exp(-p[1] / .06); s = .018; C = '#8f8c83'                    # cement foot
    m.box('body', -w - s, 0, 0, -.95, f, s, C, 'bk'); m.box('body', -.05, 0, 0, w + s, f, s, C, 'bk'); [m.box('body', *((w, 0, -d) if x > 0 else (-w - s, 0, -d)), *((w + s, f, 0) if x > 0 else (-w, f, 0)), C, 'bf' + ('l' if x > 0 else 'r')) for x in (-1, 1)]; m.box('body', -w - s, 0, -d - s, w + s, f, -d, C, 'bf')
    e = .18; X0, X1, Z0, Z1 = -w - e, w + e, -d - e, .45; q = .035; m.shade = grime(rough=.35, foot=0, s=16); E = '#a5a299'                       # roof slab: bent edge on top, drip edge below
    ring = lambda o, y: [(X0 + o, y, Z1 - o), (X1 - o, y, Z1 - o), (X1 - o, y, Z0 + o), (X0 + o, y, Z0 + o)]; A, B, T = ring(0, h), ring(0, h + .14 - q), ring(q, h + .14); U = ring(.07, h)
    for k, n in enumerate(((0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0))): j = (k + 1) % 4; m.quad('body', A[k], A[j], B[j], B[k], E, n); m.quad('body', B[k], B[j], T[j], T[k], '#b4b1a7', (n[0], 1, n[2])); m.quad('body', A[k], A[j], U[j], U[k], '#6f6d66', (0, -1, 0))
    m.quad('body', *U, '#bab7ac', (0, -1, 0)); m.shade = lambda p, n: 1 - .35 * noise(p[0] * 2, p[2] * 2, 5); x, z = [X0 + q, 0, X1 - q], [Z0 + q, -2.2, -.9, Z1 - q]; [m.quad('body', (a, h + .14, c), (b, h + .14, c), (b, h + .14, g), (a, h + .14, g), '#9a978d', (0, 1, 0)) for a, b in zip(x, x[1:]) for c, g in zip(z, z[1:])]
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
    m.sockets = {'window_bath': [[.7, 1.2, 0]], 'water_tank': [[0, h + .14, -1.7]]}; return m

def roof_tin():                         # 鐵皮屋頂: open steel frame over the whole roof, gable to the street; eaves 2.4, ridge 3.4
    m = Mesh(); e, r, x1, z0, z1 = 2.4, 3.4, W + .12, -D - .25, .35; P, B, white = '#6f7b80', '#7d888c', '#e6e9e6'
    def old(p, n):                      # rust creeps up from the eaves, dust runs down in stripes
        u = min(1, abs(p[0]) / x1); k = 1.02 - .13 * noise(p[0] * 3, p[2] * .8) - .16 * u * noise(p[2] * 6, 0); c = u ** 3 * max(0, noise(p[2] * 2.3, 1, 4) - .3) * 1.1 + .5 * max(0, noise(p[2] * 1.1, p[0] * 2, 8) - .8); return k * (1 - c + c * RUSTY)
    m.shade = old
    for s in (-1, 1): sheeting(m, (0, r, z0), (0, r, z1), (s * x1, e - r, 0), (s * (r - e), x1, 0), clear=(9, 24, 39), screws=(.2, .6, .95))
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
    D1 = np.array([0, (hb - hf) * (d + .7) / d, -d - .7]); sheeting(m, (-w - .2, hf + .06, .4), (w + .2, hf + .06, .4), D1, (0, d, hf - hb), pitch=.19, h=.028, bits=3, clear=(7, 16), screws=(.08, .5, .92))
    m.shade = None; y = hf + .06; yb = y + D1[1]; zb = .4 + D1[2]
    m.box('tint', -w - .2, y - .09, .385, w + .2, y + .03, .4, trim)     # fascia, side flashing, back gutter with its pipe
    for x in (-1, 1): a = np.array([x * (w + .2), y, .4]); b = a + D1; up, dn, i = np.array([0, .035, 0]), np.array([0, -.08, 0]), np.array([-x * .07, 0, 0]); m.quad('tint', a + dn, b + dn, b + up, a + up, trim, (x, 0, 0)); m.quad('tint', a + up, b + up, b + up + i, a + up + i, trim, (0, 1, 0)); j = np.array([-x * .006, 0, 0]); m.quad('tint', a + dn + j, b + dn + j, b + up + j, a + up + j, '#9fa19e', (-x, 0, 0))
    m.box('body', -w - .18, yb - .12, zb - .02, w + .18, yb - .02, zb + .09, '#aab3b4', 't'); m.quad('body', (-w - .17, yb - .05, zb - .01), (w + .17, yb - .05, zb - .01), (w + .17, yb - .05, zb + .08), (-w - .17, yb - .05, zb + .08), '#4d5557', (0, 1, 0)); x = w - .25; m.rod('body', (x, yb - .12, zb + .035), (x, yb - .3, -d - .075), .033, '#c3c0b2', k=6, caps=False); m.rod('body', (x, yb - .29, -d - .075), (x, .08, -d - .075), .033, '#c3c0b2', k=6); return m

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
