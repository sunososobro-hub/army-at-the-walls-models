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

# ---- windows: origin is the bottom middle of the opening, on the wall face. Painted once, no textures: what is behind the glass (curtain, dark room) is vertex colour on the glass itself
CLOTH, LACE, ROOM, GUM = '#8d8672', '#7e8f8c', '#25343a', '#23282a'
def ring(m, mat, r, t, zf, zb, col, lip=False):
    """square frame r = (x0, y0, x1, y1), t wide, mitred: the front, the inner edge back to zb, and with lip the outer edge too (t = 0: only that)"""
    a, b, c, d = r; O = [(a, b), (c, b), (c, d), (a, d)]; I = [(a + t, b + t), (c - t, b + t), (c - t, d - t), (a + t, d - t)]; N = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    for i in range(4):
        j = (i + 1) % 4; o, p, q, k = O[i], O[j], I[j], I[i]
        if t: m.quad(mat, (*o, zf), (*p, zf), (*q, zf), (*k, zf), col, (0, 0, 1)); m.quad(mat, (*k, zf), (*q, zf), (*q, zb), (*k, zb), col, (-N[i][0], -N[i][1], 0))
        if lip: m.quad(mat, (*o, zf), (*p, zf), (*p, zb), (*o, zb), col, (*N[i], 0))
def room_glass(m, r, z, h, lean=.16):
    """dark room behind clear glass, lighter towards the top where the sky mirrors, with one slanted band of sky"""
    a, b, c, d = r; w = c - a; X = [(a, a), (a + w * .30 - lean / 2, a + w * .30 + lean / 2), (a + w * .62 - lean / 2, a + w * .62 + lean / 2), (c, c)]; m.shade = lambda p, n: .75 + .75 * (p[1] / h) ** 2
    for (p, q), (u, v), k in zip(X, X[1:], (ROOM, '#3d525a', ROOM)): m.quad('glass', (p, b, z), (u, b, z), (v, d, z), (q, d, z), k, (0, 0, 1))
def curtain(m, r, z, h, col=CLOTH, fold=.115, seed=0.):
    """hanging cloth: one strip per half fold, light on the ridge and dark in the valley; the ledge above keeps the top in shade"""
    a, b, c, d = r; n = max(2, round((c - a) / fold * 2)); X = [a + (c - a) * (i + (.22 * math.sin(i * 2.3 + seed) if 0 < i < n else 0)) / n for i in range(n + 1)]
    for i, (u, v) in enumerate(zip(X, X[1:])): m.shade = lambda p, q, u=u, v=v, i=i: (1.12 if (abs(p[0] - u) < abs(p[0] - v)) == (i % 2 == 0) else .62) * (1.02 - .34 * (p[1] / h) ** 2); m.quad('glass', (u, b, z), (v, b, z), (v, d, z), (u, d, z), col, (0, 0, 1))
def sash(m, r, z, t, fill, col, h, rail=None, cloth=CLOTH, foot='#7f918c'):
    """one sliding leaf: aluminium frame, black rubber, glass; fill: 'c' curtain, 'l' or 'r' curtain drawn to that side, 'd' dark room, 's' fly screen"""
    m.shade = None; ring(m, 'metal', r, t, z + .025, z + .006, col, True); a, b, c, d = r[0] + t, r[1] + t, r[2] - t, r[3] - t; ring(m, 'metal', (a, b, c, d), .012, z + .006, z, GUM); a, b, c, d = a + .012, b + .012, c - .012, d - .012
    if rail:                            # below the rail: frosted glass
        m.box('metal', a - .012, rail, z, c + .012, rail + t, z + .024, col, 'klr'); m.shade = lambda p, q: .8 + .4 * p[1] / rail; m.quad('glass', (a, b, z), (c, b, z), (c, rail, z), (a, rail, z), foot, (0, 0, 1)); b = rail + t
    w = c - a
    if fill == 'c': curtain(m, (a, b, c, d), z, h, cloth, seed=r[0])
    elif fill == 'l': curtain(m, (a, b, a + w * .42, d), z, h, cloth, seed=r[0]); room_glass(m, (a + w * .42, b, c, d), z, h, .08)
    elif fill == 'r': curtain(m, (c - w * .42, b, c, d), z, h, cloth, seed=r[0]); room_glass(m, (a, b, c - w * .42, d), z, h, .08)
    elif fill == 's': m.shade = lambda p, n: .95 + .2 * p[1] / h; m.quad('glass', (a, b, z), (c, b, z), (c, d, z), (a, d, z), '#59645f', (0, 0, 1))
    else: room_glass(m, (a, b, c, d), z, h)
    m.shade = None
