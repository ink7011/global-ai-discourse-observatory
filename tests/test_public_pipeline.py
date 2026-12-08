"""Offline tests for the public collection and deterministic analysis pipeline."""
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from pipeline.collectors.public_sources import parse_hacker_news, parse_rss
from pipeline.processing.analyze import aggregate, contains_alias, match_document
from pipeline.processing.normalize import deduplicate, make_document
from pipeline.run import build_snapshot
from pipeline.storage.publish import assert_published_snapshot_current, publish_snapshot, validate_snapshot

COLLECTED_AT = "2026-12-08T00:00:00Z"
SOURCE = {"id": "qwen_blog_rss", "name": "Qwen Blog", "source_type": "official", "discourse_region": "cn", "owner_entity": "alibaba_qwen", "expected_channel_host": "qwenlm.github.io"}
HN_SOURCE = {"id": "hn_algolia", "name": "Hacker News", "source_type": "community", "discourse_region": "global"}
DICTIONARY = {"terms": [{"id": "open-source", "canonical": "Open Source", "chinese": "开源", "aliases": ["open source", "开源"]}, {"id": "reasoning", "canonical": "Reasoning", "aliases": ["reasoning"]}, {"id": "inference", "canonical": "Inference", "aliases": ["inference"]}]}
ENTITIES = [{"id": "alibaba_qwen", "name": "Alibaba / Qwen", "region": "cn", "match_aliases": ["Qwen"], "model_aliases": ["Qwen"]}, {"id": "bytedance_seed", "name": "ByteDance / Seed", "region": "cn", "match_aliases": ["ByteDance Seed"], "model_aliases": ["Seed"]}]


class PublicSourceTest(unittest.TestCase):
    def test_verified_rss_creates_traceable_metadata_only(self):
        payload = b"""<rss><channel><title>Qwen</title><link>https://qwenlm.github.io/blog/</link><item><title>Qwen open source model</title><link>https://qwenlm.github.io/blog/example/?utm_source=test</link><guid>post-1</guid><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate><description>A reasoning model.</description></item></channel></rss>"""
        documents = parse_rss(payload, SOURCE, COLLECTED_AT)
        self.assertEqual(len(documents), 1)
        self.assertEqual(documents[0]["url"], "https://qwenlm.github.io/blog/example")
        self.assertEqual(documents[0]["owner_entity"], "alibaba_qwen")
        self.assertNotIn("full_text", documents[0])

    def test_wrong_feed_identity_is_rejected(self):
        payload = b"<rss><channel><link>https://example.com</link></channel></rss>"
        with self.assertRaises(ValueError):
            parse_rss(payload, SOURCE, COLLECTED_AT)

    def test_hacker_news_maps_stable_original_url(self):
        payload = json.dumps({"hits": [{"objectID": "123", "created_at": "2026-12-07T10:00:00Z", "title": "DeepSeek reasoning", "story_text": None}]}).encode()
        documents = parse_hacker_news(payload, HN_SOURCE, COLLECTED_AT, "DeepSeek")
        self.assertEqual(documents[0]["url"], "https://news.ycombinator.com/item?id=123")
        self.assertEqual(documents[0]["retrieval_query"], "DeepSeek")
        self.assertEqual(documents[0]["text_scope"], "title_only")
        matched = match_document(documents[0], [], DICTIONARY)
        self.assertEqual(matched["keyword_matches"]["reasoning"]["mentions"], 1)

    def test_empty_rss_summary_is_title_only_not_duplicated_text(self):
        payload = b"""<rss><channel><link>https://qwenlm.github.io/blog/</link><item><title>Qwen reasoning</title><link>https://qwenlm.github.io/blog/reasoning</link><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"""
        document = parse_rss(payload, SOURCE, COLLECTED_AT)[0]
        self.assertEqual(document["text_scope"], "title_only")
        matched = match_document(document, ENTITIES, DICTIONARY)
        self.assertEqual(matched["keyword_matches"]["reasoning"]["mentions"], 1)


