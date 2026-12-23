import json

with open("data/processed/day25_eval_outputs.json", encoding="utf-8") as f:
    results = json.load(f)

with open("data/processed/finetune_test.jsonl", encoding="utf-8") as f:
    test_examples = [json.loads(line) for line in f]

ft_outputs = results["finetuned"]

print("--- First 10 fine-tuned predictions vs gold ---\n")
for (question, raw, data), ex in zip(ft_outputs[:10], test_examples[:10]):
    gold = ex["label"]
    print("Q:", question)
    print("  GOLD topic/intent:", gold["topic"], "/", gold["intent"])
    if data:
        print("  PRED topic/intent:", data.get("topic"), "/", data.get("intent"))
    else:
        print("  PRED: (invalid)")
    print()

# Check: how many distinct topics did the model actually produce?
predicted_topics = [data.get("topic") for _, _, data in ft_outputs if data]
from collections import Counter
print("--- Distribution of PREDICTED topics across all 72 test examples ---")
for topic, count in Counter(predicted_topics).most_common(10):
    print(f"  {count:3d}x  {topic}")

print(f"\nDistinct predicted topics: {len(set(predicted_topics))}")
print(f"Distinct gold topics in test set: {len(set(ex['label']['topic'] for ex in test_examples))}")