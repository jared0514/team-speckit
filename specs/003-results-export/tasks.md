# Tasks · 結果與原表回填

每一條對應 spec.md 的故事與驗收編號。單元測試、整合測試及真人驗收分別記錄。

## Phase 1 · 共用契約（所有故事的依賴）

- [x] T301 [US1] 核對 docs/contracts.md 以及本功能的三種圖，由 002 統一定義勝方、無人作答及活動階段。通過條件為 spec、plan、contracts/export.md 一致（R-04～R-07）。
- [ ] T302 [US2] 在 src/classroom/export.py 實作重讀來源、依序比對題號／題文／答案格結構；在 tests/test_export.py 以原版及移動版驗證必須使用匯入時的相對位置。依賴 001 的介面契約（R-02、R-07）。

## Phase 2 · 保護回填與重試

- [ ] T303 [US2] 在 src/classroom/export.py 依原題序累積一批文字更新，省略未得勝題，回報 written、unchanged。驗證零勝方、同值重送、等號開頭的文字、公式格與原公式後來被清空。依賴 T302（R-07）。
- [ ] T304 [US3] 在 tests/test_export.py 驗證權限不足、身分錯誤、題文／題格改動、重複或未知勝方題號、第三方內容與原非空值。所有預檢失敗必須零格寫入。驗證寫入成功回應遺失後可安全重試。依賴 T302、T303（R-07）。

## Phase 3 · 整合與交付

- [ ] T305 [US1] 於整合 repo 依 quickstart.md 操作 main.py 的 API，驗證未結束、學生、外場均不能匯出；結束後三個合法視角得勝結果一致。依賴 001、002、Web（R-01、R-03～R-06）。
- [ ] T306 [US2] 以真的 Store + SheetGateway 整合兩種練習版面，依 spec 及圖表核對匯出前後。證據寫入本功能 converge.md 或專案測試報告（R-07）。
- [ ] T307 [US3] 真人在有編輯權限的 Google 測試副本完成回填；另核對只讀權限拒絕及不同版面。記錄實際執行時間與結果。依賴 Google 帳號、使用者操作與 T305、T306（R-02、R-07）。
