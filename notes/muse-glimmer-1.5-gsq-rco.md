---
title: "Muse Glimmer 1.5 30B：ISTA 的 GSQ-RCO IQ3_XXS 能否取代本機 INT4？"
date: 2026-12-24
type: evergreen-note
status: active
tags: [muse, quantization, gsq-rco, splash, apple-silicon]
review-by: 2027-01
related: [muse-glimmer-1.5.md, muse-glimmer-1.5-ternary.md, qwen4-muse-coexist.md]
---

# Muse Glimmer 1.5 30B：ISTA 的 GSQ-RCO IQ3_XXS 能否取代本機 INT4？

**不換，保留官方 INT4 Q4_K。** IQ3_XXS 能直接在 Splash 1.9.1 執行，引擎記憶體少約 2.4 GiB，但繁中生成慢 35%，較難的程式題和中文小說也變差。

## 本機實測

2026-12-24，M4 Pro 16 核 GPU、48 GiB。兩邊都是 Splash 1.9.1、128K、單請求、INT8 KV、Meta INT4 視覺檔、BF16 DFlash2 草稿，開啟 Neural Engine。官方版直接用現役 `:8081`，IQ3_XXS 另開 `:8091`。[彙整數據](../sources/muse-glimmer-1.5-gsq-rco-benchmark.json)；逐題回答與評分程式在 `~/Models/Muse-Glimmer-1.5-30B-GSQ-RCO/bench/`，以 `clean.jsonl` 為準。

| 效能 | Q4_K | IQ3_XXS | 差異 |
|---|---:|---:|---:|
| 繁中生成（tok/s，九次中位數） | 24.7 | 16.1 | −35% |
| 40 題計算與篩選（每題秒數，中位數） | 5.9 | 7.9 | +34% |
| 較難程式題（每題秒數，平均） | 40.7 | 65.2 | +60% |
| 16K 預填（tok/s，三次中位數） | 347 | 340 | −2% |
| 16K 時引擎記憶體（GiB） | 19.5 | 17.1 | −2.4 |

| 品質 | Q4_K | IQ3_XXS |
|---|---:|---:|
| [既有 68 題](muse-glimmer-1.5-ternary.md#本機實測hybrid-對現役-q4_k)（溫度 0） | 68/68 | 67/68 |
| [五題較難程式題](muse-glimmer-1.5.md#推理強度與長上下文當-subagent-用什麼設定)各三次（`low`、預設取樣） | 13/15 | 9/15 |
| 繁中長文明顯重複（三題各三次、預設取樣） | 0/9 | 2/9 |

- **慢在解碼。** Splash 啟動時量到的單步成本，驗證 8 列為 106 對 170 ms，2 列為 75 對 129 ms。預填靠 Neural Engine 分擔，所以幾乎沒差。
- **程式題：** 運算式求值三次有兩次漏寫 `nonlocal`，連輸入 `1` 都報錯，Q4_K 三次全過。排程題 0/3 對 1/3，CSV 2/3 對 3/3，其餘兩題都是 3/3。
- **重複都出在短篇小說。** 12 字片段不重複率為 57% 和 19%，後者一直重複同一句到 4,096 tokens 上限；Q4_K 九篇為 93–100%。溫度 0 寫同一題時兩邊都會重複，IQ3_XXS 較嚴重（12% 對 60%）。
- **68 題** 只錯一題日期推算。工具題沿用三值測試的評分調整：`100.0` 等於 `100`，缺日期時可先查筆記。
- **限制：** 較難程式題與長文樣本少，差距幅度只供參考。較難程式題沒測 `high`，視覺只測一張圖卡。

## 能省多少？

以 Splash 的檔頭檢查計算，四檔都通過。這項檢查不下載權重；只有 IQ3_XXS 實際執行過。

| 版本 | Splash 權重（GB） | 比 Q4_K 少（GB） | 原廠分數保留 |
|---|---:|---:|---:|
| 官方 INT4 Q4_K | 15.68 | — | 未列 |
| IQ3_S | 14.11 | 1.58 | 98.8% |
| IQ3_XXS | 13.08 | 2.60 | 99.7% |
| IQ2_S | 12.03 | 3.66 | 98.1% |
| IQ2_XS | 11.05 | 4.64 | 95.9% |

- **9.94 GB 不適用於 Mac。** 那是獨立顯示卡的數字，不含放在系統記憶體的 2.69 GB BF16 詞表。統一記憶體照樣要付。
- **視覺檔會抵銷節省。** Splash 直接用這個倉庫時會選 3.85 GB 的 BF16 視覺檔，現役的是 1.67 GB。
- **99.7% 是[原廠自測](https://huggingface.co/ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF/blob/910b6e20c9764098ef08b708df2e2be98a3c8394/README.md#results)。** 三項基準、`xhigh`、對照 BF16，沒有和官方 INT4 比。原廠也說 IQ3_S 低於 IQ3_XXS 屬於雜訊。

## 何時再測？

[Splash PR #1342](https://github.com/incoai/splash/pull/1342) 改寫 IQ3_XXS 與 IQ2_XXS 核心，作者在 M5 Max 上用 bartowski 的 IQ3_XXS 測得快約 18%；2026-12-24 查詢時尚未合併。GSQ-RCO 混用十多種格式，受惠可能較少，而且只改善速度，不改善品質。1.9.1 已能執行 IQ3_XXS，這個 PR 只是加速。`[INFERENCE]` 以快 20% 粗估，本機繁中約 19 tok/s，仍低於 Q4_K 的 24.7，多半還是不換。

**目前只追蹤、不自動重測。** Orca 自動化「Splash PR #1342 進正式版時通知（不重測）」每天 01:00 檢查，條件成立時由 `muse` 機器人傳 Slack 私訊通知一次。Splash 常把 PR 併入整批發布，再將原 PR 關成「未合併」（2026-12-24 抽查最近關閉的 60 個，51 個如此），所以判斷依據是最新正式版 `QuantFormat.h` 的 `iq3xxs` 排列有沒有改變，不看合併狀態。PR 關閉逾 30 天仍未推出，或找不到該排列，也會通知。

決定重測時執行 `retest_1342.py run`（在上述 `bench/` 目錄）：下載新版 Splash 到獨立目錄和 12.6 GB 權重，不升級現役服務。啟動到彙整的短流程已用 Q4_K 權重試過，完整重測尚未跑過。

若改用其他方式重測，不要讓候選服務繞過 `:8080`／`:8081` 的切換前端。本次第一輪與 Qwen4 同時載入，GPU 記憶體不足，Qwen4 引擎停了兩次、兩個請求失敗。受干擾的數據已作廢重跑；`drive.py` 會在現役服務收到請求時中止候選測試並釋放權重。

權重測後已刪除。重跑需重新下載 `910b6e2` 版，SHA-256 為 `744d7b43e7b256047920671588dc3e6ad6fb23b99f5cc68e512cfc856c620762`。
