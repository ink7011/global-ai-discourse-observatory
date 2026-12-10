"""Offline tests for the public collection and deterministic analysis pipeline."""
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from pipeline.collectors.public_sources import collect_source, fetch_url, parse_deepseek_news, parse_hacker_news, parse_rss
from pipeline.processing.analyze import aggregate, contains_alias, match_document
from pipeline.processing.normalize import deduplicate, make_document
from pipeline.review_report import summarize_annotations
from pipeline.review_sample import create_review_sample, sample_documents
from pipeline.run import build_snapshot
from pipeline.storage.publish import assert_public_copies, assert_published_snapshot_current, build_history_index, publish_snapshot, validate_snapshot, write_history_index
from pipeline.workflow_record import parse_iso, record_run, verify_run_for_commit, workflow_start_from_environment

COLLECTED_AT = "2026-12-08T00:00:00Z"
SOURCE = {"id": "qwen_blog_rss", "name": "Qwen Blog", "source_type": "official", "discourse_region": "cn", "owner_entity": "alibaba_qwen", "expected_channel_host": "qwenlm.github.io", "allowed_hosts": ["qwenlm.github.io"]}
HN_SOURCE = {"id": "hn_algolia", "name": "Hacker News", "source_type": "community", "discourse_region": "global"}
DICTIONARY = {"terms": [{"id": "open-source", "canonical": "Open Source", "chinese": "开源", "aliases": ["open source", "开源"]}, {"id": "reasoning", "canonical": "Reasoning", "aliases": ["reasoning"]}, {"id": "inference", "canonical": "Inference", "aliases": ["inference"]}]}
ENTITIES = [{"id": "alibaba_qwen", "name": "Alibaba / Qwen", "region": "cn", "match_aliases": ["Qwen"], "model_aliases": ["Qwen"]}, {"id": "bytedance_seed", "name": "ByteDance / Seed", "region": "cn", "match_aliases": ["ByteDance Seed"], "model_aliases": ["Seed"]}]


