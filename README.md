# SpecKit 組 · 課堂搶答系統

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
