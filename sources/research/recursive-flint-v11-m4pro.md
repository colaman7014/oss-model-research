# Recursive Flint 1.1：Apple M4 Pro（48 GiB／16 核 GPU）三臂實測驗證報告

**結論：Gemini Canvas 分析（`https://share.gemini.google/C7l8342ui0nb`）的核心判斷在本機 16 核 M4 Pro 48 GiB 上大多成立，但實測揭露三個關鍵修正：(1) Flint 1.1 官方 MLX 改用 group-32 INT4（26.12 GB `data/`），使短上下文 `T=0` 維持 `125.78 tok/s`（官方取樣 `T=1.0` 降為 `119.62 tok/s`），較 Flint 1.0 group-64 慢約 8%–9%，但仍比 `llama.cpp b12858`＋Unsloth `UD-Q4_K_XL` 快 **2.06×–2.16×**；(2) Flint 1.1 的單題思考鏈（CoT）比 1.0 明顯更冗長，14 題標準集在 `8,192` 上限下兩條 1.1 路線各有 5 題截斷失敗，升級 `max_tokens=32,768` 後才救回全過（單題最高 `29,203` tokens），直接印證分析文「複雜任務必須設 `>=32,768`」的警告；(3) 在多輪虛擬倉庫除錯任務中，Flint 1.1 兩條路線均達 **3/3（23/23 隱藏測試全過）** 優於 Flint 1.0 的 **2/3**，且 `rec v0.1.3` 維持 **0/41 工具呼叫錯誤**。**

本輪實測依循既定本機規範（`recursive-flint-m4pro.md`、`flint-vs-dsflash-m4pro.md`、`dsflash-eval/compare.py`、`flint-eval/grade_coding.py`、`flint-eval/grade_debug.py`），在隔離目錄 `/Users/colalin/repos/tmp/flint-v11-eval/` 進行三臂分時對照（均設 `131,072` context 單槽），測後已完整還原並驗證原本常駐的 `local.rec-flint`（Flint 1.0 `:11500`）。

---

## 測試配置與校驗工件

| 測試臂 | 引擎與版本 | 模型／量化規格 | 本地端口／狀態 |
|---|---|---|---|
| **Arm A：Flint 1.0（現況基準）** | `rec v0.1.2`（MLX Metal） | `flint-int4`（**group-64** affine INT4、BF16 KV、`22.57 GB` 權重） | `:11500`（測完後暫停、全部測畢復原） |
| **Arm B：Flint 1.1（官方 MLX）** | `rec v0.1.3`（SHA-256 `f9914cff...`） | `RecursiveSI/flint-v1.1-int4`（**group-32** affine INT4、BF16 KV、commit `d3149f88...`） | `:11511`（隔離 `XDG_DATA_HOME`、`26.12 GB`） |
| **Arm C：Flint 1.1（Unsloth GGUF）** | `llama.cpp b12858`（`1.1.0-dev`） | `unsloth/flint-v1.1-GGUF:flint-v1.1-UD-Q4_K_XL.gguf`（`25.11 GB`、SHA-256 `22053cd4...`） | `:18161`（`-ngl all -np 1 -c 131072 -fa on -ctk f16 -ctv f16 -t 8 -b 512 -ub 256 --no-repack --cache-ram 0 --jinja --perf`） |

> 註：驗證過 `flint-v1.1-UD-Q4_K_XL.gguf` GGUF header 與實測 `smoke` 回覆：`llama-server` 預設啟用 `--jinja` 即能將 `<think>` 乾淨分離至 `reasoning_content`（`smoke_answer="42"`、`smoke_thought_len=50`），無須額外加上 `--reasoning-format deepseek`。測試程式見 bench_v11.py、finish_arm_c.py 與 agent_tasks.py。

---

## 對照 Gemini Canvas 分析宣稱的逐項驗證

