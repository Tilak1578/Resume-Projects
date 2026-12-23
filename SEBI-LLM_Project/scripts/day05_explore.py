import json

with open("data/processed/all_pages.jsonl", encoding="utf-8") as f:
    pages = [json.loads(line) for line in f]

# Look at a document you already know has a footer pattern
for p in pages:
    if p["document_id"] == "ESG-04" and p["page_number"] in (2, 10, 38):
        print(f"--- {p['document_id']} page {p['page_number']} ---")
        print(repr(p["text"]))
        print()