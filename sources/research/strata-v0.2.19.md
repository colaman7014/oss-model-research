# 用 Strata v0.2.19 在 Apple Silicon 執行 Inkling 2 Mini

**結論：若想在 Mac 試這一版，Inkling 2 Mini 的原生 `.strata` 權重是最直接的選擇，不必先下載數十 GB 的 Qwen。** Strata 是本機推論軟體，不是模型；它把桌面／終端介面、模型安裝、API 服務和依模型架構編寫的引擎整合起來。下文區分上游測量與本機結果。專案標籤 [v0.2.19 指向 `c6f6427`](https://github.com/Niko1221/Strata/tree/c6f6427d9de9016fd92d13e29740f65625261df7)；該版 Mac Inkling 套件的建置清單記錄的是另一個提交 [`26350e4`](https://github.com/Niko1221/Strata/commit/26350e4387b8019b0f6825ba78b87eb6360159e7)。

## 本機執行紀錄

見[本機模型測試清單](local-model-runs.md)。

## 這一版改了什麼

- 桌面與 Terminal 為 **0.2.19**；Control、主要引擎與新 `strata-inkling` 為 **0.1.65**。這次新增 15 個 Inkling 平台套件，含 `macos-arm64-metal`。選模型時 Control 依平台從簽章更新來源取得專用引擎，不取代既有 `strata-engine`。模型權重另行下載，安裝 App 不等於已安裝模型。[發行說明][release] · [元件選擇邏輯][shape] · [權重清單][family]
- 另一組改動是 **Qwen3.8-Flash-Next 在 NVIDIA Blackwell／Ada／Ampere、AMD RDNA3 的核心最佳化**，以及 **Intel Arc B70 上 Hy4-Flash 的 SYCL 派送修正**。不是所有 Mac 模型都同步提速；舊 Hy4、DeepSeek 部分套件仍取自前版。[發行說明][release]

## 架構：不要混淆兩條推論路徑

| | Qwen3.8-Flash-Next | Inkling 2 Mini |
|---|---|---|
| 計算與記憶體 | 獨顯 PC 把注意力與常用專家留在 GPU，CPU 同時計算 RAM 裡未命中的專家；28.8 GB n-gram 表留在 SSD，每個 token 只讀少量列。Mac 則用 Metal 與統一記憶體；放不下時可從 SSD 串流專家。[Qwen 設計][how] · [Mac 說明][mac] | Thinking Machines 的 26.4B 稀疏 MoE，每層每 token 選 128 個專家中的 8 個。24 個實體層中，中央 12 層共跑三遍，合計 48 次層運算；3.4B 是啟用的不同參數，5.4B 是計入重複運算的有效量。[原模型卡][original] |
| 生成加速 | 視權重包、平台與可用記憶體選 MTP 或 DFlash2；不能把高階 Mac 的常駐成績套到 SSD 串流機器。[Mac 說明][mac] | 三個 SQ 包都內嵌 DSpark：先在 GPU 草擬多條候選，目標模型驗證後保留相符 token；不是用更小模型直接代答。Metal 將 `.strata` 映射為 GPU 可存取的緩衝區，並非照搬獨顯上的 CPU/GPU 專家分工。[驗證路徑][backend] · [Metal 載入器][loader] |

面向應用程式的是 OpenAI／Anthropic 相容 API；發行引擎的 [`strata-inkling --serve --native PATH`](https://github.com/Niko1221/Strata/blob/26350e4387b8019b0f6825ba78b87eb6360159e7/engine/src/inkling2/ink_main.cpp#L426-L443) 本身使用 **stdin/stdout 行協定，不是 HTTP 伺服器**。外層服務負責串流與工具呼叫格式轉換；Inkling 的 Strata 適配器強制 `reasoning_effort=none`，不等於原模型在任何後端都沒有推理能力。[原生協定][protocol] · [適配器][dialect] · [API 入口][mac]

## Apple Silicon：選包與實際限制

| Inkling 包 | 權重檔（十進位 GB） | 上游建議的 Mac 統一記憶體級距 | 與原權重的下一 token 首選一致率：測試集／WikiText-2 |
|---|---:|---:|---:|
| SQ-10 | 10.47 | 16 GiB | 92.35%／89.79% |
| SQ-15 | 14.35 | 24 GiB | 96.68%／95.97% |
| SQ-20 | 19.35 | 32 GiB 以上 | 100%／100% |

- **容量不是檔案大小。** Vision 加 0.64 GB；另外還要留給 macOS、KV 快取與工作區。Strata 估算預設單請求、32,768 tokens，為系統預留 5 GB。單 slot 的主模型全域 FP16 KV 每 token 32 KiB，所以 1,048,576 tokens 光這部分就要 **32 GiB**，未含權重、滑動窗口或草稿模型。模型支援 1M 不代表 32 GiB Mac 能開滿；「4 GiB 起」指有額外系統 RAM 的**獨顯**設定，不是 4 GiB Mac。[容量計算][fit] · [Metal 快取配置][runner] · [權重卡][card]
- **格式支援依後端。** 發行說明列 safetensors、GGUF、雙 GPU，但此標籤的 Metal 後端會用原路徑重新開檔，檢查 `.strata` 檔頭與六個 section；命令列能辨認格式或 `--info` 能讀，不代表 Metal 能用該檔生成。雙 GPU 專家平行與 NUMA doorbell 是 CUDA 路徑。Mac 建議直接用原生 SQ 包；不是任選 GGUF 即可。[Metal 初始化][backend] · [檔頭檢查][loader] · [建置條件][build]
- **Qwen 另有門檻。** 上游列 M1 以上、macOS 15 以上，不含 Intel Mac；Qwen3.6-35B-A3B 不支援該版 Mac 引擎。Flash-Next Q2_0 的主檔已是 37.6 GB，另有 n-gram 表；原始 Q2/IQ3 下載約 66–84 GB，串流時可能再製作約 34–40 GB 的專家副本。若主要目的是低成本驗證 Metal，不宜把它當第一個模型。[平台矩陣][caps] · [Mac 磁碟／串流規則][mac]

## 怎麼解讀效能與品質數字

**上游 Inkling 測量（tokens/s）：** M5 Max 128 GB 的 SQ-20 是 **3,063 輸入／108.9 單請求輸出**，SQ-15 是 3,023／100.0，SQ-10 是 2,997／114.5；M4 Mac mini 32 GB 跑 SQ-10 是 **312.3 輸入／27.6 單請求程式碼輸出**。同一模型的 4,089.7 是 RTX 5090、SQ-20、**64 個請求加總**；250.3 則是同卡 SQ-10、單請求程式碼。這些不是同一項指標，也不是一般 Mac 保證值。模型卡未完整給定各列的引擎版本、上下文與提示，不能當嚴格的跨平台 A/B。[逐機型測量][card]

**量化忠實度不等於任務成功率。** SQ-20 的「無損」相對於原本就採混合 NVFP4/MXFP8 的發行權重；上表是指定語料上首選 token 的一致率，不是程式正確率、更非所有硬體都逐位元產生同一答案。原作者也列 Apple Silicon 32 GB、Ollama 等執行選項；Strata 的差異在較小的量化包、專用 Metal 核心、內建草稿解碼與服務整合，不是唯一能在 Mac 執行 Inkling 的方法。[上游原模型][original] · [量化與評測方法][card]

[release]: https://github.com/Niko1221/Strata/releases/tag/v0.2.19
[shape]: https://github.com/Niko1221/Strata/blob/v0.2.19/terminal/strata_control/shape_engine.py
[family]: https://github.com/Niko1221/Strata/blob/v0.2.19/terminal/strata_control/inkling_family.py
[how]: https://github.com/Niko1221/Strata/blob/v0.2.19/docs/HOW_IT_WORKS.md
[mac]: https://github.com/Niko1221/Strata/blob/v0.2.19/docs/MAC.md
[caps]: https://github.com/Niko1221/Strata/blob/v0.2.19/docs/CAPABILITIES.md
[fit]: https://github.com/Niko1221/Strata/blob/v0.2.19/terminal/strata_control/inkling_fit.py
[backend]: https://github.com/Niko1221/Strata/blob/v0.2.19/engine/src/inkling2/metal/ink_metal_backend.mm
[loader]: https://github.com/Niko1221/Strata/blob/v0.2.19/engine/src/inkling2/metal/ink_metal_common.h
[build]: https://github.com/Niko1221/Strata/blob/v0.2.19/engine/src/inkling2/CMakeLists.txt
[runner]: https://github.com/Niko1221/Strata/blob/v0.2.19/engine/src/inkling2/metal/ink_metal_runner.h
[protocol]: https://github.com/Niko1221/Strata/blob/v0.2.19/engine/src/inkling2/ink_serve.h
[dialect]: https://github.com/Niko1221/Strata/blob/v0.2.19/terminal/serve/inkling_dialect.py
[original]: https://huggingface.co/thinkingmachines/Inkling-2-Mini/blob/b85c3cfa615fc413cc9af3379f491b963f3b586a/README.md
[card]: https://huggingface.co/strata-engine/Inkling-2-Mini-Strata/blob/04996a1e2c45009b6a04f2af126cb6bdb2ba3587/README.md
