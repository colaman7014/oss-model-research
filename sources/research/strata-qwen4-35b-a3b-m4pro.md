# Strata + Qwen4-35B-A3B（含 UD-Q8_K_XL 與 DSH）：Apple M4 Pro 48 GB 本機實作評估

> **2026-12-23 狀態更新：** 文中的「現行」或「現正」服務指 2026-12-05 評估當時的 `llama.cpp` + `OpenUncensored IQ4_XS`，**現已不再使用**。啟動腳本 `start-qwen4-uncensored.sh` 與文中列為「已快取」的 Qwen4 GGUF 權重都已刪除。`:8080` 現由 Splash 執行 `JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e`。以下實測數據保留原樣。

**結論：這台 Apple M4 Pro 48 GB（16 核 GPU、273 GB/s 統一記憶體頻寬、Metal `recommendedMaxWorkingSetSize` 為 37.44 GiB、macOS 27.3.0）無法重現貼文在 RTX 5090 + 128 GB DDR5 上用 Strata 跑 `UD-Q8_K_XL` 的 200 tok/s decode／6,000 tok/s prefill 體驗。** `UD-Q8_K_XL` 的 trunk 在本機即超過 37.44 GiB Metal 上限，被迫進入 SSD 串流後會直接在現行 Strata `v0.2.27`（引擎 `strata-q4-lite 0.1.74`）觸發已知的 48 層寫死崩潰 bug（[#7874][i7874]）；同時 `v0.2.27` 在 Mac Desktop App 與 GGUF MTP 路徑也仍有阻塞缺陷（[#7981][i7981]、[#7931][i7931]、[#7906][i7906]）。短期建議維持本機已經穩定運作的 `llama.cpp` 路線（並可直接掛上已快取的 `mmproj-BF16.gguf` 補齊視覺）；若要追求 Strata Metal 的原生 MTP 推測解碼（本機推估常駐可達約 **60–85 tok/s**）與 MPP prefill（推估約 **650–900 tok/s**），建議等 **`v0.2.28`** 修完 Mac 相關缺陷後，改用可完全常駐的 `.strata Balanced / Ultra`（或無審查版 [`SC117/Qwen4-35B-A3B-abliterated-Strata`][sc117-strata]）做分時對照實測。

> 本文區分「上游實測／原始碼事實」、「本機已完成的 `llama.cpp` 實測基線」與「依本機硬體規格與 Strata 規則推估的預估值」；**本次未安裝 Strata、未下載新權重，亦未中斷現正服務 `:8080` 的本機模型。**

---

## 一、本機硬體上限與現有 Qwen4 實測基線

### 1. 硬體與 Metal 記憶體上限

| 項目 | 本機實測值（`Mac16,8`） | 貼文測試機（RTX 5090 PC） | 關鍵差異 |
| --- | --- | --- | --- |
| CPU / GPU | Apple M4 Pro 12 核（8P+4E）／16 核 GPU（Metal 4） | 未知 CPU + RTX 5090（1,792 GB/s GDDR7，32 GB VRAM） | 本機不支援 CUDA；需走 Strata `metal` 後端 |
| 記憶體頻寬 | **273 GB/s**（Apple 官方規格） | **1,792 GB/s**（NVIDIA 官方規格） | 頻寬差 **6.56×**，直接決定 MoE 3B decode 天花板 |
| 可用記憶體 | **48 GiB（51.54 GB）**統一記憶體；Metal `recommendedMaxWorkingSetSize` = **37.44 GiB（40.20 GB）**；`vm.vm_page_filecache_min` ≈ **6.47 GB** | 32 GB VRAM + 128 GB DDR5 RAM | Apple Silicon 沒有「VRAM + 第二層大容量 RAM」的分級緩衝；超過 37.44 GiB 就掉到 SSD |
| 作業系統／磁碟 | macOS 27.3.0（Darwin 27.3.0）；可用磁碟 **181 GiB** | Windows 11 25H2 | 本機已支援 macOS 26+ 的 MetalPerformancePrimitives（MPP）快 prefill |

依 Strata Metal 引擎的 [`arena_budget.h`][arena-h]（`kBigMac = 64 GB`）：本機 `phys = 51.54 GB < 64 GB`，系統保留 `arena_keep = max(7.0, 0.15 × 51.54) = 7.73 GB`，因此 **Metal 常駐上限 `resident_cap = min(40.20, 51.54 - 7.73) = 40.20 GB（37.44 GiB）**。

### 2. 本機既有 Qwen4-35B-A3B 實測基線（`llama.cpp`）

本機在 [`qwen4-eval/`][q4eval] 已建置支援 `qwen4` 架構的 `llama-server`（`1.1.0-dev build 128, commit 72a780e`，AppleClang 21.0.0），並已快取兩套模型，均有實測數據：

- **評估當時的常駐服務（`:8080`，現已停用）**：`start-qwen4-uncensored.sh`（已刪除）載入 `bartowski/OpenUncensored_Qwen4-35B-A3B-Uncensored-GGUF:IQ4_XS`（單檔 **32.23 GB / 30.01 GiB**），設 `-c 262144 -fa on -ctk f16 -ctv f16 --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU --no-mmproj`，供 Orca `omp acp` 與 [`muse-bot-kit`][muse-kit] 使用。實測 RSS 約 **35.24 GB（系統 70% RAM）**，[`qwen4-uncensored-service.log`][uncensored-log] 紀錄 23,972 token prompt prefill 為 **450.08 tok/s**、decode 為 **41.90 tok/s**。
- **先前完整評測（`UD-IQ4_XS`）**：[`flint-comparison/run.log`][flint-run] 與 [`summary.json`][flint-sum] 紀錄 `unsloth/Qwen4-35B-A3B-GGUF:UD-IQ4_XS`（雙檔 **20.52 GB / 19.11 GiB** + PLE **11.52 GB / 10.73 GiB**，`-c 131072`、`--no-mmproj`、無 MTP）：
  - **速度**：短提示 decode **44.62–46.01 tok/s**（TTFT 300–448 ms）；長文本 1K／8K／32K／64K prefill 分別為 **453.6 / 461.5 / 449.1 / 425.7 tok/s**（64K TTFT **181.15 秒**），64K decode **40.09 tok/s**，needle **4/4 全過**。
  - **記憶體**：因 PLE 表（10.73 GiB）採 `--lazy-mode on` 留在 SSD，128K 設定下 RSS 僅 **22.39–22.59 GB**（swap 穩定約 13.3–13.4 GB 未上升）。
  - **品質**：14 題標準集 **13/14**（僅 `debug/invoice` 格式誤判）、多輪工具呼叫 **3/3**、繁體中文測驗 **3/3 且無簡體字混雜**。

---

## 二、貼文六大主張逐項核對與本機落地落差

### 1. 速度與 `UD-Q8_K_XL`（貼文：140K 下 decode ~200 tok/s、prefill 6,000 tok/s）

- **模型規格與貼文環境核對**：依 [`Qwen/Qwen4-35B-A3B/config.json`][q4-cfg]，`qwen4_moe_text` 為 40 層（每 4 層 1 層完整注意力 QSA + 3 層 GDN、2 KV heads × 256）、256 experts top-8、原生 1,048,576 context、1 層 MTP、27 層視覺塔。相較 125B / 6B active 的 [Qwen3.8-Flash-Next][qfn]，確約為 1/4 權重與 1/2 啟用參數量。Strata 社群在 RTX 5090 實測 `UD-Q4_K_XL`／`UD-IQ4_XS` 達 raw 233–253 tok/s、MTP 293–388 tok/s、prefill 7,039–9,947 tok/s（[5090 報告][bench-5090]、[#7962][i7962]）；而在 [3× Tesla 32 GB 報告][bench-tesla] 也證實 Strata 支援 `UD-Q8_K_XL`，單張 32 GB 卡約駐留 64% experts、其餘由 RAM 串流。因此貼文在 RTX 5090 + 128 GB DDR5 下的數字（~200 tok/s、prefill 6,000 tok/s）符合該級硬體表現。
- **`UD-Q8_K_XL` 在本機無法常駐且會撞 bug**：
  1. Strata 內建選單（[`qwen4_family.py`][q4-fam]）僅收錄 `UD-Q4_K_XL`、`UD-IQ4_XS`、`UD-IQ3_XXS` 與 `.strata` 三檔（`Compact`/`Balanced`/`Ultra`），**沒有 `UD-Q8_K_XL`**，必須自行準備目錄並以 [`qwen4_split_gguf.py`][split-py] 切出 40 層 trunk 再跑 `iq_pack.py`。
  2. 依本機 Hugging Face 快取內的 Unsloth 樹狀清單（`85a51187...`），`UD-Q8_K_XL` 雙檔分別為 Shard 1 **40.53 GB（37.75 GiB）** 與 Shard 2 PLE Q8_0 **21.76 GB（20.27 GiB）**，下載即佔 **62.29 GB**；加上 Strata 產生的 `trunk40`（3× Tesla 報告實測約 **38.8 GiB**）與 `iq_pack`（約 0.8 GB），磁碟合計約 **102 GB**。
  3. 關鍵是 **38.8 GiB trunk 本身就超過本機 `resident_cap = 37.44 GiB`**（尚未計入 140K `int8` KV 與 GDN 狀態約 1.64 GiB 及工作區 1.5 GiB）。只要無法常駐，Metal 就會啟用 SSD 串流，立即觸發 Strata `v0.2.27` 的 [#7874][i7874]（`ExpertStream::open` 寫死 48 層，讀 40 層 trunk 直接報 `blk.40. has no routed experts` 崩潰）與 [#7849][i7849]（arena 填充提早停止 8 GB）。
- **本機轉跑 4-bit 的預估速度（推估，未實測）**：若改以可完整常駐於 37.44 GiB 內的 4-bit 版本（如 `UD-IQ4_XS`、`UD-Q4_K_XL` 或 `.strata Balanced/Ultra`）在已支援 macOS 27.3 MPP 的環境跑 Strata Metal，受限於 273 GB/s 頻寬，單看無 MTP decode 預期約 **45–55 tok/s**（僅略高於 `llama.cpp` 的 42–46 tok/s），但開通 Strata Metal 的 MTP 推測解碼後預估可升至 **~60–85 tok/s**；prefill 則受惠 MPP 與 `int8` KV（Metal 唯一格式），有望從 `llama.cpp` 的 ~450 tok/s 提升至 **~650–900 tok/s**（對應 140K 冷 prefill 約 **2.5–3.5 分鐘**，仍遠不及 5090 的 ~23 秒）。

### 2. 視覺能力（貼文：2MP 圖約 0.1 秒、媲美 Qwen3.8 Flash Next IQ3_S）

- **Strata 現況坑點**：在 `v0.2.27`（2026-12-04）的 Desktop App 中，勾選「Read pictures」會傳遞錯誤的 `--vision <file>` 參數給只認純旗標 `--vision` 的 `strata` 執行檔導致啟動崩潰（[#7952][i7952]、[#7906][i7906]、[#7981][i7981]）；12 月 5 日的熱修 `Control 0.1.74.4` 先行解決了 Windows／Linux 載入不崩潰的問題，**App 內正式讀圖延至 `0.2.28`**，macOS 也需等下一次 App 更新。
- **Mac 底層實際能力**：[`vision_reader.py`][vis-py] 明確指出 Mac 上 GPU 版 `strata-vision` 單圖耗時 **1 秒以內**（CPU fallback 則需約 **50 秒**）；[`v0.2.26` 發行說明][rel-26] 也已於 M5 Max 測通 `.strata` 三檔的視覺功能（至 32K context）。
- **本機最直接路線**：本機已經快取 [`mmproj-BF16.gguf`][hf-cache]（902.8 MB / 861 MiB）與編譯好的 `llama-mtmd-cli`／`llama-server`（[`server-and-memory.log`][srv-log] 已驗證成功載入並提示建議加上 `--image-min-tokens 1024`）。不需等待 Strata `v0.2.28`，直接在 `llama.cpp` 拿掉 `--no-mmproj` 即可啟用視覺（本機 M4 Pro 16 核 GPU 編碼 2MP 圖片預估約 **0.5–1.5 秒**，較 5090 慢但屬體感極快）。

### 3. NSFW 寬鬆度與無審查版／本機 Muse

- **上游無審查版現況**：截至 2026-12-05，Hugging Face 已有大量 Day-1 無審查／abliterated 權重，涵蓋 GGUF（[`bartowski/OpenUncensored_Qwen4-35B-A3B-Uncensored-GGUF`][hf-uncen-bart]、[`orcarouter/Qwen4-35B-A3B-abliterated-GGUF`][hf-ablit-orca]、`AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF`、`SC117/Qwen4-35B-A3B-abliterated-UD-GGUF`、`synthetic0x/Qwen4-35B-A3B-Heretic-GGUF`）以及 **Strata 原生 `.strata v1.2` 格式**：[`SC117/Qwen4-35B-A3B-abliterated-Strata`][sc117-strata]（針對 `L8–L33` 原位權重移植、`±0 B` 位元大小不變，其自測 Ultra 在 Thinking High 下拒絕率 **0.00%**、`0/40`）。
- **混用陷阱與本機現況**：本機已快取的 `bartowski/OpenUncensored...IQ4_XS.gguf` 是**將 PLE 合併在內的單檔 GGUF**（30.01 GiB），若想直接餵給 Strata，拆出 `trunk40` 時須注意 `--native-dense-gguf` 與 `--ple-gguf` 指向才不會因 tensor 重複而被拒；改用原雙檔架構的 `SC117`（UD-GGUF 或 `.strata`）會乾淨許多。此外，本機其實已透過 `:8080` + [`muse-bot-kit`][muse-kit] + Orca 實作出了「本機無審查 Muse」工作流。

### 4. 日文語言退化（貼文：日／英／簡中混雜）

- **上游驗證為模型原生缺陷**：Hugging Face 官方討論區 [`Qwen/Qwen4-35B-A3B #70`][hf-disc-70] 已在 NVIDIA GB10 上交叉對照 **Infernix（NVFP4）與 Strata（UD-IQ4_XS）** 兩種完全不同的引擎與量化，證實 Qwen4 的語言保真度較 Qwen3.6 明顯退化：德／英／法／西 140 題測試中，Qwen3.6 的非預期漢字污染率為 **0.0%**，而 Qwen4 跨引擎高達 **2.9%–7.1%**（德文關思考時更達 **20%** 夾雜 `适配`、`系统` 等簡體中文詞彙）。這代表**問題在權重本身，換成 Strata 或升到 `UD-Q8_K_XL` 並不能消除**。
- **與本機繁中實測對照**：本機 `UD-IQ4_XS` 在 Block 6 的 3 題繁體中文與台灣常識題（`zh_tw_terms`、`zh_tw_taiwan_fact`、`zh_tw_cs_trap`）全數通過且 `simplified_hits: []`（無簡體字混入），顯示繁體中文／英文／程式受影響程度明顯小於日文與歐語；但若要在日文長篇創作使用，仍必須仰賴強制日文輸出提示詞、logit bias 或等官方補丁模型。

### 5. 「增強模式」弱於 125B QFN（Qwen3.8-Flash-Next）

- **能力天花板與本機現實取捨**：35B（3B active）在低指示下的聯想與劇情發散確實較容易照字面執行，不如 125B（6B active）的 Qwen3.8-Flash-Next。但對這台 **48 GB Mac** 而言，125B QFN 連最小的 `Q2_0`（37.6 GB + ~12 GB overhead ≈ 50 GB）都超過 `37.44 GiB` Metal 常駐上限（見 [`MAC.md`][strata-mac] 與 [`mac_fit.py`][mac-fit]），在 32–48 GB Mac 上只能走 SSD 串流（官方測得 32 GB M4 僅 **~10–14 tok/s**），無法當主力模型日用。
- **Strata 的 Loop (2 steps) 定位**：Strata 在 Mac 上支援 Qwen4 的 [`Loop` 雙步循環轉接器][q4-fam]（`147 MB`、`--loop-passes 2`，且在 `.strata` + Metal 路徑上**可與 MTP 並開**），但 Loop 的設計目標是「用兩遍核心層思考換取更準確的邏輯與更短的思考鏈」，並非補足少量提示詞下的發散想像力；創作發散度仍須透過更明確的分鏡指令或雲端出大綱、本機做執行來補足。

### 6. DSH（DeepSeek Harness Desktop）與「RX 9070 / RTX 5070 也能跑」的誤區

- **DSH 在 macOS 的對應方案**：DeepSeek Harness（`@deepseek-ai/dsh`）支援以 `npx @deepseek-ai/dsh web` 啟動或透過社群桌面封裝（`agent-earth/deepseek-harness-desktop`、`fendouai/deepseek-harness-desktop`、`steven-kid/deepseek-harness-desktop` 提供 Apple Silicon `.dmg`，但多未經 Apple 公證）。本機現有的 **Orca + OMP（`omp acp`）** 即擔綱與 DSH 相同的工具迴圈角色，不必為了測試 Qwen4 而重搭 DSH。
- **為何獨顯 PC 的選包經驗不能套來 Mac**：在 12–16 GB VRAM + 64–128 GB DDR5 的 PC（如 RTX 5070／RX 9070）上，冷專家放進系統 RAM 仍有較高頻寬可用，因此這類機器能靠 Strata 撐住較大或較高 bit 的權重（註：Strata `v0.2.27` 在 AMD 卡上仍有 Windows RX 9070 XT 載入後卡死 [#7967][i7967]、Linux R9700 長工具回合後前綴快取歸零 [#7966][i7966] 等 issue）。反觀 Apple Silicon 只有單一記憶體池，只要超過 `37.44 GiB` 就沒有第二層 RAM 可退，會直接墜崖至 SSD 串流，因此本機選型的第一鐵律是 **「務必讓權重 + KV 留在 37.44 GiB 內」**。

---

## 三、Strata `v0.2.27`（`strata-q4-lite 0.1.74`）於 macOS Metal 之已知缺陷彙整

若近期嘗試在本機安裝 Strata 測試 Qwen4，依 `Niko1221/Strata` 截至 2026-12-05 的公開 issue，會直接遇到以下障礙：

| Issue | 影響範圍 | 具體症狀與本機觸發條件 | 現行狀態（`v0.2.27`） |
| --- | --- | --- | --- |
| [#7874][i7874] | Mac SSD 串流 | `ExpertStream::open` 寫死 48 層，任何 40 層 Qwen4 超過常駐上限（如 `UD-Q8_K_XL`）觸發串流即報 `blk.40. has no routed experts` 停止 | 尚未合入發布版（待 `0.2.28` / 自行編譯） |
| [#7849][i7849] | Mac SSD 串流 | Arena 計算把自配置 chunk 計為系統流失記憶體，導致填充提前停止 ~8 GB，串流暴慢 | 未修復 |
| [#7931][i7931] | Mac + GGUF + MTP | `setup.py` 建好 `mtp-rt` 後刪除 `mtp-q8_0.gguf`，但 Metal 引擎試圖開啟 `<folder>/mtp-q2_0.gguf` 導致啟動失敗（exit 6） | 未修復；暫時解法為 `--drafting off` 或手動打包 `mtp-q2_0.gguf` |
| [#7981][i7981] | Mac Desktop App（`.strata`） | 點擊 Load model 陷入重裝迴圈（`context=0`）、`ownGgufDir` 誤判 `metal/<tier>/` 目錄，且強行傳 `--vision <file>.strata` 導致 exit 2 | 未修復；需改用 Terminal 繞過 App 或等 `0.2.28` |
| [#7906][i7906] / [#7952][i7952] | Desktop App（GGUF 視覺） | 勾選 Read pictures 會改寫為 `--vision <file>`，但 `strata` 只接受無參數 `--vision` | 12/5 `Control 0.1.74.4` 僅修 Win/Linux 載入；App 讀圖與 Mac 更新待 `0.2.28` |
| [#7970][i7970] | `strata serve` + GGUF MTP | 在設定檔 `args` 手寫 `--mtp` 會被 `drafting.apply()` 靜默丟棄，必須寫在 `qwen4_mtp` 欄位 | 已知陷阱；寫設定檔時須避開 |

---

## 四、本機 M4 Pro 48 GB 實作方案比較

| 方案 | 額外磁碟需求 | 128K 記憶體佔用（含 KV） | 能否 Metal 全常駐（≤ 37.44 GiB） | 速度（實測／推估） | 現況評語 |
| --- | --- | --- | --- | --- | --- |
| **1. `llama.cpp` + `OpenUncensored IQ4_XS`（當時現行，已停用）** | 當時 **0 GB**（已快取 32.23 GB；快取現已刪除） | RSS **~35.24 GB**（含 262K FP16 KV） | 可（已實測無 swap 惡化） | 實測 prefill **450 tok/s**、decode **41.9 tok/s** | **目前最穩**；可直接加載 `mmproj-BF16.gguf` 補視覺 |
| **2. `llama.cpp` + `Unsloth UD-IQ4_XS`** | **0 GB**（已快取 32.04 GB） | RSS **~22.59 GB**（PLE lazy mmap） | 可（餘裕極大） | 實測 prefill **426–462 tok/s**、decode **40.1–46.0 tok/s** | 原版高品質且省記憶體，適合長對話＋多工 |
| **3. Strata + `UD-Q8_K_XL`** | **~102 GB**（62.3 GB 下載 + 39.6 GB 轉換） | Shard 1 單獨即 **37.75 GiB**（`trunk40` **38.8 GiB**） | **否**（超過 37.44 GiB，被迫串流） | 無法完成啟動（撞 `#7874`）；即使修好也會因 SSD 串流剩 ~10–15 tok/s | **不建議在本機嘗試** |
| **4. Strata CLI + `UD-IQ4_XS` / `UD-Q4_K_XL`** | **~21–64 GB**（`UD-IQ4_XS` 可共用本機快取免重複下載） | `UD-IQ4_XS` 約 **22–23 GiB**；`UD-Q4_K_XL` 約 **26–27 GiB**（`int8` KV、PLE 放 SSD） | **可** | 推估 prefill **~650–900 tok/s**、decode **~60–85 tok/s**（開 MTP） | 需避開 `#7931`（先 `--drafting off` 或手動轉 `mtp-q2_0.gguf`），適合工程驗證對照 |
| **5. Strata CLI + `.strata Balanced / Ultra`（含 `SC117` 無審查版）** | **~39–46 GB**（含 `PLE-Q4` 與 Mac dense 轉換） | `Balanced` 約 **25.2 GiB**；`Ultra` 約 **32.2 GiB**（`int8` KV、MTP 開） | **可**（`Ultra` 需注意背景不要開大程式） | 推估 prefill **~650–900 tok/s**、decode **~60–85 tok/s**（支援 Loop） | **等待 `v0.2.28` 後的最佳 Strata 目標架構** |

*(註：表列 Strata Mac `.strata` 記憶體係依 [`qwen4_fit.py`][q4-fit] 的 `metal_pool_gib` 算式與 `int8` KV `10,560 B/tok + 1,280 B/tok` 推算；Strata 速度為依本機 `273 GB/s` 頻寬與 M5 Max / M1 Max 上游資料之保守推估，實際數字須待本機實測確認。)*

---

## 五、若要在本機做實際驗證的最小步驟（供後續決定，本次未執行）

1. **路徑 A（零下載、不換引擎，立即補視覺）**：保留現有 `llama.cpp` 路線，直接使用已快取的 [`mmproj-BF16.gguf`][hf-cache]（861 MiB）以 `llama-mtmd-cli` 或為 `:8080` 移除 `--no-mmproj`（加上 `--image-min-tokens 1024`），實測 2MP 圖編碼耗時與多模態對話穩定度。
2. **路徑 B（暫停 `:8080` 後，利用既有快取做 Strata vs `llama.cpp` A/B 實測）**：
   - 僅安裝 Strata Terminal／CLI 與 `strata-q4-lite` Metal 套件（`strata-control` 43.6 MB + `strata-q4-lite-0.1.74-macos-arm64-metal.tar.gz` 2.88 MB），**先不用 Desktop App**（避開 `#7981`、`#7906`）。
   - 復用本機已快取的 `UD-IQ4_XS` 兩檔（額外需約 21 GB 磁碟製作 `trunk40` 與 `iq_pack`），先以 `--drafting off` 避開 `#7931` 驗證純 Metal 引擎在 M4 Pro 上的 prefill（MPP）與 decode；確認常駐無誤後，再手動打包 `mtp-q2_0.gguf` 補測 MTP 加速幅度，測完停用 Strata 並恢復 `:8080` `llama-server`。
3. **路徑 C（等 Strata `v0.2.28` 發布後執行）**：待官方補齊 Mac `Control 0.1.74.4+` 與 `#7981`/`#7931`/`#7906` 修復，直接測試 `.strata Balanced`（或 `SC117` abliterated 版）+ MTP + Vision + Loop 完整體驗。

---

## 參考來源

- **本機檔案與紀錄**：`start-qwen4-uncensored.sh`（已刪除） · [`qwen4-uncensored-service.log`][uncensored-log] · [`flint-comparison/run.log`][flint-run] · [`flint-comparison/summary.json`][flint-sum] · [`server-and-memory.log`][srv-log] · [`muse-bot-kit`][muse-kit] · [`strata-v0.2.19.md`][old-strata] · [`rustingstrata-m4pro.md`][rust-strata]
- **Strata 官方文件與原始碼**：[`Niko1221/Strata v0.2.26`][rel-26] · [`Niko1221/Strata v0.2.27`][rel-27] · [`qwen4_family.py`][q4-fam] · [`qwen4_fit.py`][q4-fit] · [`mac_fit.py`][mac-fit] · [`vision_reader.py`][vis-py] · [`arena_budget.h`][arena-h] · [`qwen4_split_gguf.py`][split-py] · [`MAC.md`][strata-mac]
- **Strata 基準報告與 Issue**：[RTX 5090 `UD-Q4_K_XL` 基準][bench-5090] · [3× Tesla `UD-Q8_K_XL` 基準][bench-tesla] · [#7962 5090 `UD-IQ4_XS`][i7962] · [#7874 Mac 40 層串流崩潰][i7874] · [#7849 Mac arena 少 8 GB][i7849] · [#7931 Mac GGUF MTP 找不到檔案][i7931] · [#7981 Mac App `.strata` 載入失敗][i7981] · [#7906 GGUF Read pictures][i7906] · [#7952 `--vision` 參數崩潰][i7952] · [#7970 `serve` 丟棄 `--mtp`][i7970] · [#7966 R9700 前綴快取歸零][i7966] · [#7967 RX 9070 XT 卡死][i7967]
- **模型與無審查變體**：[`Qwen/Qwen4-35B-A3B config.json`][q4-cfg] · [HF Discussion #70（GB10 多語混雜實測）][hf-disc-70] · [`unsloth/Qwen4-35B-A3B-GGUF`][hf-unsloth] · [`strata-engine/Qwen4-35B-A3B-Strata`][strata-card] · [`SC117/Qwen4-35B-A3B-abliterated-Strata`][sc117-strata] · [`bartowski/OpenUncensored_Qwen4-35B-A3B-Uncensored-GGUF`][hf-uncen-bart] · [`orcarouter/Qwen4-35B-A3B-abliterated-GGUF`][hf-ablit-orca]

[q4eval]: ../../../tmp/qwen4-eval
[uncensored-log]: ../../../tmp/qwen4-eval/qwen4-uncensored-service.log
[flint-run]: ../../../tmp/qwen4-eval/flint-comparison/run.log
[flint-sum]: ../../../tmp/qwen4-eval/flint-comparison/summary.json
[srv-log]: ../../../tmp/qwen4-eval/server-and-memory.log
[muse-kit]: ../../../tmp/qwen4-eval/muse-bot-kit
[hf-cache]: file:///Users/colalin/.cache/huggingface/hub/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/85a51187d937d87d799be9a10fa30732ee31432c/mmproj-BF16.gguf
[old-strata]: strata-v0.2.19.md
[rust-strata]: rustingstrata-m4pro.md
[rel-26]: https://github.com/Niko1221/Strata/releases/tag/v0.2.26
[rel-27]: https://github.com/Niko1221/Strata/releases/tag/v0.2.27
[q4-fam]: https://github.com/Niko1221/Strata/blob/main/terminal/strata_control/qwen4_family.py
[q4-fit]: https://github.com/Niko1221/Strata/blob/main/terminal/strata_control/qwen4_fit.py
[mac-fit]: https://github.com/Niko1221/Strata/blob/main/terminal/strata_control/mac_fit.py
[vis-py]: https://github.com/Niko1221/Strata/blob/main/terminal/strata_control/vision_reader.py
[arena-h]: https://github.com/Niko1221/Strata/blob/main/engine/metal/src/engine/arena_budget.h
[split-py]: https://github.com/Niko1221/Strata/blob/main/terminal/tools/qwen4_split_gguf.py
[strata-mac]: https://github.com/Niko1221/Strata/blob/main/docs/MAC.md
[bench-5090]: https://github.com/Niko1221/Strata/blob/main/docs/bench-results/2026-12-03-community-rtx-5090-qwen4-35b-a3b/README.md
[bench-tesla]: https://github.com/Niko1221/Strata/blob/main/docs/bench-results/2026-12-04-community-3x-tesla-32gb-qwen4-35b-a3b/README.md
[i7962]: https://github.com/Niko1221/Strata/issues/7962
[i7874]: https://github.com/Niko1221/Strata/issues/7874
[i7849]: https://github.com/Niko1221/Strata/issues/7849
[i7931]: https://github.com/Niko1221/Strata/issues/7931
[i7981]: https://github.com/Niko1221/Strata/issues/7981
[i7906]: https://github.com/Niko1221/Strata/issues/7906
[i7952]: https://github.com/Niko1221/Strata/issues/7952
[i7970]: https://github.com/Niko1221/Strata/issues/7970
[i7966]: https://github.com/Niko1221/Strata/issues/7966
[i7967]: https://github.com/Niko1221/Strata/issues/7967
[q4-cfg]: https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/main/config.json
[hf-disc-70]: https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/70
[hf-unsloth]: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF
[strata-card]: https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata
[sc117-strata]: https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata
[hf-uncen-bart]: https://huggingface.co/bartowski/OpenUncensored_Qwen4-35B-A3B-Uncensored-GGUF
[hf-ablit-orca]: https://huggingface.co/orcarouter/Qwen4-35B-A3B-abliterated-GGUF
[qfn]: https://huggingface.co/Qwen/Qwen3.8-Flash-Next
