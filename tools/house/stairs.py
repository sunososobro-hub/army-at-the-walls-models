"""Straight stairs inside a house, their hand rail and the rail around the hole they come up through (styles/taiwan/lowpoly/house_parts/interior/).
  python3 tools/house/stairs.py        needs numpy; also writes ground_floor/room_open.glb of build.py, the room they stand in
stairs: 1 m wide around x = 0, foot at z = 0, y = 0, climbing 3.3 m towards -z over 3.6 m; the last riser is the edge of the upper floor. Stretch it to the storey.
stair_rail: the same flight seen as a line at x = 0, for an open side. floor_rail: 1 m along x at z = 0, 0.95 high; posts at the left end only, `rail_post` closes the row.
The underside and the sides are nearly white `tint`: the game gives the colour of the walls."""
import json, os
import numpy as np
from build import Mesh, OUT, KIND, noise, room_open

RISE, RUN, STEPS, HALF, SLAB = 3.3, 3.6, 18, .5, .16
WHITE, TREAD, RISER, STRIP, IRON, WOOD = '#f4f2ec', ('#b8a58e', '#b3a08a', '#bca993'), '#9c8a76', '#57493c', '#3c4245', '#7c4a2c'
H, T = RISE / STEPS, RUN / STEPS
slope = np.array([0, H, -T]) / np.hypot(H, T)

def stairs():
    m = Mesh(); w = HALF
    worn = lambda p, n: 1.02 - .16 * noise(p[0] * 6, p[2] * 5, 3) - .12 * (abs(p[0]) > w - .06)     # 磨石子: dirt stays along the wall and the string, the middle is walked clean
    for i in range(STEPS):
        y, z = i * H, -i * T; X = (-w, -w + .1, -.16, .16, w - .1, w); m.shade = worn
        for k, (a, b) in enumerate(zip(X, X[1:])):
            m.quad('body', (a, y, z), (b, y, z), (b, y + H - .03, z), (a, y + H - .03, z), RISER, (0, 0, 1))
            if i < STEPS - 1: m.quad('body', (a, y + H, z + .02), (b, y + H, z + .02), (b, y + H, z - T), (a, y + H, z - T), TREAD[(i + k) % 3], (0, 1, 0))
        m.shade = None
        if i == STEPS - 1: m.quad('body', (-w, y + H - .03, z), (w, y + H - .03, z), (w, y + H, z), (-w, y + H, z), RISER, (0, 0, 1)); continue
        m.quad('body', (-w, y + H - .03, z + .02), (w, y + H - .03, z + .02), (w, y + H, z + .02), (-w, y + H, z + .02), '#c9b8a2', (0, 0, 1))          # the nosing sticks out a little
        m.quad('body', (-w, y + H - .03, z), (w, y + H - .03, z), (w, y + H - .03, z + .02), (-w, y + H - .03, z + .02), '#75675a', (0, -1, 0))
        for q in (.0, -.022): m.quad('body', (-w + .05, y + H + .002, z + q - .006), (w - .05, y + H + .002, z + q - .006), (w - .05, y + H + .002, z + q - .02), (-w + .05, y + H + .002, z + q - .02), STRIP, (0, 1, 0))      # two brass strips against slipping, gone dark
        for x, s in ((-w, -1), (w, 1)):              # the side of each step, down to the sloping slab
            low = lambda zz: max(0., (-zz / T) * H - SLAB); m.shade = lambda p, n: .97 - .1 * noise(p[1] * 3, p[2] * 3, 5)
            m.quad('tint', (x, low(z), z), (x, low(z - T), z - T), (x, y + H, z - T), (x, y + H, z), WHITE, (s, 0, 0)); m.shade = None
    z0 = -SLAB / H * T; m.shade = lambda p, n: .82 - .12 * noise(p[0] * 3, p[2] * 2, 1)
    for a, b in zip(np.linspace(0, 1, 7), np.linspace(0, 1, 7)[1:]):
        p, q = [np.array([0, RISE - SLAB, -RUN]) * t + np.array([0, 0, z0]) * (1 - t) for t in (a, b)]
        m.quad('tint', (-w, *p[1:]), (w, *p[1:]), (w, *q[1:]), (-w, *q[1:]), WHITE, (0, -1, -.5))
    m.shade = None; return m

