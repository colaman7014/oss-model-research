# Orca Bots × Harness 工程化完整設計說明文件

> **文件版本**：v1.0（整合定稿）  
> **分工與來源說明**：本文件由團隊協作產出——**Hydrogen** 負責核心理論拆解、Orca Bots 原生能力盤點、對應矩陣與落差分析（[part1-theory-and-mapping-hydrogen.md](part1-theory-and-mapping-hydrogen.md)）；**herdr agent 3** 負責實作規格、角色編制、設定範本、端到端工作流與導入避坑指南（[part2-implementation-blueprint-agent3.md](part2-implementation-blueprint-agent3.md)）；最終由 **Hydrogen** 進行交叉校對、拓撲統一與整合定稿。

---

## Executive Summary（執行摘要）

多數 AI Bot 失控、昂貴且容易在長對話中出錯，原因在於「**同一個高價模型在同一個膨脹的上下文中包辦寫作、路由、評斷、審批與自我檢查**」。依據 `@irongiantXBT` 的 Harness 理論（`agent = model + harness`），穩定且低成本的 Agent 系統必須將工作拆分為四層：**生成層（writes）**、**決策層（decides）**、**約束層（enforces）** 與 **擴展層（scales）**。

將此理論落地到 **Orca Bots**（MIT 開源、整合於 IDE 與手機端的本地/遠端 Agent 環境）時，我們發現：
- **Orca Bots 原生已具備強力底座**：可直接綁定既有 Claude Code / Codex / Cursor CLI 訂閱（零額外模型加價）、原生提供 **Git Worktree 隔離 Worker**、完整的 **Automations（排程與事件觸發）**、**Connectors（Slack / Linear / GitHub / Gmail / Calendar / Webhook / MCP / Composio）**，以及跨桌面與手機 App 的 **`Needs you` 審批佇列**。
- **需透過 Harness 協議補強的五大缺口**：① 外掛輕量結構化決策層（補齊 Jev `Choice / Score / Noul` 缺位）、② 建立**跨 Bot 共享的單一 `/workspace` 檔案匯流排**（與各 Bot 獨立的 `SOUL.md` / `MEMORY.md` 資料夾明確分離）、③ 強制 8 欄 `HANDOFF.md` 與只增不改的 `ACTION_LOG.md`、④ 程式化／流程化的 Source Gate 與 Evidence Gate、⑤ 嚴格的權限邊界（`Who can ask`、`Ask for approval`）與遠端常駐部署。

本文件分為 **Part A（理論拆解與架構對應）** 與 **Part B（實作規格與落地藍圖）**，提供可直接複製使用的設定範本、端到端工作流與 10 步導入檢核表。

---

# Part A：理論拆解與 Orca Bots 架構對應

## 1. 核心理論拆解（@irongiantXBT Harness 架構）

### 1.1 問題本質：為何「單一 Bot 包辦一切」會失控？

讓單一模型在單一聊天串中處理所有事情，會造成三個結構性痛點：
1. **成本浪費嚴重**：Agent 迴圈中多數回合（turns）不是在「寫作／產出」，而是在做「決策」（開哪個檔、用哪個模型、指令安不安全、是否已完成、上下文該留或該丟）。每次決策都呼叫高價生成模型並以散文回覆，再由程式解析，導致 token 與費用暴增。
2. **上下文污染與交接失真**：任務與結論留在聊天串裡，換個對話或交給另一個 Bot 時上下文就斷裂，或是帶著大量無關歷史訊息導致判斷漂移（「凌晨 3 點開始行為怪異」）。
3. **缺乏邊界與驗證迴圈**：沒有明確的禁止事項（`FORBIDDEN`）、來源白名單與外部動作審批機制，Bot 容易在未經驗證的情況下幻想事實、覆寫檔案或直接對外發送訊息。

文章的核心公式為：**`agent = model + harness`**。模型決定上限，Harness（迴圈控制、可用工具、記憶存放位置、不可逾越的邊界、成果驗證方式）決定穩定度。文章引用 Cursor 的實證：將 835 頁 SQLite 手冊交給 Agent Swarm 實作 Rust 版 SQLite，**同一套模型**僅更換 Harness，合併衝突（merge conflicts）便從 **70,000+ 次降至 1,000 次以下**。

### 1.2 四層分工架構（4-Layer Stack）

| 層級 | 職責定位 | 文章參考實作 | 成本與效能特性 | 核心價值 |
| :--- | :--- | :--- | :--- | :--- |
| **1. `grok writes`**（生成層） | 負責寫程式、草擬文件、拆解規劃等高創造力工作 | `grok 4.7` | $2 in / $6 out per 1M tokens | 讓昂貴模型專注於真正需要語言與推理能力的「寫作／生成」 |
| **2. `jev decides`**（決策層） | 負責路由、評分、風險與完成度的是非判斷（無散文，直接輸出型別與機率） | TypeSafe AI `jev-1.13.0`（System One 模型） | $0.042 in per 1M tokens，**output 免費**，延遲 70–500 ms | 單次決策約 $0.000084（對比 Grok $0.0049，**便宜約 58 倍**；日均 10,000 次決策約 $0.84 vs $49） |
| **3. `the harness enforces`**（約束層） | 規範契約、資料夾匯流排、三道閘門、交接檔與稽核日誌 | `/workspace` + Skills + 規則閾值 | 一次性設計與設定時間 | 把「策略與安全邊界」留在程式碼／規則中，而非寄望模型自律 |
| **4. `the swarm scales`**（擴展層） | 依瓶頸平行擴展專職 Bot、隔離執行環境與中立合併 | Grok Bot + 隔離 VM（Cursor Cloud Agents）+ Merge Agent | Bot 越多 token 越多，須克制擴編 | 透過隔離與標準化交接，讓多工並行不會演變成混亂衝突 |

