# Orca Computer Use：macOS 授權與驗證

研究日期：2026-12-01。以 Stably AI 的 Orca 桌面版 **v1.4.282** 原始碼及 Apple 文件為準。

## 這台 Mac：具備人工授權條件，驗證時螢幕鎖定

| 實機檢查 | 結果 |
|---|---|
| `sw_vers`、`uname -m`、`orca --version` | macOS 27.3、Apple Silicon（`arm64`）；桌面版和 CLI 均為 `1.4.282`。 |
| `orca status --json`、`orca computer capabilities --json` | 連到本機已啟動的桌面 runtime，狀態 `ready`；原生 provider `orca-computer-use-macos` 回報版本 `1.0.0`。這不代表 macOS 已核准權限。 |
| Helper `Info.plist`、`codesign --verify --strict` | 安裝路徑與下文一致，bundle ID 為 `com.stablyai.orca.computer-use`，Lovecast LLC（Team ID `6CX3WHS9HZ`）簽章驗證通過。 |
| `/dev/console`、管理員群組、`profiles status -type enrollment` | 有登入的圖形工作階段，控制台帳號屬管理員群組；未加入 MDM。 |
| `orca computer permissions --json`、`ioreg` | CLI 回傳 `screen_locked`，沒有回傳兩項權限狀態；macOS 同時回報 `CGSSessionScreenIsLocked=Yes`。 |

**下一步：**解鎖後先查權限；缺哪項才在系統設定開哪項。要驗證 AX，可先打開空白的「文字編輯」視窗，執行 `orca computer get-app-state --app com.apple.TextEdit --no-screenshot --json`；確實需要截圖再用同一視窗去掉 `--no-screenshot` 驗證。本次未改任何權限、未擷取視窗內容，也未驗證解鎖後的實際操作。

## 前提與授權對象

- **需要執行中的 Orca runtime，以及已登入、未鎖定的 macOS 圖形工作階段。** 該版 helper 的部署下限是 **macOS 13.4**；舊版要求 14、在 Ventura 上回 `-10825` 的問題已修正。Orca 預設在背景操作視窗，但背景不等於可在鎖定畫面操作；其 helper 明確拒絕大多數鎖定時的請求，鎖定時的權限探測也不能判定實際是否授權。[Orca CLI][cli] · [最低版本修正][os-floor] · [鎖定判定][lock] · [鎖定時的權限探測][lock-probe]
- **核准的是 `Orca Computer Use.app`**（bundle ID `com.stablyai.orca.computer-use`，執行檔 `orca-computer-use-macos`）。標準安裝位於 `/Applications/Orca.app/Contents/Resources/Orca Computer Use.app`。授權狀態探測和實際操作都啟動此 helper 的執行檔；不應為此改授權 Terminal、agent 或 Orca 主程式。[打包原始碼][bundle] · [helper 路徑][path] · [權限探測][status] · [執行路徑][transport]
- **一般 Mac 由使用者在系統設定核准。** 先解鎖，再開 Orca「Settings → Computer Use」，或執行 `orca computer permissions --json`。在此版本中，這個 CLI 命令缺權限時可能開啟設定助理，**不是保證只查不動介面**。助理能請求權限、帶你去系統設定，不能代替使用者核准。在「系統設定 → 隱私權與安全性」選「輔助使用」或「螢幕與系統錄音」；如果未列出，按「＋」加入上面的 helper，而不是外層 `Orca.app`。若系統要求管理員驗證，依提示操作。受管理的 Mac 另受組織的 PPPC 政策約束；Apple 支援以設定描述檔管理 AX，也支援讓標準使用者自行設定螢幕擷取，後者並非自動核准。[Orca 設定流程][setup] · [Apple：輔助使用][apple-ax] · [Apple：螢幕錄影][apple-screen] · [Apple：PPPC][pppc] · [Apple：設定描述檔範例][pppc-example]

## 兩種權限分開驗證

| 權限 | 用途與驗證 |
|---|---|
| **輔助使用（Accessibility／AX）** | 讀取其他 App 的介面樹及操作 UI。對已開啟的普通視窗執行 `orca computer get-app-state --app <bundle-id> --no-screenshot --json`，能讀到 AX 樹才證明該次讀取成功；僅能列舉 App 或視窗不算。 |
| **螢幕與系統錄音（Screen Recording，Orca 欄位 `screenshots`）** | 提供視窗像素；只讀 AX 樹可不授予。拿掉 `--no-screenshot` 再讀同一可見視窗，確認 `screenshotStatus` 與 `screenshot.path`；有 AX 樹不代表有截圖，最小化、隱藏或無可擷取像素的視窗也可能沒有圖。僅允許錄音不等於允許截圖。 |

官方初次檢查是 `orca status --json`、`orca computer permissions --json`、`orca computer capabilities --json`。runtime 就緒、provider 可用、權限回報及實際 AX／截圖成功，是四個不同層級的證據。若希望驗證操作能力，再對測試視窗做一項經同意的可逆操作並重新讀取狀態。[Orca Computer Use][orca] · [快照的兩道權限檢查][snapshot] · [Apple：螢幕錄影][apple-screen]

