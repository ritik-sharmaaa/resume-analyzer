import os

from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health(_request):
    return JsonResponse({"ok": True})


admin.site.site_header = "ResumeAI admin"
admin.site.site_title = "ResumeAI admin"
admin.site.index_title = "Users, reports and sign-ins"
admin.site.site_url = os.getenv("FRONTEND_URL") or None  # "View site" link; hidden when not set

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health", health),
    path("api/", include("accounts.urls")),
    path("api/", include("analysis.urls")),
]
