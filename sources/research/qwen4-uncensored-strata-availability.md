# Qwen4-35B-A3B 無審查 IQ4_XS：Strata 可用版本

> **2026-12-23 狀態更新：** 文中的「現行」指 2026-12-05 查核當時的 `llama-server` + OpenUncensored `IQ4_XS` 服務，**現已不再使用**。啟動腳本 `start-qwen4-uncensored.sh` 與該權重快取都已刪除。`:8080` 現由 Splash 執行 `JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e`。

**有無審查 `.strata` 可以試，但未找到和現行 OpenUncensored `IQ4_XS` 同權重、同量化的公開成品。** 在 M4 Pro 48 GB 上，想比較一個可用的替代版本，先選 SC117 **Balanced + PLE-Q4**；若只想驗證 Strata Metal 能否啟動，先選 Compact。兩者都不宜直接取代現行服務。

## 查核當時的基線與候選

- `start-qwen4-uncensored.sh:10–16`（已刪除）與[當時最近一次服務啟動紀錄](../../../tmp/qwen4-eval/qwen4-uncensored-service.log#L7631) 都指向 `bartowski/OpenUncensored_Qwen4-35B-A3B-Uncensored-GGUF:IQ4_XS`，由 `llama-server` 在 `127.0.0.1:8080` 啟動。Bartowski 的[模型卡][bartowski]列為 **32.23 GB 單檔**，內含 PLE，母版是 [OpenUncensored][openuncensored]；不同於[先前評測](../../../tmp/qwen4-eval/flint-comparison/summary.json#L10)的 Unsloth `UD-IQ4_XS`。
- HF 的 [Qwen4 Strata 名稱搜尋][hf-search]與 [OpenUncensored 母版量化後代索引][hf-lineage]未見同源 `.strata`。這只涵蓋公開並可搜到的發行。Strata 內建的 `UD-IQ4_XS` 明確是 [Unsloth 原版 GGUF][family]，不是目前的 OpenUncensored。
- [SC117 abliterated-Strata][sc117] 是以官方 Qwen4 的 Strata pack 套用 SC117 自己的 P3 權重編輯，原生 `.strata` v1.2；**不是 Bartowski 檔重包，也不是 IQ4_XS**。作者在 RTX 4080 SUPER 上完整的雙語拒答測試只做了 Ultra，不能外推為 Balanced、Compact 或本機結果。SC117 的[配套 GGUF][sc117-gguf]有相同 P3 配方、不同量化，其中沒有 `UD-IQ4_XS`。

| SC117 版本 | `.strata` 本體 | 含必備 PLE-Q4 的下載量 | 適用情境 |
| --- | ---: | ---: | --- |
| Compact | 11.49 GB | 23.01 GB | 最小啟動測試；量化最重 |
| **Balanced** | **22.64 GB** | **34.16 GB** | 優先拿來做品質與速度對照 |
| Ultra | 28.08 GB | 39.60 GB | Balanced 驗過後再試更高精度 |

大小以 [HF 實際檔案清單][sc117-files]為準，不含約 18 MB tokenizer、可選 sidecar 或 Mac 轉檔空間。Balanced 建議預留約 **40 GB** 磁碟空間：34.16 GB 下載加上 [Strata 估算][fit]的 3.6 GB dense GGUF 與少量 pack／工作空間。這是空間規劃，不是記憶體實測。

## 本機怎麼測

1. [Strata 0.2.27][release] 搭 `strata-q4-lite` **元件** 0.1.74。Apple Silicon 安裝時把 `.strata` 的 dense 權重轉成 GGUF，專家權重仍讀 `.strata`，真正執行的是元件內的 Metal `strata`，不是 SC117 模型卡範例的 standalone `strata-q4-lite --model`。[0.2.26 發行說明][release-26]、[版本化 setup 原始碼][setup]。
2. 先用 CLI，不走 Desktop App：[#7981][mac-app] 在 Mac 重現 `.strata` 載入／重設問題；[#7931][mac-mtp] 則是另一條 **Unsloth GGUF** 路徑的 MTP 啟動問題，不是 SC117 `.strata` 已知發生同一故障。準備 SC117 的 `Qwen4-35B-A3B-Balanced-abliterated.strata`、`Qwen4-35B-A3B-PLE-Q4.gguf`、`tokenizer/` 放在同一模型目錄，依 [SC117 SHA256SUMS][checksums] 核對。
3. [CLI][cli] 用 `--model Balanced` 和 `--model-path` 指向 **SC117 的 `.strata` 檔**、加 `--custom-label`，不要靠選單下載同名官方版。[Runner][runner] 會把帶自訂名稱的檔案路徑原樣交給 setup。首輪 `--context 32k --parallel 1 --mtp off --vision off --access local --port 8081`、Loop 關閉；先看 `--plan`，實跑時核對日誌中的權重路徑與 MTP 狀態。不要用 `--restart` 或動 `:8080`；獨立埠不會隔離統一記憶體，兩個大模型不宜同跑，可排分時測試。先看繁中短文、工具呼叫和 TTFT／prefill／decode，再拉長上下文。比較時固定提示、取樣、思考模式與 slot 數；兩組的權重、量化及 KV 格式不同，結果不能歸因於引擎一項。
4. 若目標是**只換引擎、保留現有權重**，優先驗現存 Bartowski 單檔，而非換 SC117。上游 GGUF 安裝流程仍要求 shard 1 和 PLE shard 2；[trunk 工具][split]可從原始 GGUF 拆出 40 層、分離融合張量，保留量化 row，接著產生 Strata pack；原檔仍可作 PLE 來源供相容性試驗。這不是原生 `.strata` 轉換，且 `iq_pack --compat-bf16` 可能轉換部分小張量；沒找到 Bartowski 這個單檔已在 Mac Strata 成功啟動的證據。

本次只查模型卡、HF 檔案清單、Strata 發行與原始碼，以及本機現有設定和日誌；未下載權重、未執行模型、未變更現行服務。硬體背景見 [M4 Pro 評估](strata-qwen4-35b-a3b-m4pro.md#一、本機硬體上限與現有-qwen4-實測基線)。

[bartowski]: https://huggingface.co/bartowski/OpenUncensored_Qwen4-35B-A3B-Uncensored-GGUF
[openuncensored]: https://huggingface.co/OpenUncensored/Qwen4-35B-A3B-Uncensored
[hf-search]: https://huggingface.co/api/models?search=Qwen4%20Strata&limit=100
[hf-lineage]: https://huggingface.co/api/models?filter=base_model%3Aquantized%3AOpenUncensored%2FQwen4-35B-A3B-Uncensored&limit=100
[sc117]: https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata
[sc117-files]: https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata/tree/main
[sc117-gguf]: https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-UD-GGUF/tree/main
[checksums]: https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata/blob/main/SHA256SUMS.txt
[release]: https://github.com/Niko1221/Strata/releases/tag/v0.2.27
[release-26]: https://github.com/Niko1221/Strata/releases/tag/v0.2.26
[family]: https://github.com/Niko1221/Strata/blob/v0.2.27/terminal/strata_control/qwen4_family.py#L323-L340
[fit]: https://github.com/Niko1221/Strata/blob/v0.2.27/terminal/strata_control/qwen4_fit.py
[setup]: https://github.com/Niko1221/Strata/blob/v0.2.27/terminal/setup.py#L11120-L11215
[cli]: https://github.com/Niko1221/Strata/blob/v0.2.27/docs/TERMINAL_LAUNCH.md
[runner]: https://github.com/Niko1221/Strata/blob/v0.2.27/terminal/strata_cli/launch/runner.py#L1570-L1577
[split]: https://github.com/Niko1221/Strata/blob/v0.2.27/terminal/tools/qwen4_split_gguf.py
[mac-app]: https://github.com/Niko1221/Strata/issues/7981
[mac-mtp]: https://github.com/Niko1221/Strata/issues/7931
