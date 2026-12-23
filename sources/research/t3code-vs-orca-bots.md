# T3 Code vs Orca Bots

**選 T3 Code**：工作主要由你本人發起，想在桌面、瀏覽器、手機接手同一個 coding-agent thread。**選 Orca Bots**：工作由團隊、排程或外部事件發起，且需要一個有固定職責、記憶和回覆入口的 bot。**兩者都能自動化**，差別是管理的單位：T3 的 thread／task／workflow，對比 Orca 的 bot／conversation／worker。這是產品取向的判斷，不是效能測試。[T3 repo][t3] · [Orca quickstart][bots]

## 功能與架構

| 面向 | T3 Code | Orca Bots（Orca IDE 內的功能） |
|---|---|---|
| 日常 coding | Project → thread；可開獨立 worktree、看 diff、接力不同 provider；出門後從手機接手或批准。 | Bot 有固定職責、獨立對話、可編輯的 `SOUL.md`／`MEMORY.md`，以及 `Needs you`。IDE 還提供原生 Chat／終端、編輯器、逐行 diff 批註及把批註批次送回 agent。 |
| 任務入口 | 自己開 thread、Issues 頁派工、指定 PR 的 `watch_pull_request`、內建排程／webhook，或由外部程式經 CLI／MCP 啟動。 | 從 Slack、GitHub、Linear、Bot chat、事件、webhook 或 cron／RRULE 收件；可回到原討論串。Google 可觸發事件或提供工具，不是聊天入口。 |
| 多步工作 | T3 代管不同 provider 的子 thread；`delegate_task` 只帶指定任務與可選角色，不複製父對話。另有 Labs **Workflows**：以 TypeScript 定義步驟、觸發與人工決策，成功步驟可跨重啟保留；已在查到的 Nightly tag，未見於穩定版 `v0.1.11`。 | Bot quickstart 的標準程式修改流程把工作給新 Git worktree 內的 Claude Code／Codex worker，回收分支與 PR；Orca 通用 orchestration 另有 Run／Task／Dispatch、訊息與決策 gate，不等同於 Bot provider 清單。 |
| 執行主機 | Environment server 管 provider、終端、Git、工作區與持久狀態；客戶端用授權 RPC。可用 LAN／Tailscale／SSH 或 T3 Connect 遠端操作；執行仍在你的主機。 | Bot 固定在建立時選定的電腦或配對的 Remote Orca Server；可把不同主機上的 bots 放進同一群組。Slack／GitHub／Linear／webhook 的入口依賴 Orca Cloud，但 agent 不在 Orca Cloud 執行。 |

一手來源：[T3 架構][t3arch] · [穩定版排程／Webhook][t3tasks] · [穩定版 PR watch][t3git] · [穩定版外部 MCP][t3mcp] · [穩定版子 thread][t3delegate] · [Nightly Workflows][t3workflow] · [Orca Bot quickstart][bots] · [Connectors][connectors] · [Remote][orcaremote] · [Orchestration][orchestration] · [逐行 review][orcareview] · [跨主機 Bot 群組][orcagroups]

### 容易誤判的重疊

- **只想讓既有 PR 在 CI 失敗或有人 review 時叫醒原 agent：**T3 的穩定版已能監看已連結的 PR，不需要一個常駐 Bot 身分。若要「從 Slack／Linear 發起，跟進還沒有 coding thread 的問題，再回覆原串」，Orca 的 connector 是更直接的產品入口。[T3 PR watch][t3git] · [Orca connectors][connectors]
- **只是每天跑一次 prompt：**T3 已有 UI 排程和 webhook，能選新 thread 或沿用 thread；不是非換 Orca 不可。T3 的 webhook 支援簽名、篩選與去重；預設主機離線時需發送端重送，可選由 T3 Connect 暫存最多 24 小時。Orca 的價值在於把觸發器、記憶、執行紀錄及人工接手掛在同一個 bot 上。[T3 tasks][t3tasks] · [Orca quickstart][bots] · [Orca security][orcaauth]
- **要用 OMP：**Orca 文件明確支援 OMP Native Chat；`v1.4.272` 的 `BOT_AGENTS` 也列 `omp`，可作 Bot provider，不只是終端。實際能否選擇仍由執行主機的 Chat 可用性決定；Bot 可用 OMP 不代表每個 Bot 功能或 worker 流程都和 Claude／Codex 等價，例如 quickstart 將 Look around 和例行 Memory upkeep 限於 Claude／Codex。T3 的專用 **Pi** provider 是另一個產品；若要保留 OMP，官方介面可用 **Local ACP command** 接 `omp acp`，但這是從兩端介面確認的接法，沒實測完整功能。[Orca Native Chat][orcanative] · [Bot provider allowlist][orcaagents] · [主機過濾][orcapicker] · [T3 Pi][t3pi] · [T3 ACP][t3acp] · [OMP CLI][omp]

