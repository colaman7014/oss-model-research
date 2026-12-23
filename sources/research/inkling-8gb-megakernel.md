# Inkling 2 Mini：8 GB 筆電能跑嗎？M5 Max 的 194 tok/s 又是怎麼來的？

**兩個數字不是同一套配置。** 8 GB 的說法來自 AtomicChat 的低位元 GGUF；123／194 tok/s 則是 megakernel-zoo 用原始 checkpoint 在 **48 GB、40 核 GPU 的 M5 Max** 上的單序列解碼成績。前者可以試，沒有足夠證據當成實體 8 GB 筆電的日用方案；後者不能載入那份 GGUF。[AtomicChat 發文][quant-post] · [Mac engine][mac]

## 1. 8 GB：裝得下檔案，不等於跑得動

Thinking Machines 公布的是 26.4B MoE，每層每 token 選 8/128 專家；24 層的中間 12 層跑三遍，所以是 48 次 layer application、約 5.4B effective active parameters。稀疏路由少算、少讀一部分權重，不會讓其餘專家從模型檔消失。原始 checkpoint 約 20 GB，官方支援 Apple silicon **32 GB 起**；這不是對第三方 GGUF 的硬下限。[原始模型卡][base]

| AtomicChat 量化 | 權重 GB（十進位） | 權重 GiB | BF16 top-1 一致率 | 平均 KL divergence ↓ |
|---|---:|---:|---:|---:|
| AD-IQ1_S | 6.88 | 6.41 | 79.5% | 0.278 |
| AD-IQ1_M | 7.26 | 6.76 | 81.1% | 0.236 |
| AD-IQ2_XXS-Q2 | 7.90 | 7.36 | 84.3% | 0.158 |
| AD-IQ2_M | 8.67 | 8.07 | 85.7% | 0.130 |
| AD-Q4_K | 16.53 | 15.39 | 96.3% | 0.0080 |

來源：[現行模型卡][gguf]、[逐檔 TSV][tsv]。公告時說 6 個，現行清單有 16 個量化主模型（6.88–27.74 GB）；其中舊 layout 的 `Q4_K_M`／`Q5_K_M` 卡片標為不適用於 b12600。小檔案的 `AD` 是逐 tensor 混合量化，並非整個模型都是 1 bit。測試是 30 種語言、87 × 4096 tokens，對照是原始 NVFP4/MXFP8 權重反量化成 BF16，不是另有一份未量化 BF16 訓練權重。**81.1% 指相同前綴下 argmax 相同的位置比例**，不是答對率、程式碼通過率或完整回答相同率。`IQ1_M` 比 `IQ1_S` 多 0.36 GiB，top-1 多約 1.5 個百分點；是否值得，取決於實機是否還留得下 runtime。

- **8 GiB 全機 RAM／Mac 統一記憶體**：若權重全常駐，`IQ1_S` 只剩 **1.59 GiB**，`IQ1_M` 剩 **1.24 GiB**，尚未算 OS、KV cache、算圖與其他行程。[模型卡][gguf] 估約 1 GB buffers 加 KV，實際依 backend/context/batch 而異。mmap 可按需載入、回收檔案頁，但不保證熱工作集塞得下；頻繁重新讀頁也會拖慢。CPU MoE offload 可避開部分 Metal 配置限制，**不會增加這台機器的總 RAM**。沒有找到 `IQ1_S`／`IQ1_M` 在實體 8 GB 筆電公布的、可重現的 RAM／swap／tok/s 數據。
- **8 GB 獨顯 VRAM、另有系統 RAM**：已有人實測。[AtomicChat 指南][atomic-guide] 推薦 `AD-IQ1_S`、短 context、部分 expert layers 留在 CPU RAM。另一位測試者的 [原始 CSV][rtx-csv] 在 Windows RTX 4060 8 GB（未接螢幕）、`q8_0` KV、`-ub 32` 的條件下，`IQ1_M` 32K／`IQ1_S` 48K 都通過長文檢索，長 prompt 後分別 **45.81／46.93 tok/s**；`IQ1_S` 64K 則溢到 shared GPU memory、降到 **30.38 tok/s**。這些列用 llama.cpp `e412c6f` + #32704；有獨立系統 RAM，不可外推到 8 GB 全機。[測法][rtx-method]
- **Atomic Engine 的「8 GB」是另一種意思。** [作者實測][atomic-engine-post] 用 SSD 隨需讀 expert，`AD-Q4_K` 檔仍是 16.53 GB。在 **18 GB M3 Pro** 給 engine 約 8 GB 預算，報約 **10 tok/s**；在 **64 GB M5 Max** 同類預算、4K context 的一個摘要請求報 **43 tok/s、6.3 GiB peak RSS**。不是 8 GB 筆電實測；RSS 也不含全系統成本，冷 HTTP 請求不等於冷 OS 檔案快取。這是 [Atomic Engine fork 的 Metal profile][atomic-engine]，`--engine-budget-mib` 是引擎受管記憶體，不是 OS 上限；想保留 Q4 品質才值得另測這條路。
- **要在 8 GB 全機試同一模型，有兩條更有餘裕的實驗路線。** [LookAtMyQuant 3.85 GB 版][lamq] 需專用 MLX runtime，作者報含 drafter 的 **4.57 GiB decode peak** 是在 M5 Max，不是 8 GB Mac；極低位元也有品質代價。Atomic Engine 則另有 [4 GiB 引擎預算範例][atomic-engine-4g]，以 `AD-IQ2_M` 從 SSD 串流 experts，作者在 M4 Max 的 912-token 短 prompt 報 **18.26 tok/s**；4 GiB 不含所有主機與 OS 成本。兩條皆比硬塞 6.76 GiB 全常駐更有測試價值，但都不是實體 8 GB 的驗證。

