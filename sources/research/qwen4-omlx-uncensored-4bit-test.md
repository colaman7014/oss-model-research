# 48 GiB 上的 Qwen4 Uncensored 4-bit：oMLX 0.8.6rc1 + DFlash2 選型

**首測 `oldcai/Qwen4-35B-A3B-Uncensored-oQ4e-mtp@426d6b8325a4517165c8fe51b39a1d27cf4c482b`。** 它不是現用 JJchih 權重的改名版，符合 RC 的原生 `qwen4_moe` VLM 路徑；在候選中，它的來源紀錄及 SSD N-gram Offload 實測最完整。**發布者是在 M5 Max／128 GB、oMLX 0.8.5 + Lightning MTP 上測；48 GiB 是推薦規格，不是其實測規格，更不是 RC + DFlash2 的驗證。** [模型卡][old] · [RC 發行說明][rc]

## 候選與版本

權重大小取固定 revision 的主模型索引與 HF 檔案樹（不含 tokenizer、側掛草稿），不是推論記憶體。「相同」比較 HF 檔案樹中的 LFS SHA-256，基準為現用 [JJchih `84c42e3`][jj-tree]；倉庫 Git revision、索引 Git blob 與權重 SHA-256 是不同的識別值。

| HF checkpoint／固定 revision | 主權重 | 發布者證據與取捨 |
| --- | ---: | --- |
| **`oldcai/Qwen4-35B-A3B-Uncensored-oQ4e-mtp`**：[卡][old]、[樹][old-tree] `426d6b8325a4517165c8fe51b39a1d27cf4c482b` | 7 片；35,215,477,491 B（32.80 GiB）；2/7 相同 | 從原版 Qwen BF16 和 OpenUncensored 的同一編輯重建後量化，保留視覺和內建 MTP。發布者在 0.8.5 測得載入後約 **23 GB（SSD N-gram Offload）／34 GB（常駐）**，102K 提示後約 29 GB（offload）；同卡另有 MMLU-Pro、GSM8K、HumanEval 對照。缺少此 revision 在 48 GiB 的 RC + DFlash2 公開驗證。 |
| `dsif2012/Qwen4-35B-A3B-Uncensored-oQ4e-mtp`：[卡][dsif]、[樹][dsif-tree] `2c74665d3081bfaff5ffab148e6cc79c4fde6376` | 7 片；35,215,477,595 B；0/7 相同 | 直接量化 OpenUncensored BF16，原生 `qwen4_moe`、內建 MTP。發布者以 0.8.5、M5 Max／128 GB、短上下文、PLE 常駐量到峰值 34 GB；卡片將 4-bit 列為 **64 GB+**，48 GB 的建議是 3-bit，不符合本次位寬。是第二個可試的 oQ4e，不應把原作者的 MTP 數字當成 DFlash2。 |
| `Chungulus/Qwen4-35B-A3B-Uncensored-MLX-oQ4e-MTP`：[卡][chung]、[樹][chung-tree] `36af7214e69fd3c7072796a11befefe0e424bdfc` | 7 片；35,215,477,491 B；2/7 相同 | 直接量化 OpenUncensored `5b438b3`，內建 MTP。[社群紀錄][chung-bench] 帶 Chungulus 倉名，M4 Max／48 GB、0.8.5、1K、SSD PLE、4-bit TurboQuant KV + Lightning MTP，131.6 tok/s、程序峰值 footprint 25.08 GB，未報 revision。**本 revision 的 [config][chung-config] 是 `qwen4_exp`；RC 的 [DFlash 允許清單][gate] 不包含它。** 能跑 MTP 不代表能掛 DFlash2；不選此包裝。 |
| `Chungulus/Qwen4-35B-A3B-Uncensored-MLX-4bit`：[卡][chung4]、[樹][chung4-tree] `13ee798ba1488205301c5f06346740f759552671` | 33 片；32,135,502,004 B；0 片相同 | **不是上列 oQ4e。** 根設定為 `qwen4_moe`，MTP 在 `mtp-drafter/`，不是 RadixArk DFlash2。模型卡示範 mlx-vlm；[M4 Pro／48 GB 的 RC 1K／4K 紀錄][m4-48] 同短名，但無 namespace 或 revision，且 DFlash、MTP 都關閉，只能旁證此類模型可原生運行。 |
| `AtomicChat/Qwen4-35B-A3B-Uncensored-MLX-AD-4bit`：[卡][atomic]、[樹][atomic-tree] `eb5bbd49cd6fdd1474395e621c7ef3856ee22d3d` | 7 片；35,550,064,118 B；0/7 相同 | 直接基於原版 Qwen、不同於 OpenUncensored 的編輯與 AD 混合精度；保留 BF16 視覺，這包不含內建 MTP（不等於阻擋外接 DFlash2）。卡片的嚴格載入與文字／圖像測試用 **A100 上的 MLX CUDA**，明載未測實體 Apple Silicon／Metal；未查到此 4-bit revision 的 48 GiB 原生 RC + DFlash2 紀錄。 |

