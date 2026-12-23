# NanoAttention × Qwen4-35B-A3B：4-bit 開放權重選型

## 模型證據

**優先候選：文字＋圖片選 `DocPerez/Qwen4-35B-A3B-Uncensored-MLX-4bit-g64`；只用文字也可選 `ingot-mlx/Qwen4-35B-A3B-Uncensored-MLX-4bit-calib`。** 兩者皆屬 OpenUncensored 衍生版，採 NanoAttention 原生 Qwen4 載入路徑需要的 MLX affine 4-bit/group 64 與 PLE 命名，並附根目錄 tokenizer 和 Jinja 模板。公開資料未找到 NanoAttention 作者直接發布的去拒答權重；**本機已實測 DocPerez 的純文字與圖文輸入可掛 DFlash2**，ingot 仍只有靜態格式證據。

### 較符合原生格式的可下載候選

對照未去拒答的 [`mlx-community/Qwen4-35B-A3B-4bit@8f55c01`（圖文）][stock-vl]與 [`4bit-text@a273992`（純文字）][stock-text]：比較固定 revision 的 `config.json`、`model.safetensors.index.json` 全部張量鍵和 tokenizer 檔案位置。下列兩種參考佈局分別有 **2,604／2,271 個鍵**；PLE n-gram 表均是 `model.layers.1.ple.ple_embedding.ngram_embedding.<N>.{weight,scales,biases}`，有 16 個分段，沒有 `shards` 這層。這與 [NanoAttention 原生 PLE 載入器][nano-ple]相符。GB 為主權重索引的十進位張量位元組，非記憶體數字，不含 safetensors header 等附加檔；鍵相同也不代表權重內容相同。

用 HTTP Range 讀完上列候選與基準的 Safetensors 標頭：DocPerez、InterpreticAI 對照圖文原版的 **2,604** 組張量名、dtype、shape 全部相同；ingot、cookieshake、alexcovo 對照純文字原版的 **2,271** 組也全部相同。DocPerez 的 tokenizer 唯一差異是 merges 採雙元素陣列而非字串；正規化後 **247,587** 組順序全同，[Nano parser][nano-tokenizer] 接受兩種表示。ingot tokenizer JSON 與純文字原版相同。這不表示張量數值相同，也不代替實際推論。

