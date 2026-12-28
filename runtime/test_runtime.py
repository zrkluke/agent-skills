"""Run with the document skill's Python entry point. Never use real user settings."""

import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from docx import Document
from openpyxl import Workbook
from PIL import Image
from pptx import Presentation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "skills/luke-document-reader/scripts"))
import documents
import install


class Sandbox(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="文件 測試 ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)


class TestDocuments(Sandbox):
    def test_excel_pages_formulas_and_sheets(self):
        path = self.root / "營收.xlsx"
        book = Workbook()
        sheet = book.create_sheet("本季")
        sheet.append(["月份", "營收", "倍數"])
        sheet.append(["一月", 200, "=B2*2"])
        sheet.append(["二月", 300, "=B3*2"])
        book.save(path)
        book.close()
        part = documents.preview(path, sheet="本季", count=1, columns=2)
        self.assertEqual(part["sheets"], ["Sheet", "本季"])
        self.assertEqual(part["items"][0]["content"], ("月份", "營收"))
        self.assertEqual(part["column_limit"], 2)
        tail = documents.preview(path, start=part["next"], sheet="本季")
        self.assertNotIn("next", tail)
        self.assertEqual(tail["items"][0], {"number": 2, "content": ("一月", 200, "=B2*2")})
        cached = documents.preview(path, start=2, sheet="本季", values=True)
        self.assertIsNone(cached["items"][0]["content"][2])

    def test_word_tables_stay_in_order(self):
        doc = Document()
        doc.add_paragraph("開頭")
        doc.add_table(1, 1).cell(0, 0).text = "表格"
        doc.add_paragraph("結尾")
        path = self.root / "文件.docx"
        doc.save(path)
        result = documents.preview(path)
        self.assertEqual([row["content"] for row in result["items"]], ["開頭", ["表格"], "結尾"])

    def test_slides(self):
        deck = Presentation()
        for title in ("第一頁", "第二頁"):
            deck.slides.add_slide(deck.slide_layouts[0]).shapes.title.text = title
        path = self.root / "簡報.pptx"
        deck.save(path)
        result = documents.preview(path, start=2)
        self.assertEqual(result["total"], 2)
        self.assertEqual(result["items"], [{"number": 2, "content": "第二頁"}])

    def test_pdf_page_selection_and_overwrite_protection(self):
        path, output = self.root / "掃描.pdf", self.root / "圖片.png"
        with Image.new("RGB", (72, 36), "white") as a, Image.new("RGB", (72, 36), "black") as b:
            a.save(path, save_all=True, append_images=[b])
        self.assertEqual(documents.preview(path, count=1)["next"], 2)
        documents.render(path, 2, output)
        with Image.open(output) as image:
            self.assertLess(max(image.getpixel((1, 1))), 10)
        with self.assertRaises(FileExistsError):
            documents.render(path, 1, output)
        with self.assertRaises(ValueError):
            documents.render(path, 3, output)

    def test_unsupported_input(self):
        with self.assertRaises(ValueError):
            documents.preview(self.root / "old.xls")


class TestInstall(Sandbox):
    def setUp(self):
        super().setUp()
        self.reader = self.root / "skills/luke-document-reader"
        self.doctor = self.root / "skills/luke-runtime-doctor"
        self.config = self.root / "opencode.jsonc"
        self.config.write_bytes(b"{ /* user settings */ }")
        runner = patch.object(install.subprocess, "run")
        self.check = runner.start()
        self.addCleanup(runner.stop)

    def update(self):
        with redirect_stdout(io.StringIO()):
            install.install(self.root, Path("uv"))

    def test_idempotence_and_missing_file_repair(self):
        self.update()
        target = self.reader / "SKILL.md"
        timestamp = target.stat().st_mtime_ns
        self.update()
        self.assertEqual(target.stat().st_mtime_ns, timestamp)
        target.unlink()
        self.update()
        self.assertTrue(target.is_file())
        self.assertEqual(self.config.read_bytes(), b"{ /* user settings */ }")
        self.assertEqual(self.check.call_count, 3)

    def test_collision_preflight(self):
        self.doctor.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "not managed"):
            self.update()
        self.assertFalse(self.reader.exists())
        self.assertTrue(self.doctor.exists())

    def test_keep_local_changes(self):
        self.update()
        target = self.reader / "SKILL.md"
        target.write_bytes(b"user edits")
        with self.assertRaisesRegex(ValueError, "local changes"):
            self.update()
        self.assertEqual(target.read_bytes(), b"user edits")

    def test_rollback_after_failed_doctor(self):
        self.update()
        target = self.reader / "SKILL.md"
        target.unlink()
        previous = install.inventory(self.reader)
        self.check.side_effect = subprocess.CalledProcessError(1, "uv")
        with self.assertRaises(subprocess.CalledProcessError):
            self.update()
        self.assertEqual(install.inventory(self.reader), previous)

    def test_failed_first_install(self):
        self.check.side_effect = OSError("offline")
        with self.assertRaises(OSError):
            self.update()
        self.assertFalse(self.reader.exists())
        self.assertFalse(self.doctor.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
