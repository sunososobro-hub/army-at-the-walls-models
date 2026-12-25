"""Chandelier, fluorescent lamp and string-light post of the liner (#247). python3 tools/cruise/lamps.py [name ...]
Same origin, outer size, node name and material names as the first set in ship.py. The game lights `Lamp` and `Tube` so strongly that they are flat white:
only their outline shows, so the shape is told by the outline and by the metal that holds them."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from parlour import *
S = {}; DIR = 'lighting'
def shape(**kw):
    def d(f): S[f.__name__] = (f, kw); return f
    return d
class Lit(Model):
    """thin metal next to a lamp never goes black: part of the baked shadow is lifted"""
    LIFT = dict(Brass=.35, Steel=.5, Iron=.4)
    def bake(s, **kw):
        out = super().bake(**kw)
        for mats in out.values():
            for k, (U, i, ao) in mats.items(): f = s.LIFT.get(k, 0); mats[k] = (U, i, f + (1 - f) * ao)
        return out

# ---------- helpers
def link(m, y, h, w, r, a):
    """one chain link, h high and w wide, six corners, three-sided wire"""
    c, s = cs(a), sn(a); P = [(u * c, y + v, u * s) for u, v in ((0, h / 2), (w / 2, h * .28), (w / 2, -h * .28), (0, -h / 2), (-w / 2, -h * .28), (-w / 2, h * .28))]; m.tube('Brass', P, r, 3, True)
def spin(m, mat, prof, seg, ang=40, turn=0, **kw): m.lathe(mat, prof, seg, r=rot('y', turn), ang=ang, **kw)

# ---------- chandelier: turned stem on a chain, eight swung arms tied by a ring, a tulip shade in a brass cup on each
@shape(floor=False)
def chandelier(m):
    spin(m, 'Brass', [(0, -.075), (.022, -.07), (.03, -.05), (.085, -.038), (.115, -.018), (.12, 0)], 12)
    n = 5; top, bot = -.066, -.545; h = (top - bot) / n
    for i in range(n): link(m, top - h * (i + .5), h * 1.28, .036, .0052, i * pi / 2 + .4)
    spin(m, 'Brass', [(0, -1.), (.016, -.985), (.02, -.965), (.012, -.95), (.05, -.915), (.062, -.885), (.03, -.845), (.024, -.76), (.052, -.70), (.046, -.665), (.017, -.63), (.02, -.56), (0, -.545)], 10, 50)
    t = lin(0, 1, 8); P = [(.045 + .355 * (1 - (1 - q) ** 1.25) , -.885 - .062 * sn(pi * min(q / .55, 1)) + .115 * max((q - .30) / .70, 0) ** 1.9) for q in t]         # the arm swings down and out, then up into the cup
    m.torus('Brass', 0, float(np.interp(.29, *zip(*P))) - .010, 0, .29, .0085, 20, 3, 'y')
    for i in range(8):
        c, s = cs(i * pi / 4), sn(i * pi / 4)
        m.tube('Brass', [(r * c, y, r * s) for r, y in P], [.014, .013, .012, .011, .0105, .010, .0095, .009], 4)
        spin(m, 'Brass', [(0, -.79), (.050, -.766), (.027, -.750), (.035, -.728)], 6, 50, x=.4 * c, z=.4 * s)
        m.lathe('Lamp', [(.030, -.742), (.066, -.700), (.062, -.645), (.0848, -.58), (0, -.60)], 9, .4 * c, 0, .4 * s, ang=60)

# ---------- fluorescent lamp: folded reflector with two bare tubes in lampholders, hung on two rods
@shape(floor=False)
def tube_lamp(m):
    sec = [(-.10, -.150), (-.10, -.138), (-.045, -.086), (.045, -.086), (.10, -.138), (.10, -.150), (.030, -.118), (-.030, -.118)]    # wings slope down over the tubes, seen from both sides
    loft(m, 'Steel', [[(x, y, z) for z, y in sec] for x in (-.63, .63)], (0, 0), ang=25, grain='x')
    for s in (-1, 1):
        put(m, 'Steel', [[(s * q, -.158, .1 * t), (s * q, -.158, -.1 * t), (s * q, -.085, -.055 * t), (s * q, -.085, .055 * t)] for q, t in ((.65, s), (.63, -s))])       # end plate, both sides
        for z in (-.052, .052):
            bx(m, 'Steel', s * .615, -.166, z, .024, .06, .034, 'Y'); m.lathe('Steel', [(.0192, -.018), (.0192, .018)], 8, s * .585, -.177, z, rot('z', 90), ang=60)
        rod(m, 'Iron', [(s * .5, -.088, 0), (s * .5, -.012, 0)], .008, 5, (0, 0)); bx(m, 'Iron', s * .5, -.006, 0, .075, .012, .05, 'Y')
    for z in (-.052, .052): m.lathe('Tube', [(.0175, -.6), (.0175, .6)], 8, 0, -.177, z, rot('z', 90), ang=80)
    bx(m, 'Iron', 0, -.098, 0, .16, .03, .05, 'y')

# ---------- post with a string of light bulbs; the string ends on the next post, 4.8 m on
@shape()
def lamp_post(m):
    def octo(w, c, y): return [(a * q, y, b * r) for a, b, k in ((1, 1, 0), (-1, 1, 1), (-1, -1, 0), (1, -1, 1)) for q, r in (((w, w - c), (w - c, w)) if not k else ((w - c, w), (w, w - c)))]
    loft(m, 'Teak', [octo(*q) for q in ((.055, .004, .09), (.055, .004, .52), (.047, .016, .57), (.043, .015, 2.28), (.052, .004, 2.33), (.052, .004, 2.50))], (0, 0), ang=25, grain='y')
    sq = lambda w, y: [(w, y, w), (w, y, -w), (-w, y, -w), (-w, y, w)]
    loft(m, 'Brass', [sq(*q) for q in ((.10, 0), (.10, .018), (.066, .026), (.062, .13), (.054, .137))], (0, 0), ang=25)
    loft(m, 'Brass', [sq(*q) for q in ((.05, 2.485), (.07, 2.50), (.07, 2.518), (.028, 2.548))], (0, 0), ang=25); m.lathe('Brass', [(.012, 2.54), (.030, 2.568), (.022, 2.592), (0, 2.6)], 8, ang=70)
    P = [(4.8 * t, 2.52 - 1.6 * t * (1 - t) - (.034 if t in (0, 1) else 0), 0) for t in lin(0, 1, 25)]; m.tube('Black', P, .008, 3)
    for x, y, z in P[1:-1:2]:
        m.lathe('Black', [(.015, -.036), (.0165, -.012), (.006, .008)], 6, x, y, z, ang=50)
        m.lathe('Lamp', [(0, -.0875), (.020, -.0815), (.0325, -.060), (.028, -.036), (.012, -.018)], 8, x, y, z, ang=80)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, kw = S[n]; m = Lit(n); f(m); p = os.path.join(ROOT, DIR, n + '.glb'); tri, size = m.save(p, **kw); I['categories'][DIR]['items'][n].update(tris=tri, size=size); print(f'{n:12s}{tri:6d} tris {os.path.getsize(p) / 1000:4.0f} KB {size}', {k: sum(len(a) for a, _, _ in v) for k, v in m.parts['body'].items()}, flush=True)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
