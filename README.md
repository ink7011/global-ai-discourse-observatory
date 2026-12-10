# Global AI Discourse Observatory

**Mapping the global AI discourse.** A SHUAMONE open-source intelligence initiative.

- Repository: https://github.com/ink7011/global-ai-discourse-observatory
- Public site: https://global-ai-discourse-observatory.vercel.app
- License: MIT

## Status: minimum viable observatory — real evidence and daily publication

### Minimum MVP boundary — 2026-12-08

The product needs a working observation loop, not a research-quality gate before it can operate:

**public collection → traceable evidence → deterministic counts → independent publication validation → immutable daily history → real workflow records.**

The fixed registry remains **10 selected China teams and 13 global teams**. Existing verified free sources remain enabled; inaccessible or unapproved sources remain explicitly disabled. Missing regional coverage returns `insufficient_data` rather than being filled with synthetic content. Public search covers the retained evidence ledger and states its scope. No paid X, credential bypass, sentiment inference, entity expansion or new research dashboard is part of this step.

**Two-person independent annotation is not an MVP requirement.** The Phase 4 sample and blank reviewer files are retained as unchanged historical audit material, with their original pending status. They are not a publication gate and no annotation completion is claimed. Deterministic rule output is labeled `rules_applied_not_human_reviewed`; full-article precision, recall and inter-rater agreement remain unmeasured rather than assumed.

The operational acceptance target is a natural scheduled run or a new UTC date completing collection, validation, publication, commit and subsequent deployment. A same-day manual dispatch may verify the loop but cannot prove natural scheduling or manufacture a future observation.

