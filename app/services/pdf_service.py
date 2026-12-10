from pypdf import PdfReader


def extract_text_from_pdf(pdf_path):

    pdf = PdfReader(pdf_path)

    text = ""

    for page in pdf.pages:
        page_text = page.extract_text()

        if not page_text:
            continue

        text += page_text + "\n"

    return text.strip()




def extract_pages_from_pdf(pdf_path):
    pdf = PdfReader(pdf_path)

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
