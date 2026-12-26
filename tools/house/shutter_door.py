"""The curtain of the roll-up shutter with a small door in it: shutter_curtain_door = shutter_curtain, the doorway cut out, a steel frame around it on both sides.
  python3 tools/house/shutter_door.py        needs numpy; run shutter_split.py first
Same origin as shutter_curtain, and it goes up the same way. The doorway is x -1.75 to -0.55, 2.1 m high, the size of doors/door_wood_narrow.glb: hang that one at x = -1.75, z = -0.15 (hinge on the left as seen from the street, it runs along +x)."""
import json, os
import numpy as np
from shutter_split import read, save, OUT, D
LEFT, RIGHT, TOP, POST = -1.75, -.55, 2.1, .05
FRONT, BACK = .01, -.19                       # a little inside the box of the shutter (-0.2 to 0.02), so the two never lie in one plane
COLOR = (0x9A, 0xA3, 0xA6)

def clip(poly, side):
    out = []
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]; sa, sb = side(a), side(b)
        if sa >= 0: out.append(a)
        if sa * sb < 0: out.append(a + (b - a) * sa / (sa - sb))
    return out

def cut(at, I):
    """everything in the doorway is gone. Corners are one row of numbers: all attributes side by side"""
    keys = list(at); widths = [at[k].shape[1] for k in keys]; rows = np.concatenate([at[k].astype(float) for k in keys], 1); px = sum(widths[:keys.index('POSITION')]); py = px + 1; new, tri = [], []
    for t in I:
        p = [rows[i] for i in t]; middle = clip(clip(p, lambda c: c[px] - LEFT), lambda c: RIGHT - c[px])
        for q in (clip(p, lambda c: LEFT - c[px]), clip(p, lambda c: c[px] - RIGHT), clip(middle, lambda c: c[py] - TOP) if middle else []):
            if len(q) < 3: continue
            n = len(new); new += q; tri += [[n, n + k - 1, n + k] for k in range(2, len(q))]
    new, tri = np.array(new), np.array(tri); P = new[:, px:px + 3]
    area = np.linalg.norm(np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]), axis=1); tri = tri[area > 1e-9]          # a piece that only touches the edge has no surface
    ends = np.cumsum([0] + widths); out = {}
    for k, a, b in zip(keys, ends, ends[1:]): v = new[:, a:b]; out[k] = (np.round(v) if np.issubdtype(at[k].dtype, np.integer) else v).astype(at[k].dtype)
    return out, tri

def linear(v): v /= 255; return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4

def frame(like):
    pos, nor, tri = [], [], []
    for (x0, y0), (x1, y1) in (((LEFT - POST, 0), (LEFT, TOP)), ((RIGHT, 0), (RIGHT + POST, TOP)), ((LEFT - POST, TOP), (RIGHT + POST, TOP + POST))):
        lo, hi = np.array([x0, y0, BACK]), np.array([x1, y1, FRONT])
        for axis in range(3):
            for s in (0, 1):
                u, v = [(1, 2), (2, 0), (0, 1)][axis]; q = []
                for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)): c = np.where(s, hi, lo).astype(float); c[u] = (lo, hi)[a][u]; c[v] = (lo, hi)[b][v]; q.append(c)
                n = np.zeros(3); n[axis] = 1 if s else -1; q = q if s else q[::-1]; k = len(pos); pos += q; nor += [n] * 4; tri += [[k, k + 1, k + 2], [k, k + 2, k + 3]]
    c = like['COLOR_0']; full = np.iinfo(c.dtype).max if np.issubdtype(c.dtype, np.integer) else 1; color = [linear(v) * full for v in COLOR] + [full] * (c.shape[1] - 3)
    return {'POSITION': np.array(pos, '<f4'), 'NORMAL': np.array(nor, '<f4'), 'TEXCOORD_0': np.zeros((len(pos), 2), '<f4'), 'COLOR_0': np.tile(np.array(color).astype(c.dtype), (len(pos), 1))}, np.array(tri)

if __name__ == '__main__':
    parts = []
    for name, mat, at, I in read(os.path.join(OUT, D, 'shutter_curtain.glb')):
        a, t = cut(at, I)
        if name.startswith('metal'):
            f, k = frame(at); assert {q: v.dtype for q, v in a.items()} == {q: v.dtype for q, v in f.items()}, 'other attributes'; t = np.concatenate([t, k + len(a['POSITION'])]); a = {q: np.concatenate([a[q], f[q]]) for q in a}
        parts.append((name, mat, a, t))
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); item = {'zh': '鐵捲門的門片（中間有小門洞）', **save('shutter_curtain_door', parts)}; ix['categories']['house_parts']['items']['shutter_curtain_door'] = item; print(item)
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
