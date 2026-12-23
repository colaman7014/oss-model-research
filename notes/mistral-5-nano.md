---
title: "Mistral 5 Nano 95B:社群三路比較與 48 GB Mac 的定位"
date: 2026-12-23
type: evergreen-note
status: active
tags: [mistral, nemochonk, moe, apple-silicon, comparison]
related: [muse-glimmer-1.5.md, swift-qwen4-35b-a3b.md]
---

# Mistral 5 Nano 95B(NemoChonk-Nano-95B-A7B-Preview):社群三路比較與 48 GB Mac 的定位

Mistral 與 NVIDIA  jointly pretrain,2026-12-17 發布預覽版:95.2B 總參數、每 token 約 6.7B 啟用的 MoE,1M context,輸入文字＋圖片(模型卡無影片),reasoning 只有 low／high／max、預設 high、**不能關**。授權是 Mistral 5 Ecosystem Open-Weight(MIT 衍生):模型代管或年營收超過 10 億美元要另簽協議——是 Glimmer 1.5 與 Qwen4-35B-A3B(皆 Apache-2.0)之外唯一有附加條款的。以下全部是社群與原厂數據,**不是本機(M4 Pro 48 GiB)實測**;本機現役組合見 [Muse Glimmer 1.5](muse-glimmer-1.5.md) 與 [Swift-Qwen4](swift-qwen4-35b-a3b.md)。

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

## 纸面分數與 token 軸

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

[al-engr(64 GB,chip decides)](https://al-engr.com/64gb-mac-local-inference.html) 彙整他人跑數:M4 Pro 上 Glimmer prefill 113–127、Nano 345–375、Qwen4 796–839 tok/s;decode 22–46／42–52／66–75。**M4 Pro(本機機層)日常代理選 Qwen4——代理大部分時間在讀,不是寫。** M5 Max 選 Glimmer;Nano「纸面最高、速度居中、吃掉整台 Mac、還是預覽版加授權條款」。

單點回報方向一致:[TipOfTheSpear(M5 Max 650 題)](https://x.com/TipOfTheSpear/status/2134681373827109196) Glimmer tool-call 100% 對 97.5%、盲評寫作 8.74 對 7.33,但 Qwen4 總分 95.5 對 89.6,仍留 Qwen4 当 daily;[ChrisRackauckas](https://x.com/ChrisRackauckas/status/2134285612471779493) 說 Nano 在數值求解器 code review 上「absolutely smoked」Glimmer;[@redStapler_twit](https://x.com/redStapler_twit/status/2134288438631526744) 測 Glimmer 只用 Qwen4 約 30% 的 tokens、抓蟲強但 web／3D 弱。[mykola 的 RTX 5090 同引擎測](https://www.mykolaaleksandrov.dev/posts/2026/12/glimmer-nano-vs-qwen4-flash-next)更直接:速度排序就是「能不能整模型進卡」的排序(Qwen4 554、Glimmer 406、Nano 256 tok/s decode);Nano 800K context 冷打 112.5 s、prefix cache 命中後 4.15 s——快取比任何量化選擇都值。

## 風險與不確定

- **預覽版**:Mistral 自稱後續會改;分数與行為都可能移。
- **thinking 不能關**:最簡問題也先想一段;aiview 300 題裡 Nano 有 32 題想到耗盡輸出額度。
- **MTP 附屬模型看引擎**:aiview 的 llama.cpp 版上 Nano 帶 MTP 反而 72→26 tok/s;該文成績是不帶 MTP 跑的。oMLX 預設 `reasoning_effort: low` 不傳 `max` 會偷懶。
- **本機沒有 Nano 實測錨點**:社群最近的 M4 Pro／M1 Max 數據是 30–40 tok/s(M1 Max 64GB)與 M5 Pro 64GB Q3 59 tps(OXIL 貼文);對照 OXIL 在 M4 Pro 48GB 的 Qwen4 144 tps,本機 Nano 大致落在两者之間偏低、明確慢於現役 Qwen4。
- 繁中混簡體是 Qwen4 **官方量化**的毛病(55/60 題);本機現役的 `JJchih/…-zhTW-oQ4e` 就是補這一塊,三路表裡不代表本機配置。

## 判定

社群共識不是「誰贏」,是分工:**Nano = 纸面品質與長上下文天花板**(index 最高、數值 review、Three.js 滿分、非幻覺最高),但每題最慢、吃最多記憶體、預覽版加授權條款;**Glimmer = 同通過數三分之一的時間與三分之一記憶體**(写碼與記憶的性價比);**Qwen4 = 速度、real-repo 抓蟲與本機繁中主力**。48 GB Mac 上 Nano 的正確位置是「需要高品質單題或長上下文時,單載 FITQ Q2.5(34.94 GiB、0 swap)上場」,不是常駐第三名。想試從 OXIL FITQ Q2.5 或 64 GB 機層的 oQ4e 開始;不換掉現役任何一個。

## 來源

- [aiview.tw 同機三路實測](https://aiview.tw/articles/muse-glimmer-1-5-30b-qwen4-35b-mistral-5-nano-rtx-a6000-test-2026-12)(2026-12-20,雙 RTX A6000、llama.cpp)
- [Halfpenny Mac 48GB M5 Pro 對測](https://halfpennymac.com/muse-glimmer-15-vs-qwen4-35b-48gb-mac-mini-benchmark)(2026-12-20)
- [al-engr 64 GB chip decides](https://al-engr.com/64gb-mac-local-inference.html)(2026-12-21,M4 Max 實測 Glimmer、餘為他人跑數)
- [mykolaaleksandrov 四模型合併表](https://www.mykolaaleksandrov.dev/posts/2026/12/glimmer-nano-vs-qwen4-flash-next)(2026-12-20,RTX 5090 同引擎)
- [adityabawankule real-bugs 兩輪](https://www.adityabawankule.io/blog/best-local-llm-for-coding-real-bugs)
- [ai-on-mac 記憶／速度／授權](https://ai-on-mac.com/articles/mistral-5-nano-flash-mac-en)(2026-12-18)
- [nocmoss M1 Max 兩篇](https://www.nocmoss.com/blog/mistral-5-nano-95b-m1-max)、[OXIL 復測](https://www.nocmoss.com/blog/mistral-5-nano-95b-oxil-m1-max)
- [oxil.dev Mistral 5 Nano 頁](https://oxil.dev/models/mistral-5-nano)(FITQ 包與機層對照)