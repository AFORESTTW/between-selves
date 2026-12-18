"""
整理腳本：把同學的原始資料整理成網站要用的檔案，並產生 data/catalog.json。

用法（在專案根目錄）：
    py tools/build.py            # 只處理還沒做過的檔案
    py tools/build.py --force    # 全部重新處理

讀取：
    private/tracks.json  歌單、順序、每首歌對應哪個原始檔（不上傳）
    private/sheet.json   試算表內容（不上傳）
    原始音檔與封面：只讀取，絕不修改

產生：
    media/audio/<歌單>/<歌>.mp3   音訊原封不動複製（只清掉隱藏標籤）；標記 normalize 的才重新編碼調響度
    media/covers/<歌單>/album.jpg、<歌>.jpg   800×800 正方形 JPG，盡量 ≤ 200 KB
    data/catalog.json            若內容有變，舊版先備份到 versions/catalog-vN.json
"""
import json, shutil, subprocess, sys, re, pathlib, filecmp

sys.stdout.reconfigure(encoding="utf-8")  # Windows 終端機預設編碼印不出「瀞」等字
ROOT = pathlib.Path(__file__).resolve().parent.parent
FORCE = "--force" in sys.argv
COVER_SIZE = 800
COVER_MAX_BYTES = 200 * 1024


def run(args):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"指令失敗：{' '.join(map(str, args))}\n{r.stderr[-2000:]}")
    return r


def clean(s):
    """最小清理：統一換行、去掉每行尾端空白與頭尾空行。不改內容。"""
    s = (s or "").replace("\r\n", "\n").replace("\r", "\n")
    s = "\n".join(line.rstrip() for line in s.split("\n"))
    return s.strip()


def duration_of(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return round(float(r.stdout.strip()))


def sample_rate_of(path):
    r = run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate", "-of", "csv=p=0", str(path)])
    return r.stdout.strip()


# 清掉 MP3 裡的隱藏標籤（作者帳號、學號、AI 工具註記、內嵌圖片等），網站公開後任何人都看得到
STRIP_TAGS = ["-map_metadata", "-1", "-map_chapters", "-1", "-id3v2_version", "0", "-write_id3v1", "0"]


def make_audio(src, dst, normalize, cfg):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and not FORCE:
        return "已存在"
    if not normalize:
        # 只換掉外包裝、音訊原封不動複製（-c:a copy，不重新編碼、音質不變）
        run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(src), "-map", "0:a:0",
             "-c:a", "copy", *STRIP_TAGS, str(dst)])
        return "複製（已清標籤）"
    I, TP = cfg["target_lufs"], cfg["true_peak"]
    # 第一次：量測
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src),
             "-af", f"loudnorm=I={I}:TP={TP}:LRA=11:print_format=json", "-f", "null", "-"])
    m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr).group(0))
    # 第二次：依量測結果調整，維持原本取樣率，輸出 192 kbps
    af = (f"loudnorm=I={I}:TP={TP}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
          f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(["ffmpeg", "-hide_banner", "-nostats", "-y", "-i", str(src), "-map", "0:a:0", "-af", af,
         "-ar", sample_rate_of(src), "-c:a", "libmp3lame", "-b:a", cfg["bitrate"], *STRIP_TAGS, str(dst)])
    return f"調響度（原本 {float(m['input_i']):.1f} LUFS，已清標籤）"


def make_cover(src, dst, crop=None):
    """crop=None：置中裁成正方形；crop=[x, y, 邊長]：指定區域。"""
    if dst.exists() and not FORCE:
        return "已存在"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if crop:
        x, y, s = crop
        vf = f"crop={s}:{s}:{x}:{y}"
    else:
        vf = "crop='min(iw,ih)':'min(iw,ih)'"
    vf += f",scale={COVER_SIZE}:{COVER_SIZE}:flags=lanczos,format=yuvj420p"
    for q in range(2, 16):  # 數字越大檔案越小、畫質越低
        run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(src), "-vf", vf,
             "-frames:v", "1", "-q:v", str(q), str(dst)])
        if dst.stat().st_size <= COVER_MAX_BYTES:
            break
    return f"{dst.stat().st_size // 1024} KB（q={q}）"


def find_row(rows, key):
    key = key.lower()
    hits = [r for r in rows if key in (r[1] + " " + r[8]).lower()]
    if len(hits) != 1:
        raise RuntimeError(f"試算表裡找到 {len(hits)} 筆符合「{key}」的資料（應該剛好 1 筆）")
    return hits[0]


def main():
    cfg = json.loads((ROOT / "private/tracks.json").read_text(encoding="utf-8"))
    rows = json.loads((ROOT / "private/sheet.json").read_text(encoding="utf-8"))["rows"]
    src = cfg["sources"]
    audio_root, cover_root = pathlib.Path(src["audio_root"]), pathlib.Path(src["cover_root"])
    key_visual = ROOT / src["key_visual"]

    ex = cfg["exhibition"]
    catalog = {"version": 1, "exhibition": {k: ex[k] for k in ("title", "subtitle", "intro", "mediaBase")}, "albums": []}

    for al in cfg["albums"]:
        aid = al["id"]
        album_cover = f"covers/{aid}/album.jpg"
        print(f"\n== {aid} {al['title']} ==")
        print(f"  歌單封面：{make_cover(key_visual, ROOT / 'media' / album_cover, al['cover_crop'])}")
        tracks = []
        for t in al["tracks"]:
            row = find_row(rows, t["key"])
            tid = t["id"]
            audio_rel = f"audio/{aid}/{tid}.mp3"
            a_msg = make_audio(audio_root / t["audio"], ROOT / "media" / audio_rel, t.get("normalize"), cfg["loudness"])
            if t.get("cover"):
                cover_rel = f"covers/{aid}/{tid}.jpg"
                c_msg = make_cover(cover_root / t["cover"], ROOT / "media" / cover_rel)
            else:
                cover_rel, c_msg = album_cover, "用歌單封面"
            title = clean(t.get("title") or row[2])
            tracks.append({
                "id": tid, "title": title, "artist": t["artist"],
                "duration": duration_of(ROOT / "media" / audio_rel),
                "audio": audio_rel, "cover": cover_rel,
                "bio": clean(row[4]), "concept": clean(row[5]), "message": clean(row[6]),
            })
            print(f"  {tid} {title}／{t['artist']}：音檔 {a_msg}；封面 {c_msg}")
        catalog["albums"].append({k: al[k] for k in ("id", "title", "subtitle", "description", "color")}
                                 | {"cover": album_cover, "tracks": tracks})

    out = ROOT / "data/catalog.json"
    text = json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"
    if out.exists() and out.read_text(encoding="utf-8") != text:
        n = 1
        while (ROOT / f"versions/catalog-v{n}.json").exists():
            n += 1
        shutil.copyfile(out, ROOT / f"versions/catalog-v{n}.json")
        print(f"\n舊的 catalog.json 已備份為 versions/catalog-v{n}.json")
    out.write_text(text, encoding="utf-8")
    total = sum(len(a["tracks"]) for a in catalog["albums"])
    print(f"\n已寫入 data/catalog.json：{len(catalog['albums'])} 個歌單、{total} 首")
    if cfg.get("pending"):
        print("\n尚未加入：")
        for p in cfg["pending"]:
            print(f"  {p['album']} {p['artist']}：{p['why']}")


if __name__ == "__main__":
    main()
