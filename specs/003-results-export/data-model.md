# 003 資料模型

| 實體／提供者 | 資料 | 條件 |
| --- | --- | --- |
| 匯入映射／001 | source、reference、sheet_title、questions | 同一活動辨認原表的固定資料。 |
| 題目映射／001 | id、prompt、row、col、original、original_is_formula | 題號唯一，原表位置以零起算，original 是匯入當時值。 |
| 工作表快照／001 | source、reference、title、grid、formula_cells | 含原始公式座標，避免與等號開頭的文字混淆。 |
| 得勝紀錄／002 | question_id、team、answer | 由已結束活動提供，每題最多一筆。無得勝題不列於 winners。 |
| 更新／003 → 001 | row、col、答案文字 | 每個目標只寫一次，所有目標檢查後才送出。 |
| 收據／003 | written、unchanged | 兩者加總等於有獲勝組的題數。未作答題不列入。 |

活動階段 ready → open → closed 由 002 維護。匯出不改變活動階段。
