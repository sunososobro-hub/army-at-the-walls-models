"""The first person view of riding a motorcycle: an own design, no maker copied, no marks.
  vehicles/moto_cockpit.glb      nodes: body (tank, fairing, screen, dash, mirrors) and handlebar (its origin on the steering axis: turn it about y)
  characters/hands_glove_ride.glb   nodes: hand_l, hand_r in leather gloves and jacket sleeves, on the grips; origins on the steering axis too
  python3 tools/cars/moto_fp.py     needs numpy
Metres, y up, nose to +z, origin on the ground, the rider's right is -x: the frame of vehicles/scooter.glb, grips at its grips."""
import json, math, os, struct, sys, numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')
sys.path.insert(0, os.path.join(ROOT, 'tools/siege')); sys.path.insert(0, os.path.join(ROOT, 'tools/cruise'))
from glbkit import Mesh
import hand_grips as hg

GRIP = np.array([.245, .945, .42]); PIVOT = np.array([0, .93, .50])
#        colour (sRGB), metal, rough, alpha
MATS = {'paint': ('4a4d52', .5, .5, 1), 'plastic': ('17181a', 0, .75, 1), 'alu': ('9a9da1', .85, .38, 1), 'rubber': ('0e0e0f', 0, .95, 1),
        'glass': ('9fb4bd', 0, .08, .28), 'mirror': ('b9c4cc', 1, .06, 1), 'screen': ('5d7566', 0, .25, 1), 'accent': ('a8461f', .2, .5, 1),
        'leather': ('141416', 0, .55, 1), 'armor': ('2b2d31', .3, .35, 1), 'jacket': ('202226', 0, .85, 1)}

class Node:
    def __init__(s, origin=(0, 0, 0)): s.o = np.array(origin, float); s.m = {}
    def __getitem__(s, k): return s.m.setdefault(k, Mesh())

def superring(cz, y, w, h, n=24, p=2.6, lo=-.35):
    """upper part of a rounded section in the plane z=cz"""
    out = []
    for i in range(n + 1):
        a = math.pi * (1 - lo) * -(i / n - .5) * 1.0
        c, s = math.sin(a), math.cos(a)
        out.append((w * math.copysign(abs(c) ** (2 / p), c), y + h * math.copysign(abs(s) ** (2 / p), s), cz))
    return out

def ellipsoid(M, c, r, n=10, m=6, R=None):
    R = np.eye(3) if R is None else R
    P = [[tuple(np.array(c) + R @ (np.array(r) * [math.cos(v) * math.sin(u), math.sin(v), math.cos(v) * math.cos(u)])) for u in np.linspace(0, 2 * math.pi, n + 1)] for v in np.linspace(-math.pi / 2, math.pi / 2, m + 1)]
    M.grid(P, None, 60)

def tube(M, pts, radii, n=10):
    for a, b, r0, r1 in zip(pts, pts[1:], radii, radii[1:]): M.rod(a, b, r0, r1, n)

def smooth(P, n=4):
    """Catmull-Rom through the points, n pieces each"""
    P = np.array(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for t in np.arange(n) / n: out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(P[-1])]
def surface(rows, n=4):
    across = [smooth(r, n) for r in rows]
    return [list(r) for r in zip(*[smooth([a[i] for a in across], n) for i in range(len(across[0]))])]

