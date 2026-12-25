# meshmoor 零件工廠

**放心下載，不用擔心。** 全部是 CC0：可以商用、可以改、可以轉傳，不用問，也不用標名字。想標的話，寫 meshmoor 就好。

*Free for anything: CC0. Commercial use, changes and re-sharing are all fine. No need to ask or credit; "meshmoor" is welcome if you want to.*

![零件樹：先分題材，再分低模或寫實，再分種類](docs/tree.svg)

## 模型長這樣（點開看照片）

<!-- tree:start -->
<details open><summary><b>三國・低模</b>　96 個</summary><br>

![三國・低模的模型照片](docs/shots/three-kingdoms-lowpoly.webp)

</details>
<details><summary><b>三國・寫實</b>　35 個</summary><br>

![三國・寫實的模型照片](docs/shots/three-kingdoms-realistic.webp)

</details>
<details><summary><b>台灣・低模</b>　114 個</summary><br>

![台灣・低模的模型照片](docs/shots/taiwan-lowpoly.webp)

</details>
<details><summary><b>台灣・寫實</b>　11 個</summary><br>

![台灣・寫實的模型照片](docs/shots/taiwan-realistic.webp)

</details>
<details><summary><b>現代・低模</b>　22 個</summary><br>

![現代・低模的模型照片](docs/shots/modern-lowpoly.webp)

</details>
<<<<<<< HEAD
<details><summary><b>三國・寫實</b>　12 個</summary><br>

![三國・寫實的模型照片](docs/shots/three-kingdoms-realistic.webp)

</details>
<details><summary><b>現代・寫實</b>　93 個</summary><br>
=======
<details><summary><b>現代・寫實</b>　112 個</summary><br>
>>>>>>> origin/main

![現代・寫實的模型照片](docs/shots/modern-realistic.webp)

</details>
<<<<<<< HEAD
<details><summary><b>還沒歸位：攻城</b>　60 個</summary><br>

![還沒歸位：攻城的模型照片](docs/shots/siege.webp)

</details>
<details><summary><b>還沒歸位：棒球</b>　22 個</summary><br>

![還沒歸位：棒球的模型照片](docs/shots/baseball.webp)

</details>
=======
>>>>>>> origin/main
<!-- tree:end -->

**怎麼運作**：在這裡改模型 → 自動送到 R2 → 玩家下載。

| 我想要 | 看這裡 |
|---|---|
| 放新零件 | [分類規則](docs/tree-rules.md) |
| 讓遊戲用這些零件 | [接入說明](docs/connect-a-game.md) |
| 知道 R2 怎麼運作、做到哪了 | [R2 計畫](docs/r2-plan.md) |
| 查零件名、動作、限制 | [Model details](docs/models.md) |

<details><summary>In English: what this is, how to release and reuse</summary>

Shared 3D models and textures for our games. Every push to `main` is copied to Cloudflare R2, and the games are being moved to load from there. Folders follow the tree above since 2026-12-25; the old names still work for the games (`tools/r2/moved.json`). Logos, team names, songs and Mixamo-derived animations never go in this repo; it is public.

### Release a model

1. Change the model and push to `main`. Note the full 40-character commit, and wait until the `r2` check on that commit is green.
2. In a second commit, put that commit in `games/<game>/version.json`: `{"ref":"<commit>"}`. Players get it in about 5 minutes.
3. Something wrong? Put the previous commit back.

Run `python3 tools/catalog.py --update` after adding or changing models, then push `catalog.json`. Never force-push: released games point at old commits.

### Use the models in another project

Pick a shelf in [`catalog.json`](catalog.json), copy its `ref` into your project. No credit needed. Address: `https://cdn.jsdelivr.net/gh/sunososobro-hub/meshmoor@<ref>/<path>/<file>`. A commit never changes, so your project keeps looking the same.

`version.json` in the root is read only by an older live build of Army at the Walls. Leave it until that build is replaced.

</details>

## License

[CC0 1.0](LICENSE), the whole repository since 2026-12-24 (earlier commits said CC BY 4.0). Where the CC0 sources we built on came from: `base/README.md`, `styles/modern/realistic/README.md` and the `SOURCES*.json` files.
