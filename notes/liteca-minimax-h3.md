---
title: "LiteCa：MiniMax-H3 特徵快取省 98%，實際省到什麼？"
date: 2026-12-24
type: evergreen-note
status: active
tags: [liteca, minimax-h3, video-generation, feature-cache, diffusion]
review-by: 2027-02
related: [muse-image-models.md]
---

# LiteCa：MiniMax-H3 特徵快取省 98%，實際省到什麼？

**數字屬實，但省的是「加速用的快取」，不是模型本體；本機 M4 Pro 用不上。** 和既有快取法相比，速度只多約 6–9%，主要價值是讓高解析度影片也開得了快取。

2026-12-24 查核[かぶまる貼文](https://x.com/kabumaru555/status/2135960408800571421)、[論文](https://arxiv.org/abs/2612.06318)與 [repo（`b123ec1`）](https://github.com/samynhn/LiteCa/tree/b123ec1)。未在本機執行。

## 是什麼

陽明交通大學團隊的擴散模型加速法，Apache-2.0，免重新訓練。它把每層各存一份的特徵，壓成一份殘差加少數幾份彙總，再於完整計算的步驟校正誤差。論文 2026-12-03 上 arXiv；[README](https://github.com/samynhn/LiteCa/blob/b123ec1/README.md) 稱 12-17 獲 ICLR 2027 錄取，查核時 OpenReview 搜尋結果仍顯示「Conference Submission」。

## MiniMax-H3 的數字

論文表 2 與表 12：672 × 384、124 影格、單張 RTX Pro 6000（96 GB）。PSNR 是與完整計算的輸出相比。

| 方法 | 快取 GiB | 秒 | 加速 | PSNR |
|---|---:|---:|---:|---:|
| 完整計算 | — | 123.70 | 1.00× | — |
| HiCache（既有，逐模組快取） | 19.560 | 43.32 | 2.86× | 20.334 |
| LiteCa-Hi，rank 1 | 0.391 | 40.97 | 3.02× | 20.872 |
| TaylorSeer（既有，逐模組快取） | 19.560 | 45.05 | 2.75× | 19.522 |
| LiteCa-TS，rank 0（等於只存殘差） | 0.196 | 40.48 | 3.06× | 19.819 |
| LiteCa-TS，rank 3 | 0.782 | 41.91 | 2.95× | 20.230 |

## 貼文沒講清楚的

- **3 倍是和「完全不用快取」比。** 換成既有快取法，43.32 秒變 40.97 秒，約快 6%。貼文說雲端費用省 67% 算術正確，但 HiCache 已能省 65%。
- **2.61 倍出自[專案頁](https://samynhn.github.io/LiteCa/)的另一組設定**，同頁的逐模組快取是 2.36 倍。
- **大部分節省來自只存殘差。** rank 0 已省 99%；LiteCa 自己的彙總與校正，在 TaylorSeer 上再把 PSNR 拉高約 0.4 dB，在 HiCache 上不到 0.2 dB。
- **輸出會變。** PSNR 約 20 dB，表示畫面和完整計算明顯不同，不是無損加速。
- **16 GB 顯示卡不會因此跑得動 H3。** [H3 主模型 33B，文字編碼器是 Qwen3-VL-32B](https://huggingface.co/MiniMaxAI/MiniMax-H3)。論文圖 15 在 1344 × 768、124 影格下，用了 LiteCa 仍需約 69–73 GiB；既有快取法估計 106–182 GiB，單卡 96 GB 跑不了。這才是它最有用的場合。

## 能不能用

- **ComfyUI 節點只支援 FLUX.1。** [H3 要走 Modular Diffusers](https://github.com/samynhn/LiteCa/blob/b123ec1/README.md#use-with-diffusers)，附的 `run.py` 也不含 H3。
- **`enable_model_cpu_offload()` 目前會出錯**，兩種呼叫順序都失敗，修正在 [PR #6](https://github.com/samynhn/LiteCa/pull/6)，未合併。顯存不足的人正好需要它。
- **8 步 Turbo 版用預設值沒有效果。** [H3 預設](https://github.com/samynhn/LiteCa/blob/b123ec1/src/liteca/models/minimax_h3/config.yaml)前 8 步全部完整計算，而 [lightx2v Turbo](https://huggingface.co/lightx2v/Minimax-h3-Turbo) 總共就 8 步。`[INFERENCE]` 改小暖身步數可以開啟，但論文沒有測少步數版本，畫質未知。
- **本機 Mac：** 官方範例以 CUDA 執行，未見 Metal 或 MLX 支援。現役 FLUX.2 Klein 走 MFLUX、只跑 4 步，也不在支援清單。
- **H3 授權另計。** [授權條款](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE)排除歐盟、英國、韓國、美國，連輸出也不得在區外使用；年營收超過 2,000 萬美元需書面授權。

## 何時再看

租用 CUDA 顯示卡、以完整步數跑 H3 768p 時值得用。其餘情況等 ComfyUI 支援 H3 且 PR #6 合併。
