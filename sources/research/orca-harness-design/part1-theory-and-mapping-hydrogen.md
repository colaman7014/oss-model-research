# 理論拆解與 Orca Bots 架構對應分析

> 本文件依據 `@irongiantXBT` 的《Your Grok Bot Is Burning Money - Harness Fixes It》與 Orca Bots 官方資料（官網頁面與 Quickstart 文件）整理而成，旨在為後續實作「基於 Orca Bots 的 Harness 工程化架構」提供理論依據、能力盤點、對應矩陣與設計原則。

---

## 1. 核心理論拆解（@irongiantXBT Harness 架構）

### 1.1 問題本質：為何「單一 Bot 包辦一切」會失控？

多數人部署 AI Bot 的做法，是讓**同一個高價模型**在**同一個不斷膨脹的對話上下文（Context）**中包辦所有事：寫作、路由、評斷、審批、甚至自己檢查自己的作業。這會導致三個結構性痛點：

1. **成本浪費嚴重**：Agent 迴圈中多數回合（turns）其實不是在「產出內容」，而是在做「決策」（該開哪個檔、用哪個模型、指令安不安全、是否已完成、上下文該留或該丟）。每次決策都呼叫高價生成模型並以散文回覆，再由程式解析，造成 token 與費用暴增。
2. **上下文污染與交接失真**：任務與結論都留在聊天串裡，換個對話或交給另一個 Bot 時上下文就斷裂，或是帶著大量無關歷史訊息導致判斷漂移（「凌晨 3 點開始行為怪異」）。
3. **缺乏邊界與驗證迴圈**：沒有明確的禁止事項（`FORBIDDEN`）、來源白名單與外部動作審批機制，Bot 容易在未經驗證的情況下幻想事實、覆寫檔案或直接對外發送訊息。

文章給出的核心公式為：

> **`agent = model + harness`**
> 模型決定上限，Harness（迴圈控制、可用工具、記憶存放位置、不可逾越的邊界、成果驗證方式）決定穩定度。文章引用 Cursor 的實證：將 835 頁 SQLite 手冊交給 Agent Swarm 實作 Rust 版 SQLite，**同一套模型**僅更換 Harness，合併衝突（merge conflicts）便從 **70,000+ 次降至 1,000 次以下**。

---

### 1.2 四層分工架構（4-Layer Stack）

| 層級 | 職責定位 | 文章參考實作 | 成本與效能特性 | 核心價值 |
| :--- | :--- | :--- | :--- | :--- |
| **1. `grok writes`**（生成層） | 負責寫程式、草擬文件、拆解規劃等高創造力工作 | `grok 4.7` | $2 in / $6 out per 1M tokens | 讓昂貴模型專注於真正需要語言與推理能力的「寫作／生成」 |
| **2. `jev decides`**（決策層） | 負責路由、評分、風險與完成度的是非判斷（無散文，直接輸出型別與機率） | TypeSafe AI `jev-1.13.0`（System One 模型） | $0.042 in per 1M tokens，**output 免費**，延遲 70–500 ms | 單次決策約 $0.000084（對比 Grok $0.0049，**便宜約 58 倍**；日均 10,000 次決策約 $0.84 vs $49） |
| **3. `the harness enforces`**（約束層） | 規範契約、資料夾匯流排、三道閘門、交接檔與稽核日誌 | `/workspace` + Skills + 規則閾值 | 一次性設計與設定時間 | 把「策略與安全邊界」留在程式碼／規則中，而非寄望模型自律 |
| **4. `the swarm scales`**（擴展層） | 依瓶頸平行擴展專職 Bot、隔離執行環境與中立合併 | Grok Bot + 隔離 VM（Cursor Cloud Agents）+ Merge Agent | Bot 越多 token 越多，須克制擴編 | 透過隔離與標準化交接，讓多工並行不會演變成混亂衝突 |

---

### 1.3 六大部分深度拆解（Part 1 ~ Part 6）

