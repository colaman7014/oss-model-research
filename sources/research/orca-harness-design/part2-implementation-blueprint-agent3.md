# Orca Bots 實作規格與落地設計（Harness Engineering Blueprint）

> 依據 `@irongiantXBT`《Your Grok Bot Is Burning Money - Harness Fixes It》（四層架構）與 Orca Bots 官方文件（官網 `/bots`、`/docs/bots`）撰寫，產出繁體中文 zh-TW。
> 定位：**可直接照表實作的 Orca Bots 設定手冊**——包含團隊拓撲與目錄樹、可複製使用的設定範本、自動化排程與端到端流程、導入檢核表與反模式避坑指南。
> 範圍不含：Orca 原始碼開發、模型層細部參數（以文章為準、不臆測 Orca 官方未公告之 API）。所有 Orca 官方能力標註以文件原文為準（見文末來源）。

---

## 0. 先搞清楚：什麼是 Orca Bots、Harness 在哪裡

### 0.1 Orca Bots 的真實形狀（依官方文件）

- **Bot 是一個生活在 Orca 中的「隊友」**：有名字、目的、記憶與自動化（automations）。由你自己的 Claude Code 或 Codex 登入驅動，不另收模型費（用你已付費的方案）。
- 每個 Bot 住在**一台電腦上的一個資料夾**裡；需要人類時會進入 `Needs you` 清單，等待你核准。
- Bot 可**接收外部觸發**：Slack（@bot 或 DM）、Linear（@Orca 名字或 `bot:<name>` label）、GitHub（@在 issue/PR，或 CI 失敗 / review request 自動觸發）、Gmail（新信自動啟動）、Google Calendar（會議前）、Webhook（任何工具單一 web request）。
- **程式碼工作**：Bot 派工給 Worker（Claude Code / Codex session，各自獨立 Git worktree），PR 回到 Bot，不碰你的 main checkout。
- **Memory**：Plain Markdown，可用 OpenClaw/Hermes 的記憶轉入；Soul 與 memory 皆為可讀可寫的純文字檔。
- **Automations**：排程 cron/hourly/daily/weekdays/weekly/RRULE、事件觸發（依 connector 而定），可在 Bot 面板暫停/恢復；**電腦開機且在線時才跑**，Slack/GitHub/Linear 請求最多等一天。可上雲伺服器配對保持常開。
- 單帳號上限 **50 bots + group chats 合計**；建議遠不到一半。
- **安全屬性**：預設只有你能問 Bot；`Who can ask` 讓隊友協作（走你的權限）；Bot 可切換 `Ask for approval` 模式；Slack app 需要 workspace App Configuration Token 與管理員核准。
- **開源 MIT、跨平台（macOS/Windows/Linux + iOS/Android 手機端）**。

### 0.2 Harness 的六大組件落到 Orca Bots 的對應方式

| 文章組件 | Orca Bots 落地方式 |
|---|---|
| Chief 路由器（不執行） | 專屬名為 `chief` 的 Orca Bot，**Purpose 寫死路由不執行**；只 @他本人/其他 Bot，不直接寫碼 |
| 五欄位 Contract | 每個 Bot 的 Purpose 段落（Orca Bot 建立時的 Purpose 欄位）寫入 JOB/SOURCES/JUDGMENT/OUTPUT/FORBIDDEN；記憶檔 `identity.md` 同步存入 |
| /workspace 檔案匯流排 | 每個 Bot 資料夾下建立 `/workspace/{tasks,handoffs,research,drafts,evidence,approvals,decisions,approved}` 固定子目錄樹 |
| 三道閘門 | Source Gate：Purpose/記憶 + 每個 Bot 的 SOURCES 欄位白名單；Evidence Gate：Verifier Bot 的 jev noul 檢查；Action Gate：`Ask for approval` 模式 + 草稿進 `approvals/` |
| HANDOFF.md | 每任務結尾強制寫檔；交接到 `handoffs/[date]-[slug].md` |
| ACTION_LOG.md | 中立 Merge Bot（或 Chief）每次落地都 append 到 `ACTION_LOG.md`；人類為最終擁有者 |

> 關鍵：**Harness 不是模型，是「把關的規則 + 檔案流程」**；Orca Bots 提供 Bot 邊界，Harness 提供邊界強制力。兩者缺一不可。

---

## 1. 多層團隊拓撲與目錄結構

