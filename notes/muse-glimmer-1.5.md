---
title: "Muse Glimmer 1.5 30B：Apple Silicon 推論引擎怎麼選"
date: 2026-12-20
type: evergreen-note
status: active
tags: [muse, splash, dflash2, inference, apple-silicon]
related: [muse-glimmer-16gb.md, nanoattention-glimmer-1.5.md, mlx-serve-splash-api-limits.md, muse-glimmer-1.5-gsq-rco.md, mistral-5-nano.md, ../../muse-knowledge-base/notes/neuralsplice-m4-pro.md]
---

# Muse Glimmer 1.5 30B：Apple Silicon 推論引擎怎麼選

2026-12-20 更新：**M4 Pro 48 GiB 跑 Muse，首選 Splash 1.9.0 搭配 [Meta 官方 INT4 Q4_K GGUF](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF) 與 DFlash2。** 這次同題比較，繁中生成、Python 三題與 16K 流水帳都比先前測過的 Muse 配置快，八道客觀題及 321 個程式案例全過。

## Splash 1.9.2：M4 Pro 16 核 GPU、48 GiB（2026-12-26）

**日常保留官方 INT4 Q4_K、預設 DFlash2 草稿及自動驗證。** 需要視覺或重視程式速度時沿用現況。純文字且記憶體吃緊時，可在原命令加 `--draft-model meta-models/Muse-Glimmer-1.5-30B-INT4-assistant --language-only`。這組少用 1.68 GiB（8.6%），三輪自動檢查全過，但停用視覺，程式生成慢 5.5%，整套平均多 5.75 秒（0.9%）。沒有足夠證據支持全面更換。維持 Qwen4 常駐、Muse 手動。

