import time
import ollama

questions = [
    "What is a mutual fund?",
    "What is NAV in the context of mutual funds?",
]

for q in questions:
    print(f"\n=== {q!r} ===")
    start = time.time()
    response = ollama.generate(model="qwen3:1.7b", prompt=q, think=False, options={"num_predict": 300})
    elapsed = time.time() - start

    print(f"Response time: {elapsed:.1f}s")
    print(f"Tokens generated: {response.get('eval_count', 'n/a')}")
    if response.get('eval_count') and response.get('eval_duration'):
        tok_per_sec = response['eval_count'] / (response['eval_duration'] / 1e9)
        print(f"Speed: {tok_per_sec:.1f} tokens/sec")
    print("\nAnswer:")
    print(response['response'][:500])

long_context_prompt = (
    "Here is a passage from a SEBI circular: " + ("NAV computation shall be done daily. " * 100) +
    "\n\nBased on the passage above, in one sentence, how often is NAV computed?"
)

print("\n=== Long context test ===")
response = ollama.generate(
    model="qwen3:1.7b",
    prompt=long_context_prompt,
    think=False,
    options={"num_predict": 100, "num_ctx": 4096},  # num_ctx raises the context window
)
print(f"Prompt length (approx words): {len(long_context_prompt.split())}")
print("Answer:", response['response'][:300])


sebi_questions = [
    "What are the NAV computation norms for mutual funds in India?",
    "What is Regulation 18(25A) of the SEBI Mutual Funds Regulations?",
    "What are the ESG disclosure requirements for mutual fund schemes in India as per the latest SEBI master circular?",
]

print("\n=== Raw SEBI knowledge (no retrieval) ===")
for q in sebi_questions:
    response = ollama.generate(model="qwen3:1.7b", prompt=q, think=False, options={"num_predict": 200})
    print(f"\n--- {q!r} ---")
    print(response['response'][:400])