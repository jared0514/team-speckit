# 主開發代理交給實作代理的 prompt

這份索引逐字摘錄此 Session 可核對的派工訊息。每一項的發送者皆為 `/root`，標題為接收者。產品負責人實際下達的上層指令與雙向對話保存於 [02-owner-transcript.md](02-owner-transcript.md)。本檔的收錄範圍自上輪產品設計審查後起算。早期 Session 中未取回的逐字訊息仍有缺口。

## 上一輪 · 計畫與驗收交接

### 01 · /root/guided_notes

採用 formula_cells；請在 mapping 每題追加 original_is_formula: bool（兼容舊 mapping 預設 False），在你的工作樹更新 spec/必要圖並先 commit，照原定完成 Plan/Tasks/Analyze。確認計畫後由我通知開始 Implement。

### 02 · /root/live_round

產品負責人審查補充：同組同題逐字相同的重送即使已結束也回原先自己的收據，不新增、不更新；結束後的新答案或修改拒絕。先在 worktree 修 002 spec/sequence 並重畫 PNG、commit，再完成 Plan/Tasks/Analyze，測試含結束後重送。暫等 Implement 通知。

### 03 · /root/results_export

產品負責人審查：新寫入需原始與目前皆空白，目前已是相同 literal 算 unchanged（不限原始狀態），目前真正公式永遠保護；已存在不同內容或外部變動令整批拒絕。原本公式後來清空也應拒絕新寫。001 snapshot.formula_cells set 與 mapping 每題 original_is_formula: bool。以 sequence 得勝、依原題順序匯出。先修 003 spec（補三圖連結）/必要圖並重畫及 commit，再完成 Plan/Tasks/Analyze。暫等 Implement 通知。

### 04 · /root/verification

請先查看 docs/contracts.md、docs/acceptance.md 與三個 feature 需求，準備獨立 API、瀏覽器驗收安排，待我通知 Implement 才寫整合測試。約定 create_app(data_dir:Path|None=None,secrets_dir:Path|None=None,teacher_key:str|None=None,gateway:SheetGateway|None=None)，環境 CLASSROOM_DATA_DIR/CLASSROOM_SECRETS_DIR/CLASSROOM_TEACHER_KEY。啟動 python run.py --port <port>。你負責 tests/test_workflow.py、tests/browser/ 和 docs/evidence/browser-qa.md。勿記錄真實金鑰。

### 05 · /root/interface

請規劃三頁本機前端，檢閱 docs/contracts.md，收到 Implement 通知後開始寫 src/classroom/static/。首頁 index.html、老師 teacher.html、學生 student.html 等。老師回寫前要提醒其他編輯者暫停，逾時先重讀，支援兩示範表 basic/shifted、Google URL、各分頁身份分離。現在先核對契約及返報準備，不先寫 code。

## 上一輪 · 實作授權與中斷後續做

### 06 · /root/guided_notes

產品負責人已核准 Implement。請立刻依 001 tasks 完成 sheets.py、test_sheets.py，002/003 依賴你的介面。工作樹先確認 SpecKit feature，在 main 共享基礎預計一分鐘內出現 src/classroom/errors.py 與 pytest.ini，屆時合併 main 或我通知。執行單元測試、Converge（記錄尚待整合與真人）、更新 tasks，按可驗證里程碑 Git，回報首個可供 003 使用的提交與最終結果。

### 07 · /root/live_round

產品負責人核准 Implement。請在 002 worktree 確實設定 SPECIFY_FEATURE_DIRECTORY 並核對前置檢查，實作 SQLite store.py 與 test_store.py，涵蓋競態、角色隔離、截止後重送；執行 pytest、Converge（未完成的整合/真人註明）、更新 tasks 並分階段 commit。主線共用 errors.py、pytest.ini 將於一分鐘內備妥後可 merge main。回報。

### 08 · /root/results_export

