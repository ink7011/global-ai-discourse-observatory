"use client";

import { useState } from "react";
import { Header, Methodology } from "./components/Header";
import { Introduction } from "./components/Introduction";
import { RegionalObservation } from "./components/RegionalObservation";
import { KeywordDetail } from "./components/KeywordDetail";
import { Comparison } from "./components/Comparison";
import { SourceList, Footer } from "./components/SourceList";
import { EvidenceList } from "./components/EvidenceList";
import { ResearchAccess } from "./components/ResearchAccess";
import { getObservatoryData } from "../lib/data";
import history from "../public/data/history.json";
import runs from "../public/data/runs.json";
import type { HistoryIndex, Keyword, Region, WorkflowIndex } from "../lib/types";

export default function Home() {
  const { metadata, regions, documents } = getObservatoryData();
  const [selected, setSelected] = useState<{ keyword: Keyword; region: Region } | null>(null);
  const [aboutOpen, setAboutOpen] = useState(false);
  const selectComparisonKeyword = (id: string, region: Region) => {
    const keyword = regions[region].keywords.find((item) => item.id === id);
    if (keyword) setSelected({ keyword, region });
  };
  return (
    <>
      <Header onAbout={() => setAboutOpen(true)} />
      <main>
        <Introduction metadata={metadata} onSelect={(keyword) => setSelected({ keyword, region: "global" })} />
        <section id="regions" className="scroll-mt-24 bg-[#f0f3f8] py-[78px]">
          <div className="page-shell">
            <SectionHeading number="02" eyebrow="Regional observation" title={<>Two source regions.<br /><em className="text-[#315ddd]">Distinct conversations.</em></>} description="Observed public documents, grouped by source region and separately by source type. Every displayed term links to its underlying documents." />
            <div className="mt-12 grid gap-6 xl:grid-cols-2"><RegionalObservation region={regions.cn} onSelect={(keyword, region) => setSelected({ keyword, region })} /><RegionalObservation region={regions.global} onSelect={(keyword, region) => setSelected({ keyword, region })} /></div>
          </div>
        </section>
        <section id="comparison" className="page-shell scroll-mt-24 py-[92px]">
          <SectionHeading number="03" eyebrow="Cross-market comparison" title={<>A shared vocabulary.<br /><em className="text-[#315ddd]">An honest baseline.</em></>} description="Relative attention is shown only when both source regions meet the minimum sample. Current collection does not support a broad China–global conclusion." />
          <div className="mt-12"><Comparison cn={regions.cn} global={regions.global} onSelect={selectComparisonKeyword} /></div>
        </section>
        <EvidenceList documents={documents} entityMatchedDocuments={metadata.verifiedDocuments} />
        <section id="sources" className="section-rule scroll-mt-24 bg-[#f1f4f8] py-[78px]"><div className="page-shell"><SourceList metadata={metadata} /></div></section>
        <ResearchAccess history={history as HistoryIndex} runs={runs as WorkflowIndex} />
      </main>
      <Footer onAbout={() => setAboutOpen(true)} />
      {selected && <KeywordDetail keyword={selected.keyword} region={selected.region} onClose={() => setSelected(null)} />}
      <Methodology open={aboutOpen} onClose={() => setAboutOpen(false)} metadata={metadata} />
    </>
  );
}

function SectionHeading({ number, eyebrow, title, description }: { number: string; eyebrow: string; title: React.ReactNode; description: string }) {
  return <div className="grid gap-6 md:grid-cols-[1fr_2fr_1.25fr] md:items-end"><div className="flex items-center gap-3 self-start"><span className="font-mono text-[10px] text-[#315ddd]">{number}</span><span className="h-px w-7 bg-[#a5b4ce]" /><span className="eyebrow">{eyebrow}</span></div><h2 className="serif text-[clamp(32px,3.5vw,47px)] leading-[1.08] tracking-[-.025em]">{title}</h2><div><p className="text-[11px] leading-6 text-[#7a889b]">{description}</p><span className="demo-chip mt-4">OBSERVED · LIMITED PUBLIC SAMPLE</span></div></div>;
}
