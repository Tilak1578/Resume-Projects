import json
from pathlib import Path
from day08_join_document import load_pages_by_document
from day08_section_chunks import build_section_chunks

def load_registry_lookup():
    registry = json.loads(Path("data/processed/document_registry.json").read_text(encoding="utf-8"))
    return {d["document_id"]: d for d in registry}


def main():
    registry_lookup = load_registry_lookup()
    docs = load_pages_by_document()

    out_path = Path("data/processed/chunks_section_aware.jsonl")
    total = 0

    with open(out_path, "w", encoding="utf-8") as fout:
        for doc_id, pages in docs.items():
            reg = registry_lookup.get(doc_id, {})
            chunks = build_section_chunks(doc_id, pages)
            for i, c in enumerate(chunks):
                record = {
                    "document_id": doc_id,
                    "chunk_index": i,
                    "section_number": c["section_number"],
                    "section_title": c["section_title"],
                    "page_start": c["page_start"],
                    "page_end": c["page_end"],
                    "publication_date": reg.get("publication_date"),
                    "effective_date": reg.get("effective_date"),
                    "regulatory_category": reg.get("category"),
                    "char_count": c["char_count"],
                    "text": c["text"],
                }
                fout.write(json.dumps(record, ensure_ascii=False) + "\n")
                total += 1

    print(f"Wrote {total} section-aware chunks -> {out_path}")


if __name__ == "__main__":
    main()