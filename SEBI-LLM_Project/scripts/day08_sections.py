import re

SECTION_PATTERN = re.compile(r"^(\d+(\.\d+)*)\.?\s+(.*)$")

def find_section_headings(full_text):
    """Scan joined document text for numbered section headings, returning
    (char_offset, section_number, section_title, depth) for each one found
    at the start of a line."""
    headings = []
    offset = 0
    for line in full_text.split("\n"):
        stripped = line.strip()
        m = SECTION_PATTERN.match(stripped)
        if m:
            number = m.group(1)
            title = m.group(3).strip()
            depth = number.count(".") + 1
            # avoid false positives: a "heading" needs a short-ish title,
            # a real clause number followed by a long paragraph isn't a heading
            if len(title) < 120 and not title[:1].islower():
                headings.append({
                    "offset": offset,
                    "number": number,
                    "title": title,
                    "depth": depth,
                })
        offset += len(line) + 1  # +1 for the \n we split on
    return headings


if __name__ == "__main__":
    from day08_join_document import load_pages_by_document, join_document

    docs = load_pages_by_document()
    full_text, page_spans = join_document(docs["ESG-04"])
    headings = find_section_headings(full_text)

    print(f"Found {len(headings)} candidate headings\n")
    for h in headings[:25]:
        indent = "  " * (h["depth"] - 1)
        print(f"{indent}{h['number']}  {h['title'][:70]}")