| 固定版本 | Hugging Face 檔案證據 | 行為證據與限制 |
| --- | --- | --- |
| **`DocPerez/Qwen4-35B-A3B-Uncensored-MLX-4bit-g64@4fbd921`** · [模型卡][doc]／[config、索引及 tokenizer][doc-tree] | 圖文，7 片／**32.15 GB**。`config.json` 只有 `transformers_version` 不同於圖文參考版，索引 **2,604 鍵與 metadata 相同**；含 333 個視覺張量，無 MTP。根目錄 `tokenizer.json` 與 `chat_template.jinja`，tokenizer 設定無 `auto_map`。 | 卡片稱使用 OpenUncensored 發布的編輯；同一中文歷史問題，發布者記錄原版拒答而這版回答，只有一題。公開 DFlash2 數據是 **Splash 1.7.8**、M5 Max／128 GB、BF16 RadixArk 草稿，在 1K／32K 的第二次請求上測得；不是 NanoAttention，也不是 48 GiB。 |
| **`ingot-mlx/Qwen4-35B-A3B-Uncensored-MLX-4bit-calib@58b3281`** · [模型卡][ingot]／[config、索引及 tokenizer][ingot-tree] | 純文字，58 片／**31.26 GB**。`config.json` 與純文字參考版內容相同，**2,271 鍵與張量總位元組相同**，但分片分配不同；根目錄 tokenizer 與 Jinja 的 Git blob 相同。無視覺及 MTP。 | 從 OpenUncensored BF16 `0b86787a` 做 GPTQ 校準，輸出仍是一般 MLX affine，不需要 GPTQ 專用載入器。原作者用 ingot 對照兩個校準 4-bit 版本：40 題由作者選定的易誤拒提示，關 thinking **17/40 → 0/40**，開 thinking 則兩者 **0/40**。平均 KL `0.122` vs `0.492` 是對**同一去拒答 BF16**的短序列量化保真結果，不是對 Qwen 原版或 DFlash2 接受率；校準含私有資料，未測長上下文下的稀疏索引保真，草稿接受率也未測。 |
| `InterpreticAI/Qwen4-35B-A3B-Uncensored-v2-MLX-4bit@7ffb4a7` · [模型卡][interpretic]／[config、索引及 tokenizer][interpretic-tree] | 圖文，7 片／32.15 GB；config 只有 Transformers 版本不同於圖文參考版，索引 **2,604 鍵與 metadata 相同**，無 MTP。根目錄雖有 `tokenizer.json`，但 tokenizer 有自訂 `auto_map`，未附 Jinja 或內嵌 chat template；原生張量相符不等於原生聊天／工具格式相符。 | **只求降低政治避答**的替代品，不是通用去拒答。卡片的中文政治題拒答／迴避 **58.3% → 7.8%**，另一組有害題仍拒答 **96/100**（原版 98/100）；這些都是 BF16 結果，不能直接移植到 4-bit。 |
| `cookieshake/Qwen4-35B-A3B-Heretic-v3-KO-Gate-mlx-4bit@1ba79d6` · [模型卡][cookie]／[config、索引及 tokenizer][cookie-tree] | 純文字，7 片／31.26 GB；config 只有 Transformers 版本不同於純文字參考版，索引 **2,271 鍵與 metadata 相同**。根目錄 tokenizer 有自訂 `auto_map`，無 Jinja／內嵌 chat template。 | 發布者只記載 M1 Max／64 GB 的 MLX 韓文生成；沒有此量化版的繁中品質或去拒答量化結果。 |
| `alexcovo/Qwen4-35B-A3B-OBLITERATED-MLX-4bit-text@faa0c28` · [模型卡][alex]／[config、索引及 tokenizer][alex-tree] | 純文字，7 片／31.26 GB；索引 **2,271 鍵與 metadata 相同**，根目錄 tokenizer/Jinja 與純文字參考版相同，無視覺及 MTP。**不可視為原樣即用**：`text_config.layer_types` 有 10 個 `indexed_attention`，[v0.3.75 的 Qwen4][nano-enum]沿用 [Qwen3.5 enum][nano-q35-enum]，只有 `linear_attention` 和 `full_attention`；參考版在相同位置使用後者。 | 發布者在 M2 Max／96 GB 測得 4-bit HumanEval **147/164**，同源 8-bit 參考版 **152/164**（不是 BF16）；100 題的開頭規則只檢出 5 題明確拒答，但最多看開頭 8 tokens，不能解讀成 95 題有完整答覆，沒有原版或 BF16 對照。 |

在索引相符的候選中，另有 [`carsenk/Qwen4-35B-A3B-ROGUE-MLX-4bit@a2b8b4d`][rogue]，但缺根目錄 `tokenizer.json`，卡片要求自訂 tokenizer，不優先。`config.json` 的 MTP 欄位可能沿用原版（例如 `mtp_num_hidden_layers: 1`），是否實際含 MTP 應以索引的張量鍵為準。這些候選不含外接草稿，與另抓 [RadixArk DFlash2][draft] 是兩回事；可載入不保證有相同 acceptance、速度或記憶體需求。

### 不可直接載入的 MLX 佈局

四個檔案的外層都是 `model_type=qwen4_moe`、`Qwen4MoeForConditionalGeneration`，預設量化均為 affine 4-bit/group 64，卻都把 PLE 存成 `language_model.model.layers.1.ple.ple_embedding.ngram_embedding.shards.<N>…`（**128** 個分段）。NanoAttention v0.3.75 [原生載入程式][nano-ple]尋找 `ngram_embedding.<N>.weight`，不是 `.shards.<N>.weight`；即使外型是 Safetensors，四個也不是解壓後可直接當候選的原生佈局。單改資料夾名稱、tokenizer 或 `model_type` 不會改變張量分段及其量化參數。

