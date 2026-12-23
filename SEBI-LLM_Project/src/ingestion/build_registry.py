"""
Day 3: Build the SEBI document metadata registry.

What this script does
---------------------
1. Reads your Day 2 inventory (data/raw/inventory.json).
2. Cleans it: turns placeholder values like "—" (or the broken "�") into
   proper empty values (None), and fixes broken dashes in titles.
3. Adds the Day 3 fields: authority, document type, status
   (current / superseded / historical), what each document supersedes,
   and effective date where we know it.
4. If the PDFs are present in data/raw/, opens each one with PyMuPDF and
   records page count, file size and a SHA-256 fingerprint (so you can
   tell later if a file changed).
5. Writes two files:
      data/processed/document_registry.json   (for code to read)
      data/processed/document_registry.csv    (to open in Excel)

How to run (from the repository root, with your venv active)
------------------------------------------------------------
    pip install pymupdf
    python src/ingestion/build_registry.py
"""

import csv
import hashlib
import json
from pathlib import Path

try:
    import fitz  # this is PyMuPDF's import name
except ImportError:
    fitz = None  # the script still works, it just skips page counts

# ---------------------------------------------------------------------------
# Paths. Path(__file__) is this script; parents[2] walks up
# src/ingestion/ -> src/ -> repository root.
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parents[2]
INVENTORY_FILE = REPO_ROOT / "data" / "raw" / "inventory.json"
OUTPUT_DIR = REPO_ROOT / "data" / "processed"

# Values that mean "we don't know this". Your inventory.json was saved
# with the wrong text encoding, so "—" turned into "�".
EMPTY_MARKERS = {"", "—", "-", "–", "\ufffd", "N/A", "n/a"}

# ---------------------------------------------------------------------------
# Version information. This is the part a script cannot guess on its own:
# a human (you) decides which document replaced which. I filled it in from
# the Notes column of your Excel file. Anything marked needs_review=True is
# my best judgement and worth checking against the PDF.
#
#   status:
#     current    -> still in force, the copilot should prefer it
#     superseded -> replaced by a newer document named in superseded_by
#     historical -> older circular whose rules were folded into a Master
#                   Circular, or a background paper (consultation / board
#                   memo) that never had legal force on its own
# ---------------------------------------------------------------------------
VERSION_INFO = {
    # Master Circulars & Regulations
    "MC-01": {"status": "current", "supersedes": ["MC-02"]},
    "MC-02": {"status": "superseded", "superseded_by": "MC-01", "supersedes": ["MC-03", "MC-04"]},
    "MC-03": {"status": "superseded", "superseded_by": "MC-02"},
    "MC-04": {"status": "superseded", "superseded_by": "MC-02"},
    "MC-05": {"status": "historical", "needs_review": True},
    "MC-06": {"status": "current", "effective_date": "2026-04-01"},
    "MC-07": {"status": "current", "amends": "MC-06"},
    # Scheme Categorization
    "CAT-01": {"status": "current", "supersedes": ["CAT-02"]},
    "CAT-02": {"status": "superseded", "superseded_by": "CAT-01"},
    "CAT-03": {"status": "historical", "needs_review": True},
    # NAV & Valuation (older circulars consolidated into the Master Circular)
    "NAV-01": {"status": "historical", "supersedes": ["NAV-02"]},
    "NAV-02": {"status": "superseded", "superseded_by": "NAV-01", "needs_review": True},
    "NAV-03": {"status": "superseded", "superseded_by": "NAV-02", "needs_review": True},
    "NAV-04": {"status": "historical"},
    "NAV-05": {"status": "historical"},
    "NAV-06": {"status": "historical", "needs_review": True},
    "NAV-07": {"status": "current"},
    # Investor Protection (not MF-only, so not inside the MF Master Circular)
    "INV-01": {"status": "current", "supersedes": ["INV-02"], "needs_review": True},
    "INV-02": {"status": "superseded", "superseded_by": "INV-01", "needs_review": True},
    "INV-03": {"status": "current", "needs_review": True},
    "INV-04": {"status": "current", "supersedes": ["INV-05"]},
    "INV-05": {"status": "superseded", "superseded_by": "INV-04", "needs_review": True},
    "INV-06": {"status": "current", "needs_review": True},  # later amended in 2025
    # Disclosure
    "DIS-01": {"status": "current", "supersedes": ["DIS-03", "DIS-04", "DIS-05"]},
    "DIS-02": {"status": "historical"},
    "DIS-03": {"status": "superseded", "superseded_by": "DIS-01"},
    "DIS-04": {"status": "superseded", "superseded_by": "DIS-01"},
    "DIS-05": {"status": "superseded", "superseded_by": "DIS-01"},
    # Risk Management
    "RISK-01": {"status": "historical"},
    "RISK-02": {"status": "historical"},
    "RISK-03": {"status": "historical"},
    "RISK-04": {"status": "historical"},
    "RISK-05": {"status": "historical"},
    # Advertisement
    "ADV-01": {"status": "historical"},
    "ADV-02": {"status": "historical"},
    "ADV-03": {"status": "historical"},
    "ADV-04": {"status": "historical"},  # consultation paper, not yet a rule
    # ESG
    "ESG-01": {"status": "historical"},
    "ESG-02": {"status": "current"},
    "ESG-03": {"status": "historical"},  # consultation paper
    "ESG-04": {"status": "historical"},  # board memo
    "ESG-05": {"status": "current"},
}


