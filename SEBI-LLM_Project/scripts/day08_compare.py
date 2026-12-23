import json
from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
USABLE_LEN = tokenizer.model_max_length - 2

def ends_cleanly(text):
    stripped = text.rstrip()
    return stripped.endswith((".", ":", ";", "?", "!", ")"))

chunks = [json.loads(line) for line in open("data/processed/chunks_section_aware.jsonl", encoding="utf-8")]

broken = sum(1 for c in chunks if not ends_cleanly(c["text"]))
oversized = 0
token_counts = []
for c in chunks:
    n = len(tokenizer.tokenize(c["text"])) if c["text"] else 0
    token_counts.append(n)
    if n > USABLE_LEN:
        oversized += 1

print(f"Total chunks: {len(chunks)}")
print(f"End mid-sentence: {broken} ({broken/len(chunks):.1%})")
print(f"Exceed {USABLE_LEN} tokens: {oversized} ({oversized/len(chunks):.1%})")
print(f"Avg tokens/chunk: {sum(token_counts)/len(token_counts):.0f}")
print(f"Max tokens in one chunk: {max(token_counts)}")