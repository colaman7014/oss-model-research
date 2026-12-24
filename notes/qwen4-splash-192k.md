---
title: "Qwen4-35B-A3B zhTW oQ4e：192K 視窗與 32K 輸出實測"
date: 2026-12-23
type: reference-data
status: active
tags: [qwen4, splash, omp, apple-silicon, long-context]
review-by: 2027-01
related: [muse-glimmer-1.5.md, ../../muse-knowledge-base/notes/splash-qwen4-omp.md]
---

# Qwen4-35B-A3B zhTW oQ4e：192K 視窗與 32K 輸出實測

**Splash 1.9.1 在 M4 Pro 48 GiB 上單次完成 160K 輸入＋32K 輸出，合計正好 192K；另一筆 196,544 tokens 的長文檢索命中三組識別碼。** 視窗是輸入和輸出共用，並非可輸入 192K 後再輸出 32K。

## 模型與設定

[JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e](https://huggingface.co/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e/blob/84c42e3479ac9d812b433197b3a005f2da5df540/README.md)（[2026-12-07 版本](https://huggingface.co/api/models/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e/revision/84c42e3479ac9d812b433197b3a005f2da5df540)，Apache-2.0），搭配 [incoai DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/tree/c5a9152602aa9af9165e518f1df3aa09688217fe)、INT8 KV。macOS 27.3.0，Homebrew [Splash 1.9.1](https://github.com/incoai/splash/releases/tag/1.9.1)，記憶體預算 32 GiB，最大並行 4，本次串行測試。

- `~/.omp/agent/models.yml` 的 `providers.splash.models`，`id: qwen4`：`maxTokens` 從 8,192 調至 32,768，`contextWindow` 從 131,072 調至 196,608。原警告 `compaction: Response hit ... output limit (8192 tokens)` 指單次輸出上限；舊日誌多筆 `output 8,192`，部分 `thinking open at length`。思考也會消耗輸出額度。未變更摘要設定。
- `~/repos/tmp/qwen4-eval/start-qwen4-splash.sh`：`--max-context 128K` 改成 `192K`。二進位入口 `/opt/homebrew/bin/splash`，工作目錄 `~/repos/tmp/qwen4-eval/`。[完整啟動參數、雙服務架構與重啟方式](https://github.com/colaman7014/muse-knowledge-base/blob/main/notes/splash-qwen4-omp.md)。
- `omp/19.8.10`：`omp models splash --json` 回報新值。下列短答連線檢查得到 `QWEN4_OK`。以下精確邊界用 Splash HTTP API 測，不是 omp 自然生成 32K 的測試。

```bash
omp -p --offline --model splash/qwen4 --thinking low --no-tools \
  --no-context-files --no-rules --no-skills --no-session \
  --system-prompt 'Return only the requested plain text.' \
  'Output exactly the string QWEN4_OK and nothing else.'
```

## 2026-12-23 實測

| 單筆請求 | 輸入 | 快取命中 | 實際輸出 | 合計 | HTTP 往返 | 結果 |
|---|---:|---:|---:|---:|---:|---|
| 固定長度生成 | 163,840 | 0 | 32,768 | 196,608 | 345.199 秒 | `length`，達到指定長度 |
| 長文取回三組值 | 196,544 | 159,744 | 20 | 196,564 | 51.054 秒 | `stop`，3/3 正確 |
| 輸入填滿視窗，要求再生成 1 token | 196,608 | — | — | — | — | HTTP 400 `context_length_exceeded`，最多輸入 196,607 |

[回應計數、輸出樣本與雜湊](../sources/qwen4-splash-1.9.1-192k.json)；本機服務日誌 `~/repos/tmp/qwen4-eval/qwen4-splash-service.log`。固定長度那筆引擎記錄首 token 222.9 秒，解碼 267.9 tok/s、8.0 tok/cycle。重複序列非常適合草稿模型預測，不代表一般程式生成速度。檢索重用了前一筆的前綴，不能當冷啟動時間。

### 測法與判讀

1. `http://127.0.0.1:8080/v1/chat/completions/count_tokens` 計入聊天模板，用 ` x` 補齊指定輸入長度，再送相同內容至 `/v1/chat/completions`。`model: qwen4`、`temperature: 0`、`thinking_token_budget: 0` 只用於這次量測，兩筆成功回應的 `reasoning_tokens` 均為 0。
2. 生成測試設 `max_tokens: 32768`、`ignore_eos: true`，要求重複輸出 `red blue green`；核對 `usage` 和 `finish_reason`。依 [Splash 輸出規則](https://github.com/incoai/splash/blob/1.9.1/docs/api.md#output-limits-and-streaming)，這裡的 `length` 是刻意觸頂，不應把 `ignore_eos` 加入日常設定。
3. 檢索測試用 Python `random.Random(192032)` 從十種英文顏色取樣；在開頭、80,000 個色名後、194,000 個色名後分別放入 `ALPHA_KEY`、`BETA_KEY`、`GAMMA_KEY`。只問三個鍵的值，`max_tokens: 64`，允許自然停止。回覆 `J7P4V9 M6Q2H8 T5R8C3`，順序與內容皆符合。一次合成檢索不能推論所有長文任務的正確率。

要留足 32K 輸出，送出前的**完整輸入**最多 163,840 tokens，包含系統提示、歷史、工具定義、工具結果及模板。超過時即使設定 32K，也只能使用視窗剩餘空間。
