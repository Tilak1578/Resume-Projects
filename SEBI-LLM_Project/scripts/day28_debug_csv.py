# scripts/day28_debug_csv.py
import csv

with open("data/processed/rag_eval_final.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

print("COLUMNS:", rows[0].keys())
print()
print("expects_answer values:", set(r["expects_answer"] for r in rows))
print("system_status values:", set(r["system_status"] for r in rows))