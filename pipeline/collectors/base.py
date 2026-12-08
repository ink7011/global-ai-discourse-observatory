"""Pipeline boundary for Phase 1. No collector is connected to production."""
from dataclasses import dataclass
from typing import Protocol

@dataclass
class CollectionResult:
    source_id: str
    status: str
    documents: list[dict]
    collected_at: str | None = None
    error: str | None = None

class Collector(Protocol):
    def collect(self, window_start: str, window_end: str) -> CollectionResult:
        """Collect only via an authorized and verified source."""
        ...
