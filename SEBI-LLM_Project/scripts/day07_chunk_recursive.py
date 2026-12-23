import json
from pathlib import Path

SEPARATORS = ["\n\n", "\n", ". ", " "]  # try these, in order, from "biggest break" to "smallest"

def recursive_split(text, chunk_size=800, overlap=100, separators=None):
    """Split text trying each separator in turn, falling back to a hard
    character cut only if nothing smaller fits."""
    if separators is None:
        separators = SEPARATORS

    if len(text) <= chunk_size:
        return [text] if text.strip() else []

    sep = separators[0] if separators else None
    rest_seps = separators[1:] if len(separators) > 1 else []

    if sep is None:
        # no more separators to try -> hard cut by characters
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunks.append(text[start:end])
            if end >= len(text):
                break
            start = end - overlap
        return chunks

    parts = text.split(sep)
    chunks = []
    current = ""
    for part in parts:
        candidate = (current + sep + part) if current else part
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current)
            if len(part) > chunk_size:
                # this single part is still too big -> recurse with the next separator
                chunks.extend(recursive_split(part, chunk_size, overlap, rest_seps))
                current = ""
            else:
                current = part
    if current:
        chunks.append(current)
    return chunks


def main():
    in_path = Path("data/processed/all_pages_clean.jsonl")
    out_path = Path("data/processed/chunks_recursive.jsonl")

    chunk_count = 0
    with open(in_path, encoding="utf-8") as fin, open(out_path, "w", encoding="utf-8") as fout:
        for line in fin:
            p = json.loads(line)
            text = p["text_clean"]
            if not text:
                continue
            page_chunks = recursive_split(text)
            for i, chunk_text in enumerate(page_chunks):
                record = {
                    "document_id": p["document_id"],
                    "page_number": p["page_number"],
                    "chunk_index": i,
                    "method": "recursive",
                    "text": chunk_text,
                }
                fout.write(json.dumps(record, ensure_ascii=False) + "\n")
                chunk_count += 1

    print(f"Wrote {chunk_count} chunks -> {out_path}")


if __name__ == "__main__":
    main()