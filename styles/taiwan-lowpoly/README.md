# taiwan-lowpoly

114 low-poly scenery models from the Yunlian Temple (雲蓮寺) web game, sorted by folder.

![all models of both Taiwan styles](../../docs/preview-taiwan.png)

| Folder | 分類 | What is in it |
|---|---|---|
| `nature/` | 植物石頭 | trees, bamboo, fern, flower pots, rock, tetrapod |
| `buildings/` | 建築攤位 | old-street house, ten shops, stalls, pavilion, huts |
| `temple/` | 廟宇 | columns, furnace, incense burner, stone lions, offering table, lighthouse |
| `lighting/` | 燈籠路燈 | lanterns, stone lanterns, lamp posts |
| `festival/` | 節慶 | dragon and lion dance, glove puppets, Christmas trees, snowman |
| `figures/` | 神像人像 | Maitreya, Kaizhang Shengwang, nine arhats, moai |
| `vehicles/` | 交通工具 | scooter, bicycle, boats, cable car cabin, hang glider, helicopter |
| `animals/` | 動物 | dolphin, hawk, tiger deity |
| `outdoor/` | 戶外家具 | bench, railing, tables, tent, telescope, basketball hoop |
| `handheld/` | 手持小物 | broom, umbrella, camera, helmet, street snacks |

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
- CC BY 4.0, credit "Yunlian Temple by sunososobro-hub"
