import { CircleAlert, Clock3, Globe2, Rss, ShieldCheck } from "lucide-react";
import type { Snapshot } from "../../lib/types";
import { sourceTypeLabels } from "../../lib/types";

const candidateGroups = [
  { label: "Professional media", names: ["机器之心", "MIT Technology Review", "TechCrunch"], note: "Candidate only; no integration is claimed. QbitAI is listed in observed source status." },
  { label: "Official & research", names: ["Anthropic News", "Mistral AI News", "DeepSeek Official"], note: "Feed URLs not verified; no collection from guessed endpoints." },
  { label: "Developer communities", names: ["GitHub", "Hugging Face", "Reddit"], note: "Planned; not integrated in this phase." },
  { label: "Social platforms", names: ["X", "小红书", "WeChat Official Accounts", "知乎"], note: "Authorization / feasibility assessment required. X probe remains isolated." },
];

const statusLabel = { ok: "Collected", failed: "Failed", not_integrated: "Not integrated" };

export function SourceList({ metadata }: { metadata: Snapshot }) {
  return (
    <div className="grid gap-12 lg:grid-cols-[1fr_2fr]">
      <div><span className="eyebrow">Source coverage dashboard</span><h3 className="serif mt-4 text-[34px] leading-[1.15]">Honest coverage.<br /><em className="text-[#315ddd]">Visible limitations.</em></h3><p className="mt-5 text-[12px] leading-6 text-[#7b889a]">Only actual responses with source URLs enter the observed snapshot. Failed and unavailable sources remain visible rather than becoming zero-discussion claims.</p><div className="mt-7 grid grid-cols-3 border-y border-[#dfe5ee] py-5"><div><div className="serif text-[30px]">{metadata.integratedSources}</div><span className="text-[9px] text-[#8b98aa]">Enabled integrations</span></div><div><div className="serif text-[30px]">{metadata.activeSources}</div><span className="text-[9px] text-[#8b98aa]">Successful this run</span></div><div><div className="serif text-[30px]">{metadata.sources.length}</div><span className="text-[9px] text-[#8b98aa]">Configured sources</span></div></div><div className="mt-5 flex items-start gap-2 text-[10px] leading-5 text-[#927345]"><CircleAlert size={13} className="mt-[2px] shrink-0" />Latest collection: {metadata.lastSuccessfulUpdate.replace("T", " ").slice(0, 16)} UTC. Coverage is partial.</div></div>
      <div>
        <div className="grid border-l border-t border-[#dfe5ee] sm:grid-cols-2">{metadata.sources.map((source) => <div key={source.id} className="border-b border-r border-[#dfe5ee] bg-white p-6"><div className="flex items-center justify-between gap-3"><span className="eyebrow">{source.region === "cn" ? "CN SOURCES" : "GLOBAL SOURCES"}</span><span className={`rounded-[3px] border px-2 py-1 text-[8px] uppercase ${source.status === "ok" ? "border-[#b9d7ce] bg-[#f0f8f5] text-[#357763]" : "border-[#e3e7ed] text-[#8c98a9]"}`}>{statusLabel[source.status]}</span></div><h4 className="mt-5 text-[13px] font-medium">{source.name}</h4><div className="mt-4 flex items-center gap-2 text-[10px] text-[#65758b]"><span className={`size-[5px] rounded-full ${source.status === "ok" ? "bg-[#4e9b82]" : "bg-[#c4ccd7]"}`} />{sourceTypeLabels[source.sourceType]}<span className="ml-auto font-mono text-[#315ddd]">{source.documentCount} docs</span></div><p className="mt-5 border-t border-[#eef1f5] pt-3 text-[9px] leading-4 text-[#8290a2]">{source.error || source.notes}</p></div>)}</div>
        <div className="mt-8 grid gap-5 sm:grid-cols-2">{candidateGroups.map((group) => <div key={group.label} className="border-t border-[#d6dfe9] pt-4"><h4 className="text-[11px] font-medium text-[#687b92]">{group.label}</h4><div className="mt-3 flex flex-wrap gap-2">{group.names.map((name) => <span key={name} className="flex items-center gap-1.5 rounded-[3px] bg-[#e9eef5] px-2 py-1 text-[9px] text-[#7b8a9e]"><Clock3 size={9} />{name}</span>)}</div><p className="mt-3 text-[9px] leading-4 text-[#95a1b1]">{group.note}</p></div>)}</div>
      </div>
    </div>
  );
}

export function Footer({ onAbout }: { onAbout: () => void }) {
  return <footer className="mt-[100px] bg-[#17263f] text-white"><div className="page-shell py-14"><div className="flex flex-wrap items-start justify-between gap-8"><div><div className="eyebrow text-[#92a5c5]">A SHUAMONE INITIATIVE</div><h2 className="serif mt-5 text-[38px]">Mapping the global<br /><em className="text-[#a9c0fb]">AI discourse.</em></h2></div><div className="max-w-[390px] text-[11px] leading-6 text-[#a3b1c6]">An open-source foundation for long-term, comparable and auditable AI discourse research.<br /><br />Built for inquiry, not assumption.<br />Built for evidence, not noise.</div></div><div className="mt-14 flex flex-wrap items-center justify-between gap-5 border-t border-[#ffffff1a] pt-6 text-[9px] tracking-[.08em] text-[#8396b5]"><span>© 2026 SHUAMONE · GLOBAL AI DISCOURSE OBSERVATORY</span><div className="flex items-center gap-5"><button onClick={onAbout} className="flex items-center gap-1.5 hover:text-white"><ShieldCheck size={12} /> METHODOLOGY</button><a href="https://github.com/ink7011/global-ai-discourse-observatory" target="_blank" rel="noreferrer" className="flex items-center gap-1.5 hover:text-white"><Globe2 size={12} /> OPEN SOURCE · GITHUB</a><span className="flex items-center gap-1.5"><Rss size={12} /> PHASE 2 / OBSERVED</span></div></div></div></footer>;
}
