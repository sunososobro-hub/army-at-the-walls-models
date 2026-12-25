# army-at-the-walls（兵臨城下）

遊戲開場讀這個資料夾的 `version.json`，只有一行：`{"ref":"<完整 40 碼 commit sha>"}`。改這一行就上線，約 5 分鐘內玩家看得到；改回舊的 sha 就退回。

遊戲裡的路徑對到庫裡的**舊位置**（`game/index.html` 的 `MODLIB.layers`，由上往下第一個符合的算）：

| 遊戲用 | 庫裡 |
|---|---|
| `mods/` | `games/army-at-the-walls/mods/` |
| `weapons/crossbow.glb` | `games/army-at-the-walls/weapons/crossbow.glb` |
| `mh/` | `styles/three-kingdoms-realistic/` |
| 其他（`lod/`、`parts/`、`weapons/`、`manifest.json`） | `styles/three-kingdoms-lowpoly/` |

2026-12-25 搬家後，檔案在下面的新位置；R2 的清單同時寫新舊兩個名字（`tools/r2/moved.json`），所以遊戲不用改：

| 遊戲用 | 檔案現在放在 `styles/three-kingdoms/` 的 |
|---|---|
| `mods/<名字>.glb` | `lowpoly/` 底下照種類分：`characters/soldiers`、`civilians`、`fallen`、`first_person`，`animals`、`siege`、`camp`、`buildings`、`nature`、`weapons` |
| `mods/tex/` | `lowpoly/tex/` |
| `weapons/crossbow.glb` | `lowpoly/weapons/` |
| `mh/`（`mh/lod/`、`mh/nature/`） | `realistic/characters/`（`realistic/crowd/`、`realistic/nature/`） |
| `parts/`、`parts/common/`、`lod/` | `lowpoly/characters/`、`headwear/`、`characters/assembled/` |

`mods/index.json` 留在這裡：加一個新造型，檔案放新位置，`moved.json` 加一行，這裡加名字。

- `mods/`：遊戲用程式畫的造型，同名檔會蓋掉程式版；`index.json` 沒列的不載。只換形狀，材質、貼圖、染色仍由遊戲給，所以 `tree`、`tent`、`roof_*`、`millstone`、`war_drum` 沒有顏色，`ram_*` 的顏色在頂點色裡。
  - `tree`、`tent`：高 1、半徑 1，遊戲再逐棵拉到實際大小；底部 y = 0。`roof_gable`、`roof_hip`：底面 1×1、高 1，同樣會被拉伸，UV 要保留。
  - `ram_near`／`ram_far`：衝車近看／遠看；`ram_beam`：撞木，單獨會前後擺，原點在懸吊點，撞頭朝 -z。
  - `tex/siege_kit.webp`、`tex/siege_kit_n.webp`：衝車三個檔和 `wheel_55` 的完整貼圖（1024，畫法在 `tools/siege/ram_tex.py`；木紋取自下面的 `wood_planks_c`，其餘自製）。格子位置跟遊戲的圖集一樣，**要跟頂點色相乘**、`flipY` 保持預設。遊戲現在用自己的圖集，這兩張要等遊戲接上才看得到；只給這四個用，別的模型的鐵件會取到木頭斷面和繩子那塊。`wheel_55` 是壕橋的輪子，雲梯車的輪子畫在 `ladder_cart` 裡。
  - `millstone`：軸是 y。`war_drum`：軸是 y，遊戲會轉成橫的；鼓架不在檔案裡。
  - `tent`、`war_drum`、`millstone`、`roof_gable`、`roof_hip` 由 `tools/siege/camp.py` 產生，貼圖由 `camp_tex.py` 畫：`tex/tent.webp`、`tex/war_drum.webp`、`tex/millstone.webp`（完整貼圖，只用 `map`、材質白色、`flipY=false`）；`tex/roof_tile.webp`（瓦片，跟原本的瓦一樣重複 3×3，乘上兩個屋頂檔裡的 `COLOR_0`）。遊戲接上前仍是一個顏色。鼓的花紋、帳篷的補丁和布幅是推測。
  - `arrow_near`／`arrow`：齊射和插著的箭／單支飛箭，由 `tools/siege/arrows.py` 產生。箭頭朝 +z，原點在全長一半。插著的箭最多一萬多支，三角形別再加。遊戲只給一個顏色；`arrow_near` 檔裡帶一張自製貼圖，遊戲接了才看得到。形制屬推測。
  - `horse_leg_front`／`horse_leg_back`：馬的前腿、後腿，左右共用，由 `tools/siege/horse_legs.py` 產生。原點是擺動的轉軸，跟 `horse_leg` 同一點；`horse_leg` 是備用，不要刪。
  - `fp_hand`／`fp_forearm`：第一人稱的手和前臂，由 `tools/siege/arms.py` 產生。手改自 MakeHuman（CC0 1.0，來源同下面的 `SOURCES.json`），前臂自製；皮護臂是推測。
  - `tex/fp_hand.webp`、`tex/fp_forearm.webp`：這兩個的完整貼圖（1024，自製，畫法在 `tools/siege/arms_paint.py`）。遊戲現在只吃頂點色，貼圖要等遊戲接上才看得到：只用 `map`、關掉頂點色、`flipY=false`，不要兩個相乘。
  - `ladder`／`ladder_cart`：雲梯和底座車，由 `tools/siege/ladders.py` 產生。橫檔在 y = .35 + .4n、梯柱在 x = ±.42，人照這個爬，不能動。檔裡有兩套 UV：第一套給遊戲現在的木紋圖集，第二套（`TEXCOORD_1`）給下面那張貼圖。
  - `tex/ladder.webp`、`tex/ladder_n.webp`：這兩個共用的顏色圖和法線圖（1024，自製，畫法在 `tools/siege/ladders_paint.py`）：舊木、踩亮的橫檔、麻繩、鏽鐵、斷面。要等遊戲接上才看得到：UV 換成第二套、`map` 換成這張、頂點色和染色照舊相乘、`flipY=false`、`wrapS` 重複、`normalScale=(1,-1)`。
  - `bridge_deck_23`、`bridge_rail_23`、`mantlet`、`screen`：壕橋的橋面、欄杆，櫓，橋頭木幔，由 `tools/siege/cover.py` 產生；敵側是 -z，橋面最高 0.175。櫓和木幔的形制屬推測。
  - `tex/bridge_kit.webp`（橋面、欄杆、木幔）、`tex/mantlet.webp`（櫓）：完整貼圖（1024，自製，木紋取自庫裡的 `wood_planks_c.jpg`，畫法在 `tools/siege/cover_tex.py`），遊戲接了才看得到，都是 `flipY=false`。`bridge_kit` 用第二組 UV（`TEXCOORD_1`）、照舊乘頂點色；`mantlet` 用 `TEXCOORD_0`、只用 `map`，材質顏色給白、不開頂點色。
