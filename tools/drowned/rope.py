"""The rescue rope of 路燈 as a real tow strap: flat 6 cm webbing, sewn splice, long eye with a wear sleeve.
  python3 tools/drowned/rope.py        writes styles/modern/realistic/props/rescue_rope.glb (needs numpy, scipy, pillow)
build.mjs still holds the first, round rope: after running that script, run this one again.
The game looks along +z and puts the model 0.8 to 1.25 m away, so the eye is turned EYE_TURN from that: you see both its opening and the flat of the webbing."""
import io, json, math, struct
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter

OUT = Path(__file__).resolve().parents[2] / 'styles/modern/realistic/props/rescue_rope.glb'
WIDE, THICK, EYE_TURN = .060, .0052, math.radians(38)
TOP, CROTCH, SPLICE = 5.461, .026, .191                       # rope end, top of the eye, end of the sewn part (all heights)
W, H, MM = 512, 1024, 256 / 60                                # picture size, pixels per millimetre; left half = webbing (repeats every 24 cm), right half = splice and sleeve
SEW = .70                                                     # splice uses v 0...SEW of the right half, the sleeve the rest
rng = np.random.default_rng(98)

# ---------- pictures
def noise(h, w, s, wrap=True):
    n = gaussian_filter(rng.standard_normal((h, w)), s, mode='wrap' if wrap else 'reflect'); return (n - n.mean()) / n.std()
def weave(h, w=256, warp=10.6667, pick=8):
    """webbing: warp ribs along the length, crossing in a herringbone; returns height 0...1. pick = pixels per crossing"""
    y, x = np.mgrid[0:h, 0:w]; col = np.floor(x / warp); fx = (x / warp) % 1; step = np.where(x < w / 2, col, w / warp - 1 - col)
    rib = np.sin(math.pi * fx) ** .7; bump = .5 + .5 * np.cos(2 * math.pi * (y / (h / round(h / (pick * 2))) + step * .25))
    return rib * (.45 + .55 * bump)
def stitch(Hm, C, line, colour, r=2.6, long=19, gap=6):
    """a row of thread along a line of pixel points: raised, dark, sunk where the needle went in"""
    line = np.array(line, float); seg = np.linalg.norm(np.diff(line, axis=0), axis=1); at = np.r_[0, np.cumsum(seg)]; n = max(1, round(at[-1] / (long + gap))); unit = at[-1] / n
    yy, xx = np.mgrid[0:Hm.shape[0], 0:Hm.shape[1]]; P = lambda d: np.array([np.interp(d, at, line[:, 0]), np.interp(d, at, line[:, 1])])
    for k in range(n):
        a, b = P(k * unit + gap / 2), P((k + 1) * unit - gap / 2); d = b - a; L = max(np.linalg.norm(d), 1e-6)
        t = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / L ** 2, 0, 1); q = np.hypot(xx - a[0] - t * d[0], yy - a[1] - t * d[1])
        halo = np.clip(1 - q / (r * 2.6), 0, 1); Hm -= halo * .55; C *= (1 - .38 * halo)[..., None]
        m = np.clip(r + .5 - q, 0, 1); Hm[:] = Hm * (1 - m) + m * (1.15 + .5 * np.sqrt(np.clip(1 - (q / r) ** 2, 0, 1)) * np.sin(math.pi * np.clip(t, .1, .9)))
        C[:] = C * (1 - m[..., None]) + m[..., None] * np.array(colour) * (.8 + .4 * rng.random())