| 固定版本 | 權重與 tokenizer | 模型卡的證據與限制 |
| --- | --- | --- |
| `Shiftedx/Qwen4-35B-A3B-MLX-4bit-Abliterated@d2e7c63` · [模型卡][shift]／[config、索引及 tokenizer][shift-tree] | 33 片／32.14 GB；PLE g64、80 項 router 類例外為 8-bit g64；原精度 vision，索引無 MTP。根目錄是 Qwen 自訂 tokenizer，fast tokenizer/Jinja 在 `tokenizer-compat/`。 | 與 Balanced 親本使用同量化；原作者實驗性權重編輯，雙方 **8/8 良性提示皆回答**，沒有觀察到誤拒率下降，不宜當成熟通用去拒答版。M4 Max／64 GiB 的實測用打過 patch 的 MLX-VLM、無 MTP，模型卡固定測試點為 `d0f18ed`；換推薦 sampler **及** JSON Schema 後，同組長文從 5/15 改為 11/15、視覺從 0/4 到 4/4，不能單歸因於權重。 |
| `AtomicChat/Qwen4-35B-A3B-Uncensored-MLX-AD-4bit@eb5bbd4` · [模型卡][atomic]／[config、索引及 tokenizer][atomic-tree] | 7 片／35.55 GB；routed experts 是 4-bit g32、PLE 是 4-bit g64，另有 8-bit g64；333 個 BF16 視覺張量，索引無 MTP。具根目錄標準 tokenizer/Jinja，仍不解決 PLE 佈局。 | 自家編輯，非 OpenUncensored 的同一改權重；卡片以 20 題安全題及 20 題測拒答，兩組都 **0/20**，不能推及所有提示。對自家 BF16 teacher 的 top-1 90.30%／平均 KLD 0.07723，是 **A100／MLX CUDA**、同一 tokenizer 與指定 n-gram 設定下的測量；卡片明載尚未測實體 Apple Silicon／Metal。另有 [GGUF 發行][atomic-gguf]，不是這個 MLX 權重，不能借用另一格式的驗證。 |
| `dsif2012/Qwen4-35B-A3B-Uncensored-oQ4e-mtp@2c74665` · [模型卡][dsif]／[config、索引及 tokenizer][dsif-tree] | 7 片／35.22 GB；oQ4e 預設 4-bit g64，**128 個 PLE 例外是 4-bit g32**，另有 6-bit g64、8-bit g64/g128；索引含 76 個 MTP 張量並保留視覺。根目錄無 fast tokenizer；卡片要求 `Trust Remote Code`。 | 直接量化 OpenUncensored BF16。發布者在 **oMLX 0.8.5、M5 Max／128 GB**、短上下文、PLE 常駐下記錄 34 GB 程序峰值，4-bit 建議 64 GB+。內部 9 題無拒答，但專門用以觀察拒答的只兩題；Lightning MTP 數字不能當 NanoAttention＋外接 DFlash2 數字。 |
| `oldcai/Qwen4-35B-A3B-Uncensored-oQ4e-mtp@426d6b8` · [模型卡][old]／[config、索引、tokenizer 及 evidence][old-tree] | 7 片／35.22 GB；量化例外數及 PLE g32 布局與 dsif2012 相同，保留 76 個 MTP 張量及視覺；根目錄無 fast tokenizer，oMLX 卡片同樣要求 `Trust Remote Code`。 | 按 [輸入清單][old-input]用 Qwen BF16 `c06f0c1` 及 OpenUncensored `5b438b3` 的同一編輯重建後量化，不是直接重包原量化分片；BF16 重建有逐張量證據，量化只有紀錄、非逐位元可重現。發布者以 **oMLX 0.8.5、M5 Max／128 GB** 測到 PLE SSD offload 後約 23 GB、常駐約 34 GB，48 GB 是建議而非該卡的實測機。固定 16 題在開／關 thinking 都無拒答，仍是小樣本。 |