#### Part 1：The Harness（六大核心組件）
所有 Bot 共用同一個持久化作業環境與 `/workspace`，Harness 規範它們如何使用這個空間：
1. **只路由、不執行的 Chief（幕僚長）**（Prompt 1）：負責拆解請求、指派專職 Bot、將任務寫入 `/workspace/tasks/[date]-[slug].md`（含目標、輸入、驗收標準、期限）、追蹤 `HANDOFF.md`、向人類彙報 3 行摘要，且**僅在涉及金錢、對外發布、刪除、簽署或外部可見動作時升級給人類**。若 Chief 發現自己在查資料、寫稿或算數字，必須立刻停下並委派。
2. **五欄位 Bot 契約（Contract）**（Prompt 2）：每個 Bot 建立時必須具備並複述五項定義：
   - `JOB`（擁有的結果）
   - `SOURCES`（可信任的 URL、資料夾、App）
   - `JUDGMENT`（如何判定好／壞／完成）
   - `OUTPUT`（寫入的檔案與路徑）
   - `FORBIDDEN`（絕對不能碰的範圍——「填不出 FORBIDDEN，代表你還沒搞懂這個角色」）
3. **`/workspace` 檔案匯流排**：以檔案系統取代聊天室傳話，確保上下文能跨任務與跨 Bot 存活。
4. **三道閘門（Source / Evidence / Action）**：任何接觸外部世界的例行流程都必須通過三道檢查。
5. **`HANDOFF.md`**：每個任務結束時必須寫出的結構化交接檔。
6. **`ACTION_LOG.md`**：由人類（或中立 Merge 流程）掌握的不可變動紀錄。

#### Part 2：Jev — System One 決策層
將所有「選哪個、打幾分、是不是」的決策抽離主模型，改以低於 2,000 tokens 的精簡事實（`state`）搭配三種型別化問題送交決策層（Prompt 3：`decision-first` skill）：
- **`Choice`（單選）**：路由去向、團隊歸屬、模型分級（如 `cheap` / `mid` / `frontier` / `ask`）。
- **`Score`（量表評分）**：品質（1–5）、風險、緊急度、搜尋結果相關性排序。
- **`Noul`（機率型是非題，回傳 0~1）**：是否刪除或覆寫資料、是否連網／改寫 git 歷史、是否需要人類先看過、測試是否真的通過。

**硬性閾值策略（Policy in Code）**：
- 任何風險類 `noul > 0.5` → 暫停並等待人類審批（`park_for_approval`）。
- 選項 `choice == "ask"` 或信心度 `confidence < 0.75` → 上報給 Chief。
- 引用決策數字時必須原樣引用，不得由模型改寫（paraphrase）。
- **優先移轉的五大決策**：① 選哪幾個檔案（對搜尋結果評分取前 3）、② 用哪個模型、③ 指令是否安全可跑、④ 任務是否完成（對照最新測試輸出判定，不採信 Bot 自我總結）、⑤ 上下文壓縮時保留或丟棄哪些工具輸出。

#### Part 3：The Swarm（群集拓撲與協作規範）
架構拓撲極簡：**1 個 Chief + 數個 Specialist Teams + 1 個 Shared Bus（`/workspace`）**（單帳號上限合計 50 個 bots 與群組聊天，實務上遠不需要用到一半）。五條運作鐵律：
1. **依瓶頸聘用，不依 App 聘用**：不要做「Gmail Bot」或「Chrome Bot」，應依任務瓶頸分工（如收件分流、研究、撰稿、程式修正）。
2. **從「Chief + 1 個 Specialist」起步**：只有當工作出現排隊等待時，才新增下一個專職 Bot。
3. **透過 `/workspace` 與單一 Thread 溝通**：禁止在多個長聊天串中來回傳話。
4. **程式交給隔離環境，Bot 擁有結果**：程式碼實作派發給獨立隔離的工作區（如 Cloud Agents / 獨立 VM），主 Bot 負責驗收結果。
5. **單一中立 Merge Agent 落地**（Prompt 6）：專門監看 `/workspace/approved`，不寫功能程式，只負責確認測試通過與 Evidence Gate 為綠燈、中立解決衝突、對覆寫資料／改寫歷史做風險檢查（`noul > 0.3` 送人類審批），並將每次合併寫入 `/workspace/ACTION_LOG.md`。

