# Qwen3.6-35B-A3B：M4 Pro 48 GiB 開源部署選擇

**日用首測：llama.cpp 1.1.0（macOS arm64 b12774）＋ `ggml-org` Q4_K_M，單路、32K、純文字、先關推測解碼。** 理由是沿用本機已使用的 OpenAI 相容介面，量化來源與下載可固定，只要一個權重檔，不必先改用新服務或猜 MTP 是否加速。若主要需求是 Mac 的長對話快取、GUI、MLX 與 MTP，選 **oMLX 0.8.4＋`Jundot` oQ4e-mtp**；若重視保真度優先於記憶體餘裕，用 **Unsloth UD-Q6_K＋同一 llama.cpp**。這是部署建議，不是本機已測速度／品質排名。

## 這台的限制

- 本機 `sysctl`：M4 Pro、48 GiB 統一記憶體；既有紀錄為 16 核 GPU。`df -h .` 約 180 GiB 可用。`127.0.0.1:8080` 是獨立自建 llama.cpp 上的 Inkling IQ4_NL；PATH 的 Homebrew binary 是 b12359，不能把它、執行中的自建版和推薦版當同一版。常見模型目錄未發現 Qwen3.6-35B-A3B，本次只查 metadata／下載 dry-run；未關停 Inkling、未拉完整權重。`/health` 回報 `ok`。
- [官方 Qwen 權重][qwen] 為 Apache-2.0，35B 總參數／約 3B 每 token 啟用；A3B 不代表下載或只需常駐 3B。官方 26 檔 safetensors **71.90 GB（66.97 GiB）**，不適合 48 GiB 全常駐。與先前 LoopedQwen 的 dense Qwen3.8-27B 無關，不共用權重或 adapter。支援圖片；原生 262,144-token 上限是模型規格，不是本機短 TTFT 或無 swap 保證。這些是開放權重／開源引擎，不代表原始訓練資料與全套訓練流程皆開源。
- [官方 config][config]：40 層中每四層一組，每組僅一層用完整注意力；2 KV heads、head dim 256。單路標準 FP16 full-attention KV 的理論裸資料量約 **0.625 GiB @32K、2.5 GiB @128K**；不含 Gated DeltaNet 狀態／快照、視覺、MTP、工作區、對齊、快取額外留存及其他程序，不能據此判定兩套服務可並駐。首輪分時測量，不調 wired 限額，不從 262K 開始。

## 權重與用途

| 權重 | 權重檔大小 | 建議用途 |
|---|---:|---|
| [ggml-org Q4_K_M][gguf] | **20.54 GB / 19.13 GiB** | 首選文字 API。上游轉檔，別混用不同發佈者的同名 Q4。需要看圖才加同 repo 的 `mmproj-Qwen3.6-35B-A3B-Q8_0.gguf`（0.61 GB）或 BF16（0.90 GB）。 |
| [Jundot oQ4e-mtp][oq4] | **22.13 GB / 20.61 GiB** | Apple 專用 MLX 首選。內含 vision、0.503 GB MTP；不是一般 mlx-community 4-bit。固定版為 11/19 重新量化，不能把舊版公開 tok/s 當目前版本成績。 |
| [Unsloth UD-Q6_K][unsloth] | **29.31 GB / 27.30 GiB** | 保真度優先、較少背景負載；分時跑，確認記憶體壓力再往長窗擴。`UD-Q5_K_XL` 26.59 GB 是中間檔。這些檔是第三方量化，非 Qwen 官方 GGUF。 |
| [mlx-community 6-bit][mlx6] | **29.06 GB / 27.07 GiB** | 通用 MLX 的保真度對照，含視覺但不含原生 MTP；純文字用 `mlx-lm`，圖片用 `mlx-vlm`。 |
| [ggml-org Q8_0][gguf]／[mlx-community 8-bit][mlx8] | **36.90／37.72 GB** | 可當短窗精度參考，非日用首選。有效系統餘裕不等於 48 GiB 減檔案大小。 |

