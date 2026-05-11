# open-investor-mcp

A free, open-source MCP server that gives Claude (or any MCP-compatible client) access to the data sources that actually matter for investment research — without paying for Bloomberg, S&P, or PitchBook.

It wraps five free public APIs into a single local MCP server:

| Source              | What it gives you                                                   | Auth                                  |
| ------------------- | ------------------------------------------------------------------- | ------------------------------------- |
| **SEC EDGAR**       | Every 10-K, 10-Q, 8-K, S-1, and proxy for any US public company.    | None (User-Agent required)            |
| **Financial news**  | Yahoo Finance, MarketWatch, CNBC, Seeking Alpha, Reuters, FT.       | None                                  |
| **FRED**            | US macro data: rates, inflation, employment, yield curve, M2, etc.  | Free API key from St. Louis Fed       |
| **Reddit**          | Top posts in r/investing, r/stocks, r/SecurityAnalysis, r/wsb, etc. | None (custom User-Agent required)     |
| **Hacker News**     | Top stories for tech / product-launch / outage signal.              | None                                  |

Everything is read-only and cached in-memory per session.

## Why this exists

S&P Global, PitchBook, Bloomberg, and Moody's are gated behind enterprise licenses. But most of the actual edge in investment research comes from primary sources (filings) and macro data — both of which are free and official. This repo packages those sources into an MCP server so Claude can read them on your behalf.

If you give Claude one investment-related connector, give it this one.

## Quick start (Claude Desktop)

```bash
git clone https://github.com/your-username/open-investor-mcp.git
cd open-investor-mcp
pip install -e .
```

Then in `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "open-investor": {
      "command": "open-investor-mcp",
      "env": {
        "OPEN_INVESTOR_USER_AGENT": "Your Name your@email.com",
        "FRED_API_KEY": "your-fred-key-or-leave-empty"
      }
    }
  }
}
```

Restart Claude Desktop. The tools below will appear in the connector list.

## Quick start (Claude Code / CLI)

```bash
claude mcp add open-investor -- open-investor-mcp
```

Or with `uvx` if you don't want to clone:

```bash
claude mcp add open-investor -- uvx --from git+https://github.com/your-username/open-investor-mcp open-investor-mcp
```

## Environment variables

| Variable                      | Required?              | Purpose                                          |
| ----------------------------- | ---------------------- | ------------------------------------------------ |
| `OPEN_INVESTOR_USER_AGENT`    | Strongly recommended   | SEC EDGAR requires identifying yourself.         |
| `FRED_API_KEY`                | Required for FRED      | Free, takes 30s: <https://fred.stlouisfed.org/docs/api/api_key.html> |
| `OPEN_INVESTOR_REDDIT_UA`     | Optional               | Override Reddit User-Agent if you hit rate limits. |
| `OPEN_INVESTOR_HTTP_TIMEOUT`  | Optional               | HTTP timeout in seconds (default 20).            |

## Available tools

| Tool                      | What it does                                              |
| ------------------------- | --------------------------------------------------------- |
| `sec_recent_filings`      | List recent SEC filings for a company.                    |
| `sec_fetch_filing`        | Fetch the text/HTML of a specific filing.                 |
| `news_headlines`          | Aggregated financial news across all configured RSS feeds.|
| `news_for_ticker`         | Per-ticker news from Yahoo Finance's RSS feed.            |
| `news_list_sources`       | List the available RSS news sources.                      |
| `fred_series`             | Recent observations for a FRED series ID.                 |
| `fred_search`             | Search FRED for series by keyword.                        |
| `reddit_finance_posts`    | Hot/top posts from finance subreddits.                    |
| `hn_top_stories`          | Current Hacker News top stories.                          |

## Example prompts

Once installed, you can ask Claude things like:

- "Pull the latest 8-Ks for NVDA from the last 30 days and summarize anything material."
- "What's the 10Y-2Y yield spread been doing? Use FRED series T10Y2Y."
- "Show me the top posts in r/SecurityAnalysis this week and tell me which tickers come up most."
- "Compare the news flow for AMD vs INTC over the last few days. Anything notable?"
- "Has anything broken on Hacker News today that might move a stock?"

## Contributing

Want to add a source? Each module under `src/open_investor/sources/` is self-contained — copy one of them as a template, then expose your function as an `@mcp.tool()` in `server.py`. PRs welcome.

Ideas for new sources (all free or freemium):

- IEX Cloud free tier
- Alpha Vantage free tier
- Polygon.io free tier
- World Bank Open Data
- BLS (Bureau of Labor Statistics) API
- Treasury Direct yield curve
- Reuters Eikon Open (where available)
- arXiv (for technical due diligence on R&D-heavy companies)

## Responsible use

Each upstream source has its own terms. This repo only fetches publicly available data on the user's behalf — it doesn't redistribute it. If you republish or build a product on top, check each source's terms.

The SEC asks API users to identify themselves and stay under 10 requests/second. Reddit asks for a unique User-Agent. Both rules are enforced in code.

## License

MIT. See [LICENSE](LICENSE).
