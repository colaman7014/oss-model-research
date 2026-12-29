# 模型索引（目錄式）

一行一筆：模型／主題＋一句判定＋日期。閘門與分裂觸發沿用 [CURATE](https://github.com/colaman7014/muse-knowledge-base/blob/main/CURATE.md)（目錄式上限 100 行）。

- [iPhone 17 Pro 本機模型](../notes/iphone-17-pro-local-models.md) — PocketPal＋Gemma 4 E2B 走捷徑，免 Xcode；繁中 12 題 7 對、Apple 內建 9 對，換的理由是自訂而非品質（2026-12-24）
- [Apple FM CLI（`fm`）usefulness 實測](../notes/apple-fm-cli-ab.md) — `fm` 是降級備援與影像快篩，Qwen4 仍是主力（2026-12-17）
- [Muse Glimmer 1.5 30B：推論引擎怎麼選](../notes/muse-glimmer-1.5.md) — Splash＋官方 INT4 Q4_K＋DFlash2 首選；subagent 預設 `low`、難題 `high`，192K 可用但首讀約 17 分鐘（2026-12-23）
- [Glimmer 1.5 Hermes Agent LoRA](../notes/muse-glimmer-1.5-hermes.md) — Splash 實測原版 18/18，0.625 倍省時 11.4% 但少過一題，1.0 倍兩題工具皆未呼叫；保留原版（2026-12-26）
- [Glimmer 1.5 在 16 GB 顯示卡](../notes/muse-glimmer-16gb.md) — 留現役官方 INT4 Q4_K；不照抄 0.75 GB（2026-12-21）
- [Glimmer 1.5 換 Ora GGUF？](../notes/muse-glimmer-1.5-ora.md) — Splash 純文字 3.1bpw 與 Q4_K 各 21/21，Ora 峰值少 2.42 GiB，35K 冷讀首 token 早約 22 秒；未測視覺（2026-12-27）
- [Loyal Puli 30B／1.5 與本機 Glimmer 1.5](../notes/loyal-puli-30b.md) — 1.5 版分數較高、權重省 55.7%，但尚無 Mac 版且七項仍輸原模型；保留官方 Q4_K（2026-12-24）
- [Glimmer 1.5 能否改三值量化？](../notes/muse-glimmer-1.5-ternary.md) — 轉換器可無損改封裝並在 Splash 執行；同題 68/68 掉到 35/68，保留 Q4_K（2026-12-23）
- [Glimmer 1.5 換 GSQ-RCO IQ3_XXS？](../notes/muse-glimmer-1.5-gsq-rco.md) — 省 2.4 GiB，但繁中慢 35%、較難程式題 13/15 掉到 9/15，保留 Q4_K（2026-12-24）
- [Glimmer 1.5 CHiPS 去拒答版 V2／V3](../notes/muse-glimmer-1.5-chips-abliterated.md) — 自測拒答 65/90 降到 0，但英文困惑度差 5.5%、無能力提升證據；檔名 V2 實為 V3；本機只跑一輪，19/21 對官方 20/21，保留官方 Q4_K，權重已刪（2026-12-29）
- [Glimmer 1.5 換 oQ3h？](../notes/muse-glimmer-1.5-oq3h.md) — 省 2.25 GiB、更像原版，但作者自測加草稿後慢 33%，Splash 與 oMLX 正式版都不能載入；先追蹤（2026-12-24）
- [nanoattention 跑 Glimmer 1.5？](../notes/nanoattention-glimmer-1.5.md) — 短題生成快約一成，但 16K 預填慢一倍以上且沒有 API 服務，保留 Splash（2026-12-24）
- [Gemma 4 26B-A4B 在 Splash＋DFlash2](../notes/gemma-4-26b-splash.md) — 繁中 111 tok/s 略勝 Qwen4，但較難程式題 9/15、每題 112 秒，且需編譯未合併的 PR；不換（2026-12-24）
- [Gemma 4 E2B 跑在 Neural Engine](../notes/gemma-4-e2b-ane.md) — 讀 16K 是 GPU 版 3.1 倍、摘要耗電約 1/12，但程式 0/5；只適合背景摘要與分類，不取代 Qwen4／Muse（2026-12-26）
- [Muse Bot 怎麼選圖像模型](../notes/muse-image-models.md) — FLUX.2 畫底圖、Qwen-Image 畫短字；四格漫畫試 ERNIE（2026-12-22）
- [Qwen4-35B-A3B × HorizonKV 百萬上下文](../notes/qwen4-horizonkv.md) — 作者測得峰值 30.97 GiB，另用 SSD 10.70 GiB；適合評估長文件重複查詢，未證實長篇生成等效（2026-12-27）
- [Qwen4 × Splash 1.9.2：九組權重與草稿實測](../notes/qwen4-splash192-drafts.md) — 216 筆請求，兼顧台灣繁中與速度，保留 JJchih oQ4e ＋ IncoAI（2026-12-26）
- [Qwen4 unsloth UD-Q4_K_M v3.5 重測](../notes/qwen4-unsloth-v35-splash.md) — Dynamic v3.5 與舊修訂本機等效：中文 −1.5%、Python −3.1%、接受率 −2–3 pp、同 10/14、同峰值 24.9 GiB；官方 agentic／reasoning 提升未經這組題驗證（2026-12-29）
- [Qwen4-35B-A3B zhTW oQ4e：192K 視窗與 32K 輸出](../notes/qwen4-splash-192k.md) — Splash 1.9.1 單筆跑滿 160K＋32K，長文檢索 3/3（2026-12-23）
- [Qwen4 與 Glimmer 1.5 同時常駐](../notes/qwen4-muse-coexist.md) — 全載切換搭配 omp Advisor `agent-end`：互動終端與持續 RPC 收到意見約 30 秒後自動切回修正，單次列印不保證（2026-12-27）
- [Sculta＋本機模型做 3D 建築](../notes/sculta-local-3d-landmarks.md) — 有條件可用；Qwen4 加圖紙規格、獨立檢查與外部審圖做出可用的東京鐵塔與台北 101，Glimmer 1.5 未重測（2026-12-26）
- [LiteCa 與 MiniMax-H3](../notes/liteca-minimax-h3.md) — 快取省 98% 屬實，但比既有快取法只快約 6–9%；需 CUDA，本機用不上（2026-12-24）
- [Neutrino-2 26B](../notes/neutrino-2.md) — 4.8 GB 屬實，精度與速度全是自測；GPQA 掉 6.8 分且綁自家 runtime，暫時不換（2026-12-25）
- [Nemotron-Labs Dory2.0-4B](../notes/nemotron-dory2-4b.md) — 循環 4 次對 Qwen3.6-35B-A3B 為 6 勝 7 敗；僅英文、llama.cpp 未合併，先追蹤（2026-12-23）
- [Qwen4 Fable 5 Coding Distill](../notes/qwen4-fable-5-coding-distill.md) — 權重是真的；「取代訂閱」未證實（2026-12-14）
- [舊研究報告封存](../sources/research/) — 2026-11-22 至 12-08 的 Qwen、Inkling、Strata、Orca Bots 等報告；歷史紀錄，不代表現況（2026-12-23 移入）
- [UkisAI Swift-Qwen4-35B-A3B](../notes/swift-qwen4-35b-a3b.md) - 衍生權重、相容性與評測邊界
- [Mistral 5 Nano 95B](../notes/mistral-5-nano.md) - 本機 2.6-bit 實測:較難程式題 11/11,但時間是 Muse 的 4.7 倍且獨占記憶體;不取代 Qwen4／Glimmer(2026-12-24)。Splash 1.9.3 重測 UD-IQ3_XXS:較難程式題 10/10,只比 Muse 多對 1 題,時間 4.2 倍,客觀題 8/10 輸 Muse 的 10/10;不留,權重已刪(2026-12-30)
- [Uni-Merge Qwen4-35B-A3B 10in1](../notes/uni-merge-qwen4-10in1.md) — CalibFlow 把 3 全量＋7 LoRA 專家融成單一 MoE；19 項自報 14 升 5 降、All-19 僅 +2.51，大漲在專家主場，GPQA 等退步未列在模型卡；尚無第三方重現（2026-12-28）