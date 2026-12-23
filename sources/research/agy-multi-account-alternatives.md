# T3 Code 之外的 AGY 多帳號選項

需求是原生 `agy` agent 的 A／B 帳號各自綁定會話、可並行，而不是只收藏帳號或額度耗盡後輪替。本機 `agy --version` 回報 `1.5.15`；未安裝其他管理器、未登入或實測雙帳號。

| 選項 | 能力與限制 |
|---|---|
| [Orca](https://github.com/stablyai/orca/blob/v1.4.272/docs/site/content/docs/cli/reference.mdx#account-host-local-runtime) | 可儲存多個終端 AGY 帳號，但選擇對該主機後續啟動生效，不是 per-tab／per-bot 綁定。Antigravity Chat 的登入是[另一張設定卡](https://github.com/stablyai/orca/pull/37998)，不是兩個可任選的 Chat 帳號。維護者在 [#33528](https://github.com/stablyai/orca/issues/33528) 說明原生終端帳號的隔離限制。 |
| [agyw](https://github.com/tranquocthong/agy-switcher) + Herdr TUI | 專案宣稱以不同 `HOME` 和檔案憑證隔離，同一台 Mac 可各開一個原生 `agy` 終端並行。Herdr 只是承載終端，隔離由 wrapper 提供。專案只列 macOS／`agy 1.5.3` 驗證，不能保證本機 `1.5.15`；不是 GUI provider picker，也不是 OS 安全沙箱。 |
| [ParaGravity](https://github.com/edison-land/paragravity)／[Multigravity IDE Pro](https://github.com/saur8bh/multigravityide-pro) | 有 GUI，作者宣稱可同時開不同帳號的 Antigravity 桌面 profile。不是通用 agent 工作台，也不是 `OMP / AGY A / AGY B` 選單。會處理 OAuth 憑證，未實測，不建議直接拿主要帳號試。 |
| 原生 `agy` + 兩個 OS 使用者或 VM | 如果必須分開身分又不想用第三方憑證 wrapper，讓官方 CLI 各在自己的 OS 使用者工作階段或 VM 裡以正常流程登入。隔離邊界在 OS，不依賴同一使用者下的 `--gemini-dir`。這不是單一 GUI 逐會話選擇；若有組織帳號，依該組織政策操作。 |
| [AI Switcher](https://aiswitcher.dev/guides/antigravity/switch-accounts)、[agy-switch](https://github.com/anglee0323/agy-switch/blob/main/docs/account-scopes.md) | 帳號快照／切換工具，寫入目前使用的登入；不是同一主機下兩個同時各自綁定的會話。 |

[AGY 上游 #1610](https://github.com/google-antigravity/antigravity-cli/issues/1610) 仍開啟：1.5.x 的目錄旗標不保證隔離 OS keyring。最新已查 [1.5.15 發行說明](https://github.com/google-antigravity/antigravity-cli/releases/tag/1.5.15) 沒有公布每帳號 profile 功能。技術上，[T3 的修補](https://github.com/pingdotgg/t3code/pull/39485)在每個 Google account provider instance 使用獨立憑證；文件沒有代表 Google 背書。

[Google 官方 ACP 文件](https://antigravity.google/docs/ide/extensions/acp/) 明確支援 Zed、JetBrains、Xcode 等編輯器以互動方式啟動 `agy acp`；未記載一個 GUI 內將兩個 Google 登入綁定到各自會話。[Google FAQ](https://antigravity.google/docs/faq/#can-i-use-antigravity-cli-headless-mode-in-third-party-coding-agents-or-automate-account-switching) 的限制在無頭模式一節：消費者方案不支援將無頭 `agy -p` 封裝進第三方應用或自動輪替帳號，不能與互動式 ACP 混為一談。也不能把第三方工具的技術能力當成 Google 核准雙帳號設定。OMP 的 [`antigravity-cli` 模型後端](https://github.com/can1357/oh-my-pi/blob/main/docs/providers.md#antigravity-cli) 不是兩個原生 AGY agent。

## Orca + Kiri：按執行主機分帳號

容器內單獨登入 B 不會讓 Mac 上的 Orca 把 B 匯入本機帳號清單。可行的拓撲是本機 Mac 跑 A、私人網路可達的 Kiri 環境當另一個執行主機跑 B：只要原生 `agy` 終端可用 SSH worktree；要讓 B 成為原生 Chat／Bot 候選，應配對容器內的 Remote Orca Server，確認該主機的 Antigravity Chat runtime、登入及 Bot picker；不要把 terminal 登入當成 Chat 登入已驗證。Linux 終端憑證支援含容器檔案路徑，並不改變 Chat／terminal 的分界。[Remote Orca Server](https://orca.dev/docs/remote-servers) · [Chat UI](https://orca.dev/docs/agents/native-chat) · [Orca Linux 憑證處理](https://github.com/stablyai/orca/pull/38996) · [Chat 與 terminal 帳號入口](https://github.com/stablyai/orca/pull/37998)

對 `v1.4.272` 更精確的分界：若所選遠端主機上的 `agy` 可被偵測，並通過憑證與 ACP 相容性／就緒檢查，Orca 可直接走該主機的 `agy acp`，沿用它的 B 登入，不一定要登入第二次。若走 Orca 自管的 Chat backend，才需要另外在遠端登入。看 Chat 啟動路徑與實際帳號，不只看下拉選單是否有 Antigravity。[版本化路由原始碼](https://github.com/stablyai/orca/blob/v1.4.272/src/main/antigravity/antigravity-chat-route.ts)

Kiri `machine shell` 預設 HOME 是掛載自 Mac 的 `/Users/<user>`，不能單憑跑在 Linux 容器裡就判斷憑證已隔離。應用容器自己的持久 home／volume，不共用本機 `.gemini` 或 `.orca`；只掛需要的 repo。只用本機私有端口或 SSH，不用 Kiri Share 公開服務。未在 Kiri 內跑 Orca／雙帳號端到端測試。[Kiri Linux machines](https://docs.runkiri.com/machines/)