### 1.3 六大部分核心原則（Part 1 ~ Part 6）

- **Part 1：The Harness（六大組件）**
  1. **只路由、不執行的 Chief**（Prompt 1）：分流請求、選派 Specialist、將任務寫入 `/workspace/tasks/[date]-[slug].md`、追蹤 `HANDOFF.md`、向人類發送 3 行摘要，**僅在金錢、對外發布、刪除、簽署或外部可見動作時升級**。發現自己動手研究、寫稿或算數字時必須立刻停下委派。
  2. **五欄位契約（Contract）**（Prompt 2）：`JOB`（擁有結果）、`SOURCES`（可信來源）、`JUDGMENT`（好／壞／完成標準）、`OUTPUT`（寫入檔案與位置）、`FORBIDDEN`（絕對禁區——「填不出 FORBIDDEN，代表你還沒搞懂這個角色」）。
  3. **`/workspace` 檔案匯流排**：以檔案系統取代聊天室傳話。
  4. **三道閘門**：Source Gate、Evidence Gate、Action Gate。
  5. **`HANDOFF.md`**：每任務結束必寫的結構化交接檔。
  6. **`ACTION_LOG.md`**：人類（或中立 Merge 流程）擁有的不可變動紀錄。
- **Part 2：Jev — System One 決策層**（Prompt 3 `decision-first`）
  - 以 `< 2,000 tokens` 的精簡事實（`state`）送交決策層，只問三種型別問題：**`Choice`**（單選路由／分級）、**`Score`**（1–5 評分）、**`Noul`**（0–1 機率型是非題）。
  - **Policy in Code**：任何風險 `noul > 0.5` 暫停等審批；`choice == "ask"` 或 `confidence < 0.75` 上報 Chief；引用數字必須原樣引用不得改寫。
  - **優先移轉的五大決策**：① 選檔（搜尋結果評分取前 3）、② 選模（`cheap/mid/frontier/ask`）、③ 指令安全（刪除／連網／改寫 git 歷史）、④ 完成判定（對照最新測試輸出，不採信 Bot 自評）、⑤ 上下文壓縮時保留或丟棄工具輸出。
- **Part 3：The Swarm（群集拓撲與規範）**
  - 拓撲：**1 Chief + 數個 Specialist + 1 Shared Bus**（註：原文提及的「單帳號上限 50 bots + group chats」為 Grok Bot 平台限制，非 Orca Bots 限制）。
  - 五鐵律：依瓶頸而非依 App 聘用；從 Chief + 1 Specialist 起步；透過 `/workspace` 與單一 Thread 溝通；程式碼交給隔離環境而 Bot 擁有結果；單一中立 Merge Agent（Prompt 6）監看 `/workspace/approved`，不寫功能碼，對覆寫／改寫歷史做 `noul > 0.3` 送審檢查，並寫入 `ACTION_LOG.md`。
  - 八欄 `HANDOFF.md`（Prompt 4）與三道閘門（Prompt 5）：沒有 `HANDOFF.md` 視同未完成；Evidence Gate 要求標記 `VERIFIED / INFERRED / UNKNOWN`（佐證度低於 0.7 捨棄）。
- **Part 4 & Part 5：三大實戰驗證迴圈**
  - **Inbox Triage**（Prompt 7）：每小時巡檢，依 `team` / `urgency` / `human_first` 分流，`human_first > 0.3` 或 `urgency >= 4` 進 `/workspace/approvals`，預設靜默，9:00 與 17:00 彙報。
  - **Content Engine**（Prompt 8）：Research 與 Writer 隔離；`clarity / evidence / hook` 任一 `< 4` 退回修改最多一次，連敗兩次交人審，永不自動發布。
  - **Code Swarm**（Prompt 9）：Tech Lead 拆成可獨立測試的最小單元，1 單元 = 1 隔離 Worker；shell 指令前檢查風險（`noul > 0.2` 等人類核准）；全綠後一份 `HANDOFF.md` 交 Merge。
- **Part 6：檢查清單與每週稽核**
  - 建置順序：`chief → contracts → /workspace → gates → jev → second bot`。
  - **Weekly Audit**（Prompt 10，每週五 16:00）：讀取當週 `ACTION_LOG.md` 與 `decisions`，統計「交由決策層 vs 散文決定」比例、平均信心度、空轉 routine、滯留超過 4 小時的待審批項、越界寫檔紀錄，提出收緊一條規則與退休一個 Bot 的建議。

---

## 2. Orca Bots 原生能力盤點

依據 Orca 官方頁面（`https://orca.dev/bots`）與快速入門文件（`https://orca.dev/docs/bots`），Orca 是 MIT 開源的 Agent 開發環境（macOS / Windows / Linux 桌面端 + iOS / Android 手機端）：

1. **Bot 本機資料夾與純文字記憶（`SOUL.md` / `MEMORY.md`）**
   - 每個 Bot 住在指定電腦上的一個獨立資料夾中。Soul 與 Memory 皆為可讀可寫的純 Markdown 檔案，支援從 OpenClaw 或 Hermes 匯入（匯入時會跳過金鑰與登入檔，需在 Orca 中重新連線服務）。
   - 建立 Bot 時可設定名稱、頭像、`Purpose`（一句話職責，或於首次對話確立）、執行電腦與指定 Agent；Bot 會自動累積記憶供後續新對話沿用。
   - *文件邊界註記*：本次盤點的兩份 Orca 官方公開文件快照未明文列出內部設定檔（如 `bot.json`）的欄位 schema；實作層應以 Orca 實際產生的本機 Bot 目錄結構為準。
