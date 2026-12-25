"""Red offering table and roof pagoda (#181), low-poly. python3 tools/siege/temple_table.py [name ...]
One node per colour, as in the glb already on the shelf: its nodes, materials and root are kept. Materials are single-sided, so whatever is seen from both sides is built twice."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from festival import Kit, V, cos, mix, pi, read, sin, step, unit
from lighting import polar
from lighting_more import CHAR, short, weld
DIR = os.path.join(os.path.dirname(__file__), '../../styles/taiwan/lowpoly/temple')

def save(K, name):
    path = f'{DIR}/{name}.glb'; old = read(path); blob, views, acc, meshes, nodes, tris, box = b'', [], [], [], [], 0, []; root = next(n for n in old['nodes'] if 'children' in n)
    def put(a, t, tgt, **k):
        nonlocal blob; d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt}); blob += d + b'\0' * (-len(d) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': a.size if t == 'SCALAR' else len(a), 'type': t, **k}); return len(acc) - 1
    parts = [n for n in old['nodes'] if 'mesh' in n]; assert {n['name'] for n in parts} == {k[0] for k in K.m}, K.m.keys()
    for n in parts:
        v, i = weld(*K.m[(n['name'], 0)].build()); p = v[:, :3]; box += [p.min(0), p.max(0)]; tris += len(i) // 3
        at = {'POSITION': put(p, 'VEC3', 34962, min=short(p.min(0)), max=short(p.max(0))), 'NORMAL': put(v[:, 3:6], 'VEC3', 34962)}
        meshes.append({'primitives': [{'attributes': at, 'indices': put(i.astype(np.uint16), 'SCALAR', 34963), 'material': old['meshes'][n['mesh']]['primitives'][0]['material']}]}); nodes.append({'name': n['name'], 'mesh': len(nodes)})
    nodes.append({'name': root['name'], 'children': list(range(len(nodes)))})
    j = {'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/temple_table.py'}, 'scene': 0, 'scenes': [{'name': root['name'], 'nodes': [len(nodes) - 1]}], 'nodes': nodes, 'materials': old['materials'], 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {tris} tris, {os.path.getsize(path)} B, from {np.min(box, 0).round(3)} to {np.max(box, 0).round(3)}'); print({k[0]: len(m.tris) for k, m in K.m.items()})

def quad(K, key, P, o, crease=20): K.face(key, [V(*p) for p in P], o, crease)

def moulding(K, key, prof, top=False, crease=20):
    """rectangular frame: [(half x, half z, y)] from bottom to top"""
    c = lambda a, b, y: [V(a, y, b), V(a, y, -b), V(-a, y, -b), V(-a, y, b)]; R = [c(*p) for p in prof]
    for A, B in zip(R, R[1:]):
        for i in range(4):
            k = (i + 1) % 4; o = (A[i] + A[k]) * (1, 0, 1); n = np.cross(A[k] - A[i], B[i] - A[i]); n = n if n @ o > 0 or abs(n @ o) < 1e-9 else -n
            if abs(n @ unit(o)) < 1e-9: n = V(0, 1 if np.abs(B[i][0]) < np.abs(A[i][0]) else -1, 0)
            K.face(key, [A[i], A[k], B[k], B[i]], n, crease)
    if top: K.face(key, R[-1], (0, 1, 0), crease)

def write_flat(K, key, ch, x, y, h, z):
    """character ch, 2h tall, on a flat cloth facing +z"""
    for s in CHAR[ch]:
        P = [(V(s[i], s[i + 1]), s[i + 2] / 2) for i in range(0, len(s), 3)]; side = []
        for i, (p, w) in enumerate(P): d = unit(P[min(i + 1, len(P) - 1)][0] - P[max(i - 1, 0)][0]); side.append(V(-d[1], d[0]) * w)
        for i in range(len(P) - 1): a, b, u, v = P[i][0], P[i + 1][0], side[i], side[i + 1]; K.face(key, [V(x + q[0] * h * .92, y + q[1] * h, z) for q in (a - u, b - v, b + v, a + u)], (0, 0, 1), 20)

# ---------------------------------------------------------------- offering table
def offering_table_red(q=0):
    K = Kit(); RED, TOP, CL, PK, BAM, WH, COIN, GR = ((f'body_{i}', 0) for i in range(1, 9)); H = .87
    # table: moulded top, drawn-in waist, cusped apron, hoof-foot legs
    moulding(K, TOP, [(.69, .29, .836), (.73, .33, .846), (.73, .33, .862), (.722, .322, H)], True)
    K.face(TOP, [V(x * .72, .84, z * .32) for x, z in ((1, 1), (1, -1), (-1, -1), (-1, 1))], (0, -1, 0))                               # underside: without it the table casts no shadow
    for a, b, o in (((-.69, .283), (.69, .283), 0), ((-.69, -.29), (.69, -.29), 0), ((-.69, -.283), (-.69, .283), 1), ((.69, -.283), (.69, .283), 1)):   # inlaid line round the top
        w = V(0, 0, .0035) if o == 0 else V(.0035, 0, 0); a, b = V(a[0], H + .0012, a[1]), V(b[0], H + .0012, b[1]); K.face(RED, [a - w, b - w, b + w, a + w], (0, 1, 0))
    moulding(K, RED, [(.645, .245, .79), (.645, .245, .84)]); moulding(K, RED, [(.672, .272, .775), (.672, .272, .785), (.645, .245, .792)])
    def apron(L, at, o, n):
        """board whose lower edge is a row of cusps; at(s, y, d)"""
        E = [(-L, .60), (-L + .035, .655), (-L + .10, .69)] + [(mix(-L + .10, L - .10, i / n), .69 + (.022 if i % 2 else 0)) for i in range(1, n)] + [(L - .10, .69), (L - .035, .655), (L, .60)]
        for (s, y), (t, z) in zip(E, E[1:]):
            K.face(RED, [at(s, y, 0), at(t, z, 0), at(t, .775, 0), at(s, .775, 0)], o); K.face(TOP, [at(s, y, .003), at(t, z, .003), at(t, z + .010, .003), at(s, y + .010, .003)], o)
            K.face(RED, [at(s, y, -.02), at(t, z, -.02), at(t, z, 0), at(s, y, 0)], (0, -1, 0))
    for s in (1, -1): apron(.22, lambda t, y, d, s=s: V(s * (.664 + d), y, t), (s, 0, 0), 2)
    apron(.62, lambda t, y, d: V(t, y, -.264 - d), (0, 0, -1), 6)
    for sx in (1, -1):
        for sz in (1, -1):
            C = [(.672, .272, .775, .062), (.672, .272, .60, .05), (.664, .264, .16, .038), (.672, .272, .055, .058), (.70, .30, .028, .088), (.695, .295, 0, .082)]     # outer corner x, z, height, width
            R = [[V(sx * (x - (0 if a else w)), y, sz * (z - (0 if b else w))) for a, b in ((1, 1), (1, 0), (0, 0), (0, 1))] for x, z, y, w in C]
            for A, B in zip(R, R[1:]):
                m = sum(A + B) / 8
                for i in range(4): k = (i + 1) % 4; K.face(RED, [A[i], A[k], B[k], B[i]], ((A[i] + A[k] + B[i] + B[k]) / 4 - m) * (1, 0, 1), 35)
    for a, b in (((-.62, -.243), (.62, -.243)), ((-.643, -.23), (-.643, .23)), ((.643, -.23), (.643, .23))):                       # low rails
        a, b = V(a[0], .17, a[1]), V(b[0], .17, b[1]); s = unit(np.cross(b - a, (0, 1, 0))) * .014; h = V(0, .016, 0)
        for o in (s, -s): K.face(RED, [a + o - h, b + o - h, b + o + h, a + o + h], o)
        K.face(RED, [a - s + h, b - s + h, b + s + h, a + s + h], h)
    # table skirt: flat in the middle, gathered towards the ends, with a short upper cloth and gold fringes
    n = 26; X = [mix(-.65, .65, k / n) for k in range(n + 1)]
    wave = lambda k, t: (0 if abs(X[k]) < .33 else (.011 if k % 2 else -.011) * (.35 + .65 * t))
    P = lambda k, y, d=0: V(X[k] * (1 - .012 * (.84 - y) / .41), y, .272 + wave(k, (.84 - y) / .4) + d)
    for k in range(n):
        for A, o in (((.845, .475), 1), ((.845, .475), -1)): K.face(CL, [P(k, A[0]), P(k + 1, A[0]), P(k + 1, A[1]), P(k, A[1])], (0, 0, o), 30)
        K.face(TOP, [P(k, .497, .002), P(k + 1, .497, .002), P(k + 1, .465, .002), P(k, .465, .002)], (0, 0, 1), 30)
        a, b = P(k, .465, .002), P(k + 1, .465, .002)
        for o in (1, -1): K.face(TOP, [a, b, (a + b) / 2 * (1, 0, 1) + V(0, .43, 0)], (0, 0, o), 30)
    m = 13; X2 = [mix(-.65, .65, k / m) for k in range(m + 1)]                                                                    # upper cloth: a row of pointed tabs
    for x0, x1 in zip(X2, X2[1:]):
        c = (x0 + x1) / 2; z = .289; K.face(CL, [V(x0, .845, z), V(x0, .765, z), V(c, .73, z), V(x1, .765, z), V(x1, .845, z)], (0, 0, 1))
        for (a, y), (b, w) in (((x0, .765), (c, .73)), ((c, .73), (x1, .765))): K.face(TOP, [V(a, y, z + .002), V(b, w, z + .002), V(b, w + .015, z + .002), V(a, y + .015, z + .002)], (0, 0, 1))
        K.face(TOP, [V(c - .011, .79, z + .002), V(c, .773, z + .002), V(c + .011, .79, z + .002), V(c, .807, z + .002)], (0, 0, 1))
    write_flat(K, TOP, '平', -.115, .61, .078, .2755); write_flat(K, TOP, '安', .115, .61, .078, .2755)
    # lacquer tray with sweets
    c = V(-.465, 0, 0); cx = lambda *p: V(*p) + c
    for k in range(4):
        T = lambda x, y, z: cx(*[(x * 1.0, y, z), (z, y, -x), (-x, y, -z), (-z, y, x)][k]); e = (.135, .10)[k % 2]; f = (.10, .135)[k % 2]; o = T(0, 0, 1) - c
        K.face(CL, [T(-e + .012, H, f - .012), T(e - .012, H, f - .012), T(e, H + .062, f), T(-e, H + .062, f)], o)
        K.face(TOP, [T(-e, H + .054, f + .002), T(e, H + .054, f + .002), T(e, H + .066, f + .002), T(-e, H + .066, f + .002)], o); K.face(TOP, [T(-e, H + .066, f + .002), T(e, H + .066, f + .002), T(e - .012, H + .066, f - .012), T(-e + .012, H + .066, f - .012)], (0, 1, 0))
        K.face(RED, [T(-e + .012, H + .066, f - .012), T(e - .012, H + .066, f - .012), T(e - .012, H + .04, f - .012), T(-e + .012, H + .04, f - .012)], -o)
    K.face(RED, [cx(x * .123, H + .04, z * .088) for x, z in ((1, 1), (1, -1), (-1, -1), (-1, 1))], (0, 1, 0))
    for i, x in enumerate((-.078, 0, .078)):
        for z in (-.043, .043):
            k = (PK, TOP, CL)[(i + (z > 0)) % 3]; tip = k == PK
            prof = [(.030, 0), (.038, .022), (.028, .047), (0, .078)] if tip else [(.032, 0), (.037, .018), (.024, .038), (0, .044)]
            K.sheet(k, [[cx(x, H + .04, z) + polar(r, 2 * pi * s / 6, y) for s in range(7)] for r, y in prof], cx(x, H + .055, z), 80)
    # bamboo bowl with red blessing cords
    c = V(-.12, 0, 0); ring = lambda r, y, n=12: [c + polar(r, 2 * pi * k / n, y) for k in range(n + 1)]
    K.sheet(BAM, [ring(.098, H), ring(.128, H + .05), ring(.142, H + .098)], c + V(0, H + .04, 0), 60); K.sheet(BAM, [ring(.146, H + .094), ring(.146, H + .112)], c + V(0, H + .1, 0), 60)
    for a in range(12): p, r = polar(1, 2 * pi * a / 12, 0), polar(1, 2 * pi * (a + 1) / 12, 0); K.face(BAM, [c + p * .146 + V(0, H + .112, 0), c + r * .146 + V(0, H + .112, 0), c + r * .126 + V(0, H + .112, 0), c + p * .126 + V(0, H + .112, 0)], (0, 1, 0)); K.face(BAM, [c + p * .126 + V(0, H + .112, 0), c + r * .126 + V(0, H + .112, 0), r * .118 + c + V(0, H + .078, 0), p * .118 + c + V(0, H + .078, 0)], -p - r, 60); K.face(RED, [c + p * .118 + V(0, H + .078, 0), c + r * .118 + V(0, H + .078, 0), c + V(0, H + .078, 0)], (0, 1, 0))
    for x, z, y, t in ((-.045, -.03, .089, (.05, 1, .05)), (.045, -.03, .097, (-.2, 1, .05)), (.0, .042, .104, (.05, 1, -.25))): K.ring(CL, c + V(x, H + y, z), t, .052, .009, 8, 3)
    # plate of coins
    c = V(.21, 0, .03); K.sheet(WH, [ring(.07, H), ring(.135, H + .02), ring(.14, H + .026)], c + V(0, H + .6, 0) * 0 + V(0, H + .05, 0) - V(0, .04, 0), 50)
    L = [ring(.14, H + .026), ring(.09, H + .010), ring(0, H + .009)]
    for a, b in zip(L, L[1:]):
        for k in range(12): K.face(WH, [a[k], a[k + 1], b[k + 1], b[k]] if b is not L[-1] else [a[k], a[k + 1], b[k]], (0, 1, 0), 50)
    for x, z, y in ((-.035, -.025, .017), (.033, -.03, .017), (.0, .035, .017), (.008, -.004, .026)):                          # old coins with a square hole
        o = [c + V(x, H + y, z) + polar(.029, pi / 4 * k + x * 9, 0) for k in range(8)]; h = [c + V(x, H + y, z) + polar(.0095, pi / 2 * k + x * 9, 0) for k in range(4)]
        for k in range(4): K.face(COIN, [o[2 * k], o[2 * k + 1], h[k]], (0, 1, 0)); K.face(COIN, [o[2 * k + 1], o[(2 * k + 2) % 8], h[(k + 1) % 4], h[k]], (0, 1, 0))
        for k in range(8): K.face(COIN, [o[k], o[(k + 1) % 8], o[(k + 1) % 8] - V(0, .008, 0), o[k] - V(0, .008, 0)], o[k] + o[(k + 1) % 8] - 2 * (c + V(x, H + y, z)), 60)
    # teapot and cups
    c = V(.52, 0, -.04); K.sheet(GR, [ring(r, H + y, 12) for r, y in ((.045, 0), (.076, .03), (.082, .058), (.064, .092), (.040, .103))], [c + V(0, H + .05, 0)] * 4, 60)
    K.sheet(GR, [ring(r, H + y, 8) for r, y in ((.044, .101), (.040, .112), (.012, .122))], c + V(0, H + .10, 0), 40); K.blob(GR, c + V(0, H + .130, 0), .013, 6, 3, (0, 1, 0))
    K.tube(GR, [c + V(.066, H + .038, .01), c + V(.105, H + .055, .02), c + V(.122, H + .092, .024), c + V(.143, H + .105, .028)], [.021, .015, .010, .009], 6, 70)
    K.tube(GR, [c + V(-.058, H + .09, 0), c + V(-.05, H + .14, 0), c + V(0, H + .1665, 0), c + V(.05, H + .14, 0), c + V(.058, H + .09, 0)], .0065, 4, 70, False, up=(0, 0, 1))      # overhead bail
    for x, z in ((.43, .13), (.53, .15)):
        c = V(x, 0, z); K.sheet(WH, [ring(.016, H, 8), ring(.026, H + .022, 8), ring(.030, H + .044, 8)], c + V(0, H + .02, 0), 60); a, b, d = ring(.030, H + .044, 8), ring(.025, H + .034, 8), c + V(0, H + .034, 0)
        for k in range(8): K.face(WH, [a[k], a[k + 1], b[k + 1], b[k]], (0, 1, 0), 60); K.face(BAM, [b[k], b[k + 1], d], (0, 1, 0))
    return K

# ---------------------------------------------------------------- seven-storey pagoda on the roof ridge
def pagoda_roof_ornament(q=0):
    K = Kit(); G, W, T, O, R = (('m0_c_c4a468', 0), ('m1_c_f4efe2', 0), ('m2_c_2a8a8a', 0), ('m3_c_ff7a2a', 0), ('m4_c_d2442a', 0)); A = [pi / 8 + pi / 4 * k for k in range(9)]; oct = lambda r, y: [polar(r, a, y) for a in A]
    def band(key, r0, y0, r1, y1, o=None, crease=20):
        a, b = oct(r0, y0), oct(r1, y1); d = V(0, r0 - r1, 0)
        for k in range(8): m = (a[k] + a[k + 1]) * (1, 0, 1); K.face(key, [a[k], a[k + 1], b[k + 1], b[k]], o if o is not None else unit(m) * abs(y1 - y0) + d, crease)
    e = 1 / cos(pi / 8); band(G, .64 * e, 0, .64 * e, .07); band(G, .64 * e, .07, .56 * e, .10); band(W, .52 * e, .10, .52 * e, .17); band(G, .55 * e, .17, .44 * e, .2)
    N = 7; Y = [.2 + .49 * i for i in range(N + 1)]
    for i in range(N):
        y0, y1 = Y[i], Y[i + 1]; r = .455 - .040 * i; c, d = (W, T) if i % 2 == 0 else (T, W); er = r * e; ye = y1 - .16                                        # wall up to the eave
        band(c, er, y0, er, y1 - .10)
        for k in range(8):                                                                                                       # door on four sides, turned by one side on every storey
            if (k + i) % 2: continue
            a = pi / 4 * (k + 1); n, s = V(sin(a), 0, cos(a)), V(cos(a), 0, -sin(a)); w = r * .19; at = lambda x, y, o: n * (r + o) + s * x + V(0, y, 0); b = y0 + .035; h = y0 + .21
            K.face(G, [at(-w * 1.4, b - .02, .005), at(w * 1.4, b - .02, .005), at(w * 1.4, h, .005), at(0, h + w * 1.5, .005), at(-w * 1.4, h, .005)], n)
            K.face(d, [at(-w, b, .009), at(w, b, .009), at(w, h, .009), at(0, h + w, .009), at(-w, h, .009)], n)
        ro = r + (.135 - .008 * i); ri = (r - .04) * e - .004 if i < N - 1 else .15                                                                      # roof: low in the middle of each side, corners swept up and out
        top = oct(ri, y1 + (.004 if i < N - 1 else .03)); cor = [polar(ro * e + .012, a, ye + .062) for a in A]; mid = [polar(ro, a + pi / 8, ye + .012) for a in A[:8]]; un = oct(er, ye - .004)
        for k in range(8):
            for P in ([top[k], cor[k], mid[k]], [top[k], mid[k], top[k + 1]], [top[k + 1], mid[k], cor[k + 1]]): K.face(G, P, unit(mid[k] * (1, 0, 1)) + V(0, 1, 0), 24)
            for P in ([un[k], cor[k], mid[k]], [un[k], mid[k], un[k + 1]], [un[k + 1], mid[k], cor[k + 1]]): K.face(R, P, (0, -1, 0))
    y = Y[-1] + .004; K(*G).lathe([(.18, y + .0), (.10, y + .058), (.05, y + .07), (.03, y + .1), (.095, y + .135), (.03, y + .17), (.078, y + .205), (.026, y + .24), (.06, y + .275), (.022, y + .31), (.02, y + .47)], 6, crease=40, caps=False)
    K.blob(O, (0, 4.21, 0), (.12, .12, .12), 7, 4, (0, 1, 0))
    for k in range(4):                                                                                                           # tongues of fire round the pearl, one on top
        a = pi / 2 * k; n, t = polar(1, a, 0), polar(1, a + pi / 2, 0); K.tuft(R, n * .075 + V(0, 4.12, 0), n * .15 + t * .03 + V(0, 4.38, 0), .06, .5, t, n * .035)
    K.tuft(R, (0, 4.27, 0), (.012, 4.4886, 0), .06, .8, (1, 0, 0), (0, 0, .01)); K.tuft(R, (0, 4.27, 0), (.012, 4.4886, 0), .06, .8, (-1, 0, 0), (0, 0, -.01))
    return K

ALL = {'offering_table_red': offering_table_red, 'pagoda_roof_ornament': pagoda_roof_ornament}
if __name__ == '__main__':
    for k in sys.argv[1:] or ALL: save(ALL[k](), k)
