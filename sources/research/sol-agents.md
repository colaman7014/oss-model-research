# AgenticOS、Craft Anything、Orca Bots 一手資料研究

**查核日期：2026-11-22。** 只採用專案官方網站、文件、原始碼或 GitHub 官方資料；星數與開放議題為查閱當時的快照，開放 issues 不含 PR。提交數量與發版頻率衡量活動，不代表穩定度、安全性或採用率。正文區分主線與已發版的能力；安裝步驟來自文件，本次未實裝。

| 要解決的問題 | 優先看 | 選型關鍵 |
|---|---|---|
| 讓公司共用、發布並治理多個 agent | [AgenticOS](https://vstorm-co.github.io/agenticos/) | 自架工作區、組織權限、知識庫、預算與核准 |
| 根據可追溯的證據研究與重製自有軟體 | [Craft Anything](https://github.com/storytold/craft-anything) | 共用工具引擎、獨立檢查、早期 alpha |
| 從 Slack／GitHub／Linear 交辦工程工作，再進 IDE 接手 | [Orca Bots](https://orca.dev/docs/bots) | 自有 agent 與主機、Git worktree、外部入口依賴 Orca Cloud |

## 1. AgenticOS

### 定位與用途

Vstorm 把 AgenticOS 定位為公司共用的代理人執行與治理層，而非另一套單代理人 SDK。業務團隊在瀏覽器中選模型、寫指令、接知識庫與工具，測試後發佈；同一代理人可由團隊聊天、HTTP API、Slack／Teams 等通訊管道、網站小工具或排程觸發。適合內部政策問答、客服回覆草稿和定期報表：例如以公司手冊回答設備申請問題、附上引用，缺少依據就回報缺漏。若只需要在現有應用內嵌一個 Python 代理人，官方也建議直接使用 Pydantic AI。[README](https://github.com/vstorm-co/agenticos#-what-is-agenticos) · [產品定位](https://vstorm-co.github.io/agenticos/about/#what-it-deliberately-is-not) · [手冊問答教學](https://vstorm-co.github.io/agenticos/howto/first-document-agent/)

### 架構與核心元件

設定是資料，不是可執行程式碼。Builder 編輯 Pydantic 驗證的 `AgentSpec`，引用模型設定檔、能力 ID、知識集合與技能，不內嵌金鑰。發佈凍結一份規格版本；環境指向指定版本，執行紀錄保留實際用到的版本。不同入口共用執行核心與治理規則，而非各自拼裝一套代理人：解析版本與模型、組裝白名單能力、執行並記帳；受支援的工具若需要核准，會持久化暫停狀態，可由另一程序在核准後續跑。API 採 Route → Service → Repository → PostgreSQL 分層。[概念](https://vstorm-co.github.io/agenticos/concepts/) · [`AgentSpec`](https://github.com/vstorm-co/agenticos/blob/v1.87.1/backend/app/agents/spec.py) · [執行器](https://github.com/vstorm-co/agenticos/blob/v1.87.1/backend/app/services/agent_runner.py) · [後端架構](https://vstorm-co.github.io/agenticos/architecture/)

### 技術棧與授權

| 元件（以 `v1.87.1` 原始碼為準） | 職責 |
|---|---|
| `frontend`、`app` | Next.js **16**／React 19／TypeScript 主控台；`app` 是 Python 3.15+、FastAPI、Pydantic v2、SQLAlchemy 與 Pydantic AI／`pydantic-ai-harness` 後端。一般瀏覽器請求多經 Next.js 伺服器端路由，聊天 WebSocket 則直連 API。桌面客戶端以 Tauri 2／Rust 封裝，可連既有工作區。 |
| `db`、`migrate`、`worker`、`redis` | PostgreSQL 16 + pgvector 儲存應用資料、向量與持久化工作佇列；一次性的 `migrate` 執行 Alembic 遷移。獨立 `worker` 從 **PostgreSQL** 領取文件擷取、同步、排程等工作；Compose 名為 `redis` 的服務實際使用 **Valkey 8**，主要負責快取、限流及去重等短期狀態，並非持久化工作佇列。 |
| 選配服務 | `sandboxd` 管理代理人的程式執行容器工作區，需 Docker socket；`browser`／`browser-egress` 提供獨立瀏覽器及出站代理，`artifact-render` 負責頁面渲染，`minio` 提供選配 S3 相容物件儲存。 |

來源：[Compose](https://github.com/vstorm-co/agenticos/blob/v1.87.1/docker-compose.yml) · [後端依賴](https://github.com/vstorm-co/agenticos/blob/v1.87.1/backend/pyproject.toml) · [前端依賴](https://github.com/vstorm-co/agenticos/blob/v1.87.1/frontend/package.json) · [桌面依賴](https://github.com/vstorm-co/agenticos/blob/v1.87.1/desktop/src-tauri/Cargo.toml) · [部署指南](https://vstorm-co.github.io/agenticos/deploy/#why-two-hostnames)。[文件首頁](https://vstorm-co.github.io/agenticos/#stack) 仍寫 Next.js 15；此處採發行標籤內的依賴宣告。核心專案採 [Apache-2.0](https://github.com/vstorm-co/agenticos/blob/v1.87.1/LICENSE)，第三方元件另見[授權清單](https://vstorm-co.github.io/agenticos/licenses/)。

### 成熟度

[倉庫頁讀取](https://github.com/vstorm-co/agenticos) 顯示 620 星；[官方倉庫 API](https://api.github.com/repos/vstorm-co/agenticos) 回傳 **621 星、124 forks**，並確認 `open_issues_count = 43`。拆開官方搜尋是 **[27 個未結 issue](https://api.github.com/search/issues?q=repo%3Avstorm-co%2Fagenticos+is%3Aopen+is%3Aissue&per_page=1)** 與 **[16 個未結 PR](https://api.github.com/search/issues?q=repo%3Avstorm-co%2Fagenticos+is%3Aopen+is%3Apr&per_page=1)**，不是 43 個 issue。2026-11-15 至 11-21 七個完整 UTC 日，[`main` 提交 API](https://api.github.com/repos/vstorm-co/agenticos/commits?sha=main&since=2026-11-15T00%3A00%3A00Z&until=2026-11-21T23%3A59%3A59Z&per_page=100) 有 **46 筆提交、每天至少一筆**；同一窗口 [Releases API](https://api.github.com/repos/vstorm-co/agenticos/releases?per_page=25) 有 **22 個正式發行**，從 `v1.75.0` 到最新正式版 [`v1.87.1`](https://api.github.com/repos/vstorm-co/agenticos/releases/latest)（11-21），最新發行附 macOS／Windows／Linux 桌面安裝檔。這顯示近期維護活躍，不代表長期會維持同一頻率或升級沒有風險：[`v1.87.1` 發行說明](https://github.com/vstorm-co/agenticos/releases/tag/v1.87.1) 宣布改為每日一次手動整批發行、緊急修復例外；[`v1.87.0`](https://github.com/vstorm-co/agenticos/releases/tag/v1.87.0) 的 Matrix 遷移就是須協調 API 與 worker 的破壞性變更。開放議題也有功能提案，例如 [#3216](https://github.com/vstorm-co/agenticos/issues/3216) 希望用同一專案視圖組織既有的 agents 和 workflows；不能把開放議題數當成已確認缺陷數。

### 安裝與使用

本機準備 Docker + Compose 2.24 以上、可用的模型供應商憑證；Windows 請在啟用 Docker Desktop 整合的 WSL2 內執行，官方主機參考規格為 4 vCPU／8 GB RAM。依[安裝指南](https://vstorm-co.github.io/agenticos/install/#one-command)取得[官方安裝腳本](https://github.com/vstorm-co/agenticos/blob/main/scripts/quickstart.sh)，下載後先審閱，再執行；不必另行 clone 或手動 bootstrap：

```bash
curl -fsSLo agenticos-quickstart.sh https://raw.githubusercontent.com/vstorm-co/agenticos/main/scripts/quickstart.sh
# 審閱上一步下載的腳本後再執行
bash agenticos-quickstart.sh
```

依提示輸入供應商與金鑰、登入資料與組織名稱；腳本下載發行版 Compose、拉映像、遷移資料庫並建立可執行的初始代理人。打開 [localhost:3000](http://localhost:3000)，用剛設定的帳號登入，在 Chat 測試回覆。若要試 RAG，依[實作教學](https://vstorm-co.github.io/agenticos/howto/first-document-agent/)在 **Knowledge → Collections** 另設 embedding 模型與憑證或本地端點（僅有聊天模型不夠），上傳測試手冊，將集合綁到代理人的 Toolbox，發佈後以可核對的問題驗證引用與「找不到」的處理。若已有公司工作區，直接用瀏覽器或[桌面客戶端](https://vstorm-co.github.io/agenticos/desktop/)登入即可，不必安裝 Docker；正式部署則依[部署指南](https://vstorm-co.github.io/agenticos/deploy/)鎖定相符的映像與 Compose 版本、配置 HTTPS 並備份資料庫與 Vault 金鑰。[Helm 路徑](https://vstorm-co.github.io/agenticos/kubernetes/) 要另備 PostgreSQL／pgvector、Redis／Valkey 及 S3；基礎 chart 不附 sandbox、瀏覽器或渲染服務。

### 優缺點與可借鏡設計

- **優點：**把商務使用者可維護的設定，和工程團隊可審查的治理接在一起：可按代理人／部門／組織控管預算、依能力設定工具核准、檢閱執行與稽核紀錄；支援雲端或本地模型，以及雙向 MCP（代理人可接外部工具，外部 MCP 客戶端也可依授權使用平台能力）。官方 README 所稱 **4,700+** 是 MCP 目錄規模，不是內建、已配置或逐一驗證的整合；遠端連線仍需配置、驗證與限制工具清單。[治理](https://vstorm-co.github.io/agenticos/governance/) · [模型設定](https://vstorm-co.github.io/agenticos/models/) · [MCP](https://vstorm-co.github.io/agenticos/mcp/) · [README](https://github.com/vstorm-co/agenticos)

- **限制：** 自架不等於離線，模型、解析、embedding、工具、通訊管道或追蹤仍可能傳資料到外部，部署診斷預設開啟；Vault 加密的是憑證，不是聊天內容或向量。預算在模型呼叫前用已記帳金額檢查，不保證零超額；核准只覆蓋支援且已設定的工具，集合授權不自動繼承來源文件的全部 ACL。維運、備份與升級由部署者負責；以上為官方文件與原始碼交叉查核，未實機驗證。[資料流與加密](https://vstorm-co.github.io/agenticos/security/) · [導入與營運](https://vstorm-co.github.io/agenticos/rollout/#boundaries-to-verify)
- **可借鑑：** 以穩定能力 ID 搭配型別化設定，讓同一 schema 支援 Builder 表單與發佈驗證；規格可匯出 YAML、納入 Git 審查，但憑證與環境資源留在部署端。再把草稿、不可變發行版本、部署指標及執行紀錄分開，讓跨入口治理、分階段上線與回滾都有明確邊界。另一個可移植的做法是模型呼叫前先提交執行紀錄，避免長時間占用資料庫交易；結束時無論成敗都再提交結果與成本。[能力註冊原始碼](https://github.com/vstorm-co/agenticos/blob/v1.87.1/backend/app/agents/capabilities/_registry.py) · [設計筆記](https://github.com/vstorm-co/agenticos/blob/v1.87.1/docs/about/design.md) · [執行交易邊界](https://vstorm-co.github.io/agenticos/architecture/#the-run-paths-two-commits)

## 2. Craft Anything

### 定位與用途

ArtCraft 的本機軟體研究與重製工作台：在自有或獲授權的網站、App、遊戲上，先收集證據，再讓 coding agent 依需求建立新專案，最後比較產物與原樣。Simple 介面把流程做成 **Study → Build → Check → Ready**；Advanced 讓使用者直接查原始證據、工具結果與未確認項目。只檢視不必啟用 AI；產生專案才需要 builder。[官方 README：流程與模式](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/README.md#how-it-works)

### 架構與核心元件

- **共用引擎**：`formats`／`disasm`／`js` 處理格式與解析，`analysis` 產生證據，`platform` 管理本機程序與檔案，`engines` 包裝選用的外部引擎。`engine` 管 session、專案、同意與 `ToolSpec` 註冊表；`ai` 負責 builder adapter 與重製迴圈。`ToolSpec` 一次定義參數 schema 與副作用，由 GUI、CLI、MCP 共用。[模組分層與擴充契約](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/docs/extending.md#workspace-map)
- **證據與驗證**：`Evidence` 保留信心、覆蓋程度、限制與結果，大結果可先取摘要再分頁。`CheckResult` 用欄位區分通過、相似度與未量測項目；網站可比對三種視窗寬度，App／遊戲的行為比對仍不完整。`craft.json`、`capture/`、`app/`、`checks/`、`investigation.cany`、`inbox/` 分開保存需求、原樣觀測、產物、檢查、證據與待回答問題。[證據型別原始碼](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/crates/evidence/src/lib.rs) · [擴充文件](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/docs/extending.md) · [README：Get started／Status](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/README.md#get-started)
- **存取模式**：預設 Clean room 以可見畫面、文字及版面等外部觀測為輸入；Deep 則可用專用解析工具檢視內部。前者是產品工具層的政策，**不是 OS 沙箱**；外部 coding agent 的原生權限和工具仍由該 agent 控制。Clean room 也不是著作權或素材使用授權。[README：Clean room or Deep](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/README.md#clean-room-or-deep)

### 技術棧與授權

Rust 2024 edition、Rust **1.97+**；桌面 `egui`／`eframe`，Web 版是部分功能的 WebAssembly 檢視器，不等於桌面重製工具。`serde`／`schemars` 用於資料與 schema，JavaScript 解析使用 Oxc；外部工具如 Ghidra 為選用程序。Claude Code 是官方文件中最完整的 builder 路徑；部分 agent 走 ACP（Agent Client Protocol），MCP 用於工具暴露與擴充，兩者不是同一層。對 Codex，README 籠統稱未驗證；專項文件記錄了 macOS 上真實帳號的 session 續接測試，**未驗證完整重製流程**。[Cargo.toml](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/Cargo.toml) · [README：AI](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/README.md#ai) · [Codex 驗證範圍](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/docs/codex.md#continuing-a-codex-session)

程式碼可擇 **[MIT](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/LICENSE-MIT) 或 [Apache-2.0](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/LICENSE-APACHE)**；GitHub API 僅識別 Apache-2.0，不代表失去 MIT 選項。另看 [第三方素材標示](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/ATTRIBUTION.md) 與 [ArtCraft 商標條款](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/docs/brand/LICENSE-brand.txt)；品牌不在雙授權內。

### 成熟度

- **40,103 stars；232 個開放 issues**；repo API 的 `open_issues_count` 為 454（含開放 PR）。尚開放的例子包括 Hermes backend 無法完成一輪 [#1692](https://github.com/storytold/craft-anything/issues/1692) 與 Anthropic API 400 [#2203](https://github.com/storytold/craft-anything/issues/2203)；屬個案回報，不等於所有環境都重現。[GitHub repo API](https://api.github.com/repos/storytold/craft-anything) · [開放 issues 查詢](https://api.github.com/search/issues?q=repo%3Astorytold%2Fcraft-anything+is%3Aissue+is%3Aopen&per_page=1)
- **更新很密集，發版與主線有落差**：11/15–11/21 UTC 主線 API 共 612 筆提交（每頁 100 筆，第 7 頁 12 筆），最新可見提交在 11/21。公開版自 10/31 起共七版，最新 [v0.6.1](https://github.com/storytold/craft-anything/releases/tag/v0.6.1) 發布於 11/12。GitHub 沒勾 prerelease，但專案 README 明確自列 **early alpha**。主線已合入的能力不能一律視為已隨安裝包發佈。[主線提交 API](https://api.github.com/repos/storytold/craft-anything/commits?sha=main&since=2026-11-15T00%3A00%3A00Z&until=2026-11-21T23%3A59%3A59Z&per_page=100) · [發版 API](https://api.github.com/repos/storytold/craft-anything/releases?per_page=10) · [官方狀態](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/README.md#status)

### 安裝與使用

1. 由 [Releases](https://github.com/storytold/craft-anything/releases/latest) 下載對應 macOS、Windows、Linux 或 FreeBSD 的組件；macOS 提供 Intel／Apple Silicon 通用 DMG。若從原始碼安裝，clone 後執行 `cargo run --release -p craft-anything` 啟動桌面，或 `cargo install --path apps/craft-anything-cli` 安裝 CLI，接著執行 `craft-anything-cli doctor` 查缺少的 agent 或引擎。Debian／Ubuntu 的桌面編譯另須 README 列出的系統開發套件。[官方安裝指引](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/README.md#get-started)
2. 要建立專案，先依 [Claude Code 整合文件](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/docs/claude-code.md) 安裝並登入自己的 `claude`。在 Simple 選網站／App／遊戲，指定自有或獲授權的素材及需求，維持預設 Clean room，啟動後處理必要的詢問／核准，從 Check 檢視差異再修正。純本機無既有目標的 CLI 範例：`craft-anything-cli rebuild - "A snake game in Rust" --rounds 1`。其他客戶端可透過 `craft-anything-cli mcp` 使用同一工具層。[README：操作與 CLI](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/README.md#built-for-agents)

### 優缺點與可借鏡設計

- **優點**：先保存證據、再做產物，失敗時可定位到某次比對或一項未量測行為；檢視不綁模型，GUI、CLI 和 MCP 不必各實作一套流程。[證據型別](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/crates/evidence/src/lib.rs) · [擴充文件](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/docs/extending.md)
- **缺點**：網站版面相似不等於行為等價；App／遊戲的驗證和不同 builder 的驗證程度不一。Agent／套件安裝可能在本機執行程式；第三方安裝依賴不能視同受信任。Linux Flatpak 無法啟動主機瀏覽器，不適合需要該能力的網站研究。[README：Status 與套件差異](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/README.md#status) · [Roadmap](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/docs/ROADMAP.md)
- **可借鏡**：把觀測、推論、未量測與驗收結果設成不同資料欄位；把 `TargetKind`、`Check` 與 `AgentAdapter` 做成可替換註冊項，讓同一流程接多種目標與 builder。用同一份工具 schema 描述副作用並在共用執行層貫徹政策，而不是只靠 UI 隱藏按鈕；若需要隔離，再加獨立的 OS／執行環境邊界。[擴充契約](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/docs/extending.md) · [Clean room 限制](https://github.com/storytold/craft-anything/blob/e64d7cb73d7f39323b7040a984e0f9b3f7981146/README.md#clean-room-or-deep)

## 3. Orca Bots

### 定位與用途

Bots 是 [Orca Agent IDE](https://github.com/stablyai/orca) 的內建功能，不是獨立聊天產品或託管 GPU／模型服務。每個 bot 有固定的主機、預設 agent、職責、記憶和自動化；人可以從 Orca 或手機發出指令，也可把 Slack 討論、Linear 工單或 GitHub PR 交給它。適合做議題分流、每日摘要、會前整理、PR 審查準備及 CI 失敗分類。程式修改可交給獨立 Git worktree 裡的 worker，再由人打開同一份工作區，用編輯器、終端機、瀏覽器或 diff／PR 介面接手。「從 Slack 問、收到測試通過的 PR」是[產品頁](https://orca.dev/bots)展示的流程，不是測試、修復或交付成功的保證；[快速入門](https://orca.dev/docs/bots)解釋實際的建立、排程和交接方式。

### 架構、核心元件、技術棧與授權

- **Bot 是主機上的持久工作區，不只是一次 prompt。** [BotController](https://github.com/stablyai/orca/blob/v1.4.268/src/main/bots/bot-controller.ts) 為每個 bot 建立專屬 folder workspace；[bot-home.ts](https://github.com/stablyai/orca/blob/v1.4.268/src/main/bots/bot-home.ts) 把角色及記憶放在 `SOUL.md`、`MEMORY.md`、`memory/`，另有 Orca 生成的啟動設定，勿把整個資料夾一概視為可任意手改。聊天歷史由主機的 Orca 儲存；[結構化會話接線](https://github.com/stablyai/orca/blob/v1.4.268/src/main/bots/bot-structured-session-wiring.ts)在啟動時組合 bot 指令、skills、專用工具與回合脈絡。原始碼還用本機 [SQLite 記錄 bot items](https://github.com/stablyai/orca/blob/v1.4.268/src/main/bots/bot-items-store.ts)及[外部討論串與 worker 的對應](https://github.com/stablyai/orca/blob/v1.4.268/src/main/bots/bot-work-store.ts)，後者不複製 worker 的狀態，狀態由 orchestration 即時提供。
- **協調者／執行者分工。** [Bots 文件](https://orca.dev/docs/bots)描述 Claude Code／Codex worker 在新 worktree 裡工作，變更不寫到使用者原本的 checkout，PR 回到 bot，等待決定或核准的工作集中到 **Needs you**。[Orca 通用編排](https://orca.dev/docs/cli/orchestration)把 Run（命名空間／收件匣）、Task（規格與相依性）、Dispatch（單一嘗試、回報權威）、worker 和 decision gate 明確拆開；[Bot CLI 參考](https://github.com/stablyai/orca/blob/v1.4.268/skill-guides/orca-cli/references/bots.md)另有把 worker 交給已配對伺服器的路徑。Git worktree 隔離的是 checkout／分支，**不是**主機權限沙箱。見 [Worktrees](https://orca.dev/docs/model/worktrees)及 [Bot security](https://orca.dev/docs/bots/security)。
- **技術棧。** [桌面套件清單](https://github.com/stablyai/orca/blob/v1.4.268/package.json)顯示 TypeScript／Node.js 24、pnpm、Electron／electron-vite、React、Zustand、Monaco、xterm 與 node-pty；無介面主機的 `orca serve` 通常用 Node 版 `orcad`，部分情況用 Electron 伺服器，詳見 [Remote Orca Servers](https://orca.dev/docs/remote-servers)。[手機套件](https://github.com/stablyai/orca/blob/v1.4.268/mobile/package.json)用 Expo／React Native。公開 [Relay README](https://github.com/stablyai/orca/blob/v1.4.268/cloud/README.md)與[套件清單](https://github.com/stablyai/orca/blob/v1.4.268/cloud/apps/relay/package.json)顯示 Node／Hono／WebSocket，雲端資料層使用 PostgreSQL、本機測試可用 SQLite；這是可查證的 Relay／push 技術，**不能**據此推定託管 connector 後端的實作。
- **使用者擁有執行主機，並非所有資料都不出主機。** Bot 跑在選定的桌面或使用者／團隊控制的已配對 Orca Server 上，agent 用該主機的登入，消耗既有方案額度；agent 讀到的脈絡仍可送往選用的模型供應商。手機是[配對控制端](https://orca.dev/docs/mobile)，不是 bot 執行主機。Orca IDE 另有 SSH worktree 和實驗性逐工作區 VM（用自己的雲帳戶）；這些[通用運行模式](https://orca.dev/docs/ways-to-run)不等於 bot 本體可直接部署在任一 SSH target／WSL／短命 VM，bot 主機應按 [Bots 安全文件](https://orca.dev/docs/bots/security#where-a-bot-runs-and-where-its-data-stays)與實際 host picker 判斷。
- **Orca Cloud 遞送事件，不租機跑 agent。** Slack、GitHub、Linear、webhook 走 Orca Cloud；使用者主機[發起外連輪詢](https://github.com/stablyai/orca/blob/v1.4.268/src/main/connector-cloud/connector-poll-client.ts)，不必為收事件公開入站埠。主機離線時，**有人提出的請求**最多等一天，不代表所有事件都會補跑；近期討論脈絡、未交付請求等文字可能暫留，webhook body 最多保留 7 天，Slack workspace 設定 token 也會加密保存於雲端。Google 用自己建立的 Google Cloud app，登入保留在主機，Gmail／Calendar 在主機約每分鐘檢查，直接連 Google。手機的 Orca Relay 是另一條配對通道。見 [安全](https://orca.dev/docs/bots/security)、[連接器](https://orca.dev/docs/bots/connectors)、[遙測與託管功能的區分](https://orca.dev/docs/telemetry)。
- **授權邊界。** [根目錄 LICENSE](https://github.com/stablyai/orca/blob/v1.4.268/LICENSE) 是 MIT（Lovecast Inc.；再散布須保留聲明）；[Cloud README](https://github.com/stablyai/orca/blob/v1.4.268/cloud/README.md)明載公開 Relay／push 原始碼亦適用 MIT，但託管 connector 只公開 wire contract／客戶端，不在公版 repo 內；正式環境部署設定亦在私有 repo。可自架執行主機，不等於只靠此 repo 就能完整重建 Orca Cloud 的 Slack／GitHub／Linear／webhook 服務。

### 可用執行器與觸發器：以版本與實際可用性為準

**Agent。** 最新查得正式版 [`v1.4.268`](https://github.com/stablyai/orca/releases/tag/v1.4.268) 的[原始碼白名單](https://github.com/stablyai/orca/blob/v1.4.268/src/shared/bot-types.ts#L15-L31)列出 Claude、Codex、Grok、OpenCode（含 2.x）、OMP、Pi、Antigravity、Cursor、Hermes、GitHub Copilot；Kimi 當時明確暫不開放。[已固定主分支快照](https://github.com/stablyai/orca/blob/e2d67466da4a57e97dc4180d1ba33984faf59e26/src/shared/bot-types.ts#L15-L40)另列 Kimi、Kiro、Auggie、Goose、Kilo、MiMo Code、Gemini、Droid、Qwen Code，不能當作已發行。實際選單再按[主機安裝與原生 Chat 支援](https://github.com/stablyai/orca/blob/v1.4.268/src/shared/bots/bot-agent-choices.ts)篩選；Orca 終端能啟動任意 CLI，不代表該 CLI 可當 bot 的執行器，第二個 agent 也不必具備和 Claude／Codex 一樣的工具、權限模式或工作交接能力。OpenClaw [可匯入](https://orca.dev/docs/bots/import)，也可在 [Orca 終端啟動](https://orca.dev/docs/agents/supported)，但白名單不含 OpenClaw；原生 bot 執行器仍是[功能請求](https://github.com/stablyai/orca/issues/46437)。

| 入口 | 驗證到的能力 |
|---|---|
| Orca／手機、排程 | Orca 聊天或 `@` bot；配對後手機可發問、回覆或核准。排程支援每小時、每日、平日、每週、cron、RRULE；模板排程初始關閉。來源：[快速入門](https://orca.dev/docs/bots)、[排程文件](https://orca.dev/docs/cli/automations)、[手機文件](https://orca.dev/docs/mobile)。 |
| Slack、Linear、GitHub | Slack 每個 bot 有自己的 App，可被 `@`／DM；事件包含提及、訊息、反應。Linear 可用 `@Orca <handle>` 或 `bot:<handle>` 標籤，另支援指派、新議題、移動等事件。GitHub 可在 issue／PR 提及，也可按新 PR、審查請求、CI 結果等觸發；部分擁有者自己造成的事件有防自我觸發規則。來源：[連接器文件](https://orca.dev/docs/bots/connectors)、[正式版事件目錄](https://github.com/stablyai/orca/blob/v1.4.268/src/shared/automation-event-triggers.ts)。 |
| Gmail、Calendar、Webhook | 新郵件／行事曆活動將開始可啟動工作；Drive、Docs、Sheets 是可操作工具，不是文件列出的原生事件來源。Webhook 可接其他工具的請求，可設簽章；Composio 支援的部分應用事件可經 webhook 接入，不等於所有工具都有原生事件。來源：[連接器](https://orca.dev/docs/bots/connectors)、[Composio 原始庫指南](https://github.com/stablyai/orca/blob/v1.4.268/skill-guides/orca-cli/references/composio.md)。 |
| 其他工具 | [產品頁](https://orca.dev/bots)的 Notion、Sentry、Vercel 等屬可操作的工具生態，不和 Slack 等直接叫用入口等價；如 Notion／Sentry 在正式版 [Composio 目錄](https://github.com/stablyai/orca/blob/v1.4.268/src/shared/composio/composio-curated-apps.ts)，也能另接 MCP。Composio 需自帶 key，第三方 app 登入由 Composio 持有。 |

### 安裝與使用

1. 從[官方下載](https://orca.dev/download)裝最新桌面版（macOS Apple Silicon／Intel、Windows 10／11 x64、Linux AppImage）；macOS 也可 `brew install --cask stablyai/orca/orca`。在**實際主機**安裝並登入 agent，處理 Git 專案也要備好 repo、Git 和所需登入。要長時間接單，可用已配對的常開 Orca Server（桌面分享或 headless `orca serve`），不是只安裝手機 App。見[遠端主機文件](https://orca.dev/docs/remote-servers)。
2. 在側欄 **Bots → + → New bot**，選名稱、用途、主機、agent，按 **Create bot**。先用一個不修改資料的任務驗證輸出，例如「列出今天需要人審閱的 PR」。可訂平日摘要排程；模板的排程初始暫停，首次對話才確認專案／頻道。基本聊天、排程和 Google 不需登入 Orca；Slack／GitHub／Linear 需要登入 Orca，並可能需要 workspace／組織管理員授權。見[快速入門](https://orca.dev/docs/bots)及[連接器文件](https://orca.dev/docs/bots/connectors)。
3. 在 **Who can ask** 維持只有自己，從最少連接器開始；需要核准就選支援的 agent 搭配 **Ask for approval**。先用 Orca 觀察 **Needs you**、run history 和 worktree diff，再決定是否加入其他人或開啟事件自動化。OpenClaw、Hermes（[來源程式](https://github.com/stablyai/orca/blob/v1.4.268/src/main/bots/bot-import-sources.ts)亦列 OpenBot）可匯入角色、記憶、部分能力與排程；舊聊天、模型設定與登入不搬，排程預設暫停，整合須重新接。見[安全](https://orca.dev/docs/bots/security)及[匯入文件](https://orca.dev/docs/bots/import)。

### 成熟度

- **整個 Orca repo 的快照，不是 Bots 專屬數據。** 2026-11-22 查詢所見的 [GitHub repo API](https://api.github.com/repos/stablyai/orca) 快照（UTC 11/21，最後 push 17:36）為 131,770 stars、8,389 forks；repo 建於 2026-03-17。`open_issues_count` 顯示 9,013，該欄位不是純 issue；GitHub [純 open issue 搜尋](https://api.github.com/search/issues?q=repo%3Astablyai%2Forca+is%3Aopen+is%3Aissue&per_page=1)約 5,099 筆、[純 open PR 搜尋](https://api.github.com/search/issues?q=repo%3Astablyai%2Forca+is%3Aopen+is%3Apr&per_page=1)約 550–551 筆。兩類搜尋與 repo 中繼欄位無法對帳，不假定原因或用減法補造數字。沒有查到 Bots 專屬 stars、forks、獨立發布序列或完整議題計數；[標題含 `bot` 的 open issue 搜尋](https://api.github.com/search/issues?q=repo%3Astablyai%2Forca+is%3Aissue+is%3Aopen+bot+in%3Atitle&per_page=5)回傳 82 筆，只是粗略線索，不是分類總量。
- **更新頻繁，但 Bots 仍是 Beta。** UTC 2026-11-15 至 11-21（可見快照到 11/21 約 17:38），[main 提交 API](https://api.github.com/repos/stablyai/orca/commits?sha=main&since=2026-11-15T00%3A00%3A00Z&until=2026-11-21T23%3A59%3A59Z&per_page=1) 的分頁最後一頁為 2,085，其中[以 `src/main/bots` 路徑篩選](https://api.github.com/repos/stablyai/orca/commits?sha=main&since=2026-11-15T00%3A00%3A00Z&until=2026-11-21T23%3A59%3A59Z&per_page=1&path=src%2Fmain%2Fbots)為 119（僅該路徑，不代表所有 Bots 相關變更）；[Releases API](https://api.github.com/repos/stablyai/orca/releases?per_page=25)在同一窗口列出 8 個非預發行的桌面 `v*` 版本，最新 [`v1.4.268`](https://github.com/stablyai/orca/releases/tag/v1.4.268) 發布於 11/21 03:50 UTC。主分支快照的 [`package.json`](https://github.com/stablyai/orca/blob/e2d67466da4a57e97dc4180d1ba33984faf59e26/package.json)仍寫 `1.4.214`，不拿它判斷安裝版本；官方下載頁的 Android `0.0.67` 也和 GitHub `0.0.68` **預發行**屬不同口徑。正式版發行說明明列 **Orca Bots (Beta)**，把跨主機搬遷、更多連接器及繁重負載下的停滯修正列為接下來的工作；另有一筆 Windows 正式版 [PR 重複留言的使用者回報](https://github.com/stablyai/orca/issues/46413)，不能據此推論普遍故障率。
### 優缺點

- **優點：** 沿用既有 agent 帳號與工具，使用者可掌握部署位置；Markdown 記憶可查看和編修，程式產物以既有的 Git 分支／PR 交付，人在同一工作區接手，不必從訊息串重建脈絡。[安全文件](https://orca.dev/docs/bots/security)說明可檢視的聊天與執行歷史，[Worktrees](https://orca.dev/docs/model/worktrees)列出交付生命週期。這不是零成本：模型方案額度、常開主機及第三方整合仍由使用者負擔或受其限制。
- **缺點：** bot 繼承擁有者的檔案、命令和服務權限；預設新聊天為 **Full access**（未更改設定時），部分 agent 不提供核准。GitHub／Linear 在原討論串可由 Orca App 回覆，其他操作可能用擁有者身分；**Who can ask** 只限制直接請求，不等同事件規則或 webhook 的存取控制。對「只起草郵件」等要求，一些是給模型的指令，並非強制限制；外部文字可能影響代理判斷。Google／Composio 憑證在無 keychain 的主機可能只是權限 `0600` 的未加密檔案；worktree 不補這些安全邊界。見[權限、資料及憑證說明](https://orca.dev/docs/bots/security)。此節僅用官方文件、原始碼及 GitHub 資料核對，未實際安裝或驗證服務可用性。

### 可借鏡的設計

1. **交接的是工作區，不只是對話。** 讓入口事件、bot 會話、worker 嘗試、worktree／PR 都有可回查連結；需人決定時把問題送到明確的佇列，完成後仍能開啟同一份 diff。具體借鑑：[Bot work store](https://github.com/stablyai/orca/blob/v1.4.268/src/main/bots/bot-work-store.ts)僅保存關聯，執行狀態由 [Dispatch／編排層](https://orca.dev/docs/cli/orchestration)持有，避免雙重狀態來源。
2. **分開人格、可編輯記憶、結構化紀錄與秘密。** 讓 `SOUL.md`、`MEMORY.md` 可審查，用結構化紀錄追查工作，把憑證交給系統管理；匯入先預覽、略過登入、排程先停。這比搬整個 agent home 更容易確認到底移了什麼。參考[主機檔案實作](https://github.com/stablyai/orca/blob/v1.4.268/src/main/bots/bot-home.ts)、[安全](https://orca.dev/docs/bots/security)、[匯入](https://orca.dev/docs/bots/import)。
3. **把外部事件配送與本地權限分開。** 雲端負責接收／排隊，執行主機負責規則與執行；把直接叫用、訂閱事件、工具授權分開管理。實作上，[connector-triggers](https://github.com/stablyai/orca/blob/v1.4.268/src/main/connector-cloud/connector-triggers.ts)會用主機現存規則核對送達事件，Google 規則不送上雲；[事件模型](https://github.com/stablyai/orca/blob/v1.4.268/src/shared/automation-event-triggers.ts)記錄來源鍵及同一討論串的合併事件。這些是可借鑑的去重與稽核基礎，不是外部副作用永不重複的承諾。
