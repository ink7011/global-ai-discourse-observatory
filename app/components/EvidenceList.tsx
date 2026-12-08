"use client";

import { useState } from "react";
import { ArrowUpRight, Download, FileCheck2, Search } from "lucide-react";
import { filterEvidence } from "../../lib/analysis";
import type { Evidence, SourceType } from "../../lib/types";
import { sourceTypeLabels } from "../../lib/types";

export function EvidenceList({ documents, entityMatchedDocuments }: { documents: Evidence[]; entityMatchedDocuments: number }) {
  const [query, setQuery] = useState("");
  const [source, setSource] = useState<SourceType | "all">("all");
  const [visibleCount, setVisibleCount] = useState(24);
  const filtered = filterEvidence(documents, query, source);
  const exportQuery = new URLSearchParams({ format: "csv" });
  if (query.trim()) exportQuery.set("q", query.trim());
  if (source !== "all") exportQuery.set("sourceType", source);
  return <section id="evidence" className="scroll-mt-24 border-t border-[#e1e6ed] bg-white py-[78px]"><div className="page-shell">
    <div className="grid gap-8 md:grid-cols-[1fr_2fr]"><div><span className="eyebrow">04 · Evidence ledger</span><h2 className="serif mt-5 text-[38px] leading-[1.12]">Every number.<br /><em className="text-[#315ddd]">A way back.</em></h2></div><div><p className="max-w-[570px] text-[12px] leading-6 text-[#7b889a]">检索已发布账本中的真实标题与原始链接。只使用标题与公开摘要进行匹配；链接用于人工复核，不表示认可原文观点或完成语义人工标注。</p><p className="mt-3 text-[10px] leading-5 text-[#93a0b0]">Published ledger: {documents.length} of {entityMatchedDocuments} entity-matched documents. Entity-only documents without a retained public ledger entry are not silently reconstructed.</p></div></div>
    <div className="mt-9 flex flex-wrap items-center gap-3 border-y border-[#dce4ee] py-4">
      <label className="flex min-w-0 flex-1 basis-[240px] items-center gap-2 rounded-[4px] border border-[#dce4ee] bg-[#fafbfd] px-3 py-2"><Search size={14} className="shrink-0 text-[#8b99aa]" /><span className="sr-only">Search evidence</span><input value={query} onChange={(event) => { setQuery(event.target.value); setVisibleCount(24); }} placeholder="Search title, source or entity…" className="min-w-0 flex-1 bg-transparent text-[12px] text-[#435874] outline-none placeholder:text-[#a0acbb]" /></label>
      <select aria-label="Evidence source type" value={source} onChange={(event) => { setSource(event.target.value as SourceType | "all"); setVisibleCount(24); }} className="rounded-[4px] border border-[#dce4ee] bg-white px-3 py-2 text-[11px] text-[#596b82]"><option value="all">All source types</option>{(Object.keys(sourceTypeLabels) as SourceType[]).map((type) => <option key={type} value={type}>{sourceTypeLabels[type]}</option>)}</select>
      <a href={`/api/v1/evidence?${exportQuery.toString()}`} download className="soft-button h-[35px] px-3 text-[10px]"><Download size={13} />Download filtered CSV</a>
      <span aria-live="polite" className="ml-auto text-[10px] text-[#8a98a9]">{filtered.length} results</span>
    </div>
    <div>{filtered.slice(0, visibleCount).map((document) => <a key={document.id} href={document.url ?? undefined} target="_blank" rel="noreferrer" className="group grid gap-2 border-b border-[#e7edf4] py-4 md:grid-cols-[90px_1fr_140px_20px] md:items-center"><span className="font-mono text-[9px] text-[#98a5b6]">{document.publishedAt.slice(0, 10)}</span><span className="text-[12px] leading-5 text-[#435874] group-hover:text-[#315ddd]">{document.title}</span><span className="flex items-center gap-2 text-[9px] text-[#8a99ad]"><FileCheck2 size={11} />{document.source}<span className="rounded-[3px] bg-[#f0f4f9] px-1.5 py-0.5">{sourceTypeLabels[document.sourceType]}</span></span><ArrowUpRight size={13} className="hidden text-[#a1afc0] group-hover:text-[#315ddd] md:block" /></a>)}{!filtered.length && <p className="py-8 text-[12px] text-[#8c99aa]">No retained published documents match this filter. This is not zero discussion.</p>}</div>
    {filtered.length > visibleCount && <button onClick={() => setVisibleCount((count) => count + 24)} className="soft-button mt-5 h-9 px-4 text-[11px]">Show more evidence</button>}
    <div className="mt-6 flex flex-wrap gap-x-5 gap-y-2 text-[10px] text-[#71839b]"><a href="/data/latest.json" download className="flex items-center gap-1.5 hover:text-[#315ddd]"><Download size={12} />Latest validated JSON</a><a href="/api/v1/evidence?limit=100" target="_blank" className="hover:text-[#315ddd]">Evidence JSON API ↗</a><a href="https://github.com/ink7011/global-ai-discourse-observatory/blob/main/data/dictionaries" target="_blank" rel="noreferrer" className="hover:text-[#315ddd]">Entity, topic and source dictionaries ↗</a></div>
  </div></section>;
}
