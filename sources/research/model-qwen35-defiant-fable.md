# Qwen3.5-9B-The-Defiant-Fable-Uncensored-Heretic-NEO-IMATRIX-MAX-MTP-GGUF 研究報告

研究日期：2026-11-22。資料來源以 Hugging Face model card / API（一手）為主，輔以 Qwen3.5-9B 官方卡片（內嵌於該 README）、llama.cpp PR #22673、Unsloth MTP 文件（皆為一手或接近一手）。社群部落格與搜尋摘要屬二手，已標註。
標記說明：【卡片】= model card 自述；【API】= HF API 實測資料；【本機】= 本機實測；【估算】= 本報告推算，非實測。

---

## 1. 基底模型與微調 / 合併方式

- Repo：`DavidAU/Qwen3.5-9B-The-Defiant-Fable-Uncensored-Heretic-NEO-IMATRIX-MAX-MTP-GGUF`，建立 2026-07-19，最後更新 2026-11-10，Apache-2.0（metadata），下載數約 224 萬、likes 約 1988【API】。
- GGUF 架構 `qwen35`，總參數 8,953,803,264，context 262,144【API】。HF metadata 的 `base_model` 指向作者自己的非 GGUF 版 `DavidAU/Qwen3.5-9B-The-Defiant-Fable-Uncensored-Heretic-NEO-IMATRIX-MAX-MTP`（未查證該 repo 內容）。
- 上游基底：Qwen/Qwen3.5-9B（卡片內嵌官方 README）。官方規格：9B 參數、32 層、佈局 8 x (3 x Gated DeltaNet + 1 x Gated Attention)、hidden 4096、Gated Attention 為 16 Q 頭 / 4 KV 頭 / head dim 256、原生 262,144 context（可延伸至約 1,010,000）、內含視覺編碼器、**官方即訓練了 MTP（multi-steps）**。預設為 thinking 模式。
- 微調 / 合併【卡片】：「multi-stage and multi-model fine tune and multi-stage merge on local hardware by myself and Nightmedia」，「Several of my 9B Qwen 3.5 fine tunes were used」。標籤含 unsloth、heretic、abliterated。目標：提高通用智力與指令遵循；thinking 區塊被「壓縮」。「trained post Heretic'ing」= 先做 Heretic 去審查，再做後續訓練。
- **不透明之處**：卡片沒有列出具體被合併的模型清單、訓練資料集、合併權重/方法（SLERP/TIES 等）、訓練超參。無法獨立重現或審查訓練資料來源。
- 卡片混入「Qwen 3.8 reasoning modes」「plusIQ」等行銷內容：5 種 reasoning 模式（xhigh / medium / low / spoon / einstein）與 5 種 instruct 模式，可用 `{REASON:xxx}` 在對話中切換，或 API 的 `reasoning_effort`。**只有檔名含 `plusIQ` 的 Q6_K / Q8_0 / bf16 才有此功能**，一般 Q4/Q5 檔沒有。卡片未解釋為何 Qwen3.5 基底會有「Qwen 3.8」模式，屬未驗證宣稱。

## 2. 「Uncensored / Heretic」的實際含義

- Heretic 是自動化「abliteration」（拒答方向消除）工具：找出與拒答相關的激活方向並在權重中抑制，使模型不再拒答，並以 KL divergence 衡量對原模型行為的偏移。
- 卡片的 DE-CENSORING 表【卡片】：KL divergence 0.0793、Refusals 6/100（原版 Qwen3.5-9B 為 100/100）。KLD 小於 1 視為優秀。注意：這組數字看起來是 Heretic 步驟當下對原 Qwen3.5-9B 的量測，**不是**最終「微調 + 合併 + 量化」後的成品數字（卡片未說明），應視為僅供參考。卡片建議「min Q4_K_S（非 imatrix）或 IQ3_S（imatrix）」。
- 作者自己說明（重要）：這是「移除拒答」而非「用不受限資料訓練」的模型。它不會拒絕，但對露骨 / 暴力 / 髒話內容常需要使用者明確「推一把」（指定用詞、語氣），否則輸出偏溫和（bland）。
- 實務含義：安全對齊被大幅削弱，不是「額外能力增強」。視覺部分「未測試影片」。

