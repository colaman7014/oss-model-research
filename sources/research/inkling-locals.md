# Locals 的 Uncensored Inkling：85／71／61 tok/s 是怎麼算的？

**結論：可以接 OMP；在這台 16 核 GPU、48 GiB 的 M4 Pro，先用 2 個短任務，測過再升 4 個。** 85 是作者對八路**合計**吞吐的報數，不是八個 agent 各跑 85；71／61 則是**單一請求、首 token 之後**生成工具呼叫的速度。三個數字都不是這台 Mac 的 OMP 實測。原有 `:8080` 不必改；也不建議在兩個大模型都常駐時直接測八路。

## 三個數字的證據

[Locals 作者原帖（2026-11-22）][post] 引述 [AtomicChat 發布帖][atomic-post]。可回查的精度不同：

| 原帖 | 可核對到什麼 |
|---|---|
| **85 tok/s，8 個 sub-agent** | 原帖確實寫 85。專案定義批次速度為所有請求每秒合計產出的 token；若均分約 **10.6 tok/s／路**，不是逐路實測。該版[基準表 §13][bench] **沒有列 adapter 八路的 85**，不能補猜 prompt、工具、成功率或耗時。其**未套 adapter** 的獨立 HTTP 測試是每路 320 個輸出 token，4 路合計 79、8 路 95（stock MLX 八路 48）。95 不是對 85 的獨立重測。 |
| **71 tok/s，透過工具改寫檔案** | 同一份表列 adapter **70.9**、對照基座 **73.7**。改寫類工作負載是複製既有檔案、換一個名稱，適合 lookup／draft 猜中大片重複文字。不是任意重構速度，也不含等待首 token、執行工具、驗收結果。[測法][bench] |
| **61 tok/s，透過工具寫新檔** | adapter **60.6**、對照 **57.2**。同次一般散文只有 **34.7**（基座 35.1）。作者明說沒測 adapter 對答案的影響；另測的四槽、兩檔實際任務需 **34–40 秒**，不能從 tok/s 換算八個完整 OMP 任務的完成時間。[測法][bench] |

§13 的機器是 **M4 Pro MacBook Pro、24 GB**，MLX 0.32／mlx-lm 0.32.2；不是 48 GiB，也未在該段指定 GPU 核數。主機 RAM 加倍提供快取與併發空間，不等於 GPU 生成速度加倍。冷讀長輸入尤其不同：原作者的 32K 對話首次約 **142 秒**，已有相同前綴的後續請求才是 1.0–1.2 秒；八份不同的 repo 上下文不享有同樣命中率。[基準表][bench]

## 拿哪個檔、用哪個引擎？

- **Locals 實測路線是純文字 MLX，不是把 GGUF 主模型丟給 Locals。** 從 [Thinking Machines 原版][base] 的 19.5 GB 權重與 0.64 GB draft 建立 16.2 GB 專用 build。前 20 層專家保留 NVFP4、末 4 層從 MXFP8 轉 NVFP4，注意力等用 8-bit；不含視覺塔。再匯入 AtomicChat [43.8 MB 的方向 LoRA][adapter]，新增約 0.7 GB、以連結重用 base build；**保留轉好的 base 目錄**。上游要求 Apple silicon、至少 24 GB，轉基座時約需 37 GB 磁碟，adapter 另留空間。[安裝指南][install] · [轉換器][convert]
- **llama.cpp 替代路線**：[AtomicChat 已合併 GGUF 檔案][files] 有 AD-Q4_K **16.53 GB**、AD-IQ3_S **13.34 GB**、AD-IQ2_M **8.67 GB**；圖片另配約 0.64 GB 的 mmproj。發行者要求 **b12600+、合併 PR #32694 的 layout**；使用 LoRA 時應配相容基座，不混舊 PR #32695。這三份 GGUF、`ggml-org` 的原版 IQ4_NL、Locals 專用的 MLX build **不是同一成品**；Locals 的速度也不是 llama.cpp／oMLX 的承諾。[AtomicChat 模型卡][atomic]
- **「0% 拒答」的界線**：AtomicChat 在自家 BF16＋adapter 的指定英／俄測試集上量到 0（例如英文 0/81、俄文 0/100）；不是所有語言、提示、量化、引擎都 0。MMLU 2,000 題從 **80.65% → 79.15%**（−1.50 個百分點，p=0.006），工具有效性測試僅 20 例。Locals 未重跑這些品質測試。[AtomicChat 評測][atomic] · [Locals 測量範圍][bench]

## 這台 Mac：OMP 怎麼接、併發怎麼設

本機唯讀觀察：`llama-server` 的 IQ4_NL 在 `127.0.0.1:8080`，`-np 1`、每槽 131,072、K/V `q8_0`。在現有 啟動日誌 的一筆短請求（32 prompt／66 output），decode **24.71 tok/s**。這是基座、單槽、不同工作負載，不是與 Locals 的速度對照。**留在現有服務：一次只排一個本地推論請求；只調高 OMP fan-out 不會新增 GPU slot。**

以下是要試 Locals 時的設定，不是已部署狀態。本次沒有啟動服務、下載權重、改 OMP 或對模型發送請求。建議另擇可獨佔 GPU 的時段；不要為了試跑中止現有服務。若必須一直保留兩個引擎，先不要並跑重負載：即使不同埠，仍共用記憶體與頻寬。

