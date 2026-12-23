import json
from datasets import Dataset

PLANNER_SYSTEM_PROMPT = """You are a query planner for a SEBI mutual fund regulatory search system.
Convert the user's question into a JSON object with EXACTLY these fields:

{
  "topic": "short snake_case label for the subject",
  "intent": "one of: norm_lookup, procedure_lookup, definition_lookup, out_of_scope",
  "entities": ["1 to 4 key regulatory terms or products, as natural phrases"],
  "authority": "SEBI, unless another regulator is explicitly named",
  "document_category": "short snake_case category label",
  "date_constraint": "latest, unless the user explicitly asks about old/historical rules",
  "keywords": ["2 to 5 literal search terms"]
}

Output ONLY the JSON object. No explanation, no markdown fences, no extra text."""


def to_prompt_completion(path):
    with open(path, encoding="utf-8") as f:
        examples = [json.loads(line) for line in f]
    rows = []
    for ex in examples:
        rows.append({
            "prompt": [
                {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
                {"role": "user", "content": ex["question"]},
            ],
            "completion": [
                {"role": "assistant", "content": json.dumps(ex["label"])},
            ],
        })
    return Dataset.from_list(rows)


if __name__ == "__main__":
    train_ds = to_prompt_completion("data/processed/finetune_train.jsonl")
    val_ds = to_prompt_completion("data/processed/finetune_val.jsonl")

    print(f"train: {len(train_ds)} examples")
    print(f"val:   {len(val_ds)} examples")
    print("\n--- Example row ---")
    print(json.dumps(train_ds[0], indent=2))

    train_ds.save_to_disk("data/processed/train_dataset")
    val_ds.save_to_disk("data/processed/val_dataset")
    print("\nSaved to data/processed/train_dataset and data/processed/val_dataset")