def pane(w, h, fills, back, t=.045, z=-.13, col=ALU, rail=None, pull=.5, cloth=CLOTH):
    """sliding window: fills has one letter per leaf (see sash); back: which leaves run on the inner track"""
    m = Mesh(); a, n, f = w / 2, len(fills), .05; s = (w - 2 * f + (n - 1) * t) / n; zf = z + .05
    ring(m, 'metal', (-a, 0, a, h), .02, zf, zf - .012, col); ring(m, 'metal', (-a, 0, a, h), 0, zf, z - .06, col, True); ring(m, 'metal', (-a + .02, .02, a - .02, h - .02), f - .02, zf - .012, z - .045, col)
    m.box('metal', -a + f, f, z + .008, a - f, f + .014, z + .014, col, 'klrb')                                                  # the lip between the two tracks
    for i, k in enumerate(fills):
        x = -a + f + i * (s - t); q = z - .02 - .025 * (str(i) in back); sash(m, (x, f, x + s, h - f), q, t, k, col, h, rail, cloth)
        side = 1 if i + 1 < n and (i % 2 == 0) else -1; u = x + s - t / 2 if side > 0 else x + t / 2; y = h * pull                  # finger pull, dark, sunk in the stile
        m.quad('metal', (u - .011, y - .07, q + .0265), (u + .011, y - .07, q + .0265), (u + .011, y + .07, q + .0265), (u - .011, y + .07, q + .0265), GUM, (0, 0, 1))
    return m
def latch(m, x, y, z): m.box('metal', x - .016, y - .035, z, x + .016, y + .035, z + .012, '#d9dddd', 'k'); m.box('metal', x - .012, y + .005, z + .012, x + .045, y + .025, z + .022, DARK, 'k')
def window_wide(): m = pane(2.4, 1.4, 'cldc', '03'); latch(m, 0, .74, -.125); return m
def window_half(): m = pane(1.2, 1.4, 'cr', '0', cloth=LACE); latch(m, -.022, .74, -.125); return m
def door_balcony(): return pane(2.4, 2.2, 'cdr', '02', .06, -.08, rail=.85, pull=.47, cloth='#86837c')
def window_bath():                      # 浴室氣窗: glass louvres on one side, an exhaust fan on the other
    m = Mesh(); w, h, c, z = .35, .6, '#d9dbd8', -.13; ring(m, 'metal', (-w, 0, w, h), .05, z + .05, z - .03, c); ring(m, 'metal', (-w, 0, w, h), 0, z + .05, z - .06, c, True); m.box('metal', -.02, .05, z - .03, .02, h - .05, z + .035, c, 'kbt')
    m.quad('glass', (-.30, .05, z - .028), (-.02, .05, z - .028), (-.02, .55, z - .028), (-.30, .55, z - .028), '#2f3c3d', (0, 0, 1)); n = 6; s = .5 / n
    for i in range(n):                  # louvres: every blade leans out at the bottom and hides the top of the one below
        y = .05 + i * s; m.shade = lambda p, q, y=y: .82 + .42 * (p[1] - y) / s; m.quad('glass', (-.30, y + .004, z + .024), (-.02, y + .004, z + .024), (-.02, y + s + .008, z - .018), (-.30, y + s + .008, z - .018), '#6d857f', (0, .3, 1), [(0, -.05, 1)] * 4); m.shade = None; m.quad('glass', (-.30, y - .002, z + .018), (-.02, y - .002, z + .018), (-.02, y + .004, z + .024), (-.30, y + .004, z + .024), '#a9c0b8', (0, -.3, 1))
    x0, x1, y0, y1 = .02, .30, .27, .55; cx, cy, R, k = .16, .41, .118, 16; zz = z + .012; T = [2 * math.pi * i / k for i in range(k + 1)]; P = [(cx + R * math.cos(t), cy + R * math.sin(t)) for t in T]
    sq = lambda t: (cx + .14 * max(-1, min(1, math.cos(t) * 1.4142)), cy + .14 * max(-1, min(1, math.sin(t) * 1.4142)))
    for i in range(k):
        p, q, t, u = P[i], P[i + 1], T[i], T[i + 1]; m.quad('metal', (*p, zz), (*q, zz), (*sq(u), zz), (*sq(t), zz), '#c9ccc6', (0, 0, 1)); m.quad('metal', (*p, zz), (*q, zz), (*q, z - .03), (*p, z - .03), '#8b8f8b', (cx - p[0], cy - p[1], 0))
        if i % 2 == 0: r = P[(i + 2) % k]; m.quad('glass', (cx, cy, z - .029), (*p, z - .029), (*q, z - .029), (*r, z - .029), '#1d2526', (0, 0, 1))
    for i in range(5):                  # fan blades, twisted
        t = i * 2 * math.pi / 5 + .3; e = lambda r, a, d: (cx + r * math.cos(t + a), cy + r * math.sin(t + a), z + d); m.quad('metal', e(.02, 0, -.016), e(.105, -.12, -.022), e(.108, .62, -.004), e(.03, .9, -.008), '#7e8a8c', (0, 0, 1))
    m.box('metal', cx - .022, cy - .022, z - .02, cx + .022, cy + .022, z + .004, '#aeb4b2', 'k'); [m.box('metal', cx - .118, cy + v - .003, z + .006, cx + .118, cy + v + .003, z + .013, '#b9bdb8', 'klr') for v in (-.05, .05)]
    m.box('metal', .02, .245, z - .02, .30, .27, z + .02, c, 'klr'); m.shade = lambda p, q: .8 + .8 * p[1]; m.quad('glass', (.02, .05, z - .01), (.30, .05, z - .01), (.30, .245, z - .01), (.02, .245, z - .01), '#8fa3a0', (0, 0, 1)); m.shade = None; return m

