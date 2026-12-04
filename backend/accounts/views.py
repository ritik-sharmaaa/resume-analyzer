import ipaddress
import logging
import re

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import update_last_login
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import URLValidator, validate_email
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle

from core.models import SiteSettings
from .models import EmailOTP, LoginEvent, SocialAccount, User
from .social import SocialAuthError, verify_apple, verify_google

log = logging.getLogger(__name__)

SIGNUPS_PAUSED = "New accounts are paused right now. Please try again later."
LOCKOUT_FAILURES = 10
LOCKOUT_SECONDS = 15 * 60


# ── Helpers ──────────────────────────────────────────────

def user_json(user):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "email_verified": user.email_verified,
        "initials": user.initials,
        "joined": user.date_joined.isoformat(),
        "providers": sorted({s.provider for s in user.social_accounts.all()}),
        "has_password": user.has_usable_password(),
        "headline": user.headline,
        "phone": user.phone,
        "location": user.location,
        "target_role": user.target_role,
        "experience_level": user.experience_level,
        "linkedin_url": user.linkedin_url,
        "website_url": user.website_url,
        "is_staff": user.is_staff,
    }


def client_ip(request):
    raw = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR", "")
    try:
        return str(ipaddress.ip_address(raw))
    except ValueError:
        return None


def login_response(request, user, created, method):
    token, _ = Token.objects.get_or_create(user=user)
    update_last_login(None, user)
    LoginEvent.objects.create(
        user=user, method=method, ip_address=client_ip(request),
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:300],
    )
    return Response({"token": token.key, "user": user_json(user), "created": created})


def new_token(user):
    """Sign out every device by replacing the token, and return the new one."""
    Token.objects.filter(user=user).delete()
    return Token.objects.create(user=user).key


def clean_email(raw):
    email = (raw or "").strip().lower()
    try:
        validate_email(email)
    except ValidationError:
        return None
    return email


def clean_name(raw):
    return re.sub(r"\s+", " ", str(raw or "")).strip()[:120]


def password_problem(password, user=None):
    try:
        validate_password(password, user)
    except ValidationError as exc:
        return " ".join(exc.messages)
    return None


def signups_open():
    return SiteSettings.load().allow_signups


def scoped(scope_name):
    """Rate limit per user (or per IP when signed out) using a rate from settings."""
    class _Throttle(SimpleRateThrottle):
        scope = scope_name

        def get_cache_key(self, request, view):
            if request.user and request.user.is_authenticated:
                ident = request.user.pk
            else:
                ident = self.get_ident(request)
            return self.cache_format % {"scope": self.scope, "ident": ident}

    _Throttle.__name__ = f"Throttle_{scope_name}"
    return _Throttle


EMAILS = {
    EmailOTP.LOGIN: ("Your ResumeAI sign-in code is {code}",
                     "Your ResumeAI sign-in code is {code}"),
    EmailOTP.SIGNUP: ("Confirm your email for ResumeAI: {code}",
                      "Welcome to ResumeAI. Enter this code to confirm your email and finish creating your account:\n\n{code}"),
    EmailOTP.RESET: ("Reset your ResumeAI password: {code}",
                     "Someone (hopefully you) asked to reset the password for your ResumeAI account.\n\n"
                     "Your code is {code}"),
    EmailOTP.EMAIL_CHANGE: ("Confirm your new email for ResumeAI: {code}",
                            "Enter this code on your ResumeAI profile to confirm this as your new email address:\n\n{code}"),
}


