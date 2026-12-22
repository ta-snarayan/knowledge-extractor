"""EPRI source adapter; Phase 0 requires an interactive Playwright session."""

import argparse
import csv
import json
import os
import random
import re
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from ..core.catalog import CATALOG_COLUMNS, Status
from .base import SourceAdapter

ROOT = Path(__file__).resolve().parents[2]
CATALOG_DIR = ROOT / "output" / "epri" / "_catalog"
RAW_DIR = CATALOG_DIR / "raw_exports"
DETAIL_DIR = RAW_DIR / "detail_pages"
STATE_PATH = ROOT / ".auth" / "epri_state.json"
LISTING_FILES = (
    "20261222T_results_page1.json",
    "20261222T_results_page2.json",
    "20261222T_support_page1.json",
    "20261222T_upcoming_page1.json",
    "20261222T_popular_page1.json",
)


class RateLimitError(RuntimeError):
    pass


class SessionExpiredError(RuntimeError):
    pass


class EpriAdapter(SourceAdapter):
    def check(self) -> Path:
        raise NotImplementedError(
            "Run EPRI Phase 0 in Playwright MCP using the signed-in browser; "
            "the CLI cannot verify the browser session or entitlements."
        )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _log(event: str, **fields: object) -> None:
    record = {"timestamp_utc": _now(), "phase": 1, "event": event, **fields}
    with (CATALOG_DIR / "run_log.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def _load_catalog() -> dict[str, dict[str, str]]:
    path = CATALOG_DIR / "catalog.csv"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != CATALOG_COLUMNS:
            raise ValueError("Existing catalog has an unexpected schema; refusing to alter it.")
        rows = list(reader)
    if any(not row["asset_id"] for row in rows):
        raise ValueError("Existing catalog contains a row without an asset ID.")
    result = {row["asset_id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Existing catalog has duplicate asset IDs.")
    return result


def _save_catalog(rows: dict[str, dict[str, str]]) -> None:
    path = CATALOG_DIR / "catalog.csv"
    temporary = path.with_name(f".catalog.{uuid.uuid4().hex}.tmp")
    with temporary.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CATALOG_COLUMNS, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows.values())
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _listings() -> list[dict[str, str]]:
    entries = []
    seen = set()
    for filename in LISTING_FILES:
        page = json.loads((RAW_DIR / filename).read_text(encoding="utf-8"))
        columns = {name: index for index, name in enumerate(page["headers"])}
        for row in page["rows"]:
            item_id = row[columns["Product ID"]]["text"]
            if not re.fullmatch(r"[A-Za-z0-9_-]+", item_id):
                raise ValueError(f"Invalid product ID in {filename}.")
            section = page["section"]
            key = (section, item_id)
            if key in seen:
                raise ValueError(f"Duplicate listing item: {section} / {item_id}")
            seen.add(key)
            raw_date = row[columns["Comp. Status"]]["text"]
            try:
                date = datetime.strptime(raw_date, "%d-%b-%Y").date().isoformat()
            except ValueError:
                date = ""
            name = row[columns["Name"]]
            entries.append({
                "section": section,
                "item_id": item_id,
                "title": name["text"],
                "item_type": row[columns["Type"]]["text"],
                "date": date,
                "detail_url": name["url"],
                "access": "yes" if "Access" in columns and row[columns["Access"]]["check"]
                else "no" if "Access" in columns else "unknown",
            })
    return entries


def _rows_for_entry(entry: dict[str, str], detail: dict | None) -> list[dict[str, str]]:
    section_key = re.sub(r"[^a-z0-9]+", "_", entry["section"].lower()).strip("_")
    base = {column: "" for column in CATALOG_COLUMNS}
    base.update({
        "item_id": entry["item_id"],
        "title": entry["title"],
        "source_section": f"Program 228 / Research Results / {entry['section']}",
        "item_type": entry["item_type"],
        "funding": "All",
        "date": entry["date"],
        "detail_url": entry["detail_url"],
        "access_flag": "✓" if entry["access"] == "yes" else "",
        "attempts": "0",
    })
    prefix = f"{entry['item_id']}__{section_key}"
    if entry["access"] == "no":
        return [{**base, "asset_id": f"{prefix}__unresolved", "status": Status.NO_ACCESS,
                 "notes": "Blank Access cell; files not inspected."}]
    if entry["access"] == "unknown":
        return [{**base, "asset_id": f"{prefix}__unresolved", "status": Status.NOT_AVAILABLE,
                 "notes": "Upcoming listing has no Access column or item detail link."}]
    if detail is None:
        raise ValueError("Entitled listing requires a resolved detail page.")
    text = detail["text"]
    if re.search(r"\b(?:purchase|add to cart|request quote)\b|\$\s*\d", text, re.I):
        return [{**base, "asset_id": f"{prefix}__unresolved", "status": Status.PAYWALL,
                 "notes": "Detail page mentions a purchase, price, cart, or quote; not downloaded."}]
    buttons = [button for button in detail["buttons"] if re.match(r"^Download:\s*", button, re.I)]
    if not buttons:
        return [{**base, "asset_id": f"{prefix}__unresolved", "status": Status.FAILED,
                 "notes": "No native download button resolved; manual discovery required."}]
    result = []
    for index, button in enumerate(buttons, 1):
        match = re.match(r"^Download:\s*([A-Za-z0-9]+)", button, re.I)
        if not match:
            raise ValueError(f"Unrecognized download button for {entry['item_id']}")
        result.append({
            **base,
            "asset_id": f"{prefix}__{index}",
            "file_format": match.group(1).lower(),
            "status": Status.DISCOVERED,
            "notes": button,
        })
    return result


def _detail(page, entry: dict[str, str]) -> dict:
    for path in sorted(DETAIL_DIR.glob(f"{entry['item_id']}__verified_*.json")):
        detail = json.loads(path.read_text(encoding="utf-8"))
        if detail.get("item_id") != entry["item_id"] or detail.get("settled") is not True:
            raise ValueError(f"Detail cache mismatch for {entry['item_id']}")
        return detail
    url = entry["detail_url"]
    if urlsplit(url).hostname != "www.epri.com" or urlsplit(url).scheme != "https":
        raise ValueError(f"Unexpected detail URL for {entry['item_id']}")
    time.sleep(random.uniform(1, 3))
    response = page.goto(url, wait_until="domcontentloaded", timeout=45000)
    if response and response.status in (429, 503):
        raise RateLimitError(f"Detail {entry['item_id']} returned {response.status}")
    if response is None or response.status != 200:
        status = response.status if response else "no response"
        raise RuntimeError(f"Detail {entry['item_id']} returned {status}")
    if urlsplit(page.url).hostname != "www.epri.com":
        raise SessionExpiredError("The session redirected away from EPRI; manual sign-in required.")
    if re.search(r"/(?:login|signin|sign-in)(?:/|$)", urlsplit(page.url).path, re.I):
        raise SessionExpiredError("The saved session expired; manual sign-in required.")
    page.wait_for_function(
        """id => { const m = document.querySelector('main');
        if (!m || !m.innerText.includes(id) || m.innerText.includes('Loading...')) return false;
        return [...m.querySelectorAll('button')].some(b => /^Download:\\s*/i.test(b.innerText))
          || /not available for download|must log in|sign in to access|purchase|request quote/i
             .test(m.innerText); }""",
        arg=entry["item_id"], timeout=45000,
    )
    time.sleep(5)
    detail = page.locator("main").evaluate(
        """m => ({text:m.innerText,
        buttons:[...m.querySelectorAll('button')].map(b=>b.innerText.trim()).filter(Boolean),
        links:[...m.querySelectorAll('a')].map(a=>({text:a.innerText.trim(),url:a.href}))})"""
    )
    if re.search(r"must log in|sign in to access", detail["text"], re.I):
        raise SessionExpiredError(
            "The restored session displays a login requirement on an entitled product."
        )
    detail.update({
        "item_id": entry["item_id"],
        "detail_url": url,
        "http_status": response.status,
        "settled": True,
    })
    path = DETAIL_DIR / f"{entry['item_id']}__verified_{uuid.uuid4().hex}.json"
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(detail, handle, ensure_ascii=False, indent=2)
        handle.flush()
        os.fsync(handle.fileno())
    return detail


def collect_research_details(state_path: Path = STATE_PATH) -> None:
    """Resolve captured Research Results listings; this does not complete Phase 1."""
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright

    entries = _listings()
    rows = _load_catalog()
    DETAIL_DIR.mkdir(parents=True, exist_ok=True)
    completed = 0
    consecutive_failures = 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(storage_state=str(state_path))

        def restrict_navigation(route) -> None:
            request = route.request
            host = urlsplit(request.url).hostname or ""
            if request.is_navigation_request() and not (
                host == "epri.com" or host.endswith(".epri.com")
            ):
                route.abort()
            else:
                route.continue_()

        context.route("**/*", restrict_navigation)
        page = context.new_page()
        page.goto("https://www.epri.com/research/programs/113080/results",
                  wait_until="domcontentloaded", timeout=45000)
        page.get_by_role("columnheader", name="Access", exact=True).wait_for(timeout=45000)
        first_item = page.locator("table tbody tr").filter(has_text="3002035378")
        if first_item.locator("td:first-child i.bi-check-lg").count() != 1:
            raise SessionExpiredError(
                "The saved session did not restore entitlement; refresh state from the signed-in "
                "browser, or sign in manually if needed."
            )
        time.sleep(random.uniform(1, 3))
        page.goto("https://www.epri.com/research/programs/113080/results/3002034238",
                  wait_until="domcontentloaded", timeout=45000)
        try:
            page.get_by_role("button", name=re.compile(r"^Download:\s*PDF")).wait_for(timeout=30000)
        except PlaywrightError as error:
            raise SessionExpiredError(
                "The saved session did not restore the download control on an entitled product."
            ) from error
        for entry in entries:
            section_key = re.sub(r"[^a-z0-9]+", "_", entry["section"].lower()).strip("_")
            prefix = f"{entry['item_id']}__{section_key}__"
            existing = [row for key, row in rows.items() if key.startswith(prefix)]
            if existing and not any(row["notes"].startswith("PROVISIONAL:") for row in existing):
                continue
            new_rows = None
            for attempt in range(1, 4):
                try:
                    for rate_attempt in range(5):
                        try:
                            detail = _detail(page, entry) if entry["access"] == "yes" else None
                            break
                        except RateLimitError:
                            if rate_attempt == 4:
                                raise RuntimeError("Rate limiting persisted past the 15-minute backoff.")
                            delay = (60, 120, 300, 900)[rate_attempt]
                            _log("rate_limit_backoff", item_id=entry["item_id"], seconds=delay)
                            time.sleep(delay)
                    new_rows = _rows_for_entry(entry, detail)
                    consecutive_failures = 0
                    break
                except (OSError, ValueError, RuntimeError, PlaywrightError) as error:
                    if isinstance(error, SessionExpiredError):
                        raise
                    if "Rate limiting persisted" in str(error):
                        raise
                    if isinstance(error, OSError):
                        raise
                    consecutive_failures += 1
                    _log("research_detail_failure", item_id=entry["item_id"], attempt=attempt,
                         section=entry["section"], error=str(error), consecutive=consecutive_failures)
                    print(f"Detail failed for {entry['item_id']}: {error}", file=sys.stderr, flush=True)
                    if consecutive_failures >= 4:
                        raise RuntimeError("Stopped after four consecutive discovery failures.") from error
            if new_rows is None:
                base = {column: "" for column in CATALOG_COLUMNS}
                base.update({
                    "asset_id": f"{prefix}unresolved",
                    "item_id": entry["item_id"],
                    "title": entry["title"],
                    "source_section": f"Program 228 / Research Results / {entry['section']}",
                    "item_type": entry["item_type"],
                    "funding": "All",
                    "date": entry["date"],
                    "detail_url": entry["detail_url"],
                    "access_flag": "✓",
                    "status": Status.FAILED,
                    "attempts": "3",
                    "notes": "Detail page could not be resolved after three attempts; see run log.",
                })
                new_rows = [base]
            for key in [key for key in rows if key.startswith(prefix)]:
                del rows[key]
            for row in new_rows:
                rows[row["asset_id"]] = row
            _save_catalog(rows)
            _log("research_item_catalogued", item_id=entry["item_id"],
                 section=entry["section"], statuses=[row["status"] for row in new_rows])
            completed += 1
            if completed % 25 == 0:
                counts = {status.value: sum(row["status"] == status for row in rows.values())
                          for status in Status}
                with (CATALOG_DIR / "STATUS.md").open("a", encoding="utf-8") as handle:
                    handle.write(f"\n- {_now()}: {completed} listing items processed; {counts}\n")
                print(f"Progress: {completed} listing items processed; {counts}", flush=True)
        context.close()
        browser.close()
    print("Research Results listing details processed; sidebar discovery and downloads remain.", flush=True)


if __name__ == "__main__":
    from playwright.sync_api import Error as PlaywrightError

    parser = argparse.ArgumentParser(description="Resume partial EPRI Research Results detail discovery.")
    parser.add_argument("--state", type=Path, default=STATE_PATH, help="Saved Playwright storage state.")
    arguments = parser.parse_args()
    try:
        collect_research_details(arguments.state)
    except (OSError, ValueError, RuntimeError, PlaywrightError) as error:
        message = f"Research Results detail collection stopped: {type(error).__name__}: {error}"
        print(message, file=sys.stderr, flush=True)
        try:
            _log("research_collection_stopped", reason=message)
            with (CATALOG_DIR / "STATUS.md").open("a", encoding="utf-8") as handle:
                handle.write(
                    f"\n- {_now()}: {message}\n"
                    "  Resume Research Results detail collection with "
                    "`.\\.venv\\Scripts\\python.exe -m src.adapters.epri --state "
                    ".auth\\epri_state__v2.json` after creating a fresh state file.\n"
                )
        except OSError as write_error:
            print(f"Could not persist stop status: {write_error}", file=sys.stderr, flush=True)
        raise SystemExit(1) from error
