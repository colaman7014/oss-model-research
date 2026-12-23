---
title: "UkisAI Swift-Qwen4-35B-A3B：權重、相容性與評測"
type: evergreen-note
status: active
tags: [qwen4, post-train, gguf]
related: [qwen4-fable-5-coding-distill.md, mistral-5-nano.md]
---

# UkisAI Swift-Qwen4-35B-A3B：權重、相容性與評測

這是 UkisAI 對 `Qwen/Qwen4-35B-A3B` 做後訓練的衍生模型，不是原版 Qwen，也不是 Swift 程式語言。`35B` 是主幹規模，`A3B` 約為每 token 啟用的參數量，不等於要下載的權重；架構還有約 20B 的 n-gram 嵌入表（PLE／Engram）與 2B 的 MTP 模組。[UkisAI 模型卡](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B/blob/b4be5d497ee6c2ac6312aa32f88fdfead364422e/README.md)｜[Qwen 原版模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B#model-overview)

## 官方權重與存取

下表是 Hugging Face 固定 revision 的檔案大小合計，不是常駐記憶體；GB 為十進位、GiB 為二進位。連結指向提供檔名、大小與頂層 `gated` 的 revision API。

| HF 模型 ID | 格式與權重大小 |
|---|---|
| [`ukisai/Swift-Qwen4-35B-A3B`](https://huggingface.co/api/models/ukisai/Swift-Qwen4-35B-A3B/revision/b4be5d497ee6c2ac6312aa32f88fdfead364422e?blobs=true) | BF16：34 檔，共 **113,646,721,944 B／105.84 GiB**。除了 33 個編號分片，[索引](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B/blob/b4be5d497ee6c2ac6312aa32f88fdfead364422e/model.safetensors.index.json)也引用 `model-00011-weights.safetensors`，不是可省略的重複檔。 |
| [`ukisai/Swift-Qwen4-35B-A3B-GGUF`](https://huggingface.co/api/models/ukisai/Swift-Qwen4-35B-A3B-GGUF/revision/660ec6cb76afef682697c24d03c331ee2d9c0d05?blobs=true) | Q4_K_M **35,184,586,912 B／32.77 GiB**；Q4_K_XL **33.75 GiB**；Q8_0 **55.87 GiB**。每個量化檔組的第二片是 PLE 表。文字推論不需額外的 `mmproj-BF16.gguf`（902,822,016 B／0.84 GiB）。[原廠 GGUF 說明](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GGUF/blob/660ec6cb76afef682697c24d03c331ee2d9c0d05/README.md#gguf-files) |
| [`ukisai/Swift-Qwen4-35B-A3B-GSQ-RCO-GGUF`](https://huggingface.co/api/models/ukisai/Swift-Qwen4-35B-A3B-GSQ-RCO-GGUF/revision/e7d39139c8de44ba535ae9b10c56bfa34870f160?blobs=true) | 四種量化，每組兩片合計 **54.35–57.57 GB／50.61–53.62 GiB**；13.39–16.61 GB 只是第一片，還有 40.96 GB BF16 PLE。原廠支援讓 PLE 由 SSD 映射，或另用 Q8_0 表（21.76 GB）；不能把第一片大小當成完整下載量。[原廠 GSQ-RCO 說明](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GSQ-RCO-GGUF/blob/e7d39139c8de44ba535ae9b10c56bfa34870f160/README.md) |
| [`ukisai/Swift-Qwen4-35B-A3B-MLX-4bit`](https://huggingface.co/api/models/ukisai/Swift-Qwen4-35B-A3B-MLX-4bit/revision/128dfe69b4d6847795f60bc70ebced8ba08907c9?blobs=true) | Affine、group 64；8 個 Safetensors 共 **33,852,758,479 B／31.53 GiB**。包括命名不同的 `model-00008-of-00008.safetensors`；另附的 0.90 GB GGUF 投影器不算 MLX 權重。[原廠 MLX 說明](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-MLX-4bit/blob/128dfe69b4d6847795f60bc70ebced8ba08907c9/README.md#how-to-use) |
| [`ukisai/Swift-Qwen4-35B-A3B-MLX-6bit`](https://huggingface.co/api/models/ukisai/Swift-Qwen4-35B-A3B-MLX-6bit/revision/d3c080c446d5fb9aca5e5c90c21d07ef69f1fbd2?blobs=true)／[`ukisai/Swift-Qwen4-35B-A3B-MLX-8bit`](https://huggingface.co/api/models/ukisai/Swift-Qwen4-35B-A3B-MLX-8bit/revision/d918ff7075dc66512eee570083dd86457ddc8c74?blobs=true) | 分別是 10 檔 **47,726,581,396 B／44.45 GiB**、13 檔 **61,600,405,500 B／57.37 GiB**（只計 Safetensors）。 |

**授權與 gate 是兩回事。** 原廠權重採 [Apache-2.0](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B/blob/b4be5d497ee6c2ac6312aa32f88fdfead364422e/LICENSE)，衍生與轉散布須遵守授權及保留適用聲明。查核時，雖然 BF16、MLX 的模型卡前置資料仍寫 `gated: true`，HF API 的頂層 `private`／`gated` 均為 `false`；未登入的 BF16、GGUF Q4_K_M、MLX 4／6／8-bit 分片解析要求均收到下載轉址，MLX 4-bit 原版與社群版的匿名小範圍請求實際回傳 `206`。這不是供應商永遠不設 gate 的保證。

## 在 Apple Silicon 上執行：相容性與信任

- **官方 GGUF 是這台 48 GiB Mac 最直接的測試路徑。** 用包含 [`llama.cpp#33626`](https://github.com/ggml-org/llama.cpp/pull/33626)（合併 commit `74e7f44650e2`）或更新的 Qwen4／`qwen4exp` 支援版本。下載同一 revision、同一量化的兩片，交給 `llama-server -m` 第一片；文字測試從短 context 開始，圖像才加 `--mmproj`。不需要執行 HF repo 的 Python；仍應固定 revision 並使用可信的 runtime。32.77 GiB 只是 Q4_K_M 檔案大小，不保證 Metal、KV cache、系統與工作緩衝區同時放得下，更不代表能用原廠評測的 context。BF16／Q8_0／MLX 8-bit 權重本身已超過 48 GiB，MLX 6-bit 全駐留餘裕也很小。
- **官方 MLX 可以直接下載，不等於能直接在 Splash 跑。** 原廠稱未改動的 MLX 檔由 UkisAI 的 Swift MLX runtime 執行，但該模型卡沒有可重現的公開安裝或啟動步驟。Python `mlx-lm` 的 [`qwen4_moe` 支援 PR](https://github.com/ml-explore/mlx-lm/pull/2140)仍開啟，其中列的是基底模型與其轉檔，非這個 UkisAI checkpoint。[Splash #1172](https://github.com/incoai/splash/issues/1172)記錄 1.8.0 會辨識官方 4-bit 卻因 F16 affine scale 拒絕載入；[Splash 維護者](https://github.com/incoai/splash/issues/1173#issuecomment-7662508986)在 1.8.1 重現 4／6／8-bit 同一錯誤。這是權重格式與載入器的相容問題，不是 HF 存取權限錯誤。
- **Splash 的替代 checkpoint 是第三方重打包。** [`blackfan23/Swift-Qwen4-35B-A3B-MLX-4bit-patched`](https://huggingface.co/blackfan23/Swift-Qwen4-35B-A3B-MLX-4bit-patched/blob/f1dc7f282f589b8950324fb63dfcbf6329897ef6/README.md#mlx-affine-compatibility-patch-blackfan23) 固定 revision `f1dc7f282f589b8950324fb63dfcbf6329897ef6`，8 個 Safetensors 共 **33,852,789,888 B**（[API](https://huggingface.co/api/models/blackfan23/Swift-Qwen4-35B-A3B-MLX-4bit-patched/revision/f1dc7f282f589b8950324fb63dfcbf6329897ef6?blobs=true)）。抽查檔頭確認 scale／bias 從 F16 轉為 BF16（重新捨入），`conv1d.weight` 從 `[8192,1,4]` 變成 `[8192,4,1]`。發布者聲稱 packed 4-bit 權重及 conv1d 的資料位元組沒變，這不是完整逐張量驗證；HF 檔案清單的 Python blob ID 未變，`tiktoken.model` 內容 SHA-256 也相同。[Splash 使用者](https://github.com/incoai/splash/issues/1172#issuecomment-7633611584)回報同樣的本地修改在 1.8.0 可跑，不能當成原廠認證或圖像、工具、長上下文都已驗證。
- **BF16 vLLM 與託管 API 不同。** 原廠 vLLM 指令用 `--trust-remote-code`；固定 revision 的 [tokenizer 設定](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B/blob/b4be5d497ee6c2ac6312aa32f88fdfead364422e/tokenizer_config.json)和 [processor 設定](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B/blob/b4be5d497ee6c2ac6312aa32f88fdfead364422e/processor_config.json)確實指向 repo 的 Python 類別。Safetensors 本身不代表整條載入流程不執行程式碼；依 [Transformers 建議](https://huggingface.co/docs/transformers/main/models#custom-models)先審查程式碼並鎖定 revision。另查 [UkisAI 公開 API 模型目錄](https://developers.ukisai.com/api/config)，未列出這個 checkpoint 的模型 ID，不能把其他 Swift 託管模型視為同版。

## 原廠評測能說明什麼

- **「少 54.2%」限於 Terminal-Bench 2.1 的思考 token 中位數**；平均為 64,977 → 33,687（少 48.2%），分數 **70.11% → 約 77.12%**。這是每次試驗跨 agent 多輪加總，非每秒 token 或端到端加速幅度。主表比較原版 Qwen 和 Swift 的 **BF16／vLLM／`xhigh`**：Terminal-Bench 每題 5 次、每次輸出預算 200,000 tokens、context 262,144；DeepSWE v1.1 每題 3 次、同 context，分數 52.21% → 53.39%。這不是 Qwen 另做的 1M-context 結果。[原廠模型卡](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B/blob/b4be5d497ee6c2ac6312aa32f88fdfead364422e/README.md#benchmarks)｜[配置](https://github.com/UkisAI/Benchmark_configs)｜[原始紀錄](https://github.com/UkisAI/Swift-Qwen4-35B-A3B-evals)
- 其他主表結果：LiveCodeBench 65.03% → 72.16%、AIME 2026 94.00% → 95.33%，但 MMLU-Pro 84.91% → 84.48%。不要一概稱每個單輪評測都做五個 seed：原始紀錄列出 LiveCodeBench 3 個、C-Eval 1 個。`low` 下的 GPQA-Diamond 分數也低於基底（84.24% → 82.22%）。
- **量化版另有的原廠任務分數僅是 GPQA-Diamond**（5 seeds、`xhigh`、100k 輸出上限）：BF16 **87.17%**、llama.cpp Q8_0 **85.96%**、Q4_K_M **83.94%**；MLX 卡上的主表沿用 BF16，而非 MLX 實測。同頁的大小欄列 BF16 **105.1 GiB**、Q4_K_M **33.6 GiB**，不是目前固定 revision 的權重清單：BF16 為 **105.84 GiB**，Q4_K_M 兩片為 **32.77 GiB**（加獨立投影器才是 **33.61 GiB**）；評測紀錄未明示該大小是否含投影器。GGUF 卡另列的 KLD 是下一 token 分布差異，不是任務正確率或本機速度。[量化原始紀錄](https://github.com/UkisAI/Swift-Qwen4-35B-A3B-evals/tree/main/10-quantized-gguf)｜[GGUF KLD](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GGUF/blob/660ec6cb76afef682697c24d03c331ee2d9c0d05/README.md#quantization-quality--full-18-quant-kld-vs-swift-bf16-parent)

## 本機實測：M4 Pro 48 GiB

Apple M4 Pro（16 核 GPU）、Metal、macOS 27.3。兩個後端都使用同一份官方 Q4_K_M 文字權重（`660ec6cb76afef682697c24d03c331ee2d9c0d05`），兩個分片均通過 HF LFS SHA‑256 核對。逐一啟動後端；context 8,192、單請求、temperature 0，未載入視覺投影器。

| 後端 | 啟動至可用 | 首 token 中位數 | 生成速度中位數（範圍） | 192 tokens 總耗時中位數 |
|---|---:|---:|---:|---:|
| Splash **1.8.0**（DFlash2） | 21.95 s | **152 ms** | **66.70 tok/s**（63.05–73.24） | 3.02 s |
| llama.cpp **1.1.1**（`1579b0254`，未啟用草稿） | 10.53 s | **334 ms** | **42.77 tok/s**（42.76–42.85） | 4.80 s |

首 token 由本機 SSE 用戶端計時；生成速度取各伺服器回傳的 `timings.predicted_per_second`。測速是三個繁中技術說明題（資料庫選型、內容雜湊與備份、複合索引），輸入 63–69 tokens、prompt cache 命中 0、`reasoning_effort=none`，都在 192 個輸出 tokens 達上限。啟動時間各量一次，未清 OS 檔案快取；不是冷碟讀取基準。兩個後端的草稿設定不同，結果比較的是這兩套可用設定，不是純核心速度。

- **正確輸出驗證：** 兩套的 `17 × 19` 都回 `323`。`low` 推理題（找 ≥100 的最小整數，除以 7 餘 3、除以 11 餘 5）都回 `115`；第一個答案 token 分別在 Splash **0.92 s**、llama.cpp **3.36 s** 收到。單題不能外推推理品質或 `xhigh` 效能。
- **記憶體：** Splash `/status` 記錄的 Metal 配置峰值 **23.18 GiB**，不是整機記憶體；**10.73 GiB** 的 PLE 表留在 SSD、按需讀取，列快取配置約 **199 MiB**。
- **舊版實測失敗：** 本機原有的 llama.cpp **1.1.0**（`171527522`）對同一權重報 `unknown pre-tokenizer type: 'qwen4'`；1.1.1 用獨立解包的 Homebrew bottle 測試，未替換已安裝版本。MLX 原版與修補版只抽查檔頭，未跑生成；圖片及並行請求未測。長上下文另見下方的 Splash 補測。

### 重跑

重跑時，只下載 `Q4_K_M` 目錄的兩個分片，不要抓整個 GGUF repo：

```bash
hf download ukisai/Swift-Qwen4-35B-A3B-GGUF \
  --revision 660ec6cb76afef682697c24d03c331ee2d9c0d05 \
  --include 'Q4_K_M/*.gguf'
```

```bash
hub="${HF_HUB_CACHE:-${HF_HOME:-$HOME/.cache/huggingface}/hub}"
weights="$hub/models--ukisai--Swift-Qwen4-35B-A3B-GGUF/snapshots/660ec6cb76afef682697c24d03c331ee2d9c0d05/Q4_K_M/Swift-Qwen4-35B-A3B-Q4_K_M-00001-of-00002.gguf"
draft="$hub/models--incoai--Qwen4-35B-A3B-DFlash2/snapshots/c5a9152602aa9af9165e518f1df3aa09688217fe"

splash serve --model local/swift-qwen4 --model-dir "$weights" \
  --draft-model "$draft" --language-only --offline \
  --host 127.0.0.1 --port 59639 --max-context 8192 \
  --max-concurrent-requests 1 --max-cache-disk 0 --no-webui
```

或使用 llama.cpp 1.1.1（同一個 shell、先停止 Splash，避免同時載入）：

```bash
llama-server -m "$weights" --alias local/swift-qwen4 \
  --host 127.0.0.1 --port 59639 -ngl 999 -fa on -c 8192 -np 1 \
  --jinja --no-cache-prompt
```

## Splash 長上下文與程式生成

同一份官方 GGUF Q4_K_M、Splash 1.8.0＋DFlash2、M4 Pro 48 GiB。服務使用 `--max-context 128K --max-concurrent-requests 1 --max-cache-disk 0`，`/v1/models` 回報 `131072`，文字模式。重跑時把上方 Splash 指令的 `--max-context` 改為 `128K`、`--port` 改為 `8000` 並移除 `--no-webui`，即可使用 [本機聊天介面](http://127.0.0.1:8000/)。

### 長上下文

三筆目標收據混在合成倉庫流水帳約 5%、50%、95% 處。模型需依指定的非原始順序逐筆回傳核對碼與貨架；兩欄都完全相符才算命中。每種長度一次、不共用 prompt cache、關閉思考。輸入 token 數先由 `count_tokens` 取得，再與生成回應的 `usage` 核對。

| 實際輸入 tokens | 精確命中 | 首 token | Prefill tok/s | Metal 配置峰值 |
|---:|---:|---:|---:|---:|
| 16,400 | 3/3 | 21.42 s | 765.74 | 23.21 GiB |
| 65,551 | 3/3 | 91.29 s | 718.05 | 23.94 GiB |
| 122,895 | 3/3 | 176.87 s | 694.87 | 25.26 GiB |

122,895-token 請求完整回應耗時 177.16 s，無截斷。這測的是精確查找與順序遵循，不代表長文理解、跨文件推理或滿 131,072 tokens 的實測。Metal 峰值不是整機 RAM。

### Python 程式生成

每題獨立一輪、temperature 0、`reasoning_effort=low`、思考上限 448 tokens。由 Python 3.12 執行原始模型輸出，固定邊界案例搭配每題 100 個固定種子的隨機案例。耗時是本機 API 從送出到完整收到程式碼，不含測試執行。

| 題目 | 首次測試 | 首次生成 | 回饋後重試 |
|---|---|---:|---|
| `first_slot`：從可能重疊的半開區間找最早空檔 | 第一個案例拋 `TypeError`：把 `None` 和整數比較 | 6.70 s | 提供失敗輸入與錯誤後，重寫耗時 6.77 s，通過原本的 108/108 |
| `merge_events`：惰性合併時間序列 | 104/104，含無限來源、同時間戳與不可排序的 payload | 7.03 s | 不需重試 |
| `schedule_batches`：依賴關係與容量限制下的分批排程 | 108/108，含循環、未知依賴與重複依賴 | 7.24 s | 不需重試 |

首次作答 2/3 題通過；回饋一次後三題都通過。這是獨立函式的小型測試，未測大型 repo 修改或跨檔除錯。

## OpenCode repo 修改與測試對照

OpenCode 2.5.1 由官方 npm 套件 `@opencode/cli` 安裝。`splash opencode --port 8000` 的私有 OpenCode server 可選 `splash/local/swift-qwen4`，實測 API 走 `http://127.0.0.1:8000/v1`，沒有更改全域預設模型。

```bash
splash opencode --port 8000
# 或明確指定推理檔位：
splash opencode --port 8000 -- run --model 'splash/local/swift-qwen4#low' '請檢查目前 repo 的測試指令'
```

### 對照設計

由本 repo 的 commit `528fb2170be4da3529da49ffeabdc77a3febfb12` 各自建立隔離副本。原 repo 沒有可直接跑的測試套件，因此在共同起點加入以實際品牌索引為資料的 Python CLI 與三項既有測試。任務是新增多詞查詢及 `--aliases`，處理 Unicode casefold、同名鍵合併、錯誤 exit code，並維持輸出相容。各組首輪使用同一題目與起始檔案；模型作答時看不到另外放置的 9 項獨立驗收。原工作樹未套用任何 benchmark patch。

比較基準是先前在 Splash `8080` 以 `qwen4` 別名提供的 [`JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e`](https://huggingface.co/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e/tree/84c42e3479ac9d812b433197b3a005f2da5df540)，本次用同一個固定 revision 的 7 個 MLX Safetensors 分片（32.80 GiB）。Swift 使用上文的官方 GGUF Q4_K_M（32.77 GiB）。兩套都用 OpenCode 2.5.1、Splash 1.8.0、128K context、文字模式、同一份 DFlash2 草稿與相同工具權限，逐一載入。這是兩份實際 checkpoint 的對照，不能單獨歸因於後訓練或量化格式。時間為 agent 指令總牆鐘時間，不含我另外執行驗收或準備回饋的時間。

| 工作流程 | 首輪或修正耗時 | Agent 實際跑過的測試 | 同一份獨立驗收 |
|---|---:|---:|---:|
| 原本 oQ4e＋OpenCode low | **39.75 s** | 10/10 | **9/9** |
| 原本 oQ4e＋OpenCode medium | 84.95 s | 首次 16/18，同一輪自行修正後 18/18 | **9/9** |
| Swift＋OpenCode medium | 179.50 s | 19/19 | **9/9** |
| Swift＋OpenCode low | 49.71 s | 11/11 | **8/9** |
| Swift low，給一次失敗輸入後由模型修正 | 另 39.54 s；兩輪合計 89.25 s | 12/12 | **9/9** |

測試命令皆為 `python3 -m unittest discover -s tests -v`，有 agent 工具輸出並另獨立重跑；檔案對照顯示每組只改 `tools/brand_query.py`、`tools/brand_index.py`、`tests/test_brand_index.py`。不能以各 agent 自行新增的測試數直接判定品質。

Swift low 首輪雖然自測全綠，但 `normalize_aliases` 未接入實際查詢路徑，讓只差大小寫的 alias 鍵不能合併。第二輪提供失敗輸入與預期結果，由模型自行修正並補測。Swift medium 耗時主要集中在一次改檔前的 13,708 個思考 tokens；該步約 129 秒。原本 oQ4e 的 low 在本題最快一次通過獨立驗收；medium 也比 Swift medium 快約 2.1 倍。每個模型及檔位各一次，不外推到其他 repo 任務。
