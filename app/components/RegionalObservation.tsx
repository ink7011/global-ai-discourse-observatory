"use client";

import { useState } from "react";
import { ArrowUpRight, Info } from "lucide-react";
import { filterKeywords } from "../../lib/analysis";
import type { Keyword, Region, RegionalData, SourceType } from "../../lib/types";
import { sourceTypeLabels } from "../../lib/types";
import { WordCloud } from "./WordCloud";

export function RegionalObservation({ region, onSelect }: { region: RegionalData; onSelect: (keyword: Keyword, region: Region) => void }) {
  const [source, setSource] = useState<SourceType | "all">("all");
  const keywords = filterKeywords(region, source);
  return (
    <article className="border border-[#dfe5ee] bg-white" data-testid={`region-${region.region}`}>
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#e5eaf1] p-7">
        <div><div className="flex items-center gap-3"><span className={`size-2 rounded-full ${region.region === "cn" ? "bg-[#315ddd]" : "bg-[#6aabb9]"}`} /><h3 className="serif text-[27px]">{region.region === "cn" ? "China Discourse" : "Global Discourse"}</h3><span className="demo-chip">OBSERVED</span></div><p className="mt-2 text-[11px] text-[#8290a3]">{region.region === "cn" ? "中国来源空间 · 官方发布与媒体候选，不等于中国公众意见" : "Global source space · includes discussion of Chinese teams"}</p></div>
        <button className="flex items-center gap-1 text-[10px] text-[#7a879a] hover:text-[#315ddd]">Matched documents <span className="ml-1 text-[13px] font-medium text-[#42556f]">{region.documents.toLocaleString()}</span><ArrowUpRight size={12} /></button>
      </div>
      <div className="flex flex-wrap gap-1 border-b border-[#e5eaf1] px-7 py-4" role="group" aria-label={`${region.region} source filter`}>
        <FilterButton active={source === "all"} onClick={() => setSource("all")} label="All sources" />
        {(Object.keys(sourceTypeLabels) as SourceType[]).map((type) => <FilterButton key={type} active={source === type} onClick={() => setSource(type)} label={sourceTypeLabels[type]} />)}
      </div>
      <div className="border-b border-[#e5eaf1] bg-[#f7f9fc] px-7 py-4" data-testid={`${region.region}-coverage-status`}>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          <span className="eyebrow text-[#315ddd]">Observed topic sample</span>
          <span className="font-mono text-[10px] text-[#526b87]">{keywords.reduce((sum, keyword) => sum + keyword.documentCount, 0)} filtered topic docs · {keywords.length} visible {keywords.length === 1 ? "topic" : "topics"}</span>
          {region.comparisonStatus === "insufficient_data" && <span className="rounded-[3px] bg-[#faf2e6] px-2 py-1 font-mono text-[9px] text-[#927345]">COMPARISON: INSUFFICIENT DATA</span>}
        </div>
        <p className="mt-2 text-[10px] leading-5 text-[#718298]">
          {source === "all"
            ? region.documents > 0
              ? `Only ${region.documents} documents match both a tracked entity and topic in this source region. ${region.comparisonEvidence ? `Media ${region.comparisonEvidence.sourceTypes.media ? "observed" : "not observed"} · Community ${region.comparisonEvidence.sourceTypes.community ? "observed" : "not observed"}.` : "Historical source-composition metadata is unavailable."} These topics are visible below; cross-region comparison remains unavailable.`
              : "No entity-and-topic documents were retained. Missing observation is not zero discussion."
            : `Filtered by ${sourceTypeLabels[source]}: ${keywords.reduce((sum, keyword) => sum + keyword.documentCount, 0)} topic-linked documents. No result means no retained match, not zero discussion.`}
        </p>
      </div>
      <div className="px-6 pt-3"><WordCloud keywords={keywords} onSelect={(keyword) => onSelect(keyword, region.region)} /></div>
      <div className="border-t border-[#e5eaf1] px-7 pb-7 pt-5">
        <div className="mb-2 flex items-center justify-between"><span className="eyebrow">Top 20 by document count</span><span className="text-[9px] text-[#9ba6b5]">DOCS / SOURCES</span></div>
        <div className="grid gap-x-8 md:grid-cols-2">
          {keywords.slice(0, 20).map((keyword, index) => <button key={keyword.id} onClick={() => onSelect(keyword, region.region)} className="group flex min-h-[37px] items-center gap-3 border-b border-[#eef1f5] text-left"><span className="w-4 font-mono text-[9px] text-[#a0acbd]">{String(index + 1).padStart(2, "0")}</span><span className="flex-1 truncate text-[11px] text-[#43556e] group-hover:text-[#315ddd]">{keyword.canonical}</span><span className="w-8 text-right font-mono text-[11px] text-[#315ddd]">{keyword.documentCount}</span><span className="w-6 text-right font-mono text-[9px] text-[#9aa6b7]">{keyword.sourceCount}</span><ArrowUpRight size={10} className="text-[#bdc6d2] group-hover:text-[#315ddd]" /></button>)}
        </div>
      </div>
      <div className="flex items-start gap-2 border-t border-[#e5eaf1] bg-[#fafbfd] px-7 py-4 text-[9px] leading-5 text-[#8a97a9]"><Info size={12} className="mt-1 shrink-0" />{region.documents === 0 ? "No documents matched the current source and keyword rules. This means missing observation, not zero discussion." : "Unique documents may mention multiple terms. Counts describe titles and public feed summaries only; not audience reach."}</div>
    </article>
  );
}

function FilterButton({ active, onClick, label }: { active: boolean; onClick: () => void; label: string }) {
  return <button onClick={onClick} aria-pressed={active} className={`rounded-[3px] px-3 py-1.5 text-[10px] transition ${active ? "bg-[#edf2ff] font-medium text-[#315ddd]" : "text-[#8290a3] hover:bg-[#f3f5f9]"}`}>{label}</button>;
}
