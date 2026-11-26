# 基本功能驗證

2026-11-26 在專案根目錄執行 `.\.venv\Scripts\python.exe -m pytest -q`，得到 **78 passed**。

| 程式與數量 | 測得的行為 | 課程需求 |
| --- | --- | --- |
| `tests/test_sheets.py` 33 項 | 動態辨識兩種題數與版面、選擇分頁、拒絕模糊表頭、區分公式與純文字。範圍測試使用 Google API 替身與本機練習表。 | R-02、R-07 |
| `tests/test_store.py` 11 項 | SQLite 受理順序、同組重送、同題競爭、截止交易、分角色可見欄位。 | R-01、R-03～R-06 |
| `tests/test_export.py` 30 項 | 精準格位、衝突整批拒寫、重送零新增、保護公式、等號及括號字串。 | R-07 |
| `tests/test_workflow.py` 4 項 | FastAPI、SQLite 與兩種持久化練習表跑完整活動。測跨場拒絕、開始／截止、開放時乙組回應在甲組提交前後完全相同、老師看得到受理順序、截止後三方勝方一致、只修改指定格，以及重啟讀回。 | R-01～R-07 |

另以 `run.py --port` 和暫存資料目錄啟動 Uvicorn，以實際本機 TCP 請求 `/`、`/teacher`、`/student`、`/static/app.js`、`/static/styles.css`，五項皆回 200。老師登入成功並建立六題、兩組活動。

[助教操作單](../manual-acceptance.md) 有重跑步驟。[Google Sheets 驗收](sheets-qa.md) 記錄線上四格讀寫。瀏覽器與人工、桌面 OAuth 目前狀態列在 [Checkpoint](../CHECKPOINT.md)。