def cockpit():
    body, bar = Node(), Node(PIVOT)
    # tank, front half: humped, narrowing to the steering head
    rings = [superring(z, y, w, h) for z, y, w, h in ((-.02, .70, .135, .15), (.08, .73, .168, .155), (.18, .75, .178, .155), (.28, .77, .160, .140), (.36, .79, .128, .108), (.42, .80, .095, .080))]
    rings = [list(r) for r in zip(*[smooth([r[i] for r in rings], 3) for i in range(len(rings[0]))])]
    body['paint'].grid(rings, None, 50)
    for r in (rings[0], rings[-1]): body['plastic'].poly(r, None, 20)
    body['alu'].lathe([(.046, .900), (.046, .912), (.040, .916)], 24); 
    for m in [body['alu']]:
        m.tris[-0:]
    cap = Node()['alu']; cap.lathe([(.046, -.012), (.046, 0), (.038, .005)], 24)
    body['alu'].tris = [([(p[0], p[1] + .912, p[2] + .17) for p in t[0]], t[1], t[2], t[3]) for t in cap.tris]
    body['plastic'].lathe([(.012, .912), (.012, .920)], 10)
    body['plastic'].tris[-40:] = [([(p[0], p[1], p[2] + .17) for p in t[0]], t[1], t[2], t[3]) for t in body['plastic'].tris[-40:]]
    # fairing: two angular shells meeting at a nose ridge
    for s in (1, -1):
        rows = [[(s * x, y, z) for x, y, z in row] for row in (
            [(.135, .80, .46), (.175, .83, .60), (.140, .86, .76), (.035, .87, .90)],
            [(.200, .74, .44), (.240, .77, .62), (.175, .79, .80), (.048, .81, .95)],
            [(.205, .62, .42), (.235, .64, .62), (.150, .68, .80), (.040, .74, .93)],
            [(.120, .48, .40), (.140, .50, .56), (.085, .57, .72), (.020, .68, .86)])]
        body['paint'].grid(surface(rows), None, 40)
        edge = surface(rows)[0]
        body['accent'].grid([[(x * 1.004, y + .002, z) for x, y, z in edge], [(x * 1.004, y - .010, z) for x, y, z in edge]], None, 20)
        # inner lining under the screen
        body['plastic'].grid([rows[0], [(0, .84, .50), (0, .86, .62), (0, .875, .76), (0, .875, .90)]], None, 30)
    body['paint'].poly([(-.035, .87, .90), (.035, .87, .90), (.048, .81, .95), (-.048, .81, .95)])
    body['plastic'].poly([(-.135, .80, .46), (.135, .80, .46), (0, .84, .50)])
    body['plastic'].grid([[(x, .80, .44) for x in (-.135, 0, .135)], [(x, .80, .66) for x in (-.16, 0, .16)], [(x, .84, .84) for x in (-.06, 0, .06)]], None, 30)
    # windscreen: a bent sheet with a dark rim
    base = [(-.150, .865, .70), (-.105, .880, .79), (-.050, .885, .85), (0, .888, .87), (.050, .885, .85), (.105, .880, .79), (.150, .865, .70)]
    top = [(-.085, 1.045, .60), (-.070, 1.080, .63), (-.038, 1.100, .655), (0, 1.106, .665), (.038, 1.100, .655), (.070, 1.080, .63), (.085, 1.045, .60)]
    mid = [tuple((np.array(a) + b) / 2 + [0, .012, .018]) for a, b in zip(base, top)]
    body['glass'].grid([smooth(top, 3), smooth(mid, 3), smooth(base, 3)], None, 60)
    tube(body['plastic'], [base[0], mid[0], top[0], top[1], top[2], top[3], top[4], top[5], top[6], mid[6], base[6]], [.0045] * 11, 6)
    # dash: tilted to the rider
    t = math.radians(-32); R = [[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]]
    c = np.array([0, .955, .615])
    body['plastic'].box(c, (.175, .095, .030), R); body['screen'].box(c + np.array(R) @ [0, .002, -.0165], (.140, .066, .002), R)
    for i, h in enumerate((.010, .016, .022, .028, .034, .040)):
        body['accent' if i > 3 else 'plastic'].box(c + np.array(R) @ [-.05 + i * .012, -.024 + h / 2, -.0185], (.007, h, .001), R)
    body['plastic'].rod((0, .86, .66), c, .018, .014, 8)
    # mirrors: six sided housings on stalks from the fairing
    for s in (1, -1):
        tube(body['plastic'], [(s * .155, .855, .66), (s * .255, .975, .635), (s * .300, 1.020, .625)], [.014, .010, .009], 8)
        hexa = [(-.070, -.006), (-.045, .032), (.040, .040), (.078, .010), (.050, -.032), (-.040, -.032)]
        face = [(s * (.335 + u), 1.030 + v, .605) for u, v in hexa]; back = [(s * (.335 + u * .72), 1.030 + v * .72, .655) for u, v in hexa]
        body['paint'].grid([face + face[:1], back + back[:1]], None, 30); body['paint'].poly(back, None, 20); body['plastic'].poly(face, None, 20)
        body['mirror'].poly([(s * (.335 + u * .84), 1.030 + v * .80, .603) for u, v in hexa], None, 20)
    # fork tubes, top clamp, stem nut
    for s in (1, -1):
        body['alu'].rod((s * .100, .62, .62), (s * .100, .905, .505), .027, .027, 18)
        bar['plastic'].lathe([(.031, .892), (.031, .916), (.024, .920)], 20); 
        k = len(bar['plastic'].tris)
        ellipsoid(bar['alu'], (s * .100, .928, .50), (.020, .010, .020), 14, 4)
    bar['plastic'].tris = []
    for s in (1, -1):
        bar['plastic'].rod((s * .100, .875, .517), (s * .100, .922, .498), .032, .032, 20)
    yoke = [(-.132, .470), (-.060, .462), (-.030, .490), (.030, .490), (.060, .462), (.132, .470), (.134, .522), (.055, .540), (0, .552), (-.055, .540), (-.134, .522)]
    up = [(x, .920, z) for x, z in yoke]; dn = [(x, .902, z) for x, z in yoke]
    bar['alu'].grid([dn + dn[:1], up + up[:1]], None, 30); bar['alu'].poly(up, None, 20); bar['alu'].poly(dn, None, 20)
    bar['alu'].rod((0, .918, .51), (0, .938, .502), .022, .018, 8)
    # clip-on bars, grips, switch blocks, levers, fluid pots
    for s in (1, -1):
        g = GRIP * [s, 1, 1]; inner = np.array([s * .115, .925, .49])
        bar['alu'].rod(inner, g - [s * .055, -.002, -.006], .014, .013, 12)
        a, b = g - [s * .052, 0, -.004], g + [s * .062, 0, -.006]
        bar['rubber'].rod(a, b, .0185, .0185, 16); bar['alu'].rod(b, b + [s * .016, 0, -.001], .019, .016, 16)
        bar['rubber'].rod(a, a + [s * .006, 0, 0], .025, .025, 16)
        bar['plastic'].box(g - [s * .075, 0, -.006], (.040, .046, .044))
        bar['accent'].box(g - [s * .072, -.006, .020], (.012, .012, .006))
        tube(bar['plastic'], [g + [-s * .070, .004, .030], g + [-s * .030, .000, .072], g + [s * .030, -.004, .075], g + [s * .070, -.006, .066]], [.012, .0085, .007, .0065], 8)
        pot = np.array([s * .150, .965, .515])
        bar['alu'].rod((s * .165, .93, .47), pot, .006, .006, 6); bar['glass'].rod(pot, pot + [0, .040, 0], .022, .022, 16); bar['plastic'].rod(pot + [0, .040, 0], pot + [0, .050, 0], .025, .025, 16)
        bar['rubber'].rod((s * .165, .93, .48), (s * .06, .86, .60), .006, .006, 6)
    return {'body': body, 'handlebar': bar}

