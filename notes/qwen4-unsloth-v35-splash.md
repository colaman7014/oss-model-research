---
title: "Qwen4 unsloth UD-Q4_K_M Dynamic v3.5：Splash 1.9.2 重測"
date: 2026-12-29
type: reference-data
status: active
tags: [qwen4, splash, unsloth, gguf, zh-tw]
review-by: 2027-01
related: [qwen4-splash192-drafts.md, qwen4-splash-192k.md]
---

# Qwen4 unsloth UD-Q4_K_M Dynamic v3.5：Splash 1.9.2 重測

**本機與舊修訂等效，不必為 v3.5 換權重。** 同一組 harness 與草稿下，12-28 的 v3.5 重新量化（rev `b068eecc`）對比 12-9 舊修訂（rev `3260a77`）：中文解碼 −1.5%、Python −3.1%、草稿接受率低 2–3 個百分點、14 題同樣 10/14 且失敗項目相同、記憶體峰值相同。差異落在五次中位數的組內變異裡；unsloth 宣稱的 agentic／reasoning 提升不在這組題庫的涵蓋範圍。

## v3.5 更新了什麼（repo 側證據）

- Commits：2026-12-28 14:15–14:21 UTC 12 筆 "Unsloth Dynamic v3.5"（每個量化目錄一筆）＋`b068eecc` README 更新 15:43。此前：12-09 `3260a77` 在 `MTP/` 加 DFlash2 drafter GGUF（Q8_0、Q4_K_M）；12-07 數筆 Official Qwen4 MTP update；12-04 初始上傳。
- Model card：v3.5 量化準確度更高、推理 tokens 比其他量化少約 10–20%（thinking length 最接近 FP8）、"Redownload for the improvements"；Engram 可 offload 到 SSD（Unsloth Desktop 自動處理，3-bit GGUF 跑在 18 GB RAM，n-gram 表可換）；MTP 內建於每個量化。
- 官方 `unsloth-dynamic-3.5-ggufs.md`：新 imatrix（out-of-sample agentic coding、reasoning、10+ 語言聊天、指令遵循、結構化 JSON）；Terminal Bench 4.1 最強；thinking length 最接近 FP8；UD-Q5_K_S/M 與 UD-Q6_K_XL 尚未更新。
- 公開評測表（FP8 baseline → UD-Q4_K_XL 24.5 GB 作 4-bit 代理；**UD-Q4_K_M 不在表中**）：Recovery 100→97.08%；TB4.1@1M 22.58→19.11；TB2.1@512K 84.71→82.91；DeepSWE 65.49→64.52；LCB v6 72.57→72.52；Aider 69.71→66.81；KLD 0.0096；reasoning 平均 93.48→92.35（AIME25 96.87、GPQA 87.84、MATH-500 L5 98.60、MMLU-Pro 86.08）。
- 速度宣稱：RTX 5090＋Unsloth Desktop engine 400–450 tok/s（UD-Q4_K_XL）；其 vLLM benchmark server 150–250 tok/s/task。
- UD-Q4_K_M 組成：shard1 23,664,328,800 B（權重）＋shard2 11,520,258,240 B（Engram n-gram 表）＝35.18 GB；repo 另有 `engram/` 可換表（BF16 40.96／Q8_0 21.76／Q5_1 15.36／IQ4_NL 11.52 GB）與 `set_split.py`，llama.cpp 用 `--ple` ＋`-ot per_layer_token_embd=CPU`。

## 官方宣稱對照數據表（2026-12-29 查核）

