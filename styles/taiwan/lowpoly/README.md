# taiwan/lowpoly

Low-poly scenery, sorted by folder. Most of it comes from the Yunlian Temple (雲蓮寺) web game; `street/`, `machines/` and `house_parts/` are made by `tools/`.

![all models of both Taiwan styles](../../docs/preview-taiwan.png)

| Folder | 分類 | What is in it |
|---|---|---|
| `nature/` | 植物石頭 | trees, bamboo, fern, flower pots, rock, tetrapod |
| `buildings/` | 建築攤位 | old-street house, ten shops, stalls, pavilion, huts |
| `shops/` | 店面建築 | one-storey shops that stand alone (drink stand, breakfast shop, coffee shop, two-storey fast food, open-front hot pot eatery, retail store), 7.2 × 5.6 m plot, origin in its middle, plinth down to y = -1; `sockets` says where stools, tables and scooters go; `tools/shops/` |
| `civic/` | 公共建築 | post office, bank, train station, metro entrance, police station, fire station; own emblems, no lettering; origin in the middle of the plot, plinth down to y = -1; `sockets` says where scooters and benches go; `tools/civic/` |
| `homes/` | 住宅 | townhouse, five-storey walk-up, 12-storey lift tower, three-sided courtyard house, two-storey sheet-metal house; whole buildings, origin in the middle of the plot, walls down to y = -1; `sockets` says where scooters go; `tools/homes/` |
| `temple/` | 廟宇 | columns, furnace, incense burner, stone lions, offering table, lighthouse |
| `lighting/` | 燈籠路燈 | lanterns, stone lanterns, lamp posts |
| `festival/` | 節慶 | dragon and lion dance, glove puppets, Christmas trees, snowman |
| `figures/` | 神像人像 | Maitreya, Kaizhang Shengwang, nine arhats, moai |
| `vehicles/` | 交通工具 | scooter, bicycle, boats, cable car cabin, hang glider, helicopter |
| `animals/` | 動物 | dolphin, hawk, tiger deity |
| `outdoor/` | 戶外家具 | bench, railing, tables, tent, telescope, basketball hoop |
| `handheld/` | 手持小物 | broom, umbrella, camera, helmet, street snacks |
| `street/`, `machines/` | 路邊設施、機具 | utility pole, wires, bus stop, cranes, wind turbine; `tools/street/build.py`, `tools/street/machines.py` |
| `construction/` | 蓋房子 | half-built steel high-rise floors to stack, site fence; `tools/street/site.py` |
| `house_parts/` | 房屋零件 | townhouse (透天厝) in pieces: arcade, shutters, walls, windows, air conditioners, tin roofs, water tanks; `tools/house/build.py` |
| `doors/` | 房門 | one wooden leaf, narrow and wide; origin at the hinge on the floor, the leaf runs along +x, same on both sides |
| `signs/` | 店招牌 | 16 shop signs with made-up names: a board over the arcade and a blade sign; placed like a townhouse (front wall z = 0, faces +z), 4.5 m wide. Lettering outlines from Noto Sans CJK TC Black (SIL OFL 1.1) |

## 房屋零件怎麼拼

- 一戶 4.5 公尺寬、12 公尺深，正面在 z = 0 朝 +z。由下往上：`arcade`＋`room`（高 3.6）→ 每層一個 `shell`（側牆、後牆）＋一個 `front_*`（正面），高 3.3 → `roof_flat` → 鐵皮、樓梯間、水塔
- `index.json` 的 `sockets` 寫哪裡可以裝什麼：`[x, y, z, 轉幾度]`，數字是相對這個零件的原點
- 名字是 `tint_1` 的節點由遊戲給顏色；有 `tint_texture` 的，可以再貼那張磁磚圖（一張等於 0.96 公尺見方，UV 的單位是公尺）
- 範例街：`tools/house/street.html`，拍照用 `tools/house/street.mjs`

## 改模型前先看：雲蓮寺正在用這些檔案

寺廟的畫面直接讀這裡。照下面做，改完換版本號就上線，不用重新部署寺廟（步驟見 [`docs/connect-a-game.md`](../../docs/connect-a-game.md)）。

- **可以改**：形狀細節、面數、顏色、貼圖、材質
- **不要改**：檔名、整體尺寸、原點（底部中心）、正面方向（+z）
- **會動或分開處理的零件，節點名稱要留著**（`<零件>_<數字>`，例如 `head_1`；同一零件可以有很多個節點）：

| 檔案 | 零件名 |
|---|---|
| `festival/lion_dance*` | `head`、`legA` 到 `legD`，其餘是 `body` |
| `festival/dragon_dance` | `head`、`segA`、`segB`、`tail`、`pearl`、`pole`。遊戲把 `segA`、`segB` 重複排成龍身，`pose` 只是展示用 |
| `festival/puppet_*` | `head`、`armL`、`armR`，其餘是 `body` |
| `vehicles/helicopter_on_pad` | `rotor`（會轉），其餘是 `body` |
| `vehicles/cablecar_cabin` | `glass`、`body` |
| `animals/hawk` | `wing`（會拍，另一邊由遊戲鏡射）、`body`。`pose` 只是展示用 |
| `temple/lotus_lamp` | `petals`：只取形狀，點亮和熄滅的顏色由遊戲決定 |
| `outdoor/tent*`、`folding_chair`、`handheld/snack_*` | `tint`：顏色由遊戲逐個指定 |
| `outdoor/basketball_hoop` | `frame`、`board`、`rim` |
| `outdoor/gift_box` | `body`、`ribbon`：顏色由遊戲逐個指定 |

- 名為 `clutter`（盆栽、板凳、神像石座）、`sign`（招牌字）、`light`（燈泡、燈室）、`flame` 的節點，遊戲用自己的，改了寺廟看不到
- 名字認不得的節點一律當成 `body`

- `index.json`: catalogue with Chinese name, file, triangle count, size in metres, and `mid` / `far` files where they exist. Paths are relative to this folder
- Units are metres, base at y = 0, front faces +z. `animals/dolphin` and `animals/hawk` have their origin at the body instead
- `<name>_mid.glb` and `<name>_far.glb` are lower-detail versions; the game switches at about 30 m and 80 m
- Colours are standard glTF, so they look right in Blender and in three.js with sRGB output. The copies inside the Yunlian Temple repo hold unconverted numbers; the game converts them when it loads
- Static, no animations. Original work: drawn by the game's code, or remodelled from it in Blender
- CC0 1.0, no credit needed