def hand(side):
    """side +1: the rider's left (+x); the right one is hands_human_grip turned round, so that the thumb is inside"""
    j, buf, V, N, at = hg.read(hg.OUT + 'hands_human_grip.glb')
    a = j['accessors'][j['meshes'][0]['primitives'][0]['indices']]; v = j['bufferViews'][a['bufferView']]
    I = np.frombuffer(buf, {5123: '<u2', 5125: '<u4'}[a['componentType']], a['count'], v.get('byteOffset', 0)).astype(int).reshape(-1, 3)
    z = V[:, 2]
    fat = np.interp(z, [-.14, .000, .015, .045, .06, .20, .34], [.0028, .0030, .0075, .0065, .009, .014, .008])   # glove, cuff, sleeve
    fold = np.where(z > .07, .0028 * np.sin(z * 150 + V[:, 0] * 90) * np.sin(z * 61 + V[:, 1] * 70), 0)
    V = V + N * (fat + fold)[:, None]
    zc = V[I, 2].mean(1); node = Node(PIVOT)
    flip = np.array([-1., 1, -1]); wrist = GRIP * [-1, 1, 1] - np.array([0, -.038, .088]) - [0, 0, 0]
    swing = lambda P: P + np.stack([np.zeros(len(P)), np.clip(P[:, 2] - .02, 0, None) * .28, np.zeros(len(P))], 1)   # the forearm rises to the elbow
    W = swing(V) * flip + wrist
    out = np.clip(V[:, 2] - .02, 0, None) * .30; W[:, 0] -= out                                                    # and goes out from the body
    if side > 0: W = W * [-1, 1, 1]
    for tri, m in zip(I, zc):
        mat = 'leather' if m < .045 else 'jacket'
        p = [tuple(W[i]) for i in (tri if side < 0 else tri[::-1])]
        node[mat].poly(p, None, 55)
    def put(p):
        q = np.array(p) * flip + wrist
        return q * [-1, 1, 1] if side > 0 else q
    # knuckle guard and finger pads, cuff strap
    for name, (x, zz) in {n: hg.plan(*pts[0]) for n, pts in hg.FINGERS.items()}.items():
        near = V[np.hypot(V[:, 0] - x, V[:, 2] - zz) < .012]; top = near[:, 1].max()
        ellipsoid(node['armor'], put((x, top - .002, zz)), (.0105, .0085, .017), 10, 5)
    ring = V[np.abs(V[:, 2] - .022) < .008]; c = ring.mean(0); rx, ry = (ring.max(0) - ring.min(0))[:2] / 2 + .002
    for zz0, zz1, k in ((.014, .032, 1.03),):
        P = [[tuple(put((c[0] + rx * k * math.cos(t), c[1] + ry * k * math.sin(t), zz))) for t in np.linspace(0, 2 * math.pi, 25)] for zz in (zz0, zz1)]
        node['armor'].grid(P, None, 60)
    return node