**Operational audit — 2026-12-10:** natural schedule [run 48267428102](https://github.com/ink7011/global-ai-discourse-observatory/actions/runs/48267428102) ran on 2026-12-09. Collection and frontend build succeeded, but publication failed because the public history guard rejected a legitimate new-date append. That run committed its canonical 2026-12-09 snapshot and operations record but not the public history index or dated public copy. The recovered formal history now includes 2026-12-08 and 2026-12-09; their original snapshot bytes are unchanged. The history guard now permits only append-only growth, rejects removed or altered prior entries, and the commit gate refuses incomplete public copies. The failed schedule remains a failure; a successful natural schedule is still `not_yet_observed` until a later real run proves it.

## Independent Global AI Ecosystem Intelligence module

**R1 bounded three-sample slice — 2026-12-10:** OpenAI, Alibaba/Qwen and DeepSeek now have a locally validated evidence chain from public source to entity, evidence, release event and static read. The immutable public projection is under `/data/ecosystem/latest.json`, with a dated snapshot and SHA-256 manifest. It contains **9 entities, 3 verified maintenance relationships, 3 model-release events and 7 public evidence records**. It is a manual bounded public-evidence review, not production collection, an automated schedule, a complete knowledge graph or a company comparison. No adoption counters or inferred relationships enter the default fact projection.

The R1 projection is linked from the main page as an evidence-data entry, not presented as a finished four-view application. Its six Draft-07 schemas and full research design are in `research/ecosystem/`; `pipeline/ecosystem/publish.py` validates and derives the static data without network access. Ajv 6.15.0 is explicitly pinned in `devDependencies` for reproducible clean-environment validation. The daily workflow installs dependencies before Python tests and verifies the existing ecosystem snapshot read-only; this does not enable ecosystem collection.

**Current discourse coverage clarification:** the published 2026-12-10 China source region has **4 entity-and-topic documents and 3 visible topics**, not an empty dataset. All are from the verified GeekPark title sample. China Community has no retained entity/topic documents, and other registered Chinese sources remain explicitly unintegrated. The cross-market view therefore stays `insufficient_data`; no synthetic records are added. The regional card states the retained sample, visible topic count, Media/Community composition and comparison status separately.

**Chinese source expansion — isolated candidate, not yet published:** the verified **V2EX hot-topic Atom** source is now enabled in the collector registry. It contributes **40 in-window raw titles, 8 entity-matched titles and 1 entity-and-topic document**, all 8 with Han characters in the title. Only title, supplied publication time, same-host `/t/` URL and entry ID are retained; post bodies embedded in Atom are discarded before document creation and matching. The feed must have verified Atom identity/content type, a non-empty entry list and an allowed robots path. The live isolated candidate has 998 raw / 923 unique / 363 entity-matched documents, 5 China and 68 Global entity/topic documents. It has a different rolling-window end from the published same-day snapshot, so no aggregate corpus delta is attributed entirely to this source. China remains below 10 documents, Global lacks media source-space evidence, and comparison remains `insufficient_data`. See `data/review/chinese-source-expansion-2026-12-10.json` and the isolated candidate. The three formal dates and production latest remain unchanged; no deployment or same-day correction is claimed.

## Phase 5 — public research access and verifiable operations

### Phase 5 implementation — 2026-12-08

- **Read-only evidence API:** `/api/v1/evidence` supports `q`, `sourceType`, `region`, `limit` (1–100), `offset` and `format=csv`. It searches only the **60 retained evidence records** in the current latest snapshot, not its complete matched corpus. It never silently substitutes an isolated review candidate.
- **Published history:** `/data/history.json` indexes formal immutable observations only; `/api/v1/snapshots/YYYY-MM-DD` returns a published dated snapshot with its SHA-256 in `X-Content-SHA256`. The 2026-12-09 recovery adds a second observation; this is not sufficient to claim a trend. Unpublished dates return 404 rather than a future or synthetic snapshot.
- **Real workflow records:** `/data/runs.json` contains only records committed by actual Actions runs. `pipeline/workflow_record.py` distinguishes `schedule` from `workflow_dispatch`, preserves failures, links to the real run, and never treats a configured cron as proof of execution. Natural triggering was first observed in run 48267428102; its overall outcome remains failure. The two earlier manual successes remain verifiable in the public Actions log. The first Phase 5 attempt, [run 48023300927](https://github.com/ink7011/global-ai-discourse-observatory/actions/runs/48023300927), exposed an empty `github.run_started_at` context value and a follow-on missing-directory staging error. No observation was rewritten and no run record was committed. The recorder now obtains `run_started_at` from GitHub's official current-run endpoint when necessary, using the ephemeral workflow token with `actions: read`; it verifies the returned run ID, event and commit. An unavailable or mismatched timestamp fails closed rather than being replaced with the machine's current time. Snapshot changes are not committed unless the current run's persisted record, canonical manifest and public index agree. [Run 48025689281](https://github.com/ink7011/global-ai-discourse-observatory/actions/runs/48025689281) verified canonical timestamp retrieval and record generation; its follow-on commit was deliberately blocked when the step-status value was empty. The commit gate now verifies persisted content rather than relying on that transient step-status value. The subsequent same-day [run 48026604246](https://github.com/ink7011/global-ai-discourse-observatory/actions/runs/48026604246) succeeded, committed `data/runs/48026604246.json` plus the canonical and public indexes, and did not add or replace an observation. It is explicitly `workflow_dispatch` / `manual_dispatch_not_schedule_evidence`.
- **Build before publication:** a new-date workflow now collects a candidate, verifies the existing frontend against the current published latest, builds it, then independently validates and publishes the candidate. This avoids replacing known-good production data before the frontend/build gate. Final deployment of the new snapshot is still a subsequent Vercel run and is not implied by a successful Actions job.
- **Stronger publication invariants:** in-window timestamps, enabled/disabled source status, actual successful-source count, regional unique topic documents, and any complete review ledger must agree. Full review ledgers must contain every entity-matched document and cannot be labeled human-reviewed by rules alone. Legacy history remains byte-identical and is verified read-only under its retained schema.
- **Clear comparison composition:** new candidates retain Media and Community **source-space evidence**, including entity-matched documents that did not hit a topic. This corrects the overly narrow interpretation that a source type itself had to match a topic. The 2026-12-08 formal history lacks this metadata and is not rewritten; its conservative `insufficient_data` fallback remains.
- **Interface corrections:** Phase 5 version labels are consistent; `verifiedDocuments` is labeled entity-linked rather than entity-and-topic-matched; the comparison empty state explains both minimum sample and source-composition requirements. The evidence ledger supports search, source filters, progressive display, filtered CSV, complete retained JSON download and dictionary links.

The production product continues to read the immutable **OBSERVED** snapshot; synthetic DEMO fixtures remain isolated in `lib/demo-data.ts` and are used only by isolated tests.

### Phase 4 source audit and review workflow — 2026-12-08

- **GeekPark / 极客公园** is enabled after directly verifying the official-domain `https://mainssl.geekpark.net/rss.rss` XML feed, its exact robots path and a corresponding HTTPS article page. The feed's descriptions frequently contain full articles; the collector therefore uses **title, supplied timestamp and article URL only**. Only the explicitly verified `http://www.geekpark.net/news/...` route is upgraded to HTTPS. Other HTTP or off-domain links fail closed. This is Chinese technology media, not representative Chinese public opinion; Chinese media may discuss global teams.
- **36Kr**, **Huxiu** and **Jiqizhixin Data Service** remain registered but `not_integrated`, and are never requested. 36Kr's official RSS center declares its feeds, but direct requests return a JavaScript security-check page. Huxiu's one direct read timed out, leaving verification incomplete. Jiqizhixin's official page says free RSS updates do not support AI Agent integration; no application, subscription or credential use was initiated.

The isolated Phase 4 run contains **367 entity-matched documents**, **73 global entity/topic documents**, and **4 China entity/topic documents**, all from the GeekPark title sample. These are review-only figures, not the published historical snapshot. China still lacks 10 matched documents and both media and community evidence, so the comparison remains `insufficient_data`.

`pipeline/review_sample.py` now freezes a snapshot/sample fingerprint, preserves supplied public-summary excerpts, matched aliases and title-vs-summary fields, and emits two independent blank human annotation templates plus an adjudication template. `pipeline/review_report.py` rejects blank or mismatched samples and shared reviewer IDs, then computes entity/topic agreement without treating agreement as ground truth. Current status is **`pending_two_independent_human_reviewers`**; neither AI nor a script is counted as a reviewer. This is visible title/summary review, not full-article precision or recall evaluation.

See `data/review/phase4-quality-2026-12-08.json` for the source evidence, sample interpretation and unresolved limitations.

### Phase 3 source audit — 2026-12-08

Six public endpoints are enabled, including the three existing sources and:

- **InfoQ 中文 `feed.xml`**: official-domain RSS identity and robots path directly checked. `/feed/` is disallowed, not the separately verified `/feed.xml`; robots is checked on every collection. Only title, same-domain URL and supplied publication timestamp are used. Its link-only description is not treated as a summary.
- **Hugging Face Blog**: the official blog HTML declares the RSS alternate link; robots allows it. It is classified as **community / platform-curated ecosystem**, not independent media. Titles, dates and same-domain links only; no full article redistribution.
- **DeepSeek Research & News**: one request to the official English index, whose robots allows the path. The source-specific parser reads only dated news cards and their supplied summaries. It rejects external article links and never follows article full text. Day-level dates are not precise release times.

Reddit and QbitAI remain explicitly `not_integrated`. Reddit's official Data API guidance requires registered OAuth and deletion-aware handling; no anonymous API/RSS workaround is attempted. No paid X or Reddit credentials were used.

An isolated real review run at `2026-12-08T07:00:48Z` obtained five successful endpoints. It retained 11 valid InfoQ titles and skipped **9 invalid future timestamps** (`invalidMetadataCount: 9`), without rewriting the source's ambiguous clock. DeepSeek and Qwen had no indexed items in the 30-day window. The resulting 358 matched entity documents, 71 global topic documents and 0 China topic documents are **review-only**, not a replacement for the published history.

### Matching quality and publication boundary

`pipeline/review_sample.py` creates a deterministic, de-duplicated coverage-first CSV sample. `data/review/phase3-quality-2026-12-08.json` documents observed failures: the `llama.cpp` → Meta AI false positive is corrected with a narrow exclusion; title–summary conflicts remain an explicit limitation. The 27-item sample is **not** a basis for population accuracy, recall or full-article classification claims.

A cross-region comparison now requires both at least 10 documents and both media and community evidence in each regional sample. This necessary guard does not make samples statistically representative. A registry extension no longer invalidates old history merely because it lacks newly added sources; the read-only verifier still requires historical sources to remain registered with unchanged classification.

At this historical checkpoint, the formally published snapshot was `data/snapshots/2026-12-08.json`: 360 entity-matched documents, global topic documents 72, China topic documents 0, `insufficient_data`. Its SHA-256 remains `92eeede73fbeaa9f1b29433aa38a28d5fad4f668e8adad3782e3fadd222a252d`. See the operational audit above for the separately recovered 2026-12-09 observation.

## Phase 2 initial observed record

**Initial observed run, 2026-12-08, rolling 30-day UTC window:** Hacker News Search API, OpenAI News RSS and Qwen Blog RSS responded successfully. The published snapshot contains 360 entity-matched documents; after topic matching, the global source region has 72 documents and the China source region has 0. No cross-market empirical conclusion is generated. QbitAI's feed is not integrated after direct access returned HTTP 403; no bypass was attempted. Its public robots.txt disallows `/wp-admin/`, not `/feed`.

A subsequent candidate run is isolated in `data/candidates/2026-12-08.json` and is not published over the existing history. Current snapshot counts must always be read from `data/snapshots/manifest.json`, not copied from a later candidate run.

The observed data is an **incomplete, source-biased sample**, not a representative measure of public opinion. Matching uses document titles and supplied public feed summaries only; full article pages are not scraped. The evidence ledger and keyword details link to original public pages for human review.

## Run locally

```sh
npm install
npm run dev
```

```sh
npm run lint
npm run typecheck
npm test
npm run test:ui # Uses local Chrome; start npm run dev on port 3000 first.
PLAYWRIGHT_BASE_URL="https://global-ai-discourse-observatory.vercel.app" npm run test:ui # Public production smoke test
npm run build
python3 -m unittest discover -s tests -p 'test_*.py' # Run from project root
python3 pipeline/review_sample.py data/review/phase4-2026-12-08.json data/review/phase4-sample-2026-12-08.csv
# Two different humans independently fill the generated reviewer-a / reviewer-b CSVs.
python3 pipeline/review_report.py data/review/phase4-sample-2026-12-08.csv reviewer-a.csv reviewer-b.csv --output data/review/phase4-agreement.json
python3 pipeline/run.py --days 30 --dry-run # No candidate or snapshot writes
python3 pipeline/run.py --days 30 --validate-only # Real collection plus publication validation; no writes
python3 pipeline/storage/publish.py --verify-existing # Read-only history verification
```

## Architecture

- Frontend: Next.js App Router, TypeScript, Tailwind CSS.
- Data visualization: dependency-free SVG keyword cloud; size scales with Document Count within the current sample.
- Pipeline: Python 3.12+ stdlib Collectors → unified document schema → URL/content deduplication → deterministic entity/topic matching → candidate snapshot → independent validation → immutable dated JSON plus atomic latest copy.
- Source registry: `data/dictionaries/sources.json`; disabled sources are never requested.
- Automation: `.github/workflows/daily.yml` at `0 0 * * *` UTC (08:00 Asia/Shanghai), subject to GitHub scheduler delay. The first manual production run succeeded on 2026-12-08; it used the existing-snapshot path and therefore created no new commit. Automatic scheduler timing cannot be claimed from a manual run.
- Publisher permission check: run [48001302987](https://github.com/ink7011/global-ai-discourse-observatory/actions/runs/48001302987) succeeded. `.github/workflows/publisher-self-test.yml` pushed a run-linked, non-observation record to a unique temporary `ci/publisher-self-test-*` branch. The test branch was removed after remote verification; it never created a dated observation or changed production latest. The repository workflow token has contents write permission and cannot approve pull-request reviews.
- Daily publishing refuses to overwrite an existing dated snapshot, rejects empty/DEMO candidates, and validates keyword-to-evidence counts before updating `public/data/latest.json`. A failed run therefore cannot intentionally publish an empty replacement. If that UTC date is already published, the workflow performs a real read-only collection probe plus independent verification of the manifest, dated snapshot and latest copy; it does not replace history.

## Entity registry

V1 observes the 10 China foundation model teams selected by the product owner and 13 named global teams. This is a deliberate scope decision, not a missing-data discrepancy.

Official domains are added only for the verified OpenAI, Qwen and DeepSeek public sources. Other domains and accounts remain pending verification. NVIDIA hardware-only and Amazon cloud-only coverage are excluded from entity matching; Xiaomi / MiMo requires contextual disambiguation. The software name `llama.cpp` does not by itself constitute a Meta AI entity mention.

## X data strategy

### Free official oEmbed feasibility probe — 2026-12-08

The official oEmbed endpoint returned HTTP 200 for public account embed metadata. The timeline response contained only a link such as “Posts by AnthropicAI”, not post text, post IDs or publication dates. The public timeline endpoint returned an empty response, and the official embedded timeline page returned HTTP 429. No further attempts were made to evade that limit. A third-party Nitter search endpoint returned a network error and is not an integrated source.

**Valid collected post documents: 0.** This is an unavailable/insufficient source result, not evidence of zero discussion. No X data is included in the DEMO snapshot or production analytics.

`pipeline/collectors/x_oembed.py` provides a repeatable, credential-free probe. It accepts only explicitly configured and verified official X account URLs. The current registry has no verified X account URLs, so its default run sends no requests and writes `data/pilots/x_oembed_probe.json` with `not_integrated`. This collector does not claim to support keyword search. Test it offline with `python3 -m unittest tests/test_x_oembed.py`.

The official oEmbed documentation is https://docs.x.com/x-for-websites/oembed-api.md. It is intended for embedded posts/timelines, not a general scraping API. X's Terms of Service prohibit scraping without express written permission and prohibit working around technical limits; public access is not treated as permission for unrestricted collection or redistribution.

### Paid benchmark boundary

A production source must not be selected without a reproducible benchmark and explicit approval of paid credentials. `scripts/benchmark_x.py` is reserved for that future test; no benchmark has been run.

Official documentation checked on 2026-12-08:

- X API: https://docs.x.com/x-api/getting-started/pricing — pay-per-resource; Post Read listed at USD 0.005 per resource. Rates, quotas and permissions must be rechecked at implementation time.
- xAI X Search: https://docs.grok.com/developers/tools/x-search — USD 5 per 1,000 posts and USD 10 per 1,000 user profiles fetched, plus model token costs. Date filters use whole UTC dates; `to_date` is exclusive. Retrieved items accumulate across calls and are not deduplicated for billing.
- xAI API and consumer Grok subscriptions are separate products. Citation support does not itself prove complete post-level traceability; the benchmark must verify IDs, URLs and timestamps in returned data.

## Research limitations

Accessible samples are not complete social opinion. Platform user structures, indexing and availability create bias. Missing collection is not zero discussion. Frequency is not impact or sentiment. Official communication and external discussion must remain distinct. Low-sample results should return `insufficient_data` rather than a confident comparison.

## Roadmap

1. Phase 1: product foundation, explicit DEMO fixtures, configuration and interface tests. Completed locally.
2. Phase 2: limited real Hacker News and official RSS collection, deterministic matching, source status, evidence links and snapshot validation. Completed locally.
3. Phase 3: verified InfoQ / Hugging Face RSS metadata and DeepSeek official-index parsing; reproducible quality sample and explicit source-composition comparison guard. Same-day output is isolated in `data/review/`; history is not rewritten.
4. Phase 4: verified GeekPark title-only Chinese media collection, explicit disabled-source audits and two-reviewer annotation workflow. Same-day output remains isolated in `data/review/`; no human agreement is claimed before two real reviewers finish.
5. Later: broader representative Chinese media/community coverage or an authorized OAuth Reddit assessment only after a separate scope decision. Paid X remains unapproved and unrun.
5a. Phase 5: public evidence/history APIs, filtered CSV downloads, immutable-history indexing, source-space composition metadata, actual workflow records and corrected interface semantics. The same-day manual publication loop is verified. Two immutable dates are available; the failed natural trigger and successful-schedule boundary remain explicit.
6. Next: verify a later complete scheduled run and the first new-date end-to-end publication after the history fix. Broader Chinese media/community coverage and an authorized OAuth Reddit assessment are separate later decisions, not prerequisites for the minimum loop. Paid X remains unapproved and unrun.
7. Later: historical trends require multiple comparable observations. Entity-level research views and continuous scheduler/deployment monitoring are optional extensions. Human annotation, precision/recall studies and inter-rater evaluation are explicitly outside the MVP gate. Additional AI sectors are outside the fixed 10-China/13-global scope.

## Contributing

Contributions should improve verifiability before breadth. Do not add guessed source URLs, bypass access controls, commit secrets, or redistribute content prohibited by platform terms. Tests must accompany entity, schema, collection-window, analysis and snapshot changes. See `CONTRIBUTING.md` for source and credential requirements.
