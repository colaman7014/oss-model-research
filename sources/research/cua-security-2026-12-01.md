# Cua Spaces + CLI：Apple Silicon macOS 資安與隱私評估

**決定：不在日常 Mac 安裝。** [Cua Spaces 0.41.39][spaces-new] 不在四則公開公告的適用範圍內；但 README 直接連到的 [0.9.4][spaces-old] 仍受 Teleport 漏洞影響。新版的預設導入流程、主機控制、登入工作階段交付，以及 relay 可讀明文的路徑，仍是具體資安疑慮。此次只審閱公開資料和驗證發行檔，未執行安裝腳本、啟動程式或重現漏洞。

## 四則 GitHub 安全公告

來源基準為 [trycua/cua 公開公告清單][advisories]；版本各屬自己的元件，不能拿 `cua` CLI 版本直接和 Spaces 或 Driver 的版本相比。

| 公告 | 受影響 → 修正版 | 對 macOS 預設 Spaces + CLI 的適用性 |
|---|---|---|
| [GHSA-gj99-rv7m-vm79][approval]，高，8.2 | PyPI `cua-agent` ≤ 0.9.0 → 0.9.1 | **不直接適用。** 影響另行執行的舊 Python 套件人工審批服務：可連到該服務者能讀取待核准內容、偽造人的決定。0.9.1 改成預設僅 loopback、API 需 bearer token；不是 Spaces 的 Keyvault 審批。 |
| [GHSA-8jjf-g53q-cr56][playground]，高，8.1 | PyPI `cua-agent` ≤ 0.9.0 → 0.9.1 | **不直接適用。** 影響另行啟動的 Python Playground；缺乏驗證、寬鬆 CORS 和可改程序環境的請求，造成模型 API 金鑰外洩、模型輸出可被竄改。0.9.1 限制預設監聽和來源，不再套用請求的環境變數，敏感覆寫須由營運者開啟；公告並未說已新增 API 身分驗證。 |
| [GHSA-5cjh-q5qq-72f7][teleport-advisory]，中，5.0 | `cua-spaces` ≥ 0.1.0-rc.1 且 ≤ 0.10.0 → 0.11.0 | **適用於受影響版本的功能路徑。** `teleport_app` MCP 與經 daemon 的 SDK `Space.teleport` 忽略項目限定及敏感確認；使用者仍須批准，但批准後可能傳送該 App 在 Keyvault 的所有可交付項目（例如登入 cookies、localStorage 與檔案；不含已存密碼）。公告在 Linux 做端到端驗證；macOS／Windows 未實測，只說依程式碼其系統提示應顯示實際項目，減輕但未消除風險。直接 CLI push 與按網站限定的流程是公告中的正常對照，不宜把整套 Teleport 都視為同一漏洞。正式[修補 PR][teleport-fix]與 [0.11.0 發行說明][spaces-fix]確認改為先驗證、送審並交付選定項目。 |
| [GHSA-f42q-9h29-hw57][windows-advisory]，低，3.6 | `cua-driver` < 0.37.0 → 0.37.0 | **不適用於 macOS。** 僅 Windows bounded mode 用 `bundle_id` 授權時，可能把同檔名程式當成被允許的程式。修正版改比對可解析的完整執行檔路徑。 |

預設安裝項目是 Spaces 與 `cua` CLI，不是上述兩則高風險公告的 Python `cua-agent`；後者的 [PyPI 最後版本][pypi]是 0.9.1，且 [Cua 已停止維護][deprecated]。安裝選單中**獨立版** Cua Driver 預設不選，但不等於 App 內沒有 Driver：雖然[安裝腳本 README][installer]對內含 Driver 的敘述較舊，[Driver 官方指南][bare-driver]與 [0.41.39 的 macOS 建置來源][mac-build]都寫明 App 內含 Driver；該 tag 的 [Driver manifest][driver-pin]指定 macOS universal 版 0.69.2。Windows 公告不因這個內含元件而變成 macOS 漏洞。[專案 README][repo] · [官方下載頁][download]