[Unsloth 對 BF16 的 KLD][kld] 顯示此模型修正版 `UD-Q6_K` 改善 KLD；[獨立 GGUF 對照][localbench] 的 `UD-Q6_K_XL` 與 `Q8_0` 在其資料集都約 96.5% top-1 agreement。未把那些分數套到本表的 `UD-Q6_K`、Q4 或工具任務成功率。沒有找到能判定上述各權重在本機 agent 工作的等條件盲測。

## 引擎、思考、工具及速度

- **llama.cpp 1.1.0**： [macOS arm64 b12774][llamabin] 的壓縮檔 SHA-256 `70311c4751ed3221e63f47769327dd088d7400f76dcfb81c66ec843db165814d`。使用 GGUF 嵌入模板、`--spec-type none` 和 `/v1/chat/completions`；用 `--no-mmproj` 做純文字，避免以 `-hf` 自動下載投影器。從 [meta URL][gguf] 釘 `52f9f9b8052fb9c8b69bba4a95eda0f319ac3d2a` 的 `Qwen3.6-35B-A3B-Q4_K_M.gguf`，SHA-256 `f4ffe03c9139e6a905a5d346f77d9fabdd179367c3280dfd005d1e75ca5ed8c8`。[服務 flags][llamadocs] 已核對；未在本機啟動該組合。
- **oMLX 0.8.4**：Apache-2.0；Apple Silicon、本地 API、持久前綴快取和批次。先關 speculation 驗證，再測內含 head 的 Lightning MTP。發行版修的是外接 Qwen VLM MTP 效能問題，不保證每個路徑或每份提示都提速；[維護者 A/B][omlx-mtp] 曾在 M4 Pro 48 GB 看到外接 VLM MTP 變慢，用的是較舊版，不照搬到內含 head 的目前推薦。[版本說明][omlx]
- **Apple MLX 最少依賴**：`mlx-lm 0.32.2` 純文字（其 Qwen loader 不保留 vision/MTP）；`mlx-vlm 0.8.1` 支援圖片，另有可搭配的 [獨立 Qwen MTP head][vlm-mtp]。`mlx-lm` 近期 release 不是 oMLX 的 MTP 路徑。[MLX-LM][mlxlm] · [MLX-VLM][mlxvlm]
- **Qwen 官方模板與 Inkling 不同**：官方預設思考開；請求用 `chat_template_kwargs: {"enable_thinking": false}` 做不思考對照，不靠 `/nothink` 或沿用 Inkling 的 `low`。保持 `preserve_thinking` 預設，除非特別要測歷史推理保留。`mlx-vlm` 伺服器預設不思考，避免跟官方模板預設混用。測工具用客戶端送 `tools`，驗實際 XML→結構化 `tool_calls`、參數型別、工具結果回填與串流；不打開伺服器的內建檔案／shell 工具。[Qwen 模板][template] · [llama.cpp 解析][parser]
- **公開效能只當可行性**：oMLX 社群在同規格 M4 Pro 16 核 GPU／48 GB 的 4-bit、無 speculation、非思考 Python benchmark，4K／16K／128K 報 **86.2／73.2／33.4 tok/s**，4K／128K 的峰值 MLX 記憶體 **20.2／24.0 GB**，128K 冷首 token 約 **458 秒**；這不是同一實體主機、權重來源未釘且不是本表 GGUF。[原始投稿][bench] 另一筆同級主機的舊 oQ4e-mtp 在 4K 報 **89.1 tok/s**，同時開 TurboQuant，不能跟前筆相減算 MTP 收益。[設定與數據][bench-mtp] 同一台 20 核 M4 Pro 的[操作者日誌][xeng]顯示普通 MLX 4-bit／GGUF Q4 在短合成 workload 約 93／66 tok/s，量化、引擎與計時不同，只是方向。既有 Inkling 的 22.3–22.6 tok/s 是[本機另一組短題][inkling]；不可把上述比值當成本機 Qwen 對 Inkling 難題加速。

## 本機首測順序

