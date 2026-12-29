---
title: "Qwen4-35B-A3B × HorizonKV：百萬上下文只要 10 MiB？"
date: 2026-12-27
type: evergreen-note
status: active
tags: [qwen4, horizonkv, mlx, apple-silicon, long-context]
review-by: 2027-02
related: [qwen4-splash-192k.md, qwen4-splash192-drafts.md]
---

# Qwen4-35B-A3B × HorizonKV：百萬上下文只要 10 MiB？

**值得試在同一份超長文件上反覆查詢，不建議因此替換日常 Splash。** [原帖](https://x.com/NFT_Chen/status/2136842842530259278)的 2,560 倍只算部分 GPU 快取。真正有用的結果是：作者在百萬 token 測試中把 MLX 峰值降低約 26.63 GiB，代價是每份文件另占約 10.7 GiB SSD，且注意力計算有近似。

查核 [ashhart/HKV v0.2.0（MIT，2026-12-26 版本）](https://github.com/ashhart/HKV/tree/29b30469a6405ccbc18466fe9efe968bd89a033c)。以下是作者公開紀錄與程式碼分析，非本機複測。

## 同一份 1,048,576 token 文件

模型為 `mlx-community/Qwen4-35B-A3B-4bit-text`。來源：[原生 MLX 紀錄](https://github.com/ashhart/HKV/blob/main/reports/phase8_qwen4_35b_stock_1m_receipt.json)、[HKV 紀錄](https://github.com/ashhart/HKV/blob/main/reports/phase8_qwen4_35b_1m_receipt.json)。

| 指標 | 原生 MLX | HKV＋NVMe |
|---|---:|---:|
| 10 層 full attention 的 GPU KV 計數 | 25 GiB | 10 MiB |
| MLX 峰值 | 57.60 GiB | 30.97 GiB |
| L4 磁碟用量 | 無 | 10.70 GiB |
| 預填 tok/s | 554.3 | 639.4 |
| 短答解碼 tok/s | 36.4 | 62.0 |
| 指定密碼命中 | 8/8 | 8/8 |

按吞吐量換算，首次讀完仍需約 27 分鐘。已儲存的會話重新開啟約 17 ms，接著首個 token 約 556 ms；這不含首次預填或模型載入。原帖寫 60.4 tok/s，這份紀錄是 62.0。

## 三個容易誤讀的數字

- **10 MiB**：[計數函式](https://github.com/ashhart/HKV/blob/main/palimpsest/mlx_x0/qwen4_hkv.py#L199-L213)只加總熱區與尾塊，沒有計入[解碼時跨步保留的 `_dec_k`、`_dec_v`](https://github.com/ashhart/HKV/blob/main/palimpsest/mlx_x0/qwen4_hkv.py#L482-L515)。另有 61.55 MiB 線性層狀態。評估能否裝下模型應看峰值。
- **0 MiB 主機 RAM**：磁碟模式下 `host_bytes()` 直接回傳 0，意思是沒有常駐 RAM 的 L4 冷資料副本。程序 RSS 預填時 29.86 GiB，探測後 34.32 GiB；與 MLX 峰值口徑不同，不能直接相加。冷資料隨上下文增長，並未消失。
- **100% 召回**：[評測程式](https://github.com/ashhart/HKV/blob/main/scripts/42_eval_qwen4_35b_1m.py#L360-L388)逐題還原快取，答案包含密碼就算命中。首 token 後每題最多計時 15 步，短於[測試的 32 步刷新間隔](https://github.com/ashhart/HKV/blob/main/scripts/42_eval_qwen4_35b_1m.py#L290)，沒有測到長文生成時多次重選磁碟區塊的成本。[另一次 WikiText-2 測試](https://github.com/ashhart/HKV/blob/main/reports/phase9_groundbreaking_receipt.json)在 64K 評估 256 個 token，首選 token 一致率 91.02%，不是無損替換。

## 貼文混用了不同設定

[作者的 Qwen3 與 Llama 對照表](https://github.com/ashhart/HKV#receipted-hardware-results)分開列出不同模式：

- **Qwen3-30B-A3B 256K**：42.38 MiB、580 倍、預填 6.13 倍與解碼 5.10 倍出自固定快取速度測試。8/8 召回來自另一組 NVMe 測試，使用 6.56 GiB SSD；預填 298.4 對 260.8 tok/s（1.14 倍），解碼 24.1 對 11.5（2.10 倍）。不能合併成同一個結果。
- **Llama-3.1-8B**：LongBench 只取六項、各 20 題，HKV＋L4 bf16 平均 58.12，完整 KV 55.75；去掉 2WikiMQA 後變成 57.78 對 58.44。這組平均用了 282 MiB 主機 L4。另在 64K 植入 500 筆事實，只抽問 20 筆，NVMe 與完整 KV 都答對 19 筆；不用 L4 的 HKV 也得 0/20。

兩個反例值得保留：[Qwen3 早期串流版](https://github.com/ashhart/HKV/blob/main/reports/phase8_qwen3_30b_moe_receipt.json)同樣有 NVMe 卻是 0/8，直到[改成逐層預填](https://github.com/ashhart/HKV/blob/main/reports/phase9_groundbreaking_receipt.json)才達到 8/8。Llama 的 500 筆事實測試雖然命中數相同，[NVMe 版](https://github.com/ashhart/HKV/blob/main/reports/phase8_nvme_l4_500_receipt.json)查詢合計 139.84 秒，[完整 KV](https://github.com/ashhart/HKV/blob/main/reports/phase7_anti_saturation_receipt.json)只要 19.37 秒。省記憶體不保證查得更快。

## 48 GiB Mac 怎麼選

[本機 Splash 已跑過 160K 輸入＋32K 輸出](qwen4-splash-192k.md)。HKV 的 [attach](https://github.com/ashhart/HKV/blob/main/horizonkv/attach.py#L154-L193) 修改 Python MLX 模型的注意力與快取，不是 Splash 的設定開關。若文件經常超過 192K，建議另開 MLX 環境，先用相同權重比較跨章整合、程式修改正確率、連續生成至少 1,024 token 的速度與冷啟動延遲，再決定是否切換。上游資料不能直接預測本機 zhTW oQ4e＋草稿模型的表現。
