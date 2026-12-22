import csv
import tempfile
import unittest
from pathlib import Path

from src.core.catalog import CATALOG_COLUMNS
from src.core.readme_gen import RESULTS, SECTION, generate


class ReadmeGenerationTests(unittest.TestCase):
    def test_inventory_lists_downloads_and_reports_incomplete_rows(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "_catalog").mkdir()
            relative = RESULTS / "2024" / "file one.pdf"
            (root / relative).parent.mkdir(parents=True)
            (root / relative).write_bytes(b"fixture")
            rows = [
                {"source_section": SECTION, "status": "downloaded", "date": "2024-01-01",
                 "item_id": "123", "title": "A | B", "file_format": "pdf",
                 "local_path": relative.as_posix()},
                {"source_section": SECTION, "status": "discovered", "date": "2023-01-01"},
            ]
            with (root / "_catalog" / "catalog.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=CATALOG_COLUMNS)
                writer.writeheader()
                writer.writerows(rows)
            generate(root)
            text = (root / "README.md").read_text(encoding="utf-8")
            self.assertIn("discovered: 1", text)
            self.assertIn("downloaded: 1", text)
            self.assertIn("A \\| B", text)
            self.assertIn("file%20one.pdf", text)
            self.assertIn("Inventory is incomplete", text)
            year = (root / RESULTS / "2024" / "README.md").read_text(encoding="utf-8")
            self.assertNotIn("discovered: 1", year)
            self.assertIn("[Download](file%20one.pdf)", year)

    def test_missing_download_is_not_silently_documented(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "_catalog").mkdir()
            with (root / "_catalog" / "catalog.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=CATALOG_COLUMNS)
                writer.writeheader()
                writer.writerow({"source_section": SECTION, "status": "downloaded",
                                 "local_path": (RESULTS / "2024" / "missing.pdf").as_posix()})
            with self.assertRaises(FileNotFoundError):
                generate(root)


if __name__ == "__main__":
    unittest.main()
