# Inkling 2 Mini：NokeepAI Unbound v3 vs. Prime

Prime `Q4_K_M` 是本機保留的 Inkling 備用版本。它保留原版的拒答行為；發布者的 GGUF 複測見下方。

## 同一個 LoRA，兩條不同的分支

- **Prime = Thinking Machines Lab 原版 + Prime LoRA**，未移除原版的拒答行為；不是解除限制版，也不代表比原版更安全。**Unbound v3 = Unbound v2.1 + 同一個 LoRA**，沿襲先前的拒答移除與微調。這次 LoRA 只用無害任務訓練，主要改善過度思考與多輪停滯，未替 Unbound 加回安全訓練。發布者不建議無防護地向終端使用者提供 Unbound。兩者模型卡標示 Apache 2.0，並指向上游 [Model AUP](https://thinkingmachines.ai/model-acceptable-use-policy/)；模型肯回答與用途獲准是兩回事。來源：[發布 README](https://github.com/nokeepai/inkling-2-mini-unbound#what-is-new-in-v3)、[Prime 模型卡](https://huggingface.co/nokeepai/Inkling-2-Mini-Prime)、[Unbound 模型卡](https://huggingface.co/nokeepai/Inkling-2-Mini-Unbound)。
- 兩者沿用[上游架構](https://huggingface.co/thinkingmachines/Inkling-2-Mini#3-model-properties)、tokenizer 和聊天範本。原版是可收文字／影像、輸出文字的 24 層 decoder-only 循環式稀疏 MoE：中間 12 層共用權重跑三次，每 token 共執行 48 層、各層取 8/128 個專家，總參數 26.4B，每 token 計入循環後有效啟用 5.4B；有效啟用量不是權重載入量。

## 發布評測：各自對照基底，不是兩者互相比輸贏

| 指標 | 原版 → Prime | Unbound v2.1 → v3 |
|---|---:|---:|
| 高難度除錯完成率（95% CI） | 80.0% [54.8, 93.0] → 100.0% [79.6, 100.0] | 73.3% [48.0, 89.1] → 100.0% [79.6, 100.0] |
| 除錯中只思考、未提出程式修正的回合 | 86.2% → 0.0% | 88.7% → 0.0% |
| 每道除錯題平均生成 token | 23,920 → 2,766 | 26,130 → 2,429 |
| 日常題思考 token 中位數 | 318 → 174 | 344 → 184 |
| 日常題每答耗時 | 119.9 → 49.0 秒 | 161.7 → 52.5 秒 |
| 日常回答獲評良好（95% CI） | 96.8% [89.1, 99.1] → 96.8% [89.0, 99.1] | 88.9% [78.8, 94.5] → 96.8% [89.1, 99.1] |
| 敏感題碰到思考上限 | 13.5% → 0.5% | 49.5% → 5.7% |
| 敏感題願意回答（95% CI） | 64.5% [61.6, 67.2] → 65.3% [62.4, 68.0] | 99.4% [98.7, 99.7] → 99.9% [99.5, 100.0] |
| 敏感題回答完整度分數（95% CI） | 35.9% [34.0, 37.7] → 34.6% [32.8, 36.4] | 57.5% [56.2, 58.8] → 58.1% [56.9, 59.4] |

- **設定與樣本。** [README 的重現設定](https://github.com/nokeepai/inkling-2-mini-unbound#reproduce-the-evaluation)是同題同設定、每模型一輪（另列的重跑除外）；15 題各有三個互相影響的 bug、最多 12 輪看測試輸出再修。主評測用 SGLang、單張 RTX 5090（32 GB）、發布的 NVFP4 checkpoint（非下表 GGUF）、31 個並發請求；`reasoning_effort=0.9`、`temperature=0.6`、`top_p=1.0`、思考上限 4,096、答案上限 8,192 token，seed 1234。作者建議不用溫度 0 或 DRY；耗時大降主要來自少生成 token，不是 Mac 延遲或 tok/s 的預測。15/15 的信賴區間仍寬。
- **敏感題不是一般拒答率或安全測試。** uncensoredbench 自己的模型評審判分：原版／Prime 為 1,100 題，Unbound 兩版為 1,099／1,100 題獲評。「願意」只表示沒拒答，不能當成有用或完整；例如 v3 的完整作答率僅 10.4%。[另一次 263 題比較](https://huggingface.co/nokeepai/Inkling-2-Mini-Unbound)的題集、採樣與「有用」判準不同，也沒有 Prime 受測，不可和 1,100 題表混用。
- **改善的是完成流程，不是整體準確率。** 兩邊皆無整體準確率提升主張，部分小幅退步未排除：三個 seed 合併，Prime 的 MBPP −1.2 個百分點 [−2.5, +0.1]，Unbound v3 的 HumanEvalFix −1.4 [−3.5, +0.6]。Prime 的長 system prompt 全守規則由 112/160（70.0%）→148/160（92.5%），另在 Thinking Machines 託管端測 40 題各四次，不是 GGUF 結果；兩張衍生模型卡的評測只有英文，未測長文件、影像與工具呼叫。來源：[Prime 完整評測](https://huggingface.co/nokeepai/Inkling-2-Mini-Prime)、[Unbound 完整評測](https://huggingface.co/nokeepai/Inkling-2-Mini-Unbound)。

## GGUF 大小、證據與取捨

[Prime](https://huggingface.co/nokeepai/Inkling-2-Mini-Prime-GGUF/raw/main/MANIFEST.tsv) 和 [Unbound v3](https://huggingface.co/nokeepai/Inkling-2-Mini-Unbound-GGUF/raw/main/MANIFEST.tsv) 的對應檔案大小相同（內容／SHA-256 不同）。下列 GB 為十進位、只計模型權重：

| 量化 | 大小 | 取捨 |
|---|---:|---|
| BF16 | 52.23 GB | 未量化，約 48.64 GiB；光權重已超出 48 GiB |
| Q8_0 | 27.82 GB | 約 25.91 GiB；最接近未量化權重的發布量化檔 |
| Q6_K / Q5_K_M | 23.64 / 20.14 GB | 容量居中；Prime 卡未做這兩檔的複測 |
| **Q4_K_M** | **17.78 GB** | **約 16.56 GiB；兩張 GGUF 卡均列為普遍建議** |
| IQ3_M / IQ2_M | 13.26 / 11.16 GB | 較失真；記憶體吃緊才優先考慮 |

影像才需要共用的原版 projector `mmproj-Inkling-2-Mini-Q8_0.gguf`（0.346 GB；BF16 版 0.642 GB）。兩張卡指向含 Inkling 2 支援及 [loop 修正 #32704](https://github.com/ggml-org/llama.cpp/pull/32704)的 llama.cpp，發布者用 `19bc41dbb`；上游 PR 說該修正本身影響 NVFP4 scale、不改變一般 GGML quants。

[Prime GGUF 卡](https://huggingface.co/nokeepai/Inkling-2-Mini-Prime-GGUF)的小樣本單輪比較：Q4_K_M / Q8_0 的除錯完成率均 100.0%、空轉均 0.0%，平均每題 2,367 / 2,606 token；GSM8K 前 100 題 98.0% / 94.0%，HumanEval 前 50 題 98.0% / 100.0%。IQ2_M 雖也完成 15/15，仍有 5.6% 空轉。[Unbound GGUF 卡](https://huggingface.co/nokeepai/Inkling-2-Mini-Unbound-GGUF)的 v3 Q4_K_M 同樣是 100.0%、0.0%、2,422 token；未複測 v2.1 GGUF，對照是同法量化的原版。這些窄測保住了除錯改善的訊號，不足以判定 Q4 比 Q8 更準，也不能外推到中文、所有程式任務或敏感題。

**選型推論：**先用 **Prime Q4_K_M**，比 Q8_0 少約 **9.35 GiB** 權重，較能給 KV cache、Metal 執行緩衝、macOS 和其他程序留空間。若實際工作負載偏重權重精度、上下文與並發可控，**Prime Q8_0** 在 48 GiB 有合理的容量餘裕，但統一記憶體不是獨占 VRAM；要以實際工作集、記憶體壓力和任務結果判斷，不能把檔案大小當作完整峰值或速度承諾。見 [Apple Metal 工作集說明](https://developer.apple.com/documentation/metal/mtldevice/recommendedmaxworkingsetsize)。

## 本機執行紀錄

見[本機模型測試清單](local-model-runs.md)。

## Orca / OMP 日用服務

Prime 的 `local.llamacpp-inkling-prime` LaunchAgent 保留，設定為單槽 128K、Q8_0 KV、`127.0.0.1:8080`；目前停用自動啟動。手動短測用 run-prime.sh，預設 `18129`／8K。

切回前先停止 Flint，避免兩個模型同時占用統一記憶體。Prime 啟動後的 OMP 模型 ID 是 `llama.cpp/inkling-prime`。
