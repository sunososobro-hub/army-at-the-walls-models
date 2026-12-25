#!/usr/bin/env python3
"""Tea shop sign board (shop_sign_tea, near / mid / far) of taiwan/lowpoly (#332).  python3 tools/siege/teasign.py <folder with the first versions> [output folder]
The character is traced from the first version's own picture, so the handwriting stays; near and mid carry it as raised wood, far has it painted on.
Two meshes as before: face (one picture: planks above, gold and iron swatches in the strip below) and frame (one flat colour). Needs opencv, shapely, mapbox_earcut, pillow."""
import io, json, math, os, struct, sys
import cv2, numpy as np, mapbox_earcut
from PIL import Image, ImageDraw
from shapely.geometry import Polygon
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses import DIR
W, H, HB = 256, 240, 208                                     # picture; the planks fill its upper HB rows
FRAME = [.034, .0125, .0055, 1]
SW = {'gold': (4, 60), 'side': (68, 124), 'brass': (132, 188), 'dark': (196, 252)}   # swatches in the strip, x range

def read(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b[28 + n:]

def glyph(path, eps):
    """the character's outlines in sign units, from the first picture (stored upside down)"""
    j, B = read(path); v = j['bufferViews'][j['images'][0]['bufferView']]; o = v.get('byteOffset', 0)
    im = np.array(Image.open(io.BytesIO(B[o:o + v['byteLength']])).convert('RGB')).max(2).astype(np.float32); h, w = im.shape
    G = cv2.GaussianBlur(cv2.resize(im, None, fx=16, fy=16, interpolation=cv2.INTER_CUBIC), (0, 0), 7); cs, hi = cv2.findContours((G > 165).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    pt = lambda c: [(x / 16 / w - .5, y / 16 / h * .8333) for x, y in cv2.approxPolyDP(c, eps, True)[:, 0].astype(float)]; out = []
    for i, c in enumerate(cs):
        if hi[0][i][3] < 0 and cv2.contourArea(c) > 500: out.append(Polygon(pt(c), [pt(cs[k]) for k in range(len(cs)) if hi[0][k][3] == i and cv2.contourArea(cs[k]) > 400]))
    return out

def picture(G, painted):
    """planks with grain, gilt line with key corners; swatches below"""
    r = np.random.default_rng(5); y = np.arange(HB)[:, None]; x = np.arange(W)[None]; A = np.zeros((H, W, 3), np.float32)
    n = 4; ph = HB / n; k = np.minimum(y // ph, n - 1).astype(int); tone = np.array([1.0, .9, 1.08, .94])[k]
    warp = 2.2 * np.sin(x / 47 + k * 2.1) + .8 * np.sin(x / 19 + k * 1.3); g = np.sin((y + warp) * 1.15 + k * 5) * .5 + np.sin((y + warp * 1.6) * .47 + k) * .5; f = tone * (1 + .085 * g)
    e = np.abs(((y + ph / 2) % ph) - ph / 2); f = f * np.where((e < 1) & (y > 3) & (y < HB - 3), .5, 1); d = np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, HB - 1 - y)); f = f * (.72 + .28 * np.clip(d / 34, 0, 1)); f = f * (1.06 - .16 * y / HB)
    A[:HB] = np.array([104, 63, 36]) * f[..., None]
    for a, (c0, c1) in {'gold': ((250, 226, 160), (222, 172, 92)), 'side': ((150, 98, 44), (112, 70, 30)), 'brass': ((226, 178, 92), (160, 112, 48)), 'dark': ((62, 38, 24), (40, 25, 17))}.items(): x0, x1 = SW[a]; t = np.linspace(0, 1, x1 - x0 + 8)[None, :, None]; A[HB:, x0 - 4:x1 + 4] = np.array(c0) * (1 - t) + np.array(c1) * t
    im = Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)); D = ImageDraw.Draw(im); q = lambda X, Y: ((X + .5) * W, (1 - (Y - .0) / .8333) * HB); gold = (205, 158, 84)
    a, b = 26, 29; D.rectangle((a, b, W - 1 - a, HB - 1 - b), outline=gold, width=2)
    for sx in (0, 1):
        for sy in (0, 1):
            m = lambda u, v: (W - 1 - u if sx else u, HB - 1 - v if sy else v); D.rectangle(tuple(sorted((m(a, 0)[0], m(a + 20, 0)[0]))[i // 2] if i % 2 == 0 else sorted((m(0, b)[1], m(0, b + 20)[1]))[i // 2] for i in range(4)), fill=tuple(int(v) for v in A[60, 60]))
            D.line([m(a + 21, b), m(a + 21, b + 21), m(a, b + 21)], fill=gold, width=2); D.line([m(a + 14, b + 7), m(a + 14, b + 14), m(a + 7, b + 14), m(a + 7, b + 7), m(a + 14, b + 7)], fill=gold, width=2)
    if painted:
        for p in G: D.polygon([q(X + .006, Y - .01) for X, Y in p.exterior.coords], fill=(46, 27, 16))
        for p in G: D.polygon([q(*c) for c in p.exterior.coords], fill=(238, 204, 134)); [D.polygon([q(*c) for c in h.coords], fill=(84, 50, 30)) for h in p.interiors]
    im = im.resize((128, 120) if painted else (176, 165), Image.LANCZOS)
    f = io.BytesIO(); im.quantize(12 if not painted else 24, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(f, 'PNG', optimize=True); return f.getvalue()

class M:
    def __init__(self): self.V, self.I, self.at = [], [], {}
    def v(self, p, n, uv):
        n = np.array(n, float); n = n / np.linalg.norm(n); k = (*np.round(p, 5), *n.round(3), *np.round(uv, 4))
        if k not in self.at: self.at[k] = len(self.V); self.V.append((*p, *n, *uv))
        return self.at[k]
    def poly(self, P, out, uv=None, nrm=None):
        P = [np.array(p, float) for p in P]; uv = list(uv or [(0, 0)] * len(P)); nrm = list(nrm) if nrm else None; f = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1))
        if f @ np.array(out, float) < 0: P, uv, f = P[::-1], uv[::-1], -f; nrm = nrm[::-1] if nrm else None
        ix = [self.v(p, nrm[i] if nrm else f, uv[i]) for i, p in enumerate(P)]
        for i in range(1, len(ix) - 1): self.I += [ix[0], ix[i], ix[i + 1]]
    def box(self, a, b, faces='xXyYzZ', uv=None):
        for f in faces:
            k = 'xyz'.index(f.lower()); s = 1 if f.isupper() else -1; u, w = [i for i in range(3) if i != k]; P = []
            for cu, cw in ((0, 0), (1, 0), (1, 1), (0, 1)): p = [0] * 3; p[k] = (b if s > 0 else a)[k]; p[u] = (a, b)[cu][u]; p[w] = (a, b)[cw][w]; P.append(p)
            o = [0] * 3; o[k] = s; self.poly(P, o, [uv(p) for p in P] if uv else None)
    def prism(self, S, z0, z1, back=False):
        """an outline standing out of the plane, x-y drawing, with its rim"""
        n = len(S); c = np.mean(S, 0); self.poly([(*p, z1) for p in S], (0, 0, 1))
        if back: self.poly([(*p, z0) for p in S], (0, 0, -1))
        for i in range(n): a, b = S[i], S[(i + 1) % n]; m = (np.array(a) + b) / 2 - c; d = np.array(b) - a; o = np.array([d[1], -d[0]]); o = o if o @ m > 0 else -o; self.poly([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], (*o, 0))

board = lambda X, Y: ((X + .5) * (W - 1) / W + .5 / W, (1 - Y / .8333) * (HB - 1) / H + .5 / H)
def sw(name, f=.5): a, b = SW[name]; return ((a + (b - a) * f) / W, (HB + 16) / H)

def rings(m, prof, sharp):
    """mitred picture-frame moulding: (inset, depth) from the back edge over the front to the board"""
    x, y0, y1 = .505, .03, .803; R = [[(-x + i, y0 + i, z), (x - i, y0 + i, z), (x - i, y1 - i, z), (-x + i, y1 - i, z)] for i, z in prof]
    for a, b, (i0, z0), (i1, z1) in zip(R, R[1:], prof, prof[1:]):
        for k, (ox, oy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
            q = (k + 1) % 4; s = z1 - z0; o = (ox * s, oy * s, i1 - i0); m.poly([a[k], a[q], b[q], b[k]], o)

def build(first, level):
    G = glyph(first, (15, 14, 8)[level]); face, fr = M(), M(); P = [(-.5, 0), (.5, 0), (.5, .8333), (-.5, .8333)]
    face.poly([(X, Y, 0) for X, Y in P], (0, 0, 1), [board(*p) for p in P])
    if level < 2:                                            # the character, cut from thick wood and gilded
        z = (.02, .012)[level]
        for g in G:
            hol = [np.array(h.coords)[:-1] for h in g.interiors]; L = [np.array(g.exterior.coords)[:-1]] + hol; V = np.vstack(L); F = mapbox_earcut.triangulate_float64(V, np.cumsum([len(q) for q in L]).astype(np.uint32)).reshape(-1, 3)
            u = lambda p: sw('gold', np.clip((.68 - p[1]) / .5, 0, 1))
            for t in F: face.poly([(*V[k], z) for k in t], (0, 0, 1), [u(V[k]) for k in t])
            if level: continue
            for q in L:
                n = len(q); s = (1 if Polygon(q).exterior.is_ccw else -1) * (1 if q is L[0] else -1); E = [np.array([d[1], -d[0]]) * s / np.linalg.norm(d) for d in (np.roll(q, -1, 0) - q)]; N = [E[i] + E[i - 1] for i in range(n)]
                for i in range(n):
                    k = (i + 1) % n; a, b = q[i], q[k]; m = lambda i: N[i] / max(np.linalg.norm(N[i]), .3); lo = lambda i: (*(q[i] + m(i) * .006), 0); c = lambda i: sw('side', .5 - .5 * m(i)[1]); face.poly([lo(i), lo(k), (*b, z), (*a, z)], (*E[i], .3), [c(i), c(k), c(k), c(i)], [(*m(i), .3), (*m(k), .3), (*m(k), .3), (*m(i), .3)])
    # back: planks, two battens
    bk = [(-.5, .035), (.5, .035), (.5, .8), (-.5, .8)]; dim = lambda p: board(-p[0] * .6, .66 + p[1] * .04) if level == 2 else board(-p[0] * .6, .2 + p[1] * .5); zb = -.022
    face.poly([(X, Y, zb) for X, Y in bk], (0, 0, -1), [dim(p) for p in bk])
    if level == 0:
        for Y in (.2, .58): face.box((-.47, Y, zb - .024), (.47, Y + .07, zb), 'xXYz', lambda p: sw('dark', .1 + 5 * (.07 + Y - p[1])))
        for sx in (-1, 1):                                   # brass corner straps over the frame
            for Y0, sy in ((.03, 1), (.803, -1)):
                X0 = sx * .505; e = .0445; q = lambda a, b: (X0 - sx * a, Y0 + sy * b, e); U = lambda f: sw('brass', f)
                face.poly([q(.0, .0), q(.1, .0), q(.085, .04), q(.0, .04)], (0, 0, 1), [U(.2), U(.7), U(.9), U(.3)]); face.poly([q(.0, .04), q(.04, .04), q(.04, .085), q(.0, .1)], (0, 0, 1), [U(.3), U(.5), U(.9), U(.8)])
                face.poly([(X0 + sx * .0015, Y0, -.02), (X0 + sx * .0015, Y0, e), (X0 + sx * .0015, Y0 + sy * .1, e), (X0 + sx * .0015, Y0 + sy * .1, -.02)], (sx, 0, 0), [U(.6)] * 4)
    # frame
    rings(fr, ([(0, -.026), (0, .03), (.008, .042), (.034, .042), (.047, .018), (.06, 0)], [(0, -.026), (0, .04), (.036, .04), (.055, 0)], [(0, -.02), (0, .035), (.055, 0)])[level], 0)
    # cap rail with lifted ends
    y0, y1 = .797, .841; xs = ([-.52, -.45, .45, .52], [-.52, .52], [-.52, .52])[level]; up = ([.0, -.016, -.016, .0], [-.004] * 2, [0, 0])[level]; zf, zk = .062, -.042
    for i in range(len(xs) - 1):
        a, b, p, q = xs[i], xs[i + 1], up[i], up[i + 1]; T = lambda X, d, z: (X, y1 + d, z)
        if level < 2:
            mid = (zf + zk) / 2; fr.poly([T(a, p, mid), T(b, q, mid), T(b, q - .016, zf), T(a, p - .016, zf)], (0, 1, .5)); fr.poly([T(a, p, mid), T(b, q, mid), T(b, q - .016, zk), T(a, p - .016, zk)], (0, 1, -.5)); h = -.016
        else: fr.poly([T(a, p, zf), T(b, q, zf), T(b, q, zk), T(a, p, zk)], (0, 1, 0)); h = 0
        for z, s in ((zf, 1), (zk, -1)): fr.poly([(a, y0 + (p + .016) * (level == 0), z), (b, y0 + (q + .016) * (level == 0), z), T(b, q + h, z), T(a, p + h, z)], (0, 0, s))
        if level < 2: fr.poly([(a, y0 + (p + .016) * (level == 0), zf), (b, y0 + (q + .016) * (level == 0), zf), (b, y0 + (q + .016) * (level == 0), zk), (a, y0 + (p + .016) * (level == 0), zk)], (0, -1, 0))
    for s in (-1, 1): X = s * .52; Y = y0 + .016 * (level == 0); fr.poly([(X, Y, zk), (X, Y, zf), (X, y1 - .016, zf), (X, y1, (zf + zk) / 2), (X, y1 - .016, zk)], (s, 0, 0))
    # feet: cloud-ended blocks front to back, with a slanting strut behind
    for s in (-1, 1):
        x0, x1 = s * .37 - .035, s * .37 + .035
        S = [[(-.15, 0), (.11, 0), (.11, .022), (.088, .04), (.064, .036), (.05, .066), (-.05, .066), (-.12, .044), (-.15, .022)], [(-.15, 0), (.11, 0), (.11, .025), (.05, .066), (-.05, .066), (-.15, .022)], [(-.15, 0), (.11, 0), (.05, .066), (-.05, .066)]][level]
        c = np.mean(S, 0)
        for X, o in ((x0, -1), (x1, 1)): fr.poly([(X, y, z) for z, y in S], (o, 0, 0))
        for (za, ya), (zb_, yb) in zip(S, S[1:] + S[:1]):
            if ya == yb == 0: continue
            n = np.array([-(zb_ - za), yb - ya]); n = n if n @ (np.array([(ya + yb) / 2, (za + zb_) / 2]) - c[::-1]) > 0 else -n; fr.poly([(x0, ya, za), (x1, ya, za), (x1, yb, zb_), (x0, yb, zb_)], (0, *n))
        if level == 0:
            w = .016; a, b = (.035, -.125), (.6, -.044)
            for X, o in ((s * .37 - w, -1), (s * .37 + w, 1)): fr.poly([(X, a[0], a[1]), (X, a[0], a[1] + .035), (X, b[0], b[1] + .02), (X, b[0], b[1])], (o, 0, 0))
            fr.poly([(s * .37 - w, a[0], a[1]), (s * .37 + w, a[0], a[1]), (s * .37 + w, b[0], b[1]), (s * .37 - w, b[0], b[1])], (0, .2, -1))
    return face, fr, picture(glyph(first, 6), level == 2)

def save(first, dst, face, fr, png):
    j, _ = read(first); out, views, acc = b'', [], []
    def put(d, tgt=None):
        nonlocal out; views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(d), **({'target': tgt} if tgt else {})}); out += d + b'\0' * (-len(d) % 4); return len(views) - 1
    def acc_(A, ty, ct, tgt, **k): acc.append({'bufferView': put(A.tobytes(), tgt), 'componentType': ct, 'count': len(A), 'type': ty, **k}); return len(acc) - 1
    B = []
    for me, m in zip(j['meshes'], (face, fr)):
        p = me['primitives'][0]; V = np.array(m.V, np.float32); X = V[:, :3]; B += [X.min(0), X.max(0)]; at = p['attributes']
        at['POSITION'] = acc_(X, 'VEC3', 5126, 34962, min=X.min(0).tolist(), max=X.max(0).tolist()); at['NORMAL'] = acc_(V[:, 3:6], 'VEC3', 5126, 34962)
        if 'TEXCOORD_0' in at: at['TEXCOORD_0'] = acc_(V[:, 6:], 'VEC2', 5126, 34962)
        p['indices'] = acc_(np.array(m.I, np.uint16), 'SCALAR', 5123, 34963)
    j['images'][0]['bufferView'] = put(png); j['materials'][1]['pbrMetallicRoughness'].update(baseColorFactor=FRAME, roughnessFactor=.6)
    j['accessors'], j['bufferViews'], j['buffers'] = acc, views, [{'byteLength': len(out)}]; s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    open(dst, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(out)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(out), b'BIN\0') + out)
    print(os.path.basename(dst), 'face', len(face.I) // 3, 'frame', len(fr.I) // 3, 'triangles', os.path.getsize(dst), 'bytes, picture', len(png), np.min(B, 0).round(3), np.max(B, 0).round(3))

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else DIR
    for i, n in enumerate(('', '_mid', '_far')): f = os.path.join(src, f'shop_sign_tea{n}.glb'); save(f, os.path.join(out, os.path.basename(f)), *build(f, i))
