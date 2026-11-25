# Store 介面與角色契約

匯入 `classroom.store.Store`，以 `Store(path: Path)` 初始化本機資料庫。共用例外採 `classroom.errors.AppError(status, message)`；FastAPI 處理登入判斷與例外回應。API 從驗證後的憑證提供組名，資料層確認此組屬於指定活動。[全組函式與 HTTP 介面](../../../docs/contracts.md)

| 呼叫 | 前提與回傳 |
| --- | --- |
| create_activity(title, mapping, team_names) | 001 已驗證題目與答格。一次建立活動、各組及各自組碼，回傳整數 id。拒收空白活動名或組名、空組單、同活動重複組名。 |
| list_activities() | 權限由 API 核對。老師取得新到舊的 id、title、stage、question_count。 |
| find_team(code) | 正確組碼回傳 (activity_id, team_name)，錯誤回 401。 |
| state(activity_id, team=None) | team=None 供已驗證的老師使用；學生必須傳入由登入推得的組名。不存在的活動回 404，不屬於此活動的組別回 403。 |
| transition(activity_id, target) | 可由 ready 進 open、open 進 closed。其他轉換回 409。 |
| submit(activity_id, team, question_id, answer) | 開放時首次受理並回傳題號、原答。同組逐字相同內容在 open 或 closed 重送均取回相同收據；改答或未開放時新增回 409；不存在的題號或空白答案回 400。 |
| export_data(activity_id) | 在 closed 回傳 (mapping, winners)，更早呼叫回 409。 |

| 讀取者 | 傳回欄位 |
| --- | --- |
| 共同 | id、title、stage、questions（項目只有 id）、winners。 |
| 老師 | 加上 teams（name、code）、submissions（question_id、team、answer、sequence，依受理順序）、source、sheet_title。 |
| 學生 | 加上 team、mine（每筆只有 question_id、answer）。同組收據與 mine 的項目採相同格式。 |
| 結束前 | 所有角色的 winners 為空陣列。學生的回應不得出現他組身分、提交狀態、總數、順位或映射。 |
| 結束後 | winners 依題目順序，僅列有答案的題；每筆含 question_id、team、answer。 |

範例：A、B 先後回答題號 2，題號 1 無人回答。B 送出僅得到 `{"question_id":"2","answer":"B 的答案"}`；結束時所有角色的 winners 都是 `[{"question_id":"2","team":"A","answer":"A 的答案"}]`。
