"""The living first person hand closed around something, made from hands_human.glb by bending its fingers (same skin, same pictures):
  hands_human_grip      a fist around a handle: cleaver, bat, stick
  hands_human_trigger   the same with the first finger on a trigger
  hands_human_support   half closed, under something 5 cm thick (x through (0, -.047, -.090)): the front of a rifle
  python3 tools/cruise/hand_grips.py          needs numpy
Right hand, fingers to -z, back up, wrist at the origin, as in hands_human. The handle runs along x through (0, -.038, -.088), about 16 mm thick each way, the thumb is at its -x end."""
import json, os, struct, numpy as np
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/modern/realistic/characters/')
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
plan = lambda px, py: ((px / 4 - 100) / 1000, (py / 4 - 230) / 1000)      # as in hands.py
#        knuckle, middle joint, last joint, tip: seen from above, pixels of hands.py
FINGERS = {'index': [(300, 520), (262, 325), (246, 222), (240, 130)], 'middle': [(399, 505), (420, 300), (434, 172), (440, 78)],
           'ring': [(486, 525), (532, 350), (580, 230), (593, 138)], 'pinky': [(560, 565), (616, 430), (654, 362), (677, 296)]}
THUMB = [(236, 800), (160, 640), (104, 555), (62, 455)]
WRIST = (400, 920)
# bends at the knuckle, the middle and the last joint, degrees; then how far the finger turns sideways towards the thumb
POSES = {
    'grip': dict(index=(50, 82, 50, 4), middle=(54, 84, 50, 0), ring=(58, 84, 50, -6), pinky=(64, 80, 48, -12), thumb=((34, 30, 0), (0, 6, 0), (0, 24, 0))),
    'trigger': dict(index=(-18, 12, 5, -3), middle=(54, 84, 50, 0), ring=(58, 84, 50, -6), pinky=(64, 80, 48, -12), thumb=((40, 4, 0), (-26, 0, 0), (-14, 0, 0))),
    'support': dict(index=(30, 52, 34, 3), middle=(34, 54, 34, 0), ring=(38, 54, 34, -4), pinky=(44, 52, 32, -9), thumb=((44, -6, 0), (-10, 0, 0), (-6, 0, 0))),
}


def read(path):
    b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); body = bytearray(b[28 + n:])
    def acc(i, t):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; k = dict(SCALAR=1, VEC2=2, VEC3=3)[a['type']]
        return np.frombuffer(body, t, a['count'] * k, v.get('byteOffset', 0)).reshape(-1, k)
    p = j['meshes'][0]['primitives'][0]
    return j, body, acc(p['attributes']['POSITION'], '<f4').astype(float), acc(p['attributes']['NORMAL'], '<f4').astype(float), p['attributes']


def quat(axis, degrees):
    a = np.radians(degrees) / 2; return np.array([np.cos(a), *(np.sin(a) * unit(np.asarray(axis, float)))])
def mul(a, b):
    w, x, y, z = np.moveaxis(np.asarray(a), -1, 0); W, X, Y, Z = np.moveaxis(np.asarray(b), -1, 0)
    return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], -1)
conj = lambda q: q * [1, -1, -1, -1]
def turn(q, v):
    v = np.asarray(v, float); return mul(mul(q, np.concatenate([np.zeros(v.shape[:-1] + (1,)), v], -1)), conj(q))[..., 1:]
def dual(q, t): return .5 * mul(np.array([0, *t]), q)


def depth(V, x, z):
    near = V[np.hypot(V[:, 0] - x, V[:, 2] - z) < .008]; return (near[:, 1].min() + near[:, 1].max()) / 2
def joint(V, px):
    x, z = plan(*px); return np.array([x, depth(V, x, z), z])


def bend(V, N, pose):
    """every bone with the turn and the shift it makes; the skin between two bones follows both (dual quaternions, so that a bent joint keeps its volume)"""
    bones, wrist = [], joint(V, WRIST); still = (np.array([1., 0, 0, 0]), np.zeros(3))
    for name, pts in FINGERS.items():
        J = [joint(V, p) for p in pts]; bones.append((wrist, J[0], *still)); q, at = still[0], J[0]; *curl, side = pose[name]
        for i in range(3):
            along = unit(J[i + 1] - J[i]); hinge = unit(np.cross(along, [0, 1, 0]))
            q = mul(q, mul(quat([0, 1, 0], side if i == 0 else 0), quat(hinge, -curl[i])))
            bones.append((J[i], J[i + 1], q, at - turn(q, J[i]))); at = at + turn(q, J[i + 1] - J[i])
    J = [joint(V, p) for p in THUMB]; q, at = still[0], J[0]
    for i in range(3):
        along = unit(J[i + 1] - J[i]); out = unit(np.cross(along, [0, 1, 0])); up = np.cross(out, along); down, over, roll = pose['thumb'][i]
        q = mul(q, mul(quat(out, -down), mul(quat(up, -over), quat(along, roll))))
        bones.append((J[i], J[i + 1], q, at - turn(q, J[i]))); at = at + turn(q, J[i + 1] - J[i])
    D = []
    for a, b, *_ in bones:
        t = np.clip((V - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); D.append(np.linalg.norm(V - a - t[:, None] * (b - a), axis=1))
    D = np.stack(D, 1); W = np.exp(-(D - D.min(1, keepdims=True)) / .0022); W[V[:, 2] > -.012] = np.eye(len(bones))[0]; W /= W.sum(1, keepdims=True)
    k = np.clip((V[:, 2] + .035) / .023, 0, 1)[:, None]; W = W * (1 - k) + np.eye(len(bones))[0] * k      # the wrist stays
    Q = np.stack([b[2] for b in bones]); Q *= np.sign(Q[:, :1] + 1e-9); T = np.stack([dual(q, b[3]) for q, b in zip(Q, bones)])
    r, d = W @ Q, W @ T; l = np.linalg.norm(r, axis=1, keepdims=True); r, d = r / l, d / l
    return turn(r, V) + 2 * mul(d, conj(r))[:, 1:], unit(turn(r, N))


if __name__ == '__main__':
    for name, pose in POSES.items():
        j, body, V, N, at = read(OUT + 'hands_human.glb'); P, M = bend(V, N, pose)
        for key, a in (('POSITION', P), ('NORMAL', M)):
            o = j['bufferViews'][j['accessors'][at[key]]['bufferView']].get('byteOffset', 0); raw = a.astype('<f4').tobytes(); body[o:o + len(raw)] = raw
        p = P.astype('<f4'); j['accessors'][at['POSITION']].update(min=p.min(0).tolist(), max=p.max(0).tolist()); j['asset']['generator'] = 'meshmoor tools/cruise/hand_grips.py'
        s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
        open(f'{OUT}hands_human_{name}.glb', 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(body)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(body), b'BIN\0') + body)
        print(name, P.min(0).round(3), P.max(0).round(3))
