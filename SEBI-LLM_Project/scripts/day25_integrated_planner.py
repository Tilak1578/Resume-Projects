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
VALID_INTENTS = {"norm_lookup", "procedure_lookup", "definition_lookup", "out_of_scope"}

print("Loading fine-tuned query planner...")
_tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
_base = AutoModelForCausalLM.from_pretrained(MODEL_NAME, torch_dtype=torch.float32)
_model = PeftModel.from_pretrained(_base, ADAPTER_PATH)
_model.eval()


def _generate(question, max_new_tokens=200):
    messages = [
        {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    prompt = _tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = _tokenizer(prompt, return_tensors="pt")
    with torch.no_grad():
        output = _model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    return _tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()


def _parse_and_validate(raw):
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
    if not isinstance(data.get("entities"), list) or not isinstance(data.get("keywords"), list):
        return None
    return data


# Simple keyword list to catch obviously off-topic questions even if the model mislabels them.
OFF_TOPIC_HINTS = ["stock", "crypto", "fixed deposit", "repo rate", "income tax",
                    "which bank", "gold", "crash"]


def _deterministic_fallback(question):
    """Rule-based planner used only when the fine-tuned model's output fails validation."""
    q_lower = question.lower()
    is_off_topic = any(hint in q_lower for hint in OFF_TOPIC_HINTS)
    words = re.findall(r"[a-zA-Z]{4,}", question)
    return {
        "topic": "unclassified",
        "intent": "out_of_scope" if is_off_topic else "norm_lookup",
        "entities": words[:3],
        "authority": "SEBI",
        "document_category": "n/a" if is_off_topic else "unclassified",
        "date_constraint": "historical" if "old" in q_lower or "before" in q_lower or "used to" in q_lower else "latest",
        "keywords": words[:5],
        "_source": "fallback",
    }


def plan_query(question):
    """Public entry point: fine-tuned model first, deterministic fallback if its output is invalid."""
    raw = _generate(question)
    data = _parse_and_validate(raw)
    if data is None:
        data = _deterministic_fallback(question)
    else:
        data["_source"] = "finetuned_model"
    return data


if __name__ == "__main__":
    tests = [
        "What are the NAV computation norms for mutual funds?",
        "Which stock should I buy for quick profits this week?",
        "What were the old AT1 bond investment limits before the rules changed?",
    ]
    for q in tests:
        result = plan_query(q)
        print("\nQ:", q)
        print(json.dumps(result, indent=2))