# OpenBot repo 研究

研究日期：2026-12-01。範圍：[CopilotKit/OpenBot](https://github.com/CopilotKit/OpenBot)，固定修訂 [`99b2618f5711`](https://github.com/CopilotKit/OpenBot/tree/99b2618f5711f7eb162814aa51b6686826bd40d5)；當時最新正式版為 [v1.2.3](https://github.com/CopilotKit/OpenBot/releases/tag/v1.2.3)，2026-11-29 發布。下文的 main 原始碼／文件不等於該 release 的已發布行為。

## 結論先講

**OpenBot 是帶有電腦操作、工具權限、審批與稽核的 AI 工作空間，不只是聊天 UI，也不是新的模型。** 它把不同 agent framework、模型和 MCP 工具放到同一個 Bot／對話／管理介面。值得研究的是「agent 工作環境與治理」的整合，而不是模型推論優化。[產品模型][primitives] · [架構][architecture]

但要分清三件事：

1. **這份 repo 的應用範本採 MIT；不代表整套必要依賴都採 MIT。** CopilotKit Intelligence 另行授權，負責持久對話、記憶、Learning 等。[授權說明][license-readme] · [MIT][mit]
2. **固定修訂沒有 `server/`、`agent-computer/`、`supervisor/` 的實作來源。** Compose 直接拉官方 OpenBot／supervisor 映像，CI 也只解析既有 backend 映像的 digest，不在此建置它們。不能把這份 checkout 當成可從零自行重建整套後端的完整來源；本研究也未核實那些映像的完整原始碼取得方式或授權。[Compose][compose] · [映像發布][images] · [部署說明][deployment]
   **固定 source SHA 仍未固定 backend binary：**此修訂的 `backend-images.env` 是 moving tag `main`，start 每次嘗試 pull。可重現部署要另外固定 release／image digest。[映像選擇][backend-tag]
3. **「可本機部署」不等於「不需帳號、授權或永久斷網」。** 一般免費本機 Intelligence 流程需 CopilotKit 帳號，local license 30 天並需續期；官方另提供商業離線／air-gapped 方案。雲端模型、連接的 app 仍各自有出站資料流。[本機 Intelligence][local-license] · [價格與服務條款說明][pricing]

## 1. 它解決什麼問題

Bot 不只是一段 system prompt，而是有工作設定、記憶、技能、授權工具與電腦環境的持久角色。產品把功能收斂成八個面向：Conversations、Routines、Memory、Skills、Apps、Computer、Approvals、Activity。[產品模型][primitives]

**版本／edition 不能混讀：**此修訂的架構文件明說 personal edition 沒有 Memory 的畫面、路由、工具或 sources；team edition 才有，且沒 Intelligence memory entitlement 或服務暫不可用時，可退回 OpenBot 自有 tables，再 mirror／backfill。首頁的八項產品模型不表示每個 edition 都提供全部能力。[Memory 邊界][memory-boundary]

具體用途包括：讀文件並引用來源、排程整理報告、透過 app／MCP 操作 SaaS、在 Chromium 裡處理沒有 API 的流程、執行 shell 和處理檔案。使用者可看畫面與 terminal、接手登入／2FA，或回答審批；不應把它當成可無人監督任意處理敏感操作的保證。[工作流程][primitives] · [架構與接手][architecture]

**[判斷] 適合：**想把多個 agent 接成有持久對話、可視化電腦與管理介面的內部工作平台。**不適合直接假設：**它是輕量、零外部授權、全部後端都可在這個 repo 修改的自主 agent framework。

## 2. 架構與資料流

以下為文件描述、並由公開 client／Compose 部分核對的結構；後端內部並非全部可由這份原始碼驗證。

```mermaid
flowchart TD
    UI[Web / Desktop / Mobile] --> API[OpenBot API 與 CopilotKit runtime]
    API --> PG[(PostgreSQL：設定、權限、稽核、工作佇列)]
    API --> INT[CopilotKit Intelligence：對話、記憶、Learning]
    API --> BOT[內建 Bot 或外部 AG-UI agent]
    BOT --> TOOLS[OpenBot 提供的工具呼叫]
    TOOLS --> GATE[Server：授權、政策、審批、稽核]
    GATE --> COMPUTER[Computer：Chromium / Shell / Files]
    GATE --> MCP[MCP 與 App connectors]
    INT --> STREAM[Realtime gateway]
    STREAM --> UI
```

- **UI → runtime：**`app/src/lib/copilot/provider.tsx` 掛 `CopilotKitProvider`，呼叫 `/api/copilotkit`，攜帶 session cookie 與組織 header；Intelligence key／license 不放瀏覽器。工具涵蓋 computer、互動元件、skills 和 Bot 協作。[Provider 原始碼][provider]
- **公開 engine 可追到工具 continuation：**`agent-langgraph-ts/src/server.ts` 驗 `MANAGED_AGENT_TOKEN`、AG-UI input，透過 SSE 執行 `runAgent`；`run.ts` 把 caller 提供的 tool calls 留作 `pendingToolCallIds`，由 caller 回答後下輪繼續，只有自身的結果回讀工具在 engine 執行。[HTTP 入口][engine-server] · [AG-UI 往返實作][engine-run]
- **預設 Bot engine 文件有落差：**README 的 BYO 段仍說無 endpoint 時 managed → built-in；較具體的 configuration 與 Compose 則說新 Bot 預設需要 TypeScript LangGraph engine，找不到就拒絕，不自動 fallback。Claude／ChatGPT plan 用各自 engine；`OPENBOT_DEFAULT_BOT_ENGINE=built-in` 才明確選回 built-in。接手開發應以實際部署設定與 image 行為驗證，不只照抄 README。[目前分流契約][engine-config] · [Compose][compose]
- **UI → REST：**OpenAPI 3.1 定義在 `api/openapi/`，bundle 為 `api/openapi.yaml`；Orval 產生 TanStack Query client、types、Zod 與 MSW handlers。請求再經 `apiRequest`／`clientRequest`。主要路徑為 `/api/v2/organizations/{organizationId}/...`，寫入使用 `Idempotency-Key`，列表採 cursor 分頁。[API 契約][api] · [生成設定][orval] · [請求層][request]
- **Computer 工具不是直接打 Chromium：**公開 client 的 `callComputer` 將 navigate／click 等呼叫映射到 generated API，帶 Bot、組織與必要的 step 資訊。文件描述 server 再做 target resolution、policy decision、audit，允許後才執行。[Computer client][computer-call] · [架構][architecture]
- **對話持久化與即時串流：**文件把 durable threads／memory 放在 Intelligence；本地 PostgreSQL 放產品設定、credentials、policy、audit、channels 與 work queue。API 的 WebSocket 契約另見 `api/asyncapi.yaml`。[架構][architecture] · [API 契約][api]
- **排程與 Bot handoff：**文件描述 PostgreSQL `work_items` 佇列、`FOR UPDATE SKIP LOCKED`、lease、attempt cap 與 advisory-lock leader；server 自己處理，不需另起常駐 worker。這是可靠性設計說明，不是本次執行驗證。[架構][architecture]

## 3. 程式碼地圖

| 位置 | 用途與閱讀入口 |
|---|---|
| `app/` | React 19、TypeScript、Vite 7、Tailwind 4、TanStack Router／Query；入口 `src/main.tsx` → `router.tsx` → `routes/`；CopilotKit 整合在 `src/lib/copilot/` |
| `desktop/` | Tauri 2／Rust 原生殼與 React setup；管理容器引擎、CLI、部署、憑證儲存和生命週期；也可連到已運行的遠端 OpenBot |
| `mobile/` | Expo 55、React Native 0.83、Expo Router；有來源不代表所有平台都已一般公開發布 |
| `extension/` | Recorder 瀏覽器擴充，用於示範／Learning 相關流程 |
| `agent-*/` | 各 framework 的 agent adapters／harnesses，Python 與 TypeScript 都有；包括 LangGraph、Claude SDK、ADK、CrewAI、Mastra 等 |
| `shared/`、`tokens/` | 共用契約、harness 目錄、設計 tokens；不是後端 API server 的替代品 |
| `api/` | REST／WebSocket 契約、client 生成與相容性檢查 |
| `examples/fintech/` | tenant 品牌、模型、Bot、skills 與 channel YAML；catalog 有可複製的角色例子 |
| `management-agent/` | K8s 管理 agent 的公開實作 |
| `scripts/`、`docker-compose.yml`、`backend-images.env` | 開發啟停、配置生成、映像選擇和發布輔助 |

技術棧依據：[root manifest][package]、[app manifest][app-package]、[Desktop manifest][desktop-package]、[mobile manifest][mobile-package]、[extension manifest][extension-package]。Desktop 原生／CLI 責任分工見[安裝設計][desktop-design]。目錄存在性以固定修訂的 [tree][tree] 核對。

## 4. 二次開發的實際接縫

### 換模型

可設定 OpenAI、Anthropic、Google，以及 OpenAI-compatible endpoint。**相容 endpoint 不等於所有模型／API 都相容**：工具呼叫、串流、Responses vs Chat Completions，以及各 framework 如何保留 tool metadata，都會影響實際可用性。Compose 也區分 host 與 container 的 base URL；不要把容器裡的 `localhost` 當宿主機。[配置說明][configuration] · [Compose][compose]

### 接自己的 agent

以 AG-UI endpoint 接入，可在 Bot Setup 指定 endpoint／驗證 header；租戶 YAML 另支援 built-in、remote-ag-ui、remote-mastra。這比換整個 UI 的成本低，但不是「只要 HTTP 有回覆就接好了」。[BYO agent][byo] · [framework 接法][frameworks]

OpenBot 會傳 Bot role 與 granted-tools guidance；某些 framework 的 adapter 會丟掉或改變 system messages，因此必須按對應 receiver 接法處理 capability／context，並驗證可信 caller。文件建議 token 或受網路隔離的 trusted ingress，而不是僅因 private IP 就信任。[framework 契約][frameworks]

**治理邊界：**`shared/bot-prompt.ts` 直接承認，只有 OpenBot 提供的工具會過它的 gate；remote agent 自帶工具不會，因此只以 prompt 要求它遇不可逆操作自行詢問。外部 agent 的網路或 shell 不會僅因接 AG-UI 就自動受 OpenBot 政策／稽核管控；應另檢查 agent runtime 與執行環境。[公開 prompt 實作][native-tool-boundary] · [Computer／network 邊界][architecture]

### 加角色與互動介面

- Bot 設定優先用既有 YAML／Setup，而不是先 fork framework。`examples/fintech/catalog/research-desk.yaml` 就是角色、system prompt 和 skills 的具體例子；**skill 是指令，不是授權能力**，仍須另外給工具 grant。[角色範本][research-bot] · [BYO 與功能說明][byo]
- 編譯型互動元件在 `app/src/components/gallery/`，另有 admin playground 的 sandboxed components。Provider 分別註冊 `GalleryTools`／`SandboxedTools`；元件及 data functions 仍有獨立授權。[Provider][provider] · [元件架構][architecture]
- 若需求是改 API 內部 policy、database 或 computer supervisor，先解決 backend 來源與建置途徑；不能把前端 repo 的可修改性外推到這些服務。[映像流程][images]

## 5. 如何運行，以及成本容易漏算在哪

| 路線 | 實際組成／限制 |
|---|---|
| Desktop 本機 | 原生 app 準備容器引擎、OpenBot 和本機 Intelligence；本機模式仍有帳號／license 生命週期。遠端連接模式則只連到既有 OpenBot，不啟動本機 stack |
| Source 開發 | Bun 1.4+、Docker、Node／npx 等；app 用 Vite 跑 checkout，API／computer／supervisor 拉官方映像，不是後端 source hot reload |
| 單一 container | 官方 `ghcr.io/copilotkit/openbot`；可內嵌 PostgreSQL，但 Intelligence 仍需另外連接；沒有 supervisor，Bot 共用 computer，不適合作為 tenant 隔離邊界 |
| Kubernetes | release 發布 `openbot`／`openbot-bundle` charts；需要 trial／production Intelligence license。共享 computer 的評估配置不能當多人安全配置 |

依據：[Desktop 設計][desktop-design]、[開發指南][development]、[單容器部署][deployment]、[K8s 指南][k8s]。v1.2.3 的 release assets 已發布 `openbot-1.2.3.tgz` 與 `openbot-bundle-1.2.3.tgz`；README 某些命令仍引用舊版，不應直接混用。[Release][release]

官方部署文件對**單一 OpenBot image／一個 Bot**列最低 2 GB RAM、1 vCPU、4 GB disk，建議 4 GB RAM、2 vCPU；**不是完整本機 Intelligence＋容器 VM＋本地 LLM 的整機需求**，也不是本次本機量測。[資源說明][deployment]

Desktop sizing 原始碼另外定義 engine 門檻為 4 CPUs 與可供新 containers 使用的 4 GiB free RAM；Mac Podman 擴容目標至少 6 CPUs／8 GiB，且保留 host 記憶體。這是配置門檻／調整邏輯，不是常態用量或實測效能。[資源配置原始碼][machine-size]

當日官方價格頁表示：本機 personal desktop 免費、模型另計；Cloud 有 500 completed runs 後收費、標示 $5/user/month；Business pay-as-you-go 最高 $29/user/month，另有每組織每月模型支出超過 $5,000 部分的 5% 費用，基建與模型商費用另外計算。Annual 可談 offline／air-gapped。**MIT 來源許可與完整產品服務／Intelligence 授權是不同契約；價格可能更新。**[官方 pricing][pricing]

## 6. 上線前真正要注意的邊界

1. **single-user 不是每人認證。** `OPENBOT_SINGLE_USER=true` 使用一個固定 administrator；沒有公司身分／角色隔離。文件另有 host／loopback 限制，personal edition 還需 install token cookie／header（`/api/v2` API keys 除外），所以不能簡化為「所有版本、任何網路請求都免驗證」。若配置 LAN／VPN 對外開放，仍應釐清誰能以這位管理員進入；多人部署使用 sign-in 與 TLS。[認證設定][configuration] · [部署認證][deployment]
2. **policy engine fail-closed，不表示出廠 policy deny-all。** 架構文件明載 startup default 為 `deny: []`、`allow: ["true"]`；應再配置政策與審批，不能只看到「fail closed」便假設預設限制嚴格。Enterprise controls 與 approval 層另有決策。[政策順序][architecture]
3. **container／proxy 不等於完整隔離。** 共享 computer 的不同 folder／profile 不能阻止 shell 讀其他資料；一人一台與 isolated Bot 才有獨立容器。出站 filter proxy 不能阻止忽略 proxy 直接 raw socket 的程序；需配合平台網路隔離。Supervisor 持 Docker socket，是高權限控制面。[隔離限制][architecture] · [共享模式][deployment]
4. **自架仍有外部管理控制面。** K8s team-license 部署預設 management agent 自動 enrollment、每分鐘送版本／image digest／migration／readiness／upgrade state；且能接收簽章且未過期的 restart workload、寫入本地 support bundle 命令，**不是純只讀 telemetry**。預設不自動升級，代管升級另 opt-in。可用 `management.enabled=false`／bundle 的 `openbot.management.enabled=false` 停用預設 agent；若另裝了 managed-upgrade release，需另移除。這與產品 telemetry 是不同機制。[管理契約與停用方式][management] · [命令實作][management-code]
5. **Desktop telemetry 預設開啟。** 設定可停用；`DO_NOT_TRACK=1` 或 `COPILOTKIT_TELEMETRY_DISABLED=1` 也會抑制。一般 self-hosted product telemetry 文件則採 opt-in。要分開盤點 Desktop、server、management、CLI 與外部 app／模型的資料流。[Desktop telemetry][desktop-telemetry] · [server telemetry][telemetry]

以上是配置與信任邊界，不是已證實的可利用漏洞；本次沒有做完整安全稽核。

## 7. 開發流程與品質訊號

根目錄使用 Bun workspaces；`desktop`／`mobile` 有各自的建置／依賴流程，不應把 root 一個 build 當作所有平台驗證。[Root scripts][package] · [Desktop][desktop-package] · [Mobile][mobile-package]

文件要求 format、lint、typecheck、test、build；CI 的 `test:ci` 另驗證實際執行的測試數 floor，防止漏跑看起來全綠。Bun suite 明確排除 TypeScript LangGraph engine，該 engine 使用獨立 Node 測試。這些是 repo 配置／流程證據，**不是本次測試通過證明**。[開發流程][development] · [Test floor][test-floor] · [Bun 配置][bunfig]

API 的長期維護約束清楚：已發布 client 保留 12 個月相容期，先擴充再 deprecate；OpenAPI／AsyncAPI 與 generated clients 同步，資料庫採 expand／contract 和 forward-only migration。Backend source 未包含於此 checkout，因此只能核對公開契約與政策文件，不能驗證所有 migration 實作。[相容性政策][compatibility] · [API guide][api]

## 8. 我的採用建議

- **想研究 agent 產品設計：值得。** 優先讀 `docs/how-openbot-works.md`、`app/src/lib/copilot/provider.tsx`、`api/README.md`；角色、工具、審批與操作紀錄的分工清楚。
- **想拿來接現有 agents：可做小型 PoC。** 先固定 release／image digest，用測試帳號和非敏感資料，驗 role 傳遞、tool-call 往返、拒絕／審批、重連後歷史，再評估模型與工具成本。
- **想要完全可審計、完全從 source rebuild 的自架底座：先不要直接採用。** 先確認官方 backend／Intelligence 的來源可得性、授權、離線權利與可替換範圍；這些比能否改 logo 更影響長期自主性。

上述為基於本次證據的工程判斷，不是效能或使用品質排名。

## 驗證範圍

已 clone 固定修訂、讀 GitHub repo／release metadata、檢查目錄與 manifests、前端 runtime／API client、Compose／CI 映像流程、官方架構／開發／部署／授權／pricing 文件。沒有安裝依賴、拉容器、執行第三方安裝器、登入 CopilotKit、啟動 OpenBot、測模型／browser 任務或跑測試；因此不宣稱實際啟動成功、延遲、品質、漏洞可利用性或離線可用。本次環境無配置 language server，使用原始碼直接閱讀，未做 LSP 跨檔解析。

[tree]: https://github.com/CopilotKit/OpenBot/tree/99b2618f5711f7eb162814aa51b6686826bd40d5
[release]: https://github.com/CopilotKit/OpenBot/releases/tag/v1.2.3
[primitives]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docs/how-openbot-works.md#L1-L109
[architecture]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docs/architecture.md
[license-readme]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/README.md#L106-L120
[mit]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/LICENSE
[compose]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docker-compose.yml#L54-L174
[images]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/.github/workflows/images.yml#L156-L205
[deployment]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docs/deployment.md#L19-L208
[local-license]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/README.md#L320-L337
[pricing]: https://open.bot/pricing
[provider]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/app/src/lib/copilot/provider.tsx#L31-L123
[api]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/api/README.md
[orval]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/app/orval.config.ts
[request]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/app/src/lib/api/request.ts
[computer-call]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/app/src/lib/computers/call.ts#L83-L252
[package]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/package.json
[app-package]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/app/package.json
[desktop-package]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/desktop/package.json
[mobile-package]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/mobile/package.json
[extension-package]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/extension/package.json
[desktop-design]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docs/desktop-install.md#L7-L58
[configuration]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docs/configuration.md
[byo]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/README.md#L455-L485
[frameworks]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docs/agent-frameworks.md#L1-L61
[research-bot]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/examples/fintech/catalog/research-desk.yaml
[development]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docs/development.md
[k8s]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/README.md#L124-L186
[telemetry]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docs/TELEMETRY.md#L1-L24
[desktop-telemetry]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/desktop/TELEMETRY.md#L1-L29
[test-floor]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/scripts/test-floor.ts#L1-L18
[bunfig]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/bunfig.toml
[compatibility]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docs/api-and-migrations.md#L14-L127
[backend-tag]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/backend-images.env#L1-L20
[machine-size]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/desktop/src-tauri/src/machine_size.rs#L1-L37
[management]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docs/managed-upgrades.md#L8-L104
[management-code]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/management-agent/src/agent.ts#L1017-L1106
[memory-boundary]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docs/architecture.md#L370-L395
[engine-server]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/agent-langgraph-ts/src/server.ts#L92-L145
[engine-run]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/agent-langgraph-ts/src/run.ts#L4-L19
[engine-config]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/docs/configuration.md#L91-L116
[native-tool-boundary]: https://github.com/CopilotKit/OpenBot/blob/99b2618f5711f7eb162814aa51b6686826bd40d5/shared/bot-prompt.ts#L423-L443
