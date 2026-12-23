# Orca Bots：X 實作案例與 Grok Bot 行為對照

對象是 Stably AI 的 Orca Bots 與 xAI 個人 Grok Bot，不是 X 公開回文的 `@grok`。本次讀取 X 公開 Trending、貼文原文、產品官方文件及 Orca 發行紀錄。Grok Build 未登入，沒有執行登入後的 `x_search`；案例不是 X 全站榜單，也沒有部署或執行任何 Bot。瀏覽數為公開頁面讀到的當下值。

## X 上實際有人怎麼做

[X Trending 專題][trending] 聚焦 Slack 交辦、同事型 Bot 與接力。Orca [v1.4.265 發行紀錄][release] 確認 Bots Beta 在 11/19 發布。下表是代表案例、不是成功率比較；最後一欄是本研究建議。

| 原帖 | 作者描述的設計 | 可複用的部分 |
|---|---|---|
| 11/24 [@showheyohtaki][ohtaki]，38.6K views | 表單新詢問 → 主管 Bot 將提案與 Demo 派給 worker，檢查後通知；另用排程製作與上傳 YouTube 影片。 | 事件到達要有人負責收斂；先交草稿，正式外發另行批准。作者沒有提供與 Grok Bot 的重複對照測試。 |
| 11/24 [@yoshio_nocode][kanban]，28.4K views | 手機看板 → Webhook → 常開 Mac mini 的 Orca → 每件工作獨立 session；MCP 寫回看板，Slack 依原 thread 回報。 | 需要跨應用派單才加 webhook；有外部寫回時要處理重複事件和結果歸屬。Cloudflare、看板和專用 MCP 是作者的額外整合，不是 Orca 內建。 |
| 11/27 [@CopperForgeAI][copper]，25.3K views | 整理常駐 Mac mini／VPS、Remote Orca Server、手機回覆、Bot 群組以及不同工具的配置。 | 將宿主與 UI 分開；用官方遠端文件核對，不能以文章宣稱跨 host 所有能力相同。 |
| 11/23 [@masa_okamura108][masa]，8,257 views；[作者實作筆記][masa-note] | Slack 只接一個司令塔，其他專案／PR Bot 在 Orca 內工作；通知只帶結果與待人決策。 | 單入口與集中決策比 Bot 數量重要；個人情境不需要 Slack 或常駐專家。 |
| 11/23 [@ery_treasure][ery] | 用 `SOUL.md` 定義跨專案主管，最初只請它讀資料、找重複工作、定時提出改進。 | 先用唯讀工作驗證來源和交付，再開外部寫入。 |

## 已證實的實作與限制

- **Orca 是宿主上的執行與協調層，不是另一家推論服務。** Bot 固定在一台電腦；角色、記憶、abilities 存於 Bot 資料夾，對話與排程歷史由 Orca 保存；用所選 agent 在該機器的登入及額度。程式工作可用獨立 git worktree、測試及 PR 回報；worktree 不是權限或祕密隔離。[Bots][orca] · [安全][orca-security]。v1.4.265 的[實作 PR][launch-pr] 顯示 Grok、OMP、Antigravity、OpenCode 的受管理 Bot session 經 ACP 注入 MCP，並提供 Bot 身分；它也明確說不同 workspace 的 worker 不承接該身分，不能假設它自然繼承 Bot 專用工具。
- **請求傳入和執行不是同一件事。** Slack／GitHub／Linear／webhook 經 Orca Cloud；宿主主動連出。官方描述 Slack／GitHub／Linear 的人工請求最多可等約一天，非主機離線時照樣執行，也不是所有排程和 webhook 一律有相同重送保證。Google 接自己的 OAuth app，從宿主直連 Google；資料仍可能傳給所選模型供應商。[連接器][connectors] · [自動化][orca-auto]
- **常駐才像雲端，但由自己維運。** 最直接是常開桌機，配 Orca Mobile；要讓隨身電腦關機不影響 Bot，讓固定的 Mac mini 或配對 Remote Orca Server 擔任宿主，而不是只把個別 worktree 移到 SSH。官方建議 desktop + Tailscale，亦有 Linux/VM 的 `orca serve`、服務管理與手機配對。主機需自行備妥 agent、登入、電源和更新；remote 文件證明 runtime 支援，不保證不同 host／安裝型態的 connector、推播、瀏覽器與重啟恢復全等價，應以實際工作驗收。Orca Computer Use 也需宿主的 OS 權限和工作階段，不等於 Grok 託管桌面的體驗。[Remote][remote] · [Mobile][mobile] · [Computer use][computer]
- **批准方式有差。** Orca 新 chat 預設可能沿用 Full access；個人 Bot 要顯式設 `Ask for approval`。Orca 把權限交由 agent 判斷；Gmail「先草擬」、GitHub「先問再合併」等指示本身不是強制安全閘。團隊的 `Who can ask` 不涵蓋事件自動化和 webhook；團隊方案須另外限事件來源、加簽 webhook、縮小憑證。公開發布若日後要求不可繞過，應把發布權限放到 agent 無法自行使用的獨立人工發布步驟。[Orca 安全][orca-security] · [Grok Auto Review][grok-approvals]

