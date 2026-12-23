from day19_step4_chain import rag_chain
from day25_integrated_planner import plan_query


def plan_and_answer(question):
    plan = plan_query(question)
    # Use the planner's keywords to enrich the search query (if it looks sane),
    # but let Day 18's existing guardrails make the real abstain/answer decision.
    enriched_query = question
    if plan.get("keywords"):
        enriched_query = question + " " + " ".join(plan["keywords"])

    result = rag_chain.invoke({"question": enriched_query})
    result["plan"] = plan  # keep the planner's output visible for monitoring/debugging
    return result


if __name__ == "__main__":
    tests = [
        "What are the NAV computation norms for mutual funds?",
        "Which stock should I buy for quick profits this week?",
        "What were the old AT1 bond investment limits before the rules changed?",
    ]
    for q in tests:
        result = plan_and_answer(q)
        print("\n" + "=" * 80)
        print("Q:", q)
        print("PLAN intent:", result["plan"]["intent"], "| source:", result["plan"]["_source"])
        print("STATUS:", result["status"], "|", result["reason"])
        print("ANSWER:", result["answer"][:300])