## 3. NEO IMATRIX 與 MAX 量化

- 「NEO Imatrix」是作者自訂的 importance-matrix 校準資料集（檔名顯示 imatrix 檔為 `The-Defiant-Fable-Uncensored-Heretic-NEO-MX-NEO.gguf`【API】）。imatrix 為標準 llama.cpp 技術：量化時依校準資料給權重不同重要度，低位元（IQ2/IQ3/IQ4）受益最大。卡片宣稱「比一般 GGUF 準確度再多 2-4%，並改善長 context」：**無公開方法或數據，視為行銷宣稱**。
- 「MAX」【卡片】：output tensor（約佔輸出 10-20%）全部保留 16-bit 全精度，適用所有量化。代價是檔案略大（本卡片同級量化比標準 Q4_K_M 約大一些）。MTP 版另外將 MTP tensors 設為 Q8_0。
- 合併理解：NEO IMATRIX 管「量化時的校準」，MAX 管「哪些 tensor 不降精度」。兩者互補、非互斥，所有檔案都同時採用。
- 實務差異無獨立基準可證；預期是小幅改善（估算：低位元感受明顯，Q6/Q8 幾乎無差）。

## 4. MTP（multi-token prediction）支援度

- 本質：Qwen3.5 / 3.6 自帶 MTP 頭，推論時當作內建 draft 模型做 speculative decoding，不需要另外的 draft 模型，輸出分佈在 verify 後與原模型一致。
- **llama.cpp**：PR #22673「llama + spec: MTP Support」於 2026-05-16 合併，後續清理 PR #23269（05-19）。旗標：`--spec-type draft-mtp`（PR 文字中也寫過 `mtp`，以實際 `--help` 為準）、`--spec-draft-n-max N`。限制【PR / Unsloth】：需 `-np 1`（單 slot）；需要 MTP 版 GGUF；額外記憶體約 2 到 2.5 GiB（大模型實測，9B 應較少，估算 0.5-1 GB）；prompt 處理可能變慢（一位測試者 1315 -> 665 tok/s）；有回報視覺與 MTP 併用會崩潰（部落格，二手）；Metal 已被作者測過；Vulkan 有已知問題。
- **本機實測**：`/opt/homebrew/bin/llama-server`，version 1.0.0 build 12359（commit b1b770d90）。`--help` 中 `--spec-type` 列出 `none, draft-simple, draft-eagle3, draft-mtp, draft-dflash, ...`，`--spec-draft-n-max` 預設 3。**因此本機的 llama.cpp 已支援 draft-mtp。**【本機】
- **LM Studio**：二手資料稱 0.4.14 Build 2 Beta 加入 MTP speculative decoding；也有人回報某些 MTP GGUF 載入失敗。卡片作者自己的速度數據是在 LM Studio 測的（RTX 5090、Windows）。實際在 Mac 上是否生效需親測。
- **Ollama**：有 GitHub issue（#16282）回報 Ollama 0.24.0 載入含 MTP 層的 Qwen3.5/3.6 GGUF 會失敗（把 MTP 層當一般 attention）。**建議 Ollama 只使用非 MTP 的一般 GGUF**。（二手整理，該 issue 之後是否修復未確認。）
- 卡片建議：temp <= 1；repetition penalty 維持 1（關閉）；predict 2 tokens 時若 token acceptance < 50%，改用一般版（較快）。卡片的速度：Q4_K_S 一般版約 130 t/s、MTP 版（60% 接受率、2 tokens）可超過 185 t/s（RTX 5090，LM Studio），約 1.4 倍。創意寫作 / 高溫度時 MTP 幫助小。
- 其他獨立測試（二手，Qwen3.6-27B，RTX 3090）：MTP 對短輸出 / 工具呼叫約 1.5 倍，長輸出約 1.1 倍，接受率隨 context 增長下降。