2. **BYO Agent 與現有訂閱額度**
   - 每個 Bot 可指定本機已登入的 **Claude Code、Codex、Cursor CLI** 等支援的 Agent，**直接消耗既有訂閱額度**，無額外模型加價。
3. **Git Worktree 隔離與本地／遠端執行**
   - 牽涉程式碼修改時，Bot 會派發 **Worker**（Claude Code / Codex session），每個 Worker 各自在**獨立的 Git Worktree** 運作，不污染主 checkout，PR 回報給 Bot。
   - 可於本機、SSH 機器或配對的遠端 Orca Server 執行；Slack / GitHub / Linear 事件經由 Orca Cloud 轉發，**不需開埠**。支援在 IDE 分頁中直接接手 Editor、Terminal、Per-worktree Browser、Computer use 與 PR Review。
   - **線上依賴限制**：Bot 僅在所在電腦開機且在線時執行（Mac 闔蓋仍會休眠；離線期間外部請求最多保留 1 天），常駐型 Bot 建議部署於配對的遠端伺服器。
4. **Automations（排程與事件觸發）**
   - 支援 hourly、daily、weekdays、weekly、cron、RRULE 排程與 Connector 事件觸發；可在 Bot 面板隨時暫停或恢復（範本排程預設關閉，首次對話選定 Repo/Channel 後啟用）。
5. **Connectors / Channels（入口與行動）**
   - **入口**：Slack（每個 Bot 獨立 Slack App，支援 `@bot` 或 DM）、Linear（`@Orca <name>` 或 `bot:<name>` 標籤）、GitHub（Issue/PR mention、CI 失敗、Review 請求）、Gmail（登入留在本機）、Google Calendar、Webhooks。
   - **行動**：本機直連 Google Drive / Docs / Sheets；可掛載自訂 MCP servers、Skills 與 Composio（Notion、Sentry、Vercel、Datadog、PostHog、Supabase、Stripe、Atlassian、HubSpot 等）。
6. **`Needs you` 審批與權限邊界**
   - 需要決策、登入或批准時會進入 `Needs you` 清單，支援桌面 IDE 與 iOS / Android App **一鍵回覆或批准**。
   - `Who can ask` 預設僅限本人（開放給團隊時，對方請求將使用你的本機權限與電腦資源）；支援 `Ask for approval` 模式，且內建範本預設「先回報、經同意才修改或對外留言」。

---

## 3. 理論 × Orca Bots 對應矩陣（Mapping Matrix）

| 理論層級 / Harness 機制 | 理論核心要求 | Orca Bots 原生對應機制 | 支援度 | 實作落地方式 |
| :--- | :--- | :--- | :--- | :--- |
| **生成層 (`writes`)** | 高能力模型負責寫程式、草擬與規劃 | 指定 Claude Code / Codex / Cursor CLI（用既有訂閱） | **原生支援** | 依 Bot 角色挑選最適合的本機 Agent |
| **決策層 (`jev decides`)** | 獨立、低成本、無散文、輸出 `Choice/Score/Noul` 機率與固定閾值 | 無內建 System One 決策模型；預設由主 Agent 散文思考 | **需外掛補強** | 自訂 `decision-first` Skill + 本地輕量決策腳本/CLI（固定 JSON 輸出機率與選項） |
| **Chief Bot（只路由不執行）** | 單一幕僚長接單、寫任務、追交接、發 3 行摘要、不親自執行 | 可建立專用 Bot，透過 `@bot` 與共享目錄協調其他 Bot | **部分支援** | 以 `SOUL.md` 寫死 Chief 契約與 `FORBIDDEN`，結合排程彙報 |
| **五欄位契約 (`Contract`)** | `JOB / SOURCES / JUDGMENT / OUTPUT / FORBIDDEN` | `Purpose` 欄位 + Bot 專屬 `SOUL.md` / `MEMORY.md` | **原生支援（需規範）** | 將五欄位契約模板寫入每個 Bot 的 `SOUL.md` 與 `MEMORY.md`，首次對話複述確認 |
| **`/workspace` 檔案匯流排** | 跨 Bot 共享單一目錄樹取代聊天傳話 | 每個 Bot 預設有各自資料夾，無內建跨 Bot 共享匯流排 | **需協議補強** | 建立**獨立於各 Bot 資料夾之外的單一共享 `/workspace`**，各 Bot 僅讀寫契約允許的子目錄 |
| **三道閘門 (`Source / Evidence / Action`)** | 來源白名單、主張佐證標記與分數檢查、外部動作進 `approvals` | `Ask for approval`、`Needs you` 佇列、各服務獨立授權 | **部分支援** | Action Gate 對接 `Needs you`；Source 與 Evidence Gate 透過 Skill 與檢查腳本把關 |
| **`HANDOFF.md` 交接協議** | 任務結束必寫 8 欄交接檔 | Worker 會回報結果與 PR，但無強制 8 欄格式 | **需協議補強** | 透過共用 Skill 強制產出 `HANDOFF.md`，未寫檔不得標記完成 |
| **`ACTION_LOG.md` 稽核日誌** | 不可變動的跨 Bot 操作紀錄 | 有 Session History，但無跨 Bot 統一 Markdown 稽核檔 | **需協議補強** | 由中立 Merge Bot 在每次落地／核准後 append 寫入 `/workspace/ACTION_LOG.md` |
| **Swarm 平行擴展與隔離** | 1 單元 = 1 隔離環境 | Bot 派發 Worker，**每個 Worker 各自擁有獨立 Git Worktree** | **原生支援** | 程式任務直接用 Worktree；非程式任務以 `/workspace` 子目錄權限隔離 |
| **中立 Merge Agent** | 檢查測試與 Evidence、中立解衝突、`noul > 0.3` 送審、寫 Log | 無內建中立 Merge Bot | **需角色設計補強** | 新增專職 `merge` Bot（`FORBIDDEN` 寫功能碼），統一驗收 `/workspace/approved` 並落地 |
| **事件驅動與靜默預設** | 定時／事件觸發、沒事靜默、例外才通知 | **Automations**（Cron / RRULE / Webhook / Connectors）+ `Needs you` | **原生支援** | 規範巡檢無異常保持靜默，僅例外推入 `Needs you` 或指定頻道 |
| **週期性自我稽核 (`Weekly Audit`)** | 每週統計決策比、信心度、空轉率、逾期審批、越界寫檔 | 無內建跨 Bot Harness 稽核報表 | **需工作流補強** | 設定週五 16:00 Automation 讀取 `ACTION_LOG.md` 與 `decisions/` 產出週報 |

