"""
檢查 data/catalog.json 和網站檔案。用法（在專案根目錄）：py tools/check.py
有問題時最後會列出「❌」並以錯誤碼結束。
"""
import json, sys, pathlib

sys.stdout.reconfigure(encoding="utf-8")  # Windows 終端機預設編碼印不出「瀞」等字
ROOT = pathlib.Path(__file__).resolve().parent.parent
WARN_MB, LIMIT_MB = 50, 100
problems, warnings = [], []


def mb(n):
    return n / 1024 / 1024


try:
    cat = json.loads((ROOT / "data/catalog.json").read_text(encoding="utf-8"))
except Exception as e:
    print(f"❌ data/catalog.json 讀不到或格式錯誤：{e}")
    sys.exit(1)
print("✓ JSON 格式正確")

base = ROOT / cat["exhibition"].get("mediaBase", "./")
album_ids = [a["id"] for a in cat["albums"]]
if len(album_ids) != len(set(album_ids)):
    problems.append(f"歌單 id 重複：{album_ids}")


def need(rel, where):
    p = base / rel
    if not p.is_file():
        problems.append(f"{where}：找不到 {rel}")
        return 0
    return p.stat().st_size


print(f"\n{'歌單':<5}{'歌':<5}{'長度':>6}{'音檔MB':>8}{'封面KB':>8}  標題／作者")
total_sec = 0
for a in cat["albums"]:
    need(a["cover"], f"{a['id']} 歌單封面")
    ids = [t["id"] for t in a["tracks"]]
    if len(ids) != len(set(ids)):
        problems.append(f"{a['id']} 裡的歌 id 重複：{ids}")
    for t in a["tracks"]:
        where = f"{a['id']}/{t['id']}"
        asz = need(t["audio"], where)
        csz = need(t["cover"], where)
        d = t.get("duration") or 0
        if not isinstance(d, int) or d <= 0:
            problems.append(f"{where}：duration 不是正整數（{d}）")
        for k in ("title", "artist"):
            if not t.get(k):
                problems.append(f"{where}：沒有 {k}")
        if csz > 200 * 1024:
            warnings.append(f"{where}：封面 {csz // 1024} KB，超過 200 KB")
        total_sec += d
        print(f"{a['id']:<6}{t['id']:<6}{d // 60:>3}:{d % 60:02d}{mb(asz):>8.1f}{csz / 1024:>8.0f}  {t['title']}／{t['artist']}")

# 整站大小（不含 .git、_work、private 等不上傳的資料夾）
skip = {".git", "_work", "private", "__pycache__"}
files = [p for p in ROOT.rglob("*") if p.is_file() and not (set(p.relative_to(ROOT).parts) & skip)]
total = sum(p.stat().st_size for p in files)
for p in files:
    s = mb(p.stat().st_size)
    if s >= LIMIT_MB:
        problems.append(f"{p.relative_to(ROOT)} 有 {s:.1f} MB，超過 GitHub 單檔上限 100 MB")
    elif s >= WARN_MB:
        warnings.append(f"{p.relative_to(ROOT)} 有 {s:.1f} MB，GitHub 會警告（50 MB 以上）")

n = sum(len(a["tracks"]) for a in cat["albums"])
print(f"\n共 {len(cat['albums'])} 個歌單、{n} 首，總長 {total_sec // 60} 分 {total_sec % 60} 秒")
print(f"要上傳的檔案：{len(files)} 個，共 {mb(total):.1f} MB（GitHub Pages 建議上限 1 GB）")
for w in warnings:
    print(f"⚠ {w}")
for p in problems:
    print(f"❌ {p}")
if problems:
    sys.exit(1)
print("✓ 全部檢查通過")
