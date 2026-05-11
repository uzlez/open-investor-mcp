"""Hacker News client.

Uses the public Firebase API: no auth, no rate limits in practice.
Useful for early signals on product launches, outages, tech shifts, and
the general mood of the developer community on a given company.

Docs: https://github.com/HackerNews/API
"""
from __future__ import annotations

import asyncio
from typing import Any

import httpx

from ..config import HTTP_TIMEOUT

_BASE = "https://hacker-news.firebaseio.com/v0"


async def _fetch_item(client: httpx.AsyncClient, item_id: int) -> dict[str, Any] | None:
    try:
        resp = await client.get(f"{_BASE}/item/{item_id}.json")
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPError:
        return None


async def top_stories(limit: int = 20) -> list[dict[str, Any]]:
    """Return the current top stories on HN with title, URL, score, comments."""
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        resp = await client.get(f"{_BASE}/topstories.json")
        resp.raise_for_status()
        ids: list[int] = resp.json()[:limit]
        items = await asyncio.gather(*[_fetch_item(client, i) for i in ids])

    stories = []
    for item in items:
        if not item:
            continue
        stories.append(
            {
                "id": item.get("id"),
                "title": item.get("title", ""),
                "by": item.get("by", ""),
                "score": item.get("score", 0),
                "comments": item.get("descendants", 0),
                "url": item.get("url") or f"https://news.ycombinator.com/item?id={item.get('id')}",
                "hn_url": f"https://news.ycombinator.com/item?id={item.get('id')}",
                "time": item.get("time", 0),
            }
        )
    return stories
