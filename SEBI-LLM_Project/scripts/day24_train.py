from datasets import load_from_disk
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

MODEL_NAME = "HuggingFaceTB/SmolLM2-360M-Instruct"

train_ds = load_from_disk("data/processed/train_dataset")
val_ds = load_from_disk("data/processed/val_dataset")

lora_config = LoraConfig(
    r=4, lora_alpha=8, lora_dropout=0.05,
    target_modules=["q_proj", "v_proj"],
    task_type="CAUSAL_LM", bias="none",
)

sft_config = SFTConfig(
    output_dir="models/day24_lora_adapter",
    per_device_train_batch_size=4,
    per_device_eval_batch_size=4,
    num_train_epochs=3,
    learning_rate=1e-4,
    logging_steps=10,
    eval_strategy="epoch",     # evaluate against val split once per epoch, as the roadmap asks
    save_strategy="no",
    report_to="none",
    max_length=384,
    fp16=False,                # explicitly no mixed precision - CPU doesn't support it anyway
    bf16=False,
)

trainer = SFTTrainer(
    model=MODEL_NAME,
    args=sft_config,
    train_dataset=train_ds,
    eval_dataset=val_ds,
    peft_config=lora_config,
)

trainer.train()
trainer.save_model("models/day24_lora_adapter")
print("\nTraining complete. Adapter saved to models/day24_lora_adapter")