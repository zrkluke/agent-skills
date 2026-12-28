# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#     "defusedxml>=0.7.1,<1",
#     "openpyxl>=3.1.5,<4",
#     "pillow>=11,<14",
#     "pypdfium2>=5,<6",
#     "python-docx>=1.2,<2",
#     "python-pptx>=1.0.2,<2",
# ]
# ///
"""Local document tools. Run with the adjacent, locked uv script environment."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from contextlib import closing
from io import BytesIO
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, is_zipfile


def positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("use a positive integer (starts at 1)")
    return number


def word_blocks(path):
    from docx import Document
    from docx.table import Table

    for block in Document(path).iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                yield [cell.text for cell in row.cells]
        elif block.text.strip():
            yield block.text


def slide_text(shapes):
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from slide_text(shape.shapes)
        elif shape.has_table:
            for row in shape.table.rows:
                yield "\t".join(cell.text for cell in row.cells)
        elif shape.has_text_frame and shape.text.strip():
            yield shape.text


def pdf_text(document, index):
    with closing(document[index]) as page, closing(page.get_textpage()) as text:
        return text.get_text_bounded().replace("\r\n", "\n")


def preview(path: Path, start=1, count=10, sheet=None, values=False, columns=30):
    """Return numbered items and a continuation point, never a silent prefix."""
    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".docx", ".pptx", ".pdf") and not path.is_file():
        raise FileNotFoundError(path)
    if suffix in (".docx", ".pptx") and not is_zipfile(path):
        raise ValueError(f"invalid or encrypted Office file: {path}")
    if suffix != ".xlsx" and (sheet is not None or values):
        raise ValueError("--sheet and --values are for .xlsx files only")
    result = {"file": str(path), "start": start}

    def collect(unit, items):
        result["unit"] = unit
        batch = list(islice(items, count + 1))
        if len(batch) > count:
            result["next"] = start + count
        result["items"] = [
            {"number": i, "content": item} for i, item in enumerate(batch[:count], start)
        ]

    if suffix == ".xlsx":
        from openpyxl import load_workbook

        with closing(
            load_workbook(path, read_only=True, data_only=values, keep_links=False)
        ) as book:
            result["sheets"] = book.sheetnames
            ws = book[sheet] if sheet is not None else book.worksheets[0]
            result.update(sheet=ws.title, rows=ws.max_row, columns=ws.max_column)
            if ws.max_column is None or ws.max_column > columns:
                result["column_limit"] = columns
            rows = ws.iter_rows(
                min_row=start, max_col=min(ws.max_column or columns, columns), values_only=True
            )
            collect("row", rows)
    elif suffix == ".docx":
        collect("block", islice(word_blocks(path), start - 1, None))
    elif suffix == ".pptx":
        from pptx import Presentation

        slides = Presentation(path).slides
        result["total"] = len(slides)
        collect(
            "slide",
            ("\n".join(slide_text(slides[i].shapes)) for i in range(start - 1, len(slides))),
        )
    elif suffix == ".pdf":
        import pypdfium2 as pdf

        with pdf.PdfDocument(str(path)) as doc:
            result["total"] = len(doc)
            collect("page", (pdf_text(doc, i) for i in range(start - 1, len(doc))))
    else:
        raise ValueError("supported formats: .xlsx, .docx, .pptx, .pdf")
    return result


def render(path: Path, page_number: int, output: Path):
    import pypdfium2 as pdf

    if path.suffix.lower() != ".pdf" or output.suffix.lower() != ".png":
        raise ValueError("render requires a .pdf input and a new .png output")
    with pdf.PdfDocument(str(path)) as doc:
        if not 1 <= page_number <= len(doc):
            raise ValueError(f"page must be between 1 and {len(doc)}")
        with closing(doc[page_number - 1]) as page:
            # Cap the longer edge even for oversized architectural drawings.
            scale = min(2, 4096 / max(page.get_size()))
            with (
                closing(page.render(scale=scale)) as bitmap,
                bitmap.to_pil() as image,
                BytesIO() as buffer,
            ):
                image.save(buffer, "PNG")
                with output.open("xb") as stream:
                    stream.write(buffer.getbuffer())
    return {"page": page_number, "output": str(output)}


def doctor():
    """Exercise the actual codecs and the same preview paths used by the agent."""
    from docx import Document
    from openpyxl import Workbook
    from PIL import Image
    from pptx import Presentation

    with TemporaryDirectory() as folder:
        root = Path(folder)
        sample = "測試 123"
        book = Workbook()
        book.active.append([sample])
        book.save(root / "a.xlsx")
        book.close()
        word = Document()
        word.add_paragraph(sample)
        word.save(root / "a.docx")
        deck = Presentation()
        deck.slides.add_slide(deck.slide_layouts[0]).shapes.title.text = sample
        deck.save(root / "a.pptx")
        for ext in ("xlsx", "docx", "pptx"):
            content = preview(root / f"a.{ext}")["items"][0]["content"]
            if content != ((sample,) if ext == "xlsx" else sample):
                raise ValueError(f"{ext} round trip failed")
        with Image.new("RGB", (72, 36), "white") as image:
            image.save(root / "a.pdf")
        if preview(root / "a.pdf")["total"] != 1:
            raise ValueError("PDF read failed")
        render(root / "a.pdf", 1, root / "a.png")
        with Image.open(root / "a.png") as image:
            image.verify()
    return {
        "ok": True,
        "python": sys.version.split()[0],
        "tested": ["xlsx", "docx", "pptx", "pdf", "png"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    read = commands.add_parser("read", help="preview a local document as JSON")
    read.add_argument("path", type=Path)
    read.add_argument("--start", type=positive, default=1)
    read.add_argument("--count", type=positive, default=10)
    read.add_argument("--sheet")
    read.add_argument("--columns", type=positive, default=30)
    read.add_argument(
        "--values", action="store_true", help="show cached values instead of formulas"
    )
    png = commands.add_parser("render", help="render one PDF page to a new PNG")
    png.add_argument("path", type=Path)
    png.add_argument("--page", type=positive, default=1)
    png.add_argument("--output", type=Path, required=True)
    run = commands.add_parser(
        "python", help="run a trusted local .py file with the locked libraries"
    )
    run.add_argument("script", type=Path)
    run.add_argument("args", nargs=argparse.REMAINDER)
    commands.add_parser("doctor", help="test the four formats using temporary files")
    args = vars(parser.parse_args())
    command = args.pop("command")
    if command == "python":
        script = args["script"].resolve(strict=True)
        if script.suffix.lower() != ".py":
            raise ValueError("expected a local .py file")
        return subprocess.call(
            [sys.executable, "-I", "-B", "-X", "utf8", str(script), *args["args"]]
        )
    if command == "render":
        payload = render(args["path"], args["page"], args["output"])
    elif command == "read":
        payload = preview(**args)
    else:
        payload = doctor()
    print(json.dumps(payload, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except (BadZipFile, ImportError, LookupError, OSError, RuntimeError, ValueError) as exc:
        sys.exit(f"{type(exc).__name__}: {exc}")
