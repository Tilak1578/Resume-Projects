import json
from pathlib import Path
from collections import Counter
import pymupdf
import re

HEADING_PATTERN = re.compile(r"^(\d+(\.\d+)*\.?)\s+[A-Z]")

def find_headings(page):
    """Return a list of candidate section headings on this page,
    based on font size and simple numbering patterns."""
    headings = []
    page_dict = page.get_text("dict")
    sizes = [
        span["size"]
        for block in page_dict["blocks"]
        for line in block.get("lines", [])
        for span in line["spans"]
    ]
    if not sizes:
        return headings
    body_size = max(set(sizes), key=sizes.count)  # most common size = body text

    for block in page_dict["blocks"]:
        for line in block.get("lines", []):
            line_text = "".join(span["text"] for span in line["spans"]).strip()
            if not line_text:
                continue
            max_size = max(span["size"] for span in line["spans"])
            looks_numbered = bool(HEADING_PATTERN.match(line_text))
            looks_bigger = max_size > body_size + 0.5
            if looks_numbered or looks_bigger:
                headings.append(line_text)
    return headings


def extract_pages(pdf_path, document_id):
    """Return a list of dicts, one per page."""
    pages = []
    with pymupdf.open(pdf_path) as doc:
        for page in doc:
            text = page.get_text()
            char_count = len(text.strip())
            image_count = len(page.get_images())
            headings = find_headings(page)

            if char_count >= 100:
                quality = "ok"
            elif image_count > 0:
                quality = "image_only"   # probably scanned / picture content
            else:
                quality = "blank"        # divider or empty page

            pages.append({
                "document_id": document_id,
                "page_number": page.number + 1,   # human page number
                "char_count": char_count,
                "image_count": image_count,
                "quality": quality,
                "headings": headings,
                "text": text,
            })
    return pages

# --- try it on MC-01 only ---
pdf_path = "data/raw/MC-01_2026-03-20_master-circular-for-mutual-funds.pdf"
pages = extract_pages(pdf_path, "MC-01")

out_dir = Path("data/processed/pages")
out_dir.mkdir(parents=True, exist_ok=True)
out_file = out_dir / "MC-01.jsonl"

with open(out_file, "w", encoding="utf-8") as f:
    for p in pages:
        f.write(json.dumps(p, ensure_ascii=False) + "\n")

print(f"Wrote {len(pages)} pages to {out_file}")

print(Counter(p["quality"] for p in pages))
for p in pages:
    if p["quality"] != "ok":
        print(p["page_number"], p["quality"], p["char_count"], "chars,", p["image_count"], "images")

print("Headings on page 2:", pages[1]["headings"])