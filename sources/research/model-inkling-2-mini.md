# Inkling 2 Mini 研究報告(含 M4 Pro 48GB 可行性評估)

調查日期:2026-11-22。標註「估算」者為本人推算,非官方數字。

## 0. 來源與可信度
- 一手:HF model card(README)、config.json、HF API 檔案清單(safetensors 參數統計)、HF 官方 blog `huggingface.co/blog/inkling2mini`、vLLM 官方 recipe、Unsloth 官方文件。
- 量化版本(unsloth / ggml-org / mlx-community 等)是各 repo 的檔案大小,直接取自 HF API;其中 ggml-org 與 mlx-community 在 blog 中被點名,Unsloth 在 model card 中被點名。其餘第三方量化(pipenetwork 等)不屬官方,僅供參考。
- 官方沒有提供任何 Mac 的 tokens/s 數字(blog 的 Mac 數字只有 M4 Max 動畫錄影,不是推論速度)。**所有速度均為估算。**

## 1. 模型概要
| 項目 | 內容 |
|---|---|
| 發布 | Thinking Machines Lab,2026-11-20 |
| 類型 | 多模態(文字+圖片輸入,文字輸出)自迴歸「looped transformer」 |
| 授權 | Apache 2.0(另有 Model Acceptable Use Policy 連結) |
| 參數量 | 總 26.4B、啟用 3.4B;因中間層重複 3 次,每多一輪約 +1.0B,有效啟用約 5.4B/token |
| Context | 最高 1M tokens(config:model_max_length=1,048,576) |
| 語言 | 英文為主,另有多語;card 自承中文會有措辭截斷、中英夾雜 |

## 2. 架構(card + config.json)
- 24 層 decoder-only,hidden 2304,sparse MoE:128 routed experts、每 token 選 8、無 shared expert,expert intermediate 1152。
- Looped:第 0–5 層跑 1 次,第 6–17 層(12 層,權重共用)跑 3 次,第 18–23 層跑 1 次,共 48 次 layer 運算。各 pass 之間有 gating 控制器傳遞訊息;每次 visit 有獨立的 KV 與 short-conv 狀態。
- 注意力:24 Q heads / 8 KV heads / head_dim 128;混合式,每 6 層為 5 層 sliding window(1024)+1 層 full attention(全域層為第 5、11、17、23 層)。
- 視覺:23 層 ViT(hidden 1024)+ projector;另有 MTP 模組(mtp.safetensors,約 0.64GB)與 DSpark 推測解碼 drafter。
- 原生權重精度:混合 NVFP4 + MXFP8(modelopt 量化),單一 checkpoint 約 19.5GB(safetensors)。
- 已知限制(card):易陷入重複推理迴圈(建議限制 output tokens 與 agent turns)、小模型事實知識弱、agent 可靠度較差可能做破壞性操作、compute/token 高於 active 參數所示、本地 runtime 對 looped 模型支援尚新、速度因 runtime 而異。

## 3. 訓練
Card 僅概述:資料含文字、圖片、影片,來源為公開網路資料、第三方授權、內部生成與合成資料,經去重與品質過濾;另做了額外一階段 on-policy distillation 對齊訓練(同 Inkling 2 Small)。**未公開**資料量、token 數、算力、訓練階段細節。

## 4. Benchmark(model card 自報;對手:Gemma 4 31B / Muse Glimmer / Qwen3.8-27B / Nemotron 3.5 Super VL)
| 項目 | Inkling 2 Mini | Qwen3.8-27B |
|---|---|---|
| AA Index v5.0 | 20.1 | 20.1 |
| SWEBench Verified(bash only) | 79.2% | 77.8% |
| SWEBench Pro v2 Hard | 77.9% | 73.8% |
| Terminal Bench v2.1 | 71.6% | 73.0% |
| BrowseComp(含 compaction) | 79.0% | 61.6% |
| MCP Atlas | 82.7% | 77.3% |
| MMMU Pro | 74.9% | 76.3% |
| ARC-AGI v1 / v2 | 84.5 / 49.3% | 87.5 / 42.4% |
| LongBench v2 | 66.9% | 52.3% |
| MRCR v2 8-needle 256K–512K | 46.4% | 38.0% |
| HLE-Diamond | 15.2% | 15.3% |
| AA-Omniscience 分數 | -8.6 | -6.4 |

這些皆為廠商自報,評測設定(harness、reasoning effort)不一,宜自行驗證。

