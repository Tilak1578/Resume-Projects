from day19_step4_chain import rag_chain
from day18_answer import CITE_RE

tests = [
    "What are the NAV computation norms for mutual funds?",
    "Which stock should I buy for quick profits this week?",
    "Which mutual fund scheme gave the highest returns in 2024?",
    "What is the cut-off time for NAV applicability for liquid fund subscriptions?",
    "What are the investment limits for mutual funds in AT1 and AT2 bonds?",
]

for q in tests:
    result = rag_chain.invoke({"question": q})
    print("\n" + "=" * 80)
    print("Q:", q)
    print(f"STATUS: {result['status'].upper()}  ({result['reason']})")
    print("ANSWER:", result["answer"][:700])
    if result["status"] == "answered":
        cited = set(CITE_RE.findall(result["answer"]))
        for d in result["docs"]:
            if d.metadata["source_id"] in cited:
                print(f"   [{d.metadata['source_id']}] {d.metadata['document_id']} "
                      f"(rerank={d.metadata['rerank_score']:.2f})")
    if "raw_answer" in result:
        print("BLOCKED ANSWER WAS:", result["raw_answer"][:300])