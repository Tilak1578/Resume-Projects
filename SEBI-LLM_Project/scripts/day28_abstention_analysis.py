import csv
import re
from collections import Counter

with open("data/processed/rag_eval_final.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

targets = [r for r in rows if r["expects_answer"] == "True" and r["system_status"].startswith("abstained")]
print(f"{len(targets)} flagged abstentions\n")

layer_counts = Counter()
category_layer = Counter()

for row in targets:
    m = re.search(r"layer (\d)", row["system_status"])
    layer = f"layer {m.group(1)}" if m else "unknown"
    layer_counts[layer] += 1
    category_layer[(row["category"], layer)] += 1
    print(f"{row['id']} ({row['category']})  {layer}")

print("\n--- Layer breakdown ---")
for layer, count in layer_counts.most_common():
    print(f"  {layer}: {count} ({count/len(targets)*100:.0f}%)")

print("\n--- By category ---")
for (cat, layer), count in sorted(category_layer.items()):
    print(f"  {cat} / {layer}: {count}")