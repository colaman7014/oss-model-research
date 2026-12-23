# 為什麼 Flint 在這台 M4 Pro 比 DSFlash 快

**結論：Flint 的每 token 工作量較少，`rec` 又針對這個模型及 M4 Pro 融合解碼。** 這兩個因素都有原始碼或公開對照支持，但本機 4.70× 是整套配置的結果，無法精確分拆。品質優勢是目前小題組的**預算內交卷率**，不是程式題或全面能力都勝出。

## 本機證據

| M4 Pro 48 GiB，短提示 | Flint／rec 0.1.2 MLX INT4 | DSFlash Q4_K_M／llama.cpp b12774，無投機 |
|---|---:|---:|
| 6 次 greedy 串流解碼中位數 | 137.81 tok/s | 29.30 tok/s |
| 首 token 中位數 | 254 ms | 671 ms |
| 14 題耗時合計 | 164.8 秒 | 1,109.4 秒 |
| 14 題總生成 token | 18,800 | 30,706 |
| 指令遵循 | 5/5 | 4/5 |
| Python／多檔案除錯驗證案例 | 48/48、24/24 | 48/48、24/24 |

雙方配置 131,072 context，正式題的最長實際輸入是 516／686 tokens，速度探針的輸入是 36–59 tokens、輸出固定 256 tokens。正式題使用相同使用者文字、temperature 1、top-p 0.95、top-k 20、seed 42 與 8,192 輸出上限；但各用自己的 tokenizer、模板、KV 格式與取樣實作，DSFlash 額外有 `Thinking effort level: 0.9`（`high`）。同一個 seed 與 token 上限不是跨模型相同的取樣軌跡或字元預算。數字來自 Flint 摘要、DSFlash 摘要及測試程式。

Flint 在 14/14 題上的牆鐘耗時都更短。DSFlash 只在 7/14 題生成更多 token，總量差距受字母題觸頂影響；排除字母題，總生成量仍為 17,377 vs 22,514，耗時仍是 152.7 vs 813.2 秒。可分開看「每秒生成多少」與「交卷共生成多少」；不能把不同 tokenizer 的 token 差直接當成思考量。綜合耗時也不等於用總 tokens 除以 greedy decode 中位數。

## 效能歸因：工作量與執行路徑

- **整個模型較大，但每 token 動用得較少。** [Flint][flint] 約 39.8B 總參數、2.5B active（含輸出頭）；每個 MoE 層從 256 個專家選 6 個，另有 shared expert。[Inkling 2 Mini][inkling] 26.4B，從 128 個選 8 個；24 層的中間 12 層按 [DSFlash 保留的架構][dsflash]執行三次，總共 48 次 layer application。原廠的 3.4B 是單趟，計入重複工作約 5.4B。它重複使用同一批權重，並非儲存 5.4B 組不同權重。[b12774 forward][loop] 確實建了重複 core 與跨 pass 訊息。這支持「每 token 的模型工作量較高」，active 參數比不等於 FLOPs、實際頻寬或速度比。
- **`rec` 不是一般 MLX 預設模型路徑。** [v0.1.2 裝置 profile][device]單列 M4 Pro；[decoder][decoder]把注意力、路由及專家等組成 Flint 專用的 Metal fused forward。[逐 token 程式][engine]以 resident sampler 分批回傳結果；[取樣分支][sampling]中，這次 T=0 的測速走裝置內 greedy packet（最多八個 token，仍逐步自回歸，並非投機解碼），正式題 T=1/top-p 0.95/top-k 20 則走 filtered path，仍使用 fused forward，但不可把 greedy packet 的吞吐直接套到它。這是減少中間資料搬運與 CPU/GPU 同步的合理機制，未做本機 GPU profiling 量化各項收益。llama.cpp 那臂本身也使用 Metal offload 和 Flash Attention，並不是 CPU-only。
- **量化格式和 kernels 一起影響帶寬。** [Flint MLX][int4]是 group-64 affine INT4，輸出頭也用 4-bit，embedding 為 INT8；[`QATModel`][qat]列出實際量化選擇。DSFlash 是另一種 Q4_K_M GGUF。完整 Flint 權重約 22.6 GB，反比 DSFlash GGUF 約 17.5 GB 大；此機能分時載入兩者。不能用總檔案大小或「都是 Q4」來預測只讀取活躍專家的解碼速度。本輪沒有能證明 swap 或哪個算子是主要瓶頸的資料。
- **有外部同模型對照支持引擎因素。** Recursive 的[官方圖][curve]用 Flint 在 M4 Pro 48 GB、1K 實際輸入比較 rec 131.2 vs llama.cpp 88.0 tok/s（約 1.49×）；[Kapitsa 公開對照][kapitsa]不同 M4 Pro／版本量到 126.56 vs 79.57（約 1.59×）。這些同模型比較仍有格式／版本差異，不能把 1.5× 從本機 4.70× 除出去當架構貢獻。Inkling 在另一個專用引擎的速度亦不能直接套用到此機上的 DSFlash。DSpark 的草稿、驗證都要花時間，接受率非淨加速；應以同 DSFlash Q4_K_M 的實測判斷這項配置。

