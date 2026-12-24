---
title: "Neutrino-2 26B：4.8 GB 是真的，精度與速度仍待獨立驗證"
date: 2026-12-25
type: reference-data
status: active
tags: [neutrino-2, inkling-2-mini, quantization, apple-silicon]
review-by: 2027-01
related: [swift-qwen4-35b-a3b.md, loyal-puli-30b.md, qwen4-muse-coexist.md]
---

# Neutrino-2 26B：4.8 GB 是真的，精度與速度仍待獨立驗證

**M4 Pro 48 GiB 暫時不換，主力留 Qwen4。** 權重可以下載，體積屬實；但精度與速度全是 Fermion 自測，查核時未找到獨立複測，本機也未實跑。它最大的優勢是省記憶體，對已放得下 Qwen4 的機器幫助有限。

## 基本資料

- 發布者：Fermion Research；2026-12-23 發布。[官方文章](https://www.fermionresearch.com/research/neutrino-2/)、[模型卡](https://huggingface.co/FermionResearch/Neutrino-2)
- 基底：Thinking Machines 的 [Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini)（Apache-2.0），looped MoE，總參數 26.4B、每 token 啟用約 3.4B。
- 權重：Mac 版 4.84 GB、NVIDIA 版 4.80 GB，草稿模型另計 131 MB。壓縮方法[未公開](https://sysnote.net/news/fermion-research-compresses-inkling-2-mini-to-4-8-gb-in-fermionresearch-neutrino)。
- 授權：Fermion Community License 1.1，不是一般開源授權。個人與研究免費；公司年營收與募資都低於 100 萬美元才免費，且須登記；超過需商業授權。

## 官方說法查核

| 官方說法 | 判定 | 實際情況 |
|---|---|---|
| 縮小 11 倍 | ⚠ 基準有利 | 相對 52.14 GB 的 16-bit 權重；相對 19.53 GB 官方版是 4.07 倍 |
| 保留 98.8% 精度 | ⚠ 自測，平均掩蓋落差 | 九項平均 86.97% 對 88.01%；GPQA-Diamond 85.61% → 78.79%，IFEval 92.98% → 89.65% |
| 平均勝 Qwen4-35B-A3B | ⚠ 自測，差距小 | 87.0% 對 86.4%；GPQA-Diamond 則是 78.8% 輸 87.1% |
| 16 GB MacBook Air 102.1 tok/s | ⚠ 最佳情境 | M5、結構化輸出、加草稿模型；數學 80.5，不加草稿模型 44.4，純 CPU 17.3 |
| 131K context 只要 6.3 GB | ⚠ 自測 | Fermion-KV compact 模式；6/6 needle 是檢索，不代表長文推理品質 |

## 使用限制

- **預設值不等於跑分設定：**跑分的思考預算是 30,000 tokens；預設 `medium` 上限 4,096，`high` 上限 12,288。
- **長 context 會失去草稿加速：**超過 32,768 tokens 後草稿模型自動停用。
- **綁定自家 runtime：**需用 `fermion-research`，核心與 Fermion-KV 是編譯好的 binary；查核時沒有官方 GGUF 或 MLX 版。Mac 需 macOS 26 以上。
- **未見視覺支援：**基底支援圖片，Neutrino-2 只標示文字生成，sysnote 查 `config.json` 也沒有視覺設定。
- **M4 Pro 沒有官方數字：**Metal kernel 依賴 M5 的 GPU Neural Accelerators，不能把 M5 Air 的速度直接套用。

## 本機要不要試

- 現役 Qwen4 在 Splash 的程式生成約 148 tok/s，見 [Qwen4 與 Glimmer 1.5 同時常駐](qwen4-muse-coexist.md)。
- 較合理的用途是 16 GB 筆電，或在 48 GB 上與其他大模型同時常駐的純文字助手。
- 要試就用獨立 venv 與 port，以繁中、工具呼叫、多檔除錯題對 Qwen4，比完成率、總時間與記憶體，不只比 tok/s。

## 重審觀測點

- 第三方複測九項跑分，尤其是預設思考預算下的成績。
- M4 Pro 的速度與記憶體實測。
- 官方 GGUF／MLX 支援，以及 Fermion-KV 是否如期開源。
