"""One-shot read-only audit of official AI-lab feeds and openly licensed metadata APIs.

Uses the production collector's own allowlist, robots check and RSS/Atom parser, so a
passing result means the existing collector can actually read the endpoint. One GET per
endpoint (plus one robots read), no retries, no mirrors, no access-control bypass, no
full-text retention. Writes an audit under data/review/. Deliberately excludes the six
Global Media candidates whose research-storage license remains unresolved (G-01).
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline.collectors.public_sources import (  # noqa: E402
    USER_AGENT, assert_robots_allowed, fetch_url, parse_rss,
)
from pipeline.processing.normalize import parse_datetime  # noqa: E402

REVIEW = ROOT / "data" / "review"
OUT_JSON = REVIEW / "source-expansion-audit-2026-12-11.json"
OUT_CSV = REVIEW / "source-expansion-audit-2026-12-11.csv"

# Official self-declared feeds listed by the publishers' own feed centers, or verified
# in public feed indexes (agifans.com/sources, feeder.co, iacompa.com/news/sources,
# arXiv API Terms of Use). "origin" records why the endpoint is considered official.
CANDIDATES: list[dict] = [
    {"id": "google_deepmind_blog_rss", "name": "Google DeepMind Blog", "url": "https://deepmind.google/blog/rss.xml", "host": "deepmind.google", "region": "global", "kind": "official", "origin": "publisher official feed; agifans/feeder verified 2026-11"},
    {"id": "google_ai_blog_rss", "name": "Google The Keyword (AI)", "url": "https://blog.google/technology/ai/rss/", "host": "blog.google", "region": "global", "kind": "official", "origin": "publisher feed center; agifans verified 2026-11"},
    {"id": "google_research_blog_rss", "name": "Google Research Blog", "url": "https://research.google/blog/rss/", "host": "research.google", "region": "global", "kind": "official", "origin": "publisher official feed; feeder/agifans listing"},
    {"id": "google_gemini_blog_rss", "name": "Google Gemini Blog", "url": "https://blog.google/products-and-platforms/products/gemini/rss/", "host": "blog.google", "region": "global", "kind": "official", "origin": "iacompa official channel list"},
    {"id": "google_ai_innovation_rss", "name": "Google AI Innovation", "url": "https://blog.google/innovation-and-ai/technology/ai/rss/", "host": "blog.google", "region": "global", "kind": "official", "origin": "feeder.co AI RSS list 2026-10"},
    {"id": "google_developers_blog_rss", "name": "Google Developers Blog", "url": "https://developers.googleblog.com/feeds/posts/default", "host": "developers.googleblog.com", "region": "global", "kind": "official", "origin": "iacompa official channel list"},
    {"id": "google_cloud_ai_blog_rss", "name": "Google Cloud AI/ML Blog", "url": "https://cloudblog.withgoogle.com/products/ai-machine-learning/rss", "host": "cloudblog.withgoogle.com", "region": "global", "kind": "official", "origin": "iacompa official channel list"},
    {"id": "mistral_news_rss", "name": "Mistral AI News", "url": "https://mistral.ai/news/rss", "host": "mistral.ai", "region": "global", "kind": "official", "origin": "agifans/feeder verified official feed 2026-11"},
    {"id": "microsoft_blog_rss", "name": "The Official Microsoft Blog", "url": "https://blogs.microsoft.com/feed/", "host": "blogs.microsoft.com", "region": "global", "kind": "official", "origin": "agifans sources; carries AI posts"},
    {"id": "microsoft_research_rss", "name": "Microsoft Research", "url": "https://www.microsoft.com/en-us/research/feed/", "host": "www.microsoft.com", "region": "global", "kind": "official", "origin": "feeder/agifans official feed"},
    {"id": "nvidia_blog_rss", "name": "NVIDIA Blog", "url": "https://blogs.nvidia.com/feed/", "host": "blogs.nvidia.com", "region": "global", "kind": "official", "origin": "agifans/feeder verified official feed"},
    {"id": "aws_ml_blog_rss", "name": "AWS Machine Learning Blog", "url": "https://aws.amazon.com/blogs/machine-learning/feed/", "host": "aws.amazon.com", "region": "global", "kind": "official", "origin": "agifans/feeder verified official feed"},
    {"id": "apple_ml_research_rss", "name": "Apple Machine Learning Research", "url": "https://machinelearning.apple.com/rss.xml", "host": "machinelearning.apple.com", "region": "global", "kind": "official", "origin": "agifans official feed list"},
    {"id": "meta_engineering_rss", "name": "Engineering at Meta", "url": "https://engineering.fb.com/feed/", "host": "engineering.fb.com", "region": "global", "kind": "official", "origin": "agifans sources; iacompa official channel"},
    {"id": "meta_newsroom_rss", "name": "Meta Newsroom", "url": "https://about.fb.com/feed/", "host": "about.fb.com", "region": "global", "kind": "official", "origin": "iacompa official channel list"},
    {"id": "github_blog_ai_rss", "name": "GitHub Blog AI & ML", "url": "https://github.blog/ai-and-ml/feed/", "host": "github.blog", "region": "global", "kind": "official", "origin": "agifans sources official feed"},
    {"id": "ollama_blog_rss", "name": "Ollama Blog", "url": "https://ollama.com/blog/rss.xml", "host": "ollama.com", "region": "global", "kind": "official", "origin": "agifans/feeder official feed"},
    {"id": "together_ai_blog_rss", "name": "Together AI Blog", "url": "https://www.together.ai/blog/rss.xml", "host": "www.together.ai", "region": "global", "kind": "official", "origin": "agifans sources official feed"},
    {"id": "replicate_blog_rss", "name": "Replicate Blog", "url": "https://replicate.com/blog/rss", "host": "replicate.com", "region": "global", "kind": "official", "origin": "agifans sources official feed"},
    {"id": "openai_developers_rss", "name": "OpenAI Developer Changelog", "url": "https://developers.openai.com/rss.xml", "host": "developers.openai.com", "region": "global", "kind": "official", "origin": "iacompa official channel list"},
    {"id": "vertex_ai_release_notes", "name": "Vertex AI Release Notes", "url": "https://docs.cloud.google.com/feeds/vertex-ai-release-notes.xml", "host": "docs.cloud.google.com", "region": "global", "kind": "official", "origin": "iacompa official channel list"},
    {"id": "arxiv_rss_cs_ai", "name": "arXiv cs.AI RSS", "url": "https://rss.arxiv.org/rss/cs.AI", "host": "rss.arxiv.org", "region": "global", "kind": "research", "origin": "arXiv official RSS; API ToU grants CC0 descriptive metadata and allows store/transform/share; 1 request per 3 seconds"},
    {"id": "arxiv_rss_cs_cl", "name": "arXiv cs.CL RSS", "url": "https://rss.arxiv.org/rss/cs.CL", "host": "rss.arxiv.org", "region": "global", "kind": "research", "origin": "arXiv official RSS; CC0 descriptive metadata; 1 request per 3 seconds"},
    {"id": "arxiv_api_cs_ai", "name": "arXiv API (cs.AI recent)", "url": "https://export.arxiv.org/api/query?search_query=cat:cs.AI&start=0&max_results=50&sortBy=submittedDate&sortOrder=descending", "host": "export.arxiv.org", "region": "global", "kind": "research", "origin": "arXiv API User Manual; CC0 descriptive metadata; 1 request per 3 seconds, single connection"},
    {"id": "pingwest_feed", "name": "品玩 PingWest", "url": "https://www.pingwest.com/feed", "host": "www.pingwest.com", "region": "cn", "kind": "media", "origin": "public RSS index listings"},
    {"id": "solidot_rss", "name": "Solidot", "url": "https://www.solidot.org/index.rss", "host": "www.solidot.org", "region": "cn", "kind": "media", "origin": "public RSS index listings"},
    {"id": "oschina_news_rss", "name": "开源中国 资讯", "url": "https://www.oschina.net/news/rss", "host": "www.oschina.net", "region": "cn", "kind": "media", "origin": "public RSS index listings"},
    {"id": "v2ex_tech_atom", "name": "V2EX 技术节点", "url": "https://www.v2ex.com/feed/tab/tech.xml", "host": "www.v2ex.com", "region": "cn", "kind": "community", "origin": "same verified V2EX feed family as enabled v2ex_hot_atom"},
    {"id": "cnbeta_rss", "name": "cnBeta", "url": "https://www.cnbeta.com.tw/backend.php", "host": "www.cnbeta.com.tw", "region": "cn", "kind": "media", "origin": "public RSS index listings"},
]

# Hosts whose item links are known to be plain HTTP while the endpoint itself is HTTPS.
HTTPS_UPGRADES: dict[str, dict] = {
    "arxiv_api_cs_ai": {"host": "arxiv.org", "path_prefix": "/abs/"},
    "arxiv_rss_cs_ai": {"host": "arxiv.org", "path_prefix": "/abs/"},
    "arxiv_rss_cs_cl": {"host": "arxiv.org", "path_prefix": "/abs/"},
}


def source_config(candidate: dict) -> dict:
    config: dict = {
        "id": candidate["id"], "name": candidate["name"], "kind": "rss",
        "source_type": candidate["kind"], "discourse_region": candidate["region"],
        "url": candidate["url"], "allowed_hosts": [candidate["host"]],
        "expected_channel_host": candidate["host"],
        "policy_url": f"https://{candidate['host']}/robots.txt",
        "check_robots": True, "summary_mode": "title_only", "require_non_empty_feed": True,
    }
    upgrade = HTTPS_UPGRADES.get(candidate["id"])
    if upgrade:
        config["allowed_hosts"].append(upgrade["host"])
        config["verified_https_upgrade"] = upgrade
    return config


def main() -> None:
    collected_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    window_start = parse_datetime(collected_at) - timedelta(days=30)
    results = []
    for candidate in CANDIDATES:
        config = source_config(candidate)
        row = {"id": candidate["id"], "name": candidate["name"], "url": candidate["url"],
               "region": candidate["region"], "sourceType": candidate["kind"],
               "origin": candidate["origin"], "robotsUrl": config["policy_url"],
               "status": "not_verified", "responseBytes": None, "itemCount": None,
               "inWindowItems": None, "invalidMetadataCount": None,
               "channelHost": None, "sampleTitles": [], "error": None}
        try:
            assert_robots_allowed(config)
            payload = fetch_url(config["url"], source=config)
            row["responseBytes"] = len(payload)
            documents, invalid = parse_rss(payload, config, collected_at)
            row["status"] = "readable_title_only_metadata"
            row["itemCount"] = len(documents)
            row["inWindowItems"] = sum(1 for d in documents if window_start <= parse_datetime(d["published_at"]) <= parse_datetime(collected_at))
            row["invalidMetadataCount"] = invalid
            row["channelHost"] = urlsplit(config["url"]).hostname
            row["sampleTitles"] = [d["title"][:90] for d in documents[:3]]
        except Exception as error:  # noqa: BLE001 - audit must record each failure mode
            row["status"] = "not_verified"
            row["error"] = f"{type(error).__name__}: {str(error)[:220]}"
        results.append(row)
        print(f"  {candidate['id']:30} {row['status']:30} items={row['itemCount']} window={row['inWindowItems']} err={row['error']}")

    report = {
        "schemaVersion": "1.0", "audit": "source_expansion_endpoint_audit",
        "observedAt": collected_at, "reviewDate": "2026-12-11",
        "status": "read_only_endpoint_verification_not_production_integration",
        "method": "One GET per endpoint plus one robots read, using the production collector's allowlist, robots check and parse_rss (title_only). No retry, mirror, bypass or full-text retention.",
        "userAgent": USER_AGENT,
        "windowDays": 30,
        "scope": "Official self-declared AI-lab feeds, openly licensed arXiv metadata endpoints, and additional Chinese feeds. Excludes the six G-01 Global Media candidates with unresolved research-storage licenses.",
        "boundary": "Endpoint/robots/title-only metadata verification only. For most feeds this does NOT establish an explicit site license for research storage, analysis or redistribution, nor item-level deletion handling. arXiv and GDELT are the exceptions with explicit metadata licenses; arXiv's ToU also caps legacy API use at one request per three seconds on a single connection.",
        "candidates": CANDIDATES, "results": results,
        "summary": {
            "audited": len(results),
            "readable": sum(r["status"] == "readable_title_only_metadata" for r in results),
            "failed": sum(r["status"] != "readable_title_only_metadata" for r in results),
            "totalWindowItems": sum(r["inWindowItems"] or 0 for r in results),
            "byRegion": {reg: sum(r["status"] == "readable_title_only_metadata" for r in results if r["region"] == reg) for reg in ("global", "cn")},
        },
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = ["id", "name", "url", "region", "sourceType", "origin", "status", "responseBytes", "itemCount", "inWindowItems", "channelHost", "error"]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in results:
            writer.writerow({k: row.get(k) for k in fields})
    print("summary:", report["summary"])
    print("wrote", OUT_JSON.name, "and", OUT_CSV.name)


if __name__ == "__main__":
    main()
