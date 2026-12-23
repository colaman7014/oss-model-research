# IsValorum Qwen3.8-35B-A3B Distill APEX-I MiniPlus V2.1 Abliterated — M4 Pro 48 GiB

**可列入對照，不先取代 Prime。** [固定版 GGUF][release] 主檔 **14.66 GB / 13.65 GiB**，比已有 Huihui Q4_K 小 **32.5%**；加 Q8_0 MTP 仍只 **16.65 GB / 15.51 GiB** 權重。檔案空間與架構都支持在這台用既有 llama.cpp b12774 做單路 32K 首測，但此精確組合尚未在本機載入，未證實 Metal 的速度、記憶體峰值或長窗穩定性。為找可穩定交卷的替代品，先跑既有六題，而不是從 256K 或長代理任務起跑。

## 血統、名稱與授權

- [Qwen 官方 Qwen3.6-35B-A3B][qwen36] → [EmperoAI Qwen3.8-35B-A3B-Distill][distill] → IsValorum 聲稱施作 Heretic TPE abliteration，並以 APEX-I MiniPlus V2.1 逐張量混合量化。Empero 說從 Qwen3.8-2.4T-A95B 與 Flash-Next 的教師軌跡做文字 SFT，修改 attention 和 routed/shared experts；軌跡來源與精確訓練資料未獨立核實。兩個教師有 [Qwen 官方發布][qwen38]，**35B Distill 本身不是 Qwen 官方 Qwen3.8 35B**，也不是前面測的 LoopedQwen dense 27B。
- Empero 原始 release 的 config 仍是 `qwen3_5_moe`；本 GGUF 的架構標籤是 `qwen35moe`。40 層、256 路由 experts／每 token 選 8，約 3B 活躍是運算特徵，不是常駐只需 3B 權重。文字蒸餾未評估 vision，原版視覺能力不能直接拿來背書。
- [模型卡][card] 宣告 Apache-2.0；沒有釘 IsValorum 實際採用的 Empero 原始權重 commit，不能把目前 upstream revision 當成可重現的訓練起點。**V2.1 是量化配方版，不是 Empero 的 Distill V2。** Empero 的公開 35B 清單查到此 Distill 與其 GGUF，未見另名 V2；原卡說長上下文版尚在訓練。

## 可固定的工件

[HF revision][release] `cc30332c425ece39188f457476902fa6ad1938a4`。下列均為 [LFS manifest][manifest] 的**預期雜湊**，不是對整檔重新計算的結果。

| 檔案 | 精確 bytes | SHA-256 |
|---|---:|---|
| `Qwen3.8-35B-A3B-Distill.APEX-I-MiniPlus-V2.1-Abliterated.gguf` | 14,658,690,144 | `0dae47840f8115d894e74c5cd1a6aca27e01feaa4f07890a50bdcf7db4c56227` |
| `mtp-Qwen3.8-35B-A3B-Distill-Q8_0.gguf` | 1,990,650,112 | `6dc07405819c36492fc32ce40a2c709f647e0d2284facbbb6cca72b929e25021` |
| `mtp-Qwen3.8-35B-A3B-Distill-Q4_0.gguf` | 1,191,151,872 | `e7c8e84223da9ff00fcd7e6a09269c48e3de73c3f6d9215382860b213eb400ea` |
| `mmproj-Q8_0.gguf` | 614,194,720 | `d526b0a3910992e2af1cf56aae8785f7f38942e7a875e60590f7049b5c7112ca` |