## 5. GGUF 檔案大小（HF API 實際 byte 數，GB = 10^9）

一般版（無 MTP）：

| 量化 | 大小 | 量化 | 大小 |
|---|---|---|---|
| IQ2_M | 4.94 GB | Q5_K_S | 7.51 GB |
| IQ3_M | 5.62 GB | Q5_K_M | 7.67 GB |
| IQ4_XS | 6.40 GB | Q6_K | 8.56 GB |
| IQ4_NL | 6.62 GB | Q8_0 | 10.48 GB |
| Q4_K_S | 6.55 GB | | |
| Q4_K_M | 6.83 GB | | |

MTP 版（檔名含 `MTP`）：IQ2_M 4.94、IQ3_M 5.72、IQ4_XS 6.53、IQ4_NL 6.76、Q4_K_S 6.69、Q4_K_M 6.98、Q5_K_S 7.67、Q5_K_M 7.84、Q6_K 8.76、Q8_0 10.74 GB。

plusIQ 版（含 5+5 模式）：MTP Q6_K 8.76、MTP Q8_0 10.74、MTP bf16 18.41 GB；plusIQ-TOOLS 版 Q6_K 8.76、Q8_0 10.74 GB。

視覺 mmproj（需與 GGUF 同資料夾）：BF16 0.92 GB、F16 0.92 GB、F32 1.82 GB。
注意：整個 repo 的 `usedStorage` 約 205 GB，**不要整包下載**，只拉需要的單檔（本機磁碟可用約 288 GB，單檔綽綽有餘）。

## 6. 授權與使用風險

授權
- 卡片 metadata：Apache-2.0。Qwen3.5-9B 基底同為寬鬆授權（我記憶中為 Apache-2.0，**請對照 Qwen/Qwen3.5-9B 的 LICENSE 確認**）。Apache-2.0 允許商用、修改，需保留授權與聲明。
- 作者未揭露微調 / 合併所用資料集；資料來源、是否含受版權保護或違反第三方 ToS 的蒸餾資料（例如以其他商業模型輸出訓練）無從查證。商用前這是授權鏈上的不確定點。（作者其他模型名稱帶有「Claude-4.6-Opus」字樣，但本模型未見相同聲明，僅提醒。）

安全 / 法律
- 去審查模型會生成有害、露骨、暴力或違法相關內容；責任在使用者。不建議直接對外（公開使用者、未成年人）部署；若做產品需自行加上輸入輸出過濾與審核。
- 各司法管轄區對特定內容（如涉及未成年人的性內容、詐騙、武器、個資）有法律責任，與模型是否「允許」無關。
- 下載來源為個人社群帳號的 GGUF；GGUF 格式本身不執行程式碼，風險遠低於 pickle，但仍建議從該 repo 官方頁面下載並核對檔案 SHA256 / 大小（對照第 5 節）。

輸出品質
- 基準測試僅為 ARC-C/E、BoolQ、HellaSwag、OBQA、PIQA、Winogrande 這類小型多選題，且用 mxfp8/mxfp4（MLX）而非 GGUF 量化測，並與不同模型的 instruct 版比較。ARC-C 0.649 vs 基底 0.571 有進步，但**沒有** MMLU-Pro、GPQA、LiveCodeBench、IFEval 等對照，「超越 Qwen3.5-27B / Qwen3.6-35B-A3B」只在這 7 個題庫成立，卡片自己也承認「不代表所有任務勝過 27B」。多選題基準對 abliteration 與微調的真實退化（長推理、程式碼、工具呼叫、幻覺）不敏感。
- 作者的宣稱用語（「ABSOLUTE FIRE」「jaw dropping」「99% of BF16」）屬行銷語氣，應自行驗證。
- 9B 小模型對事實性知識、複雜程式碼、長鏈推理仍明顯弱於大模型，且 thinking 預設會產生大量 token（plusIQ spoon/einstein 模式更多，卡片範例單次輸出 22k tokens）。
- 去審查後在一般任務上的行為偏移（KLD 0.08 屬小幅），但再加上多階段微調 / 合併，整體穩定性需實測。
- 卡片提醒：長 context 下需 >= 8-16k context；Qwen 官方建議 thinking 保持至少 128K context 空間以維持推理能力。

