import json
from pathlib import Path
from collections import Counter
import pymupdf
import re

HEADING_PATTERN = re.compile(r"^(\d+(\.\d+)*\.?)\s+[A-Z]")

def find_headings(page):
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
    body_size = max(set(sizes), key=sizes.count)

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
                quality = "image_only"
            else:
                quality = "blank"

            pages.append({
                "document_id": document_id,
                "page_number": page.number + 1,
                "char_count": char_count,
                "image_count": image_count,
                "quality": quality,
                "headings": headings,
                "text": text,
            })
    return pages


def main():
    registry = json.loads(Path("data/processed/document_registry.json").read_text(encoding="utf-8"))

    out_dir = Path("data/processed/pages")
    out_dir.mkdir(parents=True, exist_ok=True)
    combined_path = Path("data/processed/all_pages.jsonl")

    summary = Counter()
    errors = []

    with open(combined_path, "w", encoding="utf-8") as combined_f:
        for doc in registry:
            doc_id = doc["document_id"]
            pdf_path = Path(doc["local_path"])

            if doc.get("download_status") != "Downloaded" or not pdf_path.exists():
                print(f"SKIP {doc_id}: not downloaded / file missing ({pdf_path})")
                errors.append({"document_id": doc_id, "error": "missing_file"})
                continue

            try:
                pages = extract_pages(pdf_path, doc_id)
            except Exception as e:
                print(f"ERROR {doc_id}: {e}")
                errors.append({"document_id": doc_id, "error": str(e)})
                continue

            out_file = out_dir / f"{doc_id}.jsonl"
            with open(out_file, "w", encoding="utf-8") as f:
                for p in pages:
                    line = json.dumps(p, ensure_ascii=False)
                    f.write(line + "\n")
                    combined_f.write(line + "\n")

            counts = Counter(p["quality"] for p in pages)
            summary += counts
            flagged = counts["image_only"] + counts["blank"]
            print(f"{doc_id}: {len(pages)} pages, {flagged} flagged ({dict(counts)})")

    print("\n--- Overall ---")
    print("Page quality totals:", dict(summary))
    print("Documents with errors:", len(errors))
    if errors:
        Path("data/processed/extraction_errors.json").write_text(
            json.dumps(errors, indent=2), encoding="utf-8"
        )
        print("Details written to data/processed/extraction_errors.json")


if __name__ == "__main__":
    main()