**標準化交接與三閘門規範**：
- **`HANDOFF.md` 八大欄位**（Prompt 4）：`TASK`、`STATUS (complete/partial/blocked)`、`OUTPUT`、`SOURCES`、`NEXT OWNER`、`DECISIONS`、`UNCERTAINTIES`、`DO-NOT-ASSUME`（強制下一個 Bot 必須重新驗證的假設）。**沒有 `HANDOFF.md` 就視同任務未完成。**
- **三道閘門執行規格**（Prompt 5）：
  - `SOURCE GATE`：輸入只能來自核准清單；否則立刻 `STOP` 並通報 Chief。
  - `EVIDENCE GATE`：每項主張必須標記 `VERIFIED` / `INFERRED` / `UNKNOWN`，並驗證是否獲得附件來源支持（低於 0.7 則捨棄）。
  - `ACTION GATE`：所有發信、發布、付款、刪除或簽署動作，一律先產出草稿至 `/workspace/approvals` 等待人類核准。

#### Part 4 & Part 5：三大實戰驗證迴圈（Worked Examples）
1. **收件匣分流（Inbox Triage，Prompt 7）**：每小時讀取未讀信件，取寄件者、主旨、前 800 字與過往往來次數送交決策層判斷 `team`、`urgency (1-5)` 與 `human_first (noul)`。垃圾信直接歸檔；`human_first > 0.3` 或 `urgency >= 4` 產出草稿進 `/workspace/approvals`；其餘交給 Support Bot 草擬。**預設保持靜默（Silent by default）**，僅在 9:00 與 17:00 由 Chief 彙報或有件進入審批區時通知。
2. **內容引擎（Content Engine，Prompt 8）**：Research Bot 僅將來源存入 `/workspace/research`；Writer Bot 僅能依據該資料夾撰稿至 `/workspace/drafts`；出稿前針對 `clarity`、`evidence`、`hook` 三項評分（1–5）。任一項低於 4 分便點名最弱句子退回修改一次；**連敗兩次則交由人類介入**，且永不自動發布。
3. **程式開發群集（Code Swarm，Prompt 9）**：Tech Lead Bot 將工單拆成「可獨立測試的最小單元」，每個單元派發一個隔離 Agent（精確定義 scope、驗收標準、non-goals 與可觸碰檔案，**Agent 數絕不超過單元數**）。任何 shell 指令執行前先做風險檢查（刪除檔案／連網／改寫 git 歷史，`noul > 0.2` 須人類核准）。全部綠燈後以一份 `HANDOFF.md` 交由 Merge Bot 落地。

#### Part 6：上線檢查清單與每週驗證迴圈（Weekly Audit）
在新增第二個 Bot 前必須確認：**Chief 先於 Specialist 存在**、每個 Bot 都有 5 欄位契約、`/workspace` 具備 `research / drafts / evidence / approvals / handoffs` 子目錄、決策與寫作分離、所有外部動作皆過三閘門、具備單一 Merge Agent 與 `ACTION_LOG.md`、預設靜默僅於例外通知。
- **建置順序**：`chief → contracts → /workspace → gates → jev → second bot`
- **每週稽核迴圈**（Prompt 10，每週五 16:00）：讀取當週 `ACTION_LOG.md` 與 `decisions`，統計「交由決策層 vs 散文自行決定」比例、平均信心度、空轉無產出的 routine、滯留超過 4 小時的待審批項目、以及**越界寫入非屬自身資料夾的 Bot**，並提出「收緊一條規則」與「退休一個 Bot」的建議（未經人類同意不修改任何設定）。

---

## 2. Orca Bots 原生能力盤點

依據 `orca-bots-page.txt` 與 `orca-docs-bots.txt` 整理，Orca 是一個 MIT 開源的 Agent 開發環境（支援 macOS、Windows、Linux 桌面端，並提供 iOS / Android Mobile Companion），將 Bot 直接整合進 IDE 工作流中：

