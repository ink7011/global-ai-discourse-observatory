import type { Keyword, Region, RegionalData, ReviewDocument, SourceType } from "./types.ts";

export function filterEvidence<T extends { title: string; source: string; sourceId?: string; sourceType: SourceType; entities?: string[] }>(
  documents: T[], query: string, source: SourceType | "all",
) {
  const normalized = query.trim().toLocaleLowerCase();
  return documents.filter((document) => {
    if (source !== "all" && document.sourceType !== source) return false;
    return !normalized || [document.title, document.source, document.sourceId ?? "", ...(document.entities ?? [])].join(" ").toLocaleLowerCase().includes(normalized);
  });
}

export function filterKeywords(region: RegionalData, source: SourceType | "all") {
  const threshold = region.minimumSample;
  return region.keywords
    .map((keyword) => {
      const evidence = keyword.evidence.filter((item) => source === "all" || item.sourceType === source);
      const sources = new Set(evidence.map((item) => item.sourceId));
      return {
        ...keyword,
        documentCount: evidence.length,
        sourceCount: sources.size,
        evidence,
        distribution: Object.fromEntries(Object.keys(keyword.distribution).map((type) => [type, evidence.filter((item) => item.sourceType === type).length])) as Keyword["distribution"],
      };
    })
    .filter((keyword) => keyword.documentCount >= threshold)
    .sort((a, b) => b.documentCount - a.documentCount);
}

/**
 * Wider observation scope: entity-matched documents require no topic match.
 * This is a different metric from the entity-and-topic sample, not more discussion.
 */
export function filterReviewDocuments(documents: ReviewDocument[], region: Region, source: SourceType | "all") {
  return documents.filter((document) =>
    document.region === region && (source === "all" || document.sourceType === source),
  );
}

export function attentionGap(cn: RegionalData, global: RegionalData, keywordId: string) {
  if (cn.comparisonStatus !== "available" || global.comparisonStatus !== "available") return null;
  const cnKeyword = cn.keywords.find((keyword) => keyword.id === keywordId);
  const globalKeyword = global.keywords.find((keyword) => keyword.id === keywordId);
  if (!cnKeyword || !globalKeyword) return null;
  const cnShare = cnKeyword.documentCount / cn.documents;
  const globalShare = globalKeyword.documentCount / global.documents;
  return { cnShare, globalShare, gap: cnShare - globalShare };
}

export function sourceTotal(region: RegionalData, source: SourceType) {
  return region.keywords.reduce((sum, keyword) => sum + keyword.distribution[source], 0);
}
