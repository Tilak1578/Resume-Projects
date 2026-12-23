import json
import re
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

MODEL_NAME = "HuggingFaceTB/SmolLM2-360M-Instruct"
ADAPTER_PATH = "models/day24_lora_adapter"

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
VALID_INTENTS = ["norm_lookup", "procedure_lookup", "definition_lookup", "out_of_scope"]


def parse_and_validate(raw):
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    if REQUIRED_FIELDS - data.keys():
        return None
    if data.get("intent") not in VALID_INTENTS:
        return None
    return data


def load_base():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, torch_dtype=torch.float32)
    model.eval()
    return tokenizer, model


def load_finetuned():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    base = AutoModelForCausalLM.from_pretrained(MODEL_NAME, torch_dtype=torch.float32)
    model = PeftModel.from_pretrained(base, ADAPTER_PATH)
    model.eval()
    return tokenizer, model


def plan_query(tokenizer, model, question, max_new_tokens=200):
    messages = [
        {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt")
    with torch.no_grad():
        output = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    return tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()


def entity_f1(pred_entities, gold_entities):
    pred = {e.strip().lower() for e in (pred_entities or [])}
    gold = {e.strip().lower() for e in (gold_entities or [])}
    if not pred and not gold:
        return 1.0
    if not pred or not gold:
        return 0.0
    tp = len(pred & gold)
    precision = tp / len(pred)
    recall = tp / len(gold)
    return 0.0 if (precision + recall) == 0 else 2 * precision * recall / (precision + recall)


def macro_intent_f1(y_true, y_pred):
    labels = VALID_INTENTS + ["INVALID"]
    f1s = []
    for label in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == label and p == label)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != label and p == label)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == label and p != label)
        if tp + fp == 0 or tp + fn == 0:
            f1s.append(0.0)
            continue
        precision = tp / (tp + fp)
        recall = tp / (tp + fn)
        f1s.append(0.0 if (precision + recall) == 0 else 2 * precision * recall / (precision + recall))
    return sum(f1s) / len(f1s)


def evaluate(tokenizer, model, test_examples, label):
    n = len(test_examples)
    json_valid = 0
    topic_correct = 0
    y_true, y_pred = [], []
    entity_f1_scores = []
    raw_outputs = []

    for ex in test_examples:
        raw = plan_query(tokenizer, model, ex["question"])
        data = parse_and_validate(raw)
        gold = ex["label"]
        raw_outputs.append((ex["question"], raw, data))

        if data is not None:
            json_valid += 1
            topic_correct += int(data.get("topic") == gold["topic"])
            y_true.append(gold["intent"])
            y_pred.append(data["intent"])
            entity_f1_scores.append(entity_f1(data.get("entities"), gold.get("entities")))
        else:
            y_true.append(gold["intent"])
            y_pred.append("INVALID")
            entity_f1_scores.append(0.0)

    print(f"\n=== {label} ===")
    print(f"JSON+schema valid:        {json_valid}/{n} ({100*json_valid/n:.1f}%)")
    print(f"Topic exact-match acc:    {topic_correct}/{n} ({100*topic_correct/n:.1f}%)  (of all examples)")
    print(f"Intent macro-F1:          {macro_intent_f1(y_true, y_pred):.3f}")
    print(f"Mean entity F1:           {sum(entity_f1_scores)/n:.3f}")
    return raw_outputs


if __name__ == "__main__":
    with open("data/processed/finetune_test.jsonl", encoding="utf-8") as f:
        test_examples = [json.loads(line) for line in f]

    print(f"Evaluating on all {len(test_examples)} test examples (this will take a while)...")

    print("\nLoading BASE model...")
    tok_base, model_base = load_base()
    base_outputs = evaluate(tok_base, model_base, test_examples, "BASE (no fine-tuning)")
    del model_base

    print("\nLoading FINE-TUNED model...")
    tok_ft, model_ft = load_finetuned()
    ft_outputs = evaluate(tok_ft, model_ft, test_examples, "FINE-TUNED (LoRA)")

    with open("data/processed/day25_eval_outputs.json", "w", encoding="utf-8") as f:
        json.dump({"base": base_outputs, "finetuned": ft_outputs}, f, indent=2)
    print("\nSaved full outputs to data/processed/day25_eval_outputs.json")