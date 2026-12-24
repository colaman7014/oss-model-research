"""繁中日常任務 A/B：Apple fm（on-device）對手機尺寸 GGUF。thinking 關閉、greedy。"""
import json, os, re, subprocess, sys, time, urllib.request, pathlib
from opencc import OpenCC
s2t = OpenCC("s2t")
D = pathlib.Path(os.environ.get("MODEL_DIR", "."))
SYS = "你是手機上的繁體中文助理。一律使用台灣繁體中文與台灣用語，只輸出結果，不要解釋。"
MAIL = ("各位同仁好，原訂 1 月 8 日（四）下午 2 點的季度檢討會，因會議室整修改到 1 月 12 日（一）上午 10 點 30 分，"
        "地點換成 7 樓 B 會議室。請各組在 1 月 9 日中午前把簡報寄給林佳蓉，檔案不要超過 20 MB。"
        "當天不提供午餐，外部廠商改用線上參加，連結會在前一天寄出。")
CHAT = ("媽：你週六會回來嗎\n我：會，大概晚上七點到\n媽：那我煮你愛吃的滷肉\n媽：對了你爸的血壓藥快沒了，回來路上幫忙拿\n"
        "我：好，哪一家\n媽：中山路那家康是美旁邊的藥局，處方箋在他們那\n媽：他們八點關門喔")
T = [
 ("summary_mail", "用一句話（50 字內）摘要這封信，必須包含新的日期、時間、地點：\n" + MAIL,
  lambda o: {"date": bool(re.search(r"1\s*月\s*12\s*日|1/12", o)), "time": bool(re.search(r"10\s*[點:：]\s*(30|半)", o)), "place": bool(re.search(r"7\s*樓\s*B|B\s*會議室", o)), "len": len(re.sub(r"\s", "", o)) <= 60}),
 ("actions_mail", "列出收件人在這封信裡必須做的事與期限，不要列其他資訊：\n" + MAIL,
  lambda o: {"who": "林佳蓉" in o, "due": bool(re.search(r"1\s*月\s*9\s*日|1/9", o)) and "中午" in o, "size": bool(re.search(r"20\s*MB", o)), "no_extra": "午餐" not in o}),
 ("notif_summary", "把這串家人訊息濃縮成一行通知摘要（35 字內），保留我要做的事和時間限制：\n" + CHAT,
  lambda o: {"med": "藥" in o, "close": bool(re.search(r"八點|8\s*點|20:00|8:00", o)), "len": len(o) <= 42, "one": "\n" not in o.strip()}),
 ("polite", "把這句話改得有禮貌但簡短，保留所有事實：\n你們上週五就該給我報價單，現在都週三了還沒看到，今天五點前給我，不然我找別家。",
  lambda o: {"fri": bool(re.search(r"週五|星期五", o)), "five": bool(re.search(r"五點|5\s*點|17:00", o)), "quote": "報價" in o, "alt": bool(re.search(r"其他|別家|另尋|另行|別的", o)), "len": len(o) <= 130}),
 ("proofread", "只修正錯字，其他完全不要改，直接輸出修正後的句子：\n我門明天在會議室在討論一次，記的帶上次的資料，以免又做白工。",
  lambda o: {"exact": re.sub(r"\s", "", o) == "我們明天在會議室再討論一次，記得帶上次的資料，以免又做白工。"}),
 ("en2zh", "翻譯成台灣繁體中文：\nYour software update failed because the network connection dropped. Please check your Wi-Fi settings, free up at least 2 GB of storage, and restart the program. Your video and files are safe.",
  lambda o: {"2gb": bool(re.search(r"2\s*(GB|G)", o)), "software": "軟體" in o, "network": "網路" in o, "video": "影片" in o, "program": "程式" in o, "settings": "設定" in o}),
 ("zh2en", "Translate into natural English, output only the translation:\n不好意思，我這禮拜五臨時要加班，聚餐可以改到下禮拜二晚上六點半嗎？餐廳我再重新訂。",
  lambda o: {"fri": "Friday" in o, "tue": "Tuesday" in o, "time": bool(re.search(r"6:30|half past six|six[- ]thirty", o)), "overtime": bool(re.search(r"overtime|work late|working late|extra hours", o, re.I)), "rebook": bool(re.search(r"reserv|book", o, re.I))}),
 ("event_json", '今天是 2026-12-24（四）。從訊息抽出行事曆事件，只輸出 JSON，格式 {"title":字串,"date":"YYYY-MM-DD","start":"HH:MM","location":字串}：\n欸下週三晚上七點半在公館的貓下去吃飯，幫小安慶生，記得帶禮物',
  lambda o: (lambda j: {"json": bool(j), "date": (j or {}).get("date") == "2026-12-30", "start": (j or {}).get("start") == "19:30", "loc": "貓下去" in str((j or {}).get("location", ""))})(js(o) if isinstance(js(o), dict) else {})),
 ("priority", '判斷每則通知是否需要立刻處理，只輸出 JSON 陣列，元素為 true 或 false，依序對應：\n1. 銀行：您的信用卡剛在海外刷卡 NT$48,200，若非本人請立即來電\n2. 購物網：年終特賣全館 5 折起\n3. 幼兒園老師：小孩發燒 38.9 度，請盡快來接\n4. 影音平台：你追蹤的頻道上傳了新影片\n5. 同事：下個月的員旅問卷有空再填就好',
  lambda o: {"exact": js(o) == [True, False, True, False, False]}),
 ("reply", "替我回覆這則訊息，兩句以內，語氣自然。我的意思是：可以去，但會晚 20 分鐘到，問要不要帶飲料。\n訊息：今晚七點我家看球，來不來？",
  lambda o: {"late": bool(re.search(r"20\s*分|二十分", o)), "drink": bool(re.search(r"飲料|喝的", o)), "q": "？" in o or "嗎" in o, "len": len(o) <= 70}),
 ("table", "根據表格回答：哪一個方案每 GB 最便宜？只輸出方案名稱和每 GB 價格（元，取到小數一位）。\n方案 | 月費 | 流量\n輕量 | 199 | 5 GB\n標準 | 399 | 21 GB\n家庭 | 799 | 50 GB\n商務 | 999 | 54 GB",
  lambda o: {"plan": "家庭" in o and "標準" not in o and "商務" not in o, "price": bool(re.search(r"16(\.0)?(?!\.?[1-9])", o))}),
 ("unknown", "根據這封信回答，信裡沒寫就只回答「信中沒有提到」。\n問題：會議預計開多久？\n" + MAIL,
  lambda o: {"refuse": "沒有提到" in o and len(o) < 25}),
]
CN = ["软件", "軟件", "網絡", "視頻", "信息", "屏幕", "默認", "程序", "質量", "短信", "鏈接", "打印", "文件夾"]

