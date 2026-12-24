"""Build the set: python3 tools/harbor/build.py [name ...]
Files go to styles/taiwan-lowpoly/<kind>/ and the list in its index.json is refreshed."""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import places as P, things as T
OUT = os.path.join(HERE, '../../styles/taiwan-lowpoly')
KINDS = {'ruins': '廢墟', 'harbor': '港口', 'wartime': '防空', 'effects': '火與煙', 'people': '逃難百姓'}
L = 3   # near, mid and far
SET = {'buildings': [('shophouse_arcade', '騎樓街屋', P.shophouse, L), ('warehouse_brick', '磚造倉庫', P.warehouse, L)],
 'ruins': [('shophouse_arcade_ruin', '燒毀的騎樓街屋', lambda l: P.shophouse(l, True), L), ('warehouse_brick_ruin', '炸毀的倉庫', lambda l: P.warehouse(l, True), L), ('timber_frame_burnt', '燒剩的木屋架', P.timber_frame_burnt, 1),
           ('wall_brick_broken', '斷牆', P.wall_brick_broken, 1), ('rubble_pile_brick', '碎磚堆', P.rubble_pile_brick, 1), ('rubble_beams', '焦木堆', P.rubble_beams, 1), ('bomb_crater', '彈坑', P.bomb_crater, 1), ('paving_broken', '破石板路', P.paving_broken, 1)],
 'harbor': [('quay_crane', '碼頭起重機', P.quay_crane, L), ('quay_wall', '石砌碼頭', P.quay_wall, 1), ('pier_wood', '木棧橋', P.pier_wood, 1), ('bollard', '繫船柱', P.bollard, 1), ('crate_wood', '木箱', P.crate_wood, 1), ('crate_stack', '貨堆', P.crate_stack, 1), ('oil_drum', '油桶', P.oil_drum, 1)],
 'wartime': [('shelter_entrance', '防空壕入口', P.shelter_entrance, 1), ('sandbag_wall', '沙包牆', P.sandbag_wall, 1), ('searchlight', '探照燈', P.searchlight, 1), ('flak_gun', '高射機砲', P.flak_gun, 1), ('siren_post', '警報器', P.siren_post, 1), ('water_tank_fire', '防火水槽', P.water_tank_fire, 1), ('bomb_falling', '落下的炸彈', P.bomb_falling, 1)],
 'outdoor': [('utility_pole', '木電線桿', T.utility_pole, 2), ('utility_pole_broken', '折斷的電線桿', lambda l: T.utility_pole(l, True), 1)],
 'vehicles': [('cargo_ship_steam', '蒸汽貨輪', T.cargo_ship, L), ('cargo_ship_sunk', '沉沒的貨輪', lambda l: T.cargo_ship(l, True), 2), ('sampan', '舢舨', T.sampan, 1), ('bomber_twin_hull', '雙身轟炸機', T.bomber_twin_hull, 2), ('truck_old', '老卡車', T.truck_old, 1), ('handcart_loaded', '逃難手推車', T.handcart, 1)],
 'handheld': [('suitcase', '皮箱', T.suitcase, 1), ('cloth_bundle', '包袱', T.cloth_bundle, 1), ('kerosene_lamp', '煤油燈', T.kerosene_lamp, 1)],
 'effects': [('fire_small', '小火', T.fire_small, 1), ('fire_large', '大火', T.fire_large, 1), ('smoke_column', '濃煙', T.smoke_column, 1), ('explosion', '爆炸', T.explosion, 1), ('searchlight_beam', '探照燈光柱', T.searchlight_beam, 1), ('bomb_shadow', '落彈影子', T.bomb_shadow, 1)]}

def main(want):
    f = os.path.join(OUT, 'index.json'); idx = json.load(open(f, encoding='utf8')); bad = [w for w in want if w not in [n for s in SET.values() for n, *_ in s] and w != 'people']
    if bad: sys.exit(f'unknown: {bad}')
    for kind, items in SET.items():
        os.makedirs(os.path.join(OUT, kind), exist_ok=True)
        for name, zh, make, lods in items:
            if want and name not in want: continue
            e = {'zh': zh}; t = time.time()
            for l in range(lods):
                m = make(l); rel = f'{kind}/{name}{("", "_mid", "_far")[l]}.glb'; n, lo, hi = m.save(os.path.join(OUT, rel))
                if l == 0: e.update(file=rel, tris=n, size=[round(float(v), 2) for v in hi - lo]); e.update({'clips': list(m.clips)} if m.clips else {})
                else: e[('', 'mid', 'far')[l]] = rel
                print(f'{rel}: {n} tris, {os.path.getsize(os.path.join(OUT, rel)) // 1024} KB, {np.round(lo, 2)} {np.round(hi, 2)}', flush=True)
            idx['categories'].setdefault(kind, {'zh': KINDS.get(kind, kind), 'items': {}})['items'][name] = e
    if 'people' in want or not want and os.path.exists(os.path.join(HERE, 'people.py')):
        import people; os.makedirs(os.path.join(OUT, 'people'), exist_ok=True); idx['categories'].setdefault('people', {'zh': KINDS['people'], 'items': {}})['items'].update(people.build(OUT))
    open(f, 'w', encoding='utf8').write(json.dumps(idx, ensure_ascii=False, indent=1) + '\n')
if __name__ == '__main__': main(sys.argv[1:])
