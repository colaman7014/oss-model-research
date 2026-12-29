---
title: "Unit Tests Are Dead. And That's Fine. — AI 時代的測試層級上移"
date: 2026-12-23
type: evergreen-note
status: active
tags: [testing, unit-tests, ai-agents, e2e, architecture]
review-by: 2027-02
---

# Unit Tests Are Dead. And That's Fine.

> 文章整理：Evgenii Matsiuk（@e_matsyuk），X Article，2026-12-23
> 原文：https://x.com/e_matsyuk/status/2135801619799572710
> 互動資料（2026-12-27 快照）：367 讚 / 39 轉推 / 38 回覆 / 758 收藏 / ~11.2 萬瀏覽

## 作者背景

Mobile 測試領域老將 — 一生都在推測試的人：

- 2016 年 Mobius 演講《Writing Testable Code》（俄文）：clean architecture 與可測試設計
- 共建 **Kaspresso** 框架，讓 UI / E2E 測試從痛苦變成可靠工具（Mobilization IX 2019）
- 共同創辦 **MarathonLabs**，幫公司加速跑測試（Heisenbug 2024）

正因如此，這篇「反轉文」才有分量。

## 核心論點

測試金字塔（底部 unit tests → 中間 integration tests → 頂部 E2E）是為「人類緩慢且昂貴地寫程式」的世界建造的。那個世界已經結束。經典 unit tests 退場，而且這是好事。

## 兩個傳統理由，在 AI 時代如何失效

| 傳統理由 | AI 時代的現況 |
|---|---|
| **品質**：unit tests 保證方法邏輯正確 | 模型已達 confident mid-level 工程師水準，還會自己抓 edge cases（不太可能發生的 edge case 直接忽略）；雙 agent 循環（一個模型寫、另一個模型 review 抓 bug）讓品質更高。真正錯誤的來源是**開發者自己沒想清楚要什麼、系統該怎麼動** — unit tests 只會把錯誤的需求漂亮地鎖起來 |
| **架構**：unit tests 是設計好壞的量尺（難寫測試、狂堆 mock = 設計有問題，要重構） | 開發速度下沒人來得及逐類別、逐方法做微架構分析；工程師上移一層：整體架構、模組邊界、方向、原型；類別內部的細節交給 agent |

作者自述：**超過一年沒手寫過程式碼**，全部由 agent 生成。

### 沒有 unit tests，微架構怎麼顧？

作者同事 Lauren Tan（@poteto）的做法（每月數千個 agent PR 上線production）：

1. 早期就與 agent 一起走一遍「你在乎的規則」
2. 能自動驗證的全部用 deterministic checks（靜態分析等工具）
3. 其餘提煉成一套 skills，agent 遵循後產出可讀、可預期、達標的程式碼
4. 後來若仍覺得某處不對 — 用 AI 重組只要幾分鐘

產業風向也已轉變：要的是**速度 + 可接受品質**（程式碼對使用者可靠地做事），不是完美程式碼本身；類別內部怎麼排不是重點。

## Unit tests 今天變成了什麼

- Agent 生成海量 unit tests，測試可能佔 codebase 一半以上
- **沒人讀這些測試**、不深挖
- AI 測的是實作而非意圖（tests the implementation, not the intent）
- 更糟：agent 把測試遷就自己的程式碼，而非相反 — 永遠找得到 way 把東西 mock 掉讓 CI 變綠
- 結果：危險的「安全感錯覺」（dangerous illusion of safety），unit tests for the sake of unit tests
- TDD 循環今年年初或許還有意義，現在？「Come on, TDD? Seriously?」時間和 context 都花不起

## 什麼留下來

1. **E2E tests** — AI 時代價值反而上升：程式碼以極快速度大量出現時，需要驗證整個系統對使用者真的可用
2. **Contract integration tests** — 僅限重要模組：複雜領域邏輯 + 清楚的 input → output 邊界。把情境寫明（餵什麼、期望得到什麼），本質是模組契約的一部分。其餘逐類別、逐方法的覆蓋不再有意義
3. **Safe deploys** — 應在一切之前先建好：每個變更藏在 feature flags 後面、清楚的指標與告警。出錯直接關掉功能，而不是依賴幾千個帶 mock 的 unit tests

## 結尾提問

> "Do you still write unit tests in the AI era? Or have you stopped reading them too?"

## 一句話總結

作者不是說測試不重要，而是說測試的**層級要上移**：從「鎖住每個方法的實作」移到「驗證系統對使用者可用（E2E）、模組契約（contract tests）、可安全回滾（feature flags + 指標）」；中間那層由 AI 生成、無人閱讀的 unit tests，是過渡產物。