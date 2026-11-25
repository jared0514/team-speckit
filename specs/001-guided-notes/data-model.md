# 資料模型 · 001

欄列均從 0 起算。試算表 B5、G5 分別對應 (4, 1)、(4, 6)。下表列出模組間讀寫的實際欄名。

| 欄位 | 定義與限制 |
| --- | --- |
| `SheetSnapshot.source` | `google` 或 `demo`。 |
| `SheetSnapshot.reference` | Google 是帶 spreadsheetId 與明確 gid 的標準網址。練習資料是無路徑 UUID 識別。 |
| `SheetSnapshot.title` | 真實分頁名稱或明示本機練習的標題。 |
| `SheetSnapshot.grid` | 依列儲存的二維資料；可有短列。空格以空字串表示，公式保留原文。 |
| `SheetSnapshot.formula_cells` | 零起算的真公式格座標集合；練習表預設為空。排序和實體顯示不依賴此集合。 |
| `Mapping.source`、`Mapping.reference`、`Mapping.sheet_title` | 依序繼承快照的來源、標準識別與分頁名稱。 |
| `Mapping.questions` | 非空陣列，保持原表題序；由 002 隨活動保存。 |
| `QuestionSlot.id` | 去除首尾空白後的唯一非空字串，保留文字題號。 |
| `QuestionSlot.prompt` | 非空題文。 |
| `QuestionSlot.row`、`QuestionSlot.col` | 唯一對應到一格的非負整數，即該題所在列和作答表頭所在欄。 |
| `QuestionSlot.original` | 匯入當時作答格中的文字，含空字串或公式原文；不移除空白。 |
| `QuestionSlot.original_is_formula` | 匯入時是否為真正的公式。此布林值供 003 保護原公式；舊映射缺欄視為 false。 |

讀取成功產生快照。只有 `parse_notes` 完整通過驗證，才產生可交給 Store 的映射。沒有方向不明的半成品狀態。003 每次匯出用標準識別取新快照，按其規格比對題目映射及原格狀態。
