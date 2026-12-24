---
title: "Muse Glimmer 1.5 30B：能把本機 INT4 換成三值量化嗎？"
date: 2026-12-23
type: evergreen-note
status: active
tags: [muse, ternary, quantization, splash, apple-silicon]
review-by: 2027-01
related: [muse-glimmer-1.5.md, loyal-puli-30b.md]
---

# Muse Glimmer 1.5 30B：能把本機 INT4 換成三值量化嗎？

**能無損轉檔，也能在 Splash 1.9.1 跑，但 HCHs Hybrid 的品質不能用，保留官方 INT4 Q4_K。** [轉換器](../scripts/tq1_58_to_pq2_0.py)把三值權重改封裝成 Splash 認得的格式，主檔小 20.6%、記憶體峰值少 2.74 GiB。同題實測卻從 68/68 掉到 35/68，程式題全敗、長文全部跳針，做完一題反而更久。錯在權重，不在轉檔。

## 本機實測：Hybrid 對現役 Q4_K

2026-12-23，M4 Pro 16 核 GPU、48 GiB，兩邊都是 Splash 1.9.1、32K、單請求、INT8 KV、官方 `mmproj` 與 DFlash2，溫度 0、`low`、無快取命中。官方版直接用現役 `:8081`，混合版另開 `:8091`，依 A-B-A-B 執行，切換前釋放另一邊權重。[彙整數據](../sources/muse-glimmer-1.5-hybrid-pq2_0-benchmark.json)；題目、逐題回答與評分程式在 `~/Models/Muse-Glimmer-1.5-30B-HCHs-hybrid/bench/`。

| 答對題數 | 官方 Q4_K | Hybrid PQ2_0 |
|---|---:|---:|
| 既有客觀題 | 10/10 | 5/10 |
| 程式產生的計算與篩選題 | 40/40 | 21/40 |
| 工具呼叫 | 13/13 | 9/13 |
| Python 隱藏測試 | 3/3 | 0/3 |
| `xhigh` 排序與程式題 | 2/2 | 0/2 |

| 效能 | 官方 Q4_K | Hybrid PQ2_0 |
|---|---:|---:|
| 主檔（GB） | 15.69 | 12.46 |
| 引擎記憶體峰值（GiB） | 22.37 | 19.62 |
| 繁中生成（tok/s，六次中位數） | 23.69 | 27.14 |
| 16K 預填（tok/s，兩次平均） | 347.1 | 346.8 |
| 40 題每題耗時（秒，中位數） | 5.92 | 8.00 |
| 40 題每題輸出（tokens，中位數） | 226 | 298 |

- **錯在算術和結構。** 篩選、水槽題各 10/10，但訂單加總 0/10、日期推算 1/10。兩份 Python 少了右括號，無法編譯；另一份思考跳針到 4,096 tokens 上限。三篇長文都在重複同一句，不重複的 12 字片段只占 1–2%，官方版為 94–98%。
- **繁中只快 15%，整題卻較慢。** 40 題的草稿採用率由 77% 降到 69%，思考又較長，抵銷了較小的權重。六次繁中量測為 192 tokens 截斷，不代表長文可用。
- **16K 流水帳** 三筆檢索兩邊都對，但混合版兩次都把淨入庫量算成 −116，正解 −337。這題另計，不在 68 題內。
- **預填沒有變快。** 兩邊都靠 Neural Engine 分擔前饋層；混合版關掉後，16K 預填由 346 降到 114 tok/s。
- **Neural Engine 會放大工具錯誤。** 同 13 題開啟時三次都是 9/13，關閉後單次 12/13，仍有一題三個 `read_file` 的參數全空。官方版在開啟時 13/13。
- **圖卡題** 兩邊都判定不可發布，也抓到 `TODO 123` 與標題損壞；只測一張。兩邊都沒有聽從工具結果中夾帶的指令，只有兩題，不足以證明安全。
- **評分調整：** 跑完後發現工具評分把 `100.0` 判成不等於 `100`，並把「缺日期時先查筆記」判錯，已對兩邊用同一規則重評。其餘標準未改。

### 為什麼確定不是轉檔弄壞？

