# 三個功能的共用契約 · v1

## 001 提供學習單映射，003 使用

`src/classroom/sheets.py` 提供 `SheetGateway(data_dir: Path, secrets_dir: Path)`、`SheetSnapshot`、`parse_notes(snapshot) -> dict`。Gateway 有 `new_demo(layout: str) -> str`（basic 或 shifted，各活動獨立持久檔）、`read(source: str, reference: str) -> SheetSnapshot`、`write(snapshot, updates: list[tuple[int,int,str]]) -> None`。source 取 google 或 demo。Google reference 接受試算表 URL，解析 query/fragment 的 gid，無 gid 時選首張工作表；重讀一律使用含明確 spreadsheetId 與 gid 的標準 URL。demo reference 為不含路徑的識別符。Snapshot 至少有 source、reference（已正規化）、title（工作表名稱）、grid（二維列，含原始公式字串）。索引以零起算。Google 寫入使用 sheetId 與精確格位，只改 userEnteredValue，以 stringValue 儲存學生原文。

`parse_notes` 的序列化結果為 `{"source":"google|demo","reference":"…","sheet_title":"學習單","questions":[{"id":"1","prompt":"…","row":4,"col":6,"original":""}]}`，保留題號、顯示順序、原答案及題文。用來源、題號、題文、對應格組合做結構核對（可直接比欄位）。重複表頭、題號、辨識不清或不支援題組需清楚拒絕。Google 權限不足與格式錯誤由共用 `from .errors import AppError` 表達，建構子 `AppError(status: int, message: str)`。

## 002 提供活動與得勝結果，003 使用

每份 Snapshot 另含 `formula_cells: set[tuple[int,int]]`（預設空集合），以 Google `userEnteredValue.formulaValue` 辨識真正公式。每題另存 `original_is_formula: bool`。舊 mapping 缺欄位時預設 false。以等號開頭的學生答案以純文字寫入並保留原文。

`src/classroom/store.py` 的 `Store(path: Path)` 自行初始化 SQLite。公開方法如下。所有 ID 型別除活動 id（int）外皆為字串。階段字串為 ready、open、closed。

| 方法 | 結果 |
| --- | --- |
| create_activity(title, mapping, team_names) | 建立活動及各組獨立隨機登入碼，回傳活動 id。 |
| list_activities() | 老師專用，最新優先，列出 id、title、stage、question_count。 |
| find_team(code) | 回傳 (activity_id, team_name)，無效碼拋 AppError(401, ...)。 |
| state(activity_id, team=None) | 所有角色有 id、title、stage、questions（只含 id）、winners。老師另有 teams（name、code）、submissions（question_id、team、answer、sequence）、source、sheet_title。學生另有 team（本組名）、mine（question_id、answer）。open/ready 的 winners 是空陣列，學生 API 不含他組數量、收據排名、原始題表、名單或其他碼。closed 的 winners 元素為 question_id、team、answer，依題目順序，缺答略過。 |
| transition(activity_id, target) | 僅 ready→open→closed，失敗拋 409。 |
| submit(activity_id, team, question_id, answer) | 回傳 {question_id,answer}。同組同題重送逐字相同的答案，包括結束後，仍取得自己的原收據。結束後新答、修改已送答案回 409，空白或無效題號拒收。所有新提交與結束於資料庫交易中排序。 |
| export_data(activity_id) | 僅 closed，回傳 (mapping, winners)，兩者都用上述資料契約。 |

`src/classroom/export.py` 的 `export_winners(gateway, mapping, winners) -> dict` 依原題順序檢查最早受理的答案。當前真正公式一律保護。當前已為完全相同的純文字計為 unchanged。只有匯入時與本次重讀均為空白且非公式的目標格可以新增。任一目標衝突或題目結構有異，整批拒絕並說明原因。預檢通過才送一批更新，只動有得勝者的目標格。回傳 `{"written":整數,"unchanged":整數}`。Google 預檢與寫入間請暫停人工編輯。逾時後重新讀取才判斷是否重試。匯出權限與活動階段由 API 與 Store 把關。

## 主開發代理維護的 Web 接口

FastAPI 入口 `classroom.main:create_app`。頁面位在 /、/teacher、/student，使用同源原生 JS/CSS。登入憑據只放在各分頁 sessionStorage，以 Authorization Bearer 傳遞；老師金鑰由啟動時的本機 .secrets/teacher-key.txt 或環境給定。分頁可同時開老師與兩組學生。錯誤 body 為 {"detail":"繁中訊息"}。

| 方法與路徑 | 輸入 → 輸出 |
| --- | --- |
| POST /api/teacher/login | {key} → {role:"teacher"} |
| POST /api/student/join | {code} → {role:"student",activity_id,team} |
| GET /api/activities | 僅老師 → {activities:[…]} |
| POST /api/activities | 僅老師，{title,source,reference,team_names:[…]} → 老師 state；demo 使用 basic 或 shifted 作 reference。 |
| GET /api/activities/{id} | 老師或該活動的學生 → 各自的 state。學生從登入碼識別組名。 |
| POST /api/activities/{id}/start 或 /end | 僅老師 → 老師 state |
| POST /api/activities/{id}/answers | 僅該活動學生，{question_id,answer} → 個人收據 |
| POST /api/activities/{id}/export | 僅老師 → {written,unchanged} |
| GET /api/activities/{id}/worksheet | 僅老師且已結束，重讀來源 → {title,grid}，供回填前後核對。 |

部署採本機 127.0.0.1。驗證須區分真實 OAuth、測試替身、本機練習工作表以及真人操作。
