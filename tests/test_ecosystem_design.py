"""Offline checks for the ecosystem research contracts; no network or production data."""

import json
import re
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "research" / "ecosystem" / "schemas"


class EcosystemDesignTests(unittest.TestCase):
    def validate(self, schema_name, instance):
        program = """
const fs = require('fs');
const Ajv = require('./node_modules/ajv');
const ajv = new Ajv({allErrors: true, strict: false});
const schema = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
const instance = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const valid = ajv.validate(schema, instance);
process.stdout.write(JSON.stringify({valid, errors: ajv.errors || []}));
process.exit(valid ? 0 : 2);
"""
        result = subprocess.run(
            ["node", "-e", program, str(SCHEMAS / schema_name), str(instance)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        return result.returncode == 0, result.stdout

    def test_schema_contracts_compile_and_reject_empty_object(self):
        for path in SCHEMAS.glob("*.schema.json"):
            with self.subTest(schema=path.name):
                valid, details = self.validate(path.name, SCHEMAS / "invalid-empty.json")
                self.assertFalse(valid, details)

    @classmethod
    def setUpClass(cls):
        (SCHEMAS / "invalid-empty.json").write_text("{}\n", encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        (SCHEMAS / "invalid-empty.json").unlink(missing_ok=True)

    def test_source_partitions_validate_and_cover_fifteen_companies(self):
        directory = ROOT / "research" / "ecosystem"
        paths = [
            directory / "SOURCE_INVENTORY.json",
            directory / "SOURCE_INVENTORY_CN_PART1.json",
            directory / "SOURCE_INVENTORY_CN_PART2.json",
        ]
        records = []
        for path in paths:
            with self.subTest(inventory=path.name):
                valid, details = self.validate("source-inventory.schema.json", path)
                self.assertTrue(valid, details)
                records.extend(json.loads(path.read_text(encoding="utf-8"))["sources"])
        company_ids = {
            company_id for record in records for company_id in record["companyIds"]
        }
        self.assertEqual(len(records), 105)
        self.assertEqual(len({record["sourceId"] for record in records}), 105)
        self.assertEqual(company_ids, {
            "openai", "anthropic", "google_deepmind", "meta_ai", "mistral",
            "alibaba_qwen", "deepseek", "zhipu", "minimax", "moonshot",
            "bytedance_seed", "tencent", "baidu", "stepfun", "xiaomi_mimo",
        })
        self.assertTrue(all(not record["enabledForCollection"] for record in records))
        self.assertEqual(len([r for r in records if r["verificationStatus"] == "unconfirmed"]), 22)
        self.assertEqual(len([r for r in records if r["sourceClass"] == "official_first_party"]), 50)
        self.assertEqual(len([r for r in records if r["sourceClass"] == "platform_native_first_party"]), 33)
        for record in records:
            if record["verificationStatus"] == "unconfirmed":
                self.assertIsNone(record["url"], record["sourceId"])
                self.assertEqual(record["sourceClass"], "unconfirmed")
                self.assertEqual(record["accessMethod"], "not_integrated")
                self.assertTrue(record.get("missingInformation"), record["sourceId"])
            if record["accessMethod"] == "conditional_review":
                self.assertTrue(record.get("missingInformation"), record["sourceId"])
        map_urls = set(re.findall(
            r"\]\((https://[^)]+)\)",
            (directory / "COMPANY_SOURCE_MAP.md").read_text(encoding="utf-8"),
        ))
        source_urls = {record["url"] for record in records if record["url"]}
        self.assertEqual(map_urls, source_urls)
        self.assertEqual(len(map_urls), 83)
        for record in records:
            if record["url"]:
                self.assertIn(record["url"], map_urls, record["sourceId"])
        for record in records:
            self.assertTrue(
                record["accessMethod"] in ("manual_public_page", "documented_api", "observed_public_api", "official_rss")
                or record["verificationStatus"] == "unconfirmed"
                or "missingInformation" in record,
                record["sourceId"],
            )

    def test_verified_entity_requires_evidence(self):
        path = SCHEMAS / "invalid-entity.json"
        path.write_text(json.dumps({
            "schemaVersion": "ecosystem-entity-v1",
            "id": "example",
            "entityType": "company",
            "canonicalName": "Example",
            "aliases": [],
            "roles": ["developer_platform"],
            "lifecycleStatus": "unknown",
            "assertionStatus": "verified_fact",
            "externalIdentifiers": [],
            "observedAt": "2026-12-10T00:00:00Z",
            "evidenceIds": []
        }), encoding="utf-8")
        try:
            valid, details = self.validate("entity.schema.json", path)
            self.assertFalse(valid, details)
        finally:
            path.unlink(missing_ok=True)

    def test_valid_design_examples_are_accepted(self):
        entity = {
            "schemaVersion": "ecosystem-entity-v1", "id": "example-company",
            "entityType": "company", "canonicalName": "Example Company",
            "aliases": [], "roles": ["model_developer"], "lifecycleStatus": "active",
            "assertionStatus": "verified_fact",
            "externalIdentifiers": [{"platform": "official_website", "value": "example.com", "url": "https://example.com/", "ownershipStatus": "official_first_party"}],
            "observedAt": "2026-12-10T00:00:00Z", "evidenceIds": ["evidence-company"]
        }
        evidence = {
            "schemaVersion": "ecosystem-evidence-v1", "evidenceId": "evidence-company",
            "sourceId": "example-source", "url": "https://example.com/announcement",
            "publisher": "Example Company", "title": "Explicit Example Announcement",
            "publishedAt": "2026-12-09T00:00:00Z", "observedAt": "2026-12-10T00:00:00Z",
            "sourceClass": "official_first_party", "contentScope": "full_text",
            "accessStatus": "retrieved", "claimSupport": "The page explicitly names Example Company and Example Partner.",
            "limitations": ["An announcement does not prove adoption or commercial outcomes."]
        }
        relationship = {
            "schemaVersion": "ecosystem-relationship-v1", "id": "example-commercial",
            "category": "commercial", "predicate": "commercial_partner_with",
            "sourceEntityId": "example-company", "targetEntityId": "example-partner",
            "description": "An explicitly described partnership announcement.",
            "directed": False, "validFrom": None, "validTo": None,
            "observedAt": "2026-12-10T00:00:00Z", "evidenceIds": ["evidence-company"],
            "assertionStatus": "verified_fact", "verificationStatus": "verified_direct_evidence",
            "evidenceQuality": {"directness": "explicit_statement", "sourceClass": "official_first_party", "limitations": ["No outcome inference."]}
        }
        event = {
            "schemaVersion": "ecosystem-event-v1", "id": "example-event",
            "eventType": "partnership_announcement", "title": "Explicit Example Announcement",
            "eventTime": {"start": "2026-12-09T00:00:00Z", "end": None, "precision": "date", "semantics": "published_at"},
            "observedAt": "2026-12-10T00:00:00Z", "participantEntityIds": ["example-company", "example-partner"],
            "relatedRelationshipIds": ["example-commercial"], "evidenceIds": ["evidence-company"],
            "assertionStatus": "verified_fact"
        }
        for schema_name, instance in [
            ("entity.schema.json", entity), ("evidence.schema.json", evidence),
            ("relationship.schema.json", relationship), ("event.schema.json", event),
        ]:
            path = SCHEMAS / "valid-example.json"
            path.write_text(json.dumps(instance), encoding="utf-8")
            try:
                with self.subTest(schema=schema_name):
                    valid, details = self.validate(schema_name, path)
                    self.assertTrue(valid, details)
            finally:
                path.unlink(missing_ok=True)

    def test_commercial_relationship_requires_explicit_statement(self):
        path = SCHEMAS / "invalid-commercial-relationship.json"
        path.write_text(json.dumps({
            "schemaVersion": "ecosystem-relationship-v1",
            "id": "example-commercial",
            "category": "commercial",
            "predicate": "commercial_partner_with",
            "sourceEntityId": "example-company",
            "targetEntityId": "example-partner",
            "description": "Insufficient interaction-only example",
            "directed": False,
            "validFrom": None,
            "validTo": None,
            "observedAt": "2026-12-10T00:00:00Z",
            "evidenceIds": ["example-evidence"],
            "assertionStatus": "verified_fact",
            "verificationStatus": "verified_direct_evidence",
            "evidenceQuality": {
                "directness": "contextual_inference",
                "sourceClass": "third_party",
                "limitations": ["Public interaction is not a partnership announcement."]
            }
        }), encoding="utf-8")
        try:
            valid, details = self.validate("relationship.schema.json", path)
            self.assertFalse(valid, details)
        finally:
            path.unlink(missing_ok=True)

    def test_hypothesis_requires_research_note(self):
        path = SCHEMAS / "invalid-event.json"
        path.write_text(json.dumps({
            "schemaVersion": "ecosystem-event-v1",
            "id": "example-hypothesis",
            "eventType": "community_feedback",
            "title": "Hypothesis only",
            "eventTime": {"start": None, "end": None, "precision": "unknown", "semantics": "unknown"},
            "observedAt": "2026-12-10T00:00:00Z",
            "participantEntityIds": [],
            "relatedRelationshipIds": [],
            "evidenceIds": [],
            "assertionStatus": "research_hypothesis"
        }), encoding="utf-8")
        try:
            valid, details = self.validate("event.schema.json", path)
            self.assertFalse(valid, details)
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