def pictures():
    x = np.arange(256); Y, B, MUD, THREAD = np.array([244, 194, 40.]), np.array([52, 44, 38.]), np.array([112, 92, 62.]), (44, 36, 32)
    def dye(h, hm, lines):
        c = np.ones((h, 256, 3)) * Y
        if lines:
            for a in (21, 224): c[:, a:a + 11] = B                    # one dark warp rib along each edge
        c *= (.74 + .34 * hm)[..., None] * (1 + .035 * noise(h, 256, (9, 1.2)))[..., None]
        worn = np.clip(noise(h, 256, (26, 5)) * .5 + (hm - .5) * .9 - .25, 0, 1)[..., None]; c = c * (1 - worn * .55) + np.array([232, 208, 138.]) * worn * .55      # fluffed, bleached yarn
        dirt = np.clip(noise(h, 256, (34, 20)) * .16 + .06 + (1 - hm) * .22 + .22 * (np.abs(x - 127.5) / 127.5) ** 6, 0, .8)[..., None]
        return c * (1 - dirt) + MUD * dirt
    hs = weave(H); cs = dye(H, hs, True)
    n = round(H * SEW); hw = weave(n); cw = dye(n, hw, True); mm = lambda v: v * MM
    for k in (0, 1):                                                  # two zigzags that cross: the classic W of a tow strap
        pts = [(256 * (.17 if (i + k) % 2 else .83), mm(17) + i * (n - mm(34)) / 6) for i in range(7)]; stitch(hw, cw, pts, THREAD)
    for u in (.17, .83): stitch(hw, cw, [(256 * u, mm(15)), (256 * u, n - mm(15))], THREAD)
    for y0 in (6, 9.5, 13): 
        for y in (mm(y0), n - mm(y0)): stitch(hw, cw, [(256 * .13, y), (256 * .87, y)], THREAD, long=15, gap=4)
    m = H - n; yy, xx = np.mgrid[0:m, 0:256]                          # sleeve: coarse canvas, hem at its first centimetre
    hc = (.5 + .5 * np.sin(xx * math.pi / 5) * np.sin(yy * math.pi / 5.12)) * .75; cc = np.ones((m, 256, 3)) * [158, 122, 62]; cc *= (.55 + .75 * hc)[..., None] * (1 + .05 * noise(m, 256, 3))[..., None]
    d = np.clip(noise(m, 256, 18) * .22 + .24 + (1 - hc) * .2, 0, .75)[..., None]; cc = cc * (1 - d) + MUD * .85 * d
    for y in (mm(5), mm(9)): stitch(hc, cc, [(6, y), (250, y)], (226, 196, 120), long=15, gap=5)
    hc[:int(mm(2))] *= .6; col = np.concatenate([cs, np.concatenate([cw, cc])], 1); hh = np.concatenate([hs, np.concatenate([hw, hc])], 1)
    hh = gaussian_filter(hh, .8); gy, gx = np.gradient(hh * 3.4); gx[:, 254:258] = 0; k = np.dstack([-gx, gy, np.ones_like(hh)]); k /= np.linalg.norm(k, axis=2, keepdims=True)    # picture row 0 is v = 0, so green (up in v) looks down the picture
    enc = lambda a, q: (lambda b: (Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(b, 'JPEG', quality=q, optimize=True), b.getvalue())[1])(io.BytesIO())
    return enc(col, 50), enc((k * .5 + .5) * 255, 32)

# ---------- shape
class Part:
    def __init__(self): self.P, self.N, self.U, self.C, self.I = [], [], [], [], []
    def strap(self, C, Wd, v, u0, tint, wide=WIDE, thick=THICK, ends=(False, False), cup=None):
        """sweeps the webbing's cross-section along centre points C; Wd = direction of its width at each point"""
        C, Wd = np.array(C, float), np.array(Wd, float); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        Wd -= (Wd * T).sum(1)[:, None] * T; Wd /= np.linalg.norm(Wd, axis=1)[:, None]; Nn = np.cross(T, Wd); a, t = wide / 2, thick / 2; e = .0022
        sec = [(-a, 0, -1, 0, 0), (-a + e, t, -.35, .94, .035), (0, t * 1.12, 0, 1, .5), (a - e, t, .35, .94, .965), (a, 0, 1, 0, 1), (a - e, -t, .35, -.94, .965), (0, -t * 1.12, 0, -1, .5), (-a + e, -t, -.35, -.94, .035), (-a, 0, -1, 0, 0)]
        base = len(self.P); m = len(sec); cup = np.zeros(len(C)) if cup is None else cup
        for i in range(len(C)):
            for w, h, nw, nh, u in sec:
                bow = cup[i] * (w / a) ** 2; sl = 2 * cup[i] * w / a ** 2; n = Nn[i] * nh + Wd[i] * (nw - sl * nh)
                self.P.append(C[i] + Wd[i] * w + Nn[i] * (h + bow)); self.N.append(n / np.linalg.norm(n)); self.U.append((u0 + .004 + u * .492, v[i])); self.C.append(tint[i])
        for i in range(len(C) - 1):
            for j in range(m - 1): p = base + i * m + j; q = p + m; self.I += [p, q + 1, p + 1, p, q, q + 1]
        for on, i, s in ((ends[0], 0, -1), (ends[1], len(C) - 1, 1)):
            if not on: continue
            b = len(self.P); r = base + i * m
            for j in range(m - 1): self.P.append(self.P[r + j]); self.N.append(T[i] * s); self.U.append(self.U[r + j]); self.C.append(np.array(tint[i]) * .7)
            for j in range(1, m - 2): self.I += [b, b + j + 1, b + j] if s > 0 else [b, b + j, b + j + 1]
    def thread(self, p, d, side, long, tint):
        """a loose yarn at a cut end: a bent sliver, two quads"""
        d, side = np.array(d, float), np.array(side, float); mid = p + d * long * .55; tip = p + d * long + np.array([0, -.3, 0]) * long; b = len(self.P); n = np.cross(d, side); n /= np.linalg.norm(n)
        for q, w in ((p, .0007), (mid, .0006), (tip, .0002)):
            for s in (-1, 1): self.P.append(q + side * w * s); self.N.append(n); self.U.append((.2, .1)); self.C.append(tint)
        for k in (0, 2): self.I += [b + k, b + k + 1, b + k + 3, b + k, b + k + 3, b + k + 2]; self.I += [b + k, b + k + 3, b + k + 1, b + k, b + k + 2, b + k + 3]

