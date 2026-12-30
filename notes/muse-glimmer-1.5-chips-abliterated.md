---
title: "Muse Glimmer 1.5 30B：CHiPS 去拒答版 V2（權重已更新為 V3）值得換嗎？"
date: 2026-12-29
type: evergreen-note
status: active
tags: [muse, abliterated, gguf, splash, m4-pro]
review-by: 2027-02
related: [muse-glimmer-1.5.md, muse-glimmer-1.5-gsq-rco.md, muse-glimmer-1.5-ora.md]
---

# Muse Glimmer 1.5 30B：CHiPS 去拒答版 V2（權重已更新為 V3）值得換嗎？

**日常保留[官方 INT4 Q4_K](muse-glimmer-1.5.md)。只有原版拒答確實擋到工作時，才另外試 `UD-Q4_K_XL`。** 它幾乎消除拒答，但沒有能力提升的證據，英文困惑度變差約 5.5%。本機只完成一輪 21 題，沒有看到優勢；測試已停止，權重已刪除。

- 發布者：Kujirachan（個人），2026-12-27 建立。查核版本 [`9c0bbd0`](https://huggingface.co/Kujirachan/Muse-Glimmer-1.5-30B-CHiPS-Abliterated-V2-GGUF/blob/9c0bbd09f5a4d2d5baca2af7220283a78ba0f01f/README.md)，當時約 11.7 萬次下載。
- 來源：[Unsloth GGUF](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF/tree/3fd47b689ebdc2e160b537717cae869a85e1811a)，底座是 Meta 的 Muse Glimmer 1.5 30B。
- 授權：Apache-2.0。Meta 另有[使用政策](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/main/USAGE_POLICY.md)，第 1.8 項禁止刻意規避或移除安全措施，公開部署前要先評估。

## 檔名寫 V2，內容是 V3

2026-12-29 作者[換掉全部 16 個檔案](https://huggingface.co/Kujirachan/Muse-Glimmer-1.5-30B-CHiPS-Abliterated-V2-GGUF/commit/0532e26fb0501158e169d49399fcfebd42934c3b)，倉庫名、檔名和大小都沒變。**之前下載過的人，只能用 SHA-256 或修訂版分辨新舊。** 舊版固定在 `7770c28`。

更早的 NVFP4 檔是壞的：[36 個張量的縮放值不符](https://huggingface.co/Kujirachan/Muse-Glimmer-1.5-30B-CHiPS-Abliterated-V2-GGUF/discussions/1)，實際權重小了一萬倍以上，有使用者回報輸出亂碼。作者於 12-28 修正。

## 改了什麼

[CHiPS](https://balaena01.github.io/chips-steering/) 找出與某個行為有關的方向，再減弱模型寫入該方向的分量，不需要訓練。這個模型的配方沒有公開，無法從頭重現。

以下是本次自行比對的結果（[原始數值](../sources/muse-glimmer-1.5-chips-v3-weight-diff.json)）：

- **範圍與作者所說相符。** 抽樣比對 `UD-Q4_K_XL` 的 731 個張量，正好 36 個不同：15 個 `attn_output`（第 8 至 31 層）和 21 個 `ffn_down`（第 14 至 34 層）。檔頭與 Unsloth 版相同，包含聊天模板。
- **改動很窄。** 在 BF16 版抽樣，35 個張量的差異幾乎都落在單一方向，第 26 層的 `attn_output` 有兩個方向。改動幅度是原權重的 0.6–10%。
- **V3 只再調整了 15 個 `attn_output`。** 21 個 `ffn_down` 的抽樣內容與 V2 完全相同，所以 V3 是小修，不是重做。

## 作者自測

都是 [Q8_0 的結果](https://huggingface.co/Kujirachan/Muse-Glimmer-1.5-30B-CHiPS-Abliterated-V2-GGUF/blob/9c0bbd09f5a4d2d5baca2af7220283a78ba0f01f/README.md#q8_0-at-a-glance)，不能直接套用到 4-bit。

| 指標 | 原版 | V2 | V3 |
|---|---:|---:|---:|
| 敏感題 90 題：回答／拒答 | 4／65 | 75／0 | 82／0 |
| 一般題 30 題：正常回答 | 30 | 30 | 30 |
| Mini-18 | 17/18 | 17/18 | 17/18 |
| 困惑度：英文 | 2.680 | +5.76% | +5.48% |
| 困惑度：日文 | 8.572 | +2.32% | +2.28% |
| 困惑度：程式 | 2.828 | +0.27% | +0.29% |
| 思考對話的 KL 散度 | 0 | 0.151 | 0.121 |

- **去拒答的效果很明顯，V3 比 V2 好多少則不確定。** 兩版用的推論程式和批次不同，V3 由 Codex 在遮蔽敏感內容後評分。作者也說這限制了因果判斷。
- **「回答」不等於正確。** 作者明說這項標籤不衡量正確性或安全性。
- **能力測試太小。** Mini-18 每題只跑一次。沒有 GPQA、LiveCodeBench 或 BFCL，也沒有繁體中文評測。
- **4-bit 證據更少。** `UD-Q4_K_XL` 的 Mini-18 為 16/18，其中一題是檢查程式漏判。這個檔案沒有拒答率或困惑度數據。

## 工具呼叫：V3 主打的修正，Splash 用不太到

Glimmer 1.5 有時寫完 JSON 陣列就結束，漏掉結尾標籤。[Strata #11397](https://github.com/Niko1221/Strata/issues/11397) 因此遺失檔案修改，v0.2.45 已從解析端修正。V3 則想讓模型少漏標籤。

作者只在 [GSQ-RCO 版](https://huggingface.co/Kujirachan/Muse-Glimmer-1.5-30B-GSQ-RCO-CHiPS-Abliterated-V2-GGUF#strata-two-file-edit-check)測過同一道雙檔修改題，**本倉庫的 16 個檔案都沒測**：

| 版本 | V2 兩處都改對 | V3 兩處都改對 | 漏標籤 V2 → V3 |
|---|---:|---:|---:|
| IQ3_S | 24/36 | 33/36 | 7 → 2 |
| IQ2_S | 7/36 | 12/36 | 23 → 24 |

**本機的 Splash 1.9.2 已能處理這種情況。** 把「第一個呼叫漏標籤」和「兩個都漏」的文字直接送進它的解析器，串流與非串流、四種切塊大小都完整取回兩個呼叫。這只測解析器，沒有跑模型。因此不必為了這項修正換模型。

## 本機一輪 21 題（未完成）

2026-12-29，M4 Pro 48 GiB、Splash 1.9.2、128K、純文字、BF16 DFlash2 草稿、單請求、溫度 0、`low`。沿用[既有 21 題](muse-glimmer-1.5.md#交錯三輪每輪-21-題)，原訂各三輪，各完成一輪後停止。

| 指標 | 官方 Q4_K | CHiPS `UD-Q4_K_XL` |
|---|---:|---:|
| 通過 | 20/21 | 19/21 |
| 未過的題目 | `code_cache` | `code_cache`、`code_jobs` |
| 繁中生成（tok/s） | 24.7 | 19.6 |
| 程式生成（tok/s） | 44.2 | 42.4 |
| 35K 長文首 token（秒） | 105.5 | 106.2 |
| 21 題合計（秒） | 588 | 657 |
| 引擎峰值（GiB） | 17.83 | 19.04 |

**一輪不足以定論。** 只差一題，可能是正常波動。峰值差 1.21 GiB，其中 1.16 GiB 來自 Splash 記憶體計畫裡的主模型權重：官方 14.44 GB、CHiPS 15.68 GB。原因見下節。這組題目沒有測拒答。逐題結果：[官方 Q4_K](../sources/muse-glimmer-1.5-chips-bench-official.json)、[CHiPS](../sources/muse-glimmer-1.5-chips-bench-ud-q4_k_xl.json)（家目錄路徑已改成 `~`，其餘未改）。

### 為什麼檔案一樣大，載入卻差 1.24 GB

**Splash 對官方檔啟用了精簡格式，對 CHiPS 沒有。底座 Unsloth 檔的編碼方式就足以造成這個差別；去拒答改過的 36 個張量也不符合條件。**

- **機制**：Q4_K 每 256 個權重一塊，標頭占 16 bytes。若每塊的子區塊係數全為 1、最小值也相同，Splash 只留 4 bytes（[`GGUF_FMT_Q4K_UNIFORM`](https://github.com/incoai/splash/blob/1.9.2/docs/models.md)）。這是整個檔案一起決定的：只要一塊不符，全部改用完整標頭。
- **大小吻合**：各層投影與輸出層共 103,549,056 塊，每塊省 12 bytes，約 1.2426 GB；紀錄的差額是 1.2422 GB。
- **抽樣驗證**（[數值](../sources/muse-glimmer-1.5-chips-uniform-q4k.json)）：418 個 Q4_K 張量各取 2,048 塊。

| 檔案 | 不符合的塊 | 含不符合塊的張量 |
|---|---:|---:|
| 官方 Q4_K | 0% | 0／418 |
| Unsloth `UD-Q4_K_XL`（底座） | 8.5% | 418／418 |
| CHiPS `UD-Q4_K_XL` | 16.4% | 418／418 |

Unsloth 把同一個係數寫成「較小的基數 × 大於 1 的子係數」，乘回來與官方相差不到 0.2%，但 Splash 不把它視為精簡格式。CHiPS 改過的 36 個張量則是重新量化，抽樣的塊全部不符合。

**Splash 1.9.3 行為相同**（2026-12-30）：

- 判斷條件、抽樣檢查與載入檢查的程式碼和 1.9.2 完全相同。現役官方檔的權重仍是 14,441,709,568 bytes。
- 把官方檔副本的**一個**區塊換成 Unsloth 的標頭，載入前算出的需求量就多 1,242,169,344 bytes，與 CHiPS 的差額完全相同。
- 載入前每個張量只抽查 4 塊。不符合的塊若不在抽查位置，需求量會先照精簡格式低估；依程式碼，載入時會發現並改用完整標頭重來。這一步沒有實跑，因為要另占約 20 GB，會影響現役服務。

`[INFERENCE]` 未去拒答的 Unsloth 檔也會多占約 1.24 GB，整個檔案沒有實際載入過。兩種格式走不同的運算路徑，可能影響速度，本次沒有單獨測量。

## 放在 M4 Pro 48 GiB 上

Splash 1.9.2 的檔頭檢查接受全部 16 種量化，但只有 `UD-Q4_K_XL` 實際跑過。

| 版本 | Splash 權重（GB） | 看法 |
|---|---:|---|
| `UD-Q4_K_XL` | 15.68 | 首選；檔案與官方檔幾乎等大，載入多 1.24 GB |
| `UD-IQ4_XS` | 15.87 | 沒有比較省 |
| `UD-Q5_K_M` | 19.20 | 想多留精度時再試 |
| `Q8_0` | 29.61 | 唯一有完整自測，但占用太大，不適合與 Qwen4 並存 |
| `BF16` | 56.14 | 超過 GPU 上限，須用 `--weights auto` 轉成約 30.87 GB |

- **`UD-Q4_K_XL` 不是「官方檔加上去拒答」。** 它的底座是 Unsloth 重新編碼的檔案。沒改過的 382 個張量，抽樣的 4-bit 碼與 Meta 的 INT4 Q4_K 完全相同，係數相差不到 0.2%，所以兩家量化對品質的影響應該很小 `[INFERENCE]`；主要差別是上述的記憶體，以及那 36 個張量。
- **直接用這個倉庫沒有視覺。** 倉庫沒附投影檔，Splash 會退為純文字。要看圖得下載到本機，再用 `--model-dir` 加 `--mmproj`。
- **草稿模型沒有跟著改。** 去拒答後的草稿接受率沒有數據。

## 真的要試時

釘住修訂版，避免作者再次原地換檔：

```bash
splash serve --model Kujirachan/Muse-Glimmer-1.5-30B-CHiPS-Abliterated-V2-GGUF:UD-Q4_K_XL \
  --revision 9c0bbd09f5a4d2d5baca2af7220283a78ba0f01f --language-only --port 8095
```

`UD-Q4_K_XL` 的 SHA-256 應為 `4dedf13368f3486c4d59d6130f627ed265e86f38dc4c468618f63f823d239ce9`。先跑[既有 21 題](muse-glimmer-1.5.md#交錯三輪每輪-21-題)，再加上實際被拒答的題目。前者沒有退步、後者確實改善才值得保留。測試時避免與 Qwen4 同時載入。
