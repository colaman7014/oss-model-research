# oss-model-research

開源模型研究知識庫：模型發布、benchmark、授權、量化與在地部署、模型間比較。

## 結構

- `INDEX.md` — home note：地圖與路由規則（≤10 行）
- `mocs/model-index.md` — 模型索引（目錄式）：一行一筆模型筆記＋判定
- `notes/` — 常青筆記：每個模型或主題一篇（發布者、日期、授權、關鍵數據、來源連結）
- `sources/` — 原始素材：論文連結、release notes、benchmark 數據、截圖
- `sources/research/` — 2026-11-22 至 12-08 的舊研究報告，自 `~/repos/tmp/research/` 移入；是當時的紀錄，未補 frontmatter，現況以 `notes/` 為準
- `scripts/verify.py` — 驗證清單：連結解析、frontmatter、索引階層（與 muse-knowledge-base 同一支）

## 慣例

- Markdown＋相對連結＋YAML frontmatter；跨 repo 的正文連結用 GitHub 完整網址，`related` 仍用相對路徑；Obsidian 相容（開為 vault 即可用 graph／backlinks）。
- 四閘門與 frontmatter schema 沿用 [muse-knowledge-base 的 CURATE](https://github.com/colaman7014/muse-knowledge-base/blob/main/CURATE.md)；驗證跑 `python3 scripts/verify.py`。
- 每篇筆記標記：模型名、發布者、發布日期、授權、來源；有新來源就更新，不另開重複筆記。
- 分工：本 repo 收研究面（發布、授權、benchmark、模型比較）；引擎與 runtime、Bot 知識留在 [muse-knowledge-base](https://github.com/colaman7014/muse-knowledge-base/blob/main/README.md)（MOC①）。