def wet(y, k=0):
    """dye left at this height: soaked and muddy at the eye, cleaner higher up, with blotches"""
    y = np.asarray(y, float); g = .90 + .10 * np.clip(y / 1.6, 0, 1); b = .5 + .5 * np.sin(y * 7.3 + 1 + k) * np.sin(y * 2.9 + .4); m = np.clip(b - .55, 0, 1) * .7
    c = np.array([1, .97, .93]) * g[:, None]; return c * (1 - m[:, None]) + np.array([.52, .47, .42]) * m[:, None]

O = np.array([math.cos(EYE_TURN), 0, math.sin(EYE_TURN)]); ACROSS = np.array([-math.sin(EYE_TURN), 0, math.cos(EYE_TURN)]); UP = np.array([0, 1., 0])

def eye():
    p = np.array([(-.0028, CROTCH), (-.0075, .004), (-.034, -.062), (-.071, -.142), (-.090, -.222), (-.074, -.297), (-.022, -.3415), (.030, -.332), (.071, -.279), (.080, -.205), (.060, -.130), (.028, -.056), (.0065, .004), (.0028, CROTCH)])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; f = CubicSpline(s, p, bc_type=((1, (-.05, -1)), (1, (-.05, 1)))); t = np.linspace(0, s[-1], 57); q = f(t); d = f(t, 1); L = s[-1]
    q[:, 1] += (-.3445 - q[:, 1].min()) * np.clip((CROTCH - q[:, 1]) / .3, 0, 1)
    k = t / L; lean = .30 * np.sin(math.pi * k) * np.sin(2 * math.pi * k + .5)                                  # the two legs do not hang alike: the webbing rolls a little
    nrm = np.stack([d[:, 1], -d[:, 0]], 1); nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    C = q[:, :1] * O + q[:, 1:] * UP + ACROSS * (.010 * np.sin(math.pi * k) ** 2)[:, None]; Wd = ACROSS * np.cos(lean)[:, None] + (nrm[:, :1] * O + nrm[:, 1:] * UP) * np.sin(lean)[:, None]
    return C, Wd, t