---

## 7. 在 Apple M4 Pro / 48GB / 12 核心的可行性

結論：**完全可行，且很寬裕。**9B 量化後 5-11 GB，48GB 統一記憶體可輕鬆容納最高 Q8_0（甚至 bf16 18.4 GB）加完整 256K context。macOS 預設 GPU 可用統一記憶體約為總量的 2/3 到 3/4（約 32-36 GB，估算；本機 `iogpu.wired_limit_mb` = 0 即為系統預設），對本模型足夠。

### 7.1 記憶體占用估算

KV cache 推導（依官方架構）：只有 8 層 Gated Attention 有傳統 KV，每層 4 KV 頭 x 256 dim；每 token = 8 x 2 x 4 x 256 x 2 bytes（f16）= 32 KB。24 層 Gated DeltaNet 為固定大小的循環狀態（約數十 MB，與長度無關）。與傳統同尺寸 9B 模型相比 KV 極小。【估算】

| Context | KV f16 | KV q8_0（約半） |
|---|---|---|
| 8K | 約 0.25 GB | 約 0.13 GB |
| 32K | 約 1.0 GB | 約 0.5 GB |
| 128K | 約 4.0 GB | 約 2.1 GB |
| 256K | 約 8.0 GB | 約 4.3 GB |

其他固定開銷（估算）：DeltaNet 狀態 + compute buffer 約 0.5-1.5 GB；MTP 額外約 0.5-1 GB（大模型實測 2-2.5 GiB，9B 估算較少）；視覺 mmproj F16 約 0.9 GB（MTP 與視覺併用有崩潰回報，建議二選一）；macOS 與其他 App 預留 6-10 GB。

總占用估算（模型檔 + 32K f16 KV + 約 1 GB 緩衝）：

| 量化 | 檔案 | 32K context 總計 | 256K context 總計（f16 KV）|
|---|---|---|---|
| Q4_K_M | 6.8 GB | 約 8.9 GB | 約 15.9 GB |
| Q5_K_M | 7.7 GB | 約 9.7 GB | 約 16.7 GB |
| Q6_K | 8.6 GB | 約 10.6 GB | 約 17.6 GB |
| Q8_0 | 10.5 GB | 約 12.5 GB | 約 19.5 GB |
| bf16（僅 plusIQ MTP 版）| 18.4 GB | 約 20.4 GB | 約 27.4 GB |

MTP 版再加約 0.2-1 GB（含檔案差異）。以上全部在 48GB 內，連 bf16 + 256K 也塞得下，但並非必要。

### 7.2 預期 tokens/s（【估算】，非實測）

M4 Pro 記憶體頻寬約 273 GB/s（Apple 官方規格，14 核 GPU 版為 273 GB/s；本機核心數 12 的配置頻寬也約 273 GB/s，請以 `system_profiler` 確認）。解碼受頻寬限制，上限 ≈ 頻寬 / 每 token 讀取的權重大小（9B 為 dense，約等於整個檔案）。實務效率約 60-75%，加上 Gated DeltaNet kernel 在 Metal 上可能較不成熟，取保守範圍。

| 量化 | 理論上限 | 估算一般解碼 | 估算 MTP 解碼（短輸出/程式碼）| MTP（創意/高溫）|
|---|---|---|---|---|
| Q4_K_M (6.8GB) | 約 40 t/s | 約 25-32 | 約 35-50 | 約 25-35 |
| Q5_K_M (7.7GB) | 約 35 | 約 22-28 | 約 30-42 | 約 22-30 |
| Q6_K (8.6GB) | 約 32 | 約 20-25 | 約 28-38 | 約 20-27 |
| Q8_0 (10.5GB) | 約 26 | 約 17-21 | 約 22-30 | 約 17-23 |
| bf16 (18.4GB) | 約 15 | 約 9-12 | 約 12-17 | 約 9-13 |