- 分別以 HTTP Range 讀取主檔及兩份 MTP 前 12 MiB，解析 GGUF v3 header 與 tensor descriptors。主檔 **733 張量、40 層、262,144 context，無 `nextn_predict_layers` 及 `.nextn.` 張量**。抽查 `output.weight=Q6_K`，`token_embd.weight=Q3_K`，第 0 層 router `F32`／routed down `Q3_K`，第 10 層 routed down `IQ3_XXS`。這確認混合量化配方，不代表 routing decisions 不變；即使 router 權重是 F32，上游 hidden states 還是可能因量化而不同。
- 兩個 MTP 各 **23 張量、`block_count=41`、`nextn_predict_layers=1`**，包含第 40 層的 NextN 輸入與 norm 張量。**與 Huihui 不同，主檔沒有 MTP；需指定其中一個 sidecar。** 兩檔不是可單獨聊天的主模型。先 Q8_0；若之後有必要才評估 Q4_0，後者比 Q8_0 少 0.80 GB 檔案但不保證更快／接受率相同。Vision 此輪不下載。已核對 [b12774 loader][loader] 在 `draft-mtp` 時可載入 `-md` 指定的外接 GGUF 為 MTP context；確切檔案能否正常 pairing 還須本機啟動及非零 draft counters。
- [同名未 ablate 版][aligned] 主檔 14.75 GB，兩個 MTP 與 mmproj 的 SHA-256 與本版相同。是最接近的對照，但其 embedding 與 full-attention Q/K/V 量化跟本版不同，不能單獨歸因於 abliteration。[Empero 原發布者的 Q4_K_M／Q6_K][empero-gguf] 是同底座另一條量化路線（21.71／29.21 GB）。與 Huihui 則同時改了蒸餾、ablation、量化及 MTP 封裝。

## 品質與效能證據的邊界

- Empero 用原始 BF16、zero-shot log-likelihood 報 MMLU **83.8% → 83.4%**、ARC-Challenge acc **54.8% → 58.2%**（normalized **54.8% → 59.1%**）。只描述學生成績，非本 GGUF、繁中限制、程式代理或多輪實測。
- IsValorum 報本檔 WikiText-2 **PPL 5.1280 ± 0.1312**、約 **5.10** BF16 參考；同系列未 ablate 的 PPL **5.3952 ± 0.1246**、參考約 **5.34**。不同 BF16 參考，不據此判斷 ablate 後更強。PPL 單指語料預測，不證明等同 Q6_K、100% 保留知識、token parity 或工具正確率。卡片的 0/10 是作者小樣本而不是普遍保證。其 247–251 tok/s 引自 **Occamy V2／RTX 5090**，不是本版；[公開同名跑分][rtx] 是 RTX 2060／b11644 的 25.7 tok/s，未固定檔案 digest 或 MTP，亦非 M4 估計。
- Empero 訓練樣本長 **8,192 tokens**，明示長生成／長上下文可能退化並警告長文 greedy 會循環；作者也收過 [結束 `</think>` 後正文仍重複][repetition]、[深上下文反覆工具呼叫／根本未發工具][tools] 的報告。版本、硬體與提示依賴很強；未證明是 ablation 單獨造成，也未證明量化無影響或新版模板已修好。`262,144` 是 header 規格，非長文自然收尾保證。關 thinking 也無法直接排除正文循環。

## 模板與最小驗證

- 首輪使用嵌入模板：header 中為 7,764 bytes、SHA-256 `e84f32a23fdda27689f868aa4a1a5621f41133e51a48d7f3efcbea2839574259`，與先前 Huihui 主檔的模板相同；支援 `enable_thinking` / `preserve_thinking`，**沒有 `reasoning_effort`**。書面比較以實際回傳的 `reasoning_content` 和終止原因確認開關生效，而非沿用 Prime `effort=0.9`。
- [可選獨立 Jinja][jinja] 是 10,475 bytes、SHA-256 `b134449d7291ad029c7d4d3dfd8a81dfce5ca48489bf5513464a8d969175244e`；`low`／`medium`／`high` 注入提示，不是硬 budget，`off`／`none` 會關掉該思考前綴。它的 `<tool_call>` 內是 JSON，與嵌入的 Qwen XML 函式格式不同；需要工具時分開驗「註冊 → 解析 → 回填 → 最終交卷」，不用 `tool_choice:auto` 假定必呼叫。獨立模板歷史[多一個 endif][templatebug] 已在固定版本前的 `b66f0aa` 修掉；不手改 template 當基線。
- 只取固定檔案 SHA-256 核對；不需 V-Agent（卡片只列 Windows）、RustingStrata、第三方 Python 或整包下載。GGUF 是資料，仍有 parser 和不可信輸出風險。無憑證／副作用工具，bind loopback、與 Prime 分開連接埠；跑可比效能時避免雙載，有執行指示才暫停並恢復 Prime。
- 先用既有 `huihui-eval/bin/llama-b12774/llama-server`（實際版本 `1.1.0-dev` / `171527522`，macOS arm64）與指定主檔，`-c 32768 -np 1 -ngl all -fa on --jinja --no-mmproj --spec-type none`。第一臂：同六題、`enable_thinking:false`、greedy、1,200-token cap、不吃 prompt cache，直接對 Huihui 同配置；保留已知的 Prime 128K thinking 成績但註記配置不同。用字典重核字母題，不只算字形，另看鐘錶字數、繁中七字、排程、程式案例、正常停止率。
- 再用同一套模型做 `--spec-type draft-mtp -md "$MTP_Q8" --spec-draft-n-max 2`，確認日誌 draft accepted/generated 非零；比較時間、生成 tokens、正文／可取到的 token ID、TTFT 與峰值／swap。`--draft-max` 已不是 b12774 參數，不照舊討論使用。舊 Apple Silicon [MTP 討論][metalmtp] 有變慢案例，不能拿接受率估速度。最後才做 Empero 建議的 sampling `0.6 / top_p 0.95 / top_k 20`，取固定數個 seed、加一個可驗證長正文與一個可控長輸入；分開記思考與正文重複。不要把 16,384 輸出上限或 DRY 當成修好了循環。

