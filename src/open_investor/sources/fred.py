"""FRED (Federal Reserve Economic Data) client.

Free, official, requires a personal API key obtained at:
  https://fred.stlouisfed.org/docs/api/api_key.html

Set the FRED_API_KEY env var before launching the server.

Useful series IDs:
  GDP        — US Gross Domestic Product
  CPIAUCSL   — Consumer Price Index
  UNRATE     — Unemployment Rate
  DGS10      — 10-Year Treasury yield
  FEDFUNDS   — Effective federal funds rate
  T10Y2Y     — 10Y-2Y spread (recession indicator)
  M2SL       — M2 money supply
  PAYEMS     — Nonfarm payrolls
"""
from __future__ import annotations

from typing import Any

import httpx

from ..config import FRED_API_KEY, HTTP_TIMEOUT

_BASE = "https://api.stlouisfed.org/fred"


def _require_key() -> None:
    if not FRED_API_KEY:
        raise RuntimeError(
            "FRED_API_KEY is not set. Get a free key at "
            "https://fred.stlouisfed.org/docs/api/api_key.html and export it "
            "before launching open-investor-mcp."
        )


async def get_series(
    series_id: str,
    limit: int = 20,
    sort_desc: bool = True,
) -> dict[str, Any]:
    """Return recent observations for a FRED series.

    Args:
        series_id: FRED series identifier, e.g. "GDP", "CPIAUCSL".
        limit: number of observations to return.
        sort_desc: newest observations first when True (the default).
    """
    _require_key()
    params = {
        "series_id": series_id,
        "api_key": FRED_API_KEY,
        "file_type": "json",
        "limit": str(limit),
        "sort_order": "desc" if sort_desc else "asc",
    }
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        # Pull series metadata + observations in parallel-friendly sequential calls.
        meta_resp = await client.get(
            f"{_BASE}/series", params={"series_id": series_id, "api_key": FRED_API_KEY, "file_type": "json"}
        )
        meta_resp.raise_for_status()
        meta = meta_resp.json().get("seriess", [{}])[0]

        obs_resp = await client.get(f"{_BASE}/series/observations", params=params)
        obs_resp.raise_for_status()
        obs = obs_resp.json().get("observations", [])

    return {
        "series_id": series_id,
        "title": meta.get("title", ""),
        "units": meta.get("units", ""),
        "frequency": meta.get("frequency", ""),
        "seasonal_adjustment": meta.get("seasonal_adjustment", ""),
        "observation_start": meta.get("observation_start", ""),
        "observation_end": meta.get("observation_end", ""),
        "observations": [
            {"date": o.get("date", ""), "value": o.get("value", "")}
            for o in obs
        ],
    }


async def search_series(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Search FRED for series matching `query`. Useful when you don't know the ID."""
    _require_key()
    params = {
        "search_text": query,
        "api_key": FRED_API_KEY,
        "file_type": "json",
        "limit": str(limit),
    }
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        resp = await client.get(f"{_BASE}/series/search", params=params)
        resp.raise_for_status()
        data = resp.json()
    return [
        {
            "id": row.get("id", ""),
            "title": row.get("title", ""),
            "frequency": row.get("frequency", ""),
            "units": row.get("units", ""),
            "popularity": row.get("popularity", 0),
            "observation_start": row.get("observation_start", ""),
            "observation_end": row.get("observation_end", ""),
        }
        for row in data.get("seriess", [])
    ]
