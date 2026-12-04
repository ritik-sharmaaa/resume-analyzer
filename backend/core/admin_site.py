"""The admin portal's home page: numbers, charts and system status at a glance."""
from datetime import datetime, time, timedelta

from django.conf import settings
from django.contrib import admin
from django.db.models import Avg, Count
from django.db.models.functions import TruncDate
from django.utils import timezone


def _daily(queryset, field, days):
    """Count rows per day for the given days, filling in days with none."""
    start = timezone.make_aware(datetime.combine(days[0], time.min))
    rows = (queryset.filter(**{f"{field}__gte": start})
            .annotate(day=TruncDate(field)).values("day").annotate(n=Count("id")))
    counts = {r["day"]: r["n"] for r in rows}
    top = max(counts.values(), default=0) or 1
    return [{
        "date": d,
        "n": counts.get(d, 0),
        "pct": round(100 * counts.get(d, 0) / top),
        "label": d.strftime("%a %d %b"),
        "short": d.strftime("%d"),
    } for d in days]


def _email_status():
    backend = settings.EMAIL_BACKEND.rsplit(".", 2)[-2]
    if "brevo" in settings.EMAIL_BACKEND:
        return True, "Brevo API"
    if backend == "smtp":
        return True, f"SMTP via {settings.EMAIL_HOST}"
    return False, "Not set up. Codes are printed in the server log"


def _resume_note(n):
    return f"{n} resume{'' if n == 1 else 's'} on file"


def dashboard_stats():
    from accounts.models import LoginEvent, User
    from analysis.models import Report, Resume
    from core.models import ContactMessage, SiteSettings

    now = timezone.now()
    today = timezone.localdate()
    week_ago = now - timedelta(days=7)
    days = [today - timedelta(days=i) for i in range(13, -1, -1)]

    reports = Report.objects.all()
    level_counts = {r["level"]: r["n"] for r in reports.values("level").annotate(n=Count("id"))}
    total_reports = sum(level_counts.values())
    levels = [{
        "key": key, "label": label, "n": level_counts.get(key, 0),
        "pct": round(100 * level_counts.get(key, 0) / total_reports) if total_reports else 0,
    } for key, label in [("poor", "Needs work (under 45)"), ("good", "Getting there (45 to 74)"), ("excellent", "Strong (75 and up)")]]

    method_rows = (LoginEvent.objects.filter(created_at__gte=now - timedelta(days=30))
                   .values("method").annotate(n=Count("id")))
    method_counts = {r["method"]: r["n"] for r in method_rows}
    method_total = sum(method_counts.values())
    methods = [{
        "label": label, "n": method_counts.get(key, 0),
        "pct": round(100 * method_counts.get(key, 0) / method_total) if method_total else 0,
    } for key, label in LoginEvent.METHODS]

    email_ok, email_label = _email_status()
    site = SiteSettings.load()
    db_engine = settings.DATABASES["default"]["ENGINE"].rsplit(".", 1)[-1]
    basic_recent = reports.filter(created_at__gte=week_ago, engine=Report.BASIC).count()

    return {
        "cards": [
            {"label": "Accounts", "value": User.objects.count(),
             "note": f"{User.objects.filter(date_joined__gte=week_ago).count()} new this week",
             "url": "accounts/user/"},
            {"label": "Active in 30 days", "value": User.objects.filter(last_login__gte=now - timedelta(days=30)).count(),
             "note": "signed in at least once", "url": "accounts/user/"},
            {"label": "Analyses", "value": total_reports,
             "note": f"{reports.filter(created_at__gte=week_ago).count()} this week",
             "url": "analysis/report/"},
            {"label": "Average score", "value": round(reports.aggregate(a=Avg("score"))["a"] or 0) if total_reports else "–",
             "note": _resume_note(Resume.objects.count()), "url": "analysis/report/"},
            {"label": "Unread messages", "value": ContactMessage.objects.filter(handled=False).count(),
             "note": "from the contact form", "url": "core/contactmessage/?handled__exact=0"},
        ],
        "signups": _daily(User.objects.all(), "date_joined", days),
        "analyses": _daily(reports, "created_at", days),
        "levels": levels,
        "methods": methods,
        "method_total": method_total,
        "recent_reports": reports.select_related("user")[:6],
        "recent_users": User.objects.order_by("-date_joined")[:6],
        "status": [
            {"label": "Gemini analysis", "ok": bool(settings.GEMINI_API_KEY),
             "detail": settings.GEMINI_MODEL if settings.GEMINI_API_KEY else "GEMINI_API_KEY is empty. Reports use the built-in checks only"},
            {"label": "Email delivery", "ok": email_ok, "detail": email_label},
            {"label": "Sign in with Google", "ok": bool(settings.GOOGLE_CLIENT_ID),
             "detail": "Configured" if settings.GOOGLE_CLIENT_ID else "Set GOOGLE_CLIENT_ID to show the button"},
            {"label": "Sign in with Apple", "ok": bool(settings.APPLE_CLIENT_ID),
             "detail": "Configured" if settings.APPLE_CLIENT_ID else "Set APPLE_CLIENT_ID and APPLE_REDIRECT_URI to show the button"},
            {"label": "Database", "ok": db_engine != "sqlite3" or settings.DEBUG,
             "detail": "PostgreSQL" if "postgres" in db_engine else "SQLite (fine for local use only)"},
            {"label": "New accounts", "ok": site.allow_signups,
             "detail": f"Open, {site.daily_analysis_limit} analyses per account per day" if site.allow_signups else "Paused in Site settings"},
        ],
        "basic_recent": basic_recent,
        "announcement": site.announcement,
    }


class ResumeAdminSite(admin.AdminSite):
    site_header = "ResumeAI admin"
    site_title = "ResumeAI admin"
    index_title = "Overview"
    index_template = "admin/dashboard.html"

    def index(self, request, extra_context=None):
        extra_context = {**(extra_context or {}), "dash": dashboard_stats()}
        return super().index(request, extra_context)
