---
title: "Nemotron-Labs Dory2.0-4B：循環 4 次，真的贏過 Qwen3.6-35B？"
date: 2026-12-23
type: evergreen-note
status: active
tags: [nvidia, dory, looped-model, benchmark, apple-silicon]
review-by: 2027-01
related: [nemotron-cascade-3.md, swift-qwen4-35b-a3b.md, qwen4-splash-192k.md, muse-glimmer-1.5.md]
---

# Nemotron-Labs Dory2.0-4B：循環 4 次，真的贏過 Qwen3.6-35B？

**貼文數字都對，「幹過 35B」只對一半。** 開 4 次循環時，NVIDIA 自測 13 項是 6 勝 7 敗：數學、長文、τ³-Banking、IFBench 贏，程式、知識、終端代理輸。架構值得追蹤，但官方只支援英文，llama.cpp 也還沒合併；本機主力不換。以下沒有本機實測。

## 貼文逐項查核

| 說法 | 判定 | 依據 |
|---|---|---|
| 同一組 24 層最多跑 4 次，參數不變 | 正確 | 52 層分為 14 輸入＋24 共用＋14 輸出，實際 4,116,202,816 個參數。[模型卡](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF)、[config](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16/blob/d6a003a0790b0bf3b9b03a3b3f9e452b4b50d5be/config.json) |
| AIME 2025 從 74.8 到 94.6 | 正確，但起點不是普通 4B | 74.8 是同一模型只跑 1 次；同表 Qwen3.5 4B 是 78.3。[模型卡](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF#benchmarks) |
| 三項贏 Qwen3.6-35B | 數字正確，屬挑選過的三項 | 完整 13 項見下表 |
| 對手是「35B」 | 容易誤解 | 是 [35B-A3B](https://huggingface.co/Qwen/Qwen3.6-35B-A3B)：總參數 35B，每個 token 只啟用約 3B；而且已有更新的 [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B)，NVIDIA 沒有拿來比 |
| 支援 256K | 正確，llama.cpp 端未見驗證 | 卡上的 256K 驗證寫在 vLLM 段；llama.cpp 範例在 Mac 用 4,096、CUDA 用 32,768 |
| GGUF 已放出 | 正確，但不能直接用一般版 llama.cpp 跑 | [官方倉庫](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF/tree/a08b6fd522cfca5b2a5d63cb075073da944125c9)只有一個 BF16 檔，8,243,634,912 bytes（7.68 GiB） |

## 完整 13 項對比

全部是 [NVIDIA 用同一套工具自測，每個設定只跑一輪](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF#benchmarks)。最後一欄為 4 次循環減 Qwen。

| 測試 | 1 次 | 2 次 | 4 次 | Qwen3.6-35B-A3B | 差值 |
|---|---:|---:|---:|---:|---:|
| AIME 2025 | 74.8 | 91.4 | 94.6 | 92.0 | +2.6 |
| AIME 2026 | 72.8 | 89.6 | 93.4 | 92.1 | +1.3 |
| IMO-AnswerBench | 59.2 | 76.6 | 82.8 | 80.4 | +2.4 |
| τ³-Banking | 10.7 | 18.4 | 19.7 | 9.5 | +10.2 |
| AA-LCR（長文） | 57.0 | 69.2 | 73.0 | 68.5 | +4.5 |
| IFBench（遵循指令） | 67.0 | 72.7 | 76.0 | 57.4 | +18.6 |
| SciCode | 20.3 | 32.4 | 35.2 | 37.2 | −2.0 |
| LiveCodeBench v6 | 57.8 | 72.8 | 77.4 | 79.3 | −1.9 |
| SWE-bench Verified | 47.1 | 61.5 | 65.5 | 69.9 | −4.4 |
| HLE | 8.5 | 13.7 | 15.8 | 19.2 | −3.4 |
| GPQA | 65.7 | 72.5 | 75.6 | 85.4 | −9.8 |
| Terminal-Bench 2.1 | 14.5 | 25.8 | 30.1 | 43.4 | −13.3 |
| GDPval（Elo） | 651 | 878 | 943 | 987 | −44 |

- **總平均幾乎打平。** 照 [NVIDIA 的演算法](https://research.nvidia.com/labs/nemotron/dory2.0/)（GDPval 換算為 `(Elo−500)/20`）重算，58.6 對 58.4。拿掉 IFBench 就變成 57.1 對 58.4。
- **AIME 的差距很小。** AIME 2025 只有 30 題，2.6 分相當於 0.8 題。94.6 不是三十分之一的整數倍，應是多次取樣平均，但卡上沒寫次數，也沒有誤差範圍。
- **τ³-Banking 兩邊都低。** 97 題中約為 19 題對 9 題。領先明顯，但約八成任務仍失敗；3 次循環的 20.0 還略高於 4 次。
- **訓練資料有針對性。** 模型卡列出名為「Knowledge Agent Tau3」的微調資料，長文資料的種子也標為「AALCR seed blend」。這不證明用了考題，NVIDIA 稱已對推論類訓練資料做去污染；但這兩項的領先不宜直接外推到其他客服或長文工作。
- **沒有找到獨立評測。** 截至 12 月 23 日，查到的報導都引用 NVIDIA 的數字。[論文摘要](https://arxiv.org/abs/2610.12582)的 Artificial Analysis 估計分數屬於 Koi-4B，不是 Dory2.0。

## 循環怎麼運作，代價在哪

每一輪把輸入段的輸出加回目前狀態，再用學來的步幅決定要改多少；模型也知道自己在第幾輪、總共幾輪。後訓練另讓較多輪的自己教較少輪的自己，1 次循環的平均從 38.5 升到 43.3。[NVIDIA 技術文章](https://research.nvidia.com/labs/nemotron/dory2.0/)

| 循環次數 | 每 token 經過層數 | 相對 1 次 | 256K 的注意力 KV，逐輪保存 |
|---:|---:|---:|---:|
| 1 | 52 | 1.00× | 6 GiB |
| 2 | 76 | 1.46× | 9 GiB |
| 3 | 100 | 1.92× | 12 GiB |
| 4 | 124 | 2.38× | 15 GiB |

KV 欄由 config 推算：6 個注意力層有 3 個在循環段，8 個 KV head × 128 維、FP16；不含權重、GDP 狀態與運算緩衝區。

- **參數不變，不等於免費。** 每個 token 的計算變多；但 NVIDIA 量到 2 次、4 次循環分別少輸出 34%、44% tokens，可以抵掉一部分。
- **2 次才是官方建議值。** 平均分 43.3 → 55.0 → 57.8 → 58.6，大部分增益來自第二次。每解一題的成本，2 次在 13 項中有 10 項低於 1 次，4 次只剩 6 項。但 2 次時對 Qwen3.6 只贏 τ³-Banking、AA-LCR、IFBench 三項。
- **省 KV 會吃掉長文優勢。** 只留最後一輪的 KV 可維持 1 次的用量，平均少 1.4 分；但 [AA-LCR 從 73.0 掉到 67.3](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF/blob/a08b6fd522cfca5b2a5d63cb075073da944125c9/dory_lastloop_kv_cache.png)，低於 Qwen 的 68.5。
- **自我草稿加速有條件。** 1 次起草、4 次驗證，單請求最高 1.78×，批次 64 時降到 1.29–1.45×。這是對「4 次、不用草稿」的倍率；模型卡只給了 vLLM 的啟用方式。

## 在 M4 Pro 48 GiB 上能不能跑？

**記憶體放得下，麻煩在執行環境。**

- [llama.cpp #32766](https://github.com/ggml-org/llama.cpp/pull/32766)仍是草稿，還要等 [#32765](https://github.com/ggml-org/llama.cpp/pull/32765)。目前得編譯 NVIDIA 作者的分支並固定 commit `c7a2009`；[vLLM #69214](https://github.com/vllm-project/vllm/pull/69214)也未合併且有衝突。
- 模型卡的逐請求切換循環次數標明只限 vLLM；llama.cpp 用啟動參數 `dory2.num_loops` 設定。
- 官方沒有量化版 GGUF。[社群 2.69 GB 版](https://huggingface.co/Me-Daniel/Nemotron-Labs-Dory2.0-4B-2.7GB-GGUF)的作者在 M5 Pro 48 GB 測得：

| 循環次數 | 讀提示 tok/s | 生成 tok/s | GPU 記憶體，32K |
|---:|---:|---:|---:|
| 1 | 1,286 | 81 | 3.61 GB |
| 2 | 868 | 47 | 4.02 GB |
| 4 | 470 | 29 | 4.85 GB |

這是單一作者、不同機器的資料，不能當 M4 Pro 的預期值。作為參照，本機 [Swift-Qwen4 Q4_K_M](swift-qwen4-35b-a3b.md) 測得 42.77 tok/s（llama.cpp，無草稿）與 66.70 tok/s（Splash＋DFlash2）。小模型開滿循環，不一定比啟用 3B 的 MoE 快；它省的是記憶體。

## 語言與授權

- **官方支援語言只有英文。** 預訓練約 5% tokens 為中文等 11 種其他語言，後訓練以英文為主；沒有公布中文成績。
- [OpenMDW-1.1](https://raw.githubusercontent.com/OpenMDW/OpenMDW/refs/heads/main/1.1/LICENSE.OpenMDW-1.1) 允許商用與修改，不限制輸出用途。再散布要附授權和來源聲明；主動控告模型材料侵權者會喪失授權。

## 判定

**值得追蹤，現在不接入 Bot。** 適合的試用場景是記憶體很緊、英文、數學或結構化推論。繁中、程式代理與知識問答，現有證據都不支持用它換掉 Qwen4 或 Glimmer。

重審條件：llama.cpp 合併支援，或出現獨立評測。屆時先測 2 次循環，再用同一批繁中、工具呼叫題對比本機 Qwen4，並記錄整題耗時，不只看 tok/s。
