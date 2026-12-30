---
title: "Gemma 4 E2B 跑在 Neural Engine：能否分擔 Qwen4 或 Muse 的工作？"
date: 2026-12-26
type: evergreen-note
status: active
tags: [gemma, neural-engine, litert-lm, core-ai, apple-silicon]
review-by: 2027-02
related: [iphone-17-pro-local-models.md, gemma-4-26b-splash.md, qwen4-splash192-drafts.md, muse-glimmer-1.5.md, qwen4-ane-tool-routing.md]
---

# Gemma 4 E2B 跑在 Neural Engine：能否分擔 Qwen4 或 Muse 的工作？

**可行，但只當省電的背景小模型，不取代 Qwen4 或 Muse。** 在 M4 Pro 上，Neural Engine（ANE）讀 16K 的速度是同模型 GPU 版的 3.1 倍、Qwen4 的 5.4 倍，摘要一份約 15K token 的文件只耗 GPU 版約 1/12 的電。弱點是推論、數字換算和程式：程式題 0/5。

Google 發布，Apache-2.0，[LiteRT 版模型卡](https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm)。起點是 [@pratikg 的貼文](https://x.com/pratikg/status/2135544060802994353)（2026-12-23，[資料集](https://huggingface.co/datasets/pratikgx/gemma-4-e2b-coreai-m5-pro-mac-mini-bench)），技術來自 [Google 的 Core AI 後端](https://developers.googleblog.com/run-gemma-4-faster-on-desktop-with-new-litert-accelerators/)（2026-12-17）。

## 速度與耗電

2026-12-26，M4 Pro 16 核 GPU、48 GB、macOS 27.3，每格三次中位數。Qwen4 與 Muse 是 Splash 1.9.2 現役設定，含草稿模型；E2B 關閉 MTP。[彙整資料](../sources/gemma-4-e2b-ane-benchmark.json)。

| | E2B ANE | E2B GPU | Qwen4 35B | Muse 30B |
|---|---:|---:|---:|---:|
| 讀 4K（tok/s） | **5,977** | 1,883 | 891 | 382 |
| 讀 16K | **4,655** | 1,512 | 855 | 376 |
| 讀 31K | **3,128** | 1,254 | 783 | 346 |
| 生成，4K 時（tok/s） | 51 | 83 | **123** | 29 |
| 生成，31K 時 | 36 | 68 | **118** | 27 |
| 約 15K 摘要，全程秒數 | **5.8** | 10.9 | 19.6 | 未測 |
| 同上，耗電（J） | **25** | 312 | 440 | 未測 |

- **省電屬實。** ANE 與 GPU 相差 12.5 倍，接近 Google 在同級 M4 Pro 上宣稱的 13.2 倍。這裡用 `macmon` 讀 CPU、GPU、ANE 功耗，沒有扣除閒置值，演算法與 Google 不同。
- **GPU 忙碌時照跑。** Qwen4 占用 GPU 時，ANE 讀 16K 為 4,565 tok/s、生成 44 tok/s，和 GPU 閒置時幾乎相同。沒有測 Qwen4 會不會因此變慢。
- **MTP 只適合短上下文。** ANE 開 MTP 後，4K 以內生成快約三成，16K 沒差，31K 慢 22%。GPU 版從 4K 起就變慢。
- **M4 Pro 的差距比貼文大。** 貼文用 M5 Pro，16K 時 ANE 是 GPU 的 1.47 倍，因為它的 GPU 快得多。

## 品質

每題只跑一次，溫度 0，題數少，只看大差距。Muse 取自同日 muse-opt 的基準組，題目相同，但腳本與輸出上限不同。

| 答對題數 | E2B ANE | ANE 開思考 | E2B GPU | Qwen4 | Muse |
|---|---:|---:|---:|---:|---:|
| 繁中長文（3） | 2 | 3 | 3 | 2 | 2 |
| 新聞抽取與換算（2） | 0 | 0 | 0 | **2** | **2** |
| 推論（6） | 1 | 3 | 2 | 5 | **6** |
| 工具呼叫（2） | 2 | 2 | 2 | 2 | 2 |
| 程式（5） | 0 | 0 | 0 | 2 | **5** |
| 合計（18） | 5 | 8 | 7 | 13 | **17** |

- **繁中長文只檢查字數、簡體字和重複**，沒有評文字品質。Muse 錯的那題是撞到 900 token 上限。
- **抽取會改數字。** 1,483 億的 62% 答成 89.9 億；28.6 萬答成 28,000。
- **分類可用，但要給明確格式。** 20 則標題一次送出時分類全對，格式卻不合，計 0/20；附上格式範例或逐則送出都是 20/20，逐則約 0.11 秒。
- **單句摘要合格**，經費、比例與年份都保留。
- **長文檢索不下結論。** ANE 關思考找到 3/3 組核對碼；Qwen4 和 E2B GPU 用完 3,000 token 仍沒答完，可能是上限太低，沒有重測。

## 與貼文不同之處

- **記憶體不只 1.19 GB。** 行程峰值約 1.2 GB，但 `footprint` 另列 1.29 GB 標為 `neural`、`nofootprint`，沒有計入。合計約 2.5 GB。
- **載入不必每次等兩分鐘。** 首次編譯 157 秒，之後 3 到 9 秒。貼文說每次 CLI 啟動都要約 126 秒；這裡用 Python API 並指定快取目錄。
- **貼文的 44/45 對 41/45 不能證明 ANE 品質較好。** 兩邊的量化檔不同，作者自己也註明了。本機題組反而是 GPU 版略高。

## 討論串其他資訊

- 兩種後端是不同的模型檔，LiteRT 目前不能用 ANE 讀提示、再交給 GPU 生成。
- 另一位使用者 @raystepai 在 M5 Pro 用 nightly 測到 GPU 讀 4K 有 9,433 tok/s，比 ANE 的 6,953 快，與貼文相反；原因不明。
- [ane-book](https://github.com/videlalvaro/ane-book) 是把模型移植到 ANE 的指南。書中 8B MoE 在 M4 Max 約 9 tok/s，且每步要算完所有專家，因此不建議移植 Qwen4 35B。
- 回覆提到的 [Skyfall](https://x.com/KamilPyc/status/2135131770118909999) 是在 ANE 上操作電腦的 agent，沒有測。

## 重測方式

需要 macOS 27 以上與 Python 3.11 以上。權重、虛擬環境與編譯快取已刪除，重測要下載 3.2 GB。

```bash
uv venv --python 3.12 && uv pip install --prerelease=allow \
  litert-lm-nightly==0.22.0.dev20261220 ai-edge-litert-sdk-apple-coreai-nightly==2.6.0.dev20261221
hf download litert-community/gemma-4-E2B-it-litert-lm gemma-4-E2B-it_coreai_4k_32k.litertlm --local-dir models
echo '{"default":{"backend":"npu","vision_backend":"gpu","audio_backend":"cpu","max_num_tokens":32768}}' > serve.json
.venv/bin/litert-lm serve --config=serve.json   # OpenAI 相容，127.0.0.1:9379
```

請求的 `model` 填模型檔的完整路徑；本機已驗證 `/v1/chat/completions` 可用。逐題回答與測試程式留在 `~/Models/Gemma-4-E2B-ANE/bench/`。

## 何時重看

有大量短摘要或分類要在背景跑、又不想占用 GPU 時就值得部署。LiteRT 支援 ANE 讀、GPU 寫，或推出更大的 ANE 模型時再測。