def clean(value):
    """Turn placeholder values into None and fix broken dash characters."""
    if value is None:
        return None
    value = str(value).strip()
    if value in EMPTY_MARKERS:
        return None
    return value.replace("\ufffd", "–")


def guess_doc_type(title):
    """Classify a document from words in its title."""
    t = title.lower()
    if "consultation paper" in t:
        return "consultation_paper"
    if "board memorandum" in t:
        return "board_memo"
    if t.startswith("sebi (mutual funds)"):
        return "regulation"
    # Check annexes before "master circular", because their titles
    # also contain the words "Master Circular".
    if t.startswith(("annexures", "formats", "policy related")):
        return "master_circular_annex"
    if "master circular" in t:
        return "master_circular"
    if "standard format" in t:
        return "format"
    return "circular"


def pdf_facts(pdf_path):
    """Page count, size and fingerprint of a PDF, or None if it is missing."""
    if not pdf_path.exists():
        return {"file_exists": False}
    facts = {
        "file_exists": True,
        "file_size_kb": round(pdf_path.stat().st_size / 1024, 1),
        "sha256": hashlib.sha256(pdf_path.read_bytes()).hexdigest(),
    }
    if fitz is not None:
        with fitz.open(pdf_path) as doc:
            facts["page_count"] = doc.page_count
    return facts


def build_record(item):
    doc_id = clean(item["doc_id"])
    title = clean(item["title"])
    info = VERSION_INFO.get(doc_id, {"status": "historical", "needs_review": True})

    record = {
        "document_id": doc_id,
        "title": title,
        "authority": "SEBI",
        "category": clean(item["category"]),
        "doc_type": guess_doc_type(title),
        "circular_number": clean(item.get("circular_no")),
        "publication_date": clean(item.get("issue_date")),
        "effective_date": info.get("effective_date"),
        "status": info["status"],
        "supersedes": info.get("supersedes", []),
        "superseded_by": info.get("superseded_by"),
        "amends": info.get("amends"),
        "needs_review": info.get("needs_review", False),
        "source_page_url": clean(item.get("source_page_url")),
        "pdf_url": clean(item.get("pdf_url")),
        "local_path": clean(item.get("file")),
        "download_status": clean(item.get("status")),
    }
    if record["local_path"]:
        record.update(pdf_facts(REPO_ROOT / record["local_path"]))
    return record


def main():
    # errors="replace" lets us read the file even though it was saved
    # with the wrong encoding.
    with open(INVENTORY_FILE, encoding="utf-8", errors="replace") as f:
        inventory = json.load(f)

    registry = [build_record(item) for item in inventory]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # ensure_ascii=False keeps "–" readable instead of "\u2013".
    json_path = OUTPUT_DIR / "document_registry.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2, ensure_ascii=False)

    # utf-8-sig adds a marker so Excel opens the dashes correctly.
    csv_path = OUTPUT_DIR / "document_registry.csv"
    # Every key that appears in any record becomes a column.
    columns = list(dict.fromkeys(k for r in registry for k in r))
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for r in registry:
            writer.writerow({**r, "supersedes": ";".join(r["supersedes"])})

    # A short summary so you can eyeball the result.
    counts = {}
    for r in registry:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    missing = [r["document_id"] for r in registry if r.get("file_exists") is False]
    review = [r["document_id"] for r in registry if r["needs_review"]]

    print(f"Wrote {len(registry)} documents to {json_path} and {csv_path}")
    print("By status:", counts)
    print("PDFs missing from data/raw/:", missing or "none")
    print("Worth checking by hand:", ", ".join(review))


if __name__ == "__main__":
    main()
