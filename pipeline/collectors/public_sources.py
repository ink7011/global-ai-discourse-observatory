"""Low-volume, verified public metadata collectors (stdlib only)."""
from __future__ import annotations

import json
import re
import socket
import urllib.robotparser
from datetime import datetime
from html.parser import HTMLParser
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit, urlunsplit
from urllib.request import Request, build_opener
from xml.etree import ElementTree

from pipeline.processing.normalize import clean_text, make_document, parse_datetime

USER_AGENT = "SHUAMONE-Observatory/0.4 (public metadata research; no full-text collection)"
ATOM = "{http://www.w3.org/2005/Atom}"
DEFAULT_OPENER = build_opener()


def allowed_url(url: str, source: dict[str, Any]) -> str:
    """Allow only absolute HTTPS links on explicitly verified source hosts."""
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in source.get("allowed_hosts", []):
        raise ValueError("URL is not on this source's verified HTTPS host allowlist")
    return url


def verified_item_url(url: str, source: dict[str, Any]) -> str:
    """Upgrade only an explicitly verified legacy item route, never a general HTTP URL."""
    parts = urlsplit(url)
    upgrade = source.get("verified_https_upgrade")
    if parts.scheme == "http" and upgrade:
        if (
            parts.hostname == upgrade["host"]
            and parts.path.startswith(upgrade["path_prefix"])
            and not parts.query and not parts.fragment
        ):
            return urlunsplit(("https", upgrade["host"], parts.path, "", ""))
        raise ValueError("Unverified HTTP item URL rejected")
    return allowed_url(url, source)


def excerpt(text: str, limit: int = 600) -> str:
    """Bound review text; the original document remains available at its source URL."""
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


def public_summary(document: dict[str, Any]) -> str:
    """Do not expose the title fallback as though it were a supplied summary."""
    if document.get("text_scope") == "title_only":
        return ""
    return excerpt(document.get("text", ""))


def fetch_url(url: str, opener=None, *, source: dict[str, Any], max_bytes: int = 2_000_000) -> bytes:
    """Fetch a configured endpoint; redirect targets must remain on its allowlist."""
    allowed_url(url, source)
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/atom+xml, application/json, application/xml, text/html"})
    with (opener or DEFAULT_OPENER.open)(request, timeout=25) as response:
        allowed_url(response.geturl(), source)
        content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if url == source.get("url"):
            expected_content_type = source.get("expected_content_type")
            if expected_content_type and content_type != expected_content_type:
                raise ValueError("Response Content-Type does not match the verified feed format")
        content_length = response.headers.get("Content-Length")
        if content_length and int(content_length) > max_bytes:
            raise ValueError("Response exceeds collection size limit")
        payload = response.read(max_bytes + 1)
        if len(payload) > max_bytes:
            raise ValueError("Response exceeds collection size limit")
        return payload


def child_text(node: ElementTree.Element, name: str) -> str:
    return (node.findtext(name) or "").strip()


def parse_rss(payload: bytes, source: dict[str, Any], collected_at: str) -> tuple[list[dict[str, Any]], int]:
    """Collect RSS/Atom metadata and supplied summary, never scrape full articles."""
    root = ElementTree.fromstring(payload)
    if root.tag == "rss":
        channel = root.find("channel")
        if channel is None:
            raise ValueError("Invalid RSS channel")
        channel_link = child_text(channel, "link")
        items = channel.findall("item")
        field_map = lambda item: (child_text(item, "title"), child_text(item, "link"), child_text(item, "pubDate") or child_text(item, "{http://purl.org/dc/elements/1.1/}date"), child_text(item, "description"), child_text(item, "guid") or child_text(item, "link"))
    elif root.tag == f"{ATOM}feed":
        channel_link = next((link.get("href", "") for link in root.findall(f"{ATOM}link") if link.get("rel", "alternate") == "alternate"), "")
        items = root.findall(f"{ATOM}entry")
        field_map = lambda item: (child_text(item, f"{ATOM}title"), next((link.get("href", "") for link in item.findall(f"{ATOM}link") if link.get("rel", "alternate") == "alternate"), ""), child_text(item, f"{ATOM}published") or child_text(item, f"{ATOM}updated"), child_text(item, f"{ATOM}summary") or child_text(item, f"{ATOM}content"), child_text(item, f"{ATOM}id"))
    else:
        raise ValueError("Endpoint did not return RSS or Atom XML")
    expected_host = source.get("expected_channel_host")
    if not expected_host or urlsplit(channel_link).hostname != expected_host:
        raise ValueError("Feed identity does not match the verified source")
    if source.get("require_non_empty_feed") and not items:
        raise ValueError("Verified feed returned no items; do not report an empty response as successful coverage")
    documents = []
    skipped_invalid = 0
    for item in items:
        title, url, published_at, text, external_id = field_map(item)
        if not url or not published_at:
            continue
        if parse_datetime(published_at) > parse_datetime(collected_at):
            # The schema rejects future observations; record them as invalid metadata.
            skipped_invalid += 1
            continue
        url = verified_item_url(url, source)
        item_path_prefix = source.get("item_path_prefix")
        if item_path_prefix and not urlsplit(url).path.startswith(item_path_prefix):
            raise ValueError("Item URL is outside this source's verified article route")
        if source.get("summary_mode") == "title_only":
            text = ""
        documents.append(make_document(
            source_id=source["id"], source_name=source["name"], source_type=source["source_type"],
            external_id=external_id or url, url=url, title=title, text=text,
            published_at=published_at, collected_at=collected_at,
            discourse_region=source["discourse_region"], owner_entity=source.get("owner_entity"),
            language=source.get("language", "unknown"),
        ))
    return documents, skipped_invalid


