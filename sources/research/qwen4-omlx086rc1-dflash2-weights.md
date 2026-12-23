# 現用 Qwen4 oQ4e 能否改用 oMLX 0.8.6rc1 + DFlash2？

**首選：保留現用 JJchih oQ4e 與 RadixArk 草稿，另測 oMLX 原生 VLM 路徑，不先換成 oQ6e。** 已確認本機有完整權重，且公開發行支援相同目標架構與草稿；沒有宣稱此模型在本機已通過 RC 推論。

**查核範圍**：本機程序、唯讀 API、模型快取，以及上游發行紀錄、模型卡、Hugging Face 檔案樹和 oMLX 公開基準。未下載權重、安裝或啟停服務。下表的「權重」是該 revision 中 `.safetensors` 檔案的大小合計；「整倉」另含設定、tokenizer、模型卡等檔案，不是執行期記憶體，也不計版本歷史與本機快取重複佔用。GB 為十進位，GiB 為二進位。

## 一、目標模型：同檔位不等於同權重

| Hugging Face 完整 ID | 固定 revision | 權重分片／大小 | 整倉 bytes |
| --- | --- | ---: | ---: |
| `JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e`（權重初次上傳） | [`84c42e3479ac9d812b433197b3a005f2da5df540`][jj4-old-tree] | 7／35,215,477,491 B（35.22 GB／32.80 GiB） | 35,256,759,141 |
| `JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e`（查核時 `main`） | [`10792c02ca4e5d6b1032d55cae0b39cddebeb45e`][jj4-tree] | 7／35,215,477,491 B（35.22 GB／32.80 GiB） | 35,270,408,208 |
| `JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ6e`（查核時 `main`） | [`497f1213a586af2bf32a2347a18d264a9cf73736`][jj6-tree] | 10／48,717,122,661 B（48.72 GB／45.37 GiB） | 48,772,052,388 |
| `mlx-community/Qwen4-35B-A3B-oQ4e-mtp`（原發布，oMLX PR 實測） | [`1818a053e7a73515b84be7661dd628c4db7e375f`][m4-old-tree] | 7／35,215,477,491 B（35.22 GB／32.80 GiB） | 35,221,034,290 |
| `mlx-community/Qwen4-35B-A3B-oQ4e-mtp`（MTP 更新後，查核時 `main`） | [`b2ba2a33a33b9885ec2795ad418bcf54735499d1`][m4-tree] | 7／35,215,477,491 B（35.22 GB／32.80 GiB） | 35,221,034,500 |
| `mlx-community/Qwen4-35B-A3B-oQ6e-mtp`（原發布） | [`4d0d781bd280aa98bddad170406e1837d10f01ce`][m6-old-tree] | 10／48,717,122,661 B（48.72 GB／45.37 GiB） | 48,722,679,396 |
| `mlx-community/Qwen4-35B-A3B-oQ6e-mtp`（MTP 更新後，查核時 `main`） | [`d60cd0314fde847dc6e2eae7ed757006fefbb7ed`][m6-tree] | 10／48,717,122,661 B（48.72 GB／45.37 GiB） | 48,722,679,606 |

**JJchih 衍生線。** 兩個 Uncensored 版本都由 [`OpenUncensored/Qwen4-35B-A3B-Uncensored@0b86787a3396095bc19ab2746ac58040ee53cc01`][ou] 直接量化，JJchih 記錄的基礎來源是 [`Qwen/Qwen4-35B-A3B@849378c8db0d4537b7c6731738147378729d8920`][qwen]。OpenUncensored 發布者稱原版第 8–33 層共 78 個張量經方向消融；JJchih 卡片記錄兩檔都用 oMLX 0.8.5 `quantize_oq_streaming`、oQe MLX affine 混合精度、保留內建 MTP；另附的繁中控制是推論配置，不是繁中微調。勿和 JJchih 未消融的同名檔位混淆：[`JJchih/Qwen4-35B-A3B-zhTW-oQ4e@4186e599ba740dbf37b718e9a56a61a6db4dc26b`][jj-stock4] 與 [`JJchih/Qwen4-35B-A3B-zhTW-oQ6e@f9af2fcd4f3b9eb94dd4de012026ae5f69b59891`][jj-stock6] 直接基於原版 Qwen，分片總大小分別也一樣。來源：[JJchih oQ4e 卡][jj4-card]、[oQ6e 卡][jj6-card]、[OpenUncensored 卡][ou]。

