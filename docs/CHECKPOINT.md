# SpecKit 開發斷點

## CP04 · 三個功能已合入主線

2026-11-26 從前輪已提交及已暫存的工作恢復。三個核心模組已進 main，001 驗證與圖表核對整合至 `b2d60ee`。在整合後的工作區執行 `.\.venv\Scripts\python.exe -m pytest -q` 得到 78 passed。此時前端、跨功能驗收腳本與操作指引仍在整理。接手資訊見 [Session](SESSION.md)。使用者要求在基本功能結束時暫停，下一迭代須先討論。

## CP03 · 三個 Plan、Tasks 與 Analyze 已整合

001 計畫 `4eea59c`、002 計畫 `6dce36c`、003 計畫 `92b023c` 均已合進 main `b654e24`。共享契約已同步截止後重送與公式保護。下一步讀代理核准紀錄，再按三個功能的 tasks 進行實作。帳號授權獨立檢核，尚待 Desktop OAuth 檔案。

## CP02 · 三個規格分支已整合

三個 feature 均有獨立工作樹及設計 commit。001 為 `43df98d`、002 為 `73a2e2d`、003 為 `2c15123`。main 整合點為 `ac4f66e`。九張圖均已轉成 PNG。產品負責人的第 06–07 段對話說明截止後的原收據、公式與衝突處理。下一步由三個功能分支補上修訂與 Plan、Tasks、Analyze，通過代理檢核後才開始實作。由新往舊讀本檔。

本檔與 Git 歷史一起使用。額度可能在任意指令前後耗盡，系統無法保證在精確的 token 門檻執行回呼。每個可驗證階段、代理交接、通過測試或發現阻礙時主動保存；恢復時先比對磁碟、分支與實際測試結果。

## CP01 · 恢復原先的 Specify 工作

- 已確認憲章、三個 feature 的 spec 與 requirements checklist、共用契約，以及產品負責人原文 01–05。基底 commit 為 b5a8189。
- 斷點時沒有應用程式實作。001 的 PNG 待確認或重繪；002、003 各有三份 PNG。
- 下一步：以 PlantUML CLI 重繪九圖並核對；逐 feature 建立 design commit，讓產品負責人審查，再進 Plan/Tasks/Analyze。
- 角色分工：產品負責人代理的輸入與回覆在 [逐字紀錄](evidence/02-owner-transcript.md)。實作者、QA、使用者人工驗收分開列名。
- 恢復命令：`git status --short --branch`、`git branch -avv`、`git log --graph --decorate --oneline --all -20`、`git worktree list`。
- 尚需核實：Google 桌面 OAuth 的本機授權、兩組真人一致性、最後 Demo 與交件。不要把尚未執行的人工工作標為完成。