- `hero_xbow.glb`（在 `styles/three-kingdoms/realistic/characters/`）：近看用的魏弩手，甲、頭盔、腰帶、衣服由 `tools/siege/crossbowman.py` 產生，貼圖跟 `army_armor` 共用 `tex/army_kit_*.jpg`；臉和手用 `tex/hero_skin_*.jpg`，`tex/hero_{base,normal,orm}.jpg` 只剩弩那一塊。身體與臉來自 MakeHuman（CC0 1.0，來源同該資料夾 `SOURCES.json`、`SOURCES_kit.json`），甲片、鬍眉、貼圖自製，不含 Mixamo。規格同 `army_armor.glb`（15 骨、`beard_*`、`MHSkin`、`Cloth` 染隊色、動作前綴 `xb_`）。只有桌機版用。甲制屬推測。
- 兵的臉（`mh/` 的 `army_armor`、`army_cloth`、`wei_spear`、`wei_sword`）：由 `tools/siege/faces.py` 產生。四檔共用 `tex/army_face_base.jpg`、`tex/army_face_normal.jpg`（一張圖四種皮膚：年輕、曬黑鬍渣、刀疤、老兵）和 `tex/army_beard.png`。六個頭型照舊由遊戲挑；第 i 個頭型該用哪一格寫在 `scene.extras.faceCells[i]`＝要加到臉部 UV 的 `[du, dv]`（只加 u < `headUV[0]` 且 v < `headUV[1]` 的頂點，手和眼睛不動），`vet[i]` 是老兵。遊戲沒接時全部用第 1 格。
- 百姓四人（`mh/` 的 `civ_farmer`、`civ_elder`、`civ_woman`、`civ_grandmother`）：由 `tools/siege/civs.py` 產生。四檔共用 `tex/civ_face_*.jpg`（一張圖四張臉）和 `tex/civ_cloth_*.jpg`（粗布、補丁、髒污）；布是淺灰，衣色在頂點色，遊戲再乘每人的衣色。老翁的白鬍子用 `tex/civ_beard_old.png`，已照遊戲的提亮倍數調好。頭和身體改自 MakeHuman（CC0），衣服和貼圖自製；衣式、頭巾、補丁屬推測。

