"""Transparent, rule-based entity and keyword matching. No LLM-generated counts."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any

SOURCE_TYPES = ("social", "media", "official", "community")


def contains_alias(text: str, alias: str) -> list[tuple[int, int]]:
    """Unicode Chinese substrings; ASCII aliases require token boundaries."""
    if re.search(r"[\u3400-\u9fff]", alias):
        pattern = re.escape(alias.casefold())
    else:
        pattern = rf"(?<![a-z0-9]){re.escape(alias.casefold())}(?![a-z0-9])"
    return [(match.start(), match.end()) for match in re.finditer(pattern, text.casefold())]


def merge_spans(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    merged: list[list[int]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]


def match_document(document: dict[str, Any], entities: list[dict[str, Any]], dictionary: dict[str, Any]) -> dict[str, Any]:
    text = document["title"] if document.get("text_scope") == "title_only" else f"{document['title']}\n{document['text']}"
    fields = {"title": document["title"]} if document.get("text_scope") == "title_only" else {"title": document["title"], "text": document.get("text", "")}
    matched_entities = []
    entity_matches: dict[str, dict[str, Any]] = {}
    if document.get("owner_entity"):
        matched_entities.append(document["owner_entity"])
        entity_matches[document["owner_entity"]] = {
            "matchedAliases": [], "fields": [], "matchBasis": "verified_owner_entity"
        }
    for entity in entities:
        spans_by_field = {
            field: [
                span for alias in entity.get("match_aliases", [])
                for span in contains_alias(fields.get(field, ""), alias)
            ]
            for field in fields
        }
        if [
            span for field in fields
            for alias in entity.get("match_exclusions", [])
            for span in contains_alias(fields.get(field, ""), alias)
        ]:
            continue
        matched_fields = [field for field in fields if spans_by_field[field]]
        if matched_fields:
            if entity["id"] not in matched_entities:
                matched_entities.append(entity["id"])
            entity_matches[entity["id"]] = {
                "matchedAliases": sorted({
                    alias for alias in entity.get("match_aliases", [])
                    if any(contains_alias(fields.get(field, ""), alias) for field in matched_fields)
                }),
                "fields": matched_fields, "matchBasis": "alias_in_visible_text"
            }
    matched_terms, keyword_matches = [], {}
    for term in dictionary["terms"]:
        spans = [span for alias in term["aliases"] for span in contains_alias(text, alias)]
        spans = merge_spans(spans)
        if spans:
            matched_terms.append(term["id"])
            keyword_matches[term["id"]] = {
                "mentions": len(spans),
                "matched_aliases": sorted({alias for alias in term["aliases"] if contains_alias(text, alias)}),
                "fields": [
                    field for field in fields
                    if any(contains_alias(fields[field], alias) for alias in term["aliases"])
                ],
            }
    return {
        "entity_ids": matched_entities,
        "entity_matches": entity_matches,
        "keyword_ids": matched_terms,
        "keyword_matches": keyword_matches,
        "match_method": dictionary.get("matchingRuleVersion", "deterministic_rules_v1"),
        "review_status": "rules_applied_not_human_reviewed",
    }


def evidence(document: dict[str, Any]) -> dict[str, Any]:
    return {"id": document["id"], "title": document["title"], "sourceId": document["source_id"], "source": document["source_name"], "sourceType": document["source_type"], "publishedAt": document["published_at"], "url": document["url"], "entities": document["entity_ids"], "demo": False}


def aggregate(documents: list[dict[str, Any]], entities: list[dict[str, Any]], dictionary: dict[str, Any]) -> dict[str, Any]:
    """Aggregate unique documents per topic; never sum topic docs as totals."""
    result = {}
    for region in ("cn", "global"):
        subset = [doc for doc in documents if doc["discourse_region"] == region and doc.get("entity_ids") and doc.get("keyword_ids")]
        groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for document in subset:
            for keyword_id in document["keyword_ids"]:
                groups[keyword_id].append(document)
        entity_by_id = {entity["id"]: entity for entity in entities}
        keywords = []
        for term in dictionary["terms"]:
            items = groups.get(term["id"], [])
            if not items:
                continue
            company_counter = Counter(entity for doc in items for entity in set(doc["entity_ids"]))
            source_counts = {source: sum(doc["source_type"] == source for doc in items) for source in SOURCE_TYPES}
            model_counter = Counter(model for doc in items for entity in set(doc["entity_ids"]) for model in entity_by_id.get(entity, {}).get("model_aliases", []) if contains_alias(f"{doc['title']}\n{doc['text']}", model))
            keywords.append({
                "id": term["id"], "canonical": term["canonical"], "chinese": term.get("chinese"),
                "aliases": term["aliases"], "documentCount": len(items),
                "mentionCount": sum(doc["keyword_matches"][term["id"]]["mentions"] for doc in items),
                "sourceCount": len({doc["source_id"] for doc in items}),
                "companies": [entity_by_id[entity]["name"] for entity, _ in company_counter.most_common(5)],
                "models": [model for model, _ in model_counter.most_common(5)],
                "distribution": source_counts,
                "evidence": [evidence(doc) for doc in sorted(items, key=lambda item: item["published_at"], reverse=True)],
                "demo": False, "matchingScope": "title_and_public_summary_when_available",
            })
        keywords.sort(key=lambda item: (-item["documentCount"], item["id"]))
        collection_types = {
            document["source_type"]
            for document in documents
            if document["discourse_region"] == region
        }
        comparison_ready = len(subset) >= 10 and collection_types.issuperset({"media", "community"})
        composition = {source: sum(doc["source_type"] == source for doc in subset) for source in SOURCE_TYPES}
        reason = None if comparison_ready else f"Requires at least 10 entity/topic documents and both media and community source-space evidence. Current entity/topic sample has {len(subset)} documents; source-space composition: media={'yes' if 'media' in collection_types else 'no'}, community={'yes' if 'community' in collection_types else 'no'}."
        result[region] = {"region": region, "documents": len(subset), "minimumSample": 1, "comparisonMinimumSample": 10, "comparisonStatus": "available" if comparison_ready else "insufficient_data", "comparisonEvidence": {"sourceTypes": {source: source in collection_types for source in ("media", "community")}, "scope": "source_space_evidence"}, "comparisonReason": reason, "keywords": keywords}
    return result