1. **整檔反編。** 轉換後從磁碟重讀，104 個張量還原成 base-3，與來源逐位元組相同；其餘 627 個張量原樣相符。來源全檔 SHA-256 與 HF 登記值一致。
2. **換引擎錯得一樣。** 將同一批三值碼與縮放值裝進上游 `TQ2_0`，用 llama.cpp 1.1.0 重跑，不掛草稿、不用 Neural Engine。20 題計算仍只對 2 題，其中 13 題連思考過程與答案都和 Splash 逐字相同，`patch` 也出現同一個語法錯誤。
3. **下一詞分布本來就偏離。** 以官方 Q4_K 為基準，各取 16 段 × 1,024 tokens：

| llama.cpp 1.1.0 | 官方 PPL | Hybrid PPL | 平均 KL 散度 | 首選 token 相同 |
|---|---:|---:|---:|---:|
| 本庫繁中筆記 | 9.74 | 18.94 | 0.782 | 64.0% |
| Python 標準函式庫原始碼 | 1.92 | 3.43 | 0.582 | 77.4% |

作者只用 1,536 個 tokens 校準縮放值，三值碼本身沒有重訓。`[INFERENCE]` 要救品質需要更多校準資料、連同三值碼一起訓練，或只換少數層；光改封裝沒有幫助。

### 轉換器怎麼用

```sh
python3 scripts/tq1_58_to_pq2_0.py SOURCE.gguf OUTPUT.gguf --sha256 HEX
```

只需 numpy，本機轉換加驗證 28 秒。只收 `TQ1_58`，不處理其他三值格式；驗證未過就不留下輸出檔。測試：在 `scripts/` 執行 `python3 -m unittest test_tq1_58_to_pq2_0`。載入時用 `splash serve --model-dir OUTPUT.gguf --mmproj … --draft-model …`。

## 現役 Splash 能直接跑嗎？

