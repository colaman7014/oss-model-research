---
title: "Qwen4 工具決策分流到 Neural Engine：Splash 能不能加？"
date: 2026-12-31
type: evergreen-note
status: active
tags: [qwen4, splash, neural-engine, tool-calling, reasoning-budget]
review-by: 2027-02
related: [gemma-4-e2b-ane.md, qwen4-splash192-drafts.md, qwen4-muse-coexist.md]
---

# Qwen4 工具決策分流到 Neural Engine：Splash 能不能加？

**可以加在 Splash 前面的代理層，不用改引擎，但本機預期收益有限。** 先測不需要 Neural Engine（ANE）的「限制思考」，不夠再加小模型。以下是可行性評估，沒有實作，也沒有跑對照測試。

## 貼文說了什麼

[@Oluwaphilemon1 的貼文](https://x.com/Oluwaphilemon1/status/2138110787570880931)（2026-12-30）轉述：用 ANE 上的 4B 小模型決定工具，Qwen4-35B-A3B 留在 GPU。

| 作者數據，五個 MCP 任務 | 原本 | 分流後 |
|---|---:|---:|
| 工具相關思考 token | 1,177 | 124 |
| LLM 執行時間（秒） | 33.6 | 23.6 |
| Qwen4 生成（tok/s） | 113.9 | 114.7 |

- 小模型每次決策約 274 ms；速度在 Mac Studio 上測得。
- 沒附程式碼或小模型名稱，也沒找到原始實作。
- 只有五個任務，沒提供選錯工具的比例。
- 時間主要省在 Qwen4 少思考；ANE 的作用是讓小模型不搶 GPU。

## 本機能省多少

2026-12-31 統計 `~/.omp/agent/sessions` 中 provider 為 `splash`、模型名含 `qwen4` 且有工具呼叫的 4,867 個回合。橫跨不同版本與設定，不是受控測試；其中 4,578 個回合有思考 token 紀錄。

| 每回合 | 中位數 | 平均 | P90 |
|---|---:|---:|---:|
| 思考 token | 206 | 667 | 1,831 |
| 總耗時（秒） | 6.7 | 17.0 | 47.7 |

- **一般回合幾乎沒賺。** 以約 100 tok/s 粗估，206 個思考 token 約 2 秒。依 [E2B 的 ANE 實測](gemma-4-e2b-ane.md)推算，讀 4K 再輸出 30 token 約 1.3 秒，只省不到 1 秒。
- **能省的集中在長思考回合**，但那些也最可能真的需要思考。

## Splash 1.9.3 現況

- **跑 Qwen4 時 ANE 有空。** Splash 的 ANE 只分擔稠密模型（如 Muse）讀提示時的前饋層，MoE 全在 GPU。
- **以後可能要搶。** [PR #1539](https://github.com/incoai/splash/pull/1539) 讓 MoE 也用 ANE 讀提示，作者在 M3 Ultra 測得 Qwen4 4K 以上快 21–22%。2026-12-31 尚未合併，沒有 M4 Pro 數據。
- **不能直接載入決策模型。** 要另跑 LiteRT 之類的服務；E2B 約多占 2.5 GB。
- **控制開關已經有了。** 每個請求可設 `thinking_token_budget` 或 `tool_choice`。

## 若要做

代理層是現役的 `splash-dual.mjs`。小模型只判斷「要不要思考」：簡單就把 Qwen4 的思考預算設為 0，複雜、沒把握或逾時就照常思考。

工具名稱和參數仍由 Qwen4 寫，誤判只會少想一次，不會由小模型直接叫錯工具。E2B 的工具題雖然 2/2，但推論只有 1/6，題數也太少，不適合直接選工具。

1. **先測不用 ANE 的版本。** 同一組工具任務比較現況、思考上限 256、思考 0，看成功率與總時間，並確認切換思考預算不會破壞前綴快取。
2. **上限 256 就夠好：** 到此為止，不多養一個模型。
3. **思考 0 有些題快、有些題壞：** 分流才有價值，再接 E2B。

不要直接全關思考：[另一份 M5 Ultra 實測](https://libre-software.net/ai/qwen4-35b-a3b-mac-studio-m5-ultra/)建議 agent 保留思考。

## 何時重看

原始實作公開、PR #1539 發行，或本機長思考的工具回合成為明顯瓶頸時。
