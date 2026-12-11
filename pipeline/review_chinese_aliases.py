"""Isolated, read-only review of Chinese alias expansion (matching rules v2 candidate).

This script never collects data, never modifies production dictionaries, and never
writes a snapshot or a candidate collection. It only:

1. harvests real Han-character titles that are already persisted under data/;
2. replays the production deterministic matcher (analyze.match_document) with the
   current v1 dictionary and with a human-reviewed v2 candidate dictionary;
3. writes an auditable review JSON and CSV under data/review/.

Every proposed alias must be verbatim present in at least one persisted title.
Phrases observed but deliberately NOT adopted are recorded with their reasons.
"""
from __future__ import annotations

import copy
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline.processing.analyze import match_document  # noqa: E402

DICTIONARIES = ROOT / "data" / "dictionaries"
DATA = ROOT / "data"
REVIEW = DATA / "review"
OUT_JSON = REVIEW / "chinese-alias-expansion-2026-12-11.json"
OUT_CSV = REVIEW / "chinese-alias-expansion-2026-12-11.csv"
REVIEW_DATE = "2026-12-11"
HAN = re.compile(r"[\u3400-\u9fff]")

# Human-reviewed additions. Each alias must appear verbatim in a persisted title.
PROPOSED: list[dict[str, str]] = [
    {
        "termId": "agents",
        "alias": "Agent 能力",
        "rationale": "AI Agent 能力的明确中文表述；含 'Agent ' 前缀，不与泛化的上下文或模型能力混淆。",
        "boundary": "仅匹配精确短语 'Agent 能力'，不匹配裸 'Agent'、'上下文' 或 '模型能力'。",
        "misclassificationRisk": "low",
        "exampleTitle": "DeepSeek V3.2 正式版：强化 Agent 能力，融入思考推理",
    },
    {
        "termId": "agents",
        "alias": "Agent 上下文",
        "rationale": "标题描述 AI Agent 互操作／上下文打通，'Agent ' 前缀将其限定在 agents 主题。",
        "boundary": "不扩展为裸 '上下文'、'长上下文' 或 '上下文窗口'；long-context 与 context-engineering 词典保持独立。",
        "misclassificationRisk": "low_medium",
        "exampleTitle": "英伟达、微软、OpenAI 结盟打通 Agent 上下文！Anthropic 缺席",
    },
    {
        "termId": "reasoning",
        "alias": "思考推理",
        "rationale": "指向模型的思考／推理能力，与 inference 的 '推理计算'、'推理部署' 明确区分。",
        "boundary": "不扩展为裸 '推理'、'推理代码' 或 '推理效率'；reasoning 与 inference 的 distinct_from 边界不变。",
        "misclassificationRisk": "low",
        "exampleTitle": "DeepSeek V3.2 正式版：强化 Agent 能力，融入思考推理",
    },
]

# Observed phrases deliberately left out of the v2 candidate.
NOT_ADOPTED: list[dict[str, str]] = [
    {
        "observedPhrase": "生图 / 生图站",
        "exampleTitle": "[分享创造] 用 Gemini Neon 写了个生图站，生成的 UI 质感是真的强",
        "reason": "图像生成是单模态生成任务，不等于 multimodal（多模态／视觉语言）。词典没有 image-generation 主题。",
        "suggestedAction": "作为新主题 term 单独立项评审，不塞入现有别名。",
    },
    {
        "observedPhrase": "预训练",
        "exampleTitle": "与听证会撞期，黄仁勋或缺席 GTC 大会；苹果推出 5 款（RED）新品；Anthropic 推迟新模型预训练六周｜极客早知道",
        "reason": "pretraining 与 fine-tuning（微调）是不同阶段；词典没有 pretraining 主题。",
        "suggestedAction": "作为新主题 term 单独立项评审。",
    },
    {
        "observedPhrase": "实测",
        "exampleTitle": "GLM-5.4 实测：Loop 给大模型带来了什么",
        "reason": "'实测' 过于宽泛，无法保证等同 benchmark 的 '模型评测／基准测试'。",
        "suggestedAction": "保留为人工判读案例，不自动扩别名。",
    },
    {
        "observedPhrase": "推理代码",
        "exampleTitle": "苹果折叠屏手机问题持续，维修零件短缺；DeepSeek 开源昇腾生产级推理代码；「手搓」入选年度流行语｜极客早知道",
        "reason": "介于 reasoning（推理能力）与 inference（推理计算／部署）之间，边界模糊。",
        "suggestedAction": "维持 distinct_from 边界，不扩别名。",
    },
    {
        "observedPhrase": "缓存 / 命中",
        "exampleTitle": "谷歌 Gemini 4 Neon缓存搬上SSD：免费存储12小时，命中直接打0.5折",
        "reason": "属 KV cache／推理基础设施语义，但裸 '缓存' 过泛，且 efficiency/inference 中文别名未覆盖该表述。",
        "suggestedAction": "需专门术语与人工判读，不自动扩别名。",
    },
    {
        "observedPhrase": "大模型",
        "exampleTitle": "GLM-5.4 实测：Loop 给大模型带来了什么",
        "reason": "泛词，加进 foundation-models 会把几乎全部 AI 标题误归该主题，违反 Data Accuracy > Source Coverage。",
        "suggestedAction": "作为主题缺口记录，不扩别名。",
    },
]


