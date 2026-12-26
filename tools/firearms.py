"""Two service guns of no particular make, for a hand in front of the eyes: styles/modern/realistic/weapons/service_pistol.glb and service_rifle.glb
  python3 tools/firearms.py          needs bpy (pip install bpy) and numpy
Metres. They point along +Z, Y up, +X is the left side; the origin is the middle of the grip, where the fist closes.
Colour is on the corners (COLOR_0): the paint, worn brighter on the edges, darker in the corners. No pictures, no marks, no maker's name."""
import json, math, pathlib, struct
import bpy
import bmesh, numpy as np      # bmesh only exists once bpy is there
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

OUT = pathlib.Path(__file__).resolve().parent.parent / 'styles/modern/realistic/weapons'
#          paint (linear), worn edge
PAINT = {'steel': ((.050, .052, .056), (.17, .17, .175)), 'frame': ((.030, .031, .033), (.075, .075, .078)), 'polymer': ((.022, .022, .022), (.045, .045, .044)),
         'rubber': ((.012, .012, .012), (.022, .022, .022)), 'bright': ((.26, .255, .24), (.42, .42, .40)), 'hole': ((.003, .003, .003), (.003, .003, .003)),
         'magazine': ((.060, .062, .062), (.15, .15, .15)), 'white': ((.75, .75, .70), (.75, .75, .70))}


class Gun:
    def __init__(self): self.solids = []

    def add(self, bm, paint, bevel=.0008, steps=2, cut=()):
        """`cut` takes the space of other solids away before the edges are rounded"""
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('part'); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('part', me); bpy.context.collection.objects.link(ob)
        for m in ('paint', 'edge'): me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        for i, c in enumerate(cut):
            bmesh.ops.recalc_face_normals(c, faces=c.faces); cm = bpy.data.meshes.new('cut'); c.to_mesh(cm); c.free(); co = bpy.data.objects.new('cut', cm); bpy.context.collection.objects.link(co); co.hide_render = True
            b = ob.modifiers.new(f'cut{i}', 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.object = co
        if bevel:
            b = ob.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = steps; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(28); b.material = 1; b.use_clamp_overlap = True; b.harden_normals = False
        self.solids.append((ob, paint)); return self

    def save(self, name):
        dg = bpy.context.evaluated_depsgraph_get(); P, N, C, E = [], [], [], []
        for ob, paint in self.solids:
            me = ob.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); co = np.array([v.co[:] for v in me.vertices]); fn = np.array([p.normal[:] for p in me.polygons]); area = np.array([p.area for p in me.polygons])
            # corners share a normal with the faces around them that turn less than 40 degrees, big faces first: flat sides stay flat beside a rounded edge
            around = [[] for _ in co]
            for p in me.polygons:
                for v in p.vertices: around[v].append(p.index)
            for t in me.loop_triangles:
                f = t.polygon_index; edge = me.polygons[f].material_index == 1
                for v in t.vertices:
                    n = sum((fn[g] * area[g] for g in around[v] if fn[g] @ fn[f] > .77), np.zeros(3)); n = n / (np.linalg.norm(n) or 1)
                    P.append(co[v]); N.append(n if n.any() else fn[f]); C.append(PAINT[paint][1 if edge else 0]); E.append(edge)
        P, N, C = np.array(P), np.array(N), np.array(C, float); tree = BVHTree.FromPolygons([Vector(p) for p in P], [(i, i + 1, i + 2) for i in range(0, len(P), 3)])
        # how much of the sky each corner sees, within 4 cm
        rng = np.random.default_rng(3); rays = rng.normal(size=(40, 3)); rays /= np.linalg.norm(rays, axis=1, keepdims=True); seen = {}
        for i, (p, n) in enumerate(zip(P, N)):
            key = tuple(np.round(np.r_[p * 1e4, n * 8]).astype(int))
            if key not in seen:
                q = Vector(p + n * .0006); d = rays * np.sign(rays @ n)[:, None]; w = np.abs(rays @ n); free = [tree.ray_cast(q, Vector(r), .04)[0] is None for r in d]; seen[key] = (w * free).sum() / w.sum()
            C[i] *= .28 + .72 * seen[key] ** 1.2
        # handled for years: a little uneven
        cell = lambda s: np.sin(P @ np.array([[311., 97, 43], [71, 283, 119], [53, 131, 337]]) * s).prod(1); C *= (1 + .10 * cell(.7) + .06 * cell(2.3))[:, None]
        table = np.c_[np.round(P, 6), np.round(N, 3), np.round(C, 4)].astype('<f4'); rows, index = np.unique(table, axis=0, return_inverse=True); index = index.ravel()
        blob, views, acc = b'', [], []
        def put(a, kind, ctype, target, box=False, normalized=False):
            nonlocal blob; blob += b'\0' * (-len(blob) % 4); raw = a.tobytes(); views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(raw), target=target)); blob += raw
            d = dict(bufferView=len(views) - 1, componentType=ctype, count=a.size if kind == 'SCALAR' else len(a), type=kind); normalized and d.update(normalized=True); box and d.update(min=a.min(0).tolist(), max=a.max(0).tolist()); acc.append(d); return len(acc) - 1
        at = dict(POSITION=put(rows[:, :3], 'VEC3', 5126, 34962, True), NORMAL=put(rows[:, 3:6], 'VEC3', 5126, 34962), COLOR_0=put(rows[:, 6:9], 'VEC3', 5126, 34962)); big = len(rows) > 65535
        ix = put(index.astype('<u4' if big else '<u2'), 'SCALAR', 5125 if big else 5123, 34963); blob += b'\0' * (-len(blob) % 4)
        j = dict(asset=dict(version='2.0', generator='meshmoor tools/firearms.py'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)], meshes=[dict(name=name, primitives=[dict(attributes=at, indices=ix, material=0)])],
                 materials=[dict(name='gunmetal', pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=.25, roughnessFactor=.45))], accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))])
        s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4); OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f'{name}.glb').write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(blob)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
        print(name, len(index) // 3, 'tris', len(blob) // 1024, 'KB', P.min(0).round(3), P.max(0).round(3))
        for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)


