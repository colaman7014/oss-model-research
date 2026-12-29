# LoopedQwen v3.1.2：M4 Pro 48 GiB 可實測嗎？

**可以實測 4-bit 推論、循環深度和 LoopCD；目前還沒在本機跑過。** 這不是 Inkling 的 LoRA，而是讓 **dense Qwen3.8-27B** 重跑中間層的 adapter，需搭配 Qwen 的 MLX base 和支援該前向流程的 runtime。現有 Inkling IQ4_NL、Inkling safetensors、mkserve 或 nanoattention 都不是這個實驗可直接沿用的底座／引擎。建議先做離線 Python／MLX 4-bit 小測，再另測 native `mlx-serve` 的 MTP；不要以本機為完整 BF16 訓練或 H200 跑分的重現環境。[發布版][release] · [權重卡][weights]

## 架構與可取得性

凍結 Qwen 64 層 dense trunk；0–23、40–63 各跑一次，中間 24–39（16 層）跑 `T` 次。`T=1/2/3/4` 對應 64／80／96／112 次 layer visits，並非增加等量權重。`T=1` 是 identity control，仍要在所選 backend 驗證；多 pass 用 gated workspace、跨 pass mixer 和 pass-conditioned LoRA。`LoopCD-Hidden` 用末 pass 與參考 pass 的 hidden 差向量外推，屬**會影響輸出**的解碼配置，不是 speculative parity。MTP 是另外的 calibrated draft，可用 target 驗證；不得把 `少生成 tokens`、`增加 tok/s` 和 `總時間變短` 當成同一指標。Flash-Next 有不同架構／miniature invariant 測試，不拿 dense 27B 的 adapter 或分數替它背書。[程式][model] · [LoopCD review][loopcd] · [Flash design][flash]

| 檔案／環境 | 實際需求與這台的判斷 |
|---|---|
| 4-bit MLX base | `mlx-community/Qwen3.8-27B-4bit@b935172e…` 三個 shards **16.05 GB**（另有 tokenizer 等）；HF dry-run 約 **16.1 GB**。作者在 M2 Max 的 looped Hard-18 報 **22–25.7 GB** 峰值；本機可先單路短窗。 |
| 8-bit MLX base | `mlx-community/Qwen3.8-27B-8bit@1159008f…` **29.50 GB** weights。作者報約 34–37 GB 峰值；48 GiB 有機會，較受 OS／KV／併發影響，不作首測。 |
| v3.1 adapter | `v3.1/ckpt_200.safetensors` **251,489,886 bytes（約 240 MiB）**，SHA-256 `f2f8e31f596384ce7ce04aba43aac76d0215a3db48dd9e9393b0cf42fd1ec1f6`；連同同名 `.json` 取固定 HF 修訂 `121768407da1c98dc883dc5b2390cfaa06d234a3`。這是作者預設 v3.1，不是 v3 final，也不是早期 Gate 4 的 `ckpt_300`；metadata 的訓練 `T_max=4`。 |
| Native MTP | 可選 `model-mtp.safetensors` **849,400,409 bytes（約 810 MiB）**；另需釘住 `mlx-serve v26.11.4` 與 plugin `0.3.5`（`v3.1.2` release）。作者的 24 GB M4 Pro 實測是 **Bonsai 1.76-bit**，非 4-bit；12.5 GB 為其 32K MTP 配置，6 路 12.1 GB／18.35 tok/s 是另一個 **無 MTP** 合計測試。 |
| BF16／原訓練 | 基底 BF16 已約 54 GB，不適合 48 GiB 全常駐。作者曾報 H100 上 Stage 1A 62.73 GB、較早 Gate 4 訓練 108 GB；完整訓練資料／中間 checkpoint 未核實可公開取得。論文量級重訓：不建議。 |

