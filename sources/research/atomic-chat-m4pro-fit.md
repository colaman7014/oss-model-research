# Atomic Chat v2.6.6 適合這台 M4 Pro 嗎？

**建議：有桌面聊天需求才試 Atomic Chat，先只當前端；推論繼續交給現有的 Splash。** 若主要用 OMP／Muse，沒有必要改服務或模型。現行是 `JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e`（MLX）＋ `RadixArk` DFlash2，走 `127.0.0.1:8080`、模型 ID `qwen4`；啟動設定為 128K、可同時處理 2 個請求、`--max-memory 32G`。[啟動腳本](../../../tmp/qwen4-eval/start-qwen4-splash.sh#L9-L25)與[本機日誌](../../../tmp/qwen4-eval/qwen4-splash-service.log#L4520-L4521)確認服務曾以這份權重和 128K 啟動；[其中一次請求](../../../tmp/qwen4-eval/qwen4-splash-service.log#L5868-L5870)輸入 77,353 tokens（76,960 命中快取），decode 101.3 tok/s。這不是冷跑 128K，也不是與 Atomic Engine 的對照跑分。

## 發行版、硬體與後端

[最新穩定版 v2.6.6][release]於 2026-12-07 發布，有約 464 MB 的 macOS Universal DMG。**以 Releases 為準**：[tag 的 README][tag-readme]下載按鈕仍連到 v2.6.5，也還沒列 Atomic Engine；[後續 README 變更][compare]才補上引擎和 NVIDIA 跑分。v2.6.6 實際已能在首次啟動時**選擇**下載相容的 Atomic Engine，沒有可用組建時會隱藏它。[桌面版鎖定 `atomic-chat-core` 0.24.16][app-package]；core 管理後端、模型和 API，不是另一套推論引擎。README 列的 macOS 13.6+ 是 app 的一般需求，8／16／32 GB 是 3B／7B／13B 的粗估，不是 Qwen4 35B 或 128K 的保證；Node、Yarn、Rust 等是**從原始碼建置**的條件，不是安裝 DMG 的步驟。

| Apple Silicon 後端 | 對這台機器與既有 checkpoint 的意義 |
| --- | --- |
| **MLX-VLM** | 支援 Apple Silicon，`mlx-server` 由 app 按需另下載。官方[組建清單][mlx-manifest]目前指向 v0.7.12／`1f48deb`（約 255 MB）。[現用 checkpoint 的設定][jj-config]是 `qwen4_moe`，沒有自帶 `model_file`；該[組建原始碼][mlx-code]沒有這個模型模組，[載入器也沒有別名][mlx-loader]；名稱相近的 `qwen4_exp` 是 Qwen3.8-Flash-Next 路徑。**依原始碼判斷，這個組建無法直接載入現用 oQ4e**，未實跑。即使有通用 DFlash2 程式碼，也不能據此認定 `oQ4e + RadixArk DFlash2` 或[模型的繁中模板與詞元遮罩][jj-card]可原樣移植。 |
| **官方 llama.cpp／TurboQuant fork** | 有 macOS Metal 路徑；[全新安裝預設是 upstream][llama-default]，本次查到[目錄提供 `b13043` arm64][llama-builds]。TurboQuant fork 是另一個可手選的 GGUF 後端，提供 `turbo3`／`turbo4` KV cache；模型架構、MTP 與 projector 相容性仍看版本。[本機先前跑過的 Bartowski `IQ4_XS` GGUF](qwen4-splash177-dflash2-6bit-m4pro.md#結論摘要)可作對照，但不是現用的 MLX 檔，也未在 Atomic Chat 內驗證；兩種 llama.cpp 路徑都不能直接載入現用 MLX safetensors。 |
| **Atomic Engine** | PolyStrata 分支；[r3 正式組建][engine-release]有 `macos-arm64-metal`（worker 約 1.6 MB，權重另下載）。[Metal 清單][engine-manifest]核准官方 `AD-IQ2_XS`、`AD-IQ3_S`、`AD-Q4_K_M-Compact`（24.23／31.09／36.02 GB），以及 AtomicChat 自家的 Uncensored `AD-IQ2_XS`、`AD-IQ3_S`。[Hub 的啟動資格][engine-adr]不是看到 GGUF 就能跑；Bartowski `IQ4_XS` 和 JJchih MLX 都不是清單中的檔案。Qwen4 路徑仍屬實驗性：純文字、單裝置、一次一個請求，走**內嵌 MTP**，不支援外部 DFlash2 草稿。[上游限制][engine-notes]。 |

**同名 Uncensored 不等於同一份 checkpoint。** JJchih 是 OpenUncensored 衍生的 oQ4e（七個 MLX 分片，約 35.22 GB，帶繁中設定）；Bartowski 是同一母版的另一個 GGUF 量化；[AtomicChat 自家版本][atomic-card]是另外的權重編輯。AtomicChat 模型卡記載其 HF `main` 已移除舊版 1.8 GGUF；新版 `recompute-20261205` 的同名 `IQ3_S` 雜湊不同，不能當作 r3 舊檔。[Hub catalog][catalog]則仍鎖定[歷史 revision `ba0c5c9`][atomic-rev]；當次查詢兩個舊檔的下載端點均回傳轉址，宣告大小及 SHA-256 都符合 r3，未下載或驗證完整檔案。

**效能與空間：** 本機是 [M4 Pro 48 GiB][m4]，不是上游的 M4 Max 48 GB。上游用 `AD-IQ3_S`＋內嵌 MTP，在 2K／32K 輸入各跑一次 128-token 輸出，decode 為 **108.88／106.27 tok/s**；這與本文的 Splash 暖快取長請求、以及 README 的 CUDA 跑分都不可直接比較。[Metal 測試條件][metal-results]。r3 的 131,072 tokens 是清單上限，不代表這台能在相同負載下跑滿；磁碟檔案大小也不等於常駐記憶體，請為模型、KV cache 與系統留餘裕，不要同時載入兩個 35B 模型。

## 怎麼試最省事

- 只想要 GUI：在 **Custom Endpoint** 新增 `Splash`，Base URL 設 `http://127.0.0.1:8080/v1`，API key 留空，選 `qwen4`。Atomic Chat 自己的 API 預設 `:1337`，不要把它填回自訂端點。此路徑依 [v2.6.6 端點設計][endpoint]、[同埠防迴圈規則][loopback]及[無 key／工具能力規則][tools]判斷可行，**尚未端到端實測**；先確認抓到模型清單、能串流一輪繁中，若需要再驗圖片與工具回填。不要另外下載模型、搬設定或改 OMP／Muse。只用 loopback，不開 LAN／遠端存取；若重視隱私，在 [Settings → Privacy][privacy] 關閉分析，避免雲端供應商與不必要的遠端 MCP。
- 想評估 Atomic Engine：另外排時間分開跑，先選官方 `AD-IQ2_XS` 驗 Metal 能否載入，再用 `AD-IQ3_S` 對照上游。用相同提示、上下文與取樣，比冷／暖首 token 延遲（TTFT）、decode、swap、繁中與工具回填；若兩個並行請求是必要條件，現版 Atomic Engine 不適合接手。換權重後的分數不能單獨歸因於引擎。

**授權與查證範圍：** [Atomic Chat][app-license] 為 Apache-2.0；[Atomic Engine][engine-license]、[MLX-VLM fork][mlx-license]及[上游 llama.cpp][llama-license]為 MIT；[core 的套件中繼資料][core-package]也標 MIT。模型獨立授權，本文所述 [JJchih][jj-card] 與 [AtomicChat Uncensored][atomic-card] 模型卡皆標 Apache-2.0。本次只核對一手發行、原始碼、清單、模型中繼資料及既有本機日誌，**未安裝、未下載權重、未跑新基準，也未變更現有服務**。

[release]: https://github.com/AtomicBot-ai/Atomic-Chat/releases/tag/v2.6.6
[tag-readme]: https://github.com/AtomicBot-ai/Atomic-Chat/blob/v2.6.6/README.md
[compare]: https://github.com/AtomicBot-ai/Atomic-Chat/compare/v2.6.6...93e73ced5e9d2e4c8c33a9ee14688da546019972
[app-package]: https://github.com/AtomicBot-ai/Atomic-Chat/blob/v2.6.6/package.json
[mlx-manifest]: https://github.com/AtomicBot-ai/atomic-chat-conf/blob/main/backends/mlx-manifest.json
[mlx-code]: https://github.com/AtomicBot-ai/mlx-vlm/tree/1f48deb/mlx_vlm/models
[mlx-loader]: https://github.com/AtomicBot-ai/mlx-vlm/blob/1f48deb/mlx_vlm/utils.py#L203-L290
[jj-config]: https://huggingface.co/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e/blob/84c42e3479ac9d812b433197b3a005f2da5df540/config.json
[jj-card]: https://huggingface.co/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e
[llama-default]: https://github.com/AtomicBot-ai/Atomic-Chat/blob/v2.6.6/docs/decisions/2026-06-09-default-the-macos-local-llama-cpp-engine-to-llamacpp-upstream.md
[llama-builds]: https://github.com/AtomicBot-ai/atomic-chat-conf/blob/main/backends/llamacpp-upstream-releases.json
[engine-release]: https://github.com/AtomicBot-ai/atomic-engine/releases/tag/atomic-v0.1.66-r3
[engine-manifest]: https://github.com/AtomicBot-ai/atomic-chat-conf/blob/main/backends/atomic-engine-manifest.json
[engine-adr]: https://github.com/AtomicBot-ai/Atomic-Chat/blob/v2.6.6/docs/decisions/2026-12-04-add-atomic-engine.md
[engine-notes]: https://github.com/AtomicBot-ai/atomic-engine/blob/atomic-v0.1.66-r3/docs/QWEN4_POLY.md
[atomic-card]: https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF
[catalog]: https://github.com/AtomicBot-ai/atomic-chat-conf/blob/main/models/catalog.json
[atomic-rev]: https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF/tree/ba0c5c9d155d34392e68273e50d182deee651f1d
[m4]: qwen4-splash177-dflash2-6bit-m4pro.md#二測試環境與公平對照設計
[metal-results]: https://github.com/AtomicBot-ai/atomic-engine/blob/main/docs/QWEN4_POLY.md#metal-prompt-and-decode-changes-after-0ff479204
[endpoint]: https://github.com/AtomicBot-ai/Atomic-Chat/blob/v2.6.6/docs/decisions/2026-10-20-show-hosted-providers-on-cloud-and-own-servers-on-custom-endpoint.md
[loopback]: https://github.com/AtomicBot-ai/Atomic-Chat/blob/v2.6.6/docs/decisions/2026-10-21-refuse-the-local-api-server-as-a-custom-endpoint.md
[tools]: https://github.com/AtomicBot-ai/Atomic-Chat/blob/v2.6.6/docs/decisions/2026-11-26-default-tool-calls-for-custom-endpoints.md
[privacy]: https://github.com/AtomicBot-ai/Atomic-Chat/blob/v2.6.6/web-app/src/routes/settings/privacy.tsx
[app-license]: https://github.com/AtomicBot-ai/Atomic-Chat/blob/v2.6.6/LICENSE
[engine-license]: https://github.com/AtomicBot-ai/atomic-engine/blob/atomic-v0.1.66-r3/LICENSE
[mlx-license]: https://github.com/AtomicBot-ai/mlx-vlm/blob/1f48deb/LICENSE
[llama-license]: https://github.com/ggml-org/llama.cpp/blob/b13043/LICENSE
[core-package]: https://github.com/AtomicBot-ai/atomic-chat-core/blob/v0.24.16/package.json
