---
name: "git-manager"
description: >-
  Git 工作流管理單一入口。負責強制執行提交規範（Conventional Commits）、
  管理分支生命週期，並逐步演進為自動化 PR 處理與 AI Code Review 系統。
---

# git-manager

本 Skill 旨在將 Git 操作從「隨意提交」轉化為「工程化管理」。透過統一的接口，確保所有提交紀錄具有高度的可讀性與可追溯性，並為未來對接部門統一規範提供可配置的基礎。

## 交付成果

- 符合規範的 Git Commit 紀錄（`type(scope): description`）。
- 標準化的分支管理流程。
- (未來) 自動生成的 PR 描述與 Review 報告。

## 執行流程

### 步驟 1：變更分析 (Pre-commit Analysis)
在執行任何提交前，必須先分析工作區變更：
```bash
git status
git diff --cached
```

### 步驟 2：生成規範化訊息 (Message Generation)
根據變更內容，參考 `git-config.json` 中的類型定義，生成建議訊息：
- **格式**：`<type>(<scope>): <description>`
- **常用類型**：
    - `feat`: 新功能 (New Skill, New Tool)
    - `fix`: 修復 Bug
    - `refactor`: 代碼重構 (不改變功能)
    - `docs`: 僅文件變更
    - `chore`: 雜事/環境配置
    - `test`: 新增或修正測試案例
    - `build`: 影響建置系統或外部依賴的變更
    - `ci`: CI 設定變更

### 步驟 3：確認與提交 (Confirmation & Commit)
1. AI 提出建議訊息。
2. 確認訊息符合規範且準確描述變更。
3. 執行提交：
   `git commit -m "<standardized_message>"`

## 發展路線圖 (Roadmap)

本 Skill 將分階段演進，以適應從個人開發到部門協作的轉變：

- [x] **階段 1：規範化提交 (Current)** $\rightarrow$ 實作基於配置文件的 Conventional Commits 流程。
- [ ] **階段 2：分支策略管理 (TBD)** $\rightarrow$ 實作 `feature/`, `fix/`, `hotfix/` 分支自動化建立與合併流程。
- [ ] **階段 3：PR 自動化 (TBD)** $\rightarrow$ 自動生成 PR 描述、檢查衝突並驗證提交紀錄完整性。
- [ ] **階段 4：AI Code Review (TBD)** $\rightarrow$ 在 PR 提交前進行靜態分析，提供改進建議並攔截不符合規範的代碼。

## 配置與擴展
本 Skill 採用配置驅動設計。所有提交類型、範圍 (Scope) 及訊息模板均定義在 `git-config.json` 中。當部門發布統一 Git 規範時，僅需更新此配置文件即可完成遷移。

## 限制與注意事項
- **歷史修正**：除非必要，否則不建議對已推送 (Push) 的歷史紀錄執行 `rebase` 或 `amend`。
- **權限**：僅操作目前授權的 Repo，不擅自修改全域 Git 設定。