另外，[#1097](https://github.com/trycua/cua/issues/1097) 是舊 Python `cua-computer-server` 的命令注入回報，沒有修補版。維護者確認該元件已於 [#4397](https://github.com/trycua/cua/pull/4397) 從專案移除；不要把此舊套件當作現行 Spaces 安裝替代品。

## 發行檔與安裝途徑

- [官方滾動 manifest][manifest] 指向 macOS universal DMG **Spaces 0.41.39**、Apple Silicon CLI **[0.31.9][cli-release]**。兩份發布的 GitHub 資產資料皆為 `immutable: false`；版本網址不是不可變的內容保證。
- 下載兩份發行檔到暫存目錄並用 SHA-256 比對，皆符合 manifest 及 GitHub 資產資料：DMG `87f0bc3cf2013167894914f5d959f5cbd82ec328df731b614ccc40cd0025bf1b`，CLI 壓縮檔 `3b32180f532ca2c28e04806656e8edeb1788e727d840411bf03d74410a2d5edb`。macOS `spctl --assess --type open --context context:primary-signature` 接受 DMG，回報 `Notarized Developer ID`，發行者 `Cua AI, Inc. (YCK386LBJ7)`；`codesign` 顯示同一 Team ID。此結果適用於 DMG，未掛載 DMG、未驗證其中個別程式，也未驗證 CLI 的 Apple 簽章。
- 兩個 Sigstore bundle 的 SHA-256 也與 GitHub 資產 API 一致，解析出的憑證身分分別對應 Spaces 與 SDK 的版本 tag workflow；**只解析欄位，未驗證 Sigstore 簽章及透明日誌**。官方 [Spaces 發布 workflow][cd-spaces] 的建置與簽署流程，不構成獨立或可重現建置的證明。
- [官方安裝腳本][installer]會檢查下載檔 SHA-256，但未加 `--require-signature` 時，沒有驗簽工具也可繼續；`curl | sh` 會在任何下載檔檢查之前先執行當時取得的腳本。互動登入成功通常還會將本機註冊為可經 relay 提供 Spaces 的主機，預設不分享原機桌面。只做隔離評估時，應在一台不含私人資料的測試機或 VM 內使用通過簽章驗證的固定版本，不登入、跳過 Agent/MCP，且不授予主機控制或匯入憑證。

## Teleport／Keyvault：批准後，登入身分就進入目的地

- [Teleport 指南][teleport]說，App 的審查畫面列出要安裝的 App、要送的檔案與狀態；瀏覽器登入 cookies、已存密碼與瀏覽歷史為分開勾選、預設關閉。macOS 讀取敏感資料須 Touch ID 或密碼，Chrome 讀取 Safe Storage 還可能另有 Keychain 提示。Chrome 的登入 cookies 在目的端重新加密，來源 Mac 的 Chrome 金鑰不會隨這條流程交付。
- [Keyvault 指南][keyvault]說，資料由 daemon 加密存於本機；正式簽署的 macOS daemon 用登入 Keychain 保護 vault 金鑰，這版不使用 Secure Enclave 金鑰。項目預設鎖定，通常一次只核准一次使用；解鎖與另設無人值守規則會放寬同意邊界。可撤銷授權、抹除已交付副本，或停用 Keyvault 使待用授權失效。對已送達的登入狀態，不能把抹除副本當作已撤銷網站端工作階段。
- Keyvault 不把密碼直接回傳給 agent，但目的地的瀏覽器一旦登入，該 Space 內的 agent 可使用登入狀態；[共享文件][share]也明示 editor 有 Space 的完整控制，包含其中已登入的服務。此外，Keyvault 找不到本機 favicon 時可向 Google 傳送網站的可註冊網域；此選項可在 Keyvault 設定關閉。這不是產品遙測，關遙測不應視為已關這項查詢。[Keyvault：Icons／What the agent sees][keyvault]

## Relay：區分端到端 mesh 與 TLS 終止代理

- [Relay 官方威脅模型][relay]：Spaces App ≥ 0.13.0、CLI／SDK ≥ 0.7.0、`cua-spacesd` ≥ 0.7.0 的相容端點預設優先使用 WireGuard mesh；兩端都支援時能直連就直連，否則 relay 只轉送密文。它仍可看出誰在何時連到誰、流量大小，並且在帳號模式負責告知客戶端對端身分與公鑰。官方承認，若協調者遭攻陷，仍可能加入不該存在的 peer 或替換公鑰，影響後續連線；它不能解密不持有其金鑰的既有流量。
- 預設 `CUA_MESH=prefer` 在 mesh 不可用時會回退，只有日誌記錄；瀏覽器 viewer、Web agents、分享連結及舊版也可落在 relay 的 HTTPS 路徑。**TLS 在 relay 終止**，它能讀取在途的畫面、輸入、剪貼簿、檔案與 shell 資料。若原生跨機連線不能接受該回退，官方提供 `CUA_MESH=require`，但不會因此把 Web viewer 變成 mesh。[Relay：連線路徑與回退][relay]
- Teleport bundle 可在目的 guest 公鑰首次釘選後另行封裝；沒有 guest 公鑰的舊映像在 HTTPS relay 路徑預設拒絕交付，除非逐次接受風險。Keyvault 代填網站密碼走 HTTPS relay 時同樣預設拒絕，**但這條代填路徑尚無端到端封裝**，若接受例外，密碼是 relay 可讀的請求參數。[Relay：Sealed delivery][relay-seal]
- 官方說不持久化一般工作階段流量或帳號 token；**可讀取與有無儲存是兩件事**。裝置、電腦、帳號、分享與稽核資料仍由服務處理，mesh registry 保存 peer 公鑰及回報的公／私網 IP；relay 伺服器日誌 30 天，帳號稽核最多 5,000 筆。跨機批次工作可另存加密工作日誌和可見的識別碼、大小等中繼資料。[Relay：留存表][relay-retention] · [隱私政策 §§1、7、17][privacy]

## 遙測與 macOS 權限

- [遙測文件][telemetry]與[事件清單][events]寫明產品用量預設開啟，送往 PostHog（EU）；會有隨機安裝 ID、元件／OS 版本、使用功能與結果等；登入後以不透明帳號 ID 關聯。文件述明事件不含檔案、路徑、畫面、鍵盤輸入、prompt 或 Keyvault 內容；上傳網路請求仍有來源 IP，並不等於完全不留網路紀錄。App 的 Sentry 當機／錯誤報告走同一開關，包括版本、平台與堆疊；文件也說部分原生程式殼層可能上傳 crash dump，在 Sentry 端移除堆疊記憶體。
- App 首次 Welcome 頁可先關閉 **Share usage data to help improve Cua**，之後可在 **Settings → Privacy** 改；亦有機器級 `cua telemetry off`，以及程序環境的 `DO_NOT_TRACK=1`（優先）或 `CUA_TELEMETRY=0`。安裝腳本本身亦可能在首次 App 畫面之前送出獨立的安裝事件，遵守相同環境開關。關產品遙測不會關閉服務端的註冊、付款、relay 用量／稽核紀錄；網站的 Docs Assistant 也不是同一資料邊界，啟用其分析時隱私政策允許收完整 prompts、回應與工具 traces，保存 90 天。[安裝遙測][counting] · [隱私政策 §§1、7、17][privacy]
- [Quickstart][quickstart]說 App 可選不登入、只在本機使用；[安裝文件][install-guide]則說終端預設流程會引導登入，成功後將電腦加到帳號、可供其他裝置建立 Spaces，新設定不分享原桌面。**提供隔離 Space**與**控制 This Mac 原桌面**是不同開關；後者可對原機畫面、輸入、shell 和檔案操作，不是沙箱。[新增電腦][add-host] · [Computers and Spaces][computers]
- macOS 原機桌面控制／內含 Driver 要求**螢幕錄製**及**輔助使用**權限，Driver 會用授給 Spaces 的權限，另裝的 Driver 是另一組；可關 **Let agents use apps on this Mac**。瀏覽器 Teleport 要搬登入站點時會檢查**完整磁碟取用**與**自動化**，分別用於讀瀏覽器檔案／開啟的分頁；不給完整磁碟取用仍可只送開啟分頁。拖曳主機視窗也需輔助使用；允許其他電腦在本機建立 macOS Spaces 時可觸發**區域網路**權限。這些授權由系統設定核准；其中完整磁碟取用不是只准讀某個瀏覽器目錄。[Driver 權限][bare-driver] · [Teleport 權限][teleport] · [Hosting 權限][add-host] · [Apple 權限定義][apple-permissions]
- 按 [安裝文件][install-guide]，App 預設隨登入啟動並在背景檢查更新；Agent 連接則能寫入本機 Claude Code、Codex 等工具的設定。若只想評估隔離桌面，不需要連接主機 agent、登入中繼服務、打開原機控制、匯入憑證、授權完整磁碟取用或在 Space 中使用私人帳號。[Quickstart][quickstart] · [Driver 整合][bare-driver]

**尚未證實的事項：** 公開公告和官方文件不能證實沒有其他漏洞；未取得獨立稽核或可證明所有元件都無漏洞的資料。上述資料流、權限出現時點、目的端清除效果與服務端留存只核對原始文件／發行來源，未在實機觀察，也無法從公開資料獨立驗證託管 relay 正在執行的程式與不留存承諾。公開遙測文件列出裝置端佇列最多七天；未從這些來源確認 PostHog／Sentry 的一般產品事件／報告有統一且固定的伺服器端保留期。當前版本可排除表列的受影響版本，**不是無風險證明**。

[repo]: https://github.com/trycua/cua#cua-spaces
[download]: https://cua.ai/download
[spaces-new]: https://github.com/trycua/cua/releases/tag/cua-spaces-v0.41.39
[spaces-old]: https://github.com/trycua/cua/releases/tag/cua-spaces-v0.9.4
[advisories]: https://github.com/trycua/cua/security/advisories
[approval]: https://github.com/trycua/cua/security/advisories/GHSA-gj99-rv7m-vm79
[playground]: https://github.com/trycua/cua/security/advisories/GHSA-8jjf-g53q-cr56
[teleport-advisory]: https://github.com/trycua/cua/security/advisories/GHSA-5cjh-q5qq-72f7
[windows-advisory]: https://github.com/trycua/cua/security/advisories/GHSA-f42q-9h29-hw57
[teleport-fix]: https://github.com/trycua/cua/pull/5504
[spaces-fix]: https://github.com/trycua/cua/releases/tag/cua-spaces-v0.11.0
[pypi]: https://pypi.org/project/cua-agent/0.9.1/
[deprecated]: https://cua.ai/docs/cua-sdk/guides/cua-cloud-ended#deprecated-packages
[installer]: https://github.com/trycua/cua/blob/main/scripts/install/README.md#choose-what-to-install
[bare-driver]: https://cua.ai/docs/cua-driver/guides/cua-spaces
[mac-build]: https://github.com/trycua/cua/blob/cua-spaces-v0.41.39/apps/cua-spaces-macos/scripts/build-release.sh#L16-L30
[driver-pin]: https://github.com/trycua/cua/blob/cua-spaces-v0.41.39/apps/cua-spaces-macos/cua-driver.release.json
[teleport]: https://cua.ai/docs/spaces/guides/teleport-an-app
[keyvault]: https://cua.ai/docs/spaces/guides/keyvault
[share]: https://cua.ai/docs/spaces/guides/share-a-space#what-each-role-can-do
[relay]: https://cua.ai/docs/spaces/guides/relay-security
[relay-seal]: https://cua.ai/docs/spaces/guides/relay-security#sealed-delivery-where-it-stands
[relay-retention]: https://cua.ai/docs/spaces/guides/relay-security#what-the-relay-stores-and-for-how-long
[privacy]: https://cua.ai/privacy-policy
[telemetry]: https://cua.ai/docs/cua-sdk/concepts/telemetry
[events]: https://cua.ai/docs/cua-sdk/concepts/telemetry-events
[counting]: https://cua.ai/docs/cua-sdk/concepts/telemetry-counting#installers
[quickstart]: https://cua.ai/docs/spaces/quickstart
[install-guide]: https://cua.ai/docs/spaces/guides/install
[add-host]: https://cua.ai/docs/spaces/guides/add-a-computer
[computers]: https://cua.ai/docs/spaces/concepts/machines-and-spaces
[apple-permissions]: https://support.apple.com/guide/mac-help/change-privacy-security-settings-on-mac-mchl211c911f/mac
[manifest]: https://github.com/trycua/cua/releases/download/cua-install-latest/release-artifacts.json
[cli-release]: https://github.com/trycua/cua/releases/tag/cua-sdk-v0.31.9
[cd-spaces]: https://github.com/trycua/cua/blob/58973dba6c4a83074fb9f9c4fc7120bab061a17e/.github/workflows/cd-cua-spaces.yml
