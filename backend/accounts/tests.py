import re
from unittest import mock

from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import EmailOTP, LoginEvent, SocialAccount, User


def code_from_mail():
    return re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class OTPTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from django.core.management import call_command
        call_command("createcachetable", verbosity=0)

    def setUp(self):
        cache.clear()
        self.c = APIClient()

    def test_full_signup_flow(self):
        r = self.c.post("/api/auth/otp/request", {"email": "Ritik@Example.com"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(mail.outbox[-1].to, ["ritik@example.com"])
        code = code_from_mail()
        self.assertFalse(EmailOTP.objects.filter(code_hash=code).exists())  # code is not stored in plain text

        r = self.c.post("/api/auth/otp/verify", {"email": "ritik@example.com", "code": code, "name": "Ritik"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["created"])
        self.assertEqual(r.data["user"]["name"], "Ritik")
        token = r.data["token"]

        self.c.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        self.assertEqual(self.c.get("/api/me").data["email"], "ritik@example.com")

        # the same code cannot be used twice
        r = APIClient().post("/api/auth/otp/verify", {"email": "ritik@example.com", "code": code}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_wrong_code_and_attempt_limit(self):
        self.c.post("/api/auth/otp/request", {"email": "a@b.com"}, format="json")
        code = code_from_mail()
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            r = self.c.post("/api/auth/otp/verify", {"email": "a@b.com", "code": wrong}, format="json")
            self.assertEqual(r.status_code, 400)
        # after 5 wrong tries even the right code is refused
        r = self.c.post("/api/auth/otp/verify", {"email": "a@b.com", "code": code}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertFalse(User.objects.filter(email="a@b.com").exists())

    def test_resend_cooldown_and_bad_email(self):
        self.assertEqual(self.c.post("/api/auth/otp/request", {"email": "nope"}, format="json").status_code, 400)
        self.assertEqual(self.c.post("/api/auth/otp/request", {"email": "x@y.com"}, format="json").status_code, 200)
        self.assertEqual(self.c.post("/api/auth/otp/request", {"email": "x@y.com"}, format="json").status_code, 429)

    def test_me_update_and_delete(self):
        user = User.objects.create_user("u@x.com", "Old")
        self.c.force_authenticate(user)
        self.assertEqual(self.c.patch("/api/me", {"name": "New"}, format="json").data["name"], "New")
        self.assertEqual(self.c.delete("/api/me").status_code, 204)
        self.assertFalse(User.objects.filter(email="u@x.com").exists())

    def test_requires_login(self):
        self.assertEqual(self.c.get("/api/me").status_code, 401)
        self.assertEqual(self.c.get("/api/reports").status_code, 401)


@override_settings(GOOGLE_CLIENT_ID="test-client")
class GoogleTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from django.core.management import call_command
        call_command("createcachetable", verbosity=0)

    def setUp(self):
        cache.clear()

    @mock.patch("accounts.social.google_id_token.verify_oauth2_token")
    def test_google_creates_and_links(self, verify):
        verify.return_value = {"iss": "accounts.google.com", "sub": "g-1", "email": "G@gmail.com",
                               "email_verified": True, "name": "G User"}
        r = APIClient().post("/api/auth/google", {"credential": "x"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["created"])
        r = APIClient().post("/api/auth/google", {"credential": "x"}, format="json")
        self.assertFalse(r.data["created"])
        self.assertEqual(SocialAccount.objects.count(), 1)

    @mock.patch("accounts.social.google_id_token.verify_oauth2_token")
    def test_google_unverified_email_refused(self, verify):
        verify.return_value = {"iss": "accounts.google.com", "sub": "g-2", "email": "x@gmail.com", "email_verified": False}
        self.assertEqual(APIClient().post("/api/auth/google", {"credential": "x"}, format="json").status_code, 400)

    @override_settings(GOOGLE_CLIENT_ID="", APPLE_CLIENT_ID="")
    def test_disabled_when_not_configured(self):
        self.assertEqual(APIClient().post("/api/auth/google", {"credential": "x"}, format="json").status_code, 400)
        self.assertEqual(APIClient().post("/api/auth/apple", {"id_token": "x"}, format="json").status_code, 400)
        cfg = APIClient().get("/api/auth/config").data
        self.assertIsNone(cfg["google_client_id"])
        self.assertIsNone(cfg["apple_client_id"])


@override_settings(EMAIL_BACKEND="accounts.brevo.BrevoEmailBackend", BREVO_API_KEY="bk",
                   DEFAULT_FROM_EMAIL="ResumeAI <fresher@example.com>")
class BrevoTests(TestCase):
    @mock.patch("accounts.brevo.requests.post")
    def test_sends_over_https(self, post):
        post.return_value = mock.Mock(status_code=201, text="{}")
        from django.core.mail import send_mail
        self.assertEqual(send_mail("Hi", "Code 123456", None, ["a@b.com"]), 1)
        url, kwargs = post.call_args[0][0], post.call_args[1]
        self.assertEqual(url, "https://api.brevo.com/v3/smtp/email")
        self.assertEqual(kwargs["headers"]["api-key"], "bk")
        self.assertEqual(kwargs["json"]["sender"], {"email": "fresher@example.com", "name": "ResumeAI"})
        self.assertEqual(kwargs["json"]["to"], [{"email": "a@b.com"}])

    @mock.patch("accounts.brevo.requests.post")
    def test_error_is_raised(self, post):
        post.return_value = mock.Mock(status_code=401, text="unauthorized")
        from django.core.mail import send_mail
        with self.assertRaises(RuntimeError):
            send_mail("Hi", "x", None, ["a@b.com"])


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PasswordTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from django.core.management import call_command
        call_command("createcachetable", verbosity=0)

    def setUp(self):
        cache.clear()
        self.c = APIClient()

    def register(self, email="new@example.com", password="correct horse 42", name="Asha Rao"):
        r = self.c.post("/api/auth/register", {"name": name, "email": email, "password": password}, format="json")
        return r

    def test_signup_needs_the_emailed_code(self):
        r = self.register()
        self.assertEqual(r.status_code, 200, r.data)
        self.assertFalse(User.objects.filter(email="new@example.com").exists())  # not until the code is used
        self.assertNotIn("correct horse", mail.outbox[-1].body)
        r = self.c.post("/api/auth/register/verify", {"email": "new@example.com", "code": code_from_mail()}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertTrue(r.data["created"])
        user = User.objects.get(email="new@example.com")
        self.assertTrue(user.email_verified)
        self.assertEqual(user.name, "Asha Rao")
        self.assertTrue(user.check_password("correct horse 42"))
        self.assertEqual(user.login_events.get().method, "password")

        r = APIClient().post("/api/auth/login", {"email": "NEW@example.com", "password": "correct horse 42"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertFalse(r.data["created"])

    def test_weak_password_and_duplicate(self):
        r = self.register(password="12345678")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["field"], "password")
        User.objects.create_user("taken@example.com", "T", password="another pass 99")
        self.assertEqual(self.register(email="taken@example.com").status_code, 409)

    def test_google_account_can_add_a_password_by_proving_the_email(self):
        user = User.objects.create_user("g@example.com", "G", email_verified=True)
        self.assertEqual(self.register(email="g@example.com").status_code, 200)
        r = self.c.post("/api/auth/register/verify", {"email": "g@example.com", "code": code_from_mail()}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertFalse(r.data["created"])
        user.refresh_from_db()
        self.assertTrue(user.check_password("correct horse 42"))

    def test_wrong_password_and_lockout(self):
        User.objects.create_user("p@example.com", "P", password="right pass 77")
        for _ in range(10):
            r = self.c.post("/api/auth/login", {"email": "p@example.com", "password": "nope nope"}, format="json")
            self.assertEqual(r.status_code, 400)
        r = self.c.post("/api/auth/login", {"email": "p@example.com", "password": "right pass 77"}, format="json")
        self.assertEqual(r.status_code, 429)

    def test_password_login_hint_for_code_only_accounts(self):
        User.objects.create_user("c@example.com", "C")
        r = self.c.post("/api/auth/login", {"email": "c@example.com", "password": "whatever 123"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("does not have a password", r.data["error"])

    def test_forgot_and_reset(self):
        user = User.objects.create_user("f@example.com", "F", password="old pass 123")
        old_token = Token.objects.create(user=user).key
        r = self.c.post("/api/auth/password/forgot", {"email": "f@example.com"}, format="json")
        self.assertEqual(r.status_code, 200)
        code = code_from_mail()
        # unknown addresses get the same answer and no email
        sent = len(mail.outbox)
        self.assertEqual(self.c.post("/api/auth/password/forgot", {"email": "nobody@example.com"}, format="json").status_code, 200)
        self.assertEqual(len(mail.outbox), sent)

        r = self.c.post("/api/auth/password/reset", {"email": "f@example.com", "code": code, "password": "brand new pass 9"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        user.refresh_from_db()
        self.assertTrue(user.check_password("brand new pass 9"))
        self.assertNotEqual(r.data["token"], old_token)  # other devices signed out

    def test_signups_paused(self):
        from core.models import SiteSettings
        site = SiteSettings.load()
        site.allow_signups = False
        site.save()
        self.assertEqual(self.register().status_code, 403)
        self.assertEqual(self.c.post("/api/auth/otp/request", {"email": "z@z.com"}, format="json").status_code, 403)
        self.assertFalse(APIClient().get("/api/auth/config").data["signups_open"])


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ProfileTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from django.core.management import call_command
        call_command("createcachetable", verbosity=0)

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user("me@example.com", "Me Person", password="first pass 55")
        self.c = APIClient()
        self.c.force_authenticate(self.user)

    def test_update_details(self):
        r = self.c.patch("/api/me", {
            "name": "Meera Iyer", "headline": "Analyst", "phone": "+91 98765 43210", "location": "Pune",
            "target_role": "Data Analyst", "experience_level": "junior",
            "linkedin_url": "linkedin.com/in/meera", "website_url": "",
        }, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["linkedin_url"], "https://linkedin.com/in/meera")
        self.assertEqual(r.data["initials"], "MI")
        bad = self.c.patch("/api/me", {"phone": "call me", "experience_level": "wizard"}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.assertIn("phone", bad.data["fields"])
        self.assertIn("experience_level", bad.data["fields"])

    def test_change_password(self):
        r = self.c.post("/api/me/password", {"current_password": "wrong", "new_password": "next pass 66"}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.c.post("/api/me/password", {"current_password": "first pass 55", "new_password": "next pass 66"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertTrue(r.data["changed"])
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("next pass 66"))

    def test_set_first_password_without_current(self):
        social = User.objects.create_user("s@example.com", "S")
        c = APIClient()
        c.force_authenticate(social)
        r = c.post("/api/me/password", {"new_password": "my first pass 1"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertFalse(r.data["changed"])
        self.assertTrue(r.data["user"]["has_password"])

    def test_change_email(self):
        User.objects.create_user("used@example.com")
        self.assertEqual(self.c.post("/api/me/email", {"email": "used@example.com", "password": "first pass 55"}, format="json").status_code, 409)
        self.assertEqual(self.c.post("/api/me/email", {"email": "new@example.com", "password": "bad"}, format="json").status_code, 400)
        r = self.c.post("/api/me/email", {"email": "new@example.com", "password": "first pass 55"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(mail.outbox[-1].to, ["new@example.com"])
        code = code_from_mail()
        # another account cannot use the code
        other = User.objects.create_user("x@example.com")
        c2 = APIClient()
        c2.force_authenticate(other)
        self.assertEqual(c2.post("/api/me/email/verify", {"email": "new@example.com", "code": code}, format="json").status_code, 400)

        r = self.c.post("/api/me/email/verify", {"email": "new@example.com", "code": code}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "new@example.com")
        self.assertEqual(mail.outbox[-1].to, ["me@example.com"])  # notice to the old address

    def test_activity_and_unlink(self):
        LoginEvent.objects.create(user=self.user, method="google", user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0 Safari/537.36")
        SocialAccount.objects.create(user=self.user, provider="google", uid="g-9")
        r = self.c.get("/api/me/activity")
        self.assertEqual(r.data[0]["device"], "Chrome on macOS")
        r = self.c.delete("/api/me/social/google")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["providers"], [])
        self.assertEqual(self.c.delete("/api/me/social/google").status_code, 404)


@override_settings(STORAGES={
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})
class ContactAndAdminTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from django.core.management import call_command
        call_command("createcachetable", verbosity=0)

    def setUp(self):
        cache.clear()

    def test_contact_message_is_saved(self):
        from core.models import ContactMessage
        r = APIClient().post("/api/contact", {"name": "Ravi", "email": "ravi@example.com", "message": "The upload button does nothing on Safari."}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(ContactMessage.objects.get().email, "ravi@example.com")
        self.assertEqual(APIClient().post("/api/contact", {"name": "R", "email": "bad", "message": "hello there friend"}, format="json").status_code, 400)

    def test_admin_dashboard_and_lists_load(self):
        from django.test import Client
        from analysis.models import Report
        admin_user = User.objects.create_superuser("admin@example.com", "Admin", password="admin pass 123")
        Report.objects.create(user=admin_user, filename="cv.pdf", score=66, level="good",
                              improvements=[{"priority": "high", "area": "Skills", "issue": "x", "fix": "y"}],
                              checks=[{"id": "email", "label": "Email", "status": "pass", "detail": "ok"}])
        LoginEvent.objects.create(user=admin_user, method="password")
        c = Client()
        c.force_login(admin_user)
        r = c.get("/admin/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "System status")
        self.assertContains(r, "How people sign in")
        for url in ["/admin/accounts/user/", f"/admin/accounts/user/{admin_user.pk}/change/",
                    "/admin/analysis/report/", f"/admin/analysis/report/{Report.objects.get().pk}/change/",
                    "/admin/accounts/loginevent/", "/admin/core/contactmessage/", "/admin/analysis/resume/",
                    "/admin/accounts/emailotp/", "/admin/accounts/user/?method=password"]:
            self.assertEqual(c.get(url).status_code, 200, url)
        self.assertEqual(c.get("/admin/core/sitesettings/").status_code, 302)
        r = c.post("/admin/accounts/user/", {"action": "export_users_csv", "_selected_action": [admin_user.pk]})
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