class DeepSeekNewsParser(HTMLParser):
    """Read the small, dated official news list; never follow article links."""

    def __init__(self, index_url: str, allowed_hosts: list[str]):
        super().__init__(convert_charrefs=True)
        self.index_url = allowed_url(index_url, {"allowed_hosts": allowed_hosts})
        self.allowed_hosts = allowed_hosts
        self.cards: list[dict[str, Any]] = []
        self.card: dict[str, Any] | None = None
        self.heading: str | None = None
        self.date = False
        self.summary = False
        self.depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        classes = (attributes.get("class") or "").split()
        if tag == "a" and ("ds-news-hero-card" in classes or "ds-news-list-item" in classes):
            if self.card is not None:
                raise ValueError("Nested DeepSeek news cards are not supported")
            self.card = {"url": allowed_url(urljoin(self.index_url, attributes.get("href") or ""), {"allowed_hosts": self.allowed_hosts}), "summary": []}
            self.depth = 1
            return
        if self.card is None:
            return
        self.depth += 1
        if tag in ("h2", "h3"):
            self.heading = tag
        elif tag == "span" and "text-ds-description" in classes and not self.card.get("published_at"):
            self.date = True
        elif tag == "p" and self.card.get("title") and "ds-text-caption" in classes:
            self.summary = True

    def handle_endtag(self, tag: str) -> None:
        if self.card is None:
            return
        self.heading = None if tag in ("h2", "h3") else self.heading
        self.date = False if tag == "span" else self.date
        self.summary = False if tag == "p" else self.summary
        self.depth -= 1
        if tag == "a" and self.depth == 0:
            self.cards.append(self.card)
            self.card = None

    def handle_data(self, data: str) -> None:
        if self.card is None:
            return
        if self.heading:
            self.card["title"] = clean_text(data)
        elif self.date:
            self.card["published_at"] = clean_text(data)
        elif self.summary:
            self.card["summary"].append(clean_text(data))


def parse_deepseek_news(payload: bytes, source: dict[str, Any], collected_at: str) -> list[dict[str, Any]]:
    """Parse only public index metadata; page structure changes fail closed."""
    parser = DeepSeekNewsParser(source["url"], source.get("allowed_hosts", []))
    parser.feed(payload.decode("utf-8"))
    parser.close()
    if not parser.cards:
        raise ValueError("DeepSeek news index structure has changed; no records inferred")
    documents = []
    for card in parser.cards:
        url = allowed_url(card["url"], source)
        date = card.get("published_at", "")
        if not re.fullmatch(r"[A-Z][a-z]+ \d{1,2}, \d{4}", date):
            raise ValueError("DeepSeek news card has an unexpected publication date")
        published_at = datetime.strptime(date, "%B %d, %Y").strftime("%Y-%m-%dT00:00:00Z")
        documents.append(make_document(
            source_id=source["id"], source_name=source["name"], source_type="official",
            external_id=url, url=url, title=card.get("title", ""),
            text=" ".join(card["summary"]), published_at=published_at,
            collected_at=collected_at, discourse_region="cn", language="en",
            owner_entity="deepseek",
        ))
    return documents


