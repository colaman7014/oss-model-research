---
title: "Mistral 5 Nano 95B:本機實測、社群三路比較與 48 GB Mac 的定位"
date: 2026-12-24
type: evergreen-note
status: active
tags: [mistral, nemochonk, moe, apple-silicon, comparison]
related: [muse-glimmer-1.5.md, swift-qwen4-35b-a3b.md]
---

# Mistral 5 Nano 95B(NemoChonk-Nano-95B-A7B-Preview):本機實測、社群三路比較與 48 GB Mac 的定位

**不取代 Qwen4 或 Muse。** 2.6-bit 版在本機跑得動,較難程式題 11/11 全對,但同題總時間是 Muse 的 4.7 倍,而且要獨占整台機器。值得留作「難題慢慢想」的選項,不適合日常。

Mistral 與 NVIDIA  jointly pretrain,2026-12-17 發布預覽版:95.2B 總參數、每 token 約 6.7B 啟用的 MoE,1M context,輸入文字＋圖片(模型卡無影片),reasoning 只有 low／high／max、預設 high、**不能關**。授權是 Mistral 5 Ecosystem Open-Weight(MIT 衍生):模型代管或年營收超過 10 億美元要另簽協議——是 Glimmer 1.5 與 Qwen4-35B-A3B(皆 Apache-2.0)之外唯一有附加條款的。除下一節外都是社群與原廠資料;本機現役組合見 [Muse Glimmer 1.5](muse-glimmer-1.5.md) 與 [Swift-Qwen4](swift-qwen4-35b-a3b.md)。

## 本機實測:Q2.5 對現役 Qwen4 與 Muse

