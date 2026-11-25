# 手把手驗證 · 匯入單題學習單

從 `team-speckit` 專案根目錄使用 PowerShell。以下列出實作完成後的預期結果；真實 Google 與真人實際操作日期另登錄。

1. 先檢查 Python 環境，再執行範圍測試。PowerShell 執行 `$env:PYTHONPATH='src'`，接著執行 `.\.venv\Scripts\python.exe -m pytest -q tests/test_sheets.py`。這組案例檢查標準版、位移版、題組與重複資料拒收、分頁識別、公式與字串，以及每場獨立的練習檔。
2. 在整合後的主專案執行 `.\.venv\Scripts\python.exe -m uvicorn classroom.main:create_app --factory --app-dir src`，開啟 http://127.0.0.1:8000/teacher ，在本機輸入老師金鑰。選「本機練習」連續建立兩場活動，記下兩場的題數。原始版應有六題；位移版題數不同，換一場作答時保有各自的原值。
3. 要驗收真實 Google，將自己的 Desktop OAuth 檔放進 `.secrets/credentials.json`。到專案上層執行 `.\team-speckit\.venv\Scripts\python.exe .\tools\check_sheets.py speckit`，由本人在畫面選擇有編輯權的教學副本帳號；請只記錄成功或錯誤類別。若未授權，先用步驟 1–2 練習。
4. 回老師頁選 Google Sheets，貼上指定分頁的教學副本網址；對照工作表分頁名及六個題號。第二份副本應有不同題數、挪動表頭與答案欄，確認畫面題序與工作表一致。用含重複題號的練習副本再試，應出現原因且活動數不增加。
5. 拿學生登入碼開學生分頁，以學生身分請求建立活動。整合驗收應顯示權限錯誤，學生畫面與回應只含允許的本次題號。最後進行 003 的回填驗收，逐一核對目標與非目標格。
6. 交付時分列「pytest／替身」「本機練習」「真實 Sheets」「真人驗收」。真實帳號未授權時保留待驗；截圖避開登入碼、老師金鑰、權杖及用戶端憑證。
