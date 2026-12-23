# Huihui Qwen3.6-35B-A3B abliterated MTP GGUF：M4 Pro 48 GiB

**值得做對照，不建議直接取代原版。** 首測選發布者現成的 **Q4_K（21.71 GB／20.22 GiB）**。固定 llama.cpp b12774、32K、單路、純文字。先關 MTP，跟未改權重的 [ggml-org Q4_K_M][stock] 比；再用同一個 Huihui 檔開 MTP。這樣可區別版本差異和推測解碼差異，不必把 `patch-unsloth`、未改權重或整個 repo 都下載下來。這是可行性研究，不是本機推論跑分。

## 來源與檔案

[固定修訂][repo] `1fbb5305060b5365c84879612a619d0d2c0b137a`；[模型卡][card] 宣告 Apache-2.0、基於 [Qwen/Qwen3.6-35B-A3B][base]，目的為透過 abliteration 降低拒絕。Huihui 另有[同名 safetensors 衍生版][hf]；GGUF 卡沒有釘其轉檔所用的 safetensors revision 或給出完整 abliteration 訓練／修改清單。不是 Qwen 官方更新、不是 LoRA、也不是僅把原版權重重新封裝。它沒有改變原本要載入完整 MoE 權重的事實：35B 總參數／約 3B 活躍不是 3B 權重體積。同名 `Q4_K` 也不等同 `ggml-org Q4_K_M`。

| 直接可用檔案 | GB | GiB（約） | 建議 |
|---|---:|---:|---|
| Q3_K | 17.17 | 15.99 | 有額外常駐記憶體壓力才考慮。 |
| **Q4_K** | **21.71** | **20.22** | 首測；比原版 GGML Q4_K_M 大約 1.17 GB，差值不能全算成 MTP。 |
| Q5_K | 25.35 | 23.61 | 品質需二次對照、32K 壓力通過才試。 |
| Q6_K | 29.21 | 27.20 | 有餘裕才測較高 bits；無證據能補回所有 abliteration 影響。 |
| Q8_0 | 37.80 | 35.21 | 非長窗／共駐首選。 |
| f16 | 71.07 | 66.19 | 48 GiB 不適合全常駐。 |
| `mmproj-model-f16.gguf` | 0.90 | 0.84 | 有看圖需求才加同修訂 projector，首次純文字不下載。 |

Q4_K 檔名 `Huihui-Qwen3.6-35B-A3B-abliterated-ggml-model-Q4_K.gguf`，**21,712,409,824 bytes**；[HF LFS metadata][manifest] SHA-256 `63b75afb4b68fc61059c78115b580037074de88146e0762f4a496081e410cf81`。這是預期雜湊，尚未下載全檔驗證。

## 已獨立確認內嵌 MTP

分別用 HTTP Range 讀取兩份固定版 Q4 GGUF 的前 12 MiB，核對 header（不載入模型）：Huihui 是 GGUF v3、`qwen35moe`、`block_count=41`、**`nextn_predict_layers=1`**，包含 `blk.40.nextn.eh_proj.weight`、`enorm`、`hnorm`、`shared_head_norm`；前 40 層是 target，額外層是 MTP。GGML 未改版 Q4_K_M header 則是 `block_count=40`，沒有該 nextn 欄位和張量；該 repo 將 MTP 另行發佈。兩個檔都標 262,144 上下文，模板都包含 `enable_thinking`／`preserve_thinking`，但模板 SHA 不同；不能聲稱同名量化或原生模板完全相同。MTP head 存在不等於知道 head 是否重新校準、特定輸出一定相同或這台一定更快。

[llama.cpp b12774][bin] 的 [MTP loader][loader] 在 `draft-mtp` 且未指定 draft 檔時，從同一 target model 建 MTP context；首輪不需外掛原版 Qwen MTP、DFlash、Inkling DSpark 或 LoopedQwen BF16 head。[上游 MTP PR][mtp] 說明額外 context 開銷及可能拖慢 prompt processing。卡片的 `apt-get`／CUDA 是 Linux 範例，不適用 M4 Pro；它的 262K 和 draft 6 則只是示例，不是本機推薦設定。起步 `--spec-draft-n-max 3`（[b12774 預設][flags]），另有必要才掃 6。用啟動日誌和確實非零的 draft／accepted counters 驗證不是靜默回退。

## 有哪些證據，哪些還沒有

- [同 repo／Q4_K 的公開實測][bench] 在 RTX 3070 Ti / Unsloth Studio / 8K 報 59.2 tok/s，品質為該站自訂 60.4/100；未釘檔案 SHA，未能確認 MTP 開關，也不是當前 Mac runtime 的同權重 A/B。沒有找到本機等級、同權重、同版本的成對 MTP 證據。
- Huihui 卡沒有提供這個 Q4_K 與原版同條件的繁中、工具、字母題或能力保留分數。原版 Qwen 的 SWE-bench 等官方成績不可轉用。**較少拒絕不等於較少循環、較準或更適合工具代理。** 未改版保留為日用基線；僅在確實需要研究衍生版行為時另測。
- 與 ggml-org Q4_K_M 的比較同時更動權重修改、量化配方、封裝和預設模板。即使同一引擎、同一 token cap，也只能報兩個實際可部署版本，不可把差異歸因於 abliteration。MTP on/off 則用同一 Huihui GGUF 才能隔離變因。

