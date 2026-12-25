"""Last step: mend normals and shrink pictures, then add our items to index.json of the shelf (others' items stay).
<<<<<<< HEAD
  python3 tools/offroad/pack.py <out folder> <work folder with info_*.json> <shelf folder, e.g. styles/modern-realistic>"""
=======
  python3 tools/offroad/pack.py <out folder> <work folder with info_*.json> <shelf folder, e.g. styles/modern/realistic>"""
>>>>>>> origin/main
import cv2, glob, json, numpy as np, os, re, struct, sys
OUT, W, SHELF = sys.argv[1:4]
ZH = dict(vehicles=('交通工具', dict(offroad_body='越野車車身', offroad_wheel='越野車輪子', offroad_roof_rack='車頂架', offroad_cockpit='越野車駕駛艙', pickup_body='雙排座皮卡車身')),
          props=('手持物', dict(crate_tool='工具箱', duffel_bag='行李袋', radio_mobile='車用無線電', tow_rope='拖車繩')),
          nature=('植物石頭', dict(slate_boulder='板岩大石', slate_slab='板岩石板', slate_shard='板岩碎石', slate_bank='石灘', slate_cliff='板岩崖壁', driftwood='漂流木', forest_slope='遠看的林坡', tree_broadleaf_tall='闊葉樹（高）', tree_broadleaf_wide='闊葉樹（矮寬）', shrub_broadleaf='灌木', silvergrass='芒草')))
def mend(f):
    """simplified copies can hold slivers without a normal: drop the empty triangles, give the rest their face normal"""
    b = bytearray(open(f, 'rb').read()); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); o = 28 + n; bad = 0
    def arr(k): a = j['accessors'][k]; t = {5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; return np.frombuffer(b, t, a['count'] * w, o + j['bufferViews'][a['bufferView']]['byteOffset']).reshape(-1, w)
    for m in j['meshes']:
        for p in m['primitives']:
            P, N, I = arr(p['attributes']['POSITION']), arr(p['attributes']['NORMAL']), arr(p['indices']).reshape(-1, 3); L = np.linalg.norm(N, axis=1); q = abs(L - 1) > 4e-4
            if not q.any(): continue
            bad += int(q.sum()); F = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); V = np.zeros((len(P), 3)); [np.add.at(V, I[:, k], F) for k in range(3)]; l = np.linalg.norm(V, axis=1, keepdims=True); V = np.where(l > 1e-12, V / np.maximum(l, 1e-12), [0, 1, 0]); X = N.copy(); w = q & (L > .5); X[w] = N[w] / L[w, None]; w = q & (L <= .5); X[w] = V[w]; N[:] = X
    if bad: open(f, 'wb').write(b); print(os.path.basename(f), 'normals mended', bad)
def shrink(f):
    b = open(f, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]
    if len(b) < 1.6e6 or not j.get('images') or j['asset'].get('extras', {}).get('packed'): return
    im = {i['bufferView']: k for k, i in enumerate(j['images']) if 'bufferView' in i}; out = b''
    for v, d in enumerate(j['bufferViews']):
        x = B[d['byteOffset']:d['byteOffset'] + d['byteLength']]
        if v in im:
            a = cv2.imdecode(np.frombuffer(x, np.uint8), 1); k = im[v]
            if k == 2 and a.shape[0] > 1024: a = cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
            x = cv2.imencode('.jpg', a, [cv2.IMWRITE_JPEG_QUALITY, (80, 82, 82)[k]])[1].tobytes()
        d['byteOffset'], d['byteLength'] = len(out), len(x); out += x + b'\0' * (-len(x) % 4)
    j['asset']['extras'] = dict(packed=1); j['buffers'][0]['byteLength'] = len(out); t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
    open(f, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(out)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(out), 0x004E4942) + out); print(os.path.basename(f), f'{len(b) / 1e6:.1f} -> {os.path.getsize(f) / 1e6:.1f} MB')
info = {}
for f in glob.glob(W + '/info_*.json'): info.update(json.load(open(f)))
J = json.load(open(SHELF + '/index.json', encoding='utf8')); cats = J['categories']
for c, (zh, items) in ZH.items():
    cats.setdefault(c, dict(zh=zh, items={}))
    if c == 'nature': cats[c]['zh'] = zh
    for n, z in items.items():
        e = dict(zh=z, file=f'{c}/{n}.glb'); i = info[n]
        for s in ('mid', 'far'):
            if os.path.exists(f'{OUT}/{c}/{n}_{s}.glb'): e[s] = f'{c}/{n}_{s}.glb'
        e.update({k: i[k] for k in ('tris', 'tris_mid', 'tris_far', 'size') if i.get(k)}); e['parts'] = list(i.get('pivots') or {}); e.update({'pivots': i['pivots']} if i.get('pivots') else {}); cats[c]['items'][n] = e
for f in glob.glob(OUT + '/*/*.glb'): mend(f); shrink(f)
open(SHELF + '/index.json', 'w', encoding='utf8').write(json.dumps(J, ensure_ascii=False, indent=1) + '\n')
