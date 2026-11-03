import re
from unittest import mock

from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import EmailOTP, SocialAccount, User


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
