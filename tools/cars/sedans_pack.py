"""Last step of sedans.py: put our cars into index.json of the shelf (others' items stay).
  python3 tools/cars/sedans_pack.py <out folder> <work folder with info_*.json> <shelf folder, e.g. styles/modern/realistic>"""
import json, os, shutil, sys
OUT, W, SHELF = sys.argv[1:4]
ZH = dict(sedan_body='四門轎車車身', hatchback_body='五門掀背車車身', citycar_body='小型都會車車身', coupe_body='雙門跑車車身', sedan_90s_body='九〇年代老轎車車身', car_wheel_alloy='小客車輪子（鋁圈）', car_wheel_cap='小客車輪子（鐵圈加蓋）')
f = SHELF + '/index.json'; J = json.load(open(f, encoding='utf8')); C = J['categories'].setdefault('vehicles/cars', dict(zh='汽車', items={}))['items']; [J['categories'].get('vehicles', dict(items={}))['items'].pop(n, None) for n in ZH]; os.makedirs(SHELF + '/vehicles/cars', exist_ok=True)
for n, zh in ZH.items():
    p = f'{W}/info_{n}.json'
    if not os.path.exists(p): continue
    i = json.load(open(p))[n]; e = dict(zh=zh, file=f'vehicles/cars/{n}.glb', mid=f'vehicles/cars/{n}_mid.glb', far=f'vehicles/cars/{n}_far.glb', **{k: i[k] for k in ('tris', 'tris_mid', 'tris_far', 'size')}, parts=i.get('nodes', []))
    e.update({k: i[k] for k in ('pivots', 'wheels') if k in i}); C[n] = e
    for s in ('', '_mid', '_far'): shutil.copy(f'{OUT}/vehicles/cars/{n}{s}.glb', f'{SHELF}/vehicles/cars/')
open(f, 'w', encoding='utf8').write(json.dumps(J, ensure_ascii=False, indent=1) + '\n')
