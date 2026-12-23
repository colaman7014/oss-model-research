---
title: "Muse Bot 在 M4 Pro 上怎麼選圖像模型？繁中圖卡、漫畫與參考圖改圖"
date: 2026-12-22
type: evergreen-note
status: active
tags: [image-generation, flux2, qwen-image, m4-pro]
related: []
---

# Muse Bot 在 M4 Pro 上怎麼選圖像模型？繁中圖卡、漫畫與參考圖改圖

2026-12-22｜M4 Pro、48 GiB、MFLUX 0.24.0。**先留 FLUX.2 畫底圖、Qwen-Image-2512 畫短字；四格漫畫先試 ERNIE-Image-Turbo，密排長文再考慮 Boogu Base。** 要求零錯字的標題、數字和對白，用獨立文字圖層。沒有一款候選已證明在這台 Mac 上全面勝出。

## 先看 Muse 真正在用什麼

本機依據：`~/.orca/bots/muse/` 下的 `.orca/bot-tools.json`、`.agents/hooks/muse-image-mcp.py`、`SOUL.md`、`skills/four-panel-comic/SKILL.md` 和 `tmp/muse-images/` 的 PNG 內嵌資料。這是既有輸出回查，不是新跑的盲測。12/8 至 12/22 留存的 78 張 `render-*.png` 中，76 張是 FLUX.2，另外兩張分別是 Qwen 2512 和 2.1 Turbo。Boogu 有獨立測試圖。模型接入時間不同，不能把數量當成偏好投票。

| Muse `model` | 步數／逾時 | 現存權重 | 現行用途與建議 |
|---|---:|---:|---|
| `flux2-klein-4b` | 4／90 秒 | 4.29 GiB | 預設。512² 無參考圖的 20 張，生成時間中位數 9.22 秒；有參考圖的 6 張為 36.83 秒。適合快稿、角色底圖。 |
| `qwen-image-2.1` | 8／240 秒 | 30.21 GiB | 實際指向 **Turbo**，非已移除的標準版。可改圖；限授權允許的研究／評估。 |
| `qwen-image-2512` | 30／900 秒 | 53.74 GiB | 四格技能指定的多字選項，只能文生圖。短字最有本機證據，但要等數分鐘。 |
| `boogu-image-turbo` | 4／240 秒 | 35.81 GiB | 文生圖。先保留為寫實及中英短字對照，不因一次失字就淘汰。 |

