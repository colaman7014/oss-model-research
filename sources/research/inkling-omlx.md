# Inkling 2 Mini：M4 Pro／48 GiB 該不該改用 oMLX v0.8.3？

**建議：保留 `:8080` 的 llama.cpp／IQ4_NL；要比較 MLX，首選 `mlx-community/Inkling-2-Mini-oQ4e-mtp`。** v0.8.3 確實支援 Mini 的循環架構、圖片、工具呼叫與多請求，並非只支援 Inkling 2 Small。但既有 GGUF 不能直接交給 oMLX 的 MLX 引擎；此外接引擎 Splash 的相容名單也不含 Inkling。若主要需求是穩定使用已下載的模型，不必遷移。若重視多輪提示快取、批次吞吐或 DSpark 草稿解碼，才值得另下載 MLX 權重比較。[固定版本](https://github.com/jundot/omlx/releases/tag/v0.8.3) · [GGUF 支援範圍](https://github.com/jundot/omlx/blob/v0.8.3/docs/Splash.md#gguf-models) · [oMLX 快取與服務說明](https://github.com/jundot/omlx/blob/v0.8.3/README.md)

## 相容性與權重

Mini 的模型類型是 `inkling2_loop`：24 層中間的 12 層共跑三遍，每個 token 實際經過 48 層，各次造訪有獨立快取。oMLX 從 v0.8.1 已有對應實作；[合併紀錄](https://github.com/jundot/omlx/pull/5468)記載同一公開 checkpoint 通過文字、圖片、同時兩個請求及 DSpark 的服務測試。[v0.8.3 註冊程式](https://github.com/jundot/omlx/blob/v0.8.3/omlx/patches/inkling2/__init__.py) · [原廠架構](https://thinkingmachines.ai/model-card/inkling-2-mini/)

| 可選權重 | 權重大小¹ | 差別與選法 |
|---|---:|---|
| [oQ4e-mtp](https://huggingface.co/mlx-community/Inkling-2-Mini-oQ4e-mtp/blob/3eea042751cd296b7266628a8342c1749242e1fe/README.md) | 16.847 GB（15.690 GiB） | 推薦起點。前 20 層專家保留原生 NVFP4，後 4 層專家轉 affine 4-bit；內含 BF16 視覺塔與 0.636 GB DSpark。|
| [oQ3e-mtp](https://huggingface.co/mlx-community/Inkling-2-Mini-oQ3e-mtp) | 13.674 GB（12.735 GiB） | 有視覺與 DSpark；所有 routed experts 改為 affine 3-bit，較 oQ4e 省約 3.17 GB。|
| [oQ2.5e-mtp](https://huggingface.co/mlx-community/Inkling-2-Mini-oQ2.5e-mtp) | 11.539 GB（10.746 GiB） | 有視覺與 DSpark；專家採 2/3-bit。記憶體緊才優先試，不把較小等同品質無損。|
| [一般 MLX 4bit](https://huggingface.co/mlx-community/Inkling-2-Mini-4bit) | [17.308 GB](https://huggingface.co/api/models/mlx-community/Inkling-2-Mini-4bit/tree/main) | 有視覺，**不含 DSpark**；與 oQ4e 不是同一套量化。卡片記載在上游 mlx-lm 分支測過，非 oMLX 發布指定首選。|

¹ oQ 數字為發布者列的張量總量，不含執行期快取、緩衝或其他程序。若要對照量化影響，也有[原廠約 20 GB 的混合 NVFP4/MXFP8 checkpoint](https://huggingface.co/thinkingmachines/Inkling-2-Mini)；不必為原生 MLX 後端自行轉換既有 GGUF。[oMLX 的 Mini 上線說明](https://github.com/jundot/omlx/releases/tag/v0.8.1)

## 實際可用的功能與限制

- **視覺與工具：** 走 VLM 引擎，輸入文字與圖片、輸出文字，非影音模型。oQ 模型已含視覺塔，不需 GGUF 的 `mmproj`。提供 OpenAI `/v1/chat/completions` 與 Anthropic `/v1/messages`；[模型模板](https://huggingface.co/mlx-community/Inkling-2-Mini-oQ4e-mtp/blob/3eea042751cd296b7266628a8342c1749242e1fe/chat_template.jinja)能宣告函式和回填工具結果，[固定版解析器](https://github.com/jundot/omlx/blob/v0.8.3/omlx/adapter/output_parser.py#L1041-L1147)將專用標記分成推理、文字、結構化工具呼叫。能解析不等於會選對工具或填對參數；用實際客戶端驗證串流、參數及工具結果的下一輪。模型作者建議限制輸出和回合數、在沙箱執行；中文可能出現斷句及混語。[服務 API](https://github.com/jundot/omlx/blob/v0.8.3/README.md) · [模型限制](https://thinkingmachines.ai/model-card/inkling-2-mini/)
- **思考開關：** 此版的 `enable_thinking:false`／`reasoning_effort:"off"` 只映射到最低 effort，不能保證不思考。需硬性禁止時，維護者指出 `thinking_budget:0` 會強制先出文字，**此時第一個輸出不能直接是工具呼叫**；一般工具代理勿一律設成 0。[維護者說明 #5556](https://github.com/jundot/omlx/issues/5556)
- **MTP、長提示與快取：** Lightning MTP 使用內含的 DSpark 做推測解碼；檔名 `-mtp` 不代表本次有啟用。v0.8.3 修正貪婪解碼在 MTP 開／關、重啟後 SSD 快取命中時的一致性，並限制滑動視窗 KV：發布者報告 98K 時 KV 約 **18→3 GB**，不是總 RAM。M5 Max 的 prefill 約 +20%、decode +10–13% 是**相對 v0.8.2**，不是相對於 GGUF 或此台 M4 Pro；不可由此推定本機可跑滿 1M。[版本測量與修正](https://github.com/jundot/omlx/releases/tag/v0.8.3) · [KV 實作](https://github.com/jundot/omlx/pull/5505)

## 最接近此機的公開測量

以下為 **oMLX 官網的社群提交，不是本機實測**：M4 Pro **20 核 GPU**、48 GB、v0.8.3、oQ4e-mtp、Python 程式碼提示，`mtp_enabled=false`、`vlm_mtp_enabled=false`，兩筆出自同一場次。

| 輸入 | 提示處理 tok/s | 生成 tok/s | 首 token | 頁面所列峰值記憶體 |
|---|---:|---:|---:|---:|
| [1,024 tokens](https://omlx.ai/benchmarks/performance/om2uy454) | 420.8 | 37.5 | 2.434 秒 | 17.7 GB |
| [4,096 tokens](https://omlx.ai/benchmarks/performance/y4qwa0ef) | 471.8 | 36.8 | 8.682 秒 | 19.2 GB |

同場 batch 1／2／4 的**合計**生成吞吐為 37.5／41.4／48.3 tok/s，不是四人各有 48.3。4K 場次另列程序 footprint 峰值 21.75 GB、整機使用量峰值 39.70 GB；不要把表內 19.2 GB 當作整機用量。[測量設定與記憶體分類](https://omlx.ai/benchmarks/performance/y4qwa0ef)

**如何決定：** 不動現有服務；若之後要評估，可選 oMLX 預設 `127.0.0.1:8000/v1`（先確認埠空閒），不要指到 `:8080`。兩種權重同時常駐會競爭 48 GiB，不能以此作公平速度比較。建議分時、同提示／輸出預算，先比 `MTP off` 的首 token 與生成速率，再獨立開 MTP，比長對話的冷／熱快取、工具回合成功率及看圖正確率；若只為單人速度，以上公開數據不足以判定應取代 GGUF。[預設服務位址](https://github.com/jundot/omlx/blob/v0.8.3/README.md) · [Hugging Face 的 llama.cpp／MLX 支援比較](https://huggingface.co/blog/inkling2mini#inference-support)
