import json
from pathlib import Path
from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
MAX_LEN = tokenizer.model_max_length  # 512, minus room for [CLS]/[SEP]
USABLE_LEN = MAX_LEN - 2              # the tokenizer adds these 2 special tokens itself

in_path = Path("data/processed/all_pages_clean.jsonl")
out_path = Path("data/processed/token_counts.jsonl")

results = []
with open(in_path, encoding="utf-8") as fin, open(out_path, "w", encoding="utf-8") as fout:
    for line in fin:
        p = json.loads(line)
        text = p["text_clean"]
        n_tokens = len(tokenizer.tokenize(text)) if text else 0
        record = {
            "document_id": p["document_id"],
            "page_number": p["page_number"],
            "char_count": len(text),
            "word_count": len(text.split()),
            "token_count": n_tokens,
            "exceeds_limit": n_tokens > USABLE_LEN,
        }
        results.append(record)
        fout.write(json.dumps(record) + "\n")

print(f"Measured {len(results)} pages -> {out_path}")

token_counts = [r["token_count"] for r in results]
print(f"Min tokens/page: {min(token_counts)}")
print(f"Max tokens/page: {max(token_counts)}")
print(f"Average tokens/page: {sum(token_counts) / len(token_counts):.1f}")
print(f"Model usable length (max minus special tokens): {USABLE_LEN}")
print(f"Pages exceeding usable length: {sum(r['exceeds_limit'] for r in results)}")

# Find the most extreme pages
results_sorted = sorted(results, key=lambda r: r["token_count"], reverse=True)

print("\n--- Top 10 densest pages ---")
for r in results_sorted[:10]:
    print(f"{r['document_id']} page {r['page_number']}: {r['token_count']} tokens, "
          f"{r['word_count']} words, {r['char_count']} chars")

# How is "exceeds_limit" distributed across documents?
from collections import defaultdict
by_doc = defaultdict(lambda: [0, 0])  # [total pages, exceeding pages]
for r in results:
    by_doc[r["document_id"]][0] += 1
    if r["exceeds_limit"]:
        by_doc[r["document_id"]][1] += 1

print("\n--- Documents with the most exceeding pages ---")
worst = sorted(by_doc.items(), key=lambda kv: kv[1][1], reverse=True)[:10]
for doc_id, (total, exceeding) in worst:
    print(f"{doc_id}: {exceeding}/{total} pages exceed limit ({exceeding/total:.0%})")

# Inspect the single worst page
with open("data/processed/all_pages_clean.jsonl", encoding="utf-8") as f:
    for line in f:
        p = json.loads(line)
        if p["document_id"] == "MC-01" and p["page_number"] == 464:
            worst_text = p["text_clean"]
            break

print("\n--- MC-01 page 464 text (first 1000 chars) ---")
print(repr(worst_text[:1000]))

tokens = tokenizer.tokenize(worst_text)
print("\nFirst 50 tokens:", tokens[:50])