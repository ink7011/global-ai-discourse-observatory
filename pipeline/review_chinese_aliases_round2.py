"""Round-2 isolated Chinese alias review using the 2026-12-11 observed snapshot.

Read-only: harvests the CN review titles that are now persisted in the immutable
12-11 snapshot, replays the production deterministic matcher with dictionary v2
and a human-reviewed v3 candidate, and writes an audit JSON/CSV under data/review/.
It does not collect, publish, or modify the immutable snapshot.
"""
from __future__ import annotations

import copy
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline.processing.analyze import match_document  # noqa: E402

DICT = ROOT / "data" / "dictionaries" / "aliases.json"
SNAPSHOT = ROOT / "data" / "snapshots" / "2026-12-11.json"
REVIEW = ROOT / "data" / "review"
OUT_JSON = REVIEW / "chinese-alias-expansion-round2-2026-12-11.json"
OUT_CSV = REVIEW / "chinese-alias-expansion-round2-2026-12-11.csv"

PROPOSED: list[dict[str, str]] = [
    {
        "termId": "coding",
        "alias": "AI 写代码",
        "rationale": "明确描述 AI 辅助编程；精确短语含 'AI ' 前缀，不与一般软件开发或代码托管混淆。",
        "boundary": "不匹配裸 '写代码'、'代码' 或 'Git'；coding 与 tool-use、deployment 保持独立。",
        "misclassificationRisk": "low",
        "exampleTitle": "Anthropic 换掉 Git，OpenAI 重做 Git 后端：AI 写代码越来越快，Git 还能跟上吗？",
    },
    {
        "termId": "agents",
        "alias": "企业级 Agent",
        "rationale": "标题描述厂商开放企业级 AI Agent；精确短语避免裸 'Agent' 与裸 '企业级' 的泛化。",
        "boundary": "不匹配裸 'Agent'、'插件' 或 '企业级'；enterprise 主题需另按 '企业应用/产业落地' 判断。",
        "misclassificationRisk": "low_medium",
        "exampleTitle": "谷歌全面放开企业级 Agent，把 OpenAI 和 Claude 变成自家插件",
    },
    {
        "termId": "benchmark",
        "alias": "跑分",
        "rationale": "中文 AI 模型评测的常用表述，与 '模型评测/基准测试' 同义；标题语境为模型能力对比。",
        "boundary": "可能匹配手机/硬件跑分标题；标注为 medium 风险，需在下一轮抽样人工检查误匹配，不扩展为 '实测'。",
        "misclassificationRisk": "medium",
        "exampleTitle": "跑分不及GPT Image 2.6，但网友实测发现 Nano Banana 3 更有生产力",
    },
]

NOT_ADOPTED: list[dict[str, str]] = [
    {
        "observedPhrase": "上云 / 迁移 / 备份",
        "exampleTitle": "Claude 写了 800 行脚本完成迁移，备份却挂了 48 小时：Yelp 复盘 EKS 上云的隐藏风险",
        "reason": "deployment 中文别名是 '本地部署/私有化部署'，'上云' 语义相反；迁移与备份属运维事件而非模型部署。",
        "suggestedAction": "不作为 deployment 别名。",
    },
    {
        "observedPhrase": "429 / 中转链路 / token 用量",
        "exampleTitle": "[程序员] 中转链路通过 cli-proxy-api 接入 Antigravity 调 Gemini 一直报 429，求排查思路",
        "reason": "属 API 限流与使用量问题，efficiency/inference 中文别名未覆盖，且裸数字与缩写易误匹配。",
        "suggestedAction": "需专门术语与人工判读。",
    },
    {
        "observedPhrase": "猝死 / 注冊 / 风控",
        "exampleTitle": "[Claude] Claude、Claude Team 注冊、风控、使用心得",
        "reason": "账号与服务可用性话题，不对应任何现有主题 term。",
        "suggestedAction": "记录为社区话题缺口，不扩别名。",
    },
]


