import json
import re
import random
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_NAME = "HuggingFaceTB/SmolLM2-360M-Instruct"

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

REQUIRED_FIELDS = {"topic", "intent", "entities", "authority",
                   "document_category", "date_constraint", "keywords"}
VALID_INTENTS = {"norm_lookup", "procedure_lookup", "definition_lookup", "out_of_scope"}


def parse_and_validate(raw):
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        return None, ["no JSON object found in output"]
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as e:
        return None, [f"invalid JSON: {e}"]
    errors = []
    missing = REQUIRED_FIELDS - data.keys()
    if missing:
        errors.append(f"missing fields: {missing}")
    if data.get("intent") not in VALID_INTENTS:
        errors.append(f"invalid intent: {data.get('intent')!r}")
    return data, errors


print("Loading model...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, torch_dtype=torch.float32)
model.eval()


def plan_query(question, max_new_tokens=200):
    messages = [
        {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt")
    with torch.no_grad():
        output = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    return tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()


if __name__ == "__main__":
    random.seed(42)
    with open("data/processed/finetune_test.jsonl", encoding="utf-8") as f:
        test_examples = [json.loads(line) for line in f]
    sample = random.sample(test_examples, 25)

    valid_json_count = 0
    valid_schema_count = 0
    results = []

    for i, ex in enumerate(sample, 1):
        raw = plan_query(ex["question"])
        data, errors = parse_and_validate(raw)
        ok_json = data is not None
        ok_schema = ok_json and not errors
        valid_json_count += ok_json
        valid_schema_count += ok_schema
        results.append((ex["question"], raw, errors))
        print(f"[{i}/25] json_ok={ok_json} schema_ok={ok_schema}  Q: {ex['question'][:60]}")

    print(f"\n=== BASELINE SUMMARY ===")
    print(f"Valid JSON parsed:        {valid_json_count}/25")
    print(f"Valid JSON + schema:      {valid_schema_count}/25")

    print("\n--- 3 example raw outputs ---")
    for q, raw, errors in results[:3]:
        print("Q:", q)
        print("RAW:", raw[:300])
        print("ERRORS:", errors)
        print()