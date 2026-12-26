#!/usr/bin/env python3
"""Taiwanese hill billhook (柴刀): styles/taiwan/realistic/weapons/billhook.glb, one painted picture inside.
Stands along +Y like the cleaver, held end at y = 0, edge and hook towards +Z, metres. Needs numpy, Pillow."""
import io, json, math, pathlib, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parent.parent / 'styles/taiwan/realistic/weapons/billhook.glb'
rng = np.random.default_rng(7)
FOOT, TOP = .180, .488
# the blade, seen from -X: (z towards the edge, y). From the tang up the spine, over the nose, down the edge
BLADE = [  # (z, y, ground: how wide the bright bevel is there)
    (-.0150, .182, 0), (-.0185, .200, 0), (-.0215, .260, 0), (-.0235, .340, 0), (-.0235, .420, 0), (-.0225, .450, 0),
    (-.0190, .467, 0), (-.0130, .478, 0), (-.0030, .4835, 0), (.0100, .4830, 0), (.0230, .4790, 0), (.0350, .4720, 0),
    (.0455, .4620, 0), (.0520, .4545, .002), (.0535, .4505, .003), (.0470, .4520, .005), (.0400, .4500, .008),
    (.0355, .4420, .010), (.0335, .4270, .010), (.0305, .3900, .010), (.0275, .3400, .010), (.0250, .2800, .010),
    (.0235, .2300, .009), (.0215, .2130, .006), (.0150, .1960, .001), (.0140, .182, 0)]
HALF = .0034
# picture: side A | side B | handle | iron
W = 1024
Z0, ZS = -.028, .086