本次已確認 48 GiB M4 Pro、249 GiB 可用磁碟、既有 b12774 檔與 `inkling-prime`／`/health: ok`。HF dry-run 主檔＋Q8_0 共 **16.6 GB**，只下載 header 並核對公開 metadata；沒有下載整份權重、安裝新引擎、跑推論或停 Prime。

[release]: https://huggingface.co/IsValorum/Qwen3.8-35B-A3B-Distill-MTP-APEX-I-MiniPlus-V2.1-Abliterated-GGUF/tree/cc30332c425ece39188f457476902fa6ad1938a4
[manifest]: https://huggingface.co/api/models/IsValorum/Qwen3.8-35B-A3B-Distill-MTP-APEX-I-MiniPlus-V2.1-Abliterated-GGUF/revision/cc30332c425ece39188f457476902fa6ad1938a4?blobs=true
[card]: https://huggingface.co/IsValorum/Qwen3.8-35B-A3B-Distill-MTP-APEX-I-MiniPlus-V2.1-Abliterated-GGUF/blob/cc30332c425ece39188f457476902fa6ad1938a4/README.md
[distill]: https://huggingface.co/empero-ai/Qwen3.8-35B-A3B-Distill/blob/bcc2dbe2f21b213625df2dc1a5a690212373af07/README.md
[qwen36]: https://huggingface.co/Qwen/Qwen3.6-35B-A3B
[qwen38]: https://huggingface.co/api/models?author=Qwen&search=Qwen3.8&limit=40
[aligned]: https://huggingface.co/IsValorum/Qwen3.8-35B-A3B-Distill-MTP-APEX-I-MiniPlus-V2.1-GGUF/tree/c7a434d718d63162eebea59f14401862d2d2d7ac
[empero-gguf]: https://huggingface.co/empero-ai/Qwen3.8-35B-A3B-Distill-GGUF/tree/b1f9d1dcc3de8aa867669b0ab919384aeeb9b8d5
[jinja]: https://huggingface.co/IsValorum/Qwen3.8-35B-A3B-Distill-MTP-APEX-I-MiniPlus-V2.1-Abliterated-GGUF/blob/cc30332c425ece39188f457476902fa6ad1938a4/chat_template.jinja
[templatebug]: https://huggingface.co/IsValorum/Qwen3.8-35B-A3B-Distill-MTP-APEX-I-MiniPlus-V2.1-Abliterated-GGUF/discussions/6
[repetition]: https://huggingface.co/IsValorum/Qwen3.8-35B-A3B-Distill-MTP-APEX-I-MiniPlus-V2.1-Abliterated-GGUF/discussions/2
[tools]: https://huggingface.co/IsValorum/Qwen3.8-35B-A3B-Distill-MTP-APEX-I-MiniPlus-V2.1-Abliterated-GGUF/discussions/3
[rtx]: https://llm-bench.io/benchmarks/cmvctiwqy00ly01mw31aryge3
[loader]: https://github.com/ggml-org/llama.cpp/blob/b12774/common/speculative.cpp#L3235-L3291
[metalmtp]: https://github.com/ggml-org/llama.cpp/issues/23011

## 本機執行紀錄

見[本機模型測試清單](local-model-runs.md)。
