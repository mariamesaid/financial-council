import json
from pathlib import Path
from langchain_core.tools import tool
from core.rules import get_doa_tier, compute_financial_metrics, evaluate_signoff_requirements
from infra.config import Settings, get_settings
from core.rules import evaluate_signoff_requirements

MAX_WEB_SEARCH_CHARS = 1000

def load_policies(policies_path:Path |None =None) -> list[dict]:
    """Load corporate policies from a JSON file."""
    if policies_path is None:
        policies_path = get_settings().policies_path
    with open(policies_path, "r") as f:
        return json.load(f)

def search_policies_text(topic:str ,policies_path:Path |None =None) -> str:
    """Search for relevant policies based on a topic."""
    policies = load_policies(policies_path)
    tokens={word.strip(".,?!").lower() for word in topic.split() if len(word) > 2}
    scored: list[tuple[int,dict]] = []
    for policy in policies:
        haystack = " ".join(
        [policy.get("topic",""), policy.get("rule","") ," ".join(policy.get("clauses",[] ))]
        ).lower()
        hits = sum(1 for tok in tokens if tok in haystack)
        if hits > 0:
            scored.append((hits, policy))
            
    scored.sort(key=lambda pair: pair[0], reverse=True)
    top_items =[policy for _, policy in scored[:3] or policies[:3]]
    
    lines = [
        f"[{policy['topic']}] {policy['rule']}\n"
        + "\n".join(f"- {clause}" for clause in policy.get("clauses", []))
        for policy in top_items
    ]
    return "\n\n".join(lines)

@tool
def check_policy(topic:str) ->str:
    """lookup internal delegation of authority (DOA) policies based on a topic."""
    return search_policies_text(topic)

@tool
def calculate_financials(amount:float,expected_annual_benedit:float,project_years:int, discount_rate:float =0.10) -> str:
    """ calculate exact DOA approval tier npv, roi, payback months and total benefit for a proposal."""
    
    metrics = compute_financial_metrics(amount, expected_annual_benedit, project_years, discount_rate)
    
    doa_tier = get_doa_tier(amount)
    return json.dumps({"doa_tier":doa_tier, **metrics}, indent=2)
@tool
def search_web(query:str) ->str:
    """ perform a web search for vendor compliance, SaaS  compliance , or matching results and return top results """
    try:
        from ddgs import DDGS
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=3))
            if not results:
                return f"No results found for query: {query}"
            
            formatted =[
                f"-{r.get('title','result')}: {r.get('body','')} (URL: {r.get('url','')})" for r in results
            ]
            return "\n".join(formatted)
    except Exception as e:
        return f"An error occurred while searching the web: {e}"