def harvest_titles() -> dict[str, str]:
    """Return unique real Han titles mapped to the first file where they appear."""
    titles: dict[str, str] = {}
    for path in sorted(DATA.rglob("*")):
        if not path.is_file() or path.suffix not in {".json", ".csv"}:
            continue
        if REVIEW in path.parents and path.name.startswith("chinese-alias-expansion-"):
            continue
        found: list[str] = []
        try:
            if path.suffix == ".json":
                payload = json.loads(path.read_text(encoding="utf-8"))
                stack: list[Any] = [payload]
                while stack:
                    item = stack.pop()
                    if isinstance(item, dict):
                        if isinstance(item.get("title"), str):
                            found.append(item["title"])
                        stack.extend(item.values())
                    elif isinstance(item, list):
                        stack.extend(item)
            else:
                with path.open(newline="", encoding="utf-8") as handle:
                    found = [
                        row.get("Title") or row.get("title") or ""
                        for row in csv.DictReader(handle)
                    ]
        except (OSError, ValueError, UnicodeError, json.JSONDecodeError):
            continue
        for title in found:
            if HAN.search(title):
                titles.setdefault(title, str(path.relative_to(ROOT)))
    return titles


def build_v2(v1: dict[str, Any]) -> dict[str, Any]:
    v2 = copy.deepcopy(v1)
    v2["version"] = "2.0-candidate"
    v2["review_status"] = "human_reviewed_isolated_candidate_not_published"
    by_id = {term["id"]: term for term in v2["terms"]}
    for proposal in PROPOSED:
        term = by_id[proposal["termId"]]
        if proposal["alias"] not in term["aliases"]:
            term["aliases"].append(proposal["alias"])
    return v2


def match(title: str, entities: list[dict[str, Any]], dictionary: dict[str, Any]) -> dict[str, Any]:
    return match_document(
        {"title": title, "text": "", "text_scope": "title_only"},
        entities,
        dictionary,
    )


def validate_output_path(path: Path) -> Path:
    resolved = path.resolve()
    if not resolved.is_relative_to(REVIEW.resolve()) or resolved.suffix not in {".json", ".csv"}:
        raise ValueError("Review output must stay under data/review/ as JSON or CSV")
    return resolved


