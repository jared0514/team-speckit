# 產品負責人代理與開發者的對話紀錄

## 01　開發者（/root）→ 產品負責人代理（/root/project_owner_proxy）｜委派

本輪角色為使用者授權的產品負責人代理。請讀 team-speckit/docs/acceptance.md 與本機課程 PDF 有關條文，針對「核心版單題課堂搶答」先向我發出你會代替學生交給開發者的原文指令：依順序給 Constitution、Specify/Clarify、Diagram First、Plan、Tasks/Analyze、Implement、Converge/驗收的指令，使用 $speckit- 名稱；建議拆成 001-guided-notes、002-live-round、003-results-export。用一則訊息一次發出七段原文，清楚標示待真人項目。這些是你實際給我的指令，我會按序執行並逐字保存。不要更動程式或寫入 repo；之後我將回傳里程碑請你再審。

## 02　產品負責人代理（/root/project_owner_proxy）→ 開發者（/root）｜七段階段指令

### 1. Constitution

`$speckit-constitution`

請讀取 `team-speckit/AGENTS.md`、`docs/acceptance.md` 與課程附錄。建立 `.specify/memory/constitution.md`，將需求與驗收可追溯、伺服器驗證角色與組別、避免硬編碼學習單座標、保護憑證、可重現測試，以及真人驗收寫為專案原則。納入附錄的 PlantUML Diagram First 規則。每個功能在 Specify 階段產出組件圖、類別圖、時序圖及同目錄 PNG。Plan 以圖為設計依據，Implement 後逐圖核對程式行為。以 `docs/acceptance.md` 的 R-01～R-07 為核心需求，D-01～D-04 作為暫定基線。保留需求衝突與跨組變更的決策紀錄。這一步先完成憲章與適用範圍。

### 2. Specify / Clarify

`$speckit-specify`、`$speckit-clarify`

請依順序將核心版拆成三個子功能。每次開新功能時確認 `.specify/feature.json` 指向當前功能，並將本功能依序跑完區段 2 至 7，再開始下一個。

- `001-guided-notes` 對應 R-02、D-03、D-04，第一階段包含老師身分與原表識別。老師能選定一張 Google Sheets 工作表，依實際內容找出每道單題的題號和答案格並核對題數。官方單題範本的 `題號`、`題目`、`作答` 表頭是第一個驗收樣本。另用題數和位置皆不同的樣本驗證。找不到可判定的欄位或缺少讀取權限時，老師收到可處理的提示。
- `002-live-round` 對應 R-01、R-03～R-06、D-01～D-02。老師開啟與結束活動，老師與各組學生自動同步階段。活動中，老師可看各組作答與序位，學生只能看到自己組別的作答。每組每題保留第一筆有效答案。伺服器受理順序決定得勝組，相同內容重送回傳原結果，其他重複提交保留原答案與順位。
- `003-results-export` 完成 R-04～R-05、R-07、D-03～D-04。老師及學生在活動結束後依各自權限查閱結果。老師將每題得勝組的答案寫回同一活動匯入的原工作表空格。未作答題及無關資料予以保留。來源、結構或編輯權限無法確認時，顯示原因並保留原表。

每份 `spec.md` 都用可驗證情境寫清楚成功、拒絕及邊界條件，並標上需求 ID。Clarify 時將日常歧義彙整給我。**待真人與兩組確認**的項目包括修改搶答規則、改變成果可見範圍、另訂跨組格式契約或擴增功能。先沿用共用清單內的暫定規則，並標記尚未確認的決策。

### 3. Diagram First

`$speckit-specify` 階段須完成本步，並納入 `$speckit-clarify` 的結論。

請為當前功能在 `diagrams/` 建立以功能名稱開頭的 `component`、`class`、`sequence` 三份 PlantUML 原檔，以 PlantUML CLI 產生相對應的同目錄 PNG，再檢查三張圖可閱讀。`001` 畫出權限、工作表辨識和動態題號對應。`002` 畫出角色可見性、活動切換、並行送答與重送。`003` 畫出結果授權、來源核對、權限錯誤和寫回。讓規格連到圖檔及其需求 ID，確認這些圖在 Plan 前已存在。

