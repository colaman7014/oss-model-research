# GSQ-RCO 有「uncensored」版嗎？Qwen4-35B-A3B GGUF 查證

**有。** SC117、Abiray、tanarchy 都發布了把行為修改寫入 GGUF 權重的社群版；**alesha-pro 的同名套件則是原版 GSQ-RCO 主權重加獨立的執行期控制向量**。GSQ-RCO 本身是按張量分配位寬的量化方法，不是行為修改。大小取自 Hugging Face（HF）清單，GB 為十進位；檔案合計不是執行記憶體。

## M4 Pro 48 GiB 實測：Abiray IQ3_XXS + Q8_0

主檔 `Qwen4-35B-A3B-Uncensored-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf` 與 `ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf` 為 [Abiray 固定版][ab-hf] `b2c89d1`，合計 38.10 GB。兩個完整檔的 SHA-256 均與 HF 一致；第二片以同前綴的 `00002-of-00002.gguf` 連結，未重轉權重，沒有下載 projector。

| 引擎 | 同一份 Abiray 檔案的結果 |
| --- | --- |
| **Strata 0.2.29／Metal 0.1.77** | 官方套件 SHA-256 及 Mac 簽章通過。讀主 GGUF 的 40 層 expert 形狀與 gate/up、down 類型，逐組傳給原生 [`--expert-support`](https://github.com/Niko1221/Strata/blob/v0.2.29/engine/src/program/generate.cpp#L3883-L3899)。`blk.1`、`2`、`3`、`35`、`37` 均回 `unsupported`（退出碼 3）。這是引擎能力檢查，不是執行生成；沒有換量化或打包轉成其他 expert 格式。 |
| **Splash 1.7.8 + RadixArk DFlash2** | 成功載入並完成下列推論。16K 上限、單併發、文字模式、INT8 KV、thinking 關、`temperature=0`；21.76 GB 的 Q8_0 PLE 留在 SSD 串流。代碼／長文測速每題三次、256 tokens，分開 cache salt，日誌確認六次都是 0 cached tokens。 |

| Splash 指標 | 結果 |
| --- | ---: |
| Python 程式碼，中位 decode | 144.42 tok/s |
| 繁中文章，中位 decode | 58.76 tok/s |
| 程式碼／文章 DFlash2 tokens per cycle | 4.5–4.9／1.4–1.6 |
| 天氣換匯工具回填／`tool_choice=none` | 3/3／3/3 |
| 獨立嚴格 JSON Schema 收據（含串流） | 3/3 |
| 冷帳冊擷取 | 8,187 輸入 tokens、10.68 秒，值正確 |

沒有重現文章的 1.27×。該數字是 [Strata 0.2.29 發行表](https://github.com/Niko1221/Strata/releases/tag/v0.2.29) 的 **RTX 5080＋ISTA 原版 GSQ-RCO IQ2_S**，比較舊版 MTP 與 DFlash2；不是這份 Abiray IQ3_XXS，也不是 Mac。該版雖追加 macOS 套件，仍不在 Mac 端提供 GSQ-RCO 和正式 DFlash2 選項。Splash 數字不是 Strata MTP／DFlash2 的倍數，沒有用別的量化充當對照。

測試只在 `:18087` 啟動，期間停止現用 Splash，測後恢復並實測 `:8080` 的 `qwen4`；未更動 Agent 路由。依使用者決定保留 JJchih，移除這次下載的 Abiray 權重、隔離的 Strata 引擎與測試產物。

## Splash 1.7.8：選哪一份

- **最省事：Abiray `IQ3_XXS@b2c89d1`。** 主檔確實含修改後的權重，而且同倉附完整的第二片與選配 vision projector。Splash 1.7.8 的 [`shared_table`](https://github.com/incoai/splash/blob/1.7.8/install/upstream.py#L116-L140) 適用於任何使用相同佈局的倉庫：當主檔缺且只缺最後一片，`ngram/` 中有唯一 `*-Q8_0.gguf` 就優先選它。Abiray `IQ3_XXS` 按該規則為 16.34 + 21.76 = **38.10 GB**，不含 projector、草稿和快取。若特意要用較小的 `IQ4_NL`，本機配成同名的 `-00002-of-00002.gguf`，或讓 `IQ4_NL` 成為測試目錄的 `ngram/` 下唯一 GGUF；兩片共 **27.86 GB**。[Splash 1.7.8 發行說明](https://github.com/incoai/splash/releases/tag/1.7.8) · [本地 GGUF 規則](https://github.com/incoai/splash/blob/1.7.8/docs/models.md#local-model-files)
- **最接近原版張量格式：SC117 `IQ3_XXS@4c39dde`。** 薄包只有第一片，Splash 不會跨倉補第二片。配上 ISTA 的 `ngram-Q8_0.gguf` 並放成同前綴的 split shard 2，再走 `--model-dir`；兩片 **37.30 GB**，先用文字模式免找 projector。
- **檔頭交叉驗證。** 以受限 HTTP Range 只讀固定 revisions 的 GGUF 檔頭，不下載完整權重。兩款 `IQ3_XXS` 的 911 個 tensor 名稱與形狀都和 ISTA `IQ3_XXS@5ad37d0` 相同、含 30 個第 40 區塊的 MTP tensors；SC117 連 types 都相同，Abiray 只有 26 個 `ffn_down_exps.weight` 的 types 不同（改為 Splash 列出的 `IQ4_XS`）。Abiray 的兩個 PLE 都是 `split.no=1, split.count=2`，`per_layer_token_embd.weight` 為 `[128, 160003584]`；其 Q8_0 的 HF LFS SHA-256 也與 ISTA 一致。這支持**格式相容候選**，不代表已通過 Splash native loader 或在本機推論。([GGUF 各張量的支援類型](https://github.com/incoai/splash/blob/1.7.8/docs/models.md#gguf-targets))
- **不要把 alesha-pro 當成直接可用的無審查包。** 其主 GGUF 可按基礎 Qwen4 格式評估，但作者的行為測試依賴 Strata 執行期向量；Splash 1.7.8 沒有文件化的相容載入路徑。另不要把 `.pack` 或內建 MTP 當成 Splash 草稿；Qwen4 使用現有的 [RadixArk DFlash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2)，由 [Splash Qwen4 整合](https://github.com/incoai/splash/releases/tag/1.7.6)列明。

其他候選仍只做文件與檔頭查證。若後續試載，可分時以文字 8K／單併發起步並保留 [PLE SSD 串流](https://github.com/incoai/splash/blob/1.7.8/docs/server.md#ple-table-streaming)；不要把檔案大小、CUDA VRAM 或上游原版 GSQ 數字當成 Mac 實測。

## Qwen4 權重已修改：先看 SC117，次選 Abiray

### SC117 · 建議優先比對 `IQ3_XXS`

[模型卡][sc-card] · [HF 檔案清單][sc-hf] · [`SHA256SUMS.txt`][sc-sha] · [作者驗證紀錄][sc-audit]。Revision `4c39dde13d1b3a25f31e68e5464f377631d808e3`（Apache-2.0）。作者重編碼 78/911 個張量，維持上游各張量原本的 RCO **格式**與檔案大小；其餘 833 個張量按作者稽核與上游逐位元相同。這不表示該 78 個張量重新跑過 GSQ 最佳化。

| 主檔（shard 1） | 精確大小（bytes） |
|---|---:|
| `Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-abliterated-00001-of-00002.gguf` | 15,537,914,144 |
| `Qwen4-35B-A3B-GSQ-RCO-IQ2_S-abliterated-00001-of-00002.gguf` | 13,386,391,840 |

- **PLE／shard 2**：SC117 未重複上傳。配 [ISTA-DASLab 原版][ista-card] 的 `ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf`（21,760,487,616 bytes；`IQ3_XXS` 兩檔共 **37.30 GB**）；ISTA 也有 BF16（40,960,917,696 bytes）。SC117 的 5 領域評估用 Q8_0。作者另在 llama.cpp 驗證過同作者 UD-GGUF 套件的 `IQ4_NL` PLE，但這不是 Splash 驗證。[ISTA 檔案清單][ista-hf]
- **MTP／視覺**：這個 revision 的兩個主檔都已同步 [Qwen 12/07 MTP 更新][qwen-mtp]，作者確認與上游 30/30 個 MTP 張量相同。主檔內建約 0.49 GB 的 MTP，不是 DFlash 2。SC117 的 GSQ-RCO repo **沒有** vision projector；[ISTA 原版][ista-hf] 提供 `mmproj-Qwen4-35B-A3B-BF16.gguf`（902,822,048 bytes），是否能搭配仍看引擎。
- **驗證範圍**：作者在 llama.cpp／RTX 4080 SUPER 報告 `IQ3_XXS` 的 5 領域平均 KLD `0.058271`，10 題能力測試 `9/10`（原版同為 `9/10`），MTP 草稿接受率 `44.61%`。**沒對這兩個 GSQ-RCO 檔重做完整拒答評測**；卡片引用的 100 題結果來自另一個 UD-GGUF 版本，不能轉用。[模型卡][sc-card]

### Abiray · 同一 repo 具備兩種 PLE 與視覺檔

[模型卡][ab-card] · [HF 檔案清單][ab-hf] · [提交歷史][ab-history]。Revision `b2c89d159ad8c9b0a93b8b33866d821332442d23`（Apache-2.0）。從 ISTA 的 GSQ-RCO 主檔出發，合入 [OpenUncensored][ou] 的權重差分；作者稱 833/911 個張量逐位元保留。部分修改張量以標準 imatrix 重新量化，未經 GSQ 重跑，部分專家權重格式也與原版不同，因此主檔較大。

| repo 內路徑 | 精確大小（bytes） |
|---|---:|
| `Qwen4-35B-A3B-Uncensored-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf` | 16,343,220,576 |
| `Qwen4-35B-A3B-Uncensored-GSQ-RCO-IQ3_S-00001-of-00002.gguf` | 17,335,370,080 |
| `Qwen4-35B-A3B-Uncensored-GSQ-RCO-Q2_K_XL-00001-of-00002.gguf` | 15,389,868,384 |
| `Qwen4-35B-A3B-Uncensored-GSQ-RCO-IQ2_S-00001-of-00002.gguf` | 13,814,210,912 |
| `ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf` | 21,760,487,616 |
| `ngram/Qwen4-35B-A3B-ngram-IQ4_NL.gguf` | 11,520,258,272 |
| `mmproj-Qwen4-35B-A3B-Uncensored-BF16.gguf` | 902,822,656 |

- **PLE／視覺**：`IQ3_XXS` 加作者首推的 Q8_0 共 **38.10 GB**；用同 repo 的 `IQ4_NL` 共 **27.86 GB**（均不含選配視覺檔）。HF 顯示其 Q8_0 與 ISTA 上游的 SHA-256 相同；其 `IQ4_NL` 與 alesha-pro 的同名檔 SHA-256 不同，不能當成同一份發布物。[HF 檔案清單][ab-hf]
- **MTP**：作者稱保留上游內建的 Q4_K `blk.40.*`（約 0.49 GB）。此 revision 的最後一次權重上傳早於 Qwen 12/07 MTP 更新，**未見同步新版的證據**。[提交歷史][ab-history] · [Qwen 更新][qwen-mtp]
- **驗證範圍**：作者以 llama-perplexity／WikiText-2（8 chunks、512 context）量到 `IQ3_XXS` 配 Q8_0 的 PPL `7.1134`，配較小 `IQ4_NL` 為 `7.1987`。行為測試為作者手動觀察，沒有正式 100 題自動拒答評測；BF16 來源模型的拒答分數不是這個 GGUF 的分數。[模型卡][ab-card]

### tanarchy · 另一個實際改權重的同型號版本

[模型卡][tan-card] · [HF 檔案清單][tan-hf]。Revision `26df5ebf9e55cadc171426085f9344b3d7e6939d`（Apache-2.0）。作者稱改了 54/911 個張量（含 12/08 的多語輸出修正），保留 routed experts，主檔與 ISTA 對應量化等大。檔名格式為 `Qwen4-35B-A3B-Uncensored-GSQ-RCO-<量化>-00001-of-00002.gguf`；`IQ2_S`／`Q2_K_XL`／`IQ3_XXS`／`IQ3_S` 分別為 `13,386,391,840`／`14,462,927,136`／`15,537,914,144`／`16,613,949,728` bytes。PLE、視覺皆外配 ISTA 檔案，內建 MTP 據作者已同步 12/07。作者對 `IQ3_XXS` 報告 100 題測試拒答 `6/100`（原版 `76/100`）、MMLU `80.70%`（原版 `81.14%`）；使用自家評估方法，不直接與其他卡片排名。

## alesha-pro · 名稱相似，權重沒有寫入行為修改

[模型卡][al-card] · [HF 檔案清單][al-hf]。Revision `59f77ab10d7e4ff89294806b0c9d2ca3ab705487`（Apache-2.0）。兩個主檔的 SHA-256 **分別與 ISTA 原版的舊 SHA-256 完全一致**；對照 [ISTA 的 MTP 更新紀錄][ista-mtp] 即可確定是較早的內建 MTP 權重，而非 12/07 更新版。作者在自家 Strata CUDA fork／RTX 3090 搭配獨立控制向量測 `IQ3_XXS`，例如 JailbreakBench 拒答 `67/82 → 1/82`；證據適用於該推論組合，不適用於單獨載入主 GGUF。卡上的 PPL、速度和 CUDA VRAM 數字也不能當成 Splash 數字。

| repo 內路徑 | 精確大小（bytes） | 用途 |
|---|---:|---|
| `Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf` | 15,537,914,144 | 主檔，3.25 bpw |
| `Qwen4-35B-A3B-GSQ-RCO-IQ3_S-00001-of-00002.gguf` | 16,613,949,728 | 主檔，3.50 bpw |
| `ngram/Qwen4-35B-A3B-ngram-IQ4_NL.gguf` | 11,520,258,240 | 共用 shard 2（PLE）；與 `IQ3_XXS` 合計 **27.06 GB** |
| `mmproj-F16.gguf` | 899,283,200 | 選配視覺；作者用 Strata 的 CPU 路徑 |
| `dflash2-q4_0-sel4.pack` | 222,655,488 | Strata 的外部 DFlash 2 draft pack，不是主檔的內建 MTP |
| `qwen4-35b-a3b-cvec-nht.gguf` | 321,376 | 獨立執行期控制向量，不是模型主權重 |

HF API 的 repo 級 `gguf.architecture` 顯示 `controlvector`，`gguf.totalFileSize` 為 321,376 bytes，對應的是控制向量檔，**不是**整個 Qwen4。[HF 檔案清單][al-hf]

## 旁證：rSalone Qwen3.8-Flash-Next

這是另一個模型家族的權重修改版，不是 Qwen4-35B-A3B 的替代檔。新版 [`L6-41`][rs-card] 的 `Qwen3.8-Flash-Next-GSQ-RCO-uncensored-L6-41-IQ3_S-00001-of-00002.gguf` 與相同前綴的 `00002-of-00002.gguf` 分別為 **55,716,585,984**、**28,800,138,432** bytes（共 **84.52 GB**），revision `3126faa3bd98bb95b8e75637d2d8069f19c62905`。[HF 檔案清單][rs-hf] 作者在 Ubuntu／RTX 5090／128 GB RAM（容器限 88 GB）以 Strata 0.2.15 測到 256K、MTP，視覺另用 ISTA 的 projector，未測 llama.cpp；不能當成 48 GiB Splash 的實測依據。前代 [`q8g`][q8g-card] 為 `148a8d27f94a3965e3acaf9044b15b49356ae839`，兩檔分別 55,048,292,864、28,800,138,432 bytes，第二檔 SHA-256 與新版相同。[HF 檔案清單][q8g-hf]

[sc-card]: https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-GSQ-RCO-GGUF/blob/4c39dde13d1b3a25f31e68e5464f377631d808e3/README.md
[sc-hf]: https://huggingface.co/api/models/SC117/Qwen4-35B-A3B-abliterated-GSQ-RCO-GGUF/revision/4c39dde13d1b3a25f31e68e5464f377631d808e3?blobs=true
[sc-sha]: https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-GSQ-RCO-GGUF/blob/4c39dde13d1b3a25f31e68e5464f377631d808e3/SHA256SUMS.txt
[sc-audit]: https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-GSQ-RCO-GGUF/blob/4c39dde13d1b3a25f31e68e5464f377631d808e3/results/verification.json
[ista-card]: https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/blob/5ad37d0645bfce69cab202c1077fad1243e25bed/README.md
[ista-hf]: https://huggingface.co/api/models/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/revision/5ad37d0645bfce69cab202c1077fad1243e25bed?blobs=true
[ista-mtp]: https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/blob/5ad37d0645bfce69cab202c1077fad1243e25bed/mtp-patch/mtp-patch-20261207.json
[qwen-mtp]: https://huggingface.co/Qwen/Qwen4-35B-A3B/commit/e45bb9529f2e6c3f4c2c91984926a3e1619f296d
[ab-card]: https://huggingface.co/Abiray/Qwen4-35B-A3B-GSQ-RCO-Uncensored-abliterated-GGUF/blob/b2c89d159ad8c9b0a93b8b33866d821332442d23/README.md
[ab-hf]: https://huggingface.co/api/models/Abiray/Qwen4-35B-A3B-GSQ-RCO-Uncensored-abliterated-GGUF/revision/b2c89d159ad8c9b0a93b8b33866d821332442d23?blobs=true
[ab-history]: https://huggingface.co/Abiray/Qwen4-35B-A3B-GSQ-RCO-Uncensored-abliterated-GGUF/commits/b2c89d159ad8c9b0a93b8b33866d821332442d23
[ou]: https://huggingface.co/OpenUncensored/Qwen4-35B-A3B-Uncensored
[tan-card]: https://huggingface.co/tanarchy/Qwen4-35B-A3B-Uncensored-GSQ-RCO-GGUF/blob/26df5ebf9e55cadc171426085f9344b3d7e6939d/README.md
[tan-hf]: https://huggingface.co/api/models/tanarchy/Qwen4-35B-A3B-Uncensored-GSQ-RCO-GGUF/revision/26df5ebf9e55cadc171426085f9344b3d7e6939d?blobs=true
[al-card]: https://huggingface.co/alesha-pro/Qwen4-35B-A3B-GSQ-RCO-Uncensored-GGUF/blob/59f77ab10d7e4ff89294806b0c9d2ca3ab705487/README.md
[al-hf]: https://huggingface.co/api/models/alesha-pro/Qwen4-35B-A3B-GSQ-RCO-Uncensored-GGUF/revision/59f77ab10d7e4ff89294806b0c9d2ca3ab705487?blobs=true
[rs-card]: https://huggingface.co/rSalone/Qwen3.8-Flash-Next-GSQ-RCO-uncensored-L6-41-GGUF/blob/3126faa3bd98bb95b8e75637d2d8069f19c62905/README.md
[rs-hf]: https://huggingface.co/api/models/rSalone/Qwen3.8-Flash-Next-GSQ-RCO-uncensored-L6-41-GGUF/revision/3126faa3bd98bb95b8e75637d2d8069f19c62905?blobs=true
[q8g-card]: https://huggingface.co/rSalone/Qwen3.8-Flash-Next-GSQ-RCO-uncensored-q8g-GGUF/blob/148a8d27f94a3965e3acaf9044b15b49356ae839/README.md
[q8g-hf]: https://huggingface.co/api/models/rSalone/Qwen3.8-Flash-Next-GSQ-RCO-uncensored-q8g-GGUF/revision/148a8d27f94a3965e3acaf9044b15b49356ae839?blobs=true
