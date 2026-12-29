---
name: "document-manager"
description: >-
  文件管理單一入口。負責將各種格式的文件（如 .doc, .docx, .xlsx, .csv 等）
  轉換為 AI 可讀的 Markdown 格式，並逐步演進為結構化的 LLM Wiki 知識庫。
---

# document-manager

本 Skill 作為所有文件處理的單一入口，旨在將碎片化的技術文檔轉化為結構化的知識庫，使 AI 能在海量文件中實現精確的知識定位與跨文件分析。

## 交付成果

- 輸入文件對應的 `.md` 檔案，位於與原始文件相同目錄下的 `02_分析整理/` 子目錄。
- 最終目標：自動生成一個包含索引與超連結的 **LLM Wiki**。

## 執行流程

### 步驟 1：單一入口調用
使用 `manager.py` 作為統一入口，它會根據文件副檔名自動選擇對應的處理模組。

```bash
python "skills/shared/document-manager/manager.py" "<input_file>" ["<output_dir>"]
```

- **`<input_file>`**：要處理的文件路徑（支援 `.doc`, `.docx` 等）。
- **`["<output_dir>"]`**：(可選) 指定輸出目錄。若不指定，預設輸出至原文件目錄下的 `02_分析整理/`。

### 步驟 2：內部處理邏輯 (以 .doc/.docx 為例)
`manager.py` 會自動執行以下管道：
1. **格式識別**：偵測為 `.doc` 或 `.docx`。
2. **LibreOffice 轉換**：調用 `soffice.exe` 將文件轉換為臨時 HTML。
3. **Markdown 提取**：調用 `scripts/libreoffice_converter.py` 將 HTML 轉為高保真 Markdown。
4. **清理**：自動刪除臨時 HTML 檔案。

### 步驟 3：驗證與標準化
- 確認輸出 `.md` 包含正確的標題層級、表格結構與列表縮排。
- 確保元數據（版本、日期）被正確保留。

## 發展路線圖 (Roadmap)

本 Skill 將分階段演進，從單純的「轉換器」成長為「知識庫管理系統」：

- [x] **階段 1：基礎轉換 (Current)** $\rightarrow$ 實作 `.doc/.docx` 等格式到 Markdown 的高保真轉換。
- [ ] **階段 2：批次處理與標準化 (TBD)** $\rightarrow$ 支援資料夾級別的自動掃描，並統一所有文件的元數據與標題規範。
- [ ] **階段 3：語義索引與關聯 (TBD)** $\rightarrow$ 提取關鍵字並建立文件間的超連結 (Cross-referencing)。
- [ ] **階段 4：Wiki 自動生成 (TBD)** $\rightarrow$ 自動產出 `index.md` 與結構化目錄，形成可直接供 LLM 檢索的知識庫。

## 限制與注意事項
- **圖片**：目前不處理圖片，HTML 中的 `<img>` 標籤會被忽略。
- **複雜版面**：極其複雜的合併單元格或浮動物件可能導致 Markdown 結構偏移。
- **依賴**：需安裝 LibreOffice 以支援二進制 `.doc` 格式。