def bar4(m, a, b, w, col, d=None):      # square bar without ends: they are welded into the next bar
    a, b = np.array(a, float), np.array(b, float); x, y = m.frame(a, b); d = d or w; c = [x * i * w / 2 + y * j * d / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4): j = (i + 1) % 4; m.quad('tint', a + c[i], a + c[j], b + c[j], b + c[i], col, c[i] + c[j])
def bent(m, P, z, w, col, closed=False):
    """flat iron bent along the points P (x, y), two faces with a ridge to the street, no back"""
    P = [np.array(p, float) for p in P]; n = len(P); R = []
    for i in range(n):
        d = (P[(i + 1) % n] - P[i - 1]) if closed else P[min(i + 1, n - 1)] - P[max(i - 1, 0)]; d /= np.linalg.norm(d); s = np.array([-d[1], d[0]]) * w / 2; R.append(((*(P[i] + s), z - w * .45), (*P[i], z + w * .55), (*(P[i] - s), z - w * .45), s))
    for i in range(n if closed else n - 1):
        a, b = R[i], R[(i + 1) % n]; o = np.array([*a[3], 0.]) / (w / 2); m.quad('tint', a[0], b[0], b[1], a[1], col, o + (0, 0, .5)); m.quad('tint', a[1], b[1], b[2], a[2], col, (0, 0, .5) - o)
def flower_panel(m, cx, cy, hw, hh, z, c):  # 鐵窗花: a plum blossom in a ring, four scrolls in the corners
    R = .2; T = lambda n: [2 * math.pi * i / n for i in range(n)]; bent(m, [(cx + R * math.cos(t), cy + R * math.sin(t)) for t in T(16)], z, .022, c, True)
    bent(m, [(cx + r * math.sin(t), cy + r * math.cos(t)) for i, t in enumerate(T(20)) for r in [(.078, .138, .152, .138)[i % 4]]], z, .02, c, True)
    q = R / math.sqrt(2)
    for sx in (-1, 1):
        for sy in (-1, 1):              # from the ring out to the corner, then curling back in
            X, Y, r = hw - .128, hh - .13, .115; S = [(q, q)] + [(X + r * k * math.cos(t), Y + r * k * math.sin(t)) for k, t in ((1.02, -.95), (1., -.25), (1., .4), (1., 1.05), (.98, 1.7), (.94, 2.4), (.84, 3.2), (.68, 4.1), (.48, 5.2))]
            bent(m, [(cx + sx * x, cy + sy * y) for x, y in S], z, .02, c)
    for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1)): bent(m, [(cx + u * R, cy + v * R), (cx + u * hw, cy + v * hh)], z, .02, c)
