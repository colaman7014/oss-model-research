---
title: "iPhone 17 Pro 本機模型：能不能取代 Apple Intelligence、適合做什麼？"
date: 2026-12-24
type: evergreen-note
status: active
tags: [iphone, on-device, apple-intelligence, gemma, shortcuts]
review-by: 2027-03
related: [apple-fm-cli-ab.md]
---

# iPhone 17 Pro 本機模型：能不能取代 Apple Intelligence、適合做什麼？

**能取代「自己主動叫用」的文字工作，不能換掉系統內建的功能。** 先裝 PocketPal，下載 Gemma 4 E2B，用「捷徑」呼叫，全程不需要 Xcode。只看繁中品質，沒有理由換：同一組 12 題，Apple 內建模型對 9 題，E2B 對 7 題。換的理由是能自選模型、固定自己的指令，並確定內容只在手機上處理。

## 先釐清：能換掉哪些？

17 Pro 內建的是 [AFM 3 Core Advanced](https://developer.apple.com/documentation/foundationmodels/detecting-available-apple-foundation-models)：200 億參數、8K context，[每次只啟用 10–40 億](https://machinelearning.apple.com/research/introducing-third-generation-of-apple-foundation-models)。對手不是舊的 3B 模型。

| Apple Intelligence 功能 | 能否用開源模型替代 | 做法 |
|---|---|---|
| 改寫、摘要、翻譯、擬回覆 | 可以，但要自己觸發 | 選取文字 → 分享或捷徑 → 本機模型 → 複製結果 |
| 捷徑的「使用模型」 | 可以 | 改用第三方 App 的捷徑動作；[內建選單只有 Apple 模型和 ChatGPT](https://support.apple.com/guide/shortcuts/use-apple-intelligence-in-shortcuts-tpg3vrvwmclv/27/ios/27) |
| 看圖問答、文件問答 | 可以 | 在 App 裡操作 |
| 通知摘要、郵件優先順序、來電資訊 | 不行 | 沒有查到更換系統模型的設定 |
| Siri AI 的跨 App 操作與個人資料 | 不行 | 第三方只能做到「用 Siri 啟動自己的捷徑」 |

- iOS 27 起 Apple Intelligence [預設開啟，而且無法整個關閉](https://developer.apple.com/documentation/foundationmodels/detecting-available-apple-foundation-models)，最多佔 [14 GB 儲存空間](https://support.apple.com/en-us/121115)。裝第三方模型是多一份，省不下這些空間。
- iOS 27 的 [`LanguageModel` 協定](https://developer.apple.com/documentation/FoundationModels/LanguageModel)讓開發者在自己的 App 內換模型，不會改變系統功能。

## 選哪個模型？

速度與記憶體是 [Artificial Analysis 在 iPhone 17 Pro 上的實測](https://artificialanalysis.ai/hardware-inference-stack/mobile-phones)：llama.cpp、Q4_K_M、1,024 tokens 輸入，2026-12-24 從頁面資料取出。綜合分是五項英文為主的測驗平均（16K 上限、開啟推理），由頁面分項換算。繁中 12 題是本機實測。

| 模型 | 下載（GB） | 記憶體峰值（GB） | 生成（tok/s） | 綜合分 | 繁中 12 題：關推理 | 繁中 12 題：開推理 |
|---|---:|---:|---:|---:|---:|---:|
| Apple AFM 3 Core Advanced | 內建 | — | — | — | 9 | — |
| **Gemma 4 E2B** | 3.1 | 3.6 | 36.7 | 52 | 7 | 未測 |
| Gemma 4 E4B | 5.0 | 5.7 | 20.5 | 60 | 8 | 9 |
| Qwen3.5-4B | 2.7 | 3.6 | 21.1 | 59 | 7 | 中止 |
| LFM3-1.7B | 1.1 | 1.5 | 53.3 | 69 | 3 | 7 |
| MiniCPM5-2B | 1.6 | 1.8 | 40.1 | 63 | 4 | 5 |

- **首選 Gemma 4 E2B。** 關閉推理就夠用，速度快，記憶體有餘裕；錯字修正和中英互譯都對。[授權](https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF)為 Apache 2.0。
- **重品質選 Gemma 4 E4B。** 只多對一題，但記憶體多 2.1 GB、速度慢 44%。
- **LFM3-1.7B 適合英文與工具呼叫。** 綜合分最高，但繁中要開推理才堪用：中位數 1,538 tokens，以 53 tok/s 換算約等 29 秒。它把「下禮拜二」譯成 Thursday，兩種模式都錯。年營收達 1,000 萬美元的公司[商用須另外取得授權](https://docs.liquid.ai/lfm/help/model-license)。
- **不建議 MiniCPM5-2B 做繁中。** 會冒出「軟件」，開推理後甚至整句變簡體。
- **Qwen3.5-4B 不要開推理。** 本機有一題寫滿 6,000 tokens 還沒結束，因此中止；Artificial Analysis 也有 31% 的回答撞到 16K 上限。

**Gemma 4 E2B 還有更省記憶體的跑法。** 另一組 [17 Pro 測試](https://github.com/john-rocky/apple-silicon-llm-bench/blob/main/docs/results-iphone.md)用 Google 的 LiteRT-LM，達 61.1 tok/s、497 MB；同場 llama.cpp 為 38.8 tok/s。要體驗這條路徑，裝 Google AI Edge Gallery。

## 手機上適合做什麼？

這類小模型擅長「把眼前的文字變個樣子」，不擅長「知道」或「算」。判斷標準：答案都在輸入裡、輸出短、錯了一眼看得出來。

| 用途 | 適合度 | 依據 |
|---|---|---|
| 訊息、信件摘要與待辦整理 | 適合 | E2B、E4B 三題全對 |
| 中英互譯短文、旅途離線翻譯 | 適合 | E2B、E4B、Qwen 兩題全對 |
| 擬短回覆、換語氣 | 適合，送出前要看 | 多數模型改寫時會漏掉「否則找別家」這類條件 |
| 錯字修正 | 視模型而定 | 只有 Apple 和 E2B 改對；E4B 漏改「我門」 |
| 敏感內容：合約、病歷、日記、公司信件 | 適合，也是最大優勢 | 內容不離開手機；要關掉網頁搜尋與遠端模型 |
| 飛機、山區、地下室等無網路環境 | 適合 | 模型下載後即可離線 |
| 看圖問答、讀招牌、解釋截圖 | 可試 | E2B、E4B 支援影像；這次沒有測 |
| 自己文件的問答 | 可試，要核對原文 | LM Playground 有文件檢索；「信中沒提到」這題多數模型答對 |
| 從訊息抽出行事曆事件 | 要人工確認 | 開源模型沒有一個全對；常漏店名，也會算錯「下週三」 |
| 判斷通知是否緊急 | 不要全自動 | E2B 漏掉信用卡盜刷警示 |
| 比價、計算 | 不適合 | 關推理時全部算錯，Apple 也錯；改用計算機 |
| 查事實、新聞、醫療或法律結論 | 不適合 | 小模型知識少又會編造；需搭配搜尋 |
| 長文件、寫程式、多步驟代理 | 不適合 | 受記憶體、發熱與電量限制；交給 Mac 或雲端 |

最值得先做的三個捷徑：**繁中潤稿**、**翻成台灣用語**、**訊息變待辦清單**。

## 不用 Xcode，怎麼試？

### 直接安裝（建議）

以下都已確認台灣 App Store 可免費下載。

| GitHub 專案 | 適合 | 注意 |
|---|---|---|
| [PocketPal AI](https://github.com/a-ghorbani/pocketpal-ai)（MIT，1.07 萬星） | 捷徑、Siri、任意 Hugging Face GGUF、內建測速 | **首選**；語音對話與本機 API 要另外付費 |
| [Google AI Edge Gallery](https://github.com/google-ai-edge/gallery)（Apache 2.0，2.59 萬星） | Gemma 的最快路徑；看圖、語音、工具示範 | 偏展示用途 |
| [LM Playground](https://github.com/andriydruk/LMPlayground)（MIT） | PDF、Word 文件問答，附看圖 | 原始碼搜尋不到捷徑動作 |
| [Pocket AI Lab](https://github.com/ananasDDA/pocket-ai-lab)（MIT） | 下載前先判斷模型裝不裝得下，可與 Apple 模型對照 | 專案小（16 星），需 iOS 26.1 |

閉源但整合完整的替代品是 [Locally AI](https://locallyai.app/)：支援 Siri、捷徑、控制中心與動作按鈕。

### TestFlight 實驗

[LocalFrontier](https://github.com/ThinkOffApp/tensorfold-iphone) 有[公開測試版](https://testflight.apple.com/join/MCC1FrCA)，能在手機上跑 Qwen4-35B-A3B，做法是從儲存空間串流專家權重。代價是下載約 47 GB、另需約 9 GB 輔助檔，問答合計只有 4,096 tokens。作者測過 iPhone Duo、16 Pro Max 和 18 Pro，**沒有 17 Pro 數據**。

### 側載 IPA（最後才考慮）

- [PocketOllama](https://github.com/harisawan-bit/PocketOllama) 在 GitHub Actions 建好未簽章 IPA，可把手機變成 Ollama 相容伺服器。免費 Apple ID 每 7 天要重簽；專案 0 星，還把 17 Pro 的記憶體誤列為 8 GB。
- 要側載就用 [AltStore](https://github.com/altstoreio/AltStore) 2.2 以上。[SideStore 目前會丟掉大記憶體權限](https://github.com/SideStore/SideStore/issues/1616)，8 GB 手機上可用記憶體因此從約 6 GB 降到 3.3 GB。
- [xtool](https://github.com/xtool-org/xtool) 號稱取代 Xcode，但[在 macOS 上仍要先安裝 Xcode](https://github.com/xtool-org/xtool/blob/main/Documentation/xtool.docc/Installation-macOS.md)，不符合這次條件。

## 十分鐘設定

1. 從 App Store 安裝 [PocketPal AI](https://apps.apple.com/tw/app/pocketpal-ai/id6502579498)。
2. 「Models」→「+」→ Hugging Face，搜尋 `unsloth/gemma-4-E2B-it-GGUF`，下載 `Q4_K_M`。
3. 建立一個 Pal，預設模型選 E2B，系統指令填：「你是手機上的繁體中文助理。一律使用台灣繁體中文與台灣用語，只輸出結果，不要解釋。」溫度設 0–0.3。
4. 在「捷徑」新增：接收分享表單的文字 →「Ask Pal」，訊息填任務說明加上輸入文字 → 拷貝到剪貼簿 → 顯示結果。
5. 把捷徑指定給動作按鈕或「背面輕點」。
6. 開飛航模式再跑一次，確認真的離線。

**捷徑會比在 App 裡慢。** [PocketPal 的捷徑程式碼](https://github.com/a-ghorbani/pocketpal-ai/blob/main/ios/PocketPal/AppIntents/LlamaInferenceEngine.swift)固定只用 CPU、關閉推理、context 最多 4,096、預設輸出 1,024 tokens。上表的速度是 GPU 數據，不適用於捷徑；這也是首選看「關推理」成績的原因。

## 本機實測範圍

2026-12-24 在 M4 Pro 48 GB 上執行，涵蓋摘要、待辦、改寫、錯字、翻譯、事件抽取、分類、回覆、計算與拒答。Apple 用 `fm` CLI，回報型號同為 AFM 3 Core Advanced；其餘用 llama.cpp 的 Q4_K_M。[腳本](../scripts/iphone-zhtw-tasks.py)、[逐題輸出](../sources/iphone-zhtw-tasks.json)。

- **沒有在 iPhone 上實跑。** 品質來自 Mac，速度來自第三方的 17 Pro 測試；捷徑的 CPU 速度、發熱與耗電都未驗證。
- 每題只跑一次、溫度 0，差一兩題不算顯著。評分用規則比對，不評語氣，格式不合也算錯。
- Mac 與 iPhone 的 Apple 模型同名，但不保證版本與輸出完全相同。
