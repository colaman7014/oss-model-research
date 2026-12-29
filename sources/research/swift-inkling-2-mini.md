# Swift Inkling 2 Mini：少想多少，代價是什麼？

**結論：少生成推理 token 的證據比「快 2.4×」強得多。** UkisAI 的十項對照中，Swift 每項的平均推理 token 都更少（約 **25–60%**），但八項分數下降，幅度因題型而異。**58.6%** 對應表內最高的兩個**中位數降幅**，不是十項的平均；**「<1% 損失」**不能解讀為每項都小於 1 個百分點；**2.4×** 沒有公開說清楚是哪批工作及哪種計時口徑。DeepSWE 在 UkisAI 的 256K 容量限制下確有較多通過紀錄，但不是在 Thinking Machines 的原始設定下勝過原版。本文為公開來源和已上傳評測工件的靜態查核，沒有下載權重、跑模型或重跑 benchmark。[模型卡][card] · [發布帖][launch] · [評測工件][evals]

**本機選型：** M4 Pro 48 GiB 值得先試官方 **Q4_K_M GGUF（18.66 GB）**，沿用現有 llama.cpp、32K 單路、`max`、先關 DSpark。它有同量化的公開底座對照；暫無證據足以取代本機 Flint 的預設路由。若優先省記憶體，再選 GSQ-RCO IQ3_S；MLX 路線需信任模型倉庫的 Python，且這一版沒有 MTP。

## 是新架構，還是同架構換權重？

Swift 是 UkisAI 發布的 Inkling 2 Mini **後訓練衍生權重**，不是 LoRA 下載包，也不是改了循環次數的新模型。沿用 26.4B 總參數、3.4B 活躍（算上循環約 5.4B 等效活躍／token）的多模態 MoE：24 層中間 12 層跑三遍，每 token 共 48 次層運算；輸入文字／圖片，輸出文字。對比兩邊**固定 revision 的 HF 物件清單**，`config.json`、量化設定、tokenizer、聊天模板和 635,801,416-byte 的 `mtp.safetensors` 雜湊相同；主權重皆為 19,526,019,168 bytes，但 SHA-256 不同。這是發行 metadata 比對，未下載全檔重新雜湊。GSQ 製作配方另稱 Swift 比底座改了 97/1,244 個 tensor：24 層的 Q/K/V/O 加 `output.weight`，專家和視覺塔逐 byte 相同。相同架構和權重大小意味著收益首先是**少走生成步數**，不是把專家、KV 或每 token 的運算刪掉。模型按 Apache-2.0 發布，二次散布留意 `LICENSE`／`NOTICE`。[底座發布][baserelease] · [Swift 權重樹][swifttree] · [底座權重樹][basetree] · [GSQ 配方][gsqrecipe] · [授權與歸屬][notice]

## 後訓練做了什麼？

- **UkisAI 公開說法**：第一階段懲罰與病態過度思考相關的 token／模式（發布帖舉 `wait`、`let me think`），不直接按推理長度獎勵更短的回答。第二階段以已變得精簡的版本為教師，把行為蒸餾回 Inkling 底座，稱為 **contextual self-on-policy distillation**，重點放在多步 agent 任務。一般的 on-policy 蒸餾是由學生產生軌跡、教師在學生實際走到的上下文提供訊號；這不等於預先生成一批短回答讓學生模仿。UkisAI 未在查得的材料中公開此版的訓練資料、去污染流程、精確懲罰規則、蒸餾損失與權重、訓練成本或階段消融，不能把短了多少、哪項成績變動歸因於某個階段，也不能假定訓練範例與評測完全不重疊。[Swift 模型卡][card] · [發布者說明][launch] · [Thinking Machines 的 OPD 方法解說][opd]
- **不要混用不同模型的報告。** Swift 模型卡的「Learn more」指向 [Swift 產品頁][product]；該頁列的技術報告是 **Qwen3.8** 家族，不是 Swift Inkling 專報。[Swift 1.0 Qwen 報告][qwen1]明說其 58.3% 是挑 GPQA 的最大中位數降幅；[Swift 1.5 發布頁][qwen15]另有 Qwen 遊戲 demo 的實測分鐘數。相關 [Flash-Next 報告][flash]公開的 Qwen agent SFT 資料、RL／OPD 配方及 demo，不能當成本版的資料或計時。發布帖另引 [Lotfi 等的論文][overthinking]：它是在量化模型推論時調 logits 的外部研究，不是 Swift 權重的訓練配方或獨立驗證。底座作者也[記錄過原版會在除錯時反覆檢查、卡在推理迴圈][base]；但 Swift 公開的截斷數反映碰到上限，不是逐例標註的「病態迴圈」比率。