## 貼圖（A533）

換圖＝用同一個檔名蓋掉，推上去，再改 `version.json`。跟遊戲自帶的一樣就不會重抓；同一組裡有一張載不到或壞掉，整組用遊戲自帶的。長寬相同、最大 2048、四邊要能無縫接。

| 組 | 檔案 | 用在哪 |
|---|---|---|
| 地面 | `base/textures/ground/loess_scrub_c`、`loess_yard_c`、`loess_bank_c`、`loess_stony_n`、`loess_stony_r`、`loess_fine_n` | 城外大地、城內街道、壕溝、凹凸、粗糙度、第二層凹凸 |
| 城牆 | `styles/three-kingdoms/realistic/characters/tex/rammed_wall_{base,normal,rough}`、`wall_walk_base` | 牆身、牆頂走道 |
| 土屋 | 同上 `mud_wall_base` | 房屋、垛口、門墩 |
| 屋瓦 | 同上 `roof_tile_base` | 屋頂 |
| 木頭 | `base/textures/surface/wood_planks_c` | 柵欄、望樓、壕橋、雲梯 |
| 樹葉 | `base/textures/surface/foliage_c` | 樹冠 |
| 旗布 | `styles/three-kingdoms/realistic/characters/tex/cloth_wei_base`、`cloth_shu_base` | 魏旗、蜀旗的布紋（只取明暗，不改旗色） |

來源：19 張都是 owner 自己用 Gemini 生的圖（`_n`、`_r`、`_normal`、`_rough` 由底色圖算出來），CC0。`loess_stony_c`、`loess_fine_c`、`loess_fine_r` 這款遊戲沒用到。

## 音效（`sounds.json`，A534）

加一個音效：音檔（mp3、ogg、wav、m4a）丟進這裡的 `sfx/`（只有這款用）或 `base/sfx/`（別款也能用），在 `sounds.json` 加一行，推上去，再改 `version.json`。

`"用途": {"files": ["a.mp3", "b.mp3"], "vol": 0.8}`：`files` 多個就隨機挑一個；`vol` 0–1.5。單檔 3 MB、60 秒以內。

| 用途 | 什麼時候響 | 現在 |
|---|---|---|
| `charge` | 蜀軍衝鋒的底聲，一直循環，人越多越大聲（要頭尾接得起來） | 有 |
| `battle_start` | 擂鼓開戰那一刻 | 有 |
| `parley_a`、`parley_b`、`parley_c` | 勸降三段喊話：靳詳、郝昭、郝昭「箭不識」 | 有 |
| `hit_cry` | 附近有人中箭或中刀倒下 | 還沒有 |
| `wall_climb` | 蜀兵登上城頭 | 有（刀盾） |
| `gate_break` | 南門被撞破 | 有（撞門） |
| `retreat` | 蜀軍鳴金退兵 | 有（鳴金） |
| `ladder_fall` | 雲梯倒下 | 還沒有 |
| `war_drum` | 連擂四下以上的戰鼓 | 有 |
| `ram_hit` | 衝車每撞一下城門 | 有（撞門） |
| `stone_drop` | 石磨從城頭砸下 | 有 |
| `volley` | 附近幾張弩同時放 | 有 |
| `fire_hit` | 火箭落在附近 | 有 |

`war_drum` 以下五個要遊戲程式更新到 PMSND（#473）之後才會響，更早的版本會略過。

- 勸降三段的長度要跟原本一樣（5.07、10.06、10.06 秒，差 0.1 秒內），不然不會用新檔：兩人連線靠這個長度對時間。
- 上面沒有的用途名也可以加，給台詞用。
- 前五個載不到會用遊戲自帶的；其他的就安靜。
- 來源：現有 5 個都是 owner 用 Gemini 生影片抽出的聲音，CC0。

## 背景喊聲（`chatter.json`，A570）

附近的兵照自己的狀況隨機喊，會疊在一起，沒有字幕。遊戲更新到 A570 之後才讀得懂。

