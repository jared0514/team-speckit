# Analyze · 003 規格一致性

日期 2026-11-25。於 feature/003-results-export 以 SpecKit 的 check-prerequisites.ps1 -Json -RequireSpec -RequireTasks -IncludeTasks 取得目前功能，讀取 constitution、spec、plan、tasks、二份跨功能資料契約及三張圖進行唯讀核對。

| 檢查 | 覆蓋 | 結果 |
| --- | --- | --- |
| FR-301、FR-302 的角色可見與得勝定義 | T301、T305；組件圖、類別圖；002 的 state、export_data | 一致；未得勝題由 questions 補列。 |
| FR-303 的角色及階段 | T305；Web / Store；時序拒絕分支 | 一致；匯出只消費老師已獲准的 closed 結果。 |
| FR-304、FR-305 的結構核對及格位更新 | T302、T303、T306；三圖；001 的 parse_notes 及 write | 一致；按原題序寫入，真正的公式與等號文字透過快照公式座標區別。 |
| FR-306 的拒絕與恢復 | T303、T304、T307；時序圖；research.md | 一致；原先與目前都空白才可新寫；同文字可重送。權限錯誤保留測試證據。 |

核對了成功、拒絕與重試三條流程。狀態由 002 統一提供、來源由 001 統一提供，003 沒有重算順位。自動化、實際 Google 授權及真人測試依任務分別記錄。設計階段無阻斷矛盾；實作與實表通過狀態由 Converge 另行填寫。
