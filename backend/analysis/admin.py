from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html, format_html_join

from core.admin_utils import export_csv
from .models import Report, Resume

LEVEL_COLORS = {"excellent": "#2f6f4e", "good": "#9a5b0a", "poor": "#b3261e"}
STATUS_MARKS = {"pass": ("#2f6f4e", "Pass"), "warn": ("#9a5b0a", "Check"), "fail": ("#b3261e", "Fix")}


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "filename", "target_role", "score_badge", "engine", "created_at"]
    list_display_links = ["id", "filename"]
    list_filter = ["level", "engine", "created_at"]
    search_fields = ["user__email", "filename", "target_role"]
    date_hierarchy = "created_at"
    list_select_related = ["user"]
    actions = [export_csv("reports", [
        ("ID", lambda r: r.id), ("User", lambda r: r.user.email), ("File", lambda r: r.filename),
        ("Target role", lambda r: r.target_role), ("Score", lambda r: r.score), ("Level", lambda r: r.level),
        ("Keywords", lambda r: r.breakdown.get("keywords")), ("Formatting", lambda r: r.breakdown.get("formatting")),
        ("Experience", lambda r: r.breakdown.get("experience")), ("Skills", lambda r: r.breakdown.get("skills")),
        ("Engine", lambda r: r.engine), ("Created", lambda r: r.created_at.isoformat()),
    ])]
    fieldsets = (
        (None, {"fields": ("user_link", "resume_link", "filename", "target_role", "created_at", "engine", "model_name", "duration_ms")}),
        ("Score", {"fields": ("score_badge", "breakdown_view", "summary")}),
        ("Feedback", {"fields": ("improvements_view", "checks_view", "skills_view", "strengths_view")}),
        ("Job post used", {"classes": ("collapse",), "fields": ("job_description",)}),
    )
    readonly_fields = ["user_link", "resume_link", "filename", "target_role", "created_at", "engine", "model_name",
                       "duration_ms", "score_badge", "breakdown_view", "summary", "improvements_view", "checks_view",
                       "skills_view", "strengths_view", "job_description"]

    def has_add_permission(self, request):
        return False

    @admin.display(description="Score", ordering="score")
    def score_badge(self, obj):
        color = LEVEL_COLORS.get(obj.level, "#555")
        return format_html('<strong style="color:{}">{}</strong> <span style="color:{}">· {}</span>',
                           color, obj.score, color, obj.get_level_display())

    @admin.display(description="User")
    def user_link(self, obj):
        url = reverse("admin:accounts_user_change", args=[obj.user_id])
        return format_html('<a href="{}">{}</a>', url, obj.user.email)

    @admin.display(description="Resume")
    def resume_link(self, obj):
        if not obj.resume_id:
            return "Not stored (older report)"
        url = reverse("admin:analysis_resume_change", args=[obj.resume_id])
        return format_html('<a href="{}">{}</a>', url, obj.resume)

    @admin.display(description="Breakdown")
    def breakdown_view(self, obj):
        rows = [(k.title(), obj.breakdown.get(k, 0)) for k in ("keywords", "formatting", "experience", "skills")]
        return format_html_join("", '<div style="margin:2px 0">{}: <strong>{}</strong></div>', rows)

    @admin.display(description="Improvements, in order")
    def improvements_view(self, obj):
        if not obj.improvements:
            return "None"
        return format_html('<ol style="margin:0;padding-left:18px">{}</ol>', format_html_join(
            "", '<li style="margin-bottom:8px"><strong>{} · {}</strong><br>{}<br><em>Fix:</em> {}</li>',
            ((i.get("priority", "").title(), i.get("area", ""), i.get("issue", ""), i.get("fix", "")) for i in obj.improvements),
        ))

    @admin.display(description="Rule-based checks")
    def checks_view(self, obj):
        if not obj.checks:
            return "Not recorded (older report)"
        return format_html('<ul style="margin:0;padding-left:0;list-style:none">{}</ul>', format_html_join(
            "", '<li style="margin-bottom:4px"><strong style="color:{}">{}</strong> {}: {}</li>',
            ((*STATUS_MARKS.get(c.get("status"), ("#555", "?")), c.get("label", ""), c.get("detail", "")) for c in obj.checks),
        ))

    @admin.display(description="Skills")
    def skills_view(self, obj):
        return format_html("<div><strong>Found:</strong> {}</div><div><strong>Missing:</strong> {}</div>",
                           ", ".join(obj.found_skills) or "None", ", ".join(obj.missing_skills) or "None")

    @admin.display(description="Strengths")
    def strengths_view(self, obj):
        return format_html_join("", "<div>· {}</div>", ((s,) for s in obj.strengths)) or "None"


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ["filename", "user", "file_type", "pages", "word_count", "report_count", "created_at"]
    list_filter = ["file_type", "created_at"]
    search_fields = ["user__email", "filename", "text"]
    list_select_related = ["user"]
    fields = ["user", "filename", "file_type", "size_bytes", "pages", "word_count", "sha256", "created_at", "text_view"]
    readonly_fields = fields

    def has_add_permission(self, request):
        return False

    @admin.display(description="Analyses")
    def report_count(self, obj):
        return obj.reports.count()

    @admin.display(description="Text read from the file")
    def text_view(self, obj):
        return format_html('<pre style="white-space:pre-wrap;max-height:480px;overflow:auto;font-size:12px;'
                           'line-height:1.5;padding:12px;border:1px solid var(--hairline-color);border-radius:6px">{}</pre>',
                           obj.text)
