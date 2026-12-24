# meshmoor 零件工廠

![零件樹：先分題材，再分低模或寫實，再分種類](docs/tree.svg)

**點開看有哪些零件**

<!-- tree:start -->
<details><summary><b>三國・低模</b>　41 個</summary>

- **人物**（27）：新兵：甲、頭、頭（不戴帽）、盔、隨身物、衣服、鞋；老兵：甲、頭、盔、隨身物、衣服、鞋；農夫：頭、隨身物、衣服、鞋；婦人：頭、衣服、鞋；老翁：頭、隨身物、衣服、鞋；老婦：頭、衣服、鞋
- **頭飾**（6）：腦後低髻、披頭散髮、頭頂髮髻、紅布幘、鐵盔紅纓、皮盔
- **動作**（5）：士兵基本動作、老翁、農夫、老婦、婦人
- **兵器**（2）：盾、刀
- **骨架**（1）：共用骨架

</details>
<details><summary><b>三國・寫實</b>　17 個</summary>

- **士兵**（5）：兩軍共用鐵甲兵、兩軍共用布衣兵、魏弩手（精細）、魏長矛兵、魏刀盾兵
- **百姓**（4）：老翁、農夫、老婦、婦人
- **植物石頭**（8）：高的帶穗枯草、一般枯草叢、矮草、倒伏、折斷的枯草、稀疏的枯莖、大石塊、扁石、碎石塊

</details>
<details><summary><b>台灣・低模</b>　114 個</summary>

- **植物石頭**（15）：竹子、榕樹、闊葉樹、杉樹、櫻花樹、庭院樹、蕨、大花盆、店面花盆、老街花盆、椰子樹、松樹、海岸岩石、消波塊、圓樹
- **建築攤位**（18）：雪地木屋、老街屋、鐵皮屋、小屋、夜市攤、涼亭、筆墨鋪、花店、花店（兩層）、雜貨行、金紙香燭店、古早味麵店、古早味麵店（兩層）、茶字招牌、甜點餅鋪、珍珠茶坊、珍珠茶坊（兩層）、老攤子
- **廟宇**（11）：紅柱、龍柱、元寶、三足香爐、金爐、燈塔、蓮花燈、供桌、屋頂寶塔、大石獅、小石獅
- **燈籠路燈**（11）：六角宮燈、港口路燈、聖誕路燈、節慶燈籠、河畔燈籠、圓燈籠、店面燈籠、老街燈籠、廟燈籠、石燈籠、大石燈籠
- **節慶**（9）：舞龍、舞獅、舞獅（紅頭）、布袋戲：長者、布袋戲：主角、布袋戲：對手、雪人、大聖誕樹、小聖誕樹
- **神像人像**（12）：羅漢：芭蕉、羅漢：托腮、羅漢：開掌、羅漢：挖耳、羅漢：伏虎、羅漢：舉缽、羅漢：托塔、羅漢：渡筏、羅漢：持杖掃帚、開漳聖王、彌勒佛、摩艾
- **交通工具**（9）：腳踏車、聖誕船、纜車車廂、小渡船、滑翔翼、直升機與停機坪、降落傘、機車、衝浪板
- **動物**（3）：海豚、老鷹、虎爺
- **戶外家具**（12）：籃球架、石腳長椅、椅子、禮物盒、野餐桌、石欄杆、紅板凳、衝浪板架、木桌、投幣望遠鏡、帳篷、大帳篷
- **手持小物**（14）：碗、紙箱、掃把、毛筆、相機（掛脖）、安全帽、罈子、杯裝點心、糖葫蘆、冰棒、紙包點心、烤香腸、茶簍（背）、紙傘

</details>
<details><summary><b>台灣・寫實</b>　11 個</summary>

- **廟宇**（11）：御路石、龍柱、龍柱・左旋、天公爐、金爐、蓮花座、屋脊雙龍、石燈、母石獅、公石獅、小石獅

</details>
<details><summary><b>現代・寫實</b>　4 個</summary>

- **運動員**（4）：重量級、一般、壯、瘦

</details>
<!-- tree:end -->

| 台灣 | 三國 |
|---|---|
| ![台灣低模](docs/preview-taiwan.png) | ![三國低模人物](docs/preview.png) |

**怎麼運作**：在這裡改模型 → 自動送到 R2 → 玩家下載。

| 我想要 | 看這裡 |
|---|---|
| 放新零件 | [分類規則](docs/tree-rules.md) |
| 讓遊戲用這些零件 | [接入說明](docs/connect-a-game.md) |
| 知道 R2 怎麼運作、做到哪了 | [R2 計畫](docs/r2-plan.md) |
| 查零件名、動作、限制 | [Model details](docs/models.md) |

<details><summary>In English: what this is, how to release and reuse</summary>

Shared 3D models and textures for our games. Every push to `main` is copied to Cloudflare R2, and the games are being moved to load from there. Folders still have their old names; the tree above is what they are being sorted into. Logos, team names, songs and Mixamo-derived animations never go in this repo; it is public.

### Release a model

1. Change the model and push to `main`. Note the full 40-character commit, and wait until the `r2` check on that commit is green.
2. In a second commit, put that commit in `games/<game>/version.json`: `{"ref":"<commit>"}`. Players get it in about 5 minutes.
3. Something wrong? Put the previous commit back.

Run `python3 tools/catalog.py --update` after adding or changing models, then push `catalog.json`. Never force-push: released games point at old commits.

### Use the models in another project

Pick a shelf in [`catalog.json`](catalog.json), copy its `ref` into your project and credit what `credit` says. Address: `https://cdn.jsdelivr.net/gh/sunososobro-hub/meshmoor@<ref>/<path>/<file>`. A commit never changes, so your project keeps looking the same.

`version.json` in the root is read only by an older live build of Army at the Walls. Leave it until that build is replaced.

</details>

## License

CC BY 4.0, credit "Army at the Walls by sunososobro-hub" (for `styles/taiwan-*`: "Yunlian Temple by sunososobro-hub"), except files marked CC0 in `base/README.md`, `styles/modern-realistic/README.md` and the `SOURCES*.json` files. For cloudball's grass and dirt textures credit "cloudball (https://github.com/sunososobro-hub/cloudball)".
