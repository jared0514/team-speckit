# SQLite 資料模型

| 欄位 | 約束、來源與用途 |
| --- | --- |
| `Activity.id` | 資料庫配置整數主鍵，識別一場活動。 |
| `Activity.title` | 非空白活動名稱。 |
| `Activity.stage` | 初值 ready，只允許 ready → open → closed。 |
| `Activity.mapping` | 保存 001 產生的完整映射快照，含 source、reference、sheet_title、依原順序排列的 questions 及各題座標與原值。 |
| `Team.activity_id` | 外鍵指向既有活動。 |
| `Team.name` | 同一活動內唯一的非空白組名。與活動 ID 合成主鍵。 |
| `Team.code` | 隨機產生，全庫唯一，登入時辨識組別及活動。每活動至少一組。 |
| `Submission.sequence` | 受理時配置整數主鍵，成功提交後固定。 |
| `Submission.activity_id` | 與組名一起參照該活動的組別。 |
| `Submission.team` | 組名必須屬於這一場活動。 |
| `Submission.question_id` | 字串，必須存在此場映射的題號。活動、組別、題號合併唯一。 |
| `Submission.answer` | 非空白字串。儲存原始文字並逐字比對重送，以保留學生原答。 |

## 虛擬結果

每題取具最小受理序號的提交，組合成 question_id、team、answer。依原題序排列；沒有提交的題目留在活動的 questions 清單，在 winners 中省略。這份結果只於 closed 階段提供。完整認證及序列化邊界見 [契約](contracts/store.md)。

## 寫入與讀取的一致性

新建活動和所有組別在同一交易寫入；重複組名或建立失敗皆回滾。送答取得寫鎖後確認身分與組別，依唯一鍵比對原答。曾受理的逐字相同內容即使 closed 仍只讀回原收據；新答須在 open 並通過題號與內容檢查。改答回 409。結束須取得同一把寫鎖。一次 state 或 export_data 讀取共用一個讀取交易，使階段、持久提交與勝方來自同一快照。