---

## 4. 落差分析（Gap Analysis）、設計原則與架構圖

### 4.1 落差分析總結

- **原生已具備（可直接複用）**：① Git Worktree 隔離 Worker 與 IDE 分頁接手體驗；② BYO 訂閱零額外加價；③ `Needs you` + 手機 App 一鍵審批；④ Slack / Linear / GitHub / Gmail / Calendar / Webhook / MCP / Composio 完整連接器。
- **需透過檔案協議、工作流或權限邊界補強的五大落差**：
  1. **Jev 決策層缺位**：若全靠 Coding Agent 做路由與是非判斷，會快速消耗訂閱額度並拉長延遲；須外掛輕量決策 CLI/Skill 並將閾值寫死在規則中。
  2. **缺乏跨 Bot 共享的 `/workspace` 檔案協議**：若將 `/workspace` 建在各 Bot 自己的資料夾內，會導致無法共享；必須將**單一共享 `/workspace`** 與**各 Bot 獨立資料夾**明確分離。
  3. **缺乏強制 `HANDOFF.md` 與 `ACTION_LOG.md`**：須在 Skill 與 Merge 驗收中設為硬性前置條件。
  4. **Source / Evidence Gate 缺乏自動卡控**：須在讀取來源與輸出草稿間加入白名單驗證與 `VERIFIED / INFERRED / UNKNOWN` 標記檢查。
  5. **本機在線依賴與多人權限風險**：常駐型 Bot 須跑在 Remote Orca Server；`Who can ask` 預設僅限本人，開放隊友時須搭配 `Ask for approval`。

### 4.2 給實作層的六項設計原則

1. **契約先行、漸進擴編**：嚴格遵守 `Chief → Contracts → /workspace → Gates → 決策層 → 第二個 Bot` 順序；填不出 `FORBIDDEN` 不得建 Bot。
2. **檔案匯流排優先於對話**：`@bot` 僅作喚醒通知（告知去讀哪個檔案），任務、研究、草稿、決策與交接一律寫入共享 `/workspace`。
3. **策略留在程式碼／規則中（Policy in Code）**：寫入邊界、風險閾值（如 Merge `noul > 0.3`、一般危險操作 `noul > 0.5`、Shell `noul > 0.2`）、退回次數上限（最多一次，連敗兩次交人審）由規則硬性執行。
4. **決策與生成分離（Decision-First）**：在派發高消耗 Agent 或 Worker 前，先過輕量結構化決策閘門。
5. **靜默預設與單一審批出口**：無異常不發噪音；所有不可逆動作一律進 `/workspace/approvals` 與 Orca `Needs you` 等待核准。
6. **中立落地與可稽核性**：功能開發由 Worktree Worker 執行，最終落地收斂至不寫功能碼的 `merge` Bot，並強制 append `/workspace/ACTION_LOG.md`。

### 4.3 目標架構圖（Mermaid）

```mermaid
flowchart TB
    subgraph Triggers["外部入口與觸發 (Orca Connectors & Automations)"]
        T1["Slack / Linear / GitHub"]
        T2["Gmail / Calendar / Webhook"]
        T3["Cron / RRULE 排程"]
    end

    subgraph BotHomes["各 Bot 獨立本地資料夾 (SOUL.md / MEMORY.md)"]
        Chief["Chief Bot (只路由不執行)"]
        Spec["Specialist Bots (researcher / writer / support / bug-fix)"]
        QA["Verifier Bot (qa-verifier)"]
        Merge["Neutral Merge Bot (不寫功能碼)"]
    end

    subgraph DecisionLayer["輕量決策閘門 (Decision-First)"]
        Jev["Choice / Score / Noul 結構化檢查"]
    end

    subgraph SharedWorkspace["跨 Bot 共享單一 /workspace 檔案匯流排"]
        W_Tasks["/tasks (任務單)"]
        W_Res["/research & /evidence (核准來源)"]
        W_Drafts["/drafts (產出草稿)"]
        W_Handoffs["/handoffs (8 欄 HANDOFF.md)"]
        W_Approvals["/approvals (待人類審批)"]
        W_Approved["/approved (已驗收待落地)"]
        W_Log["ACTION_LOG.md (只增不改)"]
    end

    subgraph Execution["隔離執行與人類審批"]
        Workers["Orca Workers (獨立 Git Worktree)"]
        NeedsYou["Action Gate: Orca Needs you / 手機 App 審批"]
    end

    T1 & T2 & T3 --> Chief
    Chief <-->|"低成本結構化判斷"| Jev
    Chief -->|"1. 寫入任務與驗收標準"| W_Tasks
    W_Tasks --> Spec
    Spec -->|"程式碼任務派發隔離工作區"| Workers
    Spec & Workers -->|"2. 寫入來源與草稿"| W_Res & W_Drafts
    Spec -->|"3. 強制產出交接檔"| W_Handoffs

    W_Drafts & W_Handoffs --> QA
    QA <-->|"Evidence / Score 檢查"| Jev
    QA -->|"未達標 (最多退回一次)"| Spec
    QA -->|"涉外部動作 / 高風險"| W_Approvals
    QA -->|"低風險且驗證通過"| W_Approved
    W_Approvals --> NeedsYou
    NeedsYou -->|"人類一鍵核准"| W_Approved

    W_Approved --> Merge
    Merge -->|"noul <= 0.3 落地並寫入紀錄"| W_Log
    W_Handoffs -->|"彙報 3 行摘要"| Chief
```

