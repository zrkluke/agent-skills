# 維護說明

[回到 README](../README.md)

## 收錄原則

- 收錄自己經常使用、值得標準化的工作流程。
- Skill 不依賴特定產品、程式碼庫或組織內部環境，方便跨專案使用。
- 共用指令可同時用於 Codex 與 Claude Code；平台差異以最少的調整處理。

## 設計原則

- 每個 skill 只有一份 `SKILL.md`，作為跨平台的唯一指令來源。
- 共用 frontmatter 僅保留 Agent Skills 標準的 `name` 與 `description`。
- 不要在共用內容使用 `$ARGUMENTS`、`${CLAUDE_*}`、`!` command injection 或其他 Claude Code 預處理語法。
- Codex 專屬的 UI、呼叫政策與 MCP 依賴放在選用的 `agents/openai.yaml`。
- 只有兩個平台的執行流程確實不同時，才建立由共同來源產生的平台檔案；不要手動維護兩份幾乎相同的指令。

## 相容性基準與資料來源

本 repo 採用 [Agent Skills 規範](https://agentskills.io/specification) 的可攜子集：skill 目錄必須包含 `SKILL.md`，frontmatter 的 `name` 必須與目錄名稱一致，`description` 必須說明功能與使用時機。

- [OpenAI：Build skills](https://learn.chatgpt.com/docs/build-skills) 說明 Codex 的 skill 結構、載入位置與選用的 `agents/openai.yaml`。
- [Anthropic：Extend Claude with skills](https://code.claude.com/docs/en/slash-commands) 說明 Claude Code 的 `SKILL.md`、載入位置與平台專屬擴充語法。
- [scripts/validate_skills.py](../scripts/validate_skills.py) 將共用 frontmatter 限制為 `name` 與 `description`，並拒絕 Claude Code 專屬的參數替換、環境變數替換與 shell injection，避免共用內容只在單一平台生效。

## 驗證

在 repository 根目錄執行：

```powershell
python scripts/validate_skills.py
```

此檢查會驗證本 repo 的可攜性約定與基本 skill 結構。GitHub Actions 會在 push 與 pull request 時自動執行相同檢查。

## 維護 OpenCode 文件工具

[安裝說明](../runtime/README.md)適用於整份 repo 和可攜 ZIP。安裝與打包程式共用 `runtime/install.py` 中的 `FILES` 清單，只收錄 `luke-document-reader`。新增或移動附屬檔案時，請同步更新清單。環境檢查與修復指引放在 [troubleshooting.md](../skills/luke-document-reader/references/troubleshooting.md)。

在有 uv 的開發環境，從 repo 根目錄執行文件和安裝測試，再打包。測試只會使用暫存目錄。

```sh
uv --no-config run --python 3.12 --locked --script skills/luke-document-reader/scripts/documents.py python runtime/test_runtime.py
python runtime/package.py
```

輸出檔在 `runtime/dist/luke-opencode-runtime.zip`。若修改文件腳本開頭的套件需求，先用 `uv --no-config lock --python 3.12 --script skills/luke-document-reader/scripts/documents.py` 更新相鄰的鎖定檔。更新內附的 uv 下載清單時，請從 [PyPI](https://pypi.org/project/uv/#files) 核對各平台的檔名與 SHA-256。
