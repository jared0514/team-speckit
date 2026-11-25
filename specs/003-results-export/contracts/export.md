# 回填契約

Web 入口 `POST /api/activities/{id}/export`。Web 層驗證老師，Store 驗證活動已結束。函式 `export_winners(gateway, mapping, winners) -> dict` 使用服務端保存的資料。見 [跨功能契約](../../../docs/contracts.md)。

| 順序 | 處理 |
| --- | --- |
| 1 | Store.export_data(id) 傳回原表映射與逐題固定勝方。 |
| 2 | gateway.read(source, reference) 重讀相同工作表。parse_notes(snapshot) 重建映射，比對來源與依序排列的 (id, prompt, row, col)。 |
| 3 | 每個得勝題號唯一並對應單一題。實際公式拒寫；現值為得勝文字計入 unchanged。其餘新寫入須符合原值與目前值皆為空白、且匯入時非公式的條件，否則整批停止。依原題順序組合寫入。 |
| 4 | 送出一次 gateway.write(snapshot, updates)，更新由零起算之列、欄及純文字組成。待寫格數為零則略過外部寫入。 |
| 5 | 成功回傳 `{"written":1,"unchanged":1}` 等實際格數。結構、內容或結果對應衝突為 409，讀取、授權與遠端錯誤沿用 001 的 AppError。 |

結果查詢使用 `GET /api/activities/{id}`。前端依 questions 順序顯示所有題，再以 winners 對應勝方；缺項即無人有效作答。老師可用 `GET /api/activities/{id}/worksheet` 核對寫入前後原表。
