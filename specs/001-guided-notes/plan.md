# Implementation Plan · 001 匯入單題學習單

**分支** `feature/001-guided-notes`　**日期** 2026-11-25　[功能規格](spec.md) · [三組共用介面](../../docs/contracts.md)

## 預期結果與技術環境

老師貼上有讀取權的 Google Sheets 教學副本，即可預覽分頁名與原表題序。匯入不寫入 Google。002 保存映射；003 匯出時請此模組重讀並精準寫回。另附兩種本機練習版面，供同學在課前練習。

| 項目 | 選擇與驗證 |
| --- | --- |
| 執行環境 | 本機 Windows、Python 3.12、FastAPI；001 模組在服務端執行。 |
| Google | `google-api-python-client`、`google-auth-oauthlib` 和 Sheets v4；使用已授權的桌面 OAuth token。選定分頁後一次讀取其格值與型別。 |
| 儲存 | 練習表用活動專屬 JSON；002 在 SQLite 中保存題目映射。真實試算表保留在老師帳號。 |
| 處理規模 | 逐行尋找表頭，再線性掃描資料列；以官方六題與第二份位移、不同題數的樣本驗證。每次匯出送出一批精確格位更新。 |
| 測試 | pytest 檢驗輸入、實際 HTTP 請求參數的替身及本機檔。實際授權與老師操作各自記錄。 |

## Diagram First 與模組分工

| 先有的藍圖 | 對應設計 | 對應驗證 |
| --- | --- | --- |
| [組件圖](../../diagrams/001-component.puml) | Web 先檢查老師身分，再選 Google 或練習來源；讀取及解析完成才呼叫 Store。 | 學生遭拒時不發 Google 請求；失敗不產生活動。Web 整合由主分支負責。 |
| [類別圖](../../diagrams/001-class.puml) | SheetGateway 產生快照，parse_notes 產生可序列化映射；附公式位置以區分純文字。 | 同一份資料可供 002 保存、003 重讀；測試逐題 ID、欄列及原值。 |
| [時序圖](../../diagrams/001-sequence.puml) | URL、帳號／權限、格式分別處理；通過後才建立活動。 | 分頁改名仍能找到同一 gid；錯誤回應為繁中，不含帳號憑證或 Google 原始回應。 |

## 實作位置及順序

1. 在 `src/classroom/sheets.py` 定義快照及來源契約，接 `src/classroom/errors.py` 的共用錯誤。先完成保留型別的讀取、表頭辨識，驗證官方版面。
2. 同一模組補齊欄列位移、空白列、重複或歧義拒收，再接獨立的練習副本及精確寫入。
3. 用 `tests/test_sheets.py` 驗證純解析、Google 呼叫形狀與本機練習。主分支整合時按 [quickstart](quickstart.md) 走真實 Sheets 與角色流程。
4. 設計、決策、資料、介面、任務分別在本資料夾的 [研究](research.md)、[資料模型](data-model.md)、[Python 契約](contracts/sheets.md) 及 [任務](tasks.md)。

## 憲章門檻

| 原則 | 研究前檢查 | 設計後檢查 |
| --- | --- | --- |
| I 可追溯 | R-01、R-02、R-07；D-03、D-04 已定位。 | 任務對應可重跑的驗收，跨組決策由真人確認。 |
| II 圖先行 | 001 三份 PUML 與 PNG 已入 Git。 | 上表逐張對照組件、資料與失敗分支。 |
| III 角色與順序 | 匯入限老師。 | Web 負責認證；未驗證的呼叫不能取得快照。 |
| IV 原表及憑證 | 專用 Google 副本和本機練習有獨立來源。 | 精確格位使用 stringValue；匯入與取證不輸出金鑰。 |
| V 可重做的證據 | 規格具三個獨立操作故事。 | 快速驗證區分自動測試、練習、真實帳號與人工操作。 |
