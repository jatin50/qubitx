import pdfplumber
from docx import Document


def extract_text(path):

    if path.endswith(".pdf"):
        with pdfplumber.open(path) as pdf:
            return " ".join(page.extract_text() or "" for page in pdf.pages)

    if path.endswith(".docx"):
        doc = Document(path)
        return " ".join(p.text for p in doc.paragraphs)

    return ""
