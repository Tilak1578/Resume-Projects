import re

FOOTER_PATTERN = re.compile(r"^Page \d+ of \d+\s*$", re.MULTILINE)

def remove_footer(text):
    """Remove the 'Page X of Y' footer line wherever it appears."""
    return FOOTER_PATTERN.sub("", text)

# A line that starts a new "unit" we must NOT merge into — numbered clauses,
# lettered sub-points, or bullets. If the *next* line starts with one of these,
# we keep the break before it.
LIST_MARKER = re.compile(r"^\s*(\d+(\.\d+)*\.?|[a-z]\.|[ivxIVX]+\.|[•\-])\s")
BARE_MARKER = re.compile(r"^\s*(\d+(\.\d+)*\.?|[a-z]\.|[ivxIVX]+\.|[•\-])\s*$")

def join_broken_lines(text):
    lines = text.split("\n")
    joined = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        prev_is_bare_marker = joined and BARE_MARKER.match(joined[-1])
        prev_ends_sentence = joined and joined[-1].endswith((".", ":", ";"))
        if joined and (prev_is_bare_marker or (not LIST_MARKER.match(line) and not prev_ends_sentence)):
            joined[-1] = joined[-1] + " " + stripped
        else:
            joined.append(stripped)
    return "\n".join(joined)


def normalize_whitespace(text):
    """Collapse runs of spaces/tabs, trim each line, normalize &amp; etc."""
    text = text.replace("&amp;", "&")
    text = re.sub(r"\.{3,}", " ", text)   # strip ToC dotted leader lines
    text = re.sub(r"[ \t]+", " ", text)        # multiple spaces -> one
    text = re.sub(r" +\n", "\n", text)          # trailing space before newline
    text = re.sub(r"\n{3,}", "\n\n", text)      # 3+ blank lines -> 1 blank line
    return text.strip()


def clean_page_text(text):
    text = remove_footer(text)
    text = join_broken_lines(text)
    text = normalize_whitespace(text)
    return text

if __name__ == "__main__":
    import json
    from pathlib import Path

    in_path = Path("data/processed/all_pages.jsonl")
    out_path = Path("data/processed/all_pages_clean.jsonl")

    errors = []
    count = 0

    with open(in_path, encoding="utf-8") as fin, open(out_path, "w", encoding="utf-8") as fout:
        for line in fin:
            p = json.loads(line)
            try:
                p["text_clean"] = clean_page_text(p["text"])
            except Exception as e:
                p["text_clean"] = ""
                errors.append({
                    "document_id": p["document_id"],
                    "page_number": p["page_number"],
                    "error": str(e),
                })
            fout.write(json.dumps(p, ensure_ascii=False) + "\n")
            count += 1

    print(f"Cleaned {count} pages -> {out_path}")
    print(f"Errors: {len(errors)}")
    if errors:
        Path("data/processed/cleaning_errors.json").write_text(
            json.dumps(errors, indent=2), encoding="utf-8"
        )
        print("Details written to data/processed/cleaning_errors.json")