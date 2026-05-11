"""Reddit sentiment from finance subreddits.

Reddit exposes public JSON endpoints by appending `.json` to any URL.
No auth required, but a unique User-Agent is mandatory or you get 429s.
"""
from __future__ import annotations

import asyncio
from typing import Any

import httpx

from ..config import HTTP_TIMEOUT, REDDIT_USER_AGENT

DEFAULT_SUBS = [
    "investing",
    "stocks",
    "SecurityAnalysis",
    "ValueInvesting",
    "wallstreetbets",
]


async def _fetch_sub(client: httpx.AsyncClient, sub: str, sort: str, limit: int) -> list[dict[str, Any]]:
    url = f"https://www.reddit.com/r/{sub}/{sort}.json"
    try:
        resp = await client.get(
            url,
            params={"limit": str(limit)},
            headers={"User-Agent": REDDIT_USER_AGENT},
            follow_redirects=True,
        )
        resp.raise_for_status()
        data = resp.json()
    except httpx.HTTPError:
        return []
    posts = []
    for child in data.get("data", {}).get("children", []):
        d = child.get("data", {})
        posts.append(
            {
                "subreddit": sub,
                "title": d.get("title", ""),
                "author": d.get("author", ""),
                "score": d.get("score", 0),
                "num_comments": d.get("num_comments", 0),
                "upvote_ratio": d.get("upvote_ratio", 0.0),
                "permalink": f"https://www.reddit.com{d.get('permalink', '')}",
                "url": d.get("url", ""),
                "selftext_excerpt": (d.get("selftext", "") or "")[:500],
                "created_utc": d.get("created_utc", 0),
                "flair": d.get("link_flair_text", ""),
            }
        )
    return posts


async def top_posts(
    subreddits: list[str] | None = None,
    sort: str = "hot",
    limit_per_sub: int = 10,
) -> list[dict[str, Any]]:
    """Pull hot/top posts from finance-focused subreddits.

    Args:
        subreddits: list of subreddit names (no /r/ prefix). None = sensible default.
        sort: "hot" | "top" | "new" | "rising"
        limit_per_sub: posts to pull per subreddit.
    """
    subs = subreddits or DEFAULT_SUBS
    sort = sort if sort in {"hot", "top", "new", "rising"} else "hot"
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        batches = await asyncio.gather(
            *[_fetch_sub(client, sub, sort, limit_per_sub) for sub in subs]
        )
    posts = [p for batch in batches for p in batch]
    posts.sort(key=lambda p: p["score"], reverse=True)
    return posts
