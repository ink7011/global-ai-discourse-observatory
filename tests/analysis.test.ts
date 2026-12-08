import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { attentionGap, filterKeywords } from "../lib/analysis.ts";
import { regionalData } from "../lib/demo-data.ts";
import type { RegionalData } from "../lib/types.ts";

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

test("missing cross-market terms return no comparison", () => {
  assert.equal(attentionGap(regionalData.cn, regionalData.global, "not-a-term"), null);
});
