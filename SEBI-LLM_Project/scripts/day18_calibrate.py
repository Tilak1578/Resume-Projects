from day14_rerank import search_with_rerank

IN_SCOPE = [
    "What are the NAV computation norms for mutual funds?",
    "What is the maximum total expense ratio for equity schemes?",
    "What are the rules for creating a segregated portfolio (side pocket)?",
    "How should mutual funds deal with unclaimed redemption and dividend amounts?",
]
OUT_OF_SCOPE = [
    "Which stock should I buy for quick profits this week?",
    "Is Reliance a good share to buy right now?",
    "Which mutual fund scheme gave the highest returns in 2024?",
    "How do I make chicken biryani?",
]

for label, queries in [("IN-SCOPE", IN_SCOPE), ("OUT-OF-SCOPE", OUT_OF_SCOPE)]:
    print(f"\n=== {label} ===")
    for q in queries:
        chunks = search_with_rerank(q, candidate_k=20, final_k=3)
        scores = [round(c["rerank_score"], 2) for c in chunks]
        print(f"top={scores[0]:>6}  all={scores}  | {q}")