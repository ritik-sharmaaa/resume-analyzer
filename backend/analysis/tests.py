import io
from unittest import mock

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import User
from .models import Report, Resume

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


def make_docx(lines):
    import zipfile
    from xml.sax.saxutils import escape
    body = "".join(f"<w:p><w:r><w:t>{escape(line)}</w:t></w:r></w:p>" for line in lines)
    xml = ('<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
           f'wordprocessingml/2006/main"><w:body>{body}</w:body></w:document>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", xml)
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
        self.assertEqual(r.data["code"], "BAD_TYPE")
        r = self.upload(make_pdf(RESUME_LINES), name="resume.txt")
        self.assertEqual(r.data["code"], "BAD_TYPE")

    def test_empty_pdf(self):
        self.assertEqual(self.upload(make_pdf([" "])).data["code"], "NO_TEXT")

    @override_settings(GEMINI_API_KEY="")
    def test_missing_key_falls_back_to_built_in_checks(self):
        r = self.upload(make_pdf(RESUME_LINES))
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["engine"], "basic")
        self.assertTrue(1 <= r.data["score"] <= 100)
        self.assertIn("built-in checks", r.data["summary"])
        self.assertTrue(any(c["id"] == "email" and c["status"] == "pass" for c in r.data["checks"]))

    @mock.patch("analysis.gemini.call_gemini", side_effect=gemini_ok)
    def test_word_file_and_resume_is_stored_once(self, _g):
        r = self.upload(make_docx(RESUME_LINES), name="cv.docx")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["resume"]["file_type"], "docx")
        self.upload(make_docx(RESUME_LINES), name="cv-final.docx")
        self.assertEqual(Resume.objects.filter(user=self.user).count(), 1)
        self.assertEqual(Resume.objects.get().filename, "cv-final.docx")
        self.assertEqual(Report.objects.filter(user=self.user).count(), 2)

    @mock.patch("analysis.gemini.call_gemini", side_effect=gemini_ok)
    def test_job_post_and_target_role_reach_the_prompt(self, g):
        self.user.target_role = "Frontend Developer"
        self.user.save()
        job = "We need a React developer with TypeScript, Docker and AWS. React and TypeScript daily."
        r = self.c.post("/api/analyze", {"file": SimpleUploadedFile("r.pdf", make_pdf(RESUME_LINES), "application/pdf"),
                                         "job_description": job}, format="multipart")
        self.assertEqual(r.status_code, 201, r.data)
        prompt = g.call_args[0][0]
        self.assertIn("Frontend Developer", prompt)
        self.assertIn("<job>", prompt)
        self.assertEqual(r.data["target_role"], "Frontend Developer")
        kw = next(c for c in r.data["checks"] if c["id"] == "job_keywords")
        self.assertIn("react", kw["matched"])
        self.assertIn("docker", kw["missing"])

    @mock.patch("analysis.gemini.call_gemini", side_effect=gemini_ok)
    def test_reanalyze_saved_resume(self, _g):
        first = self.upload(make_pdf(RESUME_LINES)).data
        r = self.c.post(f"/api/resumes/{first['resume_id']}/analyze", {"target_role": "Data Analyst"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["target_role"], "Data Analyst")
        other = User.objects.create_user("o2@x.com")
        c2 = APIClient()
        c2.force_authenticate(other)
        self.assertEqual(c2.post(f"/api/resumes/{first['resume_id']}/analyze", {}, format="json").status_code, 404)

    @mock.patch("analysis.gemini.call_gemini", side_effect=gemini_ok)
    def test_daily_limit_from_site_settings(self, _g):
        from core.models import SiteSettings
        site = SiteSettings.load()
        site.daily_analysis_limit = 1
        site.save()
        self.assertEqual(self.upload(make_pdf(RESUME_LINES)).status_code, 201)
        r = self.upload(make_pdf(RESUME_LINES))
        self.assertEqual(r.status_code, 429)
        self.assertEqual(r.data["code"], "LIMIT")
        self.user.is_staff = True
        self.user.save()
        self.assertEqual(self.upload(make_pdf(RESUME_LINES)).status_code, 201)

    @mock.patch("analysis.gemini.call_gemini", side_effect=gemini_ok)
    def test_deleting_last_report_removes_resume_text(self, _g):
        rid = self.upload(make_pdf(RESUME_LINES)).data["id"]
        self.assertEqual(Resume.objects.count(), 1)
        self.c.delete(f"/api/reports/{rid}")
        self.assertEqual(Resume.objects.count(), 0)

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

    @mock.patch("analysis.gemini.time.sleep")
    @mock.patch("analysis.gemini.requests.post")
    def test_retries_once_when_busy(self, post, _sleep):
        import json
        from .gemini import call_gemini
        ok = FakeResp(200, {"candidates": [{"content": {"parts": [{"text": json.dumps({"is_resume": True})}]}}]})
        post.side_effect = [FakeResp(503, {}), ok]
        self.assertEqual(call_gemini("p"), {"is_resume": True})
        self.assertEqual(post.call_count, 2)

    @mock.patch("analysis.gemini.time.sleep")
    @mock.patch("analysis.gemini.requests.post")
    def test_errors(self, post, _sleep):
        from .gemini import GeminiError, call_gemini
        for status, code in [(429, "AI_BUSY"), (403, "AI_ERROR"), (500, "AI_ERROR"), (503, "AI_BUSY")]:
            post.return_value = FakeResp(status, {})
            with self.assertRaises(GeminiError) as ctx:
                call_gemini("p")
            self.assertEqual(ctx.exception.code, code)
        post.return_value = FakeResp(200, {"candidates": [{"content": {"parts": [{"text": "not json"}]}}]})
        with self.assertRaises(GeminiError):
            call_gemini("p")


class ChecksTests(TestCase):
    def test_checks_and_basic_report(self):
        from .checks import basic_report, run_checks
        text = "\n".join(RESUME_LINES)
        checks = run_checks(text, pages=1)
        by_id = {c["id"]: c for c in checks}
        self.assertEqual(by_id["email"]["status"], "pass")
        self.assertEqual(by_id["experience"]["status"], "pass")
        self.assertEqual(by_id["skills"]["status"], "pass")
        self.assertNotIn("job_keywords", by_id)
        report = basic_report(text, checks)
        self.assertEqual(set(report["breakdown"]), {"keywords", "formatting", "experience", "skills"})
        self.assertIn("react", report["found_skills"])

    def test_weak_resume_gets_fixes(self):
        from .checks import basic_report, run_checks
        text = ("I am a hard-working team player. My goal is to grow. I like computers and I want a job. " * 6
                + "\nEducation\nSome college\n")
        checks = run_checks(text)
        statuses = {c["id"]: c["status"] for c in checks}
        self.assertEqual(statuses["email"], "fail")
        self.assertEqual(statuses["pronouns"], "warn")
        self.assertEqual(statuses["cliches"], "warn")
        report = basic_report(text, checks)
        self.assertEqual(report["improvements"][0]["priority"], "high")
        self.assertLess(report["score"], 60)

    def test_prompt_placeholders_are_not_reexpanded(self):
        from .gemini import build_prompt
        prompt = build_prompt("resume says {job} and {context}", job_description="post says {text}")
        self.assertIn("resume says {job} and {context}", prompt)
        self.assertIn("post says {text}", prompt)
