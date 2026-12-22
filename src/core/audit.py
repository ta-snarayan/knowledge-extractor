"""Audit a local extraction and persist a download cooldown."""

import argparse
import csv
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .catalog import CATALOG_COLUMNS, Status
from .downloader import validate_file

DAILY_LIMIT_EVENT = "download_limit_safeguard"


def load_rows(root: Path) -> list[dict[str, str]]:
    with (root / "_catalog" / "catalog.csv").open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != CATALOG_COLUMNS:
            raise ValueError("Unexpected catalog schema.")
        rows = list(reader)
    asset_ids = set()
    for row in rows:
        if None in row or any(value is None for value in row.values()):
            raise ValueError("Incomplete or oversized catalog row.")
        if not row["item_id"] or not row["asset_id"] or row["asset_id"] in asset_ids:
            raise ValueError(f"Missing or duplicate catalog ID: {row['asset_id']!r}")
        asset_ids.add(row["asset_id"])
        Status(row["status"])
    return rows


def verify_downloads(root: Path, rows: list[dict[str, str]]) -> int:
    root = root.resolve()
    verified = set()
    for row in rows:
        if row["status"] != Status.DOWNLOADED:
            continue
        path = (root / row["local_path"]).resolve()
        if not path.is_relative_to(root) or Path(row["local_path"]).is_absolute():
            raise ValueError(f"Download path escapes the source root: {row['asset_id']}")
        data = path.read_bytes()
        if len(data) != int(row["bytes"]) or validate_file(data, row["file_format"]) != row["sha256"]:
            raise ValueError(f"Size or SHA-256 mismatch: {row['asset_id']}")
        verified.add(path)
    return len(verified)


def resume_time(log_path: Path) -> datetime | None:
    if not log_path.exists():
        return None
    latest = None
    with log_path.open(encoding="utf-8") as handle:
        for line in handle:
            record = json.loads(line)
            if record.get("event") != DAILY_LIMIT_EVENT:
                continue
            retry_at = datetime.fromisoformat(record["resume_not_before_utc"])
            if retry_at.utcoffset() is None:
                raise ValueError("Cooldown timestamp must include a time zone.")
            if latest is None or retry_at > latest:
                latest = retry_at
    return latest


def record_daily_limit(log_path: Path, item_id: str, now: datetime) -> None:
    with log_path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({
            "event": DAILY_LIMIT_EVENT,
            "item_id": item_id,
            "timestamp_utc": now.isoformat(timespec="seconds"),
            "resume_not_before_utc": (now + timedelta(hours=24)).isoformat(timespec="seconds"),
        }) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify a source catalog and check its download cooldown.")
    parser.add_argument("root", type=Path, help="Source output root containing _catalog.")
    parser.add_argument("--record-daily-limit", metavar="ITEM_ID",
                        help="Record an observed 24-hour daily limit for this source.")
    args = parser.parse_args(argv)
    now = datetime.now(timezone.utc)
    try:
        rows = load_rows(args.root)
        log_path = args.root / "_catalog" / "run_log.jsonl"
        resume_time(log_path)
        if args.record_daily_limit:
            if args.record_daily_limit not in {row["item_id"] for row in rows}:
                raise ValueError("Cooldown item ID was not found in the catalog.")
            record_daily_limit(log_path, args.record_daily_limit, now)
        retry_at = resume_time(log_path)
        verified = verify_downloads(args.root, rows)
    except (KeyError, OSError, ValueError) as error:
        parser.exit(1, f"Audit failed: {error}\n")

    print(f"{len(rows)} catalog rows; {len({row['item_id'] for row in rows})} distinct item IDs; "
          f"{verified} verified files.")
    for status, count in sorted(Counter(row["status"] for row in rows).items()):
        print(f"{status}: {count}")
    if retry_at and retry_at > now:
        print(f"Download cooldown active: resume no earlier than {retry_at.astimezone(timezone.utc).isoformat()}.")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
