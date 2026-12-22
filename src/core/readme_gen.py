"""Generate EPRI inventory READMEs from the existing asset catalog."""

import csv
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

SOURCE_URL = "https://www.epri.com/research/programs/113080/results"
PROGRAM = Path("programs") / "P228_Monitoring_and_Advanced_Data_Analytics"
RESULTS = PROGRAM / "research_results" / "results"
SECTION = "Program 228 / Research Results / Results"


def _cell(value: str) -> str:
    return value.replace("|", r"\|").replace("\n", " ")


def generate(root: Path) -> list[Path]:
    """Regenerate READMEs for existing result directories without claiming completeness."""
    root = root.resolve()
    with (root / "_catalog" / "catalog.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    result_rows = [row for row in rows if row["source_section"] == SECTION]
    if not result_rows:
        raise ValueError("No Program 228 Results rows found in the catalog.")

    folders = [Path(), PROGRAM, PROGRAM / "research_results", RESULTS]
    downloaded = []
    for row in result_rows:
        if row["status"] != "downloaded":
            continue
        rel = Path(row["local_path"])
        if rel.is_absolute() or ".." in rel.parts or not rel.is_relative_to(RESULTS):
            raise ValueError(f"Unexpected catalog path: {row['local_path']}")
        if not (root / rel).is_file():
            raise FileNotFoundError(root / rel)
        downloaded.append((row, rel))
        if rel.parent not in folders:
            folders.append(rel.parent)

    updated = datetime.now(timezone.utc).isoformat(timespec="seconds")
    written = []
    for folder in folders:
        directory = root / folder
        directory.mkdir(parents=True, exist_ok=True)
        scope = result_rows if folder in folders[:4] else [
            row for row in result_rows if row["date"][:4] == folder.name
        ]
        files = [(row, rel) for row, rel in downloaded if rel.is_relative_to(folder)]
        counts = Counter(row["status"] for row in scope)
        lines = [
            "# EPRI Program 228 Research Results",
            "",
            f"Source: {SOURCE_URL}",
            f"Updated: {updated}",
            "",
            "Inventory is incomplete. Discovered rows can represent items rather than resolved files; "
            "blank Access cells were not downloaded.",
            "",
            "Catalog statuses in scope: " + ", ".join(
                f"{name}: {count}" for name, count in sorted(counts.items())
            ) + ".",
            "",
            "| Date | Product ID | Title | Format | File |",
            "|---|---|---|---|---|",
        ]
        for row, rel in sorted(files, key=lambda item: (item[0]["date"], item[0]["item_id"]), reverse=True):
            link = quote(rel.relative_to(folder).as_posix(), safe="/")
            lines.append(
                f"| {_cell(row['date'])} | {_cell(row['item_id'])} | {_cell(row['title'])} "
                f"| {_cell(row['file_format'])} | [Download]({link}) |"
            )
        if not files:
            lines.append("| - | - | No downloaded files | - | - |")
        path = directory / "README.md"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        written.append(path)
    return written


if __name__ == "__main__":
    for readme in generate(Path(__file__).resolve().parents[2] / "output" / "epri"):
        print(readme)
