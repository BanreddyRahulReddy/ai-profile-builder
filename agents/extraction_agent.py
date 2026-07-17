"""
EXTRACTION AGENT
----------------
Step 3: For each profile section, feed the retrieved source snippets to
an LLM and ask it to pull out ONLY the specific facts we need, as
structured JSON, with the source URL attached to every fact.

Two important rules baked into the prompt:
  1. If a fact isn't present in the sources, the LLM must use the
     correct "empty" value for that field's TYPE — "Not publicly
     available" for a string field, [] for a list field. (Previously
     this was one blanket rule that didn't distinguish types, which
     caused list fields to come back as the bare string "Not publicly
     available" and get iterated character-by-character downstream.)
  2. If sources disagree, the LLM must return ALL differing values
     (not pick one) — the conflict agent decides what to do with them.

This is what makes the workflow "structured output" + "grounded" rather
than just asking an LLM to write a paragraph from memory.
"""

import json
from groq import Groq
from utils.logger import log

MODEL = "llama-3.3-70b-versatile"

# Each field now carries its expected type alongside its name, so both
# the prompt we send and the validator we run after parsing agree on
# what "correct shape" means. "list_str" = list of strings,
# "list_dict" = list of objects, "str" = plain string.
SECTION_SCHEMAS = {
    "basic_details": [
        ("full_name", "str"), ("nationality", "str"), ("current_role", "str"),
        ("industry", "str"), ("current_city", "str"), ("current_country", "str"),
    ],
    "biography": [("summary", "str")],
    "career_timeline": [("events", "list_dict")],   # list of {year, event}
    "education": [("items", "list_str")],
    "interests": [("items", "list_str")],
    "net_worth": [("estimates", "list_dict")],       # list of {value, source_url}
    "recent_news": [("items", "list_str")],
}

_EMPTY_FOR_TYPE = {
    "str": "Not publicly available",
    "list_str": [],
    "list_dict": [],
}


def _build_prompt(section: str, name: str, context: str, sources: list) -> str:
    field_specs = SECTION_SCHEMAS[section]
    source_text = "\n\n".join(
        f"SOURCE_URL: {s['url']}\nCONTENT: {s['content'][:1200]}"
        for s in sources if s.get("content")
    )

    # Build a concrete JSON skeleton (real example values, not prose type
    # descriptions) for both the "found data" and "no data" case. Models
    # reliably copy the SHAPE of an example but will also copy literal
    # English words like "(LIST of strings)" if you put them in the value
    # position — so no type labels appear anywhere near a value slot.
    example_fields = {}
    empty_fields = {}
    for fname, ftype in field_specs:
        if ftype == "str":
            example_fields[fname] = "Example Real Value"
            empty_fields[fname] = "Not publicly available"
        elif ftype == "list_str":
            example_fields[fname] = ["Example item one", "Example item two"]
            empty_fields[fname] = []
        elif ftype == "list_dict":
            if fname == "events":
                example_fields[fname] = [{"year": "2020", "event": "Example event description"}]
            else:
                example_fields[fname] = [{"value": "Example value", "source_url": "https://example.com"}]
            empty_fields[fname] = []

    example_json = json.dumps({
        "fields": example_fields,
        "facts": [{"field": field_specs[0][0], "value": "Example Real Value",
                    "source_url": "https://example.com/source"}],
    }, indent=2)
    empty_json = json.dumps({"fields": empty_fields, "facts": []}, indent=2)

    return f"""You are extracting facts about "{name}" ({context}) for the
"{section}" section of a profile, using ONLY the sources below.

Required field names: {[f for f, _ in field_specs]}

Rules:
- Use ONLY information present in the sources. Do not use prior knowledge.
- Match the exact JSON structure shown in the examples below — same nesting,
  same value types (string vs list vs object). Never write a description of
  a type (like the words "list" or "string") as if it were a value.
- Every entry in "facts" must have a single plain-string "value" — if two
  sources disagree, create TWO separate entries in "facts" (same "field",
  different "value" and "source_url"), never one entry whose value is a list.
- If NO information is found for this entire section, respond with exactly
  this JSON (shown below as "IF NOTHING FOUND").
- If information IS found, respond in the shape shown below as "IF FOUND",
  populated with the real extracted data instead of the example text.
- Respond with ONLY valid JSON, no markdown fences, no commentary.

IF FOUND (structure example — replace example text with real data):
{example_json}

IF NOTHING FOUND (use exactly this when no source has any relevant info):
{empty_json}

SOURCES:
{source_text}
"""


