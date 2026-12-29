---
title: "Qwen4-35B-A3B 與 Muse Glimmer 1.5：48 GB Mac 同時常駐"
date: 2026-12-27
type: evergreen-note
status: active
tags: [qwen4, muse, splash, apple-silicon, memory]
related: [muse-glimmer-1.5.md, qwen4-splash-192k.md, ../../muse-knowledge-base/notes/splash-qwen4-omp.md]
---

# Qwen4-35B-A3B 與 Muse Glimmer 1.5：48 GB Mac 同時常駐

**短程式任務先用全載 Qwen4，加上獨立驗收。需要第二意見時切換到官方 Muse，再切回 Qwen4 修正。** 只有需要同時推論才考慮 9 GiB 專家池＋[Ora 3.1bpw](muse-glimmer-1.5-ora.md) 純文字。

## omp 內建 Advisor：agent-end 自動切換（2026-12-27）

**互動終端和保持連線的 RPC 都實測到自動切回修正；單次 `-p` 不宜依賴它完成修正。** [10 次試跑的事件、權重狀態、產物與驗收](../sources/qwen4-muse-advisor.json)。沿用下節現役全載模型與 42 例。omp 19.8.14 隔離設定 `modelRoles.default=splash/qwen4:low`、`modelRoles.advisor=splash-muse/muse:low`、`advisor.enabled=true`、`advisor.reviewMode=agent-end`、`advisor.continueSeverity=concern`、`advisor.syncBacklog=off`，用 `--advisor --no-session`，主代理限 read、write，未套用到日常設定。與下節獨立盲審不同，Advisor 看到主代理工作紀錄，不是只拿規格和原始碼。

以同一份已知有缺陷的 `solo2` 程式重播，先要求只讀兩檔並摘要，若收到後續審查意見再修正。每次只送一次提示，沒有手動催促、呼叫 Muse 或重新提交：

| 模式 | 主代理首輪結束 | Muse 審完 | 開始切回 Qwen4 | 修正完成 | 驗收 |
|---|---:|---:|---:|---:|---|
| TUI（`blocker`） | 約 14 秒 | 41.15 秒 | 70.82 秒 | 約 99 秒 | 41→42/42 |
| RPC（`concern`） | 18.16 秒 | 53.84 秒 | 84.01 秒 | 107.49 秒 | 41→42/42 |

時間從啟動起算，不含預暖；TUI 以服務請求狀態估時，RPC 以事件及權重取樣。兩輪都修正純空白回答及缺 `"1"` 的壓力值（後者為額外反例）。**審完到開始切回約 30 秒**，不是權重載入時間，也不是已證實的固定保證。RPC 前測只等 15 秒就結束，不能用來判定無法喚醒。`old1` 在審查前已自行修改，不計入自動修正。

- `-p --mode json --wait-async` 兩輪都在 `agent_end` 後才切至 Muse；第二輪收到 `blocker` 仍直接退出，41/42。程序成功退出不代表修正完成。
- 從零開發的持續 RPC `live`、`live2` 兩次都 42/42，未收到意見，分別在 61.91、178.70 秒收到 `advisor_yielded`，再觀察 60 秒仍停在 Muse。這不是自動預載回 Qwen4。從零開發後遇到問題再修正的完整路徑，這兩輪未觸發。
- `agent-end` 控制審查時機，不是依變更風險決定是否審查。需要第二意見才開啟，仍需外部驗收；不建議所有工作階段預設啟用。

## 全載切換：Qwen4 → 官方 Muse → Qwen4（2026-12-27）

[逐輪程式、審查、反例與權重狀態](../sources/qwen4-muse-switch-review.json)。沿用下節規格、42 例及盲審方式，改用現役切換前端，Qwen4 全載 192K、Meta Glimmer 1.5 INT4 Q4_K 128K，兩端 `streamed_experts` 皆為空。每階段含 omp 啟動及自動切換，不含最初暖機與沙箱驗收。每輪均確認 Qwen4 → Muse → Qwen4 各自獨占載入，沒有把雙常駐當切換。

