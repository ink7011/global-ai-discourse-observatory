"use client";

import { useState } from "react";
import { ArrowUpRight, Equal, MoveRight } from "lucide-react";
import { attentionGap } from "../../lib/analysis";
import type { Region, RegionalData } from "../../lib/types";

export function Comparison({ cn, global, onSelect }: { cn: RegionalData; global: RegionalData; onSelect: (keywordId: string, region: Region) => void }) {
  const [view, setView] = useState<"shared" | "cn" | "global">("shared");
  const rows = cn.keywords.map((keyword) => {
    const other = global.keywords.find((item) => item.id === keyword.id);
    const comparison = attentionGap(cn, global, keyword.id);
    return { keyword, other, ...comparison };
  }).filter((row) => row.other && row.cnShare !== undefined);
  const visible = [...rows].sort((a, b) => view === "shared" ? ((b.cnShare ?? 0) + (b.globalShare ?? 0)) - ((a.cnShare ?? 0) + (a.globalShare ?? 0)) : view === "cn" ? (b.gap ?? 0) - (a.gap ?? 0) : (a.gap ?? 0) - (b.gap ?? 0)).slice(0, 7);
  const maxShare = Math.max(...rows.flatMap((row) => [row.cnShare ?? 0, row.globalShare ?? 0]));
  if (!visible.length) {
    return <div className="grid gap-10 border-y border-[#dfe5ee] py-10 md:grid-cols-[1fr_1.4fr]"><div><span className="eyebrow">Comparison status</span><h3 className="serif mt-5 text-[34px]">Not enough comparable evidence.</h3></div><div><p className="text-[13px] leading-7 text-[#65758b]">China source region: <strong>{cn.documents}</strong> matched documents.<br />Global source region: <strong>{global.documents}</strong> matched documents.</p><p className="mt-4 text-[11px] leading-6 text-[#7c8b9e]">比较要求每一侧至少有 {cn.comparisonMinimumSample} 篇实体＋主题文档，且该区域采集到 Media 与 Community 两类来源空间证据。来源空间包括采集到的实体文档；来源没有匹配主题不等于没有采集。</p><div className="mt-4 grid grid-cols-2 gap-3">{[cn, global].map((region) => <div key={region.region} className="rounded-[4px] bg-[#f4f6fa] p-3"><span className="eyebrow">{region.region === "cn" ? "CN source space" : "Global source space"}</span><p className="mt-2 text-[10px] leading-5 text-[#708199]">{region.comparisonEvidence ? <>Media: {region.comparisonEvidence.sourceTypes.media ? "observed" : "not observed"}<br />Community: {region.comparisonEvidence.sourceTypes.community ? "observed" : "not observed"}</> : "Historical composition metadata not retained; status remains insufficient_data. No source coverage is inferred from missing fields."}</p></div>)}</div><p className="mt-4 text-[10px] leading-5 text-[#8c99aa]">保留空白，不以 DEMO 数据或来源结构差异推导中外舆论结论。</p><a href="#evidence" className="mt-6 inline-flex items-center gap-2 text-[11px] text-[#315ddd]">Inspect the available evidence <ArrowUpRight size={13} /></a></div></div>;
  }
  return (
    <div className="grid gap-14 lg:grid-cols-[1.7fr_1fr]">
      <div>
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#dce3ed] pb-4"><span className="eyebrow">Attention distribution · % of regional documents</span><div className="flex gap-4 text-[9px] text-[#7c8a9e]"><span className="flex items-center gap-1.5"><i className="h-[2px] w-4 bg-[#315ddd]" /> China</span><span className="flex items-center gap-1.5"><i className="h-[2px] w-4 bg-[#8ebbc6]" /> Global</span></div></div>
        <div>{visible.map((row) => <div key={row.keyword.id} className="grid grid-cols-[minmax(105px,1fr)_2.2fr_62px] items-center gap-5 border-b border-[#e5eaf1] py-[17px] sm:grid-cols-[150px_2fr_85px]"><button onClick={() => onSelect(row.keyword.id, "cn")} className="group text-left"><span className="text-[11px] text-[#354a67] group-hover:text-[#315ddd] sm:text-[12px]">{row.keyword.canonical}</span><span className="mt-1 block font-mono text-[8px] text-[#a2adbc]">{((row.gap ?? 0) * 100).toFixed(2)} pp gap</span></button><div className="space-y-[7px]"><ShareBar share={row.cnShare ?? 0} max={maxShare} color="#315ddd" /><ShareBar share={row.globalShare ?? 0} max={maxShare} color="#8ebbc6" /></div><div className="text-right font-mono text-[9px] leading-[1.8] text-[#7d8b9e]"><span className="block text-[#315ddd]">{((row.cnShare ?? 0) * 100).toFixed(2)}%</span><span className="block text-[#6e9ba7]">{((row.globalShare ?? 0) * 100).toFixed(2)}%</span></div></div>)}</div>
        <p className="mt-5 max-w-[650px] text-[10px] leading-5 text-[#8c99aa]">Attention Gap = CN Share − Global Share. Descriptive percentage points in this limited observed sample; not public attitudes or market share.</p>
      </div>
      <div>
        <div className="flex gap-1 rounded-[4px] bg-[#edf0f5] p-1">{([{ id: "shared", label: "Shared" }, { id: "cn", label: "China-specific" }, { id: "global", label: "Global-specific" }] as const).map((tab) => <button key={tab.id} onClick={() => setView(tab.id)} aria-pressed={view === tab.id} className={`flex-1 rounded-[3px] px-2 py-2 text-[10px] transition ${view === tab.id ? "bg-white text-[#315ddd] shadow-sm" : "text-[#7e8b9d]"}`}>{tab.label}</button>)}</div>
        <div className="mt-6 border-l-2 border-[#315ddd] pl-5"><span className="eyebrow">Observed distribution · limited sample</span><h3 className="serif mt-4 text-[26px] leading-[1.25]">Description,<br />not broad conclusions.</h3><p className="mt-4 text-[11px] leading-6 text-[#768499]">Current source composition is intentionally shown alongside the counts. Do not interpret source or language differences as inherent regional opinion.</p></div>
        <div className="mt-7 space-y-4">{visible.slice(0, 3).map((row) => <button key={row.keyword.id} onClick={() => onSelect(row.keyword.id, (row.gap ?? 0) > 0 ? "cn" : "global")} className="group flex w-full items-center gap-3 border-b border-[#e2e8f0] pb-3 text-left"><span className="text-[11px] text-[#4a5c74] group-hover:text-[#315ddd]">{row.keyword.canonical}</span><MoveRight size={12} className="text-[#9aabbe]" /><span className="ml-auto text-[10px] text-[#7d8b9e]">{Math.abs((row.gap ?? 0) * 100).toFixed(2)} pp</span><ArrowUpRight size={11} className="text-[#a1aebf]" /></button>)}</div>
        <div className="mt-7 flex items-center gap-2 text-[10px] text-[#8e9aab]"><Equal size={13} />Comparable only within the declared sample</div>
      </div>
    </div>
  );
}

function ShareBar({ share, max, color }: { share: number; max: number; color: string }) {
  return <div className="flex items-center gap-2"><div className="h-[5px] flex-1 overflow-hidden rounded-sm bg-[#edf1f6]"><div className="h-full rounded-sm" style={{ width: `${(share / max) * 100}%`, backgroundColor: color }} /></div></div>;
}
