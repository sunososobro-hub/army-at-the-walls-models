"""Dance dragon: cloth body with gold-edged scales, belly plates, tail and pole cuffs (#267).  python3 tools/siege/dragon.py
Head and pearl come from festival.py (#107). Run this one, not festival.py, to rebuild dragon_dance: festival.py still makes the older body.
Every segment is two shingles that lie over the front of the next segment, so segA and segB can be repeated at any bend."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import festival as F
from festival import V, unit, sin, cos, rad, GREEN, GOLD, RED, WOOD, WHITE

N, HALF = 7, 126                                                      # scales across the back; they end HALF degrees from the spine
def segment(K, part, c, s, d, gold=False, closed=False):
    d = unit(d); x = unit(V(d[2], 0, -d[0])); y = np.cross(d, x); c = V(*c); skin, rim = (GOLD, RED) if gold else (GREEN, GOLD)
    P = lambda a, r, z: c + s * (r * (sin(rad(a)) * x + cos(rad(a)) * y) + d * z)
    face = lambda col, pts, out, crease=30: K.face((part, col), pts, out, crease); w = 2 * HALF / N
    out = lambda a: sin(rad(a)) * x + cos(rad(a)) * y
    B = [HALF + (360 - 2 * HALF) * i / 3 for i in range(4)]            # belly, three facets
    for z0, r0, z1, r1, k0 in ((.375, .235, .015, .309, 0), (.18, .258, -.165, .316, .5)):
        E = [-HALF + w * (i - k0) for i in range(N + 1 + int(k0 > 0))]; E = [max(-HALF, min(HALF, e)) for e in E]
        for a, b in zip(E, E[1:]):
            m = (a + b) / 2; half = (b - a) < w * .9                    # the shifted row starts and ends with half a scale
            t = (a if a <= -HALF + 1e-6 else b) if half else m
            f0, f1 = P(a, r0, z0), P(b, r0, z0); edge = [(a, .095), (t, 0), (b, .095)]
            if half: edge = [(a, 0 if t == a else .095), (b, 0 if t == b else .095)]
            o = [P(q, r1 - (.012 if u else 0), z1 + u) for q, u in edge]; i_ = [P(q, r1 - .010 - (.014 if u else 0), z1 + u + .042) for q, u in edge]
            face(skin, [f0, f1, *i_[::-1]], out(m), 40)
            for j in range(len(o) - 1): face(rim, [i_[j], i_[j + 1], o[j + 1], o[j]], out(m), 40)
        for a, b in zip(B, B[1:]): face(WHITE, [P(a, r0, z0), P(b, r0, z0), P(b, r1 * .94, z1 + .02), P(a, r1 * .94, z1 + .02)], out((a + b) / 2), 50)
    S = [[P(a, r, z) for a in [-HALF + 2 * HALF * i / 5 for i in range(6)] + B[1:]] for r, z in ((.284, -.03), (.205, -.385))]; n = len(S[0]) - 1    # sleeve that reaches under the next segment, so bends never open
    for i in range(n): face(skin if i < 5 else WHITE, [S[0][i], S[0][i + 1], S[1][i + 1], S[1][i]], (S[0][i] + S[0][i + 1]) / 2 - c + d * .13 * s, 60)
    if closed:
        R = [P(a, .235, .375) for a in [-HALF + w * i for i in range(N + 1)] + B[1:-1]]; e = P(0, 0, .385); n = len(R)
        for i in range(n): face(skin, [R[i], R[(i + 1) % n], e], (R[i] + R[(i + 1) % n]) / 2 - c - d * .2 * s, 60)
    f = lambda z, h, q=0: c + s * (d * z + y * h + x * q)              # back fin: one flame, its root as long as the step between segments
    for q in (-1, 1):
        o = x * q; A, M, T, Q, Z = f(.21, .262), f(.04, .405), f(-.235, .475), f(-.10, .345, .034 * q), f(-.215, .275)
        for t in ((A, M, Q), (M, T, Q), (A, Q, Z)): face(RED, t, o)
        for z in (.10, -.02, -.14):                                    # fringe along the hem
            a = q * (HALF + 3); g, h, t = P(a, .296, z + .06), P(a, .296, z - .06), P(q * (HALF - 1), .37, z - .035)
            for v in (1, -1): face(rim, [g, h, t], v * out(q * (HALF - 90)))

def dragon():
    keep = F.save; F.save = lambda K, n: K; K = F.dragon(); F.save = keep
    for k in [k for k in K.m if k[0] in ('segA', 'segB', 'pose', 'tail', 'pole')]: del K.m[k]
    J = json.load(open(os.path.join(os.path.dirname(__file__), 'festival_dragon.json'))); path = J['path']
    for i, (x, y, z, s, g) in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]; d = V(*a[:3]) - V(*b[:3]) if i > 1 else V(0, 0, 1)
        segment(K, ('segA', 'segB')[i] if i < 2 else 'pose', (x, y, z), s, d, g, i < 2)
    for i, (x, y, z) in enumerate(J['poles']):
        part = 'pole' if i == 0 else 'pose'; pearl = z > 4; h = .02 if pearl else .3 * min(path, key=lambda p: (p[0] - x) ** 2 + (p[2] - z) ** 2)[3] - .14
        K.tube((part, WOOD), [(x, 0, z), (x, y, z)], [.021, .021], 6, 40)
        K.tube((part, GOLD), [(x, y - h - .17, z), (x, y - h - .11, z), (x, y - h, z)], [.026, .036, .062], 6, 40, False)
    x, y, z = path[-1][:3]; e = V(-.447, 2.088, -4.6877)
    K.tuft(('tail', RED), (x, y, z - .12), e, .13, .45, (0, 1, 0), (0, -.02, 0))
    for dy, dz, dx in ((.185, -.47, 0), (-.19, -.50, 0), (.02, -.44, .19), (.02, -.44, -.19)): K.tuft(('tail', RED), (x, y, z - .10), (e[0] + dx, e[1] + dy, z + dz), .09, .45, (0, 1, .2) if dx == 0 else (1, 0, .3), (dx * .3, dy * .35, 0))
    for dy, dx, l in ((.19, .14, -.34), (.19, -.14, -.34), (-.15, .15, -.36), (-.15, -.15, -.36)): K.tuft(('tail', GOLD), (x, y, z - .08), (e[0] + dx, e[1] + dy, z + l), .075, .45, (dy, -dx, 0), (dx * .35, dy * .35, 0))
    return keep(K, 'dragon_dance')

if __name__ == '__main__': print({f'{a}/{b}': v for (a, b), v in dragon().items()})