def build():
    rope, loop = Part(), Part()
    C, Wd, t = eye(); loop.strap(C, Wd, .1 + t / .24, 0, wet(C[:, 1], 2) * .94, cup=.0012 * np.sin(np.linspace(0, math.pi, len(t))))
    lo, hi = 19, 37; m = hi - lo; sv = np.interp(np.linspace(0, 1, m), [0, .25, .5, .75, 1], [SEW + .006, .995, SEW + .055, .995, SEW + .006])
    loop.strap(C[lo:hi], Wd[lo:hi], sv, .5, np.ones((m, 3)) * .96, WIDE + .007, THICK + .0052, (True, True))
    # above the eye: two layers sewn together, then one strap up to the shore
    y = np.linspace(CROTCH, SPLICE, 12); ripple = .0011 * np.sin((y - CROTCH) / (SPLICE - CROTCH) * math.pi * 6)
    tail = [O * (-.0028 - (.007 * max(0, (h - .176) / .015) ** 2)) + UP * h + O * r for h, r in zip(y, ripple)]; v = .003 + (y - CROTCH) / (SPLICE - CROTCH) * (SEW - .006); own = [ACROSS] * len(y)
    rope.strap(tail, [-a for a in own], v, .5, wet(y) * .97, ends=(False, True))
    rope.strap([O * (.0028 + r) + UP * h for h, r in zip(y, ripple)], own, v, .5, wet(y, 1) * .97)
    h = np.r_[np.linspace(SPLICE, 2.2, 44), np.linspace(2.2, TOP, 24)[1:]]; g = h - SPLICE; ease = 1 - np.exp(-(g / .5) ** 2)
    turn = EYE_TURN + math.pi / 2 + np.interp(g, [0, .15, .9, 1.7, 3.0, 5.3], [0, .06, .95, 1.7, 3.6, 5.2]); turn = CubicSpline(h[::6], turn[::6])(h)
    turn += (EYE_TURN + math.pi / 2 - turn[0]) * np.exp(-(g / .1) ** 2)
    C = np.stack([(.052 * np.sin(h * 1.31) - .013) * ease, h, (.05 * np.cos(h * .95) - .02) * ease], 1) + O * (.0028 * np.exp(-(g / .04) ** 2))[:, None]
    rope.strap(C, np.stack([np.cos(turn), 0 * h, np.sin(turn)], 1), .37 + g / .24, 0, wet(h), ends=(False, True), cup=.0022 * np.sin(h * 3.1) * ease)
    a = tail[-1]                                                                                                                      # the cut end of the tail has frayed
    for k in range(26):
        w = (rng.random() - .5) * WIDE * .94; d = UP + O * -rng.uniform(.1, .9) + ACROSS * rng.uniform(-.5, .5); rope.thread(a + ACROSS * w + O * rng.uniform(-.002, .002), d / np.linalg.norm(d), ACROSS, rng.uniform(.006, .020), np.array([1, .92, .75]) * rng.uniform(.6, 1))
    return rope, loop

def save(parts, pics):
    blob, views, acc = b'', [], []
    def view(b, target=None):
        nonlocal blob; views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(b), **({'target': target} if target else {})}); blob += b + b'\0' * (-len(b) % 4); return len(views) - 1
    def add(a, ct, kind, **k): acc.append({'bufferView': view(a.tobytes(), k.pop('target', 34962)), 'componentType': ct, 'count': len(a), 'type': kind, **k}); return len(acc) - 1
    meshes = []
    for name, p in parts:
        P, N, U = (np.array(a, np.float32) for a in (p.P, p.N, p.U)); c = np.c_[np.clip(np.array(p.C), 0, 1) * 255, np.full(len(P), 255)].round().astype(np.uint8); n = np.c_[N * 127, np.zeros(len(N))].round().astype(np.int8)
        att = {'POSITION': add(P, 5126, 'VEC3', min=P.min(0).tolist(), max=P.max(0).tolist()), 'NORMAL': add(N, 5126, 'VEC3'), 'TEXCOORD_0': add(U, 5126, 'VEC2'), 'COLOR_0': add(c, 5121, 'VEC4', normalized=True)}
        meshes.append({'name': name, 'primitives': [{'attributes': att, 'indices': add(np.array(p.I, np.uint16), 5123, 'SCALAR', target=34963), 'material': 0, 'mode': 4}]})
        print(f'{name}: {len(p.I) // 3} triangles, box {P.min(0).round(3)} {P.max(0).round(3)}')
    im = [{'bufferView': view(b), 'mimeType': 'image/jpeg', 'name': n} for n, b in zip(('strap_c', 'strap_n'), pics)]
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/drowned/rope.py'}, 'scene': 0, 'scenes': [{'name': 'rescue_rope', 'nodes': [0, 1]}], 'nodes': [{'name': n, 'mesh': i} for i, (n, _) in enumerate(parts)], 'meshes': meshes,
         'materials': [{'name': 'Rope', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0, 'roughnessFactor': .72}, 'normalTexture': {'index': 1, 'scale': 1}, 'emissiveTexture': {'index': 0}, 'emissiveFactor': [.55, .49, .28]}],
         'images': im, 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}], 'textures': [{'source': i, 'sampler': 0} for i in (0, 1)], 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    OUT.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print('pictures', [len(b) // 1024 for b in pics], 'KB, file', OUT.stat().st_size // 1024, 'KB')

if __name__ == '__main__':
    pics = pictures(); rope, loop = build(); save([('rope', rope), ('loop', loop)], pics)
