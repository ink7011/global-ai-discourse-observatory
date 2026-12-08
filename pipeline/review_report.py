"""Validate two independent human annotation files and compute transparent agreement."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

DECISIONS = {"supported", "not_supported", "uncertain"}
REQUIRED = [
    "sampleId", "id", "reviewerId", "reviewedAt", "scopeConfirmed",
    "fullTextReviewed", "entityDecision", "entityCorrection",
    "topicDecision", "topicCorrection", "reviewerNote",
]


def read_annotations(path: Path, sample_id: str) -> dict[str, dict[str, str]]:
    """One completed human decision per sampled document; blanks stay pending."""
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != REQUIRED:
            raise ValueError("Annotation columns do not match the Phase 4 review template")
        rows = list(reader)
    if not rows:
        raise ValueError("Annotation file is empty; this is not a completed human review")
    result: dict[str, dict[str, str]] = {}
    for row in rows:
        if row["id"] in result:
            raise ValueError("Duplicate document in one reviewer's annotations")
        if row["sampleId"] != sample_id:
            raise ValueError("Annotation sampleId does not match the frozen review sample")
        missing = [key for key in ("reviewerId", "reviewedAt", "scopeConfirmed", "fullTextReviewed") if not row[key].strip()]
        if missing or row["entityDecision"] not in DECISIONS or row["topicDecision"] not in DECISIONS:
            raise ValueError(f"Incomplete or invalid human annotation: {row['id']}")
        if row["scopeConfirmed"] != "yes" or row["fullTextReviewed"] != "no":
            raise ValueError("Review must confirm visible title/summary scope, not claim full-text review")
        try:
            reviewed_at = datetime.fromisoformat(row["reviewedAt"].strip().replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("reviewedAt must be a timezone-aware ISO timestamp") from error
        if reviewed_at.tzinfo is None:
            raise ValueError("reviewedAt must be a timezone-aware ISO timestamp")
        for key, decision_key in (("entityCorrection", "entityDecision"), ("topicCorrection", "topicDecision")):
            if row[key].strip() and row[decision_key] != "not_supported":
                raise ValueError("Corrections require a not_supported decision and documented note")
            if row[key].strip() and not row["reviewerNote"].strip():
                raise ValueError("Corrections require a reviewer note")
        result[row["id"]] = row
    return result


def summarize_annotations(
    sample_path: Path, reviewer_a: Path, reviewer_b: Path
) -> dict[str, Any]:
    """Compute only observed title/summary agreement; never estimate full-text quality."""
    sample_path = sample_path.resolve()
    reviewer_a = reviewer_a.resolve()
    reviewer_b = reviewer_b.resolve()
    with sample_path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("Cannot review an empty sample")
    identifiers = {row["sampleId"] for row in rows}
    if len(identifiers) != 1:
        raise ValueError("Sample must have one immutable sampleId")
    sample_id = identifiers.pop()
    expected_ids = {row["id"] for row in rows}
    if len(expected_ids) != len(rows):
        raise ValueError("Duplicate document in frozen sample")
    first = read_annotations(reviewer_a, sample_id)
    second = read_annotations(reviewer_b, sample_id)
    first_reviewers = {row["reviewerId"].strip() for row in first.values()}
    second_reviewers = {row["reviewerId"].strip() for row in second.values()}
    if len(first_reviewers) != 1 or len(second_reviewers) != 1:
        raise ValueError("Each annotation file must use exactly one human reviewer ID")
    if first_reviewers & second_reviewers:
        raise ValueError("Two distinct human reviewer IDs are required")
    if set(first) != expected_ids or set(second) != expected_ids:
        raise ValueError("Both reviewers must independently annotate the same complete sample")
    comparisons = [row for row in rows if first[row["id"]]["entityDecision"] != "uncertain" and second[row["id"]]["entityDecision"] != "uncertain"]
    entity_agreement = sum(first[row["id"]]["entityDecision"] == second[row["id"]]["entityDecision"] for row in comparisons)
    topic_comparisons = [row for row in rows if first[row["id"]]["topicDecision"] != "uncertain" and second[row["id"]]["topicDecision"] != "uncertain"]
    topic_agreement = sum(first[row["id"]]["topicDecision"] == second[row["id"]]["topicDecision"] for row in topic_comparisons)
    disagreements = [
        row["id"] for row in rows
        if first[row["id"]]["entityDecision"] != second[row["id"]]["entityDecision"]
        or first[row["id"]]["topicDecision"] != second[row["id"]]["topicDecision"]
    ]
    return {
        "schemaVersion": "phase4-human-review-v1",
        "sampleId": sample_id,
        "sampleSha256": hashlib.sha256(sample_path.read_bytes()).hexdigest(),
        "reviewerAnnotationSha256": {
            "a": hashlib.sha256(reviewer_a.read_bytes()).hexdigest(),
            "b": hashlib.sha256(reviewer_b.read_bytes()).hexdigest(),
        },
        "status": "two_independent_human_annotations_complete_adjudication_pending" if disagreements else "two_independent_human_annotations_complete",
        "reviewers": {
            "a": sorted({row["reviewerId"].strip() for row in first.values()}),
            "b": sorted({row["reviewerId"].strip() for row in second.values()}),
        },
        "sampleSize": len(rows),
        "entityAgreement": {"count": entity_agreement, "total": len(comparisons), "rate": entity_agreement / len(comparisons) if comparisons else None},
        "topicAgreement": {"count": topic_agreement, "total": len(topic_comparisons), "rate": topic_agreement / len(topic_comparisons) if topic_comparisons else None},
        "disagreementDocumentIds": sorted(disagreements),
        "reviewScope": "visible_title_and_supplied_public_summary_only",
        "notMeasured": ["full-article precision", "entity recall", "topic recall", "population accuracy", "representative public opinion", "sentiment"],
        "interpretation": "Agreement is not ground truth. Disagreements require human adjudication; this report does not adjudicate them.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", type=Path)
    parser.add_argument("reviewer_a", type=Path)
    parser.add_argument("reviewer_b", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = summarize_annotations(args.sample, args.reviewer_a, args.reviewer_b)
    if not args.output.parent.is_dir():
        parser.error("Report output directory must already exist")
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
