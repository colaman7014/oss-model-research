# M4 Pro 48 GiB：Inkling-2-Mini 本機選型

本文是 IQ4_NL 仍在使用時的選型研究。現行只保留 Flint（預設）與 Inkling Prime（備用）；舊 IQ4_NL 與 AtomicChat LoRA 已清理。

## 本機執行紀錄

見[本機模型測試清單](local-model-runs.md)。

## 檔案怎麼選

依據 [AtomicChat 固定版模型卡](https://huggingface.co/AtomicChat/Inkling-2-Mini-Uncensored-GGUF/blob/40886ab636cabb4decf4998224f790b462ab048e/README.md)。卡片指定 llama.cpp b12600+、合併 PR #32694 的布局，舊 #32695 不要混用。卡片對 LoRA 的承諾限於相容基底；本文多驗證了本機這份 IQ4_NL，不代表任意 GGUF 均相容。

- 已有本機 IQ4_NL：選 `Inkling-2-Mini-Uncensored-LoRA.gguf`，43,805,184 bytes。SHA-256 `42914b85c874e7fe249e93f0ac6e8abf08dc0bdf32aa1ec46c72714e64808f12` 已核對。
- 從零裝或想用作者評測的 Q4 配方：`Inkling-2-Mini-Uncensored-AD-Q4_K.gguf`，16.53 GB，已合併修改，不再疊同一 LoRA。本機未下載此包；現有 IQ4_NL 加 LoRA 不等於這個量化。更小的 AD-IQ3_S / AD-IQ2_M 為 13.34 / 8.67 GB，不是這台的首選。權重體積不含 KV、上下文與作業系統。
- 需要圖片才加 `mmproj-Inkling-2-Mini-Uncensored-F16.gguf`，639,348,448 bytes，SHA-256 `5a72e0b6e2bef13c3f455f4edb85df0c752b92ff76ab46af879eae088163efe6` 已核對。文字和工具不需要它。
- 「0% 拒絕」是作者選定測試集與採樣配置的觀察，不是一般性保證，也不是 agent 成功率。作者報告原版／改版 MMLU（2,000 題）80.65%／79.15%，而且無害題第一個 token 的 KL 未達作者門檻。原版保留作對照，無需降低 OMP 的工具審批。

## 在這台機器重跑

重跑前須另備相容的原版權重與 LoRA。以下為歷史設定範例，不是現行服務配置。

```sh
../qwen38-heretic-test/llama.cpp-upstream/build/bin/llama-server \
  -m ../qwen38-heretic-test/models/Inkling-2-Mini-IQ4_NL.gguf \
  --lora "$PWD/inkling-atomic-eval/models/Inkling-2-Mini-Uncensored-LoRA.gguf" \
  --alias inkling-adapter-probe --host 127.0.0.1 --port 18127 \
  -c 1024 -np 1 -ngl 99 --no-repack --no-warmup --jinja --no-webui
```

## 替代引擎

- [Locals 基準](https://github.com/Generated-Computers/Locals/blob/main/docs/benchmarks/README.md)：M4 Pro 24 GB；使用自己的 MLX build 和草稿模型，並非把現有完整 GGUF 直接載入。改版報告 70.9 tok/s 工具寫檔、60.6 tok/s 新檔，都是首 token 後。見[版本、並發與轉換細節](inkling-locals.md)。
- [oMLX v0.8.3](https://github.com/jundot/omlx/releases/tag/v0.8.3)：Inkling 2 Mini 的 MLX 支援與 Lightning MTP，98K KV 案例 18→3 GB 是 KV 而非整個模型。見[版本與格式限制](inkling-omlx.md)。