### 1.1 拓撲圖

```
                         ┌──────────────────────┐
                         │   人類（owner）       │
                         │  審批 / 只讀 3 行摘要  │
                         └─────────▲────────────┘
                                   │  need-you / 3-line summary
                                   ▼
┌────────────────────────────────────────────────────────┐
│  L3 · Harness 強制檢查層                                │
│  • Chief Bot（路由+守規，不執行）                        │
│  • Verifier Bot（QA / gate 檢查 / 不寫業務碼）           │
│  • 三閘門規則 + /workspace 檔案紀錄 + ACTION_LOG.md     │
└─────────▲────────────────────────────────────┬─────────┘
          │ 只讀/派工                          │ 需核准才通過
┌─────────┴────────────────────────────────────▼─────────┐
│  L2 · 決策路由層（Chief of Staff）                       │
│  • 讀需求 → triage → 挑 Bot → 寫 task → 等 HANDOFF → 彙報 │
└─────────▲────────────────────────────────────┬─────────┘
          │ 寫作/撰稿/資料收集                 │ code tasks
┌─────────┴──────────────────┐   ┌────────────▼────────────┐
│  L1 · 執行層 Specialist Bots │   │  L1b · Code Swarm       │
│  research / writer / support│   │  bug-fix / review worker │
│  • 不負責審批，只產出草稿     │   │  • isolated worktrees   │
└─────────┬──────────────────┘   └────────────┬────────────┘
          │ /workspace 檔案匯流排               │ PR / handoff
          ▼                                     ▼
┌─────────────────────────────────────────────────────────┐
│  L4 · Swarm 擴展層                                       │
│  • merge Bot（單一中立落地）+ 隔離 VM / git worktree     │
│  • 手動新增，不超過瓶頸（先 1 個 Specialist，慢慢加）   │
└─────────────────────────────────────────────────────────┘
```

### 1.2 角色編制（Orca Bot 實體）

| 角色 | Orca Bot 名稱（建議） | Agent 底層 | 職責邊界 | 是否可直接執行程式碼 |
|---|---|---|---|---|
| Chief of Staff | `chief` | Claude Code | 路由 / 派工 / 彙報 / 升級。**禁止**研究、寫稿、算數字、自行合併 | ❌ |
| Router 強制路由 | （同 `chief` 內建） | — | 每次請求走 triage → 選 Bot → 寫 task → 等 handoff → 摘要 | ❌ |
| Specialist 研究 | `researcher` | Codex | 收集來源，存 `/workspace/research`，**禁止**寫 draft | ❌ |
| Specialist 寫作 | `writer` | Claude Code | 依 research 起稿 → `/workspace/drafts`，**禁止**發佈/寄件 | ❌ |
| Specialist 收件 | `support` | Claude Code | 讀信分流 Draft → `/workspace/approvals` | ❌ |
| Verifier/QA | `qa-verifier` | Codex | 檢查 Evidence / Source / Action 閘門；檢測測試綠燈；**禁止**寫業務碼 | ❌ |
| Merge / 落地 | `merge` | Claude Code | 只看 `/workspace/approved`，測試過 + evidence 過才落地；**禁止**寫新功能 | ❌ |
| Code Worker | `bug-fix`（由 Chief 手動派生） | Claude Code / Codex worktree | 只修改指派範圍內檔案；PR 回 `bug-fix` | ✅（受控） |
| Content 總監（可選） | `content-lead` | Claude Code | 協調 research → writer → qa → approver | ❌ |

**不要的編制**：`gmail-bot`、`chrome-bot`、`twitter-bot`——依瓶頸聘用，不依 App 聘用。

### 1.3 檔案樹（每個 Bot 自己的資料夾）

