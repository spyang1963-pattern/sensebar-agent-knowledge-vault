# AI Agent 影片自動化生產線

## OpenCode 額度（成本敏感，別亂跑）

**成本原則**：每次「跑腳本查額度」＝ 1 次模型請求 + 數百 token 進上下文，是回覆附一行字的
數十倍成本。所以**不要每個回合都跑**。

- **零成本（推薦）**：`oc_widget.py` 常駐小窗（`pythonw oc_widget.py` 或 `oc_widget.bat`），
  每 60 秒自己抓數字，不經過模型、不佔配額、不花錢。
- **對話中查**：使用者打 `/usage`（`.opencode/commands/usage.md`，1 次請求）。
- **何時主動跑**：長任務開工時、回合數已多（≈50+）時、或使用者問到額度時，才跑
  `python oc_usage.py`，並在回覆最後附一行：
  `額度：免費 UTC日 337 次（上限動態）｜Go 月 100% ⛔→11/10`。
- 免費模型撞牆訊號 `Free usage limit reached`。
- **免費額度是「兩道閘門並存」（2026-11-05 定案，先前兩版說法都不完整）**：
  ① **5h 滾動窗 ≈ 200 次是真的**。2026-10-23 改制後，本機**沒有任何一次「成功的」5h 窗
     超過 233 次**，而三次撞牆都落在 5h 205~232（11-01 23:41 窗 225、23:45 窗 232、
     11-03 02:00 窗 205）。
  ② **另有一道日／帳號層級的閘門，比 5h 更高**。11-04 21:31 撞牆時 5h 只有 **153**（遠低於
     200）而日累計 **337**；11-02 17:09 撞牆時 5h 只有 **1**、24h 已 234；**11-06 03:59 撞牆時
     5h 只有 139、日累計 330**（已連三次都是 5h 沒滿就爆）。所以「153/200（76%）還會爆」不是
     TUI 算錯，是撞到另一道。
  ③ 因此**日累計可以超過 200 不撞牆**：11-03 當日 264 次、5h 最高僅 133；10-18 當日 421 次、
     5h 最高 197。近代（10-23 後）觀測到的日撞牆點是 **337（11-04）、330（11-06）**，
     即「日累計 330~337 附近」是觀察帶，但那是「那天撞到為止」，不保證是上限
     （更早的 443／725 次是舊制或跨日行為，不可拿來當分母）。
  ④ **兩者都查不到剩餘**：UI／API 都沒有剩餘量，本機 DB 只能算自己用掉幾次。
- **2026-11-05／11-06 實測校準（本機 opencode.db ＋ opencode.log，勿再猜）**：
  - **換日時間由伺服器宣告，宣告值就是唯一可信依據**：11-04 21:43 被拒時訊息
    `reset at 08:55`；11-06 03:59 被拒時訊息 **`reset at 上午8:01`**。
    **預設換日時間已從 08:55 改為 08:01**（最近一次宣告值）；宣告值再變就改常數或用
    `--reset-at` / `OC_FREE_RESET`。
  - **「撞牆後第一次成功」≠「額度恢復」（2026-11-06 使用者更正，勿再誤推）**：
    11-04 的 09:47、11-06 的 08:13 都是**使用者怕宣告值有誤差、刻意延後才回來用**的時間，
    不是額度真正恢復的時刻。實際恢復落在「被拒時間 ~ 下次使用」之間，本機查不到。
    因此**不可用這兩個時間推論「恢復點不固定／伺服器滾動補回」**。
    同理 11-02 17:09 → 23:29、11-03 02:00 → 09:11 也只是「下次使用」的時間。
  - **5h 窗不隨換日重算**：它永遠是「現在往前 5 小時」的滾動窗（DB timestamp 計算），
    與日額度的起點無關。兩者保留一起觀察：5h 看「短期爆量」，日累計看「帳號層級上限」。
  - **11-06 03:59 的撞牆是「日累積」那道（2026-11-06 追加）**：
    11-06 03:59:37 被拒（宣告 08:01 換日）；使用者 08:13 才再嘗試並成功，
    **08:13 不是恢復時刻**。被拒當下 5h 只有 **139**、日累計 **330**、24h 也 330；
    之後 04:02 起整段改跑 `opencode-go/deepseek-v4.1-flash`（沒有再試免費）。
    ⇒ 連續兩次（11-04、11-06）都是「5h 遠低於 200 卻被擋下」。
    **但 11-06 14:11 第三次被拒時日累計只有 270（5h 141、24h 423）**，
    所以「日閘門固定在 330 附近」不成立——只能說日累計越高越危險，**不能當預測式**。
  - 「日累計 1 次就被拒」（11-02 17:09）不能解讀成「日額度很小」：24h 內已用 234，
    是**舊用量還沒滑出**才撞牆。
  - 撞牆訊息有兩種（**原文照抄，`reset at` 只能用第一種反推換日**）：
    ① UI／TUI（伺服器回的額度訊息，含宣告的重置時間）
    `You've used today's free messages. They reset at 08:55`（11-04 21:43）／
    `You've used today's free messages. They reset at 上午8:01`（11-06 03:59，最近一次宣告值）
    ② 本機 log（`D:\opencode-data\opencode\log\opencode.log`，**UTC**、`Z` 結尾，**沒有** `reset at`）
    `AI.Error.QuotaExceeded: Free usage limit reached. Free models work in OpenCode
    (https://opencode.ai); subscribe to OpenCode Go to keep going: https://opencode.ai/go`
    （含暫時性；11-03 09:23 被拒、09:25 重試即成功。抓法：`Select-String -Path
    D:\opencode-data\opencode\log\opencode.log -Pattern "Free usage limit" -Encoding utf8`）
  - **2026-11-06 14:11 又被拒一次（日 270／5h 141／24h 423）**：同一支免費模型
    （`opencode/big-pickle`）當天 13:15 本地 5h ＝ 213 仍正常、14:11 只有 141 卻被拒
    ⇒ **本地次數無法定位門檻**（伺服器應該把重試／中斷步驟也算進去或按 token 加權），
    「日累計 330~337 是瓶頸」的說法**也不成立**（270 就爆過）。實務結論不變：
    被拒就存快照 → 切 `opencode-go/*` → 繼續，不要猜剩多少。
  - **免費池是「跨機器共用」的（2026-11-08 21:33 實證，勿再用本機 DB 判斷）**：
    同一天 notebook 用到 195 次撞牆後，**PC1 的 opencode 從未使用（本機 DB 0 次）、也沒登入帳號**，
    一貼任務就立刻收到 `You've used today's free messages. They reset at 2026年11月9日上午8:36`。
    兩台在同一個 NAT 後面（公開 IP 同為 `218.173.23.78`），免費額度顯然是**按帳號或公開 IP**
    在伺服器端計算；**本機 `opencode.db` 只能算「這台用掉幾次」，不是剩餘量**。
    ⇒ 要跑 PC1／PC2／PC3 的免費模型前，先假設 pool 已經被別台用掉；**多機任務一律直接用 Go**。
  - **宣告的 reset 時間會漂移**：11-04 是 08:55、11-06 是 08:01、**11-08（PC1 端）是 08:36**。
    宣告值只保證「下一次」重置點，不代表換日時間固定；當天算日累計仍用當天起點
    （例：11-08 這輪 08:01 起算），跨過宣告點後再用 `--reset-at 08:36`。
  - TUI（`oc_widget.py`）分兩行：**`免費 日 N 次`**（不顯示百分比）與 **`5h M/200（P%）`**。
    色階（2026-11-05 使用者指定）：5h 安全綠／**≥120（60%）黃**／**≥160（80%）紅**；
    日累計平時一律**綠色**，達「**上次撞牆當日累計 × 0.9**」才轉紅（動態；
    11-04 之後是 337×0.9＝303，11-06 撞在 330 之後變 330×0.9＝**297**），
    無撞牆紀錄則維持綠色。下方小字列出換日時間、5h 色階、日警戒線、上次撞牆時間與當時次數。
    `oc_usage.py --reset-at 08:01`（或環境變數 `OC_FREE_RESET`）可調換日時間。
  - 實務規則：**日累計 250 以上就算高風險區**（11-06 在 270 被拒，但同一支模型 13:15
    的日 223／5h 213 還正常）⇒ 長任務（轉錄、整批修檔、多工具 agent）**一開始就用 Go**；
    被拒就切，不要拿免費池賭，也不要猜剩幾次。
  - **5h 的 200 不是硬線（2026-11-06 實測）**：5h 衝到 **213（106%）** 全程正常回話，
    同日又在數分鐘內自然回落（08:13 那批 111 筆滑出窗 → 157）。
    ⇒ 5h 只能當「短期爆量」指標，**不能**拿它預測撞牆；日累計才是實務瓶頸。
  - **`oc_widget.py` 是長駐程序**：改 `oc_usage.py` 的常數（例如換日時間）後**必須關掉重開**，
    否則小窗還在用舊碼。11-06 實際看到 `日 123`、正確值是 `223`，差的就是「08:55 vs 08:01」。
    辨識法：小窗下方小字會顯示目前程式用的換日時間。
  - **撞牆接手流程與記錄欄位：`workspace-bundle/HANDOFF-QUOTA-TAKEOVER.md`**
    （撞牆當下先存 `oc_usage.py --json` 快照再切 `opencode-go/deepseek-v4.1-flash`；
    恢復後的「首次成功」只算上界，5h 是否為獨立閘門用該檔第 3 節的判讀表回算）。
- 免費數字是本機估算（DB assistant steps ≈ 請求數）；**Go 是官方精確值**：
  `GET https://opencode.ai/inference/go/v1/usage`（Bearer = auth.json 的 opencode-go key，
  純 HTTP、零 token），回 `rolling/weekly/monthly {percent,status,resetsAt}`。
  monthly `status=rate-limited` 代表該期已滿（2026-11-04 實測：標記 rate-limited 後
  Go 請求仍可成功，屬超額／計費狀態，不是硬擋；但別依賴）。

## 快速開始（新 PC 安裝）

> **完整清單看 `workspace-bundle/DEPLOY-NEW-PC.md`**（2026-11-08 現行版）。
> 最短版：`git clone` → `deploy.ps1 -Machine pcN` → 重開終端 → `smoke_test.py`
> → 人工補「Gemini key、NAS 憑證、Tailscale 登入」→ 切換日 `deploy.ps1 -SkipSetup -RegisterTasks`。
> ❌ 不要只跑舊的 `setup.bat`：它沒有 deno、Tailscale、NAS 憑證與 outbox 排程。

1. 取得程式碼到 `D:\AI-Agent-Workspace`（`setup_new_pc.bat` 會 clone／pull）
2. 執行 `deploy.ps1 -Machine pcN`（Git／Python／外部工具／套件／健檢／NAS 可達性）
3. 到 https://console.groq.com 建立 API Key（`~\.groq_api_key`）
4. 執行 `python run_pipeline.py raw/課程/原始.mp4`

## 目錄結構

```
專案根目錄/
├── run_pipeline.py              ← 一鍵執行完整流程
├── setup.bat                    ← 新 PC 一鍵安裝
├── opencode.json                ← opencode 設定
├── AGENTS.md                    ← 本說明文件
├── .opencode/skills/            ← 技能模組
│   ├── smart-cut/               ← 智能剪輯
│   ├── audio-to-srt/            ← 語音轉字幕
│   └── cover-image/             ← 封面生成
├── knowledge-base/              ← 知識庫
│   ├── kb_query.py              ← 查詢工具
│   └── traditional-kline/       ← 主題資料
├── raw/                         ← 原始影片（放入此處）
├── working/                     ← 暫存工作檔
└── output/                      ← 最終輸出
```

## 使用方式

### 一鍵跑完整流程
```powershell
python run_pipeline.py raw/課程代號/原始.mp4
```

### 查詢知識庫
```powershell
# 關鍵字搜尋
python knowledge-base/kb_query.py "紅黑紅" --srt "output/課程/字幕.srt" --video "output/課程/剪輯後.mp4"

# 列出所有主題
python knowledge-base/kb_query.py --list

# 看特定主題
python knowledge-base/kb_query.py --topic 03

# 開啟影片跳轉
python knowledge-base/kb_query.py "紅黑紅" --srt "字幕.srt" --video "影片.mp4" --open
```

### 手動跑各步驟
```powershell
# Step 1: 去靜音
python .opencode/skills/smart-cut/scripts/smart_cut.py raw/課程/原始.mp4 --out working/課程/trimmed.mp4

# Step 2: 語音轉字幕
python .opencode/skills/audio-to-srt/scripts/transcribe_groq.py working/課程/trimmed.mp4 --out working/課程/raw.json

# Step 3: 重新分段
python .opencode/skills/audio-to-srt/scripts/resegment.py working/課程/raw.json --out working/課程/reseg.srt --audio working/課程/trimmed.mp4

# Step 4: 術語校正
python .opencode/skills/audio-to-srt/scripts/apply_vocab.py working/課程/reseg.srt --out working/課程/corrected.srt

# Step 5: 驗證
python .opencode/skills/audio-to-srt/scripts/validate_srt.py --raw working/課程/reseg.srt --clean working/課程/corrected.srt

# Step 6: 產生純文字
python .opencode/skills/audio-to-srt/scripts/srt_to_txt.py working/課程/corrected.srt --out working/課程/clean.txt

# Step 7: 產生封面
python .opencode/skills/cover-image/draw_free.py "doodle style, stock market" --name cover --outdir output/課程
```

## 前置需求

