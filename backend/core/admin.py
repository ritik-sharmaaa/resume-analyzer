from urllib.parse import quote

from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html

from .admin_utils import export_csv
from .models import ContactMessage, SiteSettings


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fields = ["allow_signups", "daily_analysis_limit", "announcement", "updated_at"]
    readonly_fields = ["updated_at"]

    # There is one settings row: the list page opens it directly.
    def changelist_view(self, request, extra_context=None):
        obj = SiteSettings.load()
        return redirect(reverse("admin:core_sitesettings_change", args=[obj.pk]))

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ["created_at", "name", "email", "preview", "handled"]
    list_filter = ["handled", "created_at"]
    list_editable = ["handled"]
    search_fields = ["name", "email", "message"]
    fields = ["name", "email", "reply", "user", "created_at", "message", "handled"]
    readonly_fields = ["name", "email", "reply", "user", "created_at", "message"]
    actions = ["mark_handled", export_csv("messages", [
        ("Date", lambda m: m.created_at.isoformat()), ("Name", lambda m: m.name),
        ("Email", lambda m: m.email), ("Message", lambda m: m.message), ("Handled", lambda m: m.handled),
    ])]

    def has_add_permission(self, request):
        return False

    @admin.display(description="Message")
    def preview(self, obj):
        return obj.message[:80] + ("…" if len(obj.message) > 80 else "")

    @admin.display(description="Reply")
    def reply(self, obj):
        subject = quote("Re: your message to ResumeAI")
        return format_html('<a class="button" href="mailto:{}?subject={}">Reply by email</a>', obj.email, subject)

    @admin.action(description="Mark selected as handled")
    def mark_handled(self, request, queryset):
        n = queryset.update(handled=True)
        self.message_user(request, f"{n} message(s) marked as handled.", messages.SUCCESS)
