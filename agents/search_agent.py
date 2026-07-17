"""
SEARCH AGENT
------------
Step 1 (Planner):  Turn "Name + Context" into a list of targeted search
                    queries, one per profile section. This is what makes
                    the retrieval "multi-step" instead of one generic
                    Google search — each section gets its own query so
                    the results are focused.

Step 2 (Retriever): Fire each query at the Tavily search API (this is our
                    "tool call" — an external tool the pipeline invokes)
                    and collect the top results with their source URLs.

Returns a dict shaped like:
{
    "biography": [ {"url": ..., "content": ...}, ... ],
    "education": [ ... ],
    ...
}
"""

from tavily import TavilyClient
from utils.logger import log


def plan_queries(name: str, context: str) -> dict:
    """Generate one or more search queries per profile section."""
    queries = {
        "basic_details": [f"{name} {context} nationality current role"],
        "biography": [f"{name} {context} biography career"],
        "career_timeline": [f"{name} career history timeline positions"],
        "education": [f"{name} education degree university"],
        "interests": [f"{name} interests hobbies personal life"],
        "net_worth": [f"{name} net worth 2026"],
        "recent_news": [f"{name} {context} news 2026"],
    }
    log("PLANNER", f"Generated {sum(len(v) for v in queries.values())} queries across {len(queries)} sections")
    return queries


def retrieve(queries: dict, tavily_api_key: str, max_results_per_query: int = 4) -> dict:
    """Run every planned query through Tavily and collect results per section."""
    client = TavilyClient(api_key=tavily_api_key)
    results_by_section = {}

    for section, query_list in queries.items():
        section_results = []
        for q in query_list:
            try:
                response = client.search(
                    query=q,
                    max_results=max_results_per_query,
                    search_depth="basic",
                )
                for r in response.get("results", []):
                    section_results.append({
                        "url": r.get("url"),
                        "content": r.get("content", ""),
                    })
                log("RETRIEVER", f"'{q}' -> {len(response.get('results', []))} results")
            except Exception as e:
                # Don't let one failed query kill the whole run.
                log("RETRIEVER", f"ERROR on query '{q}': {e}")
        results_by_section[section] = section_results

    return results_by_section