**oldcai 為何算不同 checkpoint：** 與現用 JJchih 的七片總大小相同，權重索引 Git blob 也相同，但只有第 1、2 片的 LFS SHA-256 相同，第 3–7 片都不同。這證明權重包不同，不代表用了不同的去拒答編輯。[oldcai BF16 輸入清單][old-inputs] 固定了 [Qwen `c06f0c1`][qwen-tree] 與 [OpenUncensored `5b438b3`][open]；發布者有 BF16 重建驗證資料及 [oQ 量化紀錄][old-run]，後者不是獨立逐位元重現。比較 HF Git blob，oldcai 根目錄四個 Qwen4 `.py` 檔與該 Qwen 上游 revision 逐檔相同；這是檔案身分核對，不是安全審計。模型卡要求 **Trust Remote Code**，並記錄僅大小寫不同的模型資料夾可能撞到 macOS 的自訂程式碼快取；用固定 revision、名稱明確分開的測試目錄。[oldcai 樹][old-tree] · [JJchih 樹][jj-tree] · [Qwen 樹][qwen-tree]

## 推薦可信度與判讀

- **引擎支援有實證，不能外推到每個衍生權重。** [oMLX #5941][pr] 用未去拒答的 `mlx-community/Qwen4-35B-A3B-oQ4e-mtp@1818a05` + `RadixArk/Qwen4-35B-A3B-Dflash2@cb9d9b2`，在 M5 Pro／64 GiB 開 SSD PLE，以 8K、單請求 greedy 驗到與逐 token 解碼一致；另一位[測試者][pr-48]在 **M5 Pro／48 GB** 回報相同原版模型倉與 4-bit RadixArk 草稿能跑 PR 版，並非 M4 Pro 或 oldcai。另有[社群 RC DFlash 紀錄][unverified-rc]用同名 `Uncensored-oQ4e-mtp`、M4 Max／128 GB，但沒有目標倉主或 revision，草稿也只列短名；不能歸給 oldcai 或 dsif2012。
- **X 有候選推薦，沒有同組合的可重現推薦。** [D.Life][x-dlife] 把 48 GB oMLX 推薦指向 `mlx-community` 原版 4-bit，另列 AtomicChat Uncensored MLX/GGUF，未附該 AD-4bit 的 RC DFlash2 實測。[Aurea][x-aurea] 具名推薦 AtomicChat 的是 **GGUF IQ3_S**，不是這裡的 MLX AD-4bit。未找到同時列出候選 namespace、revision、M4 Pro／48 GiB 和原生 RC + DFlash2 的獨立推薦；選 oldcai 依據是 HF 發布者紀錄加上 oMLX 的架構實證，不是人氣。
- **測試判準。** Splash 停止時，以原生 VLM、短上下文（先 1K–8K）、單請求與 SSD N-gram Offload 起步。固定 [RadixArk `cb9d9b2`][draft]（原始權重 790,326,352 B，LFS SHA-256 `50dd263ecee4e8e8ec26c1a7c3d3b9630450305483c35cad2f4b60cb7ad3dc9d`）；開 DFlash，關 Lightning MTP、VLM MTP 和 MoE expert offload。[RC 文件][dflash-doc] 列出互斥項，[掛載程式][attach] 顯示回覆成功不代表草稿已掛載；看 log 或 Benchmark 的實際 drafter，再用相同良性提示做 DFlash 開／關對照，例如繁中摘要、簡單 Python 或合成帳冊查詢。分開記程序 footprint、MLX 記憶體、整機壓力／swap 與速度；不可用下載大小推定 128K 穩定。

## 本機結果：M4 Pro／48 GiB

下載 `oldcai@426d6b8` 的五個不同主權重分片（25.22 GB）及運行檔；另兩片連結到與其 SHA-256 相同的本機快取，七片均逐檔驗證。四個運行時 Python 檔也核對為該 Qwen 原版檔案。使用官方簽名的 macOS 26/27 DMG（SHA-256 `409b8dfac8374c03332325c8ce4ed34340e07a0a4d6e50b865bddc8774497f1c`）。兩組皆使用原生 VLM、16K 上限、單請求、SSD PLE（log 為 `mmap`）、關 prefix cache／thinking／MTP、`temperature=0`；先暫停 `:8080` 的 Splash LaunchAgent，測試只綁 `127.0.0.1:18086`。

| 256-token 串流輸出（每組單次） | RC 不用草稿 | RC + RadixArk DFlash2 | 差異 |
| --- | ---: | ---: | ---: |
| Python 程式碼 decode tok/s | 65.08 | 67.93 | +4.4% |
| 繁中長文 decode tok/s | 64.87 | 61.91 | −4.6% |
| Python TTFT | 0.234 s | 0.204 s | −0.030 s |
| 繁中長文 TTFT | 0.230 s | 0.222 s | −0.008 s |

DFlash 組 log 確認原生引擎載入並掛上 RadixArk `cb9d9b2`、4-bit/group 64 草稿，`kind=dflash2`、block 4、adaptive。oMLX 載入行的模型 `actual` 為 20.86／21.64 GB（關／開），**不是整機或程序峰值**；整機 swap 在測試前後取樣均為 4,597 MB，不代表測試期間完全沒有換頁。程式碼與文章均達 256-token 上限；這是小樣本速度探針，不是程式測試通過率。

- **Raw JSON：直接解析 6/8、內容完全正確 4/8。** 兩題被 Markdown 包住；另外兩題可解析但欄名或文字值不符。此組沒有 `response_format` 或去除外殼。
- **嚴格 JSON Schema：1/1。** xgrammar 已初始化；即使提示要求把 `total` 寫成字串，回覆仍符合 schema 並給出正確整數。**工具回填：1/1。** 收到兩個正確的庫存查詢，回填後第二輪給出正確總數。
- **冷文件擷取：0/1。** 11,262 prompt tokens，17.56 秒正常結束但沒有回傳要求的正確裸整數。未跑引文的 38K 文件或 42 項題庫，也未用 DFlash off 對照格式或檢索，不能把錯誤歸因於 DFlash。

rc1 測試程序退出後已用原 LaunchAgent 恢復 `:8080` 的 Splash；未改 Agent 路由。這組合**可在本機運行，但尚不足以取代主力**。若使用於結構化流程，啟用 schema 並保留應用端驗證；對長文擷取先加可核對的回歸用例。

測試用 oMLX 安裝映像、快取與 oldcai 本機權重已清除；上方固定 revision 與下方逐題結果保留。

## 同權重 Splash 1.7.8 與 oMLX 0.8.6rc1：嚴格 JSON Schema Agent 對照

兩邊使用相同的 `oldcai@426d6b8` 主分片、`RadixArk@cb9d9b2` 草稿與 staging 資料夾。oldcai 未附 Splash 必需的 fast tokenizer；補的是逐檔核對過的 Qwen 原版 `tokenizer-compat/`，沒有重打包權重。Splash 初次掃描不跟隨 tokenizer 子目錄連結，換成實際目錄加逐檔連結後載入成功。兩組都是原生後端、16K、單併發、SSD PLE、thinking 關、`temperature=0`、seed 42；oMLX 記錄 DFlash2 實際掛載，Splash 由固定 draft 啟動參數和 `tok/cycle > 1` 確認有推測解碼。

測試沿用 [Splash 評測的天氣＋換匯及 `tool_choice=none` 題](../../../tmp/qwen4-eval/splash-comparison/bench_splash.py#L730-L829)，各加嚴格 Schema 的最終交卷。早期的 [Block 4](../../../tmp/qwen4-eval/flint-comparison/qwen4-udiq4xs-block4-agent.jsonl) 只保留結果及工具輸出預覽，原始檔案與 grader 已刪除；三個跨檔除錯題依可見檔名、案例名及契約**重建**，不是原版 Block 4 成績。每題每引擎重複三次，最終交卷兩次非串流、一次 SSE 串流。工具輪用嚴格函式參數 schema 並由客戶端驗證，最終交卷另用 `response_format.json_schema.strict: true`；未測同一輪同時產生工具呼叫與約束答案。

| 判準 | Splash + DFlash2 | oMLX + DFlash2 |
| --- | ---: | ---: |
| 最終 JSON Schema 通過（非串流／串流） | 15/15（10/10、5/5） | 15/15（10/10、5/5） |
| 已保留的工具題端到端通過 | 6/6 | 6/6 |
| 工具參數驗證通過／實際工具執行錯誤 | 88/88／0 | 93/93／0 |
| 重建除錯題修好（公開及隱藏測試全過） | 3/9 | 0/9 |
| 重建除錯題端到端通過（含收尾） | 1/9 | 0/9 |
| 重建題碰到 8 輪工具上限 | 5/9 | 6/9 |
| 15 次任務耗時合計（不含載入） | 114.49 s | 307.45 s |

- **`agent_cache_ttl`**：兩邊每次公開 3/3、隱藏 5/6，都沒過標籤去重與保存。
- **`agent_config_validator`**：Splash 三次都修到公開 3/3、隱藏 9/9，兩次達工具輪上限後才由驗證器要求結構化交卷；oMLX 三次都未改檔，公開 0/3、隱藏 1/9。只看 Schema 會漏掉這個差異。
- **`agent_expr_eval`**：Splash 未修好（公開 0/3、隱藏 0/8）；oMLX 接近修好（公開 2/3、隱藏 8/8），但 `-2 ** 2` 優先順序仍錯，兩邊都在第 8 輪達上限。
- **耗時解讀**：天氣＋換匯成功案例中位數 Splash 2.17 s、oMLX 4.44 s。Splash 日誌有 RAM 前綴命中，即使已關 SSD KV；oMLX 此場延用前一輪的 `--no-cache`，且兩引擎的生成長度、終止路徑不同。耗時只代表這次配置的流程時間，不能當成純 decode 或同快取條件的效能比。

**判斷**：兩個引擎的嚴格 JSON 和這組工具 I/O 都穩定；多輪除錯的正確性與收斂未達無人值守門檻。驗證公開／隱藏測試、工具重複與回合上限，不以合規 JSON 代替成功條件。測試時停止原 LaunchAgent，測完恢復並實際驗證 `:8080` 原 `qwen4` 推論；未改路由。

[Splash 逐題結果](../../../tmp/qwen4-eval/omlx-rc1-test/agent-compare/splash-agent.jsonl) · [oMLX 逐題結果](../../../tmp/qwen4-eval/omlx-rc1-test/agent-compare/omlx-agent.jsonl)

### oMLX 前綴快取重跑

同一份五題、各三次，沿用主／草稿權重、取樣、16K、單併發、工具 8 輪與最終 JSON 256-token 上限。只改 oMLX 前綴快取設定：RAM hot cache 1 GB、SSD 上限 8 GB，啟動從空目錄開始。DFlash2 仍掛載。舊 Splash、oMLX 關快取基準未覆寫，重跑後兩份結果 SHA-256 均重新核對。

| 判準 | Splash 原測 | oMLX 關快取 | oMLX 開快取 |
| --- | ---: | ---: | ---: |
| 15 次任務合計（不含載入） | 114.49 s | 307.45 s | 195.31 s |
| 天氣＋換匯任務中位數 | 2.17 s | 4.44 s | 2.83 s |
| 最終 JSON Schema 通過 | 15/15 | 15/15 | 14/15 |
| 保留工具題端到端通過 | 6/6 | 6/6 | 6/6 |
| 重建除錯題修好（公開及隱藏測試全過） | 3/9 | 0/9 | 3/9 |
| 重建除錯題修好且正常收尾 | 1/9 | 0/9 | 0/9 |
| 重建題碰到 8 輪工具上限 | 5/9 | 6/9 | 7/9 |

- 開快取後 **86/93 請求命中，命中 110,699／133,193 輸入 tokens（83.1%）**，任務合計比關快取省 36.5%；三輪分別用 72.14、64.71、58.45 秒。API 的 cached tokens 不區分 RAM 與 SSD 命中。
- 唯一 Schema 未過是第一輪 `agent_cache_ttl` 的最終交卷用盡 256 tokens（`finish_reason=length`，非 HTTP 或 SSE 錯誤）。94 次工具參數驗證均通過，無執行錯誤。
- 設定驗證三次都修到全過，但三次皆達輪數上限。開快取組生成 12,412 tokens，關快取為 9,420；輸出路徑也有差異，不能把品質變化或總耗時完全歸因於前綴重用。此配置下 oMLX 仍花了 Splash 的 1.71 倍時間，兩組快取實作與設定並未完全等同。

測後復原 `:8080` 原 Splash LaunchAgent，原 `qwen4` 推論再次通過，未改路由。[開快取逐題結果](../../../tmp/qwen4-eval/omlx-rc1-test/agent-compare/omlx-cached-agent.jsonl)

[old]: https://huggingface.co/oldcai/Qwen4-35B-A3B-Uncensored-oQ4e-mtp/blob/426d6b8325a4517165c8fe51b39a1d27cf4c482b/README.md
[old-tree]: https://huggingface.co/api/models/oldcai/Qwen4-35B-A3B-Uncensored-oQ4e-mtp/tree/426d6b8325a4517165c8fe51b39a1d27cf4c482b?recursive=true
[old-inputs]: https://huggingface.co/oldcai/Qwen4-35B-A3B-Uncensored-oQ4e-mtp/blob/426d6b8325a4517165c8fe51b39a1d27cf4c482b/evidence/bf16-rebuild/inputs.json
[old-run]: https://huggingface.co/oldcai/Qwen4-35B-A3B-Uncensored-oQ4e-mtp/blob/426d6b8325a4517165c8fe51b39a1d27cf4c482b/evidence/quantization/oq_run.json
[jj-tree]: https://huggingface.co/api/models/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e/tree/84c42e3479ac9d812b433197b3a005f2da5df540
[qwen-tree]: https://huggingface.co/api/models/Qwen/Qwen4-35B-A3B/tree/c06f0c19d9411aba77f8d5948f69ae825c7161cb
[open]: https://huggingface.co/OpenUncensored/Qwen4-35B-A3B-Uncensored/tree/5b438b32b6332ddaafd8ce9a61ff52c86c2dfcff
[dsif]: https://huggingface.co/dsif2012/Qwen4-35B-A3B-Uncensored-oQ4e-mtp/blob/2c74665d3081bfaff5ffab148e6cc79c4fde6376/README.md
[dsif-tree]: https://huggingface.co/api/models/dsif2012/Qwen4-35B-A3B-Uncensored-oQ4e-mtp/tree/2c74665d3081bfaff5ffab148e6cc79c4fde6376
[chung]: https://huggingface.co/Chungulus/Qwen4-35B-A3B-Uncensored-MLX-oQ4e-MTP/blob/36af7214e69fd3c7072796a11befefe0e424bdfc/README.md
[chung-tree]: https://huggingface.co/api/models/Chungulus/Qwen4-35B-A3B-Uncensored-MLX-oQ4e-MTP/tree/36af7214e69fd3c7072796a11befefe0e424bdfc
[chung-config]: https://huggingface.co/Chungulus/Qwen4-35B-A3B-Uncensored-MLX-oQ4e-MTP/blob/36af7214e69fd3c7072796a11befefe0e424bdfc/config.json
[chung-bench]: https://omlx.ai/benchmarks/performance/oacprtm1
[chung4]: https://huggingface.co/Chungulus/Qwen4-35B-A3B-Uncensored-MLX-4bit/blob/13ee798ba1488205301c5f06346740f759552671/README.md
[chung4-tree]: https://huggingface.co/api/models/Chungulus/Qwen4-35B-A3B-Uncensored-MLX-4bit/tree/13ee798ba1488205301c5f06346740f759552671?recursive=true
[atomic]: https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-MLX-AD-4bit/blob/eb5bbd49cd6fdd1474395e621c7ef3856ee22d3d/README.md
[atomic-tree]: https://huggingface.co/api/models/AtomicChat/Qwen4-35B-A3B-Uncensored-MLX-AD-4bit/tree/eb5bbd49cd6fdd1474395e621c7ef3856ee22d3d
[m4-48]: https://omlx.ai/benchmarks/performance/o4ew6rj8
[unverified-rc]: https://omlx.ai/benchmarks/performance/mk2ydmw5
[rc]: https://github.com/jundot/omlx/releases/tag/v0.8.6rc1#dflash-for-qwen4
[pr]: https://github.com/jundot/omlx/pull/5941
[pr-48]: https://github.com/jundot/omlx/pull/5941#issuecomment-7418417809
[gate]: https://github.com/jundot/omlx/blob/v0.8.6rc1/omlx/utils/model_loading.py#L1473-L1500
[attach]: https://github.com/jundot/omlx/blob/v0.8.6rc1/omlx/engine_pool.py#L4689-L4736
[dflash-doc]: https://github.com/jundot/omlx/blob/v0.8.6rc1/docs/experimental/dflash_mlx_integration.md
[draft]: https://huggingface.co/api/models/RadixArk/Qwen4-35B-A3B-Dflash2/tree/cb9d9b21871526620506c9a6fb4d3f5ffff1bdc7
[x-dlife]: https://x.com/Dlife2026/status/2129921334570607051
[x-aurea]: https://x.com/AureaLibe/status/2129198757082480772
