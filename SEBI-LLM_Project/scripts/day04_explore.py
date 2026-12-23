import pymupdf  # this is the PyMuPDF library

pdf_path = "data/raw/MC-01_2026-03-20_master-circular-for-mutual-funds.pdf"

doc = pymupdf.open(pdf_path)          # 1. open the file
print("Pages:", doc.page_count)
print("Metadata:", doc.metadata)

for page in doc:                      # 2. loop over pages
    text = page.get_text()            # 3. get the text from one page
    print(f"Page {page.number + 1}: {len(text)} characters")

print("\n----- First 800 characters of page 1 -----")
print(doc[0].get_text()[:800])

doc.close()