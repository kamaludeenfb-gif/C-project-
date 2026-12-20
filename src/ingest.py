from pathlib import Path
import fitz  # PyMuPDF


def extract_pdfs_with_metadata(pdf_paths: list[Path]) -> list[dict]:
    records = []
    for pdf_path in pdf_paths:
        doc = fitz.open(pdf_path)
        for page_index in range(len(doc)):
            text = doc[page_index].get_text("text").strip()
            if not text:
                continue
            records.append({
                "id": f"{pdf_path.stem}_p{page_index + 1}",
                "text": text,
                "metadata": {
                    "source": pdf_path.name,
                    "page": page_index + 1,
                    "total_pages": len(doc),
                },
            })
        doc.close()
    return records
