import { ArrowDown, ArrowUpRight, CircleAlert, Database } from "lucide-react";
import type { Snapshot } from "../../lib/types";

export function Introduction({ metadata, onSelect }: { metadata: Snapshot; onSelect: (keyword: Snapshot["regions"]["global"]["keywords"][number]) => void }) {
  const topics = metadata.regions.global.keywords;
  return (
    <section id="top" className="page-shell pb-[70px] pt-[56px]">
      <div className="mb-10 flex flex-wrap items-center justify-between gap-4 border-b border-[#e1e6ed] pb-4">
        <div className="flex items-center gap-3"><span className="eyebrow text-[#315ddd]">Global AI Discourse Observatory</span><span className="h-px w-8 bg-[#cad3e0]" /><span className="text-[10px] text-[#8390a2]">Foundation models · China & Global</span></div>
        <span className="demo-chip"><Database size={11} /> OBSERVED PUBLIC SAMPLE</span>
      </div>
      <div className="grid min-w-0 items-center gap-14 lg:grid-cols-[1.35fr_1fr]">
        <div className="enter">
          <p className="mb-5 text-[11px] tracking-[.13em] text-[#738198]">AN OPEN-SOURCE INTELLIGENCE PLATFORM</p>
          <h1 className="serif text-[clamp(52px,6.2vw,94px)] leading-[.98] tracking-[-.055em]">Every conversation.<br />A wider <em className="font-normal text-[#315ddd]">perspective.</em></h1>
          <p className="mt-7 max-w-[590px] text-[14px] leading-7 text-[#66758a]">Mapping how the global AI industry is discussed, represented, and understood across markets. From public signals to structured, traceable observation.</p>
          <p className="mt-4 max-w-[530px] text-[12px] leading-6 text-[#8893a2]">一个持续观察全球 AI 产业公共话语的开源平台，分析不同市场的议题分布与叙事差异。</p>
          <div className="mt-8 flex flex-wrap gap-3"><a href="#regions" className="primary-button h-11 px-5 text-[12px]">Explore today&apos;s lens <ArrowDown size={14} /></a><a href="#sources" className="soft-button h-11 px-5 text-[12px]">How the data works <ArrowUpRight size={14} /></a></div>
        </div>
        <DiscourseGraphic />
      </div>
      <div className="mt-14 grid border-y border-[#e1e6ed] md:grid-cols-[1.2fr_2fr]">
        <div className="border-b border-[#e1e6ed] py-6 pr-8 md:border-b-0 md:border-r">
          <div className="eyebrow mb-4">Global top topics · {metadata.window.days} days</div>
          <div className="flex flex-wrap gap-x-4 gap-y-3">{topics.slice(0, 5).map((topic, index) => <button key={topic.id} onClick={() => onSelect(topic)} className="group flex items-baseline gap-2 text-left"><span className="font-mono text-[9px] text-[#99a4b5]">0{index + 1}</span><span className={`serif group-hover:text-[#315ddd] ${index === 0 ? "text-[23px]" : "text-[17px]"}`}>{topic.canonical}</span><ArrowUpRight size={11} className="text-[#a2adbc] group-hover:text-[#315ddd]" /></button>)}{!topics.length && <span className="text-[11px] text-[#7b889a]">No matched topics in this collection window.</span>}</div>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4">
          <Metric label="Observation date" value={metadata.observationDate} note="UTC collection window" />
          <Metric label="Entity-linked documents" value={String(metadata.verifiedDocuments)} note="Unique entity matches; topic subset is regional" />
          <Metric label="Active sources" value={String(metadata.activeSources)} note={`${metadata.integratedSources} enabled integrations`} />
          <Metric label="Data coverage" value="PARTIAL" note="Public sources only" highlight />
        </div>
      </div>
      <div className="mt-4 flex items-start gap-2 text-[11px] leading-5 text-[#8a6a40]"><CircleAlert size={13} className="mt-[3px] shrink-0" /><span>真实公开样本，非全量舆论监测。窗口为 {metadata.window.start.slice(0, 10)} 至 {metadata.window.end.slice(0, 10)}（UTC）。目前来源覆盖不完整；缺失采集不等于没有讨论。</span></div>
    </section>
  );
}