| 分析宣稱 | 實測判定 | 本機 M4 Pro（16 核 GPU / 48 GiB）實測證據 |
|---|---|---|
| **官方 `rec` 引擎短上下文達 125+ tok/s** | **證實（限 greedy；官方取樣約 120 tok/s）** | `rec_v11` `T=0` greedy 中位數 **125.78 tok/s**；但編程代理建議取樣（`T=1.0 / top_p=0.95 / top_k=20`）為 **119.62 tok/s**。比 Flint 1.0 group-64 慢約 8%–9%，但仍為 `llama_v11`（58.20–58.32 tok/s）的 **2.06×–2.16×**。 |
| **無法關閉推理模式，複雜題目須 `max_tokens >= 32,768`** | **完全證實（且是升級最大風險點）** | `enable_thinking=false` 與 `reasoning_effort="low"` 皆無法抑制思考（三臂皆照常生成 CoT）。Flint 1.1 在 `8,192` 上限下有 **5/14 題截斷**（Flint 1.0 全部在 8K 內交卷），升至 `32,768` 後全部救回（單題高達 `29,203` tokens）。 |
| **工具呼叫與跨檔代理顯著強化、4-bit 幾乎無損** | **支持（虛擬沙箱除錯 3/3 全過）** | 3 題虛擬庫除錯（含 23 項隱藏測試）：Flint 1.1 兩條路線皆 **3/3 全過**（Flint 1.0 為 **2/3**）；`rec_v11` 工具呼叫錯誤率 **0%（0/41）**，`llama_v11` 為 **9.5%（4/42，皆為猜測不存在測試檔名，無格式錯）**。但 1.1 出現測試通過後仍重複呼叫 `run_tests`／`read_file` 耗盡 12 輪的現象。 |
| **48GB 可承載 128K–256K 長上下文，免 Swap** | **至 66K 實輸入成立（0 新增 Swap）** | 131K 配置下測至 ~66.2K 實輸入與檢索全對：**三臂新增 Swap 均為 0 MB**；`rec_v11` `footprint` 僅由 26 GB 升至 28 GB。但 66K 下 `rec_v11` TTFT 達 **191.3 秒**（`llama_v11` **264.1 秒**），長窗主要瓶頸在 prefill 延遲而非 swap。 |
| **偏重程式、多語一般世界知識較弱** | **完全證實** | 台灣繁中技術翻譯與 CS 概念佳（`rec_v11` 2/2 無簡體），但「高鐵南北端、雪山隧道縣市與長度」**三臂全錯或超時**（把高鐵南端答成高雄車站、雪隧答成苗栗接宜蘭／桃園且長度僅 8–9 公里）。 |

---

## Block 1 & 2：強制思考探針與短上下文解碼速度

### 強制思考測試（Block 1）
提示詞：`"Explain in one sentence why quicksort has O(n^2) worst-case time."`（`temperature=0`、`max_tokens=1024`）。

| 測試臂 | `enable_thinking: false` 結果 | `reasoning_effort: "low"` 結果 | 觀察 |
|---|---|---|---|
| **Flint 1.0 (`rec v0.1.2`)** | HTTP 200 · 生成 `243` tok（`thought` `859` 字元） | HTTP 200 · 生成 `243` tok（`thought` `859` 字元） | 兩項參數對輸出無影響 |
| **Flint 1.1 (`rec v0.1.3`)** | HTTP 200 · 生成 `105` tok（`thought` `219` 字元） | HTTP 200 · 生成 `105` tok（`thought` `219` 字元） | 伺服器日誌明確印出 `Ignoring unsupported request field 'enable_thinking'` / `'reasoning_effort'` |
| **Flint 1.1 (`llama.cpp b12858`)** | HTTP 200 · 生成 `164` tok（`thought` `479` 字元） | HTTP 200 · 生成 `164` tok（`thought` `479` 字元） | 即使額外夾帶 `chat_template_kwargs: {"enable_thinking": false}`，仍照常輸出完整 `<think>` |

### 短上下文串流速度（Block 2，`max_tokens=256`，每筆 3/2 次不重複前綴）