class ProcessingTest(unittest.TestCase):
    def document(self, url="https://qwenlm.github.io/blog/example", title="Qwen open source", text="Reasoning", external_id="one"):
        return make_document(source_id="qwen_blog_rss", source_name="Qwen Blog", source_type="official", external_id=external_id, url=url, title=title, text=text, published_at="2026-12-07T00:00:00Z", collected_at=COLLECTED_AT, discourse_region="cn", owner_entity="alibaba_qwen")

    def test_duplicate_url_and_content_are_separately_removed(self):
        documents = [self.document(), self.document(url="https://qwenlm.github.io/blog/example?utm_medium=x", external_id="two"), self.document(url="https://qwenlm.github.io/blog/other", external_id="three"), self.document(url="https://qwenlm.github.io/blog/fourth", title="Different", text="Inference", external_id="four")]
        unique, counts = deduplicate(documents)
        self.assertEqual(len(unique), 2)
        self.assertEqual(counts, {"duplicate_url": 1, "duplicate_content": 1})

    def test_matching_avoids_ambiguous_aliases_and_double_counting(self):
        self.assertFalse(contains_alias("seedling", "Seed"))
        matched = match_document({**self.document(title="Open source open source Qwen", text="Reasoning")}, ENTITIES, DICTIONARY)
        self.assertEqual(matched["keyword_matches"]["open-source"]["mentions"], 2)
        self.assertEqual(matched["entity_ids"], ["alibaba_qwen"])

    def test_document_and_mention_count_are_distinct(self):
        matched = match_document(self.document(text="Reasoning and reasoning"), ENTITIES, DICTIONARY)
        result = aggregate([{**self.document(text="Reasoning and reasoning"), **matched}], ENTITIES, DICTIONARY)
        keyword = next(item for item in result["cn"]["keywords"] if item["id"] == "reasoning")
        self.assertEqual(keyword["documentCount"], 1)
        self.assertEqual(keyword["mentionCount"], 2)
        self.assertTrue(keyword["evidence"][0]["url"].startswith("https://"))


class SnapshotTest(unittest.TestCase):
    def snapshot(self):
        document = ProcessingTest().document()
        matched = match_document(document, ENTITIES, DICTIONARY)
        matched_document = {**document, **matched}
        source = {**SOURCE, "enabled": True}
        configured_sources = json.loads((Path(__file__).parents[1] / "data" / "dictionaries" / "sources.json").read_text())
        sources = [{**candidate, "source_type": "media", "discourse_region": "cn", "enabled": False} if candidate["id"] == source["id"] else candidate for candidate in configured_sources]
        results = [{"source_id": candidate["id"], "status": "ok" if candidate["id"] == source["id"] else "not_integrated", "collected_at": COLLECTED_AT} for candidate in sources]
        return build_snapshot(documents=[matched_document], sources=sources, entities=ENTITIES, dictionary=DICTIONARY, window_start=datetime(2026, 12, 7, tzinfo=timezone.utc), window_end=datetime(2026, 12, 8, tzinfo=timezone.utc), source_results=results)

    def test_dated_snapshot_is_not_silently_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            snapshot = self.snapshot()
            dated = publish_snapshot(snapshot, path, latest_path=path / "latest.json")
            original = dated.read_text()
            with self.assertRaises(FileExistsError):
                publish_snapshot(snapshot, path, latest_path=path / "latest.json")
            self.assertEqual(dated.read_text(), original)

    def test_existing_snapshot_verification_is_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            dated = publish_snapshot(self.snapshot(), path, latest_path=path / "latest.json")
            original = {item.name: item.read_bytes() for item in path.iterdir()}
            self.assertEqual(assert_published_snapshot_current(path, path / "latest.json"), dated.resolve())
            self.assertEqual({item.name: item.read_bytes() for item in path.iterdir()}, original)
            (path / "latest.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                assert_published_snapshot_current(path, path / "latest.json")
            self.assertEqual(dated.read_bytes(), original[dated.name])

    def test_empty_or_demo_candidate_cannot_replace_latest(self):
        snapshot = self.snapshot()
        snapshot["documents"] = []
        with self.assertRaises(ValueError):
            validate_snapshot(snapshot, json.loads((Path(__file__).parents[1] / "data" / "dictionaries" / "sources.json").read_text()))
        with self.assertRaises(ValueError):
            validate_snapshot({**self.snapshot(), "dataMode": "DEMO"}, [SOURCE])

    def test_keyword_evidence_must_support_counts(self):
        snapshot = self.snapshot()
        snapshot["regions"]["cn"]["keywords"][0]["documentCount"] = 2
        with self.assertRaises(ValueError):
            validate_snapshot(snapshot, json.loads((Path(__file__).parents[1] / "data" / "dictionaries" / "sources.json").read_text()))


if __name__ == "__main__":
    unittest.main()
