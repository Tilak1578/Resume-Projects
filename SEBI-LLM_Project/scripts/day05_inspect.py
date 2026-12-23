import json

doc_id = "MC-01"   # change this each time

with open("data/processed/all_pages_clean.jsonl", encoding="utf-8") as f:
    for line in f:
        p = json.loads(line)
        if p["document_id"] == doc_id and p["page_number"] in (1, 2, 3):
            print(f"=== {doc_id} page {p['page_number']} ===")
            print(p["text_clean"])
            print()