### 4. Plan

`$speckit-plan`

請以當前功能的規格與三張圖規劃 `plan.md`。採用既有 Windows Python 環境，以 FastAPI、原生 HTML/JavaScript、SQLite 與 Google Sheets API 實作，並以本機瀏覽器操作。定義各功能的輸入輸出、資料表或介面接點、角色存取、錯誤回應及測試方式。`001` 保存原始 spreadsheet ID、sheet ID 和動態辨識的題目對應，交由 `003` 使用。`002` 將狀態檢查、唯一性及受理序號放在同一資料庫交易，讓提交和結束可依實際受理順序驗證。`003` 在寫入前重驗來源與對應，記錄結構改動、權限不足和重試時的處理方式。OAuth 認證與憑證留在本機安全設定，寫清楚使用者如何判斷已完成授權。

### 5. Tasks / Analyze

`$speckit-tasks`、`$speckit-analyze`

請將工作拆成可逐項驗證的 `tasks.md`，每項標明涉及的需求 ID、預計檔案、依賴與通過條件。安排官方格式和移動列欄的第二份樣本，並列入學生 API 隔離、多人並行、重送、搶答前後拒答、結束後結果、匯出位置及權限不足。用 Analyze 唯讀核對 `spec.md`、`plan.md`、`tasks.md` 及圖表。若有衝突，列明對應條目和建議修正，由負責階段更新後重跑 Analyze。回報一致性結果後再開始實作。

### 6. Implement

`$speckit-implement`

請依當前功能的任務階段實作。完成一階段後執行對應驗證，結果通過才勾選並進入下一階段。驗證需用專案平常的啟動入口與實際 API，並核對實作和三張圖的元件、狀態及時序。每個里程碑回傳修改內容、原因、檔案路徑、可直接執行的 Windows 命令、預期畫面或輸出、已知問題和排錯方式。記錄測試層級。OAuth 尚待使用者登入授權時，將本機模擬測試與真實 Google Sheets 實測各自記錄。

### 7. Converge / 驗收

`$speckit-converge`

請依序核對 `constitution.md`、各功能的規格、計畫、任務、圖表、程式及測試。將缺口補入對應 `tasks.md`，再執行 `$speckit-implement` 與回歸驗證。三個功能整合後，提交 R-01～R-07 的逐項驗收證據，以及一份可由學生重跑的操作順序。操作須含老師、A 組、B 組三個視角，走完匯入、開始、提交、結束、看結果與寫回原表，並涵蓋第二份表和併發情境。

**待真人**完成本機 OAuth 登入與授權、使用兩份有權限的學習單測試副本逐項操作、確認兩組功能一致、核對組員真實分工，最後確認 GitHub 版本、五分鐘內的 Demo、AI 對話紀錄和正式繳交。請把這些項目各自保留為待確認或實測結果。

課程依據為 :codex-file-citation{path="C:/final_project/期末專題說明.pdf" purpose="source"}、:codex-file-citation{path="C:/final_project/SpecKit 教學.pdf" purpose="source"} 與 :codex-file-citation{path="C:/final_project/AIDLC_best_practice.pptx.pdf" purpose="source"}。

## 03　開發者（/root）→ 產品負責人代理（/root/project_owner_proxy）｜流程澄清

流程澄清：001 與 003 共用同一份題格映射，002 與 003 共用同一份結算結果。我建議三個 feature 各跑一次 Specify/Clarify 與三圖，先共同固定跨功能契約，再依個別 feature 跑 Plan/Tasks/Analyze，才分工 Implement，最後分別 Converge 並整合驗收。請裁決是否以這個順序取代逐個功能跑完再開下一個，並回傳一段原文指令。我會記錄這次變更。

## 04　產品負責人代理（/root/project_owner_proxy）→ 開發者（/root）｜順序修訂

