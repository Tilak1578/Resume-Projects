import requests

BASE = "http://127.0.0.1:8000"

tests = [
    "What are the NAV computation norms for mutual funds?",
    "Which stock should I buy for quick profits this week?",
    "Which mutual fund scheme gave the highest returns in 2024?",
    "What is the cut-off time for NAV applicability for liquid fund subscriptions?",
    "What are the investment limits for mutual funds in AT1 and AT2 bonds?",
]

print("HEALTH:", requests.get(f"{BASE}/health").json())

for q in tests:
    r = requests.post(f"{BASE}/ask", json={"question": q})
    data = r.json()
    print("\n" + "=" * 80)
    print("Q:", q)
    print("HTTP:", r.status_code, "| STATUS:", data["status"], "|", data["reason"])
    print("ANSWER:", data["answer"][:300])
    for s in data["sources"]:
        print(f"   [{s['source_id']}] {s['document_id']} (rerank={s['rerank_score']:.2f})")