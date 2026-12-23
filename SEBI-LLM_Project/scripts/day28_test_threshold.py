from day19_step4_chain import rag_chain

# previously abstained despite clear evidence (from our top-15 inspection)

from day19_step4_chain import rag_chain

should_now_answer = [
    "What concentration limits apply to a single issuer in a debt scheme's portfolio?",  # Q047
    "Must an AMC disclose its portfolio turnover ratio in investor communications?",      # Q078
    "Is social media promotion of mutual fund schemes covered by SEBI advertisement rules?",
    "What is portfolio turnover ratio and why is it disclosed?",
]

should_still_abstain = [
    "Which stock should I buy for quick profits this week?",
    "What are the investment limits for mutual funds in AT1 and AT2 bonds?",
]

print("--- Should now ANSWER ---")
for q in should_now_answer:
    result = rag_chain.invoke({"question": q})
    print(f"{result['status'].upper():10} | {result['reason'][:60]:60} | {q}")

print("\n--- Should still ABSTAIN ---")
for q in should_still_abstain:
    result = rag_chain.invoke({"question": q})
    print(f"{result['status'].upper():10} | {result['reason'][:60]:60} | {q}")