---
title: "Qwen4 × Splash 1.9.2：三款權重與三款 DFlash2 實測"
date: 2026-12-26
type: reference-data
status: active
tags: [qwen4, splash, dflash2, apple-silicon, zh-tw]
review-by: 2027-01
related: [qwen4-splash-192k.md, swift-qwen4-35b-a3b.md, agent-venus-35b.md]
---

# Qwen4 × Splash 1.9.2：三款權重與三款 DFlash2 實測

**保留 JJchih oQ4e ＋ IncoAI。** 同一主權重換 RadixArk，中文快 2.9%，Python 慢 3.4%；換 Avran，Python 快 2.8%，中文幾乎不變。兩者在這批中文長文都混入更多簡體字，未證明換版值得。這不是跨任務的模型排名。

## 2026-12-26 本機交叉對照

Apple M4 Pro（16 核 GPU、48 GiB），[官方 Splash 1.9.2](https://github.com/incoai/splash/releases/tag/1.9.2)，192K 視窗、32 GiB 預算、4 個請求槽、`verify-rows auto`，溫度 0、關閉思考。各組分開載入，中文家庭預備金與 Python LRU 交錯各跑五次，每次 256 tokens。速度取生成中位數；接受率按五輪接受數總和除以草稿數總和，不是時間節省比例。

| 主權重 | DFlash2 | 中文 tok/s | Python tok/s | 中文接受率 | Python 接受率 | 冷／暖預填 ms | 簡體字次數 | 通過 /14 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| JJchih oQ4e | IncoAI | 66.65 | 160.36 | 17.5% | 55.8% | 12090 / 82 | 1 | 11 |
| JJchih oQ4e | RadixArk | 68.57 | 154.89 | 23.9% | 61.6% | 12135 / 82 | 8 | 11 |
| JJchih oQ4e | Avran | 66.74 | 164.88 | 16.7% | 56.0% | 12092 / 83 | 3 | 11 |
| Unsloth UD-Q4_K_M | IncoAI | 65.43 | 152.49 | 17.8% | 56.4% | 12090 / 86 | 4 | 10 |
| Unsloth UD-Q4_K_M | RadixArk | 62.75 | 148.14 | 16.9% | 57.8% | 12224 / 86 | 3 | 10 |
| Unsloth UD-Q4_K_M | Avran | 66.33 | 153.17 | 19.4% | 57.0% | 12407 / 86 | 2 | 10 |
| Jundot oQ4h-mtp | IncoAI | 57.90 | 122.85 | 27.1% | 57.6% | 13507 / 98 | 4 | 11 |
| Jundot oQ4h-mtp | RadixArk | 57.81 | 123.74 | 27.1% | 59.7% | 13486 / 98 | 5 | 11 |
| Jundot oQ4h-mtp | Avran | 59.41 | 116.05 | 29.8% | 61.2% | 13582 / 98 | 3 | 11 |

長文每組冷、暖各一次，暖讀均重用 10,400 tokens，表列 `prompt` 耗時，不含生成。服務回報的記憶體峰值約為 JJchih 23.03、Jundot 23.06、Unsloth 24.91 GiB，並非整機占用。中文 75、Python 165 tok/s 與冷預填 11 秒均未達標，暖預填均在 100 ms 內。不可用峰值代替中位數。

## 品質與限制

每組另有 14 筆：台灣用語與事實 5 題、Bot 系統提示 5 題、JSON、工具呼叫及兩次檢索。九組都通過後四項。兩種提示都曾照抄引述外的「公交車」；在地知識複合題有用語或高鐵年份、車站錯誤，提供來源後才穩定。Unsloth 把物理「質量」換成「重量」；翻譯的「擷取畫面」視為合理用語，已修正自動誤扣。

簡體字欄只計五篇中文速度樣本中可編為 GB2312、不可編為 Big5 的漢字出現次數，屬篩查線索，不代表完整錯字率。`zhTW` 附帶控制資產不等於 Splash 自動啟用遮罩。各組只跑一次完整題組，無法從小幅差異推論因果。勿把不同引擎版本的[舊六位元測試](../sources/research/qwen4-splash177-dflash2-6bit-m4pro.md)併入本表。

## 量測資料

[216 筆輸出與計數器](../sources/research/weights-drafts-20261226.json)的 `models` 含完整版本雜湊；`runs` 鍵依序為主權重 jj／gg／hq（JJchih／Unsloth／Jundot）與草稿 i／r／a（IncoAI／RadixArk／Avran）。原檔未保存全部提示及服務峰值日誌，可重算表內速度與分數，不是完整重跑套件。正式派工與文案快取另見 [Muse 知識庫](https://github.com/colaman7014/muse-knowledge-base/blob/main/notes/splash-qwen4-omp.md)。
