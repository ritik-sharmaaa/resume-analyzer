"""Check the email settings step by step and send a test message.

Usage:  python manage.py check_email you@example.com
"""
import smtplib
import socket
import ssl

from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Test the SMTP settings in .env and send a test email."

    def add_arguments(self, parser):
        parser.add_argument("to", help="Address to send the test email to")

    def ok(self, msg):
        self.stdout.write(self.style.SUCCESS("  OK    ") + msg)

    def fail(self, msg, hint):
        self.stdout.write(self.style.ERROR("  FAIL  ") + msg)
        self.stdout.write("        Fix: " + hint)
        return

    def handle(self, *args, to, **opts):
        host = getattr(settings, "EMAIL_HOST", "")
        port = getattr(settings, "EMAIL_PORT", 587)
        user = getattr(settings, "EMAIL_HOST_USER", "")
        password = getattr(settings, "EMAIL_HOST_PASSWORD", "")
        use_ssl = getattr(settings, "EMAIL_USE_SSL", False)
        use_tls = getattr(settings, "EMAIL_USE_TLS", False)

        self.stdout.write("\nEmail settings from backend/.env")
        self.stdout.write(f"  Server: {host or '(empty)'}  Port: {port}  "
                          f"Security: {'SSL' if use_ssl else 'STARTTLS' if use_tls else 'none'}")
        self.stdout.write(f"  Login:  {user or '(empty)'}  Password: {'set' if password else '(empty)'}")
        self.stdout.write(f"  From:   {settings.DEFAULT_FROM_EMAIL}\n")

        if getattr(settings, "BREVO_API_KEY", ""):
            self.stdout.write("  Sending through Brevo (BREVO_API_KEY is set), not SMTP.\n")
            try:
                send_mail("ResumeAI test email",
                          "This is a test from ResumeAI. If you can read this, sign-in codes will be delivered.",
                          settings.DEFAULT_FROM_EMAIL, [to])
            except Exception as exc:
                return self.fail(f"Brevo could not send: {exc}",
                                 "Check BREVO_API_KEY, and that DEFAULT_FROM_EMAIL is a sender you verified in Brevo.")
            self.ok(f"Test email sent to {to} through Brevo")
            return

        if not host:
            return self.fail("EMAIL_HOST is empty, so codes are only printed in this terminal.",
                             "Set EMAIL_HOST in backend/.env and restart the server.")

        ctx = ssl.create_default_context()
        try:
            addr = socket.gethostbyname(host)
            self.ok(f"Found the server {host} ({addr})")
        except OSError:
            return self.fail(f"Could not find the server {host}.",
                             "Check the spelling of EMAIL_HOST. Your email provider lists the SMTP server name.")

        try:
            if use_ssl:
                conn = smtplib.SMTP_SSL(host, port, timeout=20, context=ctx)
            else:
                conn = smtplib.SMTP(host, port, timeout=20)
            self.ok(f"Connected on port {port}")
        except ssl.SSLCertVerificationError as exc:
            return self.fail(f"The secure connection was refused: {exc.verify_message}.",
                             "Use the server name on the provider's certificate (often your hosting server name), "
                             "or on macOS run 'Install Certificates.command' in your Python folder.")
        except (OSError, smtplib.SMTPException) as exc:
            other = 465 if port != 465 else 587
            return self.fail(f"Could not connect on port {port}: {exc}.",
                             f"Your network or provider may block port {port}. Try EMAIL_PORT={other}.")

        try:
            conn.ehlo()
            if use_tls and not use_ssl:
                conn.starttls(context=ctx)
                conn.ehlo()
                self.ok("Secure connection (STARTTLS) set up")
            elif use_ssl:
                self.ok("Secure connection (SSL) set up")
        except ssl.SSLCertVerificationError as exc:
            conn.close()
            return self.fail(f"The server's certificate was not accepted: {exc.verify_message}.",
                             "If the message mentions a hostname, set EMAIL_HOST to the name on the certificate. "
                             "If it says 'unable to get local issuer certificate', run "
                             "'pip install -r requirements.txt' again so certifi is installed.")
        except (OSError, smtplib.SMTPException) as exc:
            conn.close()
            return self.fail(f"Secure connection failed: {exc}.",
                             "If your port is 465, set EMAIL_USE_SSL=True. If it is 587, set EMAIL_USE_TLS=True.")

        if user:
            try:
                conn.login(user, password)
                self.ok("Logged in to the mail server")
            except smtplib.SMTPAuthenticationError as exc:
                conn.close()
                detail = exc.smtp_error.decode(errors="ignore") if isinstance(exc.smtp_error, bytes) else exc.smtp_error
                return self.fail(f"The mail server rejected the login: {exc.smtp_code} {detail}",
                                 "Check EMAIL_HOST_USER (usually the full email address) and EMAIL_HOST_PASSWORD. "
                                 "If the password contains # or spaces, put it in double quotes in .env. "
                                 "For Gmail you must use an App Password, not your normal password.")
            except smtplib.SMTPException as exc:
                conn.close()
                return self.fail(f"Login failed: {exc}", "Check the login details with your email provider.")
        conn.quit()

        try:
            send_mail("ResumeAI test email",
                      "This is a test from ResumeAI. If you can read this, sign-in codes will be delivered.",
                      settings.DEFAULT_FROM_EMAIL, [to])
            self.ok(f"Test email sent to {to}")
        except smtplib.SMTPSenderRefused as exc:
            return self.fail(f"The server refused the From address: {exc.smtp_code} {exc.smtp_error}",
                             "DEFAULT_FROM_EMAIL must use the same address you log in with "
                             f"(for example: ResumeAI <{user}>).")
        except smtplib.SMTPRecipientsRefused as exc:
            return self.fail(f"The server refused the recipient: {exc.recipients}",
                             "Check the address you are sending to.")
        except Exception as exc:
            return self.fail(f"Sending failed: {exc}", "Read the message above. It names the problem.")

        self.stdout.write(self.style.SUCCESS("\nEmail is working.") +
                          " Check the inbox and spam folder of " + to +
                          ". Restart 'python manage.py runserver' if it was already running.\n")
