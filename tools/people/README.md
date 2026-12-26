# tools/people：寫實的現代台灣人

一個描述（`people.py` 一筆）→ 一個 `styles/taiwan/realistic/characters/people/<名>.glb`。

- **身體和臉**：MakeHuman 基礎網格和滑桿（CC0），`body.py`。手臂先張開穿衣服，再放下，腋下的布才不會打結。
- **衣服**：從身體外殼剪一塊、放寬、用 Blender 布料模擬掛上去，皺褶是真的垂出來的（`cloth.py`、`wardrobe.py`）；布紋、車縫、口袋、拉鍊用程式畫（`paint.py`）。
- **皮膚**：毛孔、嘴唇、一根根眉毛、鬍碴、皺紋、指甲（`skin.py`）。**頭髮**：一束束髮片（`hair.py`，八種髮型）。沒有用任何照片，也沒有照哪個真人做。
- **檔案**：三個網格 `near`（約 5 萬面）、`middle`（1.4 萬）、`far`（4 千），共用一張底色（有洞，給頭髮）、一張法線、一張 ORM（WebP）。15 根骨頭，名字跟 `people_clips.glb`、`people_moves.glb` 一樣，沒有預轉，動作直接套。
- **換色**：網格的 `extras.parts` 記每件衣服是哪一段頂點，檔案的 `extras.dyes` 是建議的顏色（乘在頂點色上，線性）。

## 重做或加人
```
pip install --break-system-packages bpy numpy scipy opencv-python-headless numba trimesh embreex pillow
git clone --depth 1 https://github.com/makehumancommunity/makehuman
MH_DATA=makehuman/makehuman/data PEOPLE_CACHE=/tmp/cloth python3 tools/people/person.py survivor_young_man styles/taiwan/realistic/characters/people
```
一個人約 4 分鐘；`PEOPLE_CACHE` 把模擬過的布留著，只改畫法時約 1.5 分鐘。用到的 MakeHuman 檔案列在 `SOURCES_people.json`（跑 `person.py` 會更新）。改完用看圖工具正面、背面、側臉、手都看過再推。

## 套裝（穿在任何身體外面）
`MH_DATA=… python3 tools/people/outfit.py styles/taiwan/realistic/characters/outfits` → `raincoat_rider.glb`（長雨衣、雨鞋、舊安全帽、口罩；顏色在頂點上，15 根骨頭）。遊戲照穿的人的骨頭位置挪動每個點，蓋住的身體面不畫。跑完再跑 `tools/bake.py`。