**現成的 HCHs 三值 GGUF 不能直接載入，要先改封裝。** [現役服務](https://github.com/colaman7014/muse-knowledge-base/blob/main/notes/splash-qwen4-omp.md)在 `127.0.0.1:8081`，32K、單請求、INT8 KV、含視覺與草稿。這次唯讀解析 HF 快取中的 [Meta `916bf4e` 主檔](https://huggingface.co/api/models/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa)，並以 HTTP Range 讀取 [HCHs Hybrid `713d102`](https://huggingface.co/api/models/HCHs/Muse-Glimmer-1.5-30B-INT4-FFN-1.58bit-Hybrid-GGUF/tree/713d102135d4cdb972793fca476748eb6130ddbf) 文字版檔頭。未執行作者的程式。

| 比對 GGUF v3 檔頭 | 本機 Meta INT4 | HCHs Hybrid |
|---|---:|---:|
| 文字主檔 bytes | 15,686,273,440 | 11,649,811,616 |
| 名稱、形狀相符的張量 | 731 | 731 |
| F32 正規化張量 | 313 | 313 |
| Q4_K／Q4_1 矩陣 | 418 個 Q4_K | 314 個 Q4_1 |
| 自訂 `TQ1_58` 矩陣 | 0 | 104 個，僅 FFN 的 gate 和 up |

[Splash 1.9.1 的型別表](https://github.com/incoai/splash/blob/4250b8664936b2cfb21d556bea517c9dfe1961a8/runtime/model/GgufFile.hpp#L44-L65)列有 `PQ2_0`（142），沒有 HCHs 的 `TQ1_58`（144），也沒有上游 `TQ1_0`、`TQ2_0`。[讀檔器遇到未知型別就拒絕](https://github.com/incoai/splash/blob/4250b8664936b2cfb21d556bea517c9dfe1961a8/runtime/model/GgufFile.cpp#L270-L279)。這是由檔頭與原始碼判定，不是本機啟動報錯。副檔名、模型架構與張量形狀相同仍不夠。

### 為什麼改封裝不會損失數值？

[HCHs 的一個區塊](https://huggingface.co/HCHs/Muse-Glimmer-1.5-30B-INT4-FFN-1.58bit-Hybrid-GGUF/blob/713d102135d4cdb972793fca476748eb6130ddbf/quantization_report.json#L18-L46)含 256 個三值碼，共用一個 FP16 縮放值 `d`。Splash 所讀 [PQ2_0 的排列](https://github.com/incoai/splash/blob/4250b8664936b2cfb21d556bea517c9dfe1961a8/runtime/metal/kernels/shared/gguf_repack.metal#L163-L171)是每 128 個 2-bit 碼配一個 FP16 縮放值，[解碼公式](https://github.com/incoai/splash/blob/4250b8664936b2cfb21d556bea517c9dfe1961a8/runtime/metal/kernels/common/quant_formats.h#L562-L574)同為 `d × (code − 1)`。所以可將一塊拆成兩塊，兩邊沿用同一個 `d`，只用碼 0、1、2，不重新求取權重。

- **先抽樣、後整檔：** 動工前先抽六列、39,936 個值比對，[差異為 0](../sources/muse-glimmer-1.5-ternary-samples.json)；整檔結果見上節。
- **代價：** 每 256 個值從 53 增至 68 bytes，主檔由 11.65 變成 12.46 GB（12,459,711,328 bytes）。
- **不能只改型別編號。** 轉換器會重排資料、重算偏移，並移除描述舊格式的 metadata。此處未旋轉權重，不應另加 Prism 的旋轉參數。[Splash 的旋轉模式](https://github.com/incoai/splash/blob/4250b8664936b2cfb21d556bea517c9dfe1961a8/docs/models.md#L1076-L1098)限定 1,024 點，不能拿來跑 [Ryma 的 FWHT-512、P100 專用版](https://huggingface.co/Ryma/Muse-Glimmer-1.5-30B-p100-ternary-GGUF/blob/4204bbdb09bace469862c4315006c1705aad5f84/README.md)。[g023 的 PTQ1_0](https://huggingface.co/g023/Ternary-Muse-Glimmer-1.5-30B-PTQ1_0/tree/4599f995cf43cda527a17b59b88283422fbc4a6a)也不是 PQ2_0。

## 若改用其他量化工具

- **從 BF16 另做：** [官方 12 個 Safetensors 分片](https://huggingface.co/api/models/meta-models/Muse-Glimmer-1.5-30B/tree/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa)共 59,553,432,752 bytes（含視覺），已超過本機 48 GiB。整份常駐再加校準資料不可行；可考慮逐層讀取、另留輸出和暫存空間。不要把 [llama.cpp 的 `--allow-requantize`](https://github.com/ggml-org/llama.cpp/blob/b580dc116e822c85138c7dfcfc396ec60645cb23/tools/quantize/quantize.cpp#L130-L133)視為恢復原精度。
- **標準 TQ GGUF：** [上游 llama.cpp 的 Glimmer 轉換器](https://github.com/ggml-org/llama.cpp/blob/b580dc116e822c85138c7dfcfc396ec60645cb23/conversion/muse_glimmer.py#L26-L30)與 [TQ 量化入口](https://github.com/ggml-org/llama.cpp/blob/b580dc116e822c85138c7dfcfc396ec60645cb23/ggml/src/ggml-quants.c#L2332-L2441)可作實驗起點。本機矩陣列寬 6,656、4,096、19,968 均可整除 256。TQ1_0、TQ2_0 都以區塊最大絕對值縮放後取整，主要差在封裝，不是 HCHs 的校準法。兩者有 [Metal 矩陣核心](https://github.com/ggml-org/llama.cpp/blob/b580dc116e822c85138c7dfcfc396ec60645cb23/ggml/src/ggml-metal/kernels/mul_mm.metal#L794-L795)，但 [TQ1_0 不支援 Metal 的 GET_ROWS](https://github.com/ggml-org/llama.cpp/blob/b580dc116e822c85138c7dfcfc396ec60645cb23/ggml/src/ggml-metal/ggml-metal-device.m#L2058-L2099)，應保留[預設混合精度的嵌入表與輸出頭](https://github.com/ggml-org/llama.cpp/blob/b580dc116e822c85138c7dfcfc396ec60645cb23/src/llama-quant.cpp#L595-L644)。這是另一個引擎，不代表 Splash 支援。
- **MLX：** [原生 `quantize(bits=2)`](https://ml-explore.github.io/mlx/build/html/python/_autosummary/mlx.core.quantize.html#quantize-modes)預設是四級仿射量化，不會自動產生三值碼、校準或 Puli 的打包格式。若目標只是省空間而不想開發轉換器，[bartowski 的 Q3_K_M](https://huggingface.co/api/models/bartowski/Muse-Glimmer-1.5-30B-GGUF/tree/3c3ccdaf7ac7a143554f67852ad2979e7ceb3733)主檔 13.96 GB，實讀檔頭僅有 F32、Q3_K、Q4_K、Q5_K、Q6_K，均在 Splash 型別表內；可當非三值對照，未確認整模啟動與品質。

## 三值量化需要重新訓練嗎？

「三值」指權重代碼只有 `−1、0、+1`。`log₂(3) ≈ 1.585` 是每個三值符號的理論位元數，不是整個模型的平均位元數。例如 [HCHs 的格式](https://huggingface.co/HCHs/Muse-Glimmer-1.5-30B-INT4-FFN-1.58bit-Hybrid-GGUF/blob/713d102135d4cdb972793fca476748eb6130ddbf/quantization_report.json#L18-L36)每 256 個代碼用 51 bytes，再加 2 bytes 的 FP16 縮放值，合計 **1.65625 bits/weight**；保留較高精度的矩陣另計。

- **已有 BF16：可以做訓練後量化（PTQ）。** [PT²-LLM 論文](https://proceedings.iclr.cc/paper_files/paper/2026/file/13becb43369ef8c50eb00da399bd1488-Paper-Conference.pdf)與[作者的量化器](https://github.com/XIANGLONGYAN/PT2-LLM/blob/9e943e68bdb27469929a4fe7e5720926b9d952d7/pt2_llm/quantizer.py#L46-L134)交替求三值代碼、縮放與偏移，再用校準資料的啟用值，讓量化層輸出接近原層。不用重訓模型，但也不是每個權重直接四捨五入。[該版載入器](https://github.com/XIANGLONGYAN/PT2-LLM/blob/9e943e68bdb27469929a4fe7e5720926b9d952d7/quantize.py#L35-L62)只列 OPT、Llama、Qwen；[作者說明](https://github.com/XIANGLONGYAN/PT2-LLM/blob/9e943e68bdb27469929a4fe7e5720926b9d952d7/README.md#-usage)要求 NVIDIA GPU，`--save` 儲存模擬量化結果。套到 Glimmer 還得接上它的模型結構、實際打包與推論核心。
- **原生 BitNet：訓練時就用三值。** [Microsoft BitNet b1.58 2B4T 技術報告 §1–3](https://arxiv.org/html/2504.12285v2#S2)用 `BitLinear` 取代一般線性層，前向運算按權重絕對值平均縮放後三值化，啟用值按 token 量化成 INT8。這個 2B 模型從頭用 4 兆 tokens 訓練；其成績不能當作 Glimmer 轉檔後的預期表現。
- **Loyal Puli：有推論成品，沒有可套用的訓練流程。** [首版模型卡](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/README.md#size)記載訓練第 72 輪、每 128 個權重學一個縮放值、每 16 個另有增益。[發布檔案](https://huggingface.co/api/models/LoyalAI/Loyal-Puli-30B/tree/4050012f91e3fb088446b4938b4fbb3553564bc0?recursive=true)有推論和解包程式；[`packT`](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/codec.py#L20-L39)只是把**已決定的**五個三值碼塞進一個 byte，不會從 BF16 求出代碼、縮放與增益。[打包紀錄](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/pack.json)與模型卡的基底版本也[不一致](loyal-puli-30b.md#發表時間與基底版本)，不能當成已重現的 1.5 量化實驗。

## Glimmer 1.5 本身的品質證據

**若自行量化，首選 [Meta 1.5 BF16](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa/README.md#optimized-for-local-deployments) 作為起點，保留[官方 Q4_K](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/blob/916bf4e6737f6e99751310a7d4c569f21da516aa/README.md)當部署對照。** Meta 的 INT4 是從 BF16 做量化感知蒸餾（QAD）的結果；把 Q4_K 展開成浮點數仍是那組 INT4 的近似值，無法還原蒸餾前的權重。從 INT4 再做三值是可行的另一條路，不等同從 BF16 做 PTQ。

**從高精度權重出發。** [strangehuman 的 1.5 RWHT 實驗](https://huggingface.co/strangehuman/Muse-Glimmer-1.5-30B-RWHT/blob/f99bf1e5acaa36eec4afe573c45917f7d503443d/README.md)移除視覺，只把前饋網路（FFN）的矩陣三值化，注意力用 4-bit、詞嵌入與輸出頭用 INT8。作者標為 PTQ，但仍用了旋轉、GPTQ、低秩誤差補償與逐層 30 步 AdamW 修正。各取 8 段、每段 1,024 tokens，WikiText-2 驗證集困惑度（PPL，越低越好）從原版 **5.2670 → 12.1217**，xLAM 工具呼叫文本 **1.6889 → 2.8665**。後者不是工具成功率；同頁 24 題工具測試用的是 Qwen3-1.7B，不是 Muse。

**最接近現役的對照。** HCHs 從 [Meta 1.5 INT4](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4/tree/a40eef960bfbb0afd41ced4ba1fc168f46d968bf) 出發，以官方 Q4_K 的 FFN 輸出為目標，在 1,536 個訓練 tokens 上固定三值碼、[只訓練縮放值](https://huggingface.co/HCHs/Muse-Glimmer-1.5-30B-INT4-FFN-1.58bit-Hybrid-GGUF/blob/713d102135d4cdb972793fca476748eb6130ddbf/scripts/qat_hybrid_scales.py#L92-L118)。[作者的同批測試](https://huggingface.co/HCHs/Muse-Glimmer-1.5-30B-INT4-FFN-1.58bit-GGUF/blob/0798d1b1c4c0b8227d1dffd5687c74a70e2ad85e/README.md#quality)用 Radeon 8060S、FlashAttention、FP4 KV，WikiText-2 測試集 32 段 × 512 tokens：

| 52 層 FFN 怎麼處理 | 每層縮放值訓練步數 | PPL | 相對官方輸出的 KL 散度（越低越接近） |
|---|---:|---:|---:|
| 官方 Q4_K | — | 6.305 | 0 |
| [僅 gate、up 三值，down 保留 INT4](https://huggingface.co/HCHs/Muse-Glimmer-1.5-30B-INT4-FFN-1.58bit-Hybrid-GGUF/blob/713d102135d4cdb972793fca476748eb6130ddbf/quantization_report.json#L49-L64) | 40 | 9.88 | 0.572 |
| [gate、up、down 全三值](https://huggingface.co/HCHs/Muse-Glimmer-1.5-30B-INT4-FFN-1.58bit-GGUF/blob/0798d1b1c4c0b8227d1dffd5687c74a70e2ad85e/quantization_report.json#L18-L57) | 30 | 19.38 | 1.325 |

同一作者另報告[未校準的直接三值化 PPL 為 64.70](https://huggingface.co/HCHs/Muse-Glimmer-1.5-30B-INT4-FFN-1.58bit-Hybrid-GGUF/blob/713d102135d4cdb972793fca476748eb6130ddbf/docs/muse-glimmer-tq1_58.md#L210-L230)。[全 FFN 版](https://huggingface.co/api/models/HCHs/Muse-Glimmer-1.5-30B-INT4-FFN-1.58bit-GGUF/tree/0798d1b1c4c0b8227d1dffd5687c74a70e2ad85e)文字檔雖只有 8.76 GB，作者也觀察到跳針和聊天格式破壞。本機實測顯示，保留 `down_proj` 的混合版同樣跳針。兩種校準步數不同，不能單獨歸因於這個投影。兩位作者使用的資料切分、段長與基準不同，不能跨實驗排名，更不能把 PPL 換算成任務正確率或 M4 Pro 加速比。

## 下一個三值版本要過什麼門檻？

1. **先確認來源。** 本次測試前查詢，[HCHs Hybrid 掃描](https://huggingface.co/api/models/HCHs/Muse-Glimmer-1.5-30B-INT4-FFN-1.58bit-Hybrid-GGUF/revision/713d102135d4cdb972793fca476748eb6130ddbf?securityStatus=true)為 `scansDone=false`，不可當成通過。固定版本、核對全檔 SHA-256，離線另存新檔，不覆蓋官方快取。
2. **先看 KL，再跑題。** 用 llama.cpp 量對官方 Q4_K 的 KL 與首選 token 相同率，十幾分鐘就能淘汰。這次的 0.58–0.78 已足以造成上述退步；合格線尚未有資料可定。
3. **再跑同一套 68 題與三篇長文。** 有 Neural Engine 與沒有都要測。程式、算術、工具任一類明顯退步，或長文跳針，就留官方 Q4_K。
