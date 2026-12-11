"""One-shot read-only audit of official Chinese media RSS endpoints.

Uses the production collector's own URL allowlist, robots check and RSS parser,
so a passing result means the existing collector can actually read the endpoint.
One request per endpoint (plus one robots read), no retries, no mirrors, no
access-control bypass, no full-text retention. Writes an audit under data/review/.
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
OUT_JSON = REVIEW / "cn-feed-endpoint-audit-2026-12-11.json"
OUT_CSV = REVIEW / "cn-feed-endpoint-audit-2026-12-11.csv"

# Endpoints declared by the sites' own RSS centers or by multiple public RSS indexes.
CANDIDATES: list[dict] = [
    {"id": "36kr_feed_article", "name": "36氪 文章资讯", "url": "https://36kr.com/feed-article", "host": "36kr.com", "origin": "36kr.com/rss-center official RSS center"},
    {"id": "36kr_feed_newsflash", "name": "36氪 最新快讯", "url": "https://36kr.com/feed-newsflash", "host": "36kr.com", "origin": "36kr.com/rss-center official RSS center"},
    {"id": "36kr_feed_moment", "name": "36氪 动态内容", "url": "https://36kr.com/feed-moment", "host": "36kr.com", "origin": "36kr.com/rss-center official RSS center"},
    {"id": "huxiu_rss_recheck", "name": "虎嗅", "url": "https://www.huxiu.com/rss/0.xml", "host": "www.huxiu.com", "origin": "official feed URL in production registry (disabled: timeout)"},
    {"id": "jiqizhixin_rss_recheck", "name": "机器之心", "url": "https://www.jiqizhixin.com/rss", "host": "www.jiqizhixin.com", "origin": "official feed URL in production registry (disabled: application required)"},
    {"id": "qbitai_feed_recheck", "name": "量子位", "url": "https://www.qbitai.com/feed", "host": "www.qbitai.com", "origin": "official feed URL in production registry (disabled: 403)"},
    {"id": "sspai_feed", "name": "少数派", "url": "https://sspai.com/feed", "host": "sspai.com", "origin": "public RSS index listings"},
    {"id": "tmtpost_feed", "name": "钛媒体", "url": "https://www.tmtpost.com/feed", "host": "www.tmtpost.com", "origin": "public RSS index listings"},
    {"id": "ifanr_feed", "name": "爱范儿", "url": "https://www.ifanr.com/feed", "host": "www.ifanr.com", "origin": "public RSS index listings"},
    {"id": "ithome_rss", "name": "IT之家", "url": "https://www.ithome.com/rss", "host": "www.ithome.com", "origin": "public RSS index listings"},
    {"id": "leiphone_feed", "name": "雷锋网", "url": "https://www.leiphone.com/feed", "host": "www.leiphone.com", "origin": "public RSS index listings (marked needs verification)"},
]


def source_config(candidate: dict) -> dict:
    return {
        "id": candidate["id"], "name": candidate["name"], "kind": "rss",
        "source_type": "media", "discourse_region": "cn",
        "url": candidate["url"], "allowed_hosts": [candidate["host"]],
        "expected_channel_host": candidate["host"],
        "policy_url": f"https://{candidate['host']}/robots.txt",
        "check_robots": True, "summary_mode": "title_only", "require_non_empty_feed": True,
    }


def main() -> None:
    collected_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    window_start = parse_datetime(collected_at) - timedelta(days=30)
    results = []
    for candidate in CANDIDATES:
        config = source_config(candidate)
        row = {"id": candidate["id"], "name": candidate["name"], "url": candidate["url"],
               "origin": candidate["origin"], "robotsUrl": config["policy_url"],
               "status": "not_verified", "httpStatus": None, "contentType": None,
               "responseBytes": None, "itemCount": None, "inWindowItems": None,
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
        print(f"  {candidate['id']:26} {row['status']:30} items={row['itemCount']} err={row['error']}")

    report = {
        "schemaVersion": "1.0", "audit": "cn_feed_endpoint_audit",
        "observedAt": collected_at, "reviewDate": "2026-12-11",
        "status": "read_only_endpoint_verification_not_production_integration",
        "method": "One GET per endpoint plus one robots read, using the production collector's allowlist, robots check and parse_rss (title_only). No retry, mirror, bypass or full-text retention.",
        "userAgent": USER_AGENT,
        "windowDays": 30,
        "boundary": "Endpoint/robots/title-only metadata verification only. This does NOT establish a site's explicit license for research storage, analysis or redistribution, nor item-level deletion handling.",
        "candidates": CANDIDATES, "results": results,
        "summary": {
            "audited": len(results),
            "readable": sum(r["status"] == "readable_title_only_metadata" for r in results),
            "failed": sum(r["status"] != "readable_title_only_metadata" for r in results),
            "totalWindowItems": sum(r["inWindowItems"] or 0 for r in results),
        },
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = ["id", "name", "url", "origin", "status", "httpStatus", "contentType", "responseBytes", "itemCount", "inWindowItems", "channelHost", "error"]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in results:
            writer.writerow({k: row.get(k) for k in fields})
    print("summary:", report["summary"])
    print("wrote", OUT_JSON.name, "and", OUT_CSV.name)


if __name__ == "__main__":
    main()