## 權限與常駐風險

- 官方文件都把新會話的初始預設寫成 **Full access**；要接不受信任的 issue、郵件、訊息或 webhook，先在 T3 用 **Supervised**，或在支援的 Orca agent 上用 **Ask for approval**。實際執行限制依 provider 而異。[T3 permissions][t3auth] · [Orca security][orcaauth]
- Orca 的 **Who can ask** 會限制一般 Slack／GitHub／Linear 發話，但不等於事件規則或 webhook 的權限。獲准的人使用的是 bot 主機上的存取權，文件也明示提問者可能批准該次操作。Bot 不主動合併 PR 等部分規則只是 prompt，不是強制策略。Git worktree 隔離 checkout，不是 OS 或憑證沙箱。團隊試點建議用獨立低權限帳號、限定 repo／channel、不授予 merge 權，先只做讀取和報告。[Orca security][orcaauth] · [Connector identities][connectors]
- 兩者執行都依賴你的主機在線；需要夜間執行就放在常開的主機。Orca Cloud 會為指定 connector 轉送和暫存資料，部分 webhook body 可保留 7 天；Google 直接由 bot 主機連 Google，不等於內容不會送往底層模型供應商。T3 不使用公網入口時可走私網配對；若開 Connect 的 webhook 暫存，請把第三方保存 payload 納入考量。[Orca security][orcaauth] · [T3 remote][t3remote] · [T3 webhooks][t3tasks]

## 選擇

1. **個人、Claude Code／Codex 來回接力，或手機看進度：**先用 T3 Code 穩定版。不必為了單一 PR 跟進或一次排程引入永久 bot。
2. **以 OMP 為主，還要原生 Chat／終端、worktree 與 review 同屏：**先試 Orca IDE；確認需要 Slack／GitHub／Linear 入口後再啟用 Bots。若真正想要的是 T3 的跨裝置 thread，則用 ACP 先測模型選擇、會話恢復、權限卡和自己依賴的 OMP 擴充是否保留。
3. **團隊需要一個常駐角色：**先用 Orca 做「CI 失敗 → 摘要 → 回原串」，選一個 repo、先不讓 bot push／merge。專案多步驟、需要版本化步驟定義與人工 gate，且可接受 Nightly／Labs，另評估 T3 Workflows。

### 特例：同一台 Mac 接 OMP + 兩個 AGY Google 帳號