以下依[官方 v3.5 文件](https://unsloth.ai/docs/basics/dynamic-3.0-ggufs/unsloth-dynamic-3.5-ggufs.md)的表格重算，仍是廠商自測。

- **「思考少 10–20%」在平均值上不成立。** 三項 agent 測試的平均思考量（FP8＝1.00x），體積相近者相比：UD-IQ2_XS 1.17x 對 GSQ-RCO IQ2_S 1.28x（少約 9%）；UD-Q2_K_XL 1.08x 對 IQ3_XXS 1.10x（少約 2%）；UD-IQ3_S 1.00x 對 Q3_K_XL 1.05x（少約 5%）。對 Exl3 反而略多：1.17x 對 2.65 版 1.09x、UD-IQ3_XXS 1.08x 對 3.65 版 1.04x。
- **97.08% Recovery 掩蓋長任務落差。** UD-Q4_K_XL 的 TB4.1 是 19.11，FP8 是 22.58，只有約 85%。TB4.1 僅 62 題各 3 次，一次成敗約 0.54 分，小差距不宜當真。
- **UD-Q5_K_S 的數據存疑。** 文件說它尚未更新，表中卻標為 Un3.5，且四項 reasoning 分數與 UD-Q4_K_XL 完全相同。
- **保留思考紀錄會影響結果。** TB2.1 上 FP8 有 16% 的回合跳過思考；關閉 interleaved thinking、歷史中的思考被移除後升到 42%，連續 20 回合沒思考時，下一回合有 94% 會跳過。Qwen4 預設 `preserve_thinking=True`，多輪 agent 應維持。
- **時間限制會扭曲分數。** 官方以 TB2.1 重算，FP8 在 50 tok/s 時 30.6%、200 tok/s 時 49.4%、不限時 83.53%；跨來源比較前要先確認限時。

第三方結果：

- [shardiolabs](https://github.com/shardiolabs/recipes/blob/main/comparisons/qwen4-35b-a3b-ud35/README.md) 同樣測 rev `b068eecc`，MMLU-Pro-140：UD-IQ3_S 119、UD-Q2_K_XL 115、UD-Q4_K_XL 114，對照 ggml-org Q4_K_M 115、GSQ-RCO IQ3_XXS 113。題數少，差幾題可能只是雜訊；平均 token 以 GSQ-RCO 的 1,047 最少，UD3.5 六檔為 1,053–1,491。
- [AI Frontier Post 轉述一名使用者](https://aifrontierpost.com/articles/unsloth-dynamic-35-qwen4-35b-gguf-dec28/)的測試：新版 UD-Q4_K_XL 約 122 tok/s，舊版約 130.6，慢 7–8%。單機單一設定，未查原帖。

## 本機重測（2026-12-29）

Apple M4 Pro（16 核 GPU、48 GiB），Splash 1.9.2，192K 視窗、溫度 0、關閉思考、32 GiB 預算、4 請求槽。Harness 自 12-26 session 紀錄還原（`matrix.py`／`bench.py`＋bot 提示修補），提示與計分同 [九組實測](qwen4-splash192-drafts.md)；草稿為 IncoAI DFlash2（rev `c5a91526`，同正式組合）。中文家庭預備金與 Python LRU 交錯各五次、每次 256 tokens，速度取生成中位數；接受率＝五輪接受總數÷草稿總數。測試前後 bootout／bootstrap `local.splash-qwen4-uncensored` 雙服務，峰值為服務回報值。

| 指標 | 舊修訂 12-26 | v3.5 12-29 | Δ |
|---|---:|---:|---:|
| 中文 tok/s | 65.43 | 64.42 | −1.5% |
| Python tok/s | 152.49 | 147.73 | −3.1% |
| 中文接受率 | 17.8% | 15.9% | −1.9 pp |
| Python 接受率 | 56.4% | 53.2% | −3.2 pp |
| 中文 wall 中位 ms | 3999 | 4059 | +1.5% |
| Python wall 中位 ms | 1774 | 1828 | +3.0% |
| 通過 /14 | 10 | 10 | 同 |
| 簡體字數（5 篇中文樣本） | 4 | 5 | — |
| 峰值 GiB | 24.91 | 24.93 | 同 |
| 冷／暖預填 ms | 12090 / 86 | 12128 / 86 | 同 |

失敗項目亦相同：tech（混入簡體 `环`）、quote 與 bot_news（照抄引述外的「公交車」）、context（「質量」→「重量」）。v3.5 中文五次中位數落在 62.3–65.5、Python 143.1–164.6，跨修訂差異未超出組內變異。

## 解讀與限制

- 官方表以 UD-Q4_K_XL 作代理，本機測的是 UD-Q4_K_M；v3.5 文件未給 Q4_K_M 數字，只能方向性對照。
- 14 題庫測台灣用語、事實、JSON、工具呼叫與長文檢索，不含 agentic coding 或推理基準→官方「準確度更高」在本機未驗證；驗證的是「無退步」。
- 接受率兩組皆低 2–3 個百分點，與解碼稍慢方向一致，但單次完整題組不能推論因果。
- Engram shard2 隨主權重載入記憶體（峰值 24.93 GiB）；SSD offload（Unsloth Desktop）未測，本機 Splash 為標準 2-shard 載入。
- 草稿用 IncoAI 外部 DFlash2 而非 unsloth 自帶 `MTP/` drafter（維持與 12-26 可比）；MTP 內建路徑未測。

## 量測資料

[24 筆輸出與計數器](../sources/research/qwen4-unsloth-v35-20261229.json)，`models` 含新舊兩個修訂雜湊；serve 與 runner 日誌在 `~/repos/tmp/qwen4-eval/gg-v35-i.log`、`runner-v35.log`（未入 repo）。Health：thermal nominal、memory normal、24 筆請求；冷預填 12,128 tokens 無 cache，暖讀重用 10,400 tokens。
