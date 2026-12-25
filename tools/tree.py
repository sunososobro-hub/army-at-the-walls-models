"""Draw the parts tree for the front page: docs/tree.svg, and the fold-out lists in README.md between the tree markers.
Run by `python3 tools/catalog.py --update`. Counts and names come from the files; only folders without an index.json are named here."""
import json, os, re
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
ZH = {'recruit': '新兵', 'veteran': '老兵', 'farmer': '農夫', 'woman': '婦人', 'elder': '老翁', 'grandmother': '老婦', 'basic': '士兵基本動作',
      'head': '頭', 'head_bare': '頭（不戴帽）', 'outfit': '衣服', 'shoes': '鞋', 'items': '隨身物', 'armor': '甲', 'helmet': '盔',
      'hair_bun': '腦後低髻', 'hair_loose': '披頭散髮', 'hair_topknot': '頭頂髮髻', 'helmet_cloth': '紅布幘', 'helmet_iron': '鐵盔紅纓', 'helmet_leather': '皮盔',
      'sword': '刀', 'shield': '盾', 'rig': '共用骨架', 'wei_spear': '魏長矛兵', 'wei_sword': '魏刀盾兵', 'hero_xbow': '魏弩手（精細）', 'army_armor': '兩軍共用鐵甲兵', 'army_cloth': '兩軍共用布衣兵',
      'civ_farmer': '農夫', 'civ_woman': '婦人', 'civ_elder': '老翁', 'civ_grandmother': '老婦',
      'athlete_slim': '瘦', 'athlete_normal': '一般', 'athlete_power': '壯', 'athlete_heavy': '重量級', 'ground': '地面', 'surface': '表面', 'skin': '皮膚'}
ZH.update({'arrow': '箭', 'arrow_near': '箭（近看）', 'bridge_deck_23': '橋板', 'bridge_rail_23': '橋欄', 'fp_forearm': '前臂', 'fp_hand': '手', 'horse_body': '馬身', 'horse_leg': '馬腿', 'ladder': '梯子',
           'ladder_cart': '雲梯車', 'mantlet': '櫓（大盾）', 'millstone': '石磨', 'ram_beam': '撞木', 'ram_near': '衝車', 'roof_gable': '兩坡屋頂', 'roof_hip': '四坡屋頂', 'screen': '木幔', 'tent': '帳篷', 'tree': '樹', 'war_drum': '戰鼓', 'wheel_55': '車輪', 'crossbow': '弩'})
TEAM, HOLD = ['魏', '蜀', '百姓'], ['弩', '弓', '矛', '石', '刀盾', '空手']

def zh(f):
    n = os.path.splitext(f)[0]; m = re.fullmatch(r'soldier_t(\d)_w(\d)(?:_v(\d))?', n); c = re.fullmatch(r'corpse_(\d)_t(\d)', n)
    if m: return TEAM[int(m[1])] + '・' + HOLD[int(m[2])] + (f'（款{int(m[3]) + 1}）' if m[3] else '')
    if c: return f'{TEAM[int(c[2])]}・倒地 {int(c[1]) + 1}'
    return ZH.get(n, n)
LOD = re.compile(r'_(mid|far)\.glb$')

def parts(folder, want=lambda f: True, ext=('.glb',)):
    d = P(folder)
    return [zh(f) for f in sorted(os.listdir(d)) if f.endswith(ext) and not LOD.search(f) and want(f)] if os.path.isdir(d) else []

# the shelves: (id, theme, style, folder). A shelf with an index.json is read from it, otherwise from its folders
SHELVES = [('three-kingdoms-lowpoly', '三國', '低模'), ('three-kingdoms-realistic', '三國', '寫實'), ('taiwan-lowpoly', '台灣', '低模'), ('taiwan-realistic', '台灣', '寫實'), ('modern-lowpoly', '現代', '低模'), ('modern-realistic', '現代', '寫實')]
KIND = {'characters': '人物', 'athletes': '運動員', 'headwear': '頭飾', 'weapons': '兵器', 'siege': '攻城器械', 'camp': '營地', 'animals': '動物', 'buildings': '建築', 'nature': '植物石頭', 'crowd': '遠景士兵', 'anims': '動作', 'fallen': '倒地的人', 'soldiers': '士兵', 'civilians': '百姓', 'first_person': '第一人稱的手', 'assembled': '組好的樣子'}
EXTRA = {'assembled', 'anims'}          # shown, but not counted as parts: whole figures made of other parts, and motions
place = lambda i: 'styles/' + '/'.join(i.rsplit('-', 1))

