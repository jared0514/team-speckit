# 重跑 003 回填驗收

在已建立環境的 team-speckit 根目錄切換到 PowerShell。

~~~powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -m pytest -q tests/test_export.py
~~~

1. 依根目錄 README 啟動系統，以老師及 A、B 兩組開三個視角。老師匯入並開啟活動，A 先送第 1 題、B 較晚送出，第 2 題保留無人作答。
2. 結束活動，三個視角均應看到 A 得勝。回填後，第 1 題原始空格寫入 A 的答案，第 2 題保留。再次回填應顯示此次寫入 0 格。
3. 換一張題數、行列均不同的表，重做驗收。另在匯入後移動答案欄，回填應報結構異動，整批零格寫入。
4. 用只有讀權限的 Google 帳號回填至少一題新答案，應提示確認編輯權限。登記操作人和結果，分清實際 Google 與本機練習表測試。
