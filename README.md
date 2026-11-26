# SpecKit 組 · 課堂搶答系統

## 啟動老師與兩組學生

在 Windows PowerShell 開啟本專案，使用建好的 Python 環境執行：

~~~powershell
cd C:\final_project\team-speckit
.\.venv\Scripts\python.exe .\run.py
~~~

瀏覽器開啟 `http://127.0.0.1:8000/teacher`。另開 PowerShell，在相同資料夾執行 `Get-Content .\.secrets\teacher-key.txt`，將顯示的金鑰貼到老師頁。選「建立活動」，先使用六題本機練習表，輸入兩個組名。開兩個 `http://127.0.0.1:8000/student` 分頁，各自用老師頁顯示的專屬組碼加入。老師開始活動，兩組先後作答，老師截止、查看勝方，再回填並預覽結果。停止服務按 Ctrl+C。

## 使用真正的 Google Sheets

將 Desktop OAuth 用戶端存成 `.secrets/credentials.json`。在自己的 PowerShell 執行下列指令，使用對測試副本具有編輯權的帳號同意授權。

~~~powershell
.\.venv\Scripts\python.exe .\authorize.py
Test-Path .\.secrets\token.json
~~~

成功會顯示 `True`。執行 `run.py` 後在老師頁將學習單來源選為 Google Sheets，貼上測試副本分頁的網址。若瀏覽器登入頁回覆 `403 access_denied`，先到建立這份 Desktop 用戶端的 Google Cloud 專案，開啟 Google Auth Platform 的 Audience（目標對象）。External / Testing 的專案，請將實際登入帳號加到 Test users 並儲存，再重新執行授權。Internal 專案需用所屬組織允許的帳號；若頁面指出管理員限制，請向該組織管理員確認。若尚未收到 Google 回應而出現網路權限錯誤，請在可連到 Google 的本機 PowerShell 操作。

已授權的副本可執行下列整合測試。它會從指定的六題課堂範本複製測試分頁，再建立一張不同版面的分頁，驗證兩組學生回填、重送零新增及非目標格保留，最後清理本次建立的兩張分頁。

~~~powershell
.\.venv\Scripts\python.exe .\tools\verify_google.py --spreadsheet-id 1PiMzKVYZHUirzIqkHB1TWtoTDhZJH8UJKQIh6NyRC7Y --sheet-id 1167716485
~~~

## 查閱開發與驗收

- 執行本機自動測試：`.\.venv\Scripts\python.exe -m pytest -q`。
- [Session 工作上下文](docs/SESSION.md) · [Checkpoint 進度](docs/CHECKPOINT.md) · [實作方法](docs/IMPLEMENTATION.md) · [助教操作單](docs/manual-acceptance.md)。
- [產品負責人逐字對話](docs/evidence/02-owner-transcript.md) · [開發者派工 prompts](docs/evidence/04-developer-prompts.md) · [Google Sheets 驗收](docs/evidence/sheets-qa.md)。

## 重建開發環境

在 Codex 開啟本資料夾。共用需求與操作驗收在 [docs/acceptance.md](docs/acceptance.md)。本機依賴列於 [requirements.txt](requirements.txt)。

從上一層的 Windows PowerShell 執行 `.\setup.cmd`，再用 `.\setup.cmd --check` 檢查結果。開啟此組工具終端用 `.\enter.cmd speckit`。在該終端可執行 `specify version`、`uv --version`、`java -version`。

第一輪在 Codex 輸入「使用 SpecKit Constitution，讀 docs/acceptance.md，將作業附錄的 Diagram First 原則納入憲章」。依功能拆成「匯入」、「活動與搶答」、「結果與回填」，逐一 Specify、Clarify、Plan、Tasks、Analyze、Implement、Converge。Specify 階段用 PlantUML 寫組件圖、類別圖、時序圖，並將 .puml 與 PNG 放在 diagrams/。在此組工具終端執行 `java -jar "%PLANTUML_JAR%" -tpng "./diagrams/*.puml"` 可重新產圖。Plan 以圖表規劃，實作後逐圖核對。

若只 clone 本組 repo，先備妥 Git、Python 3.11+、Java 與 PlantUML JAR，再在 repo 的 PowerShell 建立工具：

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt uv
.\.venv\Scripts\uv.exe pip install --python .\.venv\Scripts\python.exe specify-cli==1.4.4
.\specify.cmd version
~~~

已有 `.specify/` 與 `.agents/skills/speckit-*/` 時可直接在 Codex 使用技能。首次初始化可在本組 repo 執行 `.\specify.cmd init --here --integration codex --script ps --ignore-agent-tools`，先確認 Git 工作目錄乾淨，再檢視其合併提示與產物。本組的 specify.cmd 透過 .venv 的 Python 呼叫 Specify 官方入口，可以在 Windows 出現 4551 啟動錯誤時使用。小組請用各自的 GitHub 帳號與本機 Git 身分記錄後續貢獻。