- **JJchih oQ4e 固定版本差異**：`84c42e3` 和 `10792c0` 的 7 個分片 LFS OID 都相同，權重索引的 Git blob OID 也相同（`44dc49fe55b3d802aa2d12f9a8b104d17f2347a5`）；但設定不是同一份。`84c42e3` 卡記錄 Splash 1.7.7 + RadixArk `cb9d9b2` 的 8K 短測，且未開繁中遮罩。後續 [`5b61970`][jj4-integrate] 加入 oMLX 自動繁中整合，`10792c0` 卡記錄的是 **oMLX 0.8.5** 的兩項短文字載入／推論測試，沒有記錄 **0.8.6rc1 + DFlash2** 的測試。模型卡明說 Uncensored **oQ6e 未獨立載入或推論驗證**。來源：[舊卡][jj4-old-card]、[新卡][jj4-card]、[oQ6e 卡][jj6-card]、[舊樹][jj4-old-tree]、[新樹][jj4-tree]。
- **oMLX 維護者的原版量化**：上述 `mlx-community` 兩個 `-mtp` 倉由 oMLX 維護者 [Jundot][maintainer] 上傳及更新，模型卡標示直接量化原版 `Qwen/Qwen4-35B-A3B`，不是 JJchih／OpenUncensored。兩卡皆記錄 oMLX 0.8.5 oQe，並標示 tokenizer／對話渲染需 `Trust Remote Code`。模型卡估算單是權重，SSD N-gram Offload 前後，oQ4e 由 35.2 GB 降到 22.4 GB（12.8 GB 表留 SSD），oQ6e 由 48.7 GB 降到 30.8 GB（17.9 GB 表留 SSD）；不含 KV cache 或執行緩衝。兩倉均在 12 月 7 日更新 MTP；四位元的第 3、4、7 分片，以及六位元的第 4、5、10 分片，更新前後 LFS OID 不同，雖然總大小未變。只有模型卡／提交說明指出改的是 MTP head；檔案雜湊本身不會告訴我們改的是哪些張量。來源：[oQ4e 卡][m4-card]、[oQ6e 卡][m6-card]、[oQ4e 更新][m4-update]、[oQ6e 更新][m6-update]、[Hugging Face / Jundot 的首發說明][hf-blog]。
- **同大小不是同一份權重**：逐分片比對樹中的 LFS OID，Uncensored oQ4e 與 `mlx-community` oQ4e 只有第 1–2 分片相同（2/7），Uncensored oQ6e 與 `mlx-community` oQ6e 只有第 1–3 分片相同（3/10）；對 `mlx-community` 原發布或更新後 revision 比對，結論都一樣。完整權重因此不能視為可互換，也不能只靠索引、總大小或 `oQ6e` 名稱認定同一份 checkpoint。

## 二、官方驗證組合與 RadixArk 草稿