def main() -> None:
    entities = json.loads((DICTIONARIES / "entities.json").read_text(encoding="utf-8"))
    v1 = json.loads((DICTIONARIES / "aliases.json").read_text(encoding="utf-8"))
    v2 = build_v2(v1)
    titles = harvest_titles()

    # Every proposed alias and every observed phrase must be grounded in a real title.
    corpus = set(titles)
    for proposal in PROPOSED:
        if proposal["alias"] not in proposal["exampleTitle"] or proposal["exampleTitle"] not in corpus:
            raise ValueError(f"Ungrounded proposal: {proposal['alias']}")
    for item in NOT_ADOPTED:
        if item["exampleTitle"] not in corpus:
            raise ValueError(f"Ungrounded non-adopted observation: {item['observedPhrase']}")

    comparison = []
    for title, source in titles.items():
        before = match(title, entities, v1)
        after = match(title, entities, v2)
        comparison.append({
            "title": title,
            "sourceFile": source,
            "v1": {"entityIds": before["entity_ids"], "keywordIds": before["keyword_ids"]},
            "v2": {"entityIds": after["entity_ids"], "keywordIds": after["keyword_ids"]},
            "newKeywordIds": sorted(set(after["keyword_ids"]) - set(before["keyword_ids"])),
            "newlyEntityAndTopicMatched": bool(before["entity_ids"] and not before["keyword_ids"]
                                               and after["entity_ids"] and after["keyword_ids"]),
        })

    v1_both = [row for row in comparison if row["v1"]["entityIds"] and row["v1"]["keywordIds"]]
    v2_both = [row for row in comparison if row["v2"]["entityIds"] and row["v2"]["keywordIds"]]
    v1_topics = Counter(k for row in comparison for k in row["v1"]["keywordIds"])
    v2_topics = Counter(k for row in comparison for k in row["v2"]["keywordIds"])

    report = {
        "schemaVersion": "1.0",
        "audit": "chinese_alias_expansion",
        "reviewDate": REVIEW_DATE,
        "status": "locally_validated_isolated_candidate_not_published",
        "baseline": {
            "dictionary": "data/dictionaries/aliases.json",
            "version": v1["version"],
            "reviewStatus": v1["review_status"],
            "matchingScope": v1["matching_scope"],
            "matcher": f"pipeline/processing/analyze.py:match_document ({v1.get('matchingRuleVersion', 'deterministic_rules_v1')})",
        },
        "candidate": {
            "version": v2["version"],
            "reviewStatus": v2["review_status"],
            "termCount": len(v2["terms"]),
            "addedAliasCount": sum(
                len(term["aliases"]) - len(next(t for t in v1["terms"] if t["id"] == term["id"])["aliases"])
                for term in v2["terms"]
            ),
            "dictionary": v2,
        },
        "corpus": {
            "uniqueHanTitles": len(titles),
            "titles": [{"title": t, "sourceFile": s} for t, s in titles.items()],
            "scope": "Han-character titles already persisted under data/ across snapshots, review files, ecosystem samples and adjudication CSVs.",
            "limitation": "Unmatched raw Chinese titles were never persisted by the production pipeline; this corpus is NOT the full collected Chinese title set and is NOT the 2026-12-10 snapshot CN document set.",
        },
        "proposedAliases": [
            {**p, "sourceFile": titles[p["exampleTitle"]], "decision": "adopt_in_v2_candidate"}
            for p in PROPOSED
        ],
        "observedButNotAdopted": [
            {**item, "sourceFile": titles[item["exampleTitle"]], "decision": "not_adopted"}
            for item in NOT_ADOPTED
        ],
        "v1VsV2": {
            "entityAndTopicDocuments": {"v1": len(v1_both), "v2": len(v2_both)},
            "visibleTopicIds": {"v1": sorted(v1_topics), "v2": sorted(v2_topics)},
            "newEntityAndTopicDocuments": [
                {"title": r["title"], "sourceFile": r["sourceFile"], "newKeywordIds": r["newKeywordIds"]}
                for r in comparison if r["newlyEntityAndTopicMatched"]
            ],
            "perTitle": comparison,
            "notEquivalentToSnapshotCNDocuments": True,
            "fullRecallGainNotMeasurable": True,
            "reason": "Only matched documents are persisted; unmatched Chinese titles cannot be replayed, so this comparison measures the persisted corpus only, not the live collection or the published website.",
        },
        "boundaries": [
            "No new collection, request, credentials, robots or access-control bypass of any kind.",
            "Production dictionary data/dictionaries/aliases.json is NOT modified; v2 remains an isolated candidate.",
            "The immutable 2026-12-10 snapshot, public/data, the daily workflow and the deployed site are NOT modified.",
            "No DEMO, synthetic or inferred titles are used; every alias is grounded in a persisted real title.",
            "Alias expansion changes deterministic matching recall only; it does not prove adoption, influence, sentiment or represent public opinion.",
            "comparison status remains insufficient_data until CN has at least 10 entity/topic documents and both media and community source-space evidence.",
        ],
    }

    out_json = validate_output_path(OUT_JSON)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    out_csv = validate_output_path(OUT_CSV)
    fields = ["decision", "termId", "alias", "rationale", "boundary", "misclassificationRisk",
              "observedPhrase", "exampleTitle", "sourceFile", "reason", "suggestedAction"]
    with out_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in report["proposedAliases"]:
            writer.writerow({k: row.get(k, "") for k in fields})
        for row in report["observedButNotAdopted"]:
            writer.writerow({k: row.get(k, "") for k in fields})

    print(f"corpus={len(titles)} Han titles; v1 entity+topic={len(v1_both)}; v2 entity+topic={len(v2_both)}")
    print("new matches:", [r["title"][:60] for r in comparison if r["newlyEntityAndTopicMatched"]])
    print("wrote", out_json.relative_to(ROOT), "and", out_csv.relative_to(ROOT))


if __name__ == "__main__":
    main()