本機確認 Apple M4 Pro／48 GiB、約 196 GiB 可用磁碟、Xcode、uv Python 3.12。常見 MLX 模型路徑沒有找到可重用的 Qwen base，也沒找到 `mlx-serve` 安裝；不要把「0 GB 重新下載」當成本機事實。已 dry-run HF 下載清單與 Python 依賴（解析到 `mlx-lm 0.32.2`；作者 handoff 的歷史組合是 `mlx 0.32.2`／`mlx-lm 0.31.3`）。解析成功不保證載入或 kernels 相容；正式跑應在獨立 venv 凍結實際版本。[4-bit manifest][base4] · [8-bit manifest][base8] · [requirements][req] · [訓練計畫][training] · [handoff][handoff]

## 報告數字怎麼看

| 宣稱 | 公開證據與限制 |
|---|---|
| LiveCodeBench `72.6% → 78.9%` | 作者彙總 127/175 → 138/175，v3 final `T=3`、80K、無 LoopCD；平均生成 31,566 → 15,117 tokens。`85.0%` 則是 **v3.1 `T=2`、64K 的 51/60 子集**，不能換進 175 題欄。 |
| LoopCD `+3.2 pp` | 作者在同一 v3.1 `T=3`、24K、314 個混合題比較 `ω=0`／`0.15`：269 → 279 題通過（15 勝、5 負）。不代表每個領域改善。 |
| 4-bit 比 baseline 又準又快 | M2 Max 的 Hard-18 診斷集 `T=1` 7/18、`T=3+CD` 9/18，單路 **16.68 → 15.12 tok/s**（逐 token 變慢），但 **198.7 → 153.6 s/題**（生成較少）。18 題是選出的邊界子集，差兩題，不能外推到日用或 M4 Pro。 |
| `2–3.5×` 時間／MTP 速度 | 張貼的 M5 Max 與 H200 結果、不同量化、不同題目上限或部署配置不能相除。作者亦有早期配對 45 題 GSM8K：`T=2` 較少觸頂，但實際慢 37%。 |

從倉庫能核對部分逐題通過、token 數、截斷和輸出尾段，不是所有 run 的完整 prompt／完整輸出。首頁合併 v3/v3.1、不同 cap 和子集；完整 v3 表也有下降的項目（如 GPQA 172/198 → 163/198）。對本機應先測相同題集的完成率，再測生成量與 wall time，不把「想得短」當成「答得對」。[v3 scorecard][scores] · [v3.1 JSONL][raw] · [Hard-18 選題][hard] · [LoopCD review][loopcd]

## 可執行的最小方案

1. **先不用 installer。** 取 Git tag `v3.1.2`（`556e3e6c446a0323f672390d5ca05ad9ab2e3e84`），查閱來源；準備獨立 Python 3.12 venv，從上述修訂只下載 4-bit base 及 `ckpt_200` 配對檔，核對權重 SHA-256。不執行 `curl | bash`、`.dmg` 或 README 的第三方安裝指令；該 installer 會碰 Homebrew tap／trust、全域 plugin 設定、quarantine 和瀏覽器。Python 版仍是第三方執行碼，先審查再用無憑證、禁網路、只可讀必要檔案的程序隔離；`HF_HUB_OFFLINE=1` 只避免 Hub 下載，**不是網路沙箱**。[installer][installer] · [runner][runner]
2. **先做 128–256 tokens 的真機 smoke**：準備妥才暫停現有 IQ4_NL；單一程序用本地 base、adapter、無 MTP、短輸入。`--passes 3 --omega 0.15` 且不傳 `--no-thinking`（它會關掉實際 LoopCD）。短 cap 可能只輸出思考；smoke 判定要能載入、產生有限的輸出、沒有 NaN 或記憶體壓力，不能當品質分數。可先跑不含 27B 的 miniature invariant，但僅證明 synthetic 模型路徑。

   ```sh
   HF_HUB_OFFLINE=1 .venv/bin/python scripts/run_mlx.py \
     --model "$BASE4" --checkpoint "$ADAPTER/ckpt_200.safetensors" \
     --passes 3 --omega 0.15 --no-mtp --max-tokens 256 \
     --prompt 'What is 17 × 12 − 39? Give the numeric result and one line of arithmetic.'
   ```