## 分數與 token：哪一種「接近原版」？

下列均為 [UkisAI 主表][card] 的底座對 Swift；差距用**百分點**（pp），token 降幅用百分比。主表評測聲稱使用 `max`，這裡不把數字視為其他 effort、量化或硬體的測量。

| 基準 | 底座 → Swift 分數 | 差距（pp） | 推理 token 平均／中位數降幅 |
| --- | ---: | ---: | ---: |
| GPQA-Diamond | 86.67 → 85.45% | −1.22 | 42.9%／56.6% |
| MMLU-Pro | 83.19 → 82.41% | −0.78 | 53.9%／58.6% |
| C-Eval | 82.15 → 84.40% | +2.25 | 51.4%／52.4% |
| IFBench | 76.07 → 73.73% | −2.34 | 59.8%／53.5% |
| AIME 2024–2026 | 99.33 → 97.11% | −2.22 | 40.3%／44.0% |
| HMMT（2025 年 11 月） | 66.67 → 64.67% | −2.00 | 26.2%／40.1% |
| ERQA（圖像） | 63.25 → 61.50% | −1.75 | 60.0%／58.6% |
| LiveCodeBench v6 | 86.41 → 85.99% | −0.42 | 30.3%／33.7% |
| Terminal-Bench 2.1 | 57.98 → 57.75% | −0.23 | 25.2%／57.0% |
| DeepSWE v1.1 | 28.32 → 36.58% | +8.26 | 38.1%／41.1% |

- **58.6% 的口徑。** 恰好等於 MMLU-Pro 和 ERQA 的中位數降幅（各自取底座、Swift 的中位數再比較，不等於逐題節省比例的中位數）；十列平均降幅等權平均約 **42.81%**，十列中位數降幅等權平均約 **49.56%**。後兩者是對已四捨五入表格重算，不是官方、按題目加權或把所有 trace 混合重算的總數。Terminal-Bench 的 **57.0% 是中位數**，平均是 **25.2%**（36,720 → 27,454 thinking tokens／trial）。[模型卡][card] · [發布帖的 median 欄][launch]
- **「<1%」取決於怎麼選列。** 十列分數等權平均是 **73.004% → 72.959%（−0.045 pp）**，但 DeepSWE 的 +8.26 pp 抵銷了大部分下滑。排除 DeepSWE 是 **−0.968 pp**；只取八個非 agent 題組則是 **−1.06 pp**。這是以公布分數示範選擇與加權的敏感度，不是官方聚合：未見作者交代標題的任務集合、權重、相對百分比／百分點或統計區間。題數從數十到上萬且量測的是不同能力，不能用一個平均宣稱全面等效；公開逐 seed 分數也不等於獨立題目樣本。[模型卡][card] · [評測工件][evals]
- **評分器會影響「保留幾分」。** IFBench 主表採 **loose**（76.07 → 73.73%，−2.34 pp）；同批 1,500 答案的 **strict** 是 72.07 → 70.80%（−1.27 pp）。GPQA 的底座工件同時保留舊評分 **83.64%** 和現行 **86.67%**；[評分器 PR][gpqapr]解釋新版會從可見答案接受 `\boxed{X}` 與帶 `$` 的 `Answer`。同一比較應用相同評分器，不能拿舊底座分數與新 Swift 分數混比。GPQA `Swift/max` 對 `底座/high` 的 **−30.1%**，是 13,523 → 9,455 個平均 thinking token，分數 **86.46% → 85.45%**（−1.01 pp），不是「用更少 token 後準確率不變」，也未在其他題組證實。[IFBench 原分數][ifscore] · [GPQA 原分數][gpqa] · [模型卡 effort 表][card]
- **截斷率是有分母的窄結論。** GPQA 五輪共 990 次／臂；原生精度組的截斷為 **16 → 1**（少 93.75%），Q4_K_M 為 **29 → 12**（少 58.6%），吻合卡上的「少 59–94%」區間，不能外推到所有量化或 workloads。Q4_K_M 的分數 **85.45% → 85.15%**，平均／中位數降幅 **40.4%／55.9%** 算的是 **completion tokens（含答案）**，不可與原生組的 thinking-only 欄當成完全同一口徑。[原生 GPQA 工件][gpqa] · [Q4_K_M 評分工件][q4eval] · [模型卡][card]

