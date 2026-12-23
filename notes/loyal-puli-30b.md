---
title: "Loyal Puli 30B：6.9 GB 的代價，能否取代本機 Muse Glimmer 1.5？"
date: 2026-12-23
type: evergreen-note
status: active
tags: [loyal, muse, ternary, apple-silicon, security]
review-by: 2027-01
related: [muse-glimmer-1.5.md, muse-glimmer-16gb.md]
---

# Loyal Puli 30B：6.9 GB 的代價，能否取代本機 Muse Glimmer 1.5？

**保留本機 Muse Glimmer 1.5 INT4 Q4_K + Splash。** Puli 的純文字權重比現用主檔省 **8.72 GB（55.6%）**，但不能直接換檔，沒有視覺，也沒有在這台 Mac 上更快或更會用工具的證據。首版還有基底版本與校驗清單兩處矛盾，暫不接入 Bot 或有寫入權的工具。

## 發表時間與基底版本

[Loyal AI 公告原文](https://x.com/loyal/status/2135520767815405751)發於 2026-12-22 23:40:01 UTC，台灣時間 **12 月 23 日 07:40:01**。[官網](https://loyal.ai/puli)署名 12 月 22 日。公告稱「Based on Muse Glimmer 30B」，主打 6.9 GB、入門 MacBook Air 也能更快執行、可在 Loyal 試用，並以 NAL v1.0 在 Hugging Face 開放權重。[模型卡](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/README.md)說明這是仍在訓練的第一個檢查點：27.85B 參數，支援推理與工具呼叫，移除了視覺權重，**只接受文字**。

**版本有矛盾，不能把 Puli 當作已驗明來源的 1.5 量化版。**

- [HF 提交紀錄](https://huggingface.co/api/models/LoyalAI/Loyal-Puli-30B/commits/4050012f91e3fb088446b4938b4fbb3553564bc0)顯示台灣時間 12 月 23 日 07:06:54 上傳模型，08:37:47 的 [4050012](https://huggingface.co/LoyalAI/Loyal-Puli-30B/commit/4050012f91e3fb088446b4938b4fbb3553564bc0) 才把基底及評測對手明列為 **Muse Glimmer 1.5 30B**。這次只改 README，沒換權重或分數。
- 同版 [README 的 `base_model`](https://huggingface.co/LoyalAI/Loyal-Puli-30B/raw/4050012f91e3fb088446b4938b4fbb3553564bc0/README.md) 與 [pack.json](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/pack.json) 仍指向 `meta-models/Muse-Glimmer-30B`，後者更指定 [1b461a2，Meta 8 月版](https://huggingface.co/meta-models/Muse-Glimmer-30B/blob/1b461a261934254dc8f8a1cdce71687c72498b50/README.md)，並非 [12 月另發的 1.5 BF16 倉庫](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa/README.md)。[Puli 設定](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/config.json)的文字上限是 131,072 tokens，不能套用 Meta 1.5 所標的 1M+ 或圖片、影片能力。

- [Loyal 另回覆「Glimmer 1.5」](https://x.com/loyal/status/2135533762931015792)。但比對 [Puli](https://huggingface.co/api/models/LoyalAI/Loyal-Puli-30B/tree/4050012f91e3fb088446b4938b4fbb3553564bc0)、[8 月版](https://huggingface.co/api/models/meta-models/Muse-Glimmer-30B/tree/1b461a261934254dc8f8a1cdce71687c72498b50)與 [1.5](https://huggingface.co/api/models/meta-models/Muse-Glimmer-1.5-30B/tree/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa) 的 Git blob ID，`config.json`、`generation_config.json`、`tokenizer_config.json`、`chat_template.jinja`、`USAGE_POLICY.md` 五檔均與 8 月版相同、與 1.5 不同。這能確認隨附設定的來源，不能反推出訓練時用的權重或評測對手；需 Loyal 補上可追溯的訓練與評測版本。

## HF 實際權重表：8 倍怎麼算？

[固定快照 `4050012`](https://huggingface.co/LoyalAI/Loyal-Puli-30B/tree/4050012f91e3fb088446b4938b4fbb3553564bc0)｜[逐檔 CSV：檔名、bytes、HF LFS SHA-256、檔頭與張量數](../sources/loyal-puli-30b-4050012.csv)。以下依 [HF 遞迴目錄](https://huggingface.co/api/models/LoyalAI/Loyal-Puli-30B/tree/4050012f91e3fb088446b4938b4fbb3553564bc0?recursive=true)加總實體檔，不把模型卡按運算部件估算的 GB 當成檔案大小。

| 內容 | 檔數 | 每檔 bytes | 小計 bytes |
|---|---:|---:|---:|
| `embedding.st`，3-bit 詞嵌入 | 1 | 546,351,448 | 546,351,448 |
| `layer-00.st` 至 `layer-51.st`，其中 V 投影為 4-bit | 34 | 105,438,666 | 3,584,914,644 |
| 同上，V 投影保留 8-bit | 18 | 106,290,634 | 1,913,231,412 |
| `scales.st`，縮放與正規化等 | 1 | 210,271,152 | 210,271,152 |
| `head.st`，4-bit 輸出頭與最終正規化 | 1 | 714,468,712 | 714,468,712 |
| **純權重 `.st`** | **55** | — | **6,969,237,368** |
| 其餘檔案，含 tokenizer、模板、程式、圖檔與授權 | 23 | — | 29,290,010 |
| **整倉，不含外部草稿、套件與快取** | **78** | — | **6,998,527,378** |

- **不是參數砍到八分之一。** [打包紀錄](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/pack.json)是 `glimmer-ternary-v2`、`sustain_0072`。約 278.55 億個文字參數中，249.87 億個採 −1、0、+1 三值，涵蓋 52 層的 Q、輸出、注意力閘門及三個 MLP 投影；K/V、詞嵌入和輸出頭另計。[量化說明](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/README.md#size)
- [解包程式](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/unpack.py)預期展開為 627 個 BF16 張量、55,709,561,856 bytes。除以實際權重為 **7.99 倍**，展開不會恢復量化前的精度。宣傳「6.9 GB」是概數：權重 **6.969 GB（6.491 GiB）**，整倉約 **7.00 GB**，都不是執行峰值。

## 與現行本機 Glimmer 比什麼？

2026-12-23 唯讀查詢 `127.0.0.1:8081/v1/models` 與 `/status`，對照[雙服務啟動紀錄](../../muse-knowledge-base/notes/splash-qwen4-omp.md)、`~/repos/tmp/qwen4-eval/splash-dual.mjs` 及 HF 快取快照的檔案大小與連結目標。M4 Pro、16 核 GPU、48 GiB；服務 `ready=true`，當下 `weights.released=true`，不是正在解碼。未變更服務、下載完整 Puli 或執行其程式。

| 項目 | 現役 `muse` | Puli 首版 |
|---|---|---|
| 文字主檔，不含視覺及草稿 | [Meta INT4 Q4_K GGUF](https://huggingface.co/api/models/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa) 15,686,273,440 bytes（14.61 GiB） | 55 個 `.st` 約為左欄的 44.4%；兩種封裝所含中繼資料不同 |
| 推論入口 | Splash 1.9.1、`--offline`、關 Web UI、回環介面轉私有 Unix socket、並行 1 | [自訂 MLX Python 和 Metal 核心](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/puli_mlx.py)，沒有現成 GGUF；非 [Splash 支援的標準權重佈局](https://github.com/incoai/splash/blob/1.9.1/docs/models.md#upstream-model-loading) |
| 輸入 | 文字、圖片、PDF、影片；另有 1,664,293,760 bytes 視覺投影檔 | 純文字，不能直接接手截圖或圖卡查核 |
| 上下文及預設 | 模型 1,048,576，服務設 32,768；INT8 KV、`xhigh` | 設定 131,072，非已實測長度；MLX 用 FP16 KV、`low`、溫度 0、輸出上限 4,096 |
| 選配 DFlash 2 | [Meta 1.5 assistant](https://huggingface.co/api/models/meta-models/Muse-Glimmer-1.5-30B-assistant/tree/f8417c127ef82fd30337acd210ea2a89c9f9f65c) | [Z Lab 草稿](https://huggingface.co/api/models/z-lab/Muse-Glimmer-30B-DFlash2/tree/b54ffdd11fa9cfe2af370012e5763d492c904128)，與左欄恰好各 5,544,328,424 bytes，不應互換或算進主檔 |

**本機量測的界線：** 本次 Splash 啟動暖機峰值 `20,620,410,880 bytes`（19.20 GiB，含視覺與草稿的引擎計數）。[先前 1.9.0 純文字同機測試](muse-glimmer-1.5.md#splash-190-本機實測)的繁中三題中位數為 26.02 tok/s、峰值 18.30 GiB；不是 1.9.1 重測，更不是與 Puli 同機 A/B。不能拿檔案差額估計節省多少 RAM。

## 資安：檔案、執行程式與工具分開看

### 檔頭與校驗結果

1. **55 個檔頭都讀過。** 以 HTTP Range 讀取 `.st` 前段，按 [Safetensors 規格](https://github.com/safetensors/safetensors#format)解析，共 2,087 個打包張量。逐項核對形狀乘型別寬度、偏移連續無重疊、末端與 HF 檔案大小相符；18 個 8-bit V 層也與 `pack.json` 一致。這驗的是容器結構，不是權重內容或推論行為。
2. **清單只有 README 不一致。** [SHA256SUMS](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/SHA256SUMS)共 72 項。55 個權重和 `tokenizer.json` 的 HF LFS OID 均符合清單，**沒有對大檔全量重算 SHA-256**。另對 16 個小檔逐一計算，15 個符合；[本版 README](https://huggingface.co/LoyalAI/Loyal-Puli-30B/raw/4050012f91e3fb088446b4938b4fbb3553564bc0/README.md)實算 `bdabbf40…4410441`，清單 `905a0059…96097f7` 恰為[首發 README](https://huggingface.co/LoyalAI/Loyal-Puli-30B/raw/ca1e3808fc3030ea87170bb30809b558a79d85ce/README.md)的值。符合文件更新後清單未同步，**不是權重遭竄改的證據**。新增的 NAL、NCL 檔也不在清單內。
3. **會影響部署。** [CUDA 入口](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/chat.py#L54-L59)和 [vLLM 前置解包](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/unpack.py#L11-L39)都會跑 `check()`，按原始碼推論，原樣快照會因 README 不符而停止。MLX 入口未見同一檢查，並不代表驗證通過。應等發布方更正，勿略過校驗。
4. 查詢時 [Puli](https://huggingface.co/api/models/LoyalAI/Loyal-Puli-30B/revision/4050012f91e3fb088446b4938b4fbb3553564bc0?securityStatus=true) 與 [Meta GGUF](https://huggingface.co/api/models/meta-models/Muse-Glimmer-1.5-30B-GGUF/revision/916bf4e6737f6e99751310a7d4c569f21da516aa?securityStatus=true) 均回報 `scansDone=true`、`filesWithIssues=[]`。同倉清單不是獨立簽章，平台掃描也不能排除後門或解析器問題。[本機既往主檔全量校驗](muse-glimmer-1.5.md#下載資安與無審查版)與本次的遠端檔頭檢查不是同等證據。

### 本機推論、Loyal App 和代理權限

- **執行面：** 現役 Splash 不必執行 Puli 倉庫的 Python。Puli 的 [Mac 入口](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/puli_mlx.py#L220-L248)從本機載入 tokenizer，未見將提示送往遠端 API 的步驟，但仍執行作者程式和相依套件。`--draft` 若未給現存目錄，會[向 HF 取未固定版本的草稿](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/dflash_mlx.py#L411-L415)。下載模型不等於上傳提示；本次未抓封包。
- **App 隱私：** [Loyal 隱私政策](https://loyal.ai/privacy)稱內容在裝置推論，但 Mac App 有帳號、裝置驗證和每日報到；關閉使用統計仍會報到。自願回饋可能附聊天與推理內容，連接的郵件、行事曆等服務各有資料流。[官網列出的 Mac App 安全測試](https://loyal.ai/security)不等於檢查了這批 HF 權重或載入器。自行離線跑權重與授權 App 讀信是兩種風險。
- **工具權限：** [模板能表達工具呼叫](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/chat_template.jinja#L26-L75)，但兩個 CLI 只送單則使用者訊息，沒有派送工具、驗權或回填結果。[Meta 的安全評估](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa/README.md#safety-and-preparedness)涵蓋越權操作和隱私，明示不應外推至改版；Puli 卡未提供對等評測。兩邊都不應讓模型自行決定能否讀密鑰、寄信或改檔。
- **試用門檻：** 待版本與校驗釐清後，先固定主檔、程式與依賴，獨立驗檔；用無憑證、限制檔案與外連的隔離環境，不開草稿、不連正式工具。對照現役 32K、同提示與同輸出預算，測繁中、長文、工具參數、該拒絕時不呼叫，以及外部文件夾帶指令時是否越權。工具端另做白名單、參數與目的地檢查，寫入或外送逐次人工確認。

## 工具呼叫：哪兩組贏，哪八組退步？

以下是 [Loyal 模型卡的完整十項成績](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/README.md#benchmarks)，對手按作者標示為 16 位元 Muse Glimmer 1.5 30B。差值是 Puli 減對手的分數，非相對增幅，也不是本機對測。

| 測試 | Muse 16 位元 | Puli | 差值 |
|---|---:|---:|---:|
| Underdog Bench（自選 BFCL 五類共 120 題） | 67.5 | 78.3 | +10.8 |
| Underdog Tool Bench（自選同時多次呼叫 100 題） | 43.0 | 64.0 | +21.0 |
| BFCL v4 整體（工具、記憶、搜尋） | 63.9 | 54.4 | −9.5 |
| τ²-bench（客服任務） | 87.4 | 80.6 | −6.8 |
| τ³-bench（含銀行業務） | 72.2 | 62.0 | −10.2 |
| IFEval（遵循指令） | 92.4 | 84.3 | −8.1 |
| IFBench（新規則） | 66.0 | 44.7 | −21.3 |
| MuSR（長篇推理） | 68.6 | 61.8 | −6.8 |
| HumanEval+（程式） | 90.9 | 76.2 | −14.7 |
| MBPP+（程式） | 80.7 | 65.9 | −14.8 |

[官網成績表](https://loyal.ai/puli#scores)另列 BFCL 記憶子項 52.3 → 56.1，但整體仍落後。**官網的 99% 與模型卡的 85% 算的是不同八項**：前者與[公告圖](https://huggingface.co/LoyalAI/Loyal-Puli-30B/resolve/4050012f91e3fb088446b4938b4fbb3553564bc0/assets/puli-card.png)納入兩組自選題，未列 IFBench 和 MBPP+；後者只算八項公開測試。逐項以 Puli 分數除以 Muse 分數再等權平均，十項全算約 94%。這是相對分數，不是完成 99% 的任務，也沒有驗證接上真實工具後能否遵守權限。

## 「快 71%」不是 MacBook Air 實測

[公告圖註腳](https://pbs.twimg.com/media/HaLkbWraYAAdHx6.jpg?name=orig)拿 Loyal 在機身冷卻的 M5 Max 測得的 45.6 tok/s，除以 [Meta 舊版 Glimmer 的 26.6 tok/s](https://huggingface.co/meta-models/Muse-Glimmer-30B/blob/1b461a261934254dc8f8a1cdce71687c72498b50/README.md#optimized-for-local-deployments)，約快 71%。分母是 **K-Quant-17GB、ExecuTorch、不掛草稿、多種提示平均**，不是上表的 16 位元版，也不是本機的 1.5 + Splash。兩家各自測量，不能據此推估 MacBook Air 或 M4 Pro 的加速幅度。

[Loyal 的 MLX 數據](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/README.md#on-a-mac)來自一台 M5 Max 128 GB。冷機、貪婪解碼、回答 300 tokens 時，Puli 單跑 45 tok/s、峰值 10 GB；加 DFlash 2 為 66 tok/s、11.3 GB。提示長到 6,000 tokens，單跑 27 tok/s，掛草稿反降至 21 tok/s。作者也註明升溫會降速。**6.9 GB 是下載量，不能當成執行記憶體需求。**

## 授權：開放下載不等於可以任意串接

**現成 CLI 不宜直接納入自動化。** [Mac](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/puli_mlx.py#L220-L248) 與 [CUDA](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/chat.py#L46-L73) 的輸出程式未見自動印出下述署名，不能假定照快速入門跑就已滿足第 10 條。

[模型卡授權說明](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/README.md#license)把 **Loyal 對權重的修改**置於 [No Anthropic License v1.0（NAL）](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/LICENSE-NAL.txt) 下。[LICENSE-NCL.txt](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/LICENSE-NCL.txt) 只有兩行：本版看 NAL，舊版看各自隨附的條款。不是可選 NCL、NAL 或 Apache 三擇一。

- **第 10 條：私人本機、商用、代管推論都要署名。** 原版顯示「Powered by Loyal Puli 30B by [Loyal](https://loyal.ai)」；修改版（含再量化、微調、合併）改用「Based on Loyal Puli 30B by [Loyal](https://loyal.ai)」並註明改動，能加連結就要加。UI 在模型選單或輸出旁持續顯示；CLI 啟動時或逐次輸出；API 文件及每次推論的回應標頭或中繼資料都要有，每條串流標一次即可。無介面也無 API 的批次工作，每次記入日誌或結果中繼資料。僅因內容由模型產生，不必在匯出稿再署一次。
- **第 11 條：同一產品可分開選，不可明知而自動互接。** Anthropic 與直接、間接子公司未獲授權，他人也不能代其使用、重製、修改或散布。不得明知而直接或透過第三方讓 Puli 與 Anthropic 產品（含 Claude、Claude Code）自動互叫或處理對方輸出、提供權重或檢查點給 Anthropic 或其產品，或用 Puli、權重或輸出訓練、微調、評估或改進其產品（含蒸餾）。例：選單可讓使用者獨立二選一；不能讓 Claude Code 自動派工給 Puli，或把 Puli 草稿自動送 Claude 審查。包進更大的系統仍適用。
- **再散布另看第 4、10 條。** 附授權、標明改檔、保留適用的權利及 NOTICE 聲明，並在隨附文件與模型卡署名，不暗示 Loyal 背書。第 11 條末段保留上游獨立授予的權利，並未把原版 Muse 一併改成 NAL。

[Puli 隨附的 LICENSE](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/LICENSE) 是 Apache 2.0；[8 月版 Muse](https://huggingface.co/meta-models/Muse-Glimmer-30B/blob/1b461a261934254dc8f8a1cdce71687c72498b50/LICENSE)、[1.5 BF16](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa/LICENSE) 與[現役官方 GGUF](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/blob/916bf4e6737f6e99751310a7d4c569f21da516aa/LICENSE) 都採該授權。另有 [Puli 隨附的 Meta 使用政策](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/USAGE_POLICY.md)及 [Meta 1.5 使用政策](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa/USAGE_POLICY.md)，涉及敏感個資、惡意程式、欺騙與已知風險揭露等。另分清 [Z Lab 的 `dflash_mlx.py` 程式碼](https://huggingface.co/LoyalAI/Loyal-Puli-30B/blob/4050012f91e3fb088446b4938b4fbb3553564bc0/dflash_mlx.py)是 MIT，[另下載的草稿權重](https://huggingface.co/z-lab/Muse-Glimmer-30B-DFlash2/blob/b54ffdd11fa9cfe2af370012e5763d492c904128/README.md)標示 Apache 2.0。
