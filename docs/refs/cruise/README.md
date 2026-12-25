# 郵輪題材：設定圖與人物建模說明

設定圖由 owner 的 Gemini 產生（2026-12-25），全部原創，CC0。用在郵輪殭屍感染遊戲 `zero-passenger`。

| 圖 | 內容 | 模型 |
|---|---|---|
| `cabin` `dining` `theatre` `ship` | 26 個家具和船上物件 | 完成，`tools/cruise/shapes.py` |
<<<<<<< HEAD
| `guests` | 6 個乘客，上排正面、下排背面 | 還沒做 |
| `guests_zombie` | 同樣 6 人的殭屍版，位置跟 `guests` 完全一樣 | 還沒做 |
| `crew_and_hands` | 男女船員、滅火器、第一人稱的活人手和殭屍手 | 只有滅火器做了 |
=======
| `guests` | 6 個乘客，上排正面、下排背面 | 完成，`tools/cruise/people.py` |
| `guests_zombie` | 同樣 6 人的殭屍版，位置跟 `guests` 完全一樣 | 完成，同一支程式 |
| `heads` `heads_zombie` | 8 個人的頭部特寫，兩張位置一樣（乘客 1–6、男船員、女船員） | 貼在臉上用 |
| `crew_and_hands` | 男女船員、滅火器、第一人稱的活人手和殭屍手 | 完成；船員的殭屍版是把活人圖弄綠 |
>>>>>>> origin/main
| `mood` | 走廊氣氛 | 給燈光參考 |
| `liner_exterior` | 整艘船：側面、俯視、斜角 | 完成，`tools/cruise/ship.py` 的 `ocean_liner`（煙囪改成奶油色加黃銅環，避免像現有船公司） |
| `street` `crew_passage` `top_deck` | 室內大街、員工通道、頂樓甲板 | 完成，同一支程式 |
| `shopfront` `shop_windows` `skylight_floor` `balcony_wall` | 店面、櫥窗、天窗和地板、陽台牆 | 直接裁成貼圖，`tools/cruise/ship_textures.py` |

<<<<<<< HEAD
## 人物要做的（8 人＋2 雙手）

- 放 `styles/modern-realistic/characters/`：`guest_1` 到 `guest_6`（照圖由左到右）、`crew_man`、`crew_woman`，各有一個 `_zombie`；手是 `hands_human`、`hands_zombie`。
- 遊戲同時有 51 個人，也要跑手機：近版 8,000 個三角形以內，另做 `_mid`（約 2,500）和 `_far`（約 500）。
- 身體從 MakeHuman 的 `base.obj` 和 `targets/` 捏（CC0），不要從零做。衣服用它的 `helper-tights`、`helper-skirt` 往外長，輪廓對到設定圖。
- 正反面直接投影設定圖當貼圖；殭屍圖位置相同，同一組 UV 就能換皮。邊緣要先往外補色，不要吃到灰背景。
- `guests` 裡一張臉只有約 60 px 寬，近看會糊：先請 Gemini 補「同樣這些人的頭部特寫」，正常版和殭屍版各一張，再貼臉。
- 殭屍皮膚要比設定圖更灰綠，眼睛用會發光的黃色材質，遠看和背影都要一眼分得出來。船員沒有殭屍圖，照乘客的樣子弄髒。
- 骨架用 `three-kingdoms-realistic/civ_*.glb` 那副 15 根的，`Idle`、`Walk`、`Run`、`Fear` 直接能用。另外做殭屍的走路、撲咬、倒地爬起來。
=======
## 人物（8 人＋2 雙手，已完成）

- 放 `styles/modern/realistic/characters/`：`guest_1` 到 `guest_6`（照圖由左到右）、`crew_man`、`crew_woman`，各有一個 `_zombie`（身體形狀完全一樣，只有皮不同，所以遠版共用活人的 `_mid`、`_far`）；手是 `hands_human`、`hands_zombie`。
- 遊戲同時有 51 個人，也要跑手機：近版 8,000 個三角形以內，另有 `_mid`（約 2,500）和 `_far`（約 800）。
- 身體從 MakeHuman 的 `base.obj` 和 `targets/` 捏（CC0），不要從零做。衣服用它的 `helper-tights`、`helper-skirt` 往外長，輪廓對到設定圖。
- 正反面直接投影設定圖當貼圖；殭屍圖位置相同，同一組 UV 就能換皮。邊緣要先往外補色，不要吃到灰背景。
- `guests` 裡一張臉只有約 60 px 寬，近看會糊：所以臉用 `heads`、`heads_zombie` 貼。
- 殭屍皮膚要比設定圖更灰綠，眼睛用會發光的黃色材質，遠看和背影都要一眼分得出來。船員沒有殭屍圖，照乘客的樣子弄髒。
- 骨架用 `three-kingdoms/realistic/characters/civ_*.glb` 那副 15 根的，`Idle`、`Walk`、`Run`、`Fear` 直接能用。殭屍的 `ZIdle`、`ZWalk`、`ZBite` 和倒地爬起來 `Turn`（2.6 秒）一起放在 `characters/people_clips.glb`，8 個人共用。
>>>>>>> origin/main
- 零號病人不做專屬造型，不然連線一開場就穿幫。
