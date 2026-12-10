"""Offline negative-path and publication tests for the bounded R1 ecosystem slice."""
from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from pipeline.ecosystem import publish


class EcosystemSliceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source_data = publish.load_json(publish.DEFAULT_SOURCE)

    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory(prefix="ecosystem-slice-test-")
        self.root = Path(self.temporary_directory.name)
        self.destination = self.root / "public"

    def tearDown(self):
        self.temporary_directory.cleanup()

    def write_and_validate(self, data):
        path = self.root / "candidate.json"
        path.write_text(publish.serialize(data), encoding="utf-8")
        return publish.validate_slice(data, path)

    def assert_rejected(self, data, message):
        with self.assertRaisesRegex(ValueError, message):
            self.write_and_validate(data)

    def test_real_slice_has_traceable_records_and_no_ranking(self):
        data = copy.deepcopy(self.source_data)
        self.write_and_validate(data)
        self.assertEqual(len(data["entities"]), 9)
        self.assertEqual(len(data["relationships"]), 3)
        self.assertEqual(len(data["events"]), 3)
        self.assertEqual(len(data["evidence"]), 7)
        self.assertEqual({event["eventTime"]["precision"] for event in data["events"]}, {"date"})
        public = publish.derive_public_snapshot(data)
        self.assertEqual(public["staticRead"]["trendStatus"], "insufficient_data")
        self.assertEqual(public["staticRead"]["comparisonStatus"], "not_applicable_no_company_ranking")
        self.assertFalse(public["staticRead"]["isCompleteKnowledgeGraph"])
        serialized = publish.serialize(public).lower()
        for counter_key in ['"stars":', '"forks":', '"downloads":', '"likes":']:
            self.assertNotIn(counter_key, serialized)
        for evidence in public["evidence"]:
            self.assertNotIn("access", evidence)
            final_url = evidence["accessStatusDetail"]["finalUrl"]
            self.assertTrue(final_url.startswith("https://"))
            self.assertEqual(evidence["accessStatusDetail"]["hashScope"], "complete_retrieved_http_response_body")
            self.assertFalse(evidence["accessStatusDetail"]["persistentArchive"])
        self.assertEqual(public["evidence"][2]["url"], "https://github.com/openai/openai-python")
        self.assertEqual(public["evidence"][6]["url"], "https://huggingface.co/deepseek-ai/DeepSeek-V3.2")

    def test_missing_evidence_and_unavailable_evidence_are_rejected(self):
        data = copy.deepcopy(self.source_data)
        data["entities"][1]["evidenceIds"] = ["ev-does-not-exist"]
        self.assert_rejected(data, "missing evidence")
        data = copy.deepcopy(self.source_data)
        data["evidence"][0]["accessStatus"] = "not_retrieved"
        self.assert_rejected(data, "unavailable evidence")

    def test_semantic_failure_is_rejected_even_with_http_200(self):
        data = copy.deepcopy(self.source_data)
        data["evidence"][0]["access"]["semanticCheck"] = "passed_homepage_fallback"
        self.assert_rejected(data, "semantic")
        data = copy.deepcopy(self.source_data)
        data["evidence"][2]["access"]["contentType"] = "text/html; charset=utf-8"
        self.assert_rejected(data, "must be JSON")

    def test_repository_api_and_public_locator_must_match(self):
        data = copy.deepcopy(self.source_data)
        data["evidence"][2]["url"] = "https://github.com/openai/another-repository"
        self.assert_rejected(data, "locator disagree")
        data = copy.deepcopy(self.source_data)
        data["evidence"][6]["url"] = "https://huggingface.co/deepseek-ai/another-model"
        self.assert_rejected(data, "locator disagree")

    def test_missing_or_unknown_source_is_rejected(self):
        data = copy.deepcopy(self.source_data)
        data["evidence"][0]["sourceId"] = "unknown_source"
        self.assert_rejected(data, "unregistered source")
        data = copy.deepcopy(self.source_data)
        data["evidence"][0]["sourceId"] = "openai_community"
        self.assert_rejected(data, "not approved for this bounded slice")

    def test_duplicate_ids_and_dangling_relationships_are_rejected(self):
        data = copy.deepcopy(self.source_data)
        data["entities"].append(copy.deepcopy(data["entities"][0]))
        self.assert_rejected(data, "Duplicate entity ID")
        data = copy.deepcopy(self.source_data)
        data["relationships"][0]["targetEntityId"] = "missing-project"
        self.assert_rejected(data, "unresolved entity")

    def test_inference_cannot_be_promoted_to_a_verified_relationship(self):
        data = copy.deepcopy(self.source_data)
        data["relationships"][0]["evidenceQuality"]["directness"] = "contextual_inference"
        self.assert_rejected(data, "inferred relationship cannot be published as verified fact")
        data = copy.deepcopy(self.source_data)
        data["relationships"][0]["assertionStatus"] = "inferred_relationship"
        self.assert_rejected(data, "Schema validation failed")
        data["relationships"][0]["researchNote"] = "A bounded unresolved relationship candidate."
        data["relationships"][0]["verificationStatus"] = "needs_review"
        data["relationships"][0]["evidenceQuality"]["directness"] = "contextual_inference"
        data["relationships"][0]["evidenceQuality"]["sourceClass"] = "third_party"
        self.assert_rejected(data, "public-project maintenance")
        candidate = copy.deepcopy(self.source_data)
        inference = copy.deepcopy(candidate["relationships"][0])
        inference["id"] = "rel-unresolved-third-party-candidate"
        inference["sourceEntityId"] = "openai-gpt-6.1-terra"
        inference["assertionStatus"] = "inferred_relationship"
        inference["verificationStatus"] = "needs_review"
        inference["researchNote"] = "An unresolved hypothesis; it is not a verified relationship or part of the default fact graph."
        inference["evidenceQuality"]["directness"] = "contextual_inference"
        inference["evidenceQuality"]["sourceClass"] = "third_party"
        candidate["relationships"].append(inference)
        self.write_and_validate(candidate)
        public = publish.derive_public_snapshot(candidate)
        self.assertNotIn("rel-unresolved-third-party-candidate", {item["id"] for item in public["relationships"]})

    def test_commercial_claim_requires_explicit_evidence(self):
        data = copy.deepcopy(self.source_data)
        relationship = data["relationships"][0]
        relationship["category"] = "commercial"
        relationship["predicate"] = "commercial_partner_with"
        self.assert_rejected(data, "Schema validation failed")

    def test_event_date_and_unknown_time_semantics_are_enforced(self):
        data = copy.deepcopy(self.source_data)
        data["events"][0]["eventTime"]["start"] = "2026-10-25T00:00:00Z"
        data["events"][0]["eventTime"]["end"] = "2026-10-25T23:59:59Z"
        self.assert_rejected(data, "displayed source date")
        data = copy.deepcopy(self.source_data)
        data["events"][0]["eventTime"] = {"start": None, "end": None, "precision": "unknown", "semantics": "published_at"}
        self.assert_rejected(data, "Schema validation failed")
        data = copy.deepcopy(self.source_data)
        data["events"][0]["eventTime"]["start"] = "2026-10-26T10:00:00Z"
        self.assert_rejected(data, "Schema validation failed")

    def test_each_sample_requires_model_participant_and_maintenance_evidence(self):
        data = copy.deepcopy(self.source_data)
        data["events"][0]["participantEntityIds"] = ["openai"]
        self.assert_rejected(data, "must name its model")
        data = copy.deepcopy(self.source_data)
        data["relationships"] = [item for item in data["relationships"] if item["sourceEntityId"] != "deepseek"]
        for event in data["events"]:
            event["relatedRelationshipIds"] = [item for item in event["relatedRelationshipIds"] if not item.startswith("rel-deepseek-")]
        self.assert_rejected(data, "public-project maintenance")
        data = copy.deepcopy(self.source_data)
        data["entities"] = [item for item in data["entities"] if item["id"] != "openai-gpt-6.1-terra"]
        data["events"][0]["participantEntityIds"] = ["openai"]
        self.assert_rejected(data, "must name its model")

    def test_production_or_automation_claim_is_rejected(self):
        data = copy.deepcopy(self.source_data)
        data["collection"]["isProductionCollection"] = True
        self.assert_rejected(data, "Schema validation failed")
        data = copy.deepcopy(self.source_data)
        data["collection"]["isAutomatedSchedule"] = True
        self.assert_rejected(data, "Schema validation failed")

    def test_validate_only_does_not_write_and_atomic_replay_is_safe(self):
        source = self.root / "source.json"
        source.write_text(publish.serialize(self.source_data), encoding="utf-8")
        result = publish.publish(source, self.destination, validate_only=True, verify_existing_only=False)
        self.assertEqual(result["status"], "validated_only_no_files_written")
        self.assertFalse(self.destination.exists())
        first = publish.publish(source, self.destination, validate_only=False, verify_existing_only=False)
        self.assertEqual(first["status"], "published_local_static_snapshot")
        snapshot = self.destination / "snapshots" / "2026-12-10.json"
        original = snapshot.read_bytes()
        self.assertEqual(hashlib.sha256(original).hexdigest(), first["sha256"])
        second = publish.publish(source, self.destination, validate_only=False, verify_existing_only=False)
        self.assertEqual(second["sha256"], first["sha256"])
        self.assertEqual(snapshot.read_bytes(), original)
        checked = publish.publish(source, self.destination, validate_only=False, verify_existing_only=True)
        self.assertEqual(checked["status"], "verified_existing")
        self.assertEqual(self.destination.joinpath("latest.json").read_bytes(), original)
        self.assertEqual(len(list(self.root.rglob("*.tmp"))), 0)

    def test_changed_same_date_history_and_tampering_are_rejected(self):
        source = self.root / "source.json"
        source.write_text(publish.serialize(self.source_data), encoding="utf-8")
        publish.publish(source, self.destination, validate_only=False, verify_existing_only=False)
        snapshot = self.destination / "snapshots" / "2026-12-10.json"
        original = snapshot.read_bytes()
        changed = copy.deepcopy(self.source_data)
        changed["limitations"].append("A same-date correction must not silently replace history.")
        changed_source = self.root / "changed.json"
        changed_source.write_text(publish.serialize(changed), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "different same-date"):
            publish.publish(changed_source, self.destination, validate_only=False, verify_existing_only=False)
        self.assertEqual(snapshot.read_bytes(), original)
        snapshot.write_text(publish.serialize(publish.derive_public_snapshot(changed)), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "digest"):
            publish.verify_existing(self.destination)
        self.assertNotEqual(snapshot.read_bytes(), original)

    def test_mismatched_latest_is_rejected_without_rewriting(self):
        source = self.root / "source.json"
        source.write_text(publish.serialize(self.source_data), encoding="utf-8")
        publish.publish(source, self.destination, validate_only=False, verify_existing_only=False)
        latest = self.destination / "latest.json"
        latest.write_text("{}\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Latest differs"):
            publish.verify_existing(self.destination)
        self.assertEqual(latest.read_text(encoding="utf-8"), "{}\n")

    def test_verification_requires_a_complete_snapshot(self):
        with self.assertRaisesRegex(ValueError, "No complete"):
            publish.verify_existing(self.destination)


if __name__ == "__main__":
    unittest.main()