def kinds(i):
    """[(kind, [(name, file), ...], counted)] of a shelf, in tree order"""
    d = place(i); out = []; seen = set()
    if os.path.exists(P(d, 'index.json')):
        for c in json.load(open(P(d, 'index.json'), encoding='utf8'))['categories'].values():
            its = [(x['zh'], f"{d}/{x['file']}") for x in c['items'].values()]; seen |= {f for _, f in its}; out.append([c['zh'], its, True])
    for r, ds, fs in os.walk(P(d)):
        ds.sort(); rel = os.path.relpath(r, ROOT).replace(os.sep, '/'); k = rel[len(d) + 1:].split('/')
        far = k[-1] == 'assembled'; names = [f for f in sorted(fs) if f.endswith('.glb') and not f.endswith('_clips.glb') and (f.endswith('_mid.glb') if far else not LOD.search(f) or os.path.dirname(rel) + '/' + LOD.sub('.glb', f) not in seen and LOD.sub('.glb', f) not in fs)]
        its = [(zh(f.replace('_mid.glb', '.glb').lower()) if far else zh(f), f'{rel}/{f}') for f in names if f'{rel}/{f}' not in seen]
        if its and k[0]: out.append([KIND.get(k[-1], zh(k[-1] + '.glb')), its, k[-1] not in EXTRA])
    order = list(KIND.values()); n = sum(k in dict.fromkeys(c['zh'] for c in json.load(open(P(d, 'index.json'), encoding='utf8'))['categories'].values()) for k, _, _ in out) if os.path.exists(P(d, 'index.json')) else 0
    return out[:n] + sorted(out[n:], key=lambda x: order.index(x[0]) if x[0] in order else .5)

def tree():
    tex = [(zh(d), parts('base/textures/' + d, ext=('.jpg', '.png', '.webp'))) for d in sorted(os.listdir(P('base/textures')))]
<<<<<<< HEAD
    return [('全部共用', '貼圖', [('', tex)]), ('三國', '個', [('低模', low3), ('寫實', real3)]),
            ('台灣', '個', [('低模', indexed('styles/taiwan-lowpoly')), ('寫實', indexed('styles/taiwan-realistic'))]),
            ('現代', '個', [('低模', []), ('寫實', [('運動員', parts('styles/modern-realistic'))] + indexed('styles/modern-realistic'))])]
=======
    out = [('全部共用', '貼圖', [('', tex)])]
    for i, theme, style in SHELVES:
        ks = {}
        for k, its, counted in kinds(i):
            if counted: ks[k] = ks.get(k, 0) + len(its)
        row = (style, [(k, [], n) for k, n in ks.items()])
        if out[-1][0] == theme: out[-1][2].append(row)
        else: out.append((theme, '個', [row]))
    return out
>>>>>>> origin/main

size = lambda k: k[2] if len(k) > 2 else len(k[1])
total = lambda kinds: sum(map(size, kinds))

def svg(T):
    W, COL, GAP, TOP, ROW, X0 = 1200, 150, 12, 190, 40, 20
    cols = [(t, s, k) for t, _, st in T for s, k in st]; X = [X0 + i * (COL + GAP) + (i > 0) * 10 for i in range(len(cols))]
    H = TOP + 74 + max(len(k) for _, _, k in cols) * ROW + 20; W = X[-1] + COL + X0; o = []
    box = lambda x, y, w, h, f, extra='': o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{f}" {extra}/>')
    text = lambda x, y, s, c, size=18, w=500, a='start': o.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" font-weight="{w}" text-anchor="{a}">{escape(str(s))}</text>')
    line = lambda d: o.append(f'<path d="{d}" fill="none" stroke="#12231c" stroke-width="2"/>')
    models = sum(total(k) for t, u, st in T if u == '個' for _, k in st); mid = W // 2
    box(mid - 190, 14, 380, 46, '#12231c'); text(mid, 44, f'meshmoor 零件工廠：{models} 個模型', '#fff', 19, 700, 'middle'); i = 0; centers = []
    for t, unit, st in T:
        x, w = X[i], X[i + len(st) - 1] + COL - X[i]; cx = x + w / 2; centers.append(cx); n = sum(total(k) for _, k in st); base = unit != '個'
        box(x, 100, w, 62, '#ffcf3f' if base else '#35307a'); c = '#241b00' if base else '#fff'; text(cx, 127, t, c, 20, 800, 'middle'); text(cx, 150, f'{n} 張貼圖' if base else f'{n} 個', c, 15, 400, 'middle')
        if len(st) > 1:
            line(f'M{cx} 162V176M{X[i] + COL / 2} {TOP}V176H{X[i + len(st) - 1] + COL / 2}V{TOP}')
        for s, kinds in st:
            x = X[i]; y = TOP + 62
            if s and kinds: box(x, TOP, COL, 54, '#0b7a4b'); text(x + 12, TOP + 24, s, '#fff', 17, 800); text(x + 12, TOP + 44, f'{total(kinds)} 個', '#fff', 15, 400)
            elif s: box(x, TOP, COL, 54, '#fff', 'stroke="#0b7a4b" stroke-width="2" stroke-dasharray="6 5"'); text(x + 12, TOP + 24, s, '#12231c', 17, 800); text(x + 12, TOP + 44, '還沒有', '#12231c', 15, 400)
            else: y = TOP - 16
            for j, k in enumerate(kinds):
                yy = y + j * ROW; line(f'M{x + 8} {yy - 8 if j == 0 else yy - ROW + 17}V{yy + 17}H{x + 20}')
                box(x + 20, yy, COL - 20, 34, '#fff', f'stroke="{"#0b7a4b" if s else "#d9a400"}" stroke-width="2"'); text(x + 29, yy + 23, k[0], '#12231c', 15); text(x + COL - 9, yy + 23, size(k), '#12231c', 15, 800, 'end')
            i += 1
    line(f'M{mid} 60V80M{centers[0]} 100V80H{centers[-1]}V100' + ''.join(f'M{c} 80V100' for c in centers[1:-1]))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="\'Noto Sans TC\',\'PingFang TC\',\'Microsoft JhengHei\',sans-serif"><title>meshmoor 零件樹</title><rect width="{W}" height="{H}" fill="#fff"/>{"".join(o)}</svg>\n'

