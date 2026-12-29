---
title: "Muse Glimmer 1.5 在 16 GB 顯示卡上的兩個設定，哪些適合 M4 Pro？"
date: 2026-12-21
type: evergreen-note
status: active
tags: [muse, gguf, quantization, 16gb-gpu, m4-pro]
related: [muse-glimmer-1.5.md]
---

# Muse Glimmer 1.5 在 16 GB 顯示卡上的兩個設定，哪些適合 M4 Pro？

2026-12-21｜**留用現役官方 INT4 Q4_K；優先調整需要思考的工作，不照抄 0.75 GB。** 本次查核上游文件、檔案和本機既有紀錄，沒有更改服務、下載權重或重新跑推論。

## 貼文實測與可驗證範圍

已找到 [@minami_0byte 日文原帖](https://x.com/minami_0byte/status/2134630815946732018)。[同日教學](https://x.com/minami_0byte/status/2134545978153705696)列出 Windows、RTX 4070 Ti SUPER 16 GB、64 GB 系統 RAM、llama.cpp 與 AtomicChat Uncensored GGUF。另見 [8K 重測](https://x.com/minami_0byte/status/2134635641447260581)及 [Low 建議](https://x.com/minami_0byte/status/2134613134782669034)。[作者另貼的 200 字日文題](https://x.com/minami_0byte/status/2134631042879299650)是 IQ3_S 32 秒、Qwen4 27 秒，生成較快不保證先答完。

以下為貼文轉錄，不是本機測量。65,536 是設定的上下文容量，未必真的輸入了 65,536 tokens。沒有實際提示長度、啟動計時邊界及冷暖快取紀錄，不能從表中推回讀完整份文件的時間。

| 模型 | 65,536 生成 tok/s | 長文預填 tok/s | 啟動秒 | 小視窗生成 tok/s |
|---|---:|---:|---:|---:|
| Muse IQ3_S | 44.4 | 1,815 | 6 | 43.8 |
| Qwen4 Q4_K_M | 38.9 | 422 | 14 | 未列 |
| Muse IQ4_XS | 13.5 | 933 | 8 | 18.4 |
| Muse Q4_K_M | 6.3 | 531 | 9 | 8.0 |

**IQ4_XS 的同視窗對照只有 8,192。** 預留 1.5 → 0.75 GB，回報用量 14.5 → 15.3 GB，解碼 18.4 → 約 38（2.07 倍），預填 1,207 → 約 2,120（1.76 倍）。不能拿 13.5 → 38 當成單一設定效果，也不能把 8K 的 38 和 64K 的 Qwen4 38.9 視為同條件平手。不同模型對同一份文字切出的 token 數也可能不同；[本機同一份流水帳](muse-glimmer-1.5.md#同文不同-token-數)曾是 Qwen4 31,611、Muse 16,354 tokens。

### 16 GB 顯示卡：先看有多少層放進 GPU

[AtomicChat 的 Muse Glimmer 1.5 30B Uncensored 同版檔案清單](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/tree/9459740219a2dfba627e0a18be32e1af26675589)列出以下主模型，不含視覺投影器或草稿模型。依[檔案位元組數](https://huggingface.co/api/models/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/tree/9459740219a2dfba627e0a18be32e1af26675589)換算：

| 量化 | 檔案大小（bytes） | GB | GiB |
|---|---:|---:|---:|
| IQ3_S | 12,524,102,336 | 12.52 | 11.66 |
| IQ4_XS | 15,218,454,464 | 15.22 | 14.17 |
| Q4_K_M | 16,935,316,192 | 16.94 | 15.77 |

這是 [12 月 19 日重製版](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/blob/9459740219a2dfba627e0a18be32e1af26675589/README.md)，與[初版](https://huggingface.co/api/models/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/tree/be02fed9b4b2145d47068a2589e4cfcfef374b56)同名但檔案不同。只憑「無審查版」和量化名稱，無法確認貼文用的是哪一版。

**16.94 GB 不等於超過 16 GiB；檔案小於 16 GiB 也不保證能全層卸載。** 以發行者測過的 llama.cpp `af0cdb0a1e50` 為例，[輸入層預設留在 CPU](https://github.com/ggml-org/llama.cpp/blob/af0cdb0a1e502a5610e4d44cb2047d27208f8c60/src/llama-model.cpp#L1967-L1985)，GPU 還要容納 [context（含 KV 快取）與運算緩衝區](https://github.com/ggml-org/llama.cpp/blob/af0cdb0a1e502a5610e4d44cb2047d27208f8c60/common/fit.cpp#L1141-L1159)。

[作者明指 `--fit-target` 約 768](https://x.com/minami_0byte/status/2134647713400754647)。它是每張卡要**留空**的容量（[預設 1,024 MiB，並非 1.5 GiB](https://github.com/ggml-org/llama.cpp/blob/af0cdb0a1e502a5610e4d44cb2047d27208f8c60/common/common.h#L514-L519)）。若[固定 `-c 8192`、GPU 層數交給程式決定](https://github.com/ggml-org/llama.cpp/blob/af0cdb0a1e502a5610e4d44cb2047d27208f8c60/common/fit.cpp#L557-L569)，預留量從 1,536 降至 768 MiB，[可用預算就多 768 MiB](https://github.com/ggml-org/llama.cpp/blob/af0cdb0a1e502a5610e4d44cb2047d27208f8c60/common/fit.cpp#L765-L850)。若足以多放幾層到 GPU，就可能減少每次解碼等待 CPU 的時間。要判定，需比對各次載入的[實際 GPU 層數](https://github.com/ggml-org/llama.cpp/blob/af0cdb0a1e502a5610e4d44cb2047d27208f8c60/src/llama-model.cpp#L2179)與記憶體分布。

- **獨立對照，並非同條件重現。**[CyberQ 實測](https://cyberq.tw/2026/12/20/meta-muse-glimmer-15-real-world-test/)用 RTX 5060 Ti 16 GB、llama.cpp b13526，Unsloth UD-Q4_K_XL 全 53 層在 GPU 時 26.0 tok/s，只放 36 層降到 5.7；另在 32K 視窗下，Glimmer／Qwen4 Q4_K_M 短提示生成為 26.5／45.1，約 8K 提示預填為 1,120／580 tok/s。支持 GPU 放得下多少層會影響速度，不能替原帖的特定倍率背書。

## 思考設定：速度只多 2.6%，省的是生成量

按貼文數字回算，假設 5,000 與 1,385 都是總生成 token，純生成各需 `5000 ÷ 43.0 ≈ 116.3` 秒、`1385 ÷ 44.1 ≈ 31.4` 秒。生成量少了 72.3%，與「約兩分鐘仍沒答案、改後約 32 秒完成」相容。前者是截斷、後者是完成，不能算同品質答案快了幾倍。沒有 `finish_reason`、`reasoning_tokens`、正文及評分，也無法確認 5,000 全花在思考，或 1,385 就是設定的預算。

[Meta 模型卡](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B#best-practices)列出 `low`、`medium`、`high`、`xhigh`，預設 `xhigh`；這是官方模板行為，不能直接推定第三方修改版的設定。三個控制各有用途：

- `reasoning_effort` 調強度，**不是**硬上限。[Splash 1.9.0 的 Muse 模板](https://github.com/incoai/splash/blob/1.9.0/docs/server.md#L1694-L1708)把 `none` 映成 `low`，但引擎另有限制讓它不輸出思考，不能只看別名就認為兩者等效。
- [`thinking_token_budget`](https://github.com/incoai/splash/blob/1.9.0/docs/server.md#thinking-token-budget) 是 Splash Chat Completions／Responses 給思考用的額度；`0` 關閉思考，`-1` 不設限。不是所有 OpenAI 相容伺服器都接受這個欄位。
- `max_tokens` 是 Chat Completions 整份輸出的上限，含思考與正文。只降低它可能讓答案更早被切斷。思考預算要小於總額，並考慮剩餘上下文、結束標記與工具呼叫。

## 對照本機：先保留官方 Q4_K，再按任務分配思考

M4 Pro 48 GiB 統一記憶體，Splash 1.9.0。這次唯讀查詢 `:8081/v1/models`，Muse 回報預設 `xhigh`；`/status` 顯示 Muse 上限 32,768，Qwen4 `:8080` 上限 131,072。這是服務容量，不是每次實際輸入長度。現役 [Meta INT4 Q4_K](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa) 主檔為 15,686,273,440 bytes（14.61 GiB），不是貼文的 Q4_K_M。[官方原版有安全對齊](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B#safety-and-preparedness)，「無審查」是第三方版本描述，不是 IQ 量化的效果。

[本機先前測試](muse-glimmer-1.5.md)的文字版 Muse + DFlash2 峰值 18.30 GiB（引擎計數），兩個含視覺模型同時保留權重曾觸發記憶體壓力警告。這台機器應先維持按需切換，不要為了比照獨顯而壓縮系統餘裕。按 [Splash 的 Muse INT8 KV 規格](https://github.com/incoai/splash/blob/1.9.0/docs/server.md#L562-L569)，單路實際填滿 64K 相對 32K，全域層 KV 增量約 `32,768 × 6,864 ≈ 214.5 MiB`，不含其他緩衝區，亦不是原貼引擎的估算。

### 既有本機紀錄：首 token 與正文出現時間差多少？

從 `~/Models/Muse-Glimmer-1.5-30B/splash-1.9.0/` 的同名 JSON 取 `first`、`visible`、`seconds`、`usage`。各一筆，都是 `low`、`stop`；這些是不同工作，不是同題改設定的因果比較。

| 題目 | 首 token（秒） | 首段正文（秒） | 完成（秒） | 思考／總生成 token |
|---|---:|---:|---:|---:|
| 新聞改寫 | 2.61 | 10.49 | 11.34 | 392 / 466 |
| 繁中校對 | 2.22 | 5.88 | 6.21 | 172 / 202 |
| Python | 2.34 | 11.29 | 12.03 | 406 / 462 |
| 排序 | 2.08 | 17.53 | 17.65 | 711 / 735 |

另在 `bot-ab/muse/`，`copy.json` 和 `cards.json` 使用 `none`，實際皆為 0 個思考 token、正常結束。`audit.json` 和 `qa.json` 使用 `low`，分別為 327 和 324 個思考 token。**已有 `none` 的工作不必再調低；有等待問題的 `low` 工作才值得測預算。**

建議同題比較：短改寫先試 `none`；查核以現有 `low` 對照 `low` 加 `thinking_token_budget: 512`、`max_tokens: 2048`。這是起測值，非實測最佳值。程式或複雜推論另保留高強度對照；排序題光思考就用了 711 tokens，不能假定改成 512 仍會答對。固定模型、提示、快取狀態與取樣，看首段正文時間、完成時間、截斷率、引用正確性和測試通過率，再決定是否採用。
