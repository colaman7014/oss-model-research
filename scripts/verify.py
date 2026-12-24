#!/usr/bin/env python3
"""CURATE.md 驗證清單：連結解析、frontmatter、索引階層與觸發點。"""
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
moc_links = re.findall(r"\]\(mocs/[^)]+\)", index)
moc_files = list((ROOT / "mocs").glob("*.md"))
if len(moc_links) != len(moc_files):
    fails.append(f"INDEX MOC 連結 {len(moc_links)} != mocs/ 檔案 {len(moc_files)}")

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
print("\n".join(fails) if fails else "PASS: 連結、frontmatter、索引階層、觸發點全部通過")
print(f"檢查 {len(list(ROOT.rglob('*.md')))} 檔；MOC {len(moc_files)} 張；INDEX 內容行 {len(content_lines)}")
sys.exit(1 if fails else 0)