| 初稿 | 開發秒 | 含切換審查秒 | 含切回修正秒 | 合計秒 | 原 42 例通過數（前→後） |
|---|---:|---:|---:|---:|---:|
| 新 1 | 27.40 | 53.43 | 49.46 | 130.29 | 42→42 |
| 新 2 | 30.95 | 43.47 | 23.02 | 97.44 | 42→42 |
| 全載 solo1 | — | 36.17 | 25.51 | 61.68 | 41→42 |
| 全載 solo2 | — | 37.90 | 27.23 | 65.13 | 41→42 |

- 四輪各方向從首次觀察到 `restoring` 至恢復完成，Muse 平均約 5.85 秒、Qwen4 約 7.55 秒，合計約 13.40 秒，已含在表內。新 1 開發階段還觀察到一次額外的 Qwen4 恢復（約 7.34 秒），原因未確認，未扣除。
- 新開發平均 113.87 秒，較雙常駐 122.74 秒少 7.2%，但第二輪反而稍慢。初稿不同、每組只兩輪。兩份完全相同的歷史初稿只比審查與修正，平均 63.41 對 87.35 秒，少 27.4%。模型量化及載入方式都不同，不能把差距全算成切換效果。
- 兩引擎合計取樣峰值 23.32 GiB，較雙常駐 29.42 GiB 少 6.10 GiB。1,274 次取樣無壓力警告，無新增 swap-out。結束後恢復兩端閒置釋放狀態。
- 歷史兩份的純空白回答與缺少正常壓力鍵都修正。新 1 修正 `NaN` 篩選和排序；新 2 按「非空字串」字面接受純空白配置名，這是規格解讀。交叉補測仍有三份修正版接受 `NaN` 速度與壓力計數，不能以 42/42 取代額外驗收。
 
## Qwen4 開發、Ora 獨立審查、Qwen4 修正（2026-12-27）

**適合補驗收案例，不適合為了加速而每題必跑。** [逐輪原始碼、審查意見、反例與計時](../sources/qwen4-ora-review.json)。沿用下節雙常駐 9 GiB 和同一份規格，這次用三個獨立的 omp 19.8.14 無狀態程序串行交接，不用 `task`。Ora 只收到兩份原始碼與規格，無工具、測試、舊分數或開發對話；Qwen4 自行判斷並修正。暖機、沙箱驗收不計時。

| 初稿 | 開發秒 | 盲審秒 | 修正秒 | 原 42 例通過數（前→後） | Ora 指出且重現 |
|---|---:|---:|---:|---:|---:|
| 新 1 | 63.47 | 47.03 | 40.96 | 42→42 | 1 |
| 新 2 | 35.65 | 20.63 | 37.73 | 42→42 | 1 |
| 上次全載 solo1 | — | 33.30 | 48.80 | 41→42 | 2 |
| 上次全載 solo2 | — | 39.07 | 53.52 | 41→42 | 3 |

新題兩輪平均 122.74 秒，其中開發 49.56 秒，審查與修正另花 73.18 秒。新 1 把 `NaN` 當成正的壓力計數；新 2 接受缺少 `"1"` 的 `pressure`。舊兩份都找出純空白回答被納入均速的既有錯誤。四份共七項回報（含重複）均在沙箱重現，修正後原反例全過。

把反例交叉套用四份程式，仍有三份修正版會接受 `NaN` 壓力值，其中兩份也接受 `NaN` 速度。這是事後補測的 Python 浮點邊界，不是原 42 例，也不代表正常 JSON 會含 `NaN`。四份是同一規格，不宜外推到其他專案。全程 799 次取樣無警告，兩引擎合計峰值 29.42 GiB，無新增 swap-out。

## omp 主代理＋子代理：兩個 Python 模組（2026-12-27）

[逐輪資料、題目、案例與生成檔](../sources/qwen4-ora-omp.json)。omp 19.8.14、Splash 1.9.2，沿用下節硬體和模型。隔離設定、空目錄、精簡系統提示，`omp -p --mode json --no-session --wait-async`，兩端 `low`。計時從啟動 omp 到觀察到退出，不含模型啟動、暖機或外部驗收。不是完整日常工具環境。
 
