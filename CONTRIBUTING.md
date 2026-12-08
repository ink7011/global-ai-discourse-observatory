# CONTRIBUTING

## Before adding a source

1. Verify the official URL and ownership.
2. Document source type, platform, region, access method, authorization and redistribution restrictions.
3. Add an isolated Collector with timeout, rate-limit handling and source-level status.
4. Test success, partial failure and missing data independently.
5. Never mark a source active without a real successful collection.

## Data integrity

- Keep DEMO fixtures separate from production snapshots.
- Do not invent URLs, posts, articles, dates, counts or collection status.
- Do not conflate Document Count, Mention Count and Source Count.
- Do not treat inaccessible data as zero discussion.
- Preserve the distinction between official, media, social and community discourse.
- Do not bypass login, anti-bot controls, access restrictions or platform permissions.
- Do not collect unrelated personal information or commit restricted original content.

## Credentials

Use CI secrets. Never commit `.env`, credentials or private keys. `.env.example` documents variable names only.

## Registry

China has exactly the 10 foundation model teams selected by the product owner. Global has the 13 named teams. Do not expand the registry without an explicit scope decision.
