# Python 介面 · 學習單

實作位置 `src/classroom/sheets.py`。公開欄位與錯誤格式和[共用契約](../../../docs/contracts.md)一致；呼叫方負責老師認證及活動階段。

| 方法 | 輸入與輸出 | 失敗行為 |
| --- | --- | --- |
| `SheetGateway(data_dir, secrets_dir)` | Path 型別的資料與憑證目錄；無需在啟動時授權。 | 沒有 Google token 時仍可使用本機練習。 |
| `new_demo(layout) -> str` | basic 或 shifted；回傳獨立持久副本識別。 | 不支援的版面回報操作錯誤。 |
| `read(source, reference) -> SheetSnapshot` | 選 Google 網址或練習識別；回傳[快照](../data-model.md)。Google 額外追蹤真公式格。 | 分別回報來源無效、檔案／分頁不存在、本機尚未授權、存取被拒或暫時連線失敗。 |
| `parse_notes(snapshot) -> dict` | 依同一列表頭「題號」「題目」「作答」定位；每題恰有一個答案格。 | 表頭重複、無題、缺少題號／題文、重複 ID、子題或無法辨識的列，回報格式和必要位置。 |
| `write(snapshot, updates) -> None` | updates 為 (row, col, text) 清單；空清單為成功無動作。僅設定目標格的字串值。 | Google 回報失敗時傳 AppError；逾時提示先重讀。上層 003 先核對衝突、公式與空位。 |

例：題號位在 B5，題文在 C5，作答表頭在 G 欄，輸出 `{"id":"1","prompt":"這組資料的中位數是多少？","row":4,"col":6,"original":"","original_is_formula":false}`。上層驗收以學生組、題次及工作表順序核對；題號不假設連號。
