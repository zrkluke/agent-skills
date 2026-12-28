# Luke Agent Skills

整理可跨專案使用的 Codex 與 Claude Code skills，也提供 [OpenCode 文件工具](runtime/README.md)和個人全域指令。

由 [Luke（zrkluke）](https://github.com/zrkluke) 維護 · [部落格](https://lukedevnotes.com/) · [原始專案與最新版本](https://github.com/zrkluke/agent-skills)。

## 怎麼選？

| 你現在想做什麼？ | 從這裡開始 |
| --- | --- |
| 先釐清現況與設計，或依已完成的規格開始開發 | [研究與實作](#研究與實作) |
| 找出變更中的設計問題、複雜度與相容性風險 | [程式碼審查](#程式碼審查) |
| 整理 Git 變更、建立 commit，或撰寫 PR 說明 | [提交與 PR](#提交與-pr) |
| 用台灣繁體中文寫文章、潤飾信件或翻譯介面文案 | [寫作與翻譯](#寫作與翻譯) |
| 讀取 Office 文件和 PDF，或檢查文件環境 | [文件處理](#文件處理) |

## Skills

### 研究與實作

- **[從研究到實作](skills/luke-research-to-code/)**（`luke-research-to-code`）：需要先理解現況、確認設計，再分段開發時使用；依 CRISPY 八階段流程，也可只做研究規劃或接續既有計畫。
- **[OpenSpec TDD](skills/luke-openspec-use-tdd/)**（`luke-openspec-use-tdd`）：已有 OpenSpec proposal、準備實作 change 時使用；將規劃獨立提交，並以先寫失敗測試、完成實作、再重構的循環驗證行為。

### 程式碼審查

- **[火烤程式碼審查](skills/luke-code-review-roasted/)**（`luke-code-review-roasted`）：想嚴格檢視 diff 或 PR 的設計品質時使用；聚焦資料結構、複雜度、相容性、安全風險與可維護性，只提供審查意見。

### 提交與 PR

- **[提交審閱](skills/luke-commit-review/)**（`luke-commit-review`）：準備整理 Git 變更、決定如何拆 commit 或撰寫提交訊息時使用；取得提交授權後，可暫存相關檔案並建立 commit。
- **[PR 說明撰寫](skills/luke-write-pr/)**（`luke-write-pr`）：準備送審、需要整理整個分支相對目標分支的變更時使用；產出 PR 標題與說明草稿。

### 寫作與翻譯

- **[繁體中文寫作與潤稿](skills/luke-zh-tw-writing/)**（`luke-zh-tw-writing`）會依讀者和場合調整用詞，保留作者的口吻與原意。例如，客服信裡的「已受理退款申請」不能簡化成「已退款」。

### 文件處理

- **[文件讀取與編輯](skills/luke-document-reader/)**（`luke-document-reader`）讀取與分析 Excel、Word、PowerPoint 和 PDF，建立或編輯 Office 文件，也能檢查與修復文件環境。[OpenCode 安裝說明](runtime/README.md)

## 安裝

### OpenCode 文件工具

在 repo 根目錄執行一次，之後各專案都能用 `luke-document-reader`。Windows 和 WSL 請分別安裝。

| 環境 | 安裝或升級 |
| --- | --- |
| Windows PowerShell | `.\runtime\setup.ps1` |
| macOS、Linux、WSL | `sh runtime/setup.sh` |

安裝完成後開啟新的 OpenCode 對話，試試「請用 luke-document-reader 檢查文件環境」。平常可以直接請它整理報表或擷取 PDF 文字。舊版升級和故障排除見[安裝說明](runtime/README.md)。

### Codex 與 Claude Code

透過 plugin 可安裝全部 skills。若要執行 `luke-document-reader` 隨附的腳本，請先安裝 [uv](https://docs.astral.sh/uv/getting-started/installation/)。

Codex：

```sh
codex plugin marketplace add zrkluke/agent-skills
codex plugin add luke-agent-skills@luke-agent-skills
```

Claude Code：

```text
/plugin marketplace add zrkluke/agent-skills
/plugin install luke-agent-skills@luke-agent-skills
```

### 手動安裝

將所需的 `skills/<skill-name>/` 目錄完整複製到下列位置，包含 `SKILL.md` 與其附屬檔案：

| 工具 | 使用者層級 | 目前專案 |
| --- | --- | --- |
| Codex | `~/.agents/skills/<skill-name>/` | `.agents/skills/<skill-name>/` |
| Claude Code | `~/.claude/skills/<skill-name>/` | `.claude/skills/<skill-name>/` |

載入細節見 [Codex](https://learn.chatgpt.com/docs/build-skills) 與 [Claude Code](https://code.claude.com/docs/en/slash-commands) 官方文件。

## 第三方 skill 與工具推薦

以下 skills 與工具由各自的上游專案維護，需另外安裝或設定；本 repo 不收錄它們的內容。

| 名稱 | 用途 |
| --- | --- |
| [Archify](https://github.com/tt-a1i/archify) | 將需求、程式碼或 Mermaid 轉成互動式圖表。 |
| [Diagram Design](https://github.com/cathrynlavery/diagram-design) | 製作架構圖、流程圖、資料模型與各種圖表。 |
| [Ponytail](https://github.com/DietrichGebert/ponytail) | 精簡開發做法，並提供變更審查、整個 repo 檢查與技術債整理。 |
| [Eval Skills](https://github.com/ai-evals-course/evals-skills) | 協助 LLM 評估、失敗案例分析、合成資料與 RAG 評估。 |
| [pstack](https://github.com/cursor/plugins/tree/main/pstack) | poteto 的工程工作流程，涵蓋程式碼理解、設計、除錯、審查與驗證。 |
| [auto-harness](https://github.com/neosigmaai/auto-harness) | 根據失敗紀錄反覆改善 agent harness，並透過評估與回歸檢查決定是否保留改動。 |

安裝設定、功能與更新方式請見[第三方 skill 與工具使用說明](docs/third-party-skills.md)。

## 全域指令

`global/` 保存個人全域指令，檔案與預設套用位置如下：

| Repo 內檔案 | 本機預設位置 |
| --- | --- |
| [global/codex/AGENTS.md](global/codex/AGENTS.md) | `~/.codex/AGENTS.md` |
| [global/claude/CLAUDE.md](global/claude/CLAUDE.md) | `~/.claude/CLAUDE.md` |

需自行複製到對應位置；安裝本 repo 的 plugin 不會自動套用或同步這些檔案。

## 驗證

在 repository 根目錄執行：

```powershell
python scripts/validate_skills.py
```

GitHub Actions 會執行相同檢查。設計原則、相容性約定與資料來源見[維護說明](docs/maintaining.md)。

## 授權與來源標示

Skills、文件與設定採用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.zh-hant)，`scripts/` 程式碼採用 [MIT](scripts/LICENSE)。

適用範圍與條款見 [LICENSE](LICENSE)；署名要求與轉載範例見[來源標示說明](docs/attribution.md)。
