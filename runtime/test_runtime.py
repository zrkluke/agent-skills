"""Run with the document skill's Python entry point. Never use real user settings."""

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document
from openpyxl import Workbook
from PIL import Image
from pptx import Presentation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "skills/luke-document-reader/scripts"))
import documents
import install
import package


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
        self.legacy = self.root / "skills/luke-runtime-doctor"
        self.config = self.root / "opencode.jsonc"
        self.config.write_bytes(b"{ /* user settings */ }")
        runner = patch.object(install.subprocess, "run")
        self.check = runner.start()
        self.addCleanup(runner.stop)

    def update(self):
        log = io.StringIO()
        with redirect_stdout(log), redirect_stderr(log):
            install.install(self.root, Path("uv"))
        return log.getvalue()

    def previous_install(self):
        for directory in (self.reader, self.legacy):
            (directory / "agents").mkdir(parents=True)
            (directory / "SKILL.md").write_bytes(b"previous instructions")
            (directory / "agents/openai.yaml").write_bytes(b"previous metadata")
            (directory / install.MARKER).write_text(
                json.dumps(install.inventory(directory)), encoding="utf-8"
            )

    def test_install_one_skill_with_diagnostics(self):
        output = self.update()
        self.assertEqual(list(self.reader.parent.iterdir()), [self.reader])
        self.assertTrue((self.reader / "references/troubleshooting.md").is_file())
        self.assertNotIn(self.legacy.name, output)
        self.assertEqual(
            self.check.call_args.args[0][-2:], [self.reader / "scripts/documents.py", "doctor"]
        )

    def test_upgrade_removes_only_unchanged_legacy_skill(self):
        self.previous_install()
        self.update()
        self.assertFalse(self.legacy.exists())
        self.assertTrue((self.reader / "references/troubleshooting.md").is_file())
        self.assertIn("Unchanged", self.update())

    def test_upgrade_keeps_legacy_edits(self):
        self.previous_install()
        old = self.legacy / "SKILL.md"
        old.write_bytes(b"custom instructions")
        self.assertIn(str(self.legacy), self.update())
        self.assertEqual(old.read_bytes(), b"custom instructions")
        self.assertTrue((self.reader / "references/troubleshooting.md").is_file())

    def test_upgrade_leaves_unmanaged_legacy_directory_alone(self):
        self.legacy.mkdir(parents=True)
        local = self.legacy / "SKILL.md"
        local.write_bytes(b"manual installation")
        self.assertIn(str(self.legacy), self.update())
        self.assertEqual(local.read_bytes(), b"manual installation")

    def test_upgrade_keeps_unexpected_legacy_content(self):
        self.previous_install()
        extra = self.legacy / "notes"
        extra.mkdir()
        self.assertIn(str(self.legacy), self.update())
        self.assertTrue(extra.is_dir())

    def test_upgrade_keeps_legacy_with_invalid_marker(self):
        self.previous_install()
        marker = self.legacy / install.MARKER
        marker.write_bytes(b"[]")
        self.assertIn(str(self.legacy), self.update())
        self.assertEqual(marker.read_bytes(), b"[]")

    def test_upgrade_rollback_keeps_both_old_skills(self):
        self.previous_install()
        previous = [install.inventory(path) for path in (self.reader, self.legacy)]
        self.check.side_effect = subprocess.CalledProcessError(1, "uv")
        with self.assertRaises(subprocess.CalledProcessError):
            self.update()
        self.assertEqual([install.inventory(path) for path in (self.reader, self.legacy)], previous)

    def test_portable_zip_contains_only_the_reader(self):
        output = self.root / "runtime.zip"
        package.build(output)
        with ZipFile(output) as archive:
            files = [name for name in archive.namelist() if name.startswith("skills/")]
            self.assertEqual({name.split("/")[1] for name in files}, {self.reader.name})
            self.assertIn("skills/luke-document-reader/references/troubleshooting.md", files)
            self.assertEqual(sum(name.endswith("/SKILL.md") for name in files), 1)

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
        self.reader.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "not managed"):
            self.update()
        self.assertEqual(list(self.reader.iterdir()), [])
        self.check.assert_not_called()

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
        self.assertFalse(self.legacy.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
