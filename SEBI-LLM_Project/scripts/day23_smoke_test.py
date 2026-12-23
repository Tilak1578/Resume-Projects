import json
import random
import torch
from torch.utils.data import Dataset
from transformers import AutoModelForCausalLM, AutoTokenizer, TrainingArguments, Trainer
from peft import LoraConfig, get_peft_model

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


class PlannerDataset(Dataset):
    def __init__(self, examples, tokenizer, max_length=384):
        self.examples = examples
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.examples)

    def __getitem__(self, idx):
        ex = self.examples[idx]
        messages = [
            {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
            {"role": "user", "content": ex["question"]},
        ]
        prompt = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        target = json.dumps(ex["label"]) + self.tokenizer.eos_token

        prompt_ids = self.tokenizer(prompt, add_special_tokens=False)["input_ids"]
        target_ids = self.tokenizer(target, add_special_tokens=False)["input_ids"]

        input_ids = (prompt_ids + target_ids)[: self.max_length]
        labels = ([-100] * len(prompt_ids) + target_ids)[: self.max_length]

        return {"input_ids": input_ids, "labels": labels, "attention_mask": [1] * len(input_ids)}


def make_collate(tokenizer):
    def collate(batch):
        max_len = max(len(b["input_ids"]) for b in batch)
        pad_id = tokenizer.pad_token_id
        input_ids, labels, attn = [], [], []
        for b in batch:
            pad_len = max_len - len(b["input_ids"])
            input_ids.append(b["input_ids"] + [pad_id] * pad_len)
            labels.append(b["labels"] + [-100] * pad_len)
            attn.append(b["attention_mask"] + [0] * pad_len)
        return {
            "input_ids": torch.tensor(input_ids),
            "labels": torch.tensor(labels),
            "attention_mask": torch.tensor(attn),
        }
    return collate


if __name__ == "__main__":
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, torch_dtype=torch.float32)

    lora_config = LoraConfig(
        r=4, lora_alpha=8, lora_dropout=0.05,
        target_modules=["q_proj", "v_proj"],
        task_type="CAUSAL_LM", bias="none",
    )
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()

    random.seed(42)
    with open("data/processed/finetune_train.jsonl", encoding="utf-8") as f:
        train_examples = [json.loads(line) for line in f]
    smoke_examples = random.sample(train_examples, 30)

    dataset = PlannerDataset(smoke_examples, tokenizer)

    training_args = TrainingArguments(
        output_dir="models/day23_smoke_test",
        per_device_train_batch_size=2,
        num_train_epochs=3,
        learning_rate=1e-4,
        logging_steps=1,
        save_strategy="no",
        report_to="none",
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=dataset,
        data_collator=make_collate(tokenizer),
    )

    trainer.train()
    print("\nSmoke test complete - training loop ran successfully on CPU.")