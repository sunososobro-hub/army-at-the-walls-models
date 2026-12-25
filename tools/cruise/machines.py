"""Generator set and industrial washing machine of the crew deck (#251).  python3 tools/cruise/machines.py [name ...]
Same origin, outer size, node name and material names as the first set in ship.py (the washer also holds some Linen). `Name|r,g,b` paints a material with vertex colour, see service.py.
The generator is a V12 marine diesel in general terms, no real make: engine from x = -1.55 to 0.8, alternator from there to 1.63, exhaust in the valley between the two banks."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from service import *; import json
S = {}; DIR = 'machines'
def shape(**kw):
    def d(f): S[f.__name__] = (f, kw); return f
    return d
X90 = rot('z', -90)                                              # a lathe's axis laid along +x
Z90 = rot('x', 90)                                               # and along +z
def drum(m, mat, prof, seg, x, y, z, R, ang=40, turn=0): m.lathe(mat, prof, seg, x, y, z, R @ rot('y', turn), ang)
def oct_(w, h, c): w, h = w / 2, h / 2; return [(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c)]
def lid(m, mat, x, y, z, w, h, c, rows):
    """eight-cornered cover facing +z; rows (inset, dz)"""
    R = [[(x + a * (1 - 2 * i / w), y + b * (1 - 2 * i / h), z + dz) for a, b in oct_(w, h, c)] for i, dz in rows]; loft(m, mat, R, (0, 0), out=(0, 0, 1), ang=30); flat(m, mat, [p[:2] for p in R[-1]], R[-1][0][2])
def lens(m, mat, x, y, z, r, seg=10): a = lin(0, 2 * pi, seg, endpoint=False); flat(m, mat, list(zip(x + r * cs(a), y + r * sn(a))), z)
def plate(m, mat, x0, y0, x1, y1, z): flat(m, mat, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z)

def pin(m, mat, x, y, z, r, h, seg=6, R=None):
    """short bar or bolt standing on (x, y, z), along +z unless turned; no back face"""
    a = np.arange(seg) / seg * 2 * pi; L = lambda q: np.stack([r * cs(a), r * sn(a), np.full(seg, q)], 1)
    with m.at(x, y, z, R): loft(m, mat, [L(0), L(h)], (0, 1), out=(0, 0, 1) if h < r else None, ang=30)
UP, ALONG = rot('x', -90), rot('y', 90)
class Mach(Svc):
    def save(s, path, **kw):
        q = super().save(path, **kw); b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = b[20:20 + n].replace(b'../../tex/', b'../tex/').rstrip(); j += b' ' * (-len(j) % 4)   # one folder less deep than furniture/service
        rest = b[20 + n:]; open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20 + len(j) + len(rest)) + struct.pack('<I4s', len(j), b'JSON') + j + rest); return q

# ---------- generator set
BLUE, BLUE2, DEEP = 'CrewWhite|.12,.20,.28', 'CrewWhite|.17,.275,.36', 'CrewWhite|.07,.11,.15'      # block, covers, seams
LAG, WATER, SIGN = 'CrewWhite|.74,.70,.60', 'CrewWhite|.16,.40,.27', 'CrewWhite|.95,.62,.05'          # cloth round the exhaust, cooling water, warning plate
CAST, DARKST = 'Steel|.72,.74,.76', 'Steel|.34,.35,.37'
TILT = 27; PITCH = .345; HEADS = [-1.13 + i * PITCH for i in range(6)]
@shape()
def engine_block(m):
    # two channel beams, cross members, drip tray, rubber mounts
    for s in (-1, 1):
        P = [(.65, 0), (.65, .045), (.60, .06), (.60, .20), (.65, .215), (.65, .26), (.50, .26), (.50, 0)]; loft(m, 'WTDoor', [[(x, y, s * z) for z, y in P] for x in (-1.55, 1.55)], ang=30)
        for x in (-1.1, -.15, .72, 1.28): bx(m, 'Iron', x, .285, s * .50, .2, .06, .14, 'yz' if s > 0 else 'yZ')
    for x in (-1.5, -.6, .3, 1.5): bx(m, 'WTDoor', x, .12, 0, .1, .16, 1.0, 'zZy')
    bx(m, 'Iron', 0, .13, 0, 3.0, .03, 1.0, 'xXzZ')
    # block: sump, crankcase, shoulders, two banks and the valley between them
    H = [(0, .20), (.27, .20), (.33, .42), (.45, .45), (.45, .53), (.42, .55), (.42, 1.08), (.49, 1.15), (.515, 1.23), (.17, 1.405), (.12, 1.30), (0, 1.30)]
    P = [(z, y) for z, y in H] + [(-z, y) for z, y in H[-2:0:-1]]; loft(m, BLUE, [[(x, y, z) for z, y in P] for x in (-1.34, .80)], ((-1.34, .85, 0), (.80, .85, 0)), ang=28)
    for s in (-1, 1):
        bx(m, DEEP, -.27, .49, s * .455, 2.14, .035, .03, 'xXyzZ'[:3] + ('z' if s > 0 else 'Z'))
        with m.at(0, 0, 0, None if s > 0 else rot('y', 180)):
            for i, x in enumerate(HEADS):
                x = x * s
                # crankcase door with a clamp in the middle
                lid(m, BLUE2, x, .815, .42, .27, .40, .045, [(0, 0), (.014, .034)]); dome(m, 'Steel', x, .815, .454, .036, .022, 4, rows=((1, 0), (0, 1)), ang=30)
                # cylinder head, rocker cover, oil cap
                with m.at(x, 1.318, .3425, rot('x', TILT)):
                    bx(m, CAST, 0, .07, 0, .30, .14, .36, 'yYz')
                    tower(m, BLUE2, [(.138, .165, .14), (.138, .165, .215), (.10, .125, .262)], .035, 1, caps=(0, 1), ang=35); 
                    with m.at(0, .262, .04, UP): dome(m, 'Steel', 0, 0, 0, .036, .028, 4, rows=((1, 0), (0, 1)), ang=30)
                # fuel pipe from the rail to the head
                rod(m, 'Brass', [(x + .07, 1.10, .535), (x + .06, 1.40, .575), (x + .04, 1.51, .46)], .014, 3, (0, 0), ang=80)
                dome(m, 'Steel', x + .07, 1.10, .545, .032, .02, 4, rows=((1, 0), (0, 1)), ang=20)
                # exhaust branch into the valley
                rod(m, CAST, [(x, 1.49, .20), (x, 1.68, .05)], .052, 4, (0, 0), ang=80)
            rod(m, 'Steel', [(-1.2 if s > 0 else -.62, 1.10, .53), (.70 if s > 0 else 1.28, 1.10, .53)], .024, 5, up=(0, 1, 0))
            rod(m, WATER, [(-1.28 * s, .62, .42), (-1.22 * s, .60, .52), (.70 * s, .60, .52), (.76 * s, .62, .42)], .032, 5, (0, 0), up=(0, 1, 0), ang=80)
    # exhaust: lagged pipe with steel bands, turbocharger, riser
    drum(m, LAG, [(0, 0), (.08, 0), (.115, .03), (.115, 2.0)], 10, -1.28, 1.74, 0, X90, 50)
    for x in [HEADS[0], *[h + PITCH / 2 for h in HEADS[2:3]]]: drum(m, 'Steel', [(.122, -.016), (.122, .016)], 10, x, 1.74, 0, X90, 30)
    drum(m, CAST, [(.11, 0), (.205, .04), (.205, .14), (.10, .20), (.17, .27), (.17, .34), (.10, .36)], 11, .70, 1.74, 0, X90, 38)
    rod(m, LAG, [(1.05, 1.74, 0), (1.14, 1.77, 0), (1.2, 1.88, 0), (1.2, 2.2, 0), (1.2, 3.2, 0)], .115, 10, (0, 0), up=(0, 0, 1), ang=60)
    for y in (1.95, 2.8): m.lathe('Steel', [(.122, -.016), (.122, .016)], 10, 1.2, y, 0, ang=30)
    m.lathe('Steel', [(.115, -.03), (.165, -.03), (.165, .03), (.115, .03)], 10, 1.2, 2.2, 0, ang=30)
    # air: filter drum in front of the turbocharger
    rod(m, BLUE2, [(.81, 1.74, .17), (.81, 1.74, .33)], .085, 8, (0, 0), ang=80); a = lin(0, 2 * pi, 24, endpoint=False); r = np.where(np.arange(24) % 2, .148, .125); L = lambda z, q: np.stack([.81 + q * cs(a), 1.74 + q * sn(a), np.full(24, z)], 1)
    loft(m, 'Iron', [L(.34, r), L(.51, r)], (0, 0), ang=20)
    pin(m, 'Steel', .81, 1.74, .505, .152, .03, 12); drum(m, 'Steel', [(.07, 0), (.152, 0), (.152, .025)], 12, .81, 1.74, .32, Z90, 35)
    # flywheel housing, ribbed alternator, end bell with slots
    drum(m, BLUE, [(.40, 0), (.50, .02), (.50, .13), (.45, .15)], 15, .78, .83, 0, X90, 35)
    n = 14; a = np.repeat(np.arange(n) * 2 * pi / n, 4) + np.tile([0, .19, .23, .37], n); r = np.tile([.455, .455, .415, .415], n); loft(m, CAST, [np.stack([np.full(4 * n, x), .83 + r * cs(a), r * sn(a)], 1) for x in (.93, 1.40)], (0, 0), ang=25)
    drum(m, BLUE2, [(.42, 0), (.47, 0), (.47, .06), (.43, .10), (.19, .13), (.18, .23), (0, .23)], 14, 1.40, .83, 0, X90, 30)
    for i in range(12):                                                           # slots lie on the cone of the end bell
        a = i * 2 * pi / 12
        f = lambda q, w: (1.508 + (.41 - q) * .13 + .003, .83 + q * cs(a) - w * sn(a), q * sn(a) + w * cs(a)); put(m, 'Iron', [[f(.25, -.017), f(.38, -.026), f(.38, .026), f(.25, .017)]])
    for s in (-1, 1): bx(m, BLUE, 1.17, .38, s * .33, .42, .20, .16, 'yY')
    # terminal box with warning plate, cable
    tower(m, BLUE2, [(.20, .20, 1.24), (.20, .20, 1.50), (.215, .215, 1.505), (.215, .215, 1.53)], .015, 1, 1.18, 0, ang=30)
    for s in (0, 180):
        with turn(m, 1.18, 0, 0, s): flat(m, SIGN, [(-.075, 1.32), (.075, 1.32), (0, 1.45)], .203); flat(m, 'Iron', [(-.006, 1.335), (.016, 1.385), (.002, 1.385), (.01, 1.42), (-.016, 1.375), (-.002, 1.375)], .206)
    rod(m, 'Iron', [(1.30, 1.36, -.19), (1.36, 1.32, -.40), (1.40, 1.1, -.52), (1.42, .25, -.56)], .028, 5, (0, 0), ang=80)
    # free end: gear case, red barring wheel, filters, water pump
    with m.at(-1.34, 0, 0, rot('y', -90)):
        lid(m, BLUE2, 0, .80, 0, .66, .62, .13, [(0, 0), (.02, .07)])
        pin(m, 'Steel', 0, .75, .06, .045, .11, 7); m.torus('RedEnamel', 0, .75, .16, .18, .018, 11, 4)
        for i in range(3): a = i * 2 * pi / 3 + pi / 2; rod(m, 'RedEnamel', [(0, .75, .15), (.18 * cs(a), .75 + .18 * sn(a), .16)], .014, 3, (0, 0))
        for x in (-.36, .36): m.lathe('CrewWhite|.62,.60,.54', [(0, -.33), (.07, -.32), (.085, -.27), (.085, .02)], 8, x, 1.02, .10, ang=40); pin(m, CAST, x, 1.03, .10, .094, .06, 8, UP); bx(m, CAST, x * .93, 1.08, .03, .10, .08, .1, 'zxX')
        rod(m, WATER, [(.18, 1.06, .04), (.18, 1.22, .12), (.18, 1.38, .02)], .04, 5, (0, 0), ang=80); rod(m, WATER, [(-.18, 1.06, .04), (-.18, 1.22, .12), (-.18, 1.38, .02)], .04, 5, (0, 0), ang=80)
    # instrument box with three lit gauges
    bx(m, 'Iron', -.92, .80, .575, .05, .60, .03, 'yYz'); tower(m, 'CrewWhite', [(.215, .035, .94), (.215, .035, 1.24)], .008, 1, -.92, .59, caps=(1, 1), ang=30)
    for i in range(3):
        x = -1.055 + i * .135; drum(m, 'Iron', [(.055, 0), (.044, .014)], 9, x, 1.13, .625, Z90, 30); lens(m, 'Lamp', x, 1.13, .634, .046, 9); a = (2.4, 1.2, 1.9)[i]; bar(m, 'Iron', (x - .012 * cs(a), 1.13 - .012 * sn(a)), (x + .036 * cs(a), 1.13 + .036 * sn(a)), .008, .637)
    for i in range(4): plate(m, ('RedEnamel', 'Iron', 'Iron', 'Iron')[i], -1.075 + i * .09, .98, -1.035 + i * .09, 1.02, .627)

# ---------- washing machine
SIDE, FRONT, TRIM, HOLE = 'Steel|.80,.83,.86', 'Steel', 'Steel|.62,.64,.67', 'Iron|.35,.35,.35'
def holed(m, mat, x0, y0, x1, y1, cy, r, z, n=20):
    """flat sheet facing +z with a round hole"""
    a = (np.arange(n + 1) + .5) / n * 2 * pi; c, s = cs(a), sn(a); q = np.minimum(np.where(c > 0, x1, -x0) / np.maximum(abs(c), 1e-9), np.where(s > 0, y1 - cy, cy - y0) / np.maximum(abs(s), 1e-9)); O = np.stack([q * c, cy + q * s], 1)
    for sx in (x0, x1):                                                           # square corners
        for sy in (y0, y1): k = np.linalg.norm(O - [sx, sy], axis=1).argmin(); O[k] = sx, sy
    O[-1] = O[0]; I = np.stack([r * c, cy + r * s], 1); put(m, mat, [[(*I[i], z), (*O[i], z), (*O[i + 1], z), (*I[i + 1], z)] for i in range(n)], 'x')
@shape()
def washing_machine(m):
    F = .455; CY = .95
    for sx in (-1, 1):
        for sz in (-1, 1): m.lathe('Iron', [(.045, 0), (.045, .025), (.02, .05)], 6, sx * .56, 0, sz * .37, ang=30)
    bx(m, 'Iron', 0, .075, -.02, 1.2, .07, .84, 'Y')
    # cabinet; the front stands open as a dark frame and carries three sheets with gaps between
    R = [[(x, y, z) for x, z in ((.65, F), (.65, -.445), (.62, -.475), (-.62, -.475), (-.65, -.445), (-.65, F))] for y in (.10, 1.925)]; loft(m, SIDE, R, (0, 0), False, grain='x', out=(0, 0, -1), ang=30)
    R = [[(x * k, y, z * k) for x, z in ((.65, F + .02), (.65, -.445), (.62, -.475), (-.62, -.475), (-.65, -.445), (-.65, F + .02))] for y, k in ((1.925, 1), (1.95, .985))]; loft(m, SIDE, R, (0, 1), grain='x', ang=30)
    for y0, y1 in ((.10, .13), (.43, .455), (1.475, 1.50)): plate(m, HOLE, -.65, y0, .65, y1, F - .01)
    for s in (-1, 1):
        with turn(m, s * .65, 0, 0, 90 * s):
            frame(m, TRIM, 0, 1.0, 0, .80, 1.62, [(0, .0005), (.02, -.0), (.03, .012)]); plate(m, SIDE, -.37, .22, .37, 1.78, .012)
            for i in range(4): put(m, HOLE, [[(-.2, .34 + i * .045, .0135), (.2, .34 + i * .045, .0135), (.2, .358 + i * .045, .0135), (-.2, .358 + i * .045, .0135)]])
    # service panel with louvres
    frame(m, FRONT, 0, .28, F, 1.30, .30, [(0, -.03), (0, .012), (.008, .02), (.05, .02), (.055, .008)]); plate(m, HOLE, -.6, .18, .6, .38, F + .004)
    for i in range(5): y = .19 + i * .04; put(m, TRIM, [[(-.595, y, F + .02), (.595, y, F + .02), (.595, y + .028, F + .005), (-.595, y + .028, F + .005)]], 'x')
    # door sheet
    holed(m, FRONT, -.642, .463, .642, 1.467, CY, .40, F + .02); frame(m, TRIM, 0, .965, F + .02, 1.30, 1.02, [(0, -.03), (.008, 0)])
    for x in (-.61, .61):
        for y in (.495, 1.435): nail(m, 'Steel|.4,.42,.44', x, y, F + .021, .014)
    # drum: three lifters, washing
    n = 14; a = lin(0, 2 * pi, n + 1); D = lambda z, r: [(r * cs(b), CY + r * sn(b), z) for b in a]; loft(m, 'Steel|.36,.38,.40', [D(.02, .335), D(.44, .335)], (0, 0), False, out=(0, 0, 0), ang=60); flat(m, 'Steel|.22,.23,.25', [p[:2] for p in D(0, .335)[:-1]], .02)
    for i in range(3):
        with m.at(0, CY, 0, rot('z', 120 * i + 25)): P = [(-.05, -.33), (0, -.25), (.05, -.33)]; loft(m, TRIM, [[(x, y, .02) for x, y in P], [(x, y, .42) for x, y in P]], (0, 1), False, out=(0, 1, .2), ang=30)
    for col, x, y, z, w, h, d, sd in (('.92,.93,.95', -.07, -.215, .25, .20, .13, .15, 1), ('.35,.48,.62', .12, -.20, .30, .13, .10, .11, 2), ('.75,.30,.28', .0, -.13, .27, .11, .07, .09, 3)):
        g = np.random.default_rng(sd); k = 6; b = lin(0, 2 * pi, k, endpoint=False); loft(m, 'Linen|' + col, [[(x + w * q * cs(t) * e, CY + y + h * v * (.8 + .4 * f), z + d * q * sn(t) * e) for t, e, f in zip(b, g.uniform(.8, 1.12, k), g.random(k))] for q, v in ((1, -.5), (1.02, .1), (.62, .75))], (0, 1), ang=50)
    # door: rubber, steel ring, bulging glass, hinge, handle
    drum(m, FRONT, [(.43, -.01), (.43, .035), (.40, .064), (.35, .06), (.325, .015)], 24, 0, CY, F + .03, Z90, 35); drum(m, 'Dark', [(.327, .02), (.295, .015), (.335, -.05)], 14, 0, CY, F + .03, Z90, 60)
    drum(m, 'Glass', [(.312, 0), (.24, .075), (0, .12)], 16, 0, CY, F + .025, Z90, 80)
    for y in (-.13, .13): pin(m, TRIM, -.475, CY + y - .055, F + .05, .026, .11, 6, UP); bx(m, TRIM, -.435, CY + y, F + .05, .08, .07, .035, 'xX'); bx(m, TRIM, -.53, CY + y, F + .025, .1, .09, .014, 'z')
    bx(m, TRIM, .455, CY, F + .062, .09, .12, .03, 'x'); tower(m, 'Dark', [(.018, .016, CY - .13), (.024, .021, CY - .11), (.024, .021, CY + .11), (.018, .016, CY + .13)], .010, 1, .475, F + .089, caps=(1, 1), ang=50)
    # sloping control panel
    y0, y1, z0, z1 = 1.505, 1.925, F + .02, F + .02; loft(m, FRONT, [[(-.65, y, z), (.65, y, z)] for y, z in ((1.505, F - .02), (1.505, F + .022), (1.56, F + .022), (1.575, F + .012), (1.86, F + .012), (1.875, F + .022), (1.93, F + .022))], (0, 0), False, 'x', out=(0, 0, 1), ang=20)
    z = F + .0125; frame(m, 'Dark', .17, 1.7175, z, .90, .265, [(0, 0), (.006, .008)], 'Dark')
    z += .0085; plate(m, HOLE, -.24, 1.665, .06, 1.79, z + .001)
    plate(m, 'Lamp', -.215, 1.735, .035, 1.775, z + .002)
    for i, w in enumerate((.20, .13)): plate(m, 'Dark', -.205, 1.745 + i * .014, -.205 + w, 1.75 + i * .014, z + .003)
    for i in range(4): frame(m, TRIM, -.205 + i * .077, 1.625, z, .05, .035, [(0, 0), (.006, .01)], TRIM)
    drum(m, TRIM, [(.078, .003), (.056, .007), (.050, .05), (0, .05)], 10, .22, 1.7175, z, Z90, 35); bar(m, 'Dark', (.22, 1.7175), (.247, 1.752), .01, z + .0515)
    for i in range(6): b = (-38 + 51 * i) * pi / 180; bar(m, 'Steel', (.22 + .088 * cs(b), 1.7175 + .088 * sn(b)), (.22 + .103 * cs(b), 1.7175 + .103 * sn(b)), .006, z + .001)
    for i, c in enumerate(('Lamp', 'Lamp', 'Alarm')): x = .385 + i * .052; drum(m, TRIM, [(.022, 0), (.016, .01)], 8, x, 1.775, z, Z90, 30); dome(m, c, x, 1.775, z + .006, .016, .01, 8, rows=((1, 0), (0, 1)))
    lens(m, 'Steel', .455, 1.675, z + .002, .056, 9); pin(m, HOLE, .455, 1.675, z, .022, .03, 6); drum(m, 'Alarm', [(.022, .0), (.042, .008), (.034, .026), (0, .03)], 9, .455, 1.675, z + .025, Z90, 50)
    # soap drawer
    frame(m, TRIM, -.455, 1.7175, F + .012, .30, .265, [(0, 0), (0, .014), (.012, .016)], FRONT); frame(m, TRIM, -.455, 1.665, F + .028, .17, .055, [(0, 0), (.004, .006), (.012, .003)], HOLE)
    for s in (-1, 1): put(m, SIDE, [[(s * .65, 1.505, F - .001), (s * .65, 1.505, F + .021), (s * .65, 1.93, F + .021), (s * .65, 1.93, F - .001)][::-s]])
    for y in (1.75, 1.775, 1.80): plate(m, 'Dark', -.555, y, -.355, y + .006, F + .0295)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, kw = S[n]; m = Mach(n); f(m); p = os.path.join(ROOT, DIR, n + '.glb'); tri, size = m.save(p, **kw); I['categories'][DIR]['items'][n].update(tris=tri, size=size); print(f'{n:20s}{tri:6d} tris {os.path.getsize(p) // 1024:4d} KB {size}', {k: sum(len(a) for a, _, _ in v) for k, v in m.parts['body'].items()})
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
