# army-at-the-walls（兵臨城下）

遊戲開場讀這個資料夾的 `version.json`，只有一行：`{"ref":"<完整 40 碼 commit sha>"}`。改這一行就上線，約 5 分鐘內玩家看得到；改回舊的 sha 就退回。

遊戲裡的路徑對到庫裡的位置（`game/index.html` 的 `MODLIB.layers`，由上往下第一個符合的算）：

| 遊戲用 | 庫裡 |
|---|---|
| `mods/` | `games/army-at-the-walls/mods/` |
| `weapons/crossbow.glb` | `games/army-at-the-walls/weapons/crossbow.glb` |
| `mh/` | `styles/three-kingdoms-realistic/` |
| 其他（`lod/`、`parts/`、`weapons/`、`manifest.json`） | `styles/three-kingdoms-lowpoly/` |

- `mods/`：遊戲用程式畫的造型，同名檔會蓋掉程式版；`index.json` 沒列的不載。只換形狀，材質、貼圖、染色仍由遊戲給，所以 `tree`、`tent`、`roof_*`、`millstone`、`war_drum` 沒有顏色，`ram_*` 的顏色在頂點色裡。
  - `tree`、`tent`：高 1、半徑 1，遊戲再逐棵拉到實際大小；底部 y = 0。`roof_gable`、`roof_hip`：底面 1×1、高 1，同樣會被拉伸，UV 要保留。
  - `ram_near`／`ram_far`：衝車近看／遠看；`ram_beam`：撞木，單獨會前後擺，原點在懸吊點，撞頭朝 -z。
  - `millstone`：軸是 y。`war_drum`：軸是 y，遊戲會轉成橫的；鼓架不在檔案裡。
- `hero_xbow.glb`（在 `styles/three-kingdoms-realistic/`，貼圖 `tex/hero_*.jpg`）：近看用的魏弩手，身體與臉來自 MakeHuman（CC0 1.0，來源同該資料夾 `SOURCES.json`、`SOURCES_kit.json`），甲片、鬍眉、貼圖自製，不含 Mixamo。規格同 `army_armor.glb`（15 骨、`beard_*`、`MHSkin`、`Cloth` 染隊色、動作前綴 `xb_`）。只有桌機版用。甲制屬推測。

根目錄的 `version.json` 是舊版遊戲讀的，等正式站換成新版後就沒人用，先不要刪。

## 畫面設定（`config.json`）

遊戲開場讀 `main` 上這份，改完推上去約 5 分鐘生效，玩家重新整理就看到，不用部署，也不用動 `version.json`。`desktop`／`mobile` 分開：

| 名稱 | 意思 | 可填 |
|---|---|---|
| `nearK` | 近看用高模的人數上限 | 1–64 |
| `enterM` | 多近換高模（公尺） | 8–80 |
| `midK`、`farK` | 中景、遠景人數 | 0–600、0–1500 |
| `fps` | 低於幾幀自動減人 | 20–60 |
| `fogK` | 霧的濃度倍率 | 0–2 |
| `btnIn` | 手機右下按鈕往左挪幾 px | 0–120 |

超出範圍會夾回去。玩家自己在人物設定調過的，以玩家為準。只放畫面數字，勝負、傷亡的數字不放這裡。
