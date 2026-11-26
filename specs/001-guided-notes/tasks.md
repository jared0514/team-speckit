# Tasks · 001 匯入單題學習單

## 基礎與測試起點

- [x] T001 設定 `tests/test_sheets.py` 的最小 Google 回應替身與範本資料，供獨立重現。
- [x] T002 在 `src/classroom/sheets.py` 定義快照及失敗回應，依 [data-model.md](data-model.md) 的 `SheetSnapshot.source`、`SheetSnapshot.reference`、`SheetSnapshot.title`、`SheetSnapshot.grid`、`SheetSnapshot.formula_cells` 保留身分、格值與公式型別。

## US1 · 老師匯入指定 Google 分頁（P1、MVP）

**獨立驗收**：讀取六題樣本與指定的第二分頁；無效、缺憑證、無讀權時有處理提示；學生無法匯入。

- [x] T003 [P] [US1] 在 `tests/test_sheets.py` 驗證網址、選取分頁、無 gid、六題資料與負向錯誤；檢查讀取無寫作業。
- [x] T004 [US1] 在 `src/classroom/sheets.py` 由加密傳輸的 Google Sheets URL 解析 ID／gid、取得已授權用戶端、正規化 reference，讀出選定分頁與原始格型別。
- [x] T005 [US1] 在 `src/classroom/sheets.py` 產生基準題序，依 [data-model.md](data-model.md) 的 `Mapping.source`、`Mapping.reference`、`Mapping.sheet_title`、`Mapping.questions` 建構可持久化輸出。
- [x] T006 [US1] 在 `src/classroom/sheets.py` 為每題保存 [data-model.md](data-model.md) 的 `QuestionSlot.id`、`QuestionSlot.prompt`、`QuestionSlot.row`、`QuestionSlot.col`、`QuestionSlot.original`、`QuestionSlot.original_is_formula`；原始文字與真公式分開保存。
- [x] T007 [US1] 在 `src/classroom/sheets.py` 用繁中 AppError 區分無權、未授權、無效來源、分頁不存在、網路或暫時錯誤，保護 token。

## US2 · 換版面後仍可定位（P1）

**獨立驗收**：改題數、上下移動及重新排序表頭、插入空白列後，逐題列欄與人工對照相同；題組與歧義拒絕。

- [x] T008 [P] [US2] 在 `tests/test_sheets.py` 覆蓋位移、題號非連續、空白列、缺及重複表頭、錯誤題號、重複題號、題組及清楚列號等情況。
- [x] T009 [US2] 在 `src/classroom/sheets.py` 建立唯一表頭與全表驗證流程；在模糊列拒收前不交出部分映射。
- [x] T010 [US2] 在 `src/classroom/sheets.py` 由快照的分頁識別、零起算目標格與純文字形成單批 updateCells；對零筆不發請求，對無效座標拒收。
- [x] T011 [US2] 在 `tests/test_sheets.py` 核對實際送出請求欄位、公式字串、空批、失敗提示，並驗證只改指定格。

## US3 · 老師練習（P2）

**獨立驗收**：兩個同版練習的識別不同，修改後彼此隔離，重啟 Gateway 可讀取同一份練習。

- [x] T012 [P] [US3] 在 `tests/test_sheets.py` 針對兩個 basic 副本的隔離、shifted 版的座標、識別格式及重新開啟建立測試。
- [x] T013 [US3] 在 `src/classroom/sheets.py` 新增具名的兩種樣本、受限 UUID 檔名及寫入後替換，保護原本及同場其他格。

## 整合與證據

- [x] T014 按 `specs/001-guided-notes/quickstart.md` 重跑範圍測試，核對三圖與實作，記錄由哪種環境驗過；真實授權、人工及學生／老師 Web 整合分項登記。

T001、T002 建立後，測試 T003／T008／T012 各可與對應模組實作並行；同屬測試檔的工作依序合併。先交付 US1；US2 必須沿用 US1 的快照，US3 可以先準備獨立資料，再與 US2 的 parser 合併。T014 依賴上述三組。
