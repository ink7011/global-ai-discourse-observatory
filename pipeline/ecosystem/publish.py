"""Validate and derive a bounded ecosystem research slice without a network or scheduler."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import subprocess
from collections import Counter
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = ROOT / "data" / "ecosystem" / "r1-three-sample" / "collection.json"
DEFAULT_DESTINATION = ROOT / "public" / "data" / "ecosystem"
SCHEMAS = ROOT / "research" / "ecosystem" / "schemas"
INVENTORIES = [
    ROOT / "research" / "ecosystem" / "SOURCE_INVENTORY.json",
    ROOT / "research" / "ecosystem" / "SOURCE_INVENTORY_CN_PART1.json",
    ROOT / "research" / "ecosystem" / "SOURCE_INVENTORY_CN_PART2.json",
]
EXPECTED_COMPANIES = {"openai", "alibaba_qwen", "deepseek"}
ALLOWED_SLICE_SOURCES = {
    "openai_developers", "openai_github",
    "qwen_research", "qwen_github",
    "deepseek_news", "deepseek_huggingface",
}
ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]*$")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def serialize(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def parse_datetime(value: Any) -> datetime:
    if not isinstance(value, str):
        raise ValueError("A timestamp must be a string")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("A timestamp must include a timezone")
    return parsed.astimezone(timezone.utc)


def observation_day(value: Any) -> str:
    return parse_datetime(value).date().isoformat()


def validate_schema_file(source: Path) -> None:
    """Compile referenced schemas and validate exactly the supplied slice."""
    validator = ROOT / "node_modules" / "ajv"
    if not (validator / "package.json").is_file():
        raise ValueError("Ajv 6 is required for offline schema validation")
    schema_paths = sorted(SCHEMAS.glob("*.schema.json"))
    program = """
