"""Shared deterministic schema and normalization for collected documents."""
from __future__ import annotations

import hashlib
import html
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

TRACKING_PARAMS = {"fbclid", "gclid", "mc_cid", "mc_eid", "ref", "ref_src"}
SOURCE_TYPES = {"social", "media", "official", "community"}


def clean_text(value: str | None) -> str:
    """Remove markup and control characters; retain public text for analysis."""
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]*>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def canonical_url(value: str) -> str:
    """Normalize URLs for duplicate detection without disguising provenance."""
    parts = urlsplit(value.strip())
    if parts.scheme != "https" or not parts.hostname:
        raise ValueError("Only absolute HTTPS source URLs are accepted")
    query = [(key, val) for key, val in parse_qsl(parts.query, keep_blank_values=True)
             if not key.lower().startswith("utm_") and key.lower() not in TRACKING_PARAMS]
    host = parts.hostname.lower()
    port = f":{parts.port}" if parts.port and parts.port != 443 else ""
    path = re.sub(r"/{2,}", "/", parts.path).rstrip("/") or "/"
    return urlunsplit(("https", host + port, path, urlencode(query), ""))


def parse_datetime(value: str) -> datetime:
    """Parse RSS and API ISO timestamps; naive dates are explicitly UTC."""
    from email.utils import parsedate_to_datetime
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def make_document(
    *, source_id: str, source_name: str, source_type: str,
    external_id: str, url: str, title: str, text: str,
    published_at: str, collected_at: str, discourse_region: str,
    language: str = "unknown", owner_entity: str | None = None,
    retrieval_query: str | None = None,
) -> dict[str, Any]:
    """Create a traceable document; empty records cannot enter analytics."""
    if source_type not in SOURCE_TYPES:
        raise ValueError("Unsupported source type")
    title, text = clean_text(title), clean_text(text)
    canonical = canonical_url(url)
    text_scope = "title_only" if not text else "title_and_public_summary"
    if not text:
        text = title
    if not title or not text:
        raise ValueError("Document must have a title and available public text")
    published = parse_datetime(published_at)
    collected = parse_datetime(collected_at)
    if published > collected:
        raise ValueError("Publication date cannot be after collection time")
    digest = hashlib.sha256((title if text_scope == "title_only" else f"{title}\n{text}").casefold().encode()).hexdigest()
    return {
        "schema_version": "1.0",
        "id": f"{source_id}:{external_id}",
        "source_id": source_id,
        "source_name": source_name,
        "source_type": source_type,
        "external_id": str(external_id),
        "url": canonical,
        "title": title,
        "text": text,
        "language": language,
        "published_at": published.isoformat().replace("+00:00", "Z"),
        "collected_at": collected.isoformat().replace("+00:00", "Z"),
        "discourse_region": discourse_region,
        "owner_entity": owner_entity,
        "retrieval_query": retrieval_query,
        "text_scope": text_scope,
        "content_sha256": digest,
        "matching": {"scope": "title_and_public_feed_summary"},
    }


def deduplicate(documents: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Deduplicate canonical URL first, then identical title/body content."""
    accepted, urls, contents = [], set(), set()
    duplicate_url = duplicate_content = 0
    for document in sorted(documents, key=lambda item: (item["published_at"], item["id"])):
        url = canonical_url(document["url"])
        content = document["content_sha256"]
        if url in urls:
            duplicate_url += 1
            continue
        if content in contents:
            duplicate_content += 1
            continue
        urls.add(url)
        contents.add(content)
        accepted.append(document)
    return accepted, {"duplicate_url": duplicate_url, "duplicate_content": duplicate_content}
