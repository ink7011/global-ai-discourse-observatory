import { ArrowUpRight, BookOpen, Link2Off, X } from "lucide-react";
import type { Keyword, Region } from "../../lib/types";
import { sourceTypeChinese, sourceTypeLabels } from "../../lib/types";

export function KeywordDetail({ keyword, region, onClose }: { keyword: Keyword; region: Region; onClose: () => void }) {
  const realEvidence = keyword.evidence.filter((item) => !item.demo && item.url);
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-[#17263f]/25 p-0 backdrop-blur-[2px] sm:items-center sm:p-8" onClick={onClose}>
      <article className="scrollbar-thin max-h-[90vh] w-full max-w-[740px] overflow-y-auto rounded-t-[10px] bg-white p-7 shadow-2xl sm:rounded-[8px] sm:p-10" onClick={(event) => event.stopPropagation()} role="dialog" aria-modal="true" aria-label={`${keyword.canonical} keyword detail`}>
        <div className="flex items-center justify-between"><span className="demo-chip">{keyword.demo ? "DEMO · ILLUSTRATIVE KEYWORD" : "OBSERVED · RULE-MATCHED"}</span><button onClick={onClose} className="soft-button size-8" aria-label="Close keyword detail"><X size={15} /></button></div>
        <p className="eyebrow mt-9">{region === "cn" ? "China source region" : "Global source region"} · Canonical keyword</p>
        <h2 className="serif mt-3 text-[44px] tracking-[-.03em]">{keyword.canonical}</h2>
        <p className="mt-2 text-[12px] text-[#8491a4]">{keyword.aliases.join(" / ")}</p>
        <div className="mt-8 grid grid-cols-3 border-y border-[#e1e6ed] py-6"><DetailStat label="Document Count" value={keyword.documentCount} note="Unique documents" /><DetailStat label="Mention Count" value={keyword.mentionCount} note="Total occurrences" /><DetailStat label="Source Count" value={keyword.sourceCount} note="Distinct sources" /></div>
        <div className="mt-8 grid gap-8 sm:grid-cols-2">
          <div><p className="eyebrow">Matched entities</p><div className="mt-4 flex flex-wrap gap-2">{keyword.companies.length ? keyword.companies.map((company) => <span key={company} className="rounded-[3px] bg-[#f1f4f9] px-2.5 py-1.5 text-[10px] text-[#536781]">{company}</span>) : <span className="text-[11px] text-[#8390a2]">No additional named entity</span>}</div></div>
          <div><p className="eyebrow">Matched model aliases</p><p className="mt-4 text-[12px] leading-6 text-[#5b6c83]">{keyword.models.length ? keyword.models.join(" · ") : "No specific model alias detected"}</p></div>
        </div>
        <div className="mt-8"><p className="eyebrow">Source type distribution</p><div className="mt-4 grid grid-cols-4 gap-4">{(Object.keys(keyword.distribution) as (keyof typeof keyword.distribution)[]).map((source) => <div key={source}><div className="flex items-baseline justify-between"><span className="text-[10px] text-[#7a879a]">{sourceTypeLabels[source]}</span><span className="text-[12px] font-medium">{keyword.distribution[source]}</span></div><div className="bar-track mt-2"><div className="bar-fill" style={{ width: `${keyword.documentCount ? (keyword.distribution[source] / keyword.documentCount) * 100 : 0}%` }} /></div><span className="mt-1 block text-[9px] text-[#a0aab7]">{sourceTypeChinese[source]}</span></div>)}</div></div>
        {keyword.demo ? <div className="mt-9 rounded-[5px] border border-[#eadfc9] bg-[#fffaf1] p-5"><div className="flex items-center gap-2 text-[12px] font-medium text-[#8e632b]"><Link2Off size={15} /> Original evidence is intentionally unavailable</div><p className="mt-3 text-[11px] leading-6 text-[#947b55]">This isolated fixture demonstrates the evidence interface only. It is not used by the observed product page.</p></div> : <div className="mt-9 rounded-[5px] border border-[#dce5f2] bg-[#f8faff] p-5"><div className="flex items-center gap-2 text-[12px] font-medium text-[#315ddd]"><BookOpen size={15} /> Traceable source documents</div><p className="mt-3 text-[11px] leading-6 text-[#73839a]">规则匹配范围为标题和公开 Feed 摘要。以下为该词在当前来源过滤下的文档；点击可访问原始页面，不代表人工核验或情绪判断。</p><div className="mt-4 space-y-1">{realEvidence.map((item) => <a key={item.id} href={item.url ?? undefined} target="_blank" rel="noreferrer" className="group flex items-start gap-3 border-t border-[#e0e7f0] py-3 text-[11px] leading-5 text-[#526985]"><span className="flex-1 group-hover:text-[#315ddd]">{item.title}</span><span className="shrink-0 font-mono text-[9px] text-[#8b99ac]">{item.publishedAt.slice(0, 10)}</span><ArrowUpRight size={12} className="mt-1 shrink-0" /></a>)}</div></div>}
        <button onClick={onClose} className="primary-button mt-6 h-10 px-4 text-[11px]">Back to observation <ArrowUpRight size={13} /></button>
      </article>
    </div>
  );
}

function DetailStat({ label, value, note }: { label: string; value: number; note: string }) {
  return <div className="border-r border-[#e1e6ed] px-4 first:pl-0 last:border-r-0"><div className="text-[10px] text-[#7f8b9d]">{label}</div><div className="serif mt-2 text-[34px] text-[#315ddd]">{value}</div><div className="text-[9px] text-[#9aa5b5]">{note}</div></div>;
}