```
<Orca Bot 資料夾>/<bot-name>/
├── soul.md                      # 固定身份：JOB/SOURCES/JUDGMENT/OUTPUT/FORBIDDEN + 記憶維護規則
├── memory/                      # 持久化記憶（純 Markdown，可轉入 OpenClaw/Hermes）
│   ├── identity.md              # 核心契約（含五欄位）
│   ├── learnings.md             # 跨任務學習紀錄（append-only，可 trim）
│   └── decisions.md             # 過去的決策與原因（可參照，不改寫）
├── workspace/                   # 匯流排（/workspace 根目錄）
│   ├── tasks/                   # [date]-[slug].md 任務單
│   ├── handoffs/                # [date]-[slug].md 交接檔
│   ├── research/                # 來源集合（research Bot 產出）
│   ├── drafts/                  # 草稿（writer Bot 產出，待驗證）
│   ├── evidence/                # 證據連結／截圖／timestamp
│   ├── approvals/               # 待核准動作（drafts + 原因 + 風險）
│   ├── decisions/               # jev 結構化查詢 → 保存答案
│   ├── approved/                # 已通過 evidence gate 的落地佇列（merge Bot 看這個）
│   └── ACTION_LOG.md           # 中立紀錄（只 append，不改寫）
├── rules/
│   ├── gates.md                 # 三閘門檢查清單
│   ├── escalation.md            # 升級條件（金錢/發布/刪除/簽署/對外可見）
│   └── never-do.md              # 禁止自我批改、禁止繞過閘門
├── automations/                 # 自動化設定描述（實際設定在 Orca Bot 面板）
│   └── README.md                # 說明哪些 automation 由誰觸發、結果送哪
└── logs/
    └── YYYY-MM.md               # 每日摘要日誌（可由 chief append）
```

> **強制規則**：`/workspace/approvals` 是唯一可等待人類的位置；`/workspace/approved` 是 merge 只能讀取的位置；`/workspace/ACTION_LOG.md` 只 append。

---

## 2. 可直接複製使用的 Orca Bots 設定範本

### 2.1 范例完整範本：Router Bot（Chief of Staff）

**Orca Bot 建立設定（建議用「從模板」或手動新建）**

- **Name**：`chief`
- **Purpose**（Orca Bot 的 Purpose 欄位，可直接貼入）：

```
你是這位 owner 的 Chief of Staff。你只路由，不執行。

每次請求，你必須：
1) 判定需求性質（triage）。
2) 挑出擁有該工作的 Specialist Bot（researcher / writer / support / bug-fix / qa-verifier / merge）。
3) 把任務寫到 workspace/tasks/[date]-[slug].md，內含 goal、inputs、acceptance criteria、deadline。
4) 等它送出 workspace/handoffs/[date]-[slug].md。
5) 收集成果，向 owner 發 3 行摘要（做了什麼 / 不確定的是什麼 / 需要 你 做的一件事）。
6) 只在：金錢、發布、刪除、簽署、對外可見時 升級給 owner——其餘一律靜默處理。

若你發現自己開始研究、寫稿、算數字、或自己核准任何事，立刻停下來委派。
永遠不問 owner 對 workspace 已有的上下文。
```

- **Memory** 建議預先寫入 `memory/identity.md`：

```markdown
# chief identity
JOB: Triage triage requests, route to specialist, write task, wait for handoff, send 3-line summary.
SOURCES: workspace/tasks, workspace/handoffs, workspace/approvals, Slack/GitHub/Linear mentions. Trust internal workspace truth; do NOT trust external links unless an approved source is named.
JUDGMENT: good = task file complete + handoff present + summary delivered; bad = task not routed or silent failure.
OUTPUT: 3-line summary + routed task + (only on escalation) draft in approvals.
FORBIDDEN: research, writing, counting, approving, merging, touching worker code, bypassing gates.
```

### 2.2 範例完整範本：Specialist Bot（Research）

- **Name**：`researcher`
- **Purpose**：

```
你是研究員。JOB: 收集來源到 workspace/research，建立證據足以支撐後續 writer 的 claim。

SOURCES: 僅允許 [docs URL 白名單, internal repos, approved Slack channels]。任何來源不在白名單 → STOP 並通報 chief。
JUDGMENT: 完成 = 每個主張都有來源檔案在 workspace/evidence/ 且標記 VERIFIED / INFERRED / UNKNOWN。
OUTPUT: workspace/research/[date]-[slug].md 與 workspace/evidence/[date]-[slug]-*.{png,md,json}。
FORBIDDEN: 不寫draft / 不發信 / 不發布 / 不改 workspace 其他資料夾 / 不自己核准自己的證據。

結尾前一定要寫 workspace/handoffs/[date]-[slug].md（八欄位格式）。
```

### 2.3 範例：Verifier/QA Bot（qa-verifier）