1. 先準備獨立位置的 runner 和 Q4_K_M、核對 digest，再暫停現有 IQ4_NL；**不用改 Homebrew 或原 `:8080` 組態**。建議命令（`18136` 需先確認空閒，僅 loopback）：

   ```sh
   ./llama-server -m "$QWEN_GGUF" --alias qwen36-35b-a3b \
     --host 127.0.0.1 --port 18136 -ngl all -np 1 -c 32768 \
     --jinja -fa on --no-mmproj --spec-type none
   ```

2. 驗 `/health`、`/v1/models`、一筆繁中串流、無副作用的工具回合；再用先前相同六題和 1,200-token cap，比交卷／正確、首 token、輸出 tokens、每題時間與機器壓力。同時另測固定 JSON／程式題，以及 8K→32K 檢索；128K 留到 32K 過關。模板與取樣記全，避免把兩模型的 thinking 預設當同配置。測完停 Qwen、恢復 Inkling，並驗實際生成。
3. 要測提速才選 `oQ4e-mtp` + oMLX 或同 GGUF 路徑的原生 MTP sidecar（不是 DFlash）；逐題 A/B、記 draft 接受率、總時間與 greedy 輸出差異。要比較保真度，則固定引擎改 `UD-Q6_K`，不把更高 bits 當必然更準。

本次 `hf download --dry-run`：GGUF 1 檔 20.5 GB，oQ4e-mtp 含設定／tokenizer 共 18 檔 22.2 GB。這不是引擎啟動驗證，也未下載完整權重。

[qwen]: https://huggingface.co/Qwen/Qwen3.6-35B-A3B/tree/345d467b117d1fd5eda9b879a5988de9ae5f47a7
[config]: https://huggingface.co/Qwen/Qwen3.6-35B-A3B/blob/345d467b117d1fd5eda9b879a5988de9ae5f47a7/config.json
[template]: https://huggingface.co/Qwen/Qwen3.6-35B-A3B/blob/345d467b117d1fd5eda9b879a5988de9ae5f47a7/chat_template.jinja
[gguf]: https://huggingface.co/ggml-org/Qwen3.6-35B-A3B-GGUF/tree/52f9f9b8052fb9c8b69bba4a95eda0f319ac3d2a
[oq4]: https://huggingface.co/Jundot/Qwen3.6-35B-A3B-oQ4e-mtp/tree/1238597fa6806fa0d9e957d716104fea8b5808c9
[unsloth]: https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF/tree/a483e9e6cbd595906af30beda3187c2663a1118c
[mlx6]: https://huggingface.co/mlx-community/Qwen3.6-35B-A3B-6bit/tree/cb7e092ef8efe540bc3672c8929c4adbe5f4f759
[mlx8]: https://huggingface.co/mlx-community/Qwen3.6-35B-A3B-8bit/tree/e06a74e6236a60c8367e1a3214e83d8b61b637b0
[kld]: https://unsloth.ai/docs/models/qwen3.6#unsloth-gguf-benchmarks
[localbench]: https://localbench.substack.com/p/qwen-36-35b-a3b-gguf-quality-benchmark
[llamabin]: https://github.com/ggml-org/llama.cpp/releases/tag/b12774
[llamadocs]: https://github.com/ggml-org/llama.cpp/blob/v1.1.0/tools/server/README.md
[parser]: https://github.com/ggml-org/llama.cpp/blob/v1.1.0/common/chat.cpp#L1518-L1526
[omlx]: https://github.com/jundot/omlx/releases/tag/v0.8.4
[omlx-mtp]: https://github.com/jundot/omlx/issues/5553
[mlxlm]: https://github.com/ml-explore/mlx-lm/tree/v0.32.2
[mlxvlm]: https://github.com/Neywa-Labs/mlx-vlm/tree/v0.8.1
[vlm-mtp]: https://huggingface.co/mlx-community/Qwen3.6-35B-A3B-MTP-4bit
[bench]: https://omlx.ai/benchmarks/performance/woqc1w7p
[bench-mtp]: https://omlx.ai/benchmarks/performance/kwurdpc2
[xeng]: https://github.com/midagedev/rig-log/blob/main/docs/bloomery/mac-m4pro-xeng-2026-10-25.md
[inkling]: inkling-8gb-megakernel.md#4-本機實測m4-pro-48-gib
