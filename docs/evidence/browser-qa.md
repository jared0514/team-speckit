# 三個瀏覽器視角的驗收狀態

2026-11-26，驗證代理執行獨立 HTTP 整合情境，4 passed。其瀏覽器腳本成功啟動測試用應用程式服務，接著在啟動 Chromium 時失敗。桌面 Edge 的操作核准逾時。主代理依這次回報登記，尚無三個瀏覽器畫面完成全程的實測秒數。

[瀏覽器腳本](../../tests/browser/workflow.cjs) 會為老師與甲、乙兩組建立獨立階段，在兩種本機練習版面逐一驗證登入、開放、作答、截止、個資隔離及原表回填。若本機已備妥 Node、Playwright 和可啟動的 Chromium，可在專案目錄用 `node tests/browser/workflow.cjs` 重跑。`CLASSROOM_TEST_BROWSER` 可指定相容瀏覽器的可執行檔。人工核對順序在 [助教操作單](../manual-acceptance.md)。

R-01～R-07 的資料層與 API 證據、兩種真實 Google 表的桌面 OAuth 驗證均已另存。002 的 T011 保留現場三視角及同步時限檢查。
