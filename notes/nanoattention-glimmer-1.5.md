---
title: "nanoattention v0.3.91 能否取代 Splash 跑 Muse Glimmer 1.5？"
date: 2026-12-24
type: evergreen-note
status: active
tags: [muse, nanoattention, splash, inference, apple-silicon]
review-by: 2027-02
related: [muse-glimmer-1.5.md, muse-glimmer-1.5-gsq-rco.md]
---

# nanoattention v0.3.91 能否取代 Splash 跑 Muse Glimmer 1.5？

**不換，保留 Splash 1.9.1。** 本機 M4 Pro 上，nanoattention 短題生成平均快約一成，但 16K 輸入的預填慢一倍以上，而且只有命令列程式，沒有 API 服務，omp 和 Bot 接不上。

## 它是什麼

[Rach Pradhan 2026-12-24 的貼文](https://x.com/rachpradhan/status/2135967208740442470)宣布 [nanoattention](https://github.com/justrach/nanoattention) 支援 Glimmer 1.5，程式名為 `nano-glimmer`。用作者自己的 Firelang 語言加 Metal 寫成，執行檔 341 KB（著色器另計），MIT 授權。直接讀 Meta 官方 [INT4 safetensors](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4)，搭配 DFlash2 草稿。

## 本機實測

2026-12-24，M4 Pro 16 核 GPU、48 GiB。兩邊收到完全相同的 token，溫度 0，單請求，無快取。nano 用和 Splash 相同的 BF16 草稿，載入時量化。[完整數據](../sources/nanoattention-0.3.91-benchmark.json)。

| 生成 tok/s | Splash 1.9.1 | nano | 差異 |
|---|---:|---:|---:|
| 作者的程式題 | 38.8 | 38.0 | −2% |
| 作者的 JSON 題 | 45.3 | 52.2 | +15% |
| 作者的數學題 | 49.0 | 47.2 | −4% |
| 作者的技術文 | 25.0 | 28.6 | +14% |
| 繁中長文三題（平均） | 25.3 | 28.1 | +11% |
| Python 三題（平均） | 46.9 | 54.7 | +17% |

| 16,354 tokens 流水帳 | Splash 1.9.1 | nano |
|---|---:|---:|
| 預填 tok/s | 341 | 152 |
| 首 token（秒） | 48 | 108 |
| 生成 tok/s | 44.8 | 53.3 |
| 答案 | 正確 | 正確 |

- **慢在預填。** nano 的 Neural Engine 有啟用；關掉更慢（113 tok/s），把分給它的比例從 7168 加大到 12800 也更慢（102）。作者的 M3 Ultra 上兩者只差約 5%，本機差距大得多。
- **長輸入的記憶體不穩。** 短題峰值 16.1 GiB。16K 預設設定連跑兩次的行程峰值 30.5 GiB，另一次單跑只有 16.3 GiB；比例加大到 12800 時為 41.7 GiB。從試跑到全部測完，系統 swap 用量從約 3 GiB 升到約 7 GiB。
- **品質沒看到退步。** Python 三題的隱藏測試兩邊都全過。樣本小，只能排除明顯錯誤。
- **開草稿後輸出不保證逐字相同。** 七題短題對照不開草稿的版本，BF16 草稿有五題中途分岔。作者紀錄也有這種情況，歸因於兩個候選字分數幾乎相同。
- Python 題各跑一次，輸出長度也不完全相同，差距只供參考。

## 貼文的數字怎麼看

作者的[原始紀錄](https://github.com/justrach/nanoattention/blob/v0.3.91/benchmarks/muse-glimmer-1.5-30b-vs-splash-mlx.json)公開且詳細，但都是 60 核 GPU 的 M3 Ultra、溫度 0、作者自測。

| 貼文 | 原始紀錄 |
|---|---|
| 154.9 tok/s | 最有利的一題：29 tokens 的數學題，只生成 128 tokens。同一輪的技術文是 63.1 |
| 比 Splash 快 14.3% | 同題比較，成立。INT4 草稿三題為 +4% 到 +21%；BF16 草稿六題為 +9% 到 +28% |
| 比 MLX DFlash2 快 1.91 倍 | 對不起來。75.9 是另一道題的成績；同題比較是 130.7 對 75.9，約 1.72 倍 |
| 24K 生成快 1.80 倍 | 每步只快約 12%（42.5 對 47.7 ms），其餘來自草稿剛好猜中較多（每步 4.23 對 2.67 個）。同一測試在 32K 反而輸 |
| 記憶體約 50 MiB 對 4.46 GiB | 這是 RSS，不含大部分模型權重。實際佔用約 16.4–16.6 GiB 對 18.6–18.7 GiB，省約 2 GiB |

## 還缺什麼

以下由 v0.3.91 原始碼確認：

- `nano-glimmer` 沒有伺服器，每次執行都重新載入權重，本機約 5–9 秒。
- 只取分數最高的字，沒有溫度或 top-p；不套聊天模板，也不支援圖片。
- 首次處理長輸入要編譯 Neural Engine 模型，本機花 112 秒，之後約 13–44 秒。
- 執行檔只有臨時簽章，未經 Apple 公證。本次在禁止網路的沙箱中執行。

## 何時重看

出現 OpenAI 相容的伺服器，而且 M4 Pro 的 16K 預填追上 Splash 時再測。社群 [PR #32](https://github.com/justrach/nanoattention/pull/32) 正在做另一套含視覺的 Zig 版 Glimmer 引擎，2026-12-24 尚未合併。

測試用的權重和程式已刪除。重測要重新下載約 18 GB。
