"""SEC EDGAR client.

Free and official. The SEC asks API users to identify themselves via a
User-Agent header (see config.SEC_USER_AGENT). Rate limit is 10 requests
per second per IP.

Docs: https://www.sec.gov/edgar/sec-api-documentation
"""
from __future__ import annotations

import asyncio
from typing import Any

import httpx

from ..config import HTTP_TIMEOUT, SEC_USER_AGENT

_TICKER_MAP_URL = "https://www.sec.gov/files/company_tickers.json"
_SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"

# In-process cache for the ticker→CIK map. Tickers change rarely.
_ticker_cache: dict[str, dict[str, Any]] | None = None
_ticker_cache_lock = asyncio.Lock()


def _headers() -> dict[str, str]:
    return {
        "User-Agent": SEC_USER_AGENT,
        "Accept": "application/json",
        "Host": "data.sec.gov",
    }


def _headers_www() -> dict[str, str]:
    return {
        "User-Agent": SEC_USER_AGENT,
        "Accept": "application/json",
    }


async def _load_ticker_map(client: httpx.AsyncClient) -> dict[str, dict[str, Any]]:
    """Fetch and cache the ticker→CIK map.

    Returns a dict keyed by uppercase ticker, e.g.
        {"AAPL": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."}}
    """
    global _ticker_cache
    if _ticker_cache is not None:
        return _ticker_cache

    async with _ticker_cache_lock:
        if _ticker_cache is not None:  # double-check after acquiring lock
            return _ticker_cache
        resp = await client.get(_TICKER_MAP_URL, headers=_headers_www())
        resp.raise_for_status()
        raw = resp.json()
        # raw is { "0": {cik_str, ticker, title}, "1": {...}, ... }
        _ticker_cache = {
            row["ticker"].upper(): row for row in raw.values()
        }
        return _ticker_cache


async def resolve_cik(ticker_or_cik: str) -> tuple[str, str]:
    """Return (padded_10_digit_cik, company_title) for a ticker or CIK string.

    Accepts a ticker like "AAPL" or a raw CIK like "320193" / "0000320193".
    """
    s = ticker_or_cik.strip().upper()
    # Looks like a CIK already (all digits, possibly leading zeros)
    if s.isdigit():
        cik_padded = s.zfill(10)
        # Still get the title for nicer output
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            ticker_map = await _load_ticker_map(client)
            for row in ticker_map.values():
                if str(row["cik_str"]).zfill(10) == cik_padded:
                    return cik_padded, row["title"]
        return cik_padded, f"CIK {cik_padded}"

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        ticker_map = await _load_ticker_map(client)
    row = ticker_map.get(s)
    if not row:
        raise ValueError(f"Unknown ticker: {ticker_or_cik!r}")
    return str(row["cik_str"]).zfill(10), row["title"]


async def recent_filings(
    ticker_or_cik: str,
    form_types: list[str] | None = None,
    limit: int = 10,
) -> dict[str, Any]:
    """Return the most recent SEC filings for a company.

    Args:
        ticker_or_cik: Ticker symbol (e.g. "AAPL") or numeric CIK.
        form_types: Optional list to filter on, e.g. ["10-K", "10-Q", "8-K"].
                    Use None to include all forms.
        limit: Max filings to return after filtering.

    Returns a dict with company info and a list of filings:
        {
            "ticker": "AAPL",
            "cik": "0000320193",
            "name": "Apple Inc.",
            "filings": [
                {
                    "form": "10-K",
                    "filed": "2025-11-01",
                    "period": "2025-09-28",
                    "accession": "0000320193-25-000123",
                    "primary_document": "aapl-20250928.htm",
                    "url": "https://www.sec.gov/Archives/edgar/data/320193/...",
                },
                ...
            ]
        }
    """
    cik, title = await resolve_cik(ticker_or_cik)
    url = _SUBMISSIONS_URL.format(cik=cik)

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        resp = await client.get(url, headers=_headers())
        resp.raise_for_status()
        data = resp.json()

    recent = data.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    dates = recent.get("filingDate", [])
    periods = recent.get("reportDate", [])
    accessions = recent.get("accessionNumber", [])
    primary_docs = recent.get("primaryDocument", [])

    cik_no_zeros = str(int(cik))  # for the archive URL
    filings = []
    for i, form in enumerate(forms):
        if form_types and form not in form_types:
            continue
        accession = accessions[i]
        accession_nodash = accession.replace("-", "")
        primary_doc = primary_docs[i] if i < len(primary_docs) else ""
        filings.append(
            {
                "form": form,
                "filed": dates[i] if i < len(dates) else "",
                "period": periods[i] if i < len(periods) else "",
                "accession": accession,
                "primary_document": primary_doc,
                "url": (
                    f"https://www.sec.gov/Archives/edgar/data/"
                    f"{cik_no_zeros}/{accession_nodash}/{primary_doc}"
                ),
            }
        )
        if len(filings) >= limit:
            break

    return {
        "input": ticker_or_cik,
        "cik": cik,
        "name": title,
        "filings": filings,
    }


async def fetch_filing_text(url: str, max_chars: int = 80_000) -> str:
    """Fetch a filing document and return its text content.

    For .htm/.html documents this returns the raw HTML; the caller (or
    Claude) can read it. For text files it returns the text directly.
    Output is truncated to max_chars so we don't blow up the context window.
    """
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, follow_redirects=True) as client:
        resp = await client.get(url, headers=_headers_www())
        resp.raise_for_status()
        text = resp.text
    if len(text) > max_chars:
        text = text[:max_chars] + f"\n\n[... truncated, {len(text) - max_chars} more chars ...]"
    return text
