"""Create a versioned review sample and two independent human annotation templates."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

SAMPLE_FIELDS = [
    "sampleId", "id", "region", "sourceId", "sourceType", "publishedAt", "url",
    "textScope", "title", "publicSummary", "entities", "topics",
    "entityMatches", "topicMatches",
]
ANNOTATION_FIELDS = [
    "sampleId", "id", "reviewerId", "reviewedAt", "scopeConfirmed",
    "fullTextReviewed", "entityDecision", "entityCorrection",
    "topicDecision", "topicCorrection", "reviewerNote",
]


def sample_documents(
    snapshot: dict, per_source: int = 5, per_term: int = 3, per_entity: int = 3
) -> list[dict]:
    """Coverage-first deterministic sample; not a statistically representative sample."""
    topic_evidence: dict[str, dict] = {}
    for region in snapshot["regions"].values():
        for keyword in region["keywords"]:
            for item in keyword["evidence"]:
                topic_evidence.setdefault(
                    item["id"],
                    {**item, "region": region["region"], "topics": []},
                )["topics"].append(keyword["id"])
    review_documents = {
        item["id"]: {
            **item,
            "entities": item.get("entities", []),
            "topics": item.get("topics", []),
            "entity_matches": item.get("entityMatches", {}),
            "keyword_matches": item.get("keywordMatches", {}),
        }
        for item in snapshot.get("reviewDocuments", [])
    }
    if review_documents:
        documents = list(review_documents.values())
    else:
        # Legacy read-only snapshots have no supplied text or entity match details.
        documents = list(topic_evidence.values())
    for document in documents:
        evidence = topic_evidence.get(document["id"], {})
        document["region"] = document.get("region", evidence.get("region", ""))
        document["topics"] = evidence.get("topics", document.get("topics", []))
        document["textScope"] = document.get("textScope", "not_retained_in_legacy_snapshot")
        document["publicSummary"] = document.get("publicSummary", "")
    documents.sort(key=lambda item: (item["sourceId"], item["id"]))
    selected: dict[str, dict] = {}
    for source in sorted({item["sourceId"] for item in documents}):
        for item in [item for item in documents if item["sourceId"] == source][:per_source]:
            selected[item["id"]] = item
    for field, limit in (("topics", per_term), ("entities", per_entity)):
        for value in sorted({value for item in documents for value in item.get(field, [])}):
            matches = [item for item in documents if value in item.get(field, [])]
            for item in matches[:limit]:
                selected[item["id"]] = item
    return [selected[key] for key in sorted(selected)]


def sample_id(snapshot_sha256: str, rows: list[dict]) -> str:
    serialized = json.dumps(
        {"snapshotSha256": snapshot_sha256, "documents": rows},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(serialized).hexdigest()


def csv_row(row: dict, identifier: str) -> dict[str, Any]:
    """Keep supplied text and match evidence visible; never add reviewer decisions."""
    return {
        "sampleId": identifier,
        "id": row["id"],
        "region": row.get("region", ""),
        "sourceId": row["sourceId"],
        "sourceType": row["sourceType"],
        "publishedAt": row["publishedAt"],
        "url": row["url"],
        "textScope": row.get("textScope", ""),
        "title": row.get("title", ""),
        "publicSummary": row.get("publicSummary", ""),
        "entities": "|".join(row.get("entities", [])),
        "topics": "|".join(row.get("topics", [])),
        "entityMatches": json.dumps(
            row.get("entityMatches", row.get("entity_matches", {})), ensure_ascii=False, sort_keys=True
        ),
        "topicMatches": json.dumps(
            row.get("keywordMatches", row.get("keyword_matches", row.get("topicMatches", {}))),
            ensure_ascii=False, sort_keys=True,
        ),
    }


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    if not path.parent.is_dir():
        raise ValueError("Review output directory must already exist")
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def create_review_sample(snapshot_path: Path, output: Path) -> dict[str, Any]:
    serialized = snapshot_path.read_text(encoding="utf-8")
    snapshot = json.loads(serialized)
    if snapshot.get("dataMode") != "OBSERVED":
        raise ValueError("Only real observed snapshots may be reviewed")
    if snapshot.get("version") not in {"phase-4-observed", "phase-5-observed"} or not snapshot.get("reviewDocuments"):
        raise ValueError("Detailed annotation requires retained review text and match details")
    rows = sample_documents(snapshot)
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    identifier = sample_id(digest, rows)
    samples = [csv_row(row, identifier) for row in rows]
    write_csv(output, SAMPLE_FIELDS, samples)
    templates = []
    for slot in ("reviewer-a", "reviewer-b"):
        path = output.with_name(f"{output.stem}.{slot}.csv")
        if path.exists():
            raise FileExistsError(f"Refusing to overwrite existing human annotations: {path}")
        write_csv(path, ANNOTATION_FIELDS, [
            {"sampleId": identifier, "id": row["id"]} for row in rows
        ])
        templates.append(str(path))
    adjudication = output.with_name(f"{output.stem}.adjudication.csv")
    write_csv(adjudication, [
        "sampleId", "id", "adjudicatorId", "adjudicatedAt", "entityDecision",
        "entityCorrection", "topicDecision", "topicCorrection", "resolutionNote",
    ], [])
    return {
        "sampleId": identifier,
        "snapshotSha256": digest,
        "sampleSize": len(rows),
        "sample": str(output),
        "reviewerTemplates": templates,
        "adjudicationTemplate": str(adjudication),
        "annotationStatus": "pending_two_independent_human_reviewers",
        "sourceCounts": {
            source: sum(row["sourceId"] == source for row in rows)
            for source in sorted({row["sourceId"] for row in rows})
        },
        "note": "Coverage-first sample, not representative. Blank templates are not human reviews.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(create_review_sample(args.snapshot, args.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
