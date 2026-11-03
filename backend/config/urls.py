import os

from django.conf import settings
from django.contrib import admin
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import include, path, re_path
from django.views.static import serve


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

if settings.DEBUG:
    # Local development: serve the website from this server too, so
    # http://localhost:8000 opens the site and only one command is needed.
    urlpatterns += [
        path("", serve, {"path": "index.html", "document_root": settings.FRONTEND_DIR}),
        re_path(r"^(?P<path>(css|js)/.+|favicon\.svg)$", serve, {"document_root": settings.FRONTEND_DIR}),
    ]
else:
    def home(_request):
        if os.getenv("FRONTEND_URL"):
            return redirect(os.getenv("FRONTEND_URL"))
        return JsonResponse({"service": "ResumeAI API", "ok": True})

    urlpatterns.append(path("", home))
