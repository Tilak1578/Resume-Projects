"""Download every PDF listed in SEBI_MF_Document_Inventory.xlsx into data/raw/.

Usage:  pip install openpyxl requests
        python download_sebi_pdfs.py [path/to/SEBI_MF_Document_Inventory.xlsx]

Writes data/raw/<Save As>.pdf, updates the Status column (Downloaded/Failed),
and saves data/raw/inventory.json (file name + source URLs) alongside the PDFs.
"""
import json, sys, time
from pathlib import Path

import requests
from openpyxl import load_workbook

XLSX = Path(sys.argv[1] if len(sys.argv) > 1 else "SEBI_MF_Document_Inventory.xlsx")
OUT = Path("data/raw"); OUT.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "Mozilla/5.0 (research; SEBI MF knowledge base)"}

wb = load_workbook(XLSX)
ws = wb["Inventory"]
cols = {c.value: i for i, c in enumerate(ws[1])}
inventory = []

for row in ws.iter_rows(min_row=2):
    doc_id = row[cols["Doc ID"]].value
    pdf_url = row[cols["Direct PDF URL"]].value
    fname = row[cols["Save As (data/raw/)"]].value
    dest = OUT / fname
    status = "Downloaded" if dest.exists() and dest.stat().st_size > 0 else None
    if not status:
        try:
            r = requests.get(pdf_url, headers=HEADERS, timeout=60)
            r.raise_for_status()
            if not r.content.startswith(b"%PDF"):
                raise ValueError("response is not a PDF")
            dest.write_bytes(r.content)
            status = "Downloaded"
        except Exception as e:
            print(f"[FAIL] {doc_id}: {e}")
            status = "Failed"
        time.sleep(1)  # be polite to sebi.gov.in
    row[cols["Status"]].value = status
    print(f"[{status}] {doc_id} -> {fname}")
    inventory.append({
        "doc_id": doc_id,
        "category": row[cols["Category"]].value,
        "title": row[cols["Title"]].value,
        "issue_date": str(row[cols["Issue Date"]].value)[:10],
        "circular_no": row[cols["Circular / Notification No."]].value,
        "source_page_url": row[cols["Source Page URL (sebi.gov.in)"]].value,
        "pdf_url": pdf_url,
        "file": f"data/raw/{fname}",
        "status": status,
    })

wb.save(XLSX)
(OUT / "inventory.json").write_text(json.dumps(inventory, indent=2, ensure_ascii=False))
print(f"Done: {sum(d['status'] == 'Downloaded' for d in inventory)}/{len(inventory)} downloaded")