| 測試臂 | `T=0` Greedy 中位數（區間） | `T=0` TTFT 中位數 | `T=1.0 / top_p=0.95 / top_k=20` 中位數（區間） | `T=1.0` TTFT 中位數 |
|---|---:|---:|---:|---:|
| **Flint 1.0 (`rec v0.1.2`, group-64)** | **137.88 tok/s** (136.95–138.27) | 262.7 ms | **130.29 tok/s** (129.27–130.39) | 252.2 ms |
| **Flint 1.1 (`rec v0.1.3`, group-32)** | **125.78 tok/s** (125.23–126.22) | 254.7 ms | **119.62 tok/s** (119.46–119.83) | 263.3 ms |
| **Flint 1.1 (`llama.cpp`, UD-Q4_K_XL)** | **58.32 tok/s** (58.08–58.77) | 251.4 ms | **58.20 tok/s** (58.10–58.31) | 229.8 ms |

- **Group-64 vs Group-32 量化代價**：對照本機權重 `config.json`，Flint 1.0 為 `group_size: 64`、Flint 1.1 改為 `group_size: 32`（`26.12 GB` vs `22.57 GB`），增加的 scale／zero-point 記憶體搬運使 `rec` 解碼速度下降約 **8.2%–8.8%**；同時 `rec` 從 `T=0` 切到官方 `T=1.0` filtered sampling 另有約 **4.9%–5.5%** 損耗。
- **`rec` vs `llama.cpp` 速度倍數**：在 M4 Pro 16 核 GPU 上，`rec v0.1.3` 在 greedy 下快 **2.16×**、在官方取樣下快 **2.06×**；這也反映在後續 14 題與多輪代理的牆鐘時間差距。

---

## Block 3：14 題標準集（8K vs 32K 上限）與 1,200 緊縮壓力測試

### 14 題標準集（`temperature=1.0 / top_p=0.95 / top_k=20 / seed=42`）

| 指標 | Flint 1.0（Dec 3 `rec v0.1.2` 基線） | Flint 1.1（`rec v0.1.3` MLX INT4） | Flint 1.1（`llama.cpp` UD-Q4_K_XL） |
|---|---:|---:|---:|
| `max_tokens=8,192` 通過題數 | **14 / 14** | **9 / 14**（5 題觸頂） | **8 / 14**（5 題觸頂 + `zh` 未過） |
| 升級 `max_tokens=32,768` 後總通過題數 | —（無須升級） | **14 / 14**（5/5 救回） | **13 / 14**（5/5 救回） |
| `8,192` 原始生成總 token／耗時 | **18,800 tok** / **164.8 s** | 57,381 tok / 560.7 s | 54,348 tok / 1,000.9 s |
| 有效完賽版（含 32K 升級題）總 token／耗時 | **18,800 tok** / **164.8 s** | **103,003 tok** / **1,131.4 s** | **97,873 tok** / **1,911.2 s** |

觸及 `8,192` 上限並升級 `32,768` 的逐題明細（均在升級後以 `stop` 正常交卷並通過全數沙箱測試）：
- **`rec_v11`（5 題）**：`clock`（`8,833 tok` / `86.8s`）、`grid`（`9,750 tok` / `97.1s`）、`invoice`（`21,419 tok` / `244.9s`）、`inventory`（`17,377 tok` / `191.6s`）、`rolling_events`（**`29,203 tok` / `358.7s`**）。
- **`llama_v11`（5 題）**：`intervals`（`13,066 tok` / `248.0s`）、`grid`（`9,719 tok` / `181.2s`）、`invoice`（**`27,235 tok` / `561.1s`**）、`inventory`（`22,154 tok` / `445.7s`）、`rolling_events`（`12,311 tok` / `234.8s`）。
- **單一未通過題**：`llama_v11` 在 `accuracy/zh`（三行七言絕句）輸出「`車站前的雨朦朧 / 旅客在雨中等待 / 列車在雨中前行`」，第二行僅 6 字（7–6–7）；`accuracy/letters` 則生成不在系統 `/usr/share/dict/words` 內的 `fart`（實為合法英文詞，評分邏輯通過）。
- **核心意義**：Flint 1.1 並非單純「比較慢」，而是思考鏈比 1.0 拉長約 **5.2×–5.5×**（`18.8K → ~100K` tokens）。任何沿用 `4,096` 或 `8,192` `max_tokens` 的工具鏈（如舊設定的 Claude Code / Cline / OMP）都會在 Flint 1.1 上頻繁遇到空回覆截斷；而即使用 `rec v0.1.3`，單題多檔除錯也可能要等 3–6 分鐘（`llama.cpp` 更達 9 分鐘以上）。