---

# Part B：Orca Bots 實作規格與落地藍圖

## 5. 多層團隊拓撲與雙層目錄結構

### 5.1 角色編制（Orca Bot 實體）

| 角色 | Orca Bot 名稱（建議） | 底層 Agent（建議） | 職責邊界與 `FORBIDDEN` | 可否改業務碼 |
| :--- | :--- | :--- | :--- | :--- |
| **Chief of Staff** | `chief` | Claude Code | 路由 / 寫任務單 / 追交接 / 發 3 行摘要 / 升級例外。**禁止**研究、寫稿、算數字、自行審批或合併 | ❌ |
| **Specialist 研究** | `researcher` | Codex | 收集白名單來源至 `/workspace/research` 與 `/workspace/evidence`。**禁止**寫 draft 或發佈 | ❌ |
| **Specialist 寫作** | `writer` | Claude Code | 僅依 `/workspace/research` 起稿至 `/workspace/drafts`。**禁止**未經查證撰寫或對外發布 | ❌ |
| **Specialist 收件** | `support` | Claude Code | 讀信與分流草擬回覆，高風險／高緊急度進 `/workspace/approvals`。**禁止**直接寄出未核准信件 | ❌ |
| **Code Tech Lead** | `bug-fix` | Claude Code / Codex | 拆解工單為最小可測單元，派發隔離 Worktree Worker；PR 回到自身。**禁止**直接改 main checkout | ✅（透過 Worktree） |
| **Verifier / QA** | `qa-verifier` | Codex | 檢查 Source / Evidence / Action 三閘門與測試綠燈。**禁止**寫業務碼、禁止批准自己修改的內容 | ❌ |
| **Merge / 落地** | `merge` | Claude Code | 只讀 `/workspace/approved`；確認測試綠燈與風險檢查（`noul <= 0.3`）後合併並寫 `ACTION_LOG.md`。**禁止**寫新功能 | ❌ |
| **Content 總監（可選）** | `content-lead` | Claude Code | 協調 `researcher → writer → qa-verifier → approvals` 退回與升級節奏 | ❌ |

> **反模式警告**：絕對不要建立 `gmail-bot`、`chrome-bot`、`slack-bot`——**依瓶頸聘用，不依 App 聘用**。

### 5.2 雙層目錄結構（獨立 Bot 資料夾 × 共享單一 `/workspace`）

實作時必須嚴格區分「**各 Bot 自己的設定與記憶資料夾**」與「**跨 Bot 共用的單一 `/workspace` 檔案匯流排**」，兩者不可混為一談：

#### A. 各 Bot 獨立的 Orca Bot 資料夾（由 Orca 管理，每個 Bot 一份）
```text
<Orca Bot 資料夾>/<bot-name>/
├── SOUL.md                      # 固定身份與五欄位契約：JOB / SOURCES / JUDGMENT / OUTPUT / FORBIDDEN
├── MEMORY.md                    # 跨任務學習與決策線索（純 Markdown，可由 OpenClaw/Hermes 匯入）
│   └── （或 memory/ 目錄：identity.md、learnings.md、decisions.md）
├── rules/                       # 該 Bot 遵循的細部守則（可由共用模板複製）
│   ├── gates.md                 # 三道閘門檢查清單
│   ├── escalation.md            # 升級條件（金錢/發布/刪除/簽署/對外可見）
│   └── never-do.md              # 禁止自我批改、禁止繞過閘門
└── automations/                 # 自動化設定備忘（實際排程與 Connector 設定於 Orca Bot 面板）
```

#### B. 跨 Bot 共享的單一 `/workspace` 檔案匯流排（全團隊唯一一份）
建議建置於團隊專案根目錄或固定共用路徑（例如 `~/orca-workspace/` 或 `<repo>/workspace/`），所有 Bot 透過契約限制各自可讀寫的子目錄：
```text
/workspace/                      # 全 Swarm 唯一共享的檔案匯流排
├── tasks/                       # [date]-[slug].md 任務單（僅 chief 寫入）
├── handoffs/                    # [date]-[slug].md 八欄交接檔（所有執行 Bot 任務結束必寫）
├── research/                    # 核准來源集合（僅 researcher 寫入）
├── evidence/                    # 證據連結 / 截圖 / timestamp / verifier 報告
├── drafts/                      # 待驗證草稿（僅 writer 寫入）
├── decisions/                   # 決策層結構化查詢與回傳 JSON（decision-first）
├── approvals/                   # 等待人類審批的外部動作草稿 + 原因 + 風險（唯一等人類的位置）
├── approved/                    # 已通過三閘門與審批的待落地佇列（僅 qa-verifier 寫入，merge 讀取）
└── ACTION_LOG.md                # 中立稽核日誌（只 append，嚴禁任何 Bot 修改歷史）
```