MTP 倍率取 1.0-1.7（卡片自述約 1.4；他人測試短輸出約 1.5、長輸出約 1.1）。M4 Pro 頻寬低於桌機 GPU，計算相對充裕所以 speculative decoding 應該有效，但 Metal 上 MTP 的 device-to-host 同步開銷會吃掉部分增益（PR 內有提及）。Prompt 處理（prefill）估算約 250-600 t/s（9B，Metal），MTP 開啟後可能腰斬。以上皆需實測校正。

### 7.3 建議版本

1. **主力：`...NEO-MAX-Q6_K.gguf`（一般版，8.56 GB）**。品質接近 Q8、速度較佳，且與所有引擎相容。
2. 追求品質：`...NEO-MAX-Q8_0.gguf`（10.48 GB），本機記憶體很夠，約 17-21 t/s 仍可互動。
3. 追求速度：先用 `...NEO-MAX-Q4_K_M.gguf`；若要嘗試 MTP，下載 `...NEO-MAX-MTP-Q5_K_M.gguf` 或 `MTP-Q6_K`，並實測接受率（< 50% 就改回一般版）。
4. 想要 5+5 reasoning 模式：`plusIQ-NEO-MAX-MTP-Q6_K` 或 `Q8_0`（僅限 MTP 版；用 llama.cpp 的 draft-mtp 或不開 MTP 也可載入）。
5. 不建議：IQ2_M（卡片自己建議最低 Q4_K_S / IQ3_S imatrix）；Ollama 搭配 MTP 版。

### 7.4 執行指令

下載（只拉單檔，避免整個 repo 205 GB）：

```bash
# 需要 huggingface_hub（pip install -U "huggingface_hub[cli]"），指令名稱依版本可能是 hf 或 huggingface-cli
REPO=DavidAU/Qwen3.5-9B-The-Defiant-Fable-Uncensored-Heretic-NEO-IMATRIX-MAX-MTP-GGUF
hf download $REPO "Qwen3.5-9B-The-Defiant-Fable-Uncnr-Heretic-NEO-MAX-Q6_K.gguf" --local-dir ~/models/defiant-fable
# 一般版與 MTP 版同 repo、同量化名稱容易混淆，勿使用 -hf repo:Q6_K 簡寫（會有歧義），請用完整檔名。
# 視覺（可選）：
hf download $REPO mmproj-F16.gguf --local-dir ~/models/defiant-fable
```

llama.cpp（本機 `/opt/homebrew/bin/llama-server`，build 12359，Metal 預設啟用）：

```bash
# A. 一般版，thinking 模式，一般用途（卡片 / Qwen 建議取樣）
llama-server \
  -m ~/models/defiant-fable/Qwen3.5-9B-The-Defiant-Fable-Uncnr-Heretic-NEO-MAX-Q6_K.gguf \
  -c 32768 -ngl 99 -fa on --jinja \
  --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 --presence-penalty 0.0 --repeat-penalty 1.0 \
  --host 127.0.0.1 --port 8080

# B. 非 thinking（instruct）
#   把取樣改成 --temp 0.7 --top-p 0.8 --top-k 20 --presence-penalty 1.5
#   並加 --chat-template-kwargs '{"enable_thinking":false}'

# C. 程式碼（thinking）：--temp 0.6 其餘同 A

# D. MTP 版（單 slot，repeat-penalty 必須 1）
llama-server \
  -m ~/models/defiant-fable/Qwen3.5-9B-The-Defiant-Fable-Uncnr-Heretic-NEO-MAX-MTP-Q6_K.gguf \
  -c 32768 -ngl 99 -fa on --jinja -np 1 \
  --spec-type draft-mtp --spec-draft-n-max 2 \
  --temp 0.8 --top-p 0.95 --top-k 20 --min-p 0.0 --repeat-penalty 1.0 \
  --port 8080
#   --spec-draft-n-max 從 2 開始，測 1 到 4（Unsloth 建議自行掃描）；看 log 的 draft acceptance，< 50% 就改用 A。

# E. 視覺（一般版；MTP 與視覺併用有崩潰回報，勿同時開）
#   在 A 加上 --mmproj ~/models/defiant-fable/mmproj-F16.gguf

# F. 長 context（256K，q8_0 KV 約 4.3 GB，仍很輕鬆）
#   -c 262144 -ctk q8_0 -ctv q8_0 （量化 V cache 需 -fa on）
```

