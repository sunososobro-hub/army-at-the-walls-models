#!/usr/bin/env python3
"""Small hand weapons: cleaver, stick, pistol. Writes styles/modern/lowpoly/weapons/*.glb
Cleaver and stick stand along +Y like the bat, held end at the bottom. The pistol points along +Z, Y up."""
import json, math, pathlib, struct

OUT = pathlib.Path(__file__).resolve().parent.parent / 'styles/modern/lowpoly/weapons'
COLORS = {'steel': (.42, .44, .46, .75, .35), 'wood': (.23, .11, .045, 0, .6), 'dark': (.035, .037, .042, .6, .45), 'grip': (.02, .017, .015, 0, .7), 'pale': (.33, .2, .09, 0, .65)}


def prism(a, b):
    """A solid between two rings of the same length, both counter-clockwise seen from the b end"""
    n = len(a)
    faces = [[a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]] for i in range(n)] + [a[::-1], b]
    return [[(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)]]


def slab(side, half):
    """A side outline [(z, y)], counter-clockwise in z-y seen from -X, `half` thick each way"""
    return prism([(-half, y, z) for z, y in side], [(half, y, z) for z, y in side])


def rod(y0, y1, r0, r1, n=8):
    ring = lambda y, r: [(r * math.sin(2 * math.pi * i / n), y, r * math.cos(2 * math.pi * i / n)) for i in range(n)]
    return prism(ring(y0, r0), ring(y1, r1))


def volume(t):
    return sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in t) / 6


def write(name, parts):
    blob, views, accessors, prims, mats = b'', [], [], [], []
    for color, solids in parts:
        pos, nor = [], []
        for t in solids:
            if volume(t) < 0:  # wound inside out: turn it
                t = [(a, c, b) for a, b, c in t]
            for a, b, c in t:
                u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
                k = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
                d = math.hypot(*k) or 1
                pos += [a, b, c]
                nor += [[x / d for x in k]] * 3
        attrs = {}
        for key, data in (('POSITION', pos), ('NORMAL', nor)):
            raw = b''.join(struct.pack('<3f', *p) for p in data)
            views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw), 'target': 34962})
            attrs[key] = len(accessors)
            accessors.append({'bufferView': len(views) - 1, 'componentType': 5126, 'count': len(data), 'type': 'VEC3',
                              'min': [min(p[i] for p in data) for i in range(3)], 'max': [max(p[i] for p in data) for i in range(3)]})
            blob += raw
        r, g, b, metal, rough = COLORS[color]
        prims.append({'attributes': attrs, 'material': len(mats)})
        mats.append({'name': color, 'pbrMetallicRoughness': {'baseColorFactor': [r, g, b, 1], 'metallicFactor': metal, 'roughnessFactor': rough}})
    doc = json.dumps({'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': name, 'mesh': 0}],
                      'meshes': [{'name': name, 'primitives': prims}], 'materials': mats, 'accessors': accessors,
                      'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}, separators=(',', ':')).encode()
    doc += b' ' * (-len(doc) % 4)
    (OUT / f'{name}.glb').write_bytes(struct.pack('<3I', 0x46546C67, 2, 28 + len(doc) + len(blob)) + struct.pack('<2I', len(doc), 0x4E4F534A) + doc +
                                      struct.pack('<2I', len(blob), 0x004E4942) + blob)


# a Chinese kitchen cleaver: round wooden handle, tall square blade, edge towards +Z
write('cleaver', [('wood', rod(0, .11, .016, .015)), ('dark', rod(.11, .125, .018, .018)),
                  ('steel', slab([(-.012, .125), (.075, .125), (.085, .14), (.09, .31), (-.012, .305)], .0022))])
# a length of wooden pole, tape wound where the hand goes
write('stick', [('pale', rod(0, .95, .017, .019)), ('grip', rod(.03, .2, .0195, .0195))])
# a service pistol: slide, frame, raked grip, trigger guard, sights
write('pistol', [('dark', slab([(-.05, .098), (.13, .098), (.13, .128), (-.045, .128)], .014) +
                          slab([(-.05, .082), (.115, .082), (.115, .098), (-.05, .098)], .012) +
                          slab([(.038, .048), (.046, .048), (.052, .082), (.044, .082)], .004) +
                          slab([(.0, .048), (.046, .048), (.046, .054), (.0, .054)], .004) +
                          slab([(.016, .062), (.022, .062), (.022, .082), (.016, .082)], .0025) +
                          slab([(.115, .128), (.125, .128), (.125, .136), (.117, .136)], .002) +
                          slab([(-.042, .128), (-.03, .128), (-.03, .136), (-.042, .136)], .006)),
                 ('grip', slab([(-.052, 0), (-.005, 0), (.014, .082), (-.034, .082)], .0145)),
                 ('steel', slab([(.13, .106), (.134, .106), (.134, .12), (.13, .12)], .006))])
