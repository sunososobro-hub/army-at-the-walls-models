# 拆庫計畫：一個風格一個倉庫

狀態：方向已定（owner 2026-12-24），還沒拆。拆完一個，就在下面表格改狀態。

## 為什麼拆

jsDelivr 官方上限是每個 GitHub 倉庫 50 MB（一個 commit 所有檔案加起來）。這個庫 2026-12-24 已經 73 MB。現在還抓得到，但不保證。模型只會越來越多，所以分散到多個倉庫，每個各有自己的 50 MB。

## 怎麼拆

照**風格**拆，不照遊戲拆。照遊戲拆，共用的模型又要各放一份。

| 放哪裡 | 內容 | 大小 | 狀態 |
|---|---|---|---|
| `meshmoor`（這裡） | `base/`、`games/`、還沒搬走的風格、說明、總目錄 | 拆完三國約 36 MB | 使用中 |
| `meshmoor-three-kingdoms-lowpoly` | `styles/three-kingdoms-lowpoly/` | 21 MB | 先拆 |
| `meshmoor-three-kingdoms-realistic` | `styles/three-kingdoms-realistic/` | 16 MB | 先拆 |
| 其他風格 | 台灣低模、台灣寫實、現代寫實 | 共約 17 MB | 不急，這裡超過 40 MB 再拆最大的 |

- 新倉庫是公開的，根目錄就是該風格資料夾的內容，README 和授權一起帶過去。
- 每個遊戲的版本檔永遠留在這裡：`games/<遊戲>/version.json`。
- 單一倉庫到 40 MB 就要想下一步，不要等到 50。

## 地圖

- [`catalog.json`](../catalog.json) 是地圖：風格 → 哪個倉庫、哪個資料夾、哪一版。別人只要記得 meshmoor 這一個網址。
- **只有一層**：地圖直接指到放檔案的倉庫，不要指到另一張地圖。
- **接的時候查，玩的時候不查**：查到的倉庫和版本要寫進遊戲（我們自己的遊戲寫在版本檔）。地圖壞了或搬家，已經接好的遊戲不受影響。
- 改了模型或搬了倉庫：先推檔案，再跑 `python3 tools/catalog.py --update`，然後推 `catalog.json`。不加 `--update` 是檢查，會提醒哪個倉庫快滿。

## 一個倉庫怎麼擺

- 只放一種風格，裡面再分資料夾：人物、建築、道具、共用貼圖 `tex/`。
- **貼圖共用一份**，不要每個模型各包一份。寫實人物自己包貼圖約 3.5 MB，共用貼圖約 1 MB。
- 到 40 MB 就停，留空間給以後修改。滿了照種類開第二個，例如 `…-realistic-buildings`。
- 搬出去的風格要能獨立：不能再用相對路徑指到 `base/`，要用的貼圖一起帶走。（`modern-realistic` 目前會用到 `base/textures/skin/`，搬的時候要處理。）

## 版本檔格式

```json
{"ref":"<meshmoor 的 40 碼 commit>",
 "styles":{"three-kingdoms-lowpoly":{"repo":"sunososobro-hub/meshmoor-three-kingdoms-lowpoly","ref":"<那個倉庫的 40 碼 commit>"}}}
```

- `styles` 裡有的風格，去那個倉庫抓；沒寫的，照舊從這裡的 `styles/<風格>/` 抓。
- 沒有 `styles` 就跟現在完全一樣，所以舊版本檔不用改。
- `repo` 只接受 `sunososobro-hub/meshmoor` 開頭的名字，其他一律當作沒寫。
- 每個倉庫各自判斷能不能走 jsDelivr，不行就改 raw.githubusercontent.com，再不行用本機檔。

## 順序（不能顛倒）

1. 遊戲先看得懂 `styles`，並**上正式站**。
2. 建新倉庫，把檔案複製過去。這裡的先不刪。
3. 改該遊戲的版本檔，加上 `styles`，實測正常再繼續。
4. 所有用到這個風格的遊戲都換好，才從這裡的 `main` 刪掉。舊 commit 還在，鎖舊版本的遊戲不受影響。

## 哪些遊戲要改

| 遊戲 | 用到的風格 | 要不要改 |
|---|---|---|
| army-at-the-walls | 三國低模、三國寫實 | 要，第一個做 |
| cloudball | 沒有，只用 `base/` 和 `games/cloudball/` | 不用 |
| yunlian-temple | 台灣 | 台灣要拆的時候再改 |
