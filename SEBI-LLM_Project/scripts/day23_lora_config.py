from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch

MODEL_NAME = "HuggingFaceTB/SmolLM2-360M-Instruct"

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, torch_dtype=torch.float32)

# Print the model's actual layer names so we pick real target_modules, not guesses
print("Sample of linear layer names in this model:")
seen = set()
for name, module in model.named_modules():
    leaf = name.split(".")[-1]
    if leaf in {"q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"}:
        seen.add(leaf)
print(sorted(seen))

# Roadmap's suggested starting configuration
lora_config = LoraConfig(
    r=4,                      # rank - how large the trainable adapter matrices are
    lora_alpha=8,             # scaling factor (alpha/r = 2x here, a common ratio)
    lora_dropout=0.05,        # dropout on the LoRA path, to reduce overfitting
    target_modules=["q_proj", "v_proj"],  # which weight matrices get adapters attached
    task_type="CAUSAL_LM",
    bias="none",
)

peft_model = get_peft_model(model, lora_config)
peft_model.print_trainable_parameters()