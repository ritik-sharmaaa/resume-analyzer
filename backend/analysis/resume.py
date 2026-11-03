"""Read text from a PDF and decide whether it looks like a resume.

These checks run before anything is sent to Gemini, so random documents are
rejected without spending API quota and never receive a score.
"""
import re

from pypdf import PdfReader

MAX_PAGES = 10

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


def extract_text(uploaded_file):
    head = uploaded_file.read(5)
    uploaded_file.seek(0)
    if head != b"%PDF-":
        raise ResumeError("NOT_PDF", "This file is not a PDF. Please upload your resume as a PDF.")
    try:
        reader = PdfReader(uploaded_file)
        if reader.is_encrypted and not reader.decrypt(""):
            raise ResumeError("UNREADABLE", "This PDF is password protected. Remove the password and try again.")
        pages = reader.pages[:MAX_PAGES]
        text = "\n".join((p.extract_text() or "") for p in pages)
    except ResumeError:
        raise
    except Exception as exc:
        raise ResumeError("UNREADABLE", "This PDF could not be read. Try exporting it again.") from exc
    text = re.sub(r"[ \t]+", " ", text).strip()
    if len(text) < 200:
        raise ResumeError(
            "NO_TEXT",
            "We could not find enough text in this PDF. If it is a scanned image, export it as a text PDF from Word or Google Docs.",
        )
    return text


def looks_like_resume(text):
    """Cheap first check. Gemini makes the final decision."""
    lower = text.lower()
    words = len(lower.split())
    groups = sum(1 for pattern in SECTION_GROUPS.values() if re.search(pattern, lower))
    has_contact = bool(EMAIL_RE.search(text) or PHONE_RE.search(text) or LINK_RE.search(text))
    if words < 60 or words > 6000:
        return False
    return groups >= 2 and (has_contact or groups >= 3)