## 5. 支援的推論框架(官方)
- **transformers**:`AutoModelForMultimodalLM` + `AutoProcessor`(HF blog)。需 checkpoint 對應的新版 transformers(未查證確切版本號)。
- **llama.cpp**:官方 blog 建議 `llama serve -hf ggml-org/Inkling-2-Mini-GGUF:IQ4_NL`(或 `:Q8_0`)。Unsloth 指出 looped GGUF 格式需其自訂 build `b12588-mix-c0c3de8`,mainline 需用 repo 內 `Mainline_Support` 資料夾的檔案(版本相容性請以實際為準)。
- **MLX**:HF blog 稱已併入 mlx-lm,量化版放在 mlx-community。blog 範例:`mlx_lm generate --model thinkingmachines/Inkling-2-Mini --image image.jpg --prompt "..." -m 1000`。
- **vLLM**:官方 recipe,需 >= 0.35.0(未發布,用 nightly 或 `vllm/vllm-openai:inkling-2-mini`);硬體為 NVIDIA(Blackwell、Hopper、DGX Spark),**不支援 Mac**。
- 其他:SGLang、TokenSpeed、NVIDIA Dynamo、Unsloth、Llama App、Ollama、Exo Labs(Apple silicon)。Card 明文支援「Apple silicon 32GB 以上」。

## 6. GGUF / MLX 量化版本與大小(取自 HF API,GB = 10^9 bytes)
### GGUF(ggml-org,官方 blog 指定)
| 檔案 | 大小 |
|---|---|
| IQ4_NL | 17.63 GB |
| Q8_0 | 27.82 GB |
| BF16 | 52.23 GB |
| mmproj(Q8_0 / BF16) | 0.35 / 0.64 GB |

### GGUF(unsloth,card 點名)
IQ1_S 7.76 / IQ1_M 8.02 / IQ2_XXS 8.49 / Q2_K_XL 9.14 / IQ3_XXS 11.66 / Q3_K_XL 13.63 / Q4_K_M 16.61 / IQ4_XS 15.73 / **Q4_K_XL 17.63(Unsloth 推薦)** / Q8_K_XL 22.87;mmproj-F16 0.64;DSpark drafter(Q8_0)0.4 GB。
Unsloth 的 KLD 對 Q8_K_XL:Q4_K_XL 0.0107(top-token 一致 98.0%)、Q3_K_XL 0.0174(96.3%)、IQ2_XXS 0.0726(90.6%)、IQ1_S 0.0911(89.4%)。
(其他第三方 GGUF 還有 bartowski、lmstudio-community 等,未逐一核對。)

### MLX(HF 上的 safetensors 總大小)
- mlx-community/Inkling-2-Mini-4bit:約 17.3 GB
- mlx-community/Inkling-2-Mini-oQ4e-mtp:約 16.9 GB(含 mtp 0.64 GB)
- 非官方:pipenetwork/…-MLX-8bit 約 18.1 GB、…-MLX-bf16 約 17.6 GB。後者標示「bf16」卻只有 17.6GB,遠小於 26.4B×2 bytes=約 52GB,標籤很可能不實(推測仍保留原 FP4/FP8 的專家權重),不建議採信。
- 原生 HF checkpoint(NVFP4+MXFP8):19.5 GB。

## 7. 本機評估:Apple M4 Pro / 48GB / 12 核 / 磁碟 288GB 可用
前提:macOS 預設 GPU 可用(wired)上限約為記憶體 75%,即約 36GB(估算;可用 `sudo sysctl iogpu.wired_limit_mb=...` 調高,需自行承擔風險)。M4 Pro 記憶體頻寬 273 GB/s(Apple 規格)。

### 7.1 KV cache 估算(**估算,依 config 推導**)
- 全域注意力層 4 層(5/11/17/23),其中第 11、17 層在迴圈內各 visit 3 次,總計 8 次 visit;每次 visit 每 token KV = 2×8 heads×128 dim = 2048 值。
- BF16/F16 KV:約 32 KB/token,即 8K≈0.26GB、32K≈1.0GB、128K≈4.2GB、256K≈8.4GB、1M≈33GB。q8_0 KV 約減半。
- 局部層 visit 約 38 次、窗口 1024:固定約 0.15GB,幾乎可忽略。
- 參考:vLLM recipe 稱 GB200 單卡 1M context 約可同時 1.8 個請求,表示實際 KV 可能比上述推導大(或含其他開銷);另 H100/DGX Spark 上限 262,144 tokens。故下表 KV 請視為下限,並預留 1.5 倍餘裕。

### 7.2 各量化等級可行性(權重 + 32K KV + 緩衝約 2GB,**估算**)
| 量化 | 權重 | 約總佔用 | 48GB 可行? | 預期 tokens/s(估算) |
|---|---|---|---|---|
| Q3_K_XL(unsloth) | 13.6 GB | ~17 GB | 輕鬆 | 35–55 |
| Q4_K_XL / MLX 4bit / IQ4_NL | 17.3–17.6 GB | ~21 GB(128K ctx 約 25GB) | 輕鬆,**推薦** | 25–45 |
| Q8_0(ggml-org) | 27.8 GB | ~31 GB(128K ctx 約 35GB) | 可行但逼近 36GB wired 預設上限;長 context 需調高上限 | 14–25 |
| Q8_K_XL(unsloth) | 22.9 GB | ~26 GB | 可行 | 18–30 |
| BF16 GGUF | 52.2 GB | >55 GB | **不可行**(超過實體記憶體) | — |

