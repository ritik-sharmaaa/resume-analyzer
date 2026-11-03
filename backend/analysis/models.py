from django.conf import settings
from django.db import models


class Report(models.Model):
    """Result of one analysis. The resume file and its text are not stored."""

    LEVELS = [("excellent", "Excellent"), ("good", "Good"), ("poor", "Needs work")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports")
    filename = models.CharField(max_length=255)
    score = models.PositiveSmallIntegerField()
    level = models.CharField(max_length=10, choices=LEVELS)
    summary = models.TextField(blank=True)
    breakdown = models.JSONField(default=dict)       # {"keywords": 0-100, ...}
    found_skills = models.JSONField(default=list)
    missing_skills = models.JSONField(default=list)
    strengths = models.JSONField(default=list)
    improvements = models.JSONField(default=list)    # [{"priority","area","issue","fix"}]
    model_name = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} {self.filename} {self.score}"

    def as_json(self, full=True):
        data = {
            "id": self.id,
            "filename": self.filename,
            "score": self.score,
            "level": self.level,
            "created_at": self.created_at.isoformat(),
        }
        if full:
            data.update({
                "summary": self.summary,
                "breakdown": self.breakdown,
                "found_skills": self.found_skills,
                "missing_skills": self.missing_skills,
                "strengths": self.strengths,
                "improvements": self.improvements,
            })
        return data
