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
- **搬資料夾**：在 `tools/r2/upload.py` 的 `MOVED` 加一行「新位置 → 舊位置」，之後的清單就同時有新舊兩種名字，走 R2 的遊戲不用改、不用重新部署。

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

**不要自己把 glb 的網址換成 `o/…` 再丟給載入器**：有些 glb 用相對路徑抓貼圖（`three-kingdoms-realistic` 的 `tex/`、`modern-realistic` 的 `../../base/`），那樣貼圖會全部找不到。不是用 three.js 載入器抓的檔（`fetch`）要自己查一次清單。

## 自動上傳

`.github/workflows/r2.yml` → `tools/r2/upload.py` → `tools/r2/worker.js`（Cloudflare Worker `meshmoor-upload`）→ R2 的 `meshmoor` 空間。

- 不用保管密碼：GitHub 每次執行會發一張幾分鐘就過期的身分證明，Worker 只收這個倉庫 `main` 的。
- 上傳失敗，GitHub 的 Actions 頁會是紅的，重跑一次就會補齊。版本檔還沒改的話，玩家不受影響。
- 推完模型，**等 Actions 變綠再改版本檔**，不然那幾分鐘玩家看到的是內建模型。

## 資料夾要改成的樣子（owner 2026-12-24 同意，還沒搬）

這裡是零件工廠：先分題材，再分畫風，不照遊戲分。每一層怎麼分看 [`tree-rules.md`](tree-rules.md)。

```
base/                         全部共用（現在只有貼圖）
styles/three-kingdoms/        lowpoly/  realistic/
styles/taiwan/                lowpoly/  realistic/
styles/modern/                lowpoly/  realistic/
```

- `games/` 要拿掉。攻城的 59 個 glb 搬到 `three-kingdoms/lowpoly/`，棒球的 22 個搬到 `modern/lowpoly/`；球員身體的專用檔回 cloudball 倉庫。
- 版本檔和遊戲設定不是零件，跟著搬到 R2，不放在這棵樹裡。
- **現在不要搬**：已上線的舊版遊戲還直接讀這個倉庫的舊路徑。三個遊戲走 R2 的新版都上正式站後再搬，搬的時候在 `MOVED` 加一行，遊戲不用再改。
- `modern-realistic` 的 glb 用 `../../base/` 抓貼圖，搬深一層後要改成 `../../../base/`。

## 順序（不能顛倒）

1. 遊戲先看得懂 R2，並上正式站。
2. 之後才可以搬動或刪 `main` 上的舊檔。舊 commit 不能消失（不准強推），正式站鎖在舊版本上。

## 進度

| 項目 | 狀態 |
|---|---|
| R2 開通 | 完成（2026-12-24），空間 `meshmoor` 已建 |
| 下載網址 `models.jovenven.com` | 接上了（2026-12-24） |
| 自動上傳 | 完成，第一次執行成功 |
| 版本檔也放到 R2 | 完成，每次推 `main` 自動更新 |
| army-at-the-walls | 正式站已上（2026-12-24，army PR #288）。之前在測試站用真網址和真顯卡驗過，104 個檔全部來自 R2；owner 看過正式站沒問題 |
| cloudball | 改好（cloudball PR #1860，合進 dev）。用真檔案的假 R2 驗過；現在庫裡的檔跟它內建的一樣，所以還沒有從真 R2 下載過。正式站還沒上，等 owner 同意 |
| yunlian-temple | 改好（2026-12-25），在它的 `lead/pv-map-v4`（eddf8b0）。用真檔案的假 R2 在瀏覽器驗過：198 個檔全部載得到，斷線和版本檔壞掉都退回內建；清單也從 `pages.dev` 的網頁跨站讀過真 R2。還沒部署，正式站等 owner 同意 |
| zero-passenger | 還沒接。現在沒有模型檔，全部用程式畫 |
| spell-poc | 還沒接。現在是 2D，先問 owner 要不要改 3D |

剩下的工作和順序看 [issue #10](https://github.com/sunososobro-hub/meshmoor/issues/10)。
