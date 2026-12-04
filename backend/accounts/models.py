import hashlib
import hmac
import secrets

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, name="", password=None, **extra):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, name=name, **extra)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()  # signs in with a code, Google or Apple until a password is set
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name="", password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("email_verified", True)
        return self.create_user(email, name, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    EXPERIENCE_LEVELS = [
        ("student", "Student or new graduate"),
        ("junior", "0 to 2 years"),
        ("mid", "3 to 5 years"),
        ("senior", "6 to 10 years"),
        ("lead", "More than 10 years"),
    ]

    email = models.EmailField(unique=True)
    email_verified = models.BooleanField(default=False)
    name = models.CharField(max_length=120, blank=True)

    # Profile details. Target role and experience level are sent with each
    # analysis so the feedback fits the job the person is applying for.
    headline = models.CharField("current title", max_length=120, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    location = models.CharField(max_length=120, blank=True)
    target_role = models.CharField(max_length=120, blank=True)
    experience_level = models.CharField(max_length=10, choices=EXPERIENCE_LEVELS, blank=True)
    linkedin_url = models.URLField("LinkedIn", max_length=300, blank=True)
    website_url = models.URLField("website or portfolio", max_length=300, blank=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.email

    @property
    def initials(self):
        parts = [p for p in (self.name or "").split() if p]
        if len(parts) >= 2:
            return (parts[0][0] + parts[-1][0]).upper()
        src = (self.name or self.email).strip()
        return src[:2].upper()


class SocialAccount(models.Model):
    GOOGLE = "google"
    APPLE = "apple"
    PROVIDERS = [(GOOGLE, "Google"), (APPLE, "Apple")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="social_accounts")
    provider = models.CharField(max_length=20, choices=PROVIDERS)
    uid = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("provider", "uid")]
        verbose_name = "linked Google or Apple account"

    def __str__(self):
        return f"{self.provider}:{self.user.email}"


class LoginEvent(models.Model):
    """One successful sign-in. Shown to the person on their profile and to admins."""

    PASSWORD = "password"
    CODE = "code"
    GOOGLE = "google"
    APPLE = "apple"
    METHODS = [(PASSWORD, "Password"), (CODE, "Email code"), (GOOGLE, "Google"), (APPLE, "Apple")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="login_events")
    method = models.CharField(max_length=10, choices=METHODS)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "sign-in"

    def __str__(self):
        return f"{self.user} via {self.method}"

    @property
    def device(self):
        """A short, readable description of the browser, e.g. "Chrome on macOS"."""
        ua = self.user_agent
        browser = next((name for key, name in [
            ("Edg/", "Edge"), ("OPR/", "Opera"), ("Firefox/", "Firefox"),
            ("Chrome/", "Chrome"), ("Safari/", "Safari"),
        ] if key in ua), "")
        system = next((name for key, name in [
            ("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"),
            ("Mac OS X", "macOS"), ("Windows", "Windows"), ("Linux", "Linux"),
        ] if key in ua), "")
        if browser and system:
            return f"{browser} on {system}"
        return browser or system or "Unknown device"


def _hash_code(email, code):
    key = settings.SECRET_KEY.encode()
    return hmac.new(key, f"{email}:{code}".encode(), hashlib.sha256).hexdigest()


class EmailOTP(models.Model):
    """A 6-digit code sent by email. Only a keyed hash of the code is stored.

    The same table serves four flows, kept apart by `purpose`. A signup code
    carries the new account's name and hashed password in `payload`, so the
    account is only created once the person proves they own the address.
    """

    LOGIN = "login"
    SIGNUP = "signup"
    RESET = "reset"
    EMAIL_CHANGE = "email_change"
    PURPOSES = [(LOGIN, "Sign in"), (SIGNUP, "New account"), (RESET, "Password reset"), (EMAIL_CHANGE, "Email change")]

    email = models.EmailField(db_index=True)
    purpose = models.CharField(max_length=12, choices=PURPOSES, default=LOGIN)
    payload = models.JSONField(default=dict, blank=True)
    code_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "email code"

    @classmethod
    def issue(cls, email, purpose=LOGIN, payload=None):
        code = f"{secrets.randbelow(1_000_000):06d}"
        cls.objects.filter(created_at__lt=timezone.now() - timezone.timedelta(days=1)).delete()
        # Older unused codes for the same address and flow stop working.
        cls.objects.filter(email=email, purpose=purpose, used=False).update(used=True)
        otp = cls.objects.create(
            email=email,
            purpose=purpose,
            payload=payload or {},
            code_hash=_hash_code(email, code),
            expires_at=timezone.now() + timezone.timedelta(minutes=settings.OTP_TTL_MINUTES),
        )
        return otp, code

    def is_valid(self):
        return not self.used and timezone.now() < self.expires_at and self.attempts < settings.OTP_MAX_ATTEMPTS

    def matches(self, code):
        return hmac.compare_digest(self.code_hash, _hash_code(self.email, code))
