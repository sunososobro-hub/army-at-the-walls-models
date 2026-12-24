# nature: 枯草叢與石頭（寫實）

![preview](../../../docs/preview-nature.jpg)

公尺、+y 朝上、底部 y = 0。清單、面數、尺寸看 `index.json`。授權 CC BY 4.0，credit「Army at the Walls by sunososobro-hub」。

## 枯草 `dry_grass_*`

- 每根都是真的三角形，沒有透明貼圖。近／中／遠：約 220～380／72／6 個三角形。建議切換距離：12 公尺、38 公尺，150 公尺外不畫。一定要用 InstancedMesh。
- 雙面材質；顏色在頂點色（線性），根部較暗，可再乘上每叢不同的顏色。
- 給草的 shader 用：`uv` = (葉片左右 0／1, 沿葉片高度 0～1)，`uv2` = (半寬公尺, 每根一個 0～1 亂數)。沿葉寬方向把寬度撐到至少約一個像素，遠處才不會變稀、閃爍。風用 `uv.y` 的平方去推。
- 草不要投影子，靠根部變暗就夠。

## 石頭 `rock_boulder` `rock_slab` `rock_chunk`

- 三種共用 `tex/rocks_{c,n,orm}.jpg`（1024）。近／中／遠：約 260～900／56～198／26～48 個三角形。
- 擺的時候再往土裡沉 2～5 公分，隨機轉向和大小（0.15～1.4 倍）。

產生程式在 `tools/nature/`。石頭表面取自 ambientCG Rock023（CC0）。