`SOUL.md` 仍只描述 FLUX，實際工具有四個選項。MCP 一次最多收一張 `reference`、只允許一個產圖工作、離線且失敗不切模型。方形只有 512²，4:5 是 512 × 640，最大長邊 768。**即使模型能吃多張參考圖，目前工具也傳不進去。** [MFLUX 0.24 的 2.1 Turbo 指引](https://github.com/mflux-community/mflux/blob/v.0.24.0/src/mflux/models/qwen21/README.md#turbo-8-steps)建議 1024 像素以上；[Boogu 指引](https://github.com/mflux-community/mflux/blob/v.0.24.0/src/mflux/models/boogu/README.md)則建議 1024² 用 8 步。不能只放大解析度而沿用同一套步數與逾時。

### 白熊圖：重新讀原圖，修正版本混淆

兩段目標文字是氣泡「從今以後」、木牌「別想白熊」。對照 PNG 的 `model`、`quantize`、`prompt`、`seed` 及 `generation_time_seconds`。皆 Q4；同組提示相同，兩組提示不同。[MFLUX 計時說明](https://github.com/mflux-community/mflux/blob/v.0.25.0/src/mflux/models/common/README.md#what-generation_time_seconds-measures)：通常不含載入，各家是否計入解碼也不同，不能當成 Slack 等候時間。

| 圖檔（相對於 `tmp/muse-images/`） | 真正模型 | 尺寸／seed | 秒 | 肉眼核對 |
|---|---|---|---:|---|
| `tc-test-flux2klein.png` | FLUX.2 Klein | 768²／7 | 17.35 | 兩處都錯 |
| `tc-test-boogu.png` | Boogu Turbo | 768²／7 | 42.85 | 木牌可辨，氣泡末字錯 |
| `tc-test-qwen20b.png` | Qwen 2512 | 768²／7 | 634.71 | 兩處字可辨且正確，木牌保留引號 |
| `tc-test-qwen21.png` | **Qwen 2.1 標準版** | 768²／7 | 60.92 | 氣泡與字都異常；不是 Turbo 的成績 |
| `render-hbe5zp6f.png` | Qwen 2.1 Turbo | 512²／624047404 | 29.37 | 木牌可辨，氣泡缺字且錯字 |
| `render-5apkge0a.png` | Qwen 2512 | 512²／294002756 | 365.15 | 兩處文字均正確 |

512² 組種子不同；768² 不是現役四款的同場比較。2512 的熊偏寫實，Boogu 的熊更像提示要求的扁平插畫。兩張短字成功不等於繁中長文可靠。

## 現役模型：生成、改圖與授權分開看

下表列原廠建議或範例（寬 × 高，像素），不是 MFLUX 預設值或 M4 Pro 實測。步數不能直接換算成出圖時間。[Black Forest Labs 的延遲比較](https://bfl.ai/blog/flux2-klein-towards-interactive-visual-intelligence)用的是 GB200、BF16。

| 模型與原廠資料 | 步數與尺寸 | 生成與參考圖編輯 | 中文及排版限制 | 權重授權 |
|---|---|---|---|---|
| [FLUX.2-klein-4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) | 範例 4 步、1024 × 1024 | 文生圖、單圖與多圖編輯；[klein 規格](https://docs.bfl.ai/flux_2/flux2_overview#which-model-to-choose)列最多 4 張參考圖 | 模型卡標示英文，明列圖中文字可能失真或錯誤。 | Apache 2.0 |
| [Qwen-Image-2.1-Turbo](https://huggingface.co/Qwen/Qwen-Image-2.1-Turbo) | 建議內建 8 步排程；直式海報 1696 × 2528、改圖 2048 × 2048 | 文生圖、透明圖、單圖編輯與多圖合成，有四圖合成範例 | [原廠海報](https://huggingface.co/Qwen/Qwen-Image-2.1-Turbo/resolve/main/assets/turbo-poster.png)用簡體「寻味世界」，不能據此判定繁中字形。 | [Qwen Research](https://huggingface.co/Qwen/Qwen-Image-2.1-Turbo/blob/main/LICENSE) |
| [Qwen-Image-2512](https://huggingface.co/Qwen/Qwen-Image-2512) | 範例 50 步；橫式 1664 × 928、方形 1328 × 1328 | 文生圖，非指令改圖版 | 原廠以簡中投影片、資訊圖示範排版改善；逾萬輪盲評是整體偏好，不是繁中校字。 | Apache 2.0 |
| [Boogu-Image-0.1-Turbo](https://huggingface.co/Boogu/Boogu-Image-0.1-Turbo) | 通常 3～4 步，規格表列 4 步；支援 1K，例 1024 × 1024 | 文生圖，主打寫實與中英文字；改圖是另一組權重 | 原廠明列長文、密排、小字可能錯漏或跑版。密排建議的 2K 不適用這款 Turbo。 | Apache 2.0 |

**研究用途有兩種不同含義。** [Qwen 授權第 1(i)、2 條](https://huggingface.co/Qwen/Qwen-Image-2.1-Turbo/blob/main/LICENSE)把非商用限定為研究或評估；用該權重做商業製圖須另取得授權，不能因 Bot 在本機執行就視為可用。[Boogu 團隊](https://huggingface.co/Boogu/Boogu-Image-0.1-Turbo)則採 Apache 2.0，另提醒這是研究專案，正式部署前須加上內容審核等防護。

## 哪些候選有機會更適合？

從 [HF 文生圖清單](https://huggingface.co/models?pipeline_tag=text-to-image&sort=trending)、[MFLUX 社群 Q4](https://huggingface.co/models?author=mflux-community&search=mflux-q4)與 [MLX 社群新模型](https://huggingface.co/models?author=mlx-community&pipeline_tag=text-to-image&sort=modified)交叉篩選。以下無本機候選試跑。GiB 為 HF 指定版本的 `.safetensors` 合計（不含設定、分詞器），不是記憶體峰值。已裝 CLI 也不代表 Muse 已接入。

### 先試已裝 MFLUX 0.24 能跑的架構

| 優先任務 | 候選／權重 | 選它的理由與限制 |
|---|---|---|
| 四格漫畫、同頁多區文字 | [ERNIE-Image-Turbo](https://huggingface.co/baidu/ERNIE-Image-Turbo) · [6.16 GiB](https://huggingface.co/api/models/mflux-community/ernie-image-turbo-mflux-q4/revision/4733fb0c1663bb7f99eddef360a7e881a344d109?blobs=true) | Apache 2.0，8 步。原廠明列分鏡、多格構圖、密排。[MFLUX](https://github.com/mflux-community/mflux/blob/v.0.24.0/src/mflux/models/ernie_image/README.md) 可做 img2img，不代表能跨頁鎖定人物。首輪只加一款就選它。 |
| 跨格角色、道具定位 | [FLUX 3 Image Klein](https://huggingface.co/black-forest-labs/flux-3-image-klein) · [4.96 GiB](https://huggingface.co/api/models/mflux-community/flux-3-image-klein-mflux-q4/revision/79c0034de040c460e9685bf0127f40af042a2abe?blobs=true) | [16 步、最多 10 張參考圖](https://github.com/mflux-community/mflux/blob/v.0.24.0/src/mflux/models/flux3/README.md)與[物件位置框](https://docs.bfl.ai/flux_3/flux3_image_bounding_boxes)。同文件 M4 Pro 64 GB、Q4、1024² 每步約 7 秒；只算 16 步已約 112 秒，不能照搬 FLUX.2 的 90 秒上限。須先核對 [Kommunity 授權](https://huggingface.co/black-forest-labs/flux-3-image-klein/blob/main/LICENSE.md)，不是 Apache。 |
| 輕量中英短標、寫實 | [Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) · [5.49 GiB](https://huggingface.co/api/models/mflux-community/z-image-turbo-mflux-q4/revision/f427e257d8e6ffa03edd4d9ac554a05809da456c?blobs=true) | Apache 2.0，原廠 9 步設定對應 8 次模型運算。適合和 Boogu Turbo 比速度及短標；沒有密排領先證據。 |
| 標題、日期、圖說按指定區域定位 | [MOSS-Image-SFT](https://huggingface.co/OpenMOSS-Team/MOSS-Image-SFT) · [6.94 GiB](https://huggingface.co/api/models/mflux-community/moss-image-sft-mflux-q4/revision/bc3b8a2c0bfa5919d9ba18101633dca007a9a6b6?blobs=true) | Apache 2.0，[實驗性 JSON 排版](https://github.com/OpenMOSS/MOSS-Image/blob/main/USERGUIDE_ZH.md)可拆文字與位置。預設 50 步，非快速改圖；要測長提示先用 [0.25.0](https://github.com/mflux-community/mflux/releases/tag/v.0.25.0) 修正黑圖問題。 |

### 中文成績為何不只看一張榜

[百度公開同表](https://github.com/baidu/ERNIE-Image#benchmark)中，ERNIE Turbo 取無提示改寫版本。兩個欄位衡量不同任務，不是臺灣繁體逐字命中率，也不是 Mac Q4 數據。

| 模型 | OneIG-ZH Text | LongText-Bench-ZH |
|---|---:|---:|
| ERNIE-Image-Turbo | 0.9086 | 0.9675 |
| Qwen-Image-2512 | 0.9830 | 0.9647 |
| Z-Image-Turbo | 0.9820 | 0.9260 |

換成多區密排，[UltraText Bench 表 5 與敏感度分析](https://arxiv.org/html/2610.09823v1)的中英綜合分為 **Boogu Base 77.89、Qwen 2512 67.96、Boogu Turbo 67.79**。這是視覺語言模型評分，各模型採各自設定，解析度不同，後兩者的微小差距不宜排名。**若重點是整張懶人包原生排字，最值得另測的是 Base，不是把 Turbo 步數增加。**

[Boogu Base](https://huggingface.co/Boogu/Boogu-Image-0.1-Base) 是另一套 Apache 2.0 權重，原廠建議密排用 2K。[Swift MLX 移植](https://github.com/xocialize/boogu-image-swift)為 30 步，文生圖面積上限 1536²，不能重現原廠 2048² 設定；M5 Max、1024²、int4 峰值 24.84 GB。以該移植的 [Q4 主體和 VAE](https://huggingface.co/api/models/mlx-community/Boogu-Image-0.1-Base-4bit/revision/ce80bab5737cf123a4a60a427a1944559b094d5c?blobs=true) 7.67 GiB 加[完整文字編碼器](https://huggingface.co/api/models/Qwen/Qwen3-VL-8B-Instruct/revision/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b?blobs=true) 16.33 GiB 計，無快取複用時約 24 GiB。不是現有 `mflux-generate-boogu` 的切換參數。

### 願意換執行工具時

- **資訊圖兼指令改圖：[SenseNova-U1.6](https://huggingface.co/sensenova/SenseNova-U1.6-8B-MoT)**（Apache 2.0）。[4 步 Q4](https://huggingface.co/mlx-community/SenseNova-U1.6-8B-MoT-4step-4bit)及 [8 步 Q4](https://huggingface.co/mlx-community/SenseNova-U1.6-8B-MoT-8step-4bit) 各約 11.8 GB，二選一即可。[Swift 移植](https://github.com/xocialize/sensenova-u1-swift)可改圖，**尚未移植自我校正**，不能套用原廠密排相對改善 7% 的結果。若只想升級 [MFLUX 0.25](https://github.com/mflux-community/mflux/blob/v.0.25.0/src/mflux/models/sensenova/README.md)，支援的是 U1.5 文生圖；上游 M4 Pro 1024² 配 8 步 LoRA 約 25 秒去噪，不是完整出圖時間。
- **留白、透明底、設計稿：[Ming-Image-0.2-Design](https://huggingface.co/inclusionAI/Ming-Image-0.2-Design)**（MIT，12 步）。[Swift 混合量化版](https://huggingface.co/mlx-community/Ming-Image-0.2-Design-4bit)為 4-bit 語言模型、8-bit 連接器與 DiT，[權重 19.08 GiB](https://huggingface.co/api/models/mlx-community/Ming-Image-0.2-Design-4bit/revision/7a660defe26afdf9adabc5901ebf15b5d9d1fb9c?blobs=true)。移植者測得 20 個預留區都沒有字，但 4 個是透明洞，應明示背景並驗收透明度。不是 [MFLUX 的 Ming 0.1](https://github.com/mflux-community/mflux/blob/v.0.25.0/src/mflux/models/ming_image/README.md)。
- **暫不重裝 [Ideogram 4.6 dev](https://huggingface.co/ideogram-ai/Ideogram-4.6-dev)**。[MFLUX 0.25](https://github.com/mflux-community/mflux/blob/v.0.25.0/src/mflux/models/ideogram4_6/README.md)已支援參考圖編修；缺乏繁中優勢證據，[小企業商用例外](https://ideogram.ai/legal/ideogram-4-6-non-commercial-model-agreement/)對營收及模型服務有限制。除非需求是保留背景只換局部字樣，否則排後面。

## 磁碟與驗收建議

四款現存權重共 124.05 GiB，只有 FLUX 已是預量化。若其餘改成 MFLUX 社群預量化 Q4：[2512](https://huggingface.co/api/models/mflux-community/qwen-image-2512-mflux-q4/revision/f30c76ff30977000ffdc27fafdd4516bb1c3b44e?blobs=true) 25.70、[2.1 Turbo](https://huggingface.co/api/models/mflux-community/qwen-image-2-1-turbo-mflux-q4/revision/84970354375db04f65d3cd23ee7890ca11956e37?blobs=true) 9.27、[Boogu Turbo](https://huggingface.co/api/models/mflux-community/boogu-image-turbo-mflux-q4/revision/e76bfeafb038134a15078ea5c2c8f5e90b249336?blobs=true) 10.55 GiB，加原有 FLUX 後約 **49.81 GiB，理論減少 74.24 GiB**。這只比較檔案大小，不保證生成效果、速度或記憶體等同。

[0.25.0 發行說明](https://github.com/mflux-community/mflux/releases/tag/v.0.25.0)指出，已有完整原版快取時仍會沿用它。Muse 還會檢查原廠目錄並強制離線。**不能先刪原版或只升級套件**：先指定新權重、同步快取檢查，在離線環境驗證文生圖及可用的改圖路徑，再決定是否替換。

建議第一輪只測 ERNIE 與現役對照。每題固定三個種子，分 512² 現況與 1024² 品質組，分開記錄從送出到 PNG 可讀的耗時、記憶體峰值和逾時。用「從今以後／別想白熊」、「臺灣製造／髮型與發展／後臺／週六 12:30／NT$1,280」檢查整段完全正確、簡繁替換、漏字與位置。漫畫另評四格順序、圍巾顏色、道具和對白歸屬；改圖只對有相同參考輸入能力的模型比背景漂移。若仍需人工改字，就和既有 `posts/four-panel-comic-demo/overlay.py` 補字流程比**可交付成品**的總時間，而非只比生成速度。
