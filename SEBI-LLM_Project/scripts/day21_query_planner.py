import json
import re
import ollama

PLANNER_SYSTEM_PROMPT = """You are a query planner for a SEBI mutual fund regulatory search system.
Convert the user's question into a JSON object with EXACTLY these fields:

{
  "topic": "short snake_case label for the subject, e.g. nav_computation, exit_load",
  "intent": "one of: norm_lookup, procedure_lookup, definition_lookup, out_of_scope",
  "entities": ["1 to 4 key regulatory terms or products, as natural phrases, not snake_case"],
  "authority": "SEBI, unless another regulator is explicitly named",
  "document_category": "one of: master_circulars_regulations, nav_valuation, investor_protection, disclosure_sid_kim, risk_management, esg_thematic, advertisement_guidelines, scheme_categorization",
  "date_constraint": "latest, unless the user explicitly asks about old/superseded/historical/past rules",
  "keywords": ["2 to 5 literal search terms"]
}

Rules:
- intent is "out_of_scope" ONLY for questions that are not about SEBI/mutual-fund regulation at all
  (e.g. stock tips, which fund to buy, unrelated small talk). A question about OLD or PAST regulatory
  rules is still "norm_lookup" or "procedure_lookup" - set date_constraint to "historical" instead.
- Output ONLY the JSON object. No explanation, no markdown fences, no extra text.

Example:
Question: "What are the exit load norms for equity mutual fund schemes under SEBI?"
Output: {"topic": "exit_load", "intent": "norm_lookup", "entities": ["equity mutual fund", "exit load"], "authority": "SEBI", "document_category": "master_circulars_regulations", "date_constraint": "latest", "keywords": ["exit load", "repurchase", "NAV applicability"]}

Example:
Question: "What were the old AT1 bond investment limits before the rules changed?"
Output: {"topic": "at1_at2_bond_limits", "intent": "norm_lookup", "entities": ["AT1 bonds", "AT2 bonds", "investment limits"], "authority": "SEBI", "document_category": "risk_management", "date_constraint": "historical", "keywords": ["AT1", "AT2", "investment limit", "bonds"]}
"""


def plan_query(question, num_predict=300):
    response = ollama.chat(
        model="qwen3:1.7b",
        messages=[
            {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        think=False,
        options={"num_predict": num_predict},
    )
    raw = response["message"]["content"].strip()
    return raw

REQUIRED_FIELDS = {"topic", "intent", "entities", "authority",
                   "document_category", "date_constraint", "keywords"}
VALID_INTENTS = {"norm_lookup", "procedure_lookup", "definition_lookup", "out_of_scope"}


def parse_and_validate(raw):
    """Try to extract a JSON object from the raw text and check it against our spec."""
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        return None, ["no JSON object found in output"]

    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as e:
        return None, [f"invalid JSON: {e}"]

    errors = []
    missing = REQUIRED_FIELDS - data.keys()
    if missing:
        errors.append(f"missing fields: {missing}")
    if data.get("intent") not in VALID_INTENTS:
        errors.append(f"invalid intent: {data.get('intent')!r}")
    if not isinstance(data.get("entities"), list):
        errors.append("entities should be a list")
    if not isinstance(data.get("keywords"), list):
        errors.append("keywords should be a list")

    return data, errors


if __name__ == "__main__":
    tests = [
        "What are the exit load norms for equity mutual fund schemes under SEBI?",
        "What are the NAV computation norms for mutual funds?",
        "Which stock should I buy for quick profits this week?",
        "What were the old AT1 bond investment limits before the rules changed?",
        "Which mutual fund scheme gave the highest returns in 2024?",
        "What is the cut-off time for NAV applicability for liquid fund subscriptions?",
        "What are the investment limits for mutual funds in AT1 and AT2 bonds?",
    ]
    for q in tests:
        raw = plan_query(q)
        data, errors = parse_and_validate(raw)
        print("\n" + "=" * 80)
        print("Q:", q)
        print("RAW:", raw[:300])
        if errors:
            print("VALIDATION ERRORS:", errors)
        else:
            print("PARSED:", json.dumps(data, indent=2))