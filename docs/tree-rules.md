# 分類規則：零件樹

這裡是零件工廠。零件照「它是什麼」分，不照「哪個遊戲在用」分。

**節點（node）＝資料夾，葉子（leaf）＝一個零件。**

## 每一層只回答一個問題

| 層 | 問題 | 可以填什麼 | 誰能新增 |
|---|---|---|---|
| 1 | 誰能用？ | `base`（不分題材、不分畫風）、`styles` | 固定，不能加 |
| 2 | 什麼題材？ | `three-kingdoms`、`taiwan`、`modern` | 先問 owner |
| 3 | 什麼畫風？ | `lowpoly`、`realistic` | 固定，不能加 |
| 4 | 是什麼東西？ | `characters`、`buildings`、`nature`、`weapons`、`vehicles`… | 自己決定，先看有沒有現成的 |
| 5 | 哪一種？（可以不要） | `characters/recruit`、`buildings/shops`… | 自己決定 |

`base` 沒有第 2、3 層，直接從第 4 層開始，例如 `base/textures/ground/`。

## 節點

1. 一個節點底下，**只放子節點，或只放零件，不要混放**。`README.md`、`index.json`、`manifest.json` 和共用貼圖 `tex/` 不算。
2. 零件只放在第 4 層或第 5 層。
3. 一個節點**超過 20 個零件就再往下分**；分出來不到 3 個的，先不要另開。
4. 最深到第 5 層。還想再分，多半是第 4 層分得不對。

## 葉子

5. 一個零件算一片葉子：主檔，加上遠看用的 `<名>_mid.glb`、`<名>_far.glb`。數素材時只算一個。
6. **一個零件只放一個地方。** 兩邊都說得通時，選「它是什麼」：廟裡的燈籠放 `lighting`，不放 `temple`。
7. 只差顏色不要另存一個檔，放白底版讓遊戲染色。
8. 能拆就拆：頭、盔、甲分開放，遊戲自己組。真的要整件的，跟零件放同一類，名字寫清楚。

## 名字

9. 資料夾和檔名用英文小寫，單字用 `_` 或 `-` 接。中文名寫在該層的 `index.json`。
10. 名字裡不要有遊戲名、版本號、日期、作者。
11. 檔名、原點、方向、零件名定了就不改。要大改就用新檔名。

## 新零件放哪裡

1. 每個題材、每種畫風都能用？→ `base/`
2. 不是 → 選題材 → 選畫風 → 選種類。
3. 沒有合適的題材 → 停下來問 owner，附一個建議名字。
4. 只有一個遊戲會用到？**還是照上面放**。不是零件的東西（遊戲設定、版本檔、遊戲專用打包檔）放遊戲自己的倉庫。

## 搬動

- 遊戲看得懂新位置並上了正式站，才能搬。做法和順序看 [`r2-plan.md`](r2-plan.md)。
- 搬完跑 `python3 tools/catalog.py --update`。

## 現在還沒照規則的地方

資料夾還沒搬，**搬之前新檔先放現在的舊位置**，不要自己先開新路徑，遊戲會找不到。

| 現在 | 要變成 |
|---|---|
| `styles/three-kingdoms-lowpoly/` | `styles/three-kingdoms/lowpoly/`；`parts/`→`characters/`、頭飾→`headwear/`、`rig.glb`→`anims/` |
| `styles/three-kingdoms-realistic/` | `styles/three-kingdoms/realistic/characters/`；`nature/`→`realistic/nature/` |
| `styles/taiwan-lowpoly/`、`taiwan-realistic/` | `styles/taiwan/lowpoly/`、`realistic/`，裡面的分類不變 |
| `styles/modern-realistic/` | `styles/modern/realistic/characters/` |
| `games/army-at-the-walls/` 的模型 | `styles/three-kingdoms/lowpoly/` 各分類 |
| `games/cloudball/shapes/` | `styles/modern/lowpoly/` 各分類 |
