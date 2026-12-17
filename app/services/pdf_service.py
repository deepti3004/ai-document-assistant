from pypdf import PdfReader
from pypdf.errors import PdfReadError


def extract_pages_from_pdf(pdf_path):

    try:
        pdf = PdfReader(pdf_path, strict=True)

        if pdf.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported")

        pages = []

        for page_number, page in enumerate(pdf.pages, start=1):
            page_text = page.extract_text()

            if not page_text or not page_text.strip():
                continue

            pages.append({
                "page_number": page_number,
                "text": page_text.strip()
            })

        return pages

    except PdfReadError:
        raise ValueError("Invalid or corrupted PDF file")