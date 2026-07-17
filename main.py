"""
MAIN ORCHESTRATOR
------------------
This is the entry point. It runs the five pipeline steps in order and
writes the final profile to disk. Run it with:

    python main.py --name "Satya Nadella" --context "CEO of Microsoft"

Pipeline:
  1. plan_queries        -> decide what to search for
  2. retrieve             -> tool call: Tavily web search
  3. extract_all          -> tool call: Groq LLM, structured JSON output
  4. check_conflicts      -> flag disagreements between sources
  5. build_profile_markdown -> assemble final report
"""

import argparse
import os
from dotenv import load_dotenv

from agents.search_agent import plan_queries, retrieve
from agents.extraction_agent import extract_all
from agents.conflict_agent import check_conflicts
from agents.formatter import build_profile_markdown
from utils.logger import log


def run(name: str, context: str) -> str:
    load_dotenv()
    tavily_key = os.environ.get("TAVILY_API_KEY")
    groq_key = os.environ.get("GROQ_API_KEY")

    if not tavily_key or not groq_key:
        raise EnvironmentError(
            "Missing API keys. Copy .env.example to .env and fill in "
            "TAVILY_API_KEY and GROQ_API_KEY (both have free tiers)."
        )

    log("PIPELINE", f"Starting profile build for '{name}' ({context})")

    # Step 1 + 2: plan queries, then retrieve sources
    queries = plan_queries(name, context)
    results_by_section = retrieve(queries, tavily_key)

    # Step 3: extract structured facts per section
    extracted = extract_all(name, context, results_by_section, groq_key)

    # Step 4: flag conflicting facts
    flagged = check_conflicts(extracted)

    # Step 5: format final Markdown profile
    profile_md = build_profile_markdown(name, context, extracted, flagged)

    log("PIPELINE", "Profile build complete")
    return profile_md


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI-powered public profile builder")
    parser.add_argument("--name", required=True, help="Name of the individual")
    parser.add_argument("--context", required=True, help="Short context, e.g. 'CEO of Microsoft'")
    parser.add_argument("--out", default="profile_output.md", help="Output file path")
    args = parser.parse_args()

    result = run(args.name, args.context)

    with open(args.out, "w", encoding="utf-8") as f:
        f.write(result)

    print(f"\nProfile written to {args.out}")
