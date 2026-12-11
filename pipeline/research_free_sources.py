"""Isolated, no-auth GitHub release metadata collector for research candidates.

This source is release-event metadata, not discourse and never enters the
production observation registry or regional document counts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import socket
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.processing.normalize import canonical_url, parse_datetime

SOURCE_ID = "opencompass_github_releases_api"
SOURCE_NAME = "OpenCompass GitHub Releases API"
API_HOST = "api.github.com"
REPOSITORY_URL = "https://github.com/open-compass/opencompass"
ENDPOINT = f"https://{API_HOST}/repos/open-compass/opencompass/releases"
RELEASE_HOST = "github.com"
RELEASE_PATH_PREFIX = "/open-compass/opencompass/releases/tag/"
MAX_RESPONSE_BYTES = 2_000_000
PER_PAGE = 30
TIMEOUT_SECONDS = 15
USER_AGENT = "SHUAMONE-Observatory/0.5 (bounded public release metadata; no authentication)"


class _SafeRedirectHandler(HTTPRedirectHandler):
    """Reject redirects outside the documented HTTPS GitHub API host."""
    def redirect_request(self, request, response, code, message, headers, new_url):
        _assert_api_url(new_url)
        return super().redirect_request(request, response, code, message, headers, new_url)


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _response_headers(headers: Any) -> dict[str, str | None]:
    """Retain only operational headers needed for bounded audit and backoff."""
    if headers is None:
        return {}
    keys = (
        "Content-Type", "Content-Length", "ETag", "Last-Modified", "Link",
        "X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset",
        "X-RateLimit-Resource", "Retry-After",
    )
    return {key.lower(): headers.get(key) for key in keys if headers.get(key) is not None}


def _assert_api_url(url: str) -> None:
    parts = urlsplit(url)
    expected_path = urlsplit(ENDPOINT).path
    if (
        parts.scheme != "https" or parts.hostname != API_HOST
        or parts.username or parts.password or parts.port not in (None, 443)
        or parts.path != expected_path
    ):
        raise ValueError("GitHub API URL or redirect target is outside the verified HTTPS endpoint")


def _assert_release_url(url: str) -> str:
    parts = urlsplit(url)
    if (
        parts.scheme != "https" or parts.hostname != RELEASE_HOST
        or parts.username or parts.password or parts.port not in (None, 443)
        or not parts.path.startswith(RELEASE_PATH_PREFIX)
        or parts.query or parts.fragment
    ):
        raise ValueError("Release URL is outside the verified OpenCompass repository release route")
    return canonical_url(url)


def _fetch_page(opener=None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Perform exactly one bounded, unauthenticated request; never retry 403/429."""
    query = urlencode({"per_page": PER_PAGE, "page": 1})
    request_url = f"{ENDPOINT}?{query}"
    _assert_api_url(request_url)
    request = Request(
        request_url,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": USER_AGENT,
        },
    )
    if opener is None:
        open_request = build_opener(_SafeRedirectHandler()).open
    else:
        open_request = opener.open if hasattr(opener, "open") else opener
    response = open_request(request, timeout=TIMEOUT_SECONDS)

    with response:
        status = getattr(response, "status", None) or getattr(response, "code", None) or 200
        final_url = response.geturl()
        _assert_api_url(final_url)
        headers = _response_headers(response.headers)
        content_type = (response.headers.get("Content-Type", "").split(";", 1)[0]).strip().lower()
        if status != 200:
            raise ValueError(f"GitHub API returned HTTP {status}")
        if content_type != "application/json":
            raise ValueError("GitHub API response Content-Type is not application/json")
        content_length = response.headers.get("Content-Length")
        if content_length and int(content_length) > MAX_RESPONSE_BYTES:
            raise ValueError("GitHub API response exceeds the configured size limit")
        payload = response.read(MAX_RESPONSE_BYTES + 1)
        if len(payload) > MAX_RESPONSE_BYTES:
            raise ValueError("GitHub API response exceeds the configured size limit")

    releases = json.loads(payload)
    if not isinstance(releases, list):
        raise ValueError("GitHub Releases endpoint response must be a JSON array")
    if len(releases) > PER_PAGE:
        raise ValueError("GitHub API returned more entries than the requested page bound")
    return releases, {
        "requestedUrl": request_url,
        "finalUrl": final_url,
        "httpStatus": status,
        "contentType": content_type,
        "observedBodyBytes": len(payload),
        "responseHeaders": headers,
        "authentication": "none",
        "requestCount": 1,
        "page": 1,
        "perPage": PER_PAGE,
        "paginationFollowed": False,
    }


def _safe_raw_release(release: dict[str, Any]) -> dict[str, Any]:
    """Allowlist metadata only; discard release body, assets and download metrics."""
    return {
        "id": release.get("id"),
        "tag_name": release.get("tag_name"),
        "html_url": release.get("html_url"),
        "published_at": release.get("published_at"),
        "prerelease": release.get("prerelease", False),
    }