- [oMLX 0.8.6rc1 發行說明][rc] 的效能表用 **Qwen4-35B-A3B-oQ4e**（不是 oQ6e），比較 0.8.5 Lightning MTP 與 RC DFlash，指定草稿 `RadixArk/Qwen4-35B-A3B-Dflash2`。發行表沒有列目標 revision；另外，[原生 DFlash 支援 PR #5941][pr] 明確記錄它自己的驗證組合：`mlx-community/Qwen4-35B-A3B-oQ4e-mtp@1818a053e7a73515b84be7661dd628c4db7e375f` + `RadixArk/Qwen4-35B-A3B-Dflash2@cb9d9b21871526620506c9a6fb4d3f5ffff1bdc7`，M5 Pro 20 核 GPU／64 GiB、SSD PLE、8K、greedy、草稿線性權重以 4-bit affine／group 64 執行。這是可核對到確切 revision 的實測，不等於發行表替自己指定了同一個目標 revision。
- 公開草稿的精確 ID 為 **`RadixArk/Qwen4-35B-A3B-Dflash2`**，不是 `-mtp` 目標模型。PR 的 [`cb9d9b21871526620506c9a6fb4d3f5ffff1bdc7`][draft-old-tree] 與查核時 `main` [`162f0a55c9d0649a91eaf7d4514df15f6c5c95c8`][draft-tree] 的 `config.json` Git blob 與單一 BF16 `model.safetensors` 的 LFS SHA-256 均相同；差在授權／模型卡。權重精確為 **790,326,352 B（790.33 MB／753.71 MiB）**，SHA-256 `50dd263ecee4e8e8ec26c1a7c3d3b9630450305483c35cad2f4b60cb7ad3dc9d`，兩版整倉分別為 790,333,844 B、790,345,432 B。RadixArk 的模型卡列 395,158,784 個 BF16 參數、5 層、2,048-token 滑窗，並以原版 Qwen4 的 RadixArk NVFP4 目標在 SGLang 評測；不是用 JJchih 或 MLX 量化目標評測。來源：[模型卡][draft-card]、[config][draft-config]、[提交紀錄][draft-commits]。

## 三、公開 oQ6e 基準：可證明同設定，不能證明是同一人或同權重

以下都是 oMLX 社群頁上 **M5 Max 40 核 GPU／128 GB**、顯示目標名 `Qwen4-35B-A3B-oQ6e-mtp` 的原始紀錄，不是引文所述的 42 項比較：

| 公開紀錄 | 引擎／條件 | 生成（TG） |
| --- | --- | ---: |
| [1j5er3bq][bench16] ／ [0ahymz7h][bench8] | 12/07，`v0.8.6rc1`、macOS 27.2.1、Python、DFlash 開／MTP 關、`adaptive`、PLE SSD 關、TurboQuant KV 關、thinking 開且設 8,192 budget、`temp=1`／`top_p=0.95`／`top_k=20` | 16K：195.2 tok/s；8K：184.0 tok/s |
| [lmntrd65][bench-next] | 12/08，`v0.8.6rc1`、macOS 27.0、Python、DFlash 開／MTP 關、`adaptive`、PLE SSD 關、TurboQuant KV 關；是另一筆設定，不是前組同 recipe | 16K：200.9 tok/s |
| [j0yy26ad][bench-mtp4] ／ [l7wmxg3c][bench-mtp8] | 12/07，`v0.8.6rc1`、macOS 27.2.1、Python、PLE SSD 開、MTP 開；雖填了 `dflash_draft_model`，**`dflash_enabled=false`** | 4K：135.4 tok/s；8K：151.2 tok/s |
| [wwkb5nm9][bench-stable] | 12/06，`v0.8.5`、macOS 27.2.1、Python、MTP 開、DFlash 關、TurboQuant KV 4-bit、PLE SSD 關 | 4K：117.6 tok/s |

- **Recipe 身分可核對**：首列兩筆互列為同一個 benchmark session，且頁面的 `Recipe → Copy` 字串逐字相同；整行 `omlx-recipe:1:…` 的 SHA-256 為 `8c581b38e133a5e27d4c50349696181a50e2b434a9f4a6eeb252da6af5c8d15c`。兩筆 MTP RC 紀錄也互列同一 session，但同組字串的 SHA-256 為另一值 `f598b609d15e2331cc4bd242cb6f245463a73ae638588ebaa772f7972b364541`。依 [oMLX 0.8.6rc1 recipe 編碼原始碼][codec]，這是可解碼的設定快照、不是權重或使用者指紋。首列解碼後草稿名稱只有 `Qwen4-35B-A3B-Dflash2`，沒有帳號命名空間或 revision；與官方指定 RadixArk 版同名，但這個欄位無法證明實際草稿檔案的 hash。
- **權重身分無法證實**：已核對的紀錄顯示目標短名，未公布 HF `組織/倉庫`、revision、分片 SHA-256 或原始模型路徑。短名和 Jundot 的 `mlx-community/Qwen4-35B-A3B-oQ6e-mtp` 一致，因此它是可對照的同名公開權重，但不能把其中任一 revision（包括 12/07 MTP 更新前後）寫成榜單確定用的權重，更不能等同 JJchih 版。[RC 上傳程式碼][upload]以模型短名與設定送出資料，草稿名稱只留 basename；提交群組識別的是一批結果，不是檔案或人員證明。
- **發帖者身分無法證實**：引文把 42 項三方測試歸給 `@user_101524`，未附可核對的 oMLX 報告連結、權重 revision 或雜湊；上述社群頁也未公布可連回該帳號的資料。oMLX [維護者說明][privacy]與 [RC 上傳程式碼][upload]表明社群 benchmark 是應用程式上傳的硬體／模型資料；程式可生成管理用的機器雜湊，而非公開社群帳號。相同硬體、日期、量化標籤、速度相近，甚至相同 recipe，都不能證明跨 session 或跨引擎出自同一人。這些公開紀錄能證明有 oQ6e 短名的 RC DFlash 實測，但不能替引文補上確切 checkpoint，也不能把榜單數值當成該 42 項比較的原始資料。

另有一個更接近的[公開 Uncensored-oQ6e 紀錄](https://omlx.ai/benchmarks/performance/jrs1s9xq)：M5 Max 40 核／128 GB、RC + DFlash、8K Python、PLE 常駐，212.4 tok/s、程序峰值 footprint 49.19 GB。它同樣未公開 HF namespace 或 revision，且 recipe 關閉 grammar，不能支持 42 項比較的 Raw JSON 結論。也不能拿 PLE 常駐的記憶體數值預測本機 PLE offload 的結果。

## 四、本機可測組合與順序

- **現在跑的不是 oQ6e。** M4 Pro 48 GiB 的 `127.0.0.1:8080/v1/models` 回傳 `qwen4` 和 `JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e`；程序為 Splash 1.7.8，128K、併發 2、預算 32 GiB。已查到它的 manifest 指向本機完整且可讀的 `84c42e3` 主模型 snapshot（7 個分片）與 `cb9d9b2` 草稿。未在執行程序或標準安裝位置找到 oMLX。參考[啟動腳本](../../../tmp/qwen4-eval/start-qwen4-splash.sh#L9)和 [128K 啟動記錄](../../../tmp/qwen4-eval/qwen4-splash-service.log#L6053-L6077)。
- **同檔比較優先。** 將 `84c42e3` 的 Hugging Face snapshot 作為 oMLX 測試 model root 下的子目錄連結，而不是指向 Splash 的 `.resolved` 目錄。DFlash draft 指向 `cb9d9b2` 的絕對 snapshot 路徑。用 [RC 的獨立 base path](https://github.com/jundot/omlx/blob/v0.8.6rc1/omlx/cli.py#L1486-L1491)、`127.0.0.1:8000` 和原生 VLM，不選外接 Splash 或 Transformers；測試與現用服務分時載入，避免兩套大模型同時吃 unified memory。先用 8K、單併發、SSD N-gram Offload（`qwen4_ple_ssd_offload=true`）；只啟用 DFlash，關 Lightning MTP、VLM MTP 和 MoE expert offload。確認 log 出現 `DFlash drafter attached to engine`，或在新版 Benchmark 查看實際掛載結果；載入失敗時，模型仍可能回覆但沒有 DFlash。[DFlash 設定與互斥項](https://github.com/jundot/omlx/blob/v0.8.6rc1/docs/experimental/dflash_mlx_integration.md) · [掛載失敗處理](https://github.com/jundot/omlx/blob/v0.8.6rc1/omlx/engine_pool.py#L4689-L4736) · [Benchmark](https://github.com/jundot/omlx/pull/6039)
- **舊 snapshot 不一定能在不執行自訂 tokenizer 程式碼的情況下直接載入。** `84c42e3` 的根目錄沒有 `tokenizer.json`，原生 tokenizer 和 fast tokenizer 分屬根目錄與 `tokenizer-compat/`。如果 RC 的原生載入遇到 tokenizer 問題，另建測試用 `10792c0` 包裝：沿用七片權重及索引，只補齊新版的根目錄 tokenizer、模板、generation config 及 `tokenizer-compat/chat_template.jinja` 等變更，不改現行 cache／部署。新版有發布者的 0.8.5 短測，但加入繁中系統提示與 `suppress_tokens`；若只給 oMLX 用新版包裝，要標記為**同權重、不同包裝**，不能把所有輸出差異歸因於引擎。若需排查是引擎還是 JJchih 包裝，拿 #5941 的 `mlx-community` oQ4e `1818a05` 作獨立對照。[包裝變更][jj4-integrate] · [新模型卡][jj4-card] · [原版架構支援](https://github.com/jundot/omlx/pull/5921)
- **6-bit 是第二階段。** 同來源首選 JJchih `497f121`，比現用權重多 13.50 GB，主模型加原始草稿檔約 49.51 GB／46.11 GiB（磁碟，非 RSS）。PLE offload 可能使 48 GiB 可跑短上下文，但該 revision 沒有獨立載入實證；不要從 128K 或「與現行並跑」開始。先確認 8K 的程序峰值、整機記憶體壓力與 swap，再增加上下文。它也不是原文可驗證的同一份 oQ6e。

### Agent 放行條件

1. 固定主模型包裝、草稿、提示、取樣、thinking、輸出上限和併發；先以 thinking off／`temperature=0` 對照 Splash 1.7.8、oMLX RC DFlash on/off。如需重做原文三組，再加 oMLX 0.8.5 + Lightning MTP，別把模型檔裡有 MTP 當成已啟用。速度組另記 decode tok/s、TTFT 與完工時間；記錄兩個後端是否對同一草稿採不同載入精度。
2. Raw JSON 用同一提示、不傳 `response_format`，直接解析整段 `message.content`，不去 Markdown、不擷取子字串，另驗欄位型別、值和 `finish_reason`。再獨立測 `response_format.type=json_schema`、串流與非串流；不要把 grammar 強制後的通過記成 prompt-only 通過。RC 修正 Qwen4 原生 thinking 標記和 JSON grammar 的銜接，但 [#5964](https://github.com/jundot/omlx/pull/5964) 的實測使用 MTP，未驗本機組合，也未測 tool calls 與 schema 共用。
3. 工具測試記名、參數、回填後下一輪和最終數值；日常 Agent 的 thinking 設定另開一組。短測通過後，以能容納 38K 輸入的設定做零 prefix-cache 命中的冷文件擷取，分開記 TTFT、完工時間與正確性，再決定是否試 128K 或切換現行路由。

[jj4-old-tree]: https://huggingface.co/api/models/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e/tree/84c42e3479ac9d812b433197b3a005f2da5df540?recursive=true
[jj4-tree]: https://huggingface.co/api/models/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e/tree/10792c02ca4e5d6b1032d55cae0b39cddebeb45e?recursive=true
[jj6-tree]: https://huggingface.co/api/models/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ6e/tree/497f1213a586af2bf32a2347a18d264a9cf73736?recursive=true
[m4-old-tree]: https://huggingface.co/api/models/mlx-community/Qwen4-35B-A3B-oQ4e-mtp/tree/1818a053e7a73515b84be7661dd628c4db7e375f?recursive=true
[m4-tree]: https://huggingface.co/api/models/mlx-community/Qwen4-35B-A3B-oQ4e-mtp/tree/b2ba2a33a33b9885ec2795ad418bcf54735499d1?recursive=true
[m6-old-tree]: https://huggingface.co/api/models/mlx-community/Qwen4-35B-A3B-oQ6e-mtp/tree/4d0d781bd280aa98bddad170406e1837d10f01ce?recursive=true
[m6-tree]: https://huggingface.co/api/models/mlx-community/Qwen4-35B-A3B-oQ6e-mtp/tree/d60cd0314fde847dc6e2eae7ed757006fefbb7ed?recursive=true
[jj4-old-card]: https://huggingface.co/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e/blob/84c42e3479ac9d812b433197b3a005f2da5df540/README.md
[jj4-card]: https://huggingface.co/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e/blob/10792c02ca4e5d6b1032d55cae0b39cddebeb45e/README.md
[jj6-card]: https://huggingface.co/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ6e/blob/497f1213a586af2bf32a2347a18d264a9cf73736/README.md
[jj4-integrate]: https://huggingface.co/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e/commit/5b61970549e0aabb9a7643da6d3ae6f5a179845c
[jj-stock4]: https://huggingface.co/JJchih/Qwen4-35B-A3B-zhTW-oQ4e/tree/4186e599ba740dbf37b718e9a56a61a6db4dc26b
[jj-stock6]: https://huggingface.co/JJchih/Qwen4-35B-A3B-zhTW-oQ6e/tree/f9af2fcd4f3b9eb94dd4de012026ae5f69b59891
[ou]: https://huggingface.co/OpenUncensored/Qwen4-35B-A3B-Uncensored/blob/0b86787a3396095bc19ab2746ac58040ee53cc01/README.md
[qwen]: https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/849378c8db0d4537b7c6731738147378729d8920
[maintainer]: https://huggingface.co/Jundot
[m4-card]: https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp/blob/b2ba2a33a33b9885ec2795ad418bcf54735499d1/README.md
[m6-card]: https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ6e-mtp/blob/d60cd0314fde847dc6e2eae7ed757006fefbb7ed/README.md
[m4-update]: https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp/commit/b2ba2a33a33b9885ec2795ad418bcf54735499d1
[m6-update]: https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ6e-mtp/commit/d60cd0314fde847dc6e2eae7ed757006fefbb7ed
[hf-blog]: https://huggingface.co/blog/qwen4#mlx
[rc]: https://github.com/jundot/omlx/releases/tag/v0.8.6rc1#dflash-for-qwen4
[pr]: https://github.com/jundot/omlx/pull/5941
[draft-old-tree]: https://huggingface.co/api/models/RadixArk/Qwen4-35B-A3B-Dflash2/tree/cb9d9b21871526620506c9a6fb4d3f5ffff1bdc7
[draft-tree]: https://huggingface.co/api/models/RadixArk/Qwen4-35B-A3B-Dflash2/tree/162f0a55c9d0649a91eaf7d4514df15f6c5c95c8
[draft-card]: https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/blob/162f0a55c9d0649a91eaf7d4514df15f6c5c95c8/README.md
[draft-config]: https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/blob/cb9d9b21871526620506c9a6fb4d3f5ffff1bdc7/config.json
[draft-commits]: https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/commits/main
[bench16]: https://omlx.ai/benchmarks/performance/1j5er3bq
[bench8]: https://omlx.ai/benchmarks/performance/0ahymz7h
[bench-next]: https://omlx.ai/benchmarks/performance/lmntrd65
[bench-mtp4]: https://omlx.ai/benchmarks/performance/j0yy26ad
[bench-mtp8]: https://omlx.ai/benchmarks/performance/l7wmxg3c
[bench-stable]: https://omlx.ai/benchmarks/performance/wwkb5nm9
[codec]: https://github.com/jundot/omlx/blob/v0.8.6rc1/omlx/admin/recipe.py
[upload]: https://github.com/jundot/omlx/blob/v0.8.6rc1/omlx/admin/benchmark.py#L1844-L2016
[privacy]: https://github.com/jundot/omlx/discussions/1914
