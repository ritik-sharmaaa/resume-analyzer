"""Verify Google and Apple ID tokens on the server.

The browser receives a signed ID token from Google or Apple. We never trust
the email the browser sends; we read it from the verified token.
"""
from django.conf import settings
import jwt
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token

APPLE_ISSUER = "https://appleid.apple.com"
APPLE_KEYS_URL = "https://appleid.apple.com/auth/keys"
_apple_jwks = None


class SocialAuthError(Exception):
    pass


def verify_google(credential):
    if not settings.GOOGLE_CLIENT_ID:
        raise SocialAuthError("Google sign-in is not configured.")
    try:
        info = google_id_token.verify_oauth2_token(
            credential, google_requests.Request(), settings.GOOGLE_CLIENT_ID
        )
    except Exception as exc:  # invalid signature, expired, wrong audience
        raise SocialAuthError("Google sign-in could not be verified.") from exc
    if info.get("iss") not in {"accounts.google.com", "https://accounts.google.com"}:
        raise SocialAuthError("Google sign-in could not be verified.")
    if not info.get("email") or not info.get("email_verified"):
        raise SocialAuthError("Your Google account email is not verified.")
    return {"uid": info["sub"], "email": info["email"].lower(), "name": info.get("name", "")}


def verify_apple(token):
    global _apple_jwks
    if not settings.APPLE_CLIENT_ID:
        raise SocialAuthError("Apple sign-in is not configured.")
    try:
        if _apple_jwks is None:
            _apple_jwks = jwt.PyJWKClient(APPLE_KEYS_URL, cache_keys=True)
        key = _apple_jwks.get_signing_key_from_jwt(token).key
        info = jwt.decode(
            token, key, algorithms=["RS256"],
            audience=settings.APPLE_CLIENT_ID, issuer=APPLE_ISSUER,
        )
    except Exception as exc:
        raise SocialAuthError("Apple sign-in could not be verified.") from exc
    verified = str(info.get("email_verified", "")).lower() == "true"
    if not info.get("email") or not verified:
        raise SocialAuthError("Apple did not share a verified email address.")
    return {"uid": info["sub"], "email": info["email"].lower(), "name": ""}
