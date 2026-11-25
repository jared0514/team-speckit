# 本輪使用者輸入

## 開發任務（原文）

開始實作speckit專案 記得多一層執行流程架構(用agent代替我本來在作業中該扮演的角色  並把該agent的指令輸入都記錄下 讓我繳交AI對話紀錄、實作方法) speckit的結果要求有SpecKit 組會檢驗constitution、spec、plan、tasks、圖表(
Digram First Development)   SpecKit 組有做出子功能拆分   開發流程規格與程式碼平⾏存放，⼀個
 feature 
⼀個資料夾 架構如下project-root/
├── .specify/
│   ├── memory/
│   │   └── constitution.md      ← 
專案憲章（全域套⽤）│   ├── scripts/
│   └── templates/               ← 
各階段的產出範本│
├── specs/                       ← 
規格⽂件（由⼯具管理）│   ├── 001-utils/               ← Feature 1
：共⽤底層│   │   ├── spec.md
│   │   ├── plan.md
│   │   ├── tasks.md
│   │   ├── data-model.md
│   │   ├── research.md
│   │   └── contracts/cli.md
│   ├── 002-operation-project/   ← Feature 2
：
Project 
資源封裝│   ├── 003-operation-repo/      ← Feature 3
：
Repo 
資源封裝│   │   .   
│   └── 008-runbook-create-proj/ ← Feature 8
：開案流程│
└── src/                         ← 
程式碼相關檔案        {任何不懂之處 先去查詢期末專題說明.pdf 或上課教材的pdf檔  並向我提問  開始執行後復述你需要向我回報事項   我現在的角色類似於助教檢核分數事項 並在你方向不清楚提引導}

## 使用者在 OAuth 問題的答覆（原文）

這輪一起授權，我會把 Desktop OAuth 檔放到 team-speckit\.secrets\credentials.json

以上屬使用者指示。課堂工作表內容、憑證及登入碼不納入對話交件。

## 續作與 Git（使用者原文）

繼續執行動作  為每次token使用量達上限設斷點(有辦法達成嗎 從上次中斷地方開始做)       記得產品負責人agent的speckit vibe coding對話開發紀錄都須保存 讓我交AI對話紀錄、實作方法 並且你是每個feature皆有git嗎
