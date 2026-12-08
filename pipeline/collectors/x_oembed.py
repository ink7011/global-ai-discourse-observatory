"""Free, official X oEmbed probe; not a general-purpose X scraper.

Only official account URLs explicitly configured by a maintainer are accepted.
The oEmbed response is used for embed availability, not invented post records.
Empty or rate-limited responses never count as zero discussion or success.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "data" / "pilots" / "x_oembed_probe.json"
ENDPOINT = "https://publish.x.com/oembed"


class EmbedLinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.links.append(dict(attrs))


@dataclass
class ProbeResult:
    url: str
    status: str
    http_status: int | None = None
    embed_available: bool = False
    document_candidates: int = 0
    traceability: dict[str, bool] = field(default_factory=dict)
    error: str | None = None


def validate_account_url(url: str) -> str:
    if not re.fullmatch(r"https://x\.com/[A-Za-z0-9_]{1,20}", url):
        raise ValueError("Only verified, public X account URLs are permitted")
    return url


def probe_account(url: str, opener=urlopen) -> ProbeResult:
    url = validate_account_url(url)
    query = urlencode({"url": url, "omit_script": "true", "dnt": "true"})
    request = Request(
        f"{ENDPOINT}?{query}",
        headers={"User-Agent": "GlobalAIDiscourseObservatory/0.1 (official-oembed-probe)"},
    )
    try:
        with opener(request, timeout=15) as response:
            payload: dict[str, Any] = json.load(response)
            parser = EmbedLinkParser()
            parser.feed(payload.get("html", ""))
            status_url = next((link.get("href") for link in parser.links if "/status/" in (link.get("href") or "")), None)
            if status_url:
                # oEmbed can return a single known status when explicitly supplied,
                # but this account-only probe must never treat it as a timeline post.
                raise ValueError("Unexpected status link in account oEmbed response")
            return ProbeResult(
                url=url,
                status="embed_only",
                http_status=response.status,
                embed_available=True,
                traceability={"post_id": False, "published_at": False, "post_text": False},
            )
    except HTTPError as error:
        return ProbeResult(url=url, status="failed", http_status=error.code, error=f"HTTP {error.code}")
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        return ProbeResult(url=url, status="failed", error=str(error))


def run() -> dict[str, Any]:
    entities = json.loads((ROOT / "data" / "dictionaries" / "entities.json").read_text())
    candidates = []
    for entity in entities:
        for account in entity.get("official_accounts", []):
            if account.get("platform") == "x" and account.get("verification_status") == "verified":
                candidates.append({"entity_id": entity["id"], "url": account["url"]})
    if not candidates:
        return {
            "data_status": "not_collected",
            "is_production_data": False,
            "source_type": "social",
            "platform": "x",
            "access_method": "official_oembed",
            "collected_at": datetime.now(timezone.utc).isoformat(),
            "documents": [],
            "valid_document_count": 0,
            "status": "not_integrated",
            "reason": "No verified official X account URLs are configured. No request was sent.",
        }
    results = [probe_account(candidate["url"]) for candidate in candidates]
    return {
        "data_status": "probe_only",
        "is_production_data": False,
        "source_type": "social",
        "platform": "x",
        "access_method": "official_oembed",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "documents": [],
        "valid_document_count": 0,
        "status": "unavailable" if not any(result.embed_available for result in results) else "embed_only",
        "results": [result.__dict__ for result in results],
        "note": "Embed availability is not document collection. Empty results never mean no discussion.",
    }


if __name__ == "__main__":
    report = run()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "valid_document_count": 0, "output": str(OUTPUT)}, ensure_ascii=False))
