---
name: luke-runtime-doctor
description: 用於檢查或修復 Luke 文件執行環境，或排查 OpenCode 在其他專案找不到文件工具、uv、Python 或文件套件的問題。一般文件讀寫使用 luke-document-reader。
---

# 檢查文件執行環境

找出同一組安裝的 `luke-document-reader`。預設它在這個 skill 的相鄰目錄。把下方的 `<reader>` 換成文件 skill 的絕對路徑，依平台選一種指令。

```powershell
& "<reader>/scripts/run.ps1" doctor
```

```sh
sh "<reader>/scripts/run.sh" doctor
```

啟動時 uv 可能會下載缺少的 Python 和套件。測試只使用暫存文件，不需要開啟使用者的檔案。成功時回傳 Python 版本與通過測試的格式。

- 看不到文件 skill 或缺少啟動腳本、uv、鎖定檔時，先確認使用中的設定目錄和已安裝的 skill 路徑。經授權後，可從原始安裝包重跑 `runtime/setup.ps1` 或 `sh runtime/setup.sh`。遇到同名或本機已修改的 skill，保留檔案並回報衝突路徑。
- 若有連線、代理伺服器、權限或磁碟空間問題，先回報具體原因。別為此重裝套件或修改專案設定。
- 若已確認套件損毀且使用者要求修復，將上方的 `doctor` 改成 `repair` 執行一次。它會依照鎖定檔重新安裝文件套件並重測。不要清空共用快取。
- 若檢查通過，只有特定檔案失敗，改查格式、加密、路徑與讀取權限。能重現原操作時一併驗證，清楚區分環境測試和原任務結果。