## 公開材料能重現到哪裡？

1. **兩個 GitHub repo 用途不同。** [Benchmark_configs][protocol] 公開題目載入、prompt、評分器、agent 設定及預設值；根 README 明說原始 runs 被 git-ignore，此 repo 不放結果。[發布帖][launch]另連到 [Swift-Inkling-2-Mini-evals][evals]，才有評分摘要、逐答 JSON、`thinking_tokens.json`、agent 設定／逐 trial 結果與 trace、MTP 計時。例：[GPQA 一條原始 JSON][rawtime]有 `reasoning`、`content`、`finish_reason`、token 數、`seconds`；[GPQA 結果目錄][gpqa]則分開存 thinking 統計和 API completion 統計。公開工件足以檢查不少主表數字，但並非所有宣稱都已提供一條可照抄的完整重跑指令。
2. **設定檔不全是這次評測的同版。** Swift 卡寫原生混合精度（BF16 attention、NVFP4／MXFP8 experts）、Inkling vLLM 映像、兩張 GPU data parallel、262,144 context、`max`；主表的非 agent 通用採樣列為溫度 1、top-p 0.95、top-k 20、min-p 0。公開通用 [README 和 `common.py`][protocol]仍標 Qwen3.8／`xhigh`、vLLM 0.27.1／BF16；其 `report` 聚合的是 `completion_tokens`，不直接產生這次主表的 thinking-only 統計。實際上傳的 [Terminal-Bench 設定][tbconfig]明寫 `max`、top-p **1.0**；[DeepSWE 設定][deepconfig]明寫 `max`、top-p 0.95，而 [通用 DeepSWE 腳本][deepscript]繼承 `xhigh`，缺少已存設定內的額外 `mcp` 套件。卡與發布帖的「一律五 seeds」也不適用於兩個 agent 評測：Terminal-Bench 是每題五次、DeepSWE 每題三次，兩份設定是 `n_attempts`，不是每個模型請求均固定 seed 0–4。
3. **版本／資料覆蓋仍有缺口。** 通用 [pins 範例][pins]把確切上游 revisions 留空，註明從私有 manifest 填，空白會用當前上游。Terminal-Bench 的實跑設定有 dataset digest，是比較完整的例子；DeepSWE 的實跑設定只給資料路徑。通用目錄僅提供 AIME 2024、2025 腳本，但 [評測工件][aime]另有 AIME 2026 結果；reasoning effort 工件列 `medium`、`low`（`max` 在主 GPQA 目錄），未列卡上的 `high`。卡的原生混合精度標法與發布帖／工件 README 的「BF16」簡稱不同；後者不能證明全模型以 BF16 權重推論。公開 LiveCodeBench 腳本也直接用執行測試決定正確性，沒有像通用 `ok()` 一律因 `finish_reason=length` 判錯，故不能只看通用文件就假定每個 scorer 的截斷政策相同。[通用 scorer][common] · [LiveCodeBench 腳本][lcb] · [effort 工件][effort] · [模型卡][card]

## 2.4× 到底是什麼速度？

**有公開計時，沒有查到把標題 2.4× 對回指定任務、樣本選擇、硬體、並發與統計量的說明。** 卡上的影片標作 LiveCodeBench v6 的一個樣本；`seconds` 是從呼叫前到收到完整 API 回覆（含等待）的時間，並非首 token 延遲或純 decode。Agent job 也有起訖時戳，但會混進並發、工具、驗證、超時／重跑。若假設每 token 耗時相同，58.6% 少 token 對應 $1/(1-0.586)\approx2.42$ 倍的**純推理 token 量比**；這是可能解讀之一，不是作者已交代的公式，更不是硬體吞吐或整題時間保證。[模型卡與 demo][card] · [公共計時程式][common]

