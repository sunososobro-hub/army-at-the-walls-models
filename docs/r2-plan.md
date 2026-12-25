# 工廠和門市：meshmoor 與 Cloudflare R2

目前做到哪裡，看最下面的「進度」。取代作廢的 [`split-plan.md`](split-plan.md)。

## 分工

- **meshmoor＝工廠**：原稿、舊版本、庫存表、說明。改模型只改這裡。它不是路由，玩家下載不經過它。
- **R2＝門市**：給遊戲下載的成品。`main` 一更新就自動上傳，不要手動改。
- Google 雲端硬碟只備份大檔原稿，不給遊戲下載。

不直接改 R2，因為 R2 沒有歷史：蓋掉就救不回來，幾個視窗同時改也不會有人被擋下來。

## 遊戲抓檔順序

R2 → 遊戲內建。只維護這一套（owner 2026-12-24：不要維持兩套）。R2 抓不到就用內建模型，畫面不能壞。

已上線的舊版遊戲還在用 jsDelivr 和 GitHub，所以**各遊戲的新版都上正式站之前，這個倉庫要維持公開**。

版本檔目前在：`https://raw.githubusercontent.com/sunososobro-hub/meshmoor/main/games/<遊戲>/version.json`，內容照舊是 `{"ref":"<40 碼 commit>"}`。退回舊版＝把 `ref` 換回去。推上 `main` 後約一分半，會自動複製到 `v/<遊戲>/version.json`，**遊戲讀 R2 那份**，不用連 GitHub。

## R2 裡面長怎樣

網址開頭：`https://models.jovenven.com/`

| 檔名 | 內容 |
|---|---|
| `r/<commit>.json` | 這個 commit 的清單：`{"ref":"…","files":{"styles/…/a.glb":"<git blob sha>.glb"}}` |
| `o/<git blob sha>.<副檔名>` | 檔案本體 |
| `v/<遊戲>/version.json`、`config.json` | 正式站現在用哪一版、遊戲設定。會被新的蓋掉，瀏覽器最多記 1 分鐘 |
| `v/main.json` | 最新 commit 的清單，給測試站用 |

- 每個 commit 各有一張清單。檔案用內容命名，所以沒變的檔只存一份。2026-12-24 全部 44 個 commit 合起來約 90 MB。
- 沒變的檔網址也不變，換版本時玩家只重新下載有改的檔。
- 清單只收 `base/`、`styles/`、`games/` 這類資料夾，不收 `docs/`、`tools/` 和根目錄的檔。
- `r/` 和 `o/` 只會新增，不會改也不會刪。已上線的版本不會消失。
- **手機版小檔**：大貼圖另有一份一半大小的，放在 `phone/`，清單裡叫 `<路徑>@phone`。遊戲在手機上先找這個名字，沒有再用原本的。原檔改過後跑 `python3 tools/phone.py`；忘了跑也不會壞，過期的小檔不會進清單，手機就拿大檔。
- **搬資料夾**：在 `tools/r2/moved.json` 加一行「新位置, 舊位置」，之後的清單就同時有新舊兩種名字，走 R2 的遊戲不用改、不用重新部署。`python3 tools/r2/upload.py --list <commit>` 印出一個 commit 的清單。

## 遊戲怎麼接

1. 先讀 `v/<遊戲>/version.json` 拿到 `ref`，再抓 `r/<ref>.json`。測試站改讀 `v/main.json`，一次拿到最新清單。抓不到（沒開、逾時、還沒傳完）就整批用遊戲內建的模型。
2. 參考做法：army-at-the-walls 的 `MODLIB`（`game/index.html`）。程式裡照樣用「看得懂的網址」`https://models.jovenven.com/<ref>/<路徑>`，在 three.js 的 `LoadingManager.setURLModifier` 一個地方換成 `o/…`。

```js
const R2 = 'https://models.jovenven.com/';
// files = r/<ref>.json 的 files
manager.setURLModifier(u => {
  if (!u.startsWith(R2 + ref + '/')) return u;
  const f = files[decodeURIComponent(new URL(u).pathname.slice(ref.length + 2))];   // new URL 會把 ../ 收掉
  return f ? R2 + 'o/' + f : u;
});
```