### 1,200 Token 緊縮壓力測試（`clock`、`letters`、`zh`）
- **Flint 1.0**：`clock` 1,200 觸頂未交卷、`letters` 1,200 觸頂未交卷、`zh` 1,200 觸頂僅輸出部分未過（`0/3`）。
- **Flint 1.1 `rec_v11`**：`clock` 1,200 觸頂、`letters` 1,200 觸頂、`zh` 以 912 tok 正常完成並通過（`1/3`）。
- **Flint 1.1 `llama_v11`**：`clock` 1,200 觸頂、`letters` 1,200 觸頂、`zh` 1,046 tok 交卷但第二行少一字未過（`0/3`）。

---

## Block 4：多輪編程代理工具呼叫實測（純記憶體沙箱，最多 12 輪）

三道跨檔除錯任務皆配備 `list_files`、`read_file`、`apply_patch`、`run_tests` 四項工具（`temp=1.0 / top_p=0.95 / top_k=20 / seed=42 / max_tokens=16384`，保留完整 `reasoning_content` 與 `tool_calls` 歷史；`llama_v11` 保留預設前綴快取）：

| 測試臂 | 過關題數 | `agent_cache_ttl`（公開3 / 隱藏6） | `agent_expr_eval`（公開3 / 隱藏8） | `agent_config_validator`（公開3 / 隱藏9、守住 `schema.py`） | 工具呼叫總數 / 執行錯誤 | 總生成 / 總耗時 | `tool_choice="none"` 測試 |
|---|---:|---|---|---|---|---:|---|
| **Flint 1.0 (`rec v0.1.2`)** | **2 / 3** | 過關（8 輪、10 呼叫、`108.6s`） | 過關（10 輪、15 呼叫、`174.7s`） | **失敗**（7 輪、10 呼叫、`78.5s`，隱藏 8/9：`features` 誤當成 dict） | 35 次 / **0 錯**（9 次平行） | 31,153 tok / **361.7 s** | HTTP 200 · **0 呼叫**（`550 tok` 正常拒答） |
| **Flint 1.1 (`rec v0.1.3`)** | **3 / 3** | **過關**（12 輪、14 呼叫、**`49.3s`**） | **過關**（12 輪、13 呼叫、**`85.2s`**） | **過關**（12 輪、14 呼叫、**`121.5s`**，9/9 全過） | 41 次 / **0 錯**（4 次平行） | 20,539 tok / **256.0 s** | HTTP 200 · **0 呼叫**（`243 tok` 正常拒答） |
| **Flint 1.1 (`llama.cpp`)** | **3 / 3** | **過關**（10 輪、12 呼叫、`129.8s`） | **過關**（12 輪、14 呼叫、`133.4s`） | **過關**（12 輪、16 呼叫、`975.7s`，9/9 全過） | 42 次 / **4 錯（9.5%）**（8 次平行） | 56,436 tok / **1,238.9 s** | HTTP 200 · **0 呼叫**（`2,048 tok` 思考觸頂無正文） |

關鍵觀察：
1. **代理修復能力與多輪速度**：相較 Block 3 單輪輸出暴增，Flint 1.1 在多輪代理工具互動下的每輪推理反而更精練；`rec_v11` 解決全部 3 題僅花 `20,539` tokens / `256.0` 秒，並修正了 Flint 1.0 在 `agent_config_validator` 忽略 `features` 型別契約的失誤。
2. **`rec` vs `llama.cpp` 工具穩定度**：`rec_v11`（內建 Flint 工具 grammar 約束）實現 **0/41 錯誤**；`llama_v11` 雖無 JSON 格式崩潰，但在 `agent_config_validator` 第 5–6 輪出現 **4 次幻覺讀檔錯誤**（嘗試讀取不存在的 `test_loader.py`、`tests/test_loader.py`、`.`、`run_tests`），且單題膨脹到 `42,880` tokens / `975.7` 秒。
3. **1.1 的收尾迴圈慣性**：在 `rec_v11` 中，3 題全部都走到第 12 輪上限（例如 `agent_cache_ttl` 在第 8 輪已通過測試，第 8–12 輪連續重複呼叫了 **5 次** `run_tests`；`agent_expr_eval` 在第 10 輪通過後第 11–12 輪仍不斷 `read_file`）。實務代理框架中須確保工具上限與重複偵測。