一個可直接核對的**局部實測**是 [MTP 工件][mtp]：llama.cpp／BF16 GGUF／GPQA 32 題。用 `wall_s` 除，**開 MTP** 是 **1,865.56 → 1,106.28 秒（1.69×）**；發文者沒有把這組的 `wall_s` 指為 2.4×。開 MTP 的總吞吐 **176.24 → 176.47 tok/s** 幾乎不變、每請求吞吐欄 **48.04 → 47.41 tok/s**，而生成長度 **328,782 → 195,221 token**，接受率 **48.7% → 49.4%**。**不開 MTP**，同目錄記錄的整批 **1,944.43 → 1,462.16 秒（1.33×）**；若改以逐請求 `seconds` 各取中位數再相比，則 **225.74 → 94.69 秒（2.38×）**。相同一批工件選不同統計就會得到不同倍數；2.38× 接近標題並不能證明它是來源。這也支持「少生成而較快」，不支持「每秒能解碼 2.4 倍 token」。

## Agent 對照：可用的結果，不能跨條件比的分數

### DeepSWE v1.1：+8.26 pp，但先看退出原因和分母

- UkisAI 讓兩臂跑 262,144 context（卡上設定）、**113 題 × 3 次**，用 mini-swe-agent 2.4.6、Pier 0.3.1（公開 setup）、Docker、16 並發、任務時限、獨立 verifier。實際成功為 **96/339 → 124/339**；按 job 的 reward 清單自行聚合，每題通過次數增加 **40 題**、減少 **23 題**、持平 **50 題**。結果不是「三次至少成功一次」的 pass@3。例外 **100 → 16**：大多被頂層 harness 統一標作 `NonZeroAgentExitCodeError`（98 → 15），不能直接解讀為服務端故障或全部為過度思考；查到[底座一條原始軌跡][deeptrial]明記 `ContextWindowExceededError`，而若干例外 trial 的 `peak_context_tokens` 逼近 262,144。**推論**：較短軌跡可能讓一部分任務來得及交卷；沒有匹配的 1M／256K 多組實驗與逐例分類，不能判定分差中有多少來自容量、較少卡死或更好的程式修改。公開評估未附這組分差的信賴區間。[評分及逐 trial 工件][deep] · [設定][deepconfig] · [agent scorer][agents]
- [Datacurve v1.1][deeppaper]用原創長程 repo 任務，在乾淨隔離環境把已提交的 patch 用功能測試驗證；它不是日常 coding agent 的整體排名。官方[論文第 5 節][deepmethod]的 pass@1 為逐題成功率平均，約四次／題，排除 provider、verifier、網路錯誤，但 context 耗盡與 agent timeout 計失敗；UkisAI 的腳本以固定總數算 reward（缺試次／未得 reward 算零）。底座原廠 [48.2%][base]也標 mini-swe-agent 2.4.6；UkisAI 說原廠用 1M、自己用較短窗，但只知道 harness 名稱相同不足以確認其餘 protocol。**36.58% 可和同次的 28.32% 比，不能拿來證明勝過原廠的 48.2%，也不能把 19.88 pp 的底座落差全歸因於 context。**

### Terminal-Bench 2.1：少了很多超時，但首輪只差一個通過 trial

- **89 題 × 5 次、131,072 context、Harbor 0.20.0／Terminus 2**；存檔設定為 89 並發、5h agent timeout、1h 單次 LLM 呼叫 timeout、`max`、top-p 1.0。模型卡首輪 **258/445 → 257/445**。底座 **152** 個例外、Swift 首輪 **74**（其中 `AgentTimeoutError` **147 → 67**），所以「更常在時間內結束」與「多解出題」不是一回事。README 明說公開 Swift trace 目錄已更新為超時重跑後 **262/445（58.88%）**；首輪保留 `before_timeout_rerun.*` 分數與 job 彙總，另有四個大型錄影／pane 工件未上傳。不能用重跑版 58.88% 對底座首輪 57.98% 當作同等機會下的提升，也不能假定目錄內每條 Swift trace 都是首輪原件。[首輪與重跑工件][tb] · [工件 README][evals] · [實跑設定][tbconfig]
- [Terminal-Bench 原作者][tbpaper]在 2.1 修了 2.0 的 89 題中 28 題，涉及外部依賴漂移、硬體／容器資源不匹配、題目與測試規格錯位，分數本來就依 **版本 × 模型 × agent × 環境**。Thinking Machines 的同名 2.1 分數 **71.6%** 用 **pi 0.83.0**，不是 Terminus 2；也不要與原廠另列的 Terminal Bench v4.0 混用。對實際 agent，判斷依據應是同一工作負載與工具權限下的通過率、超時、完整任務時間與 token，而不只是一個中位數。[原廠模型卡][base] · [官方 2.1 說明][tbpaper]

