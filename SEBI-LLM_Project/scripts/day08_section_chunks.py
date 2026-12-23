import json
from day08_join_document import load_pages_by_document, join_document, page_for_offset
from day08_sections import find_section_headings

def build_section_chunks(doc_id, pages):
    full_text, page_spans = join_document(pages)
    headings = find_section_headings(full_text)

    # Treat the very start of the document (before the first heading) as its own
    # "preamble" section, so we don't lose that text.
    boundaries = [{"offset": 0, "number": None, "title": "Preamble", "depth": 0}] + headings
    chunks = []
    for i, h in enumerate(boundaries):
        start = h["offset"]
        end = boundaries[i + 1]["offset"] if i + 1 < len(boundaries) else len(full_text)
        text = full_text[start:end].strip()
        if not text:
            continue
        start_page = page_for_offset(page_spans, start)
        end_page = page_for_offset(page_spans, max(end - 1, start))
        chunks.append({
            "document_id": doc_id,
            "section_number": h["number"],
            "section_title": h["title"],
            "depth": h["depth"],
            "page_start": start_page,
            "page_end": end_page,
            "char_count": len(text),
            "text": text,
        })
    return chunks


if __name__ == "__main__":
    docs = load_pages_by_document()
    chunks = build_section_chunks("ESG-04", docs["ESG-04"])

    print(f"Built {len(chunks)} section chunks for ESG-04\n")
    for c in chunks[:8]:
        print(f"[{c['section_number'] or '(preamble)'}] {c['section_title'][:50]!r} "
              f"pages {c['page_start']}-{c['page_end']}, {c['char_count']} chars")