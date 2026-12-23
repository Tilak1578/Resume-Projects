import csv
import ollama

with open("data/processed/day28_abstention_review.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

print(f"Classifying {len(rows)} rows...\n")

for i, row in enumerate(rows, 1):
    prompt = (
        f"Question: \"{row['question']}\"\n\n"
        f"Retrieved passages:\n{row['top3_passages'][:1500]}\n\n"
        "Judge this case: did the retrieved passages fail to contain the specific fact needed "
        "to answer the question (a REAL_GAP), or does the question's premise not actually match "
        "how SEBI regulates this topic, based on what the passages show (a FLAWED_QUESTION)? "
        "Answer with exactly one word: REAL_GAP or FLAWED_QUESTION."
    )
    response = ollama.chat(model="qwen3:1.7b", messages=[{"role": "user", "content": prompt}],
                            think=False, options={"num_predict": 10})
    verdict = response["message"]["content"].strip().upper()
    row["verdict"] = "real_gap" if "REAL_GAP" in verdict else ("flawed_question" if "FLAWED" in verdict else "unsure")
    print(f"[{i}/{len(rows)}] {row['id']}: {row['verdict']}")

with open("data/processed/day28_abstention_review.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

from collections import Counter
counts = Counter(r["verdict"] for r in rows)
print("\n--- Verdict counts ---")
for v, c in counts.most_common():
    print(f"  {v}: {c}")