import csv
import hashlib
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.core.audit import main, record_daily_limit, resume_time, verify_downloads
from src.core.catalog import CATALOG_COLUMNS


class AuditTests(unittest.TestCase):
    def test_cooldown_persists_across_invocations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            catalog = root / "_catalog"
            catalog.mkdir()
            with (catalog / "catalog.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=CATALOG_COLUMNS)
                writer.writeheader()
                writer.writerow({"item_id": "report-7", "asset_id": "report-7-pdf", "status": "discovered"})
            log = catalog / "run_log.jsonl"
            before = datetime.now(timezone.utc).replace(microsecond=0)
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main([str(root), "--record-daily-limit", "report-7"]), 2)
                self.assertEqual(main([str(root)]), 2)
            self.assertIn("Download cooldown active", output.getvalue())
            self.assertGreaterEqual(resume_time(log), before + timedelta(hours=24))
            self.assertEqual(len(log.read_text(encoding="utf-8").splitlines()), 1)

    def test_expired_cooldown_does_not_hide_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            catalog = root / "_catalog"
            catalog.mkdir()
            record_daily_limit(catalog / "run_log.jsonl", "report-7",
                               datetime.now(timezone.utc) - timedelta(hours=25))
            data = b"reading,value\npressure,10\n"
            (root / "report.csv").write_bytes(data)
            row = {"item_id": "report-7", "asset_id": "report-7-csv", "status": "downloaded",
                   "local_path": "report.csv", "file_format": "csv", "bytes": str(len(data)),
                   "sha256": hashlib.sha256(data).hexdigest()}
            with (catalog / "catalog.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=CATALOG_COLUMNS)
                writer.writeheader()
                writer.writerow(row)
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main([str(root)]), 0)
            self.assertIn("1 verified files", output.getvalue())
            (root / "report.csv").write_bytes(data.replace(b"10", b"11"))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                verify_downloads(root, [row])