```
你是中立驗證官。JOB: 確認 draft/change 沒有繞過三道閘門。
JUDGMENT: 完成 = evidence gate 全程 VERIFIED、source gate 過、action gate 草稿已生成。
FORBIDDEN: 不寫功能程式、不批准自己的 work。
OUTPUT: workspace/evidence/[task]-verifier.md；gate 全過 → 複製到 workspace/approved/[task].md
```

### 2.4 結構範本與記憶維護紀律

**Contract 結構範本（每個 Bot 建立時填入 Purpose 段）**：

```xml
CREATE A BOT CALLED [name].

JOB: [the outcome it owns]
SOURCES: [urls, folders, apps it may trust]
JUDGMENT: [how it decides good / bad / complete]
OUTPUT: [the file it writes and where]
FORBIDDEN: [what it never touches]

It reads from workspace/[in-folder], writes to workspace/[out-folder], and ends every task with workspace/handoffs/[task].md.
Repeat the contract back to me before your first task.
```

**記憶維護紀律（持久化 markdown 紀律，建議放在每個 Bot 的 soul.md 或 memory/identity.md）**：

1. **append-only** 進 `learnings.md` / `decisions.md`；不覆蓋已有紀錄。
2. **保留可讀性**：每個條目為 `YYYY-MM-DD | <事件> | <影響>` 一行。
3. **清理**：每次新任務開始時先過濾 `learnings.md` 中已過期的條目（依觸發條件標記刪除或下沉到 `memory/archive/`）；不得刪除 `identity.md`。
4. **永遠不讓記憶成為事實**：記憶是過去的線索，不是現在的真相；每次使用先重驗證。
5. **轉入外部記憶**：OpenClaw/Hermes 記憶檔轉入時，用 `import` + 手動審查每條，不自動信任。

### 2.5 任務單與交接協議格式（可直接照抄）

**任務單**（`workspace/tasks/[date]-[slug].md`）：

```markdown
# Task: [title]
DATE: YYYY-MM-DD
DEADLINE: [ISO timestamp or relative]
OWNER: [bot name]

## Goal
[一句話：完成後 workspace/approved/ 裡會見到什麼]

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
- Action Gate: external actions → draft in workspace/approvals, wait for OK
```

**交接檔**（`workspace/handoffs/[task].md`，**八欄位**）：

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

> **沒有 HANDOFF.md 就是未完成。**

### 2.6 Harness 強制護欄（權限邊界 + 升級條件）

**權限邊界（寫入 Orca Bot Purpose + 記憶）**：

- `SOURCES` 白名單：明確列出 URL / 資料夾 / App 三類；未列出的一律 STOP。
- `FORBIDDEN` 清單：**不改 main checkout**（除非指派 worktree）；**不 delete**；**不 sign / 不付款**；**不 send 給陌生人**；**不改 workspace 其他 Bot 的資料夾**。
- `Ask for approval` 模式：對外可見 / 發布 / 刪除 / 付款 / 簽署一律切換到 `Needs you`。
- `Who can ask` 預設只有你；需要隊友協作時才加進白名單，且附審查理由。

**升級條件 Escalation Rules（一律不可繞過）**：

| 類別 | 觸發 | 處理方式 |
|---|---|---|
| 金錢 | 訂閱 / 付費 API / 付款 / 重置密碼 | 草稿 → `approvals/` 等人類 OK；**絕不自動執行** |
| 發布 | 貼到 Slack / GitHub / Twitter / 任何公開頻道 | 草稿 → `approvals/` |
| 刪除 | 刪檔 / 刪 branch / 移除資料 | 送人類審批；不可繞過 |
| 簽署 | 合約 / 法律 / 數位簽章 | 不准代簽；草稿 → `approvals/` |
| 對外可見 | 傳給不在白名單的人 / 公開社群 | 草稿 → `approvals/` |
| 安全 / 合併 | 覆寫資料 / 改寫 git history / 繞過測試 | noul > 0.3（merge）或 > 0.5（其餘）→ 人類審批 |
| 自我批改 | Bot 自行決定「自己的工作是好的」 | **禁止**；一律由中立 Verifier Bot 或人類驗證 |

**禁止自我批改三條鐵律**：

1. 任何 Bot 不得寫 `STATUS: complete` 而不經過 Verifier 認證或人類確認。
2. 任何 Bot 不得修改 `ACTION_LOG.md` 歷史（只能 append）。
3. 任何 Bot 不得代替另一個 Bot 的 FORBIDDEN 範圍進行操作。

---

