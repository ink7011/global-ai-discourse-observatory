import { ArrowUpRight, Database, Menu, X } from "lucide-react";
import type { Snapshot } from "../../lib/types";

export function Header({ onAbout }: { onAbout: () => void }) {
  return (
    <header className="sticky top-0 z-40 border-b border-[#e1e6ed] bg-[#f7f8fa]/95 backdrop-blur-md">
      <div className="page-shell flex h-[74px] items-center justify-between">
        <a href="#top" className="flex items-center gap-3" aria-label="Observatory home">
          <span className="grid size-8 grid-cols-2 gap-[3px] rounded-full border border-[#acb9ce] p-[6px]" aria-hidden="true">
            <i className="rounded-full bg-[#315ddd]" /><i className="rounded-full border border-[#315ddd]" />
            <i className="rounded-full border border-[#315ddd]" /><i className="rounded-full bg-[#315ddd]" />
          </span>
          <span>
            <span className="block text-[13px] font-semibold tracking-[.12em]">OBSERVATORY</span>
            <span className="mt-[3px] block text-[8px] tracking-[.18em] text-[#778396]">A SHUAMONE INITIATIVE</span>
          </span>
        </a>
        <nav className="hidden items-center gap-8 text-[12px] text-[#59687c] md:flex" aria-label="Main navigation">
          <a href="#regions" className="transition hover:text-[#315ddd]">Regional discourse</a>
          <a href="#comparison" className="transition hover:text-[#315ddd]">Cross-market</a>
          <a href="#sources" className="transition hover:text-[#315ddd]">Data sources</a>
          <a href="#research" className="transition hover:text-[#315ddd]">Research access</a>
          <a href="#ecosystem" className="transition hover:text-[#315ddd]">Ecosystem slice</a>
          <button onClick={onAbout} className="transition hover:text-[#315ddd]">Methodology</button>
        </nav>
        <div className="flex items-center gap-4">
          <span className="hidden text-[10px] tracking-[.1em] text-[#7b8798] lg:block">OPEN RESEARCH · MINIMUM MVP</span>
          <button onClick={onAbout} className="soft-button h-9 shrink-0 px-3 text-[11px]"><Database size={13} /><span className="hidden sm:inline">About the data</span><span className="sm:hidden">Data</span><ArrowUpRight size={13} /></button>
          <button className="p-1 md:hidden" onClick={onAbout} aria-label="Open methodology"><Menu size={19} /></button>
        </div>
      </div>
    </header>
  );
}

export function Methodology({ open, onClose, metadata }: { open: boolean; onClose: () => void; metadata: Snapshot }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-[#14233b]/20 backdrop-blur-[2px]" onClick={onClose}>
      <aside className="scrollbar-thin h-full w-full max-w-[480px] overflow-y-auto bg-[#fff] p-8 shadow-2xl sm:p-12" onClick={(event) => event.stopPropagation()} role="dialog" aria-modal="true" aria-label="Methodology and limitations">
        <div className="flex items-center justify-between"><span className="eyebrow">The fine print</span><button onClick={onClose} className="soft-button size-9" aria-label="Close methodology"><X size={16} /></button></div>
        <h2 className="serif mt-12 text-[42px] leading-[1.08]">A lens on discourse.<br /><em className="text-[#315ddd]">Not a mirror of society.</em></h2>
        <p className="mt-6 text-[13px] leading-7 text-[#66748a]">This project studies accessible public discourse. It does not measure the opinions of entire populations, real-world impact, or positive and negative sentiment.</p>
        <div className="mt-10 space-y-7 border-t border-[#e1e6ed] pt-8">
          {[
            ["01", "Keep the source in view", "Official communications, media reporting, social posts and developer discussions remain distinct. They are not interchangeable forms of public opinion."],
            ["02", "Counts, not impressions", "Document Count measures unique documents containing a term. Mention Count measures occurrences. Neither measures social influence."],
            ["03", "Absence is not zero", "A failed or unintegrated source means missing data, not no discussion. Small or incomplete samples must not support broad conclusions."],
            ["04", "An auditable foundation", "Statistics are deterministic. LLMs may assist classification or summaries, but never invent frequencies or alter verified counts."],
          ].map(([number, title, text]) => <div key={number} className="flex gap-5"><span className="mt-1 font-mono text-[10px] text-[#315ddd]">{number}</span><div><h3 className="text-[14px] font-medium">{title}</h3><p className="mt-2 text-[12px] leading-6 text-[#788396]">{text}</p></div></div>)}
        </div>
        <div className="mt-10 rounded-[5px] bg-[#eef4fc] p-5 text-[12px] leading-6 text-[#526b8b]"><Database className="mb-3" size={18} /><strong>Current status: minimum MVP / observed public sample.</strong><br />{metadata.activeSources} sources responded successfully; {metadata.verifiedDocuments} documents matched at least one target entity in the {metadata.window.days}-day UTC window. Regional topic counts use the narrower entity-and-topic intersection. Sources, evidence links and matching limitations remain visible. Human annotation is not required for this minimum loop; rule output is not human-reviewed ground truth.</div>
        <a href="https://docs.x.com/x-api/getting-started/pricing" target="_blank" rel="noreferrer" className="mt-8 flex items-center justify-between border-b border-[#e1e6ed] pb-4 text-[12px] hover:text-[#315ddd]">Official X API pricing reference <ArrowUpRight size={14} /></a>
      </aside>
    </div>
  );
}
