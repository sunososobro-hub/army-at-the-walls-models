# 模型放哪裡：一個倉庫，加 Cloudflare R2

狀態見最下面的「進度」。取代作廢的 [`split-plan.md`](split-plan.md)。

## 為什麼

jsDelivr 寫的上限是每個 GitHub 倉庫 50 MB，這裡 2026-12-24 已經 73 MB。現在還抓得到，但不保證。owner 不想開一堆模型倉庫，所以：

- **這個倉庫**放原稿、說明、地圖，照風格分資料夾。改模型只改這裡。
- **R2** 放給遊戲下載的那一份，`main` 一更新就自動上傳。不要手動改 R2。
- Google 雲端硬碟只備份大檔原稿，不給遊戲下載。

## 遊戲抓檔順序

R2 → jsDelivr → raw.githubusercontent.com → 遊戲內建。哪一層不通就換下一層，畫面不能壞。

版本檔照舊：`https://raw.githubusercontent.com/sunososobro-hub/meshmoor/main/games/<遊戲>/version.json`，內容照舊是 `{"ref":"<40 碼 commit>"}`。退回舊版＝把 `ref` 換回去。

## R2 裡面長怎樣

網址開頭：`https://models.jovenven.com/`

| 檔名 | 內容 |
|---|---|
| `r/<commit>.json` | 這個 commit 的清單：`{"ref":"…","files":{"styles/…/a.glb":"<git blob sha>.glb"}}` |
| `o/<git blob sha>.<副檔名>` | 檔案本體 |

- 每個 commit 各有一張清單。檔案用內容命名，所以沒變的檔只存一份。2026-12-24 全部 44 個 commit 合起來約 90 MB。
- 沒變的檔網址也不變，換版本時玩家只重新下載有改的檔。
- 清單只收 `base/`、`styles/`、`games/` 這類資料夾，不收 `docs/`、`tools/` 和根目錄的檔。
- 只會新增，不會改也不會刪。已上線的版本不會消失。

## 遊戲怎麼接

1. 讀到 `ref` 後抓 `r/<ref>.json`。抓不到（沒開、逾時、還沒傳完）就整批走 jsDelivr，跟以前一樣。
2. 程式裡照樣用「看得懂的網址」`https://models.jovenven.com/<ref>/<路徑>`，在 three.js 的 `LoadingManager.setURLModifier` 一個地方換成 `o/…`。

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
- 上傳失敗，GitHub 的 Actions 頁會是紅的，重跑一次就會補齊。玩家不受影響，會走 jsDelivr。
- 推完模型，**等 Actions 變綠再改版本檔**，不然那幾分鐘玩家會走備援。

## 順序（不能顛倒）

1. 遊戲先看得懂 R2，並上正式站。
2. 之後才可以搬動或刪 `main` 上的舊檔。舊 commit 不能消失（不准強推），正式站鎖在舊版本上。

## 進度

| 項目 | 狀態 |
|---|---|
| R2 開通 | 完成（2026-12-24），空間 `meshmoor` 已建 |
| 下載網址 `models.jovenven.com` | 還沒接上，等 owner 點頭 |
| 自動上傳 | 完成，第一次執行成功 |
| army-at-the-walls | 程式寫好，假網路測過，等下載網址接上後實測再合併（攻城 #263） |
| cloudball | 還沒改，第二個 |
| yunlian-temple | 還沒查 |
