"""The interface between a content source and the shared extractor."""

from abc import ABC, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from ..core.catalog import Status


@dataclass(frozen=True)
class Item:
    item_id: str
    title: str
    detail_url: str
    access_flag: str = ""


@dataclass(frozen=True)
class Asset:
    file_url: str
    file_format: str


class SourceAdapter(ABC):
    @abstractmethod
    def check(self) -> Path:
        """Check the source and return the verified write-probe path."""

    def discover(self) -> Iterable[Item]:
        raise NotImplementedError("Discovery is not implemented in the scaffold.")

    def resolve_files(self, item: Item) -> Iterable[Asset]:
        raise NotImplementedError("File resolution is not implemented in the scaffold.")

    def classify_access(self, item: Item) -> Status:
        raise NotImplementedError("Access classification is not implemented in the scaffold.")
