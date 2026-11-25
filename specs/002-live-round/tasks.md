# 任務 · 分組即時搶答

## 1. 準備

- [X] T001 在 `tests/test_store.py` 建立含三題與兩組的暫存資料庫測試基礎，可用不同連線重開同一檔案。

## 2. 共用基礎

- [X] T002 在 `src/classroom/store.py` 初始化三表、外鍵、唯一索引與連線。實作 [data-model.md](data-model.md) 的 `Activity.id`、`Activity.title`、`Activity.stage`、`Activity.mapping`、`Team.activity_id`、`Team.name`、`Team.code`、`Submission.sequence`、`Submission.activity_id`、`Submission.team`、`Submission.question_id`、`Submission.answer`。

## 3. US1 · 建立、開放與結束（P1）

目標為重開同一活動仍可讀到原階段，錯誤組碼或跨活動查詢無法取得組別資料。

- [X] T003 [P] [US1] 在 `tests/test_store.py` 驗證建活動與組碼、列表順序、單向階段、錯誤組名與跨活動組別、重開檔案及建場失敗回滾。
- [X] T004 [US1] 在 `src/classroom/store.py` 實作 create_activity、list_activities、find_team、transition，保證活動與組別原子建立、開關活動檢查原狀態。

## 4. US2 · 第一筆有效提交（P1）

目標為同題跨組並行只產生一個最小順位，同組重送不增筆；拒收不留下任何答案。

- [X] T005 [P] [US2] 在 `tests/test_store.py` 涵蓋並行兩組、同組兩個不同答案、開放中及結束後逐字同內容重送、空白與無效題號，以及送答與關閉的競爭。
- [X] T006 [US2] 在 `src/classroom/store.py` 實作 submit，先取寫鎖再檢查活動、階段、題號、已驗證組別及原答案；首次寫入及重送皆只回本組收據。已結束活動的相同重送可取原收據，新增或改答應拒收。

## 5. US3 · 角色可見範圍與結束結果（P1）

目標為開放期 B 的查詢和收據不含 A 的資訊；結束後老師與各組取得相同勝方，依題序傳給匯出。

- [X] T007 [P] [US3] 在 `tests/test_store.py` 比對老師與兩組回應的完整欄位、學生收據、未答題、題序、匯出階段與重開後的勝方。
- [X] T008 [US3] 在 `src/classroom/store.py` 實作 state 及 export_data 的一致讀取，依原題序計算勝方，限制老師與學生角色可見欄位。

## 6. 一致性與整合

- [X] T009 依 `specs/002-live-round/quickstart.md` 重跑 Store 測試，於本 feature 的 `tasks.md` 記錄結果與三張圖對應的程式／測試。
- [X] T010 依 `specs/002-live-round/quickstart.md` 將三個分頁的同步秒數、角色與 API 越權驗收交給整合層，在本 feature 的 `tasks.md` 分別記錄交接、代理與真人檢查狀態。

## 相依、平行與交付

T001、T002 為共用基礎。第一個可演練的切片是 US1 的建立／開關；接續 US2 送答，最後以 US3 展示兩組不同的資料及關閉後勝方。T003 與 T004、T005 與 T006、T007 與 T008 均可由一人寫測試、另一人實作，不同故事中修改同檔的工作依序進行。資料層交付後與 API／網頁會合，執行 T009、T010。

## Implement 證據（2026-11-25）

先建立測試，再提供 Store。初跑發現缺少 `classroom.store`，實作後執行 `python -m pytest -q tests/test_store.py` 得到 **11 passed**。另將並行作答、同組改答、結束對送答三例各重跑 10 次，全部 30 次通過。每個案例使用獨立暫存 SQLite 檔。

| 圖表 | 核對到的程式及行為 |
| --- | --- |
| 組件 | `src/classroom/store.py` 的 create_activity、state、export_data 分別接 001 映射、產生角色回應、提供 003 結果。匯入與回填由整合層另測。 |
| 類別 | Store 七個公開方法、activities／teams／submissions 三表、依題序的勝方投影均已實作。重啟同一資料庫仍取得組別、原答與狀態。 |
| 時序 | transition 與 submit 在同一種寫入交易內決定順序；相同原答先取回收據，修改回 409，活動開放才可新增。核對時將時序圖的題號與非空白檢查移至新增分支，重新渲染 PNG。 |

T010 已將活動 ID 與組名雙重核對、學生回應白名單、三分頁三秒內更新交接主線，操作步驟見 [助教操作單](../../docs/manual-acceptance.md)。本 feature 上述結果是代理執行的自動化測試；三分頁畫面的實測及真人操作須在整合版本留下各自的紀錄。

## Phase 7: Convergence

- [ ] T011 在整合版依 `specs/002-live-round/quickstart.md` 測老師與 A、B 三分頁，記錄開始／結束自動切換的實測秒數、登入 A 場學生讀取其他場遭拒的 HTTP 結果、B 組在開放期的畫面及回應皆無 A 組資料。代理測量與真人操作各別記錄。依據 SC-201、FR-201、FR-205（partial）。
