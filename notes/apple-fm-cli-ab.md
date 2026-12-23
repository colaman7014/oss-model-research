---
title: "Apple Foundation Models CLI（`fm`）對 Orca Muse Bot 的 usefulness 實測"
date: 2026-12-17
type: evergreen-note
status: active
tags: [afm, on-device, ab-test, qwen4]
related: [muse-glimmer-1.5.md]
---

# Apple Foundation Models CLI（`fm`）對 Orca Muse Bot 的 usefulness 實測

**結論：Qwen4（Splash track B）仍是四個Utility任務的主力；`fm` 的價值在「無伺服器、全本機、原生 schema」的降級備援與影像快篩，不是品質反超。** 2026-12-17 在本機（macOS 27、arm64）做四任務 A/B；`fm` 為 AFM 3 Core Advanced on-device（PCC 在此環境不可用），Qwen4 為 Splash 1.8.2 常駐 :8080 的 `JJchih/Qwen4-35B-A3B-Uncensored-zhTW-oQ4e`，`reasoning_effort: low`、temperature 0／greedy。

## 驗證矩陣與結果

素材：T1＝omlx 筆記 oQh v2 節錄（含表格）；T2＝x-post-reader 讀回的阿拉伯文貼文（@EngMoElgaraihy）；T3＝`posts/caihua-factcheck-t5/png/01.png`（1080×1350）；T4＝`~/.orca/bots/muse/MEMORY.md` 全文。兩側同一指示、同一 schema（`fm` 走 `--schema`，Qwen4 把 schema 放進 prompt）。腳本與原始輸出在 `~/repos/tmp/afm-ab/`。

| 任務 | fm 秒數 | Qwen4 秒數 | JSON／schema | 品質判讀 |
|---|---:|---:|---|---|
| T1 主張抽取 | 23.7 | 16.5 | 雙側皆合法、無圍欄 | Qwen4 勝：表格欄位正確（C7–C9 大小／n-gram／三組 KL 全對）；fm 10 則主張但把「不計 n-gram 表」的大小欄誤標成 KL（「KL 為 16.82 GiB」），且漏 oQ3e 的 KL 值 |
| T2 貼文結構化 | 24.0 | 13.8 | 雙側皆合法 | Qwen4 勝：19 則主張全譯繁中、metrics 含 bookmarks；fm 的 statement 留在阿拉伯文（指示明譯繁中）、漏 bookmarks |
| T3 圖卡視覺 QA | 6.7 | 10.5 | 雙側皆合法 | Qwen4 勝：六項全 pass 與實卡相符、alt_text 正確、另給一個有意義的 warn（驚嘆號膠囊語意）；fm 6.7s 最快但 alt_text 錯字連連（「馬屠死？邱嘉泰」）、把乾淨圖卡標出 5 warn＋1 fail |
| T4 MEMORY 分診（全檔） | 132.8 失敗 | 28.6 | fm：context 溢出 | fm prompt 4,279 tokens＞4,096 上限，硬報錯；Qwen4 26／27 行（漏第 29 行） |
| T4 分段（a/b 各半） | 34.0＋45.6 | 16.2＋14.4 | 雙側皆合法 | 平手偏 Qwen4：fm 行號基準一致（chunk 內相對）、Qwen4 跨 chunk 不一致（a 用絕對、b 用相對）；**雙側都漏第 16 行**（品牌庫圖卡那筆密集長行） |

格式合規：雙側都直接輸出裸 JSON，未加圍欄。fm 的原生 schema  guarantees 合法 JSON、零重試；Qwen4 在 2,048 token 上限下會因 reasoning（約 1,200–1,450 tokens）擠爆輸出而截斷（T1 首跑 `finish_reason: length`），上限要留到 4,096。

## 其他觀測

- `fm license` 是全機一次性授權，需 sudo＋真 tty（重新導向 stdin 會被拒）；之後所有使用者共用。
- fm 在文字任務比 Qwen4 慢（23.7／24.0s vs 16.5／13.8s），只有影像任務比較快（6.7 vs 10.5s）。
- fm 影像路徑可用（`--image`），T3 證明能讀懂版面與膠囊，但字形級細節不可信。
- Qwen4 的 prefix cache 在重跑時命中 1,312 tokens；fm 每次都是全量 prompt。
- PCC（Private Cloud Compute）在 Orca 環境回報不可用（「use the Terminal app」），長任務仍只能 on-device 3B。


## 搭配使用：分工路由

分界不是「簡單／困難」，是能力邊界。fm 實測強項：schema 格式（原生 schema、零重試）、數字照原樣、metadata 欄位（T2 的 author／handle／date／metrics 全對）。實測弱項：非中文來源翻譯、表格欄位對齊、kind 邊界與粒度（T1 的 C6 量測誤判 prediction、C9／C10 捆绑且重複）、＞4,096 tokens 輸入、密集長行。

| Bot 操作 | 路由 | 依據 |
|---|---|---|
| 貼文 metadata 結構化 | fm | T2 全對 |
| 主張＋數字初稿（中文正文） | fm 初稿 → Qwen4 稽核 | 稽核層修 kind、粒度、重複 |
| 含表格的抽取 | Qwen4 | fm 誤標欄位 |
| 非中文來源譯繁中 | Qwen4 | fm 留原語言 |
| kind 終審與粒度 | Qwen4 | fm 誤判 prediction、捆绑 |
| 視覺 QA 判定與 alt text | Qwen4 | fm alt 錯字、乾淨卡標 6 項 |
| 影像 QA 初篩（延遲敏感） | fm 初篩＋人工覆核 | 6.7s vs 10.5s，但精密度低 |
| MEMORY 分診 | Qwen4 | fm 4K 溢出；分段漏密集行 |
| 分段規劃（count-tokens） | fm | Utility |
| 最終文案／caption | Qwen4 | 未測，依工作流預設 |

實測管線（T1）：fm 初稿 23.7s → Qwen4 稽核 24.6s＝48.3s，產出 26 則主張，表格欄位全對、C6 量測改回 measurement、捆绑條目拆開、重複刪除，品質≥單獨任一側。**但總時是 Qwen4 單獨 16.5s 的三倍：搭配不是速度勝，是「fm 當生產者時的修復層」與離線拓撲。**

離線／隱私模式：Splash 不在時 T1–T3 全交 fm，附抽查規則（表格欄位、翻譯、kind）；T4 分段≤約 2,000 tokens／段並人工補密集長行。

## 對 Muse Bot 的建議

1. **主力不變**：證據表抽取、跨語言結構化、圖卡驗收、MEMORY 分診都繼續走 Qwen4 track B；fm 四任務無一反超。
2. **降級備援層**：Splash 離線或溢位時，fm 可接手 T1／T2／T3，但須附兩條抽查規則：表格欄位對照原文、非中文來源的 statement 是否譯出。T4 需分段（≤約 2,000 tokens／段）並人工補密集長行。
3. **隱私路徑**：WORKFLOW 預設「不上傳外部服務」；fm 全本機，是 Splash 不在時唯一不改預設就能跑的 LLM 路徑。值得在 SOUL／工作流裡記一筆「fm＝本機降級」。
4. **不建議**：用 fm 做最終文案或 alt text（字形錯覺）、或讓它單檔吃超過 4K tokens 的輸入。

重現：`cd ~/repos/tmp/afm-ab && python3 run_ab.py --warm`；計分 `python3 score.py`。