def balusters(m, points, top):
    for i, (x, y, z) in enumerate(points): m.box('body', x - .008, y, z - .008, x + .008, y + top, z + .008, IRON, 'bt')

def stair_rail():
    """square iron bars, two to a step, a flat iron below and a round wooden hand rail, 0.9 over the edges of the steps"""
    m = Mesh(); foot = lambda t: np.array([0, t * RISE + H, -t * RUN]); r = np.random.default_rng(3)
    for i in range(STEPS - 1):
        for f in (.25, .75): z = -(i + f) * T; m.box('body', -.008, (i + 1) * H, z - .008, .008, (i + f) * H + H + .86, z + .008, IRON, 'bt')
    for t in (.03, .97):                             # a thicker post at both ends, with a ball on the lower one
        z = -t * RUN; y = np.floor(t * STEPS + 1e-6) * H + H * (t < .5); m.box('body', -.022, min(y, RISE), z - .022, .022, foot(t)[1] + .93, z + .022, IRON, 'b')
    m.lathe('body', (0, foot(.03)[1] + .93, -.03 * RUN), [(.012, 0), (.034, .02), (.04, .045), (.03, .075), (0, .088)], WOOD, 8)
    a, b = foot(.03) + [0, .88, 0], foot(1.) + [0, .88 - H, 0] + slope * .0
    b = np.array([0, RISE + .92, -RUN + .02]); m.shade = lambda p, n: 1.05 - .25 * noise(p[1] * 5, p[2] * 4, 2); m.rod('body', a, b, .027, WOOD, k=8); m.shade = None
    m.bar('body', a - [0, .1, 0], b - [0, .1, 0], .016, IRON, .03)
    return m

def floor_rail():
    m = Mesh(); balusters(m, [(-.5 + (i + .5) / 8, 0, 0) for i in range(8)], .84)
    m.box('body', -.5, .82, -.016, .5, .835, .016, IRON, 'lr'); m.box('body', -.5, .07, -.012, .5, .085, .012, IRON, 'lr'); m.shade = lambda p, n: 1.05 - .25 * noise(p[0] * 5, p[1] * 4, 2)
    m.rod('body', (-.5, .92, 0), (.5, .92, 0), .027, WOOD, k=8); m.shade = None; m.box('body', -.522, 0, -.022, -.478, .93, .022, IRON, 'b')
    m.quad('body', (-.5, .0, .03), (.5, .0, .03), (.5, .06, .03), (-.5, .06, .03), '#b3a08a', (0, 0, 1)); m.quad('body', (-.5, .0, -.03), (.5, .0, -.03), (.5, .06, -.03), (-.5, .06, -.03), '#b3a08a', (0, 0, -1)); m.quad('body', (-.5, .06, -.03), (.5, .06, -.03), (.5, .06, .03), (-.5, .06, .03), '#bca993', (0, 1, 0))      # a kerb, so that nothing rolls down
    return m

def rail_post():
    m = Mesh(); m.box('body', -.022, 0, -.022, .022, .95, .022, IRON, 'b'); m.lathe('body', (0, .95, 0), [(.012, 0), (.034, .02), (.04, .045), (.03, .075), (0, .088)], WOOD, 8); return m

if __name__ == '__main__':
    f = os.path.join(OUT, 'index.json'); raw = open(f, encoding='utf8').read(); ix = json.loads(raw); items = ix['categories'][KIND]['items']
    for fn, zh, folder in ((room_open, '一樓空屋（沒有東西，天花板留樓梯口）', 'ground_floor'), (stairs, '室內樓梯（磨石子，一層）', 'interior'), (stair_rail, '樓梯扶手（鐵欄杆、木扶手）', 'interior'), (floor_rail, '樓梯口欄杆（1 公尺）', 'interior'), (rail_post, '欄杆柱', 'interior')):
        n = fn.__name__; items[n] = {'zh': zh, **fn().save(n, folder)}; print(n, items[n]['tris'], items[n]['size'])
    open(f, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
