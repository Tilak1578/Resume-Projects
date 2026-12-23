import json
import re
from pathlib import Path
from collections import defaultdict

HYPHEN_BREAK = re.compile(r"[A-Za-z]-$")   # page ends mid-word, like "mis-"


def load_pages_by_document():
    """Group cleaned pages by document_id, in page order."""
    docs = defaultdict(list)
    with open("data/processed/all_pages_clean.jsonl", encoding="utf-8") as f:
        for line in f:
            p = json.loads(line)
            docs[p["document_id"]].append(p)
    for doc_id in docs:
        docs[doc_id].sort(key=lambda p: p["page_number"])
    return docs


def join_document(pages):
    """Join a document's pages into one text string, and build a list of
    (start_char, end_char, page_number) so we can map any text position
    back to its page."""
    full_text = ""
    page_spans = []  # (start, end, page_number)
    for p in pages:
        text = p["text_clean"]
        if not text:
            continue

        if full_text:
            prev = full_text.rstrip()
            if HYPHEN_BREAK.search(prev):
                full_text = prev   # glue directly onto the hyphenated word, no break
            elif prev.endswith((".", ":", ";", "?", "!")):
                full_text = prev + "\n\n"
            else:
                full_text = prev + " "

        start = len(full_text)
        full_text += text
        end = len(full_text)
        page_spans.append((start, end, p["page_number"]))
    return full_text, page_spans


def page_for_offset(page_spans, offset):
    """Find which page a character offset falls into."""
    for start, end, page_num in page_spans:
        if start <= offset < end:
            return page_num
    return page_spans[-1][2] if page_spans else None


if __name__ == "__main__":
    docs = load_pages_by_document()
    full_text, page_spans = join_document(docs["ESG-04"])
    print(f"ESG-04 joined length: {len(full_text)} characters, {len(page_spans)} pages")

    # sanity check: the "mis-selling" split from Day 7 should now read as one sentence
    idx = full_text.find("mis-")
    print("\n--- Around the old page-1/page-2 split ---")
    print(repr(full_text[idx-50:idx+80]))
    print("That text is on page:", page_for_offset(page_spans, idx))