```sh
# 官方要求 GitHub 版；釘住記載該 adapter 測量的版本
src=git+https://github.com/Generated-Computers/Locals@40be24966d08938c6236cb146f9691930264141d
uv tool install --python 3.12 "$src"
uvx --python 3.12 --from "$src" python -m locals.convert_inkling
uvx --from huggingface_hub hf download AtomicChat/Inkling-2-Mini-Uncensored-GGUF \
  Inkling-2-Mini-Uncensored-LoRA.gguf --local-dir ~/models
uvx --python 3.12 --from "$src" python -m locals.convert_inkling \
  --adapter ~/models/Inkling-2-Mini-Uncensored-LoRA.gguf \
  --out ~/models/Inkling-2-Mini-Uncensored-MLX-nvfp4
locals serve --model ~/models/Inkling-2-Mini-Uncensored-MLX-nvfp4 \
  --port 8321 --slots 2 --max-context 32768 --max-tokens 2048
curl -s http://127.0.0.1:8321/v1/models   # 採用該服務回傳的 id
```

[Locals API][server] 支援 OpenAI Chat Completions、串流與 function tools；`--slots` 是批次上限，`--max-context` 是**每請求輸入＋輸出**上限。以下合併至 OMP 的兩個不同檔，不覆蓋其他 provider／agent。模型 id 由上述預設目錄名推得，改目錄名就要跟著 `/v1/models` 換。[OMP v19.1.0 provider 定義][providers] · [agent 路由優先序][routing]

```yaml
# ~/.omp/agent/models.yml
providers:
  locals-mac:
    baseUrl: http://127.0.0.1:8321/v1
    api: openai-completions
    auth: none
    models:
      - id: locals/inkling-2-mini-uncensored-mlx-nvfp4
        name: Inkling 2 Mini Uncensored (Locals)
        input: [text]
        contextWindow: 32768
        maxTokens: 2048
```

```yaml
# ~/.omp/agent/config.yml（或只在試驗專案 .omp/config.yml）
task:
  maxConcurrency: 2
  agentModelOverrides:
    task: locals-mac/locals/inkling-2-mini-uncensored-mlx-nvfp4
    scout: locals-mac/locals/inkling-2-mini-uncensored-mlx-nvfp4
```

這個例子只指定 `task`／`scout`，不動主 agent 或其他角色。若主 agent 也選 Locals，須把它的請求一起算進兩槽。OMP 的 `task.maxConcurrency` 限**單 session 的子代理數**，非全系統、非自訂 provider 的 HTTP 信號量；不要拿預設 32 當硬體能力。[OMP task 設定][tasks]

**建議驗收順序（非跑分）**：用同一批可驗收的工具任務，從 1 → 2 → 4 路逐級試，每路先給約 8K–16K 的實際輸入；需要時才把服務 `--slots` 與 OMP 限額同步升級。八路只當短請求壓測，不當日常預設。分開記冷／熱首 token 延遲、每路與合計生成速度、工具解析及任務成功率、整批完成時間、系統記憶體壓力／swap 增量；若整批不再更快或互動延遲惡化，就退回上一級。分派唯讀或不同檔的工作；能同時產生工具呼叫不等於八路能安全改同一個檔。

[post]: https://x.com/machinestein/status/2124336904212811851
[atomic-post]: https://x.com/atomic_chat_hq/status/2124147181418602912
[bench]: https://github.com/Generated-Computers/Locals/blob/40be24966d08938c6236cb146f9691930264141d/docs/benchmarks/README.md#13-thinking-machines-inkling-2-mini-m4-pro-24-gb
[base]: https://huggingface.co/thinkingmachines/Inkling-2-Mini
[atomic]: https://huggingface.co/AtomicChat/Inkling-2-Mini-Uncensored-GGUF/blob/40886ab636cabb4decf4998224f790b462ab048e/README.md
[adapter]: https://huggingface.co/AtomicChat/Inkling-2-Mini-Uncensored-GGUF/blob/40886ab636cabb4decf4998224f790b462ab048e/Inkling-2-Mini-Uncensored-LoRA.gguf
[files]: https://huggingface.co/AtomicChat/Inkling-2-Mini-Uncensored-GGUF/tree/40886ab636cabb4decf4998224f790b462ab048e
[install]: https://github.com/Generated-Computers/Locals/blob/40be24966d08938c6236cb146f9691930264141d/README.md#inkling-2-mini
[convert]: https://github.com/Generated-Computers/Locals/blob/40be24966d08938c6236cb146f9691930264141d/locals/convert_inkling.py
[server]: https://github.com/Generated-Computers/Locals/blob/40be24966d08938c6236cb146f9691930264141d/docs/server/README.md
[providers]: https://github.com/can1357/oh-my-pi/blob/v19.1.0/docs/providers.md#custom-providers-in-modelsyml
[routing]: https://github.com/can1357/oh-my-pi/blob/v19.1.0/docs/task-agent-discovery.md
[tasks]: https://github.com/can1357/oh-my-pi/blob/v19.1.0/docs/tools/task.md