class PublicSourceTest(unittest.TestCase):
    def test_verified_rss_creates_traceable_metadata_only(self):
        payload = b"""<rss><channel><title>Qwen</title><link>https://qwenlm.github.io/blog/</link><item><title>Qwen open source model</title><link>https://qwenlm.github.io/blog/example/?utm_source=test</link><guid>post-1</guid><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate><description>A reasoning model.</description></item></channel></rss>"""
        documents, invalid_count = parse_rss(payload, SOURCE, COLLECTED_AT)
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
        document = parse_rss(payload, SOURCE, COLLECTED_AT)[0][0]
        self.assertEqual(document["text_scope"], "title_only")
        matched = match_document(document, ENTITIES, DICTIONARY)
        self.assertEqual(matched["keyword_matches"]["reasoning"]["mentions"], 1)

    def test_official_news_index_is_limited_to_dated_same_domain_metadata(self):
        source = {"id": "deepseek_news_index", "name": "DeepSeek Research & News", "source_type": "official", "discourse_region": "cn", "owner_entity": "deepseek", "url": "https://www.deepseek.com/en/news", "allowed_hosts": ["www.deepseek.com"]}
        payload = b"""<main><a class="ds-news-hero-card" href="/en/news/reasoning-model/"><p><span class="text-ds-description">December 7, 2026</span></p><h2>DeepSeek reasoning model</h2><p class="ds-text-body-sm">A public announcement summary.</p></a><a class="ds-research-item" href="https://arxiv.org/abs/123"><span>December 7, 2026</span><span>Not a news item</span></a></main>"""
        documents = parse_deepseek_news(payload, source, COLLECTED_AT)
        self.assertEqual(len(documents), 1)
        self.assertEqual(documents[0]["published_at"], "2026-12-07T00:00:00Z")
        self.assertEqual(documents[0]["owner_entity"], "deepseek")
        self.assertNotIn("full_text", documents[0])
        with self.assertRaises(ValueError):
            parse_deepseek_news(payload.replace(b'href="/en/news/reasoning-model/"', b'href="https://example.com/news"'), source, COLLECTED_AT)

    def test_link_only_rss_description_is_not_a_content_summary(self):
        payload = b"""<rss><channel><link>https://www.infoq.cn</link><item><title>InfoQ headline</title><link>https://www.infoq.cn/article/example</link><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate><description>&lt;a href='https://www.infoq.cn/article/example'&gt;view original&lt;/a&gt;</description></item></channel></rss>"""
        source = {"id": "infoq_cn_feed", "name": "InfoQ", "source_type": "media", "discourse_region": "cn", "expected_channel_host": "www.infoq.cn", "allowed_hosts": ["www.infoq.cn"], "summary_mode": "title_only"}
        document = parse_rss(payload, source, COLLECTED_AT)[0][0]
        self.assertEqual(document["text_scope"], "title_only")
        future_payload = payload.replace(b"Mon, 07 Dec 2026 10:00:00 GMT", b"Tue, 08 Dec 2026 10:00:00 GMT")
        self.assertEqual(parse_rss(future_payload, source, COLLECTED_AT), ([], 1))
        with self.assertRaises(ValueError):
            parse_rss(payload.replace(b"https://www.infoq.cn/article/example</link>", b"https://example.com/article</link>"), source, COLLECTED_AT)

    def test_geekpark_feed_upgrades_only_verified_article_route_and_ignores_full_body(self):
        source = {
            "id": "geekpark_cn_rss", "name": "极客公园", "source_type": "media",
            "discourse_region": "cn", "expected_channel_host": "mainssl.geekpark.net",
            "allowed_hosts": ["mainssl.geekpark.net", "www.geekpark.net"],
            "verified_https_upgrade": {"host": "www.geekpark.net", "path_prefix": "/news/"},
            "summary_mode": "title_only",
        }
        payload = """<rss><channel><link>https://mainssl.geekpark.net/rss.rss</link><item><title>MiniMax 开源模型</title><link>http://www.geekpark.net/news/375030</link><pubDate>Tue, 08 Dec 2026 01:43:52 +0800</pubDate><description>Full article body must not enter title-only analysis.</description></item></channel></rss>""".encode()
        document = parse_rss(payload, source, COLLECTED_AT)[0][0]
        self.assertEqual(document["url"], "https://www.geekpark.net/news/375030")
        self.assertEqual(document["text_scope"], "title_only")
        self.assertEqual(document["text"], "MiniMax 开源模型")
        for url in ("http://example.com/news/1", "http://www.geekpark.net/about", "http://www.geekpark.net/news/1?x=1"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                parse_rss(payload.replace(b"http://www.geekpark.net/news/375030", url.encode()), source, COLLECTED_AT)

    def test_v2ex_atom_retains_title_metadata_but_never_post_body(self):
        source = json.loads((Path(__file__).parents[1] / "data" / "dictionaries" / "sources.json").read_text())
        source = next(item for item in source if item["id"] == "v2ex_hot_atom")
        payload = """<feed xmlns="http://www.w3.org/2005/Atom"><title>V2EX - 最热</title><link rel="alternate" href="https://www.v2ex.com/"/><entry><id>tag:www.v2ex.com,2026-12-09:/t/1263243</id><title>MiniMax 开源模型讨论</title><link rel="alternate" href="https://www.v2ex.com/t/1263243#reply1"/><published>2026-12-07T01:40:38Z</published><updated>2026-12-07T02:00:00Z</updated><content type="html">Secret full post body about GPT safety.</content></entry></feed>""".encode()
        document = parse_rss(payload, source, COLLECTED_AT)[0][0]
        self.assertEqual(document["url"], "https://www.v2ex.com/t/1263243")
        self.assertEqual(document["external_id"], "tag:www.v2ex.com,2026-12-09:/t/1263243")
        self.assertEqual(document["published_at"], "2026-12-07T01:40:38Z")
        self.assertEqual(document["language"], "mixed")
        self.assertEqual(document["text_scope"], "title_only")
        self.assertEqual(document["text"], "MiniMax 开源模型讨论")
        self.assertEqual(document["matching"], {"scope": "title_only"})
        self.assertNotIn("Secret full post body", document["text"])
        matched = match_document(document, ENTITIES + [{"id": "minimax", "name": "MiniMax", "region": "cn", "match_aliases": ["MiniMax"]}], DICTIONARY)
        self.assertEqual(matched["entity_ids"], ["minimax"])
        self.assertEqual(matched["keyword_ids"], ["open-source"])

    def test_v2ex_rejects_empty_wrong_route_and_future_atom(self):
        source = next(item for item in json.loads((Path(__file__).parents[1] / "data" / "dictionaries" / "sources.json").read_text()) if item["id"] == "v2ex_hot_atom")
        payload = b"""<feed xmlns="http://www.w3.org/2005/Atom"><link rel="alternate" href="https://www.v2ex.com/"/><entry><title>MiniMax</title><link rel="alternate" href="https://www.v2ex.com/t/1"/><published>2026-12-07T01:40:38Z</published></entry></feed>"""
        empty = b"""<feed xmlns="http://www.w3.org/2005/Atom"><link rel="alternate" href="https://www.v2ex.com/"/></feed>"""
        with self.assertRaisesRegex(ValueError, "no items"):
            parse_rss(empty, source, COLLECTED_AT)
        with self.assertRaisesRegex(ValueError, "verified article route"):
            parse_rss(payload.replace(b"https://www.v2ex.com/t/1", b"https://www.v2ex.com/other/1"), source, COLLECTED_AT)
        self.assertEqual(parse_rss(payload.replace(b"2026-12-07T01:40:38Z", b"2026-12-08T01:40:38Z"), source, COLLECTED_AT), ([], 1))

    def test_v2ex_feed_content_type_is_checked_before_parsing(self):
        class Response:
            headers = {"Content-Type": "text/html"}
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def geturl(self): return "https://www.v2ex.com/feed/tab/hot.xml"
            def read(self, limit): return b""
        source = next(item for item in json.loads((Path(__file__).parents[1] / "data" / "dictionaries" / "sources.json").read_text()) if item["id"] == "v2ex_hot_atom")
        with self.assertRaisesRegex(ValueError, "Content-Type"):
            fetch_url(source["url"], lambda *args, **kwargs: Response(), source=source)
        self.assertEqual(fetch_url(source["policy_url"], lambda *args, **kwargs: Response(), source=source), b"")

    def test_v2ex_robots_policy_is_not_mistaken_for_atom(self):
        class Response:
            def __init__(self, url, body, content_type):
                self.url, self.body = url, body
                self.headers = {"Content-Type": content_type}
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def geturl(self): return self.url
            def read(self, limit): return self.body[:limit]
        source = next(item for item in json.loads((Path(__file__).parents[1] / "data" / "dictionaries" / "sources.json").read_text()) if item["id"] == "v2ex_hot_atom")
        feed = """<feed xmlns="http://www.w3.org/2005/Atom"><title>V2EX - 最热</title><link rel="alternate" href="https://www.v2ex.com/"/><entry><title>MiniMax 开源模型</title><link rel="alternate" href="https://www.v2ex.com/t/1"/><published>2026-12-07T01:40:38Z</published></entry></feed>""".encode()
        responses = {source["policy_url"]: Response(source["policy_url"], b"User-agent: *\nDisallow: /signin\n", "text/plain"), source["url"]: Response(source["url"], feed, "application/atom+xml;charset=UTF-8")}
        result = collect_source(source, window_start="2026-12-01T00:00:00Z", window_end=COLLECTED_AT, collected_at=COLLECTED_AT, entities=[], opener=lambda request, timeout: responses[request.full_url])
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["raw_document_count"], 1)
        self.assertEqual(result["documents"][0]["text"], "MiniMax 开源模型")

    def test_disabled_source_is_never_requested(self):
        source = {"id": "reddit_data_api", "name": "Reddit", "source_type": "community", "enabled": False, "url": "https://oauth.reddit.com", "allowed_hosts": ["oauth.reddit.com"], "policy_url": "https://oauth.reddit.com/robots.txt", "notes": "OAuth required"}
        result = collect_source(source, window_start="2026-12-01T00:00:00Z", window_end=COLLECTED_AT, collected_at=COLLECTED_AT, entities=[], opener=lambda *args, **kwargs: self.fail("Disabled source sent a request"))
        self.assertEqual(result["status"], "not_integrated")
        self.assertEqual(result["request_count"], 0)

    def test_robots_specific_path_rule_does_not_disable_verified_feed_xml(self):
        class Response:
            headers = {}
            def __init__(self, url, body): self.url, self.body = url, body
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def geturl(self): return self.url
            def read(self, limit): return self.body[:limit]
        source = {"id": "infoq_cn_feed", "name": "InfoQ", "kind": "rss", "source_type": "media", "discourse_region": "cn", "enabled": True, "url": "https://www.infoq.cn/feed.xml", "allowed_hosts": ["www.infoq.cn"], "policy_url": "https://www.infoq.cn/robots.txt", "expected_channel_host": "www.infoq.cn", "check_robots": True, "summary_mode": "title_only"}
        feed = b"<rss><channel><link>https://www.infoq.cn</link><item><title>Qwen model</title><link>https://www.infoq.cn/article/example</link><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"
        def opener(request, timeout):
            return opener.calls[request.full_url]
        opener.calls = {source["policy_url"]: Response(source["policy_url"], b"User-agent: *\nDisallow: /feed/\n"), source["url"]: Response(source["url"], feed)}
        result = collect_source(source, window_start="2026-12-01T00:00:00Z", window_end=COLLECTED_AT, collected_at=COLLECTED_AT, entities=[], opener=opener)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["raw_document_count"], 1)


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

        document = self.document(title="Introducing llama.cpp benchmark dashboard", text="")
        self.assertNotIn("meta_ai", match_document(document, [{**self.meta, "match_exclusions": ["llama.cpp"]}], DICTIONARY)["entity_ids"])

    @property
    def meta(self):
        return {"id": "meta_ai", "name": "Meta AI", "region": "global", "match_aliases": ["Meta AI", "Llama"], "model_aliases": ["Llama"]}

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
        sources = [{**candidate} for candidate in configured_sources]
        results = [{"source_id": candidate["id"], "status": "not_integrated" if not candidate.get("enabled") else "ok", "collected_at": COLLECTED_AT} for candidate in sources]
        return build_snapshot(documents=[matched_document], sources=sources, entities=ENTITIES, dictionary=DICTIONARY, window_start=datetime(2026, 12, 7, tzinfo=timezone.utc), window_end=datetime(2026, 12, 8, tzinfo=timezone.utc), source_results=results)

    def test_explicit_isolated_candidate_path_does_not_fail_logging(self):
        root = Path(__file__).parents[1]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            fixtures = path / "fixtures"
            fixtures.mkdir()
            sources = json.loads((root / "data" / "dictionaries" / "sources.json").read_text())
            for source in sources:
                result = {"source_id": source["id"], "source_name": source["name"], "source_type": source["source_type"], "status": "not_integrated" if not source.get("enabled") else "ok", "collected_at": COLLECTED_AT, "documents": []}
                if source["id"] == "qwen_blog_rss":
                    result["documents"] = [ProcessingTest().document()]
                (fixtures / f"{source['id']}.json").write_text(json.dumps(result), encoding="utf-8")
            output = path / "isolated-candidate.json"
            completed = subprocess.run([sys.executable, str(root / "pipeline" / "run.py"), "--days", "30", "--fixtures", str(fixtures), "--output", str(output)], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(completed.stdout)["candidate"], str(output))
            self.assertEqual(json.loads(output.read_text())["verifiedDocuments"], 1)
            latest = (root / "public" / "data" / "latest.json").read_bytes()
            validated = subprocess.run([sys.executable, str(root / "pipeline" / "run.py"), "--days", "30", "--fixtures", str(fixtures), "--output", str(path / "must-not-exist.json"), "--validate-only"], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(validated.stdout)["validation"], "passed")
            self.assertIsNone(json.loads(validated.stdout)["candidate"])
            self.assertFalse((path / "must-not-exist.json").exists())
            self.assertEqual((root / "public" / "data" / "latest.json").read_bytes(), latest)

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

    def test_official_only_samples_cannot_enable_cross_regional_comparison(self):
        documents = []
        for index in range(12):
            document = ProcessingTest().document(external_id=f"official-{index}", url=f"https://qwenlm.github.io/blog/{index}")
            documents.append({**document, **match_document(document, ENTITIES, DICTIONARY)})
        sources = [{"id": "qwen_blog_rss", "name": "Qwen Blog", "source_type": "official", "discourse_region": "cn", "enabled": True}, {"id": "hn_algolia", "name": "Hacker News", "source_type": "community", "discourse_region": "global", "enabled": True}, {"id": "openai_news_rss", "name": "OpenAI News", "source_type": "official", "discourse_region": "global", "enabled": True}]
        results = [{"source_id": source["id"], "status": "ok", "collected_at": COLLECTED_AT} for source in sources]
        snapshot = build_snapshot(documents=documents, sources=sources, entities=ENTITIES, dictionary=DICTIONARY, window_start=datetime(2026, 12, 7, tzinfo=timezone.utc), window_end=datetime(2026, 12, 8, tzinfo=timezone.utc), source_results=results)
        self.assertEqual(snapshot["comparison"]["status"], "insufficient_data")
        self.assertIn("media and community", snapshot["comparison"]["reason"])

    def test_review_sample_is_deterministic_and_deduplicated(self):
        snapshot = self.snapshot()
        sample = sample_documents(snapshot)
        self.assertEqual(len(sample), 1)
        self.assertEqual(sample, sample_documents(snapshot))
        self.assertEqual(sample[0]["topics"], ["open-source", "reasoning"])
        self.assertEqual(sample[0]["entity_matches"]["alibaba_qwen"]["fields"], ["title"])
        self.assertEqual(sample[0]["keyword_matches"]["reasoning"]["fields"], ["text"])

    def test_review_requires_retained_text_and_two_distinct_human_reviewers(self):
        import csv
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            snapshot_path = path / "snapshot.json"
            snapshot_path.write_text(json.dumps(self.snapshot(), ensure_ascii=False), encoding="utf-8")
            sample_path = path / "sample.csv"
            created = create_review_sample(snapshot_path, sample_path)
            self.assertEqual(created["annotationStatus"], "pending_two_independent_human_reviewers")
            with sample_path.open(encoding="utf-8", newline="") as stream:
                row = next(csv.DictReader(stream))
            self.assertEqual(row["publicSummary"], "Reasoning")
            self.assertIn("Qwen", row["entityMatches"])
            self.assertIn("reasoning", row["topicMatches"])
            for reviewer, name in (("reviewer-a", "A"), ("reviewer-b", "B")):
                with (path / f"{sample_path.stem}.{reviewer}.csv").open(encoding="utf-8", newline="") as stream:
                    rows = list(csv.DictReader(stream))
                    fields = rows[0].keys()
                for annotation in rows:
                    annotation.update({"reviewerId": name, "reviewedAt": "2026-12-08T08:00:00Z", "scopeConfirmed": "yes", "fullTextReviewed": "no", "entityDecision": "supported", "topicDecision": "supported"})
                    if reviewer == "reviewer-b" and annotation["id"] == row["id"]:
                        annotation["entityDecision"] = "not_supported"
                        annotation["entityCorrection"] = "none"
                        annotation["reviewerNote"] = "Offline test disagreement."
                with (path / f"{reviewer}.csv").open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
                    writer.writeheader()
                    writer.writerows(rows)
            report = summarize_annotations(sample_path, path / "reviewer-a.csv", path / "reviewer-b.csv")
            self.assertEqual(report["entityAgreement"], {"count": 0, "total": 1, "rate": 0.0})
            self.assertEqual(report["topicAgreement"]["rate"], 1.0)
            self.assertEqual(report["status"], "two_independent_human_annotations_complete_adjudication_pending")
            self.assertNotIn("precision", report)
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                summarize_annotations(sample_path, path / f"{sample_path.stem}.reviewer-a.csv", path / f"{sample_path.stem}.reviewer-b.csv")
            rows[0]["entityDecision"] = "not_supported"
            invalid_rows = [dict(annotation) for annotation in rows]
            invalid_rows[0]["reviewedAt"] = "not-a-date"
            with (path / "invalid-date.csv").open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
                writer.writeheader()
                writer.writerows(invalid_rows)
            with self.assertRaisesRegex(ValueError, "timezone-aware ISO"):
                summarize_annotations(sample_path, path / "reviewer-a.csv", path / "invalid-date.csv")
            rows[0]["reviewerId"] = "A"
            with (path / "reviewer-b.csv").open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, "distinct human reviewer"):
                summarize_annotations(sample_path, path / "reviewer-a.csv", path / "reviewer-b.csv")
            rows[0]["sampleId"] = "different-sample"
            with (path / "reviewer-b.csv").open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, "sampleId"):
                summarize_annotations(sample_path, path / "reviewer-a.csv", path / "reviewer-b.csv")

    def test_legacy_review_sample_does_not_claim_phase4_annotation_readiness(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            snapshot = self.snapshot()
            del snapshot["reviewDocuments"]
            snapshot_path = path / "legacy.json"
            snapshot_path.write_text(json.dumps(snapshot), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "retained review text"):
                create_review_sample(snapshot_path, path / "sample.csv")

    def test_publication_rejects_invalid_window_or_inconsistent_complete_ledger(self):
        sources = json.loads((Path(__file__).parents[1] / "data" / "dictionaries" / "sources.json").read_text())
        snapshot = self.snapshot()
        snapshot["documents"][0]["publishedAt"] = "2026-12-09T00:00:00Z"
        with self.assertRaisesRegex(ValueError, "in-window|window"):
            validate_snapshot(snapshot, sources)
        snapshot = self.snapshot()
        snapshot["reviewDocuments"][0]["topics"] = []
        with self.assertRaisesRegex(ValueError, "complete review ledger"):
            validate_snapshot(snapshot, sources)
        snapshot = self.snapshot()
        snapshot["regions"]["cn"]["documents"] = 2
        with self.assertRaisesRegex(ValueError, "unique entity/topic evidence"):
            validate_snapshot(snapshot, sources)
        snapshot = self.snapshot()
        snapshot["activeSources"] = 2
        with self.assertRaisesRegex(ValueError, "Active source count"):
            validate_snapshot(snapshot, sources)

    def test_history_index_includes_only_formal_observations(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            dated = publish_snapshot(self.snapshot(), path, latest_path=path / "latest.json")
            index = build_history_index(path, path / "latest.json")
            self.assertEqual(index["trendStatus"], "insufficient_data")
            self.assertEqual(index["snapshots"][0]["observationDate"], "2026-12-08")
            self.assertEqual(index["snapshots"][0]["url"], "/api/v1/snapshots/2026-12-08")
            self.assertEqual(index["snapshots"][0].keys(), {"observationDate", "lastSuccessfulUpdate", "entityMatchedDocuments", "entityAndTopicDocuments", "activeSources", "comparisonStatus", "sha256", "url"})
            self.assertNotIn("reviewDocuments", index["snapshots"][0])
            public = path / "public" / "history.json"
            write_history_index(path, public, path / "latest.json")
            (public.parent / "latest.json").write_bytes((path / "latest.json").read_bytes())
            assert_public_copies(path, path / "latest.json", public)
            copy = public.parent / "snapshots" / "2026-12-08.json"
            copy.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "immutable digest"):
                assert_public_copies(path, path / "latest.json", public)
            with self.assertRaisesRegex(ValueError, "differs from history"):
                write_history_index(path, public, path / "latest.json")
            copy.write_bytes(dated.read_bytes())
            (path / "2026-13-01.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "filenames"):
                build_history_index(path, path / "latest.json")
            self.assertTrue(dated.exists())

    def test_history_can_append_a_new_date_without_modifying_previous_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            public = path / "public" / "history.json"
            first = self.snapshot()
            second = json.loads(json.dumps(first).replace("2026-12-08T00:00:00Z", "2026-12-09T00:00:00Z").replace("2026-12-07T00:00:00Z", "2026-12-08T00:00:00Z"))
            second["observationDate"] = "2026-12-09"
            second["lastSuccessfulUpdate"] = "2026-12-09T00:00:00Z"
            second["window"].update(start="2026-12-08T00:00:00Z", end="2026-12-09T00:00:00Z")
            first_dated = publish_snapshot(first, path, latest_path=path / "latest.json", history_path=public)
            old_copy = public.parent / "snapshots" / first_dated.name
            old_history = public.read_bytes()
            old_digest = json.loads(old_history)["snapshots"][0]
            second_dated = publish_snapshot(second, path, latest_path=path / "latest.json", history_path=public)
            index = json.loads(public.read_text())
            self.assertEqual(index["trendStatus"], "multiple_observations_available")
            self.assertEqual(index["snapshots"][1], old_digest)
            self.assertEqual(first_dated.read_bytes(), old_copy.read_bytes())
            self.assertEqual(second_dated.read_bytes(), (public.parent / "snapshots" / second_dated.name).read_bytes())
            assert_public_copies(path, path / "latest.json", public)
            # Recreate the failed 2026-12-09 state: canonical new date, one-day public history.
            (public.parent / "snapshots" / second_dated.name).unlink()
            public.write_bytes(old_history)
            write_history_index(path, public, path / "latest.json")
            assert_public_copies(path, path / "latest.json", public)
            self.assertEqual(first_dated.read_bytes(), old_copy.read_bytes())
            tampered = json.loads(public.read_text())
            tampered["snapshots"][1]["sha256"] = "0" * 64
            public.write_text(json.dumps(tampered), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "remove or modify"):
                write_history_index(path, public, path / "latest.json")

    def test_workflow_records_distinguish_schedule_and_manual_dispatch(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            parameters = dict(run_id="48000000001", run_started_at="2026-12-08T08:00:00Z", run_url="https://github.com/ink7011/global-ai-discourse-observatory/actions/runs/48000000001", observation_date="2026-12-08", outcome="success", publication_status="existing_snapshot_verified", collection_status="success", frontend_status="success", commit_sha="abc123", destination=path, public_index=path / "public" / "runs.json")
            record = record_run(event="workflow_dispatch", **parameters)
            self.assertEqual(record["scheduleEvidence"], "manual_dispatch_not_schedule_evidence")
            index = json.loads((path / "manifest.json").read_text())
            self.assertEqual(index["scheduleStatus"], "not_yet_observed")
            record_run(**{**parameters, "run_id": "48000000002", "run_url": "https://github.com/ink7011/global-ai-discourse-observatory/actions/runs/48000000002", "event": "schedule", "outcome": "failure"})
            index = json.loads((path / "public" / "runs.json").read_text())
            self.assertEqual(index["scheduleStatus"], "natural_schedule_observed")
            self.assertEqual(index["successfulScheduleStatus"], "not_yet_observed")
            self.assertEqual(index["records"][0]["outcome"], "failure")
            self.assertFalse(index["records"][0]["event"] == "workflow_dispatch")
            record_run(event="workflow_dispatch", **parameters)
            with self.assertRaisesRegex(ValueError, "idempotent retry"):
                record_run(**{**parameters, "event": "workflow_dispatch", "outcome": "failure"})
            with self.assertRaisesRegex(ValueError, "match its GitHub run ID"):
                record_run(**{**parameters, "run_id": "48000000003", "event": "schedule"})

    def test_workflow_timestamp_fallback_uses_verified_current_run_metadata(self):
        environment = {
            "GITHUB_RUN_ID": "48023300927",
            "GITHUB_REPOSITORY": "ink7011/global-ai-discourse-observatory",
            "GITHUB_TOKEN": "test-token",
            "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_SHA": "64fb6c19a19aa0898b01ea6c624713f7ca5447d5",
        }
        payload = {
            "id": 48023300927,
            "event": "workflow_dispatch",
            "head_sha": environment["GITHUB_SHA"],
            "run_started_at": "2026-12-08T08:49:45Z",
        }

        class Response:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def read(self):
                return json.dumps(payload).encode()

        with patch.dict("os.environ", environment, clear=True), patch("urllib.request.urlopen", return_value=Response()) as request:
            self.assertEqual(workflow_start_from_environment(), "2026-12-08T08:49:45Z")
        payload["event"] = "schedule"
        with patch.dict("os.environ", environment, clear=True), patch("urllib.request.urlopen", return_value=Response()):
            with self.assertRaisesRegex(ValueError, "event does not match"):
                workflow_start_from_environment()
        with self.assertRaisesRegex(ValueError, "non-empty ISO"):
            parse_iso("")

    def test_commit_requires_current_run_and_consistent_public_index(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            parameters = dict(run_id="48025689281", event="workflow_dispatch", run_started_at="2026-12-08T09:04:39Z", run_url="https://github.com/ink7011/global-ai-discourse-observatory/actions/runs/48025689281", observation_date="2026-12-08", outcome="success", publication_status="existing_snapshot_verified", collection_status="success", frontend_status="success", commit_sha="ecf34b7cd6fb127b78a5f866d1e7cb9c1394ee8f", destination=path, public_index=path / "public" / "runs.json")
            with self.assertRaisesRegex(ValueError, "no persisted execution record"):
                verify_run_for_commit(parameters["run_id"], "workflow_dispatch", path, path / "public" / "runs.json")
            record_run(**parameters)
            verified = verify_run_for_commit(parameters["run_id"], "workflow_dispatch", path, path / "public" / "runs.json")
            self.assertEqual(verified["scheduleEvidence"], "manual_dispatch_not_schedule_evidence")
            index_path = path / "public" / "runs.json"
            index = json.loads(index_path.read_text())
            index["records"][0]["event"] = "schedule"
            index_path.write_text(json.dumps(index), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "differs from its canonical manifest"):
                verify_run_for_commit(parameters["run_id"], "workflow_dispatch", path, index_path)
            (path / "manifest.json").write_text(json.dumps(index), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "schedule evidence conflicts"):
                verify_run_for_commit(parameters["run_id"], "workflow_dispatch", path, index_path)

    def test_registry_extension_does_not_require_rewriting_published_history(self):
        snapshot = self.snapshot()
        current = json.loads((Path(__file__).parents[1] / "data" / "dictionaries" / "sources.json").read_text())
        extended = current + [{"id": "future_verified_feed", "name": "Future", "source_type": "media", "discourse_region": "cn"}]
        validate_snapshot(snapshot, extended, require_current_registry=False)
        with self.assertRaises(ValueError):
            validate_snapshot(snapshot, extended)


if __name__ == "__main__":
    unittest.main()
