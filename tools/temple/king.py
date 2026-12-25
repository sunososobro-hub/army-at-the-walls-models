"""Kaizhang Shengwang (Chen Yuanguang), enthroned: king's hat, long beard, red robe with a gold dragon, jade belt, tablet in the left hand.
python3 tools/temple/king.py      Five plain materials and no vertex colours (the game expects them), so every detail is a shape. The dress follows Taiwanese temple statues, not Tang finds (推測)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arhats import *
RED, GLD, FLESH, BLK, STONE = lin('#a3361f'), lin('#c4a468'), lin('#e0b48c'), lin('#241a16'), lin('#8a8378')
K_, Y0 = .9, .647                                                                        # the figure is .9 of an arhat, sitting on a .525 high base
FACE = dict(lid=.55, brow=1, brow_w=.0115, brow_up=.9, mous=.10, hair=INK, nose=.3, smile=.1, lobe=1.2, mouth_w=.032, skin=FLESH, coarse=1)

def robe(p):
    q = (p - A(0, Y0, 0)) / K_; m = p.copy(); m[..., 0] = np.abs(m[..., 0]); t = torso(q, .9, dict(fat=.35)) * K_
    legs = join(.05, cap(m, (.10, .88, -.02), (.215, .865, .255), .125, .105), cap(m, (.215, .86, .255), (.225, .56, .30), .10, .125)); lap = join(.06, cap(p, (0, .86, .12), (0, .56, .24), .13, .15), ell(p, (0, .75, -.05), (.33, .3, .27)))
    return join(.08, t, legs, lap)
ROWS = np.array([(0, .53, 0), (.12, .62, 0), (.25, .72, 0), (.33, .79, 6), (.40, .82, 24), (.47, .86, 42), (.56, .95, 30), (.63, 1.03, 6), (.70, 1.1, 0), (.86, 1.3, 0), (.94, 1.36, 38), (1, 1.41, 72)], float)
def on(t, s, off):
    """points on the robe: t degrees from the front, s along the rows"""
    t, s = np.broadcast_arrays(np.asarray(t, float), np.asarray(s, float)); y, pt = np.interp(s, ROWS[:, 0], ROWS[:, 1]), np.interp(s, ROWS[:, 0], ROWS[:, 2]); O = np.stack([0 * y, y, .06 * np.clip((1.05 - y) / .2, 0, 1)], -1); D = np.stack([S(t) * C(pt), S(pt), C(t) * C(pt)], -1); return O + D * (reach(robe, O, D) + off)[..., None]

def king():
    f = Fig(); n = 18; th = np.arange(n) * 360 / n; alt = np.where(np.arange(n) % 2 == 0, 1, -1); s = np.array([0, .17, .32, .41, .50, .60, .70, .79, .89])[:, None]; pl = alt * np.interp(s, [0, .3, .5, .63, .72, .85], [.02, .012, .006, .011, .004, 0]); f.grid(on(th, s, pl), RED, 40, True)
    v = np.array([.0, .055, .062])[:, None]; f.grid(on(th, v, alt * .02 + np.array([.016, .016, -.012])[:, None]), GLD, 30, True)                                                # gold hem
    w = np.where(np.arange(18) % 2 == 0, .83, .875); t2 = np.arange(18) * 20; f.grid([on(t2, w - .004, -.004), on(t2, w, .02), on(t2, np.full(18, .94), .034), on(t2, np.full(18, 1.), .012)], GLD, 28, True)       # cloud collar
    f.grid(on(np.arange(14) * 360 / 14, np.array([.628, .672, .676])[:, None], np.array([.028, .028, 0])[:, None]), BLK, 30, True)                                  # belt and plaques
    for t in (-64, -32, 0, 32, 64): c = on(t, .65, .03); d = unit(c * A(1, 0, 1)); f.box(c, ((.075 if t else .10), .062 if t else .085, .018), GLD, np.stack([np.cross(A(0, 1, 0), d), A(0, 1, 0), d], 1))
    # apron with a gold border, hanging between the knees
    g = [on(np.array([-13, 13]), np.full(2, q), .03) for q in (.60, .52, .44, .34, .2, .075)]; L = [(a[0], a[1]) for a in g][::-1]; f.grid([[a * .8 + b * .2 + A(0, 0, .006) for a, b in L][k] * 1 for k in range(0)] or [[a, a * .84 + b * .16 + A(0, 0, .008), a * .16 + b * .84 + A(0, 0, .008), b] for a, b in L], lambda i, j: GLD if j != 1 or i == 0 else RED, 30)
    # the dragon on the chest: an S of gold with a head, claws and a pearl
    path = [(-17, .795), (-25, .77), (-22, .735), (-8, .725), (4, .735), (15, .755), (24, .785), (18, .818), (5, .818), (-3, .795), (-2, .772)]; P = [on(t, q, .008) for t, q in ((t * 1.12, .765 + (q - .765) * 1.12) for t, q in path)]; f.tube(P, [.004, .010, .014, .017, .019, .019, .018, .017, .017, .018, .012], 4, GLD, 60, (False, True), up=(0, 0, 1)); h = P[-1]; f.lathe(h + A(0, -.004, .008), [(.012, -.016), (.027, -.006), (.024, .012), (.0, .02)], 6, GLD, 60)
    for t, q, a in ((-12, .725, -60), (12, .748, -30), (26, .79, 40), (6, .82, 80), (-25, .765, 200), (-16, .80, 140)): c = on(t, q, .008); f.tube([c, c + A(math.cos(math.radians(a)) * .038, math.sin(math.radians(a)) * .038, .004)], [.012, .001], 3, GLD, 60, (False, False), up=(0, 0, 1))
    for k in (-1, 1): f.tube([h + A(k * .014, .008, .012), h + A(k * .032, .034, .008)], [.006, .001], 3, GLD, 60, (False, False), up=(0, 0, 1))
    # arms: hands come out of the sleeves; right hand on the knee, left hand with the tablet
    q = lambda v: (A(*v) - A(0, Y0, 0)) / K_; g = Fig(); W = q((-.255, 1.005, .30)); arm(g, q((-.225, 1.345, 0)), q((-.385, 1.13, .06)), W, RED, .80, .13, skin=FLESH, trim=GLD); hand(g, W, (.12, -.42, .9), (0, -1, -.3), -1, (.25, .3, .35, .4), (.45, .15), FLESH, 1.2, .06)
    W = q((.27, 1.20, .30)); arm(g, q((.225, 1.345, 0)), q((.39, 1.12, .08)), W, RED, .72, .15, skin=FLESH, trim=GLD); hand(g, W, (-.35, .35, .6), (-.8, .2, -.5), 1, .95, (.4, .8), FLESH, 1.2); f.add(g, np.eye(3) * K_, (0, Y0, 0))
    R = rot((0, 0, 1), 6) @ rot((1, 0, 0), -6); c = A(.215, 1.29, .375); f.lathe(c, [(.036, -.15), (.040, .1), (.044, .2), (.030, .225)], 4, GLD, 20, R, (1, .24), .5)
    # head, long beard in three locks
    h = head(FACE); hc = A(0, 1.70, .035); Rh = rot((1, 0, 0), 3); hh = Fig(); hh.add(h, Rh * K_, hc); at = lambda t, e, o_=.0: hc + Rh @ (h.side(t, e, o_)) * K_
    for P, N, C_ in zip(hh.P, hh.N, hh.C):
        k = P[..., 1].mean(1) < hc[1] + .085; P, N, C_ = P[k], N[k], C_[k]; f.P.append(P); f.N.append(N); f.C.append(np.where((C_.mean((1, 2)) < .09)[:, None, None], BLK, FLESH) * np.ones_like(P))
    f.tube([(0, 1.45, -.01), hc + A(0, -.10, 0)], [.095, .072], 8, FLESH, 80, (False, False))
    chin = hc + Rh @ h.face(0, -.145, 0) * K_; f.tube([chin + A(0, .012, -.02), chin + A(0, -.03, .008), chin + A(0, -.11, .03), chin + A(0, -.2, .036), chin + A(0, -.27, .02)], [(.030, .014), (.040, .02), (.044, .02), (.032, .015), (.002, .002)], 6, BLK, 30, (False, False), up=(0, 0, 1))
    for k in (-1, 1): a = at(k * 66, -26, .0); f.tube([at(k * 78, -4, .002), a, a + A(-k * .004, -.09, .02), a + A(-k * .012, -.20, .035)], [(.014, .008), (.017, .012), (.015, .011), (.001, .001)], 4, BLK, 40, (False, False), up=(0, 0, 1))
    # king's hat: black cap in two steps, gold rim, flame plaque, pearls, side wings and tassels
    z0 = hc + A(0, .075, -.012); sq = (1, 1.1); f.lathe(z0, [(.158, -.03), (.172, -.03), (.176, .022), (.150, .026)], 10, GLD, 30, Rh, sq); f.lathe(z0, [(.160, .02), (.158, .09), (.125, .14), (.0, .158)], 10, BLK, 45, Rh, sq); f.lathe(z0 + A(0, 0, -.05), [(.128, .10), (.130, .22), (.105, .28), (.0, .294)], 10, BLK, 45, Rh, (1, .8)); f.lathe(z0 + A(0, 0, -.05), [(.122, .150), (.139, .153), (.139, .174), (.122, .177)], 10, GLD, 30, Rh, (1, .8))
    b = z0 + A(0, .02, .185); fl = [(-.10, 0), (-.105, .05), (-.07, .045), (-.055, .095), (-.03, .08), (0, .15), (.03, .08), (.055, .095), (.07, .045), (.105, .05), (.10, 0)]; pt = lambda x, y, dz=0: b + A(x, y, -x * x * 5.5 - y * .12 + dz); m = pt(0, .035, .016); f.tris([[m, pt(*fl[i + 1]), pt(*fl[i])] for i in range(10)] + [[m, pt(*fl[0]), pt(*fl[-1])]] + [[pt(0, .035, -.012), pt(*fl[i]), pt(*fl[i + 1])] for i in range(10)], GLD, 25)
    ball = lambda c, r, col: f.lathe(c, [(0, -r), (r, 0), (0, r)], 5, col, 80); ball(m + A(0, .004, .012), .024, RED); ball(z0 + A(0, .305, -.05), .022, RED)
    for k in (-1, 1):
        ball(z0 + A(k * .085, .15, .085), .021, RED); a = z0 + A(k * .165, .035, -.02); f.tube([a, a + A(k * .06, .02, -.01), a + A(k * .115, .035, -.02), a + A(k * .142, .055, -.025)], [(.03, .008), (.034, .008), (.030, .007), (.004, .004)], 6, BLK, 40, (False, True), up=(0, 0, 1)); e = a + A(k * .03, -.02, .035); ball(e, .016, GLD)
        f.tube([e, e + A(0, -.10, .008), e + A(0, -.115, .008), e + A(k * .004, -.205, .012)], [.005, .005, .013, .016], 4, GLD, 40, (False, True), up=(0, 0, 1))
    # boots
    for k in (-1, 1): f.tube([(k * .20, .565, .24), (k * .205, .565, .36), (k * .21, .562, .43), (k * .21, .575, .455)], [(.055, .05, .036), (.055, .05, .036), (.045, .034, .032), (.02, .016, .02)], 5, BLK, 60, (False, True), up=(0, 1, 0))
    # throne: back with a cloud top, arm rests with curled ends
    e = [(-.33, .525), (-.35, 1.18), (-.43, 1.24), (-.40, 1.34), (-.30, 1.36), (-.24, 1.47), (-.10, 1.50), (0, 1.56), (.10, 1.50), (.24, 1.47), (.30, 1.36), (.40, 1.34), (.43, 1.24), (.35, 1.18), (.33, .525)]; F_ = [A(x, y, -.33) for x, y in e]; B_ = [A(x, y, -.40) for x, y in e]; m = A(0, 1.05, 0)
    f.tris([[m + A(0, 0, -.33), F_[(i + 1) % 15], F_[i]] for i in range(15)] + [[m + A(0, 0, -.40), B_[i], B_[(i + 1) % 15]] for i in range(15)] + [t for i in range(14) for t in ([F_[i], F_[i + 1], B_[i + 1]], [F_[i], B_[i + 1], B_[i]])], GLD, 25)
    for k in (-1, 1): f.box((k * .385, .985, -.08), (.075, .05, .5), GLD); f.box((k * .385, .74, .10), (.05, .44, .05), GLD); f.lathe((k * .385, .985, .19), [(0, -.045), (.050, -.04), (.050, .04), (0, .045)], 7, GLD, 40, rot((0, 0, 1), 90))
    f.box((0, .4625, 0), (1.1, .125, .9), GLD); return f

def main():
    path = os.path.join(os.environ.get('OUT', OUT), 'kaizhang_king.glb'); src = os.path.join(OUT, 'kaizhang_king.glb'); raw = open(src, 'rb').read(); mats = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]])['materials']
    P, N, C_ = king().merged(); q = C_.mean(1); lum = q.mean(1); kind = np.where(lum < .05, 4, np.where(q[:, 0] > 4 * q[:, 1], 2, np.where(q[:, 2] < .3 * q[:, 0], 1, 3))); g = Fig(); g.box((0, .2, 0), (1.3, .4, 1.1), STONE); S0 = g.merged()
    hi = P[..., 1].max(); print('top', hi, 'x', np.abs(P[..., 0]).max(), 'z', np.abs(P[..., 2]).max(), [int((kind == i).sum()) for i in range(5)]); up = P[..., 1] > .525; P[..., 1] = np.where(up, .525 + (P[..., 1] - .525) * (2.12 - .525) / (hi - .525), P[..., 1]); v = seen(np.concatenate([P, S0[0]]))[:len(P)]; P, N, kind = P[v], N[v], kind[v]
    print(save(path, 'kaizhang_king', [('clutter_1', 0, S0[0], S0[1], None)] + [(f'body_{i}', i, P[kind == i], N[kind == i], None) for i in (1, 2, 3, 4)], mats))
if __name__ == '__main__': main()
