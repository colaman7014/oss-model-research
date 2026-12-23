# RustingStrata v1.4.5：不作為這台 M4 Pro 的推論引擎

**保留 llama.cpp Metal 路線：Huihui Q4_K 用已準備的 b12774 跑同一組，再恢復 Prime。** [RustingStudio/RustingStrata v1.4.5](https://github.com/RustingStudio/RustingStrata/releases/tag/v1.4.5)（`a6329c4c3784f5f4c924e89357492e3bcbd63ced`）和先前實測的 [Niko1221/Strata v0.2.19](strata-v0.2.19.md) 是不同專案、不同權重與執行檔。不能把舊 Strata 的 Apple Metal 37.9–40.5 tok/s 算到 RustingStrata 名下。

| 問題 | 核對結果 |
|---|---|
| macOS 安裝／GPU | v1.4.5 release 只有 Linux 與 Windows x86-64 執行檔；GPU 路徑是 CUDA、Vulkan、實驗性 HIP，Metal 在[路線圖](https://github.com/RustingStudio/RustingStrata/blob/v1.4.5/ROADMAP.md)。[GPU 要求](https://github.com/RustingStudio/RustingStrata/blob/v1.4.5/docs/SUPPORTED_GPUS.md)沒有 M4；不能把 MoltenVK 能裝當成滿足 Vulkan compute feature 或有支援。CPU 是 Qwen 的參考路徑，未在 Mac 建置／驗證。 |
| Huihui Q4_K | 已知 header `qwen35moe`、內含 NextN head，[模型矩陣](https://github.com/RustingStudio/RustingStrata/blob/v1.4.5/docs/MODELS.md)及[用法](https://github.com/RustingStudio/RustingStrata/blob/v1.4.5/docs/USAGE.md)列 Qwen3.6、Q4_K 和內嵌 MTP `--mtp N`，屬格式相符，不是這份 abliterated GGUF 已通過相容性測試。這台缺 GPU 後端，沒有必要加跑。 |
| Prime Q4_K_M | 支援 `inkling2_loop` 的專用 forward 走 CUDA/Vulkan；文件有 Inkling IQ4_NL，未找到 Prime 此檔的對照。Inkling 專用路徑自行開 GPU，不可拿通用 CPU fallback 當備援。Inkling DSpark 跟 Qwen MTP 不是同一種 draft。 |
| 效能 | [作者對照](https://github.com/RustingStudio/RustingStrata/blob/v1.4.5/README.md)所列 80.5 vs 64.4 tok/s 是 RTX 3060／Ryzen、Qwen3.6 UD-Q5_K_M，不是 Huihui 或 Mac；專案強項在顯存放不下所有 experts 的離散 GPU 調度，不能外推到 Apple 統一記憶體。 |
| 授權 | [RustingStrata License 1.0](https://github.com/RustingStudio/RustingStrata/blob/v1.4.5/LICENSE.md)可看原碼、修改、分發及做商業應用，但限制轉售引擎或販售實質引擎存取，且有署名／同授權條款。應稱 source-available，不與 MIT／Apache-2.0 等同。 |

## 若日後在支援的主機試

啟動預設 `127.0.0.1:8080` 並開瀏覽器，會碰現有服務；指定另一個 loopback port，`STRATA_NO_UPDATE_CHECK=1` 可關預設更新查詢。支援 OpenAI chat/streaming；Anthropic API 及併發依模型路徑而異。不要用無 key 的預設服務對外，也不要載入一份既有 MCP 設定：它可以啟動本機子程序，有遠端服務時另處理 TLS／金鑰。參見[使用說明](https://github.com/RustingStudio/RustingStrata/blob/v1.4.5/docs/USAGE.md)與[部署說明](https://github.com/RustingStudio/RustingStrata/blob/v1.4.5/docs/HOSTING.md)。等 Metal 或可重現的 macOS GPU 後端再重比固定 GGUF、4K／32K、MTP 開關與實際交卷；本次未安裝或執行 RustingStrata。舊 Strata 若重測，視為獨立 SQ-10 模型引擎組合，不是 Prime GGUF 等條件對照。

## 本機執行紀錄

Huihui 和 Prime 的本機測試列在[本機模型測試清單](local-model-runs.md)；未使用 RustingStrata 執行。
