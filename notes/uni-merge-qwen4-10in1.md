---
title: "Uni-Merge Qwen4-35B-A3B 10in1：CalibFlow 十合一合併模型查核"
date: 2026-12-28
type: evergreen-note
status: active
tags: [qwen4, moe, merge, calibflow, gguf]
related: [swift-qwen4-35b-a3b.md, qwen4-fable-5-coding-distill.md]
---

# Uni-Merge Qwen4-35B-A3B 10in1：CalibFlow 十合一合併模型查核

[@27_bishal 的原貼文](https://x.com/27_bishal/status/2137171704061596111)（2026-12-27 13:00 UTC，[原文鏡像](https://api.fxtwitter.com/i/status/2137171704061596111)）稱 InclusionAI「把 10 個模型結合成一個」：10 個專門化模型合併成 35B 架構、約 3B 啟用參數的單一模型，面向 coding、reasoning、math、vision 與 agent 任務，Apache-2.0 開權重。查核時間 2026-12-28，貼文快照：8,816 views、109 讚、91 收藏、9 轉發、15 回覆——收藏逼近讚數，是開發者「存了再測」型傳播。InclusionAI 是螞蟻集團（Ant Group）的開源品牌。產品鏈為 [HF 模型卡](https://huggingface.co/inclusionAI/Uni-Merge-Qwen4-35B-A3B-General-10in1)＋[CalibFlow 論文](https://arxiv.org/abs/2612.38977)（2026-12-23 發布）＋[GitHub toolkit](https://github.com/inclusionAI/Uni-merge)＋專案頁。**結論先講：合併本身、論文與部署資產都可核對；19 項 benchmark 全屬官方自報，尚無第三方重現；平均增益僅 +2.51，大漲集中在專家主場。**

## 主張查核

| 貼文主張 | 查核結論與依據 |
|---|---|
| C1 · 把 10 個模型結合成一個 | **可核對。** [模型卡](https://huggingface.co/inclusionAI/Uni-Merge-Qwen4-35B-A3B-General-10in1)列 3 個全量 BF16 ＋ 7 個 PEFT LoRA／surgical adapter，全部基於同一基座 `Qwen/Qwen4-35B-A3B`，經 CalibFlow 融成單一 BF16 checkpoint；10 個上游專家全數 Apache-2.0。這是同基座專家更新的方向性融合，不是推論時同時載入 10 個模型，也不是 MoE 路由式的 ensemble。 |
| C2 · 35B 架構、僅 3B 啟用參數 | **正確，但那是基座規格。** 35B 是主幹規模，A3B 約為每 token 啟用的參數量；架構另有約 20B 的 n-gram 嵌入表（PLE／Engram）與 2B MTP 模組（見 [Swift 筆記](swift-qwen4-35b-a3b.md)）。合併不改架構，故「零推論開銷」成立；3B 啟用不等於只下載或存放 3B 參數。 |
| C3 · 面向 coding、reasoning、math、vision、agent | **配方對得上，數字不均。** 10 個專家的領域覆蓋這五類；19 項自報中 14 項提升（[toolkit README](https://github.com/inclusionAI/Uni-merge) 的「14 gains」），但 All-19 總平均僅 75.13 → 77.64（+2.51）。模型卡只列提升項；[專案頁](https://www.inclusion-ai.org/Uni-merge/)可查到 GPQA、OR-Bench 等退步，見下節。大漲項（SecEval +17.4、C-Eval +16.3）本質是對應專家把自己的偏置注入主場。 |
| C4 · Apache-2.0 開權重 | **可核對。** 合併 checkpoint 與 10 個上游專家皆 Apache-2.0；toolkit 亦為 Apache-2.0。 |
| C5 · 可下載使用 | **可核對。** repo 含 BF16 safetensors（105.9 GiB）與官方 imatrix GGUF（Q8_0、Q4_K_M、未量化 mmproj-F16），附 SHA-256 核對總表與 held-out 困惑度驗證。 |

## 十個專家

全部基於 `Qwen/Qwen4-35B-A3B`、Apache-2.0（[模型卡](https://huggingface.co/inclusionAI/Uni-Merge-Qwen4-35B-A3B-General-10in1)）：

| 專家 | 形式 | 模態 | 領域 |
|---|---|---|---|
| inclusionAI/Agent-Venus-35BA3B | 全量 BF16 | MLLM | GUI／電腦操作／安全 |
| ukisai/Swift-Qwen4-35B-A3B | 全量 BF16 | MLLM | 數學與通用推論 |
| bottlecapai/ThinkingCap-Qwen4-35B-A3B | 全量 BF16 | MLLM | SWE 與高效思考 |
| Gryphe/Qwen4-35B-A3B-StyleTune | surgical adapter | LLM | 創意寫作與去 AI 腔 |
| Rumiii/Qwen4-35B-A3B-Fable-5-Coder | PEFT LoRA | LLM | 程式碼生成與 SWE |
| harness-hub/Qwen4-35B-A3B-pi-adapted | PEFT LoRA | LLM | SWE harness RL |
| harness-hub/Qwen4-35B-A3B-opencode-adapted-xhigh-preview | PEFT LoRA | LLM | CLI agent RL |
| dymoo/Qwen4-35B-A3B-Pi-Hermes-Concise-LoRA | PEFT LoRA | LLM | 精簡工具呼叫與指令遵循 |
| rico03/Qwen4-35B-A3B-Claude-Opus-Reasoning-Distilled | PEFT LoRA（3D MoE） | LLM | 深度推論蒸餾 |
| arpagon/qwen4-35b-a3b-temporal-s1 | PEFT LoRA | MLLM | 影片時序定位 |

其中 Swift 就是本 repo 已有筆記的 [`ukisai/Swift-Qwen4-35B-A3B`](swift-qwen4-35b-a3b.md)（M4 Pro 48 GiB 實測過官方 Q4_K_M）；`Rumiii/…Fable-5-Coder` 與筆記 [`qwen4-fable-5-coding-distill.md`](qwen4-fable-5-coding-distill.md) 的 `banyohavlusu23/…Fable-5-Coding-Distilled` 是不同 repo，有無血緣未查證，別混淆。

## 官方 benchmark：自報、14/19 提升

統一 BF16 serving（`max_tokens=8192`，必要處啟用思考）下的自報提升項（[模型卡](https://huggingface.co/inclusionAI/Uni-Merge-Qwen4-35B-A3B-General-10in1)；TVGBench-Halo 為 4K，屬 All-19 之外的 3 項定位測試）：

| Benchmark | 領域 | Base → Merged | Δ |
|---|---|---|---:|
| SecEval | 安全 | 60.6 → 78.0 | **+17.4** |
| C-Eval | 中文通用 | 59.8 → 76.1 | **+16.3** |
| CTI-MCQ | 安全 | 63.0 → 74.4 | +11.4 |
| IFEval | 指令遵循 | 76.3 → 81.7 | +5.4 |
| MATH-500 | 數學 | 79.6 → 83.0 | +3.4 |
| HumanEval+ | 程式碼 | 87.8 → 90.9 | +3.1 |
| LiveCodeBench | 程式碼 | 48.0 → 50.9 | +2.9 |
| BFCL-v3 多輪 | agent | 35.1 → 37.8 | +2.6 |
| BFCL-v3 | agent | 84.3 → 86.3 | +2.0 |
| TVGBench-Halo | 影片（OOD） | 34.6 → 36.2 | +1.6 |
| MMMU | 視覺 | 76.8 → 77.8 | +1.0 |
| MMBench-EN | 視覺 | 91.4 → 92.0 | +0.6 |
| MMStar | 視覺 | 79.6 → 80.1 | +0.5 |
| StyleTune-100 | 寫作 | 99.3 → 99.8 | +0.4 |
| HaluEval | 幻覺 | 75.3 → 75.5 | +0.2 |
| **All-19 總平均** | — | **75.13 → 77.64** | **+2.51** |

**模型卡沒列的退步項**（[專案頁](https://www.inclusion-ai.org/Uni-merge/)內嵌資料，2026-12-29 查核）：

| Benchmark | 領域 | Base → Merged | Δ |
|---|---|---|---:|
| OR-Bench（Safety F1） | 安全 | 51.8 → 49.7 | −2.1 |
| HallusionBench | 視覺幻覺 | 83.5 → 81.5 | −2.0 |
| TVGBench-Positive（All-19 外） | 影片 | 26.0 → 24.4 | −1.6 |
| GPQA-Diamond | 科學推論 | 76.3 → 74.8 | −1.5 |
| ScreenSpot-Pro（All-19 外） | GUI | 62.9 → 62.2 | −0.7 |
| MMLU-Pro | 通用 | 80.7 → 80.4 | −0.3 |

All-19 的 14 項提升合計約 67.1 分，平均 +2.51 卻只等於合計約 47.7 分，所以 5 項退步合計約 −19.4。上表屬 All-19 的 4 項共 −5.9，**剩下 1 項沒找到公開數字，反推約退步 13.5 分**；這是由平均值推算，不是官方公布值。

分類平均：general 6 項提升項平均 +3.99；specialist 9 項提升項平均 +4.98。解讀要點：**增益分布說明它比較像「把 10 個專長的偏置溫和地注入一個通用模型」，而不是每個領域都達到專家水平**；C-Eval +16.3 尤其值得注意——純文字專家沒有污染中文通用能力，這是 merge 類工作常見的死角。

## 方法：CalibFlow（arXiv:2612.38977）

[論文](https://arxiv.org/abs/2612.38977)（Yan Hong 等 8 人，2026-12-23）處理的問題是：專家權重只顯示**改了什麼**，不顯示**哪些輸入依賴這些改變**；naive 參數平均在更新方向重疊、範數差異大時失效，純啟用回歸又會在取樣差的方向放大漂移。四個機制：

1. **權重代理＋prompt 啟用聯合**定位每個專家該對齊之處，alignment-adaptive mixing；
2. **基座作為零目標邊界域**——把預訓練模型本身當成「什麼都不想改」的域，加入無標註通用 prompt 校準，錨住基座能力；
3. **寬度正規化的有限時間譜流**（spectral flow）在聯合核上保持基座、在弱約束方向界定漂移；
4. **兩遍重啟**：第一遍譜流求解估計各專家的功能殘差，第二遍依相對誤差對殘差大的專家加權（smooth-tanh IRLS）。

論文稱跨 4 個預訓練基座、兩個架構族、4–16 專家設置均勝過基線，且不需逐任務調超參數。落到 Sparse-MoE 另加：Base-Anchored Zero-Init、相對範數信賴域（trust region）上限壓制 outlier 全量 SFT 專家、3D expert-slice 校準（未路由切片 `alpha=0` 回退）、active-only 逐層參與（避免 surgical adapter 被 1/K 稀釋）、router／PLE／vision 層自動保護。

## 部署與量化

| 格式 | 大小 | 說明 |
|---|---:|---|
| BF16 safetensors | 105.9 GiB | transformers／vLLM／SGLang 直跑；官方 vLLM 範例 TP=2、32K context |
| `Q8_0` GGUF（3 片） | 55.33 GiB | imatrix；GDN `ssm_beta_alpha`／`hc_*`／`ple_conv1d` 保留 BF16 |
| `Q4_K_M` GGUF（2 片） | 41.10 GiB | **推薦輕量版**；imatrix＋敏感層保護 |
| `mmproj-F16.gguf` | 857.6 MiB | 未量化視覺塔與投影器，保 OCR／GUI 精度 |

held-out 困惑度（`llama-perplexity`，0% 與 imatrix 校準重疊）：BF16 8.4495；Q8_0 8.4880（+0.46%）；Q4_K_M 8.4787（**+0.35%**）。

- **單卡／Mac 技巧：** `-ot 'per_layer_token_embd.weight=CPU'` 把 Qwen4 的 PLE 表 offload 到主機記憶體，官方聲稱可在單張 24 GB 顯示卡或 Apple Silicon 順跑 Q4_K_M。本機（M4 Pro 48 GiB）**尚未實測**；[Swift 筆記](swift-qwen4-35b-a3b.md)的 PLE 留 SSD 按需讀取是現成參照。注意口徑：Swift 的 Q4_K_M 主檔 32.77 GiB 且 PLE 表另下載；Uni-Merge 的 41.10 GiB 依 offload 提示含 PLE 表在檔內——兩者不能直接比大小。
- **12 GB 顯示卡：** 原PO在留言區回覆，重量化（Unsloth UD-IQ2_XXS 或 Q2／Q3）＋把 n-gram 表與部分專家 offload 到系統記憶體可跑，代價是速度；官方 GGUF 在 repo 內，llama.cpp 支援 expert offloading。這是原PO說法，非官方文件。

## 生態系：9 個模型、17 種方法、一套 benchmark

- **[Uni-merge toolkit](https://github.com/inclusionAI/Uni-merge)**（快照：54 stars／9 forks）：17 種合併方法——自研 CalibFlow（dense 與 Sparse-MoE）、CADS-Flow、ModuleFit，加 RegMean、Task Arithmetic、OptMerge、WUDI 等 14 個基線；支援 6 個 Qwen Sparse-MoE 家族、zero-copy Full＋LoRA 混合合併；附 **Auto-Merge Agent skill**（自動找同基座專家、授權稽核、產無答案校準資料、出 dry-run 合併計畫）。
- **[HF collection](https://huggingface.co/collections/inclusionAI/uni-merge) 共 9 個模型**：本模型，加 Qwen3.5-0.8B／2B／4B／9B 各自的 Domain-Mix 16in1 與 General-10in1。小模型增益誇張——9B Domain-Mix `MATH-500 51.2 → 81.0`、2B `GSM8K 20.7 → 79.8`、0.8B `MMLU 3.9 → 52.8`、9B General `MATH-500 51.2 → 87.4`、`LiveCodeBench 26.9 → 48.6`。小基座本來就弱，merge 等於免費補強；35B-A3B 這檔是其中基座最強、絕對分數最高的一支。
- **[MergeBench-VL](https://huggingface.co/inclusionAI/MergeBench-VL)**：標準化 12 專家套件，兩個基座（Qwen3.5-9B、Gemma-4-12B-IT）× 6 領域（grounding／chart／VQA／OCR／GUI／embodied），含每專家校準／驗證資料集（31,771 張共享圖片）與 25 條可重現評測基線——把「合併方法比較」做成標準 benchmark，這是這條路線少見的基礎建設。

## 留言區

- 最尖銳的一則（@plsticgluemoose）：「merge 存在很多年了，現在大多是小噪音，除非 bench 上有可測的收益」——模型卡的 19 項數字正是回應，但質疑本身成立：All-19 平均只有 +2.51，且全屬自報。
- 實測派（@arifcreationai）問 12 GB 顯示卡能否跑，原PO回覆如上；另有數則「已在下載測試 coding／agent 任務」。
- 其餘多為圍觀與調侃。

## 邊界與結論

- **所有數字是官方自報。** 發布僅一天，查核時 HF 顯示 170 downloads／23 likes，無第三方重現；19 項中有 5 項退步，模型卡未提，其中 1 項沒找到公開數字。
- **「十合一」是同基座專家更新的方向性融合**，不是 10 個模型的 ensemble；衝突域的取捨由 CalibFlow 的譜流決定，通用能力均值 +2.51 就是代價的形狀。
- **工程完成度高**：論文、toolkit、benchmark、9 個模型、官方量化一次放出，是 model-merging「低成本取得多能力」路線至今最認真的一次；35B／3B 啟用的 MoE 基座讓它單機可部署，比 Qwen3.5 小模型系列（0.8B–9B 的增益遊戲）更有落地價值。
- **待觀察：** 第三方重現、沒找到數字的那項退步、本機 48 GiB 上 Q4_K_M＋PLE offload 的實測、以及 vLLM／SGLang 以外的 runtime 相容性。