## 2. 123／194 tok/s：哪個 workload、跟誰比？

[Mac 報告][mac-report] 和 [baseline 設定][baseline]：同一台 M5 Max 48 GB、40 核 GPU，batch 1，HTTP，64-token 輸入、生成 1,024 tokens，greedy。兩欄是兩個 workload 的 decode 速率，不是同一 prompt 的上下限，也不包括首次長 prompt 的 TTFT。

| 引擎 | 權重 | Synthetic tok/s | Natural tok/s |
|---|---|---:|---:|
| megakernel-zoo Track C | 原 checkpoint | **123** | **194** |
| oMLX 0.8.3 + DSpark | oQ4e | 73 | 120 |
| llama.cpp PR #32218 + DSpark | Q4_K_M | 49 | 61 |
| mlx-lm | 原 checkpoint | 33 | 33 |

- 「1.6–1.7×」精確指對實驗裡最快的基線 **oMLX + DSpark**：synthetic **1.70×**、natural **1.62×**。123／194 是六次評估的中位數；加入服務功能後的[完整重測][mac-final] 是 **122／193 tok/s**（四捨五入）。oMLX／llama.cpp 用不同量化，不能把比值當成純 kernel 的同權重對比；同 checkpoint 的 `mlx-lm` 對照未啟用 DSpark。LM Studio 未測；Mac 版本沒有獨立審計。[Mac 報告][mac-report]
- Track C 用 MLX 加執行時編譯的 Metal kernels，保留 NVFP4／MXFP8／BF16 的值，有些 BF16 矩陣用可還原原位元的 12-bit 編碼。**194 不只靠 MTP**：除了原 checkpoint 的 `mtp.safetensors`（DSpark），還用 n-gram 複製提出候選；同一引擎關閉複製時，synthetic／natural 約 **114／146 tok/s**。候選由 target 一次驗多列，能接受幾個與內容有關。作者的另一組短篇故事 chat 只有 **76 greedy tok/s**；19,683-token agent prompt 冷首 token 要 **21.7 秒**。[對照實驗][mac-run] · [服務測量][mac]
- **Exact 的對照是自己的逐 token 解碼**，不是另一家引擎或 1-bit GGUF；採樣比對也用它自己的同 seed sampler。`mkserve` 預設 fast prefill 與 exact prefill 的 KV 末位有差，故不能把預設服務的全文結果宣稱等於全程逐 token 的路徑；需要時選 `--prefill exact`。[精確性與預填充][mac]
- 作者記錄 4K context 約 **22.1 GB** 在用，32K 約 **27.7 GB**，再另有約 6 GB MLX buffer cache；建議 **約 36 GB 以上**。Mac 引擎已在 `main`，看 `mac/README.md`（根 README 主要是 CUDA 那篇）。其他 Apple 晶片可嘗試，作者未驗證其速度；只做文字，單序列，請求排隊。[Mac 安裝與限制][mac]

## 3. 實體 8 GB Mac 的最小驗證

[llama.cpp b12600 或更新][release]，用已轉為合併版 `inkling2_loop` layout 的 GGUF；不要混入舊 #32695 或另一家 GGUF 的自訂 build。先 `IQ1_S`／純文字／512 context／單槽／小 batch，不帶 projector、draft、`mlock`，不改 `iogpu.wired_limit_mb`。此配置是**探測起點**，不是已通過的 8 GB 配方。`-fit on` 僅嘗試調整未鎖定的設定以配合裝置預算，不會保證整機 RAM 夠。[gguf][gguf] · [server 參數][server]

```sh
quant=IQ1_S
file="Inkling-2-Mini-AD-${quant}.gguf"
hf download AtomicChat/Inkling-2-Mini-GGUF "$file" \
  --revision 309509848b3151419aa26d069eb03db57fd29a00 --local-dir ./inkling-gguf
llama-server -m "./inkling-gguf/$file" --alias inkling-8gb \
  --host 127.0.0.1 --port 18127 --jinja --no-webui --no-warmup \
  -c 512 -np 1 -b 64 -ub 32 -fit on --no-repack --cache-ram 0 --ctx-checkpoints 0
```