def save(path, nodes):
    lin = lambda h: [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/cars/moto_fp.py'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': []}
    blob = bytearray(); mats = {}
    def view(b, target):
        j['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(b), 'target': target}); blob.extend(b + b'\0' * (-len(b) % 4)); return len(j['bufferViews']) - 1
    def acc(arr, ct, typ, target, **k):
        j['accessors'].append({'bufferView': view(arr.tobytes(), target), 'componentType': ct, 'count': len(arr), 'type': typ, **k}); return len(j['accessors']) - 1
    total = 0
    for name, node in nodes.items():
        prims = []
        for mat, mesh in node.m.items():
            if not mesh.tris: continue
            if mat not in mats:
                col, metal, rough, alpha = MATS[mat]; m = {'name': mat, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': lin(col) + [alpha], 'metallicFactor': metal, 'roughnessFactor': rough}}
                if alpha < 1: m['alphaMode'] = 'BLEND'
                if mat == 'screen': m['emissiveFactor'] = [.04, .07, .05]
                mats[mat] = len(j['materials']); j['materials'].append(m)
            V, I = mesh.build(); P = (V[:, :3] - node.o).astype('<f4'); total += len(I) // 3
            prims.append({'attributes': {'POSITION': acc(P, 5126, 'VEC3', 34962, min=P.min(0).tolist(), max=P.max(0).tolist()), 'NORMAL': acc(V[:, 3:6].copy(), 5126, 'VEC3', 34962)},
                          'indices': acc(I, 5123 if I.dtype == np.uint16 else 5125, 'SCALAR', 34963), 'material': mats[mat]})
        j['scenes'][0]['nodes'].append(len(j['nodes'])); j['meshes'].append({'name': name, 'primitives': prims})
        j['nodes'].append({'name': name, 'mesh': len(j['meshes']) - 1, 'translation': node.o.tolist()})
    j['buffers'] = [{'byteLength': len(blob)}]; js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + bytes(blob))
    print(os.path.basename(path), total, 'triangles', os.path.getsize(path) // 1024, 'KB')

if __name__ == '__main__':
    S = os.path.join(ROOT, 'styles/modern/realistic/')
    save(S + 'vehicles/moto_cockpit.glb', cockpit())
    save(S + 'characters/hands_glove_ride.glb', {'hand_l': hand(1), 'hand_r': hand(-1)})
