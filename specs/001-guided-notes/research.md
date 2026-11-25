# 研究與決策 · 001

| 問題 | 採用作法與原因 | 評估過的作法 |
| --- | --- | --- |
| 如何認出原分頁？ | 解析 Sheets 網址的 spreadsheetId 及 query／fragment 的 gid；未指定時從 Google 的分頁順序選第一張並存下 gid。往後用數字 sheetId 定址，改名後仍可匯出。 | 用分頁名作鍵需要處理改名與特殊引號。 |
| 如何保存原格型別？ | 用 `getByDataFilter` 選指定 sheetId，索取 `userEnteredValue`，把公式原文放在快照 grid，另保存真公式格的座標。學生的純文字可能也以等號起頭。 | 只讀畫面顯示值會遺失原公式；只判開頭等號會誤認字串。 |
| 如何保留其他格、字型及公式？ | 每個指定格一項 `updateCells`，指定起點與單格資料，只更新 `userEnteredValue` 的 `stringValue`；同批提交。003 決定允許寫哪些格。 | 整表覆蓋或以 USER_ENTERED 寫學生文字，可能更動其他格或讓內容被解讀為公式。 |
| 表頭、題號及空白的定義？ | 同一列中三個精確表頭各一次，允許首尾空白及位置更動；讀三欄皆空的列可跳過，半列、重複題號及子題樣式呈報列號。 | 把官方範本 G5 寫死會在第二份驗收表填錯位置。 |
| 第一次課堂練習？ | 提供 basic（六題）及 shifted（題量與欄位不同）兩個樣本；每次複製到獨立 UUID 檔，替換檔案才讓讀者看見完整新值。 | 多場活動共用一個練習檔會污染隔壁組。 |
| Google 同步的界限？ | 批次可防止同一次多格更新部分成功。003 在送出前重讀；若多人同時手動改表，請暫停編輯；逾時後應重讀核對再重送。 | 預檢與 Google 寫入間沒有跨系統交易，無法承諾協作者永遠看不到競態。 |

官方參考：[以 DataFilter 讀取](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/getByDataFilter) · [UpdateCellsRequest](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/request#updatecellsrequest) · [試算表批次更新](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/batchUpdate)。