def parse_hacker_news(payload: bytes, source: dict[str, Any], collected_at: str, query: str) -> list[dict[str, Any]]:
    """Map story-level API hits to stable HN item URLs."""
    response = json.loads(payload)
    if not isinstance(response.get("hits"), list):
        raise ValueError("Hacker News response has no hits array")
    documents = []
    for hit in response["hits"]:
        if not hit.get("objectID") or not hit.get("created_at") or not hit.get("title"):
            continue
        story_text = hit.get("story_text") or ""
        url = f"https://news.ycombinator.com/item?id={hit['objectID']}"
        documents.append(make_document(
            source_id=source["id"], source_name=source["name"], source_type="community",
            external_id=str(hit["objectID"]), url=url, title=hit["title"], text=story_text,
            published_at=hit["created_at"], collected_at=collected_at,
            discourse_region="global", language="en", retrieval_query=query,
        ))
    return documents


def assert_robots_allowed(source: dict[str, Any], opener=None) -> None:
    """Check exact path-level robots rules; do not reinterpret disallowed aliases."""
    if not source.get("check_robots"):
        return
    policy_url = allowed_url(source["policy_url"], source)
    rules = urllib.robotparser.RobotFileParser()
    rules.parse(fetch_url(policy_url, opener, source=source, max_bytes=100_000).decode("utf-8").splitlines())
    if not rules.can_fetch(USER_AGENT, source["url"]):
        raise ValueError("The configured endpoint is disallowed by the site's robots.txt")


def collect_source(source: dict[str, Any], *, window_start: str, window_end: str,
                   collected_at: str, entities: list[dict[str, Any]], opener=None) -> dict[str, Any]:
    """Return a source-scoped result; failures never become zero-document success."""
    base: dict[str, Any] = {"source_id": source["id"], "source_name": source["name"], "source_type": source["source_type"], "status": "failed", "documents": [], "collected_at": collected_at, "request_count": 0}
    if not source.get("enabled"):
        return {**base, "status": "not_integrated", "reason": source.get("notes", "Source is disabled")}
    allowed_url(source["url"], source)
    allowed_url(source["policy_url"], source)
    try:
        assert_robots_allowed(source, opener)
        if source["kind"] == "rss":
            payload = fetch_url(source["url"], opener, source=source)
            documents, invalid_metadata_count = parse_rss(payload, source, collected_at)
            base["request_count"] = 1
            base["invalidMetadataCount"] = invalid_metadata_count
        elif source["kind"] == "hacker_news":
            start_timestamp = int(parse_datetime(window_start).timestamp())
            end_timestamp = int(parse_datetime(window_end).timestamp())
            documents = []
            for entity in entities:
                if not entity.get("active"):
                    continue
                query = entity["name"]
                params = urlencode({"query": query, "tags": "story", "hitsPerPage": 100, "numericFilters": f"created_at_i>={start_timestamp},created_at_i<{end_timestamp}"})
                payload = fetch_url(f"{source['url']}?{params}", opener, source=source)
                documents.extend(parse_hacker_news(payload, source, collected_at, query))
                base["request_count"] += 1
        elif source["kind"] == "deepseek_news_index":
            payload = fetch_url(source["url"], opener, source=source)
            documents = parse_deepseek_news(payload, source, collected_at)
            base["request_count"] = 1
        else:
            raise ValueError("Unsupported collector kind")
        start, end = parse_datetime(window_start), parse_datetime(window_end)
        skipped = [{"url": doc["url"], "publishedAt": doc["published_at"], "reason": "outside_observation_window"} for doc in documents if not start <= parse_datetime(doc["published_at"]) < end]
        if base.get("invalidMetadataCount"):
            base["metadataWarning"] = "Some supplied timestamps exceeded collection time; records were skipped without date repair."
        documents = [doc for doc in documents if start <= parse_datetime(doc["published_at"]) < end]
        result = {**base, "status": "ok", "documents": documents, "raw_document_count": len(documents)}
        if skipped:
            result["skippedItemCount"] = len(skipped)
            result["skippedItems"] = skipped[:100]
        return result
    except (HTTPError, URLError, TimeoutError, socket.timeout, json.JSONDecodeError, ElementTree.ParseError, ValueError, OSError) as error:
        status = error.code if isinstance(error, HTTPError) else None
        return {**base, "error": str(error), "http_status": status}
