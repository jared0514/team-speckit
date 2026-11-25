# Implementation Plan · 活動結果與原表回填

**Feature** `003-results-export`　**日期** 2026-11-25　**依據** [功能規格](spec.md) · [共用契約](../../docs/contracts.md)

## Summary

Web 層驗證老師，Store 驗證階段。003 消費 001 原表題格映射和 002 得勝紀錄；重讀後檢查整批，再送出一次指定格的文字更新。

| Specify 階段產圖 | 實作責任與驗證方式 |
| --- | --- |
| [組件](../../diagrams/003-component.png) | Web 驗證老師、Store 阻擋未結束活動。003 透過 SheetGateway 讀寫。路由整合測試涵蓋老師與學生。 |
| [類別](../../diagrams/003-class.png) | Store.export_data 傳回 mapping、winners；003 以 001 parse_notes 比對資料，將結果轉成 written、unchanged。 |
| [時序](../../diagrams/003-sequence.png) | 先重讀與核對所有題號及座標，再檢查所有得勝答案格；僅於整批通過後寫入。末題有衝突時應零寫入。 |

## Technical Context

Windows、Python、FastAPI、SQLite、本機練習表與 Google Sheets。結算資料由 002 的 Store 提供，001 的 SheetGateway 提供已授權的原表存取。003 在記憶體以線性時間和空間建立待寫清單；測試包含 pytest 服務測試與主專案的 API、瀏覽器整合。

## Constitution Check

- R-04、R-05、R-06 沿用 002 的角色投影及唯一結果；R-07 追溯至精確格位更新。
- 三張 Specify 階段圖已完成並渲染。Implementation 後逐圖核對。
- 保留原公式、變動值與無勝方題。OAuth 憑證由 001 處理。
- 以兩種版面、老師與兩組學生驗收。真實 Google 和模擬驗證獨立記錄。

## Project Structure

### Documentation (this feature)

[研究](research.md)、[模型](data-model.md)、[契約](contracts/export.md)、[操作與驗收](quickstart.md)、[任務](tasks.md) 與功能規格同置於本目錄。

### Source Code (repository root)

| 路徑 | 責任 |
| --- | --- |
| src/classroom/export.py | 預檢、更新批次及重試 |
| src/classroom/sheets.py | 001 的原表識別、解析及讀寫 |
| src/classroom/store.py | 002 的活動權限、狀態及逐題勝方 |
| src/classroom/main.py | 主程式的結果查詢、老師匯出及原表檢視入口 |
| tests/test_export.py | 003 的回填與失敗路徑測試 |

## Complexity Tracking

重試會比對現值，不必額外維護上次匯出時間或匯出狀態。Google 快照檢查與送出批次之間的外部協同編輯仍可能造成競態；老師應於寫回期間暫停改動原表。
