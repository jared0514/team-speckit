# Google Sheets 真實分頁讀寫驗收

2026-11-26，由 003 結果回填代理透過已連線的 Google Sheets 帳號操作「軟工期末專案｜SpecKit 搶答測試用學習單」。本次驗收涵蓋 R-02、R-07 的兩種版面與原表保護。最後一次複查時間為 02:53:30 UTC。

## 測試前核對

| 對象 | 數字 ID | 核對結果 |
| --- | --- | --- |
| 學習單 | 1167716485 | 原分頁保留作為比對基準，本次所有寫入均指向兩張 QA 分頁。 |
| SpecKit_QA_mww5a7na_course | 263831713 | 與原學習單六個題號、題文、原有格式及作答位置相符。 |
| SpecKit_QA_mww5a7na_shifted | 263831714 | D7:F7 為「作答、題目、題號」，A、B、C 三題分別位於第 8、10、11 列。 |

## 實際操作與結果

1. 從試算表重新讀取三張分頁的名稱及數字 ID。分段掃描原分頁和六題 QA 的 `A1:Z998`、位移 QA 的 `A1:Z1000`。核對值、輸入格式、儲存格註記、資料驗證、智慧型方塊及文字格式區段。六題版與原分頁的這些資料一致，位移版符合原先的三題測試資料，四個目標格均空白。
2. 送出一批四個單格更新，只指定 `userEnteredValue`。回應含四筆成功結果。以下是重新讀回的原始型別與值。

| 版面 | 題號 | 作答格 | 讀回型別 | 讀回內容 |
| --- | --- | --- | --- | --- |
| 六題 | 1 | G5 | `stringValue` | `=原樣文字` |
| 六題 | 2 | G7 | `stringValue` | `第二題測試` |
| 位移三題 | A | D8 | `stringValue` | `=原樣文字` |
| 位移三題 | B | D10 | `stringValue` | `第二題測試` |

3. 再讀取上述完整範圍，逐格比對測前快照。兩張 QA 的差異恰為四格純文字，非目標格差異 0，原有格式差異 0。兩個等號字串均維持純文字。
4. 清理前再次核對分頁名稱、數字 ID、分頁屬性及三張表的格資料，結果符合測後快照。清除兩張本次專建 QA 分頁後，重新取得試算表分頁清單，確認僅餘「學習單」1167716485。其 `A1:Z998` 的上述儲存格資料與本次測前一致。

## 驗收邊界與待辦

這筆紀錄的執行者是代理，操作途徑是 Google Sheets 已連線帳號。使用者的桌面 OAuth、專案 FastAPI 經 `SheetGateway` 直連 Google 的全程回填、唯讀帳號拒寫及真人三視角驗收需分別留證。此步完成時本機尚無 `.secrets/token.json`。測試未經本機轉送服務，並以 Google 回傳的儲存格資料驗證結果。

## 後續實測 · 桌面 OAuth 與專案直連通過

2026-11-26，使用者在自己的 Windows PowerShell 執行 `authorize.py`，完成 Google 同意。主代理核對本機已生成且可載入的 token，接著由使用者從同一個 PowerShell 執行 `tools/verify_google.py`。主代理讀取 `.runtime/google-qa.txt`，其三行與使用者回報完全相同：

~~~text
PASS: 6 questions, two student teams, two exact cells, all formats preserved, repeat 0 writes.
PASS: 3 questions, two student teams, two exact cells, all formats preserved, repeat 0 writes.
Removed 2 test tabs.
~~~

這次測到專案自己的 FastAPI、Store 和 SheetGateway。兩張表均由兩組登入、送答、結束並確認勝方，再以桌面 OAuth 對 Google 寫入和讀回。原版目標 G5/G7，位移版目標 D8/D10；每份首次匯出為 2 格，重送為 0 格。測試逐格比對輸入值、使用者設定的格式、註記及合併範圍，等號開頭的答案維持文字。程式已清理該次建立的兩張分頁。可重跑命令見 [README](../../README.md)。

Codex 受管終端使用同份有效 token 連線時，底層曾在收到 HTTP 回應前回傳 PermissionError 13。上述成功操作由使用者本機網路完成。唯讀帳號拒寫仍只有替身驗證，三個瀏覽器視角的真人操作仍待驗。
