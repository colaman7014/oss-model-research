# OMP 使用 muse-grok-x-search：本機相容性

在臨時工作目錄將[上游 commit 17f0299](https://github.com/kgmkm/muse-grok-x-search/tree/17f02991c19d5394a4a78722e333c1f697bc8d83)放到 `.agents/skills/grok-x-search/`，不改原檔，OMP 19.1.0 的 `omp read skill://grok-x-search` 可讀到正確 `SKILL.md`。這證明顯式讀取，不代表一定會自動觸發。[工作流程](https://github.com/kgmkm/muse-grok-x-search/blob/17f02991c19d5394a4a78722e333c1f697bc8d83/SKILL.md)是藉由 shell 呼叫 Grok Build 的 x_search，不是替 OMP 註冊同名內建工具，不要求更換本機 llama.cpp。查詢會送往 Grok，使用其帳戶額度。

已將固定版本安裝到 `~/.agents/skills/grok-x-search/`，並從一般工作目錄用 `omp read skill://grok-x-search` 驗證。使用者已完成登入；本機 Grok 1.0.5 的 `grok models` 回覆 `You are logged in with grok.com.`，目前列出 `grok-4.7`。

實測具主題與日期限制的唯讀請求。CLI 的工具清單沒有 `x_search`；走 `search_tool` 也沒有發現相關工具。另一次原始流程因 Grok 在 headless 模式要求批准執行 `grok models` 而中止。未放寬權限、未使用一般網頁搜尋冒充 X 搜尋，未取得可驗證原帖。可確認 OMP 載入與 Grok 登入，不能確認此版 CLI／帳戶可用原生 X 搜尋。也不能把代表性貼文樣本當作全天或地區的官方排行。

## Grok Build 1.0.92 複測

`grok update --check --json` 回報已是當前 stable 1.0.92；`grok models` 仍確認 grok.com 登入，模型目錄對 `grok-4.7` 標示 `supports_backend_search=true`。上游[功能註冊表](https://github.com/xai-org/grok-build/blob/2bdd1d6a6369de0e8c68132ea4539e9abd9e14a8/crates/codegen/xai-grok-config-types/src/registry.rs#L265-L273)顯示 `GROK_BACKEND_SEARCH=1` 對應 `[features] backend_tools = true`（預設已開），[建構邏輯](https://github.com/xai-org/grok-build/blob/2bdd1d6a6369de0e8c68132ea4539e9abd9e14a8/crates/codegen/xai-grok-agent/src/builder.rs#L1336-L1350)將 `x_search` 視為 hosted tool，不是要安裝的 MCP。

以 `--output-format streaming-messages-json` 查驗實際工具事件。預設與顯式開關都沒有 `x_search` 事件；`--tools x_search` 被 CLI 回報為未匹配，不能當啟用方式。以 `--no-leader` 開新工作階段並停用一般網搜和本機檔案／shell 工具後，回覆 `UNAVAILABLE`，無原帖。另用 ACP 送出 `xSearch.dateBound`，session 建立成功但未回傳已套用的 `toolOverrides`，不能當功能已啟用的證據。未找出是哪一層未供應 hosted tool，無法判定帳戶方案有無資格。未永久改設定、沒有改權限或讀取憑證。

若必須在 OMP 中程式化讀取 X，可走[官方 Responses API](https://docs.x.ai/developers/tools/x-search)，明確送 `tools: [{\"type\":\"x_search\"}]`，需獨立 API key 和 API 計費；本環境 `XAI_API_KEY` 未設定，未發送付費 API 測試。此路徑不是修好訂閱登入的 Grok Build。
