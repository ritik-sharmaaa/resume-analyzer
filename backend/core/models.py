from django.db import models


class SiteSettings(models.Model):
    """Settings an admin can change without a redeploy. There is only ever one row."""

    allow_signups = models.BooleanField(
        default=True,
        help_text="Untick to stop new accounts being created. People who already have an account can still sign in.",
    )
    daily_analysis_limit = models.PositiveSmallIntegerField(
        default=20,
        help_text="How many analyses one account can run in 24 hours. Staff accounts have no limit.",
    )
    announcement = models.CharField(
        max_length=200, blank=True,
        help_text="Shown in a bar at the top of every page, e.g. planned downtime. Leave empty to hide it.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "site settings"
        verbose_name_plural = "site settings"

    def __str__(self):
        return "Site settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class ContactMessage(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    message = models.TextField(max_length=5000)
    user = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="contact_messages",
        help_text="Set when the message was sent while signed in.",
    )
    handled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} <{self.email}>"
