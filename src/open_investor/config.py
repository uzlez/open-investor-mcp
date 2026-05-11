"""Runtime configuration.

All sensitive or environment-specific values come from environment variables.
The User-Agent for SEC EDGAR is required by their fair-use policy
(https://www.sec.gov/os/accessing-edgar-data) and must identify the operator.
"""
from __future__ import annotations

import os

# SEC EDGAR requires a User-Agent identifying the user.
# Set OPEN_INVESTOR_USER_AGENT="Your Name your@email.com" in your env.
SEC_USER_AGENT = os.environ.get(
    "OPEN_INVESTOR_USER_AGENT",
    "open-investor-mcp contact@example.com",
)

# FRED requires a free API key from https://fred.stlouisfed.org/docs/api/api_key.html
FRED_API_KEY = os.environ.get("FRED_API_KEY", "")

# Reddit doesn't require auth for public JSON endpoints, but a unique
# User-Agent is required to avoid 429s.
REDDIT_USER_AGENT = os.environ.get(
    "OPEN_INVESTOR_REDDIT_UA",
    "open-investor-mcp/0.1 (+https://github.com/your-username/open-investor-mcp)",
)

# Default network timeout, in seconds.
HTTP_TIMEOUT = float(os.environ.get("OPEN_INVESTOR_HTTP_TIMEOUT", "20"))