1. **Bot 本地目錄與純文字記憶（`SOUL.md` / `MEMORY.md` / 本機設定）**
   - 每個 Bot 在使用者指定的單一電腦上擁有獨立資料夾，核心定位與記憶以純 Markdown 檔案儲存（官網明確指出：「*Soul and memory are plain Markdown files you can read and edit. Bring yours over from OpenClaw or Hermes.*」）。
   - 建立 Bot 時可定義名稱、圖示、`Purpose`（一句話職責，或在首次對話中確立）、所屬電腦與使用的 Agent；Bot 會將學到的經驗寫入記憶，後續開新對話不需重複說明。
   - 支援從 OpenClaw、Hermes 等外部系統匯入（匯入時會自動跳過金鑰與登入檔，需在 Orca 中重新連線各服務）。
   - *註：在本次盤點的兩份本地 Orca 官方文件快照中，並未列出內部設定檔（如 `bot.json`）的具體欄位 schema；僅可確認每個 Bot 的名稱、Purpose、Agent、所屬電腦、排程與 Connectors 皆受 Orca 管理並持久化於該 Bot 的本機狀態中。*

2. **BYO Agent 與現有訂閱額度（No New Model Bill）**
   - 每個 Bot 可各自指定使用本機已安裝並登入的 **Claude Code、Codex、Cursor CLI** 或其他支援的 Agent。
   - **直接消耗使用者既有的訂閱額度**，沒有額外模型帳單或加價（markup）。

3. **Git Worktree 隔離與本地／遠端執行環境**
   - 牽涉程式碼修改時，Bot 不會直接改動主工作區，而是啟動 **Worker**（Claude Code 或 Codex session），每個 Worker 各自在**獨立的 Git Worktree** 中運作，結束後將 PR 回報給 Bot，並在側邊欄顯示於該 Bot 下方。
   - 可執行於本機電腦、透過 SSH 連線的機器，或配對的遠端 Orca Server。搭配 Orca Cloud 轉發 Slack/GitHub/Linear 事件，**不需在防火牆開埠**。
   - IDE 整合：可隨時將任一 Bot 執行緒在分頁中打開，直接接手 **Editor、Terminal、Per-worktree Browser、Computer use 與 PR review**。
   - **線上依賴限制**：Bot 運作依賴所在電腦開機且連網（支援防閒置休眠設定，但 Mac 闔蓋仍會休眠；離線期間來自 Slack/GitHub/Linear 的請求最多保留 1 天）。常駐型 Bot 建議部署於配對的遠端伺服器。

4. **Automations（排程與事件自動觸發）**
   - 支援自然語言設定排程（hourly、daily、weekdays、weekly、cron、RRULE）與事件驅動觸發（如新 PR 開啟、CI 失敗、Linear 新建或標記 Issue、新 Gmail 郵件、Google Calendar 會議開始前、Webhook 請求）。
   - 範本內建的排程預設為關閉，待首次對話選定 Repo 或 Channel 後才啟用；面板上可隨時暫停或恢復。

5. **Connectors / Channels（入口與外部工具鏈）**
   - **工作入口（Hand it work）**：Slack（每個 Bot 擁有獨立 Slack App，支援頻道 `@bot` 或 DM）、Linear（`@Orca <name>` 或 `bot:<name>` 標籤）、GitHub（Issue/PR mention、CI 失敗、Review 請求）、Gmail（登入憑證留在本機）、Google Calendar、Webhooks。
   - **執行能力（Let it act）**：本機直連 Google Drive / Docs / Sheets；可掛載自訂 MCP servers、Skills，以及透過自備金鑰串接 Composio 生態系（Notion、Sentry、Vercel、Datadog、PostHog、Supabase、Stripe、Atlassian、HubSpot 等）。

6. **Needs-you 審批與權限安全邊界**
   - **跨端審批清單（`Needs you`）**：當 Bot 需要人類做決策、登入或批准時，任務會暫停並進入 `Needs you` 佇列，使用者可在桌面 IDE 或 iOS/Android 手機 App 上**一鍵回覆或批准**，Bot 隨即接續執行。
   - **存取控制（`Who can ask`）**：預設只有擁有者本人可以呼叫 Bot。若開放給團隊成員（Slack/Linear/GitHub），對方的請求會**使用擁有者的本機權限與電腦資源執行**；未授權者呼叫時，Orca 會拒答並提示向擁有者申請。
   - **審批模式**：支援切換至 `Ask for approval` 模式（視底層 Agent 支援度而定），且官方範本（如 Bug investigation、PR review）預設採取「先調查回報，經同意才修改或對外留言」的保守流程。

