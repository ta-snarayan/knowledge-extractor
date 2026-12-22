"""Local output layout and Phase 0 write probe."""

import re
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile


OUTPUT_ROOT = Path(__file__).resolve().parents[2] / "output"


def asset_filename(
    published: str, item_id: str, title: str, file_format: str, part: int | None = None
) -> str:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", published):
        raise ValueError("Publication dates must use YYYY-MM-DD.")
    date.fromisoformat(published)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", item_id):
        raise ValueError("Invalid item ID for a local file.")
    if not re.fullmatch(r"[A-Za-z0-9]+", file_format):
        raise ValueError("Invalid file extension.")
    safe_title = re.sub(r"[^A-Za-z0-9_-]+", "_", title).strip("_")[:80]
    if not safe_title:
        raise ValueError("The item title has no safe filename characters.")
    if part is not None and part < 1:
        raise ValueError("Part numbers must be positive.")
    suffix = f"__part{part}" if part is not None else ""
    return f"{published}__{item_id}__{safe_title}{suffix}.{file_format.lower()}"


def write_test_file(source_dir: Path) -> Path:
    source_dir.mkdir(parents=True, exist_ok=True)
    test_text = "knowledge-extractor Phase 0 write check\n"
    with NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=source_dir,
        prefix="phase0_write_",
        suffix=".txt",
        delete=False,
    ) as probe:
        probe.write(test_text)
        path = Path(probe.name)

    if path.read_text(encoding="utf-8") != test_text:
        raise OSError(f"Read-back verification failed for {path}")
    return path
