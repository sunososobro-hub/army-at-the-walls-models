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
zh = lambda f: ZH.get(os.path.splitext(f)[0], os.path.splitext(f)[0])
LOD = re.compile(r'_(mid|far)\.glb$')

def parts(folder, want=lambda f: True, ext=('.glb',)):
    d = P(folder)
    return [zh(f) for f in sorted(os.listdir(d)) if f.endswith(ext) and not LOD.search(f) and want(f)] if os.path.isdir(d) else []

def indexed(folder):
    return [(c['zh'], [i['zh'] for i in c['items'].values()]) for c in json.load(open(P(folder, 'index.json'), encoding='utf8'))['categories'].values()]

def tree():
    L, R = 'styles/three-kingdoms-lowpoly', 'styles/three-kingdoms-realistic'
    people = [f'{zh(d)}：{"、".join(parts(f"{L}/parts/{d}"))}' for d in ZH if d != 'common' and os.path.isdir(P(L, 'parts', d))]
    n_people = sum(len(parts(f'{L}/parts/{d}')) for d in ZH if os.path.isdir(P(L, 'parts', d)))
    low3 = [('人物', people, n_people), ('頭飾', parts(L + '/parts/common')), ('動作', parts(L + '/anims')), ('兵器', parts(L + '/weapons')), ('骨架', parts(L))]
    real3 = [('士兵', parts(R, lambda f: not f.startswith('civ_'))), ('百姓', parts(R, lambda f: f.startswith('civ_'))),
             ('植物石頭', [i['zh'] for i in json.load(open(P(R, 'nature/index.json'), encoding='utf8'))['items'].values()])]
    tex = [(zh(d), parts('base/textures/' + d, ext=('.jpg', '.png', '.webp'))) for d in sorted(os.listdir(P('base/textures')))]
    return [('全部共用', '貼圖', [('', tex)]), ('三國', '個', [('低模', low3), ('寫實', real3)]),
            ('台灣', '個', [('低模', indexed('styles/taiwan-lowpoly')), ('寫實', indexed('styles/taiwan-realistic'))]),
            ('現代', '個', [('低模', []), ('寫實', [('運動員', parts('styles/modern-realistic'))])])]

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

def lists(T):
    out = []
    for t, unit, st in T:
        for s, kinds in st:
            if not kinds or not s: continue
            out.append(f'<details><summary><b>{t}・{s}</b>　{total(kinds)} 個</summary>\n\n' + '\n'.join(f'- **{k[0]}**（{size(k)}）：{("；" if len(k) > 2 else "、").join(k[1])}' for k in kinds) + '\n\n</details>')
    return '\n'.join(out)

def main():
    T = tree(); open(P('docs/tree.svg'), 'w', encoding='utf8').write(svg(T))
    s = open(P('README.md'), encoding='utf8').read(); a, b = '<!-- tree:start -->', '<!-- tree:end -->'
    if a in s: s = s[:s.index(a) + len(a)] + '\n' + lists(T) + '\n' + s[s.index(b):]; open(P('README.md'), 'w', encoding='utf8').write(s)

if __name__ == '__main__': main()