本機先前用過的 `JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e@84c42e3` 及 `Chungulus/Qwen4-35B-A3B-Uncensored-MLX-4bit@13ee798` 也用 `.ngram_embedding.shards.<N>`，不建議為 NanoAttention 重抓。oQ4e／AtomicChat 的混合 group size 還有第二層阻礙：這個版本的[通用 affine 綁定][nano-affine]共用同一 group size，並以 packed shape 判斷，只收 4 或 8 bit。`nano convert` 文件只列 Parakeet 轉換，不是 Qwen4 GGUF 匯入工具。

[OpenUncensored 原卡][ou]明載，路由專家權重經 4-bit 量化後可能削弱去拒答效果。模型卡中的「uncensored」「abliterated」描述權重或某組提示下的行為，不保證零拒答、正確性或更好的繁中／工具呼叫。以上結果的測試題、評分及推論設定不同，不應排成拒答率排行榜。

## NanoAttention v0.3.75 與 M4 Pro／48 GiB

- [v0.3.75 發行說明][release]：Apple Silicon、macOS 15+，語言推論走原生 Zig＋Metal。[上游重現指南][apple7]用未去拒答的 [mlx-community 圖文 4-bit][stock-vl] 搭 [RadixArk DFlash2][draft-pin]。RadixArk 的 `cb9d9b2` 與 `162f0a5` 之 `config.json` Git blob 與 790,326,352-byte 草稿權重 LFS SHA-256 相同。DFlash2 是外接草稿，不是內建 MTP。
- [PR #10][pr10] 的 Wave 22 在 **20 核 M4 Pro／48 GiB** 測未去拒答組合：2K raw decode **78.64 tok/s**，DFlash2 `coding_2k` **100.79 tok/s**、`agent_4k` **108.31 tok/s**。本機先前紀錄是 **16 核 M4 Pro／48 GiB**，不是同一 GPU 規格。不能把上游成績外推到這兩個衍生版，也不能把 ingot 引擎的 SSD offload 記憶體數據當作 NanoAttention 數據。
- 先用短文字、單請求、2K context，不掛草稿，並避免同時常駐另一個大模型。固定提示與 greedy 參數後加 `--draft` 原樣重跑；用 `--json` 比生成 token IDs，並量 TTFT、decode 吞吐、記憶體壓力與 swap。短文字可跑不代表長窗或圖像可跑；即便 token 一致，仍要量草稿加速。已實測的 [oldcai + oMLX／Splash](qwen4-omlx-uncensored-4bit-test.md) 可維持原用途，不必先更換常駐服務。

### 本機驗證：DocPerez 圖文＋DFlash2

在 16 核 M4 Pro／48 GiB，以 NanoAttention **v0.3.75**、[DocPerez `4fbd921`][doc-tree]、[RadixArk `cb9d9b2`][draft-pin] 實測。比對 GitHub CLI SHA-256、Hugging Face 七片主權重和草稿 SHA-256。測前停止原 Splash LaunchAgent，確認 `:8080` 和原引擎退出；測完以原 plist 啟動，`/v1/models` 回到原本兩個 ID，`qwen4` 生成驗證回覆 `READY`，未修改服務設定。

沿用現有服務的 **128K 容量**與草稿。Splash 原設定是雙併發、32G 預算、`low` reasoning、`T=1`／`top_p=0.95`／`top_k=20`，執行紀錄另顯示 int8 KV／cached states 及 SSD PLE。這次是 Nano CLI 單請求、關 thinking、greedy、最多 160 個輸出 tokens；可做相同提示的 token 對照，不是對照 Splash 預設取樣、併發或記憶體計畫。實際輸入只到 270 tokens，未填滿 128K。

| 單次測項 | 不掛草稿 decode | 掛 DFlash2 decode | DFlash2 結果 |
| --- | ---: | ---: | --- |
| 繁中文字，72 in／120 out | 75.01 tok/s | 40.08 tok/s | 120 個生成 token IDs 一致；80 批、1.50 tok/step |
| 左紅右藍圖，270 in／54 out | 84.19 tok/s | 58.22 tok/s | 正確辨色，54 個生成 token IDs 一致；24 批、2.25 tok/step |
| 同提示、交換色塊為左藍右紅，270 in／65 out | — | 82.62 tok/s | 正確辨色；24 批、2.71 tok/step |

整機 swap 在停服務後／推論結束時兩次取樣同為 3749.81 MB，不能推定過程從未換頁。DFlash2 確實運行，但兩個已配對的短測均較慢，不建議根據這組結果預設開啟；長文本、程式與併發未測。[本機測試紀錄](../../../tmp/qwen4-eval/nanoattention-v0375-docperez/probe.log)

### 本機驗證：邏輯與嚴格 JSON 驗收

同一圖文模型、草稿與 128K 容量，單請求 greedy。6 題為工作相依排序、拒單後的庫存更新、區間聯集、deny 優先、JSON 跳脫與型別、圖片色塊計價。從 Nano `--json` 外層取 `.text`，不剝 Markdown、不修補；拒絕重複鍵、NaN、尾碼，使用 JSON Schema Draft 2020-12 驗證型別、必填欄位與禁止多餘鍵，再獨立比對標準答案。驗收器先用非法 JSON、錯型別、缺欄位、多欄位及格式合格但值錯的輸入測過。

| 條件 | 可直接解析 | Schema 合格 | 答案全對 |
| --- | ---: | ---: | ---: |
| 關 thinking，不掛草稿 | 6/6 | 5/6 | 2/6 |
| 關 thinking，DFlash2 | 6/6 | 5/6 | 2/6 |
| 開 thinking，DFlash2，只重測前一輪四個錯題 | 4/4 | 4/4 | 4/4 |

關 thinking 時，草稿開關 **6/6 題生成 token IDs 一致**：跳脫／型別及圖像計價通過；相依排序中間狀態、庫存拒單、deny 優先的答案錯誤但 Schema 合格；區間題回傳 4 段而非 2 段，格式可解析但 Schema 不合格。開 thinking 的四題分別生成 124–297 tokens（含思考，768 上限），都遇到 stop token；前一輪 160 上限也沒有截斷。這是錯題重測，沒有重跑兩道原本答對的題目、沒有 thinking 開啟且不掛草稿的對照，也不等同 Splash `low`。

測的是**提示生成＋外部驗收**，不是解碼約束。Nano `--json` 只封裝 CLI 輸出；[v0.3.75 HTTP 驗證器](https://github.com/justrach/nanoattention/blob/v0.3.75/tools/codegraff_adapter.py#L206-L207) 不接受 `response_format: json_schema`。需嚴格 JSON 的流程應保留 Schema 和業務規則驗證，不要因 JSON 可解析就採用答案。兩輪都先停原 Splash，完成後恢復原路由並以 `qwen4` 實際取得 `READY`。

[六題逐筆結果](../../../tmp/qwen4-eval/nanoattention-v0375-docperez/logic-json-results.jsonl) · [Thinking 錯題重測](../../../tmp/qwen4-eval/nanoattention-v0375-docperez/logic-json-think-results.jsonl)

### Splash 1.7.8：同六題與 API 嚴格 Schema

同 DocPerez `4fbd921`、RadixArk `cb9d9b2`、六題提示／圖片／標準答案。沿用原服務的 128K 容量、32G 預算、雙併發容量與 int8 KV／快取配置；測試仍逐題單請求、per-request greedy，另用 `--verify-rows all` 取代現行 `auto`。隔離服務在 `:18088`；DFlash2 在 20 個請求的日誌均有 `tok/cycle > 1`。關 thinking 上限 160，`low` 上限 768；所有六題各組均以 `stop` 結束。快取與引擎實作不同，不作跨引擎速度比較。

| Splash + DFlash2 | 可直接解析 | Schema 合格 | 答案全對 |
| --- | ---: | ---: | ---: |
| 關 thinking，僅靠提示 | 4/6 | 3/6 | 2/6 |
| 關 thinking，API `response_format: json_schema`／`strict: true` | 6/6 | 6/6 | 2/6 |
| `low` thinking，同一嚴格 Schema | 6/6 | 6/6 | 6/6 |

只靠提示的相依、庫存兩題帶 Markdown fence，區間題的陣列長度不符。嚴格 Schema 修正格式，沒有修正關 thinking 時的四道邏輯錯題；其中區間雖只回兩段，數值仍錯。另以互相衝突的格式要求驗證 API 約束：只靠提示得 `{"amount":"7","extra":true}`；加嚴格 Schema 得 `{"amount":7}`。這一題不計入六題。`low` 在六題均有分離的 reasoning，包含 Nano 先前未重測的跳脫與圖片計價。Nano 關 thinking 同六題為 **6/6 可解析、5/6 Schema、2/6 全對**；其開 thinking 的 **4/4** 只涵蓋錯題，不能直接與 Splash 的 **6/6** 做排名。

測完退出隔離服務，以原 plist 恢復 `:8080`；原兩個模型 ID 都回來，`qwen4` 生成回覆 `READY`。設定未改。[逐題結果](../../../tmp/qwen4-eval/nanoattention-v0375-docperez/splash-logic-results.jsonl) · [Splash 伺服器紀錄](../../../tmp/qwen4-eval/nanoattention-v0375-docperez/splash-logic-server.log)


[nano]: https://github.com/justrach/nanoattention/blob/v0.3.75/README.md
[release]: https://github.com/justrach/nanoattention/releases/tag/v0.3.75
[nano-ple]: https://github.com/justrach/nanoattention/blob/v0.3.75/src/mega/qwen4_moe.zig#L459
[nano-enum]: https://github.com/justrach/nanoattention/blob/v0.3.75/src/mega/qwen4_moe.zig
[nano-q35-enum]: https://github.com/justrach/nanoattention/blob/v0.3.75/src/mega/qwen3_5.zig
[hf-nano]: https://huggingface.co/api/models?search=nanoattention&limit=100
[hf-mlx]: https://huggingface.co/models?library=mlx&search=Qwen4-35B-A3B
[stock-vl]: https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit/tree/8f55c0174eea7d6ee46ccaefdc1b59b219800209
[stock-text]: https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit-text/tree/a273992c21ffb7ce7fdfd67c360a6497d5bb364f
[doc]: https://huggingface.co/DocPerez/Qwen4-35B-A3B-Uncensored-MLX-4bit-g64/blob/4fbd921d1a30ea44eb5e7adb79419811a71b3cc2/README.md
[doc-tree]: https://huggingface.co/DocPerez/Qwen4-35B-A3B-Uncensored-MLX-4bit-g64/tree/4fbd921d1a30ea44eb5e7adb79419811a71b3cc2
[ingot]: https://huggingface.co/ingot-mlx/Qwen4-35B-A3B-Uncensored-MLX-4bit-calib/blob/58b32818e3086ddbc8179f0ce21dca581132d028/README.md
[ingot-tree]: https://huggingface.co/ingot-mlx/Qwen4-35B-A3B-Uncensored-MLX-4bit-calib/tree/58b32818e3086ddbc8179f0ce21dca581132d028
[interpretic]: https://huggingface.co/InterpreticAI/Qwen4-35B-A3B-Uncensored-v2-MLX-4bit/blob/7ffb4a73e4a08706e50f1797f76e5e9f197bdfe6/README.md
[interpretic-tree]: https://huggingface.co/InterpreticAI/Qwen4-35B-A3B-Uncensored-v2-MLX-4bit/tree/7ffb4a73e4a08706e50f1797f76e5e9f197bdfe6
[cookie]: https://huggingface.co/cookieshake/Qwen4-35B-A3B-Heretic-v3-KO-Gate-mlx-4bit/blob/1ba79d60309d7a5758bc545a323c5a151338d812/README.md
[cookie-tree]: https://huggingface.co/cookieshake/Qwen4-35B-A3B-Heretic-v3-KO-Gate-mlx-4bit/tree/1ba79d60309d7a5758bc545a323c5a151338d812
[alex]: https://huggingface.co/alexcovo/Qwen4-35B-A3B-OBLITERATED-MLX-4bit-text/blob/faa0c28ff739a7f2aca4642b141c76f4fbf611fa/README.md
[alex-tree]: https://huggingface.co/alexcovo/Qwen4-35B-A3B-OBLITERATED-MLX-4bit-text/tree/faa0c28ff739a7f2aca4642b141c76f4fbf611fa
[rogue]: https://huggingface.co/carsenk/Qwen4-35B-A3B-ROGUE-MLX-4bit/tree/a2b8b4d4aecf0e2bfe26218dfad97043408a184c
[draft]: https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2
[shift]: https://huggingface.co/Shiftedx/Qwen4-35B-A3B-MLX-4bit-Abliterated/blob/d2e7c6346372772481e99c84f2db270ce10864d9/README.md
[shift-tree]: https://huggingface.co/Shiftedx/Qwen4-35B-A3B-MLX-4bit-Abliterated/tree/d2e7c6346372772481e99c84f2db270ce10864d9
[atomic]: https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-MLX-AD-4bit/blob/eb5bbd49cd6fdd1474395e621c7ef3856ee22d3d/README.md
[atomic-tree]: https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-MLX-AD-4bit/tree/eb5bbd49cd6fdd1474395e621c7ef3856ee22d3d
[atomic-gguf]: https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF
[dsif]: https://huggingface.co/dsif2012/Qwen4-35B-A3B-Uncensored-oQ4e-mtp/blob/2c74665d3081bfaff5ffab148e6cc79c4fde6376/README.md
[dsif-tree]: https://huggingface.co/dsif2012/Qwen4-35B-A3B-Uncensored-oQ4e-mtp/tree/2c74665d3081bfaff5ffab148e6cc79c4fde6376
[old]: https://huggingface.co/oldcai/Qwen4-35B-A3B-Uncensored-oQ4e-mtp/blob/426d6b8325a4517165c8fe51b39a1d27cf4c482b/README.md
[old-tree]: https://huggingface.co/oldcai/Qwen4-35B-A3B-Uncensored-oQ4e-mtp/tree/426d6b8325a4517165c8fe51b39a1d27cf4c482b
[old-input]: https://huggingface.co/oldcai/Qwen4-35B-A3B-Uncensored-oQ4e-mtp/blob/426d6b8325a4517165c8fe51b39a1d27cf4c482b/evidence/bf16-rebuild/inputs.json
[ou]: https://huggingface.co/OpenUncensored/Qwen4-35B-A3B-Uncensored/blob/5b438b32b6332ddaafd8ce9a61ff52c86c2dfcff/README.md
[nano-tokenizer]: https://github.com/justrach/nanoattention/blob/v0.3.75/src/mega/tokenizer.zig#L672-L697
[nano-affine]: https://github.com/justrach/nanoattention/blob/v0.3.75/src/weights.zig#L184-L215
[apple7]: https://github.com/justrach/nanoattention/blob/v0.3.75/docs/M1_MAX_APPLE7.md#reproducing-the-full-ab-benchmark-suite-any-apple-silicon-mac
[pr10]: https://github.com/justrach/nanoattention/pull/10
[draft-pin]: https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/tree/cb9d9b21871526620506c9a6fb4d3f5ffff1bdc7