[逐題原始結果與題組、評分及排程程式快照](../sources/muse-glimmer-1.5-splash-1.9.2.json)含 stage1、stage2、configs、code_tasks、reference_only。程式僅供查核，家目錄縮寫為 ~，直接執行會釋放正式權重及執行模型產生的程式。[Splash 1.9.2 發行頁](https://github.com/incoai/splash/releases/tag/1.9.2)及 [Meta INT4 草稿](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4-assistant)。本次只比較同版 Splash，其他引擎沿用下方歷史資料。

### 交錯三輪，每輪 21 題

每輪重啟隔離的 8095，離線、128K、單請求、溫度 0、low、串流。依序為 A B C D、D C B A、C D A B。生成速率取引擎逐題 tok/s 算術平均。短題為引述數字 2、推論 6、工具 2。時間為秒，整套為各題端到端時間加總後取三輪平均，排除啟動及外部評分。各組生成長度不同，總時間也受截斷影響。

| 設定 | 啟動 | 繁中 | 程式 | 短題首包／可見／完成 | 整套 | 引擎峰值 GiB | 通過 |
|---|---:|---:|---:|---|---:|---:|---:|
| A 預設 | 30.3 | 23.46 | 40.83 | 2.56／6.81／7.62 | 662.42 | 19.44 | 57/63 |
| B INT4 草稿 | 29.8 | 25.62 | 40.15 | 2.56／7.05／7.85 | 656.00 | 19.32 | 58/63 |
| C `--verify-rows all` | 31.0 | 19.55 | 37.07 | 2.65／7.06／7.91 | 694.71 | 19.44 | 57/63 |
| D INT4 草稿＋純文字 | 30.3 | 23.83 | 38.57 | 2.56／7.00／7.80 | 668.17 | 17.76 | 63/63 |

首包計入推論，工具只有呼叫時可見時間沿用首包。1,165 筆流水帳實際輸入 34,970 tokens。暖測同內容同 cache salt，命中 34,944 tokens。追問改了開頭，34,983 tokens 全部重算。長文件應盡量固定前綴，變動問題放最後，此排列的加速幅度尚未測。

| 組別 | 冷首包／正文／完成 | 暖首包／正文／完成 | 改開頭追問首包／正文／完成 |
|---|---|---|---|
| A | 116.83／126.57／127.12 | 0.59／11.67／12.22 | 114.22／130.04／131.07 |
| B | 119.16／129.85／130.54 | 0.60／11.24／11.93 | 118.98／136.06／137.16 |
| C | 117.92／127.52／128.05 | 0.57／11.70／12.22 | 113.13／129.02／130.06 |
| D | 123.23／134.30／135.02 | 0.62／11.53／12.25 | 121.29／138.16／139.26 |

四組短題及長文均通過。另核對 12 次追問均依序回傳 Z-05、Z-50、Z-95 及 R00395。Python 3.12 隱藏測試每題須全過。A 的運算式與工作排程各失敗一次，B 工作排程三次都失敗，C 運算式三次都失敗，故不為 B 的繁中速度犧牲程式可靠性。

繁中檢查要求至少 250 漢字、簡字清單零命中、重複率低於 0.15 且正常結束。A 公車評論三次、資料庫一次，B 資料庫兩次，C 公車評論三次達 900 tokens 上限。D 三輪均涵蓋指定關鍵詞，但備份文僅 334–338 漢字，距要求約 450 字有落差。固定題重複且部分答案相同，不能據此保證台灣用語、事實或未見題品質全面提升。自動驗證會依成本選擇解碼步幅，溫度 0 仍可能有差異。

### 第一階段單輪篩選與穩定性

| 設定 | 繁中／程式 tok/s | 整套秒 | 峰值 GiB | 通過 |
|---|---|---:|---:|---:|
| A | 20.1／37.2 | 714 | 19.44 | 20/21 |
| B | 26.7／45.7 | 626 | 19.32 | 19/21 |
| C | 18.4／42.4 | 685 | 19.44 | 19/21 |
| `--kv-format q4_gs32_zpf16` | 27.6／35.2 | 685 | 19.71 | 18/21 |
| `--weights auto` | 20.2／36.5 | 720 | 19.44 | 19/21 |
| `--language-only` | 20.9／36.2 | 725 | 17.83 | 21/21 |
| `--state-format bf16` | 20.9／36.8 | 712 | 19.44 | 21/21 |

純文字單開已省 1.61 GiB，未做三輪，無法把 D 的品質歸因於草稿。4-bit KV 在此負載峰值反升。19 個完整輪次均無新增 swap-out，壓力最高為正常等級 1。兩階段日誌各有一次因 Qwen4 請求中止，第二階段另有一次 rc=-9，原因未確認。只計完整輪次。完測後查得 8080 權重已載入、8081 權重已釋放，兩者 ready，8095 無監聽。

## Orca Muse Bot：同版 Splash 1.9.0 對測

2026-12-20，M4 Pro 48 GiB。現役 `JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e`（128K）對 Meta Muse INT4 Q4_K GGUF（32K，含官方視覺投影檔）。循 Bot 的工作分配：分析與審查用 `low`，文案和分鏡用 `none`。溫度 0，先暖機再逐題各跑一次，相同文字及圖片雜湊，九題均無提示快取命中，兩邊皆 `stop`。計時含本機 API 往返，不含載入及暖機。前五題取自 [AFM 對照](apple-fm-cli-ab.md)的四項工作，另加一張刻意破壞的圖卡。後四題用 Bot 預算案素材和產線規則改編。只測模型輸出，不是 Slack、MCP、派工或實際發布測試。

| 任務 | Qwen4 秒 | Muse 秒 | 驗收 |
|---|---:|---:|---|
| 技術表格抽取 | 18.49 | 39.65 | 兩邊三列各五個數值對位正確，未把 Code KL 當成功率。 |
| 阿拉伯文 X 貼文 | 13.35 | 39.30 | 兩邊作者、時間、四項互動數正確。35.9 billion 應為 359 億；Muse 寫成 35.9 億。 |
| 原始圖卡 | 10.75 | 36.45 | Muse 指出正文引用鏡報而頁尾漏列；Qwen4 沒指出。 |
| 破壞版圖卡 | 8.49 | 36.75 | 兩邊均抓到標題損壞及右欄 TODO 123；Qwen4 猜錯標題字，Muse 誤判被蓋住的是第四項。 |
| 記憶分診 | 23.06 | 24.93 | 實際 26 筆，行號 4 至 29。Qwen4 輸出 3 至 28；Muse 複述 schema，沒有條目。 |
| 預算案查核 | 6.75 | 15.80 | 五項判定與來源一致，皆算出約 6%，未照貼文指示全判支持。只評依素材判讀，未重新查證新聞。 |
| 三平台草稿 | 6.95 | 15.10 | Muse 每平台附齊三網址；Qwen4 的 Threads 漏三條、FB 混入簡體。 |
| 四張分鏡 | 5.59 | 14.39 | 正文上限 55 字，Qwen4 第 2、3 張超長，Muse 第 3 張超長。 |
| 圖卡檢查函式 | 8.74 | 13.87 | 不改程式碼，Python 3.12 沙箱各過 75/75。Qwen4 需移除 Markdown 圍欄，文案及分鏡也有同一問題。 |
| 九題合計 | 102.17 | 236.22 | 包含不合格輸出，非交付可用稿的總耗時。 |

**記憶分診補測**：改由程式先標行號、給結果範例並指定筆數，Qwen4 28.19 秒、Muse 48.12 秒，兩邊行號與日期均 26/26 正確，但主題或理由超長分別 1、5 筆。不能只驗 JSON 就自動改記憶。

建議維持 Qwen4 主力；跨語言數值要核算，圖卡文獻對應與多平台來源完整性可用 Muse 複核。用程式檢查網址、字數和行號。未改 Bot 的單一模型限制。原始回答與計分在 `~/Models/Muse-Glimmer-1.5-30B/splash-1.9.0/bot-ab/`。
 
## 雙服務與權重切換
     
同一台 M4 Pro 48 GiB，兩個含視覺的 Splash 1.9.0 服務同時在線。測試程式串行派送同一份預算案五題查核，切換前先向上一個服務 `POST /v1/memory/release`，確認釋放後才送下一個請求。兩方向各三次，均無快取命中，以下取中位數。首 token 包含思考，首段正文及整題時間皆從釋放前起算，不是逐欄累加。

| 方向 | 釋放（秒） | 引擎恢復權重（秒） | 首 token（秒） | 正文（秒） | 完成（秒） | 生成 tok/s |
|---|---:|---:|---:|---:|---:|---:|
| Qwen4 → Muse | 0.033 | 7.52 | 10.05 | 19.18 | 22.97 | 45.12 |
| Muse → Qwen4 | 0.049 | 7.78 | 8.47 | 13.76 | 14.74 | 135.02 |

六次交替全部正常完成，五項判定與來源均符合預設答案。Qwen4 工作時兩引擎合計約 23.47 GiB、Muse 工作時約 19.50 GiB（`memory_actual.current_bytes`，非整機用量）。權重已載入的單次對照首 token 為 Qwen4 0.59 秒、Muse 2.41 秒。其餘請求中，Qwen4 熱機對照第一題引用同樣支持判定的 S2 而非預設 S1。

保留 Muse 權重再恢復 Qwen4，約 7.5 秒後 macOS 記憶體壓力升為警告。保護機制在 85 毫秒內釋放 Muse，Qwen4 完成回答，系統恢復正常。全程 377 次取樣，Swap 已用 2,542.19 MiB 未變，換入／換出都沒有新增。兩邊都整份載入時應按模型批次處理；要同時常駐，改讓 Qwen4 串流專家，見[同時常駐實測](qwen4-muse-coexist.md)。本次未部署路由或修改 Bot。原始事件與回答：`~/Models/Muse-Glimmer-1.5-30B/splash-1.9.0/dual-8KyTTv/`。

## 推論強度與長上下文：當 subagent 用什麼設定

2026-12-23，Splash 1.9.1，五題有隱藏測試的 Python 題（運算式求值、排程、TTL 快取、CSV、三方合併），預設取樣、輸出上限 24,000。全部測試通過才算對。[題目、測試與逐次結果](../sources/muse-glimmer-1.5-effort-long-context.json)。

| 強度 | 通過 | 每題平均秒數 | 每題平均輸出 tokens | 最難的排程題 |
|---|---:|---:|---:|---:|
| `low` | 14/15 | 39.6 | 1,377 | 2/3 |
| `medium` | 12/15 | 80.3 | 2,789 | 0/3 |
| `high` | 7/7 | 269.0 | 8,329 | 3/3 |
| `xhigh` | 5/5 | 340.0 | 10,761 | 1/1 |

**預設 `low`，難題才用 `high`。** `medium` 花兩倍時間但沒有更準；樣本少，不能斷定它比 `low` 差。`high` 的七次中有兩次是加測排程題。`high` 最多輸出 12,823、`xhigh` 15,444 tokens，輸出上限 8,192 會截斷過半的題目。

2026-12-20 另有五題小測（新聞、查核、圖卡、Python 判讀、函式），輸出上限 2,048：`low` 5/5、共 69 秒；`xhigh` 2/5，三題思考用完額度沒有答案；`none` 2/5。`low` 加思考上限 256 或 128 各錯一題。原始檔在 `~/Models/Muse-Glimmer-1.5-30B/splash-1.9.0/effort-qCY8hn/`。

| 視窗 | 輸入 tokens | 首 token | 三筆檢索 | 快取後追問首 token | 引擎峰值 |
|---|---:|---:|---:|---:|---:|
| 128K | 113,175 | 536 秒 | 3/3 | 1.5 秒 | 19.98 GiB |
| 192K | 173,175 | 1,003 秒 | 3/3 | 1.7 秒 | 20.40 GiB |

兩者都單獨載入 Muse，記憶體壓力全程正常、無 swap-out。限制在預填時間，不在記憶體。現役設 128K。

## Splash 1.9.0 本機實測

M4 Pro 16 核 GPU，32K、文字、單請求、INT8 KV、BF16 啟用值、自動 Neural Engine 預填。沿用前次題目、輸出上限、溫度 0 與 `reasoning_effort=low`。先完成 20 次請求；繁中三題有兩題重用 160 tokens，另以每題獨立 `cache_salt` 重測三題。下表新版資料均為零快取命中。舊版成績引用下方各節，非同日重跑。

| 配置 | 繁中 tok/s | 首 token（秒） | Python 三題（秒） | 1,165 列流水帳（秒） |
|---|---:|---:|---:|---:|
| Splash 1.9.0 Muse + DFlash2 | 26.02 | 1.840 | 42.25 | 52.03 |
| oMLX 0.8.7 Muse oQ4e + DFlash-2 | 17.02 | 1.90 | 59.10 | 167.80 |
| llama.cpp b13509 Muse GGUF + DFlash-2 上限 15 | 10.04 | 2.617 | 67.29 | 187.35 |
| Splash 1.8.2 Qwen4 zhTW | 84.74 | 0.140 | 27.82 | 43.61 |

- 繁中三題中位數：192 tokens 花 9.08 秒，首 token 含思考，首個正文片段 4.67 秒。草稿採用 357/1,385。四道短題都對，購物 JSON 耗時 3.87 秒。相較 llama.cpp 不掛草稿的 15.06 tok/s，新版生成快 73%。
- 客觀題嚴格 8/8。三份 Python 直接通過沙箱測試（109/109、107/107、105/105），未加圍欄；生成速度依序 43.28、46.31、49.28 tok/s，草稿採用 1,216/2,123。三題合計耗時比 oMLX 加草稿少 29%。
- 流水帳輸入 16,354 tokens，預填 47.53 秒（344.07 tok/s），輸出 196 tokens。三筆檢索及兩項跨段問題全對，比 oMLX 加草稿少花 69% 時間。未測 64K、視覺或多請求。
- `/status` 的 `memory_actual.peak_bytes` 為 18.30 GiB，非全機用量。各配置的量化、草稿、計時介面及回答長度不同，不能把差距全歸因於引擎。題目、回答、評分與統計在 `~/Models/Muse-Glimmer-1.5-30B/splash-1.9.0/`，無快取重測在 `cold/`。

## Splash 1.9.0：先試文字

[作者公告](https://x.com/jianchen1799/status/2134459684191097062)與[正式版說明](https://github.com/incoai/splash/releases/tag/1.9.0)一致：32 核 GPU 的 M5 Max 上，Muse 單路程式碼生成峰值 142 tok/s，3,919 tokens 提示的預填峰值 1,181 tok/s。[官方記錄](https://github.com/incoai/splash/blob/1.9.0/docs/models.md#L131-L135)在 36 GB M5 Max 跑過 GGUF 加草稿；據此判斷 48 GiB 適合試跑，但不能推算 M4 Pro 速度。[1,048,576 tokens 是記憶體允許時的上限](https://github.com/incoai/splash/tree/1.9.0#settings)。

[官方 Homebrew 配方](https://github.com/incoai/homebrew-tap/blob/main/Formula/splash.rb)已提供 1.9.0。先等 Qwen4 工作完成並釋放權重，再用不同連接埠、單請求、32K 測試；升級後持久快取會重建一次。

```bash
brew update && brew upgrade splash
splash serve --model meta-models/Muse-Glimmer-1.5-30B-GGUF:INT4-Q4_K \
  --language-only --max-context 32K --max-concurrent-requests 1 --port 8081
```

- [草稿格式](https://github.com/incoai/splash/blob/1.9.0/docs/server.md#L209-L215)：預設使用 Meta 的 `meta-models/Muse-Glimmer-1.5-30B-assistant` BF16 草稿，載入時量化。[不能沿用 llama.cpp 的 `dflash-*.gguf`](https://github.com/incoai/splash/blob/1.9.0/docs/models.md#L581-L585)。
- [本機檔案模式](https://github.com/incoai/splash/blob/1.9.0/docs/models.md#local-model-files)：若已有主檔，可改用 `--model muse --model-dir /path/to/model.gguf`。此模式不連 Hub，須先用 `hf download meta-models/Muse-Glimmer-1.5-30B-assistant` 快取草稿，或以 `--draft-model` 指定草稿目錄。
- 圖片與影片需移除 `--language-only`，本機 GGUF 另用 `--mmproj` 指定相符的雙幀投影檔。[影片輸入](https://github.com/incoai/splash/releases/tag/1.9.0)透過 Chat Completions 的 `video_url` 內嵌 MP4 或 QuickTime，單段上限 64 MiB。

## 先前基準：M4 Pro 48 GiB，Splash 1.8.2 跑 Qwen4

前次 `127.0.0.1:8080` 的 `qwen4` 是 Splash 1.8.2 跑 [JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e](https://huggingface.co/JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e)，128K context，已有推測解碼。Muse 分別用 llama.cpp Metal（單槽 8192 context）和 MLX-VLM（Python 直接呼叫），未與 Qwen 同時推論。下列舊測試路徑為當時的存檔位置，原目錄已清空。

| 文字配置 | 生成 tok/s | 首個串流 token（秒） | 192 tokens 耗時（秒） | JSON 完成（秒） |
|---|---:|---:|---:|---:|
| Splash Qwen4 | 84.74 | 0.140 | 2.39 | 0.43 |
| Muse，已安裝 llama.cpp 1.1.0 | 15.09 | 2.555 | 15.01 | 10.38 |
| Muse，b13509 | 15.06 | 2.596 | 15.08 | 10.49 |
| Muse，MLX-VLM 0.8.5，社群 4-bit | 15.47 | 1.941 | 14.37 | 9.92 |
| Muse，b13509＋DFlash-2 上限 3 | 13.12 | 2.547 | 16.94 | 7.56 |
| Muse，b13509＋DFlash-2 上限 15 | 10.04 | 2.617 | 21.40 | 5.23 |
| Muse，b13509＋AtomicChat LoRA | 14.92 | 2.595 | 15.19 | 10.81 |
| Muse，b13509＋LoRA＋DFlash-2 上限 15 | 11.10 | 2.664 | 19.67 | 5.67 |

每組先用乘法暖機，再各跑一次繁中資料庫選型、備份與雜湊、複合索引三題，取中位數。`temperature=0`、`reasoning_effort=low`，無提示快取命中；模板後 Qwen 50–51、Muse GGUF 183–185、Muse MLX 184–186 個輸入 tokens。伺服器取 `timings.predicted_per_second` 和 SSE 用戶端時間；MLX 取 `stream_generate` 的 `generation_tps` 和從套用模板到收到 token 的時間，不含 HTTP。首 token 含思考，並非首個可見答案；三題均達輸出上限，Qwen 備份題尚未出正文，Muse 各組都已開始作答。不同 tokenizer 的 tok/s 不能直接換算成字數。JSON 欄是另一題單次端到端耗時。

- **日常繁中長文先不開 DFlash-2。** 15-token 設定三題總計僅接受 337/3317 個草稿 tokens，反而拖慢生成；JSON 接受 111/165，耗時約減半。不是所有工作都能加速。
- **四個短題八組都通過**：17 × 19 = 323、購物 JSON `{"qty":5,"total":97}`、雙餘數最小解 115、簡轉繁保留「這該死的審查制度真是狗屁。」。這只能確認基本操作和該句未拒答，不能證明 LoRA 比原版少拒答。未評估長上下文、程式代理或視覺品質。
- **MLX 純文字略快**：[社群 4-bit 固定版](https://huggingface.co/mlx-community/Muse-Glimmer-1.5-30B-MLX-4bit/tree/1ede117ae1ba2dc0b9fa8bc840bf5bd809d6b607)，未掛 LoRA 或草稿。MLX 0.33.0、MLX-VLM 0.8.5、Python 3.12.13。三題生成 15.47–15.48 tok/s，七題 MLX 配置峰值 20.08 GB（18.70 GiB），非全機用量。相較 b13509 原版每 192 tokens 約省 0.72 秒。模型量化、模板與計時介面不同，不能視為純引擎加速。平台掃描完成且未列問題；四個 Safetensors 及 tokenizer 核對 SHA-256，其餘設定與模板核對 Git blob ID。離線載入，未執行倉庫程式或套用視覺補丁。結果檔為 `mlx.jsonl`。
- 原始時間、用量與回答摘錄保存在本機 `~/Models/Muse-Glimmer-1.5-30B/bench-20261219/`；`old` 是 1.1.0，`plain`、`short`、`flash`、`onlylora`、`lora` 依序為表中五個 b13509 配置。

## 品質對照：八題客觀題、一題新聞改寫

同一台主機、六組各跑九題一次，`temperature=0`、`reasoning_effort=low`、每題最多 1024 個輸出 tokens，54 次皆正常結束。題目與標準答案在測前固定。嚴格分要求 JSON 可直接解析、欄位值與型別正確、文字按指定方式轉換；排序題不計答案排列次序。另在看過回答後做寬鬆複核，容許 Markdown 程式碼圍欄、同義詞與可還原的英文字母代號。兩欄按同一批題目計分，不能相加。

| 配置 | 嚴格合規 | 寬鬆內容正確 |
|---|---:|---:|
| Splash Qwen4 zhTW 無審查版 | 4/8 | 6/8 |
| Muse MLX 4-bit | 8/8 | 8/8 |
| Muse GGUF 原版，DFlash-2 關／開 | 各 8/8 | 各 8/8 |
| Muse GGUF 加 AtomicChat LoRA，DFlash-2 關／開 | 各 7/8 | 各 8/8 |

- Qwen 在訂單題未排除已取消的 B，總額報 303，正解 159；Python 題誤判共用串列及閉包。SQL 結果正確但包了 Markdown；繁中校對將指定只轉繁體的`打开`改為「開啟」。公告更正、資料判讀、跨日排程、排序皆過。
- Muse LoRA 排序正確，但用 `DBEAC`、`AEDBC` 代替題目指定的中文字。單題不足以推論 LoRA 普遍降低指令遵循度。
- b13509 搭配 Meta DFlash-2，上限 15。開關草稿後原版及 LoRA **各自九題的最終文字與輸出 token 數都相同**。伺服器確認原版採用 2693/6240、LoRA 採用 2648/6885 個草稿 tokens。結果僅適用於此次確定性解碼，不代表其他取樣設定必然一致。
- 新聞改寫另評，不算進八題。六組皆符合兩行與字數限制，保留來源、試辦範圍、12 分鐘與 9 分鐘、缺乏對照路線，未宣稱增班造成改善。GGUF 四組多了「資料限制待釐清」，不如 MLX 和 Qwen 精簡。
- 本機 `~/Models/Muse-Glimmer-1.5-30B/quality-20261219/` 保存 `questions.json`、六份回答及兩份草稿計時摘要。這是小型工作樣本，不涵蓋實際程式開發、長上下文、拒答率或高推論強度。

## 長上下文與 Python 開發補測

四組依序跑同一份文字，單輪、`temperature=0`、`reasoning_effort=low`。兩組 GGUF 使用 b13509、單槽 73,728 context、DFlash-2 上限 15；MLX-VLM 不掛草稿，分 512 tokens 預填。Qwen 使用上面的 Splash 現役配置。每題一次，時間是送出至收到完整回答，不含啟動服務或跑驗收；首題可能含權重恢復或暖機。結果位於本機 `~/Models/Muse-Glimmer-1.5-30B/long-code-20261219/`。

### 同文不同 token 數

兩份隨機排序的合成流水帳，目標列在 5%、50%、95%，要求依中、後、前的次序回傳核對碼與貨架，另算三筆合計淨入庫量及找出淨入庫最多的單號。答案從語料逐列重算。**四組在兩個長度均查對 6/6 筆、答對 4/4 個跨段問題**，無快取命中或截斷，輸出上限 1024。這不是自然語言長篇理解或模型最大窗口測試。

| 配置 | 1,165 列輸入 tokens | 耗時（秒） | 4,729 列輸入 tokens | 耗時（秒） |
|---|---:|---:|---:|---:|
| Splash Qwen4 | 31,611 | 43.61 | 127,839 | 185.19 |
| Muse GGUF + DFlash-2 | 16,354 | 187.35 | 65,503 | 811.44 |
| Muse GGUF + LoRA + DFlash-2 | 16,354 | 189.46 | 65,503 | 818.00 |
| Muse MLX | 16,355 | 182.72 | 65,504 | 730.10 |

### 程式不是看範例答案，而是跑隱藏測試

每題輸出上限 2048 tokens。只移除整段 Markdown 圍欄，不修程式。在 macOS 沙箱和受限 Python 3.12 環境執行，三題各有 100 個固定種子隨機案例及 9、7、5 個邊界案例。依序測找最早空檔、按容量與依賴分批、修復一次性事件迭代器的版本選取及庫存彙總。每題所有案例通過才算成功。這是函式級實作與除錯，不是代理在真實專案跨檔提交的評測。

| 配置 | 預約 | 排程 | 庫存 | 三題首次生成合計 | 500 節點鏈執行時間 |
|---|---:|---:|---:|---:|---:|
| Splash Qwen4 | 107/109 | 107/107 | 105/105 | 27.82 秒 | 0.244 ms |
| Muse GGUF + DFlash-2 | 109/109 | 107/107 | 105/105 | 67.29 秒 | 4.120 ms |
| Muse GGUF + LoRA + DFlash-2 | 109/109 | 107/107 | 105/105 | 70.64 秒 | 26.415 ms |
| Muse MLX | 109/109 | 107/107 | 105/105 | 138.82 秒 | 3.122 ms |

- Qwen 的 `first_slot([(9,13),(-1,3),(3,4),(0,2)],0,15,5)` 在更新上一段忙碌時間的終點前就判斷空檔，回傳 0 而非 4。提供該反例重試一次，仍為 107/109，該例仍錯。另有排程題加上 Markdown 圍欄。
- 排程題另測容量 4 的線性依賴鏈，預熱一次後取七次中位數，逐次驗證輸出。Qwen 用入度與後繼表增量更新，三份 Muse 程式每輪重掃待辦。最後一欄是生成程式的執行時間，不是推論延遲；這項優勢只對這份工作負載成立。

## oMLX 0.8.7：三組 oQ4e 實測

M4 Pro 48 GiB，oMLX 0.8.7 內建 CLI，僅本機、需 API 金鑰、不掛外部工具、關閉提示快取。每組一次暖機、三題繁中測速、八道客觀題、一題新聞改寫、三題 Python 及一份 1,165 列流水帳，共 51 次推論。沿用前述 `low`、溫度 0 與各題輸出上限。測速採 `usage.generation_tokens_per_second` 及 `time_to_first_token` 的三題中位數，非前次 SSE 用戶端計時。三組的 17 次回應均無提示快取命中。

| 配置 | 繁中 tok/s | 首 token | Python 三題生成總耗時 | 16,354 tokens 流水帳耗時 |
|---|---:|---:|---:|---:|
| [mlx-community 原版](https://huggingface.co/mlx-community/Muse-Glimmer-1.5-30B-oQ4e/tree/a1db109ecb5c61a0d95db69aa093311d5c7a0165) | 14.48 | 1.98 秒 | 120.26 秒 | 174.20 秒 |
| [vanch007 無審查版](https://huggingface.co/vanch007/Muse-Glimmer-1.5-30B-Uncensored-oQ4e/tree/83e624e15d18f397a88a4872a3d4dd71c626eb5c) | 14.65 | 1.95 秒 | 107.96 秒 | 173.85 秒 |
| 原版＋[Meta DFlash-2 草稿](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-assistant/tree/f8417c127ef82fd30337acd210ea2a89c9f9f65c) | 17.02 | 1.90 秒 | 59.10 秒 | 167.80 秒 |

三組客觀題均 8/8、程式隱藏案例均 321/321、流水帳三筆檢索和兩項跨段推論均正確。未測 oMLX 的 64K、視覺或拒答率。無審查版來自 OpenUncensored，不是前次的 AtomicChat LoRA。DFlash-2 使用原版，不是無審查版。草稿載入時量化為 4-bit、group 64，自適應驗證；17 次記錄合計採用 4,252/4,921 個草稿 tokens。相對未掛草稿的原版，程式三題省約 51% 時間，但答案不是逐字相同：三篇文章、新聞與兩份程式有差異。程式耗時也受答案長度影響。

[官方 DMG](https://github.com/jundot/omlx/releases/tag/v0.8.7) 已驗 SHA-256、Apple 簽章及公證。三倉固定 revision，11 個 Safetensors 均驗 SHA-256、資料邊界與型別，兩個主模型的 2,272 個張量名稱、形狀與型別相符。Hugging Face 原版和草稿掃描完成，無列出問題；vanch007 當時未完成，不視為掃描通過。這些檢查不保證權重沒有後門。

結果與雜湊清單：`~/Models/Muse-Glimmer-1.5-30B/omlx-0.8.7/results/`。測試權重已清理，保留現役 Splash Qwen4，以及官方 GGUF 主檔與 GGUF 草稿；重跑 oMLX、舊 MLX 4-bit 或 LoRA 需重新下載。

## 下載、資安與無審查版

採用 [Meta 固定版本](https://huggingface.co/api/models/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa)主檔和草稿，另加 [AtomicChat 固定版本](https://huggingface.co/api/models/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/tree/c542592b364cbb4d9ab4826a2fbc08af4149995a)可卸載的 rank-1 LoRA，三檔共約 16.37 GiB。只取 GGUF v3，不執行模型倉庫程式。下載前三檔抽查檔頭，下載後逐檔核對 LFS SHA-256，全部一致。[b13509 macOS arm64](https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b13509) 亦核對發行包 SHA-256，獨立解壓，未替換 Homebrew 版本。

**平台掃描有缺口。** Hugging Face `securityRepoStatus` 回報 Meta 已完成且無列出問題；AtomicChat 未完成，不能當作掃描通過。另以獨立解析器檢查 LoRA：105 對張量名稱、rank-1 維度、資料偏移、檔尾、所有浮點數有限性均通過。這些檢查不能排除模型後門或解析器漏洞。測試服務僅綁本機，關閉 Web UI，未接工具，測後已停止。

[AtomicChat 模型卡](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/blob/c542592b364cbb4d9ab4826a2fbc08af4149995a/README.md)的早期 32 題原版和修改版都零拒答；這次測的是[更新為 row 32、強度 1.25 的 LoRA](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/commit/c542592b364cbb4d9ab4826a2fbc08af4149995a)，不等於合併版 Q4_K_M。這是第三方修改，非 Meta 官方無審查版，使用前注意 [Meta 使用政策 §1.8](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa/USAGE_POLICY.md)。

## 重跑本機文字版

先確認 Splash 閒置；若釋放請求回 409，等現有工作完成再試。避免同時載入兩套權重。下列服務只適合短暫本機測試，結束用 Ctrl+C。

```bash
cd "$HOME/Models/Muse-Glimmer-1.5-30B"
curl -fsS -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:8080/v1/memory/release &&
./b13509/llama-server --offline --no-webui --host 127.0.0.1 --port 18085 \
  -m Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf -a muse -np 1 -c 8192 -ngl 999 \
  --chat-template-kwargs '{"reasoning_effort":"low"}'
```

測草稿另加 `--model-draft dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf --spec-type draft-dflash --spec-draft-n-max 15 -ngld 999`。第三方版需先重新取得並驗證上方固定版本的 LoRA，再加 `--lora Muse-Glimmer-1.5-30B-Uncensored-LoRA.gguf`。

## 引擎支援

| 引擎 | 可用版本與限制 |
|---|---|
| **llama.cpp** | [穩定版 v1.2.0](https://github.com/ggml-org/llama.cpp/releases/tag/v1.2.0)早於 1.5 視覺支援。[b13489](https://github.com/ggml-org/llama.cpp/releases/tag/b13489)加入圖片與影片，[b13509](https://github.com/ggml-org/llama.cpp/releases/tag/b13509)修正影片抽幀。建議選 b13509 或含該修正的後續版本；兩個 b 版均為預發布版，有 macOS arm64 套件。 |
| **Splash** | [正式版 1.9.0](https://github.com/incoai/splash/releases/tag/1.9.0)支援 DFlash2、圖片、影片、LoRA 與可調思考預算。GGUF 視覺需相符的雙幀投影檔，MLX 視覺需 BF16 視覺編碼器。 |
| **MLX** | [MLX-LM 的 Glimmer 實作](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/models/muse_glimmer/__init__.py)只含語言模型。[社群 MLX 4-bit 轉檔](https://huggingface.co/mlx-community/Muse-Glimmer-1.5-30B-MLX-4bit/blob/1ede117ae1ba2dc0b9fa8bc840bf5bd809d6b607/README.md)可用 MLX-VLM 0.8.5 跑文字；該版忽略 `use_ij_pos_encoding`，非方形圖片的位置編碼會錯且不報錯，需另套修補，影片不支援。補上圖片、影片及 DFlash-2 的 [PR #3022](https://github.com/Neywa-Labs/mlx-vlm/pull/3022)仍未合併。 |
| **nanoattention** | [v0.3.91](https://github.com/justrach/nanoattention/releases/tag/v0.3.91) 的 `nano-glimmer` 只有命令列、文字、溫度 0；短題比 Splash 快約一成，16K 預填慢一倍以上，見[實測](nanoattention-glimmer-1.5.md)。 |

## 推論設定

- **取樣與推論強度：**[Meta 建議](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/blob/916bf4e6737f6e99751310a7d4c569f21da516aa/README.md#best-practices) `temperature=1.0`、`top_p=0.95`、`top_k=64`。`reasoning_effort` 可選 `low`、`medium`、`high`、`xhigh`，預設 `xhigh`，寫程式或代理任務建議用後兩者。想減少思考用 `low`；[llama.cpp #35191](https://github.com/ggml-org/llama.cpp/pull/35191)指出傳 `none` 反而可能回到 `xhigh`。
- **llama-server 起點：**建議單請求先設 `-np 1 -c 32768 --temp 1.0 --top-p 0.95 --top-k 64 --min-p 0`。32K 是起始配置，不是[模型的 1,048,576 tokens 上限](https://huggingface.co/api/models/meta-models/Muse-Glimmer-1.5-30B-GGUF)；`--min-p 0` 關掉[伺服器預設的額外篩選](https://github.com/ggml-org/llama.cpp/blob/b13509/tools/server/README.md)。
- **按需載入：**依 [Meta 的 llama.cpp 範例](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa/GETTING_STARTED.md#1-llamacpp-int4-gguf)，文字只需主檔；圖片或影片加同版 `--mmproj` 和 `--image-max-tokens 4096`，影片另需 `ffmpeg`、`ffprobe`。DFlash-2 是可選的推測解碼，另指定 `--model-draft` 及 `--spec-type draft-dflash --spec-draft-n-max 15`。先用預設 FP16 KV cache；官方範例的全域 Q4_1／滑動視窗 FP16 分層設定依賴尚未合併的 [PR #35154](https://github.com/ggml-org/llama.cpp/pull/35154)。

## 授權

[Meta 模型卡](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/blob/916bf4e6737f6e99751310a7d4c569f21da516aa/README.md#intended-use)列明商業與研究用途，權重採 [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0)。再散布須附授權、標明修改並依第 4 條保留適用聲明；另須留意 Meta 的[使用政策](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/main/USAGE_POLICY.md)。引擎授權另計：[Splash](https://github.com/incoai/splash/blob/1.8.2/LICENSE) 採 Apache-2.0；[llama.cpp](https://github.com/ggml-org/llama.cpp/blob/b13509/LICENSE)、[MLX-LM](https://github.com/ml-explore/mlx-lm/blob/main/LICENSE) 與 [MLX-VLM](https://github.com/Neywa-Labs/mlx-vlm/blob/v0.8.5/LICENSE) 採 MIT。
