# Inkling 2 Mini pi-adapted：少做幾步，而非提高 tok/s

**值得在這台 48 GiB M4 Pro 做配對測試；先用獨立的 26.75 MB F16 LoRA，不要換掉現有 `:8080` 或先下載合併 Q8_0。** 這是針對 pi coding harness、`reasoning_effort=high` 的行為調整，不是新推論引擎、Unbound／uncensoring 版，也不是 `low`／`minimal` 防循環修正。[原始模型卡][card] · [GGUF 卡片][gguf]

## 它改了什麼

Thinking Machines 原始 Inkling 2 Mini 是基底；harness-hub 用 pi＋Harbor／HF Sandboxes rollout，在 [UltraTerminals][ultra] 的 531 個程式任務及 900 個授權相關資安任務上，以 TRL AsyncGRPO 訓練。模型卡列 step 100、rank 32、alpha 64、dropout 0，訓練獎勵含 verifier 正確性、成功後工具效率獎勵與長度懲罰。[訓練說明][card] · [PEFT config][peft]

固定 GGUF 修訂 `610e917bb610be98cbfd0873ad1f28c56775cea5`：我用限長 HTTP Range 靜態讀取 **F16 LoRA** 的 GGUF header 和 tensor descriptors，看到 `inkling2_loop`／`adapter`／`lora`，**192 個 F16 tensors = 24 層 × 4 個 q/k/v/o 投影 × A/B 兩矩陣**，rank 32、alpha 64。**192/192 的底座名稱及維度和本機 IQ4_NL 對得上**。沒有碰 experts、attention gate 或 vision weights 的 descriptor。本次不驗證 LoRA 數值、運行相容性或合併 Q8_0 內容。

## 評測：限時下較常完成，寬鬆預算沒有確定增益

| 同卡片配對 | 基底 → LoRA | 差異（百分點，95% 區間半寬） |
|---|---:|---:|
| Terminal-Bench 2.1，1 小時，avg@3 | 44.2% → **56.9%** | +12.7 ± 6.4 |
| Terminal-Bench 2.1，1 小時，pass@3 | 56.2% → **70.8%** | +14.6 ± 8.0 |
| Terminal-Bench 2.1，4 小時，avg@3（暫定） | 58.1% → 61.0% | +3.0 ± 4.7 |
| SWE-bench Pro hard 51，2 小時，單次 | 66.7% → 70.6% | +3.9 ± 14.5 |
| Terminal-Bench 4.1，10 題子集，2 小時，avg@3 | 10.0% → 10.0% | 0 |

- pi **1.7.0**、vLLM nightly runtime LoRA、HF Sandboxes、`high`、溫度 `1.0`、131K context、每回合最高 32K 輸出、100 steps。Terminal-Bench 2.1 為 89 題 × 3 次；`avg@3` 是單次平均，`pass@3` 是三次有一次成功即算過。1 小時的 267 次嘗試中，超時 **124 → 67**，提升主要在中等題。4 小時重跑的是 1 小時超時的嘗試，不是全新完整 A/B；不要把不顯著讀成證明兩者等價。Thinking Machines 的 **71.6%** 是不同 pi 版本及配置，不能跨表作為這裡的對照。[作者設定][card] · [原始基底卡][base]
- **節省的是任務工作量，不是引擎吞吐。** 4 小時 Terminal-Bench 中兩邊都三次全過的 33 題，作者報 **−22% 工具呼叫、−38% 輸出 tokens**；SWE-bench 則是兩邊皆解出且有統計的 13 題，**−33%／−40%**。1 小時 Terminal-Bench 的共同成功題平均 **17 → 10 分鐘**；不是所有題目的平均，也不是本機 GGUF 的延遲承諾。[效率口徑][card]
- 作者說有事後訓練／評測交疊檢查、也宣稱公開成功及失敗的 trajectories；查詢卡片指定 [Inkling 目錄][traces] 的公開 API 當時回 `[]`，未能獨立重算。訓練腳本連結仍未填；HF 的 [harness adapters at scale][blog] 主體是 Qwen3.8-27B，不是這份 Inkling 的實測。
- 之前的 [`preview`][preview] 是另外給 **`none`** 的 step-200 adapter，訓練配方、題數、樣本次數、溫度均不同。正式版沒有 `low`／`minimal` 的證據，亦沒測我們先前的字母題、鐘錶題或推理循環率。不把「總輸出變少」等同「不會卡住」。

## 本機選型與資安

