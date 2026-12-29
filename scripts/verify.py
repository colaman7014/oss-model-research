#!/usr/bin/env python3
"""CURATE.md 驗證清單：連結解析、frontmatter、索引階層與觸發點、台灣用語。"""
import re, sys, pathlib
from urllib.parse import unquote

ROOT = pathlib.Path(__file__).resolve().parent.parent
TYPES = {"evergreen-note", "method-note", "reference-data", "moc", "home", "curation"}
STATUSES = {"active", "superseded"}
fails = []
github_main = re.compile(
    r"https://github\.com/colaman7014/(muse-knowledge-base|oss-model-research)"
    r"/(blob|tree)/main/([^?]+)(?:\?.*)?"
)

# 只收幾乎沒有歧義的詞；數據、推理、程序、代碼等要看上下文，不在此列。
WORDING = {
    "信息": "資訊", "默認": "預設", "視頻": "影片", "音頻": "音訊", "屏幕": "螢幕",
    "軟件": "軟體", "硬件": "硬體", "網絡": "網路", "互聯網": "網際網路", "服務器": "伺服器",
    "內存": "記憶體", "緩存": "快取", "顯卡": "顯示卡", "芯片": "晶片", "硬盤": "硬碟",
    "編程": "程式設計", "源代碼": "原始碼", "源碼": "原始碼", "變量": "變數", "數組": "陣列",
    "字符": "字元", "字節": "位元組", "線程": "執行緒", "進程": "行程", "兼容": "相容",
    "(?<![演預計])算法": "演算法", "集群": "群集", "負荷平衡": "負載平衡", "帶寬": "頻寬",
    "搜索": "搜尋", "加載": "載入", "鼠標": "滑鼠", "光標": "游標", "打印": "列印",
    "博客": "部落格", "短信": "簡訊", "賬號": "帳號", "用戶(?!端)": "使用者",
    "質量": "品質", "批準": "批准",
}
wording_re = re.compile("|".join(f"({pattern})" for pattern in WORDING))
suggestions = list(WORDING.values())
CODE_OR_URL = re.compile(r"(`+).+?\1|\]\([^)\s]+\)|https?://[^\s)>]+")
QUOTED = re.compile(r"「[^」]*」|『[^』]*』|〈[^〉]*〉|《[^》]*》")
FENCE = re.compile(r"\s*(`{3,}(?!.*`)|~{3,})")

def is_simplified(char):
    """GB2312 有、Big5 沒有的漢字；「体」兩邊都有，另外列入。"""
    if not "\u4e00" <= char <= "\u9fff":
        return False
    if char == "体":
        return True
    try:
        char.encode("big5")
        return False
    except UnicodeEncodeError:
        pass
    try:
        char.encode("gb2312")
        return True
    except UnicodeEncodeError:
        return False

def wording_issues(text):
    """逐行回報 (行號, 說明)；略過程式碼與網址，引號與書名號內只查簡體字。"""
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        if m := FENCE.match(line):
            mark = m.group(1)
            if fence is None:
                fence = mark
            elif mark.startswith(fence) and not line[m.end():].strip():
                fence = None
            continue
        if fence:
            continue
        line = CODE_OR_URL.sub(" ", line)
        if simplified := "".join(dict.fromkeys(filter(is_simplified, line))):
            yield number, f"簡體字「{simplified}」"
        for m in wording_re.finditer(QUOTED.sub(" ", line)):
            yield number, f"「{m.group()}」→「{suggestions[m.lastindex - 1]}」"

def frontmatter(text):
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    return text[4:end] if end != -1 else None

for md in sorted(ROOT.rglob("*.md")):
    if ".git" in md.parts:
        continue
    text = md.read_text(encoding="utf-8")
    rel = md.relative_to(ROOT)
    fails.extend(f"{rel}:{number}: {issue}" for number, issue in wording_issues(text))
    fm = frontmatter(text)
    if fm:
        for key in ("type", "status"):
            m = re.search(rf"^{key}:\s*(\S+)", fm, re.M)
            val = m.group(1) if m else None
            allowed = TYPES if key == "type" else STATUSES
            if val not in allowed:
                fails.append(f"{rel}: {key}={val!r} 不在 {sorted(allowed)}")
        for m in re.finditer(r"^related:\s*\[(.*?)\]", fm, re.M):
            for item in (s.strip() for s in m.group(1).split(",")):
                if item and not (md.parent / item).exists():
                    fails.append(f"{rel}: related {item} 不存在")
    body = text[text.find("\n---\n", 4) + 5:] if fm else text
    for m in re.finditer(r"\]\(([^)\s]+)\)", body):
        link = m.group(1).split("#")[0]
        if match := github_main.fullmatch(link):
            repo, kind, path = match.groups()
            root = ROOT.parent / repo
            target = (root / unquote(path)).resolve()
            if root.resolve() not in target.parents:
                fails.append(f"{rel}: 連結 {link} 超出 repo 範圍")
            elif not (target.is_file() if kind == "blob" else target.is_dir()):
                fails.append(f"{rel}: 連結 {link} 在本機找不到對應檔案或目錄")
        elif link and not link.startswith(("http://", "https://", "mailto:")):
            if not (md.parent / link).exists():
                fails.append(f"{rel}: 連結 {link} 不存在")

index = (ROOT / "INDEX.md").read_text(encoding="utf-8")
content_lines = [l for l in index.splitlines() if l.strip()]
if len(content_lines) > 10:
    fails.append(f"INDEX.md 內容行 {len(content_lines)} > 10")
moc_files = sorted((ROOT / "mocs").glob("*.md"))
indexed = set(re.findall(r"\]\(mocs/([^)#]+)\)", index))
# sub-MOC 不進 INDEX，但要由 INDEX 收錄的母 MOC 連到。
sub_linked = {
    name
    for moc in moc_files if moc.name in indexed
    for name in re.findall(r"\]\(([^)/#]+\.md)\)", moc.read_text(encoding="utf-8"))
}
for moc in moc_files:
    if moc.name not in indexed | sub_linked:
        fails.append(f"{moc.relative_to(ROOT)}: INDEX 與母 MOC 都沒有連到")

counts = []
for moc in moc_files:
    text = moc.read_text(encoding="utf-8")
    if moc.name == "cases.md":
        rows = [l for l in text.splitlines() if l.startswith("| 20")]
        limit = 100
    elif moc.name == "ops-deliveries.md":
        rows = [l for l in text.splitlines() if l.startswith("| ") and not l.startswith(("| 產物", "|---"))]
        limit = 100
    else:
        rows = [l for l in text.splitlines() if l.startswith("- ")]
        limit = 30
    counts.append(f"{moc.relative_to(ROOT)}: {len(rows)} 條／上限 {limit}")
    if len(rows) > limit:
        fails.append(f"{moc.relative_to(ROOT)}: {len(rows)} 條 > {limit}，該切 sub-MOC")

print("\n".join(counts))
print("\n".join(fails) if fails else "PASS: 連結、frontmatter、索引階層、觸發點、台灣用語全部通過")
print(f"檢查 {len(list(ROOT.rglob('*.md')))} 檔；MOC {len(moc_files)} 張；INDEX 內容行 {len(content_lines)}")
sys.exit(1 if fails else 0)