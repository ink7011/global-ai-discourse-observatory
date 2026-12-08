"""Create deterministic review samples from an isolated observed snapshot."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path


def sample_documents(snapshot: dict, per_source: int = 5, per_term: int = 3) -> list[dict]:
    """Coverage-first deterministic sample; not a statistically representative sample."""
    evidence = {}
    for region in snapshot["regions"].values():
        for keyword in region["keywords"]:
            for item in keyword["evidence"]:
                evidence.setdefault(item["id"], {**item, "region": region["region"], "topics": []})["topics"].append(keyword["id"])
    documents = list(evidence.values())
    documents.sort(key=lambda item: (item["sourceId"], item["id"]))
    selected = {}
    for source in sorted({item["sourceId"] for item in documents}):
        for item in [item for item in documents if item["sourceId"] == source][:per_source]:
            selected[item["id"]] = item
    terms = sorted({term for item in documents for term in item["topics"]})
    for term in terms:
        for item in [item for item in documents if term in item["topics"]][:per_term]:
            selected[item["id"]] = item
    return [selected[key] for key in sorted(selected)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
    if snapshot.get("dataMode") != "OBSERVED":
        raise ValueError("Only real observed snapshots may be reviewed")
    rows = sample_documents(snapshot)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["id", "region", "sourceId", "sourceType", "publishedAt", "url", "title", "entities", "topics", "entity_label", "topic_label", "reviewer_note"], lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in writer.fieldnames} | {"entities": "|".join(row["entities"]), "topics": "|".join(row["topics"])})
    print(json.dumps({"sample": len(rows), "output": str(args.output), "sourceCounts": {source: sum(row["sourceId"] == source for row in rows) for source in sorted({row["sourceId"] for row in rows})}}, indent=2))


if __name__ == "__main__":
    main()
