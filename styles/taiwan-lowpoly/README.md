# taiwan-lowpoly

159 low-poly models, sorted by folder: scenery from the Yunlian Temple (雲蓮寺) web game, and a 1940s harbour under air raid ([below](#港口空襲一九四〇年代)).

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
| `handheld/` | 手持小物 | broom, umbrella, camera, helmet, street snacks, suitcase, bundle, oil lamp |
| `ruins/` | 廢墟 | burnt shophouse, bombed warehouse, roof frame, broken wall, rubble, crater, torn-up paving |
| `harbor/` | 港口 | quay crane, quay wall, jetty, bollard, crates, oil drum |
| `wartime/` | 防空 | dugout, sandbags, searchlight, flak gun, siren, fire-water tank, falling bomb |
| `effects/` | 火與煙 | fire, smoke, explosion, light beam, falling-bomb shadow; all move |
| `people/` | 逃難百姓 | dock worker, mother with a baby, grandmother, air-raid warden; Idle, Walk, Run, Fear |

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

## 港口空襲（一九四〇年代）

![街上逃難](preview-harbor-raid.webp)
![碼頭全景](preview-harbor-top.webp)

全部零件都在上面的資料夾裡，由 [`tools/harbor/`](../../tools/harbor/) 的程式產生；改完跑 `python3 tools/harbor/build.py <名字>`。人物、建築都是原創，沒有軍徽、國徽和文字。年代細節憑一般印象做，沒有逐件考證。

- **會動的**（glTF 動作名）：火 `Burn`、煙 `Rise`、爆炸 `Burst`（播一次，1.8 秒，播完藏起來）、落彈影子 `Fall`（2 秒，播完就是落地）、起重機 `Swing`、探照燈 `Sweep`、轟炸機 `Spin`、煤油燈 `Burn`、人物 `Idle` `Walk` `Run` `Fear`
- **可以自己轉的節點**：`searchlight` 的 `yaw`、`head`（光柱 `effects/searchlight_beam` 掛在 `head` 底下）；`flak_gun` 的 `yaw`、`guns`；`quay_crane` 的 `turn`；`bomber_twin_hull` 的 `prop_1` 到 `prop_4`
- **原點**：船在水線、轟炸機和炸彈在中心、`quay_wall` 和 `pier_wood` 在走道面（往下 3 公尺）、其他在底部中心
- **拼接**：街屋左右每 4.9 公尺一間，`quay_wall` 每 6 公尺一段，`paving_broken` 每 2 公尺一塊；`bomb_shadow` 半徑 1 公尺，自己放大
- 火、煙、爆炸不吃光，要照亮四周得在旁邊放一盞燈
- 人物用 `styles/three-kingdoms-lowpoly` 的 15 根骨架和動作，臉和手也是改自那裡