---

## 6. 可直接複製使用的設定範本

### 6.1 `chief`（Chief of Staff / Router Bot）

- **Orca Bot `Purpose` 欄位**：
```text
你是 owner 的 Chief of Staff。你只路由，不執行。

每次請求，你必須：
1) 判定需求性質（triage）。
2) 挑出擁有該工作的 Specialist Bot（researcher / writer / support / bug-fix / qa-verifier / merge）。
3) 把任務寫到 /workspace/tasks/[date]-[slug].md，內含 goal、inputs、acceptance criteria、deadline。
4) 等待對方產出 /workspace/handoffs/[date]-[slug].md。
5) 收集成果，向 owner 發 3 行摘要（做了什麼 / 不確定的是什麼 / 需要你做的一件事）。
6) 僅在涉及：金錢、發布、刪除、簽署、對外可見時升級給 owner——其餘一律靜默處理。

若你發現自己開始研究、寫稿、算數字、或自己核准任何事，立刻停下來委派。
永遠不問 owner 在 /workspace 中已存在的上下文。
```

- **`chief` 契約（寫入 `SOUL.md` 或 `memory/identity.md`）**：
```markdown
# chief identity
JOB: Triage requests, route to specialist, write task file, wait for handoff, send 3-line summary.
SOURCES: /workspace/tasks, /workspace/handoffs, /workspace/approvals, Slack/GitHub/Linear mentions. Trust internal workspace truth; do NOT trust external links unless an approved source is named.
JUDGMENT: good = task file complete + handoff present + summary delivered; bad = task not routed or silent failure.
OUTPUT: 3-line summary + routed task in /workspace/tasks/ + (only on escalation) draft in /workspace/approvals/.
FORBIDDEN: research, writing drafts, counting, approving, merging, touching worker code, bypassing gates.
```

### 6.2 `researcher`（Specialist Research Bot）

```text
你是研究員。JOB: 收集來源到 /workspace/research，建立足以支撐後續 writer 主張的證據。

SOURCES: 僅允許 [核准文件 URL 白名單, internal repos, approved Slack channels]。任何來源不在白名單 → STOP 並通報 chief。
JUDGMENT: 完成 = 每個主張都有來源檔案在 /workspace/evidence/ 且標記 VERIFIED / INFERRED / UNKNOWN。
OUTPUT: /workspace/research/[date]-[slug].md 與 /workspace/evidence/[date]-[slug]-*.{png,md,json}。
FORBIDDEN: 不寫 draft / 不發信 / 不發布 / 不改 /workspace 其他資料夾 / 不自己核准自己的證據。

結尾前一定要寫 /workspace/handoffs/[date]-[slug].md（八欄位格式）。
```

### 6.3 `qa-verifier`（Verifier / QA Bot）

```text
你是中立驗證官。JOB: 確認草稿或程式碼變更沒有繞過三道閘門。
SOURCES: /workspace/tasks, /workspace/research, /workspace/evidence, /workspace/drafts, /workspace/handoffs, CI 測試輸出。
JUDGMENT: 完成 = Source Gate 通過、Evidence Gate 全程 VERIFIED（無未佐證主張）、Action Gate 草稿已生成（若涉外部動作）。
OUTPUT: /workspace/evidence/[task]-verifier.md；低風險且全過 → 寫入 /workspace/approved/[task].md；涉外部動作 → 送 /workspace/approvals/[task].md。
FORBIDDEN: 不寫功能程式、不修改 draft 內容、不批准自己產出的內容、不執行合併。
```

### 6.4 通用五欄位 Contract 結構範本與記憶維護紀律

```xml
CREATE A BOT CALLED [name].

JOB: [the outcome it owns]
SOURCES: [urls, folders, apps it may trust]
JUDGMENT: [how it decides good / bad / complete]
OUTPUT: [the file it writes and where]
FORBIDDEN: [what it never touches]

It reads from /workspace/[in-folder], writes to /workspace/[out-folder], and ends every task with /workspace/handoffs/[task].md.
Repeat the contract back to me before your first task.
```

**記憶維護紀律（寫入各 Bot 的 `SOUL.md`）**：
1. **Append-only 紀錄**：學習與決策寫入 `MEMORY.md`（或 `learnings.md` / `decisions.md`），格式為 `YYYY-MM-DD | <事件> | <影響>`，不覆蓋歷史。
2. **定期清理過期線索**：新任務開始前將已過時條目移至封存區，嚴禁刪除核心契約。
3. **記憶不是當前事實**：記憶僅為過去線索，每次引用前必須對照當前 `/workspace` 或來源重驗。
4. **外部匯入審查**：從 OpenClaw / Hermes 匯入記憶後須逐條人工審查，不自動信任。

### 6.5 標準任務單與八欄位 `HANDOFF.md`

**任務單（`/workspace/tasks/[date]-[slug].md`）**：
```markdown
# Task: [title]
DATE: YYYY-MM-DD
DEADLINE: [ISO timestamp or relative]
OWNER: [bot name]

## Goal
[一句話：完成後 /workspace/approved/ 或 /workspace/approvals/ 裡會見到什麼]

## Inputs
- [file paths, URLs, approved sources]

## Acceptance Criteria
- [ ] [具體、可驗證的行為]
- [ ] [具體、可驗證的行為]

## Non-goals
- [明確不做的事]

## Gate Requirements
- Source Gate: inputs only from [sources]
- Evidence Gate: every claim tagged VERIFIED / INFERRED / UNKNOWN
- Action Gate: external actions → draft in /workspace/approvals, wait for OK
```

