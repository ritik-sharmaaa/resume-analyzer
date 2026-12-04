from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Avg, Count
from django.urls import reverse
from django.utils.html import format_html

from analysis.models import Report
from core.admin_utils import export_csv
from .models import EmailOTP, LoginEvent, SocialAccount, User


class SocialInline(admin.TabularInline):
    model = SocialAccount
    extra = 0
    fields = ["provider", "created_at"]
    readonly_fields = ["provider", "created_at"]
    can_delete = True
    verbose_name_plural = "Linked Google and Apple accounts"

    def has_add_permission(self, request, obj=None):
        return False


class ReportInline(admin.TabularInline):
    model = Report
    extra = 0
    fields = ["open", "filename", "target_role", "score", "level", "engine", "created_at"]
    readonly_fields = fields
    show_change_link = False
    ordering = ["-created_at"]
    verbose_name_plural = "Analyses"

    def open(self, obj):
        url = reverse("admin:analysis_report_change", args=[obj.pk])
        return format_html('<a href="{}">#{}</a>', url, obj.pk)

    def has_add_permission(self, request, obj=None):
        return False


class LoginInline(admin.TabularInline):
    model = LoginEvent
    extra = 0
    fields = ["created_at", "method", "device", "ip_address"]
    readonly_fields = fields
    can_delete = False
    verbose_name_plural = "Recent sign-ins"

    def get_queryset(self, request):
        # Only the 10 most recent sign-ins of the account being viewed.
        qs = super().get_queryset(request)
        user_id = request.resolver_match.kwargs.get("object_id") if request.resolver_match else None
        if user_id:
            ids = list(qs.filter(user_id=user_id).order_by("-created_at").values_list("id", flat=True)[:10])
            qs = qs.filter(id__in=ids)
        return qs

    def has_add_permission(self, request, obj=None):
        return False


class ProviderFilter(admin.SimpleListFilter):
    title = "sign-in method"
    parameter_name = "method"

    def lookups(self, request, model_admin):
        return [("password", "Has a password"), ("google", "Google linked"), ("apple", "Apple linked"),
                ("code_only", "Email code only")]

    def queryset(self, request, queryset):
        value = self.value()
        if value in ("google", "apple"):
            return queryset.filter(social_accounts__provider=value).distinct()
        if value == "password":
            return queryset.exclude(password__startswith="!")
        if value == "code_only":
            return queryset.filter(password__startswith="!", social_accounts__isnull=True)
        return queryset


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["-date_joined"]
    list_display = ["email", "name", "methods", "analyses", "avg_score", "email_verified", "is_active", "date_joined", "last_login"]
    list_filter = ["is_active", "is_staff", "email_verified", ProviderFilter, "experience_level", "date_joined"]
    search_fields = ["email", "name", "phone", "target_role"]
    readonly_fields = ["last_login", "date_joined"]
    inlines = [SocialInline, ReportInline, LoginInline]
    actions = ["deactivate", "activate", "make_staff",
               export_csv("users", [
                   ("Email", lambda u: u.email), ("Name", lambda u: u.name), ("Phone", lambda u: u.phone),
                   ("Location", lambda u: u.location), ("Target role", lambda u: u.target_role),
                   ("Experience", lambda u: u.get_experience_level_display()),
                   ("Analyses", lambda u: u.reports.count()), ("Verified", lambda u: u.email_verified),
                   ("Active", lambda u: u.is_active), ("Joined", lambda u: u.date_joined.isoformat()),
                   ("Last sign-in", lambda u: u.last_login.isoformat() if u.last_login else ""),
               ])]
    fieldsets = (
        (None, {"fields": ("email", "email_verified", "name", "password")}),
        ("Profile", {"fields": ("headline", "phone", "location", "target_role", "experience_level", "linkedin_url", "website_url")}),
        ("Access", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "name", "password1", "password2")}),)

    def get_queryset(self, request):
        return (super().get_queryset(request)
                .annotate(n_reports=Count("reports", distinct=True), mean=Avg("reports__score"))
                .prefetch_related("social_accounts"))

    @admin.display(description="Analyses", ordering="n_reports")
    def analyses(self, obj):
        return obj.n_reports

    @admin.display(description="Avg score", ordering="mean")
    def avg_score(self, obj):
        return round(obj.mean) if obj.mean is not None else "–"

    @admin.display(description="Signs in with")
    def methods(self, obj):
        ways = ["Password"] if obj.has_usable_password() else []
        ways += [s.get_provider_display() for s in obj.social_accounts.all()]
        return ", ".join(ways) or "Email code"

    @admin.action(description="Deactivate selected accounts (they can no longer sign in)")
    def deactivate(self, request, queryset):
        from rest_framework.authtoken.models import Token
        queryset = queryset.exclude(pk=request.user.pk)
        Token.objects.filter(user__in=queryset).delete()
        n = queryset.update(is_active=False)
        self.message_user(request, f"{n} account(s) deactivated and signed out.", messages.SUCCESS)

    @admin.action(description="Reactivate selected accounts")
    def activate(self, request, queryset):
        n = queryset.update(is_active=True)
        self.message_user(request, f"{n} account(s) reactivated.", messages.SUCCESS)

    @admin.action(description="Give selected accounts admin access")
    def make_staff(self, request, queryset):
        if not request.user.is_superuser:
            self.message_user(request, "Only superusers can give admin access.", messages.ERROR)
            return
        n = queryset.update(is_staff=True)
        self.message_user(request, f"{n} account(s) can now open the admin. Give them permissions on their page.", messages.SUCCESS)


@admin.register(LoginEvent)
class LoginEventAdmin(admin.ModelAdmin):
    list_display = ["created_at", "user", "method", "device", "ip_address"]
    list_filter = ["method", "created_at"]
    search_fields = ["user__email", "ip_address"]
    date_hierarchy = "created_at"
    list_select_related = ["user"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(SocialAccount)
class SocialAccountAdmin(admin.ModelAdmin):
    list_display = ["user", "provider", "created_at"]
    list_filter = ["provider"]
    search_fields = ["user__email"]
    readonly_fields = ["user", "provider", "uid", "created_at"]

    def has_add_permission(self, request):
        return False


@admin.register(EmailOTP)
class EmailOTPAdmin(admin.ModelAdmin):
    list_display = ["email", "purpose", "created_at", "expires_at", "attempts", "used"]
    list_filter = ["purpose", "used"]
    search_fields = ["email"]
    # The payload holds a password hash for sign-ups, so it is never shown.
    fields = ["email", "purpose", "created_at", "expires_at", "attempts", "used"]
    readonly_fields = fields

    # Codes are created only by the sign-in flows.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
