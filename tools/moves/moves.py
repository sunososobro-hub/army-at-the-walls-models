#!/usr/bin/env python3
"""Everyday motions for the 15-bone people: python3 tools/moves/moves.py  ->  styles/modern/realistic/characters/people_moves.glb

Walk, Jog, Run, Stand, StandBack (hands behind the back), StandHips (hands on the hips), ShowArmL, ShowArmR (that
forearm held up for somebody in front to look at; bone names, so L is the arm at -x). Both arms are free; the older Walk, Idle and Run of
people_clips.glb come from a farmer who carries a tool in the right hand. Same bone names, no rest rotations, +y up, facing +z, 1.70 m tall.
The feet are made first: while one is on the ground it rolls over heel and ball and goes back at exactly the speed of the walk, then the legs
are bent to reach it. So a game that moves the body `metres` forward per round (extras of each animation) has feet that do not slide.
Every round starts with the left heel touching the ground. Only numpy is needed."""
import json, os, struct
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), '../../styles/modern/realistic/characters/people_moves.glb')
BONES = [('Root', None), ('Chest', 'Root'), ('Head', 'Chest'), ('Thigh.L', 'Root'), ('Shin.L', 'Thigh.L'), ('Foot.L', 'Shin.L'), ('UpperArm.L', 'Chest'), ('Forearm.L', 'UpperArm.L'), ('Grip.L', 'Forearm.L'),
         ('Thigh.R', 'Root'), ('Shin.R', 'Thigh.R'), ('Foot.R', 'Shin.R'), ('UpperArm.R', 'Chest'), ('Forearm.R', 'UpperArm.R'), ('Grip.R', 'Forearm.R')]
# joints of the 1.70 m body (left side; x is mirrored for the right), and heel and ball of the foot seen from the ankle
HIP, KNEE, ANKLE = np.array([-.114, .887, -.016]), np.array([-.136, .501, .017]), np.array([-.143, .068, -.007])
HEEL, BALL = np.array([0, -.068, -.055]), np.array([0, -.068, .115])
TAU = 2 * np.pi

def rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def euler(x=0, y=0, z=0): x, y, z = np.radians([x, y, z]); return ry(y) @ rx(x) @ rz(z)
def quat(m):
    t = np.trace(m)
    if t > 0: s = np.sqrt(t + 1) * 2; return np.array([(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4])
    i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3; s = np.sqrt(1 + m[i, i] - m[j, j] - m[k, k]) * 2; q = np.zeros(4)
    q[i], q[3], q[j], q[k] = s / 4, (m[k, j] - m[j, k]) / s, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s; return q

def curve(keys):
    """smooth curve through (x, y) points that does not overshoot"""
    x, y = np.array(keys, float).T; d = np.diff(y) / np.diff(x); m = np.r_[d[0], [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])], d[-1]]
    def f(t):
        i = int(np.clip(np.searchsorted(x, t, 'right') - 1, 0, len(d) - 1)); h = x[i + 1] - x[i]; u = (t - x[i]) / h
        return y[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * h * u * (1 - u) ** 2 + y[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * h * u * u * (u - 1)
    return f

def leg(root, at, side, ankle, foot):
    """turns of thigh, shin and foot that put the ankle there; the knee bends forward and a little outward"""
    mir = np.array([side, 1, 1]); hip, knee, ank = HIP * mir, KNEE * mir, ANKLE * mir; h = root @ hip + at; d = ankle - h
    a, b = np.linalg.norm(knee - hip), np.linalg.norm(ank - knee); L = min(np.linalg.norm(d), (a + b) * .9995); short = np.linalg.norm(d) - L; d = d / np.linalg.norm(d)
    fwd = root @ rx(0) @ np.array([-.12 * side, 0, 1.]); fwd = fwd - d * (fwd @ d); fwd /= np.linalg.norm(fwd)
    c = (a * a + L * L - b * b) / (2 * a * L); k = h + d * a * c + fwd * a * np.sqrt(max(0, 1 - c * c))
    def turn(rest, to):   # frame with the bone along y and the bending axis along x
        def frame(v, f): y = v / np.linalg.norm(v); x = np.cross(y, f); x /= np.linalg.norm(x); return np.stack([x, y, np.cross(x, y)], 1)
        return frame(to, fwd) @ frame(rest, np.array([-.12 * side, 0, 1.])).T
    T, S = turn(knee - hip, k - h), turn(ank - knee, h + d * L - k); return root.T @ T, T.T @ S, S.T @ foot, short

def steps(seconds, metres, stance, front, pitch, high, half, body):
    """front: metres from the ankle to under the hips when the heel comes down; pitch: heel up in degrees over the round; high: ankle over the swing"""
    P, Y = curve(pitch), None
    def on_ground(p):
        a = np.radians(P(p)); pivot = HEEL if a < 0 else BALL; flat = np.array([0, .068, front - metres * p]); return flat + pivot - rx(a) @ pivot
    e = 1e-3; off, off_v, on, on_v = on_ground(stance), (on_ground(stance) - on_ground(stance - e)) / e, on_ground(0), (on_ground(e) - on_ground(0)) / e; T = 1 - stance
    Y = curve([(0, off[1])] + high + [(1, on[1])])
    def foot(p):
        p %= 1
        if p <= stance: q = on_ground(p)
        else:
            u = (p - stance) / T; z = off[2] * (1 + 2 * u) * (1 - u) ** 2 + off_v[2] * T * u * (1 - u) ** 2 + on[2] * u * u * (3 - 2 * u) + on_v[2] * T * u * u * (u - 1); q = np.array([0, Y(u), z])
        return q, rx(np.radians(P(p)))
    def pose(t):
        d, at = body(t); root = d['Root']; out = dict(d); worst = 0
        for s, side, p in (('L', 1, t), ('R', -1, t + .5)):
            q, F = foot(p); q = q + [-half * side, 0, 0]; F = ry(np.radians(-6 * side)) @ F; out['Thigh.' + s], out['Shin.' + s], out['Foot.' + s], short = leg(root, at, side, q, F); worst = max(worst, short)
        return out, at, worst
    return seconds, metres, pose

def trunk(t, yaw, roll, lean, chest, swing, elbow, arm_out, elbow_mid, nod=1.):
    """pelvis with the legs, shoulders against it, eyes ahead; each arm goes with the other leg"""
    c, s = np.cos(TAU * t), np.sin(TAU * (t + .02)); R = euler(lean * .25, yaw * c, -roll * s); C = euler(lean * .75 + nod * np.cos(2 * TAU * (t - .06)), -chest * c, roll * .75 * s); H = (R @ C).T @ euler(2 - nod * .6 * np.cos(2 * TAU * (t - .1)), -1.5 * c, 0)
    d = {'Root': R, 'Chest': C, 'Head': H}
    for n, side, u in (('L', 1, t), ('R', -1, t + .5)):
        w = -np.cos(TAU * (u - .035)); e = -np.cos(TAU * (u - .09))
        d['UpperArm.' + n] = euler(-(swing * w + swing * .12) - lean * .8, 0, arm_out * side); d['Forearm.' + n] = euler(-(elbow_mid + elbow * e), 14 * side, 0); d['Grip.' + n] = euler(-10 - 5 * -np.cos(TAU * (u - .16)), 0, 0)
    return d

def walk(t): return trunk(t, 5, 3.2, 4, 9.5, 19, 9, 2.5, 19), np.array([-.018 * np.sin(TAU * (t - .05)), -.026 + .014 * np.cos(2 * TAU * (t - .31)), .006 * np.cos(2 * TAU * (t - .02))])
def jog(t): return trunk(t, 7, 4, 10, 15, 26, 10, 1, 78, 2.), np.array([-.010 * np.sin(TAU * (t - .02)), -.050 - .030 * np.cos(2 * TAU * (t - .165)), 0])
def run(t): return trunk(t, 9, 5, 15, 20, 42, 14, 0, 88, 2.5), np.array([-.006 * np.sin(TAU * t), -.062 - .032 * np.cos(2 * TAU * (t - .12)), 0])

def stand(arms, seconds=9.):
    """weight on one leg, then on the other, breathing"""
    side_ = curve([(-.1, 1), (.02, 1), (.12, -1), (.5, -.8), (.62, 1), (1.02, 1), (1.12, -1)])
    def pose(t):
        w = side_(t); br = np.sin(TAU * t * 3); look = np.sin(TAU * t) * .6 + np.sin(TAU * (2 * t + .2)) * .4; at = np.array([-.036 * w, -.010 - .004 * w * w, -.008])
        R = euler(-1, 2.5 * w, -2.6 * w); C = euler(3.5 + .9 * br, -2 * w, 3.4 * w); d = {'Root': R, 'Chest': C, 'Head': (R @ C).T @ euler(3 + 2 * np.sin(TAU * (t + .3)), 9 * look, .8 * w)}
        for n, s in (('L', 1), ('R', -1)):
            d.update({k + n: v for k, v in arms(s, br, w).items()}); q = np.array([-.135 * s, .068, -.010 + .030 * s]); F = euler(0, -11 * s, 0); d['Thigh.' + n], d['Shin.' + n], d['Foot.' + n], short = leg(R, at, s, q, F)
        return d, at, 0
    return seconds, 0, pose
def hang(s, br, w): return {'UpperArm.': euler(-2 - .8 * br, 0, 2.5 * s - 1.5 * w), 'Forearm.': euler(-13 - 1.5 * w * s, 12 * s, 0), 'Grip.': euler(-9, 0, 0)}
def back(s, br, w): return {'UpperArm.': euler(33 - .8 * br, 0, -5 * s), 'Forearm.': euler(6 + 5 * s, 0, 62 * s), 'Grip.': euler(0, 0, 14 * s)}
def hips(s, br, w): return {'UpperArm.': euler(20 - .8 * br, 0, -38 * s - 1.5 * w), 'Forearm.': euler(-32, 0, 82 * s), 'Grip.': euler(18, 0, -34 * s)}

# joints of the arm of the 1.70 m body, as HIP above
SHOULDER, ELBOW, WRIST = np.array([-.171, 1.329, .004]), np.array([-.222, 1.091, -.001]), np.array([-.263, .851, .014])
def show(which, seconds=3.):
    """holds a forearm up across the chest, for somebody in front to look at: its outer side forward, the other arm hangs"""
    base = stand(hang, 9.)[2]
    def aim(rest, to, face, faced):   # turn that puts the bone along `to` and brings the side of the skin that looks to `face` at rest round to `faced`
        def frame(y, f): y = y / np.linalg.norm(y); x = np.cross(y, f); x /= np.linalg.norm(x); return np.stack([x, y, np.cross(x, y)], 1)
        return frame(np.array(to, float), np.array(faced, float)) @ frame(rest, np.array(face, float)).T
    def pose(t):
        d, at, _ = base(.02 + t * .06); tremble = np.sin(TAU * t * 9) * .006 + np.sin(TAU * t * 13) * .004; out = -1 if which == 'L' else 1
        m, r = np.array([out, 1, 1]), np.array([-out, 1, 1])
        a = aim((ELBOW - SHOULDER) * r, np.array([.22, -.80, .58]) * m, [0, 0, 1], [0, .58, .80]); f = aim((WRIST - ELBOW) * r, np.array([-.72, .30 + tremble, .60]) * m, np.array([.8, 0, .6]) * m, [0, .2, 1])
        d['UpperArm.' + which] = a; d['Forearm.' + which] = a.T @ f; d['Grip.' + which] = euler(-6, 0, 0)
        d['Chest'] = euler(2, 0, 0); d['Head'] = euler(9, 0, 0); return d, at, 0
    return seconds, 0, pose

MOVES = {
    'Walk': (32, steps(1.04, 1.26, .62, .305, [(0, -17), (.075, 0), (.30, 1), (.42, 9), (.53, 32), (.62, 57), (.72, 42), (.84, 4), (.94, -14), (1, -17)], [(.22, .182), (.5, .132), (.80, .106), (.93, .086)], .085, walk)),
    'Jog': (28, steps(.70, 1.96, .35, .225, [(0, -6), (.05, 0), (.15, 2), (.25, 24), (.35, 56), (.48, 62), (.66, 30), (.85, 2), (1, -6)], [(.28, .37), (.5, .34), (.8, .17), (.93, .105)], .065, jog)),
    'Run': (28, steps(.58, 3.40, .235, .265, [(0, -2), (.04, 0), (.10, 6), (.18, 34), (.235, 62), (.38, 86), (.58, 48), (.84, 4), (1, -2)], [(.25, .46), (.45, .52), (.7, .32), (.88, .19), (.95, .125)], .055, run)),
    'Stand': (54, stand(hang)), 'StandBack': (54, stand(back, 11.)), 'StandHips': (54, stand(hips, 10.)),
    'ShowArmL': (54, show('L')), 'ShowArmR': (54, show('R')),
}

def main():
    B, bv, ac, an = b'', [], [], []; index = {b: i for i, (b, _) in enumerate(BONES)}
    def add(a, ty, mm=False):
        nonlocal B; a = np.ascontiguousarray(a, '<f4'); bv.append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes)); B += a.tobytes()
        ac.append(dict(bufferView=len(bv) - 1, componentType=5126, count=len(a), type=ty, **(dict(min=[float(a.min())], max=[float(a.max())]) if mm else {}))); return len(ac) - 1
    for name, (n, (seconds, metres, pose)) in MOVES.items():
        P = [pose(i / n) for i in range(n + 1)]; worst = max(p[2] for p in P); ti = add(np.linspace(0, seconds, n + 1), 'SCALAR', True); S, C = [], []; print(name, 'leg too short by', round(worst, 3), 'm')
        for b, i in index.items():
            q = np.array([quat(p[0][b]) for p in P])
            for k in range(1, len(q)): q[k] *= 1 if q[k] @ q[k - 1] >= 0 else -1
            C.append(dict(sampler=len(S), target=dict(node=i, path='rotation'))); S.append(dict(input=ti, output=add(q, 'VEC4'), interpolation='LINEAR'))
        C.append(dict(sampler=len(S), target=dict(node=0, path='translation'))); S.append(dict(input=ti, output=add(np.array([p[1] for p in P]), 'VEC3'), interpolation='LINEAR')); an.append(dict(name=name, samplers=S, channels=C, extras=dict(metres=metres)))
    nodes = [{k: v for k, v in dict(name=n, children=[index[a] for a, b in BONES if b == n]).items() if v != []} for n, _ in BONES]
    j = dict(asset=dict(version='2.0', generator='meshmoor tools/moves/moves.py'), scene=0, scenes=[dict(nodes=[0])], nodes=nodes, animations=an, accessors=ac, bufferViews=bv, buffers=[dict(byteLength=len(B))])
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    open(OUT, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(B)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(B), b'BIN\0') + B)

if __name__ == '__main__': main()