def grille(w):                          # 鐵窗: a steel cage outside the window with a small tin roof
    m = Mesh(); a, h, d = w / 2 + .1, 1.6, .55; b0 = -.12; c = '#dfe1de'; t = .022; y1, y2 = b0 + .5, h - .35; Y = (b0, y1, y2, h)
    def rust(p, n):                     # brown at the welds and at the foot, runs down a little
        g = min(p[1] - v if p[1] >= v else (v - p[1]) * .5 for v in Y); k = max(0, min(1, (noise(p[0] * 7, p[1] * 5 + p[2] * 9, 2) - .3) * 1.5)) * math.exp(-g / .05) * .32 + .16 * math.exp(-(p[1] - b0) / .1); return (1 - .2 * noise(p[0] * 6, p[1] * 5)) * (1 - min(.85, k) * np.array([.42, .68, .82]))
    m.shade = rust
    for y in Y: m.bar('tint', (-a, y, d), (a, y, d), .032, c); [bar4(m, (x * a, y, .0), (x * a, y, d), .032, c) for x in (-1, 1)]
    k = round(w / 1.2); hw, cy = .43, (y1 + y2) / 2; C = [-w / 2 + .6 + i * 1.2 for i in range(k)]
    def upright(x, y0, y3, z, r):       # split at the rails, so the rust has points to sit on
        bar4(m, (x, y0, z), (x, y3, z), r, c)
    for x in np.linspace(-a, a, round(2 * a / .125) + 1):
        if min(abs(x - q) for q in C) < hw + .035: upright(x, b0, y1, d, t); upright(x, y2, h, d, t)
        else: upright(x, b0, h, d, t if abs(x) < a - .01 else .034)
    for q in C: [bar4(m, (q + s * hw, y1, d), (q + s * hw, y2, d), .026, c) for s in (-1, 1)]; flower_panel(m, q, cy, hw, (y2 - y1) / 2, d, c)
    for x in (-a, a): [upright(x, b0, h, z, t) for z in np.linspace(.02, d, 5)[:-1]]
    for z in np.linspace(.08, d - .08, 3): bar4(m, (-a, b0, z), (a, b0, z), t, c)
    R0, R1, U = np.array([0, h + .3, 0.]), np.array([0, h + .06, d + .2]), np.array([0, -.016, 0]); X = np.array([1., 0, 0])     # roof: ribs on top, one flat sheet below, held by bent rafters
    m.shade = lambda p, n: 1 - .2 * noise(p[0] * 3, p[2] * 4) - np.array([.02, .16, .22]) * max(0, noise(p[0] * 5, p[2] * 7, 4) - .55) * 2; m.tin(X * (-a - .08) + R0, X * (a + .08) + R0, R1 - R0, (0, 1, .32), '#a8b8b0', 'body', .19, .018, two=False, bits=1); m.shade = None
    m.quad('body', *[X * s * (a + .08) + r - (0, .003, 0) for s, r in ((-1, R0), (1, R0), (1, R1), (-1, R1))], '#8f9a94', (0, -1, -.3))
    m.shade = rust
    for x in np.linspace(-a, a, k + 1): p = X * x; bar4(m, p + R0 + U, p + R1 + U - (R1 - R0) * .03, .024, c); bar4(m, p + (0, h, d), p + (0, h + .115, d), .024, c)
    m.shade = None; y = b0 + .015; F = lambda P, k, o=(0, 0, 1): (m.quad('body', *P, k, o), m.quad('body', *P, k, -np.array(o, float)))
    x, z = -w * .3, .3; m.rod('body', (x, y, z), (x, y + .17, z), .075, '#9a5a40', .105, 8, False); m.quad('body', *[(x + .1 * u, y + .15, z + .1 * v) for u, v in ((-.8, -.8), (.8, -.8), (.8, .8), (-.8, .8))], '#3b2c22', (0, 1, 0))   # clay pot
    for i in range(7): t0 = i * 2.4; r, e, g = (.2, .47, .30) if i < 5 else (.09, .58, .36); A = lambda q, r, h: (x + q * math.cos(t0) * r - math.sin(t0) * .045 * (h[1]), y + h[0], z + q * math.sin(t0) * r * .8 + math.cos(t0) * .045 * h[1]); F([(x, y + .14, z), A(.55, r, (g, 1)), A(1, r, (e - .06, 0)), A(.55, r, (g, -1))], ('#4f7d3c', '#6a9450', '#3f6b35')[i % 3], (math.cos(t0) * .2, 1, math.sin(t0) * .2 + .1))
    x, W2 = w * (.2 if k > 1 else .24), .2 if k > 1 else .13; m.box('body', x - W2, y, .16, x + W2, y + .17, .4, '#d3d6cf', 'bt'); m.quad('body', (x - W2, y + .165, .16), (x + W2, y + .165, .16), (x + W2, y + .165, .4), (x - W2, y + .165, .4), '#4a382a', (0, 1, 0))         # foam box with spring onions
    for i in range(7 if k > 1 else 6): n = 7 if k > 1 else 6; u = x - W2 + .04 + (2 * W2 - .08) * i / (n - 1); v = .22 + .12 * (i * .618 % 1); q = .03 * math.sin(i * 2.1); H = .24 + .1 * (i * .38 % 1); F([(u - .012, y + .165, v), (u + .012, y + .165, v), (u + q + .008, y + .165 + H * .6, v), (u + q * 3, y + .165 + H, v + .02)], ('#5e9a45', '#86b45c')[i % 2])
    m.shade = None; return m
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
