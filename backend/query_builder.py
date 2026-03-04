"""
Query construction: builds 2-3 search query variations and expands designation aliases.
"""

# Common designation aliases (short form -> full form) for smarter search coverage
DESIGNATION_ALIASES = {
    "ceo": "Chief Executive Officer",
    "cfo": "Chief Financial Officer",
    "cto": "Chief Technology Officer",
    "coo": "Chief Operating Officer",
    "cmo": "Chief Marketing Officer",
    "chro": "Chief Human Resources Officer",
    "cpo": "Chief Product Officer",
    "cio": "Chief Information Officer",
    "cso": "Chief Security Officer",
    "cdo": "Chief Digital Officer",
    "president": "President",
    "vp": "Vice President",
    "svp": "Senior Vice President",
    "evp": "Executive Vice President",
    "md": "Managing Director",
    "gm": "General Manager",
    "director": "Director",
    "head": "Head",
    "founder": "Founder",
    "co-founder": "Co-Founder",
    "chairman": "Chairman",
    "chairperson": "Chairperson",
}


def expand_designation(designation: str) -> list[str]:
    """Return designation and its expanded form(s) for query variety."""
    designation = designation.strip()
    if not designation:
        return []
    # Normalize for lookup (lowercase, no extra spaces)
    key = designation.lower().strip()
    expanded = [designation]
    if key in DESIGNATION_ALIASES:
        full = DESIGNATION_ALIASES[key]
        if full != designation:
            expanded.append(full)
    return list(dict.fromkeys(expanded))  # preserve order, no dupes


def build_search_queries(company: str, designation: str) -> list[str]:
    """
    Produce at least 2-3 query variations to maximize result coverage.
    Uses company + designation (and expanded alias when applicable).
    """
    company = company.strip()
    designation = designation.strip()
    if not company or not designation:
        return []

    designations = expand_designation(designation)
    queries = []

    # Query 1: "Company Name CEO" (or given designation)
    queries.append(f"{company} {designation}")

    # Query 2: "Company Name Chief Executive Officer" if we have an alias
    if len(designations) > 1:
        queries.append(f"{company} {designations[1]}")

    # Query 3: "Company designation name" (e.g. "Facebook CEO name")
    queries.append(f"{company} {designation} name")

    return list(dict.fromkeys(queries))[:3]  # at most 3 unique
