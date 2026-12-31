---
title: "mlx-serve 27.1.1 內建 Splash：要不要從原生 Splash 換過去？"
date: 2026-12-31
type: evergreen-note
status: active
tags: [mlx-serve, splash, muse, qwen4, structured-output]
review-by: 2027-02
related: [muse-glimmer-1.5.md, qwen4-splash192-drafts.md, qwen4-ane-tool-routing.md]
---

# mlx-serve 27.1.1 內建 Splash：要不要從原生 Splash 換過去？

**不換。** mlx-serve 內的 Splash 會拒絕 JSON schema 和強制工具呼叫，原生 Splash 1.9.3 兩者都支援。以下依 2026-12-31 的官方文件比對，沒有在本機實測。

[mlx-serve v27.1.1-pre-release.1](https://github.com/ddalcu/mlx-serve/releases/tag/v27.1.1-pre-release.1) 由 ddalcu 於 2026-12-28 發布，是預發布版。內含的 [Splash](https://github.com/incoai/splash) 採 Apache-2.0。

## API 差異

| 功能 | mlx-serve 內的 Splash | 原生 Splash 1.9.3 |
|---|---|---|
| JSON 模式與 JSON schema | 拒絕 | 支援 |
| 強制 `tool_choice` | 拒絕 | 支援 |
| 影片輸入 | 拒絕 | 支援，僅 Muse |
| logprobs | 拒絕 | 拒絕 |

來源：[mlx-serve API 文件](https://github.com/ddalcu/mlx-serve/blob/main/docs/api.md)、[Splash 1.9.3 API 文件](https://github.com/incoai/splash/blob/1.9.3/docs/api.md)。

- **mlx-serve 會自動換引擎。** M3 以上、macOS 26.4 以上，支援的模型只要硬碟裡有 DFlash2 草稿就改走 Splash，上述請求會回 400；embeddings 和音訊輸入也不收。
- **避開方法：** 在模型設定選 `MLX (GPU)`，或啟動時加 `--no-splash`。
- **原生 Splash 的 schema 也有例外。** Chat 和 Responses 預設不強制 `uniqueItems`、`contains`、`if`／`then`／`else` 等關鍵字，只記在日誌與 `/status`；設 `strict: true` 才會直接回 400。
- **工具參數要自己驗證。** 原生 Splash 不會拿工具呼叫比對 schema；工具設 `strict: true` 時，輸出才受 schema 約束。

## 速度宣稱

都是開發者自報，沒有 M4 Pro 數據。

- **「比 MLX 快約 1.5 倍」：** [changelog](https://github.com/ddalcu/mlx-serve/blob/main/CHANGELOG.md) 的依據是 M5 Ultra 跑 Qwen4，讀 17,000 tokens 快約 1.5 倍、數數字快約 1.6 倍；一般文章少很多。
- **「Glimmer 在 Neural Engine 約 30 tok/s」：** release notes 沒附機型。[實作 PR #2135](https://github.com/ddalcu/mlx-serve/pull/2135) 在 M5 Max 加草稿，兩題只有 15.54 和 12.93 tok/s，不加草稿 4.38。
- **Neural Engine 版不適合 48 GB Mac。** 主模型加草稿的權重約 28 GB，只支援文字，首次編譯約 5 分鐘。現役 Splash 在 M4 Pro 上繁中約 23、程式約 41 tok/s，見 [1.9.2 實測](muse-glimmer-1.5.md)。

## 換引擎或升級前的檢查

整理自[起點貼文](https://www.threads.com/@reercetin/post/DhlLmv0gmBA)（@reercetin，2026-12-30）。

1. 列出每個流程依賴的 API 功能。用提示詞要求 JSON 或工具，不等於由 API 強制。
2. 先用真實的 schema 與強制工具請求測相容性，再測速度。
3. 比速度時固定權重、量化、提示、取樣與上下文長度，草稿模型的記憶體另計。
4. 計入失敗與重試，比較完成一件驗證通過的任務要多久。
5. 依功能分流，不必全部換到同一個引擎。

貼文作者沒有自己的實測。首篇顯示 12 則回覆，只讀到作者自己的 9 則；其他人的留言要登入才看得到，未納入。

## 何時重看

mlx-serve 27.1.1 正式版發行、內建 Splash 開始支援 schema 與強制工具，或需要在同一個服務混用 MLX 與 Splash 時。