**若兩個 AGY 帳號都要隨 thread 獨立選用，改推薦 T3 Code `v0.1.11`。** 在同一個 environment 的 **Settings → Providers** 新增兩個內建 Antigravity instance，例如 `AGY A`、`AGY B`，各自選 **Google account** 並完成登入。兩個 instance 共用 runtime，但不共用登入；在新 thread 的模型選單選對 instance。不需建立兩個 worktree 來隔離登入，也不需手動改 Keychain；T3 管理的登入不等於終端 `agy` 的登入。早期 1.5.x 整合確有同一 OS keyring 項目造成的帳號覆蓋；`v0.1.11` 原始碼已包含修正，維護者用 macOS／agy 1.5.12 驗證兩帳號與各自的 Limits。這個修正針對 **Google account**，不要外推到 **Gemini Enterprise**。[T3 帳號文件](https://github.com/pingdotgg/t3code/blob/v0.1.11/docs/user/providers-antigravity.md#accounts-and-removal) · [穩定版隔離程式碼](https://github.com/pingdotgg/t3code/blob/v0.1.11/apps/server/src/provider/antigravityAuthSupport.ts#L230-L237) · [修正與實測](https://github.com/pingdotgg/t3code/pull/39485)

- **T3 的 OMP**：新增 **Local ACP command**，執行檔 `/opt/homebrew/bin/omp`，參數 `acp`。本機 OMP `19.1.0` 的 ACP `initialize` 已回應，宣告支援 session list／load／resume／fork；只驗了協定握手，未做 T3 端到端測試。OMP 保留自己的模型與登入；ACP 模式的 MCP 要由 host 傳入，不會自動沿用 OMP 終端的 MCP 設定。[T3 ACP][t3acp] · [OMP ACP](https://omp.sh/docs/acp)
- **Orca 的 OMP／AGY**：OMP 有原生 Chat。`agy in the terminal` 可保存多個 AGY 帳號，但切換的是**執行主機的下一次啟動**，不是替 chat 或 bot 個別綁定帳號。**Antigravity Chat** 則是另一套登入和 **Change account**，與終端帳號列表分開；不能把終端的多帳號當成兩個可各自指定帳號的原生 Bot。若只是偶爾手動換 AGY，且最重視 OMP 原生體驗，Orca 仍合適。[Orca 版本化 CLI 文件](https://github.com/stablyai/orca/blob/v1.4.272/docs/site/content/docs/cli/reference.mdx#account-host-local-runtime) · [原生帳號選擇](https://github.com/stablyai/orca/blob/v1.4.272/src/main/antigravity/native-account-service.ts#L90-L150) · [Chat 與終端兩個入口](https://github.com/stablyai/orca/pull/37998)
- 如果目標改為讓 **OMP 本身呼叫 Antigravity 模型**，OMP 另有 `antigravity-cli` provider，透過 `/login antigravity-cli` 登入後用官方 `agy acp` 做推論，工具與核准仍由 OMP 管理。舊的 `google-antigravity` 直接 OAuth 路線已暫停。這條路使用 OMP 自己的登入，不等於 `OMP / AGY A / AGY B` 三個獨立 agent 選項。[OMP Antigravity CLI 文件](https://github.com/can1357/oh-my-pi/blob/main/docs/providers.md#antigravity-cli)

查核時的 GitHub 穩定版：[T3 Code `v0.1.11`][t3stable]、[Orca `v1.4.272`][orcastable]。後者已改善 bot 重啟／限額恢復，但發布說明仍明列 **Orca Bots (Beta)**；不要把 IDE 的穩定 channel 視為 Bots 的生產 SLA。依官方文件、tag 與原始碼對照，未安裝、未實測桌面或手機行為。

[t3]: https://github.com/pingdotgg/t3code
[t3stable]: https://github.com/pingdotgg/t3code/releases/tag/v0.1.11
[orcastable]: https://github.com/stablyai/orca/releases/tag/v1.4.272
[t3arch]: https://github.com/pingdotgg/t3code/blob/main/docs/internals/01_architecture.md
[t3tasks]: https://github.com/pingdotgg/t3code/blob/v0.1.11/docs/user/project-settings.md#scheduled-tasks-on-mobile
[t3git]: https://github.com/pingdotgg/t3code/blob/v0.1.11/docs/user/source-control.md#linked-pull-requests
[t3mcp]: https://github.com/pingdotgg/t3code/blob/v0.1.11/docs/user/outside-agents.md
[t3delegate]: https://github.com/pingdotgg/t3code/blob/v0.1.11/docs/orchestration-v2/orchestrator-mcp-server.md
[t3workflow]: https://github.com/pingdotgg/t3code/blob/v0.1.12-nightly.20261123.5138/docs/user/workflows.md
[t3auth]: https://github.com/pingdotgg/t3code/blob/main/docs/user/permission-modes.md
[t3remote]: https://github.com/pingdotgg/t3code/blob/main/docs/user/remote-access.md
[t3pi]: https://github.com/pingdotgg/t3code/blob/v0.1.11/docs/user/providers-pi.md
[t3acp]: https://github.com/pingdotgg/t3code/blob/v0.1.11/docs/user/providers-acp.md#add-a-local-command
[omp]: https://github.com/can1357/oh-my-pi/blob/main/docs/cli-reference.md#subcommands
[bots]: https://orca.dev/docs/bots
[connectors]: https://orca.dev/docs/bots/connectors
[orcaauth]: https://orca.dev/docs/bots/security
[orcaremote]: https://orca.dev/docs/ways-to-run
[orcareview]: https://orca.dev/docs/review/annotate-ai-diff
[orchestration]: https://orca.dev/docs/cli/orchestration
[orcagroups]: https://orca.dev/changelog/1-4-271
[orcanative]: https://orca.dev/docs/agents/native-chat
[orcaagents]: https://github.com/stablyai/orca/blob/v1.4.272/src/shared/bot-types.ts#L16-L45
[orcapicker]: https://github.com/stablyai/orca/blob/v1.4.272/src/shared/bots/bot-agent-choices.ts
