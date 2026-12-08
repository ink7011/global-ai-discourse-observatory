"""Offline tests for the official oEmbed probe; no network required."""
import io
import json
import unittest
from urllib.error import HTTPError
from pipeline.collectors.x_oembed import probe_account, run, validate_account_url


class FakeResponse:
    status = 200
    def __init__(self, payload): self.payload = payload
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, *args): return json.dumps(self.payload).encode()


class XOEmbedTest(unittest.TestCase):
    def test_rejects_unverified_or_arbitrary_urls(self):
        with self.assertRaises(ValueError): validate_account_url("https://x.com/search?q=OpenAI")
        with self.assertRaises(ValueError): validate_account_url("https://example.com/OpenAI")
        self.assertEqual(validate_account_url("https://x.com/OpenAI"), "https://x.com/OpenAI")

    def test_embed_only_response_never_becomes_a_document(self):
        payload = {"html": '<a class="twitter-timeline" href="https://x.com/OpenAI">Posts by OpenAI</a>'}
        result = probe_account("https://x.com/OpenAI", lambda *args, **kwargs: FakeResponse(payload))
        self.assertEqual(result.status, "embed_only")
        self.assertEqual(result.document_candidates, 0)
        self.assertFalse(result.traceability["post_id"])

    def test_rate_limit_is_a_failure_not_zero_discussion(self):
        def limited(*args, **kwargs): raise HTTPError("https://publish.x.com", 429, "Too Many Requests", {}, io.BytesIO())
        result = probe_account("https://x.com/OpenAI", limited)
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.http_status, 429)
        self.assertEqual(result.document_candidates, 0)

    def test_unconfigured_registry_sends_no_request(self):
        report = run()
        self.assertEqual(report["status"], "not_integrated")
        self.assertEqual(report["valid_document_count"], 0)
        self.assertFalse(report["is_production_data"])


if __name__ == "__main__": unittest.main()
