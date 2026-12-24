---
title: "Gemma 4 26B-A4B 在 Splash 上搭配 DFlash2：能否取代 Qwen4 或 Muse？"
date: 2026-12-24
type: evergreen-note
status: active
tags: [gemma, splash, dflash2, moe, apple-silicon]
review-by: 2027-02
related: [muse-glimmer-1.5.md, mistral-5-nano.md, qwen4-splash-192k.md]
---

# Gemma 4 26B-A4B 在 Splash 上搭配 DFlash2：能否取代 Qwen4 或 Muse？

**不換，保留 Qwen4 和 Muse。** 繁中生成比 Qwen4 快約 13%，但 Gemma 想太久：較難程式題每題平均 112 秒，Qwen4 是 66 秒，Muse 是 41 秒，答對率也沒有更好。Splash 正式版還不支援它，這次要自行編譯、轉檔和修補才能用。

Google 發布，2026-04-02，Apache-2.0。總參數 25.2B、每 token 啟用 3.8B 的 MoE，256K 視窗，輸入文字與圖片（[模型卡](https://huggingface.co/google/gemma-4-26B-A4B-it)）。

## 本機實測

2026-12-24，M4 Pro 16 核 GPU、48 GiB。Gemma 用 [Splash PR #1163](https://github.com/incoai/splash/pull/1163) 的 `bef8273f` 加本機修補，權重是 [Jundot oQ4e-mtp](https://huggingface.co/Jundot/gemma-4-26B-A4B-it-oQ4e-mtp)，單請求、128K。Qwen4 與 Muse 沿用[同日同題的成績](mistral-5-nano.md#本機實測q25-對現役-qwen4-與-muse)，沒有重跑。[彙整數據](../sources/gemma-4-26b-dflash2-benchmark.json)。

| 答對題數（放寬格式） | Gemma 開思考 | Gemma 關思考 | Qwen4 | Muse |
|---|---:|---:|---:|---:|
| 較難程式題（15） | 9 | 4 | 10 | **13** |
| 基本程式題（3） | 0 | 1 | 2 | **3** |
| 客觀題（10） | 6 | 3 | 6 | **10** |
| 計算與篩選（40） | 36 | 11 | 39 | **40** |
| 工具呼叫（13） | 13 | 13 | 13 | 13 |

| 效能 | Gemma＋DFlash2 | Qwen4 | Muse |
|---|---:|---:|---:|
| 繁中生成（九次中位數，tok/s） | **111.3** | 98.9 | 24.7 |
| 較難程式題，每題平均秒數 | 112 | 66 | **41** |
| 同上，每題平均輸出 tokens | 13,309 | 7,554 | **1,451** |
| 1,165 列流水帳，首 token（秒） | 51 | **39** | 47 |

- **思考只有開和關，沒有 `low`。** 溫度 0 時，基本程式題 3 題、客觀題 4 題、計算題 4 題都用完輸出額度仍沒作答，部分是重複同一段推理。這些題的上限是 1,024 到 4,096 tokens，三個模型相同。較難程式題上限 24,000，沒有題目被截斷，比較不受這點影響。
- **不是草稿造成的。** 不掛草稿時，基本程式題同樣 0/3，也同樣重複。
- **不守輸出格式。** 計算題嚴格計分只有 16/40（Qwen4 32、Muse 40），多半是多包一層程式碼框。
- **長輸入與圖片不穩。** 流水帳開思考三次都沒答完，關思考答錯。看圖題開思考時陷入重複，關思考才有回答。
- **繁中長文可用。** 九篇抽樣都寫完，沒有大段重複。文字品質沒有評分。
- **記憶體。** 載入後約 17.4 GiB，整輪引擎峰值 33.5 GiB，壓力維持正常。

## DFlash2 值不值得

| 草稿模式 | 繁中 tok/s | 基本程式題 tok/s |
|---|---:|---:|
| DFlash2 | 111 | **147** |
| 權重內建的 MTP | 111 | 117 |
| 無草稿 | 58 | 101 |

**要跑 Gemma 就用內建 MTP。** DFlash2 只在程式題較快，繁中打平，還要多做下面的轉檔和修補。程式題只跑一輪，且含重複段落，重複文字特別好猜，數字偏高。無草稿的繁中也只跑一輪。

- **PR 只收 DFlash2 的 safetensors。** 26B 目前只有 [oneiron-dev 的 GGUF 版](https://huggingface.co/oneiron-dev/gemma-4-26B-A4B-it-DFlash2-GGUF)，[z-lab 的版本](https://huggingface.co/z-lab/gemma-4-26B-A4B-it-DFlash)是舊版 DFlash，不能用。[轉換器](../scripts/dflash2_gguf_to_splash.py)把 `Q4_0_D2` 檔改成 Splash 的格式，81 個張量全部對上。
- **精度有損失。** 來源已是 4-bit，Splash 載入時又量化一次。有原始精度的草稿時可能更快。
- **PR 少乘 embedding 縮放值。** GGUF 註明草稿的輸入要乘 53.066，PR 餵的是未縮放的值。這是讀原始碼發現的，沒有量過不修補的速度，也還沒回報上游。修補如下：

```diff
--- a/runtime/model/QwenTarget.cpp
+++ b/runtime/model/QwenTarget.cpp
@@ void QwenTarget::addDraftEmbedding(...)
+  // Gemma 4's drafts read the token rows scaled, as its first layer does.
+  if (geometry_.embeddingScale != 0.0F)
+    return addEmbedding(graph, std::move(tokens), std::move(hidden), rows);
   ops::Embedding::add(graph, std::move(tokens), weightsBase_.tokenEmbedding, std::move(hidden), rows);
```

- **softcap 順序不影響結論。** Splash 只支援在選字修正後套用，llama.cpp 對這個檔案是修正前套用。兩種都測過，每步 5.66 對 5.75 tokens，在雜訊內。

## 重測方式

編譯需要 Xcode 的 Metal Toolchain（839 MB，已安裝）：`xcodebuild -downloadComponent MetalToolchain`。

```bash
git clone https://github.com/incoai/splash && cd splash
git fetch origin pull/1163/head && git checkout bef8273fa7cdeec1c751dde06524b3029923d685
# 要用 DFlash2 才需要套上面的修補
make build/splash && make install-environment
./splash serve --model Jundot/gemma-4-26B-A4B-it-oQ4e-mtp --port 8091
# DFlash2：先用轉換器產生草稿目錄，改以本機權重啟動
./splash serve --model local/gemma-4-26b --model-dir WEIGHTS_DIR --draft-model DRAFT_DIR --port 8091
```

權重、轉好的草稿和編譯目錄已刪除，重測要重新下載約 17.7 GB。逐題回答與測試程式留在 `~/Models/Gemma-4-26B-A4B/bench/`。

## 何時重看

Splash 正式版支援 Gemma 4，或出現能限制思考長度的設定時再測。PR 說明提到的 `--thinking-token-budget` 這次沒測，它可能解決想太久的問題。