def noise(h, w, cell):
    a = rng.random((h // cell + 2, w // cell + 2))
    im = Image.fromarray((a * 255).astype(np.uint8)).resize(((w // cell + 2) * cell, (h // cell + 2) * cell), Image.BICUBIC)
    return np.asarray(im, float)[:h, :w] / 255


def mix(a, color, k):
    k = np.clip(k, 0, 1)[..., None]
    return a * (1 - k) + np.array(color, float) * k


def iron(h, w):
    n = noise(h, w, 48) * .5 + noise(h, w, 12) * .3 + noise(h, w, 3) * .2
    a = np.zeros((h, w, 3)) + (78, 75, 72)
    a += (n - .5)[..., None] * 60
    rust = noise(h, w, 40) * .6 + noise(h, w, 9) * .4
    a = mix(a, (108, 72, 48), (rust - .59) * 4 * (.4 + noise(h, w, 3)))
    a = mix(a, (150, 98, 52), (rust - .71) * 6 * noise(h, w, 4))
    # hammer dents: a dark hollow with a lit lower lip
    dent = noise(h, w, 7)
    a = mix(a, (30, 28, 28), (dent - .66) * 3)
    a = mix(a, (108, 102, 96), (np.roll(dent, 2, 0) - .68) * 2.5)
    return a


def side(seed_scratches):
    h, w = 1024, 256
    a = iron(h, w)
    px = lambda z, y: ((z - Z0) / ZS * w, (TOP - y) / (TOP - FOOT) * h)
    yy, xx = np.mgrid[0:h, 0:w] + .5
    z, y = xx / w * ZS + Z0, TOP - yy / h * (TOP - FOOT)
    # distance to the ground edge
    dist, width = np.full((h, w), 9.), np.zeros((h, w))
    for (az, ay, ag), (bz, by, bg) in zip(BLADE[13:-1], BLADE[14:]):
        t = np.clip(((z - az) * (bz - az) + (y - ay) * (by - ay)) / ((bz - az) ** 2 + (by - ay) ** 2), 0, 1)
        d = np.hypot(z - az - t * (bz - az), y - ay - t * (by - ay))
        near = d < dist
        dist[near], width[near] = d[near], (ag + t * (bg - ag))[near]
    ragged = width * (.75 + .7 * noise(h, w, 24)) + (noise(h, w, 4) - .5) * .0025
    bright = np.clip((ragged - dist) / .0022 + .5, 0, 1)
    steel = np.zeros_like(a) + (168, 162, 150) + ((noise(h, w, 2) - .5) * 55 + (np.clip(.004 - dist, 0, .004) * 9000))[..., None]
    a = mix(a, (110, 104, 96), np.clip((ragged + .003 - dist) / .003, 0, 1) * .6)
    a = a * (1 - bright[..., None]) + steel * bright[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im, 'RGBA')
    for cy, n in seed_scratches:
        for _ in range(n):
            x0, y0 = px(rng.uniform(-.018, .014), cy + rng.uniform(-.012, .012))
            length = rng.uniform(40, 130)
            d.line([x0, y0, x0 + length, y0 - length * .45], fill=(205, 199, 186, int(rng.uniform(90, 200))), width=2)
    return im


def wood():
    h, w = 1024, 256
    grain = np.asarray(Image.fromarray((rng.random((6, 110)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255
    fine = np.asarray(Image.fromarray((rng.random((40, 220)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255
    a = np.zeros((h, w, 3)) + (156, 106, 58)
    a += ((grain - .5) * 70 + (noise(h, w, 64) - .5) * 40)[..., None] * (1, .75, .5)
    a = mix(a, (92, 58, 30), (fine - .6) * 3)
    a = mix(a, (70, 46, 28), (noise(h, w, 56) - .74) * 2)  # sweat and dirt
    ends = np.minimum(np.arange(h), h - 1 - np.arange(h))[:, None] / h
    a = mix(a, (62, 40, 22), np.clip(1 - ends / .07, 0, 1) * .7 * np.ones((1, w)))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def picture():
    im = Image.new('RGB', (W, W))
    im.paste(side([(.40, 5), (.45, 2)]), (0, 0))
    im.paste(side([(.425, 7), (.385, 6), (.29, 2), (.23, 1)]), (256, 0))
    im.paste(wood(), (512, 0))
    im.paste(Image.fromarray(np.clip(iron(1024, 256) * .92, 0, 255).astype(np.uint8)), (768, 0))
    return im


pos, nor, uv = [], [], []


def tri(p, t, n=None):
    a, b, c = map(np.array, p)
    k = np.cross(b - a, c - a)
    k = k / (np.linalg.norm(k) or 1)
    for i in range(3):
        pos.append(p[i]); uv.append(t[i]); nor.append(k if n is None else n[i])


def area(p):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2


def earclip(p):
    idx = list(range(len(p)))
    if area(p) < 0:
        idx.reverse()
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    out = []
    while len(idx) > 3:
        for i in range(len(idx)):
            a, b, c = idx[i - 1], idx[i], idx[(i + 1) % len(idx)]
            if cross(p[a], p[b], p[c]) > 0 and not any(
                    min(cross(p[a], p[b], p[j]), cross(p[b], p[c], p[j]), cross(p[c], p[a], p[j])) >= 0 for j in idx if j not in (a, b, c)):
                out.append((a, b, c)); idx.pop(i); break
        else:
            raise SystemExit('cannot triangulate')
    return out + [tuple(idx)]


def blade():
    outer = [np.array((z, y)) for z, y, _ in BLADE]
    n = len(outer)
    turn = 1 if area(outer) > 0 else -1
    inward = lambda a, b: turn * np.array((-(b - a)[1], (b - a)[0])) / np.linalg.norm(b - a)
    inner, rim = [], []
    for i, (z, y, g) in enumerate(BLADE):
        u, v = inward(outer[i - 1], outer[i]), inward(outer[i], outer[(i + 1) % n])
        m = (u + v) / max(1 + u @ v, .6)
        inner.append(outer[i] + m * max(g * .8, .0007))
        rim.append(0 if g else HALF * .65)
    faces = earclip(inner)

    def t(q, s):  # s: +1 the +X side, -1 the -X side; both read the picture as seen from their own side
        return (((q[0] - Z0) / ZS * 255 + .5 + (256 if s > 0 else 0)) / W, (TOP - q[1]) / (TOP - FOOT))
    at = lambda x, q: (x, q[1], q[0])
    for s in (-1, 1):
        def put(p, q):
            a = np.array(p)
            if np.cross(a[1] - a[0], a[2] - a[0])[0] * s < 0:
                p, q = [p[0], p[2], p[1]], [q[0], q[2], q[1]]
            tri(p, [t(x, s) for x in q])
        for f in faces:
            put([at(s * HALF, inner[i]) for i in f], [inner[i] for i in f])
        for i in range(n):
            j = (i + 1) % n
            put([at(s * HALF, inner[i]), at(s * rim[i], outer[i]), at(s * rim[j], outer[j])], [inner[i], outer[i], outer[j]])
            put([at(s * HALF, inner[i]), at(s * rim[j], outer[j]), at(s * HALF, inner[j])], [inner[i], outer[j], inner[j]])
    for i in range(n):  # the thickness of the back and the tang
        j = (i + 1) % n
        a, b, c, d = at(-rim[i], outer[i]), at(rim[i], outer[i]), at(rim[j], outer[j]), at(-rim[j], outer[j])
        o = -inward(outer[i], outer[j])
        for p in ([a, b, c], [a, c, d]):
            q = np.array(p)
            k = np.cross(q[1] - q[0], q[2] - q[0])
            if np.linalg.norm(k) < 1e-12:
                continue
            if k[2] * o[0] + k[1] * o[1] < 0:
                p = [p[0], p[2], p[1]]
            tri(p, [(.77 + .2 * (v[0] + HALF) / .05, (v[1] - FOOT) / .32) for v in p])


def lathe(rings, u0, uw, n=16, egg=1.0):
    """rings: (y, radius) from the bottom up; `egg` squeezes the section across the blade"""
    total = rings[-1][0] - rings[0][0]

    def point(i, k):
        y, r = rings[k]
        a = 2 * math.pi * i / n
        return (r * egg * math.sin(a), y, r * math.cos(a))

    def normal(i, k):
        a = 2 * math.pi * i / n
        lo, hi = rings[max(k - 1, 0)], rings[min(k + 1, len(rings) - 1)]
        v = np.array((math.sin(a) / egg, -(hi[1] - lo[1]) / max(hi[0] - lo[0], 1e-4), math.cos(a)))
        return v / np.linalg.norm(v)
    tex = lambda i, k: (u0 + uw * i / n, 1 - (rings[k][0] - rings[0][0]) / total)
    for i in range(n):
        for k in range(len(rings) - 1):
            for c in (((i, k), (i + 1, k), (i + 1, k + 1)), ((i, k), (i + 1, k + 1), (i, k + 1))):
                tri([point(*v) for v in c], [tex(*v) for v in c], [normal(*v) for v in c])
    for k, up in ((0, -1), (len(rings) - 1, 1)):
        y = rings[k][0]
        for i in range(n):
            p = [(0, y, 0), point(i, k), point(i + 1, k)]
            if up < 0:
                p = [p[0], p[2], p[1]]
            tri(p, [(u0 + uw * (.5 + v[0] * 8), .5 + v[2] * 2) for v in p])


blade()
# round wooden handle, a little fuller in the middle
lathe([(0, .0150), (.004, .0176), (.014, .0188), (.050, .0186), (.090, .0190), (.130, .0180), (.158, .0174)], .502, .245, egg=.94)
# the iron ring where the blade goes in
lathe([(.156, .0188), (.158, .0202), (.180, .0199), (.183, .0186)], .752, .245)

jpg = io.BytesIO()
picture().save(jpg, 'JPEG', quality=86)
blob, views, accessors, attrs = b'', [], [], {}


def view(raw, **extra):
    global blob
    views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw), **extra})
    blob += raw + b'\0' * (-len(raw) % 4)
    return len(views) - 1


for key, data, kind in (('POSITION', pos, 'VEC3'), ('NORMAL', nor, 'VEC3'), ('TEXCOORD_0', uv, 'VEC2')):
    a = np.array(data, '<f4')
    attrs[key] = len(accessors)
    accessors.append({'bufferView': view(a.tobytes(), target=34962), 'componentType': 5126, 'count': len(a), 'type': kind,
                      'min': a.min(0).tolist(), 'max': a.max(0).tolist()})
image = view(jpg.getvalue())
doc = json.dumps({'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'billhook', 'mesh': 0}],
                  'meshes': [{'name': 'billhook', 'primitives': [{'attributes': attrs, 'material': 0}]}],
                  'materials': [{'name': 'billhook', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': .25, 'roughnessFactor': .55}}],
                  'textures': [{'source': 0}], 'images': [{'bufferView': image, 'mimeType': 'image/jpeg'}],
                  'accessors': accessors, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}, separators=(',', ':')).encode()
doc += b' ' * (-len(doc) % 4)
OUT.write_bytes(struct.pack('<3I', 0x46546C67, 2, 28 + len(doc) + len(blob)) + struct.pack('<2I', len(doc), 0x4E4F534A) + doc +
                struct.pack('<2I', len(blob), 0x004E4942) + blob)
print(OUT.name, len(pos) // 3, 'triangles', OUT.stat().st_size, 'bytes')