採用新的順序。請先讓 `001-guided-notes`、`002-live-round`、`003-results-export` 各完成 `$speckit-specify`、`$speckit-clarify`，並在各自的 Specify 階段產出三種 PlantUML 圖和 PNG。三份規格一起審查，先確定兩份共用契約。`001` 定義並提供原試算表、工作表、題目與答案格的對應，以及辨識結構變更所需的資料，`003` 沿用這份對應進行回填。`002` 定義並提供活動結束後的逐題得勝結果，`003` 沿用這份結果顯示與匯出。請在各功能規格及圖表標出契約的提供者與使用者，再分別執行 `$speckit-plan`、`$speckit-tasks` 和 `$speckit-analyze`，核對三份計畫對契約的理解一致後才分工 `$speckit-implement`。每次切換功能前確認 `.specify/feature.json` 指向正確目標。`003` 可先用契約樣本開發，待 `001` 與 `002` 的實際輸出可用後完成整合驗證。最後各功能執行 `$speckit-converge`，再以同一場活動走完匯入到原表回填的 R-01～R-07 驗收。這次調整的是開發順序。若審查中發現需要修改兩組共用的產品行為，請標記為待真人與兩組共同確認。

## 05　開發者（/root）→ 產品負責人代理（/root/project_owner_proxy）｜逐字保存指令

請將你此輪實際收到的委派、流程澄清、以及本條指令，和你已發給我的七段階段指令及修訂順序，逐字保存到 C:\final_project\team-speckit\docs\evidence\02-owner-transcript.md（署明方向、角色，保留原文）。只寫這個文件；依實際可見對話記錄，不可編造。後續每次收到我交付的審查及你發出的實際指令請持續附加。之後我會提交圖表與驗收證據供你審核。

## 06　開發者（/root）→ 產品負責人代理（/root/project_owner_proxy）｜交付規格、澄清與圖表審查

恢復本輪工作。請從專案內既有原文紀錄續接產品負責人角色，實際檢核三個 features 的 Specify、Clarify、圖表與 docs/contracts.md。所有新收到的指令、你發出的審查及回覆都要先逐字附加到 docs/evidence/02-owner-transcript.md 再回傳。

## 07　產品負責人代理（/root/project_owner_proxy）→ 開發者（/root）｜Specify、Clarify、圖表與共用契約審查

我核對了三份 `spec.md` 的 Clarifications、規格檢核表、`docs/contracts.md`，並逐張查看九份 PlantUML 對應 PNG。三個功能的成果與角色界線清楚，兩份交接也對得上。`001` 從工作表內容取得題格映射，由 `002` 隨活動保存，供 `003` 核對與回填。`002` 依每題最早成功受理的作答產出得勝結果，`003` 使用同一份結果。九張圖均可閱讀。

進入 Plan 前請同步修正兩個會影響實作的契約細節：

1. **結束後重送。** D-02、`002` 的 US2 與原代理指令都只禁止結束後新增作答，但契約把相同內容的重送限於開放階段，時序圖也先以關閉為由拒絕。請統一為同一組對同一題重送原內容時，結束後仍可取得原有的本組收據，且不新增作答、不改順位。結束後的新作答或改答均拒絕。在 `002` 規格、契約與時序圖補上對照情境，再重新產生 PNG。
2. **回填前原值。** 請在 `003` 規格和契約說明，除了已與得勝答案完全相同而視為完成的格子，本輪只新增寫入匯入時為空白、預檢時仍符合匯入原值的目標格。如果兩組日後確認可用特定占位符，可再把該占位符列入允許範圍。已有其他文字或公式，以及預檢發現的結構或內容變動，都應保留並提示。重讀預檢與 Google 寫入是兩個步驟，請保留暫停其他編輯的操作說明。網路逾時而結果未知時，先重讀確認再判定是否重試。

同步把 `003` 的圖表索引補上三份 `.puml` 連結，並將得勝契約寫成「每題依最早受理者決勝，結果依原題序排列」，以免誤解為結果清單按送答序位排序。完成這些修正、重產受影響圖表並核對後，可進入三個功能的 `$speckit-plan`。這次審查涵蓋規格與圖表。真實 Google Sheets OAuth、兩份不同版面的人工驗收及跨組確認仍需各自記錄。