---

## 3. 理論 × Orca Bots 對應矩陣（Mapping Matrix）

| 理論層級 / Harness 機制 | 理論核心要求 | Orca Bots 原生對應機制 | 支援度 | 實作落地方式 |
| :--- | :--- | :--- | :--- | :--- |
| **生成層 (`writes`)** | 高能力模型負責寫程式、草擬內容與規劃 | 指定 Claude Code / Codex / Cursor CLI 執行（使用既有訂閱） | **原生支援** | 依 Bot 角色挑選最適合的本機 Agent（如寫碼用 Claude Code/Codex） |
| **決策層 (`jev decides`)** | 獨立、超低成本、無散文、輸出 `Choice/Score/Noul` 機率與固定閾值控制 | 無內建獨立 System One 決策模型；預設由主 Agent 以自然語言思考 | **需外掛補強** | 透過自訂 `decision-first` Skill + 本地輕量決策腳本/CLI（固定 JSON schema 輸出機率與選項）實現 |
| **Chief Bot（只路由不執行）** | 單一幕僚長接單、派工、寫任務檔、彙整摘要、僅關鍵例外上報 | 可建立專用 Bot，並透過 `@bot` 提及功能或共用目錄協調其他 Bot | **部分支援** | 以 `SOUL.md` 強制設定 Chief 契約與 `FORBIDDEN`（禁止親自寫碼/查資料），結合排程彙報 |
| **五欄位契約 (`Contract`)** | `JOB / SOURCES / JUDGMENT / OUTPUT / FORBIDDEN` | `Purpose` 欄位 + Bot 專屬 `SOUL.md` / `MEMORY.md` | **原生支援（需規範格式）** | 將五欄位契約模板寫入每個 Bot 的 `SOUL.md`，並要求首次對話複述確認 |
| **`/workspace` 檔案匯流排** | 以共享資料夾（`tasks / research / drafts / evidence / approvals / handoffs`）取代聊天傳話 | 每個 Bot 預設有各自獨立資料夾，跨 Bot 共享目錄需自行約定 | **需協議補強** | 在專案或本機建立統一的 `/workspace` 標準目錄結構，並在各 Bot 契約限制僅能讀寫指定子目錄 |
| **三道閘門 (`Source / Evidence / Action`)** | 來源白名單、主張標記與佐證度檢查、外部動作進 `approvals` 等核准 | `Ask for approval`、`Needs you` 佇列、各服務獨立授權連線 | **部分支援** | Action Gate 可對接 `Needs you`；Source Gate 與 Evidence Gate 須透過 Skill 與檢查腳本強制執行 |
| **`HANDOFF.md` 交接協議** | 任務結束必寫 8 欄交接檔（含 `UNCERTAINTIES` 與 `DO-NOT-ASSUME`） | Worker 完成後會回報結果與 PR 給主 Bot，但無強制 8 欄 Markdown 格式 | **需協議補強** | 建立標準交接模板與 Skill，規定未產出 `HANDOFF.md` 不得標記任務完成 |
| **`ACTION_LOG.md` 稽核日誌** | 人類／中立者掌握的不可變動操作紀錄 | 介面有任務狀態與 Session History，但無跨 Bot 統一的 Markdown 稽核檔 | **需協議補強** | 由 Merge Bot 或特定 Hook 在每次落地／核准動作後追加寫入 `/workspace/ACTION_LOG.md` |
| **Swarm 平行擴展與隔離** | 1 單元 = 1 隔離環境，不污染主線與彼此 | Bot 自動派發 Worker，**每個 Worker 各自擁有獨立 Git Worktree** | **原生支援** | 程式碼類任務直接善用 Orca Worker Worktree 機制；非程式類任務透過目錄權限隔離 |
| **中立 Merge Agent** | 專職檢查測試與 Evidence Gate、中立解衝突、風險操作送審、寫 Log | 無內建中立 Merge Bot，由各 Worker 各自開 PR 或回報主 Bot | **需角色設計補強** | 新增專職 Merge Bot（`FORBIDDEN` 寫功能碼），搭配排程或 PR 觸發進行統一驗收與合併 |
| **事件驅動與靜默預設** | 定時／事件觸發、沒事靜默、有例外才通知人類 | **Automations**（Cron / RRULE / Webhook / Slack / Linear / GitHub / Gmail）+ `Needs you` | **原生支援** | 善用 Orca Automations 觸發巡檢，在指示中規範「無異常不發訊息」，僅例外推入 `Needs you` 或指定頻道 |
| **週期性自我稽核 (`Weekly Audit`)** | 每週統計決策比、信心度、空轉率、逾期審批、越界寫檔 | 無內建跨 Bot Harness 稽核報表 | **需工作流補強** | 設定週五 16:00 的 Automation 任務讀取 `ACTION_LOG.md` 與決策紀錄產出週報 |

