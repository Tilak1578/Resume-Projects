import csv
from day19_step4_chain import rag_chain
from day27_custom_eval import faithfulness

with open("data/processed/rag_eval_final.csv", encoding="utf-8") as f:
    rows = [r for r in csv.DictReader(f) if r["system_status"].startswith("answered")]

sample = rows[:15]
print(f"Re-checking {len(sample)} questions with full live context...\n")

results = []
for i, row in enumerate(sample, 1):
    result = rag_chain.invoke({"question": row["question"]})
    answer = result["answer"]
    full_context = "\n\n".join(
        f"[{d.metadata['source_id']}] {d.page_content}" for d in result["docs"]
    )
    f_score = faithfulness(answer, full_context)
    results.append((row["id"], f_score))
    print(f"[{i}/{len(sample)}] {row['id']}  faithfulness={f_score}")

valid = [f for _, f in results if f is not None]
print(f"\nMean faithfulness (full live context): {sum(valid)/len(valid):.3f}")