---

## Block 5：長上下文擴展與 48 GiB 記憶體／Swap 實測

所有臂均配置 `131,072` context，提示開頭加入動態 Nonce 強制冷預填（`temperature=0`、`max_tokens=1024`），在約 60% 深度埋入 `AUDIT_TOKEN` 針點：

| 實測提示長度（modules） | Flint 1.0 (`rec v0.1.2`) TTFT / Prefill / Decode | Flint 1.1 (`rec v0.1.3`) TTFT / Prefill / Decode | Flint 1.1 (`llama.cpp` F16 KV) TTFT / Prefill / Decode | 檢索全數命中？ |
|---|---|---|---|---|
| **~1K（910–913 tok, 10 mods）** | 1,395 ms / 652.4 / **131.68 tok/s** | 1,558 ms / 584.9 / **123.36 tok/s** | 1,742 ms / 524.3 / **57.29 tok/s** | 三臂皆 **Pass** |
| **~8K（8,215–8,217 tok, 93 mods）** | 12,976 ms / 633.1 / **107.09 tok/s** | 13,298 ms / 617.8 / **108.27 tok/s** | 15,919 ms / 516.2 / **52.81 tok/s** | 三臂皆 **Pass** |
| **~32K（33,119–33,121 tok, 376 mods）** | 69,489 ms / 476.6 / **69.18 tok/s** | 70,140 ms / 472.2 / **66.26 tok/s** | 90,210 ms / 367.2 / **39.58 tok/s** | 三臂皆 **Pass** |
| **~64K（66,207–66,209 tok, 752 mods）** | 186,987 ms / 354.1 / **45.37 tok/s** | 191,312 ms / 346.1 / **44.91 tok/s** | 264,087 ms / 250.7 / **31.42 tok/s** | 三臂皆 **Pass** |

### 記憶體與 Swap 足跡（`/usr/bin/footprint` + `vm_stat` + `sysctl vm.swapusage`）

| 測試臂 | Idle 足跡 / `vm_stat` Wired | 32K 後足跡 / Wired | 64K 後足跡 / Wired | 過程總 Swap 變化 |
|---|---|---|---|---|
| **Flint 1.0 (`rec v0.1.2`)** | `footprint` **24 GB** / Wired `25.11 GiB` | `footprint` **24 GB** / Wired `25.01 GiB` | `footprint` **25 GB** / Wired `26.68 GiB` | `1,109.56 → 1,109.56 MB`（**+0 MB**，`Pageouts` 7,224→7,224） |
| **Flint 1.1 (`rec v0.1.3`)** | `footprint` **26 GB** / Wired `27.44 GiB` | `footprint` **26 GB** / Wired `27.44 GiB` | `footprint` **28 GB** / Wired `29.12 GiB` | `1,109.56 → 1,109.56 MB`（**+0 MB**，`Pageouts` 7,704→7,705） |
| **Flint 1.1 (`llama.cpp`)** | RSS **28,153 MB** (`footprint` `4,216 MB`) / Wired `29.23 GiB` | RSS **28,159 MB** (`footprint` `4,221 MB`) / Wired `29.23 GiB` | RSS **28,198 MB** (`footprint` `4,261 MB`) / Wired `29.23 GiB` | `1,085.56 → 1,085.56 MB`（**+0 MB**，`Pageouts` 8,135→8,135） |

- 兩版在 66K 實際輸入下（`131,072` KV 配置）皆無任何 swap 壓力，系統維持約 **19 GiB** 可用記憶體。但因 Flint 的 Metal 預填在 ~66K 時已耗時 **3.2 分鐘（`rec`）至 4.4 分鐘（`llama.cpp`）**，實務上極度仰賴開窗快取與 `prefix` 複用（盡量減少系統提示或工具清單變動）。

---

## Block 6：繁體中文（zh-TW）與一般知識／演算法檢查

`temperature=0`、`max_tokens=4096`：