Qwen4 用原生 `task` 委派 Ora 實作安全配置選擇 `choose`，自己寫生成速度彙整 `speed`，`wait` 後寫入子代理回傳的程式碼。對照組 Qwen4 全載 17,281 MiB 專家，自己完成相同兩檔。每輪以獨立沙箱檢查篩選、缺欄、排序、平手與輸入未被修改等 19＋23 例。
 
| 路徑 | 兩輪耗時（秒） | 平均（秒） | 每輪驗收 | 最高引擎合計 GiB | 壓力警告／取樣 |
|---|---|---:|---|---:|---:|
| 全載 Qwen4 | 28.49、32.71 | 30.60 | 41/42、41/42 | 22.28 | 0/116 |
| Qwen4 9 GiB＋Ora 回傳原始碼 | 112.94、93.91 | 103.43 | 42/42、42/42 | 30.09 | 291/394 |
 
協作花了 3.38 倍時間。兩輪子代理分別耗時 33.8、27.4 秒；剝除 Markdown 圍欄及首尾空白後，回傳內容與最終 `safety.py` 完全相同。每約半秒取樣，兩端同時有請求僅 51/394 次，並非全程並行。四輪皆無新增 swap-out。單跑兩次都把只有空白的 `answer` 當有效；錯的是主代理負責的 `speed`，不能把差距歸功於 Ora。這是同一小題各跑兩次，未計修正到全過的時間。
 
兩次前測不納入平均：`--offline` 時子代理實際用了 `splash/qwen4`，不算 Ora。移除此旗標後確認 `splash-muse/muse:low`，但要求直接寫檔時，Ora 把工具呼叫輸出成文字，主代理補寫才通過（`pair2`，122.92 秒）。正式比較改由 Ora 只回傳原始碼。

## 2026-12-27：Ora 和官方 Q4_K 同機比較

M4 Pro 48 GiB，Splash 1.9.2。[原腳本](../scripts/splash-coexist.sh)仍用官方 Q4_K；測試副本改用隔離埠 8096／8097、`--idle-release off`，Ora 組以 `--model oracomputing/Muse-Glimmer-1.5-30B-Ora-GGUF:3.1bpw --model-dir` 指向已下載的 3.1bpw GGUF。Qwen4 JJchih oQ4e＋IncoAI 草稿 192K，Muse 32K 純文字。現役兩服務先前已釋放權重，未更改 LaunchAgent。[六輪共 60 筆請求](../sources/qwen4-muse-ora-coexist.json)。

| Muse／Qwen4 專家池 | 兩引擎合計峰值 GiB | macOS 警告／取樣 | Qwen4 程式／繁中 | Muse 程式／繁中 |
|---|---:|---:|---:|---:|
| 官方 Q4_K／8 GiB | 30.80 | 752/752 | 59.9／50.6 | 58.2／29.3 |
| Ora／8 GiB | 28.90 | 0/780 | 59.2／48.0 | 44.0／21.2 |
| Ora／9 GiB | 29.90 | 0/760 | 72.2／54.5 | 42.5／21.4 |
| Ora／10 GiB | 30.33 | 747/747 | 86.2／60.2 | 44.1／18.8 |

主測依 Ora 10、Ora 8、官方 8 順序。雙載、輪流回答，每題兩次取平均 tok/s，溫度 0、`low`、獨立快取鹽。Qwen4 六次程式題都到 1,300 tokens 上限，僅量吞吐。每約半秒加總兩端 `current_bytes` 取最大值，不含其他程序。**固定 8 GiB，Ora 少 1.90 GiB，沒有加速 Qwen4，Muse 此題程式生成慢約 24%。** 調到 10 GiB 後 Qwen4 程式快 46%，但全程警告。六輪都沒新增 swap-out、釋放或重載權重。壓力是全機讀值，不能視為固定容量門檻。

**[9 GiB 補測兩輪、20 筆請求](../sources/qwen4-muse-ora-9g.json)**：`--expert-memory 9G --max-memory 17G`，實際專家儲存區 10,073 MiB，可容納 5,692／10,240 個專家。比 8 GiB 多用 1.00 GiB，Qwen4 程式快 22%、繁中快 14%；兩次輪流寫程式仍達 1,300 tokens 上限。主測 760 次、重啟並行測試 156 次壓力全正常，無 swap-out、釋放或重載。

