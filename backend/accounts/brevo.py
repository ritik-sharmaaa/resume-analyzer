"""Send email through Brevo's HTTPS API instead of SMTP.

Some hosts (for example Render's free plan) block SMTP ports. HTTPS is never
blocked, so this backend keeps sign-in codes working there.
Turn it on by setting BREVO_API_KEY in the environment.
"""
import logging
from email.utils import parseaddr

import requests
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

log = logging.getLogger(__name__)
API_URL = "https://api.brevo.com/v3/smtp/email"


def _addr(value):
    name, email = parseaddr(value)
    return {"email": email, **({"name": name} if name else {})}


class BrevoEmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        sent = 0
        for msg in email_messages:
            payload = {
                "sender": _addr(msg.from_email or settings.DEFAULT_FROM_EMAIL),
                "to": [_addr(a) for a in msg.to],
                "subject": msg.subject,
                "textContent": msg.body,
            }
            try:
                resp = requests.post(
                    API_URL,
                    json=payload,
                    headers={"api-key": settings.BREVO_API_KEY, "accept": "application/json"},
                    timeout=20,
                )
            except requests.RequestException:
                if not self.fail_silently:
                    raise
                continue
            if resp.status_code >= 300:
                log.error("Brevo returned %s: %s", resp.status_code, resp.text[:300])
                if not self.fail_silently:
                    raise RuntimeError(f"Brevo refused the email ({resp.status_code}): {resp.text[:200]}")
                continue
            sent += 1
        return sent