另開終端：先送實際生成請求，不能只憑 `/health`。前後都記 `sysctl vm.swapusage`、`memory_pressure -Q` 與「活動監視器」的記憶體壓力；生成期間也看壓力是否持續升高。不要把 Metal 配置與程序 footprint 相加：Apple silicon 的 CPU/GPU 共用實體記憶體，兩個計數可能涵蓋同一批頁面。[Apple 記憶體說明][apple-mem]。`/completion` 是不套聊天模板的負載探測；正式要對話，另用 `/v1/chat/completions` 驗一題有已知答案的繁中短題，`chat_template_kwargs: {"reasoning_effort":"minimal"}`、限制輸出長度，確認拿到的是答案而非截斷的思考。[請求與 timings][server]

```sh
curl -fsS --max-time 120 http://127.0.0.1:18127/completion \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Write five short facts about the Moon:\n1.","temperature":0,"n_predict":64,"cache_prompt":false}' \
  | jq '{content, stop_type, timings}'
```

**判定**：至少能反覆生成、沒有 OOM／持續高記憶體壓力或 swap 持續增加，才能試 `IQ1_M`（只改 `quant`，同 prompt 重比）。若是 Metal 配置失敗而整機仍有餘裕，可試 `--n-cpu-moe 4`，同條件重測；若是整機已吃緊，不宜放寬 wired limit，日用改用較小模型。要比較可用性，分別記冷啟動、首 token（串流量測）、`timings.prompt_per_second`、`timings.predicted_per_second`，再測自己的短繁中、JSON 或程式任務；不要以 top-1 或單次 tok/s 代替。

本次核對了 HF manifest、下載 dry-run、主機與執行檔。此機是 **48 GiB M4 Pro**，PATH 裡的 Homebrew `llama-server` 是 **b12359**，太舊；現有 `:8080` 是另建的 **`19bc41d`**，不需替換。這次沒有下載低位元權重、在 8 GB 真機產生 token，或改動現有服務。對這台 M4 Pro，日用沿用[既有 IQ4_NL 方案](inkling-m4pro-decision.md)；若要研究加速，獨立時段再用 `mkserve` 跑同一份 prompt／輸出長度對照，**不要用 `mkserve bench` 的重複續寫數字對比 123／194**。[Mac bench caveat][mac]

## 本機執行紀錄

見[本機模型測試清單](local-model-runs.md)。

[base]: https://huggingface.co/thinkingmachines/Inkling-2-Mini
[quant-post]: https://x.com/atomic_chat_hq/status/2123908975205007590
[gguf]: https://huggingface.co/AtomicChat/Inkling-2-Mini-GGUF/blob/309509848b3151419aa26d069eb03db57fd29a00/README.md
[tsv]: https://huggingface.co/datasets/AtomicChat/Inkling-2-Mini-GGUF-metrics/blob/298cd819ae69d1f9268b70c3aa47b5ef3832ff7d/results/summary.tsv
[atomic-guide]: https://atomic.chat/blog/guides/how-to-run-inkling-2-mini-locally
[atomic-engine-post]: https://www.reddit.com/r/LocalLLaMA/comments/1y3v55v/we_squeezed_our_165gb_inkling_2_mini_quant_into/
[atomic-engine]: https://github.com/AtomicBot-ai/atomic-engine/blob/e110381ae2066d4f5018585263b9b302cd2f4516/docs/atomic-engine-release.md#inkling-2-mini-ad-q4_k-with-dspark-3
[mac]: https://github.com/dangxingyu/megakernel-zoo/blob/95e315c808a7d935c10ef924a8fc0d901bfc3b89/mac/README.md
[mac-report]: https://github.com/dangxingyu/megakernel-zoo/blob/95e315c808a7d935c10ef924a8fc0d901bfc3b89/runs-mac/report-20261123/inkling-2-mini-m5max.html
[mac-run]: https://github.com/dangxingyu/megakernel-zoo/blob/95e315c808a7d935c10ef924a8fc0d901bfc3b89/runs-mac/fable-c-m5max-2/notes/summary.md
[baseline]: https://github.com/dangxingyu/megakernel-zoo/blob/95e315c808a7d935c10ef924a8fc0d901bfc3b89/baselines/mac/README.md
[release]: https://github.com/ggml-org/llama.cpp/releases/tag/b12600
[server]: https://github.com/ggml-org/llama.cpp/blob/b12600/tools/server/README.md
[rtx-method]: https://huggingface.co/drofn/Inkling-2-Mini-8GB-GGUF/blob/1101a9e52698296910262e191abde703e4f9e2ea/measurements/README.md
[rtx-csv]: https://huggingface.co/drofn/Inkling-2-Mini-8GB-GGUF/blob/1101a9e52698296910262e191abde703e4f9e2ea/measurements/fit_tests.csv
[lamq]: https://huggingface.co/shinmegamiboson/Inkling-2-Mini-LookAtMyQuant-3.9GB
[atomic-engine-4g]: https://github.com/AtomicBot-ai/atomic-engine/tree/engine-development#run-inkling-2-mini-on-apple-silicon
[apple-mem]: https://developer.apple.com/documentation/xcode/analyzing-the-memory-usage-of-your-metal-app
[mac-final]: https://github.com/dangxingyu/megakernel-zoo/blob/95e315c808a7d935c10ef924a8fc0d901bfc3b89/runs-mac/final-eval-20261123/result.json
