"""
Name extraction from search snippets and source validation.
Extracts first/last name from title and body; records source URL; assigns confidence.
"""

import re
from urllib.parse import urlparse

# Credible domains (snippets from these get higher confidence)
CREDIBLE_DOMAINS = {
    "linkedin.com",
    "wikipedia.org",
    "wikimedia.org",
    "crunchbase.com",
    "bloomberg.com",
    "reuters.com",
    "bbc.com",
    "bbc.co.uk",
    "nytimes.com",
    "wsj.com",
    "forbes.com",
    "techcrunch.com",
    "theguardian.com",
    "apnews.com",
    "prnewswire.com",
    "businesswire.com",
    "presswire.com",
    "sec.gov",
    "investor.",
}

# Pattern: 2–4 consecutive capitalized words (likely "First Last" or "First Middle Last")
# Avoids common false positives like "Chief Executive Officer"
TITLE_PATTERN = re.compile(
    r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\b"
)
# Exclude job titles and common words that are not names
SKIP_WORDS = {
    "chief", "executive", "officer", "president", "vice", "director",
    "manager", "senior", "global", "head", "general", "company",
    "international", "business", "financial", "technology", "marketing",
    "operations", "human", "resources", "product", "digital", "information",
    "security", "data", "managing", "founder", "co-founder", "chairman",
    "board", "member", "team", "group", "division", "department",
    "linkedin", "wikipedia", "facebook", "google", "apple", "amazon",
    "microsoft", "meta", "twitter", "inc", "ltd", "corp", "llc",
}


def _domain_credibility(url: str) -> float:
    """Return 0.0–1.0 based on domain credibility."""
    try:
        netloc = urlparse(url).netloc.lower()
        if not netloc:
            return 0.3
        domain = netloc.replace("www.", "")
        for cred in CREDIBLE_DOMAINS:
            if cred in domain:
                return 0.9
        # Official-looking or news
        if any(x in domain for x in [".com", ".org", ".co.", "news"]):
            return 0.6
        return 0.4
    except Exception:
        return 0.3


def _is_likely_name(words: list[str]) -> bool:
    """Heuristic: avoid job-title phrases."""
    lower = [w.lower() for w in words]
    if any(w in SKIP_WORDS for w in lower):
        return False
    if len(lower) == 2 and lower[0] == lower[1]:
        return False
    return True


def _extract_candidate_names(text: str) -> list[tuple[str, str]]:
    """
    Extract candidate (first_name, last_name) from text.
    Returns list of (first, last) where last may be "Last" or "Middle Last".
    """
    if not text or not text.strip():
        return []
    candidates = []
    for m in TITLE_PATTERN.finditer(text):
        phrase = m.group(1)
        parts = phrase.split()
        if len(parts) < 2 or len(parts) > 4:
            continue
        if not _is_likely_name(parts):
            continue
        first = parts[0]
        last = " ".join(parts[1:])
        candidates.append((first, last))
    return candidates


def extract_from_results(text_results: list[dict], news_results: list[dict], company: str, designation: str) -> dict:
    """
    From combined text + news results, extract the best (first_name, last_name),
    source_url, current_title, and confidence_score. Cross-validates from two sources.
    """
    company_lower = company.lower()
    designation_lower = designation.lower()
    # Combine and prefer credible + relevant
    combined = []
    for r in text_results:
        combined.append({**r, "source_type": "text"})
    for r in news_results:
        combined.append(r)

    # Score each result: has company/designation in title or body, domain credibility
    name_scores = {}  # (first, last) -> { score, sources[], best_url }

    for r in combined:
        title = r.get("title", "")
        body = r.get("body", "")
        url = r.get("href", "")
        text = f"{title} {body}"
        cred = _domain_credibility(url)
        # Relevance: company or designation in snippet
        rel = 0.0
        if company_lower in title.lower() or company_lower in body.lower():
            rel += 0.5
        if designation_lower in title.lower() or designation_lower in body.lower():
            rel += 0.3
        for first, last in _extract_candidate_names(text):
            key = (first, last)
            score = cred + rel + (0.2 if r.get("source_type") == "news" else 0.1)
            if key not in name_scores or score > name_scores[key]["score"]:
                name_scores[key] = {
                    "score": score,
                    "sources": name_scores.get(key, {}).get("sources", []) + [url],
                    "best_url": url,
                    "title_snippet": title,
                }
    # Cross-validation: names that appear in more than one source get a boost
    for key, data in name_scores.items():
        unique_sources = len(set(data["sources"]))
        if unique_sources >= 2:
            data["score"] += 0.25
        data["source_count"] = unique_sources

    if not name_scores:
        return {
            "first_name": None,
            "last_name": None,
            "current_title": designation,
            "source_url": None,
            "confidence_score": 0.0,
            "found": False,
            "message": "No person name could be extracted from search results.",
        }

    best_key = max(name_scores.keys(), key=lambda k: name_scores[k]["score"])
    data = name_scores[best_key]
    first, last = best_key
    # Normalize confidence to 0–1
    confidence = min(1.0, data["score"] / 1.5)
    return {
        "first_name": first,
        "last_name": last,
        "current_title": designation,
        "source_url": data["best_url"],
        "confidence_score": round(confidence, 2),
        "found": True,
        "source_count": data["source_count"],
        "message": f"Name found (cross-validated in {data['source_count']} source(s)).",
    }
