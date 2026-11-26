# 本輪工作上下文

## 接手先讀

這份交接對應目前 Codex Session 的實際對話。產品負責人代理取得使用者授權，代擬日常需求、提出 SpecKit 指令及審查設計。主代理將任務分派給三個功能實作者、介面與獨立驗證代理。真人保留檢核方向、Google 同意、跨組規則及下一迭代決策。

本輪以小組已核定的「課堂搶答」R-01～R-07 為範圍。老師匯入單題 Guided Notes，兩組學生搶答，截止後公布每題最早有效答案並回填原表。每組每題只能首次提交，相同重送可取回原收據；得勝取決於伺服器受理順序。題目位置、題數與工作表分頁由每次匯入動態辨識。使用者最後指定基本功能完成即停止，下一迭代須先討論。

## 還原 AI 工作依據

- 先讀 [Checkpoint](CHECKPOINT.md) 的最新一節，對照 Git 的 `main` 與三個 `feature/` 分支，再看各 feature 的任務勾選和驗收證據。
- [產品負責人與開發者逐字紀錄](evidence/02-owner-transcript.md) 保留指令、設計修訂、Implement 核准與評估。[實作方法](IMPLEMENTATION.md) 說明這些決策如何變成圖表、儲存模型、程式及測試。
- `src/classroom/sheets.py` 提供工作表快照與題格映射，`store.py` 保存活動與順位，`export.py` 重讀原表、檢查衝突與回填。`main.py` 組合三者並驗證角色。三個 feature 分支各有設計與實作提交。
- Google 桌面用戶端存放於本機 `.secrets/credentials.json`。Google 同意需使用者本人操作；`.secrets/token.json` 僅在成功授權後生成。把桌面 OAuth、Google 連接工具、兩份本機練習表、自動化與真人驗收分別記錄。

Git 可用 `git --no-pager log --graph --oneline --decorate --all` 檢視。課程憑證、老師金鑰及各組登入碼只留本機。

## 結束時的交接

基本功能撰寫本輪結束。產品負責人第 13 段作出可停止的決議。決議之後，使用者排除 Google 的 403，完成桌面同意並在本機跑完六題、三題兩場實表驗收。主代理已與本機測試輸出逐行核對。[真實 Google 實測](evidence/sheets-qa.md) · [主線 78 項檢驗](evidence/core-tests.md) · [主代理給各功能代理的原文](evidence/04-developer-prompts.md)。

下次開啟 Session，先與使用者討論驗收或下一迭代的範圍。三視角 GUI 和真人驗收、唯讀帳號實測、跨組確認與錄影交件各自留有待辦。