2026-12-24,M4 Pro 16 核 GPU、48 GiB。Mistral 用 [OXIL 0.2.7](https://github.com/zach0028/oxil/releases/tag/v0.2.7) 跑 [Q2.5-FITQ-MTP](https://huggingface.co/oxil-engine/NemoChonk-Nano-95B-A7B-OXIL-Q2.5-FITQ-MTP)(專家平均 2.60 bit,34.94 GiB),TQ4 KV、內建 MTP、單請求。Qwen4(zhTW oQ4e)與 Muse(INT4 Q4_K)是現役 Splash 1.9.1 服務。三者用同一批題目與評分程式;Muse 沿用[當天早上的成績](muse-glimmer-1.5-gsq-rco.md#本機實測)。[彙整資料](../sources/mistral-5-nano-q2.5-m4pro-benchmark.json)。

| 品質(`low`) | Mistral 5 | Qwen4 | Muse |
|---|---:|---:|---:|
| 較難程式題,三者同題同種子 | **11/11** | 7/11 | 10/11 |
| 客觀題,嚴格／放寬格式 | 7／7(共 10) | 5／6 | **10／10** |
| 40 題計算與篩選,嚴格／放寬格式 | 39／39 | 32／39 | **40／40** |
| 工具呼叫 | 13/13 | 13/13 | 13/13 |
| 基本程式題 | 3/3 | 2/3 | 3/3 |

| 效能 | Mistral 5 | Qwen4 | Muse |
|---|---:|---:|---:|
| 較難程式題 11 題總時間 | 2,213 秒 | 729 秒 | **470 秒** |
| 同上,每題平均輸出 tokens | 7,438 | 7,533 | **1,508** |
| 繁中生成(九次中位數) | 33.3 tok/s | **98.9** | 24.7 |
| 首 token(同上) | 0.46 秒 | **0.15** | 1.84 |
| 同一份 1,165 列流水帳,總時間 | 51.2 秒 | **40.3** | 51.6 |

- **會做難題,但 `low` 也想很久。** 單題最長 506 秒、18,649 tokens。CSV 題 Qwen4 三次全錯,Mistral 兩次全對。
- **三個客觀題失分:** 繁中校對留下簡體`默认文件`、Python 題誤判共用串列、排序題答案不全。
- **記憶體剛好塞下。** 載入約 20 秒,整機鎖定記憶體最高 36.9 GiB,沒有新增 swap,壓力正常。Qwen4 與 Muse 都必須先釋放權重,不能同時常駐。舊版 0.2.1 在 48 GB M5 Pro 上[曾大量 swap 後失敗](https://github.com/zach0028/oxil/issues/37),本次未遇到。
- **範圍限制:** 使用者中途喊停,較難程式題只跑 11/15,每題 2–3 次;`high`／`max`、長上下文、視覺與抽樣長文都沒測。對手約 4-bit,所以這比的是「這台機器該用誰」,不是模型本身高下。

OXIL 權重、引擎與測試程式已刪除;重跑 OXIL 路線需重新下載權重 `72b3b897` 版,發行檔另需 MLX 0.33.0(放在執行檔上層的 `lib/`)。Splash 1.9.3 原生重測(下一節)用的 UD-IQ2_XXS、UD-IQ3_XXS、草稿與 mmproj 也已於 2026-12-30 全部刪除。

## Splash 1.9.3 原生重測:UD-IQ2_XXS／UD-IQ3_XXS(2026-12-29)

Splash 1.9.3 原生支援 Nano 家族([#1310](https://github.com/incoai/splash/issues/1310)):GGUF 加 tlwu DFlash2 草稿自動掛載、視覺塔啟用、專家不足時 SSD 串流。停 dual 服務騰出整台 48G,用與 v3.5 相同的題組與計時程式(zh／py 各五組取中位＋14 題品質／工具／前綴快取),`--max-context 192K`、`reasoning_effort low`(Nano 的思考關不掉)、temperature 0。[原始資料](../sources/mistral-5-nano-splash-193-benchmark.json)。

| | UD-IQ2_XXS(24 GiB 檔) | UD-IQ3_XXS(38 GiB 檔) |
|---|---:|---:|
| zh 中位 | **68.83 tok/s** | 42.51 tok/s |
| py 中位 | **78.33 tok/s** | 59.42 tok/s |
| draft 接受率(zh／py) | 50.9／49.9% | 38.0／62.1% |
| 14 題品質 | 12/14 | 12/14 |
| 失分題 | tech 缺「2007」;quote 思考耗盡 1536 tokens 沒本文(bot_news 同題通過) | tech 缺「南港」;context(「質量」→「重量」,同 Qwen4／Muse) |
| 峰值記憶體／壓力 | 30.6 GiB／fair・normal | 34.4 GiB／nominal・**warning** |
| 專家常駐 | **全部**(22,224 MiB) | 71%(10,268／14,336 slots)＋SSD 串流;視覺塔 3,187 MiB |
| 4MP 視覺(東京鐵塔四格比較圖) | ✓ 正確 | ✓ 正確 |
| 前綴快取,冷／熱 prompt 處理時間 | 17.5 秒／118 毫秒 | 18.6 秒／126 毫秒 |
| 千字繁中文章,2,048 tokens 內寫完 | 1/5(另 4 次沒有本文) | 3/5 |

- **繁中生成數字比 OXIL Q2.5 高:2.1 倍(IQ2)／1.3 倍(IQ3)**(OXIL 為 33.3 tok/s;題目不同,只能粗比),並多了視覺。短 prompt 處理時間約 0.17 秒(IQ2)／0.4–0.6 秒(IQ3)。
- **IQ3_XXS 是兩者中較適合本機的,但不足以取代現役。** 官方文件對 48 GB 建議的是 ISTA-DASLab 的 GSQ-RCO IQ3_XXS,不是這裡測的 unsloth UD-IQ3_XXS。quote／bot_news 通過、Qwen4 v3.5 沒過,但 Nano 開 `low` 思考且輸出上限較高,Qwen4 關思考,兩者分數不能直接比;同條件的比較見下一小節。
- **IQ2_XXS 快但中文較弱**(文件所說 "loses most in Chinese" 在本機印證):思考冗長到 quote 題 1536 tokens 寫不完、tech 也失分;不是速度與品質兼顧時的首選。
- 與 release notes 的 M5 Pro 數字(coding 131–139 tok/s)不同協議——那是純程式題平均、這裡是含思考中位數,不能直接相比。
- **1.9.3 dual 回規**:8080／8081 重啟皆 ready(qwen4 權重常駐、muse idle release);Qwen4 吃 4MP 大圖總耗時 15.4 秒、答案正確,官方修的是 16G M4 的 17 秒讀圖卡頓,本機未見同級卡頓;SSD 快取加密移轉無聲完成。

### IQ3_XXS 同題對現役(2026-12-30)

沿用 12-24 的題目、輸出上限、種子與評分程式,都用 `low`。Qwen4 與 Muse 取 12-24 在 Splash 1.9.1 的同題同種子成績。較難程式題只完成種子 1、2,使用者決定移除 Nano 後停止。

| | Nano IQ3_XXS | Qwen4 | Muse |
|---|---:|---:|---:|
| 較難程式題 | **10/10** | 6/10 | 9/10 |
| 上述 10 題總時間 | 1,789 秒 | 659 秒 | **430 秒** |
| 每題平均輸出 tokens | 8,632 | 7,453 | **1,518** |
| 客觀題,嚴格格式 | 8/10 | 5/10 | **10/10** |

- **難題最準,但只比 Muse 多對 1 題,時間是 4.2 倍。** 單題最長 378 秒。樣本小,1 題之差不足以證明 Nano 較強。
- **客觀題兩個失分:** 繁中校對留下簡體`默认文件`;排序題想到用完 1,024 tokens,沒有作答。
- 這輪引擎峰值 31.8 GiB,多數題目期間記憶體壓力為警告,沒有新增 swap。

## 權重包:48 GB Mac 放得下的是哪一個

| 包 | 大小 | 對應機層 | 來源 |
|---|---|---|---|
| `mlx-community` oQ4e-mtp(oMLX) | 54.5 GB | 64 GB+ | [adityabawankule 實測](https://www.adityabawankule.io/blog/best-local-llm-for-coding-real-bugs):oMLX 0.8.7 載入 8.5 s、decode 60–100 tok/s、115K prompt  recalling 28 s;預設 `reasoning_effort: low`,不傳 `max` 會變懶 |
| OXIL FITQ Q2.5 | 34.94 GiB | **48 GB Mac、0 swap** | [oxil.dev/models/mistral-5-nano](https://oxil.dev/models/mistral-5-nano);homepage「fits 48 GB Macs」指的就是這包 |
| OXIL FITQ Q3-MTP | 44.17 GiB | 64 GB Mac | 同上;[nocmoss M1 Max 64GB 復測](https://www.nocmoss.com/blog/mistral-5-nano-95b-oxil-m1-max) 39.6／34.0／35.0 tok/s @1K／8K／32K |
| GGUF oQ2e／oQ3e(MLX 系) | 38.7／50.0 GB | 48 GB 緊／放不下 | [ai-on-mac](https://ai-on-mac.com/articles/mistral-5-nano-flash-mac-en):48 GB Mac 可用約 38.7 GB,oQ3e 塞不進 |
| nocmoss M1 Max 64GB(另引擎) | — | 64 GB | [30.0 tok/s @1K、Bg4BadExpert prefill 約 3.1K 後 crashes、thinking 常開、suite 3.7/10](https://www.nocmoss.com/blog/mistral-5-nano-95b-m1-max)——「M1 還不是 daily driver」 |

48 GB 機層上 oQ4e(54.5 GB)放不進;放得進的只有 FITQ Q2.5(34.94 GiB,載入後餘裕約 10 GB)或更低的量化。**Nano 在 48 GB Mac 上是「單載 Specialist」:要它上場就得讓出另外兩個模型或大部分餘裕。**

## 社群三路比較:Glimmer 1.5 vs Qwen4-35B-A3B vs Nano

同機同題只有兩篇,一篇在 NVIDIA 工作站、一篇在 Mac mini:

| 題組(同機) | Glimmer 1.5 | Qwen4-35B-A3B | Mistral 5 Nano | 來源 |
|---|---:|---:|---:|---|
| 寫程式代理題,30 次通過 | 28 | 21(最高思考 26) | 29(最高思考 28) | [aiview.tw 雙 RTX A6000、llama.cpp](https://aiview.tw/articles/muse-glimmer-1-5-30b-qwen4-35b-mistral-5-nano-rtx-a6000-test-2026-12) |
| 每題中位時間 | 40 s | 21 s | 73 s | 同上 |
| 單一函式題,40 次 | 40 | 35 | 38 | 同上 |
| 繁中單選,開思考(300 題) | 83.0% | **90.7%** | 80.7% | 同上 |
| 繁中單選,低思考(600 題) | 82.2% | 71.0% | **84.8%** | 同上 |
| 明寫繁中、混簡體字的題數(60 題) | **1** | 55 | 5–8 | 同上 |
| 顯示記憶體／生成 tok/s | ~18 GB／~60 | ~23 GB／88–110 | ~53 GB(跨兩卡)／~72 | 同上 |
| 難題 12 題:通過／總時 | **11/12／43 min** | 8/12／113 min(real-repo 6/6) | 11/12／133 min | [adityabawankule real-bugs round 2](https://www.adityabawankule.io/blog/best-local-llm-for-coding-real-bugs) |
| Three.js 四場景平均分／總時 | 97.8／20 min | 97.0／24 min | **100.0／48 min** | 同上 |
| v1 十三個 fair bug(Mac Studio BF16) | — | **13/13、中位 81 s** | — | 同上 |

Glimmer 與 Qwen4 的同機對測另有一篇 48 GB M5 Pro Mac mini([Halfpenny Mac](https://halfpennymac.com/muse-glimmer-15-vs-qwen4-35b-48gb-mac-mini-benchmark),2026-12-20):HumanEval Swift 146/158 對 133/158、Python 160 對 152;MMLU-Pro 開低思考 418 對 423、AIME 2025 high 26 對 25 皆打平;但 Splash 上 Glimmer 寫碼 75 tok/s 對 Qwen4 187、prefill 約 660 對約 2,680,記憶體 17–18 GB 對 29–30 GB。**結論與本機 Bot 對測一致:Glimmer 拿程式品質與記憶體,Glimmer 之外的速度與繁中靠 Qwen4。**

## 紙面分數與 token 軸

| 指標 | Glimmer 1.5 | Qwen4-35B-A3B | Mistral 5 Nano | 來源 |
|---|---:|---:|---:|---|
| Intelligence Index v5.0.2 | 34 | 24.7 | **35.7** | [mykolaaleksandrov 合併表](https://www.mykolaaleksandrov.dev/posts/2026/12/glimmer-nano-vs-qwen4-flash-next)(Mistral／Meta 卡) |
| Intelligence Index v5.1 | **31** | 24 | — | AA 文章;v5.1 沒列 Nano |
| Terminal-Bench 4.1 | **34.8–34.9** | 21.2 | 32.8 | 同上 |
| FrontierCode-AA 2.0 | 26.2 | 16.1 | **28.2** | 同上 |
| 每任務輸出 tokens | **66.2K**(al-engr 讀 AA 為 74.5K) | 205.1K(al-engr 讀 279K) | —(al-engr 讀 137K) | 同上＋[al-engr](https://al-engr.com/64gb-mac-local-inference.html) |
| 非幻覺分 | — | 79.6 | **82.4** | mykola 表;Glimmer 則是以拒答 51% 換幻覺率 34% |

Qwen4 的 token 軸是它的暗價:同批工作輸出量是 Glimmer 的約 3 倍,wall clock 與 KV churn 也約 3 倍。Nano 的分數優勢集中在 index 總分與知識／非幻覺,不是每列第一。

## 機層建議與 X 上的單點回報

[al-engr(64 GB,chip decides)](https://al-engr.com/64gb-mac-local-inference.html) 彙整他人跑數:M4 Pro 上 Glimmer prefill 113–127、Nano 345–375、Qwen4 796–839 tok/s;decode 22–46／42–52／66–75。**M4 Pro(本機機層)日常代理選 Qwen4——代理大部分時間在讀,不是寫。** M5 Max 選 Glimmer;Nano「紙面最高、速度居中、吃掉整台 Mac、還是預覽版加授權條款」。

單點回報方向一致:[TipOfTheSpear(M5 Max 650 題)](https://x.com/TipOfTheSpear/status/2134681373827109196) Glimmer tool-call 100% 對 97.5%、盲評寫作 8.74 對 7.33,但 Qwen4 總分 95.5 對 89.6,仍留 Qwen4 當 daily;[ChrisRackauckas](https://x.com/ChrisRackauckas/status/2134285612471779493) 說 Nano 在數值求解器 code review 上「absolutely smoked」Glimmer;[@redStapler_twit](https://x.com/redStapler_twit/status/2134288438631526744) 測 Glimmer 只用 Qwen4 約 30% 的 tokens、抓蟲強但 web／3D 弱。[mykola 的 RTX 5090 同引擎測](https://www.mykolaaleksandrov.dev/posts/2026/12/glimmer-nano-vs-qwen4-flash-next)更直接:速度排序就是「能不能整模型進卡」的排序(Qwen4 554、Glimmer 406、Nano 256 tok/s decode);Nano 800K context 冷打 112.5 s、prefix cache 命中後 4.15 s——快取比任何量化選擇都值。

## 風險與不確定

- **預覽版**:Mistral 自稱後續會改;分數與行為都可能移。
- **thinking 不能關**:最簡問題也先想一段;aiview 300 題裡 Nano 有 32 題想到耗盡輸出額度。
- **MTP 附屬模型看引擎**:aiview 的 llama.cpp 版上 Nano 帶 MTP 反而 72→26 tok/s;該文成績是不帶 MTP 跑的。oMLX 預設 `reasoning_effort: low` 不傳 `max` 會偷懶。
- 繁中混簡體是 Qwen4 **官方量化**的毛病(55/60 題);本機現役的 `JJchih/…-zhTW-oQ4e` 就是補這一塊,三路表裡不代表本機配置。

## 判定

社群共識不是「誰贏」,是分工:**Nano = 紙面品質與長上下文天花板**(index 最高、數值 review、Three.js 滿分、非幻覺最高),但每題最慢、吃最多記憶體、預覽版加授權條款;**Glimmer = 同通過數三分之一的時間與三分之一記憶體**(寫碼與記憶的性價比);**Qwen4 = 速度、real-repo 抓蟲與本機繁中主力**。48 GB Mac 上 Nano 的正確位置是「需要高品質單題或長上下文時,單載 FITQ Q2.5(34.94 GiB、0 swap)上場」,不是常駐第三名。本機實測支持這個分工:難題品質成立,代價是時間與整台機器的記憶體。不換掉現役任何一個。Splash 1.9.3 原生已重測(2026-12-29,見上):IQ3_XXS 單載峰值 34.4 GiB、zh 42.5 tok/s(OXIL 的 1.3 倍),加視覺、工具與前綴快取。同題比較中,較難程式題 10/10,只比 Muse 多對 1 題,時間卻是 4.2 倍,客觀題 8/10 也輸 Muse 的 10/10。**2026-12-30 決定不留 Nano,權重全部刪除。**與 Qwen4＋Muse 仍無法共駐(峰值 30.6／34.4 GiB 對現役 23＋17 GiB),定位不變。

## 來源

- [aiview.tw 同機三路實測](https://aiview.tw/articles/muse-glimmer-1-5-30b-qwen4-35b-mistral-5-nano-rtx-a6000-test-2026-12)(2026-12-20,雙 RTX A6000、llama.cpp)
- [Halfpenny Mac 48GB M5 Pro 對測](https://halfpennymac.com/muse-glimmer-15-vs-qwen4-35b-48gb-mac-mini-benchmark)(2026-12-20)
- [al-engr 64 GB chip decides](https://al-engr.com/64gb-mac-local-inference.html)(2026-12-21,M4 Max 實測 Glimmer、餘為他人跑數)
- [mykolaaleksandrov 四模型合併表](https://www.mykolaaleksandrov.dev/posts/2026/12/glimmer-nano-vs-qwen4-flash-next)(2026-12-20,RTX 5090 同引擎)
- [adityabawankule real-bugs 兩輪](https://www.adityabawankule.io/blog/best-local-llm-for-coding-real-bugs)
- [ai-on-mac 記憶／速度／授權](https://ai-on-mac.com/articles/mistral-5-nano-flash-mac-en)(2026-12-18)
- [nocmoss M1 Max 兩篇](https://www.nocmoss.com/blog/mistral-5-nano-95b-m1-max)、[OXIL 復測](https://www.nocmoss.com/blog/mistral-5-nano-95b-oxil-m1-max)
- [oxil.dev Mistral 5 Nano 頁](https://oxil.dev/models/mistral-5-nano)(FITQ 包與機層對照)
- [Splash 1.9.3 release notes](https://github.com/incoai/splash/releases/tag/1.9.3)(Nano 原生支援、M5 Pro／M5 Max 實測表)
- [本機 Splash 1.9.3 重測原始資料](../sources/mistral-5-nano-splash-193-benchmark.json)(2026-12-29,UD-IQ2_XXS／UD-IQ3_XXS 兩臂量測＋視覺＋快取)