def send_code(email, purpose, payload=None):
    """Issue a code and email it. Returns an error Response, or None when sent."""
    last = EmailOTP.objects.filter(email=email, purpose=purpose).first()
    if last:
        waited = (timezone.now() - last.created_at).total_seconds()
        if waited < settings.OTP_RESEND_SECONDS:
            wait = settings.OTP_RESEND_SECONDS - int(waited)
            return Response({"error": f"Please wait {wait} seconds before asking for a new code."}, status=429)

    _otp, code = EmailOTP.issue(email, purpose, payload)
    subject, body = EMAILS[purpose]
    try:
        send_mail(
            subject=subject.format(code=code),
            message=(body.format(code=code) + f"\n\nIt expires in {settings.OTP_TTL_MINUTES} minutes. "
                     "If you did not ask for this, you can ignore this email."),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
        )
    except Exception as exc:
        log.exception("Could not send %s email", purpose)
        EmailOTP.objects.filter(email=email, purpose=purpose, used=False).update(used=True)
        msg = "We could not send the email. Please try again later."
        if settings.DEBUG:
            msg += f" (Server error: {type(exc).__name__}: {exc}. Run 'python manage.py check_email {email}' for details.)"
        return Response({"error": msg}, status=503)
    return None


def use_code(email, purpose, code):
    """Check a code. Returns (otp, None) on success or (None, error Response).

    Must be called inside transaction.atomic().
    """
    code = str(code or "").strip()
    if not code.isdigit() or len(code) != 6:
        return None, Response({"error": "Enter the 6-digit code from the email."}, status=400)
    otp = EmailOTP.objects.select_for_update().filter(email=email, purpose=purpose, used=False).first()
    if not otp or not otp.is_valid():
        return None, Response({"error": "This code has expired. Ask for a new one."}, status=400)
    if not otp.matches(code):
        otp.attempts += 1
        otp.save(update_fields=["attempts"])
        left = settings.OTP_MAX_ATTEMPTS - otp.attempts
        msg = "That code is not right." + (f" {left} tries left." if left > 0 else " Ask for a new code.")
        return None, Response({"error": msg}, status=400)
    otp.used = True
    otp.save(update_fields=["used"])
    return otp, None


# ── Sign-in options ──────────────────────────────────────

@api_view(["GET"])
@permission_classes([AllowAny])
def auth_config(_request):
    site = SiteSettings.load()
    return Response({
        "email_otp": True,
        "password": True,
        "signups_open": site.allow_signups,
        "announcement": site.announcement,
        "google_client_id": settings.GOOGLE_CLIENT_ID or None,
        "apple_client_id": settings.APPLE_CLIENT_ID or None,
        "apple_redirect_uri": settings.APPLE_REDIRECT_URI or None,
        "analysis_ready": bool(settings.GEMINI_API_KEY),
        "experience_levels": User.EXPERIENCE_LEVELS,
        "debug": settings.DEBUG,
    })


# ── Email and password ───────────────────────────────────

@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("otp_request")])
def register(request):
    """Step 1 of sign-up: check the details and email a confirmation code."""
    name = clean_name(request.data.get("name"))
    email = clean_email(request.data.get("email"))
    password = str(request.data.get("password") or "")
    if not name:
        return Response({"error": "Please enter your name."}, status=400)
    if not email:
        return Response({"error": "Enter a valid email address."}, status=400)

    existing = User.objects.filter(email=email).first()
    if existing and existing.has_usable_password():
        return Response({"error": "An account with this email already exists. Sign in, or use \"Forgot password\"."}, status=409)
    if not existing and not signups_open():
        return Response({"error": SIGNUPS_PAUSED}, status=403)
    problem = password_problem(password, existing or User(email=email, name=name))
    if problem:
        return Response({"error": problem, "field": "password"}, status=400)

    error = send_code(email, EmailOTP.SIGNUP, {"name": name, "password": make_password(password)})
    if error:
        return error
    return Response({"sent": True, "expires_in_minutes": settings.OTP_TTL_MINUTES})


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("otp_verify")])
def register_verify(request):
    """Step 2 of sign-up: the code proves the address, so the account is created."""
    email = clean_email(request.data.get("email"))
    if not email:
        return Response({"error": "Enter a valid email address."}, status=400)
    with transaction.atomic():
        otp, error = use_code(email, EmailOTP.SIGNUP, request.data.get("code"))
        if error:
            return error
        user = User.objects.select_for_update().filter(email=email).first()
        created = user is None
        if created:
            if not signups_open():
                return Response({"error": SIGNUPS_PAUSED}, status=403)
            user = User.objects.create_user(email=email, name=otp.payload.get("name", ""))
        elif not user.is_active:
            return Response({"error": "This account is disabled."}, status=403)
        elif user.has_usable_password():
            return Response({"error": "This account already has a password. Sign in instead."}, status=409)
        # An existing Google, Apple or code account gets a password added.
        user.password = otp.payload["password"]
        user.email_verified = True
        if not user.name:
            user.name = otp.payload.get("name", "")
        user.save()
    return login_response(request, user, created, LoginEvent.PASSWORD)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("login")])
