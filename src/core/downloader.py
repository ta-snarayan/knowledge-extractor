"""Validate native files and save them without replacing existing files."""

import hashlib
import io
import os
import re
import zipfile
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError


def notice_matches(notice: str, approved: str) -> bool:
    def normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text.lower()).strip()

    return bool(normalize(approved)) and normalize(notice) == normalize(approved)


def validate_file(data: bytes, file_format: str) -> str:
    if not data:
        raise ValueError("Downloaded file is empty.")
    if data.lstrip()[:256].lower().startswith((b"<!doctype html", b"<html")):
        raise ValueError("Downloaded response is an HTML page, not the requested file.")

    kind = file_format.lower()
    if kind == "pdf":
        if len(data) <= 10 * 1024:
            raise ValueError("Downloaded PDF is not larger than 10 KB.")
        if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-2048:]:
            raise ValueError("Downloaded file is not a complete PDF.")
        try:
            reader = PdfReader(io.BytesIO(data), strict=True)
            if not reader.pages:
                raise ValueError("Downloaded PDF has no pages.")
        except PdfReadError as error:
            raise ValueError("Downloaded PDF could not be parsed.") from error
    elif kind in {"zip", "docx", "xlsx", "pptx"}:
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                names = archive.namelist()
                if archive.testzip() is not None:
                    raise ValueError("Downloaded ZIP contains a corrupt member.")
                if kind != "zip":
                    root = {"docx": "word/", "xlsx": "xl/", "pptx": "ppt/"}[kind]
                    if "[Content_Types].xml" not in names or not any(
                        name.startswith(root) for name in names
                    ):
                        raise ValueError(f"Downloaded ZIP is not a {kind.upper()} document.")
        except zipfile.BadZipFile as error:
            raise ValueError("Downloaded file is not a valid ZIP archive.") from error
    elif kind == "exe":
        if not data.startswith(b"MZ"):
            raise ValueError("Downloaded file is not a Windows executable.")
    elif kind == "csv":
        if b"\x00" in data:
            raise ValueError("Downloaded CSV contains binary data.")
        try:
            data.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise ValueError("Downloaded CSV is not UTF-8 text.") from error
    else:
        raise ValueError(f"Unsupported file format: {file_format}")
    return hashlib.sha256(data).hexdigest()


def save_verified(data: bytes, file_format: str, destination: Path) -> str:
    digest = validate_file(data, file_format)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    if hashlib.sha256(destination.read_bytes()).hexdigest() != digest:
        raise OSError(f"Read-back verification failed for {destination}")
    return digest
