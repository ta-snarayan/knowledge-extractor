import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.adapters import epri
from src.core.catalog import CATALOG_COLUMNS, Status


class ResearchCatalogTests(unittest.TestCase):
    def setUp(self):
        self.entry = {
            "item_id": "3002035378",
            "title": "Example",
            "section": "Results",
            "item_type": "Technical Results",
            "date": "2026-12-21",
            "detail_url": "https://www.epri.com/research/programs/113080/results/3002035378",
            "access": "yes",
        }

    def test_entitled_item_resolves_each_reported_file(self):
        detail = {"text": "No Charge", "buttons": ["Download: PDF (2 MB)", "Download: XLSX"]}
        rows = epri._rows_for_entry(self.entry, detail)
        self.assertEqual([row["file_format"] for row in rows], ["pdf", "xlsx"])
        self.assertEqual([row["status"] for row in rows], [Status.DISCOVERED] * 2)
        self.assertEqual(len({row["asset_id"] for row in rows}), 2)
        self.assertEqual(tuple(rows[0]), CATALOG_COLUMNS)

    def test_blank_access_and_prices_never_queue_downloads(self):
        blank = {**self.entry, "access": "no"}
        self.assertEqual(epri._rows_for_entry(blank, None)[0]["status"], Status.NO_ACCESS)
        detail = {"text": "Request quote", "buttons": ["Download: PDF"]}
        self.assertEqual(epri._rows_for_entry(self.entry, detail)[0]["status"], Status.PAYWALL)

    def test_unknown_upcoming_and_unresolved_detail_remain_explicit(self):
        upcoming = {**self.entry, "section": "Upcoming", "access": "unknown"}
        self.assertEqual(epri._rows_for_entry(upcoming, None)[0]["status"], Status.NOT_AVAILABLE)
        detail = {"text": "No Charge", "buttons": []}
        self.assertEqual(epri._rows_for_entry(self.entry, detail)[0]["status"], Status.FAILED)

    def test_catalog_round_trip_and_rejects_duplicate_ids(self):
        row = epri._rows_for_entry({**self.entry, "access": "no"}, None)[0]
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(epri, "CATALOG_DIR", Path(directory)):
                epri._save_catalog({row["asset_id"]: row})
                self.assertEqual(epri._load_catalog()[row["asset_id"]]["status"], Status.NO_ACCESS)
                path = Path(directory) / "catalog.csv"
                lines = path.read_text(encoding="utf-8").splitlines()
                path.write_text("\n".join([*lines, lines[-1]]) + "\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "duplicate asset IDs"):
                    epri._load_catalog()

    def test_expired_session_is_not_cached_as_a_product_detail(self):
        class FakePage:
            url = "https://www.epri.com/research/programs/113080/results/3002035378"

            def goto(self, *args, **kwargs):
                return SimpleNamespace(status=200)

            def wait_for_function(self, *args, **kwargs):
                return None

            def locator(self, name):
                return SimpleNamespace(evaluate=lambda script: {
                    "text": "If you are a member, you must log in to access.",
                    "buttons": [],
                    "links": [],
                })

        with tempfile.TemporaryDirectory() as directory:
            with patch.object(epri, "DETAIL_DIR", Path(directory)), patch.object(epri.time, "sleep"):
                with self.assertRaises(epri.SessionExpiredError):
                    epri._detail(FakePage(), self.entry)
                self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