---

## 4. 落差分析（Gap Analysis）與實作設計原則

### 4.1 落差分析總結

#### A. Orca Bots 原生已具備的優勢（可直接複用）
1. **執行與隔離基礎極強**：原生支援多 Worker 搭配 **Git Worktree 隔離**，完美契合文章「程式交給隔離環境，Bot 擁有結果」的要求，且無需自建雲端 VM 編排。
2. **零額外模型帳單**：BYO Claude Code / Codex 訂閱制讓多 Bot 運作不產生額外 API 抽成，降低了多 Agent 架構的啟動門檻。
3. **人類在環（Human-in-the-loop）體驗完整**：`Needs you` 清單結合 iOS / Android App 與 IDE 分頁接手（Editor / Terminal / Browser / PR review），天然解決了 Action Gate 的最後一哩路體驗。
4. **豐富的觸發與連接器**：Slack、Linear、GitHub、Gmail、Calendar、Webhooks 與 MCP/Composio 皆已就緒，不需從零開發整合層。

#### B. 需要透過「檔案協議 / 工作流 / 權限邊界」補強的五大落差
1. **決策與生成混用（缺乏 Jev 層）**：Orca Bot 預設用同一個高價/高延遲的 Coding Agent 思考所有瑣事，容易消耗訂閱額度（Rate Limit）並拉長回應時間。
   - *補強方向*：外掛輕量決策 CLI/腳本（接收 `< 2,000 tokens` 狀態 JSON，回傳 `choice / score / noul` 結構化結果），並將閾值判斷寫死在腳本或工作流中。
2. **缺乏跨 Bot 共享的 `/workspace` 檔案協議**：Orca 預設每個 Bot 各自管理記憶與對話，若直接用 `@bot` 在聊天室交接，會重蹈「上下文在對話中流失」的覆轍。
   - *補強方向*：建立統一的共享 `/workspace` 根目錄協議，強制所有任務派發、研究來源、草稿、待審批與交接都落地為特定子目錄下的檔案。
3. **缺乏強制的 `HANDOFF.md` 與 `ACTION_LOG.md`**：Orca 雖有 Session 紀錄，但缺乏跨 Bot 可讀的標準交接契約與全域稽核日誌。
   - *補強方向*：將 8 欄 `HANDOFF.md` 與 `ACTION_LOG.md` 寫入共用 Skill 規範，並作為任務完成與 Merge 驗收的硬性前置條件。
4. **Source Gate 與 Evidence Gate 缺乏自動化卡控**：Orca 的 `Ask for approval` 主要卡控「工具/外部動作」，但不會自動檢查「輸入來源是否在白名單」或「輸出主張是否有來源佐證」。
   - *補強方向*：在資料讀取與稿件輸出之間加入閘門檢查步驟（標記 `VERIFIED / INFERRED / UNKNOWN` 並驗證來源路徑），未通過直接阻斷。
5. **常駐穩定度與多人權限風險**：本機筆電休眠會中斷自動化；`Who can ask` 開放給團隊成員時，對方可直接觸發本機權限。
   - *補強方向*：常駐排程與對外服務型 Bot 應部署於遠端伺服器（Remote Orca Server）；嚴格管控 `Who can ask` 名單並開啟 `Ask for approval`。

---

### 4.2 給實作層的設計原則（Design Principles）

1. **契約先行、漸進擴編（Contract Before Scale）**
   嚴格遵守 `Chief → Contracts → /workspace → Gates → 決策層 → 第二個 Bot` 的建置順序。每個 Bot 的 `SOUL.md` 必須完整填寫 `JOB / SOURCES / JUDGMENT / OUTPUT / FORBIDDEN` 五欄位，填不出 `FORBIDDEN` 就不准建立。