| 形式 | 大小 | 本機用途 |
|---|---:|---|
| PEFT / vLLM LoRA safetensors | 約 53.5 MB／各一份 | 原訓練格式與 vLLM 名稱副本；不是給 llama.cpp 的 F16 GGUF |
| `Inkling-2-Mini-pi-adapted-lora-F16.gguf` | **26.75 MB** | 首選：在現有 IQ4_NL 上做無 LoRA／scale 1 的同底座比較 |
| `Inkling-2-Mini-pi-adapted-Q8_0.gguf` | **27.82 GB** | 已合併，不應再疊同一 LoRA；先不要為比較下載它 |

- **能對上形狀，不代表行為一定對。** 發布者以 `33aeb17f`（本機已有的官方 b12720）從 `vllm/` 副本轉出 LoRA，並推薦更接近基底的 Q8_0；新 [v1.1.0][llama] 包含後續 [Inkling PEFT 名稱映射 #33055][mapping]。名稱映射主要影響自行轉換；不是說已轉好的 GGUF 必須新於 b12720 才能載。先用官方隔離執行檔，不替換現行 `19bc41d`；不需要重新轉檔。mlx/Metal 專用的 mkserve 和 nanoattention 現用版本未找到這份 GGUF LoRA 的直接載入介面，不用它們來做這一輪。作者**未重跑 GGUF 評測**，更沒驗證 IQ4_NL 或 OMP。
- **安全狀態**：固定 HF 清單沒有 Python、pickle 或安裝腳本；F16 LoRA 的 AV 欄是 `safe`、整體 `queued`、Protect AI `unscanned`；合併 Q8_0 的 AV 與 Protect AI 都 `unscanned`。這不是全檔安全認證。F16 LoRA 宣告 SHA-256 `cb4e8974357f1014b161a57533e6aca626fcc55a0f4300ef61c08d671bbb78dc`；待實際下載才核對全檔。雜湊只驗內容與清單相符。模型縮短工具流程不是工具安全機制；使用 agent 時只給隔離工作區、不可讀憑證，並限制／審批工具。[固定掃描清單][scan]
- **最有辨識力的本機實驗**：先防守式 smoke test 確認同一 IQ4_NL、同一新版 llama.cpp 能載入／移除 LoRA，使用可信官方模板並檢查 `high` 的輸入。再以 pi＋OpenAI Chat Completions 在隔離的短任務做配對：同一模型量化、同一模板、同一 prompt／seed／工具、相同時限及輸出上限，分別記驗收成功、生成量、工具數、timeout、wall time。若想推到 OMP，另跑 OMP 配對；pi 的結果不移植。單模型 endpoint 可用 pi 的 [models.json][pi-models]，API 型別用作者的 `openai-completions`；最新 pi 有 [內建 llama.cpp router 支援][pi-router]，[pi-llama 外掛][plugin] 現已非必要。不要為了測模型先執行第三方 extension。


## 本機執行紀錄

見[本機模型測試清單](local-model-runs.md)。

[card]: https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted/blob/14b5b5ad446a7686eb9cc9f0accfc4e7e4cb0ec2/README.md
[gguf]: https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted-GGUF/blob/610e917bb610be98cbfd0873ad1f28c56775cea5/README.md
[scan]: https://huggingface.co/api/models/harness-hub/Inkling-2-Mini-pi-adapted-GGUF/tree/610e917bb610be98cbfd0873ad1f28c56775cea5?recursive=true&expand=true
[peft]: https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted/blob/14b5b5ad446a7686eb9cc9f0accfc4e7e4cb0ec2/adapter_config.json
[ultra]: https://huggingface.co/datasets/harness-hub/UltraTerminals
[base]: https://huggingface.co/thinkingmachines/Inkling-2-Mini
[traces]: https://huggingface.co/api/buckets/harness-hub/harness-adapters-trajectories/tree/inkling-2-mini
[blog]: https://huggingface.co/blog/harness-adapters-at-scale
[preview]: https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted-preview/blob/7788a5325f3223440e2812a02ecc7759f77f344a/README.md
[mapping]: https://github.com/ggml-org/llama.cpp/pull/33055
[llama]: https://github.com/ggml-org/llama.cpp/releases/tag/v1.1.0
[pi-models]: https://pi.dev/docs/latest/models
[pi-router]: https://pi.dev/docs/latest/llama-cpp
[plugin]: https://github.com/huggingface/pi-llama
