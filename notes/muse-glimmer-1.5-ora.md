---
title: "Muse Glimmer 1.5 30B：Ora 壓到六分之一，代價是什麼？"
date: 2026-12-27
type: evergreen-note
status: active
tags: [muse, quantization, gguf, llama-cpp, dflash]
review-by: 2027-02
related: [muse-glimmer-1.5.md, muse-glimmer-1.5-gsq-rco.md]
---

# Muse Glimmer 1.5 30B：Ora 壓到六分之一，代價是什麼？

**M4 Pro 純文字、記憶體吃緊時可選 Ora 3.1bpw；需要圖片仍留[官方 Q4_K](muse-glimmer-1.5.md)。** [Threads 貼文](https://www.threads.com/@rami.krispin.ds/post/DhbZrzuEwqK)的「超過 6 倍」只適用於 2.5bpw 相對 BF16 的語言權重，這次沒有測 2.5bpw。

## M4 Pro 48 GiB、16 核 GPU 實測（2026-12-27）

[Ora 逐題結果](../sources/muse-glimmer-1.5-ora31.json)對照[先前 Q4_K 的 stage1／langonly 與題組](../sources/muse-glimmer-1.5-splash-1.9.2.json)。兩者各一輪，非同日交錯測試。Splash 1.9.2、128K、純文字、預設草稿、單請求、溫度 0、`low`、串流。Ora 下載後 SHA-256 符合 HF 的 LFS oid，離線載入本機 GGUF，使用原檔精度與 INT8 KV。未切換現役服務。

| 指標 | Meta Q4_K | Ora 3.1bpw |
|---|---:|---:|
| 引擎峰值（GiB） | 17.83 | 15.42 |
| 繁中三題平均（tok/s） | 20.90 | 22.22 |
| Python 五題平均（tok/s） | 36.18 | 35.60 |
| 34,970 tokens 冷讀首 token（秒） | 127.47 | 105.69 |
| 同題快取命中 34,944 tokens 首 token（秒） | 0.64 | 0.56 |
| 21 題請求合計（秒） | 725.45 | 682.83 |
| 啟動至就緒（秒） | 46.2 | 89.1 |
| 自動檢查 | 21/21 | 21/21 |

主檔省 4.61 GiB，**實際引擎峰值省 2.42 GiB**（用原始 bytes 相減），兩輪都沒有新增 swapout。生成速率為逐題算術平均。Ora 請求合計省 42.61 秒（5.9%），主要來自長文冷讀和改寫問題後重新預填；若各計一次啟動，這輪省下的時間幾乎抵銷。合計不含暖機、評分，輸出長度也會影響耗時。

繁中三題只檢查字數、簡體字表、重複率與正常結束，不等同文筆評分。另有引述與數字兩題、推論六題、天氣和行事曆工具參數兩題（不實際呼叫）、Python 五題共 5,883 個案例全過。1,165 列流水帳冷讀、重問、追問三次均答對三個核對碼及最大淨入庫單號，追問的貨架也逐一吻合。未測滿 128K、視覺或與 Qwen4 同時常駐。

## 壓縮的是哪一部分？

Ora Computing 於 2026-12-22 發布，查核版本 [`58f7004`](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF/blob/58f7004c2a7fec4c466aa8ea4522209f01e1b626/README.md)。[模型卡](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF)以 27.9B 語言參數的 BF16 大小 55.71 GB 為基準，**不含視覺編碼器、草稿模型或執行時記憶體**。下表按 [Meta](https://huggingface.co/api/models/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/main) 和 [Ora](https://huggingface.co/api/models/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF/tree/main) 的 Hugging Face 檔案清單換算，1 GiB = 2³⁰ bytes。

| 語言主檔 | bytes | GiB | 比 Meta INT4 少 | BF16 大小 ÷ 主檔大小 |
|---|---:|---:|---:|---:|
| Meta INT4 Q4_K | 15,686,273,440 | 14.61 | — | 3.55 倍 |
| Ora 3.1bpw | 10,740,545,472 | 10.00 | 4.61 GiB | 5.19 倍 |
| Ora 2.5bpw | 8,878,685,888 | 8.27 | 6.34 GiB | 6.27 倍 |

- **不是每個權重都用同樣位數。** Ora [先測各層敏感度，再用校準資料做訓練後量化](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF#how-these-models-were-made)。實際平均為 3.08、2.55 bits/weight。依 [NOTICE](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF/blob/main/NOTICE)，兩版的輸出層分別用 IQ3_S、IQ3_XXS，詞嵌入用 IQ3_XXS、Q2_K，正規化權重都保留 F32。3.1bpw 只沿用 Unsloth UD-IQ2_XXS 的大小預算，沒有複製其權重。
- **DFlash-2 不必重抓。** 上述兩份檔案清單中，`dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` 都是 1,883,980,192 bytes，LFS `oid` 同為 `f60ab6dee1087d830cea161e8b9aa0190fe4e1dd857a78caa892aa2664f461d2`。這是 Meta 為 INT4 訓練的草稿模型，不是 Ora 重新訓練的版本。[Ora 使用說明](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF#usage-llamacpp)
- **圖片另計。** Ora 未附視覺編碼器，使用說明指定另取 [Unsloth 的 BF16 mmproj](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF/tree/main)（約 3.9 GB），並非 Meta GGUF 倉庫的 INT4 mmproj。Ora 沒測視覺。[授權為 Apache-2.0](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF/blob/main/LICENSE)，Meta 另列[使用政策](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/main/USAGE_POLICY.md)。

## 98.9% 保留的是什麼？

[Ora 自測](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF#benchmarks)先把每項分數除以該項原版分數，再等權平均八個比值。用下表公布的百分比分別重算得到 100.08% 和 98.92%。**不是答對 98.9% 的題，也不代表每一項都接近原版。** Ora 將超過 100% 的部分視為雜訊。

| 測項（%） | 原版 | 3.1bpw | 2.5bpw |
|---|---:|---:|---:|
| IFEval（prompt-level strict） | 89.5 | 91.1 | 89.8 |
| MBPP+（pass@1） | 94.2 | 94.2 | 91.0 |
| AIME26（avg@8） | 97.9 | 97.5 | 96.7 |
| GPQA Diamond（avg@8） | 90.1 | 88.5 | 86.9 |
| LiveCodeBench v6（avg@4） | 89.6 | 90.1 | 91.0 |
| tau2-bench retail（avg@4） | 86.8 | 85.3 | 85.3 |
| BFCL 單輪 | 79.1 | 78.7 | 78.2 |
| BFCL 多輪 | 62.1 | 63.8 | 62.4 |
| **平均保留率** | **100%** | **100.1%** | **98.9%** |

依 [Ora 逐題配對分析](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF#benchmarks)，以下差值單位為百分點，± 是一個標準誤：

- **3.1bpw** 只有 GPQA Diamond 比原版低超過兩個標準誤（−1.6 ± 0.7）。與同為 10.74 GB 的 Unsloth UD-IQ2_XXS 相比，平均差 +0.6 ± 0.4，沒有明確勝負；比 10.99 GB 的 ISTA GSQ-RCO **IQ2_XS** 高 2.0 ± 0.5。後者不是[本機測過的 IQ3_XXS](muse-glimmer-1.5-gsq-rco.md)。
- **2.5bpw** 的 GPQA Diamond（−3.2 ± 1.0）、MBPP+（−3.2 ± 1.2）和 BFCL 單輪（−0.9 ± 0.3）均低於原版。LiveCodeBench v6 的高分不能抵消個別任務的風險。

## 品質和速度是兩套測法

**品質：** [vLLM 0.32.0 先把量化權重反量化為 BF16](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF#evaluation-setup)，沒有測 llama.cpp 的量化運算核心。IFEval、MBPP+ 用 `low` 和貪婪解碼，其餘用 `xhigh`。GPQA 接受 `$A` 為 `A`，tau2 用 Qwen3.8-27B 模擬使用者，BFCL 用 OpenAI 函式呼叫介面，不能直接和 BFCL 原生介面的榜單比。八項也沒有單列繁中成績。

**速度：** [Ora 的 llama.cpp v1.2.0 測試](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF#speed)用單張 NVIDIA GPU、單一請求、65,536 token 上下文、[K/V 快取均為 q8_0，草稿長度上限 4](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF#usage-llamacpp)。箭頭表示不開 → 開 DFlash-2。

| GPU | 版本 | 生成速度（tok/s） | GPU 總用量（GB） |
|---|---|---:|---:|
| RTX 4090 24 GB | 3.1bpw | 68.9 → 109.2 | 11.6 → 14.2 |
| RTX 4090 24 GB | 2.5bpw | 77.6 → 119.3 | 9.8 → 12.4 |
| RTX 5060 Ti 16 GB | 3.1bpw | 33.1 → 51.2 | 11.3 → 13.9 |
| RTX 5060 Ti 16 GB | 2.5bpw | 36.5 → 49.7 | 9.5 → 12.1 |

每組只跑一輪，程式、數學、故事、JSON 各生成 512 tokens。開草稿多用約 2.6 GB，故事只快約 1.1–1.2 倍。這組數字能說明特定 16 GB 顯示卡放得下，不能推算 16 GB Mac 的可用統一記憶體或 Metal 速度。[測試條件與分題速度](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF#speed)
