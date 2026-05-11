"""open-investor-mcp: MCP server entry point.

Exposes tools backed by free public APIs:
    - SEC EDGAR (filings)
    - RSS news (Yahoo / MarketWatch / CNBC / Seeking Alpha / Reuters / FT)
    - FRED macro data (US Federal Reserve, free API key required)
    - Reddit finance subreddit sentiment
    - Hacker News tech signal

Run locally (stdio transport):
    open-investor-mcp

Configure in Claude Desktop's claude_desktop_config.json:
    {
      "mcpServers": {
        "open-investor": {
          "command": "open-investor-mcp",
          "env": {
            "OPEN_INVESTOR_USER_AGENT": "Your Name your@email.com",
            "FRED_API_KEY": "your-key-here"
          }
        }
      }
    }
"""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from .sources import edgar, fred, hn, reddit, rss

mcp = FastMCP("open-investor")


# ---------------------------------------------------------------------------
# SEC EDGAR
# ---------------------------------------------------------------------------

@mcp.tool()
async def sec_recent_filings(
    ticker_or_cik: str,
    form_types: list[str] | None = None,
    limit: int = 10,
) -> dict[str, Any]:
    """List a company's most recent SEC filings.

    Args:
        ticker_or_cik: A ticker symbol like "AAPL" or a numeric CIK like "320193".
        form_types: Optional filter, e.g. ["10-K", "10-Q", "8-K", "S-1", "DEF 14A"].
                    Omit or pass None to include every filing type.
        limit: Maximum number of filings to return (default 10).

    Returns the company name, CIK, and a list of filings with form type,
    filing date, period, accession number, and a direct URL to the document.
    Use sec_fetch_filing afterwards to read the contents of a specific filing.
    """
    return await edgar.recent_filings(ticker_or_cik, form_types=form_types, limit=limit)


@mcp.tool()
async def sec_fetch_filing(url: str, max_chars: int = 80_000) -> str:
    """Fetch the text/HTML of a specific SEC filing document.

    Args:
        url: The full Archives URL returned by sec_recent_filings.
        max_chars: Hard cap on returned characters to keep context manageable.
    """
    return await edgar.fetch_filing_text(url, max_chars=max_chars)


# ---------------------------------------------------------------------------
# Financial news RSS
# ---------------------------------------------------------------------------

@mcp.tool()
async def news_headlines(
    sources: list[str] | None = None,
    limit: int = 25,
) -> list[dict[str, Any]]:
    """Aggregate the latest financial news headlines from free RSS sources.

    Args:
        sources: Optional list of source keys to pull from. Run
                 news_list_sources() to see what's available.
                 None means "all curated sources".
        limit: Total number of items to return, newest first.

    Each item has title, link, summary, published timestamp (ISO 8601 UTC),
    and the source name.
    """
    return await rss.fetch_general_news(sources=sources, limit=limit)


@mcp.tool()
async def news_for_ticker(ticker: str, limit: int = 20) -> list[dict[str, Any]]:
    """Latest news for a specific ticker from Yahoo Finance's per-symbol RSS feed.

    Args:
        ticker: e.g. "AAPL", "NVDA", "TSLA".
        limit: Max items to return.
    """
    return await rss.fetch_ticker_news(ticker, limit=limit)


@mcp.tool()
def news_list_sources() -> list[dict[str, str]]:
    """List the available general news RSS sources and their keys."""
    return rss.list_general_sources()


# ---------------------------------------------------------------------------
# FRED macro
# ---------------------------------------------------------------------------

@mcp.tool()
async def fred_series(series_id: str, limit: int = 20, sort_desc: bool = True) -> dict[str, Any]:
    """Fetch recent observations for a FRED economic series.

    Args:
        series_id: e.g. "GDP", "CPIAUCSL", "UNRATE", "DGS10", "FEDFUNDS",
                   "T10Y2Y", "M2SL", "PAYEMS".
        limit: Number of observations.
        sort_desc: Newest first when True.

    Requires the FRED_API_KEY environment variable. Free key at
    https://fred.stlouisfed.org/docs/api/api_key.html.
    """
    return await fred.get_series(series_id, limit=limit, sort_desc=sort_desc)


@mcp.tool()
async def fred_search(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Search FRED for series matching `query` (e.g. "unemployment Texas")."""
    return await fred.search_series(query, limit=limit)


# ---------------------------------------------------------------------------
# Reddit sentiment
# ---------------------------------------------------------------------------

@mcp.tool()
async def reddit_finance_posts(
    subreddits: list[str] | None = None,
    sort: str = "hot",
    limit_per_sub: int = 10,
) -> list[dict[str, Any]]:
    """Pull popular posts from finance subreddits for retail sentiment.

    Args:
        subreddits: List like ["investing", "stocks"]. None uses a sensible default
                    set of investing/value/wallstreetbets subs.
        sort: "hot" | "top" | "new" | "rising".
        limit_per_sub: Posts to pull per subreddit.

    Use this alongside news_for_ticker to triangulate signal vs. noise.
    """
    return await reddit.top_posts(
        subreddits=subreddits, sort=sort, limit_per_sub=limit_per_sub
    )


# ---------------------------------------------------------------------------
# Hacker News tech signal
# ---------------------------------------------------------------------------

@mcp.tool()
async def hn_top_stories(limit: int = 20) -> list[dict[str, Any]]:
    """Current top stories on Hacker News.

    Useful for early signals on product launches, outages, security incidents,
    and the developer community's reaction to tech companies.
    """
    return await hn.top_stories(limit=limit)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