def password_login(request):
    email = clean_email(request.data.get("email"))
    password = str(request.data.get("password") or "")
    if not email or not password:
        return Response({"error": "Enter your email and password."}, status=400)

    key = f"pwfail:{email}"
    if cache.get(key, 0) >= LOCKOUT_FAILURES:
        return Response({"error": "Too many wrong passwords. Wait 15 minutes, or reset your password."}, status=429)

    user = authenticate(request, email=email, password=password)
    if user is None:
        known = User.objects.filter(email=email).first()
        if known and not known.is_active:
            return Response({"error": "This account is disabled."}, status=403)
        cache.set(key, cache.get(key, 0) + 1, LOCKOUT_SECONDS)
        if known and not known.has_usable_password():
            ways = sorted({s.get_provider_display() for s in known.social_accounts.all()})
            via = f"{' or '.join(ways)} or an email code" if ways else "an email code"
            return Response({"error": f"This account does not have a password yet. Sign in with {via}, "
                                      "or use \"Forgot password\" to set one."}, status=400)
        return Response({"error": "The email or password is not right."}, status=400)

    cache.delete(key)
    return login_response(request, user, False, LoginEvent.PASSWORD)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("otp_request")])
def password_forgot(request):
    email = clean_email(request.data.get("email"))
    if not email:
        return Response({"error": "Enter a valid email address."}, status=400)
    user = User.objects.filter(email=email, is_active=True).first()
    # The answer is the same whether or not the account exists.
    if user:
        error = send_code(email, EmailOTP.RESET)
        if error:
            return error
    return Response({"sent": True, "expires_in_minutes": settings.OTP_TTL_MINUTES})


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("otp_verify")])
def password_reset(request):
    email = clean_email(request.data.get("email"))
    password = str(request.data.get("password") or "")
    if not email:
        return Response({"error": "Enter a valid email address."}, status=400)
    user = User.objects.filter(email=email).first()
    problem = password_problem(password, user)
    if problem:
        return Response({"error": problem, "field": "password"}, status=400)
    with transaction.atomic():
        _otp, error = use_code(email, EmailOTP.RESET, request.data.get("code"))
        if error:
            return error
        if not user or not user.is_active:
            return Response({"error": "This code has expired. Ask for a new one."}, status=400)
        user.set_password(password)
        user.email_verified = True
        user.save(update_fields=["password", "email_verified"])
        Token.objects.filter(user=user).delete()  # other devices are signed out
    cache.delete(f"pwfail:{email}")
    return login_response(request, user, False, LoginEvent.PASSWORD)


# ── One-time email code ──────────────────────────────────