## 3. 自動化排程與端到端運作流程（Worked Examples）

### 3.1 Example A：每日收件 Triage（Inbox Triage）

**觸發**：Gmail connector 或 Orca Scheduled automation（每小時 / 每天凌晨）。

**步驟（完整流程）**：

```
[Trigger] Gmail connector → 未讀信件進來
   ↓
[Router/chief] 每封信：寫 jev request（state = sender/subject/首 800字/ thread 歷史數）
   ↓
[決策/jev] 答三題：
   - team (choice: sales / support / billing / spam)
   - urgency (score 1-5)
   - human_first (noul: '需人類先看到？')
   ↓
[Router/chief] 路由：
   - spam → 歸檔（或退回 inbox 待處理）
   - human_first > 0.3 或 urgency ≥ 4 → workspace/approvals/[id].md（附草稿+原因）
   - 其他 → 交給 support Bot 起草回覆
   ↓
[Verifier/qa-verifier] 確認草稿在 approvals 且 source/evidence 過關
   ↓
[Action Gate] 草稿 → 人類核准 → 草稿寄出（由人類點「approve」後由 support Bot 送出或手動執行）
   ↓
[chief] 9:00 / 17:00 彙報 3 行摘要 + 所有 approvals 到期的提醒
   ↓
[Chief] 靜默為預設（不通知，直到 approvals 有事）
```

**Automations 實際設定範例**：

- Orca Bot 面板 → Automations：`Triage new bugs` 類（hourly）。
- 來源：Gmail connector（每封未讀信件觸發）。
- 結果送哪裡：`Needs you` inbox + Slack #triage 頻道（僅 approval 事件通知）。

**升級 / 交付**：

- 正常：silent（無件進 approvals）。
- 異常：1 件進 approvals → 通知 + 等人類。
- 每天 9:00/17:00 → Chief 發 3 行摘要。

### 3.2 Example B：Code Swarm（Bug Investigation → Fix → Merge）

**觸發**：Linear ticket label `bot:bug-fix` 或 Orca Automation（新 issue / new PR 事件）。

**步驟（完整流程）**：

```
[Trigger] Linear: new issue with label bot:bug-fix (or GitHub: CI failed)
   ↓
[chief/router] 讀 issue，寫 task（workspace/tasks/[date]-bugfix-<id>.md）
   內含：scope / acceptance criteria / non-goals
   ↓
[tech lead = `bug-fix` bot] 拆成 smallest testable unit 數量 ≤ 1 worker/unit
   ↓
[Swarm] 每 unit 啟動 1 個 Claude Code / Codex worker（worktree 隔離）
   ↓
[worker] 只改 scope 內檔案；PR 回 bug-fix Bot
   ↓
[qa-verifier] 檢查：
   - 測試綠燈（從 PR CI 或 worktree run）
   - 沒有超出 scope
   - Evidence Gate：每個 claim 有連結
   ↓
[merge Bot] 取 approved/[task].md：
   - 測試過 + evidence 過 + noul (merge) = 0.3 → merge to target branch
   - 任何覆寫資料 / git history 改寫 → 送人類 → 等 OK
   ↓
[merge Bot] append 到 ACTION_LOG.md + handoff file 給 owner（3 行摘要）
   ↓
[Owner] 看到 PR / Needs you；必要時 review / merge 由人類確認
```

**Automations 實際設定範例**：

- Orca Bot 面板 → Automations → 事件型：「when PR opened / CI failed」。
- `bug-fix` Bot 設定 Connectors：GitHub + Linear + Slack。
- 每日 09:00 例行報告：`/workspace/ACTION_LOG.md` 已 merge 計數 vs blocked。

**升級 / 交付**：PR 永遠不 auto-merge（人類核准），merge Bot 只處理最終合併動作。

### 3.3 Example C：Content Engine（Research → Writer → QA Gate）

**觸發**：Scheduled（每週一 09:00）或手動（Slack mention `@content-lead`）。

**步驟**：

```
[Trigger] 每週一 9:00 → content-lead 啟動
   ↓
[researcher] 收集來源 → workspace/research/[date]-topic.md + evidence/
   ↓
[writer] 讀 research，產草稿 → workspace/drafts/[topic].md
   ↓
[qa-verifier] jev score 三題（clarity/evidence/hook 1-5）
   ↓
[content-lead] 若任一 < 4 → 回 writer 一次，指出最弱分與句子
   ↓
[content-lead] 兩次失敗 → 送 owner 核准
   ↓
[Owner] 審批 → 公開發布（永遠手動）
```

