# 實作方法與開發紀錄

## 使用者、產品負責人代理與實作者

使用者以助教視角檢查交件。產品負責人代理讀課程 PDF，發出七段 SpecKit 指令並裁定跨 feature 的開發順序。主代理負責規格的共用契約、Web 入口、整合及查證。三個功能執行者負責各自的設計、程式與測試，另有介面及獨立驗證執行者。這些角色皆為 AI；真人分工、心得與人工操作應由參與人自行補上。

[原始任務](evidence/00-user-request.md) · [首次委派](evidence/01-delegation.md) · [產品負責人雙向逐字紀錄](evidence/02-owner-transcript.md) · [跨組基線](acceptance.md) · [恢復斷點](CHECKPOINT.md)

## 為什麼切成三個功能

| 功能 | 可獨立驗收的結果 | 交接資料 |
| --- | --- | --- |
| [001 匯入](../specs/001-guided-notes/spec.md) | 換一張不同欄位、不同題數的學習單，仍能核對題目位置 | 提供穩定試算表與分頁識別、題號、題文、答案格位置及匯入時的原值 |
| [002 搶答](../specs/002-live-round/spec.md) | 老師控制階段，兩組接近同時提交後只有一個勝方 | 保存 001 映射；提供已結束活動的逐題勝方 |
| [003 回填](../specs/003-results-export/spec.md) | 指定得勝答案回到原表，重送可核對，無關儲存格完整 | 消費 001 映射與 002 勝方，在整批預檢後寫入 |

## 從規格到可驗證的程式

1. 檢查《期末專題說明》第 1–3、5 頁、《SpecKit 教學》第 11、17、19、21 頁與 AIDLC 第 28 頁。前者界定課程核心與繳交要求，後兩者定義如何產生、檢查及修正規格。
2. 執行 SpecKit 的 constitution 範本解析器，將課程原則寫入 [.specify/memory/constitution.md](../.specify/memory/constitution.md)。產品代理以 D-01～D-04 為暫定規則；這些選擇仍保留真人跨組確認欄位。
3. 每個 feature 使用官方 create-new-feature.ps1 指定名稱，產生 specs/ 的資料夾、spec.md 和本地 feature 指標。分別列出可觀察行為、成功標準、拒絕條件及需求檢核清單。
4. 在 Specify 階段把九個 .puml 放在 [diagrams/](../diagrams)，以 Java 21 / PlantUML 1.2026.10 的 -failfast2 與 -tpng 產出同名 PNG，之後才編寫 Plan。每個 feature 的設計有獨立 Git commit。
5. 對照 [共用介面](contracts.md)，以 feature 的工作樹執行 setup-plan.ps1、setup-tasks.ps1、check-prerequisites.ps1，確認 FEATURE_DIR 指向正確子目錄。再從每項任務追蹤程式、測試與未完成的真人檢核。

6. 在 001 先測題號、題文、作答表頭的定位，再將座標與原始格型別交給 002。002 以 SQLite 交易分配受理順序，學生查詢由伺服器依登入碼決定可見欄位。003 重讀同一分頁，逐格核對結構與原值後才整批回填。不同版面與重送測試用預先列明的格位核對整張練習表。
7. FastAPI 將三個模組接到老師／學生頁；瀏覽器用各分頁的 sessionStorage 保存登入身分。主線驗收使用真正的應用程式工廠、SQLite、兩版持久化練習表與啟動入口。實體 Google 副本另以已連線帳號核對四格純文字和未動格；Desktop OAuth 的驗收結果獨立登記。

分工原文請見 [產品負責人與主開發者](evidence/02-owner-transcript.md) 及 [主開發者與程式代理](evidence/04-developer-prompts.md)。驗收結果與操作起點請見 [Checkpoint](CHECKPOINT.md) 及 [README](../README.md)。

## 查閱 Git 歷史與接手

在 team-speckit 的 PowerShell 使用：

~~~powershell
git log --graph --decorate --oneline --all
git log --oneline -- specs/001-guided-notes diagrams/001-class.puml src/classroom/sheets.py
git log --oneline -- specs/002-live-round diagrams/002-sequence.puml src/classroom/store.py
git log --oneline -- specs/003-results-export diagrams/003-sequence.puml src/classroom/export.py
git worktree list
~~~

每個 feature 在同一個 SpecKit 小組 repo 中擁有自己的 feature/ 分支。worktree 是該分支的另一個工作目錄，三組可同時修改各自檔案，最後以 merge commit 將變更整合到 main。另一小組的 OpenSpec repo 獨立於此。

## 證據範圍

對話檔標記發話角色，技術步驟是實際工作的整理。測試替身、可持久化的本機練習表、真實 Google API、AI 瀏覽器操作與真人驗收需分別註記。實際執行證據以最後的驗證報告及 Git 版本為準。