**避免誤判：**早期 helper 剛啟動時可能把既有授權誤報為未授權；合併的 [#13025][settling] 已加入有限重試，並以其他程序的視窗擷取確認截圖權限，避免自己的視窗造成誤報。[#20078][grant-loss] 記錄更新後狀態仍顯示 `granted`、但 AX 讀取被拒絕；後續回報指出同樣錯誤也可能是目標視窗不可存取，未能證明權限真的失效。不要只憑 `permission_denied` 判定應放寬授權。[舊版回報][old-window] · [現版 AX 視窗判斷][ax-window] · [鎖定判定][lock]

## 新版是否修正 AX 授權問題

- **與此案例直接相符：**Orca issue [#49482][sapo-bug] 回報 macOS 27.3 Beta 已授予 System & App Protection Override，但 Orca 仍檢查舊 Accessibility 狀態，Computer Use 因而卡在未授權。此 issue 仍開啟，沒有列出修正 PR。
- 目前官方 GitHub 最新正式版為 **v1.4.285**（2026-12-01）；官方發行說明列出檔案監看、MCP 等變更，**沒有提到 macOS 27.3／新權限模型修正**。[最新發行版][latest-release]
- 另一個仍開啟的提案 **#42138** 討論更新後狀態探測與 AX 錯誤分類；作者明確說只修正回報／錯誤分類，不會修好 macOS 更新後遺失授權的根因。這不是 #49482 的 SAPO 相容性修復。[修正提案][permission-fix]
- 因此，官方尚無證據表明 v1.4.285 已支援 macOS 27.3 逐 App 授權或修好實際 AX 存取；**「新版有修」目前不能確認**。這台機器的 `1.4.282` 比最新正式版舊三個 patch，但升級也不能據此保證解決。[Apple 說明 macOS 27.3 新授權模型][apple-27]

這台 Mac 已實測 `permissions` 回報 AX `granted`，但針對被允許的 TextEdit 讀取仍收到 `permission_denied`。這與上游 #49482 所記錄的 macOS 27.3 舊／新權限模型不相容相符；尚未測過 v1.4.285。

[sapo-bug]: https://github.com/stablyai/orca/issues/49482


[latest-release]: https://github.com/stablyai/orca/releases/tag/v1.4.285
[permission-fix]: https://github.com/stablyai/orca/pull/42138
[grant-loss]: https://github.com/stablyai/orca/issues/20078
[apple-27]: https://developer.apple.com/news/?id=oqng0zjk

[orca]: https://orca.dev/docs/cli/computer-use
[cli]: https://orca.dev/docs/cli/overview
[os-floor]: https://github.com/stablyai/orca/pull/45561
[bundle]: https://github.com/stablyai/orca/blob/v1.4.282/config/scripts/native-build/macos/build-computer-macos.mjs#L7-L20
[path]: https://github.com/stablyai/orca/blob/v1.4.282/src/main/computer/macos-native/macos-native-provider-paths.ts#L1-L17
[status]: https://github.com/stablyai/orca/blob/v1.4.282/src/main/computer/macos-permissions/macos-computer-use-permission-status.ts#L93-L105
[transport]: https://github.com/stablyai/orca/blob/v1.4.282/src/main/computer/macos-native/macos-native-provider-transport.ts#L105-L109
[setup]: https://github.com/stablyai/orca/blob/v1.4.282/src/main/computer/macos-permissions/macos-computer-use-permissions.ts#L159-L255
[apple-ax]: https://support.apple.com/zh-tw/guide/mac-help/mh43185/mac
[apple-screen]: https://support.apple.com/zh-tw/guide/mac-help/mchld6aa7d23/mac
[pppc]: https://support.apple.com/guide/deployment/privacy-preferences-policy-control-payload-dep38df53c2a/web
[pppc-example]: https://support.apple.com/guide/deployment/privacy-preferences-policy-control-custom-dep9ddb7e0b5/web
[snapshot]: https://github.com/stablyai/orca/blob/v1.4.282/native/computer-use-macos/Sources/OrcaComputerUseMacOS/main.swift#L977-L1077
[lock]: https://github.com/stablyai/orca/blob/v1.4.282/native/computer-use-macos/Sources/OrcaComputerUseMacOS/main.swift#L5389-L5395
[lock-probe]: https://github.com/stablyai/orca/blob/v1.4.282/native/computer-use-macos/Sources/OrcaComputerUseMacOS/main.swift#L5313-L5322
[settling]: https://github.com/stablyai/orca/pull/13025
[old-window]: https://github.com/stablyai/orca/issues/20078
[ax-window]: https://github.com/stablyai/orca/blob/v1.4.282/native/computer-use-macos/Sources/OrcaComputerUseMacOS/main.swift#L1697-L1734