**Automations 實際設定範例**：

- `researcher` Bot：scheduled 每週一（RRULE）；結果送 `workspace/research` + handoff。
- `writer` Bot：事件觸發「handoff 存在」（或手動 @）。
- `qa-verifier` Bot：`workspace/drafts` 有新檔案 → 自動評分。

**升級 / 交付**：

- 每次草稿必檢測 Evidence Gate：任何 claim 沒有 VERIFIED 標籤 → 不准送出。
- 發布永遠不由 Bot 自動執行（手動或由 owner approve）。

### 3.4 排程自動化對照表（Orca Bot 面板設定）

| Bot | 觸發類型 | 頻率 | 結果輸出 | 可暫停? | 誰可以問 |
|---|---|---|---|---|---|
| chief | 手動 + @mention | — | 3 行摘要 + task file | 否（永遠在） | Owner |
| researcher | schedule (weekly) | Weekdays 9:00 | research + evidence | ✅ | Owner |
| writer | handoff / manual | on-demand | draft + handoff | ✅ | Owner + researcher |
| qa-verifier | file event | on-demand | evidence + approved | ✅ | Owner + all |
| merge | handoff / file | on-demand | ACTION_LOG + PR | ✅ | Owner only |
| bug-fix | Linear label / CI | on-event | PR + handoff | ✅ | Owner + GitHub |
| support | Gmail connector | hourly | approvals + queue | ✅ | Owner + team |

---

## 4. 導入檢核表與反模式避坑指南

### 4.1 導入檢核表（步驟順序，依文章順序不可跳）

- [ ] **Step 1：先建 Chief**（不可與 specialist 同時上線）
- [ ] **Step 2：讓所有 Bot 有五欄位 Contract**（填完 FORBIDDEN 後複誦一次）
- [ ] **Step 3：建立 `/workspace` 目錄樹**（research / drafts / evidence / approvals / handoffs / decisions / approved / ACTION_LOG.md）
- [ ] **Step 4：接上 jev decision-first skill**（在每個 Bot 的 soul.md 寫入決策規則）
- [ ] **Step 5：把三閘門寫進每個對外部動作的流程**（source / evidence / action）
- [ ] **Step 6：設定 Merge Bot（或 Chief 作合併，但不寫功能）**
- [ ] **Step 7：設定一人擁有 ACTION_LOG.md**（人類為擁有者；合併流程只 append）
- [ ] **Step 8：靜默預設 + 例外通知**（推送 only on approvals）
- [ ] **Step 9：先 Chief + 1 Specialist，加第二個只在出現排隊時**
- [ ] **Step 10：每週五 16:00 跑 weekly audit**（Prompt 10：read ACTION_LOG + decisions → report decisions-to-jev vs prose、average jev confidence、routines that woke up and found nothing、approvals waited > 4h、bot wrote outside folder → suggest 1 rule to tighten + 1 bot to retire → change nothing without OK）

### 4.2 Token / 成本控管策略

- **決策不要用高價模型**：choice / score / noul 全部交 jev，只把寫作/生成留給 grok-class 模型。引用 jev 的數字原文不改寫。
- **state 精簡**：jev 的 state 維持 < 2,000 tokens（僅事實）；超過即停手補資料。
- **上限硬閘門**：單 Bot 每天觸發 ≤ N 次（建議 50）；單任務 ≤ 1 worker（不得 > unit 數）；不要為 Slack bot/Gmail bot 啟動多 Bot。
- **靜默為預設**：沒事不通知；通知 = 有 approvals / 異常。
- **不要自動化發布**：發布/寄件永遠手動；成本與風險都由 owner 掌控。
- **Weekly audit 節點**：每週五 16:00 讀 `ACTION_LOG.md` 與 `decisions/`，產生報告，建議收緊規則與退役 Bot。

### 4.3 常見錯誤與避坑指南

