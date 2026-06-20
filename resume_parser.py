import pdfplumber
import docx
import io
import re


def extract_text_from_pdf(file_bytes):
    """Extract text from a PDF file (bytes)"""
    text = ""
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text


def extract_text_from_docx(file_bytes):
    """Extract text from a DOCX file (bytes)"""
    doc = docx.Document(io.BytesIO(file_bytes))
    text = "\n".join(
        paragraph.text for paragraph in doc.paragraphs
    )
    return text


def extract_text_from_txt(file_bytes):
    """Extract text from a plain .txt file (bytes)"""
    return file_bytes.decode("utf-8", errors="ignore")


def extract_resume_text(filename, file_bytes):
    """
    Route to the correct extractor based on file extension.
    Returns cleaned plain text.
    """
    filename_lower = filename.lower()

    if filename_lower.endswith(".pdf"):
        raw_text = extract_text_from_pdf(file_bytes)
    elif filename_lower.endswith(".docx"):
        raw_text = extract_text_from_docx(file_bytes)
    elif filename_lower.endswith(".txt"):
        raw_text = extract_text_from_txt(file_bytes)
    else:
        raise ValueError(
            f"Unsupported file type: {filename}. "
            "Use PDF, DOCX, or TXT."
        )

    return clean_text(raw_text)


def clean_text(text):
    """Normalize whitespace and remove weird characters"""
    text = re.sub(r"\s+", " ", text)
    text = text.strip()
    return text


def extract_email(text):
    """Pull email address from resume text"""
    match = re.search(
        r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
        text
    )
    return match.group(0) if match else "Not found"


def extract_phone(text):
    """Pull phone number from resume text"""
    match = re.search(
        r"(\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}",
        text
    )
    return match.group(0) if match else "Not found"


def extract_candidate_name(filename):
    """
    Fallback name guess from filename
    e.g. 'John_Smith_Resume.pdf' -> 'John Smith'
    """
    name = filename.rsplit(".", 1)[0]
    name = re.sub(r"(?i)(resume|cv)", "", name)
    name = re.sub(r"[_\-]+", " ", name)
    name = " ".join(name.split())
    return name.title() if name else "Unknown Candidate"