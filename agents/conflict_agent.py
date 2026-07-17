"""
CONFLICT AGENT
--------------
Step 4: Look through the extracted facts for each field. If two or more
sources gave meaningfully different values for the same field (e.g. two
different net worth figures, two different nationalities), mark that
field as "conflicting" and keep all the values + their sources instead
of silently picking one. This is the "handling of missing or conflicting
information" requirement from the brief, made explicit and visible
rather than hidden inside a single LLM guess.
"""

from collections import defaultdict
from utils.logger import log


def _coerce_value_to_str(section, field, value):
    """
    fact["value"] is supposed to always be a plain string, but upstream
    extraction is LLM-driven and can still hand us a list, dict, number,
    or None despite our best efforts. Rather than let .strip() blow up
    on a non-string, normalize here and log so a shape mismatch is
    visible instead of silently swallowed or crashing the whole run.
    """
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        # Shouldn't normally happen (extractor splits these into separate
        # facts), but if one slips through, join it rather than crash.
        log("CONFLICT_CHECK", f"'{section}.{field}': fact value was a list "
                               f"{value!r} — joining into one string")
        return ", ".join(str(v) for v in value)
    if isinstance(value, dict):
        log("CONFLICT_CHECK", f"'{section}.{field}': fact value was a dict "
                               f"{value!r} — using its 'value' key or str()")
        return str(value.get("value", value))
    # numbers, bools, etc.
    return str(value)


def check_conflicts(extracted: dict) -> dict:
    """
    For every section, group facts by field name. If a field has more
    than one distinct value across sources, flag it as conflicting.
    """
    flagged = {}

    for section, data in extracted.items():
        facts = data.get("facts", []) or []
        by_field = defaultdict(list)
        for fact in facts:
            if not isinstance(fact, dict):
                log("CONFLICT_CHECK", f"'{section}': skipping non-dict fact entry {fact!r}")
                continue
            field = fact.get("field", "unknown")
            value = _coerce_value_to_str(section, field, fact.get("value")).strip()
            if value and value.lower() != "not publicly available":
                by_field[field].append({"value": value, "source_url": fact.get("source_url")})

        section_flags = {}
        for field, entries in by_field.items():
            distinct_values = {e["value"] for e in entries}
            if len(distinct_values) > 1:
                section_flags[field] = {
                    "status": "conflicting",
                    "values": entries,
                }
                log("CONFLICT_CHECK", f"'{section}.{field}': {len(distinct_values)} differing values found")
            else:
                section_flags[field] = {
                    "status": "consistent",
                    "values": entries,
                }

        flagged[section] = section_flags

    return flagged