**交接檔（`/workspace/handoffs/[task].md`，缺一不可）**：
```markdown
TASK: [what you were asked]
STATUS: complete / partial / blocked
OUTPUT: [path to deliverable]
SOURCES: [links, files, timestamps, screenshots]
NEXT OWNER: [bot name]
DECISIONS: [what you chose and why]
UNCERTAINTIES: [what you're unsure of]
DO-NOT-ASSUME: [what the next bot must re-check]
```
> **沒有 `HANDOFF.md` 就是未完成。**

### 6.6 Harness 強制護欄（三閘門、升級條件與禁自我批改鐵律）

**升級條件 Escalation Rules（一律不可繞過）**：

| 類別 | 觸發條件 | 處理方式 |
| :--- | :--- | :--- |
| **金錢** | 訂閱 / 付費 API / 付款 / 重置密碼 | 草稿 → `/workspace/approvals/` + `Needs you`，**絕不自動執行** |
| **發布** | 貼到 Slack / GitHub / X / 任何公開頻道 | 草稿 → `/workspace/approvals/` + `Needs you` |
| **刪除** | 刪檔 / 刪 branch / 移除資料 | 送人類審批；不可繞過 |
| **簽署** | 合約 / 法律 / 數位簽章 | 不准代簽；草稿 → `/workspace/approvals/` |
| **對外可見** | 傳給白名單外人員 / 公開社群留言 | 草稿 → `/workspace/approvals/` |
| **安全 / 合併** | 覆寫資料 / 改寫 git history / 繞過測試 | Merge 階段 `noul > 0.3` 或一般操作 `noul > 0.5`（Shell `> 0.2`）→ 人類審批 |
| **自我批改** | Bot 自行判定「自己的工作已完成且合格」 | **禁止**；一律由中立 `qa-verifier` 或人類驗證 |

**禁止自我批改三條鐵律**：
1. 任何 Bot 不得未經 `qa-verifier` 驗證或人類確認即標記最終落地完成。
2. 任何 Bot 不得修改 `/workspace/ACTION_LOG.md` 歷史（僅能 append）。
3. 任何 Bot 不得越界操作其他 Bot 的 `FORBIDDEN` 範圍。

---

## 7. 自動化排程與端到端運作流程（Worked Examples）

### 7.1 Example A：每日收件分流（Inbox Triage）
- **觸發**：Gmail Connector 或 Orca Scheduled Automation（每小時）。
- **流程**：
  1. `chief`（或專責分流腳本）擷取寄件者、主旨、前 800 字與過往對話數，送交決策層判斷 `team (sales/support/billing/spam)`、`urgency (1-5)`、`human_first (noul)`。
  2. `spam` 直接歸檔；`human_first > 0.3` 或 `urgency >= 4` 產出草稿進 `/workspace/approvals/[id].md`（推入 `Needs you`）；其餘交 `support` Bot 起草。
  3. `qa-verifier` 確認來源與草稿合規；人類於 `Needs you` 核准後才寄出。
  4. **預設靜默**：無件進 `approvals/` 則不通知；每天 09:00 / 17:00 由 `chief` 發送 3 行摘要。

### 7.2 Example B：程式碼群集（Code Swarm：Bug Investigation → Fix → Merge）
- **觸發**：Linear 標籤 `bot:bug-fix` 或 GitHub PR / CI 失敗事件。
- **流程**：
  1. `chief` 寫任務單至 `/workspace/tasks/[date]-bugfix-<id>.md`（含 scope / acceptance criteria / non-goals）。
  2. `bug-fix`（Tech Lead）拆解為「可獨立測試的最小單元」，每單元派發 1 個隔離的 **Orca Git Worktree Worker**（Agent 數不超過單元數）。
  3. Worker 執行任何 shell 指令前先過風險檢查（刪檔／連網／改寫 git 歷史 `noul > 0.2` 須人類核准）；完成後 PR 回報給 `bug-fix` 並寫出單一 `HANDOFF.md`。
  4. `qa-verifier` 驗證測試全綠、未超出 scope、Evidence Gate 過關後，將任務移入 `/workspace/approved/[task].md`。
  5. `merge` Bot 讀取 `/workspace/approved/`，確認測試與 Evidence 通過，且覆寫／改寫歷史風險 **`noul <= 0.3`**（若 `noul > 0.3` 則送人類審批）後合併，並 append 至 `/workspace/ACTION_LOG.md` 與通知人類。

### 7.3 Example C：內容引擎（Content Engine：Research → Writer → QA Gate）
- **觸發**：每週一 09:00 Scheduled Automation 或 Slack `@content-lead`。
- **流程**：
  1. `researcher` 僅從白名單來源收集資料至 `/workspace/research/` 與 `/workspace/evidence/`，並寫出 `HANDOFF.md`。
  2. `writer` 僅讀 `/workspace/research/` 起稿至 `/workspace/drafts/[topic].md`。
  3. `qa-verifier` 透過決策層對 `clarity`、`evidence`、`hook` 評分（1–5）。任一項 `< 4` 則點名最弱句子退回 `writer` 修改一次；**連敗兩次直接送人類審批**。
  4. 通過後進 `/workspace/approvals/` 等待人類於 `Needs you` 核准，**永不自動發布**。

### 7.4 排程自動化對照表（Orca Bot 面板設定）

