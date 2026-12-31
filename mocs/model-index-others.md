# 模型索引③：其他模型與主題（目錄式）

上層：[模型索引](model-index.md)。一行一筆：模型／主題＋一句判定＋日期。

## 語言模型

- [Gemma 4 26B-A4B 在 Splash＋DFlash2](../notes/gemma-4-26b-splash.md) — 繁中 111 tok/s 略勝 Qwen4，但較難程式題 9/15、每題 112 秒，且需編譯未合併的 PR；不換（2026-12-24）
- [Gemma 4 E2B 跑在 Neural Engine](../notes/gemma-4-e2b-ane.md) — 讀 16K 是 GPU 版 3.1 倍、摘要耗電約 1/12，但程式 0/5；只適合背景摘要與分類，不取代 Qwen4／Muse（2026-12-26）
- [Mistral 5 Nano 95B](../notes/mistral-5-nano.md) - 本機 2.6-bit 實測:較難程式題 11/11,但時間是 Muse 的 4.7 倍且獨占記憶體;不取代 Qwen4／Glimmer(2026-12-24)。Splash 1.9.3 重測 UD-IQ3_XXS:較難程式題 10/10,只比 Muse 多對 1 題,時間 4.2 倍,客觀題 8/10 輸 Muse 的 10/10;不留,權重已刪(2026-12-30)
- [Neutrino-2 26B](../notes/neutrino-2.md) — 4.8 GB 屬實，精度與速度全是自測；GPQA 掉 6.8 分且綁自家 runtime，暫時不換（2026-12-25）
- [Nemotron-Labs Cascade-3 30B-A3B](../notes/nemotron-cascade-3.md) — Splash 1.9.3 拒絕載入，PR #1343 未合併；自報六項有五項輸 Qwen4，先不換，合併後 Slack 通知（2026-12-31）
- [Nemotron-Labs Dory2.0-4B](../notes/nemotron-dory2-4b.md) — 循環 4 次對 Qwen3.6-35B-A3B 為 6 勝 7 敗；僅英文、llama.cpp 未合併，先追蹤（2026-12-23）

## 語音辨識

- [Qwen3-ASR 0.6B 能否取代本機 Whisper？](../notes/qwen3-asr-0.6b.md) — 轉文字稿可以，用台灣華語微調版：四組錯誤率都低於 Whisper turbo；字幕斷句差；決定先不換（2026-12-30）
- [Telegram TinyASR 能否取代本機 Whisper？](../notes/tinyasr.md) — 不取代：台灣課程錯誤率 14.8%，Whisper turbo 關前文條件後 7.1%；原 Whisper 指令長錄音會卡重複迴圈，已修正（2026-12-30）

## Apple 裝置

- [iPhone 17 Pro 本機模型](../notes/iphone-17-pro-local-models.md) — PocketPal＋Gemma 4 E2B 走捷徑，免 Xcode；繁中 12 題 7 對、Apple 內建 9 對，換的理由是自訂而非品質（2026-12-24）
- [Apple FM CLI（`fm`）usefulness 實測](../notes/apple-fm-cli-ab.md) — `fm` 是降級備援與影像快篩，Qwen4 仍是主力（2026-12-17）

## 圖像與影片

- [Muse Bot 怎麼選圖像模型](../notes/muse-image-models.md) — FLUX.2 畫底圖、Qwen-Image 畫短字；四格漫畫試 ERNIE（2026-12-22）
- [LiteCa 與 MiniMax-H3](../notes/liteca-minimax-h3.md) — 快取省 98% 屬實，但比既有快取法只快約 6–9%；需 CUDA，本機用不上（2026-12-24）

## 封存

- [舊研究報告封存](../sources/research/) — 2026-11-22 至 12-08 的 Qwen、Inkling、Strata、Orca Bots 等報告；歷史紀錄，不代表現況（2026-12-23 移入）
