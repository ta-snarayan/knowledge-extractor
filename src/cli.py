"""Run with python -m src.cli extract --help."""

import argparse
from pathlib import Path
from urllib.parse import urlsplit

from .adapters.base import SourceAdapter
from .adapters.epri import EpriAdapter
from .adapters.local_folder import LocalFolderAdapter


def source_adapter(source: str) -> SourceAdapter:
    if source.lower().startswith(("http://", "https://")):
        if urlsplit(source).hostname in {"epri.com", "www.epri.com"}:
            return EpriAdapter()
        raise ValueError("No adapter is configured for this website.")
    return LocalFolderAdapter(Path(source))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Catalog and organize source material.")
    commands = parser.add_subparsers(dest="command", required=True)
    extract = commands.add_parser("extract", help="Run an extraction phase.")
    extract.add_argument("--source", required=True, help="Website URL or local folder path.")
    extract.add_argument(
        "--phase", required=True, choices=("check", "discover", "download", "readme", "all")
    )
    extract.add_argument("--since", type=int, metavar="YYYY")
    extract.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)

    if args.phase != "check":
        extract.error("Only tool checks are scaffolded. Bulk downloads require approval after discovery.")
    try:
        probe = source_adapter(args.source).check()
    except (NotImplementedError, OSError, ValueError) as error:
        extract.exit(1, f"Check failed: {error}\n")

    print(f"PASS: source is readable and the write probe was verified at {probe}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
