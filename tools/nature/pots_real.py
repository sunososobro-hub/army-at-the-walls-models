"""Three street pots as they stand before Taiwanese houses: clay, brown plastic, and a polystyrene box grown full. Each with _mid.
  python3 tools/nature/pots_real.py
One mesh, one material (`Pots`) and one shared picture, tex/pots_c.webp: leaves cut from the hill wood's picture (run tools/forest/atlas.py first
if it changed) and drawn-here strips of clay, plastic, foam and soil. Same vertex fields as the hill wood: COLOR_0 = how much light gets in."""
import json, math, os, struct
import cv2, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); NATURE = os.path.join(HERE, '../../styles/modern/realistic/nature'); OUT = os.path.join(NATURE, 'pots')
S = 1024; UP = np.array([0, 1., 0]); V = lambda *a: np.array(a, float); nz = lambda v: v / max(np.linalg.norm(v), 1e-9)
# the leaves: cells of the forest picture (column, row of 512), put at half size in the top half
LEAVES = {'broad': (1, 0), 'fern': (3, 2), 'weed': (2, 2), 'shrub': (2, 3)}
# strips in the bottom half: (top, bottom) in pixels, RGB
SKIN = {'clay': (512, 640, (168, 92, 62)), 'plastic': (640, 768, (112, 58, 44)), 'foam': (768, 896, (214, 214, 206)), 'soil': (896, 1024, (66, 48, 34))}

