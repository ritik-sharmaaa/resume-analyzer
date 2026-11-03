import logging

from django.conf import settings
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle

from .models import EmailOTP, SocialAccount, User
from .social import SocialAuthError, verify_apple, verify_google

log = logging.getLogger(__name__)


def user_json(user):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "initials": user.initials,
        "joined": user.date_joined.isoformat(),
        "providers": sorted({s.provider for s in user.social_accounts.all()}),
    }


def login_response(user, created):
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": user_json(user), "created": created})


def clean_email(raw):
    email = (raw or "").strip().lower()
    try:
        validate_email(email)
    except ValidationError:
        return None
    return email


def clean_name(raw):
    return (raw or "").strip()[:120]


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


@api_view(["GET"])
@permission_classes([AllowAny])
def auth_config(_request):
    return Response({
        "email_otp": True,
        "google_client_id": settings.GOOGLE_CLIENT_ID or None,
        "apple_client_id": settings.APPLE_CLIENT_ID or None,
        "apple_redirect_uri": settings.APPLE_REDIRECT_URI or None,
        "analysis_ready": bool(settings.GEMINI_API_KEY),
    })


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("otp_request")])
def otp_request(request):
    email = clean_email(request.data.get("email"))
    if not email:
        return Response({"error": "Enter a valid email address."}, status=400)

    last = EmailOTP.objects.filter(email=email).first()
    if last and (timezone.now() - last.created_at).total_seconds() < settings.OTP_RESEND_SECONDS:
        wait = settings.OTP_RESEND_SECONDS - int((timezone.now() - last.created_at).total_seconds())
        return Response({"error": f"Please wait {wait} seconds before asking for a new code."}, status=429)

    _otp, code = EmailOTP.issue(email)
    try:
        send_mail(
            subject=f"Your ResumeAI code is {code}",
            message=(
                f"Your ResumeAI sign-in code is {code}\n\n"
                f"It expires in {settings.OTP_TTL_MINUTES} minutes. "
                "If you did not ask for this code, you can ignore this email."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
        )
    except Exception as exc:
        log.exception("Could not send OTP email")
        EmailOTP.objects.filter(email=email, used=False).update(used=True)
        msg = "We could not send the email. Please try again later."
        if settings.DEBUG:
            msg += f" (Server error: {type(exc).__name__}: {exc}. Run 'python manage.py check_email {email}' for details.)"
        return Response({"error": msg}, status=503)
    return Response({"sent": True, "expires_in_minutes": settings.OTP_TTL_MINUTES})


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("otp_verify")])
def otp_verify(request):
    email = clean_email(request.data.get("email"))
    code = str(request.data.get("code", "")).strip()
    if not email or not code.isdigit() or len(code) != 6:
        return Response({"error": "Enter the 6-digit code from the email."}, status=400)

    with transaction.atomic():
        otp = EmailOTP.objects.select_for_update().filter(email=email, used=False).first()
        if not otp or not otp.is_valid():
            return Response({"error": "This code has expired. Ask for a new one."}, status=400)
        if not otp.matches(code):
            otp.attempts += 1
            otp.save(update_fields=["attempts"])
            left = settings.OTP_MAX_ATTEMPTS - otp.attempts
            msg = "That code is not right." + (f" {left} tries left." if left > 0 else " Ask for a new code.")
            return Response({"error": msg}, status=400)
        otp.used = True
        otp.save(update_fields=["used"])

        user = User.objects.filter(email=email).first()
        created = user is None
        if created:
            user = User.objects.create_user(email=email, name=clean_name(request.data.get("name")))
        elif not user.is_active:
            return Response({"error": "This account is disabled."}, status=403)
    return login_response(user, created)


def _social_login(provider, data, name_hint=""):
    with transaction.atomic():
        link = SocialAccount.objects.select_related("user").filter(provider=provider, uid=data["uid"]).first()
        if link:
            user, created = link.user, False
        else:
            user = User.objects.filter(email=data["email"]).first()
            created = user is None
            if created:
                user = User.objects.create_user(email=data["email"], name=clean_name(data["name"] or name_hint))
            SocialAccount.objects.create(user=user, provider=provider, uid=data["uid"])
        if not user.is_active:
            return Response({"error": "This account is disabled."}, status=403)
        if not user.name and (data["name"] or name_hint):
            user.name = clean_name(data["name"] or name_hint)
            user.save(update_fields=["name"])
    return login_response(user, created)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("social")])
def google_login(request):
    try:
        data = verify_google(request.data.get("credential", ""))
    except SocialAuthError as exc:
        return Response({"error": str(exc)}, status=400)
    return _social_login(SocialAccount.GOOGLE, data)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([scoped("social")])
def apple_login(request):
    try:
        data = verify_apple(request.data.get("id_token", ""))
    except SocialAuthError as exc:
        return Response({"error": str(exc)}, status=400)
    # Apple sends the name to the browser only on the very first sign-in.
    return _social_login(SocialAccount.APPLE, data, name_hint=request.data.get("name", ""))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def me(request):
    user = request.user
    if request.method == "PATCH":
        name = clean_name(request.data.get("name"))
        if not name:
            return Response({"error": "Name is required."}, status=400)
        user.name = name
        user.save(update_fields=["name"])
    elif request.method == "DELETE":
        user.delete()  # reports, tokens and linked sign-ins are deleted with it
        return Response(status=status.HTTP_204_NO_CONTENT)
    return Response(user_json(user))