@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("otp_request")])
def otp_request(request):
    email = clean_email(request.data.get("email"))
    if not email:
        return Response({"error": "Enter a valid email address."}, status=400)
    if not signups_open() and not User.objects.filter(email=email).exists():
        return Response({"error": SIGNUPS_PAUSED}, status=403)
    error = send_code(email, EmailOTP.LOGIN)
    if error:
        return error
    return Response({"sent": True, "expires_in_minutes": settings.OTP_TTL_MINUTES})


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("otp_verify")])
def otp_verify(request):
    email = clean_email(request.data.get("email"))
    if not email:
        return Response({"error": "Enter the 6-digit code from the email."}, status=400)

    with transaction.atomic():
        _otp, error = use_code(email, EmailOTP.LOGIN, request.data.get("code"))
        if error:
            return error
        user = User.objects.filter(email=email).first()
        created = user is None
        if created:
            if not signups_open():
                return Response({"error": SIGNUPS_PAUSED}, status=403)
            user = User.objects.create_user(email=email, name=clean_name(request.data.get("name")), email_verified=True)
        elif not user.is_active:
            return Response({"error": "This account is disabled."}, status=403)
        elif not user.email_verified:
            user.email_verified = True
            user.save(update_fields=["email_verified"])
    return login_response(request, user, created, LoginEvent.CODE)


# ── Google and Apple ─────────────────────────────────────

def _social_login(request, provider, data, name_hint=""):
    with transaction.atomic():
        link = SocialAccount.objects.select_related("user").filter(provider=provider, uid=data["uid"]).first()
        if link:
            user, created = link.user, False
        else:
            user = User.objects.filter(email=data["email"]).first()
            created = user is None
            if created:
                if not signups_open():
                    return Response({"error": SIGNUPS_PAUSED}, status=403)
                user = User.objects.create_user(
                    email=data["email"], name=clean_name(data["name"] or name_hint), email_verified=True,
                )
            SocialAccount.objects.create(user=user, provider=provider, uid=data["uid"])
        if not user.is_active:
            return Response({"error": "This account is disabled."}, status=403)
        changed = []
        if not user.name and (data["name"] or name_hint):
            user.name = clean_name(data["name"] or name_hint)
            changed.append("name")
        if not user.email_verified and user.email == data["email"]:
            user.email_verified = True
            changed.append("email_verified")
        if changed:
            user.save(update_fields=changed)
    return login_response(request, user, created, provider)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("social")])
def google_login(request):
    try:
        data = verify_google(request.data.get("credential", ""))
    except SocialAuthError as exc:
        return Response({"error": str(exc)}, status=400)
    return _social_login(request, SocialAccount.GOOGLE, data)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("social")])
def apple_login(request):
    try:
        data = verify_apple(request.data.get("id_token", ""))
    except SocialAuthError as exc:
        return Response({"error": str(exc)}, status=400)
    # Apple sends the name to the browser only on the very first sign-in.
    return _social_login(request, SocialAccount.APPLE, data, name_hint=request.data.get("name", ""))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


# ── Profile ──────────────────────────────────────────────

PROFILE_TEXT_FIELDS = {"headline": 120, "location": 120, "target_role": 120}
PHONE_RE = re.compile(r"^\+?[\d\s().-]{6,30}$")


def _clean_url(raw, label):
    value = str(raw or "").strip()
    if not value:
        return "", None
    if not re.match(r"^https?://", value, re.I):
        value = "https://" + value
    try:
        URLValidator(schemes=["http", "https"])(value)
    except ValidationError:
        return None, f"{label} does not look like a web address."
    return value[:300], None


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def me(request):
    user = request.user
    if request.method == "DELETE":
        user.delete()  # reports, resumes, tokens and linked sign-ins are deleted with it
        return Response(status=status.HTTP_204_NO_CONTENT)

    if request.method == "PATCH":
        data = request.data
        errors = {}
        if "name" in data:
            name = clean_name(data.get("name"))
            if not name:
                errors["name"] = "Name is required."
            user.name = name
        for field, limit in PROFILE_TEXT_FIELDS.items():
            if field in data:
                setattr(user, field, clean_name(data.get(field))[:limit])
        if "phone" in data:
            phone = str(data.get("phone") or "").strip()
            if phone and not PHONE_RE.match(phone):
                errors["phone"] = "Use digits, spaces and an optional + only."
            user.phone = phone[:30]
        if "experience_level" in data:
            level = str(data.get("experience_level") or "")
            if level and level not in dict(User.EXPERIENCE_LEVELS):
                errors["experience_level"] = "Choose an option from the list."
            user.experience_level = level
        for field, label in [("linkedin_url", "LinkedIn"), ("website_url", "Website")]:
            if field in data:
                value, problem = _clean_url(data.get(field), label)
                if problem:
                    errors[field] = problem
                else:
                    setattr(user, field, value)
        if errors:
            return Response({"error": next(iter(errors.values())), "fields": errors}, status=400)
        user.save()
    return Response(user_json(user))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([scoped("login")])
