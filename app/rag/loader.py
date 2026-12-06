"""
PDF loading using PyMuPDF. Extracts text per page so that page
numbers can be preserved through chunking — this is what makes
accurate citations possible later.
"""

import pymupdf as fitz

def load_pdf_from_bytes(file_bytes:bytes) -> list[dict]:
    pages=[]
    doc=fitz.open(stream=file_bytes, filetype="pdf")
    try:
        for i,page in enumerate(doc):
            text=page.get_text("text").strip()
            if text:
                pages.append({"page_number":i+1,"text":text})

    finally:
        doc.close()

    return pages