def side(outline, half, x=0, taper=1):
    """a plate: its outline seen from the side [(z, y)], `half` thick each way about x; the far ends narrower by `taper`"""
    bm = bmesh.new(); a, b = ([bm.verts.new((x + s * half, y, z)) for z, y in outline] for s in (-1, 1)); n = len(outline); bm.faces.new(a); bm.faces.new(b)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return bm
def front(outline, z0, z1, x=0, y=0, scale=1):
    """a bar along the barrel: its outline seen from the front [(x, y)]"""
    bm = bmesh.new(); a, b = ([bm.verts.new((x + u * k, y + v * k, z)) for u, v in outline] for z, k in ((z0, 1), (z1, scale))); n = len(outline); bm.faces.new(a); bm.faces.new(b)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return bm
def box(x0, x1, y0, y1, z0, z1): return front([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def ring(r, n=16, squash=1): return [(r * math.cos(2 * math.pi * (i + .5) / n), squash * r * math.sin(2 * math.pi * (i + .5) / n)) for i in range(n)]
def pin(x0, x1, y, z, r, n=12):
    bm = front(ring(r, n), x0, x1); bmesh.ops.transform(bm, matrix=Matrix.Translation((0, y, z)) @ Matrix.Rotation(math.pi / 2, 4, 'Y') , verts=bm.verts); return bm
def arc(cz, cy, r, a0, a1, n): return [(cz + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def octagon(w, h, c): return [(-w, -h + c), (-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c)]
def loop(outer, inner, half):
    """a flat band between two outlines of the same number of points (the trigger guard)"""
    bm = bmesh.new(); O, I = ([[bm.verts.new((s * half, y, z)) for z, y in o] for s in (-1, 1)] for o in (outer, inner))
    for i in range(len(outer) - 1):
        for q in ((O[0][i], O[0][i + 1], O[1][i + 1], O[1][i]), (I[0][i], I[1][i], I[1][i + 1], I[0][i + 1]), (O[0][i], I[0][i], I[0][i + 1], O[0][i + 1]), (O[1][i], O[1][i + 1], I[1][i + 1], I[1][i])): bm.faces.new(q)
    for i in (0, -1): bm.faces.new((O[0][i], O[1][i], I[1][i], I[0][i]))
    return bm


def pistol():
    g = Gun(); rake = lambda y: .27 * y      # the grip leans back towards its foot
    grip = [(rake(.034) - .019, .034), (rake(.022) - .024, .022), (rake(.0) - .021, .0), (rake(-.03) - .022, -.03), (rake(-.052) - .024, -.052), (rake(-.052) + .021, -.052), (rake(-.025) + .019, -.025), (rake(.0) + .020, .0), (rake(.02) + .021, .02), (rake(.034) + .024, .034)]
    g.add(side((grip), .0125), 'polymer', .0042, 4)
    for s in (-1, 1): g.add(side(([(rake(y) + d, y) for y, d in ((.016, -.013), (-.044, -.015), (-.044, .012), (.016, .011))]), .0011, x=s * .0127), 'rubber', .0006, 1)
    for s in (-1, 1):
        for i in range(9): y = .011 - i * .0062; g.add(side(([(rake(y) - .0115, y - .0011), (rake(y) + .0095, y - .0011), (rake(y) + .0095, y + .0011), (rake(y) - .0115, y + .0011)]), .0006, x=s * .0142), 'polymer', 0)
    g.add(side(([(rake(-.0515) - .026, -.0515), (rake(-.0515) + .024, -.0515), (rake(-.058) + .025, -.0585), (rake(-.058) - .026, -.0585)]), .0128), 'magazine', .0012)
    # frame and rail, tang over the hand
    g.add(side([(-.030, .034), (.134, .034), (.134, .041), (.128, .0475), (-.044, .0475), (-.046, .040), (-.038, .032)], .0118), 'frame', .0011)
    for z in (.100, .110, .120): g.add(box(-.0095, .0095, .0318, .035, z, z + .005), 'frame', .0004, 1)
    # slide: rounded top, cuts for the fingers at the back, port on the right, the barrel shows in it
    top = [(-.0132, 0), (.0132, 0), (.0132, .019), (.0095, .0262), (-.0095, .0262), (-.0132, .019)]
    cuts = [box(s * .0126, s * .02, .050, .0705, -.0405 + i * .0044, -.0405 + i * .0044 + .0021) for s in (-1, 1) for i in range(6)] + [box(-.02, -.002, .0605, .08, .036, .066), front(ring(.0062, 14), .12, .15, y=.0605)]
    g.add(front(top, -.047, .137, y=.048), 'steel', .0010, 2, cuts)
    g.add(front(ring(.0058, 14), .030, .1385, y=.0605), 'bright', .0004, 1, [front(ring(.0044, 14), .11, .16, y=.0605)]); g.add(front(ring(.0045, 14), .108, .112, y=.0605), 'hole', 0)
    g.add(box(-.0085, .0062, .0585, .0722, .037, .065), 'bright', .0006, 1)
    # sights: a notch at the back, a blade in front, white dots
    g.add(box(-.0088, .0088, .0738, .0806, -.041, -.030), 'steel', .0006, 1, [box(-.0020, .0020, .0762, .09, -.05, -.02)]); g.add(side([(.122, .0738), (.133, .0738), (.131, .0800), (.125, .0800)], .0018), 'steel', .0004, 1)
    for x in (-.0052, .0052): g.add(front(ring(.0011, 8), -.0416, -.0409, x=x, y=.0782), 'white', 0)
    g.add(front(ring(.0010, 8), .1222, .1236, y=.0778), 'white', 0)
    # guard, trigger, levers
    n = 7; outer = [(.018, .004)] + arc(.052, .017, .0155, -100, -20, n) + [(.070, .036)]; inner = [(.021, .008)] + arc(.052, .0185, .0125, -100, -20, n) + [(.0655, .036)]
    g.add(loop(outer, inner, .0048), 'polymer', .0009, 1); g.add(side([(.0335, .036), (.040, .036), (.0405, .027), (.044, .016), (.0405, .0145), (.0365, .023), (.0335, .030)], .0030), 'steel', .0010)
    g.add(side([(-.004, .037), (.030, .0375), (.030, .042), (.008, .0435), (-.004, .0425)], .0012, x=.0126), 'steel', .0005, 1); g.add(pin(-.0129, .0129, .0395, .048, .0022), 'steel', .0003, 1); g.add(pin(.0115, .0142, .0265, .0185, .0032), 'polymer', .0005, 1)
    g.add(box(-.0035, .0035, .056, .0665, -.0505, -.044), 'steel', .0012)
    g.save('service_pistol')


def rifle():
    g = Gun(); Y = .078      # the height of the barrel
    # grip, leaning back towards its foot
    g.add(side([(-.018, .040), (-.024, .020), (-.028, -.005), (-.040, -.052), (-.006, -.058), (.006, -.020), (.012, .006), (.012, .022), (.020, .040)], .0125), 'polymer', .0045, 4)
    for s in (-1, 1):
        for i in range(8): y = .006 - i * .0068; z = -.008 + .27 * y; g.add(side([(z - .012, y - .0012), (z + .010, y - .0012), (z + .010, y + .0012), (z - .012, y + .0012)], .0007, x=s * .0126), 'rubber', 0)
    # lower half with the well of the magazine, upper half, both a little rounded
    g.add(side([(-.058, .036), (.040, .036), (.046, .020), (.048, .006), (.118, .002), (.122, .036), (.132, .040), (.132, .062), (-.058, .062)], .0118), 'frame', .0016)
    g.add(front(octagon(.0148, .0185, .006), -.058, .140, y=.0795), 'frame', .0010, 2, [box(-.03, -.0100, .070, .087, .046, .100)])
    g.add(box(-.0112, .0, .0715, .0855, .047, .099), 'bright', .0006, 1); g.add(side([(.043, .066), (.103, .066), (.103, .0695), (.043, .0695)], .0022, x=-.0155), 'steel', .0006, 1)
    # the rail on top, tooth by tooth
    g.add(box(-.0082, .0082, .0965, .1010, -.056, .366), 'frame', .0006, 1)
    for i in range(42): z = -.054 + i * .0100; g.add(box(-.0105, .0105, .1006, .1040, z, z + .0052), 'frame', .0006, 1)
    # handguard: eight sides, slots, ribs below
    slots = [box(s * .0195, s * .05, Y - .005, Y + .005, .168 + i * .040, .196 + i * .040) for s in (-1, 1) for i in range(5)] + [box(-.004, .004, .0, Y - .0195, .168 + i * .040, .196 + i * .040) for i in range(5)]
    g.add(front(octagon(.0245, .0235, .0095), .138, .372, y=Y - .002), 'polymer', .0014, 2, slots); g.add(front(ring(.0175, 16), .150, .3725, y=Y), 'hole', 0)
    # barrel, gas block with the front sight, muzzle
    g.add(front(ring(.0088, 16), .36, .520, y=Y), 'steel', .0006, 1); g.add(front(ring(.0115, 16), .392, .424, y=Y), 'steel', .0010, 1)
    g.add(side([(.394, Y + .004), (.422, Y + .004), (.414, .1150), (.402, .1150)], .0048), 'steel', .0010); g.add(box(-.0010, .0010, .112, .1235, .4070, .4090), 'steel', 0)
    for s in (-1, 1): g.add(side([(.402, .110), (.414, .110), (.412, .1265), (.404, .1265)], .0011, x=s * .0062), 'steel', .0004, 1)
    prongs = [front([(math.cos(a - .28) * .005, math.sin(a - .28) * .005), (math.cos(a - .17) * .02, math.sin(a - .17) * .02), (math.cos(a + .17) * .02, math.sin(a + .17) * .02), (math.cos(a + .28) * .005, math.sin(a + .28) * .005)], .532, .556, y=Y) for a in (.0, math.pi / 3, 2 * math.pi / 3, math.pi, 4 * math.pi / 3, 5 * math.pi / 3)]
    g.add(front(ring(.0110, 18), .516, .566, y=Y), 'steel', .0008, 1, prongs + [front(ring(.0062, 12), .53, .60, y=Y)]); g.add(front(ring(.0060, 12), .529, .531, y=Y), 'hole', 0)
    # magazine, bent forward, with pressed ribs
    m0, m1 = arc(.330, .010, .282, 180, 206, 8), arc(.330, .010, .222, 206, 180, 8); g.add(side(m0 + m1, .0105), 'magazine', .0016)
    for s in (-1, 1):
        for r in (.268, .252, .236): g.add(side(arc(.330, .010, r + .0022, 183, 203, 7) + arc(.330, .010, r - .0022, 203, 183, 7), .0008, x=s * .0106), 'magazine', .0005, 1)
    a = arc(.330, .010, .2835, 205.2, 207.2, 1) + arc(.330, .010, .2200, 207.2, 205.2, 1); g.add(side(a, .0120), 'polymer', .0010, 1)
    # rear sight: a ring between two ears
    g.add(box(-.0110, .0110, .1030, .1085, -.040, -.018), 'steel', .0010); eye = front(ring(.0068, 16), -.033, -.029, y=.1170); g.add(eye, 'steel', .0004, 1, [front(ring(.0036, 16), -.05, -.01, y=.1170)])
    for s in (-1, 1): g.add(side([(-.038, .108), (-.022, .108), (-.025, .1255), (-.035, .1255)], .0012, x=s * .0096), 'steel', .0005, 1)
    # charging handle, tube, stock that slides on it
    g.add(box(-.0170, .0170, .0880, .0945, -.0665, -.0560), 'steel', .0012); g.add(front(ring(.0140, 18), -.215, -.056, y=.0780), 'frame', .0008, 1); g.add(front(ring(.0185, 18), -.067, -.058, y=.0780), 'steel', .0010, 1)
    g.add(side([(-.135, .0975), (-.300, .0975), (-.312, .0920), (-.306, -.030), (-.296, -.036), (-.280, -.020), (-.225, .042), (-.150, .052), (-.135, .060)], .0165), 'polymer', .0042, 3, [side([(-.212, .064), (-.284, .064), (-.284, .014), (-.266, .018)], .05)])
    g.add(side([(-.3055, .0905), (-.3180, .0890), (-.3125, -.0330), (-.3000, -.0325)], .0168), 'rubber', .0025, 2)
    # guard, trigger, pins, catch
    n = 7; outer = [(.012, .014)] + arc(.034, .012, .0140, -110, -25, n) + [(.0495, .022)]; inner = [(.013, .020)] + arc(.034, .0135, .0115, -110, -25, n) + [(.0460, .022)]
    g.add(loop(outer, inner, .0050), 'frame', .0008, 1); g.add(side([(.021, .040), (.028, .040), (.0285, .030), (.0325, .0165), (.029, .0150), (.0245, .026), (.021, .033)], .0032), 'steel', .0010)
    for z, y in ((.012, .049), (.030, .045), (-.046, .052), (.126, .050)): g.add(pin(-.0126, .0126, y, z, .0034), 'steel', .0004, 1)
    g.add(pin(.0110, .0150, .052, -.012, .0052), 'steel', .0006, 1); g.add(side([(-.013, .0500), (.008, .0505), (.008, .0535), (-.013, .0540)], .0012, x=.0155), 'steel', .0005, 1); g.add(side([(.058, .044), (.070, .040), (.072, .058), (.060, .060)], .0014, x=.0128), 'steel', .0006, 1)
    g.save('service_rifle')


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); pistol(); rifle()
