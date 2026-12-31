---
title: "Qwen4 × EnvDraft：M3 Max 的 378 tok/s 測了什麼？"
date: 2027-01-01
type: reference-data
status: active
tags: [qwen4, splash, envdraft, dflash2, apple-silicon]
review-by: 2027-03
related: [qwen4-splash192-drafts.md, agent-venus-35b.md, qwen4-ane-tool-routing.md]
---

# Qwen4 × EnvDraft：M3 Max 的 378 tok/s 測了什麼？

**同一筆 Python 編輯，解碼從 3.68 秒降到 2.10 秒，省約 43%。** [原文](https://mizore.blog/posts/qwen4-350-tokens-per-second-on-m3-max/)的數字有逐次計時可核對。關鍵是 Pi 要把剛讀過的舊程式碼寫回工具參數。沒有證據顯示一般寫程式、繁中生成或整個任務也能快 1.76 倍。以下是作者的紀錄，未在本機重跑模型。

Zexuan Gao（mizorewww）於 2026-12-30 [發布 EnvDraft v1.0.0](https://github.com/mizorewww/envdraft/releases/tag/v1.0.0)。它修改 [Splash 1.9.2](https://github.com/mizorewww/envdraft/blob/v1.0.0/engine/README.md)，保留 [MLX Community Qwen4-35B-A3B 4-bit](https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit) 主權重，在 [Inco AI DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2) 合併 48.9 MB 的 v19 微調增量。兩份上游權重皆為 Apache-2.0；[增量說明](https://github.com/mizorewww/envdraft/blob/v1.0.0/models/README.md)僅列供重現，未另列授權，也不含訓練對話。

## 378、343、373 為什麼都看得到？

同一個 `extract-2`：Pi 讀完 `rollout.py`，請模型把測試環境設定抽成函式。M3 Max（40 核 GPU、128 GiB），單一請求、32K 視窗、貪婪解碼、關閉思考。[公開回放程式](https://github.com/mizorewww/envdraft/blob/v1.0.0/bench/replay.py)先暖機，但要求本次 3,827 個輸入 token 都未命中快取。輸出 794 個，首個在預填時產生，**計時只算其餘 793 個**。不含預填、套用編輯或跑測試。

| 作者的獨立批次 | 原版 Splash（tok/s） | EnvDraft（tok/s） | 倍率 |
|---|---:|---:|---:|
| [重新下載 v1.0.0，原文採用](https://github.com/mizorewww/envdraft/blob/7e1c511e5ddadae91ac2542f53fcc746358ab64b/bench/REPLAY.md#fresh-clone-of-v100) | 215.23 | 378.17 | 1.76× |
| [發布前驗證](https://github.com/mizorewww/envdraft/blob/v1.0.0/bench/REPLAY.md) | 207.62 | 342.78 | 1.65× |
| [較早的回放 CSV](https://github.com/mizorewww/envdraft/blob/v1.0.0/evidence/replay.csv) | 224.77 | 373.16 | 1.66× |

第一列依原版、修改版、修改版、原版（ABBA）各跑兩次，四次文字、思考內容與編輯參數一致才比較。兩邊各解碼 1,586 個 token，總解碼時間分別為 7.369、4.194 秒。這份紀錄在標籤之後才補上，所以用 v1.0.0 的 `./envdraft report` 讀到第三列並不矛盾。

[較早的四筆回放](https://github.com/mizorewww/envdraft/blob/v1.0.0/evidence/README.md#cold-replays)中，另一筆輸出相同的 `single-18` 只快約 8%；`exit-2`、`single-19` 兩邊輸出不同，[統計程式](https://github.com/mizorewww/envdraft/blob/v1.0.0/evidence/report.py)排除不比。`extract-2` 兩邊相同，但都不同於當時的歷史呼叫。這份 CSV 只留比對旗標，不能從中重驗文字或判定修改正確。

## 為什麼這筆特別快？

1. **按工具格式準備草稿。** 原始碼換行在 JSON 裡變成 `\n`，引號也要跳脫。原文 341 個 token 的 `oldText` 在輸入裡最長只連續對到 18 個。[CPU 從對話選兩段程式碼](https://github.com/mizorewww/envdraft/blob/v1.0.0/router/retrieval.py)，照 Pi 的 `path`、`edits` 格式編碼，另存為候選，不加長提示。這次連同路徑、工具格式與 `newText` 開頭，Qwen 接受了 384 個 token。原文抽查 110 則回覆只有 4 則 `edit`，28 則 Bash 腳本幾乎沒有改善。
2. **命中夠長才加寬驗證。** [路由器](https://github.com/mizorewww/envdraft/blob/v1.0.0/engine/v131.patch#L1178-L1236)逐步比較原版查找與額外候選，最後仍由 Qwen 驗證。[一次驗 32 列](https://github.com/mizorewww/envdraft/blob/v1.0.0/engine/v131.patch#L2096-L2127)要求上一步完整接受至少 16 列、連續匹配至少 64 個 token，還能再取出 31 個不含停止符的候選。若很早猜錯，後半段就白算了。[刻意插錯的實驗](https://github.com/mizorewww/envdraft/blob/v1.0.0/evidence/README.md#verification-width-and-step-timings)估計，分兩批驗時需要第二批的機率超過約 56.6%，一次驗完才划算。這是該機器的成本門檻，不是草稿接受率。
3. **新寫的部分交給 DFlash2。** [微調目標](https://github.com/mizorewww/envdraft/blob/9cc6c986230a1c4f6a843f8c6753bd6db8e8ca76/tuning/fit.py#L120-L194)獎勵從頭連續猜對，因為第一次猜錯後的候選都得丟掉。作者另用主模型的注意力分數挑舊片段，搬回草稿視窗時修正 Key 的旋轉位置編碼（RoPE）。[原文](https://mizore.blog/posts/qwen4-350-tokens-per-second-on-m3-max/)在同一批 1,198 個位置比較：只看近期接受 4,892 個 token，直接搬回降到 4,406，修正位置後才升到 5,071。這量的是接受數，不是速度。

加計時探針的那批回放中，平均每步反而從 23.68 增至 31.25 毫秒，但驗證從 149 步減至 68 步。**省的是主模型執行次數。** [兩套設定](https://github.com/mizorewww/envdraft/blob/v1.0.0/bench/engine.py)同時改了草稿、候選來源、驗證寬度與核心程式，不能把全部加速歸給某一項。

發布版還有兩個限制：[草稿歷史檢索](https://github.com/mizorewww/envdraft/blob/v1.0.0/engine/v131.patch#L1960-L2045)受 `position + 16 ≤ 16384` 限制，不涵蓋整個 32K 視窗；原文的 [TypeScript 改名實驗](https://github.com/mizorewww/envdraft/blob/9cc6c986230a1c4f6a843f8c6753bd6db8e8ca76/router/rename.cjs)也不在[發布版的候選產生流程](https://github.com/mizorewww/envdraft/blob/v1.0.0/router/candidates.py)裡。

## 讓 Pi 自己做完任務呢？

[三道維護題](https://github.com/mizorewww/envdraft/blob/v1.0.0/bench/README.md#three-live-tasks)各跑三次，只測 EnvDraft，沒有原版對照。即使讓 Pi 執行工具，表中速度仍是每輪的淨解碼量除以解碼秒數，不含工具和等待。這三題在開發時已用過。

| 紀錄 | 功能通過 | 解碼速度（tok/s） |
|---|---:|---|
| [早期九次](https://github.com/mizorewww/envdraft/blob/v1.0.0/evidence/live.csv) | 6/9 | 全部合計 352.04；只計通過的六次 268.92 |
| [發布版重測](https://github.com/mizorewww/envdraft/blob/v1.0.0/evidence/release.csv) | 6/9 | 各輪 292.19、逾時、276.51 |
| [重新下載 v1.0.0](https://github.com/mizorewww/envdraft/blob/7e1c511e5ddadae91ac2542f53fcc746358ab64b/evidence/README.md#fresh-clone-of-v100) | 6/9 | 各輪 294.93、逾時、逾時 |

早期的 `single` 三次都沒通過，卻占了 [76.5% 的淨輸出](https://github.com/mizorewww/envdraft/blob/v1.0.0/evidence/README.md#live-pi-tasks)，拉高合計速度。後兩批有逾時，不能只挑完成的輪次當三輪成績。

以原文那道 `extract` 為例，[早期三次完整執行](https://github.com/mizorewww/envdraft/blob/9cc6c986230a1c4f6a843f8c6753bd6db8e8ca76/results/swe340-restart131.csv)每次都發出 9 筆請求、呼叫 8 次工具，Pi 花了 **10.69–11.11 秒**才結束，[還不含事後評分](https://github.com/mizorewww/envdraft/blob/9cc6c986230a1c4f6a843f8c6753bd6db8e8ca76/tuning/rollout.py#L120-L156)。缺少原版整題耗時與成功率，無法判斷哪邊更快交付正確修改。

## 本機判定

**保留[現役 M4 Pro 48 GiB、JJchih oQ4e、Splash 1.9.3](agent-venus-35b.md)。** 公開設定是另一款量化、單請求、32K；現役是四個請求槽、192K。作者的[約 34 GB](https://github.com/mizorewww/envdraft#quick-start)指下載所需磁碟空間，最低統一記憶體未測。不能拿本機[從頭寫 Python 的速度](qwen4-splash192-drafts.md)跟這筆重複舊碼的速度相比。

## 何時再測

等 [Splash PR #1258](https://github.com/incoai/splash/pull/1258) 合併後再測，暫不部署 EnvDraft。這個 PR 讓查找器辨識 JSON 跳脫與 unified diff 行首，不包含 EnvDraft 的 32 列驗證或 v19 草稿。

屆時先確認實際客戶端送出的工具格式，尤其是否會重送整段 `oldText`。固定現役主權重與草稿，分長段替換、短修改、從零撰寫三組交錯比較合併前後版本；核對參數、修改後檔案與測試，再比整題時間、成功率和記憶體峰值。