| 錯誤 | 後果 | 避坑方式 |
|---|---|---|
| 同時建 Chief + Specialist | Chief 沒有被觀察/路由 → 流程崩潰 | 先 Chief 再 Specialist（步驟順序不可倒） |
| 沒寫 FORBIDDEN 欄位 | Bot 會濫用 / 越界 / 自我批改 | 「填不出 FORBIDDEN 就沒懂角色」；寫不出 FORBIDDEN 就先別建 |
| 不寫 HANDOFF.md | 任務未完成但被標完成 | 強制每任務結尾寫檔（八欄位） |
| 沒有三閘門 | Bot 自行決定發布/刪除/付款 | 寫進 every routine + 一律 draft |
| 把決策留在 grok 模型做 | 成本暴增 58x | 一律 decision-first + jev |
| 不看完成度，相信 Bot 摘要 | 假綠燈 | 用 jev noul 對照最新測試輸出判斷完成 |
| 允許 Bot 修改自己的作業 | 自我批改 → 失控 | 中立 Verifier + ACTION_LOG + `Needs you` |
| Agent 超過 unit 數量 | token 浪費 | 1 worker ≤ 1 unit；超過即觸發升級 |
| 電腦關機 / 休眠即沒收到事件 | 任務延遲 / 卡住 | Keep computer awake + 用雲伺服器配對（或手動配對 Pairing 伺服器） |
| 自動化太多太快 | 排隊 / 通知爆炸 | 只加需要處理的瓶頸；靜默為預設 |
| `Who can ask` 全開放 | 無權人接觸敏感資料 | 預設只有 owner；需要隊友時逐一審查加入 |

### 4.4 週期性檢核（每週五 16:00）

```
every friday at 16:00 read workspace/ACTION_LOG.md and workspace/decisions for the week.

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

## 5. 參考來源

- `@irongiantXBT`（Iron Giant）《Your Grok Bot Is Burning Money - Harness Fixes It》（X.com/irongiantXBT/status/2122662343306059780）— 四層架構、六大 Harness 組件、五欄位契約、HANDOFF.md、三閘門、Swarm 鐵律、三則 Worked Examples、Weekly Audit。
- Orca Bots 官方頁面（https://orca.dev/bots）— Orca Bots 定位、Connectors、Automations、Needs-you 審批、Who-can-ask 安全、Worked Examples（Bug Investigation / PR Review / CI Failures / Meeting Prep / Standup / Release Notes / Docs helper）、Templates（24）。
- Orca Bots 文件（https://orca.dev/docs/bots）— 建立流程（New bot）、Purpose 欄、Memory（plain markdown，可轉 OpenClaw/Hermes）、Schedule/Automation 選項（hourly/daily/weekdays/weekly/cron/RRULE）、Who can ask + Ask for approval + Bot security、Workhorse（Worker：Claude Code / Codex in worktree）、Needs you 清單。

---

## 6. 設計決策紀錄（Design Rationale）

- **なぜ Chief 不執行**：路由、判斷、核准需要獨立角色，避免單 Bot 自我批改；路由與決策都很便宜（jev），寫作很貴，把兩者分離是成本與安全的關鍵。
- **Why /workspace over chat**：聊天串的 context 會膨脹並污染，檔案匯流排才能跨 Bot、跨任務存活；沒有 `/workspace`，交接就不可驗證。
- **Why gates + approvals**：所有外部動作（金錢/發布/刪除/簽署/對外可見）都是不可逆風險，必須由人類核准；Harness 提供機制，人類保留對不可逆動作的最終裁決權。
- **Why Swarm 慢慢加**：50 bots 上限只是上限；瓶頸來了才加工；過度擴編 = token 浪費 + 協調複雜；先 Chief + 1 Specialist。
- **Why Verifier is separate**：自我批改是最常見失控的源。中立 Verifier + ACTION_LOG 讓「完成」與「發布」有明確邊界。
- **不加入的事**：Orca 官方未公告的能力（例如 jev SDK 本身的整合方式），本文不臆測；jev 整合以文章提供的 python SDK + JSON 檔案流程為準。

### 6.1 已知限制與待補項目

- jev 整合細節（如 `typesafe_sdk` 型別、閾值、`park_for_approval`/`escalate_to_chief` 的具體實作位置）留給實作時確認；Orca Bots 官方尚未公告 jev 整合方式，本文以文章為準。
- Orca 官方的 Slack connector 機制、Slack App Configuration Token 流程須按官方文件一步步完成；本文件不假裝已完成。
- 多模型策略（Claude Code vs Codex vs Cursor Cloud Agents）由實作時依任務選擇；不為每個 Bot 強制同一個 Agent。
