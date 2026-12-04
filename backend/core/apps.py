from django.apps import AppConfig
from django.contrib.admin import apps as admin_apps


class CoreConfig(AppConfig):
    default = True
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "Site"


class ResumeAdminConfig(admin_apps.AdminConfig):
    """Django's admin, with the ResumeAI dashboard as its home page."""

    default = False
    default_site = "core.admin_site.ResumeAdminSite"
