import json
import random
from collections import defaultdict

random.seed(42)

with open("data/processed/finetune_dataset.jsonl", encoding="utf-8") as f:
    examples = [json.loads(line) for line in f]

# Group examples by group_id first - we split GROUPS, not individual examples
by_group = defaultdict(list)
for ex in examples:
    by_group[ex["group_id"]].append(ex)

group_ids = list(by_group.keys())
random.shuffle(group_ids)

n = len(group_ids)
n_train = int(n * 0.70)
n_val = int(n * 0.15)

train_groups = set(group_ids[:n_train])
val_groups = set(group_ids[n_train:n_train + n_val])
test_groups = set(group_ids[n_train + n_val:])

splits = {"train": [], "val": [], "test": []}
for gid, exs in by_group.items():
    if gid in train_groups:
        splits["train"].extend(exs)
    elif gid in val_groups:
        splits["val"].extend(exs)
    else:
        splits["test"].extend(exs)

for name, exs in splits.items():
    path = f"data/processed/finetune_{name}.jsonl"
    with open(path, "w", encoding="utf-8") as f:
        for ex in exs:
            f.write(json.dumps(ex) + "\n")
    print(f"{name}: {len(exs)} examples, {len({e['group_id'] for e in exs})} groups -> {path}")

# Sanity check: no group_id should appear in more than one split
overlap = (train_groups & val_groups) | (train_groups & test_groups) | (val_groups & test_groups)
print("Overlap between splits (should be empty set):", overlap)