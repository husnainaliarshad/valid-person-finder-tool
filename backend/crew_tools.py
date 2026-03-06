"""
Custom CrewAI tools for the Valid Person Finder agentic pipeline.
The Researcher agent uses these to search and optionally refine queries.
"""

import json
from query_builder import build_search_queries
from search_service import fetch_search_results
from extractor import extract_from_results


def _run_search_and_extract(company: str, designation: str, queries: list[str]) -> dict:
    """Run search for the given queries and extract person info. Returns our standard result dict."""
    text_results, news_results = fetch_search_results(queries)
    return extract_from_results(text_results, news_results, company, designation)


def _result_to_summary(result: dict) -> str:
    """Turn extraction result into a string summary for the LLM."""
    parts = [
        f"Found: {result.get('found', False)}",
        f"Confidence score: {result.get('confidence_score', 0)}",
        f"Source count: {result.get('source_count', 0)}",
    ]
    if result.get("found"):
        parts.extend([
            f"First name: {result.get('first_name')}",
            f"Last name: {result.get('last_name')}",
            f"Source URL: {result.get('source_url', 'N/A')}",
        ])
    parts.append(f"Message: {result.get('message', '')}")
    return "\n".join(parts)


def create_person_search_tool():
    """Create the main search tool used by the Researcher agent."""
    from crewai.tools import tool

    @tool("Person search")
    def person_search(company: str, designation: str) -> str:
        """Search for the person holding the given designation at the company.
        Uses multiple query variations (e.g. CEO and Chief Executive Officer).
        Returns: whether someone was found, their name if so, confidence score, source count, and source URL.
        If confidence is low (e.g. below 0.5) or no result, consider using the 'Refined search' tool with a different query."""
        company = (company or "").strip()
        designation = (designation or "").strip()
        if not company or not designation:
            return "Error: company and designation are required."
        queries = build_search_queries(company, designation)
        if not queries:
            return "Error: could not build search queries."
        result = _run_search_and_extract(company, designation, queries)
        summary = _result_to_summary(result)
        return summary

    return person_search


def create_refined_search_tool():
    """Create the refined-search tool so the Researcher can run an extra query if initial results are weak."""
    from crewai.tools import tool

    @tool("Refined search")
    def refined_search(company: str, designation: str, refined_query: str) -> str:
        """Run one additional search with a custom query to improve results.
        Use this when the initial Person search returned weak or no results.
        refined_query should be a full search phrase, e.g. 'Meta CEO 2024' or 'Facebook Chief Executive Officer name'."""
        company = (company or "").strip()
        designation = (designation or "").strip()
        refined_query = (refined_query or "").strip()
        if not refined_query:
            return "Error: refined_query is required."
        result = _run_search_and_extract(company, designation, [refined_query])
        return _result_to_summary(result)

    return refined_search