## 本機部署：先選哪個檔？

| 發行物（十進位 GB） | 大小 | 取捨 |
| --- | ---: | --- |
| [一般 GGUF][gguftree] `Swift-Inkling-2-Mini-Q4_K_M.gguf` | 18.66 | **首選**。有與同 per-tensor 類型底座的 GPQA 對照；官方模型卡要求 llama.cpp b12600+。文字測試不用取 vision 檔。 |
| [一般 GGUF][gguftree] IQ4_NL／Q8_0／BF16 | 16.1／27.8／52.2 | 同架構不同權重配方，不能把 Q4_K_M 分數照搬；BF16 主檔已超過本機 48 GiB。 |
| [GSQ-RCO GGUF][gsqcard] IQ3_S／IQ3_XXS／Q2_K_XL／IQ2_S | 11.43／10.61／9.79／8.98 | 真有空間壓力才先選 IQ3_S：這四檔對 Swift BF16 的 Wiki next-token KLD 依序 0.0404／0.0564／0.0807／0.1223，**不是**程式、視覺或指令遵循的通過率。 |
| [UkisAI Apple MLX][mlxcard] 4-bit | 17.31 | 四分片，另需 config、tokenizer 和 repo 內模型程式；非專家部分為 group-64 affine 4-bit，專家仍是 NVFP4／MXFP8。發布方用 MLX-LM 0.32.2 驗載，須 Apple Silicon GPU 與 `trust_remote_code=True`，無 DSpark MTP。沒有這組分片的公開同條件成績；範例能以 library 處理圖片，不代表 OpenAI 介面已驗工具呼叫。 |
| [原生混合精度 Safetensors][swifttree] | 19.53 + 0.64 MTP | 給支援 Inkling 的 Transformers／vLLM／SGLang；不是全 BF16。依 [vLLM][vllm]／[SGLang][sglang] 硬體 recipe 選新版或專用映像，別把卡上 262K 啟動例子當作任意顯示卡配置。 |

- **GGUF 影像與 DSpark 是不同檔案。** 圖片需加 Swift 的 `mmproj-Swift-Inkling-2-Mini-BF16.gguf`（642 MB；亦有 F16 639 MB）；GSQ 倉庫另有對應 `mmproj`。GSQ 卡要求 llama.cpp b12611+，如要 DSpark，則 b12720+ 且另取 [ISTA 的 Q8_0 draft][istacard]（約 0.40 GB）。上文 GPQA 32 題的 49.4% 直接量的是 BF16 GGUF 的草稿接受率，不代表其他量化的接受率，也不能當成 Mac 的淨加速。[GGUF 用法][ggufcard] · [GSQ 卡][gsqcard]
- **GSQ 的比較基準是 ISTA 原版同 tier，不是任意同名量化檔。** Swift 版沿用 ISTA 的 tensor 配置，97 個更動 tensor 按 Swift imatrix 量化，另 607 個 GGUF tensor 直接取用 ISTA 的量化 bytes。ISTA 自報 IQ3_S 的 99.2% task-average recovery 是**原版 Inkling**的結果；Swift GSQ 只提供 KLD。普通 GGUF `IQ3_XXS` 13.3 GB 與 GSQ 同名 10.61 GB，兩者不可互換。[GSQ 配方][gsqrecipe] · [KLD 原始摘要][gsqkld] · [ISTA 發行卡][istacard]
- **先 32K，不直接開 1M。** `model_max_length=1,048,576` 是模型設定上限；32K／128K／256K 的全域 F16 KV 粗估分別約 1／4／8 GiB（8 次全域層 visit × 2 K/V × 8 heads × 128 維 × 2 bytes／token），未含滑窗、影像、運算 buffer、draft、併發與 OS。1M 僅這部分約 32 GiB，加上 Q4_K_M 約 17.4 GiB 就超出 48 GiB。這是容量估算，不是 runtime 測值，也不保證量化 KV 可打開更長窗。[官方 config][swiftconfig] · [架構與獨立 cache][vllm] · [原版 M4 Pro 研究](model-inkling-2-mini.md)

