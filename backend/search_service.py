"""
Search API integration: DuckDuckGo (ddgs) text + news as two sources.
Rate limiting and error handling included.
"""

import time
from ddgs import DDGS

# Rate limit: delay between search calls (seconds)
SEARCH_DELAY = 1.0
MAX_RESULTS_PER_QUERY = 8


def _search_text(query: str) -> list[dict]:
    """Run DDGS text search. Returns list of {title, href, body}."""
    try:
        ddgs = DDGS()
        results = list(ddgs.text(query, max_results=MAX_RESULTS_PER_QUERY, backend="duckduckgo"))
        return results
    except Exception:
        return []


def _search_news(query: str) -> list[dict]:
    """Run DDGS news search. Returns list of {title, url, body, date, source}."""
    try:
        ddgs = DDGS()
        results = list(ddgs.news(query, max_results=MAX_RESULTS_PER_QUERY, backend="duckduckgo"))
        # Normalize to same shape: url, title, body
        out = []
        for r in results:
            out.append({
                "title": r.get("title", ""),
                "href": r.get("url", ""),
                "body": r.get("body", ""),
                "source_type": "news",
            })
        return out
    except Exception:
        return []


def fetch_search_results(queries: list[str]) -> tuple[list[dict], list[dict]]:
    """
    Run text and news search for each query. Returns (text_results, news_results).
    Each result has: title, href, body; news also has source_type="news".
    Rate limiting applied between calls.
    """
    all_text = []
    all_news = []
    seen_urls = set()

    for i, q in enumerate(queries):
        if i > 0:
            time.sleep(SEARCH_DELAY)
        text_results = _search_text(q)
        for r in text_results:
            url = r.get("href", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                r["source_type"] = "text"
                all_text.append(r)
        time.sleep(SEARCH_DELAY)
        news_results = _search_news(q)
        for r in news_results:
            url = r.get("href", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_news.append(r)
    return all_text, all_news
