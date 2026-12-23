# 新北景點短片：X 案例與 Colab 製作方案

## X 案例（可見瀏覽數快照，非全站排名；工時、額度按作者自述）

| 案例 | 瀏覽 | 製作方法 | 可借用的做法 |
|---|---:|---|---|
| [京都夜景／@29meat_ai，11/24](https://x.com/29meat_ai/status/2125064361886777797) | 35.96 萬 | PLATEAU＋Blender → Google Flow → Colab 超解析與補幀至 4K60。原帖未列具體後製模型與 CU。 | 用地理資料控制鏡頭；AI 夜景只是示意。 |
| [高千穗峽／@niramayo2096，11/26](https://x.com/niramayo2096/status/2125783771043787127) | 9.41 萬 | Omni Flash 1.2 生成 4 段 720p → Python／FFmpeg 剪接 → L4 放大和補幀。文中列 Real-ESRGAN `realesr-general-x4v3`、Practical-RIFE 等方案。 | 短鏡頭先剪成片，再決定是否租 GPU。這是生成的航拍視角，不是實拍。 |
| [香港維港／@leaf_sanren，11/28](https://x.com/leaf_sanren/status/2126607485142499401) | 2.86 萬 | [完整教學](https://x.com/leaf_sanren/status/2126661354790785099) 記錄城市資料 → Blender 在 T4／L4 渲染 → Gemini Omni 影片轉影片重繪。約 2.7 CU 是四鏡頭渲染，不含另外計費的生成。 | 地標近景不靠模型猜；有地形資料也不表示重繪能保留幾何。 |

搜尋使用公開網頁索引定位 X 貼文，再讀原帖。Grok CLI 的原生 `x_search` 在無互動模式需要批准，沒有執行。未啟動 Colab 或消耗影片生成額度。

## 試播：《新北瑞芳｜從九份山城到水湳洞》

30 秒直式社群短片，1080×1920、30fps、H.264/AAC MP4；旅遊事實以[新北市觀光旅遊網推薦路線](https://newtaipei.travel/zh-tw/tour/1070)、[陰陽海](https://newtaipei.travel/zh-tw/attractions/detail/109992)與[景點官方來源筆記](new-taipei-tourism-sources.md)為準。不要把影片順序當步行導航。景點主畫面用自拍或取得授權的素材，查明能否剪輯、發布，若要上傳 Flow 也要確認可作生成式編修。政府網站照片不因公開可瀏覽而當然可用。缺少實拍動態畫面，用授權照片做簡單推拉；不要補一段假的地標當實拍。

| 時間 | 畫面 | 旁白 |
|---|---|---|
| 00–03 秒 | 陰陽海實拍開場，字幕「新北・瑞芳」 | 「從山城走到海邊，新北瑞芳這樣玩。」 |
| 03–10 秒 | 九份豎崎路：石階、紅燈籠 | 「第一站九份，沿著豎崎路的石階，看山坡上的老街和紅燈籠。」 |
| 10–18 秒 | 金瓜石：黃金博物館園區、可辨識的展件或建築 | 「再到金瓜石的黃金博物館，看看礦業留下的故事。」 |
| 18–26 秒 | 水湳洞：從合法、可公開到達的位置拍雙色海面 | 「最後到水湳洞，遠望青藍與黃褐交會的陰陽海。」 |
| 26–30 秒 | 三站地名卡，或有來源的地形示意圖 | 「把這三站收進你的瑞芳清單。」 |

## 實作順序

1. 收集可公開的素材，逐鏡記錄來源、攝影者、授權範圍和景點名。地形視覺可選[內政部地政司 20 公尺 DTM](https://data.gov.tw/dataset/178729)裁切瑞芳後匯入 Blender：先核對下載檔是 DTM（詮釋頁的資源標題寫 DSM），依政府開放授權標示來源。20 公尺 DTM 是地表高程資料，不提供石階、屋簷、建築模型；出不了可靠定位就做地名卡。日本 [PLATEAU](https://www.mlit.go.jp/plateau/) 不能提供新北模型。

   不做 3D 時可用[國土測繪中心地圖](https://maps.nlsc.gov.tw/)做定位卡，按[服務條款](https://maps.nlsc.gov.tw/pro/use_clause.jsp)保留原有署名與版權註記。新北旅遊網的[開放宣告](https://newtaipei.travel/zh-tw/siteinformation/gwoia)明列照片、影音和引用文章不適用網站一般開放授權。
2. Google Flow 是可選的氣氛轉場，不是主景點來源。[官方模型表](https://support.google.com/flow/answer/16352836?hl=en)列 **Omni Flash 1.2** 可使用參考畫面和影片轉影片，以及 **Veo 3.1 Lite** 可作基本 720p、但不支援 V2V。已持有可編修參考圖時，先手動在 Flow 網頁試一個 3–4 秒 9:16 短鏡頭，生成前看介面當下額度；使用時加上「AI 情境示意」。
3. 讓 Antigravity 使用本機 FFmpeg 剪接，音樂和人聲另外混音，字幕疊在畫面最後，不用影片模型畫字。實拍與 AI 以分鏡區分，不能把色調不同的兩段混成假連續航拍。
4. 先驗收 1080p/30，再視情況啟用 Colab。[Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) `realesr-general-x4v3` 只處理具改善空間的低解析鏡頭，與普通縮放做 A/B；補幀才用 [Practical-RIFE](https://github.com/hzwer/Practical-RIFE)，30→60 在單鏡頭內補，不跨切點，並維持時長。測水紋、屋簷或燈籠最容易出現的鬼影與閃爍；變差就用原素材。1080p 足夠時不開 GPU。4K 母帶有明確用途才另輸出，字幕在處理後疊加。
5. 需要 Colab 時使用[官方 CLI](https://developers.googleblog.com/introducing-the-google-colab-cli/)或官方網頁。由實際配到的 GPU 起跑，L4 可選但[不保證](https://research.google.com/colaboratory/faq.html#resource-limits)。先測 2 秒，記錄 GPU、耗時和 CU，下載產物及紀錄後結束本案工作階段。Flow 點數、Colab CU、AI Studio API 用量分開記錄。

## 可貼到 Flow：九份氣氛轉場

```text
Use the uploaded rights-cleared Jiufen reference image as the visual anchor.
Vertical 9:16, 4 seconds, single slow push-in. Red lanterns sway slightly
in the evening breeze. Preserve the visible stone stairs, rooflines and
relative building positions; do not invent shops, signs, extra stairways,
landmarks or crowds. Restrained lighting and natural motion. No captions,
logos, dialogue, or added music.
```

不符合原圖就不用；不讓生成鏡頭取代九份介紹的實拍主畫面。

## 可貼到 Antigravity：剪輯與 Colab 驗收

```text
以素材資料夾中的已授權檔案製作《新北瑞芳｜從九份山城到水湳洞》，
目標 30 秒、1080×1920、30fps、H.264/AAC MP4，附繁中 SRT。
順序：3 秒陰陽海鉤子、7 秒九份豎崎路、8 秒金瓜石黃金博物館、
8 秒水湳洞陰陽海、4 秒三站地名卡。先依素材與授權清單製作粗剪，
缺鏡頭請列出，改用已授權的同地點照片，不拿生成畫面冒充實拍。
AI 轉場和 3D 畫面分別標示「AI 情境示意」或「3D 地形示意」。
旁白、字幕和地名皆以已附的官方資料為準，不加未核對班次或開放資訊。

本機先輸出粗剪、逐鏡素材來源表、SRT 與聯絡表預覽圖（contact sheet）。
對低清晰度鏡頭先準備普通縮放和 Real-ESRGAN 兩個版本的測試方案；
僅在我確認後開一個 Colab GPU 工作階段，比較同一段 2 秒素材。
補幀只用在確有需求的單鏡頭，不補場景切點。驗收須人工對照地標、
水紋和燈籠邊緣，另以 ffprobe 檢查尺寸、幀率、時長、音軌。
不得購買額度或更改其他工作階段；取回產物與紀錄後確認本案 GPU 已停止。
```