### 這台 M4 Pro 的最小對照

1. 初測只需 Q4_K_M 主檔。現有 llama.cpp b12774 已跑過 Inkling 家族且高於發布方門檻，不代表 Swift 已在此機載入。建議獨立埠、單路 32K、`--jinja --reasoning-effort max`、溫度 1／top-p 0.95／top-k 20／min-p 0，先關投機解碼，不讓它和 Flint／Prime 同時做 GPU 壓測。HF 模板本身仍預設 `high`（0.9），`xhigh`／`max` 皆映射 0.99，單靠更換權重不會自動切 `max`。[模板][template] · [GGUF 卡][ggufcard] · [本機既有環境](recursive-flint-m4pro.md)
2. 要**歸因後訓練**，用原版 Inkling 與 Swift、同 per-tensor 量化配方、同 runtime／模板／effort／採樣／context／輸出上限，先配對 `max`。UkisAI [Q4 對照量化 log][q4log]是從原版 BF16 GGUF 另量化的 `base-q4km`，不是這台的 Prime 或 DSFlash；兩者可以當使用體驗對照，不能當原版對照。要**決定適不適合替換 Flint**，應分開做實用對照，直接比解題結果和端到端時間。
3. 沿用本機字母／多限制指令、中文題、較難多檔除錯，再加一次無副作用的工具呼叫回填。有視覺需求才另測圖片並下載 `mmproj`。多 seed 配對，記錄正確交卷率、觸頂／超時、thinking 和 completion tokens、首 token、decode tok/s、整題秒數，以及 peak memory／swap。先在短輸入驗模板與工具，再用較長的實際輸入驗 128K；最後才在同權重上獨立翻轉 DSpark。**沒有本機 Swift 實測，未改服務或下載模型。** [本機 Flint／DSFlash 對照](flint-vs-dsflash-m4pro.md)

