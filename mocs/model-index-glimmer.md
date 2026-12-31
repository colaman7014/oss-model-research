# 模型索引①：Muse Glimmer 1.5（目錄式）

上層：[模型索引](model-index.md)。一行一筆：模型／主題＋一句判定＋日期。

## 主筆記與部署

- [Muse Glimmer 1.5 30B：推論引擎怎麼選](../notes/muse-glimmer-1.5.md) — Splash＋官方 INT4 Q4_K＋DFlash2 首選；subagent 預設 `low`、難題 `high`，192K 可用但首讀約 17 分鐘（2026-12-23）
- [Glimmer 1.5 在 16 GB 顯示卡](../notes/muse-glimmer-16gb.md) — 留現役官方 INT4 Q4_K；不照抄 0.75 GB（2026-12-21）
- [mlx-serve 27.1.1 內建 Splash](../notes/mlx-serve-splash-api-limits.md) — 不換：它會拒絕 JSON schema 與強制工具呼叫，原生 Splash 1.9.3 都支援；依文件比對，未實測（2026-12-31）
- [nanoattention 跑 Glimmer 1.5？](../notes/nanoattention-glimmer-1.5.md) — 短題生成快約一成，但 16K 預填慢一倍以上且沒有 API 服務，保留 Splash（2026-12-24）

## 量化與封裝

- [Glimmer 1.5 換 Ora GGUF？](../notes/muse-glimmer-1.5-ora.md) — Splash 純文字 3.1bpw 與 Q4_K 各 21/21，Ora 峰值少 2.42 GiB，35K 冷讀首 token 早約 22 秒；未測視覺（2026-12-27）
- [Glimmer 1.5 換 GSQ-RCO IQ3_XXS？](../notes/muse-glimmer-1.5-gsq-rco.md) — 省 2.4 GiB，但繁中慢 35%、較難程式題 13/15 掉到 9/15，保留 Q4_K（2026-12-24）
- [Glimmer 1.5 換 oQ3h？](../notes/muse-glimmer-1.5-oq3h.md) — 省 2.25 GiB、更像原版，但作者自測加草稿後慢 16%；Splash 1.9.3 不支援，oMLX 主線已合併、待發行；先追蹤（2026-12-30）
- [Glimmer 1.5 能否改三值量化？](../notes/muse-glimmer-1.5-ternary.md) — 轉換器可無損改封裝並在 Splash 執行；同題 68/68 掉到 35/68，保留 Q4_K（2026-12-23）

## 衍生模型

- [Glimmer 1.5 Hermes Agent LoRA](../notes/muse-glimmer-1.5-hermes.md) — Splash 實測原版 18/18，0.625 倍省時 11.4% 但少過一題，1.0 倍兩題工具皆未呼叫；保留原版（2026-12-26）
- [Glimmer 1.5 CHiPS 去拒答版 V2／V3](../notes/muse-glimmer-1.5-chips-abliterated.md) — 自測拒答 65/90 降到 0，但英文困惑度差 5.5%、無能力提升證據；檔名 V2 實為 V3；本機只跑一輪，19/21 對官方 20/21，保留官方 Q4_K，權重已刪（2026-12-29）
- [Loyal Puli 30B／1.5 與本機 Glimmer 1.5](../notes/loyal-puli-30b.md) — 1.5 版分數較高、權重省 55.7%，但尚無 Mac 版且七項仍輸原模型；保留官方 Q4_K（2026-12-24）
