import io
from unittest import mock

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import User
from .models import Report

RESUME_LINES = [
    "Ritik Sharma", "ritik@example.com | +91 98765 43210 | github.com/ritik",
    "SUMMARY", "Data science student looking for a software engineering internship.",
    "EXPERIENCE", "Frontend Intern, Acme Pvt Ltd, May 2025 to Aug 2025",
    "Built React dashboards used by the support team and reduced page load time by 30 percent.",
    "Wrote unit tests with Jest and reviewed pull requests from two other interns.",
    "EDUCATION", "BS in Data Science and Applications, IIT Madras, expected 2027, CGPA 8.4",
    "SKILLS", "JavaScript, React, Python, Django, SQL, Git, HTML, CSS, REST APIs",
    "PROJECTS", "Resume analyzer web app using Django, PostgreSQL and the Gemini API.",
    "Expense tracker built with Python and SQLite with charts for monthly spending.",
]
INVOICE_LINES = [
    "INVOICE #2291", "Bill to: Sharma Traders, Main Road, Jaipur",
    "Item: Office chairs, quantity 12, rate 2,500, amount 30,000",
    "Item: Desks, quantity 6, rate 7,000, amount 42,000",
    "Subtotal 72,000. GST 18 percent 12,960. Total due 84,960.",
    "Payment terms: within 30 days of the invoice date by bank transfer to the account below.",
    "Thank you for your business. Please quote the invoice number with your payment.",
] * 2


def make_pdf(lines):
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    y = 800
    for line in lines:
        c.drawString(40, y, line)
        y -= 18
    c.save()
    return buf.getvalue()


def gemini_ok(_prompt):
    return {
        "is_resume": True, "document_type": "resume", "confidence": 0.97,
        "breakdown": {"keywords": 70, "formatting": 80, "experience": 60, "skills": 70},
        "summary": "Solid student resume.",
        "found_skills": ["React", "Python"], "missing_skills": ["Docker"],
        "strengths": ["Quantified impact"],
        "improvements": [
            {"priority": "low", "area": "Summary", "issue": "Summary is generic.", "fix": "Name the target role."},
            {"priority": "high", "area": "Keywords", "issue": "No cloud keywords.", "fix": "Add AWS if used."},
        ],
    }


@override_settings(GEMINI_API_KEY="test-key")
class AnalyzeTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from django.core.management import call_command
        call_command("createcachetable", verbosity=0)

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user("r@x.com", "R")
        self.c = APIClient()
        self.c.force_authenticate(self.user)

    def upload(self, data, name="resume.pdf"):
        return self.c.post("/api/analyze", {"file": SimpleUploadedFile(name, data, "application/pdf")}, format="multipart")

    @mock.patch("analysis.gemini.call_gemini", side_effect=gemini_ok)
    def test_resume_gets_report_with_ranked_improvements(self, _g):
        r = self.upload(make_pdf(RESUME_LINES))
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["score"], 70)  # 70*.3 + 80*.2 + 60*.25 + 70*.25 = 69.5 -> 70
        self.assertEqual(r.data["level"], "good")
        self.assertEqual([i["priority"] for i in r.data["improvements"]], ["high", "low"])
        self.assertEqual(Report.objects.filter(user=self.user).count(), 1)

    @mock.patch("analysis.gemini.call_gemini")
    def test_invoice_rejected_before_gemini(self, g):
        r = self.upload(make_pdf(INVOICE_LINES))
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.data["code"], "NOT_A_RESUME")
        g.assert_not_called()
        self.assertEqual(Report.objects.count(), 0)

    @mock.patch("analysis.gemini.call_gemini", return_value={"is_resume": False, "document_type": "cover letter", "confidence": 0.9})
    def test_gemini_says_not_resume(self, _g):
        r = self.upload(make_pdf(RESUME_LINES))
        self.assertEqual(r.data["code"], "NOT_A_RESUME")
        self.assertIn("cover letter", r.data["error"])
        self.assertEqual(Report.objects.count(), 0)

    @mock.patch("analysis.gemini.call_gemini", return_value={**gemini_ok(""), "confidence": 0.3})
    def test_low_confidence_rejected(self, _g):
        self.assertEqual(self.upload(make_pdf(RESUME_LINES)).data["code"], "NOT_A_RESUME")

    def test_not_a_pdf(self):
        r = self.upload(b"hello this is text", name="resume.pdf")
        self.assertEqual(r.data["code"], "NOT_PDF")
        r = self.upload(make_pdf(RESUME_LINES), name="resume.docx")
        self.assertEqual(r.data["code"], "NOT_PDF")

    def test_empty_pdf(self):
        self.assertEqual(self.upload(make_pdf([" "])).data["code"], "NO_TEXT")

    @override_settings(GEMINI_API_KEY="")
    def test_missing_key(self):
        self.assertEqual(self.upload(make_pdf(RESUME_LINES)).data["code"], "AI_NOT_CONFIGURED")

    def test_reports_are_private(self):
        mine = Report.objects.create(user=self.user, filename="a.pdf", score=50, level="good")
        other = User.objects.create_user("o@x.com")
        theirs = Report.objects.create(user=other, filename="b.pdf", score=50, level="good")
        self.assertEqual([r["id"] for r in self.c.get("/api/reports").data], [mine.id])
        self.assertEqual(self.c.get(f"/api/reports/{theirs.id}").status_code, 404)
        self.assertEqual(self.c.delete(f"/api/reports/{theirs.id}").status_code, 404)
        self.assertEqual(self.c.delete(f"/api/reports/{mine.id}").status_code, 204)


class FakeResp:
    def __init__(self, status, payload):
        self.status_code = status
        self._payload = payload
        self.text = str(payload)

    def json(self):
        return self._payload


@override_settings(GEMINI_API_KEY="k", GEMINI_MODEL="gemini-3.5-flash-lite")
class GeminiParsingTests(TestCase):
    @mock.patch("analysis.gemini.requests.post")
    def test_parses_fenced_json_and_skips_thoughts(self, post):
        import json
        from .gemini import call_gemini
        body = "```json\n" + json.dumps({"is_resume": True}) + "\n```"
        post.return_value = FakeResp(200, {"candidates": [{"content": {"parts": [
            {"text": "thinking...", "thought": True}, {"text": body}]}}]})
        self.assertEqual(call_gemini("p"), {"is_resume": True})
        args, kwargs = post.call_args
        self.assertIn("gemini-3.5-flash-lite:generateContent", args[0])
        self.assertEqual(kwargs["headers"]["x-goog-api-key"], "k")
        self.assertNotIn("key=", args[0])

    @mock.patch("analysis.gemini.requests.post")
    def test_errors(self, post):
        from .gemini import GeminiError, call_gemini
        for status, code in [(429, "AI_BUSY"), (403, "AI_ERROR"), (500, "AI_ERROR")]:
            post.return_value = FakeResp(status, {})
            with self.assertRaises(GeminiError) as ctx:
                call_gemini("p")
            self.assertEqual(ctx.exception.code, code)
        post.return_value = FakeResp(200, {"candidates": [{"content": {"parts": [{"text": "not json"}]}}]})
        with self.assertRaises(GeminiError):
            call_gemini("p")
