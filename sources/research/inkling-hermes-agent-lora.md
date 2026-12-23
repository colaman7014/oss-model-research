# Inkling 2 Mini Hermes Agent LoRA：M4 Pro 本機選型

**值得試 13.38 MB 的 F16 GGUF adapter，不必先下載 16.95 GB 的合併 AD-Q4_K。** 本機 Jackrong DSFlash Q4_K_M 的架構、96 對張量名稱和維度都符合；Flint 則是不同架構，不能套用。這次只做靜態檢查，未下載完整權重、安裝 Hermes 或動服務。

## 來源、格式與資安

- [發布版][card]固定在 `9abe79568bf21dd60ca23ee98b8007c7b766fddc`，Apache-2.0。LoRA 以 23 個 SWE-bench 訓練任務做監督式微調，只改語言模型的 attention Q/K/V/O，rank 16、alpha 32。訓練底座是 [PEFT config][peft] 固定的 Unsloth `bnb-4bit`；公開成績使用 AtomicChat **Uncensored AD-IQ2_M + 外掛 LoRA 0.5**。三個已合併版本改用標準 AtomicChat 底座，其 `read_file`、`patch`、`terminal` 通過整合 smoke，未重跑整組 SWE／Terminal 評測。[版本][versions] · [合併驗證][baked]
- [固定檔案掃描][scan]：F16 adapter 與 PEFT safetensors 的 Protect AI、ClamAV 都是 `safe`，整體及 JFrog 是 `queued`、VirusTotal 是 `unscanned`。三個大 GGUF（IQ2 9.09 GB、IQ3 13.77 GB、Q4 16.95 GB）未經 ClamAV 或 VirusTotal 掃描；Protect AI 的 [`PAIT-GGUF-100`][pait] 只是發現內嵌 Jinja 且沒有匹配已知逃逸模式，非惡意程式判定。HF 的 ClamAV 只掃 [小於 2 GB 的檔案][av]。掃描不等於執行安全或模型行為可信。
- F16 adapter 預期 SHA-256 `17042da6481d0fcf2400c9985f54822d32cbf55c7cbe0b0d4d524c8565a4d6c2`；合併 AD-Q4_K 預期 `02a9c466189595fa70e8d6e390f645e418879bce3bdce872d78f2ab6980a4b7f`。[發布清單][sums]只證明比對時使用的預期值，未核對全檔。不要直接執行模型卡的遠端安裝管線或 `reproduction/` 腳本；[官方重現 launcher][episode]的本機 terminal/file 工具會實際寫檔、執行命令及記錄請求，工作目錄設定不等於沙箱。

## 發布結果如何解讀

| 配對題組 | Seed 3407：基底 → LoRA | Seed 5801：基底 → LoRA |
|---|---:|---:|
| SWE-bench Verified | 5/12 → 7/12 | 4/12 → 3/12 |
| Terminal-Bench 2.1 | 0/10 → 1/10 | 0/9 → 1/9 |

從兩份 [holdout-3407][a]／[holdout-5801][b] JSON 重算，兩邊均解出的六個 SWE episode（五件不同 issue）合計 19,146 → 12,655 輸出 token（−33.9%）、428.83 → 355.13 秒（−17.2%），工具呼叫 82 → 84。這不是全題組速度，也不是解碼 tok/s。Terminal 的兩個成功都指同一題；一個 verifier timeout 的配對被排除。結果不能證明整體成功率較高，也不能外推到 DSFlash、字母題或 omp。[配對報告][paired]

## 最小本機比較

1. 用最多 64 KiB 的 HTTP Range 讀 F16 GGUF 標頭，與本機 DSFlash Q4_K_M GGUF 描述比對：`inkling2_loop` 相同，192 個 LoRA 矩陣對應 96 對 A/B，底座具備全部名稱與符合的維度。已安裝的 llama.cpp b12774 提供 `--lora-scaled`，[載入器][loader]也檢查這些條件；但發布者測的是較新的 `db116548`，**未證實本機能載入、工具呼叫正確或套用後品質提升**。Flint 是 [獨立的 `flint` 架構](recursive-flint-m4pro.md)，保留為服務及參考，不套用此 adapter。
2. 獲准實測後，只取該 F16 adapter 並驗 SHA。隔離起同一 DSFlash Q4_K_M，先關投機解碼，用 scale 0 與 0.5 做配對，在一切其他設定等同下驗實際生成和工具回合。若測 omp，用隔離暫存 repo、無外連／無憑證的檔案及 shell 權限；測多檔案除錯與真實工具呼叫，量所有嘗試的通過率、上限／超時、token、工具數及整題耗時。整合 smoke 不代表工具任務通過。若要採用作者的 `none`／溫度 0.4，兩臂一起改，別直接對比先前 `high` 的跑分。

[card]: https://huggingface.co/AtomicChat/Inkling-2-Mini-Hermes-Agent-LoRA/blob/9abe79568bf21dd60ca23ee98b8007c7b766fddc/README.md
[peft]: https://huggingface.co/AtomicChat/Inkling-2-Mini-Hermes-Agent-LoRA/blob/9abe79568bf21dd60ca23ee98b8007c7b766fddc/adapter_config.json
[versions]: https://huggingface.co/AtomicChat/Inkling-2-Mini-Hermes-Agent-LoRA/blob/9abe79568bf21dd60ca23ee98b8007c7b766fddc/evaluation/versions.json
[baked]: https://huggingface.co/AtomicChat/Inkling-2-Mini-Hermes-Agent-LoRA/blob/9abe79568bf21dd60ca23ee98b8007c7b766fddc/evaluation/baked-standard.json
[paired]: https://huggingface.co/AtomicChat/Inkling-2-Mini-Hermes-Agent-LoRA/blob/9abe79568bf21dd60ca23ee98b8007c7b766fddc/evaluation/paired.md
[a]: https://huggingface.co/AtomicChat/Inkling-2-Mini-Hermes-Agent-LoRA/blob/9abe79568bf21dd60ca23ee98b8007c7b766fddc/evaluation/holdout-3407.json
[b]: https://huggingface.co/AtomicChat/Inkling-2-Mini-Hermes-Agent-LoRA/blob/9abe79568bf21dd60ca23ee98b8007c7b766fddc/evaluation/holdout-5801.json
[scan]: https://huggingface.co/api/models/AtomicChat/Inkling-2-Mini-Hermes-Agent-LoRA/tree/9abe79568bf21dd60ca23ee98b8007c7b766fddc?recursive=true&expand=true
[pait]: https://insights-db.paloaltonetworks.com/knowledge-base/deserialization-threats/PAIT-GGUF-100
[av]: https://huggingface.co/docs/hub/en/security-malware
[sums]: https://huggingface.co/AtomicChat/Inkling-2-Mini-Hermes-Agent-LoRA/blob/9abe79568bf21dd60ca23ee98b8007c7b766fddc/SHA256SUMS
[episode]: https://huggingface.co/AtomicChat/Inkling-2-Mini-Hermes-Agent-LoRA/blob/9abe79568bf21dd60ca23ee98b8007c7b766fddc/reproduction/episode.py
[loader]: https://github.com/ggml-org/llama.cpp/blob/171527522/src/llama-adapter.cpp#L200-L374