## 品質：完成穩定性與模型能力不是一回事

- **基準只差字母題。** Flint 1,423 tokens 正常交卷且通過，DSFlash 走到 8,192 還無正文；這是該低預算設定的交卷失敗，不能判定它不會解。兩方實際執行的 72 個程式驗收案例全過，這組題對程式能力有滿分上限，無法分高下。[原版 Inkling 卡片][inkling]也列出反覆檢查／推理卡住的已知行為。
- **訓練目標有差，但不是本次差距的證明。** [Flint][flint]從頭訓練，SFT 與 RL 包含程式、指令和 agent 任務；[Jackrong][dsflash]是 Inkling 基底加 DeepSeek 教師 CoT LoRA、合併後才量化，公開數據只報 STEM MMLU-Pro 子集（相對基底 1,387 vs 1,383 / 1,500），沒驗證程式或指令遵循。不能把字母題歸咎於量化、蒸餾、`high` 或架構中的任一個因素。Flint 自己的原廠難題建議上限也比本機這次高。

## 如何拆因

1. **不新增底座權重**：只用現有 DSFlash Q4_K_M，同引擎、同模板、投機關閉，以 `high` 對 `low`（需要時補 `minimal`）在字母、grid 及較難除錯題跑固定多個 seeds，比交卷率、答案／測試通過、生成量與牆鐘時間；這拆的是推理設定，不是模型。若看 DSpark，再獨立做同設定 on/off。
2. **要拆引擎因素才另取 Flint Q4_1**：在相同短提示與固定 256 token 的條件，用 Flint 分別跑 `rec` MLX INT4 與 llama.cpp Flint Q4_1，再與同一版 llama.cpp 的 DSFlash Q4_K_M 比。Flint 的儲存格式仍不同，只是較窄的引擎＋格式對照；比較品質還需要更難的題、多 seed 和實際工具驗收。要測真實 128K 則另加長提示，不重用這輪短提示結論。

[flint]: https://huggingface.co/RecursiveSI/flint/tree/2a247be0c0aec895ccb0ac7ca92229ec6df37288
[inkling]: https://thinkingmachines.ai/model-card/inkling-2-mini/
[dsflash]: https://huggingface.co/Jackrong/Inkling-2-Mini-DSFlash-GGUF/blob/9afe72734d947b5a4c30b95c6c629076a511c219/README.md
[loop]: https://github.com/ggml-org/llama.cpp/blob/171527522/src/models/inkling2-loop.cpp#L80-L121
[device]: https://github.com/recursive-oss/rec/blob/v0.1.2/engine/src/rec_mlx/kernels/device.py
[decoder]: https://github.com/recursive-oss/rec/blob/v0.1.2/engine/src/rec_mlx/kernels/__init__.py
[engine]: https://github.com/recursive-oss/rec/blob/v0.1.2/engine/src/rec_mlx/engine.py#L244-L318
[sampling]: https://github.com/recursive-oss/rec/blob/v0.1.2/engine/src/rec_mlx/kernels/sampling.py#L62-L122
[int4]: https://huggingface.co/RecursiveSI/flint-int4/blob/3b93f9053b530488405ae9fca51d4900d6ce21f0/README.md
[qat]: https://github.com/recursive-oss/rec/blob/v0.1.2/engine/src/rec_mlx/quantized.py#L16-L47
[curve]: https://raw.githubusercontent.com/recursive-oss/rec/v0.1.2/.github/assets/throughput.svg
[kapitsa]: https://github.com/nace-ai/kapitsa/tree/main/bench/results/2026-10-22-flint-m4pro
