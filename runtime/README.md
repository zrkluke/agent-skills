# Luke OpenCode Runtime

安裝一次 `luke-document-reader`，就能在不同專案讀取、分析或編輯文件。這個 skill 也提供環境檢查和修復。Windows 和 WSL 各裝一次。第一次需要網路，安裝後可以把原始資料夾移走。

## 在新電腦上安裝

先裝好 [OpenCode](https://opencode.ai/docs/)。解壓縮整份安裝包，或取得 `agent-skills` 原始碼。開啟終端機，切到看得到 `runtime` 和 `skills` 兩個資料夾的目錄。

Windows 使用 PowerShell 5.1 或更新版本。

```powershell
.\runtime\setup.ps1
```

macOS、Linux 和 WSL 使用下列指令。若電腦上還沒有 uv，需有 `curl`、`sha256sum` 或 `shasum`，以及 `unzip` 或 `python3`。

```sh
sh runtime/setup.sh
```

安裝程式會用暫存檔測試四種格式。看到 `"ok": true`，且 `luke-document-reader` 的狀態是 `Installed` 或 `Unchanged` 就完成了。若公司電腦限制執行腳本，請依組織允許的方式執行。

## 從舊版升級

取得新版後，對同一個設定目錄重跑上方的安裝指令，再開啟新的 OpenCode 對話。原本交給 `luke-runtime-doctor` 的工作，現在直接交給 `luke-document-reader`。`doctor` 和 `repair` 指令都保留。

- 新版通過文件檢查後，安裝程式才會移除由舊版安裝程式建立、內容完整且未修改的 `luke-runtime-doctor`。
- 如果看到 `Kept previous skill for manual review`，舊目錄已保留。請依提示的路徑比對並備份需要的內容，再決定是否移除。新版文件工具可以獨立使用。
- 如果你改過 `luke-document-reader` 或手動安裝過同名 skill，安裝程式會停止。先備份並移開衝突目錄，再重新安裝。若文件檢查失敗，安裝程式會復原本次替換的 skill。

## 確認可以跨專案使用

在任意專案開啟新的 OpenCode 對話，先試這句。

> 請用 luke-document-reader 檢查這台電腦能不能讀取 Excel、Word、PDF 和 PowerPoint。

接著切換到另一個專案，換成你手邊的檔名試試。

> 幫我用 luke-document-reader 讀取「本季營收.xlsx」，列出每個工作表的名稱，再算出月營收成長率。請保留原檔。

日常可以直接交代任務。是否自動選用 skill 取決於模型和權限。若沒有選到，直接在提示裡寫出 skill 名稱。OpenCode 仍可能要求你授權讀取檔案或執行指令。

| 類型 | 可做的事 | 注意事項 |
| --- | --- | --- |
| Excel `.xlsx` | 選工作表、讀取公式、統計資料、建立或修改活頁簿 | 不會重新計算公式，快取的結果可能已過時 |
| Word `.docx` | 讀取本文和表格、建立或修改文件 | 預覽不含頁首頁尾，修改時要留意局部格式 |
| PowerPoint `.pptx` | 擷取文字和表格、建立或修改簡報 | 文字檢查無法確認投影片版面 |
| PDF `.pdf` | 擷取文字、指定頁面轉 PNG | 沒有內建 OCR，也不會直接編輯 PDF |

`read` 和 `render` 可直接執行。複雜分析與 Office 編輯由 Agent 寫短程式，透過 `python` 入口使用同一套文件套件。指令和範例見 `skills/luke-document-reader/SKILL.md`。文件在本機解析，OpenCode 仍會將提供給模型的內容送往你選用的模型服務。

## 會安裝到哪裡

預設安裝到 [OpenCode 的全域 skill 目錄](https://opencode.ai/docs/skills/#discovery)。若有設定 `XDG_CONFIG_HOME`，會用它取代 `~/.config`。

```text
~/.config/opencode/
├── skills/
│   └── luke-document-reader/
└── luke-runtime/bin/     只在需要下載 uv 時建立
```

- 先找專用目錄或 PATH 裡的 uv。若都找不到，下載 uv 0.14.0 並核對 SHA-256。提供 Windows、macOS、Linux 的 x64 與 ARM64 版本。實際相容性也取決於作業系統與套件支援。
- uv 會尋找或下載 Python 3.12，依 `documents.py.lock` 準備[獨立的腳本環境](https://docs.astral.sh/uv/guides/scripts/#declaring-script-dependencies)。不會修改 PATH、`opencode.json(c)`、既有的專案套件或其他 skills。
- 安裝程式會複製 skill，重跑時補回缺少的檔案。更新方式見[從舊版升級](#從舊版升級)。
- 若使用自訂設定目錄，可用 `.\runtime\setup.ps1 -ConfigDir "D:\OpenCode"` 或 `sh runtime/setup.sh "/path/to/opencode"` 指定。這只改變安裝目的地，請選擇 OpenCode 實際載入的目錄。

## 排除問題與移除

如果 OpenCode 找不到 skill，先確認開的是新對話，並檢查同名的專案 skill 或權限限制。支援 `opencode debug paths` 和 `opencode debug skill` 的版本也可以用這兩個指令核對路徑及清單。

要單獨檢查預設安裝，在 PowerShell 執行第一行，macOS 或 Linux 執行第二行。

```text
& "$HOME/.config/opencode/skills/luke-document-reader/scripts/run.ps1" doctor
sh "$HOME/.config/opencode/skills/luke-document-reader/scripts/run.sh" doctor
```

快取被清除時，下一次執行可能需要重新下載。若已確認文件套件損壞，可將 `doctor` 換成 `repair`，連網重裝鎖定的套件並重測。若缺的是啟動腳本或 uv，請重新執行安裝程式。

要移除時，只刪除 `skills/luke-document-reader` 目錄和本次安裝建立的 `luke-runtime/bin`。保留自行安裝的 uv、其他專案可能共用的 Python 和 uv 快取。
