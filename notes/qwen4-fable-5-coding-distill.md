---
title: "Qwen4 Fable 5 Coding Distill：權重是真的，替代訂閱未證實"
date: 2026-12-14
type: evergreen-note
status: active
tags: [qwen4, distill, gguf, coding]
related: [swift-qwen4-35b-a3b.md]
---

# Qwen4 Fable 5 Coding Distill：權重是真的，替代訂閱未證實

[Mo Elgaraihy 的 X 原貼文](https://x.com/EngMoElgaraihy/status/2132139589435298135)（2026-12-13 15:44 UTC，[原文鏡像](https://api.fxtwitter.com/i/status/2132139589435298135)）開頭稱「你可以不用再付程式開發訂閱費」。它引用的是 [@HuggingModels 的介紹貼文](https://x.com/HuggingModels/status/2131980690451517713)，不是 Anthropic 或 Qwen 的發布。查核時間：2026-12-14。**這是可下載的 Qwen4 社群微調，不是 Claude Fable 5 的權重；目前沒有足夠公開證據顯示它比原版 Qwen4 更適合寫程式，更不能據此建議取消訂閱。**

## 主張查核

| 貼文主張 | 查核結論與依據 |
|---|---|
| C1 · 12 月 8 日發布，採 Apache-2.0 | **發布與標示可核對。** Muzaffer Mahi Can（`banyohavlusu23`）的 [HF 中繼資料](https://huggingface.co/api/models/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF)顯示公開、不設 gate、建立於 12 月 8 日。[固定版本模型卡](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF/blob/d08636e859248c83d79e0e66c6d08d1d73f89e2f/README.md)標示 Apache-2.0；這不等於 Anthropic 開放了 Fable 5 權重，也不證明上游軌跡已獲完整授權。 |
| C2 · 約 35.9B 參數，每 token 只啟用一部分 | **大致正確，但 35.9B 不是整套權重。** HF GGUF 中繼資料的 `total` 為 35,896,231,808；[Qwen 官方模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B#model-overview)列語言模型主幹 35B、約 3B 活躍，另外列出約 20B 的 n-gram 嵌入與 2B MTP。3B 活躍不代表只須下載或存放 3B 參數。 |
| C3 · rank-32、1 epoch，以 2,380 條中的 400 條 Fable 5 軌跡微調 | **與作者自述一致，不能獨立重現。** 模型卡列 400 條篩選軌跡、BF16 LoRA（rank 32）、1 epoch、50 次 optimizer step；[固定版本檔案清單](https://huggingface.co/api/models/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF/tree/d08636e859248c83d79e0e66c6d08d1d73f89e2f?recursive=true)有原始 adapter，但未見 400 條的識別清單、訓練腳本或完整日誌。作者回報的訓練 loss 下降不是未見任務的能力證據。 |
| C4 · 七種量化，另需 Engram | **檔案大小與新增日期大致正確。** [實際 commit 歷史](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF/commits/main)顯示 Q6_K、Q8_0 於 12 月 12 日加入，兩個 IQ2 於 12 月 13 日加入（UTC）；模型卡的合併說明容易讓人誤以為四個都在 13 日。本版主檔省略必要的 `per_layer_token_embd.weight`，要加載相容的 Engram／PLE 表。 |
| C5 · 可接 OpenCode、Cline、Roo，足以取代付費工具 | **有接入方式，沒有替代證據。** 作者提供帶 `--jinja` 的 llama-server 及 OpenAI 相容端點設定。這只說明如何連接，不能證明工具呼叫可靠、能改好大型 repo，或能省下重試及審查成本。發文當時的[模型卡](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF/blob/069732ac222dd22559cd552ab19fc0b62ff19798/README.md)明示只做啟動驗證，未有完整獨立榜單評測；後續模型卡改寫並非新增評測。 |

### 「真實 Fable 5 會話」的意思

[模型卡引用的資料集](https://huggingface.co/datasets/DSFFGFG456/fable-5-coding-and-debugging-traces/blob/dd283de3f8b7ab5ecb2f4a26a22717f162d71557/README.md)是 [Greg Havens 資料集的副本](https://huggingface.co/datasets/DSFFGFG456/fable-5-coding-and-debugging-traces/commit/dd283de3f8b7ab5ecb2f4a26a22717f162d71557)。卡片稱由 Moonshiner 在設計好的任務上執行 `anthropic/claude-fable-5`，再經程式檢查和 Codex 驗收。這是資料方對生成流程的描述，不是 Anthropic 的官方紀錄，也不等於蒐集了 2,380 場自然發生的開發者會話。任務還包括工具呼叫和指令遵循，不全是寫程式或除錯。卡片列 2,380 條軌跡，一條可切成多筆累積步驟；[HF Dataset Viewer](https://datasets-server.huggingface.co/size?dataset=DSFFGFG456%2Ffable-5-coding-and-debugging-traces)可另核對 12,490 rows，不能用來驗證每條軌跡的教師身分或入選的 400 條。未取得可核對每條軌跡來源的上游紀錄。

[Anthropic 的 Fable 5 發布與評測](https://www.anthropic.com/news/claude-fable-5-mythos-5)針對原廠模型。資料集自標 CC BY 4.0，與模型權重的 Apache-2.0 標示不同；[Anthropic 商業條款 D.4](https://www.anthropic.com/legal/commercial-terms#d-trust-and-safety-restrictions)另限制未獲明確批准而存取其商業服務來訓練競爭模型。本案適用的存取渠道、契約與授權未獲證實，不能僅憑條款或授權標籤判定違約或合規。

## 完整下載量與本機相容性

下表按 [固定版主檔](https://huggingface.co/api/models/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF/tree/d08636e859248c83d79e0e66c6d08d1d73f89e2f?recursive=true)及各表的實際位元組加總，十進位 GB，**不是常駐記憶體**。兩種表選一種：[Unsloth IQ4_NL](https://huggingface.co/api/models/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/engram) 11,520,258,240 B；[發布者的 Q8_0](https://huggingface.co/api/models/banyohavlusu23/Qwen4-35B-A3B-PLE-Q8_0-GGUF/revision/6bc7274c734dc24355b5a736b1f9c95510d74975?blobs=true) 21,760,490,304 B。已有相容表可重用，不必每次再下載。LoRA adapter 不需另下載來跑已合併的 GGUF。

| 主檔量化 | 主檔（GB） | ＋ IQ4_NL 表（GB） | ＋ Q8_0 表（GB） |
|---|---:|---:|---:|
| IQ2_XXS | 13.70 | 25.22 | 35.46 |
| IQ2_XS | 14.68 | 26.20 | 36.44 |
| Q3_K_M | 17.41 | 28.93 | 39.17 |
| IQ4_XS | 19.66 | 31.18 | 41.42 |
| Q4_K_M | 22.00 | 33.52 | 43.76 |
| Q6_K | 30.50 | 42.02 | 52.26 |
| Q8_0 | 39.55 | 51.07 | 61.31 |

- **llama.cpp：**選同時含 [Qwen4 支援 #33626](https://github.com/ggml-org/llama.cpp/pull/33626)及[外部 PLE 支援 #31185](https://github.com/ggml-org/llama.cpp/pull/31185)的版本；照作者指示以 `-m` 指主檔、`--ple` 指表檔。HF 介面自動產生的單檔 `-hf` 範例未處理這個必要表檔，不宜直接照抄。
- **M4 Pro 48 GiB：**若要試，先用 Q4_K_M＋IQ4_NL（約 31.22 GiB 檔案）、單請求、8K context；使用 Q8_0 表時同主檔約 40.75 GiB。Apple Silicon 的 CPU 和 GPU 共享[同一組統一記憶體](https://www.apple.com/newsroom/2024/10/apple-introduces-m4-pro-and-m4-max/)；把張量放到 CPU 不會多出一組 RAM。`-ot per_layer_token_embd=CPU` 是張量放置，和是否全表常駐是兩件事。[Unsloth 的 llama.cpp 說明](https://unsloth.ai/docs/models/qwen4#run-qwen4-in-llama-cpp)指出可用 mmap＋lazy loading 按需讀取 PLE；仍須替 KV cache、工作緩衝及系統保留空間。本次未測此模型的記憶體或速度。
- **Splash：**[外部 `--ple` PR #1069](https://github.com/incoai/splash/pull/1069)查核時仍開啟，且提案描述的是替換目標已有的同名張量。原版 Qwen4 或 [已實測的 Swift-Qwen4](swift-qwen4-35b-a3b.md)可載入，不代表此缺表主檔能直接使用同一流程。先用作者提供的 llama.cpp 路徑，不把其他 checkpoint 的成功當作本版相容性證據。

## 值不值得換

[作者在 HF benchmark 討論](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF/discussions/2#6b1fdfeec40d474195526a59)說尚未上傳評測，並提醒即使有改善，也較可能是效率而非超越基底。[第三方評測 Space](https://huggingface.co/spaces/jollyanthem65/qwen4-fable-coding-eval/blob/b2fe2e55d124f5b5873ed1d459cfceab5a22830c/index.html)也明示沒有測得任何分數。這不是模型一定較弱的證據，而是沒有比較結果可據以換掉現有工具。

要驗證蒸餾是否有益，先用相同量化、同一 PLE、同一推論設定及同一 OpenCode 工作流，與未微調 Qwen4 做對照；再和現有可用的 Swift／oQ4e 比較實際使用成本。用未見過的 repo 任務和獨立驗收，比較首輪通過率、工具呼叫失敗、回歸、重試及總耗時。**在有這種證據前，將它視為本機實驗選項，不當成已驗證的 Fable 5 替代品。**
