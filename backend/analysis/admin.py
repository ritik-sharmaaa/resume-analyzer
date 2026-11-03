from django.contrib import admin

from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["user", "filename", "score", "level", "created_at"]
    list_filter = ["level"]
    search_fields = ["user__email", "filename"]
