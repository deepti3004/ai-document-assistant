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