import json
from pathlib import Path

def parent_section_number(section_number):
    """'2.4.1.1' -> '2.4.1', '2.0' -> None (top-level)."""
    if not section_number:
        return None
    parts = section_number.split(".")
    if len(parts) <= 1:
        return None
    return ".".join(parts[:-1])


def main():
    in_path = Path("data/processed/chunks_section_aware.jsonl")
    chunks = [json.loads(line) for line in open(in_path, encoding="utf-8")]

    # index chunks by (document_id, section_number) for parent lookup
    by_key = {(c["document_id"], c["section_number"]): c for c in chunks}

    out_path = Path("data/processed/chunks_parent_child.jsonl")
    linked = 0
    with open(out_path, "w", encoding="utf-8") as fout:
        for c in chunks:
            parent_num = parent_section_number(c["section_number"])
            parent = by_key.get((c["document_id"], parent_num)) if parent_num else None
            record = dict(c)
            record["parent_section_number"] = parent_num
            record["parent_section_title"] = parent["section_title"] if parent else None
            if parent:
                linked += 1
            fout.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Wrote {len(chunks)} chunks, {linked} with a resolved parent -> {out_path}")

    # show one real example
    for c in chunks:
        if c["document_id"] == "ESG-04" and c["section_number"] == "2.4.1.1":
            parent_num = parent_section_number(c["section_number"])
            parent = by_key.get((c["document_id"], parent_num))
            print(f"\nChild:  {c['section_number']} — {c['section_title']}")
            print(f"Parent: {parent_num} — {parent['section_title'] if parent else '(not found)'}")
            break


if __name__ == "__main__":
    main()