已獲產品負責人核准 Implement。請在 003 worktree 設定 SPECIFY_FEATURE_DIRECTORY，跑前置，依核准的全批預檢條件實作 export.py 與 test_export.py。先用契約開發，001 真實 sheets.py 可用即同步。主線共用 errors.py、pytest.ini 將於一分鐘內備妥可 merge main。執行單測、Converge、tasks 與階段 commits。跟我回報要接 001 的時間。

### 09 · /root/interface

產品負責人核准 Implement，請立即實作三頁與資源至主線 src/classroom/static/，向 verification 提供實際按鈕名稱供瀏覽器測試。只提交你的檔案或通知我代為提交（不要 git add -A）。

### 10 · /root/verification

產品負責人核准 Implement，請開始寫獨立 API 與瀏覽器流程，實際重跑記錄；程式就緒後會通知你。只提交自己負責的檔案或通知我提交，注意不要記錄動態組碼。

### 11 · /root/guided_notes

繼續已核准的 001 Implement 到提交完成，不因使用者回報 OAuth 而暫停。main 共享基礎 584fec2 已可同步，請實際完成 sheets.py 和測試。

### 12 · /root/live_round

繼續已核准的 002 Implement 到提交完成，不因 OAuth 回報暫停，main 584fec2 已可同步。

### 13 · /root/results_export

繼續已核准的 003 Implement 到提交完成。main 584fec2 可同步，不因使用者放置 OAuth 而暫停。

### 14 · /root/interface

繼續已核准的前端實作，立即交付三個可操作頁面並測試。使用者同時處理 OAuth，不需等待。

### 15 · /root/verification

請繼續 API 及瀏覽器驗收實作；三個 feature 正在開發，請先寫自動測試並準備實跑。

### 16 · /root/results_export

請先提交目前可執行的 export.py 與測試，回傳 hash；Web 整合與真實 Google 測試正在等合併。重試 (1) 修正可隨後補 commit。

## 本輪 · 恢復基本功能與驗證

### 17 · /root/verification

本輪請接手 GUI 實際驗證。讀 team-speckit/tests/browser/workflow.cjs 與目前 frontend，等我在 main 整合 export 模組之後以可用的已授權瀏覽器環境跑兩種版面，記錄三視角驗證與實測秒數，若環境限制請據實回報。可修驗收腳本與本輪阻礙功能的前端明確問題，僅修改 tests/browser/、src/classroom/static/、docs/evidence/browser-qa.md。不要自行 commit，我會提交。勿記錄真實登入資料；本輪原有功能完成即停。

### 18 · /root/guided_notes

僅在 001 工作樹完成已暫存的 sheets.py、test_sheets.py 核驗與提交，勾選根據實際證據可勾的 tasks；核對三圖並在 001 文件寫明本機與未完成真人 OAuth 的區別。請勿另開功能，不要合併 main；請快速回報測試及 commit。我會將該分支合進 main。

### 19 · /root/results_export

請負責上輪遺留的真實 Google Sheets QA 分頁（team-speckit/.runtime/bridge-mww5a7na/config.json 只含測試目標，可查）。目前 token.json 尚未生成。用已連線的 Google Sheets 工具獨立核對這兩張既有、專為此測試新建的分頁，若仍符合原測試狀態，在指定格各以純文字寫兩個測試值、讀回核對型別/非目標格，重驗後只清理本次專建的兩張 QA 分頁（名稱和數字 ID 均需比對，若含非我們的編輯保留並告知）；切勿修改原本『學習單』。這是真實試算表讀寫，不算 Desktop OAuth 或應用程式直連。請勿建橋或轉送本機網路請求。證據寫到主 repo docs/evidence/sheets-qa.md，記錄原表是否保留、實際結果和仍待驗項目。請勿自行 commit 或加新功能。

### 20 · /root/verification

main 已合入 001 修復、002、003 三份程式，目前 a05915e，可以跑 Web 與瀏覽器測試。前端及腳本交給你核驗後通知我。

### 21 · /root/verification

已收到 Windows 本機的真實 Google Sheets 雙表 PASS。請就你實際完成的瀏覽器嘗試寫完 docs/evidence/browser-qa.md 並回報；若替代入口不能使用，這輪在文件標為待 GUI 驗證即可停止。勿等待新授權。
