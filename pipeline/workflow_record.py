"""Record a real workflow execution without turning operations into observations."""
from __future__ import annotations

import argparse
import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def parse_iso(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Workflow timestamp must be a non-empty ISO timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Workflow timestamps must be timezone-aware")
    return value


def workflow_start_from_environment() -> str:
    """Read the current run's canonical start time; never substitute a clock reading."""
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    token = os.environ.get("GITHUB_TOKEN", "")
    api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    if not run_id.isdigit() or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("A numeric run ID and owner/repository are required")
    if not token:
        raise ValueError("GITHUB_TOKEN is required to read this run's official metadata")
    if api_url != "https://api.github.com":
        raise ValueError("Workflow metadata retrieval currently supports GitHub.com only")
    endpoint = f"{api_url}/repos/{repository}/actions/runs/{run_id}"
    request = urllib.request.Request(endpoint, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "shuamone-workflow-audit",
    })
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.status != 200:
                raise ValueError(f"Unexpected workflow metadata HTTP status: {response.status}")
            payload = json.load(response)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Unable to retrieve canonical workflow metadata: {error}") from error
    if str(payload.get("id")) != run_id:
        raise ValueError("Workflow metadata run ID does not match this execution")
    if payload.get("event") != os.environ.get("GITHUB_EVENT_NAME"):
        raise ValueError("Workflow metadata event does not match this execution")
    if payload.get("head_sha") != os.environ.get("GITHUB_SHA"):
        raise ValueError("Workflow metadata commit does not match this execution")
    return parse_iso(payload.get("run_started_at"))


def verify_run_for_commit(run_id: str, event: str, destination: Path,
                          public_index: Path) -> dict[str, Any]:
    """Verify the persisted record before allowing a workflow data commit."""
    if not run_id.isdigit() or event not in {"schedule", "workflow_dispatch"}:
        raise ValueError("A numeric run ID and declared event are required")
    record_path = destination / f"{run_id}.json"
    if not record_path.is_file():
        raise ValueError("Refusing to commit: this run has no persisted execution record")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    expected_url = f"https://github.com/ink7011/global-ai-discourse-observatory/actions/runs/{run_id}"
    expected = {
        "runId": run_id,
        "event": event,
        "runUrl": expected_url,
        "scheduleEvidence": "natural_schedule_observed" if event == "schedule" else "manual_dispatch_not_schedule_evidence",
    }
    for key, value in expected.items():
        if record.get(key) != value:
            raise ValueError(f"Persisted workflow record has an inconsistent {key}")
    if record.get("recordType") != "collection_workflow_execution" or record.get("dataMode") != "OPERATIONS" or record.get("isObservation") is not False:
        raise ValueError("Workflow execution must not be recorded as an observation")
    if record.get("outcome") not in {"success", "failure", "cancelled"}:
        raise ValueError("Unknown persisted workflow outcome")
    parse_iso(record.get("runStartedAt"))
    index = json.loads(public_index.read_text(encoding="utf-8"))
    if index.get("status") != "observed_workflow_records" or not isinstance(index.get("records"), list):
        raise ValueError("Public workflow index is malformed")
    if (destination / "manifest.json").read_bytes() != public_index.read_bytes():
        raise ValueError("Public workflow index differs from its canonical manifest")
    run_ids = []
    for item in index["records"]:
        if not isinstance(item, dict) or not str(item.get("runId", "")).isdigit():
            raise ValueError("Workflow index contains an invalid run ID")
        item_event = item.get("event")
        if item_event not in {"schedule", "workflow_dispatch"}:
            raise ValueError("Workflow index contains an undeclared event")
        if item.get("scheduleEvidence") != ("natural_schedule_observed" if item_event == "schedule" else "manual_dispatch_not_schedule_evidence"):
            raise ValueError("Workflow index schedule evidence conflicts with its event")
        if item.get("runUrl") != f"https://github.com/ink7011/global-ai-discourse-observatory/actions/runs/{item['runId']}":
            raise ValueError("Workflow index URL does not match its run ID")
        if item.get("outcome") not in {"success", "failure", "cancelled"}:
            raise ValueError("Workflow index contains an invalid outcome")
        parse_iso(item.get("runStartedAt"))
        run_ids.append(item["runId"])
    if run_ids.count(run_id) != 1 or len(run_ids) != len(set(run_ids)):
        raise ValueError("Workflow index must contain this run exactly once without duplicates")
    schedule_observed = any(item["event"] == "schedule" for item in index["records"])
    schedule_succeeded = any(item["event"] == "schedule" and item["outcome"] == "success" for item in index["records"])
    if index.get("scheduleStatus") != ("natural_schedule_observed" if schedule_observed else "not_yet_observed"):
        raise ValueError("Natural schedule status is not supported by the records")
    if index.get("successfulScheduleStatus") != ("natural_schedule_succeeded" if schedule_succeeded else "not_yet_observed"):
        raise ValueError("Successful schedule status is not supported by the records")
    return record


