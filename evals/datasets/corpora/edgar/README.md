# EDGAR sample commentary feed (non-production)

The approved sample corpus for the commentary RAG path in M1–M5. It is built from public US issuer disclosures on SEC EDGAR. This is **not** a production feed: licensed production commentary is chosen later, together with ADR-0004.

| File | What it is | Committed |
|---|---|---|
| [`source.json`](source.json) | Source requirements: licence and caveats, EDGAR endpoints, fair-access rules, selection and eligibility, forms and sections to ingest, mapping to `SourceDocument`/`Chunk` provenance, data handling, retention | Yes |
| [`companies.json`](companies.json) | Generated feed: one record per company (CIK, tickers, SIC division, fiscal year end), with pointers to its latest 10-K, 10-Q and results/Reg FD 8-K | Yes |
| [`build_feed.py`](build_feed.py) | Fetches EDGAR metadata into a cache, then builds `companies.json` offline | Yes |
| `.dev/edgar_raw/` | Raw cache of `company_tickers.json` and submissions JSON | No (git-ignored) |

The feed holds **metadata and pointers only, never filing text**. Downloading and sectioning the text belongs to the M2 `rag-ingestion` feature, which needs its own approved design.

## Current size

10 companies (`selection.current_size` in `source.json`). The target is 200.

## Rebuild or grow

Run from the repo root. SEC refuses requests whose User-Agent has no contact, so set one for your environment. Never commit it.

```bash
export SEC_USER_AGENT="MAAHE-PM-Platform <contact email>"

# 1. Fetch metadata (rate-limited to < 10 req/s; TLS verified through certifi).
#    --headroom fetches 3x candidates so the sector caps can still fill the target.
uv run python evals/datasets/corpora/edgar/build_feed.py fetch --limit 200 --headroom

# 2. Build companies.json from the cache (no network).
uv run python evals/datasets/corpora/edgar/build_feed.py build --limit 200
```

When you change the size, also update `selection.current_size` in `source.json`. Beyond about 200 companies, add a mode that reads SEC's nightly bulk `submissions.zip` instead of making per-company calls (see `access.fair_access.scaling_note`).

Troubleshooting: a `CERTIFICATE_VERIFY_FAILED` error means the interpreter has no CA roots (common with python.org builds on macOS). Run through `uv run` so `certifi` is available. Never turn off verification.

## Rules that apply

- **D3:** public issuer disclosures only. No transcripts, portfolios, account IDs or holdings.
- **Licence:** ingest only the issuer-authored target sections. Third-party material inside filings may be copyrighted (`licence.caveats`).
- **Freshness:** `freshness_hint` values are hints only. The deterministic freshness module owns windows and decay.
- **Telemetry:** log `source_id` and accession numbers, never chunk text or officer names.