**並行長文：** 四組的 Qwen4（110,523 tokens）和 Muse（22,159 tokens）都依序取回 5%、50%、95% 處三碼，9 GiB 首 token 分別為 201.35、114.79 秒。未測全天常駐或跑滿視窗。

**並行程式：** 主測兩個 8 GiB 組的 Qwen4 都以 `stop` 結束卻無正文，10 GiB 組截斷。重啟各組，把上限提至 4,096，同時送兩模型相同 TTL 快取題，各兩次：

| 配置 | Qwen4 非空／2 | Muse 非空／2 | Qwen4／Muse 平均 tok/s（含空正文） |
|---|---:|---:|---:|
| 官方／8 | 0 | 2 | 51.8／37.8 |
| Ora／8 | 1 | 2 | 51.2／25.6 |
| Ora／9 | 2 | 2 | 58.9／22.3 |
| Ora／10 | 2 | 2 | 69.7／24.4 |

9 GiB 主測並行時兩邊也都有正文。重測四組共 13 份非空回答的 Python 程式碼都能解析，未執行或驗證功能。空正文也會計入生成速度；提高上限未消除問題，官方組也發生，不能歸因於 Ora。樣本不足以認定 9 或 10 GiB 能解決。以下為 1.9.1 歷史結果及官方 Q4_K 用法。

## 為什麼原本放不下

Splash [每個服務都當自己獨占整台 Mac 來規劃記憶體](https://github.com/incoai/splash/blob/1.9.1/docs/server.md#memory-and-context)。現役設定下 Qwen4 至少要 23.2 GiB、Muse 至少要 20.0 GiB，合計超過 GPU 建議工作集 37.4 GiB，所以前端切換模型時會先釋放另一邊。

Muse 是稠密模型，每個 token 都要讀全部權重，不能串流。Qwen4 是 MoE，檔案中 17.3 GiB 是專家，可以用 [`--expert-memory`](https://github.com/incoai/splash/blob/1.9.1/docs/server.md#streamed-experts) 只留一部分在記憶體。因此該縮的是 Qwen4。官方文件載明串流與整份載入的專家運算輸出逐位元相同；這次未另做品質評測。

## 實測

2026-12-23，Splash 1.9.1，溫度 0、`low`、無快取命中。程式與繁中各兩次取平均，「並行」是兩模型同時寫程式。[完整資料](../sources/qwen4-muse-coexist-benchmark.json)。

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
| Qwen4 換較小量化 | 同樣 8 GiB 能留住更多專家，應會加速，但要重新驗證繁中品質，未測。[24 GB M5 的資料](https://github.com/incoai/splash/issues/1057)：IQ2_M 留住 74%、平均 68.7 tok/s，Q4_K_XL 為 41%、42.0 tok/s。 |

## 若要保留 Qwen4 全速，誰能取代 Muse

Qwen4 全載約 22.4 GiB，要維持合計約 32 GiB，另一個模型連同草稿與工作記憶體只剩約 10 GiB。以下都在 [Splash 1.9.1 建議清單](https://github.com/incoai/splash/blob/1.9.1/install/suggested-models.tsv)中，**只依檔案大小推估，未在本機執行**。

| 模型 | 主檔 GiB | 推估 |
|---|---:|---|
| [Ternary-Bonsai-2.5-27B PQ2_0](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) | 6.76 | 最可能放得下 |
| [Inkling-2-Mini UD-Q2_K_XL](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF) | 8.51 | 勉強；MoE，可再串流專家 |
| [Qwen3.8-27B UD-IQ3_XXS](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF) | 10.18 | 稠密，加上草稿會超過 |
| [Qwen3.6-35B-A3B UD-Q2_K_XL](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF) | 11.45 | 需串流專家；與 Qwen4 定位重疊 |
| Muse Glimmer 1.5 INT4 Q4_K | 14.61 | 需讓 Qwen4 串流，即本篇做法 |