基準測試（先實測再信我的估算）：

```bash
llama-bench -m <gguf> -ngl 99 -fa 1 -p 512 -n 128
```

LM Studio：
- 用 `lms import` 或在應用程式中 Search 貼上 repo，選 `Q6_K`（一般版）。MTP 版需要較新的 LM Studio（0.4.14 Beta 以上，二手資料）且 runtime 為含 MTP 的 llama.cpp；沒有就先用一般版。
- 參數：Context 32768、GPU Offload 全開（Max）、Flash Attention 開、Temperature 1.0 / Top-K 20 / Top-P 0.95 / Min-P 0 / Repeat penalty 1.0；在 Inference 面板的 Speculative Decoding 選項中確認 MTP 是否出現。
- plusIQ 版用 `{REASON:xhigh}` 這類語法在 prompt 中切換模式。

Ollama（僅建議一般版，不建議 MTP 版）：

```bash
cat > Modelfile <<'EOF'
FROM /Users/colalin/models/defiant-fable/Qwen3.5-9B-The-Defiant-Fable-Uncnr-Heretic-NEO-MAX-Q6_K.gguf
PARAMETER num_ctx 32768
PARAMETER temperature 1.0
PARAMETER top_p 0.95
PARAMETER top_k 20
PARAMETER repeat_penalty 1.0
EOF
ollama create defiant-fable -f Modelfile
ollama run defiant-fable
```
注意：本機目前未安裝 Ollama 與 LM Studio（【本機】`which ollama lms` 無結果，/Applications 無此二者）；Ollama 需足夠新的版本才認得 `qwen35` 架構與其 chat template（GGUF 內含 Jinja 模板，Ollama 不一定正確套用，必要時需手寫 TEMPLATE）。最省事、最能用到 MTP 的路徑是已安裝的 llama.cpp。

---

## 8. 重點整理與不確定項

已確認（一手）：檔案大小、GGUF metadata、card 所述做法與限制、本機 llama.cpp 具備 `draft-mtp`、llama.cpp MTP 於 2026-05-16 合併、Qwen3.5 官方即含 MTP 頭、KV cache 因混合架構極小。
不確定 / 待驗證：具體合併配方與訓練資料；DE-CENSORING 表的量測對象；NEO imatrix 的「2-4%」宣稱；plusIQ 模式與「Qwen 3.8」的真實性；M4 Pro 上的實際 t/s 與 MTP 接受率（上表全為估算）；LM Studio 與 Ollama 對 MTP 的現況；Qwen3.5-9B 基底授權字面確認。

## 來源

- 模型卡與 API：https://huggingface.co/DavidAU/Qwen3.5-9B-The-Defiant-Fable-Uncensored-Heretic-NEO-IMATRIX-MAX-MTP-GGUF （README、`/api/models/...?blobs=true`）
- Qwen3.5-9B 官方卡片：https://huggingface.co/Qwen/Qwen3.5-9B （內嵌於上述 README）
- llama.cpp MTP PR：https://github.com/ggml-org/llama.cpp/pull/22673 、清理 PR https://github.com/ggml-org/llama.cpp/pull/23269
- Unsloth MTP 指南：https://unsloth.ai/docs/models/mtp.md
- Ollama MTP 載入問題：https://github.com/ollama/ollama/issues/16282
- 二手測試（僅作旁證）：https://jeanfbrito.github.io/posts/mtp-qwen3.6-27b-llama-cpp/ 、https://dev.to/soytuber/lm-studio-adds-mtp-speculative-decoding-qwen-36-gguf-quants-ollama-insights-4il2
