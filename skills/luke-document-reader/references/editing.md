# 文件讀寫範例

用工作區允許的暫存位置存放 Python 腳本。以 `run.ps1 python` 或 `sh run.sh python` 執行，檔案路徑當參數傳入。這個入口使用獨立的 Python，不會載入專案裡的套件。以下各段可分別使用。

## Excel

傳入來源與新檔路徑。範例依欄名定位，在第一張工作表加上合計公式。先檢查工作表、表頭和資料範圍，排除已經加總的列。

```python
from pathlib import Path
import sys
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

source, target = map(Path, sys.argv[1:])
book = load_workbook(source)
sheet = book.worksheets[0]
col = [cell.value for cell in sheet[1]].index("營收") + 1
letter = get_column_letter(col)
end = sheet.max_row
if end < 2:
    raise ValueError("沒有可加總的資料")
formula = f"=SUM({letter}2:{letter}{end})"
sheet.cell(end + 1, col, formula)
with target.open("xb") as stream:
    book.save(stream)
check = load_workbook(target, read_only=True)
assert check[sheet.title].cell(end + 1, col).value == formula
check.close()
```

若只需要數字，用 `load_workbook(source, read_only=True, data_only=True)` 逐列統計。確認欄位的幣別、單位與缺值。openpyxl 不會重新計算公式。需要保留巨集、圖形或其他進階功能時，先評估原生工具能否完整保留。

## Word

傳入新檔路徑。建立段落和表格後，重新開檔核對內容。

```python
from pathlib import Path
import sys
from docx import Document

target = Path(sys.argv[1])
doc = Document()
doc.add_heading("本季營收", level=1)
doc.add_paragraph("金額單位為新台幣萬元。")
table = doc.add_table(rows=1, cols=2)
table.rows[0].cells[0].text = "月份"
table.rows[0].cells[1].text = "營收"
with target.open("xb") as stream:
    doc.save(stream)
assert Document(target).tables[0].cell(0, 1).text == "營收"
```

修改既有文件時，改用 `Document(source)`。需要保留局部格式時，定位到段落中的 run 再編輯。直接指定整段的 `.text` 會重建文字並丟失原有的局部格式。

## PowerPoint

傳入新檔路徑。使用預設版型建立標題頁。

```python
from pathlib import Path
import sys
from pptx import Presentation

target = Path(sys.argv[1])
deck = Presentation()
slide = deck.slides.add_slide(deck.slide_layouts[0])
slide.shapes.title.text = "本季營收"
with target.open("xb") as stream:
    deck.save(stream)
assert Presentation(target).slides[0].shapes.title.text == "本季營收"
```

沿用模板時，改用 `Presentation(source)`，先檢查模板的版型與預留位置。交付前若有可用的預覽工具，再檢查文字是否溢出或重疊。