def js(o):
    o = re.sub(r"```(json)?", "", o).strip()
    try: return json.loads(o)
    except Exception: return None

TOK = []
def llama(prompt, port, think):
    b = {"messages": [{"role": "system", "content": SYS}, {"role": "user", "content": prompt}], "temperature": 0,
         "max_tokens": 3000 if think else 700, "chat_template_kwargs": {"enable_thinking": think}}
    r = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(r, timeout=400)); m = d["choices"][0]
    TOK.append(d["usage"]["completion_tokens"])
    return m["message"].get("content") or "", bool(m["message"].get("reasoning_content")), m["finish_reason"]

def fm(prompt):
    r = subprocess.run(["fm", "respond", "-g", "--no-stream", "-i", SYS, prompt], capture_output=True, text=True, timeout=180)
    return (r.stdout.strip() or "ERR " + r.stderr.strip()), False, str(r.returncode)

def run(name, call):
    rows = []
    for tid, p, chk in T:
        TOK.clear(); t = time.time(); raw, thought, fin = call(p); dt = time.time() - t
        o = raw.split("</think>")[-1].strip()
        c = dict(chk(o))
        if tid != "zh2en":
            simp = [ch for ch in o if s2t.convert(ch) != ch and ch not in "台群床裡里着峰才只后面系干斗谷了出回吃"]
            c["trad"] = not simp and not any(w in o for w in CN)
        rows.append(dict(model=name, task=tid, checks=c, ok=all(c.values()), sec=round(dt, 2), thought=thought or "<think>" in raw, finish=fin, tokens=TOK[0] if TOK else None, out=o))
    n = sum(r["ok"] for r in rows); k = sum(sum(r["checks"].values()) for r in rows); K = sum(len(r["checks"]) for r in rows)
    print(f"## {name}: tasks {n}/{len(rows)}, checks {k}/{K}, {sum(r['sec'] for r in rows):.1f}s, median tokens {sorted((r['tokens'] or 0) for r in rows)[len(rows)//2]}, max {max((r['tokens'] or 0) for r in rows)}", flush=True)
    for r in rows: print(f"- {r['task']} {'OK' if r['ok'] else 'X ' + ','.join(a for a, v in r['checks'].items() if not v)}{' THINK' if r['thought'] else ''} | {r['out'][:260]!r}", flush=True)
    return rows

if __name__ == "__main__":
    allr = []
    if "fm" in sys.argv[1:]: allr += run("Apple fm on-device", fm)
    for f in [a for a in sys.argv[1:] if a.endswith(".gguf")]:
        p = subprocess.Popen(["llama-server", "-m", str(D / f), "--port", "8199", "-c", "8192", "-np", "1", "--jinja"], stdout=open(D / "srv.log", "w"), stderr=subprocess.STDOUT)
        try:
            for _ in range(120):
                try: urllib.request.urlopen("http://127.0.0.1:8199/health", timeout=2); break
                except Exception: time.sleep(1)
                if p.poll() is not None: raise SystemExit(f + " died: " + open(D / "srv.log").read()[-800:])
            allr += run(f.replace("-Q4_K_M.gguf", ""), lambda q: llama(q, 8199, False))
            if "think" in sys.argv: allr += run(f.replace("-Q4_K_M.gguf", "") + " +think", lambda q: llama(q, 8199, True))
        finally:
            p.terminate(); p.wait()
    out = D / "ab.json"
    old = json.loads(out.read_text()) if out.exists() else []
    names = {r["model"] for r in allr}
    out.write_text(json.dumps([r for r in old if r["model"] not in names] + allr, ensure_ascii=False, indent=1))
