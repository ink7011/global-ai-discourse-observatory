"""Validate and publish a candidate without silently replacing history or latest."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]


def validate_snapshot(snapshot: dict[str, Any], sources: list[dict[str, Any]], *, require_current_registry: bool = True) -> None:
    if snapshot.get("dataMode") != "OBSERVED" or snapshot.get("isRealCollection") is not True:
        raise ValueError("Only an explicitly observed, real collection may be published")
    if not snapshot.get("activeSources") or not snapshot.get("documents"):
        raise ValueError("No active sources or linked documents; preserve the previous snapshot")
    for region in ("cn", "global"):
        if region not in snapshot.get("regions", {}):
            raise ValueError(f"Missing regional structure: {region}")
        for keyword in snapshot["regions"][region]["keywords"]:
            if keyword.get("demo") is not False or keyword["documentCount"] != len(keyword["evidence"]):
                raise ValueError("Observed keyword counts and evidence must agree")
            if keyword["sourceCount"] != len({item["sourceId"] for item in keyword["evidence"]}):
                raise ValueError("Observed keyword source count is inconsistent")
            if sum(keyword["distribution"].values()) != keyword["documentCount"]:
                raise ValueError("Observed keyword distribution is inconsistent")
            for item in keyword["evidence"]:
                if not item.get("url", "").startswith("https://") or not item.get("publishedAt"):
                    raise ValueError("Evidence must have an HTTPS URL and publication timestamp")
    for source in snapshot.get("sources", []):
        configured = next((item for item in sources if item["id"] == source["id"]), None)
        if configured and (source["sourceType"] != configured["source_type"] or source["region"] != configured["discourse_region"]):
            raise ValueError("Source classification cannot change inside an immutable historical snapshot")
    source_ids = {source["id"] for source in snapshot.get("sources", [])}
    configured_ids = {source["id"] for source in sources}
    if require_current_registry and source_ids != configured_ids:
        raise ValueError("Source coverage must account for every configured source")
    if not source_ids.issubset(configured_ids):
        raise ValueError("Historical sources must remain in the source registry")
    for document in snapshot["documents"]:
        if document.get("demo") is not False or not document.get("url", "").startswith("https://"):
            raise ValueError("Unverified or illustrative evidence cannot enter an observed snapshot")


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


def publish_snapshot(snapshot: dict[str, Any], destination: Path, *, latest_path: Path) -> Path:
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
    return dated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?", help="Unpublished candidate JSON")
    parser.add_argument("--verify-existing", action="store_true", help="Read-only verification of the manifest, dated history and latest")
    args = parser.parse_args()
    if args.verify_existing == (args.candidate is not None):
        parser.error("Provide exactly one candidate path or --verify-existing")
    if args.verify_existing:
        path = assert_published_snapshot_current(ROOT / "data" / "snapshots", ROOT / "public" / "data" / "latest.json")
        print(json.dumps({"verified_existing": str(path.relative_to(ROOT)), "history_rewritten": False}))
        return
    snapshot = json.loads(args.candidate.read_text(encoding="utf-8"))
    path = publish_snapshot(snapshot, ROOT / "data" / "snapshots", latest_path=ROOT / "public" / "data" / "latest.json")
    print(json.dumps({"published": str(path.relative_to(ROOT)), "documents": snapshot["verifiedDocuments"], "active_sources": snapshot["activeSources"]}))


if __name__ == "__main__":
    main()
