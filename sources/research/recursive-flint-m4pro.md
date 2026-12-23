# Recursive Flint：M4 Pro 48 GiB 實測可行性

**可本機實測。首選 Recursive 的 `rec v0.1.2`＋官方 MLX INT4，先單路 32K；若只想沿用已安裝的引擎，選官方 Q4_1 GGUF＋現有 llama.cpp b12774。** 此機 M4 Pro **16 核 GPU**、48 GiB、Darwin arm64、macOS 27.3.0、約 235 GiB 可用磁碟，符合 [rec 發行版的 CPU／記憶體檢查][preflight]。`:11500` 無 listener；Prime `:8080` 為 `inkling-prime`、健康正常，本輪研究未停它。跑速度對照時兩套分時載入，不能因為 port 不同就假定不競爭統一記憶體／GPU。

## 模型與工件

[Sumus 文章][sumus]是轉述兼商業比較；以 [Recursive 公告][launch]、[模型卡][card] 和釘版原始碼為準。Flint 是從頭訓練的文字 MoE，非 Qwen／Inkling 的蒸餾或 LoRA。39.8B total、約 2.5B active（含輸出 head），49 層、每 MoE 層 256 routed experts 選 6 加 1 shared；35 層滑窗（513）、14 層全注意力。文中 512K 是發布方聲稱的上限；公開權重卡及 rec 固定 manifest 配置為 **262,144，prompt＋output 共用**，不是本機無 swap、低 TTFT 的保證。權重及 rec 程式碼皆 Apache-2.0，非視覺模型。

| 路線 | 官方權重，十進位 GB | 這台判斷 |
|---|---:|---|
| **[rec v0.1.2][rec] + [MLX INT4][int4]** | **22.57 GB / 21.02 GiB**（另 288 MB runner） | 優先驗 Apple 專用 decode 加速，原廠要求約 30 GB 可用磁碟、至少 48 GiB；單 session。 |
| **llama.cpp b12774 + [Q4_1 GGUF][gguf]** | **25.99 GB / 24.21 GiB** | 不必再裝 runtime。Flint 的[上游合併][merge]在此版之前，精確 tag 有 [Flint forward][src]，上游 PR 已在 M4 Pro 測官方 Q4_1；此主機尚未載入這檔。 |
| [NVFP4 GGUF][nv] | **22.86 GB / 21.29 GiB** | 官方主要測 NVIDIA。b12774 有 [Metal NVFP4 實作][metal-nv]，不等同此檔整條路已在 M4 驗證。非首選。 |
| [BF16][card] | **79.58 GB / 74.11 GiB** | 48 GiB 無法全常駐；官方 SGLang 配置用 H200/B300。不必為此機測該型態。 |

固定版本與雜湊（預期值未對完整權重重算）：`rec` v0.1.2 tag commit `0a4aea6e212c26b2ccb155cb8aa9a978a74fa106`，`rec-darwin-arm64` SHA-256 `cf7971cccbc657b1000ee80ee8de2817fe2b93ffb5f7c170b142adc1de41325b`；其[內建 manifest][manifest]逐檔 pin `flint-int4@3b93f9053b530488405ae9fca51d4900d6ce21f0`。`flint-int4-q4_1.gguf` pin `9c47151036bc2c34331142dda04488bceab2bc9f`，SHA-256 `43c07baccdba42eb7528a9630ee15699b1942c297291dc1b39a061f508ee1a4b`；已讀前 9 MB 證實 GGUF v3／`general.architecture=flint`／內嵌 Jinja。Q4_1 由 MLX 的已訓練 INT4 codes 轉出，但 embeddings／浮點張量的儲存方式不同，不保證兩條路逐 token 相同。NVFP4 pin `6ec43e19b565fc8d560e2d04985d7724f20673bf`，SHA-256 `97cc8009ff9b132d5cf3c488e6767962bb5a5dc158a90ed661bbbddf876b8bde`。現有 `huihui-eval/bin/llama-b12774/llama-server --version` 回報 `171527522`（`1.1.0-dev`）。

## 哪些公開成績能參考

- **125+ tok/s 指短上下文解碼，不含 prefill／載入，也不是六題完成時間。** [rec 官方圖][curve]是 M4 Pro 48 GiB、1K–252K 輸入、固定 1,024 輸出／每長度五次，rec **131.2 → 22.6 tok/s**、llama.cpp **88.0 → 8.6 tok/s**（1K → 252K）；圖未寫 GPU 核數。
- [Kapitsa 開發者的公開對照][kapitsa]有原始日志與方法，但用 **20 核 GPU M4 Pro** 和較舊的 `rec 0.1.0`／`llama.cpp b11804`。32K server 配置、短 decode 下 **126.6／79.6 tok/s**，報峰值 27.86／26.94 GB；128K 實際輸入 sweep 為 **35.2／23.8 tok/s**，各點一次、短測有背景 GPU 負載。Kapitsa 是另一個有 Flint 支援的 Apple 引擎，該場短 decode 與 rec 在測量波動內、128K 較快；不是這台 16 核的速度排名。不要把大開窗設定與實際長輸入混同。
- [Recursive 評測][card]報 SWE-bench Verified **74.2% BF16／74.1% NVFP4**、Terminal-Bench 2.1 **54.9% BF16**；配合特定 harness、sampling、至少五次取平均 pass@1，非 rec INT4 本機實測。作者的 SWE-bench Pro v2 不是可直接套用的另一公開排行榜成績。[獨立小樣本][ind]在 RTX PRO 6000／vLLM／NVFP4 報 SWE-bench Verified 離線 **40/50**、LiveCodeBench **37/45**，一次／題，非 Mac；同一操作者將可上網而抓到現成修正的高分列為無效。若要評估專案除錯，用無網路的測試資料／工作副本，核對實際 diff 與測試，避免機密及答案外洩。完整大 benchmark 並非六題能重現。

