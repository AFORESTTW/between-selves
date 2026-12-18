# 進度紀錄

> 新對話開始時先讀這份，從「下一步」接著做。
> ⚠ 這份會跟著上傳到公開的 GitHub：**不要寫學號、email 等個資**（那些放 `private/`）。

## 目前位置

第一階段 · 5 部署完成 ✅ → 下一步：落用手機實測、6 QR code

**網址：https://aforesttw.github.io/between-selves/**
repo：https://github.com/AFORESTTW/between-selves（public，`main` 根目錄發布 Pages）

## 已完成

- [x] 4-1 確認環境（2026-12-19）
  - git 2.53.0、gh 2.102.0、ffmpeg / ffprobe 8.1.2、Python 3.14.6
  - ⚠ 這台電腦要用 **`py`** 執行 Python（`python` 是 Microsoft Store 的空殼，會失敗）
- [x] 取得 v3 原型（claude.ai artifact「展覽聆聽頁 v3」）→ `index.html`（原封不動）、`versions/index-v3.html`、`data/catalog.example.json`
- [x] `CLAUDE.md`、資料夾結構、`.gitignore`（排除 `_work/`、`private/`）
- [x] 主視覺存到 `design/key-visual.webp`
- [x] 4-2 找到同學資料並盤點（唯讀，原始檔沒動）
  - 音檔：`G:\我的雲端硬碟\展覽音樂\{喜,怒,哀,樂}\`
  - 文字：Google 試算表「展覽音樂」→ 存成 `private/sheet.json`
  - 封面：`G:\我的雲端硬碟\未命名表單 (File responses)\作品圖片…\`
- [x] 落的決定（2026-12-19）
  - 歌單：a1「在喜之間」、a2「在樂之間」、a3「在哀之間」；怒是空的，不做
  - 順序：喜 → 樂 → 哀；歌單內照表單送出時間
  - 展覽名稱「我之間 Between Selves」，介紹文字用落提供的全文（去掉 hashtag）
  - 對不上的資料先不放；作者欄只放姓名
  - 錯字：Quite → Quiet Afternoon；Every Summertime 去掉角括號
  - 直式封面置中裁切 OK；歌單封面從主視覺裁三塊 OK
  - 響度：只調兩首偏小聲的（a1/t02、a1/t04）到約 −15.5 LUFS
  - 第二階段字體：大標用仿宋＋鉛字印刷的不完美效果；內文以好讀為主
- [x] 4-3／4-4 整理檔案、產生 `data/catalog.json`（18 首）
  - 腳本 `tools/build.py`，設定在 `private/tracks.json`（可重複執行，做過的會跳過）
  - 兩首調響度後實測：−15.76、−15.69 LUFS
- [x] 4-5 `tools/check.py` 全部通過：3 歌單、18 首、總長 58:56、上傳總量 81.7 MB
- [x] 本機自動測試（Claude 在內建瀏覽器）：首頁、歌單、播放、開播放器、單曲網址、資訊卡、39 個檔案網址全 200、主控台無錯誤

- [x] 第二輪修正（2026-12-19，落的指示）
  - 首頁介紹文字整段拿掉（intro 改為空白）
  - 許子寬照用原封面（131×128 放大，會糊，落接受）
  - MP3 隱藏標籤全部清掉（作者帳號、學號、AI 工具註記）；音訊逐位元比對與原檔相同
  - 舊 catalog 自動備份為 `versions/catalog-v1.json`
- [x] 修正「電腦預覽拖不動時間軸」：原因是 `py -m http.server` 不支援 Range 請求，瀏覽器無法跳轉（seekable 0–0）。**不是 index.html 的問題**，GitHub Pages 支援 Range，上線後正常。
  - 新增 `tools/serve.py`（支援 Range 的本機伺服器），本機測試一律用它
  - 驗證：拖到約 70% → 播放位置 3:36 ✓

- [x] 5 部署（2026-12-19）
  - git 作者只設在這個 repo：`AFORESTTW` ＋ GitHub 匿名 noreply email（不公開真實 email）
  - 第一個 commit「第一階段：匯入同學作品，準備上線」，tag `v3`（已 push）
  - Pages 建置成功；線上驗證：首頁 200、catalog 3 歌單 18 首、39 個媒體檔全 200、Range 206（可拖動）
  - 內建瀏覽器實測線上版：播放、拖動進度條到 1:51 ✓

## 下一步

1. 落用手機實測線上網址（CLAUDE.md 第 1 節、第 10 節清單），含 `#haptics` 觸覺測試頁
2. 第 6 節 QR code：需要安裝 `segno`（純 Python、免其他套件）→ 先問落
3. 同學補交後依「新增歌曲的方法」加入 → commit、push（Pages 會自動更新）

## 本機測試

- `py tools/serve.py` → 電腦開 http://localhost:8000
- ⚠ 不要用 `py -m http.server`（拖不動進度條）

## 新增歌曲的方法（同學補交後）

1. Claude 用試算表工具重新讀「展覽音樂」試算表，更新 `private/sheet.json`
2. 在 `private/tracks.json` 對應歌單的 `tracks` 加一筆（id 用下一個沒用過的號碼；已用過的 id 不改，單曲 QR 會用到），並從 `pending` 移除
3. `py tools/build.py` → `py tools/check.py` → 本機看一下 → commit、push
   （catalog.json 有變時，舊版會自動備份到 `versions/catalog-vN.json`）

## 尚未加入（等同學補）

- 在喜之間：徐若凌 — 沒填表單（缺歌名、封面、文字）
- 在樂之間：林廷宇 — 沒填表單（缺歌名、封面、文字）
- 在樂之間：邵詠喬 — 歌名對不上（檔名「寧靜」、表單「思緒河流」）

## 待落回答的問題

- 歌單英文副標（Between Joy／Ease／Sorrow）與主色是 Claude 暫定的，落要不要改
- 歌單介紹文字（目前空白）要不要寫
- GitHub repo 名稱（會出現在網址裡）

## 已知問題與暫時處理

- 許子寬的封面原圖只有 131×128，放大後會糊；同學給大圖的話放進設定、`py tools/build.py --force` 重跑
- 本機測試用的 `.claude/launch.json` 是 Claude 開伺服器用的，可以一起上傳，沒有影響