def main() -> None:
    v2 = json.loads(DICT.read_text(encoding="utf-8"))
    v3 = copy.deepcopy(v2)
    v3["version"] = "3.0-candidate"
    v3["review_status"] = "human_reviewed_chinese_alias_expansion_round2_2026-12-11"
    v3["matchingRuleVersion"] = "deterministic_rules_v3"
    by_id = {term["id"]: term for term in v3["terms"]}
    for item in PROPOSED:
        if item["alias"] not in by_id[item["termId"]]["aliases"]:
            by_id[item["termId"]]["aliases"].append(item["alias"])

    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    corpus = [{"title": d["title"], "sourceId": d["sourceId"], "sourceFile": "data/snapshots/2026-12-11.json"}
              for d in snapshot["reviewDocuments"] if d["region"] == "cn"]
    known = {row["title"] for row in corpus}
    for item in PROPOSED + NOT_ADOPTED:
        if item["exampleTitle"] not in known or (item.get("alias") and item["alias"] not in item["exampleTitle"]):
            raise ValueError(f"Ungrounded review item: {item}")

    entities = json.loads((ROOT / "data" / "dictionaries" / "entities.json").read_text(encoding="utf-8"))
    def match(title: str, dictionary: dict) -> dict:
        return match_document({"title": title, "text": "", "text_scope": "title_only"}, entities, dictionary)

    comparison = []
    for row in corpus:
        before, after = match(row["title"], v2), match(row["title"], v3)
        comparison.append({**row,
                           "v2": {"entityIds": before["entity_ids"], "keywordIds": before["keyword_ids"]},
                           "v3": {"entityIds": after["entity_ids"], "keywordIds": after["keyword_ids"]},
                           "newKeywordIds": sorted(set(after["keyword_ids"]) - set(before["keyword_ids"])),
                           "newlyEntityAndTopicMatched": bool(before["entity_ids"] and not before["keyword_ids"]
                                                              and after["entity_ids"] and after["keyword_ids"])})
    v2_both = [r for r in comparison if r["v2"]["entityIds"] and r["v2"]["keywordIds"]]
    v3_both = [r for r in comparison if r["v3"]["entityIds"] and r["v3"]["keywordIds"]]
    v2_topics = Counter(k for r in comparison for k in r["v2"]["keywordIds"])
    v3_topics = Counter(k for r in comparison for k in r["v3"]["keywordIds"])

    report = {
        "schemaVersion": "1.0", "audit": "chinese_alias_expansion_round2",
        "reviewDate": "2026-12-11", "status": "locally_validated_isolated_candidate_not_published",
        "baseline": {"dictionary": "data/dictionaries/aliases.json", "version": v2["version"],
                     "matchingRuleVersion": v2.get("matchingRuleVersion"),
                     "matcher": "pipeline/processing/analyze.py:match_document"},
        "candidate": {"version": v3["version"], "reviewStatus": v3["review_status"],
                      "matchingRuleVersion": v3["matchingRuleVersion"], "termCount": len(v3["terms"]),
                      "addedAliasCount": sum(len(t["aliases"]) - len(next(x for x in v2["terms"] if x["id"] == t["id"])["aliases"]) for t in v3["terms"]),
                      "dictionary": v3},
        "corpus": {"source": "data/snapshots/2026-12-11.json reviewDocuments where region=cn",
                   "uniqueCnTitles": len(corpus),
                   "scope": "Real Chinese-source entity-matched titles persisted by the 12-11 observation; title-only matching, no public summary replay.",
                   "limitation": "Unmatched raw Chinese titles are still not persisted; this is the entity-matched CN subset, not the full collected Chinese title set."},
        "proposedAliases": [{**p, "sourceFile": "data/snapshots/2026-12-11.json", "decision": "adopt_in_v3_candidate"} for p in PROPOSED],
        "observedButNotAdopted": [{**n, "sourceFile": "data/snapshots/2026-12-11.json", "decision": "not_adopted"} for n in NOT_ADOPTED],
        "v2VsV3": {"entityAndTopicDocuments": {"v2": len(v2_both), "v3": len(v3_both)},
                   "visibleTopicIds": {"v2": sorted(v2_topics), "v3": sorted(v3_topics)},
                   "newEntityAndTopicDocuments": [{"title": r["title"], "newKeywordIds": r["newKeywordIds"]} for r in comparison if r["newlyEntityAndTopicMatched"]],
                   "perTitle": comparison,
                   "notEquivalentToPublishedSnapshot": True,
                   "reason": "The 12-11 snapshot is immutable and was generated with v2. These figures measure the persisted CN entity-matched subset only and predict, but do not alter, the next observation."},
        "boundaries": [
            "No new collection, credentials, robots or access-control bypass.",
            "The immutable 12-11 snapshot, public/data, latest and history are NOT modified by this review.",
            "v3 takes effect only for the next dated observation produced by the daily workflow.",
            "No DEMO, synthetic or inferred titles; every alias is verbatim present in a persisted real title.",
            "'跑分' carries medium misclassification risk and requires sampled human review in the next round.",
            "comparison remains insufficient_data until CN has at least 10 entity/topic documents and both media and community source-space evidence.",
        ],
        "reproduction": "python3 pipeline/review_chinese_aliases_round2.py (replays analyze.match_document on the 12-11 CN review titles)",
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = ["decision", "termId", "alias", "rationale", "boundary", "misclassificationRisk", "observedPhrase", "exampleTitle", "sourceFile", "reason", "suggestedAction"]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in report["proposedAliases"] + report["observedButNotAdopted"]:
            writer.writerow({k: row.get(k, "") for k in fields})
    print(f"corpus={len(corpus)} CN titles; v2 entity+topic={len(v2_both)}; v3 entity+topic={len(v3_both)}")
    print("new matches:", [r["title"][:70] for r in comparison if r["newlyEntityAndTopicMatched"]])
    print("wrote", OUT_JSON.name, "and", OUT_CSV.name)


if __name__ == "__main__":
    main()