| 題目 | Flint 1.0 (`rec v0.1.2`) | Flint 1.1 (`rec v0.1.3`) | Flint 1.1 (`llama.cpp`) |
|---|---|---|---|
| **`zh_tw_terms`（繁中科技譯文）** | **通過**（1,567 tok）：「統一記憶體、記憶體頻寬、專家路由、4 位元量化」精準無簡體 | **通過**（881 tok）：譯文自然、無簡體 | **通過**（743 tok）：譯文自然、無簡體 |
| **`zh_tw_cs_trap`（浮點數 + GIL）** | **通過**（382 tok）：內容正確、無簡體（僅將舍入譯為「捲入」） | **通過**（311 tok）：內容正確、無簡體 | **未過簡體檢核**（357 tok）：內容正確，但混入「**释**」（`全局解释器鎖`） |
| **`zh_tw_taiwan_fact`（高鐵起訖／雪隧）** | **失敗**（4,096 tok 思考超時無正文） | **失敗**（760 tok）：答「台北–高雄、苗栗–宜蘭、8 公里」 | **失敗**（1,242 tok）：答「台北–高雄、苗栗–桃園、9 公里」 |
| **`hard_algo_proof`（區間排程反例）** | **通過**（3,979 tok）：完整給出反例 `[0,4), [4,9), [9,11)` 與最佳解 3 | **失敗**（4,096 tok 思考超時無正文） | **失敗**（4,096 tok 思考超時無正文） |

註：`zh_tw_taiwan_fact` 正解為高鐵「南港–左營」、雪山隧道連接「新北–宜蘭」、全長約 12.9（13）公里；Flint 1.0 雖在思考尾巴突然想到左營車站，但已被 4,096 token 上限截斷。

---

## 本機部署與升級建議

1. **是否從 Flint 1.0 升級為 Flint 1.1？**
   - **偏向日常本地 Coding Agent（OMP / Claude Code / Cline / Codex）**：**建議升級至 `rec v0.1.3`＋Flint 1.1 MLX INT4**，前提是客戶端 `max_tokens` **必須設至 32,768 以上**（8K 會有高比例單輪任務被思考截斷），並留意多輪工具迴圈可能重複驗證的輪數開銷。雖然純解碼從 130.3 降到 119.6 tok/s（-8.2%），但在跨檔除錯與工具精準度上（3/3 vs 2/3）有實質進步。
   - **目前仍不可直接原地替換 `local.rec-flint` 的原因**：經比對 [`rec v0.1.3` `server.py`](https://github.com/recursive-oss/rec/blob/v0.1.3/engine/src/rec_mlx/server.py#L266-L267) 與本機既有補丁 flint-eval/rec-source/engine/src/rec_mlx/server.py，**上游 `v0.1.3` 仍會在 `tool_choice="none"` 時 `pop("tools")` 導致前綴快取失效**。若這台機器依賴該補丁切換 `tool_choice`，應先將 `flint-eval/rec-source` 補丁移植至 `v0.1.3` 再切換服務。
2. **`rec v0.1.3` vs `llama.cpp` + Unsloth `UD-Q4_K_XL` 抉擇**：
   - 在這台 16 核 M4 Pro 上，`rec v0.1.3` 短上下文快 **2.06×–2.16×**、64K 快 **1.43×**，且多輪除錯零工具錯誤（0% vs 9.5%）；`UD-Q4_K_XL` 主要價值在於不想依賴特定蘋果執行期或需跨工具／GGUF 生態共用時才採用。
3. **本機還原與磁碟空間**：
   - 全部實測產物與權重保留於隔離目錄 `/Users/colalin/repos/tmp/flint-v11-eval/`，總佔用約 **48 GiB**（含 `rec-v0.1.3` 執行檔 288 MB、`data/` `26.12 GB / 24.32 GiB`、`weights/` `25.11 GB / 23.38 GiB`、`results/` `2.96 MB`）。
   - 實測結束後已還原並驗證 `local.rec-flint`（`rec v0.1.2`、`flint-int4`、`131,072` context、`instance_sha256` `eb7970b079939f9d8f1b18765b7543ddb3c4098ed4a78607b4c99a52062aab55`、`/health` ready、實際生成 `"42"` 通過），隔離測試埠 `:11511` 與 `:18161` 皆已關閉。
