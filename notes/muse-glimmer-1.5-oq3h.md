---
title: "Muse Glimmer 1.5 30B：oQ3h 能否取代本機 INT4？"
date: 2026-12-24
type: evergreen-note
status: active
tags: [muse, quantization, oqh, omlx, splash, apple-silicon]
review-by: 2027-02
related: [muse-glimmer-1.5.md, muse-glimmer-1.5-gsq-rco.md]
---

# Muse Glimmer 1.5 30B：oQ3h 能否取代本機 INT4？

**先不換，保留官方 INT4 Q4_K。** oQ3h 省約 2.25 GiB，輸出也更接近原版，但作者自測加草稿後比 4-bit 慢約 16%。Splash 1.9.3 不支援；oMLX 主線已在 2026-12-29 合併支援，但還沒有發行版收錄。本篇只查資料，沒有下載或實測（2026-12-30 更新）。

bleugreen 發布，2026-12-24，Apache-2.0（另附 Meta 使用政策），MLX 格式。查核版本為 [`4acdb75`](https://huggingface.co/bleugreen/Muse-Glimmer-1.5-30B-oQ3h/blob/4acdb75b0ebbe7cb8a9381b1ac2b3bfe4fc53f72/README.md)（2026-12-25，更新速度數字）。

## 作者自測

M5 Ultra、作者的 oMLX 分支版，對照 QAD-INT4 的 MLX 4-bit 版：

| | oQ3h | QAD-INT4 |
|---|---:|---:|
| 純文字記憶體（GiB） | **12.35** | 14.60 |
| 加 DFlash-2 後記憶體（GiB） | **14.09** | 16.34 |
| 與 BF16 的 KL 散度 | **0.0204** | 0.0312 |
| 首選字與 BF16 一致 | **96.0%** | 94.0% |
| 單路生成（tok/s，三次中位數） | **60.4** | 60.0 |
| 加 DFlash-2 生成（tok/s，三次中位數） | 188.4 | **223.7** |

[推薦它的貼文](https://x.com/lxd87257936/status/2136033332572172766)用的是[初版模型卡](https://huggingface.co/bleugreen/Muse-Glimmer-1.5-30B-oQ3h/blob/eefde385a8fcb8a7e9a520565ec43ce2fe5ccecf/README.md)的 152 tok/s，沒說當時同一張表裡 4-bit 是 228.5。作者隔天更新後，差距從慢 33% 縮小到慢 16%。

- **相似不等於答對。** KL 和一致率只看輸出像不像原版。評測文本是 Rust、Python、機器學習系統和分散式系統，沒有中文，也沒有完整解題。`[INFERENCE]` 對照組若如其名經過 QAD 訓練，本來就會偏離 BF16，KL 較高不代表較差。
- **「3-bit」是混合配方。** 各層用 3 到 6 bit，詞表 4-bit，輸出層 6-bit。
- **下載 15.89 GiB，不是 12.35。** 其中 3.45 GiB 是 BF16 視覺編碼器，在 oMLX 略過視覺才會降到 12.35。
- **16 GB Mac 不夠寬裕。** 加草稿就要 14.09 GiB，還沒算長上下文和系統用量。

本機有 48 GB，省 2.25 GiB 的用處不大。另一個 3-bit 版 [IQ3_XXS](muse-glimmer-1.5-gsq-rco.md) 在本機省 2.4 GiB，但繁中慢 35%，較難程式題從 13/15 掉到 9/15。兩者量化方法不同，不能直接套用。

## 為什麼還不能跑

它用 oMLX 的 oQh v2 格式（trellis 量化）。

- **Splash 1.9.3：** 支援 oQh v2，但[文件只列 Qwen4-35B-A3B 和 Qwen3.8-Flash-Next](https://github.com/incoai/splash/blob/1.9.3/docs/models.md#oqh-v2)，沒有 Muse；2026-12-30 的 `main` 文件也一樣。
- **oMLX：** 作者的 [PR #6999](https://github.com/jundot/omlx/pull/6999) 已於 2026-12-29 合併進主線。當時最新的 0.8.10.dev1（12-27）和 0.8.9 都不含它，要等下一版或從原始碼安裝。

## 何時再看

Orca 自動化「Muse oQ3h 可執行時通知」每天 01:10 檢查，由 `muse` 機器人傳 Slack 私訊。兩個條件各通知一次，互不影響：

- **oMLX：** PR #6999 合併，或主線以其他方式支援。PR 關閉逾 30 天仍不支援也會通知。
- **Splash：** 最新正式版文件的「oQh v2」一節提到 Muse 或 Glimmer。

檢查的位置若消失也會通知。檢查程式是 `~/Models/Muse-Glimmer-1.5-30B-oQ3h/watch.py`。它只通知，不會下載或測試。

重測時用[同一套題目](muse-glimmer-1.5-gsq-rco.md#本機實測)比繁中、較難程式題和速度。
