---
title: "Nemotron-Labs Cascade-3 30B-A3B：Splash 能不能跑？"
date: 2026-12-31
type: evergreen-note
status: active
tags: [nemotron, splash, mamba, moe, apple-silicon]
review-by: 2027-02
related: [nemotron-dory2-4b.md, qwen4-splash192-drafts.md, gemma-4-26b-splash.md]
---

# Nemotron-Labs Cascade-3 30B-A3B：Splash 能不能跑？

**正式版不能跑，先不換，等 PR 合併。** Splash 1.9.3 會拒絕載入；未合併的 PR 能跑，4-bit 也放得進本機。但 NVIDIA 自報的六項同題成績有五項輸 Qwen4，不值得為它維護自編版。只實測了 1.9.3 的拒絕，沒有下載權重或編譯 PR。

NVIDIA 發布，Hugging Face 倉庫建於 2026-12-18，[OpenMDW-1.1](https://openmdw.ai/license/1-1/) 授權。查核版本為 [`382ac0c`](https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B/tree/382ac0c782af4bf77e1648df08cbfd219b99dcf1)。只支援文字，上下文上限 1,048,576 tokens。

## Splash 1.9.3 的錯誤

2026-12-31 在本機執行 `splash serve --model`，兩種格式都在下載權重前被拒絕：

| 來源 | 錯誤 |
|---|---|
| `nvidia/Nemotron-Labs-Cascade-3-30B-A3B` | `no supported model has this architecture (its config has no text_config and is of model type nemotron_h)` |
| `bartowski/Nemotron-Labs-Cascade-3-30B-A3B-GGUF:Q4_K_M` | `unsupported GGUF model architecture: nemotron_h_moe` |

缺的是整個架構：52 層裡有 23 層 Mamba-2、23 層 ReLU² MoE、6 層無位置編碼的 attention。換量化版或改設定都沒用。`main` 在 2026-12-28 的 `0f6074d4` 也還沒有。

## 能跑的 PR

- **[#1343](https://github.com/incoai/splash/pull/1343)：** 專為這個模型寫，支援 BF16、MLX 與 GGUF。從 1.8.2 分出，2026-12-19 後沒有更新，沒有 review，與 `main` 有 53 個檔案衝突。
- **[#1397](https://github.com/incoai/splash/pull/1397)：** 疊在 #1343 上，已併入 1.9.1，另加 Nemotron 3.5 Lightning 與查表草稿。要自行編譯就選這個，但它也與 `main` 衝突。

#1343 作者在 M4 Max 128 GB 的自測，單路、無草稿：

| 權重 | 大小（GiB） | 生成（tok/s） |
|---|---:|---:|
| BF16 | 57.8 | 57.9–60.1 |
| Q8_0（`--weights auto`） | 29.8 | 93.1–98.4 |
| MLX 8-bit | 29.8 | 88.8–98.0 |
| GGUF Q4_K_M | 23.4 | 114.1–118.0 |

作者回報工具呼叫、前綴快取與四路並行都通過。

## 放到 M4 Pro 48 GiB

- **記憶體：** BF16 放不下。Q4_K_M 權重 23.4 GiB，現役 Qwen4 的服務峰值約 [23 GiB](qwen4-splash192-drafts.md)，兩者不能同時載入。
- **速度：** `[INFERENCE]` 會明顯低於 M4 Max。最接近的參考是同架構的 Nemotron 3.5 Lightning，#1397 作者在 M3 Pro 上量到約 47 tok/s，含查表草稿、不含 MTP。
- **草稿：** 兩個 PR 都沒有預設的 DFlash2。社群有[一份](https://huggingface.co/leventct/Nemotron-Labs-Cascade-3-30B-A3B-DFlash2)，作者在 RTX 4090 上量到快 1.42 倍；沒找到搭配 Splash 的實測。

## 和 Qwen4 35B-A3B 比

[NVIDIA 模型卡](https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B)中兩者都有分數的六項，沒有繁中成績：

| 測試 | Cascade-3 | Qwen4 |
|---|---:|---:|
| NL2Repo | **55.6** | 51.7 |
| Terminal Bench 2.1 | 85.3 | **85.7** |
| Terminal Bench 4.0 | 19.1 | **19.9** |
| Terminal Bench 4.1 | 18.5 | **21.2** |
| DeepSWE v1.1 | 55.4 | **61.8** |
| FrontierCode-AA 2.0 | 15.7 | **16.1** |

## 何時再測？

**Orca 自動化「Splash 支援 Cascade-3 時通知（不重測）」每天 01:20 檢查**，條件成立時由 `muse` 機器人傳 Slack 私訊通知一次。Splash 常把 PR 併入整批發布，再將原 PR 關成「未合併」，所以除了 #1343 的合併狀態，也看 `main` 的 `install/families.py` 有沒有列入 Cascade。#1343 關閉逾 30 天仍未進 `main`，或找不到該檔案，也會通知。

進 `main` 不等於進正式版，要等下一版才能用現役安裝方式測。屆時先比繁中與較難程式題，贏過 Qwen4 才考慮換。

不想等的話，可用 MLX-LM 0.32.2 跑 [MLX 4-bit 版](https://huggingface.co/mlx-community/Nemotron-Labs-Cascade-3-30B-A3B-MLX-4bit)（17.78 GB）先測品質；轉檔者已驗證能載入，本機未試。