3. **有效配對**：原 stock MLX vs wrapper `T=1, ω=0` 先用 greedy 核對 token identity；再用同底座、模板／思考設定、題目、種子、sample 參數和上限，比 `T=1`, `T=2`, `T=3`（`ω=0`），及同 `T=3` 的 `ω=0.15`。首輪直接用 6–12 個有可驗收答案的數學／程式／約束題，程式題只在受限 verifier 執行；記正確數、未答／觸頂、生成 tokens、首 token、解碼速度、wall time 及峰值／swap。`run_mlx.py` 的印出比率包括 prefill，只適合 smoke；正式比較需額外計時，不能當原廠 decode-only。驗證完恢復 IQ4_NL。80K 或 Hard-18 全格點留到小樣本確認可行。
4. **MTP 獨立測**：只有要驗證 speed claim 才加。用 `mlx-serve v26.11.4` + `liblooped_qwen38` v0.3.5、獨立 home／plugin 目錄與 loopback；以 [exporter][export] 的 `--base-model`、`--checkpoint`、`--mtp` 明確指定本地檔案，`--out` 與 base 不重疊。`plugin check` 後再同深度開／關 MTP，驗 greedy parity、draft 接受率和真實 wall time；別相信設定有寫就代表生效。舊 exporter 有 symlink 覆寫 base 設定風險，舊 plugin 有 Bonsai MTP 的錯誤路徑問題，釘 v3.1.2 並用新目錄。若目標是小記憶體上限才另測 Bonsai。[plugins][plugin] · [native host release][host]

本次僅讀原始碼、權重 manifest、跑分記錄、下載／依賴 dry-run、本機唯讀檢查；沒有下載完整權重、安裝第三方 runtime 或跑推論，現有 `:8080` 健康未動。

[release]: https://github.com/jasontitus/loopedqwen/releases/tag/v3.1.2
[weights]: https://huggingface.co/sliderforthewin/Looped-Qwen3.8-27B/tree/121768407da1c98dc883dc5b2390cfaa06d234a3
[model]: https://github.com/jasontitus/loopedqwen/blob/v3.1.2/looped_qwen38.py
[loopcd]: https://github.com/jasontitus/loopedqwen/blob/v3.1.2/docs/V31_AND_LOOPCD_REVIEW.md
[flash]: https://github.com/jasontitus/loopedqwen/blob/v3.1.2/docs/QWEN38_FLASH_LOOP_DESIGN.md
[base4]: https://huggingface.co/mlx-community/Qwen3.8-27B-4bit/tree/b935172e4bb5dcd0543774a34748fb92422e3027
[base8]: https://huggingface.co/mlx-community/Qwen3.8-27B-8bit/tree/1159008f24a3f97d7afd366fcfee9a79f3bd2b94
[req]: https://github.com/jasontitus/loopedqwen/blob/v3.1.2/requirements.txt
[training]: https://github.com/jasontitus/loopedqwen/blob/v3.1.2/docs/V3_PLAN.md
[handoff]: https://github.com/jasontitus/loopedqwen/blob/v3.1.2/HANDOFF.md
[scores]: https://github.com/jasontitus/loopedqwen/blob/v3.1.2/runs/v3_bugopt/V3_SCORECARD.md
[raw]: https://github.com/jasontitus/loopedqwen/tree/v3.1.2/runs/v3_bugopt/vllm_eval_v31
[hard]: https://github.com/jasontitus/loopedqwen/blob/v3.1.2/scripts/eval_hard18_and_bonsai.py
[installer]: https://github.com/jasontitus/loopedqwen/blob/v3.1.2/install_mac.sh
[runner]: https://github.com/jasontitus/loopedqwen/blob/v3.1.2/scripts/run_mlx.py
[export]: https://github.com/jasontitus/loopedqwen/blob/v3.1.2/scripts/export_mlx_serve_pack.py
[plugin]: https://github.com/jasontitus/loopedqwen/tree/v3.1.2/plugins/looped_qwen38
[host]: https://github.com/ddalcu/mlx-serve/releases/tag/v26.11.4
