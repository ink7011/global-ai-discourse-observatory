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
import ecosystem from "../public/data/ecosystem/latest.json";

export default function Home() {
  const { metadata, regions, documents, reviewDocuments } = getObservatoryData();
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
            <div className="mt-12 grid gap-6 xl:grid-cols-2"><RegionalObservation region={regions.cn} reviewDocuments={reviewDocuments} onSelect={(keyword, region) => setSelected({ keyword, region })} /><RegionalObservation region={regions.global} reviewDocuments={reviewDocuments} onSelect={(keyword, region) => setSelected({ keyword, region })} /></div>
          </div>
        </section>
        <section id="comparison" className="page-shell scroll-mt-24 py-[92px]">
          <SectionHeading number="03" eyebrow="Cross-market comparison" title={<>A shared vocabulary.<br /><em className="text-[#315ddd]">An honest baseline.</em></>} description="Relative attention is shown only when both source regions meet the minimum sample. Current collection does not support a broad China–global conclusion." />
          <div className="mt-12"><Comparison cn={regions.cn} global={regions.global} onSelect={selectComparisonKeyword} /></div>
        </section>
        <EvidenceList documents={documents} entityMatchedDocuments={metadata.verifiedDocuments} />
        <section id="sources" className="section-rule scroll-mt-24 bg-[#f1f4f8] py-[78px]"><div className="page-shell"><SourceList metadata={metadata} /></div></section>
        <ResearchAccess history={history as HistoryIndex} runs={runs as WorkflowIndex} />
        <section id="ecosystem" className="section-rule bg-[#f7f8fa] py-[78px]">
          <div className="page-shell grid gap-8 md:grid-cols-[1fr_2fr]">
            <div>
              <span className="eyebrow">07 · Ecosystem evidence</span>
              <h2 className="serif mt-5 text-[38px] leading-[1.12]">A bounded slice.<br /><em className="text-[#315ddd]">Every claim sourced.</em></h2>
            </div>
            <div className="self-end">
              <p className="max-w-[570px] text-[12px] leading-6 text-[#7b889a]">Global AI Ecosystem Intelligence · R1 三样本有界证据切片。OpenAI、Alibaba/Qwen、DeepSeek 各一条模型发布链及公开项目维护证据；不是公司排名、完整知识图谱或持续采集。</p>
              <div className="mt-6 flex flex-wrap items-center gap-x-5 gap-y-3 border-t border-[#dce4ee] pt-5 text-[10px] text-[#75869b]">
                <span className="font-mono text-[#315ddd]">{ecosystem.staticRead.coverage.entityCount} entities · {ecosystem.staticRead.coverage.relationshipCount} relationships · {ecosystem.staticRead.coverage.eventCount} events · {ecosystem.staticRead.coverage.evidenceCount} evidence</span>
                <a href="/data/ecosystem/latest.json" target="_blank" className="text-[#315ddd] hover:underline">Read the evidence JSON ↗</a>
                <a href="/data/ecosystem/manifest.json" target="_blank" className="hover:text-[#315ddd]">Snapshot manifest ↗</a>
                <a href="https://github.com/ink7011/global-ai-discourse-observatory/blob/main/research/ecosystem/RESEARCH_DELIVERY.md" target="_blank" rel="noreferrer" className="hover:text-[#315ddd]">Method and limitations ↗</a>
              </div>
              <p className="mt-4 font-mono text-[9px] leading-5 text-[#927345]">OBSERVED {ecosystem.observationDate} · NOT INDEPENDENTLY HUMAN REVIEWED · INSUFFICIENT DATA FOR TRENDS OR COMPARISON</p>
            </div>
          </div>
        </section>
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
