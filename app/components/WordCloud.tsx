"use client";

import { useMemo, useState } from "react";
import type { Keyword } from "../../lib/types";

type PositionedWord = { keyword: Keyword; x: number; y: number; width: number; height: number; size: number };

export function WordCloud({ keywords, onSelect }: { keywords: Keyword[]; onSelect: (keyword: Keyword) => void }) {
  const [hovered, setHovered] = useState<PositionedWord | null>(null);
  const words = useMemo(() => layoutWords(keywords), [keywords]);
  if (!keywords.length) return <div className="grid h-[390px] place-items-center border border-dashed border-[#d7dfeb] text-center text-[12px] text-[#8a97aa]">No observed keywords for this source region.<br />Missing coverage is not zero discussion.</div>;
  return (
    <div className="relative h-[390px] w-full overflow-hidden" data-testid="word-cloud">
      <svg viewBox="0 0 600 390" className="size-full overflow-visible" role="group" aria-label="Interactive keyword cloud. Keyword size represents document count.">
        {words.map((word, index) => (
          <text
            key={word.keyword.id}
            x={word.x + word.width / 2}
            y={word.y + word.height / 2}
            textAnchor="middle"
            dominantBaseline="central"
            fontSize={word.size}
            fontFamily={index % 4 === 0 ? 'Georgia, "Songti SC", serif' : 'Arial, "PingFang SC", sans-serif'}
            fontWeight={index < 3 ? 500 : 400}
            fill={index < 3 ? "#315ddd" : index < 9 ? "#354b69" : "#738298"}
            className="cloud-word cursor-pointer"
            role="button"
            tabIndex={0}
            aria-label={`${word.keyword.canonical}, ${word.keyword.documentCount} documents. View details.`}
            onMouseEnter={() => setHovered(word)}
            onMouseLeave={() => setHovered(null)}
            onFocus={() => setHovered(word)}
            onBlur={() => setHovered(null)}
            onClick={() => onSelect(word.keyword)}
            onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); onSelect(word.keyword); } }}
          >{word.keyword.canonical}</text>
        ))}
      </svg>
      <div className="pointer-events-none absolute bottom-2 left-0 text-[9px] tracking-[.08em] text-[#99a5b5]">SIZE = DOCUMENT COUNT · CLICK TO INSPECT</div>
      {hovered && <div className="pointer-events-none absolute right-1 top-1 z-10 w-[190px] rounded-[4px] border border-[#dce3ee] bg-white p-3 shadow-[0_8px_30px_#1828400d]"><div className="serif text-[18px]">{hovered.keyword.canonical}</div><div className="mt-2 text-[10px] text-[#7c899b]">{hovered.keyword.documentCount} documents · {hovered.keyword.sourceCount} sources</div><div className="mt-2 text-[9px] text-[#6e829c]">{hovered.keyword.demo ? "DEMO fixture · no collected evidence" : "Observed titles / public summaries · inspect evidence"}</div></div>}
    </div>
  );
}

function layoutWords(keywords: Keyword[]): PositionedWord[] {
  const width = 600;
  const height = 390;
  const padding = 7;
  const occupied: { x: number; y: number; width: number; height: number }[] = [];
  const max = Math.max(...keywords.map((keyword) => keyword.documentCount));
  const min = Math.min(...keywords.map((keyword) => keyword.documentCount));
  const sorted = [...keywords].sort((a, b) => b.documentCount - a.documentCount).slice(0, 22);
  const result: PositionedWord[] = [];
  for (const keyword of sorted) {
    const normalized = (keyword.documentCount - min) / Math.max(1, max - min);
    const size = 13 + Math.sqrt(normalized) * 28;
    const textWidth = Array.from(keyword.canonical).reduce((total, char) => total + (char.charCodeAt(0) > 255 ? size : size * (char === " " ? .3 : /[A-Z]/.test(char) ? .64 : .54)), 0);
    const wordWidth = Math.min(430, textWidth) + 5;
    const wordHeight = size * 1.18;
    let found: PositionedWord | null = null;
    for (let step = 0; step < 380 && !found; step++) {
      const angle = step * .47;
      const radius = step * .82;
      const x = width / 2 + Math.cos(angle) * radius * 1.34 - wordWidth / 2;
      const y = height / 2 + Math.sin(angle) * radius * .77 - wordHeight / 2;
      const box = { x, y, width: wordWidth, height: wordHeight };
      if (x < 6 || y < 10 || x + wordWidth > width - 6 || y + wordHeight > height - 23) continue;
      if (occupied.every((other) => box.x + box.width + padding < other.x || other.x + other.width + padding < box.x || box.y + box.height + padding < other.y || other.y + other.height + padding < box.y)) {
        found = { keyword, ...box, size };
      }
    }
    if (found) {
      result.push(found);
      occupied.push(found);
    }
  }
  return result;
}
