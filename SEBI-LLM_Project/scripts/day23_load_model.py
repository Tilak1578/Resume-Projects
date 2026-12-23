from transformers import AutoModelForCausalLM, AutoTokenizer
import torch

MODEL_NAME = "HuggingFaceTB/SmolLM2-360M-Instruct"

print("Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

print("Loading model (first run downloads ~1.4GB, be patient)...")
model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, torch_dtype=torch.float32)
model.eval()

print("Model loaded. Parameter count:", sum(p.numel() for p in model.parameters()))

# Quick sanity check: does basic chat generation work at all?
messages = [{"role": "user", "content": "In one sentence, what is a mutual fund?"}]
prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
inputs = tokenizer(prompt, return_tensors="pt")

with torch.no_grad():
    output = model.generate(**inputs, max_new_tokens=60, do_sample=False)

print("\nPROMPT TEMPLATE:\n", prompt)
print("\nGENERATED:\n", tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))