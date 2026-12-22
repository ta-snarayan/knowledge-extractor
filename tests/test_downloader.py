import io
import tempfile
import unittest
import uuid
import zipfile
from pathlib import Path

from pypdf import PdfWriter

from src.core.downloader import notice_matches, save_verified, validate_file
from src.core.organizer import asset_filename


def pdf_bytes(encrypted=False):
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    writer.add_metadata({"/Subject": "x" * 11000})
    if encrypted:
        writer.encrypt(uuid.uuid4().hex)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


class DownloadValidationTests(unittest.TestCase):
    def test_notice_requires_exact_terms_after_case_and_whitespace_normalization(self):
        approved = "Export control\nI agree to the stated terms."
        self.assertTrue(notice_matches("EXPORT CONTROL  i agree to the stated terms.", approved))
        self.assertFalse(notice_matches("Export control. US persons only.", approved))
        self.assertFalse(notice_matches("", ""))

    def test_filename_is_safe_and_preserves_required_identifiers(self):
        name = asset_filename("2026-12-21", "3002035378", "Fault / signatures: " + "x" * 100, "PDF")
        self.assertTrue(name.startswith("2026-12-21__3002035378__Fault_signatures_"))
        self.assertTrue(name.endswith(".pdf"))
        self.assertLessEqual(len(name.split("__")[2].removesuffix(".pdf")), 80)
        with self.assertRaises(ValueError):
            asset_filename("2026-12-21", "../escape", "Title", "pdf")
        with self.assertRaises(ValueError):
            asset_filename("20261221", "3002035378", "Title", "pdf")

    def test_pdf_accepts_real_structure_and_rejects_error_pages(self):
        digest = validate_file(pdf_bytes(), "pdf")
        self.assertEqual(len(digest), 64)
        for data in (b"", b"<html>Sign in</html>", b"%PDF-1.7\nmissing eof",
                     b"%PDF-1.7\nbody\n%%EOF\n"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                validate_file(data, "pdf")

    def test_office_files_require_the_right_archive_content(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr("[Content_Types].xml", "test")
            archive.writestr("xl/workbook.xml", "test")
        validate_file(data.getvalue(), "xlsx")
        with self.assertRaises(ValueError):
            validate_file(data.getvalue(), "docx")

    def test_existing_destination_is_never_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "report.pdf"
            original = pdf_bytes()
            save_verified(original, "pdf", destination)
            with self.assertRaises(FileExistsError):
                save_verified(pdf_bytes(), "pdf", destination)
            self.assertEqual(destination.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
