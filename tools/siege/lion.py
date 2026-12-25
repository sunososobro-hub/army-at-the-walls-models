"""Lion dance, second pass: the head of festival.py on a tiered body, a bushy tail and trimmed legs. Run it after festival.py, which still writes the old lions. python3 tools/siege/lion.py [name ...]"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import festival as F
from festival import V, unit, mix, step, spow, sin, cos, pi

class Kit(F.Kit):
    """festival's own head, with the pupils lifted out of the eyeballs and a glint on each"""
    def blob(self, key, c, r, n=8, m=5, z=(0, 0, 1), a0=0, a1=180, crease=60):
        pupil = key == ('head', 3); z = unit(z)
        if pupil: c = c + z * .014; n = 10
        super().blob(key, c, r, n, m, z, a0, a1, crease)
        if pupil: super().blob(('head', 1), c + z * .026 + V(.013, .018, 0), (.012, .012, .009), 5, 2, z, 0, 95)
    def lock(self, key, a, d, n, w, l, h, back=False):
        """flat lock of fur lying on a surface: root a, along d, ridge towards n (3 triangles; back closes the underside)"""
        d, n = unit(d), unit(n); s = np.cross(d, n) * w / 2; m = a + d * l * .30 + n * h; t = a + d * l + n * h * .35; L, R = a - s, a + s; o = a + d * l * .3 - n * h
        for q in ((L, m, t), (R, t, m), (L, R, m)): self.face(key, q, sum(q) / 3 - o, 75)
        if back: self.face(key, (L, R, t), -n, 60)