def _validate_and_coerce(section: str, parsed: dict) -> dict:
    """
    Defensive layer: even with a clearer prompt, an LLM can still return
    the wrong shape. Check each field against its declared type and
    coerce/log rather than let bad shapes silently reach the formatter.
    """
    field_specs = SECTION_SCHEMAS[section]
    fields = parsed.get("fields", {}) or {}

    for fname, ftype in field_specs:
        value = fields.get(fname)

        if ftype in ("list_str", "list_dict"):
            if value is None:
                fields[fname] = []
            elif isinstance(value, str):
                # Model returned a bare string (e.g. "Not publicly available",
                # or a stray placeholder) where a list was required.
                log("EXTRACTOR", f"'{section}.{fname}': expected list, got string "
                                  f"{value!r} — coercing to []")
                fields[fname] = []
            elif not isinstance(value, list):
                log("EXTRACTOR", f"'{section}.{fname}': expected list, got "
                                  f"{type(value).__name__} — coercing to []")
                fields[fname] = []
            elif ftype == "list_dict":
                # Make sure every item is actually a dict; drop/log any that aren't.
                cleaned = []
                for item in value:
                    if isinstance(item, dict):
                        cleaned.append(item)
                    else:
                        log("EXTRACTOR", f"'{section}.{fname}': dropping non-dict "
                                          f"list item {item!r}")
                fields[fname] = cleaned

        elif ftype == "str":
            if value is None:
                fields[fname] = _EMPTY_FOR_TYPE["str"]
            elif not isinstance(value, str):
                log("EXTRACTOR", f"'{section}.{fname}': expected string, got "
                                  f"{type(value).__name__} — coercing via str()")
                fields[fname] = str(value)

    parsed["fields"] = fields

    # Normalize "facts" too: every fact's "value" must be a plain string.
    # If the model bundled disagreeing values into one fact as a list
    # (instead of separate facts, one per value, as instructed), split
    # them back out here rather than let a list reach downstream code
    # that expects fact["value"] to support string methods like .strip().
    raw_facts = parsed.get("facts", []) or []
    normalized_facts = []
    for fact in raw_facts:
        if not isinstance(fact, dict):
            log("EXTRACTOR", f"'{section}': dropping non-dict fact entry {fact!r}")
            continue
        value = fact.get("value")
        if isinstance(value, list):
            log("EXTRACTOR", f"'{section}.{fact.get('field')}': fact value was a "
                              f"list {value!r} — splitting into separate facts")
            for v in value:
                normalized_facts.append({
                    "field": fact.get("field"),
                    "value": v if isinstance(v, str) else str(v),
                    "source_url": fact.get("source_url"),
                })
        elif value is not None and not isinstance(value, str):
            fact["value"] = str(value)
            normalized_facts.append(fact)
        else:
            normalized_facts.append(fact)
    parsed["facts"] = normalized_facts

    return parsed


def extract_section(section: str, name: str, context: str, sources: list, groq_api_key: str) -> dict:
    """Call the LLM once per section and parse its structured JSON reply."""
    client = Groq(api_key=groq_api_key)

    if not sources:
        log("EXTRACTOR", f"'{section}': no sources retrieved, skipping LLM call")
        return {"fields": {}, "facts": [], "note": "No sources found"}

    prompt = _build_prompt(section, name, context, sources)

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0,
        )
        raw = response.choices[0].message.content
        parsed = json.loads(raw)
        parsed = _validate_and_coerce(section, parsed)
        log("EXTRACTOR", f"'{section}': extracted {len(parsed.get('facts', []))} facts")
        return parsed
    except Exception as e:
        log("EXTRACTOR", f"ERROR on section '{section}': {e}")
        return {"fields": {}, "facts": [], "note": f"Extraction failed: {e}"}


def extract_all(name: str, context: str, results_by_section: dict, groq_api_key: str) -> dict:
    """Run extraction for every section. Returns section -> extracted JSON."""
    extracted = {}
    for section, sources in results_by_section.items():
        extracted[section] = extract_section(section, name, context, sources, groq_api_key)
    return extracted