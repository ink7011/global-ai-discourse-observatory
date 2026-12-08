import { NextResponse } from "next/server";
import observedSnapshot from "../../../../public/data/latest.json";
import type { Evidence, Snapshot, SourceType } from "../../../../lib/types";

type EvidenceDocument = Evidence & { region?: string };

function documents(): EvidenceDocument[] {
  const snapshot = observedSnapshot as unknown as Snapshot;
  if (snapshot.dataMode !== "OBSERVED" || snapshot.isRealCollection !== true) {
    throw new Error("Only validated observed data may be exposed");
  }
  return snapshot.documents;
}

function matches(document: EvidenceDocument, query: string, sourceType: string | null, region: string | null, sourceRegions: Map<string, string>) {
  if (sourceType && document.sourceType !== sourceType) return false;
  if (region && (document.region ?? sourceRegions.get(document.sourceId ?? "")) !== region) return false;
  return !query || [document.title, document.source, document.sourceId ?? "", ...(document.entities ?? [])].join(" ").toLocaleLowerCase().includes(query);
}

function filtered(request: Request) {
  const snapshot = observedSnapshot as unknown as Snapshot;
  const params = new URL(request.url).searchParams;
  const query = (params.get("q") ?? "").trim().toLocaleLowerCase();
  const sourceType = params.get("sourceType");
  const region = params.get("region");
  if (query.length > 200) return { error: "Query must not exceed 200 characters" };
  if (sourceType && !["social", "media", "official", "community"].includes(sourceType)) return { error: "Unknown source type" };
  if (region && !["cn", "global"].includes(region)) return { error: "Unknown source region" };
  const sourceRegions = new Map(snapshot.sources.map((source) => [source.id, source.region]));
  return { snapshot, documents: documents().filter((document) => matches(document, query, sourceType, region, sourceRegions)), query, sourceType, region };
}

export async function GET(request: Request) {
  const result = filtered(request);
  if (result.error || !result.snapshot || !result.documents) {
    return NextResponse.json({ error: result.error ?? "No validated observed data available" }, { status: 400 });
  }
  const { snapshot, query, sourceType, region } = result;
  const documents = result.documents;
  const format = new URL(request.url).searchParams.get("format");
  if (format === "csv") {
    const escape = (value: unknown) => `"${String(value ?? "").replaceAll('"', '""')}"`;
    const rows = [
      ["id", "title", "sourceId", "source", "sourceType", "publishedAt", "url", "entities"],
      ...documents.map((document) => [document.id, document.title, document.sourceId, document.source, document.sourceType, document.publishedAt, document.url, (document.entities ?? []).join("|")]),
    ];
    return new Response(`\uFEFF${rows.map((row) => row.map(escape).join(",")).join("\n")}\n`, {
      headers: {
        "Content-Type": "text/csv; charset=utf-8",
        "Content-Disposition": `attachment; filename="observed-evidence-${snapshot.observationDate}.csv"`,
        "Cache-Control": "public, max-age=300",
      },
    });
  }
  if (format && format !== "json") return NextResponse.json({ error: "Format must be json or csv" }, { status: 400 });
  const limitParam = new URL(request.url).searchParams.get("limit") ?? "50";
  const offsetParam = new URL(request.url).searchParams.get("offset") ?? "0";
  const limit = Number(limitParam);
  const offset = Number(offsetParam);
  if (!/^\d+$/.test(limitParam) || !/^\d+$/.test(offsetParam) || !Number.isSafeInteger(limit) || !Number.isSafeInteger(offset) || limit < 1 || limit > 100) {
    return NextResponse.json({ error: "Limit must be 1–100 and offset must be a non-negative integer" }, { status: 400 });
  }
  return NextResponse.json({
    dataMode: "OBSERVED",
    observationDate: snapshot.observationDate,
    ledgerScope: "recent_retained_evidence_not_complete_corpus",
    retainedEvidence: snapshot.documents.length,
    total: documents.length,
    offset,
    limit,
    filters: { q: query, sourceType: sourceType as SourceType | null, region },
    documents: documents.slice(offset, offset + limit),
  }, { headers: { "Cache-Control": "public, max-age=300" } });
}