公開主線快照 `ce783111`：[`connector-poll-client.ts`](https://github.com/stablyai/orca/blob/ce783111347949e38a1966d6c0cdbd176e5c8425/src/main/connector-cloud/connector-poll-client.ts) 是宿主拉取請求、確認和回報的入口；[`bot-automation-launch.ts`](https://github.com/stablyai/orca/blob/ce783111347949e38a1966d6c0cdbd176e5c8425/src/main/automations/bot-automation-launch.ts) 將排程執行投遞到 Bot chat 並收集結果；[`bot-work-runtime.ts`](https://github.com/stablyai/orca/blob/ce783111347949e38a1966d6c0cdbd176e5c8425/src/main/bots/bot-work-runtime.ts) 將 Bot 工作記錄連到 orchestration 的 worker 和 worktree。此快照不是本機 v1.4.282；本次也未定位完整 Orca Cloud ingress／持久佇列實作，不能把宿主開源當成 connector 雲服務完整可自架。

## 哪些行為最像 Grok Bot

| 行為 | Orca 對應方式 | 差異 |
|---|---|---|
| 一個長期窗口，記住偏好與工作方法 | 一個主 Bot、Bot 層級 `SOUL.md`／`MEMORY.md`、每流程一個 skill、每件工作獨立會話。 | Grok 的少數使用者事實會跨 Bot 共享；Orca 不必以多 Bot 模擬，沒有理由把秘密同步到記憶。[Grok 記憶][grok-bots] |
| 到點做事，遇到真正重要的事才打擾 | 依時區設排程，固定執行唯讀檢查；有異常才回報；批准用 Mobile 的 **Needs you**。 | Orca 有 Claude Code／Codex 的唯讀 Look around 與記憶整理，並非 Grok 主 Bot 的跨 app 檢視、登入異常提醒或自動把 timer 改為事件。Orca 的未讀標示也未必有推播。排程和前景工作不要宣稱有 Grok 相同的優先權或期限。[Grok initiative][grok-initiative] · [Orca Bots][orca] · [通知][notifications] |
| 手機交辦，工作不中斷，出問題可介入 | 手機是配對 host 的客戶端；用 host 上的 chat、歷史、檔案與權限卡。 | Grok 的 browser、檔案、終端與登入由 xAI/Cursor 雲端電腦持續託管；Orca 不會在自己的宿主關機後替它跑。Grok 原生 X Chat（分批開放）、即時語音與錄製示範不算等價；手機聽寫和瀏覽器是不同功能。[Grok computer][grok-computer] · [Grok chat][grok-chat] · [Grok skills][grok-skills] |
| 搜 X、附原帖和脈絡 | Orca 端將 X 取樣視為獨立唯讀 skill；現有 Grok Build 能登入時才使用 `x_search`；公開索引可作有限取樣，明示非同等涵蓋。 | Grok Build 的登入／額度是運行依賴，本次已遇到未登入。xAI Responses API 有付費 `x_search`，支援關鍵字、語意、帳號與 thread；不含 Grok Bot 的任務／記憶介面，不自動切到付費 API。[X Search API][x-search] |
| 等待人工批准時不越權 | 將涉及外部寫入的實際工具設為 Ask；驗收允許、拒絕和未答三條路。 | Grok 的聊天核准卡不按時鐘到期，背景核准卡 30 分鐘到期；這是核准卡期限，不是通用 run timeout。不要將 Orca 的排程漏跑寬限或 agent approval 當成相同機制。[Grok Auto Review][grok-approvals] · [Orca 自動化][orca-auto] |

X 資料來源、X 內私聊、公開 `@bot` 自動回覆是三件事。Orca 官方列出的聊天連接器未列 X；如果需求真的是公開 AI 自動回覆，X 政策要求事前書面明確批准及合規 API，不建議用網頁腳本當替代。個人方案不在 X 發文、回覆、按讚或追蹤。[X 自動化規則][x-policy]

## 建議與切換條件

沿用[既有本機方案](orca-bots-grok-replacement.md)：**常駐 Mac + Orca Mobile + 單一 `desk-assistant` + 原生 automations + 既有訂閱**。Codex 是第一個驗收候選，不需更改全域預設，也不必先架 Slack、看板、webhook 或多 Bot。若之後確認筆電休眠／重啟讓服務不可用，才將同一套 Bot 行為遷至常開的專用主機。

1. 先從 Grok Bot 取得舊 skill／routine 的可攜內容，再用 Orca `Import from another app → Another app…` 走審閱。只移角色、可讀記憶、可移 abilities 及排程設計；不搬舊對話、模型設定、金鑰或登入。匯入排程預設暫停。未找到 Grok 專用的一鍵遷移證據。[Orca Import][orca-import]
2. 每條工作用同一契約：**來源與時間窗 → 交付物 → 證據 → 缺資料狀態 → 核准點**。查核交支持與反證；台美股用交易日與交易所／可核來源；X／Threads 附原帖並標示樣本限制；HTML 先私下預覽，正式 Workers 發布逐次核准。資料不足、額度或登入過期不冒充成功，也不切付費備援。
3. 先從外網用手機交辦一件唯讀實務工作，查完要能讀到原始連結與產物；再驗手機背景通知、斷線／主機重啟、登入過期、發布拒絕和批准兩條路。只看到 unread 與看到手機背景推播是兩件事。新排程先暫停做單次驗收，並行期禁止雙邊寫同一外部目標。四條流程的詳細正負驗收都在[既有本機方案](orca-bots-grok-replacement.md#11-端到端驗收與切換條件)。

**判斷：**個人四條流程最接近的是「單一可持久的助理、手機可交辦、按時給可核對的結果、需決策才打擾」。照抄 X 的 Slack 指揮鏈不會讓這四條流程更像 Grok Bot；原生 X Chat、雲端代管及內建 X 資料能力如屬必需，則先保留 Grok 對應用途，不能宣稱完全替換。

[trending]: https://x.com/i/trending/2125049366960386052
[release]: https://github.com/stablyai/orca/releases/tag/v1.4.265
[ohtaki]: https://x.com/showheyohtaki/status/2125170871019163741
[kanban]: https://x.com/yoshio_nocode/status/2125200152009044197
[copper]: https://x.com/CopperForgeAI/status/2126275292016910454
[masa]: https://x.com/masa_okamura108/status/2125001101615513930
[masa-note]: https://note.com/make_a_change/n/n302f7b40de2b
[ery]: https://x.com/ery_treasure/status/2124986144568012809
[orca]: https://orca.dev/docs/bots
[orca-security]: https://orca.dev/docs/bots/security
[launch-pr]: https://github.com/stablyai/orca/pull/44837
[connectors]: https://orca.dev/docs/bots/connectors
[orca-auto]: https://orca.dev/docs/cli/automations
[orca-import]: https://orca.dev/docs/bots/import
[remote]: https://orca.dev/docs/remote-servers
[mobile]: https://orca.dev/docs/mobile
[computer]: https://orca.dev/docs/cli/computer-use
[notifications]: https://orca.dev/docs/notifications
[grok-bots]: https://docs.grok.com/grok-bot/bots
[grok-initiative]: https://docs.grok.com/grok-bot/initiative
[grok-computer]: https://docs.grok.com/grok-bot/computer-and-apps
[grok-chat]: https://docs.grok.com/grok-bot/chat-and-collaboration
[grok-skills]: https://docs.grok.com/grok-bot/skills-routines-and-automations
[grok-approvals]: https://docs.grok.com/grok-bot/approvals-security-and-privacy
[x-search]: https://docs.grok.com/developers/tools/x-search
[x-policy]: https://help.x.com/en/rules-and-policies/x-automation