**不要自己把 glb 的網址換成 `o/…` 再丟給載入器**：有些 glb 用相對路徑抓貼圖（`three-kingdoms/realistic/characters` 的 `tex/`、`modern/realistic` 的 `../tex/`），那樣貼圖會全部找不到。不是用 three.js 載入器抓的檔（`fetch`）要自己查一次清單。

## 快取和限流（2026-12-25 加的，在 Cloudflare 的 jovenven.com 設定裡，不在這個倉庫）

- `o/` 和 `r/` 在 Cloudflare 有快取，同一個檔不用每次都去 R2 讀；網址後面的 `?…` 不算不同的檔。`v/` 不快取，404 也不快取。
- 同一個 IP 10 秒內超過 600 次會被擋 10 秒。遊戲開場一次抓的檔要遠低於這個數（雲蓮寺全部是 198 個）。
- 跨站讀取的標頭（`Access-Control-Allow-Origin: *`）由 Cloudflare 固定加上，不要拿掉，不然快取裡的檔遊戲會讀不到。
- 免費額度每月：讀 1,000 萬次、寫 100 萬次、空間 10 GB。寫入只來自推 `main`，所以小改動攢一批再推。

## 自動上傳

`.github/workflows/r2.yml` → `tools/r2/upload.py` → `tools/r2/worker.js`（Cloudflare Worker `meshmoor-upload`）→ R2 的 `meshmoor` 空間。

- 不用保管密碼：GitHub 每次執行會發一張幾分鐘就過期的身分證明，Worker 只收這個倉庫 `main` 的。
- 上傳失敗，GitHub 的 Actions 頁會是紅的，重跑一次就會補齊。版本檔還沒改的話，玩家不受影響。
- 推完模型，**等 Actions 變綠再改版本檔**，不然那幾分鐘玩家看到的是內建模型。

## 資料夾（2026-12-25 搬好）

先分題材，再分畫風，不照遊戲分，規則看 [`tree-rules.md`](tree-rules.md)。新舊位置的對照在 `tools/r2/moved.json`，每張清單同時寫兩個名字。

- 搬的時候 cloudball 正式站還是 2026-11-28 的版本，比這個倉庫還早，沒有讀這裡，所以不用等它換新版。
- 正式站鎖在搬家前的 commit，那些清單沒有變。舊 commit 不能消失。
- 四個 `modern/realistic/athletes/athlete_*.glb` 裡的貼圖路徑改深了兩層，所以沒有留舊名字。沒有遊戲在用。

## 進度

| 項目 | 狀態 |
|---|---|
| R2 開通 | 完成（2026-12-24），空間 `meshmoor` 已建 |
| 下載網址 `models.jovenven.com` | 接上了（2026-12-24） |
| 自動上傳 | 完成，第一次執行成功 |
| 版本檔也放到 R2 | 完成，每次推 `main` 自動更新 |
| army-at-the-walls | 正式站已上（2026-12-24，army PR #288）。之前在測試站用真網址和真顯卡驗過，104 個檔全部來自 R2；owner 看過正式站沒問題 |
| cloudball | 改好（cloudball PR #1860，合進 dev）。用真檔案的假 R2 驗過；現在庫裡的檔跟它內建的一樣，所以還沒有從真 R2 下載過。正式站還沒上，等 owner 同意 |
| yunlian-temple | 正式站已上（2026-12-25，eddf8b0）。用真顯卡的 Chrome 在正式站驗過：廟埕 83 個模型全部來自 R2，退回內建 0 個。**注意：推它的 `lead/pv-map-v4` 幾分鐘後會自動上正式站** |
| zero-passenger | 還沒接。現在沒有模型檔，全部用程式畫 |
| ludeng（路燈） | 接好（2026-12-25），模型全部走 R2，抓不到用內建。還沒有自己的網址 |
| tiecuo（鐵皮台灣，3D 地圖） | 接好（2026-12-25），路邊設施、機具、樹的平面圖都走 R2，抓不到用內建。只吃沒貼圖的模型（用材質色和頂點色） |
| bagua（八卦山之役） | 接好（2026-12-25），貼圖、士兵、武器、音效、標題圖 21 個檔都走 R2，抓不到用內建。網站已上（bagua-de1.pages.dev），從真 R2 抓過，21 個檔都成功 |
| spell-poc | 還沒接。現在是 2D，先問 owner 要不要改 3D |

剩下的工作和順序看 [issue #10](https://github.com/sunososobro-hub/meshmoor/issues/10)。
