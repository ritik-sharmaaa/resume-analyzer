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
            user.set_unusable_password()  # users sign in with a code, Google or Apple
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name="", password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self.create_user(email, name, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=120, blank=True)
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

    def __str__(self):
        return f"{self.provider}:{self.user.email}"


def _hash_code(email, code):
    key = settings.SECRET_KEY.encode()
    return hmac.new(key, f"{email}:{code}".encode(), hashlib.sha256).hexdigest()


class EmailOTP(models.Model):
    """A 6-digit sign-in code. Only a keyed hash of the code is stored."""

    email = models.EmailField(db_index=True)
    code_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "email sign-in code"

    @classmethod
    def issue(cls, email):
        code = f"{secrets.randbelow(1_000_000):06d}"
        cls.objects.filter(created_at__lt=timezone.now() - timezone.timedelta(days=1)).delete()
        cls.objects.filter(email=email, used=False).update(used=True)  # old codes stop working
        otp = cls.objects.create(
            email=email,
            code_hash=_hash_code(email, code),
            expires_at=timezone.now() + timezone.timedelta(minutes=settings.OTP_TTL_MINUTES),
        )
        return otp, code

    def is_valid(self):
        return not self.used and timezone.now() < self.expires_at and self.attempts < settings.OTP_MAX_ATTEMPTS

    def matches(self, code):
        return hmac.compare_digest(self.code_hash, _hash_code(self.email, code))