- Python 3.10+
- ffmpeg（在 PATH 中）
- auto-editor（pip install auto-editor）
- groq（pip install groq）
- Groq API Key（免費：https://console.groq.com）
- VLC（可選，用於影片播放跳轉）

## API Key 設定

```powershell
# 方法一：環境變數
$env:GROQ_API_KEY = "你的key"

# 方法二：檔案（推薦）
Set-Content "$env:USERPROFILE\.groq_api_key" "你的key"
```

## 封面生成

使用免費 Pollinations.AI，不需要 API Key。
如需使用付費 OpenAI 版本，設定：
```powershell
$env:OPENAI_API_KEY = "你的key"
```

## 注意事項

- 影片名稱建議用英文或編號，避免中文路徑問題
- 預設封面風格為簡潔版（手繪K線筆記本）
- 知識庫查詢支援 12 個主題（傳統K線型態）
- 每部影片約需 5-10 分鐘處理時間

## 自動更新 @sensebar 知識庫

### 自動化流程

```
新影片發布 → 偵測新影片 → 下載字幕 → 同步到知識庫
                    ↓（無字幕時）
              下載音訊 → Whisper 辨識 → 同步到知識庫
```

### 安裝步驟（新 PC）

```powershell
# 1. 安裝 Python 套件
pip install yt-dlp groq plyer

# 2. 設定 Groq API Key（免費）
Set-Content "$env:USERPROFILE\.groq_api_key" "你的key"

# 3. 測試
python auto_update.py
```

### 設定 Windows 排程任務

> **注意（2026-11-03 建立／2026-11-09 移到 PC2）**：以下 `SensebarAutoUpdate` 建立指令僅為歷史紀錄，**不要在新 PC 執行**。頻道掃描統一由 `ChannelWatcherDaily`（每天 22:30，`channel_then_publish.bat`＝掃描後打包；現行裝在 **PC2**）負責，@sensebar 與 20VTA 共用同一次掃描。

```powershell
# 【歷史紀錄，勿執行】舊的 10:00 任務
$taskName = "SensebarAutoUpdate"
$action = New-ScheduledTaskAction -Execute "D:\AI-Agent-Workspace\auto_update.bat"
$trigger = New-ScheduledTaskTrigger -Daily -At "10:00AM"
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopOnIdleEnd -AllowStartIfOnBatteries

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Description "每天自動檢查 @sensebar 新影片並更新知識庫" -Force
```

### 手動執行

```powershell
# 立即檢查更新
python auto_update.py

# 或執行批次檔
auto_update.bat
```

### 設定檔 config.yaml

```yaml
channel:
  url: "https://www.youtube.com/@sensebar"
  keywords:
    - "claude"
    - "codex"
    - "antigravity"
    - "opencode"
    - "agent"
    - "googlea"

output:
  subtitle_langs:
    - "zh-Hant"
    - "zh-TW"
    - "zh"
    - "zh-Hans"
    - "en"
```

### watched_channels（channel_watcher 監控清單）

```yaml
watched_channels:
  - name: "三師爸"
    channel_url: "https://www.youtube.com/@sensebar"   # 目前「不會被掃描」，僅供紀錄
    note: true                                          # 預設收成後產課程筆記
    subtitle_langs: ["zh-Hant", "zh-TW", "zh", "en"]
    playlists:
      - id: "PLkNQUBglz8..."                            # 播放清單：只用 id
        kb_dir: "人工智慧/AI agent-三師爸/AI Agent 基本功"
      - url: "https://www.youtube.com/@sensebar/streams" # 直播：必填，漏了就不會掃直播
        kb_dir: "人工智慧/AI agent-三師爸/直播"
        max_initial: 4        # 首次掃描處理支數（= 要補的支數 + 1~2 緩衝）
        format: "720"         # 影片下載解析度預設（1080／720）；只影響無字幕時的下載
```

**必知**：`channel_url` 目前**沒有任何作用**，真正被掃的只有 `playlists`（`id` 或 `url` 皆可）。`kb_dir.name == "直播"` 的來源會**自動**呼叫直播報告產生器；`format` 只供燒字幕下載用（預設 1080p H.264，`YT_DL_FORMAT_720` 為 720p）。**影片原則（2026-11-10 定案，`burn_subs` 概念已廢除）**：有字幕 → 只下載字幕、**不下載影片**；無字幕 → 一律下載到 `D:\YouTube_Videos` 並燒 `_字幕.mp4`（`process_no_subs` 的 burn 參數留作除錯逃生口）。`burn_subs` 欄位在 worker／queue_youtube／GUI 保留相容但**已無作用**，不要再加回設定。

### 自動排程（現況：2026-11-09 掃描移到 PC2）

**頻道掃描仍只有一個排程：`ChannelWatcherDaily`，每天 22:30，一次掃完 `watched_channels` 內所有頻道（@sensebar＋20VTA），每頻道每日僅掃一次。**

- **2026-11-09 起這支改裝在 PC2**（原本在 notebook）。原因：三機各自獨立執行後，掃描屬於「產出」，
  該由產出機做；notebook 只收割。
  **交接已完成**：PC2 於 17:45 匯入游標（9/9 一致）、17:52 手動跑通整條鏈
  （`scan_rc=0`、`publish_rc=0`、0 新片、40 秒），排程 `cmd.exe /c channel_then_publish.bat`、
  每日 22:30、`MultipleInstances=IgnoreNew`；**notebook 的 `ChannelWatcherDaily` 已 Disable**
  （`Get-ScheduledTask` 會顯示 `Disabled`）。要回頭查：PC2 的 `logs\channel_watcher.log`。
- **指令改成 `channel_then_publish.bat`**（22:30）：先 `channel_watcher.py --once`，**掃完才** `publish_daily.bat`。
  不可改回「22:30 掃描 ＋ 22:50 另外打包」——掃描常跑超過 20 分鐘，22:50 會打包到**半寫入的 KB 檔**，
  收割端保存第一版之後就變成永久衝突。因此 `deploy.ps1` 有守門：同一台同時選到
  `ChannelWatcherDaily` 與 `PublishOutboxDaily` 時會自動略過後者。
