"""Validate and publish a candidate without silently replacing history or latest."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]


def parse_timestamp(value: Any) -> datetime:
    if not isinstance(value, str):
        raise ValueError("Evidence publication time must be a timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Evidence publication time must include a timezone")
    return parsed


def validate_snapshot(snapshot: dict[str, Any], sources: list[dict[str, Any]], *, require_current_registry: bool = True) -> None:
    if snapshot.get("dataMode") != "OBSERVED" or snapshot.get("isRealCollection") is not True:
        raise ValueError("Only an explicitly observed, real collection may be published")
    if not snapshot.get("activeSources") or not snapshot.get("documents"):
        raise ValueError("No active sources or linked documents; preserve the previous snapshot")
    window = snapshot.get("window", {})
    window_start, window_end = parse_timestamp(window.get("start")), parse_timestamp(window.get("end"))
    if window_start >= window_end or snapshot.get("observationDate") != window_end.date().isoformat():
        raise ValueError("Observation date and collection window must agree")
    coverage = snapshot.get("sources", [])
    if snapshot["activeSources"] != sum(item.get("status") == "ok" for item in coverage):
        raise ValueError("Active source count must match actual successful sources")
    if snapshot["integratedSources"] != sum(item.get("enabled") is True for item in coverage):
        raise ValueError("Enabled integration count must match the source registry")
    for region in ("cn", "global"):
        if region not in snapshot.get("regions", {}):
            raise ValueError(f"Missing regional structure: {region}")
        topic_document_ids = set()
        for keyword in snapshot["regions"][region]["keywords"]:
            if keyword.get("demo") is not False or keyword["documentCount"] != len(keyword["evidence"]):
                raise ValueError("Observed keyword counts and evidence must agree")
            if len({item["id"] for item in keyword["evidence"]}) != len(keyword["evidence"]):
                raise ValueError("Keyword evidence must contain unique document IDs")
            if keyword["sourceCount"] != len({item["sourceId"] for item in keyword["evidence"]}):
                raise ValueError("Observed keyword source count is inconsistent")
            if sum(keyword["distribution"].values()) != keyword["documentCount"]:
                raise ValueError("Observed keyword distribution is inconsistent")
            topic_document_ids.update(item["id"] for item in keyword["evidence"])
            for item in keyword["evidence"]:
                published_at = parse_timestamp(item.get("publishedAt"))
                if not item.get("url", "").startswith("https://") or not window_start <= published_at <= window_end:
                    raise ValueError("Evidence must have an HTTPS URL and an in-window publication timestamp")
        if snapshot["regions"][region]["documents"] != len(topic_document_ids):
            raise ValueError("Regional document count must equal unique entity/topic evidence")
    for source in coverage:
        if require_current_registry and source.get("enabled") is (source.get("status") == "not_integrated"):
            raise ValueError("Disabled sources must be marked not_integrated")
        configured = next((item for item in sources if item["id"] == source["id"]), None)
        if configured and (source["sourceType"] != configured["source_type"] or source["region"] != configured["discourse_region"]):
            raise ValueError("Source classification cannot change inside an immutable historical snapshot")
    source_ids = {source["id"] for source in coverage}
    configured_ids = {source["id"] for source in sources}
    if require_current_registry and source_ids != configured_ids:
        raise ValueError("Source coverage must account for every configured source")
    if not source_ids.issubset(configured_ids):
        raise ValueError("Historical sources must remain in the source registry")
    ledger_ids: set[str] = set()
    for document in snapshot["documents"]:
        required = {"id", "title", "sourceId", "source", "sourceType", "publishedAt", "url", "entities", "demo"}
        if not required.issubset(document) or not document["entities"]:
            raise ValueError("Published evidence requires complete source, entity and timestamp fields")
        if document["sourceId"] not in source_ids or document["sourceType"] not in {"social", "media", "official", "community"}:
            raise ValueError("Published evidence must reference a declared source and source type")
        if document.get("id") in ledger_ids:
            raise ValueError("Published evidence ledger contains duplicate IDs")
        ledger_ids.add(document["id"])
        published_at = parse_timestamp(document.get("publishedAt"))
        if document.get("demo") is not False or not document.get("url", "").startswith("https://"):
            raise ValueError("Unverified or illustrative evidence cannot enter an observed snapshot")
        if not window_start <= published_at <= window_end:
            raise ValueError("Ledger evidence falls outside the declared collection window")
    review_documents = snapshot.get("reviewDocuments")
    if review_documents is not None:
        if len(review_documents) != snapshot.get("verifiedDocuments"):
            raise ValueError("The complete review ledger must account for every entity-matched document")
        review_ids = set()
        for document in review_documents:
            if document["id"] in review_ids:
                raise ValueError("Review ledger contains duplicate document IDs")
            review_ids.add(document["id"])
            published_at = parse_timestamp(document.get("publishedAt"))
            if not document.get("url", "").startswith("https://") or not window_start <= published_at <= window_end:
                raise ValueError("Review evidence must have an HTTPS URL and in-window timestamp")
            if not document.get("entities") or document.get("reviewStatus") != "rules_applied_not_human_reviewed":
                raise ValueError("Rules output must not be mislabeled as human-reviewed evidence")
        if not ledger_ids.issubset(review_ids):
            raise ValueError("Published evidence must be present in the complete review ledger")
        expected = {"cn": 0, "global": 0}
        for document in review_documents:
            if document.get("region") not in expected:
                raise ValueError("Review evidence has an unknown source region")
            if document.get("topics"):
                expected[document["region"]] += 1
        for region, count in expected.items():
            if snapshot["regions"][region]["documents"] != count:
                raise ValueError("Regional entity/topic counts must agree with the complete review ledger")


def write_atomic(path: Path, content: str) -> None:
    temporary = path.parent / f".{path.name}.tmp"
    temporary.write_text(content, encoding="utf-8")
    os.replace(temporary, path)


def assert_published_snapshot_current(destination: Path, latest_path: Path) -> Path:
    """Verify an existing dated snapshot and latest without rewriting either file."""
    manifest_path = destination / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("latest") != f"{manifest.get('observationDate', '')}.json":
        raise ValueError("Manifest latest and observation date are inconsistent")
    dated = (destination / manifest["latest"]).resolve()
    if destination.resolve() not in dated.parents:
        raise ValueError("Manifest must reference a dated file inside the snapshot directory")
    serialized = dated.read_text(encoding="utf-8")
    snapshot = json.loads(serialized)
    if snapshot.get("observationDate") != manifest["observationDate"]:
        raise ValueError("Dated snapshot and manifest observation dates differ")
    if hashlib.sha256(serialized.encode()).hexdigest() != manifest.get("sha256"):
        raise ValueError("Dated snapshot does not match its published manifest digest")
    if latest_path.read_text(encoding="utf-8") != serialized:
        raise ValueError("Latest JSON differs from the immutable dated snapshot")
    sources = json.loads((ROOT / "data" / "dictionaries" / "sources.json").read_text(encoding="utf-8"))
    validate_snapshot(snapshot, sources, require_current_registry=False)
    return dated


def build_history_index(destination: Path, latest_path: Path) -> dict[str, Any]:
    """Index immutable observations only; never expose review candidates as history."""
    manifest = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    assert_published_snapshot_current(destination, latest_path)
    records = []
    for path in destination.glob("*.json"):
        if path.name in {"manifest.json", "latest.json"}:
            continue
        try:
            parsed_date = datetime.strptime(path.stem, "%Y-%m-%d").date()
        except ValueError as exc:
            raise ValueError("Snapshot filenames must be UTC observation dates") from exc
        if path.stem != str(parsed_date):
            raise ValueError("Snapshot filenames must be UTC observation dates")
        serialized = path.read_text(encoding="utf-8")
        snapshot = json.loads(serialized)
        sources = json.loads((ROOT / "data" / "dictionaries" / "sources.json").read_text(encoding="utf-8"))
        validate_snapshot(snapshot, sources, require_current_registry=False)
        if snapshot.get("observationDate") != path.stem or snapshot.get("dataMode") != "OBSERVED" or snapshot.get("isRealCollection") is not True:
            raise ValueError("History index accepts only matching real observations")
        records.append({
            "observationDate": path.stem,
            "lastSuccessfulUpdate": snapshot["lastSuccessfulUpdate"],
            "entityMatchedDocuments": snapshot["verifiedDocuments"],
            "entityAndTopicDocuments": {region: snapshot["regions"][region]["documents"] for region in ("cn", "global")},
            "activeSources": snapshot["activeSources"],
            "comparisonStatus": snapshot.get("comparison", {}).get("status", "insufficient_data"),
            "sha256": hashlib.sha256(serialized.encode()).hexdigest(),
            "url": f"/api/v1/snapshots/{path.stem}",
        })
    records.sort(key=lambda item: item["observationDate"], reverse=True)
    latest = next(item for item in records if item["observationDate"] == manifest["observationDate"])
    if latest["sha256"] != manifest["sha256"]:
        raise ValueError("History index digest differs from the published manifest")
    return {
        "schemaVersion": "1.0",
        "dataMode": "OBSERVED",
        "scope": "Formally published immutable snapshots only; review candidates are excluded.",
        "trendStatus": "insufficient_data" if len(records) < 2 else "multiple_observations_available",
        "trendNote": "Two dates alone do not establish a trend. Differences must account for source and window changes.",
        "latestObservationDate": manifest["observationDate"],
        "snapshots": records,
    }


def write_history_index(destination: Path, history_path: Path, latest_path: Path) -> dict[str, Any]:
    index = build_history_index(destination, latest_path)
    history_path.parent.mkdir(parents=True, exist_ok=True)
    archive = history_path.parent / "snapshots"
    archive.mkdir(parents=True, exist_ok=True)
    for item in index["snapshots"]:
        source = destination / f"{item['observationDate']}.json"
        copy = archive / source.name
        if copy.exists() and copy.read_bytes() != source.read_bytes():
            raise ValueError(f"Public immutable snapshot differs from history: {copy}")
    if history_path.exists():
        previous = json.loads(history_path.read_text(encoding="utf-8"))
        retained = previous.get("snapshots")
        if not isinstance(retained, list):
            raise ValueError("Published history index is malformed")
        current_by_date = {item["observationDate"]: item for item in index["snapshots"]}
        retained_dates = [item.get("observationDate") for item in retained if isinstance(item, dict)]
        if len(retained_dates) != len(retained) or len(retained_dates) != len(set(retained_dates)):
            raise ValueError("Published history contains invalid or duplicate observation dates")
        for item in retained:
            if current_by_date.get(item["observationDate"]) != item:
                raise ValueError("Refusing to remove or modify an immutable public history entry")
    for item in index["snapshots"]:
        source = destination / f"{item['observationDate']}.json"
        copy = archive / source.name
        if not copy.exists():
            write_atomic(copy, source.read_text(encoding="utf-8"))
    write_atomic(history_path, json.dumps(index, ensure_ascii=False, indent=2) + "\n")
    return index


def assert_public_copies(destination: Path, latest_path: Path, history_path: Path) -> None:
    """Read-only check that public history and dated copies match immutable source history."""
    index = build_history_index(destination, latest_path)
    if json.loads(history_path.read_text(encoding="utf-8")) != index:
        raise ValueError("Public history index differs from immutable source history")
    for item in index["snapshots"]:
        copy = history_path.parent / "snapshots" / f"{item['observationDate']}.json"
        if hashlib.sha256(copy.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError("Public snapshot copy differs from its immutable digest")
    latest = history_path.parent / "latest.json"
    if latest.read_bytes() != latest_path.read_bytes():
        raise ValueError("Public and published latest snapshots differ")


def publish_snapshot(snapshot: dict[str, Any], destination: Path, *, latest_path: Path,
                     history_path: Path | None = None) -> Path:
    """Write a dated history file once; latest must be explicitly supplied."""
    sources = json.loads((ROOT / "data" / "dictionaries" / "sources.json").read_text(encoding="utf-8"))
    validate_snapshot(snapshot, sources)
    if not latest_path.is_absolute():
        raise ValueError("Latest output must be an explicitly resolved absolute path")
    if latest_path.exists():
        previous = json.loads(latest_path.read_text(encoding="utf-8"))
        if previous.get("observationDate", "") > snapshot["observationDate"]:
            raise ValueError("Refusing to replace latest with an older observation")
    destination.mkdir(parents=True, exist_ok=True)
    dated = destination / f"{snapshot['observationDate']}.json"
    if dated.exists():
        raise FileExistsError(f"Immutable snapshot already exists: {dated}")
    serialized = json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n"
    write_atomic(dated, serialized)
    latest_path.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(latest_path, serialized)
    digest = hashlib.sha256(serialized.encode()).hexdigest()
    write_atomic(destination / "manifest.json", json.dumps({"latest": dated.name, "sha256": digest, "observationDate": snapshot["observationDate"]}, indent=2) + "\n")
    if history_path is not None:
        write_history_index(destination, history_path, latest_path)
        public_latest = history_path.parent / "latest.json"
        if public_latest != latest_path:
            write_atomic(public_latest, serialized)
        assert_public_copies(destination, latest_path, history_path)
    return dated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?", help="Unpublished candidate JSON")
    parser.add_argument("--verify-existing", action="store_true", help="Read-only verification of the manifest, dated history and latest")
    parser.add_argument("--history-index", type=Path, default=ROOT / "public" / "data" / "history.json", help="Published-history index written only after a successful new publication")
    args = parser.parse_args()
    if args.verify_existing == (args.candidate is not None):
        parser.error("Provide exactly one candidate path or --verify-existing")
    if args.verify_existing:
        path = assert_published_snapshot_current(ROOT / "data" / "snapshots", ROOT / "public" / "data" / "latest.json")
        if (ROOT / "public" / "data" / "history.json").exists():
            assert_public_copies(ROOT / "data" / "snapshots", ROOT / "public" / "data" / "latest.json", ROOT / "public" / "data" / "history.json")
        print(json.dumps({"verified_existing": str(path.relative_to(ROOT)), "history_rewritten": False}))
        return
    snapshot = json.loads(args.candidate.read_text(encoding="utf-8"))
    path = publish_snapshot(snapshot, ROOT / "data" / "snapshots", latest_path=ROOT / "public" / "data" / "latest.json", history_path=args.history_index)
    print(json.dumps({"published": str(path.relative_to(ROOT)), "documents": snapshot["verifiedDocuments"], "active_sources": snapshot["activeSources"]}))


if __name__ == "__main__":
    main()
