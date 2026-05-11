"""Financial news RSS aggregator.

Pulls from a curated set of free public RSS feeds, normalises the
output, and supports per-ticker filters where the source offers them.

All feeds here are free to read for personal use. Respect each source's
terms if you publish derivative work.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any

import feedparser
import httpx
from dateutil import parser as dateparser

from ..config import HTTP_TIMEOUT

# Map of source key -> (display name, feed URL).
# Yahoo's per-ticker feed accepts a {ticker} placeholder, handled separately.
GENERAL_FEEDS: dict[str, tuple[str, str]] = {
    "yahoo_top": (
        "Yahoo Finance — Top Stories",
        "https://finance.yahoo.com/news/rssindex",
    ),
    "marketwatch_top": (
        "MarketWatch — Top Stories",
        "https://feeds.content.dowjones.io/public/rss/mw_topstories",
    ),
    "marketwatch_marketpulse": (
        "MarketWatch — MarketPulse",
        "https://feeds.content.dowjones.io/public/rss/mw_marketpulse",
    ),
    "cnbc_business": (
        "CNBC — Business",
        "https://www.cnbc.com/id/10001147/device/rss/rss.html",
    ),
    "cnbc_finance": (
        "CNBC — Finance",
        "https://www.cnbc.com/id/10000664/device/rss/rss.html",
    ),
    "seeking_alpha_market": (
        "Seeking Alpha — Market Currents",
        "https://seekingalpha.com/market_currents.xml",
    ),
    "reuters_business": (
        "Reuters — Business",
        "https://www.reutersagency.com/feed/?best-topics=business-finance&post_type=best",
    ),
    "ft_companies": (
        "FT — Companies (headlines)",
        "https://www.ft.com/companies?format=rss",
    ),
}

YAHOO_TICKER_FEED = (
    "https://feeds.finance.yahoo.com/rss/2.0/headline?s={ticker}&region=US&lang=en-US"
)


@dataclass
class NewsItem:
    source: str
    title: str
    link: str
    summary: str
    published: str  # ISO 8601 UTC, empty string if unknown
    tickers: list[str]  # tickers we matched against this item

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _parse_published(entry: Any) -> str:
    """Return an ISO-8601 UTC timestamp for the entry, or '' if unknown.

    feedparser entries support both attribute and dict-style access, so we
    use .get() for clean fallback through the common date fields.
    """
    for attr in ("published", "updated", "pubDate"):
        val = entry.get(attr) if hasattr(entry, "get") else getattr(entry, attr, None)
        if not val:
            continue
        try:
            dt = dateparser.parse(val)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).isoformat()
        except (ValueError, TypeError):
            continue
    return ""


def _strip_html(s: str) -> str:
    """Cheap HTML strip for RSS summaries — good enough for short blurbs."""
    if not s:
        return ""
    import re
    text = re.sub(r"<[^>]+>", "", s)
    text = re.sub(r"\s+", " ", text).strip()
    return text


async def _fetch_feed(client: httpx.AsyncClient, source_key: str, name: str, url: str) -> list[NewsItem]:
    try:
        resp = await client.get(
            url,
            headers={"User-Agent": "open-investor-mcp/0.1 (rss aggregator)"},
            follow_redirects=True,
        )
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
    except (httpx.HTTPError, Exception):
        return []

    items: list[NewsItem] = []
    for entry in parsed.entries:
        items.append(
            NewsItem(
                source=name,
                title=getattr(entry, "title", "").strip(),
                link=getattr(entry, "link", "").strip(),
                summary=_strip_html(getattr(entry, "summary", "") or getattr(entry, "description", "")),
                published=_parse_published(entry),
                tickers=[],
            )
        )
    return items


async def fetch_general_news(
    sources: list[str] | None = None,
    limit: int = 25,
) -> list[dict[str, Any]]:
    """Pull headlines from one or more general financial RSS feeds.

    Args:
        sources: optional list of source keys (see GENERAL_FEEDS). None = all.
        limit: total items to return, newest first.
    """
    chosen = sources or list(GENERAL_FEEDS.keys())
    chosen = [s for s in chosen if s in GENERAL_FEEDS]

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        results = await asyncio.gather(
            *[
                _fetch_feed(client, key, GENERAL_FEEDS[key][0], GENERAL_FEEDS[key][1])
                for key in chosen
            ]
        )

    items: list[NewsItem] = [item for batch in results for item in batch]
    items.sort(key=lambda it: it.published, reverse=True)
    return [it.to_dict() for it in items[:limit]]


async def fetch_ticker_news(ticker: str, limit: int = 20) -> list[dict[str, Any]]:
    """Pull headlines for a specific ticker from Yahoo's per-symbol RSS feed."""
    url = YAHOO_TICKER_FEED.format(ticker=ticker.upper())
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        items = await _fetch_feed(
            client, "yahoo_ticker", f"Yahoo Finance — {ticker.upper()}", url
        )
    for it in items:
        it.tickers = [ticker.upper()]
    items.sort(key=lambda it: it.published, reverse=True)
    return [it.to_dict() for it in items[:limit]]


def list_general_sources() -> list[dict[str, str]]:
    """Return the curated source catalog."""
    return [
        {"key": k, "name": name, "url": url}
        for k, (name, url) in GENERAL_FEEDS.items()
    ]