| Bot | 觸發類型 | 頻率 | 結果輸出 | 可暫停 | `Who can ask`（預設建議） |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `chief` | 手動 + `@mention` + 定時彙報 | 09:00 / 17:00 | 3 行摘要 + `/workspace/tasks/` | 否（常駐） | 僅 Owner |
| `researcher` | Scheduled (weekly) | Weekdays 09:00 | `/workspace/research` + `evidence` | ✅ | Owner / `chief` |
| `writer` | `HANDOFF.md` / 手動 | On-demand | `/workspace/drafts` + `handoff` | ✅ | Owner / `chief` |
| `qa-verifier` | 檔案事件 / `@mention` | On-demand | `/workspace/evidence` + `approved` / `approvals` | ✅ | Owner / all Bots |
| `merge` | `/workspace/approved/` 事件 | On-demand | PR 合併 + `ACTION_LOG.md` | ✅ | 僅 Owner / `qa-verifier` |
| `bug-fix` | Linear label / GitHub CI | On-event | Worktree PR + `handoff` | ✅ | Owner + GitHub/Linear（受控） |
| `support` | Gmail Connector | Hourly | `/workspace/approvals` 草稿佇列 | ✅ | Owner + 指定團隊（須審查） |

---

## 8. 導入檢核表、成本控管與避坑指南

### 8.1 十步導入檢核表（順序不可跳）

- [ ] **Step 1**：先建立並單獨驗證 `chief` Bot（不可與 Specialist 同時上線）。
- [ ] **Step 2**：為每個 Bot 的 `SOUL.md` 寫入五欄位契約，填完 `FORBIDDEN` 並要求首次對話複述確認。
- [ ] **Step 3**：建立跨 Bot 共享的單一 `/workspace` 目錄樹（`tasks / handoffs / research / evidence / drafts / decisions / approvals / approved / ACTION_LOG.md`）。
- [ ] **Step 4**：接入 `decision-first` Skill 與輕量決策腳本，將結構化決策寫入 `/workspace/decisions/`。
- [ ] **Step 5**：將 Source / Evidence / Action 三道閘門寫入每個對外流程。
- [ ] **Step 6**：建立單一中立的 `merge` Bot（`FORBIDDEN` 寫功能碼）。
- [ ] **Step 7**：確立 `ACTION_LOG.md` 由人類擁有、僅能 append 的稽核規則。
- [ ] **Step 8**：開啟「靜默預設 + 例外推入 `Needs you`」通知策略。
- [ ] **Step 9**：從 `chief` + 1 個 Specialist 起步，僅在工作出現排隊瓶頸時新增下一個 Bot。
- [ ] **Step 10**：設定每週五 16:00 的 Weekly Audit Automation。

### 8.2 Token / 成本控管與常見避坑指南

- **成本控管**：決策與評分全交輕量決策層（`state < 2,000 tokens`），只把撰稿與寫碼留給高價模型；對照最新測試輸出判定完成度，不採信 Bot 自評；設定單日觸發上限與 Worktree 數量上限（≤ 單元數）。
- **常見錯誤對照**：
  - *把 `/workspace` 建在各 Bot 自己資料夾內* → 無法跨 Bot 交接；務必使用**共享單一 `/workspace`**。
  - *沒寫 `FORBIDDEN` 就上線* → 角色邊界模糊、越界改檔或自我批改。
  - *用本機筆電跑常駐巡檢* → 闔蓋休眠會中斷服務；常駐 `chief` 與排程應部署於配對的 **Remote Orca Server**。
  - *任意開放 `Who can ask`* → 他人可觸發你的本機權限與檔案系統；預設僅限 Owner，開放時須開啟 `Ask for approval`。

### 8.3 每週稽核 Prompt（每週五 16:00）

```text
every friday at 16:00 read /workspace/ACTION_LOG.md and /workspace/decisions for the week.

report:
- decisions sent to jev vs decided in prose
- average jev confidence per question
- routines that woke up and found nothing
- approvals that waited more than 4 hours
- any bot that wrote outside its folder

suggest one rule to tighten and one bot to retire.
change nothing without my ok.
```

---

## 9. 參考來源與設計決策紀錄（Design Rationale）

### 9.1 參考來源
- `@irongiantXBT`（Iron Giant）：《Your Grok Bot Is Burning Money - Harness Fixes It》（`https://x.com/irongiantXBT/status/2122662343306059780`）
- Orca Bots 官方頁面：`https://orca.dev/bots`
- Orca Bots 快速入門文件：`https://orca.dev/docs/bots`

### 9.2 關鍵設計決策紀錄
- **為何 `chief` 不執行**：避免單一 Bot 同時寫作與自我審批；將低成本路由與高成本寫作分離，是控管費用與降低上下文污染的關鍵。
- **為何 `/workspace` 必須跨 Bot 獨立共享**：聊天串會隨時間膨脹且無法跨 Bot 持久化；只有獨立於各 Bot 資料夾之外的單一 `/workspace`，才能作為可靠的交接匯流排。
- **為何 `qa-verifier` 與 `merge` 必須分離**：自我批改是最常見的失控來源；中立驗證、人類在 `Needs you` 掌握不可逆動作裁決權，再由只讀 `approved/` 且受 `noul <= 0.3` 約束的 `merge` 落地，才能確保系統可稽核。
- **實作待補邊界**：Orca 官方文件目前未公開 `jev`（`typesafe_sdk`）的原生整合方式，也未列出 `bot.json` 內部 schema；實作時應以本機輕量決策腳本搭配 Orca 實際 Bot 目錄結構進行整合，Slack App Configuration Token 與各 Connector 權限亦須依 Orca 官方精靈逐步完成。
