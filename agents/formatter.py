"""
FORMATTER
---------
Step 5: Take the conflict-checked, extracted data and lay it out into
the exact Markdown structure the assignment asks for: Executive Summary,
Basic Details, Biography, Career Timeline, Education, Interests,
Net Worth, Recent News, and References.

Conflicting fields are rendered as a badge with all competing values
listed side by side, so a reader can see the disagreement instead of
being handed one made-up number.
"""


def _field_line(label, field_flags):
    if not field_flags or not field_flags.get("values"):
        return f"- **{label}:** Not publicly available"
    if field_flags["status"] == "conflicting":
        lines = [f"- **{label}:** ⚠️ Conflicting information found"]
        for v in field_flags["values"]:
            lines.append(f"  - {v['value']} (source: {v['source_url']})")
        return "\n".join(lines)
    v = field_flags["values"][0]
    return f"- **{label}:** {v['value']} (source: {v['source_url']})"


def _as_list(value):
    """
    Guard against upstream fields that should be a list of items but
    sometimes come through as a bare string (e.g. "Not publicly available",
    or a stray single value) or None. Iterating a string with a for-loop
    silently walks it character-by-character, so we catch that here
    instead of letting it happen downstream.
    """
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]


def _list_line(item):
    """
    Render a single list entry (career event, education item, interest,
    news item, etc.) regardless of whether upstream gave us a plain
    string or a structured dict. Falls back gracefully instead of
    crashing when the shape isn't what we expect.
    """
    if isinstance(item, dict):
        # Career timeline shape: {"year": ..., "event": ...}
        if "year" in item or "event" in item:
            year = item.get("year", "?")
            event = item.get("event", "")
            return f"- **{year}** — {event}"
        # Generic dict shape: try a "value"/"text" field, else dump it
        text = item.get("value") or item.get("text") or item.get("event")
        if text:
            return f"- {text}"
        return f"- {item}"
    # Plain string (or anything else) — just print it directly
    return f"- {item}"


def build_profile_markdown(name: str, context: str, extracted: dict, flagged: dict) -> str:
    sections = []

    sections.append(f"# PROFILE: {name.upper()}\n")
    sections.append(f"*Context: {context}*\n")

    # Executive Summary — built from biography summary field if available
    bio = extracted.get("biography", {}).get("fields", {}).get("summary")
    sections.append("## Executive Summary\n")
    sections.append(bio if bio else "Not publicly available.\n")

    # Basic Details
    sections.append("\n## Basic Details\n")
    bd_flags = flagged.get("basic_details", {})
    for label, key in [
        ("Full Name", "full_name"), ("Nationality", "nationality"),
        ("Current Role", "current_role"), ("Industry", "industry"),
        ("Current City", "current_city"), ("Current Country", "current_country"),
    ]:
        sections.append(_field_line(label, bd_flags.get(key)))

    # Biography (full)
    sections.append("\n\n## Biography\n")
    sections.append(bio if bio else "Not publicly available.")

    # Career Timeline
    sections.append("\n\n## Career Timeline\n")
    events = _as_list(extracted.get("career_timeline", {}).get("fields", {}).get("events", []))
    if events:
        for e in events:
            sections.append(_list_line(e))
    else:
        sections.append("Not publicly available.")

    # Education
    sections.append("\n\n## Education\n")
    edu_items = _as_list(extracted.get("education", {}).get("fields", {}).get("items", []))
    if edu_items:
        for item in edu_items:
            sections.append(_list_line(item))
    else:
        sections.append("Not publicly available.")

    # Interests
    sections.append("\n\n## Interests\n")
    interests = _as_list(extracted.get("interests", {}).get("fields", {}).get("items", []))
    if interests:
        for item in interests:
            sections.append(_list_line(item))
    else:
        sections.append("Not publicly available.")

    # Net Worth
    sections.append("\n\n## Estimated Net Worth\n")
    nw_flags = flagged.get("net_worth", {}).get("estimates")
    sections.append(_field_line("Net Worth", nw_flags))

    # Recent News
    sections.append("\n\n## Recent News / Public Activities\n")
    news_items = _as_list(extracted.get("recent_news", {}).get("fields", {}).get("items", []))
    if news_items:
        for item in news_items:
            sections.append(_list_line(item))
    else:
        sections.append("Not publicly available.")

    # References — collect every unique source URL used across all sections
    sections.append("\n\n## References / Source Links\n")
    all_urls = set()
    for data in extracted.values():
        for fact in data.get("facts", []):
            if fact.get("source_url"):
                all_urls.add(fact["source_url"])
    if all_urls:
        for url in sorted(all_urls):
            sections.append(f"- {url}")
    else:
        sections.append("No sources retrieved.")

    sections.append("\n\n*Note: Compiled automatically from publicly available sources. "
                     "Fields marked \"Not publicly available\" had no supporting source; "
                     "fields marked ⚠️ had conflicting values across sources.*")

    return "\n".join(sections)