function Metric({ label, value, note, highlight }: { label: string; value: string; note: string; highlight?: boolean }) {
  return <div className="border-r border-[#e1e6ed] px-5 py-5 last:border-r-0"><div className="text-[10px] text-[#7a8798]">{label}</div><div className={`serif mt-2 text-[28px] ${highlight ? "text-[#a76d24]" : ""}`}>{value}</div><div className="mt-1 text-[9px] text-[#9aa4b2]">{note}</div></div>;
}

function DiscourseGraphic() {
  return (
    <div className="relative mx-auto h-[340px] w-full max-w-[440px] overflow-hidden rounded-[5px] bg-[#edf2fa]">
      <div className="absolute left-5 top-5 flex items-center gap-2 text-[9px] tracking-[.16em] text-[#60728c]"><span className="size-[5px] rounded-full bg-[#315ddd]" /> FOUR SIGNALS. ONE DISCOURSE.</div>
      <svg viewBox="0 0 440 340" className="size-full" role="img" aria-label="Four discourse source types connected across markets">
        <defs><radialGradient id="halo"><stop offset="0" stopColor="#b9c9ee" stopOpacity=".7" /><stop offset="1" stopColor="#edf2fa" stopOpacity="0" /></radialGradient></defs>
        <circle cx="222" cy="177" r="146" fill="url(#halo)" />
        {[56, 85, 115].map((radius) => <ellipse key={radius} cx="222" cy="177" rx={radius * 1.2} ry={radius} fill="none" stroke="#cbd6e8" strokeWidth=".7" strokeDasharray="3 5" />)}
        <path d="M87 176H357M222 48V303" stroke="#c5d2e7" strokeWidth=".7" />
        <path d="M115 113Q222 207 330 108M115 237Q222 143 330 237" fill="none" stroke="#90a9d8" strokeWidth="1" />
        <circle cx="222" cy="177" r="42" fill="#fff" stroke="#c3d0e8" />
        <circle cx="222" cy="177" r="30" fill="none" stroke="#e1e8f4" />
        <text x="222" y="173" textAnchor="middle" fill="#17263f" fontFamily="Georgia" fontSize="17">AI</text>
        <text x="222" y="191" textAnchor="middle" fill="#7b8ca5" fontSize="7" letterSpacing="1.4">DISCOURSE</text>
        <circle cx="115" cy="113" r="4" fill="#315ddd" /><circle cx="330" cy="108" r="4" fill="#78aebd" /><circle cx="115" cy="237" r="4" fill="#17263f" /><circle cx="330" cy="237" r="4" fill="#aab9d1" />
        <text x="90" y="94" fill="#596b86" fontSize="8" letterSpacing="1">SOCIAL</text><text x="306" y="89" fill="#596b86" fontSize="8" letterSpacing="1">MEDIA</text>
        <text x="83" y="258" fill="#596b86" fontSize="8" letterSpacing="1">OFFICIAL</text><text x="300" y="258" fill="#596b86" fontSize="8" letterSpacing="1">COMMUNITY</text>
        <text x="54" y="173" fill="#315ddd" fontSize="8" letterSpacing="1.2" transform="rotate(-90 54 173)">CHINA</text>
        <text x="387" y="187" fill="#315ddd" fontSize="8" letterSpacing="1.2" transform="rotate(90 387 187)">GLOBAL</text>
        <circle cx="163" cy="73" r="2" fill="#315ddd" /><circle cx="298" cy="286" r="2" fill="#315ddd" /><circle cx="355" cy="173" r="2" fill="#315ddd" /><circle cx="87" cy="174" r="2" fill="#315ddd" />
      </svg>
      <div className="absolute bottom-5 left-5 right-5 flex justify-between border-t border-[#d5dfed] pt-3 text-[9px] text-[#7c8ba0]"><span>PUBLIC DISCOURSE → STRUCTURED INSIGHT</span><span>01 / 03</span></div>
    </div>
  );
}