def picture():
    src = cv2.imread(os.path.join(NATURE, 'forest/tex/forest_c.webp'), cv2.IMREAD_UNCHANGED); im = np.zeros((S, S, 4), np.uint8); im[..., :3] = (48, 88, 72)
    for i, (c, r) in enumerate(LEAVES.values()): im[0:256, i * 256:(i + 1) * 256] = cv2.resize(src[r * 512:(r + 1) * 512, c * 512:(c + 1) * 512], (256, 256), interpolation=cv2.INTER_AREA)
    rng = np.random.default_rng(3)
    for name, (a, b, col) in SKIN.items():
        h = b - a; low = cv2.resize(rng.normal(0, 1, (8, 64)).astype(np.float32), (S, h), interpolation=cv2.INTER_CUBIC); fine = cv2.resize(rng.normal(0, 1, (h // 3, S // 3)).astype(np.float32), (S, h))
        k = 1 + low * {'clay': .09, 'plastic': .05, 'foam': .03, 'soil': .14}[name] + fine * {'clay': .06, 'plastic': .02, 'foam': .05, 'soil': .28}[name]
        k *= (1 - .28 * np.linspace(0, 1, h) ** 3)[:, None]                     # grime towards the foot
        im[a:b, :, :3] = np.clip(np.array(col[::-1], float) * k[..., None], 0, 255); im[a:b, :, 3] = 255
    os.makedirs(OUT + '/tex', exist_ok=True); cv2.imwrite(OUT + '/tex/pots_c.webp', im, [cv2.IMWRITE_WEBP_QUALITY, 90, ])

class Mesh:
    def __init__(s): s.P, s.N, s.U, s.W, s.C, s.I = [], [], [], [], [], []
    def add(s, P, N, U, W, C, I): k = len(s.P); s.P += list(P); s.N += list(N); s.U += list(U); s.W += list(W); s.C += list(C); s.I += [[a + k for a in t] for t in I]
def skin(name, u, v): a, b, _ = SKIN[name]; return (.01 + .98 * u, (b - 4 - (b - a - 8) * v) / S)
def ring(m, rings, sides, name, square=False):
    """a lathe: rings = [(radius x, radius z, height, light, v)] from the foot outwards and up"""
    X, N, U, C, I = [], [], [], [], []; q = sides + 1
    for j, (rx, rz, y, light, v) in enumerate(rings):
        a0, b0 = rings[max(0, j - 1)], rings[min(len(rings) - 1, j + 1)]; dr, dy = b0[0] - a0[0], b0[2] - a0[2]
        for k in range(q):
            a = 2 * math.pi * (k + (.5 if square else 0)) / sides; c, s = math.cos(a), math.sin(a)
            if square: f = math.sqrt(2); X.append(V(c * rx * f, y, s * rz * f))
            else: X.append(V(c * rx, y, s * rz))
            N.append(nz(V(c * dy, -dr, s * dy))); U.append(skin(name, k / sides, v)); C.append(light)
    for j in range(len(rings) - 1):
        for k in range(sides): a = j * q + k; I += [(a, a + q, a + 1), (a + 1, a + q, a + q + 1)]
    if square:                                                                   # flat faces
        for t in I: P = [X[i] for i in t]; n = nz(np.cross(P[1] - P[0], P[2] - P[0])); m.add(P, [n] * 3, [U[i] for i in t], [(0, 0)] * 3, [C[i] for i in t], [(0, 1, 2)])
    else: m.add(X, N, U, [(0, 0)] * len(X), C, I)
def card(m, p, d, side, w, h, leaf, centre, light, phase, fold, near):
    side = nz(side - d * (side @ d)); up = np.cross(side, d); i = list(LEAVES).index(leaf); us = (0, .5, 1) if near else (0, 1); X, N, U, W = [], [], [], []
    for v in (0, 1):
        for u in us: o = p + d * h * v + side * w * (u - .5) - up * w * fold * abs(u - .5) * 2 * near; X.append(o); N.append(nz(nz(o - centre) + UP * .5)); U.append(((i + .02 + .96 * u) * 256 / S, (256 - 5 - 246 * v) / S)); W.append((.2 + .8 * v, phase))
    m.add(X, N, U, W, [light] * len(X), [(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4)] if near else [(0, 1, 3), (0, 3, 2)])

def plant(m, near, seed, leaf, y, r, n, size, lift):
    """a clump standing on the soil: sprays all leaving from near the middle"""
    for z in range(n):
        g = np.random.default_rng((seed, z)); a = z * 2.39996 + g.uniform(-.4, .4); q = math.sqrt((z + .5) / n); o = V(math.cos(a), 0, math.sin(a)); p = o * r * q + UP * (y - .02)
        d = nz(o * (.15 + .9 * q) + UP * g.uniform(*lift)); h = size * g.uniform(.75, 1.15); ph, tint, keep = g.random(), g.uniform(.85, 1.12), g.random(); side = g.normal(0, 1, 3) * V(1, .2, 1)
        if not near and keep > .55: continue
        g2 = 1 if near else 1.3; card(m, p, d, side, h * g2 * .9, h * g2, leaf, V(0, y, 0), min(1, (.62 + .4 * q) * tint), ph, .2, near)

def clay(m, near):
    n = 12 if near else 7
    ring(m, [(.02, .02, .0, .5, .1), (.15, .15, .0, .55, .1), (.235, .235, .30, .95, .8), (.265, .265, .30, 1, .85), (.265, .265, .36, 1, 1), (.232, .232, .36, .7, .95), (.225, .225, .31, .45, .8)], n, 'clay')
    ring(m, [(.228, .228, .32, .5, .5), (.01, .01, .345, .8, .5)], n, 'soil'); plant(m, near, 11, 'broad', .34, .14, 17, .40, (.7, 1.5))
def plastic(m, near):
    n = 10 if near else 6
    ring(m, [(.02, .02, .0, .5, .1), (.14, .14, .0, .55, .1), (.19, .19, .25, .95, .75), (.215, .215, .25, 1, .85), (.215, .215, .285, 1, 1), (.185, .185, .27, .5, .9)], n, 'plastic')
    ring(m, [(.187, .187, .265, .5, .5), (.01, .01, .285, .8, .5)], n, 'soil'); plant(m, near, 23, 'fern', .28, .08, 16, .46, (.15, 1.2))
def foam(m, near):
    a, b = .33, .18
    ring(m, [(.01, .01, .0, .5, .1), (a - .02, b - .02, .0, .6, .1), (a, b, .21, .95, .8), (a, b, .25, 1, 1), (a - .035, b - .035, .25, .8, .95), (a - .04, b - .04, .2, .5, .8)], 4, 'foam', True)
    ring(m, [(a - .04, b - .04, .215, .55, .5), (.01, .01, .225, .85, .5)], 4, 'soil', True)
    for i, (x, leaf) in enumerate(((-.19, 'weed'), (0, 'shrub'), (.19, 'weed'))):
        t = Mesh(); plant(t, near, 40 + i, leaf, .22, .09, 8, .27, (.8, 1.8)); m.add([p + V(x, 0, 0) for p in t.P], t.N, t.U, t.W, t.C, t.I)

def save(m, name):
    b = b''; vw, ac = [], []
    def put(a, ct, ty, tg, mm=False, norm=False):
        nonlocal b; d = a.tobytes(); vw.append(dict(buffer=0, byteOffset=len(b), byteLength=len(d), target=tg)); b += d + b'\0' * (-len(d) % 4); x = dict(bufferView=len(vw) - 1, componentType=ct, count=len(a), type=ty)
        if mm: x['min'] = a.min(0).tolist(); x['max'] = a.max(0).tolist()
        if norm: x['normalized'] = True
        ac.append(x); return len(ac) - 1
    P, N = np.array(m.P, '<f4'), np.array(m.N, float); I = np.array(m.I); C = np.clip(np.repeat(np.array(m.C, float)[:, None], 3, 1), 0, 1); C = np.c_[C, np.ones(len(P))]
    turn = (np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]) * N[I].sum(1)).sum(1) < 0; I[turn] = I[turn][:, ::-1]
    at = dict(POSITION=put(P, 5126, 'VEC3', 34962, True), NORMAL=put(N.astype('<f4'), 5126, 'VEC3', 34962), TEXCOORD_0=put(np.array(m.U, '<f4'), 5126, 'VEC2', 34962), TEXCOORD_1=put(np.array(m.W, '<f4'), 5126, 'VEC2', 34962), COLOR_0=put(np.round(C * 255).astype('u1'), 5121, 'VEC4', 34962, norm=True))
    j = dict(asset=dict(version='2.0', generator='meshmoor pots'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)], meshes=[dict(name=name, primitives=[dict(attributes=at, indices=put(I.ravel().astype('<u2'), 5123, 'SCALAR', 34963), material=0)])],
             materials=[dict(name='Pots', doubleSided=True, alphaMode='MASK', alphaCutoff=.4, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.8, baseColorTexture=dict(index=0)))], accessors=ac, bufferViews=vw, buffers=[dict(byteLength=len(b))],
             images=[dict(uri='tex/pots_c.webp')], textures=[dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=0)))], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], extensionsUsed=['EXT_texture_webp'], extensionsRequired=['EXT_texture_webp'])
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(f'{OUT}/{name}.glb', 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(b)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(b), 0x004E4942) + b)
    return len(I), np.ptp(P, 0)

KINDS = {'pot_clay': ('陶盆闊葉', clay), 'pot_plastic': ('塑膠盆蕨', plastic), 'foam_box': ('保麗龍箱盆栽', foam)}
def main():
    picture(); f = os.path.join(NATURE, '../index.json'); J = json.load(open(f, encoding='utf8'))
    for name, (zh, make) in KINDS.items():
        a, b = Mesh(), Mesh(); make(a, True); make(b, False); tris, size = save(a, name); mid = save(b, name + '_mid')[0]
        J['categories']['nature']['items'][name] = dict(zh=zh, file=f'nature/pots/{name}.glb', mid=f'nature/pots/{name}_mid.glb', tris=tris, tris_mid=mid, size=[round(float(v), 2) for v in size], parts=[])
        print(name, tris, mid, size.round(2))
    open(f, 'w', encoding='utf8').write(json.dumps(J, ensure_ascii=False, indent=1))
if __name__ == '__main__': main()
