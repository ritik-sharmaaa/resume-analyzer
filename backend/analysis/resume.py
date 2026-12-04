"""Read text from a PDF or Word file and decide whether it looks like a resume.

These checks run before anything is sent to Gemini, so random documents are
rejected without spending API quota and never receive a score.
"""
import hashlib
import html
import re
import zipfile
from dataclasses import dataclass

from pypdf import PdfReader

MAX_PAGES = 10
MAX_DOCX_XML_BYTES = 15 * 1024 * 1024  # guards against zip bombs

SECTION_GROUPS = {
    "experience": r"\b(experience|employment|work history|internships?|professional background)\b",
    "education": r"\b(education|university|college|degree|b\.?\s?tech|b\.?\s?sc|bachelor|master|diploma|school|cgpa|gpa)\b",
    "skills": r"\b(skills|technical skills|tools|technologies|competencies)\b",
    "projects": r"\b(projects?|portfolio)\b",
    "summary": r"\b(summary|objective|profile|about me)\b",
    "achievements": r"\b(certifications?|achievements?|awards?|publications?|volunteer(ing)?|extracurricular)\b",
}
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(\+?\d[\d\s().-]{8,}\d)")
LINK_RE = re.compile(r"(linkedin\.com|github\.com)", re.I)


class ResumeError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class ExtractedResume:
    text: str
    file_type: str          # "pdf" or "docx"
    pages: int | None
    sha256: str

    @property
    def word_count(self):
        return len(self.text.split())


def _clean(text):
    text = re.sub(r"[ \t ]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()


def _read_pdf(data, uploaded_file):
    try:
        reader = PdfReader(uploaded_file)
        if reader.is_encrypted and not reader.decrypt(""):
            raise ResumeError("UNREADABLE", "This PDF is password protected. Remove the password and try again.")
        total = len(reader.pages)
        pages = reader.pages[:MAX_PAGES]
        text = "\n".join((p.extract_text() or "") for p in pages)
    except ResumeError:
        raise
    except Exception as exc:
        raise ResumeError("UNREADABLE", "This PDF could not be read. Try exporting it again.") from exc
    return text, total


def _read_docx(uploaded_file):
    try:
        with zipfile.ZipFile(uploaded_file) as z:
            info = z.getinfo("word/document.xml")
            if info.file_size > MAX_DOCX_XML_BYTES:
                raise ResumeError("UNREADABLE", "This Word file is too large to read.")
            xml = z.read(info).decode("utf-8", errors="ignore")
    except ResumeError:
        raise
    except (KeyError, zipfile.BadZipFile, OSError) as exc:
        raise ResumeError("UNREADABLE", "This Word file could not be read. Save it again as .docx or export a PDF.") from exc
    xml = re.sub(r"<w:tab/>", "\t", xml)
    xml = re.sub(r"<w:(br|cr)/>", "\n", xml)
    xml = re.sub(r"</w:p>", "\n", xml)
    text = html.unescape(re.sub(r"<[^>]+>", "", xml))
    return text


def extract(uploaded_file):
    """Return the text of an uploaded PDF or .docx file, or raise ResumeError."""
    name = (uploaded_file.name or "").lower()
    data = uploaded_file.read()
    uploaded_file.seek(0)
    digest = hashlib.sha256(data).hexdigest()

    if name.endswith(".pdf"):
        if not data.startswith(b"%PDF-"):
            raise ResumeError("NOT_PDF", "This file is not a real PDF. Export your resume as a PDF and try again.")
        text, pages = _read_pdf(data, uploaded_file)
        kind = "pdf"
    elif name.endswith(".docx"):
        if not data.startswith(b"PK"):
            raise ResumeError("BAD_TYPE", "This file is not a real Word document. Save it as .docx or export a PDF.")
        text, pages = _read_docx(uploaded_file), None
        kind = "docx"
    elif name.endswith(".doc"):
        raise ResumeError("BAD_TYPE", "Old .doc files cannot be read. Save it as .docx or export a PDF.")
    else:
        raise ResumeError("BAD_TYPE", "Upload your resume as a PDF or Word (.docx) file.")

    text = _clean(text)
    if len(text) < 200:
        raise ResumeError(
            "NO_TEXT",
            "We could not find enough text in this file. If it is a scanned image, export it as a text PDF from Word or Google Docs.",
        )
    return ExtractedResume(text=text, file_type=kind, pages=pages, sha256=digest)


def looks_like_resume(text):
    """Cheap first check. Gemini makes the final decision."""
    lower = text.lower()
    words = len(lower.split())
    groups = sum(1 for pattern in SECTION_GROUPS.values() if re.search(pattern, lower))
    has_contact = bool(EMAIL_RE.search(text) or PHONE_RE.search(text) or LINK_RE.search(text))
    if words < 60 or words > 6000:
        return False
    return groups >= 2 and (has_contact or groups >= 3)
