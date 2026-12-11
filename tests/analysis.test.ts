import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { attentionGap, filterEvidence, filterKeywords, filterReviewDocuments } from "../lib/analysis.ts";
import observed from "../public/data/latest.json" with { type: "json" };
import history from "../public/data/history.json" with { type: "json" };
import runs from "../public/data/runs.json" with { type: "json" };
import { regionalData } from "../lib/demo-data.ts";
import type { RegionalData, WorkflowIndex } from "../lib/types.ts";

export function assertWorkflowIndex(index: WorkflowIndex): void {
  const runIds = index.records.map((record) => record.runId);
  assert.equal(new Set(runIds).size, runIds.length, "workflow run IDs must be unique");
  for (const record of index.records) {
    assert.match(record.runId, /^\d+$/);
    assert.ok(record.runUrl.endsWith(`/actions/runs/${record.runId}`));
    assert.equal(record.scheduleEvidence, record.event === "schedule" ? "natural_schedule_observed" : "manual_dispatch_not_schedule_evidence");
    assert.ok(Number.isFinite(Date.parse(record.runStartedAt)));
  }
  assert.equal(index.scheduleStatus, index.records.some((record) => record.event === "schedule") ? "natural_schedule_observed" : "not_yet_observed");
  assert.equal(index.successfulScheduleStatus, index.records.some((record) => record.event === "schedule" && record.outcome === "success") ? "natural_schedule_succeeded" : "not_yet_observed");
  if (!index.records.length) assert.equal(index.status, "no_committed_workflow_records");
  else assert.equal(index.status, "observed_workflow_records");
}

test("registry preserves the 10 named China teams and 13 global teams", () => {
  const entities = JSON.parse(readFileSync(new URL("../data/dictionaries/entities.json", import.meta.url), "utf8"));
  assert.equal(entities.filter((entity: { region: string }) => entity.region === "cn").length, 10);
  assert.equal(entities.filter((entity: { region: string }) => entity.region === "global").length, 13);
  assert.ok(entities.find((entity: { id: string }) => entity.id === "xiaomi_mimo").disambiguation);
});

test("Document Count and Mention Count remain distinct", () => {
  const reasoning = regionalData.cn.keywords.find((keyword) => keyword.id === "reasoning");
  assert.equal(reasoning?.documentCount, 164);
  assert.equal(reasoning?.mentionCount, 281);
  assert.notEqual(reasoning?.documentCount, reasoning?.mentionCount);
});

test("source filtering recalculates document counts and respects threshold", () => {
  const all = filterKeywords(regionalData.cn, "all");
  const official = filterKeywords(regionalData.cn, "official");
  assert.equal(all[0].id, "open-source");
  assert.equal(official[0].documentCount, official[0].distribution.official);
  assert.ok(official.every((keyword) => keyword.documentCount >= regionalData.cn.minimumSample));
});

test("Attention Gap is normalized within each regional sample", () => {
  const comparison = attentionGap(regionalData.cn, regionalData.global, "open-source");
  assert.ok(comparison);
  assert.ok(Math.abs(comparison.cnShare - 186 / 1284) < 1e-10);
  assert.ok(Math.abs(comparison.globalShare - 147 / 1647) < 1e-10);
  assert.ok(Math.abs(comparison.gap - (186 / 1284 - 147 / 1647)) < 1e-10);
});

test("insufficient samples cannot produce an attention gap", () => {
  const small: RegionalData = { ...regionalData.cn, documents: 3, comparisonStatus: "insufficient_data" };
  assert.equal(attentionGap(small, regionalData.global, "reasoning"), null);
  const officialOnly: RegionalData = { ...regionalData.cn, comparisonStatus: "insufficient_data" };
  assert.equal(attentionGap(officialOnly, regionalData.global, "open-source"), null);
});

test("public evidence filtering and download indexes preserve observed boundaries", () => {
  assert.equal(observed.dataMode, "OBSERVED");
  assert.ok(observed.verifiedDocuments > 0);
  assert.equal(observed.documents.length, 60);
  const source = observed.sources.find((item) => item.id === "hn_algolia");
  assert.ok(source);
  const evidence = observed.documents as import("../lib/types.ts").Evidence[];
  const community = filterEvidence(evidence, source.name, "community");
  assert.ok(community.length > 0);
  assert.ok(community.every((item) => item.sourceId === source.id));
  assert.equal(filterEvidence(evidence, "definitely-no-such-document", "all").length, 0);
  assert.ok(history.snapshots.length >= 2);
  assert.equal(history.trendStatus, "multiple_observations_available");
  assert.equal(history.snapshots[0].observationDate, observed.observationDate);
  assert.equal(history.snapshots[0].entityMatchedDocuments, observed.verifiedDocuments);
  assert.equal(new Set(history.snapshots.map((snapshot) => snapshot.observationDate)).size, history.snapshots.length);
  assert.ok(history.snapshots.every((snapshot, index) => index === 0 || snapshot.observationDate < history.snapshots[index - 1].observationDate));
  assertWorkflowIndex(runs as WorkflowIndex);
  for (const record of runs.records) {
    assert.ok(["existing_snapshot_verified", "candidate_ready", "new_snapshot_published"].includes(record.publicationStatus));
  }
});

test("missing cross-market terms return no comparison", () => {
  assert.equal(attentionGap(regionalData.cn, regionalData.global, "not-a-term"), null);
});

test("entity-matched view is a wider labelled metric, not more discussion", () => {
  const review = (observed as unknown as { reviewDocuments?: import("../lib/types.ts").ReviewDocument[] }).reviewDocuments ?? [];
  assert.equal(review.length, observed.verifiedDocuments);
  for (const region of ["cn", "global"] as const) {
    const scoped = filterReviewDocuments(review, region, "all");
    const entityAndTopic = observed.regions[region].keywords.flatMap((keyword) => keyword.evidence.map((item) => item.id));
    const topicDocIds = new Set(entityAndTopic);
    assert.ok(scoped.length >= topicDocIds.size, "entity-matched scope must be at least as wide as entity+topic");
    assert.ok(scoped.every((document) => document.region === region));
    assert.ok(scoped.every((document) => document.entities.length > 0));
    assert.ok(scoped.some((document) => document.topics.length === 0), "wider scope must include entity-only titles");
    assert.equal(scoped.filter((document) => document.topics.length > 0).length, topicDocIds.size);
    for (const sourceType of ["media", "community", "official", "social"] as const) {
      const filtered = filterReviewDocuments(review, region, sourceType);
      assert.ok(filtered.every((document) => document.sourceType === sourceType));
      assert.ok(filtered.every((document) => scoped.includes(document)));
    }
  }
});
