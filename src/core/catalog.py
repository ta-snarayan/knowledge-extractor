"""Shared catalog columns and status vocabulary from the PRD."""

from enum import StrEnum


CATALOG_COLUMNS = (
    "asset_id",
    "item_id",
    "title",
    "source_section",
    "item_type",
    "funding",
    "date",
    "detail_url",
    "file_url",
    "file_format",
    "access_flag",
    "status",
    "local_path",
    "bytes",
    "sha256",
    "attempts",
    "last_attempt_utc",
    "notes",
)


class Status(StrEnum):
    DISCOVERED = "discovered"
    QUEUED = "queued"
    DOWNLOADED = "downloaded"
    SCREENSHOT_ONLY = "screenshot_only"
    NO_ACCESS = "no_access"
    PAYWALL = "paywall"
    NOT_AVAILABLE = "not_available"
    EXTERNAL_LINK = "external_link"
    FAILED = "failed"
    SKIPPED_DUPLICATE = "skipped_duplicate"
    EXPORT_CONTROL_REVIEW = "export_control_review"
