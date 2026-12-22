"""Local folder source adapter."""

from pathlib import Path

from ..core.organizer import OUTPUT_ROOT, write_test_file
from .base import SourceAdapter


class LocalFolderAdapter(SourceAdapter):
    def __init__(self, path: Path) -> None:
        self.path = path

    def check(self) -> Path:
        next(self.path.iterdir(), None)
        output_dir = OUTPUT_ROOT / "local_folder"
        if output_dir.is_relative_to(self.path.resolve()):
            raise OSError("The probe output directory must be outside the source folder.")
        return write_test_file(output_dir)
