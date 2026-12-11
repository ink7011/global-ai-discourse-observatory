"""Offline tests for the isolated OpenCompass Releases research collector."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError

from pipeline.research_free_sources import (
    API_HOST,
    ENDPOINT,
    MAX_RESPONSE_BYTES,
    PER_PAGE,
    SOURCE_ID,
    _assert_api_url,
    _assert_release_url,
    collect_opencompass_releases,
    validate_candidate_output_path,
)

OBSERVED = "2026-12-11T16:00:00Z"
START = "2026-12-01T00:00:00Z"
END = "2026-12-11T16:00:00Z"


def release(release_id=101, *, tag="v1.0", published="2026-12-05T12:00:00Z", **extra):
    return {
        "id": release_id,
        "tag_name": tag,
        "html_url": f"https://github.com/open-compass/opencompass/releases/tag/{tag}",
        "published_at": published,
        "prerelease": False,
        "body": "must not be retained",
        "assets": [{"name": "large.zip", "download_count": 999}],
        **extra,
    }


class FakeResponse:
    def __init__(self, payload, *, status=200, headers=None, url=ENDPOINT):
        self.payload = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
        self.status = status
        self.headers = headers or {"Content-Type": "application/json; charset=utf-8"}
        self.url = url
        self.read_limits = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def geturl(self):
        return self.url

    def read(self, limit):
        self.read_limits.append(limit)
        return self.payload[:limit] if len(self.payload) <= limit else self.payload


class FakeOpener:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.requests = []
        self.timeouts = []

    def open(self, request, timeout):
        self.requests.append(request)
        self.timeouts.append(timeout)
        if self.error:
            raise self.error
        return self.response


class ResearchFreeSourcesTest(unittest.TestCase):
    def collect(self, payload, *, headers=None, url=ENDPOINT):
        opener = FakeOpener(FakeResponse(payload, headers=headers, url=url))
        result = collect_opencompass_releases(
            window_start=START, window_end=END, observed_at=OBSERVED, opener=opener
        )
        return result, opener

    def test_single_anonymous_page_and_field_allowlist(self):
        item = release()
        result, opener = self.collect([item], headers={
            "Content-Type": "application/json",
            "Link": '<https://api.github.com/repos/open-compass/opencompass/releases?per_page=30&page=2>; rel="next"',
            "X-RateLimit-Remaining": "59",
        })
        self.assertEqual(result["status"], "ok_bounded_page")
        self.assertEqual(result["counts"]["inWindowItems"], 1)
        self.assertEqual(result["requestAudit"]["requestCount"], 1)
        self.assertTrue(result["requestAudit"]["hasNextPage"])
        self.assertFalse(result["requestAudit"]["paginationFollowed"])
        self.assertEqual(len(opener.requests), 1)
        request = opener.requests[0]
        self.assertIn(f"https://{API_HOST}/repos/open-compass/opencompass/releases?per_page={PER_PAGE}&page=1", request.full_url)
        self.assertIsNone(request.get_header("Authorization"))
        self.assertEqual(request.get_header("Accept"), "application/vnd.github+json")
        self.assertEqual(set(result["rawDocuments"][0]), {"id", "tag_name", "html_url", "published_at", "prerelease"})
        self.assertNotIn("body", result["rawDocuments"][0])
        self.assertNotIn("assets", result["rawDocuments"][0])
        document = result["documents"][0]
        self.assertEqual(document["sourceId"], SOURCE_ID)
        self.assertFalse(document["isDiscourseDocument"])
        self.assertEqual(document["textScope"], "metadata")
        self.assertNotIn("must not be retained", json.dumps(result))
        self.assertNotIn("download_count", json.dumps(result))
        self.assertEqual(result["requestAudit"]["responseHeaders"]["x-ratelimit-remaining"], "59")

    def test_window_start_is_inclusive_and_end_is_exclusive(self):
        rows = [
            release(1, tag="at-start", published=START),
            release(2, tag="before-end", published="2026-12-10T23:59:59Z"),
            release(3, tag="at-end", published=END),
        ]
        result, _ = self.collect(rows)
        self.assertEqual([item["id"] for item in result["rawDocuments"]], [1, 2])
        self.assertEqual(result["counts"]["inWindowItems"], 2)

    def test_duplicate_id_is_counted_and_not_repeated(self):
        result, _ = self.collect([release(7, tag="v7"), release(7, tag="v7")])
        self.assertEqual(len(result["documents"]), 1)
        self.assertEqual(result["counts"]["duplicateItems"], 1)

    def test_invalid_items_and_drafts_are_not_normalized(self):
        rows = [
            release(1, draft=True),
            release(True, tag="bool-id"),
            release(3, tag="bad-url", html_url="https://evil.example/releases/tag/x"),
            release(4, tag="bad-time", published="not-a-date"),
            release(5, tag="bad-flag", prerelease="false"),
            release(6, tag="valid"),
        ]
        result, _ = self.collect(rows)
        self.assertEqual(len(result["documents"]), 1)
        self.assertEqual(result["counts"]["invalidMetadata"], 5)
        self.assertIn("warning", result)

    def test_empty_and_out_of_window_states_are_not_collapsed_to_zero(self):
        empty, _ = self.collect([])
        old, _ = self.collect([release(8, published="2026-11-01T00:00:00Z")])
        self.assertEqual(empty["status"], "empty_response")
        self.assertEqual(old["status"], "no_in_window_items")
        self.assertEqual(old["counts"]["responseItems"], 1)
        self.assertEqual(old["counts"]["inWindowItems"], 0)

    def test_http_403_and_429_fail_closed_without_retry(self):
        for code in (403, 429):
            with self.subTest(code=code):
                error = HTTPError(ENDPOINT, code, "limited", {"Retry-After": "60"}, None)
                opener = FakeOpener(error=error)
                result = collect_opencompass_releases(
                    window_start=START, window_end=END, observed_at=OBSERVED, opener=opener
                )
                self.assertEqual(result["status"], "rate_limited")
                self.assertEqual(result["requestAudit"]["requestCount"], 1)
                self.assertFalse(result["requestAudit"]["retryAttempted"])
                self.assertEqual(len(opener.requests), 1)
                self.assertEqual(result["requestAudit"]["responseHeaders"]["retry-after"], "60")

    def test_other_http_error_is_not_reported_as_empty(self):
        error = HTTPError(ENDPOINT, 503, "unavailable", {}, None)
        result = collect_opencompass_releases(
            window_start=START, window_end=END, observed_at=OBSERVED, opener=FakeOpener(error=error)
        )
        self.assertEqual(result["status"], "http_error")
        self.assertFalse(result["requestAudit"]["retryAttempted"])

    def test_transport_failure_and_redirect_outside_endpoint_fail_closed(self):
        failed = collect_opencompass_releases(
            window_start=START, window_end=END, observed_at=OBSERVED,
            opener=FakeOpener(error=URLError("offline")),
        )
        self.assertEqual(failed["status"], "failed")
        self.assertIsNone(failed["documents"] or None)
        redirected, _ = self.collect([release()], url="https://example.com/redirected")
        self.assertEqual(redirected["status"], "failed")
        self.assertEqual(redirected["documents"], [])

    def test_wrong_content_type_size_limit_and_non_array_fail(self):
        wrong_type, _ = self.collect([release()], headers={"Content-Type": "text/html"})
        self.assertEqual(wrong_type["status"], "failed")

        oversized_body = b" " * (MAX_RESPONSE_BYTES + 1)
        oversized, _ = self.collect([release()], headers={
            "Content-Type": "application/json", "Content-Length": str(MAX_RESPONSE_BYTES + 1)
        })
        self.assertEqual(oversized["status"], "failed")
        body_oversized, _ = self.collect(oversized_body, headers={"Content-Type": "application/json"})
        self.assertEqual(body_oversized["status"], "failed")

        non_array, _ = self.collect({"items": []})
        self.assertEqual(non_array["status"], "failed")

    def test_url_validation_rejects_credentials_ports_and_other_repositories(self):
        _assert_api_url(ENDPOINT)
        _assert_release_url("https://github.com/open-compass/opencompass/releases/tag/v1.0")
        for url in (
            "http://api.github.com/repos/open-compass/opencompass/releases",
            "https://user@api.github.com/repos/open-compass/opencompass/releases",
            "https://api.github.com:444/repos/open-compass/opencompass/releases",
            "https://api.github.com/repos/other/project/releases",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                _assert_api_url(url)
        for url in (
            "http://github.com/open-compass/opencompass/releases/tag/v1",
            "https://github.com.evil.example/open-compass/opencompass/releases/tag/v1",
            "https://user@github.com/open-compass/opencompass/releases/tag/v1",
            "https://github.com:444/open-compass/opencompass/releases/tag/v1",
            "https://github.com/open-compass/other/releases/tag/v1",
            "https://github.com/open-compass/opencompass/releases/tag/v1?token=x",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                _assert_release_url(url)

    def test_invalid_window_is_rejected_before_request(self):
        opener = FakeOpener(FakeResponse([]))
        with self.assertRaisesRegex(ValueError, "precede"):
            collect_opencompass_releases(window_start=END, window_end=END, observed_at=OBSERVED, opener=opener)
        with self.assertRaisesRegex(ValueError, "cannot precede"):
            collect_opencompass_releases(window_start=START, window_end=END, observed_at=START, opener=opener)
        self.assertEqual(opener.requests, [])

    def test_candidate_output_path_protects_production_and_checks_parent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "data" / "snapshots").mkdir(parents=True)
            (root / "data" / "dictionaries").mkdir(parents=True)
            (root / "public" / "data").mkdir(parents=True)
            allowed = root / "data" / "research-candidates" / "candidate.json"
            self.assertEqual(validate_candidate_output_path(allowed, root=root), allowed.resolve())
            outside_candidate_area = root / "data" / "candidate.json"
            with self.assertRaisesRegex(ValueError, "must be inside"):
                validate_candidate_output_path(outside_candidate_area, root=root)
            for protected in (
                root / "data" / "snapshots" / "candidate.json",
                root / "data" / "dictionaries" / "sources.json",
                root / "public" / "data" / "latest.json",
            ):
                with self.subTest(path=protected), self.assertRaisesRegex(ValueError, "protected production"):
                    validate_candidate_output_path(protected, root=root)
            missing_nested = root / "data" / "research-candidates" / "new-dir" / "nested" / "candidate.json"
            with self.assertRaisesRegex(ValueError, "parent must exist"):
                validate_candidate_output_path(missing_nested, root=root)
            self.assertFalse(allowed.exists())


if __name__ == "__main__":
    unittest.main()
