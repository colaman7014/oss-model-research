# 本機模型測試清單

只列在這台 M4 Pro 執行過的項目；不保留跑分、模型回覆或原始工具紀錄。公開來源的研究筆記與測試題庫不屬於跑分輸出。

- Inkling 2 Mini IQ4_NL：llama.cpp 啟動、API、短提示、上下文、聊天模板與思考程度測試。
- Inkling 2 Mini AtomicChat LoRA：文字、圖片、工具 JSON、並行請求。
- Inkling 2 Mini 原始權重：mkserve HTTP 短提示；nanoattention 原生 decode 與 DFlash 2。
- Inkling 2 Mini Unbound：Abiray v3.1 IQ3_S、nokeep v3／v3.1 IQ3_M，短提示及 high／low／minimal 限制題。
- Inkling 2 Mini pi-adapted LoRA：隔離直接請求，以及 Pi 工具回合。
- Inkling 2 Mini Prime Q4_K_M：原版對照、128K 服務、Orca／OMP 工具取讀、限制題、程式與多檔案除錯。
- Inkling 2 Mini SQ-10／SQ-15：Strata v0.2.19 文字與上下文實測；另檢查過 IQ4_NL 相容性。
- LoopedQwen v3.1 MLX 4-bit：循環深度、LoopCD、六題限制題與 T=2 MTP。
- Huihui Qwen3.6 Q4_K：六題，思考開／關及 MTP 開／關對照。
- IsValorum Qwen3.8 Distill MiniPlus V2.1 Abliterated：關思考、關 MTP 跑六題。
- Recursive Flint MLX INT4：`rec` 32K 限制題、官方取樣與較高輸出上限；128K 單函式程式題、多檔案除錯與隔離回歸測試；OMP 預設路由、讀檔、寫檔及 shell 呼叫。
- Recursive Flint 1.1 MLX INT4：隔離 `rec v0.1.3`、128K，同組 OMP 讀檔、寫檔與 shell SHA-256 驗證；與原 Flint 分時跑多檔案除錯和發票題 32K 輸出上限對照，均用隔離回歸測試，測後切回原 Flint。
- Recursive Flint 1.1 三臂實測（`rec v0.1.3` MLX group-32 INT4 及 `llama.cpp b12858` Unsloth `UD-Q4_K_XL` vs 原 `rec v0.1.2` Flint 1.0）：128K 分時對照，含強制思考探針、greedy／官方取樣短提示串流、14 題標準集（8K 與 32K 升級上限）及 1,200 壓力測試、純記憶體多輪除錯工具呼叫與 `tool_choice="none"`、1K–64K 長上下文檢索與記憶體／Swap 量測、繁中與一般知識測驗，測後復原並驗證原 Flint 1.0。
- Swift Inkling 2 Mini Q4_K_M：用 llama.cpp、`max`，分別關閉及開啟 DSpark（ISTA Q8_0 草稿）與 Flint MLX INT4 分時對照；128K 配置，短提示串流、指令、單函式、多檔案除錯與工具回填。
- Swift Inkling 2 Mini Apple MLX 4-bit：離線沙箱用 MLX-LM 0.32.2／Metal、`max` 與 Flint MLX INT4 分時跑同一組短提示；另驗模型工具呼叫及結果回填，未驗 MLX 的 OpenAI 服務。

保留權重：Flint 1.1 MLX INT4（現行 `rec-local/flint` 主用，`rec v0.1.3` 含 `tool_choice="none"` 前綴快取補丁）、Flint 1.0 MLX INT4（保留於 `flint-eval/data/` 供回退）、Prime（備用）、Swift Q4_K_M（`swift-eval/weights/`）及 Swift MLX 4-bit（`swift-eval/mlx-4bit/`）；已移除 Flint 1.1 `llama.cpp` GGUF 權重。
