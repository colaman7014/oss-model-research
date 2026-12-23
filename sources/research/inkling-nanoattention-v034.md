# nanoattention v0.3.4：152 tok/s 的條件

**作者實測 152.21 tok/s，但機器是 M3 Ultra 60 核 GPU／256 GB，不是 M4 Pro 或 8 GB 筆電。** [v0.3.4 release](https://github.com/justrach/nanoattention/releases/tag/v0.3.4) · [idle report](https://github.com/justrach/nanoattention/blob/v0.3.4/benchmarks/inkling-eval-v034-idle.md)

| 條件 | Core decode |
|---|---:|
| v0.3.2 `3p_off` | 107.90 tok/s |
| v0.3.4 發版前 idle-host `3p_off` | 152.21 tok/s |
| v0.3.4 版號後、有背景 CI 的 `3p_off` | 147.79 tok/s |
| 發版前 idle-host `3p_hidden` | 144.98 tok/s |

`3p_off` 是三趟模型 loop、**關 LoopCD**，不是關掉 speculation。用原始 Thinking Machines checkpoint、`inkling-2-mini-dflash2` 草稿、`inkling.json` preset；core 套件是六個程式、數學、JSON 任務，各兩次，含一個 3,990-token 輸入。152.21 是整組輸出 tokens / decode time，不含 prefill；該長輸入個案是 129.78 tok/s。107.90 → 152.21 是版本間 1.41×；2.58× 則是同次評估對自己的非 speculative baseline，不是對 llama.cpp 或 mkserve。[tagged README](https://github.com/justrach/nanoattention/blob/v0.3.4/README.md) · [正式版重測](https://github.com/justrach/nanoattention/blob/v0.3.4/benchmarks/inkling-eval-v034.md) · [評估器](https://github.com/justrach/nanoattention/blob/v0.3.4/tools/nano_eval.py)

「6/6 token-identical」是**相同 nanoattention 設定的 greedy baseline 與 DFlash2 路徑**逐 token 相同；不是與 MLX 或不同量化逐位相同，也不是證明 LoopCD 開關不改答案。Lean 證明涵蓋 sliding-window ring 的讀寫索引不撞擊，不是證明浮點或所有輸出等價。核心加速是把 target verify、GPU accept、draft KV commit 與下一輪提案串接，減少 Metal host wait。[release](https://github.com/justrach/nanoattention/releases/tag/v0.3.4) · [formal contract](https://github.com/justrach/nanoattention/blob/v0.3.4/proofs/Speculative.lean)

## 對這台 M4 Pro

- 有官方 `nano-aarch64-macos.tar.gz` 與 checksum。原生 `nano run`／`chat` 不需 Python、MLX、PyTorch、CUDA；原始碼建置和評測／API adapter 是另一回事，tagged README 列 Zig、Lean、Xcode 與 Python 工具。不要把原生 CLI 當成現有 OpenAI server 的直接替代品。
- 本機測試所用的 Thinking Machines 原始 safetensors 與 DFlash2 權重已不保留。**不能拿 Inkling GGUF 或原版 `mtp.safetensors` 當 DFlash2**；公開的 [incoai Inkling-2-Mini-DFlash2](https://huggingface.co/incoai/Inkling-2-Mini-DFlash2/tree/4f9088ea66c21f2b99ed657d1941c306b03e84d2) 有 safetensors 和 Python plugin，單測 loader 不需執行該 plugin。

## 本機執行紀錄

見[本機模型測試清單](local-model-runs.md)。
