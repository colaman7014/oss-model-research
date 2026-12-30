---
title: "Telegram TinyASR 能否取代本機 Whisper？"
date: 2026-12-30
type: evergreen-note
status: active
tags: [asr, whisper, tinyasr, zh-tw, apple-silicon]
review-by: 2027-03
related: [iphone-17-pro-local-models.md, qwen3-asr-0.6b.md]
---

# Telegram TinyASR 能否取代本機 Whisper？

**不取代。** 台灣課程錄音 66 分鐘，TinyASR 錯誤率 14.8%，`whisper-large-v3-turbo` 關掉前文條件後是 7.1%。當時的 Whisper 指令在同一批錄音會卡進重複迴圈，錯誤率 35.4%；指令已在 2026-12-30 修正。

TinyASR 適合手機、瀏覽器、即時字幕，或記憶體很緊的背景轉錄。它只做語音辨識，與 Qwen4、Muse Glimmer 無關。

Telegram 發布，Apache-2.0，2026-12-17 建立模型頁。查核版本為 [`c2e03f2`](https://github.com/dkaraush/tinyasr/tree/c2e03f26442ab2e4b9e14c3919a85eede2f86d84)。來源貼文：[@Aly12138](https://x.com/Aly12138/status/2137555418625016234)。

## 本機實測

M4 Pro 48 GB。TinyASR 用中文包、`zh-Hant`、整檔模式、4 執行緒；Whisper 用 `mlx_whisper` 與「以下是台灣華語，請以繁體中文轉錄。」提示詞。原始數字在 [tinyasr-benchmark.json](../sources/tinyasr-benchmark.json)。

| 錯誤率（越低越好） | TinyASR | Whisper 原指令 | Whisper 關前文條件 |
|---|---:|---:|---:|
| 台灣口音短句，300 句 | 10.7% | 9.9% | 未測 |
| 課程 A，33 分鐘 | 13.7% | 10.4% | **6.9%** |
| 課程 B，33 分鐘 | 15.8% | 60.2% | **7.2%** |
| 課程合計 | 14.8% | 35.4% | **7.1%** |

| 課程錄音的其他指標 | TinyASR | Whisper 原指令 | Whisper 關前文條件 |
|---|---:|---:|---:|
| 英文詞答對（共 1,151） | 714 | 677 | **879** |
| 66 分鐘音檔耗時 | **97 秒** | 124 秒 | 109 秒 |

- 短句來自 [Common Voice 25 zh-TW](https://huggingface.co/datasets/OpenFormosa/common_voice_25_zh-TW) 測試集，固定種子抽樣。課程來自 [NTUML2021](https://huggingface.co/datasets/andybi7676/ntuml2021_long)，台灣華語夾英文術語，有人工逐字稿，把連續片段接回長錄音。
- 錯誤率以中文字與英文詞為單位；計分前去標點、統一繁簡與數字寫法。參考稿會省略部分口語贅字，絕對值偏高，適合比較高低。
- 記憶體峰值：TinyASR 短句 111 MiB、課程 455 MiB（含測試程式一次讀入音檔的約 121 MiB）；Whisper 原指令跑課程 6.7 GiB。
- 60 秒靜音與 60 秒噪音：TinyASR 都輸出空白，Whisper 都產生幻覺文字，關前文條件也一樣。
- 8 句合成語音的產品名與版本號，兩者都不可靠：`Codex` 被 TinyASR 聽成 `call deck`，`2.1.4` 被 Whisper 聽成 `2、1、400`。TinyASR 給詞彙提示後，英文詞從 18／32 升到 23／32。樣本小，只供參考。

## 原 Whisper 指令的問題

1. **長錄音會卡住**：課程 B 從 420 秒到 1,410 秒只輸出重複的「框」字，後段又轉成簡體。預設的 `condition_on_previous_text` 會把壞掉的前文帶進下一段；加上 `--condition-on-previous-text False` 後，兩段課程都沒有再崩壞。
2. **關掉後要另外轉繁體**：提示詞只影響第一個 30 秒視窗，輸出會夾簡體字，需再用 OpenCC 轉換。
3. **一次給多個檔案會互相覆寫**：`mlx_whisper` 的 `cli.py` 在迴圈中沿用第一個檔名，最後只剩一份輸出。逐檔執行，或每檔指定 `--output-name`。

## 貼文說法查核

| 說法 | 查核 |
|---|---|
| 34 MB 支援 75 種語言 | 34 MB 是單一語言包；共 38 包，中文包 35.5 MiB，要另外選語言 |
| 執行時約 46 MB | 官方模型卡寫約 100 MiB、GitHub 寫約 120 MiB；本機短句 111 MiB |
| M5 Pro 120 倍即時速度 | 官方數字；本機 M4 Pro 長錄音約 41 倍 |
| 平均錯誤率 12.3%，勝 Google 16.5%、Apple 29.5% | 各家測的語言數不同（209、80、70 項），平均不能直接比；中文與英文 FLEURS 都是 Apple Speech 較準 |

## 官方同題數字

[完整 benchmark](https://dkaraush.github.io/tinyasr/benchmark.html) 每組約 400 句，由作者自測：

| 測試集 | TinyASR | Whisper turbo | Qwen3-ASR 0.6B |
|---|---:|---:|---:|
| 中文 FLEURS | 10.0 | 8.8 | **7.0** |
| 中文 Common Voice 17 | 13.1 | 13.5 | **7.0** |
| 中文 AISHELL-1 | 5.6 | 6.7 | **2.9** |
| 中文會議 WSMeet | 13.8 | 21.5 | **7.5** |
| 英文 FLEURS | 7.8 | 4.7 | **4.3** |
| 英文 LibriSpeech other | 8.3 | **3.6** | 4.3 |
| 英文會議 AMI | 27.7 | 23.3 | **18.9** |

中國口音朗讀與會議，TinyASR 多半不輸 turbo；本機的台灣課程結果相反。英文未在本機重測。

更準的替代品見 [Qwen3-ASR 0.6B 實測](qwen3-asr-0.6b.md)。