- 狀況：`lead` 伍長、`scared` 發抖或同伍動搖、`steady` 平常、`fight` 肉搏、`run` 潰逃、`foe` 蜀兵。每種底下照嗓子分組：`"嗓子名": ["base/voice/…/x.mp3", …]`，要寫完整路徑。同一個兵固定同一副嗓子，所以同一個人的聲音在各種狀況要用同一個嗓子名。
- `set`：`calm`、`war`、`arrows`、`climb` 是每秒平均幾句（平常、開打、再加箭雨、再加有人登城）；`max` 同時最多幾個；`vol` 音量；`r` 聽得到的距離（公尺）；`manCd`、`fileCd` 同一人、同一句至少隔幾秒；`steadyK`、`foeK`、`leadK` 這種人開口的比重；`duck` 重要的話出聲時壓到幾成。
- 最多 64 個檔。
- `events`：事情真的發生，附近對的人才喊（遊戲更新到 A574 之後才讀得懂）。一條一個 `{"on": 哪件事, "by": 誰能喊, "gap": 同一條至少隔幾秒, "p": 機率, "say": {"嗓子名": [檔案]}}`。
  - `on`：`carry` 梯子扛到壕邊附近、`raised` 梯子剛靠上來、`ladder` 眼前有梯子靠著、`climb` 有人快爬到頂、`wall` 蜀兵登上城頭、`lit` 梯子剛著火、`fall` 梯子倒了、`bridge` 壕橋斷了、`shoot` 敵人在射程內、`hit` 有蜀兵倒下、`arrows` 正在箭雨裡、`death` 附近守軍陣亡。
  - `by`：兵器代號 0 弩、1 火箭弓、2 長兵、3 投擲，或 `"lead"` 伍長；不寫就誰都行。在逃、在發抖的人不喊。
  - `set` 的 `evGap`：兩句事件喊話至少隔幾秒。
- 12/25 owner 說太頻繁，要「一分鐘最少才能再播放」：現在平均一分鐘一句（0.017），箭雨、登城不再加，同一人、同一句至少隔 60 秒。沒問過 owner 不要調回去。

## 台詞（`lines.json`，A535）

士兵、將領的話和戰況旁白。先在 [`LINES.md`](LINES.md) 找那句話的情境名，再到 `lines.json` 改，推上去，然後改 `version.json`。

`"情境名": [{"who": "伍長", "text": "梯上來了！", "sound": "yell"}]`

- 加一句：在同一個情境的 `[ ]` 裡多加一筆，遊戲會挑著用。
- `who` 是說話的人，空字串＝旁白。`sound` 可以不填；填了就播 `sounds.json` 裡同名的音效。
- `{名字}`、`{人數}` 這類記號由遊戲代入，只能用該情境列出的。
- 一句最多 120 字、一個情境最多 12 句，不能有 `<`、`>`、`&`。寫錯的那句不會用，整個情境都錯就用遊戲自帶的。
- 勸降（`parley_` 開頭）配了人聲的三句，只改字不會改聲音；勸降各句填 `sound` 都沒有作用。
- 語氣：短、急、當時的用詞（甲士、賊、梯、櫓）。

根目錄的 `version.json` 是舊版遊戲讀的，等正式站換成新版後就沒人用，先不要刪。

## 畫面設定（`config.json`）

遊戲開場讀 `main` 上這份，改完推上去約 5 分鐘生效，玩家重新整理就看到，不用部署，也不用動 `version.json`。`desktop`／`mobile` 分開：

| 名稱 | 意思 | 可填 |
|---|---|---|
| `nearK` | 近看用高模的人數上限 | 1–64 |
| `enterM` | 多近換高模（公尺） | 8–80 |
| `midK`、`farK` | 中景、遠景人數 | 0–600、0–1500 |
| `fps` | 低於幾幀自動減人 | 20–60 |
| `gaitM` | 多近的兵有走跑動作（公尺，下次部署後生效） | 20–300 |
| `fogK` | 霧的濃度倍率 | 0–2 |
| `btnIn` | 手機右下按鈕往左挪幾 px | 0–120 |
| `expK` | 整體亮度 | 0.5–1.6 |
| `sunK`、`skyK` | 日光、天光（天光低＝暗部更暗、對比更重） | 0–2、0.3–2 |
| `shadowK` | 腳下影子濃度 | 0–1.6 |
| `smokeK` | 遠處煙柱、薄塵濃度 | 0–1.5 |
| `dustN`、`dustK` | 行軍揚塵的數量、濃度 | 0–1、0–1.5 |
| `fireK` | 火焰大小 | 0.4–1.6 |
| `btnUp`、`btnK`、`btnA` | 手機橫拿時右下按鈕：往上幾 px、大小、不透明度 | 0–140、0.7–1.4、0.3–1 |

名字結尾是 K、N、A 的都是倍率，1＝原樣（`btnA` 的 1＝不透明）。`expK` 以下這些要遊戲更新到 A513 之後才讀得懂，舊版會略過。

超出範圍會夾回去。玩家自己在人物設定調過的，以玩家為準。只放畫面數字，勝負、傷亡的數字不放這裡。
