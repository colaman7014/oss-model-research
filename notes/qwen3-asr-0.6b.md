---
title: "Qwen3-ASR 0.6B 能否取代本機 Whisper？"
date: 2026-12-30
type: evergreen-note
status: active
tags: [asr, whisper, qwen3-asr, zh-tw, apple-silicon]
review-by: 2027-03
related: [tinyasr.md]
---

# Qwen3-ASR 0.6B 能否取代本機 Whisper？

**轉文字稿可以，用台灣華語微調版 `Maxkuo/Qwen3-ASR-0.6B-zh-TW`。** 它在短句、長句、課程、英文演講都比 `whisper-large-v3-turbo` 準，靜音時也不編句子。做字幕仍建議用 Whisper：微調版的字幕沒有標點，常斷在詞的中間。

2026-12-30 決定：先不換，本機繼續用 Whisper。

官方 `Qwen/Qwen3-ASR-0.6B` 不建議直接換：課程錄音略輸 Whisper，而且輸出以簡體為主。

## 模型

| | 官方版 | 台灣華語微調版 |
|---|---|---|
| 發布者 | 阿里巴巴 Qwen 團隊 | 個人開發者 Maxkuo |
| 建立日期 | 2026-01-28 | 2026-12-12 |
| 授權 | Apache-2.0 | CC BY-SA 4.0，散布修改版要用相容授權 |
| 查核版本 | [`5eb1441`](https://huggingface.co/Qwen/Qwen3-ASR-0.6B/tree/5eb144179a02acc5e5ba31e748d22b0cf3e303b0) | [`f2010f0`](https://huggingface.co/Maxkuo/Qwen3-ASR-0.6B-zh-TW/tree/f2010f0040ef59ccf7f1523f390ff44c70e18381) |

兩者都是 1.9 GB，用 [`mlx-qwen3-asr`](https://github.com/moona3k/mlx-qwen3-asr) 0.4.4 在 Mac GPU 執行。

## 本機實測

M4 Pro 48 GB。Whisper 已加 `--condition-on-previous-text False`；Qwen 固定語言，其餘用預設值。原始數字在 [qwen3-asr-0.6b-benchmark.json](../sources/qwen3-asr-0.6b-benchmark.json)。

| 錯誤率（越低越好） | Whisper turbo | Qwen 官方版 | Qwen 微調版 |
|---|---:|---:|---:|
| 台灣口音短句，300 句 | 9.9% | 6.6% | **5.2%** |
| 台灣華語長句，80 段、53 分鐘 | 17.4% | **13.9%** | 14.2% |
| 台灣課程，66 分鐘 | 7.1% | 7.8% | **5.8%** |
| 英文 TED 演講，4 場、33 分鐘 | 3.7% | 3.1% | **2.7%** |

| 其他指標 | Whisper turbo | Qwen 官方版 | Qwen 微調版 |
|---|---:|---:|---:|
| 課程英文詞答對（共 1,151） | 879 | 913 | **999** |
| 課程 66 分鐘耗時 | **110 秒** | 120 秒 | 126 秒 |
| 300 句短句耗時 | 152 秒 | **27 秒** | **27 秒** |
| 60 秒靜音、60 秒噪音 | 編出重複句子 | 「嗯。」「啊。」 | 空白 |

- 短句與長句的優勢不是抽樣誤差：兩個 Qwen 版本與 Whisper 差距的 95% 信賴區間都不含 0。課程與英文只有少數長檔，沒有算區間。
- 記憶體峰值相近：微調版只出文字 4.0 GiB，加時間戳記 7.3 GiB；Whisper 轉一段 33 分鐘課程 4.1 GiB。
- 測試集與計分方式同 [TinyASR 筆記](tinyasr.md)，另加 [FormosaSpeech](https://huggingface.co/datasets/MediaTek-Research/formosaspeech) 長句（部分混有雜訊）與 [TED-LIUM 長篇](https://huggingface.co/datasets/distil-whisper/tedlium-long-form)。

## 數字要打的折扣

- **課程成績偏向微調版**：訓練資料含同一位老師的其他課程。抽查 138 段測試內容，4 段與訓練文字有 20 字以上相同。
- **短句也有同源資料**：300 句中有 11 句的文字出現在訓練清單。
- 微調版沒練過 FormosaSpeech，該組贏 Whisper，但和官方版差不多。[推論] 面對新的講者，合理期待是「比 Whisper 準」，不是課程那組的幅度。
- 沒有測多人會議、電話或遠距離收音。

## 專有名詞提示

`--context` 可以給詞彙表。8 句合成語音含 32 個英文詞，微調版從 23 個升到 30 個；`Claude Code`、`Codex`、`rebase` 都改對。詞彙表直接列出了答案，樣本又小，實際效果會較低。版本號仍會寫成「二一四」。

## 使用上的缺點

- 字幕沒有標點，且按字數斷行，例如「這兩」與「個改變」分在兩條。Whisper 的字幕按語句斷開。課程 B 的字幕另有時間重疊。
- 微調版仍會夾簡體字，約占全部字元 9%，與 Whisper 相近，要用 OpenCC 的 `s2tw` 轉換。
- 微調版很新，查核時只有 296 次下載，沒有找到第三方評測。

## 建議用法

```bash
mlx-qwen3-asr INPUT --model Maxkuo/Qwen3-ASR-0.6B-zh-TW --language Chinese --context '專有名詞 用空格 分開' -f txt -o OUT
```

影片可以直接輸入，多個檔案會各自輸出。英文改 `--language English`。
