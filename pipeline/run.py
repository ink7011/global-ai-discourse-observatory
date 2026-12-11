"""Run public collectors into a candidate snapshot; no automatic publication."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.collectors.public_sources import collect_source, public_summary
from pipeline.processing.analyze import aggregate, evidence, match_document
from pipeline.processing.normalize import deduplicate


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def build_snapshot(*, documents: list[dict[str, Any]], sources: list[dict[str, Any]],
                   entities: list[dict[str, Any]], dictionary: dict[str, Any],
                   window_start: datetime, window_end: datetime,
                   source_results: list[dict[str, Any]]) -> dict[str, Any]:
    regional = aggregate(documents, entities, dictionary)
    coverage = []
    for source in sources:
        result = next(item for item in source_results if item["source_id"] == source["id"])
        matched = [doc for doc in documents if doc["source_id"] == source["id"]]
        coverage.append({
            "id": source["id"], "name": source["name"], "sourceType": source["source_type"],
            "region": source["discourse_region"], "status": result["status"],
            "enabled": bool(source.get("enabled")), "integrated": bool(source.get("enabled")),
            "documentCount": len(matched),
            "lastSuccessfulCollection": collected_at_for(source_results, source["id"]) if result["status"] == "ok" else None,
            "url": source.get("policy_url"), "notes": source.get("notes", ""),
            "error": result.get("error"),
            "metadataWarning": result.get("metadataWarning"),
        })
    comparable = all(regional[region]["comparisonStatus"] == "available" for region in ("cn", "global"))
    latest_articles = sorted(documents, key=lambda item: (item["published_at"], item["id"]), reverse=True)[:60]
    return {
        "schemaVersion": "1.0", "version": "phase-5-observed",
        "dataMode": "OBSERVED", "isRealCollection": True,
        "observationDate": window_end.date().isoformat(),
        "lastSuccessfulUpdate": window_end.isoformat().replace("+00:00", "Z"),
        "activeSources": sum(source["status"] == "ok" for source in coverage),
        "integratedSources": sum(source["integrated"] and source["enabled"] for source in coverage),
        "verifiedDocuments": len(documents),
        "window": {"start": window_start.isoformat().replace("+00:00", "Z"), "end": window_end.isoformat().replace("+00:00", "Z"), "timezone": "UTC", "days": (window_end - window_start).days},
        "scope": {"cnTeams": 10, "globalTeams": 13, "regions": "Source discourse community: CN sources vs global sources. A global discussion of a Chinese team remains global discourse."},
        "comparison": {"status": "available" if comparable else "insufficient_data",         "reason": None if comparable else "At least one regional sample contains fewer than 10 matched documents, or lacks both media and community sources. Descriptive topic counts remain available.",},
        "regions": regional, "sources": coverage,
        "documents": [evidence(doc) for doc in latest_articles],
        "reviewDocuments": [
            {
                "id": doc["id"], "title": doc["title"], "url": doc["url"],
                "sourceId": doc["source_id"], "source": doc["source_name"],
                "sourceType": doc["source_type"], "publishedAt": doc["published_at"],
                "region": doc["discourse_region"], "textScope": doc["text_scope"],
                "publicSummary": public_summary(doc),
                "entities": doc["entity_ids"], "topics": doc["keyword_ids"],
                "entityMatches": doc["entity_matches"],
                "keywordMatches": doc["keyword_matches"],
                "reviewStatus": doc["review_status"],
            }
            for doc in sorted(documents, key=lambda item: item["id"])
        ],
        "methodology": {"matching": dictionary.get("matchingRuleVersion", "deterministic_rules_v1"), "textScope": "title_and_public_summary_when_available", "deduplication": ["canonical_url", "sha256_title_and_public_summary"], "sentiment": False, "llmUsed": False, "reviewDocumentsScope": "Collected title and bounded supplied public summary only. Never a full article or a substitute for independent human review."},
    }


def collected_at_for(results: list[dict[str, Any]], source_id: str) -> str:
    return next(result["collected_at"] for result in results if result["source_id"] == source_id)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=30, help="UTC lookback window; 30 for initial sparse-source sample")
    parser.add_argument("--fixtures", type=Path, help="Offline fixture directory; performs no network requests")
    parser.add_argument("--output", type=Path, help="Candidate JSON path, outside published data by default")
    parser.add_argument("--dry-run", action="store_true", help="Analyze and print results without writing candidates")
    parser.add_argument("--validate-only", action="store_true", help="Validate the candidate and report eligibility without writing a dated snapshot or latest")
    parser.add_argument("--replace-candidate", action="store_true", help="Re-run today's unpublished candidate; never affects immutable history")
    args = parser.parse_args()
    if args.dry_run and args.validate_only:
        parser.error("Choose either --dry-run or --validate-only")
    if args.days < 1 or args.days > 365:
        parser.error("--days must be between 1 and 365")
    sources = read_json(ROOT / "data" / "dictionaries" / "sources.json")
    entities = read_json(ROOT / "data" / "dictionaries" / "entities.json")
    dictionary = read_json(ROOT / "data" / "dictionaries" / "aliases.json")
    collected_at = utc_now()
    window_end = collected_at
    window_start = window_end - timedelta(days=args.days)
    results, raw_documents = [], []
    for source in sources:
        if args.fixtures:
            fixture = args.fixtures / f"{source['id']}.json"
            result = read_json(fixture) if fixture.exists() else {"source_id": source["id"], "source_name": source["name"], "source_type": source["source_type"], "status": "not_integrated", "documents": [], "collected_at": collected_at.isoformat()}
        else:
            result = collect_source(source, window_start=window_start.isoformat(), window_end=window_end.isoformat(), collected_at=collected_at.isoformat(), entities=entities)
        results.append(result)
        raw_documents.extend(result.get("documents", []))
    unique, duplicate_counts = deduplicate(raw_documents)
    documents = []
    for document in unique:
        matches = match_document(document, entities, dictionary)
        if matches["entity_ids"]:
            documents.append({**document, **matches})
    snapshot = build_snapshot(documents=documents, sources=sources, entities=entities, dictionary=dictionary, window_start=window_start, window_end=window_end, source_results=results)
    snapshot["collection"] = {"rawDocuments": len(raw_documents), "uniqueDocuments": len(unique), "matchedDocuments": len(documents), **duplicate_counts, "sourceResults": [{key: value for key, value in result.items() if key != "documents"} for result in results]}
    if args.validate_only:
        from pipeline.storage.publish import validate_snapshot
        validate_snapshot(snapshot, sources)
    output = args.output or ROOT / "data" / "candidates" / f"{snapshot['observationDate']}.json"
    if not args.dry_run and not args.validate_only:
        if output.parent == ROOT / "data" / "candidates" and (ROOT / "data" / "snapshots" / f"{snapshot['observationDate']}.json").exists():
            raise FileExistsError("Today's immutable snapshot exists; use an explicit review output outside the default candidate path")
        if output.exists() and not args.replace_candidate:
            raise FileExistsError(f"Candidate already exists: {output}; inspect or use --replace-candidate for an unpublished retry")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        candidate_path = str(output.relative_to(ROOT))
    except ValueError:
        candidate_path = str(output)
    print(json.dumps({"mode": snapshot["dataMode"], "validation": "passed" if args.validate_only else "not_run", "documents": len(documents), "regions": {region: data["documents"] for region, data in snapshot["regions"].items()}, "sources": {source["id"]: source["status"] for source in snapshot["sources"]}, "comparison": snapshot["comparison"]["status"], "candidate": None if args.dry_run or args.validate_only else candidate_path}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