def lion(name, *C):
    BODY, BAND, SKIN, TRIM, WHITE, BLACK, METAL, GLASS, RED = C; got = []
    F.Kit, F.save, keep = Kit, lambda k, n: got.append(k), (F.Kit, F.save)
    try: F.lion(name, *C)
    finally: F.Kit, F.save = keep
    K = got[0]; K.m = {k: v for k, v in K.m.items() if k[0] == 'head'}; B = 'body'

    # ---- the cloth: z along the back, t = -1..1 from hem to hem
    END = -1.07; TIER = [.29, -.04, -.37, -.70]                                            # where each tier starts
    def raw(z, t):
        e = (1 - .80 * max(0, (-.70 - z) / (-.70 - END)) ** 2.4) * (.80 + .20 * step(.60, .44, z)); a = t * pi / 2; hem = .575
        k = next((i for i, q in enumerate(TIER) if z > q), len(TIER)); lo, hi = ([.60] + TIER)[k], (TIER + [END])[k]; puff = 1 + .035 * sin(pi * (lo - z) / (lo - hi)) ** 2       # every tier bulges a little
        s, c = spow(sin(a), .62), max(0, cos(a)) ** .72; w = (.375 + .040 * (1 - c) ** 2) * puff; top = 1.20 + .035 * cos((z - .30) * 2 * pi)
        return V(w * s * e, hem + (top - hem) * c * mix(1, e, .62) * puff, z)
    G = np.linspace(-1, 1, 241); memo = {}
    def pt(z, u, off=0):
        """u = 0..1 by length of the arch; off lifts it off the cloth"""
        def bare(z):
            k = round(z, 5)
            if k not in memo: P = np.array([raw(z, t) for t in G]); memo[k] = P, np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            return memo[k]
        def q(z, u): P, L = bare(z); x = u * L[-1]; return V(*[np.interp(x, L, P[:, i]) for i in range(3)])
        p = q(z, u); n = unit(np.cross(q(z, min(1, u + .02)) - q(z, max(0, u - .02)), q(z + .01, u) - q(z - .01, u))); n = n if n @ (p - V(0, .8, z)) > 0 else -n
        return p + n * off, n
    U = [0, .12, .24, .33, .41, .5, .59, .67, .76, .88, 1]
    Z = [.60, .29, .125, -.04, -.205, -.37, -.535, -.70, -.83, -.94, -1.02, END]
    K.sheet((B, BODY), [[pt(z, u)[0] for u in U] for z in Z], (0, .8, -.2), 60)
    K.face((B, BODY), [pt(END, u)[0] for u in U], (0, 0, -1)); K.face((B, BODY), [pt(.60, u)[0] for u in U], (0, 0, 1))
    for i in range(0, 10, 3): j = min(i + 3, 11); a, b = Z[i], Z[j]; K.face((B, BODY), [pt(a, 0)[0], pt(a, 1)[0], pt(b, 1)[0], pt(b, 0)[0]], (0, -1, 0))
    def scallop(z, u, du, l):
        """round scale pointing back, edged in the band colour"""
        for col, k, o in ((BAND, 1, .010), (BODY, .66, .020)):
            P = [pt(z + .012, u - du * k, o)[0]] + [pt(z - l * k * (.45 + .55 * cos(a)), u + du * k * sin(a), o + .006)[0] for a in (-1.3, -.5, .5, 1.3)] + [pt(z + .012, u + du * k, o)[0]]
            K.face((B, col), P, pt(z, u)[1], 20)
    for i, z in enumerate(TIER):
        for k in range(7 if i < 3 else 0):                                                                      # scales first, their roots under the fur of this tier
            scallop(z - .115, (k + .5) / 7, .066, .175)
        UU = U
        K.sheet((B, BAND), [[pt(z + dz, u, o)[0] for u in UU] for dz, o in ((.050, .0), (.040, .020), (-.01, .024))], (0, .7, z), 40)
        for k in range(13): p, n = pt(z - .005, (k + .5) / 13, .004); K.lock((B, WHITE), p, V(0, 0, -1) + n * .10 - V(0, .25, 0) * (abs(n[0]) > .6), n, .185, (.165, .140)[k % 2], .046)
        p, n = pt(z + .015, .5, .030); K.blob((B, BAND if BAND != BODY else TRIM), p, .046, 6, 2, n, 0, 110)
    for z, col, N, l in ((-.835, BAND, 11, .165), (-.945, WHITE, 9, .150), (-1.025, BAND, 7, .130)):       # the rump: shorter and shorter fur, lying along the curve
        for k in range(N): u = (k + .5) / N; p, n = pt(z, u, .006); K.lock((B, col), p, pt(z - .035, u)[0] - pt(z, u)[0] - V(0, .012, 0), n, 1.12 * np.linalg.norm(pt(z, u + .5 / N)[0] - pt(z, u - .5 / N)[0]), l, .034)
    # ---- hem: a ribbon and long fur all the way round
    zz = np.linspace(.56, END, 90); path = np.array([raw(z, 1) for z in zz]); path = np.vstack([path, [[0, path[-1][1], END - .012]]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    at = lambda x: V(*[np.interp(x * L[-1], L, path[:, i]) for i in range(3)]); N = 17
    for s in (-1, 1):
        m = V(s, 1, 1); out = lambda x: unit(np.cross(at(min(1, x + .02)) - at(max(0, x - .02)), (0, 1, 0)) * V(1, 0, 1)) * -1
        out = (lambda f: lambda x: V(0, 0, -1) if x > .99 else f(x) if f(x) @ (at(x) - V(0, at(x)[1], -.3)) > 0 else -f(x))(out)
        R = [0, .3, .55, .68, .76, .83, .89, .95, 1]; K.sheet((B, BAND), [[(at(x) + out(x) * o + V(0, dy, 0)) * m for x in R] for dy, o in ((.052, .012), (.045, .026), (-.002, .026))], (0, .6, -.2), 40)
        for k in range(N): x = (k + .5) / N; K.lock((B, WHITE), (at(x) + out(x) * .016 + V(0, .008, 0)) * m, V(0, -1, 0) + out(x) * m * .12, out(x) * m, .132, (.112, .088)[k % 2], .030, True)
    # ---- tail: curls up, three whorls of fur and a coloured tip
    S = [V(0, 1.02, -1.02), V(0, 1.10, -1.085), V(0, 1.23, -1.095), V(0, 1.36, -1.045)]
    K.tube((B, WHITE), S, [.045, .055, .055, .030], 5, 60, False)
    for i, (c, l, r, n) in enumerate(((mix(S[0], S[1], .75), .19, .055, 6), (mix(S[1], S[2], .7), .19, .055, 6), (mix(S[2], S[3], .7), .15, .035, 5))):
        d = unit(S[i + 1] - S[i]); x = V(1, 0, 0); y = np.cross(d, x)
        for k in range(n): a = 2 * pi * (k + .5 * (i % 2)) / n; o = cos(a) * x + sin(a) * y; K.lock((B, WHITE), c + o * r * .6, d + o * (.55 if o[2] > -.3 else .22), o, .115, l, .045, True)
    K.ring((B, BAND), mix(S[0], S[1], .55), S[1] - S[0], .055, .018, 8, 3)
    K.tuft((B, BAND), S[3] - V(0, .03, 0), V(0, 1.50, -.985), .050, .7, (1, 0, 0))
    # ---- four legs: baggy trousers, a trimmed fur garter, a fur cuff, clawed shoes
    for G_, x, z in (('legA', -.2, .338), ('legB', .2, .338), ('legC', -.2, -.662), ('legD', .2, -.662)):
        K.tube((G_, BODY), [(x, .61, z), (x, .47, z + .008), (x, .375, z + .012), (x, .29, z + .014), (x, .15, z)], [.082, .092, .078, .092, .055], 7, 70, False)
        K.tube((G_, BAND), [(x, .405, z + .012), (x, .390, z + .012), (x, .365, z + .012)], [.080, .101, .096], 7, 30, False)
        for y, r, l, w, n, f in ((.378, .080, .105, .098, 7, .20), (.185, .064, .105, .090, 7, .30)):
            for k in range(n): a = 2 * pi * (k + .5) / n; o = V(sin(a), 0, cos(a)); K.lock((G_, WHITE), V(x, y, z + .008) + o * r, V(0, -1, 0) + o * f, o, w, l, .020)
        Q = [(-.055, .040, .10), (.02, .052, .10), (.075, .052, .07), (.115, .026, .045)]; H = ((-1, 0), (-.8, 1), (.8, 1), (1, 0))
        K.sheet((G_, BLACK), [[V(x + w * sx, h * hy, z + dz) for sx, hy in H] for dz, w, h in Q], (x, .02, z), 60)
        for i, o in ((0, -1), (-1, 1)): dz, w, h = Q[i]; K.face((G_, BLACK), [V(x + w * sx, h * hy, z + dz) for sx, hy in H], (0, 0, o))
        for k in (-1, 0, 1): K.tooth((G_, WHITE), (x + k * .026, .026, z + .098), .014, (x + k * .032, .008, z + .131 - abs(k) * .012))
    return F.save(K, name)

ALL = {'lion_dance': (0, 2, 2, 0, 1, 3, 4, 5, 2), 'lion_dance_red': (0, 2, 2, 0, 1, 3, 4, 5, 0)}
if __name__ == '__main__':
    for n in sys.argv[1:] or ALL: r = lion(n, *ALL[n]); print('  ', {f'{a}/{b}': v for (a, b), v in r.items()})
