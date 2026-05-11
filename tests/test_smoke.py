"""Smoke tests — run against the real upstream APIs.

These are intentionally light (a few items per source) so they can be
re-run cheaply. Use `pytest tests/ -k smoke -s` to see live output.

Skip the FRED test unless FRED_API_KEY is set.
"""
from __future__ import annotations

import os
import asyncio

import pytest

from open_investor.sources import edgar, fred, hn, reddit, rss


@pytest.mark.asyncio
async def test_smoke_edgar():
    result = await edgar.recent_filings("AAPL", form_types=["10-K", "10-Q"], limit=2)
    assert result["name"]
    assert result["cik"]
    assert len(result["filings"]) <= 2
    for f in result["filings"]:
        assert f["accession"]
        assert f["url"].startswith("https://www.sec.gov/")


@pytest.mark.asyncio
async def test_smoke_news_general():
    items = await rss.fetch_general_news(sources=["yahoo_top"], limit=5)
    assert isinstance(items, list)
    if items:
        for it in items:
            assert it["title"]
            assert it["link"]


@pytest.mark.asyncio
async def test_smoke_news_ticker():
    items = await rss.fetch_ticker_news("AAPL", limit=5)
    assert isinstance(items, list)


@pytest.mark.asyncio
async def test_smoke_reddit():
    posts = await reddit.top_posts(subreddits=["investing"], limit_per_sub=3)
    assert isinstance(posts, list)


@pytest.mark.asyncio
async def test_smoke_hn():
    stories = await hn.top_stories(limit=3)
    assert len(stories) <= 3
    for s in stories:
        assert s["title"]


@pytest.mark.skipif(
    not os.environ.get("FRED_API_KEY"),
    reason="FRED_API_KEY not set",
)
@pytest.mark.asyncio
async def test_smoke_fred():
    result = await fred.get_series("UNRATE", limit=3)
    assert result["series_id"] == "UNRATE"
    assert result["observations"]