- **接手／換機一定要先匯入游標**，否則新機把每個清單最新 `max_initial` 支（共 ~27 支）當新片重抓：
  ```powershell
  python -X utf8 channel_watcher.py --seed-state workspace-bundle\infra\bootstrap\watched_channels_state_20261108.json
  python -X utf8 channel_watcher.py --status      # 確認 9 個來源的「最近 ID」與舊機相同
  ```
  游標檔是**各機自己的** `shared\watched_channels_state.json`（`shared\` 不在 git），所以 seed 檔另外放在
  `workspace-bundle\infra\bootstrap\`，要更新就從現行掃描機複製一份新的進去。
- **產出機的 KB 從零開始，所以另備「已知 video_id 種子」**：`knowledge-base/*` 不進 git，
  新機的 `kb_video_index()` 是空的 → 游標一旦遺失（直播下架、清單改動），
  `scan_playlist` 的「上次 ID 未找到」分支會抓 `max_initial` 支重處理，去重擋不住
  （重複下載＋重複轉錄＋重複燒字幕）。`workspace-bundle\infra\bootstrap\kb_video_ids.txt`
  （notebook KB 抽出，2026-11-09 為 247 筆有 id 的條目）由 `_build_kb_video_index()` 一併載入，
  只提供 id、**不建立任何條目**，命中時 log 顯示 `→ seed(notebook)`。要更新就從現行 KB 重新產生。
- **目錄／格式對齊要驗**：`python -X utf8 workspace-bundle\infra\setup\check_harvest_align.py`
  會造一個模擬直播條目（md/srt/link.txt／課程筆記 docx／`直播報告\` docx），走真正的
  publish→harvest，確認落地路徑與 notebook 知識庫一致、第二次為 `skipped_same`。
- **PC2 只裝這支**（不要全量 `-RegisterTasks`，會把金融線／頻道掃描一起裝）：
  `deploy.ps1 -Machine pc2 -SkipSetup -RegisterTasks -Tasks ChannelWatcherDaily`
- **notebook 端要停用**（同一任務只能一台跑）：`Disable-ScheduledTask -TaskName ChannelWatcherDaily`。
  確認 PC2 已成功掃過一次再停 notebook，避免中間漏一天。
- **漏片根因已修（2026-11-10，勿改回）**：`scan_playlist` 處理失敗（直播中／下載失敗）**不推進游標**、停止本輪，下次掃描重試同一支；同支連續失敗 5 次（`SCAN_GIVE_UP_FAILS`）才放棄推進（失敗計數存 `state[source]["fails"]`，成功／去重清除）。直播偵測 `_fetch_video_meta()` 單次 yt-dlp 同取日期＋`live_status`（快取共用），`is_live`／`is_upcoming` 先擋下，直播結束變 `was_live` 才收。11-08 的 V56PcjmqbWg 就是「撞到直播中 → 失敗 → 游標照推進 → 永久跳過」這個 bug。
- **影片點播（2026-11-10 使用者定案；同日改版為「.lnk 捷徑」，file:// URI 直接點不開，勿改回）**：
  影片永遠留在**產出機**的 `D:\YouTube_Videos`，不複製到 notebook／NAS。鏈路三段：
  ① 產出機 `publish_outbox.rewrite_producer_paths()` 打包時把影片行改寫成
     `（在 PCX）：[▶ 點播](file://<ip>/YouTube_Videos/…)｜\\<ip>\YouTube_Videos\…`
     （`--keep-local-paths` 保留原行；產出機自己的 KB 不動。行尾 UNC 是給人複製用的，
     **URI 只是位置標記**——percent-encoded 中文路徑 ShellExecute／Obsidian 都不會解碼 %XX，
     直接點一定 WinError 2）。
  ② notebook 端 `harvest_daily.bat` 收割後接著跑 `fix_video_links.py`（冪等）：為每支影片建
     **全 ASCII 檔名**的 Windows 捷徑（`knowledge-base\_video_links\<video_id>_video|burned.lnk`）
     指向本機／UNC 原路徑，條目連結改指捷徑 → 點了開預設播放器（2026-11-10 實測可播）。
     純路徑雖可開但**含空白**，放進 Markdown 會被切斷——這就是必須用 .lnk 的原因。
  ③ 產出機要開 `YouTube_Videos` 唯讀 SMB 分享＋建 `harvest` 帳號，notebook 存該機 cmdkey。
  產出機**換 tailnet IP**：每晚自動對時（「（在 PCX）」對照 `config.TAILSCALE_IPS` 現值，
  行尾 UNC 與 .lnk 目標一起換新）；`.lnk` 遺失／`_targets.json` 對不上也會自動重建。
  `--force` 只供無條件重建（一般不必）。
  歷史條目回補：`backfill_video_links.py`（補行）→ `fix_video_links.py`（換成可點的 .lnk）。
  **XQ 逐字稿例外（2026-11-11）**：`XQ直播_Videos` 是 `# YouTube Metadata` 格式（`## 影片`
  下是裸路徑行），`backfill_video_links.py` 只認 `- 本機影片：/- 燒字幕影片：` 前綴、永遠補不到
  → 用 `working\_backfill_xq_video_links.py`（冪等；`_字幕.mp4` 已不存在時自動 fallback
  同名原片）補成標準影片行，再跑 `fix_video_links.py` 換 .lnk。
  **完整處理記錄（根因矩陣／實作／SOP／排錯）：`docs/incidents/2026-11-10_點播lnk捷徑_處理記錄.md`**。
  **2026-11-12 起上述整段改由 `video_links.py` 統一處理**（`fix_video_links.py` 只剩 shim）：
  誕生／收成／產品／打包／收割全部呼叫同一支，會標「（在 哪一台）」、把 `## 影片` 裸路徑
  改成標準行、產品補 `> 影片位置：`。詳見「知識庫『影片在哪一台』：單一權威 video_links.py」。
- **換手 SOP（掃描機 PC2 ⇄ 備便機 PC1，半自動；2026-11-10）**：① 舊機 `Disable-ScheduledTask -TaskName ChannelWatcherDaily`；② 舊機把游標推到 NAS：`copy shared\watched_channels_state.json \\192.168.1.121\exchange\<machine>\watched_channels_state.json`（在外用 tailnet IP `100.65.113.20`；權限擋住就改用 USB／筆記中轉）；③ 新機匯入：`python -X utf8 channel_watcher.py --seed-state \\100.65.113.20\exchange\<machine>\watched_channels_state.json`，再 `--status` 核對各來源「最近 ID」與舊機一致；④ 新機 `deploy.ps1 -Machine pcN -SkipSetup -RegisterTasks -Tasks ChannelWatcherDaily`。新機接手前必須先有：deno、Groq key、NAS producer 憑證、YouTube_Videos 唯讀分享（點播用），缺一樣就先補。
- **固定 22:30**，不改成其他時間；排程設定（2026-11-03）：
  - `StartWhenAvailable = true` → 22:30 若關機／休眠而錯過，開機後**補跑一次**
  - `DisallowStartIfOnBatteries = false`、`StopIfGoingOnBatteries = false` → 未插電也會在 22:30 正常跑，跑到一半拔電也不會被中止
  - `MultipleInstancesPolicy = IgnoreNew` → 補跑與固定掃描不會同時開兩份
  - 補跑與固定掃描合計仍以「一天一次」為原則；若補跑已跑完，當晚 22:30 仍照常掃（新片通常還沒有）
- **掃描的輸出以前看不到**：`config.log()` 只 `print`，不寫檔，排程執行等於無聲。現在
  `channel_then_publish.bat` 會把整段輸出附加到 `logs\channel_watcher.log`（含 rc 與打包 rc），查問題看那裡。
- **掃描收成會自動登記收割任務（`record_harvest_task()`，2026-11-09 新增，勿移除）**：
  `publish_outbox.py` 是**任務驅動**的（`iter_tasks()` 只認 `status == "completed"`），
  `channel_watcher` 自己產生的 KB 條目若沒有任務紀錄，**永遠不會被 publish／harvest**。
  以前沒事是因為掃描跑在 notebook（正本機）。現在每支收成後寫
  `shared\tasks\task_<id>.json`（`status=completed`，worker 不會撿），失敗只警告。
  另外 `publish_outbox.SUBEXTS = ("直播報告",)`：直播報告 `.docx` 在條目同層的子目錄，
  manifest 逐檔帶 `rel`，`harvest_pc` 依 `rel` 還原路徑（舊包沒有 `rel` 仍可收割）。

- 舊的 `SensebarAutoUpdate`（每天 10:00 執行 `auto_update.bat`）已 **Disable**，不要再啟用，否則 @sensebar 會變成一天掃兩次（10:00 與 22:30）。
- `auto_update.py` / `auto_update.bat` 仍保留供**手動**補片使用（`auto_update.bat` 已支援 `--no-pause`，排程呼叫時不會卡在 pause）。
- 手動補片後若 Clipping 有新增，記得跑 `python sync_clipping.py`。
- 舊說明（勿再照抄建立 10:00 排程）：原本的 `SensebarAutoUpdate` 會下載 YouTube 字幕／Whisper 辨識後同步到 `knowledge-base/youtube-clips`，日誌在 `logs/update_YYYYMMDD_HHMMSS.txt`，通知為桌面彈出視窗。

### 重要規則

1. **改完檔名要跑 sync**
   ```powershell
   python sync_clipping.py
   ```
   - 自動重新配對 .md 和 .srt
   - 自動同步到 knowledge-base/youtube-clips

2. **不要手動改 SRT 檔名**
   - 只改 .md 檔名，sync 會幫你配對
   - SRT 會根據 .md 裡的 YouTube URL 自動對應

3. **YouTube 連結要可點擊**
   - 格式：`[YouTube](https://www.youtube.com/watch?v=VIDEO_ID)`
   - 不是：`https://www.youtube.com/watch?v=VIDEO_ID`
   - 不是：`<https://https://www.youtube.com/watch?v=VIDEO_ID>`
   - 批次修正：`python -X utf8 fix_youtube_links.py --apply`（預設只預覽；逐字稿把裸 URL 改成連結，
     摘要／課程筆記在 H1 後補 `> 原始影片：[YouTube](...)`；可重跑，已改的會跳過）。
     **收割後建議跑一次**（產出機的 KB 不會自動改，notebook 正本才要合規）。
     **2026-11-11 修正（勿改回）**：預設＝**全 KB 遞迴**（`iter_md()` 用 `rglob`，排除
     `_harvest_overwritten`／`_harvest_conflicts`／`_video_links` 等內部目錄；`--subdir` 可限縮）。
     舊版只掃 `youtube-clips` 且不遞迴 → 20VTA／三師爸／XQ 的產品**從未被補過連結**，
     卻因為「跳過」統計看起來像合規（假合規）。回報「找不到 video_id」的 XQ／海龜學院舊條目
     是**本質限制**（來源無 YouTube URL），不可亂補。
   - **產品 docx 的連結也要可點**（2026-11-11）：`make_course_note.build_docx` 已支援
     `[文字](url)` → 真超連結（hyperlink，引言行／內文／列表都通）。
     **`generate_note`／`generate_summary` 從出生就帶「原始影片」行**（`source_youtube_urls()`：
     `.link.txt` 優先、其次來源前 60 行；多來源多行；XQ 等無 URL 不加行不報錯）——
     md＋docx 同時有連結，`fix_youtube_links` 對新產品自然跳過。**只有 11-11 之前的舊產品**
     docx 是純文字，用 `rebuild_product_docx.py` 重建（從 md 重建、worker 同款樣板、
     重建後自我驗證「md 有原始影片行的 docx 必含 youtube.com 超連結」；產出機也可用，git 有）。
     **完整處理記錄（三真因矩陣／驗收方法）：`docs/incidents/2026-11-11_YouTube連結不可點_處理記錄.md`**。

4. **新影片加字幕**
   - 自動化：跑 `python auto_update.py`（會自動處理）
   - 手動：從 raw/ 找影片用 `run_pipeline.py` 處理

## 受控分享：僅供點閱、不下載（2026-11-22）

> **⚠ 使用前先確認（2026-11-24 註記，勿誤用）**：`export_restricted.py` **不是常態分享流程**，
> 只是「需要浮水印可追責」時的備用選項。一般給自己人點閱：**直接上傳雲端**
> （Google Drive／OneDrive）並設「僅指定人可檢視＋不可下載／列印＋到期日」即可，**不必跑這支**，
> 也不要因為 KB 裡有這段說明就每次都生浮水印包。2026-11-24 該次分享即決定直接上傳原檔，
> 測試樣本 `working/share_sample/`（4 檔、161 MB）已清除；工具本身保留以備不時之需。

要把 KB 產出給「自己人」點閱又不希望外流時，用 `export_restricted.py`（單支影片）：

```powershell
python -X utf8 export_restricted.py --stem "2026-11-21_凡人修仙4-期貨-週六直播-2100" `
  --kb-subdir CMoney_直播 --viewer "內部同仁" --days 7 --out working/share_sample
```

產出（`working/` 已 gitignore）：燒浮水印的字幕影片 ＋ 移除內網行的摘要／課程筆記 `.docx` ＋ README。
**絕對不帶**：逐字稿 `.md`／`.srt`、`.lnk`、`_video_links`、任何憑證。敏感掃描直接查 docx 的 zip XML／rels
（不要用 `para.text`，它看不到 hyperlink 內的 URL）。

- **技術現實（勿誤判）**：這不是 DRM。能播放就能翻拍、能看就能截圖；「不能下載／不能分享」**只能靠平台**
  （雲端「僅指定人可檢視＋不可下載／列印＋到期日」）與合約約束。浮水印功能是「外流可追責」，不是阻擋。
- **智財紅線**：無明確授權的別人內容（如 CMoney／凡人修仙直播），僅限信任的內部對象，不對外散布。
  要給更廣的人先取得原作者授權。
- **YouTube 連結迷思**：連結是影片上傳 YouTube 時平台發的，不是我們「做」出來的；把私人影片連結寫進
  KB／分享包也不會讓它變公開（但點了也看不到）。想給 PC 上的影片生 YouTube 連結＝要上傳，那會碰版權，
  不是「單純分享」的解法。KB 裡 `# YouTube Metadata` 只是 historical 欄位名，不代表真有網址。
- **已知正常現象**：收割後 `video_links.py` 只改 `.md`、不重建 `.docx`，所以 docx 本來就沒有影片位置行
  → 工具顯示「移除 0 行」是正常的，不是漏改。

## Obsidian 整理 Clipping 目錄

### 重要規則

1. **改完檔名要跑 sync**
   ```powershell
   python sync_clipping.py
   ```
   - 自動重新配對 .md 和 .srt
   - 自動同步到 knowledge-base/youtube-clips

2. **不要手動改 SRT 檔名**
   - 只改 .md 檔名，sync 會幫你配對
   - SRT 會根據 .md 裡的 YouTube URL 自動對應

3. **YouTube 連結要可點擊**
   - 格式：`[YouTube](https://www.youtube.com/watch?v=VIDEO_ID)`
   - 不是：`https://www.youtube.com/watch?v=VIDEO_ID`
   - 不是：`<https://www.youtube.com/watch?v=VIDEO_ID>`

4. **新影片加字幕**
   - 有影片檔：用 `run_pipeline.py` 處理
   - 只有逐字稿：用 `generate_srt_from_clippings.py` 產生估計時間碼 SRT
   - 沒有字幕：從 raw/ 找影片用 Whisper 辨識

### 目錄結構

```
Clipping/
├── *.md                    ← 逐字稿（含 YouTube URL + 字幕內容）
├── *.srt                   ← 對應字幕檔
└── _archive_no_transcript/ ← 無逐字稿的重複版本
```

### 常見問題

| 問題 | 解決方法 |
|------|----------|
| .md 和 .srt 配對斷掉 | 跑 `python sync_clipping.py` |
| YouTube 連結不能點 | 改成 `[YouTube](URL)` 格式 |
| 無逐字稿的檔案 | 移到 `_archive_no_transcript/` |
| knowledge-base 沒同步 | 跑 `python sync_clipping.py` |

## 三機運作模型：各自獨立執行（2026-11-09 使用者確認）

**每一台（PC1／PC2／PC3）都是獨立執行機**：在自己的 GUI 建任務 → 自己跑 worker 執行 →
產出落在**本機** `knowledge-base\` → **worker 做完自動打包到 NAS** →
notebook 23:10 起收割（05:00 補收）＋01:30 備份。**不做跨機任務分配。**

- **做完就自動打包（2026-11-21 定案，勿改回靠人記）**：`worker.py` 每批任務結束（含 GUI 的
  `--once`）只要 `success > 0`，就呼叫 `publish_outbox.publish_auto()` 立即把完成的 KB 打包
  送到 NAS outbox（與 `publish_daily.bat` 同選路／同 ledger，冪等；`worker_active()` 排除自身
  → 不套靜止延遲；打包失敗吞掉不影響任務結果）。**目的**：手動下任務不必再記得跑
  `publish_daily.bat`，成果隨時備便收割，避免「收不到→回頭查問題」浪費時間。
  22:50 排程／`channel_then_publish.bat` 保留為備援（補漏打包、處理排程路徑）。

- 舊的「三機分工／中央佇列」模式（`assigned_to`、`scheduler.py --redistribute`、
  `sync_shared.bat`、`shared\tasks` 互相同步）**很複雜且常出問題，已被取代**，不要依賴。
- 好處：任何一台關機／壞掉只是少一份產能，不會拖垮其他台；也不需要誰去「派任務」給誰。
- **每台的任務佇列是本機的**（`shared\` 不在 git）：在 A 機建任務，只有 A 機會做。
- 一台機器要開始吃任務：開 GUI → 按「☐ 可加入任務」（會變成「☑ 停止工作指派」），
  它就會在本機反覆跑 `worker.py --once`；關掉 GUI 就停（要背景常駐就另外開
  `python -X utf8 worker.py`）。
- 產出要能被 notebook 收到，該台必須有**打包**排程＋ NAS `producer` 憑證。兩種擇一：
  - 只打包自己的產出：`deploy.ps1 -Machine pcN -SkipSetup -RegisterTasks -Tasks PublishOutboxDaily`（22:50）
  - 也負責頻道掃描：`-Tasks ChannelWatcherDaily`（22:30 跑 `channel_then_publish.bat`，**掃完才打包**）
  **不要兩個都裝**（掃描還在寫就打包 → 收割端留下半成品；`deploy.ps1` 會自動擋）。
  `-Tasks` 可複選；加 `-DryRun` 先看要裝什麼。**頻道掃描全時間只有一台**（現行 PC2）。
- **PC3 例外：金融線自成一格**（2026-11-09 使用者說明）——每日報告／深度報告由 PC3 跑，
  用 **HTML** 就能閱讀；XQ 儀表板的行情即時快照也在 PC3，儀表板內的數據與各種報告
  （融資券分析、盤前／盤後預測榜等）都由 PC3 主導產出，資料就在 **PC3 自己的知識庫**。
  ⇒ **不收割到 notebook**（所以 PC3 不需要 `PublishOutboxDaily`）。
  動 PC3 的東西前先記得這點：它不是「少一份產出」，而是刻意留在本機的整套金融線。

### 跨機踩雷同步 SOP（2026-11-20 新增）

各機獨立執行 ≠ 各機各修各的程式。**程式修護只做一次，由 notebook 統一 commit + push，
其他機只 pull**；本機資料（KB 副本／任務進度／進度檔）的修正留在各機、不進 git。

- 完整 SOP（回報格式／定性表／pull 被擋怎麼辦／紅線／PC2 具體指令）：
  `docs/incidents/2026-11-20_跨機踩雷同步SOP.md`
- 踩雷機先把本機 diff 存到 `working/`（gitignored）再 `git checkout -- <file>`，
  否則 `git pull` 會被 "local changes would be overwritten" 擋下；pull 後要**關閉重開 GUI**。
- ❌ 不要 `git add task_status.json`／`task_tracker.json`／`shared/tasks/*.json`／`knowledge-base/*`。
- ❌ 不要在每台各改一份；notebook 對各機分享是唯讀，也無法遠端代跑。
- 近期實例：PC2 事件 A（日期誤植，本機修正）／B（Gemini 無 timeout 卡 1.6h，本機重設任務）／
  C（`make_course_note.py` 加 180 秒 timeout＋通訊錯誤重試，notebook 統一 push）。

## 任務管理 GUI：新增 YouTube 任務（2026-11-03 修正）

`task_manager_gui.py` 的「新增任務 → YouTube」現在是**展開成逐支任務**，不再在 GUI 程序內同步跑完整流程。

- 輸入單一影片／播放清單／頻道網址皆可（`channel_watcher.expand_youtube_entries()` 解析；「最多處理支數」空白＝全部）。
- 解析後先做 **video_id 精確去重**（`channel_watcher.kb_video_index()` 掃 KB ＋ 本機 pending/processing 任務），已在知識庫或已有待處理任務的支會略過並回報數量。
- 每支寫成 `type="youtube"` 任務（`task_status.json` ＋ `shared/tasks/task_{tid}.json`），由 `worker.py` 領取；`worker.process_youtube_task()` 依序處理：有官方字幕→下載字幕→KB；無字幕→下載影片＋`run_pipeline.py --skip-cut`→KB；再依旗標建立並內嵌執行 note／summary 任務。
- 任務欄位：`video_id`、`title`、`kb_subdir`（預設 `youtube-clips`）、`harvest_to_kb`、`auto_note`、`auto_summary`、`burn_subs`、`assigned_to`（**legacy**：現在每台獨立執行，見下節，不要靠它分配）、**`source_url`（2026-11-06 新增，記來源網址）**。
- **陷阱**：`kb_video_index(refresh=True)` 首次約 1 分鐘（已放背景執行，對話框會顯示「正在比對知識庫」）；GUI 是長駐程序，**改完必須關閉重開**才會載入新碼，否則按「建立」仍是舊行為（看起來像沒作用、任務清單沒訊息）。
- 舊的 `channel_watcher.process_youtube_url()` 仍保留（上限 5 支、供手動呼叫），但 GUI 已不使用。

### 開 GUI：桌面「任務管理」捷徑或 `launch_gui.bat`（2026-11-09 PC2 實踩）

```powershell
D:\AI-Agent-Workspace\launch_gui.bat     # pythonw → pyw → python 依序嘗試，同機通用
```

- **桌面「任務管理」捷徑**由 `deploy.ps1` 建立（`pythonw.exe` + `task_manager_gui.py`），雙擊即開。
- ⚠️ **不要雙擊 `task_manager_gui.py`**：`.py` 走「檔案關聯」，各機不同。PC2 這樣點**完全沒反應、
  沒有任何訊息**（notebook 看起來正常，只是因為它本來就有桌面捷徑）。

- **症狀**：雙擊後「完全沒反應、沒有視窗、沒有錯誤訊息」。`pythonw.exe` 沒有主控台，
  啟動期任何例外都是靜默死亡，看起來像程式壞掉。
- **已發生的兩個根因**（都已修）：
  1. `task_manager_gui.pyw` 是 2026-07 的舊副本，且第 13 行 `sys.stdout.reconfigure(...)`
     沒有防護 —— pythonw 下 `sys.stdout` 是 `None` → `AttributeError` 立即退出。
     **現在 `.pyw` 只是薄殼**，實作只有 `task_manager_gui.py` 一份。
  2. 舊的單一實例鎖：`%TEMP%\task_manager_gui.lock` 的 PID 被別的程式重用時，GUI 會
     `sys.exit(0)` 靜默退出。**現在改用具名 mutex**（OS 自動釋放，不會有殘留鎖），
     已有一個在跑會跳 MessageBox 說明。
- **現在的失敗一定看得見**：啟動例外 → MessageBox ＋ `working\task_manager_gui_error.log`。
- **排錯第一步**（有主控台才看得到 traceback）：

  ```powershell
  python -X utf8 D:\AI-Agent-Workspace\task_manager_gui.py
  ```

- `管理介面.bat`／`.vbs`／`.lnk` **沒有進 git**（`.lnk` 還寫死 `C:\Users\hpspy\...`），
  所以別台不會有這些檔；跨機請用 `launch_gui.bat`。

### 用命令列建立 YouTube 任務：`queue_youtube.py`（2026-11-06）

GUI 只能在本機按，而且**以前不記來源網址**（17 筆任務失敗後查不出是哪份清單展開的）。改用這支可重複、可稽核：

```powershell
python -X utf8 queue_youtube.py --url "https://www.youtube.com/playlist?list=XXXX" --dry-run
python -X utf8 queue_youtube.py --url "..."                       # 含筆記＋摘要（預設）
python -X utf8 queue_youtube.py --url "..." --no-note --no-summary
python -X utf8 queue_youtube.py --url "..." --limit 5 --assigned-to pc1
python -X utf8 queue_youtube.py --url "..." --include-failed      # 連 failed 的一起重排
```

- 去重規則與 GUI 相同：**已在 KB（任一目錄）→ 略過**、pending/processing/assigned → 略過；
  **failed 預設也略過**（避免把「私人影片」那種永遠失敗的重建一次），要重跑用 `--include-failed`
  或 `worker.py --retry-failed`。
- 每筆任務寫 `source_url`，並在 **`logs\youtube_imports.log`** 留一行
  （時間／來源／展開數／建立數／已在KB／重複／failed略過／新任務 id），GUI 匯入也寫同一個檔。
- 建立後跑 `python -X utf8 worker.py`；**GUI 是長駐程序，看不到命令列建的任務時先 F5／重開**。
- **同機只能有一個 worker（2026-11-06 實踩）**：GUI 的「可加入任務分配」會自己 spawn
  `worker.py --once`，若同時又從命令列開 worker，兩個會讀到同一筆 pending（**領任務不是原子操作**），
  同一支影片被兩個程序處理，其中一個被砍就整支白跑（#210 實際發生）。
  現在 `worker.py` 啟動會寫 `working\_worker_<machine>.lock`（含 PID），
  偵測到「PID 還活著」直接拒絕啟動並提示；PID 已死的殘留鎖會自動接手。
  真的要同時跑多個才加 `--allow-multi`（幾乎不該用）。
- 配額（**只有自動路徑才計**）：`channel_watcher` 自動產製與 `backfill_products.py` 共用
  `.note_quota.json` 每日 **20 筆**（跨日續補，看 `knowledge-base\.note_quota_log.tsv`）。
  **`worker.py` 的 `note`／`summary` 任務不吃這份配額**（2026-11-07 實測：一晚 43 支產出
  86 筆產品，`.note_quota.json` 完全沒動、mtime 還停在 2026-11-02）。
  理由：「明確排進佇列」＝使用者已經決定要做，不該被日配額拖成 4~5 天；自動掃描（channel_watcher）
  與批量回補（backfill）才需要節流，免得沒人看著就燒光額度。
  代價：`.note_quota_log.tsv` **只是「自動路徑」的帳**，別拿它推估 Gemini 真實用量。
  轉錄（Groq）與下載不受任何配額限制。

## channel_watcher 頻道自動監控（2026-09-23 更新）

### 已知陷阱（都被踩過，務必讀）

1. **auto-editor 完成後會自動開播放器**：`smart_cut.py` 呼叫 auto-editor 處理完預設「Do not open the output file after editing」，此環境的系統預設播放器是 PotPlayer → 直播逐支處理時 PotPlayer 一個接一個跳窗（使用者印象＝「一直打轉」）。**已修**：smart_cut.py 已加 `--no-open`。改回時勿移除。
2. **state 檔舊 bug（打轉真正主因一）**：舊版 `channel_watcher.py` 的 `process_has_subs` 成功分支 `continue` 會跳過 `save_channel_state`，只有離線轉錄分支會存。結果 `shared\watched_channels_state.json` 的 `last_video_id` 停在最早 → 每次掃描把已處理的支當「新片」重新下載＋轉錄（耗時且反覆）。**已修**：for 迴圈每支處理完統一保存。勿再改用 continue 跳過保存。
3. **`--once` 超過 10 分鐘無輸出**：多半是 PowerShell 管線緩衝假象，不代表卡住。判別法：另開視窗看 `logs\channel_watcher.log` 是否持續進展；執行時建議 `python -u ... --once *> 檔` 重導輸出。
4. **執行中途被中止的後果**：state 倒退 → 下次掃描重處理已完成的支。校正法：把該頻道 `last_video_id` 設為該清單**列表第一個** `id`（即「假裝全部處理過」→ 掃描時 0 新片）。20VTA streams 列表排序非直覺（首支未必最新上傳），但以此校正仍安全。
5. **Groq chat completions 在此環境回 403/404**（models 可用但 chat 被拒，疑似 region 限制）。直播摘要改用 **Gemini**：key 在 `~/.gemini_api_key`（deep_report.py 同款讀法），模型 `gemini-3.5-flash-lite`。
6. **漏掃直播的根因：設定只寫播放清單、沒寫 `/streams`（2026-10-16 實踩）**：`scan_all_channels()` 只逐一掃 `watched_channels[].playlists`，**`channel_url` 設了卻完全沒被使用**。三師爸（`@sensebar`）原本只有 7 個課程播放清單、沒有 `/streams` → 直播**一支都沒掃過**（當時 `@sensebar/streams` 有 142 支，KB 只有 11 支對應檔）。作者的習慣是「直播後才再歸類到清單上，有時不歸類」，所以**只監控清單必然漏片**；20VTA 之所以沒漏，是因為它有 `@20VTA/streams` 這個條目。**新頻道務必確認 `playlists` 裡有 `/streams`**。注意：用 **video_id** 比對「是否已收成」會大量失準——作者歸類的是「重新上傳/另一支」的影片，ID 與直播版不同（本次 131 支 ID 看似缺漏，實際只缺 4 支），判斷要以**標題＋上片日期**核對。
7. **首次掃描上限 `max_initial` 會決定補哪幾支**：`scan_playlist` 在「無 `last_video_id`／找不到上次 ID」時只取 `entries[:max_initial]`，並把游標跳到清單最前（最新）。若把 `max_initial` 設太大，會把**已收成過的舊片**再抓一遍（本次從 6 改成 4：`/streams` 最新 4 支正是唯一缺的 4 支，第 5 支起其內容早已存在）。首次掃描值 = 「要補的支數 + 1~2 支緩衝」，不要直接給 30。

8. **日後掃描「精準去重」＝只用 video_id（2026-10-16 實作，勿改成標題比對）**：`channel_watcher.kb_video_index()` 掃 KB 建 `{video_id: 條目路徑}`，`scan_playlist(dedup=True)` 對每支新片先查；命中即在 KB 任一目錄就**略過並仍推進游標存檔**（不可用 `continue` 跳過存檔，見陷阱 2）。命中訊息記入通知明細（`⏭️ 已在知識庫，略過`）。索引在 `scan_all_channels()` 開場 `refresh=True` 重建（warm 0.7s），同批新建條目即時回寫索引（跨清單重複也擋）。**為何不用標題去重**（實測後否決）：(a) 2133 筆舊條目表頭只有 `# YouTube Metadata`，真標題只在**檔名**（含 `YYYY-MM-DD_` 前綴、`:`→`_`）；(b) 正規化標題精確比對 142 支 `/streams` 只命中 22 支，作者歸類是**改標題重新上傳**；(c) 同標題不同影片的實例一堆（例：`週三 呂佳霖盤後分析與關鍵報告` 跨 2020-04-29／05-06 是不同集）→ 標題去重會誤略過真新片。**結論：標題／模糊比對一律不做；僅 video_id 精確去重。** 舊條目（無 id、無連結）無法精準去重，改以 `max_initial` 小值（1~4）當緩衝降低風險。

9. **首播影片的日期前綴要用 `release_date`，不是 `timestamp`（2026-11-02 實踩）**：`channel_watcher.get_video_date()` 原本以 `timestamp` 優先，但**首播（premiere）影片的 `timestamp` 會停在最早排定的時間**，即使實際延期首播也不會更新。實例：`hY5G0pT5xmE` 的 `upload_date=20261026`、`timestamp=2026-10-26 21:03:48+08:00`，但 `release_date=20261102`（實際 11/2 首播，影片開頭也說「轉眼間我們就來到11月了」），結果整組產出（逐字稿／SRT／筆記／直播報告／影片檔名）前綴全錯成 `2026-10-26_`。**已修**：優先序改為 `release_date → timestamp → upload_date`，勿改回。**另一支 `S8p2zgvaS4w` 的 `release_date=20261026`（`upload_date=20261027`）維持 10-26 才是對的**，改前綴前務必先用 yt-dlp 印出三個欄位核對，不要憑檔名或標題猜。修正前綴時要**整組一起改**：KB 逐字稿 `.md`／`.srt`／`.link.txt`、` 課程筆記.md/.docx`、`直播報告\*.docx`（內文「直播時間」也要改）、`D:\YouTube_Videos\<檔名>.mp4` 與 `_字幕.mp4`、`working\_note_parts\course\<檔名>` 快取目錄；逐字稿內文的 `日期：` 與「本機影片」「燒字幕影片」路徑也要同步。

### 直播報告（各頻道通用）

- 產生器：`make_live_report.py`（逐字稿 md → Gemini 摘要 → python-docx 產 Word）
- **輸出目錄預設為「逐字稿同層的 `直播報告\`」**（2026-10-16 修正：原本 `make_report(out_dir=REPORT_DIR)` 寫死 `20VTA 頻道\直播\直播報告`，導致三師爸的 4 份直播報告被寫進 20VTA 資料夾。`--out` 預設也改 `None`）。各頻道各有自己的 `直播報告\`。
- **版型依頻道自動切換（2026-10-16）**：路徑含 `20VTA` → 沿用財經版型（講師硬寫「廖崧沂（波段王子、點靈）」、章節含大盤/技術/個股）；否則走**通用版型**，講師取 yt-dlp `uploader`（三師爸=「三師爸Sense Bar」），章節改為「三、主要重點」，並禁止套用與內容不符的財經小節。
- 格式參考（20VTA）：`【波段王子 廖崧沂】命中大盤轉折 42006！...doc`
  （一、影片資訊；二、摘要；三、主要重點與操作策略；四、重點與提醒事項；五、結語）
- `channel_watcher.py` 在 `kb_dir.name=="直播"` 完成後自動呼叫 `make_live_report.make_report(md_path)`（不指定 `out_dir` → 落在同層）。
- 補做缺報告：`python make_live_report.py --all`（已存在 .doc/.docx 會 SKIP）。
- 日期來源：`.link.txt` 的 video_id → yt-dlp `extract_flat` 取 upload_date。
- **Gemini 會偶發 503 UNAVAILABLE（高需求）**：`generate_content` 的 tenacity 重試仍可能耗盡而拋 `ServerError`，長批次請**包一層外層重試**（等待後重呼）。
  **2026-11-06 已補（勿改回）**：`make_course_note._retry_llm()` 把每段 Gemini 呼叫包成
  「內層 6 輪（等 30~150 秒）＋外層 3 輪（等 2~5 分鐘）」＝單段可容忍約 25 分鐘的 503；
  筆記**逐段暫存**（`working\_note_parts\course\<title>\{來源:02d}_{段:02d}.md`），
  中途失敗重跑不會重做已完成段落。`make_live_report.py` 原本**完全沒有重試**，已加 5 輪（30/60/120/180 秒）。
  同日 PC1 有 7 筆 `note` 任務就是 503 撐爆內層而失敗（非下載問題），改完重排即可。

## 文件內嵌圖片 OCR 工作流（E，2026-10-12）

### 目的
文件（Word）與網頁內的圖片，轉成 AI 可讀文字，隨原文「原位交錯」寫入 KB 條目 .md，補足純文字提取會遺漏的圖表/截圖知識。

### 規格（file_processors.py）
- 輸出格式：每張圖 `[圖N]` + `【描述】…【文字】…`。
- 引擎鏈：Gemini Vision（`gemini-3.5-flash-lite`）→ Groq Vision（`qwen/qwen3.6-27b`）→ Tesseract（僅文字）。
- 原位交錯：docx 依 `document.xml` 順序（DrawingML `a:blip` + 舊版 VML `v:imagedata`）；web 依 `<img>` 順序就地替換。
- 過濾：<15KB 或任一邊 <200px 視為 icon/logo 略過。
- 上限：單檔預設 30 張（`MAX_IMAGES_PER_DOC`；CLI `--max-images 0`＝無限）；每日 `MAX_VISION_PER_DAY=450`（貼近 Gemini 免費層 500/日）。
- 去重＋續傳：逐圖 md5 檢查點 `working\_img_checkpoints\{hash}.json`；重跑跳過已完成、同圖只辨識一次。
- 撞每日上限：丟 `_QuotaStop` → 任務標 `paused`、檢查點保存；隔日重跑同任務自動接續。

### 重活交付與收成（分工）
- 設計原則：**不做中央派遣**；任一 PC 一鍵部署後獨立運作。
- Notebook：建流程、下任務、收成 KB。
- PC：執行重活（docx 大量圖片 OCR），循序、寫進度（`working\_task_progress\{tid}.json`）、跨日續傳。
- 收成：PC 產出 KB 條目 .md → notebook 抽驗 → `make_course_note.generate_note` 產課程筆記 .md＋.docx → 入 KB。
- **產品任務型別（L2/L3）**：`note`＝詳細課程筆記（`{stem} 課程筆記.md`＋.docx）；`summary`＝摘要報告（`{stem} 摘要.md`＋.docx，重點整理 3–8 點＋關鍵結論，摘要優先、需要時再補詳細）。兩者皆為**獨立可下派/重派任務**（worker 型別 `summary`/`note`，`source_md`＝任一既有逐字稿 md，輸出同目錄，skip-if-exists）；來源任務可帶 `auto_note`／`auto_summary`；`channel_watcher` 支援 `summary:` 設定；GUI 新增任務選單有「產出產品」勾選（摘要報告／詳細筆記，逐字稿恆產）；`file_processors.py` CLI 支援 `--auto-summary`/`--auto-note`。產製預算（Gemini）與課程筆記共用 `.note_quota.json`＋`MAX_NOTES_PER_RUN`。快取在 `working\_note_parts\summary\`。
- **摘要品質改版 v3（2026-10-13）**：原 prompt 限「400 字以內」且多段**直接串接**，導致標題重複、過度簡化、幾乎不提個股。改為**交易導向結構化摘要**：①個股／族群**逐檔**列一行（名稱：多空方向 — 依據／理由 — 關鍵價位或條件 — 風險）；②固定小節（大盤與行情觀點／個股與族群／操作策略與條件／關鍵數據與指標／關鍵結論，無內容者略過）；③篇幅**寧詳勿略**、具體數字與價位全保留；④**嚴禁臆測股票代號**（逐字稿未明講就只寫名稱）；⑤多段／多來源新增 `gemini_summary_merge()` **合併收斂**（去重、整併個股、標題不重複）。**關鍵陷阱（2026-10-13 實踩）：合併的觸發條件原本寫成「來源數 > 1」，但 `sections` 是「每支來源」一筆——單支逐字稿即使切 3 段也只算 1 筆，導致 merge 永不執行、輸出仍是多個重複小節。已改為「逐段累計」`all_parts`（每個 chunk 一筆快取，檔名 `{VER}-{src}-{seg}.md`），`len(all_parts) > 1` 才合併。** `SUMMARY_PROMPT_VER` 置於快取檔名，改 prompt 時遞增即自動讓舊快取失效。
- **摘要 prompt v4（2026-11-07）：依內容類型自選小節（`SUMMARY_PROMPT_VER="v4"`）**。v3 的 prompt 寫死「投資／交易課程」＋個股小節，遇到哲學／一般課程時模型只吐一個「關鍵結論」（實測 131 篇有 122 篇 < 600 字元、中位數 313，最短 226）。v4 改成先判斷類型：
  - **A 投資／交易** → 大盤與行情觀點／個股與族群／操作策略與條件／關鍵數據與指標／關鍵結論（原 v3 行為不變）
  - **B 其他主題**（哲學、思維、AI 工具、教學、自我成長…）→ 核心觀點／概念與定義／案例與例證／方法與步驟／關鍵結論，並要求**至少 5～8 條具體重點**
  - `gemini_summary_merge()` 同步改成「依草稿所用的組別」合併；B 組仍要求合併後保有 5～8 條（避免「去重到變空洞」）。
  - 實測同一支 18 分鐘哲學課：**327 → 1193 字元**，5 個小節、案例與四步驟都保留。
- **重生摘要工具 `regen_summaries.py`（2026-11-07）**：改 prompt 後**只重生指定範圍**，不必整庫重跑，也**不吃** `.note_quota.json`（明確指定＝使用者已決定，與 worker 的 note／summary 同原則）。
  ```powershell
  python -X utf8 regen_summaries.py --ledger-date 2026-11-07 --dry-run   # 收割帳本該日的那批
  python -X utf8 regen_summaries.py --ledger-date 2026-11-07
  python -X utf8 regen_summaries.py --video-id d_zRI9C58TQ,lYaZYnsIF9k
  python -X utf8 regen_summaries.py --stem "2025-05-11_社会撕扯感" --max 1
  python -X utf8 regen_summaries.py --all --dry-run      # 整庫（預設跳過「已是目前版本」的，避免重複燒額度）
  python -X utf8 regen_summaries.py --all --if-shorter-than 600   # 只補偏薄的（<600 字元；缺摘要也算）
  python -X utf8 regen_summaries.py --all --force        # 全部重做（含已標版本者）
  python -X utf8 regen_summaries.py --all --stamp-only --dry-run   # 只補版本標記（不呼叫 Gemini）
  python -X utf8 regen_summaries.py --all --stamp-only
  ```
  **`--stamp-only`（2026-11-07 新增）**：只補 `> 摘要版本：v4` 一行、**不動內容、不呼叫 Gemini**。
  用於「內容已是新版、但檔案是在加版本標記之前產生的」（PC1 有 74 篇、notebook 有 44 篇這種）。
  判斷是否為新版**只認 B 組小節**（核心觀點／概念與定義／案例與例證／方法與步驟 ≥2 個）——
  **不看 A 組**：v3 對非投資內容也會硬套「大盤／個股」小節，那正是要被重生的對象。
  真的整批都確定是新版才用 `--stamp-all`。它會同步重建 `.docx`（只多那一行）。
  **選取規則（2026-11-07 改版，勿改回看日期）**：~~用 `整理日期` 判斷「今天做過就跳過」~~ 會誤擋「當天凌晨用舊 prompt 產出的短摘要」（PC1 實際踩到 32 篇）。現在依序判斷：
  1. 摘要內有 `> 摘要版本：v4`（`generate_summary` 自 v4 起寫入）→ 已是目前 prompt，跳過。
  2. 沒有版本標記但「同一天產生且 ≥700 字元」→ 視為已是新版（v4 實測最短 819；v3 短版都 <600）。
  3. `--if-shorter-than N`：現有摘要 ≥ N 字元就跳過；缺摘要一定納入。
  4. `--force`：全部重做。
  產物直接覆寫 `{stem} 摘要.md/.docx`（檔名、H1 沿用 stem，不會產生重複條目）。**重生後要再跑一次 `fix_youtube_links.py --apply`**：新寫的摘要沒有 `> 原始影片：[YouTube](...)` 那行，補連結的動作是那支腳本做的（收割排程本來就會跑，手動重生時要自己補）。2026-11-11 起 `generate_summary` 從出生就帶該行（md＋docx 同時有連結），這步變成保險而非必要。
  **2026-11-07 全庫完成（勿再重跑）**：最終狀態 `摘要 131｜v4 標記 131｜<600 4（皆為 1 分鐘 Shorts，426～549 字）｜中位數 1200`，
  0 失敗、小節重複 0、摘要都含 `> 原始影片：[YouTube](...)`。三段實跑：
  ① notebook 本批 44 支 308 → 1214 字元（5.3 分鐘）；
  ② PC1 全庫 74 支 + 32 支（2.2 分鐘）+ 1 支誤分類重生（637 → 1388）；
  ③ notebook 獨有 29 支 384 → 1272 字元（2.9 分鐘）。
  **v4 的已知誤判（1/106）**：純方法論內容（例：「問題意識的五個構件」）可能被判成 A 投資類，
  只吐「操作策略與條件／關鍵結論」兩節且偏短。重生一次通常會修正；別為單篇反覆重跑。
- 收成報告：`harvest_report.py` 產「任務總覽＋失敗清單＋KB 待補課程筆記清單」（排除 `知識庫\金融交易` 老師語料；`--kb-only` 只看待補；輸出 `working\harvest_report_YYYY-MM-DD.md`）。
- 批量回補：`backfill_products.py` 掃 KB 待補逐字稿（排除 `金融交易` 語料）產摘要/筆記，**可複選**（`--summary`/`--note`，預設兩者）、`--subtree` 限子目錄、`--dry-run` 預覽；與 channel_watcher 共用 `.note_quota.json` 每日 20 筆配額，達上限即停、隔日重跑續補，skip-if-exists。**`--no-quota`（2026-11-11）：使用者明確下令的一次性全量補做不吃每日配額**（同 regen_summaries 原則——配額只為節流「沒人看著」的自動路徑；11-11 用此旗標一次補 131 筆）。同日 KB_EXCLUDE 擴充：`_harvest_overwritten`／`_harvest_conflicts`／`_video_links` 等內部目錄也排除（曾把收割覆蓋備份掃進待補清單、產生重複產品）。**`--dry-run` 絕不扣配額**（陷阱：`produce()` 曾把 `quota_take()` 放在 `dry_run` 判斷之前，預覽一次偷扣 12 筆配額，2026-10-13 修正）。**每次配額消耗記錄於 `knowledge-base\.note_quota_log.tsv`（時間／累計／來源），供查核「配額何時、被誰用掉」**（backfill 與 channel_watcher 共用）。**陷阱（2026-10-13 實踩）：JSON 設定檔（如 `.note_quota.json`）絕不可用 PowerShell `Set-Content -Encoding UTF8` 產生——PS 5.1 會加 UTF-8 BOM，`json.loads` 遇 BOM 抛錯→被 try/except 吞掉→配額恆讀 0 且 `quota_take()` 不再累加。改法：①程式讀取一律 `encoding="utf-8-sig"` 容錯；②手動改檔用 `[System.IO.File]::WriteAllText(path, text, (New-Object System.Text.UTF8Encoding($false)))` 寫無 BOM，或交給程式寫（`write_text(..., encoding="utf-8")`）。**GUI 亦有「◈ 產品回補」對話視窗（任務頁按鈕）：選範圍（全部知識庫／任一子目錄）→ 列出待補清單（含缺摘要/缺筆記標記）→ 勾選產品（摘要報告／詳細筆記，複選）→ 「回補選取（可多選）」或「批量回補全部」（背景執行、日誌區即時顯示、當日配額用完即停）。**長時任務 UI 必備回饋**：按下立即 disable 執行鈕＋日誌「▶ 開始」＋狀態列「執行中…（x/N）」＋逐項「⏳／✓」，完成才 re-enable；避免使用者因無回饋而連點重複下命令（重複下命令的代價：重複扣 Gemini 配額）。**`generate_note`/`generate_summary` 為分段呼叫 Gemini，單筆需數分鐘**，故回饋（進行中狀態）是必要而非加分。**課程筆記（L2）與摘要不同**：其 prompt 本就要求「寧可詳盡、不要精簡」且不限字數，故無摘要那種過度簡化的問題；但筆記同樣是「多 chunk 直接串接、無合併步驟」，長逐字稿在不同 chunk 交界處**可能出現重複標題或主題微幅重疊**（內容不漏，僅結構重複）——若日後要求更高，可為筆記加類似的合併/接續步驟。**陷阱（2026-10-13 實踩）：GUI 是長駐程序，改完 `task_manager_gui.py` 後既有視窗仍跑舊碼，必須關閉重開才會載入新功能（當時舊視窗無回饋，使用者以為沒產出，其實成品數分鐘後才落地）。** 另 `backfill_products.py` 支援單檔回補：`--file <相對路徑子字串>`。
- **陷阱（2026-10-12 實踩）：Gemini 續傳快取 `_parts_{title}` 原寫在 out_dir（＝KB 目錄）→ 汙染知識庫。修正：一律放 `working\_note_parts\`（`course\`＝make_course_note、`dir\`＝make_dir_notes），**任何快取都不可寫進 out_dir/KB**。既有 117 個已移至 `working\_note_parts_backup\`（保留相對路徑）。

### 實例：選擇權實驗室--外資期貨成本的計算方法.docx
- 1246 張 JPEG、228MB、1239 張唯一（去重效益小）。
- 舊流程 KB md（60KB）只留段落文字，圖全成空白行。
- 新流程 30 張樣本 → 23.5K 字（`working\_samples\..._sample30.md`），品質良好（籌碼表/K線/履約價表數字完整）。
- 全檔外推約 1MB md、約 75 分 API，受 500/日限制跨約 3 天；**待其他 PC 備便後再交付執行**。

## 音訊快取與轉錄品質防護（2026-11-02 事故）

### 事故
任務 1913 對 380.7MB 舊／不完整檔案壓出 13.3MB 的靜音 mp3（`mean_volume -91 dB`），任務 1918 因檔名相同直接重用該快取，導致 110 分鐘的股市課程被 Whisper 轉成日文與 AI 工具幻覺，KB 逐字稿、課程筆記、摘要與燒錄字幕全部錯誤。

### 已修（勿改回）
1. `worker.compress_video` 加入快取驗證：sidecar（`{stem}.mp3.json`）來源 size 不符、來源比快取新、檔案 <64KB、平均音量 < -60 dB、長度差 >2%，任一項即重建；先寫 `.part.mp3` 再 `os.replace`，避免中斷留下半成品。
2. `run_pipeline.py` 轉錄前 `guard_audio()`（靜音直接中止）、轉錄後 `guard_transcript()`（日文假名 >2% 或「ご視聴ありがとうございました」≥3 次即判定失敗，不寫入 KB）。
3. `transcribe_groq.py` 預設 prompt 改為中性（不再硬塞 AI 工具名詞，避免股市內容被帶偏）。
4. `run_pipeline.py --skip-cut` 不再把音訊複製成「剪輯後.mp4」，改輸出「音訊.mp3」；worker 會清除舊的誤命名檔。

### 重做流程（本次 1913–1919）
原始影片 → Groq `large-v3-turbo`（金融 prompt、`--chunk-min 12`）→ `resegment.py` → `apply_vocab.py` → `validate_srt.py` → `srt_to_txt.py` → 重建 KB 逐字稿 md → 刪除舊筆記／摘要 `.md`/`.docx` 與 `working/_note_parts/{course,summary}/<title>` 快取 → 重產 → 覆寫 output 字幕 → 重燒 `..._字幕.mp4`。

### 切記
重產筆記／摘要前必須刪除同名 `.md`/`.docx` 與 `_note_parts` 快取，否則 worker 會 skip-if-exists，看起來「跑成功」但其實還是舊內容。

## run_pipeline 收尾崩潰與重試重複轉錄（2026-11-04）

> 完整處理記錄（時間軸、額度分析、驗收清單）：
> `docs/incidents/2026-11-04_任務1921-1923_處理記錄.md`

### 事故
任務 1921／1923（同一支 XQ 直播）全部步驟都成功、output 也已有 `字幕.srt`／`音訊.mp3`／`metadata.md`，
卻在最後一行 `print(f"  影片：{final_video.name}")` 拋 `UnboundLocalError: final_video`，
worker 判定 pipeline 失敗 → 自動重試 3 次（每次重跑轉錄）→ 永久失敗，且沒收成 KB／沒產筆記摘要。

### 原因
`run_pipeline.py` 的 Step 8 分兩種輸出：音訊（worker `--skip-cut`，`src_video` 是 mp3 → `音訊.mp3`）與影片（`剪輯後.mp4`）。
音訊分支只設 `final_audio`，但結尾固定印 `final_video.name` → 只有 worker 的音訊路徑會炸，手動跑影片路徑不會。

### 已修（勿改回）
1. Step 8 統一設 `final_media`（音訊或影片）＋`media_label`，結尾與 `kb_query` 提示都改用 `final_media`。
2. 新增 `run_pipeline.py --resume`：`corrected.srt` 比來源音訊新時，跳過 Step 2–4（不重複送 Whisper），
   仍跑 Step 5 驗證、Step 6 純文字、封面與輸出。`worker.run_pipeline()` 一律加 `--resume`，
   失敗重試／重排任務不會再把 2 小時音訊重轉一次（來源重新壓縮後 mtime 較新 → 自動失效重跑）。
3. GUI「新增任務 → 影片」遇到同路徑 **failed** 任務時，改問「直接把該任務重排（沿用既有字幕）嗎？」，
   不再默默建立重複任務（本次 1921/1923 就是失敗後重建產生的；1918/1919 也是同樣的重複對）。
   **GUI 是長駐程序，改完要關閉重開。**

## YouTube 下載全部 403：缺少 JS runtime（2026-11-06）

> 完整處理記錄：`workspace-bundle/HANDOFF-3MACHINE-DEPLOY.md` 的「YouTube 下載全滅」小節

### 事故
PC1 上 66 支 YouTube 任務連續失敗，每支只花 **14 秒**，`last_error` 全部是同一句
`下載或轉錄失敗（無字幕且 Pipeline 未產出）`。但同一批影片在 notebook 上完全正常。

### 原因
PC1 **沒有任何 JS runtime**（deno／node／bun），而 `yt-dlp` 從 2026 年起需要用 JS runtime 解
YouTube 的簽章挑戰。症狀很有欺騙性：

| 動作 | 缺 deno 時 |
|---|---|
| 抓 metadata／`--simulate`／`-F` 列格式 | **正常**（不用解 JS） |
| 真正下載影片資料 | **`HTTP Error 403: Forbidden`**，1~2 秒就死 |

所以「metadata 抓得到」**不能**證明「抓得到影片」。notebook 正常是因為有 `deno 2.9.7`
（`yt-dlp -v` 會印 `[debug] JS runtimes: deno-2.9.7`）。

### 已修（勿改回）
1. 新機／重裝必裝 deno：`winget install --id DenoLand.Deno -e --accept-source-agreements --accept-package-agreements`
   （裝完 PATH 要生效；GUI 需關閉重開）。
2. `smoke_test.py` 新增 `yt-dlp`、`JS runtime` 兩項檢查（23 → **25 項**），缺 deno 直接紅字。
3. `channel_watcher.ensure_js_runtime()`：找不到就只警告一次，並把 `~/.deno/bin`、WinGet Links
   自動補進 PATH（GUI 在裝 deno 前就開著也能自救）。
4. 錯誤訊息不再收斂：`process_youtube_video` 會寫
   `…：下載影片 失敗（缺少 JS runtime（deno／node），yt-dlp 被 YouTube 403 擋下）｜ERROR: …`，
   `yt_fail_hint()` 另可辨識 bot check／格式不存在／影片不可用／429／逾時。
5. **直式 Shorts 只抓到 360p（同批修掉）**：格式字串原本是 `height<=1080`，但直式 1080x1920
   的 height 是 1920 → 1080p 被自己的條件排除，落到 `best[ext=mp4]`＝360p（9.7 MB 而非 39 MB），
   燒出來的字幕會看不清楚。已改 `width<=1920 AND height<=1920`（橫豎都取長邊 ≤1080p），
   720 preset 同理改 `1280`。`[res<=1080]` 這種篩選器**不存在**，會直接 `Requested format is not available`。
6. `run_pipeline.py` 的 `sys.stdout = io.TextIOWrapper(sys.stdout.buffer, …)` 加了防護：
   `sys.stdout` 為 `None`（pythonw 無主控台）時不再一啟動就 AttributeError。

### 診斷工具
`diag_youtube_fail.py`（唯讀，可任意機器跑）：

```powershell
python -X utf8 diag_youtube_fail.py                        # 環境＋任務統計＋失敗分類
python -X utf8 diag_youtube_fail.py --download-probe 2 --with-pipeline
                                                          # 真的下載 2 支（--with-pipeline 順便跑 Pipeline）
python -X utf8 diag_youtube_fail.py --download-probe 2 --ids <vid1>,<vid2>
```

報告寫在 `working\diag_youtube_*.txt`。判讀：下載失敗就看 stderr；下載成功而 Pipeline rc≠0 就是管線問題。

### 切記
- **deno 狀態（2026-11-09 更新）**：PC1（2.9.8）、PC2（2.9.8，`smoke_test` JS runtime 已綠）、
  notebook 都有；**只剩 PC3 未確認**（PC3 也還沒遷到 `D:\AI-Agent-Workspace`）。
  新機一律由 `deploy.ps1`／`external_tools.ps1` 安裝，缺它會重演「66 支全滅」。
- 重排失敗任務：`python worker.py --retry-failed`；先跑 5~10 筆確認 console 無 traceback 再整批放著跑。
- **任務狀態是「雙寫」，而且 shared 才是唯一來源**（2026-11-06 實踩，修於 `58921bc`）：
  - `shared\tasks\task_{tid}.json` = worker 真正讀的佇列；`task_status.json` 只是給 GUI 看的 mirror
  - `scheduler.sync_shared_to_local()` 會用 shared 的狀態**覆寫** mirror，所以只改 mirror 會被蓋回去
  - 症狀：GUI 顯示一堆 pending，worker 卻一直印「沒有任務需要處理」
  - `worker.py --retry-failed` 現在兩邊都改（`task_info.status`＋top-level `status`、清 `last_error`）；
    若某筆只存在 mirror、shared 沒有檔案，會印 ⚠ 警告（那種任務 worker 永遠撿不到，要重建）
  - 同理，任何「手動改任務狀態」的動作都不能只改 `task_status.json`

## YouTube 私人／會員專屬影片：cookies.txt（2026-11-06）

### 症狀
一次播放清單展開建了 17 筆任務（task_192–208），**每支 14 秒就失敗**，
`last_error` 全部是 `下載影片 失敗（影片不可用（私人／已刪除／地區限制））`。

### 判別（30 秒，別猜）
```powershell
yt-dlp --simulate --no-warnings "https://www.youtube.com/watch?v=<VIDEO_ID>"
```
- 回 `ERROR: [youtube] <id>: Private video` ⇒ **影片本身不公開**，與 deno／403／格式全無關。
- **換另一台機器（notebook）再測一次**：兩台都 Private 就是伺服器端，不是 PC 的問題。
  2026-11-06 實測 17/17 兩台都 Private。
- 若一台 Private、另一台正常 ⇒ 才是本機 cookies／地區設定問題。

### 已加的支援（勿改回「有檔案才生效」的寫法）
- `channel_watcher.COOKIES_FILE = <專案根>\cookies.txt`；`yt_cookies_args()` 有檔案才回
  `["--cookies", 路徑]`，沒有就回 `[]`（指令完全不變）。
- 已套用到：`get_video_date`／`get_video_title`／`expand_youtube_entries`／`fetch_playlist_entries`
  （`cookiefile`）／`download_yt_sub`／`download_yt_video`。
- `yt_fail_hint()` 現在把 **私人／會員專屬／年齡限制** 分成三種說法（以前全部叫「影片不可用」）。
- 錯誤尾巴會**去掉 URL** 再截 240 字（舊版會出現「｜ttps://github.com/yt-dlp/...」這種被切壞的訊息）。
- `expand` 的 log 改成**印完整網址**（以前 `u[:60]` 會把 list id 切到一半，害人以為是別的清單）。

### 取得 cookies
- 瀏覽器（已登入 YouTube）安裝擴充 **Get cookies.txt LOCALLY** → 匯出 `youtube.com` →
  存成 `D:\AI-Agent-Workspace\cookies.txt`（Netscape 格式）。
- **不要**用 `--cookies-from-browser`：Edge 的 cookie DB 會被執行中的程序鎖住
  （`Could not copy Chrome cookie database`）；Chrome 有 App-Bound Encryption（`Failed to decrypt with DPAPI`）。
- 安全：**cookies.txt 等同帳號密碼**（`.gitignore` 已排除 `cookies.txt`、`*.cookies.txt`），不要貼進對話、
  不要放進 KB／outbox、處理完可刪。
- 限制：對方設成私人或已刪除 → **cookies 也救不回來**；會員專屬 → 該帳號必須真的有訂閱。

### 不要做
- ❌ 明知 Private 還一直 `--retry-failed`（每支燒 14 秒＋把失敗統計弄髒）；先確認能否存取，不行就用
  `python -X utf8 worker.py --cancel-failed` 標成 `cancelled`（GUI 顯示「已放棄」，保留 `last_error` 供查）。
  之後若拿到 cookies 想復活：`python -X utf8 worker.py --retry-failed --retry-cancelled`。
- ❌ 把 `cookies.txt` commit／放進 `shared\`（等於把自己的 YouTube 帳號送給每台機器）。


## 知識庫「影片在哪一台」：單一權威 `video_links.py`（2026-11-12 定案）

**為什麼要有這支**：以前影片行有 4 種寫法（channel_watcher 的 `- 本機影片：`、
run_pipeline＋scheduler 的 `## 影片` 裸路徑、publish 改寫的 UNC 行、舊混搭），
補救腳本又只認其中一種 → 新條目必然漏掉、有的點得開有的要猜。現在**只有一個出口**：

| 時機 | 呼叫點 | 做什麼 |
|---|---|---|
| 誕生 | `channel_watcher.create_kb_entry()` | 寫完 md 後 `video_links.normalize_file()` |
| 收成 | `scheduler.harvest()` | 寫完 md 後 `normalize_file()` |
| 燒字幕 | `worker.process_subtitle_task()` | 燒完呼叫 `video_links.normalize_by_video()`（補「燒字幕影片」行） |
| 產品 | `worker.process_note_task/process_summary_task` | 產完 `.md` 後 `normalize_file()`（補 `> 影片位置：`） |
| 打包 | `publish_outbox.rewrite_producer_paths()` | 改用 `video_links.pack_text()`（含 `## 影片`、`> 影片位置：`、補燒字幕行） |
| 收割 | `harvest_daily.bat` | 收完跑 `python -X utf8 video_links.py` |
| 補救 | `fix_video_links.py` | **已是 shim**，直接轉呼叫 `video_links.main()` |

**標準行**（本機與遠端都長一樣，只有機器名與路徑不同）：

```
- 本機影片（在 notebook）：[▶ 點播](file:///…/_video_links/<id>_video.lnk)｜D:\XQ直播_Videos\…
- 燒字幕影片（在 PC2）：[▶ 點播](file:///…/_video_links/<id>_burned.lnk)｜\\100.113.234.81\YouTube_Videos\…
```

- **機器判定順序（2026-11-21 修正，勿改回）**：
  ① **收割來源機 hint（`working/harvest_ledger.json` 的 machine，或行內可信標記）優先**；
  ② UNC → `config.TAILSCALE_IPS` 反查；
  ③ 沒有可靠 hint 時，本機存在的絕對路徑 → 本機；
  ④ 再不行才探測各機 SMB 分享；仍未知 → `（在 未確認）`＋保留原路徑（**不猜**），
  並列進 `working\video_links_report.txt`。
  **關鍵陷阱**：notebook 上常有「已轉存到 PC1/PC2、準備砍掉」的本機影片副本，
  若讓 `os.path.exists()` 排在 hint 前，會把收割條目誤標 notebook（還建立指向待砍副本的 .lnk）。
  notebook 自己執行的任務不出現在 harvest ledger → hint 為空 → 仍正確標 notebook（不受影響）。
  `line_hint` 也要 `hint or parse_mach_tag(...)`（ledger 優先），避免行內舊錯誤標記蓋掉來源機。
- **備份／內部目錄一律不處理**：`_harvest_overwritten`、`_harvest_conflicts`、
  `_archive_no_transcript`、`_video_links`、任何 `backup_*`。使用者明確要求「備份檔的知識庫不要再處理」。
- **冪等**：第二次跑應顯示「需改寫 0」；`.lnk` 目標沒變就不重建（`_video_links\_targets.json` 對時，
  產出機換 tailnet IP 會自動換新）。
- **「燒字幕影片」行會主動補（2026-11-13，勿改回只改寫）**：`type=video` 是
  `scheduler.harvest()` 先建條目、之後才另建 `subtitle` 任務燒 `_字幕.mp4`，建條目當下
  根本沒有那個檔 → 舊版只「改寫既有行」，所以 PC1／PC2 的條目幾乎全缺這行。
  現在 `normalize_text()` 遇到「本機影片」行（含 `## 影片` 裸路徑）時，條目還沒有那行就主動補；
  `pack_text()` 打包副本同步補；`worker` 燒完再呼叫 `normalize_by_video(video_path, burned_path=...)`
  回頭補已收成的條目（燒字幕輸出可能在 `output_dir`，所以用 `burned_map` 明確對照，不靠同層猜）。
  **2026-11-21 修正（勿改回）**：`burned_of()` 新增 `allow_remote`，只在「該條目 ledger hint 是遠端
  來源機（從 PC1/PC2 收割）」時才容許燒字幕檔不在本機（本機沒有是常態，在來源機上）；
  本機／歷史條目仍要求本機真的存在才補，避免補出點不開的路徑（`allow_remote` 全開曾誤改 2127 篇）。
  燒字幕沿用原影片同一台來源機。完整處理記錄：`docs/incidents/2026-11-21_PC2收割影片歸屬誤判_處理記錄.md`。
- **PC1／PC2 換版後要各跑一次**（notebook 對它們的分享是唯讀，無法遠端代跑）：
  `git pull` → `python -X utf8 video_links.py --dry-run` → `python -X utf8 video_links.py` → `--verify`。
- `.lnk` 命名沿用舊規則（`<video_id>_video/_burned.lnk`；無 id 用 `sha1(目標)[:12]`），
  同名不同目標會補 `sha1[:6]` 消歧；一次 PowerShell 只建 300 個（避免逾時）。
- **`.lnk` 產生器是 `IShellLinkW`（C# `Add-Type`），不可改回 `WScript.Shell`（2026-11-12 實踩）**：
  `WScript.Shell.TargetPath` 只吃系統 ANSI 碼頁（本機 Big5/cp950），PC1 收割的**簡體字檔名**
  （`恶`U+6076、`学`U+5B66、`众`U+4F17）會丟 `E_INVALIDARG`，**卻仍留下 80 bytes 空殼 `.lnk`**
  而且不報錯（第一版因此產生 205 個點不開的捷徑）。另外 `IPersistFile::Save` **只吃絕對路徑**，
  給相對路徑一律 `E_INVALIDARG`（`SetPath` 反而正常，極易誤判）→ Python 端 `make_shortcuts()`
  與 C# 端 `Path.GetFullPath()` 兩邊都要絕對化。
  - 空殼判定：`lnk_ok()`＝存在且 `size >= 200`（正常 300~2300 bytes）。`_write_links()` 用它決定重建，
    所以空殼會自動被重寫。
  - `python -X utf8 video_links.py --verify`：回讀全部 `.lnk` 與 `_targets.json` 比對
    （`\..\` 會正規化，用 `ntpath.normpath`），有空殼／缺檔／不符就 `rc=1`。**改 `.lnk` 相關程式後必跑**。
  - 副作用：`WScript` 會把 Big5「同碼不同字」換掉（`•`U+2022 → `‧`U+2027，cp950 都是 `A150`），
    7 個舊捷徑因此指向不存在的檔名；`--force` 全部重建已歸零。
  - `setup_video_shares.ps1` **必須存 UTF-8 with BOM**：PS 5.1 讀無 BOM 的 `.ps1` 會用 cp950 解碼，
    內文中文路徑（`D:\!!!!!理周學院老師`）直接變亂碼。
- **PC 端要開唯讀影片分享**，notebook 才點得開：在影片所在機器以管理員跑
  `powershell -ExecutionPolicy Bypass -File setup_video_shares.ps1`（先 `-DryRun` 看）。
  沒開分享的條目仍會標機器名＋原路徑（誠實），列在報告的「no-share」區。
  2026-11-12 現況：PC1 的 `YouTube_Videos`、`CMoney_直播` 已開（使用者手動建立），
  notebook `Test-Path \\100.84.223.110\YouTube_Videos` = True；no-share 已歸零。
- **未確認的 784 筆是歷史資料本質限制**（`H:\…` 611 筆、`D:\!!!!!理周學院老師` 部分已刪、
  `C:\Users\…\4K Video Downloader` 等），全部確認過「路徑真的不存在」，不是程式漏判。
- **完整處理記錄（根因矩陣、實作、驗收、排錯）：`docs/incidents/2026-11-12_影片位置單一權威_處理記錄.md`**

## 跨機收割（Step 7）落地與陷阱（2026-11-06）

### 架構（單向）
```
PC1/PC2/PC3  KB → publish_outbox.py → shared\<machine>\outbox\<tid>\manifest.json（最後寫）
notebook     harvest_pc.py ← UNC 唯讀 pull ← 同上 → knowledge-base\<kb_subdir>\
```
PC 永不寫 notebook 的 KB；notebook 只讀 PC。設計稿：`workspace-bundle/STEP7-HARVEST-DESIGN.md`。

### 每日排程（已上線）
| 機器 | 時間 | 工作 | 腳本 | 日誌 |
|---|---|---|---|---|
| PC1／PC3 | 22:50 | `PublishOutboxDaily` | `publish_daily.bat` | `logs\publish_outbox.log` |
| PC2（現行掃描機） | 22:30 | `ChannelWatcherDaily` | `channel_then_publish.bat`（掃完才打包） | `logs\channel_watcher.log` |
| notebook | **23:10 起每 30 分（到 01:10）＋05:00 補收** | `HarvestPCDaily` | `harvest_daily.bat` | `logs\harvest_pc.log` |

- 順序刻意錯開：PC 先打包，notebook 再來收（收割器只認 `manifest.json`，沒寫完就跳過，早收也安全）。
- **為何一晚收五次＋清晨補收一次（2026-11-09／11-20）**：22:30 那輪要下載＋轉錄＋燒字幕＋
  產筆記／直播報告，一支 2 小時直播光是燒字幕就可能 1–2 小時，包進 NAS 的時間無法預測。
  23:10／23:40／00:10／00:40／01:10 各收一次，收割冪等、每次幾秒（`fix_youtube_links` 約 0.4 秒），
  收過就 `帳本相符` 直接跳過。`01:30` 的備份刻意排在最後一次收割之後。
  **2026-11-20 再加 05:00 補收**：凌晨才包進 NAS／01:10 之後才完成的產出不必空等到隔晚 23:10；
  05:00 仍在 01:30 備份之後，不影響備份的一致性。改時程要同步改
  `workspace-bundle/infra/setup/deploy.ps1` 的 `HarvestPCDaily.Ats`（單一來源），
  再用 `deploy.ps1 -Machine notebook -SkipSetup -RegisterTasks -Tasks HarvestPCDaily` 註冊。
- `harvest_daily.bat` 收完會接著跑 `fix_youtube_links.py --apply`（冪等），所以連結格式不會退回去。
- **`.bat` 一定要 CRLF（2026-11-13 事故，勿改回 LF）**：`harvest_daily.bat` 曾以 **LF-only**
  進 repo，`cmd.exe` 解析失敗 → `HarvestPCDaily` 每晚回 **255**、`logs\harvest_pc.log` 完全不成長，
  PC1 已打包好的 `outbox\348`（凡人修仙）整晚沒進 notebook。已加 `.gitattributes`
  （`*.bat`／`*.cmd` = `text eol=crlf`）並把全部 `.bat` 轉 CRLF。
  症狀是「排程 rc=255、日誌停住」，手動雙擊卻可能正常 → 別誤判成網路問題。
  驗收：每支 `.bat` 的 `CRLF == LF`；`cmd /c harvest_daily.bat` 回 0。
- 兩支 .bat 都可手動執行（雙擊或在專案根目錄跑）。
- **打包的「靜止保護」只在有 worker 在跑時才生效（2026-11-09 改）**：
  `publish_outbox.worker_active()` 會看 `working\_worker_<machine>.lock` 的 PID 是否還活著；
  沒有 worker 就立刻打包。原本一律等 120 秒，導致「掃描剛寫完的那一支」當晚一定被跳過、
  要隔天才進 notebook。

### 手動備份自動補跑（2026-12-24）

使用者兩份側錄資料的備份：`N:\manual\台指期訊號分析\`（來源 notebook `D:\!!AI agent 工作指南\...\台指期訊號分析`，N-13）與
`N:\manual\XQ_PC1\`（來源 PC1 `H:\XQ`，N-14）。以前是「叫一聲才跑 robocopy」；斷線／重開後就得再叫一次。
現在由 **`ManualBackupAuto`** 排程（notebook；**每 30 分鐘＋登入時**）跑 `manual_backup_auto.py`：

- 自動偵測來源與 `backup\manual\` 差額（不依賴 `N:` 磁碟：腳本直接試 `\\192.168.1.121\backup\manual` → 不通改 `\\100.65.113.20\backup\manual`）
- 有差額 → `robocopy /E /J /COPY:DAT /DCOPY:T`（**不加 `/MIR`**，不刪 NAS）→ 驗證清單／大小／mtime → 這次新增檔算 SHA256
- 來源離線（PC1 關機）或 NAS 不通 → 只寫 log（`logs\manual_backup_auto.log`）、結束碼 0，**下一輪自動重試**
- 沒差額 → 幾秒結束；同時間只允許一個 instance（`working\_manual_backup_auto.lock`）
- **無視窗（2026-12-24 使用者要求，勿改回 python.exe）**：排程用 `pythonw.exe`
  （`deploy.ps1` `Windowless=$true`）＋ robocopy 子行程 `CREATE_NO_WINDOW`；
  每 30 分觸發也不會有黑視窗干擾螢幕側錄。`log()` 要容忍 `sys.stdout is None`（pythonw／pythonw 下 print 不能炸）
- 排程定義在 `deploy.ps1`（`Only=@("notebook")`、`Kind="interval"` 30 分、`AtLogon=$true`），
  `deploy.ps1 -Machine notebook -SkipSetup -RegisterTasks -Tasks ManualBackupAuto` 可重建
- 手動跑：`python -X utf8 manual_backup_auto.py`（`--dry-run`、`--only pc1_xq|nbtf`、`--full-hash`）
- ⚠️ 前提：notebook 要**開機且已登入**、Tailscale 起來；PC1 分享 `XQ` 唯讀給 `harvest`（見 N-14）

### SMB：`Everyone` 不等於「匿名可讀」（最容易誤判）
- 症狀：`net view \\<ip>` → **系統發生 5 錯誤（存取被拒）**、`Test-Path` 一律 False，但 ping／445 都正常。
- 原因：`Everyone` 只涵蓋「已在該機通過驗證」的帳號；notebook 帶自己的帳號過去，PC1 不認識 → 拒絕。
- 正解（PC1 提權一次）：
  ```powershell
  New-SmbShare -Name "AI-Agent-Workspace" -Path "D:\AI-Agent-Workspace" -ReadAccess "Everyone"
  icacls "D:\AI-Agent-Workspace" /grant "*S-1-1-0:(OI)(CI)(RX)" /T /C /Q
  $pw = ConvertTo-SecureString "<密碼>" -AsPlainText -Force
  New-LocalUser -Name "harvest" -Password $pw -PasswordNeverExpires -UserMayNotChangePassword
  ```
- notebook 端存認證（**用 hostname，不是代號**）：
  ```powershell
  net use \\100.84.223.110\AI-Agent-Workspace /user:DESKTOP-NDLV9LI\harvest /persistent:yes
  ```
  `/persistent:yes` 是排程能用的前提；重開機後仍要能連。
  **但實測（2026-11-06）`/persistent:yes` 對 UNC 不保證持久**：某次之後 `net use` 列表空白、
  `cmdkey /list` 也查不到任何 100.84 項目 → 收割全部 `WinError 1326`（排程會記 offline，看起來「沒事」）。
  可靠的存法是 Credential Manager：
  ```powershell
  cmdkey /add:100.84.223.110 /user:DESKTOP-NDLV9LI\harvest /pass:"<密碼>"
  Test-Path \\100.84.223.110\AI-Agent-Workspace\shared\pc1\outbox   # 應 True
  ```
  `cmdkey` 存的認證重開機、重新登入都會留著；`net use` 可以不用下。
- 只給 `ReadAccess`／`RX`，**不要** `Change` 或 `Full`。NOTES：少了 `icacls` 會出現「分享看起來對、複製卻錯誤 5」。

### 收割器行為（2026-11-06 改版，勿改回）
1. **`video_id` 由產出端回填**：`note`／`summary` 任務多半沒有 `video_id`，`publish_outbox.py`
   會從 `<stem>.link.txt`（其次逐字稿前 40 行）抓 id 寫進 manifest；抓不到就留空。
   PC1 第一次打包 39/58 包是空的，重打包後 58/58 有值。
2. **同支影片 → 逐檔補齊，不整包跳過**：`video_id` 已在本機 KB 且 `stem` 相同時，
   缺的檔補進來、已存在的**不覆蓋**（內容不同 = 保留 notebook 正本並記錄）；
   `stem` 不同（日期前綴不同）才記 `skipped_exists`，避免產生重複條目。
   舊行為（看到 video_id 就整包 skip）會讓「已有逐字稿、只缺摘要」永遠補不進來。
3. **`WinError 1326` 要 try/except**：跨機 UNC 在「沒有認證」時 `Path.is_dir()` 會**拋例外**
   （不是回 False），排程跑會讓整批中斷。已修：該台記 `offline`、繼續下一台。
4. **「包數」≠「任務數」**：`publish_outbox.py` 以 **stem／video_id** 為 key、指紋變了就原地重包，
   包目錄沿用**最早**那個任務的 `task_id`。實例（2026-11-06）：note #96 的成品併進
   `outbox\54`（同一支影片的 youtube 任務），所以補 7 篇筆記後**只多 6 個目錄**、
   完整包 58→**64**（不是 65）。manifest 的 `created_at` 換新**不算衝突**，收割端只看檔案。
5. 帳本：`working\harvest_ledger.json`（notebook）、`working\_outbox_published.json`（產出機）。
   重跑應全部 `skipped_same`，這是驗收冪等的標準動作。
6. **收割只帶文字，影片不上 notebook（2026-11-09 定案；2026-11-10 點播改 .lnk 捷徑）**：
   影片檔**永遠留在產出機**的 `D:\YouTube_Videos`——**不複製 mp4**（使用者明確要求省硬碟）。
   打包副本的影片行由 `rewrite_producer_paths()`（內部呼叫 `video_links.pack_text()`）
   改寫成「（在 PCX）＋UNC」；notebook 收割後 `harvest_daily.bat` 會接著跑
   `python -X utf8 video_links.py` 把連結換成 `_video_links\*.lnk` 捷徑
   （細節見「知識庫『影片在哪一台』：單一權威 video_links.py」）。沒開分享時點播連結開不了，條目仍有 YouTube
   連結可看；`kb_query.py --open` 對 PC 產出的條目不適用（本機沒有影片檔），改點條目內捷徑連結。

### `--replace`：讓產出機版本覆蓋本機同名檔（2026-11-07）
預設「同家族同名不同內容 → 保留 notebook 正本」，所以 **prompt 改版後在 PC 重生的摘要送到 notebook 只會 `skipped_same`，整趟白跑**。要用時明確指定：

```powershell
python -X utf8 harvest_pc.py --machine pc1 --dry-run --replace " 摘要.md" --replace " 摘要.docx"
python -X utf8 harvest_pc.py --machine pc1 --replace " 摘要.md" --replace " 摘要.docx"
```

- 命中 `--replace` 的檔才覆蓋；**覆蓋前舊檔備份到 `knowledge-base\_harvest_overwritten\<machine>\<tid>\<時間>\`**（不會無聲消失）。
- **「不縮水」保護（預設開）**：新檔比本機小就**保留本機**並記進 `kept`（訊息 `⚠ 保留本機較完整版本`）。
  `.docx` 等附屬檔只有對應 `.md` 真的被換才跟著換。要硬蓋（明知道新版較短）才加 `--replace-force`。
- 覆蓋成功後 ledger 會更新成新檔 sha256，重跑即 `skipped_same`。

### 驗收（每次改動後跑）
```powershell
python -X utf8 harvest_pc.py --machine pc1 --dry-run   # 期望全 [DRY]、0 conflict
python -X utf8 harvest_pc.py --machine pc1             # 首次 harvested N
python -X utf8 harvest_pc.py --machine pc1             # 再跑 skipped_same N（冪等）
```
`knowledge-base\_harvest_conflicts\<machine>\<tid>\` 出現東西就代表人要看，**不要**直接刪。

### 不要做的事
- ❌ 為了省事把 PC1 的 KB 整份複製到 notebook（只會兩邊分歧）
- ❌ 給分享寫入權限，或讓 PC1 寫 notebook 的 KB
- ❌ 手動刪 outbox／帳本讓「看起來重收一次」（會失去冪等保證）
- ❌ 用 `net use` 的 `pc1` 當使用者名稱（`pc1` 只是代號，實際是 `DESKTOP-NDLV9LI`）

### NAS（DS718+，**2026-11-08 實測已上線** `192.168.1.121`）

- **先讀兩份**：`workspace-bundle/NAS-WHITEPAPER.md`（現況／登記表／紅線／opencode 評估）與
  `workspace-bundle/NAS-PREP.md`（S0~S3 切換步驟）。2026-07 的 `financial_news/MULTIMACHINE_NAS_GUIDE.md`
  **只是歷史 guide**，其「SQLite 上 NAS、NAS 跑收集排程」的設計已被推翻，不要拿它當規格。
- **登記制（強制）**：任何 agent 在 NAS 上建立的檔案／設定，**先**在白皮書 §5 加一列
  （ID `N-xx`／任務／用途／影響／回滾），再動手，做完回填 `active`；停用改 `retired` 不刪列。
  agent 專用目錄固定 `/volume1/agent-ops/<任務代號>/`（每任務一個子目錄＋`README.md`），
  **使用者的資料（`exchange`／`backup`／`archive`／相簿）永遠不放在那裡**。
- **紅線**：`shared/tasks`、`task_status.json`、`finance.db` 不上 NAS；不用 `Everyone`／弱密碼；
  notebook 不寫回 PC／NAS；2 GB RAM 的機器不跑長時間 AI 批次。
- **S0 已完成（2026-11-08 20:2x）**：`exchange`／`backup`／`archive` 三分享＋`producer`／`harvest` 兩帳號
  都已建好並以 SMB 實測權限（harvest：讀 exchange ✅／寫 exchange ❌／寫 backup ✅；
  producer：寫 `exchange\pc1\outbox` ✅／寫 backup ❌）。notebook 的 `cmdkey` 已存 `harvest`
  （`192.168.1.121`）。**設定分享／ACL 的步驟照白皮書 §5.1**，尤其
  ❌ **不要跑 `synoacltool -enforce-inherit`**（會變成 `everyone` 完整控制）；
  ❌ 也不要「先 `mkdir` 再 `synoshare --add`」（DSM 回 `share_create.c:134`）。
- **憑證位置（repo 外，勿 commit）**：`%USERPROFILE%\.nas_admin`（`yang`，SSH 設定用，S1 後刪）、
  `%USERPROFILE%\.nas_accounts.json`（`producer`／`harvest` 密碼）。PC1 要用 `producer`。
- **尚未做**：`nas_sync.py --check --write-test`（需先設 `OC_NAS_HOST`／`OC_NAS_ROOT`）、
  PC1 的 `producer` 認證與 publish 試推、NAS 上的 Tailscale 授權（套件已裝，見下）。
- **每日備份（2026-11-08 起可用）**：`python -X utf8 nas_backup.py`（或雙擊 `backup_daily.bat`）
  把 `knowledge-base\`、`financial_news\finance.db`（SQLite backup API＋`quick_check`＋逐列雜湊驗證）、
  `shared\` 鏡像到 NAS `backup\`。第二次起 `rc=0` 無變更代表冪等。
  **自動選路**：未設 `OC_NAS_BACKUP_ROOT` 時，先試 LAN `192.168.1.121`、不通再試 tailnet
  `100.65.113.20`（外出也備得成）；要看用了哪條路，日誌第一行會印 `備份 → \\<host>\backup\`。
  **排程 `NasBackupDaily` 每天 01:30**（21:39 建立、試跑 rc=0；設定與 `HarvestPCDaily` 同：
  `hpspy`／Interactive／`StartWhenAvailable`／可電池／`IgnoreNew`）。未登入 Windows 就不會跑，
  下次登入會補跑；要立刻補備份就 `Start-ScheduledTask -TaskName NasBackupDaily`。
- **影音已離線**：`shared\notebook\results` 的 mp4/mp3（6.06 GB／1691 檔）已搬到
  `\\192.168.1.121\archive\notebook-results`，本機只留 json/srt/md；`D:` 因此多出 6.1 GB。
  **要找回影片**去 NAS 那個目錄，不要以為結果被刪了。
- **Tailscale on NAS（2026-11-08）**：官方 DSM7 SPK（套件名 **`Tailscale`**，大寫）已安裝並**已登入 tailnet**
  `spyang1963@gmail.com`；NAS tailnet IP **`100.65.113.20`**、MagicDNS `datanas.tail6b5f31.ts.net`。
  ⚠ 兩個坑（都會讓它**默默退回 userspace 網路**，狀態仍顯示 Running、但沒有 `tailscale0`）：
  ① DSM7 沒有 `/dev/net/tun` → 需 drop-in `pkgctl-Tailscale.service.d/tun-device.conf` 在啟動前
  `insmod /lib/modules/tun.ko`＋`mknod`（`/dev` 重開機就消失）；
  ② 套件預設以 `tailscale` 使用者跑、`CapEff=0` → `tstun.New: operation not permitted`；
  已把 `/var/packages/Tailscale/conf/privilege` 改成 `defaults.run-as = root`。
  **套件升級會覆蓋 privilege，升級後要先檢查這個檔**。Synology 版不支援 `--accept-routes`。
  詳細步驟：白皮書 §5.2。notebook 已存 `cmdkey` 給 `100.65.113.20`（外出用 tailnet、在家用 LAN）。

計畫與切換步驟：**`workspace-bundle/NAS-PREP.md`**（Synology DS718+；定位＝備援＋交換區，不當執行機，SQLite 不放 NAS）。

- **只搬資料面**：`outbox` 可以搬 NAS；`shared/tasks`、`task_status.json`（控制面）**永遠留本機**，worker／GUI／scheduler 都是本機路徑，搬了會分裂。
- 掛鉤（未設定時行為完全不變）：
  - `OC_OUTBOX_ROOT`＝產出機 publish 目的地（預設 `shared/<machine>/outbox`）
  - `OC_OUTBOX_ROOTS`＝收割端 JSON 覆寫（預設用 `TAILSCALE_IPS` 推導）
  - `OC_NAS_HOST`／`OC_NAS_ROOT`＝`nas_sync.py` 檢查用
- 工具：`python -X utf8 nas_sync.py --check`（未設定回「預備狀態」rc=0）、`--mirror --verify`（影子複製；只複製不刪、manifest 最後寫、比大小／sha256 不比 mtime）。
- 切換順序：Phase 1 影子（收割仍讀舊路徑）→ Phase 2 改 `OC_*` → 驗收 `harvest_pc.py --dry-run` 全 `skipped_same` → 才關 PC 的 SMB 分享。**Phase 2 後別立刻刪本機 outbox**。
