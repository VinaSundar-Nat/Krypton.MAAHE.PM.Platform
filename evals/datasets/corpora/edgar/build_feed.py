"""Build the non-production EDGAR commentary source feed (``companies.json``).

Two steps, both stdlib-only:

1. ``fetch``: download SEC ``company_tickers.json`` and per-company submissions JSON into a
   git-ignored cache (default ``.dev/edgar_raw``). Needs ``SEC_USER_AGENT`` (SEC fair-access
   policy: "Org Name contact@domain"). Rate-limited below 10 requests/second. TLS verification
   is always on; if ``certifi`` is installed its CA bundle is used (python.org macOS builds
   do not trust the system store).
2. ``build``: read the cache only (no network) and write ``companies.json`` next to this file.

Usage (from the repo root)::

    SEC_USER_AGENT="MAAHE-PM-Platform admin@example.com" \\
        uv run python evals/datasets/corpora/edgar/build_feed.py fetch --limit 10
    uv run python evals/datasets/corpora/edgar/build_feed.py build --limit 10

Requirements this script implements are defined in ``source.json``; keep them in step.
This is dev tooling for the approved sample corpus, not product ingestion (M2 rag-ingestion).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[3]
DEFAULT_CACHE = REPO_ROOT / ".dev" / "edgar_raw"
SOURCE_SPEC = HERE / "source.json"
OUTPUT = HERE / "companies.json"

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_nodash}/{doc}"
INDEX_URL = "https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_nodash}/"

MIN_REQUEST_INTERVAL_S = 0.15  # < 10 req/s
CANDIDATE_MULTIPLIER = 3  # fetch headroom so sector caps can still reach --limit

# Share of the feed allowed per SIC division before backfill (keeps the sample diversified).
DIVISION_CAPS: dict[str, float] = {
    "manufacturing": 0.35,
    "services": 0.20,
    "finance_insurance_real_estate": 0.15,
    "transportation_communications_utilities": 0.10,
    "retail_trade": 0.08,
    "mining": 0.06,
    "wholesale_trade": 0.03,
    "construction": 0.02,
    "agriculture_forestry_fishing": 0.01,
    "public_administration": 0.01,
    "unclassified": 0.0,
}


def sic_division(sic: str) -> str:
    """Map a 4-digit SIC code to its SIC division name."""
    if not sic or not sic.isdigit():
        return "unclassified"
    major = int(sic[:2])
    ranges = [
        (1, 9, "agriculture_forestry_fishing"),
        (10, 14, "mining"),
        (15, 17, "construction"),
        (20, 39, "manufacturing"),
        (40, 49, "transportation_communications_utilities"),
        (50, 51, "wholesale_trade"),
        (52, 59, "retail_trade"),
        (60, 67, "finance_insurance_real_estate"),
        (70, 89, "services"),
        (91, 99, "public_administration"),
    ]
    for lo, hi, name in ranges:
        if lo <= major <= hi:
            return name
    return "unclassified"


# --------------------------------------------------------------------------- fetch


def _ssl_context() -> ssl.SSLContext:
    try:
        import certifi
    except ImportError:
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=certifi.where())


def _get(url: str, user_agent: str, ctx: ssl.SSLContext) -> bytes:
    if not url.startswith("https://"):
        raise ValueError(f"refusing non-https URL: {url}")
    req = urllib.request.Request(  # noqa: S310 - https-only, checked above
        url, headers={"User-Agent": user_agent, "Accept-Encoding": "identity"}
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:  # noqa: S310
                body: bytes = resp.read()
                return body
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 503) and attempt < 3:
                time.sleep(2 ** (attempt + 1))
                continue
            raise
    raise RuntimeError(f"unreachable: {url}")


def _candidate_ciks(tickers: dict[str, Any], n: int) -> list[int]:
    seen: list[int] = []
    for i in range(len(tickers)):
        cik = int(tickers[str(i)]["cik_str"])
        if cik not in seen:
            seen.append(cik)
        if len(seen) >= n:
            break
    return seen


def cmd_fetch(args: argparse.Namespace) -> int:
    user_agent = os.environ.get("SEC_USER_AGENT", "").strip()
    if "@" not in user_agent:
        print("SEC_USER_AGENT must be set to 'Org Name contact@domain'", file=sys.stderr)
        return 2
    cache: Path = args.cache_dir
    (cache / "submissions").mkdir(parents=True, exist_ok=True)
    ctx = _ssl_context()

    tickers_path = cache / "company_tickers.json"
    if args.refresh or not tickers_path.exists():
        tickers_path.write_bytes(_get(TICKERS_URL, user_agent, ctx))
        time.sleep(MIN_REQUEST_INTERVAL_S)
    tickers = json.loads(tickers_path.read_text())

    ciks = _candidate_ciks(tickers, args.limit * (CANDIDATE_MULTIPLIER if args.headroom else 1))
    failures = 0
    for cik in ciks:
        path = cache / "submissions" / f"CIK{cik:010d}.json"
        if path.exists() and not args.refresh:
            continue
        try:
            body = _get(SUBMISSIONS_URL.format(cik=f"{cik:010d}"), user_agent, ctx)
            json.loads(body)  # never cache a partial or non-JSON response
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(body)
            tmp.replace(path)
        except (urllib.error.URLError, json.JSONDecodeError, OSError) as exc:
            failures += 1
            print(f"fail CIK{cik:010d}: {exc}", file=sys.stderr)
        time.sleep(MIN_REQUEST_INTERVAL_S)
    print(f"candidates={len(ciks)} failures={failures} cache={cache}")
    return 1 if failures else 0


# --------------------------------------------------------------------------- build


def _latest(
    recent: dict[str, list[Any]],
    forms: set[str],
    items_any: set[str] | None = None,
) -> int | None:
    """Index of the most recent filing whose form is in ``forms`` (recent is newest-first)."""
    for i, form in enumerate(recent["form"]):
        if form not in forms:
            continue
        if items_any is not None:
            items = {x.strip() for x in (recent["items"][i] or "").split(",") if x.strip()}
            if not items & items_any:
                continue
        return i
    return None


def _filing(
    recent: dict[str, list[Any]], i: int, cik: str, target: dict[str, Any]
) -> dict[str, Any]:
    acc = recent["accessionNumber"][i]
    acc_nodash = acc.replace("-", "")
    cik_int = int(cik)
    items = [x.strip() for x in (recent["items"][i] or "").split(",") if x.strip()]
    return {
        "form": recent["form"][i],
        "accession_number": acc,
        "filing_date": recent["filingDate"][i],
        "report_date": recent["reportDate"][i] or None,
        "accepted_at": recent["acceptanceDateTime"][i] or None,
        "primary_document": recent["primaryDocument"][i],
        "items": items,
        "source_uri": ARCHIVE_URL.format(
            cik_int=cik_int, acc_nodash=acc_nodash, doc=recent["primaryDocument"][i]
        ),
        "filing_index_uri": INDEX_URL.format(cik_int=cik_int, acc_nodash=acc_nodash),
        "target_sections": target["sections"],
    }


def _company(
    sub: dict[str, Any], spec: dict[str, Any], max_age: timedelta
) -> dict[str, Any] | None:
    """Return a feed record, or None when the filer fails the eligibility rules."""
    rules = spec["selection"]["eligibility"]
    if sub.get("entityType") not in rules["entity_types"]:
        return None
    recent = sub["filings"]["recent"]
    forms = {f["form"]: f for f in spec["content"]["forms"]}
    cik = sub["cik"].zfill(10)

    i10k = _latest(recent, {"10-K"})
    if i10k is None:
        return None
    if date.fromisoformat(recent["filingDate"][i10k]) < datetime.now(UTC).date() - max_age:
        return None

    filings: dict[str, Any] = {"10-K": _filing(recent, i10k, cik, forms["10-K"])}
    i10q = _latest(recent, {"10-Q"})
    if i10q is not None:
        filings["10-Q"] = _filing(recent, i10q, cik, forms["10-Q"])
    i8k = _latest(recent, {"8-K"}, set(forms["8-K"]["items"]))
    if i8k is not None:
        filings["8-K"] = _filing(recent, i8k, cik, forms["8-K"])

    tickers = [t for t in sub.get("tickers", []) if t]
    return {
        "entity_id": f"cik:{cik}",
        "cik": cik,
        "name": sub["name"],
        "tickers": tickers,
        "primary_ticker": tickers[0] if tickers else None,
        "exchanges": [e for e in sub.get("exchanges", []) if e],
        "sic": sub.get("sic") or None,
        "sic_description": sub.get("sicDescription") or None,
        "sic_division": sic_division(sub.get("sic") or ""),
        "fiscal_year_end": sub.get("fiscalYearEnd") or None,
        "filer_category": sub.get("category") or None,
        "state_of_incorporation": sub.get("stateOfIncorporation") or None,
        "jurisdiction": spec["jurisdiction"],
        "filings": filings,
    }


def _diversify(records: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    """Apply per-division caps in size order, then backfill in size order up to ``limit``."""
    caps = {d: math.ceil(share * limit) for d, share in DIVISION_CAPS.items()}
    counts: dict[str, int] = {}
    chosen: list[dict[str, Any]] = []
    overflow: list[dict[str, Any]] = []
    for rec in records:
        div = rec["sic_division"]
        if counts.get(div, 0) < caps.get(div, 0) and len(chosen) < limit:
            chosen.append(rec)
            counts[div] = counts.get(div, 0) + 1
        else:
            overflow.append(rec)
    chosen.extend(overflow[: max(0, limit - len(chosen))])
    order = {id(r): n for n, r in enumerate(records)}
    return sorted(chosen, key=lambda r: order[id(r)])


def cmd_build(args: argparse.Namespace) -> int:
    cache: Path = args.cache_dir
    spec = json.loads(SOURCE_SPEC.read_text())
    tickers = json.loads((cache / "company_tickers.json").read_text())
    max_age = timedelta(days=int(spec["selection"]["eligibility"]["max_10k_age_days"]))

    records: list[dict[str, Any]] = []
    skipped: list[str] = []
    for cik in _candidate_ciks(tickers, len(tickers)):
        path = cache / "submissions" / f"CIK{cik:010d}.json"
        if not path.exists():
            continue
        rec = _company(json.loads(path.read_text()), spec, max_age)
        if rec is None:
            skipped.append(f"{cik:010d}")
        else:
            records.append(rec)

    companies = _diversify(records, args.limit) if args.diversify else records[: args.limit]
    if len(companies) < args.limit:
        print(
            f"only {len(companies)} eligible companies in cache (wanted {args.limit}); "
            "run 'fetch' with a larger --limit",
            file=sys.stderr,
        )
    divisions: dict[str, int] = {}
    for c in companies:
        divisions[c["sic_division"]] = divisions.get(c["sic_division"], 0) + 1

    feed = {
        "schema_version": "1.0.0",
        "feed_id": spec["source_id"],
        "corpus_version": spec["corpus_version"],
        "status": spec["status"],
        "source_spec": SOURCE_SPEC.name,
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "selection": {
            "requested": args.limit,
            "returned": len(companies),
            "ordering": spec["selection"]["ordering"],
            "diversified": args.diversify,
            "by_sic_division": dict(sorted(divisions.items())),
            "ineligible_skipped": skipped,
        },
        "companies": companies,
    }
    OUTPUT.write_text(json.dumps(feed, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {OUTPUT.relative_to(REPO_ROOT)}: {len(companies)} companies {divisions}")
    return 0 if len(companies) == args.limit else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE)
    sub = parser.add_subparsers(dest="command", required=True)

    f = sub.add_parser("fetch", help="download ticker list + submissions into the cache")
    f.add_argument("--limit", type=int, default=10)
    f.add_argument(
        "--headroom",
        action=argparse.BooleanOptionalAction,
        default=False,
        help=f"fetch {CANDIDATE_MULTIPLIER}x candidates so sector caps can fill",
    )
    f.add_argument("--refresh", action="store_true", help="re-download cached files")
    f.set_defaults(func=cmd_fetch)

    b = sub.add_parser("build", help="write companies.json from the cache (offline)")
    b.add_argument("--limit", type=int, default=10)
    b.add_argument("--diversify", action=argparse.BooleanOptionalAction, default=True)
    b.set_defaults(func=cmd_build)

    args = parser.parse_args(argv)
    result: int = args.func(args)
    return result


if __name__ == "__main__":
    raise SystemExit(main())