[card]: https://huggingface.co/ukisai/Swift-Inkling-2-Mini
[launch]: https://www.reddit.com/r/LocalLLaMA/comments/1yb7r6w/ukisai_swift_inkling_2_mini_586_thinking_x24/
[base]: https://thinkingmachines.ai/model-card/inkling-2-mini/
[product]: https://ukisai.com/products/swift
[qwen1]: https://ukisai.com/news/introducing-swift
[qwen15]: https://ukisai.com/news/introducing-swift-1-5-series
[flash]: https://ukisai.com/swift-1-5-flash-next
[overthinking]: https://arxiv.org/abs/2606.00206
[opd]: https://thinkingmachines.ai/blog/on-policy-distillation/
[protocol]: https://github.com/UkisAI/Benchmark_configs/tree/b17d9b9f18c26b6c149471283021c42380dbbf1c/benchmarks
[pins]: https://github.com/UkisAI/Benchmark_configs/blob/b17d9b9f18c26b6c149471283021c42380dbbf1c/benchmarks/pins.example.env
[common]: https://github.com/UkisAI/Benchmark_configs/blob/b17d9b9f18c26b6c149471283021c42380dbbf1c/benchmarks/common.py
[agents]: https://github.com/UkisAI/Benchmark_configs/blob/b17d9b9f18c26b6c149471283021c42380dbbf1c/benchmarks/agents.py
[deepscript]: https://github.com/UkisAI/Benchmark_configs/blob/b17d9b9f18c26b6c149471283021c42380dbbf1c/benchmarks/deepswe.py
[lcb]: https://github.com/UkisAI/Benchmark_configs/blob/b17d9b9f18c26b6c149471283021c42380dbbf1c/benchmarks/lcb.py
[gpqapr]: https://github.com/UkisAI/Benchmark_configs/pull/3
[evals]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/tree/d719d30f8164052dbf1c953e59f82b0033ac0644
[gpqa]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/tree/d719d30f8164052dbf1c953e59f82b0033ac0644/01-gpqa-diamond
[ifscore]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/tree/d719d30f8164052dbf1c953e59f82b0033ac0644/04-ifbench
[rawtime]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/blob/d719d30f8164052dbf1c953e59f82b0033ac0644/01-gpqa-diamond/base/raw/s0_000.json
[aime]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/tree/d719d30f8164052dbf1c953e59f82b0033ac0644/05-aime-2024-2026
[effort]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/tree/d719d30f8164052dbf1c953e59f82b0033ac0644/11-reasoning-effort
[mtp]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/tree/d719d30f8164052dbf1c953e59f82b0033ac0644/12-mtp
[q4eval]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/tree/d719d30f8164052dbf1c953e59f82b0033ac0644/13-quantized-gguf
[tb]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/tree/d719d30f8164052dbf1c953e59f82b0033ac0644/09-terminal-bench-2.1
[tbconfig]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/blob/d719d30f8164052dbf1c953e59f82b0033ac0644/09-terminal-bench-2.1/base/config.json
[deep]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/tree/d719d30f8164052dbf1c953e59f82b0033ac0644/10-deepswe-v1.1
[deepconfig]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/blob/d719d30f8164052dbf1c953e59f82b0033ac0644/10-deepswe-v1.1/base/config.json
[deeptrial]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/blob/d719d30f8164052dbf1c953e59f82b0033ac0644/10-deepswe-v1.1/base/deepswe/yaegi-go-embed-directives__enFqTbg/agent/mini-swe-agent.trajectory.json
[deeppaper]: https://deepswe.datacurve.ai/blog/deepswe-v1-1
[deepmethod]: https://arxiv.org/html/2607.07946#S5
[tbpaper]: https://www.tbench.ai/news/terminal-bench-2-1
[baserelease]: https://thinkingmachines.ai/news/inkling-2-mini/
[swifttree]: https://huggingface.co/api/models/ukisai/Swift-Inkling-2-Mini/tree/b4c962b25540c023f77ff688919ffd2e454fb62a
[basetree]: https://huggingface.co/api/models/thinkingmachines/Inkling-2-Mini/tree/fcd43a4241eb71e9f56f5f4d4bb125438cc613d9
[swiftconfig]: https://huggingface.co/ukisai/Swift-Inkling-2-Mini/blob/b4c962b25540c023f77ff688919ffd2e454fb62a/config.json
[template]: https://huggingface.co/ukisai/Swift-Inkling-2-Mini/blob/b4c962b25540c023f77ff688919ffd2e454fb62a/chat_template.jinja
[notice]: https://huggingface.co/ukisai/Swift-Inkling-2-Mini/blob/b4c962b25540c023f77ff688919ffd2e454fb62a/NOTICE
[gguftree]: https://huggingface.co/ukisai/Swift-Inkling-2-Mini-GGUF/tree/9200a6d7c23bbc6f9c4438788855b07ec7a645eb
[ggufcard]: https://huggingface.co/ukisai/Swift-Inkling-2-Mini-GGUF/blob/9200a6d7c23bbc6f9c4438788855b07ec7a645eb/README.md
[gsqcard]: https://huggingface.co/ukisai/Swift-Inkling-2-GSQ-RCO-GGUF
[gsqrecipe]: https://huggingface.co/ukisai/Swift-Inkling-2-GSQ-RCO-GGUF/raw/main/RECIPE.txt
[gsqkld]: https://huggingface.co/ukisai/Swift-Inkling-2-GSQ-RCO-GGUF/raw/main/evaluation/kld-summary.tsv
[istacard]: https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF
[mlxcard]: https://huggingface.co/ukisai/Swift-Inkling-2-Mini-MLX-4bit
[q4log]: https://github.com/UkisAI/Swift-Inkling-2-Mini-evals/blob/d719d30f8164052dbf1c953e59f82b0033ac0644/13-quantized-gguf/base/q4_k_m/quantize.log
[sglang]: https://docs.sglang.io/cookbook/autoregressive/ThinkingMachines/Inkling-2-Mini
[vllm]: https://recipes.vllm.ai/thinkingmachines/Inkling-2-Mini
