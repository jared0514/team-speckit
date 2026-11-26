# 003 實作與三圖核對

主線在合入修訂版 001 後，執行 `.\.venv\Scripts\python.exe -m pytest -q tests/test_export.py tests/test_workflow.py` 得到 34 passed，含 30 個回填測試與 4 個跨功能 HTTP 情境。

| 圖 | 對照程式及結果 |
| --- | --- |
| [組件](../../diagrams/003-component.puml) | `classroom.main` 驗證老師，`Store.export_data` 只交出已結束活動的映射及勝方。學生能看到結束後的勝方。學生匯出或查閱別場會遭拒。 |
| [類別](../../diagrams/003-class.puml) | `export_winners` 重讀 001 的 SheetSnapshot 並重建 mapping；逐一比對題號、題文、列、欄與公式型別。若已是相同文字則計為 unchanged。 |
| [時序](../../diagrams/003-sequence.puml) | 完整預檢後一次寫入。測試涵蓋結構異動、既有公式、一格衝突使整批零寫入、結果未知後重讀，以及 `(1)` 和等號開頭的合法答案。 |

真實 Store 與本機練習表做過六題版 G5/G7 及三題版 B7/B10 的活動；每次只改兩格，第二次寫入零格。另有已連線 Google 帳號的獨立儲存格測試，詳見主線 [Sheets 驗證紀錄](../../docs/evidence/sheets-qa.md)。T307 由操作者實際完成桌面 OAuth、線上活動、唯讀帳號及真人操作後再勾選。
