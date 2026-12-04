"""Give an existing account full access to the admin portal.

Usage:  python manage.py make_admin you@example.com

Sign up on the website first (any method), then run this. If the account has
no password yet (Google, Apple or email code sign-in), you are asked to set
one, because the admin portal signs in with email and password.
"""
import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User


class Command(BaseCommand):
    help = "Make an existing account a superuser so it can open /admin."

    def add_arguments(self, parser):
        parser.add_argument("email")

    def handle(self, *args, email, **opts):
        user = User.objects.filter(email=email.strip().lower()).first()
        if not user:
            raise CommandError(f"No account uses {email}. Sign up on the website first, or run createsuperuser.")
        user.is_staff = user.is_superuser = user.is_active = True
        if not user.has_usable_password():
            self.stdout.write("This account has no password yet. The admin portal needs one.")
            while True:
                pw = getpass.getpass("New password: ")
                if pw != getpass.getpass("Repeat it: "):
                    self.stdout.write(self.style.ERROR("The two passwords do not match."))
                    continue
                try:
                    validate_password(pw, user)
                except ValidationError as exc:
                    self.stdout.write(self.style.ERROR(" ".join(exc.messages)))
                    continue
                user.set_password(pw)
                break
        user.save()
        self.stdout.write(self.style.SUCCESS(f"{user.email} can now sign in at /admin"))