## 首測方案

1. **不走 `curl | bash`／Homebrew tap 或自動安裝 Pi。** 將 [釘版 Darwin arm64 asset][rec] 下載到獨立 `flint-eval/`，比對 SHA-256 後才執行，設絕對 `XDG_DATA_HOME` 限定模型／設定位置。官方安裝器可改 PATH、symlink 或停其管理的舊服務；直接取檔避免這些變更，雜湊本身不證明第三方執行檔安全。可先 `rec doctor`、`rec pull`，由其固定 manifest 檢查各權重，不必先停 Prime；量測前另行分時。`rec serve --port 11500 --context 32768`，OpenAI `/v1/chat/completions`，模型 `flint`，用同 data root 的 `rec auth token`（不可寫入結果檔）；只呼叫本機 API 不需要 Node 或 Pi。官方引擎單路，忠實比較不開併發。
2. 先驗健康、模型 ID 和算術正確正文，再用原六題、每題 1,200-token cap 跑一次可比較的預算壓力測試。**Flint 官方思考常開**，不能拿 Huihui 的 `enable_thinking:false` 或 Prime 的 `effort` 當支援；把 1,200 觸頂視為該預算下未交卷，不等於模型不會解。另做正式 Flint 臂，用作者建議 `temperature=1 / top_p=0.95 / top_k=20`、固定 seeds、合宜較大 cap（32K 配置下輸出必須留 prompt 空間）；壓力臂與原廠臂分開排名。字母題核真詞，程式題用隔離驗證器，工具只接合成無副作用函式，檢查 call→回填→正文；遵循官方 template 並保留 `reasoning_content`，不照搬 Qwen parser 或自行改 stop。
3. 先記冷 TTFT、prefill、解碼 tok/s、交卷率、正文／總 tokens、峰值及 swap；固定 prompt 實長做 1K／8K，另開 32K 配置做長提示時預留輸出空間，再考慮更長窗。若要比兩引擎，另下載 Q4_1，沿用 32K、單槽、F16 KV、`-ngl all -b 256 -ub 128 -fa on --jinja --cache-ram 0 --host 127.0.0.1 --port 18136`（埠先核空閒），記錄量化差。準備完成才停 Prime，Flint 測完退出並恢復 `local.llamacpp-inkling-prime`，驗 `/health`、`/v1/models` 與實際生成。不預設開啟 agent 的 shell／檔案權限。

本輪只查文件、release metadata、原始碼、GGUF 範圍 header，並 `hf download --dry-run`（MLX 22.6 GB／Q4_1 26.0 GB）。**沒下載整模型、安裝 rec 或實際推論**。

[sumus]: https://sumus.im/blog/recursive-flint
[launch]: https://recursive.com/updates/introducing-recursive-flint
[card]: https://huggingface.co/RecursiveSI/flint/tree/2a247be0c0aec895ccb0ac7ca92229ec6df37288
[rec]: https://github.com/recursive-oss/rec/releases/tag/v0.1.2
[preflight]: https://github.com/recursive-oss/rec/blob/v0.1.2/cli/platform.go
[manifest]: https://github.com/recursive-oss/rec/blob/v0.1.2/packaging/flint-int4-mlx.json
[int4]: https://huggingface.co/RecursiveSI/flint-int4/tree/3b93f9053b530488405ae9fca51d4900d6ce21f0
[gguf]: https://huggingface.co/RecursiveSI/flint-int4-gguf/tree/9c47151036bc2c34331142dda04488bceab2bc9f
[nv]: https://huggingface.co/RecursiveSI/flint-nvfp4-gguf/tree/6ec43e19b565fc8d560e2d04985d7724f20673bf
[merge]: https://github.com/ggml-org/llama.cpp/pull/30928
[src]: https://github.com/ggml-org/llama.cpp/blob/b12774/src/models/flint.cpp
[metal-nv]: https://github.com/ggml-org/llama.cpp/pull/32825
[curve]: https://raw.githubusercontent.com/recursive-oss/rec/v0.1.2/.github/assets/throughput.svg
[kapitsa]: https://github.com/nace-ai/kapitsa/tree/main/bench/results/2026-10-22-flint-m4pro
[ind]: https://github.com/DataCraftsmanAU/flint-independent-eval

## 本機執行紀錄

見[本機模型測試清單](local-model-runs.md)。OMP 已註冊 `rec-local/flint`，Prime 權重與服務保留供切回。