const fs = require('fs');
const Ajv = require(process.argv[1]);
const ajv = new Ajv({allErrors: true, strict: false, schemaId: 'auto'});
for (const file of process.argv.slice(2, -2)) {
  const schema = JSON.parse(fs.readFileSync(file, 'utf8'));
  ajv.addSchema(schema, schema.$id);
}
const schemaFile = process.argv[process.argv.length - 2];
const dataFile = process.argv[process.argv.length - 1];
const schema = JSON.parse(fs.readFileSync(schemaFile, 'utf8'));
const data = JSON.parse(fs.readFileSync(dataFile, 'utf8'));
const valid = ajv.validate(schema, data);
process.stdout.write(JSON.stringify({valid, errors: ajv.errors || []}));
process.exit(valid ? 0 : 2);
"""
    result = subprocess.run(
        ["node", "-e", program, str(validator), *[str(p) for p in schema_paths], str(SCHEMAS / "slice.schema.json"), str(source)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise ValueError(f"Schema validation failed: {result.stdout or result.stderr}")


def unique_index(rows: list[dict[str, Any]], key: str, label: str) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for row in rows:
        identifier = row.get(key)
        if not isinstance(identifier, str) or not ID_PATTERN.fullmatch(identifier):
            raise ValueError(f"Invalid {label} ID: {identifier!r}")
        if identifier in index:
            raise ValueError(f"Duplicate {label} ID: {identifier}")
        index[identifier] = row
    return index


def require_evidence(row: dict[str, Any], evidence: dict[str, dict[str, Any]], label: str) -> None:
    if row.get("assertionStatus") != "verified_fact":
        if not row.get("researchNote"):
            raise ValueError(f"Non-factual {label} requires a research note")
        return
    ids = row.get("evidenceIds")
    if not ids:
        raise ValueError(f"Verified {label} requires direct evidence")
    for evidence_id in ids:
        if evidence_id not in evidence:
            raise ValueError(f"{label} references missing evidence: {evidence_id}")
        record = evidence[evidence_id]
        if record.get("accessStatus") not in {"retrieved", "metadata_only"}:
            raise ValueError(f"Verified {label} cannot use unavailable evidence: {evidence_id}")
        access = record.get("access", {})
        if access.get("httpStatus") != 200 or not re.fullmatch(r"passed_(?!.*(?:homepage_fallback|unrelated|error_page|wrong_))[a-z0-9_]+", access.get("semanticCheck", "")):
            raise ValueError(f"Verified {label} requires successful HTTP and semantic checks: {evidence_id}")
        if not re.fullmatch(r"[a-f0-9]{64}", record.get("contentSha256", "")):
            raise ValueError(f"Evidence requires a retained response hash: {evidence_id}")
        final_url = access.get("finalUrl", "")
        is_platform_api = (
            record["sourceId"].endswith("_github") and final_url.startswith("https://api.github.com/repos/")
        ) or (
            record["sourceId"].endswith("_huggingface") and final_url.startswith("https://huggingface.co/api/models/")
        )
        if is_platform_api:
            if not access["contentType"].lower().startswith("application/json"):
                raise ValueError(f"Platform API evidence must be JSON: {evidence_id}")
            if record["sourceId"].endswith("_huggingface"):
                prefix = "https://huggingface.co/api/models/"
                expected_url = "https://huggingface.co/" + final_url[len(prefix):].rstrip("/")
                if record["url"] != expected_url:
                    raise ValueError(f"Model API response and public repository locator disagree: {evidence_id}")
            else:
                prefix = "https://api.github.com/repos/"
                expected_url = "https://github.com/" + final_url[len(prefix):]
                if record["url"].lower() != expected_url.lower().rstrip("/"):
                    raise ValueError(f"Repository API response and public repository locator disagree: {evidence_id}")
        elif record["url"] != final_url:
            raise ValueError(f"Evidence URL must be the actual final URL: {evidence_id}")


def validate_date_only_event(event: dict[str, Any], evidence: dict[str, dict[str, Any]]) -> None:
    event_time = event["eventTime"]
    if event_time["precision"] == "unknown":
        if event_time["semantics"] != "unknown" or event_time["start"] is not None or event_time["end"] is not None:
            raise ValueError("Unknown event time must use unknown semantics and null endpoints")
        return
    start = parse_datetime(event_time["start"])
    if event_time["end"] is not None and start > parse_datetime(event_time["end"]):
        raise ValueError("Event start cannot follow its end")
    if event_time["precision"] == "date":
        start_day = start.date()
        end = parse_datetime(event_time["end"])
        if start.time() != time(0, 0) or end.time() != time(23, 59, 59) or start_day != end.date():
            raise ValueError("Date-only events must span exactly one UTC calendar date")
        if event_time["semantics"] == "published_at":
            matching_dates = {
                observation_day(item["publishedAt"])
                for item in evidence.values()
                if item.get("publishedAt") is not None
            }
            if start_day.isoformat() not in matching_dates:
                raise ValueError("A date-only release must agree with its displayed source date")


def validate_slice(data: dict[str, Any], source: Path = DEFAULT_SOURCE) -> None:
    validate_schema_file(source)
    if data.get("schemaVersion") != "ecosystem-slice-v1" or data.get("researchStage") != "R1_BOUNDED_EVIDENCE_SLICE":
        raise ValueError("Only the declared bounded R1 slice can enter this publisher")
    if set(data.get("companyIds", [])) != EXPECTED_COMPANIES:
        raise ValueError("R1 must account for exactly the three approved samples")
    if data.get("collection", {}).get("isProductionCollection") is not False:
        raise ValueError("This manual slice cannot claim production collection")
    if data["collection"].get("isAutomatedSchedule") is not False or data["collection"].get("credentialsUsed") is not False:
        raise ValueError("The bounded slice cannot claim automation or credentialed access")
    try:
        date.fromisoformat(data["observationDate"])
    except (ValueError, TypeError) as exc:
        raise ValueError("Observation date must be an ISO date") from exc
    entities = unique_index(data["entities"], "id", "entity")
    relationships = unique_index(data["relationships"], "id", "relationship")
    events = unique_index(data["events"], "id", "event")
    evidence = unique_index(data["evidence"], "evidenceId", "evidence")
    source_registry = {
        item["sourceId"]: item
        for path in INVENTORIES
        for item in load_json(path)["sources"]
    }
    for company_id in EXPECTED_COMPANIES:
        company = entities.get(company_id)
        if not company or company["entityType"] != "company" or company.get("assertionStatus") != "verified_fact":
            raise ValueError(f"Missing verified company entity: {company_id}")
    for record in evidence.values():
        source_id = record.get("sourceId")
        if source_id not in source_registry:
            raise ValueError(f"Evidence references unregistered source: {source_id}")
        if source_registry[source_id].get("verificationStatus") == "unconfirmed":
            raise ValueError(f"Unconfirmed sources cannot support this slice: {source_id}")
        if source_id not in ALLOWED_SLICE_SOURCES:
            raise ValueError(f"Source is not approved for this bounded slice: {source_id}")
        if observation_day(record["observedAt"]) != data["observationDate"]:
            raise ValueError("Evidence observation time must agree with the observation date")
    for label, rows in (("entity", entities.values()), ("relationship", relationships.values()), ("event", events.values())):
        for row in rows:
            require_evidence(row, evidence, label)
            if observation_day(row["observedAt"]) != data["observationDate"]:
                raise ValueError(f"{label} observation date must agree with the slice")
    for relationship in relationships.values():
        if relationship["sourceEntityId"] not in entities or relationship["targetEntityId"] not in entities:
            raise ValueError(f"Relationship has an unresolved entity reference: {relationship['id']}")
        if relationship["sourceEntityId"] == relationship["targetEntityId"]:
            raise ValueError("Self-referential relationships are not accepted in this slice")
        if relationship["assertionStatus"] == "verified_fact":
            if relationship["verificationStatus"] not in {"verified_direct_evidence", "corroborated_report"}:
                raise ValueError("A verified relationship requires direct or corroborated evidence")
            if relationship["evidenceQuality"]["directness"] not in {"explicit_statement", "structured_public_record"}:
                raise ValueError("An inferred relationship cannot be published as verified fact")
        if relationship["category"] == "commercial" and relationship["evidenceQuality"]["directness"] != "explicit_statement":
            raise ValueError("Commercial relationships require an explicit statement")
    for event in events.values():
        if any(item not in entities for item in event["participantEntityIds"]):
            raise ValueError(f"Event has an unresolved participant: {event['id']}")
        if any(item not in relationships for item in event["relatedRelationshipIds"]):
            raise ValueError(f"Event has an unresolved relationship: {event['id']}")
        validate_date_only_event(event, {key: evidence[key] for key in event.get("evidenceIds", [])})
    for company_id in EXPECTED_COMPANIES:
        relevant = [
            event for event in events.values()
            if event["eventType"] == "model_release" and company_id in event["participantEntityIds"]
        ]
        if not relevant:
            raise ValueError(f"Each sample requires a direct model-release event: {company_id}")
        for event in relevant:
            model_participants = [
                item for item in event["participantEntityIds"]
                if entities[item]["entityType"] in {"model_version", "model_family"}
            ]
            if not model_participants:
                raise ValueError(f"A model-release event must name its model: {event['id']}")
        maintenance = [
            relationship for relationship in relationships.values()
            if relationship["sourceEntityId"] == company_id
            and relationship["predicate"] == "maintains_project"
            and relationship["assertionStatus"] == "verified_fact"
        ]
        if not maintenance:
            raise ValueError(f"Each sample requires an explicit public-project maintenance relationship: {company_id}")
        for relationship in maintenance:
            if entities[relationship["targetEntityId"]]["entityType"] != "open_source_project":
                raise ValueError(f"A maintenance relationship must target a public project: {relationship['id']}")


def public_evidence(record: dict[str, Any]) -> dict[str, Any]:
    item = copy.deepcopy(record)
    access = item.pop("access")
    item["accessStatusDetail"] = {
        "requestedUrl": access["requestedUrl"],
        "finalUrl": access["finalUrl"],
        "httpStatus": access["httpStatus"],
        "contentType": access["contentType"],
        "semanticCheck": access["semanticCheck"],
        "observedBodyBytes": access["observedBodyBytes"],
        "hashScope": access["hashScope"],
        "urlIsEvidenceLocator": True,
        "persistentArchive": False,
    }
    return item


def derive_public_snapshot(data: dict[str, Any]) -> dict[str, Any]:
    """A read-only projection, never a ranking or a complete company profile."""
    public = copy.deepcopy(data)
    public["evidence"] = [public_evidence(record) for record in data["evidence"]]
    public["entities"] = [item for item in data["entities"] if item["assertionStatus"] == "verified_fact"]
    public["events"] = [item for item in data["events"] if item["assertionStatus"] == "verified_fact"]
    public["relationships"] = [item for item in data["relationships"] if item["assertionStatus"] == "verified_fact"]
    public["staticRead"] = {
        "schemaVersion": "ecosystem-public-slice-v1",
        "dataMode": "BOUNDED_PUBLIC_EVIDENCE",
        "isCompleteKnowledgeGraph": False,
        "isProductionCollection": False,
        "isAutomatedSchedule": False,
        "trendStatus": "insufficient_data",
        "comparisonStatus": "not_applicable_no_company_ranking",
        "unknownTimeEvents": [event["id"] for event in data["events"] if event["eventTime"]["precision"] == "unknown"],
        "coverage": {
            "companyCount": len(data["companyIds"]),
            "entityCount": len(public["entities"]),
            "relationshipCount": len(public["relationships"]),
            "eventCount": len(public["events"]),
            "evidenceCount": len(data["evidence"]),
            "entityTypes": dict(sorted(Counter(item["entityType"] for item in public["entities"]).items())),
            "verifiedRelationshipCount": len(public["relationships"]),
            "note": "Counts describe this bounded slice only; no adoption, ecosystem strength or trend is inferred.",
        },
    }
    return public


def write_atomic(path: Path, content: str) -> None:
    temporary = path.parent / f".{path.name}.tmp"
    temporary.write_text(content, encoding="utf-8")
    os.replace(temporary, path)


def verify_existing(destination: Path = DEFAULT_DESTINATION) -> dict[str, Any]:
    manifest_path = destination / "manifest.json"
    latest_path = destination / "latest.json"
    if not manifest_path.is_file() or not latest_path.is_file():
        raise ValueError("No complete ecosystem static snapshot is available")
    manifest = load_json(manifest_path)
    filename = manifest.get("latest")
    if not isinstance(filename, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", filename):
        raise ValueError("Manifest latest must be an immutable dated JSON file")
    dated_path = (destination / "snapshots" / filename).resolve()
    snapshot_root = (destination / "snapshots").resolve()
    if snapshot_root not in dated_path.parents or not dated_path.is_file():
        raise ValueError("Manifest points outside the snapshot directory")
    raw = dated_path.read_text(encoding="utf-8")
    if hashlib.sha256(raw.encode("utf-8")).hexdigest() != manifest.get("sha256"):
        raise ValueError("Dated ecosystem snapshot does not match the manifest digest")
    if latest_path.read_text(encoding="utf-8") != raw:
        raise ValueError("Latest differs from the immutable dated ecosystem snapshot")
    data = json.loads(raw)
    if data.get("observationDate") != manifest.get("observationDate") or data.get("sliceId") != manifest.get("sliceId"):
        raise ValueError("Manifest identity does not match the dated snapshot")
    return data


def publish(source: Path, destination: Path, *, validate_only: bool, verify_existing_only: bool) -> dict[str, Any]:
    if verify_existing_only:
        if validate_only:
            raise ValueError("Choose either validate-only or verify-existing, not both")
        result = verify_existing(destination)
        return {"status": "verified_existing", "sliceId": result["sliceId"], "observationDate": result["observationDate"]}
    data = load_json(source)
    validate_slice(data, source)
    public = derive_public_snapshot(data)
    serialized = serialize(public)
    if validate_only:
        return {"status": "validated_only_no_files_written", **public["staticRead"]["coverage"]}
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    filename = f"{data['observationDate']}.json"
    dated_path = destination / "snapshots" / filename
    latest_path = destination / "latest.json"
    manifest_path = destination / "manifest.json"
    if dated_path.exists() and dated_path.read_text(encoding="utf-8") != serialized:
        raise ValueError("A different same-date snapshot already exists; issue a dated correction instead")
    if latest_path.exists() or manifest_path.exists():
        current = verify_existing(destination)
        if current["observationDate"] > data["observationDate"]:
            raise ValueError("An older research snapshot cannot replace a newer latest")
        if current["observationDate"] == data["observationDate"] and current != public:
            raise ValueError("Latest already contains a different same-date research snapshot")
    destination.mkdir(parents=True, exist_ok=True)
    dated_path.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(dated_path, serialized)
    manifest = {
        "schemaVersion": "ecosystem-static-manifest-v1",
        "sliceId": data["sliceId"],
        "observationDate": data["observationDate"],
        "latest": filename,
        "sha256": digest,
        "dataMode": "BOUNDED_PUBLIC_EVIDENCE",
        "isProductionCollection": False,
        "isAutomatedSchedule": False,
        "persistentWebArchive": False,
    }
    write_atomic(manifest_path, serialize(manifest))
    write_atomic(latest_path, serialized)
    checked = verify_existing(destination)
    return {"status": "published_local_static_snapshot", "sliceId": checked["sliceId"], "observationDate": checked["observationDate"], "sha256": digest, **checked["staticRead"]["coverage"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--destination", type=Path, default=DEFAULT_DESTINATION)
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--verify-existing", action="store_true")
    args = parser.parse_args()
    result = publish(args.source, args.destination, validate_only=args.validate_only, verify_existing_only=args.verify_existing)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
