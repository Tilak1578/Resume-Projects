import json
import random

with open("data/processed/finetune_dataset.jsonl", encoding="utf-8") as f:
    examples = [json.loads(line) for line in f]

random.seed(42)  # reproducible sample
sample = random.sample(examples, 20)

for ex in sample:
    print("-" * 80)
    print("Q:", ex["question"])
    print("  group:", ex["group_id"], "| formulation:", ex["formulation"])
    print("  label:", json.dumps(ex["label"]))