def _normalize_release(release: dict[str, Any], observed_at: str) -> tuple[dict[str, Any], dict[str, Any]]:
    raw = _safe_raw_release(release)
    release_id = raw["id"]
    tag = raw["tag_name"]
    published_at = raw["published_at"]
    if isinstance(release_id, bool) or not isinstance(release_id, int) or release_id < 1:
        raise ValueError("Release is missing a valid numeric id")
    if not isinstance(tag, str) or not tag.strip():
        raise ValueError("Release is missing tag_name")
    if not isinstance(raw["prerelease"], bool):
        raise ValueError("Release prerelease flag must be boolean")
    if not isinstance(published_at, str) or not published_at.strip():
        raise ValueError("Release is missing published_at")
    release_url = _assert_release_url(raw["html_url"] or "")
    published = parse_datetime(published_at)
    observed = parse_datetime(observed_at)
    if published > observed:
        raise ValueError("Release publication timestamp is in the future")
    published_iso = iso_utc(published)
    content_sha = hashlib.sha256(
        json.dumps(raw, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    document = {
        "schemaVersion": "research-document-v1",
        "documentId": f"{SOURCE_ID}:{release_id}",
        "sourceId": SOURCE_ID,
        "sourceType": "repository",
        "documentClass": "software_release_metadata",
        "publisher": "OpenCompass",
        "repositoryUrl": REPOSITORY_URL,
        "externalId": str(release_id),
        "url": release_url,
        "title": tag.strip(),
        "textScope": "metadata",
        "publicSummary": None,
        "publicationTime": {
            "value": published_iso,
            "semantics": "published_at",
            "precision": "datetime",
            "status": "observed",
            "timezoneNote": "GitHub API supplied an ISO-8601 UTC publication timestamp.",
        },
        "observedAt": iso_utc(observed),
        "contentSha256": content_sha,
        "canonicalizationVersion": "url-v1",
        "dedupeKey": f"{SOURCE_ID}:{release_id}",
        "evidenceIds": [f"github-release:{release_id}"],
        "assertionStatus": "verified_fact",
        "collectionState": "observed",
        "releaseMetadata": {"tagName": tag.strip(), "prerelease": raw["prerelease"]},
        "isDiscourseDocument": False,
        "limitations": [
            "Repository release metadata is an event/evidence source, not public discourse.",
            "Only the latest single API page is requested; ordinary tags without a Release are excluded.",
            "Release metadata does not independently validate model performance, use, adoption, or impact.",
        ],
    }
    return raw, document


def collect_opencompass_releases(*, window_start: str, window_end: str,
                                 observed_at: str | None = None, opener=None) -> dict[str, Any]:
    """Collect bounded release metadata into a research-only normalized envelope."""
    observed_at = observed_at or iso_utc(utc_now())
    start, end, observed = parse_datetime(window_start), parse_datetime(window_end), parse_datetime(observed_at)
    if start >= end:
        raise ValueError("Observation window start must precede its end")
    if observed < end:
        raise ValueError("Observation time cannot precede the window end")

    result: dict[str, Any] = {
        "schemaVersion": "research-source-run-v1",
        "source": {
            "sourceId": SOURCE_ID,
            "name": SOURCE_NAME,
            "sourceType": "repository",
            "publisherClass": "platform_metadata",
            "repository": "open-compass/opencompass",
            "endpoint": ENDPOINT,
            "termsUrl": "https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#h-api-terms",
            "documentationUrl": "https://docs.github.com/en/rest/releases/releases#list-releases",
            "licenseUrl": "https://github.com/open-compass/opencompass/blob/main/LICENSE",
            "license": "Apache-2.0 (repository license; does not imply every GitHub service field is licensed under Apache-2.0)",
            "productionRelation": "research_candidate_not_production",
            "discourseEligible": False,
        },
        "observationWindow": {"start": iso_utc(start), "end": iso_utc(end), "timezone": "UTC", "basis": "published_at"},
        "collection": {
            "mode": "unauthenticated_public_api",
            "observedAt": iso_utc(observed),
            "credentialsUsed": False,
            "requestLimit": "one page, up to 30 releases; no pagination or retry",
            "responseLimitBytes": MAX_RESPONSE_BYTES,
            "timeoutSeconds": TIMEOUT_SECONDS,
        },
        "status": "failed",
        "requestAudit": None,
        "rawDocuments": [],
        "documents": [],
        "counts": {"responseItems": 0, "inWindowItems": 0, "invalidMetadata": 0, "duplicateItems": 0},
        "limitations": [
            "A public GitHub Releases API request is used; no GitHub login, OAuth, PAT, or GITHUB_TOKEN is used.",
            "Only id, tag, release URL, published timestamp and prerelease flag are retained; release body, assets and download counts are discarded.",
            "The source is a repository release record, not discourse or a benchmark result.",
            "The first 30 listed releases are bounded; pagination is recorded but not followed, so history may be incomplete.",
            "403/429 and transport failures fail closed and are never automatically retried.",
        ],
    }
    request_count = 0
    try:
        request_count = 1
        releases, request_audit = _fetch_page(opener=opener)
        result["requestAudit"] = request_audit
        result["counts"]["responseItems"] = len(releases)
        if not releases:
            result["status"] = "empty_response"
            return result

        next_page = bool(re.search(r'<[^>]+>;\s*rel="next"', request_audit["responseHeaders"].get("link", "")))
        result["requestAudit"]["hasNextPage"] = next_page
        unique_ids: set[str] = set()
        unique_urls: set[str] = set()
        raw_documents: list[dict[str, Any]] = []
        documents: list[dict[str, Any]] = []
        invalid = duplicates = 0
        for release in releases:
            if not isinstance(release, dict) or release.get("draft"):
                invalid += 1
                continue
            try:
                raw, document = _normalize_release(release, iso_utc(observed))
            except (TypeError, ValueError):
                invalid += 1
                continue
            published = parse_datetime(document["publicationTime"]["value"])
            if not start <= published < end:
                continue
            if raw["id"] in unique_ids or document["url"] in unique_urls:
                duplicates += 1
                continue
            unique_ids.add(raw["id"])
            unique_urls.add(document["url"])
            raw_documents.append(raw)
            documents.append(document)

        if not raw_documents:
            result["status"] = "no_in_window_items" if invalid < len(releases) else "invalid_response_items"
        else:
            result["status"] = "ok_bounded_page"
        result["rawDocuments"] = raw_documents
        result["documents"] = documents
        result["counts"].update({
            "inWindowItems": len(documents),
            "invalidMetadata": invalid,
            "duplicateItems": duplicates,
        })
        if invalid:
            result["warning"] = "Some response items lacked required metadata or were drafts; they were not normalized."
        return result
    except HTTPError as error:
        result["requestAudit"] = {
            "requestedUrl": error.url,
            "httpStatus": error.code,
            "responseHeaders": _response_headers(error.headers),
            "authentication": "none",
            "requestCount": request_count,
            "retryAttempted": False,
        }
        result["error"] = "GitHub API returned a non-success HTTP response; no retry was attempted."
        result["status"] = "rate_limited" if error.code in (403, 429) else "http_error"
    except (URLError, TimeoutError, socket.timeout, OSError, ValueError, json.JSONDecodeError) as error:
        result["error"] = f"{type(error).__name__}: {error}"
        result["status"] = "failed"
        if request_count:
            result["requestAudit"] = {"authentication": "none", "requestCount": request_count, "retryAttempted": False}
    return result


def validate_candidate_output_path(output: Path, *, root: Path = ROOT) -> Path:
    """Reject paths that could overwrite production observation data."""
    resolved = output.resolve()
    protected = [root / "data" / "snapshots", root / "public" / "data", root / "data" / "dictionaries"]
    if any(resolved == path.resolve() or path.resolve() in resolved.parents for path in protected):
        raise ValueError("Output path is inside a protected production data directory")
    candidate_root = (root / "data" / "research-candidates").resolve()
    if candidate_root not in resolved.parents:
        raise ValueError("Candidate output must be inside data/research-candidates")
    if not output.parent.exists() and output.parent.resolve() != candidate_root:
        raise ValueError("Candidate parent must exist or be the research-candidates directory")
    if output.exists() and not output.is_file():
        raise ValueError("Candidate output path exists and is not a regular file")
    return resolved


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=365, help="UTC lookback window; release history is still bounded to one API page")
    parser.add_argument("--output", type=Path, help="Research candidate output path; never a production snapshot")
    parser.add_argument("--dry-run", action="store_true", help="Collect and report without writing a candidate file")
    parser.add_argument("--replace-candidate", action="store_true", help="Replace an existing research candidate only")
    args = parser.parse_args()
    if not 1 <= args.days <= 3650:
        parser.error("--days must be between 1 and 3650")

    observed = utc_now()
    end = observed
    start = end - timedelta(days=args.days)
    result = collect_opencompass_releases(window_start=iso_utc(start), window_end=iso_utc(end), observed_at=iso_utc(observed))
    output = args.output or ROOT / "data" / "research-candidates" / f"opencompass-github-releases-{observed.date().isoformat()}.json"
    try:
        validate_candidate_output_path(output)
    except ValueError as error:
        parser.error(str(error))
    if result["status"] not in ("ok_bounded_page", "no_in_window_items"):
        print(json.dumps({"status": result["status"], "error": result.get("error"), "requestAudit": result.get("requestAudit"), "candidate": None}, ensure_ascii=False, indent=2))
        raise SystemExit(2)
    if not args.dry_run:
        if output.exists() and not args.replace_candidate:
            raise FileExistsError(f"Research candidate already exists: {output}; use --replace-candidate to replace it")
        if not output.parent.exists():
            output.parent.mkdir()
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "responseItems": result["counts"]["responseItems"],
        "inWindowItems": result["counts"]["inWindowItems"],
        "hasNextPage": (result.get("requestAudit") or {}).get("hasNextPage"),
        "requestCount": (result.get("requestAudit") or {}).get("requestCount"),
        "credentialsUsed": False,
        "discourseEligible": False,
        "candidate": None if args.dry_run else str(output),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