def change_password(request):
    """Change the password, or set a first one for Google, Apple and code accounts."""
    user = request.user
    new = str(request.data.get("new_password") or "")
    if user.has_usable_password() and not user.check_password(str(request.data.get("current_password") or "")):
        return Response({"error": "Your current password is not right.", "field": "current_password"}, status=400)
    problem = password_problem(new, user)
    if problem:
        return Response({"error": problem, "field": "new_password"}, status=400)
    had = user.has_usable_password()
    user.set_password(new)
    user.save(update_fields=["password"])
    token = new_token(user)  # other devices are signed out
    return Response({"token": token, "user": user_json(user), "changed": had})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([scoped("otp_request")])
def change_email(request):
    """Step 1: email a code to the new address."""
    user = request.user
    email = clean_email(request.data.get("email"))
    if not email:
        return Response({"error": "Enter a valid email address."}, status=400)
    if email == user.email:
        return Response({"error": "That is already your email address."}, status=400)
    if User.objects.filter(email=email).exists():
        return Response({"error": "Another account already uses this email."}, status=409)
    if user.has_usable_password() and not user.check_password(str(request.data.get("password") or "")):
        return Response({"error": "Enter your current password to change your email.", "field": "password"}, status=400)
    error = send_code(email, EmailOTP.EMAIL_CHANGE, {"user_id": user.id})
    if error:
        return error
    return Response({"sent": True, "expires_in_minutes": settings.OTP_TTL_MINUTES})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([scoped("otp_verify")])
def change_email_verify(request):
    """Step 2: the code proves the new address belongs to this person."""
    user = request.user
    email = clean_email(request.data.get("email"))
    if not email:
        return Response({"error": "Enter a valid email address."}, status=400)
    old = user.email
    with transaction.atomic():
        pending = EmailOTP.objects.filter(email=email, purpose=EmailOTP.EMAIL_CHANGE, used=False).first()
        if not pending or pending.payload.get("user_id") != user.id:
            return Response({"error": "This code has expired. Ask for a new one."}, status=400)
        _otp, error = use_code(email, EmailOTP.EMAIL_CHANGE, request.data.get("code"))
        if error:
            return error
        if User.objects.filter(email=email).exclude(pk=user.pk).exists():
            return Response({"error": "Another account already uses this email."}, status=409)
        user.email = email
        user.email_verified = True
        user.save(update_fields=["email", "email_verified"])
    try:
        send_mail(
            "Your ResumeAI email address was changed",
            f"The email address on your ResumeAI account was changed from {old} to {email}.\n\n"
            "If you did not do this, reply to this email straight away.",
            settings.DEFAULT_FROM_EMAIL, [old], fail_silently=True,
        )
    except Exception:
        log.warning("Could not send the email change notice to the old address")
    return Response(user_json(user))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def activity(request):
    events = request.user.login_events.all()[:10]
    return Response([{
        "method": e.method,
        "method_label": e.get_method_display(),
        "device": e.device,
        "ip_address": e.ip_address,
        "created_at": e.created_at.isoformat(),
    } for e in events])


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def unlink_social(request, provider):
    deleted, _ = SocialAccount.objects.filter(user=request.user, provider=provider).delete()
    if not deleted:
        return Response({"error": "That sign-in method is not connected."}, status=404)
    return Response(user_json(request.user))
