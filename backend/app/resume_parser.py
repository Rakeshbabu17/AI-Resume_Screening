
from pathlib import Path
import fitz  # PyMuPDF
from docx import Document


def extract_text_from_pdf(file_path):
    """
    Extract text from a PDF resume.
    """

    text = ""

    try:
        pdf_document = fitz.open(file_path)

        for page in pdf_document:
            text += page.get_text() + "\n"

        pdf_document.close()

        return text.strip()

    except Exception as error:
        print(f"PDF extraction error: {error}")
        return ""


def extract_text_from_docx(file_path):
    """
    Extract text from a DOCX resume.
    """

    text = ""

    try:
        document = Document(file_path)

        # Extract paragraphs
        for paragraph in document.paragraphs:
            text += paragraph.text + "\n"

        # Extract table content
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + " "

                text += "\n"

        return text.strip()

    except Exception as error:
        print(f"DOCX extraction error: {error}")
        return ""


def extract_resume_text(file_path):
    """
    Identify file format and extract resume text.
    """

    file_path = Path(file_path)

    extension = file_path.suffix.lower()

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Resume file not found: {file_path}"
        )

    if extension == ".pdf":
        return extract_text_from_pdf(file_path)

    elif extension == ".docx":
        return extract_text_from_docx(file_path)

    else:
        raise ValueError("Only PDF and DOCX files are supported.")