def write_atomic(path: Path, content: str) -> None:
    temporary = path.parent / f".{path.name}.tmp"
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(path)


def record_run(*, run_id: str, event: str, run_started_at: str, run_url: str,
               observation_date: str, outcome: str, publication_status: str,
               collection_status: str, frontend_status: str, commit_sha: str,
               destination: Path, public_index: Path) -> dict[str, Any]:
    if not run_id.isdigit():
        raise ValueError("GitHub run ID must be numeric")
    if event not in {"schedule", "workflow_dispatch"}:
        raise ValueError("Only declared workflow triggers may be recorded")
    if outcome not in {"success", "failure", "cancelled"}:
        raise ValueError("Unknown workflow outcome")
    if not run_url.startswith("https://github.com/") or "/actions/runs/" not in run_url:
        raise ValueError("Run URL must point to a GitHub Actions execution")
    if run_url.split("/actions/runs/")[-1] != run_id:
        raise ValueError("Run URL must match its GitHub run ID")
    parse_iso(run_started_at)
    datetime.strptime(observation_date, "%Y-%m-%d")
    record = {
        "schemaVersion": "1.0",
        "recordType": "collection_workflow_execution",
        "dataMode": "OPERATIONS",
        "isObservation": False,
        "runId": run_id,
        "event": event,
        "outcome": outcome,
        "runStartedAt": run_started_at,
        "runUrl": run_url,
        "observationDate": observation_date,
        "publicationStatus": publication_status,
        "collectionStepStatus": collection_status,
        "frontendBuildStepStatus": frontend_status,
        "workflowInputCommit": commit_sha,
        "scheduleEvidence": "natural_schedule_observed" if event == "schedule" else "manual_dispatch_not_schedule_evidence",
        "notes": "The input commit precedes any data commit made by this run. An operations record is not an observation or a successful-publication claim.",
    }
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / f"{run_id}.json"
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != record:
            raise ValueError(f"Workflow record differs on an idempotent retry: {path}")
    else:
        write_atomic(path, json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    records = []
    if public_index.parent == destination and public_index.name == "runs.json":
        raise ValueError("Public run index must not share the record directory")
    for record_path in destination.glob("*.json"):
        if record_path.name == "manifest.json":
            continue
        item = json.loads(record_path.read_text(encoding="utf-8"))
        if item.get("recordType") != "collection_workflow_execution":
            raise ValueError(f"Unexpected workflow record: {record_path}")
        records.append({key: item[key] for key in (
            "runId", "event", "outcome", "runStartedAt", "runUrl", "observationDate",
            "publicationStatus", "scheduleEvidence",
        )})
    records.sort(key=lambda item: (item["runStartedAt"], item["runId"]), reverse=True)
    index = {
        "schemaVersion": "1.0",
        "status": "observed_workflow_records",
        "scheduleStatus": "natural_schedule_observed" if any(item["event"] == "schedule" for item in records) else "not_yet_observed",
        "successfulScheduleStatus": "natural_schedule_succeeded" if any(item["event"] == "schedule" and item["outcome"] == "success" for item in records) else "not_yet_observed",
        "records": records,
        "scope": "Only real workflow executions committed by GitHub Actions. A configured cron is not proof that it ran.",
    }
    write_atomic(destination / "manifest.json", json.dumps(index, ensure_ascii=False, indent=2) + "\n")
    public_index.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(public_index, json.dumps(index, ensure_ascii=False, indent=2) + "\n")
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-commit", action="store_true")
    for name in ("run-id", "event", "run-started-at", "run-url", "observation-date",
                 "outcome", "publication-status", "collection-status", "frontend-status", "commit-sha"):
        parser.add_argument(f"--{name}", required=name in {"run-id", "event"})
    parser.add_argument("--destination", type=Path, default=ROOT / "data" / "runs")
    parser.add_argument("--public-index", type=Path, default=ROOT / "public" / "data" / "runs.json")
    args = parser.parse_args()
    if args.verify_commit:
        record = verify_run_for_commit(args.run_id, args.event, args.destination, args.public_index)
        print(json.dumps({"verifiedRun": record["runId"], "event": record["event"], "outcome": record["outcome"]}))
        return
    required = ("run_started_at", "run_url", "observation_date", "outcome",
                "publication_status", "collection_status", "frontend_status", "commit_sha")
    missing = [name for name in required if getattr(args, name) is None]
    if missing:
        parser.error(f"Recording requires: {', '.join(missing)}")
    record = record_run(
        run_id=args.run_id, event=args.event, run_started_at=args.run_started_at,
        run_url=args.run_url, observation_date=args.observation_date, outcome=args.outcome,
        publication_status=args.publication_status, collection_status=args.collection_status,
        frontend_status=args.frontend_status, commit_sha=args.commit_sha,
        destination=args.destination, public_index=args.public_index,
    )
    print(json.dumps({"recordedRun": record["runId"], "event": record["event"], "outcome": record["outcome"]}))


if __name__ == "__main__":
    main()
