"""Arrows: `arrow_near` (volleys and the thousands left stuck in walls and ground) and `arrow` (single shots, always far away).
Fixed by the game: point at +z, origin at half length, outer boxes .05 x .05 x 1.3 and .03 x .03 x .95; the game stretches nothing but shrinks stuck ones to .6.
A stuck arrow is buried to its middle, so the tail (feathers, nock, thread) is what the player sees up close: detail and texels go there.
Shape: Han arrows from the Juyan forts had a three-edged head, a bamboo shaft lacquered and bound with thread at both ends, and three feathers
(from memory, not checked: 推測). Sizes are about 1.6 x life because the game's are; the shaft is a little stout so that a volley still reads from afar.
The game paints both in ONE flat colour today; the picture inside arrow_near.glb shows once the game uses it.
<<<<<<< HEAD
  python3 tools/siege/arrows.py      rebuilds both glb files in games/army-at-the-walls/mods"""
import json, math, os, struct, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbkit import Mesh
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../games/army-at-the-walls/mods')
=======
  python3 tools/siege/arrows.py      rebuilds both glb files in styles/three-kingdoms/lowpoly/weapons"""
import json, math, os, struct, sys
import where
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbkit import Mesh
OUT = None
>>>>>>> origin/main
W, H = 512, 256                                             # picture: shaft strip (rows 0-96), feather (104-184), iron head (192-256)
FIN = [math.radians(a) for a in (15, 135, 255)]             # this turn makes three feathers fill a square box
span = lambda s: s / (math.cos(FIN[0]) - math.cos(FIN[1]))  # feather radius that gives a box s wide
pt = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)

def picture():
    R = np.random.default_rng(7); im = np.zeros((H, W, 3), np.float32); noise = lambda h, w, sx, sy: (lambda n: (n - n.mean()) / n.std())(cv2.GaussianBlur(R.standard_normal((h, w)).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=sy, borderType=cv2.BORDER_REFLECT))
    rgb = lambda *c: np.array(c, np.float32)
    # shaft: bamboo with grain along it, dirt, two joints; lacquer and thread at both ends. x = tail to neck
    h = 100; x = np.linspace(0, 1, W)[None, :, None]; g = noise(h, W, 40, .8)[..., None]; d = noise(h, W, 14, 9)[..., None]
    s = rgb(142, 104, 60) * (1 + .13 * g) * (1 + .10 * d)
    for c in (.47, .74): s *= 1 - .45 * np.exp(-((x - c) / .004) ** 2); s *= 1 + .16 * np.exp(-((x - c - .012) / .006) ** 2)
    lac = rgb(92, 30, 20) * (1 + .10 * g) * (1 + .12 * d); wear = np.clip((noise(h, W, 5, 2)[..., None] - 1.1) * 2, 0, 1)
    for a, b in ((0, .27), (.86, 1)): m = np.clip(np.minimum(x - a + .003, b - x) / .003, 0, 1); s = s * (1 - m) + (lac * (1 - wear * .7) + s * wear * .7) * m
    px = np.arange(W); th = (.62 + .38 * np.abs(np.sin(px * math.pi / 4)))[None, :, None]
    for a, b, c in ((.030, .062, (58, 42, 30)), (.226, .262, (58, 42, 30)), (.925, 1, (66, 50, 34))): m = ((x >= a) & (x <= b)).astype(np.float32); s = s * (1 - m) + rgb(*c) * 1.25 * th * (1 + .08 * d) * m
    s[:, :6] *= .35; im[:h] = s                             # the nock's shadow
    # feather: quill at the bottom row, barbs swept back to the tail, grey-brown goose with darker bars, a few splits
    h = 88; yy, xx = np.mgrid[0:h, 0:W].astype(np.float32); k = 1 - yy / (h - 1); q = xx + k * 46
    line = noise(1, W + 64, 1.1, .1)[0]; b = line[np.clip(q.astype(int), 0, W + 63)][..., None]; bar = .5 + .5 * np.sin(q / W * 2 * math.pi * 5.5 + .6)[..., None]
    f = rgb(184, 174, 156) * (1 - .34 * bar ** 2) * (1 + .10 * b) * (1 + .06 * noise(h, W, 20, 12)[..., None]); f *= (.80 + .26 * k)[..., None]
    split = np.zeros((h, W, 1), np.float32)
    for c, dp in ((120, .5), (262, .7), (401, .45)): split = np.maximum(split, (np.exp(-((q - c - 23) / 1.6) ** 2) * (k > 1 - dp))[..., None])
    f *= 1 - .5 * split; f[k < .07] = rgb(120, 100, 70); im[100:188] = f
    # head: dark forged iron, ground edges lighter, rust in the hollows. v 0 = edge, 1 = hollow; x = base to tip
    h = 68; v = np.linspace(0, 1, h)[:, None, None]; r = np.clip(noise(h, W, 9, 6)[..., None] * .5 + v - .35, 0, 1)
    i = rgb(84, 82, 80) * (1 + .08 * noise(h, W, 1.5, 1.5)[..., None]); i = i * (1 - r * .6) + rgb(98, 56, 32) * r * .6; i += rgb(96, 96, 94) * np.exp(-(v / .13) ** 2) * (.7 + .3 * x); im[188:] = i
    ok, b = cv2.imencode('.jpg', np.clip(im, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 86]); return b.tobytes()

def tube(m, rings, n, uv, turn=0):
    """rings [(radius or list of n radii, z)] tail to point; uv(k / n, ring)"""
    P = [[pt(r[k % n] if isinstance(r, (list, tuple)) else r, turn + 2 * math.pi * k / n, z) for k in range(n + 1)] for r, z in rings]
    m.grid(P, [[uv(k, i) for k in range(n + 1)] for i in range(len(rings))], 50, True); return P

def near():
    m = Mesh(); L = .65; r = .0138; R = span(.05); n = 6; turn = FIN[0]; neck = .52
    sh = [(r * .8, -L), (r * 1.12, -L + .012), (r, -L + .09), (r, neck - .10), (r * 1.12, neck)]
    P = tube(m, sh, n, lambda k, i: ((sh[i][1] + L) / (neck + L) * .994 + .003, (4 + 90 * k / n) / H), turn)
    m.poly([P[0][k] for k in range(n)][::-1], [(.004, .1)] * n, 20)
    # three-edged head: edges in line with the feathers, hollow faces between
    e, c = .0245, .0125; hd = [([r * 1.1] * n, neck - .001), ([e, c] * 3, neck + .022), ([e * .72, c * .82] * 3, neck + .078), ([.0004] * n, L)]
    tube(m, hd, n, lambda k, i: (.02 + .96 * (hd[i][1] - neck) / (L - neck), (194 + 58 * (k % 2)) / H), turn)
    # feathers: both sides, low at the front, full height near the back, cut at a slant
    z0, z1 = -L + .070, -L + .295; out = [(0, z0), (.93, z0 - .022), (1, z0 + .035), (.62, z0 + .150), (0, z1)]
    for a in FIN:
        q = [pt(r * .8 + (R - r * .8) * h, a, z) for h, z in out]; t = [(.01 + .98 * (z - z0 + .022) / (z1 - z0 + .022), (184 - 78 * h) / H) for h, z in out]; s = (-math.sin(a), math.cos(a), 0)
        for side in (1, -1): nr = tuple(side * v for v in s); m.poly(q[::-side], t[::-side], 40, nr)
    return m

def far():
    m = Mesh(); L = .475; r = .0088; R = span(.03); n = 3; turn = FIN[0] + math.pi / 3; neck = .375
    zero = lambda k, i: (k / n, i); tube(m, [(r, -L), (r, neck)], n, zero, turn); P = tube(m, [(.0158, neck), (.0002, L)], n, zero, FIN[0])
    m.poly([P[0][k] for k in range(n)][::-1], None, 20)
    for a in FIN:
        q = [pt(r * .4, a, -L + .20), pt(R, a, -L), pt(r * .4, a, -L)]; s = (-math.sin(a), math.cos(a), 0)
        for side in (1, -1): m.poly(q[::side], None, 40, tuple(side * v for v in s))
    return m

def save(m, name, jpg=None):
    V, I = m.build(); I = I.astype('<u2'); P = V[:, :3]; T = P[I.reshape(-1, 3)]; f = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); assert ((f * V[I.reshape(-1, 3), 3:6].mean(1)).sum(1) > 0).all(), 'a face is turned inside out'
    parts = [P.tobytes(), V[:, 3:6].tobytes(), V[:, 6:].tobytes(), I.tobytes()] + ([jpg] if jpg else []); views, blob = [], b''
    for i, b in enumerate(parts): views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(b), **({'target': 34963 if i == 3 else 34962} if i < 4 else {})}); blob += b + b'\0' * (-len(b) % 4)
    mat = {'name': 'Paint', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 1}}; A = lambda v, t, **k: {'bufferView': v, 'componentType': 5126, 'count': len(V), 'type': t, **k}
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege/arrows.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}], 'materials': [mat],
         'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3, 'material': 0}]}],
         'accessors': [A(0, 'VEC3', min=P.min(0).tolist(), max=P.max(0).tolist()), A(1, 'VEC3'), A(2, 'VEC2'), {'bufferView': 3, 'componentType': 5123, 'count': len(I), 'type': 'SCALAR'}], 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    if jpg: j['images'] = [{'name': name, 'mimeType': 'image/jpeg', 'bufferView': 4}]; j['samplers'] = [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}]; j['textures'] = [{'source': 0, 'sampler': 0}]; mat['pbrMetallicRoughness']['baseColorTexture'] = {'index': 0}
<<<<<<< HEAD
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); p = os.path.join(OUT, name + '.glb')
=======
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); p = where.put(name, OUT)
>>>>>>> origin/main
    with open(p, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {len(I) // 3} triangles, {len(V)} vertices, {os.path.getsize(p) / 1024:.1f} KB, size {np.ptp(P, 0).round(4)} from {P.min(0).round(4)} to {P.max(0).round(4)}')

if __name__ == '__main__':
    j = picture(); save(near(), 'arrow_near', j); save(far(), 'arrow')
    if len(sys.argv) > 1: open(sys.argv[1], 'wb').write(j)