## 供應鏈與工具使用

- 現成 GGUF 是資料檔；不需要 `trust_remote_code`、模型 repo 的 Python、外部腳本或安裝器。仍要用維護中的 GGUF loader、核對完整檔 SHA、讓測試程序隔離、僅綁 `127.0.0.1`。雜湊證明取到發布者公布的檔，不證明模型沒有後門或 parser 沒有漏洞。
- [patch README][patch] 所述 `patch-unsloth-all` **五檔 87.05 GB**，未計原模型與輸出檔。靜態閱讀 [patch 腳本][patchpy]：用公開 `.key` 對替換張量 XOR，從來源 GGUF 複製其餘張量並寫出新 GGUF；這不是驗證簽章或保護來源。未強制來源／輸出分離、未釘來源 SHA；替換缺少或量化型態不符時會警告並保留原張量。對只測一種量化，**不要下載整個 repo 或執行 patch**；輸出也不保證與現成 Q4_K 一樣。
- 模型輸出不可信，尤其這是刻意降低拒絕的第三方權重。工具測試只用無副作用函式／合成資料；不開 server 的 filesystem／shell 工具，不給 API key、私有目錄或無人審核的執行權。卡片本身也建議研究、受控使用。

## 下一步實測

1. 模型準備好後才暫停 Inkling。用獨立 b12774 Mac arm64、loopback 測試埠、32K、單路、純文字，和既有 Inkling 分時，不改 `:8080` 原設定。初次 `--spec-type none`；第二次只改 `--spec-type draft-mtp --spec-draft-n-max 3`。`--no-mmproj`；不設定 `-md`。先確認 `/health`、模型 alias 與一筆生成，之後測原六題同 1,200-token cap。
2. 比原版 Qwen Q4_K_M（MTP off）、Huihui Q4_K（off）、Huihui Q4_K（on）。顯式固定 thinking、取樣設定，先 greedy 比輸出；如有 token IDs 則比 IDs，不把去除結束標記後的文字相同當逐 token 等價。記交卷、正確、每題輸出長度、TTFT、總耗時、draft acceptance、峰值／swap；另用 8K／32K 輸入檢查 MTP 是否反而拖慢首 token。完畢恢復 IQ4_NL 並驗生成。

本次只取卡片、原始碼、manifest、範圍 header 和 HF dry-run。dry-run 回報指定 Q4_K 單一檔 21.7 GB；沒有安裝、執行第三方 patch 或下載完整模型，`:8080/health` 為 `ok`，服務未動。

[repo]: https://huggingface.co/huihui-ai/Huihui-Qwen3.6-35B-A3B-abliterated-MTP-GGUF/tree/1fbb5305060b5365c84879612a619d0d2c0b137a
[manifest]: https://huggingface.co/api/models/huihui-ai/Huihui-Qwen3.6-35B-A3B-abliterated-MTP-GGUF/revision/1fbb5305060b5365c84879612a619d0d2c0b137a?blobs=true
[card]: https://huggingface.co/huihui-ai/Huihui-Qwen3.6-35B-A3B-abliterated-MTP-GGUF/blob/1fbb5305060b5365c84879612a619d0d2c0b137a/README.md
[patch]: https://huggingface.co/huihui-ai/Huihui-Qwen3.6-35B-A3B-abliterated-MTP-GGUF/blob/1fbb5305060b5365c84879612a619d0d2c0b137a/patch-unsloth/README-patch-unsloth.md
[patchpy]: https://huggingface.co/huihui-ai/Huihui-Qwen3.6-35B-A3B-abliterated-MTP-GGUF/blob/1fbb5305060b5365c84879612a619d0d2c0b137a/patch-unsloth/patch-unsloth-Qwen3.6-35B-A3B-dec.py
[base]: https://huggingface.co/Qwen/Qwen3.6-35B-A3B
[hf]: https://huggingface.co/huihui-ai/Huihui-Qwen3.6-35B-A3B-abliterated
[stock]: https://huggingface.co/ggml-org/Qwen3.6-35B-A3B-GGUF/tree/52f9f9b8052fb9c8b69bba4a95eda0f319ac3d2a
[bin]: https://github.com/ggml-org/llama.cpp/releases/tag/b12774
[loader]: https://github.com/ggml-org/llama.cpp/blob/b12774/common/speculative.cpp#L3235-L3291
[mtp]: https://github.com/ggml-org/llama.cpp/pull/22673
[flags]: https://github.com/ggml-org/llama.cpp/blob/b12774/tools/server/README.md
[bench]: https://llm-bench.io/benchmarks/cmv82quqx00hm01m42glh1cca