速度推算方式(估算):解碼受記憶體頻寬限制,每 token 需讀取約 5.4B 有效啟用參數(三次 pass 各自路由不同專家)。4-bit 約 3GB/token → 理論上限約 90 t/s,實際取 30–50% 效率;8-bit 約 5.7GB/token → 理論約 48 t/s。looped 模型的 runtime 支援仍新、MoE 在 Metal 的效率不一,實測可能落在範圍外。prefill 速度(估算)數百至上千 tokens/s,與實作相關。M4 Pro 頻寬約為 M4 Max 的一半,不應套用 Max 的數字。DSpark 推測解碼(llama.cpp 支援,drafter 0.4GB)可能提升解碼速度,但在 Mac 的實際增益未見官方數字。

磁碟:建議只下載單一量化(約 17–28GB),288GB 充足;全部量化版本都下載也不會超過。

### 7.3 建議跑法(依序)
**A. MLX(Apple silicon 原生,首選)**
```bash
python3 -m venv ~/venvs/mlx && source ~/venvs/mlx/bin/activate
pip install -U mlx-lm mlx-vlm   # 需含 Inkling 支援的版本;若報 unsupported model_type 再改裝 git 最新版
mlx_lm generate --model mlx-community/Inkling-2-Mini-4bit \
  --prompt "用繁體中文簡介 looped transformer" -m 512 --temp 1.0 --top-p 1.0
mlx_lm server --model mlx-community/Inkling-2-Mini-4bit --port 8080   # OpenAI 相容 API
# 圖片輸入依 blog:--image image.jpg(實際子命令請依已安裝版本的 --help)
```
若要含 MTP 的版本可試 `mlx-community/Inkling-2-Mini-oQ4e-mtp`(是否在 mlx-lm 啟用 MTP 加速未查證)。

**B. llama.cpp(GGUF)**
```bash
# 官方 blog 寫法(需支援 looped 的新版 llama.cpp)
llama serve -hf ggml-org/Inkling-2-Mini-GGUF:IQ4_NL
# 或 Unsloth 寫法(需其 build 或 Mainline_Support 檔案)
hf download unsloth/Inkling-2-Mini-GGUF Inkling-2-Mini-UD-Q4_K_XL.gguf mmproj-F16.gguf \
  dspark-Inkling-2-Mini-Q8_0.gguf --local-dir ~/models/Inkling-2-Mini-GGUF
llama-server --model ~/models/Inkling-2-Mini-GGUF/Inkling-2-Mini-UD-Q4_K_XL.gguf \
  --mmproj ~/models/Inkling-2-Mini-GGUF/mmproj-F16.gguf \
  --model-draft ~/models/Inkling-2-Mini-GGUF/dspark-Inkling-2-Mini-Q8_0.gguf \
  --spec-type draft-dspark --spec-draft-n-max 3 --n-gpu-layers-draft 99 \
  --jinja --ctx-size 32768 --n-gpu-layers 99 --parallel 1 \
  --temp 1.0 --top-p 1.0 --top-k 0 --min-p 0.0 --host 127.0.0.1 --port 8080
```
需要更長 context 時把 `--ctx-size` 調到 131072,並可加 `--cache-type-k q8_0 --cache-type-v q8_0` 省 KV(未驗證與 looped 架構的相容性)。

**C. 不建議**:vLLM(官方僅支援 NVIDIA GPU);transformers 原生權重為 NVFP4/MXFP8,Mac 的 MPS 路徑未見官方支援,不建議。

### 7.4 使用建議
- 取樣參數(Unsloth):temperature 1.0、top-p 1.0、top-k 0、min-p 0。
- 以 reasoning_effort 控制思考量(none/minimal/low/medium/high/xhigh/max,預設 0.9);即使最低也不會完全關閉推理。
- 限制 max tokens 與 agent turns 以防推理迴圈;中文輸出品質可能不穩;agent 場景務必沙箱化。
- 本機 128K 內為實用範圍;1M context 在 48GB 不現實(KV 估算即約 33GB+)。

## 8. 未能確認的項目
- transformers / mlx-lm / llama.cpp 具體最低版本號。
- 任何 Apple silicon 實測 tokens/s(官方無提供)。
- 訓練 token 數與算力細節。
- mlx-community 4bit 的實際位元配置(是否混合精度)。
