from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")

print("Tokenizer class:", type(tokenizer).__name__)
print("Vocab size:", tokenizer.vocab_size)
print("Model max length:", tokenizer.model_max_length)
print("Special tokens:", tokenizer.all_special_tokens)

import json

# grab one real paragraph from your cleaned Day 5 output
with open("data/processed/all_pages_clean.jsonl", encoding="utf-8") as f:
    for line in f:
        p = json.loads(line)
        if p["document_id"] == "MC-01" and p["page_number"] == 1:
            sample_text = p["text_clean"]
            break

print("--- Sample text ---")
print(sample_text[:300])

# 1. Tokenize into subword tokens (strings)
tokens = tokenizer.tokenize(sample_text)
print("\nNumber of tokens:", len(tokens))
print("First 30 tokens:", tokens[:30])

# 2. Convert those tokens to numeric IDs (what the model actually sees)
token_ids = tokenizer.convert_tokens_to_ids(tokens)
print("\nFirst 10 token IDs:", token_ids[:10])

# 3. Compare to a naive word count
word_count = len(sample_text.split())
print(f"\nWords (naive split): {word_count}")
print(f"Tokens: {len(tokens)}")
print(f"Ratio: {len(tokens) / word_count:.2f} tokens per word")

samples = [
    ("MC-01", 1),    # reference-number-heavy header (what you just saw)
    ("MC-01", 10),   # should be more normal prose
    ("ESG-04", 1),   # ESG prose paragraph
    ("ESG-04", 10),  # the "a./b./c./d." list you cleaned on Day 5
]

print(f"{'Document':<10} {'Page':<6} {'Words':<8} {'Tokens':<8} {'Ratio':<6}")
with open("data/processed/all_pages_clean.jsonl", encoding="utf-8") as f:
    pages_by_key = {}
    for line in f:
        p = json.loads(line)
        pages_by_key[(p["document_id"], p["page_number"])] = p["text_clean"]

for doc_id, page_num in samples:
    text = pages_by_key.get((doc_id, page_num))
    if text is None:
        print(f"{doc_id} page {page_num}: not found")
        continue
    words = len(text.split())
    toks = len(tokenizer.tokenize(text))
    ratio = toks / words if words else 0
    print(f"{doc_id:<10} {page_num:<6} {words:<8} {toks:<8} {ratio:.2f}")