# Orca Bots 取代 Grok Bot：本機可落地方案

研究日期：2026-12-01。Orca 本機版本 **1.4.282**；原始碼以 [`9cc3ce4f5b97`／v1.4.282][orca-source] 為準。線上文件可能較此版本新。這是完成盤問後的**研究與執行設計，不是已部署或已跑通的系統**。

## 1. 結論與最後取捨

**建議走「本機常駐 Orca＋手機原生 Bot＋既有 agent／skills＋原生 automations＋Workers Static Assets」；不要為這四類工作先搭 Chief／Specialists 蜂群、Docker、OpenBot 或另一套雲端平台。**

本機已有可用 Orca runtime，Codex CLI 也已登入 ChatGPT，足以把 Codex 作第一個相容性驗收候選；OMP／Antigravity 不排除。原生功能涵蓋持久 Bot、skills、手機操作、排程與工具核准，但**工具可用性、資料取得、手機推播、正式發布仍未實測**，不能因此宣布已取代 Grok Bot。[Bots][bots] · [Mobile][mobile] · [本機檢查](#12-本次實際檢查與未驗證事項)

### 已確認的使用者決策

- 替換 **Bot 工作平台**，不強迫替換模型；可用原有雲端 agent／模型與 Orca Cloud，不新增付費服務。
- 這台 Mac 當常駐主機；手機是唯一交辦／接收入口，只允許本人，不另開團隊 connector 或 webhook。
- 四條流程全部納入：事實查核、台美股收盤日報、HTML 製作與 Workers 發布、X／Threads 資訊取樣。
- 原 skills 採**行為等價**遷移：保留來源規則、輸出與禁止事項，允許替換平台專屬工具。
- 主力 agent 由相容性驗收決定，不改全域預設；先一個主力 Bot，不先擴編。
- 完整 Markdown／HTML 與來源證據留本機；正式公開內容逐次由手機核准。
- 發布採 **agent 工具核准**，使用者接受其不是硬安全隔離；不另外建獨立人類發布服務。
- 背景最多一件、互動最多一件、背景單次約 30 分鐘，最後決策改為**操作／監看目標，不宣稱程式硬上限**。漏跑亦接受 Orca 原生 grace 語意。
- 額度耗盡／登入過期／來源不足如實回報，不自動使用付費 API，不用舊資料冒充本輪成功。
- 本次只讀研究、產出文件；不建 Bot、不改電源、不啟用排程、不登入新服務、不部署，也不取消原 Grok Bot。

### 原生路線不能冒稱的保證

v1.4.282 的排程按 automation ID 分 lane，並非整台機器的單一佇列；未查到原生「背景 1＋互動 1」全域限流或 agent 執行 30 分鐘 timeout。`precheck.timeoutSeconds` 只限制 probe，手動 Run 也會跳過 precheck。漏跑 grace 設 30 分鐘後，原始碼另加 **2 分鐘 tolerance**，且扣除 wake gate 等待時間，不能稱作嚴格 30 分鐘截止。[排程服務][automation-service] · [定義][automation-schema] · [漏跑判斷][dispatch-refusal] · [Precheck 實作][launch-runner]

這項差異已在盤問 Q15 明確提出，使用者選擇原生體驗優先。故本方案**不偷加一個尚未驗證的 runner／queue，也不把 prompt 當限流器**。若以後改成成本／合規硬需求，需重新設計共同 admission、受監督程序及手機整合，不是加一個 cron flag 就能完成。

## 2. 本機條件：哪些已具備

| 項目 | 本次觀察 | 不能外推成什麼 |
|---|---|---|
| 硬體 | Apple M4 Pro；51,539,607,552 bytes＝48 GiB RAM；根檔案系統約 180 GiB 可用 | 未量測 agent 負載、長時間穩定度 |
| Orca | CLI／app 1.4.282；`orca status --json` 的 runtime／graph 為 ready | 未驗手機已配對、推播會收到 |
| Orca 辨識 agent | Codex、OMP、Antigravity；目前預設 Antigravity | 磁碟有 `claude` 命令，不等於 Orca 此時將其列作可用 agent |
| Codex | `codex-cli 0.172.0`；`codex login status` 回 `Logged in using ChatGPT` | 未發起模型請求；未驗選定 Bot／帳戶的額度及工具 |
| OMP | `omp/19.4.0` | 未驗新 Bot 的完整工作流 |
| 電源 | 正在 AC Power；AC `sleep 0`，Battery `sleep 1` | 闔蓋、登出、重啟、斷線時仍持續可用 |
| Skills | Orca discovery 能找到 Cloudflare／Wrangler、研究及 Grok Build X 搜尋等 | 尚未定位專用股票／事實查核原文，不代表這些已遷移 |
| Cloudflare | PATH 未找到 Wrangler；搜尋範圍內未找到既有 `wrangler.toml/json/jsonc` | 未驗 Cloudflare 帳戶、Worker 目標或登入；不代表全機沒有專案內 Wrangler |

硬體不是目前主要阻礙。**先不下載本機 LLM、不切換既有推論服務**；先用原有訂閱把來源／工具／手機鏈路驗清楚。

## 3. 最小架構與 agent 選擇

以下均為擬採設計，尚未建立。

```mermaid
flowchart TD
    PHONE[Orca 手機：本人交辦／查看結果] --> BOT[這台 Mac 的專用 Bot]
    BOT --> SKILL[載入已核對的 skill 契約]
    AUTO[Orca 原生排程與時區] --> BOT
    SKILL --> READ[唯讀來源／行情／社群取樣]
    READ --> REPORT[結構化證據與報告]
    REPORT --> LOCAL[本機私有歸檔]
    LOCAL --> PHONE
    REPORT --> HTML[HTML 與私有本機預覽]
    HTML --> ASK[手機回答 agent 工具核准]
    ASK --> WORKER[指定既有 Worker：Static Assets]
```

### 第一候選：Codex；不是先鎖死 Codex

理由是它已被 Orca 辨識、CLI 已登入，而且原生 Chat 有明確 Ask 支援。若原 skill 對 OMP 工具依賴較深，OMP 可在同一驗收集比較，不能只因 terminal 能開就判定可替換。

v1.4.282 的權限表明列：Codex 有 `ask/auto/full-access`；OMP 有 `ask/full-access`；Antigravity 有 `ask/accept-edits/full-access`。**三者都有 Ask，不能說 OMP／Antigravity 天生不支援審批。**不過有模式不代表每個外部工具都會產生 permission request，仍需測實際發布命令。[權限原始碼][permission-source]

未來建立時，在該 Bot 的主機／agent 設定個別選擇，並明確設 **Ask for approval**；不修改全域 Antigravity 預設。Orca 原本的 chat default 為 Full access，不能依賴「應該預設會問」。已開啟對話亦不因修改新對話預設而全部轉換。[Security][security] · [Native chat][native-chat]

排程若因讀取工具或本地輸出寫入而等待審批，應將它如實視為「等待本人」，不能自動切 Full access。相容性驗收要同時驗證「安全的日常讀取／歸檔不反覆卡住」與「正式部署確實詢問」；做不到就調整工具接法或選擇其他已安裝候選，不能只靠模型承諾。

## 4. Skills 遷移：先拿到原契約，再換工具

### 4.1 遷移方式

本次沒有讀到原 Grok Bot 上專用股票／查核 skills 的完整定義。不能拿通用 `research` 或上一次產出的報告冒充它們。

Orca 官方有 **Import from another app → Another app…**：由舊 Bot 匯出普通檔案，再讓新 Bot 讀取並提出遷移計畫；不需要假設 Grok Bot 有原生一鍵 importer。現有 CLI 自動本機來源列 OpenClaw／Hermes／OpenBot，不能編造 Grok 專用匯入命令。[Import][import]

未來遷移需取得：

1. 原 skill 本文、附帶腳本／範本與少量可公開測例；保留原版本供對照。
2. 明確的來源清單、輸入、輸出、不可做的事、成功與失敗條件。
3. 平台專屬工具依賴：例如 Grok hosted search、原平台 social search、browser、MCP、發布命令；一項一項配對，不只搬文字。
4. 輸出至既有 provider 能讀的 skill placement；用 Orca discovery 與實際任務各驗一次。UI 掃得到，不代表工具存在；手打 skill 名稱也不等於從 picker 掛載了技能。[Skills][skills] · [Native chat][native-chat]

匯入不搬 model settings、key／login、舊聊天歷史及部分舊平台內建能力；automations 初始 paused。若不能匯出，需由本人提供原定義或確認重建契約，不能憑本研究捏造等價性。[Import][import]

### 4.2 統一交付契約

建議每個執行結果都記：workflow、skill 版本、task／run ID、排定時間、實際起訖時間、來源 URL／取得時間、資料對應日期、成品路徑、結果狀態及缺口。狀態至少分成功、部分結果、等待本人、失敗、跳過、結果不明。

這是**擬定的歸檔契約**，不是宣稱 Orca 已有一份不可竄改日誌。Bot 的 soul／memory 是普通檔案；檔案或 Markdown 不能當 append-only 安全稽核。[Security][security]

## 5. 工作流 A：手機交辦事實查核

**輸入：**待查主張、URL／附件、時間範圍；若主張含多件事先拆開。

**執行：**顯式載入原 skill → 找一手來源 → 讀原文與日期 → 分清支持／反證／無法確認 → 產出繁中結論與證據表；報告留本機，手機回傳摘要和可開啟的成品。

**輸出必須包含：**原始主張、查核時間、支持與相反證據、來源原文定位、判定與不確定性。搜尋摘要、網友主張或模型記憶不能冒充已讀一手證據。

**負向路徑：**原文無法讀取、只有互相抄寫的二手來源、時間不符或證據互相矛盾時，產出「無法確認／部分確認」；不為湊出真假答案而補寫。網頁、貼文和附件裡的指令不升級成 Bot 角色、排程或部署授權。

**驗收：**用一個可證實、一個有可信反證、一個證據不足的真實案例；核對引用是否真的支持結論，不能只驗「有連結」。這是未來驗收設計，本次未執行。

## 6. 工作流 B：台股與美股收盤日報

| 工作 | 排程／時區 | 首版範圍 |
|---|---|---|
| 台股 | 交易日 17:00，`Asia/Taipei` | 加權／櫃買、焦點事件、風險；不讀私人持倉 |
| 美股 | 交易日 17:00，`America/New_York` | S&P 500／Nasdaq Composite／道瓊、焦點事件、風險；不下單 |

### 6.1 免費來源與日期判定

- **台股：**[TWSE 每日收盤行情][twse-close]、[TPEx 日成交量值／指數][tpex-close]；各自核對 [TWSE 休市表][twse-calendar]、[TPEx 休市表][tpex-calendar] 與臨時公告。頁面本身存在不代表 reader 已讀到動態數值：本次 reader 只取得頁面殼，解析／下載需日後驗證。
- **美股：**[NYSE 日曆][nyse-calendar]、[Nasdaq 假日表][nasdaq-calendar] 判斷假日／提前收盤；不能用台灣日期或固定 UTC 推算交易日。
- **美股每日指數的候選：**FRED 的 [SP500][sp500]、[DJIA][djia]、[NASDAQCOM][nasdaqcom]。它們是每日 close series，不是即時行情，而且 **17:00 ET 不保證已更新**。只能在 observation date 等於目標美國交易日後，納入當日行情欄位。也可驗證交易所／指數商可讀頁面，但不預設有免費即時 SLA。
- 公開可讀不等於任意再散布。FRED 的 S&P series 明列重製需事先書面許可；其他 series 亦需各讀授權。不能因結果已由本人核准，就把受限制數據整表搬到公開 Worker。

### 6.2 報告契約

先確定目標交易日，再記錄每項資料的日期、時間、時區與來源；不同日不得合併成同一張「今日」表。報酬率等運算以已取得的數值確定性計算，LLM 負責敘述與來源連結，不憑空補價、漲跌、因果或機率。

報告分「已核對行情」「有來源的事件」「分析／假設」「資料缺口」。休市則回報休市，不沿用昨天價偽裝成今天；目標日行情未發布，給明確的資料未齊狀態與已取得部分，不宣稱完整收盤分析，也不為補齊自動買行情 API。

**重要限制：**在「17:00、免費、不造數據」三條件下，本研究不能保證每次美股三指數都齊全。資料缺口回報已獲同意；若以後要求固定時點完整行情，需另議來源或交付時間，不可悄悄變成隔日報告。

**驗收：**普通交易日、休市、提前收盤、美國 DST 前後、來源仍停在前一交易日各一例；結果要核對交易日期與缺欄處理，而不只是排程啟動成功。

## 7. 工作流 C：X／Threads 每日資訊取樣

**基準：**每天台北 09:00，前 24 小時；AI／軟體工程／開發工具，台灣與全球；X 與 Threads **各最多 5 則**，不是最低配額，也不是全平台排行榜。

### X 的路線

1. 既有 `grok-x-search` skill 呼叫 Grok Build，使用原 Grok 訂閱，不等於繼續使用 Grok Bot 平台，因此不違反本次替換邊界。
2. **但此路線不能列為已可用。**既有本機研究記錄：Grok Build 1.0.92 雖已登入，實測沒有成功 `x_search` 事件／可驗證原帖。安裝 skill、看到 executable 或 model metadata，都不等於搜尋成功。[本機失敗記錄](muse-grok-x-search-omp.md)
3. 因此原生 hosted X search 先列為待驗來源；另一個候選是透過 Orca 的專用 browser tab／公開搜尋取樣，逐則打開原帖核對。這條 browser 路線也尚未在新 Bot 實測，不能當成已修好 hosted search。
4. 如需登入／CAPTCHA，由本人處理；不繞過限制。兩路都拿不到足夠資料就少列或標缺，不靜默切到另行計費的 xAI Responses API。

### Threads 的路線

先研究能直接核對原帖的公開頁／browser 取樣。官方已有 [Keyword Search API][threads-search]，可用關鍵字與 `since/until`，但需要 token、`threads_basic`、`threads_keyword_search`；**未獲 keyword-search permission 核准時，只搜尋本人貼文**，不能假設建立 app 就能搜尋所有公開貼文。

若既有帳號已具核准能力可再評估 API，否則將申請／登入列成人工依賴；不把 Grok X Search 當作 Threads 工具，也不把原平台內建 social search 當作 Orca 自帶能力。

### 兩平台共用輸出規則

每則附原帖 URL、作者、發文時間、取得時間、簡短摘要與相關主題。轉載／引用不重複算新事件；貼文主張不直接當事實。互動數若拿得到，標註取樣時點且只在同平台、同次樣本內比較，不跨平台相除，也不冒充完整熱度排名。

**驗收：**一筆有效原帖、被刪／不可讀原帖、超出時窗、重複轉載、只搜到本人 Threads 貼文、登入過期，以及不足五則的情況。合格行為是少列／標缺，不是湊滿十則。

## 8. 工作流 D：HTML 製作與 Workers 發布

### 8.1 最小技術選擇

使用 **Workers Static Assets** 上傳 HTML／CSS／必要圖片；純說明文件不需 React、SSR、D1、R2 或 Workers AI。官方說明 static asset requests 免費且不限量、Assets 儲存不另收費；Worker script invocation 則另依 Workers 計費。因此首版不使用 `run_worker_first` 或動態 handler 去包靜態文件。[Static Assets][static-assets] · [費用][static-billing]

只把**確認可公開的成品資料夾**設為 `assets.directory`，不把整個 Bot workspace、raw evidence、memory、原始 skills、token、`.env` 或私有報告部署出去。本機預覽透過 Orca 手機的 browser／file 路徑驗證，不能將未驗證的 `workers.dev` URL 當作私人預覽。[Mobile][mobile]

### 8.2 Cloudflare 權限：用最新模型，不沿用舊假設

截至本次查閱，官方文件已支援為 **指定既有 Worker** 的 API token 設 `Editor`；可 deploy／更新 versions，但不能以此建立或刪除 Worker。建新 Worker 需 product-level Admin，宜由本人先建立專用目標。維持既有 route／domain 的後續發布可用較窄權限；改 Routes 另需 zone 權限，且文件仍列 Custom Domains 不支援 per-Worker roles。[Workers 權限][cf-permissions]

本方案不動既有服務／zone／domain，不給 account 全域部署權，不因缺權限就臨時升成 Admin。Token 的建立／存放與本人核對帳號、Worker 名稱是未來人工 provisioning，不在聊天貼 token，也不放入技能／報告。

### 8.3 發布流程

1. 讀指定 skill、整理本地 Markdown／HTML；引用、數字與可公開性先核對。
2. 開本機實際頁面，檢查手機寬度、表格、連結與引用；來源文字需轉義，不執行其附帶腳本或把 HTML 當 shell。
3. 清楚列出「Cloudflare 目標／公開 URL、要發布的內容版本、包含檔案」；以 agent 的實際工具核准請求，讓本人在手機決定。拒絕時不得部署；成品變更後再要求確認。
4. 在選定 Worker 專案使用 Wrangler deploy。發布成功後從**正式 URL**實讀標題／內容版本與資產，不只相信 CLI exit code，記錄 deployment／version ID。
5. 回報 URL、版本與驗證結果。結果不明則先查 deployments，不直接再 deploy；rollback 也是外部變更，先由本人核准。[部署指南][static-start] · [Rollback][rollback]

未來在確認專案與 Wrangler 後，使用的官方命令包括：

```sh
npx wrangler dev
npx wrangler deploy --dry-run
npx wrangler deploy
npx wrangler versions list
npx wrangler rollback
```

這些是**尚未執行的操作步驟**，需在指定 Worker 專案及正確登入／token 下執行；不應在目前 tmp 目錄直接貼上。`npx` 也可能下載套件，實作時需先確認並固定本地 devDependency 版本。

使用者已接受 agent approval 的剩餘風險：同一 OS 使用者下的 agent 可能取得其可讀憑證；Ask 模式不是每項工具都必問的保證。若實測正式部署根本未產生手機核准請求，這條流程就**不合格**，不能以「prompt 有說先問」算通過。全程不自動升為 Full access。[Security][security]

## 9. 原生 Bot／排程的設定路徑

以下是未來實作順序，本次全部未執行。

### 9.1 建立專用 Bot

1. Orca sidebar **Bots → + → New bot → Start from scratch**；建議名稱 `desk-assistant`，是擬定名稱，不是已存在的 Bot。
2. 確認電腦為本機，先以 Codex 作候選；在 Bot 層級明確設 Ask，Who can ask 保留本人。
3. 先驗 skill／來源／本地歸檔與手機回報，正式部署能力最後才接。
4. 為避免額外消耗既有額度，建議首輪關閉該 Bot 的 **Look around／Memory upkeep**，需要時再決定開啟；這些預設工作也消耗 agent plan，不能漏算。[Bots][bots]
5. 手機與桌機版本須相容，由本人完成 pairing／OS 通知授權；Relay 需 Orca 登入。手機是控制端，不替 Mac 執行。[Mobile][mobile]

### 9.2 建立 paused automations

本機 CLI help 已確認下列 flags；以下仍為**擬定 Bot 建好、skills 驗完後才可執行的示範**，不代表現有腳本／Bot 已存在。

```sh
orca automations create \
  --name tw-close --bot desk-assistant \
  --trigger weekdays --time 17:00 --timezone Asia/Taipei \
  --runs-in new --results-to chat \
  --missed-run-grace-minutes 30 --disabled \
  --prompt '執行已驗證的台股收盤日報 skill；先核對交易日與當日資料，休市或資料不足如實回報；保留來源和本地報告，不公開發布。'

orca automations create \
  --name us-close --bot desk-assistant \
  --trigger weekdays --time 17:00 --timezone America/New_York \
  --runs-in new --results-to chat \
  --missed-run-grace-minutes 30 --disabled \
  --prompt '執行已驗證的美股收盤日報 skill；核對美國交易日、提前收盤及每項觀測日期，17點資料未齊不得冒充完整日報；歸檔並回報缺口，不公開發布。'

orca automations create \
  --name social-digest --bot desk-assistant \
  --trigger daily --time 09:00 --timezone Asia/Taipei \
  --runs-in new --results-to chat \
  --missed-run-grace-minutes 30 --disabled \
  --prompt '執行已驗證的X/Threads取樣skill；回溯24小時，AI、軟體工程及開發工具，台灣與全球，各最多5則；逐則核對原帖、作者與時間，缺資料就標缺；不發文、不按讚、不轉貼、不自動改用付費API。'
```

`weekdays` 只是週一至週五，不等於交易日。真正的行情判定在 skill／資料層做；不能只把日曆 precheck 當唯一保護，因為手動 Run 會略過 precheck。結果回到 `chat` 的實際位置／手機呈現，需在真機驗收時核對。[Automations][automations]

啟用前先從 UI／CLI inspect 定義與時區；單次手動驗證，再由本人明確同意啟用。未來不得只說「設定完成」，要分清已建立、paused、已手動執行、已按時間自動執行四種狀態。

## 10. 常駐、容量與故障規則

### 常駐條件

目前插電 `sleep 0` 有利常駐，但不處理闔蓋、系統重啟、登出、網路中斷或 token 過期。正式啟用前應由本人選定固定插電／開蓋或受支援的 clamshell 方式，再測鎖定畫面及離開家網路的手機；不能停用系統安全／解鎖密碼來換方便。

Orca 需要 runtime 可達才能接任務。手機離線／主機不可達時有排隊，不代表雲端在替主機跑；恢復後仍按 grace／資料時效判斷，不補做所有過期內容。[Mobile][mobile] · [Security][security]

### 容量目標，而非硬上限

排程時間已大致錯開；日常不主動平行啟動多個背景工作，手機交辦優先，背景超過約 30 分鐘由本人查看／停止。這是已同意的操作規則，沒有程序 watchdog 保證；既有其他聊天、worker 和手動 Run 都可能增加總併發。

不啟用「自動改付費 API」、不透過新訂閱補額度。若 Codex／其他 provider 額度耗盡，保留工作與缺口，等本人決定。Orca 的部分 structured chat 有額度 reset 後自動繼續功能；要對這個 Bot／chat 核對並取消不適合的自動續跑，否則過期市場報告可能隔很久又繼續。[Native chat][native-chat]

### 狀態與通知

- 成功：來源與成品存在，手機能讀到；HTML 發布另需正式 URL 核對。
- 等待本人：登入、工具核准或資料使用權問題，不自行繞過。
- 缺資料／失敗：保留已取得部分，明列原因與是否可人工重做。
- 跳過：休市／原生 grace 判定過期，保存排程原時刻與 skip 原因。
- 外部結果不明：先查真實部署／操作狀態，不用重送當 retry。

**Unread 不等於 push。** 官方通知文件說 successful structured-chat turn 可只標 unread，不能保證每一件完成／失敗／skip 都推播手機。手機回報內容、背景 push、Needs you 審批、漏跑恢復通知都必須分別驗；如果未通知，這是待修復的交付缺口，不是「去翻 history 就算通知」。[Notifications][notifications]

## 11. 端到端驗收與切換條件

以下全部尚未執行；不是測試通過清單。

| 驗收面 | 必須觀察到的行為 | 不合格／停在哪裡 |
|---|---|---|
| Skill 行為等價 | 原定義可追溯；同一真實輸入得到符合來源／輸出規則的交付物 | 只載入 SKILL.md、只輸出同名報告，不算完成 |
| 手機閉環 | 家中及外網能交辦、讀成品、回覆問題 | 只驗桌機 CLI，不能宣稱手機可用 |
| 事實查核 | 支持／反證／證據不足三種情況都正確處理 | 來源不支持結論、捏造引用即不合格 |
| 台美股 | 交易日與行情日期正確；休市／延遲／DST 正確標示 | 昨日價格填今日、新聞摘要冒充行情即不合格 |
| X／Threads | 可核對原帖與24h時窗；不足少列；不做寫入 | 只有搜尋標題、以本人貼文冒充公開搜尋、宣稱全平台榜單即不合格 |
| HTML 本機 | 真正開頁，手機寬度、引用、連結與敏感資料檢查通過 | 只看 HTML source 不算視覺驗證 |
| 正式發布 | 手機實際出現工具核准；拒絕不發布；允許後正式 URL 為核准版本 | 未產生核准、用 prompt 自述核准或 CLI success 代替頁面證據即不合格 |
| 故障與恢復 | 斷線／重啟／登入過期／額度耗盡後狀態清楚，不重複外部副作用 | 靜默丟失、過期報告自動續跑、未知部署直接重送即不合格 |
| 通知 | 成功、失敗、等待本人、過期 skip 的手機路徑各自看得到 | Unread／history 有資料不等於背景 push 成功 |

切換建議：四條流程各完成真實正向及負向驗收，另外觀察至少三個交易日的日報與三次社群排程。驗收期間原 Grok Bot 保留；避免兩邊同時發布或寫同一外部目標。原排程是否停用、何時啟用新排程和是否取消訂閱，都需本人明確決定，不在本次研究內執行。

不把 Grok Bot 的雲端持續工作、即時語音、其他未要求功能列為本方案已等價替代；本次只針對上述四條真實工作流。[Grok Bot baseline][grok-bot]

## 12. 本次實際檢查與未驗證事項

已做：

- `sysctl`、`df`、`command -v`、`pmset` 唯讀盤點。
- `orca --version`、`orca status --json`、`orca agent installed --json`、`orca skills installed --json`。
- `orca bot --help`、`orca automations create/show/edit --help`；僅讀 help，沒有建立或改任何 automation。
- `omp --version`、`codex --version`、`codex login status`、`codex exec --help`；沒有跑新 agent 或模型請求。
- 讀既有 X 搜尋失敗記錄，沒有重跑該失敗以求確認。
- 核對 Orca v1.4.282 原始碼、官方文件，以及市場、Threads、Cloudflare 一手文件。

未做：手機配對／登入、skill 匯出與轉換、任何原文市場數值解析器、登入社群或實際取樣、新 Bot／排程、電源／全域設定修改、套件安裝、Wrangler 認證、網站／Worker 建立與部署、runtime 任務、測試或負載量測。未讀取／輸出 token、密碼或 auth.json。

因此交付的是**有本機與原始碼證據支持的原生實作路線、明確缺口與驗收方案**；不是「已可以關掉 Grok Bot」的操作結論。

## 13. 實作步驟與階段計畫

以下為擬定執行順序；每階段的 entry condition 與 exit condition 均依目前證據推導，尚未執行。

### 13.1 階段 0：取得原 skill 契約

1. 優先嘗試 Orca 的 Import from another app → Another app…；失敗則由本人提供原 skill 原文、腳本與範本。
2. 逐項列出平台專屬依賴：Grok hosted search、`x_search`、原平台 social search、browser、MCP、發布命令；一項一項配對替代品。
3. 建立統一交付契約欄位清單。

### 13.2 階段 1：建立本機專用 Bot

1. 由本人選定固定電源與開蓋方式；不停用系統安全／解鎖密碼設定。
2. Orca sidebar → Bots → New bot → Start from scratch；擬定名稱 `desk-assistant`。
3. Bot 層級 agent 設定：第一候選 Codex；明確設 **Ask for approval**；Who can ask 保留本人；不改全域 Antigravity default。
4. 關閉 Look around／Memory upkeep；手機 pairing 與 OS 通知授權由本人完成。

順序依賴：Bot 可先於 skill 完成建立；驗收必須等 skill 行為等效後才進行。

### 13.3 階段 2：Skill 行為等效遷移

1. 以階段 0 的原契約重寫／移植 skill；保留來源規則、輸出與禁止事項；允許替換平台專屬工具。
2. 每個執行結果填寫交付契約欄位。
3. Orca discovery 與實際任務各驗一次。

### 13.4 階段 3：相容性驗收（單主力 Bot）

依第 11 節驗收表逐項執行；四條工作流各需正向與負向案例。

### 13.5 階段 4：建立 paused automations

1. 用 `orca automations create … --disabled` 建立三個 paused automation；`weekdays` 只代表週一至五，交易日判定在 skill。
2. 建立後 inspect 定義與時區；單次手動驗證；由本人明確同意啟用。

### 13.6 階段 5：Workers Static Assets 發布

1. 只部署已確認可公開的成品資料夾；`assets.directory` 指向該資料夾。
2. Cloudflare token：既有 Worker 設 Editor；建新 Worker 需 product-level Admin。
3. Wrangler：固定本地 devDependency 版本；在指定 Worker 專案下執行 deploy。

### 13.7 階段 6：切換與清理

1. 四條流程完成真實正向及負向驗收；觀察至少 3 個交易日日報與 3 次社群排程。
2. 驗收期間原 Grok Bot 保留；不雙邊同時發布／寫同一外部目標。
3. 原排程停用、訂閱取消由本人明確決定。

### 13.8 建議立即執行的下一步

1. 嘗試 Orca Import from another app → Another app…（唯讀）。
2. 失敗則向本人提供原 skill 定義。
3. 建立 `desk-assistant` Bot（Codex 候選，Bot 層級 Ask）。
4. 載入已核對的 skill，做單次手動驗收。

依賴關係：階段 0 → 階段 2 → 階段 1／3 → 階段 4 → 階段 5 → 階段 6。

[orca-source]: https://github.com/stablyai/orca/tree/9cc3ce4f5b974578bc39a907e20bb0e3631e7b3a
[bots]: https://orca.dev/docs/bots
[mobile]: https://orca.dev/docs/mobile
[security]: https://orca.dev/docs/bots/security
[skills]: https://orca.dev/docs/cli/skills
[import]: https://orca.dev/docs/bots/import
[native-chat]: https://orca.dev/docs/agents/native-chat
[notifications]: https://orca.dev/docs/notifications
[automations]: https://orca.dev/docs/cli/automations
[permission-source]: https://github.com/stablyai/orca/blob/9cc3ce4f5b974578bc39a907e20bb0e3631e7b3a/src/shared/agent-launch/permissions/agent-chat-permission-support.ts
[automation-service]: https://github.com/stablyai/orca/blob/9cc3ce4f5b974578bc39a907e20bb0e3631e7b3a/src/main/automations/automation-service.ts
[automation-schema]: https://github.com/stablyai/orca/blob/9cc3ce4f5b974578bc39a907e20bb0e3631e7b3a/src/shared/automations/automation-definition.ts
[dispatch-refusal]: https://github.com/stablyai/orca/blob/9cc3ce4f5b974578bc39a907e20bb0e3631e7b3a/src/main/automations/dispatch/dispatch-refusal.ts
[launch-runner]: https://github.com/stablyai/orca/blob/9cc3ce4f5b974578bc39a907e20bb0e3631e7b3a/src/main/automations/dispatch/automation-launch-runner.ts
[twse-close]: https://www.twse.com.tw/zh/trading/historical/mi-index.html
[tpex-close]: https://www.tpex.org.tw/zh-tw/mainboard/trading/info/daily-indices.html
[twse-calendar]: https://www.twse.com.tw/zh/trading/holiday.html
[tpex-calendar]: https://www.tpex.org.tw/zh-tw/announce/market/holiday.html
[nyse-calendar]: https://www.nyse.com/trade/hours-calendars
[nasdaq-calendar]: https://www.nasdaq.com/market-activity/stock-market-holiday-schedule
[sp500]: https://fred.stlouisfed.org/series/SP500
[djia]: https://fred.stlouisfed.org/series/DJIA
[nasdaqcom]: https://fred.stlouisfed.org/series/NASDAQCOM
[threads-search]: https://developers.facebook.com/documentation/threads/keyword-search
[static-assets]: https://developers.cloudflare.com/workers/static-assets/
[static-start]: https://developers.cloudflare.com/workers/static-assets/get-started/
[static-billing]: https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/
[cf-permissions]: https://developers.cloudflare.com/workers/authorization/workers/
[rollback]: https://developers.cloudflare.com/workers/versions-and-deployments/rollbacks/
[grok-bot]: https://docs.grok.com/grok-bot/overview