2. **檔案匯流排優先於對話傳話（Files Over Chat）**
   `@bot` 僅用於「喚醒通知（告訴對方去讀哪個檔案）」，所有任務規格、研究素材、草稿、決策紀錄與交接狀態一律寫入 `/workspace` 對應資料夾，禁止在聊天視窗傳遞長篇上下文。
3. **策略寫在規則／程式碼裡，不寄望模型自律（Policy in Code）**
   檔案寫入邊界、風險分數閾值（如刪除／覆寫／連網判定門檻）、失敗退回次數上限（最多退回一次，連敗兩次交人審）必須由腳本或明確的工作流閘門把關，不依賴 Agent 口頭承諾。
4. **決策與生成分離（Decision-First Routing）**
   在進入主 Agent 深度撰稿或派發 Worktree Worker 前，先以輕量結構化決策檢查「是否需要人類」、「風險機率」與「目標路由」，避免高消耗 Agent 空轉或誤觸危險操作。
5. **靜默預設與單一審批出口（Silent by Default）**
   定時巡檢若無異常或無須人工介入，禁止發送噪音訊息；所有不可逆動作（發布、付款、刪除、對外發信、高風險合併）統一匯流至 `/workspace/approvals` 與 Orca `Needs you` 佇列等待人類確認。
6. **單一中立落地與可稽核性（Neutral Merge & Auditability）**
   功能開發由隔離的 Worktree Worker 執行，但最終驗收與落地權限收斂至單一不寫功能碼的 Merge 流程，所有合併與週期稽核結果皆須留存於 `/workspace/ACTION_LOG.md`。

---

### 4.3 目標架構圖（Mermaid）

```mermaid
flowchart TB
    subgraph Triggers["外部入口與觸發 (Orca Connectors & Automations)"]
        T1["Slack / Linear / GitHub"]
        T2["Gmail / Calendar / Webhook"]
        T3["Cron / RRULE 排程"]
    end

    subgraph ChiefLayer["調度層 (只路由不執行)"]
        Chief["Chief Bot (SOUL.md 契約約束)"]
        Decision["決策層 (Choice / Score / Noul 輕量閘門)"]
    end

    subgraph Workspace["/workspace 共享檔案匯流排"]
        W_Tasks["/tasks (任務單)"]
        W_Research["/research & /evidence (核准來源)"]
        W_Drafts["/drafts (產出草稿)"]
        W_Handoffs["/handoffs (HANDOFF.md)"]
        W_Approvals["/approvals (待審批草稿)"]
        W_Log["ACTION_LOG.md (稽核日誌)"]
    end

    subgraph Execution["執行層 (平行與隔離)"]
        Spec["Specialist Bots (各自僅限指定目錄)"]
        Workers["Orca Workers (獨立 Git Worktree)"]
    end

    subgraph GatesAndMerge["三道閘門、人類審批與落地"]
        G1["Source Gate & Evidence Gate"]
        G2["Action Gate (Orca Needs you / 手機 App 審批)"]
        Merge["Neutral Merge Bot (驗收測試 + 衝突處理)"]
    end

    T1 & T2 & T3 --> Chief
    Chief <-->|"低成本結構化判斷"| Decision
    Chief -->|"1. 寫入任務與驗收標準"| W_Tasks
    W_Tasks --> Spec
    Spec -->|"程式碼任務派發隔離工作區"| Workers
    Spec & Workers -->|"2. 讀取來源 / 寫入產出"| W_Research & W_Drafts
    Spec -->|"3. 強制產出 8 欄交接"| W_Handoffs

    W_Drafts & W_Handoffs --> G1
    G1 -->|"未達標 (最多退回一次)"| Spec
    G1 -->|"涉外部動作 / 高風險"| W_Approvals
    W_Approvals --> G2
    G2 -->|"人類一鍵核准"| Merge
    G1 -->|"低風險且驗證通過"| Merge
    Merge -->|"落地並寫入不可變紀錄"| W_Log
    W_Handoffs -->|"彙報 3 行摘要"| Chief
```
