# Abiray Inkling 2 Mini Unbound v3.1：資安與選型

**判斷：未發現這個固定版本的模板遭置換，也沒有證據顯示它是惡意模型；尚不能判定權重安全。先不要替換現有 `:8080`，也不要接有 shell、寫檔或憑證的 agent。** 適合在隔離環境試一個純文字量化，不適合直接升為日用模型。

## 先查資安

檢視 [Abiray 固定修訂 `f53e7a1`][card]（[檔案清單與掃描 API][scan]）。實際只列四個 v3.1 主模型、兩個可選 GGUF、`README.md` 及 `.gitattributes`；沒有 Python、安裝腳本、pickle、額外執行檔。README 說保留的 archived v3 主模型在此修訂不在清單內，不能從這個快照重做 v3 比較。

| 檢查 | 結果與界線 |
|---|---|
| Hugging Face 掃描 | 查詢時四個主檔的總狀態 `queued`，AV `unscanned`。Protect AI 的欄位為 `safe`，但訊息帶 `PAIT-GGUF-100`；[掃描商定義][pait] 是「含 Jinja 模板，未見已知逃逸／執行模式」的低嚴重度提示，**不是發現 RCE 或惡意碼**。不能把這一欄當成四份權重已通過完整掃描。 |
| Chat template | 以有大小限制的 HTTP Range 讀取四個 GGUF 的 metadata，未交給 llama.cpp 或 Jinja 執行。四者內嵌 `tokenizer.chat_template` 均為 6,868 bytes，與 [Thinking Machines 原始模板][official-template]、[ISTA IQ3_S][ista] 及本機既有 `IQ4_NL` **逐位元一致**。模板 SHA-256：`53a9035f3255945704b5857657cfb00c1165090c0641c4f782a0cbf268cc16dc`。這不是其他 metadata 或權重的內容驗證。 |
| GGUF 結構 | 四檔均是 GGUF v3、`inkling2_loop`、24 layers、704 tensor descriptors；名稱、維度與 ISTA IQ3_S 相同，記錄的 offsets 32-byte 對齊且單調。比對相同量化的 IQ3_S，有 109 個 tensor 的**型別**不同，全屬發布者列出的 attention 投影；另外 11 個 attention tensor 可同型別而內容不同。只支持檔頭結構和型別的說法，**未核對 704 個 tensor 的內容**，也不是完整格式驗證。 |
| projector／drafter | [ISTA 固定清單][ista-api] 與 Abiray 的兩個可選 GGUF 宣告相同 SHA-256（projector `4f8608d0…`，DSpark `7cca0010…`）；沒有下載驗證。首次測試兩個都不要載入，避免增加解析與推論路徑。 |
| 本機 llama.cpp | `:8080` 健康；執行檔回報 `19bc41d`，維持 loopback、未改設定。上游比較顯示此 commit 已包含 [CVE-2026-33298 修補][parser-cve]及 [CVE-2026-27940 修補][parser-cve2]，但沒有後續的 [GGUF enum 檢查強化 #32641][enum-pr]。這次不是針對實際執行檔的完整安全稽核。 |

**兩個不同風險。** 其一是惡意二進位資料可能打到原生 parser，無模板、唯讀檔案或使用 `--no-jinja` 都不能消除它；`127.0.0.1` 只限縮 HTTP 暴露，也不隔離程序權限。其二是推論輸出：Unbound 刻意減少拒答；即使 GGUF 與模板無惡意，模型仍可能遵循文件中的 prompt injection、生成不安全指令或不應執行的工具呼叫。這不是已證實的權重後門，也沒有做後門測試。勿自動執行輸出或把金鑰和私人資料交給測試模型。[上游安全政策][security] · [nokeepai 卡片][nokeepai]

## 版本宣稱與選檔

第三方混合版，不是 Thinking Machines 官方模型。作者稱移植 nokeepai v3.1 的 120 個 `Q8_0` attention 投影，保留 ISTA GSQ-RCO 的專家及其餘 backbone，並核對 704 個 tensor 的 hash。這裡能獨立確認的是前述 metadata 和 descriptors；作者的「SHA-256 verified」不是簽章或第三方稽核。

| v3.1 檔案 | 檔案 GB | WikiText-2 PPL ↓ | 對 Unbound v3.1 Q8_0 的 KLD ↓ | Top-1 一致率 |
|---|---:|---:|---:|---:|
| IQ3_S | 11.64 | 9.1926 | 0.0421 | 91.86% |
| IQ3_XXS | 10.87 | 9.1902 | 0.0598 | 89.71% |
| Q2_K_XL | 10.07 | 9.3787 | 0.0847 | 87.68% |
| IQ2_S | 9.28 | 9.7049 | 0.1248 | 85.20% |

數值來自 [Abiray 卡片][card]，WikiText-2 `12 × 512` chunks；不是任務答對率，也不能和 AtomicChat 的 BF16 一致率橫比。ISTA 的 **99.2%** 是其原始模型 IQ3_S 在三項測試的平均相對保留，**不是這個混合版**。nokeepai 的 v3.1 循環率改善（例如 88 個易循環 prompt：44.3% → 13.6%）是上游資料；Abiray 的混合版只列一個 v3/v3.1 壓力測試，不能視為同樣改善幅度。上游卡片也不是 `0/263` thinking-on：v3.1 thinking-on 報 `1/263`，`0/263` 是 thinking-off。對照卡片時不要採用「zero-downgrade」作為品質保證。[ISTA 基準][ista] · [Unbound v3.1 評估][nokeepai]

## 若後續要跑

- 48 GiB M4 Pro 先選 **IQ3_S**：這四檔中作者報告的 KLD 最低。11.64 GB 是磁碟大小；不要把模型卡減去 CPU embedding 的「GPU 用量」當 Mac 可用 RAM，CPU/GPU 共用實體記憶體。
- 固定 `f53e7a1052eae9eff1e0d4cd51e9739003bf9bb5`，只取 `Inkling-2-Mini-Unbound-Uncensored-v3.1-GSQ-RCO-IQ3_S.gguf`；全檔 SHA-256 應核對 manifest 的 `777066c24b4a97701d3db1fd06e1555613c7ff59a7948023bfea157de04ca8f1`。Hash 對得上只表示內容符合宣告，不證明無惡意。
- 用官方新版獨立測，而非替換既有服務。[`b12611`][text-release] 含 Inkling loop 修正；[`b12720`][draft-release] 合入 DSpark；[正式 `v1.1.0`][release] 含兩者及較新的 GGUF 強化。首次用低權限隔離環境、不給網路或敏感目錄，純文字短窗、無工具、無 projector、無 DSpark；需要 chat 再明確使用已比對的官方模板。對照 IQ4_NL 用相同 benign prompt、固定抽樣、實際驗收答案與記錄 think tokens／循環率，不只比 tok/s。

第一階段只做公開清單、掃描狀態、定長 HTTP Range 靜態解析及現有服務健康檢查；第二階段才下載及隔離執行。

## 本機執行紀錄

見[本機模型測試清單](local-model-runs.md)。

[card]: https://huggingface.co/Abiray/Inkling-2-Mini-Unbound-Uncensored-v3.1-GSQ-RCO-GGUF/blob/f53e7a1052eae9eff1e0d4cd51e9739003bf9bb5/README.md
[scan]: https://huggingface.co/api/models/Abiray/Inkling-2-Mini-Unbound-Uncensored-v3.1-GSQ-RCO-GGUF/tree/f53e7a1052eae9eff1e0d4cd51e9739003bf9bb5?recursive=true&expand=true
[pait]: https://insights-db.paloaltonetworks.com/knowledge-base/deserialization-threats/PAIT-GGUF-100
[official-template]: https://huggingface.co/thinkingmachines/Inkling-2-Mini/blob/b85c3cfa615fc413cc9af3379f491b963f3b586a/chat_template.jinja
[ista]: https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF/blob/f0da1097633dd7c2f5733e4077cff861be122245/README.md
[ista-api]: https://huggingface.co/api/models/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF/revision/f0da1097633dd7c2f5733e4077cff861be122245?blobs=true
[nokeepai]: https://huggingface.co/nokeepai/Inkling-2-Mini-Unbound/blob/6966abffd2f447d3cf32d746a465a0fbdcb0de1e/README.md
[parser-cve]: https://github.com/ggml-org/llama.cpp/security/advisories/GHSA-96jg-mvhq-q7q7
[parser-cve2]: https://github.com/ggml-org/llama.cpp/security/advisories/GHSA-3p4r-fq3f-q74v
[enum-pr]: https://github.com/ggml-org/llama.cpp/pull/32641
[security]: https://github.com/ggml-org/llama.cpp/blob/19bc41dbb41e858eebc269b49ccdec1f0d28880c/SECURITY.md
[text-release]: https://github.com/ggml-org/llama.cpp/releases/tag/b12611
[draft-release]: https://github.com/ggml-org/llama.cpp/releases/tag/b12720
[release]: https://github.com/ggml-org/llama.cpp/releases/tag/v1.1.0
