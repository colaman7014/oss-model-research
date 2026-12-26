---
title: "Muse Glimmer 1.5 30B：Hermes Agent LoRA 能省多少？"
date: 2026-12-26
type: evergreen-note
status: active
tags: [muse, hermes, lora, swe-bench]
related: [muse-glimmer-1.5.md, muse-glimmer-1.5-gsq-rco.md]
---

# Muse Glimmer 1.5 30B：Hermes Agent LoRA 能省多少？

**保留[本機 Splash＋官方 Q4_K＋DFlash2](muse-glimmer-1.5.md)原版。** Atomic Chat 在 [2026-12-25 貼文](https://x.com/atomic_chat_hq/status/2136505425885356072)比較的是自家 7.95 GB GSQ-RCO IQ2_XXS_S 與 Hermes 專用配置，並非現役模型。
 
## 本機三組實測（2026-12-26）
 
M4 Pro 48 GiB、Splash 1.9.2、官方 INT4 Q4_K、預設 DFlash2、自動驗證、128K、單請求串流、low、溫度 0。依序重啟原版、0.625、1.0，各暖機後一輪。[Splash PEFT 外掛](https://github.com/incoai/splash/blob/1.9.2/docs/models.md#lora-adapters)用 `--lora DIR`，rank 32，副本 alpha 40、原檔 64。權重 SHA-256 `6a21478a1b3dbeccecb8086f8e3915ae46840621cfab9dd1b36037936414781f`。
 
[逐題輸出](../sources/muse-hermes-splash192.json)的 base、scaled、full 對應下表。沿用[既有題組與評分](../sources/muse-glimmer-1.5-splash-1.9.2.json)前 18 題，不含長文；15 份程式均以隔離 Python 3.12.13 重評。時間加總各請求，不含啟動、暖機與評分；生成速度用總輸出除以各題生成秒數之和，接受率用總接受數除以總提案數。
 
| 指標 | 原版 | 0.625 | 1.0 |
|---|---:|---:|---:|
| 通過題數 | 18/18 | 17/18 | 13/18 |
| 繁中形式檢查 | 3/3 | 3/3 | 2/3 |
| 引文與推理 | 8/8 | 8/8 | 8/8 |
| 工具呼叫 | 2/2 | 2/2 | 0/2 |
| Python 全過題數 | 5/5 | 4/5 | 3/5 |
| 輸出 tokens（含思考） | 11,901 | 10,308 | 9,900 |
| 思考 tokens | 7,159 | 5,611 | 5,346 |
| 生成 tok/s | 37.01 | 36.82 | 38.23 |
| 合計秒數 | 369.86 | 327.74 | 306.60 |
| 草稿接受率 | 49.52% | 51.92% | 52.13% |
 
0.625 少輸出 13.4%、省時 11.4%，但運算式解析只有 7/1,532；實跑 `evaluate('1+2')` 因 `parse_primary` 未宣告 `nonlocal pos` 出現 `UnboundLocalError`。1.0 同題也只過 7 例，排程 395/501，且沒發出工具呼叫就報天氣、聲稱已建會議。九篇繁中均未命中簡體字表，但 1.0 的資料庫文章達 900 tokens 被截斷。這是單輪直接請求，不是 Hermes 多輪修補，也不是文筆盲評；自動驗證步幅可使零溫輸出變動。

## 51% 是哪一題？

[逐次紀錄](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Hermes-Agent-LoRA/resolve/main/evaluation/sessions.csv)第 134–137 行：外掛 v5 的 `sphinx-doc__sphinx-7889`，兩個種子、兩邊都正常通過。

| 種子 | 伺服器輸出 tokens | Agent 秒數 | 工具呼叫 |
|---|---:|---:|---:|
| 3407 | 2,423 → 1,178（−51.4%） | 268.7 → 181.7（−32.4%） | 8 → 6 |
| 5801 | 1,902 → 1,492（−21.6%） | 233.8 → 204.8（−12.4%） | 8 → 8 |

## 平均節省多少，修對多少？

[模型卡與評測條件](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Hermes-Agent-LoRA#swe-bench-verified-subset)：六個 Python 專案共 12 題 SWE-bench Verified，每題兩個種子。單張 H100、llama.cpp、low、64K、每次限 300 秒。兩輪各自重跑基準，只有 v5 啟用閘道取消：Agent 結束或逾時就中斷仍在生成的請求。下載權重不含這項功能。

| 各輪基準 → v5 | 外掛 LoRA | 9.21 GB 合併版 |
|---|---:|---:|
| 伺服器輸出 tokens | 55,036 → 44,321 | 54,909 → 44,207 |
| Agent 實收 tokens | 49,918 → 42,806 | 49,890 → 43,866 |
| 逾時／24 | 10 → 2 | 11 → 4 |
| 修補通過測試／24 | 15 → 17 | 16 → 15 |
| 正常結束且通過／24 | 13 → 17 | 13 → 14 |
| 至少解過一次／12 | 8 → 9 | 9 → 8 |

貼文的 108 → 96 分鐘對應外掛版每次平均 271.0 → 240.2 秒乘以 24；並行執行，不能解讀成整批提早 12 分鐘完成。該輪基準逾時 10/24，並非過半。逾時前已寫出的修補仍可能通過測試。合併版少生成的 10,702 tokens 中，4,678 是未送達輸出的差額；實收只少 12.07%。公開 CSV 涵蓋外掛與消融，不含合併版逐題紀錄。

**單看外掛效果**：[另一次雙 H100 消融](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Hermes-Agent-LoRA#adapter-and-cancellation)兩邊都不取消時省 6.10%，都取消時省 14.71%。貼文的 19.5% 是模型與取消策略合計，不能全歸功於 LoRA。消融有一張卡熱降速，且重複使用同一批題目，不能當成普遍節省幅度。

## 要試哪個版本？

[Atomic Chat v5 模型卡](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Hermes-Agent-LoRA)標示 Apache-2.0，另附[使用政策](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Hermes-Agent-LoRA/blob/main/USAGE_POLICY.md)。192 題是最後階段的合成修復示範，先前還用過 256 題 MBPP 改寫任務。只調整 13 層完整注意力的 Q/K/V/O 投影。合併版把 52 個更新矩陣存為 FP16，已含 0.625 倍權重，不要再疊加。

若要重現 Hermes 的多輪結果，可用 58.8 MB GGUF 外掛搭配作者基準、倍率 0.625。依[公開測試流程](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Hermes-Agent-LoRA/blob/main/evaluation/harness/README.md)固定兩邊取消策略、題目與時限，先比較正常通過數，再看每個通過修補花的 tokens。
