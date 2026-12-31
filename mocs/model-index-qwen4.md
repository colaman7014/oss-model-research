# 模型索引②：Qwen4（目錄式）

上層：[模型索引](model-index.md)。一行一筆：模型／主題＋一句判定＋日期。

## 部署與實測

- [Qwen4 × EnvDraft：M3 Max 的 378 tok/s 測了什麼？](../notes/qwen4-envdraft-m3-max.md) — 單筆長編輯解碼省 43%；完整 Pi 任務只測修改版，九次過六次，不能推論整題加速（2027-01-01）
- [Qwen4 × Splash 1.9.2：九組權重與草稿實測](../notes/qwen4-splash192-drafts.md) — 216 筆請求，兼顧台灣繁中與速度，保留 JJchih oQ4e ＋ IncoAI（2026-12-26）
- [Qwen4-35B-A3B zhTW oQ4e：192K 視窗與 32K 輸出](../notes/qwen4-splash-192k.md) — Splash 1.9.1 單筆跑滿 160K＋32K，長文檢索 3/3（2026-12-23）
- [Qwen4 unsloth UD-Q4_K_M v3.5 重測](../notes/qwen4-unsloth-v35-splash.md) — Dynamic v3.5 與舊修訂本機等效：中文 −1.5%、Python −3.1%、接受率 −2–3 pp、同 10/14、同峰值 24.9 GiB；官方 agentic／reasoning 提升未經這組題驗證（2026-12-29）
- [Qwen4-35B-A3B × HorizonKV 百萬上下文](../notes/qwen4-horizonkv.md) — 作者測得峰值 30.97 GiB，另用 SSD 10.70 GiB；適合評估長文件重複查詢，未證實長篇生成等效（2026-12-27）

## 應用與協作

- [Qwen4 工具決策分流到 Neural Engine](../notes/qwen4-ane-tool-routing.md) — 可加在 Splash 前的代理層，但工具回合思考中位數僅 206 token，預期收益有限；先測限制思考，尚未實作（2026-12-31）
- [Qwen4 與 Glimmer 1.5 同時常駐](../notes/qwen4-muse-coexist.md) — 全載切換搭配 omp Advisor `agent-end`：互動終端與持續 RPC 收到意見約 30 秒後自動切回修正，單次列印不保證（2026-12-27）
- [Sculta＋本機模型做 3D 建築](../notes/sculta-local-3d-landmarks.md) — 有條件可用；Qwen4 加圖紙規格、獨立檢查與外部審圖做出可用的東京鐵塔與台北 101，Glimmer 1.5 未重測（2026-12-26）

## 衍生模型

- [Agent-Venus-35BA3B 能否取代現役 Qwen4？](../notes/agent-venus-35b.md) — 不換：一般 agent 任務 14/21 對 20/21、耗時約 3 倍、簡體字較多；但現役 Qwen4 會照做檔案裡的惡意指示，加一句系統提示後 16/16 擋住（2027-01-01）
- [UkisAI Swift-Qwen4-35B-A3B](../notes/swift-qwen4-35b-a3b.md) - 衍生權重、相容性與評測邊界
- [Uni-Merge Qwen4-35B-A3B 10in1](../notes/uni-merge-qwen4-10in1.md) — CalibFlow 把 3 全量＋7 LoRA 專家融成單一 MoE；19 項自報 14 升 5 降、All-19 僅 +2.51，大漲在專家主場，GPQA 等退步未列在模型卡；尚無第三方重現（2026-12-28）
- [Qwen4 Fable 5 Coding Distill](../notes/qwen4-fable-5-coding-distill.md) — 權重是真的；「取代訂閱」未證實（2026-12-14）