def lists():
    """one fold-out per shelf with its photo (docs/shots, made by tools/shots.mjs)"""
    count = lambda S: sum(len(k[1]) for k in S['kinds'] if k[0] != '組好的樣子')
    return '\n'.join(f"<details{' open' if i == 0 else ''}><summary><b>{S['title']}</b>　{count(S)} 個</summary><br>\n\n![{S['title']}的模型照片](docs/shots/{S['id']}.webp)\n\n</details>" for i, S in enumerate(shelves()) if os.path.exists(P('docs/shots', S['id'] + '.webp')))

def shelves():
    """every model with its file, for tools/shots.mjs: [{id, title, kinds: [[kind, [[name, file], ...]], ...]}]"""
<<<<<<< HEAD
    L, R, A, C = 'styles/three-kingdoms-lowpoly', 'styles/three-kingdoms-realistic', 'games/army-at-the-walls', 'games/cloudball'
    ls = lambda d, want=lambda f: True: [[zh(f), f'{d}/{f}'] for f in sorted(os.listdir(P(d))) if f.endswith('.glb') and not LOD.search(f) and want(f)]
    idx = lambda d: [[c['zh'], [[i['zh'], f"{d}/{i['file']}"] for i in c['items'].values()]] for c in json.load(open(P(d, 'index.json'), encoding='utf8'))['categories'].values()]
    out = [('taiwan-lowpoly', '台灣・低模', idx('styles/taiwan-lowpoly')), ('taiwan-realistic', '台灣・寫實', idx('styles/taiwan-realistic')),
           ('three-kingdoms-lowpoly', '三國・低模', [['組好的樣子', [[zh(n.lower()), f'{L}/lod/{n}_mid.glb'] for n in ('Recruit', 'Veteran', 'Farmer', 'Woman', 'Elder', 'Grandmother')]]]
            + [[zh(d), ls(f'{L}/parts/{d}')] for d in ZH if os.path.isdir(P(L, 'parts', d))] + [['頭飾', ls(L + '/parts/common')], ['兵器', ls(L + '/weapons')]]),
           ('three-kingdoms-realistic', '三國・寫實', [['士兵', ls(R, lambda f: not f.startswith('civ_'))], ['百姓', ls(R, lambda f: f.startswith('civ_'))]]),
           ('modern-realistic', '現代・寫實', [['運動員', ls('styles/modern-realistic')]] + idx('styles/modern-realistic'))]
    if os.path.isdir(P(A, 'mods')): out.append(('siege', '還沒歸位：攻城', [['攻城', ls(A + '/mods') + ls(A + '/weapons')]]))
    if os.path.isdir(P(C, 'shapes')): out.append(('baseball', '還沒歸位：棒球', [['棒球', [[i['name_zh'], f"{C}/{i['file']}"] for i in json.load(open(P(C, 'index.json'), encoding='utf8'))['models']]]]))
    return [dict(id=a, title=b, kinds=c) for a, b, c in out]
=======
    return [dict(id=i, title=f'{a}・{b}', kinds=[[k, its] for k, its, _ in kinds(i) if k != '動作']) for i, a, b in SHELVES]
>>>>>>> origin/main

def main():
    T = tree(); open(P('docs/tree.svg'), 'w', encoding='utf8').write(svg(T))
    s = open(P('README.md'), encoding='utf8').read(); a, b = '<!-- tree:start -->', '<!-- tree:end -->'
    if a in s: s = s[:s.index(a) + len(a)] + '\n' + lists() + '\n' + s[s.index(b):]; open(P('README.md'), 'w', encoding='utf8').write(s)

if __name__ == '__main__': main()
