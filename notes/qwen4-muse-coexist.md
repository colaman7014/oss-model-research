---
title: "Qwen4-35B-A3B 與 Muse Glimmer 1.5：48 GB Mac 同時常駐"
date: 2026-12-23
type: evergreen-note
status: active
tags: [qwen4, muse, splash, apple-silicon, memory]
related: [muse-glimmer-1.5.md, qwen4-splash-192k.md, ../../muse-knowledge-base/notes/splash-qwen4-omp.md]
---

# Qwen4-35B-A3B 與 Muse Glimmer 1.5：48 GB Mac 同時常駐

**可以同時常駐並平行回答，兩份權重都不用換。** 做法是讓 Qwen4 的專家從 SSD 串流，只留 8 GiB 專家池，並關閉 Muse 的視覺。M4 Pro 48 GiB 實測兩引擎合計最多 32.28 GiB，998 次取樣的記憶體壓力全為正常，無 swap-out。代價是 Qwen4 寫程式從 148 降到 55 tok/s，Muse 單獨回答時不變慢。

啟動腳本：[splash-coexist.sh](../scripts/splash-coexist.sh)。尚未取代現役 LaunchAgent。

## 為什麼原本放不下

Splash [每個服務都當自己獨占整台 Mac 來規劃記憶體](https://github.com/incoai/splash/blob/1.9.1/docs/server.md#memory-and-context)。現役設定下 Qwen4 至少要 23.2 GiB、Muse 至少要 20.0 GiB，合計超過 GPU 建議工作集 37.4 GiB，所以前端切換模型時會先釋放另一邊。

Muse 是稠密模型，每個 token 都要讀全部權重，不能串流。Qwen4 是 MoE，檔案中 17.3 GiB 是專家，可以用 [`--expert-memory`](https://github.com/incoai/splash/blob/1.9.1/docs/server.md#streamed-experts) 只留一部分在記憶體。因此該縮的是 Qwen4。官方文件載明串流與整份載入的專家運算輸出逐位元相同；這次未另做品質評測。

## 實測

2026-12-23，Splash 1.9.1，溫度 0、`low`、無快取命中。程式與繁中各兩次取平均，「並行」是兩模型同時寫程式。[完整數據](../sources/qwen4-muse-coexist-benchmark.json)。

| 配置 | 合計峰值 GiB | Qwen4 程式 | Qwen4 繁中 | Qwen4 並行 | Muse 程式 | Muse 並行 | 壓力警告 | swap-out |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen4 單獨、專家全載 | 22.38 | 147.6 | 84.2 | — | — | — | 0% | 0 |
| **專家池 8 GiB，Muse 純文字** | 32.28 | 54.6 | 44.1 | 49.0 | 55.8 | 32.3 | 0% | 0 |
| 專家池 10 GiB，Muse 純文字 | 34.27 | 70.7 | 54.2 | 58.0 | 55.8 | 37.0 | 99.8% | 0 |
| 專家池 12 GiB，Muse 純文字、關 ANE | 34.43 | 89.4 | 60.7 | 77.2 | 55.8 | 44.5 | 100% | 382 MiB |
| 專家池 8 GiB，Muse 含視覺 | 32.75 | 54.5 | 44.7 | 44.8 | 56.4 | 30.8 | 54% | 230 MiB |

速度單位為 tok/s。所有配置都沒有釋放權重或到達 critical。

- **長文同時跑也撐得住。** 8 與 10 GiB 兩組都同時送 Qwen4 101,389 tokens、Muse 27,168 tokens，檢索皆正確；8 GiB 組首 token 分別為 217 秒與 165 秒。Qwen4 視窗維持 192K，Muse 32K。
- **不要關 Muse 的 Neural Engine。** `--disable-ane` 省 0.8 GiB，但 9,168 tokens 提示的首 token 從 27 秒變成 80 秒。
- **Muse 的 `--max-memory` 給 19G。** 18.5G 也能啟動，但同一提示要 33 秒；17.7G 直接拒絕啟動。
- **`--expert-file-cache on` 沒有幫助。** 8 GiB 專家池下，Qwen4 程式 49.6 對 54.6 tok/s。

壓力受其他程式影響：另一次 8 GiB、Muse 純文字的測試有 64% 取樣為警告，但無 swap-out。開大型 IDE 或虛擬機時沒有保證；這裡也沒有測整天連續使用。

## 使用

先確認兩端沒有工作。下列指令會中斷正在使用 `:8080`、`:8081` 的程式；連接埠和模型名稱沿用原設定，用戶端不必改。

```bash
launchctl bootout "gui/$(id -u)/local.splash-qwen4-uncensored"
~/repos/oss-model-research/scripts/splash-coexist.sh
```

還原：Ctrl+C 結束腳本，再執行 `launchctl bootstrap "gui/$(id -u)" ~/Library/LaunchAgents/local.splash-qwen4-uncensored.plist`。

- 與現役的差異：Muse 不收圖片（改交 Qwen4）；Qwen4 並行上限從 4 降為 2；不再需要切換前端。
- `EXPERT_MEMORY=10` 換取 Qwen4 約 30% 的速度，但 macOS 幾乎全程處於警告。
- 閒置 10 分鐘仍會釋放權重，下次請求約需 5–8 秒恢復。要一直占用記憶體，設 `IDLE_RELEASE=off`。

## 其他解法

| 做法 | 判斷 |
|---|---|
| 沿用現役切換前端 | 兩邊都全速，但不能同時回答，每次切換約 7.5 秒。Qwen4 速度最重要時選這個；[omp 以 Qwen4 主控、Muse 當 subagent](https://github.com/colaman7014/muse-knowledge-base/blob/main/notes/splash-qwen4-omp.md#qwen4-主控muse-當-subagent) 即走此路。 |
| 調高 `iogpu.wired_limit_mb` | 不建議。上限不是瓶頸，32 GiB 已在 37.4 GiB 內；調高只會壓縮其他程式的空間。 |
| Muse 換 [Unsloth UD-IQ3_XXS](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF) | 省 2.4 GiB，[與 BF16 首選 token 一致率 92.35%](https://github.com/lifeidle/muse-glimmer-1.5-30b-benchmarks)。會犧牲偏好的那個模型，未測。 |
| Muse 換 [GSQ-RCO IQ3_XXS](muse-glimmer-1.5-gsq-rco.md) | 不建議。省約 2.4 GiB，但繁中生成慢 35%，較難程式題 13/15 掉到 9/15。未測同時常駐。 |
| Muse 換三值量化 | 不可用，[同題 68/68 掉到 35/68](muse-glimmer-1.5-ternary.md)。 |
| Qwen4 換較小量化 | 同樣 8 GiB 能留住更多專家，應會加速，但要重新驗證繁中品質，未測。[24 GB M5 的數據](https://github.com/incoai/splash/issues/1057)：IQ2_M 留住 74%、平均 68.7 tok/s，Q4_K_XL 為 41%、42.0 tok/s。 |

## 若要保留 Qwen4 全速，誰能取代 Muse

Qwen4 全載約 22.4 GiB，要維持合計約 32 GiB，另一個模型連同草稿與工作記憶體只剩約 10 GiB。以下都在 [Splash 1.9.1 建議清單](https://github.com/incoai/splash/blob/1.9.1/install/suggested-models.tsv)中，**只依檔案大小推估，未在本機執行**。

| 模型 | 主檔 GiB | 推估 |
|---|---:|---|
| [Ternary-Bonsai-2.5-27B PQ2_0](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) | 6.76 | 最可能放得下 |
| [Inkling-2-Mini UD-Q2_K_XL](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF) | 8.51 | 勉強；MoE，可再串流專家 |
| [Qwen3.8-27B UD-IQ3_XXS](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF) | 10.18 | 稠密，加上草稿會超過 |
| [Qwen3.6-35B-A3B UD-Q2_K_XL](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF) | 11.45 | 需串流專家；與 Qwen4 定位重疊 |
| Muse Glimmer 1.5 INT4 Q4_K | 14.61 | 需讓 Qwen4 串流，即本篇做法 |
